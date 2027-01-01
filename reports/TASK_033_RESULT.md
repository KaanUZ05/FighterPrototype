# T033 — Projectile system

**Outcome** PASS · Unreal Engine 5.9.0 / 60738873 · Windows. Checkpoint `a2b9e7a`.

`AFightProjectile` advances Energy Bolt along X on the 60 Hz combat step and displays it with the engine’s basic sphere. `FightGameMode` spawns on the first active frame, uses stage wall faces and collects contact candidates before applying damage. The projectile uses the canonical hurtbox and guard checks. It is removed on guard, hit, lifetime expiry, stage exit, round end or teardown. `FighterCharacter` applies the existing impact rules using the special’s data. The HUD consumes special impact events alongside normals. No Unreal assets or maps changed.

| Check | Result | Evidence |
|---|---|---|
| Win64 Development Editor | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T033-UBT.log`. |
| Native regression | PASS | `Scripts/Run-SmokeTests.ps1`, eight tests with zero warnings. `Saved/Automation/FighterPrototype/20270101-211840-14c06527/index.json`. |
| Live greybox PIE | PASS | `python Scripts/Editor/RunFightProbe.py T033 --output reports/evidence`. Both travel directions retained Y=0 and constant Z. A hit dealt 75 once, a guard dealt zero and the owner retained 1000 HP. The probe exercised wall exit, 150-frame expiry and cleanup during a timeout with a bolt in flight. |
| Physical controls | NOT RUN | Scripted gamepad inputs followed the viewport and Enhanced Input paths. |

[PIE trace](evidence/T033-Greybox-PIE.json). Revert the T033 commit to return to checkpoint `a2b9e7a`. Next task T034.
