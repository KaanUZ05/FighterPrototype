# T037 — G4 Specials Fairness Approval

**Outcome** PASS · Technical run 2027-01-01 · Unreal Engine 5.9.0 / 60738873 · Windows.

**Technical outcome** PASS. **G4 owner approval** The owner approved the four special roles for the prototype after reviewing the T038 direction and the G4 comparison. The numeric configuration remains provisional.

Checkpoint `14bc2a0`. The Unreal MCP probe used the live local match at `/Game/Fight/Maps/Lvl_FightGreybox`. This task adds the G4 probe, runner support, report and status entries. The runner can save replay screenshots alongside regression results, preserving original evidence. No gameplay code, assets, maps or settings changed. The Win64 Development Editor build and eight native smoke passes from T036 cover the tested binary. See `Saved/Logs/Phase01-T036-UBT.log` and `Saved/Automation/FighterPrototype/20270101-212602-14028fd3/index.json`.

| Check | Result | Evidence |
|---|---|---|
| Same-frame attacks | PASS | Lunge Strike and Heavy Kick traded on the same logical frame in both directions. Fighter A received 70 and Fighter B received 85 on each side. |
| Guard interaction | PASS | Standing guard blocked Arc Pulse with zero damage. Crouching guard blocked Delayed Sigil with zero damage. Standing guard against the low Sigil received 95. |
| Interruption and cancel rules | PASS | A Light Punch interrupted the Sigil warning. An attempted special after that confirmed Light Punch did not cancel normal recovery. |
| Round cleanup | PASS | Timeout removed a bolt still in flight. Reset restored both fighters to 1000 HP and cleared special instances, warnings and cooldowns. |
| Mechanic and baseline regression | PASS | T033–T036 passed again on the final binary. T020 passed all 32 mirrored normal and shared baseline scenarios. Replay evidence is under `Saved/Automation/T037`. |
| G3 full match regression | PASS | T030 reproduced the 2–1 result with mirrored guards, combo, pause, equal-health timeout replay, KO and clean rematch. `python Scripts/Editor/RunFightProbe.py T030 --output Saved/Automation/T037`. |
| Physical playtest | NOT RUN | XInput reported all four slots disconnected (1167). The probes drove the real viewport with scripted keyboard and controller input. The G3 physical match remains pending. |

## Provisional comparison for owner review

| Fighter / input | Move | Role | Startup / active / recovery | Damage | Cooldown |
|---|---|---|---:|---:|---:|
| A / O | Lunge Strike | Close space with an interruptible forward strike | 14 / 6 / 24f | 85 | 125f |
| A / P | Arc Pulse | Fast short-range pressure, blockable standing or crouching | 8 / 3 / 21f | 65 | 100f |
| B / left shoulder | Energy Bolt | Mid projectile for controlling space, visible in flight | 18 / 1 / 22f | 75 | 135f |
| B / right trigger | Delayed Sigil | Mark a spot for a delayed low attack, blockable crouching | 36 / 8 / 24f | 95 | 165f |

All frame values use the 60 Hz combat clock. The cooldown starts when the move starts. The one-frame Bolt window launches the projectile, whose flight expires separately.

Run `python Scripts/Editor/RunFightProbe.py T037 --output reports/evidence` to reproduce the interaction matrix. [PIE trace](evidence/T037-Greybox-PIE.json) · [Four special visuals and data](TASK_036_RESULT.md). Revert the T037 commit to return to checkpoint `14bc2a0`. T038 follows owner approval and an explicit task request.
