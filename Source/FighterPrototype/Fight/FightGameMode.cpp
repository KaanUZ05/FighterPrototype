#include "FightGameMode.h"
#include "FightCameraActor.h"
#include "FightHUDWidget.h"
#include "FightPlayerController.h"
#include "FightProjectile.h"
#include "FighterCharacter.h"
#include "FighterMovementComponent.h"
#include "FightSpecialMoves.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"

namespace
{
	const FName SlotA(TEXT("FighterA"));
	const FName SlotB(TEXT("FighterB"));
	const FName LeftBoundTag(TEXT("FightStageLeftBound"));
	const FName RightBoundTag(TEXT("FightStageRightBound"));

#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
	FAutoConsoleCommandWithWorldAndArgs CombatDebugCommand(
		TEXT("Fight.CombatDebug"), TEXT("Fight.CombatDebug 1 shows combat state and boxes. Use 0 to hide them."),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (AFightGameMode* Mode = World ? World->GetAuthGameMode<AFightGameMode>() : nullptr)
			{
				if (Args.IsEmpty() || (Args.Num() == 1 && Args[0] == TEXT("1")))
				{
					Mode->SetCombatDebugEnabled(true);
				}
				else if (Args.Num() == 1 && Args[0] == TEXT("0"))
				{
					Mode->SetCombatDebugEnabled(false);
				}
			}
		}));

	FAutoConsoleCommandWithWorld ResetRoundCommand(
		TEXT("Fight.ResetRound"), TEXT("Reset the completed greybox round"),
		FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
		{
			if (AFightGameMode* Mode = World ? World->GetAuthGameMode<AFightGameMode>() : nullptr)
			{
				Mode->ResetRound();
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs DummyCommand(
		TEXT("Fight.Dummy"), TEXT("Script FighterB before gamepad use: Fight.Dummy <world X -1..1> <seconds 0..5> [jump|crouch]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			AFightGameMode* Mode = World ? World->GetAuthGameMode<AFightGameMode>() : nullptr;
			float Direction = 0.0f;
			float Duration = 0.0f;
			const bool bJump = Args.Num() == 3 && Args[2] == TEXT("jump");
			const bool bCrouch = Args.Num() == 3 && Args[2] == TEXT("crouch");
			if (!Mode || Args.Num() < 2 || Args.Num() > 3 || (Args.Num() == 3 && !bJump && !bCrouch)
				|| !LexTryParseString(Direction, *Args[0]) || !LexTryParseString(Duration, *Args[1])
				|| !Mode->RunDummyCommand(Direction, Duration, bJump, bCrouch))
			{
				UE_LOG(LogTemp, Display, TEXT("Fight.Dummy rejected. Use the greybox before gamepad activity: Fight.Dummy <X> <seconds> [jump|crouch]."));
			}
		}));
#endif
}

void AFightGameMode::InitializeFighter(AFighterCharacter& Fighter, FName Slot)
{
	Fighter.AssignSlot(Slot, (Slot == SlotA ? FighterASpecials : FighterBSpecials).LoadSynchronous());
	TOptional<double> LeftFace;
	TOptional<double> RightFace;
	for (TActorIterator<AActor> Actor(GetWorld()); Actor; ++Actor)
	{
		const bool bLeft = Actor->ActorHasTag(LeftBoundTag);
		if (bLeft || Actor->ActorHasTag(RightBoundTag))
		{
			FVector Center;
			FVector Extent;
			Actor->GetActorBounds(true, Center, Extent);
			if (bLeft)
			{
				LeftFace = Center.X + Extent.X;
			}
			else
			{
				RightFace = Center.X - Extent.X;
			}
		}
	}
	if (LeftFace.IsSet() && RightFace.IsSet() && *LeftFace < *RightFace)
	{
		CastChecked<UFighterMovementComponent>(Fighter.GetCharacterMovement())->SetStageFaces(*LeftFace, *RightFace);
	}
}

AFightGameMode::AFightGameMode()
{
	DefaultPawnClass = AFighterCharacter::StaticClass();
	PlayerControllerClass = AFightPlayerController::StaticClass();
	FighterASpecials = TSoftObjectPtr<UFightSpecialMoves>(FSoftObjectPath(TEXT("/Game/Fight/Characters/A/DA_FighterASpecials.DA_FighterASpecials")));
	FighterBSpecials = TSoftObjectPtr<UFightSpecialMoves>(FSoftObjectPath(TEXT("/Game/Fight/Characters/B/DA_FighterBSpecials.DA_FighterBSpecials")));
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	PrimaryActorTick.bTickEvenWhenPaused = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
}

APlayerStart* AFightGameMode::FindSlotStart(FName Slot) const
{
	for (TActorIterator<APlayerStart> Start(GetWorld()); Start; ++Start)
	{
		if (Start->PlayerStartTag == Slot)
		{
			return *Start;
		}
	}
	return nullptr;
}

void AFightGameMode::RestartPlayer(AController* NewPlayer)
{
	APlayerStart* StartA = FindSlotStart(SlotA);
	APlayerStart* StartB = FindSlotStart(SlotB);
	if (!StartA || !StartB)
	{
		Super::RestartPlayer(NewPlayer);
		return;
	}

	APlayerController* Controller = Cast<APlayerController>(NewPlayer);
	const int32 Index = Controller ? GetGameInstance()->GetLocalPlayers().IndexOfByKey(Controller->GetLocalPlayer()) : INDEX_NONE;
	if (Index != 0 && Index != 1)
	{
		return;
	}

	TObjectPtr<AFighterCharacter>& Fighter = Index == 0 ? FighterA : FighterB;
	if (IsValid(Fighter))
	{
		if (Controller->GetPawn() != Fighter)
		{
			Controller->Possess(Fighter);
		}
		SetSharedView(*Controller);
		return;
	}

	RestartPlayerAtPlayerStart(Controller, Index == 0 ? StartA : StartB);
	Fighter = Cast<AFighterCharacter>(Controller->GetPawn());
	if (Fighter)
	{
		InitializeFighter(*Fighter, Index == 0 ? SlotA : SlotB);
		SetSharedView(*Controller);
	}
}

void AFightGameMode::StartPlay()
{
	Super::StartPlay();

	APlayerStart* StartA = FindSlotStart(SlotA);
	APlayerStart* StartB = FindSlotStart(SlotB);
	if (!StartA || !StartB || GetNetMode() != NM_Standalone)
	{
		return;
	}

	UGameInstance* Instance = GetGameInstance();
	if (UGameViewportClient* Viewport = GetWorld()->GetGameViewport())
	{
		bPreviousSplitScreenOverride = Viewport->IsSplitscreenForceDisabled();
		Viewport->SetForceDisableSplitscreen(true);
		bChangedSplitScreenOverride = true;
		if (Instance->GetNumLocalPlayers() == 1)
		{
			FString Error;
			CreatedSecondPlayer = Instance->CreateLocalPlayer(INDEX_NONE, Error, true);
			if (!CreatedSecondPlayer.IsValid())
			{
				UE_LOG(LogTemp, Warning, TEXT("Could not create the second fighter's local player: %s"), *Error);
			}
		}
	}

	if (!FighterB)
	{
		FActorSpawnParameters Spawn;
		Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::DontSpawnIfColliding;
		FighterB = GetWorld()->SpawnActor<AFighterCharacter>(DefaultPawnClass, StartB->GetActorTransform(), Spawn);
		if (FighterB)
		{
			InitializeFighter(*FighterB, SlotB);
		}
	}

	if (FighterA && FighterB)
	{
		FighterA->FinishRound();
		FighterB->FinishRound();
		UpdateMovementFreeze();
		FightCamera = GetWorld()->SpawnActor<AFightCameraActor>();
		UpdateFightView();
		SetActorTickEnabled(true);
		for (FConstPlayerControllerIterator Controller = GetWorld()->GetPlayerControllerIterator(); Controller; ++Controller)
		{
			if (APlayerController* Player = Controller->Get())
			{
				SetSharedView(*Player);
			}
		}
		if (APlayerController* FirstPlayer = UGameplayStatics::GetPlayerController(this, 0);
			FirstPlayer && FirstPlayer->IsLocalController())
		{
			FightHUD = CreateWidget<UFightHUDWidget>(FirstPlayer, UFightHUDWidget::StaticClass());
			if (FightHUD)
			{
				FightHUD->AddToViewport();
			}
		}
		OnMatchStateChanged.Broadcast();
	}
}

void AFightGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const bool bPaused = IsMatchPaused();
	SynchronizePause(bPaused);
	if (!bPaused)
	{
		UpdateFightView();
	}
	const FFightClockTick ClockTick = CombatClock.Advance(DeltaSeconds, bPaused, [this](int64 Frame)
	{
		if (IsValid(FighterA) && IsValid(FighterB))
		{
			StepMatch(Frame);
		}
	});
	if (ClockTick.DroppedFrames > 0.0)
	{
		UE_LOG(LogTemp, Display, TEXT("Fight combat clock discarded %.0f overdue steps after its %d-step budget"),
			ClockTick.DroppedFrames, FFightCombatClock::MaxStepsPerTick);
	}
	UpdateMovementFreeze();
	if (bPaused || Match.GetPhase() != EFightMatchPhase::Fighting)
	{
		return;
	}
#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
	if (DummyEndsAt > 0.0)
	{
		if (!IsValid(FighterB) || GetWorld()->GetTimeSeconds() >= DummyEndsAt)
		{
			StopDummyCommand();
		}
		else
		{
			FighterB->MoveHorizontal(DummyDirection);
		}
	}
#endif
}

