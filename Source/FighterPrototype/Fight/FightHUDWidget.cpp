#include "FightHUDWidget.h"

#include "FightGameMode.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/ProgressBar.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"

namespace
{
	const FLinearColor FighterColors[] = { FLinearColor(0.31f, 0.72f, 0.72f), FLinearColor(0.93f, 0.53f, 0.25f) };

	FText FighterName(FName Slot)
	{
		return Slot == TEXT("FighterA") ? NSLOCTEXT("FightHUD", "FighterA", "Fighter A")
			: NSLOCTEXT("FightHUD", "FighterB", "Fighter B");
	}

	int32 FramesToSeconds(int32 Frames)
	{
		return FMath::DivideAndRoundUp(Frames, FFightCombatClock::FramesPerSecond);
	}
}

UTextBlock* UFightHUDWidget::MakeText(FName Name, int32 Size, ETextJustify::Type Justification)
{
	UTextBlock* Text = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), Name);
	FSlateFontInfo Font = Text->GetFont();
	Font.Size = Size;
	Text->SetFont(Font);
	Text->SetJustification(Justification);
	Text->SetColorAndOpacity(FSlateColor(FLinearColor(0.96f, 0.97f, 0.98f)));
	Text->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.85f));
	Text->SetShadowOffset(FVector2D(1.0, 2.0));
	return Text;
}

