#include "Fight/FightGuard.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFightGuardTest, "FighterPrototype.Smoke.FightGuard",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FFightGuardTest::RunTest(const FString& Parameters)
{
	using Level = EFightAttackLevel;
	using State = EFightCombatState;
	struct FCase { Level Attack; bool Standing; bool Crouching; };
	for (const FCase& Case : { FCase{ Level::High, true, true }, { Level::Mid, true, true },
		{ Level::Low, false, true }, { Level::Overhead, true, false } })
	{
		TestEqual(TEXT("Standing guard matrix"), FightGuard::Blocks(EFightGuard::Standing, Case.Attack), Case.Standing);
		TestEqual(TEXT("Crouching guard matrix after overlap"), FightGuard::Blocks(EFightGuard::Crouching, Case.Attack), Case.Crouching);
		TestFalse(TEXT("Unguarded attacks connect"), FightGuard::Blocks(EFightGuard::None, Case.Attack));
	}
	for (bool bFacingRight : { true, false })
	{
		FFightInputBuffer Buffer;
		Buffer.SetHorizontal(bFacingRight ? -1.f : 1.f);
		Buffer.Sample(1, bFacingRight, 6);
		const FFightInputSnapshot& Input = Buffer.GetSnapshot();
		TestTrue(TEXT("Back permits symmetrical standing guard"), FightGuard::Resolve(State::Idle, Input, true, false) == EFightGuard::Standing);
		TestTrue(TEXT("Down and back permit symmetrical crouching guard"), FightGuard::Resolve(State::Crouch, Input, true, true) == EFightGuard::Crouching);
		TestTrue(TEXT("Held back can maintain blockstun guard"), FightGuard::Resolve(State::Blockstun, Input, true, false) == EFightGuard::Standing);
		for (State Locked : { State::Jump, State::NormalStartup, State::NormalActive, State::NormalRecovery, State::Hitstun, State::KO })
		{
			TestTrue(TEXT("Unavailable state cannot guard"), FightGuard::Resolve(Locked, Input, true, false) == EFightGuard::None);
		}
		TestTrue(TEXT("No air guard"), FightGuard::Resolve(State::Idle, Input, false, false) == EFightGuard::None);
		Buffer.Sample(2, !bFacingRight, 6);
		TestTrue(TEXT("A crossover reverses the relative input"), FightGuard::Resolve(State::Idle, Buffer.GetSnapshot(), true, false) == EFightGuard::None);
	}
	return true;
}
#endif
