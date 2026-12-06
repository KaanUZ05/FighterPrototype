# T021 — Combat gym display and G2

**Technical outcome** PASS · 2026-12-06 · UE 5.9.0 / 60738873

**G2 owner approval** Pending. A two-minute owner playtest with the boxes enabled is **NOT RUN**.

Checkpoint `71142e0`. `FightViewportClient.cpp` projects the existing X–Z combat geometry on the shared camera and compensates for the viewport canvas DPI scale. The overlay shows red active attack rectangles, cyan hurtboxes and green pushbox capsules. `FightGameMode.h/.cpp` gathers boxes and shows the combat frame, pause and hitstop, input directions and held commands, both states and HP, the current move and its phase frame, and the latest impact for each fighter. `FighterCharacter.h/.cpp` exposes the existing collision capsule and held commands for this display. The overlay starts disabled. `Fight.CombatDebug 1` enables it and `Fight.CombatDebug 0` disables it. The command and drawing are confined to development builds.

| Check | Result | Evidence |
|---|---|---|
| Win64 Development Editor | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. An initial build found the cyan color constant missing in UE 5.9. The corrected build used explicit color channels. `Saved/Logs/Phase01-T021-UBT.log`. |
| Overlay geometry and no gameplay effect | PASS | `Scripts/Editor/VerifyT021.py` through Unreal MCP. Startup/recovery showed four boxes and active showed five with one attacking fighter. Aligned boxes appeared at 125% Windows scaling and disappeared on the same paused frame, 152. Repeating HP with the overlay off produced identical damage, stun, hitstop and displacement. Reproduce with `python Scripts/Editor/RunFightProbe.py T021 --port 8001 --output reports/evidence`. |
| G2 automation and G1 regression | PASS | `Scripts/Run-SmokeTests.ps1` passed 6 tests. `RunFightProbe.py T020` passed all 32 normal parity scenarios and `RunGreyboxGate.py` passed 10/10 G1 greybox PIE cycles with zero logged errors or warnings in the gate window. Logs and probe results are under `Saved/Automation/FighterPrototype/20261206-230614-228c9e29` and `Saved/Automation/G2`. |
| Owner approval and physical-input playtest | NOT RUN | The integration probes used scripted events through the real viewport. Owner sign-off remains pending. |

[PIE trace](evidence/T021-Greybox-PIE.json) · [Overlay on](evidence/T021-BoxesOn-PIE.png) · [Overlay off](evidence/T021-BoxesOff-PIE.png). Roll back the T021 commit to checkpoint `71142e0`. Next task T022 follows owner approval of G2.
