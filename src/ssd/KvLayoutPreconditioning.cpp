#include "KvLayoutPreconditioning.h"

#include <fstream>
#include <algorithm>
#include <limits>
#include <random>
#include <unordered_map>
#include <unordered_set>
#include <vector>

#include "../nvm_chip/FlashMemory/PhysicalPageAddress.h"
#include "../utils/StringTools.h"
#include "AddressMappingUnitPageLevel.h"
#include "DeviceParameterSet.h"

namespace SSD_Components
{
	namespace
	{
		static void buildStreamingSteadyState(unsigned int page_no_per_block, double rho,
			std::vector<double>& out)
		{
			out.clear();
			out.resize(page_no_per_block + 1, 0.0);
			if (page_no_per_block == 0) {
				out[0] = 1.0;
				return;
			}
			out[0] = 1.0 - rho;
			out[page_no_per_block] = rho;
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

		static void trimToken(std::string& c)
		{
			while (!c.empty() && std::isspace(static_cast<unsigned char>(c.back()))) {
				c.pop_back();
			}
			while (!c.empty() && std::isspace(static_cast<unsigned char>(c.front()))) {
				c.erase(c.begin());
			}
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
		std::unordered_set<LPA_type> seen_lp;
		std::string line;
		while (std::getline(in, line)) {
			Utils::HelperFunctions::RemoveCr(line);
			if (line.empty() || line[0] == '#') {
				continue;
			}
			std::vector<std::string> cols;
			Utils::HelperFunctions::Tokenize(line, ' ', cols);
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
		const double rho = occupancy * (1.0 - over_provisioning_ratio);
		std::vector<double> steadystate;
		buildStreamingSteadyState(page_no_per_block, rho, steadystate);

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
			}
			if (!filler_lp.empty()) {
				const FDPPlacementIdentifierType cold_bg_placement(0, 1);
				page_level->AllocateAddressPreconditioning(
					stream_id, filler_lp, steadystate, cold_bg_placement, preconditioning_seed);
			}
		}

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

		const LPA_type verify_target = target_logical_pages > layout_lp_count
			? target_logical_pages
			: layout_lp_count;
		mapped_pages_out = address_mapping_unit->VerifyPreconditionedState(stream_id, verify_target);

		log_plane_free_block_stats(block_manager);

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