# SILVER REIGN DEV2 — 最適化引き継ぎ（2026-12-29）
## 目的
Android向け3D RPG。現行DEV2の作業を安全に継続するため、仕様・事実・未検証を分離する。旧設計の重複説明より実ソース・CIログを優先。

## GitHubと保護
- ソース: yamadayoshitaka/hai-gin-rpg。作業: dev2-objects、統合: dev2。公開: yamadayoshitaka/hai-gin-rpg-dev2。
- 旧DEV/STAGE/PROD/MAIN/OW変更禁止。dev2上の直近修正は作業ブランチ運用と差異があるため、次回は競合・CI起動条件を監査してから変更する。
- 必読: DETAIL-DESIGN.md / CHECKPOINT.md / 本書。旧アーカイブ指定ファイルは2026-12-29のdev2ツリーで見つからず、存在を前提にしない。

## 確定仕様
- 世界→大陸エリンドル→800区画。2D配置・保存が唯一の正本。オブジェクトマスタの共通ベースをインスタンス配置し、保存後の最適化→3D→統合→公開で確認。
- 未承認/仮承認/正式承認を分離。検査用仮表示と正式採用を混同しない。候補GLBを無断で正式配置しない。
- 地形ASSYは①共有頂点・地形・衝突、②PBR表面・水面、③立体植生・岩・付帯物。LODは近/中/遠。植林144本/24区画は仮配置データで、2D保存・3D反映未完了。
- 道路は路盤/路面/路肩植生の3層。ガードレールは面取り実形状、ボルト式接合、端部キャップ、斜面追従。高品質PBRをテクスチャ共有しモバイル向け圧縮/LODで軽量化。破壊は材質に属性を定義し、建造物/小物の破断メッシュ・音・衝突更新は別実装。
- ワールド+X東、+Z南、北=-Z。三人称操作・身体向き・カメラ・レーダーの同一座標系を保持し、北南反転を実表示で検証。
- 泳ぎ: 水深1.05m以上で泳ぎ判定、体力100、毎秒4減少、陸上毎秒12回復、枯渇後HP毎秒10減少、HP0で死亡。暫定値、ゲームプレイ調整待ち。

## 割り込み最優先の実行順
1. 落下・着地・ダウン・回復・泳ぎのBlender GLB生成CIを成功させる。GLBごとにアニメーション1本、名前・チャンネル・骨格を検査。診断候補は正式承認しない。
2. 歩行ビューアで水深、泳ぎ姿勢、浮力/水面高さ、体力UI、溺水、死亡状態、落下・着地遷移を検証。問題があれば都度修正。
3. 座標r26の北/東/南/西と8方向、レーダ・カメラ・モデルの実表示回帰を確認。
4. 中断した道路・ガードレールGLB、PBR貼付、破壊物理、植林2D保存へ戻る。
5. 最後に2D→3D、公開ワークフロー、公開ページ反映を確認する。

## 実装位置
- 座標: dev2/ui/walk-coordinates.mjs / dev2/tests/walk-coordinates.test.mjs
- 歩行・水泳: dev2/erindor-walk-prototype.html / dev2/ui/swim-survival.mjs / dev2/tests/swim-survival.test.mjs
- モーション生成: dev2/objects/unified/engine/build_character_motion_candidate_blender.py / verify_humanoid_motion_glbs.py
- モーションCI: .github/workflows/dev2-humanoid-motion-candidates.yml
- 道路: dev2/objects/map-tiles/road-three-layer-assembly.json / dev2/objects/unified/engine/build_road_guardrail_candidates_blender.py
- 道路CI: .github/workflows/dev2-road-guardrail-candidates.yml
- マスタ: dev2/objects/registry.json / materials.json / action-master.json / unified/person-engine/combat-actions.json
- 植林: dev2/objects/map-tiles/erindor-tree-planting-candidate-20261229.json

## 検証の厳密な定義
完了=コミット済み+自動テスト成功+CI成果物確認+公開反映+実画面確認（必要な工程）。各段階を独立表示。GitHub Actionsの成功だけで写実品質合格とはしない。回帰修正は候補ごと最大5回、品質基準を緩和しない。

## 既知のブロッカー（2026-12-29観測）
- 道路CI run 52522027798 失敗: Blender GLTF exporterで numpy がなく生成中断。workflowにBlender Python向けnumpy設定が必要。
- 人体モーションCI run 52522204021 は確認時実行中。結果とログを再取得すること。過去run 52520826659は失敗。コードコミット 93ccc5ce は構文修正。
- 道路・ガードレールは生成コードまで。写真品質PBRテクスチャ貼付・接合品質・破壊物理・2D保存・3D公開は未完了。
- 2D正本への植林・道路配置は未完了。北南反転の実機解消も未確認。
