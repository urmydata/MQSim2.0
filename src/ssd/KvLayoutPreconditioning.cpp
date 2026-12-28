#include "KvLayoutPreconditioning.h"

#include <fstream>
#include <cstdlib>
#include <algorithm>
#include <limits>
#include <random>
#include <unordered_map>
#include <unordered_set>
#include <vector>

#include "../nvm_chip/FlashMemory/PhysicalPageAddress.h"
#include "../utils/HelperFunctions.h"
#include "AddressMappingUnitPageLevel.h"
#include "DeviceParameterSet.h"
#include "FlashBlockManagerFDP.h"
#include "GCAndWLUnitBase.h"

namespace SSD_Components
{
	namespace
	{
		static bool seed_mapped_garbage_for_all_ablations()
		{
			const char* v = std::getenv("MQSIM_KV_SEED_MAPPED_GARBAGE_ALL");
			return v != nullptr && v[0] == '1' && v[1] == '\0';
		}

		static void trimToken(std::string& t)
		{
			const auto not_space = [](unsigned char c) { return !std::isspace(c); };
			t.erase(t.begin(), std::find_if(t.begin(), t.end(), not_space));
			t.erase(std::find_if(t.rbegin(), t.rend(), not_space).base(), t.end());
		}

		static void trimLineCr(std::string& line)
		{
			if (!line.empty() && line.back() == '\r') {
				line.pop_back();
			}
		}

		static void splitLine(std::string line, char delimiter, std::vector<std::string>& out)
		{
			out.clear();
			std::string token;
			for (char c : line) {
				if (c == delimiter) {
					out.push_back(token);
					token.clear();
				} else {
					token.push_back(c);
				}
			}
			out.push_back(token);
		}

		static void buildRgaSteadyState(
			unsigned int page_no_per_block,
			double initial_occupancy_ratio,
			double over_provisioning_ratio,
			unsigned int block_no_per_plane,
			unsigned int gc_free_block_threshold,
			unsigned int rga_set_size,
			std::vector<double>& out)
		{
			out.clear();
			out.resize(page_no_per_block + 1, 0.0);
			if (page_no_per_block == 0) {
				out[0] = 1.0;
				return;
			}
			const double rho = initial_occupancy_ratio * (1.0 - over_provisioning_ratio)
				/ (1.0 - static_cast<double>(gc_free_block_threshold)
					/ static_cast<double>(block_no_per_plane > 0 ? block_no_per_plane : 1));
			for (unsigned int i = 0; i <= page_no_per_block; i++) {
				out[i] = Utils::BinomialProbability(page_no_per_block, i, rho);
			}
			const Utils::SteadyStateSolverReport report = Utils::Euler_estimation(
				out, page_no_per_block, rho, static_cast<int>(rga_set_size),
				0.001, 0.0000000001, Utils::kSteadyStateMaxIterations);
			if (report.Status != Utils::SteadyStateSolverStatus::Converged) {
				PRINT_ERROR("KV layout filler steady-state solver failed: " << Utils::ToCString(report.Status))
			}
		}

		static void log_plane_gc_victim_stats(
			GCAndWLUnitBase* gc_and_wl_unit,
			FlashBlockManagerBase* block_manager)
		{
			if (gc_and_wl_unit == nullptr || block_manager == nullptr) {
				return;
			}
			const auto& flash = DeviceParameterSet::Flash_Parameters;
			unsigned int planes_with_victim = 0;
			unsigned int planes_without_victim = 0;
			uint64_t total_invalid = 0;
			uint64_t total_valid = 0;
			for (unsigned int ch = 0; ch < DeviceParameterSet::Flash_Channel_Count; ch++) {
				for (unsigned int chip = 0; chip < DeviceParameterSet::Chip_No_Per_Channel; chip++) {
					for (unsigned int die = 0; die < flash.Die_No_Per_Chip; die++) {
						for (unsigned int plane = 0; plane < flash.Plane_No_Per_Die; plane++) {
							NVM::FlashMemory::PhysicalPageAddress addr(
								static_cast<flash_channel_ID_type>(ch),
								static_cast<flash_chip_ID_type>(chip),
								static_cast<flash_die_ID_type>(die),
								static_cast<flash_plane_ID_type>(plane), 0, 0);
							if (gc_and_wl_unit->HasEligibleGcVictim(addr)) {
								planes_with_victim++;
							} else {
								planes_without_victim++;
							}
							SSD_Components::PlaneBookKeepingType* pbke =
								block_manager->GetPlaneBookkeepingEntry(addr);
							total_invalid += pbke->Invalid_pages_count;
							total_valid += pbke->Valid_pages_count;
						}
					}
				}
			}
			const uint64_t denom = total_valid + total_invalid;
			const double invalid_pct = denom > 0
				? (100.0 * static_cast<double>(total_invalid) / static_cast<double>(denom))
				: 0.0;
			PRINT_MESSAGE("KV preconditioning GC victims: planes_with_eligible_victim="
				<< planes_with_victim << " planes_without=" << planes_without_victim
				<< " invalid_page_pct=" << invalid_pct)
		}

