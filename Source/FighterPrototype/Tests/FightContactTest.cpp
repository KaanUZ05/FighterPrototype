#include "Fight/FightContact.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFightContactTest, "FighterPrototype.Smoke.FightContact",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FFightContactTest::RunTest(const FString& Parameters)
{
	FFightNormalMove LP;
	LP.AttackLevel = EFightAttackLevel::High;
	LP.RangeCm = 75;
	LP.HitboxWidthCm = 40;
	LP.HitboxHeightCm = 25;
	for (int32 Facing : { 1, -1 })
	{
		const FBox2D Box = FightBoxes::Attack(FVector(300, 0, 90), Facing, 90, 90, LP);
		const auto Hurt = [Facing](double Gap, double CenterZ, double HalfHeight)
		{
			return FightBoxes::Hurt(FVector(300 + Facing * Gap, 0, CenterZ), 38, HalfHeight);
		};
		TestTrue(TEXT("The farthest tangent is a hit on either facing"), FightBoxes::Overlaps(Box, Hurt(113, 90, 90)));
		TestFalse(TEXT("One centimeter beyond reach misses"), FightBoxes::Overlaps(Box, Hurt(114, 90, 90)));
		TestFalse(TEXT("The same gap behind the attacker misses"), FightBoxes::Overlaps(Box, Hurt(-76, 90, 90)));
		TestFalse(TEXT("A crouched fighter fits below this high attack"), FightBoxes::Overlaps(Box, Hurt(78, 52, 52)));
		TestFalse(TEXT("A fighter at jump apex clears this attack"), FightBoxes::Overlaps(Box, Hurt(78, 230, 90)));
	}

	FFightContactTracker Tracker;
	TestFalse(TEXT("No instance zero"), Tracker.CanContact(0));
	TestTrue(TEXT("First instance is eligible"), Tracker.CanContact(1));
	FFightContact Contact;
	Contact.Frame = 14;
	Contact.InstanceId = 1;
	Tracker.Record(Contact);
	TestFalse(TEXT("The same move cannot hit on another active frame"), Tracker.CanContact(1));
	TestTrue(TEXT("Consecutive move can hit"), Tracker.CanContact(2));
	TestEqual(TEXT("One recorded contact"), Tracker.GetCount(), int64(1));
	return true;
}
#endif
