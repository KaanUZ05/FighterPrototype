#include "Fight/FightCombatState.h"
#include "Fight/FightInputBuffer.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFightNormalActivationTest, "FighterPrototype.Smoke.FightNormalActivation",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FFightNormalActivationTest::RunTest(const FString& Parameters)
{
	using State = EFightCombatState;
	const USharedNormalMoves* Normals = LoadObject<USharedNormalMoves>(nullptr,
		TEXT("/Game/Fight/Core/DA_SharedNormalMoves.DA_SharedNormalMoves"));
	if (!TestNotNull(TEXT("Shared normal asset"), Normals))
	{
		return false;
	}
	TestEqual(TEXT("Six canonical entries"), Normals->Moves.Num(), 6);
	FFightCombatStateMachine A;
	FFightCombatStateMachine B;
	int64 Frame = 1;
	int64 ExpectedId = 0;
	for (EFightNormal Normal : { EFightNormal::LightPunch, EFightNormal::HeavyPunch, EFightNormal::LightKick, EFightNormal::HeavyKick })
	{
		const FFightNormalMove* Move = Normals->FindMove(Normal);
		if (!TestNotNull(TEXT("Canonical entry exists"), Move))
		{
			continue;
		}
		const int64 Started = Frame;
		++ExpectedId;
		TestTrue(TEXT("Mirrored fighters start the same normal"), A.TryStartNormal(*Move, Frame) && B.TryStartNormal(*Move, Frame));
		TestTrue(TEXT("Each fighter issues the next instance ID"), A.GetLastNormalInstanceId() == ExpectedId && B.GetLastNormalInstanceId() == ExpectedId);
		TestTrue(TEXT("Both instance records retain the move and start frame"),
			A.GetLastNormal() == Normal && B.GetLastNormal() == Normal
			&& A.GetLastNormalStartFrame() == Started && B.GetLastNormalStartFrame() == Started);
		const TPair<State, int32> Phases[]{
			{ State::NormalStartup, Move->StartupFrames },
			{ State::NormalActive, Move->ActiveFrames },
			{ State::NormalRecovery, Move->RecoveryFrames }
		};
		for (const auto& Phase : Phases)
		{
			for (int32 ExpectedPhaseFrame = 0; ExpectedPhaseFrame < Phase.Value; ++ExpectedPhaseFrame, ++Frame)
			{
				A.Step(Frame, State::Idle);
				B.Step(Frame, State::Idle);
				TestTrue(FString::Printf(TEXT("%s mirrored state and counter on frame %lld"), *Move->InputLabel.ToString(), Frame),
					A.GetState() == Phase.Key && B.GetState() == Phase.Key
					&& A.GetNormalPhaseFrame(Frame) == ExpectedPhaseFrame && B.GetNormalPhaseFrame(Frame) == ExpectedPhaseFrame);
				TestFalse(TEXT("Additional normal cannot replace the current instance"), A.TryStartNormal(*Move, Frame));
			}
		}
		A.Step(Frame, State::Idle);
		B.Step(Frame, State::Idle);
		TestTrue(TEXT("First post-recovery frame is neutral"), A.GetState() == State::Idle && B.GetState() == State::Idle);
	}
	for (bool bAir : { false, true })
	{
		const EFightNormal Normal = bAir ? EFightNormal::JumpLightKick : EFightNormal::CrouchLightKick;
		const FFightNormalMove* Move = Normals->FindMove(Normal);
		if (!TestNotNull(TEXT("Shared stance normal"), Move))
		{
			continue;
		}
		FFightCombatStateMachine Fighter;
		TestFalse(TEXT("Stance normal cannot start while standing"), Fighter.TryStartNormal(*Move, 1));
		Fighter.Step(2, bAir ? State::Jump : State::Crouch);
		TestTrue(TEXT("Correct stance starts the normal"), Fighter.TryStartNormal(*Move, 2));
		if (bAir)
		{
			Fighter.Land(3);
			Fighter.Step(3, State::Idle);
			TestTrue(TEXT("Landing cancels airborne startup into recovery"), Fighter.GetState() == State::NormalRecovery);
			Fighter.Land(4);
			Fighter.Step(3 + Move->RecoveryFrames, State::Idle);
			TestTrue(TEXT("Landing recovery exits on the expected frame"), Fighter.GetState() == State::Idle);
		}
	}
	FFightInputBuffer Buffer;
	TestEqual(TEXT("Shared combo routes"), Normals->CancelRules.Num(), 2);
	if (Normals->CancelRules.Num() == 2)
	{
		const FFightNormalMove* LP = Normals->FindMove(EFightNormal::LightPunch);
		const FFightNormalMove* LK = Normals->FindMove(EFightNormal::LightKick);
		const FFightNormalMove* HP = Normals->FindMove(EFightNormal::HeavyPunch);
		if (LP && LK && HP)
		{
			FFightCombatStateMachine Chain;
			const FFightNormalCancel& First = Normals->CancelRules[0];
			const FFightNormalCancel& Second = Normals->CancelRules[1];
			Chain.TryStartNormal(*LP, 100);
			Chain.Step(105, State::Idle);
			TestFalse(TEXT("Same-frame cancel is too early"), Chain.TryCancelNormal(*LK, First, 105, 105));
			TestFalse(TEXT("Only the configured successor can cancel"), Chain.TryCancelNormal(*HP, First, 106, 105));
			TestTrue(TEXT("LP buffer window includes its final frame"), Chain.TryCancelNormal(*LK, First, 109, 105));
			Chain.Step(116, State::Idle);
			TestFalse(TEXT("LK cancel rejects the next frame outside its window"), Chain.TryCancelNormal(*HP, Second, 118, 116));
			TestTrue(TEXT("LK can cancel one frame after hit"), Chain.TryCancelNormal(*HP, Second, 117, 116));
		}
	}
	constexpr EFightButton Buttons[] = { EFightButton::LightPunch, EFightButton::HeavyPunch };
	Buffer.RecordButton(EFightButton::HeavyPunch, true);
	Buffer.RecordButton(EFightButton::LightPunch, true);
	Buffer.Sample(1, true, 6);
	const TOptional<EFightButton> First = Buffer.ConsumeOldestPress(Buttons);
	const TOptional<EFightButton> Second = Buffer.ConsumeOldestPress(Buttons);
	TestTrue(TEXT("Presses are consumed once in arrival order"),
		First.IsSet() && *First == EFightButton::HeavyPunch && Second.IsSet() && *Second == EFightButton::LightPunch);
	Buffer.RecordButton(EFightButton::HeavyPunch, true);
	Buffer.Sample(2, true, 6);
	TestFalse(TEXT("A held or previously consumed press cannot repeat"), Buffer.ConsumeOldestPress(Buttons).IsSet());
	return true;
}
#endif