		static void seed_mapped_overwrite_garbage(
			AddressMappingUnitPageLevel* page_level,
			stream_id_type stream_id,
			const std::map<LPA_type, page_status_type>& mapped_lpas,
			int seed,
			unsigned int overwrite_pct)
		{
			if (mapped_lpas.empty() || overwrite_pct == 0) {
				return;
			}
			std::vector<LPA_type> ordered;
			ordered.reserve(mapped_lpas.size());
			for (const auto& [lpa, _] : mapped_lpas) {
				ordered.push_back(lpa);
			}
			std::mt19937 rng(static_cast<uint32_t>(seed ^ 0xc0deU));
			std::shuffle(ordered.begin(), ordered.end(), rng);
			std::size_t target =
				std::max<std::size_t>(1, ordered.size() * overwrite_pct / 100);
			const std::size_t cap = 12000;
			if (target > cap) {
				target = cap;
			}
			const FDPPlacementIdentifierType cold_bg_placement(0, 1);
			std::size_t overwritten = 0;
			for (LPA_type lpa : ordered) {
				if (overwritten >= target) {
					break;
				}
				if (page_level->OverwriteUserPagePreconditioning(stream_id, lpa, cold_bg_placement)) {
					overwritten++;
				}
			}
			PRINT_MESSAGE("KV preconditioning layout garbage seed: overwrote " << overwritten
				<< " mapped pages (target " << target << ", " << overwrite_pct << "%)")
		}

		static void seed_filler_block_garbage(
			AddressMappingUnitPageLevel* page_level,
			stream_id_type stream_id,
			const std::unordered_set<LPA_type>& filler_lpas,
			int seed)
		{
			if (filler_lpas.empty()) {
				return;
			}
			std::vector<LPA_type> ordered(filler_lpas.begin(), filler_lpas.end());
			std::mt19937 rng(static_cast<uint32_t>(seed ^ 0x9a37U));
			std::shuffle(ordered.begin(), ordered.end(), rng);
			std::size_t target_overwrites =
				std::max<std::size_t>(1, ordered.size() * 5 / 100);
			if (target_overwrites > 12000) {
				target_overwrites = 12000;
			}
			const FDPPlacementIdentifierType cold_bg_placement(0, 1);
			std::size_t overwritten = 0;
			for (LPA_type lpa : ordered) {
				if (overwritten >= target_overwrites) {
					break;
				}
				if (page_level->OverwriteUserPagePreconditioning(stream_id, lpa, cold_bg_placement)) {
					overwritten++;
				}
			}
			PRINT_MESSAGE("KV preconditioning garbage seed: overwrote " << overwritten
				<< " filler pages (target " << target_overwrites << ")")
		}

		static uint16_t parseRuh(const std::string& token)
		{
			const unsigned long v = std::strtoul(token.c_str(), nullptr, 10);
			if (v > 65535) {
				PRINT_ERROR("Preconditioning layout fdpRuh out of range: " << token)
			}
			return static_cast<uint16_t>(v);
		}

