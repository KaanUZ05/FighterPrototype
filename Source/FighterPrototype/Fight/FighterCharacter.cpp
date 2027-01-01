#include "FighterCharacter.h"
#include "FightCombatClock.h"
#include "FighterMovementComponent.h"
#include "FightSpecialMoves.h"
#include "SharedFighterStats.h"
#include "SharedNormalMoves.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	constexpr EFightButton NormalButtons[] = {
		EFightButton::LightPunch, EFightButton::HeavyPunch, EFightButton::LightKick, EFightButton::HeavyKick
	};

	const TCHAR* GetDirectionName(EFightDirection Direction)
	{
		switch (Direction)
		{
		case EFightDirection::Forward: return TEXT("Forward");
		case EFightDirection::Back: return TEXT("Back");
		default: return TEXT("Neutral");
		}
	}

	const TCHAR* GetButtonName(EFightButton Button)
	{
		switch (Button)
		{
		case EFightButton::Jump: return TEXT("Jump");
		case EFightButton::Crouch: return TEXT("Crouch");
		case EFightButton::LightPunch: return TEXT("LP");
		case EFightButton::HeavyPunch: return TEXT("HP");
		case EFightButton::LightKick: return TEXT("LK");
		case EFightButton::HeavyKick: return TEXT("HK");
		case EFightButton::SpecialOne: return TEXT("S1");
		case EFightButton::SpecialTwo: return TEXT("S2");
		}
		return TEXT("?");
	}

	EFightNormal ToNormal(EFightButton Button)
	{
		switch (Button)
		{
		case EFightButton::LightPunch: return EFightNormal::LightPunch;
		case EFightButton::HeavyPunch: return EFightNormal::HeavyPunch;
		case EFightButton::LightKick: return EFightNormal::LightKick;
		case EFightButton::HeavyKick: return EFightNormal::HeavyKick;
		default: checkNoEntry(); return EFightNormal::LightPunch;
		}
	}
}

AFighterCharacter::AFighterCharacter(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer.SetDefaultSubobjectClass<UFighterMovementComponent>(CharacterMovementComponentName))
{
	static ConstructorHelpers::FObjectFinder<USharedFighterStats> Stats(TEXT("/Game/Fight/Core/DA_SharedFighterStats.DA_SharedFighterStats"));
	SharedStats = Stats.Object;
	SharedNormalsAsset = TSoftObjectPtr<USharedNormalMoves>(FSoftObjectPath(TEXT("/Game/Fight/Core/DA_SharedNormalMoves.DA_SharedNormalMoves")));
	if (SharedStats && SharedStats->CapsuleRadius > 0.0f && SharedStats->StandingHalfHeight >= SharedStats->CapsuleRadius)
	{
		// CharacterMovement restores this class-default capsule when uncrouching.
		GetCapsuleComponent()->InitCapsuleSize(SharedStats->CapsuleRadius, SharedStats->StandingHalfHeight);
	}
	GetCapsuleComponent()->CanCharacterStepUpOn = ECB_No;
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->bRunPhysicsWithNoController = true;
	Movement->MaxWalkSpeedCrouched = 0.0f;
	Movement->GetNavAgentPropertiesRef().bCanCrouch = true;
	bUseControllerRotationYaw = false;

	CapsuleVisual = CreateDefaultSubobject<USceneComponent>(TEXT("CapsuleVisual"));
	CapsuleVisual->SetupAttachment(GetCapsuleComponent());

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	const auto AddVisualPart = [this](FName Name, UStaticMesh* VisualMesh)
	{
		UStaticMeshComponent* Part = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Part->SetupAttachment(CapsuleVisual);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		Part->SetStaticMesh(VisualMesh);
		return Part;
	};
	CapsuleBody = AddVisualPart(TEXT("CapsuleBody"), Cylinder.Object);
	CapsuleTop = AddVisualPart(TEXT("CapsuleTop"), Sphere.Object);
	CapsuleBottom = AddVisualPart(TEXT("CapsuleBottom"), Sphere.Object);
}

