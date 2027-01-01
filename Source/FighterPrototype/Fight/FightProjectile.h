#pragma once

#include "FightSpecialMoves.h"
#include "GameFramework/Actor.h"
#include "FightProjectile.generated.h"

class UStaticMeshComponent;

UCLASS()
class FIGHTERPROTOTYPE_API AFightProjectile : public AActor
{
	GENERATED_BODY()

public:
	AFightProjectile();
	void Launch(const FFightSpecialMove& InMove, int32 InDirection, int64 InInstanceId, int64 Frame);
	FBox2D Advance(int64 Frame, const TOptional<FVector2D>& StageFaces);
	const FFightSpecialMove& GetMove() const { return Move; }
	int32 GetDirection() const { return Direction; }
	int64 GetInstanceId() const { return InstanceId; }
	bool IsExpired() const { return bExpired; }

private:
	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Visual;

	FFightSpecialMove Move;
	int64 InstanceId = 0;
	int64 ExpiresAt = 0;
	int32 Direction = 1;
	bool bExpired = false;
};
