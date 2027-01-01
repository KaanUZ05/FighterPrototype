# T038 — Art Bible and Original Roster Approval

**Outcome** BLOCKED on owner approval · 2027-01-01.

The written [art bible](../docs/10_ART_BIBLE.md) is ready for review. It proposes the Tuz Hattı setting, two original costume briefs, a color and material palette, lighting and HUD direction, shared proportion guides, turnaround requirements and asset provenance rules. Mortal Kombat 1, Street Fighter 6 and TEKKEN 8 are linked as presentation references. No third-party media was added.

**Environment** Unreal Engine 5.9.0 build 60738873, Windows, loopback Unreal MCP on port 8001. The editor reported `/Game/Fight/Maps/Lvl_FightGreybox`. T037 verified the four provisional special roles through scripted tests. G4 artistic and mechanical approval remains pending.

| Check | Result | Evidence |
|---|---|---|
| Written art bible | PASS | Checked both fighter briefs, orthographic view specifications, materials, parity constraints, source policy and proposed visual mapping for all four seeded specials. |
| Proposed HUD palette | PASS | Design-level calculated contrast against the proposed panel was 13.44:1 for text, 5.52:1 for A and 7.34:1 for B. Runtime readability remains to be evaluated at implementation. |
| Shared combat regression | PASS | `python Scripts/Editor/RunFightProbe.py T020 --port 8001 --output Saved/Automation/T038` passed all 32 mirrored cases. Recorded in `Saved/Automation/T038/T020-Greybox-PIE.json`. PIE stopped after verification. |
| Windows Editor build and visual QA | NOT RUN | The change is Markdown and task status only. No code, gameplay UI, Unreal asset, map or production art changed. |
| Art direction and roster approval | NOT RUN | The owner needs to approve or revise the world direction and both briefs. The special roles also need owner approval before art production. |

**Changed files** `docs/10_ART_BIBLE.md`, this report, `docs/PROJECT_STATUS.md` and `tasks/TASK_STATUS.csv`.

**Checkpoint** `6355543`. Revert the T038 documentation commit to roll back.

**Next task** T039 after written approval of the art bible and G4 roles. T039 and T040 each require concept approval before their dependent task. T041 depends on the approved turnarounds and uses the approved Fighter A design.
