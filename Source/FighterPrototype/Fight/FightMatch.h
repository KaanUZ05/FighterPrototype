#pragma once

#include "FightCombatClock.h"
#include "FightMatch.generated.h"

UENUM(BlueprintType)
enum class EFightMatchPhase : uint8
{
	Countdown,
	Fighting,
	RoundOver,
	MatchOver
};

UENUM(BlueprintType)
enum class EFightRoundEnd : uint8
{
	None,
	KO,
	Timeout
};

class FFightMatch
{
public:
	static constexpr int32 RoundFrames = 99 * FFightCombatClock::FramesPerSecond;
	static constexpr int32 CountdownFrames = 3 * FFightCombatClock::FramesPerSecond;
	static constexpr int32 ResultFrames = 2 * FFightCombatClock::FramesPerSecond;
	static constexpr int32 WinsRequired = 2;

	EFightMatchPhase GetPhase() const { return Phase; }
	EFightRoundEnd GetRoundEnd() const { return RoundEnd; }
	int32 GetRoundWinner() const { return RoundWinner; }
	int32 GetRoundFrames() const { return RemainingFrames; }
	int32 GetCountdownFrames() const { return CountdownRemaining; }
	int32 GetWins(int32 Slot) const { return Slot == 0 || Slot == 1 ? Wins[Slot] : 0; }
	int32 GetRoundNumber() const { return Wins[0] + Wins[1] + (RoundEnd == EFightRoundEnd::None || RoundWinner == INDEX_NONE ? 1 : 0); }
	bool IsRoundEnded() const { return Phase == EFightMatchPhase::RoundOver || Phase == EFightMatchPhase::MatchOver; }

	bool StepCountdown()
	{
		if (Phase == EFightMatchPhase::Countdown && --CountdownRemaining == 0)
		{
			Phase = EFightMatchPhase::Fighting;
			return true;
		}
		return false;
	}

	bool StepRoundClock()
	{
		return Phase == EFightMatchPhase::Fighting && RemainingFrames > 0 && --RemainingFrames == 0;
	}

	bool StepResult()
	{
		return Phase == EFightMatchPhase::RoundOver && ResultRemaining > 0 && --ResultRemaining == 0;
	}

	bool FinishRound(EFightRoundEnd Reason, int32 HealthA, int32 HealthB)
	{
		if (Phase != EFightMatchPhase::Fighting || Reason == EFightRoundEnd::None
			|| (Reason == EFightRoundEnd::Timeout && RemainingFrames != 0)
			|| (Reason == EFightRoundEnd::KO && HealthA > 0 && HealthB > 0))
		{
			return false;
		}
		RoundEnd = Reason;
		RoundWinner = HealthA == HealthB ? INDEX_NONE : (HealthA > HealthB ? 0 : 1);
		if (RoundWinner != INDEX_NONE && ++Wins[RoundWinner] == WinsRequired)
		{
			Phase = EFightMatchPhase::MatchOver;
		}
		else
		{
			Phase = EFightMatchPhase::RoundOver;
			ResultRemaining = ResultFrames;
		}
		return true;
	}

	bool BeginNextRound()
	{
		if (Phase != EFightMatchPhase::RoundOver)
		{
			return false;
		}
		Phase = EFightMatchPhase::Countdown;
		RoundEnd = EFightRoundEnd::None;
		RoundWinner = INDEX_NONE;
		CountdownRemaining = CountdownFrames;
		RemainingFrames = RoundFrames;
		ResultRemaining = 0;
		return true;
	}

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
	void LimitRoundFramesForPIE(int32 Frames)
	{
		if (Phase == EFightMatchPhase::Fighting)
		{
			RemainingFrames = FMath::Clamp(Frames, 1, RemainingFrames);
		}
	}
#endif

private:
	EFightMatchPhase Phase = EFightMatchPhase::Countdown;
	EFightRoundEnd RoundEnd = EFightRoundEnd::None;
	int32 RoundWinner = INDEX_NONE;
	int32 Wins[2] = { 0, 0 };
	int32 CountdownRemaining = CountdownFrames;
	int32 RemainingFrames = RoundFrames;
	int32 ResultRemaining = 0;
};
