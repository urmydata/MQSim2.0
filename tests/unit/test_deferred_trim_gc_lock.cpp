// Deferred TRIM must fire when a deallocate hits an LPA locked for GC.
//
// InvalidateLpa queues the LPA only when Enable_Deferred_TRIM is on and
// isLpaLockedForGc is true. RemoveBarrierForAccessingLpa then applies it.
// This test drives that production path on a real AddressMappingUnitPageLevel:
//
//   * unlocked TRIM does not enqueue;
//   * locked TRIM with the flag off is dropped and counted;
//   * locked TRIM with the flag on enqueues;
//   * unlocking the LPA applies the deferred TRIM exactly once.
#include <iostream>
#include <memory>
#include <string>
#include <vector>

#include "AddressMappingUnitPageLevel.h"
#include "FlashBlockManagerMultiStream.h"
#include "FTL.h"
#include "TSUBase.h"
#include "Stats.h"
#include "DeviceParameterSet.h"

#include "../utils/LogicalAddressPartitioningUnit.h"
#include "../sim/Engine.h"

using SSD_Components::AddressMappingUnitPageLevel;
using SSD_Components::DeviceStats;
using SSD_Components::FTL;
using SSD_Components::Flash_Plane_Allocation_Scheme_Type;
using SSD_Components::FlashBlockManagerMultiStream;
using SSD_Components::TSUBase;
using Utils::LogicalAddressPartition;

namespace {

int failures = 0;

void check(bool condition, const std::string& what, const std::string& detail = "")
{
	if (condition) {
		std::cout << "  PASS  " << what << std::endl;
	} else {
		std::cout << "  FAIL  " << what << std::endl;
		if (!detail.empty()) {
			std::cout << "          " << detail << std::endl;
		}
		++failures;
	}
}

const unsigned int kStreams = 1, kChannels = 1, kChips = 1, kDies = 1, kPlanes = 1;
const unsigned int kBlocks = 64, kPages = 128, kSectorsPerPage = 8;
const double kOverprovisioning = 0.1;

std::vector<std::vector<flash_channel_ID_type>> assignAll(unsigned int count)
{
	std::vector<std::vector<flash_channel_ID_type>> out;
	std::vector<flash_channel_ID_type> one;
	for (unsigned int i = 0; i < count; i++) {
		one.push_back((flash_channel_ID_type)i);
	}
	out.push_back(one);
	return out;
}

LogicalAddressPartition partitionForDevice()
{
	return LogicalAddressPartition(HostInterface_Types::NVME, kStreams,
		kChannels, kChips, kDies, kPlanes,
		assignAll(kChannels), assignAll(kChips), assignAll(kDies), assignAll(kPlanes),
		kBlocks, kPages, kSectorsPerPage, kOverprovisioning);
}

std::vector<std::unique_ptr<DeviceStats>> stats_pool;

DeviceStats& newDeviceStats()
{
	stats_pool.push_back(std::unique_ptr<DeviceStats>(new DeviceStats()));
	return *stats_pool.back();
}

class StubTsu : public TSUBase
{
public:
	StubTsu(FTL* ftl)
		: TSUBase("trim.tsu", ftl, /*controller*/ nullptr,
			SSD_Components::Flash_Scheduling_Type::OUT_OF_ORDER,
			Flash_Technology_Type::SLC, kChannels, kChips, kDies, kPlanes,
			/*eraseSuspension*/ false, /*programSuspension*/ false,
			/*oneShotProgramming*/ false, 0, 0, 0) {}
	void Schedule() override {}
	void StartSimulation() override {}
	void ValidateSimulationConfig() override {}
	void ExecuteSimulatorEvent(MQSimEngine::SimEvent*) override {}
	unsigned int GetTotalUserQueueDepthInSectors() const override { return 0; }
	unsigned int GetChipQueueLoad(flash_channel_ID_type, flash_chip_ID_type) const override { return 0; }
	bool HasOutstandingTransactions() const override { return false; }
protected:
	bool serviceReadTransaction(NVM::FlashMemory::FlashChip*) override { return false; }
	bool serviceWriteTransaction(NVM::FlashMemory::FlashChip*) override { return false; }
	bool serviceEraseTransaction(NVM::FlashMemory::FlashChip*) override { return false; }
};

class AmuProbe : public AddressMappingUnitPageLevel
{
public:
	AmuProbe(FTL* ftl, SSD_Components::FlashBlockManagerBase* bm, DeviceStats& stats)
		: AddressMappingUnitPageLevel("trim.amu", ftl, /*phy*/ nullptr, bm,
			/*ideal_mapping_table*/ false, /*cmt_capacity*/ 1024 * 1024,
			Flash_Plane_Allocation_Scheme_Type::CWDP, kStreams,
			kChannels, kChips, kDies, kPlanes,
			assignAll(kChannels), assignAll(kChips), assignAll(kDies), assignAll(kPlanes),
			kBlocks, kPages, kSectorsPerPage, kSectorsPerPage * SECTOR_SIZE_IN_BYTE,
			kOverprovisioning, /*fdpEnabled*/ false, stats, partitionForDevice()) {}
	DeviceStats& stats() { return device_stats_; }
};

}  // namespace

