# T042 — Mühür Bekçisi production mesh R01

**Outcome** PASS · Imported and technically verified · Owner authorized progression to rigging after Eşik Kıran's side-profile correction · 2027-01-02.

The owner authorized progression from the verified T041 Eşik Kıran mesh. Mühür Bekçisi R01 follows the approved R03 sheet in neutral A-pose. Its tall collar, long split petrol coat, wrapped boots, tapered bracers, four notched bronze clasps and single pulled-back braid distinguish it from the shorter oxide surcoat and shoulder armor on A. The B authoring recipe reuses the proven Blender export and Unreal import work. Both are static production references for the coming skeleton and skinning work.

- [Editable Blender source](../art/meshes/FighterB/MuhurBekcisi_Mesh_R01.blend) · [GLB](../art/meshes/FighterB/MuhurBekcisi_Mesh_R01.glb)
- Asset `/Game/Fight/Characters/B/Meshes/MuhurBekcisi_Mesh_R01/StaticMeshes/SM_MuhurBekcisi_R01`
- [Arena light and gameplay side view](evidence/T042-Unreal-Arena.png) · [Front comparison](evidence/T042-Unreal-FrontPair.png) · [Three-quarter comparison](evidence/T042-Unreal-ThreeQuarter.png)

| Check | Result | Observed evidence |
|---|---|---|
| Fit and appearance | PASS in neutral pose | Blender front, side and rear inspection covered coat clearance, the continuous braid, exposed wrists and sleeves. Unreal compared both figures at unit scale in the same transient greybox. B's face and hair are a simplified 3D interpretation of R03. |
| Scale, origin and orientation | PASS | UE measured A at 181.82 cm and B at 180.69 cm. Both soles are at Z=0. Both static meshes face +X in the authored orientation. |
| Topology and materials | PASS | Blender reported 10,570 quads of 10,590 base-body faces, zero zero-area triangles and zero degenerate UV faces. B has 200,972 triangles in Nanite, 16,791 fallback triangles, one UV channel, 14 material slots and zero simple collision shapes. |
| Import and dependencies | PASS | UE 5.9.0 build 60738873 imported B through Interchange. A fresh Unreal commandlet loaded all 46 packages across A and B, including both meshes, both sets of 14 materials and both sets of eight textures. |
| Gameplay isolation | PASS | Both real fighters still use the same stats, normal data and 38 cm radius × 90 cm half-height capsule. The transient display meshes had collision disabled. The stage camera preview kept the art on the same combat plane. T020 passed all 32 mirrored cases. |
| Owner authorization to proceed | PASS | After the Eşik Kıran R02 side-profile correction, the owner replied “tamam devam edelim” and explicitly requested T043. [Updated A/B comparison](evidence/T041-R02-Unreal-FrontPair.png) |
| C++ build, rig and animated deformation | NOT RUN | Source art, imported content and editor probes were the scope. Skeletal weighting and animated robe and braid clearance remain for the rig task. |

[Blender audit](evidence/T042-Blender.json) · [Unreal import and all 23 B asset paths](evidence/T042-Unreal-Import.json) · [Fresh process load](evidence/T042-Unreal-ColdLoad.json) · [Live PIE trace](evidence/T042-Greybox-PIE.json).

The anatomically fitted female base comes from `GEO-body_female_realistic` in Blender Studio Human Base Meshes v1.3.0 (CC0). The clothes, plates, braid, procedural materials and approved portrait-based color treatment were produced locally for this project. No paid generation or asset purchase was used. [Official base mesh bundle](https://download.blender.org/demo/asset-bundles/human-base-meshes/) · [Blender CC0 project](https://forum.blender.org/t/asset-bundle-base-meshes/21535)

## Reproduce

1. Run `blender -b --factory-startup --python-exit-code 2 --python Scripts/Art/BuildMuhurBekcisi.py -- <human_base_meshes_bundle.blend> --render` with Blender 4.5.9 LTS.
2. With PIE stopped and a clean B mesh destination, send `Scripts/Editor/ImportEsikKiran.py` to the Unreal MCP Python tool with `fighter_slot = 'B'` prepended. Omitting the variable preserves the Fighter A path.
3. Run `python Scripts/Editor/RunFightProbe.py T042 --port 8001 --output reports/evidence` and `python Scripts/Editor/RunFightProbe.py T020 --port 8001 --output Saved/T042`.

The revision adds the two production source files for B, the Blender recipe, shared pipeline adjustments, the 23 listed UE asset packages, preview probe, evidence and task/asset records. Revert the T042 commit to checkpoint `d2c05b8`. The approved rigging inputs are Eşik Kıran R02 and Mühür Bekçisi R01.
