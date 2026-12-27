"""Mooncake JSONL → MQSim ASCII trace + sidecar (trace-and-eval-spec)."""
from __future__ import annotations

import hashlib
import json
import math
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator, Literal

SECTOR_BYTES = 512
PAGE_SECTORS = 32
CSA_SWA_LBA_GAP_SECTORS = PAGE_SECTORS  # disjoint layout LPAs (audit M8)
D_HOT_SUBBLOCKS = 16

Model = Literal["v4_flash"]
Mode = Literal["non_ec", "ec"]


@dataclass(frozen=True)
class Geometry:
    csa_sectors: int
    swa_sectors: int
    n_shard: int
    k: int  # EC data fragments
    p: int  # EC parity fragments


GEOMETRY: dict[tuple[Model, Mode], Geometry] = {
    ("v4_flash", "non_ec"): Geometry(880, 11551, 2, 0, 0),
    ("v4_flash", "ec"): Geometry(88, 1156, 16, 10, 2),
}


def expand_subblocks(hash_ids: list[int], input_length: int) -> list[tuple[int, int]]:
    """512-token hash_ids → 128-token subblock keys (h, j)."""
    m = len(hash_ids)
    out: list[tuple[int, int]] = []
    for i, h in enumerate(hash_ids):
        if i < m - 1:
            k_i = 4
        else:
            tail = input_length - 512 * (m - 1)
            k_i = max(1, min(4, math.ceil(tail / 128)))
        for j in range(k_i):
            out.append((h, j))
    return out


def canonical_bytes(key: tuple[str, tuple[int, int]]) -> bytes:
    kind, (h, j) = key
    return f"{kind}:{h}:{j}".encode("ascii")


def blake2_shard_start(key: tuple[str, tuple[int, int]], n_shard: int) -> int:
    digest = hashlib.blake2b(canonical_bytes(key), digest_size=8).digest()
    return int.from_bytes(digest, "little") % n_shard


def fragment_index_on_shard(
    key: tuple[str, tuple[int, int]], geo: Geometry, shard_id: int
) -> int | None:
    start = blake2_shard_start(key, geo.n_shard)
    for s in range(geo.k + geo.p):
        if (start + s) % geo.n_shard == shard_id:
            return s
    return None


def on_shard(key: tuple[str, tuple[int, int]], geo: Geometry, shard_id: int, mode: Mode) -> bool:
    start = blake2_shard_start(key, geo.n_shard)
    if mode == "non_ec":
        return start == shard_id
    return fragment_index_on_shard(key, geo, shard_id) is not None


def ec_read_allowed(frag: int | None, geo: Geometry) -> bool:
    if frag is None:
        return False
    return frag <= geo.k


@dataclass
class CacheEntry:
    lba: int
    sectors: int
    size_class: str
    fdp_ruh: int
    hit_count: int = 0
    prefix_depth: int = 0


