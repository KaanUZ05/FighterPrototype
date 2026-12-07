#pragma once

#include "FightCombatState.h"
#include "FightInputBuffer.h"
#include "FightGuard.generated.h"

UENUM(BlueprintType)
enum class EFightGuard : uint8 { None, Standing, Crouching };

namespace FightGuard
{
	inline EFightGuard Resolve(EFightCombatState State, const FFightInputSnapshot& Input, bool bGrounded, bool bCrouched)
	{
		if (!bGrounded || Input.Direction != EFightDirection::Back)
		{
			return EFightGuard::None;
		}
		switch (State)
		{
		case EFightCombatState::Idle:
		case EFightCombatState::Walk:
		case EFightCombatState::Crouch:
		case EFightCombatState::Blockstun:
			return bCrouched ? EFightGuard::Crouching : EFightGuard::Standing;
		default:
			return EFightGuard::None;
		}
	}

	inline bool Blocks(EFightGuard Guard, EFightAttackLevel Level)
	{
		// Geometry runs first, so a high attack may already have missed a crouching target.
		return (Guard == EFightGuard::Standing && Level != EFightAttackLevel::Low)
			|| (Guard == EFightGuard::Crouching && Level != EFightAttackLevel::Overhead);
	}
}
