# T028 — Authoritative UMG HUD

**Outcome** PASS · 2026-12-07 · UE 5.9.0 / 60738873

Checkpoint `23fbf0a`. `FightHUDWidget.h/.cpp` builds a native UMG widget with mirrored health bars, numeric HP, timer, score, round announcements and impact cues. `FightGameMode` adds one widget to the shared viewport and removes it on teardown. The widget subscribes to match-state and impact events, reads health and score from gameplay authority, and clears transient cues at round initialization. The existing developer overlay is positioned below the HUD.

| Check | Result | Evidence |
|---|---|---|
| UE Win64 Development Editor and smoke | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE` and `Scripts/Run-SmokeTests.ps1`. `Saved/Logs/Phase01-T028-UBT.log`. |
| HUD versus authoritative PIE state | PASS | `Scripts/Editor/VerifyT028.py` checked the actual UMG text for starting health, a three-hit combo, KO and reset. The same widget showed 1–0 with zero HP after KO and returned to 1000 HP, 99 seconds and an empty cue on reset. |
| Viewport readability | PASS | Captured the visible UMG during the confirmed combo and inspected the stage framing. |
| Physical play and full rematch | NOT RUN | The live check used viewport probes and reset an individual round. Full rematch is T029. |

[PIE data](evidence/T028-Greybox-PIE.json) · [HUD screenshot](evidence/T028-HUD-PIE.png). Roll back to checkpoint `23fbf0a`. Next task T029.
