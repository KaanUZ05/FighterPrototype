#include "FightViewportClient.h"
#include "FightGameMode.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Console.h"
#include "Engine/Engine.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"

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
			switch (Box.Type)
			{
			case EFightDebugBoxType::Attack: Color = FLinearColor(1.0f, 0.08f, 0.08f); break;
			case EFightDebugBoxType::AreaWarning: Color = FLinearColor(1.0f, 0.82f, 0.15f); break;
			case EFightDebugBoxType::AreaActive: Color = FLinearColor(1.0f, 0.35f, 0.1f); break;
			case EFightDebugBoxType::Lunge: Color = FLinearColor(0.14f, 0.86f, 1.0f); break;
			case EFightDebugBoxType::Burst: Color = FLinearColor(0.36f, 1.0f, 0.42f); break;
			case EFightDebugBoxType::Projectile: Color = FLinearColor(0.70f, 0.37f, 1.0f); break;
			default: Color = FLinearColor(0.0f, 1.0f, 1.0f); break;
			}
			const FVector2D Min = Box.Bounds.Min;
			const FVector2D Max = Box.Bounds.Max;
			Points = { Min, FVector2D(Max.X, Min.Y), Max, FVector2D(Min.X, Max.Y) };
			const FVector2D Center = Box.Bounds.GetCenter();
			const FVector2D Extent = Box.Bounds.GetExtent();
			switch (Box.Type)
			{
			case EFightDebugBoxType::Lunge:
			{
				const double Nose = Center.X + Box.Direction * Extent.X;
				const double Tail = Center.X - Box.Direction * Extent.X;
				Points = { FVector2D(Tail, Min.Y), FVector2D(Nose, Center.Y), FVector2D(Tail, Max.Y), Center };
				break;
			}
			case EFightDebugBoxType::Burst:
				Points.Reset();
				for (int32 Side = 0; Side < 8; ++Side)
				{
					const double Angle = Side * UE_DOUBLE_PI / 4.0;
					Points.Add(Center + FVector2D(Extent.X * FMath::Cos(Angle), Extent.Y * FMath::Sin(Angle)));
				}
				break;
			case EFightDebugBoxType::Projectile:
				Points = { FVector2D(Min.X, Center.Y), FVector2D(Center.X, Max.Y),
					FVector2D(Max.X, Center.Y), FVector2D(Center.X, Min.Y) };
				break;
			default: break;
			}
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
			const FVector2D Start = ScreenPoints[Index];
			const FVector2D End = ScreenPoints[(Index + 1) % ScreenPoints.Num()];
			const int32 Sections = Box.Type == EFightDebugBoxType::AreaWarning ? 3 : 1;
			for (int32 Section = 0; Section < Sections; ++Section)
			{
				const float Stroke = Sections == 1 ? 1.0f : 0.65f;
				FCanvasLineItem Line(FMath::Lerp(Start, End, static_cast<float>(Section) / Sections),
					FMath::Lerp(Start, End, (Section + Stroke) / Sections));
				Line.SetColor(Color);
				Line.LineThickness = Box.Type == EFightDebugBoxType::Push || Box.Type == EFightDebugBoxType::Hurt ||
					Box.Type == EFightDebugBoxType::Attack ? 2.0f : 3.0f;
				Canvas.DrawItem(Line);
			}
		}
	}
}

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
	const AFightGameMode* Mode = GetWorld() ? GetWorld()->GetAuthGameMode<AFightGameMode>() : nullptr;
	if (Mode)
	{
		if (const APlayerController* Player = GetWorld()->GetFirstPlayerController())
		{
			for (const FFightDebugBox& Box : Mode->GetSpecialVisualBoxes())
			{
				DrawCombatOutline(*Canvas, *Player, Box);
			}
		}
	}
#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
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
