#include "FightCombatState.h"

bool FFightCombatStateMachine::IsLocomotionLocked() const
{
	return State != EFightCombatState::Idle && State != EFightCombatState::Walk
		&& State != EFightCombatState::Crouch && State != EFightCombatState::Jump;
}

bool FFightCombatStateMachine::CanStartNormal() const
{
	// Shared eligibility point for later cancel rules. These standing normals have no cancel windows.
	return State == EFightCombatState::Idle || State == EFightCombatState::Walk;
}

bool FFightCombatStateMachine::TryStartNormal(const FFightNormalMove& Move, int64 Frame)
{
	if (!CanStartNormal() || Move.StartupFrames < 0 || Move.ActiveFrames < 1 || Move.RecoveryFrames < 0)
	{
		return false;
	}
	LastNormal = Move.Move;
	++LastNormalInstanceId;
	LastNormalStartFrame = Frame;
	ActiveStartsAt = Frame + Move.StartupFrames;
	RecoveryStartsAt = ActiveStartsAt + Move.ActiveFrames;
	EndsAt = RecoveryStartsAt + Move.RecoveryFrames;
	State = Move.StartupFrames > 0 ? EFightCombatState::NormalStartup : EFightCombatState::NormalActive;
	return true;
}

int64 FFightCombatStateMachine::GetNormalPhaseFrame(int64 Frame) const
{
	switch (State)
	{
	case EFightCombatState::NormalStartup: return Frame - LastNormalStartFrame;
	case EFightCombatState::NormalActive: return Frame - ActiveStartsAt;
	case EFightCombatState::NormalRecovery: return Frame - RecoveryStartsAt;
	default: return -1;
	}
}

bool FFightCombatStateMachine::EnterReaction(EFightCombatState Reaction, int64 Frame, int32 Duration)
{
	const bool bStun = Reaction == EFightCombatState::Hitstun || Reaction == EFightCombatState::Blockstun;
	if (State == EFightCombatState::KO || (Reaction != EFightCombatState::KO && (!bStun || Duration < 1)))
	{
		return false;
	}
	if (State == EFightCombatState::Hitstun && Reaction == EFightCombatState::Blockstun)
	{
		return false;
	}
	const int64 NewEnd = Reaction == EFightCombatState::KO ? 0 : Frame + Duration;
	EndsAt = State == Reaction ? FMath::Max(EndsAt, NewEnd) : NewEnd;
	State = Reaction;
	return true;
}

int64 FFightCombatStateMachine::GetStunEndFrame() const
{
	return State == EFightCombatState::Hitstun || State == EFightCombatState::Blockstun ? EndsAt : 0;
}

void FFightCombatStateMachine::Step(int64 Frame, EFightCombatState Locomotion)
{
	if (State == EFightCombatState::KO)
	{
		return;
	}
	if (!IsLocomotionLocked() || Frame >= EndsAt)
	{
		State = Locomotion;
		return;
	}
	if (State == EFightCombatState::Hitstun || State == EFightCombatState::Blockstun)
	{
		return;
	}
	if (Frame >= RecoveryStartsAt)
	{
		State = EFightCombatState::NormalRecovery;
	}
	else if (Frame >= ActiveStartsAt)
	{
		State = EFightCombatState::NormalActive;
	}
}
