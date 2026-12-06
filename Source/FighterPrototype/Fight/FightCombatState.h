#pragma once

#include "SharedNormalMoves.h"
#include "FightCombatState.generated.h"

UENUM(BlueprintType)
enum class EFightCombatState : uint8
{
	Idle,
	Walk,
	Crouch,
	Jump,
	NormalStartup,
	NormalActive,
	NormalRecovery,
	Hitstun,
	Blockstun,
	KO
};

class FFightCombatStateMachine
{
public:
	EFightCombatState GetState() const { return State; }
	bool IsLocomotionLocked() const;
	bool CanStartNormal() const;
	bool TryStartNormal(const FFightNormalMove& Move, int64 Frame);
	bool EnterReaction(EFightCombatState Reaction, int64 Frame, int32 Duration);
	void Step(int64 Frame, EFightCombatState Locomotion);

private:
	EFightCombatState State = EFightCombatState::Idle;
	int64 ActiveStartsAt = 0;
	int64 RecoveryStartsAt = 0;
	int64 EndsAt = 0;
};
