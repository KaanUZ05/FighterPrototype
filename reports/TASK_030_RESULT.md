# T030 — G3 Full Match Regression

**Outcome** PARTIAL · 2027-01-01 · Unreal Engine 5.9.0 / 60738873, Windows.

**Technical outcome** PASS. **G3 owner approval** Pending. The owner’s local best-of-three playtest is **NOT RUN**.

The checkpoint is `ec3a758` (T029). `Scripts/Editor/VerifyT030.py` drives the existing keyboard and gamepad routes using scripted viewport events. `Scripts/Editor/RunFightProbe.py` exposes T030 and stops PIE on exit. The editor ran the probe on `/Game/Fight/Maps/Lvl_FightGreybox` through loopback MCP on port 8000. T030 adds the script, runner entry, report, PIE trace, screenshot and task status entries. It changes no C++ gameplay code, Unreal assets, maps or settings.

| Check | Result | Evidence |
|---|---|---|
| Win64 Development Editor | PASS at T029 | T030 used the existing successful T029 build. `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. See `Saved/Logs/Phase01-T029-UBT.log`. |
| Native smoke tests | PASS | `powershell -NoProfile -ExecutionPolicy Bypass -File Scripts/Run-SmokeTests.ps1`. Eight tests passed with zero warnings under `Saved/Automation/FighterPrototype/20270101-205221-9eca1310`. |
| G1 arena, camera and input regression | PASS | `python Scripts/Editor/RunGreyboxGate.py --port 8000 --output Saved/Automation/T030/G1`. All 10 PIE cycles passed with zero logged errors or warnings in the gate window. |
| G2 parity | PASS | `python Scripts/Editor/RunFightProbe.py T020 --port 8000 --output Saved/Automation/T030/G2`. All 32 mirrored normal scenarios passed, including shared movement stats. |
| Full local match in PIE | PASS | `python Scripts/Editor/RunFightProbe.py T030 --port 8000 --output reports/evidence`. Standing guard on the left and crouching guard on the right each blocked with zero damage. LP–LK–HP landed for 130 total damage and the HUD showed a three-hit combo. |
| Round and match flow | PASS | Fighter A led 1–0 at timeout. Escape froze the round-two count-in. An equal-HP timeout preserved the score and replayed round two. Fighter B won the replay at timeout, and Fighter A won 2–1 by KO in round three. The probe shortened the clock in timeout scenarios and used normal attacks for the KO. T027 covers the full 5,940 logical steps. |
| HUD and rematch | PASS | HUD HP, time and score matched authoritative data throughout. The Rematch button reopened round one with 0–0 score, full HP, 99 seconds and no previous contacts or cues. The two pawns, camera and HUD were reused. The runner verified PIE stopped. |
| Physical controls and G3 approval | NOT RUN | Windows XInput returned 1167 (device disconnected) for slots 0–3. Scripted keyboard and controller events reached the live viewport. The owner’s local two-player match and approval are pending. |

[PIE trace](evidence/T030-Greybox-PIE.json) · [2–1 result screenshot](evidence/T030-Result-PIE.png). Revert the T030 commit to return to checkpoint `ec3a758`. T031 follows G3 owner approval and an explicit request.