void AFightGameMode::UpdateMovementFreeze()
{
	const bool bShouldFreeze = Match.GetPhase() != EFightMatchPhase::Fighting || GetHitstopRemaining() > 0;
	if (bShouldFreeze != bCombatMovementFrozen && IsValid(FighterA) && IsValid(FighterB))
	{
		bCombatMovementFrozen = bShouldFreeze;
		FighterA->SetCombatMovementFrozen(bShouldFreeze);
		FighterB->SetCombatMovementFrozen(bShouldFreeze);
	}
}

void AFightGameMode::StepMatch(int64 Frame)
{
	const EFightMatchPhase Phase = Match.GetPhase();
	if (Phase == EFightMatchPhase::Countdown)
	{
		if (Match.StepCountdown())
		{
			FighterA->OpenRoundInput();
			FighterB->OpenRoundInput();
		}
		if (Match.GetCountdownFrames() % FFightCombatClock::FramesPerSecond == 0)
		{
			OnMatchStateChanged.Broadcast();
		}
		return;
	}
	if (Phase == EFightMatchPhase::RoundOver && Match.StepResult())
	{
		ResetRound();
		return;
	}
	if (Phase != EFightMatchPhase::Fighting)
	{
		return;
	}
	FighterA->SampleCombatInput(Frame);
	FighterB->SampleCombatInput(Frame);
	FighterA->StepCombat(Frame);
	FighterB->StepCombat(Frame);
	FighterA->StepSpecialMotion();
	FighterB->StepSpecialMotion();
	LaunchProjectile(*FighterA, Frame);
	LaunchProjectile(*FighterB, Frame);
	ResolveContacts(Frame);
	const bool bTimedOut = Match.StepRoundClock();
	if (FighterA->GetHealth() == 0 || FighterB->GetHealth() == 0)
	{
		FinishRound(EFightRoundEnd::KO, Frame);
	}
	else if (bTimedOut)
	{
		FinishRound(EFightRoundEnd::Timeout, Frame);
	}
	else if (Match.GetRoundFrames() % FFightCombatClock::FramesPerSecond == 0)
	{
		OnMatchStateChanged.Broadcast();
	}
}

