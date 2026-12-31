# SILVER REIGN DEV2 — 現行引き継ぎ正本（2026-12-31）

> **このファイルを最初に読む。** 2026-12-30以前の工程表・コミットや古い完了宣言より、GitHub `dev2` HEAD、実ファイル、CI、公開ファイルの照合結果を優先する。履歴は `DETAIL-DESIGN.md` と `CHECKPOINT.md` に保存し、消去しない。

## 1. 参照先と保護範囲
- ソース: `yamadayoshitaka/hai-gin-rpg`。開発 `dev2-objects`、統合 `dev2`。DEV2専用公開: `yamadayoshitaka/hai-gin-rpg-dev2`、共通Pages `https://yamadayoshitaka.github.io/hai-gin-rpg/dev2/`。
- メニュー: `dev2/index.html`。世界管理: `dev2/world-management.html`。3D歩行: `dev2/erindor-walk-prototype.html`。オブジェクト一覧: `dev2/objects/registry.html`。
- 旧DEV/STAGE/PROD/MAIN/OW、マネキン並行開発資産は変更禁止。メニューの人物モデル作成への既存リンクは維持し、別ラインの実装を上書きしない。
- 設計: `docs/design/DETAIL-DESIGN.md`、本書、`docs/design/CHECKPOINT.md`、`docs/design/DEV2-REGRESSION-PREVENTION.md`。監査: `scripts/dev2-regression-lock.mjs`、`qa/dev2-*.test.mjs`。

## 2. 変更禁止の設計契約
- 世界 → エリンドル → 800区画。オブジェクトマスタ登録 → 2D正本配置・保存 → 全体最適化 → 3D表示。未登録素材の3D直接配置は禁止。
- 共通ベース三層: 第1層=形状/衝突/支持面/海底等、第2層=面別PBR、第3層=木・草・花・低木・岩・柵などの登録済み立体物。第3層の動作はアクション/モーション/音源マスタを参照する。
- 2D区画正本 `dev2/erindor-natural-base-placements.json`（800区画）。DEV2ランタイム登録 `dev2/objects/registry.json`、地形チップ `dev2/objects/erindor-tile-catalog.json`。既存 `data/map-studio/objects.json` とのマスタ統一は**未完了**。同一正本だと断定しない。
- 森林 `ERD_FOREST_TEXTURE_CLUSTER_V1` 3,010配置、道路105区間 `dev2/erindor-stage-road-network.json`、登録ガードレール `FIELD_GUARDRAIL_HEWN_MODULAR_V2` を保護。
- 三人称カメラ、司令官の登録GLB、HP/泳ぎ/落下/攻撃/レーダー/移動方向を先祖返りさせない。骨格モーションは共通マスタで管理。

## 3. 2026-12-31直近の実装（実装と公開を区別）
| 項目 | 実装内容 | 状態 |
|---|---|---|
| 道路上の樹木 | `dev2/ui/road-vegetation-clearance.mjs` で道路・レールの緩衝域を除外。森林幹の衝突も同時除外 | CI検証済み、実機全域未確認 |
| 軽量写実改善 | 地形128px PBRノイズ、葉512px・樹皮128×256px、共有テクスチャ/MipMap、近中遠LOD | 実装済み、写真品質は未合格 |
| ガードレール埋没 | GLBノード変換を焼き込み、最下点で接地。 `dev2/ui/guardrail-terrain-support.mjs` で斜面の支持面を補正 | CI検証済み、実機再確認要 |
| 一人称に見える回帰 | `dev2/characters/character-master.json` の司令官GLB参照を既存の `./objects/map-studio/models/commander-female.glb` に修正 | 実装済み、実機再確認要 |
| 第3層の草・花・低木・岩 | `ERD_GRASS_TUFT_INSTANCED_V1`、`ERD_WILDFLOWER_INSTANCED_V1`、`ERD_LOW_SHRUB_INSTANCED_V1`、`ERD_FIELD_ROCK_INSTANCED_V1` を仮承認登録。開始地点周辺9区画、計2,592配置候補、共有インスタンス描画 | 登録・描画コード済み、専用GLBは未作成、実表示未確認 |
| 交差点ガードレール重複 | `dev2/ui/road-junction-guardrail.mjs` で105道路の交点/接続点を検出し、交差点周辺のGLB配置と衝突登録を除外。道路面は維持 | `e0aedb52`、QA `1ab943d3`、CI成功。公開・実機検証は別途 |
| 先祖返り防止 | 契約JSON、回帰ガード、mutation QA、公開鮮度検証、保護対象変更の拒否 | CIあり。GitHub branch rulesetは管理者による設定が必要 |