void AFighterCharacter::AssignSlot(FName Slot, UFightSpecialMoves* InSpecialMoves)
{
	FighterSlot = Slot;
	SpecialMoves = InSpecialMoves;
}

int32 AFighterCharacter::GetMaxHealth() const
{
	return SharedStats ? SharedStats->MaxHealth : 0;
}

void AFighterCharacter::FaceOpponent(const AFighterCharacter& Opponent)
{
	const double DeltaX = Opponent.GetActorLocation().X - GetActorLocation().X;
	if (FMath::Abs(DeltaX) > 1.0 && DeltaX * GetActorForwardVector().X < 0.0)
	{
		SetActorRotation(FRotator(0.0, DeltaX > 0.0 ? 0.0 : 180.0, 0.0));
	}
}

void AFighterCharacter::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	SharedNormals = SharedNormalsAsset.LoadSynchronous();
	if (!ensureMsgf(SharedStats && SharedStats->CapsuleRadius > 0.0f
		&& SharedStats->StandingHalfHeight > SharedStats->CrouchingHalfHeight
		&& SharedStats->CrouchingHalfHeight >= SharedStats->CapsuleRadius,
		TEXT("The shared fighter stats asset is missing or its capsule sizes are invalid")))
	{
		SharedStats = nullptr;
		return;
	}

	const float Radius = GetCapsuleComponent()->GetUnscaledCapsuleRadius();
	const float HalfHeight = GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();
	const float DiameterScale = Radius / 50.0f;
	const float CapOffset = HalfHeight - Radius;
	CapsuleBody->SetRelativeScale3D(FVector(DiameterScale, DiameterScale, CapOffset / 50.0f));
	CapsuleTop->SetRelativeScale3D(FVector(DiameterScale));
	CapsuleBottom->SetRelativeScale3D(FVector(DiameterScale));
	CapsuleTop->SetRelativeLocation(FVector(0.0, 0.0, CapOffset));
	CapsuleBottom->SetRelativeLocation(FVector(0.0, 0.0, -CapOffset));

	Health = SharedStats->MaxHealth;
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->MaxWalkSpeed = SharedStats->ForwardWalkSpeed;
	Movement->MaxAcceleration = SharedStats->GroundAcceleration;
	Movement->SetCrouchedHalfHeight(SharedStats->CrouchingHalfHeight);
	Movement->GravityScale = SharedStats->GravityScale;
	Movement->JumpZVelocity = FMath::Sqrt(2.0f * FMath::Abs(Movement->GetGravityZ()) * SharedStats->JumpApex);
}

void AFighterCharacter::MoveHorizontal(float WorldX)
{
	if (SharedStats && !bRoundLocked && !CombatInput.IsHorizontalSuppressed() && !IsCrouched() && !CombatState.IsLocomotionLocked())
	{
		const bool bForward = WorldX * GetActorForwardVector().X > 0.0;
		GetCharacterMovement()->MaxWalkSpeed = bForward ? SharedStats->ForwardWalkSpeed : SharedStats->BackwardWalkSpeed;
		AddMovementInput(FVector::ForwardVector, WorldX);
	}
}

void AFighterCharacter::Jump()
{
	if (!bRoundLocked && !CombatState.IsLocomotionLocked())
	{
		Super::Jump();
	}
}

void AFighterCharacter::Crouch(bool bClientSimulation)
{
	bDeferredUncrouch = false;
	if (!bRoundLocked && !CombatState.IsLocomotionLocked())
	{
		Super::Crouch(bClientSimulation);
	}
}

void AFighterCharacter::UnCrouch(bool bClientSimulation)
{
	bDeferredUncrouch = CombatState.IsCrouchNormal();
	if (!bDeferredUncrouch)
	{
		Super::UnCrouch(bClientSimulation);
	}
}