def _align_up_sectors(lba: int) -> int:
    return ((lba + PAGE_SECTORS - 1) // PAGE_SECTORS) * PAGE_SECTORS


def kv_lba_regions(csa_cap_sectors: int, swa_cap_sectors: int) -> tuple[int, int, int]:
    """Return (csa_region_limit_exclusive, swa_region_start, total_cap_exclusive)."""
    csa_limit = _align_up_sectors(csa_cap_sectors)
    swa_start = _align_up_sectors(csa_limit + CSA_SWA_LBA_GAP_SECTORS)
    total_cap = swa_start + _align_up_sectors(swa_cap_sectors)
    return csa_limit, swa_start, total_cap


@dataclass
class BumpAllocator:
    """Per size-class bump allocator with disjoint CSA/SWA LBA spans."""
    next_lba: dict[str, int]
    free: dict[str, list[tuple[int, int]]]
    cap_sectors: dict[str, int]

    @classmethod
    def for_kv_regions(cls, csa_region_limit: int, swa_region_start: int, total_cap_sectors: int) -> BumpAllocator:
        return cls(
            next_lba={"CSA": 0, "SWA": swa_region_start},
            free={"CSA": [], "SWA": []},
            cap_sectors={"CSA": csa_region_limit, "SWA": total_cap_sectors},
        )

    def allocate(self, size_class: str, sectors: int) -> int:
        cap = self.cap_sectors[size_class]
        free_list = self.free[size_class]
        for i, (lba, sz) in enumerate(free_list):
            if sz >= sectors:
                free_list.pop(i)
                if sz > sectors:
                    free_list.append((lba + sectors, sz - sectors))
                return lba
        lba = self.next_lba[size_class]
        aligned = _align_up_sectors(lba)
        if aligned + sectors > cap:
            raise RuntimeError(
                f"LBA space exhausted for {size_class}: need {sectors} at {aligned}, cap {cap}"
            )
        self.next_lba[size_class] = aligned + sectors
        return aligned

    def release(self, size_class: str, lba: int, sectors: int) -> None:
        self.free[size_class].append((lba, sectors))


@dataclass
class ConvertStats:
    requests: int = 0
    trace_lines: int = 0
    working_set_sectors: int = 0
    shard_reads: int = 0
    shard_writes: int = 0
    shard_trims: int = 0


@dataclass
class ConvertResult:
    trace_path: Path
    sidecar_path: Path
    batch_meta_path: Path
    preconditioning_path: Path
    stats: ConvertStats
    cap_sectors: int
    watermark_bytes: int


def classify_ruh(
    key: tuple[str, tuple[int, int]],
    prefix_depth: int,
    was_evicted: bool,
) -> int:
    kind, _ = key
    if kind == "s":
        return 2
    if prefix_depth < D_HOT_SUBBLOCKS or was_evicted:
        return 0
    return 1


def lifetime_class(ruh: int, size_class: str, op_trim: bool = False) -> str:
    if op_trim or size_class == "SWA":
        return "NA"
    return "HOT" if ruh == 0 else "COLD"


def iter_mooncake_requests(path: Path, max_requests: int | None) -> Iterator[dict]:
    with path.open() as f:
        for i, line in enumerate(f):
            if max_requests is not None and i >= max_requests:
                break
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)