FName AFightGameMode::GetRoundWinner() const
{
	return Match.GetRoundWinner() == 0 ? SlotA : (Match.GetRoundWinner() == 1 ? SlotB : NAME_None);
}

int32 AFightGameMode::GetFighterHealth(int32 Slot) const
{
	const AFighterCharacter* Fighter = Slot == 0 ? FighterA.Get() : (Slot == 1 ? FighterB.Get() : nullptr);
	return IsValid(Fighter) ? Fighter->GetHealth() : 0;
}

int32 AFightGameMode::GetFighterSpecialCooldown(int32 FighterIndex, int32 SpecialIndex) const
{
	const AFighterCharacter* Fighter = FighterIndex == 0 ? FighterA.Get() : FighterB.Get();
	return IsValid(Fighter) ? Fighter->GetSpecialCooldownFrames(SpecialIndex, GetCombatFrame()) : 0;
}

int32 AFightGameMode::GetFighterMaxHealth(int32 Slot) const
{
	const AFighterCharacter* Fighter = Slot == 0 ? FighterA.Get() : (Slot == 1 ? FighterB.Get() : nullptr);
	return IsValid(Fighter) ? Fighter->GetMaxHealth() : 0;
}

void AFightGameMode::FinishRound(EFightRoundEnd Reason, int64 Frame)
{
	ClearProjectiles();
	if (!Match.FinishRound(Reason, FighterA->GetHealth(), FighterB->GetHealth()))
	{
		return;
	}
	FighterA->FinishRound();
	FighterB->FinishRound();
#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
	StopDummyCommand();
#endif
	if (Reason == EFightRoundEnd::KO)
	{
		++RoundKOCount;
		OnRoundKO.Broadcast(GetRoundWinner(), Frame);
	}
	if (Match.GetPhase() == EFightMatchPhase::MatchOver)
	{
		UpdateMenuInputMode();
	}
	OnMatchStateChanged.Broadcast();
}

