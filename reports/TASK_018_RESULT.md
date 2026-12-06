# T018 — Canonical hit and hurt boxes

**Outcome** PASS · 2026-12-06 · UE 5.9.0 / 60738873

Checkpoint `efa956c`. `FightContact.h` defines the X–Z rectangles and the per-attacker contact tracker. `FighterCharacter` derives hurtbox width and standing/crouching height from the shared stats. It projects the shared `DA_SharedNormalMoves` rectangle toward the current facing on active frames. `FightGameMode` steps both fighters first, then checks both outgoing contacts. Each attacker can register its instance ID once. Neither fighter is tested against itself.

`RangeCm` is the front edge measured from the attacker's root. The width extends back toward the root, so LP meets a standing target at center gaps through 113 cm. Touching edges count. Attack height uses shared percentages of standing height above the feet: high 70%, mid 55%, low 25%, overhead 90%. The first run caught the initial high placement overlapping the jump apex. The revised placement clears the existing crouching hurtbox and an opponent at jump apex. Existing move data and maps required no resave.

| Check | Result | Evidence |
|---|---|---|
| Win64 Development Editor | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T018-UBT.log`. |
| Geometry, contact boundary, crouch, jump and repeat gate | PASS | `FightContactTest.cpp` under `Scripts/Run-SmokeTests.ps1`. Also verified timing, state, input and ThirdPerson regressions. |
| Live contact in both slots and facings | PASS | `Scripts/Editor/VerifyT018.py` checked one hit at 112 cm and a whiff at 114 cm for each mirrored fixture. Contacts aligned with LP's first active frame. |
| Physical play and visual box review | NOT RUN | The PIE probe inspected runtime contact records. The box overlay is scheduled for T021. |

[PIE trace](evidence/T018-Greybox-PIE.json). Health remained 1000 for both slots at this checkpoint. Roll back the T018 commit to checkpoint `efa956c`. Next task T019.
