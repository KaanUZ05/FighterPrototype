# T026 — Health, KO and round reset

**Outcome** PASS · 2026-12-07 · UE 5.9.0 / 60738873

Checkpoint `4d13e89`. `FightGameMode` resolves a completed round after both same-frame impacts, publishes one `OnRoundKO` event, and locks actions and fighter movement for both slots. Simultaneous KO gives a draw. The existing health clamp applies only the remaining HP on the final hit. `ResetRound` restores the fighters at the two existing `PlayerStart` transforms with shared full HP and facing. `FighterCharacter`, `FightInputBuffer`, `FightCombatState` and `FightCombatClock` clear the move instance, buffers, reactions, impacts, combo tracking and hitstop. Held controls across reset require release or axis neutral before rearming. Existing players and camera are retained. The development command is `Fight.ResetRound`.

| Check | Result | Evidence |
|---|---|---|
| Win64 Development Editor and smoke | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T026-UBT.log`. All seven tests passed in `Saved/Automation/FighterPrototype/20261207-184401-b5e436c6/index.json`, including input quarantine and rearming. |
| Two completed rounds and resets in greybox PIE | PASS | `Scripts/Editor/VerifyT026.py` observed one delegate event for FighterA at frame 689 and one for FighterB at frame 1317. The final 20 damage stopped at zero HP both times. Reset restored both fighters to 1000 HP and X = ±220 cm. Stale directional and attack input stayed inactive, and fresh presses worked after release. |
| Normal parity and locomotion regressions | PASS | `RunFightProbe.py T020` and `RunGreyboxGate.py` passed all 32 mirrored normal fixtures and 10/10 greybox PIE cycles. The gate window contained zero errors or warnings. Results under `Saved/Automation/T026Regression`. |
| Physical playtest and simultaneous double KO | NOT RUN | The two live rounds tested individual KOs with both slots winning once. |

[PIE evidence](evidence/T026-Greybox-PIE.json) · [KO screenshot](evidence/T026-KO-PIE.png). Roll back to checkpoint `4d13e89`. Next task T027.
