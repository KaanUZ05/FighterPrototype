#include "Fight/FightMatch.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFightMatchTest, "FighterPrototype.Smoke.FightMatch",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FFightMatchTest::RunTest(const FString& Parameters)
{
	const auto Countdown = [this](FFightMatch& Match)
	{
		for (int32 Frame = 1; Frame <= FFightMatch::CountdownFrames; ++Frame)
		{
			TestFalse(TEXT("Countdown does not spend a round tick"), Match.StepRoundClock());
			TestEqual(TEXT("Only the last countdown tick opens play"), Match.StepCountdown(), Frame == FFightMatch::CountdownFrames);
		}
		TestEqual(TEXT("Clock opens at 99 seconds"), Match.GetRoundFrames(), 5940);
	};

	FFightMatch Tie;
	FFightCombatClock Clock;
	Clock.Advance(1.0, true, [&Tie](int64) { Tie.StepCountdown(); });
	TestEqual(TEXT("Pause holds countdown"), Tie.GetCountdownFrames(), 180);
	Countdown(Tie);
	Clock.Advance(1.0, true, [&Tie](int64) { Tie.StepRoundClock(); });
	TestEqual(TEXT("Pause holds round time"), Tie.GetRoundFrames(), 5940);
	Clock.RequestHitstop(4);
	Clock.Advance(4.0 / FFightCombatClock::FramesPerSecond, false, [&Tie](int64) { Tie.StepRoundClock(); });
	TestEqual(TEXT("Hitstop holds round time"), Tie.GetRoundFrames(), 5940);
	for (int32 Frame = 1; Frame <= FFightMatch::RoundFrames; ++Frame)
	{
		TestEqual(TEXT("Timeout is on the last round tick"), Tie.StepRoundClock(), Frame == FFightMatch::RoundFrames);
	}
	TestTrue(TEXT("Equal HP resolves as draw"), Tie.FinishRound(EFightRoundEnd::Timeout, 800, 800));
	TestTrue(TEXT("Neither slot scores from a tie"), Tie.GetRoundWinner() == INDEX_NONE && Tie.GetWins(0) == 0 && Tie.GetWins(1) == 0);
	TestEqual(TEXT("A draw does not consume a round number"), Tie.GetRoundNumber(), 1);
	for (int32 Frame = 1; Frame <= FFightMatch::ResultFrames; ++Frame)
	{
		TestEqual(TEXT("Result hold is exactly two seconds"), Tie.StepResult(), Frame == FFightMatch::ResultFrames);
	}
	TestTrue(TEXT("Draw is replayable"), Tie.BeginNextRound());
	Countdown(Tie);
	TestTrue(TEXT("Double KO awards neither slot"), Tie.FinishRound(EFightRoundEnd::KO, 0, 0) && Tie.GetRoundWinner() == INDEX_NONE);

	for (int32 Winner : { 0, 1 })
	{
		for (int32 OpponentWins : { 0, 1 })
		{
			FFightMatch Match;
			if (OpponentWins == 1)
			{
				Countdown(Match);
				TestTrue(TEXT("Other slot can take a round"), Match.FinishRound(EFightRoundEnd::KO, Winner == 0 ? 0 : 100, Winner == 0 ? 100 : 0));
				TestTrue(TEXT("A one-point match continues"), Match.BeginNextRound());
			}
			for (int32 Win = 1; Win <= 2; ++Win)
			{
				Countdown(Match);
				for (int32 Frame = 0; Frame < FFightMatch::RoundFrames; ++Frame)
				{
					Match.StepRoundClock();
				}
				TestTrue(TEXT("Higher HP takes the round"), Match.FinishRound(EFightRoundEnd::Timeout, Winner == 0 ? 100 : 10, Winner == 0 ? 10 : 100));
				TestEqual(TEXT("Winner receives exactly one point"), Match.GetWins(Winner), Win);
				TestEqual(TEXT("Opponent wins retained"), Match.GetWins(1 - Winner), OpponentWins);
				TestFalse(TEXT("Cannot score twice"), Match.FinishRound(EFightRoundEnd::Timeout, 100, 0));
				TestEqual(TEXT("Two wins lock the result"), Match.BeginNextRound(), Win == 1);
			}
			TestTrue(TEXT("Final phase is MatchOver"), Match.GetPhase() == EFightMatchPhase::MatchOver);
		}
	}
	return true;
}
#endif
