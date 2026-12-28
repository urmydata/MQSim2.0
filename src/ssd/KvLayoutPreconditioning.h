#ifndef KV_LAYOUT_PRECONDITIONING_H
#define KV_LAYOUT_PRECONDITIONING_H

#include <map>
#include <string>
#include <vector>

#include "../sim/Sim_Defs.h"
#include "AddressMappingUnitBase.h"
#include "FDPPlacementIdentifierType.h"
#include "FlashBlockManagerBase.h"
#include "GCAndWLUnitBase.h"
#include "Stats.h"

namespace SSD_Components
{
	/* Load Bob layout file and precondition LPAs per RUH. Returns false if path empty. */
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
		LPA_type& mapped_pages_out);
}

#endif