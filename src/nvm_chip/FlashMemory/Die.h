#ifndef DIE_H
#define DIE_H

#include "../../sim/SimEvent.h"
#include "FlashTypes.h"
#include "Plane.h"

namespace NVM
{
	namespace FlashMemory
	{
		enum class DieStatus { BUSY, IDLE };

		enum class DiePhyEventKind { START, SUSPEND, RESUME, FINISH, UNMATCHED_FINISH };

		struct DiePhyEventEntry
		{
			DiePhyEventKind Kind = DiePhyEventKind::START;
			sim_time_type Time = 0;
			uint64_t FinishSequence = 0;
			Flash_Command* Command = nullptr;
			MQSimEngine::SimEvent* FinishEvent = nullptr;
		};

		static constexpr unsigned int DIE_PHY_EVENT_RING_CAP = 10;

		class Die
		{
		public:
			Die(unsigned int PlanesNoPerDie, unsigned int BlocksNoPerPlane, unsigned int PagesNoPerBlock);
			~Die();
			Plane** Planes;
			unsigned int Plane_no;
			DieStatus Status;
			MQSimEngine::SimEvent* CommandFinishEvent;
			sim_time_type Expected_finish_time;
			sim_time_type RemainingSuspendedExecTime;//used to support suspend command
			Flash_Command* CurrentCMD, *SuspendedCMD;
			bool Suspended;
			uint64_t LiveFinishSequence = 0;
			DiePhyEventEntry PhyEventRing[DIE_PHY_EVENT_RING_CAP];
			unsigned int PhyEventRingWriteIndex = 0;

			void RecordPhyEvent(DiePhyEventKind kind, sim_time_type time, Flash_Command* command, MQSimEngine::SimEvent* finishEvent);

			sim_time_type STAT_TotalProgramTime, STAT_TotalReadTime, STAT_TotalEraseTime, STAT_TotalXferTime;
		};
	}
}
#endif // !DIE_H
