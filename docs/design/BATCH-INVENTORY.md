# DEV2 バッチ構成棚卸し（2026-12-27）

対象: `0a7b6b529794535b5ebeda350c8ac7f23fc25abd` / dev2-all-assets-parallel-20261227。GitHubの `.github/workflows/dev2*.yml` 全77ファイルの本文を取得して静的調査。旧ラインは対象外。

| 項目 | 件数 |
|---|---:|
| DEV2ワークフロー | 77 |
| Blenderへの言及 | 29 |
| 共通Blender setup action使用 | 12 |
| Blender言及かつ共通setup未使用・APT記述あり | 13 |
| matrix記述 | 12 |
| 成果物アップロード記述 | 49 |
| dev2-objects宛固定push記述 | 14 |

**注意**: 文字列による構造上の候補検出であり、全ワークフローの実行成功・安全性や実画像品質を保証しない。Blender言及だけの検査ワークフローも含む。固定pushは意図的な本線専用処理の場合があるため一律変更しない。研究ブランチから本線に書き込まないことを個別に確認する。

## 整理方針
1. 生成・品質・登録・2D保存・全体最適化・統合/公開を別責務にし、生成側から承認を付けない。
2. 造形・PBR/出典・LOD・実画像・動作/音源・性能を検証し、品質ゲートを緩めない。最大5回、各回の実画像とSHAを履歴保持。
3. 今回実装済み: parallel natureの動的レシピmatrix（最大12）、26件・6カテゴリの監査充足、候補対象の共通判定、共通Blender準備、universal品質の成果物完全性。
4. 優先残件: 旧 `dev2-nature-rebuild.yml` と新parallel generationの実行責務重複（正式統合前に単一入口へ移行）、水系のCC0素材取得障害、Blender/APT重複、固定pushのブランチガード監査。
5. 個別品質改善と統合基盤を分離する。優先度: 自然・植生→建造物/フィールド小物→人物・骨格/モーション・音声。既存承認品を上書きしない。

## 全ワークフロー（静的フラグ）
共通=共通Blender setup action、APT=apt-get記述、matrix=並列matrix定義、artifact=upload-artifact、固定push=dev2-objectsへの固定git push記述、write=contents:write。○は検出・—は未検出。