		static void log_plane_free_block_stats(FlashBlockManagerBase* block_manager)
		{
			if (block_manager == nullptr) {
				return;
			}
			const auto& flash = DeviceParameterSet::Flash_Parameters;
			const unsigned int channels = DeviceParameterSet::Flash_Channel_Count;
			const unsigned int chips = DeviceParameterSet::Chip_No_Per_Channel;
			const unsigned int dies = flash.Die_No_Per_Chip;
			const unsigned int planes = flash.Plane_No_Per_Die;
			unsigned int min_free = std::numeric_limits<unsigned int>::max();
			unsigned int max_free = 0;
			uint64_t sum = 0;
			uint64_t count = 0;
			for (unsigned int ch = 0; ch < channels; ch++) {
				for (unsigned int chip = 0; chip < chips; chip++) {
					for (unsigned int die = 0; die < dies; die++) {
						for (unsigned int plane = 0; plane < planes; plane++) {
							NVM::FlashMemory::PhysicalPageAddress addr;
							addr.ChannelID = static_cast<flash_channel_ID_type>(ch);
							addr.ChipID = static_cast<flash_chip_ID_type>(chip);
							addr.DieID = static_cast<flash_die_ID_type>(die);
							addr.PlaneID = static_cast<flash_plane_ID_type>(plane);
							const unsigned int pool = block_manager->GetPoolSize(addr);
							min_free = std::min(min_free, pool);
							max_free = std::max(max_free, pool);
							sum += pool;
							count++;
						}
					}
				}
			}
			const double avg = count > 0 ? static_cast<double>(sum) / static_cast<double>(count) : 0.0;
			PRINT_MESSAGE("KV preconditioning plane free blocks: min=" << (count > 0 ? min_free : 0u)
				<< " avg=" << avg << " max=" << max_free)
		}

	} // namespace

