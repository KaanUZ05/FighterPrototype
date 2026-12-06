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
	static ConstructorHelpers::FObjectFinder<UInputAction> Move(TEXT("/Game/Fight/Input/IA_FightMoveHorizontal.IA_FightMoveHorizontal"));
	static ConstructorHelpers::FObjectFinder<UInputAction> Jump(TEXT("/Game/Fight/Input/IA_FightJump.IA_FightJump"));
	static ConstructorHelpers::FObjectFinder<UInputAction> Crouch(TEXT("/Game/Fight/Input/IA_FightCrouch.IA_FightCrouch"));
	KeyboardContext = Context.Object;
	GamepadContext = Pad.Object;
	MoveAction = Move.Object;
	JumpAction = Jump.Object;
	CrouchAction = Crouch.Object;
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
	}
}

void AFightPlayerController::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = InputSubsystem.Get())
	{
		Subsystem->RemoveMappingContext(AppliedContext);
	}
	Super::EndPlay(EndPlayReason);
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
