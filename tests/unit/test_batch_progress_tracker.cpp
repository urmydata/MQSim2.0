#include "../../src/ssd/BatchProgressTracker.h"
#include "../../src/ssd/UserRequest.h"
#include <cassert>

using namespace SSD_Components;

static void test_acquire_and_complete()
{
	BatchRegistry reg;
	UserRequest r;
	r.kvBatchId = 42;
	reg.OnRequestArrived(&r);
	const BatchProgressTracker* b = reg.Find(42);
	assert(b != nullptr);
	assert(b->openRequests == 1);
	reg.OnRequestCompleted(&r);
	assert(reg.Find(42) == nullptr);
}

int main()
{
	test_acquire_and_complete();
	return 0;
}