def convert_trace(
    input_path: Path,
    out_dir: Path,
    *,
    mode: Mode,
    model: Model = "v4_flash",
    shard_id: int = 0,
    watermark_frac: float = 0.95,
    trim_on: bool = True,
    time_scale: float = 1.0,
    max_requests: int | None = None,
) -> ConvertResult:
    geo = GEOMETRY[(model, mode)]
    out_dir.mkdir(parents=True, exist_ok=True)
    trace_path = out_dir / "kv.trace"
    sidecar_path = out_dir / "kv.trace.sidecar"
    batch_meta_path = out_dir / "batch_meta.csv"
    preconditioning_path = out_dir / "preconditioning_layout.txt"

    keys_on_shard: set[tuple[str, tuple[int, int]]] = set()
    # Pass 1: working set size on shard (unique objects).
    for req in iter_mooncake_requests(input_path, max_requests):
        subs = expand_subblocks(req["hash_ids"], req["input_length"])
        for idx, sub in enumerate(subs):
            key = ("c", sub)
            if on_shard(key, geo, shard_id, mode):
                keys_on_shard.add(key)
        if subs:
            swa_key = ("s", subs[-1])
            if on_shard(swa_key, geo, shard_id, mode):
                keys_on_shard.add(swa_key)

    def object_bytes(key: tuple[str, tuple[int, int]]) -> int:
        if key[0] == "s":
            return geo.swa_sectors * SECTOR_BYTES
        return geo.csa_sectors * SECTOR_BYTES

    working_set_bytes = sum(object_bytes(k) for k in keys_on_shard)
    csa_bytes = sum(object_bytes(k) for k in keys_on_shard if k[0] == "c")
    swa_bytes = sum(object_bytes(k) for k in keys_on_shard if k[0] == "s")
    n_csa = sum(1 for k in keys_on_shard if k[0] == "c")
    n_swa = sum(1 for k in keys_on_shard if k[0] == "s")
    csa_sectors_need = (csa_bytes + SECTOR_BYTES - 1) // SECTOR_BYTES
    swa_sectors_need = (swa_bytes + SECTOR_BYTES - 1) // SECTOR_BYTES
    cap_bytes = working_set_bytes
    watermark_bytes = int(watermark_frac * cap_bytes)
    total_lba_sectors = (watermark_bytes + SECTOR_BYTES - 1) // SECTOR_BYTES
    align_slack = (n_csa + n_swa) * PAGE_SECTORS + CSA_SWA_LBA_GAP_SECTORS
    csa_sectors_budget = _align_up_sectors(csa_sectors_need + n_csa * PAGE_SECTORS)
    swa_sectors_budget = _align_up_sectors(swa_sectors_need + n_swa * PAGE_SECTORS)
    if csa_bytes + swa_bytes > 0:
        csa_share = csa_bytes / working_set_bytes
        csa_cap_sectors = _align_up_sectors(
            int(total_lba_sectors * csa_share) + n_csa * PAGE_SECTORS
        )
        swa_cap_sectors = _align_up_sectors(
            int(total_lba_sectors * (1.0 - csa_share)) + n_swa * PAGE_SECTORS + align_slack
        )
    else:
        csa_cap_sectors = csa_sectors_budget
        swa_cap_sectors = swa_sectors_budget
    csa_region_limit, swa_region_start, total_cap_sectors = kv_lba_regions(
        max(csa_cap_sectors, csa_sectors_budget),
        max(swa_cap_sectors, swa_sectors_budget),
    )
    cap_sectors = total_cap_sectors

    table: dict[tuple[str, tuple[int, int]], CacheEntry] = {}
    lru: OrderedDict[tuple[str, tuple[int, int]], None] = OrderedDict()
    evicted_keys: set[tuple[str, tuple[int, int]]] = set()
    alloc = BumpAllocator.for_kv_regions(csa_region_limit, swa_region_start, total_cap_sectors)
    resident_bytes = 0

    trace_lines: list[str] = []
    sidecar_lines: list[str] = []
    batch_rows: list[str] = []
    stats = ConvertStats()

    batch_header = (
        "batchId,request_index,arrival_ns,model,mode,n_shard,shard_id,"
        "prefix_hit_subblocks,shard_read_count,shard_write_count,shard_trim_count,"
        "swa_read,stripes_B,k,parity,ec_fragments_on_shard"
    )
    batch_rows.append(batch_header)

    t0_ms: int | None = None
    for ridx, req in enumerate(iter_mooncake_requests(input_path, max_requests)):
        stats.requests += 1
        ts_ms = int(req["timestamp"])
        if t0_ms is None:
            t0_ms = ts_ms
        t_ns = round((ts_ms - t0_ms) * 1_000_000 / time_scale)
        batch_id = ridx + 1
        subs = expand_subblocks(req["hash_ids"], req["input_length"])
        B = subs

        def resident(k: tuple[str, tuple[int, int]]) -> bool:
            return k in table and k in lru

        def touch(k: tuple[str, tuple[int, int]]) -> None:
            if k in lru:
                lru.move_to_end(k)
                table[k].hit_count += 1

        ph = 0
        while ph < len(B) and resident(("c", B[ph])):
            ph += 1

        reads: list[tuple[str, tuple[int, int]]] = []
        for sub in B[:ph]:
            key = ("c", sub)
            touch(key)
            reads.append(key)

        swa_read = 0
        if B:
            swa_key = ("s", B[-1])
            if resident(swa_key):
                touch(swa_key)
                reads.append(swa_key)
                swa_read = 1

        shard_read_count = 0
        for key in reads:
            if not on_shard(key, geo, shard_id, mode):
                continue
            if mode == "ec":
                frag = fragment_index_on_shard(key, geo, shard_id)
                if not ec_read_allowed(frag, geo):
                    continue
            ent = table[key]
            trace_lines.append(f"{t_ns} 0 {ent.lba} {ent.sectors} 1")
            sidecar_lines.append(
                f"{batch_id} {ent.size_class} {ent.fdp_ruh} "
                f"{lifetime_class(ent.fdp_ruh, ent.size_class)}"
            )
            shard_read_count += 1
            stats.shard_reads += 1
            stats.trace_lines += 1

        inserts: list[tuple[str, tuple[int, int], int]] = []
        for idx, sub in enumerate(B[ph:]):
            key = ("c", sub)
            if not resident(key):
                inserts.append((key, "CSA", geo.csa_sectors, ph + idx))
        if B:
            swa_key = ("s", B[-1])
            if not resident(swa_key):
                inserts.append((swa_key, "SWA", geo.swa_sectors, len(B) - 1))
        for sub in B[ph:]:
            key = ("c", sub)
            if resident(key):
                touch(key)

        shard_write_count = 0
        shard_trim_count = 0

        def emit_trim(v: CacheEntry) -> None:
            nonlocal shard_trim_count
            if not trim_on:
                return
            trace_lines.append(f"{t_ns} 0 {v.lba} {v.sectors} 2")
            sidecar_lines.append(
                f"0 {v.size_class} 65535 NA"
            )
            shard_trim_count += 1
            stats.shard_trims += 1
            stats.trace_lines += 1

        for key, size_class, sectors, prefix_depth in inserts:
            if not on_shard(key, geo, shard_id, mode):
                continue
            sz_bytes = sectors * SECTOR_BYTES
            while resident_bytes + sz_bytes > watermark_bytes and lru:
                victim_k, _ = lru.popitem(last=False)
                victim = table[victim_k]
                resident_bytes -= victim.sectors * SECTOR_BYTES
                alloc.release(victim.size_class, victim.lba, victim.sectors)
                del table[victim_k]
                evicted_keys.add(victim_k)
                if on_shard(victim_k, geo, shard_id, mode):
                    emit_trim(victim)

            was_ev = key in evicted_keys
            ruh = classify_ruh(key, prefix_depth, was_ev)
            lba = alloc.allocate(size_class, sectors)
            ent = CacheEntry(
                lba=lba,
                sectors=sectors,
                size_class=size_class,
                fdp_ruh=ruh,
                prefix_depth=prefix_depth,
            )
            table[key] = ent
            lru[key] = None
            resident_bytes += sz_bytes

            if on_shard(key, geo, shard_id, mode):
                if mode == "ec":
                    frag = fragment_index_on_shard(key, geo, shard_id)
                    if frag is None:
                        continue
                trace_lines.append(f"{t_ns} 0 {lba} {sectors} 0")
                sidecar_lines.append(
                    f"0 {size_class} {ruh} {lifetime_class(ruh, size_class)}"
                )
                shard_write_count += 1
                stats.shard_writes += 1
                stats.trace_lines += 1

        stripes_B = shard_read_count  # CSA reads + SWA counted in shard_read_count
        frags = sum(
            1
            for sub in B
            if fragment_index_on_shard(("c", sub), geo, shard_id) is not None
        ) if mode == "ec" else 0
        if B and on_shard(("s", B[-1]), geo, shard_id, mode) and mode == "ec":
            if fragment_index_on_shard(("s", B[-1]), geo, shard_id) is not None:
                frags += 0  # already counted in stripe logic via reads

        batch_rows.append(
            f"{batch_id},{ridx},{t_ns},{model},{mode},{geo.n_shard},{shard_id},"
            f"{ph},{shard_read_count},{shard_write_count},{shard_trim_count},"
            f"{swa_read},{len(B) + swa_read},{geo.k},{geo.p},{frags}"
        )

    trace_path.write_text("\n".join(trace_lines) + ("\n" if trace_lines else ""))
    sidecar_path.write_text("\n".join(sidecar_lines) + ("\n" if sidecar_lines else ""))
    batch_meta_path.write_text("\n".join(batch_rows) + "\n")

    # Preconditioning layout: resident objects sorted by LBA → merged LPA ranges.
    sectors_per_page = PAGE_SECTORS
    resident_sorted = sorted(
        ((e.lba, e.lba + e.sectors - 1, e.size_class, e.fdp_ruh) for e in table.values()),
        key=lambda x: x[0],
    )
    layout_rows: list[str] = []
    for lba_start, lba_end, size_class, ruh in resident_sorted:
        lpa_start = lba_start // sectors_per_page
        lpa_end = lba_end // sectors_per_page
        layout_rows.append(f"{lpa_start} {lpa_end} {size_class} {ruh}")
    header = (
        f"# CSA LBA [0,{csa_region_limit}) gap={CSA_SWA_LBA_GAP_SECTORS} "
        f"SWA base LBA {swa_region_start}\n"
    )
    preconditioning_path.write_text(
        header + "\n".join(layout_rows) + ("\n" if layout_rows else "")
    )

    stats.working_set_sectors = cap_sectors
    return ConvertResult(
        trace_path=trace_path,
        sidecar_path=sidecar_path,
        batch_meta_path=batch_meta_path,
        preconditioning_path=preconditioning_path,
        stats=stats,
        cap_sectors=cap_sectors,
        watermark_bytes=watermark_bytes,
    )