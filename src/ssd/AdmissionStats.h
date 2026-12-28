#ifndef ADMISSION_STATS_H
#define ADMISSION_STATS_H

#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <string>
#include <unordered_map>
#include "../sim/Engine.h"
#include "../sim/Sim_Defs.h"

/* Observational admission counters. They do not change simulation behaviour
 * and are not written into the result XML, so stock parity stays intact.
 * Enabled when MQSIM_ADMISSION_STATS names an output file, or when
 * MQSIM_KV_STAGE_LOG is set (the stats file is written beside that log). */
namespace AdmissionStats
{
	struct State
	{
		uint64_t doorbells = 0;
		uint64_t fetches = 0;
		uint64_t completions = 0;
		uint64_t defer_window = 0;
		uint64_t defer_cache = 0;
		uint64_t pending_calls = 0;
		uint64_t pending_none = 0;
		uint64_t pending_backlog0 = 0;
		uint64_t pending_window = 0;
		uint64_t pending_cache = 0;
		uint64_t pending_fetched = 0;
		uint64_t pending_empty_while_backlog = 0;
		uint64_t host_sq_full = 0;
		uint64_t host_waiting_peak = 0;
		uint64_t host_sq_peak = 0;
		uint64_t max_backlog = 0;
		uint64_t max_inprogress = 0;
		uint64_t max_pending = 0;
		uint64_t cache_reject = 0;
		uint64_t staging_peak_bytes = 0;
		uint64_t pcie_to_device = 0;
		uint64_t pcie_to_host = 0;
		uint64_t pcie_to_device_peak = 0;
		uint64_t pcie_to_host_peak = 0;
		sim_time_type last_fetch_ns = 0;
		sim_time_type max_fetch_gap_while_backlog_ns = 0;
		sim_time_type first_empty_pending_ns = 0;
		bool saw_empty_pending = false;
		uint64_t die_busy_ns_sum = 0;
		uint64_t die_count = 0;
		uint64_t chip_busy_ns_sum = 0;
		uint64_t chip_count = 0;
		struct UrgentChip
		{
			sim_time_type last_ns = 0;
			uint64_t urgent_ns = 0;
			bool urgent = false;
			bool seen = false;
		};
		std::unordered_map<uint64_t, UrgentChip> urgent_chips;
		bool registered = false;
	};

	inline State& Get()
	{
		static State state;
		return state;
	}

	inline const char* OutputPath()
	{
		const char* explicit_path = std::getenv("MQSIM_ADMISSION_STATS");
		if (explicit_path != nullptr && explicit_path[0] != '\0') {
			return explicit_path;
		}
		return nullptr;
	}

