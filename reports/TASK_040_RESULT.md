# T040 — Fighter B turnaround

**Outcome** PARTIAL · Mühür Bekçisi R03 is ready for owner approval.

The owner approved [Eşik Kıran R03](TASK_039_RESULT.md), the T039 dependency. Fighter B uses the selected [Kırık Eşik R02](../art/concepts/Roster/Kirik_Esik_R02.png) outfit and identity. The approved A sheet supplied the layout, common scale and studio treatment. The [Fighter B production reference](../art/concepts/FighterB/FighterB_MuhurBekcisi_Turnaround_R03.png) contains full-body front, left profile and rear views, a smaller guard pose, face, palm, flat sole and material details.

| Check | Result | Evidence |
|---|---|---|
| Identity, scale and construction | PASS | The front, profile and rear share head and floor guides. The high collar, rear braid, overlapping petrol-green coat, forearm bracers and flat boots tie the views together. The three-notch bronze closure appears in the coat and detail sample. The palm inset matches the exposed hand and bracer. |
| Distinction within the approved style | PASS | The long green panels and braid distinguish B from A's shorter oxide surcoat and single pale shoulder armor. The sheet follows the same modeling-scale guide as A. |
| Shared combat regression | PASS | Win64 UE 5.9.0 build 60738873, `/Game/Fight/Maps/Lvl_FightGreybox` via local Unreal MCP. `python Scripts/Editor/RunFightProbe.py T020 --port 8001 --output Saved/Automation/T040` passed all 32 mirrored cases and stopped PIE. |
| Owner approval of Fighter B R03 | PENDING | Review the production reference linked above. |
| C++ build, Unreal import and rig validation | NOT RUN | The task changes image references, prompts, asset provenance and approval records. The shared movement, hitboxes and normal moves still use the existing assets. |

The built-in ChatGPT ImageGen workflow used the project-generated roster and A reference. A follow-up edit aligned the hand inset with the bracer. [Exact generation and correction prompts](../art/concepts/FighterB/FighterB_Turnaround_R03_Prompt.md). No separately billed API or third-party asset was used. The source and approval state are registered in `data/asset_register.csv`.

**Checkpoint** `6e54192`. Revert the T040 reference commit to restore that state. T041 is the Fighter A production mesh after B's R03 approval.
