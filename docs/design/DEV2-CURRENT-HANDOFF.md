# SILVER REIGN DEV2 — 現行引き継ぎ正本（2026-12-31）

## 2026-12-31 追加開発バッチ：保存一貫性・Android音声寿命・音源マスタ監査（隔離PR #1216）

- **公開禁止を維持**：PR #1216は隔離開発のみ。既存800区画、森林3,010配置、道路105区間、登録マスタ、マネキン別ラインに直接変更なし。正式受入35工程は未達のため統合・公開しない。
- **前回バッチ確認**：コード `d97ec5e3` のNode CI `52919544689` とChromium CI `52919544710` はともにSUCCESS。BGM旧記述テストを実装に合わせて修復。効果音のバックグラウンド時停止と再開、遅延再生の世代キャンセル、最大8件の実イベント保持、オブジェクト・アクション・CC0ライセンスとの整合性監査を実装し、回帰テスト追加。音源の本番アクション割当は依然空。
- **今回のバッチ**：`dev2/objects/base-save-transaction.mjs` の保存APIに、既存の地図・登録マスタのSHA256ダイジェスト照合に加えて**800区画マスタと105道路マスタのダイジェスト照合**を必須化。ブラウザ2D編集画面から4正本の読込時ダイジェストを保存要求に含める。保存直前にいずれかの正本が変わった場合、Git blob書込より前に拒否する。テストで古い区画・道路の拒否と書込ゼロを確認する設計。
- **保存後3D安全対策**：revision=GitコミットSHA指定時は、保存正本と一致する3D最適化索引が存在しない場合、成功扱いせず表示拒否する。公開済み静的配信で索引が未生成の状態は従来どおり明示し、偽の保存合格としない。
- **第3層3Dビューア性能**：`c70e1d95` で静止ビューアの連続requestAnimationFrameを廃止し、初回・カメラ操作・ズーム・リサイズ・タブ復帰時のみ1回描画する要求制御に変更。`01bec4f7` の自動テストで連続描画の再発を防止。画質・実機GPUメモリ/消費電力は正式未検証。
- **CI記録**：コード `01bec4f7` の Node回帰＋構文検査 `52920171082` はSUCCESS。ブラウザCI `52920171115` もSUCCESS（Chromium smoke＋DEV2 QA）。途中の `52919949712` にあった新規テストの `readFileSync` import漏れは `1677ee1a` で修正済み。
- **受入未完了**：実認証トークンでのGitHub正本保存、正式合格済みGLB、3倍密度の正式保存、人物・物理・モーション実ゲーム接続、実機FPS/音質、リリースSHA一致。今回バッチのCI合格は結果照合後にのみ確定。

> **このファイルを最初に読む。** 2026-12-30以前の工程表・コミットや古い完了宣言より、GitHub `dev2` HEAD、実ファイル、CI、公開ファイルの照合結果を優先する。履歴は `DETAIL-DESIGN.md` と `CHECKPOINT.md` に保存し、消去しない。


## 2026-12-31 隔離PR #1216 対応状況（最新コード `52f2aab82a9fce6cbf4504dc7a6cf554b4396c6a`）

