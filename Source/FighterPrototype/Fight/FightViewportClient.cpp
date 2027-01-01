#include "FightViewportClient.h"
#include "FightGameMode.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Console.h"
#include "Engine/Engine.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"

#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
namespace
{
	void DrawCombatOutline(UCanvas& Canvas, const APlayerController& Player, const FFightDebugBox& Box)
	{
		if (!Box.Bounds.bIsValid)
		{
			return;
		}
		TArray<FVector2D, TInlineAllocator<26>> Points;
		FLinearColor Color;
		if (Box.Type == EFightDebugBoxType::Push)
		{
			Color = FLinearColor::Green;
			const FVector2D Center = Box.Bounds.GetCenter();
			const FVector2D Extent = Box.Bounds.GetExtent();
			const double AxisHalf = FMath::Max(0.0, Extent.Y - Extent.X);
			for (int32 Half = 0; Half < 2; ++Half)
			{
				const double AxisZ = Half == 0 ? AxisHalf : -AxisHalf;
				for (int32 Index = 0; Index <= 12; ++Index)
				{
					const double Angle = (Half + Index / 12.0) * UE_DOUBLE_PI;
					Points.Add(Center + FVector2D(Extent.X * FMath::Cos(Angle), AxisZ + Extent.X * FMath::Sin(Angle)));
				}
			}
		}
		else
		{
			Color = Box.Type == EFightDebugBoxType::Attack ? FLinearColor(1.0f, 0.08f, 0.08f) : FLinearColor(0.0f, 1.0f, 1.0f);
			const FVector2D Min = Box.Bounds.Min;
			const FVector2D Max = Box.Bounds.Max;
			Points = { Min, FVector2D(Max.X, Min.Y), Max, FVector2D(Min.X, Max.Y) };
		}
		TArray<FVector2D, TInlineAllocator<26>> ScreenPoints;
		const float DPIScale = Canvas.GetDPIScale();
		for (FVector2D Point : Points)
		{
			FVector2D Screen;
			if (!Player.ProjectWorldLocationToScreen(FVector(Point.X, 0.0, Point.Y), Screen))
			{
				return;
			}
			ScreenPoints.Add(Screen / DPIScale);
		}
		for (int32 Index = 0; Index < ScreenPoints.Num(); ++Index)
		{
			FCanvasLineItem Line(ScreenPoints[Index], ScreenPoints[(Index + 1) % ScreenPoints.Num()]);
			Line.SetColor(Color);
			Line.LineThickness = 2.0f;
			Canvas.DrawItem(Line);
		}
	}
}
#endif

bool UFightViewportClient::InputKey(const FInputKeyEventArgs& Event)
{
	return RouteFightMenu(Event) || RouteFightGamepad(Event) || Super::InputKey(Event);
}

bool UFightViewportClient::InputAxis(const FInputKeyEventArgs& Event)
{
	return RouteFightMenu(Event) || RouteFightGamepad(Event) || Super::InputAxis(Event);
}

bool UFightViewportClient::RouteFightMenu(const FInputKeyEventArgs& Event)
{
	if (IgnoreInput() || (ViewportConsole && ViewportConsole->ConsoleActive()))
	{
		return false;
	}
	AFightGameMode* Mode = GetWorld() ? GetWorld()->GetAuthGameMode<AFightGameMode>() : nullptr;
	return Mode && Mode->RouteMatchInput(Event);
}

void UFightViewportClient::PostRender(UCanvas* Canvas)
{
	Super::PostRender(Canvas);
#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
	const AFightGameMode* Mode = GetWorld() ? GetWorld()->GetAuthGameMode<AFightGameMode>() : nullptr;
	if (Mode && Mode->IsCombatDebugEnabled() && GEngine)
	{
		if (const APlayerController* Player = GetWorld()->GetFirstPlayerController())
		{
			for (const FFightDebugBox& Box : Mode->GetCombatDebugBoxes())
			{
				DrawCombatOutline(*Canvas, *Player, Box);
			}
		}
		float Y = Mode->GetFightHUD() ? 158.0f : 24.0f;
		for (const FString& Line : Mode->GetCombatDebugLines())
		{
			FCanvasTextItem Text(FVector2D(24.0f, Y), FText::FromString(Line), GEngine->GetSmallFont(), FLinearColor::White);
			Text.EnableShadow(FLinearColor::Black);
			Canvas->DrawItem(Text);
			Y += 18.0f;
		}
	}
#endif
}

bool UFightViewportClient::RouteFightGamepad(const FInputKeyEventArgs& Event)
{
	if (!Event.Key.IsGamepadKey() || IgnoreInput() || (ViewportConsole && ViewportConsole->ConsoleActive()))
	{
		return false;
	}
	AFightGameMode* Mode = GetWorld() ? GetWorld()->GetAuthGameMode<AFightGameMode>() : nullptr;
	return Mode && Mode->RouteGamepadKey(Event);
}
