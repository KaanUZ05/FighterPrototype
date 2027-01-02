# T043 — Shared fighter skeleton and retarget

**Outcome** PASS for the technical rig checks on 2027-01-02. Owner animated review remains open for G5. Verified with Blender 4.5.9 LTS and Unreal Engine 5.9.0 build 60738873.

Eşik Kıran R02 and Mühür Bekçisi R01 are bound to one compatible 22-bone hierarchy with separate skin weights. The two skeletal meshes reference the same Unreal Skeleton and use the 14 existing materials for each costume. The editable Blender files keep the garment pieces separate. No game map, gameplay code, physics asset, combat capsule or shared normal data was edited.

## Evidence

| Check | Result | Observed evidence |
|---|---|---|
| Skin weights and bind pose | PASS | Every exported vertex has a normalized weight set. Unreal retained the ground origin, unit root scale, +X facing, and heights of 181.82 cm and 180.69 cm. |
| Shared playback | PASS | Both meshes played the same 60 Hz idle, walk and jump sequences in PIE. Each clip was checked at 13 times. Changes in measured limb segment lengths were below 0.001 cm. |
| A-to-B retarget | PASS | The six named chains resolved and UE's IK Retargeter validation returned no errors or warnings. The batch produced all three B sequences. The largest position difference relative to the shared source was 0.011 cm or less across the measured joints. |
| Root, feet and hands | PASS | Root translation and depth drift were both 0 cm at the sampled times. The idle toe joints stayed at about 4.50 cm above the mesh origin with the soles visibly planted. During the walk the ankle traveled 21.00 cm and the swing toe rose to 9.75 cm. At the jump tuck the toe rose to 11.00 cm and the sampled wrist moved 21.75 cm. |
| Deformation | PASS for these three probes | Visually reviewed side and front views of shoulders, elbows, hips and knees. No severe joint collapse was visible at the captured poses. Fingers keep their modeled shape and the braid follows the head. These short loops are for rig verification. |
| Saved packages | PASS | A fresh Windows Unreal commandlet opened all 12 new packages. Both material sets resolved, the mesh and sequences shared the expected Skeleton, and the retargeter validated. |
| Shared combat regression | PASS | T020 passed all 32 mirrored scenarios through live Unreal MCP. PIE stopped after each scripted check. |
| C++ build and authored attacks | NOT RUN | This task adds rig and diagnostic content. Normal and special animations are later roadmap tasks. |

[Animated Unreal preview](evidence/T043-RigPreview.mp4) · [Idle front](evidence/T043-Unreal-Idle.png) · [Walk side](evidence/T043-Unreal-Walk.png) · [Jump side](evidence/T043-Unreal-Jump.png) · [Jump front](evidence/T043-Unreal-JumpFront.png)

[Blender bone and weight manifest](evidence/T043-Blender.json) · [Unreal import and all 12 asset paths](evidence/T043-Unreal-Import.json) · [PIE measurements](evidence/T043-Greybox-PIE.json) · [Fresh process load](evidence/T043-Unreal-ColdLoad.json) · [T020 regression](evidence/T043-T020-Greybox-PIE.json)

## Files and reproduction

- [Editable A and B rigs and FBX sources](../art/rigs/SharedFighters/) are derived from the approved production meshes documented in T041 and T042. The joint hierarchy and test clips were authored locally for this project. The prior CC0 anatomy provenance continues to apply. No paid generation or acquisition was used.
- Run `blender -b --factory-startup --python-exit-code 2 --python Scripts/Art/BuildSharedFighterRig.py`. The editable files and FBX outputs use centimeter units to avoid a scale of 100 on the imported root.
- Run [ImportSharedFighterRig.py](../Scripts/Editor/ImportSharedFighterRig.py) through Unreal MCP with PIE stopped. The legacy FBX importer converts scene and units, keeps Force Front X Axis disabled, imports the authored normals and samples animations at 60 Hz. The IK Retargeter has a separate pelvis stage, so the spine chain starts at `spine` to preserve vertical hip motion.
- Run `python Scripts/Editor/RunFightProbe.py T043 --port 8001 --output reports/evidence` and `python Scripts/Editor/RunFightProbe.py T020 --port 8001 --output Saved/T043`. The cold-load check used `UnrealEditor-Cmd.exe FighterPrototype.uproject -run=pythonscript -script=<validation script> -NullRHI -unattended -nop4`.

All new Unreal packages are under `/Game/Fight/Characters/Shared/Rig`. The rollback baseline is `755bb72`. Reverting the T043 delivery removes the rig and QA packages and returns to the verified static mesh comparison. The next task is T044, the four shared normal animations.
