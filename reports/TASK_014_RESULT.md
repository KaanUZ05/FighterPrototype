# T014 — Combat 60 Hz logic clock

**Outcome** PASS · 2026-12-06 · UE 5.9.0 / 60738873

Checkpoint `ce33157`. `FightCombatClock.h` accumulates world delta and emits numbered 60 Hz steps for the active greybox match. A tick processes at most eight steps, discards additional whole steps and keeps the fractional remainder. A paused match consumes no combat time. `FightGameMode` logs pause, resume and discarded steps. In development PIE, `Fight.CombatDebug` enables a viewport frame display through `FightViewportClient`. Unreal CharacterMovement keeps its original tick.

| Check | Result | Evidence |
|---|---|---|
| Win64 Development Editor | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T014-UBT.log`. |
| Fixed steps, catch-up, pause | PASS | `Scripts/Run-SmokeTests.ps1`. `FightCombatClockTest.cpp` verifies 180 callbacks for three simulated seconds at 30, 60 and 120 FPS, eight executed and 52 discarded on a one-second hitch, fractional time retention and pause. |
| Greybox PIE | PASS | `Scripts/Editor/VerifyT014.py` observed progression, a frozen frame during pause and progression after resume. Both slots retained the same normal asset. |
| ThirdPerson regression | PASS | `FighterPrototype.Smoke.ThirdPersonBaseline`. |

[PIE frame log](evidence/T014-Greybox-PIE.json) and [viewport capture](evidence/T014-Greybox-PIE.png). Physical playtest **NOT RUN**. An extreme hitch slows logical progression by design. No map or data asset changed. Rollback checkpoint `ce33157`. Next task T015.
