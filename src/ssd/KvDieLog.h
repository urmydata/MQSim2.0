#ifndef KV_DIE_LOG_H
#define KV_DIE_LOG_H

#include <cstdlib>
#include <fstream>
#include <mutex>
#include <string>
#include "../sim/Engine.h"
#include "NVMTransactionFlash.h"
#include "NVMTransactionFlashRD.h"

namespace SSD_Components
{
	/* Observational die timeline. Enabled only when MQSIM_KV_DIE_LOG is set.
	 * Does not change scheduling or the result XML. */
	inline void kvDieLog(const char* event, const NVMTransactionFlash* tr, int chip_status, int die_free)
	{
		const char* path = std::getenv("MQSIM_KV_DIE_LOG");
		if (path == nullptr || path[0] == '\0' || tr == nullptr) {
			return;
		}
		const unsigned long long now_gate = Simulator->Time();
		const char* t0s = std::getenv("MQSIM_KV_DIE_LOG_T0");
		const char* t1s = std::getenv("MQSIM_KV_DIE_LOG_T1");
		if (t0s != nullptr && t0s[0] != '\0' && now_gate < std::strtoull(t0s, nullptr, 10)) {
			return;
		}
		if (t1s != nullptr && t1s[0] != '\0' && now_gate > std::strtoull(t1s, nullptr, 10)) {
			return;
		}
		static std::mutex mu;
		static std::ofstream out;
		static bool opened = false;
		std::lock_guard<std::mutex> lock(mu);
		if (!opened) {
			out.open(path, std::ios::out | std::ios::trunc);
			if (out.is_open()) {
				out << "time_ns,event,source,type,channel,chip,die,plane,lpa,"
					"request_id,batch_id,chip_status,die_free,queue_wait_ns\n";
			}
			opened = true;
		}
		if (!out.is_open()) {
			return;
		}
		const char* source = "OTHER";
		switch (tr->source) {
		case Transaction_Source_Type::USERIO: source = "USERIO"; break;
		case Transaction_Source_Type::CACHE: source = "CACHE"; break;
		case Transaction_Source_Type::GC_WL: source = "GC"; break;
		case Transaction_Source_Type::MAPPING: source = "MAPPING"; break;
		}
		const char* type = "OTHER";
		switch (tr->type) {
		case Transaction_Type::READ: type = "READ"; break;
		case Transaction_Type::WRITE: type = "WRITE"; break;
		case Transaction_Type::ERASE: type = "ERASE"; break;
		default: break;
		}
		std::string request_id = "0";
		unsigned long long batch_id = 0;
		if (tr->type == Transaction_Type::READ
			&& tr->userIORequest != nullptr
			&& static_cast<const NVMTransactionFlashRD*>(tr)->RelatedWrite == nullptr) {
			request_id = tr->userIORequest->ID;
			batch_id = tr->userIORequest->kvBatchId;
		}
		const unsigned long long now = Simulator->Time();
		const unsigned long long wait = (tr->issueTime != 0 && now >= tr->issueTime)
			? (now - tr->issueTime) : 0;
		out << now << "," << event << "," << source << "," << type << ","
			<< tr->address.ChannelID << "," << tr->address.ChipID << ","
			<< tr->address.DieID << "," << tr->address.PlaneID << ","
			<< tr->LPA << "," << request_id << "," << batch_id << ","
			<< chip_status << "," << die_free << "," << wait << "\n";
	}
}

#endif