void AFighterCharacter::StepCombat(int64 Frame)
{
	const UCharacterMovementComponent* Movement = GetCharacterMovement();
	EFightCombatState Locomotion = EFightCombatState::Idle;
	if (Movement->IsFalling())
	{
		Locomotion = EFightCombatState::Jump;
	}
	else if (IsCrouched())
	{
		Locomotion = EFightCombatState::Crouch;
	}
	else if (!FMath::IsNearlyZero(Movement->Velocity.X, 1.0))
	{
		Locomotion = EFightCombatState::Walk;
	}
	if (Movement->IsMovingOnGround())
	{
		CombatState.Land(Frame);
	}
	CombatState.Step(Frame, Locomotion);
	if (bDeferredUncrouch && !CombatState.IsLocomotionLocked())
	{
		UnCrouch();
	}
	if (!TryActivateBufferedSpecial(Frame))
	{
		TryActivateBufferedNormal(Frame);
	}
}

int32 AFighterCharacter::GetSpecialCooldownFrames(int32 Slot, int64 Frame) const
{
	return Slot >= 0 && Slot < UE_ARRAY_COUNT(SpecialReadyFrames)
		? static_cast<int32>(FMath::Max<int64>(0, SpecialReadyFrames[Slot] - Frame)) : 0;
}

bool AFighterCharacter::TryActivateBufferedSpecial(int64 Frame)
{
	if (!SpecialMoves || !CombatState.CanStartNormal())
	{
		return false;
	}
	static constexpr EFightButton Buttons[] = { EFightButton::SpecialOne, EFightButton::SpecialTwo };
	const TOptional<EFightButton> Button = CombatInput.ConsumeOldestPress(Buttons);
	if (!Button)
	{
		return false;
	}
	const int32 Slot = *Button == EFightButton::SpecialOne ? 0 : 1;
	const FFightSpecialMove* Move = SpecialMoves->FindSlot(Slot);
	if (!Move || !Move->IsPlayable() || GetSpecialCooldownFrames(Slot, Frame) > 0 ||
		!CombatState.TryStartSpecial(Move->StartupFrames, Move->ActiveFrames, Move->RecoveryFrames, Frame))
	{
		return false;
	}
	LastSpecialSlot = Slot;
	LastSpecialStartFrame = Frame;
	SpecialDirection = GetActorForwardVector().X > 0.0 ? 1 : -1;
	if (Move->Behavior == EFightSpecialBehavior::Area)
	{
		SpecialAnchor = GetSpecialCenter(*Move);
		const auto& Faces = CastChecked<UFighterMovementComponent>(GetCharacterMovement())->GetStageFaces();
		if (Faces)
		{
			const double Inset = FMath::Min(Move->WidthCm * 0.5, (Faces->Y - Faces->X) * 0.5);
			SpecialAnchor.X = FMath::Clamp(SpecialAnchor.X, Faces->X + Inset, Faces->Y - Inset);
		}
	}
	++LastSpecialInstanceId;
	SpecialReadyFrames[Slot] = Frame + FMath::Max(0, Move->CooldownFrames);
	CombatInput.ClearCommands();
	ConsumeMovementInputVector();
	GetCharacterMovement()->StopMovementImmediately();
	return true;
}

void AFighterCharacter::TryActivateBufferedNormal(int64 Frame)
{
	if (!SharedNormals)
	{
		return;
	}
	if (CombatState.IsLocomotionLocked())
	{
		TryCancelBufferedNormal(Frame);
		return;
	}
	const TOptional<EFightButton> Button = CombatInput.ConsumeOldestPress(NormalButtons);
	if (Button)
	{
		EFightNormal Normal = ToNormal(*Button);
		if (Normal == EFightNormal::LightKick)
		{
			if (GetCombatState() == EFightCombatState::Crouch)
			{
				Normal = EFightNormal::CrouchLightKick;
			}
			else if (GetCombatState() == EFightCombatState::Jump)
			{
				Normal = EFightNormal::JumpLightKick;
			}
		}
		const FFightNormalMove* Move = SharedNormals->FindMove(Normal);
		if (Move && CombatState.TryStartNormal(*Move, Frame))
		{
			ChainCancels = 0;
			ConfirmedComboHits = 0;
			ApplyNormalMovement(*Move);
		}
	}
}

