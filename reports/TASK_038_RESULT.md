# T038 — Art Bible and Original Roster Approval

**Outcome** PASS · The owner selected Kırık Eşik R02 · Original draft and regression run 2027-01-01.

The owner initially approved the written Tuz Hattı direction and both briefs. After seeing Fighter A in that costume, the owner asked to retain its drawing technique and shift toward original, lightly fantastical martial fighters. The owner then chose both Kırık Eşik fighters for the prototype and requested retention of Yankı Nöbeti for possible later development. The [art bible](../docs/10_ART_BIBLE.md) records the chosen direction, shared proportions, turnaround requirements and source policy. Mortal Kombat 1, Street Fighter 6 and TEKKEN 8 remain presentation references.

**Environment** Unreal Engine 5.9.0 build 60738873, Windows, loopback Unreal MCP on port 8001. The editor reported `/Game/Fight/Maps/Lvl_FightGreybox`. T037 verified the four provisional special roles through scripted tests. The owner approved those roles alongside the art direction.

| Check | Result | Evidence |
|---|---|---|
| Written art bible | PASS | Checked both fighter briefs, orthographic view specifications, materials, parity constraints, source policy and proposed visual mapping for all four seeded specials. |
| Proposed HUD palette | PASS | Design-level calculated contrast against the proposed panel was 13.44:1 for text, 5.52:1 for A and 7.34:1 for B. Runtime readability remains to be evaluated at implementation. |
| Shared combat regression | PASS | `python Scripts/Editor/RunFightProbe.py T020 --port 8001 --output Saved/Automation/T038` passed all 32 mirrored cases. Recorded in `Saved/Automation/T038/T020-Greybox-PIE.json`. PIE stopped after verification. |
| Windows Editor build and visual QA | NOT RUN | The change is Markdown and task status only. No code, gameplay UI, Unreal asset, map or production art changed. |
| Provisional special roles | PASS | The owner approved the four G4 roles. |
| Revised art direction | PASS | The owner selected Eşik Kıran and Mühür Bekçisi on the Kırık Eşik R02 board. Yankı Nöbeti is archived for future roster development. |

**Changed files** `docs/10_ART_BIBLE.md`, this report, `docs/PROJECT_STATUS.md` and `tasks/TASK_STATUS.csv`.

**Checkpoint** `6355543`. Revert the T038 documentation commit to roll back.

**Next task** T039, Eşik Kıran turnaround. T039 and T040 each require their respective production reference approval before the dependent task. T041 uses the approved Fighter A design.
