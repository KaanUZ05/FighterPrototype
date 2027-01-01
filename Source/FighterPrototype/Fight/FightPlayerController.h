#pragma once

#include "GameFramework/PlayerController.h"
#include "FightPlayerController.generated.h"

class UEnhancedInputLocalPlayerSubsystem;
class UInputAction;
class UInputMappingContext;
struct FInputActionValue;
enum class EFightButton : uint8;

UCLASS()
class FIGHTERPROTOTYPE_API AFightPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	AFightPlayerController();

protected:
	void SetupInputComponent() override;
	void ReceivedPlayer() override;
	void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void HandleMove(const FInputActionValue& Value);
	void HandleJump(const FInputActionValue& Value);
	void HandleCrouch(const FInputActionValue& Value);
	void HandleAttack(const FInputActionValue& Value, EFightButton Button);
	UInputMappingContext* GetLocalMappingContext() const;

	UPROPERTY()
	TObjectPtr<UInputMappingContext> KeyboardContext;

	UPROPERTY()
	TObjectPtr<UInputMappingContext> GamepadContext;

	UPROPERTY()
	TObjectPtr<UInputMappingContext> KeyboardNormalsContext;

	UPROPERTY()
	TObjectPtr<UInputMappingContext> GamepadNormalsContext;

	UPROPERTY()
	TSoftObjectPtr<UInputMappingContext> KeyboardSpecialsContext;

	UPROPERTY()
	TSoftObjectPtr<UInputMappingContext> GamepadSpecialsContext;

	UPROPERTY()
	TObjectPtr<UInputAction> MoveAction;

	UPROPERTY()
	TObjectPtr<UInputAction> JumpAction;

	UPROPERTY()
	TObjectPtr<UInputAction> CrouchAction;

	UPROPERTY()
	TArray<TObjectPtr<UInputAction>> AttackActions;

	TWeakObjectPtr<UEnhancedInputLocalPlayerSubsystem> InputSubsystem;

	UPROPERTY(Transient)
	TObjectPtr<UInputMappingContext> AppliedContext;

	UPROPERTY(Transient)
	TObjectPtr<UInputMappingContext> AppliedNormalsContext;

	UPROPERTY(Transient)
	TObjectPtr<UInputMappingContext> AppliedSpecialsContext;
};