- 作業ブランチ `dev2-base-editor-20261231`、開始 `99dc8d77`、PR #1216 は draft のまま。統合先 dev2、正式公開はいずれも未実施。旧DEV/STAGE/PROD/MAIN/OW、マネキン本体・設定は変更していない。
- 保護データ検証：800区画、105道路、森林3,010配置定義（全第3層3,019定義、53,130候補）。ベースJSON blob `57edde1cb2a5114fea30c81b5bfd3610d581efd0`、道路JSON blob `a044bdf7abba3e74838faa6c468ac5e981659f6c` は開始時から同一。旧歩行ビューアーのソースも同一、正規メニューには出さない。
- 一覧：`3af0f2ff`、`0b4b26b5`。全登録ID、800区画の3層、ASSY子、105街道とガードレール、交差区画を一覧に接続。未登録参照は明示し正式承認しない。2D導線は `dev2/objects/base-placement-2d.html`。
- 保存：`aeb6621f`、`34e2dca2`。2D操作は正式合格済み素材のみに限定。既存仮承認配置は保護し編集不可。Git Data APIで隔離ブランチHEAD・800区画・森林・道路・マスタを検証し、正本と派生索引を同一コミットに保存、非forceで競合検出。トークンは入力時のみ、永続化しない。保存済SHAで再読込。静的配信のため本番向け認証基盤、実GitHub認証保存は未検証。正式合格素材0件につき現実の新規保存を無理に実行しない。
- 3D：`b0762f3e`、`386c4ba4`、`cba5a81f`、`42467c1c`、`52f2aab8`。正本SHA／派生索引（Git blob SHA照合）、第1層共有頂点・法線／第2層PBR／第3層登録済ASSY・配置IDからの決定的インスタンス生成。道路クリップ、森林・水域・斜面除外、交差点レール除外。既存v1道路正本に表面IDが無いため登録済み砂利材互換バインドを明示。3D独自配置は追加しない。全域純粋ロジック検査：800区画、105道路（86区画）、53,130候補→32,288採用、道路1,233・水域15,561・斜面4,048除外、ガードレール5,272インスタンス。実機衝突・LOD/FPS・GLB全体最適化未検証。
- 第2層：`1b9885e2`、`58202ab9`。14登録地表材に周期性HD PBR試作（色・法線・粗さ、モバイル1024／デスクトップ2048、共有UV）。既存登録PBRを保持、写実画質承認は未実施。
- 第3層：`58202ab9`、`e102149a`、`c349b663`。木・草・花・低木・岩 各10の登録済み色／尺度／回転プロファイル、計50仮候補。個別実GLB 50種・写実正式承認ではない。既存3,019記録を保持して2倍分の追加6,038記録を別下書き生成、合計9,057記録／159,390候補（現状53,130候補の3倍）。2Dで審査用JSON出力のみ、未保存・未適用・3Dの勝手な増殖禁止。
- 音：`3ad0b820`。既存リポジトリのCC0曲3件を同一Git blobで復旧しBGMパス・ステージ試聴・登録効果音181件の参照を接続。環境音正式素材不足、物理音源16件、実再生確認は未完。
- 回帰：既存HP/泳ぎ/落下/アクション/人物/カメラ/操作テスト、正本固定テストを含む全DEV2 Node QAとマスタCIを実施。新規3Dは区画検査用オービットビューであり、実ゲーム三人称・全アクション接続の合格を意味しない。旧歩行ビューアーを再メニュー化しない。
- ブラウザCI：`ed474ea5` で非公開の静的サーバ＋Chromium検査を追加。初回 Ubuntu 26.04 / Playwright 1.51.1 非互換で失敗（run 52913273240、52913283039）。`6aac5390` で Ubuntu 24.04 固定。局所実行はChromeバイナリ未設置／ダウンロード403。再実行は成功。Pixel 8a相当の実機判定なし。
- 今後の正式リリースゲート：承認済素材で実GitHub保存→正本SHA・派生索引照合→全登録素材写実受入→3倍配置を2D正本に保存→環境音/物理音・実ゲーム3D操作回帰→実機性能・CI・ブラウザ・公開SHA一致。マスタ `data/map-studio/objects.json` との統一も未了。全条件合格まではマージ・公開禁止。
- **最新コードCI**：`52f2aab82a9fce6cbf4504dc7a6cf554b4396c6a` の隔離 Node QA 122/122 PASS、失敗0件・skip0件（run 52913580693）、object master verification PASS（52913585870）、隔離 Node＋Chromium CI PASS（push 52913580561 / PR 52913585892）。全4 run 成功。
- **Chromium実表示**：正確なコードSHAの静的サーバで registry→2D→ERD-L-0382→3D、画面画像の確認済み。830候補中729採用、道路除外101、4道路、330レール、仮素材9 ID、HD候補有効、JS例外0。実保存の派生索引は未生成。artifact 18308791503（registry.png, 2d.png, 3d.png, result.json）。写真品質は未合格。公開SHA・物理実機検証とは別。

