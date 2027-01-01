#pragma once

#include "SharedNormalMoves.h"
#include "FightSpecialMoves.generated.h"

UENUM(BlueprintType)
enum class EFightSpecialBehavior : uint8
{
	Lunge,
	Projectile,
	Area,
	Burst
};

USTRUCT(BlueprintType)
struct FFightSpecialMove
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Special")
	FName MoveId;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Special")
	EFightSpecialBehavior Behavior = EFightSpecialBehavior::Burst;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Timing", meta = (ClampMin = "0"))
	int32 StartupFrames = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Timing", meta = (ClampMin = "1"))
	int32 ActiveFrames = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Timing", meta = (ClampMin = "0"))
	int32 RecoveryFrames = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Timing", meta = (ClampMin = "0"))
	int32 CooldownFrames = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Impact", meta = (ClampMin = "0"))
	int32 Damage = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Impact")
	EFightAttackLevel AttackLevel = EFightAttackLevel::Mid;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Impact", meta = (ClampMin = "1"))
	int32 HitstunFrames = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Impact", meta = (ClampMin = "1"))
	int32 BlockstunFrames = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Impact", meta = (ClampMin = "0"))
	int32 HitstopFrames = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Impact", meta = (ClampMin = "0", Units = "cm"))
	float KnockbackCm = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hitbox", meta = (Units = "cm"))
	float OffsetXCm = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hitbox", meta = (Units = "cm"))
	float OffsetZCm = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hitbox", meta = (ClampMin = "1", Units = "cm"))
	float WidthCm = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hitbox", meta = (ClampMin = "1", Units = "cm"))
	float HeightCm = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Behavior", meta = (ClampMin = "0", Units = "cm/s"))
	float TravelSpeed = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Behavior", meta = (ClampMin = "0"))
	int32 LifetimeFrames = 0;

	bool IsPlayable() const
	{
		if (MoveId.IsNone() || StartupFrames < 0 || ActiveFrames < 1 || RecoveryFrames < 0 ||
			CooldownFrames < 0 || Damage < 0 || HitstunFrames < 1 || BlockstunFrames < 1 || HitstopFrames < 0 ||
			!FMath::IsFinite(KnockbackCm) || KnockbackCm < 0.0f ||
			!FMath::IsFinite(OffsetXCm) || !FMath::IsFinite(OffsetZCm) ||
			!FMath::IsFinite(WidthCm) || WidthCm <= 0.0f || !FMath::IsFinite(HeightCm) || HeightCm <= 0.0f)
		{
			return false;
		}
		switch (Behavior)
		{
		case EFightSpecialBehavior::Lunge: return FMath::IsFinite(TravelSpeed) && TravelSpeed > 0.0f;
		case EFightSpecialBehavior::Projectile: return FMath::IsFinite(TravelSpeed) && TravelSpeed > 0.0f && LifetimeFrames > 0;
		case EFightSpecialBehavior::Area:
		case EFightSpecialBehavior::Burst: return true;
		}
		return false;
	}

	FBox2D MakeHitbox(const FVector& Center) const
	{
		const FVector2D Position(Center.X, Center.Z);
		const FVector2D Extent(WidthCm * 0.5, HeightCm * 0.5);
		return FBox2D(Position - Extent, Position + Extent);
	}
};

UCLASS()
class FIGHTERPROTOTYPE_API UFightSpecialMoves : public UDataAsset
{
	GENERATED_BODY()

public:
	const FFightSpecialMove* FindSlot(int32 Slot) const { return Slots.IsValidIndex(Slot) ? &Slots[Slot] : nullptr; }

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Special", meta = (TitleProperty = "MoveId"))
	TArray<FFightSpecialMove> Slots;
};
