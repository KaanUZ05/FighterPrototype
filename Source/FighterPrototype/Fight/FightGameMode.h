#pragma once

#include "FightCombatClock.h"
#include "GameFramework/GameModeBase.h"
#include "FightGameMode.generated.h"

class AFighterCharacter;
class AFightCameraActor;
class APlayerStart;
class ULocalPlayer;
struct FInputKeyEventArgs;

UCLASS()
class FIGHTERPROTOTYPE_API AFightGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AFightGameMode();
	void StartPlay() override;
	void RestartPlayer(AController* NewPlayer) override;
	void Tick(float DeltaSeconds) override;
	void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	bool RouteGamepadKey(const FInputKeyEventArgs& Event);

	UFUNCTION(BlueprintPure, Category = "Combat")
	int64 GetCombatFrame() const { return CombatClock.GetFrame(); }

	UFUNCTION(BlueprintCallable, Category = "Combat")
	void SetCombatDebugEnabled(bool bEnabled) { bCombatDebug = bEnabled; }

	TArray<FString> GetCombatDebugLines() const;

#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
	bool RunDummyCommand(float Direction, float Duration, bool bJump, bool bCrouch);
#endif

private:
	APlayerStart* FindSlotStart(FName Slot) const;
	void InitializeFighter(AFighterCharacter& Fighter, FName Slot) const;
	void UpdateFightView();
	void SetSharedView(APlayerController& Controller) const;

	UPROPERTY(Transient)
	TObjectPtr<AFighterCharacter> FighterA;

	UPROPERTY(Transient)
	TObjectPtr<AFighterCharacter> FighterB;

	UPROPERTY(Transient)
	TObjectPtr<AFightCameraActor> FightCamera;

	TWeakObjectPtr<ULocalPlayer> CreatedSecondPlayer;
	bool bChangedSplitScreenOverride = false;
	bool bPreviousSplitScreenOverride = false;
	FFightCombatClock CombatClock;
	bool bCombatPaused = false;
	bool bCombatDebug = false;

#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
	void StopDummyCommand();
	double DummyEndsAt = 0.0;
	float DummyDirection = 0.0f;
	bool bGamepadUsed = false;
#endif
};
