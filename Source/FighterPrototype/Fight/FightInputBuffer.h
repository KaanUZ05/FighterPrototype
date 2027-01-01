#pragma once

#include "CoreMinimal.h"

enum class EFightDirection : uint8 { Neutral, Forward, Back };
enum class EFightButton : uint8 { Jump, Crouch, LightPunch, HeavyPunch, LightKick, HeavyKick, SpecialOne, SpecialTwo };

struct FFightButtonEdge
{
	EFightButton Button;
	bool bPressed;
};

struct FFightBufferedEdge
{
	FFightButtonEdge Edge;
	int64 Frame;
	EFightDirection Direction;
	bool bConsumed = false;
};

struct FFightInputSnapshot
{
	int64 Frame = 0;
	EFightDirection Direction = EFightDirection::Neutral;
	uint32 Held = 0;

	bool IsHeld(EFightButton Button) const { return (Held & (1u << static_cast<uint8>(Button))) != 0; }
};

class FFightInputBuffer
{
public:
	void SetHorizontal(float Value)
	{
		Horizontal = Value;
		if (FMath::IsNearlyZero(Value))
		{
			bHorizontalSuppressed = false;
		}
	}

	bool IsHorizontalSuppressed() const { return bHorizontalSuppressed; }

	void RecordButton(EFightButton Button, bool bPressed, bool bQueue = true)
	{
		const uint32 Mask = 1u << static_cast<uint8>(Button);
		if (((Held & Mask) != 0) != bPressed)
		{
			Held = bPressed ? Held | Mask : Held & ~Mask;
			if ((SuppressedHeld & Mask) != 0)
			{
				SuppressedHeld &= ~Mask;
			}
			else if (bQueue)
			{
				Pending.Add({ Button, bPressed });
			}
		}
	}

	void Sample(int64 Frame, bool bFacingRight, int32 Window)
	{
		const float RelativeX = bHorizontalSuppressed ? 0.0f : (bFacingRight ? Horizontal : -Horizontal);
		const EFightDirection Direction = FMath::IsNearlyZero(RelativeX) ? EFightDirection::Neutral
			: RelativeX > 0.0f ? EFightDirection::Forward : EFightDirection::Back;
		Snapshot = { Frame, Direction, Held & ~SuppressedHeld };
		Buffered.RemoveAll([Frame, Window](const FFightBufferedEdge& Command) { return Frame - Command.Frame >= Window; });
		for (const FFightButtonEdge& Edge : Pending)
		{
			Buffered.Add({ Edge, Frame, Direction });
		}
		Pending.Reset();
	}

	const FFightInputSnapshot& GetSnapshot() const { return Snapshot; }
	const TArray<FFightBufferedEdge>& GetBuffered() const { return Buffered; }

	void ClearCommands()
	{
		Pending.Reset();
		Buffered.Reset();
	}

	void ResetForRound()
	{
		ClearCommands();
		SuppressedHeld = Held;
		bHorizontalSuppressed = !FMath::IsNearlyZero(Horizontal);
		Snapshot = {};
	}

	TOptional<EFightButton> ConsumeOldestPress(TConstArrayView<EFightButton> Buttons)
	{
		for (FFightBufferedEdge& Command : Buffered)
		{
			if (!Command.bConsumed && Command.Edge.bPressed && Buttons.Contains(Command.Edge.Button))
			{
				Command.bConsumed = true;
				return Command.Edge.Button;
			}
		}
		return {};
	}

private:
	float Horizontal = 0.0f;
	uint32 Held = 0;
	uint32 SuppressedHeld = 0;
	bool bHorizontalSuppressed = false;
	FFightInputSnapshot Snapshot;
	TArray<FFightButtonEdge> Pending;
	TArray<FFightBufferedEdge> Buffered;
};
