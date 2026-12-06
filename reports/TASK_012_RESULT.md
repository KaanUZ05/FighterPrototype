# T012 — G1 greybox playability gate

**Technical outcome** PASS · 2026-12-06

**G1 owner approval** Pending

Checkpoint `5c2370d`. Added the local MCP gate runner `Scripts/Editor/RunGreyboxGate.py` and the restart/facing probe `Scripts/Editor/VerifyT012.py`. The check ran against `/Game/Fight/Maps/Lvl_FightGreybox` in UE 5.9.0 build 60738873. The project editor used a loopback port override because a separate blank editor was already running. No project MCP settings changed.

```powershell
python Scripts/Editor/RunGreyboxGate.py --port 8001 --output reports/evidence
```

| Check | Result | Evidence |
|---|---|---|
| Ten PIE play/stop and player restart cycles | PASS | 10 starts and 10 clean stops. Both controllers were restarted in each cycle, keeping two fighters and one shared camera. Facing flipped correctly during a scripted position swap in each cycle. |
| Input isolation and development dummy | PASS | Cycles 1 and 9 repeated independent keyboard and gamepad navigation, P2 jump/crouch, and the dummy takeover guard. |
| Movement, jump, crouch, walls and pushboxes | PASS | Cycles 2 and 10 repeated mirrored motion, 140 cm jumps, grounded crouch checks, pushbox spacing and the ±722 cm center limits. Both had 0 cm sampled Y drift. |
| Runtime log | PASS | The gate's log segment contained no error, warning, ensure or fatal entries. |
| Development Editor / ThirdPerson baseline | PASS in T011 | Task T012 changed verification scripts and reports only. A separate C++ rebuild was **NOT RUN**. The T011 build and ThirdPerson smoke test passed. Original ThirdPerson and FightShell maps, `DefaultEngine.ini` and the MCP config matched their pre-Phase 01 hashes. |
| Physical devices and two-minute owner playtest | NOT RUN | No XInput gamepad was connected. Software input was routed through the real viewport. The owner's review is pending. |

[Ten-cycle results](evidence/T012-Greybox-Gate.json), [entry screenshot](evidence/T012-Cycle01-PIE.png) and [wall-limit screenshot](evidence/T012-Cycle10-PIE.png). The editor is on `Lvl_FightGreybox` with PIE stopped. For the owner playtest, P1 uses A/D, W and S. P2 uses left stick or D-pad left/right, the bottom face button and D-pad down. The development fallback can be exercised with `Fight.Dummy 1 0.5` before gamepad activity. Restore checkpoint `5c2370d` to remove only the gate tooling and evidence. T013 follows explicit G1 approval.
