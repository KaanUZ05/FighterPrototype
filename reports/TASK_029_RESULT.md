# T029 — Pause, match result and rematch

**Outcome** PASS · 2026-12-07 · UE 5.9.0 / 60738873

Checkpoint `4dcebfd`. `FightViewportClient` handles Escape in the local match viewport. `FightGameMode` pauses Unreal gameplay, holds combat and round time, and quarantines stale or menu-time inputs until release. `FightHUDWidget` adds the pause and final-score overlays with a Resume or Rematch button. Enter activates the current menu action. Rematch resets the match model, rounds, health, positions, input, move instances, combo, stun, hitstop and HUD cues while retaining both local players, fighters and camera.

| Check | Result | Evidence |
|---|---|---|
| UE Win64 Development Editor and smoke | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`, `Saved/Logs/Phase01-T029-UBT.log`, and `Scripts/Run-SmokeTests.ps1`. |
| Pause and resume in PIE | PASS | `Scripts/Editor/VerifyT029.py` injected Escape and resumed once by Escape and once by the Resume button. Position, round time and combat frame stayed frozen. Held attack and stick input did not carry into play. |
| Terminal result and rematch in PIE | PASS | Fighter A won 2–0 and Fighter B won 2–0 in successive matches. The UMG button and Enter both reopened a 0–0 match with full HP, 99 seconds, count-in and clean input. |
| Physical controls | NOT RUN | The probe exercised the live viewport and UMG action delegates with scripted inputs. |

[PIE data](evidence/T029-Greybox-PIE.json) · [Pause screenshot](evidence/T029-Pause-PIE.png) · [Match result screenshot](evidence/T029-MatchResult-PIE.png). Roll back to checkpoint `4dcebfd`. Next task T030.
