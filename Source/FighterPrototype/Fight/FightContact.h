#pragma once

#include "SharedNormalMoves.h"
#include "FightContact.generated.h"

USTRUCT(BlueprintType)
struct FFightContact
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	int64 Frame = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	int64 InstanceId = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	EFightNormal Move = EFightNormal::LightPunch;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	FName SpecialMove;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	int32 Direction = 1;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	bool bBlocked = false;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	int32 ComboHits = 0;
};

namespace FightBoxes
{
	inline FBox2D Hurt(const FVector& Origin, double Radius, double HalfHeight)
	{
		return FBox2D(FVector2D(Origin.X - Radius, Origin.Z - HalfHeight),
			FVector2D(Origin.X + Radius, Origin.Z + HalfHeight));
	}

	inline FBox2D Attack(const FVector& Origin, int32 Direction, double OriginHalfHeight, double StandingHalfHeight,
		const FFightNormalMove& Move)
	{
		if (Move.RangeCm <= 0 || Move.HitboxWidthCm <= 0 || Move.HitboxHeightCm <= 0)
		{
			return FBox2D(ForceInit);
		}

		double HeightFraction = 0.55;
		switch (Move.AttackLevel)
		{
		case EFightAttackLevel::High: HeightFraction = 0.7; break;
		case EFightAttackLevel::Low: HeightFraction = 0.25; break;
		case EFightAttackLevel::Overhead: HeightFraction = 0.9; break;
		case EFightAttackLevel::Mid: break;
		}
		// The jump kick strikes down near the feet while retaining overhead guard rules.
		if (Move.Stance == EFightNormalStance::Airborne)
		{
			HeightFraction = 0.27;
		}
		const double CenterZ = Origin.Z - OriginHalfHeight + StandingHalfHeight * (2.0 * HeightFraction);
		const double HalfBoxHeight = Move.HitboxHeightCm * 0.5;
		const double Front = Origin.X + Direction * Move.RangeCm;
		const double Back = Origin.X + Direction * FMath::Max(0.0f, Move.RangeCm - Move.HitboxWidthCm);
		return FBox2D(FVector2D(FMath::Min(Front, Back), CenterZ - HalfBoxHeight),
			FVector2D(FMath::Max(Front, Back), CenterZ + HalfBoxHeight));
	}

	inline bool Overlaps(const FBox2D& A, const FBox2D& B)
	{
		return A.bIsValid && B.bIsValid && A.Intersect(B);
	}
}

class FFightContactTracker
{
public:
	bool CanContact(int64 InstanceId) const { return InstanceId > LastContact.InstanceId; }

	void Record(const FFightContact& Contact)
	{
		check(CanContact(Contact.InstanceId));
		LastContact = Contact;
		++Count;
	}

	const FFightContact& GetLastContact() const { return LastContact; }
	int64 GetCount() const { return Count; }

private:
	FFightContact LastContact;
	int64 Count = 0;
};
