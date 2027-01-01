# T035 — Delayed Sigil and Arc Pulse

**Outcome** PASS · Unreal Engine 5.9.0 / 60738873 · Windows. Checkpoint `6dd206a`.

`FighterCharacter` captures a stage-clamped Sigil anchor on activation and uses a single canonical overlap per special instance. Arc Pulse uses the fighter-relative box during three active frames. Both share the existing special timing, guard, impact and round transitions. The viewport draws a dashed warning over the placed Sigil, then a solid outline for the active window. The C++ combat state controls damage and clears the warning on an interrupted or completed cast. No Unreal assets or maps changed.

| Check | Result | Evidence |
|---|---|---|
| Win64 Development Editor | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T035-UBT.log`. |
| Native regression | PASS | `Scripts/Run-SmokeTests.ps1` passed all eight tests with zero warnings. `Saved/Automation/FighterPrototype/20270101-212337-da3e5342/index.json`. |
| Live greybox PIE | PASS | `python Scripts/Editor/RunFightProbe.py T035 --output reports/evidence`. Sigil did no damage during warning and hit for 95 on frame 36 at the original anchor after moving the caster. Arc whiffed from a distance and hit for 65 on frame 8 up close. Both hit once. Round end removed a pending warning and reset cleared the cast. |
| Physical controls and player assessment of readability | NOT RUN | The scripted viewport fixture and screenshot verified the visible warning. |

[PIE trace](evidence/T035-Greybox-PIE.json) · [Sigil warning](evidence/T035-Sigil-PIE.png). Revert the T035 commit to return to checkpoint `6dd206a`. Next task T036.
