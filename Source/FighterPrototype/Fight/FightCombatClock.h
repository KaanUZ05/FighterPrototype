#pragma once

#include "CoreMinimal.h"

struct FFightClockTick
{
	int32 Steps = 0;
	double DroppedFrames = 0.0;
};

class FFightCombatClock
{
public:
	static constexpr int32 FramesPerSecond = 60;
	static constexpr int32 MaxStepsPerTick = 8;

	FFightClockTick Advance(double DeltaSeconds, bool bPaused, TFunctionRef<void(int64)> OnStep)
	{
		if (bPaused || DeltaSeconds <= 0.0 || !FMath::IsFinite(DeltaSeconds))
		{
			return {};
		}

		const double PendingFrames = FractionalFrames + FMath::Min(DeltaSeconds, static_cast<double>(MAX_flt)) * FramesPerSecond;
		const double Due = FMath::FloorToDouble(PendingFrames + 1.0e-8);
		const int32 Steps = static_cast<int32>(FMath::Min(Due, static_cast<double>(MaxStepsPerTick)));
		// Drop whole overdue steps beyond the budget, keeping the sub-frame phase.
		FractionalFrames = FMath::Max(0.0, PendingFrames - Due);
		for (int32 Step = 0; Step < Steps; ++Step)
		{
			OnStep(++Frame);
		}
		return { Steps, Due - Steps };
	}

	int64 GetFrame() const { return Frame; }

private:
	int64 Frame = 0;
	double FractionalFrames = 0.0;
};
