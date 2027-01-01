# T039 — Fighter A concept review

**Outcome** PARTIAL · Fighter A production reference is ready for owner approval.

Following approval of the original written brief, built-in ChatGPT ImageGen produced [Hatçı R01](../art/concepts/FighterA/FighterA_Turnaround_R01.png) with full-body front, right profile and rear, a three-quarter view, head detail and material swatches. The owner approved the illustration technique and asked for fighter silhouettes with restrained supernatural abilities. R01 is superseded as a design and was retained as the rendering reference.

The owner selected the two Kırık Eşik fighters and requested that the Yankı Nöbeti designs be retained for later development. [Eşik Kıran R03](../art/concepts/FighterA/FighterA_EsikKiran_Turnaround_R03.png) is the dedicated Fighter A production reference derived from the chosen R02 board.

| Board | Fighter A | Fighter B |
|---|---|---|
| [Kırık Eşik](../art/concepts/Roster/Kirik_Esik_R02.png) | Pressure through the forearms and a dusty impact trace | Small amber fragments and a placed ground seal |
| [Yankı Nöbeti](../art/concepts/Roster/Yanki_Nobeti_R02.png) | Stored impact shown as soft resonance arcs | Air refraction shown as a narrow prism and ground distortion |

| Check | Result | Evidence |
|---|---|---|
| Concept direction | PASS | Owner selected Kırık Eşik R02. |
| Production reference visual review | PASS | R03 has full front, left profile and rear views at a common visual scale and shared ground line. The ivory shoulder plates remain on the anatomical left. The red textile, waist wrap, forearm bindings and boots carry through the three views. The sheet includes a guard pose, face, wrapped palm, sole and material details. |
| Shared combat regression | PASS | Unreal MCP ran T020 on UE 5.9.0 build 60738873 using `python Scripts/Editor/RunFightProbe.py T020 --port 8001 --output Saved/Automation/T039`. All 32 mirrored scenarios passed and PIE stopped. |
| R03 production reference approval | PENDING | The owner approved the R02 roster selection. R03 is presented for its own approval before T040. |
| C++ build and Unreal art import | NOT RUN | This task added source reference art and documentation. No C++, Unreal assets or maps changed. |

**Source** Built-in ChatGPT ImageGen. R03 used the in-project [Kırık Eşik R02 board](../art/concepts/Roster/Kirik_Esik_R02.png) as its design and rendering reference. [Exact R03 prompt](../art/concepts/FighterA/FighterA_Turnaround_R03_Prompt.md). The earlier [R01](../art/concepts/FighterA/FighterA_Turnaround_R01_Prompt.md) and [R02](../art/concepts/Roster/Roster_Alternatives_R02_Prompts.md) prompts remain in the archive. No separately billed API, external image or asset purchase was used. `data/asset_register.csv` records the history and review states.

**Changed files** R03 image and prompt, art register, approved decisions, art bible, task status files and T038/T039 reports. Checkpoint `4cde471`. Revert the R03 review commit to return to that checkpoint. Next task T040 after owner approval of this sheet.