void AFighterCharacter::TryCancelBufferedNormal(int64 Frame)
{
	const FFightContact& Contact = Contacts.GetLastContact();
	if (ChainCancels >= 2 || Contact.InstanceId == 0 || Contact.bBlocked ||
		Contact.InstanceId != GetLastNormalInstanceId() || !GetCharacterMovement()->IsMovingOnGround())
	{
		return;
	}
	const FFightNormalCancel* Rule = SharedNormals->CancelRules.FindByPredicate([this, Frame, &Contact](const FFightNormalCancel& Candidate)
	{
		return CombatState.CanCancel(Candidate, Frame - Contact.Frame);
	});
	const FFightNormalMove* Move = Rule ? SharedNormals->FindMove(Rule->To) : nullptr;
	if (!Move)
	{
		return;
	}
	for (const EFightButton Button : NormalButtons)
	{
		if (ToNormal(Button) == Move->Move && CombatInput.ConsumeOldestPress(MakeArrayView(&Button, 1))
			&& CombatState.TryCancelNormal(*Move, *Rule, Frame, Contact.Frame))
		{
			++ChainCancels;
			ApplyNormalMovement(*Move);
			return;
		}
	}
}

void AFighterCharacter::ApplyNormalMovement(const FFightNormalMove& Move)
{
	ConsumeMovementInputVector();
	if (Move.Stance != EFightNormalStance::Airborne)
	{
		GetCharacterMovement()->StopMovementImmediately();
	}
}

FBox2D AFighterCharacter::GetHurtBox() const
{
	if (!SharedStats)
	{
		return FBox2D(ForceInit);
	}
	const double HalfHeight = IsCrouched() ? SharedStats->CrouchingHalfHeight : SharedStats->StandingHalfHeight;
	return FightBoxes::Hurt(GetActorLocation(), SharedStats->CapsuleRadius, HalfHeight);
}

FBox2D AFighterCharacter::GetPushBox() const
{
	const UCapsuleComponent* Capsule = GetCapsuleComponent();
	return FightBoxes::Hurt(Capsule->GetComponentLocation(), Capsule->GetScaledCapsuleRadius(), Capsule->GetScaledCapsuleHalfHeight());
}

FBox2D AFighterCharacter::GetAttackBox() const
{
	const FFightNormalMove* Move = SharedNormals ? SharedNormals->FindMove(GetLastNormal()) : nullptr;
	if (!SharedStats || GetCombatState() != EFightCombatState::NormalActive || !Move)
	{
		return FBox2D(ForceInit);
	}
	return FightBoxes::Attack(GetActorLocation(), GetActorForwardVector().X > 0.0 ? 1 : -1,
		IsCrouched() ? SharedStats->CrouchingHalfHeight : SharedStats->StandingHalfHeight,
		SharedStats->StandingHalfHeight, *Move);
}

EFightGuard AFighterCharacter::GetGuard() const
{
	return FightGuard::Resolve(GetCombatState(), CombatInput.GetSnapshot(), GetCharacterMovement()->IsMovingOnGround(), IsCrouched());
}

TOptional<FFightContact> AFighterCharacter::TryContact(const AFighterCharacter& Defender, int64 Frame)
{
	const int64 InstanceId = GetLastNormalInstanceId();
	if (this == &Defender || Defender.GetCombatState() == EFightCombatState::KO
		|| !Contacts.CanContact(InstanceId) || !FightBoxes::Overlaps(GetAttackBox(), Defender.GetHurtBox()))
	{
		return {};
	}

	FFightContact Contact;
	Contact.Frame = Frame;
	Contact.InstanceId = InstanceId;
	Contact.Move = GetLastNormal();
	Contact.Direction = GetActorForwardVector().X > 0.0 ? 1 : -1;
	const FFightNormalMove* Move = SharedNormals->FindMove(Contact.Move);
	Contact.bBlocked = FightGuard::Blocks(Defender.GetGuard(), Move->AttackLevel);
	if (!Contact.bBlocked)
	{
		ConfirmedComboHits = ChainCancels > 0 && Defender.GetCombatState() == EFightCombatState::Hitstun
			? ConfirmedComboHits + 1 : 1;
		Contact.ComboHits = ConfirmedComboHits;
	}
	Contacts.Record(Contact);
	return Contact;
}

