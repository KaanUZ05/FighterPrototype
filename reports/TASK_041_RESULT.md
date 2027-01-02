# T041 — Eşik Kıran production mesh R01

**Outcome** PASS · Imported and technically verified · Owner authorized progression to T042 · 2027-01-02.

The owner approved both R03 concept sheets, including T040's Mühür Bekçisi reference. T041 used the approved Eşik Kıran sheet to model the neutral A-pose version. The editable Blender source separates the underbody, clothes, wraps, boots, ceramic shoulder plates and hair. The GLB carries triangulated geometry, UVs, explicit tangents and eight packed color textures. Blender 4.5.9 LTS ran locally. The live Blender MCP was unavailable, so the Blender background executable built and reviewed the source.

- [Editable Blender source](../art/meshes/FighterA/EsikKiran_Mesh_R01.blend) and [GLB interchange](../art/meshes/FighterA/EsikKiran_Mesh_R01.glb)
- Unreal Engine 5.9.0 build 60738873 Static Mesh `/Game/Fight/Characters/A/Meshes/EsikKiran_Mesh_R01/StaticMeshes/SM_EsikKiran_R01`
- [Unreal front](evidence/T041-Unreal-Front.png) · [side](evidence/T041-Unreal-Side.png) · [rear](evidence/T041-Unreal-Rear.png)

| Check | Result | Observed evidence |
|---|---|---|
| Topology and UVs | PASS | Blender reported 10,570 quads across 10,590 base-body faces. The editable build had no zero-area geometric triangles in its audited parts. The export had zero degenerate UV faces after repairing rim and binding UVs. |
| Scale, origin and facing | PASS | At unit scale, Unreal measured 41.88 × 93.53 × 181.82 cm. The sole was at Z=0 and the +X camera showed the front. |
| Saved import and dependencies | PASS | UE saved one Static Mesh, 14 Material Instance Constants and eight Texture2D packages. A separate Unreal commandlet process loaded all 23 packages and all 14 mesh material slots from disk. The full mesh has 178,208 Nanite triangles, 17,150 fallback triangles, one UV channel and zero simple collision primitives. |
| Unreal appearance | PASS in neutral pose | Three separate camera views checked the exposed elbows, trouser knees, sole height and asymmetric shoulder. The mesh uses the costume and silhouette of R03 with a simpler face and hair treatment. |
| Shared baselines | PASS | T020 passed all 32 mirrored normal and movement-baseline cases through Unreal MCP after asset import. The art was inspected only in a transient copy of `/Game/Fight/Maps/Lvl_FightGreybox`. |
| Deformation and C++ build | NOT RUN | Skin weights, animation and gameplay visuals belong to later integration tasks. This task changed no C++, game map or shared combat asset. |
| Owner authorization to proceed | PASS | After the three Unreal views were presented, the owner replied “geç”, authorizing T042. |

The first GLB import exposed an axis mismatch and an Unreal tangent rebuild warning. The source now exports the +X authoring direction, non-degenerate UVs and an orthogonal tangent basis. Unreal still reported non-blocking near-zero tangent and binormal warnings on its build. The saved import retains the authored tangent data. The three visual checks showed no blocking issue. Retest shading after rigging and deformation. See the [Blender audit](evidence/T041-Blender.json), [import manifest and every Unreal asset path](evidence/T041-Unreal-Import.json), [cold-load record](evidence/T041-Unreal-ColdLoad.json) and [live PIE trace](evidence/T041-Greybox-PIE.json).

The anatomy is derived from the free CC0 Blender Studio Human Base Meshes bundle v1.3.0. Its authoring starting object is `GEO-body_male_realistic`. The approved [R03 reference](../art/concepts/FighterA/FighterA_EsikKiran_Turnaround_R03.png), project-authored costume geometry and project-generated materials supply the original fighter identity. No paid service or asset purchase was used. [Official base mesh download](https://download.blender.org/demo/asset-bundles/human-base-meshes/) · [Blender asset authorship and CC0 project](https://forum.blender.org/t/asset-bundle-base-meshes/21535)

## Reproduce

1. Build the original files in Blender 4.5.9 with `blender -b --factory-startup --python-exit-code 2 --python Scripts/Art/BuildEsikKiran.py -- <human_base_meshes_bundle.blend> --render`. The input digest is recorded in `T041-Blender.json`.
2. Execute `Scripts/Editor/ImportEsikKiran.py` through Unreal MCP with PIE stopped and a clean destination. Use the imported asset listed above for review.
3. Run `python Scripts/Editor/RunFightProbe.py T041 --port 8001 --output reports/evidence` for the transient camera test. Run `python Scripts/Editor/RunFightProbe.py T020 --port 8001 --output Saved/T041` for game parity.

The revision adds the two authored mesh files, build recipe, importer, preview probe, 23 listed UE assets, review evidence and task/asset records. Checkpoint `cf2d2b9`. Reverting the T041 revision returns to the pre-model tree. Next task T042.
