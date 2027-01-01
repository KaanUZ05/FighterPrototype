#include "FightProjectile.h"

#include "FightCombatClock.h"
#include "Components/StaticMeshComponent.h"
#include "UObject/ConstructorHelpers.h"

AFightProjectile::AFightProjectile()
{
	Visual = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Visual"));
	SetRootComponent(Visual);
	Visual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Visual->SetGenerateOverlapEvents(false);
	Visual->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	Visual->SetStaticMesh(Sphere.Object);
}

void AFightProjectile::Launch(const FFightSpecialMove& InMove, int32 InDirection, int64 InInstanceId, int64 Frame)
{
	Move = InMove;
	Direction = InDirection;
	InstanceId = InInstanceId;
	ExpiresAt = Frame + Move.LifetimeFrames;
	Visual->SetWorldScale3D(FVector(Move.WidthCm, Move.WidthCm, Move.HeightCm) / 100.0);
}

FBox2D AFightProjectile::Advance(int64 Frame, const TOptional<FVector2D>& StageFaces)
{
	if (Frame >= ExpiresAt)
	{
		bExpired = true;
		return FBox2D(ForceInit);
	}
	const FVector Last = GetActorLocation();
	FVector Next = Last;
	Next.X += Direction * Move.TravelSpeed / FFightCombatClock::FramesPerSecond;
	if (StageFaces)
	{
		bExpired = Next.X <= StageFaces->X || Next.X >= StageFaces->Y;
		Next.X = FMath::Clamp(Next.X, StageFaces->X, StageFaces->Y);
	}
	Next.Y = 0.0;
	SetActorLocation(Next);
	FBox2D Swept = Move.MakeHitbox(Last);
	Swept += Move.MakeHitbox(Next);
	return Swept;
}
