#include "FightPlayerController.h"
#include "FighterCharacter.h"
#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "UObject/ConstructorHelpers.h"

AFightPlayerController::AFightPlayerController()
{
	static ConstructorHelpers::FObjectFinder<UInputMappingContext> Context(TEXT("/Game/Fight/Input/IMC_FightKeyboard.IMC_FightKeyboard"));
	static ConstructorHelpers::FObjectFinder<UInputMappingContext> Pad(TEXT("/Game/Fight/Input/IMC_FightGamepad.IMC_FightGamepad"));
	static ConstructorHelpers::FObjectFinder<UInputMappingContext> KeyboardNormals(TEXT("/Game/Fight/Input/IMC_FightNormalsKeyboard.IMC_FightNormalsKeyboard"));
	static ConstructorHelpers::FObjectFinder<UInputMappingContext> GamepadNormals(TEXT("/Game/Fight/Input/IMC_FightNormalsGamepad.IMC_FightNormalsGamepad"));
	static ConstructorHelpers::FObjectFinder<UInputAction> Move(TEXT("/Game/Fight/Input/IA_FightMoveHorizontal.IA_FightMoveHorizontal"));
	static ConstructorHelpers::FObjectFinder<UInputAction> Jump(TEXT("/Game/Fight/Input/IA_FightJump.IA_FightJump"));
	static ConstructorHelpers::FObjectFinder<UInputAction> Crouch(TEXT("/Game/Fight/Input/IA_FightCrouch.IA_FightCrouch"));
	static ConstructorHelpers::FObjectFinder<UInputAction> LightPunch(TEXT("/Game/Fight/Input/IA_FightLightPunch.IA_FightLightPunch"));
	static ConstructorHelpers::FObjectFinder<UInputAction> HeavyPunch(TEXT("/Game/Fight/Input/IA_FightHeavyPunch.IA_FightHeavyPunch"));
	static ConstructorHelpers::FObjectFinder<UInputAction> LightKick(TEXT("/Game/Fight/Input/IA_FightLightKick.IA_FightLightKick"));
	static ConstructorHelpers::FObjectFinder<UInputAction> HeavyKick(TEXT("/Game/Fight/Input/IA_FightHeavyKick.IA_FightHeavyKick"));
	KeyboardContext = Context.Object;
	GamepadContext = Pad.Object;
	KeyboardNormalsContext = KeyboardNormals.Object;
	GamepadNormalsContext = GamepadNormals.Object;
	MoveAction = Move.Object;
	JumpAction = Jump.Object;
	CrouchAction = Crouch.Object;
	NormalActions = { LightPunch.Object, HeavyPunch.Object, LightKick.Object, HeavyKick.Object };
}

UInputMappingContext* AFightPlayerController::GetLocalMappingContext() const
{
	const ULocalPlayer* LocalPlayer = GetLocalPlayer();
	const UGameInstance* Instance = GetGameInstance();
	if (!LocalPlayer || !Instance)
	{
		return nullptr;
	}
	const int32 Slot = Instance->GetLocalPlayers().IndexOfByKey(LocalPlayer);
	return Slot == 0 ? KeyboardContext.Get() : Slot == 1 ? GamepadContext.Get() : nullptr;
}

void AFightPlayerController::ReceivedPlayer()
{
	Super::ReceivedPlayer();
	AppliedContext = GetLocalMappingContext();
	if (AppliedContext)
	{
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
		{
			Subsystem->AddMappingContext(AppliedContext, 0);
			AppliedNormalsContext = AppliedContext == KeyboardContext ? KeyboardNormalsContext : GamepadNormalsContext;
			if (AppliedNormalsContext)
			{
				Subsystem->AddMappingContext(AppliedNormalsContext, 0);
			}
			InputSubsystem = Subsystem;
		}
	}
}

void AFightPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();
	if (UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(InputComponent);
		Input && GetLocalMappingContext() && MoveAction && JumpAction && CrouchAction)
	{
		Input->BindAction(MoveAction, ETriggerEvent::Triggered, this, &AFightPlayerController::HandleMove);
		Input->BindAction(MoveAction, ETriggerEvent::Completed, this, &AFightPlayerController::HandleMove);
		Input->BindAction(MoveAction, ETriggerEvent::Canceled, this, &AFightPlayerController::HandleMove);
		Input->BindAction(JumpAction, ETriggerEvent::Started, this, &AFightPlayerController::HandleJump);
		Input->BindAction(JumpAction, ETriggerEvent::Completed, this, &AFightPlayerController::HandleJump);
		Input->BindAction(JumpAction, ETriggerEvent::Canceled, this, &AFightPlayerController::HandleJump);
		Input->BindAction(CrouchAction, ETriggerEvent::Started, this, &AFightPlayerController::HandleCrouch);
		Input->BindAction(CrouchAction, ETriggerEvent::Completed, this, &AFightPlayerController::HandleCrouch);
		Input->BindAction(CrouchAction, ETriggerEvent::Canceled, this, &AFightPlayerController::HandleCrouch);
		static constexpr EFightButton Buttons[] = {
			EFightButton::LightPunch, EFightButton::HeavyPunch, EFightButton::LightKick, EFightButton::HeavyKick
		};
		check(NormalActions.Num() == UE_ARRAY_COUNT(Buttons));
		for (int32 Index = 0; Index < NormalActions.Num(); ++Index)
		{
			if (UInputAction* Action = NormalActions[Index])
			{
				Input->BindAction(Action, ETriggerEvent::Started, this, &AFightPlayerController::HandleNormal, Buttons[Index]);
				Input->BindAction(Action, ETriggerEvent::Completed, this, &AFightPlayerController::HandleNormal, Buttons[Index]);
				Input->BindAction(Action, ETriggerEvent::Canceled, this, &AFightPlayerController::HandleNormal, Buttons[Index]);
			}
		}
	}
}

void AFightPlayerController::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = InputSubsystem.Get())
	{
		Subsystem->RemoveMappingContext(AppliedContext);
		if (AppliedNormalsContext)
		{
			Subsystem->RemoveMappingContext(AppliedNormalsContext);
		}
	}
	Super::EndPlay(EndPlayReason);
}

void AFightPlayerController::HandleNormal(const FInputActionValue& Value, EFightButton Button)
{
	if (AFighterCharacter* Fighter = GetPawn<AFighterCharacter>())
	{
		Fighter->RecordCombatButton(Button, Value.Get<bool>());
	}
}

void AFightPlayerController::HandleMove(const FInputActionValue& Value)
{
	if (AFighterCharacter* Fighter = GetPawn<AFighterCharacter>())
	{
		const float WorldX = Value.Get<float>();
		Fighter->SetCombatHorizontal(WorldX);
		if (WorldX != 0.0f)
		{
			Fighter->MoveHorizontal(WorldX);
		}
	}
}

void AFightPlayerController::HandleJump(const FInputActionValue& Value)
{
	if (AFighterCharacter* Fighter = GetPawn<AFighterCharacter>())
	{
		const bool bPressed = Value.Get<bool>();
		Fighter->RecordCombatButton(EFightButton::Jump, bPressed);
		if (bPressed)
		{
			Fighter->Jump();
		}
		else
		{
			Fighter->StopJumping();
		}
	}
}

void AFightPlayerController::HandleCrouch(const FInputActionValue& Value)
{
	if (AFighterCharacter* Fighter = GetPawn<AFighterCharacter>())
	{
		const bool bPressed = Value.Get<bool>();
		Fighter->RecordCombatButton(EFightButton::Crouch, bPressed);
		if (bPressed)
		{
			Fighter->Crouch();
		}
		else
		{
			Fighter->UnCrouch();
		}
	}
}
