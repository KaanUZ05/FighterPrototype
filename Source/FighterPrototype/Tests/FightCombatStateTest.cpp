#include "Fight/FightCombatState.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFightCombatStateTest, "FighterPrototype.Smoke.FightCombatStates",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FFightCombatStateTest::RunTest(const FString& Parameters)
{
	using State = EFightCombatState;
	FFightCombatStateMachine A;
	FFightCombatStateMachine B;
	FFightNormalMove Move;
	Move.StartupFrames = 2;
	Move.ActiveFrames = 2;
	Move.RecoveryFrames = 3;

	int64 Frame = 1;
	for (State Neutral : { State::Walk, State::Crouch, State::Idle, State::Jump, State::Idle })
	{
		A.Step(Frame, Neutral);
		B.Step(Frame, Neutral);
		TestTrue(TEXT("Both fighters observe the same neutral state"), A.GetState() == Neutral && B.GetState() == Neutral);
		if (Neutral == State::Jump || Neutral == State::Crouch)
		{
			TestFalse(TEXT("Standing normal rejected while crouched or airborne"), A.TryStartNormal(Move, Frame));
		}
		++Frame;
	}

	TestTrue(TEXT("Both fighters can start a normal from idle"), A.TryStartNormal(Move, Frame) && B.TryStartNormal(Move, Frame));
	const TArray<State> Timeline{ State::NormalStartup, State::NormalStartup, State::NormalActive, State::NormalActive,
		State::NormalRecovery, State::NormalRecovery, State::NormalRecovery, State::Idle };
	for (State Expected : Timeline)
	{
		A.Step(Frame, State::Idle);
		B.Step(Frame, State::Idle);
		TestTrue(FString::Printf(TEXT("Expected mirrored phase at frame %lld"), Frame),
			A.GetState() == Expected && B.GetState() == Expected);
		if (Expected != State::Idle)
		{
			TestFalse(TEXT("No new normal while an uncancellable move is active"), A.TryStartNormal(Move, Frame));
		}
		++Frame;
	}

	TestFalse(TEXT("Locomotion cannot be applied as a combat reaction"), A.EnterReaction(State::Walk, Frame, 2));
	TestFalse(TEXT("Zero-duration stun is invalid"), A.EnterReaction(State::Blockstun, Frame, 0));
	TestTrue(TEXT("Valid guard reaction enters blockstun"), A.EnterReaction(State::Blockstun, Frame, 2));
	A.Step(Frame + 1, State::Walk);
	TestTrue(TEXT("Blockstun holds through its final frame"), A.GetState() == State::Blockstun && !A.CanStartNormal());
	A.Step(Frame + 2, State::Walk);
	TestTrue(TEXT("Blockstun returns to current locomotion"), A.GetState() == State::Walk);
	TestTrue(TEXT("Valid hit reaction enters hitstun"), A.EnterReaction(State::Hitstun, Frame + 2, 5));
	TestFalse(TEXT("Hitstun rejects attack"), A.TryStartNormal(Move, Frame + 2));
	TestTrue(TEXT("KO overrides stun"), A.EnterReaction(State::KO, Frame + 3, 0));
	TestFalse(TEXT("KO cannot retrigger or enter hitstun"), A.EnterReaction(State::KO, Frame + 4, 0)
		|| A.EnterReaction(State::Hitstun, Frame + 4, 5));
	A.Step(Frame + 20, State::Idle);
	TestTrue(TEXT("KO remains terminal"), A.GetState() == State::KO && !A.CanStartNormal());

	FFightCombatStateMachine Reaction;
	TestTrue(TEXT("Blockstun can begin from attack startup"), Reaction.TryStartNormal(Move, 100)
		&& Reaction.EnterReaction(State::Blockstun, 101, 12));
	TestTrue(TEXT("Shorter refresh preserves existing blockstun"), Reaction.EnterReaction(State::Blockstun, 102, 3));
	TestEqual(TEXT("Blockstun expiry stays at longest deadline"), Reaction.GetStunEndFrame(), int64(113));
	TestTrue(TEXT("A hit beats blockstun"), Reaction.EnterReaction(State::Hitstun, 103, 6));
	TestFalse(TEXT("Blockstun cannot replace hitstun"), Reaction.EnterReaction(State::Blockstun, 104, 12));
	Reaction.Step(108, State::Idle);
	TestFalse(TEXT("Attack blocked on final stunned frame"), Reaction.TryStartNormal(Move, 108));
	Reaction.Step(109, State::Idle);
	TestTrue(TEXT("Attack allowed on first unstunned frame"), Reaction.TryStartNormal(Move, 109));
	return true;
}
#endif
