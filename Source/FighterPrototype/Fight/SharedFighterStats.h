#pragma once

#include "Engine/DataAsset.h"
#include "SharedFighterStats.generated.h"

UCLASS()
class FIGHTERPROTOTYPE_API USharedFighterStats : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditDefaultsOnly, Category = "Fighter", meta = (ClampMin = "1"))
	float CapsuleRadius = 0.0f;

	UPROPERTY(EditDefaultsOnly, Category = "Fighter", meta = (ClampMin = "1"))
	float StandingHalfHeight = 0.0f;

	UPROPERTY(EditDefaultsOnly, Category = "Fighter", meta = (ClampMin = "1"))
	float CrouchingHalfHeight = 0.0f;

	UPROPERTY(EditDefaultsOnly, Category = "Fighter", meta = (ClampMin = "0"))
	float ForwardWalkSpeed = 0.0f;

	UPROPERTY(EditDefaultsOnly, Category = "Fighter", meta = (ClampMin = "0"))
	float BackwardWalkSpeed = 0.0f;

	UPROPERTY(EditDefaultsOnly, Category = "Fighter", meta = (ClampMin = "0"))
	float GroundAcceleration = 0.0f;

	UPROPERTY(EditDefaultsOnly, Category = "Fighter", meta = (ClampMin = "0"))
	float JumpApex = 0.0f;

	UPROPERTY(EditDefaultsOnly, Category = "Fighter", meta = (ClampMin = "0"))
	float GravityScale = 0.0f;

	UPROPERTY(EditDefaultsOnly, Category = "Fighter", meta = (ClampMin = "1"))
	int32 MaxHealth = 0;

	UPROPERTY(EditDefaultsOnly, Category = "Fighter", meta = (ClampMin = "1"))
	int32 InputBufferFrames = 6;
};
