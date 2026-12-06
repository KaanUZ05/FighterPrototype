# T013 — Shared normal move data

**Outcome** PASS · 2026-12-06

Checkpoint `afe4325`. Added the native move record in `SharedNormalMoves.h` and a shared reference in `FighterCharacter.h/.cpp`. `Scripts/Editor/CreateFightSharedNormals.py` imported LP, HP, LK and HK from `data/shared_normals.csv` into `/Game/Fight/Core/DA_SharedNormalMoves`. Frame data and combat values are editable in the asset inspector.

| Check | Result | Evidence |
|---|---|---|
| UE 5.9.0 Development Editor build | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T013-UBT.log`. |
| Asset parity and CSV import | PASS | Both live PIE fighters reference the same asset. All four CSV rows matched the imported numeric values, levels and notes. A temporary memory-only change was observed through both fighters and restored. |
| G1 reference regression | PASS | Both fighters retained the same locomotion asset and 1000 starting HP. |

[PIE evidence](evidence/T013-Greybox-PIE.json). The owner requested progression into Phase 02. Physical G1 playtest remains **NOT RUN**. Restore the checkpoint to roll back this task. Next is T014.
