#include "FightViewportClient.h"
#include "FightGameMode.h"
#include "Engine/Console.h"
#include "InputKeyEventArgs.h"

bool UFightViewportClient::InputKey(const FInputKeyEventArgs& Event)
{
	return RouteFightGamepad(Event) || Super::InputKey(Event);
}

bool UFightViewportClient::InputAxis(const FInputKeyEventArgs& Event)
{
	return RouteFightGamepad(Event) || Super::InputAxis(Event);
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
