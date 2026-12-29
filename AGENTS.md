# Repository agent instructions — 灰銀のレゾナンス

## Hair / wig production (mandatory)

When a task involves **creating, modifying, refitting, exporting, or deploying a character wig/hair model**, read and follow [docs/wig-production-standard-v1.md](docs/wig-production-standard-v1.md) **before** editing source, GLB assets, or the wig studio.

Mandatory workflow: **G0 reference/head measurement → G1 silhouette & topology → G2 strands/materials → G3 fitting & collisions → G4 GLB/mobile validation → G5 multi-angle visual acceptance.**

Hard rules:
- Measure the **actual current head mesh** (e.g. female v121); never substitute a generic ellipsoid or scale styles by the whole hair bounding box.
- Preserve the independent detachable wig, eyebrows, underlying face/head model, source UVs and hair texture quality.
- Do not declare a successful model solely because tests/build/deploy pass. Provide front, left, right, rear, and crown views and a working device-preview route for user evaluation.
- No simple random primitive/plane assembly in lieu of authored clump geometry. Use Blender curves/geometry and mesh-based hair clumps; add Hair Cards only where appropriate.
- Fit bob, long and ponytail separately; inspect scalp visibility, forehead/hairline, crown, ears, neck and shoulder interference.
- Record work status against gates G0–G5. If tooling, a reference GLB, Blender execution, or render/visual assessment is unavailable, report the gap and do not claim final appearance approval.
- Do not break existing deployed workflows. Only claim a merge/deploy when confirmed.

Existing project references: `src/wig-glb-fit-v1.js`, `src/v121-anatomical-hair-cap.js`, `scripts/audit-wig-glb.py`, `docs/wig-cc0-source.md`, `wig-studio.html`.

These instructions are mandatory for future AI-assisted hair/wig tasks but do not imply that automated CI can judge artistic appearance; **visual signoff remains a human decision**.

## Character source sheets / continuation (mandatory)

For face/hair source-sheet tasks, including short continuation requests such as 「次」「続き」「引き継いで」 and character switches, first read the current production branch `garan-face-batch-p529` (or its explicitly designated successor), not merely this default branch. Read `tools/face-reconstruction/SKILL.md`, `IMAGE_TEMPLATE.md`, `P529_CHARACTER_BATCH.md`, `P532_DUAL_REFERENCE.md`, `P533_FREE_SUPERRES.md`, and `templates/three-sheet-v1/manifest.json` under that directory before generating anything. Follow the current 60-slot manifest (bald 16, hair 20, assy 24) for P529-series tasks. Check the actual current inventory/registry and the latest request pack. Read the bundled manuals and record their SHA256; never claim an unread manual or unattached image was used.

Use the actual corresponding Lucia layout reference A and target identity B as image inputs; replace only the person, preserve layout, and produce exactly one requested source-sheet type. Never ask the image generator to make a progress report, explanatory poster or unrelated character. Report candidate/registered/remaining counts separately in text. If references cannot be obtained or attached, report the blocker and do not approve/register the candidate. Keep accepted slots, regenerate only missing/failed ones, preserve original files and verify native resolution, then use P533 for working 4K processing. Do not claim an image candidate is a registered asset or a finished 3D model. No paid API or schedule activation without explicit approval.

## Deployment routing (mandatory, 2026-12-11)
Game main publication (`publish-pages.yml`) is manual-only. Face regression viewer, full-body action, equipment and battle simulator changes on main must use `publish-studio.yml` automatically; do not start the game build or Cloudflare. The studio delta must restore the verified live Pages artifact and preserve every non-studio byte. Same Pages URL/origin is retained until a separately configured site exists; do not claim a physically separate host or delete working entry points. Never bypass the studio QA or claim deployment before public-byte verification.

## RPG DEV continuation gate (mandatory, 2026-12-19)
For RPGゲーム①, including 「つ」「次」「引き継いで」, read this file on dev and [docs/INDEX.md](docs/INDEX.md) directly from GitHub, not Pages, before editing. Read the latest daily handover and existing requirement/basic/detailed design originals. If any original is unresolved, locate it through prior chat and Git history; do not invent paths, replace originals, or edit game/deployment source until resolved. Documentation discovery and repair are permitted. DEV only; never change MAIN/STAGE/PROD. Existing main-hosted publication infrastructure is not permission to promote or edit main. Verify formal publication route against original specifications and successful runs; do not create a competing route. Instant mode; bundle small steps where feasible. Record verified results, blockers, next step and commit/run IDs in dated handover. Never claim unverified publication or tests. This section governs RPG DEV tasks over unrelated character/main routing above.


## RPG DEV：設計先行・実装検証・承認ルール（2026-12-19）
変更前に最新要件・基本設計・詳細設計・既存実装を照合し、変更内容を詳細設計書へ先書きする。設計状態は承認待ちとし、実装後の回帰検査・DEV公開・必要な実機検証が成功した証跡を記録してユーザー承認を得る。成功前に承認済みとしない。失敗時は設計と実装の差異を記録し修正する。マップ変更は2D論理配置を正本とし、既存登録ASSYを優先、不足資産のみ原画から共通逆算生成・登録・自動最適化し、配置データ更新と共通3D変換・保存を行う。専用ランタイム生成の重複実装は禁止。DEV限定、MAIN・STAGE・PROD変更禁止。


## RPG DEV2 マップ・アクション・物理の設計遵守（2026-12-30、必須）
DEV2の短い継続指示（「つ」「次」「なるべく一気に」等）も対象。開発dev2-objects→統合dev2→既存公開repoのみ。最初に該当ブランチの [現行詳細設計](docs/design/DETAIL-DESIGN.md) 先頭D2-01〜07、[CHECKPOINT](docs/design/CHECKPOINT.md)、[引継ぎ](docs/design/DEV2-CURRENT-HANDOFF.md) を直接取得し、最新GitHub実装・CIと突合する。実装前に変更がどの設計ID・データ正本・既存画面・受入検査に対応するかを記録する。2D保存正本・共通三層・既存アクション管理の再生導線・実GLB/人物割当を無断変更しない。別画面・別公開・独立正本による回避禁止。T01–T05優先受入まで道路/植林の本線復帰禁止、並行人物造形・旧環境は保護。CI成功だけで完了扱いせず、設計準拠QA/公開SHA/実画面/正式承認を明示し、失敗原因をCHECKPOINTへ反映。未確認は未確認と報告する。


## DEV2次期フェーズ：デイン／設計確認と差分CI（必須）
作業開始時に `docs/design/DETAIL-DESIGN.md` → `docs/design/CHECKPOINT.md` → `docs/design/DEV2-CURRENT-HANDOFF.md` →基本設計・正本・既存コードを直接取得。変更対象の設計ID・依存・既存マスタを確認するまで実装禁止。次期デインは既存マネキン/顔回帰/アクション管理を再利用し、共通基盤と個体差分を分離。CIは差分＋依存範囲を優先し、独立した重い検査のみ省略する。設計整合性と公開時の最小実ブラウザ検査・SHA照合は省略しない。詳細は [現行引継ぎ](docs/design/DEV2-CURRENT-HANDOFF.md)。
