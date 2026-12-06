# T016 — Shared combat state machine

**Outcome** PASS · 2026-12-06 · UE 5.9.0 / 60738873

Checkpoint `536ea61`. `FightCombatState.h/.cpp` defines the shared logical state machine. `FighterCharacter` translates observed CharacterMovement into Idle, Walk, Crouch and Jump. `FightGameMode` samples both fighters before stepping either state. Normal timings use shared move data and transition at integer frame boundaries. The normal-start gate allows standing Idle and Walk. It rejects an airborne, crouched, attacking, stunned or KO fighter. Hitstun and Blockstun use integer durations and KO is terminal. The gate is the entry point for future shared cancel rules. Debug displays both fighter states.

| Check | Result | Evidence |
|---|---|---|
| Win64 Development Editor | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T016-UBT.log`. |
| Integer move phases and guarded transitions | PASS | `FightCombatStateTest.cpp` in `Scripts/Run-SmokeTests.ps1`. Both instances matched the normal timeline. Invalid starts, blockstun expiry and terminal KO passed. |
| Live mirrored movement | PASS | `Scripts/Editor/VerifyT016.py` observed matching Idle, Walk, Crouch, Jump and landing through both viewport inputs. Shared stats and normal references remained identical. |
| ThirdPerson, clock and input buffer regression | PASS | `Scripts/Run-SmokeTests.ps1`. |

[PIE trace](evidence/T016-Greybox-PIE.json) and [native screenshot showing the clock and both states](evidence/T016-Greybox-PIE.png). Live attack phases await input binding in T017. Physical playtest **NOT RUN**. No map, Blueprint or data asset changed. Rollback checkpoint `536ea61`. Next task T017.
