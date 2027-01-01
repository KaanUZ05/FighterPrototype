# T034 — Lunge Strike

**Outcome** PASS · Unreal Engine 5.9.0 / 60738873 · Windows. Checkpoint `aadb923`.

`FighterCharacter` captures skill direction at activation and moves during the Lunge Strike active frames only. `FighterMovementComponent` applies each horizontal increment as a sweep against the stage and pushboxes. `FightGameMode` gathers the close contact before applying either fighter’s impact. Interruption by hitstun cancels movement and contact. The move uses the existing provisional A slot-one data. No assets, normal values or maps changed.

**Build** PASS. `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T034-UBT.log`.

**Native regression** PASS. Eight tests with zero warnings from `Scripts/Run-SmokeTests.ps1`. `Saved/Automation/FighterPrototype/20270101-212059-6e43c823/index.json`.

**PIE** PASS on `/Game/Fight/Maps/Lvl_FightGreybox`. The six active frames displaced A 96 cm in either direction at Y=0. The opponent’s capsule stopped the lunge, and the strike registered 85 damage once. The wall centers stopped A at ±721.90 cm. A normal counterattack interrupted startup. Both fighters walked 122.67 cm in the post-skill parity fixture. `python Scripts/Editor/RunFightProbe.py T034 --output reports/evidence`. [PIE trace](evidence/T034-Greybox-PIE.json).

**Physical controls** NOT RUN. Revert the T034 commit to return to checkpoint `aadb923`. Next task T035.
