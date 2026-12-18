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

## 共通資産キャッシュ実装進捗（2026-12-18）
### ㊴-3b-1 同期取得追加（実装済み）
対象: src/optimization-cache.mjs。createOptimizationCache の acquire(key,load) と acquireSync(key,load) は同一Map、LRU順序、参照数、容量（maxEntries/maxBytes）、解放処理を共有する。loader は {value,bytes} を返す。同期loaderのPromise返却は禁止。非同期取得中の同一キーへの同期要求は pending エラーとし、二重ロードを防止する。取得済み資産は双方で再利用する。release は冪等。参照中の資産は容量超過時も保持し、dispose 後は新規取得を拒否する。共有対象は不変資産であり、可変シーンインスタンスは共有しない。
実装コミット: 802aa72257ab4287b675b220207845a05ea1cd52
### ㊴-3b-2 回帰検査追加（登録済み・実行結果未確認）
対象: tests/optimization-resources.test.mjs。同期・非同期資産共有、ロード中の同期取得拒否、参照数・二重解放、容量超過時の解放、失敗後の再試行、閉鎖後の取得拒否を検査する。GitHub Actionsによる検査結果は未確認。
検査コミット: b9540e21c0251a61cc0aa95b82851cc8cfd48b8b
### ㊴-3b-3〜6 資産ストリーミング・容量管理（実装済み）
world-asset-stream.mjs は共通キャッシュを利用し、ready/active のリースを保持する。同一URLのテンプレートを共有し、旧LODは新LODの生成まで維持する。maxEntries=0 は未参照資産の即時解放、maxBytes=96MiB は推定容量の予算であり、使用中資産の強制解放や実GPU容量の保証ではない。容量不明は別途集計する。
コミット: d17f00e832d050c6201e6d24750aef9eb9eba1a3 / 5b10ec6368883bdefd265f60e6384ccc006bb0f0 / 9ac8e28b8e3ffe916076e7340a26f716cee4e67d / 1d133bc7d9d4ab3af41528518db3b17ee49d2de0
### ㊴-3b-7〜8 フレーム予算（実装済み）
共通予算は60FPS、追加処理最大3ms、最大4開始、転送予約4MiBを初期値とする。負荷に応じ縮小・回復。visual stream は任意のframeBudgetとestimateWorkを受け、tickで開始・生成を予約する。非同期完了からの自動pumpは予算有効時に停止する。推定値未指定時は実コストを保証しない。GPU実測・分割転送は未接続。
コミット: e6934b2fa1c496ae78f006a98726459ab1f4f0ed / f8803d13bf7b867f8d47b77d33c4dda47c38a216
### ㊴-3b-9〜13 製品版接続（部分実装）
map-studio-renderer.mjs の地形・建物・植生は既存共通フレーム予算を共有する。フレーム間隔EMA更新を予算計算前に移動。建物tickは共通予算を受け、開始ごとに推定1msを予約する。地形は推定0.5ms、最大2開始。予算外強制開始を地形・近距離処理から除去した。代替表示は維持する。製品版固有の建物生成処理は残存し、visual stream自体への置換は未完了。非同期完了時のGPU転送や解放の完全な予算制御も未完了。
コミット: f02ee1f8de31111f5507068a561b4eb204a1f691 / 6178f8e380f4b25364516317c613797fda9ab958 / 00e0d7653c1bd02808f305157238e76eb400c319 / a959dbf62c2c259844fb572384fecab87da09b28 / ffbe7fe591a70f05e88f1821565a19a296382c5d
### ㊴-3b-14〜16 待機優先度補正（実装済み）
optimization-request-queue.mjs は再登録時に初回待機時刻を維持し、priority + min(maxAgeBoost, waitingSeconds * agingPerSecond) の降順、同点は登録順とする。既定補正0。地形は毎秒2・上限30、建物は毎秒1・上限10（暫定）。建物の空キューでは予約しない。補正は予算を超過させず、飢餓解消を保証しない。高負荷継続時は詳細表示が遅延し得る。
コミット: 4aca3184918100e0f2f8eb604cbf674b268164f9 / 4bc26427ef8f281fc07125c55cf88e08c983497d / a62fbc184abc80ad25edf0f05e13c16b4c353ce5
### ㊴-3b-17 設計更新・残作業
全工程DEV限定。STAGE/PROD変更なし。回帰検査は登録済みだがActions合否未確認。次は待機補正の決定的時刻による回帰検査、Actions結果確認・修正、全対象要求の一括登録への移行、GPU転送・生成・解放の実測と予算制御、製品版と技術蓄積用の同等性検証。旧方式削除は検証後。Pixel 8aのFPS・50%負荷削減・表示品質は未測定であり達成を宣言しない。

### ㊴-3b-18〜41 分散要求・LOD遷移（実装進捗、未検証）
- 18〜22: 待機補正の回帰検査登録、Actions実行確認（合否未確認）、建物・植生の全対象要求登録と分散生成。
- 23〜31: 道路設備の区画索引再利用、30m区画単位の生成、進行方向優先、要求半径4区画・保持半径5区画（暫定）、遠景代替、共通BoxGeometry、遠景階段簡略化。遠景全域生成の負荷、階段形状の適合性は未検証。
- 32: optimizationLODTransition は ready=false で旧表示を保持し、ready=true で smoothstep(t)=t²(3-2t) を返す。既定250ms（暫定）。描画側は旧モデルを維持し詳細側の透明度を変化させる方式であり、厳密な相補クロスフェードではない。
- 33〜41: 道路設備、植生、建物、地形に双方向遷移と遅延解放を接続。再接近時は解放を中止または資産を再利用する。建物の半透明素材の復元、道路設備の反転時の連続性、地形の代替再生成負荷、共有マテリアル・テクスチャ所有権、マップ切替・古い非同期結果の解放を要検査。衝突データは表示遷移と独立。
- 適用範囲: map-studio-renderer.mjs の nearStream=1 試験経路。通常経路および技術蓄積用ビューアへの全面適用は未完了。全大陸の詳細モデル一括生成は禁止。大陸配置情報の取得と詳細生成を分離する。
- 主要コミット: 6350914a8ee697ebb8d9b3acf18b491968165bf7 / accb1513f2a5d34f5fe3c87edfa2e8c9ca23817e / b0e08067eb66616511d2c6316e927287eee57226 / 09dccc63bb35d9e91fd90b6296812e0646e78335 / 546610e23535d238488117ff5022cf161eb63f16 / 55c12189a4f80ea025711f6436090958fba1bcb3 / 79dd9773f218c200afbfa36c5b0ab16b8592d05d
### ㊴-3b-42 移行判定・旧方式廃止条件
DEV限定。Actionsで構文・既存回帰・LOD係数・再接近・世代切替・共有資産解放を検査し、不合格を修正する。Pixel 8aで同一経路・画質・条件の旧新比較を行い、FPS、p95/p99フレーム時間、描画数、三角形数、メモリ、ロード停止、突然出現、衝突を記録する。60FPSおよび負荷50%削減は目標であり未達成判定も含め実測で判断する。負荷指標の定義は比較前に固定する。GPU転送の実測・分割、遷移同時数の予算制御、共通APIへの全面移行は残課題。製品版と技術蓄積用の同等性、通常経路での動作、ロールバック可能性を確認し、承認後に旧方式を差分削除する。STAGE/PRODは変更しない。
