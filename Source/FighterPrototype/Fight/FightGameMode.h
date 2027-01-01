#pragma once

#include "FightCombatClock.h"
#include "FightImpact.h"
#include "FightMatch.h"
#include "GameFramework/GameModeBase.h"
#include "InputCoreTypes.h"
#include "FightGameMode.generated.h"

class AFighterCharacter;
class AFightCameraActor;
class AFightProjectile;
class UFightHUDWidget;
class UFightSpecialMoves;
class APlayerStart;
class ULocalPlayer;
struct FInputKeyEventArgs;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FFightImpactEvent, const FFightImpact&, Impact);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FFightRoundKOEvent, FName, WinnerSlot, int64, Frame);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FFightMatchStateEvent);

enum class EFightDebugBoxType : uint8 { Push, Hurt, Attack, AreaWarning, AreaActive, Lunge, Burst, Projectile };

struct FFightDebugBox
{
	FBox2D Bounds;
	EFightDebugBoxType Type;
	int32 Direction = 1;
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
	bool RouteMatchInput(const FInputKeyEventArgs& Event);
	bool ToggleMatchPause();
	bool ActivateMatchMenu();

	UFUNCTION(BlueprintPure, Category = "Combat|Round")
	bool IsMatchPaused() const;

	UFUNCTION(BlueprintCallable, Category = "Combat|Round")
	bool Rematch();

	UFUNCTION(BlueprintPure, Category = "Combat")
	int64 GetCombatFrame() const { return CombatClock.GetFrame(); }

	UFUNCTION(BlueprintPure, Category = "Combat")
	int32 GetHitstopRemaining() const { return CombatClock.GetHitstopRemaining(); }

	UPROPERTY(BlueprintAssignable, Category = "Combat")
	FFightImpactEvent OnNormalImpact;

	UPROPERTY(BlueprintAssignable, Category = "Combat")
	FFightImpactEvent OnNormalBlocked;

	UPROPERTY(BlueprintAssignable, Category = "Combat|Special")
	FFightImpactEvent OnSpecialImpact;

	UPROPERTY(BlueprintAssignable, Category = "Combat|Round")
	FFightRoundKOEvent OnRoundKO;

	UPROPERTY(BlueprintAssignable, Category = "Combat|Round")
	FFightMatchStateEvent OnMatchStateChanged;

	UFUNCTION(BlueprintPure, Category = "Combat|Round")
	bool IsRoundEnded() const { return Match.IsRoundEnded(); }

	UFUNCTION(BlueprintPure, Category = "Combat|Round")
	FName GetRoundWinner() const;

	UFUNCTION(BlueprintPure, Category = "Combat|Round")
	EFightMatchPhase GetMatchPhase() const { return Match.GetPhase(); }

	UFUNCTION(BlueprintPure, Category = "Combat|Round")
	EFightRoundEnd GetRoundEndReason() const { return Match.GetRoundEnd(); }

	UFUNCTION(BlueprintPure, Category = "Combat|Round")
	int32 GetRoundNumber() const { return Match.GetRoundNumber(); }

	UFUNCTION(BlueprintPure, Category = "Combat|Round")
	int32 GetRoundWins(int32 Slot) const { return Match.GetWins(Slot); }

	UFUNCTION(BlueprintPure, Category = "Combat|Round")
	int32 GetRoundFramesRemaining() const { return Match.GetRoundFrames(); }

	UFUNCTION(BlueprintPure, Category = "Combat|Round")
	int32 GetCountdownFramesRemaining() const { return Match.GetCountdownFrames(); }

	UFUNCTION(BlueprintPure, Category = "Combat|HUD")
	UFightHUDWidget* GetFightHUD() const { return FightHUD; }

	int32 GetFighterHealth(int32 Slot) const;
	int32 GetFighterMaxHealth(int32 Slot) const;
	int32 GetFighterSpecialCooldown(int32 FighterIndex, int32 SpecialIndex) const;

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
	void LimitRoundFramesForPIE(int32 Frames) { Match.LimitRoundFramesForPIE(Frames); }
#endif

	UFUNCTION(BlueprintPure, Category = "Combat|Round")
	int32 GetRoundKOCount() const { return RoundKOCount; }

	UFUNCTION(BlueprintPure, Category = "Combat|Special")
	int32 GetActiveProjectileCount() const { return Projectiles.Num(); }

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
	TArray<FFightDebugBox> GetSpecialVisualBoxes() const;

#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
	bool RunDummyCommand(float Direction, float Duration, bool bJump, bool bCrouch);
#endif

private:
	APlayerStart* FindSlotStart(FName Slot) const;
	void InitializeFighter(AFighterCharacter& Fighter, FName Slot);
	void UpdateFightView();
	void SetSharedView(APlayerController& Controller) const;
	void ResolveContacts(int64 Frame);
	void LaunchProjectile(AFighterCharacter& Fighter, int64 Frame);
	void ClearProjectiles();
	void StepMatch(int64 Frame);
	void FinishRound(EFightRoundEnd Reason, int64 Frame);
	void UpdateMovementFreeze();
	void SynchronizePause(bool bPaused);
	void UpdateMenuInputMode();
	void PrepareRound(const FTransform& StartA, const FTransform& StartB);

	UPROPERTY(Transient)
	TObjectPtr<AFighterCharacter> FighterA;

	UPROPERTY(Transient)
	TObjectPtr<AFighterCharacter> FighterB;

	UPROPERTY(Transient)
	TObjectPtr<AFightCameraActor> FightCamera;

	UPROPERTY(Transient)
	TObjectPtr<UFightHUDWidget> FightHUD;

	UPROPERTY(Transient)
	TArray<TObjectPtr<AFightProjectile>> Projectiles;

	UPROPERTY(EditDefaultsOnly, Category = "Fighters")
	TSoftObjectPtr<UFightSpecialMoves> FighterASpecials;

	UPROPERTY(EditDefaultsOnly, Category = "Fighters")
	TSoftObjectPtr<UFightSpecialMoves> FighterBSpecials;

	TWeakObjectPtr<ULocalPlayer> CreatedSecondPlayer;
	bool bChangedSplitScreenOverride = false;
	bool bPreviousSplitScreenOverride = false;
	FFightCombatClock CombatClock;
	FFightMatch Match;
	bool bCombatPaused = false;
	bool bCombatDebug = false;
	bool bCombatMovementFrozen = false;
	int32 RoundKOCount = 0;
	TSet<FKey> PausedButtons;
	TSet<FKey> PausedAxes;

#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
	void StopDummyCommand();
	double DummyEndsAt = 0.0;
	float DummyDirection = 0.0f;
	bool bGamepadUsed = false;
#endif
};
