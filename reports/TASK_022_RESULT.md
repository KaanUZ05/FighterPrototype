# T022 — Directional standing and crouching guard

**Outcome** PASS · 2026-12-07 · UE 5.9.0 / 60738873

Checkpoint `635fec8`. The shared `FightGuard.h` uses the facing-relative input snapshot and actual ground/crouch state. `FighterCharacter` checks hurtbox overlap first, then resolves guarded contact. Both contact outcomes are decided before either fighter is mutated. Normal blocks do zero damage, use the move's blockstun, and retain the common knockback and hitstop. `FightGameMode` publishes `OnNormalBlocked` for presentation and shows the outcome in the debug overlay. The standing/crouching guard does not replace the existing retreat input.

| Check | Result | Evidence |
|---|---|---|
| Win64 Development Editor and smoke | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T022-UBT.log`. `Scripts/Run-SmokeTests.ps1` includes the shared guard matrix, disallowed states, air guard rejection and facing reversal. |
| Greybox PIE | PASS | `Scripts/Editor/VerifyT022.py` drove both viewport input routes on both sides. Standing LP and crouching HP each block once with full HP. Standing LP clears the crouching hurtbox. |
| Human playtest | NOT RUN | Input was scripted through the real viewport. The request for T022–T026 authorized progression after the technical G2 pass. |

[PIE evidence](evidence/T022-Greybox-PIE.json). Low and overhead combinations are covered by the native guard matrix. Roll back to checkpoint `635fec8`. Next task T023.
