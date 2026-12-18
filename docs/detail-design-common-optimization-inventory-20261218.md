# 共通最適化エンジン — 現行処理棚卸し
対象: DEV。製品版エリンドルと技術蓄積用を分離したまま、最適化基盤のみ共通化する。
## 現行コード
|機能|製品版|技術蓄積用|
|---|---|---|
|区画計画|src/near-chunk-policy.mjs: nearChunkPlan, continentChunkAddress|src/world-seamless.mjs: 別実装（詳細未確認）|
|建物ストリーム|createNearBuildingStream, resetNearBuildingStream|詳細未確認|
|地形|map-studio-renderer.mjs: streamTerrain, streamPriority, updateTerrainFallback|world-mapchips.mjs: terrain|
|草|map-studio-renderer.mjs: updateGrass, grassUnderBuilding|world-seamless.mjs: refreshGrass; world-mapchips.mjs: grassPatches|
|木|map-studio-renderer.mjs: buildChunkVegetation, updateChunkVegetation|詳細未確認|
|LOD|map-studio-renderer.mjs: 各描画処理|world-mapchips.mjs: selectMapChipLOD, prefetchLOD, pumpLOD|
|負荷調整|map-studio-renderer.mjs: updateQuality|詳細未確認|
## 移植方針
既存 near-chunk-policy を起点とする。座標はm、安定ID、カテゴリ別マスタ設定、読み込み/保持/解放の差分、方向優先、生成予算、LODヒステリシス、キャッシュ上限、GPUリソース所有権、計測を共通契約とする。描画資産と地形データの差はアダプターで吸収する。数値は現行値を初期値とし、測定前に統一しない。
## 工程
1. 棚卸し（本書、関数名確認済み。挙動・呼出関係は追加調査）
2. 共通APIとマスタ契約の詳細設計
3. 純粋関数とテストの移植
4. 製品版接続、技術蓄積用接続
5. FPS/p95/p99、Draw Call、Tri、メモリ、表示欠落、衝突の回帰検査
6. DEV公開確認後、同等性を確認した旧処理のみ削除。STAGE/PROD変更禁止。
