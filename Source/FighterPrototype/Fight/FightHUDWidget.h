#pragma once

#include "Blueprint/UserWidget.h"
#include "FightImpact.h"
#include "FightMatch.h"
#include "FightHUDWidget.generated.h"

class AFightGameMode;
class UProgressBar;
class UTextBlock;

UCLASS()
class FIGHTERPROTOTYPE_API UFightHUDWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintPure, Category = "Fight|HUD")
	int32 GetDisplayedHealth(int32 FighterIndex) const;

	UFUNCTION(BlueprintPure, Category = "Fight|HUD")
	int32 GetDisplayedSeconds() const;

	UFUNCTION(BlueprintPure, Category = "Fight|HUD")
	FString GetDisplayedScore() const;

	UFUNCTION(BlueprintPure, Category = "Fight|HUD")
	FString GetDisplayedMessage() const;

	UFUNCTION(BlueprintPure, Category = "Fight|HUD")
	FString GetDisplayedCue() const;

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeConstruct() override;
	virtual void NativeDestruct() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

private:
	UTextBlock* MakeText(FName Name, int32 Size, ETextJustify::Type Justification);
	void RefreshHealth();

	UFUNCTION()
	void RefreshMatch();

	UFUNCTION()
	void ShowImpact(const FFightImpact& Impact);

	TWeakObjectPtr<AFightGameMode> Mode;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTextBlock>> HealthValues;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UProgressBar>> HealthBars;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> Timer;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> RoundLabel;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> Score;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> Message;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> Cue;

	EFightMatchPhase ShownPhase = EFightMatchPhase::Countdown;
	int64 FightMessageUntil = 0;
	int64 CueUntil = 0;
};
