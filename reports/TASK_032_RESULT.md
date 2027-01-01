# T032 — Special input and execution state

**Outcome** PASS · Unreal Engine 5.9.0 / 60738873 · Windows. Checkpoint `8eae4cc`.

`FightPlayerController` adds Enhanced Input actions `/Game/Fight/Input/IA_FightSpecialOne` and `/Game/Fight/Input/IA_FightSpecialTwo` through `IMC_FightSpecialsKeyboard` (O, P) and `IMC_FightSpecialsGamepad` (left shoulder, right trigger) under the same folder. `Scripts/Editor/CreateFightSpecialInput.py` creates the four assets in a stopped editor session.

`FightCombatState` shares the logical phase scheduler and locomotion lock. `FighterCharacter` starts specials from grounded neutral or walk, selects the oldest special press before normals when legal and clears already queued commands on a successful start. Each activation starts that slot’s cooldown. Hitstop and pause do not advance it. `FightGameMode` exposes remaining logical frames to the native HUD, which displays remaining cooldown seconds. Round reset clears cooldowns and suppresses held buttons until release.

**Build** PASS, `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. Log `Saved/Logs/Phase01-T032-UBT.log`.

**Regression** PASS. `Scripts/Run-SmokeTests.ps1` passed eight native tests with zero warnings. `Saved/Automation/FighterPrototype/20270101-211540-9587f7a7/index.json`.

**PIE** PASS on `/Game/Fight/Maps/Lvl_FightGreybox`. Both slots activated through keyboard and gamepad mappings, with startup, active and recovery sampled. The probe demonstrated the cooldown readout, a rejected early press, a held-input non-repeat and normal input losing priority on a simultaneous press. Reproduce with `python Scripts/Editor/RunFightProbe.py T032 --output reports/evidence`. [PIE trace](evidence/T032-Greybox-PIE.json).

**Physical controls** NOT RUN. Device routes are exercised by the editor viewport probe. Skill effects enter in T033–T035.

Revert the T032 commit to return to checkpoint `8eae4cc`. Next task T033.
