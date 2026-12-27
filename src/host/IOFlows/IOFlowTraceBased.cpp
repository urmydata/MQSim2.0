#include "IOFlowTraceBased.h"
#include "ASCII_Trace_Definition.h"
#include "../../utils/StringTools.h"
#include "../../utils/DistributionTypes.h"
#include "../../sim/Engine.h"
#include <algorithm>
#include <cctype>

namespace Host_Components
{
IOFlowTraceBased::IOFlowTraceBased(const sim_object_id_type &name, uint16_t flow_id, LHA_type start_lsa_on_device, LHA_type end_lsa_on_device, uint16_t io_queue_id,
										 uint16_t nvme_submission_queue_size, uint16_t nvme_completion_queue_size, IOFlowPriorityClass::Priority priority_class, double initial_occupancy_ratio,
										 std::string trace_file_path, Trace_Time_Unit, unsigned int total_replay_count, unsigned int percentage_to_be_simulated,
										 HostInterface_Types SSD_device_type, Communication_Components::PCIeRootComplex *pcie_root_complex, SATAHBA *sata_hba,
										 bool enabled_logging,
	sim_time_type logging_period,
	std::string logging_file_path,
	uint16_t fdpReclaimGroupIdentifier,
	uint16_t fdpPlacementHandle,
	int printPlaceHolder,
	ConsolePrint* consolePrint,
	Host_Completion_Check_Mode host_completion_check_mode,
	sim_time_type host_completion_check_delay,
	sim_time_type host_request_submission_delay)
	: IOFlowBase(
		name,
		flow_id,
		start_lsa_on_device,
		end_lsa_on_device,
		io_queue_id,
		nvme_submission_queue_size,
		nvme_completion_queue_size,
		priority_class,
		0,
		initial_occupancy_ratio,
		0,
		SSD_device_type,
		pcie_root_complex,
		sata_hba,
		enabled_logging,
		logging_period,
		logging_file_path,
		fdpReclaimGroupIdentifier,
		fdpPlacementHandle,
		printPlaceHolder,
		consolePrint,
		host_completion_check_mode,
		host_completion_check_delay,
		host_request_submission_delay),
	percentage_to_be_simulated(percentage_to_be_simulated), trace_file_path(trace_file_path), total_replay_no(total_replay_count),
	replay_counter(0), total_requests_in_file(0), time_offset(0)
{
	if (percentage_to_be_simulated > 100)
	{
		percentage_to_be_simulated = 100;
		PRINT_MESSAGE("Bad value for percentage of trace file! It is set to 100 % ");
	}
}

void IOFlowTraceBased::ConfigureKvTraceFlow(const std::string& sidecar_path, bool enable_batch_logging, const std::string& batch_log_path)
{
	sidecar_file_path_ = sidecar_path;
	enable_batch_logging_ = enable_batch_logging;
	batch_log_path_ = batch_log_path;
}

SSD_Components::KvSizeClass IOFlowTraceBased::ParseSizeClass(const std::string& token)
{
	std::string u = token;
	while (!u.empty() && std::isspace(static_cast<unsigned char>(u.front()))) {
		u.erase(u.begin());
	}
	while (!u.empty() && std::isspace(static_cast<unsigned char>(u.back()))) {
		u.pop_back();
	}
	std::transform(u.begin(), u.end(), u.begin(), [](unsigned char c) { return static_cast<char>(std::toupper(c)); });
	if (u == "CSA") {
		return SSD_Components::KvSizeClass::CSA;
	}
	if (u == "SWA") {
		return SSD_Components::KvSizeClass::SWA;
	}
	if (u == "OTHER") {
		return SSD_Components::KvSizeClass::OTHER;
	}
	PRINT_ERROR("Invalid sizeClass in sidecar: " << token)
	return SSD_Components::KvSizeClass::OTHER;
}

void IOFlowTraceBased::LoadSidecar()
{
	if (sidecar_file_path_.empty()) {
		return;
	}
	std::ifstream side(sidecar_file_path_);
	if (!side.is_open()) {
		PRINT_ERROR("Cannot open sidecar file: " << sidecar_file_path_)
	}
	std::string line;
	while (std::getline(side, line)) {
		Utils::HelperFunctions::RemoveCr(line);
		if (line.empty() || line[0] == '#') {
			continue;
		}
		std::vector<std::string> cols;
		Utils::HelperFunctions::Tokenize(line, ASCIILineDelimiter, cols);
		if (cols.size() < 3) {
			PRINT_ERROR("Sidecar row must have at least 3 columns: " << line)
		}
		KvSidecarRow row;
		row.batchId = std::strtoull(cols[0].c_str(), nullptr, 10);
		row.sizeClass = ParseSizeClass(cols[1]);
		row.fdpRuh = static_cast<uint16_t>(std::strtoul(cols[2].c_str(), nullptr, 10));
		if (row.fdpRuh > 9 && row.fdpRuh != 65535) {
			PRINT_ERROR("Sidecar fdpRuh out of range: " << row.fdpRuh)
		}
		sidecar_rows_.push_back(row);
		if (row.batchId > max_batch_id_) {
			max_batch_id_ = row.batchId;
		}
		if (row.batchId != 0) {
			batch_expected_base_[row.batchId]++;
			batch_expected_[row.batchId]++;
		}
	}
	if (sidecar_rows_.size() != total_requests_in_file) {
		PRINT_ERROR("Sidecar line count " << sidecar_rows_.size() << " != trace line count " << total_requests_in_file)
	}
}

void IOFlowTraceBased::OpenBatchLogs()
{
	if (!enable_batch_logging_) {
		return;
	}
	const std::string prefix = batch_log_path_.empty()
		? (logging_file_path.empty() ? "mqsim" : logging_file_path)
		: batch_log_path_;
	const std::string req_path = prefix + ".flow" + std::to_string(flow_id) + ".kv_requests.csv";
	const std::string bat_path = prefix + ".flow" + std::to_string(flow_id) + ".kv_batches.csv";
	kv_request_log_.open(req_path);
	kv_batch_log_.open(bat_path);
	if (!kv_request_log_.is_open() || !kv_batch_log_.is_open()) {
		PRINT_ERROR("Cannot open KV batch logs under prefix " << prefix)
	}
	kv_request_log_ << "flow_id,seq,batch_id,op,size_class,fdp_ruh,lba,sectors,arrival_ns,enqueue_ns,completion_ns,device_response_ns,end_to_end_ns\n";
	kv_batch_log_ << "flow_id,batch_id,expected_requests,completed_requests,read_requests,write_requests,trim_requests,first_arrival_ns,last_completion_ns,batch_latency_ns,complete\n";
}

IOFlowTraceBased::~IOFlowTraceBased()
{
	FlushIncompleteBatches();
	if (kv_request_log_.is_open()) {
		kv_request_log_.flush();
		kv_request_log_.close();
	}
	if (kv_batch_log_.is_open()) {
		kv_batch_log_.flush();
		kv_batch_log_.close();
	}
	if (trace_file.is_open()) {
		trace_file.close();
	}
}

HostIORequest *IOFlowTraceBased::GenerateNextRequest()
{
	if (current_trace_line.size() == 0 || STAT_generated_request_count >= total_requests_to_be_generated)
	{
		return nullptr;
	}

	HostIORequest *request = new HostIORequest;
	/* Every sibling IOFlow (Synthetic, MultiProducerSynthetic,
	 * KvGen, Moe, KVSession) sets Placement_Identifier right after
	 * construction, from this same flow's own configured
	 * fdpReclaimGroupIdentifier_/fdpPlacementHandle_ (IOFlowBase members,
	 * parsed from this flow's own <FDPReclaimGroupIdentifier>/
	 * <FDPPlacementHandle> config exactly like every other flow type).
	 * This flow never did, for any of the three request types it builds
	 * below -- `new HostIORequest` (no parens) default-initializes
	 * Placement_Identifier's two uint16_t members to an INDETERMINATE
	 * value (HostIORequest.h's PlacementIdentifierType has no default
	 * member initializer and HostIORequest has no constructor), so every
	 * request this flow ever generated carried whatever bits happened to
	 * occupy that heap allocation. On an FDP-enabled device this reaches
	 * FlashBlockManagerFDP::validateFDPInfo's host-facing bounds check for
	 * every WRITE (the only request type whose placement identifier is
	 * actually read downstream -- see IOFlowBase::NVMeGetSQEntry's WRITE
	 * branch) -- confirmed to fail exactly as this bug's own report
	 * describes ("The specified RUH or RGI..."/"The RUH value is out of
	 * the allocated handle range!") once that memory is poisoned instead
	 * of happening to read back as zero (reproduced directly with macOS's
	 * MallocPreScribble/MallocScribble). Set
	 * unconditionally, for all three request types alike (matching every
	 * sibling flow's own unconditional pattern, and avoiding a type-
	 * specific special case the architecture does not otherwise have) --
	 * TRIM's own copy of this field is not currently read by anything
	 * downstream, but leaving it deterministic costs nothing and removes
	 * one more indeterminate value from this flow's request objects. */
	request->Placement_Identifier.Reclaim_Group_Identifier = fdpReclaimGroupIdentifier_;
	request->Placement_Identifier.placementHandle = fdpPlacementHandle_;
	if (current_trace_line[ASCIITraceTypeColumn].compare(ASCIITraceWriteCode) == 0)
	{
		request->Type = Host_IO_Request_Type::WRITE;
		STAT_generated_write_request_count++;
	}
	else if (current_trace_line[ASCIITraceTypeColumn].compare(ASCIITraceTrimCode) == 0)
	{
		/* Deallocate. Counted in neither the read nor the write counter: it transfers no data,
		 * so putting it in either would corrupt that direction's byte and latency statistics.
		 * It is still counted in STAT_generated_request_count below, so generated == serviced
		 * continues to hold. */
		request->Type = Host_IO_Request_Type::TRIM;
	}
	else
	{
		request->Type = Host_IO_Request_Type::READ;
		STAT_generated_read_request_count++;
	}

	char *pEnd;
	request->LBA_count = std::strtoul(current_trace_line[ASCIITraceSizeColumn].c_str(), &pEnd, 0);

	request->Start_LBA = std::strtoull(current_trace_line[ASCIITraceAddressColumn].c_str(), &pEnd, 0);
	if (request->Start_LBA <= (end_lsa_on_device - start_lsa_on_device))
	{
		request->Start_LBA += start_lsa_on_device;
	}
	else if (request->Type == Host_IO_Request_Type::TRIM)
	{
		/* NEVER fold a deallocate. Folding an out-of-range READ or WRITE is this flow's
		 * long-standing behaviour and is harmless enough in a simulator - it reads or writes
		 * some other address. Folding a DEALLOCATE would destroy data at an address the host
		 * never named, which is a silent wrong mutation. The address is left out of range and
		 * the device refuses the command. */
		request->Start_LBA += start_lsa_on_device;
	}
	else
	{
		request->Start_LBA = start_lsa_on_device + request->Start_LBA % (end_lsa_on_device - start_lsa_on_device);
	}

	/* GENERATE_REQUEST events are scheduled at (time_offset + trace_ts). When this
	 * handler runs, Simulator->Time() is already that absolute instant — adding
	 * time_offset again double-counts on trace replay and makes completion_ns <
	 * arrival_ns (unsigned end_to_end wrap). */
	request->Arrival_time = Simulator->Time();
	STAT_generated_request_count++;

	if (!sidecar_rows_.empty()) {
		if (sidecar_index_ >= sidecar_rows_.size()) {
			PRINT_ERROR("Sidecar exhausted before trace at request " << STAT_generated_request_count)
		}
		const KvSidecarRow& row = sidecar_rows_[sidecar_index_++];
		if (row.batchId == 0) {
			request->kvBatchId = 0;
		} else {
			request->kvBatchId = row.batchId + static_cast<uint64_t>(replay_counter) * (max_batch_id_ + 1);
			/* Replay offsets the sidecar batch id. Expected counts were loaded
			 * only for the first pass, so later relays never reached done==expected
			 * and were omitted from kv_batches.csv. Register the offset id from
			 * the first-pass count the first time that batch is seen. */
			if (batch_expected_.find(request->kvBatchId) == batch_expected_.end()
				&& batch_completed_.find(request->kvBatchId) == batch_completed_.end()) {
				batch_expected_[request->kvBatchId] = batch_expected_base_[row.batchId];
			}
		}
		request->kvSizeClass = row.sizeClass;
		request->kvHintPresent = false;
		if (row.fdpRuh != 65535 && request->Type == Host_IO_Request_Type::WRITE) {
			request->Placement_Identifier.placementHandle = row.fdpRuh;
			request->Placement_Identifier.Reclaim_Group_Identifier = 0;
			request->kvHintPresent = true;
		}
	}
	UpdateBatchOnRequest(request);

	return request;
}

void IOFlowTraceBased::LogKvRequestRow(const HostIORequest* request, sim_time_type device_response_ns, sim_time_type end_to_end_ns)
{
	if (!enable_batch_logging_ || !kv_request_log_.is_open()) {
		return;
	}
	const char* op = "WRITE";
	if (request->Type == Host_IO_Request_Type::READ) {
		op = "READ";
	} else if (request->Type == Host_IO_Request_Type::TRIM) {
		op = "TRIM";
	}
	const char* sc = "OTHER";
	switch (request->kvSizeClass) {
	case SSD_Components::KvSizeClass::CSA: sc = "CSA"; break;
	case SSD_Components::KvSizeClass::SWA: sc = "SWA"; break;
	default: break;
	}
	const unsigned fdp = request->kvHintPresent ? request->Placement_Identifier.placementHandle : 65535u;
	kv_request_log_ << flow_id << "," << kv_request_seq_++ << "," << request->kvBatchId << ","
		<< op << "," << sc << "," << fdp << ","
		<< request->Start_LBA << "," << request->LBA_count << ","
		<< request->Arrival_time << "," << request->Enqueue_time << ","
		<< Simulator->Time() << "," << device_response_ns << "," << end_to_end_ns << "\n";
}

void IOFlowTraceBased::UpdateBatchOnRequest(const HostIORequest* request)
{
	if (!enable_batch_logging_) {
		return;
	}
	const uint64_t bid = request->kvBatchId;
	if (bid == 0) {
		return;
	}
	if (batch_first_arrival_.find(bid) == batch_first_arrival_.end()) {
		batch_first_arrival_[bid] = request->Arrival_time;
	} else if (request->Arrival_time < batch_first_arrival_[bid]) {
		batch_first_arrival_[bid] = request->Arrival_time;
	}
	if (request->Type == Host_IO_Request_Type::READ) {
		batch_read_[bid]++;
	} else if (request->Type == Host_IO_Request_Type::WRITE) {
		batch_write_[bid]++;
	} else {
		batch_trim_[bid]++;
	}
}

void IOFlowTraceBased::UpdateBatchOnCompletion(const HostIORequest* request, sim_time_type completion_ns)
{
	if (!enable_batch_logging_) {
		return;
	}
	const uint64_t bid = request->kvBatchId;
	if (bid == 0) {
		return;
	}
	batch_last_completion_[bid] = completion_ns;
	const unsigned done = ++batch_completed_[bid];
	const unsigned expected = batch_expected_.count(bid) ? batch_expected_[bid] : 0;
	if (expected > 0 && done == expected) {
		if (completion_ns < batch_first_arrival_[bid]) {
			PRINT_ERROR("KV batch latency underflow: batch " << bid
				<< " completion " << completion_ns
				<< " < first arrival " << batch_first_arrival_[bid])
		}
		const sim_time_type lat = completion_ns - batch_first_arrival_[bid];
		if (lat >= (1ULL << 62)) {
			PRINT_ERROR("KV batch latency wrap: batch " << bid << " latency_ns=" << lat)
		}
		kv_batch_log_ << flow_id << "," << bid << "," << expected << "," << done << ","
			<< batch_read_[bid] << "," << batch_write_[bid] << "," << batch_trim_[bid] << ","
			<< batch_first_arrival_[bid] << "," << completion_ns << "," << lat << ",1\n";
		batch_expected_.erase(bid);
		batch_completed_.erase(bid);
		batch_read_.erase(bid);
		batch_write_.erase(bid);
		batch_trim_.erase(bid);
		batch_first_arrival_.erase(bid);
		batch_last_completion_.erase(bid);
	}
}

void IOFlowTraceBased::FlushIncompleteBatches()
{
	if (!enable_batch_logging_ || !kv_batch_log_.is_open()) {
		return;
	}
	for (const auto& p : batch_expected_) {
		const uint64_t bid = p.first;
		const unsigned expected = p.second;
		const unsigned done = batch_completed_.count(bid) ? batch_completed_[bid] : 0;
		const sim_time_type first = batch_first_arrival_.count(bid) ? batch_first_arrival_[bid] : 0;
		const sim_time_type last = batch_last_completion_.count(bid) ? batch_last_completion_[bid] : 0;
		const sim_time_type lat = (first > 0 && last >= first) ? (last - first) : 0;
		kv_batch_log_ << flow_id << "," << bid << "," << expected << "," << done << ","
			<< (batch_read_.count(bid) ? batch_read_[bid] : 0) << ","
			<< (batch_write_.count(bid) ? batch_write_[bid] : 0) << ","
			<< (batch_trim_.count(bid) ? batch_trim_[bid] : 0) << ","
			<< first << "," << last << "," << lat << ",0\n";
	}
}

void IOFlowTraceBased::nvmeConsumeIoRequest(CompletionQueueEntry *io_request)
{
	HostIORequest* request = nvme_software_request_queue[io_request->Command_Identifier];
	if (request != nullptr) {
		if (Simulator->Time() < request->Arrival_time) {
			PRINT_ERROR("KV request latency underflow: completion " << Simulator->Time()
				<< " < arrival " << request->Arrival_time)
		}
		if (Simulator->Time() < request->Enqueue_time) {
			PRINT_ERROR("KV request device-response underflow: completion " << Simulator->Time()
				<< " < enqueue " << request->Enqueue_time)
		}
		const sim_time_type device_response = Simulator->Time() - request->Enqueue_time;
		const sim_time_type end_to_end = Simulator->Time() - request->Arrival_time;
		if (end_to_end >= (1ULL << 62) || device_response >= (1ULL << 62)) {
			PRINT_ERROR("KV request latency wrap: end_to_end_ns=" << end_to_end
				<< " device_response_ns=" << device_response)
		}
		LogKvRequestRow(request, device_response, end_to_end);
		UpdateBatchOnCompletion(request, Simulator->Time());
	}
	IOFlowBase::nvmeConsumeIoRequest(io_request);
	IOFlowBase::nVMeUpdateAndSubmitCompletionQueueTail();
}

void IOFlowTraceBased::sataConsumeIoRequest(HostIORequest *io_request)
{
	IOFlowBase::sataConsumeIoRequest(io_request);
}

void IOFlowTraceBased::StartSimulation()
{
	IOFlowBase::StartSimulation();
	std::string trace_line;
	char *pEnd;

	trace_file.open(trace_file_path, std::ios::in);
	if (!trace_file.is_open())
	{
		PRINT_ERROR("Error while opening input trace file: " << trace_file_path)
	}
	PRINT_MESSAGE("Investigating input trace file: " << trace_file_path);

	sim_time_type last_request_arrival_time = 0;
	while (std::getline(trace_file, trace_line))
	{
		Utils::HelperFunctions::RemoveCr(trace_line);
		current_trace_line.clear();
		Utils::HelperFunctions::Tokenize(trace_line, ASCIILineDelimiter, current_trace_line);
		if (current_trace_line.size() != ASCIIItemsPerLine)
		{
			break;
		}
		total_requests_in_file++;
		sim_time_type prev_time = last_request_arrival_time;
		last_request_arrival_time = std::strtoll(current_trace_line[ASCIITraceTimeColumn].c_str(), &pEnd, 10);
		if (last_request_arrival_time < prev_time)
		{
			PRINT_ERROR("Unexpected request arrival time: " << last_request_arrival_time << "\nMQSim expects request arrival times to be monotonically increasing in the input trace!")
		}
	}

	trace_file.close();
	PRINT_MESSAGE("Trace file: " << trace_file_path << " seems healthy");

	if (!sidecar_file_path_.empty()) {
		if (SSD_device_type == HostInterface_Types::SATA) {
			PRINT_ERROR("Sidecar trace metadata is not supported on SATA flows")
		}
		LoadSidecar();
	}
	OpenBatchLogs();
	sidecar_index_ = 0;

	if (total_replay_no == 1)
	{
		total_requests_to_be_generated = (int)(((double)percentage_to_be_simulated / 100) * total_requests_in_file);
	}
	else
	{
		total_requests_to_be_generated = total_requests_in_file * total_replay_no;
	}

	trace_file.open(trace_file_path);
	current_trace_line.clear();
	std::getline(trace_file, trace_line);
	Utils::HelperFunctions::RemoveCr(trace_line);
	Utils::HelperFunctions::Tokenize(trace_line, ASCIILineDelimiter, current_trace_line);
	Simulator->RegisterSimEvent(std::strtoll(current_trace_line[ASCIITraceTimeColumn].c_str(), &pEnd, 10), this);
}

void IOFlowTraceBased::ValidateSimulationConfig()
{
}

void IOFlowTraceBased::ExecuteSimulatorEvent(MQSimEngine::SimEvent* event)
{
	IOFlowEventTypes eventType = static_cast<IOFlowEventTypes>(event->Type);
	
	switch (eventType) {
	case IOFlowEventTypes::GENERATE_REQUEST:
	{
		HostIORequest* request = GenerateNextRequest();
		if (request != nullptr)
		{
			submitIoRequest(request);
		}

		if (STAT_generated_request_count < total_requests_to_be_generated)
		{
			std::string trace_line;
			if (std::getline(trace_file, trace_line))
			{
				Utils::HelperFunctions::RemoveCr(trace_line);
				current_trace_line.clear();
				Utils::HelperFunctions::Tokenize(trace_line, ASCIILineDelimiter, current_trace_line);
			}
			else
			{
				trace_file.close();
				trace_file.open(trace_file_path);
				replay_counter++;
				if (replay_counter >= total_replay_no) {
					PRINT_ERROR("Trace replay exceeded Relay_Count=" << total_replay_no
						<< " after generating " << STAT_generated_request_count
						<< " of " << total_requests_to_be_generated << " requests")
				}
				sidecar_index_ = 0;
				time_offset = Simulator->Time();
				std::getline(trace_file, trace_line);
				Utils::HelperFunctions::RemoveCr(trace_line);
				current_trace_line.clear();
				Utils::HelperFunctions::Tokenize(trace_line, ASCIILineDelimiter, current_trace_line);
				PRINT_MESSAGE("* Replay round " << replay_counter << "of " << total_replay_no << " started  for" << ID())
			}
			char* pEnd;
			Simulator->RegisterSimEvent(time_offset + std::strtoll(current_trace_line[ASCIITraceTimeColumn].c_str(), &pEnd, 10), this);
		}
		break;
	}
	case IOFlowEventTypes::DELAYED_REQUEST_READY:
		HandleDelayedSubmit(event);
		break;
	case IOFlowEventTypes::DELAYED_COMPLETION_READY:
		HandleDelayedCompletion(event);
		break;
	}
}

void IOFlowTraceBased::GetStatistics(Utils::WorkloadStatistics &stats)
{
	stats.Type = Utils::Workload_Type::TRACE_BASED;
	stats.Stream_id = io_queue_id - 1; //In MQSim, there is a simple relation between stream id and the io_queue_id of NVMe
	stats.Min_LHA = start_lsa_on_device;
	stats.Max_LHA = end_lsa_on_device;
	for (int i = 0; i < MAX_ARRIVAL_TIME_HISTOGRAM + 1; i++)
	{
		stats.Write_arrival_time.push_back(0);
		stats.Read_arrival_time.push_back(0);
	}
	for (int i = 0; i < MAX_REQSIZE_HISTOGRAM_ITEMS + 1; i++)
	{
		stats.Write_size_histogram.push_back(0);
		stats.Read_size_histogram.push_back(0);
	}
	stats.Total_generated_requests = 0;
	stats.Total_accessed_lbas = 0;

	std::ifstream trace_file_temp;
	trace_file_temp.open(trace_file_path, std::ios::in);
	if (!trace_file_temp.is_open())
	{
		PRINT_ERROR("Error while opening the input trace file!")
	}

	std::string trace_line;
	char *pEnd;
	sim_time_type last_request_arrival_time = 0;
	sim_time_type sum_inter_arrival = 0;
	uint64_t sum_request_size = 0;
	std::vector<std::string> line_splitted;
	while (std::getline(trace_file_temp, trace_line))
	{
		Utils::HelperFunctions::RemoveCr(trace_line);
		line_splitted.clear();
		Utils::HelperFunctions::Tokenize(trace_line, ASCIILineDelimiter, line_splitted);
		if (line_splitted.size() != ASCIIItemsPerLine)
		{
			break;
		}
		sim_time_type prev_time = last_request_arrival_time;
		last_request_arrival_time = std::strtoull(line_splitted[ASCIITraceTimeColumn].c_str(), &pEnd, 10);
		if (last_request_arrival_time < prev_time)
		{
			PRINT_ERROR("Unexpected request arrival time: " << last_request_arrival_time << "\nMQSim expects request arrival times to be monotonic increasing in the input trace!")
		}
		sim_time_type diff = (last_request_arrival_time - prev_time) / 1000; //The arrival rate histogram is stored in the microsecond unit
		sum_inter_arrival += last_request_arrival_time - prev_time;

		unsigned int LBA_count = std::strtoul(line_splitted[ASCIITraceSizeColumn].c_str(), &pEnd, 0);
		sum_request_size += LBA_count;
		LHA_type start_LBA = std::strtoull(line_splitted[ASCIITraceAddressColumn].c_str(), &pEnd, 0);
		if (start_LBA <= (end_lsa_on_device - start_lsa_on_device))
		{
			start_LBA += start_lsa_on_device;
		}
		else
		{
			start_LBA = start_lsa_on_device + start_LBA % (end_lsa_on_device - start_lsa_on_device);
		}
		LHA_type end_LBA = start_LBA + LBA_count - 1;
		if (end_LBA > end_lsa_on_device)
		{
			end_LBA = start_lsa_on_device + (end_LBA - end_lsa_on_device) - 1;
		}

		//Request size statistics
		if (line_splitted[ASCIITraceTypeColumn].compare(ASCIITraceWriteCode) == 0)
		{
			if (diff < MAX_ARRIVAL_TIME_HISTOGRAM)
			{
				stats.Write_arrival_time[diff]++;
			}
			else
			{
				stats.Write_arrival_time[MAX_ARRIVAL_TIME_HISTOGRAM]++;
			}

			if (LBA_count < MAX_REQSIZE_HISTOGRAM_ITEMS)
			{
				stats.Write_size_histogram[LBA_count]++;
			}
			else
			{
				stats.Write_size_histogram[MAX_REQSIZE_HISTOGRAM_ITEMS]++;
			}
		}
		else
		{
			if (diff < MAX_ARRIVAL_TIME_HISTOGRAM)
			{
				stats.Read_arrival_time[diff]++;
			}
			else
			{
				stats.Read_arrival_time[MAX_ARRIVAL_TIME_HISTOGRAM]++;
			}

			if (LBA_count < MAX_REQSIZE_HISTOGRAM_ITEMS)
			{
				stats.Read_size_histogram[LBA_count]++;
			}
			else
			{
				stats.Read_size_histogram[(unsigned int)MAX_REQSIZE_HISTOGRAM_ITEMS]++;
			}
		}
		stats.Total_generated_requests++;
	}
	trace_file_temp.close();
	stats.Average_request_size_sector = (unsigned int)(sum_request_size / stats.Total_generated_requests);
	stats.Average_inter_arrival_time_nano_sec = sum_inter_arrival / stats.Total_generated_requests;

	stats.Initial_occupancy_ratio = initial_occupancy_ratio;
	stats.Replay_no = total_replay_no;
}
} // namespace Host_Components