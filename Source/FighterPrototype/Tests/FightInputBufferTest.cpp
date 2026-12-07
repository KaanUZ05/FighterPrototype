#include "Fight/FightInputBuffer.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFightInputBufferTest, "FighterPrototype.Smoke.FightInputBuffer",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FFightInputBufferTest::RunTest(const FString& Parameters)
{
	FFightInputBuffer A;
	FFightInputBuffer B;
	A.SetHorizontal(1.0f);
	B.SetHorizontal(-1.0f);
	A.RecordButton(EFightButton::Crouch, true);
	A.RecordButton(EFightButton::Crouch, true);
	A.RecordButton(EFightButton::Jump, true);
	A.Sample(10, true, 6);
	B.Sample(10, false, 6);
	TestTrue(TEXT("Mirrored horizontal inputs resolve to forward"),
		A.GetSnapshot().Direction == EFightDirection::Forward && B.GetSnapshot().Direction == EFightDirection::Forward);
	TestEqual(TEXT("Only two press edges for A"), A.GetBuffered().Num(), 2);
	TestTrue(TEXT("Held state belongs to A"), A.GetSnapshot().IsHeld(EFightButton::Crouch) && !B.GetSnapshot().IsHeld(EFightButton::Crouch));
	TestTrue(TEXT("B has no edges"), B.GetBuffered().IsEmpty());
	if (A.GetBuffered().Num() == 2)
	{
		TestTrue(TEXT("Same-frame edges stay in arrival order"),
			A.GetBuffered()[0].Edge.Button == EFightButton::Crouch && A.GetBuffered()[1].Edge.Button == EFightButton::Jump);
	}

	A.RecordButton(EFightButton::Crouch, false);
	A.Sample(15, false, 6);
	TestTrue(TEXT("Facing flip converts an unchanged held direction into back"), A.GetSnapshot().Direction == EFightDirection::Back);
	TestEqual(TEXT("Frame 15 is still inside the window of a frame-10 press"), A.GetBuffered().Num(), 3);
	TestTrue(TEXT("Only the released button is cleared"),
		!A.GetSnapshot().IsHeld(EFightButton::Crouch) && A.GetSnapshot().IsHeld(EFightButton::Jump));
	A.Sample(16, false, 6);
	TestEqual(TEXT("Presses expire at frame 16"), A.GetBuffered().Num(), 1);
	if (A.GetBuffered().Num() == 1)
	{
		TestTrue(TEXT("Release records its own frame and direction"), !A.GetBuffered()[0].Edge.bPressed
			&& A.GetBuffered()[0].Frame == 15 && A.GetBuffered()[0].Direction == EFightDirection::Back);
	}
	A.Sample(21, false, 6);
	TestTrue(TEXT("Release expires independently"), A.GetBuffered().IsEmpty());

	A.RecordButton(EFightButton::LightPunch, true, false);
	A.ResetForRound();
	A.Sample(22, true, 6);
	TestTrue(TEXT("Round reset quarantines held controls and empties the buffer"), A.IsHorizontalSuppressed()
		&& A.GetSnapshot().Direction == EFightDirection::Neutral && A.GetSnapshot().Held == 0 && A.GetBuffered().IsEmpty());
	A.SetHorizontal(0.0f);
	A.RecordButton(EFightButton::LightPunch, false);
	A.Sample(23, true, 6);
	TestTrue(TEXT("Release rearms without queuing an old command"), !A.IsHorizontalSuppressed() && A.GetBuffered().IsEmpty());
	A.SetHorizontal(1.0f);
	A.RecordButton(EFightButton::LightPunch, true);
	A.Sample(24, true, 6);
	TestTrue(TEXT("Fresh movement and button work in the next round"), A.GetSnapshot().Direction == EFightDirection::Forward
		&& A.GetSnapshot().IsHeld(EFightButton::LightPunch) && A.GetBuffered().Num() == 1);
	return true;
}
#endif
