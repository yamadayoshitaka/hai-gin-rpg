# DEV2 198 GLB — photoreal-first redesign (2026-12-27)

## Decision
Stop treating "198 exported files" as success. The previous procedural generator uses simple primitives and synthetic textures; neither constitutes evidence of photographic realism. **No automatic approval, registry write, 2D placement, or publication.** Keep old DEV/STAGE/PROD/MAIN/OW untouched.

## Architecture
1. **Source acquisition**: each of 66 candidate IDs must have a traceable, commercially usable CC0/compatible source mesh or high-resolution photo/PBR set; record source URL, author, license, downloaded hashes, and applicable use rights. For vegetation, require coherent stem/branch/leaf topology. For water/terrain, allow physically meaningful authored meshes and PBR sets. A synthetic noise image is not a photoreal source.
2. **Candidate-specific geometry**: terrain/relief/vegetation/water/road/transition/detail have distinct semantic mesh builders; prohibit generic sphere/cube/heightfield as the sole representation for named features (e.g. cave entrance, bridge, riverbank, tree).
3. **Export**: preserve baseColor, normal, roughness and optional ORM using UVs and packed GLB textures. Bake Blender-only procedural shaders to actual images. Keep high-quality master separate from optimized near/mid/far LOD. Shared materials, instancing, compression and mobile triangle/texture budgets.
4. **Evidence**: reopen each exported GLB in a clean Blender scene; render near/mid/far from comparable camera and lighting, not just original .blend. Capture triangle count, texture dimensions, byte size, silhouette and material screenshots.
5. **Review**: visually inspect *all three LOD renders* and compare with source/reference; reject flat materials, toy-like silhouettes, fake geometry, seams and severe LOD popping. Vision model may suggest repair actions but cannot approve. A human/ChatGPT must inspect each revision, maximum five; maintain complete immutable revision history.
6. **Release**: only individually approved candidates enter object registry → 2D map saved as source of truth → integrated/published 3D. Failed candidates stay quarantined.
7. **Parallelism**: seven independent category lanes; within each lane per-candidate work queues and cache reuse. One candidate's failure must not block other independent candidates. Skip verified successful assets by content hash. Fail closed if missing real source, unavailable VLM, or failed GLB reopen.

## Two parallel deliverables
A. **198 GLB quality track**: 66 × near/mid/far. Report generated, inspected, approved and rejected counts independently. Never report "198 done" on export alone.
B. **Walkable photoreal field**: build a minimal terrain/rock/vegetation/road area from approved assets, separately fix 2D save→3D reflection, character movement/camera and Pixel 8a performance. Do not wait for all 198. No unapproved placeholders in the formal published field.

## Acceptance demonstration before scale-up
Select one rock, one tree and one terrain candidate. Produce source manifest + real GLB + reopened GLB render + three LODs + human visual decision + mobile audit. **Only after this succeeds** scale the identical workflow to 66 candidates. This is a feasibility gate, not a reduction of the final scope.

## Current status
This is the redesigned specification, **not** evidence of successful generation. The previous V2 mass-generation workflow was manual-only. Its replacement is restricted to the source-backed representative evidence path; a narrow dev2-objects code push may trigger it, but full mass generation remains prohibited. The existing procedural GLBs and synthetic PBR textures are prototypes, not accepted photoreal assets. Do not trigger the full 198 GLB batch until representative tree, rock and terrain visual and device proof are satisfied.


## 2026-12-27 DEV2 198 実ソース再設計・ローカル実GLB/画像審査
- 旧V1/V2候補・5回履歴は保護。真の写真PBR/実モデルを使う別設計V3_SOURCE_REDESIGNとして7独立系統代表（66枠のうち7枠）を実生成。Blender 4.3.2で近中遠21 GLB、道/草境界/川の修正9 GLB、計30ファイル・40再読込Cycles画像を生成し、全SHA・埋込素材寸法・三角形予算・画像デコード検査を通過。
- 外観のみ大型岩1枠合格水準、6枠保留/不合格。正式承認0、2D配置0、公開0、Pixel 8a実測未確認。残59枠は源素材と固有造形待ち。木原本回収済、旧LODは樹冠欠落のため不可。198全体/歩行フィールドの完成ではない。
- 新規重複workflowを作らず、既存 dev2-phase1-v2-visual-evidence.yml を限定7独立laneの源素材復元・技術リトライ・GLB再読込/レンダー・ハッシュ検証専用へ置換。dev2-objectsの限定path pushで起動、公開/registry書込み禁止、主観品質の自動合格禁止。素材Artifact期限切れ時は該当lane停止（再取得/永続原本が必要）。
- 実作業/目視根拠/LOD集計: `dev2-modules/objects/map-tiles/source-backed-pilot/REVIEW.md`, `qa-result.json`, `scope.json`。詳細: [DEV2-198-PHOTOREAL-REDESIGN.md](DEV2-198-PHOTOREAL-REDESIGN.md)。旧環境変更なし。CIは別途確認。