	bool ApplyKvLayoutPreconditioning(
		const std::string& layout_path,
		stream_id_type stream_id,
		LPA_type target_logical_pages,
		unsigned int page_no_per_block,
		double over_provisioning_ratio,
		AddressMappingUnitBase* address_mapping_unit,
		FlashBlockManagerBase* block_manager,
		GCAndWLUnitBase* gc_and_wl_unit,
		int& preconditioning_seed,
		std::map<LPA_type, page_status_type>& lpa_union_out,
		LPA_type& mapped_pages_out)
	{
		if (layout_path.empty()) {
			return false;
		}
		std::ifstream in(layout_path);
		if (!in.is_open()) {
			PRINT_ERROR("Cannot open Preconditioning_Layout_File: " << layout_path)
		}

		struct SwaRow {
			std::map<LPA_type, page_status_type> lpas;
		};

		std::unordered_map<uint16_t, std::map<LPA_type, page_status_type>> csa_by_ruh;
		std::vector<SwaRow> swa_rows;
		std::vector<SwaRow> i4a_rows;
		std::unordered_set<LPA_type> seen_lp;
		std::string line;
		while (std::getline(in, line)) {
			trimLineCr(line);
			if (line.empty() || line[0] == '#') {
				continue;
			}
			std::vector<std::string> cols;
			splitLine(line, ' ', cols);
			for (auto& c : cols) {
				trimToken(c);
			}
			if (cols.size() < 4) {
				PRINT_ERROR("Layout row needs start_LPA end_LPA sizeClass fdpRuh: " << line)
			}
			const LPA_type start_lpa = static_cast<LPA_type>(std::strtoull(cols[0].c_str(), nullptr, 10));
			const LPA_type end_lpa = static_cast<LPA_type>(std::strtoull(cols[1].c_str(), nullptr, 10));
			if (end_lpa < start_lpa) {
				PRINT_ERROR("Layout LPA range inverted: " << line)
			}
			const std::string size_class = cols[2];
			if (DeviceParameterSet::Enable_Plane_Aligned_KV_Placement) {
				SwaRow row;
				for (LPA_type lpa = start_lpa; lpa <= end_lpa; lpa++) {
					if (!seen_lp.insert(lpa).second) {
						PRINT_ERROR("Layout file assigns LPA " << lpa << " more than once: " << line)
					}
					lpa_union_out[lpa] = FULL_PROGRAMMED_PAGE;
					row.lpas[lpa] = FULL_PROGRAMMED_PAGE;
				}
				if (!row.lpas.empty()) {
					i4a_rows.push_back(std::move(row));
				}
				continue;
			}
			if (size_class == "SWA") {
				SwaRow row;
				for (LPA_type lpa = start_lpa; lpa <= end_lpa; lpa++) {
					if (!seen_lp.insert(lpa).second) {
						PRINT_ERROR("Layout file assigns LPA " << lpa << " more than once: " << line)
					}
					lpa_union_out[lpa] = FULL_PROGRAMMED_PAGE;
					row.lpas[lpa] = FULL_PROGRAMMED_PAGE;
				}
				if (!row.lpas.empty()) {
					swa_rows.push_back(std::move(row));
				}
			} else {
				const uint16_t ruh = parseRuh(cols[3]);
				for (LPA_type lpa = start_lpa; lpa <= end_lpa; lpa++) {
					if (!seen_lp.insert(lpa).second) {
						PRINT_ERROR("Layout file assigns LPA " << lpa << " more than once: " << line)
					}
					lpa_union_out[lpa] = FULL_PROGRAMMED_PAGE;
					csa_by_ruh[ruh][lpa] = FULL_PROGRAMMED_PAGE;
				}
			}
		}

		if (lpa_union_out.empty()) {
			PRINT_ERROR("Preconditioning layout file produced zero LPAs: " << layout_path)
		}

		const LPA_type capacity = address_mapping_unit->GetAvailableLogicalPageNo(stream_id);
		if (target_logical_pages > capacity) {
			PRINT_ERROR("KV layout target pages " << target_logical_pages
				<< " exceeds logical capacity " << capacity)
		}
		const double occupancy = static_cast<double>(target_logical_pages)
			/ static_cast<double>(capacity > 0 ? capacity : 1);
		const unsigned int block_no_per_plane = DeviceParameterSet::Flash_Parameters.Block_No_Per_Plane;
		const unsigned int gc_threshold_blocks =
			gc_and_wl_unit != nullptr
			? gc_and_wl_unit->GetMinimumNumberOfFreeBlocksBeforeGC()
			: 1u;
		const unsigned int rga_set_size = gc_and_wl_unit != nullptr
			? gc_and_wl_unit->GetGCPolicySpecificParameter()
			: 30u;
		std::vector<double> steadystate;
		buildRgaSteadyState(
			page_no_per_block,
			occupancy,
			over_provisioning_ratio,
			block_no_per_plane,
			gc_threshold_blocks,
			rga_set_size > 0 ? rga_set_size : 30u,
			steadystate);
		std::unordered_set<LPA_type> filler_lpas;

		auto* page_level = dynamic_cast<AddressMappingUnitPageLevel*>(address_mapping_unit);
		if (page_level == nullptr) {
			PRINT_ERROR("KV layout preconditioning requires AddressMappingUnitPageLevel")
		}

		const uint16_t swa_ruh = static_cast<uint16_t>(DeviceParameterSet::SWA_RUH_ID);
		if (!DeviceParameterSet::Enable_Bimodal_Placement || swa_rows.empty()) {
			for (SwaRow& row : swa_rows) {
				for (const auto& [lpa, status] : row.lpas) {
					csa_by_ruh[swa_ruh][lpa] = status;
				}
			}
		}
		const LPA_type layout_lp_count = static_cast<LPA_type>(lpa_union_out.size());
		if (layout_lp_count > target_logical_pages) {
			PRINT_ERROR("Trace layout working set (" << layout_lp_count
				<< " LPAs) exceeds preconditioning target (" << target_logical_pages
				<< "). Lower watermark_frac in run_phase1.py.")
		}
		/* Layout pages are placed before the steady-state filler. The filler
		 * allocator reserves GC free blocks and caps its own consumption.
		 * CSA and SWA placement do not, so placing them after the filler
		 * consumed the reserve and, at the stock GC threshold, emptied the
		 * EC plane pool. Placing the layout first lets the filler leave the
		 * reserve after every layout page is already mapped. */
		for (const auto& [ruh, lpa_set] : csa_by_ruh) {
			if (lpa_set.empty()) {
				continue;
			}
			std::map<LPA_type, page_status_type> lpa_list(lpa_set);
			const FDPPlacementIdentifierType ruh_placement(0, ruh);
			page_level->AllocateKvCsaPagesPreconditioning(stream_id, lpa_list, ruh_placement);
		}

		if (DeviceParameterSet::Enable_Bimodal_Placement && !swa_rows.empty()) {
			const FDPPlacementIdentifierType swa_placement(0, swa_ruh);
			for (SwaRow& row : swa_rows) {
				page_level->AllocateKvSwSuperpagePreconditioning(stream_id, row.lpas, swa_placement);
			}
		}
		if (DeviceParameterSet::Enable_Plane_Aligned_KV_Placement && !i4a_rows.empty()) {
			const FDPPlacementIdentifierType i4a_placement(0, 0);
			for (SwaRow& row : i4a_rows) {
				page_level->AllocateKvSwSuperpagePreconditioning(stream_id, row.lpas, i4a_placement);
			}
		}

		auto* fdp_mgr = dynamic_cast<FlashBlockManagerFDP*>(block_manager);
		if (fdp_mgr == nullptr) {
			PRINT_ERROR("KV layout preconditioning requires FlashBlockManagerFDP")
		}
		fdp_mgr->SealOpenDataFrontiersPreconditioning();

		const LPA_type filler_target = target_logical_pages > layout_lp_count
			? target_logical_pages - layout_lp_count
			: 0;
		if (filler_target > 0) {
			std::vector<LPA_type> candidates;
			for (LPA_type lpa = 0; lpa < capacity; lpa++) {
				if (seen_lp.find(lpa) == seen_lp.end()) {
					candidates.push_back(lpa);
				}
			}
			std::mt19937 rng(static_cast<uint32_t>(preconditioning_seed ^ 0x5eedU));
			std::shuffle(candidates.begin(), candidates.end(), rng);
			const LPA_type take = std::min(filler_target, static_cast<LPA_type>(candidates.size()));
			std::map<LPA_type, page_status_type> filler_lp;
			for (LPA_type i = 0; i < take; i++) {
				const LPA_type lpa = candidates[static_cast<std::size_t>(i)];
				filler_lp[lpa] = FULL_PROGRAMMED_PAGE;
				lpa_union_out[lpa] = FULL_PROGRAMMED_PAGE;
				seen_lp.insert(lpa);
				filler_lpas.insert(lpa);
			}
			if (!filler_lp.empty()) {
				const FDPPlacementIdentifierType cold_bg_placement(0, 1);
				page_level->AllocateAddressPreconditioning(
					stream_id, filler_lp, steadystate, cold_bg_placement, preconditioning_seed);
			}
			if (!filler_lpas.empty()) {
				seed_filler_block_garbage(page_level, stream_id, filler_lpas, preconditioning_seed);
			}
		}

		const bool seed_layout_overwrite_garbage = seed_mapped_garbage_for_all_ablations()
			|| (DeviceParameterSet::Enable_Bimodal_Placement && !swa_rows.empty());
		if (seed_layout_overwrite_garbage) {
			std::map<LPA_type, page_status_type> layout_only;
			for (const auto& [lpa, status] : lpa_union_out) {
				if (filler_lpas.find(lpa) == filler_lpas.end()) {
					layout_only[lpa] = status;
				}
			}
			seed_mapped_overwrite_garbage(page_level, stream_id, layout_only, preconditioning_seed, 1);
		}

		const LPA_type verify_target = target_logical_pages;
		mapped_pages_out = address_mapping_unit->VerifyPreconditionedState(stream_id, verify_target);

		log_plane_free_block_stats(block_manager);
		log_plane_gc_victim_stats(gc_and_wl_unit, block_manager);

		const double mapped_frac = static_cast<double>(mapped_pages_out)
			/ static_cast<double>(capacity > 0 ? capacity : 1);
		PRINT_MESSAGE("KV layout preconditioning stream " << stream_id << ": "
			<< layout_lp_count << " layout LPAs from " << layout_path
			<< ", target " << target_logical_pages << " LPAs, mapped " << mapped_pages_out
			<< " (" << (mapped_frac * 100.0) << "% of logical capacity)")

		(void)gc_and_wl_unit;
		(void)occupancy;
		return true;
	}
} // namespace SSD_Components