---

以下は前回までの履歴。上記隔離PRの最新結果を優先する。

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

## 2026-12-31 音源・区画ステージ管理の隔離実装（未公開）
- ブランチ `dev2-base-editor-20261231` / PR #1216。音源の正本参照と遅延読込を `dev2/ui/object-instance-audio-resolver.mjs`、`dev2/ui/lazy-object-audio.mjs` に実装。大陸・ステージの暫定インスタンス割当は `dev2/objects/instance-audio-bindings.json` に登録。大陸の正式インスタンスIDとの照合は未完了であり、仮IDを確定正本と見なさない。
- `dev2/objects/audio-management.html` にBGM割当編集、GitHub SHA競合検査付き保存、800区画正本に基づく区画→ステージの明示的割当編集を追加。3D `dev2/objects/base-3d.html` はユーザー操作時に音源を遅延取得し、区画ステージ優先・未設定時は大陸へフォールバック。実ブラウザ・実機・認証保存は未検証。
- **重大残件**: 既存BGMマスタの参照ファイル `./assets/audio/battle/*` は先行監査で不在と記録。実ファイル存在確認と復旧が終わるまで「BGM再生成功」としない。効果音はアクションIDへの紐付け、3Dイベント接続、ライセンス付き実音源の再生検証が未完了。
- **残工程統合**: (1) 旧データと現行大陸インスタンスIDの照合、(2) BGM実ファイル復旧とパス検証、(3) 区画ステージ正式割当、(4) アクション・環境音・物理イベント音の管理画面保存と3D接続、(5) 2D保存→最適化→3D反映の一意性・回帰、(6) 第2層HD PBR/UV/継ぎ目、(7) 第3層密度3倍・各10パターン・共有インスタンス/LOD、(8) 街道・ガードレール・森林・干渉と物理、(9) HP・落下・泳ぎ・破壊・モーション回帰、(10) マネキン別ライン保護と統合境界監査、(11) CI/ブラウザ/Pixel 8a/公開SHA検証。未合格なら統合・公開禁止。

- **工程6追加**: `dev2/ui/sector-audio-runtime.mjs` を新設し、3D側の区画→ステージ→大陸BGM解決を統一。未登録区画/ステージ、重複ID、階層異常、ライセンス未承認を拒否。`qa/dev2-sector-audio-runtime.test.mjs` 追加。実ブラウザ再生・CI・BGM実ファイル存在確認は未完了のため工程6は「実装済み・受入未完了」。次は工程7のBGMファイル復旧に戻る。

- **工程7再監査（2026-12-31）**: GitHub Contents APIで `dev2/assets/audio/battle/{forest.ogg,coast.ogg,snow.mp3}` の存在と非ゼロサイズ（3,174,513 / 4,657,629 / 4,646,747 bytes）を確認。先行記述の「BGM実ファイル不在」は現行隔離ブランチでは誤り・解消済み。`qa/dev2-bgm-assets.test.mjs` でマスタの実ファイルとライセンスフラグを検査。ブラウザ再生・公開経路・実機デコードは未検証。旧 `qa/dev2-sector-stage-audio.test.mjs` の3D解決器変更後の古い文字列検査を更新。工程7はファイル存在確認済み、受入未完了。

- **工程8部分実装**: `dev2/ui/action-effect-runtime.mjs` に登録済みオブジェクトID・アクションID・イベントID・CC0実効果音を照合する独立解決器を追加。`qa/dev2-action-effect-runtime.test.mjs` に正常・未登録・非active・ライセンス不許可・BGM非干渉のテストを追加。アクション正本のID一覧との実結合、管理画面編集、3Dイベント発火、実音声再生は未完了。フィクスチャ音源と未準備の物理音源は使用しない。