TSharedRef<SWidget> UFightHUDWidget::RebuildWidget()
{
	if (!WidgetTree->RootWidget)
	{
		UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("FightCanvas"));
		WidgetTree->RootWidget = Root;
		Root->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
		UBorder* Panel = WidgetTree->ConstructWidget<UBorder>();
		Panel->SetVisibility(ESlateVisibility::HitTestInvisible);
		Panel->SetBrushColor(FLinearColor(0.014f, 0.022f, 0.031f, 0.96f));
		Panel->SetPadding(FMargin(18.0f, 9.0f));
		UCanvasPanelSlot* PanelSlot = Root->AddChildToCanvas(Panel);
		PanelSlot->SetAnchors(FAnchors(0.10f, 0.0f, 0.90f, 0.0f));
		PanelSlot->SetOffsets(FMargin(0.0f, 18.0f, 0.0f, 108.0f));

		UHorizontalBox* Strip = WidgetTree->ConstructWidget<UHorizontalBox>();
		Panel->SetContent(Strip);
		for (int32 FighterIndex = 0; FighterIndex < 2; ++FighterIndex)
		{
			if (FighterIndex == 1)
			{
				USizeBox* CenterSize = WidgetTree->ConstructWidget<USizeBox>();
				CenterSize->SetWidthOverride(126.0f);
				Strip->AddChildToHorizontalBox(CenterSize)->SetPadding(FMargin(16.0f, 0.0f));
				UVerticalBox* Center = WidgetTree->ConstructWidget<UVerticalBox>();
				CenterSize->SetContent(Center);
				RoundLabel = MakeText(TEXT("RoundLabel"), 13, ETextJustify::Center);
				Timer = MakeText(TEXT("RoundTimer"), 36, ETextJustify::Center);
				Score = MakeText(TEXT("RoundScore"), 17, ETextJustify::Center);
				Center->AddChildToVerticalBox(RoundLabel);
				Center->AddChildToVerticalBox(Timer);
				Center->AddChildToVerticalBox(Score);
			}

			const auto Justify = FighterIndex == 0 ? ETextJustify::Left : ETextJustify::Right;
			UVerticalBox* Side = WidgetTree->ConstructWidget<UVerticalBox>();
			UHorizontalBoxSlot* SideSlot = Strip->AddChildToHorizontalBox(Side);
			SideSlot->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
			SideSlot->SetVerticalAlignment(VAlign_Center);
			UTextBlock* Label = MakeText(FighterIndex == 0 ? TEXT("LabelA") : TEXT("LabelB"), 15, Justify);
			Label->SetText(FighterName(FighterIndex == 0 ? FName(TEXT("FighterA")) : FName(TEXT("FighterB"))));
			Label->SetColorAndOpacity(FSlateColor(FighterColors[FighterIndex]));
			Side->AddChildToVerticalBox(Label);
			HealthValues.Add(MakeText(FighterIndex == 0 ? TEXT("HealthA") : TEXT("HealthB"), 24, Justify));
			Side->AddChildToVerticalBox(HealthValues.Last());
			UProgressBar* Bar = WidgetTree->ConstructWidget<UProgressBar>();
			Bar->SetBarFillType(FighterIndex == 0 ? EProgressBarFillType::LeftToRight : EProgressBarFillType::RightToLeft);
			Bar->SetFillColorAndOpacity(FighterColors[FighterIndex]);
			USizeBox* BarHeight = WidgetTree->ConstructWidget<USizeBox>();
			BarHeight->SetHeightOverride(10.0f);
			BarHeight->SetContent(Bar);
			HealthBars.Add(Bar);
			Side->AddChildToVerticalBox(BarHeight)->SetPadding(FMargin(0.0f, 5.0f, 0.0f, 0.0f));
			SpecialCooldowns.Add(MakeText(FighterIndex == 0 ? TEXT("SpecialsA") : TEXT("SpecialsB"), 14, Justify));
			Side->AddChildToVerticalBox(SpecialCooldowns.Last());
		}

		Cue = MakeText(TEXT("HitCue"), 18, ETextJustify::Center);
		Cue->SetVisibility(ESlateVisibility::HitTestInvisible);
		UCanvasPanelSlot* CueSlot = Root->AddChildToCanvas(Cue);
		CueSlot->SetAnchors(FAnchors(0.5f, 0.0f));
		CueSlot->SetAlignment(FVector2D(0.5, 0.0));
		CueSlot->SetPosition(FVector2D(0.0, 135.0));
		CueSlot->SetAutoSize(true);
		Message = MakeText(TEXT("RoundMessage"), 42, ETextJustify::Center);
		Message->SetVisibility(ESlateVisibility::HitTestInvisible);
		UCanvasPanelSlot* MessageSlot = Root->AddChildToCanvas(Message);
		MessageSlot->SetAnchors(FAnchors(0.5f, 0.43f));
		MessageSlot->SetAlignment(FVector2D(0.5, 0.5));
		MessageSlot->SetAutoSize(true);

		Menu = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("MatchMenu"));
		Menu->SetVisibility(ESlateVisibility::Collapsed);
		Menu->SetBrushColor(FLinearColor(0.014f, 0.022f, 0.031f, 0.98f));
		Menu->SetPadding(FMargin(28.0f, 22.0f));
		UCanvasPanelSlot* MenuSlot = Root->AddChildToCanvas(Menu);
		MenuSlot->SetAnchors(FAnchors(0.5f, 0.5f));
		MenuSlot->SetAlignment(FVector2D(0.5, 0.5));
		MenuSlot->SetAutoSize(true);

		USizeBox* MenuSize = WidgetTree->ConstructWidget<USizeBox>();
		MenuSize->SetMinDesiredWidth(340.0f);
		Menu->SetContent(MenuSize);
		UVerticalBox* MenuStack = WidgetTree->ConstructWidget<UVerticalBox>();
		MenuSize->SetContent(MenuStack);
		MenuTitle = MakeText(TEXT("MenuTitle"), 34, ETextJustify::Center);
		MenuStack->AddChildToVerticalBox(MenuTitle);
		MenuAction = WidgetTree->ConstructWidget<UButton>(UButton::StaticClass(), TEXT("MenuAction"));
		MenuAction->SetBackgroundColor(FLinearColor(0.35f, 0.57f, 0.62f));
		MenuActionText = MakeText(TEXT("MenuActionLabel"), 22, ETextJustify::Center);
		MenuAction->SetContent(MenuActionText);
		MenuStack->AddChildToVerticalBox(MenuAction)->SetPadding(FMargin(0.0f, 18.0f, 0.0f, 0.0f));
	}
	return Super::RebuildWidget();
}

void UFightHUDWidget::NativeConstruct()
{
	Super::NativeConstruct();
	SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	Mode = GetWorld()->GetAuthGameMode<AFightGameMode>();
	if (Mode.IsValid())
	{
		Mode->OnMatchStateChanged.AddUniqueDynamic(this, &UFightHUDWidget::RefreshMatch);
		Mode->OnNormalImpact.AddUniqueDynamic(this, &UFightHUDWidget::ShowImpact);
		Mode->OnSpecialImpact.AddUniqueDynamic(this, &UFightHUDWidget::ShowImpact);
		MenuAction->OnClicked.AddUniqueDynamic(this, &UFightHUDWidget::UseMenuButton);
		RefreshMatch();
	}
}