bool AFightGameMode::ResetRound()
{
	if (Match.GetPhase() != EFightMatchPhase::RoundOver || !IsValid(FighterA) || !IsValid(FighterB))
	{
		return false;
	}
	const APlayerStart* StartA = FindSlotStart(SlotA);
	const APlayerStart* StartB = FindSlotStart(SlotB);
	if (!StartA || !StartB || !Match.BeginNextRound())
	{
		return false;
	}
	PrepareRound(StartA->GetActorTransform(), StartB->GetActorTransform());
	return true;
}

void AFightGameMode::PrepareRound(const FTransform& StartA, const FTransform& StartB)
{
	ClearProjectiles();
	CombatClock.ClearHitstop();
	FighterA->ResetForRound(StartA);
	FighterB->ResetForRound(StartB);
	UpdateMovementFreeze();
	UpdateFightView();
	UpdateMenuInputMode();
	OnMatchStateChanged.Broadcast();
}

bool AFightGameMode::Rematch()
{
	if (Match.GetPhase() != EFightMatchPhase::MatchOver || !IsValid(FighterA) || !IsValid(FighterB))
	{
		return false;
	}
	const APlayerStart* StartA = FindSlotStart(SlotA);
	const APlayerStart* StartB = FindSlotStart(SlotB);
	if (!StartA || !StartB)
	{
		return false;
	}
	Match = FFightMatch();
	RoundKOCount = 0;
	PrepareRound(StartA->GetActorTransform(), StartB->GetActorTransform());
	return true;
}

bool AFightGameMode::IsMatchPaused() const
{
	return UGameplayStatics::IsGamePaused(this);
}

bool AFightGameMode::ToggleMatchPause()
{
	const bool bPause = !IsMatchPaused();
	if (!FightHUD || (bPause && Match.GetPhase() == EFightMatchPhase::MatchOver)
		|| !UGameplayStatics::SetGamePaused(this, bPause))
	{
		return false;
	}
	SynchronizePause(bPause);
	return true;
}

bool AFightGameMode::ActivateMatchMenu()
{
	return IsMatchPaused() ? ToggleMatchPause() : Rematch();
}

