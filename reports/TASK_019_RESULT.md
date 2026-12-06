# T019 — Damage, stun, knockback and hitstop

**Outcome** PASS · 2026-12-06 · UE 5.9.0 / 60738873

Checkpoint `d8898bc`. `FightGameMode` collects both contacts from the same frame before applying either one. `FighterCharacter` applies the shared move's damage and hitstun, clamps damage to remaining health, and enters a terminal KO at zero. `FighterMovementComponent` sweeps the victim horizontally through the existing stage bounds and plane constraint. Normal contact records exclude KO targets.

`SharedNormalMoves` adds editable common impact settings, currently **24 cm** knockback and **4 ticks** of hitstop, inherited by the existing `/Game/Fight/Core/DA_SharedNormalMoves` asset. `FightCombatClock` uses elapsed 60 Hz ticks to finish hitstop while holding the combat frame, move timers and input expiry. Both fighters' movement ticks are suspended across the render ticks occupied by hitstop. Two impacts on the same frame use the larger hitstop request. The GameMode publishes `OnNormalImpact` after both results are applied, with move instance, frame, slots, damage, resulting health, stun, hitstop and actual swept displacement.

| Check | Result | Evidence |
|---|---|---|
| Win64 Development Editor | PASS | `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`. `Saved/Logs/Phase01-T019-UBT.log`. |
| Clock and existing regression suite | PASS | `Scripts/Run-SmokeTests.ps1` included four stopped ticks without combat-frame advancement, pause preservation, consecutive resumption and simultaneous request handling. |
| Hit response in real PIE | PASS | `Scripts/Editor/VerifyT019.py` checked 30/65/35/70 damage, hitstun, a rejected early stun input, Y=0, mirrored wall stops at ±721.798 cm, a simultaneous trade on frame 322 and a final 5 damage for terminal zero-HP KO. |
| Physical play and impact feel review | NOT RUN | The probe injected input through the Windows viewport. |

[PIE impact trace](evidence/T019-Greybox-PIE.json). No level, animation, or binary asset changes. Knockback and hitstop are provisional greybox tuning. Roll back the T019 commit to checkpoint `d8898bc`. Next task T020.