void UFightHUDWidget::NativeDestruct()
{
	if (Mode.IsValid())
	{
		Mode->OnMatchStateChanged.RemoveDynamic(this, &UFightHUDWidget::RefreshMatch);
		Mode->OnNormalImpact.RemoveDynamic(this, &UFightHUDWidget::ShowImpact);
		Mode->OnSpecialImpact.RemoveDynamic(this, &UFightHUDWidget::ShowImpact);
	}
	MenuAction->OnClicked.RemoveDynamic(this, &UFightHUDWidget::UseMenuButton);
	Mode.Reset();
	Super::NativeDestruct();
}

void UFightHUDWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	if (Mode.IsValid())
	{
		RefreshSpecialCooldowns();
	}
	if (Mode.IsValid() && CueUntil > 0 && Mode->GetCombatFrame() >= CueUntil)
	{
		CueUntil = 0;
		Cue->SetText(FText::GetEmpty());
	}
	if (Mode.IsValid() && FightMessageUntil > 0 && Mode->GetCombatFrame() >= FightMessageUntil)
	{
		FightMessageUntil = 0;
		Message->SetText(FText::GetEmpty());
	}
}

FString UFightHUDWidget::GetDisplayedSpecialCooldown(int32 FighterIndex) const
{
	return SpecialCooldowns.IsValidIndex(FighterIndex) ? SpecialCooldowns[FighterIndex]->GetText().ToString() : FString();
}

void UFightHUDWidget::RefreshSpecialCooldowns()
{
	for (int32 FighterIndex = 0; FighterIndex < SpecialCooldowns.Num(); ++FighterIndex)
	{
		const bool bFighting = Mode->GetMatchPhase() == EFightMatchPhase::Fighting;
		const FIntPoint Seconds = bFighting
			? FIntPoint(FramesToSeconds(Mode->GetFighterSpecialCooldown(FighterIndex, 0)),
				FramesToSeconds(Mode->GetFighterSpecialCooldown(FighterIndex, 1)))
			: FIntPoint::ZeroValue;
		if (Seconds != ShownCooldowns[FighterIndex])
		{
			ShownCooldowns[FighterIndex] = Seconds;
			FString Status;
			if (Seconds.X > 0)
			{
				Status = FString::Printf(TEXT("S1 %ds"), Seconds.X);
			}
			if (Seconds.Y > 0)
			{
				Status += FString::Printf(TEXT("%sS2 %ds"), Status.IsEmpty() ? TEXT("") : TEXT("    "), Seconds.Y);
			}
			SpecialCooldowns[FighterIndex]->SetText(FText::FromString(Status));
		}
	}
}

FReply UFightHUDWidget::NativeOnPreviewKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	if (Mode.IsValid() && InKeyEvent.GetKey() == EKeys::Escape)
	{
		if (!InKeyEvent.IsRepeat())
		{
			Mode->ToggleMatchPause();
		}
		return FReply::Handled();
	}
	return Super::NativeOnPreviewKeyDown(MyGeometry, InKeyEvent);
}

void UFightHUDWidget::RefreshHealth()
{
	for (int32 FighterIndex = 0; FighterIndex < HealthValues.Num(); ++FighterIndex)
	{
		const int32 HP = Mode->GetFighterHealth(FighterIndex);
		HealthValues[FighterIndex]->SetText(FText::AsNumber(HP, &FNumberFormattingOptions::DefaultNoGrouping()));
		HealthBars[FighterIndex]->SetPercent(static_cast<float>(HP) / FMath::Max(1, Mode->GetFighterMaxHealth(FighterIndex)));
	}
}