## 4. 最新の確認可能なCI（2026-12-31、引継ぎ作成時）
- 最新の交差点修正テスト `DEV2 object master verification` run **52893645627: SUCCESS**、HEAD `1ab943d3`。
- 対応する `DEV2 branch guarded Pages publication` run **52893645661: 実行中**（確認時点）。成功/公開反映を未確認のまま完了としない。
- 直前の公開runは最新runに置換されキャンセルされたものがある。毎回 `dev2` HEAD と公開HTML/JSON/JSの一致を確認する。
- メニューURLは `https://yamadayoshitaka.github.io/hai-gin-rpg-dev2/index.html`、3Dは `.../erindor-walk-prototype.html`。404の場合は公開run、公開リポジトリのファイル、Pages設定を調査する。

## 5. 次回の最優先作業（割り込み不具合優先）
1. 最新公開runの結果を確認。公開HTML/JS、道路JSON、オブジェクト登録JSONを照合し、404・古い画面の再発を修正。
2. 交差点でガードレールが消え、道路両脇は残り、衝突も通行を妨げないことを実ブラウザ/実機で確認。T字・十字・連続路線・道路端点を回帰。
3. 開始地点周辺で草/花/低木/岩の実描画を確認。第3層の仮承認候補を正式写実合格と混同しない。GLBは必要になってから種類ごとに生成・共有する。
4. 主人公三人称、道路の木、ガードレールの埋没、泳ぎ・落下・攻撃、BGM失敗、夜間視認性を回帰。
5. Pixel 8a相当の実機でFPS、ドローコール、メモリ、テクスチャの見た目を測定。重くなる場合は共有アトラス/インスタンス/LODを先に調整。
6. 変更時は `docs/design/DETAIL-DESIGN.md` に原因・設計・対象・SHA・テスト、`CHECKPOINT.md` に現在のCI/公開/未解決を追記。品質基準は緩和しない。

## 6. 並行開発とリリース条件
- マップとマネキンは別ライン。統合時に既存メニューやマネキン原本を上書きしない。
- CI成功 ≠ 公開成功 ≠ 実機表示成功。3つを別々に報告する。
- 修正の優先順位: 実機の割り込み不具合 → 原因調査 → 最小変更 → QA → CI → 公開 → 実表示 → 設計書記録。
- 古い資料の「公開未完了」や「第3層未実装」は、その記載時点の履歴。上記の現状と混同しない。


## 7. 2026-12-31 隔離ブランチでのベース2D／3D導線刷新（未統合・未公開）

- **作業ブランチ**: `dev2-base-editor-20261231`（`dev2` の `7020e0be` から分岐）。マネキン・旧DEV/STAGE/PROD/MAIN/OW・既存正本JSONは無変更。
- **メニュー**: `dev2/index.html` から旧エリンドル歩行ビューアーと世界管理のトップメニュー項目を撤去。オブジェクト一覧を唯一のベース2D編集入口として表示。旧歩行ビューアーのファイル自体は依存監査前のため削除せず保持し、通常導線から除外した。
- **新一覧**: `dev2/objects/registry.html` は800区画の既存 `basePlacements` を読み、共通ベース・第2層面別素材・第3層配置・ASSY参照を一覧化。個別の区画へリンクする。現行マップを棚卸しした結果、800区画、3層の並び、参照IDの登録が整合した。第3層3,019件の配置定義（森3,010／自然物セット9）を保護。
- **新2D**: `dev2/objects/base-placement-2d.html` は800区画の既存地図座標、ベース、表面素材、立体配置を正本から読み取り、選択区画を表示。第2・3層の登録素材選択と編集下書きJSON出力は実装。ただし**GitHub正本へのトランザクション保存は未実装**、下書きは3D非反映。これを「保存完了」と報告しない。
- **新3D**: `dev2/objects/base-3d.html` は同じ `dev2/erindor-natural-base-placements.json` から区画形状を直接生成し、第2層の登録PBR画像（albedo / normal / roughness）を読み込む。地形回転は禁止しカメラ操作のみ可。**第3層の実メッシュ、道路、レール、GLB／LOD、動作／衝突は未接続**。旧歩行ビューアーを新3Dと偽装しない。
- **音源**: `dev2/objects/audio-management.html` を追加し、実在するライセンス確認済Kenney効果音をユーザー操作で試聴可能にした。既存 `dev2/objects/bgm-master.json` のBGM参照先 `./assets/audio/battle/*` はリポジトリに存在しない。BGMは未復旧。架空のBGMや効果音のループ代用を登録しない。
- **品質**: `qa/dev2-base-map-route.test.mjs`、`.github/workflows/dev2-base-map-isolated-qa.yml` を追加。コードは隔離ブランチにコミット済み。Actionsジョブ成功／公開／実機表示は未確認。
- **残工程**: (1) 2Dベース配置の永続保存トランザクション＋正本の一意性、(2) 保存後の3D再生成・最適化、(3) 第2層HD画質・UV・継ぎ目・実機評価、(4) 第3層10パターン×3倍密度とGLB/共有インスタンス実描画、(5) 道路・ガードレール・森林干渉、(6) 音源BGM実ファイル復旧・ステージ別紐付け、(7) マネキン・人物・HP・泳ぎ・落下・戦闘の回帰、(8) CI・公開SHA・Pixel8a正式受入。これらが揃うまで`dev2`統合・正式公開をしない。
