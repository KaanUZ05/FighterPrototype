# T011 — Shared locomotion stats and tests

**Outcome** PASS · 2026-12-06

Checkpoint `741b0dc`. Added `/Game/Fight/Core/DA_SharedFighterStats` from `data/combat_rules.json` using `Scripts/Editor/CreateFightSharedStats.py`. Updated `SharedFighterStats.h`, `FighterCharacter.h/.cpp` and `FighterMovementComponent.h/.cpp`. Both fighters use the same data asset for starting health, movement, gravity and capsule dimensions. Crouch is grounded and stationary, and a crouched fighter cannot jump.

| Check | Result | Evidence |
|---|---|---|
| Development Editor and baseline | PASS | UE 5.9.0. `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T011-UBT.log`. `Scripts/Run-SmokeTests.ps1` passed one ThirdPerson smoke test. |
| Shared asset and mirrored walking | PASS | Both fighters had 1000 HP and shared one object. Simultaneous mirrored keyboard and gamepad inputs measured 450 cm/s forward and 340 cm/s backward on both sides. |
| Jump and crouch parity | PASS | Both sampled apexes were 140.00 cm. Both landed, returned from 52 to 90 cm capsule half-height after releasing crouch, and stayed standing when crouch was pressed midair. The first run caught Unreal restoring the old class-default capsule. The corrected class default now comes from the shared asset. |
| Stage interaction | PASS | Mirrored pushes reached a 76.10 cm center gap. Wall centers stopped at −722 and +722 cm with 0 cm Y drift. |
| Physical devices and authored root motion | NOT RUN | The tests used Unreal viewport input and greybox movement. |

Run `Scripts/Editor/VerifyT011.py` via Unreal MCP in greybox PIE for the automatic assertions. See [mirrored snapshots](evidence/T011-Greybox-PIE.json) and [wall-limit frame](evidence/T011-Greybox-PIE.png). Restart the editor after changing the asset's standing capsule dimensions so Unreal refreshes the class default used by uncrouch. Rollback checkpoint `741b0dc`. Ready for T012.
