#pragma once

#include "FightCombatState.h"
#include "FightGuard.h"
#include "FightImpact.h"
#include "FightInputBuffer.h"
#include "GameFramework/Character.h"
#include "FighterCharacter.generated.h"

class USharedFighterStats;
class USharedNormalMoves;
class UFightSpecialMoves;
class UStaticMeshComponent;
struct FFightSpecialMove;

UCLASS()
class FIGHTERPROTOTYPE_API AFighterCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AFighterCharacter(const FObjectInitializer& ObjectInitializer);
	void AssignSlot(FName Slot, UFightSpecialMoves* InSpecialMoves);
	void FaceOpponent(const AFighterCharacter& Opponent);
	void MoveHorizontal(float WorldX);
	void Jump() override;
	void Crouch(bool bClientSimulation = false) override;
	void UnCrouch(bool bClientSimulation = false) override;
	void SetCombatHorizontal(float WorldX) { CombatInput.SetHorizontal(WorldX); }
	void RecordCombatButton(EFightButton Button, bool bPressed) { CombatInput.RecordButton(Button, bPressed, !bRoundLocked); }
	void SampleCombatInput(int64 Frame);
	void StepCombat(int64 Frame);
	FBox2D GetHurtBox() const;
	FBox2D GetPushBox() const;
	FBox2D GetAttackBox() const;
	TOptional<FFightContact> TryContact(const AFighterCharacter& Defender, int64 Frame);
	TOptional<FFightImpact> ReceiveContact(const AFighterCharacter& Attacker, const FFightContact& Contact);
	const FFightSpecialMove* GetActiveSpecial() const;
	int32 GetSpecialDirection() const { return SpecialDirection; }
	FBox2D GetLocalSpecialBox() const;
	void StepSpecialMotion();
	TOptional<FFightContact> TryLocalSpecialContact(const AFighterCharacter& Defender, int64 Frame);
	TOptional<FFightContact> TrySpecialContact(const AFighterCharacter& Defender, const FFightSpecialMove& Move,
		const FBox2D& Box, int32 Direction, int64 Instance, int64 Frame) const;
	TOptional<FFightImpact> ReceiveSpecialContact(const AFighterCharacter& Attacker, const FFightContact& Contact,
		const FFightSpecialMove& Move);
	void SetCombatMovementFrozen(bool bFrozen);
	void FinishRound();
	void OpenRoundInput();
	void SuppressBufferedInput();
	void ResetForRound(const FTransform& Spawn);

	UFUNCTION(BlueprintPure, Category = "Combat")
	FFightImpact GetLastReceivedImpact() const { return LastReceivedImpact; }

	UFUNCTION(BlueprintPure, Category = "Combat")
	int32 GetHealth() const { return Health; }

	int32 GetMaxHealth() const;

	UFUNCTION(BlueprintPure, Category = "Combat")
	EFightGuard GetGuard() const;

	UFUNCTION(BlueprintPure, Category = "Combat")
	FFightContact GetLastContact() const { return Contacts.GetLastContact(); }

	UFUNCTION(BlueprintPure, Category = "Combat")
	int64 GetContactCount() const { return Contacts.GetCount(); }

	UFUNCTION(BlueprintPure, Category = "Combat")
	EFightCombatState GetCombatState() const { return CombatState.GetState(); }

	UFUNCTION(BlueprintPure, Category = "Combat")
	int64 GetStunEndFrame() const { return CombatState.GetStunEndFrame(); }

	UFUNCTION(BlueprintPure, Category = "Combat")
	EFightNormal GetLastNormal() const { return CombatState.GetLastNormal(); }

	UFUNCTION(BlueprintPure, Category = "Combat")
	int64 GetLastNormalInstanceId() const { return CombatState.GetLastNormalInstanceId(); }

	UFUNCTION(BlueprintPure, Category = "Combat")
	int64 GetLastNormalStartFrame() const { return CombatState.GetLastNormalStartFrame(); }

	UFUNCTION(BlueprintPure, Category = "Combat")
	int64 GetNormalPhaseFrame() const { return CombatState.GetNormalPhaseFrame(CombatInput.GetSnapshot().Frame); }

	UFUNCTION(BlueprintPure, Category = "Combat|Special")
	int32 GetLastSpecialSlot() const { return LastSpecialSlot; }

	UFUNCTION(BlueprintPure, Category = "Combat|Special")
	int64 GetLastSpecialStartFrame() const { return LastSpecialStartFrame; }

	UFUNCTION(BlueprintPure, Category = "Combat|Special")
	int64 GetLastSpecialInstanceId() const { return LastSpecialInstanceId; }

	UFUNCTION(BlueprintPure, Category = "Combat|Special")
	int32 GetSpecialCooldownFrames(int32 Slot, int64 Frame) const;

	UFUNCTION(BlueprintPure, Category = "Combat|Special")
	bool IsSpecialWarningActive() const;

	FString GetCombatStateDebug() const;

	UFUNCTION(BlueprintPure, Category = "Combat")
	FString GetCombatInputDebug() const;

protected:
	void PostInitializeComponents() override;
	void OnStartCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust) override;
	void OnEndCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust) override;

private:
	void TryActivateBufferedNormal(int64 Frame);
	bool TryActivateBufferedSpecial(int64 Frame);
	void TryCancelBufferedNormal(int64 Frame);
	void ApplyNormalMovement(const FFightNormalMove& Move);
	TOptional<FFightImpact> ApplyContact(const AFighterCharacter& Attacker, const FFightContact& Contact,
		int32 BaseDamage, int32 BaseHitstun, int32 BaseBlockstun, int32 Hitstop, float Knockback);
	const FFightSpecialMove* GetSelectedSpecial() const;
	FVector GetSpecialCenter(const FFightSpecialMove& Move) const;

	FFightInputBuffer CombatInput;
	FFightCombatStateMachine CombatState;
	FFightContactTracker Contacts;
	FFightImpact LastReceivedImpact;
	bool bRestoreMovementTick = false;
	bool bDeferredUncrouch = false;
	bool bRoundLocked = false;
	int32 ChainCancels = 0;
	int32 ConfirmedComboHits = 0;
	int32 LastSpecialSlot = INDEX_NONE;
	int64 LastSpecialStartFrame = 0;
	int64 LastSpecialInstanceId = 0;
	int32 SpecialDirection = 1;
	int64 LastLocalSpecialContact = 0;
	FVector SpecialAnchor = FVector::ZeroVector;
	int64 SpecialReadyFrames[2] = {};

	UPROPERTY(VisibleInstanceOnly, Category = "Fighter")
	FName FighterSlot;

	UPROPERTY(VisibleDefaultsOnly, Category = "Fighter")
	TObjectPtr<USharedFighterStats> SharedStats;

	UPROPERTY(VisibleDefaultsOnly, Category = "Fighter")
	TSoftObjectPtr<USharedNormalMoves> SharedNormalsAsset;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Transient, Category = "Combat", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<USharedNormalMoves> SharedNormals;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Transient, Category = "Combat", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<UFightSpecialMoves> SpecialMoves;

	UPROPERTY(VisibleInstanceOnly, Transient, Category = "Fighter")
	int32 Health = 0;

	UPROPERTY()
	TObjectPtr<USceneComponent> CapsuleVisual;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> CapsuleBody;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> CapsuleTop;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> CapsuleBottom;
};
