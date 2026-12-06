#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR

#include "Fight/FightCombatClock.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFightCombatClockTest, "FighterPrototype.Smoke.CombatClock",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FFightCombatClockTest::RunTest(const FString& Parameters)
{
	for (const int32 RenderRate : { 30, 60, 120 })
	{
		FFightCombatClock Clock;
		TArray<int64> Frames;
		for (int32 Tick = 0; Tick < RenderRate * 3; ++Tick)
		{
			Clock.Advance(1.0 / RenderRate, false, [&](int64 Frame) { Frames.Add(Frame); });
		}
		TestEqual(FString::Printf(TEXT("%d Hz render cadence gives 180 logical frames"), RenderRate), Frames.Num(), 180);
		for (int32 Index = 0; Index < Frames.Num(); ++Index)
		{
			TestEqual(TEXT("Logical callbacks are consecutive"), Frames[Index], static_cast<int64>(Index) + 1);
		}
	}

	FFightCombatClock Clock;
	const auto NoOp = [](int64) {};
	Clock.Advance(1.0 / 120.0, false, NoOp);
	TestEqual(TEXT("Pause holds frame and any fraction"), Clock.Advance(120.0, true, NoOp).Steps, 0);
	TestEqual(TEXT("Resume completes the original half-step"), Clock.Advance(1.0 / 120.0, false, NoOp).Steps, 1);
	const FFightClockTick Hitch = Clock.Advance(1.0 + 1.0 / 120.0, false, NoOp);
	TestEqual(TEXT("A hitch has a bounded catch-up"), Hitch.Steps, 8);
	TestEqual(TEXT("Whole overdue steps are dropped"), Hitch.DroppedFrames, 52.0);
	TestEqual(TEXT("Fraction survives an overloaded tick"), Clock.Advance(1.0 / 120.0, false, NoOp).Steps, 1);
	TestEqual(TEXT("No catch-up backlog remains"), Clock.GetFrame(), static_cast<int64>(10));

	FFightCombatClock HitstopClock;
	HitstopClock.Advance(1.0 / 60.0, false, [&HitstopClock](int64)
	{
		HitstopClock.RequestHitstop(4);
		HitstopClock.RequestHitstop(4);
	});
	TestEqual(TEXT("Simultaneous impact requests use the longest stop"), HitstopClock.GetHitstopRemaining(), 4);
	HitstopClock.Advance(1.0, true, NoOp);
	TestEqual(TEXT("Paused gameplay preserves hitstop"), HitstopClock.GetHitstopRemaining(), 4);
	TestEqual(TEXT("Four stop steps emit no combat frames"), HitstopClock.Advance(4.0 / 60.0, false, NoOp).Steps, 0);
	TestEqual(TEXT("Hitstop leaves combat frame unchanged"), HitstopClock.GetFrame(), int64(1));
	HitstopClock.Advance(1.0 / 60.0, false, NoOp);
	TestEqual(TEXT("The next step resumes consecutively"), HitstopClock.GetFrame(), int64(2));
	return !HasAnyErrors();
}

#endif
