#include "KvLayoutPreconditioning.h"

#include <fstream>
#include <unordered_map>

#include "../utils/StringTools.h"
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

		std::unordered_map<uint16_t, std::map<LPA_type, page_status_type>> by_ruh;
		std::string line;
		while (std::getline(in, line)) {
			Utils::HelperFunctions::RemoveCr(line);
			if (line.empty() || line[0] == '#') {
				continue;
			}
			std::vector<std::string> cols;
			Utils::HelperFunctions::Tokenize(line, ' ', cols);
			// Trim delimiter artifacts from MQSim Tokenize (tokens may end with space).
			for (auto& c : cols) {
				while (!c.empty() && std::isspace(static_cast<unsigned char>(c.back()))) {
					c.pop_back();
				}
				while (!c.empty() && std::isspace(static_cast<unsigned char>(c.front()))) {
					c.erase(c.begin());
				}
			}
			if (cols.size() < 4) {
				PRINT_ERROR("Layout row needs start_LPA end_LPA sizeClass fdpRuh: " << line)
			}
			const LPA_type start_lpa = static_cast<LPA_type>(std::strtoull(cols[0].c_str(), nullptr, 10));
			const LPA_type end_lpa = static_cast<LPA_type>(std::strtoull(cols[1].c_str(), nullptr, 10));
			if (end_lpa < start_lpa) {
				PRINT_ERROR("Layout LPA range inverted: " << line)
			}
			const uint16_t ruh = parseRuh(cols[3]);
			if (ruh > 9 && ruh != DeviceParameterSet::SWA_RUH_ID) {
				// Allow SWA_RUH_ID default 2; host handles are 0..9.
			}
			auto& bucket = by_ruh[ruh];
			for (LPA_type lpa = start_lpa; lpa <= end_lpa; lpa++) {
				bucket[lpa] = FULL_PROGRAMMED_PAGE;
				lpa_union_out[lpa] = FULL_PROGRAMMED_PAGE;
			}
		}

		if (lpa_union_out.empty()) {
			PRINT_ERROR("Preconditioning layout file produced zero LPAs: " << layout_path)
		}

		if (DeviceParameterSet::Enable_Bimodal_Placement) {
			// Layout is mandatory when bimodal is on (Bob §2.5).
		}

		const LPA_type capacity = address_mapping_unit->GetAvailableLogicalPageNo(stream_id);
		const double occupancy = static_cast<double>(lpa_union_out.size())
			/ static_cast<double>(capacity > 0 ? capacity : 1);
		const double rho = occupancy * (1.0 - over_provisioning_ratio);
		std::vector<double> steadystate;
		buildStreamingSteadyState(page_no_per_block, rho, steadystate);

		LPA_type total_mapped = 0;
		for (const auto& [ruh, lpa_set] : by_ruh) {
			if (lpa_set.empty()) {
				continue;
			}
			const FDPPlacementIdentifierType placement(0, ruh);
			address_mapping_unit->AllocateAddressPreconditioning(
				stream_id,
				const_cast<std::map<LPA_type, page_status_type>&>(lpa_set),
				steadystate,
				placement,
				preconditioning_seed++);
			total_mapped += static_cast<LPA_type>(lpa_set.size());
		}

		mapped_pages_out = address_mapping_unit->VerifyPreconditionedState(
			stream_id, static_cast<LPA_type>(lpa_union_out.size()));

		PRINT_MESSAGE("KV layout preconditioning stream " << stream_id << ": "
			<< lpa_union_out.size() << " LPAs from " << layout_path
			<< ", mapped " << mapped_pages_out)

		(void)gc_and_wl_unit;
		return true;
	}
}