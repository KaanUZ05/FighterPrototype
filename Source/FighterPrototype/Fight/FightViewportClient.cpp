#include "FightViewportClient.h"
#include "FightGameMode.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Console.h"
#include "Engine/Engine.h"
#include "InputKeyEventArgs.h"

bool UFightViewportClient::InputKey(const FInputKeyEventArgs& Event)
{
	return RouteFightGamepad(Event) || Super::InputKey(Event);
}

bool UFightViewportClient::InputAxis(const FInputKeyEventArgs& Event)
{
	return RouteFightGamepad(Event) || Super::InputAxis(Event);
}

void UFightViewportClient::PostRender(UCanvas* Canvas)
{
	Super::PostRender(Canvas);
#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
	const AFightGameMode* Mode = GetWorld() ? GetWorld()->GetAuthGameMode<AFightGameMode>() : nullptr;
	if (Mode && GEngine)
	{
		float Y = 24.0f;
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
