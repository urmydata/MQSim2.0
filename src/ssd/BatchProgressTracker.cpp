#include "BatchProgressTracker.h"
#include "UserRequest.h"
#include "NVMTransactionFlashRD.h"
#include "../sim/Engine.h"

namespace SSD_Components
{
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
		for (auto it = batches_.begin(); it != batches_.end(); ) {
			if (it->first != r->kvBatchId && it->second->openRequests == 0) {
				delete it->second;
				it = batches_.erase(it);
			} else {
				++it;
			}
		}
		BatchProgressTracker* b = Acquire(r->kvBatchId);
		if (b->openRequests == 0) {
			b->firstArrival = Simulator->Time();
		}
		b->openRequests++;
	}

	void BatchRegistry::OnReadPageCompleted(UserRequest* r)
	{
		if (r == nullptr || r->kvBatchId == 0) {
			return;
		}
		auto it = batches_.find(r->kvBatchId);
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
	}

	void BatchRegistry::ReleaseIfDone(uint64_t batchId)
	{
		(void)batchId;
	}
}