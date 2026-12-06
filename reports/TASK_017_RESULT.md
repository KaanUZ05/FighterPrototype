# T017 — Normal attack activation

**Outcome** PASS · 2026-12-06 · UE 5.9.0 / 60738873

Checkpoint `35621bf`. `FightPlayerController` binds four Enhanced Input actions. `FightInputBuffer` preserves ordered presses and consumes each at most once. `FighterCharacter` starts a normal only when its shared state gate allows it, retrieves the move from `/Game/Fight/Core/DA_SharedNormalMoves` and stops locomotion at activation. Each fighter has a monotonically increasing instance ID, a logical start frame and a zero-based phase counter. An early press expires after six frames. A later press can survive through recovery and run when the fighter returns to neutral. Holding a button never repeats the normal.

`Scripts/Editor/CreateFightNormalInput.py` created these six packages under `/Game/Fight/Input`.

| Action asset | Keyboard | Gamepad | Startup / active / recovery |
|---|---|---|---|
| `IA_FightLightPunch` | J | Left face button | 5 / 2 / 10 |
| `IA_FightHeavyPunch` | K | Top face button | 11 / 3 / 17 |
| `IA_FightLightKick` | U | Right face button | 7 / 3 / 12 |
| `IA_FightHeavyKick` | I | Right shoulder | 13 / 3 / 19 |

`IMC_FightNormalsKeyboard` maps the four keyboard keys to player 1. `IMC_FightNormalsGamepad` maps the four gamepad buttons to player 2. The bottom face button continues to jump.

| Check | Result | Evidence |
|---|---|---|
| Win64 Development Editor | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T017-UBT.log`. |
| Exact per-frame counts, parity and command consumption | PASS | `Scripts/Run-SmokeTests.ps1` passed all five tests. `FightNormalActivationTest.cpp` checked both fighters over every frame of all four moves using the canonical asset. `Saved/Automation/FighterPrototype/20261206-221443-29ba3f69/index.json`. |
| Live close-range activation and recovery gate | PASS | `Scripts/Editor/VerifyT017.py` checked all eight viewport bindings and observed every startup, active and recovery frame with both fighters 78.8 cm apart. Early recovery presses expired. The held HK did not repeat. The late LP started at frame 358, the first frame after recovery. |
| G1 regression | PASS | `python Scripts/Editor/RunGreyboxGate.py --port 8001 --output Saved/Automation/Phase02Regression`. All 10 PIE cycles passed. The log recorded no errors and one engine Lumen console lookup performance warning. |
| Physical input and owner playtest | NOT RUN | The integration probe used synthetic events through the real Windows PIE viewport. |

[PIE timing and input trace](evidence/T017-Greybox-PIE.json) and [debug viewport in startup](evidence/T017-Greybox-PIE.png). Both fighters retained 1000 HP. Hitbox contact and damage belong to later tasks. No map or animation asset changed. Rollback checkpoint `35621bf`. Next task T018.