void AFightGameMode::SynchronizePause(bool bPaused)
{
	if (bCombatPaused == bPaused)
	{
		return;
	}
	bCombatPaused = bPaused;
	if (IsValid(FighterA) && IsValid(FighterB))
	{
		FighterA->SuppressBufferedInput();
		FighterB->SuppressBufferedInput();
	}
	UE_LOG(LogTemp, Display, TEXT("Fight combat clock %s at frame %lld"), bPaused ? TEXT("paused") : TEXT("resumed"), GetCombatFrame());
	UpdateMenuInputMode();
	OnMatchStateChanged.Broadcast();
}

void AFightGameMode::UpdateMenuInputMode()
{
	if (APlayerController* Player = UGameplayStatics::GetPlayerController(this, 0); FightHUD && Player)
	{
		const bool bMenu = bCombatPaused || Match.GetPhase() == EFightMatchPhase::MatchOver;
		Player->SetShowMouseCursor(bMenu);
		if (bMenu)
		{
			FInputModeGameAndUI MenuInput;
			MenuInput.SetHideCursorDuringCapture(false);
			MenuInput.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
			Player->SetInputMode(MenuInput);
		}
		else
		{
			Player->SetInputMode(FInputModeGameOnly());
		}
	}
}

bool AFightGameMode::RouteMatchInput(const FInputKeyEventArgs& Event)
{
	if (!FightHUD || Event.Key.IsMouseButton())
	{
		return false;
	}
	const bool bPaused = IsMatchPaused();
	if (Event.Key == EKeys::Escape)
	{
		if (Event.Event == IE_Pressed)
		{
			ToggleMatchPause();
		}
		return true;
	}
	if (Event.Key == EKeys::Enter && (bPaused || Match.GetPhase() == EFightMatchPhase::MatchOver))
	{
		if (Event.Event == IE_Pressed)
		{
			ActivateMatchMenu();
		}
		return true;
	}
	if (Event.Event == IE_Axis && Event.Key.IsGamepadKey())
	{
		if (FMath::Abs(Event.AmountDepressed) <= 0.15)
		{
			PausedAxes.Remove(Event.Key);
			return false;
		}
		if (bPaused)
		{
			PausedAxes.Add(Event.Key);
		}
		return PausedAxes.Contains(Event.Key);
	}
	if (Event.Event == IE_Released)
	{
		PausedButtons.Remove(Event.Key);
		return false;
	}
	if (bPaused && (Event.Event == IE_Pressed || Event.Event == IE_Repeat))
	{
		PausedButtons.Add(Event.Key);
	}
	return PausedButtons.Contains(Event.Key);
}

void AFightGameMode::LaunchProjectile(AFighterCharacter& Fighter, int64 Frame)
{
	const FFightSpecialMove* Move = Fighter.GetActiveSpecial();
	if (!Move || Move->Behavior != EFightSpecialBehavior::Projectile ||
		Frame != Fighter.GetLastSpecialStartFrame() + Move->StartupFrames)
	{
		return;
	}
	const int32 Direction = Fighter.GetSpecialDirection();
	FVector Center = Fighter.GetActorLocation();
	Center.X += Direction * Move->OffsetXCm;
	Center.Y = 0.0;
	Center.Z += Move->OffsetZCm;
	FActorSpawnParameters Spawn;
	Spawn.Owner = &Fighter;
	Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	if (AFightProjectile* Projectile = GetWorld()->SpawnActor<AFightProjectile>(Center, FRotator::ZeroRotator, Spawn))
	{
		Projectile->Launch(*Move, Direction, Fighter.GetLastSpecialInstanceId(), Frame);
		Projectiles.Add(Projectile);
	}
}

void AFightGameMode::ClearProjectiles()
{
	for (AFightProjectile* Projectile : Projectiles)
	{
		if (IsValid(Projectile))
		{
			Projectile->Destroy();
		}
	}
	Projectiles.Reset();
}

