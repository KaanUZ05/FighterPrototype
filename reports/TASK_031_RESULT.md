# T031 — Special data and behavior interface

**Outcome** PASS · UE 5.9.0 / 60738873 · Windows.

Checkpoint `ce31887`. The verified T030 technical regression provides the baseline. The owner’s physical G3 match remains pending.

`FightSpecialMoves.h` defines a two-slot Data Asset, typed behavior selection and tuning for frame windows, cooldown, impact, hitbox dimensions and movement. `FightGameMode` assigns the asset when the fighter receives its slot. Both pawns continue to use one shared stats asset and one shared normals asset.

| Fighter | Unreal asset | Slots |
|---|---|---|
| A | `/Game/Fight/Characters/A/DA_FighterASpecials` | Lunge Strike, Arc Pulse |
| B | `/Game/Fight/Characters/B/DA_FighterBSpecials` | Energy Bolt, Delayed Sigil |

`Scripts/Editor/CreateFightSpecialMoves.py` imports the provisional definitions from `data/special_moves.csv` and verifies existing data on repeated runs. Reproduction uses the local editor MCP Python tool and the committed importer.

| Check | Result | Evidence |
|---|---|---|
| Win64 Development Editor | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`, `Saved/Logs/Phase01-T031-UBT.log`. |
| Asset identity in live greybox PIE | PASS | `python Scripts/Editor/RunFightProbe.py T031 --output reports/evidence`. Distinct two-slot assets, shared stats and normal asset identity, 1000 HP on each pawn. |
| G2 parity regression | PASS | `python Scripts/Editor/RunFightProbe.py T020 --output Saved/Automation/T031` passed all 32 mirrored scenarios. |
| Physical playtest | NOT RUN | T031 checks loaded data. Active input and behavior are subsequent tasks. |

[PIE trace](evidence/T031-Greybox-PIE.json). Revert the T031 commit to return to checkpoint `ce31887`. Next task T032.
