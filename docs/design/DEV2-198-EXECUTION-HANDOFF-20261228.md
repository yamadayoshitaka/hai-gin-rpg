# DEV2 198 GLB 写実化 — 実行正本・引き継ぎ（2026-12-28）

## 目的と判定
最終目標66種類×近中遠LOD=198 GLB。ただしファイル生成数を完成数と呼ばない。
段階は (1) source_verified (2) glb_generated (3) roundtrip_rendered (4) visual_approved (5) registry_registered (6) 2d_saved (7) 3d_published。各段階を候補ID×LODで個別記録する。CIのsuccessは(4)以降を保証しない。

## 2026-12-28時点で確認できた事実
- branch dev2-objects HEAD ca56539298311de44448f834f7435057b262c1f8（この文書作成前）。
- Actions run 52125985595 completed/success。7系統代表: LEAF_LITTER, BOULDER, FERN, RIVERBANK, PATH_FOOT, FOREST_GRASS, SCATTERED_PEBBLES。7 artifact（17982866375,17982826192,17982732750,17982691791,17982546942,17982517210,17982148194）。
- ローカル実生成21 GLB+修正9 GLB=30出力、40枚レンダリング。**30は重複修正を含み30種類ではない**。
- 大型岩は外観合格水準との暫定評価のみ。正式承認0、2D配置0、公開0、Pixel 8a実測なし。残り59種類の実素材・固有形状が未完。
- 7系統画像はActions artifactに保存。画像取得と表示は品質承認を意味しない。

## 開発制約
- 旧DEV/STAGE/PROD/MAIN/OWには変更しない。開発dev2-objects、統合dev2、公開hai-gin-rpg-dev2。
- 商用利用可能な無料素材・OSSのみ。出典URL、作者、ライセンス、原本SHA256を保存し不明な候補はfail-closed。
- 実在3D形状・写真/PBR素材を用い、カテゴリ固有の形状を作る。単純プリミティブ/ノイズ画像だけで写実合格させない。
- 原本を保護し高品質マスタとモバイル用LODを分離。GLBに必要なテクスチャを埋め込み、再読込後の近中遠・複数視点レンダーを必須にする。
- 人/ChatGPTが実画像を1回ずつ審査して原因分析→修正。候補ごと最大5回、履歴保持、基準緩和なし。5回到達時は旧候補を保護して抜本別設計・別IDのみ。
- 未承認品はregistry/2D/公開へ流さない。2D保存が3Dの正本。歩行試験は必要資産の正式合格・配置・反映後。

## 次の実行順
1. 最新のregistry・CHECKPOINT・詳細設計・レビュー履歴・Actions・artifact有効期限を監査し競合確認。7系統の実レンダーを確認し合否と理由を記録。
2. 66候補の台帳を作る。各IDにカテゴリ、出典、ライセンス、原本SHA、形状ビルダ、near/mid/far、回帰回数、承認、配置、公開状態を持たせる。既存台帳を優先し重複作成しない。
3. 7系統のうち未合格6系統を、形状・UV・PBR・LODの根本原因から個別修正。木（樹冠欠落）は代表試験に追加。岩の合格水準を他種に自動転用しない。
4. 合格する生成方式を独立候補へ展開。7レーンを並列、各候補失敗は隔離し他候補を止めない。ソース不足で無理に198を出力しない。
5. 各GLBを再読込・レンダーし視覚審査。合格候補のみオブジェクト一覧→2D保存→3D反映。必要な地形・岩・植生・道路が揃った後に小規模フィールドの歩行とPixel 8a負荷測定。
6. 実作業ごとにSHA・Actions URL・画像証拠・生成/検査/承認/配置/公開数・未解決課題を設計書とCHECKPOINTに更新。

## 報告様式
- generated GLB (修正重複を除いた現行候補数も併記)
- roundtrip rendered / visually approved / registered / 2d saved / published
- 各レーン: 完了・実行中・保留、失敗理由、回帰回数
- 実証されていない「完了」「合格」「公開」「歩ける」は禁止。

## 引き継ぎプロンプト
SILVER REIGN DEV2の198 GLB写実化を継続。最初に docs/design/DEV2-198-EXECUTION-HANDOFF-20261228.md、DETAIL-DESIGN.md、CHECKPOINT.md、既存registry、source-backed-pilotのREVIEW/QA、Actions run 52125985595 と7 artifactを読み、最新状態を確認。66種類×3 LODを目標に、7系統の実画像審査と未合格修正、樹木代表実証、候補ごとの出典/ライセンス/SHA・実GLB再読込レンダリング・LOD検査を独立7レーンで並列実行。承認は人/ChatGPTによる実画像審査のみ、最大5回回帰、品質緩和なし。合格品だけregistry→2D保存→3D公開、歩行は必要な写実合格資産が揃った後。旧環境保護。実際に行ったコミット・CI・画像証拠・未達件数を報告し、設計書とCHECKPOINTを更新。計画だけで終了せず、実行可能な作業を進める。
