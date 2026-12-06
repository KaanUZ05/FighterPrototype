# T015 — Input command buffer

**Outcome** PASS · 2026-12-06 · UE 5.9.0 / 60738873

Checkpoint `8f05cd7`. Each `FighterCharacter` owns a `FightInputBuffer`. `FightPlayerController` records Enhanced Input edges and horizontal intent. `FightGameMode` snapshots both slots on each logical frame using each slot's facing. Holds persist until release. Ordered edges are usable on frames N through N+5 and expire before N+6. New events that arrive between two combat frames receive the same frame number in arrival order.

`SharedFighterStats.h` adds a shared six-frame default, inherited by both fighters through `/Game/Fight/Core/DA_SharedFighterStats`. `CreateFightSharedStats.py` reads `shared_base_stats.input_buffer_frames` from `data/combat_rules.json` when creating the asset. The existing package did not require a resave.

| Check | Result | Evidence |
|---|---|---|
| Win64 Development Editor | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T015-UBT.log`. |
| Exact expiry, order, held state, facing flip | PASS | `FightInputBufferTest.cpp` under `Scripts/Run-SmokeTests.ps1`. |
| Live per-slot commands | PASS | `Scripts/Editor/VerifyT015.py` drove the keyboard and gamepad viewport routes independently, observed ordered press and release, and verified mirrored forward input and release to neutral. |
| Shared-data and baseline regression | PASS | Both slots retained shared normal and base-stat asset identity. ThirdPerson and clock automation passed. |

[PIE trace](evidence/T015-Greybox-PIE.json). Physical controller and attack-before-recovery review **NOT RUN** at this checkpoint. Normal activation is scheduled for T017. Rollback checkpoint `8f05cd7`. Next task T016.