void AFightGameMode::ResolveContacts(int64 Frame)
{
	struct FSpecialContact
	{
		AFighterCharacter* Attacker;
		AFighterCharacter* Defender;
		FFightContact Contact;
		FFightSpecialMove Move;
	};
	TArray<FSpecialContact, TInlineAllocator<4>> SpecialContacts;
	const TOptional<FFightContact> FromA = FighterA->TryContact(*FighterB, Frame);
	const TOptional<FFightContact> FromB = FighterB->TryContact(*FighterA, Frame);
	if (const auto Contact = FighterA->TryLocalSpecialContact(*FighterB, Frame))
	{
		SpecialContacts.Add({ FighterA.Get(), FighterB.Get(), *Contact, *FighterA->GetActiveSpecial() });
	}
	if (const auto Contact = FighterB->TryLocalSpecialContact(*FighterA, Frame))
	{
		SpecialContacts.Add({ FighterB.Get(), FighterA.Get(), *Contact, *FighterB->GetActiveSpecial() });
	}
	Projectiles.RemoveAll([&](AFightProjectile* Projectile)
	{
		if (!IsValid(Projectile))
		{
			return true;
		}
		auto* Attacker = Cast<AFighterCharacter>(Projectile->GetOwner());
		if (!IsValid(Attacker))
		{
			Projectile->Destroy();
			return true;
		}
		AFighterCharacter* Defender = Attacker == FighterA ? FighterB.Get() : FighterA.Get();
		const auto& Faces = CastChecked<UFighterMovementComponent>(Attacker->GetCharacterMovement())->GetStageFaces();
		const FBox2D Box = Projectile->Advance(Frame, Faces);
		const auto Contact = Attacker->TrySpecialContact(*Defender, Projectile->GetMove(),
			Box, Projectile->GetDirection(), Projectile->GetInstanceId(), Frame);
		if (Contact)
		{
			SpecialContacts.Add({ Attacker, Defender, *Contact, Projectile->GetMove() });
		}
		if (Contact || Projectile->IsExpired())
		{
			Projectile->Destroy();
			return true;
		}
		return false;
	});

	// Resolve both contacts from the same state and geometry before publishing either result.
	const TOptional<FFightImpact> ToB = FromA ? FighterB->ReceiveContact(*FighterA, *FromA) : TOptional<FFightImpact>();
	const TOptional<FFightImpact> ToA = FromB ? FighterA->ReceiveContact(*FighterB, *FromB) : TOptional<FFightImpact>();
	TArray<FFightImpact, TInlineAllocator<4>> SpecialImpacts;
	for (const FSpecialContact& Hit : SpecialContacts)
	{
		if (const auto Impact = Hit.Defender->ReceiveSpecialContact(*Hit.Attacker, Hit.Contact, Hit.Move))
		{
			CombatClock.RequestHitstop(Impact->HitstopFrames);
			SpecialImpacts.Add(*Impact);
		}
	}
	for (const TOptional<FFightImpact>* Impact : { &ToA, &ToB })
	{
		if (Impact->IsSet())
		{
			CombatClock.RequestHitstop((*Impact)->HitstopFrames);
		}
	}
	for (const FFightImpact& Impact : SpecialImpacts)
	{
		OnSpecialImpact.Broadcast(Impact);
	}
	for (const TOptional<FFightImpact>* Impact : { &ToA, &ToB })
	{
		if (Impact->IsSet())
		{
			OnNormalImpact.Broadcast(Impact->GetValue());
			if ((*Impact)->Contact.bBlocked)
			{
				OnNormalBlocked.Broadcast(Impact->GetValue());
			}
		}
	}
}

void AFightGameMode::SetCombatDebugEnabled(bool bEnabled)
{
#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
	bCombatDebug = bEnabled;
#endif
}