	inline void Dump()
	{
		const char* path = OutputPath();
		if (path == nullptr) {
			return;
		}
		State& s = Get();
		std::ofstream out(path, std::ios::out | std::ios::trunc);
		if (!out.is_open()) {
			return;
		}
		const double sim_ns = Simulator == nullptr ? 0.0 : (double)Simulator->Time();
		const double die_busy = (s.die_count > 0 && sim_ns > 0.0)
			? (100.0 * (double)s.die_busy_ns_sum / ((double)s.die_count * sim_ns)) : 0.0;
		const double chip_busy = (s.chip_count > 0 && sim_ns > 0.0)
			? (100.0 * (double)s.chip_busy_ns_sum / ((double)s.chip_count * sim_ns)) : 0.0;
		out << "sim_time_ns=" << (Simulator == nullptr ? 0 : Simulator->Time()) << "\n"
			<< "doorbells=" << s.doorbells << "\n"
			<< "fetches=" << s.fetches << "\n"
			<< "completions=" << s.completions << "\n"
			<< "defer_window=" << s.defer_window << "\n"
			<< "defer_cache=" << s.defer_cache << "\n"
			<< "pending_calls=" << s.pending_calls << "\n"
			<< "pending_none=" << s.pending_none << "\n"
			<< "pending_backlog0=" << s.pending_backlog0 << "\n"
			<< "pending_window=" << s.pending_window << "\n"
			<< "pending_cache=" << s.pending_cache << "\n"
			<< "pending_fetched=" << s.pending_fetched << "\n"
			<< "pending_empty_while_backlog=" << s.pending_empty_while_backlog << "\n"
			<< "first_empty_pending_ns=" << s.first_empty_pending_ns << "\n"
			<< "max_fetch_gap_while_backlog_ns=" << s.max_fetch_gap_while_backlog_ns << "\n"
			<< "max_backlog=" << s.max_backlog << "\n"
			<< "max_inprogress=" << s.max_inprogress << "\n"
			<< "max_pending=" << s.max_pending << "\n"
			<< "host_sq_full=" << s.host_sq_full << "\n"
			<< "host_sq_peak=" << s.host_sq_peak << "\n"
			<< "host_waiting_peak=" << s.host_waiting_peak << "\n"
			<< "cache_reject=" << s.cache_reject << "\n"
			<< "staging_peak_bytes=" << s.staging_peak_bytes << "\n"
			<< "pcie_to_device=" << s.pcie_to_device << "\n"
			<< "pcie_to_host=" << s.pcie_to_host << "\n"
			<< "pcie_to_device_peak=" << s.pcie_to_device_peak << "\n"
			<< "pcie_to_host_peak=" << s.pcie_to_host_peak << "\n"
			<< "die_count=" << s.die_count << "\n"
			<< "chip_count=" << s.chip_count << "\n"
			<< "mean_die_busy_pct=" << die_busy << "\n"
			<< "mean_chip_busy_pct=" << chip_busy << "\n";
		uint64_t urgent_ns_sum = 0;
		uint64_t urgent_chip_n = 0;
		double urgent_max = 0.0;
		const sim_time_type now = Simulator == nullptr ? 0 : Simulator->Time();
		for (auto& item : s.urgent_chips) {
			State::UrgentChip& chip = item.second;
			if (chip.seen && now >= chip.last_ns && chip.urgent) {
				chip.urgent_ns += (now - chip.last_ns);
			}
			chip.last_ns = now;
			urgent_ns_sum += chip.urgent_ns;
			urgent_chip_n++;
			if (sim_ns > 0.0) {
				const double pct = 100.0 * (double)chip.urgent_ns / sim_ns;
				if (pct > urgent_max) {
					urgent_max = pct;
				}
			}
		}
		const double urgent_mean = (urgent_chip_n > 0 && sim_ns > 0.0)
			? (100.0 * (double)urgent_ns_sum / ((double)urgent_chip_n * sim_ns)) : 0.0;
		out << "urgent_gc_chip_count=" << urgent_chip_n << "\n"
			<< "mean_urgent_gc_pct=" << urgent_mean << "\n"
			<< "max_urgent_gc_pct=" << urgent_max << "\n";
		if (sim_ns > 0.0) {
			out << "fetch_cmds_per_s=" << ((double)s.fetches / (sim_ns / 1e9)) << "\n";
		}
	}

	inline void EnsureRegistered()
	{
		State& s = Get();
		if (!s.registered && OutputPath() != nullptr) {
			s.registered = true;
			std::atexit(Dump);
		}
	}

	inline void NoteDoorbell(unsigned backlog, unsigned inprogress, unsigned pending, bool fetched, bool window_full, bool cache_reject)
	{
		if (OutputPath() == nullptr) {
			return;
		}
		EnsureRegistered();
		State& s = Get();
		s.doorbells++;
		if (backlog > s.max_backlog) s.max_backlog = backlog;
		if (inprogress > s.max_inprogress) s.max_inprogress = inprogress;
		if (pending > s.max_pending) s.max_pending = pending;
		if (fetched) {
			s.fetches++;
			s.last_fetch_ns = Simulator->Time();
		} else if (window_full) {
			s.defer_window++;
		} else if (cache_reject) {
			s.defer_cache++;
		}
	}

