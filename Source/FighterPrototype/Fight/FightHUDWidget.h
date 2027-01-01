#pragma once

#include "Blueprint/UserWidget.h"
#include "FightImpact.h"
#include "FightMatch.h"
#include "FightHUDWidget.generated.h"

class AFightGameMode;
class UBorder;
class UButton;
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

	UFUNCTION(BlueprintPure, Category = "Fight|HUD")
	FString GetDisplayedSpecialCooldown(int32 FighterIndex) const;

	UFUNCTION(BlueprintPure, Category = "Fight|HUD")
	FString GetDisplayedMenuTitle() const;

	UFUNCTION(BlueprintPure, Category = "Fight|HUD")
	UButton* GetMenuActionButton() const;

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeConstruct() override;
	virtual void NativeDestruct() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnPreviewKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;

private:
	UTextBlock* MakeText(FName Name, int32 Size, ETextJustify::Type Justification);
	void RefreshHealth();
	void RefreshSpecialCooldowns();
	void RefreshMenu();

	UFUNCTION()
	void UseMenuButton();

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
	TArray<TObjectPtr<UTextBlock>> SpecialCooldowns;

	FIntPoint ShownCooldowns[2] = { FIntPoint(-1, -1), FIntPoint(-1, -1) };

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

	UPROPERTY(Transient)
	TObjectPtr<UBorder> Menu;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> MenuTitle;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> MenuActionText;

	UPROPERTY(Transient)
	TObjectPtr<UButton> MenuAction;

	EFightMatchPhase ShownPhase = EFightMatchPhase::Countdown;
	int64 FightMessageUntil = 0;
	int64 CueUntil = 0;
};