TArray<FFightDebugBox> AFightGameMode::GetSpecialVisualBoxes() const
{
	TArray<FFightDebugBox> Boxes;
	if (Match.GetPhase() == EFightMatchPhase::Fighting)
	{
		for (const AFighterCharacter* Fighter : { FighterA.Get(), FighterB.Get() })
		{
			if (!IsValid(Fighter))
			{
				continue;
			}
			const FFightSpecialMove* Move = Fighter->GetActiveSpecial();
			if (Fighter->IsSpecialWarningActive())
			{
				Boxes.Add({ Fighter->GetLocalSpecialBox(), EFightDebugBoxType::AreaWarning });
			}
			else if (Move)
			{
				switch (Move->Behavior)
				{
				case EFightSpecialBehavior::Area:
					Boxes.Add({ Fighter->GetLocalSpecialBox(), EFightDebugBoxType::AreaActive });
					break;
				case EFightSpecialBehavior::Lunge:
					Boxes.Add({ Fighter->GetLocalSpecialBox(), EFightDebugBoxType::Lunge, Fighter->GetSpecialDirection() });
					break;
				case EFightSpecialBehavior::Burst:
					Boxes.Add({ Fighter->GetLocalSpecialBox(), EFightDebugBoxType::Burst });
					break;
				case EFightSpecialBehavior::Projectile: break;
				}
			}
		}
		for (const AFightProjectile* Projectile : Projectiles)
		{
			if (IsValid(Projectile))
			{
				Boxes.Add({ Projectile->GetMove().MakeHitbox(Projectile->GetActorLocation()), EFightDebugBoxType::Projectile });
			}
		}
	}
	return Boxes;
}

TArray<FFightDebugBox> AFightGameMode::GetCombatDebugBoxes() const
{
	TArray<FFightDebugBox> Boxes;
#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
	if (bCombatDebug && IsValid(FighterA) && IsValid(FighterB))
	{
		Boxes.Reserve(6);
		for (const AFighterCharacter* Fighter : { FighterA.Get(), FighterB.Get() })
		{
			Boxes.Add({ Fighter->GetPushBox(), EFightDebugBoxType::Push });
			Boxes.Add({ Fighter->GetHurtBox(), EFightDebugBoxType::Hurt });
			const FBox2D Attack = Fighter->GetAttackBox();
			if (Attack.bIsValid)
			{
				Boxes.Add({ Attack, EFightDebugBoxType::Attack });
			}
		}
	}
#endif
	return Boxes;
}

TArray<FString> AFightGameMode::GetCombatDebugLines() const
{
#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
	if (bCombatDebug)
	{
		TArray<FString> Lines{ FString::Printf(TEXT("Combat frame %lld%s"), GetCombatFrame(), bCombatPaused ? TEXT(" (paused)") : TEXT("")) };
		if (GetHitstopRemaining() > 0)
		{
			Lines[0] += FString::Printf(TEXT("   Hitstop %d"), GetHitstopRemaining());
		}
		Lines.Add(TEXT("Red attack   Cyan hurt   Green push"));
		Lines.Add(FString::Printf(TEXT("Round %d  %d-%d  Time %.1f  %s"), GetRoundNumber(), GetRoundWins(0), GetRoundWins(1),
			static_cast<double>(GetRoundFramesRemaining()) / FFightCombatClock::FramesPerSecond,
			*StaticEnum<EFightMatchPhase>()->GetNameStringByValue(static_cast<int64>(GetMatchPhase()))));
		if (IsRoundEnded())
		{
			const FName Winner = GetRoundWinner();
			Lines.Add(Winner.IsNone() ? FString(TEXT("Draw")) : FString::Printf(TEXT("Round winner %s"), *Winner.ToString()));
		}
		if (IsValid(FighterA) && IsValid(FighterB))
		{
			for (const AFighterCharacter* Fighter : { FighterA.Get(), FighterB.Get() })
			{
				const FString Guard = StaticEnum<EFightGuard>()->GetNameStringByValue(static_cast<int64>(Fighter->GetGuard()));
				Lines.Add(FString::Printf(TEXT("%s   %s  HP %d  Guard %s"), *Fighter->GetCombatInputDebug(),
					*Fighter->GetCombatStateDebug(), Fighter->GetHealth(), *Guard));
			}
			for (const AFighterCharacter* Fighter : { FighterA.Get(), FighterB.Get() })
			{
				const FFightImpact Impact = Fighter->GetLastReceivedImpact();
				if (Impact.Contact.InstanceId > 0)
				{
				const FString Move = Impact.Contact.SpecialMove.IsNone()
					? StaticEnum<EFightNormal>()->GetNameStringByValue(static_cast<int64>(Impact.Contact.Move))
					: Impact.Contact.SpecialMove.ToString();
					Lines.Add(FString::Printf(TEXT("Frame %lld   %s -> %s   %s #%lld   %s   Damage %d   Stun %d"),
						Impact.Contact.Frame, *Impact.Attacker.ToString(), *Impact.Defender.ToString(), *Move,
						Impact.Contact.InstanceId, Impact.Contact.bBlocked ? TEXT("Block") : TEXT("Hit"),
						Impact.Damage, Impact.HitstunFrames + Impact.BlockstunFrames));
					if (Impact.Contact.ComboHits > 1)
					{
						Lines.Last() += FString::Printf(TEXT("   Combo %d"), Impact.Contact.ComboHits);
					}
				}
			}
		}
		return Lines;
	}
#endif
	return {};
}

