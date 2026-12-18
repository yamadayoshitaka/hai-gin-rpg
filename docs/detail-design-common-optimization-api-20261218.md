# 共通最適化エンジン 詳細設計 API v1
DEV限定。製品版と技術蓄積用の地形・資産は混合しない。既存 near-chunk-policy.mjs を基盤とする。
## マスタ契約（新規提案、既存スキーマへの接続は別工程）
ObjectMaster.optimizationProfileId -> OptimizationProfile {id, category, chunkSizeM, loadRadiusM, retainRadiusM, lod:[{id,enterM,exitM,assetRef}], maxInstances, cacheEntries, collisionPolicy, priority}
category: terrain/building/tree/grass/prop/actor. IDは表示名と独立。距離単位m。retainRadiusM >= loadRadiusM、LOD exitM >= enterM、数値は有限非負。未設定はカテゴリ既存値を引き継ぎ、未取得値を捏造しない。
配置: {continentId,regionId,placementId,objectId,positionM:[x,y,z],rotation,scale,boundsM,revision}。キーは世界IDと配置IDの組。地域原点変更でワールド座標を維持する。
## API
- registerProfile(profile): 検証済み不変設定を登録
- indexPlacements(placements): 区画索引。大きい建物は交差区画に参照のみ登録
- plan(frame, state): 純粋関数。frame={worldId,positionM,velocityMps,nowMs,quality,budget}; 戻り値={load,retain,release,lodChanges,pending}。現在区画優先、実移動方向優先、ヒステリシス、安定ソート
- tick(plan, adapter): 生成/転送/解放を予算内で実行。非同期世代番号で古い結果を破棄
- invalidate(worldId, revision): 変更対象のキャッシュのみ無効化
- dispose(): 所有リソース解放、共有資源は参照数で管理
- stats(): FPSとは別に処理時間、待ち件数、生成/解放数、描画数、メモリ推定値
## アダプター契約
prepare(placement,lod,signal), attach(handle), detach(handle), release(handle), setVisible(handle,bool), estimateCost(placement,lod)。エンジンはThree.jsに依存しない。衝突データは描画LODと独立し、移動先準備完了まで切替しない。
状態: absent -> queued -> preparing -> ready -> visible -> retained -> released。詳細ready後に簡略表示を切替、失敗時は簡略維持。古い非同期結果はattachしない。フェードは任意アダプター機能。
## 初期設定
製品版: 建物/木30m区画、既存loadRadius=1 retainRadius=2（区画単位、距離契約への変換は別途検証）、1生成/100ms。地形100m初期、180m追加、220m解放。草40m最大、1000本最大、512タイルキャッシュ。技術蓄積用草12mブロック、既存設定維持。数値統一は性能検査後。
## 検査
境界、斜め移動、停止、逆走、LOD往復、巨大建物重複、世界切替、失敗・キャンセル、予算上限、資源解放。実機でFPS/p95/p99、Draw、Tri、メモリ、表示欠落、衝突を比較。旧処理削除は両環境の同等性確認後。

## 一括要求・分散実行（2026-12-18 合意）
マスタは起動時、大陸配置情報は進入時に一括取得する。遠景は広範囲の簡略表示を優先する。plan は対象範囲の全未取得要求を一括で返し、実行キューに重複なく登録する。tick は非同期取得の並列数、モデル生成数、GPU転送量、フレーム時間の予算を独立制御する。現在区画と進行方向を優先し、詳細準備完了まで簡略表示を保持する。範囲外は差分解放する。全大陸の詳細資産の一括展開は禁止。既存の1生成/100msは移行時の初期値であり、要求件数の上限ではない。並列数と転送予算は実機測定後に決定する。
