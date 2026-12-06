# T020 — Normal symmetry automation

**Outcome** PASS · 2026-12-06 · UE 5.9.0 / 60738873

Checkpoint `55e6fed`. `Scripts/Editor/VerifyT020.py` compares both shared asset references and their live values with the repository JSON/CSV. It plays 32 actual viewport fixtures: each normal, both attacker slots, both facing directions, and a hit and whiff one centimeter to either side of the expected boundary. It validates state, phase counters, contact frame, damage, stun, hitstop and facing-normalized knockback. Diagnostics identify the move, slot, facing, scenario and value that drifted.

`Scripts/Editor/RunFightProbe.py` starts one clean PIE session and stops it in a finally block. Reproduce with `python Scripts/Editor/RunFightProbe.py T020 --port 8001 --output Saved/Automation/Phase02` against the live project editor.

| Check | Result | Evidence |
|---|---|---|
| Shared baseline and four normals | PASS | Asset identity, starting HP, nine shared stat fields, attack levels and nine move fields matched the JSON/CSV sources. |
| Numerical symmetry and range | PASS | All 32 PIE fixtures passed. Mirrored results matched on both slots and facings. LP/HP/LK/HK boundary center gaps were 113/128/130/153 cm. |
| Win64 Development Editor and smoke | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE` and `Scripts/Run-SmokeTests.ps1`. `Saved/Logs/Phase01-T020-UBT.log`. |
| Human review | NOT RUN | Owner review of the parity report is pending. |

[PIE symmetry matrix](evidence/T020-Greybox-PIE.json). This task changes only automation and documentation. Roll back the T020 commit to checkpoint `55e6fed`. Next task T021.