- **音源UI回帰修正**: インスタンス切替時に既存BGM選択値を同期。GitHub blob SHA取得不可時はBGM保存を無効化。`qa/dev2-audio-manager-state.test.mjs` 追加。アクション効果音管理UI/実イベント接続は引き続き未完了。最新CI・実機再生は未確認。

- **工程8管理画面監査**: `dev2/objects/audio-management.html` にアクション音源割当の読み取り専用監査を追加。登録オブジェクトID、効果音カタログID、ライセンス・種別を検証し、アクション正本未照合を明示。`qa/dev2-action-effect-audit-ui.test.mjs` 追加。現在 `actionBindings` は空配列なので実割当・編集保存・3D実イベント再生は未完了。マネキン・人物ライン変更なし。

- **工程8イベント再生アダプター**: `dev2/ui/action-audio-player.mjs` に登録アクションイベントからの遅延音源生成・再生・画面終了時disposeを追加。`qa/dev2-action-audio-player.test.mjs` で未登録イベント無音、イベント発火時のみ再生、リソース解放を検査。実3Dアクションランタイムへの配線・実アクション正本ID・ブラウザ実音は未検証。CIと公開の合格判定には含めない。

- **BGM/SFX品質選定案（未適用）**: `dev2/objects/curated-audio-proposals.json` に既存CC0 BGM9場面・Kenney効果音12用途の候補を記録。探索は落ち着いた楽曲、戦闘は専用曲へ分離する方針。草・雪・石畳・木の足音、木柵破壊、岩・金属衝突、剣、扉の効果音を用途別に分類。現行インスタンス・アクション正本は変更しない。河川・滝・風雨・雷・水泳のループ音源は未検証のため割当禁止。実聴・音量正規化・継ぎ目・Android再生検証後に承認する。`qa/dev2-curated-audio-proposals.test.mjs` 追加。

- **選定候補の試聴UI**: `dev2/objects/audio-management.html` にCC0 BGM9場面・Kenney SFX12用途の試聴を追加。選定JSONの `proposed_not_activated` と `noAutomaticOverrides` を確認し、ライセンスフラグ・音声種別・パスを検証。試聴では割当を変更しない。`qa/dev2-curated-audio-preview.test.mjs` 追加。聴感・ループ継ぎ目・音量・Android実機検証は未完了。

- **割込不具合 2026-12-31**: 音源試聴画面 `renderCurated` の正規表現が二重エスケープでJS構文不正になる問題を修正（`5dcfb953`）。`qa/dev2-audio-inline-syntax.test.mjs` でHTML内ES moduleを `node --check` 検査し再発防止。直前CIはキャンセルであり成功扱いしない。音声実聴・品質評価は未実施。

- **音源試聴の追加回帰対策**: `qa/dev2-audio-inline-syntax.test.mjs` の誤った二重エスケープを修正（`f2fe6c06`）。BGM候補の参照元は `dev2/` からリポジトリ直下 `data/map-studio/product-bgm/` への `../` を維持（`eab7b6e3`）、`qa/dev2-curated-audio-url.test.mjs` でURL経路を検査（`8a1708f6`）。CI実行結果と実音声は未確認。

- **効果音再生ゲイン安全策**: `dev2/ui/action-audio-player.mjs` に初期音量0.65、0〜1の有限値検査を追加（`ccda9c47`）。`qa/dev2-action-audio-player.test.mjs` に音量回帰を追加（`76919246`）。LUFS測定・ピーク・実聴・Android音量調整の代替ではなく、3Dランタイム接続前の初期安全設定。音源選定の承認状態は変更しない。