TOptional<FFightImpact> AFighterCharacter::ReceiveContact(const AFighterCharacter& Attacker, const FFightContact& Contact)
{
	const USharedNormalMoves* Normals = Attacker.SharedNormals;
	const FFightNormalMove* Move = Normals ? Normals->FindMove(Contact.Move) : nullptr;
	return Move ? ApplyContact(Attacker, Contact, Move->Damage, Move->HitstunFrames, Move->BlockstunFrames,
		Normals->HitstopFrames, Normals->KnockbackCm) : TOptional<FFightImpact>();
}

const FFightSpecialMove* AFighterCharacter::GetActiveSpecial() const
{
	return GetCombatState() == EFightCombatState::SpecialActive ? GetSelectedSpecial() : nullptr;
}

const FFightSpecialMove* AFighterCharacter::GetSelectedSpecial() const
{
	return SpecialMoves ? SpecialMoves->FindSlot(LastSpecialSlot) : nullptr;
}

bool AFighterCharacter::IsSpecialWarningActive() const
{
	const FFightSpecialMove* Move = GetSelectedSpecial();
	return GetCombatState() == EFightCombatState::SpecialStartup && Move && Move->Behavior == EFightSpecialBehavior::Area;
}

FVector AFighterCharacter::GetSpecialCenter(const FFightSpecialMove& Move) const
{
	const FVector Position = GetActorLocation();
	return FVector(Position.X + SpecialDirection * Move.OffsetXCm, 0.0, Position.Z + Move.OffsetZCm);
}

FBox2D AFighterCharacter::GetLocalSpecialBox() const
{
	const FFightSpecialMove* Move = IsSpecialWarningActive() ? GetSelectedSpecial() : GetActiveSpecial();
	if (!Move || Move->Behavior == EFightSpecialBehavior::Projectile)
	{
		return FBox2D(ForceInit);
	}
	return Move->MakeHitbox(Move->Behavior == EFightSpecialBehavior::Area ? SpecialAnchor : GetSpecialCenter(*Move));
}

void AFighterCharacter::StepSpecialMotion()
{
	const FFightSpecialMove* Move = GetActiveSpecial();
	if (Move && Move->Behavior == EFightSpecialBehavior::Lunge)
	{
		auto* Movement = CastChecked<UFighterMovementComponent>(GetCharacterMovement());
		Movement->SweepSkillTravel(SpecialDirection * Move->TravelSpeed / FFightCombatClock::FramesPerSecond);
	}
}

TOptional<FFightContact> AFighterCharacter::TryLocalSpecialContact(const AFighterCharacter& Defender, int64 Frame)
{
	const FFightSpecialMove* Move = GetActiveSpecial();
	if (!Move || Move->Behavior == EFightSpecialBehavior::Projectile || LastLocalSpecialContact == LastSpecialInstanceId)
	{
		return {};
	}
	const auto Contact = TrySpecialContact(Defender, *Move, GetLocalSpecialBox(),
		SpecialDirection, LastSpecialInstanceId, Frame);
	if (Contact)
	{
		LastLocalSpecialContact = LastSpecialInstanceId;
	}
	return Contact;
}

TOptional<FFightContact> AFighterCharacter::TrySpecialContact(const AFighterCharacter& Defender, const FFightSpecialMove& Move,
	const FBox2D& Box, int32 Direction, int64 Instance, int64 Frame) const
{
	if (this == &Defender || Defender.GetHealth() <= 0 || !FightBoxes::Overlaps(Box, Defender.GetHurtBox()))
	{
		return {};
	}
	FFightContact Contact;
	Contact.Frame = Frame;
	Contact.InstanceId = Instance;
	Contact.SpecialMove = Move.MoveId;
	Contact.Direction = Direction;
	Contact.bBlocked = FightGuard::Blocks(Defender.GetGuard(), Move.AttackLevel);
	return Contact;
}