| ワークフロー | Blender言及 | 共通 | APT | matrix | artifact | 固定push | write |
|---|---|---|---|---|---|---|---|
| `dev2-action-test.yml` | — | — | — | — | — | — | — |
| `dev2-blender-fallback-contract.yml` | ○ | — | — | — | — | — | — |
| `dev2-branching-trees.yml` | ○ | ○ | ○ | — | ○ | — | — |
| `dev2-chair-image-review.yml` | — | — | — | — | ○ | — | — |
| `dev2-character-motion-diagnostic.yml` | ○ | — | ○ | — | ○ | — | — |
| `dev2-engine-bundle-sync.yml` | — | — | — | — | — | ○ | ○ |
| `dev2-envelope-candidate.yml` | ○ | — | ○ | — | ○ | — | — |
| `dev2-envelope-review-import.yml` | — | — | — | — | — | ○ | ○ |
| `dev2-environment-action-audio.yml` | — | — | — | — | ○ | — | — |
| `dev2-face-fit.yml` | — | — | — | — | ○ | — | — |
| `dev2-fallen-leaf-source-preflight.yml` | — | — | — | — | ○ | — | — |
| `dev2-field-blender-visual-review.yml` | ○ | — | ○ | — | ○ | — | — |
| `dev2-field-prop-candidates.yml` | — | — | — | — | ○ | — | — |
| `dev2-foliage007-prototype.yml` | ○ | — | ○ | — | ○ | — | — |
| `dev2-forestfloor-existing-fifth-verify.yml` | — | — | — | — | ○ | — | — |
| `dev2-forestfloor-leafset-final.yml` | ○ | ○ | — | — | ○ | — | — |
| `dev2-full-engine.yml` | — | — | — | — | ○ | — | ○ |
| `dev2-glb-structure-tests.yml` | ○ | — | — | — | — | — | — |
| `dev2-guardrail-candidate-review.yml` | ○ | ○ | — | — | ○ | — | — |
| `dev2-image-recognition.yml` | ○ | — | ○ | — | ○ | — | — |
| `dev2-import-recognition.yml` | — | — | — | — | — | ○ | ○ |
| `dev2-integrate.yml` | — | — | — | — | — | — | ○ |
| `dev2-legacy-publication-audit.yml` | — | — | — | — | — | — | — |
| `dev2-map-preview-build.yml` | — | — | — | — | — | ○ | ○ |
| `dev2-map-smoke.yml` | — | — | — | — | ○ | ○ | ○ |
| `dev2-meadow-geometry-review.yml` | ○ | ○ | — | — | ○ | — | — |
| `dev2-motion-audio-logic.yml` | — | — | — | — | ○ | — | — |
| `dev2-nature-evidence-inventory.yml` | — | — | — | ○ | ○ | — | — |
| `dev2-nature-rebuild.yml` | ○ | — | ○ | — | ○ | ○ | ○ |
| `dev2-nature-review-queue.yml` | — | — | — | — | ○ | — | — |
| `dev2-object-approval.yml` | — | — | — | — | — | ○ | ○ |
| `dev2-object-generate.yml` | ○ | — | — | — | ○ | ○ | ○ |
| `dev2-object-graph-audit.yml` | — | — | — | — | ○ | — | — |
| `dev2-object-master.yml` | — | — | — | — | — | — | — |
| `dev2-object-registration.yml` | ○ | — | ○ | — | ○ | — | — |
| `dev2-ocean-candidate-review.yml` | ○ | ○ | — | — | ○ | — | — |
| `dev2-parallel-asset-regression.yml` | — | — | — | ○ | ○ | — | — |
| `dev2-parallel-nature-generation.yml` | ○ | ○ | — | ○ | ○ | — | ○ |
| `dev2-person-candidate-sync.yml` | — | — | — | — | — | ○ | ○ |
| `dev2-person-correction-smoke.yml` | ○ | — | ○ | — | ○ | — | — |
| `dev2-photo-pbr-import.yml` | — | — | — | — | — | ○ | ○ |
| `dev2-photo-source-inspection.yml` | — | — | — | — | ○ | — | — |
| `dev2-pipeline-contract-preflight.yml` | — | — | — | — | ○ | — | — |
| `dev2-promote-tree-artifact.yml` | — | — | — | — | — | ○ | ○ |
| `dev2-reference-intake.yml` | — | — | ○ | — | — | ○ | ○ |
| `dev2-reference-smoke.yml` | ○ | — | ○ | — | ○ | ○ | ○ |
| `dev2-registration-image-input.yml` | — | — | — | — | — | — | — |
| `dev2-registration-input-check.yml` | — | — | — | — | — | — | — |
| `dev2-registration-persistence-check.yml` | — | — | — | — | — | — | — |
| `dev2-registration-reg02.yml` | ○ | — | ○ | — | ○ | — | — |
| `dev2-registration-reg03.yml` | — | — | — | — | ○ | — | — |
| `dev2-registration-reg04.yml` | — | — | — | — | — | — | — |
| `dev2-registration-reg05.yml` | — | — | — | — | — | — | — |
| `dev2-registration-reg06.yml` | — | — | — | — | — | — | — |
| `dev2-registration-reg07.yml` | — | — | — | — | — | — | — |
| `dev2-registration-render.yml` | ○ | — | ○ | — | ○ | — | — |
| `dev2-registration-semantic.yml` | — | — | — | — | — | — | — |
| `dev2-registration-validate.yml` | — | — | — | — | ○ | — | — |
| `dev2-resume.yml` | — | — | ○ | — | ○ | — | — |
| `dev2-runtime-check.yml` | ○ | — | — | — | ○ | — | — |
| `dev2-scan-resume-contract.yml` | — | — | — | — | — | — | — |
| `dev2-scan-review-pack.yml` | — | — | — | ○ | ○ | — | — |
| `dev2-scan-shards.yml` | ○ | ○ | — | ○ | ○ | — | — |
| `dev2-scan-source.yml` | ○ | ○ | — | ○ | ○ | — | — |
| `dev2-spatial-island-tests.yml` | — | — | — | — | — | — | — |
| `dev2-structural-water-redesign.yml` | ○ | — | ○ | — | ○ | — | — |
| `dev2-table-glb-inspect.yml` | — | — | — | — | — | — | — |
| `dev2-tree-master-http-regression.yml` | — | — | — | — | — | — | — |
| `dev2-tree-master-viewer-qa.yml` | — | — | — | — | — | — | — |
| `dev2-triposr.yml` | — | — | ○ | — | ○ | — | — |
| `dev2-two-pass-photoreal.yml` | ○ | ○ | — | ○ | ○ | — | — |
| `dev2-unified.yml` | ○ | — | ○ | — | ○ | — | — |
| `dev2-universal-quality.yml` | ○ | ○ | — | ○ | ○ | — | — |
| `dev2-vegetation-canopy-audit.yml` | — | — | — | ○ | ○ | — | — |
| `dev2-vegetation-spatial-lod.yml` | ○ | ○ | — | ○ | ○ | — | — |
| `dev2-volumetric-trees.yml` | ○ | ○ | — | ○ | ○ | ○ | ○ |
| `dev2-world-source-discovery.yml` | — | — | — | ○ | ○ | — | — |

## 実行時点の検証
- 8d6f2348 Run 51970721287: 7監査ジョブ success。Run 51970721215: 保留5グループは正常、登録処理は旧Node静的テスト1件の不一致でfailure。
- 0a7b6b52: 修正後ローカルPython 23/23・Node 41/41、Blender 4.3.2合成形状テスト成功。Run 51971521301 7監査ジョブsuccess。
- Run 51971521235: plan/geometry-smoke success、11の独立生成ジョブ in_progress。8上限品は対象外。実GLB生成完了、視覚合格、正式配置、公開は未確認。

### 2026-12-27 実行・整理追記
- Run 51971521235: 11生成中9成功、崖・泥はCC0取得timeout。9件未承認登録、実画像42枚（14件）確認・不合格理由記録。視覚合格0。次計画10対象、8上限、1氷の設計保留。
- 旧nature再構築はparallel workflow_callだけに委譲する手動互換入口へ整理。上の77件の表は棚卸し時点のスナップショット。新parallel素材取得・キャッシュ先行、原典検証、失敗区分、5画像・出典証跡を共通化。水系構造研究に共通setup適用。全77の改修完了ではない。
- ローカルPython 28/28、Node 41/41、Blender合成形状検証成功。新CI・実レンダリング・公開未確認。
