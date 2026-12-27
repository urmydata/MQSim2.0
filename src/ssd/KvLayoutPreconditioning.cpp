#include "KvLayoutPreconditioning.h"

#include <fstream>
#include <unordered_map>
#include <unordered_set>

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
		unsigned int page_no_per_block,
		double over_provisioning_ratio,
		AddressMappingUnitBase* address_mapping_unit,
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
		const double occupancy = static_cast<double>(lpa_union_out.size())
			/ static_cast<double>(capacity > 0 ? capacity : 1);
		const double rho = occupancy * (1.0 - over_provisioning_ratio);
		std::vector<double> steadystate;
		buildStreamingSteadyState(page_no_per_block, rho, steadystate);

		auto* page_level = dynamic_cast<AddressMappingUnitPageLevel*>(address_mapping_unit);
		if (page_level == nullptr) {
			PRINT_ERROR("KV layout preconditioning requires AddressMappingUnitPageLevel")
		}

		const uint16_t swa_ruh = static_cast<uint16_t>(DeviceParameterSet::SWA_RUH_ID);
		std::map<LPA_type, page_status_type> all_csa_lpas;
		std::unordered_map<LPA_type, uint16_t> csa_lpa_to_ruh;
		for (const auto& [ruh, lpa_set] : csa_by_ruh) {
			for (const auto& [lpa, status] : lpa_set) {
				all_csa_lpas[lpa] = status;
				csa_lpa_to_ruh[lpa] = ruh;
			}
		}
		if (!DeviceParameterSet::Enable_Bimodal_Placement || swa_rows.empty()) {
			for (SwaRow& row : swa_rows) {
				for (const auto& [lpa, status] : row.lpas) {
					all_csa_lpas[lpa] = status;
					csa_lpa_to_ruh[lpa] = swa_ruh;
				}
			}
		}
		if (!all_csa_lpas.empty()) {
			std::map<LPA_type, page_status_type> lpa_list(all_csa_lpas);
			const FDPPlacementIdentifierType shared_placement(0, 0);
			address_mapping_unit->AllocateAddressPreconditioning(
				stream_id,
				lpa_list,
				steadystate,
				shared_placement,
				preconditioning_seed++);
			page_level->AnnotateLayoutFdpRuh(stream_id, csa_lpa_to_ruh);
			page_level->StampLayoutPhysicalRuhFromGmt(stream_id, csa_lpa_to_ruh);
		}

		if (DeviceParameterSet::Enable_Bimodal_Placement && !swa_rows.empty()) {
			const FDPPlacementIdentifierType swa_placement(0, swa_ruh);
			for (SwaRow& row : swa_rows) {
				page_level->AllocateKvSwSuperpagePreconditioning(stream_id, row.lpas, swa_placement);
			}
		}

		mapped_pages_out = address_mapping_unit->VerifyPreconditionedState(
			stream_id, static_cast<LPA_type>(lpa_union_out.size()));

		const double mapped_frac = static_cast<double>(mapped_pages_out)
			/ static_cast<double>(capacity > 0 ? capacity : 1);
		PRINT_MESSAGE("KV layout preconditioning stream " << stream_id << ": "
			<< lpa_union_out.size() << " layout LPAs from " << layout_path
			<< ", mapped " << mapped_pages_out << " (" << (mapped_frac * 100.0) << "% of logical capacity)")

		(void)gc_and_wl_unit;
		(void)occupancy;
		return true;
	}
} // namespace SSD_Components