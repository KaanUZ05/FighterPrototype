# Jump cadence adjustment

**Outcome** PASS · UE 5.9.0 build 60738873 · Windows.

`data/combat_rules.json` now sets shared gravity to 2.25, up from 1.0. `Scripts/Editor/CreateFightSharedStats.py` synchronizes the existing `/Game/Fight/Core/DA_SharedFighterStats` through Unreal MCP and records changed properties. The import changed only `gravity_scale`. The existing movement initialization derives launch speed from shared gravity and the 140 cm target apex. Both fighters use the same values.

| Live PIE measurement | Before | After |
|---|---:|---:|
| Mean air time, both fighters | 1.060 s | 0.702 s |
| Mean apex, both fighters | 139.97 cm | 139.99 cm |

Three mirrored standing jumps were sampled at CharacterMovement takeoff and landing through the normal keyboard and gamepad routes. Air time dropped by about 34%. This is a measurement on the local machine.

| Check | Result | Evidence |
|---|---|---|
| Jump and landing parity | PASS | `python Scripts/Editor/RunFightProbe.py JumpCadence --output Saved/Automation/JumpCadenceAfter`. Both fighters landed at their starting elevation and stayed on Y=0. |
| Jump kick and landing recovery | PASS | T024 verified crouching kick, jumping kick and recovery after a late aerial input. |
| Ground movement and arena regression | PASS | `python Scripts/Editor/RunGreyboxGate.py --port 8001 --output Saved/Automation/JumpCadenceAfter/G1` passed 10/10 cycles, including mirrored forward and backward speeds, crouch, jump and bounds. |
| Normal combat parity | PASS | T020 passed all 32 mirrored scenarios against the updated shared asset. |
| Special interactions and round cleanup | PASS | T037 reproduced mirrored same-frame trades, guard outcomes, interruption and round cleanup with the updated shared asset. |
| C++ build | NOT RUN | The existing C++ build executed the updated data asset in Unreal PIE. C++ source did not change. |
| Physical playtest | NOT RUN | Unreal MCP injected input through the local viewport. |

[Before](evidence/JumpCadence-Before.json) · [After](evidence/JumpCadence-After.json). Checkpoint `b371a3f`. Revert the jump-cadence commit to restore the prior source tuning, Data Asset and probe runner.
