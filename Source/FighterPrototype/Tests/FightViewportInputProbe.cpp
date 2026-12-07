#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR

#include "Fight/FightGameMode.h"
#include "Engine/GameViewportClient.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"
#include "Slate/SceneViewport.h"

namespace
{
	FAutoConsoleCommandWithWorldAndArgs RoundClockProbe(
		TEXT("Fight.TestRoundFrames"), TEXT("PIE input probe: limit the current round to <frames>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (AFightGameMode* Mode = World && World->IsPlayInEditor() ? World->GetAuthGameMode<AFightGameMode>() : nullptr)
			{
				int32 Frames;
				if (Args.Num() == 1 && LexTryParseString(Frames, *Args[0]) && Frames > 0)
				{
					Mode->LimitRoundFramesForPIE(Frames);
				}
			}
		}));

	// Send synthetic device events through the actual viewport, including its input overrides.
	FAutoConsoleCommandWithWorldAndArgs ViewportInputProbe(
		TEXT("Fight.TestViewportInput"), TEXT("PIE input probe: <key> <press|release|axis> [axis value]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (!World || !World->IsPlayInEditor() || !World->GetAuthGameMode<AFightGameMode>() || Args.Num() < 2)
			{
				return;
			}
			UGameViewportClient* Viewport = World->GetGameViewport();
			const FKey Key{FName(*Args[0])};
			if (!Viewport || !Viewport->Viewport || !Key.IsValid())
			{
				return;
			}
			const FInputDeviceId Device = FInputDeviceId::CreateFromInternalId(0);
			const uint64 Timestamp = FPlatformTime::Cycles64();
			if (Args[1] == TEXT("axis") && Args.Num() == 3)
			{
				float Value = 0.0f;
				if (LexTryParseString(Value, *Args[2]) && FMath::IsFinite(Value))
				{
					Viewport->InputAxis(FInputKeyEventArgs(Viewport->Viewport, Device, Key, Value, World->GetDeltaSeconds(), 1, Timestamp));
				}
			}
			else if (Args[1] == TEXT("press") || Args[1] == TEXT("release"))
			{
				const bool bPress = Args[1] == TEXT("press");
				Viewport->InputKey(FInputKeyEventArgs(Viewport->Viewport, Device, Key, bPress ? IE_Pressed : IE_Released, bPress ? 1.0f : 0.0f, false, Timestamp));
			}
		}));
}

#endif
