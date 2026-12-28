#ifndef BATCH_PROGRESS_TRACKER_H
#define BATCH_PROGRESS_TRACKER_H

#include <cstdint>
#include <unordered_map>
#include "../sim/Sim_Defs.h"

namespace SSD_Components
{
	class UserRequest;

	struct BatchProgressTracker
	{
		uint64_t batchId = 0;
		unsigned int arrivedReadPages = 0;
		unsigned int completedReadPages = 0;
		unsigned int openRequests = 0;
		sim_time_type firstArrival = 0;
		sim_time_type lastClosedAt = 0;
	};

	class BatchRegistry
	{
	public:
		BatchRegistry() = default;
		~BatchRegistry();
		BatchProgressTracker* Acquire(uint64_t batchId);
		const BatchProgressTracker* Find(uint64_t batchId) const;
		void OnRequestArrived(UserRequest* r);
		void OnReadPageCompleted(UserRequest* r);
		void OnReadPageCompletedByBatchId(uint64_t batchId);
		void OnRequestCompleted(UserRequest* r);
		void ReleaseIfDone(uint64_t batchId);

	private:
		void PruneCompletedBatches();
		std::unordered_map<uint64_t, BatchProgressTracker*> batches_;
	};
}

#endif