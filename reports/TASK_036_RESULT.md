# T036 — Four specials and balance seed

**Outcome** PASS · Unreal Engine 5.9.0 / 60738873 · Windows. Checkpoint `2d4eab7`.

The existing A and B special Data Assets still use the provisional values from `data/special_moves.csv`. `FightSpecialMoves.h` and `FighterCharacter` validate definitions before execution. `FightGameMode` and `FightViewportClient` draw a directional cyan lunge, green burst, violet bolt outline and amber area outline with a dashed warning. The shapes follow the frame-driven hitboxes. Special contacts now display their own move names in the combat overlay. No maps or Unreal assets changed.

| Setup | Active | Recovery | Cooldown from start | Damage | Role |
|---|---:|---:|---:|---:|---|
| A1 Lunge Strike, 14f | 6f | 24f | 125f | 85 | Approach with bounded forward motion |
| A2 Arc Pulse, 8f | 3f | 21f | 100f | 65 | Fast close-range pressure |
| B1 Energy Bolt, 18f | 1f launch | 22f | 135f | 75 | Slow mid projectile, 150f maximum lifetime |
| B2 Delayed Sigil, 36f | 8f | 24f | 165f | 95 | Telegraph a placed low hit |

**Build and native regression** PASS. `Build.bat FighterPrototypeEditor Win64 Development -Project=<project> -WaitMutex -NoHotReloadFromIDE`, `Saved/Logs/Phase01-T036-UBT.log`. Eight smoke tests passed without warnings under `Saved/Automation/FighterPrototype/20270101-212602-14028fd3`.

**Live greybox PIE** PASS. `python Scripts/Editor/RunFightProbe.py T036 --output reports/evidence`. All entries matched their CSV values. The probe activated both A slots via keyboard and both B slots via gamepad routes and confirmed the damage, active window or launch, recovery and cooldown. Both fighters still referenced the same stats and normal assets. Physical controller play and balance acceptance are **NOT RUN**.

[PIE trace](evidence/T036-Greybox-PIE.json) · [Lunge Strike](evidence/T036-LungeStrike-PIE.png) · [Arc Pulse](evidence/T036-ArcPulse-PIE.png) · [Energy Bolt](evidence/T036-EnergyBolt-PIE.png) · [Delayed Sigil](evidence/T036-DelayedSigil-PIE.png). Revert the T036 commit to return to checkpoint `2d4eab7`. Next task T037.
