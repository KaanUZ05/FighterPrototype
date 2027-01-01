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
	KO,
	SpecialStartup,
	SpecialActive,
	SpecialRecovery
};

class FFightCombatStateMachine
{
public:
	EFightCombatState GetState() const { return State; }
	EFightNormal GetLastNormal() const { return LastNormal; }
	int64 GetLastNormalInstanceId() const { return LastNormalInstanceId; }
	int64 GetLastNormalStartFrame() const { return LastNormalStartFrame; }
	int64 GetNormalPhaseFrame(int64 Frame) const;
	int64 GetStunEndFrame() const;
	bool IsLocomotionLocked() const;
	bool CanStartNormal(EFightNormalStance Stance = EFightNormalStance::Standing) const;
	bool TryStartNormal(const FFightNormalMove& Move, int64 Frame);
	bool TryStartSpecial(int32 Startup, int32 Active, int32 Recovery, int64 Frame);
	bool CanCancel(const FFightNormalCancel& Rule, int64 FramesAfterHit) const;
	bool TryCancelNormal(const FFightNormalMove& Move, const FFightNormalCancel& Rule, int64 Frame, int64 HitFrame);
	void Land(int64 Frame);
	void FinishRound();
	bool IsCrouchNormal() const;
	bool EnterReaction(EFightCombatState Reaction, int64 Frame, int32 Duration);
	void Step(int64 Frame, EFightCombatState Locomotion);

private:
	bool BeginNormal(const FFightNormalMove& Move, int64 Frame);
	void BeginAttack(int32 Startup, int32 Active, int32 Recovery, int64 Frame, bool bSpecial);

	EFightCombatState State = EFightCombatState::Idle;
	EFightNormal LastNormal = EFightNormal::LightPunch;
	EFightNormalStance NormalStance = EFightNormalStance::Standing;
	int64 LastNormalInstanceId = 0;
	int64 LastNormalStartFrame = 0;
	int64 ActiveStartsAt = 0;
	int64 RecoveryStartsAt = 0;
	int64 EndsAt = 0;
	bool bSpecialAttack = false;
};
