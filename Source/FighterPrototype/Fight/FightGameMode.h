#pragma once

#include "FightCombatClock.h"
#include "FightImpact.h"
#include "GameFramework/GameModeBase.h"
#include "FightGameMode.generated.h"

class AFighterCharacter;
class AFightCameraActor;
class APlayerStart;
class ULocalPlayer;
struct FInputKeyEventArgs;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FFightImpactEvent, const FFightImpact&, Impact);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FFightRoundKOEvent, FName, WinnerSlot, int64, Frame);

enum class EFightDebugBoxType : uint8 { Push, Hurt, Attack };

struct FFightDebugBox
{
	FBox2D Bounds;
	EFightDebugBoxType Type;
};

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

	UFUNCTION(BlueprintPure, Category = "Combat")
	int32 GetHitstopRemaining() const { return CombatClock.GetHitstopRemaining(); }

	UPROPERTY(BlueprintAssignable, Category = "Combat")
	FFightImpactEvent OnNormalImpact;

	UPROPERTY(BlueprintAssignable, Category = "Combat")
	FFightImpactEvent OnNormalBlocked;

	UPROPERTY(BlueprintAssignable, Category = "Combat|Round")
	FFightRoundKOEvent OnRoundKO;

	UFUNCTION(BlueprintPure, Category = "Combat|Round")
	bool IsRoundEnded() const { return bRoundEnded; }

	UFUNCTION(BlueprintPure, Category = "Combat|Round")
	FName GetRoundWinner() const { return RoundWinner; }

	UFUNCTION(BlueprintPure, Category = "Combat|Round")
	int32 GetRoundKOCount() const { return RoundKOCount; }

	UFUNCTION(BlueprintCallable, Category = "Combat|Round")
	bool ResetRound();

	UFUNCTION(BlueprintCallable, Category = "Combat")
	void SetCombatDebugEnabled(bool bEnabled);

	UFUNCTION(BlueprintPure, Category = "Combat")
	bool IsCombatDebugEnabled() const { return bCombatDebug; }

	UFUNCTION(BlueprintPure, Category = "Combat")
	int32 GetCombatDebugBoxCount() const { return GetCombatDebugBoxes().Num(); }

	TArray<FString> GetCombatDebugLines() const;
	TArray<FFightDebugBox> GetCombatDebugBoxes() const;

#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
	bool RunDummyCommand(float Direction, float Duration, bool bJump, bool bCrouch);
#endif

private:
	APlayerStart* FindSlotStart(FName Slot) const;
	void InitializeFighter(AFighterCharacter& Fighter, FName Slot) const;
	void UpdateFightView();
	void SetSharedView(APlayerController& Controller) const;
	void ResolveContacts(int64 Frame);
	void ResolveRoundKO(int64 Frame);
	void UpdateMovementFreeze();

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
	bool bCombatMovementFrozen = false;
	bool bRoundEnded = false;
	FName RoundWinner;
	int32 RoundKOCount = 0;

#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
	void StopDummyCommand();
	double DummyEndsAt = 0.0;
	float DummyDirection = 0.0f;
	bool bGamepadUsed = false;
#endif
};