- **音源同時再生の負荷抑制**: `dev2/ui/action-audio-player.mjs` の効果音同時発音数を初期8音（設定可能1〜32）に制限し、dispose後は再生禁止（`d958d21b`）。`qa/dev2-action-audio-player.test.mjs` に上限・dispose後無音テスト追加（`8db7fb61`）。端末性能実測・3D配線・音質承認は未完了。

- **効果音の再生寿命修正**: `dev2/ui/action-audio-player.mjs` で音声終了・エラー時にactive枠とsrcを解放、非同期play中のdispose後は戻り値nullとして再生終了（`785e6565`）。`qa/dev2-action-audio-player.test.mjs` に音声終了後の枠再利用と再生待機中のdisposeを追加（`fdac975d`）。CI成功・ブラウザ・実機・3Dイベント配線は未確認。

- **音声再生失敗時の復帰**: `dev2/ui/action-audio-player.mjs` はplay()のrejectまたはaudio error時にpauseしてvoice枠・srcを解放する（`b6b34b92`）。`qa/dev2-action-audio-player.test.mjs` に失敗後の再試行検証追加（`bf918d14`）。CI・実機・実音源品質は未確認。

- **音源実体のCI検査**: `qa/dev2-curated-audio-media.test.mjs` を追加（`99e73612`）。選定候補BGMとSFXのファイル存在、256byte超、OGG/MP3ヘッダー、Git LFSポインタ誤認を検査。音質・音量・ループ継ぎ目・Android実機は対象外で、CI成功確認前は合格としない。

- **音源検査・試聴負荷の追加改善**: `qa/dev2-curated-audio-media.test.mjs` は音源全体をメモリに展開せず12バイトのみ読み込む方式に変更（`ca4be2a7`）。`dev2/objects/audio-management.html` は試聴切替時に既存srcを解除しload()で読み込みを破棄してから次の音源を指定（`cf98b5fa`）。CI・ブラウザ・実機の結果は未確認。

- **3DビューアBGM競合修正**: `dev2/objects/base-3d.html` に世代番号による遅延再生抑止、停止・pagehide時のリソース解放、承認済み音源パス検査、音量0.65を追加（`1e0c3ec0`）。`qa/dev2-3d-bgm-lifecycle.test.mjs` にHTML内JS構文と中断ガードの回帰検査追加（`2693c1da`）。CI・ブラウザ・Androidでの実動作は未確認。

- **現行BGM正本のCI検証**: `qa/dev2-active-bgm-media.test.mjs` を追加（`701df702`）。`bgm-master.json` の各BGMが承認済みライセンスと実音声ヘッダーを持ち、`instance-audio-bindings.json` の大陸・ステージ参照がマスタに存在するか検査。CI実行結果・実聴・実機は未確認。


## 2026-12-31 CI復旧・保存競合回帰（隔離開発のみ）

- 隔離ブランチ `dev2-base-editor-20261231` の検証対象SHA `72a4d2b445e13bbfad92bb78b826f9c0720e7cdd`。PR #1216はDraftのまま、`dev2`へ未マージ・公開未実施。
- `efeabd28` でGitHub保存モックの不変コミット再読込と更新後HEADを修正。`034fae9c` で保存済み正本・派生索引のSHA照合と最終HEAD照合をテストで明示。`72a4d2b4` で保存直後の並行更新を成功と誤認しない回帰テストを追加。変更はQAのみで、正本・道路・森林・マネキンには非接触。
- 当該SHAのCI全件成功：base map isolated QA run `52927694556`（audit/syntax success）、isolated editor QA run `52927694734`（dev2-qa/chromium-smoke success）、PR側同QA run `52927699856`（dev2-qa/chromium-smoke success）、object master verification run `52927699928`（verify success）。
- **合格範囲**：自動回帰・構文・Chromium smoke・マスタ検査。**未合格**：GitHub認証付き2D実保存、保存コミットからの3D実表示・索引照合のE2E、HD PBR実機画質、第3層3倍密度の正式承認と保存、物理・音源・Android実機性能、公開SHA一致。自動QA成功を35工程の正式完了へ換算しない。
- 次工程：認証付き隔離保存のE2Eを安全に検証→同一SHAの3D確認→写実品質と性能・物理・音源ゲート。正式公開条件が揃うまでPRをマージしない。


