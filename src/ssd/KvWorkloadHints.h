#ifndef KV_WORKLOAD_HINTS_H
#define KV_WORKLOAD_HINTS_H

#include <cstdint>

namespace SSD_Components
{
	enum class KvSizeClass : uint8_t
	{
		CSA = 0,
		SWA = 1,
		OTHER = 2
	};
}

#endif