TOptional<FFightImpact> AFighterCharacter::ReceiveSpecialContact(const AFighterCharacter& Attacker, const FFightContact& Contact,
	const FFightSpecialMove& Move)
{
	return ApplyContact(Attacker, Contact, Move.Damage, Move.HitstunFrames, Move.BlockstunFrames,
		Move.HitstopFrames, Move.KnockbackCm);
}

TOptional<FFightImpact> AFighterCharacter::ApplyContact(const AFighterCharacter& Attacker, const FFightContact& Contact,
	int32 BaseDamage, int32 BaseHitstun, int32 BaseBlockstun, int32 Hitstop, float Knockback)
{
	if (Health <= 0)
	{
		return {};
	}

	const int32 Damage = Contact.bBlocked ? 0 : FMath::Clamp(BaseDamage, 0, Health);
	Health -= Damage;
	const int32 Hitstun = !Contact.bBlocked && Health > 0 ? FMath::Max(0, BaseHitstun) : 0;
	const int32 Blockstun = Contact.bBlocked ? FMath::Max(0, BaseBlockstun) : 0;
	if (Health == 0)
	{
		CombatState.EnterReaction(EFightCombatState::KO, Contact.Frame, 0);
		CombatInput.ClearCommands();
	}
	else if (Hitstun > 0)
	{
		CombatState.EnterReaction(EFightCombatState::Hitstun, Contact.Frame, Hitstun);
	}
	else if (Blockstun > 0)
	{
		CombatState.EnterReaction(EFightCombatState::Blockstun, Contact.Frame, Blockstun);
	}

	ConsumeMovementInputVector();
	StopJumping();
	auto* Movement = CastChecked<UFighterMovementComponent>(GetCharacterMovement());
	Movement->Velocity.X = 0.0;
	const float KnockbackX = Movement->ResolveKnockback(Contact.Direction * FMath::Max(0.0f, Knockback));
	LastReceivedImpact.Contact = Contact;
	LastReceivedImpact.Attacker = Attacker.FighterSlot;
	LastReceivedImpact.Defender = FighterSlot;
	LastReceivedImpact.Damage = Damage;
	LastReceivedImpact.HealthAfter = Health;
	LastReceivedImpact.HitstunFrames = Hitstun;
	LastReceivedImpact.BlockstunFrames = Blockstun;
	LastReceivedImpact.HitstopFrames = FMath::Max(0, Hitstop);
	LastReceivedImpact.KnockbackX = KnockbackX;
	return LastReceivedImpact;
}

void AFighterCharacter::SetCombatMovementFrozen(bool bFrozen)
{
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	if (bFrozen)
	{
		bRestoreMovementTick = Movement->IsComponentTickEnabled();
		Movement->SetComponentTickEnabled(false);
	}
	else if (bRestoreMovementTick)
	{
		Movement->SetComponentTickEnabled(true);
		bRestoreMovementTick = false;
	}
}

void AFighterCharacter::FinishRound()
{
	bRoundLocked = true;
	CombatInput.ClearCommands();
	CombatState.FinishRound();
	ChainCancels = 0;
	ConfirmedComboHits = 0;
	ConsumeMovementInputVector();
	StopJumping();
	GetCharacterMovement()->StopMovementImmediately();
}