## 2026-12-31 自動キャンセル防止と最新ブラウザ回帰の確定

- 隔離CIの `cancel-in-progress` を2ワークフローとも `false` に変更（`04e5bb93`, `301cc318`）。新しいpushによる進行中ジョブの自動中断を防止。過去のcancelledは失敗・完了のどちらにも計上しない。
- ブラウザsmokeのローカル未生成runtime indexを保存済みSHAの厳格照合と区別（`0781912e`）。保存済みrevisionの正本索引検証は緩和しない。
- `52930368009`: `dev2-qa` success、`chromium-smoke` success。Chromium上でローカルのオブジェクト一覧→2D→3D表示、BGM再生・停止を自動検証。
- `52930373315`: `audit` success、`syntax` success。過去のキャンセルを理由にソース実装を未実装へ戻さない。
- 受入ゲートは依然として未達：認証付き2D実保存、保存コミットSHAからの3D表示E2E、HD品質・密度・物理・Android実機・公開一致。自動QAの成功を35工程の正式受入へ機械換算しない。
- 次の優先順位：認証付き保存E2E→同一SHAの3D表示→画質/物理/音源/性能。隔離PR #1216はDraftのまま、マージ・公開禁止。


## 2026-12-31 進捗率算定ルールと直近CI確定

- 全35工程は均等重みとし、1工程100%完了時の全体寄与は `100 / 35 = 2.857142857` ポイント。工程内実装率を `p_i`（0〜100）とした場合の実装進捗は `sum(p_i)/35`。受入完了率は別指標 `100 * accepted_count / 35` とする。
- 工程内率の根拠は実コード、機能結合、CI、ブラウザ、実機、公開SHA等の受入条件ごとに記録し、テスト件数・コミット件数・キャンセル回数を進捗へ直接加算しない。実装済みでも受入未了なら工程100%としない。
- 旧『約35%』は工程別内訳未確定の暫定値であり、12.25工程相当という算術上の換算に過ぎない。正式受入は現時点0/35、工程内率の実測集計は未完了。根拠なしに35%から増やさない。
- 保存索引回帰の追加コミット `e7c3df73`、森林・マテリアル・SHA不整合検出テスト `298c73ba`。後者のCI `52930710882` はdev2-qa/chromium-smoke両方success、`52930710997` はaudit/syntax両方success。テストが成功しても認証付き保存→実3D表示・Android実機・公開は未合格。
- 進捗報告の次の必須成果物は35工程の個別ID・工程名・実装率・受入条件・根拠SHA/CIを記載した台帳。台帳確定前に一律35%を既成事実として扱わない。


## 2026-12-31 35工程の暫定率の扱い（小数点2桁）

- 現在の表示値 `35.00%` は過去の概算であり、工程内訳を足し上げた実測値ではない。35工程の原票（工程ID・受入基準）が未特定なので、工程名を創作した35行台帳や恣意的な加点は禁止。
- GitHubで確認できた実装成果：オブジェクト一覧と2D導線、隔離保存API・SHA競合防止、800区画3D索引、Chromium smoke、HD PBR候補、3倍密度下書き、BGM再生と音源監査。いずれも実機・本番保存・正式素材承認等のゲートが残る。
- 最新 `298c73ba` のCI `52930710882`（Node/Chromium）と `52930710997`（監査/構文）はともにSUCCESS。既存のテスト成功は工程内訳が確定するまで35.00%へ重複加算しない。
- 次の数値更新には35工程の原票と個別受入基準を特定し、各工程の実装進捗（0〜100%）を根拠SHAと紐付ける。実装進捗 `sum(p_i)/35`、正式受入 `100*accepted/35` を区別し、両方小数点2桁で報告。
