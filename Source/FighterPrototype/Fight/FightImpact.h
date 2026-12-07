#pragma once

#include "FightContact.h"
#include "FightImpact.generated.h"

USTRUCT(BlueprintType)
struct FFightImpact
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	FFightContact Contact;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	FName Attacker;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	FName Defender;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	int32 Damage = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	int32 HealthAfter = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	int32 HitstunFrames = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	int32 BlockstunFrames = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	int32 HitstopFrames = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Combat")
	float KnockbackX = 0.0f;
};