	inline void NotePendingFetch(bool had_pending, bool backlog_zero, bool window_full, bool cache_reject, bool fetched, unsigned backlog, unsigned pending)
	{
		if (OutputPath() == nullptr) {
			return;
		}
		EnsureRegistered();
		State& s = Get();
		s.pending_calls++;
		if (!had_pending) {
			s.pending_none++;
			if (backlog > 0) {
				s.pending_empty_while_backlog++;
				if (!s.saw_empty_pending) {
					s.saw_empty_pending = true;
					s.first_empty_pending_ns = Simulator->Time();
				}
			}
			return;
		}
		if (pending > s.max_pending) s.max_pending = pending;
		if (backlog > s.max_backlog) s.max_backlog = backlog;
		if (fetched) {
			s.pending_fetched++;
			s.fetches++;
			if (backlog > 0 && s.last_fetch_ns > 0) {
				const sim_time_type gap = Simulator->Time() - s.last_fetch_ns;
				if (gap > s.max_fetch_gap_while_backlog_ns) {
					s.max_fetch_gap_while_backlog_ns = gap;
				}
			}
			s.last_fetch_ns = Simulator->Time();
		} else if (backlog_zero) {
			s.pending_backlog0++;
		} else if (window_full) {
			s.pending_window++;
		} else if (cache_reject) {
			s.pending_cache++;
		}
	}

	inline void NoteCompletion(unsigned backlog, unsigned pending)
	{
		if (OutputPath() == nullptr) {
			return;
		}
		EnsureRegistered();
		State& s = Get();
		s.completions++;
		if (backlog > 0 && pending == 0) {
			s.pending_empty_while_backlog++;
			if (!s.saw_empty_pending) {
				s.saw_empty_pending = true;
				s.first_empty_pending_ns = Simulator->Time();
			}
		}
		if (backlog > 0 && s.last_fetch_ns > 0) {
			const sim_time_type gap = Simulator->Time() - s.last_fetch_ns;
			if (gap > s.max_fetch_gap_while_backlog_ns) {
				s.max_fetch_gap_while_backlog_ns = gap;
			}
		}
	}

	inline void NoteHostQueue(unsigned sq_occupancy, unsigned waiting, bool sq_full)
	{
		if (OutputPath() == nullptr) {
			return;
		}
		EnsureRegistered();
		State& s = Get();
		if (sq_occupancy > s.host_sq_peak) s.host_sq_peak = sq_occupancy;
		if (waiting > s.host_waiting_peak) s.host_waiting_peak = waiting;
		if (sq_full) s.host_sq_full++;
	}

	inline void NoteCacheReject()
	{
		if (OutputPath() == nullptr) {
			return;
		}
		EnsureRegistered();
		Get().cache_reject++;
	}

	inline void NoteStaging(uint64_t bytes)
	{
		if (OutputPath() == nullptr) {
			return;
		}
		EnsureRegistered();
		if (bytes > Get().staging_peak_bytes) {
			Get().staging_peak_bytes = bytes;
		}
	}

	inline void NotePcie(bool toward_device, unsigned depth)
	{
		if (OutputPath() == nullptr) {
			return;
		}
		EnsureRegistered();
		State& s = Get();
		if (toward_device) {
			s.pcie_to_device++;
			if (depth > s.pcie_to_device_peak) s.pcie_to_device_peak = depth;
		} else {
			s.pcie_to_host++;
			if (depth > s.pcie_to_host_peak) s.pcie_to_host_peak = depth;
		}
	}

	inline void NoteDieBusyTotal(unsigned dies, sim_time_type busy_ns_sum)
	{
		if (OutputPath() == nullptr) {
			return;
		}
		EnsureRegistered();
		State& s = Get();
		s.die_busy_ns_sum += busy_ns_sum;
		s.die_count += dies;
	}

	inline void NoteUrgentGc(unsigned channel, unsigned chip, bool urgent)
	{
		if (OutputPath() == nullptr || Simulator == nullptr) {
			return;
		}
		EnsureRegistered();
		State& s = Get();
		const uint64_t key = (static_cast<uint64_t>(channel) << 32) | chip;
		State::UrgentChip& slot = s.urgent_chips[key];
		const sim_time_type now = Simulator->Time();
		if (!slot.seen) {
			slot.seen = true;
			slot.last_ns = 0;
			slot.urgent = urgent;
		}
		if (now >= slot.last_ns && slot.urgent) {
			slot.urgent_ns += (now - slot.last_ns);
		}
		slot.last_ns = now;
		slot.urgent = urgent;
	}

	inline void NoteChipBusyTotal(sim_time_type busy_ns)
	{
		if (OutputPath() == nullptr) {
			return;
		}
		EnsureRegistered();
		State& s = Get();
		s.chip_busy_ns_sum += busy_ns;
		s.chip_count++;
	}
}

#endif