int main()
{
	DeviceStats& ftl_stats = newDeviceStats();
	FTL ftl("trim.ftl", /*data_cache*/ nullptr, kChannels, kChips, kDies, kPlanes,
		kBlocks, kPages, kSectorsPerPage, /*read_latency*/ 1000, /*program_latency*/ 10000,
		kOverprovisioning, /*max_erase*/ 1000, /*seed*/ 1, ftl_stats);
	FlashBlockManagerMultiStream bm(nullptr, 1000, kStreams,
		kChannels, kChips, kDies, kPlanes, kBlocks, kPages);
	StubTsu tsu(&ftl);
	DeviceStats& amu_stats = newDeviceStats();
	AmuProbe amu(&ftl, &bm, amu_stats);
	ftl.BlockManager = &bm;
	ftl.TSU = &tsu;
	ftl.Address_Mapping_Unit = &amu;

	const LPA_type unlocked = 3;
	const LPA_type locked = 7;

	DeviceParameterSet::Enable_Deferred_TRIM = true;
	amu.InvalidateLpa(0, unlocked);
	check(amu.stats().KV_Trim_Invalidate_Calls == 1,
		"unlocked TRIM reaches InvalidateLpa");
	check(amu.stats().KV_Deferred_Trim_Enqueued == 0,
		"unlocked TRIM does not enqueue a deferred TRIM");
	check(amu.stats().KV_Trim_GcLock_Hits == 0,
		"unlocked TRIM does not count a GC-lock hit");

	DeviceParameterSet::Enable_Deferred_TRIM = false;
	amu.SetBarrierForAccessingLpa(0, locked);
	amu.InvalidateLpa(0, locked);
	check(amu.stats().KV_Trim_GcLock_Hits == 1,
		"locked TRIM counts a GC-lock hit even when deferred TRIM is off");
	check(amu.stats().KV_Trim_GcLock_Dropped == 1,
		"locked TRIM with deferred TRIM off is dropped");
	check(amu.stats().KV_Deferred_Trim_Enqueued == 0,
		"locked TRIM with deferred TRIM off does not enqueue");
	amu.RemoveBarrierForAccessingLpa(0, locked);
	check(amu.stats().KV_Deferred_Trim_Applied == 0,
		"unlocking after a dropped TRIM does not apply a deferred TRIM");

	DeviceParameterSet::Enable_Deferred_TRIM = true;
	amu.SetBarrierForAccessingLpa(0, locked);
	amu.InvalidateLpa(0, locked);
	check(amu.stats().KV_Deferred_Trim_Enqueued == 1,
		"locked TRIM with deferred TRIM on enqueues");
	check(amu.stats().KV_Deferred_Trim_Applied == 0,
		"deferred TRIM is not applied while the LPA stays locked");
	amu.RemoveBarrierForAccessingLpa(0, locked);
	check(amu.stats().KV_Deferred_Trim_Applied == 1,
		"unlocking the LPA applies the deferred TRIM");
	check(amu.stats().KV_Deferred_Trim_Superseded == 0,
		"deferred TRIM with no later write is not superseded");

	std::cout << (failures == 0 ? "RESULT: PASS" : "RESULT: FAIL") << std::endl;
	return failures == 0 ? 0 : 1;
}
