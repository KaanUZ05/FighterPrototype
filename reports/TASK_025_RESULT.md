# T025 — Shared LP → LK → HP combo

**Outcome** PASS · 2026-12-07 · UE 5.9.0 / 60738873

Checkpoint `6116167`. `SharedNormalMoves.h` defines the existing shared asset's editable default cancel table. LP can cancel to LK on logical frames 1–4 after an unblocked hit. LK can cancel to HP on frame 1 after its unblocked hit. Hitstop holds the logical frame, so physical inputs entered during hitstop can be sampled on the next combat frame. `FightCombatState` checks the source, successor, stance, state and frame window. `FighterCharacter` requires contact from the current instance, consumes one matching press and caps the chain at two cancels. The impact event's `Contact.ComboHits` and the debug overlay report confirmed hits.

| Check | Result | Evidence |
|---|---|---|
| Win64 Development Editor and smoke | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. The initial linker attempt was blocked by another open project editor. The port 8000 MCP session reported that editor idle and clean, then closed it normally. The build retry and `Scripts/Run-SmokeTests.ps1` passed. Final build log `Saved/Logs/Phase01-T025-UBT.log`. |
| Greybox PIE | PASS | `Scripts/Editor/VerifyT025.py` checked both slots and facings. Each chain produced counts 1, 2, 3 and 130 HP damage. Late, blocked and whiffed attempts failed to cancel. |
| Physical combo feel | NOT RUN | Real viewport events were injected by the test probe. |

[PIE evidence](evidence/T025-Greybox-PIE.json). The windows are provisional shared tuning. No map or binary asset changes. Roll back to checkpoint `6116167`. Next task T026.
