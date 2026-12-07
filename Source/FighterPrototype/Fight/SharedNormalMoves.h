#pragma once

#include "Engine/DataAsset.h"
#include "SharedNormalMoves.generated.h"

UENUM(BlueprintType)
enum class EFightNormal : uint8
{
	LightPunch,
	HeavyPunch,
	LightKick,
	HeavyKick,
	CrouchLightKick,
	JumpLightKick
};

UENUM(BlueprintType)
enum class EFightNormalStance : uint8 { Standing, Crouching, Airborne };

UENUM(BlueprintType)
enum class EFightAttackLevel : uint8
{
	High,
	Mid,
	Low,
	Overhead
};

USTRUCT(BlueprintType)
struct FFightNormalMove
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Normal")
	EFightNormal Move = EFightNormal::LightPunch;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Normal")
	FName InputLabel;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Normal")
	EFightAttackLevel AttackLevel = EFightAttackLevel::High;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Normal")
	EFightNormalStance Stance = EFightNormalStance::Standing;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Timing", meta = (ClampMin = "0"))
	int32 StartupFrames = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Timing", meta = (ClampMin = "1"))
	int32 ActiveFrames = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Timing", meta = (ClampMin = "0"))
	int32 RecoveryFrames = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hit", meta = (ClampMin = "0"))
	int32 Damage = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hit", meta = (ClampMin = "0"))
	int32 HitstunFrames = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hit", meta = (ClampMin = "0"))
	int32 BlockstunFrames = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hit", meta = (ClampMin = "0", Units = "cm"))
	float RangeCm = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hit", meta = (ClampMin = "0", Units = "cm"))
	float HitboxWidthCm = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hit", meta = (ClampMin = "0", Units = "cm"))
	float HitboxHeightCm = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Normal")
	FString Notes;
};

USTRUCT(BlueprintType)
struct FFightNormalCancel
{
	GENERATED_BODY()

	FFightNormalCancel() = default;
	FFightNormalCancel(EFightNormal InFrom, EFightNormal InTo, int32 InFirst, int32 InLast)
		: From(InFrom), To(InTo), FirstAfterHit(InFirst), LastAfterHit(InLast) {}

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combo")
	EFightNormal From = EFightNormal::LightPunch;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combo")
	EFightNormal To = EFightNormal::LightKick;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combo", meta = (ClampMin = "1"))
	int32 FirstAfterHit = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combo", meta = (ClampMin = "1"))
	int32 LastAfterHit = 1;
};

UCLASS()
class FIGHTERPROTOTYPE_API USharedNormalMoves : public UDataAsset
{
	GENERATED_BODY()

public:
	const FFightNormalMove* FindMove(EFightNormal Move) const
	{
		return Moves.FindByPredicate([Move](const FFightNormalMove& Definition) { return Definition.Move == Move; });
	}

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Normals", meta = (TitleProperty = "InputLabel"))
	TArray<FFightNormalMove> Moves;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Impact", meta = (ClampMin = "0", Units = "cm"))
	float KnockbackCm = 24.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Impact", meta = (ClampMin = "0"))
	int32 HitstopFrames = 4;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Combo")
	TArray<FFightNormalCancel> CancelRules = {
		{ EFightNormal::LightPunch, EFightNormal::LightKick, 1, 4 },
		{ EFightNormal::LightKick, EFightNormal::HeavyPunch, 1, 1 }
	};
};