bool AFightGameMode::RouteGamepadKey(const FInputKeyEventArgs& Event)
{
	if (!FighterB)
	{
		return false;
	}
	const TArray<ULocalPlayer*>& Players = GetGameInstance()->GetLocalPlayers();
	if (Players.IsValidIndex(1) && Players[1]->PlayerController)
	{
#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
		if (Event.Event == IE_Pressed || (Event.Event == IE_Axis && FMath::Abs(Event.AmountDepressed) > 0.2f))
		{
			bGamepadUsed = true;
			StopDummyCommand();
		}
#endif
		Players[1]->PlayerController->InputKey(Event);
	}
	return true;
}

#if !(UE_BUILD_SHIPPING || UE_BUILD_TEST)
bool AFightGameMode::RunDummyCommand(float Direction, float Duration, bool bJump, bool bCrouch)
{
	if (Match.GetPhase() != EFightMatchPhase::Fighting || bGamepadUsed || !IsValid(FighterB) || !FMath::IsFinite(Direction) || FMath::Abs(Direction) > 1.0f
		|| !FMath::IsFinite(Duration) || Duration < 0.0f || Duration > 5.0f)
	{
		return false;
	}
	StopDummyCommand();
	if (Duration > 0.0f)
	{
		DummyDirection = Direction;
		DummyEndsAt = GetWorld()->GetTimeSeconds() + Duration;
		if (bJump)
		{
			FighterB->Jump();
		}
		if (bCrouch)
		{
			FighterB->Crouch();
		}
	}
	return true;
}

void AFightGameMode::StopDummyCommand()
{
	if (DummyEndsAt > 0.0 && IsValid(FighterB))
	{
		FighterB->ConsumeMovementInputVector();
		FighterB->StopJumping();
		FighterB->UnCrouch();
	}
	DummyEndsAt = 0.0;
}
#endif

void AFightGameMode::UpdateFightView()
{
	if (IsValid(FighterA) && IsValid(FighterB))
	{
		FighterA->FaceOpponent(*FighterB);
		FighterB->FaceOpponent(*FighterA);
		if (FightCamera)
		{
			FightCamera->FrameFighters(FighterA->GetActorLocation(), FighterB->GetActorLocation());
		}
	}
}

void AFightGameMode::SetSharedView(APlayerController& Controller) const
{
	if (FightCamera && Controller.IsLocalController())
	{
		Controller.bAutoManageActiveCameraTarget = false;
		Controller.SetViewTarget(FightCamera);
	}
}

void AFightGameMode::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	ClearProjectiles();
	if (IsValid(FightHUD))
	{
		FightHUD->RemoveFromParent();
	}
	if (UGameViewportClient* Viewport = GetWorld()->GetGameViewport())
	{
		if (bChangedSplitScreenOverride)
		{
			Viewport->SetForceDisableSplitscreen(bPreviousSplitScreenOverride);
		}
	}
	if (EndPlayReason == EEndPlayReason::LevelTransition && CreatedSecondPlayer.IsValid())
	{
		GetGameInstance()->RemoveLocalPlayer(CreatedSecondPlayer.Get());
	}
	Super::EndPlay(EndPlayReason);
}