void AFighterCharacter::ResetForRound(const FTransform& Spawn)
{
	CombatInput.ResetForRound();
	LastSpecialSlot = INDEX_NONE;
	LastSpecialStartFrame = 0;
	LastSpecialInstanceId = 0;
	SpecialDirection = 1;
	LastLocalSpecialContact = 0;
	SpecialAnchor = FVector::ZeroVector;
	for (int64& ReadyFrame : SpecialReadyFrames)
	{
		ReadyFrame = 0;
	}
	CombatState = FFightCombatStateMachine();
	Contacts = FFightContactTracker();
	LastReceivedImpact = FFightImpact();
	bDeferredUncrouch = false;
	Health = SharedStats->MaxHealth;

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	ConsumeMovementInputVector();
	StopJumping();
	Super::UnCrouch();
	SetActorLocationAndRotation(Spawn.GetLocation(), Spawn.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics);
	if (IsCrouched())
	{
		Movement->UnCrouch(false);
		SetActorLocation(Spawn.GetLocation(), false, nullptr, ETeleportType::TeleportPhysics);
	}
	Movement->SetMovementMode(MOVE_Walking);
	Movement->StopMovementImmediately();
	Movement->MaxWalkSpeed = SharedStats->ForwardWalkSpeed;
}

void AFighterCharacter::OpenRoundInput()
{
	CombatInput.ResetForRound();
	bRoundLocked = false;
}

void AFighterCharacter::SuppressBufferedInput()
{
	CombatInput.ResetForRound();
	ConsumeMovementInputVector();
	StopJumping();
}

FString AFighterCharacter::GetCombatStateDebug() const
{
	FString Debug = StaticEnum<EFightCombatState>()->GetNameStringByValue(static_cast<int64>(GetCombatState()));
	const int64 PhaseFrame = GetNormalPhaseFrame();
	if (PhaseFrame >= 0)
	{
		const FFightNormalMove* Move = SharedNormals ? SharedNormals->FindMove(GetLastNormal()) : nullptr;
		Debug += FString::Printf(TEXT(" %s #%lld f%lld"), Move ? *Move->InputLabel.ToString() : TEXT("?"), GetLastNormalInstanceId(), PhaseFrame);
	}
	return Debug;
}

void AFighterCharacter::SampleCombatInput(int64 Frame)
{
	if (SharedStats)
	{
		CombatInput.Sample(Frame, GetActorForwardVector().X > 0.0, FMath::Max(1, SharedStats->InputBufferFrames));
		if (GetCombatState() == EFightCombatState::KO)
		{
			CombatInput.ClearCommands();
		}
	}
}

FString AFighterCharacter::GetCombatInputDebug() const
{
	const FFightInputSnapshot& Input = CombatInput.GetSnapshot();
	FString Debug = FString::Printf(TEXT("%s %s held=0x%x"), *FighterSlot.ToString(), GetDirectionName(Input.Direction), Input.Held);
	if (Input.Held != 0)
	{
		for (EFightButton Button : { EFightButton::Jump, EFightButton::Crouch, EFightButton::LightPunch,
			EFightButton::HeavyPunch, EFightButton::LightKick, EFightButton::HeavyKick })
		{
			if (Input.IsHeld(Button))
			{
				Debug += FString::Printf(TEXT(" [%s]"), GetButtonName(Button));
			}
		}
	}
	for (const FFightBufferedEdge& Command : CombatInput.GetBuffered())
	{
		Debug += FString::Printf(TEXT(" %s%s@%lld:%s%s"), GetButtonName(Command.Edge.Button),
			Command.Edge.bPressed ? TEXT("+") : TEXT("-"), Command.Frame, GetDirectionName(Command.Direction),
			Command.bConsumed ? TEXT("*") : TEXT(""));
	}
	return Debug;
}

void AFighterCharacter::OnStartCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust)
{
	Super::OnStartCrouch(HalfHeightAdjust, ScaledHalfHeightAdjust);
	if (SharedStats)
	{
		const float StandingHeight = GetClass()->GetDefaultObject<AFighterCharacter>()->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();
		const float Ratio = GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() / StandingHeight;
		CapsuleVisual->SetRelativeScale3D(FVector(1.0, 1.0, Ratio));
	}
}

void AFighterCharacter::OnEndCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust)
{
	Super::OnEndCrouch(HalfHeightAdjust, ScaledHalfHeightAdjust);
	CapsuleVisual->SetRelativeScale3D(FVector::OneVector);
}
