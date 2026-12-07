# T023 — Hitstun, blockstun and recovery rules

**Outcome** PASS · 2026-12-07 · UE 5.9.0 / 60738873

Checkpoint `2ce71b7`. `FightCombatState` enforces KO over hitstun over blockstun and retains the later expiry when the same stun is refreshed. A reaction applied at F for N frames unlocks at F+N. Holding back can maintain a grounded block during blockstun. Attack input remains subject to the six-frame lifetime and cannot start until the state permits it. KO discards pending and buffered commands while preserving the last impact for presentation. Level teardown clears transient state. The in-place round reset is scheduled for T026.

| Check | Result | Evidence |
|---|---|---|
| Win64 Development Editor and smoke | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T023-UBT.log`. `Scripts/Run-SmokeTests.ps1` verifies reaction priority, refresh and exact transitions. |
| Greybox PIE | PASS | `Scripts/Editor/VerifyT023.py` checked 11-frame HP blockstun and 17-frame HP hitstun in both slots. Early LP expired and a fresh late LP started on the first legal frame. |
| Physical playtest | NOT RUN | Both viewport routes were driven by the integration probe. |

[PIE evidence](evidence/T023-Greybox-PIE.json). No asset or map changes. Roll back to checkpoint `2ce71b7`. Next task T024.
