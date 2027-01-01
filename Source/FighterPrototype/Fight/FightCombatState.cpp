#include "FightCombatState.h"

bool FFightCombatStateMachine::IsLocomotionLocked() const
{
	return State != EFightCombatState::Idle && State != EFightCombatState::Walk
		&& State != EFightCombatState::Crouch && State != EFightCombatState::Jump;
}

bool FFightCombatStateMachine::CanStartNormal(EFightNormalStance Stance) const
{
	switch (Stance)
	{
	case EFightNormalStance::Standing: return State == EFightCombatState::Idle || State == EFightCombatState::Walk;
	case EFightNormalStance::Crouching: return State == EFightCombatState::Crouch;
	case EFightNormalStance::Airborne: return State == EFightCombatState::Jump;
	}
	return false;
}

bool FFightCombatStateMachine::TryStartNormal(const FFightNormalMove& Move, int64 Frame)
{
	return CanStartNormal(Move.Stance) && BeginNormal(Move, Frame);
}

bool FFightCombatStateMachine::TryStartSpecial(int32 Startup, int32 Active, int32 Recovery, int64 Frame)
{
	if (!CanStartNormal() || Startup < 0 || Active < 1 || Recovery < 0)
	{
		return false;
	}
	BeginAttack(Startup, Active, Recovery, Frame, true);
	return true;
}

bool FFightCombatStateMachine::CanCancel(const FFightNormalCancel& Rule, int64 FramesAfterHit) const
{
	return NormalStance == EFightNormalStance::Standing && LastNormal == Rule.From && Rule.To != Rule.From
		&& (State == EFightCombatState::NormalActive || State == EFightCombatState::NormalRecovery)
		&& FramesAfterHit >= FMath::Max(1, Rule.FirstAfterHit) && FramesAfterHit <= Rule.LastAfterHit;
}

bool FFightCombatStateMachine::TryCancelNormal(const FFightNormalMove& Move, const FFightNormalCancel& Rule, int64 Frame, int64 HitFrame)
{
	return Move.Move == Rule.To && Move.Stance == EFightNormalStance::Standing
		&& CanCancel(Rule, Frame - HitFrame) && BeginNormal(Move, Frame);
}

bool FFightCombatStateMachine::BeginNormal(const FFightNormalMove& Move, int64 Frame)
{
	if (Move.StartupFrames < 0 || Move.ActiveFrames < 1 || Move.RecoveryFrames < 0)
	{
		return false;
	}
	LastNormal = Move.Move;
	NormalStance = Move.Stance;
	++LastNormalInstanceId;
	LastNormalStartFrame = Frame;
	BeginAttack(Move.StartupFrames, Move.ActiveFrames, Move.RecoveryFrames, Frame, false);
	return true;
}

void FFightCombatStateMachine::BeginAttack(int32 Startup, int32 Active, int32 Recovery, int64 Frame, bool bSpecial)
{
	bSpecialAttack = bSpecial;
	ActiveStartsAt = Frame + Startup;
	RecoveryStartsAt = ActiveStartsAt + Active;
	EndsAt = RecoveryStartsAt + Recovery;
	if (bSpecialAttack)
	{
		State = Startup > 0 ? EFightCombatState::SpecialStartup : EFightCombatState::SpecialActive;
	}
	else
	{
		State = Startup > 0 ? EFightCombatState::NormalStartup : EFightCombatState::NormalActive;
	}
}

void FFightCombatStateMachine::Land(int64 Frame)
{
	if (NormalStance == EFightNormalStance::Airborne &&
		(State == EFightCombatState::NormalStartup || State == EFightCombatState::NormalActive))
	{
		if (Frame < RecoveryStartsAt)
		{
			EndsAt = Frame + (EndsAt - RecoveryStartsAt);
			RecoveryStartsAt = Frame;
		}
		State = EFightCombatState::NormalRecovery;
	}
}

bool FFightCombatStateMachine::IsCrouchNormal() const
{
	return NormalStance == EFightNormalStance::Crouching && (
		State == EFightCombatState::NormalStartup || State == EFightCombatState::NormalActive || State == EFightCombatState::NormalRecovery);
}

void FFightCombatStateMachine::FinishRound()
{
	if (State != EFightCombatState::KO)
	{
		State = EFightCombatState::Idle;
	}
	EndsAt = 0;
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
		State = bSpecialAttack ? EFightCombatState::SpecialRecovery : EFightCombatState::NormalRecovery;
	}
	else if (Frame >= ActiveStartsAt)
	{
		State = bSpecialAttack ? EFightCombatState::SpecialActive : EFightCombatState::NormalActive;
	}
}
