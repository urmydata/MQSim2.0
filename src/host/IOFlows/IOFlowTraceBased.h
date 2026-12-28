#ifndef IOFLOWTRACEBASED_H
#define IOFLOWTRACEBASED_H

#include <string>
#include <iostream>
#include <fstream>
#include <unordered_map>
#include <vector>
#include "IOFlowBase.h"
#include "ASCII_Trace_Definition.h"
#include "../../storage_subsystem/StreamParameterSet.h"
#include "../../ssd/KvWorkloadHints.h"

namespace Host_Components
{
class IOFlowTraceBased : public IOFlowBase
{
public:
	IOFlowTraceBased(const sim_object_id_type &name, uint16_t flow_id, LHA_type start_lsa_on_device, LHA_type end_lsa_on_device, uint16_t io_queue_id,
						uint16_t nvme_submission_queue_size, uint16_t nvme_completion_queue_size, IOFlowPriorityClass::Priority priority_class, double initial_occupancy_ratio,
						std::string trace_file_path, Trace_Time_Unit time_unit, unsigned int total_replay_count, unsigned int percentage_to_be_simulated,
						HostInterface_Types SSD_device_type, Communication_Components::PCIeRootComplex *pcie_root_complex, SATAHBA *sata_hba,
						bool enabled_logging, sim_time_type logging_period, std::string logging_file_path, uint16_t fdpReclaimGroupIdentifier,
		uint16_t fdpPlacementHandle,
		int printPlaceHolder, 
		ConsolePrint* consolePrint,
		Host_Completion_Check_Mode host_completion_check_mode = Host_Completion_Check_Mode::POLLING,
		sim_time_type host_completion_check_delay = 0,
		sim_time_type host_request_submission_delay = 0);
	void ConfigureKvTraceFlow(const std::string& sidecar_path, bool enable_batch_logging, const std::string& batch_log_path);
	~IOFlowTraceBased();
	HostIORequest *GenerateNextRequest();
	void StartSimulation();
	void ValidateSimulationConfig();
	void ExecuteSimulatorEvent(MQSimEngine::SimEvent *);
	void GetStatistics(Utils::WorkloadStatistics &stats);
private:
	struct KvSidecarRow
	{
		uint64_t batchId = 0;
		SSD_Components::KvSizeClass sizeClass = SSD_Components::KvSizeClass::OTHER;
		uint16_t fdpRuh = 65535;
	};

	unsigned int percentage_to_be_simulated;
	std::string trace_file_path;
	std::ifstream trace_file;
	unsigned int total_replay_no, replay_counter;
	unsigned int total_requests_in_file;
	std::vector<std::string> current_trace_line;
	sim_time_type time_offset;

	std::string sidecar_file_path_;
	std::vector<KvSidecarRow> sidecar_rows_;
	size_t sidecar_index_ = 0;
	uint64_t max_batch_id_ = 0;
	bool enable_batch_logging_ = false;
	std::string batch_log_path_;
	std::ofstream kv_request_log_;
	std::ofstream kv_batch_log_;
	unsigned long kv_request_seq_ = 0;
	std::unordered_map<uint64_t, unsigned int> batch_expected_;
	std::unordered_map<uint64_t, unsigned int> batch_expected_base_;
	std::unordered_map<uint64_t, unsigned int> batch_completed_;
	std::unordered_map<uint64_t, unsigned int> batch_read_;
	std::unordered_map<uint64_t, unsigned int> batch_write_;
	std::unordered_map<uint64_t, unsigned int> batch_trim_;
	std::unordered_map<uint64_t, sim_time_type> batch_first_arrival_;
	std::unordered_map<uint64_t, sim_time_type> batch_last_completion_;

	static SSD_Components::KvSizeClass ParseSizeClass(const std::string& token);
	void LoadSidecar();
	void OpenBatchLogs();
	void LogKvRequestRow(const HostIORequest* request, sim_time_type device_response_ns, sim_time_type end_to_end_ns);
	void UpdateBatchOnRequest(const HostIORequest* request);
	void UpdateBatchOnCompletion(const HostIORequest* request, sim_time_type completion_ns);
	void FlushIncompleteBatches();

	void nvmeConsumeIoRequest(CompletionQueueEntry*);
	void sataConsumeIoRequest(HostIORequest*);
};
} // namespace Host_Components

#endif // !IOFLOWTRACEBASED_H