void UFightHUDWidget::RefreshMatch()
{
	if (!Mode.IsValid())
	{
		return;
	}
	RefreshHealth();
	RefreshSpecialCooldowns();
	Timer->SetText(FText::AsNumber(FramesToSeconds(Mode->GetRoundFramesRemaining())));
	Score->SetText(FText::Format(NSLOCTEXT("FightHUD", "Score", "{0}  –  {1}"), Mode->GetRoundWins(0), Mode->GetRoundWins(1)));
	RoundLabel->SetText(FText::Format(NSLOCTEXT("FightHUD", "RoundNumber", "ROUND {0}"), Mode->GetRoundNumber()));

	const EFightMatchPhase Current = Mode->GetMatchPhase();
	switch (Current)
	{
	case EFightMatchPhase::Countdown:
		FightMessageUntil = 0;
		CueUntil = 0;
		Cue->SetText(FText::GetEmpty());
		Message->SetText(FText::AsNumber(FramesToSeconds(Mode->GetCountdownFramesRemaining())));
		break;
	case EFightMatchPhase::Fighting:
		if (ShownPhase == EFightMatchPhase::Countdown)
		{
			FightMessageUntil = Mode->GetCombatFrame() + 36;
			Message->SetText(NSLOCTEXT("FightHUD", "Fight", "FIGHT"));
		}
		break;
	case EFightMatchPhase::RoundOver:
	case EFightMatchPhase::MatchOver:
		FightMessageUntil = 0;
		if (Mode->GetRoundWinner().IsNone())
		{
			Message->SetText(NSLOCTEXT("FightHUD", "Draw", "Draw"));
		}
		else
		{
			Message->SetText(FText::Format(NSLOCTEXT("FightHUD", "Winner", "{0} wins"), FighterName(Mode->GetRoundWinner())));
		}
		break;
	}
	ShownPhase = Current;
	RefreshMenu();
}

void UFightHUDWidget::RefreshMenu()
{
	const bool bPaused = Mode->IsMatchPaused();
	const bool bMatchOver = Mode->GetMatchPhase() == EFightMatchPhase::MatchOver;
	const bool bShowMenu = bPaused || bMatchOver;
	Menu->SetVisibility(bShowMenu ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	Message->SetVisibility(bShowMenu ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible);
	if (bPaused)
	{
		MenuTitle->SetText(NSLOCTEXT("FightHUD", "Paused", "Paused"));
		MenuActionText->SetText(NSLOCTEXT("FightHUD", "Resume", "Resume"));
	}
	else if (bMatchOver)
	{
		MenuTitle->SetText(FText::Format(NSLOCTEXT("FightHUD", "MatchWinner", "{0} wins the match"), FighterName(Mode->GetRoundWinner())));
		MenuActionText->SetText(NSLOCTEXT("FightHUD", "Rematch", "Rematch"));
	}
}

void UFightHUDWidget::UseMenuButton()
{
	if (Mode.IsValid() && Menu->GetVisibility() == ESlateVisibility::Visible)
	{
		Mode->ActivateMatchMenu();
	}
}

void UFightHUDWidget::ShowImpact(const FFightImpact& Impact)
{
	if (!Mode.IsValid())
	{
		return;
	}
	RefreshHealth();
	CueUntil = Mode->GetCombatFrame() + 45;
	if (Impact.Contact.bBlocked)
	{
		Cue->SetText(NSLOCTEXT("FightHUD", "Block", "BLOCK"));
	}
	else if (Impact.Contact.ComboHits > 1)
	{
		Cue->SetText(FText::Format(NSLOCTEXT("FightHUD", "Combo", "{0} HIT COMBO"), Impact.Contact.ComboHits));
	}
	else
	{
		Cue->SetText(FText::Format(NSLOCTEXT("FightHUD", "Hit", "HIT  {0}"), Impact.Damage));
	}
}

int32 UFightHUDWidget::GetDisplayedHealth(int32 FighterIndex) const
{
	return HealthValues.IsValidIndex(FighterIndex) ? FCString::Atoi(*HealthValues[FighterIndex]->GetText().ToString()) : 0;
}

int32 UFightHUDWidget::GetDisplayedSeconds() const
{
	return Timer ? FCString::Atoi(*Timer->GetText().ToString()) : 0;
}

FString UFightHUDWidget::GetDisplayedScore() const
{
	return Score ? Score->GetText().ToString() : FString();
}

FString UFightHUDWidget::GetDisplayedMessage() const
{
	return Message ? Message->GetText().ToString() : FString();
}

FString UFightHUDWidget::GetDisplayedCue() const
{
	return Cue ? Cue->GetText().ToString() : FString();
}

FString UFightHUDWidget::GetDisplayedMenuTitle() const
{
	return Menu && Menu->GetVisibility() == ESlateVisibility::Visible ? MenuTitle->GetText().ToString() : FString();
}

UButton* UFightHUDWidget::GetMenuActionButton() const
{
	return MenuAction;
}
