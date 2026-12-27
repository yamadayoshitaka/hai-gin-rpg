# DEV2 2026-12-27 写真素材再回収・隔離審査

**全候補不合格・正式配置/公開禁止。** 既存DEV2レジストリ、2D正本、原本は変更しない。

| 対象 | LOD三角形 near/mid/far | 判定 |
|---|---:|---|
| 氷 | 8192 / 2048 / 512 | 最終回帰不合格・停止（水面風、氷の立体感不足） |
| 低木 | 10752 / 2928 / 1248 | 不合格（葉量・樹冠密度、人工的な枝形状） |
| ガードレール | 2244 / 1252 / 356 | 不合格（接地、UV/材質、遠景3.04MB） |

12枚は生成した9 GLBをBlenderで再インポートした実レンダリング。以下は原寸から縮小したコンタクトシート。診断地面は2D正本の地形ではない。

- [氷](ice-contact.jpg)
- [低木](vegetation-contact.jpg)
- [ガードレール](guardrail-contact.jpg)
- [review-summary.json](review-summary.json) — SHA-256、GLB構造・埋込寸法・判定・残留課題
- [source-evidence.json](source-evidence.json) — 回収した実素材の由来・SHA-256

## 保管と再実行禁止

原データ（9 GLB・12画像・回収使用素材）はプロジェクトLibraryの未承認専用チェックポイント `SILVER_REIGN_DEV2_20261227_UNAPPROVED_GLB_QA.zip`（27,811,814 bytes、SHA256 d4979b8b43cce11f41ce77df0a6468aa0b243bcd1cc4d4d0d8454a745fa8e644、ZIP CRC全件検査済み）。ランタイム／統合に含めない。

本ディレクトリの生成器と回収器は実行時ソースのスナップショットであって、正式生成パイプラインへの導入ではない。回帰上限の台帳突合なしに再実行してはならない。実行済み画像/GLBを上書きしないこと。元の作業配置は `batch/{recover_materials.py,build_review_candidates.py,audit_generated.py,dev2_universal_quality.py,materials/,output/}` と `recovery/`。audit_generated.pyの公式構造検査依存は基点の .github/scripts/dev2_universal_quality.py。読み取り専用監査のみ再実行可（結果JSONは新規作業領域へ）。
