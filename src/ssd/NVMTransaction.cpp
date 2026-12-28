#include "NVMTransaction.h"
#include "UserRequest.h"

namespace SSD_Components
{
	void NVMTransaction::copyKvMetadataFromUserRequest(const UserRequest* user_request)
	{
		if (user_request == nullptr) {
			return;
		}
		kvUserRequestId = user_request->ID;
		kvBatchId = user_request->kvBatchId;
		kvSizeClass = user_request->kvSizeClass;
		kvUserRequestSizeInByte = user_request->sizeInByte;
	}
}