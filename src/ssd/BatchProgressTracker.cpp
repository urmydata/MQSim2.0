#include "BatchProgressTracker.h"
#include "UserRequest.h"
#include "NVMTransactionFlashRD.h"
#include "../sim/Engine.h"

namespace SSD_Components
{
	namespace
	{
		constexpr sim_time_type kCompletedBatchRetentionNs = 300000000000ULL; // 300s sim time
		constexpr std::size_t kMaxRetainedBatchRecords = 50000;
	}

	BatchRegistry::~BatchRegistry()
	{
		for (auto& p : batches_) {
			delete p.second;
		}
		batches_.clear();
	}

	BatchProgressTracker* BatchRegistry::Acquire(uint64_t batchId)
	{
		if (batchId == 0) {
			return nullptr;
		}
		auto it = batches_.find(batchId);
		if (it == batches_.end()) {
			auto* t = new BatchProgressTracker();
			t->batchId = batchId;
			batches_[batchId] = t;
			return t;
		}
		return it->second;
	}

	const BatchProgressTracker* BatchRegistry::Find(uint64_t batchId) const
	{
		if (batchId == 0) {
			return nullptr;
		}
		auto it = batches_.find(batchId);
		return it == batches_.end() ? nullptr : it->second;
	}

	void BatchRegistry::OnRequestArrived(UserRequest* r)
	{
		if (r == nullptr || r->kvBatchId == 0) {
			return;
		}
		BatchProgressTracker* b = Acquire(r->kvBatchId);
		if (b->openRequests == 0) {
			b->firstArrival = Simulator->Time();
			b->arrivedReadPages = 0;
			b->completedReadPages = 0;
			b->lastClosedAt = 0;
		}
		b->openRequests++;
		PruneCompletedBatches();
	}

	void BatchRegistry::OnReadPageCompleted(UserRequest* r)
	{
		if (r == nullptr || r->kvBatchId == 0) {
			return;
		}
		OnReadPageCompletedByBatchId(r->kvBatchId);
	}

	void BatchRegistry::OnReadPageCompletedByBatchId(uint64_t batchId)
	{
		if (batchId == 0) {
			return;
		}
		auto it = batches_.find(batchId);
		if (it == batches_.end()) {
			return;
		}
		it->second->completedReadPages++;
	}

	void BatchRegistry::OnRequestCompleted(UserRequest* r)
	{
		if (r == nullptr || r->kvBatchId == 0) {
			return;
		}
		auto it = batches_.find(r->kvBatchId);
		if (it == batches_.end()) {
			return;
		}
		BatchProgressTracker* b = it->second;
		if (b->openRequests > 0) {
			b->openRequests--;
		}
		if (b->openRequests == 0) {
			b->arrivedReadPages = 0;
			b->completedReadPages = 0;
			b->lastClosedAt = Simulator->Time();
			b->firstArrival = 0;
		}
	}

	void BatchRegistry::PruneCompletedBatches()
	{
		if (batches_.size() <= kMaxRetainedBatchRecords) {
			return;
		}
		const sim_time_type now = Simulator->Time();
		for (auto it = batches_.begin(); it != batches_.end();) {
			const BatchProgressTracker* b = it->second;
			if (b->openRequests == 0 && b->lastClosedAt != 0
				&& now >= b->lastClosedAt
				&& (now - b->lastClosedAt) >= kCompletedBatchRetentionNs) {
				delete b;
				it = batches_.erase(it);
			} else {
				++it;
			}
		}
	}

	void BatchRegistry::ReleaseIfDone(uint64_t batchId)
	{
		(void)batchId;
	}
}