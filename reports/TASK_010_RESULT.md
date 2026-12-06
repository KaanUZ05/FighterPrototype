# T010 — Player two input routing

**Outcome** PASS · 2026-12-06

Checkpoint `3e92557`. The greybox GameMode creates local player index 1 and assigns FighterB. The split-screen override remains active only in the fight and is restored on exit. `Config/Windows/WindowsEngine.ini` selects the native viewport client. It forwards gamepad buttons and axes to P2 in the two-fighter match and preserves the inherited viewport path elsewhere. The existing keyboard context remains on P1.

Changed `FightGameMode.h/.cpp`, `FightPlayerController.h/.cpp`, and added `FightViewportClient.h/.cpp`. Added `/Game/Fight/Input/IMC_FightGamepad` via `Scripts/Editor/CreateFightGamepadInput.py`. It reuses the three movement actions with left stick or D-pad left/right, bottom face button to jump and D-pad down to crouch. The PIE input probe and `Scripts/Editor/VerifyT010.py` exercise the real viewport routing.

| Check | Result | Evidence |
|---|---|---|
| Development Editor build | PASS | UE 5.9.0. `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T010-UBT.log`. |
| Keyboard and gamepad routing | PASS | Native viewport events moved only the intended pawn. After correcting an initial analog-routing failure, the D-pad, analog axis, jump and crouch all passed. |
| Two local players and one view | PASS | Each slot possessed its own fighter and shared the same camera. PIE stopped cleanly. |
| Development dummy | PASS | `Fight.Dummy 1 0.28` moved only FighterB and stopped. Meaningful gamepad input canceled further dummy commands for the match. The command is excluded from Shipping and Test builds. |
| Physical gamepad | NOT RUN | All four XInput slots returned device disconnected. Input tests used synthetic viewport events. |

[PIE measurements](evidence/T010-Greybox-PIE.json) and [shared view](evidence/T010-Greybox-PIE.png). The dummy is opt-in before gamepad activity. It does not auto-detect an idle controller from the absence of input events. Rollback checkpoint `3e92557`. Ready for T011.
