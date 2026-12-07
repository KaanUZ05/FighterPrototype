# T024 — Shared crouch and jump normals

**Outcome** PASS · 2026-12-07 · UE 5.9.0 / 60738873

Checkpoint `ef8cb41`. `data/shared_normals.csv` adds two provisional definitions. `Scripts/Editor/CreateFightSharedNormals.py` verified the four existing rows before appending these entries to `/Game/Fight/Core/DA_SharedNormalMoves` through Unreal. Both fighters load the same object. The existing light-kick binding selects by grounded stance: standing LK, crouching cLK, or airborne jLK.

| Move | Level | Startup / active / recovery | Damage |
|---|---|---|---|
| cLK | Low | 6 / 2 / 12 | 28 |
| jLK | Overhead | 8 / 3 / 14 | 42 |

`FightCombatState` validates stance and ends airborne startup or active when the fighter lands, starting the shared recovery duration. Landings during existing recovery preserve the remaining frames. `FighterCharacter` preserves airborne momentum when starting jLK. Releasing down during cLK defers standing until the move ends. `FightContact` anchors attacks using canonical stance dimensions. Airborne fighters use the standing hurtbox size at their current height and cannot guard.

| Check | Result | Evidence |
|---|---|---|
| Win64 Development Editor and smoke | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T024-UBT.log`. `Scripts/Run-SmokeTests.ps1` included stance eligibility and exact landing recovery timing. |
| Greybox PIE | PASS | `Scripts/Editor/VerifyT024.py` verified both routes select the same three kick variants and preserve crouch during cLK. Both late jLKs started on frame 307 and entered grounded recovery by frame 312. The measured Y drift was 0 cm for both fighters. |
| Physical controls | NOT RUN | The integration probe used scripted events in PIE. |

[PIE evidence](evidence/T024-Greybox-PIE.json). Roll back source and the LFS asset to checkpoint `ef8cb41`. Next task T025.
