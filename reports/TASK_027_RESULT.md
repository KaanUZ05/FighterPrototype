# T027 — Logical timer and best of three

**Outcome** PASS · 2026-12-07 · UE 5.9.0 / 60738873

Checkpoint `1a3a84f`. `FightMatch.h` and `FightGameMode.h/.cpp` drive a three-second count-in, the 5,940-frame round clock, a two-second round result, and a terminal match result at two wins. The clock spends only active combat steps. Pause, hitstop and count-in do not consume round time. Same-frame impacts resolve before timeout, and KO takes precedence. Equal health or a double KO gives neither fighter a point and repeats the same round number. Round reset retains the score. `FighterCharacter` locks the controls through countdown and rearms fresh input at the opening.

| Check | Result | Evidence |
|---|---|---|
| UE Win64 Development Editor | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T027-UBT.log`. |
| Match rules and prior smoke suite | PASS | `Scripts/Run-SmokeTests.ps1`. `FightMatchTest.cpp` checks the full 5,940-step boundary, pause and hitstop, double KO, draw replay and 2–0 / 2–1 for each fighter slot. |
| Greybox PIE | PASS | `Scripts/Editor/VerifyT027.py` checked paused round and count-in clocks, a time-out draw replay and a 1–0, 1–1, 1–2 progression through actual viewport combat. `Fight.TestRoundFrames` reduces remaining time only in editor automation. |
| Physical match | NOT RUN | The PIE probe used scripted keyboard and gamepad events. |

[PIE trace](evidence/T027-Greybox-PIE.json). Match timings other than the seed round length are provisional. Roll back to checkpoint `1a3a84f`. Next task T028.
