#include "Die.h"

namespace NVM
{
	namespace FlashMemory
	{
		Die::Die(unsigned int PlanesNoPerDie, unsigned int BlocksNoPerPlane, unsigned int PagesNoPerBlock) :
			Plane_no(PlanesNoPerDie),
			Status(DieStatus::IDLE), CommandFinishEvent(nullptr), Expected_finish_time(INVALID_TIME), RemainingSuspendedExecTime(INVALID_TIME),
			CurrentCMD(nullptr), SuspendedCMD(nullptr), Suspended(false),
			STAT_TotalProgramTime(0), STAT_TotalReadTime(0), STAT_TotalEraseTime(0), STAT_TotalXferTime(0)
		{
			Planes = new Plane*[PlanesNoPerDie];
			for (unsigned int i = 0; i < PlanesNoPerDie; i++) {
				Planes[i] = new Plane(BlocksNoPerPlane, PagesNoPerBlock);
			}
		}

		Die::~Die()
		{
			for (unsigned int planeID = 0; planeID < Plane_no; planeID++) {
				delete Planes[planeID];
			}
			delete[] Planes;
		}

		void Die::RecordPhyEvent(DiePhyEventKind kind, sim_time_type time, Flash_Command* command, MQSimEngine::SimEvent* finishEvent)
		{
			const unsigned int slot = PhyEventRingWriteIndex % DIE_PHY_EVENT_RING_CAP;
			PhyEventRing[slot].Kind = kind;
			PhyEventRing[slot].Time = time;
			PhyEventRing[slot].FinishSequence = LiveFinishSequence;
			PhyEventRing[slot].Command = command;
			PhyEventRing[slot].FinishEvent = finishEvent;
			PhyEventRingWriteIndex++;
		}
	}
}
