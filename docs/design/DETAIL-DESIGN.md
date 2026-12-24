### 2026-12-24 seam描画順・depthWrite修正の実画像検証
- SHA c7f43d70後のterrain regression Run 51549117862 completed success、実描画artifact 17753595406を取得しafter-overview.pngとafter-3d.pngを目視。エラー0、loadMs=1345、SwiftShader rafFps=9.4995（Android実機値ではない）。
- 俯瞰で遠景境界の階段状輪郭が依然残り、近景では剣士足元に四角い花畑パッチの明瞭な境界が残る。描画順/depthWrite変更だけでは写実境界未達。根本原因を描画順と断定しない。
- 次工程：地表曲線shaderのterrainCurveとseam実ジオメトリの一致、地形メッシュ頂点密度（4分割）と地形マスク解像度の一致、優先材質の複数方向境界処理を切り分ける。統合・公開・Android実機は未確認。旧環境変更なし。

### 2026-12-24 四隅のseam重複深度競合の修正
- 直前のviewer描画パス診断の回帰はSHA 368d5c4a、terrain regression Run 51548449472 success、REG04/05/07 success。groundは曲線PBR、seamは固定登録材質であることを確認。
- 原因候補：複数のseamメッシュが4-way junctionで交差し、depthWrite=trueのため先に描画された境界が後続の優先登録境界を隠しうる。描画順が登録優先度に基づかない。
- compile.mjsのseam geometryへseamOverlayPriorityを出力（SHA 95b85f66）。scene.mjsでseam meshのrenderOrder=100+priorityとし、元のground深度判定は保持しつつseam材質のdepthWrite=falseへ変更（SHA 6fbdcfe9）。placement-compile.test.mjsに4-way junctionの優先度引継ぎ・描画順・depthWrite回帰を追加（SHA c7f43d70）。
- terrain regression Run 51549117862起動（確認時queued）、REG04 Run 51549117868・REG07 Run 51549117878 queued。今回の実描画・統合・公開・Android実機は未確認。地形境界の自然な輪郭は未達の可能性があり、実画像で再評価が必要。旧DEV/STAGE/PROD/OW変更なし。

### 2026-12-24 viewer描画パス確認：固定材質原因仮説の訂正
- scene.mjsのterrainBlendMaterial呼出を確認。ground meshはterrainBlendMaterial(compiled,landMaterials)によるcurvedTerrainId使用の共通PBR材質を受け、seam meshのみterrainBlendMaterial(compiled,landMaterials,id,blendedMaterial)の固定登録材質を使用。前項の「ground batchが固定材質を使用する可能性」はこのviewerの通常経路では否定された。固定材質seamは透明な外側を持つ実ジオメトリの意図に沿うため、安易に削除しない。
- placement-compile.test.mjsへground/seam材質のviewerルーティングを守る回帰を追加。SHA 368d5c4af11c61c46f1afa516d8f09ea33660f37。
- 四角い輪郭の根本原因は未確定。次は曲線地表とseam固定材質の境界位置・z-fighting・4-way重複を実画像で比較する。今回CI/統合/公開未確認。旧環境変更なし。

### 2026-12-24 四角い境界の描画パス切り分け
- 実画像で四角い境界が残るためterrain-blend.mjsを精査。terrainSampleはfixedIndex!=nullのときcurvedTerrainId(cell)を迂回して固定アトラス材質をサンプリングする。compile.mjsは同一タイルを固定assetIdごとに地表batch化し、別にseam overlay batchを生成する。ビューア側が地表batchに固定assetIdを渡している場合、基礎地形の曲線判定が無効になる可能性がある（現時点では未確定）。
- placement-compile.test.mjsに固定材質迂回経路と地表・seam両batchの存在を検査する診断回帰を追加。SHA f540ac64c2e6a6e8929fb05b4ef4942411d7a636。
- 今回は実際のviewer呼出経路が未確認のため、見た目修正完了とは扱わない。次工程：viewerのterrainBlendMaterial呼出しのfixedAssetId引数を追跡し、固定材質batchと曲線マテリアルの優先関係を修正する。CI・統合・公開・Android実機は未確認。旧環境変更なし。

### 2026-12-24 四隅材質優先度修正後のCIと実画像確認
- SHA 270b2713 terrain regression Run 51546474623 success、REG04/05/07 success。SHA 15ab5676（2×2異材質回帰追加）terrain regression Run 51546655308 success、REG04/05/07 success。
- Run 51546655308 artifact 17752236474を展開してafter-overview.pngとafter-3d.pngを実際に目視。地形境界の大局的な輪郭は依然階段状、近景にも四角い花畑パッチの境界が見え、写実的な境界品質は未達。shaderの4方向優先判定が正常でも見た目の境界が解決したとは扱わない。
- metrics after: errors=[]、loadMs=847、rafFps=12.0795（GitHub CPU SwiftShader、Android実機FPSではない）。before: errors=[]、loadMs=1957、rafFps=9.9615。画面キャプチャは専用3Dビューアの実描画。
- 次工程：四角い近景パッチと階段状の遠景の原因を描画パスごとに特定。seamメッシュの重なり、ground shaderの材質ID切替、登録マップチップの基礎ジオメトリのどれが描画に寄与するかを切り分ける。DEV2統合・公開・Android実機は未確認。

### 2026-12-24 4-way junction登録マスタ連動の回帰テスト追加
- SHA 270b2713のREG04/05/07 Actions success。terrain regression Run 51546474623は実WebGL before/after描画ステップ進行中（最終結果未確認）。
- placement-compile.test.mjsに2×2の草地/登録優先花畑/岩場を組み合わせた4-way junction回帰を追加（SHA 15ab5676）。compiled.seamOverlayAssetId、4境界中2件の花畑隣接、花畑seam生成、有限頂点/整数indexを検査。旧環境変更なし。
- 実画像の交点形状品質、今回テストCI結果、統合・公開・Android実機は未確認。今後は交差点の材質とメッシュ重複を実描画で評価する。

### 2026-12-24 四隅のPBR材質優先順位の修正
- 原因：curvedTerrainIdは優先登録されたオーバーレイ材質について右・下からの侵入を先に処理していたが、左・上は一般fallbackへ落ちるため、4-way junctionで別材質に負ける可能性があった。
- terrain-blend.mjsはoverlayTerrainIdを上下左右の全4方向で一般fallbackより先に判定する。既存のown優先、曲線形状、uniform、登録マスタ参照を維持。shader cache key v16。SHA 07f65cc237ce83398290c5574c4a8ae32d52a2c0。
- placement-compile.test.mjsに4方向優先判定とfallback順序の静的回帰テストを追加。SHA 270b2713b379c08903790092dce3db71b128a46d。
- 今回のCI、実描画、統合、公開、Android実機は未確認。複数の優先度タイルの組み合わせや交差するseamメッシュのジオメトリ改善は別課題。旧DEV/STAGE/PROD/OW変更なし。

### 2026-12-24 オーバーレイ優先度の回帰成功とshader命名整理
- seamOverlayPriorityマスタ連動変更に対するterrain regression Run 51545967344のjob 159306087734 success、REG04/05/07 success。既存テストは通過したが4-way junctionの見た目合格を示すものではない。
- terrain-blend.mjsのflowerIndex/flowerTerrainIdをoverlayIndex/overlayTerrainIdへ一般化、PBR customProgramCacheKeyをv15-registry-overlayへ更新（SHA 8ad7caac）。placement-compile.test.mjsのGLSL uniform検査も同名へ更新（SHA ca19d3c7）。固定IDを再導入しない。
- 新命名変更後のCI・実描画・DEV2公開は未確認。次工程は四隅の複数seam交差とshader材質判定の実描画修正。旧DEV/STAGE/PROD/OW変更なし。

### 2026-12-24 境界オーバーレイ優先度のオブジェクトマスタ一元化
- 原因：compile.mjsのseamソース判定にMAP_TILE_SEAMLESS_FLOWER_MEADOWという固定IDが埋め込まれ、共通オブジェクトマスタを唯一の管理起点とするDEV2規則に違反。PBR shader側にも同固定ID lookupが残っていた。
- 変更：registry.jsonの花畑にseamOverlayPriority=10を登録（SHA 1bf9dd1e）。compile.mjsは隣接する両登録オブジェクトのseamOverlayPriorityを比較し、優先度が高い側をオーバーレイ材質とする（SHA dacfb212）。compilePlacements出力にseamOverlayAssetIdを追加（SHA bf3d00d8）。terrain-blend.mjsはこの登録IDをアトラスlookupに使用（SHA eda05fab）。回帰テストのshader lookupと4方向花畑fixtureを登録優先度方式へ変更（SHA 75c8404b、9f3175ce）。
- 既存の2D配置・旧環境は変更しない。今回の優先度は1種類の登録タイルを対象とする段階であり、複数優先度タイル同士のshader選択・4-way junctionの重なり問題は未解決。CI terrain regression Run 51545967344起動済み、結果・実描画・統合・公開は未確認。

### 2026-12-24 第二調波導入後の実画像評価
- Run 51544695754のartifact 17750858916を展開し、after-overview.pngを目視。草地・岩場・雪面・花畑等の境界はまだ階段状で、第二調波の追加のみでは写実的な境界品質の受入基準未達。追加の曲線振幅増加だけでは解決しないため、四隅のseam帯同士の交差・重なりとground shaderの材質判定を優先調査する。
- after metrics: errors=[]、loadMs=2276、SwiftShader rafFps=7.429（Android実機FPSではない）。before metrics: loadMs=3643、rafFps=6.861。画像はDEV2の実際の3DビューアをCIでレンダリングしたもの。
- 旧DEV/STAGE/PROD/OW変更なし。次工程：2×2異材質交差の描画検証、共通オブジェクトマスタに基づく境界優先順位の一般化、四隅の重なり解消、再描画比較。DEV2公開・実機は未確認。

### 2026-12-24 第二調波曲線の回帰実行結果
- SHA eda93380のterrain regression Run 51544695754 success、REG04 Run 51544695749 success、REG05 Run 51544695850 success、REG07 Run 51544695757 success。成果物 dev2-real-map-comparison artifact 17750858916 を取得。
- 今回のコミットに対応するDEV2統合workflowと大陸実描画workflowの成功は未確認。Actionsの地形回帰成功は形状品質の最終合格を意味しない。四隅の接続点・ジャギー・花畑の自然な輪郭は実画像で追加評価が必要。公開反映とAndroid実機も未確認。

### 2026-12-24 境界の有機的曲線改修（第二調波）
- 実描画after-overview.pngの地形境界には直線・階段状の輪郭が残る。単一の広い曲線のみでは自然な起伏が不足。
- compile.mjsのseam輪郭に低周波第二調波 +.04*sin(2*pi*t+ax*.73-az*1.11)を追加し、sin(pi*t)^2の包絡線で端点変位をゼロに維持。48分割の既存メッシュ・2D配置・共通オブジェクトマスタは維持。SHA 38d728d8ff61b8ff4769b26cb581b6ce4f06b19a。
- terrain-blend.mjsのterrainCurveにも同一の第二調波を追加し、GLSL PBR材質境界とseam幾何を一致。shader cache key v14。SHA 02c6328c3d7b772daf67b4773204f8549865fc31。
- placement-compile.test.mjsに位相一致、端点接続、隣接サンプルの滑らかさ検査を追加。SHA eda93380c5af51be93d1551e48c13d7cc4feb3af。
- CI terrain regression Run 51544695754起動済み、結果未確認。DEV2統合・実描画・公開・Android実機の検証も未確認。輪郭の見た目が改善したとは未判定。

### 2026-12-24 花畑uniform修正の最終Actionsと実描画評価
- uniform方式SHA 02618ac3のcontinent Run 51539995947 success（以前のGLSL fragment '$' compile error解消）、integration 51539996077 success、map preview 51539996001 success、REG04/05/07 success。terrain regression 51539996030は廃止方式の旧テストによるfailure。テスト置換SHA f51090a5のterrain regression Run 51540156526 success、REG04/05/07 success。
- Run 51540156526の成果物17749077107を取得しafter-3d.png/after-overview.pngを実際に目視。花畑の黄色い領域は不規則な輪郭を示すが、近景の縁と俯瞰の地形境界には階段状の輪郭が残る。写実品質は未達。metrics: errors=[]、after loadMs=1573、SwiftShader rafFps=9.4176（Android実機FPSではない）。
- 次工程：曲線輪郭のジャギー/4-way junction処理を改善し、実描画比較で受入判定。DEV2 Pagesの最新反映とAndroid実機は未確認。

### 2026-12-24 花畑GLSL修正の追補（uniform方式）
- GLSL埋め込み定数の誤展開を根絶するため、terrain-blend.mjsはflowerTerrainIdをshader.uniformsへ渡す方式へ変更。SHA 02618ac33b2b9da70c95a2824b67bfc863911e0f。
- 同SHAのterrain regression Run 51539996030は失敗。原因は旧回帰テストが廃止したJSテンプレート展開方式を要求したため（not ok 16）。uniform契約検査を追加SHA cb96d61af5ddc0ac22ee23c6e3c1976a390edaf5、旧検査を置換SHA f51090a5db0ee3996d2239329eea5d9ce19745ac。
- CI再実行結果・実WebGL描画・DEV2公開反映は未確認。実機確認も未実施。

### 2026-12-24 花畑シェーダーコンパイル失敗の修正
- Run 51536034980のcontinent batchでRender actual registered area viewers失敗。ログにFRAGMENT ERROR: 0:294: '$' invalid character / '{' syntax error。GLSLソースに \${flowerIndex.toFixed(1)} が文字列のまま渡されていた。terrain regression 51536035235とintegration 51536035041はsuccessだったが、continent実描画で発覚したため3D品質の成功とは扱わない。
- 対応：terrain-blend.mjsの花畑材質indexをGLSL uniform float flowerTerrainIdとして供給。shader cache key v13。SHA 02618ac33b2b9da70c95a2824b67bfc863911e0f。
- 再発防止：placement-compile.test.mjsでuniform宣言・設定および不正な定数埋め込みを静的検証。SHA cb96d61af5ddc0ac22ee23c6e3c1976a390edaf5。
- 新Actions：terrain regression 51539996030、continent 51539995947、integration 51539996077など起動確認。成功・実描画・公開は未確認。

### 2026-12-24 花畑GLSL実描画コンパイルエラー修正
- 前回SHA 8aca0f6fのterrain regression Run 51536035235 success、DEV2 integration 51536035041 success、REG04/05/07とpreviewもsuccess。ただしcontinent Run 51536034980の「Render actual registered area viewers」はfailure。WebGL fragment shaderのline 294でERROR invalid character '$' / '{'。
- 原因：terrain-blend.mjsのGLSLテンプレートにconst float flowerTerrainId=\${flowerIndex.toFixed(1)};という文字列が文字通り埋め込まれていたため、数値へJS展開されなかった。
- 修正：GLSLテンプレート式を正しく評価する構文へ変更、cache key v13。SHA 065abcc2c9063cc09016e2829ae26ca99d55b7e3。静的回帰テストSHA c332033351bae8594eb0b3cdb6742f8cfa7ef95f。CI・実描画・公開結果は確認待ち。

### 2026-12-24 花畑逆方向の地表PBRシェーダー整合
- 原因：compile.mjsの花畑seamは右/下側から左/上の隣接地形にも曲線メッシュを延ばすが、terrain-blend.mjsのcurvedTerrainIdは左/上のIDだけを調べており、ground面のPBRマテリアル選択がseam輪郭と不一致だった。
- 修正：terrain-blend.mjsでオブジェクトマスタ由来のmaterial ID lookupから花畑アトラスindexを解決。right/bottom隣接が花畑なら1.-terrainCurveを使って同じ輪郭で花畑PBRを選択。花畑自身は他材質に置換しない。shader cache key v12。SHA 8aca0f6f11fcbf90d4ce89e4258fdfd6465c71f3。
- 回帰：placement-compile.test.mjsに右/下参照・曲線式・花畑優先の静的検査追加。SHA 238c88a32bc437503316ebe5ffd7b00d0fc69f4b。
- 起動確認：修正SHAのDEV2 integration Run 51536035041、terrain regression 51536035235等7 workflowsがqueued/in_progress。成功・公開・実描画・Android実機は未確認。花畑以外の多材質4方向境界は今後の課題。

### 2026-12-24 花畑4方向オーバーレイのCI・実描画評価
- 初回実装SHA d767b2e0のterrain regression 51533744888 success、integration 51533744635 success、ただしcontinent 51533744738 failure（途中コミットの新規テスト「flower meadow seam overlays neighboring ground from either tile direction」検査頂点選択の誤り）。修正SHA cca98c2dのterrain regression 51533793080 success、REG04/05/07 success。大陸構造バッチの修正版再実行は未確認。
- 実描画成果物17746553991を取得・展開してafter-3d.png、after-overview.pngを実際に目視。花畑の輪郭は曲線状だがジャギーと境界の階段状切替が残る。描画errors=[]、after loadMs=1752、SwiftShader rafFps=8.00（Android実機性能ではない）。写実的な継ぎ目の受入基準は未達。
- 次工程は曲線の地表shader側のID判定と逆方向オーバーレイの整合、四方向接続点の曲線形状を修正する。特にcurvedTerrainIdは左/上しか参照していないため、花畑が右/下にある場合のshaderとgeometryの一致を調べる。実機・公開サイト目視未検証。

### 2026-12-24 花畑の双方向曲線オーバーレイ
- 最新erindor-layout.jsonの登録配置を直接集計：全1200配置のうちMAP_TILE_SEAMLESS_FLOWER_MEADOWは18件（以前の118件報告は誤り）。花畑の異材質接続は左17、右18、上17、下17辺（配置座標の直接集計）。
- 原因：compile.mjsのseamは常に左/上のassetIdをソースとして右/下へ伸ばしていた。花畑が右/下にある場合は他材質が花畑へ侵入し、花畑の輪郭を意図どおり自然に外側へ延ばせなかった。
- 対応：花畑が接続辺の右/下にある場合はsourceを花畑へ反転し、offset[-reach,.08]で隣接側へ曲線メッシュを伸ばす。左/上の場合は従来どおり。SHA d767b2e0a9dbcf7e3e37a9fc7ede3917ab2a2d95。
- 4方向の接続について花畑がソースになることと外側の曲線到達距離を確認する回帰テスト追加SHA 35b2756aeafba047d9c3dd655893231396e17020、検査頂点の修正SHA cca98c2d9e387e65767ce821464638314a5e902b。
- CI・実描画・公開は未確認。花畑以外の材質境界や4-way junctionの見た目は別途評価する。既存マスタIDと2D配置は変更していない。

### 2026-12-24 黄色いパッチと2D配置の照合
- PBRアトラス順序固定SHA 9d5877e4968648dd9ab18498437cbf542bd6353の7 Actionsすべてsuccess、テストSHA 83c6f3cb92e30b4cbb496bf0f8c3c57439e8c975の4 Actionsすべてsuccess。地形回帰Run 51528855711、成果物17744748922を実取得しafter-2d.png/after-3d.png/after-overview.pngを目視。
- 2D画像の凡例に「花畑 118」件が存在。registry.jsonの登録花畑はMAP_TILE_SEAMLESS_FLOWER_MEADOW（texture: dev2-modules/objects/map-tiles/generated/flower_meadow.webp）。3D近景の黄色いパッチはこの別素材の配置に由来する可能性が高い。草地grass.webpの8x8診断では黄色優勢領域0件。したがって黄色い矩形を草地テクスチャ不良と断定する従来仮説は撤回。
- 3D画像では黄色い領域の直線的な切替と俯瞰の階段状境界が依然として残る。次工程は2D花畑セル位置と3D material IDを定量照合し、花畑→草地の曲線オーバーレイを検証する。実機FPS未検証。SwiftShader after loadMs=1330、rafFps=9.37、errors=[]。

### 2026-12-24 草地パッチの診断とPBRアトラス順序の安定化
- Run 51525476613 success。登録grass.webpの8x8平均RGBは概ね(66〜71,90〜94,38〜42)、yellow_dominant_blocks=[]。元画像内に大きな黄色優勢の矩形は検出されない（局所模様は未判定）。
- terrain-blend.mjsのアトラスID順がmaterials Mapの挿入順に依存し、scene.mjsではGLB読み込みをPromise.allで並列実行していた。ロード完了順によりID→アトラスセル対応が変わり得るため、idsをsortして決定的にした。SHA 9d5877e4968648dd9ab18498437cbf542bd6353c。これは再現性向上であり、黄色パッチの原因確定ではない。
- 静的回帰テスト追加SHA 83c6f3cb92e30b4cbb496bf0f8c3c57439e8c975。CI・実描画・公開は未確認。今後はwalkCellsの地表ID分布と見た目の矩形の位置対応を検証する。

### 2026-12-24 登録草地元画像の数値診断
- Run 51515989312 success。草地grass.webpは1024x1024、左右端RGB平均差9.46/255、上下端9.33/255。端の非一致はあるが、これだけで画面内の黄色い矩形パッチを説明できるとは限らない。
- scene.mjsは登録GLBの最初のmap付きPBR材質をcloneし、terrain-blend.mjsがground用のmap/normal/roughnessアトラスを生成。古い手続き型texture generatorの出力ではない。
- 追加診断：元画像を8x8ブロックに分割して平均RGBをログ出力し、黄系優勢ブロックを検出する。workflow SHA fdf9b9ddf1a898b801e7fa326f1a458eb445cfe0。元画像そのものに黄色い広域パッチがあるかを切り分ける。CI未確認、材質未変更、公開未変更。

### 2026-12-24 登録済み草地テクスチャの原因分離
- registry.jsonでMAP_TILE_SEAMLESS_GRASSの登録済み画像dev2-modules/objects/map-tiles/generated/grass.webp、GLB dev2-modules/objects/map-tiles/glb/grass.glb、materialSource=Grass001、license=CC0-1.0を確認。現在のscene.mjsは登録GLBのPBR mapを抽出してアトラスに格納。terrain-textures.mjsの旧手続き型生成器は今回の登録GLBの元画像とは別。
- .github/workflows/dev2-terrain-regression.ymlにPillowで実際の登録grass.webpを開き、画像サイズと左右・上下端のRGB差平均を測定する診断工程を追加。コミット728f7f271195fb313a77f93a0178f44bf86e1fd3。原因未確定のため画像の自動書換えは行わない。
- CIの診断値・実描画・公開結果は未確認。端差が大きければ元画像の非タイル性、端差が小さければGLB材質・アトラス・セル配置を優先して調べる。

### 2026-12-24 ミラーUV実描画の検証
- b17223c6583dbd5db050b8eae39412a61c3f754cの7系統Actions（地形回帰51514922354、プレビュー51514922430、統合51514922346、REG04/05/07、大陸）すべてsuccess。追加テスト4d642a741c7292ea2e2855c349457d772d154209の4系統もsuccess。
- 回帰成果物17738788218を取得しafter-overview.png、after-3d.pngを目視。草地内の黄色い矩形パッチと川沿いの階段状境界は残存し、写実化の受入基準は未達。ミラーUVのみでは修正不十分。
- SwiftShader after loadMs=1534、rafFps=9.49、errors=[]。実機FPSではない。成果物のbefore/afterはビューアビルドが異なるため、単純な同条件の画質・速度比較として扱わない。
- 次工程：登録元PBR画像内の黄色い矩形模様と、テクスチャの描画方法を検査して原因を分離。既存マスタの資産参照を維持する。

### 2026-12-24 地表内部の四角いUV反復境界を改善
- 原因候補：terrain-blend.mjsのPBRアトラスは地表座標terrainXZ/4のfractで反復し、画像端の色が一致しない場合に4m間隔の矩形境界が発生する。異材質境界とは別系統。
- 対応：fractをmod(terrainXZ/4,2)に基づく鏡面反転反復（1-abs(phase-1)）に変更。隣接テクスチャの端値が連続し、登録済みalbedo/normal/roughnessを同じUVで採取する。SHA b17223c6583dbd5db050b8eae39412a61c3f754c。
- 回帰：placement-compile.test.mjsにミラーUV反復の静的テスト追加。SHA 4d642a741c7292ea2e2855c349457d772d154209。
- 制限：UVの値連続性は改善するが導関数は反転点で不連続。元画像自体の矩形模様、異材質の四角い境界、実機GPU負荷を必ず実描画で別途評価する。CI・公開・目視は未検証。

### 2026-12-24 曲線PBR地形のCI・実描画検証結果
- 地形回帰Run 51512591396 success、追加回帰Run 51512605264 success、統合Run 51512710756 success。統合ジョブの「Request immediate DEV2 Pages publication」もsuccess（ただし公開サイトでの目視反映は未確認）。
- 回帰成果物17738182431をダウンロードし、after-overview.pngとafter-3d.pngを実際に確認。俯瞰で川・草地・岩の境界に階段状の切替が残り、近景の草地にも黄色がかった四角いパッチが残存。見た目の受入基準は未達。
- 曲線材質シェーダーと重ねメッシュの処理は動作しているが、根本的な矩形パッチは登録元の地表テクスチャ／地表メッシュ材質にも存在する可能性がある。次工程は原因を分離して検証し、同材質のセル内パッチと異材質境界を別々に修正する。Android実機未検証。

### 2026-12-24 PBR曲線修正の統合トリガー欠落を修復
- 原因：.github/workflows/dev2-integrate.yml のpush.pathsにterrain-blend.mjsがなく、PBRシェーダー単独変更60129ccfで統合Actionsが起動しない。プレビュー・回帰の成功だけではDEV2公開へ反映できない。
- 対象：.github/workflows/dev2-integrate.yml。dev2-modules/objects/map-studio/terrain-blend.mjsを監視対象に追加。コミット703aa7ab42216e30a5dac4da3fa72c542d39d28d。統合・公開は新Actions結果の確認が必要。
- PBR曲線変更60129ccfのプレビュー/REG05/REG07成功を確認、地形回帰のソフトウェア描画実行中。実描画評価・実機確認は未了。

### 2026-12-24 PBR地表の材質境界を大曲線へ同期
- 原因：terrain-blend.mjsの地表材質選択はfloor(terrainXZ/terrainCell)でセル単位の矩形境界に固定され、幾何シームだけ湾曲しても四角い色パッチが残る。
- 対応：terrain-blend.mjsにcurvedTerrainIdを追加。左・上に接する異材質の登録IDを調べ、シームと同じsin²包絡の0.28セル＋大曲線の輪郭内で元の材質IDを選ぶ。地表PBRのalbedo/normal/roughnessすべてが共通の選択関数を通る。存在しないIDを創作せず、共通登録材質のみ参照。shader cache keyをv9へ更新。コードSHA60129ccf30c98c53ddadba157354e0f455471378。
- テスト：placement-compile.test.mjsに曲線材質選択の静的回帰を追加。SHA1751322238112d71ca5c7b3631c889a81b1c164e。
- 注意：この方式は既存の左・上方向シームと対応する。交点の優先順位、Shaderコンパイル、実描画、統合・公開、Android性能は新CIと画像で未検証。角・黒線が残れば追加改修する。

### 2026-12-24 大曲線輪郭の数値回帰
- 大曲線変更e0fc9f997b8e75f3e86ff5ebf273a3acde706af3のActions 7系統すべてsuccessを確認（地形回帰51511390550、統合51511390544ほか）。実描画成果物17738135721を取得して目視。曲線の改善は限定的で、俯瞰の階段状境界と近景の矩形パッチは残る。
- 追加テスト：placement-compile.test.mjsに、1セル境界48分割の両端到達幅0.28セル、中央湾曲の張り出し0.12セル超、隣接分割の変位0.04セル未満を検証。コミット55397583bd15bae1b21f17d7ff5bb64d4590d9d4。
- 今回の追加テストのCI・公開は未確認。メッシュ帯だけでなく地表材質の矩形パッチを解消する実装が必要。

### 2026-12-24 境界輪郭を大きな曲線へ変更
- ユーザー指示：細かいギザギザではなく、マップチップ端を大きくゆるやかな曲線にする。隣接材質側へ草地などを重ね、存在しない部分はポリゴンを作らない。
- 原因：従来の2周期・4周期の細波は輪郭の大局的な直線性を解消できず、俯瞰で階段状に見える。
- 対象：dev2-modules/objects/map-studio/compile.mjs。細波を撤去し、sin²(πt)包絡の1つの大きな湾曲（0.18+0.075 sin(πt+位相)セル）へ変更。端点到達幅0.28セル、48分割、端点一致、材質登録元、非ポリゴン部分の透過扱いは維持。
- コードSHA：e0fc9f997b8e75f3e86ff5ebf273a3acde706af3。今回のCI・統合・公開・実描画は未検証。角の交差部の品質は別途確認。

### 2026-12-24 48分割・0.28セル版の実描画評価
- 修正後テストコミット752a85e603e16944684a89f56047723440aab163の地形回帰Run 51510926259はsuccess。REG04/REG05/REG07もsuccess。直前のbfc1e292単体Run 51510915976は旧32分割テストの期待値396と48分割メッシュの実値588が一致せず失敗し、752a85e6でテスト修正後に解消。
- GitHub Actions実描画成果物17738005386のafter-overview.png、after-3d.png、metrics.jsonを取得して目視。俯瞰の地形境界は依然として階段状で、近景の草地に明瞭な矩形の材質パッチが残る。写実的境界の受入基準は未達。
- SwiftShader計測（Android実機FPSではない）：after loadMs=1178、rafFps=12.19、errors=[]。比較before loadMs=1992、rafFps=11.09。速度の端末一般化は禁止。
- 根本課題：直線グリッドの地表と幅一定の片側シームだけでは、角・複数地形の交点・同材質内の矩形テクスチャ差を解消できない。次工程は共有境界ポリゴン／角交点の連続形状と材質パターンの再設計。旧環境変更禁止。

### 2026-12-24 地形継ぎ目の同材質・四方向勾配回帰追加
- 対象：dev2-modules/objects/map-studio/placement-compile.test.mjs。2×2の同材質配置ではシームを生成しないこと、2×2異材質交互配置・高低差付き四方向交点では生成メッシュの頂点・法線・UV・インデックスが有限かつ整合することを追加検査。
- コミット：87f446db1f574a5cfd50e8a7cd2686e8d9496ffd。
- 本追加テストのCI実行結果未確認。交点の見た目・黒い破線の除去・Android描画品質は自動幾何検査のみでは保証できないため未解決扱い。

### 2026-12-24 境界直線の被覆範囲拡大
- 実描画の旧比較成果物17736567183（after-overview）を取得して確認。大陸俯瞰で色面が矩形状に切り替わる箇所が残り、写実品質未達。
- 対象：map-studio/compile.mjs。異材質境界の上書きメッシュを32→48分割、外側の到達幅を0.19→0.28セルに拡大。輪郭端点固定・元の登録材質・透明部分をメッシュ化しない原則を維持。コミット bfc1e292da6f44000cb8b4f2dca603d3c8dd8f0c。
- 対象：map-studio/placement-compile.test.mjs。48分割と0.28セルに合わせ、連続する境界の端点一致テストを更新。コミット 752a85e603e16944684a89f56047723440aab163。
- 先行修正7bf166baの7 Actions、先行回帰テスト22963d86の4 Actionsはすべて成功。
- 今回の2コミットについてActions・統合・Pages反映・実描画の比較・実機性能は未確認。なお複数異材質の交点と地形素材自体の矩形パターンは追加改修が必要。

### 2026-12-24 継ぎ目端点の自動回帰検証追加
- dev2-modules/objects/map-studio/placement-compile.test.mjs に2×2配置で連続する異材質境界の内側・外側端点一致、固定端点到達幅、有限頂点を検査するテストを追加。
- コミット：22963d865dd093c06bed6f560cc389e94779657f。
- 先行修正7bf166baのActionsは確認時点でプレビュー・REG04・REG05が成功、残4系統実行中。新規テストのActions実行結果、画像検証、DEV2公開は未確認。実描画の黒い破線・四角い境界は未解決扱い。


### 2026-12-24 DEV2 継ぎ目端点の連続性修正
- 原因：compilePlacements の継ぎ目輪郭波形は位置依存の位相を持ち、t=0/1でも変位がゼロにならないため、隣接する継ぎ目チップの角で端点不一致・突起が発生し得た。
- 対象：dev2-modules/objects/map-studio/compile.mjs。sin(πt)^2 の包絡線で変位を制限し、端点の到達幅を0.19セルに固定。32分割、不透明部分のみのメッシュ化、既存マスタ由来の材質選択を維持。
- コードコミット：7bf166bae29ad9471ae6ac481bf5a64eb6b516e5。
- 直前コミット5ae45384のActionsは7系統成功（大陸構造51508281509・地形回帰51508281560もsuccess）。大陸実描画artifact 17736825640の存在を確認したが、画像内容は未取得・未確認。
- 本修正のActions、DEV2統合・Pages公開、Android実描画は未検証。黒い破線、四角い境界、PBR写実品質の解消は未判定。特に傾斜と複数境界の交点は実描画回帰が必要。

### 2026-12-23 Android 3Dビューア空表示・不要な流水音UI
- Android実機画像で3Dビューアに空背景のみ、地形・人物が見えないことを確認。2D→3Dプレビューの `walkCells:[]` が不正なデータ接続であることを確認。
- `dev2-modules/objects/map-studio/index.html` SHA `dbbe21cf9c52a882079a6953548dd51bd50f3e77`：2D配置から96×72の歩行セルと配置高さを構築し、3Dデータに含める。
- `dev2-modules/objects/map-studio/viewer.html` SHA `1a589455770a529a9bf6f4e83046bcc094b0296e`：不要な流水音試験ボタンを非表示。
- 注意：`scene.mjs` は旧地形描画を明示的に無効化しており、地形GLBのロード成功は未検証。上記修正のみで空表示解消とは断定しない。DEV2統合・公開・実機再確認未完了。

### 2026-12-23 2D試験マップ初回自動配置の修正
- Android実画面で配置0件を確認。原因は2D試験マップがボタン押下時のみ生成され、初回ロードで自動配置されなかったこと。
- `dev2-modules/objects/map-studio/index.html` 修正SHA `e3a9c43719b1ff404fcde56188679c2d164c0b02`：保存済み配置が空で削除抑止フラグがない初回起動時にbuildSampleMap()を実行。既存配置は維持し、全配置削除時は自動復元しない。
- GitHub Actions dev2-integrate run 51350085003 起動確認（確認時queued）。統合成功・公開・Android実表示は未確認。

### 2026-12-23 2Dマップ試験配置（街道・山・洞窟入口）
- 依頼：3D直生成ではなく2Dマップエディタ上で配置すること。未登録オブジェクトを捏造しない。
- `dev2-modules/objects/map-studio/index.html` コミット `dc08b34e113024b7fee669e2962eb16bcd80aecc`：登録済み草地・森林地面・土・石畳・岩・崖を使う96×72の2D試験配置生成ボタン追加。東側の山岳標高、蛇行街道、崖で囲む洞窟入口の平面配置を生成しlocalStorageへ保存。既存配置があれば置換確認。分類表示も共通registry.jsonを起点とする。
- 洞窟は入口を示す2D配置のみで、内部空洞・洞窟3Dモデルは未登録につき生成しない。標高は配置レコードに保持するが地形連続性・歩行判定は未検証。
- 未検証：DEV2統合・公開、Androidでの2D描画、3D変換。旧環境変更なし。

### 2026-12-23 2Dマップ配置の共通オブジェクトマスタ一元化
- ユーザー指摘：存在しないオブジェクトは表示しない。個別画面の固定候補は廃止し、共通オブジェクト一覧を唯一の管理起点とする。
- `dev2-modules/objects/map-studio/index.html` 修正コミット `b32e623b056aefab0bebdbf77a8fab3f66f6236a`：`registry.json` の分類から選択UIを動的生成。map_tile固定フィルタを廃止。削除/廃止/無効化・モデルパス欠落を除外。候補は未承認と明記。
- dev2-objectsのGit treeとregistry.json照合時点で21件の登録候補すべてにモデルパスが存在。実GLBのロード成功、材質・承認、3D配置、Pages公開は未検証。
- 残課題：3D側のcandidate限定フィルタ、モデル承認状態と配置可能状態の厳密統一、2D→3Dの歩行セル不足、公開・実機検証。登録マスタ自体は無断削除しない。

### 2026-12-23 DEV2マップ初期化構文エラーと地形試験復旧
- ユーザーAndroid画面で「Uncaught SyntaxError: Illegal return statement」を確認。原因：`dev2-modules/objects/map-studio/viewer.html` のtype=moduleスクリプトのトップレベルtryブロック内に `return;` があり、JavaScript構文として不正。
- 修正コミット `826eebd0081f28efb75ed292a9de6d06d51900ef`：不正returnを削除し、マップ未保存時に96×72セルの草地・岩・斜面・山岳勾配・曲線街道・洞窟入口予定地を試験生成して既存showMapへ渡す。
- `index.html` の2D配置候補は `registry.json` の `categoryId==='map_tile'` かつ `surface.repoPath` がある有効登録物に限定され、全カテゴリは未表示。分類階層を含む全資産配置は別途実装が必要。
- 未検証：GitHub Actions、dev2統合・Pages公開、Android実描画、歩行可能な斜面・洞窟内部空洞・衝突。洞窟は入口予定地のみで完成扱い禁止。旧環境変更なし。

### 2026-12-23 流水ASSYの3Dプレビュー実接続
- `dev2-modules/objects/map-tiles/preview.html` SHA `4e0258889e90d74050736f1f401f37ac0e5d2b6a`：`ASSY_WATER_FLOW_001.json` の4プリセットを読込。川幅・流速を地形の掘り込み、水面メッシュ、泡の移動速度、UVアニメーションに反映。材質選択は独立維持。川幅スライダーを追加。幅35mの大河は12mプレビュー領域で最大幅にクリップする。
- 同ファイル SHA `3498f9839098dd83bfcb9644441ad0fd4f128237`：静水は泡の移動を非表示、泡を流路内に制限。
- これにより流水ASSYの**描画パラメータ接続**を実装。物理・音量連動・2D→3D本編配置・実機表示は未接続または未検証。公開Actions結果は要確認。

### 2026-12-23 地形から独立した流水ASSY定義
- `dev2-modules/objects/map-tiles/ASSY_WATER_FLOW_001.json` SHA `333e1a2f8731751a4899b0d97611666ba2007e90`：水面/流路/泡/流水音/物理の5部品、上流・下流・支流接続、地形高さ・材質の任意参照、幅の異なる4プリセットを定義。未承認、描画/物理の実装未接続。
- `dev2-modules/objects/registry.html` SHA `83250b9f20a055ce85588ec4e2d355eaa116c4f9`：ASSYを中央オブジェクト一覧に未承認候補として表示。プレビューは従来川形状の参照でありASSY専用レンダラではない。
- `tests/map-tile-registry.test.mjs` SHA `3c5430dca76c13ef3dcd5e0e8a1cd4f238c49a49`：部品数・地形独立・川幅プリセット検証追加。
- 次工程：ASSYパラメータを個別ビューアと2D→3D変換へ接続、音源・物理の実装、公開実機検証。旧環境変更なし。

### 2026-12-23 流水視認不可・診断表示追加
- ユーザーがSHA `a13e5b78` 後も「流れてない」と再報告。CI成功はWebGL描画・実機の動きの証拠にならない。
- `dev2-modules/objects/map-tiles/preview.html` SHA `cd1b1c1f9cdd697e45998a38d41807d62eb44c70`：画面左上にアニメーション稼働秒数・水流ON/OFF・川モードを表示。稼働秒数が進まない場合は描画ループ停止／古い公開／実行エラーの切り分けが可能。
- 公開URLの最新反映と実機表示は未検証。ユーザーの表示画面が個別マップチップか本編マップビューアかも要特定。実際の流水描画は未解決扱いを維持。

### 2026-12-23 流水が視認できない問題への修正
- ユーザー実機報告：水面が流れて見えない。原因候補：従来の128pxノイズ模様が均質でスクロール量も小さく、動きが視認しにくい。実機原因は未確定。
- `dev2-modules/objects/map-tiles/preview.html` SHA `a13e5b78c9c22f9d45d65a423ec473bf2912f646`：水面UV移動速度を0.14→0.45へ増加し、28個の白い泡状流線をInstancedMeshで追加。川の勾配 `height=-z*0.13` に対し、泡を下流 +Z に毎秒2.1m相当で移動。河道の湾曲に追従。地形再生成時のジオメトリ・マテリアル解放も追加。
- 未検証：公開反映、実機の動き・水面との重なり、長時間性能。正式流体物理は未実装。

### 2026-12-23 川の流向視覚化・メモリ解放
- UV対応GLB再生成Actions run `51270961127` success。REG04/05/07と地形回帰も同SHAでsuccess、統合は確認時点でin_progress。
- `dev2-modules/objects/map-tiles/preview.html` SHA `f0a5dfe06b1bd5cc3bda544a9a4cfcf2b0fcb028`：川の水面に128x128軽量テクスチャを追加し、UVオフセットを時間で移動させ下流方向の流れを可視化。波の上下動と併用。
- 同ファイル SHA `ddb9c2032498b17a31daac05cbbc52dc6d6c0d3a`：材質・形状変更時に水面テクスチャGPUリソースをdispose。
- 物理流体・本編接続・原画WebP・実機検証は未完了。流向と勾配は視覚上の試験であり、現地形との実機整合は要確認。

### 2026-12-23 GLB16件実生成成功・個別ビューア読込
- Actions run `51270582858` completed success。`dev2-modules/objects/map-tiles/generated-glb/` に候補GLB実ファイルが存在することをGitHub contentsで確認。生成候補は正式原画復元ではない。
- `dev2-modules/objects/map-tiles/preview.html` SHA `8ac238d239aedd2de632775936e24e1a4256a1a6`：GLTFLoaderで実GLBを読み込み、斜面表示のgeometryを置換。読込失敗時は手続き型メッシュにフォールバック。非同期競合防止、川・崖などは従来の試験用形状を維持。
- `dev2-modules/objects/map-tiles/build_tile_glb.py` SHA `7718eacba178b06b6b978adf5797faca7c46ffa6`：GLBにUV属性を追加し、候補テクスチャを貼れるように改修。更新後の再生成・CI検証は別途確認が必要。
- 未解決：原画ベースのリアル画像16枚、本編共通物理/音源/アクション接続、Pixel実機確認。

### 2026-12-23 16マップチップGLB候補生成バッチ
- `dev2-modules/objects/map-tiles/build_tile_glb.py` SHA `db7bd01b8da1fe7e5d361aa1738fd3f9ae8d8b2f`：標準ライブラリのみで16種類の手続き型地形候補をglTF 2.0 GLBとして出力。24分割、共有頂点、三角形インデックス、未承認manifestを生成。**実原画の再構成や正式テクスチャを含む完成品ではない**。
- `.github/workflows/dev2-map-tile-glb.yml` SHA `d8c458043745dbaed211fc44e2884ad00d421150`：dev2-objects限定、生成・GLBヘッダ/バイト数/件数検査・候補を同ブランチにコミットするワークフロー。push/手動起動対応。
- `dev2-modules/objects/map-tiles/tile-registry.json` SHA `52446ca5e6dffb90692dbd71a11bfe0538881598`：候補GLBパスを16件に接続。Actionsが成功して実ファイルがコミットされるまで生成済みとみなさない。
- 未完了：GLB実生成run確認、個別ビューアへのGLB読込、原画由来WebP、音・物理の本編統合、公開・実機検証。

### 2026-12-23 マップチップCI実行接続・説明整合
- `.github/workflows/dev2-terrain-regression.yml` SHA `df5bfb79ea8544f85a7f6e981d6ef98565e42cb5`：map-tiles/、registry.html、登録テスト変更時に `node --test tests/map-tile-registry.test.mjs` を実行するように変更。従来のmap-studio回帰も維持。
- `dev2-modules/objects/map-tiles/preview.html` SHA `9517cf3e609a3e31229314b55cafdbff753e7adf`：画面の旧説明を修正し、候補WebP／合成音／未完成の正式GLB・物理の区別を明示。
- CIの新テスト結果、公開反映、端末描画は確認待ち。実アトラス画像未投入、正式GLB未生成。

### 2026-12-23 地形WebP候補と個別3Dビューアの実接続
- `dev2-modules/objects/map-tiles/preview.html` SHA `46cacd24a89bcd46f8c561b288aaf96062b81a4a`。`generated/<material>.webp` が存在する場合、非同期ロードして地形メッシュに適用。WebP未登録なら従来の128px手続き型テクスチャへフォールバック。材質切替競合をbuildRevisionで防止し、読込済み画像をキャッシュ。
- 既存 `.github/workflows/dev2-terrain-atlas-import.yml` が4x4原画のHTTPS URLから16件WebPを生成する導線として存在。今回原画URLは未提供で、生成WebP16件が登録済みとは確認していない。GLB生成、正式音源/物理、本番承認、実機検証は残る。

### 2026-12-23 16地形材質の軽量テクスチャ試験
- `dev2-modules/objects/map-tiles/preview.html` SHA `28a24f16043213c719c5d3748ec1034999efe050`。16材質に決定的シードの128x128 CanvasTextureを作成し、繰返しと材質別キャッシュを適用。単色メッシュからテクスチャ試験メッシュへ移行。Android負荷を考慮してアニソトロピック上限4、各材質テクスチャを再利用。
- 原画像の写真テクスチャ・WebP16枚・正式GLBではなく、手続き型のプレビュー素材。継ぎ目の実機視覚検証、FPS・実機動作、承認は未完了。旧DEV/STAGE/PROD/OWには変更なし。

### 2026-12-23 地形チップの正式な仮登録マスタ化・整合性試験
- `dev2-modules/objects/map-tiles/tile-registry.json` 新設 SHA `9ddc39505680f54061023b5b677f323113ba850b`。16種類の材質候補を安定ID `TERRAIN_MATERIAL_001..016`、材質名、個別ビューアURL、未承認状態で明示的に登録。**GLBや正式テクスチャが生成済みという意味ではない**。
- `dev2-modules/objects/registry.html` SHA `376101f1d8adcbfd1babdb499f37e47e5a689c65`。一覧でその場生成していた仮IDをやめ、tile-registry.jsonを唯一の登録元として参照。各チップの個別3D・音試聴リンクは維持。
- `tests/map-tile-registry.test.mjs` SHA `9e7cd219d194df1590d4a8a80128728f4db566fd`。16件のID重複・材質一致・リンク・未承認状態・音イベントIDを検証するNodeテスト追加。CIへの組込みは未確認。
- 正式GLB・WebP実データ・本編物理・正式音源マスタへの統合は未完了。公開とスマホ実機検証は未確認。

### 2026-12-23 マップチップ試験イベントの追加同期
- `map-tiles/preview.html` SHA `dca45842a4ee8d74ec0c0354f2467cfe8751644a`：ブラウザ音声開始操作後、水流ON/川モード切替時に water.flow.start を発火して合成音を自動同期。rock.break 時に短時間の地形スケール変化を加え、イベントによる視覚反応を試験。
- **注意**：スケール変化は破砕・物理破壊ではない。正式SE・実流体・正式GLB・テクスチャの登録、スマホ表示確認は未完了。旧環境は変更していない。

### 2026-12-23 マップチップアクションイベントバス接続
- `dev2-modules/objects/map-tiles/tile-event-bus.mjs` を追加 SHA `b8b61b45dbd1cdb2a1711c4cfa14765945e05aeb`。購読・解除・発火を独立モジュール化。
- `map-tiles/preview.html` SHA `4f7a91a449a4cfb12d31d55bd40b357f0154e90c`。`water.flow.start`、`water.flow.stop`、`rock.break` イベントから合成音再生へ接続。水流OFF/地形変更は停止イベントを発火。
- **注意**：このバスは個別プレビューの試作スコープ。ゲーム本編の action-master.json、正式audioマスタ、実破壊物理との共通連携は未完了。公開/実機検証も未確認。

### 2026-12-23 水流アクションと試聴音の条件連動
- `map-tiles/preview.html` SHA `4f406a4ed05d812ccad11c644d3ca6abaa07525e`: 川モードかつ水流ONの場合のみ流水音の開始を許可し、水流OFF・川以外へ切替時は再生を停止。ブラウザの音声再生制限に従い開始操作はユーザーのボタン押下で行う。
- これは試聴音の状態連動であり、共通イベントバス・正式音源・物理流体連動ではない。3D実機表示・公開反映も未検証。

### 2026-12-23 地形材質16件の一覧からの品質検証導線
- `registry.html` に登録済み16件の未承認地形材質候補から、個別3D試験・流水/破壊音試聴への導線を追加。SHA `7b3be7dc81e98015271baafb90ef9103ea672261`。
- `map-tiles/preview.html` は URL の `material` と `shape` を読み込み、一覧から川モードを指定可能。SHA `f1bf65d6e832233371b1494fab2ae61cc2e0eb0f`。
- 16件は材質候補の仮登録であり、正式なGLB/テクスチャ完成品ではない。個別アクション・音源正式マスタとの統合、実機品質確認は未完了。公開反映はActionsで確認が必要。

### 2026-12-23 マップチップアクション→音源（試聴段階）
- Three.js OrbitControls の裸の `three` import がブラウザで解決できない問題を importmap で修正。マップチップ個別3Dビューア `dev2-modules/objects/map-tiles/preview.html` SHA `5e70249d0def8dfcc1dd788b94312a3dad6a54c9`。
- イベントマスタ `dev2-modules/objects/map-tiles/action-sound-master.json` SHA `f7319ec2016288ff481504b33deb55105038646d` を新設。`water.flow`→ループ合成流水音、`rock.break`→単発合成破壊音。ボタンによるユーザー操作時のみWebAudio起動、音量調整、流水停止対応。イベントIDと音源IDを分離。
- **制限**：合成音は試聴用で正式な効果音アセットではない。破壊ジオメトリ・物理流体と自動連動していない。既存全体アクションマスタ・音源管理画面への統合は未完了。公開/Android検証は未確認。次工程は共通イベントバス接続と正式SE登録。


### 2026-12-23 マップチップ個別3D表示（アクション→音の前段）
- `dev2-modules/objects/map-tiles/preview.html` を追加（SHA `164e75349b435cd045538e92e2f82610024c2324`）。Three.js WebGLによる個別地形検証用メッシュ。平地・自然斜面・崖・低地を通る下り勾配の川、簡易流水アニメーション、回転・ズーム、16材質の色プレビューに対応。
- `dev2-modules/objects/registry.html` の16地形材質候補に個別3D品質確認リンクを追加（SHA `f87b09ce3f2bdd892aadc3f3e5f2b5240be05386`）。
- **重要な制約**：正式なマップチップGLB・16枚のリアルテクスチャは未登録。表示は手続き型の仮検証メッシュであり、正式な生成物やテクスチャの品質確認完了を意味しない。流水は視覚表現のみ。物理・アクションイベント・効果音の接続は次工程。
- DEV2統合・公開・Pixel実機確認は新規コミットについて未検証。旧環境変更なし。


## 【最重要・必須】全オブジェクト共通3D品質検証基盤（2026-12-23 ユーザー確定）

**この章は開発目的そのものを定義する必須要件。表示不具合やチャット切替時にも削除・省略・後回しにしない。**

### なぜオブジェクト一覧とビューアを作るのか
マップチップを1個生成した時点で、マップ全体を完成させる前に、個別3Dモデルの造形・テクスチャ・動作・音・環境変化・性能を実物で品質検証するため。椅子など他のモデルを代用して表示することや、空白画面に状態を出すだけでは本来目的を達成しない。全種類のオブジェクト（マップチップ、建造物、人物、家具、自然物、装備など）に同じ品質検証の仕組みを使う。

### 必須導線（順序を維持）
生成 → オブジェクト一覧へ登録（未生成・未承認も含む） → 対象の個別3Dプレビュー → 共通品質検証 → 修正・再生成 → 承認 → マップ・ゲーム内へ配置・反映。

### 共通マスタと接続ルール
- **オブジェクトマスタ**：ID、分類（日本語）、ASSY/部品構成、生成モデルGLB、材質・テクスチャ、生成状態、承認状態。分類を承認状態より上位に表示する。
- **アクションマスタ**：破壊、崩壊、流水、凍結、燃焼、歩行・戦闘など。対象・条件・状態遷移を定義する。
- **音源マスタ**：アクションイベントIDにSE・環境音・音声を関連付ける。例：water.flow → 水面アニメーション＋流水音、rock.break → 破片・物理＋破砕音。音源を単なる別画面のリンクで終わらせない。
- **物理マスタ**：重力、衝突、破壊、破片、流体、熱、温度、状態変化。アクションと共通イベントで連動する。
- **環境・背景マスタ**：昼夜・時刻・天候（雨・雪・雷雨）・季節・照明・背景。ビューアで切替でき、同一オブジェクトの見た目・挙動・音を検証できる。
- **品質検証マスタ**：造形、自然な高低差、接合部、材質、水流・滝・破壊の動き、GPU/CPU/メモリ/描画負荷、スマホ実機結果、承認可否を記録する。

### 個別3Dビューアの必須操作
対象モデルを回転・拡大し、材質・部品を確認。アクション発火、物理・音源再生、昼夜・天候・季節・照明切替を**同一対象オブジェクト**で試験する。マップチップなら隣接チップとの継ぎ目・勾配・水流・滝・凍結・破壊・性能を確認する。モデル未生成なら生成工程へ誘導し、他のモデルに黙って切り替えない。

### 開発運用の禁止事項と検証
- 個別画面の応急修正を完了条件にしない。実物の3D品質・アクション・音・環境の動作確認まで追う。
- UI上のダミー候補と実際のGLB・材質候補を区別し、未生成・未承認を偽装しない。
- DEV2は dev2-objects のみ改修し、dev2 統合、hai-gin-rpg-dev2 のみ公開。旧DEV/STAGE/PROD/OWは変更しない。
- 工程ごとに原因、対象ファイル、SHA、Actions、公開状態、未解決事項を本設計書に記録する。チャット引継ぎ時は本章を最優先で参照する。

### 現時点の実装と未完了
オブジェクト一覧・分類、生成スタジオのモデル参照、アクション・音源画面への導線は一部実装済み。ただし、**個別マップチップの実3D品質検証、アクション→音源→物理の実行連携、環境・背景マスタとの一体検証、品質承認までのE2Eは未完成**。これらを最優先の残工程とする。

---
# SILVER REIGN 詳細設計 v2.0

> 2026-12-17 製品版2統合更新。末尾の統合節を最新の開発基準とする。旧版・先行設計案は参考履歴であり、新作の章・台詞・所属の確定を意味しない。

## 開発方式
開発ビューアで画面・動作を確認し、対話で仕様を確定しながら詳細設計を更新する。DEVで検証後STAGE、MAINへ進める。未確認仕様は暫定とする。
## 画面遷移
既存ゲームタイトル→既存オープンワールドロード画面→オープンワールド→イベント。イベント終了後はOWに復帰する。タイトルとロードは既存実装を優先流用。イベントには物語・通常戦闘・軍議を含む。
## 軍議
軍会議で戦略・目的を決定し、班を編成して各班の役割を指定する。作戦開始後は各班が自律行動し、プレイヤーは原則介入しない。通常OW戦闘は従来の直接操作を維持する。軍議の流れは情勢確認→戦略・目的→班編成→役割指定→作戦実行→結果確認→物語反映。班数、人数、役割一覧、指揮官権限、観戦カメラ、時間制御、緊急介入の可否、AI詳細は開発ビューアで確認しながら確定する。
## 開発ビューア
既存ビューアを優先利用し、タイトル・ロード・OW・イベント・軍議を個別確認できる構成を目指す。軍議の新規ビューアは別途実装。現時点は設計登録のみ。

## 開発ビューア・生成基盤（確定方針）
開発ビューアは次の5系統を正式構成とする。前節の画面別ビューア案より本節を優先する。
| ビューア | 管理対象 | 入力例 | 生成成果物 |
|---|---|---|---|
| アクション | 基本動作、戦闘、演技、エフェクト | 動作指示、参照素材、骨格、職業 | アニメーション、エフェクト、動作定義 |
| 顔 | 固有人物、顔、髪、表情、口形 | 原画、多方向画像、人物属性 | 顔・髪GLB、表情、口形、品質比較 |
| マップ | マップチップ、建築、家具、自然物、配置、アッシー | 原画、寸法、属性、配置指示 | オブジェクト、地形、配置データ、OWシーン |
| 装備と道具 | 武器、防具、衣服、消耗品、小道具 | 原画、用途、寸法、装着部位 | GLB、テクスチャ、装着・アイテム定義 |
| モンスター | モンスター形状、骨格、動作、戦闘属性 | 原画、種族、寸法、動作指示 | GLB、骨格、動作、戦闘定義 |
マップビューアは現在のオープンフィールドを基盤とし、オブジェクトのアッシー・配置編集・実ゲーム表示を兼ねる。イベント・軍議はゲーム内機能としてマップ上から検証する方針とし、専用開発ビューアの追加は別途判断する。
### 共通データ管理
各ビューアで入力登録・差替・削除、生成条件、安定ID、生成履歴、成果物、品質指標、参照関係、バージョン、採用状態を管理する。入力を正本とし、生成物は再生成可能にする。参照中のデータ削除は整合性を検査する。共通部品を再利用し、マップはオブジェクトIDと配置情報から組み立てる。アクション・装備は人物やモンスターの骨格・装着点と連携する。
### GitHub生成バッチ
5系統それぞれにGitHub Actionsの生成バッチを定義する。既存バッチ・ビューアを調査し優先再利用する。基本処理は入力検証→生成→テクスチャ・必要な骨格等の処理→品質検査・回帰→最適化→成果物登録→DEVビューア反映。入力ID・版・生成条件・実行IDを記録し、失敗時は既存採用成果物を保持する。変更対象のみ再生成し、途中再開・排他・参照検証を設計する。STAGE・MAINへの昇格は検証後とする。入力形式、具体的なワークフロー名、品質閾値、生成ツール、起動方式は既存実装の棚卸し後に確定する。現時点は詳細設計への登録のみで、新規バッチの実装や実行は行っていない。

## マップビューア画面・遷移詳細設計 v0.2（画面案）
現在のオープンフィールドを実ゲームプレビュー兼マップアッシー基盤とする。
| ID | 画面 | 機能 |
|---|---|---|
| MAP-01 | マップ管理 | 大陸・国家・街・ダンジョン一覧、選択 |
| MAP-02 | マップ編集 | 地形、道路、地面、高低差 |
| MAP-03 | オブジェクト管理 | 建物、家具、自然物、マップチップ |
| MAP-04 | 入力データ登録 | 原画、寸法、属性、生成指示 |
| MAP-05 | 生成バッチ管理 | GitHub Actions起動、進捗、履歴 |
| MAP-06 | オブジェクト確認 | 3Dモデル、品質、LOD、採用・再生成 |
| MAP-07 | マップアッシー | 配置、回転、拡縮、複製、削除、保存 |
| MAP-08 | 実ゲームプレビュー | 既存OW、実際の操作・戦闘確認 |
| MAP-09 | イベント配置 | NPC、敵、宝箱、軍議、物語イベント |
| MAP-10 | 品質・性能検査 | FPS、ポリゴン、衝突、通行、LOD |
### 遷移
MAP-01→MAP-02→MAP-07→MAP-08→MAP-10。MAP-01またはMAP-07→MAP-03→MAP-04→MAP-05→MAP-06→MAP-07。MAP-06からMAP-04へ戻り再生成可能。MAP-07↔MAP-09。MAP-08→MAP-07、MAP-10→MAP-02/03/07/09へ修正可能。既存採用オブジェクトはMAP-03から直接MAP-07へ配置できる。
### 画面構成案
MAP-01は左に大陸/国家/地点ツリー、中央に地図、右に選択地点の属性と編集操作。MAP-07は左にオブジェクト一覧、中央に3Dオープンフィールド、右に選択物の位置XYZ・回転・縮尺・通行/衝突/破壊属性、上部に保存・生成・実ゲーム確認。スマホでは左右パネルを折り畳み可能にする。MAP-08は編集UIを隠し既存ゲーム操作を維持する。
### 保存と生成
オブジェクトIDと配置インスタンスIDを分離。地形・配置・イベントは個別データとして保存し、参照先の版を記録する。生成バッチは入力から成果物を作成し、採用後にアッシーへ反映する。既存マップ・オブジェクトの上書きは避け、DEVで確認する。画面分割、レイアウト、編集操作は暫定案であり、実装前にビューアで確認する。現段階は設計登録のみ。

## プロンプト駆動マップ生成・自動配置 v0.3
マップアッシーの主操作を日本語テキストプロンプトによる生成・配置とする。手動配置は微調整用。既存オブジェクト一覧を常時参照可能にし、マップチップを含む登録済み資産を優先再利用する。
画面構成：上部に対象地域と生成・配置・採用・取消、左にオブジェクト一覧、中央に現行3Dオープンフィールド、右にプロンプト入力・生成計画・差分・実行履歴。スマホではパネル折り畳み。
遷移：対象地域選択→プロンプト入力→配置計画生成→既存資産検索→不足資産のみGitHub生成バッチ→マップチップ自動配置→建物・道路・小物自動配置→衝突・勾配・通行・LOD検査→差分プレビュー→採用・再指示・取消。生成計画には対象範囲、資産ID、配置座標、回転、縮尺、地形属性、シードを保持する。
マップチップは地形・道路・草地・水辺・傾斜・境界等の属性と隣接条件を用いて自動選択・接続し、道路連続性、入口接続、浮遊・埋没、重複、通行不能を検査する。既存建物・イベント・地下入口を保護し、指定範囲外を変更しない。LOD・チャンク・描画予算は既存最適化基盤へ従属。生成結果は差分保存し、採用前の状態へ復元可能とする。具体的なプロンプト解析方式・チップ寸法・生成アルゴリズムは未確定。設計のみ登録。

## サーフェス基盤・360度ストリーミング v0.4
単一マップを軽量サーフェス・高さ情報・配置IDで保持し、事前生成済み3D資産を人物・カメラの位置と可視性に応じて展開する。近・中・遠・超遠方の4段階表示を持ち、周囲360度の必要範囲を先読みし、進行方向を優先する。視界外の描画は停止するが、近傍の衝突・移動に必要なデータは維持する。遠方人物は論理シミュレーションを優先する。通常移動はシームレス、ワープはロード画面を挟み到着地点の360度準備と衝突検証後に操作を解放する。
先読み余裕距離は最大移動速度×展開時間（読み込み・デコード・GPU転送を含む）×安全係数を基本とする。安全係数2は暫定案。持続的な展開スループットが最大移動時の新規資産需要を上回ることを検証する。旋回・急加速・密集地域も計測する。非同期処理、フレーム予算、優先キュー、キャッシュ上限、ヒステリシス、段階切替を設け、準備不足時は軽量表示を保持する。衝突未準備の領域には進入させない。旧資産を安全に解放し、同一資産は共有する。既存最適化基盤を優先再利用する。Pixel 8aで60FPS目標、フレーム時間P95/P99、最大停止時間、メモリ、展開遅延、移動速度別の欠落・衝突を検証する。具体的な距離・速度・予算は実測で決定する。設計登録のみ、未実装。

## マップ資産の利用可能条件 v0.5（確定）
マップに必要なモデルは近距離・中距離・遠方・長遠方の4段階の表示資産を事前生成し、全段階が揃っていることを利用可能条件とする。長遠方は前節の超遠方と同義。各段階は共通資産ID・版・基準座標・寸法を共有し、サーフェス、必要な高さ・衝突情報も登録する。長遠方はサーフェス等の軽量表現を許容する。GitHub生成バッチで不足段階を生成・検査し、全段階の整合性確認後に採用する。不足・失敗時は新規採用せず既存採用版を維持する。実ゲームではモデル生成を行わず、事前生成資産の読み込み・展開・切替のみ行う。マップ自動配置は利用可能な資産を対象とする。既存資産の充足率は未調査、具体的なLOD閾値・品質基準は実測で決定する。

## 面単位の破壊・燃焼・老朽化 v0.6
マップチップとオブジェクトは面単位で衝突・破壊属性を管理する。通常は簡易面衝突、部分破壊時のみ破壊範囲に対応した衝突解除とアルファカットアウトを適用し、破断面・事前生成破壊アニメーション・瓦礫を重ね配置する。床の傷はデカール等で表現する。面の破壊率または穴数上限、耐久値消失で面崩壊し、個別穴を集約する。破壊率50%、穴8個は暫定値。
オブジェクトマスターに破壊可否、面ID、支持面ID、崩壊必要支持面数、耐久値、傷・面崩壊・全体崩壊エフェクト、アニメーション、瓦礫資産IDを保持する。崩壊済み支持面の重複なし件数が設定閾値以上になれば全体崩壊する。四角い民家は支持面4、崩壊必要数2を基本例とする。破壊不可物は傷のみとし穴・衝突解除・構造崩壊を禁止する。
燃焼可否、材質、着火・燃焼・鎮火・焼損・全焼状態、煤・焦げ表現、燃焼エフェクト、燃焼時間をデータ管理する。燃焼中は炎・煙、燃焼後は煤・焦げを残す。木材・樹木は全焼可能とし、全焼後の焼失または焼け残り資産へ切り替える。破壊不可物は燃焼による構造消失も禁止し、煤等の表面表現に限定する。延焼・鎮火の処理予算と材質別条件は実測・別途決定する。
老朽化は共通世界暦の建造・設置日時からの経過年数と材質別老朽化曲線で算出する。汚れ、色褪せ、ひび、腐食等を段階別事前生成資産または表面表現で切り替える。耐久値への影響と修繕による老朽化回復は設定可能とする（具体値未確定）。破壊不可属性を優先する。
地域・チャンク・配置ID・面ID・資産版をキーに破壊マスク、傷、崩壊状態、瓦礫配置または再現シード、燃焼状態・時刻・煤、設置日時・修繕履歴を差分保存し、再訪・セーブロードで復元する。明示的な修復まで破壊・煤を保持する。全体崩壊後は個別穴データを集約する。傷・瓦礫・連鎖崩壊・延焼の処理数に上限を設け、視界外は論理状態のみ更新し、老朽化は経過時間から必要時に算出する。遠方を含む4段階の破壊・焼損・老朽化資産を事前生成し既存LOD・360度ストリーミングに従属する。衝突・表示・保存の整合性、再訪復元、同時破壊・燃焼時のPixel 8a性能を検証する。設計登録のみ、未実装・未計測。

## マップ開発の責務分離 v0.7
初期実装対象はマップビューアのみ。人物・オブジェクトは独立したデータモデルとし、マップ内では参照IDと配置情報のみ管理する。人物・オブジェクトの生成・編集処理をマップビューアに内包しない。既存資産を参照し、将来の専用ビューア・GitHub生成バッチから独立更新できる構造とする。

## 2026-12-17 製品版2 統合詳細設計・実装引継ぎ
上位: [要件定義](../SILVER-REIGN-REQUIREMENTS.md) V2-01〜14、[基本設計](BASIC-DESIGN.md) 2026-12-17 統合節。先行節の「設計登録のみ」は記載当時の状態。以下のDEVコミットは実装・登録の存在を示すが、CI全合格、端末実測、原画一致、公開完了を意味しない。
### 1. 入力とデータ契約（V2-03〜05）
| 正本/実装ファイル | 責務・現在値 |
|---|---|
| data/map-studio/tiles.json, tile-taxonomy.json, tile-quality-target.json | 地形チップ、分類・変種、画質目標。チップID、マテリアル、高さ/隣接情報 |
| data/map-studio/objects.json, object-categories.json | 178オブジェクト・建築材・物理マスタ。部品/完成アッシー、dimensions/material/model/lod/collision/placement/profileRefs/physics |
| data/map-studio/common-profiles.json, environment-layers.json | 共通最適化/環境/アニメ/音声参照、草・水・雪予算。一部状態はruntime-pending/design-onlyであり全機能完了と見なさない |
| data/map-studio/chapter-01-eryndor.json, chapter-01-eryndor-map2d.json, chapter-01-eryndor-terrain.json | エリンドル5mチップ・80mチャンク、7国家/35地点予約/13道路予約。制御グリッドの章番号は地理の作業ラベルであり完成ストーリーではない |
| data/map-studio/characters.json, docs/design/character-master.json | 実行用人物カタログ・共通設定と設計用既存人物台帳。42固有と420汎用の実行台帳、正本のID突合・属性統合は残課題 |
| src/map-studio-eryndor.mjs, map-studio-buildings.mjs, map-studio-renderer.mjs, map-studio-material-pixels.mjs, map-studio-object-geometry.mjs, map-studio-profiles.mjs（全て src/） | 地域生成・建築配置・描画・材質・形状・共通プロファイル実装 |
| src/building-compiler.mjs | XYZ部品コンパイル、建築部品と材質の共有、GLB生成基盤 |
設計する入力契約: schemaVersion、assetId/instanceId、sourceRef、seed、units(m/kg)、geometry/material/physics/audio/animation/LODの参照、position/rotation/scale、採用状態、生成元版。既存JSONキーは上表の実装を優先し、未実装キーは互換スキーマの提案とする。プロンプト→構造化JSON→候補検証→差分プレビュー→採用。手入力/GUI/JSON取込は同一検証器、同一ID、同一出力を使う。未指定値の補完は出典/暫定を付ける。重複ID、欠落参照、異常寸法、未承認素材、指定範囲外編集を拒否。削除で参照を壊さない。
### 2. マップ/建築処理（V2-04,05,08,11,12）
1. 2D大陸/地域選択、地点IDと境界を表示。高さ共有頂点・チップ・路線/水域を編集、道路の両端に木/石柵・看板等を独立配置。地域外は読み取り用遠景とし直接編集しない。JSON import/export は大陸座標を維持する。
2. 建物の部材、材質、間取り、階/部屋、歩行面、扉・階段・昇降機等機構、入口/出口をXYZグリッドで指定する。用途ごとに間取りを変え、浴室/トイレ/厨房/寝室/家具/時計/絨毯/飾り等を部品で逆算、生活動線を検査する。リアル原画照合は別工程を要し、現在の手続き型PBRを実写完全復元とはしない。建築コンパイラは部品IDを維持し同一形状/材質を共有、ローカル部品ID重複を拒否。機構・地図情報をJSONで編集する開発コミットあり。
3. コンパイルで地形チャンク・共有テクスチャ・建築/独立物の配置・衝突/床面・周辺描画パッケージを作り、保存・再読込する。差分更新で変化したチャンクと境界の隣接を再生成。保存後の読込で同じ資産版と座標を復元すること。
4. GPUチャンクの距離制御、近中遠/長遠の切替、遠景インポスター/透過画像・画素キャッシュ、インスタンス/材質共有、参照カウントによる解放を行う。360度の先読みと衝突準備を必須にする。4LODの全資産充足は検査待ち。
5. カメラ相対移動、スティック入力強度、接地/段差、回転考慮の勾配サンプリング、斜面上の重力/落下、半径付き境界衝突、階段/床面の高さを判定する。衝突は表示と別であり、ガードレール間/門・地下入口を閉塞してはいけない。
6. レーダーに土地/建物/植生/地下入口/自分の座標を表示。階層は支持面/部屋の地図情報、地下階段ポータルは別マップレベルを参照。移動座標維持、ワープは安全な到着点/衝突準備後に解除。女主人公表示モード/非表示/軽量モデルを切替えても位置を変えない。
7. 天候・空/遠景・草/水/雪・足跡の処理は共有プロファイルに従う。現行登録予算例: 草2000三角形、水500、雪の追加三角形0、足跡128（設計/マスタ値であり実測ではない）。雪/水/草の処理は負荷に応じ制限。時計の確定倍率は現実5秒＝ゲーム1分。
8. 破壊・燃焼・煤・老朽化の仕様はv0.6に従う。現時点で178品目すべての動的破壊/永続状態/4種LODが完成した証拠なし。
### 3. 物理・人物（V2-06〜08）
物理マスタは m、kg、kg/m³、重力9.81を採用。質量解決は明示質量→測定メッシュ体積×密度→解析形状→外接体積×充填率×密度。登録例: 木650、石2600、金属7800 kg/m³（設計上の代表値）。木製ガードレールは幅5m、高さ1m、厚0.2m、充填率0.22の推定0.22m³/143kgで、実測ではない。静的物は重力/動的計算を省略し、破壊時のみ動体化。人物は本体質量＋装備質量、カプセル、接地/摩擦/落下ダメージ属性。測定値を推定で上書きしない。
人物台帳: catalog（42固有）、generatedMobCatalog（420汎用）、characters（テスト人物1）、physicsDefaults、appearancePolicy、facilityPlacementPolicy、socialActionMaster、relationshipMaster、voiceMaster。profile は身体/性格/目標/弱点/声/appearance/日課/社会・配置等を保持。汎用人物はシードと表情/髪/衣装/外観パラメータを利用、固有人物は登録原画を優先。外観キーは論理定義でありGLB完成・4方向照合済みではない。
今後の人物生成入力: 正面/背面/左右の顔・全身を基準に、実寸、ランドマーク、輪郭断面、部品ID/形状・接合点・骨格、色/材質/UV、髪束/毛流、衣装・装着点、表情/口形をJSON化する。共通部品組立→必要部位修正→投影/テクスチャ→骨格と口形→多方向一致度→LOD/軽量化→登録の順。処理速度計測と再現誤差を残す。完全復元・即時性は検証目標であり現行完成機能ではない。
施設: 住居/職場/余暇・施設タイプ、容量、歩ける床・障害物余裕、階ごとのスポーンと上下ナビゲーション辺を解決。未解決施設/座標では出現させない。日課は時刻・役割・利用可能施設から選択、経路がなければ待機/代替。疎な方向別関係値をイベントIDで冪等更新し、範囲制限する。協力/戦闘は明示文脈で判定。物語関係と一般生活AIの基盤を分け、旧所属を本番初期値にしない。
### 4. 音声とアクションの処理（V2-09,10）
| モジュール（src/） | 処理 |
|---|---|
| audio-profile-resolver.mjs, shared-audio-profiles.mjs, audio-registry-validation.mjs | 共通→個別→インスタンス解決、音源のID/カテゴリ/参照・タイムライン検査 |
| audio-editor-model.mjs, audio-editor-ui.mjs, audio-binding-manager.mjs, audio-asset-manager.mjs, audio-asset-storage.mjs | JSON/フォーム双方向、トランザクション、IDパッチ、登録/置換/削除、ローカル保存 |
| audio-engine.mjs, audio-playback-engine.mjs, audio-spatial-adapter.mjs, audio-environment-bus.mjs | 再生ライフサイクル、同時数/優先度・距離減衰、HRTF、残響/低域、解放 |
| audio-ambience-engine.mjs, material-audio-router.mjs, audio-bgm-controller.mjs | 天候/地域/物体ループ、足音/材質衝撃・強度/変種、優先BGMと取消可能切替 |
| game-audio-adapter.mjs, world-audio-bridge.mjs, product-audio-context.mjs, product-object-audio-policy.mjs | 制限付きゲームイベント橋渡し、マップ配置→プロファイル解決、割当監査、リリース採用フィルタ |
| dialogue-reading.mjs, dialogue-editor-fields.mjs, dialogue-master-validator.mjs, character-dialogue-audio.mjs | 原文/読み/辞書候補、参照検査、人物声設定から音声へ接続 |
音源生成/取得: 出典/作者/ライセンス/商用条件→公式配布ZIP検証・チェックサム→安全展開→分類→OGG変換/デコード検査→台帳→DEV試聴→承認。手続き型効果音/環境音/BGMは生成条件と版を保持。Kenney RPG/Impactパッケージの効果音登録、環境音14プロファイル、DEV統合214音源の履歴あり。不明・取得失敗素材は保留/隔離、採用マスタの上書きを禁止。214件は生成パッケージ記録であり全音源の本番承認ではない。
BGMの優先は戦闘・部屋/建物・エリア/既定（詳細はcontroller）。単一の再生経路で遷移を制御し高速切替時は古い非同期処理を取消、2秒遷移の実装履歴あり。環境音は独立した上限付きループ。音声は人物既定声色に台詞感情/速度/音高・局所効果を重ね、読み未承認・エンジン/話者ライセンス未承認なら合成を保留。辞書候補→確認→VOICEVOX等の承認済み音声アダプタ→WAV/音素時間→日本語viseme→音声時計で口形/表情/視線/瞬き/体動を実行。キャッシュキーに話者・原文・読み・感情・速度・音高・エンジン版を含む。ゲーム新作台詞は未作成。
### 5. 旧データ混入対処（最優先の残課題）
DEVの 0082dfe, 2b05715, 2446a6f により旧 src/story-chapters.js（20章）由来の領土/所属/配置、60台詞が実行用 characters.json に入っていることを確認した。新作の章・正式台詞はまだ作成していない。旧台詞読みは付けない。旧章/領土/所属/関係値の混入箇所を追跡し、旧版参照として隔離または除外する。新しい6大陸の地図IDに承認済み情報だけ紐付け、人物の外観/性格/職業/身体属性や共通AI・物理・音色基盤は維持する。旧来のstoryDialogueIds、storyPlacement、factionDefaults/chapterOverrides、配置先、関係seedの依存を調査し、空/未確定で安全に起動することを確認。今回の更新は設計書のみ、実行データには未着手。
### 6. 実装履歴の代表コミット（2026-12-17 DEV）
| 区分 | 確認したコミット |
|---|---|
| 製品メニュー/マップ | a6509ae, 2571cc9, 90b948f, b0cd714, b551d0a, f94d97a, a04e553 |
| 建築/生活/機構 | 7c186aa, 65171bf, 83a3623, 31534ca, 0965229, 631619c, bbc043b, e238e9f |
| マップ性能/移動 | bf3e74d, 55998f7, f24716e, 1f87f10, b04b124, ee88ddc |
| 地下/階層/地図 | 5a1a534, eda4dba, 3f703f8, 3b21abc |
| 共通音響 | d48b1ab, 10dff6f, 49e21bd, ced54cb, 4141ab7, 28616d8, 69c6580 |
| 物理/人物/生活AI | 155ddc9, 3b5d286, 8097332, bbdea4d, b38b395, ecba879, aec09bc, d7c1013, d3a163d, 0e3fe79 |
| 旧版誤混入（要除外） | 0082dfe, 2b05715, 2446a6f |
### 7. テストと次工程
| 要件 | テスト/合格条件 | 現状 |
|---|---|---|
| V2-01,02 | 新作イベントの章制約、3ルート、軍議→自律班→結果、旧データ混入なし | 未作成/排除作業残 |
| V2-03〜05 | JSON往復・同一出力、建築GLB実ブラウザroundtrip、固有部品ID、家具/入口/上下階/機構通行 | 監査実装履歴あり、全合格未確認 |
| V2-06〜08 | 固有/汎用ID・原画パーツ照合、姿勢/接地/質量・移動・施設容量・経路・関係更新・破壊復元 | マスタと一部処理あり、統合/品質検査残 |
| V2-09,10 | 音源ライセンス・参照・継承・再生上限・BGM競合・音声読み・口形タイムライン | テスト実装履歴あり。本番声/台詞/全採用未確定 |
| V2-11〜14 | Pixel 8aの操作・ロード/保存復元・FPS・メモリ・4LOD・360度展開、環境分離 | 実測・全資産検査・承認残 |
推奨順: 旧物語誤混入の除外→各台帳と現行ID照合→人物多方向構造データ/生成契約→マスタビューア/生成/保存の統合受入→ゲームの章詳細・正式台詞/軍議の設計→STAGE実機検証→承認後MAIN。章の新規執筆は利用者の指示に従う。



## 共通3D生成スタジオ（DEV追補）
人物・モンスター・建造物・小物・自然物・装備の4方向原画から共通パーツを再利用する設計は[共通3D生成スタジオ設計書](../../tools/universal-model-studio-v1/DESIGN.md)を参照。現時点は基盤実装段階であり、高精度認識・統合検証・製品メニュー接続は未完了。既存仕様を置換しない。


## 人物共通可変パーツAssyの処理契約（2026-12-18、実装前）
- 共通パーツは安定ID、基準メッシュ、基準座標、寸法、変形パラメータ、接合ランドマーク、材質、動作、LODを保持する。Assyは部品ID、位置XYZ、回転、尺度、形状パラメータ、接合制約を保持する。具体的なJSONキーと範囲は既存スキーマ照合後に確定する。
- 顔の長さ・幅・奥行き、各部位の寸法・位置・角度を可変とし、接合周辺頂点を連動変形させる。髪は根元・中間・毛先の制御点、曲率・ねじれ・断面・長さを可変とし頭皮へ追従する。
- 既存樹木・建造物逆算処理を調査して原画分割→背景除去→多方向採寸→JSON→共通パーツ組立→テクスチャ投影→比較・回帰→GLB/LODの順に実行する。測定不能値は明示し捏造しない。接合隙間、貫通、変形、表情・瞬き・口形、LOD整合性を検査する。
- 公開成功後に実装開始。現時点は設計方針であり生成・実機検査済みではない。

## 共通メッシュ変形設計・初号検証（2026-12-18）
- 公開成功後、新規原画でレイナを参考に初号Assyを構築する。旧失敗原画・GLB・採寸JSONは流用しない。個体専用コードは禁止し、共通パーツと個体定義JSONで再現する。
- 編集用頭部は安定頂点ID、四角面主体、目・口のエッジループ、領域ウェイト、接合ランドマークを持つ。顔長・幅・奥行き、局所部品寸法・配置は周辺頂点を連動変形。モーフターゲットと骨格変形を分離し、表情・瞬き・口形を共通化する。
- 髪は頭皮追従アンカーとスプライン制御点・断面で変形する。出力時に三角形化しGLB/LODを生成する。基準形状を保持し非破壊編集と再生成を可能にする。
- 初号検査は原画多方向比較、接合隙間・貫通・法線・変形時の面反転、表情とLODを対象とし、別パラメータのAssyも生成して専用コードなしの再利用性を確認する。現時点は設計であり実装未検証。


## 建物チャンク最適化詳細（2026-12-19 DEV試験実装）
| モジュール | 責務 |
|---|---|
| optimization-building-prepared-format.mjs | version=1、middle/far、チャンク座標と配置IDの検証・整列 |
| optimization-building-prepared-plan.mjs | 配置からチャンク計画生成 |
| tools/prepare-building-chunks.mjs | 入力SHA256とJSON計画の原子的保存 |
| optimization-building-prepared-mesh.mjs | 既存buildFallbackBatchによる実行時構築 |
| optimization-building-prepared-loader.mjs | バージョン・リビジョン照合、失敗理由 |
| optimization-building-prepared-stream.mjs | 要求・保持・非同期準備・解放、上限8、同時1 |
| optimization-building-prepared-visibility.mjs | GPU準備済みかつ同一LODの配置選定、重複排除 |
| map-studio-renderer.mjs | 先読み、テクスチャ転送、シェーダー準備、試験描画切替、計測 |

設定: buildingPreparedManifest、buildingSourceRevision、enablePreparedBuildingPrefetch、enablePreparedBuildingSwap、freezeLegacyBuildingFallback。試験フラグは既定無効。旧方式の凍結は独立設定であり、実機検証前に有効化しない。
計測: buildCount/buildMs/buildPeakMs、prepareMs/preparePeakMs（待機込み）、resident/pending/lastError、candidateBatches/coveredPlacements、drawCalls/triangles/textures/geometries。GPUメモリのバイト数ではない。
検査: prepared-building-check.yml の構文・計画・表示判定検査、run 50327732003 成功。実描画・実機FPS・負荷削減率は未検証。
未完了: オフライン統合メッシュの永続化、パッケージ生成接続、実機A/B、フレーム予算内の準備、切替・解放の実画面検証、旧コード廃止。これらを公開有効化の条件とする。


## 開発実行モード・工程分割（2026-12-19 確定）
- 即時モードを必須とし、実行可能な小工程は可能な限り複数まとめて実行する。説明だけで終了せず、対象ソース取得・差分編集・コミット等を実行する。
- 即時で完遂できない場合は工程を細分化し、完了範囲と残作業を明示する。未実行・未検証を完了扱いしない。
- 中程度以上の思考モードへの変更はユーザー自身の明示指示がある場合に限る。自動的な切替を前提としない。
- DEV限定、既存資産再利用、検査はGitHub Actions、STAGE/PRODへの昇格は別途承認という既存運用を維持する。


## ワールド構造刷新・実装契約案（2026-12-19）
- エリア定義: areaId,type,worldPosition,entrySpawn,returnSpawn,assetRefs,revision。敵パーティ: partyId,position,memberRefs,battleAreaRef,escapeBoundary,state。既存スキーマ照合後にキー確定。
- ロード状態: idle→queued→loading→ready→active→released、失敗/取消を別管理。世代IDで古い非同期結果を破棄。共有資産参照数・容量・同時処理上限を管理。取得/デコード/GPU準備を分離し、先読み中のAI/物理/描画禁止。
- 遷移: 入口/遭遇判定→準備完了待ち→現エリア状態保存→描画切替→新エリア開始。失敗時は現エリア維持。逃走境界で追跡停止し復帰座標へ戻す。敵の負傷持越し等は別途確定。
- 検査: 重複ロード、取消競合、容量超過、失敗復帰、入口/逃走、状態保存、既存必殺技、女主人公敵モデル参照、施設品質、50対50、実機FPS/P95/P99/メモリ。実装順は共通管理→固定俯瞰→施設接続→敵/戦闘接続→描画最適化→DEV公開→実機検証。数値閾値は実測で調整。即時で複数小工程をまとめる。DEV限定。

### DEV既存3D統合経路（2026-12-19）
- 開発メニューから `map-studio.html?eryndor=275,209&mode=world` を直接起動。2D編集・元の研究画面は別経路に保持し、プレイ画面には出さない。既存地形、建物、操作、重力・落下、ワープ、BGMを維持。
- 指ドラッグで方位360度、ピッチ操作。屋外静止8m/移動9m、建物近傍6m、敵近傍5.5m、室内3.2mの暫定自動ズーム。指数平滑化と地形・建物の衝突短縮。実寸キャラクターは変えない。
- 敵はDEV確認用。地理座標の16m格子（ダンジョン12m）から安定IDを作り、歩行可否・傾斜・建物・柵・樹木の余裕を確認する。ダンジョン入口・階段付近は除外。地域切替で重複しない。敵モデル参照は既存女主人公 commander-female。配置確認までで、攻撃・必殺・追跡・専用戦闘場への遷移は未接続。
- カメラ周囲48mのうち最大18体を描画、200ms間隔で選択。高詳細は6.5mで選択・8mまで保持する最大1体の骨格複製（形状・材質共有、約15Hz待機動作）。遠方は元モデルの4方向共有インポスター、未準備は赤マーカー。低品質時は詳細敵を休止する。赤い足元リングとレーダ点で敵を識別。敵モデル生成失敗時はマーカーのみ。実機で外観・FPSを検証すること。
- 共通チャンク索引で建物の当たり判定の対象を空間絞込。タッチ端末の最大pixel ratioを1.5→1.25（予算による追加調整を維持）。同一環境設定の毎フレーム再適用を抑止。既存地形・草・建物LOD/キャッシュ/フレーム予算を維持。数値は暫定で実測効果は未確定。
- CI: Eryndor data audit の新規配置・距離・カメラ・空間索引回帰テストと既存地図検査。合格後に既存のDEV自動公開ワークフローを起動しSTAGE/PRODを保持する。公開完了と実機合格は別途確認。


### DEV フィールド静的バッチ方式（2026-12-19、従来の動的 LOD 方式に優先）
- フィールド第三人称は距離13m・高さ8mの引き視点、敵6.5m以内で距離5.5m/高さ2.6m、施設内は3.2m/0.8m。敵離脱8mのヒステリシス、回転・補間維持。施設付近だけでは接近しない。
- 既存女主人公 GLB から頂点クラスタリング・頂点色・実モーションの姿勢サンプルをロード時に生成し IndexedDB に保存。プレイヤー24,000三角形以下、遠方敵3,500以下、近敵1体最大24,000。遠方敵は待機/歩行ごとにGPUインスタンス化、12体表示上限。既存高品質GLBは他ビューアで維持。テクスチャ精度・動作の微細さは世界用派生モデルで落とす。
- 地域単位で地形・柵・建物・植生を起動時一括構築。移動中のLOD作り直し・草生成・足跡生成・GPU追加アップロード処理を中止。地域境界では明示的なローディングを許容、固定低解像度。動的LODは研究資産として保持。
- 敵は enemy-objects.json のオブジェクトマスターから2Dビューアで配置・削除。世界座標の authored enemy-placements.json と大陸のユーザー編集JSONを参照し、3Dパッケージへ保存。自動格子生成しない。DEVの王都には手動定義の4体。10Hzで巡回・接近・障害回避、戦闘ロジックは別工程。端末FPSは実機測定が必要。

### DEV 形状保護・フィールド戦闘・登録時最適化（2026-12-19追補）
- 前節の頂点色クラスタリング（24,000/3,500 Tri固定上限）は顔・衣装に破綻が出たため本編フィールドから廃止。旧キャッシュは参照しない。主人公・接近敵は登録元のリグ、UV、材質、モーフ、モーションを保護する。頭・髪・透過・スキン・モーフのジオメトリは変更しない。非変形の硬質部品だけ Meshoptimizer の境界ロック・誤差0.005以下のインデックス削減を試行し、不成立時は原本を保持。固定三角形削減率は保証しない。遠距離敵は初期準備時に元モデルから4方向×待機/歩行2姿勢を生成、移動中は再生成しない。近接敵1体はリグ付き3D。髪原本・顔原本の変更なし。
- 敵6.5m以内かつ視線・高さ条件で戦闘へ移行、8mで離脱。既存 CombatActionRuntime と職業スキル定義の剣撃、HP/MP、ガード、ダメージ、クールダウン、死亡処理を使用。暫定強攻撃は通常剣撃と同一パイプライン、MP8、威力42、Cooldown2.8秒。攻撃/防御/強攻撃UIを戦闘時に有効化。戦闘中はロード境界の移行を停止。敵死亡はセッション内で保持。アクション工房の全個別技・連携技は未接続。
- 建造物部品の耐久度は既存 applyBuildingDamage を使用。既存マスタの物理破壊指定が未定義の場合のみ、DEVフィールド用に素材別暫定耐久度を適用。明示的な破壊禁止、歩行床、地盤は保護。3m内の正面対象へ70ダメージ、破壊時はインスタンス表示と部品衝突を同時除去。原本変更なし。重力を伴う連鎖崩壊・炎上は未接続。
- 共通オブジェクト登録: object-registration-optimization.mjs で source revision を計算し、建造物の部品定義・形状/材質バケット、既存手続きモデルの寸法・衝突・テクスチャ制限を生成。建造物スタジオの端末内DEV登録とJSON出力に自動接続。2Dビューアと一覧は登録済みマスタを利用。新規定義と既存178件（建造物88件）を同じ処理で再登録可能。CIはレジストリを生成し検査成果物保存。登録済み定義を地域パッケージ生成時に再利用し、原本改訂時はキャッシュ失効。任意GLBは既存オフラインGLB最適化候補工程と視覚検証が必要で、未検証モデルを勝手に置換しない。
- DEV限定。実機の画質、FPS、既存アクションとの完全な互換性は目視検証が必要。


## 2026-12-19 DEV フェーズ1追補

world-field-combat.mjs は剣士限定の技カタログ、最大5連撃、対象別入力履歴、先行入力バッファ（暫定2秒）、技倍率・クリップID、アクション番号を実装。map-studio.html は上下中段、ジョブ別MP技（暫定最高威力選択）、番号による効果音重複防止を接続。object-registration-optimization.mjs は human/person/npc/enemy のGLBも保護対象とする。実機モーション、FPS、回帰検査、公開は未確認。旧工房の全ヒット窓・ダウン挙動の完全移植は未確認。

DEV限定。即時実行を優先し、MAIN/STAGE/PRODは変更しない。


### 2026-12-19 DEV 潜入・武器・戦闘UI追補
- 壁密着移動は接線方向へ投影し、半径＋0.03mを目標に補正。外向き入力で解除し450ms再密着抑止。人物方向は壁面法線に同期。
- 納刀・抜刀は既存GLBクリップの時間を使用（取得不能時850ms）。抜刀中は戦闘待機・歩行を優先し、武器トラックを監査対象とする。
- ロックオンは移動状態のカメラ角度を更新し、時間差に応じて平滑化。人物は対象に正対。
- アイテム画面表示中および死亡時は攻撃・防御・ロックオン・潜入必殺・武器切替を抑止。
- DEV再読込はURL時刻パラメータ方式。永続保存データは削除しない。
- 上記はソース改修済み。実機・GLB装着位置・公開結果は未検証。工程数は17/25据え置き。


## フェーズ2 王都拡張方針
王城は高台、石造城壁の外側に城下町（王城面積の約10倍）、街外周は鉄柵。城壁・鉄柵は部分破壊と通行判定更新に対応。東西南北街区・王城・フィールドの6領域は内部管理単位とし、原則シームレス、隣接先行ロード、遠景維持、負荷予算とメモリ管理を行う。青線はロード待ちが必要な場合またはDEVデバッグ時のみ。大規模切替時は最大30秒程度の待機を許容。王城正面のベランダ・垂れ幕を追加する。詳細配置・寸法は今後検証。フェーズ2実装は未着手。

## 2026-12-19 DEV 王都統合実装候補
- architecture-reconstruction.mjs / reconstruct-architecture.mjs: 原画領域注釈に基づく正面の塔・窓・アーチ・旗、スレート屋根の色。再実行可能な生成。hidden geometryは設計推定。masterへ10オブジェクト追加（178→188）、既存の王城内装を保持。6階段の実部品と床開口、屋上への経路候補を追加。地下の地形開口・実歩行・階段の全衝突検証は未完。
- building-compiler.mjs: cone・ASSY非均一寸法スケール・階層光源。building-studio.html: 幅/高さ/奥行による別ID候補、既存DEV登録・自動最適化へ接続。共通登録は原本を変更せず、キャラクターGLB保護を継承。
- capital-stage-layout.mjs: 5mタイル、112×112、150m王城基準、丘12m、街外周鉄柵、街区配置・4人の暫定敵、stage IDs（castle/north/east/south/west/field）。24タイルの重複窓・近景実オブジェクト／160m周囲の遠景候補。レーダー・開発メニューから接続。街区位置、屋根/城壁品質、実機のロード時間を要確認。
- architecture-lighting.mjs: 固定・揺らぎの点光源最大4、遮蔽近似、室内環境光0.025と外部方向光0。燃焼光源を追加。実ライトマップなし。
- architecture-navigation.mjs: 240ノード上限の4近傍A*の局所回避、2秒再探索抑制。NPCの階層移動は未完。
- field-items.mjs: ポーションHP+40・エーテルMP+35は暫定値、最大値でクランプし効果時のみ所持数減少。既存全画面停止メニューに接続。ジョブ/警戒/武器/戦闘/破壊は既存コードを再利用。王都破壊を端末内に疎に保存（オンライン永続化なし）。
- report.json は実行時コンパイラから生成。王城5249葉→30形状・マテリアルバッチ、42照明、40地図特徴。これは理論バッチ数でFPSや実描画削減率ではない。Blender Workbenchの実形状JPGを7枚生成。ゲーム内PBR照明品質や原画への一致率ではない。
- 回帰: dev-architecture-integration.test.mjs 9件、既存building-compiler-audit.mjs、HTMLモジュール構文を検査。公開は最新成功Pagesスナップショットのdev-productのみ差分上書きし、他ファイルの全SHA256を比較。同一DEVコミットを使用、公開バイトを検証する。Pixel実機、美術承認、全旧戦闘技、NPC全経路、地下面、シームレス自動入場は未確認・未完了のため工程25/25を宣言しない。

### DEV公開環境の制約
2026-12-19の統合コミット後、DEV用の公開ActionはGitHub Pages環境のブランチ保護（dev非許可）により、ランナー開始前に拒否された。保護設定やMAIN/STAGE/PRODを変更せず、候補作成・画像成果物・回帰検査を独立ジョブに分離し、公開は従来の保護対象github-pages環境に残す。保護設定の許可が必要な場合はユーザー管理とし、解除を回避しない。再公開時は非DEVバイト比較および元公開Run ID再確認を必須とする。

## 2026-12-19 公開経路・引継ぎ整合性追補
要件定義の正式公開先 /map-studio-dev/ と既存 three-environment-pages.yml を基準とする。MAIN/STAGE/PROD変更禁止の最新指示を優先し、MAINへの公開要求コメントも禁止。既存基盤の無変更利用と本番昇格は別。publish_main=falseを維持する。dev-product-overlay.yml と /dev-product/ は復旧試行中の候補であり、公開成功未確認のため正式経路に昇格させない。run 50467749520はprepare成功、overlay失敗。原因は未確定。docs/INDEX.mdを固定参照入口とし、AGENTS.mdに従い原本3冊と最新日次資料を取得する。dev-handover-check.ymlは参照整合性の独立検査であり、公開ゲート連携は未実装。正式経路の復旧確認後に連携する。

## 2026-12-19 実機指摘・優先改修
城および街区をロード単位とし、現在区画の詳細と隣接区画の遠景を先行確保。空白・突然出現を抑える。小段差・階段は自動昇降し、壁との衝突は維持。通常は納刀。抜刀・納刀は破壊用途（戦闘中の武器状態の詳細はユーザー確認）。非戦闘時にアクションボタンを設け、壁が近ければ張り付き、対象がなければしゃがむ。旧戦闘UIを照合し、アイテムは全画面時間停止。実機画像の街区欠落、段差停止、UI相違を優先修正する。実装・公開・実機検証は未完了。


### 2026-12-19 道路・庭の追加要件
道路両側に支柱付きガードレールを配置し、交差点・入口・通路は開口する。民家の庭と王城庭園も整備する。既存の柵・庭園・逆算生成資産を再利用し、衝突・破壊・共通最適化・街区遠景管理に接続する。装飾内容は暫定。実装・検査は未完了。


### 2026-12-19 配置と実行処理の責務分離（優先）
道路・ガードレール・庭・建物・街区境界は2Dマップの配置データを正とし、共通3D変換で反映する。個別の王都専用3D配置ロジックを追加しない。ロード・LOD・衝突・移動・操作は共通ランタイムの責務。直近の街区描画変更は共通化との整合を検査する。配置変更は未実施。


## RPG DEV：設計先行・実装検証・承認ルール（2026-12-19）
変更前に最新要件・基本設計・詳細設計・既存実装を照合し、変更内容を詳細設計書へ先書きする。設計状態は承認待ちとし、実装後の回帰検査・DEV公開・必要な実機検証が成功した証跡を記録してユーザー承認を得る。成功前に承認済みとしない。失敗時は設計と実装の差異を記録し修正する。マップ変更は2D論理配置を正本とし、既存登録ASSYを優先、不足資産のみ原画から共通逆算生成・登録・自動最適化し、配置データ更新と共通3D変換・保存を行う。専用ランタイム生成の重複実装は禁止。DEV限定、MAIN・STAGE・PROD変更禁止。


## 2026-12-19 DEV 一括刷新・設計先行（承認待ち）
- 今回のみユーザー指示により即時制約を解除し、一括実装・検査を優先する。DEV限定、他ブランチ変更禁止。
- エリンドル大陸→ステージ（王都・街・塔・ダンジョン・フィールド）→区間→配置済みASSY→部品を論理構造とする。王都の6区間は城・東西南北街区・フィールド。王都専用の実行時配置生成を廃止し、既存2Dマップ寸法・高さ・配置IDを維持したステージJSONを正本にする。区間は配置の所属であり描画窓を固定しない。隣接する物体の占有範囲と遠景を考慮して既存の共通3D変換・衝突・キャッシュへ渡す。
- 道路は2Dデータ上の両側に既存支柱付き木・石のガードレールASSYを配置。交差点・建物出入口・庭通路を開け、建物と重ならない位置・高さを選ぶ。民家は既存庭付きASSYを寸法に応じ優先し、王城周辺の庭園は既存噴水・ベンチ・植栽・街灯などで構成。新規資産が不可欠な場合は原画から共通逆算生成・登録・共通最適化・検査を行い、未検証の資産を完成扱いしない。道路・庭の配置は保存対象とし、3D実行時に個別の装飾生成を追加しない。
- 開発メニューの3D入口と2D編集画面の3D遷移は同じ編集中の論理配置→既存compileMap/最適化→saveMapPackage→beginの共通経路を利用。保存済み同一キーのパッケージを再利用する。2D編集・研究画面は分離し保持。3D表示では女主人公のみ（軽量素体・人物なしへの切替／自動フォールバック禁止）。画面上部の開発設定・高さスライダー・人物選択・編集メニューを表示しない。ゲーム内のレーダー、HUD、操作、アイテム停止、既存戦闘・重力・破壊は保持。失敗時はエラー・再試行を表示。
- 検査：2D配置正本と3D入力の一致、全ASSY参照、区間所属、道路の交差点・入口開口・衝突、庭配置、隣接読み込み、女主人公固定、同じ変換保存入口、既存テスト、DEV公開、ユーザー実機評価。成功証跡付きで承認を依頼し、未承認・未検証項目は残す。必要な遠景実測、画質、FPSは端末で確認する。


### DEV正式公開の再照合（承認待ち）
run 50473647539 は成功表示だが公開照合ログに不一致が残る。DEV限定の読み取り専用CIで公開URLをキャッシュ回避付きで取得し、同一実装版のソースとSHA256を比較する。公開時変換があるファイルは差異を別途解析し、単純比較のみで公開失敗と断定しない。公開・環境設定・他ブランチの変更は禁止。


## 2026-12-19 実機再検査不合格・優先修正（承認待ち）
ユーザー実機報告：人物にカメラが異常接近、左上表示重複、城へ進入不能、ロード問題継続。戦闘UIも既存指摘と照合する。公開バイト一致・構文・データ検査をゲーム動作合格と扱わない。共通ランタイムのカメラ衝突短縮と人物自身の除外、接地・階段・城入口の衝突、区間境界の準備・遷移を優先調査し、実ブラウザで入力・移動・遷移・カメラ距離・描画を検証する。原因は未確定。修正前後の証跡と実機再評価を承認条件とする。DEV限定。


## 2026-12-19 新ゲーム実行環境の独立化（承認待ち）
- 旧オープンワールドは研究資産として保持し、新ゲーム実行時の world-preview/ および旧アクション工房への直接・間接依存を禁止する。
- 必要な骨格・モーション・装備・戦闘処理は新共通資産へ移植し、品質と既存機能を維持する。旧資産の変更は不要。
- 女主人公は骨格・モーション付きGLBを事前生成・最適化・検査・登録し、起動時は登録済み資産の読み込みのみとする。iframe生成や簡易素体への代替は禁止。欠落時は明示的なエラーとする。
- 2D→3D変換・保存、世界→大陸→ステージ→区間→ASSYの構造を維持する。
- DEV限定で依存監査、起動、移動、階段、戦闘、ロードの回帰検査後に公開する。MAIN・STAGE・PROD変更禁止。

### 正式ゲームへの資産完全移管
新ゲームを唯一の正式実行環境とする。旧環境で必要となるソース、人物、骨格、モーション、装備、戦闘、破壊、AI、建造物、音源、テクスチャ、設定、データおよび推移的依存資産を新環境管理下へコピーし、参照先を新環境へ統一する。既存共通資産は重複コピーせず正式資産として管理する。旧環境は研究用に凍結し、正式ゲームからの実行時参照を禁止する。旧環境へのアクセスを遮断した状態で起動・操作・ロードの回帰検査を実施する。DEV限定。

### 非戦闘時の破壊アクション
通常移動は納刀。破壊用抜刀ボタンで抜刀モーションを再生し、破壊攻撃では斬撃モーションと剣の命中タイミングに同期して対象へダメージを適用する。破壊後は抜刀維持、納刀ボタンで納刀モーションを再生する。敵との戦闘は独立した戦闘制御へ移行する。既存モーションを正式資産へ移管し、抜刀・斬撃・命中・納刀の実動作を回帰検査する。


## 2026-12-19 区間ロード・破壊改修の実装記録（承認待ち）
- 世界→大陸→ステージ→区間→ASSY→部品の正規データ構造を維持。2D編集・変換・保存を正規経路とし、旧画面への実行時依存を禁止する。
- 隣接区間は境界8タイル前から変換・地形画像デコード・建築テクスチャ準備を行い、4タイル前で切替を開始。既存キャッシュを使用し画像キャッシュ上限32MiB。GPU転送済みテクスチャはバージョン照合で重複初期化を抑止する。
- 建物一括構築は暫定80m区画単位で処理を譲る。全体表示方式は維持する。描画コール・FPS・ロード時間の実測により区画寸法を決定する。
- 区間移動時は足元高さと移動速度を保持し、35cm超の上り段差を拒否。階段・傾斜の歩行面と回転壁の衝突を補正する。実機検証未完了。
- 破壊は非戦闘時の抜刀・攻撃・納刀で操作し、攻撃中は武器切替を禁止。攻撃クリップ長の42%で一度だけダメージを試行する暫定実装。正式モデルの剣接触フレームで再調整する。
- 正式女主人公の顔回帰モデル未登録が生成阻害要因（Actions 50479727068）。旧world-previewへのアクセス0件だが完全独立は未達。正式GLBを確保し、実行時は生成工房でなく登録資産を読むこと。
- 検査合格と実機受入・公開反映は別判定。現時点で最新DEV公開未実施。MAIN/STAGE/PROD変更禁止。


## 2026-12-19 テスト人物資産の永続化（承認待ち）
- 既存 data/character-system/character-profile-master.json、schema-v1.json を人物定義の正本とする。骨格・装備・職業・モーションの共通マスターは独立維持し重複登録しない。
- 現在の女主人公および身体・顔・髪・衣装は差替可能なテスト資産。assets/game/characters/test/commander-female/ に永続化し、正式採用と区別する。master.glb はテスト人物の基準モデルであり正式採用を意味しない。
- 人物配下に model/（身体・顔・髪等の元資産）、dialogue/instances/、actions/instances/ を配置する。各台詞・アクションインスタンスから共通効果音IDを参照し、必要な専用音は当該インスタンス配下の effects/ に置く。共通音源を複製しない。台詞は text と reading を分離する。
- manifest は人物マスターID、資産区分 test、SHA256、検証状態、正式採用状態を分離する。DEVは検証済みテスト資産を許可し、STAGE/PRODへの昇格は別承認。実行時生成・旧ゲーム参照は禁止。
- 本節は設計先行。既存の仮登録領域の移行、読み込み変更、実モデル登録と回帰検査は後続工程。


### 2026-12-19 テスト人物永続化・実行検査結果

- DEV限定。既存人物マスタを基準とし、`assets/game/characters/test/commander-female/` に身体・候補顔・全身GLBを保存する。本番承認は未実施。
- 身体はアクションビューア既存 HM08 成人女性 R36。身体台帳に容量 1,029,308 bytes と SHA256 を記録。復旧 run 50488015410 成功。
- R53候補頭部の認識条件をテスト生成に追加。全身生成 run 50488520192 成功。master.glb 22,383,864 bytes、51クリップ、SHA256 は人物台帳を正とする。
- ゲーム起動・永続GLB照合 run 50489195287 成功。外観、階段通行、ロード速度の実機合格を意味しない。
- DEV再公開は未実施。旧公開 workflow three-environment-pages.yml は DEV 取得時404。公開経路の確認・復旧後にDEVのみ公開し、実機確認する。MAIN/STAGE/PROD変更禁止。


### 2026-12-19 22:20 DEV実機受入不合格
- ユーザー報告：城内通行不可、女主人公の髪欠落、ボタン未修正。画像では床による視界遮蔽、HUD重複、検証用着火ボタン残存も確認。
- 起動・GLB整合性検査を実機受入合格と扱わない。
- 修正対象：実階段の連続移動・床高さ・柱衝突、カメラ遮蔽、既存髪付き候補からの頭髪復元と外観検査、旧戦闘UI仕様との照合と検証ボタン除去、HUD重複解消。
- DEV限定。既存人物マスタ・共通アクション資産を再利用し、旧実行環境への依存を復活させない。修正後に実機再受入を行う。

### 2026-12-19 操作UI承認仕様
- 非戦闘時＝潜入時。独立した潜入状態・ボタンなし。敵発見で戦闘UIへ自動切替。
- 非戦闘：アイテム、破壊、条件成立時の一撃必殺。戦闘：アイテム、弱・中・強攻撃、防御、必殺技、ロックオン、対象切替。
- 抜刀・納刀は独立ボタンなし。破壊時に自動抜刀、打撃、納刀。通常移動では距離だけでしゃがまない。非戦闘は三人称。アイテム全画面・時間停止。
- 実機受入：城内階段の連続移動、人物表示と髪、HUD重複、上記ボタンとモーションを確認。起動検査のみでは合格としない。
- DEV限定。実装差異・実機未検証は未完了扱い。

## 2026-12-19 高モード：旧ゲーム切離し・承認済み資産移植（承認待ち）
- 現行DEVの2D配置正本／共通3D変換を継承し、ゲーム実行モジュールは `src/product-game/` にコピーし、旧研究ランタイムを実行時参照しない。既存正式公開経路を継続。不要旧ファイルの物理削除は新経路の実動作・研究ビューア残存・再現性確認後のみ行う。
- HUDの攻撃ボタンは新規定義し、戦闘時は右上ロックオン、弱・中・強、下段は防御・必殺技・アイテム。非戦闘時は破壊・一撃必殺・アイテム、前二者は条件で活性切替。対象切替・上中下段・抜納刀・着火・旧UIは表示用要素自体を除去。弱中強は別の威力・動作、必殺技はジョブ/MP管理。対象は自動で最近接、生存中はロック保持、死亡で再選定。
- 城の手すりはASSY部品として追加。区画準備中は現表示を保持し、遷移先が無効な場合は暗転しない。同一境界再試行は移動方向と位置で抑制する。
- モデルは承認済み顔回帰/アクションビューアの実物を回収し、元の髪・顔・UV・材質・骨格を保持。R53候補は不採用。顔だけのGLBや静的ポーズを動作付き全身モデルと誤認しない。入手元、SHA、骨格と動作、外観ゲートを確認してからゲーム資産として独立保存。共有顔台帳に女軍師・リュシアがないため、Libraryの既存GLBまたは端末からのエクスポートを照合する。動作付きモデルが得られなければ未完了とする。
- DEVのみ。テスト・実画面・公開リビジョンを照合し、未完了や欠落を隠さない。MAIN/STAGE/PRODまたは研究ビューアは改変しない。

## 2026-12-20 DEV 実機回帰修正（承認待ち）

- ユーザー指摘：走行が消失、連携攻撃が消失、セリフが消失、左上の「フィールド」と王都名・時刻が重複。城の追加指摘は内容確認待ち。
- 左スティックのみ。入力強度に応じた歩行～走行、全倒しで4.8m/s（暫定値、実機調整）、しゃがみは走らない。描画と入力の動作選択を共通定義。ボタン増設なし。
- 既存 arena-techniques の7技・最大5連携を製品モジュールへコピーし、旧下/中/上のコマンドを弱/中/強に変換。既存技名・倍率・動作を維持。先行入力は同一対象につき最大5入力、入力切れ・射程外・防御・必殺・死亡・対象変更で連携解除。連携完了技の実GLBの長さを使って動作時間を合わせる。連携状態と技名を戦闘HUDに表示。
- 旧章・NPC台詞は新作未確定のため混入禁止。収録済みの非物語戦闘掛け声を製品独立マスタ・製品用音源へコピーし、原文・読み・声クレジットを保持。暫定声は九州そら、既存登録済み音源のみ使用（端末合成なし）。攻撃・防御・被弾・戦闘開始/勝利・戦闘不能イベントに字幕と音声を接続。NPC会話の指摘は確認後扱う。ゲーム内クレジットを表示。
- 左上は地名/部屋名と時刻を単一の表示要素にし、王都では旧2重表示を除去。既存UI替換なし。旧実行時参照を再導入しない。
- 受入：実入力で速度・走行クリップ、7技とバッファ、登録音声ファイルと字幕・再生リクエスト、HUD要素1件を検査。正式DEV公開のみ、MAIN/STAGE/PROD変更なし。美術・実機評価と新作本編台詞は未承認。

### 追加回帰要件（2026-12-20）
- スティック方向への自動踏み越え・跳躍・胸高までの乗り越え。着地床・頭上空間・経路衝突を検査し、高すぎる壁は進入不可。専用モーション未収録の動作は明示する。
- 王城入口の地形・階段の連続性を調査・修正し手すり保持。遠景は大陸の配置全域を軽量表示し、近傍の詳細衝突と分離する。
- 抜刀・納刀アニメーション中は移動・攻撃を停止し、終了後スティック入力再開。
- 敵は視認喪失または交戦範囲外で追跡解除し、定位置へ帰還。帰還中は再交戦しない。
- 地名・地図とHP/MP表示領域を分離。
- 既存の利用条件確認済みBGMの実ファイルを製品用パスにコピーし、既存音声エンジンに接続。旧実行時依存は禁止。

- 街の会話も復旧。現行王都の住民配置を新規データとして定義し、敵AI・戦闘対象から分離。旧住民台詞の現行世界設定に矛盾しないものをコピーし、全文読みを定義する。録音未収録の住民台詞は端末の日本語音声が利用可能な場合のみ読み上げ、字幕は常時利用可能とする。

- 戦闘開始でロックオン有無に関係なく自動ズーム、終了で探索カメラへ補間復帰する。

- 追加：膝上の足上げ `step_up`、中段差の既存 `jump`、胸高の手掛け姿勢 `ledge_climb` を別クリップとする。骨格モーションの実データを新規製品エクスポートで焼き、衝突検査済みのルート移動と再生時間を同期する。手の接触位置は汎用姿勢であり、個別地形の手指IKは未実装。


## 2026-12-20 開発引継ぎ・移植・エリアロード確定ルール
- 新規チャットでは作業前にDEVの最新詳細設計書を必読とし、日次引継ぎ・過去チャット・最新コミットを照合する。即時モードを維持し、ユーザー明示指示なしに高モードへ変更しない。完了・未完了・検査結果を更新する。
- 旧研究環境の必要資産と推移的依存を製品側へコピー移植し、旧環境を変更せず実行時依存を禁止する。共通資産は重複させず、接続差分のみ改修する。移植元・移植先・差分・検査結果を記録し、独自の簡略化や再実装を禁止する。
- 完全シームレスを必須としない。大陸→ステージ→区間（エリア）→ASSY→部品の構造を維持し、未準備エリア境界を青色半透明壁で表示して進入を制限する。接近時に既存キャッシュと共通変換済み資産で先読みし、地形・建造物・人物・テクスチャ・衝突・階段床面・NPC・戦闘データの準備完了後に壁を解除する。体感待ち時間5秒程度を目標とするが、未準備のまま解除しない。エリア内はシームレス、隣接遠景は軽量表示を保持する。失敗時は現エリアを維持し再試行可能とする。
- DEV限定。MAIN/STAGE/PROD変更禁止。本節は設計確定、実装・実機検査は後続工程。

### 戦闘カメラ確定仕様（2026-12-20）
敵遭遇による戦闘開始時はロックオン有無にかかわらず自動ズームアップする。プレイヤーがロックオフした場合は戦闘を維持したまま遠目の視点へズームアウトし、再ロックオンでズームアップ・対象追従する。戦闘終了時は通常三人称視点へ補間復帰する。旧戦闘カメラを製品側へコピー移植し、既存衝突判定と滑らかな距離補間を維持する。実装・実機検査は後続工程。


## 2026-12-20 工程2-F 王城表示・階段通行の先行改修設計（未検証）
- 配置原本は capital-stage JSON、王城ASSYは objects.json。直接988部品、階段6箇所、各20段・蹴上25cm、左右手すり既存。再生成・重複追加を避ける。
- 移植元候補: src/world-movement-policy.mjs、src/stair-collision.js（必要時は spiral-staircase.js も依存調査）。移植先: src/product-game/ 配下。旧資産は変更せず、必要な機能のみコピーし既存共通処理へ接続する。
- 現行接続: map-studio.html → field-movement.mjs / field-traversal.mjs / map-studio-buildings.mjs。通常段差35cm、階段25cm。原因は未確定。床面取得・地形優先・階段開口・衝突・エリア境界の順に再現検査し、確認された差分のみ修正する。地下地形開口は別途検証する。
- 王城表示は配置→コンパイル→最適化済みパッケージ→描画の各段階で件数と座標を検証する。遠景LOD未完成を表示消失の確定原因としない。
- 回帰検査: 25cm段差連続昇降、階段上下・踊り場、左右手すりの通過阻止、壁抜け防止、地形段差、エリア境界、王城近遠表示。実機確認とCI結果を区別する。DEVのみ変更、MAIN/STAGE/PROD変更禁止。設計先行、実装・検査・公開は後続工程。


## 2026-12-20 工程2-H 共通配置制御の優先検証
城以外でも階段・壁の干渉が報告されたため、個別配置修正より共通制御を優先する。2Dチップ→メートル変換、モデル原点・接地、親子ASSYの行列合成・倍率二重適用、描画と衝突の座標一致、最適化前後の寸法保持を実データで比較する。城・民家・塔に共通の回帰検査を設け、既存資産を再利用し、原因確認後に製品側共通関数のみ必要差分を修正する。個別JSONの補正は共通制御の正常性確認後に限定する。原因未確定。DEV限定、旧研究資産およびMAIN/STAGE/PROD変更禁止。

## 2026-12-20 工程2-H～2-K 実装・検査中間記録
- 製品側 src/product-game/map-studio-buildings.mjs の配置変換を描画・衝突・実形状境界で共通化。capital-stage-layout.mjs は登録済み最適化定義を優先して占有範囲を計算する。名目寸法や一律倍率は変更しない。
- 連続踏面の衝突判定を修正（231d98e）。標準階段20段の上り下り、左右手すり、壁の計算検査成功。王城6階段の接続高さ一致、簡易接地条件で全120段登頂成功。実機・地形込みの通行は未確認。
- 2-H の Actions 50511567396 / 50511567376 成功。2-J の監査 50512003442 および 2-K の Actions 50512277058 / 50512277052 は記録時点で実行中。正式な回帰完了・公開とは区別する。
- 即時モードで可能な関連小工程をまとめて実行する。旧研究資産は最終差分なし、DEV限定。

### 回帰結果確定
2026-12-20: Actions 50512003442、50512277052、50512277058、50512316596 は全件成功。2-H～2-L の計算・既存CI検査完了。2-M はDEV公開のみ未完了。手動デプロイ起動は現接続で不可。実機通行と描画性能は未確認。専用階段回帰のCI恒久化は未実施。


## 2026-12-20 DEV公開確認・引継ぎ手順
正式公開は既存MAIN側 three-environment-pages.yml の workflow_run による自動実行を使用する。DEVの Eryndor data audit 成功後、リポジトリの actions/runs 一覧から Publish dev and stage playable previews を特定し、ジョブログの DEV_CHECKPOINT / DEV_SHA と対象ゲーム改修SHAを照合する。deploy-pages と Verify public URLs and production identity の成功を確認し、実行ID・対象SHA・結果を記録する。DEVに同YAMLがないことを公開不能と誤認しない。手動起動をユーザーに要求する前に既存自動経路を確認する。設計書のみの後続コミットとゲーム改修SHAを区別する。
公開証跡: run 50512602574、job 155861422201、DEV_SHA 2b38352b53bb290e947e297e85f41b7d76a8e8c4、デプロイおよび公開URL・本番同一性検査成功。先行記録の公開未完了を訂正する。実機検証と公開ファイルの独立バイト照合は未実施。旧 Capital runtime smoke run 50511514566 の失敗は別途調査対象。MAIN/STAGE/PROD変更禁止を維持する。


## 2026-12-20 実機指摘による再改修（承認待ち）
1. 人物寸法・カプセル基準でドア開口、入口接地、衝突を共通修正。2. 屋根・梁表示、屋内光源。3. 青色半透明の区画境界バリアを表示し、境界横断時にロードする。既存のエリアロード確定ルールに従う。4. 現在区画・周辺区画の先行ロード、負荷分散。5. 既存噴水ASSYを街・庭の2D正本に配置。6. 非戦闘アクションボタンで壁張り付き／しゃがみ。7. 敵接近による自動しゃがみ廃止。8. 一撃必殺はユーザー指示『相手が納刀するときまで有効』を原文保持し、状態遷移の意味を確認して実装。9. ノックバック。10. 剣エフェクト。11. セリフと操作ボタン重複解消、HP/MP重複表示整理。12. 戦闘自動ズーム・壁際カメラ。13. 破壊後の瓦礫・残骸。14. BGM・SEのマスター紐付けと戦闘開始・終了時の切替検査。15. 回帰検査・詳細設計更新・既存自動DEV公開とSHA照合。
旧研究資産は変更せず動作実績ある機能をコピー・共通化し接続差分のみ実装する。2D正本とASSY階層維持。DEV限定、MAIN/STAGE/PROD変更禁止。現時点は設計登録のみ、全15工程未実装。

### 区画境界・音源追加確定仕様
区画内はシームレス、隣接遠景は保持。青色半透明境界を表示し、接近時に先読み、横断時に必要なロードを行う。準備完了まで進入を制限し、失敗時は再試行可能とする。街・フィールド間は最大30秒程度を許容し、通常は5秒程度を目標とする。
BGMは大陸・ステージ・区画・建造物ASSY・敵グループのマスター参照、SEはオブジェクトとイベントに紐付ける。戦闘BGMを優先し終了後に現在地BGMへ復帰する。現行product-bgm.jsonでは街とフィールドはstock_coast、通常戦闘はstock_battle。実再生切替は未検証。音源の固定埋込みを避ける。

### 区画遷移の選択制（確定・上記自動横断仕様に優先）
青色半透明バリアを越える際は自動遷移させず、移動先名と「移動する」「キャンセル」を表示する。明示選択後のみ区画遷移・必要なロードを実行し、完了まで境界を通過させない。キャンセル時は現区画を維持し、接近中の先読みは許容する。同一区画内はシームレス。街・フィールド・城・ダンジョンで共通制御とする。工程3・4に含め、全15工程を維持する。実装・検査は未実施。

### 区画境界越しの景観維持（確定）
バリアの向こう側も地形・街・城・森林・人物を軽量LODで表示し、景観を途切れさせない。描画状態、ロード準備状態、進入許可を独立管理する。先読み完了のみでは進入を許可せず、明示選択と必要データ準備完了を条件とする。キャンセル時も隣接景観を維持する。工程3・4の受入条件とし、実装・検査は未実施。


## 2026-12-20 GitHub Actions基準の15工程集約
即時モードを維持し、15工程の受入条件を削減せず5バッチに集約する。A=1,2,5（建築・配置）、B=3,4（区画・先読み）、C=6〜10（潜入・戦闘）、D=11〜14（HUD・カメラ・破壊・音源）、E=15（統合検査・公開）。既存Actionsを優先し独立検査を並列化、依存する生成・検査・公開は順次実行。変更対象のみ生成し、失敗時は後続公開を合格扱いしない。DEV限定、MAIN/STAGE/PRODおよび旧研究資産変更禁止。民家床・踊り場 d851990、階段手すり・支柱 7eb2c13 はコミット済み、開口部柵・実機検査未完了。既存push起動のActionsを利用し、手動起動可能とは仮定しない。本節は工程計画の更新であり、全バッチ実装済みを意味しない。


### 保守欄：GitHub Actions並列検査・共通原因一括修正（2026-12-20）
即時モードで独立工程を並列化し、同一ファイルの更新は直列化する。既存Actionsを優先し、失敗ログを並列取得、共通原因を特定して一括修正し、再検査する。検査条件を緩和しない。実績：c13b00c0c89f60ade152887175da76500e75d879 でグリッド整数制約違反61箇所を修正、音源・テクスチャ・引継ぎ・建築GLB・エリンドルデータ・描画の6 Actionsが全件成功。並列検査方式を保守標準として採用する。全15工程の並列実装・DEV公開・実機通行は未確認であり、別途受入検査を行う。DEV限定、MAIN/STAGE/PROD変更禁止。


### 戦闘・人物衝突の追加要件（2026-12-20）
- 人物同士の物理衝突では双方に反対方向のノックバックを適用する。主人公・敵・味方・NPC共通。移動速度・体格・質量を考慮し、壁貫通と連続反発を防ぐ。
- 攻撃被弾は被弾側にノックバックと体勢崩しを適用。連続被弾で閾値に達するとダウンし、移動・攻撃を停止、一定時間後に復帰する。体勢崩しは時間で回復、防御・パリィで軽減する。
- 実装・実機検証は未完了。既存の戦闘共通制御を拡張し、個別キャラクターへのハードコードを避ける。


## 2026-12-20 DEV直接統合・検査引継ぎ
- 主人公・敵・NPCの衝突反発、被弾蓄積、ダウン2.5秒、復帰0.8秒（暫定）を接続。敵モーション・実機負荷は未検証。
- 青色境界、明示確認、先行読み込み、遠景霧距離、戦闘カメラ・字幕・簡易ヒット表示、音源設定保持を直接統合。隣接人物表示・技固有演出・実音声は未検証。
- 民家床・手すり、王城、噴水はマスター登録確認のみ。実通行と配置は未検証。
- 旧A〜Eバッチの未完了アサーションは残存。直接統合用の独立構文・単体検査を追加し、成功後も実機検査と公開SHA照合を必要とする。
- 検査対象の直前DEV SHA: 0086a16d979ee61f57659a6102df146bbde87228


## カメラ追加調整（DEVバッチ）
- 屋外距離13→10.4m、高さ8→6.4m。室内肩越し距離2.2m、戦闘1.9m、横オフセット0.55m（暫定）。壁衝突による短縮を維持。実機で要調整。
- camera-tuning.mjs を専用Actionsで適用・検査後DEVのみコミットする。公開は別途確認する。

- 公開チェックポイント: カメラ調整済みDEV db0266c4f202604053891830bdc879fc8a4a7814 を含む全直接改修を公開対象とする。Actions bot のコミット後に通常push検査を再起動する。公開SHA一致までは未公開扱い。


### 2026-12-20 実機再検証・戦闘移植再改修（未実装）
- 移動確認は座標ではなく移動先の街区・施設・エリア名称を表示。
- 実機報告：一撃必殺、コンボ、エフェクト、ヒット音、ノックバックが機能せず、移動すると戦闘が即終了する。
- 旧オープンワールドの動作実績あるコンボ・戦闘フィードバックを調査し、新側へコピー移植する。旧資産は変更しない。戦闘継続判定を移動・ロック解除から分離し、接触双方反発、被弾反発、連続被弾ダウンを実機確認する。
- 正式監査、DEV公開、公開SHA照合を必須とし、実機合格前に完了扱いしない。

### 2026-12-20 実機追加指摘（未実装）
- エリア移動確認の移動・キャンセル操作不能を修正し、移動先名称表示と併せ実ブラウザで両ボタンを検証する。
- 共通建造物ASSYの全室内壁の意図しない隙間を塞ぐ。入口および各室の通行開口に開閉可能なドアを設置し、開閉と衝突判定を同期する。窓は維持し、通行経路を塞がない。
- 室内カメラは進行方向優先の肩越し視点、切替ヒステリシスと平滑化、壁衝突回避を共通制御する。狭所で主人公が視界を遮る場合は半透明化を候補とする。実機で視認性を検証する。
- 先行の戦闘移植7工程と統合してDEVのみ検査・公開する。

### 戦闘移植の構造制約（2026-12-20）
旧OWは動作実績のある戦闘アルゴリズム・コンボ定義・演出資産の移植元とし、旧画面・旧入力・旧ワールド管理を丸ごと移植しない。新アプリの src/product-game 配下に独立した戦闘ドメインを維持し、ジョブ別技定義、キャラクター状態、入力バッファ、戦闘継続判定、衝突・ダウン、演出イベントを分離する。現行エリア管理・HUD・カメラ・音源マスター・アニメーション・共通物理へアダプターで接続する。戦闘状態は単一の管理元とし、描画やロック状態から独立させる。旧資産への実行時依存は禁止。移植元・移植先・接続差分・回帰検査を記録し、重複実装を避ける。実装は未完了。


## 2026-12-20 DEV C/D/E 統合検証追記

- b417c3b: 王都 smoke に既存 Eryndor 監査の建造物準備・人物リグ出力・索引生成を接続。制限30分。人物台帳の検証条件は維持。
- 1c5a395: 現行 fieldLocation HUD を検査。
- 9f2a956: 一撃必殺の死亡永続化、視界・高低差変化時の戦闘継続、部分ノックバックの回帰検査を追加。
- d71e3a0: エリア・屋内外切替時のカメラ補正履歴を初期化。ヒット表示240ms。
- 626eb6f: 登録済み一撃必殺モーション優先、ヒット高さ二重加算解消、HP/MP表示、移動先座標表記削除。
- 受入条件: 最新コミットの監査・ブラウザ検査・正式DEV公開の成功を確認し、実機でコンボ、戦闘継続、ヒット音、屋内カメラ、ドアと境界移動を確認する。未確認項目を完了扱いしない。
- MAIN/STAGE/PROD および旧研究資産は変更しない。独立改修は検査待ちで停止せず先行可能。


## 2026-12-20 実機再検証による未解決課題
- 城内（衛兵詰所）昼間でも視認不能。窓採光・配置済み照明の実効性を確認し、光源単位で改善する。
- 一撃必殺とコンボが実機で発動できない報告。警戒・背後・距離・LOS・入力受付・UI有効化を実機相当の統合検査で追跡する。
- 傾斜上のガードレール支柱埋没・接続欠落を共通配置処理で修正する。
- 古民家階段の壁干渉をASSY座標・縮尺・床開口・踊り場から検証する。
- 前回の起動smoke成功は上記の受入完了を意味しない。DEV限定で再改修する。


## 開発運用ルール：工程の最大並列化（2026-12-20）

- 即時モードを維持し、依存関係のない工程は可能な限り同一ターン・同一バッチで並列実行する。GitHub Actions の独立ジョブを活用する。
- 生成・検査・デプロイ待ちでも独立した調査・実装・回帰検査・設計更新を進める。待機は真に依存する工程だけに限定する。
- 同一ファイルの競合書込みを避け、依存関係・成果物・コミットSHAを明示して統合する。失敗時は該当工程のみ細分化し、他工程を止めない。
- 実施済み・実行中・未完了・阻害要因を区別して報告する。統合検査は必要な成果物が揃ってから実行する。
- dev限定。MAIN・STAGE・PROD・旧資産変更禁止。思考モード変更は利用者の明示指示時のみ。


## 2026-12-20 復帰モーション製品統合（承認待ち）
- 即時モード限定、devのみ変更。MAIN/STAGE/PROD・旧OW資産変更禁止。旧OWは移植元のみ、実行時参照禁止。新チャット開始時に本書と過去チャットを照合。「つ」「次」は実装指示。
- 5446ba84 の handover 50569579117、runtime 50569579098、recovery bake 50569579130 は成功確認済み。18種類の生成・既存クリップ保持・整合性メタデータ生成を再実行せず成果物を再利用する。
- 残5工程／3バッチ。A(1): 検証済みGLBと generated/prepared-building-regions/characters/product/ の人物台帳を統合。既存製品クリップ保持、SHA256・容量・人物ID・骨格照合、実再生を確認。B(2,3): 既存ジョブ→アクション→モーション・エフェクト・SE・ダメージ・当たり判定を接続し、マスタ重複禁止。ダウン・起き上がり・ノックアップ・パリィ追撃・上中下段防御、重力・地面・壁衝突、遠距離敵歩行平滑化。C(4,5): 全体回帰、不具合修正、本書更新、DEV公開と公開SHA照合。
- 独立工程を最大限並列実行し、失敗工程のみ細分化。Actions待機中も独立工程を進める。毎回実改修・コミット・検査・残工程／バッチ数を報告。現時点で製品GLB統合・実再生・公開は未完了。


### 2026-12-20 製品復帰統合・並列改修記録
- feca92da: 検査済み成果物の18モーションのみを製品GLBへ追加する統合スクリプト。製品形状・既存クリップ保持、骨格名・回転・縮尺照合、人物台帳SHA256・容量更新。不一致時停止。
- 20ee81d9: Eryndor監査の製品エクスポート後、ブラウザ検査前に成果物50570609752を統合。Blender再生成なし。監査50570880834実行中を確認。
- 957e1421: 通常ダウンから復帰状態への接続、復帰中の攻撃・防御・スキル抑止、主人公復帰クリップ公開。描画実再生・物理接続は未確認。
- 残5工程／3バッチ。即時・dev限定、独立工程並列、旧資産実行時参照禁止。検査成功前に完了扱いしない。


### 2026-12-20 戦闘・復帰描画統合チェックポイント
- 408abb8c / df91559b: 遠距離歩行8姿勢・36フレーム、復帰代表姿勢。遠距離復帰の連続再生と負荷は未検証。
- 7a6da79f / 61eabfba / 46d7fe4a: パリィ追撃の物理、敵アクションクリップ伝達。08de0bf1: 特殊技の時間共有と重複防止。
- 8f6c5df9 / 8fb6190c / 6772ffed / 3ec8d638 / f1172281 / 001670de: 技別ヒットイベント、軽量リング描画、主人公クリップ名解決、剣実座標、共通SE、剣軌跡。
- 091b234e / 91094ce5: 主人公復帰物理座標の反映。実機検証未完了。
- 8f6c5df9 の4 Actions成功。91094ce5 の runtime 50574037928、handover 50574037969 成功、Eryndor 50574037997 と Capital 50574037970 実行中。
- 残4工程／2バッチ。Bの実再生・当たり判定・音源・物理受入、Cの総合回帰・DEV公開SHA照合を残す。製品GLBと現行ビューアの読み込み先の一致も確認する。旧資産変更・実行時参照禁止。


### 2026-12-20 復帰GLB検査経路統一
- 50574037997 Eryndor audit、50574037970 Capital smoke は全ジョブ成功確認。ただし旧Capital smokeには復帰統合工程がなかった。
- 2ee358f2: Capital smokeにも既存成果物50570609752と共通integrate_product_recovery.pyを接続し、generated/prepared-building-regions/characters/product/commander-femaleへ反映。再生成なし。新CI結果、実再生、公開SHAは未確認。
- 残4工程／2バッチ。ジョブ・アクション統合、連続再生、物理、総合回帰、公開照合の受入条件を維持。DEV限定、旧資産変更禁止。

- 019ef158 / 90a563b2: 敵の攻撃連番を戦闘から描画へ伝達し、同一クリップ連続発動を再始動、指定actionClipを優先。実再生・遠距離復帰・非剣技の軌跡制御は未検証。残4工程／2バッチ。

- 451ee405: 剣士の通常攻撃のみ剣軌跡を表示、復帰中抑止。6a051575: 遠距離復帰は既存GLBから4方向×最大5姿勢、96pxの事前描画を生成し、個体別経過時間で切替。静止ダウンは1姿勢。起動時間・GPUメモリ・実再生は未測定。50575326540/543成功、監査・smoke実行中。残4工程／2バッチ。

- 0ea893f6: 共通ジョブID・スキルIDを主人公アクションに保持、敵剣撃の実クリップと時間を統一。6a051575 の4 Actions (50575412199/160/180/206) 全成功。B実装完了、実機受入・最新総合回帰・公開SHA照合は未完了。残2工程／1バッチ（C、B受入を含む）。


### 2026-12-20 実機受入追加課題
- 0ea893f6 の4 Actions全成功。ただし実機画像で衛兵詰所の極端な暗さ、坂道ガードレールの横木勾配不一致を確認。城・民家共通照明、地形勾配追従ASSYを修正対象とする。
- 戦闘間合いと身体重なり防止、武器実座標の接触判定と軌跡・ヒット位置・SE・ダメージ同期、技・コンボの実発動を再検査する。
- 一撃必殺は敵が構えるまで有効。単なる戦闘開始や接近だけで無効化しない。構え状態を基準にする。
- A: 照明・柵、B: 間合い・接触同期・技・一撃必殺、C: 回帰・DEV公開・実機受入。DEV限定、旧資産変更・実行時参照禁止。現時点は追加仕様記録のみ、実装修正未完了。

- 8410e9b5 / 8189fd2a / 481ca8a8: 室内環境光下限、構え猶予0.65秒と一撃必殺UI。03f1f808: 剣必殺を接触待ちに変更。最新map-studio改修: 剣必殺軌跡と敵の最低間合い1.45m（地形・衝突確認付き）。実機・回帰未確認。柵ASSY経路と技実発動は残課題。


### 2026-12-20 傾斜ASSY・敵技・死亡演出チェックポイント
- 02c0b814 / 9f057341 / e5c14101: 現行product-gameの柵傾斜ベイク、ASSY部品と衝突形状の更新、キャッシュ10。支柱・土台は垂直、横木は地形追従。描画・衝突・負荷の受入未確認。
- eec7c6fb / 6d6a697b / 99250c96 / 67364efd: 剣必殺MP発動時消費、技名表示、一撃必殺は方向不問・構え前・距離/LOS条件、成功イベントで1.5秒ズーム。実機未確認。
- 57a0396b / 2b8110b5 / be3d8d32: 死亡転倒後2秒保持、0.5秒透明化、描画除外。敵ID単位のタイマー。5390abbe: LOD再選択100ms、位置更新毎フレーム。実機未確認。
- 1c953e6d / b97f5fb7 / 6cd76963: 敵技名と共通マスタによるMP・射程・クールダウン選択、3回に1回必殺優先（暫定）。156c8c66: 構え前一撃必殺回帰追加。
- 残7項目／3バッチ。剣接触同期、一撃必殺カメラ、死亡連続動作、室内照明、遠距離歩行、古民家階段、総合回帰・公開SHA照合。検査成功前に完了扱いしない。5390abbe の4 Actionsは待機または実行中。即時・dev限定、独立工程最大並列、旧資産変更・実行時参照禁止。


### 2026-12-20 追加改修・検証引継ぎ
- a7efaccf: 一撃必殺成功カメラの回帰条件更新。
- c1364e06 / 58f4d0d0: 通常建物室内環境光下限0.85、洞窟維持、成功時横視点距離下限屋外2.5m・屋内1.5m。
- 6b57270d: 古民家階段踊り場追加、床外支柱削除。壁干渉の実機確認は未完了。
- 1bc724d6: 死亡時刻を遠距離転倒描画へ共有、死亡マーカー非表示。
- c9550f16: 遠距離歩行24段階、個体別位相・速度・クリップ長連動。
- 4fbb8cb6: 剣接触時ダメージ、通常初段判定開始15%、複数ヒット窓を分離。一撃必殺は別処理。
- 04f12ed0: 新本編側描画監査へ切替、100枚・死亡直後保持・終了後除外を検査。
- 以上はDEVのみ。暫定照明・カメラ・接触補正値は実機で調整。最新Actions全成功、公開SHA照合、実機確認を完了条件とする。旧OW・MAIN・STAGE・PROD変更禁止。


### 2026-12-20 戦闘演出追加改修
- a9aeb497 / ca2e57a6: 長押し選択抑止、構え0.65秒＋初撃猶予0.85秒。公開SHA ca2e57a6 確認済み。
- 6254afd1 / 5caffb77: 敵水平ノックバック3倍、コンボ継続時は射程上限を維持。コンボ7種の再検査成功。
- afdab05f: 衝撃波最大6、粒子プール最大48、剣軌跡強化。実機FPS未測定。
- b91789ad / 34fbdda5 / 12afe49e: 戦闘セリフ37本（録音8、字幕のみ29）、音声整合性と字幕回帰検査。追加音声未生成。
- 12afe49e のDEV runtime regression成功、総合監査・引継ぎ検査実行中。公開SHA照合と実機受入を残す。DEV限定、旧資産変更禁止。

### 2026-12-20 実機指摘追加・並列改修
- 6e3b74bd: FOV65→104、戦闘距離連動カメラ拡大。5d47a50a/74f1321b/500b17fe: 剣接触窓40–95%、厳格接触・背面制限、地形接地補正を本体接続。屋外NPC青・敵赤。ffa5ba2a: 多層衝撃波。cd42fcc8: 被弾硬直。ae3862a5: 抜刀時間＋0.2秒まで敵攻撃待機。全て実機未検証。
- 残工程は独立並列: A 戦闘物理・敵攻撃同期・移動硬直・ダウン接地、B 昇降機案内/乗降・噴水水流・屋内地図、C 敵配置増加（暫定3倍、衝突/負荷検査）、D ダッシュ/回避/奥行き/ジャンプ攻撃、E 共通骨格・アクションマスタ連動の剣術モーション（暫定84）と戦闘音声（暫定150、既存37のうち29字幕のみ）、F 回帰・総合監査・DEV公開SHA照合。失敗工程のみ細分化。DEV限定、旧資産直接参照禁止。実機受入は別途。

- バッチB追加受入条件: 民家・古民家・大型民家・城等の共通建造物ASSYで入口・室間開口をドア化し、不要な壁隙間を閉鎖する。柱・梁・家具・階段・扉の干渉を実寸・回転・縮尺適用後の衝突形状で検査。入口から各室・階段・踊り場への人物カプセル通行経路、扉の開閉軌跡と衝突同期、床支持を検証する。構造柱は無条件削除せず移設または開口補強を行い、意図した接合は誤検出から除外する。全ASSY共通監査をActionsに組み込み、失敗ID・部品ID・座標を報告し個別修正する。実装・検査未完了。

- バッチB/C追加: 街の生活感・景観を強化。市場の露店/商品/樽/木箱/荷車、商店看板/庇、街灯/ベンチ/花壇/噴水/井戸、庭木/植栽/石畳/排水溝、城下町の旗/彫像等を地区用途に応じて配置。既存ASSYを棚卸しし、不足・低品質品は原画→部品分割→採寸→材質/形状/接続JSON→Blender→GLB→原画照合の共通逆算工程で生成する。2D正本に配置し3D変換時に衝突・通路幅・接地・縮尺・LOD・インスタンス化を検査。実行時の無秩序なランダム配置は禁止。スマホ性能を維持し、原画未照合の資産は逆算完了扱いしない。未実装。

- NPC会話拡張: 町・城・民家のNPCに共通性格ID（明朗、寡黙、心配性、陽気、真面目、短気、親切、高慢を初期候補）、職業、口調、会話セットを設定。自発独り言、近隣NPC同士の応答、主人公への接近挨拶、話す操作の個別会話を分離し、時間帯・天候・場所・戦況で選択。頭上吹き出しは距離・遮蔽・表示上限・発言クールダウンを設け、操作UIとの重複を回避。既存会話・音声処理を再利用し、戦闘中の一般会話は抑制。仮住人にも安定IDに基づく性格を付与する。未実装。

- 2026-12-20追加実装記録: 86356a6d仮住人、9d89ac01性格マスタ、d50e2285会話接続、877a9e7d吹き出し、de1d0620接近挨拶/応答、e410eccc昼夜雨天、336065a4遮蔽/床回復、c3abc5af/af2ccb5d民家3種仮開扉、2815cb9f/658568ea住人床候補/重力重複防止。町・城内外の逆算景観強化を対象とする。すべて実機未検証。残A/B/D/E/F。ドア動的開閉・全ASSY干渉監査・職業会話・景観資産生成は未完了。


## 2026-12-20 全製品3D資産共通の逆算新規造形規約（確定・全工程に優先適用）
- 対象は人物・モンスター・動植物・地形景観・建造物・建築部品・可動設備・家具・生活用品・武器防具・装飾品その他すべての製品用3Dオブジェクト。個別工程や街・城・昇降機・噴水に限定しない。既存製品資産も棚卸しし、本規約に未適合の資産は新規造形対象とする。
- 高品質な原画・多方向参照→部品分割・背景除去→採寸・形状・曲面・厚み・材質・接続解析→共通JSON→Blender部品新規造形→ASSY統合→多方向レンダリングと原画照合・反復補正→GLB・LOD・衝突・製品マスタ登録を共通工程とする。原画不足は未検証として管理し、見えない部分の推定を明示する。
- FF15相当のリアルなファンタジー品質を目標とし、人物は既定の個別品質基準も維持する。簡易箱・円柱へのテクスチャ貼付のみ、原画未照合、仮モデルの流用を完成扱いしない。基本形状の利用自体は造形工程として許容する。
- 可動部・骨格・モーション・開閉・衝突・接地・破壊・燃焼・煤・老朽化等は対象資産の性質と既定仕様に応じて共通マスタへ接続する。近景品質とスマホ向けLOD・インスタンス化・テクスチャ最適化を両立する。
- 既存共通逆算プログラム・マスタ・骨格・ASSY構造を再利用し、旧OWは移植元のみ、実行時直接参照禁止。独立生成をActionsで並列化し、規約適合済み資産は入力・生成条件・成果物ハッシュにより差分再生成を省略する。失敗工程のみ細分化する。
- 即時モード・dev限定、MAIN/STAGE/PROD・旧研究資産変更禁止。従来残18工程／5バッチに対する追加工程数は全資産棚卸し後に確定する。本節は全体設計規約の確定記録であり、逆算生成・実機検査・公開完了を意味しない。

### 全資産共通：無料画像認識・計測からBlenderへの自動接続（確定）
- 原画解析は無料・オープンソースのCPU対応ツールを優先する。OpenCV（輪郭、特徴点、画像補正、寸法比、投影照合）、MediaPipe（人物の顔・身体・手のランドマーク）、SAM系の軽量モデル（部品マスク候補）、COLMAP（実写多視点で対応点が成立する場合のカメラ・形状推定）を用途別候補とする。採用前にコード・モデル重み・依存ライブラリの商用利用条件、CPUメモリ・実行時間を確認する。無料と商用利用可能を同一視しない。
- 画像認識結果を部品ID、マスク、輪郭、特徴点、寸法比、推定奥行き、材質、接続点、信頼度、参照画像IDを含む共通JSONに変換する。絶対寸法は既知寸法またはマスタ基準を必要とし、単一画像から隠れた形状を確定しない。
- BlenderのPython APIをヘッドレス実行し、JSONから部品メッシュ・曲面・UV・PBR材質・ASSY・必要な骨格/可動部を生成する。多方向レンダリングをOpenCV等で原画と比較し、誤差と未確定部分を記録して再補正する。画像認識ソフトの出力だけで完成扱いしない。
- GitHub Actions CPU環境で資産単位に並列実行し、既存共通逆算処理・MediaPipe接続を再利用する。重いモデルは軽量化または適切なCPU代替を選ぶ。原画・解析JSON・生成スクリプト・BLEND/GLB・比較結果を追跡可能にする。DEV限定。具体的なモデル採用・実装・生成は後続検証とする。

### 顔・汎用画像解析の追加選定候補（未採用含む）
- MediaPipe Face Landmarker: 顔478特徴点・表情 https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker
- DECA: 顔3D復元・凹凸・表情 https://github.com/yfeng95/DECA
- MICA: 個人固有の顔形状推定 https://github.com/Zielon/MICA
- 3DDFA-V2: 顔3D形状・姿勢推定 https://github.com/cleardusk/3DDFA_V2
- OpenSeeFace: CPU顔追跡・表情 https://github.com/emilianavt/OpenSeeFace
- OpenCV: 汎用輪郭・採寸・原画比較 https://opencv.org/
- Depth Anything V2: 顔・建造物等の相対奥行き推定 https://github.com/DepthAnything/Depth-Anything-V2
- Open3D: 点群・曲面復元 https://www.open3d.org/
- scikit-image: 画像解析・形状計測 https://scikit-image.org/
- Pillow: 原画前処理 https://python-pillow.org/
- Meshroom/AliceVision: 多視点復元候補 https://alicevision.org/
- 既記載のCOLMAP・SAM系も比較対象とする。顔専用モデルを建造物へ直接適用せず、汎用解析・共通JSON・Blender新規造形基盤を全資産へ横展開する。既存採用実績を優先し、候補はCPU動作・精度・商用利用条件（コード、重み、学習資産、依存モデル別）を検証してから採用する。GPU必須・非商用限定の候補は製品用CPUパイプラインに無条件採用しない。本追記は候補登録であり導入完了ではない。


### 後続別枠：城制作時点からの逆算造形適用監査
- 現行機能改修完了後に実施する。城制作時点まで履歴を遡り、人物・建造物・家具・自然物・装備等の全製品用3D資産について、原画、多方向画像認識、分割・採寸、共通JSON、Blender造形、ASSY、原画比較・反復補正、GLB/LOD/衝突・マスタ登録の実行証跡を監査する。
- 方針記載のみを実施済みとみなさない。資産単位で適合・部分適合・未適用・証跡不明を分類し、適合済みは再利用、未適合は不足工程のみ補完または再生成する。簡易形状は完成品扱いしない。
- 現行の機能改修の残工程・バッチとは別枠とし、監査・再生成は後日着手する。旧資産の直接参照禁止、dev限定、無料ツールの商用ライセンス・CPU対応確認、差分生成の既存規約を維持する。


### 2026-12-20 最新DEV差分改修（承認待ち）
- 基準2ae509fe。A: 既存剣接触・攻撃予約・防御・復帰を維持。接触区間をフレーム時間と交差させ、無効な剣座標は採用しない。抜刀前に受理した一撃必殺は命中時の距離・遮蔽・被弾状態を再検査し、構え遷移だけで取消さない。
- B/D: 昇降機の連続補間・操作制限、ダッシュ/後退/左右ステップは既存実装。共通canPlaceを関数外からも呼べるようにし、地図境界、有限値、ASSY、柵の判定を共通化。ステップは既存arena_evade/retreat_guard/ combat_walkクリップを使い、移動時間と同期。床・扉の動的機構、全ASSY干渉、景観、職業会話、ジャンプ攻撃、84モーション・150実音声の不足分は別途実装/棚卸し継続。
- F: 既存CIを使用し、実機未確認。Eryndor監査50602272354の結果を確認するまで公開完了とはしない。DEV限定、旧OW変更/実行時参照禁止。


### 2026-12-20 DEV差分実装・進捗台帳（実機承認待ち）
| 機能 | 状態 | 証跡・不足 |
|---|---|---|
| A 剣の接触窓・無効座標・受付済み一撃必殺 | 回帰検査合格 | 8aa2a26e / 6eda8706、DEV runtime regression 50602941298。ブラウザ・実機の同期未承認 |
| A 攻撃予約、コンボ、防御、パリィ、ダウン・復帰 | 実装済み | 既存維持、映像・SE・実機受入は別 |
| B 昇降機の連続昇降・操作制限・到着衝突 | 実装済み | 既存補間を維持、8aa2a26eで共通衝突関数のスコープ欠陥修正。物理床・扉連動は部分実装 |
| B 民家・城の可動ドア | 部分実装 | 暫定開扉あり。全可動ドア同期未完 |
| B 全ASSY干渉対策・街景観・室内照明・階層地図 | 部分実装 | 既存ASSY・照明・地図は維持。全資産の通行・配置受入未完 |
| B NPC職業・性格・階層床・仮住人台詞 | 回帰検査合格 | 6eda8706、50602941298。外見、全職業・会話実機受入は未承認 |
| D ダッシュ・後退・奥行きステップ | 実装済み | 8aa2a26eで衝突関数と実クリップの再生時間接続、実操作未検証 |
| D ジャンプ攻撃 | 未実装 | jump_slashクリップは実在。空中入力・命中・接地の接続未完 |
| E 剣術84種 | 部分実装 | Eryndor 50602272354の製品エクスポートログで基本攻撃/反撃18名、関連構え・防御・回避・抜納刀・戦闘歩行等12名、別工程で復帰18クリップ統合を確認。84の正本との対応・重複除外・不足生成は未完 |
| E 戦闘音声150種 | 部分実装 | 製品台帳37件、実WAV8・字幕29。録音不足142（旧資産棚卸し前）。追加生成未実施 |
| F 総合検査・DEV公開 | 部分実装 | 6eda8706のruntime・handover成功。監査50602272354はNPC会話中のBGM待機でタイムアウト。NPCの追加会話を最後まで閉じ、会話停止中も音楽更新を継続する。最新のブラウザ検査・公開SHA・Pixel 8a実機未確認 |

- 上記の回帰検査合格は指定の自動テストのみ。DEV公開済み・実機承認済みへの繰り上げは禁止。旧OW実行時参照・変更なし。


### 2026-12-20 D ジャンプ攻撃差分（承認待ち）
- b6c8a39fのruntime/handover/Capital/Eryndor 4件成功を確認。既存攻撃・昇降機・NPC改修は再実装しない。
- 剣士の必殺メニュー内に「ジャンプ斬り」を追加（暫定SP15、MP0、再使用3秒）。既存jump_slashクリップと共通剣接触窓・命中・SE・スキル表示を再利用し、別攻撃基盤を作らない。
- 既存traversalの足元座標・描画同期を使用。設定重力から放物線を作り、同一階層内で最大0.55m前進、敵との最低間合い1.45mを維持。発動前に地面・着地点・頭上と経路の人物衝突を検査し、被弾・衝突・敵消失時の命中取消と落下を統合。昇降機/移動/ガード操作とは排他。既存剣の実接触判定を必須とする。数値は実機受入で調整。
- 既存qa/product-game.test.mjsに弧、天井、段差、入力、実接触・取消の回帰を追加する。DEV限定、実機承認・公開は別。

- D実装: 既存必殺メニュー内入力、SP消費・MP非消費、jump_slashクリップ、共通接触・重力放物線・着地/天井/経路検査、動的取消を接続。ローカル製品回帰34/34合格・HTMLモジュール構文合格。実操作、実機、最新Actionsは未承認。残B/E/FおよびA/D実機受入を維持。


### 2026-12-20 B ASSY干渉監査差分（承認待ち）
- 共通buildingCollision/buildingGround/buildingBlockedを用い、コンパイル済全ASSYの登録入口、室内、階段、昇降機、扉、床、出口の基準点を人物カプセルで診断する。配置回転・縮尺を適用し、床不足・衝突部品パス・座標・階層をJSONで報告する。入口/扉/出口はローカル二軸で短い横断経路も検査する。地形側支持未確認・意図した家具や接合などの候補は自動削除しない。全室の長距離連結性と可動部の軌跡は別検査、基準点監査だけで全ASSY合格にしない。
- 既存製品回帰に診断を組み込み、既知の候補を記録し、実装済み通路回帰は維持する。DEV限定。


### 2026-12-20 ASSY アクセス監査・局所修正実績（dev）
- 共通 buildingCollision / buildingGround / buildingBlocked と配置変換を再利用し、登録済み building-assembly 92種類の mapFeatures 109点を監査（45°回転配置、人体半径0.28m、高さ1.75m、段差許容0.35m）。入口ではローカル2軸の横断も評価する。既存 product-game 回帰に統合し、別基盤は作成しない。
- 修正前：88点通行候補、18点干渉、3点敷地側支持未確定。修正後：96点通行候補、10点干渉、3点敷地側支持未確定。店舗・鍛冶屋の入口中央の既存柱を左右の柱へ配置変更、敷物の衝突を歩行可能として修正。各入口の支持あり横断を回帰で固定。
- 状態：監査・上記局所修正は実装済み、ローカル回帰35/35合格。全通行経路の連続探索、残り10点の家具等の実害判定、3点の敷地接続、動的ドア等の実機承認は未完了。監査で検出しただけの家具等は自動削除しない。DEV公開・実機は未確認。旧OW変更・参照なし。
- ジャンプ斬り実装 f95ff99750247cdc2d289d8c1a8881d0315ebc35 の push Actions：DEV runtime regression / DEV handover integrity / Eryndor data audit / Capital runtime smoke 全成功。


### 2026-12-20 B 室内仮住人の実床・部屋範囲検査（DEV・承認待ち）
- 基準743e39a2。ASSY監査92種109基準点の再現で、96点通行候補・10点干渉・3点敷地支持未確定。家具のある室中央は必ずしも通行点ではないため家具を削除しない。
- 仮住人の配置はコンパイル済み部屋四隅と配置回転・縮尺を使い、人体半径0.32mの余裕、実際のASSY支持床、同じ階層、共通衝突、地図範囲を検査する。床未支持・不正高さ・通行不能地点への仮配置は拒否。既存NPCマスタと配置上限を維持。
- 回転45度・縮尺1.2の大型民家（食堂・寝室）の家具避け、実床、地図通行不可、無効な実行時高さを対象に追加テスト1/1成功。全回帰はActions待ち。ASSYの基準点10干渉・3敷地支持未確定、動的ドア/昇降床、景観、E不足資産、F総合受入は残課題。旧OW変更・参照なし。


### 2026-12-20 残7工程統合差分（設計先行・承認待ち）
- 基準75e55a74。A/Dの既存戦闘・ジャンプ・歩行・NPC床修正は維持。B1: 登録済み扉ASSYを利用し、開閉角と表示・衝突を同じ状態から更新する。閉扉時通行不可、開扉時通路を確保し、人物との干渉中は閉鎖しない。B2: 既存昇降制御に実支持面・安全な乗降と階層/扉連動を接続する。固定床/シャフトは支持・落下を検査してから変更し、通行未確認を完了扱いしない。
- B3: ASSY監査の10干渉・3敷地支持未確定は基準点と実通路を分け、家具は削除せず局所通行/マップ基準点を修正。B4: 景観は2D正本に既存登録品を配置し、原画照合未確認の新規資産を承認済み扱いしない。
- E1/E2: 既存実クリップ/実音声と正本を照合して重複除外。未収録の読みと声ライセンス・アクション対応を検査し、実生成できないものは不足と明記する。既存の共通製品エクスポート/音声マスタを利用。
- F: 同一DEV SHAの構文・単体・全体監査・ブラウザ検査を既存Actionsで確認し、成功した既存正式公開経路のみ使用する。main等への変更は本指示では禁止。公開マニフェスト照合と実機受入は別に記録。


## DEV改修再開時の実行手順（2026-12-20）
- 「つ」「次」は実装実行指示。即時モードを維持し、DEV限定で最初にGitHubツールを実行する。説明だけで終了しない。
- 最新対象ファイル取得→改修→blob SHA指定で書き込み→コミットSHA確認。停止時は未呼出・取得失敗・書込失敗・Actions失敗を区別する。
- 実績: 9049864a（破壊差分の一度限りの初期化）、a57b13c6（王城の用途別絨毯配置）。ツール再実行で復帰したが内部停止原因は未特定。実機・Actions未確認。
- 王城内装は各部屋の用途に合わせ、厨房・浴室・訓練場への一律絨毯配置を避ける。既存ASSYを再利用し干渉検査を行う。

## DEV改修バッチ運用原則

- 原則としてコード・データ改修とテストは再実行可能なバッチにまとめ、GitHub Actions の dev 専用実行環境で処理する。
- 最新 dev を取得し、対象パスと前提条件を検証してから差分を生成する。構文検査、単体テスト、整合性検査、関連回帰検査を実行し、成功時のみ改修差分を dev に反映する。
- MAIN・STAGE・PROD・旧OWへの書き込みは禁止。既存マスタ・ASSY・共通関数を再利用し、破壊状態と原形データを分離する。
- 再実行時の重複改修を防止し、工程別ログ・チェックポイント・対象SHAを記録する。失敗時は公開せず、原因を修正して再検査する。
- バッチ自体の導入・修正は直接コミット可。通常の改修はバッチを優先し、Actions の実行結果と公開SHAを確認する。

### DEV 王城照明範囲補完（実機承認待ち）
- 同階層の部屋前後の照明範囲不足候補を既存光源設定で補完。追加ID: coverage-room-8-rear, coverage-room-8-front, coverage-room-9-rear, coverage-room-9-front, coverage-room-10-rear, coverage-room-10-front, coverage-room-12-rear, coverage-room-12-front, coverage-room-13-rear, coverage-room-13-front, coverage-room-14-rear, coverage-room-14-front, coverage-room-16-rear, coverage-room-16-front, coverage-room-17-rear, coverage-room-17-front, coverage-room-18-rear, coverage-room-18-front, coverage-room-20-rear, coverage-room-20-front, coverage-room-21-rear, coverage-room-21-front, coverage-room-22-rear, coverage-room-22-front, coverage-room-24-rear, coverage-room-24-front, coverage-room-25-rear, coverage-room-25-front, coverage-room-26-rear, coverage-room-26-front, coverage-room-28-rear, coverage-room-28-front, coverage-room-29-rear, coverage-room-29-front, coverage-room-30-rear, coverage-room-30-front。同時有効光源上限は維持。実機の暗さの根本原因と描画選択は未確定。再実行時は既存範囲を照合する。


### ドア・昇降機の追加回帰要件（未実装）

- 開放時の旧位置の衝突判定を除去し、可動ドア本体に追従させる。
- 王城・民家・塔等の必要な入口のドア欠落を検査し、マスタ・ASSYで補完する。意図的な開放型は除外。
- 昇降機不在階の進入防止、挟み込み防止、通行回帰検査を行う。


## 2026-12-21 DEV残工程・省使用量運用／即時モード引継ぎ（最新・承認待ち）
- 基準DEV e5161a91ea52625e1d16f9bbc3674343c7064272。runtime 50628446143、handover 50628446029、Eryndor 50628445970、Capital 50628446008 は全成功確認。直近の昇降機修正 e5161a91/038b3e49/4a04b747/3ffc038c/990e4bf9 等は再実装しない。実機の乗降・挟み込み・落下検証は残す。
- 正式DEVメニュー（map-development-menu.html、公開時 map-studio-dev/index.html）はゲーム確認の入口をエリンドル大陸2Dに統一し、制作管理メニューは維持する。大陸2D→選択地点の地域2D編集／3D確認→既存最適化保存・ゲーム表示を維持。メニュー上の直接3D、テストマップ、旧研究ビューアへの導線を廃止する。2Dマップチップ設定・地域2D編集、オブジェクトマスター、建造物・ASSY、音源管理、共通3D生成スタジオへの制作導線は維持する。旧資産・各管理ツールの実体は削除せず、既存公開基盤および他環境は変更しない。ゲーム内ワープと同一2D→3D変換の内部導線は維持する。
- 残13項目を固定ID R01〜R13 で管理する。A=R01 可動ドアの表示・衝突同期、R02 必要入口のドア配置、R05 ASSY干渉、R06 階段・踊り場。B=R03 昇降機安全、R04 階選択・乗降。C=R07 照明・内装・絨毯、R08 街景観、R09 噴水。D=R10 剣術84種、R11 実戦闘音声150種。E=R12 総合回帰、R13 正式DEV公開・公開SHA照合。別枠の全資産逆算監査は後続。R03/04は実装済み・検証残、R07は既存内装データ改修済み範囲あり。他は証拠照合後に状態を更新。
- R01 は既存 updateDoorGeometry / advanceDoorGeometry / applyDoorGeometry / tickBuildingDoors を再利用。閉位置衝突が残る場合は描画スロット、破壊時の衝突配列再構築、コンパイル済みパスを照合し、同一姿勢の置換を検証。R02 は既存 arch-assembly-door を実開口寸法に合わせて採用、意図した開放型や橋を無条件に塞がない。入口・部屋・階段を人物半径で検査。R09 は既存噴水ASSYと水表現を先に照合する。
- 使用量抑制：大きいマスター全体や履歴をチャットへ出力せず、機械側でID抽出・小差分生成・構文/回帰試験。標準バッチの作成・更新はまとめてコミットし、固定前提と再実行性、変更対象限定、失敗時の反映禁止を使う。生成・テスト・ログ抽出はActionsへ移し、完了済み生成物を再作成しない。高負荷の全体CIはまとめた変更単位で実行。使用量そのものの保証はしない。
### 即時モードに戻すときの実行契約
1. **最初にGitHub接続→devの最新HEAD取得→本書末尾と docs/INDEX.md から最新日次引継ぎ・短い残工程台帳を読む。** AGENTS.md、要件/基本/詳細設計の正本を参照する。フルログ・巨大JSONを回答へ転載しない。引継ぎ台帳は本書へのリンクから読む。
2. 「つ」「次」は指示済みの実作業。台帳の次の未完工程ID、対象パス、実行コマンド、受入条件を使い、対象ファイルの最新SHAと既存実装を照合。独立工程を一括、同一ファイルを直列。コード/データを実変更するか既存Actionsを実行し、説明のみで完了扱いしない。
3. 失敗した工程だけ1変更・1検査まで細分化。ツール未呼出・取得失敗・書込失敗・Actions失敗を区別し、具体エラーを記録。ツールがあるか再確認し、成功したファイル・テストの再実行を不要に繰返さない。モードはユーザー指定を維持。
4. 完了・実装済み実機待ち・未実装・阻害を区別し、毎回 **新規コミットSHA／Actions ID・結果／残工程数／次のID** を短く報告。台帳更新は検証後にまとめ、根拠のない完了登録を禁止。MAIN/STAGE/PROD・旧OWは変更禁止、正式公開が起動できないときは未公開と記録する。旧OWは実行時参照しない。
5. 資産は既存マスタ・ASSY・共通骨格・アクションマスタ再利用。不足は原画・画像認識・採寸・Blender逆算方式および商用許可済み音源を使う。数字を満たすための複製・字幕・仮モーションは完成数に入れない。
- 短い状態台帳の正式パス：docs/design/dev-resume.json（整備対象）。最新HEAD照合の上、個別の実装実績は日次引継ぎへまとめる。


## 2026-12-21 共通資産生成Studio追加残課題（G01〜G09・未実装/棚卸し待ち）
- 既存R01〜R13を保持し、その後G01〜G09を順次実施。人物で確立後、モンスター、建造物・一般オブジェクトへ汎用化する。既存共通3D生成Studio、マスター、ASSY、生成バッチを優先再利用し、重複基盤を作らない。
- 原画・分析/造形JSONを正本、GLBを再生成可能な成果物とする。画像生成は利用上限・認証・費用をCPU分析から分離。公開画面にGitHub認証情報を埋め込まない。人物GLBのスキン/逆バインド行列は保持し、実行用は必要に応じ事前バイナリ化する。
- 共通工程：資産選択→原画作成/登録→分析/採寸→JSON→Actions起動→Blender生成→比較/3D検査→承認/差戻し→マスター登録。種別別の分析・生成・検査アダプターを使用。承認前は本編採用しない。失敗時は既存採用版を保持。
- G01: 既存人物・骨格・モーション・音声・生成Studio/Actions棚卸し。受入: 既存資産と実装済み機能の対応表、重複排除。
- G02: 共通原画登録・2D分析・採寸。受入: 人物選択→原画生成指示/登録、4方向・顔・手指、MediaPipe/OpenCV/rembgのCPU分析、部位JSON。
- G03: 共通骨格・モーションJSON正本化。受入: 既存GLB抽出、階層・基準姿勢・逆バインド・ウェイト整合、リターゲット、実再生一致。
- G04: 生成Studio・Actions統合。受入: ボタン起動、認証安全化、進捗・履歴・差分再生成、Blender GLB/LOD、原画比較。
- G05: 髪・表情・口形・音声・アクション同期。受入: 髪ボーン物理、瞬き・表情、実音声音素同期、人物固有セリフ/声、共通アクションIDと職業・SE・命中連動。
- G06: 承認・人物登録・実機検査。受入: 3Dプレビュー、差戻し、承認済み版保護、人物/オブジェクトマスター登録、Pixel実機。
- G07: モンスターへの汎用化。受入: 共通生成基盤に種族別骨格・四足/多足・翼・尾・攻撃・鳴き声を接続。
- G08: 建造物・一般オブジェクトへの汎用化。受入: 共通生成基盤に部品寸法・ASSY・材質・可動部・衝突・破壊/燃焼/老朽化・LOD・2D配置を接続。
- G09: 共通生成総合回帰・DEV公開。受入: 資産種別別品質ゲート、承認・参照整合・公開SHA、既存機能維持。
- 即時引継ぎは dev-resume.json の generationBacklog を参照。既存R工程の完了数と混同しない。DEV限定、旧OW直接参照禁止。実装・検証の証拠が得られるまで完了扱いしない。


## 2026-12-21 実機追加受入 M01〜M06・省使用量実行契約
- 正本台帳 dev-resume.json の mobileAcceptance を参照。M01 足元埋没・着地補正、M02 落下高度/速度ダメージと落下/着地モーション、M03 昇降路と階段出口の分離・全階乗降、M04 戦闘入力/カメラ/ロックオン、M05 王城内装寸法、M06 完成後のクリーンDEV選択移植。M01〜04を優先し既存R/Gと重複する実装は統合する。
- 中程度を基本とし、Actionsで横断調査・限定差分改修・並列テスト・資産生成・短い結果要約を実施。成功済み工程は証拠照合後に除外し、失敗工程のみ細分化。大容量ログは失敗箇所のみ取得。公開は既存成功方式を優先し、公開SHAとURLを照合する。
- 現DEV完成後、旧資産を直接参照しない許可リスト型の新規DEVへ選択移植し独立検査。旧研究資産は保存し、STAGE/PRODを変更しない。公開先分離は既存環境保護を条件とする。
- 即時引継ぎ: 台帳のR/G/M各IDと対象SHA、Actions ID、結果、次工程を参照。未実装・実機待ち・公開未確認を明示し、完了を捏造しない。


### 2026-12-21 DEV モバイル戦闘・落下実装と即時引継ぎ
- 基準: a185e012（DEV）。旧OW、MAIN、STAGE、PRODを変更しない。2D導線・共通マスタを保持。
- M01/M02: field-mobile-controls.mjs で120Hz上限の落下サブステップ、落下前の足元から支持面を問い合わせ、着地位置補正、2.5m超の落下ダメージを着地一回だけ反映。既存クリップ名にフォールバックする fall/land/hard_land をレンダラへ接続。専用落下・死亡GLB実モーションと実機視覚確認は残。
- M04: スティック同方向330ms以内の2回目100ms保持で7.2m/sダッシュ。暫定ジャンプ操作はスティック中央短押し後650ms以内に通常攻撃、直前700msのダッシュ履歴で飛び込み強化。ジャンプ斬りMP/SP消費なし、予約入力を空中から受け付ける。既存通常技のMP設定と魔法/必殺MPルールは維持。敵へのノックバック3倍を廃止し、最大1.2m、連携中は射程余裕で制限。剣術の踏み込みは最大1.1m、0.18秒、衝突・段差を掃引してから攻撃（遠距離職には適用しない）。
- 敵の詳細モデル以外にも実クリップの攻撃アトラスを追加。表示確認シリアルと実クリップ時間がない敵攻撃はダメージ不発とする。遠距離職の交戦距離をスキル射程で調整、敵の距離維持/後退、非剣術の命中を発動時間まで予約。武器・魔法固有GLBの品質、手動照準、混戦の表示性能・実際の投射物/音同期、実機調整は残。
- M03: 王城 lift-cabin と lift-* 停止点の XZ=(6,5) が偶数階側の階段出口近接。旧穴を埋め、新位置への全階床切欠き/停止点/機構/柵を同時変更し、実コンパイルで通路が連続することを確認してから公開する。位置変更は未実施。暫定候補は (6,-25)、家具・壁・天井・地下を実測すること。
- 実施済みの単体検査: node --test qa/field-mobile-controls.test.mjs 6/6。DEV runtime regression の既存入口 qa/dev-access-resume.test.mjs に組み込み。全回帰、公開SHA、端末受入は別判定。
- 即時への引継ぎ: 最初に dev HEAD と対象コミットの Actions を取得。成功済みを再実行せず失敗ジョブのログと対象ソースだけを取得。R01〜R13/G01〜G09/M01〜M06 の残は dev-resume.json に従う。まず未成功検査→M03の床/昇降機の同時データ変更→不足のアクション84/声150→G01棚卸しからG02〜G09。M06は全機能受入後に新DEV独立移植。新規資産を生成したときは原画、採寸JSON、骨格JSON、GLB、承認済み登録IDを結び付ける。Actions結果・公開SHAを確認なしで完了扱いしない。

- M03追加実装: 王城ASSYの昇降機中心を (6,5) から (6,-25) へ移設。旧開口を全階石床で埋め、階段穴を維持して新3.5m角開口を切削。8停止点・機構位置も更新。コンパイル済み実衝突に対し全8階の床・開扉中心と繋がる乗降経路を0.1m間隔で検査、1/1成功。既存ガード・乗降UI維持。端末での全階操作・視覚・柵確認は残。先のM03未実施記録をこの追加で更新する。

- CI実績: 戦闘版1c006b5eのDEV runtime regression (50679152153)・引継ぎ整合 (50679152161) は成功。Eryndor audit (50679152178) は既存ジャンプテストの簡略計画でfrom/to未指定のTypeErrorのみ失敗。追加修正で座標がない計画の追加射程を0、ある計画も最大2.2mに制限。修正版の再検証と公開SHA照合が残る。

- 確認済みCI: 2929e5f87dc786175bcfc7c65b5d9c711b7ad1b4。Eryndor監査50679528142（136/136・ブラウザ起動成功）、DEV runtime 50679528187（16/16）、王都smoke 50679528101、引継ぎ50679528132、全成功。G01棚卸し部分実績: 実GLB名付き91クリップ、剣士登録14アクション、候補15、実音声18/150（残132）、字幕のみ29。84剣術の厳密な対応表・全Studio資産棚卸しは未完。公開50679834336を開始済み、完了と公開SHAは実行結果を確認して確定する。即時はこのrunの確認から開始し、成功した4検査を繰り返さず、残の資産・端末検査だけ実行する。

- 公開確定: Actions 50679834336 success。公開DEV SHA 2929e5f87dc786175bcfc7c65b5d9c711b7ad1b4。deploy-pages と公開URL/本番同一性の検査 success。初期の内容不一致は既存リトライで解消。配布2,290,086,915 bytes（1GB超警告）で成功、容量削減はM06。実績記録のみの後続DEVコミットを公開コードSHAと混同しない。


### 2026-12-21 王城全室内装・昇降路囲い改善（承認待ち）
- 王城の地下2階〜地上6階の全24室を対象に、既存家具・照明・装飾の登録ASSYを優先再利用し、用途別の室内家具セットをオブジェクトマスターに定義、王城正本ASSYへ配置する。既存配置、構造、入口、階段、昇降機、床・破壊属性を保護。室内の実床支持と人体カプセル通路をコンパイル後に検査する。家具を無条件に追加・巨大化させない。未照合の造形品質は承認待ちとする。
- 昇降路中心(6,-25)、3.5m角の開口の左右・背面を石/鉄の固定囲い、前面を独立した昇降路安全格子オブジェクトで保護。各階の格子は床高さに停止し乗降扉が開いている階のみ開放、空シャフト・昇降中は閉鎖。屋上の昇降未対応開口も固定囲いで閉鎖する。既存可動部の描画/衝突同期を再利用し、通路と閉鎖の実衝突回帰を追加する。寸法・部材は実測コンパイルと回帰で確定。DEV限定、原画未照合の新造形は完成認定しない。


### 2026-12-21 民家・室内建造物共通改修（承認待ち）
- 民家・庭付き民家・大型民家・商店・酒場・宿・貴族邸宅・鍛冶屋・教会の実ASSYを照合。階段の最終踏面から上階既存床まで連続した踊り場、階段両側と上階開口縁の非歩行衝突付き手すりを配置。次の階段および動線を塞がない。下階への落下は支持面を連続サンプルして検査する。
- 部屋は既存壁と開口部に実寸の可動ドアを基本とする（礼拝堂など意図的開放空間は除外）。間仕切りだけの部屋・未設置室入口を横断し、床支持と閉扉/開扉通行を確認したものだけ追加する。カーテンは実窓の室内側、照明は登録光源と器具を対応させ、階段・各室の明るさを補う。既存登録品を再利用し原画未照合の品質は承認待ち。DEV限定・既存王城改修保持。


## DEV2 原画逆算パイプライン引継ぎ (2026-12-21)
AUTO01〜09 基礎着手。prepare_reference.py、analyze_reference.py、measure_reference.py、build_design.py、reconstruct_silhouette.py、compare_reference.py、validate_candidate.py、run_reference_pipeline.py を追加。テストは dev2-reference-smoke.yml。合成テーブル4方向、基準高0.75m。run 50765146428 は Blender 内 NumPy 不足で失敗。d764ed1e で python3-numpy と import 事前検証を追加。run 50765421470 はユーザーより成功報告。残工程: 実原画検証、意味パーツ認識、絶対寸法推定、レンダー比較接続、自動補正、材質物理、マスタ登録、画面接続。未検証候補は登録禁止。Visual Hull は概略形状のみ。対象 dev2-objects。


## DEV2 建築物原画逆算・内装ASSY追加仕様 (2026-12-21)
建築物は外装のみでなく内部構造・内装・設備・アクション・音源を対象とする。外観4方向、各階平面図、断面図、室内原画を任意入力として管理し、欠落情報は用途・建築様式から推定し推定根拠と未確定フラグを保持する。Visual Hull は外形候補に限定し、内部空間を埋めたメッシュを建物として登録しない。
- B01 入力分類: 外観、階別平面、断面、室内、寸法基準、建築用途。
- B02 内部構造解析: 階高、床、壁、天井、部屋、開口、階段、昇降機、屋上、地下。
- B03 内装配置: 家具、照明、絨毯、カーテン、衛生設備、小物。既存オブジェクトマスタ優先、不足部品のみ共通生成。
- B04 ASSY構築: 建物→階→部屋→部品の階層、ローカル座標・回転・縮尺・接続・親ID・マスタ参照。既存ASSY契約を確認し再利用する。
- B05 機能: ドア開閉と衝突追従、階段手すり、昇降機落下防止、通行、破壊、燃焼、崩壊、音源・アクション参照。既存機能保持。
- B06 検証: 開口通行、床欠落、階段接続、部屋到達性、家具干渉、内外照明、物理・性能・内外観比較。未検証候補は登録しない。
- B07 共通バッチ・画面統合: 原画登録から分析、部品再利用/生成、ASSY、検証、登録へ。人間の確認用UIとバッチのデータ契約を共通化。実装は未着手。
R01 実原画指定対応 68c748d3。合成テーブル run 50765421470 は GitHub 上で成功確認済み。実原画テストは未実施。対象 dev2-objects、他ブランチ変更なし。


### DEV2 R01 checkpoint (2026-12-21)
- Real CHAIR_001 basic.jpg/reference.jpg (1536x1024): discovery, panel splitting, Japanese/English OCR and structured evidence verified. Run 50770494531 produced 11 dimensions, 4 part types/10 instances and 3 material/process notes. Run 50771321505 detected seat height conflict 0.42/0.45m; REG04/05/07 also passed.
- Latest code f9b804e1: normalized labels and uncertain evidence separation; verification pending. Parent directory is object scope; no chair-specific geometry code. OCR remains provisional, registrationReady=false.
- Next: verify latest run, associate full-sheet labels with panels, integrate image measurements and evidence, resolve conflicting dimensions, semantic parts/geometry, render comparison, material/physics/ASSY, registration/UI. Actual chair GLB from images not yet generated; synthetic visual hull only. Building B01–B07 remain pending.

### DEV2 checkpoint: directional measurement and semantic candidates (2026-12-21)
- f60b3f31 / 3c30b558: classified panel measurement and real-image smoke. Run 50774220818 failed due to literal escaped newline in Python; b5f7f9c5 corrected it; 70724670 added early compileall.
- 4e919fcd / ccb23d06: scoped OCR and silhouette ratio fusion, provisional 10% tolerance, conflicts retained. Real smoke run 50774984838 was in progress when checked.
- 197e677e / abbd8fa1: semantic quantity expansion and JSON export. 0f8e29a3 / e24c1f45: spatial observations and unfiltered candidate IDs only; no actual semantic matching or geometry inference yet.
- Next: verify latest Actions, connect observation export, implement evidence-based matching and geometry, then Blender, comparison, material/physics/ASSY/actions, QA/master/UI and B01–B07. No real-reference GLB or registration confirmed. dev2-objects only.


### DEV2 static audit 2026-12-21
Reviewed build_design.py, measure_reference.py and dev2-reference-smoke.yml after 5a7abe4a. Findings: connected components cannot segment attached semantic parts; semantic matching remains unfiltered; boxes are hypotheses only; rotations absent; contact is not a joint; OCR conflicts do not gate prototype hull; measurements absoluteScaleKnown and per-view widths remain inconsistent after scaling; build() emits empty parts independently of real evidence; successful smoke can skip all real GLB generation. Prioritize semantic segmentation, consistent scale provenance, unified design JSON and explicit real generation/skip metrics before extending downstream registration. Static review only; Actions and visual quality not yet verified. No changes outside dev2-objects.


### DEV2 checkpoint: region and geometry evidence (2026-12-21)
- 7e0be89e dimension conflict handling; 1b623501 unified design JSON; 8a35a124 color regions; 87a1b14a internal contours; bcec33fb combined regions; 45856215 measurement linkage; 43f027df region candidates linked to spatial box hypotheses. Semantic matching and actual geometry remain unresolved.
- At 43f027df REG05 run 50777099980 and REG07 run 50777100015 succeeded; REG04 50777099979 and reference smoke 50777100042 were in progress. No real GLB acceptance established.
- Next: deduplicate near-identical same-view regions while retaining source evidence; keep nested regions and ambiguous semantic labels unresolved. Then infer cross-view geometry, rotations, joints, Blender comparison/correction, material/physics/ASSY/actions/audio, QA/master and UI/building interiors. No object-specific geometry code. dev2-objects only.


### DEV2 development continuity rule (2026-12-21)
- Before rediscovery or diagnostic batch creation, search same-day project chats for established design, implementation, deployment routes, URLs, commits and artifact IDs. Reuse confirmed facts; verify only current execution state and discrepancies in GitHub. No exhaustive artifact search.
- Checkpoint: 1a5fc569; run 50789651442; artifact 17431759086 (about 2.29 GB). Blender skipped; integration, upload and Pages deployment succeeded; public byte verification failed with 18 HTTP 404 responses. Failed path not logged. Preserve existing game byte checks and generated TABLE_001 GLB; do not regenerate. Next: identify failed URL, correct publication, verify viewer, then chair/actions/ASSY/audio.


## DEV2 独立公開・ASSY承認管理（2026-12-21 確定）
- 開発元は従来の dev2-* ブランチ、統合先 dev2。公開先は yamadayoshitaka/hai-gin-rpg-dev2 の GitHub Pages。公開URL https://yamadayoshitaka.github.io/hai-gin-rpg-dev2/ 。
- publish-dev2.yml は dev2 ディレクトリのみ取得し source-revision.txt で差分判定、10分間隔の定期実行。同一リビジョンは定期公開省略。定期省略の実測は未確認。
- 公開成功 run 50796277039、旧公開切断 dcd69164、統合検証 run 50796848920 成功。MAIN同期・旧公開呼出を廃止。既存ゲームは変更しない。監査時294ファイル、3665728 bytes。旧約2.29GB。
- O01: オブジェクト一覧をマスタ分類とASSY構成の階層で表示。共通部品はID参照。
- O02: 未承認・承認済・生成待ち・生成失敗のセクション。配下件数を表示。
- O03: 承認はASSY単位のみ。部品承認不要。全選択・分類選択・複数選択・一括承認・一括差戻し。GLB存在・整合性検査、不適合除外。構成・形状・材質変更で再承認。
- O04: ASSYまたは部品選択で専用3Dビューアへ遷移。一覧・登録情報は別画面。戻る際に展開状態・スクロール復元。スマホ回転・ピンチ対応。
- O05: 原画・採寸・登録情報表示修正。O06: 共通生成・材質・テクスチャ改善（個別家具専用処理禁止）。O07: 統合検査・独立公開。
- TABLE_001 は表示確認済みだが品質未承認、原画欠落・登録情報エラーあり。O01〜O07は未実装。


## DEV2 オブジェクト管理追加実装（2026-12-21）
- 一覧から viewer.html?objectId=ID へ直接遷移。管理詳細は別リンク。候補GLBは generated/ID/candidate.glb を再利用し、正式版とは区別する。
- TABLE_001 は preview-status.json の prototype_only に基づく未登録試作。正式登録・承認・構成の捏造は禁止。
- structure.html は asset-transfer.json の role=registration-structure、assetId、path を参照し、候補ID・状態・PART/ASSY参照を検査する。登録バッチから当該参照を永続化する処理は未接続。
- review.html は複数候補の明示選択と承認根拠から承認要求JSONを出力する。dev2-object-approval.yml が approve_batch.py と既存 revision.py を利用し registry.json を dev2-objects に保存する。画面からの直接起動は未実装。
- 承認対象はASSYのみ。PART除外だけでは不十分なため、正本の種別・revision.py の引数・履歴形式・承認者権限を横断検証し、必要な修正を行うまで正式承認を実行しない。
- 実装コミット: 681b9c24, 9802f00d, 2635447c, f848b60c, 7df60895, cff8d06e。
- 公開先は hai-gin-rpg-dev2 のみ。旧DEV/STAGE/PROD/旧OW変更禁止。公開経路・実機表示・既存GLB保持を検証するまで完了扱いにしない。

## DEV2 家具ASSY統合・公開実績（2026-12-21）
- 最新改修24e7f9bc。椅子・テーブルの構成登録と画面遷移を統合。上記の構成登録未接続記載は旧状態。
- 統合起動9350e22b、run 50811311254 成功。dev2/manifest.json の objects.sourceRevision 一致確認済み。
- CHAIR_001 structure.json blob ddad9580、TABLE_001 structure.json blob a9c4e126、registry.html blob cc5c9701 を統合先で確認。
- 専用公開リポジトリ hai-gin-rpg-dev2 の publish-dev2.yml をコメント追加で起動。c06719ba、run 50811586290 成功。旧公開は起動しない。既存GLB再生成なし。
- 実画面での階層展開・ビューア遷移・実機操作は未検証。正式承認とは区別する。

## DEV2 原画刷新・共通生成運用（2026-12-21）
- 旧dev設計書 docs/design/DETAIL-DESIGN.md blob 95375e223cf7e25bac547c367deea03c97b330b7 を読み取り確認。原画登録→分析・採寸→共通JSON→Actions→Blender→GLB検査→承認の既存共通基盤を再利用し、重複開発禁止。
- TABLE_001 新原画: dev2-modules/objects/references/TABLE_001/file_00000000457482119102f1fd0a52229c.png (blob abfbaea6271e59d119386ec6856657027aedac96)。原画登録済み、マニフェスト接続・生成起動未確認。
- 既存一括生成バッチの実ソースからパス、起動条件、引数、出力、成功runを確認して逐次追記する。TABLE_001のみ刷新し、椅子・旧環境を変更しない。失敗時は既存成果物保持。承認は別工程。
- 各工程終了時に設計書へ実績SHA・残工程を記録する。未確認事項は未確認とする。

### 既存テーブル生成バッチ実ソース確認
- .github/workflows/dev2-reference-smoke.yml blob a388e0de46bc9798297716613fbc49a08edd7b69。成功run 50779128388、job 156700697888。合成原画による試作生成実績。
- workflow_dispatch inputs: reference_dir（front/right/back/left画像ディレクトリ、空なら合成）、object_id（既定TABLE_SMOKE）、height_m（既定0.75）。対象dev2-objects限定。
- 実行: python dev2-modules/objects/run_reference_pipeline.py "$source_dir" /tmp/reference-output --object-id "$OBJECT_ID" --height-m "$HEIGHT_M"。
- push起動は合成原画を生成し、visual-hull.glbをgenerated/TABLE_001/candidate.glbに保存する。手動入力による実原画の永続保存は現行YAMLでは未接続。現状のpush起動を新原画生成と誤認しない。
- 次工程: run_reference_pipeline.pyの実ソース解析、登録済み単一原画の分割・入力接続と対象限定保存の確認・必要最小限改修、TABLE_001刷新実行・検証。椅子と旧環境は変更禁止。未実行。

### 共通生成Python実ソース解析
- dev2-modules/objects/run_reference_pipeline.py blob 7d036558b7f60f9cb2d79334f99e3d8a5f7d9ae3。
- CLI: source output --object-id ID --height-m FLOAT [--material-id ID] [--blender blender]。sourceは直下にfront/right/back/leftの名前を持つpng/jpg/jpeg/webp。重複方向はエラー。単一シートの任意ファイル名を直接受理しない。
- prepare→analyze→measure→build→reconstruct_silhouette.py (Blender)→validate。structured-evidence.jsonとfused-dimensions.jsonが揃う場合のみunified-design.json生成。出力pipeline-report.json、visual-hull.glb。成功でもprototype_onlyで正式登録しない。
- 次工程: split_reference_sheet.py/classify_reference_panels.pyの出力を方向別入力へ接続し、実原画指定時の対象ID限定候補保存を既存ワークフローで実現する。合成原画へのフォールバック禁止。未改修・未実行。

### 原画分割・分類インターフェース確認
- split_reference_sheet.py SHA cc1c917bd54fc74f4e3c003710064807079ad10a。原画→panel-NN.png、panels.json（source、panels[].file/bbox/view）。
- classify_reference_panels.py SHA 7bd879392bd216b90d2f35bed09fff6890b65283。分割フォルダ→classified-panels.json。OCRで一意な方向のみviewを設定、documentRoles付きは除外。方向未確定・重複は停止し合成原画に戻さない。
- 次回改修: 分類済みの一意な4方向をfront/right/back/left.pngへコピーし、既存run_reference_pipeline.pyに渡す。対象TABLE_001限定。接続改修・実行は未完了。

### 実原画接続改修実施
- commit e2496850572facbabe417cf05156c857193c8e50、workflow blob 709c2b4145b990c36e6abe4d7e4921024d5b1a6f。
- push時に登録済みTABLE_001シートのclassified-panels.jsonから一意な4方向を/tmp/reference-inputへコピー。欠落・重複は停止。合成原画は手動空入力時のみ。pushのobject_idはTABLE_001、height_m既定0.75、候補保存先generated/TABLE_001/candidate.glb、source=registered_reference。
- 次工程: e2496850のpush Actions実行結果確認。分類不足なら原因修正。成功後GLB・候補状態を検証。実行成功未確認。

### 実原画生成初回実行結果
- run 50830174365、job 156875045586、failure。原画取得・分割・分類・採寸工程成功。Prepare registered TABLE_001 referenceで ValueError: TABLE_001: ambiguous or missing front。生成・保存はskip、既存GLB維持。
- 次工程: 当該runの分類結果と原画の正面パネルを照合し、方向特定失敗の原因を修正。合成原画への代替禁止。再実行・GLB検証は未完了。

### OCR改善第1段階
- commit 222f58061116648d07ca70a6f4e3219c4f837015、classify_reference_panels.py blob 20174e3b56bca808e1c087dbd15bbcf384b74644。方向未認識パネルの見出しを原画から抽出、3倍拡大、コントラスト補正・二値化、Tesseract PSM 6/7/11で再判定。曖昧時停止維持。
- 旧run 50830174365は4方向すべてOCR未確定。PaddleOCR併用は未実装。次工程: PaddleOCR CPU補完接続、push結果確認、GLB検証。

### OCR改善第2段階実施
- classifier commit ed450ca2f2660c7f92e13eae6d0c7918b6721877、workflow commit 48170afe3abcb05722d7df34bb0ea785f8887835。Tesseract拡大見出し認識で方向なしの場合PaddleOCR日本語CPU補完（confidence>=0.65）。Python3.10、paddlepaddle2.6.2、paddleocr2.9.1、numpy<2。方向曖昧時停止維持。
- 次工程: 48170afeのpush run確認、依存関係・OCR・GLB結果検証。実行成功未確認。

### 実原画生成成功・保存競合修正
- run 50831930421 job 156881099026。OCR方向特定と共通3D生成成功、保存工程のみpush fetch firstで失敗。設計書等の並行更新との競合。リモート候補更新未確認。
- workflow修正 commit 1ad479fd311657bb2403c60a4cfbce53dc83c400。push前fetch/rebase、最大5回push再試行、強制push禁止。次工程: 新runの保存成功・GLB検証。未確認。


## DEV2 原画登録標準・再発防止（2026-12-22）
- 原画の実バイトを dev2-modules/objects/references/<objectId>/ に直接登録し、形式・サイズ・blob SHAを照合する。画像IDや仮画像で代替しない。
- TABLE_001 実原画登録 blob abfbaea6271e59d119386ec6856657027aedac96、1618094 bytes。dev2-reference-smoke.yml run 50833176451 は実原画認識・生成・保存成功。
- 保存競合対策 1ad479fd: fetch/rebase、最大5回、force push禁止。
- 統合 dev2-integrate.yml、独立公開 hai-gin-rpg-dev2 の publish-dev2.yml（10分差分）。未承認候補は確認用、正式採用はASSY承認後。
- 次回は既存成功手順を優先。画像取得から登録までの自動化、検証オーケストレーションへの接続、シャンデリア実登録は未検証。失敗時は工程を記録し再開する。旧環境変更禁止。

### 共通原画マニフェスト登録 (2026-12-22)
- commit 308eed0f053f86da00419a25ede9322aa644045b。dev2-modules/objects/registration/register_reference.py を追加。実画像を既存 references/<objectId>/ に配置後、`python dev2-modules/objects/registration/register_reference.py OBJECT_ID FILENAME --source-name SOURCE_NAME` で形式・寸法・SHA256・バイト数を検証して asset-transfer.json に登録する。同一登録は変更なし、衝突は停止。正式承認・既存GLB変更なし。
- ローカルの一時ディレクトリで登録・冪等性・衝突・不正ID拒否の4検査成功。Actions起動未実施。画像転送自体と共通オーケストレーション接続は未実装。次工程: 既存実バイト転送経路の再利用、共通登録起動、シャンデリア原画登録・生成・統合公開検証。
- run 50833176451 job 156885458806 成功を再確認。ただし現在のTABLE_001 preview-status.json blob 5dc85739 は registered_assembly、正式承認なし。既存workflowのpush処理はTABLE_001固定のため、新規対象を生成する際は対象IDを明示し既存候補を再生成しない。

## DEV2 画像認識方式への切替・共通入力／モーション (2026-12-22)
- TripoSR 試行 run 50849014368 は処理成功したがユーザーの外観判定で不採用。研究扱い。現行 reference-smoke は TABLE_001 固定ASSY生成であり、新運用の入口にしない。
- 新入口: dev2-modules/objects/recognition-request.json（書式v1）。入力作成プロンプト: docs/design/DEV2-RECOGNITION-PROMPT.md（2ed3fa20）。原画登録後、このJSONを dev2-objects に更新するだけで .github/workflows/dev2-image-recognition.yml が起動。初回 c2d8c3fb / run 50962295285（起動確認、結果未確定）。
- 実装: recognition_job.py a0bb77f2（登録原画SHA検証、既存分割/OCR、前景交差、部品候補、材質ID、512px原画投影アトラス、GLB構造・クリップ検証）、recognition_blender.py ebe18090（部品階層・ピボット・剛体キーフレーム・GLB）、registration/run_recognition.py e325d59d（既存runner/checkpointを再利用し validate→recognition→verify、ステージ成果物ハッシュ・再開）。
- 既存registration/structure.pyでPART/ASSY構成候補検査、action-master.jsonとregistration/action_binding.pyでアクションID→実ASSY対象→GLBモーションクリップを検証。未登録アクションは保留。現行の正式登録runnerとは候補専用の別入口であり、公開・承認・既存GLB上書きなし。
- ローカル Blender 4.3.2 で合成3種別 object/building/person の同一テスト（297e8617）成功: 2メッシュ、埋込画像1、swingクリップ、四方向投影IoU 1.0、openアクションとの結合。未知対象の拒否確認。既存runnerの同一入力再実行時にGLB未再生成・checkpoint一致を確認。実原画の一致度や実機再生は未検証。
- 初回実原画 TABLE_001 request 95586a41: 登録済み原画を使用、幅1.2/奥行0.7/高さ0.75m（既知OCR寸法）、材質WOOD_DARK_OAK、意味部品は未確定のためparts空、actions空。旧候補は維持。
- 残: 実原画結果の確認→意味部品の自動対応/手動プロンプト補助→レンダー回帰・曲面形状精密化・LOD/物理→既存正式登録/承認との接続→DEV2統合公開。建物の内部・開口・通行、人物の骨格スキニング/表情、モーションの認識・自動生成、ゲーム実行時のアクション/音源接続は未実装。補助画像は現在出典保持のみ。未承認の登録・公開は禁止。
- 次回即時モードは上記プロンプトファイルとrun IDだけを参照し、失敗工程のみ修正。旧環境・TripoSR・旧固定テーブル処理の再実行禁止。

### CHANDELIER_001 実原画登録 (2026-12-22)
- commit dd7b6e063c1ceec5919d00679173015e5d60f5c1。原画実バイトを references/CHANDELIER_001/reference.png へ登録し、既存 register_reference.py で manifest 登録。同一コミットで反映。blob 4fcc4a0f65fe3c99ed6714038852de373b054cc4 をリモート再確認。1536×1024、1047563 bytes、SHA256 8aa3e6281f221814068c5e0ca51abb47ec998f5a6daf98768ba79d1e4c9bb477。
- 正面・右側面・上面・背面入り。寸法表記なし。木材指定と金色の原画は別概念として扱い、材質/実寸はユーザー指定・確認待ち。生成は未実施。既存候補・旧環境は変更なし。
- ローカル追加検証: 2部品へ同時トラック、open/close の2アクション/2クリップのGLB出力成功。実行時のアクション発火は未検証。

### 上下面・仮寸法入力追加 (2026-12-22)
- dff36d47: 上下面の方向入力と比較、horizontalConstraintViews による任意拘束、previewHeightM による仮全高からの暫定幅/奥行推定を追加。仮寸法はblockingIssuesに明示し正式登録不可。既存四方向のローカル3種別回帰・上面拘束付き仮寸法テスト成功。実上面図での生成未検証。
- プロンプト更新 96851c5f。初回の実原画 run 50962295285 は依存導入と回帰テスト成功、実原画処理進行中。追加コードは不要なテーブル再起動を避けskip ci、次回入力更新で起動する。

### 実原画初回バッチ完走 (2026-12-22)
- run 50962295285, job 157327416552: GitHub上で全工程成功確認（依存導入、回帰、登録済みTABLE_001実原画、成果物保存）。artifact recognition-candidate ID 17506543472、2481714 bytes。未承認候補、視覚品質や実機動作は未確認。公開なし。即時再開時はこのrunを直接参照し、対象を新規原画へ切り替える。

### 不足情報補完・新規木製シャンデリア (2026-12-22)
- ユーザー指示「ないものは補完して」に対応。f33161b6/8fcd3065: inferredFields に補完項目と根拠を記録し、品質検証に inferred_information_review を追加。原画事実・推定・承認を混同しない。実寸欠落は仮全高・原画比率で候補化、形状/材料/モーションは用途から補完可。
- CHANDELIER_002 新規原画生成・登録・実行入力コミット 45885ae00705726619aee13f3f55609d983b624e。原画 references/CHANDELIER_002/reference.png、blob 83fd48783aa30fbe5aa315a011a6c354c9bfacf5、SHA256 4235510ee01079725532b4f90b862c73ee698063c53ad616e861674c87dc5695、1536×1024、1451639 bytes。旧001原画は保持。
- 五方向図・寸法表の新設計（幅0.9/奥行0.9/高さ1.0m、6灯）。方向欄は実画像に対応する明示cropPxを指定しOCR誤分類を避ける。素材追加はdraft（黒鉄、真鍮、暖色ガラス）、主要材はダークオーク。部品21（天井ベース・鎖・中心軸・腕6・受皿6・灯6）、top拘束付き領域推定、strike→sway_on_strikeクリップ（剛体仮モーション）。既存action masterを使用。材質・寸法・領域・動きは候補。物理・照明・衝突・正式承認は未検証。
- ローカル画像の白背景簡易マスクで21部品構成生成・既存ASSY検証成功、5方向投影IoU front .974/right .966/back .981/left .967/top 1.0（レンダー一致度ではない、正式のGrabCut経路はActionsで確認する）。
- 次: 45885ae0のpush run確認→GLB/品質/モーション確認→承認工程。旧候補・公開サイトは変更しない。

### 再開情報と旧自動起動抑止
- 45885ae0 push run 50963568802（DEV2 image recognition candidate）起動確認。原画のリモートblob一致確認。現時点は進行中、正式登録・公開なし。
- 材質追加で旧dev2-object-generate.ymlが不要起動（run 50963568779）。旧バッチのpush条件を廃止し明示object_idの手動起動専用に変更（14b1e2f1、skip ci）。当該runは既に起動済み、ログインなしのブラウザでは停止不可。旧runのリモート保存・公開有無は未確認、branchは後続コミット済み。既存候補の保全確認を行う。
- ユーザー確定: 寸法等の情報がない場合は情報を含む原画を新しく生成して補完する。旧原画は残す。生成情報はinferredFieldsに明示。次回からプロンプト経由でこの手順を使う。

- CHANDELIER_002 ローカル追加試験: 簡易マスク経路から Blender GLB 866468 bytes、21メッシュ、4材質、sway_on_strike 1クリップ、既存strikeのA_chain実ASSYパス解決を確認。正式ActionsのGrabCut・ゲーム実機・レンダー品質・承認は未確認。

### 新シャンデリア実原画完走 (2026-12-22)
- run 50963568802: GitHub上でcandidate job success確認。artifact recognition-candidate ID 17507516937、3286508 bytes。登録済み原画→五方向前景抽出→21部品候補→材質/512pxアトラス→GLB→アクションbinding→品質検証までバッチ完走。個別品質レポート・視覚忠実度・実機モーション・最終承認は未確認。
- 旧椅子run 50963568779 はRegister validated candidateのgit pushがfetch firstで拒否、公開step skipped。リモート既存候補は上書きされなかったことをログで確認。14b1e2f1で今後は旧生成手動のみ。
- 次の即時操作: run 50963568802 のartifact 17507516937を取得→candidate.glb・verify.json・structure-candidate.json・action-bindings.jsonを確認し、正式承認前のレビュー導線へ接続。画像の不足情報は新原画で補完する。旧環境変更禁止。


### CHANDELIER_002 candidate registration and preview (2026-12-22)
- Import: `.github/workflows/dev2-import-recognition.yml` push 47bba643; run 50964691355 success. Inputs run_id=50963568802, object_id=CHANDELIER_002. Importer `dev2-modules/objects/registration/import_recognition_candidate.py` b33618ab; args artifact path, object ID, module path. No GLB regeneration or approval.
- Registry candidate 04ea7a83; dynamic studio 9dcaa62c; integration ee3b056e run 50965014835 success; public repo main f47ce281 run 50965148972 success. User reported stale two-item list. Integrated registry blob cb9ec701 contains three candidates.
- Cache bypass registry.html 7b83996a; integration push 959fed6a run 50965629345 success; public repo main a318aeb0 run 50965750602 pending at last check. Cache cause unconfirmed. Remaining: publication verification and visual inspection. Old environments untouched.


### Unified four-domain generation expansion (2026-12-22)
User requirement: implement object, building, elevation-aware map tile, and person generation together in DEV2. Reuse common recognition, measurement, asset IDs, hierarchy, material, action/motion/audio binding, validation, candidate approval and publication. Domain-specific handlers: object rigid parts; building floors, rooms, walls, stairs, doors, interior and structural supports; map tile heightfield, slopes, edge elevation compatibility, collision and 2D/3D map linkage; person skeleton, skin weights, joints, face, hair, clothes and equipment. Link existing domain viewers including building viewer and action management by stable asset ID and revision. Verify each domain with actual generated candidate and viewer, not UI placeholders. First resolve public delivery mismatch by comparing served files to integrated files. Preserve old environments and existing GLBs. Implementation of expansion pending; existing object recognition candidate only verified by Actions, visual quality unverified.


### Four-domain prototype and live release validation (2026-12-22)
- Publication bf6444625b2e41187b92974d92308464fbfa4227, run 50966947656 / job 157342777699 / artifact 17509481297: success, actual served six files match. Independent HTTP check confirmed 3 candidate IDs and TABLE_001 original PNG SHA-256 matched manifest (1618094 bytes). Browser-specific stale view cause not established.
- New entry: dev2-modules/objects/unified/run.py REQUEST --work WORK. Structured mode generates four domains via Blender Z-up, metres, existing PBR and action master. Templates in unified/templates/{object,building,map_tile,person}.json; prompt in unified/PROMPT.md; viewer unified/index.html, linked from registry and object studio. Image recognition object route delegates existing run_recognition.py; other domains require structured input, no automatic image-to-domain extraction yet.
- Local Blender 4.3.2 generated and inspected all 4 synthetic GLBs: object 2 meshes open_lid; building 8 meshes open_door and room/opening metadata; map tile 1 mesh triangular collision/edge heights and walkable slopes; person 6 meshes verified JOINTS_0, skin and strike_motion clip. No approved data overwritten, examples are review-only, not real assets. Physical definitions estimated, no runtime simulation or cross-module game connection yet. Person segment weights are prototype (not organic deformation). Tests .github/workflows/dev2-unified.yml; push on dev2-objects, candidate artifact four-domain-candidates; verify before integration. Next: CI run, DEV2 integration, actual HTTP check, specialized real-reference reconstruction and runtime connections.

- Implementation 7184e09e9eb1cbc77a2ea286ecf4f4edb1d1edf3. CI 50967886601 failed because apt Blender 5.0.1 lacked numpy, not geometry; fixed using previously successful recognition workflow dependency python3-numpy + Blender import preflight, commit 63e569d59963e7c7edee8a9f053536a6e51ffb02, run 50968117061 in progress. Added optional structured request_json input (manual dispatch availability depends on GitHub branch/workflow visibility). Studio stale fallback removed e625b73d7ee619f920ace0ac1c19e704ba1d1adf; no-cache for registry/reference manifest and digest query on original images. Not a proven browser cache root cause. Next: CI success → integrate menu previewEntry for world/buildings/characters/motion → dedicated publish → HTTP verify all four and table PNG.

- GitHub CI run 50968117061 SUCCESS: DEMO_BUILDING 8 meshes open_door; DEMO_MAP_TILE 1 mesh; DEMO_OBJECT 2 meshes open_lid; DEMO_PERSON 6 meshes strike_motion, skin checked. Artifact 17509765700. Integration commit 93de56250a5283a08c4fd0c8b91531bf240780cf, run 50968330161 SUCCESS, dev2 head 3cade91215269155c57b807d62f550762a302dad. DEV2 menu uses previewEntry for world/buildings/characters/motion where dedicated entry absent, preserving separate module originals. Dedicated publication commit 8958661fdefe61cf2725440cd539df1cc39a7813, run 50968466737 in progress; adds source and served SHA checks including actual TABLE_001 reference and four examples/templates. No old environment writes. Formal approval, real-reference building/map/person generation, runtime physics and real game/action integration still pending.

- Publication run 50968466737 SUCCESS, artifact 17509212248; All 26 served files match. Independent HTTP source tree 5034c4e1c88c0006cf440aadf0c610cc44a4c6ee: all four downloaded GLBs match candidate JSON hashes. Menu routes and template rendered in browser; cloud WebGL context creation unavailable, actual interactive 3D not verified. Added CPU-rendered JPEG previews sourced from each actual GLB (not reference art), GLB download link and status timeout/overlay fallback. Rendering script unified/render_previews.py; local Blender Cycles 32 samples no denoise (local build missing OpenImageDenoise), all 4 rendered. No user asset approval or legacy changes.

- Final preview fallback commit 30a16e129c5b158847aecfeb17d73860a812c83c, integration run 50968992595 SUCCESS, integrated dev2 03bcb5a5640248df8f05033a88522cea0fa52b28. Dedicated publish a94ec6974815df281a8fdd008dd9c9314ba2f7a3, run 50969142361 / job 157349956830 / artifact 17508628953 SUCCESS: All 30 served files match. Live cloud browser visually confirmed building render and switching to person with its JSON and strike_motion binding; WebGL disabled in cloud, not proof of interactive 3D/motion playback on target Android. All actual examples are synthetic low-poly candidates, no formal registration or approval; next real-image recognition specialization and runtime physics links. Only DEV2 branches and dedicated publication repo changed.


### DEV2 continuation checkpoint
Commit 1df1ffd3a2bf0cefb7d41ec40c400485cb9c7663 adds dev2-modules/objects/unified/RESUME.json. Next stage reference-intake. Generate missing reference images before recognition; do not substitute unverified geometry. Advance checkpoint only after verified success. Automated resume launcher not yet implemented.

- Resume launcher `dev2-modules/objects/unified/resume.py --report work/resume/report.json` commit feedb8e2de5722f43cef75c6949ea3dd4bdfa7cc; workflow `.github/workflows/dev2-resume.yml` commit 3d3d43d18a11827aeaff22ed4bc6c44dfe190dea, push/manual on dev2-objects, read-only audit, artifact dev2-resume-report. Checks registered primary reference bytes and image integrity. Missing domain references listed conservatively; domain association still requires verification. No automatic advancement or later-stage handlers yet. CI result pending. Next generate/register building, map tile, person reference sheets; preserve existing originals. No legacy writes.

- Resume audit run 50984907762 / job 157401499934 / artifact 17515617856 SUCCESS. Four existing primary references verified by digest and PIL (CHAIR_001, TABLE_001, CHANDELIER_001, CHANDELIER_002). Missing building/map_tile/person reference sheets. Checkpoint evidence commit cc7d9fa39e72ff1ba6788009f09e3095047111fa; stage remains reference-intake, no false advancement. Next generate separate dimensioned reference sheets and register actual bytes. No legacy changes.

- Generated three-domain concept reference sheet image ID file_00000000b1ec81fd8d78ecbc35cfec23, generation 386c1378-568f-4374-b82f-2fbb26298ab5. BUILDING_REF_001, MAP_TILE_REF_001, PERSON_REF_001. Checkpoint commit 000e62893cd5a7ef0443dae23e44c859ea8efc70. Actual image binary transfer to GitHub not completed; no manifest entry or recognition success claimed. Split panels and validate dimensions before registration; generated concepts not measured real assets. Next stage remains reference-intake.

- Three-domain sheet intake script `unified/intake_sheet.py SHEET --cuts X1 X2` commit ced344bf5cba00738a7c5cc691165a019f11cd42. Preserves source PNG, crops three panels, validates via existing register_reference.py, saves provenance and digest report, refuses overwrite. Workflow `.github/workflows/dev2-reference-intake.yml` commit 45aecc98dcc54c1640404c9a649757ba5853b2e6; synthetic fixture test then actual registration only when `unified/inbox/three-domain-sheet.png` and `cuts.txt` (two pixel boundaries) supplied. Push restricted dev2-objects. CI pending; actual image bytes not transferred. No checkpoint advancement, no old environment changes.

- Actual generated PNG transferred to Git object b035076c4f1292c0cd19250a5aac26dbe534834e (2206661 bytes, 1881x836, SHA256 ad70332685a2f8d967900f897f6928c6ecc45811b36770b86ce5111a43eb0cc3). Panel cuts x=653,1277 px from visual inspection. Atomic inbox delivery with idempotent registration and verified checkpoint advancement; CI pending.

- DEV2 reference intake verified: 7 primary references, source SHA256 ad70332685a2f8d967900f897f6928c6ecc45811b36770b86ce5111a43eb0cc3; run 50988914249. Three generated panels registered, byte and crop equality checked. Next recognition-to-domain-template. Dimensions and geometry remain review-required, no automatic approval.

- Intake run 50988914249 succeeded; all 7 primary references registered in commit a3d8bb63fd59f8cfd9e0702225df5af2d774b744. Fixed escaped newline in checkpoint serialization and added original-reference panel to shared studio. Verified bytes are not approval; actual image-to-geometry, runtime collisions and mobile playback remain pending.

- Reference-linked candidate generation local verification: three source PNG hashes also match locally. Building 6x8x7 m / two floors / 40 meshes / open_door, terrain 8x8 m / actual grayscale ROI 9x9 / estimated 0–1.2 m / triangle collision and edge profiles, person 1.75 m / 17 meshes / weighted joints / stand_motion and strike_motion. Blender 4.3.2 produced verified GLBs and rendered JPEG previews. New common mode reference_structured resolves registered source hash and ROI sampling; building/person visual transcription (not automatic OCR or anatomical reconstruction). Added draft material variants and shape/orientation metadata, original refs and linked candidates in viewer. Geometry quality is visibly prototype-level, not acceptance-ready; no runtime physics, full textures or production approval. Remote CI pending; checkpoint remains recognition-to-domain-template.

- Four-domain CI run 50989745699 / job 157417212097 SUCCESS; original four fixtures and all three registered-reference candidates rebuilt and checked (source digest, material/mesh, collision metadata, height grid/edges, skin/animation, approval gate). Candidate commit 56f117610285df0c9056bfe1f9ec09ad9da969d1. Added pre-resolve ID validation. Integration requested; no legacy changes. General automatic recognition and visual quality remain open.

- DEV2 integration run 50990062238 SUCCESS: dev2 commit ecf53979a4275265cfd1b1287c0b4b272b894e06, objects source 2e4fd8fb26225905797ffb794ba54b953fe5d6a7. Dedicated publication repository yamadayoshitaka/hai-gin-rpg-dev2 commit 8ee8ebcb8d2c96a4cc3f8a6441015c705255ffa1, run 50990173420, job 157418617556, artifacts [{"id":17518326995,"name":"github-pages-50990173420-1"}] SUCCESS including served-file equality checks for all primary reference PNG/JPEG, source PNG, candidate GLBs/JSON/preview JPEG and UI. No old environment changes. Viewer review-only, no production asset approval. Next checkpoint recognition-to-domain-template: generic automatic image recognition/OCR and segmentation, building detail, terrain adjoining edges, person face/skin, runtime physics and actions, quality, approval and Android. Automatic image-to-realistic-3D and physical simulation not completed.


### 全146工程開始: full engine v0.1 (2026-12-22 JST)
- Inventory `unified/engine/FULL-PLAN.json` with 146 IDs, partial/pending/previous verified, independent handler evidence; not all 146 complete. Resume via `dev2-full-engine.yml`. Reused actual old DEV character-engine-v1 script blobs and canonical skeleton data (65 names), copied into isolated engine directory, no runtime legacy references. Added old Face Landmarker adapter but model weights/license and actual inference not yet verified.
- Pinned Three.js 0.170.0 (MIT), Rapier compat 0.17.3 (Apache-2.0), esbuild 0.24.2 build-only. Bundled engine and licenses. Local WASM tests passed lift/drop/impact/drag/detach/collapse/burn; real-viewer browser test pending (local Chromium binary missing). Material-aware Kenney CC0 previously registered audio; audio playback/Android still pending. Fire procedurally synthesized and visual heat effect; no calibrated structural failure.
- Real original person/building source digest+ROI OCR and connected component extraction. Person height 1.75m, building W6,D8,H7 recognized among noisy candidates, no automatic semantic labels or metric acceptance. Person legacy 4-view hull min/max IoU 0.9079–0.9217; 8 copied engine tests passed. Blender 4.3.2 exported 68-joint (65 original hierarchy +3 face helpers) skin, 14,261 vertices, stand/strike/walk. It is a rough outer-envelope, not facial likeness or full anatomical topology. Source foreground color projection remains rough. Building 117 meshes, 20 stairs and handrail, furniture, gable, four 512px original-derived swatch textures, open_door. GLB and render verified local; quality still preliminary and no approval. Terrain shared edge reconciliation unit test passed; world-wide seam integration not yet done.
- Runtime links in object studio, action screen, unified studio. Existing assets remain unchanged. Engine workflow runs source audit, legacy tests, actual candidate reconstruction, 68-bone rig, building/terrain, real Rapier+registered audio checks, browser exercise. Integration/publication only after successful verification. Checkpoint RESUME.json updated. No old environment writes.

### Full-engine CI 1 / browser repair (2026-12-22 JST)
- Run 51015081264 job 157500740302 artifact 17529380173 (source b2bff90536eefe5c9865cac95dd49fb473d44e27): registered source audit, actual OCR/segmentation, copied legacy tests + hull / 68-joint skin, building reconstruction/terrain edge, real Rapier and registered audio passed. Browser failed initial timeout; downloaded server log showed no GLB request. Local actual Chromium 131 isolated server reproduced "Cannot set properties of null (setting textContent)" at absent assetName element. Removed redundant assignment, rebuilt bundle, enhanced diagnostics and state-based timing; real chair GLB, sound playback promise, lift/drop, part separation, detailed building open_door/cutaway, rigged character skeleton/animation passed locally. Local missing nonessential asset samples were not treated as verified; CI uses full existing DEV2 audio registry and samples. Remote repeat pending.
- Full-engine workflow now records step outcomes in stage-evidence.json artifact and calls existing DEV2 objects integration ONLY after the verification job succeeds. No auto approval; candidate flags remain review-only. Source exact SHA and logs recorded; no old environment changed.

### Full-engine verified, integrated and dedicated review publication (2026-12-22 JST)
- Corrected source commit 3cbad88a55e9a774fad4632692dc8f4ca095ec0f. Run 51016147372 verification job 157504331279 ALL steps success, artifact 17528827505 includes stage-evidence.json and browser screenshot. Rebuilt bundle matched committed bytes. Actual source recognition, hallucination-free raw OCR/connected component report (manual ROI), 8 legacy tests, 4-view hull, 68-joint skin and actual Blender building generation, terrain seam test, real Rapier simulation and CC0 audio checks, Chromium GLB/physics/motion/audio passed. Additional local exact-blob load confirmation: TABLE_001, CHANDELIER_002 and MAP_TILE_CANDIDATE_001; terrain movement buttons intentionally disabled. Person appearance is a rough visual hull and remains below target; no facial identity approval.
- Reusable integration job 157506025241 automatically ran only after verification success. DEV2 commit 94c76806c096b658e1979f81cc0e24cf5e1d7cdb; manifest.objects.sourceRevision exactly 3cbad88a55e9a774fad4632692dc8f4ca095ec0f. No old branch writes.
- Dedicated repo yamadayoshitaka/hai-gin-rpg-dev2 commit a8c3d961acefd16a45b906504d98404e5fe10684, publication run 51016793091, job 157506532389, Pages artifact 17528917429: success; deployment check verified 83 served files byte-for-byte including engine bundle, 2 new candidate GLBs and previews, audio registry and 12 CC0 samples. Review URLs: https://yamadayoshitaka.github.io/hai-gin-rpg-dev2/ and objects/unified/engine/index.html?assetId=PERSON_RIGGED_HULL_001 (select alternative asset IDs in viewer). Formal registration/public production approval is not granted.
- FULL-CHECKPOINT.json has all 146 task IDs, conservative original states (14 previously verified, 95 partial, 37 pending), and references to successful mapped group checks for 69 task rows, NOT 69 accepted tasks. Remaining priority: generic semantic recognition to common typed templates, true anatomical face/hair/body and weights, IK/contact/motion integration, accurate building and terrain assembly, mobile rendering/Android, approval. Continue from the updated RESUME.json without repeating completed checks unless dependencies change.

### DEV2 room/object registry and independent new character (2026-12-22 JST)
- User correction: object registry is canonical route; old simple building and mannequin/hull are rejected and hidden. Old DEV must not be used. The transient copied old test asset introduced by e04dd416 and its audit workflow were removed at 32fe827a, never integrated/published. New active pipeline does not use legacy-character code or old DEV source. Prior historical artifacts remain only for audit, not selectable. No old environment was changed.
- Created six distinct reference concepts in a single new image sheet (bench, kitchen counter, hearth, bed, wardrobe, rug). Real original sheet and cropped registered JPG bytes are persisted by asset-transfer.json; each new object has its own ID, part definitions, PBR GLB and preview. Reused existing DEV2 CHAIR_001/TABLE_001/CHANDELIER_002 unchanged. room_assets.py persists each object registry entry before house assembly; 10 placements in R1/R2 source reference IDs and SHA-256; the house contains registered GLB imports rather than anonymous geometry definitions for furniture. Group extras encode roomId/objectId and individual object links; physical collider groups follow instance IDs. Building original root replaced with updated BUILDING_DETAILED_001; 262 mesh records, 10 furniture instances. Nine material tile sets are newly generated deterministic 512px basecolor JPEG and normal PNG, metre-based UV mapping; no stretched image-sheet facade crop. Preview locally rendered. Furniture geometry is manual structured candidate from art, not perfect automatic reconstruction; room walkability, lighting, collision accuracy remain.
- Person rebuilt independently of old DEV: newly obtained official MakeHuman CC0 base OBJ, adult male morph, default 163-joint skeleton and actual normalized source weights at upstream commit a8bc2d54ff0ac92e78ff71431b1023eda42bf482 (license and digests in person-engine/sources/makehuman/PROVENANCE.json). Original DEV2 authored hair, eyes, skin/anatomical face topology, fitted clothes, separate cape, collar, gear/book/sword, 76 skinned parts; semantic face region source vertex IDs, full bone hierarchy and reusable taxonomy. Generated PERSON_STRATEGIST_002 with 16 named authored combat/locomotion clips and dedicated character-action master; viewer crossfades/returns to combat idle. Not a claimed accurate original face reconstruction; hair, outfit fit, skin textures, morphs, ARKit52, IK, hit detection, collision and animation realism still require review. Viewer no longer offers object manipulation buttons for person. Formal approval remains false.
- Local Chromium: registry→updated house, ten placement links, floor cutaway, chair lift/drop + registered sample playback, actual new person skeletal animation with 16 combat buttons passed. All new source/GLBs committed only after local verification; remote verification, integration, dedicated publication pending. Full workflow now uses current DEV2 registry/asset audit, real Rapier and actual browser regression without old DEV assets. See RESUME.json and FULL-CHECKPOINT.json for next stages.

- Initial full engine run 51026897559 succeeded and integrated 18c361f4d63aa68a3f91874ae124dc0aab07412e, but independent DEV2 Action Test 51026897465 failed because new character motion IDs lacked common action-rules entries. Added guarded preview-only motion adapter and separate execution rules, wired viewer buttons to shared createActionEngine, added regression tests (reject unavailable clip and non-preview execution). Local actual Chromium full regression passed. Full engine workflow now gates integration on shared action regression as well. No gameplay damage or contact approval implied; dedicated publication deferred until this repeat succeeds.

- 2026-12-22 DEV2 R2 remote full-engine and shared action tests passed (51027563927 and 51027563813); integrated 08d4bad57045b1d5e7b9672fb835f0f19b3a323d; dedicated Pages publish 51027962127 passed. Independent REG04 51027563743 nevertheless detected missing existing DEV2 createMotionActionEngine export. Restored that export from the previous DEV2-only revision alongside the new preview adapter, tested both locally and added regression coverage to the integration gate. Rebuilt viewer bundle. Re-run and re-publish required before recording final success. No old DEV source dependency, no automatic asset approval.

- Final R2 verification: source 65e5a45bea83b767dbcc218479b793a21ffd22e2; full engine run 51028655351, verify job 157546735784, integration job 157547376408, evidence artifact 17533218654; four-domain 51028655459, action test 51028655306, REG04 51028655531, REG05 51028655400, REG07 51028655390 all success. dev2 integrated f16622483d1e75e8db0e3f97e206e9314ce9e333, manifest exact source matched. Dedicated publish 54b0fc8190be5a420dc955435df2b12653db4f12, run 51029027930, job 157547993061, artifact 17533743089; all 136 served files matched the deployed bytes and rejected legacy demo models returned 404/410. Review only; no formal approval. Existing old DEV branch SHA 0375604bc704ece78c36f3d7d5bfca538d4b1935 unchanged. The temporary old-asset experiment was removed before integration; active assets are DEV2 originals/existing DEV2 objects and independently obtained CC0 base with provenance. Do not import or depend on old DEV.
- Continue from person-reference-fitting-and-room-quality: independent face/hair/eye/eyelid/mouth and outfit reusable definitions and generation, actual reference likeness, skin/cloth material quality; combat motion quality/IK/weapon hit and foot contact; room furniture and door/window master coverage, room light/collision/navigation; terrain scene linking; generalized 4-domain recognition and input validation; mobile/Android performance, sound, quality review, approval. Preserve existing successful assets and never treat a generated candidate or automated test as user approval.


### DEV2 face fitting core (2026-12-22)
- person-engine/face_fit.py 9785ba43; face_regions.py da95cf23; landmark_adapter.py 3d68c634; detect_face.py 0a51072e. All under dev2-modules/objects/unified/. CLI: python detect_face.py IMAGE MODEL MODEL_SHA256 OUTPUT. Model digest required; normalized landmarks are not metric coordinates or per-point confidence.
- .github/workflows/dev2-face-fit.yml 308a2120 push on dev2-objects, run 51039404177 success: three synthetic self-tests, detector syntax and MediaPipe 0.10.21 CPU API import. No actual image inference or model acquisition/license review, mesh integration or publication yet. Next acquire and verify model provenance and run actual registered image detection; calibrated view bindings required. Existing GLBs and old DEV unchanged. Do not advance RESUME stage yet.

### Registered face inference verification
- d631fdde run 51039890675 failed: no single face detected. 7a7519fb expanded overlapping crop search to 126 candidates and Lanczos upscaling to minimum 640px; run 51041079231 succeeded. Workflow .github/workflows/dev2-face-fit.yml, push dev2-objects. Reference PERSON_REF_001 verified SHA256. Official versioned MediaPipe model downloaded for research; independent model digest and license review pending. Artifact face-inference-evidence contains report.json and model.sha256. Next inspect candidate coordinates, select calibrated front/side regions, bind mesh landmarks and integrate Blender. No GLB regeneration or publication yet.

### Face candidate normalization
- person-engine/select_faces.py 65706041, CLI python select_faces.py REPORT OUTPUT; restores original pixel coordinates, rejects invalid points, deduplicates at IoU >0.5. Workflow connection 9711c10e; run 51041799822 success, selected.json artifact. Views remain unassigned; manual review and metric calibration required. Next identify front/side candidates and mesh bindings. No GLB changes.

### DEV2 facial semantic bindings checkpoint
- classify_views.py 5bbcd140; workflow aae23301; run 51042230784 success, two front candidates, no side candidate. Heuristic only.
- face_semantics.json a6f0294e; mesh_bindings.py 697cd83f (reviewed topology-specific mapping validator, syntax checked only); region_ownership.py abb3c119; workflow c97e4dc0 run 51043082953 success on generated/PERSON_STRATEGIST_002/parts.json blob d69c2565. CLI python region_ownership.py PARTS OUTPUT. Ownership priority provisional eyelids/lips/nose/eyebrows/ears/eyes/head; original memberships retained. ownership.json emitted. No metric fit or GLB changes. Next obtain source coordinates and establish reviewed landmark correspondences; side view and model license still pending.

### Face source coordinates
- source_vertices.py cd9ef675; CLI python source_vertices.py SOURCE PARTS OUTPUT. Verifies provenance file hashes, parses OBJ vertex order and adult target at weight 1, extracts face source IDs. Workflow 5f5a5986 run 51043971298 success; source-vertices.json. Native coordinates only; actual generator transform/morph weight correspondence not verified. Next calibrated projected landmark correspondence, review and Blender integration. Existing GLB unchanged.

### Projection correspondence
- project_bindings.py af7ba5ec proposes region-constrained nearest projected vertex with unique IDs and error threshold. calibrate_projection.py 7fcd412c fits 2x4 affine projection from >=6 reviewed nondegenerate anchors, RMSE default 5px, result requires review. Workflow bf8650f1 run 51044541110 success on synthetic known geometry only. Real anchor selection, coordinate orientation, side view, generator transform and model license remain unresolved. No mesh deformation or GLB changes.

### Face review overlay
- preview_faces.py edfaa1ca draws detected boxes, landmark IDs and view hints over registered reference. Workflow 2f406417 run 51045057104 succeeded. Output face-review.jpg; visual inspection and anchor approval pending. No GLB changes.

### Reference anchor review
- anchor_review.py 4552e3d4; workflow 0a65f7d1 run 51045934380 success. anchor-review.json contains candidate-specific semantic pixel anchors with sourceVertex unset and identityReviewed false. No approved correspondence, deformation or GLB regeneration yet.

### Provisional source anchor correspondence
- anchor_candidates.py cf803c18; workflow b34c2140 run 51046558220 success. Region-normalized nearest unique vertex proposals, assumed native axes X/Y, output anchor-candidates.json. This is heuristic, not calibrated or approved. Identity, orientation and visual correspondence still require verification. No mesh deformation or GLB changes.

### Projection diagnostics and deformation
- evaluate_projection.py 437dc68d, workflow cc350ffb run 51047128664 success: 40 anchors each, held-out RMSE 17.82/9.47 px, max 49.96/21.90 px. Both exceed provisional 5px threshold; no approval.
- projection_offsets.py 7d257d34, deform_source.py d5d0d1f7; synthetic tests workflow 82b18846 run 51047317857 success. Native coordinate displacement bounded, topology unchanged, identity review gate tested. Actual mesh and rig integration pending.
- refine_anchors.py 81c3e938, workflow 644807a6, up to four iterations accepting only improved held-out residual. Diagnostic only; real identity and geometry review remain required.

- Refinement run 51047805919 success: candidate 0 RMSE 17.8159 to 6.7036; candidate 1 9.4716 to 2.4152. Adaptive diagnostic, not independent validation or identity approval. export_corrected_source.py e3b69ca5 writes separate OBJ with preserved indices, requires approval; synthetic export test registered, actual rig compatibility pending.

- Corrected OBJ synthetic test f713240b run 51048618063 success. Discovery workflow cac70922 run 51048789388 failed due to malformed YAML insertion; repaired 2ade8eeb, run 51048908659 pending. Actual generator integration and approval remain pending.


### DEV2 face correction integration smoke
- Generator `dev2-modules/objects/unified/person-engine/build_person.py`, commit `3abd2317`: optional `DEV2_FACE_CORRECTION` JSON, native offsets before transform/normals/rig; separate PERSON_STRATEGIST_003 output; source hashes and bounded offsets checked.
- `.github/workflows/dev2-person-correction-smoke.yml`, commit `2a437fd7`, push trigger. System Blender and python3-numpy; explicit /usr/bin/blender. Initial run 51049432127 failed missing NumPy; corrected run 51049875967 job 157618990663 succeeded.
- Synthetic nose offset only; GLB, >=100 joints, >=16 animations, publicationAllowed=false verified. Runner-local output only, no actual reference identity approval, no publication or existing GLB replacement. Next: real reference review and candidate fitting, evidence artifact retention.

- Retention workflow commit `93be8f0f`, successful run `51050407539`, artifact `17543068863`, 867170 bytes, SHA256 `8440e6ee3583608c1be96a654249c73279f9b33f2cf2e29954203cc07c79d669`; expires 2026-12-29. Synthetic engineering candidate only. Real reference review remains pending.

- Readiness gate `person-engine/review_gate.py` commit `6cf59e3a`, workflow `.github/workflows/dev2-face-fit.yml` commit `9a1ef9ae`, successful push run `51051403924`. CLI views.json refined-anchors.json readiness.json. Actual front candidates: RMSE 6.703602/2.415204 px, normalized 0.03795585/0.03223652. Adaptive diagnostic only. Identity/correspondence review, independent validation and calibrated side reference remain missing; ready=false, approved=false. No real deformation or publication.

### One-time DEV reference migration
Source DEV commit `0375604bc704ece78c36f3d7d5bfca538d4b1935`, `assets/ai-reference/swordsman/{equipped,outfit}-{front,side,back}.png`. Destination `dev2-modules/objects/references/PERSON_REF_SWORDSMAN_001/`, copy commit `74d736d5`, run `51052800904`, all six hashes verified. Temporary workflow removed `8f0bc556`. No ongoing DEV dependency. New swordsman reference is a separate identity, not assumed to match PERSON_REF_001.
```
e419cf2ea19c73c7db879ec5af9a3cfeefc9c8a747d38b8868f18fe9512da5e4  equipped-back.png
7d1cd84796be12741f363dd65e813f53b9f936eb05231f4c8840769d9b08a99f  equipped-front.png
0e413220f9f7a8a75a84a48b86f8ed431edeff6822d7262bd9bc533fa08f3deb  equipped-side.png
9f9bd3a11fea00c22c6b51985d6f298cc384a8d2d733259b5c5e15d57ccde8d5  outfit-back.png
176dbb70a08f38cb7954913a0488f2ac84f799876592732afc72644216b31670  outfit-front.png
82f85ce5802763da09ffd91b758e8725de48738fc4c56362d365ea55062e79a5  outfit-side.png

```

- Multi-view inference workflow `a95a60d4`, run `51053341404` success. Six local reference images, 15 crops each; equipped-front 2 hits, all other images 0. Back non-detection expected; side and outfit-front remain unresolved. Next: profile-specific detector or silhouette/pose-based measurements; no automatic identity approval. No DEV runtime reference.

- Profile silhouette diagnostic `14b62cd6`, workflow `8c6b1821`, successful run `51053751800`. All six local views returned diagnostic masks and up to 101 horizontal scanline widths. Mask accuracy, orientation, clothing versus anatomy and facial correspondence remain unverified; do not apply automatically as approved geometry. Next: compare normalized front/profile widths and generate review evidence.

- Multi-view dimensions `1cfcdb4a`, workflow `7cedbaa0`, run `51054229053` success: outfit and equipped each 87 shared scanline levels. Width/depth normalized to each image bounding height; metric scale and anatomical interpretation unknown. Next mesh envelope comparison, no direct deformation from unreviewed clothing silhouette.

- Native mesh envelope comparison `ede2f861`, workflow `3717d4f3`, run `51054720729` success: 87 rows each for outfit/equipped. Native x width, y height, z depth. Base OBJ + adult male target; includes all source geometry, not an anatomical segmentation. Ratios diagnostic only; next bounded candidate correction with explicit region review and independent validation.

- Regional envelope proposal `056abd0c`, workflow `70a1aa23`, run `51055257865` success: six provisional height-band regions each for outfit/equipped, median width/depth ratios bounded to ±8%. No anatomical approval or deformation yet. Next separate experimental mesh with smooth region transitions and rig regression, without overwriting approved assets.

- Smooth envelope deformation `5d004cea`, test wiring `e792e64b`, generator connection `6fbad9bb`, workflow `b98130f0`, run `51056685060` success. Local six-image hashes verified, six regional proposals per variant, synthetic gate passed. Separate PERSON_ENVELOPE_EXPERIMENT_001 GLB 2349160 bytes, 1 skin, 16 animations, joint count gate >=100 passed, publicationAllowed false. Outfit envelope is experimental, not anatomical or facial likeness approval. No existing GLB overwrite. Next visual and motion regression, then isolated review publication if appropriate.

- Numeric GLB regression workflow `78541556`, run `51059180830` success: 20,421 weighted vertices, 163 joints, 16 animations. Weight normalization, joint indices, finite animation values and increasing key times passed. Visual likeness, collision and posed deformation still unverified. Candidate remains unapproved.

### Posed candidate regression
- validate_posed_candidate.py commit f4986d00; Blender CLI: blender -b --python-exit-code 1 --python dev2-modules/objects/unified/person-engine/validate_posed_candidate.py -- INPUT_GLB OUTPUT_DIR. Three orthographic PNG views, nine samples per imported NLA animation, finite evaluated vertices and stable vertex counts, displacement diagnostics, minimum 16 unique animations. No automatic approval; collision, orientation and likeness require review.
- Existing dev2-envelope-candidate.yml will run the validator before artifact upload, with manual dispatch on dev2-objects and existing workflow-path push trigger. Candidate and evidence are runner-local; no existing GLB replacement. Execution and review integration pending.

- Workflow 95a7466e, run 51060518647: numeric checks passed, render aborted 134 due to missing libEGL.so.1. Fix 6a5cc347 adds Mesa EGL/GL, Xvfb and xauth, LIBGL_ALWAYS_SOFTWARE=1 and xvfb-run. Push-triggered retry pending verification.

- Posed validation retry run 51061376747 succeeded; artifact 17547704793, archive SHA256 c10887c68d6c3b8439d1e612b3f32877e99daf2372aed3465beb6bb3e1ae086e. Three renders and >=16 sampled animation checks passed; visual approval remains false.
- Review import .github/workflows/dev2-envelope-review-import.yml commit 1bf295b9, run 51062056450, import job 157660620433 succeeded. Verified GLB hash, persisted separate candidate and registry entry with activeRevision null. No regeneration. Integration job 157660966054 queued at checkpoint; publication not yet verified. Manual dispatch supported, existing candidate overwrite rejected.


## DEV2 map construction priority (2026-12-22)
User approved map-chip and map construction work; defer person quality backlog (estimated 112 steps). Map backlog estimated 100 steps: A material master/live appearance and physics 12; B 2D editor 14; C terrain/map chips/elevation 12; D building/furniture/nature placement 10; E duplicate/rotate/move/delete 8; F JSON persistence 8; G 3D conversion/optimization 12; H walking/stairs/collision 10; I destruction/fire/physics 8; J block/town/continent hierarchy 6. Counts provisional. Include reusable terrain chip generation and registration (grass, soil, sand, rock, snow, slopes, steps, cliffs, water, roads), inventory existing chips before generation. 2D placement JSON is authoritative; 3D derived, shared GLBs, no existing GLB overwrite. Material selection must visibly update floor/object/part and synchronize physics/audio; inspect existing wiring first. Initial milestone: small town with existing house, furniture and terrain, save/reload and walk/collision regression. Work only dev2-objects; integrate dev2; publish only hai-gin-rpg-dev2. No old environment changes. Batch checkpoints and actual run evidence required. This entry is planning only; implementation and validation pending.

- Map checkpoint: registry inventory 9 furniture, 1 building, 1 map_tile candidate (legacy rows excluded). Floor viewer.mjs creates constant grey floor mesh and onchange calls sim.setFloor only; visual connection pending. map-studio/tiles.json e3517b48 defines ten provisional terrain types, not GLB generation. map-studio/index.html cf5737c7 implements 32x24 grid, 2m cells, terrain height, candidate placement/rotation/delete, localStorage and validated JSON import/export. Registry link ff3e4e6f. Single anchor per cell, no footprint collision, no 3D, no approval. Browser test, integration and publication pending. Next fix floor material, generate terrain meshes, 3D scene and test.

- Floor viewer source e73cf86e: applyFloor updates color/roughness/metalness and existing setFloor friction. Bundle rebuild and visual test pending. Terrain mesh module map-studio/terrain.mjs c6ce73af exports terrainMesh(tile,height,size) and placementTransform(p,map), flat/slope/steps/cliff procedural geometry; no GLB replacement. Regression terrain.test.mjs dfa80ac0. Workflow .github/workflows/dev2-map-smoke.yml d581d6d4, dev2-objects push on workflow path or manual dispatch; node 22 terrain tests, npm ci/test/build in unified/engine, artifact dev2-map-viewer-build. Run status pending, artifact not persisted or published. Next 3D scene connection, collision and bundle integration.

- Map 3D preview scene.mjs 1753e862: showMap(container,map,tiles,assets), grouped terrain meshes, shared GLTFLoader promises and cloned static scenes, placement transforms, orbit camera, resize/dispose. Editor connection 5f4fe13d. Workflow 43aa3f72 builds scene.bundle.js and viewer.bundle.js, persists only bundles on dev2-objects, then calls dev2-integrate.yml. Earlier smoke run 51067846611 observed in_progress; latest run not verified. Concurrent push may reject bundle persistence; retry after latest commit if needed. No walk/collision, footprint, slope edge stitching or visual regression yet. No existing GLB overwrite.

- Walking checkpoint: map-studio/walk.mjs 7e2516c3 exports groundAt and moveWalker, slope/step height, blocked water/cliff, max step .35m, axis-separated movement and conservative AABB obstacle exclusion. scene.mjs 94e8b089 adds first-person toggle and touch movement, static GLB bounds. terrain.test.mjs 07596b7c adds water and obstacle tests. Building interiors blocked by whole-object bounds; detailed colliders, footprint editing, edge stitching and runtime verification pending. Run 51068033365 observed in_progress before these changes; latest changes require new build.

- Smoke run 51068033365 job 157681106038: terrain and Rapier regression passed, viewer bundle built, scene bundle failed resolving three from sibling directory. Fix 62392482 sets NODE_PATH to engine/node_modules and rebases before bundle push. Retry triggered by workflow change; success not yet verified. npm reported one moderate vulnerability, review pending.

- Retry run 51068337214 completed successfully (bundle build and integration workflow). Map editor move/rotate existing placements added 279179cf; new edit not yet integrated or browser tested. Remaining estimate ~65 of 100 provisional steps, not audited. Publication not verified.

- Terrain boundaryMesh 281b1809 generates internal vertical seams between adjacent tile heights; scene e9371b02 renders seams and replaces whole-object bounds with per-mesh AABBs. No exact triangle collision or interior floor traversal yet. Build and visual verification pending.

- 2D authoritative map editor undo/redo (30 snapshots), safe import/restore and move reset: 3793942e. Current 3D preview generates scene at runtime; final persistent optimized 3D output remains pending. No browser test yet.

- Persistent map compilation: map-studio/compile.mjs 71bbb865 exports compileMap(map,tiles,assets) -> silver-reign-map v1 with grouped terrain vertices/indices, boundary mesh, shared model paths, transformed instances and walkCells. Editor export button e58a8474 downloads map-compiled.json. Runtime compiled-data reader, automated persistence and verification pending; no existing GLB modifications.

- Compiled runtime reader: scene.mjs 1eb57041 exports showCompiled(container,compiled); showMap compiles then delegates. Direct compiled JSON import ddf333af validates basic mesh and transform bounds and reconstructs model paths from registry. Walk cell schema hardening, persistent server registration, runtime tests and publish pending.

- Compiled map runtime showCompiled(container,compiled) 1eb57041 renders stored geometry directly; showMap delegates to compileMap. Editor compiled JSON import ddf333af resolves model paths from registry. Browser and build verification pending.

- Footprint module d6863e5a and editor 58efb84f: provisional house 6x8m, rotated bounds, other assets one cell, overlap/out-of-map rejection for place/move/rotate. Imported map overlap validation and GLB measured bounds pending. Material master map-studio/materials.json 054ccad7: five provisional material definitions, runtime connection pending. No tests or publish verified.

- Shared floor visual master connection cdd8c212 (esbuild JSON import); friction remains existing physics-core values, density and combustion not yet connected. Regression tests a62cefd5 for compile and footprint. Smoke workflow retrigger cd34ac77; result pending. No existing GLB changes.

- Physics material master connection 0812c86b: friction and combustible flags shared with visual master via JSON import attributes. Existing explicit masses preserved. Prior smoke run 51070085654 in progress when checked; new physics revision requires separate regression.

- Walkable collider tops 78276272 and scene mesh-name heuristic cd6927b7: floor/tread/landing thin mesh AABB surfaces, max step .35m; actual building mesh names, stair traversal and overhead clearance unverified. Hierarchy validator 68bc11a4 enforces world/continent/town/block/map levels and map paths; UI/persistence pending. Prior smoke 51070085654 still in progress at check.

- Smoke 51070085654 completed success for prior revision. Hierarchy editor b61d303c and navigation 9df1de30: add nodes, tree, localStorage, JSON import/export; server persistence and map opening from hierarchy pending. Latest interior/material physics/hierarchy revisions not covered by prior smoke.

- Static render dirty flag e02c954c; hierarchy map link 901e903d and compiled route c6a3eefb restricted to maps/ID.json. Actual registered map files and server write pipeline pending. Latest changes not built/browser tested.

- Map registration CLI 4eead98a: node register-map.mjs drafts/ID.json ID, validates 32x24 draft, registered candidate assets and footprints, writes maps/ID.draft.json and maps/ID.json exclusively. Workflow dev2-map-register.yml 622ea50a manual dispatch on dev2-objects with map_id, commits outputs then integrates. Draft upload remains manual; no run or publication verified.

- Persistent registration CLI map-studio/register-map.mjs 4eead98a: node register-map.mjs drafts/ID.json ID validates draft and writes maps/ID.draft.json and maps/ID.json without overwrite. Manual workflow dev2-map-register.yml 622ea50a restricted to dev2-objects, commits output and calls integration. No registered map or successful run yet.

- Map registration push trigger e1e7647c, demo draft 444b5827 (two houses and road), arbitrary pending draft batch 02027984. Smoke 51070994217 success; registration run 51071204720 in progress at check. Default branch untouched. Latest registration batch not yet verified.

## Extended backlog: UI and environmental masters
- UI component master, screen layout master, texture atlas, state/action/effect bindings; mobile layout editor and JSON runtime. Separate physical lever/switch object and event links to doors/lifts. Existing master inventory to be verified before implementation.
- Terrain sculpt brush 46ce99ae / a29340a6; continuous heightfield, slope collision, terrain PBR blending, compressed textures, LOD and instancing pending.
- Environment master: season, calendar/time, sun/moon lighting, weather transitions, rain/snow/fog/wind, regional climate, wetness/snow material overlays, performance presets; shared simulation clock and persistence. DEV2 only, existing GLBs preserved. Proposed backlog, not implemented.

## UI master clarification (supersedes physical lever proposal)
- Lever means virtual analog joystick, not D-pad or physical switch. 360-degree direction, magnitude, dead zone, fixed/floating origin, release recenter, walk/run binding, textured ring/knob. Remove physical lever event-link work from this scope.
- Common UI component master: window, message/dialogue (speaker, portrait, typewriter, advance), choice, button, analog stick, gauge, list, tab, map/radar, image/3D viewport, scroll region. Screen layout master: parent hierarchy, anchors, normalized coordinates, size, z-order, safe area, visibility conditions, data/action bindings, theme/state texture IDs, animation/audio. Layout studio edits reusable templates; runtime reads JSON; separate game logic and presentation. Texture atlas/nine-slice for ornate scalable windows, mobile resolution and performance budgets. Proposed design only, not implementation. Extended backlog revised estimate 98 small steps; reuse existing components where verified.

## UI master scope clarification (user approved)
- Lever means virtual 360-degree analog joystick, NOT physical lever or D-pad. Remove physical lever/event linkage from this extension scope. Support analog magnitude, dead zone, sensitivity, fixed/floating position, auto-centering, movement speed and contextual visibility.
- Screen composition master covers all game UI: message/dialogue/narration/subtitle windows, confirmation/choice dialogs, buttons, analog sticks, HP/MP/SP gauges, combat controls, minimap, location/time/weather, inventory/equipment/settings, tabs and inputs. Reusable nested components, anchors, responsive layout, z-order, visibility conditions, action bindings, texture atlas/nine-slice frames, typography, state styling, animation and audio. Editor preview and JSON-driven runtime. Proposed scope only; implementation pending. Revised extension estimate 98 small steps, subject to inventory and testing.

## User-approved master separation and first continent terrain revision
- Separate UI component master/editor (buttons, analog sticks, windows, gauges) from screen composition master/editor (component IDs, placement, hierarchy, bindings); independent texture master. No physical lever in this scope.
- First field continent Elindor: preserve existing DEV continent composition as baseline after inventory; copy required assets into DEV2, never runtime reference or modify old DEV. Replace near-circular coastline with irregular natural coastline, bays, peninsulas, mountain ranges, valleys and rivers. Preserve existing settlements and connections where feasible; verify source before migration.
- Realistic lightweight cliffs, rocks, waterfalls: shared PBR atlas, normal maps, static merged terrain, instanced rock variants, distance LOD, animated waterfall surface/UV and bounded near-field mist, simplified collision and mobile performance profiling. Water flow visual only initially; full fluid simulation not required. Continuous heightfield and slope traversal validation pending. Requirements only; no continent assets migrated or generated yet.

## Consolidated roadmap (provisional estimates, 274 remaining small steps)
A01–14: current map registration, part material verification, mountain/valley/smoothing, continuous terrain, boundary, slope walking, cliff blocking, building elevation, regression, integration/publication, design checkpoint.
B01–60: existing building inventory (5), shared ASSY (5), weapon shop (5), armor shop (5), item shop (5), inn/tavern (5), castle/tower (5), interiors/stairs (5), PBR atlas (5), LOD/instancing/merge (5), collision/culling/destruction (5), pipeline/performance/publication (5). Preserve source GLBs, optimized variants separate.
C01–88: UI component master (12), separate screen layout master (14), UI texture/effects (10), Elindor irregular coastline/terrain/rocks/cliffs/waterfalls (12), seasons (10), time (8), weather (10), optimization/integration (12). Copy DEV assets only, no runtime dependency. Terrain sculpt 10 steps moved into A, not counted twice.
D01–112: OSS comparison 8, segmentation 8, landmarks 10, multiview/depth 10, face 12, hair 10, body/hands 10, clothes/equipment 12, textures 8, rig/weights/collision 8, expression/motion/autocorrection 10, regression/publication 6.
Order A -> B -> C -> D. Resume by checking actual latest branch and Actions, not estimates. Batch changes with checkpoints; only dev2-objects development, dev2 integration and hai-gin-rpg-dev2 publication. No old environment writes. No completion claims before verification. Roadmap only, implementation status unchanged.


## DEV2 MAP checkpoint 2026-12-23 (viewer mobile diagnosis)
- Scope: dev2-objects only; no GLB regeneration or legacy branch modifications.
- Published run 51088659705 in hai-gin-rpg-dev2 succeeded; 143 served files compared equal to deployment source. Deployment SHA 3e041be310824b8deb5d461dd81b8e71da15bf86.
- Viewer patch b03fb2bdefb77c7b9b9152b1028925351c8f572b: mobile viewport/touch containment, explicit preview-data missing message, retry button, console error diagnostics.
- 2D index.html uses sessionStorage key dev2-map-viewer-v1 then navigates viewer.html; opening viewer directly without saved preview produces initialization error. Registered map ?compiled=maps/ID.json is an alternative.
- Pending: verify 3D engine's swordsman spawn/test button, joystick actual DOM positioning, third-person camera and 360-degree movement; publish integration and real-device tests. No successful real-device test claimed.


## DEV2 マップ3Dビューア復旧追記（2026-12-23）
- 開発対象は `dev2-objects` 限定。既存GLB再生成、旧DEV/STAGE/PROD/OW変更は禁止。
- 公開run `51088659705` 成功。公開元コミット `3e041be310824b8deb5d461dd81b8e71da15bf86`、成果物 `17559713622`。143ファイル一致。ただし実機成功を意味しない。
- `viewer.html` のスマホ画面高さとタッチ領域、エラー表示と再試行を改修（b03fb2bd）。保存済み2Dデータからの復帰、メタデータのキャッシュ回避を追加（6bba2205）。
- 操作系・剣士出現は実機未確認。既存 `scene.bundle.js` は変更していない。統合・公開後に歩行試験、360度移動、左下スティック、三人称カメラを検証する。
- チェックポイント：`docs/design/CHECKPOINT-A-20261222.md`。残りはDEV2統合・公開・実機確認と地形物理・環境表現の接続。

- 2026-12-23 追加：3Dシーン初期化後、既存の「歩行試験」を自動起動するビューア改修 `d10d1863`。実機動作・公開は別途検証する。

- 2026-12-23 実機スクリーンショットで剣士表示・左下スティック・三人称視点を確認。ユーザーから移動速度とスティック感度の不足報告。scene.bundle.jsで移動係数3→7（`b63a8b46`）、入力感度のフルスケール半径42→32相当（`42d81db2`）へ変更。既存の歩行可能地形判定・衝突処理を維持。公開後の実機速度検証は未完了。

- 2026-12-23 DEV2マップ操作改善：`167bcbad` で歩行速度をビューアから調整可能にし、`eacab0e5` でスマホ用速度スライダー（3〜12 m/s、初期7）を追加。bundleのキャッシュキー更新。既存衝突・歩行地形判定を維持。統合・公開・実機検証はActions結果で確認する。

- 2026-12-23 速度設定をブラウザlocalStorage (`dev2-map-walk-speed-v1`) に永続化。未設定時は初期値7、保存済みの3〜12だけ復元。`c0d06695`、`b4643515`。実機確認待ち。

- 2026-12-23 `397a8156`: プライベートブラウズ等でlocalStorageが利用不可の場合も速度スライダー・3Dビューアを継続動作させる例外処理。速度保存のみ省略、初期速度7を維持。

- 2026-12-23 マップ物理データ層を追加：`fd0810c8` terrainEnvironmentState（温度・濡れ・燃焼・凍結・侵食の決定的状態算出）、`048ac91d` terrainImpactProposal（衝撃力・半径・深さからセル標高変更案を算出）。2Dセルが正本であり、関数は副作用なし。描画・衝突への実接続、状態の永続化、総合試験は未完了。旧GLB再生成なし。

- 2026-12-23 `b0c9d28e`: terrain-regression.test.mjs に新規環境状態・地形衝撃提案の回帰テストを追加。既存terrain-physics.mjsに地形破壊・凍結・燃焼の実処理が存在するため重複実装を避ける。追加したterrain.mjsの純関数は独立計算APIであり、描画・衝突との統合は別工程。Actions結果待ち。

- 2026-12-23 地形状態・衝撃変形案の単体回帰テスト追加 `b0c9d28e`、範囲外座標の拒否 `df7e1a15`、境界値テスト `5cf3b5e2`。状態計算・変形案はまだ描画更新に未接続。Actions結果確認を必須とする。

- 2026-12-23 テクスチャ質感改良：`940ad0d5` terrain-textures.mjs に草葉ストローク・土砂雪の微細粒子・岩崖の追加亀裂を決定的乱数で描画。既存の各マテリアル128px CanvasTextureを維持し、外部画像やライセンス依存なし。`9bc4da5e` 再現性・描画密度回帰テスト追加。これは質感の段階的改良であり、フォトリアルPBR・法線マップ・共有アトラス化・実機画質検証は未完了。

- 2026-12-23 天候表示・人物テスト選択：`33fc1bb7` weather-overlay.mjs は軽量2Dキャンバスで雨・雪・雷雨（暗転・閃光）を描画。`9fc14a10`/`ad117fce` viewer.html は天候表示と registry.json の person ドメインから候補GLBを未承認含め選択・テスト配置（登録済み3D/2Dプレビュー両方）可能。選択人物は現状シーン内の表示テスト用であり、操作する剣士アバターの差替え・アニメーション接続ではない。公開後実機検証待ち。

- 2026-12-23 スティック方向・速度の実行不一致修正。原因：scene.mjs と scene.bundle.js の移動速度が3m/s、前後軸が画面方向と不一致、カメラが移動方向に回転。`8fd0131b` ソース修正、`3ae75196` 配信バンドル同内容反映、`5b9416af` viewer.html のBUILD_ID照合とキャッシュキー更新。画面右=x正、下=z正、初期7m/s（速度スライダー3〜12）、カメラz正側固定追従。Actions/実機検証待ち。

- 2026-12-23 公開画面で viewer.html がビルド版不一致エラーにより3D描画前に停止する現象（ユーザー実機スクリーンショット）を確認。`a4ebab10` viewer.html のビルド版厳密不一致によるthrowを警告へ変更し、3D表示を継続、キャッシュキーr5へ変更。これはフェイルオープン暫定措置。公開されたviewer.htmlとscene.bundle.jsの内容一致、歩行操作、公開Actionsの成功を別途検証すること。


## 2026-12-23 DEV2 自然勾配・歩行衝突整合
- 対象は `dev2-objects` のみ。2D編集→独立3Dビューア→操作人物テストの導線を維持し、既存GLBを再生成しない。
- `compile.mjs` は `smoothTerrainCorners` と `smoothTerrainCellMesh` を使用して自然地形を実際の描画用頂点へ反映する。崖・階段・水は従来の個別形状を維持。
- `walk.mjs` は四隅の双線形補間ではなく描画と同じ対角線で分割した2三角形の平面補間を採用。描画メッシュと接地高さの不一致を抑止。
- `terrain-regression.test.mjs` に描画頂点と接地高さの一致テストを追加。
- 実機の4方向スティック・3〜12m/s・カメラ・急勾配制限・人物GLB差替・失敗時復旧は継続検証。バンドル生成、DEV2統合、公開Actions、スマホ表示確認は成功証跡を別途必要とする。


## 2026-12-23 DEV2 地形勾配歩行制限 r10
- `walk.mjs`: 通常地形は接地高さのX/Z中央差分から傾斜を推定し、40度超の斜面への進入を抑止。明示的な階段は既存の段差判定を優先し、崖は歩行不可のまま。
- `terrain-regression.test.mjs`: 緩斜面の通行と急斜面の進入阻止を検証。
- `scene.mjs` ビルドID `terrain-slope-limit-20261223-r10`、`viewer.html` r10、JSクエリキーを一致させる。既存GLB再生成なし。
- 公開先 `hai-gin-rpg-dev2` の `publish-dev2.yml` に残る固定r9ラベル検証を可変ラベル検証へ修正（公開先ワークフローのみ）。コミット `d6765447`。
- Actions成功・公開ファイル・実機操作の最終確認は実行結果に基づき別途記録する。


## 2026-12-23 DEV2 人物GLB移動アニメーション r11
- `scene.mjs` は選択済み人物GLBのアニメーションクリップから walk/run/locomotion または idle/stand を名前検索し、移動量に応じて歩行・待機を切替。歩行クリップ速度は実移動速度に応じ0.6〜2倍へ調整。該当クリップがないモデルは既存の代替再生を維持。
- 操作キャラクターは既存の剣士Group内に差替、二重配置禁止。既存GLBの再生成なし。
- ビルドID `avatar-locomotion-20261223-r11`、ビューアラベルr11、バンドルURLクエリr11を同期。
- 実機の歩行モーション、4方向スティック、カメラおよび公開バンドルの成功を別途検証する。


## 2026-12-23 DEV2 カメラ・スティック r12
- `scene.mjs`: 追従カメラを移動方向の背後4.2m・高さ2.8mに配置し、操作人物の高さ1.2mへ注視。移動時のキャラクター向きを基準とする。
- スティック入力はX/Zを独立して維持し、速度設定を3〜12m/sにクランプ。既存の左下配置・pointer capture・歩行試験導線を維持。
- `viewer.html` は `カメラ追従修正版 r12` と `camera-follow-20261223-r12` でバンドルキャッシュ識別子を同期。
- 操作感・左右上下方向・モデル固有アニメーション・実機FPSは実機での確認が必要。GLB再生成なし。


## 2026-12-23 DEV2 人物読込状態と歩行クリップ修正 r13
- `scene.mjs`: idle/walk両クリップを持つGLBの移動状態切替を `paused` ベースへ修正。`enabled=false` によるクリップ再開不能を回避。
- ビューアの歩行試験パネルに実行バンドルID、選択人物GLB読込成功、読込失敗時の代替剣士を明示。二重配置禁止、既存GLB再生成なし。
- `viewer.html` ラベルr13、`scene.bundle.js` キャッシュキー `avatar-feedback-20261223-r13`。統合・公開・実機の最終確認はActions結果と端末表示で実施。


## 2026-12-23 DEV2 スティック方向修正 r14
- 不具合: r12/r13の移動方向追従カメラが入力方向へ回転し、下入力でも常に前進に見える。
- `scene.mjs`: カメラの水平向きをワールド固定（人物のZ+側から注視）に変更し、人物位置のみ追従。スティック下は画面手前、上は画面奥、左右は画面左右へ移動。人物の向きは移動方向に回転する。
- ビルド `screen-direction-20261223-r14`、ビューアラベルr14。既存GLB再生成なし。実機で上下左右と公開反映を確認する。


## 2026-12-23 DEV2 スティック表示修正 r15
- 原因: `viewer.html` の `#scene [aria-label=...]` が `position:absolute!important` を指定し、後から追加した固定配置指定より優先される。画面領域の高さも小さい。
- 対応: `#scene` 内のスティックを `position:fixed!important`、左16px、画面下20px＋safe area、最前面z-indexで表示。3D領域は `100dvh - 160px`、最小320pxに拡張。
- 旧r4固定のバンドル照合条件をr15に更新。`scene.mjs` と `viewer.html` のIDは `joystick-visible-20261223-r15` で同期。
- 開発コミット `a2123bf1`, `e92c0673`, `f727e10a`。既存GLB再生成なし。Actionsと公開反映の結果は別途確認。


## 2026-12-23 DEV2 メニュー導線からのr15表示
- 通常操作はメニュー→2Dマップ編集→3Dプレビュー→専用3Dビューア。
- `map-studio/index.html` の `openViewer` と登録済みマップ遷移に `viewer.html?v=joystick-visible-20261223-r15` を付加し、メニュー経由でも新HTMLを取得させる。既存のsessionStorageデータとcompiledパラメータを維持。
- 修正コミット `37765aec`。既存GLB再生成なし。公開Pagesでの実機表示は別途確認。


## 2026-12-23 DEV2 世界管理メニュー誤遷移・継続実行ルール
- 既定ルール：ユーザーの「次」「なるべく一気に」は、可能な独立小工程をまとめて実装・検証・統合・公開確認まで進める指示。工程ごとに停止して次の指示を待たず、SHA・Actions・公開検証を記録する。成功未確認は未確認と記載。
- 原因確認：dev2/manifest.json の world.previewEntry が objects/unified/index.html?domain=map_tile を指していたため、「世界管理」がオブジェクト共通生成ビューアへ遷移。ブランチ分離自体ではなく統合メニューの暫定リンクが原因。
- 開発コミット ff0b9710：dev2-modules/objects/registry.html の戻りリンク修正と世界階層への導線追加。
- 開発コミット 55b6eccc：.github/workflows/dev2-integrate.yml で world.previewEntry を objects/map-studio/hierarchy.html に設定し、worldを共通候補ビューアへ強制上書きする処理を除外。既存世界階層ファイルの存在確認を条件とする。
- 開発先 dev2-objects 限定、統合先 dev2、公開先 hai-gin-rpg-dev2 限定。旧DEV/STAGE/PROD/OWへの書込・既存GLB再生成は禁止。
- 注意：統合ワークフローは push 時に動くが、実行結果・dev2反映・公開反映・実機遷移成功は個別に確認すること。


## 2026-12-23 DEV2 r13残留表示の実機解消記録
- ユーザー実機ではマップ専用3Dビューアの表示が `人物読込状態修正版 r13` / `avatar-feedback-20261223-r13` に残留していた。
- GitHub読取検査：`dev2-objects` と統合先 `dev2` の `viewer.html` はいずれも `スティック表示修正版 r15（画面固定）`。統合先 `scene.bundle.js` もr15。公開先 `hai-gin-rpg-dev2` のPublish DEV2 run `51105913941` はsuccess。
- `https://yamadayoshitaka.github.io/hai-gin-rpg-dev2/objects/map-studio/viewer.html?v=r15-20261223` を案内後、ユーザーが「直りました」と報告。r13残留表示の解消を実機確認済みとして記録する。公開ファイル内容の直接照合と4方向操作・人物モデル切替の実機合格は別途必要。
- 原因は公開切替タイミングまたはHTMLキャッシュの可能性があるが未確定。今後はメニュー遷移URLのバージョンキー・公開HTML・bundle BUILD_ID・Actions成功を一組で照合し、再発時はキャッシュ削除を求める前に配信経路を調査する。
- 既存GLB再生成なし。旧DEV/STAGE/PROD/OW変更禁止。


## 2026-12-23 DEV2 ビューア人物切替・スマホヘッダー修正
- `521fd262`：`dev2-modules/objects/map-studio/viewer.html` の人物選択変更時、`sessionStorage` を保持したままURLの `avatar` と `refresh` クエリを更新して `location.replace` する。古いHTMLを再利用しやすい単純reloadを避け、選択した未承認を含む人物候補の再読込を促す。実機モデル描画・アニメーション切替成功は未確認。
- 登録済みマップJSONの取得に `cache:'no-store'` を指定し、2D更新後に旧JSONを読むリスクを低減。既存のcompiledパラメータを維持。
- スマホ幅でheaderを折返し、文字列が横方向にはみ出さないCSSを追加。スティック・エンジンBUILD_ID r15は変更しない。
- dev2-objectsへのコミットのみ実施。統合・公開Actions成功と実機検証は別途確認。既存GLB再生成なし。


## 2026-12-23 DEV2 人物切替・地形改修の統合検証
- コードコミット `521fd262` に対し Actions `51107298372` DEV2 isolated module integration がsuccess。地形回帰 `51107298528`、REG04 `51107298702`、REG05 `51107298592`、REG07 `51107298424` もsuccess。
- 統合先 `dev2/objects/map-studio/viewer.html` のblob SHA `43b67768a7a5c7411d028829c60e345514451021` は開発元の更新後blobと一致。人物切替時のrefreshクエリと登録済みマップno-storeを実ファイルで確認。
- 公開先 `hai-gin-rpg-dev2` の直近確認可能なPublish DEV2 run `51105913941` はsuccess（2026-12-23 01:11 JST開始）だが、今回の統合コミットより前。従って今回の修正が公開されたとは判定しない。次回Publishの成功と公開HTMLの取得・BUILD_ID照合が必要。
- 実機の上下左右移動、人物GLB歩行アニメーション、接地判定は未検証。成功を推定しない。


## 2026-12-23 DEV2 ビューア版整合のCI回帰ゲート
- `450533e6`：`.github/workflows/dev2-terrain-regression.yml` に Viewer build identity and mobile navigation regression を追加。scene.mjsのMAP_VIEWER_BUILD_IDとviewer.htmlおよびscene.bundle.jsの版整合、登録マップno-store、人物切替URL refresh、スティックfixed配置を検査する。既存の地形単体回帰も維持。
- 開発元ソースの静的照合ではr15バンドルID・人物切替・登録マップ再取得の存在を確認。Actions run `51107768166` は確認時点でin_progress。成功判定は結果確定後とする。
- ワークフロー更新は統合用配信ファイルの更新ではない。公開先の最新反映・スマホ実機の4方向移動/人物GLB/地形接地は別途確認する。


## 2026-12-23 DEV2 人物GLB歩行・待機アクション修正
- `91047c67`：`scene.mjs` のAnimationMixer更新処理で歩行Actionと待機Actionを独立制御。従来は待機Actionのpaused更新が歩行Action存在時の内側にあり、歩行クリップのないモデルで待機制御されなかった。歩行速度閾値0.08m/s、速度係数0.6〜2倍、既存モデル・カメラ・移動方向は維持。
- `9628b870`：`dev2-map-smoke.yml` のpush起動を利用して既存バンドルを再ビルド・統合する。Actions run `51108041017` は確認時点でqueued。成功・統合・公開は未確認。
- 先行CI `51107768166`（viewer版整合）はsuccess。GLB実機アニメーションは未検証。旧環境変更・既存GLB再生成なし。


## 2026-12-23 DEV2 マップSmoke失敗の原因修正と再実行
- `51108055179` map smoke失敗をActionsジョブログで特定。`terrain.test.mjs` が `placementTransform(p,map)` と2引数で呼び出しており、実装の第3引数 `tiles` がundefinedとなり `.get` でTypeError。地形本体の不具合ではなくテストfixtureの呼出契約違反。
- `de21362a`：テスト用マップセルに `tile:'grass'` を追加し、実タイル定義から作成したMapを第3引数へ渡す。既存の期待値と地形ロジックは維持。
- `8b57e5ef`：`.github/workflows/dev2-map-smoke.yml` を更新してpushトリガーの再試行を起動。新run `51108271669` は確認時点queued。成功、バンドル生成、統合・公開は結果確定後に判定。
- 別の `DEV2 map preview bundle` run `51108041017` はsuccess。これはsmokeの成功と同義ではない。旧環境・GLB変更なし。


## 2026-12-23 DEV2 マップSmoke第2失敗の修正
- 再試行run `51108271669` はfailure。ジョブ `157821418713` ログでは地形テスト通過後、障害物回帰の期待値 `{x:1}` に対し実値 `{x:1.2}` でassertion failure。`moveWalker` はセル1/8刻みで障害物の手前まで移動し、障害物minX=1.5と余白0.25を越えないため、旧期待値は現在の実装契約と一致しない。
- `fb6ecd2c`：terrain.test.mjsの障害物検証を、初期x以上かつ衝突余白境界x<1.25で停止し、y/zを維持する検証へ変更。地形・歩行・衝突実装には変更なし。
- `784497c9`：map smokeワークフローのpush再起動。結果確定待ち。過去の失敗を成功扱いしない。


## 2026-12-23 DEV2 マップSmoke成功・統合確認
- `DEV2 map smoke` run `51108513562` はcompleted/success。smokeジョブ・workflow_callのintegrateジョブともsuccess。地形テスト、共通engine npm test/build、マップscene.bundle.jsのesbuild生成、統合まで完走。
- 統合先dev2の確認HEAD `a8fac210a98e6da5a7767d409ebfcac942b8220e`。`dev2-modules/objects/map-studio/scene.bundle.js` と `dev2/objects/map-studio/scene.bundle.js` のblob SHAはともに `98af093d4e69ade6e4e7f467f6081a5c4af1c073`。待機/歩行Action修正を含むバンドルの同一性を確認。
- 公開リポジトリ `hai-gin-rpg-dev2` の直近Publish DEV2成功runは依然 `51105913941`。公開ワークフローは10分ごとのscheduleでdev2/source-revision差分を検査する。最新統合版のPages配信はまだ未確認。旧環境変更なし。


## 2026-12-23 DEV2 r15表示残留の直接修正
- ユーザー実機で依然「15」と表示。ソース確認によりviewer.htmlのヘッダー文言が「スティック表示修正版 r15」、scene.mjsのMAP_VIEWER_BUILD_IDがr15、HTMLのbundleクエリもr15のままだった。従って公開遅延だけでなく、コード自体に旧版ラベルが固定されていた。
- `f63a43b9`：viewer.htmlの表示を「DEV2 r16（人物待機・歩行修正／統合済み）」へ変更し、bundle URLのcache-bustを `avatar-idle-walk-20261223-r16` に変更。
- `5922eb77`：scene.mjsのMAP_VIEWER_BUILD_IDを同一のr16文字列に変更。
- `76d87731`：dev2-map-smoke.ymlのpush起動によりバンドル再ビルドと統合を要求。Actions成功・公開・実機でのr16表示は未確認。
- 公開repoのPublish DEV2最新成功は確認時点run `51105913941` のまま。旧DEV/STAGE/PROD/旧OW、既存GLBに変更なし。


## 2026-12-23 DEV2 r16 Pages配信確定
- 公開リポジトリ `yamadayoshitaka/hai-gin-rpg-dev2` の `Publish DEV2` workflow_dispatch run `51183368579` はcompleted/success。deploy-pagesおよび公開配信ファイル照合ステップともsuccess。
- 公開ログに `Verified map viewer/bundle version: avatar-idle-walk-20261223-r16`、`All 143 served files match; rejected models removed` を確認。GitHub Pages側のviewer.htmlとscene.bundle.jsは統合ソースと一致。
- スマホ実機の動作は未確認。確認URL: `https://yamadayoshitaka.github.io/hai-gin-rpg-dev2/objects/map-studio/viewer.html?v=r16-51183368579`。旧環境変更なし。


## 2026-12-23 DEV2 r17 スティック誤入力防止
- ユーザーが公開r16表示を実機確認済み。次工程としてモバイル操作の安全性を改善。
- `2fdb9d2f`：scene.mjsの仮想スティックに7pxデッドゾーンと正規化移動量を導入。window blurおよびdocument visibilitychange(hidden)時に入力を解除。disposeで両リスナーを削除。移動軸・カメラ・衝突判定・既存GLBは変更しない。
- `776600d3`：viewer.htmlの画面ラベル・bundle URLをr17へ更新。`78d07d1a`：scene.mjsのbuild IDをr17へ更新。
- `15d08e26`：map smoke再起動によるscene.bundle.js再ビルドとdev2統合を要求。結果およびPages公開は確認待ち。


## 2026-12-23 DEV2 r17並列バンドル競合の修正
- r17 `DEV2 map smoke` run `51184783927` はsmokeのPersist verified bundlesでfailure、integrateはskipped。ログは同時起動したmap preview bundleが先に同じscene.bundle.jsをpushし、`git pull --rebase` がcontent conflictを起こしたことを示す。生成されたr17 bundle自体はdev2-objectsに存在しbuild ID一致を確認。
- `b8d078ab`：smoke workflowの永続化前にremoteをfetchし、既にupstreamが同じ両bundleを持つ場合は重複pushを省略する条件を追加。別内容の場合は従来のrebase/pushを維持。旧環境変更なし。
- 修正後のsmokeと統合、Pages公開は結果確認待ち。r16公開成功はrun `51183368579`。


## 2026-12-23 DEV2 r18 カメラ追従
- r17公開表示およびスティック上下左右・指離し停止がユーザー実機確認済み。
- `3334cb2a`：歩行開始時に追従カメラをキャラクター背後へ初期配置。歩行中はフレーム時間に依存しない指数平滑化 `1-exp(-10*dt)` で位置追従し、視線は人物の高さ1.2mに維持。移動方向、地形、人物GLB、当たり判定には変更なし。
- `a722cb51`：r18画面ラベルとscene.bundle.jsのキャッシュバストを更新。`65652bfc`：DEV2 map smoke・bundle再構築・dev2統合を要求。検証結果・Pages公開は確認待ち。


## 2026-12-23 DEV2 共通アクションマスタ歩行接続（恒久仕様）
- **必須方針**：待機・歩行・走行は `dev2-modules/objects/action-master.json` を唯一のアクション定義として参照。スティック入力・物理接地/衝突・カメラ追従・人物GLBモーションクリップ割当は別責務。戦闘・非戦闘でも同じアクションIDを再利用し、マップ画面内の独自アクション定義を増やさない。
- `42cecbaa`：idle追加、walk/runをlocomotion分類、移動速度閾値0.08m/s、run閾値5.5m/s、現状runEnabled=false、物理主導のポリシーを登録。
- `74f0a489`：avatar-motion.mjsにlocomotionAction(speed,master)を追加。`1e00737c`：scene.mjsから共通action-master.jsonを読み、idle/walk選択を適用（GLB再生成なし）。
- `49f842df`：待機/歩行/走行無効の回帰テスト追加。`d03cfd66`：map smoke・統合再起動。検証・公開結果は確認待ち。
- **次の必須工程**：モーションマスタ/GLB clipBindingの人物別マッピング、ブレンド・足滑り補正、戦闘モーションとの接続、実機検証。未実装部分を完了扱いにしない。


## 2026-12-23 DEV2 共通アクションマスタ：人物別歩行モーション接続
- `de8bcde0`: `avatar-motion.mjs` に `bindLocomotionClips(clips,actionMaster,overrides)` と `transitionLocomotion(previous,next,seconds=.18)` を追加。人物ごとにGLB内の実際のclip名を解決し、idle/walk/runの共通IDは維持する。GLB再生成なし。
- `6fca62f4`: 3Dマップビューアの人物GLB読込にclip解決を接続し、idle↔walk切替を0.18秒クロスフェードへ変更。歩行速度に応じた再生倍率0.6〜1.8、物理移動・衝突・カメラは別管理。
- 未完了：足滑りの実測補正、人物ごとのクリップ登録UI、戦闘アクションへの同一仕組み接続、実機・公開確認。既存GLBのクリップが存在しない場合は利用可能なものへフォールバック。


## 2026-12-23 DEV2 人物アクション・モーション・音源の統一契約（必須）
- **正本**：人間・モンスター・家具・建造物の動作IDは `dev2-modules/objects/action-master.json` に一元登録する。人間の待機/歩行/走行/戦闘/被弾/発話も同じ共通IDを使用。オブジェクト別・人物別にはIDの割当のみを保持し、同義の動作を画面やビューアに再定義しない。
- **関連付け**：actionId → 対象別モーションクリップ（人物GLB/骨格に応じたリターゲット）＋音源マスタのsoundId（足音・剣撃・被弾・掛け声等）＋発火タイミング（foot_contact/impact/start/end）＋必要なエフェクト/物理イベント。音源ファイルのパスやライセンス情報は音源マスタ側に置き、アクションマスタへ直接重複記載しない。
- **再生**：UI動作ボタン・人物操作・AI・戦闘は共通アクション解決器へactionIdを渡す。状態/実行条件を判定した後、モーション、イベント時刻、SE/声、衝突・ダメージを同期。音源未登録時は無音で動作を維持し、未解決IDを診断表示する。足音は移動速度ではなく足接地イベントで鳴らす。
- **現状**：共通マスタにlocomotionとcombat_motion定義あり。map-studioはidle/walkのclip選択とクロスフェードを実装済み。旧DEVにはジョブ→アクション→モーション・SEの記録があるが、DEV2の全人物・全画面の音源同期、共通音源IDバインディング、実機再生は未完了。完了と誤認しない。
- **必須残工程**：DEV2音源マスタの実パス・IDを棚卸し→actionId/soundId割当JSONの検証器→人間の足接地/攻撃/被弾イベントから音源再生→オブジェクト一覧・人物動作UI・戦闘の共通エンジン経由接続→テスト/統合/公開/実機受入。旧DEV・STAGE・PROD・旧OWの改変禁止。既存GLB再生成禁止。


## 2026-12-23 DEV2 人物・物品アクションと音源連携 改修実績
- `0975b45d`: registry.htmlの各登録項目にアクション管理への導線を追加。
- `0c0af4ff`: actions.htmlで人物の専用bindings JSONが未登録の場合、共通action-masterのlocomotion/combat_motionを参照して一覧表示。実物理実行不可の既存制限は維持。
- `29abf913`: unified/engine/audio-router.mjsの音源ID指定再生を追加。既存の許可済み音源台帳・ライセンス検証・音声有効化条件を継承。
- `3d25e7f8`: action-sound-bindings.jsonを追加。歩行/走行の足接地、剣撃/被弾/抜納刀の音源IDを登録。足音は接地イベント実装待ちで自動再生しない。
- `3814c89b`: 人物3Dビューアの共通アクション実行成功後にアクションID→音源IDを解決してプレビュー再生。現在は動作開始時の試聴であり、剣命中タイミングや足接地の厳密な同期ではない。
- `5d5410af`: アクション/音源参照テストを追加。
- **未完了**：実音源の端末再生確認、戦闘命中フレーム・足接地・人物音声の厳密同期、全人物のクリップ割当、公開済みbundle反映の確認。未完了を完了扱いにしない。


## 2026-12-23 DEV2 全48工程・連続開発チェックポイント
- 対象: dev2-objects のみ。統合先 dev2、公開先 hai-gin-rpg-dev2。旧環境および既存GLBは変更・再生成しない。
- 進捗管理の母数48工程は A地形10、B建造物10、C人物10、Dアクション8、E画面6、F統合公開4。工程ごとに「実装済/検証済/未完了」を分け、コードの存在だけで完了扱いにしない。
- 共通エンジン統合パイプライン run 51190038325 は SHA c551a954 で成功。バンドル自動同期 run 51189810198 は成功し、生成物コミット d81d8aae を確認。アクションテスト run 51189387787 成功。これらは実機受入や全マップ・全建造物完成を意味しない。
- A 地形: tiles.json に草地/土/砂/岩/雪/水/石畳/斜面/階段/崖の10種。height-brush.mjs, terrain.mjs, walk.mjs, terrain-regression.test.mjs が存在。地形接続・実テクスチャ・天候物理・2D→3D・端末表示は別途受入。
- B 建造物: BUILDING_DETAILED_001 の部品定義と家具 assembly.json が存在。階段/扉/屋内通行/基礎勾配/破壊・火災/LOD/実機の受入は未完了。
- C 人物: 既存生成・骨格・clip割当の資産はあるが、全人物精密造形・スキニング・表情・端末検証は未完了。
- D 動作: action-master.json と action-sound-bindings.json、音源プレビュー接続はあるが、足接地・命中フレーム・被弾・防御の厳密同期は未完了。
- E 画面: UIマスタ、マップ・オブジェクト導線は実装資産あり。画面遷移、スティック方向、キャッシュ、404を端末で再検証する。
- F 統合: エンジンパイプラインは成功。ただし最新の dev2 統合SHA・Pages公開SHA・Android実機受入は別途確認する。
- 次の実装順: 地形回帰テストと公開確認→地形接続/テクスチャ→建造物基礎と屋内通行→人物モーション→イベント音源→画面/実機総合検証。各変更は独立コミットとActions確認を行う。


## 2026-12-23 最優先・オブジェクト起点の共通参照基盤（開発ゲート）
- A〜Fの48工程より先に、全資産共通の objectId / modelId 起点の構造解決を必須ゲートとする。家具、人物、モンスター、建造物、地形チップを例外にしない。
- 正本を分離: 登録台帳 registry.json、PART/ASSY structure.json、材質・テクスチャ、骨格・clip、action-master、音源、物理・衝突・破壊、配置・環境・LOD。各データは安定ID・revisionで参照し、同じ定義を画面や個別モデルに複製しない。
- 共通解決器は objectId を受け、承認済みrevisionと依存先を辿り、構造木・各マスタ参照・ゲーム実行設定・診断を返す。未承認候補はプレビュー限定。参照先欠落・ID重複・ASSY循環・親子整合性・型/単位・revision不整合・未承認依存・GLBパスの欠落をエラー化し、暗黙の正常扱いを禁止する。
- 必須検証: CHAIR_001、TABLE_001、BUILDING_DETAILED_001、人物、地形チップを代表ケースとし、正・負両ケースの自動テストを実行。登録→構造→ビューア→ゲームまで同じ解決結果を利用する。既存候補の承認状態を自動変更しない。
- 段階: G01スキーマと参照グラフ棚卸し→G02共通解決器→G03整合性検証→G04既存資産移行アダプタ→G05一覧/スタジオ/ビューア/ゲーム統合→G06自動回帰・統合・実機受入。G01〜G06完了前にA〜Fを完成扱いにしない。
- 現時点: 既存の個別構造/参照はあるが、全ドメイン横断の共通解決器と完全な受入は未確認。ここに記載した設計方針は実装完了を意味しない。開発ブランチdev2-objectsのみ、統合dev2、公開hai-gin-rpg-dev2のみ。既存GLB再生成禁止。

- G01/G02初期実装チェックポイント: `42f92952` で `dev2-modules/objects/object-graph.mjs` を追加。registry.items を objectId で索引化し、asset-transfer の参照を結び、候補/承認状態を区別する。欠落参照・重複ID・ASSY循環・PART欠落を診断。`9886e9d6` で4つの単体テストを追加。未対応: 既存全資産の移行、実際の画面/ゲーム接続、revision解決、全マスタ横断参照、CI成功確認。完了扱い禁止。

- G01/G03追加: `13663e2f` で object-graph-audit.mjs を実装。registry 227件と asset-transfer 23件を走査し、9件の registration-structure を読み込み、階層ASSY型と legacy型を区別。参照切れ、重複、循環、欠落部品は診断し、legacy形式は自動変換・自動承認しない。`fd62061e` で単体テスト＋監査のGitHub Actions workflowを追加。CI結果未確認のため成功と断定しない。G04全資産アダプタ/G05ビューア接続/G06実機は未完了。

- G04初期: `80e83752` object-structure-adapter.mjs により旧形式 flat parts を候補PART/ASSYビューへ読み込み時変換。元ファイル/GLB/承認状態は変更しない。`078b87b9` 監査に接続、`ce8d5903` 4件の変換単体テスト、`4c229f7c` CIへ組込み。旧監査run 51191888043成功。新CIは確認時点で待機中。全資産の材質・骨格・アクション・物理・配置までの参照解決およびUI/ゲーム統合は未完了。

- G02ドメイン参照拡張: `3accd6c1` で object-graph.mjs の objectId 解決結果へ candidateModel、revision、材質ID、physics、collision、animation/audio/environment/optimization profile、配置寸法、アクション割当を集約。`3424fb5d` で候補保護とモデル/材質/物理/音源参照のテスト追加。既存台帳の参照値を集約する段階であり、各マスタIDの実在検証・骨格クリップ・音源実体・画面とゲームへの接続は未完了。

- G02/G03安全性強化: `2fa2e503` でゲーム実行許可を status=approved かつ activeRevision存在の両条件へ厳格化。候補に古いactiveRevisionが残っても実行を許可しない。`fb7bbfd7` に回帰テスト追加。`6a25f5f8` で候補GLBパスの存在監査（報告のみ、再生成・承認・削除なし）を追加。最新CIの結果と監査レポート確認が必要。G05 UI/ゲーム接続、G06実機受入は未完了。

- G05部分実装: `0a70fae5` で structure.html に共通resolverと旧形式adapterを接続し、PART/ASSY表示前に候補モードで整合性チェック。`3bee91fe` で registry.html の承認判定を共通resolverへ統一。`8a913c7d` UIソース接続スモークテスト、`0f4d832a` CIへ追加。旧DEV/STAGE/PROD/OW・GLB変更なし。3Dビューアとゲーム実行の接続、ブラウザ実機受入は未完了。監査CIの成功確認待ち。

- G05 3D候補ビューア部分接続: `7c4e449b` viewer.html に共通object graphを接続。登録済み候補モデルはID参照と同一origin・generated配下URLを検証し、未承認プレビューとしてのみ読み込む。`1188dfec` UIスモークテスト、`65a08564` CIトリガ更新。旧形式試作の未登録プレビューは既存動作維持。unified/engine/viewer.bundle.js・ゲームランタイムは未接続、実機受入未確認。

- G05物理・アクション検証ビューア: `0272ab18` で unified/engine/viewer.mjs の候補モデルカタログを object graph経由へ接続。candidateModelと材質を共通bindingsから取得、候補プレビューのみを許可し、不正なモデルパスは除外。`30cb98be` UI回帰テスト、`cd67b71d` CI監査対象更新。既存bundle sync workflowがviewer.mjs更新で起動する設計。生成済bundleの反映・full engine pipelineの成功を確認するまで公開成功扱い禁止。ゲーム本体の承認済み専用runtime gateとAndroid実機検証は未完了。

- G05バンドル同期競合修正: run 51193430534 はviewer.bundle.js生成後、dev2-objectsへのpushがnon-fast-forwardで失敗。run 51193430513 はbundle差分チェックで失敗し統合skip。`fe343104` にてdev2-engine-bundle-sync.ymlのpush前fetch/rebaseと最大5回再試行を追加。run 51193787762起動を確認。成功・再統合・公開は別途確認が必要。旧環境変更なし。

- G05/G06 2026-12-23: バンドル同期run 51193787762成功。`416aadd8` でフルエンジン検証を再トリガ。`8f25dcf1` にゲーム実行用fail-closed `object-runtime-gate.mjs` を追加: approved status+activeRevision+独立activeModelの安全パスを必須としcandidateModelを拒否。`a0eaf6da` 5件のテスト、`ea59cff9` 監査CI接続。これはゲーム本体から呼ぶためのモジュール準備であり、ゲーム本体への呼び出し配線と公開・実機受入は未完了。

- G05 browser regression fix: full engine run 51194141695 failed at browser-test.mjs line 11 because BUILDING_DETAILED_001 was excluded from catalog, causing CHAIR_001 selection. Root cause: viewer.mjs path whitelist allowed only generated/ but building model lives unified/engine/candidates/BUILDING_DETAILED_001/candidate.glb. `e7dce3a8` and `2fbd6c8d` now permit both approved candidate preview directories while rejecting traversal; bundle regeneration/CI retest pending. Object graph audit run 51194230254 succeeded. Do not claim game integration or Android acceptance.

- CI競合是正: run 51194676918 はフルエンジンの `git diff --exit-code -- viewer.bundle.js viewer.bundle.js.LEGAL.txt` で失敗。独立したバンドル同期 run 51194676882 は成功。`d398b52b` でフルエンジン検証をローカル再生成bundleの構文検査とブラウザ実行検証に変更し、非同期syncのコミット時刻に依存する差分チェックを廃止。bundleのコミット責務はdev2-engine-bundle-sync.ymlが維持。統合・公開の成功は別途確認。

- G05フルエンジン検証成功: GitHub Actions run 51195231655、verify job 158124180473成功、integrate job 158124802529成功。統合先dev2 commit `24830b4c3321911ce0b07d15a2223704a122006e`。統合ログに object-graph.mjs, object-runtime-gate.mjs, tests 等の配置を確認。公開リポジトリ hai-gin-rpg-dev2 のPublish DEV2はmain push/repository_dispatch/10分cronで動く構成だが、当該統合に対応する公開run成功は未確認。Android実機受入も未完了。

- G06実行承認棚卸し: `f52e1b1e` object-runtime-inventory.mjs、`ef2ff84c` 回帰テスト、`120298f7` CIレポート/異常承認ブロック。2026-12-23時点registry.json全227件、status=approvedは0件、activeModel指定0件。候補プレビューを正式ゲームモデルと誤認しない。現状runtimeReady=0は設計どおりで、承認処理・本体ロード配線は未実装。フルエンジンRun 51195231655はverifyとintegrateとも成功、dev2統合24830b4c。公開先の当該統合版デプロイ成功は未確認。

- G06ゲーム実行用ローダAPI: `870f7c0e` `object-runtime-loader.mjs` に `loadApprovedRuntimeObject({registry,transfers,objectId,baseUrl,loadModel})` を追加。`resolveRuntimeModel` の承認・独立activeModel検証成功後だけ、同一origin・base配下のGLB URLを組み立てて外部ローダcallbackを呼ぶ。候補・未承認・不正パスはcallback未実行。`da71e21a` 回帰4件、`774bebf6` 監査CIへ接続。実ゲーム側のローダ呼出接続と実機確認は別途必要。既存227件の承認済み0件を自動承認しない。公開先最新runは今回の統合後未確認。

- G06承認トランザクション整合: `0067a478` registration/approve_batch.pyで明示承認時に別途`activeModel`を要求、候補GLBと同一パス・危険パスを拒否し、revision.approve成功後に`status=approved`,`activeModel`を原子的レジストリ更新へ反映。`8df19e6b` Pythonテスト追加、`fe22aed2` 監査CIに接続。モデルの実在/ハッシュ/承認ファイル配置とゲーム本体実接続は未検証。既存227件を自動承認しない。直前のobject graph audit run 51196401823成功。

- 承認CI不具合修正: 監査 run 51196667389 の Python test_explicit_approved_model で正常な承認GLBパスまで拒否。原因は approve_batch.py の raw正規表現の余分なバックスラッシュ。`5a952f9c` で修正、再監査 run 51196881506 / 登録Validate run 51196881569 を起動。結果確定前は成功と記載しない。旧環境・既存GLB変更なし。

- 承認処理安全性: run 51196881506 共通構造監査成功。登録Validate run 51196881569 は失敗継続、原因は CHAIR_001 draft の materials.json SHA256不一致・projection未検証・regions未検証・measurementSpec.parts未検証。未検証情報を捏造せず承認不可を維持。`9ce60d76` で approve_batch.apply を深いコピー上で処理し、後続リクエスト失敗時に元台帳を汚染しない。`a3d8f531` で回帰テスト追加。公開/実機確認は未完了。

- G06承認GLB完全性: `cd3f610a` runtime_asset_integrity.pyで承認GLBのパス/実在/ルート外脱出/サイズ/SHA256を確認。`b22173a2` approve_batch.pyのCLIに必須`--asset-root`を追加し、明示承認リクエスト`activeModelSha256`と実ファイル照合後のみ承認状態を保存。Python apply()を直接呼ぶ場合はasset_root省略可能なため、直接API利用者もasset_root指定必須の運用とする（今後強制化予定）。`faef54b2`テスト、`d989659a`監査CI接続。既存候補GLB再生成なし。run 51197166769監査成功、椅子draft検証は未解決。

- G06承認検証迂回防止: `f940d702` で approve_batch.apply() の asset_root 必須化。Python直接呼出もCLIもSHA256実ファイル照合を省略できない。`2204b3b4` で全承認回帰テストを実ファイルfixture経由に変更。監査run 51197426969成功（旧版）。椅子draft Validate失敗は既存未検証データによるもので未承認を維持。実ゲーム配線/公開/実機は未完了。

- G06 GLB形式検証: `e7d86772` で承認前のGLB v2マジック`glTF`/version2/宣言ファイル長/JSONチャンク長とタイプを検証し、SHA256だけ一致する偽GLBを拒否。`a9339759` 最小GLBバイナリfixture、`ae079129` 偽GLB拒否テスト。run 51197929846は直前版の監査成功、今回版は再CI待ち。これはコンテナヘッダ検証であり全glTFシーン妥当性検証ではない。椅子登録draftの未検証項目は残存。

- G06実行ゲートSHA256整合: `c48a119b` 残存していた非GLBテストfixtureをGLB v2に修正（前回監査run 51198150297の失敗原因）。`1416bf7f` で object-runtime-gate.mjs が approved の activeModelSha256 を必須とし、`3bae1c10` でモデル読み込みcallbackへsha256を渡す。`d0b76949`/`504b9d34`/`a2906eaf`/`e6c73627` テスト整合・欠落拒否テスト。ブラウザでのダウンロードバイト照合は呼出側責任、実ゲームへの接続未完了。既存候補の承認なし。

- G06ブラウザ取得GLB検証: run 51198564995 の監査失敗は inventory.test.mjs の承認fixtureにSHA256欠落。`28a0fa84`修正。`775ce796` object-runtime-verified-fetch.mjs にWebCrypto SHA-256で取得GLB実バイトと承認digestを照合する関数追加（glTF v2ヘッダ簡易検証、照合前パーサ投入禁止）。`f41fe892` テスト、`362c1ab2` 監査CI接続。ゲーム本体への使用接続は未完了、モデル取得callbackで使用が必要。候補モデルを承認しない。

- G06承認GLBパーサ接続: `5f877ad0` object-runtime-verified-loader.mjs を追加。loadApprovedRuntimeObject→fetchVerifiedRuntimeGlb（WebCrypto SHA256）→parseGlbの順で接続し、候補/改ざんファイルをパーサへ渡さない。`07a226bd` 回帰テスト、`ea1a7963` 監査CI接続。ゲーム本体の実シーン/GLTFLoaderへの組込は別工程で未実施。直前監査 run 51198752933成功、run 51198855091実行中。旧環境変更なし。

- G06実ビューア配線: `a3eead22` unified/engine/viewer.mjs の approved 分岐を loadVerifiedApprovedObject→WebCrypto SHA256→GLTFLoader.parse に変更。未承認候補は従来のプレビュー専用 loadAsync を保持し、承認モデルに候補fallbackなし。`6052fc8b` approvedモデルをcandidateModel必須条件から除外し、一覧構築時もapproved専用graph.resolveを使用。ゲームフィールド本体への配線ではなくDEV2共通Three.jsビューアへの配線。既存台帳にapprovedモデルなし、実承認GLBでのブラウザ受入は未実施。bundle同期・統合・公開はCI確認が必要。

- G06ビューア回帰: 監査run 51199315303失敗は object-graph-ui.test.mjs が旧 `allowCandidate:true` 固定表現を要求したため。`622519c5` で approved時に候補を許可しない新仕様に期待値変更し、検証済みパーサ接続もスモーク確認。bundle同期run 51199315307成功。full engine run 51199315338は実行中、統合/公開結果は未確定。

- G06統合・公開確認（2026-12-23）: object graph audit run 51199649161 成功（SHA 622519c5）、full engine run 51199315338 verify/integrate両job成功、bundle sync run 51199315307 成功、4-domain run 51199315355 成功。dev2ブランチの dev2/objects/unified/engine/viewer.mjs に loadVerifiedApprovedObject の実配線を確認、dev2/objects/object-runtime-verified-loader.mjs も存在。公開先 hai-gin-rpg-dev2 の Publish DEV2 最新確認runは 51186183712（以前の実行）で、新しい統合後のPagesデプロイ成功は未確認。旧環境への変更禁止。公開未確認を成功扱いしない。

- G06 GLB読み込み堅牢化: `3f589b9b` fetchVerifiedRuntimeGlbをno-store取得に変更、GLBサイズ24B〜128MiB制限、JSONチャンク境界と4byte整列検証。`087cb4b7` で境界外チャンク/キャッシュ回避テスト追加。公開先のGitHub Actionsは最新run 51186183712（2026-12-22T22:26:31Z）であり、統合後の新規公開成功は未確認。公開repoへ直接変更せず、dev2-objects限定維持。

- G06最新統合結果: dev2 isolated integration run `51200910495` 成功。dev2/objects/object-runtime-verified-fetch.mjs の `cache:'no-store'` 実反映を確認。dev2/manifest.json の objects.sourceRevision=`fda15b385f49e8678f04687ca6f765cf52c0dda7`、publishedRevision=null。公開先 hai-gin-rpg-dev2 の最新 Publish DEV2 run `51186183712`（workflow_dispatch、2026-12-22T22:26:31Z）のまま。公開ワークフローは workflow_dispatch/repository_dispatch/10分cron を定義するが新規実行を観測できず、公開確認は未完了。dev2-objects以外を直接書き換えない運用を維持し、公開先ワークフローの手動実行と成功結果確認が必要。


## DEV2 公開・正式GLBロード検証チェックポイント（2026-12-23）
- 対象: dev2-objects（開発）、dev2（統合）、yamadayoshitaka/hai-gin-rpg-dev2（公開）。旧DEV/STAGE/PROD/MAIN/旧OWは変更しない。
- 公開Actions: Publish DEV2 Run 51201173753 (#35), completed/success。publish job 158144353456、Pagesデプロイと公開143ファイルのバイト一致検査に成功。ログで `All 143 served files match; rejected models removed` を確認。
- 公開検査時のビューア版: camera-follow-20261223-r18。source-revision.txtは最初の比較で不一致だったが再試行で一致した。
- 公開先リポジトリ確認コミット: 559bf49ead674fe70d5d0e67e7ddba4b6b7dfa58（公開ワークフローのリポジトリコミット。統合元SHAとは区別）。
- dev2/objects/object-runtime-verified-fetch.mjs と dev2-modules/objects/object-runtime-verified-fetch.mjs のblob SHAはともに28cd21fcf0c7ec58192072cb08c2bf844064de74。cache:'no-store'、GLBヘッダ・サイズ・SHA256検証を確認。
- 未完了: 承認済みGLBの実データによるGLTFLoader.parse実ブラウザ試験、Android実機の表示・操作試験、ゲームフィールド本体への接続。未承認モデルの自動承認・正式経路フォールバックは禁止。
- 本節はGitHub連携による確認結果。公開先の個別端末ブラウザ動作を保証するものではない。

- 追加回帰テスト（2026-12-23）: dev2-modules/objects/object-runtime-verified-fetch.test.mjs に fail-closed 4ケースを追加。コミット 6174757aaae612456a2c68901c82ce911197d52d。対象は不正・欠落ダイジェスト、HTTP失敗、crypto.subtle欠落、GLB宣言サイズ不一致。GitHub上へのコミットは成功、テストActions実行結果は未確認。
- この追加テストのDEV2統合・Pages再公開・Android実機確認は未完了。公開成功 Run 51201173753 は本変更より前の公開であり、本変更の公開成功と混同しない。

- 統合ワークフロー改修: caf5d893885e29eeca86fb85b9cdbd1de8c4055d（GLB検証ファイルをpush監視対象へ追加）、784d891239e2d91c4e4edaec7da845b8d8018e2e（統合前に node --test dev2/objects/object-runtime-verified-fetch.test.mjs dev2/objects/object-runtime-verified-loader.test.mjs を実行）。テスト失敗時は統合処理を停止する。
- 追加テストコミット6174757aに対する既存のオブジェクト監査Run 51202897391は成功。ただし追加した4ケースの実行をこのRunだけで証明するものではない。
- 最新ワークフロー変更コミット784d8912のpush Actions Runは照会時点で未取得。dev2へのテスト追加反映、Pages再公開、実機検証は未確認。次回はActionsのRun ID・jobログとdev2上のテストファイル差分を確認する。

- 2026-12-23 確認済: DEV2統合Run 51203101419（トリガー変更）および51203124766（テストゲート追加）はともにsuccess。後者のjob 158151066717ログで node --test 実行、tests 12 / pass 12 / fail 0 を確認。dev2/objects/object-runtime-verified-fetch.test.mjs に追加4ケース反映済み（blob SHA 3b36bfe5c6736d9beb9e347d2b600d9edf1ef239）。
- 公開先の直近確認可能な成功Runは51201173753（今回の統合より前）。今回のdev2変更が公開サイトへ反映されたことは未確認。実モデル・Android実機検証も未完了。

- 2026-12-23 GLB検証回帰テスト追加3件: truncated / oversized（128MBを確保しない軽量モック） / non-aligned JSON chunk。コミット59884d21513a46cf52067b79b31e73c4c4d1f28e、軽量化dd94d7d2a0809039b7495cf62e976ff29a18acbc。既存12件と合わせ15件構成。
- Actions実行開始を確認: 統合Run 51205001604（#87、queued）、51205021384（#88、pending）。この時点では成功未確認。公開サイト反映・実モデル/Android実機検証は引き続き未確認。

- 2026-12-23 15件GLB検証統合完了: Run 51205001604 (#87) success、Run 51205021384 (#88) success。後者job 158157627951ログで tests 15 / pass 15 / fail 0 を確認。dev2/objects/object-runtime-verified-fetch.test.mjs のblob SHA 3ac06b5d034c51d2d640b16f788023bc2f00b1f8、追加3ケースと軽量モックが反映済み。dev2/manifest.json の objects.sourceRevision は 7622f9408cd7f87e6fccb3671f7075db32eefcf8。
- 公開先GitHubリポジトリの最新コミットは559bf49ead674fe70d5d0e67e7ddba4b6b7dfa58（変更前から同一）。Pagesの最新公開反映は別途Actions/served-file検証が必要。承認済みGLBとAndroid実機の実動作は未検証。

- 2026-12-23 公開・承認データ追跡: dev2-objects の registry.json は計227件（legacy-imported 214、candidate 13、approved 0）。asset-transfer.json の .glb パス登録は0件。したがって承認済み実GLBのエンドツーエンド実読み込みは現状データでは実施不可。候補を自動承認しない。
- 公開先 hai-gin-rpg-dev2 の確認できる直近成功 workflow_dispatch Run は51201173753（#35）。今回の15件成功統合Run 51205021384 より後の公開成功RunはGitHubのコミット紐付け照会では未確認。Pagesの実配信URLへの直接HTTP照会はこの実行環境でDNS接続できず未確認。公開成功の推定・捏造をしない。

- 2026-12-23 承認済みGLBランタイム防御テストを追加（object-runtime-verified-loader.test.mjs）: HTTP(S)以外のベースURL拒否、ダイジェスト不正時の取得/パース禁止、candidateパスの承認済み偽装拒否。最終テスト修正コミット d66ae8c8793836f3014435c989e80f475237f0d0。統合監視パスをloader/gate/testにも拡張（5d60af578355f204f431f120a23a7f53db1c1153）。既存15件と合わせて18件構成。最新Actions成功は未確認。承認済み実GLBが0件のため実モデルE2E試験は保留。

- 2026-12-23 18件統合Run 51210032765 (#89) は failure（17 pass / 1 fail）。失敗は non-HTTP runtime base のテスト側正規表現 `/HTTP\\\\(S\\\\) base URL required/` の過剰エスケープであり、ランタイム処理の失敗ではない。エラーの型と文字列を直接照合するassertへ修正（コミットea46243744265502f74e5a84f8e60866d632fc99）。再実行の成功は現時点未確認。

- 2026-12-23 18件GLBランタイム統合Run 51211732819 (#90) success。job 158179789945 のログで tests 18 / pass 18 / fail 0 を確認。dev2 側テスト更新確認、manifest objects.sourceRevision=ec528abc310ef1e2ded0b7b0738def75dab0f0ee。
- 続くGLBローダー回帰テストを2件追加（パーサ例外の伝播・未知IDの取得/パース禁止）、計20件構成。追加コミット48043629cb428fcc086b9b5a0f15b0be3eb1a88e。最新20件のActions成功は未確認。公開先repoの直近コミット559bf49ead674fe70d5d0e67e7ddba4b6b7dfa58からの更新は未確認。公開側repoへの直接変更は禁止、承認済みモデルの自動生成・自動承認もしない。

- 2026-12-23 20件GLBランタイム回帰テスト: DEV2統合Run 51212613721 (#91) success、job 158182768093ログに tests 20 / pass 20 / fail 0。dev2/manifest.json objects.sourceRevision=056411ea8f5e389255442607206a8f654db02e71。最新テストはdev2に統合済み。
- 公開フロー調査: 公開先hai-gin-rpg-dev2の .github/workflows/publish-dev2.yml は main push / workflow_dispatch / repository_dispatch(dev2-integrated) / 10分cronで起動し、dev2をcheckout、source-revision.txtを生成、Pages deploy後に配信ファイルの実バイト一致を検証する。公開先mainの最新コミット559bf49ead674fe70d5d0e67e7ddba4b6b7dfa58は変更なし。現在の環境にworkflow_dispatch発火手段がないため公開実行を捏造せず、スケジュール実行の結果とsource-revision.txtの一致確認を残課題とする。

- 2026-12-23 DEV2ランタイムGLB検証追加: 20件成功Run 51212613721を基準に、パーサ未指定の即時拒否、ネットワーク失敗時のパーサ未実行、legacy-imported未承認オブジェクトの取得/パース禁止の3テストを追加。テストファイルコミット98f5ccc2781fa3315ebc0fa6a2a8990b702e0445、計23件構成。新規Actionsの成功は別途確認する。

- 2026-12-23 23件GLBランタイム回帰テストはRun 51212907985 (#92) success、job 158182768093ログで tests 23 / pass 23 / fail 0、dev2/manifest.json objects.sourceRevision=0baa40315aa4420a8490aeebc0bbf9c4177b96f1。
- 追加で承認済みモデルの相対パスに含むディレクトリ遡りと外部絶対URLを拒否する2テストを実装（c2a280a547cc4864f709589ecb1b86dd1b7fbf28）。計25件構成、最新Runの結果待ち。未承認候補の承認・GLB再生成・公開先repo変更は行わない。

- 2026-12-23 DEV2 25件テスト統合Run 51213361512 (#93) success、ログ tests 25 / pass 25 / fail 0、dev2/manifest.json objects.sourceRevision=75cf82f1c02833f3e65e0762bed9034e679b6d14。
- GLB取得の通信安全性テスト2件追加（same-origin credentials + no-store、HTTP 503時にレスポンスbodyを読まず拒否）。変更SHA f00778d4c7b1b27be07c3a16e07d84bc23189a64。計27件構成。最新統合RunとPages公開照合は未確認。

- 2026-12-23 DEV2 GLBランタイム統合Run 51213551033 (#94) success、tests 27 / pass 27 / fail 0、dev2/manifest.json objects.sourceRevision=a98c1a44d9556818c6a1d2ce6133adf7fd51f2af。
- GLB v2以外のバージョン拒否、先頭チャンク種別がJSON以外のGLB拒否の2テストを追加（361a9f42aa08303eb21ff193f4d3ab85d46c3dc4）。計29件構成。新規Actions成功とPages最新反映は未確認。公開側repoの既知mainコミットに対するworkflow実行検索では、直近のDEV2統合後の公開を裏付けるrunを発見できなかった。

- 2026-12-23 GLB検証31件構成: GLB magic不一致・JSONチャンク長0をSHA256一致でも拒否するテスト2件を追加。コミット96c782be7b3b4bd8120cc8f937747acc65fcc80d。先行29件のRun 51214947680 (#95) は確認時in_progress、31件統合の結果は未確認。GLB再生成・未承認自動承認なし。公開先Pagesは未確認。

- 2026-12-23 GLB形式31件検証の確定結果: DEV2 isolated module integration Run 51215024224 (#96) success、ジョブログ tests 31 / pass 31 / fail 0。dev2への統合済み。公開先Pagesのsource-revision.txtは外部取得に失敗し配信反映未検証。公開側workflow_dispatchは現在の接続ツールに起動APIがなく、公開を成功扱いしない。承認済みGLBの実機E2Eはapproved登録なしのため保留。

- 2026-12-23 実装修正: `object-runtime-loader.mjs` の承認済みGLB URL組立で、baseUrlが `/dev2/objects` のように末尾スラッシュなしの場合 `new URL(relative,base)` が親階層を指してモデルを読み込めない不具合を修正。末尾スラッシュを補正したbasePathから解決し、同一originとbasePath内の検証は維持。実装SHA 76de56e7bb758dc26916e326b5d2570ae776acfa、回帰テストSHA 81d4900af2d40aa338dca72cb87dca1ba52b47a9。32件構成、Actions結果未確認。旧環境/既存GLB/承認状態変更なし。

- 2026-12-23 32件GLBランタイム統合Run 51217373631 (#98) success、tests 32 / pass 32 / fail 0、dev2/manifest.json objects.sourceRevision=6b43d391fb538d7571b365d0c1f11f7241c29507。追加でbaseUrlのquery/fragmentがモデルURLに混入しないことを検証する回帰テストを追加（f49087243f7c6c6d3a1177c3c0084faca694e609）、計33件構成。新規統合RunとPages公開の結果は未確認。

- 2026-12-23 Run 51218292765 (#99) success、tests 33 / pass 33 / fail 0。GLB取得時のHTTPリダイレクトが別originへ移る場合はレスポンス本文読取前に拒否し、同一originリダイレクトはSHA256照合を継続する安全対策を実装（988bb7be19f3fce07884d84554b13e3cf85f25f8）し、回帰2件追加（c17c39ce73a56c863cef7655239017b37eb4723f）。35件構成。GLB JSON/BIN検証案は既存合成fixtureとの互換性を確認できず撤回（e8e09ccf→32fbc3c7）、実装現行に含めない。新規RunとPages配信は未確認。

- 2026-12-23 DEV2統合Run 51219908522 (#103) success、tests 35 / pass 35 / fail 0。objects.sourceRevision=f98052ed0db2c728a0da79871986850175204886。承認済みGLB取得のHTTPリダイレクトをブラウザfetchオプション `redirect:'error'` で明示的に禁止（bce72f4480db1495d217bc3bf84810dc65b58a51）。既存のcross-origin最終URL検証も保持。テスト1件追加（1435c2a15af0075c2eaa380cb3174803440ea27c）、36件構成。新規統合結果とPages配信は未確認。

- 2026-12-23 地形優先開発へ移行。`map-studio/terrain.mjs` の `smoothTerrainCorners` が崖・水面だけに囲まれた頂点を0mに落とすため高地に穴・不自然な落差が出る問題を修正。通常の地面の連続頂点平均を維持しつつ、対象が全てcliff/water/stepsの場合は隣接セルの高さ平均へフォールバック（dc70c18c88064b712add2069d63efc073a534e1f）。既存terrain.test.mjsへ高地崖・高地水面・隣接草地の継ぎ目テスト追加（8b09b9ad2ed6b8c85b5fe315bbf84a7de76ef612）。`dev2-integrate.yml` に地形テスト実行とテストファイル変更検知を追加（726f894a7b2fe496e226ea5d8c8d830b7175d862）。旧DEV/STAGE/PROD/旧OW・既存GLB変更なし。Actions成功・Pages公開は確認待ち。

- 2026-12-23 DEV2地形材質基盤: `map-studio/tiles.json` の全10種に materialId を明示（ef16611c）、`materials.json` に草地・土・砂・雪・水のPBR値（roughness/metalness）と摩擦/密度/燃焼性および手続き型テクスチャ仕様を追加、STONEもテクスチャ仕様を設定（6b4bc584）。`compile.mjs` が地形グループへmaterialIdと2m周期のworld-space UVを出力、岩ディテール・滝・境界もmaterialIdを紐付け（4e658ee3）。`terrain.test.mjs` に材質参照整合性/物性値/UV数の検証を追加（2cd91671）。材質マスタ変更でも統合Actionsを起動するパス追加（18198208）。**現時点では材質マスタ・UVデータの接続段階で、実際のフォトリアル画像テクスチャファイル生成とWebGLレンダラのPBR描画接続は未実装。** 無料・商用利用可能な画像素材のライセンス検証とスマホ向け圧縮/アトラスを後続工程にする。旧環境と既存GLBは変更なし。

- 2026-12-23 GLB最終確認: 統合Run #105 (51221925077) tests 36/pass 36/fail 0、Run #111 (51222530202) tests 36/pass 36/fail 0、地形・角連続性・PBR材質UVテストもpass。公開リポジトリmainで `source-revision.txt` と `objects/object-runtime-verified-fetch.mjs` はGitHub Contents API 404、Pages配信と人物GLBの実表示は未確認。GLB安全取得ロジックの単体/統合試験は一区切り、公開・実機E2Eは未完了。
- 2026-12-23 地形描画接続補正: `map-studio/scene.mjs` にcompiler出力UVを優先する処理、materialId別のroughness、Three.js material.userData.materialId接続を追加（1ec33b0d）。既存 `terrain-textures.mjs` に13種類の128px Canvas手続き型テクスチャ生成があり、scene.mjsでも描画利用済みと判明。**ただしscene.bundle.jsは今回未再ビルドで、公開ビューアに今回の変更が反映されたとは言えない。** 実写品質のPBR画像/法線テクスチャも未実装。次工程はscene.bundle.js再ビルド、描画E2E、ライセンス確認済み高品質素材への差替え、スマホ性能計測。

- 2026-12-23 地形レンダラ実反映の自動化: `dev2-integrate.yml` の地形/GLBテスト後に `esbuild@0.25.12` と `three@0.180.0` を一時ディレクトリへ導入し、`dev2/objects/map-studio/scene.mjs` を `scene.bundle.js` に毎回ビルドして `node --check` で構文検査、統合コミットへ含める工程を追加（ee52ab9b、CLI引数修正af9091ad）。既存のソースとバンドルの乖離解消が目的。依存取得・バンドル生成・GitHub Actions成功・公開Pagesはこの時点で未検証。GLB36件と地形材質テストの直近成功Run #111=51222530202。旧環境変更なし。

- 2026-12-23 Run #113 (51227271857) はGLB36/36と地形テスト成功後、esbuild CLI未対応 `--node-path` で失敗。バンドル生成用依存を一時node_modulesへ導入しシンボリックリンクでThree.js解決する方式へ修正（b017340f→82a1bb35）。地形手続き型テクスチャを128pxから256pxへ拡大し、mipmap/三線形縮小フィルタ・異方性2を指定（7b89332c）。13種類を256x256 RGBAで保持する場合、ミップマップ込みGPU使用量概算は約4.3MiB（13×256²×4×4/3）であり実測値ではない。**写真品質PBR画像・法線マップは未実装、256px手続き型テクスチャは中間改善。** Actions再検証とPages反映は未確認。

- 2026-12-23 地形法線マップ追加: `terrain-textures.mjs` の13種類256px手続き型ベースカラーのうち水/滝を除く11種類に、画像輝度差から算出したタイル繰返し可能なタンジェント空間ノーマルマップを追加（f4609aca）。`scene.mjs` の MeshStandardMaterial.normalMap / normalScale(.45,.45) に接続（8425bbef）。地形シーンソース・テクスチャ変更で統合起動するようパスフィルタを追加（0c40ea0c）。法線マップ込み概算GPU容量約7.9MiB（24枚256px RGBA mipmap）で実測ではない。画像写真ベースPBR素材とは異なり自作手続き型の凹凸表現。統合/公開/実機検証は別途確認。

- 2026-12-23 実測Actions結果: Run #115 (51227479312) success、GLB36/36、esbuildでscene.bundle.js 1.7MB生成、dev2統合コミットa7f93e7。法線マップを含むRun #116は確認時in_progress。スマホ配信サイズを抑えるため統合時のesbuildに`--minify`追加（c0a88b71）。圧縮後サイズ・Pages反映・実機fpsは未検証。

- 2026-12-23 Run #116 (51227637483) success、GLB36/36、法線マップ含む統合コミット4ab5bc4。Run #117は確認時queued。`viewer.html` が旧r18の固定クエリと旧r15の期待版を使用していたため、scene.mjsのビルド識別子とビューア表示・import URL・期待版をr19に統一（dfc5f43c、52e6edec）。これにより旧キャッシュ参照を回避するが、Pages配信/実機表示は未検証。

- 2026-12-23 広域地形テスト追加: `map-studio/demo-map.mjs`（c034b044）は96×72=6912セル、セル幅2m（192×144m）を全配置。草/斜面/土/砂/岩/崖/雪/水/道/階段を地形条件に応じて配置し、セルの4頂点UVと2三角形を材質別にまとめて生成。既存32×24編集データ仕様は変更せず、ビューアに「広域地形テスト」ボタンと保存データなし時の自動表示を追加（52e7ade6）。統合ワークフローでセル6912・三角形13824を検査（5e359ae3）。現時点では高さはセル単位の平坦面なので斜面連続性や本番地形の実写品質を示すものではない。GLB/人物実機表示とPages公開は別途確認。

- 2026-12-23 DEV2公開自動化: dev2-objects統合成功後に `DEV2_PUBLISH_TOKEN` secretが設定されている場合、公開専用repoの既存 `repository_dispatch: dev2-integrated` を直接起動するステップを追加（196a083e）。secret未設定時は通知を出して既存10分間隔cronにフォールバック。トークン設定の有無・Pages配信結果は未確認。公開repoを直接変更しない。

- 2026-12-23 公開版自動追従: `viewer.html` にPages公開 `source-revision.txt` の60秒ポーリングを追加（921f301a）。ページを開いたまま新しい公開版が配信された場合、現在のクエリ（demo等）を維持して新revision付きURLへ自動遷移する。配信前の古いHTMLには遡及しない。公開の成功・実機確認は別途必要。

- 2026-12-23 ユーザーがDEV2既存マップチップの更新を許可。広域地形の各セルの高さをセル中心一定から共有格子頂点の高さ関数へ変更し、隣接セルの継ぎ目の幾何学的断絶を解消する改修（a07c80cb）。6912セルの配置済みtileId・位置・高さをplacedTilesとして記録。使用チップはtiles.jsonの登録材質ID必須（723a3564）。既存マップチップ登録の全面更新、地形写真品質テクスチャ、描画結果の実機検証は未完了。

- 2026-12-23 広域地形追加改修: 96×72の全6912セルを既存tiles.jsonの登録IDと材質IDから生成し、出力tileRegistryとplacedTilesで登録と配置を追跡（b4c23369）。隣接頂点の高さを単一格子配列から共有して座標一致を保証。手続き型256pxテクスチャの草/砂/岩ディテールを増量（1d14683f）、追加メモリ容量は変えない。統合テストに全配置と登録ID参照検査追加（255c65bb）。写真素材品質や実機でのシームレス見えは未検証。

- 2026-12-23 Run #130 (51230462490) success: GLB36/36、登録済みチップ参照6912/6912、統合9bd7f12、minify scene.bundle 775.1KB。追加で広域地形の共有高さ関数から頂点法線を算出し材質別境界でも同一法線を適用（566d08c6）、レンダラは有効な法線を保持し、旧形式は従来通りcomputeVertexNormalsへフォールバック（f94457ec）。視覚上の境界/配信は実機未確認。

- 2026-12-23 2D→3D導線改修: 2D配置スタジオを96×72、セル8pxキャンバスへ変更し、既存tiles.json登録IDを使用した広域地形を初期配置（ad2277e6）。編集データは専用キーdev2-map-draft-wide-v2に保存し、3DプレビューはsessionStorage経由で同じ編集マップを表示。3Dビューアの広域テスト専用ボタンを廃止し、96×72入力検証に変更（515b2dca）。旧32×24端末保存は上書きしない。統合・Pages配信・実機動作は未検証。

- 2026-12-23 公開/キャッシュ方針: 公開repoのscheduleを10分に戻し、既存source-revision一致時はPagesアップロード/デプロイをスキップ（900c0b2f）。更新がなければ公開しない。r21編集画面はtiles.jsonとregistry.jsonをcache:no-storeで取得し、3D画面遷移時に一意のrevisionクエリを付ける（f05ba8bf）。開いたままの3D画面は既存の60秒ポーリングで公開revision変更時のみ再読み込み。GitHub Pages HTMLのHTTPキャッシュ制御はこの変更だけでは保証できない。公開検証Run 51232501675は成功し143ファイル一致。

- 2026-12-23 3D操作改善: scene.mjsに3Dキャンバス右側のポインタードラッグで追従カメラの水平角/仰角を変更する操作を追加。左下スティックとは入力を分離し、移動ベクトルをカメラ方位に相対化。テスト剣士の正面を移動方向へ向けるため回転をπ補正（8a7f7393）。viewer/sceneの識別子とキャッシュクエリをr22へ統一（9ea38674/e1d0b511）。現時点では実機での操作・モデルの前後向き・マップチップ品質は未検証。岩の尖塔状形状と手続き型材質のリアリティは別途改善対象。

- 2026-12-23 2D階層型配置カタログ: `dev2-modules/objects/map-studio/placement-catalog.json` 新設（f24f5670）。大分類6系統（地形、自然物、建造物、室内家具、人物生物、効果環境）、小分類、既存tiles.jsonの10種の登録ID、単一/複数/線状/ASSY/自由の配置タイプ語彙を定義。2D編集画面に大分類・小分類・配置種類セレクトを追加（0e76362d）、地形では該当登録済みチップを絞り込み、オブジェクトでは登録候補を表示。既存の地形/配置処理・保存フォーマットは保持。現時点で配置種類セレクトは分類表示用であり、複数セル/線状/ASSYの新しい描画・編集操作は未実装。統合ワークフローにカタログ整合性検査と変更検出を追加（c4db661b）。公開・実機未確認。

- 2026-12-23 階層型配置実装続き: footprint.mjsにwidthCells/depthCells(1..32)と90/270度時の幅奥行入替、範囲・重複判定を実装（9a068611）。既存BUILDING_DETAILED_001の3×4マス既定サイズを維持。2D編集に幅/奥行入力と配置済み範囲の輪郭表示、JSON検証を追加（f3a5c286）。footprint.test.mjsで回転/衝突/境界/旧互換を検査（c2c12b4f）、統合CIに接続（16c47971）。線状配置・ASSY展開・配置前プレビューは未実装。公開と実機検証は別途。

- 2026-12-23 2D配置・カメラ追加: 2Dキャンバスのポインター移動で複数セル配置の占有範囲を半透明表示（配置可=緑、不可=赤、c374e967）。3Dの歩行・俯瞰カメラに「視点を正面へ」リセットを追加（0d65b6e7）、viewerのバンドルURLと表示をr23へ更新（761d301e）。地形や配置保存形式は維持。現状、線状/ASSY配置編集、GLBの複数セル実寸スケーリング、実機UIの操作検証は未完了。ユーザー指示により公開画面の最終確認は後工程でまとめて行う。

- 2026-12-23 2D→3D配置継続: 2D配置種類=線状・地形編集で始点/終点の2タップによりBresenham連結セルを既存登録チップIDで塗る（87936bf4、道路/水路を想定）。3Dコンパイラが配置widthCells/depthCells/placementTypeを引き継ぐ（be77d56a）。GLB表示時に複数セル指定の幅/奥行を実寸へ合わせる（063be096、Yは維持）。視点カメラは既存右側ドラッグと正面リセットを維持。ASSY階層展開・配置時の線幅/河床物理・品質最終確認は未完了。公開検証は最終工程に集約。

- 2026-12-23 継続バッチ: 線状地形配置に線幅1〜12セル入力を追加（9e39857d）、配置オブジェクトのplacementTypeを保存し3Dコンパイルへ渡す。視点カメラにホイールズーム距離2.8〜11m、正面リセット時の距離初期化を追加（f6b8a630）、viewerのキャッシュ識別子r24（d42c38df）。スマホのピンチズーム、ASSY構成の自動展開、線状地形の勾配補正、実機最終検証は未実装・未確認。

- 2026-12-23 連続改修r25: 3D歩行カメラを1指ドラッグ旋回/2指ピンチ距離2.8〜11mに対応、指離脱時の追跡解除（a62885db）。線状地形の道路・河川に始点終点高さの線形補間選択を追加（49308763）、幅1〜12セルは既存。viewer参照r25更新（5e2207bd）。旧DEV/STAGE/PROD/OW未変更。ASSY内部パーツの実体展開、線状の分岐・水流、Pixel端末実機試験は未完了。公開画面は最終確認に集約。

- 2026-12-23 DEV2継続: Actions 51235480105 は success（head 5e2207bd）。2D階層カタログの非地形小分類について、登録済み候補を categoryId/name の分類語と既存items IDにより絞り込み、件数を表示。登録/承認/GLBは変更しない。分類語による暫定マッピングであり、正式なオブジェクト分類IDマスタ接続、ASSY展開、実機検証は未完了。

- 2026-12-23 ASSY追加: map-studio/index.html は配置種類assemblyで参照される登録済み partDefinition の assembly.json を3D出力時に読み込み、instances の sourceModel/positionM/rotationDeg/scale を compiled.instances[].assemblyParts に変換。compile.mjs が展開メタデータを保持、scene.mjs が親GLBと子GLBを別Groupで読み込む。既存GLB・承認状態は不変。プレビュー（未コンパイルマップ）ではASSY子部品を読み込まない。親モデル内に同じ家具が含まれる場合は二重表示の可能性があるため要検証。GitHub Actions/実機は未検証。

- 2026-12-23 ASSY追補: scene.mjs の子GLBパス検証正規表現を修正（883b0321）。index.html の3Dプレビューも prepareAssembly→compileMap 経由に統一し、子部品情報を引き継ぐ。直前のActionsは統合51236600730/プレビューバンドル51236600705/REG04,05,07成功、地形回帰51236600736失敗（Terrain unit regression）。地形失敗の原因特定・修正および新コミットのActions成功確認は未完了。親GLBと子部品の二重表示は未検証。

- 2026-12-23 地形回帰失敗の原因をActions 51236600736/job 158262608421のログで特定。30件中28成功、失敗2件（テクスチャ定義・決定論的マイクロディテール）は Node.js テスト用Canvasモックに createImageData/putImageData がないことによる TypeError。terrain-regression.test.mjs の2箇所のモックにUint8ClampedArray画像データ生成・書込スタブを追加（b23df233）。本番テクスチャ生成ロジックは変更なし。新Actionsの合否確認待ち。

- 2026-12-23 地形回帰テスト Actions 51237171352 は成功（b23df233）。ASSYの親GLBに子部品ID/基底名を含むmesh名がある場合は子GLBの重複追加をスキップ（65c9ef23）。親GLBが結合済みでmesh名を保持しない場合の重複は引き続き要検証。今回の変更後のActions/スマホ表示は未確認。

- 2026-12-23 スマホ3Dビューア品質改善（ユーザー画面の観測: 上部UIが広い、簡易剣士、地面の反復、遠景の平坦さ、表示版r19）。viewer.html に幅700px以下のUI圧縮、版チェックをsceneのr25へ一致（37f05421）。scene.mjs にACES Filmic、sRGB出力、露出1.12、半球光調整、遠景FogExp2を導入（9e4935ac）。モデル差し替え、地形の反復模様抑制、バンドル/公開・実機描画確認は別途必要。旧環境変更なし。

- 2026-12-23 3D実機画面レビュー: 軍師GLB読み込み成功だがカメラが俯角過大・注視点が人物中心、地形/テクスチャ境界に継ぎ目。モデル造形は後回し、共通アクション/モーション品質優先。scene.mjs追従カメラ初期pitch .38→.12、距離4.5→3.8m、注視点を進行前方4mへ変更しビルドeye-level-20261223-r26（fd237fc6）。viewer.htmlのバンドルキャッシュキー/版照合更新（2201acc5）。継ぎ目の地形メッシュ連続性・UV・マテリアル境界の調査、アクションの実装改善、実機確認は未完了。

## 2026-12-23 DEV2公開版r21/r19固定・再発防止（実機12:33）
- ユーザー実機スクリーンショットでDEV2 r21／3D操作 terrain-pbr-normal-20261223-r19が継続。dev2-objectsのviewer.htmlはr26、dev2統合Actions 51238120055は成功だが、公開版は古い。単なるURLキャッシュ問題と断定しない。
- 統合Actions 51238120055のログでDEV2_PUBLISH_TOKEN未設定を確認。統合後の即時公開dispatchは行われず、公開リポジトリhai-gin-rpg-dev2のPublish DEV2定期実行に依存。直近確認できた公開Actionsは51232795972（2026-12-23 02:56 UTC）。公開Actionsを実行してr26反映を確認するまで公開完了扱い禁止。
- Actionsの地形回帰で古いソースバンドルを照合する誤検知を修正（f7070eb1）。統合工程はscene.mjsからscene.bundle.jsを再構築する。新テスト結果未確認。
- 同スクリーンショットで円錐状の岩の規則的反復、人工的な階段状地形、継ぎ目も観測。公開版が古いため、r26での地形品質を実機再確認してから形状生成とUV連続性を改修する。
- 次回再開順序: 公開Actions確認→公開ファイル版r26照合→スマホ実機でカメラ/地形確認→アクション/モーション改善。改修ごとに原因・ファイル・SHA・Actions・公開確認・未解決を本書に追記する。

## 2026-12-23 自動公開の必須設定・再発防止
- 症状: 2D→3D遷移でも公開r21/r19が残る。公開先のPublish DEV2を手動実行すれば更新される。原因は画面遷移でなく、dev2統合後の公開Actions起動経路。
- 原因: dev2-integrate.yml の DEV2_PUBLISH_TOKEN が未設定。旧実装はnoticeを出してexit 0し、公開未起動でも統合Actions全体を成功扱いしていた。定期scheduleは即時性・実行保証がなく代替にならない。
- 修正: dev2-integrate.yml の即時公開ステップをtoken未設定時 ::error:: + exit 1 に変更（cef46201）。dev2統合コミットは残るが公開未起動を明確に失敗表示する。トークン設定前は自動公開自体は成立しない。
- 一度だけ必要な外部設定: 開発元 yamadayoshitaka/hai-gin-rpg の Settings→Secrets and variables→Actions に DEV2_PUBLISH_TOKEN を追加。公開先 yamadayoshitaka/hai-gin-rpg-dev2 の Actions:write 権限を持つ有効なGitHubトークンを設定する。秘密値を設計書/チャット/コードに記載しない。設定後は統合成功→repository_dispatch(dev2-integrated)→公開先Publish DEV2→GitHub Pagesを検証する。
- 以後の判定: 統合Actions成功だけでは公開完了としない。公開先Actionsの新runと画面の版（r26以降）を確認する。

- 2026-12-23 自動公開トークン: ユーザーがDEV2_PUBLISH_TOKENのSecret登録完了を申告。秘密値は取得・記録しない。検証トリガーとしてdev2-modules/objects/map-studio/viewer.htmlへ非機能HTMLコメント追加（293a9167）。dev2-objectsの統合run 51241329380がqueuedになったことを確認。公開先Publish DEV2の新runは確認時点で未発生。以後runの成功/失敗・公開版r26表示まで検証する。旧run 51238983428はtoken未設定時のfail-fastにより失敗。

- 2026-12-23 自動公開検証結果（重要）: Secret登録後、dev2-objects検証コミット293a9167で統合run 51241329380実行。1回目はdispatchでHTTP403 Resource not accessible by personal access token。ユーザーがfine-grained PATのContents Read and write追加を申告したためfailed jobs再実行（attempt 2）したが、再び同一403（03:54:39 UTC）。統合・ビルド工程は成功、公開先hai-gin-rpg-dev2に新Publish DEV2 runなし。PATの実際のRepository access対象、Resource owner、Contents権限の保存・承認状態、Actions Secretに保存されたトークンの同一性をユーザー側で再点検。トークンの文字列は取得・記録しない。原因が確定するまで自動公開成功扱い禁止。

## 2026-12-23 DEV2自動公開復旧・確定記録
- 原因: 開発元Actions Secret DEV2_PUBLISH_TOKENのfine-grained PATに公開先hai-gin-rpg-dev2へのContents: Read and writeが不足。Actions: Read and writeだけではPOST /repos/.../dispatchesがHTTP403 Resource not accessible by personal access tokenとなる。ユーザーがContents: Read and writeを追加・保存。
- 検証: 開発元dev2-objects統合run 51241329380のattempt 3がsuccess。公開先hai-gin-rpg-dev2のPublish DEV2 run 51242721780がrepository_dispatch経由で自動起動しsuccess（2026-12-23 03:59:44 UTC）。手動公開不要の経路を実証。
- 再発防止: dev2-integrate.ymlのトークン未設定時fail-fast（cef46201）維持。PAT更新・失効時は対象repo/Contents write/Secret値を確認。統合成功と公開先run成功の両方を確認し、ブラウザの実表示版も検証する。秘密値は保存しない。
- 公開画面のr26表示・2D→3D遷移・カメラ・アクション・地形継ぎ目のスマホ実機確認は未完了。

## 2026-12-23 r27 カメラ注視点・マップチップ品質
- ユーザー実機r26: スワイプは可能だが目線方向にカメラが向かず、キャラが画面最下部に配置。原因: カメラの注視点がwalkerから4m前方へずれ、視点角度の下限もpitch=.12に固定。scene.mjsで注視点をwalkerの頭部高さ+1.55mへ戻し、カメラ高さ+1.65m、初期pitch=0、上下角度範囲-.35〜.9へ修正（61fad628）。
- 岩マップチップ: rockFormationMeshの規則的な尖った円錐状の輪郭を、頂点オフセット・半径/リング高さの決定論的変化を加えた9角形の不規則な岩へ改善（464d437a）。軽量単一メッシュ維持。人物GLB変更なし。
- viewer.htmlをr27表示・r27バンドル参照に更新。テクスチャの反復・地形境界の継ぎ目・自然物の品質10倍という目標は継続課題。今回の変更後のActions・自動公開・スマホ実機確認は未完了。

## 2026-12-23 r28 目線視点の機能不足修正
- 実機r27（13:15）でr27公開反映は確認できたが、カメラは人物背後のまま。原因: 旧修正は三人称カメラのpitch/注視点のみ変更し、人物の目の位置にカメラを移すモードが存在しなかった。見た目が変わらないのはキャッシュ問題ではない。
- scene.mjsに目線視点/三人称切替ボタン追加。目線視点ではカメラをwalkerの頭部高さ1.65mへ移動、followYaw/followPitch方向を注視、人物メッシュを非表示にして顔/頭部による遮蔽を防ぐ。三人称復帰時は人物表示を戻す。俯瞰に戻る際にモードを初期化（4773a18f）。viewer.htmlをr28・バンドル版eye-toggle-20261223-r28へ更新。
- 制限: 頭部高さは仮の1.65mで人物GLBの実際の眼位置の採寸・ボーン追従は未接続。地形品質10倍、岩反復、アクション/モーション改善は未完了。Actionsと公開後の実機確認は未実施。

## 2026-12-23 r29 岩チップ連結・勾配地形への切替
- 要求: 円錐状の岩を並べる方式を廃止し、複数マップチップの勾配を連結して大きな岩・岩盤を構成。2Dを編集単位とし3Dを連続メッシュ化する。
- terrain.mjs: smoothTerrainCellMeshを4x4分割の地形メッシュに変更。隣接岩チップから決定論的な高さ寄与を算出するrockTerrainRiseを追加し、同じワールド座標で共有辺を評価。元の四隅高さを補間し岩盤隆起を加算。SHA 5bda6000。
- compile.mjs: rockFormationMesh由来の円錐岩重畳生成を削除し、岩チップを連続地形メッシュに統合。SHA 56092ec7。
- scene.mjs ビルドID graded-rock-20261223-r29（bbf9f243）、viewer.html r29（f5cbcc4c）。既存人物GLB・旧環境変更なし。
- 制約/未解決: cliff/steps/waterは従来の非連続地形扱い。歩行衝突用groundAtは新しい岩盤隆起に未追従のため岩盤で足元のずれが起こり得る。岩盤表面の材質ブレンド・LOD・遠景・スマホ実機テスト・公開確認未完了。実機で地形と歩行を確認し、次は衝突高さを共有関数へ統合する。

- 2026-12-23 r29 Actions失敗の原因と修正: 地形回帰run 51245620809でテスト16/28/29が失敗。旧テスト16は廃止したrock-detail円錐メッシュ(63 indices)を期待。テスト28/29は通常草地の4頂点/三角形補間を期待していたが全タイル4x4細分化で破壊。terrain.mjsで通常地形は旧4頂点構造に戻し岩チップだけ細分化（74fa932c）。terrain-regression.test.mjsの旧円錐岩テストを連続岩盤・決定論性・オーバーレイ不在の検証に置換（c18334aa）。新runの結果は未確認。岩の視覚的隆起と歩行用groundAtの整合は引き続き未解決。

## 2026-12-23 r30 実機スクリーンショットによる地形破綻修正
- r29実機: 岩盤が空中に浮き裏面露出、剣士が地面に埋没。原因: compile.mjsがwalkCellsから元のtile IDを落とし、scene.mjsがshape:walkableだけで復元したため岩盤判定が失われた。岩盤隆起をwalk.mjsのgroundAtに反映していなかった。周辺通常チップを4頂点に戻したため岩盤の細分化境界と不一致。
- compile.mjs: walkCellsへ元のtile IDを保存（34d84c21）。scene.mjs: 元IDで復元、r30ビルド（86ca1243）。walk.mjs: rockTerrainRiseを共有し岩および隣接地形の接地高さを同期（9a2d3304、554e2830）。terrain.mjs: 岩から3セル以内の地形も細分化して境界頂点を共有（c0bd216c）。viewer.html r30（549cae17）。
- 未解決: 岩とcliff/steps/waterの非連続境界、近接岩がある通常地形での三角形補間とbilinear補間の微差、衝突と重力の実機検証、岩の見た目品質。公開Actionsの成功を確認するまで完了扱い禁止。既存GLB・旧環境は変更なし。

## 2026-12-23 r31 カメラ修正
- 原因: r30まで三人称カメラは固定目線高1.65mで、地形とカメラの間の遮蔽判定がなく、岩盤を貫通する。モデル差替え時も目線高が固定。
- scene.mjs: avatarEyeHeightで選択モデルのバウンディングボックス高さから目線位置を算出。三人称は目線フォーカスを維持し、Raycasterでカメラとの間の地形遮蔽を検出して手前へ寄せる。一人称も同じ目線高を使用。ビルド camera-collision-20261223-r31。SHA 2589f94c。
- viewer.html: r31ラベルとビルドIDに更新。SHA fec251f9。
- 注意: cameraMeshesは初期sceneのメッシュから収集。動的追加された建物/人物や近接面でのレイ判定、カメラの滑らかさ、実機検証は未完了。既存GLB・旧環境変更なし。公開Actions確認待ち。

- 2026-12-23 r31公開遅延の確認: source dev2-objects r31 integration run 51246730965 success、terrain regression 51246731109 success。しかし公開先 Publish DEV2 run 51246885726 pending、51246808866 cancelled、51246656679 cancelled、51246545752 in_progress（確認時）。端末r30表示は公開ジョブの重複・待機と整合。ソース側成功を公開成功と誤認しない。r30実機で岩埋没継続、衝突/メッシュ一致は未検証。公開完了後にr31を再確認し、継続時は接地高さを描画三角形に厳密一致させる。

## 2026-12-23 r32 カメラ回転操作
- r31実機画像では三人称背後視点を確認。ユーザーからカメラ回転の改善要求。右側ドラッグのYaw感度0.006→0.009、Pitch感度0.004→0.006、Pitch範囲-0.35..0.9→-0.85..1.15へ変更。右側に↑↓←→の独立カメラ回転ボタンを追加し、ジョイスティックと分離。scene.mjs SHA 83e85c89、viewer.html r32 SHA 90edcec5。ビルドcamera-orbit-20261223-r32。地形と人物の実機衝突、UI重なり、公開検証は未完了。旧環境変更なし。

## 2026-12-23 r33 後ろ向き時カメラが回転しない問題
- r32は手動スワイプ感度と回転ボタンのみ変更し、キャラ旋回とfollowYawが独立したままだった。実機でキャラが後ろ向いてもカメラが追従しない原因。
- scene.mjs: 移動後のdx,dzからdesiredYaw=atan2(-dx,-dz)を算出。現在followYawとの差を[-pi,pi]に正規化し、時間ベースの補間(5/s)でキャラクター後方へカメラを追従。手動スワイプは引き続き可能だが移動中は自動追従が優先される。SHA 12e1a903。viewer.html r33 SHA 31192dc9。ビルド heading-follow-20261223-r33。
- 未検証: 移動中手動カメラとの競合、後退時に背面へ回り込む挙動、実機公開、地形埋没。今後は入力の移動方向と身体の向きの区別が必要。旧環境変更なし。

## 2026-12-23 r34 岩・草マップチップ境界の四角形解消
- 原因: 高さを連続化しても、compile.mjsがセル単位で岩・草材質を割り当て、境界が格子状の直線に見える。
- compile.mjs: 岩/草/土の境界付近は細分化済み地形三角形ごとにワールド座標で材質を選択。正弦波による決定論的な境界ワープで直線状の切替を崩す。境界から遠い通常地形は従来の頂点/インデックス配置を維持して既存衝突テストに配慮。コミット 0cd9fc05、03725741。
- scene.mjsビルドterrain-seams-20261223-r34（654d0844）、viewer.html r34（a06c306b）。旧環境・GLB変更なし。
- 限界: これは三角形単位の境界形状分割であり、ピクセル単位の草土岩テクスチャ混合ではない。近接時は細かい三角形境界が残る可能性。岩と崖/水/階段の境界やLOD、歩行判定、実機公開は未検証。次はシェーダーで材質を重み付け混合する。

## 2026-12-23 r35 キャラクター向きに同期する背後カメラ
- ユーザー明示仕様: キャラが右向きなら右方向が画面の前、後ろ向きなら後ろ方向が画面の前。画面に十字キーは不要。r32の十字キーは誤実装。
- scene.mjs: cameraRotateの4方向ボタンを完全削除。移動方向から身体のheadingを算出し、カメラ後方Yawをatan2(-dx,-dz)に追従させる補間速度を5/s→12/sへ変更。視点リセットはheading+PIに一致させる。コミット4e163607、662b7157。viewer.html r35（89092586）。ビルドbody-facing-camera-20261223-r35。
- 未検証: 旋回中の追従遅延、後退/横移動と身体向きの仕様分離、手動スワイプ競合、公開と実機。旧環境変更なし。

## 2026-12-23 r36 カメラ自動追従で移動方向が反転する問題
- r35実機: 人物GLB表示成功、カメラ追従中に意図と逆方向へ移動。原因: moveWalkerの入力変換に毎フレームfollowYawを使い、移動→カメラ旋回→移動座標回転の正帰還が発生。特にスティック下入力で方向が反転。
- scene.mjs: スティックpointerdown時のfollowYawをstickMoveYawとして保存。ドラッグ継続中の移動ベクトル変換には固定stickMoveYawを使用し、カメラ自動旋回と入力座標系を分離。pointerupで次ジェスチャから新方向を採用。SHA e56e933f。viewer.html r36 SHA a404c34f。ビルドstick-heading-lock-20261223-r36。
- 未解決: キャラモデルの正面軸（GLB）とheading+PIの整合、手動カメラ回転中の操作仕様、実機検証・公開待ち。旧環境変更なし。

## 2026-12-23 r37 上下スティック時の身体向き逆転
- 実機画像はr35表示でr36未反映。根本原因: movementHeading(dx,dz)=atan2(dx,dz)に対し、scene.mjsでswordsman.rotation.y=heading+PIと180度反転を加えていた。カメラのdesiredYaw=atan2(-dx,-dz)とは別に身体が逆方向を向く。
- scene.mjs: swordsman.rotation.y=headingへ変更し、入力方向と身体正面を一致させる。SHA a3a120c0。viewer.html r37 SHA 3549ec0b。ビルド facing-axis-20261223-r37。
- 注意: 既存簡易剣士と外部GLBの正面軸が同じとは限らず、個別モデルの軸補正が必要になる場合がある。r37公開/実機検証は未完了。旧環境変更なし。

## 2026-12-23 r38 マップチップのリアル化・スマホ軽量化
- 要望: マップチップをさらにリアルに、ただしAndroidスマホで軽量に。10倍は定量的な達成値ではなく品質目標。現時点で10倍達成とは判定しない。
- scene.mjs: 地形材質をID/マテリアルごとに共有キャッシュしてマテリアル生成とGPU状態切替を削減。地表面はFrontSide、壁・崖など必要な面のみDoubleSide。ワールド座標連続UVを維持し、法線傾斜と低周波ワールド座標ノイズで頂点カラーを生成、法線マップと併用して地形の陰影と繰り返し感を改善。SHA 7a58b6c4。
- terrain-textures.mjs: 共有256x256岩テクスチャに細かい風化層・亀裂、草に微細な色ムラを追加。実行時一度だけ生成、外部有料素材なし。SHA 33b69785。
- viewer.html: r38 terrain-detail-20261223-r38。SHA 8ad4596e。
- 注意: 既存岩草境界の三角形分割は残存し、ピクセル単位の材質ブレンドやLOD統合、GPUフレーム時間の実測は未実施。FrontSide化による地形裏面消失は仕様だが、地形三角形の巻き方向が逆なら非表示になるリスクあり。Actions・実機検証待ち。旧DEV/STAGE/PROD/OW・既存GLB変更なし。


## 2026-12-23 DEV2 ChatGPT生成地形アトラス導入準備
- 原因: r38実機画像で水際と草地の境界が四角く、反復模様・静止した水面が目立つ。テクスチャ変更だけでは地形メッシュの矩形境界は解消しない。
- 生成: ChatGPT画像生成で草・土・岩・砂・雪・礫など4x4計16素材の候補アトラスを作成。候補WebP16枚とmanifest.jsonは会話内ZIPとして作成済み。GitHubにはバイナリ未登録。
- 実装: dev2-modules/objects/map-tiles/build_terrain_atlas.py (SHA 3475c4f) を追加。4x4画像を16分割し512px WebPと安定IDのmanifestを出力する前処理。README (SHA e62cdb9) 追加。
- 検証: GitHub書込み成功。バッチのGitHub Actions実行、画面接続、実機FPS・シーム確認は未実施。画像エッジブレンドは品質検証が必要で完全なシームレス保証はない。
- 残課題: 生成画像のリポジトリ登録、バッチ実行、既存terrain-textures.mjs/terrain.mjs/compile.mjsへの材質参照接続、隣接セル頂点整合、地形境界のマテリアルブレンド、水際の不規則形状、水/草のシェーダーアニメーション、回帰テスト、dev2統合・公開確認。
- 変更禁止: 旧DEV/STAGE/PROD/OW、既存GLB。公開前にr38表示のままなのは想定どおり。

- 2026-12-23 追加改修: アトラスの中央オフセット継ぎ目処理を修正（build_terrain_atlas.py、SHA ea60ba63）。scene.mjsの共有water/waterfall CanvasTextureにUVオフセットによる流れを追加、24Hzで更新し個別セル再生成を避ける（SHA d544130f）。静止水面改善の第一段階。未実行のため表示品質・FPS・水際形状の改善は未確認。画像素材は依然GitHub未登録、r38の画面版数も未更新。水際メッシュ形状、草木風、アトラス読込接続は未完了。

- r39公開接続: scene.mjsのMAP_VIEWER_BUILD_IDをwater-motion-20261223-r39に更新（SHA 9b90e977）。viewer.htmlの表示ラベルとscene.bundle.jsのキャッシュ回避識別子を同版へ更新（SHA dfcf2fc5）。dev2-integrate.ymlはpush時にscene.mjsからesbuildでバンドルを再生成し、dev2へ統合後に公開先へrepository_dispatchする既存設計。コミット直後のSHA指定Actions検索では実行0件であり、統合・公開成功を未確認とする。地形アトラス本番登録、草の動き、水際の四角いメッシュ修正は未完了。

- 2026-12-23 ブランチ棚卸し: dev2は統合先であり削除禁止。dev2-objectsほかdev2-world/buildings/characters/battle/motion/audio/ui/game/pipelineは独立開発ブランチ。3日前の旧DEV2資産の削除対象は未特定であり無削除。ChatGPT生成16素材と既存材質の候補対応をmap-tiles/material-map.jsonに登録（SHA 5d120401）。画像バイナリ・実際のビューア材質差替は未実施。
- r39検証: viewer更新SHA dfcf2fc5のpushに対するDEV2 terrain regression run 51253986121はsuccess。DEV2 isolated module integration run 51253986249は照会時in_progress。公開先の成功・r39実機表示は未確認。

- 2026-12-23 地形コンパイル高速化: compile.mjsの岩近傍判定で各タイルごとにmap.cells.someを全走査していたO(N²)相当処理を、岩セル周囲2セルのUint8Array近傍マスクを一度構築してO(1)照会する方式へ変更（SHA c2f4c455）。同じ近傍条件を維持。地形生成時のCPU負荷軽減が目的。回帰テスト・実機FPSは未確認。r39統合run 51253986249はsuccess、terrain regression run 51253986121もsuccess（いずれも今回の高速化前）。

- 2026-12-23 追加高速化: smoothTerrainCellMeshが岩から3セル以内かどうかを各セルでmap.cells.some全走査していたため、compile.mjsで半径3セルのrockNearby3 Uint8Arrayを事前計算して渡す方式へ変更。terrain.mjsは引数省略時に旧判定を維持し既存呼び出しと互換（SHA ed951d86）、compile.mjs接続（SHA c6f125a2）。半径2セルの材質遷移マスクも維持。前回の半径2セル高速化はterrain regression run 51254791662 success、integrate run 51254791434 success。今回変更後のテスト・統合・実機FPSは未確認。旧環境・GLB変更なし。

- 2026-12-23 近傍最適化の回帰試験追加: terrain.test.mjsで9x7地形の岩1セルと全セルについて、旧全走査と新Uint8Arrayマスクの頂点・インデックス完全一致をassertするテストを追加（SHA b6505a1a）。最適化前の地形回帰テスト成功と区別し、追加試験のActions実行結果は未確認。直前の半径3セル変更に対するrun 51255116716は照会時in_progress、統合run 51255115697はpending。旧DEV/STAGE/PROD/OWは変更なし。

## 2026-12-23 r40 地形WebP候補の承認制ビューア接続
- 既存生成画像の本番バイナリ未登録という制約を維持し、承認済みのWebPのみ遅延読込するterrain-candidate-loader.mjsを追加（SHA 01e1f43e、manifest構造に合わせた修正804db3d5）。相対参照はobjects/map-tiles/generated/。manifest.jsonのtiles[].material/texture/approved===trueを使用。未承認、欠落、ロード失敗は従来の共有procedural textureへフォールバック。ファイル名は英数字・アンダースコア・ハイフンのwebp限定。
- scene.mjsで初回描画を待たず非同期読込、既存terrainMaterialCacheの共有マテリアルを差替、dispose後ロード完了時はGPU textureを破棄（SHA 02f4a82d）。sceneビルドr40（de3edf89）、viewer表示とキャッシュキーr40（9354abfc）。
- dev2-integrate.ymlのpush対象にmap-tiles/**と候補ローダーを追加（SHA d61d9df5）。ローダーの未承認スキップ・不正ファイル名拒否・欠落フォールバック試験追加（SHA 99a5edc0）、統合前に実行するよう設定（SHA 72fd8f1f）。
- 重要: 画像16枚のWebPはまだGitHubへバイナリ登録されていない。manifestの承認フラグもfalseのため、現時点でリアル素材への置換は発生しない。承認・画像登録なしで表示品質改善済みと判断しない。r40のActions、公開先、実機表示は未確認。旧DEV/STAGE/PROD/OW・既存GLB変更なし。

- 2026-12-23 r40素材生成安全性修正: build_terrain_atlas.pyのmanifest.tilesにapproved:falseを明示（SHA abdf0572）。16素材の分割・WebP出力・全素材未承認を合成画像で検査するtest_terrain_atlas.py追加（SHA b92eab14）。dev2-integrate.ymlへPillow導入とPython回帰試験を追加（SHA 46346750）。実素材画像バイナリはGitHub未登録、実素材への切替は未実施。前回の岩近傍最適化回帰run 51255190190と統合run 51255190038はsuccess。今回の素材生成テストと統合は結果未確認。残: 画像実体登録、材質の承認、四角い水際形状修正、草の風アニメ、Android実機FPS計測。

- 2026-12-23 r40ローダー不具合修正: terrain-candidate-loader.mjsのWebPファイル名正規表現が過剰エスケープで通常のgrass.webpを拒否していたため、英数字・ハイフン・アンダースコア+.webpの明示パターンに修正（SHA cb50acea）。非同期材質ロード完了後にdirty=trueとして描画更新を要求（scene.mjs SHA 59666b5e）。承認済み画像未登録のため実WebP切替の実動作未確認。前回atlas回帰試験を含む統合run 51256113680は照会時pending。旧環境変更なし。

## 2026-12-23 川の重ね描画・30秒ロード許容
- ユーザー仕様: マップチップ重複可、スマホ最適化優先、ロード30秒許容、川は周囲より低い川底に水が流れる構成。
- terrain.mjsにriverLayerMeshes追加（SHA 718771ba）。川セルを6x6の低い土の川底（waterHeight-0.10m）と水面（waterHeight+0.015m）に分離。水以外の隣接セル側のみ水面端を約14%内側へ曲げて四角い水際を緩和。水セル同士は共有境界を保持し、面を連続させる。compile.mjsに重ね描画接続（SHA 12481411）。地面と水面は既存の共有マテリアルでバッチ化しGLB追加なし。
- terrain.test.mjsに川底/水面の上下関係、水際内寄せ、コンパイル後の土/水材質存在確認を追加（SHA bd7313ae）。この変更後のActions・実機表示は未確認。30秒ロード許容は要求仕様として記録した段階で、実際の30秒ロード待機制御は未実装。既存の境界壁や滝と接続した際の見え方も要検証。
- r40のWebP読込修正SHA cb50aceaの地形回帰run 51256232917 success、DEV2統合run 51256232933 success。ユーザー申告の別失敗は未特定。旧DEV/STAGE/PROD/OWと既存GLBは変更なし。

- 2026-12-23 川の隣接接続回帰テスト追加（SHA e2f31ae1）: 横に連続する水セルの共有境界についてx座標・高さ・zサンプリングが一致することを検査。テスト結果は未確認。川重ね描画に対するterrain regression run 51256493811はsuccess、integrate run 51256493714は照会時queued。
- マップ改修残工程概算8区分: (1)川・岸辺・高低差の接続、(2)流速/方向/滝、(3)16画像本体登録と承認、(4)草木/風/水面、(5)地形/崖/岩の継ぎ目、(6)30秒ロード、(7)Android LOD/描画負荷、(8)統合公開実機総合検証。区分は概算で細分化により増減あり。旧環境変更なし。

- 2026-12-23 川の流下方向データ: terrain.mjsにriverFlowAt(map,x,z)追加（SHA f90bb18e）。隣接する水セルで最も低い方向へdx/dzと落差由来のspeedを返し、同高・孤立池は速度0。純データ計算で描画負荷増なし。terrain.test.mjsで流下方向、急勾配の速度増加、停滞水、非水セルを検証（SHA 4e24fc89）。描画アニメーションへの流向接続は未実装。直前の川隣接接続テストrun 51256598783はsuccess、統合run 51256598778は照会時in_progress。新変更のActionsは未確認。残り8工程のうち工程2のデータ基盤のみ進捗。

## 2026-12-23 r41 川の流下方向をGPU水面UVへ接続
- compile.mjs: riverFlowAtの下流ベクトルをセルごとに集計しcompiled.waterFlowとして出力（SHA 76ce3891）。共有waterテクスチャ1枚のまま、追加ドローコールなし。
- scene.mjs: 24HzのUV更新を固定斜め移動からcompiled.waterFlowに変更。流れなしの場合は水面を動かさない（SHA 2158419e）。viewer.htmlのキャッシュバージョンr41更新（SHA 8666eadf）。
- terrain.test.mjs: 下降方向と平坦な池の停止を検証（SHA 1819ee1a）。制約: 領域全体で支配的な流向1つのため、川が曲がる場所の局所方向は未対応。現状の16画像本体未登録、30秒ロード待機未実装、実機未確認。Actions結果も未確認。旧環境変更なし。

- 2026-12-23 r41川描画軽量化: terrain.mjsのriverLayerMeshesで川底と水面の各セル分割を6x6から3x3へ変更（SHA 5ffa36d4）。各レイヤー72→18三角形、2層合計144→36三角形/セル（75%削減）。水際の凹凸・共有境界・水位差の処理は保持。terrain.test.mjsの水面・川底トポロジーと共有境界テストを3x3へ更新（SHA 3e75b42b、a3562850）。低速端末のFPS実測と岸辺画質は未検証。r41川UVアニメテストrun 51256828622は照会時in_progress、統合run 51256828595はqueued。旧環境変更なし。

- 2026-12-23 川メッシュ頂点共有最適化: compile.mjsでriverLayerMeshesの水面/川底を三角形ごとに頂点複製するaddTriangle経路から、16共有頂点/54インデックス/レイヤーの直接結合へ変更（SHA 72bec1e2）。3x3各レイヤー54頂点→16頂点で頂点属性約70.4%削減、三角形数と外形は不変。terrain.test.mjsに単一川セルの水・土各16頂点、54インデックス、32UV回帰テスト追加（SHA a32fbb44）。実機FPSと今回のActionsは未確認。前回の地形回帰run 51256934321、統合run 51256934323は照会時in_progress。旧環境変更なし。

- 2026-12-23 川の段差亀裂対策: terrain.mjs riverLayerMeshesで水セルの高さを隣接水セルの高さと辺方向の重みにより補間し、落差のある隣接セルで水面・川底が共有境界を持つよう変更（SHA 69f4cb40）。terrain.test.mjsに2m落差の隣接水セルの共有辺高さ一致と流下勾配の検査を追加（SHA 9b555252）。現状は2セル間の辺接続を検証するもので、複数の水セルが交差する四隅の完全連続性・滝の接続・実機描画は未検証。直前のActions run 51257056910/51257056747は照会時in_progress。今回のActions結果は未確認。旧環境変更なし。

- 2026-12-23 川の4方向合流部: 前回の2セル辺補間では4セル交点で高さが不一致となる可能性があったため、riverLayerMeshesの高さ補間を格子頂点ごとの水セル平均高度（共有コーナー）から双一次補間する方式へ変更（SHA ab15fe2f）。4方向で高さ4/1/2/0mの交点一致テスト追加（SHA e2351051）。共有コーナー値を各頂点ではなく各セル1回のみ計算する最適化（SHA 0706f909）。水際の水平位置は従来の揺らぎを維持しており、異なる岸辺形状の隣接セル間で水平継ぎ目が残る可能性、滝の接続、実機表示は未検証。今回のActions結果も未確認。旧環境変更なし。

- 2026-12-23 川岸の水平継ぎ目対策: terrain.mjsで共有する水セル辺の岸辺オフセットをグローバル格子座標に基づく共通プロファイルに統一（SHA bbca53ad）。隣接セルの岸辺構成が非対称でも水面境界の横方向位置を一致させる。terrain.test.mjsに非対称川岸の共有辺水平座標一致テスト追加（SHA 93791e6a）。前回の4方向合流高さ回帰run 51257319015はsuccess、統合run 51257319136は照会時in_progress。今回のActions・実機表示は未確認。残る課題: 河岸の地形との接続、局所流向、16画像本体、30秒ロード、スマホFPS、公開確認。旧環境変更なし。

- 2026-12-23 川底と岸辺の斜面接続: terrain.mjsで水セルの土の川底を隣接する乾いた陸地の高度へ向かって4乗減衰で持ち上げる処理を追加（SHA 1a378228）。川中央は従来の低い川底を維持し、岸辺に土が露出する。河岸高さはセル単位で事前計算して頂点ループ内の隣接探索を削減（SHA 0738b7ad）。terrain.test.mjsに南北方向の非対称岸辺テスト（SHA b81d7914）、川岸の土が中央より高いことの検査（SHA c7749fb8）。注意: 乾燥地との境界の完全な同一座標接続・交差岸辺の見た目は未検証。前回の非対称岸辺回帰run 51257519987 success、統合run 51257519958照会時pending。今回のActions・公開・実機FPSは未確認。旧環境変更なし。

- 2026-12-23 任意WebP素材ロードの上限時間: terrain-candidate-loader.mjsで承認済み候補素材のmanifest取得・解析・テクスチャ取得を共通30秒締切で制限し、失敗/未到達時は既存手続き生成素材へフォールバックするよう改修（SHA ce4e6fa1、1da14181）。30秒は候補素材ロードのみの上限であり、3Dビューア全体の起動30秒保証ではない。terrain-candidate-loader.test.mjsに応答しないfetchを15msで打ち切るテストを追加（SHA 47bbe758）。前回川岸改修の地形回帰run 51257711891 success、統合run 51257711892は照会時pending。今回のActions/公開/実機は未確認。16種類の画像実体は未登録、承認フラグのない素材は表示しない。旧環境変更なし。

- 2026-12-23 滝アニメとビューア版更新: scene.mjsで河川のUV流向と滝の縦方向UVスクロールを分離し、川の平均流向がゼロでも滝は独立して流れるよう変更（SHA 3c5d338a）。viewer.htmlをr42に更新しscene.bundle.jsのクエリとビルドIDを揃えた（SHA 37f936d1）。前回候補素材30秒制限のActions run 51257896415は照会時in_progress、統合run 51257896237 pending。今回のActions/統合/公開/実機確認は未了。旧環境変更なし。

- 2026-12-23 承認WebP水面アニメ接続: scene.mjsで候補テクスチャが非同期でmaterial.mapへ置換された際、水面・滝のGPU UVアニメ対象配列にも新テクスチャを登録するよう改修（SHA 211e8f13）。従来は手続き生成の旧textureだけをアニメーションしており、承認済み画像に置換すると動きが失われる不具合を防ぐ。viewer.htmlのビルドID/キャッシュをr43へ更新（SHA 30c34292）。前回r42地形回帰run 51258001603 success、統合run 51258001616は照会時in_progress。今回のActions・公開・実機は未確認。WebP画像本体は未登録、承認フラグのある候補だけを利用する。旧環境変更なし。

- 2026-12-23 WebPロード遅延時のGPUリソース解放: terrain-candidate-loader.mjsの共通30秒タイムアウト後にTextureLoaderが遅れて完了した場合、返却テクスチャをdisposeしてGPU/メモリの不要保持を防止（SHA a229a50c）。terrain-candidate-loader.test.mjsに遅延完了の疑似TextureLoaderを用いたdispose回数検証を追加（SHA 268a9942）。前回r43地形回帰run 51258099045 success、統合run 51258099025は照会時in_progress。今回のActions・実機は未確認。生成16画像のGitHub本体登録と承認は未了。旧環境変更なし。

- 2026-12-23 16種アトラス画像の候補登録導線: .github/workflows/dev2-terrain-atlas-import.ymlを新設（SHA 74f28413）。dev2-objectsブランチからworkflow_dispatchで直接HTTPS画像URL（任意SHA256）を受け、15MB以下・画像寸法256〜8192px・ほぼ正方形を検証し、既存build_terrain_atlas.pyで256px/品質78の16種類WebPとmanifestを生成。すべてapproved:falseとしてdev2-objectsにコミットし、既存test_terrain_atlas.pyを実行する。旧DEV/STAGE/PROD/旧OWは変更しない。URLを指定した実行、画像本体の登録、承認、実機検証は未実施。チャット内のローカル生成画像はこのGitHub workflowへ直接転送されないため、公開HTTPSの画像URLが別途必要。前回のテクスチャ解放改修の地形回帰run 51258212590 success、統合run 51258212609は照会時in_progress。

- 2026-12-23 16種アトラス登録バッチの安全性・素材品質チェック追加: .github/workflows/dev2-terrain-atlas-import.ymlでHTTPS URLのDNS解決先がすべてグローバルIPであることを確認し、ループバック・プライベート・リンクローカルへのアクセスを拒否（SHA 19ad9d93）。test_terrain_atlas.pyで16種WebPの画像形式・対向辺中央の色差を検査（SHA c392b946）。手元の既存生成アトラスPNGと16種WebP候補は確認できたがGitHubに直接転送できる公開URLまたはバイナリアップロード経路が未確立のため、実素材の登録は未実施。今回のActions/公開/実機確認は未了。旧環境変更なし。

- 2026-12-23 候補テクスチャローダの同期例外対策: terrain-candidate-loader.mjsでfetch/response.json/TextureLoader.loadAsyncの呼出しをPromiseマイクロタスクでラップし、同期throw時も従来のprocedural fallbackへ復帰（SHA 4167245d）。以前のcatch(()=>null)によりタイムアウト後に完了したTextureLoaderの結果をdisposeできない可能性も修正。terrain-candidate-loader.test.mjsに同期fetch失敗・同期TextureLoader失敗の回帰テスト追加（SHA d7decb3c）。前回アトラス検証改修のDEV2統合run 51258510762 success。今回のActions/公開/実機は未確認。16種類WebPの実素材はローカルに存在するがGitHubへのバイナリ転送は未実施。旧環境変更なし。


### 2026-12-23 DEV2 terrain atlas outer-edge continuity
- Scope: `dev2-objects` only; no legacy branch changes, no GLB regeneration.
- Cause: periodic offset plus center crossfade did not guarantee equality of opposite outermost texels, leaving visible repeating material seams.
- Changed: `dev2-modules/objects/map-tiles/build_terrain_atlas.py` adds symmetric edge blending along both axes before WebP encoding.
- Implementation commit: `ef93d481a7df61de87dd4028090537358348015d`.
- Verification: code committed; atlas generation/Actions regression and Pixel device visual verification not yet run. Lossy WebP can retain small pixel deviations.
- Publication: not verified; original 4x4 source atlas is still needed to generate the 16 real material candidates.
- Remaining: import source atlas, run generation and regression, connect material manifest to 3D viewer, validate water/shore geometry and mobile performance.

### 2026-12-23 DEV2 candidate terrain material safety
- Change: candidate manifest texture filenames are filtered for safe local `.webp` basenames before constructing material lookup; approved-only and procedural fallback behavior retained.
- Code commit: `4faf3941eb1a75606630516baaeabdfef40d692d`.
- Status: committed, Actions regression and public deployment not yet verified.
- Remaining: source 4x4 atlas unavailable in repository; generate 16 candidates, approve only after review, verify material connection and Pixel FPS.

### 2026-12-23 DEV2 atlas generator input guards
- Root cause: direct CLI invocation bypassed workflow-only dimension validation and could crop invalid 4x4 sources or write nonsensical output settings.
- Changes: `dev2-modules/objects/map-tiles/build_terrain_atlas.py` validates even tile size >=32, WebP quality 1..100, nonnegative border, and minimum 4x4 source size before creating the output directory. Removed unused Pillow ImageFilter import.
- Regression: `dev2-modules/objects/map-tiles/test_terrain_atlas.py` adds invalid tile size, quality, and border cases, requiring no output directory on rejection.
- Commits: implementation `6f51d841ec46d1566cbff51c031618953080aac1`; tests `663585244773d9f1c6aa779a36bdc5c4d4102b3d`.
- Verification: commits written; GitHub Actions run and actual 16-image generation not yet confirmed. No GLB regeneration or old branch edits.
- Publication: pending source atlas, candidate generation, approval, viewer integration, Pixel performance and visual QA.

### 2026-12-23 DEV2 16-variant candidate material loading
- Issue: candidate loader only exposed five base materials, so the 16-tile atlas could not be selected by its distinct material names.
- Change: `dev2-modules/objects/map-studio/terrain-candidate-loader.mjs` exports `ATLAS_VARIANTS` and exposes approved atlas materials as `atlas:<material>` keys while preserving five legacy base aliases and procedural fallback. Texture loads are deduplicated by filename to avoid duplicate GPU memory allocations.
- Tests: `dev2-modules/objects/map-studio/terrain-candidate-loader.test.mjs` asserts shared texture identity and one network load for base/atlas aliases.
- Code commits: `1ee577845de5bd21d45322a162ef0d7ac743af14`, `37c7c5c4742ba237a7ee62fb25c2a8c8dba26141`; test commit `daa0952dc588c75fe271da4ae7b829c96be5fa3f`.
- Verification: commits saved; CI run and visual verification not yet performed. Atlas candidates still require source image, generation, explicit approval, and material selection in the viewer. No GLB or old-branch modifications.

### 2026-12-23 DEV2 atlas shared-texture lifecycle and bundle caveat
- Change: `dev2-modules/objects/map-studio/scene.mjs` disposes unique candidate texture objects via `Set` when loading completes after scene disposal and on normal scene disposal; avoids double disposal after the 16-variant loader introduced aliases.
- Implementation commit: `0d52d2b87e00441d1ead35ae32765360f756d70b`.
- Critical deployment dependency: `viewer.html` imports `scene.bundle.js?v=terrain-loading-20261223-r43`, not `scene.mjs` directly. Changes to source modules require rebuilding and committing `scene.bundle.js` before they affect the published viewer. No bundle rebuild or CI execution was performed in this change.
- Status: source-only change; not yet tested or published. No approval of candidate textures, no GLB regeneration, no changes to old branches.

### 2026-12-23 DEV2 r43 showcase river grade and animation correction
- User report/screenshot: showcase river appears static and lacks a carved downstream channel.
- Root cause: `demo-map.mjs` generated the river from the same uncarved terrain elevation as neighboring cells and returned no `waterFlow`; scene water UV animation therefore defaulted to `{dx:0,dz:0}`.
- Change: carve a smooth river channel in `heightAt`, add a mild downstream elevation gradient, place the river surface above its channel, and return a nonzero downstream `waterFlow` to the existing shared GPU water UV animator.
- Code commit: `3a811ce1cd12af203f811c5517f5750e3458068d`; regression tests `1632b5347ef3bbb52f453c11fa4003d3926653a8`, fixture isolation `609fa2c22d93236ef9ac626d029ba7ffc829b014`.
- Scope: DEV2 showcase map only. Registered editable maps retain their own terrain generation and river flow logic; no old branch or GLB changed.
- Validation: source and test committed; Actions result, integration/publication and visual flow on Android not yet confirmed. Remaining: verify UV movement visually and adjust local river banks, foam, waterfalls, texture realism.

### 2026-12-23 DEV2 river visual motion tuning
- User report: river looked static on r43 Android viewer. Root causes: showcase lacked flow vector (fixed in `3a811ce1`), and shared UV scroll speed `.025` repeats/sec per flow unit was visually subtle.
- Change: `dev2-modules/objects/map-studio/scene.mjs` increases water UV flow scalar from `.025` to `.12` and waterfall scalar from `.045` to `.18` while preserving 24Hz accumulator and shared GPU texture architecture.
- Code SHA: `0583604ab6e9b65cb8b2ec2f07e5ba541b0d1c62`.
- Validation: previous showcase river slope regression run `51259891092` succeeded before this speed adjustment. New code not yet verified by Actions or Android visual QA. Integration rebuilds `scene.bundle.js` from `scene.mjs`; publication must be checked separately.
- Remaining: realistic curved river shoreline geometry, waterfall foam, source atlas registration, mobile FPS and visible flow confirmation.

### 2026-12-23 DEV2 object registry terrain-material visibility
- User issue: 16 map-chip material drafts absent from Object List. Root cause: `registry.html` only enumerated `registry.json` items with candidate/active revisions, while terrain material drafts live in `map-tiles/material-map.json`.
- Change: Object List loads terrain material map and displays 16 distinct `TERRAIN_MATERIAL_###` entries under map_tile category as clearly labeled unapproved drafts, without fabricating candidate revisions or GLB assets. Search/category filtering includes these drafts; registry remains unchanged.
- Commit: `41d735b1e3e99aee2459c267d05919fba4ab1787` (`dev2-modules/objects/registry.html`).
- Validation/publication: code committed; Actions and deployment not yet verified.
- Deletion request: user mentioned deleting the 'first item' but no screenshot or precise ID identifying the item in the displayed list was supplied; no deletion performed to prevent removal of the wrong object. Confirm ID before retirement.

### 2026-12-23 DEV2 object-first action and sound navigation
- Canonical user rule: all registered objects, including pending/no-revision objects, appear in Object List; Object List -> per-object Actions -> Sound Management. Approval/GLB generation is a status, not a visibility gate.
- Root cause: `registry.html` filtered out objects without `candidateRevision` or `activeRevision`; sound management had no link from `actions.html`.
- Changes: `registry.html` lists all non-retired registry items plus separately identified 16 unapproved terrain material drafts, with per-item Actions link. `actions.html` links to root `audio-asset-viewer.html` with objectId query and back to Object List, and treats absent action bindings as an unassigned state rather than a fatal error. Terrain material draft IDs can open the Actions screen.
- Code commits: `91e0d75aa7bd9f370a8da97d3475cd81794506c2`, `7b42ea2ee276e3874af1a4de8934b561d24a77a5`.
- Verification: commits saved; Actions, integration and published navigation not yet verified. The sound viewer may not yet consume objectId for filtering; passing the query does not imply per-object sound binding is complete.
- Deletion: no item removed; 'first item' identity still unconfirmed.

### 2026-12-23 DEV2 object-specific sound editor handoff
- Root cause: Actions screen forwarded `objectId` to the audio studio but the audio studio ignored it, forcing manual re-entry and risking binding the wrong object.
- Change: `audio-asset-viewer.html` validates objectId query, displays target, sets sound binding scope to `masters` and bindingId to objectId, and provides return link to the originating Actions screen.
- Code SHA: `b79e8d9e235f73c71b10100c9c7f9c6fa4d2b5ab`.
- Validation: committed to dev2-objects; no browser interaction, CI or publication verification yet. Audio editor still saves locally/exports JSON; server-side persistence and actual game playback wiring remain separate tasks.
- Remaining stages: (1) list all registered objects and 16 draft materials (implemented, publication unverified); (2) Actions links and missing bindings state (implemented, publication unverified); (3) object-scoped sound binding handoff (implemented); (4) persistence and approval workflows; (5) runtime sound playback; (6) integration/publish/Android E2E validation.

### 2026-12-23 Object List top-level grouping fix
- Screenshot showed 17 map tile entries nested under approval section `未承認 (17件)`, making the screen appear as one item. This was a UI grouping issue, not loss of assets.
- Changed `dev2-modules/objects/registry.html` to group by top-level categories `map_tile`, `building`, `person`, `furniture`, then remaining categories; approval state is displayed on each object. Map tile group defaults expanded, search and category filters preserved.
- SHA: `5be01130832d85857d6cf605ae1174ec8cd49216`.
- CI: preceding integration workflow on `96b2064f` completed successfully. This new UI change still requires its own integration and publication confirmation.

### 2026-12-23 Object List Japanese category taxonomy
- Screenshot issue: flat raw category IDs (bridge, castle, dam, fence, floor) appeared in English and furniture appeared among all-object listings; no top-level category hierarchy.
- Change: new `dev2-modules/objects/object-categories.json` maps legacy category IDs into Japanese top-level categories map tiles/terrain, buildings/structural parts, people, furniture/equipment. `registry.html` reads taxonomy to populate filter and groups; original object IDs/categories preserved. Groups default collapsed, avoiding 243-object wall of text.
- Commits: `58cd7c06b200a6b31bae76be83fa628b7cd0ec39` (UI), `4d9a565f88b74ed3fdd7e288a5020e7c5a4411e7` (master).
- Validation/publication: pending new integration run and mobile visual confirmation. Existing furniture entries remain visible only in Furniture group or All view, not map tiles filter.

### 2026-12-23 Object selection incorrectly displays chair
- User screenshot: structure, tower and other non-chair object links lead to the chair model in generation/physics preview.
- Root cause: `dev2-modules/objects/index.html` populated its select only from candidateRevision objects, then silently fell back to first candidate if URL objectId was not in the options. Physical runtime URL and `actions.html` used `CHAIR_001` as default.
- Fix: include all non-retired registry items in selection; retain explicit requested ID, even if not yet registered in selector; do not auto-select first item when objectId is absent; remove CHAIR_001 fallback for physical runtime/action navigation. A missing GLB now shows existing GLB load error instead of a chair.
- Code commits `d42bfd227b1fb3fa129529c315b6aaa2e7b8d1ac`, `84d9edee22778dc31934aa18f2659e0911dcff31`; integration trigger `a46ebcdce7aab95ef0345f7d4b9d76979a446395`.
- Validation: pending integration/publication and user screenshot; engine runtime's own asset selection and `viewer.html` should also be verified before claiming end-to-end fixed.

### 2026-12-23 Physics viewer chair fallback removal
- Verified `dev2-modules/objects/unified/engine/viewer.mjs` initialized asset selector to CHAIR_001 whenever no assetId query was supplied, and silently left first candidate selected when a requested ID was not in the catalog. This caused unrelated objects to appear as a chair.
- Fix: explicit empty 'select model' choice; preserve requested assetId even if unavailable; label missing models; skip load for missing model; no silent substitution. Keep explicit registered legacy aliases only where applicable; now aliases are not auto-applied for unsupported IDs.
- Commits: `6fb26d30051efacc7c3a39df4d27f5253846675b`, `ee5634618e64be862d5e8b3360287395e26e0955`; integration path trigger `cfa5c6eb22701f9cc3610fc1252612e7d7ae17c1`.
- Verification: engine bundle sync workflow and integration queued; published bundle and Android UI not yet verified. `viewer.bundle.js` must rebuild from `viewer.mjs` for actual browser change.

### 2026-12-23 Object studio blank model viewport
- User screenshot: empty grey 3D model viewport after chair fallback was removed; no visible model-status near viewport.
- Root cause: `index.html` attempted `generated/<objectId>/candidate.glb` even for ungenerated registered objects; errors appeared below the large viewer, off-screen on mobile.
- Fix: `modelState` status directly below viewer; HEAD-check GLB before assigning `model-viewer.src`; clearly distinguish missing/unpublished GLB from load failure and successful rendering. No fallback to CHAIR_001. Preserve local GLB preview workflow.
- Commits: `9d0f7dc3d829856a030617745125f861da0c540a`, `210771f515ad45b123142b14d28b7a67d8f13555`.
- Pending: DEV2 integration/publish, Android visual verification; the UI does not synthesize nonexistent GLBs.

### 2026-12-23 Object studio registry-backed model resolution
- `index.html` previously guessed `generated/<objectId>/candidate.glb` for all registered items, including entries without candidateModel. Replaced guess with registry candidateModel or approved activeModel; missing metadata shows missing-model state without attempting a request. Existing candidate files remain untouched.
- Code SHA `a9c45f8185656088cd8b8cadb19a532abd04ebfb`.
- Earlier Actions integration success on `9d0f7dc3`; `210771f5` integration pending at last check. Latest commit integration/publication and Android UI remain unverified.

### 2026-12-23 Mobile 3D viewport overlay
- On narrow mobile screens, the model-state message below a 48vh viewer is easy to miss. Added an in-viewport status overlay for no selection, loading, missing/unpublished GLB and load errors; hide overlay on successful GLB load. Local GLB preview remains supported.
- Commit `907f3e1c55c2ad46efb1f81a10ebc3def2a45311` (`dev2-modules/objects/index.html`).
- Prior `a9c45f8185` integration/REG04/05/07 success verified (integration run 51264025922). Public Publish DEV2 run 51264186070 was in progress; this latest overlay change is not yet verified as deployed.


### 2026-12-23 DEV2 マップチップPBR微細法線の第一段階
- 原因: 個別3Dプレビューの手続き型地形は128px色ノイズのみ、roughness固定1で、岩・土・草の微細な陰影が不足。
- 対象: `dev2-modules/objects/map-tiles/preview.html`。
- 変更: 既存16材質ID・WebP候補・流水ASSYを維持し、プレビュー用色テクスチャから周期境界サンプリングで微細NormalMapを生成。材質別法線強度とroughnessを指定し、同じNormalMapをキャッシュ。UV repeat=3、最大異方性4、128pxを維持。
- 実装コミット: `a08bbc46463742202d0f236b0eac04c0cca40002`（dev2-objectsのみ）。
- 検証: GitHubファイル更新成功。ブラウザ視覚評価・Pixel 8a性能測定・Actions・dev2統合・Pages公開は未検証。
- 未解決: 色ノイズ由来の法線は本格的な岩亀裂/草密度差/湿潤土/砂利粒径差ではない。外部WebP候補には同じNormalMapを使う暫定実装。高品質PBR BaseColor/Normal/Roughnessの正式生成、流水透明度、岩石ASSY、公開検証は次工程。


### 2026-12-23 岩石ASSY候補・水面透過プレビュー
- 原因: 岩石の寸法/材質操作がなく、水面が不透明寄りで川底が見えにくい。
- 対象: `dev2-modules/objects/map-tiles/preview.html`, `dev2-modules/objects/map-tiles/ASSY_ROCK_001.json`。
- 変更: 岩石表示ON/OFF、幅/高さ/奥行き各スライダー、岩/苔岩/砂利材質選択を個別3Dプレビューへ追加。法線PBRを再利用、UV密度を寸法依存に調整、岩の地形追従、再生成時のgeometry/material破棄を追加。水面opacityを0.78から0.52、roughnessを0.25から0.18へ変更。未承認の岩石ASSY定義と物理接続口を作成。
- コミット: `3e3e18a377331b240851e0d055cc9a260b328499`, `3f339e5508be814070da99b13ca39b4c7201e967`, `24646c0183a6259e613b1521cda9c0a0f6b04279`。
- 検証: GitHub API書込成功。ブラウザでの視覚動作、Actions、統合、公開、Pixel 8a性能は未検証。
- 未解決: 岩石は単一プレビューメッシュでGPUインスタンシング・破壊物理・本編配置は未接続。UV寸法変更は暫定で、テクスチャ画像側のタイリング最適化は未完了。流水音、浮力、上流下流接続は未完了。


### 2026-12-23 地形色テクスチャの材質別ディテール追加
- 原因: 16材質で同じ単調な色ノイズを使っていたため、草の土露出、岩亀裂、苔、土の湿り、砂利粒径感が不足。
- 変更: `dev2-modules/objects/map-tiles/preview.html` のプレビュー用128px手続き型アルベドに、草地の土露出/色変化、岩の暗い亀裂/苔色、土の粒子と湿潤色、砂利/小石の明暗粒、砂の微細粒子を材質ID別に導入。既存PBR微細法線生成へ接続。候補WebPがある場合は従来どおり候補優先。
- コミット: `db3e7bee0d4e883fb35a9e264eb09c11e7c85e60`。
- 検証: GitHub更新成功。前コミットのActionsは実行中/待機中で統合未確認。視覚評価/Pixel 8a実機未検証。
- 制限: 色ベースの擬似亀裂で、写真測量/高さマップ/本格的PBRアセットではない。UVシーム、長距離タイリング、実機性能を検証すること。


### 2026-12-23 岩石GPUインスタンシング・プレビュー
- 原因: 岩石ASSYプレビューが単体メッシュのみで、複数岩石の描画負荷を検証できなかった。
- 対象: `dev2-modules/objects/map-tiles/preview.html`。
- 変更: 岩石表示時に単体可変岩石に加えて12個の散布岩石を `THREE.InstancedMesh` 1個で描画。共通IcosahedronGeometryを共有、位置・回転・縮尺をインスタンス行列で設定。再構築時にインスタンス用GPUリソースと材質を解放。
- コミット: `7b674eb8e19b4338db771acfa94763927e83a410`。
- 検証: GitHub書込成功。前工程 `db3e7bee` のterrain regressionとREG04/05/07成功を確認、統合はpending。今回の変更のActions/ブラウザ/実機/公開は未確認。
- 未解決: インスタンスのUV密度は単体岩石と異なり、サイズ別テクスチャ補正が未完。衝突/破壊、本編配置、LOD、描画品質計測は未接続。


### 2026-12-23 岩石破砕・復元のプレビュー操作
- 原因: 岩石ASSYに破壊テスト導線がなく、個別ビューアで破砕状態を確認できなかった。
- 対象: `dev2-modules/objects/map-tiles/preview.html`。
- 変更: 「岩石破砕テスト」「岩石復元」を追加。破砕テストは岩石本体を非表示にし、16個の共有メッシュ破片をInstancedMeshで描画。復元とスライダー変更時は破片のGPUリソースを解放し岩石を再構築。
- コミット: `15e3db353efaefad88e90f28f41b0c3f9e76b506`。
- 検証: GitHub書込成功。前段 `db3e7bee` のterrain regression/REG04/05/07成功。今回のActions/統合/公開/実機未確認。
- 制限: 現状は静的破砕状態の表示切替であり、剛体シミュレーション、衝突判定、力積、落下、破砕伝播、永続化は未実装。「物理破壊完成」とは扱わない。


### 2026-12-23 岩石破片の簡易重力・衝突プレビュー
- 原因: 破砕操作が静止破片表示のみで、落下と地形接触を確認できなかった。
- 対象: `dev2-modules/objects/map-tiles/preview.html`。
- 変更: 16破片に個別速度・回転・位置を保持し、フレーム間隔上限33msの簡易積分で重力9.81m/s²、初期飛散速度、地形height()との床接触、減衰反発と水平摩擦、静止判定を追加。InstancedMeshの描画バッチは維持。
- コミット: `6bdc43f831315e4f2d553c6162a9e76ce9fbae59`。
- 検証: GitHub更新成功。ブラウザ実行、Actions、DEV2統合、Pages公開、Pixel 8a性能は未確認。
- 未解決: 剛体間衝突、正確な回転慣性、連続衝突検出、衝撃値による破壊閾値、保存、本編物理エンジン接続は未実装。これは簡易プレビュー物理であり正式物理ではない。


### 2026-12-23 岩石ASSY表示・地形更新順序の修正
- 原因: 岩石プレビュー初期値がOFFで成果を確認しづらく、地形再構築前に岩石を更新するため変更後の高さに追従しない恐れがあった。
- 対象: `dev2-modules/objects/map-tiles/preview.html`。
- 変更: 岩石ASSYを初期表示ONにし、地形ジオメトリを再構築・sceneへ追加した直後にupdateRock()を呼ぶ順序へ変更。build()直前の重複初期化を除去。
- コミット: `ba9544c41e077fcbd9a79be7059a784b12a25cc5`。
- 検証: GitHub書込成功。Actions/DEV2統合/Pages公開/Pixel 8aの視覚検証は未確認。
- 未解決: 岩石散布位置の地形追従は簡易heightサンプルで、正式な本編配置・岩石間衝突は未接続。


### 2026-12-23 岩石破砕の材質別閾値と衝撃力調整
- 原因: 破砕ボタンは衝撃の大きさや材質に関係なく常に破砕し、力積条件の試験ができなかった。
- 対象: `dev2-modules/objects/map-tiles/preview.html`。
- 変更: 衝撃力1〜100のスライダー追加。仮閾値は岩45、苔岩30、砂利12とし、閾値未満では破砕しない。閾値以上で16破片を生成し、初速を衝撃力に比例させる。画面状態へ判定値を表示。既存重力・地形接触・インスタンシング維持。
- コミット: `7c9945a86608393c32d34380e6108565e18613cf`。
- 検証: GitHub書込成功。前回 `ba9544c41e` の地形回帰/REG04/05/07/DEV2統合すべて成功。今回のActions/ブラウザ/公開/実機は未確認。
- 未解決: 閾値はゲームバランス用の暫定値で、現実の破壊強度単位ではない。正式な材質マスタ・衝突物理・耐久度・永続破壊への接続は未実装。


### 2026-12-23 岩石ASSY物理パラメータの定義一元化
- 原因: 破砕閾値と重力・反発係数がビューアにハードコードされ、ASSY定義と乖離する恐れがあった。
- 対象: `dev2-modules/objects/map-tiles/ASSY_ROCK_001.json`, `dev2-modules/objects/map-tiles/preview.html`。
- 変更: ASSY定義へ `physicsPreview`（重力、破片数、衝撃範囲、材質別閾値、反発、水平減衰、フレーム上限）を登録。プレビュー起動時にJSON取得し、破砕閾値・重力・反発・水平減衰を参照。取得失敗時は従来値へフォールバック。GPUインスタンシングをpreview-implemented、物理をpreview-onlyと明記。
- コミット: `f8902225931d0b05ce199c82225050aacc7a0b56`, `086bb5bd616725534ecd37e4a11f22ee44cfb663`。
- 検証: GitHub書込成功。Actions、DEV2統合、公開、ブラウザ、実機は今回未確認。
- 未解決: `fragmentCount` など一部パラメータは固定値のままで未接続。正式物理・本編配置・承認管理は未完了。


### 2026-12-23 岩石ASSY破片数・衝撃範囲接続
- 原因: ASSYの `fragmentCount` と `impactRange` は定義済みだがプレビュー側に固定16個・スライダー値直結が残っていた。
- 対象: `dev2-modules/objects/map-tiles/preview.html`。
- 変更: 破片数をASSYのfragmentCountから取得し、描画負荷保護のため1〜64へクランプ。InstancedMesh個数と破片生成ループを一致させる。衝撃力をASSYのimpactRangeにクランプ。
- コミット: `e79eaa11bee7301930cb7edd67611d4352b6d7b2`。
- 検証: GitHub書込成功。前工程 `086bb5bd` 地形回帰/REG04/REG05成功、REG07実行中、統合pending。今回のActions/公開/実機は未確認。
- 未解決: impactRange変更時のUIスライダー目盛同期、正式物理、本編配置、Pixel 8a実機計測。


### 2026-12-23 岩石ASSY回帰テストと公開遅延調査
- 原因: 岩石ASSY JSONとビューア参照が乖離しても既存テストでは検知できず、公開の進捗もActions上で遅延。
- 対象: `tests/map-tile-registry.test.mjs`。
- 変更: 未承認候補・プレビュー物理状態・GPUインスタンシング状態・破片数・重力・反発・減衰・材質別閾値・操作UI・JSON接続コードを回帰テストへ追加。
- コミット: `ad7702afa7c6926ae5da42e35c56b4d1c512d204`。
- Actions調査: `dev2-integrate.yml` はdev2へモジュール統合後、`DEV2_PUBLISH_TOKEN` を用いたrepository_dispatchで公開先のPublish DEV2を起動する構成。公開先の`publish-dev2.yml` はdev2ブランチをcheckoutしPagesへ配信する。公開Actionsにpending/in_progressとcancelledが混在し、旧公開リポジトリHEADが維持されているが、原因は未確定。公開先リポジトリ・MAIN/DEV/STAGE/PRODは変更していない。
- 検証: GitHub書込成功。今回の回帰テスト実行・統合・公開・実機は未確認。
- 未解決: Actionsジョブの完了結果とPages反映確認、正式物理、本編配置、PBR実素材。


### 2026-12-23 公開失敗ログの原因切り分け（実ログ）
- 調査対象: 公開先 `yamadayoshitaka/hai-gin-rpg-dev2` の Publish DEV2 run `51275590834`、job `158391146729`。
- 確認結果: 失敗ステップは `Verify served files against deployed source`。公開元 `dev2/source-revision.txt` と配信URLの同名ファイルのSHA256不一致が継続し、終盤は `manifest.json` も不一致。検証リトライ後 exit code 1。マップビューア/バンドルのビルド識別子 `terrain-loading-20261223-r43` は検証ステップで確認済み。
- 状況: 公開先の run `51276529160` は確認時 `waiting`、直前の複数runはcancelled。公開検証の競合または配信反映遅延が疑われるが、根本原因は未確定。公開先のワークフロー修正は厳禁のため行っていない。
- 推奨する今後の安全対処: dev2の更新停止時間帯に単一のPublish DEV2を完了させ、ジョブがチェックアウトしたdev2 SHAと配信済みsource-revision/manifestを比較。新規統合で配信元が更新された場合は旧runの検証失敗を最新runの結果と混同しない。
- 変更対象: 本設計書のみ。旧DEV/STAGE/PROD/MAIN/旧OW/公開先リポジトリは変更していない。
- 未解決: 最新公開ジョブ完了とPagesの実際の更新時刻・配信一致。


### 2026-12-23 岩石ASSY衝撃UI・物理刻み幅の同期
- 原因: ASSYのimpactRangeとframeDeltaMaxSecondsがビューアに反映されず、設定値変更時にUIとシミュレーションが乖離する。
- 対象: `dev2-modules/objects/map-tiles/preview.html`。
- 変更: 起動時にASSYのimpactRangeを衝撃力スライダーのmin/maxへ反映し、現在値を範囲内へ補正。フレーム間隔上限をASSYのframeDeltaMaxSecondsから取得。
- コミット: `3f0a9815c52d4c2ad0525940e9f3c2f01ecd26f9`。
- 検証: GitHub更新成功。前回の岩石ASSY回帰テスト `ad7702afa7` 成功。公開run `51276529160` のPagesデプロイステップ成功、配信ファイル一致検証は実行中。今回のActions/公開反映/実機は未確認。
- 未解決: 正式剛体物理、全画面での共通ASSY利用、本編配置、実機性能計測。


### 2026-12-23 岩石ASSY同期回帰テスト拡張と公開成功確認
- 原因: 衝撃力UI範囲と物理時間刻みのASSY参照が後続改修で失われる恐れがあった。
- 対象: `tests/map-tile-registry.test.mjs`。
- 変更: impactControlのmin/maxへのASSY範囲反映とframeDeltaMaxSeconds参照を回帰テスト対象に追加。
- コミット: `df0faa76d07110bbc3bb8abf95df41ae25d9eacd`。
- 検証: 直前の `3f0a9815c52d` に対する地形回帰・REG04/05/07・DEV2統合はすべてsuccess。公開run `51276529160` はsuccess、後続 `51277192540` は確認時in_progress。今回のテストは実行結果待ち。
- 未解決: 最新の後続公開の最終成功とPages上の対象ファイル一致、リアルテクスチャ品質、正式物理、本編マップ接続。


### 2026-12-23 岩石破砕後の待機GPU負荷削減
- 原因: 全破片が静止した後も毎フレーム全InstancedMesh行列を更新し、スマートフォンで無駄なGPU転送が続く。
- 対象: `dev2-modules/objects/map-tiles/preview.html`、`tests/map-tile-registry.test.mjs`。
- 変更: 全破片がsettledなら行列再計算・instanceMatrix転送を停止。破砕時はfragmentBodiesを再生成するため次回破砕で更新再開。回帰テストに停止条件を追加。
- コミット: 実装修正 `e7b6b7e73051769c90d771a49c7f4d8507689efa`、テスト `058c82e29645b14136f86591c7b130cec3a7c6ee`。
- 検証: 直前の公開run `51277192540` と `51276529160` はsuccess。今回の変更に対するActions/公開反映/Pixel実機負荷計測は未確認。
- 未解決: 実機fps/メモリ計測、正式な剛体物理、PBR実素材、フィールド配置。


### 2026-12-23 岩石操作のフレーム単位再構築統合
- 原因: 岩石のサイズ・材質スライダー入力イベントごとにメッシュ/マテリアル/インスタンスを再生成し、同一描画フレーム内で重複GPU作業が発生する。
- 対象: `dev2-modules/objects/map-tiles/preview.html`、`tests/map-tile-registry.test.mjs`。
- 変更: `scheduleRockUpdate()` によって入力イベントをrequestAnimationFrameで統合し、フレームごとに最大1回だけ`updateRock()`実行。復元ボタンの即時再構築は維持。回帰テスト追加。
- コミット: 実装 `b8e48a7275fe9f6587dfc04cee06c16d5f804c9a`、テスト `78d16288b9e17844781966ba649ae3d91a1c77fd`。
- 検証: 直前 `e7b6b7e730` の地形回帰/REG04/REG05/REG07/統合は全成功。公開run `51277859430` は確認時in_progress。今回の変更のActions・公開・実機は未確認。
- 未解決: ドラッグ時の実機GPU時間測定、正式物理、本編配置、実写品質のPBR素材。


### 2026-12-23 岩石PBRマテリアルの共有による再生成負荷削減
- 原因: 主岩メッシュと散布岩InstancedMeshが同一素材にもかかわらず別々のMeshStandardMaterialを作成・破棄していた。
- 対象: `dev2-modules/objects/map-tiles/preview.html`、`tests/map-tile-registry.test.mjs`。
- 変更: 主岩と散布岩で同一のPBRマテリアルを共有。再構築時は主岩側で一度だけdisposeし、散布岩側で二重disposeしない。回帰テスト追加。
- コミット: 実装 `82177357110ed102a2bcf11789499bb7939a6049`、テスト `77bf82698e2f240aab6f3df11bd0e335f19868df`。
- 検証: 前回の `b8e48a7275` に対する地形回帰/REG04/REG05/REG07/統合は全success。今回の変更のActions/公開/実機性能は未確認。公開run `51277859430` は確認時in_progress。
- 未解決: 実機描画計測、リアルPBR素材、本編フィールド接続、正式な物理システム。


### 2026-12-23 岩石と地形のめり込み緩和
- 原因: 岩石中心のY位置が高さの0.45〜0.50倍で、凹凸や回転時に地面へ深く埋まりやすい。
- 対象: `dev2-modules/objects/map-tiles/preview.html`、`tests/map-tile-registry.test.mjs`。
- 変更: 主岩および散布岩の高さ基準を地形サンプルの高さ＋岩高さの0.6倍へ変更。地形サンプル参照は維持。回帰テスト追加。
- コミット: 実装 `df9cc6ac9ca1dcde24b377cbf3dd05b32c76389d`、テスト `7f0ba6731de6e411d6858e8d189eb9b5369f480f`。
- 検証: 直前のPBR共有 `82177357110e` は地形回帰/REG04/REG05/REG07/統合がすべてsuccess。公開run `51278066203` はsuccess。今回のActions/公開/実機は未確認。
- 制約と未解決: 今回はプレビュー配置の緩和のみ。岩石の接地面を正確に求める地形コリジョン対応、斜面に沿う回転、岩石と地形の自然な融合、実写PBR素材、本編配置は未実装。


### 2026-12-23 岩石の斜面追従プレビュー
- 原因: 岩石の回転が固定/ランダムで、地形勾配に対して浮きやめり込みが目立つ。
- 対象: `dev2-modules/objects/map-tiles/preview.html`、`tests/map-tile-registry.test.mjs`。
- 変更: 岩石中心近傍のheight()をX/Zそれぞれ±0.2mサンプリングし、中央差分勾配から岩石のX/Z回転を補正。主岩・散布岩に適用。過剰な傾きを避けるため勾配角を0.45倍、散布岩の微小な姿勢変化を維持。回帰テスト追加。
- コミット: 実装 `f529984585abe4ecbaddbd59746e270a2a08b054`、テスト `2afb1ba34da9ed7416d97c0e55f134a8c65dc679`。
- 検証: 前回 `df9cc6ac9c` の地形回帰・REG04/05/07はsuccess、統合は確認時in_progress。公開 `51278274460` はsuccess。今回のActions・公開・実機は未確認。
- 未解決: 厳密な接地判定、地形と岩石のメッシュ融合、実写PBR素材、本編マップ配置、実機性能計測。


### 2026-12-23 岩石の設置面サンプリング
- 原因: 中心1点の地形高度だけで岩石を配置すると、斜面や凹凸の高い側で岩石が地面に食い込む。
- 対象: `dev2-modules/objects/map-tiles/preview.html`、`tests/map-tile-registry.test.mjs`。
- 変更: `rockFootprintHeight` で中心と四隅（岩石幅/奥行に比例）の地形高度を計5点サンプリングし、最高地点を設置基準とする。主岩・散布岩に適用。勾配追従回転は維持し、回帰テストを更新。
- コミット: 実装 `e85279dcd89669951b21b2b7e9a1d953443d9270`、テスト `beeacffc9fb211251fcd9c7e8e9ae1cb6f041ab3`。
- 検証: 前回 `f529984585` は地形回帰/REG04/REG05/REG07/統合すべてsuccess。今回のActions/公開/実機は未確認。公開run `51278743440` は確認時in_progress。
- 制約: 高い側へのめり込み緩和を優先するため低い側では浮きが増える可能性あり。厳密なメッシュ接地/衝突判定、地形と岩石の融合、実写PBR素材、本編接続は未解決。


### 2026-12-23 岩石の低地側浮遊抑制・旧テスト失敗の原因確定
- 原因: 5点設置高度の最大値をそのまま使うと斜面の低い側で岩石が浮きやすい。さらにコードコミット `e85279dcd8` の時点では旧配置式を検査する回帰テストが残り失敗した。
- 対象: `dev2-modules/objects/map-tiles/preview.html`、`tests/map-tile-registry.test.mjs`。
- 変更: 5点高度の中心値と最大値を70%補間し、めり込み緩和と低地側浮遊を両立する暫定配置へ調整。補間式を回帰テストで固定。
- コミット: 実装 `a51c280475277f0cf60307532b730e3e896060bd`、テスト `d850aa1db78dfc14fc5af13363a83bbaa282e7d5`。
- 検証: 旧失敗run `51278991669` のログは `primary rock must follow local terrain height with clearance` assertion failure。テスト更新コミット `beeacffc9fb2` の地形回帰はsuccess。今回のActions・公開・実機は未確認。
- 未解決: 正確な接地判定と地形融合、実写PBR素材、本編フィールド接続、Pixel実機測定。


### 2026-12-23 岩石の層理アルベド表現
- 原因: 岩石テクスチャが単調なノイズ中心で、地質の層理・方向性が不足していた。
- 対象: `dev2-modules/objects/map-tiles/preview.html`、`tests/map-tile-registry.test.mjs`。
- 変更: 岩石系マテリアルの既存128px手続き型アルベドに二周波の層理変調を追加。既存の亀裂・苔色・PBR法線・テクスチャキャッシュを維持。回帰テスト追加。
- コミット: 実装 `bc3ef0cbe8b5eeafb83f9cbb8d1131faf78bc405`、テスト `4c594ab4572f68dc4ff66466cf4b86cf57434d67`。
- 検証: 前回 `a51c280475` の地形回帰/REG04/REG05/REG07はsuccess、統合は確認時in_progress。今回のActions/公開/実機の結果は未確認。
- 制約: 今回はプロシージャル材質の方向性追加であり、写真ベースの実写PBR素材ではない。タイルの境界連続性、正式な地形融合、本編配置、Pixel実機計測は未解決。


### 2026-12-23 岩石・地形接合の視覚緩和
- 原因: 岩石ASSYと地形メッシュが独立しており、境界が唐突に見える。
- 対象: `dev2-modules/objects/map-tiles/preview.html`、`tests/map-tile-registry.test.mjs`。
- 変更: 岩石周囲に32分割の低ポリ透明リングを追加。リング頂点はheight()で地形に追従し、岩石材質に近い色で境界を緩和。岩石更新時はリングのgeometry/materialを明示dispose。回帰テスト追加。
- コミット: 実装 `795283e96373442d8277d4a8d7c59d66cbda43b0`、テスト `3d06277a4d269d5a1418f07fe4426d8ca8f44147`。
- 検証: 直前 `bc3ef0cbe8` の地形回帰/REG04/REG05/REG07/統合は全success。今回のActions・公開・実機は未確認。
- 制約: これは視覚的な接合緩和であり、メッシュブーリアン融合や厳密な地形衝突ではない。リングが状況により目立つ可能性があるため実機画面確認が必要。
- 未解決: 本編フィールドへのASSY接続、実写PBR素材、Pixel実機性能計測。


### 2026-12-23 岩石材質タイル境界・接合リングの改善
- 原因: 層理テクスチャのsin周波数が128pxの整数周期でなく、反復貼付時に模様の継ぎ目が生じうる。岩石接合リングは一定透明度で外周が目立ちうる。
- 対象: `dev2-modules/objects/map-tiles/preview.html`、`tests/map-tile-registry.test.mjs`。
- 変更: 層理を128px周期の整数周波数へ変更（`603f97f9dae32cdeae04782d002459d747c110f0`）。接合リングの色属性をRGBA4へ変更し外周へ向かって透明度を0にする（`e57b80042485fc926644bbaf293c95b41bbc2490`、楕円形状に合わせた補正 `f0debc00483f2cd178e05d1310038c1ab6be8143`）。回帰テスト `e7c9f0fc0df589b89890cfaa659861aeb383b8b5`。
- 検証: 前回 `795283e963` の地形回帰/REG04/REG05/REG07/統合はsuccess。今回のActions・公開・Pixel実機の結果は未確認。
- 制約: アルベドの層理成分は周期化したが細粒ランダムノイズ等を含め完全なシームレス画像を保証しない。接合リングは視覚効果でありメッシュ融合ではない。実写PBR素材と本編接続は未解決。


### 2026-12-23 岩石ASSYプレビューへのWebP候補適用
- 原因: 地形プレビューはgenerated/{material}.webpを読み込めるが、岩石ASSYは常に低解像度の手続き型アルベドで、登録した岩石WebP候補の品質確認ができなかった。
- 対象: `dev2-modules/objects/map-tiles/preview.html`、`tests/map-tile-registry.test.mjs`。
- 変更: `applyRockCandidateTexture` を追加し、岩石材質IDの未承認WebP候補が存在する場合に主岩とインスタンス岩で共有するマテリアルへ適用。候補がなければ従来のPBR手続き型材質を維持。rockTextureRevisionで岩石切替後の古い非同期読み込み結果を破棄。既存のexternalTexturesキャッシュを共有。
- コミット: 実装 `a433a10d87d648222487160ae0902739aca389c3`、回帰テスト `b28231e02e71c34eb1d8601e28634e9233545773`。
- 検証: 前回 `f0debc0048` の地形回帰/REG04/REG05/REG07/統合は全success。今回のActions・公開・実機は未確認。公開 `51280244502` はsuccess。
- 制約: WebPは候補（未承認）のプレビュー用途。ノーマル/ラフネスの実写PBRセット、実機見た目確認、本編ASSY接続は未解決。


### 2026-12-23 地形・岩石WebP候補読み込みの共通化
- 原因: 地形と岩石ASSYが同一WebP候補をほぼ同時に要求すると、各々HEAD+画像取得が発生し通信・デコード・GPUテクスチャが重複しうる。
- 対象: `dev2-modules/objects/map-tiles/preview.html`、`tests/map-tile-registry.test.mjs`。
- 変更: `loadCandidateTexture(id)` を追加し、既存`externalTextures`キャッシュと進行中Promiseの`candidateTextureRequests`を共用。地形・岩石双方の候補読み込みを一本化。存在しない候補はnullでフォールバックし、エラー時はPromise登録を解除して再試行可能。双方の非同期世代チェックを維持。
- コミット: 実装 `cfb3a403d5e4479dc9aed482440e2dd1899349be`、回帰テスト `64e391af03ffb0062b12f0a2b0a0d5854e46bd3e`。
- 検証: 前回 `a433a10d87` の地形回帰/REG04/REG05/REG07/統合は全success。今回のActions・公開・実機は未確認。
- 未解決: 実写PBRセット、登録候補の承認、正式な本編フィールドASSY接続、Pixel実機の通信/メモリ/描画測定。


### 2026-12-23 岩石メッシュ輪郭の不規則化
- 原因: 既存のicosphere LOD2は岩石が球体に近い均一な輪郭になり、材質改善後も自然物に見えにくい。
- 対象: `dev2-modules/objects/map-tiles/preview.html`、`tests/map-tile-registry.test.mjs`。
- 変更: 共通icosphereの頂点を位置依存の決定論的な二周波変位で変形し、岩石の角張り・起伏を付与。頂点法線を再計算。既存の主岩と12個のInstancedMeshは変形済みジオメトリを共有しポリゴン数を増やさない。
- コミット: 実装 `a8b52f489413e077f5b3fd57785a403222ee1bb1`、テスト `f3c14892b8f997a87347d45e443db9dfd2b46ca5`。
- 検証: 前回 `cfb3a403d5` の地形回帰/REG04/REG05/REG07/統合は全success。今回のActions/公開/実機結果は未確認。
- 未解決: 3Dビューアの実画面による形状品質確認、実写PBRセット、本編フィールドASSY接続、Pixel実機計測。


### 2026-12-23 マップ配置カタログへの岩石ASSY候補登録
- 原因: 岩石ASSYは独立3Dプレビューで確認できるが、2Dマップ配置カタログの「自然物/独立岩」が空で、配置導線に候補が表示されなかった。
- 対象: `dev2-modules/objects/map-studio/placement-catalog.json`、`tests/map-tile-registry.test.mjs`。
- 変更: `nature/rocks` に `ASSY_ROCK_001` を追加し、定義JSON/専用3Dプレビュー/材質選択/寸法変更可を参照。未承認候補のため `approved:false`、`productionPlacement:false` を明示。テストでASSY定義との材質一致と本編採用禁止を検証。
- コミット: カタログ `cd5b9c4775e6d21cef75ecd4a23a7d34af908503`、テスト `a94d7256f30bf7b81b006b410c6c17fd1ac8dd92`。
- 検証: 前回 `a8b52f4894` の地形回帰/REG04/REG05/REG07/統合はsuccess。今回のActions/公開は未確認。
- 未解決: 2D配置操作のUI接続、正式な3Dフィールド配置、衝突・破壊連動、Pixel実機品質評価。カタログ登録は本編配置完了を意味しない。


### 2026-12-23 2D配置カタログから岩石ASSY品質確認への導線
- 原因: `placement-catalog.json` に岩石ASSYを登録しても、2D編集UIの資産選択はassetsからのみ生成され、候補ASSYの3Dビューア導線が表示されない。
- 対象: `dev2-modules/objects/map-studio/index.html`、`tests/map-tile-registry.test.mjs`。
- 変更: 「自然物→独立岩」選択時に `assemblyReferences.ASSY_ROCK_001.preview` を参照する3D品質確認リンクを表示。未承認候補であることを表示し、岩石ASSY自体を配置選択肢から除外するゲートを維持。
- コミット: UI `3b9083d0b0624909b46a87d080d56d1df3eea916`、回帰テスト `a6bc8ad87f82f55daf97e78e20ba4f858a6aef2f`。
- 検証: 前回のカタログ追加 `cd5b9c4775` は確認時Actions進行中。今回のテスト・統合・公開は未確認。
- 未解決: 候補承認後の2D配置・保存・3D変換、衝突/破壊、本編フィールド接続、Pixel実機品質。


### 2026-12-23 DEVロード画面デザイン移植・画面オブジェクトマスタ・マップ転送容量修正
- 原因: 2D→3D画面遷移は大きな変換済みJSONをsessionStorageに保存しており、スマホのQuotaExceededErrorで停止。3D初期化中のロード画面も未実装。
- DEV移植元: `dev` ブランチ `index.html` のダークネイビー放射状背景・金色文字・枠付きパネルのCSSデザイントークンを確認。DEVコードを実行参照せずDEV2へコピー・適応した。DEVの既存ローディング実装自体は特定できず、進捗表示ロジックはDEV2で新規実装。誤ってDEVの既存ロード処理を丸ごと移植したとは扱わない。
- 対象: `dev2-modules/objects/map-studio/screen-object-master.json`（新規）、`viewer.html`、`map-transfer.mjs`（新規）、`index.html`、`tests/map-tile-registry.test.mjs`。
- 変更: 画面オブジェクトマスタにロード画面の色・状態・表示要素を定義。3DビューアにDEV由来の外観をコピーしたフルスクリーンロードオーバーレイと段階表示（進捗は実バイト率ではなく段階表示）を実装。成功時に消去、失敗時にエラーと再試行ボタンを表示。2D→3D大容量マップ転送をsessionStorageからIndexedDBに変更し、旧sessionStorage読み込みフォールバックを維持。
- コミット: マスタ `b837bed36025fe010533fed5bb29c876a1c09a12`、ロードUI `afb25fc46268fe18e04fb9e7e7ed5319c826c8f7`、転送モジュール `f89e3b8952f583af718865b6fa50c2250b3f3eff`、2D編集 `c48aab232c87f88831519ab1ed63cbb3075ec416`、3D読込 `bb3e66d0c11a64201e8d2f7f858fcca5cf6278b2`、テスト `002db03a091326fc26b0e8e7ea431a38f12087bd`。
- 検証: Actions・公開・実機は未確認。前回の統合失敗は別途要調査。
- 未解決: DEVの元ロード画面実装そのものの特定、進捗実測、IndexedDBが無効な環境の代替、実機の容量・表示確認。


### 2026-12-23 DEV2統合失敗の根本原因修正
- 原因: isolated integration run `51282746664` のImport isolated module payloads内で `placement-catalog.json` のcategories全itemsがtiles.jsonの地形タイルと一対一であることを検査。未承認ASSY_ROCK_001をnature/rocks.itemsに混入させたため `Error: placement catalog invalid`。
- 対象: `dev2-modules/objects/map-studio/placement-catalog.json`、`index.html`、`tests/map-tile-registry.test.mjs`。
- 変更: ASSY_ROCK_001を地形タイル専用itemsから除去し、別管理 `assemblyReferences.ASSY_ROCK_001` は保持。2D品質確認導線はnature/rocks選択時に参照し、未承認ASSYを通常配置選択に追加しない。回帰テストも地形カタログ不変条件に合わせて修正。
- コミット: カタログ `57cc04e40debd230900cd8ae6627a4525b22619f`、UI `a189e61dbe92c1d1701229ac452ee30eeaf7e8b4`、回帰テスト `2bdb8091da7f5e236ad1229c4c7e6c60d5f6cf3c`。
- 検証: 原因はActionsログで確認。今回の統合再実行結果・公開反映・実機は未確認。

### 2026-12-23 DEV2ロード画面スマホ全画面修正
- 報告: Pixel実機でr43表示、2D経由と直接起動の双方でロード画面が上枠のみと報告。
- 原因候補: ロードオーバーレイの全画面固定と描画時間の不足、画面オブジェクトマスタの定義が表示へ未適用。
- 対象: `dev2-modules/objects/map-studio/viewer.html`。
- 変更: 100dvh/100vwと最上位z-indexで全画面化、最低650msと二回の描画フレームを確保、ロード失敗時のオーバーレイ内再試行、マスタのテーマ値を実表示へ適用。
- コミット: `27b39c897b7cee3d20fad665b260615483b8bc36`, `36a0912b57b16077e6a8a19f109874e0d9ad2971`。
- 検証: GitHub Actions・公開・Pixel実機の反映はこれから確認。静的コード変更のみ実施。
- 未解決: Pixel実機での全画面表示とIndexedDB大容量遷移の再検証、実バイト進捗表示。

### 2026-12-23 流水ASSYの2Dカタログ独立登録
- 原因: 流水ASSYは専用プレビューに接続済みだが、本編3Dマップのscene.bundle.jsにASSY_WATER_FLOW_001参照がなく配置未接続。
- 対象: `dev2-modules/objects/map-studio/placement-catalog.json`。
- 変更: `assemblyReferences.ASSY_WATER_FLOW_001` を追加。4プリセットと未承認状態を保持し、通常地形タイルのitems不変条件を維持。
- コミット: `4888a1f62ab259ca3f5289dc16a84b250b138b94`。
- 検証: JSON構造の更新済み。Actions/統合/公開は未確認。
- 未解決: 2D配置UI・保存・コンパイル・3Dレンダラー実接続、実機確認。カタログ登録のみを本編反映完了と扱わない。

### 2026-12-23 2D水系カタログから流水ASSY品質確認導線
- 対象: `dev2-modules/objects/map-studio/index.html`。
- 変更: 地形・地表 > 水系を選択した場合、`placement-catalog.json` の `assemblyReferences.ASSY_WATER_FLOW_001` を読み取り専用3D品質確認リンクとして表示。既存の独立岩導線と共用し、未承認ASSYの通常配置は禁止。
- コミット: `2d8a2681466c7d60a3fd54d0932cca127923b70d`。
- 検証: GitHub書込成功。Actions/統合/公開/実機は未確認。
- 未解決: 2D編集マップへの流水ASSY実配置・保存・compileMap・scene.bundle.js描画の一貫接続は未実装。プレビュー導線と本編反映は異なる。

### 2026-12-23 2D流水プリセット→3D変換接続（第一段階）
- 原因: 流水ASSYの候補定義・品質プレビューと、本編2D→3D変換の流水パラメータが分離。
- 対象: `dev2-modules/objects/map-studio/index.html`, `compile.mjs`。
- 変更: 2D編集に4種の流水プリセットを追加。JSON保存・復元・入力検証にwaterPresetを追加し、compileMapでwaterAssemblyメタデータと既存水面テクスチャの流速係数を出力。既存water地形セルに適用するテスト機能であり、未承認ASSYの本編自動配置はしない。
- コミット: `d049399e3604312dc1c0f62024b9ae483aeb9241`, `5db48b10e3be540a5a4c72340913a6cb60aabe1f`。
- 検証: GitHub書込成功。compile.mjs変更による自動scene.bundle.js再生成、回帰、統合、公開の結果は要確認。
- 未解決: プリセット別川幅・水面形状・泡・物理・音・個別ASSY配置は未接続。現在は既存水面メッシュの流速のみ。実機確認待ち。

### 2026-12-23 ロード画面CSS構文修正
- 原因: `viewer.html` のstyle中、メディアクエリ後に実際の改行ではなくリテラル `\\n#loading-overlay` が存在。CSSセレクタが不正となり、全画面固定表示が効かずヘッダ下にパネルが流れる原因。
- 対象: `dev2-modules/objects/map-studio/viewer.html`。
- 変更: リテラル `\\n` を実際の改行へ置換。既存のfull viewport overlay・エラー時再試行・画面マスタのスタイルは維持。
- コミット: `40386cbe6d5e70fe53109b3bf1439b7a8f9c013c`。
- 検証: ソース内の不正な `\\n#loading-overlay` 消失を確認。公開・実機表示は未確認。

### 2026-12-23 r44 河床三角形の水面突き抜け修正
- ユーザー実機画像: DEV2 r43で河岸に茶色の三角形が多数露出。原因候補を`terrain.mjs`の`riverLayerMeshes`で特定。隣接陸地高度まで引き上げるriverbedのbankがwater levelを超過していた。
- 対象: `dev2-modules/objects/map-studio/terrain.mjs`, `scene.mjs`, `viewer.html`。
- 変更: 河床の各頂点を水面より最低4.5cm下に制限し、露出した河床三角形を抑止。sceneビルドIDとviewer表示・バンドルクエリをr44へ統一。
- コミット: `5b11b1f4a7fd192642c8c7ac803dcaa5e97789ba`, `e1b9200b6dd8da61e2d6959298e6644066eb7890`, `8e5356281a1ab93f073efdf73cea988312b61c2c`。
- 検証: GitHub書込成功。bundle再生成/統合/公開/実機確認待ち。
- 未解決: 陸側との完全な岸辺接合、流水ASSYの幅・物理・音・泡は別途必要。

### 2026-12-23 r44統合失敗ログ確認・河床テスト契約修正
- 失敗run: `51286628926` job `158427373716`。`Import isolated module payloads`内の `terrain.test.mjs:71` で `AssertionError: riverbed must rise towards dry shoreline`。旧テストは岸側の河床が高いことを要求し、水面突き抜けを防ぐr44の仕様と矛盾。
- 対象: `dev2-modules/objects/map-studio/terrain.test.mjs`。
- 変更: 旧岸上昇アサーションを、全河床頂点が対応する水面より最低4cm下にあることの検査に置換。
- コミット: `b8245764bd01918699d623d32a84bf8ba864b0b5`。
- 検証: GitHub書込成功。新Actions・dev2統合・Pages公開は未確認。

### 2026-12-23 旧3Dフィールド全面置換の方針確定（ユーザー指示）
- 指示: r44までの旧方式の川・3Dフィールドは廃止してよい。専用3Dプレビューで確認済みの流水ASSYを基準に、川だけでなく3D全体を入れ替える。旧3D描画を完成版として延命しない。
- 新方式: オブジェクト一覧を資産管理起点とし、2Dマップ編集データから地形・水流・岩・建物・人物等の共通ASSY/オブジェクトを構築する。流水はくぼみの低所を流れ、川幅・高低差・岩の寸法と配置を個別に変更可能にする。チップ境界の継ぎ目を除去し、スマホ向けに最適化する。
- 移行制約: DEV2 `dev2-objects` のみ変更。`dev2` 統合・DEV2 Pages公開は既存Actionsを使用。旧DEV/STAGE/PROD/旧OWは変更・実行参照しない。2Dが唯一の編集元。旧3Dの撤去は新描画・操作・衝突・ロードの回帰検証後とし、公開途中で画面を破壊しない。
- 現状調査: `map-studio/compile.mjs` が依然 `riverLayerMeshes` で旧水面・河床を生成。`map-tiles/preview.html` の流水ASSY表現は別実装。`scene.mjs` は `compiled.waterFlow` で旧水面テクスチャをアニメーション。つまり全面置換は未実装。
- 進行工程: ①共通ASSYシーンデータ契約と旧/新描画切替 ②流水ASSYのくぼみ・流水・岩を2D→3Dへ接続 ③地形/自然物/建造物/人物の順に共通資産へ移行 ④衝突・アクション・天候・時間・LOD/負荷を検証 ⑤旧描画コードを撤去。各工程の実装・テスト・SHA・公開を逐次追記する。
- 検証: 方針記録のみ。3D全面入替え・公開は未完了。

### 2026-12-23 マップチップ差し替え方針の訂正と河川メッシュ先行改修
- 訂正: `旧3Dフィールド全面置換`は誤解。3Dビューア、カメラ、操作、ロード画面、2D→3D導線は維持する。品質の低い**全種類の3D資産**を高品質なASSY/オブジェクトと交換する。最初はマップチップ全種。完成資産を検証・登録後、既存配置を引き継いで差し替える。
- 実装: `map-studio/terrain.mjs` 河川水面/河床の分割数を3→6へ増加し、岸辺形状の補間密度を向上。`terrain.test.mjs` の頂点/辺共有テストを新分割数へ更新。
- SHA: `da5f6087e46f89d104c780f98ba88e2e73bd423a`、`77c7c9dc08d2c609a0b9c4e0ca7736d62593b177`。
- 検証: GitHubへのコミット成功。Actions/公開/実機検証は未確認。
- **未完了**: これは河川メッシュの先行改修であり、流水ASSYプレビューの高品質な岸・石・泡の本編置換ではない。次工程でプレビュー生成仕様を共通化し、旧水面/河床を置換する。旧画面/操作は変更しない。

### 2026-12-23 流水ASSYプリセットの河岸形状接続（部分実装）
- `dev2-modules/objects/map-studio/terrain.mjs`: 固定の河岸後退率0.14を、2D由来`map.waterPreset`に応じた値へ変更（stream=.27, river=.14, wideRiver=.045, stillWater=.08）。水面メッシュの幅がプリセットに応じて変化し、隣接水チップの共有辺の計算も同値を使用。旧3Dビューア/カメラ/操作は維持。
- `terrain.test.mjs`: 小川と広い川の水面ジオメトリ幅が異なることを検査する回帰テスト追加。
- SHA: `9bf3f9700fdfb7257eb3a613e690c8c1d957fb42`, `55edfabed0582415f3f11f2490dcb7cb587112e2`。
- 検証: GitHub書込済。Actions、統合、公開、実機表示は未確認。
- 未完了: プレビューの高品質な凹地・岩・泡・水材質は未移植。旧河川生成の完全置換ではない。プリセット値はチップ内相対幅であり、メートル指定の正確な川幅とはまだ異なる。

### 2026-12-23 河床と水面の輪郭統一（流水ASSY接続の追加修正）
- 原因: `riverLayerMeshes` の水面は岸から後退した輪郭である一方、河床は各チップの正方形全面に展開され、露出した四角い河床・不自然な岸を生みやすかった。
- 対象: `dev2-modules/objects/map-studio/terrain.mjs`, `terrain.test.mjs`。
- 変更: 河床頂点のX/Zを水面の対応頂点`wx/wz`へ一致させ、四角い河床のはみ出しを抑制。水面より4cm以上低い条件は維持。全頂点のX/Z一致を回帰テストへ追加。
- SHA: `8bc44493124cb54f2af64ead329362f07a5f3007`, `ae4089b46c72bd20f92f2de43a437178bf150ee2`。
- 検証: GitHubへの書込成功。直前の`9bf3f970`に対する地形回帰run `51288949917` は成功。今回の変更後の統合/公開/実機検証は未確認。
- 残: 流水ASSYプレビューの岩・泡・凹地形状・水面材質を本編に移植し、旧品質資産を実際に交換する。旧ビューア/操作は維持。

### 2026-12-23 水面材質の半透明化（マップチップ品質改善）
- 対象: `dev2-modules/objects/map-studio/scene.mjs`。
- 変更: 旧不透明な水面マテリアルを、プレビューに近い半透明描画（opacity .68、depthWrite=false）に変更。河床を透かす。既存ビューア・操作・2D→3D導線は維持。
- SHA: `c7e42e14ae94336f55baad71760240db1c8e15d0`。
- 検証: GitHub書込成功。Actions/公開/実機確認待ち。前段の統合run `51289081438` は取得時点で進行中。
- 残: 流水ASSYプレビューの岩・泡・凹地の本編反映、透過ソートと実機表示検証。現時点で完全置換とは呼ばない。

### 2026-12-23 河床中央の凹地形状（流水ASSY段階移植）
- `map-studio/terrain.mjs`: 河床の一律10cm深さをやめ、水面下12〜34cmの連続的な深さ分布に変更。中心ほど深い河床を生成し、隣接岸側高度の補間と水面下4.5cm制限を維持。
- `map-studio/terrain.test.mjs`: 河床中心が岸寄りより深いことを検査する回帰テスト追加。
- SHA: `9892b276dc44b6f56260456f16da2b099a76a03a`, `0959adb5ee6a94db4f965ce38f138207e6a28281`。
- 検証: GitHub書込成功。直前の`ae4089b4`地形回帰run `51289081466` は成功。今回のActions/統合/公開/実機表示は未確認。
- 残: 岩・泡・高品質水材質の実装と、プレビュー相当の地形接続。既存ビューア/操作/ロード画面は維持。

### 2026-12-23 DEV2統合失敗の原因修正（6x6河川メッシュ）
- 障害: DEV2 isolated module integration run `51289182647` の `Import isolated module payloads` で `terrain.test.mjs:130` が失敗。`3x3 indexed surface has 16 unique vertices` の旧期待値に対し実際は49頂点。地形回帰単独runが成功していても統合内の追加テストで失敗することを確認。
- 原因: 河川分割数3→6に更新後、indexed river surface compaction テストの頂点数16・index54・UV32が未更新。
- 修正: `dev2-modules/objects/map-studio/terrain.test.mjs` の期待値を49頂点・216 index・98 UVに更新。コミット `0f3f50572e27a8b004a371f981e07db78ef1ecfe`。
- 検証: GitHub書込成功。修正後の統合・公開は未確認。岩・泡の移植と水面の実機検証は継続。

### 2026-12-23 DEV2統合再失敗：河川共有辺テストの旧分割数
- run `51289553358` / job `158436986181` の統合 `Import isolated module payloads` が失敗。`terrain.test.mjs:143` の `sloping river cells must meet without cracks`。原因は3x3→6x6河川メッシュ変更後、後半の接続テストが4列/3番目の頂点参照を継続していたこと。
- `dev2-modules/objects/map-studio/terrain.test.mjs` の勾配共有辺、4方向合流点、非対称岸の東西・南北共有辺について7列/6番目の頂点に更新。
- SHA `2aff3be997849b5df7aed68974438430806172d3`。GitHub書込済。修正後のActions/統合/公開は未確認。旧環境は変更しない。

### 2026-12-23 河川テスト修正後のDEV2統合成功確認
- 修正コミット `2aff3be997849b5df7aed68974438430806172d3` に対する `DEV2 isolated module integration` run `51289845787` / job `158437978345` が **success**。地形回帰、REG04、REG05、REG07も同SHAでsuccess。
- 前回の6x6河川メッシュ変更に起因する統合停止は解消。公開先Pagesの表示・実機検証は未確認。
- 残: 流水ASSYの岩・泡の本編移植、現地形の画質と継ぎ目の目視検証。既存ビューア/操作は維持。

### 2026-12-23 流水ASSY岸際泡の本編3Dフィールド接続
- `map-studio/compile.mjs`: 河川の陸側境界に沿って細いfoam quadを作成し、`water-foam`の単一ジオメトリグループへ統合。隣接水チップ間には泡を生成しない。6分割の河川水面頂点に追従し、描画負荷を抑える。
- `map-studio/scene.mjs`: 泡専用の半透明マテリアル（opacity .72、depthWrite=false）を共通キャッシュで描画。水面とカメラ・操作は変更しない。
- `terrain.test.mjs`: 隣接2水チップの外周36セグメント＝144頂点/216インデックス、有限座標を検証。
- SHA: `d55d354aca9ab66fe1cc9ad22cae7bd62a0b6584`, `dc1ab50dba97ab2afae9f58d4d613edc6fb42ffb`, `be0b451300b3fa4c74f09f7e57f46f72e40c665c`。
- 検証: GitHubコミット成功。前段の統合run `51289845787` 成功。今回の泡変更のActions・公開・実機目視は未確認。
- 残: 岩のASSY移植、泡の見た目・水材質・透過ソートの実機検証。旧品質オブジェクトの完全置換は未完了。

### 2026-12-23 流水ASSYの軽量川岸岩を本編に段階追加
- `map-studio/compile.mjs`: 水チップの陸側境界に、決定的ハッシュで疎に5頂点/6面の岩を配置。`water-bank-rock`共有STONEマテリアル・単一indexed meshへ統合。泡・水面・河床の既存グループと独立し、画面/カメラ/操作は変更しない。
- `terrain.test.mjs`: 1セル水面の岩5頂点/18 indexと有限座標を回帰確認。
- SHA: `f1c037b087719bb06d048982d8895ef877c6ae39`, `eb0d9079dbaa79e0cddd1bfa712e4963c03ea2d3`。
- 検証: GitHub書込成功。直前の泡変更の地形回帰run `51290273233` は成功、統合run `51290273228` は確認時点でqueued。今回の岩変更後の統合/公開/実機目視は未確認。
- 制約: 今回は軽量手続き生成岩であり、高品質候補GLBの完全置換ではない。岩材質/造形品質、泡の実機表示、公開状態を継続検証。

### 2026-12-23 実機スクリーンショットに基づく流水音と版表示修正
- 実機画像: 3Dビューア r44、青い不自然な岸縁、平面的な水、流水音が聞こえない。静止画だけでは水のアニメーション有無は断定できない。
- 原因確認: `scene.mjs` は水テクスチャUVスクロールを実装しているが、`viewer.html` に流水音再生処理がなかった。r44は固定のビルドIDであり、旧公開とは断定できない。
- `viewer.html`: ユーザー操作による「流水音を再生/停止」ボタンを追加。WebAudioのループしたフィルタノイズで水音を簡易合成し、停止時はAudioContextをcloseする。自動再生規制に合わせタップで開始。固定表示版をr45に更新。
- `scene.mjs`: ビルドIDをr45に同期。既存3Dビューア、カメラ、スティック、2D→3D導線は維持。
- SHA: `ee8bd6ae8156702b95af24e3a247159612014cda`, `e9e1041cb0cde68bd4ba023a131ded2881b65d8e`, `9831d535a65b15690cb7abc17654f15a6bdb5bd1`。
- 検証: GitHubコミット成功。Actions/DEV2公開/実機音声は未確認。音声は位置連動・水量連動ではない簡易環境音。水面アニメーションと岸縁の画質改善、音量/位置制御は未解決。

### 2026-12-23 ユーザー指示：旧3Dマップの一時表示停止（r46）
- 目的: 既存の低品質3Dマップをいったん消し、今後の流水ASSY等の高品質資産への置換を分かりやすくする。
- `map-studio/scene.mjs`: `renderLegacyTerrain=false` により `compiled.terrain` の描画メッシュ生成を停止。2D原本、地形データ、歩行判定・衝突メタデータ、人物、カメラ、スティック、既存ビューアは保持。旧3D地形の描画だけ停止し、原本データは削除しない。
- `map-studio/viewer.html`: 表示番号をr46（旧3Dマップ表示停止）に更新。scene.bundleのビルドIDもr46で一致させる。
- SHA: `beb15572948e9754e186183ae69e0a24b10c1f34`, `1854afdd5e6c0da78adbee23ce0b24f298d8cd54`。
- 検証: GitHub書込成功。Actions統合/公開/実機表示は未確認。新ASSYの置換が完了するまで旧地形は表示しない。旧DEV/STAGE/PROD/OW変更禁止。

### 2026-12-23 ユーザー明示指示：旧3Dマップをデータごと撤去
- 直前のr46「描画だけ停止」では不十分との指示を受け、`dev2-modules/objects/map-studio/compile.mjs` から旧3D地形/水/泡/岩/崖/滝/境界メッシュの生成処理と水面ASSY生成メタデータを撤去。`terrain:[]`, `waterAssembly:null`, `waterFlow:{dx:0,dz:0}` を出力。旧3Dメッシュデータを新たに生成しない。
- 2D原本セル、地形高度/歩行・衝突メタデータ、3Dビューア、カメラ/スティック、人物・独立オブジェクト配置は維持。流水ASSY候補や2Dマップデータは削除しない。`terrain.mjs` 等の旧関数定義は他参照の可能性があるため現時点では残存し、使用経路から切断した。
- `terrain.test.mjs` は旧生成形状の期待値を削除し、3Dメッシュが空・2D/歩行/配置は維持する回帰検査へ更新。
- SHA: `5daeaf5d4027d70659e4e893782630450a2ec83b`, `9a0e70c1f9001592755c2357e8db4acdc184c38a`。
- 検証: GitHub書込成功。Actions/公開/実機表示は未確認。既存公開済みマップJSONに埋め込まれた3D地形データの物理削除は未実施。旧DEV/STAGE/PROD/OWは変更しない。

### 2026-12-23 マップチップ流水以外・2Dマップの実データ削除（ユーザー明示指示）
- 対象ブランチ: `dev2-objects` のみ。マップチップ流水ASSY `dev2-modules/objects/map-tiles/ASSY_WATER_FLOW_001.json` と個別プレビュー `preview.html` は保持。人物・家具・他分野のGLBは削除しない。
- 物理削除: `dev2-modules/objects/map-tiles/generated-glb/` の非流水候補16 GLB（boulders,clover,dark_soil,dirty_snow,dry_soil,flower_grass,forest_floor,grass,gravel,meadow,moss,moss_rock,pebbles,rock,sand,snow）、`map-studio/maps/DEMO_001.json`・`DEMO_001.draft.json`・`drafts/DEMO_001.json` の保存2Dマップ3件。
- 参照整理: `map-tiles/tile-registry.json` の非流水タイル候補を空にし、`generated-glb/manifest.json` を空にした。`map-studio/demo-map.mjs` の旧自動生成を停止。`viewer.html` は旧データ未指定時にマップを再生成せず、削除済みメッセージを表示。r47に更新、`scene.mjs` のID同期。
- 再生成防止: `.github/workflows/dev2-map-tile-glb.yml` の候補生成jobを無効化。
- 主なSHA: GLB最終削除 `bd4c338e`、レジストリ `30a062b2`、manifest `d97c3939`、demo停止 `dd972578`、生成workflow停止 `7593562c`、viewer `465c2039`、scene `ed747511`。
- 未解決: `map-studio/tiles.json` に旧2Dタイル種別定義が残る（画面・操作・衝突の依存を壊さないため）。`map-studio/terrain.mjs` 等の旧アルゴリズム定義は未使用/参照調査対象。ブラウザlocalStorage内のユーザー端末2D下書き、他ブランチ・公開先の過去ファイル、Git履歴までは削除できていない。今回のActions/公開/実機確認は未完了。

### 2026-12-23 既存建築物対応バッチをマップチップ流水に転用
- 目的: 新規エンジンを作らず既存の共通Blender生成 `dev2-modules/objects/unified/run.py`→`generate.py` と `.github/workflows/dev2-unified.yml` を使う。まず流水ASSY `ASSY_WATER_FLOW_001` に対応する河床マップチップを1件生成・検証する。
- 新規入力 `unified/templates/ASSY_WATER_FLOW_001_TILE.json`: domain=map_tile、9x9の凹地高さ、セル1m、仮材質STONE_GREY_DRAFT、未承認。流水の水面/音/泡はこの地形GLBには未実装、既存ASSY定義を維持。
- 既存 `dev2-unified.yml` に1件の生成・GLBヘッダ/sha256/物理/未承認検証を追加。成果物はActions artifactのみであり、検証成功前にオブジェクト一覧へ自動登録しない。既存建築物・家具・人物バッチは保持。
- SHA: 入力 `02e5a319f115b142084b0b464abbc30deb16ef55`、workflow `54c1d823ade24eb6e899512a5746ccf2e3579158`。
- 未確認: Actions生成成功、GLBの品質/見た目、実フィールド配置、流水ASSYの水面接続。非流水チップや削除済み2Dマップは再生成しない。

### 2026-12-23 流水マップチップ生成エラー修正・画像入力の扱い
- 失敗run `51292508164` の `verify` job `158447077000`: `FileExistsError: /home/runner/work/_temp/unified/ASSY_WATER_FLOW_001_TILE`。原因は共通 `unified/templates/*.json` ループと個別流水検証stepが同一assetIdを2回生成したため。画像欠落がこのエラーの直接原因ではない。
- `.github/workflows/dev2-unified.yml` の共通テンプレートループから流水専用JSONを除外し、専用検証stepで一度だけ生成する。修正SHA `879936e1f3abac9852dc60cfe6fe1a2727fd5b1f`。
- 現在の入力は9x9高さ配列・仮STONE材質のみで画像参照がないため、完成品質の流水・岩・河岸・質感を再現できない。生成成功でも仮形状候補としてのみ扱う。次の本制作は画像/参照素材と既存流水ASSYの部品解析・採寸・材質を既存共通バッチへ入力する。ユーザー許可なく別生成エンジンや非流水マップチップを追加しない。
- 修正後Actions/公開/品質検証は未確認。

### 2026-12-23 画像なし仮流水マップチップ候補の撤去
- ユーザー指示「仮は削除していい」に従い、仮入力 `dev2-modules/objects/unified/templates/ASSY_WATER_FLOW_001_TILE.json` をGitから物理削除（SHA `45bd0d114d71e3068eec10b4b96151bce6e3682d`）。
- `.github/workflows/dev2-unified.yml` からこの仮チップを生成する専用stepと一時的なループ除外を削除（SHA `70a2ec4f355b2d86e35ede8abd9e26b5ed92fbe1`）。既存の建築物・マップチップ共通生成エンジンは維持。
- 既存流水ASSY `map-tiles/ASSY_WATER_FLOW_001.json` とプレビュー `map-tiles/preview.html` は削除しない。Actions一時成果物はGitの追跡ファイルとは別であり、過去の実行artifactの削除は未実施。
- 今後は画像・参照を基準に既存バッチへ入力し、仮形状を完成品として登録しない。

### 2026-12-23 平原サーフェス・マップチップの登録（画像実体は未登録）
- `dev2-modules/objects/map-tiles/tile-registry.json` に `MAP_TILE_GRASSLAND_001`（平原・草地サーフェス）を `pending-texture-asset` / 未承認として登録。SHA `7d0eab9d73fb301931b4947b7f4333cf70808eb2`。
- 同一ワールドUV原点・同一UVスケール4m・repeat・mipmap・境界アルファマスクによる異材質混合を継ぎ目対策条件とする。隣接タイル間の法線連続性検証も必須。
- このチャットで生成した画像は素材一覧の概念シートであり、個別のシームレス画像ファイルをGitHubに格納できていない。`albedoPath` 等はnull、GLBも未生成。シームレス性は未検証。公開・本編配置禁止。
- 次工程: 平原草地の単一正方形シームレスAlbedo素材を作成・GitHubへ実体登録し、既存サーフェスに貼って4方向繰り返しの継ぎ目検証。新規生成エンジンは追加しない。

### 2026-12-23 静的サーフェスマップチップ方式へ変更
- ユーザー指示: 水も動的流水表現を使わず静的テクスチャとする。マップチップは最適化した画像を軽量サーフェスへ貼ったもの。既存エンジンを維持し新規生成エンジンは作らない。
- チャット生成の素材一覧画像を元に、草地・濃い草地・草土混合・土・砂利・岩・雪・川底・静的水面・苔岩の10種類のWebP(512x512,品質80)と4m四方2三角形のGLBをローカル生成し `map_tile_surfaces.zip` に格納。画像一覧の切り出し・境界ブレンドによる試作品であり完全シームレスは未検証。GitHubへのバイナリ登録・DEV2公開は未実施。
- `dev2-modules/objects/map-tiles/tile-registry.json` の既存 `MAP_TILE_GRASSLAND_001` を `artifact-generated-awaiting-repository-upload` に更新（SHA `217c2df90099b7b27eb52b87d9f371178c3209e6`）。GLB実体はチャット成果物にのみ存在するためrepoPathはnull。未承認・公開禁止。
- 注意: 既存流水ASSY定義は残るが、実フィールドでは動的流速・泡・音・物理を接続せず静的水面素材を使用する方針。正式登録にはGitHubへのバイナリ配置、繰り返し境界の実測、ビューア確認が必要。

### 2026-12-23 静的サーフェスマップチップのオブジェクト一覧→2D配置接続
- `map-tiles/tile-registry.json` の既存 `MAP_TILE_GRASSLAND_001` に一意な2D tileId `grassland_surface`、walkable、2D表示色を付与。SHA `970daa9d614c289d0faf3eb4f523b5161e6b3fbc`。
- `registry.html` は従来 `x.id/x.material` のみを期待し、objectId登録チップが一覧で undefined 表示となっていた。`objectId/name/texture/surface` に対応し、未承認のまま「2Dマップに配置」リンクを表示。SHA `15d3fd02bee6d0bc7ae5e41dabaf77e0e3a8caa7`。
- `map-studio/index.html` は既存 `tile-registry.json` から静的surfaceチップを2D地形カタログへ追加し、URL `?tile=grassland_surface` から地表モードで選択。SHA `c1922aa3732fc253fa5038b36fe4247ceb22a873`, `31dc9267ad6df27fbfea6ae1b0c80b58fdb4f32a`。
- 旧 `demo-map.mjs` は削除済みマップを復活させるため、2D初期化から呼び出しを撤去し空グリッドを使用。localStorageの旧2Dドラフトも自動復元せず、明示的な「復元」ボタンのみ利用。SHA `d69fcc9db6090fa74905ca1c5da0f8abc7c17ad2`。
- 制限: WebP/GLBの実体はチャットZIPのみ、GitHubには未登録。2D編集では色付きチップを配置・保存できるが、既存3D compileMapはterrainを空で返すため3D描画には未反映。UI実機検証・DEV2統合公開は未確認。承認扱いにはしない。

### 2026-12-23 2Dマップチップ確認導線と回帰テスト修正
- 確認URL: `https://yamadayoshitaka.github.io/hai-gin-rpg-dev2/objects/registry.html?domain=map_tile`、`https://yamadayoshitaka.github.io/hai-gin-rpg-dev2/objects/map-studio/index.html?tile=grassland_surface`。DEV2統合公開の反映・端末動作は別途確認が必要。
- 失敗run `51297503062`: `tests/map-tile-registry.test.mjs` が削除済みの旧16種類GLB・ID・材質定義を必須とするため失敗。現在の静的サーフェス登録（objectId・tileId・未承認・静的surface）に対応した検証へ変更。SHA `91281d2e4e156118b25dc3d5f2e0a9a3f40bb8e9`。
- 画像・GLBのGitHub実体は未登録。表示できるのは2D配置色とメタデータのみであり、3Dで実テクスチャ表示は未対応。公開成功や実機確認を推定しない。

### 2026-12-23 ユーザー指示: 現在のマップチップ6件（流水含む）と関連GLB削除
- `dev2-modules/objects/map-tiles/ASSY_WATER_FLOW_001.json` 削除 SHA `4b20a32a`、`ASSY_ROCK_001.json` 削除 SHA `e97a782e`。
- `dev2-modules/objects/unified/examples/MAP_TILE_CANDIDATE_001/` の `candidate.glb` 削除 SHA `957088ec`、`candidate.json` 削除 SHA `16962d19`、`preview.jpg` 削除 SHA `b70387ba`。
- `map-tiles/tile-registry.json` を空配列へ SHA `989becde`、`objects/registry.json` のdomain/categoryId=map_tile候補を除外 SHA `123a553e`。
- `map-studio/placement-catalog.json` の削除済みASSY参照を撤去 SHA `ba2cf584`、旧ASSY存在を前提としたテストを更新 SHA `e76592a5`。
- 非マップチップGLBと2D編集画面・一般地形ツールは保持。生成済みZIPはチャット添付でありGitHub未登録。公開反映・テスト成功は未検証。

### 2026-12-23 新規静的サーフェス10件を旧候補の代わりに登録
- ユーザー指示により、削除した旧6件・流水ASSYは復旧せず、チャット成果物 `map_tile_surfaces.zip` に存在する10件（grassland,dense_grass,grass_soil,soil,gravel,rock,snow,streambed,water_static,moss_rock）を `map-tiles/tile-registry.json` に新規登録。SHA `29b28bef238f33138675e74be8d4903d4c5fbaf7`。
- `registry.html` で2D配置導線を保持し、GLB未配置なのに3D品質確認リンクを表示する問題を回避。SHA `534074cb19cbbfe690c2754186ac669e4ba66186`。
- 現在は10件のメタデータのみ登録。WebP/GLBのバイナリはZIP内にありGitHubには未転送、未承認、公開利用禁止。2Dスタジオは既存のtile-registry読み込みで候補を列挙できる設計だがDEV2公開反映・実機操作は未検証。旧流水ASSYを復活させない。

### 2026-12-23 DEV2 terrain regression 修正
- 失敗run `51298230460` (SHA `1fdd0dff`): `tests/map-tile-registry.test.mjs` が削除済み `ASSY_ROCK_001.json` を参照し ENOENT。後続 SHA `e76592a5` で旧ASSY参照を撤去済み。
- 後続失敗run `51298447477` (SHA `534074cb`): 旧登録0件を前提とした `assert.equal(...tiles.length,0)` が新規静的サーフェス10件と衝突。10件を期待するよう修正 SHA `940be7be7a2797b26edce8734e1e3417a3b39bda`。
- 修正後のActions成功・DEV2統合公開は未確認。次のrunで検証すること。

### 2026-12-23 マスタ駆動マップ再構築開始
- ユーザー指示: 旧地形・旧流水ASSYの固定実装を廃し、マスタから2D配置・3D生成を連携。既存3Dビューアのカメラ/操作/ロード画面は維持。
- `map-studio/compile.mjs`: 固定 `terrain:[]` を撤去。各セルを `tiles` マスタから解決し、未登録IDはエラーにする。terrainへ座標・タイルID・objectId・高低差・歩行可否・GLB/テクスチャ参照を出力。SHA `9efba88cc0f93b3eab41b0d202fc66764ec3bd59`。
- 未完了: ビューア側のterrain描画接続、WebP/GLB実体アップロード、旧デモ依存テスト刷新、Actions検証。これらが完了するまで3D表示成功を主張しない。

### 2026-12-23 全オブジェクトのマスタ・アクション唯一基準（必須）
- 適用範囲: 人物・モンスター・建物・家具・地形・水・装備・小物、全DEV2オブジェクト。対象ブランチは dev2-objects のみ。
- オブジェクトの存在・構成・材質・資産パス・配置/承認状態はオブジェクトマスタを唯一の基準とする。動作・状態遷移・モーション・物理効果・発火条件はアクションマスタ/ルール/バインディングを唯一の基準とする。
- コードに個別オブジェクトID/種類を固定して造形・挙動・動作名を決定する実装を禁止。共通の移動・回転・変形・衝突・物理演算・アクション実行・ロード・描画、最適化処理のみを許容。必要な挙動はマスタに追加して実行する。登録削除はマスタと参照整合性を起点にする。
- 既存の動作・描画を一括削除して破壊するのではなく、マスタ化した機能ごとに固定処理を撤去する。旧環境の変更は禁止。
- 第一段階: `map-studio/avatar-motion.mjs` のクリップ名の正規表現による人物専用推定（idle/walk/run/日本語別名）と固定ID配列を廃止し、アクションマスタのlocomotionポリシーとclipBindingだけで解決。SHA `aa949ed6e143718e519c3c329843abf318d09b19`。
- 残課題: ビューア内の固定キャラクタ挙動/地形生成/各オブジェクトの個別処理を棚卸しし、順次マスタ駆動へ移行。全固定コード削除、実機/Actions検証は未完了。

### 2026-12-23 新規マップチップ10件を共通オブジェクトマスタに統合
- `dev2-modules/objects/registry.json` に `MAP_TILE_SURFACE_001`〜`010` を登録。ID/分類/名称/タイルID/材質・GLB予定名/歩行可否/未承認・アップロード待ちを管理。SHA `bf515656ea77ee8cf4ae5aec7048130b46956fd1`。
- `registry.html` のtile-registry別注入・流水ASSY固定注入を撤去。オブジェクト一覧は共通registry.jsonのみを起点にする。旧流水・破壊音固定試験リンクも撤去。SHA `d9a37136c41f2dac455e2c75507100e7ea52f046`。
- `tile-registry.json` は現時点で2Dスタジオ互換の配置カタログとして残存。次工程で共通マスタから生成/参照する形に一本化すること。WebP/GLB実体のGitHubアップロード、統合・公開、画面検証は未完了。

### 2026-12-23 公開画面に旧地形が残る不具合
- ユーザー画面では「マップチップ・地形(6件)」と旧緩勾配・急勾配・石段差・岩の崖が表示。DEV2公開は旧版のまま。原因: DEV2統合失敗と、共通registry.jsonに旧slope4件が残存。
- 旧4件を共通マスタから削除 SHA `3dc352c502dff085220e142ea541fa4eb02fb187`。新サーフェス10件は保持。
- 統合失敗run `51300245096` は `terrain.test.mjs` が旧 `terrain:[]` を要求していたため。マスタ駆動コンパイラに合わせてテスト修正 SHA `193519627fe4ef6b1e406b0ac814ac27a5faea38`。
- 旧表示の6件のうち他2件は画面で未確認。公開統合成功・残存項目・表示10件を未検証。追加削除は実ID確認後に行う。

### 2026-12-23 マスタ削除の全画面反映方針・2D導線修正
- 問題: オブジェクト一覧以外の2D配置画面が `tiles.json` と `tile-registry.json` から旧地形候補を再投入していたため、共通オブジェクトマスタから削除しても表示が消えない。
- `map-studio/index.html` の地形候補を共通 `registry.json` の生存オブジェクト（categoryId=map_tile, surface.static）からのみ生成するよう変更。固定 `tiles.json` の地形候補注入と `tile-registry.json` の別注入を停止。配置カタログの参照IDも生存マスタでフィルタ。SHA `ad99aeac85d4d077033aeb3dace3a9bb238e0fad`。
- マスタ削除で一覧/2D選択候補から消えることを必須契約とする。保存済み配置の参照は破壊的自動削除ではなく未解決参照として検出・修復対象にする。全画面・3Dビューア・Actions成功検証は未完了。

### 2026-12-23 画面構成マスタを全UIルートとする必須仕様
- 画面構成マスタを既存/新規の全画面・画面遷移・UI部品の唯一のルートとする。UIイベントは画面構成マスタでアクションIDへバインドし、共通アクションマスタ/ルール/ランタイムで実行する。対象オブジェクトは共通オブジェクトマスタからのみ解決する。
- 必須経路: UI入力 → 画面構成マスタ → アクションマスタ → 共通アクション実行エンジン → オブジェクトマスタで解決した対象。
- 画面固有の動作ロジック、固定オブジェクトID、独立オブジェクト一覧、未登録アクション実行を禁止。削除済み対象は全画面非表示・アクション拒否。新規画面も登録がない場合は検証エラー。
- `map-studio/screen-object-master.json` にarchitecture契約を登録 SHA `51f295b5a4ae1f92ffd8d64b0a69ec595d628a92`。これは契約定義であり、全画面のランタイム配線/自動検証は未実装。

### 2026-12-23 全画面ルート統一の実装開始
- 共通 `screen-action-router.mjs` を追加 SHA `1c62099498ee55afdd94ec3ab747f80648625972`。画面構成マスタの画面/部品/イベントを照合し、アクションマスタに存在するIDのみ共通dispatchへ渡す。削除・retiredオブジェクトは一覧から除外し操作拒否。個別人物/地形ロジックなし。
- `map-studio/screen-object-master.json` に共通ルーター・検証・削除連動の契約を追加 SHA `9f950932d6302ecf5015740b546244ec0d5d354b`。
- 共通ルーターの契約テスト追加 SHA `a692a87ee76cff8eec9924fe7fe88aa1a71ccd62`。
- 未完了: 画面構成マスタの全画面/全操作部品の登録、各画面から共通ルーターへの実接続、固定実装の棚卸しと撤去、Actions成功・DEV2統合公開・実機検証。現時点で全画面修正済みとは扱わない。

### 2026-12-23 一元管理移行と統合ゲート改修継続
- 統合run 51301172056失敗原因: `.github/workflows/dev2-integrate.yml` が廃止した固定地形デモの `placedTiles`、`tileRegistry`、固定三角形数を要求。新規空マップ契約と共通オブジェクトマスタを使う検証に変更 SHA `34fbc61f9b6c247b6b3d6c33291d3ed5ce675deb`。
- 地形回帰run 51301738747は旧固定滝・河川デモなど4テスト失敗。未解決。全画面ルーター実接続・全画面マスタ登録・公開成功も未解決。完了報告禁止。

### 2026-12-23 全画面一元管理継続・地形統合修正
- 旧固定川デモを前提とする地形回帰テストを、削除済み旧地形が再生成されない検証へ置換 SHA `896317641c0bbdf0ea1171c93acd4401ffaace8e`。
- 2Dマップの初期セルに旧 `grass` IDが残る不具合を修正。共通マスタの最初の有効な地形を初期値とし、孤立した旧IDを `orphanedTileId` に保持して有効地形へ置換 SHA `d3ed91503acfbcca4087df49d3cf228fc637dc9e`。既存保存データの全読込経路の検証は未完了。
- 統合 Actions は SHA `34fbc61f` 時点で成功。以降の変更の統合/公開成功は未確認。全画面のルーター実接続と固定コード除去は未完了。

### 2026-12-23 一元管理継続: 地形回帰と画面ルート接続
- `terrain-regression.test.mjs` の旧固定岩/滝メッシュ・旧メッシュ頂点前提の3テストを、共通マスタ駆動コンパイルの地形セルメタデータと旧生成物非復活の検証に変更 SHA `6af32e8049050dbcd51adaa63d2eebb34be0007e`。Actions成功は未確認。
- `screen-action-router.mjs` に既存 `screen-layouts.json` と `ui-components.json` の合成機能を追加。未登録UI部品を持つ新規画面は拒否 SHA `b16589bd507f2954a4a2872deeef5992483b531c`。検証追加 SHA `a209cc91c8ee7528dc5f1a294c6922b241b14a0f`。
- 全画面の実イベント接続・固定ID撤去・公開検証は未完了。新規画面の登録検証は共通関数の単体テスト段階。

### 2026-12-23 マスタ変更即時反映
- 共通ルーターのオブジェクト一覧/参照/アクション検証を毎回現在の共通マスタから解決する方式に変更。生成時の固定スナップショットを撤去し、削除・retired・disabled・active=falseを即時除外 SHA `0c01cc4062fd2d35da7eef0fa157868c04a0aaf7`。
- 同一ルーター生成後のマスタ削除・無効化連動テスト追加 SHA `405fcf2d66fa9390d7a4640c172f5b2e2b91c487`。
- 未完了: 既存全画面への実配線、画面マスタ完全登録、固定一覧/固有アクション撤去、全画面自動監査、最新統合公開/実機検証。

### 2026-12-23 UI画面構成マスタ実登録
- `map-studio/screen-object-master.json` に既存 `screen-layouts.json` の field/dialogue 2画面と `ui-components.json` のスティック/アクションボタン/メッセージ/HP/地図ボタン5部品を統合登録。スティック移動→walk、アクション→inspect を共通アクションマスタIDへ紐付け。SHA `8101e94e12e2831c7fe42ddfbdf97fee5227c365`。
- 実画面の部品参照・アクションID整合性テスト追加 SHA `c762b2dbea1c1af8d71e5c07e3f22ad57dfa1f75`。
- 未完了: 画面数は2画面のみで全DEV2画面ではない。画面ランタイムへのイベント接続、画面遷移、固定ID撤去、全画面自動監査、統合/公開/実機検証。

### 2026-12-23 DEV2全HTML画面のマスタ登録
- `dev2-modules/objects/` 配下で現存する16 HTML画面を `map-studio/screen-object-master.json` の `screens` に登録 SHA `1392dbc4841a7238ef588712b7ee4db7184f846d`。既存field/dialogueと合わせて18画面定義。各HTML画面のイベント接続は未実装で `registered-pending-runtime-binding` と明示。
- 今後新規HTML画面を追加した際に、画面構成マスタ未登録なら失敗する再帰検証テストを追加 SHA `e1fe951f2fdb27ca4b86ea6d60126504c63440a2`。CIへの接続・テスト成功は未確認。
- 残り: 全画面の実UIイベント配線、固定ID/独立一覧撤去、監査テストCI実行、統合/公開、スマホ確認。

### 2026-12-23 全画面登録ゲートCI接続
- `.github/workflows/dev2-terrain-regression.yml` に `screen-action-router.test.mjs` 実行ステップを追加し、画面構成マスタ未登録HTML、未登録UI部品/アクション、オブジェクトマスタ削除反映の回帰検査をCIに組み込んだ SHA `6797fa05ae961c39cac638f38b800446a5bedb89`。
- CIはrun 51304498553で実行中（記録時点）。全画面のイベント実配線、固定ID撤去、統合公開・実機検証は未完了。

### 2026-12-23 オブジェクト一覧の画面マスタ強制・固定試作復活防止
- `registry.html` でマスタ外の TABLE_001 試作プレビューを直接注入する固定処理を削除 SHA `6bfdf15165d2fd90f69590a94dcc30f75c3b644a`。
- 同画面のロード時に `screen-object-master.json` の画面登録を検査し、共通オブジェクトマスタの retired/deleted/disabled/active=false を非表示にする SHA `c2c1ee2e06bde03990ff73cb28b7614d20c87aac`。
- 回帰テスト追加 SHA `67d8089b99dcfe5b37d7a16d98fe98b50143b9bf`。CI run 51304769901と統合run 51304770244は記録時点で進行中。
- 未完了: 残る15 HTML画面と3Dビューアの実イベント配線・固定データ撤去、全画面動作確認、最新統合/公開/スマホ検証。

### 2026-12-23 アクション/詳細画面の固定ID例外撤去
- `actions.html` の `TERRAIN_MATERIAL_###` 固定パターンによるマスタ外対象通過を削除し、共通registryに登録された有効オブジェクトのみ許可 SHA `b29816f88ff6cadc45fe81532d6b3acfa6375e2c`。
- `detail.html` で deleted/retired/disabled/active=false を拒否 SHA `ab6ab9dc1adc9f28e4d4687d3a5b84f07282cd84`。回帰テスト SHA `d0be08b20e940d2c66315487a65c147759555587`。
- 残り: その他画面の固定参照撤去と共通イベント実接続、最新CI/統合/公開・スマホ検証。

### 2026-12-23 3画面のマスタ参照統一
- `behavior.html` は対象を共通registryの有効IDのみとし、固定CHAIR_001導線を撤去 SHA `1d4fec37ad1f1a22cb8b12bd431231e12259aecc`。
- `review.html` は無効・削除済み対象およびASSY承認候補を除外 SHA `a32ee9fc118ef97f8aa2ce14fa13ae4f2d8f7713`。
- `structure.html` は共通registryに未登録/無効なIDを拒否 SHA `e0d7c0547998e9d816e7692133729ba08bba3b26`。
- 残り: 他画面・3Dビューアの統一、全イベント配線、CI/統合公開/実機検証。

### 2026-12-23 モデル確認・登録・3Dビューアの対象一元管理
- `model-inspection.html` を共通registryの有効IDのみ閲覧可能に変更 SHA `bd01d4d83ff094b447b77e08e79a4adde58bfc81`。
- `register.html` の候補登録要求画面で未登録/削除済み/無効な対象を拒否 SHA `817a4b948ba90588952f5f59c6ca6350d2602e7c`。
- `viewer.html` で3Dモデルのグラフ解決前に共通registry有効IDを確認 SHA `55c9579e77218eba139b42ed6f504cc1bb71b481`。
- 残り: ほかの画面/マップ専用3Dビューアの完全配線、共通アクションイベント統合、最新CI/公開/実機確認。

### 2026-12-23 オブジェクト生成スタジオの固定ID/削除復活防止
- `dev2-modules/objects/index.html` のアクション管理リンク固定CHAIR_001を撤去。選択肢は共通registryの有効IDのみとし、URLに指定された未登録IDをselectへ追加する復活処理を禁止 SHA `8a8f8df4159301df2d6855c5829f1f5d029b9fcb`。
- 退行防止テスト追加 SHA `3daa5e83ad1159a0bd8fe689054753dfe1d313cc`。
- 残り: マップ専用3Dビューア・階層画面等の統一、UIアクション実接続、CI/統合公開/実機確認。

### 2026-12-23 3Dマップ/世界階層/マップチップ画面の実行時登録ゲート
- 共通画面構成マスタを `cache:no-store` で読み、画面ID未登録なら起動を拒否する `map-studio/screen-root-guard.mjs` 新設 SHA `aec9c80c3f87ebc686797c26f9e834d26e0ebe26`。
- 3Dマップビューア SHA `311a6ca47b4178808c34414961e38e3546d0691b`、世界階層画面 SHA `4ff796f33f438e645af8afdd1da983681b7c6dd1`、マップチップ品質ビューア SHA `68b45967f4256bb0e3cc59667b64c5b4eca347bb` に実行時ゲートを接続。
- 回帰テスト SHA `1149c739f03430051967c096ee478af6d0c90efa`。
- 未完了: 全画面への共通アクション実イベント配線、固定管理処理の全廃、最新統合/公開/スマホ実機検証。

### 2026-12-23 全16 HTML画面の実行時画面構成マスタゲート完了
- 前回3画面に続き、残る13画面にも `screen-root-guard.mjs` を接続。アクション/挙動/詳細/生成スタジオ/モデル確認/登録/一覧/レビュー/構造/3Dビューア/2Dマップ/共通スタジオ/物理エンジン。物理エンジンは登録確認後に bundle を動的importする。
- 代表SHA: 画面 `7924b041f`, `7214b1fed`, `06ca998d`, `4465db666`, `f332fef3a8b8dcf1ffcbf795636e0de8c3478d83`。全HTML走査で未接続画面を検出する回帰テスト SHA `f6e2514e63c0d1034358d173cc9be92f6acbfce5`。
- 画面登録ゲートは実装完了。ただし各ボタン/スティックの共通アクションマスタ実イベント配線は未完了。最新CI/統合公開とスマホ動作は未確認。

### 2026-12-23 3Dマップ流水音の共通アクション実接続
- 共通 `action-master.json` に `toggle_water_audio` を追加 SHA `75eda43529edc7282cfbe7862d5f2462f232b051`。
- `screen-object-master.json` に `water-sound-button` と3Dマップビューアへの配置を追加 SHA `892bed1da37ae8327b2c3b211a0af4e89aef20cc`。
- `map-studio/viewer.html` の実クリックを `createScreenActionRouter.invoke` 経由に切り替え、登録アクションのみ既存音声処理を実行 SHA `3b2f964351532baaa2daa611e640689dd61aeecb`。
- マスタと実クリックの整合回帰テスト SHA `338be4f2147870a601903cb09356525b61b9123f`。
- 残り: その他ボタン/スティックの共通アクション実接続、CI/統合公開、スマホ実機確認。

### 2026-12-23 マップ操作イベント2種の共通アクション実接続
- `action-master.json`: `set_walk_speed` と `reload_map_viewer` 登録 SHA `185ce1a1d57c7e459c825ac3d0cdbdd1c9c90492`。
- `screen-object-master.json`: `walk-speed-slider` / `map-retry-button` を3Dマップ画面に登録 SHA `9b273a3beedc63b8dfdb50dc237f7c1eb3df014d`。
- `map-studio/viewer.html`: 速度変更、通常/エラー画面再試行ボタンの実イベントを `screenRouter.invoke` 経由へ変更 SHA `ad7f59b6a819d441c93a4b348a112d28a3595db2`。
- 回帰テスト SHA `55a0098aa359989e4557205a89ae8879efcdc964`。
- 未完了: 全UI（移動スティック・他スタジオ操作等）のマスタ経由統一、公開先と実機の確認。CI実行結果は別途確認。

### 2026-12-23 3Dマップ人物・配置資産の無効化連動
- `map-studio/viewer.html`: テスト人物選択から retired/deleted/disabled/active=false を除外。候補建物/物品/マップチップの3Dシーン投入も active=false を除外 SHA `6b0f8fc31dafda4e0ab19d252df5930640499829`。
- 共通オブジェクトマスタの削除・無効化が3Dマップ候補表示に反映されることを検査する回帰テスト SHA `53fb127a2b8ac853f5ea3c19026623f429660b35`。
- 未解決: 全スティック・その他UIイベントの共通アクション接続、最新CI・統合公開、スマホ実機検証。

### 2026-12-23 登録済み3Dマップから削除オブジェクトの復活防止
- `map-studio/viewer.html`: 登録済みマップと2Dプレビュー由来の compiled マップ双方で、3D描画前に `data.instances` を共通オブジェクトマスタの有効 `assets` に存在するものだけに絞り、削除/無効化済み資産の残存配置を除外 SHA `3e3becbd5be7d370915049b78c7153e1d8295a2b`。
- 回帰テスト SHA `e6cb0fbf1fd9840ecdeeaec235d5663f6063787c`。
- 残り: スティック等の共通アクション接続、最新CI・統合公開、スマホ実機検証。

### 2026-12-23 歩行試験起動の共通アクション接続
- `action-master.json`: `start_walk_test` 追加 SHA `a0bc0aa964bc4e54be0c1f9dc1501e378fe7cd59`。
- `screen-object-master.json`: `walk-test-button` 登録 SHA `9f1c6d18d9a4ebc6c8e7a8e53e578ca45e8f2945`。
- `map-studio/viewer.html`: 3D歩行試験開始を `screenRouter.invoke` に変更 SHA `7ea2fac4392850919cbfd0802018dc661d4ca25b`。
- 回帰テスト SHA `c03deeb0063ef33089aecf71ef1b0cb9de50d984`。
- 第1工程は未完了: スティックの軸入力や他画面UIの共通アクション配線が残る。

### 2026-12-23 テスト人物選択の共通アクション実接続
- `action-master.json`: `select_test_avatar` 登録 SHA `0f8af06f7d8bb81f46e96753814fe10772112637`。
- `screen-object-master.json`: `test-avatar-select` 登録 SHA `a60c6b6f42b14e3b790ba01481a3399d033073ba`。
- `map-studio/viewer.html`: 人物選択変更を `screenRouter.invoke` 経由へ変更し、無効化/削除済みモデルはURL遷移前に拒否 SHA `9234670a0bc5ec1018b8fa8acfc3642dbab63423`。
- 回帰テスト SHA `59be98c3d207125b2aa64112ef53232f6cbadf6a`。
- 第1工程残: スティック軸入力と他画面イベントの共通アクション接続。公開・スマホ実機検証は未確認。

### 2026-12-23 全画面共通の部品登録整合検証
- `map-studio/screen-root-guard.mjs`: 画面IDの未登録・重複、共通画面部品IDの重複、画面への未登録部品参照・重複配置を起動前に拒否 SHA `ea5a37ff4159f8ce752afeed83876fb71622356e`。既存16画面すべてが同一ガードを呼ぶ。
- 回帰テスト SHA `c4b3d11898e0379f6251f141959a8f6ae506788a`。
- 残り: 各画面イベントの共通アクション実接続（特にスティック）、統合/公開/スマホ検証。

### 2026-12-23 共通アクションマスタ参照整合の起動時検証
- `screen-action-router.mjs`: 画面部品の全イベントが共通アクションマスタに存在することをルータ生成時に検証し、未登録アクション参照は起動前に拒否 SHA `aa732a5ad7e63458e7617e4e68cf3c3a4eabab76`。
- `screen-action-router.test.mjs`: 未登録参照の拒否と本番マスタ整合をテスト SHA `5316882ff828c9ec69269cde6c742ed251e9cb55`。
- 残り: スティック実入力を含む全画面イベントのルータ接続、公開/スマホ確認。

### 2026-12-23 3D→2Dマップ戻る操作の共通アクション接続
- `action-master.json` に `open_map_editor` 追加 SHA `c16de1d203eceb36b9c9fa9f584bb55c93b22e7d`。
- `screen-object-master.json` に `map-editor-back` 登録 SHA `b2616bc5d1625253e1eca7eec1daf7aaa66be448`。
- `map-studio/viewer.html` の戻るリンクを `screenRouter.invoke` 経由へ変更 SHA `dce649d5f82221017f7eb55b12aa46a80838b1e6`。
- 回帰テスト SHA `d293a7acda6016f028ef831acc75e7b7288a8f5d`。
- 第1工程未完了: スティック軸入力・他画面操作の共通アクション接続。

### 2026-12-23 世界階層管理画面の操作4種を共通アクション実接続
- `action-master.json`: 階層追加/保存/JSON出力/JSON読込の4アクション登録 SHA `c70b6fb42b4139d231b6db5587e9ca780967aa38`。
- `screen-object-master.json`: 4操作部品とイベント登録 SHA `49a512271880eaa02d611776fa29ae0153dc3922`。
- `map-studio/hierarchy.html`: 4操作を共通 `createScreenActionRouter.invoke` 経由に切替。世界階層データは従来通り専用の階層構造として保持 SHA `5c15fda284308a498fef1cd774f3c7c6f6ca1979`。
- 回帰テスト SHA `f0c9eb214ae0fe3d588fa07659cfb80e0f5ec988`。
- 未完了: スティック軸入力と他画面UIの共通アクション配線、公開・スマホ実機検証。

### 2026-12-23 世界階層の3Dマップ遷移修正
- 原因: `map-studio/hierarchy.html` の「3Dマップを開く」が `index.html?compiled=` を参照し、2D編集へ戻っていた。
- `action-master.json`: `open_compiled_map` 登録 SHA `cc1216622267d18e4b088d24715f0ff8e81dbff7`。
- `screen-object-master.json`: `hierarchy-open-map` 登録 SHA `3e20cad500fed4927b79ea37770ce79a08915bad`。
- `hierarchy.html`: 遷移先を `viewer.html?compiled=` に修正、共通アクション経由で登録マップパスを検証して遷移 SHA `53c25faf64408b39cb693b968c99bb4574bf15a0`。
- 回帰テスト SHA `186313708f9d6cfe47dda30d0010c78d6bad23fa`。公開/実機は未確認。

### 2026-12-23 3Dマップスティック画面構成マスタ登録
- `dev2-modules/objects/map-studio/screen-object-master.json` の `objects/map-studio/viewer` に共通 `analog-stick` 部品参照を追加。左下配置（16px,24px）。新規スティック実装は追加せず既存入力処理を保持。
- SHA: `f94e6d2bb8dcaa19d37b028e1caf75385d80a158`。
- GitHub書込成功。共通アクション `walk` の軸値実配線、入力イベント実行、CI・統合・公開・スマホ実機確認は未完了。既存3D描画・人物・操作の成功を推定しない。

### 2026-12-23 3D移動スティック軸入力の画面→アクションルート接続
- `map-studio/viewer.html`: 既存3Dシーンのスティックpointer入力をcapture段階で読み、画面構成マスタの `analog-stick.move` → アクションマスタ `walk` → `screenRouter.invoke` に渡す。軸値の有限性/最大長を検証。pointerup/cancel/blurではゼロ入力を通知。
- 既存scene.mjs/scene.bundle.jsの移動・カメラ・スティック処理は変更しない。今回のアクションdispatchは軸値検証までであり、移動物理の入力源を共通アクションランタイムに一本化したわけではない（二重移動はさせない）。
- SHA: `fe14ef6c63c365e3cbda2494137bcfa7d3bddd5e`。
- 未完了: 実移動処理の共通ランタイムへの統一、他UIイベント、回帰CI・統合・公開・スマホ実機確認。

### 2026-12-23 スティック捕捉ポインタの連続入力補正
- `map-studio/viewer.html`: captureされた同一pointerIdの移動は、指がスティック表示領域の外へ出ても共通アクションルートへ通知する。別指のpointerdownによる操作ポインタ上書きを防止。
- コミット `ddb1d89eb1b563edaa6c6edd2cb1c1ad491f0765`。GitHub保存成功。実機・ビルド・公開未検証。scene.bundle.jsは変更していないため移動物理共通化は未完了。

### 2026-12-23 スティック入力の画面非表示時リセット
- `dev2-modules/objects/map-studio/viewer.html`: `visibilitychange` でページ非表示時にゼロ軸通知・操作ポインタ解除を追加。`blur` と共通関数化。共通アクション通知Promiseの失敗をcatchし未処理拒否を防止。
- コードSHA `4691aa526d758614f4fd2f7d6b6eb36881f3b286`。GitHub書込確認。CI/統合/公開/実機は未検証。scene.bundle.jsは変更していない。実移動物理の共通化は未完了。

### 2026-12-23 3D移動スティック軸のマスタ設定整合
- `map-studio/viewer.html` の共通アクション通知軸値を `screen-object-master.json` の `analog-stick` の `diameterPx` と `deadZone` に基づき算出するよう変更。既存 `scene.mjs` の42px操作半径/7pxデッドゾーンと揃えるため `deadZone=1/6` とし、42px半径を維持。入力は従来どおりsceneが移動物理へ適用し、共通ルーターは通知・検証に限定する。
- コミット: `66c45005c588447944bf2790d2bb6a6ed7ba270c`、`25227c962af9696087bb3beb2a43c87bfff6de7e`、`57f721f038f3f259b3fc04e8f60ab4f5afeb330f`。
- 未検証: CI・公開・実機。将来、シーン側の操作半径もマスタから供給して重複定数を解消する。scene.bundle.jsは未変更。

### 2026-12-23 スティック軸アクション入力型の厳格化
- `dev2-modules/objects/map-studio/viewer.html` の `walk` dispatchで `Number(...)` の暗黙変換を廃止。`null`・空文字・文字列・真偽値・非有限数値を拒否し、有限なnumber型のx/zと単位円内の大きさのみ受理。入力不正時は `invalidStickAxes` を返す。
- コードSHA `8089707e46c67587e4eefa0decb48e94fb186932`。GitHub書込成功。scene.bundle.js/scene.mjsは変更なし。CI/統合/公開/スマホ実機は未検証。物理移動のアクション一本化は未完了。

### 2026-12-23 共通画面ルーターへのアナログ軸入力検証集約
- `dev2-modules/objects/screen-action-router.mjs`: アナログ部品のmoveイベントについてnumber型・有限値・単位円内のx/z軸値を共通ルーターで検証し、異常入力は `invalidStickAxes` を返してdispatchしない。画面/部品/アクション/削除済みオブジェクト検証も従来どおり保持。
- `dev2-modules/objects/map-studio/viewer.html`: 重複していたwalk軸値検証を除去し、ルーターを唯一の検証起点とした。scene.bundle.jsおよび移動物理は変更なし。
- `dev2-modules/objects/tests/screen-action-analog.test.mjs`: node:test回帰テストを追加。正常な軸、文字列/null/NaN/Infinity/欠損/範囲超過、未登録画面を対象とする。
- SHA: ルーター `275694185ea3938815de6a227d1b236e35e34385`、ビューア `a470ee5b4a413bbf189cf0bce432be602277018a`、テスト `a5a22a5125da777bf40eb8b706bbe0462e821d13`。
- GitHub書込は成功。テスト実行・CI・DEV2統合・公開・実機動作は未確認。移動物理の共通ランタイム一本化は未完了。

### 2026-12-23 共通スティック操作のDEV2統合CI接続・削除伝播テスト
- `.github/workflows/dev2-integrate.yml`: `screen-object-master.json`、`screen-action-router.mjs`、`action-master.json`、`tests/screen-action-analog.test.mjs` のpushを統合トリガーへ追加。既存 `node --test` にアナログ操作回帰テストを追加し、統合前に失敗を検出する。
- `dev2-modules/objects/tests/screen-action-analog.test.mjs`: 廃止済みオブジェクトと、登録後に削除状態へ変化したオブジェクトの操作拒否を検証するケースを追加。アクション実行時にlive masterを再評価することを確認する意図。
- SHA: CI `dc3a19b10f3e16f731dca937e52dc49b671c5998`、テスト `fdc045c288fcebe1fe8f2f5516fbe7779c6922aa`。
- GitHub保存成功。CI実行結果・統合コミット・公開・実機は未確認。スティック入力とsceneの物理更新の単一路線化、その他画面のアクション接続は残作業。

### 2026-12-23 DEV2共通アクション統合CI実行結果
- コミット `fdc045c288fcebe1fe8f2f5516fbe7779c6922aa` のpushに対するActionsを確認。DEV2 isolated module integration run `51313386246` の `integrate` job `158518255159` は success。`Import isolated module payloads` と `Request immediate DEV2 Pages publication` の両stepも success。
- 同コミットのREG04 run `51313386262`、REG05 run `51313386247`、REG07 run `51313386264` はいずれも success。
- 公開先リポジトリのPagesデプロイ完了・実機画面は未確認。統合成功は公開完了を意味しない。
- 物理移動の単一路線化、全画面イベントの共通化、端末検証は残作業。

### 2026-12-23 3Dマップ歩行物理の共通アクション軸への接続
- `dev2-modules/objects/map-studio/viewer.html`: `screenRouter` の `walk` dispatchから、共通ルーターが検証した `payload.x/z` を `window.DEV2_MAP_ACTION_AXES` に渡す。起動時 `DEV2_MAP_SHARED_WALK=true` とゼロ軸を初期化。
- `dev2-modules/objects/map-studio/scene.mjs`: 共通歩行フラグが有効な場合、物理更新の移動入力を `DEV2_MAP_ACTION_AXES` のみから取得。既存スティックからの独立 `held` は非共通起動時の互換動作として保持。blur/visibilitychange/シーンdisposeで軸値ゼロへ戻す。カメラyaw、速度制限、地形衝突処理は維持。
- SHA: viewer `f4e1431d1efa676c08517ccc06e7cd300cbaa7d5`、scene `dbc6d3f17f6b5249922e664c21f91ab0543677a0`、dispose補正 `bff588b0173ca1659ec8ab102a40ca905a4fd2b2`。
- CIはscene.mjs変更で統合を起動し、統合ワークフロー内でesbuildによりscene.bundle.jsを再生成する。今回のCI成功/公開完了/スマホ実機は未確認。共有軸値の状態は現状window経由であり、将来は専用ランタイムへ切り出す余地がある。

### 2026-12-23 共通歩行物理統合のCI成功とエラー時停止
- `bff588b0173ca1659ec8ab102a40ca905a4fd2b2` pushのActions結果: DEV2統合 run `51313738557` success（job `158519492608`、Import/Request immediate publication両step success）、マップバンドル run `51313738595` success、地形回帰 run `51313738478` success、REG04 `51313738505`、REG05 `51313738625`、REG07 `51313738676` 全件success。
- `dev2-modules/objects/map-studio/viewer.html`: 共通ルーターのwalkイベントが拒否/例外となった際は `DEV2_MAP_ACTION_AXES={x:0,z:0}` にして移動停止する安全側処理を追加。コードSHA `5c8c1776ca9796e4a07b8cbc24824bac7da4cb3a`。
- 未確認: 公開先Pagesの実際の反映、スマホでの前後左右移動・カメラ追従。新たなエラー停止変更に対するCIも別途確認が必要。

### 2026-12-23 共通歩行エラー停止の再検証とページ離脱停止
- `5c8c1776ca9796e4a07b8cbc24824bac7da4cb3a` pushのActions: DEV2統合 `51314059202`、REG07 `51314059203`、REG04 `51314059138`、REG05 `51314059040`、地形回帰 `51314059143` は全件success。統合job `158520382301` のImportおよびRequest immediate DEV2 Pages publicationもsuccess。
- `dev2-modules/objects/map-studio/viewer.html`: `pagehide` で `DEV2_MAP_ACTION_AXES` をゼロに戻し、ページ離脱・履歴遷移時に入力が残ることを防止。SHA `a87f5e43044c121cfc3ffde63856a24e1f4a3a77`。
- 公開先Pagesの実表示およびスマホ実機操作は未確認。新しいpagehide変更に対するCI結果も別途確認する。

### 2026-12-23 pagehide停止統合検証とデッドゾーン設定補正
- `a87f5e43044c121cfc3ffde63856a24e1f4a3a77` のActions: REG07 `51314436719`、REG04 `51314436734`、地形回帰 `51314436671`、REG05 `51314436686` はsuccess。DEV2統合 `51314436704` のjob `158521645899` はsuccess、ImportおよびRequest immediate DEV2 Pages publicationもsuccess。
- `dev2-modules/objects/map-studio/viewer.html`: `deadZone` のフォールバックを `||0.12` から `??(1/6)` に変更。マスタで明示された0を無効値扱いしない。未定義時の既存シーン互換デッドゾーンも7/42に統一。SHA `52973a6c2130161acb9eb5d6161833e6007b0f85`。
- 最新補正に対するCI/公開サイト反映/スマホ実機の操作確認は未確認。

### 2026-12-23 共有歩行バンドルのキャッシュ更新
- `dev2-modules/objects/map-studio/viewer.html`: scene.bundle.jsのimport URLクエリを旧 `terrain-cleared-20261223-r47` から `shared-walk-20261223-r48` に更新。統合CIが新scene.mjsを再ビルドしても同一URLのブラウザキャッシュが旧移動ロジックを返す危険を低減。`MAP_VIEWER_BUILD_ID` のソース内部照合値r47は変えず、互換検査を維持。
- SHA `be77ae5532d79f4efdec0cbb0259dcc344aed99c`。先行するデッドゾーン修正の統合run `51314601419` は確認時実行中、REG05は成功、他の検証は実行中。今回のキャッシュ更新に対するActions・公開・スマホ実機は未確認。

### 2026-12-23 最新共有歩行版の統合確認
- デッドゾーン修正 `52973a6c` に対するDEV2統合run `51314601419`、REG04/05/07、地形回帰は全件success。
- キャッシュ更新 `be77ae55` に対するDEV2統合run `51314718640`、REG04 `51314718647`、REG05 `51314718686`、REG07 `51314718750`、地形回帰 `51314718827` は全件success。統合job `158522597367` でImportとRequest immediate DEV2 Pages publicationもsuccess。
- `dev2` ブランチの `dev2/objects/map-studio/viewer.html` をGitHub APIから直接取得し、`shared-walk-20261223-r48` と `DEV2_MAP_SHARED_WALK` の存在を確認。公開専用repo `yamadayoshitaka/hai-gin-rpg-dev2` の対象ファイルはGitHub APIで404（パス/公開先の可視性等未確定）。公開サイトの反映とスマホ実機動作は未確認。

### 2026-12-23 公開失敗の根本原因と修正
- 公開先 `yamadayoshitaka/hai-gin-rpg-dev2` のmainツリーにはREADMEと公開workflowのみ存在し、PagesはActionsのartifactから配信する構成。公開run `51314830505` job `158522979277` は `Verify source and compare published tree` でfailure。ログの `dev2/objects/unified/engine/verify_artifacts.py` line13 `assert required<=set(active)` が原因。これまでの統合側 `Request immediate DEV2 Pages publication` success は公開成功を意味しない。
- 共通registry `dev2-modules/objects/registry.json` を照合すると、検証requiredのうち `MAP_TILE_CANDIDATE_001` は登録されていない。削除済み候補の再登録はせず、`dev2-modules/objects/unified/engine/verify_artifacts.py` の旧必須候補IDを除去。SHA `e12010c154ab8e059daac8560b1e598dd20f331c`。
- `.github/workflows/dev2-integrate.yml` のpush pathsに検証スクリプトを追加し、修正のdev2統合を起動可能にした。SHA `dd25dbb50788bbf34ed13da73bddff043432c42b`。
- 公開workflowには別の固定候補検証も存在するため、次の公開runログで後続エラーを必ず確認する。今回修正後の公開成功/スマホ実機は未確認。

### 2026-12-23 Pages公開の後続ブロッカーを先行修正
- `dd25dbb5` の統合run `51315130854` は確認時in_progress。公開先の最新runは依然 `51314830505` failure（古い候補ID検証）。
- 公開workflow `.github/workflows/publish-dev2.yml` はviewerの `scene.bundle.js?v=VERSION` と実際のbundle内部に含まれるVERSIONが一致することを必須としている。先行変更ではviewer importのみ `shared-walk-20261223-r48`、sceneの `MAP_VIEWER_BUILD_ID` とviewer期待値はr47のままで、公開検証の後続失敗要因だった。
- `dev2-modules/objects/map-studio/scene.mjs` のbuild IDを `shared-walk-20261223-r48` に変更（SHA `f26efc0f0b06f384436d3785e35200ba9c47d540`）、`viewer.html` の比較値もr48へ更新（SHA `f7645eac8835c9d0ea871ec08cf1a5d849351e19`）。統合CIがscene.bundle.jsを再生成する前提。
- 最新修正の統合、公開run成功およびスマホ実機動作は未確認。

### 2026-12-23 DEV2 Pages公開復旧・r48配信成功
- `f7645eac` の統合run `51315261603` はsuccess。REG04 `51315261743`、REG05 `51315261614`、REG07 `51315261685`、地形回帰 `51315261635` もsuccess。
- `dev2` の `dev2/objects/map-studio/viewer.html` blob `f68ade16e30ddf2f8927955996906330bdf56efb`、`scene.bundle.js` blob `3d493ab634555fb274038aa1cd7ba25f164c4eb7` に `shared-walk-20261223-r48` が存在し、旧r47は存在しないことを確認。
- 公開先repo `yamadayoshitaka/hai-gin-rpg-dev2` のPublish DEV2 run `51315574322` はsuccess。job `158526027805` の `Run actions/deploy-pages@v4` および `Verify served files against deployed source` が両方success。先行run `51315426250` もsuccess。公開前の旧run `51315254121` はfailureだったため成功runを採用。
- GitHub Pages公開ワークフロー上の配信照合まで完了。スマホ実機でのスティック前後左右・カメラ追従・人物切替は未検証。

### 2026-12-23 3Dビューア起動5%停止の診断UI
- スマホでロード5%停止報告。`viewer.html` の初期表示が5%で、ES module先頭の `screen-root-guard.mjs` import / `requireRegisteredScreen` / 共通action/object master取得が `loadingStep` 定義と最初の18%更新より前に実行される。そこで例外やネットワーク遅延が起こると、従来の後段catchでは拾えず5%のままになる構造を確認。具体的な失敗API/例外は実機ログ未取得につき未特定。
- `dev2-modules/objects/map-studio/viewer.html` に独立した通常scriptの起動監視を追加。起動時5%のままの同期error・unhandledrejectionを表示し、30秒経過時も停止理由と再読み込みボタンを提示。正常ロード18%以上には介入しない。ヘッダーをr48へ変更。SHA `2a02a8595c0a7cad4767999622de9467fb641803`。
- これは障害の可視化・再試行導線であり、5%停止の根本原因解消は未確定。CI/公開/実機の結果は未確認。

### 2026-12-23 オブジェクト一覧が全件消えた表示不具合
- ユーザー報告：オブジェクト一覧が空。`dev2-modules/objects/registry.json` と統合先 `dev2/objects/registry.json` は同一blob `3f72bf1dc5cb723851f038035bc5a30e87cbcf46`、232件あり、マスタデータは消失していない。
- `dev2-modules/objects/registry.html` のES module importが `from 'map-studio/screen-root-guard.mjs'` というbare specifierになっており、ブラウザではimport map無しでは解決できず、一覧描画前に停止する。正しく `from './map-studio/screen-root-guard.mjs'` に変更。SHA `d790fdb003dd685ba395751855db231b7be5f6e7`。
- オブジェクトの復活・再生成・共通マスタ変更は行わない。公開とスマホ表示の確認は別途必要。

### 2026-12-23 オブジェクト一覧の全分類折りたたみ対策
- import修正 `d790fdb0` は統合先 `dev2/objects/registry.html` blob `a21a1f23bb16180b1b22715ecb83fad4dabdd42c` へ反映済みだが、ユーザーは一覧が出ないと再報告。公開run `51316936224` はsuccess（import修正を含む公開かは別途確認要）。
- 画面 `dev2-modules/objects/registry.html` の `render()` は各カテゴリをdetailsで生成し、検索なし・分類なし・expanded空の初期状態ではすべて閉じていた。既存マスタ232件を表示するため、初期expandedを主要分類全件へ変更。読込失敗時はconsole.errorも出力。SHA `1b369dc2625cfa09f2fbf844c738597265c3cbfa`。
- 共通マスタの件数/登録状態は変更なし。今後は公開後の実表示、status文言（件数表示か読込失敗か）を確認して切り分ける。

### 2026-12-23 マップチップ一覧から既存3Dテクスチャ確認へ接続
- `dev2-modules/objects/map-tiles/preview.html` に既存の地形材質・川・崖・流水・岩石ASSYの品質確認画面があり、`?material=` クエリで初期材質を指定可能だったが、共通オブジェクト一覧のmaterial-draft行にはリンクがなかった。
- `dev2-modules/objects/registry.html` の共通registry由来のマップチップ各行に「マップチップ3D・テクスチャ確認」リンクを追加。材質名はregistryの `texture.filename` から拡張子を除去して引き渡す。SHA `23ca4d3bdaeeed8c204f4c32b7fffb43e283a34e`。
- 既存プレビューは登録済みWebPがない場合手続き型テクスチャへフォールバックする。registryのtexture.repoPathは現時点null、生成済みWebPの登録完了を意味しない。既存マスタ・GLB・旧環境変更なし。公開/実機確認は未了。

### 2026-12-23 マップチップ土壌などのプレビューID不一致
- 共通registryのマップチップ `soil.webp` は3Dプレビュー `material-map.json` に同名IDがなく、プレビュー側は `dry_soil` / `dark_soil` を持つ。`grassland`等も名称不一致でリンク後に別材質が選ばれる。
- `dev2-modules/objects/registry.html` のプレビューURLを既存材質IDに変換（soil→dry_soil、grassland→grass、dense_grass→meadow、grass_soil→forest_floor、streambed→pebbles等）。SHA `341d04a1df821bbb1492f29fc8737ff52e971a42`、静水を砂に代替する誤マッピングを除去した修正SHA `a9dd964625af9d5f883c6ee8e16d87a3ca1aea8d`。
- これらは近似プレビュー材質であり、元の正式WebPや静水の専用3D材質を登録したことを意味しない。旧環境・共通registry・GLB変更なし。公開検証未了。

### 2026-12-23 マップチップ配置角度入力
- `dev2-modules/objects/map-studio/index.html` の配置角度UIが0/90/180/270度の4択で、斜め配置できなかった。
- 配置角度を0〜359度・1度単位の数値入力に変更し、既存配置の「配置済み回転」も入力角度を使用するよう変更。読み込みJSONの角度検証も任意の有限角度0〜359度を許容。SHA `b35bc5b7bbc6b3d39ad6efea768932dffc0dd190`。
- マップチップ候補10件は既存共通registryに登録済み。チャット生成の新規画像アトラス（基本材質・継ぎ目パターン）はGitHubのWebPバイナリへ未登録。画像実体がないためテクスチャ張替・新規画像承認・公開完了は未達。旧DEV/STAGE/PROD/OW変更なし。2D→3Dの任意角度描画は実機確認未了。

### 2026-12-23 低品質手続き型マップチップ表示の廃止（段階1）
- ユーザーが旧マップチップの低品質なテクスチャ削除を許可。対象はDEV2のみ。人物・建物・家具等は変更しない。
- `dev2-modules/objects/map-tiles/preview.html` で地形MeshStandardMaterialに手続き型 `previewTexture` と `surfaceNormal` を適用していたため、新画像がGitHub未登録の間も旧草地が表示され誤認を生んだ。地形のデフォルトを中立単色へ変更し、WebPが存在しないときは「新テクスチャ未登録」を表示。新規16材質の選択肢をZIPに合わせて定義。SHA `6c26541d627f795697ddcf160260c955b23f3341`。
- チャット内の `silver_reign_terrain_tiles_16.zip` はローカルに実在（16 WebP）するがGitHubへのバイナリ転送は未完了。従って正式画像の登録、3Dへの画像適用、旧テクスチャ生成コードの完全削除、公開・実機検証は未完了。画像が揃うまで旧画質を表示しない暫定措置。旧環境は変更していない。

### 2026-12-23 16種の新規マップチップ候補を共通オブジェクトマスタへ登録
- `dev2-modules/objects/registry.json` に `MAP_TILE_ATLAS_*` 16件を追加（乾いた土/湿った土/草/花草/砂/砂利/岩/苔岩/雪/氷/川底/流水/静水/石畳/土路/石路）。既存232件は維持、合計248件。SHA `e1a90b5f50a8ef27d9eb61027560ef74d58cafee`。
- 16件の画像実体はチャット内ZIP `silver_reign_terrain_tiles_16.zip` にあるが、GitHub側の `map-tiles/generated/*.webp` へのバイナリ転送は未実施。`texture.repoPath=null` / `assetStatus=upload-pending` / `approved=false` と明示し、画像が公開されたと誤認させない。
- 旧手続き型の地形プレビューは前回SHA `6c26541d627f795697ddcf160260c955b23f3341` で表示停止。旧環境変更なし。統合・公開・画像適用・実機検証は未完了。

### 2026-12-23 旧マップチップ10件を完全削除
- ユーザー明示指示により旧 `MAP_TILE_SURFACE_001`〜`010` の10件を `dev2-modules/objects/registry.json` から物理削除。SHA `b028f7dd5bb72ebeb55288d9e4cf3cd2e1a2048a`。共通オブジェクト総数248→238、新 `MAP_TILE_ATLAS_*` 16件は維持。
- `dev2-modules/objects/map-tiles/tile-registry.json` に残っていた同10件も削除し空配列・retired互換ファイル化。SHA `d7a81a7e5f2a71aa8490ec46518d5aea92ce09d2`。旧候補の再取込みは禁止。人物・家具・建造物・旧環境は変更なし。
- 新16件のWebPバイナリ転送・画像反映・公開確認は未完了。削除はdev2-objects上でコミット済み、dev2への統合と公開はCI結果確認待ち。

### 2026-12-23 旧マップチップ試験画面の撤去
- ユーザー実機で全リンクが同じ旧岩テストシーンを表示した。原因: registry.html のマップチップリンクが共通の `map-tiles/preview.html` に材質IDだけを渡し、実GLBを開いていなかった。
- `map-tiles/preview.html` の旧手続き型岩・地形・流水UI/描画処理を撤去し、廃止案内の静的ページに置換（SHA `6560b846949a87b71dc1ec8f1c2d5566a6592fbe`）。
- `registry.html` の旧テストビューアリンク・未承認の個別テストメッシュリンクを撤去（SHA `bf53ca8fc9860a8a0994694e9818125596a2e21d`）。共通マスタの新16候補は保持し、旧10候補は復活させない。
- 新16 GLB/WebPはローカルZIPのみ。GitHubへの画像・GLB実体アップロード、公開・回帰テストは未完了。旧DEV/STAGE/PROD/旧OW変更なし。

### 2026-12-23 マップチップ一覧の実体存在フィルタ（ユーザー受入条件）
- 要件: 先ほど生成したWebP貼付済みGLBのみオブジェクト一覧から個別参照。GLB・テクスチャのいずれかがないマップチップ候補は項目自体を非表示。旧10件は削除維持。建物・人物・家具の一覧には影響させない。
- `registry.html` の共通正本 `registry.json` から一覧を組む箇所に、マップチップだけ `surface.repoPath` と `texture.repoPath` の両方が存在する条件を追加。SHA `73e8b486c392c746cb50ce5cab48bafdf53ee94f`。未公開16候補は登録正本に残るが一覧には表示されない。
- 現在GitHubに新16種のGLB/WebP実ファイル未登録のため、表示対象0件が正しい。ローカルZIP `silver_reign_map_tiles_16_glb.zip` に生成済み。GitHub転送手段が未確立で、個別GLBビューア接続・公開・実機検証は未完了。虚偽の公開表示を避ける。

### 2026-12-23 継ぎ目補正16種GLBテストステージ（GLB転送待ち）
- 入力: チャット生成 `silver_reign_seamless_16_tiles.zip`（WebP 16枚/GLB 16個、4mタイル、512三角形）。実体はチャットローカルZIPでGitHubには未登録。
- `dev2-modules/objects/map-tiles/seamless-stage.html` を追加（SHA `3fb82734b13e80b0c6f832691d376b8eb9a53497`）。`./glb/{id}.glb` のみを読み込み4×4配置。GLB未存在は代替モデルを出さず未登録数を表示。
- 共通 `registry.json` に `MAP_TILE_SEAMLESS_TEST_STAGE` を未承認のテストステージとして登録（SHA `d589dda3505cab96eb00398813cc83665d2911f9`）。`registry.html` はテストステージを一覧に表示、個別チップはGLB+WebP両方登録済みのみ表示（SHA `647d22dd4a80588fda24f7aaf80f4c53e9a0f774`）。画面構成マスタに登録（SHA `9b0b7f78d678bf48047631b4f7030231c53eae5b`）。
- 未完了: GLB/WebPバイナリのGitHub転送、各チップの正本 `repoPath` 接続、個別GLBビューア、公開/実機受入。旧DEV/STAGE/PROD/旧OW変更なし。

### 2026-12-23 未生成マップチップ候補・テストステージ完全撤去（ユーザー指示）
- ユーザー受入条件: 実GLB・テクスチャがGitHubに存在するチップだけ共通オブジェクト一覧に登録。実体なしのステージは登録しない。
- `registry.json`: `MAP_TILE_ATLAS_*` 16候補と `MAP_TILE_SEAMLESS_TEST_STAGE` 1件を物理削除、239→222件（SHA `321f61aff024e3df175be3ce2f04d80ec9aec5a3`）。旧10件も引き続き不在。
- `map-studio/screen-object-master.json`: テストステージの画面登録を削除（SHA `7b1fe9b2f80ee71124cb9ce9347dbebb2029ad84`）。`map-tiles/seamless-stage.html` の実ファイルを削除（SHA `b3be6cf0c575f3f80e58769fff692b9d22f136ca`）。
- 既存の建物211件・人物2件・家具9件は維持。共通アクションマスタは維持。新16GLB/WebPはチャット内ZIPにのみ存在しGitHub未登録。DEV2統合/公開は未確認。

### 2026-12-23 オブジェクト一覧未登録チップの処理禁止（fail closed）
- ユーザー要件: オブジェクト一覧に実体登録されたチップでなければ配置・生成・ステージ処理を行わせない。未登録候補の先行ステージ登録禁止。
- `map-studio/index.html`: 共通 `registry.json` の `categoryId=map_tile`、`surface.static`、`surface.repoPath`、`texture.repoPath`、`approved===true` の全条件を満たすものだけ `registeredTiles` に採用。0件なら例外で以後の配置・コンパイル初期化を中止。SHA `540ae6beb4319c6fa9aeeb672917e4a3785bb3da`。
- `registry.html`: 同じGLB/WebPパス・承認条件に一覧表示を揃えた。SHA `65e355a3527ef8afaee2c6cb781afdd5320148af`。
- 注意: 現状はマスタの登録値によるガード。URL実体のHEAD確認・すべての外部バッチ/他画面における同条件の強制は未実装。現時点で登録チップ0件は正しい。旧環境変更なし。

### 2026-12-23 全画面の共通マスタ参照ガード（途中実装）
- 要件: オブジェクト一覧の共通正本に存在しないIDを全画面・処理で拒否。マップチップは承認済みGLB/WebP必須。旧ステージ先行登録禁止。
- DEV2の複数HTMLにURL `objectId` / `assetId` / `materialId` を `registry.json` と照合し、未登録・廃止IDおよびGLB/WebP未登録マップチップを拒否する画面側ガードを順次追加。途中でツール呼び出し上限に到達したため、全画面完了は未確認。既存 `map-studio/index.html` は前回 fail-closed ガードあり。
- 注意: 非同期画面側チェックは完全な処理前ブロックを保証しない。バッチ/サーバー/生成パイプラインの共通検証は未実装。実装状況を確認してから残り画面と共通処理へ展開すること。

### 2026-12-23 ZIP→GitHub実ファイル→オブジェクト一覧一括登録
- `dev2-modules/objects/zip-register.html` 新規。ZIP manifestの16種類のGLB/WebPの存在とマジックバイトを確認。ユーザーが提供したGitHub fine-grained token（Contents write）を画面メモリ内でのみ使用し、GitHub Git Data APIへ32バイナリblobとregistry.jsonを同一tree/commitで登録。重複ID拒否、非強制ref更新。コミット `34aab809ae99a2c63eb10c288beeb19162d46453`。
- `registry.html` から登録ページへのリンクを追加。コミット `329dd88b4d08cad29473419e27723d4ccd8c8fc6`。
- 未検証: ブラウザ実機でのZIP展開・GitHub API書き込み、公開パス解決、統合/Pages反映、個別GLBビューア。ユーザーが認証して実行するまで16件は未登録。ブラウザにGitHubトークンを永続保存しない。GitHub Pagesから認証なしの書込は不可。

### 2026-12-23 GitHub標準アップロード＋DEV2バッチ方式へ変更
- ブラウザでトークン入力する `zip-register.html` を削除 SHA `4b0a812e`。オブジェクト一覧からGitHub標準アップロード画面とバッチActionsへリンク SHA `976e1ce3`。
- ZIP投入先 `dev2-modules/objects/upload-inbox/` を新設 SHA `1e62313e`。GitHub上でZIPを選択して `dev2-objects` にコミットすると `.github/workflows/dev2-upload-map-tiles.yml` が起動 SHA `dc59d4a8`。
- `dev2-modules/objects/scripts/import_tile_zip.py` SHA `d696518c`：manifestの16種類、各GLB/WebPの実体・形式・サイズ・重複IDを確認し、32実ファイルと共通 `registry.json` を更新。正常終了後ZIPを削除。Actionsが同一コミットで反映。
- 注意: バッチ実行・実際のZIPアップロード・GitHub Pages公開・個別ビューアの動作は未検証。ZIPの自動承認はこの特定の16種マニフェストに限定する。旧DEV/STAGE/PROD変更なし。

### 2026-12-23 オブジェクト一覧222→1件整理
- ユーザー指示により共通 `dev2-modules/objects/registry.json` を222件から `BUILDING_DETAILED_001`（2階建て民家）1件のみに変更。SHA `e9c1124b681b48ceb0ea088634dc9febafc7c1c6`。
- 元の222件は復旧用 `docs/design/archive/registry-before-single-house-20261223.json` に保存 SHA `c1cc996c16d3ea56baca7bad85387c2cf6f30c74`。旧モデルのGLBや別の設計ファイル自体は削除していない。
- 残した家は `unified/engine/candidates/BUILDING_DETAILED_001/candidate.glb` のGitHub実体を確認済み。ただし `status=candidate`、`registrationReady=false` のため承認済みとは扱わない。
- DEV2統合・Pages公開・表示件数1の実画面確認は未完了。既存の別マスタ/データ生成バッチから再追加されないか監査が必要。

### 2026-12-23 17件登録後の公開失敗調査
- 公開Run `51331889885` の `Verify source and compare published tree` が `CHANDELIER_002` の共通マスタ登録を必須とする古いassertで失敗。ユーザーが削除指示した旧221件を再登録しない。
- 公開先リポジトリ `hai-gin-rpg-dev2` の `.github/workflows/publish-dev2.yml` を、現行registryのID一意性・非空・登録マップチップの承認およびGLB/WebP実ファイル検査に置換。公開側コミット `287f9861357ea883f0186050afc5e1dd8ab90917`。
- 新公開Run `51333039007` が起動。公開成功・実画面の17件反映は未確認。

### 2026-12-23 人物登録の誤削除を復旧
- 222件→1件の共通registry整理で人物2件まで誤って除外した。ユーザーのスクリーンショットで人物が消えたと報告。アーカイブ `docs/design/archive/registry-before-single-house-20261223.json` から `PERSON_STRATEGIST_002` と `PERSON_ENVELOPE_EXPERIMENT_001` の元レコードを復旧した。registry SHA `e31cf0de883cfed9fac6453769e7f35854b87818`。現行19件（家1＋マップチップ16＋人物2）。人物GLB再生成なし。公開画面・人物動作は未検証。
- 物理・アクション検証画面の `MAP_TILE_SEAMLESS_ROCK` について「3Dモデル未登録」表示。マップチップのsurface.repoPathと従来のcandidateModelを混同している可能性。画面側の読み込み実装と公開反映を別途検証する。

### 2026-12-23 共通3Dビューアのマップチップ参照対応
- `dev2-modules/objects/viewer.html` は従来 `candidateModel` または generated候補のみを参照し、`surface.repoPath` の登録済みマップチップ16種を読めなかった。`map_tile` は `surface.repoPath` を優先し、GLBパスの同一origin/配下/拡張子を検査する。従来人物・建物は候補モデルの参照を維持。修正SHA `240affa6f9e82b15fc37a94338428b5c491479a1`。
- `MAP_TILE_SEAMLESS_GRASS` の登録例は `map-tiles/glb/grass.glb` と `map-tiles/generated/grass.webp`。モデルの再生成は行わない。
- 物理・アクション検証画面の「3Dモデル未登録」表示は別画面の実装であり、今回のviewer.html修正だけで解消したとはみなさない。統合・公開・実機表示未検証。

### 必須仕様（2026-12-23確定）チャット生成画像の自動3D化・公開
- ユーザー必須要件：ChatGPTのチャットで画像を作成し、DEV2の `dev2-objects` へ画像をアップロードし、画像解析・採寸・部品構造化・Blender GLB生成・テクスチャ生成・共通registry登録・dev2統合・DEV2 Pages公開・表示検証まで自動連携する。マップチップ・人物・建物を対象とし、旧DEV/STAGE/PROD/旧OWを変更しない。実際のチャット→GitHub画像アップロード接続は未実装/未検証であり完了扱いしない。
- 先行処理：登録済み16マップチップのWebP実体に対して `dev2-modules/objects/map-tiles/generated/manifest.json` を新規作成し、既存 `terrain-candidate-loader.mjs` がテクスチャを取得できるよう material名と既存atlas変種の別名を紐付けた。SHA `e2b9d696da0c989b45abc444e75bdd0a0cbac5e1`。GLBは16種類が `map-tiles/glb/` に登録済み。なお、実際のフィールド地形にGLBを配置する処理、川の勾配・流動表現、物理検証画面の全種表示、Pages公開・実機動作は未検証。

### 2026-12-23 マップチップ16種類のテクスチャローダ接続
- `map-tiles/generated/manifest.json` に登録済みの16種（草原・土・砂・岩・雪・川・石畳・崖・滝・浅瀬・氷・溶岩・泥・林床・花草原・荒地）を `map-studio/terrain-candidate-loader.mjs` の CANDIDATE_MATERIALS に接続。SHA `73c57bff56f0de0541772eee4de82d46b3c9ab9c`。既存テクスチャ共有・遅延処理は維持。
- GLBの地形配置、動的水流、物理・アクション検証UI、統合・公開・実機確認は未完了。画像生成からGitHubへの自動アップロードとBlender生成・公開までの一気通貫は必須仕様として今後実装する。

### 2026-12-23 マップチップ一覧→3Dビューア修正（最優先）
- ユーザー指示：水流・勾配などの機能拡張を一旦停止。まず16種類をオブジェクト一覧に登録し、一覧から選択してGLBを表示する。登録済み16件は `registry.json` に存在するため重複登録しない。
- `registry.html` が全viewerEnabledを `unified/engine/index.html?assetId=...` に遷移させていたため、map_tileのみ `viewer.html?objectId=...` に切り替え。登録済み状態表示を追加し、誤った『地形材質は未承認』固定文言を削除。SHA `ae2d7380435810f5530186332b51f2ed1ccaae41`。
- 先行修正 `viewer.html` SHA `240affa6f9e82b15fc37a94338428b5c491479a1` でsurface.repoPathを読み込む。公開環境での16件表示・GLB描画は未検証。今後はこの表示確認が最優先。

- 2026-12-23 オブジェクト一覧のマップチップ16件表示を優先。`registry.html` の画面マスタ依存を除去し、分類マスタ・転送情報取得失敗時も登録済み一覧を描画できるようフォールバックを追加。map_tileを独立分類「マップチップ」で表示。SHA `f69c06d47465437b4f273e56b0bbb551e8921036`。公開表示は未検証。

- 2026-12-23 オブジェクト一覧の『読込中』停止対策：`registry.html` を登録マスタ単独取得の軽量スクリプトへ変更。画面ガード/モジュールimport/転送台帳/グラフへの初期表示依存を除去し、12秒タイムアウトとエラー表示を追加。16種類マップチップと人物・建物をマスタから表示し、GLBビューアへ遷移。SHA `a83ff2124680a6c80a3b19840ffbee559c61a8d0`。公開・端末表示は未確認。

- 2026-12-23 3Dビューアが灰色画面・『読込中』で停止。`objects/viewer.html` の初期module import・画面ガードへの依存を除去し、単独でregistryからsurface.repoPath/candidateModel/activeModelを解決。GLB HEAD検証、12秒通信タイムアウト、20秒描画待機通知、load/error表示を実装。SHA `bdfb9a29486972f7c1109c2a7ca39473ede8b51d`。公開実機確認待ち。

- 2026-12-23 ユーザー指摘：一覧・GLB表示のブロッキング禁止。`viewer.html` のGLB事前HEAD待ちを廃止し、URL解決後ただちにmodel-viewer.srcへ設定、load/errorイベントで結果表示。SHA `21c049a1647f6f0239f6fc8b8c96a042067cdcdf`。公開確認待ち。

### 2026-12-23 2D配置を3Dへ直接反映する確定方針
- 2D画面で登録オブジェクトを階層選択し、重ね配置、位置・高さ・回転角度・勾配を指定。3D側は2D配置データの変換値を使いGLBを表示。水流専用の自動生成・補正処理は撤廃対象。登録済みマップチップGLB自体は維持。
- `map-studio/compile.mjs` の配置モデル解決を `surface.repoPath` / `candidateModel` / `activeModel` に対応し、旧 `waterAssembly` と `waterFlow` の固定出力を除去。SHA `8d2d3f361ccd14f41dd97b3237ce12c431ca2915`。
- 2D編集UIの階層選択・重ね配置・角度・勾配編集の全接続、および残る流水専用処理の全削除、公開表示検証は未完了。

- 2026-12-23 DEV2統合失敗run 51345071600：`terrain.test.mjs` が削除済み `waterAssembly` / `waterFlow` の旧出力を期待してAssertionError。テストを両フィールド不在の検証に修正。SHA `2103074343576dea3d318227f3e721510755da7a`。再統合・公開確認待ち。

- 2026-12-23 オブジェクト一覧19件（マップチップ16件）は表示確認済み。個別3Dビューアは『読込中』のままとの実機報告。`registry.html` のマップチップ3Dリンクに版数クエリを追加して旧HTMLキャッシュを回避（e47d4169）。`viewer.html` の初期状態・登録情報取得状態を明示し、model-viewer CDN未登録の8秒検出を追加（dafb172a）。描画成功は実機未確認。

- 2026-12-23 `dev2-modules/objects/map-studio/index.html` を全面刷新。旧流水ASSY・世界環境・地形ブラシ・多種の不要操作UIを廃止。登録済みマップチップ階層から選択、2Dタップ配置、同座標重ね配置、Y高さ、Y向き、X/Z勾配、層、選択編集、削除、Undo、端末保存、3Dプレビューに絞った。既存登録マスタから16チップを取得。3D転送は `dev2-map-viewer-v1` を使用。SHA `2cabaae9d9c068d5bca4e537a5b0da85925f5ec0`。統合・公開・3Dビューアとの互換実機検証は未完了。

- 2026-12-23 実機でマップチップ個別ビューアが灰色画面と『読込中』のまま再発。旧HTMLキャッシュ/スクリプト起動不全の可能性あり、確定原因は未検証。初期状態を明示し、10秒起動監視で永続読込中を停止する措置を追加。SHA `db0cdd4d9294626ca677d9720dbe6423b0deadf2`。GLB実描画の成功は未確認であり未解決扱い。

- 2026-12-23 オブジェクト一覧が19件で家具0件。原因は `registry.json` にCHAIR_001/TABLE_001の登録行がなく、既存GLB `generated/CHAIR_001/candidate.glb` と `generated/TABLE_001/candidate.glb` は存在すること。GLB再生成なしで家具候補2件を復帰（a6fdc2dc）。一覧の家具リンクを単独ビューアへ接続（5d51be8d）。候補は未承認のまま。統合公開確認待ち。

- 2026-12-23 公開Actions 51347688230失敗原因：公開リポジトリ `publish-dev2.yml` が撤去済み旧2Dエディタ識別子 `dev2-map-draft-wide-v2` をgrepしていた。新識別子 `dev2-map-placement-v1` へ修正。公開リポジトリmainのworkflow修正SHA `9906c90b6aaa44c2760782fed3f9d5a28f66be5d`。旧DEV等は変更なし。公開成功待ち。

- 2026-12-23 流水ボタンは非表示で残すのではなくソースから削除。`map-studio/viewer.html` から `water-sound` ボタンDOM、流水音生成関数、イベント、アクション分岐を削除（6cf8c39e）。`map-studio/screen-object-master.json` から対応画面オブジェクト・操作参照を削除（7aace58d）。登録済み水面GLBは削除せず通常マップチップとして保持。統合・公開確認待ち。


### 2026-12-23 DEV2 地形回帰テスト旧10件固定期待値の修正
- 失敗run `51351896447` job `158649394030`: `tests/map-tile-registry.test.mjs` の `0 !== 10`。旧 `map-tiles/tile-registry.json` は `status: retired`, `tiles: []` として意図的に廃止済み。
- 修正: 旧10件登録を要求するアサーションを撤去し、廃止状態と空配列を検査。削除済みオブジェクトは復活させず、共通マスタ一元管理方針を維持。
- 対象: `tests/map-tile-registry.test.mjs`。コミット `41d31d125b82ace115ed1a4f612901c7535b7071`。
- 検証: GitHub書込成功。修正後のActions/公開/Pixel実機表示は未確認。ロード画面・既存3Dビューアは変更なし。


### 2026-12-23 DEV2固定マップ生成・固定オブジェクトID撤去
- 原因: 2Dマップ画面に旧固定チップ色辞書、固定タイルIDを要求する試験マップ生成、ページ起動時の強制サンプル再配置、grassを暗黙に埋める歩行セル、固定タイル名の通行可否判定が残存。placement-catalog.jsonも固定ID列挙。
- 修正: 試験マップボタン/生成関数/自動再配置を削除。2D色はマスタのpreviewColorまたは中立色、歩行セルは未配置を非通行、通行可否は登録資産のwalkable属性で判断。カテゴリJSONは分類階層だけ保持し固定itemsを空にした。配置可能オブジェクトは従来どおり共通registry.jsonから動的取得。
- 対象: `dev2-modules/objects/map-studio/index.html` (`9568a716098664b46af453b7e5c371271199d1c9`)、`dev2-modules/objects/map-studio/placement-catalog.json` (`34b995b9dfe5f4a49931da2e19a9c8ec4ec92ddf`)。
- 検証: GitHub書込成功。Actions、公開、実機は未確認。既存ロード画面・3Dビューア・ユーザー保存済み配置は意図的に維持。登録資産にwalkable未定義の場合は非通行となるため、共通マスタの属性整備が必要。


### 2026-12-23 共通マスタ回帰・候補ビューア修正
- 実績: 旧固定チップ件数に依存した統合バッチ修正 `b38465695c86e1ded40f1aab55b02b68b5ea0ded`、統合Actions run `51353332237` 成功。
- オブジェクト一覧の画面構成マスタ検証 `6aba2c74765511ddae9f8907f4f8b468c2c7c969`、共通グラフ接続 `1d6e805f86faee5be9ab072c4f3392fb8959e415`、候補許可テスト更新 `d7064d2f4abaab36dde4d22d294a449033710b2b`。
- 2D配置画面の画面構成マスタガード `75cddddd66c982f47a4a27e2a753b5a1ac1ef438`、旧マップチップ案内画面のガード `350f5c77ed8a99c0854e03c06cf16d94627211d6`、廃止済み流水音テスト撤去 `1799b6ad97755ac0fd3e281f950ebf00b5c9eeff`。
- object graph audit run `51353475728` で候補ビューアのグラフ検証欠落が検出されたため、`dev2-modules/objects/viewer.html` に共通グラフ解決、画面構成マスタ検証、同一オリジンGLB URL検査を追加 (`0895308dcae0c33dd1c1266992d6f3b004dcea45`)。
- 残件: 最新コミットのActions再実行結果、DEV2統合・公開反映・実機検証は未確認。旧テスト固定条件の追加調査が必要。


### 2026-12-23 2D配置→3D歩行セルの固定範囲撤去
- 原因: `map-studio/index.html` の2D配置からの3D転送で、1配置を無条件に2×2セルへ広げ、`walkable===true` の明示値がない登録済み地形を歩行不可にしていた。
- 対応: 2Dエディタの配置単位1セルに合わせて転送範囲を修正。登録オブジェクトの `walkable!==false` と `shape||'flat'` を使用。未配置セルは引き続き歩行不可。対象 `dev2-modules/objects/map-studio/index.html`、SHA `dd41e4571562823b8879bc3b19b8a3c7c5552b44`。
- 検証: コミット完了。最新Actions、3Dビューアでの歩行・高低差・端末実機、公開反映は未確認。


### 2026-12-23 地形回帰テスト最終1件の修正
- Actions run `51354008829` 地形回帰テストで31件中1件失敗。原因は廃止済み流水ASSYの `waterAssembly` が現行コンパイラで未定義 `undefined` となるのに、テストが `null` 固定を期待したため。滝の暗黙生成がないこと自体は合格。
- 対応: `dev2-modules/objects/map-studio/terrain-regression.test.mjs` を `compiled.waterAssembly??null` に変更し、未定義・nullをともに「廃止済み流水ASSYなし」と判定。SHA `f331392b98df957bd502e7ec2786292dc6c493be`。
- 直前の検証: 統合 run `51354009161` 成功、object graph audit run `51353906899` 成功、REG04/05/07 成功。修正後の地形回帰テスト、公開反映、実機検証は未確認。


### 2026-12-23 エリンドル2Dマップ実配置
- `dev2-modules/objects/map-studio/erindor-layout.json` に登録済みオブジェクトのみを参照する594件の2D配置を作成。街道（土・石畳）、草原、山の岩・高低差、崖を含む。SHA `2a73893b67cf22ef0a9348c8f04f01097232ff5e`。
- `dev2-modules/objects/map-studio/index.html` の初回読込に上記2D配置を接続。端末保存済み配置が存在する場合は上書きせず、明示的に空配列で保存された場合も復活させない。登録マスタに存在しない資産は読み込まない。SHA `0fb71689d1d7f19399f96bd3e13f108f02219ec8`。
- 洞窟専用モデルは登録マスタに存在しないため未配置。崖を洞窟と偽装しない。残件: Actions/公開確認、2D描画・3D表示・歩行検証、洞窟の正式オブジェクト登録。


### 2026-12-23 DEV2 2D→3D オブジェクトマスタ参照修正（継続）
- 原因: `map-studio/viewer.html` が3D描画対象を `status==='candidate'` かつ `candidateModel` 保有に限定していた。登録済み (`status='registered'`) マップチップは `surface.repoPath` を持つため、2Dで配置しても3Dビューア側の `assets` に含まれず `instances` が除外された。
- 対象: `dev2-modules/objects/map-studio/viewer.html`。有効かつ削除・廃止・無効化されていないマスタ登録行を対象とし、モデルパス優先順位を `surface.repoPath` → `candidateModel` → `activeModel` に統一。`surface.repoPath` は `dev2-modules/objects/` を除去して既存ビューアの相対ロード契約に合わせた。
- 修正コミット: `71fe25f8ab8c777fdcb5f95e9669f18460b285c0` (dev2-objects)。旧DEV/STAGE/PROD/旧OW変更なし。
- 静的データ確認: `erindor-layout.json` 594配置、参照IDは5種すべて `registry.json` に存在し、登録済みGLBパスを保持。
- 検証: 既存の統合Actions成功は旧SHA `0fb71689` の結果。今回の修正SHAに対するActions成功・dev2統合・公開反映・実機描画は未確認。完了と誤認しない。
- 残件: 3D実機表示、初期配置・保存再読込、山岳勾配と洞窟入口の見た目、旧固定試験マップ分岐撤去、公開検証。


### 2026-12-23 エリンドル大陸の分類・固定試験地形削除
- `dev2-modules/objects/map-studio/viewer.html`: マスタ登録オブジェクトと無関係に街道・山・洞窟を数式で作る固定3D試験マップ分岐を削除。マップ未選択時は2D編集からの遷移を促す明示エラーに変更。コミット `c8bd0684ffb7203c546a05450263c67afce396bf`。
- `dev2-modules/objects/map-studio/erindor-layout.json`: `mapType: continent`, `continentId: erindor`, `continentName: エリンドル`, `coordinateSystem: continent-local` を追加。既存594件の配置は維持。コミット `7473019cfabc549bee141d2d438baf8de057d3a9`。
- 変更範囲は `dev2-objects` のみ。大陸分類は2D配置ファイルのメタデータとして定義。世界・大陸一覧の共通マスタへの接続は別途検証が必要。
- 静的検査: 固定試験分岐を除去したことと大陸属性追加をコード上で確認。Actions・公開・実機表示は未検証。


### 2026-12-23 エリンドル大陸を世界階層へ接続
- `dev2-modules/objects/map-studio/world-hierarchy.json` を追加。既存の `hierarchy.mjs` スキーマに従い、`silver-reign-world` (world) → `erindor` (continent) の親子を定義。コミット `223c3aad691e4966981295d14949ec5933800716`。
- `dev2-modules/objects/map-studio/hierarchy.html` は世界階層JSONを起動時に取得・検証。端末保存分の追加ノードをマージし、マスタ定義済みノードを優先する。コミット `18e0151c102eff1f7476fa9dcdb01fff79e89dcf`。
- 注意: 大陸配下のtown/block/map登録や3D描画の公開・実機検証は未完了。世界階層の基礎接続までを実装した段階。


### 2026-12-23 エリンドル大陸→2D配置エディタ導線
- `world-hierarchy.json` の `erindor` 大陸ノードに `layoutPath: erindor-layout.json` を設定。SHA `4ecc1e7bc5b89c2fe2ffb30cf2466444031c502c`。
- `hierarchy.html` で `continent` ノードの登録 `layoutPath` から「大陸2Dマップを編集」リンクを構築。SHA `b928b82b296fd806ca0e7457fdc8397868c1cf03`。
- `index.html` はクエリ `layout` で渡されたファイル名を検証して初期配置を取得。SHA `72019199c78d28a679f30ed73f028236565674c4`。
- 既存の端末保存配置は引き続き優先するため、保存データがある端末では初期配置が置き換わらない仕様。公開/実機検証は未確認。


### 2026-12-23 ユーザー承認による旧エリンドル配置594件の全削除
- ユーザーがDEV2の既存594配置の完全削除を明示許可。
- `dev2-modules/objects/map-studio/erindor-layout.json` の `placements` を594件から空配列に変更。大陸メタデータと共通オブジェクトマスタは維持。SHA `69cdb2acf737b6c5cc7563c056545ac31bb0a76a`。
- `map-studio/index.html` の端末保存キーを `dev2-map-placement-v1` から `dev2-map-placement-v2` に切り替え、旧端末保存の594配置が自動復活しないように変更。SHA `6566c30b94c1b352967a64fe3e860118d1202427`。
- 注意: 旧保存キー自体はユーザー端末内に残る可能性があるが、現行エディタは参照しない。既存の3Dプレビュー転送キャッシュの完全消去や公開/実機検証は未完了。


### 2026-12-23 旧2D→3D転送キャッシュの参照遮断
- 旧594配置削除後も `viewer.html` に `dev2-map-viewer-v1` (IndexedDB/SessionStorage) および `dev2-map-draft-wide-v2` (LocalStorage) からのフォールバックが残存。旧配置を復活させる危険があった。
- `index.html` と `viewer.html` の転送キーを `dev2-map-viewer-v2` に更新。3Dビューアは旧SessionStorage/LocalStorageフォールバックを使わず、現在のIndexedDB転送または明示的な登録マップだけを読み込む。コミット `540babeca860e06e590ce6419c99797b822c4b7c`, `0ca2e34e5443ee125bb8ac43654a55e866051fcb`。
- 旧データの端末ストレージ実体は残存し得るが、現行2D/3D導線では参照しない。実機描画・統合・公開は未検証。


### 2026-12-23 DEV2世界階層：6大陸確定
- ユーザー指示により世界直下の6大陸を `world-hierarchy.json` に定義: `erindor` エリンドル、`zepharis` ゼファリス、`lagnas` ラグナス、`nordia` ノルディア、`orvana` オルヴァーナ、`aster` アステル。
- 全ノードは `kind: continent`, `parentId: silver-reign-world`。エリンドルのみ既存 `layoutPath: erindor-layout.json` を維持、配置0件。ほか5大陸の地形/配置は未作成。
- 実装コミット `a4273717108212a5caa0a643f0240546ed39cb7e`。変更対象は dev2-objects のみ。公開・実機表示は未確認。


### 2026-12-23 大陸配下の既存施設階層登録
- `docs/design/world/manifest.json` の既存34施設と `design/silver-reign/world-setting.json` の国家→大陸対応を確認。既存34施設はすべてエリンドル大陸所属（町・都市13、洞窟7、ダンジョン7、塔7）。他5大陸の施設定義は当該台帳に存在せず追加しない。
- `map-studio/hierarchy.mjs` に `site` ノード（continent直下）の検証を追加。SHA `d49a18e836f404ce9129c280c8ce8127733a1c68`。
- `map-studio/world-hierarchy.json` に既存施設のID・名称・種別・所属国家を登録。SHA `20a03fba0c6fa2d9677d3ead7cf4b9aa6b925f8e`。
- 施設は `assetStatus: legacy-reference-only` とし、旧DEV/旧OWのGLBや固定配置をDEV2へ移植・参照しない。エリンドル2D配置は0件のまま。公開・実機検証は未確認。


### 2026-12-23 6大陸に各34施設を定義（新規5大陸は計画プレースホルダ）
- ユーザーの「他も同じぐらい定義だけ」に基づき `map-studio/world-hierarchy.json` に5大陸×34=170件の `site` を追加。各大陸は都市・町13、洞窟7、ダンジョン7、塔7。既存エリンドル34件を合わせ合計204施設。
- 新規ノードは `definitionStatus: planned`, `assetStatus: definition-only`, `source: dev2-world-planning` として、名称は仮称。各大陸に所属する国家IDは `design/silver-reign/world-setting.json` の既存定義に従う。
- GLB・2D配置・3Dマップは一切作成せず、エリンドルの削除済み594配置も復元しない。実装コミット `233348571281e9a5d2aaec0261e934a1c3dcabce`。
- GitHub Pages統合・公開とAndroid実機表示は未検証。


### 2026-12-23 2D→3Dプレビュー導線の限定修正・検証状況
- `map-studio/index.html` は2D配置を `silver-reign-map` 形式へコンパイルし、IndexedDBキー `dev2-map-viewer-v2` へ書き込み後 `viewer.html?editor=1` へ遷移する既存実装を確認。
- `map-studio/viewer.html` は `editor=1` のときだけ同キーを読み込み、直接表示時の旧プレビューデータ再利用を遮断。条件式 `&&true` を除去。コミット `3d6c9a4dabf67d7f993c25609502f2c70d01b32a`。
- 空の2Dマップも転送可能なコード構造。GitHub Actions一覧では `23334857` の登録検証3件成功、地形回帰1件失敗を確認。今回コミットの公開・実機3D描画成功は未確認。今後はブラウザ実描画と統合公開を確認すること。


### 2026-12-23 2D→3D→人物選択→歩行導線の追加修正
- 3Dビューアのテスト人物選択条件を `candidateModel` 限定から `candidateModel` / `activeModel` / `surface.repoPath` に拡張。`testAvatarModel` に解決済みモデルパスを渡す。対象 `map-studio/viewer.html`、コミット `8a8d2cdefc4ba6d6e352c64e03bf494d74309eb3`。
- 2Dエディタの3D表示実行前に、共通マスタ上の `map_tile` に該当する配置が1件以上あることを検証し、空マップを歩行可能と誤認させない。対象 `map-studio/index.html`、コミット `8bc83e1e0c5ae5f528d7c2bc5da38f374fb71730`。
- 現状、実機での3D描画・人物モデル読込・歩行操作の成功は未確認。登録マップチップを2Dに配置し、3D表示後に人物を選択してスティック歩行を確認する必要あり。旧594配置は復元しない。


### 2026-12-23 実機画像：黒いマップチップ・歩行不可の調査
- ユーザーのAndroid画面で黒い地表・白い格子状の欠け・`歩行可能な地形なし` を確認。画像だけでは材質/UV/GLB破損の原因は未確定。
- `map-studio/index.html` の2D→3Dコンパイルでマップチップの `placementType` を `map_tile` と明示（コミット `f0aac237b74541e8a044d47592c858371a006d31`）。
- `scene.mjs` と実使用 `scene.bundle.js` で `map_tile` のメッシュを歩行障害物に登録しない修正（`637e71d119607225acedafac0629f27d183a0aba`, `2595b91d2c5697b15456221b15a446054c0ad305`）。地表の歩行判定は既存 `walkCells` に委譲する。
- 既存転送済み2Dマップには旧 `placementType` が残るため、2Dから再度3D表示する必要あり。公開・実機歩行成功は未確認。黒い材質/白い欠けは継続調査対象。


### 2026-12-23 エリンドル2D歩行検証エリア再配置
- `map-studio/erindor-layout.json` に登録済み `MAP_TILE_SEAMLESS_GRASS` 120件、`MAP_TILE_SEAMLESS_COBBLESTONE` 24件を配置（x=42..53, z=30..41、中央2列石畳）。合計144件、24m×24m、勾配0。コミット `fbfe2dce3327b8433c2dccfc47e31f07f7ca43c9`。
- ユーザーの全配置削除で残った旧端末localStorage空配列を読み込まないよう、2D編集の保存キーを `dev2-map-placement-v3` に更新。コミット `d109dd8575ee90889a8cfc5d126511e12cbf6c16`。
- 共通オブジェクトマスタの登録済みGLBのみ参照。旧594配置は復活させない。公開・実機描画・歩行は未確認。


### 2026-12-23 DEV2地形回帰テスト失敗原因の修正
- GitHub Actions `DEV2 terrain regression` run `51359545059` のjob `158675894355` ログで `tests/map-tile-registry.test.mjs` が `dev2-map-viewer-v1` を期待し、現行 `v2` と不整合のため失敗していることを確認。
- `tests/map-tile-registry.test.mjs` の転送キー期待値を `v2` に更新。コミット `1667ce92c719cf058e90379956990727742e75ca`。
- これはテスト契約の修正であり、黒い地形・実機3D歩行の修復完了を意味しない。新コミットのActions結果・公開・実機歩行は未確認。


### 2026-12-23 地形回帰テスト二段階の失敗原因修正
- Actions run `51360005325` の `Screen master and action routing regression` で `screen-action-router.test.mjs` が `status==='candidate'` 限定の旧人物フィルタを要求して失敗。ビューアは現在、登録済み人物も共通マスタから選択可能に変更済み。
- `dev2-modules/objects/screen-action-router.test.mjs` の期待値を候補/登録済みモデルパスの検証に更新。SHA `759905b1e8e2aea3183cf424c778f21a167d6d34`。
- テストの旧仕様依存を修正したものであり、実機3D描画・歩行の成功証拠ではない。公開と実機検証は別途必要。


### 2026-12-23 2Dマップ編集ロック
- `dev2-modules/objects/map-studio/index.html` に「🔓 編集ロック」切替を追加。ロック中はマップタップによる配置/選択/削除、数値変更、元に戻す、全配置削除を禁止し、保存と3D表示は許可。端末localStorage `dev2-map-edit-locked-v1` に状態保持。SHA `90014c2e80c0708aa3bff8c11f97671df06b57ac`。
- 画面構成マスタ `screen-object-master.json` に `map-editor-edit-lock` を登録。SHA `9ebbc7f078383721eb8c20d523a9603f41d254ed`。
- 共通アクションマスタ `action-master.json` に `map_editor_toggle_edit_lock` を登録。SHA `76099d6451939ac4277ef60adf6d3ce936f4dd73`。
- DEV2統合/公開/Android実機動作は未確認。


### 2026-12-23 2D編集ロック アクションルール修正
- `DEV2 Action Test` run `51360866872` と `DEV2 full engine pipeline` run `51360866678` は、追加した `map_editor_toggle_edit_lock` に `action-rules.json` のルールがなく、`action-engine.test.mjs` のマスタ整合性検証に失敗。
- `dev2-modules/objects/action-rules.json` に guards 空配列、editLocked toggle遷移を追加。コミット `9309bc5a94efb7cdd3f769c8c8b2570d6b3e8c30`。
- 前回の地形回帰およびREG04/05/07は成功。新規アクションルール修正後の再検証、DEV2公開と実機動作は未確認。


### 2026-12-23 共通アクション整合性追加修正・公開停止調査
- `DEV2 Action Test` run `51361293418`、`DEV2 full engine pipeline` run `51361293138` が `action-engine.test.mjs` の `assert.ok(rules.rules[a.id])` で再失敗。共通マスタの画面操作11件に `action-rules.json` が存在しないことを確認。
- `dev2-modules/objects/action-rules.json` に11件のUIアクションルールを登録（guards=[], transition={}, uiAction=true）。コミット `f542de86d566524aa7c75f5c133d8facbf24f718`。
- 公開側 `Publish DEV2` run `51361087771` は `Verify source and compare published tree` ステップで exit 1。ログに例外詳細がなく原因は未確定。公開完了は未確認。旧DEV/STAGE/PROD変更なし。


### 2026-12-23 DEV2 Pages公開停止の原因確定（公開リポジトリ側）
- 公開先 `yamadayoshitaka/hai-gin-rpg-dev2` の `.github/workflows/publish-dev2.yml`、`Verify source and compare published tree` ステップに `grep -q 'dev2-map-placement-v1' dev2/objects/map-studio/index.html` が残存。
- 現行 `dev2-modules/objects/map-studio/index.html` の保存キーは `dev2-map-placement-v3`。旧 `v1` キーは存在しない。`set -euo pipefail` により grep不一致が exit 1 となり、公開が停止する。公開run `51361087771` の検証ステップ失敗と整合。
- 正しい修正箇所は公開側ワークフローの旧キー固定検査。`v1` をDEV2アプリに復活させて回避しない。公開側リポジトリは本作業の変更許可範囲外のため未変更。公開未完了。


### 2026-12-23 公開ワークフロー限定修正（ユーザー個別許可）
- ユーザーが公開先リポジトリの公開ワークフロー1ファイルに限り変更を明示許可。
- 公開先 `yamadayoshitaka/hai-gin-rpg-dev2` `main` の `.github/workflows/publish-dev2.yml` で `grep -q 'dev2-map-placement-v1'` を現行 `grep -q 'dev2-map-placement-v3'` に変更。公開先コミット `dfeec3e0b91c094f0c9107280b79601678d4fb8a`。
- 新しい Publish DEV2 run `51362305206` 起動。結果待ち。公開先のその他ファイル・旧DEV/STAGE/PRODは変更なし。


### 2026-12-23 DEV2 Pages公開成功・自動トリガー課題
- 公開先 `yamadayoshitaka/hai-gin-rpg-dev2` の Publish DEV2 run `51362305206` が成功。`deploy-pages@v4` および `Verify served files against deployed source` 成功。公開画面 `https://yamadayoshitaka.github.io/hai-gin-rpg-dev2/objects/map-studio/index.html?layout=erindor-layout.json`。
- `DEV2 Action Test` run `51361742150`、REG04 `51361742189`、REG05 `51361743209`、REG07 `51361742211` 成功。フルエンジンrun `51361742106` は verify成功、integrate jobで `DEV2_PUBLISH_TOKEN` 未設定により自動公開要求失敗。手動/公開先pushのPages公開は成功済み。
- Android実機での2D編集ロックと3D人物歩行の操作検証は未実施。


### 2026-12-24 エリンドル全16種チップ配置・洞窟試作
- `dev2-modules/objects/map-studio/erindor-layout.json` を1,200件の2D配置に更新。共通 `registry.json` に登録済みの承認マップチップ16種を全て使用。範囲 x=27..66,z=20..49。街道・河川・浅瀬・滝・森林・花畑・砂地・湿地・雪山・氷・溶岩・岩壁・洞窟通路を配置。コミット `a463e77ec8844290f7b7565cb0ab1a471f1db728`。
- 洞窟は岩壁（高さ3）に挟まれた岩床の通路を2Dで表現した試作。天井・内部照明・専用洞窟モデルは未実装であり、完成した3D洞窟と誤認しない。
- 古いローカル保存配置が新しいマップを隠さないよう `dev2-modules/objects/map-studio/index.html` のローカル配置キーをv3からv4へ変更。コミット `50f3272057f2540d1110140ad21b41fb8774942d`。編集ロック保存キーは変更なし。
- ユーザーが変更許可した公開ワークフロー1ファイルの検証キーもv4へ追従。公開先 `.github/workflows/publish-dev2.yml` コミット `4b43ae4c80592e8a7ebcdc2bb56aee7082d65a25`。
- dev2統合・公開・Android実機での洞窟/歩行の表示検証は結果確認待ち。


### 2026-12-24 3Dマップチップ重なり（黒い溶岩状表示）修正
- Android画面で草・石畳などの地面が黒くちらつき、溶岩状に見える報告。登録マスタのチップ `dimensions.width/depth=4m` に対し、2Dコンパイルは2mセル間隔でGLBを並べていた。scene.mjsのロード処理はマップチップを縮小せず、隣接4mメッシュが2mずつ重なりZ-fightingを起こす構造だった。
- `dev2-modules/objects/map-studio/scene.mjs` で `placementType=map_tile` のGLBを実寸バウンディングボックスから `map.cellSizeM`（2m）へXZ自動スケールするよう修正。建造物のwidthCells/depthCells既存処理は維持。コミット `6069150f04fa1a9d5f0aa854b4cb07dfc2df21ba`。
- 本修正は地形メッシュの重なりを減らす対策。スクリーンショットの見え方の全原因がこれだけかは実機再確認待ち。DEV2統合・公開・実機再検証は未確認。


### 2026-12-24 Android実機の地形表示再確認・ビューア版表示
- 実機スクリーンショットで石畳・草花が暗く、地表テクスチャに伸び/反復が残る。チップのXZサイズ補正後も見た目の不具合は未解消。素材GLBのUV/テクスチャ/材質とライティングを別途検証する。単なるキャッシュ問題と断定しない。
- ビューアの表示ラベルおよび動的importのバージョンが旧 `shared-walk-20261223-r48` 固定だったため、`shared-walk-20261224-r49` へ統一。`scene.mjs` コミット `b870ec42913a27c00458f980b23743a66b6d3e90`、`viewer.html` コミット `cfd69cb8c8714d4d0e8457adf053fe77838055d5`。統合・公開・実機検証は未確認。


### 2026-12-24 マップチップGLB材質の共通補正
- Android実機で地面の暗さが残るため、`dev2-modules/objects/map-studio/scene.mjs` の `map_tile` ロード時にGLB材質を複製・共通補正。材質の乗算色を白、metalness=0、roughness>=0.82、テクスチャをsRGB指定、anisotropy上限4に設定。元の承認GLB・共通オブジェクトマスタは変更しない。コミット `505575616d547aae7822dc79ca6400d955f55e1f`。
- 同一ソース材質の補正済み材質をMapで共有し、1,200チップで材質を無駄に複製しないよう修正。コミット `3371af657d5cbd724ce6e806d45a70b4a4732344`。
- この補正は材質の乗算暗化に対する措置であり、元GLBのUV異常・テクスチャ画像の品質が解消したとは判定しない。DEV2統合・公開・実機再検証待ち。


### 2026-12-24 実機r49地形浮遊・大穴表示への対策
- Android r49画像で草状の巨大な壁、空色の大穴、UVの伸びを確認。従前のXZ寸法合わせのみではGLB内部の原点ずれを補正できないため、セル中心と地面基準高さへ実際のBox3から位置合わせする修正を `scene.mjs` に追加。コミット `c140db4de157ee1dd71c36034f50ff594e917f22`。
- `scene.mjs`/`viewer.html` のビルド識別をr50へ更新。コミット `8e9e917b2a912dff0607c62f140bbb4bcdcb4737` / `73cb90c42a5d3999807807f5838fa17cb8247268`。
- 元GLBの頂点形状・UV・地形タイル同士の隙間については未検証。空洞と巨大壁が必ず解消するとは断定しない。統合・公開・実機確認待ち。


### 2026-12-24 全マップチップGLB寸法・UV診断の追加
- `dev2-modules/objects/map-tiles/inspect-glb-geometry.mjs` を追加（`fe7ea284`）。共通registryの登録マップチップ全件のGLBヘッダー、メッシュPOSITION min/max、UVアクセサ有無、材質数、中心位置、縦横比を読み取りログ出力。元GLB変更・手続き型テクスチャ再生成なし。
- `.github/workflows/dev2-terrain-regression.yml` に診断工程追加（`69f69f05`）。異常形状はログにwarningを出すが、形状修正の可否は元データ確認後に判断。CI結果待ち。
- r50統合run `51365970281` 成功、公開run `51366080898` は進行中（前回確認時）。


### 2026-12-24 r51 マップチップ見た目改善（暫定ランタイム改修）
- Android r50実機画像で地形の穴・色は改善。ただし石畳の横方向の反復、草の同一模様、平面感が残存。
- `dev2-modules/objects/map-studio/scene.mjs` に、登録マップチップのUVをセル座標由来の決定的4方向へ変える処理を追加。GLB原本・配置JSON・歩行判定は変更せず、UV変換済みBufferGeometryを元geometry別・向き別にキャッシュ。河川・滝・浅瀬・崖は回転除外。コミット `336d1b4e`。
- 石畳・岩・崖の材質に既存カラーマップを利用した控えめなバンプ（0.018）を追加、異方性フィルタを最大8へ変更。コミット `2f903a4e`。新しい高品質画像素材・元GLBへの置換はまだ未実施で、質感改善は限定的。
- scene/viewerのビルドIDをr51へ更新。コミット `e7438cc0` / `f79f7499`。
- 追加のテクスチャサンプリング負荷、UV継ぎ目、実機品質を検証する。公開・実機での改善確認は未完了。


### 2026-12-24 DEV2 Pages公開照合の並列化（公開ワークフロー限定許可）
- 公開先 `.github/workflows/publish-dev2.yml` の `Verify served files against deployed source` が全ファイル逐次curl（各最大30秒、12回再試行）で長時間実行し、後続公開が待機。公開run `51366468422` が照合ステップで長時間実行。
- 公開先mainの同ワークフロー1ファイルのみを変更。Python ThreadPoolExecutor(max_workers=12)で全対象をSHA-256並列照合し、失敗ファイルのみ最大12回再試行、20秒/取得、15秒/回待機。退役済みモデル404/410検証も並列実行。公開先コミット `8547e01de6da7538417d4d7dfc7d4e1c9ad7458b`。新run `51367920133` 待機中。
- r51のDEV2統合・地形回帰・REG04/05/07・ビューアビルド成功。Pages最終公開とAndroid実機品質は未検証。旧DEV/STAGE/PROD変更なし。


### 2026-12-24 DEV2 Pages公開キュー滞留への対策
- 旧逐次照合の公開run `51366468422` が長時間in_progressで、新並列照合run `51367920133` がpending。旧runログ取得はGitHub側BlobNotFound (404) で失敗し、原因ログを確認できない。
- 公開先の許可済みワークフロー `.github/workflows/publish-dev2.yml` の concurrency `cancel-in-progress: false` を `true` に変更。後続の新しい公開を優先し、旧公開照合の滞留によるブロックを避ける。公開先コミット `33cbdc746d3bb436cc66ce2527a61b47b2eeeff4`、起動run `51368145798`。古い公開runの実際のキャンセル・新runの成功は未確認。
- `dev2-objects`以外の開発ソース、旧DEV/STAGE/PROD変更なし。


### 2026-12-24 r52 3Dマップチップの縞模様・欠損修正
- Android r51実機画像で草地が強い横縞に変形、石畳が不自然、空色の欠損セル・浮遊崖を確認。r51 UV 4方向回転とカラーマップ流用バンプは品質を悪化させるため撤去。
- `dev2-modules/objects/map-studio/scene.mjs`：登録GLBのオリジナルUVを保持、誤ったバンプを撤去。配置済みセルを収集し、未配置セルだけに登録済みマップチップ材質を再利用する2m平面のInstancedMeshを生成して空抜けを暫定防止。2D歩行セルの標高を使用し、2Dソース/登録マスタ/GLB原本は変更しない。修正SHA `e3c89fb9`。
- `viewer.html` をr52へ更新してキャッシュ区別。SHA `66b1582b`。
- 未解決：既存GLBのテクスチャ自体の伸び・反復、崖の接合/空中浮遊、地形勾配、実機検証。補完平面は未配置セルのみであり根本的な地形再構成ではない。CI/Pages公開の完了を別途確認する。


### 2026-12-24 r53 地形継ぎ目と崖の視覚的支持
- r52の未配置セル限定補完では、登録GLB間のサブピクセル隙間と高所崖の下部空隙を塞げないため、`scene.mjs`で2D全セルの標高直下0.035mに薄い登録済み地表材質のInstancedMeshを敷設。共通マスタ登録GLBを改変せず、歩行/当たり判定にも追加しない。
- 崖/滝登録チップで近傍セルより標高が高い箇所のみ、岩材質優先のBoxGeometryをInstancedMeshとして下段標高まで補助配置。GLB形状そのものの高品質化ではなく空中浮遊を軽減する暫定対策。
- scene修正 `43680e5e`、viewer r53更新 `0099d4ec`。残課題：実機視覚検証、地形勾配/崖GLBの形状と元テクスチャ刷新、支持面の不自然な直方体外観。


### 2026-12-24 写真由来PBRマップチップ刷新開始
- r51～53の描画補正では元テクスチャの質感不足を解消できないため、ambientCGのCC0写真由来素材候補を1K JPGで取得し、basecolor/NormalGL/roughness/任意heightを検査・SHA256記録する独立バッチ `dev2-modules/objects/map-tiles/import_photo_pbr.py` を追加 (`ef49774a`)。候補ID・素材の適合性・取得可否はCI未検証。11種の陸地候補のみ。水・滝・浅瀬・氷・溶岩は別工程。
- `.github/workflows/dev2-terrain-photo-candidates.yml` (`5e5205b7`) はdev2-objects限定push/dispatch、成果物のみ、承認済みGLB・registry変更なし。次は取得成功確認、素材個別レビュー、実GLB生成・登録・公開。旧環境のmain向けPBR昇格ワークフローは使用禁止。


### 2026-12-24 写真PBR候補GLB生成
- 素材取得run 51369995181 成功11件、失敗0件、artifact 17676824693 (27013546 bytes)。
- `build_photo_glb.py` (`986e69f3`) を追加。4m四方の平面、正規化UV、法線、写真basecolor/NormalGL/roughness埋込、glTF G=roughness/B=0、非金属、候補SHA256記録。形状は平面候補のみで崖等の立体形状は未実装。
- `.github/workflows/dev2-terrain-photo-candidates.yml` (`be2d0749`) にGLB生成接続。承認済み資産やregistryは未変更。CI生成結果・個別品質・公開未確認。


### 2026-12-24 写真PBR崖候補の高さ保持
- `build_photo_glb.py` (`cc2dd995`)：崖候補を平面から4m×4m、高さ2.5mの上面・4側面へ変更。面別UV/法線を付与。既存登録寸法の高さを維持するための暫定形状で、自然な岩肌の輪郭・勾配・個別品質確認は未完了。承認済みGLB/registryは未変更。生成run 51371510513は確認時実行中。


### 2026-12-24 写真PBR GLB規格検証・接線修正
- Khronos gltf-validatorを候補生成Actionsに接続 (`0ed1dffa`)。run 51372071746 成功、11候補全てエラー0、各1件のMESH_PRIMITIVE_GENERATED_TANGENT_SPACE警告。artifact 17679956291。
- `build_photo_glb.py` (`b6fdcfd4`) で各面のUV方向から正規化TANGENT VEC4とhandednessを生成・埋込。端末間の法線マップ描画差を抑制する目的。再検証未確認。登録・承認・公開・実機品質未確認。


### 2026-12-24 写真PBR候補マスタ登録工程
- run 51372395478で11件全てglTFエラー0・警告0、artifact 17679502716。
- `.github/workflows/dev2-terrain-photo-register.yml` (`940957b1`, `39ef54eb`) を追加。検証済みartifactを取得、SHA256・検証結果確認、photo-candidates配下へGLB/メタデータ保存、共通registryへMAP_TILE_PHOTO_*を未承認候補として追加。既存MAP_TILE_SEAMLESS_*を保持。dev2-objects限定。push起動/dispatch対応。実行成功・統合・ビューア表示は未確認。


### 2026-12-24 写真PBR候補登録成功
- run 51373128799 成功、登録SHA 45ed601。registry.jsonにMAP_TILE_PHOTO_* 11件のcandidateModelを確認。既存承認済み資産は保持。
- GITHUB_TOKENによる登録pushは通常のpush Actionsを起動しないため、dev2-integrate.ymlへのコメント変更 (`a4ca23da`) で統合起動。統合・Pages・個別視覚品質は未確認。次は候補一覧表示・材質確認。


### 2026-12-24 写真PBR未承認候補の個別閲覧
- registry.htmlのactive=false除外により候補が表示されず、viewer.htmlも同条件およびmap_tileのsurface限定パスで候補GLBを開けないことを確認。status=candidateかつviewerEnabled=trueのみ閲覧許可し、candidateModelを参照。registry `b641e91b`、viewer `63eaaa8a6`。承認・配置権限は変更しない。共通resolver側の候補許可、公開、実機は未確認。


### 2026-12-24 個別ビューア候補パス修正
- viewer.htmlのGLB許可パスにmap-tiles/photo-candidatesを追加 (`72c9114b`)。同一origin、マスタ参照、パストラバーサル禁止を維持。object-graphのallowCandidate対応を確認。
- dev2-integrate.ymlにviewer.htmlのpushトリガー追加 (`be5f8515`)。直前統合run 51373701968成功。今回の統合・Pages・実機描画は未確認。


### 2026-12-24 DEV2 Pages候補公開判定修正
- 統合run 51374099714成功。公開run 51373869940失敗、MAP_TILE_PHOTO_GRASSのapproved=True固定assertが原因。
- 公開専用リポジトリ hai-gin-rpg-dev2 のmain上 `.github/workflows/publish-dev2.yml` (`651eddd7`) を修正。候補は非承認・非active・閲覧許可・ファイル存在・パス範囲・SHA256で検証し、承認済みsurface/texture検証を維持。開発元main・旧環境は未変更。公開再実行結果・実機は未確認。


### 2026-12-24 共通成果物検証の候補対応
- Pages run 51374560087失敗。公開側の修正後、共通verify_artifacts.py内のmap_tile approved固定assertでMAP_TILE_PHOTO_GRASSが拒否された。
- `unified/engine/verify_artifacts.py` (`91f01fe4`) に非active・未承認候補専用のGLBヘッダ、長さ、SHA256、パス範囲、メタデータ規格検証結果の検証を追加。既存承認済み検証維持。統合・再公開結果未確認。


### 2026-12-24 統合前成果物検証追加
- dev2-integrate.yml (`4d6e080c`) に共通verify_artifacts.pyの実行を追加。Pagesで初めて検出される承認・GLB整合性エラーを統合前に検出する。確認時REG04/05成功、公開run 51375196938待機中。新統合結果・公開・実機未確認。


### 2026-12-24 既存地形11種刷新
- ユーザー全16種刷新指示。`.github/workflows/dev2-terrain-photo-replace.yml` (`5e4ac8b9`) を追加。run 51372395478の検証済み候補と写真素材から既存IDのGLB/WebPを差し替え、activeRevisionと素材出典を記録。共通検証後dev2-objectsへコミット。実行・統合・公開未確認。氷・川・浅瀬・滝・溶岩は残工程。


### 2026-12-24 写真PBR既存11種刷新の登録確認
- dev2-objectsの共通registry.jsonで既存MAP_TILE_SEAMLESS_* 11種のactiveRevisionとmaterialSourceを確認。草原Grass001を含む。既存ID維持。氷・川・浅瀬・滝・溶岩は未刷新。
- 今回はマスタの登録確認のみ。GLB実バイト照合、Actions結果、統合、Pages公開、実機品質は未確認。


### 2026-12-24 特殊地形素材取得開始
- import_photo_pbr.py に環境変数 DEV2_PBR_SOURCES による独立取得対象指定を追加（919d9953135f1a6eb6689e20f2317b47710b2ac6）。既存11種の既定値は維持。
- .github/workflows/dev2-terrain-special-materials.yml を追加（cfd066b8ff0c57e5bab98721ae9a4c0ceaf42f4b）。dev2-objects限定、Ice001/Lava001のCC0候補取得、成果物保存、2件成功必須。run 51380206324 起動確認、確認時in_progress。素材IDの有効性、取得、GLB生成、登録、公開は未確認。
- 川・浅瀬・滝は透明度・流動・形状を個別に扱う。旧環境変更なし。


### 2026-12-24 水系3種の材質要件
- registry.json の川・浅瀬・滝に materialCandidateRequirements を追加（03284f106619e90cf3b2835d919533b8b0bf5b5d）。配置方向に従う流動、透明、水平方向/垂直形状。仮流速1/0.25/3m/s。runtimeEnabled=false、既存IDと有効状態維持。
- 描画実装・実機検証・公開未確認。旧環境変更なし。


### 2026-12-24 特殊素材取得タイムアウト対策
- run 51380206324 failure。氷・溶岩ともurlopen timeout、成功0件。artifact 17683481558 は失敗manifestのみ。
- import_photo_pbr.py 修正 f5a64aabe6b7b8195d3be0a46cc0324cad13e530：120秒、最大5試行、指数バックオフ、一時HTTPエラーのみ再試行。
- dev2-terrain-special-materials.yml 修正 966720317f3fce0f35dd5e5ec0c8e6be6aa2e741：30分上限、push起動対象。取得成功・GLB・公開未確認。


### 2026-12-24 氷・溶岩取得成功とGLB生成
- run 51381107343 success（2素材取得必須条件通過）。
- .github/workflows/dev2-terrain-special-glb.yml 追加 a42f81cf582a20d5231cd8d3d32fee850500cadb。取得成果物をdownload-artifactで引き継ぎ、共通build_photo_glb.py、Khronos validatorで2件・エラー警告0を要求。成果物 dev2-special-terrain-glb。生成・登録・公開結果は未確認。


### 2026-12-24 特殊地形登録バッチ
- .github/workflows/dev2-terrain-special-replace.yml 追加 80b41cb9bbccd2168bce57d7af6961e10cdadad7。run 51446920386 の成果物から氷・溶岩の既存IDを維持しGLB/WebP/registry更新。SHA256照合、Khronosエラー警告0、共通verify_artifacts必須。
- 生成run 51446920386 は確認時in_progress。workflow_runはデフォルトブランチ配置が必要なため孤立ブランチで自動起動未保証。次回はpush起動に変更し、成功成果物確認後に登録する。旧環境変更なし。登録・公開未確認。


### 2026-12-24 氷・溶岩GLB検証成功
- run 51446920386 success、2件・Khronosエラー警告0の条件通過。
- dev2-terrain-special-replace.yml をpush起動に変更 deb750fb87e20a25b17349a2ee81a39ecb857bda。dev2-objects限定。既存ID維持、検証済み成果物のみ使用。登録結果・統合・公開未確認。


### 2026-12-24 氷・溶岩登録成功
- run 51447237468 success。registry.jsonの氷 Ice001 revision 1b15b7a47347d38994ccc86f9b1943c6717305448211f4e2e051a9647db052b6、溶岩 Lava001 revision 662017b4008fa0e91ab22b648a17c45341e1746833c25ee749bebdf7a663e290 を確認。13/16刷新。
- 統合起動 6e2f337fe0f6c167298702461bdf20c1226ca897。公開未確認。
- scene.mjsに旧手続き型createTerrainTexturesと候補非同期ロードが残存。配置GLBは別経路。水系3種は共通マスタの材質定義を配置GLB側にも接続する必要あり。旧環境変更なし。


### 2026-12-24 水系描画接続
- viewer.html cca05f7b31475082a45aadd58dcae4c8c698e5d7: 共通registryの承認済み水系材質要件を渡す。
- scene.mjs 3b8d153efb922ff252ee07905b6d1f4529541c32: runtimeEnabledによる有効化、共有材質、透明度・粗さ・UV流速更新。旧GLBの画像を暫定利用。流向はローカルUV軸、配置角度との実機整合未検証。runtimeEnabledは未変更。新規高品質水素材、実機検証、公開未完了。旧環境変更なし。


### 2026-12-24 水系素材取得
- .github/workflows/dev2-terrain-water-materials.yml 76cf374bd9df84b4f4787a741836bab4130187e1。Water001を川・浅瀬・滝の候補として取得する試験。素材の存在・必要マップ・ライセンスは取得結果で確認し、不足時は不採用。3件成功を必須とする。既存ID・旧環境変更なし。


### 2026-12-24 水系描画回帰成功・取得起動修正
- 3b8d153e の6 Actions全成功（統合51447600567、回帰51447600628、bundle51447600535、REG04/05/07）。公開・実機未確認。
- 水素材取得workflowのpush pathsが旧特殊地形ファイルを指していたため未起動。6dc20aa9495bdcd7d10f3f56e388b243a0496cbfで自身のパスへ修正。取得成功は未確認。旧環境変更なし。


### 2026-12-24 水系取得失敗・生成形状改修
- a8e60595: 取得からGLB生成・Khronos検証まで連結。run 51447984520 はWater001 ZIP HTTP404で3件失敗。生成未実行。失敗artifact 17710512369/17711560782は採用禁止。
- 9463c97f: 水系透明材質、滝傾斜面、実座標からaccessor bounds算出。未検証。
- 5502e9d3: 最新生成コードで再起動。素材ID未解決。旧環境変更なし。


### 2026-12-24 水面専用候補
- feaababd build_water_materials.py: 水専用の周期波法線512px、定数色・粗さを生成。写真素材ではない。旧陸地手続き型テクスチャは復活させない。候補限定、品質・反射・流向未検証。取得404を回避するため水専用workflowへ接続。旧環境変更なし。


### 2026-12-24 水系登録接続
- c8ea3f8c: 水専用候補生成run 51448382832。
- b9f8a413: water-replace workflow。3件のGLB検証・ハッシュ一致後に既存IDの資産置換、流水有効化、共通検証。
- b3648a61: 候補run成功待ちを追加。実機品質承認ではない。登録・統合・公開未確認。旧環境変更なし。


### 2026-12-24 全16種資産刷新・統合
- 水系生成51448382832、登録51448564054成功。dev2-objects registryでriver/shallows/waterfallのactiveRevisionとruntimeEnabled=true確認。13種写真PBR+3種独自水面候補。
- 統合先正規パスはdev2ブランチ dev2/objects/registry.json。統合前は水系runtimeEnabled=false確認。675b9ccdで統合起動。公開・実機品質未確認。旧環境変更なし。


### 2026-12-24 全16種統合成功
- run 51448864215 success。dev2/objects/registry.jsonで水系3件のactiveRevision一致とruntimeEnabled=true確認。公開・実機品質未確認。旧環境変更なし。


### 2026-12-24 公開確認
- DEV2公開repository_dispatch run 51449001733 success。全16種刷新の統合後公開バッチ成功。実機描画、流水視認性、質感、FPSは未検証。旧環境変更なし。


### 2026-12-24 流水視認性修正
- ab7de5e2 scene.mjs: 単色basecolorのUV移動をnormalMapのUV移動へ変更。既存マスタ速度・有効化条件維持。統合・実機未確認。滝のUV方向と反射品質は別途確認。旧環境変更なし。


### 2026-12-24 滝UV軸補正
- 7e611665: scene.mjs 水平水面はV軸、既存滝GLBは傾斜に沿うU軸をスクロール。GLB再生成なし。流れの符号・反射・実機描画は未検証。旧環境変更なし。


### 2026-12-24 水面軽量反射
- a2199e33 scene.mjs: 水面専用共有64x32空色DataTexture、EquirectangularReflectionMapping、envMapIntensity=.7、metalness=0。追加リアルタイム反射パスなし。近似空色で周囲の実景反射ではない。統合・公開・実機品質未確認。旧環境変更なし。


### 2026-12-24 水面反射公開検証完了
- a2199e33 のpush Actions全6件成功、統合51450330132成功。公開51450592403 job158990761356 全工程成功（Pages deployおよび公開ファイル照合含む）。実機画質、流水方向、FPS未確認。旧環境変更なし。


### 2026-12-24 写実地形刷新・次工程準備
実機報告: 2Dは緑地と矩形しか判別できず、3D r53は平坦地形、板状崖、直線境界、過剰な水面模様、自然物不足。公開成功は品質合格ではない。次工程は高思考で実装する。
1. 2D配置1200件、コンパイル済み配置、GLB実体、材質フォールバック、キャッシュ経路を照合し原因特定。
2. 共通オブジェクトマスタを唯一の資産起点とし、全16地形の形状・PBR・縮尺・境界を刷新。旧低品質手続き型地表を排除。自然な山・崖・洞窟・街道・川床と独立流水ASSYを実現。
3. 2Dは資産別プレビューと重ね順・高低差を可視化し、固定配置コード禁止。2D保存から3D変換、チャンクメッシュ統合、LOD、インスタンシング、スマホ向け材質共有。
4. 実際の公開ビューアを描画して比較スクリーンショット、FPS、ロード時間、継ぎ目を検証。生成イメージを実行結果として扱わない。未確認は明記。
5. dev2-objects限定、dev2統合、hai-gin-rpg-dev2公開。旧DEV/STAGE/PROD/OW変更禁止。工程毎にSHAと検証記録。現時点では準備のみ、刷新未実装。


### 2026-12-24 写実化・人物回帰追加必須条件
共通オブジェクトマスタとオブジェクト一覧を全資産唯一の管理起点とする。登録・更新・削除・無効化を全画面に連動。固定ID、画面独自一覧、削除資産復活禁止。画面構成マスタをUIルートとし共通アクションマスタへ接続。構成ASSY、材質、モーションの既存共通管理を維持し、重複マスタ新設禁止。現行テスト剣士を回帰対象とし、既存人物生成バッチを調査・改修して全人物に再利用可能にする。候補OSS: OpenCV/rembg/MediaPipe/NumPy/SciPy/Blender Python/Open3D/glTF Transform/Khronos validator。既存成功経路優先、CPU自動バッチ、ソフト・学習済み重み・素材の商用条件確認。原画4方向、顔髪衣装補助、採寸、部品分離、精密造形、骨格関節スキニング、表情口形、モーション、多方向レンダリング比較、自動補正（上限付き）、GLB最適化、共通登録、品質ビューア、承認、2D配置、3D表示まで一気通貫。実ゲーム画像とFPSを確認し、生成イメージで代替しない。既存剣士の原画有無と実際の参照IDは調査する。準備記録のみ、実装未着手。


## 2026-12-24 DEV2 写実化再設計・整合性監査（現行規範／承認待ち）
基準: dev2-objects f203be5d83c539e417002a5aedd7b01f95efed79、詳細設計 blob d3dab96626df3289a1e2e387912c77c1c4c3def2。全3348行を取得し、履歴を保存したうえで本節と直前のユーザー確定仕様を優先する。旧DEV/STAGE/PROD/MAIN/OWへの昇格・旧環境参照・即時限定の旧記述は今回のDEV2作業には適用しない。公開は従来のdev2-integrate→専用Pagesのみ。承認済みと候補・構造検証と視覚受入を区別する。
- 2D: 公開画面で1200件と21種を直接確認したが、矩形単色。registryにはpreviewColorが全件欠落し、index.htmlが同一 #657d72 にフォールバック。1200件は x=27..66,z=20..49 の40×30領域、標高-1..4m、16種。マスタ登録WebPで描画し、未取得は明示的に区別、重ね順・標高・角度・縮尺の正本を共通コンパイルに流す。空白セルへ固定資産を生成しない。
- 3D: build_photo_glb.py は14種が1 quad、cliffは直方体上面・側面、waterfallは傾斜1 quad。scene.mjsは全6912セルの草固定IDまたは最初の材質による補完、崖支持Box、未使用旧createTerrainTextures/candidate loader、配置角X/Zとscaleの未適用が残る。13写真PBR+水3候補の実体はあるが立体造形品質NG。対策: 2D入力の各セルに登録GLB材質のみを割り当て、同一境界頂点・地形標高・歩行高さを共有する共通コンパイルへ段階移行。既存候補を自動承認しない。個別GLB形状の共通候補生成は別工程。独立流水ASSYは本編未接続のまま完了扱いしない。
- 人物: viewerの選択初期値は標準剣士（簡易モデル）＝登録ID/GLB/原画なし。scene.mjsが箱・円柱・球を直接作成し、GLB失敗時にも同じ仮人形。登録済候補の剣士は PERSON_ENVELOPE_EXPERIMENT_001、generated/PERSON_ENVELOPE_EXPERIMENT_001/candidate.glb、candidateRevision 7493021244bf8b0a36276641f999539c4d426aeb671476b310c501c7d96766e2。registryはPERSON_REF_SWORDSMAN_001を参照するがcandidate.jsonはPERSON_REF_001を参照する矛盾。前背側面6原画は存在、左右4方向・顔補助・実寸/肖像検証不足。原画差分の監査と実際にロードした登録ID明示を優先。簡易人物や異なる人物による黙示代替禁止。人物生成は既存person-engine/build_person.py、dev2-envelope-candidate.yml、dev2-face-fit.ymlを再利用し、髪の変更前にはwig-production-standard-v1.mdに従う。
- マスタ: registry 32件（有効配置候補21、非active写真候補11）。map_tileのstatus=registered/approved:trueとobject-graphのstatus=approved判定が不整合。collision.walkableが正本なのに2Dはa.walkableを参照し崖も通過可能。転送済walkCellsをregistry更新時に再検証しない。共通resolverを段階接続し、無効化・削除・未承認の扱いを診断する。共通画面マスタは存在するが2Dの操作ボタン・項目は直接イベント、3D操作にも直接定義が残る。現行モジュールを改修し重複マスタは作らない。
- 公開現行版r53の2D実表示、1200件をクラウドブラウザで確認。3Dは Error creating WebGL context. で失敗。クラウドGPU制約のため3D画像/FPSを測定できず、実機NGの申告とは別に扱う。既存GitHub Actionsの実ブラウザ回帰でSwiftShaderを利用した比較撮影を検討。画像生成イメージで代替しない。
- 第1実装範囲（設計先行）: 2D登録テクスチャ描画・凡例・標高・重ね順・縮尺、共通配置コンパイルとcollisionの正本参照、登録資産パス・削除・無効化の照合、3D再読込時の正本再コンパイル。第2範囲: 旧地形・簡易剣士のフォールバック排除、共有地形面/水流の描画と比較検証。第3範囲: 全16個別GLBの候補形状・人物の原画再解析・生成バッチ。各工程でテスト・コミット・未達を記録。ユーザーの視覚承認まで未承認。

### 2026-12-24 r54 共通2D配置コンパイル・写実地形の第1候補実装（承認待ち）
- 2D index.html: registry由来WebP、素材別件数凡例、重ね順・標高の明暗、回転・拡縮を描画。未取得画像はハッチで明示。編集操作14部品を既存screen-object-master/action-masterへ接続。新規独立マスタなし。既存の端末保存・全削除を維持。
- object-graph.mjs: mapPreviewObjectsで非active/削除/廃止/無効/不正パス、未承認地形の配置を拒否。未承認人物は開発試験のみ。compile.mjs compilePlacements: 元配置を正本として転送、最新registryで再コンパイル、collision.walkable参照、共有境界頂点・法線・16セルチャンク。x=27..66,z=20..49の1200件・16種を維持し、128非歩行セル（崖/溶岩/滝）を正しく判定。水系は独立GLBを維持。複雑な回転・拡縮・勾配のコリジョンは保守的に制限して未解決診断。
- scene.mjs/viewer.html: r54。地形GLBのPBR材質を共通地形チャンクに再利用、旧手続き型テクスチャのランタイム呼出・6912セル草補完・固定ID・Box支持・簡易剣士を撤去。既存剣士候補にmapPreviewDefaultをregistryで指定し、ID/ロード失敗を明示。候補失敗時人物無し。水系アニメーションと季節・時間・温度接続は維持。2D地表形状の改修で、個別GLBや草木/洞窟・水流ASSY・人物造形は未刷新。
- tests: placement-compile.test.mjs +既存terrain-regression、object-graph、screen-action-router: ローカル61/61成功 (Node v24.24.0)。HTML moduleとscene.mjs構文検査成功。CI .github/workflows/dev2-terrain-regression.yml に旧f203be5dと現行から実ページ2D/3DをCPU SwiftShaderで描画、比較PNG、metrics.json、ロード/RAFを保存するテストを追加。Pixel実機FPSではない。既存Three.js/Playwright/esbuild利用、ツール追加なし。Actions/公開/実視覚結果未確認。
- 残工程: 個別全16GLB形状候補生成・材質混合/自然物/洞窟/流水ASSY、人物原画不一致修正と共通自動回帰生成、GPU instancing/LOD、画面全域のaction routing、統合・公開・比較画像、実機品質承認。チェックポイント: r54共通コンパイル候補、承認待ち。

### 2026-12-24 r54実行結果と第2候補バッチ（承認待ち）
- r54 実装SHA 599c93598078e60a0a8210910b8c7cf5368aeac8、統合51454449290成功、map bundle 51454449199成功、公開専用Pages 51454553590/job159004192310成功（deploy・公開バイト照合）。REG04/05/07とobject graph audit成功。実機品質合格ではない。
- 失敗と原因: terrain-regression 51454449267/job159003835887 は新しい実描画stepのPlaywright依存未インストール、Action Test 51454449258/job159003835820 とfull engine 51454449309/job159003836449 は2Dアクション9種のaction-rules登録漏れ、four-domain 51454449307/job159003836196は削除された旧MAP_TILE_CANDIDATE_001のcandidate.jsonを要求。対処: 既存full-engineと同じPlaywright@1.49.1、統合と同じThree.js@0.180.0/esbuild@0.25.12をCI設定、ルール9種追加、存在しない非登録旧試験候補は生成も比較も行わず、現存登録対象の欠落は失敗。ローカルAction Test 9/9成功。
- 地形共通候補: build_photo_glb.pyを各登録地形のdimensionsと水面条件から32分割（水平水面8分割）共有格子へ改修。写真Displacementが存在する場合だけ地表の凹凸に使い、色画像を高さに流用しない。共有端の変位をゼロに抑え、崖は連続急勾配の輪郭、滝は傾斜格子。個別モデル候補であり形状視覚合格ではない。import_photo_pbr.pyはregistryのCC0 materialSourceを取得元正本とし、build_water_materials.pyも登録水系から原画独立の解析波法線を生成・写真候補manifestに追記可能に変更。既存水系の速度定義を使い法線振幅を抑える。dev2-terrain-photo-candidates.ymlは13写真素材+3水面=登録全16候補の生成・頂点/面数・Khronosエラー警告0・artifact保存。既存の承認済みGLB/マスタは上書きしない。ローカル構造fixtureで16/16生成、GLBヘッダ、崖滝高さ確認。写真素材の実取得/実候補生成・表示・承認はCI待ち。使用Pillow(ローカル13.0.0)、Python 3.12.16、Khronos validator（既存workflow依存）、既存素材ambientCG CC0-1.0とproject-original水面、外部新規学習重みなし。
- 人物共通候補: resolve_person_reference.pyがregistryの選択ID/地図テスト候補属性からreferenceAssetIdを解決し、各原画SHA256を照合。build_person.pyのDEV2_PERSON_ASSET_ID、DEV2_PERSON_REFERENCE_ID、DEV2_PERSON_REFERENCE_MANIFEST、DEV2_PERSON_OUTPUT_ROOTを外部指定し、生成先はrunner.tempの別候補とする。従来の誤った固定PERSON_REF_001メタデータと出力先衝突を解消する。multiview_dimensions.pyはfront/back/left/rightを優先、片側sideしかない既存剣士は不足を明示し診断に限定。既存MakeHumanソース（CC0-1.0、commit a8bc2d54、PROVENANCE.jsonのハッシュ）＋既存Blender/Python/NumPy/Pillowを利用。人型形状・髪・顔の新規精密造形/表情/比較自動回帰は未実装。dev2-envelope-candidate.yml のworkflow_dispatch object_id またはpush時のregistry defaultで実行。原画6ファイルを実取得してSHA256全一致、outfit/equipped各87段の診断測定、左右独立を欠くfourDirectionComplete=false。方向測定単体3/3、Python構文成功。既存剣士候補GLB/承認を変えず、artifactをレビューする。OSS追加費用なし、原画の不足と材質・人物実品質は残工程。
- チェックポイント: r54の公開成功、CI修正と第2バッチ候補実装、再Actions実行・アーティファクト・画像確認待ち。旧環境への変更なし。

### 2026-12-24 DEV2 実描画・共通バッチ回帰結果（r55修正前）
- 監査コミット 3f50081423d46280eef56513a3c872c067647598、r54 599c93598078e60a0a8210910b8c7cf5368aeac8、候補生成・接続 9106e5d70e19c97ebe9f904ca1a234c981786327。統合 51455593943 成功、専用Pages公開 51455712345 成功。dev2-objects → dev2 の登録済み16 GLB/16 WebPはblob SHA全32件一致。
- 地形候補 51455593831 成功（16件、全件構造検査0 error/0 warning、候補のみ未承認）。人物 51455593913 成功、experimental-envelope-not-approved。四方向未完の原画像は6枚のハッシュ一致・衣装/装備各87測定行、左右独立入力なし。候補を正式資産へ自動昇格しない。REG04/05/07、アクション、4ドメイン成功。
- 実描画 51455594040、artifact 17715375211 はGitHub runner Chromium/SwiftShader、412×915 viewport、実際のr53/r54画面。2Dは単色矩形から16種の実WebP配置・凡例へ改善。3Dは未登録の簡易剣士から登録済み未承認候補GLBへ変更、起伏は確認できるがまだ低品質、直線境界・植生不足、人物造形・カメラ正面・画面下端は不合格。r53/r54画面表示までの計測は2170/768ms（実機ロード/FPSではない）、JS例外なし。テストは気象Canvasを含め2枚のため誤判定して失敗。画像は生成イメージではなく実ビューア。
- r55: scene.mjs でWebGL描画Canvasに識別属性、+Zを向く汎用GLBに対し初期headingと追従Yawを整合。viewer.htmlを実画面高のflex配置にし、操作画面も含む下端切れを抑制。map-render-regression.mjs は描画Canvas・気象Canvasを区別し、同一ブラウザで俯瞰画像・FPS・画面内寸法を取得する。再実行は dev2-terrain-regression.yml push。新規資産・マスタなし。
- 残工程: 16候補の実描画確認と品質判定、材質ブレンド、洞窟・山・岩・街道・草木の自然形状、川床/流水ASSY、LOD/インスタンシング、人物の左右原画・精密顔髪・骨格/表情/モーション回帰、自動誤差補正、Pixel実機測定。現時点は品質合格ではない。旧環境変更なし。

### 2026-12-24 全エンジンの公開接続不整合修正
- 51455593827 verify成功、integrate / integrate job 159009523118 の最後のpublication dispatchのみ失敗。push直起動の統合 51455593943 と専用公開 51455712345 は成功済み。原因はdev2-full-engine.ymlからdev2-integrate.ymlを呼ぶ際のDEV2_PUBLISH_TOKENの未受渡し。secret値は参照・取得せず、必要な名前のみ workflow_call.secrets へ任意宣言、呼出側から明示受け渡し。旧環境や他secretへの権限追加なし。
- r55修正 SHA 49c69be9bab247a934b4a9485eff032772c10d5f、bundle 771604280c6798529e6d1265ebaa564aede45200、統合 51456426065 成功、実描画 51456426146 成功、専用公開 51456597244 実行中。人物候補の実生成結果: 76メッシュ、1スキン、163関節、16クリップ。candidate SHA256 38e92bb86d311122c0a5b0a2623bfb979e4d846b5296432f32a282608e9f524a、artifact 17715245378。顔/服/毛髪・IK/接地は未合格、publicationAllowed=false。地形候補 artifact 17714317030、16件GLB validator全0 error/0 warning。候補の実描画・品質は別途判定する。

### 2026-12-24 r55 実画面取得・公開確認 / 再開チェックポイント
- GitHub実行 51456426146 成功。artifact 17713609104（before/after 2D、3D、俯瞰PNG各2枚とmetrics.json）。実ビューアを同一412×915 viewport、SwiftShader CPU WebGLで描画。r53 vs r55: 3206ms→1220ms、requestAnimationFrame 6.31→13.97fps（CPU仮想描画、スマホ実測・実GPU FPSではない）。WebGL 1枚＋気象Canvas1枚、JSエラー0、画面内寸法OK、人物GLBの背後視点・左スティック表示・俯瞰切替を画像で確認。r55の地形は未配置セルを捏造しないため俯瞰で配置範囲が明確。直線境界・低い起伏・植生なし、顔/衣装の低精度は目視不合格。画像取得成功は写実品質合格を意味しない。
- r55 統合 51456426065 成功、個別Pages公開 51456597244 成功、公開ソース比較・配信ファイル比較成功（job 159011085145）。dev2 の viewer.html r55確認。シークレット受渡し修正 63dc426b4164a2ee756ceb90035fb443168d20a5、統合 51456845263 成功。full-engine 51456844965 verify job 159011926559 成功、統合呼出しは実行中、次回最終状態の照合。追加公開 51456993380 実行中。
- 再開時最優先: 候補はまだ承認/配信されていない。16 GLB候補の頂点形状が連続地形レンダラで失われないよう、登録マスタ由来の高さ/形状情報を共通コンパイラへ接続して実描画比較（隔離候補環境、無断昇格禁止）。次に実PBR材質ブレンド、植生・岩の登録/配置、川床/流水ASSY、人物の顔/髪/服の部品別再造形・4方向完全入力・回帰補正。既存UIシーン内で直接構築される操作要素と動作も共通マスタ経由へ完全統一する残課題。全画面の完全監査ではない。旧DEV/STAGE/PROD/OW変更なし。現品質は未合格。再開時にはここを起点として、GitHub最新本体・実機状況を再照合する。

- 追記: full-engine 51456844965 全体成功、51456845263 統合成功。公開シークレット受渡し修正により再利用経路からの自動公開起動も確認。競合する公開 51456993380 は新しい公開 51457140815 によりキャンセルされ、最新公開は実行中。r55の公開済み成功 51456597244 は維持。設計記録 cbf819dbc1fae12c25c229ffe1bbc9fe6f34a231。

### 2026-12-24 r56 50区画大陸・ガードレール/洞窟・人物動作の厳格マスタ化
- ユーザー実機r55画像に対し、大陸は既存1200配置=40×30セル（80×60m）×50を規模基準とする。暫定10列×5行=400×150セル、800×300m、60,000地表配置、既存erindor-layout.jsonは保存し変更しない。オフライン生成 generate-continent.mjs が現在の共通registryのtileId/placementRoleからID解決、独立した全50の2D配置ファイル・既存world-hierarchy.jsonにarea/siteノード追記。重複マスタなし、再実行で既存配置を上書きしない。世界階層から区画2D編集→3D表示。区画別端末保存に既存IndexedDB map-transfer再利用、元r55編集保存と分離。全区画の連続ストリーミング/自動歩行遷移は未実装。配置バッチは自然な非反復高低差、山地、街道、河川、森地表・雪・岩・崖等を地形データ化。2D cornerOffsetsMは共通標高関数で作成、compilerで境界角点平均/法線と共通歩行面を構築。水系独立GLBの端部・材質ブレンドは残課題。
- ガードレール木・鉄・石の2mモジュール（7 mesh, FIELD_GUARDRAIL_001）、岩石の10m中空トンネル（56 mesh, FIELD_CAVE_TUNNEL_001）を共通 unified/run.py→unified/generate.py から生成。既存材質マスタのみ利用、形状データとしてprepare_recipes.py、共通生成器へ任意indexed_mesh/bevelを追加。洞窟は床・両壁・9分割アーチ×5区間の個別部品、中心通路の1.7m高さAABB侵入なし構造チェック。ガードレール37連接ユニットを2Dに明示配置し、隣接端の標高一致（2mm以内）と勾配をテスト。候補GLB・候補metadata・request・ASSY structureを共通registry/asset-transferに新規候補登録、承認/activeRevision付与なし。旧資産削除/無効状態を復活させず、既存formal assetを変更しない。バッチregister_candidates.py --register-new明示時のみ新規登録、既存は上書きしない。Blender 4.3.2による実GLBローカル生成成功。SHA256 rail=9dd2bc37f501c7ef18acc7664c03e30e10026f7304ae4200cebb77e8aa843879 / cave=367284462fc64827e630abcf0b7d40368e13c3355f203a6665a20e7c825f1ed3。現場強度や写実的材質、洞窟実際歩行は未検証。
- 人物監査: r55はスティック入力・移動速度・動作IDの決定はマスタ経由、しかしGLB clip[0]への無条件フォールバック及びidle/walkの相互代用が存在した。r56は最新fetchしたaction-master.jsonをsceneに渡し、locomotion policyに従う選択IDと登録clipBindingのみ再生。未接続動作明示、該当なしは停止、別動作に代用しない。runEnabled=falseを維持。人物候補への共通build_person.pyで通常idle、歩行時の腕姿勢修正、生成するクリップが全てaction masterに存在することを検証。既存剣士GLBにidleがないので新候補を生成・検証して登録更新するまでは静止状態の動作不足が明示される。戦闘その他全画面や全人物の監査完了ではない。
- ローカルNode 38/38（continent 50/60,000、陸地境界5770サンプル max差3.6e-15m、レール37/洞窟1、削除再生成禁止、マスタ外clip代替禁止、既存35）。HTML module/JS/Python構文検査。実機FPS・動線の品質合格ではない。CI .github/workflows/dev2-continent-layout.yml は候補を共通バッチ再生成しKhronos validator検査、全50区画を生成しbotコミット、既存dev2-integrate.ymlと公開専用経路へ明示接続。実ビューアの洞窟/レール区画2D・3D・俯瞰PNGをSwiftShaderで取得する別job。候補は未承認、正式資産に自動昇格しない。
- チェックポイント: r56基盤実装・候補生成/登録と38テスト成功、リモート Actions/全50配置生成/統合/公開/画像未確認。次に演者動作の新生成確認、実際の洞窟通行、境界を跨ぐプレイヤー遷移、広域ストリーミング、材質/植生の写実化。旧DEV/STAGE/PROD/OW変更なし。

- r56実装SHA f43182ce1dada888372f670d93f56e491c1f8aed、REG04/05/07及びobject graph audit、bundle、単独統合51460465096成功。terrain-regression 51460464553/job159024233516 は旧固定transfer keyを要求する静的assertで失敗。区画別transferKeyへの変更に合わせ、編集/閲覧双方の同一名前空間と旧レイアウト互換を検査するassertへ更新。
- 共通品質ビューア追加監査: unified/engine/viewer.mjs は従来combat-actions.jsonをボタン/ループ/直再生の起点としていた。action-master.json既存policyにpersonPreview（default/returnTo）を定義し、共通masterのclipBinding/id/label/loopだけで全人物の候補ボタンと再生・終了後の戻しを決定。初期・終了後もcreateActionEngineを経由。個別combat-actions.jsonは実行時参照廃止（既存歴史ファイルは削除せず）。人物以外の旧個別試験アクションは別途監査対象。

- 大陸batch 初回Actions 51460464826/job159024232387はCIのBlender glTF exporter依存numpy未導入で停止（ローカルBlender生成は成功）。既存成功dev2-unified.ymlと同じ blender python3-numpy python3-pilを導入、Blender内importを明示検証し再試行。人物ビューア接続/転送テスト修正SHA 8359aef9eab82a05fd323f48785b04bc9fccabb1。全エンジン51460464634成功。大陸50区画の永続出力はまだ未達。

- 大陸バッチ依存修正 2a5bc92c09153473f5b3d9a2916c46a9d68cade6、run 51461006306 を再実行中。terrain-regression 51460837501 の旧readTransfer固定KEY assertも検出したため、map-transfer.mjs に既存DBの共通mapTransferKeyを追加し、2D書込/3D読込は同関数で区画別名前空間を導出。旧erindor-layout.jsonは従来KEY保持、区画1/2の非衝突と不正パス拒否を直接テストする。共通人物品質ビューアbundle 8fa09156ab8ccb556423b56bb79121f40c472607、action test 51460837444・統合51460842556成功。

- 大陸バッチ再試行51461006306 generate job159026058679成功、GitHub tree9fb8833dedcc1f3bdcb983c0dd8376a7c52e23beに50区画ファイル・既存世界階層50site追加・旧本体維持を確認。統合・実描画job進行中。transfer共通化972cc3f91424d7b5a124e97b8ebaf795a4ce2b73。人物生成51460464551成功、artifact17717330420、前候補7493021244bf8b0a36276641f999539c4d426aeb671476b310c501c7d96766e2に対し新候補1cd98e69397170b3fe438611c9adbb0f697a843884689b758d0190e13f822c48、17clips（idle追加）・原画PERSON_REF_SWORDSMAN_001・未承認を実バイナリとmetadataで照合。共通sync_review_candidate.pyとdev2-person-candidate-sync.ymlで実行済み候補の登録済み未承認リビジョンのみ比較交換（source run/branch、SHA、既存候補一致、共通action binding、reference ID、承認禁止）。明示batch requestは実行入力でmasterではない。統合公開は別途確認。

### 2026-12-24 r56 完了した工程・未解決事項
- 大陸batch再試行51461006306: generate 159026058679、render 159027031113、integrate 159027032739全成功。bot 9fb8833dedcc1f3bdcb983c0dd8376a7c52e23be で50区画（10,919,945 bytes）、既存世界階層に50追加。既存erindor-layout.jsonは変更しない。候補生成と登録2件はKhronos validatorエラー・警告なし。artifact17717110799候補・metrics、17716447713実描画。area25 の2D配置1206件（地形1200、レール5、洞窟1）と3D/俯瞰実画像を取得、JS例外0。洞窟は中空アーチの試作で材質が人工的、岩山に溶け込む自然洞窟未達。草木・材質境界・水系・隣接区画の見え方も未達。両対象レンダリングは同一区画から取得（レールの近接画質は未検証）。ローカルで実candidate.jsonの部品コリジョンをGLB座標系へ変換した共通moveWalkerの通路中心試験は12m（z37→25）通過、実機操作は未実施。全区画移動連結・材質継ぎ目・候補品承認は次工程。
- 区画transfer修正後 terrain regression 51461174547 成功。共通品質ビューアmaster接続・full engine 51460837605成功。人物sync実装206ae3c1b658ada63eded056db5573ed038284dc、run51461649011 sync159028228461/統合159028488669成功。bot f687ba0920f57f91790cf352d47faff2e509fd7e。dev2-objectsとdev2の登録テスト剣士候補SHA256 1cd98e69397170b3fe438611c9adbb0f697a843884689b758d0190e13f822c48 一致、idleを含む17clip。承認済み資産への昇格なし。新候補の実機姿勢確認は未実施（area25実画像は旧16clip候補の時点）。
- 専用Pages 51461434360 成功（50区画とr56公開）、追加の人物候補公開51461852132は後続51462040644によりキャンセル。後続実行中、人物更新の配信版確認は残。同時full engine51461648906成功。再開時最新公開runと実機表示を照合する。

- 最終確認: 専用Pages公開51462040644/job159029704749成功。新未承認剣士候補の統合以降の公開要求を完了。r56実機の見た目と操作評価、新idleの実画面確認は未実施。完了チェックポイント。

### 2026-12-24 r57 最新確定（旧洞窟専用モデル仕様に優先）
- ユーザー確定: 洞窟は既存マップチップに勾配を付けて重ねるマップASSYとして共通オブジェクトマスタに登録、DEV2のステージ（旧STAGEではない）で選択・配置・削除する。専用洞窟GLBと生成レシピ・転送登録を削除。新ASSY MAP_ASSY_ROCK_PASSAGE_001は専用GLBなし、登録済みrockチップ15部品、未承認。既存area25の専用洞窟配置だけを同位置のASSY参照に移行。50区画・60000地形配置・800×300mと既存レール維持。新規テストマップ禁止。
- 変更: registry.json、asset-transfer.json、object-graph.mjs、map-studio/{compile,walk,scene,generate-continent}.mjs、index/viewer/hierarchy.html、world-hierarchy.json、placement-compile/continent-regression.test.mjs、registry.html、unified/world-requests/prepare_recipes.py、unified/engine/continent-render-regression.mjs、dev2-continent-layout.yml。旧FIELD_CAVE_TUNNEL_001の4成果物削除。共通コンパイラでASSYを展開し、上層shellの実三角形と共通クリアランスで床を維持する。部品が削除・無効ならASSYの配置不可。初期2Dは世界階層の登録済み大陸区画へ遷移。人物動作は既存共通action binding維持。
- 検証・起動: node --test map-studio/placement-compile.test.mjs map-studio/continent-regression.test.mjs（objects配下）。既存dev2-continent-layout.ymlのpush起動→生成・50区画検証・実レンダリング・統合。OSS追加なし（既存Three.js/Blender/Playwright）。承認・実機合格なし。幅長さ補正、任意回転、写真PBR境界・16種画質向上は継続課題。コミット/Actions結果は後続追記。

- r57 開発コミット 56a2527970cd0110ab63b18e14e30fde82ee6115。ローカル65テスト成功。Actions大陸/構造51465394993、地形51465395000、統合51465395016、bundle51465395042（起動確認・終了待ち）。
- 共通2D寸法編集: 1～32セル（2m単位）の幅・長さを既存map_editor_transformに登録。地表の非流水・回転0度を対象に実配置の矩形を共通コンパイラで展開、勾配±45度、歩行面の共有角点を描画と当たり判定で利用。原本は1配置。任意角度および上層・流水の寸法編集は未対応。既存50区画は保存維持。

- r58 地表境界: map-studio/terrain-blend.mjs を共通sceneに接続、既存承認CC0 PBRのbasecolor/normal/roughnessを最大4×4、512px/材質のアトラスにまとめ、登録2D配置由来のindex lookupで4隣接材質を滑らかに混合。流水と上層ASSYは独立。新テクスチャ素材追加なし。実描画・FPS・スマホ負荷は未検証。10倍写実化の合格未達。

- r57 51465394993 を含む10起動run全成功確認。r58ローカル66テスト成功、構文検査成功。CIで実描画とシェーダコンソールエラーを確認する。

- r58 commit 08fc780c14a51b04e2810aae63dd100940503e7b、batch 51466027617 generate159043050662/render159043700349/integrate159043702549成功、artifact17717454743（area25、登録ASSY選択true、JS/GLSLエラー0）。実画像は地表境界改善したがミップマップなしによる俯瞰ノイズが顕著で品質不合格。r59で512px atlas slotに16px周期gutter、480px内部、mipmap/anisotropy4、未ラップ座標微分textureGradに変更。旧15部品ASSYを同一登録IDの25部品（幅10m、長さ10m、最大約3.9m）に更新、幅方向5区画の連続した屋根・斜面を共用マップチップで構成。2D配置原本は不変。実描画で同一区画に一時配置・undoも検証する。承認なし・端末FPS未測定。

### 2026-12-24 一元管理の必須条件・残工程（ユーザー再確認）
- 旧DEV資産・実行参照は禁止。DEV2独立開発。dev2-objects→dev2→専用Pagesのみ。
- 全資産の存在・状態・配置選択は共通オブジェクトマスタ、部品構成はASSY、全画面・UI・遷移は画面構成マスタ、操作は共通アクションマスタ、骨格動作はモーションマスタを唯一の起点とする。独立固定ID一覧・削除済み資産復活は禁止。新規画面にも適用する。
- 残工程: 人物の原画忠実度・顔髪衣装・表情、戦闘接触とIK、建築内装照明・家具扉・衝突、全16種マップチップ写実化・境界・任意回転寸法・区画接続、4分類共通生成精度、全画面のマスタ参照横断回帰（登録/更新/削除/無効化連動）、スマホ実機FPS・操作・品質承認。既存r59以降の実績と照合して未完のみ実施。完了時に対象ファイル・SHA・Actions・実描画・公開結果・残課題を本書へ逐次追記する。現時点で全画面一元管理の完全合格は未確認。

### 2026-12-24 r59 検証・公開チェックポイント
- 開発コミット 10327e12d609035959eb4c5980ca012a740b5108。ローカル66 tests成功。大陸共通バッチ51466690489 generate159045289332/render159045942271/integrate159045942920全成功、実描画artifact17719093231、構造とmetrics17719183941。既存area25でマップASSY選択、2D一時配置、undoすべてtrue、JS/GLSL error 0、移動試験開始。その他9起動run成功（terrain51466690584、bundle51466690527、object graph51466690523、full engine51466690497、統合51466690533）。DEV2統合viewer r59確認、専用Pages51467063033 job159046585361 success（配信ファイル照合含む）。旧環境変更なし。
- before r56 artifact17716447713、after r59 artifact17719093231 は同一既存区画の実描画。専用洞窟GLB廃止、25枚の岩チップで上層通路を構成、材質境界の補正と縮小ノイズ改善を目視確認。屋根の開口はまだ人工的、樹木・草・岩オブジェクト追加、より自然な地形形状、全16種の生成GLB再刷新、水面、区画間連続移動、任意角度/上層サイズ編集、マップASSY新規編集UI、人物精密造形、実機FPS/ロード時間は未完了。写実性10倍/FF級は未達、未承認のまま。次工程は共通生成バッチの形状と自然物の登録・配置の品質改善、全16種個別品質検証と実機比較。

### 2026-12-24 地形候補の材質別起伏改修
- `dev2-modules/objects/map-tiles/build_tile_glb.py` commit `87f4157cb1c99ce74cb6dbcf1ac88ea8dd079075`：16材質別の振幅・周波数による候補形状と端部1.5mの減衰を追加。既存基底形状、ID、分割数、未承認状態を維持。既存CLI output/--segments と dev2-map-tile-glb.yml を利用する。
- 手続き型候補であり写真PBR・法線・本編連続地形への接続は未完。Actions結果、実GLB、実描画、統合公開は未確認。旧環境変更なし。

- 法線出力改修 `213b9e636504c75a761fe69fe4d9cb6d6979f741`：build_tile_glb.pyで材質別高さの中心差分から単位法線を算出しGLB NORMAL accessorへ出力。既存CLI・未承認状態維持。写真PBR接続、GLB validator、Actions、統合公開、実描画は未確認。旧環境変更なし。

### 2026-12-24 現行マスタ読込の候補生成モード
- `build_tile_glb.py` SHA `f692c521af85b64843822943448b54e0752f321e`：`--registry dev2-modules/objects/registry.json` オプションを追加。現行registryのmap_tileからactive=false・廃止状態を除外し、既知材質のみ候補GLB生成、未対応tileIdはmanifestへunsupportedとして記録し代替生成しない。元の引数互換は維持。
- この処理は候補出力のみで共通登録・正式GLB更新・写真PBR・全16種対応ではない。旧CLIの固定材質モードは残存。Actions実行・GLB検証・統合・公開未実施。旧環境変更なし。

### 2026-12-24 現行16地形IDの候補形状対応
- コミット `4ef8bb02638d5c2837818e705d6b54433f66e658`：registryの現行16 tileIdを照合し、乾燥地表12種類の起伏定義を候補生成器へ追加。river/waterfall/shallows/lavaは専用水・溶岩描画を必要とするため静的地表GLBへ代用せずmanifestにrequires-dedicated-generatorを記録。旧生成ワークフローのif:falseは維持し、削除済みGLBの復活・承認済み資産上書きを防止。
- 現時点で候補コード更新のみ。専用水/溶岩生成、共通バッチ正式統合、CI・実描画・公開・実機評価は未完了。

### 2026-12-24 乾燥地表候補の構造修正と隔離CI
- `82091850878b34ed65de3a01bc5f4b06a86502ff`：現行マスタの4m地表寸法に候補メッシュを一致、三角形の表裏を法線に合わせ修正、cliff専用形状、GLBヘッダ・accessor・bufferView範囲の構造検証を追加。候補のみで正式資産更新なし。
- `6cac8f30b6312acd1fc9660a18d48dde7fa901b2`：旧削除GLBの自動再生成・コミットを禁止したまま、ワークフローを一時ディレクトリへの現行マスタ候補生成・12地表/4専用型の構造検証・短期artifactに変更。GitHub contents書込権限なし。正式登録・統合・公開はしない。
- Actions成功/実描画/写真PBR品質/実機FPSは未確認。水・滝・浅瀬・溶岩は専用生成未実装。旧環境変更なし。

### 2026-12-24 隔離地形候補CIの実行結果
- Run `51470864481`（workflow `DEV2 canonical terrain candidate validation`、job `159059381652`）completed/success。checkout、Python、現行マスタに基づく候補生成と12地表/4専用型の検証、artifactアップロードの全ステップsuccess。承認済みGLBへの書き込みなし。
- 合格範囲は候補GLB構造とマスタID整合性。写真PBR・実描画・FPS・公開・4専用型の完成は未検証/未完了。次は現行3D地形描画への材質接続と実画像回帰。

### 2026-12-24 写真PBR地形アトラスのマスタ整合性ガード
- `a9fd7704dadd3d9abab3889584c9545d990b1c1c`：map-studio/terrain-blend.mjsの2D walkCells数、cellSize、全tileIdの材質マスタ存在を検証。未登録IDを先頭材質に誤表示せずnull返却。既存CC0 PBR atlas（basecolor/normal/roughness）と一元管理は維持。マテリアル破棄時にGPU atlas texture3種とindex textureを解放。
- 本コミットのJS実描画・既存画面への回帰は未検証。Actions実行・dev2統合・公開未確認。旧環境変更なし。

### 2026-12-24 PBRマスタ整合性改修の自動回帰結果
- `a9fd7704` pushに対するActions 5件が全件success：REG04 `51471056363`、REG05 `51471056388`、terrain regression `51471056390`、continent layout/modular batch `51471056472`、REG07 `51471056382`。
- 回帰成功はコード・バッチの通過を意味し、写実画質・実機FPS・DEV2公開での描画合格を保証しない。承認済み資産更新なし、旧環境変更なし。

### 2026-12-24 大陸バッチ実描画・統合・公開の追跡
- DEV2大陸run `51471056472`：generate job `159060038494`、render job `159060825863`、integrate job `159060826449` がすべてsuccess。実描画artifact `17721861024`、構造artifact `17720834267`。
- DEV2公開先リポジトリの最新確認run `51471447137`（Publish DEV2）がcompleted/success。ただし当該公開runと上記大陸runの厳密なコミット対応、および描画画像の目視合格は未確認。写実10倍・スマホFPS合格は主張しない。

### 2026-12-24 地形GLBの面向き回帰修正
- コミット `0758fd8225af142cf74e213a64d39bcfc9c041ed`：`dev2-modules/objects/map-tiles/build_tile_glb.py` の三角形インデックス順序を `a,c,b,b,c,d` に修正。従来の `a,b,c,b,d,c` はX/Zグリッドの面法線が下向きとなり、裏面カリングで地表が消える危険があった。
- `validate_glb` でBIN chunk、インデックス境界、最初の三角形の上向き面方向を検証し再発を検出。未承認候補生成バッチのみ変更。承認済みGLBの再生成や公開への強制反映なし。
- Actions実行結果・実描画の品質・統合公開は未確認。

### 2026-12-24 GLB検証失敗の原因と修正
- コミット `0758fd82` の6ワークフロー中、REG04 `51475411869`、REG05 `51475411895`、REG07 `51475411855`、terrain regression `51475411863`、isolated integration `51475411816` はsuccess。candidate validation `51475411813` はfailure。
- 失敗job `159074714889` のログ：`ValueError: invalid BIN chunk`。原因は検証器のBIN識別子がPythonのエスケープされた文字列 `b'BIN\\x00'` として誤記されていたこと。生成器の出力は `b'BIN\\0'` を使用。
- 修正コミット `6d38008d10133fcce907cef770e7c4d1306b055d` で検証側を `b'BIN\\0'` に統一。再検証結果は未確認。承認済み資産・旧環境は変更なし。

### 2026-12-24 BINチャンク修正後の全件回帰成功
- `6d38008d10133fcce907cef770e7c4d1306b055d` のpushに対するActions 6件が全件completed/success。candidate validation `51479310450`、terrain regression `51479310572`、isolated integration `51479310463`、REG04 `51479310532`、REG05 `51479310758`、REG07 `51479310536`。
- GLB候補の検証器と上向き面方向の自動テストは通過。候補の承認、写実品質、実機FPS、公開済み画像の目視評価は未完了。

### 2026-12-24 地形GLB全三角形検査強化
- コミット `3b7fe8ce3a9e01f7d2166832629b8878afc6438c`：従来の最初の1三角形のみの検証から、全インデックス三角形の面向き・退化面・インデックス範囲、頂点/インデックスのバイナリ切断を検出する検証に拡張。候補生成GLBのみ対象で承認済み資産は再生成しない。
- 直前 `6d38008d` のActions 6件は全件success（candidate `51479310450`、terrain `51479310572`、integration `51479310463`、REG04 `51479310532`、REG05 `51479310758`、REG07 `51479310536`）。新コミットの回帰結果は未確認。

### 2026-12-24 全三角形検証のActions結果
- `3b7fe8ce3a9e01f7d2166832629b8878afc6438c` pushのActions 6件はすべてcompleted/success：candidate validation `51481557455`、terrain regression `51481557504`、isolated integration `51481557450`、REG04 `51481557399`、REG05 `51481557524`、REG07 `51481557429`。
- これは未承認候補GLBの構造検証成功であり、写真PBR素材・実画面の写実品質・公開反映・実機FPSの検証完了ではない。

### 2026-12-24 地形候補の継ぎ目連続性改善
- コミット `622bd35cf8881bf8f9aa14d58474c76c78baed89`：`build_tile_glb.py` のflat地形の周期波による境界高さずれを廃止し、cliffを含む候補地形の基底起伏と材質微細起伏を端部で0に収束。4mタイル候補の境界段差を抑制。中央の崖起伏は保持し、実際の大陸勾配は2Dコンパイラ側で管理する。
- 未承認候補生成器のみの改修。承認済み資産再生成なし。写真PBR画質改善や実描画検証完了は未主張。Actionsは追跡待ち。

### 2026-12-24 地形候補継ぎ目修正のActions結果
- `622bd35cf8881bf8f9aa14d58474c76c78baed89` pushのActions 6件はすべてcompleted/success：terrain regression `51483937980`、candidate validation `51483938200`、isolated integration `51483938043`、REG04 `51483938039`、REG05 `51483938124`、REG07 `51483937984`。
- 未承認候補GLBの幾何検証と既存地形回帰が成功。実際の3D画面の境界の目視検証、写実画質、スマホ実機FPSは未検証。

### 2026-12-24 PBRアトラスのWebGL互換性修正
- `6871eb877e58635005055e7de5935ffbb410ce6e`：`dev2-modules/objects/map-studio/terrain-blend.mjs` のGLSL `textureGrad` 呼出をWebGL1/GLSL ES 1.00で使用可能な `texture2D` に置換。従来の `textureGrad` は拡張・GLSL版次第で未定義となり、写真PBR地形シェーダのコンパイル失敗を引き起こす可能性があった。shader cache keyをv2に更新。
- 本変更はWebGL互換性のコード修正。画質向上・実機描画成功は未検証。dev2-objects限定、旧環境変更なし。

### 2026-12-24 PBRシェーダ互換性修正のActions結果
- コミット `6871eb877e58635005055e7de5935ffbb410ce6e` の5件すべてcompleted/success：terrain regression `51485351376`、REG04 `51485351424`、REG05 `51485351371`、REG07 `51485351394`、continent batch `51485351467`。
- 大陸バッチ内generate `159107711782`、render `159108242650`、integrate `159108243292` も成功。実描画成果物artifact `17726663010`（1,755,135 bytes）、大陸構成artifact `17727660974`（3,730 bytes）を生成。
- 描画ジョブ成功は画像内容の目視品質保証ではない。実際のWebGL画面でのPBRテクスチャ・継ぎ目とスマホ実機FPSは未検証。

### 2026-12-24 実描画成果物の目視レビュー
- Actions `51485351467` のartifact `17726663010` を取得・展開。`map_passage-3d.png`、`map_passage-overview.png`、`road_guardrail-3d.png`、`road_guardrail-overview.png` を目視確認。`metrics.json` はCPU software WebGL、errors空、assembly selection/placement/undo成功、実機FPSではない。
- **不合格（写実品質）**：地面のテクスチャ反復と格子状の境界が目立つ。遠景は単色の空で、岩・草・土の自然な移行や植生の立体感は不足。道路と地形の色・形状も人工的。3Dビューアの表示バージョンはr59。
- この成果物はWebGL互換性修正の実機表示証明ではない。次工程：既存マスタを参照したPBR画像の実使用確認、境界ブレンド改善、自然形状・植生の追加、同一カメラでbefore/after比較、Pixel級実機性能測定。旧環境変更禁止。

### 2026-12-24 疎な2DマップのPBRブレンド修正
- `b0f5d245ded11fce98625f4999ef451717aebba1`：`terrain-blend.mjs` は従来 `compiled.walkCells.some(cell=>!lookup.has(cell.tile))` により未配置セルの `tile:null` も未登録扱いしてnullを返し、共有PBRブレンドを全面無効化していた。未配置セルはアトラスインデックス0とし、未登録の非nullタイルIDは引き続き拒否するよう修正。キャッシュキーv3。
- 2Dマップに空きがある実際の編集中マップを対象とした原因修正。Actionsおよび実描画before/afterは未確認。未承認資産の自動承認なし、旧環境変更なし。

### 2026-12-24 疎マップPBR修正後の実描画比較
- `b0f5d245ded11fce98625f4999ef451717aebba1` の5 Actionsは全件success：terrain regression `51491430629`、REG04 `51491430729`、REG05 `51491430708`、REG07 `51491430669`、continent `51491430635`。大陸generate/render/integrateすべてsuccess。
- 新実描画artifact `17729696906` をダウンロードし、前回 `17726663010` と同じ412x915ピクセルの `map_passage-3d.png` / `road_guardrail-3d.png` を比較。変更画素はそれぞれ7017/6800だが大部分の画面構図は同じで、格子境界・地表反復・単色空は残存。写実品質不合格。
- 画像の表示ビルドはr59のまま。新しいシェーダが公開ビューアに実適用された証明は未取得。次工程は `scene.bundle.js` とモジュール読み込み導線の整合確認、共通マスタからのPBR有効化診断、品質改善後の同条件再描画。

### 2026-12-24 PBR変更が公開ビューアに反映されない根本原因
- `viewer.html` は `scene.bundle.js?v=shared-walk-20261224-r59` をimportする。`terrain-blend.mjs` のソース変更だけではバンドルは変わらない。
- `.github/workflows/dev2-map-preview-build.yml` のpush pathsに `terrain-blend.mjs` が欠落していたため、前回のWebGL互換性修正と疎マップ修正はブラウザ実行ファイルへ未反映だった可能性が高い。
- `1379cdf75644c9c5a54b4c334c5432520f020bb6` でpathsに同ファイルを追加。Actions `51492427952` 起動（確認時queued）。これによりworkflow自身の変更で再バンドルされ、以後のPBR変更も自動同期する。
- 未完了：バンドル更新コミットと統合公開の確認、ブラウザキャッシュ更新、再描画比較。

### 2026-12-24 公開PBR v3-sparse とバンドル実描画回帰
- `1379cdf7` によるバンドル再生成Actions `51492427952` 成功、生成コミット `a06d28f0`。`scene.bundle.js` に `dev2-registered-pbr-blend-v3-sparse` が含まれることを確認。
- `e48cdf70` による統合Actions `51492835387` 成功。dev2の `dev2/objects/map-studio/scene.bundle.js` にv3-sparseを確認。
- 公開先 `yamadayoshitaka/hai-gin-rpg-dev2` のPublish Actions `51492936238` success、deploy-pagesおよびserved-files照合ステップsuccess。
- `1f5bd962936ade75d5c0d51fee3fb8b37d76298f` で `.github/workflows/dev2-continent-layout.yml` のpush pathsに `scene.bundle.js` を追加し、バンドル更新時の実描画回帰を起動可能にした。Actions `51494751939` は確認時queued。
- 未完了：新PBR適用後の実描画比較、スマホでの実FPS、地形境界・反復模様・空の写実改善。

### 2026-12-24 公開PBR再バンドル後の実描画評価
- `1f5bd962` による大陸回帰Actions `51494751939` のgenerate/render/integrateは全件success。描画artifact `17730697814` を取得し、`map_passage-3d.png` と `road_guardrail-overview.png` を目視確認。metrics.jsonはWebGL/page errors=[]、ASSY選択・配置・Undo成功。
- 描画では地形の格子状継ぎ目と反復、単調な草地・街道、地形と単色空の境界が顕著。写実品質は不合格。CPU SwiftShader描画につきスマホ実機FPSは未検証。
- 注意：今回の描画スクリプトは `scene.mjs` を一時的にesbuildでバンドルするため、公開済み `scene.bundle.js` の配信状態を直接検証するものではない。公開Actions `51492936238` はsuccess、served-files照合success。
- 次工程：共通登録GLBの材質実データ・描画時PBR有効化を計測、格子の発生箇所を切り分け、地形境界と写真PBRを改善して同一視点で再評価。

### 2026-12-24 PBR境界の混合幅調整
- `c82ebe2fbacd7070b05f7a1756fe64ba67b39185`：共通 `terrain-blend.mjs` の隣接セル材質混合を `smoothstep(.18,.82)` から `smoothstep(.38,.62)` に変更。過剰な幅のクロスフェードによる格子状の材質帯を減らす狙い。キャッシュキーを `dev2-registered-pbr-blend-v4-narrow-boundary` に更新。
- 既存オブジェクトマスタ・GLB・承認状態・2D配置データは変更なし。旧環境変更なし。
- Actions: continent `51496109328`、terrain regression `51496109303`、REG04 `51496109285`、REG07 `51496109296` 起動確認。確認時未完了。画質改善は実描画再比較まで未判定。

### 2026-12-24 PBR v4実描画検証
- `c82ebe2fbacd7070b05f7a1756fe64ba67b39185` の6 Actionsすべてsuccess（terrain `51496109303`、continent `51496109328`、REG05 `51496109362`、map preview bundle `51496109295`、REG07 `51496109296`、REG04 `51496109285`）。生成 `scene.bundle.js` に `dev2-registered-pbr-blend-v4-narrow-boundary` を確認。
- 実描画artifact `17732057114` の `map_passage-3d.png` と `road_guardrail-overview.png` を前回画像と同解像度412x915で比較。差分画素11234/376980、33035/376980。metrics.jsonのerrors=[]、選択/配置/Undo成功。
- 実画像目視：草地・街道・山の格子継ぎ目が依然明瞭、通常視点の上部に黒い地形面、単色の空と不自然な境界。v4は写実品質不合格。変更画素数は改善証明ではない。
- 次工程：登録GLBの面配置とシェーダの座標系を計測し、黒面・格子の原因を切り分ける。画像素材と2D配置はマスタ一元管理のまま維持。

### 2026-12-24 地形描画メッシュの4x4細分化
- `cb6acbf14e4569aa482e7dbba72b86071449a450`：`dev2-modules/objects/map-studio/compile.mjs` のregistered-placement-surface groundを、1チップ4頂点2三角形から25頂点32三角形へ変更。既存四隅の高さを双線形補間、隣接セルと共有する角法線を補間して正規化。高さ・配置・オブジェクトマスタ・当たり判定の意味は変更なし。
- 目的：地形陰影の角張き低減。双線形補間のため地形起伏の追加や曲面化の完成を意味しない。メッシュ量増加のため実機性能評価が必要。
- 起動Actions：integration `51497649855`、continent render `51497649863`、REG04 `51497649921`、terrain `51497649823`、REG05 `51497649857`、bundle `51497649887`、REG07 `51497649815`。記録時は未完了。

### 2026-12-24 地形接続ID自動生成（第1段階）
- `ed84b378bb914332d2771df00bc8895cd63d2e60`：`dev2-modules/objects/map-studio/compile.mjs` の2D配置コンパイルに `connectionEdges` を追加。左右/前後に隣接する基底地形の共有辺を座標から `edge:x:<x>:<z>` / `edge:z:<x>:<z>`、共有頂点を `vertex:<x>:<z>` として決定的に生成。接続先の登録オブジェクトID、頂点高さ、材質切替フラグを記録。
- 2D配置と共通オブジェクトマスタを唯一のソースとし、独立した固定接続IDマスタは作らない。描画メッシュや衝突形状は現段階では未変更。
- 次工程：接続ルール（同種地形、異種材質、街道の路肩、崖の段差）と実際の境界メッシュ生成、回帰テスト、実描画比較。Actions結果未確認。

### 2026-12-24 マップチップの不規則な透過相当ブレンド
- ユーザー要件：マップチップはカクカクしない形状とし、隣接チップ側に広がる端を徐々に透明化して重ねる見た目。
- `1871690aa681e827a9155b99ceedf0fcd21779c4`：`terrain-blend.mjs` のPBR材質混合をv5に変更。境界の混合領域を拡張し、世界座標の連続した正弦波変位で直線的な混合境界を崩す。アルファブレンドの追加メッシュは作らず、単一不透明PBR描画内で隣接材質の混合率を変えるため透過ソート・オーバードローを回避。登録済みマスタ、2D配置、GLBは不変。
- 注意：v5は材質の視覚的重なりのみ。地形形状のカクカク、崖、道路路肩の幾何形状の解決は別工程。Actions/実描画は未検証。

### 2026-12-24 継ぎ目チップを隣接地形に重ねる方式
- ユーザー確定仕様：元の地形チップを維持し、異種チップとの境界にだけ継ぎ目チップを自動生成して相手側に重ねる。芝生など描画する部分は不透明、外側は完全透明（ポリゴンなし）。不規則な輪郭を作る。
- `bdbba21947b037d56a04384fd01108ec017fc404`：`compile.mjs` で `connectionEdges` の異種境界を対象に、登録元材質を使う `surfaceRole:'seam'` の細分化帯メッシュを生成。輪郭は波形変位で変化し、相手チップ上へ延長。共有地形の高さ補間に追従し、わずかな深度オフセットでZ-fightingを抑える。独立固定IDは作らない。
- 残課題：現在の継ぎ目帯は+X/+Z方向の境界のみで、端部・角の接続、急斜面、重複レイヤー、スマホ描画性能、材質シェーダーv5との競合は未検証。実描画比較と回帰テストが必要。旧環境は変更しない。

### 2026-12-24 継ぎ目チップの斜面・描画競合補正
- `68ac2ed968290dc6ad2569d4733464e8dd219b1c`：`scene.mjs` の seam 専用登録PBR材質を両面描画とし、polygonOffsetで重ねた地形の深度競合を抑制。
- `6b2ff6fc722d7c6616ef25ec5f6ac1b1a6c9c272`：`compile.mjs` の seam 法線を共有地形の高さ勾配から算出、未定義高さを検出。
- `c150f6e12ec723982391ec0d120ba5420a50a046`：地図外周での高さサンプルをクランプ。
- 注意：黒い点線の原因確定には実描画比較が必要。継ぎ目の輪郭とコーナー接続も未完。旧環境変更なし。

### 2026-12-24 seam高さ欠損による回帰テスト失敗の修正
- Actions `51500403169` は `seam height not defined edge:x:1:0` と `edge:z:66:25` により失敗。原因：異種境界から隣接地形へ延長したサンプル位置が未配置セルに接し、4隅の高さが揃わない場合がある。
- `6b118c803f8d0973d714e82c1b090b9a29e53bd5`：`compile.mjs` でサンプルが欠損した場合、接続辺の共有頂点高さを線形補間して継ぎ目の高さを確定。生成中断を回避。
- 回帰テスト・実描画の再確認待ち。描画の黒線原因は未確定。

### 2026-12-24 地形材質の混合処理廃止
- 原因候補：`terrain-blend.mjs` の v5 シェーダーが登録地形の材質を隣接4セルと不規則な smoothstep で混合しており、独立した不透明 seam ジオメトリと表現方針が競合。
- `a2aab46ee0128a5d023214d74406861747a05372`：登録PBRアトラスは現在セルの材質を不透明にサンプリングし、材質の境界は seam の実ポリゴン輪郭で表現。GLBの登録材質・2D配置・共通マスタを維持。
- 黒い点線・四角い境界の実描画による解消判定は未完。旧環境変更なし。

### 2026-12-24 PBRアトラスのUV境界保護
- `d3976b4ecbc0bf74eadc884fb56296b62d9f0218`：`terrain-blend.mjs` の terrainUV をテクスチャ有効領域内にクランプ。繰返しUVの0/1近傍で隣接アトラスタイルを参照するリスクを軽減。マスタ・2D配置・シームジオメトリは維持。
- 注意：原因の確定には最新の描画成果物で黒線・境界の比較が必要。画質合格は未判定。

### 2026-12-24 seam 法線 NaN 修正
- 原因：`compile.mjs` seam 法線の隣接高さ差分で `h(...)??y` を使用。基準の `y` も null のとき null-null の演算や null と高さの差が不正確になり、意図しない法線・描画異常の原因となる。
- `37b959eb6f99bc5b2074fe6c6e6cb88be77f81cc`：欠損時の差分基準を確定済み `seamY` に統一。
- `241eb6cabde3d5dcb66563bbc35a9bc0c91a66dd`：地形・継ぎ目の頂点と法線の有限値チェックを回帰テストへ追加。
- 黒い破線との因果関係は実描画比較前のため未確定。旧環境変更なし。

### 2026-12-24 継ぎ目のPBRアトラス材質統一
- 原因候補：地形本体は共通アトラス、継ぎ目チップは登録GLBの独立材質を使用しており、UVと材質の参照経路が一致しなかった。
- `f58787da87fe300cbb377f94c265985742d2005f`：`terrainBlendMaterial` に固定登録アセットID指定を追加。共通アトラスから元の地形材質をサンプリング。
- `7b81873f0bfcb9f12917be6757be7b085ae167b0`：`scene.mjs` で継ぎ目チップも共通アトラスを使用。シーム用深度オフセット・両面表示を維持。
- 未解決：実描画で黒い破線と四角い境界の改善を確認する。テスト成功だけでは画質合格としない。

### 2026-12-24 地形PBRアトラス共有（スマホメモリ）
- `95f60562ce1b7e2f05651d80c49e9a10cb89f53d`：継ぎ目材質の生成時に地形本体の map/normalMap/roughnessMap/index を再利用。所有権を本体側に残し、継ぎ目材質のdisposeで共有GPUリソースを解放しない。
- `7f5b0b16aa089d931ff70af65b3bd5f9e194f60d`：scene.mjs から共通アトラスを渡す。独立材質ごとのアトラス複製を回避。
- 未検証：GPU実メモリ、実描画黒線、画質比較。GitHub Actionsの結果を確認する。

### 2026-12-24 固定材質シェーダーGLSL型修正
- `7dd68e8ed7559ef4e1585d170e44970d7a5ead30`：固定材質インデックスを `1` 等の整数リテラルで埋め込むと `float own=1;` がGLSL ESで型不整合になるため、`1.0` 等のfloatリテラルへ変更。
- 原因：JavaScriptテストはシェーダーコンパイルを保証しない。実WebGL描画で確認が必要。

### 2026-12-24 継ぎ目輪郭のギザギザ抑制
- ユーザー指摘：地形境界がノコギリ状。原因候補：12分割のシームに高周波 sin(t*19), sin(t*37) を使用し頂点間で尖りが出る。
- `5ae4538444f8e646f3c1ccdc1e457cb20f89f811`：低周波の連続曲線へ変更し32分割。オーバーレイの不透明部分のみジオメトリ化する方針を維持。
- 未確認：実描画で尖り・黒線・四角い境界が解消したか。GPU負荷は実機検証が必要。

### 2026-12-24 seam端部の段差輪郭を緩和
- `d0d0c885a7babc187bb232a77199c0ea3c6284a1`：`dev2-modules/objects/map-studio/compile.mjs` のseam到達幅を固定 `.28+broadCurve` から `.015+sin(pi*t)^2*(.38+broadCurve)` に変更。辺の両端で張り出しをほぼゼロに収束させ、中央に大きな曲線を残す。四方向交差部の段差状キャップを減らす狙い。
- 2D配置、登録マスタ、既存GLB、旧環境は変更なし。実描画比較・Actions・公開の確認は未完了。角の完全連続性は未保証。

### 2026-12-24 seam端点縮小後の回帰失敗とテスト追従
- `d0d0c885` のActions 7件中、REG04/05/07、isolated integration、preview bundleはsuccess。terrain regression `51554531445` と continent batch `51554531422` はfailure。
- terrain regressionは `Live registry placement compiler regression` ステップで失敗。既存テストは旧端点張り出し `.28` を期待しており、縮小後 `.015` と不整合。
- `7886a78ea3b85279f35a990f8ce4dc1532cc54a0` で `placement-compile.test.mjs` の端点期待値を新仕様に更新し、曲線サンプル間の許容差を `.08` に調整。大陸バッチの失敗原因は未確定。再実行結果、WebGL実描画、公開、Pixel級FPSは未確認。

### 2026-12-24 実機スクリーンショットを受けた境界曲線簡素化・道路直線化
- ユーザー提示のDEV2 r59画面で、草地・黄土色地面の境界が短周期の波として連続していること、石畳道路には自然曲線加工が不要なことを確認。
- `db09a97d`：`compile.mjs` の曲線を複数の高調波から `reach=.015+.24*sin(pi*t)^2` の単峰緩曲線に変更。
- `c714172c`：`terrain-blend.mjs` のGLSL境界式を同じ曲線に統一。
- `36f7f034`：`registry.json` の石畳マップチップに `seamBoundaryMode=straight` を登録。
- `417cc08b`：登録済み直線境界をseam生成対象から除外し、`straightBoundaryAssetIds` をコンパイル結果へ連携。
- `6bc4e1e4`：PBR描画側にも登録済み直線境界情報を連携。
- `1cc67124`：旧高調波前提のテストを単峰曲線に追従。
- 現時点ではWebGL実描画の再検証・Actions結果・統合・公開は未確認。曲線の反復感が消えるか、道端の描画に副作用がないかを優先確認する。


### 2026-12-24 境界曲線・道路直線化の回帰検証と公開確認
- 原因：単峰緩曲線への変更後、`placement-compile.test.mjs` が旧張り出し幅 `.3` を要求していたため花草地のseamテストが失敗（Run `51555758058`）。
- `2eab44995eb41af29dca2d823c4bffb5c97a29b6`：花草地seamの隣接セル張り出し判定を新曲線の仕様に合わせ `.2` へ更新。
- `1dac1efd9129ccbd730d6c72e5ce722fbb168de9`：`terrain-blend.mjs` の直線境界判定を道路自身に限定し、隣接する道路によって非道路地形の曲線境界まで無効化されることを防止。
- GitHub Actions確認：最新SHA `1dac1efd` でREG04/05/07、map preview bundle、isolated module integration、terrain regression（Run `51558422676`）、continent batch（Run `51558421264`、3ジョブ）がsuccess。terrain regressionはsoftware WebGL描画ステップを通過。
- 統合Run `51558421115` の`Import isolated module payloads` と`Request immediate DEV2 Pages publication` がsuccess。公開先 `yamadayoshitaka/hai-gin-rpg-dev2` のPublish DEV2 Run `51558888040` がsuccess。
- 未解決：Pixel実機で曲線の反復感・道の直線性・黒線・角の連続性・FPSを目視確認する。Actions成功は視覚品質の合格を意味しない。旧DEV/STAGE/PROD/OWは変更していない。

### 2026-12-24 2D自由配置のX/Z位置補正とDEV2公開
- 原因：自由配置の中心座標が2Dセル中央固定で、街道ガードレールを道路端へ微調整できなかった。標準エリンドル配置にはガードレール配置なし。`FIELD_GUARDRAIL_001` は共通オブジェクトマスタ登録済みだが候補・未承認。
- `53bc27b4906d534b0c7a6c1434ab9c0fb10af7f3`：`dev2-modules/objects/map-studio/compile.mjs` に自由配置 `offsetXM` / `offsetZM`（±20m）を追加。マップチップは従来位置を維持。
- `7d5427cb74302d5b445d19a5b0dab49222cff997`：`dev2-modules/objects/map-studio/index.html` にX/Z補正入力・保存・3D転送を追加。
- `35d653b58520777d64c37e03df4df711821090ef`：`dev2-modules/objects/map-studio/screen-object-master.json` に入力コントロールを登録。
- 検証：最新SHA `35d653b5` でREG04/05/07、terrain regression、isolated module integrationすべてsuccess。DEV2公開先のPublish DEV2 Run `51562132230` success。
- 未解決：2Dエディタで実際にガードレールを道路端へ配置する作業、実機3D描画・位置/回転/衝突確認。ガードレール候補モデルの品質承認と道路端自動追従は未実装。旧環境変更なし。

### 2026-12-24 街道外縁へのガードレール試験配置
- `28ca49b9fe6df3bd78ebedcd96255dc508a582a5`：`dev2-modules/objects/map-studio/erindor-layout.json` に、登録済み候補 `FIELD_GUARDRAIL_001` を石畳の直線区間（x=45、z=30〜37）へ8件追加。道路外縁に合わせX補正1.12m、回転90°、重ね順1。既存1200件は維持。
- 目的：斜めに道路から離れる柵ではなく、直線道路に平行な連続配置を2Dデータから3Dに反映する。固定描画コード追加なし。
- 注意：モデルは未承認候補。既存の端末保存済み2D配置が優先されるため、ローカル配置を保持した端末には標準配置の8件が自動反映されない場合がある。モデルの実際の向き・寸法・地面との接触、回帰テスト、公開結果は未確認。旧環境変更なし。

### 2026-12-24 ガードレール配置回帰と道路外縁補正
- `28ca49b9` に対するterrain regression Run `51562905296` は失敗。原因は `placement-compile.test.mjs` の既存1200件固定アサーション（実際1208件）。REG04/05/07は成功。
- `8ca18de4bb7e73661acc153099b5d281c0a89c07`：テストを既存1200地形＋登録ガードレール8件の合計1208件、モデル17種、回転90°検証へ更新。
- `a57ef36053ef864890497ba0ad028c79d6cc606b`：2Dエディタで選択中オブジェクトのX/Z補正値を表示。DEV2統合対象の画面ファイルを更新。
- `72d6b634ba79e9194ab4be0acaa6abed4b79776a`：道路が3セル幅であることを踏まえ、ガードレール8件のX補正を1.12mから3.15mへ変更。道路外縁へ寄せた配置データとする。
- 検証：`72d6b634` のREG04/05/07、terrain regressionは実行中。実機表示、モデル候補承認、統合・公開の最新版反映は未確認。既存端末ローカル保存データの優先に注意。

### 2026-12-24 ガードレール実画像判定に基づく外縁再修正
- 撮影Run `51566159800` は成功し、拡大・俯瞰画像を90日保持。視覚判定では柵が石畳道路から離れ、草地上に見えるため不合格。
- 原因確定：2D `erindor-layout.json` のz=30〜37で石畳はx=43,44,45、セル2m。右端は(45+1)*2=92m。ガードレールx=45の中心は(45+0.5)*2=91m。前回補正+3.15mは94.15m（道路端から2.15m外側）で誤り。
- `01e380568b57ea67a3cc7137ecb37beb3b663398`：8件のoffsetXMを1.12mに修正。中心92.12m、道路端から0.12m外側。道路幅を誤って二重加算した前回の判断を訂正。2Dオブジェクト配置起点を維持。
- 未解決：再撮影で柵の実寸・向き・接続・路面接触を確認。モデルは未承認候補。既存ユーザーローカル保存の2D配置は自動上書きしない。旧環境変更なし。

### 2026-12-24 ガードレール土台の道路干渉補正と撮影保持方針
- 撮影Run `51570644511` 成功。1280x900とズーム画像を追加取得。柵の連続性は確認、土台が道路端にかかる疑いが残る。
- 原因：共通オブジェクトマスタ `FIELD_GUARDRAIL_001` の奥行0.34mに対し、回転90°後のX方向半幅0.17m。前回中心92.12mでは道路端92.00mを0.05m侵食する計算。
- `8c9ca7c2f70dbfb8ba0c06fbb961aeef737da650`：2D標準配置の8件をoffsetXM=1.22mに変更し中心92.22m、内側端92.05m（道路端から0.05m外側）とした。モデル寸法はマスタ登録値による計算で、GLB実寸の画像検証は未完了。
- 撮影成果物の保持方針：新撮影成功と比較確認後、旧Actions Artifactsを順次削除して容量を節約。ゲーム画像・モデル・マスタは削除対象外。現行GitHub接続ツールにArtifacts削除操作がないため削除は未実施。旧画像は必要な比較が終わるまで保持。
- 未解決：修正後の撮影と実画像合否、GLB実寸・地面接触、公開反映。旧DEV/STAGE/PROD/OW変更なし。

### 2026-12-24 道路外縁とガードレール寸法の自動回帰検証
- `36acbc183942bb076e13b4594c19bfb766772441`：`dev2-modules/objects/map-studio/placement-compile.test.mjs` に標準2D配置8本と共通オブジェクトマスタの奥行寸法から道路外縁のクリアランスを算出するテストを追加。回転90°と、土台内側が道路端より4〜15cm外側であることを行ごとに確認。固定描画コード追加なし。
- 原因：以前の補正+3.15mは道路幅の誤算、+1.12mは土台半幅を見落としたため、座標だけの検証では位置ずれが再発し得た。
- 検証：コミット後のGitHub Actions実行結果は確認待ち。画像の視覚品質、GLB実寸と路面接触、写実的な道路・草地の境界処理は未解決。旧環境変更なし。

### 2026-12-24 石畳と草地の道路外縁PBR境界緩和
- 回帰Run `51571781600` success。共通マスタ寸法に基づくガードレール外縁クリアランス検証が通過。
- 原因：登録済み直線道路のPBR材質選択は境界で完全切替となり、石畳と草地の接合が不自然に硬く見える。道路形状は壊さず、材質だけ局所的に緩和する。
- `d2b7e2b75aab539cdcac2dd44e602d750de699c9`：`dev2-modules/objects/map-studio/terrain-blend.mjs` の共有登録PBRシェーダで、straightTerrain(own) の道路端に隣接する非道路登録材質のみ、幅0.08m・最大25%のalbedo/normal/roughness混合を追加。道路中央、道路同士の接続、地形形状・衝突・2D配置は不変。
- `415268a5a35b96a0be7296450a3eb8e788b0dc63`：`placement-compile.test.mjs` に混合範囲・対象の回帰アサーションを追加。PBRプログラムキーv17に更新。
- 未解決：GitHub Actionsの再実行結果、実描画の前後比較、草地の四角模様そのものの改善。GLB実寸、実機、公開反映も未確認。旧環境変更なし。

### 2026-12-24 道路外縁v17の実描画判定
- GitHub Actions `DEV2 terrain regression` Run `51572228887` 成功、撮影Artifact `17762329032`（`dev2-real-map-comparison`）を取得し `after-3d-desktop-zoom.png` と `after-3d-guardrail-crop.png` を目視確認。
- 判定：道路脇のガードレールは連続するが、石畳が白っぽく、草地に明るい斑点・四角い繰り返し感があり、山裾の材質境界も不自然。道路端8cmのPBR混合だけでは写実品質未合格。
- 実行メトリクス：afterロード1280ms、page errors 0、WebGL renderer 1。SwiftShader CPU計測rafFps約5.24で実機FPSの代替値にはしない。
- 次工程：共有PBRのテクスチャ反復・UVと境界形状を調査し、道路中央の材質・ガードレール接地を壊さずに修正。旧撮影は比較終了まで保持。旧環境変更なし。

### 2026-12-24 PBR地表UVの鏡写し反復を廃止
- 実画像Run `51572228887` で草地の明るい斑点と繰り返し模様を確認。原因候補は `terrain-blend.mjs` の `1.-abs(mod(terrainXZ/4.,2.)-1.)` による三角波UV折り返し。各周期でテクスチャが鏡像反転し、対称な模様が発生する。
- `31a2ae7d3c99e4ae4f4ab4fb92559f25f09b1d85`：共通登録PBRシェーダのUVを `fract(terrainXZ/4.)` に変更。4m周期の通常の繰り返しとし、鏡像反復を廃止。登録済みマップチップの材質アトラスと8cm道路外縁処理は維持。2D配置・当たり判定・地形形状・ガードレール不変。
- `29ba4a3b5b836c62fff540d16cd7d503046fcc7c`：鏡像UVが再導入されないことを検証するテストを追加。シェーダキーv18。
- 未解決：GitHub Actions回帰結果、実描画比較、テクスチャ画像自体の写真品質と周期継ぎ目。UVの通常繰り返しは素材側がシームレスでない場合に境界が出る可能性がある。旧環境変更なし。

### 2026-12-24 PBR UV v18回帰テスト失敗の原因確定と修正
- Run `51572929360` は失敗。terrainジョブの `Live registry placement compiler regression` で25件中24件成功・1件失敗。失敗は `placement-compile.test.mjs` の既存 `registered terrain PBR UV repeat mirrors tile edges...` が旧 `tilePhase=mod(...,2.)` / `1.-abs(...)` を要求していたこと。実描画工程はスキップされ撮影Artifactなし。
- `e60feb2254ffd539e3b5e14c1c3887fa31184005`：旧仕様に依存したテストを、`fract(terrainXZ/4.)` を要求し鏡写しUVを拒否する新仕様の回帰テストへ更新。新規追加テストと矛盾しないよう整理。描画コードや2D配置は変更なし。
- 未解決：修正後Actions完走・実画像比較、草地素材のシームレス性と写真品質、公開反映。旧環境変更なし。

### 2026-12-24 UV v18実画像比較・判定
- 修正後の地形回帰 Run `51573191202` 成功。撮影Artifact `17763386266` を取得し、`after-3d-desktop-zoom.png` をRun `51572228887` の同名画像と目視比較。
- 実画像では草地の黄色い斑点と不自然な反復感が残存し、石畳の白っぽさ・山裾の不自然な境界も未改善。UVの鏡像反復廃止だけでは品質不合格。画像差分平均RGB絶対差約3.28/255、変化画素約52.3%（視点・レンダリング揺らぎを含むため品質改善指標ではない）。
- metrics.json：afterのpage errors 0、renderer 1、ロード1588ms。SwiftShaderのrafFps約3.47は実機性能の指標としない。
- 次工程：登録済み草地/道路/山裾のPBR素材自体、色調・模様・素材境界と地形の接合を個別検証。既存2D配置とマスタ一元管理を維持。旧撮影は比較のため保持。旧環境変更なし。

### 2026-12-24 草地・石畳PBR素材の登録経路調査
- `dev2-modules/objects/map-studio/terrain-blend.mjs` は実行時に `materials` Mapの登録済みmap/normalMap/roughnessMapを共有アトラスへ描画する。UVのみの変更で元画像の色・模様は変わらない。
- `dev2-modules/objects/map-studio/terrain-textures.mjs` に旧手続き生成（パレット・周期ノイズ・点描）が残存する。ただし、このファイルが現在の3D描画経路で使用されているかは未確定。使用状況を調べるまでは削除・置換しない。
- `map-tiles/photo-candidates/grass/candidate.json` はambientCG Grass001のbasecolor/normal/roughness/heightを列挙、`approved:false`。`cobblestone/candidate.json` はPavingStones036で同じく`approved:false`。候補を無断で本登録しない。
- `map-tiles/tile-registry.json` はretired・空配列、`map-tiles/generated-glb/manifest.json` もcleared・空配列。これらを登録元として復活させない。
- 次工程：現在の`objects/registry.json`から実際に3Dへ渡る素材参照を追跡し、承認済み資産のみを対象に写真品質と色調を改善する。旧環境変更なし。

### 2026-12-24 現行3D地形のPBR素材参照経路確定
- `objects/registry.json` に `MAP_TILE_SEAMLESS_GRASS` は `status:registered`, `approved:true` として存在し、`surface.repoPath=dev2-modules/objects/map-tiles/glb/grass.glb`、`texture.repoPath=dev2-modules/objects/map-tiles/generated/grass.webp` を参照する。候補 `photo-candidates/grass/candidate.json`（approved:false）とは別資産。
- `map-studio/scene.mjs` はGLTFLoaderで登録GLBをロードし、各メッシュの最初のテクスチャ付き材質を複製して `landMaterials` に渡し、`terrainBlendMaterial(compiled,landMaterials)` により地表の共通アトラスに統合して描画する。すなわち現行3D草地の色・模様は登録GLB内材質/テクスチャが実源流であり、単に `terrain-textures.mjs` を直しても改善が保証されない。
- `terrain-candidate-loader.mjs` は別の任意候補ローダーで `manifest.tiles` の `approved===true` だけを扱う。現行登録GLBを無視して未承認のambientCG候補を自動採用しない。
- 次工程：承認済みGLBの内包PBR材質の色・normal・roughnessを検査し、必要なら共通生成バッチを通して承認済み資産を更新。素材そのものの品質改善は未実施。旧環境変更なし。

### 2026-12-24 登録済み16マップチップの材質ソース照合
- 共通 `objects/registry.json` の承認済み登録マップチップ16種を照合。草地 `MAP_TILE_SEAMLESS_GRASS` は `materialSource:Grass001`、石畳 `MAP_TILE_SEAMLESS_COBBLESTONE` は `PavingStones036`、岩 `MAP_TILE_SEAMLESS_ROCK` と崖 `MAP_TILE_SEAMLESS_CLIFF` は `Rock030`。各登録行は `surface.repoPath` にGLB、`texture.repoPath` に生成済みwebpを持つ。
- `map-tiles/build_photo_glb.py` は登録マスタの寸法を読み、写真PBRのbasecolor/normal/roughnessをGLBへ格納するが、出力は `/tmp/dev2-photo-pbr/<tile>/candidate.glb` の候補であり既存承認GLBの自動更新ではない。`import_photo_pbr.py` も候補生成のみで承認マスタ変更なし。
- 現時点では登録済みGLBのバイナリ内部に埋め込まれた色画像・法線・粗さの実データを未検査。画像品質劣化の原因を素材自体と断定しない。次工程は登録済みGLBを展開してPBRマップを検査し、実描画と対照する。未承認候補の採用・旧環境変更なし。

### 2026-12-24 登録済みGLB内包PBRの読取専用監査ツール
- `811c9d2f22ee01b1a0e5db4f21c05386f80e5e12`：`dev2-modules/objects/map-tiles/inspect_registered_glb.py` を追加。共通 `objects/registry.json` のactiveかつapprovedなマップチップのみを対象に、登録済みGLBのJSON/BINチャンク、埋込画像の形式・SHA256・サイズ、材質のbaseColor/normal/metallicRoughness参照を読取専用で検査する。失敗時は非ゼロ終了し、JSONレポート出力可能。
- 実行例：`python dev2-modules/objects/map-tiles/inspect_registered_glb.py --output /tmp/dev2-pbr-audit.json`。既存登録GLB、2D配置、承認状態、旧環境は変更しない。
- 未解決：監査スクリプトの実行・結果確認、画像画素の色調・反復・シームレス性の評価、実描画比較、Actions統合・DEV2公開。追加コミットは公開完了を意味しない。

### 2026-12-24 登録GLB内包PBR監査の地形CI接続
- `d17b064b2e1c21564b5afe0aef50bf88ce01817b`：`.github/workflows/dev2-terrain-regression.yml` に読取専用 `inspect_registered_glb.py` 実行ステップを追加。監査JSONを7日保持の `dev2-registered-pbr-audit` Artifactに出力する。既存のWebGL実描画比較と回帰テストは維持。
- 確認時、コミットSHA指定のpush Actions一覧にはまだRunが返っておらず、監査の成功・登録GLBの中身・画質改善は未確認。監査ツール追加のみで素材を更新していない。次はRunの成否とJSONを確認して登録GLBの材質欠損・参照異常を判定する。

### 2026-12-24 GLB材質監査の診断拡張
- Run `51575600820` の監査・GLB形状UV・2D配置・地形単体テストの各ステップ成功を確認。実描画比較は確認時点で進行中。監査JSON Artifact `17763113304` 保存済み。監査結果の詳細数値・スクリーンショット画質判定は未確認。
- `36f78d240242e2eeb621ee5ccedd2e603e7aa3e5`：`inspect_registered_glb.py` に、GLB内材質のbaseColor/normal/metallicRoughness欠損、参照範囲、埋込画像形式、roughnessFactorの警告を追加。欠損は診断warningsとして記録し、既存承認・登録資産を自動変更しない。範囲外参照は不正GLBとしてエラー。
- 未解決：新コミットに対するActions再実行結果、監査JSONのwarningsの精査、草地斑点・石畳・岩の実描画改善と比較承認。

### 2026-12-24 PBR地形テクスチャの周期反復緩和
- 診断強化後のDEV2 terrain regression Run `51575936261` は success。Artifact `17762868387` (登録PBR監査JSON)、`17762724754` (実描画比較) を確認。ただし画像の目視判定は未実施。
- `51e776ee2d395e81c2e068394c5c261e68bdd5bd`：`dev2-modules/objects/map-studio/terrain-blend.mjs` の4m周期PBR atlas UVに、ワールド座標で連続する低振幅正弦ゆがみを追加。固定4mグリッドの直線的反復を緩和する試験改修。カラー・法線・粗さに共通座標を使用し、登録マスタ/2D配置/当たり判定は不変。shader program cache keyをv19に変更。
- 未解決：新コミットに対するActions回帰、3D撮影前後比較、草地斑点・石畳色・岩の見た目評価、スマホ性能確認。現時点では画質合格・公開反映を宣言しない。

### 2026-12-24 連続UV改修後の回帰テスト修正
- DEV2 terrain regression Run `51576259962` は failure。job `159406902442` のログで `Live registry placement compiler regression` が旧UV文字列 `vec2 repeatUV=fract(terrainXZ/4.)` を要求して失敗（25件中22成功・3失敗）。後続の実描画撮影未実行のため比較Artifactなし。既存UV仕様変更と静的テストの不整合が原因。
- `1ceed98caa0ab596b3f4a6444c5fe12df4dbc31f`：`dev2-modules/objects/map-studio/placement-compile.test.mjs` の旧UV断言を連続world-space warpと4m周期サンプリングの併用に更新。ミラー帯の再発禁止とatlas safeUVの検査は維持。
- 未解決：修正後のActions成否、残り2件のテスト失敗原因（ログ未分類）、3D撮影と目視画質判定、公開反映。テストを通すための描画品質後退は行わない。

### 2026-12-24 UVテストの重複旧仕様を追加修正
- Run `51576486868` failure、job `159407656761`。ログの `registered terrain PBR UV repeats without mirrored bands` が旧 `fract(terrainXZ/4.)` を要求して失敗。前回更新した末尾のテストとは別に、同一ファイル前半にも重複した旧断言が残っていた。
- `ac177a2011b72644c7e3b6fa3000bb6adbaa267d`：`dev2-modules/objects/map-studio/placement-compile.test.mjs` 前半の旧断言を `fract((terrainXZ+warp)/4.)` に更新。描画実装・承認済み登録・2D配置は不変。
- 未解決：再回帰の完了、実描画比較と目視品質判定。旧テスト断言の残存を検出すること。

### 2026-12-24 四方向境界テストの旧シェーダー版数修正
- DEV2 terrain regression Run `51577589648` は failure。Live registry placement compiler regression 25件中24成功・1失敗。`four-way PBR junction prioritizes registered overlay from all four directions` が旧 `dev2-registered-pbr-v18-periodic-uv-` cache keyを要求。実装v19との不整合であり境界優先処理そのものの失敗ではない。
- `d8b9b8ff0b770947dc999093f0835527394f6fed`：`placement-compile.test.mjs` のcache key断言を `dev2-registered-pbr-v19-continuous-warp-` に更新。四方向の登録優先順位検査は維持。描画/マスタ/2D配置は不変。
- 未解決：修正後の全回帰、実描画撮影・画像比較・品質判定、統合公開状況。

### 2026-12-24 実描画画像の初回目視評価
- 成功済みRun `51575936261` のArtifact `17762724754`（`dev2-real-map-comparison`）を実際に取得・展開。`after-3d-desktop-scene.png` (1280x713)、`after-3d-desktop-zoom.png`、`after-3d-scene-detail.png` を目視確認。画像はv19連続UV変形以前の状態。
- 判定：画質不合格。草地に大きな黄色い円形斑点が多数、岩山と草地の境界に明るい帯、石畳街道の白飛び気味の色、遠景の平坦さが残る。画像上の異常を確認したが根本原因（GLB原画像、シェーダー境界、2D配置）は未確定。
- Artifact metrics.json：SwiftShader CPUモバイルビューポートのafter rafFps約6.04、loadMs 1207、errorsなし。実機PixelのFPSではなく品質合格根拠にしない。
- v19改修後Run `51577743759` は記録時点で実行中、監査Artifact `17764826402` は取得可能。次にv19画像を同一視点で比較し、黄色い斑点と境界の改善を定量・目視評価する。撮影済み旧画像の削除は新画像確認後に限る。

### 2026-12-24 v19連続UVの実描画比較・不合格
- DEV2 terrain regression Run `51577743759` は success。Artifact `17764757905`（`dev2-real-map-comparison`）をダウンロードし、`after-3d-desktop-scene.png` と `after-3d-desktop-zoom.png` を目視確認。
- v19画像でも草地の黄色い斑点、岩山の裾の明るい帯、街道の白さが残存。画質判定は不合格。前回取得した画像と同寸法(1280x713)でピクセル差を比較すると平均絶対RGB差約0.0063/255、20階調超の差がある画素比率約0.0095%。草地中央領域は差0。連続UV改修が見た目に反映されていない可能性が高く、レンダリング経路・シェーダー適用/キャッシュ・撮影版の検証が必要。見た目の改善は主張しない。
- v19 metrics.json のafterはCPU SwiftShader `rafFps` 約5.15、`loadMs` 1131、errorsなし。実機性能ではない。
- 次工程：撮影画面が対象シェーダーを使うか実行時に検証し、原PBRの黄斑点と岩裾のマスタ配置/材質境界を切り分ける。旧スクリーンショットは新旧比較の根拠として保持。

### 2026-12-24 v19の実描画経路調査
- `scene.mjs` の登録GLB `original.clone()` を `terrainMaterialCache` に収集し、`terrainBlendMaterial(compiled,landMaterials)` を生成して `surfaceRole==='ground'` のmeshに差し替える処理をコード確認。`surfaceRole==='seam'` も固定ID atlasに差し替える。したがって実装上はv19が地形に適用される経路が存在する。
- `terrain-blend.mjs` のvertex shaderは `terrainXZ=position.xz`、fragmentの`terrainUV`が `fract((terrainXZ+warp)/4.)`。頂点座標が世界空間であるか、GPUで実際にv19シェーダーがコンパイルされたか、画像撮影が同じ視点かは未検証。前回の画像差が微小な理由をこの時点で断定しない。
- `map-render-regression.mjs` はSwiftShaderで2D/3Dを撮影する。次工程はレンダリング時に地形シェーダーの適用を計測・記録し、比較画像と整合させる。承認済み資産/2D配置は変更していない。

### 2026-12-24 実描画GPUシェーダー適用の回帰計測追加
- 変更：`0a0275cf5dd585435f3dbe0ffcba697a2a60b4b8` (`terrain-blend.mjs`)でonBeforeCompile時のv19 warp/atlas/indexのGLSL有無を材質userDataへ記録。`7ffc6c31451d24821aabdf0c7aa335641acff49b` (`scene.mjs`)で登録地表メッシュ数・共通atlas材質適用数・コンパイル記録を読み取り専用関数で公開。`27d5ba9098687b19ddf588c850ee86cacc8c252e` (`map-render-regression.mjs`)で実描画後に検査・metrics.jsonへ保存し、欠落をCI failureにする。
- 目的：v19の見た目がほぼ変わらない原因を、シェーダー未適用とPBR素材の視覚特性に切り分ける。2D配置・共通マスタ・登録GLBは不変。
- 検証・公開：本記録時点では新しいActions結果未確認。GPU描画の成否、画質改善、公開反映は未確認。未解決：画像の黄斑点・岩裾帯・街道の白さ。

### 2026-12-24 実行時診断でPBR Atlas未適用を確定
- Run `51578497575` のArtifact `17764778854` を取得し `metrics.json` を解析。`after.terrainShader`: `groundMeshes=49`, `blendedGroundMeshes=0`, `compiled=null`, `cacheKey=null`。CIのassert `registered ground did not receive PBR atlas` で失敗。従ってv19 UV warpは地表に適用されておらず、前回までの微小画像差の主因が共通材質未生成であると確認。
- `terrainBlendMaterial` は材質ID数、atlas格子4x4制限、walkCellsの未登録ID/グリッド寸法でnullを返す。現時点でどの条件に該当するか未確定。
- `856c987b80932e19851b98475bdf42d60244238e`：`scene.mjs` 実行時診断に `materialCount`, `registeredMaterialIds`, `walkCellCount`, `gridCellCount`, `missingWalkCellIds`, `atlasGridSide` を追加。次の実描画Artifactで原因条件を特定する。描画/2D配置/オブジェクト登録は未変更。
- 未解決：Atlas生成阻害条件の修正、CI全成功、画質の再撮影比較、公開反映。

### 2026-12-24 PBR Atlas生成拒否理由の可視化
- `1bc1cf810eabe9394a4e6e9426384b1847492950`：`dev2-modules/objects/map-studio/scene.mjs` でAtlas生成拒否の条件（登録材質不足、4x4容量超過、walkCellsグリッド不一致、未ロード材質ID、cellSize異常）を列挙し、描画エラーと実行時診断 `atlasRejectionReasons` / `atlasMissingIds` に出力する。
- 原因：直前の実描画でgroundMeshes=49に対してblendedGroundMeshes=0、Atlasがnullだったが、どの拒否条件か未確定だった。承認済みGLB・2D配置・共通マスタ・旧環境は変更なし。
- 検証：GitHubへの変更コミット成功。Actions回帰・実描画・統合公開は未確認。次は新しいmetrics.jsonで拒否理由を確定し、対象条件のみ修正する。品質改善・Atlas適用成功を現段階で宣言しない。

### 2026-12-24 水系セルによる地表PBR Atlas生成拒否の原因確定と修正
- 原因確定：Actions run `51579148622` の実描画診断で地表49メッシュ、登録地表材質13種、walkCells=6912、Atlas上限4x4以内。唯一の拒否理由 `walk_cell_material_not_loaded` は `MAP_TILE_SEAMLESS_SHALLOWS`、`MAP_TILE_SEAMLESS_RIVER`、`MAP_TILE_SEAMLESS_WATERFALL` の水系3種。水系は独立描画であり地表Atlasに混入させない。
- `55397a288df9d423485fa9c01655cd369b4c3dac`：`terrain-blend.mjs` で `shape==='water'` のセルのみ地表Atlasの登録材質存在検査から除外。水系indexは0のまま、地表へ無関係な材質を代用せず、通常地表の未登録IDは引き続き拒否する。
- `396e2b6ee211534587dd9aaf6146e8e8ef18a775`：`scene.mjs` 診断も同じ水系除外規則に統一。
- 検証：コードコミット成功。run `51579591001` がキュー投入されたことを確認。地表49/49のAtlas適用・シェーダコンパイル・画質・統合公開の成否は実行結果待ち。旧DEV/STAGE/PROD/OW変更なし。

### 2026-12-24 水系除外後のPBR Atlas回帰成功
- GitHub Actions `DEV2 terrain regression` run `51579591001`、commit `396e2b6e`、conclusion=success。地表49/49メッシュに共通PBR Atlas適用、シェーダ `v19-continuous-warp` の hasWarp/hasAtlas/hasTerrainIndex=true、拒否理由・地表未登録ID=[]、実行時errors=[]。
- 水系の浅瀬・川・滝は独立描画のため地表Atlas対象外。全16種を無理に地表Atlasへ登録することはしない。
- SwiftShader CPU測定：after loadMs=1999、rafFps≈1.79（before≈7.81）。実機FPSではなく性能回帰の懸念あり。次工程は実描画画像の目視比較とAndroid実機性能・Atlas解像度/描画負荷の検証。画質と実機性能の合格は未宣言。
- 同commitの DEV2 isolated module integration / map preview bundle / REG04/05/07 Actionsは成功。DEV2公開表示と画像目視比較は未確認。

### 2026-12-24 フィールド全資産の実写級品質拡張（要求確定・実装計画）
- 対象は既存16種の地表マップチップに限定しない。地表：草原、森林床、土、泥、砂、岩、崖、石畳、雪、氷、荒地、花畑、溶岩、水際、川、滝。地形造形：丘、山、尾根、谷、斜面、段差、湖岸、河床、海岸、洞穴入口（既存洞窟本体削除方針は維持）。植生：広葉樹、針葉樹、枯木、若木、低木、草、花、蔓、苔、倒木、切り株。自然小物：巨岩、礫、石、流木、落葉、枝、土塊。人工物：街道、橋、ガードレール、柵、門、階段、石壁、街灯、井戸、看板、建物外装。
- 上記は制作対象カタログであり、現時点の登録済み・完成済み資産を意味しない。個々の資産の存在と承認状態は共通オブジェクトマスタを唯一の真実とし、未登録IDや未承認GLBを2Dパレット/3Dビューアへ自動表示しない。固定IDによる新規資産の偽装は禁止。
- 各オブジェクトの品質ゲート：参照画像と複数方向の形状確認、写真系商用利用可能PBR（baseColor/normal/roughness/AO必要時）、自然なシルエットと境界、縮尺/当たり判定、LOD、スマホ描画負荷、昼夜/雨雪、実描画比較。生成→候補→個別3D検証→承認→オブジェクト一覧→2D配置→3D再構成→回帰撮影の一方向フロー。
- 植生は高密度の見た目を保ちつつ遠距離LOD・インスタンシング・透過過描画の抑制を優先。街道は損傷がない限り直線を維持し、境界の自然曲線は必要箇所の重ね合わせチップのみで実現。水は地表PBR Atlasと分離し流水/水際のアッシーとして管理。
- 実施順：①現行登録マスタの資産棚卸しと分類 ②代表地表・樹木・岩石・街道の実写級候補生成 ③個別3D品質審査と承認登録 ④2D配置・3D再構成 ⑤実描画比較・性能回帰 ⑥残カテゴリを同じバッチで拡張。既存のPBR Atlas49/49回帰成功を維持する。
- この追記は要求と受入条件の設計反映であり、新規GLB生成・承認登録・公開・実機検証は未実施。開発はdev2-objects限定、旧DEV/STAGE/PROD/OW変更禁止。

### 2026-12-24 工程2：共通オブジェクトマスタ全件棚卸し
- `dev2-modules/objects/registry.json`（blob `cc715dbdecf5357a603962bf5726466818fbf4c5`）の全34件を取得し、`docs/design/DEV2-FIELD-ASSET-INVENTORY.md` にID・名称・分類・状態を列挙。コミット `770da2c7f7d0c0411a1d4eaf6e4680b5af79e9d9`。
- 登録済16件（地表・水系のみ）、候補18件（写真PBR地表11、建造物2、人物2、家具2、マップASSY1）。独立樹木・低木・草花・独立岩は共通マスタ登録0件。写真PBR候補と登録済16地表は別物。
- 分類UI定義 `dev2-modules/objects/map-studio/placement-catalog.json` は分類のみ保持し、資産一覧の独立複製ではない。退役 `map-tiles/tile-registry.json` は復活させない。
- 工程2の棚卸し・分類監査完了。マスタ実データの勝手な承認/削除/追加なし。次は工程3で樹木・岩石・草原・街道の実写級候補制作と品質検証。旧環境変更なし。

### 2026-12-24 工程3：自然物3D候補の隔離生成バッチ開始
- `dev2-modules/objects/unified/engine/build_field_candidates.py`：広葉樹・針葉樹・低木・巨岩・倒木の5種をPython標準ライブラリで隔離GLB候補として生成。`2c1fb1d5` 初版、`dd3e91d9` GLB BINチャンク・パディング修正。
- `.github/workflows/dev2-field-prop-candidates.yml`：GLBヘッダ・JSON/BIN構造・5件未承認manifestを検証し、7日保持のActions artifactへ保存。commit `88936a97935938b9a2ffc6ce738b60c75dfc5a47`、run `51580671434` キュー投入確認。
- 品質：形状のみのプロトタイプ。写真PBR、自然な高精度形状、LOD、衝突、実描画品質、スマホ性能は未合格。実写級完成と誤認しない。共通オブジェクトマスタには未登録、2D/3D公開への自動追加なし。既存地表・旧環境は不変更。
- 次はCI生成の合否・GLBプレビュー確認、写真PBR材質と個別品質検証を経て候補を承認可能にする。

### 2026-12-24 工程3：自然物GLB生成バッチCI検証成功
- Actions run `51580671434` / job `159421640436` conclusion=success。5件の隔離GLB候補生成、合計570三角形、approved=0。GLBヘッダ・JSON/BINチャンク検証PASS、artifact `dev2-unapproved-field-prototypes` アップロード成功。
- 5種類：広葉樹、針葉樹、低木、巨岩、倒木。現在は低ポリ形状試作であり、写真PBR/樹皮葉材質/自然な輪郭/LOD/衝突/実描画品質の検証は未完了。工程3は部分完了、実写級化は未達。
- 次：商用利用可能な写真PBR素材の入手・ライセンス/ハッシュ記録、3D造形改修、候補プレビュー比較、品質検査。マスタ承認・2D配置・DEV2公開は未実施。

### 2026-12-24 工程3：自然物GLB頂点法線・照明対応
- `52e98ea484a808cc70bf62b85e02fb84240610ec`：隔離GLB生成器で三角形の面法線を面積加重累積し、頂点法線を正規化して `NORMAL` accessor を追加。各primitiveへ接続。既存候補5種、未承認・非公開を維持。
- `17af04d149cf9dd7d511307a81fbdb87cb06a481`：Actionsで全primitiveのNORMAL属性とPOSITION/NORMAL頂点数一致を検証する回帰条件を追加。新run `51580944103` 起動待ち、旧run `51580671434` は法線追加前の成功であるため新変更の合格証拠にはしない。
- 法線追加は光学品質の基盤に限り、実写級PBR・造形・LOD・実描画目視は未完了。次にActions結果を確認し、写真PBRと高精細形状へ進む。旧環境・共通マスタ不変更。

### 2026-12-24 工程3：写真PBRテクスチャ取込口とUV追加
- run `51580944103` / job `159422557185` success：法線付き5候補GLBの生成・構造検証合格。
- `b49d3d3d33a739496d4fa260c45f6dab3cef022b`：候補生成バッチにオプション `--texture-root` / `--texture-manifest` を追加。写真baseColor画像のファイルパスを作業領域内に限定し、SHA256一致、MIME種別、CC0-1.0/CC-BY-4.0ライセンスとsourceUrlの申告を要求し、GLBへ埋込。入力未指定時は従来の試作生成。
- `cb5e222756c3b28a25193f4c2206dfd9c2c258c3`：頂点UV (`TEXCOORD_0`) を追加。これは暫定平面投影で、実写級の樹皮/葉のUV展開とは異なる。
- `e2a31abe6a913d149f4be4749d899800e448fe65`：CIにUV属性検証追加。run `51581097796` 起動確認、結果待ち。
- 実素材の取得・取込、法線/粗さ画像、樹木の高精細造形、目視品質、LOD、承認登録は未実施。ライセンス宣言のみで真正性が保証されるわけではないため素材出典を別途照合する。旧環境と共通マスタ変更なし。

### 2026-12-24 工程3：写真テクスチャ取込の契約テスト追加
- run `51581097796` conclusion=success：5候補のGLB UV属性付き生成・構造検証が成功。
- `qa/dev2-field-texture-import.test.py` (`03b9d7ac`, 修正 `af31d98d`)：テスト用1px PNGをローカル生成し、5候補へのbaseColor埋込、GLB画像参照、UV、SHA256不一致拒否、パス逸脱拒否を検査。テスト画像は写真素材ではなく、実写級品質を意味しない。
- `.github/workflows/dev2-field-prop-candidates.yml` (`b5e36bf65992db9bda43fbae109fb96b45f2d4e6`)：上記テストを候補GLB CIへ追加。run `51581269102` 起動、結果待ち。
- 未解決：実際の商用利用可能な樹皮・葉・岩の写真素材取込、法線/粗さマップ、樹木造形精密化、LOD、3D描画の視覚検証、共通マスタへの承認登録。旧環境・登録済資産変更なし。

### 2026-12-24 工程3：法線・金属粗さPBR画像の任意埋込
- run `51581269102` conclusion=success：PNG baseColor埋込、SHA256不一致拒否、パス逸脱拒否、GLB構造検証合格。
- `6606f411` → `63917a2e`：`build_field_candidates.py` のテクスチャ取込をbaseColor、normal、metallicRoughnessの3種類へ拡張。全画像でSHA256検証とGLB埋込。glTF 2.0仕様に合わせ、roughnessはGチャンネル、metallicはBチャンネルを含む**パック済みmetallicRoughness画像**を要求。単なるグレースケールroughness画像を誤って使わない。
- `be8c12784af21b554adfd569160701509a748a35`：オフライン回帰テストを3テクスチャ参照の検証へ拡張。run `51581458792` 起動、結果待ち。
- 注意：テストは人工的な1px画像による契約テストであり、写真素材の入手、素材ライセンス実証、実写級造形、LOD、実描画の合格ではない。実際の素材の法線方向・チャンネル内容検証は今後の課題。マスタ未登録、旧環境不変更。

### 2026-12-24 工程3：自然物候補の距離別LOD 3段階
- run `51581458792` conclusion=success：baseColor/normal/packed metallicRoughness画像の埋込テスト成功（人工テスト画像）。
- `14e14071c132657b929259854e5016cdb9761bb7`：広葉樹・針葉樹・低木・巨岩・倒木の5種にnear/mid/farの3段階GLBを隔離生成し、manifestに各段階のファイル名と三角形数を出力。未承認のまま、共通マスタ・2Dマップには自動登録しない。
- `b01b555b73517cf536ba62d527d6964c41094b73`：15個のGLB構造、法線/UV、LOD三角形数単調減少をCI検証。run `51581594334` 起動、結果待ち。
- LODは形状削減のみで、実行時距離切替・インスタンシング・スマホ実測・自然な樹形・写真PBR実素材の適用は未完了。既存公開画面や旧環境は不変更。

### 2026-12-24 工程3：15候補のワイヤーフレーム一覧をActions成果物に追加
- run `51581594334` conclusion=success：5種×near/mid/farの15 GLB構造とLOD三角形数の検証合格。
- `qa/render_field_lod_contact_sheet.py` (`52062d3b`)：生成済GLBからPOSITIONとindicesを直接読み、15パネルの正投影SVGワイヤーフレーム一覧を生成する診断処理を追加。Python標準ライブラリのみ。GLBの形状比較用であり、PBR描画・写真品質の評価画像ではない。
- `.github/workflows/dev2-field-prop-candidates.yml` (`d7a28361`)：一覧を`dev2-unapproved-field-prototypes` artifactに同梱。run `51581759584` 起動、結果待ち。
- 残：ワイヤーフレーム生成合格確認、実素材PBR取り込み、実描画スクリーンショット、造形精密化、スマホ性能、共通マスタ承認・公開。旧環境・登録済資産不変更。

### 2026-12-24 工程3：ワイヤーフレーム確認と写真色補正
- run `51581759584` conclusion=success：15モデルGLBのワイヤーフレームSVGをActions artifactへ生成・アップロードする処理が成功。写真PBR実描画ではなく、形状の診断用。
- `99f416895c8f5b9714cd3a388b8361de3499d160`：写真baseColorを埋め込む際、既定の暗い単色baseColorFactorとの乗算を回避するため `[1,1,1,1]` に変更。写真色の暗化を防止。
- `ced436564fc1f7eb28cc2c6000f806730cbc368b`：baseColorFactorの回帰アサーションを追加。新runの検証結果待ち。
- 未解決：実際の写真PBR素材の取得・適用、モデル精細化、テクスチャUVの適正展開、実写レンダリング画像とスマホ実測。マスタ未登録、DEV2公開未実施、旧環境不変更。

### 2026-12-24 工程3：候補品質ゲートと素材出典のmanifest明示
- `d099686aa08f9730f2c8d8abfc5d865390e4fd16`：自然物15 LOD候補のmanifestにtextureProvenance（素材を入力した場合の申告license/sourceUrl/materials）とqualityGatesを追加。未入力時はnull。写真PBR検証、形状目視、衝突、実行時LOD、実機性能、公開許可はいずれもfalseで、試作を完成品と誤認させない。
- `dd6cfe6668a2727eb17630963e440ca2340af6d9`：候補CIでregistryMutation=false、publishEligible=false、品質ゲート全false、実素材なしの出典nullを検査。
- 共通registryと2D配置は変更しない。出典は自己申告の保存であり真正性を実証するものではない。Actions実行結果、実素材導入、目視検証、承認、DEV2公開は未確認。次はCI成否を確認し、商用利用可能な実素材と造形品質を進める。

### 2026-12-24 工程3：素材出典保持の契約回帰
- `dd6cfe66` の候補品質ゲートCIは Actions run `51582305127` success を確認。
- `e7229c56e4630d442de988d198d3d29a67c0b9f2`：`qa/dev2-field-texture-import.test.py` に、写真PBR取込時のmanifest出典情報保持、registryMutation=false、品質ゲート全falseの契約検査を追加。テスト素材は人工PNGで実写品質を証明しない。
- 新規テスト変更のActions結果は未確認。実素材取得・造形改良・実描画比較・スマホ実測・承認登録は未実施。旧環境と共通マスタ変更なし。

### 2026-12-24 工程3：LOD候補の幾何構造ゲート追加
- `484b6bc447f039b10f99f21e77f3f34006893999`：`dev2-field-prop-candidates.yml` の15 GLB検証に、POSITION数>0、3軸のAABB非ゼロ幅、異常な座標絶対値1000以上の拒否、各primitiveの三角形index数が正かつ3の倍数であることを追加。既存法線・UV・LOD単調減少の検査を維持。
- これは形状破損の簡易ゲートであり自然なシルエット、非退化三角形、写真PBR、実描画合格を証明しない。Actionsの新変更結果待ち。候補は未承認、共通マスタと2D配置は不変更。旧環境不変更。

### 2026-12-24 工程3：樹木・低木の樹冠シルエット試作改善
- run `51582571681` conclusion=success：GLB幾何構造ゲート合格。
- `33fd9976ade9e8391289773181c93ada3c262038`：`build_field_candidates.py` のcrownにXZオフセットを追加。広葉樹はnearで4房、midで2房、farで1房、低木はnearで3房、midで2房、farで1房とし、単一球状のシルエットを軽減。LOD削減を維持する意図の未承認候補改修。
- 未検証：変更後Actions結果、実描画の自然さ、実写写真PBR、樹冠の枝葉造形、モバイル性能。共通registry・2D配置・旧環境は変更なし。

### 2026-12-24 工程3：巨岩の球形試作を非対称岩石形状に置換
- run `51582755506` conclusion=success：前回の樹冠形状変更後、隔離候補生成・構造テスト合格。REG04/05/07も同コミットで成功。他のパイプラインは確認時実行中。
- `4c54122df424d0d27e4d24050bfbd1768a3facf6`：`build_field_candidates.py` の巨岩モデルを球状crownから、三角関数による決定論的なXZ半径変動・高さ微差を持つ閉じたリングメッシュに置換。near/mid/farでリング5/4/3、周方向20/12/6とし、遠距離で三角形数削減。
- 実写真PBR素材・法線マップ・自然な割れ目・実描画・モバイル実測は未実施。変更後Actions結果待ち。未承認候補のみ、registry・2D・旧環境不変更。

### 2026-12-24 工程3：倒木のテーパー・曲がり・LOD形状
- run `51582960087` conclusion=success：巨岩非対称化後の自然物候補15 GLB生成・構造検証成功。REG04/05/07、four-domain検証も成功。full engineは確認時pending。
- `e27efa6666b3c1999d8817206949c47fd3a936ca`：`build_field_candidates.py` の倒木を単純円筒から長手方向に細くなる節分割幹へ置換。高さ・左右の微小な曲がりと両端キャップを追加。near/mid/farで6/4/2節、16/10/6側面分割。単純な円筒より自然なシルエットを狙う試作。
- 未解決：新変更のActions合否、実描画・写真PBR・年輪や樹皮ディテール・スマホ実測。未承認候補のみ変更。registry、2D、旧環境は不変更。

### 2026-12-24 工程3：針葉樹の枝輪郭とLOD試作改修
- `ffc9ed7155e6175fbff6466210290c09d4fab0ed`：`build_field_candidates.py` の針葉樹について、従来の4段同心球状樹冠を6段の半径漸減する枝輪に変更。near6段、mid3段、far2段、near/midには決定論的な微小XZオフセットを付け、左右完全対称を軽減。near/mid/farの三角形数削減を維持する意図。
- 倒木改修run `51583207108` は確認時in_progress、REG05/07はsuccess。他ワークフロー結果待ち。針葉樹改修後のActionsは未確認。
- 5種類の候補形状は一通り変更したが、自然な枝葉・写真PBR・実描画品質・モバイル実測は未達。共通registry、2D配置、旧環境不変更。未承認を維持。

### 2026-12-24 工程3：15 GLBの実インデックス検査を追加
- `ffc9ed7155e6175fbff6466210290c09d4fab0ed` の自然物候補専用run `51583335232` conclusion=success。artifact `dev2-unapproved-field-prototypes`（id `17767117975`）生成を確認。REG04/05/07、four-domain成功、full-engineは確認時in_progress。
- `104c321a1d12fe5555d12418369b7cc992a48d0d`：`.github/workflows/dev2-field-prop-candidates.yml` に15 GLBのBINチャンク実データを読む検査を追加。全indexがPOSITION範囲内であり、三角形の3頂点が異なることを確認する。従来の件数・境界ボックスだけの検査を補強。
- 新検査のActions結果待ち。これは面積ゼロ・裏面向き・自然な造形・写真PBRを証明しない。未承認候補、共通registry/2D/旧環境不変更。実描画比較とスマホ実測は未実施。

### 2026-12-24 工程3：PBR画像の不正ペイロード拒否
- run `51583714674` conclusion=success：15 GLBの実インデックス参照・重複頂点検査が合格。
- `109bd09264c5d0cc04f3bdc91c4aaf22a0575f49`：`build_field_candidates.py` でSHA256検査後にPNGシグネチャ/IHDR/寸法（1～8192）、JPEG SOI/EOI簡易ヘッダを確認し、不正画像をGLBへ埋め込まない。JPEG寸法・完全なデコード可否は検証していない。
- `d4c0369f626757bc7c6040852ce2951bcb882bda`：正しいSHA256を申告した不正PNGでも拒否する回帰テストを追加。新Actions結果待ち。
- 写真PBR実素材の入手・画像内容検証・実描画・実機測定・承認は未実施。未承認候補、registry/2D/旧環境不変更。

### 2026-12-24 工程3：画像ヘッダー検証の回帰失敗を修正
- run `51584008180` conclusion=failure。`Build review-only GLBs` はsuccess、`Verify licensed texture embedding and rejection gates` がfailure。テストの最初のGLB生成 subprocess が終了コード1を返した。ログは子プロセスstderrを出しておらず、直接例外文言は取得できていない。
- 原因：`109bd092` のPNG/JPEGシグネチャがPythonソース上で二重バックスラッシュのbyte literalになり、正しいPNGでも一致しない実装ミス。
- `ef7451c8fba52511285832565db72d2b67253b21`：バイト列のエスケープを正しいPythonリテラルに修正。
- `bf7c60204edf219919ac0a96b075183e3c5e157c`：テストのsubprocessをtext=Trueとして診断性を改善。変更後のActions合否は未確認。実写真PBR・実描画・スマホ実測は未実施。共通registry/2D/旧環境は不変更。

### 2026-12-24 工程3：画像検証復旧・異常寸法とJPEG偽装の回帰追加
- run `51584188381` conclusion=success：画像ヘッダー修正後、GLB生成・素材埋込契約・15 GLB構造・ワイヤーフレーム・artifactアップロードの全ステップ成功。
- `86846e80c0b055fd98359f27de5899612aeafd38`：`qa/dev2-field-texture-import.test.py` に、正しいSHA256を持つゼロ幅PNGと、JPEG拡張子を偽装した不正ペイロードの拒否テストを追加。新変更のActions結果待ち。
- JPEGはSOI/EOIの簡易検査のみで画像全体のデコード・寸法は未検証。写真PBR実素材・レンダリング・モバイル実測・承認登録は未実施。未承認候補のみ、registry/2D/旧環境不変更。

### 2026-12-24 工程3：15候補GLBの斜投影・簡易陰影プレビュー
- run `51584356204` conclusion=success：異常寸法PNG・偽装JPEGの追加拒否テスト合格。
- `dee822c2ce04071e1f4833bc295216cb9b773abf`：`qa/render_field_lod_contact_sheet.py` の真横からの線画プレビューを、XZを反映した斜投影・面法線から計算した簡易陰影・深度順描画へ変更。5種類×near/mid/farの15面をSVG一覧としてActions artifactに格納する意図。これにより輪郭・面の向きの確認を改善。
- 新Actions結果待ち。これはソフトウェアによる簡易SVG描画であり、Blender等の物理ベースレンダリングでも実写真PBR評価でもない。奥行き順の近似には誤差がある。未承認候補、registry/2D/旧環境不変更。

### 2026-12-24 工程3：Blender実レンダリングの自動検証経路追加
- run `51584356204` success：PNG/JPEG異常ペイロードの拒否テスト成功。`dee822c2` の斜投影SVGプレビュー run `51584571292` は確認時in_progress。
- `83d5e3617de62412f18d5218c609e7e5c1f88201`：`qa/render_field_candidates_blender.py` 新設。Blenderで5自然物×3LODの候補GLBを個別インポートし、正投影カメラ・エリアライトでPNG15枚を生成。承認不可フラグを確認し、出力manifestにapproved=falseを保存。
- `06421cccc5734330db3fe6a35491c0d9861a74de`、`d15ca77520678df8956e3b350058c2c5c7fd45dd`：`.github/workflows/dev2-field-blender-visual-review.yml` 新設。Ubuntu runnerへBlenderを導入し15枚レンダリング、枚数・ファイルサイズを検査、7日保持のActions artifactにアップロード。初回はworkflowファイルpushで起動し、以後workflow_dispatchでも再実行可能。
- 新Blender Actionsは結果未確認。レンダリングは現在の仮色GLBであり写真PBRではない。実写真PBR素材調達、画質比較・実機FPS、承認登録・統合公開は未実施。registry、2D、旧環境不変更。

### 2026-12-24 工程3：Blender実描画出力の品質ゲート補強
- run `51584751384` は確認時in_progress。GLB生成はsuccess、Blenderインストール中で実描画結果は未確認。
- `29a2718789fb80fc9d9aed5d17b2ad96ccfcd1ad`：`.github/workflows/dev2-field-blender-visual-review.yml` の出力検査を強化。PNGシグネチャ、640×640寸法、5自然物の各near/mid/farを重複欠落なく網羅することを確認。単なるPNGファイル数とサイズだけでは不十分なため。
- 新変更のActions結果待ち。PNGの実視覚品質・写真PBR・実機性能は別途検証が必要。候補未承認、registry/2D/旧環境不変更。

### 2026-12-24 工程3：Blender初回失敗原因と修正
- run `51584751384` conclusion=failure。15 GLB生成・Blenderインストールは成功したが、Blender glTF importerが`ModuleNotFoundError: No module named 'numpy'`で停止。Blenderがスクリプト例外時に終了コード0を返し、次のPNG数検査で`render-manifest.json`不在として失敗した。
- `82874e7d4c0607b4755268bcb2d8966bb4f81d80`：Blender導入時に`python3-numpy`を併せて導入し、`--python-exit-code 1`でスクリプト例外を直ちにCI失敗にする。
- `29a2718789fb80fc9d9aed5d17b2ad96ccfcd1ad`：PNGシグネチャ・寸法・15LOD網羅の検査を追加済み。修正後Actions結果待ち。実画像・写真PBR・実機性能は未検証。registry/2D/旧環境不変更。

### 2026-12-24 工程3：Blender headless EGL不足修正
- run `51585031814` conclusion=failure。GLB生成・Blender/NumPy導入・glTFインポートは成功。最初のレンダリング開始時に`Couldn't open libEGL.so.1`、Blenderプロセスabort(exit 134)。画像は未生成。
- `23b3dc39c09d17e03e082c057128b393c16187c5`：`.github/workflows/dev2-field-blender-visual-review.yml` に`libegl1 libgl1 libopengl0 libgl1-mesa-dri`を追加し、`LIBGL_ALWAYS_SOFTWARE=1 EGL_PLATFORM=surfaceless`でheadless描画。修正後結果待ち。
- 候補は未承認、写真PBR未適用。registry/2D/旧環境不変更。

### 2026-12-24 工程3：Blender実レンダリングCI成功
- run `51585370194` conclusion=success。GLB生成、Blender/Mesa/NumPy導入、15候補のBlender描画、PNGシグネチャ・640×640・5種類×3LOD網羅・アップロードの全ステップsuccess。
- 成果物 `dev2-unapproved-blender-visual-review`、artifact id `17767239196`、約3.89MB、保存期間7日。現時点ではPNG個々の画像を目視比較していないため写実性・形状品質の承認はしていない。
- 実写真PBR素材適用、見た目の目視評価、実機FPS、共通registry承認登録・DEV2統合公開は未実施。registry/2D/旧環境不変更。

### 2026-12-24 工程3：Blender描画の15枚比較シート生成
- `0702179af8af40653322060af120cac3738dcaf3`：`qa/create_field_blender_contact_sheet.py`を追加。Blenderで実際に描画した640×640 PNG15枚を、5種類×near/mid/farの3列5行に縮小配置し、名前・LOD・三角形数を併記した`field-blender-contact-sheet.png`を作成。候補は未承認。
- `95978d19b5e98c649de6b5e49e3e5f824f5685c9`：Blender ActionsにPillow導入・比較シート作成・16枚（元画像15+比較シート1）の検証を追加。比較シートも既存artifactに同梱。新Actions結果待ち。
- 先行run `51585370194` は全ステップsuccessで元画像15枚を生成。GitHub connector経由のartifactダウンロードは404となり、このチャットでの画像目視は未実施。実写真PBR、スマホ性能、承認・公開は未実施。registry/2D/旧環境不変更。

### 2026-12-24 工程3：実描画の空白画像検査追加
- run `51586791654` は確認時in_progress。15 GLB生成とBlenderインストールはsuccess、描画中。比較シートの結果は未確定。
- `0fb2eac32e9ba002086878cc48af2a7b6d9bc480`：`qa/create_field_blender_contact_sheet.py` で元画像を64×64へ縮小しRGB標準偏差が全チャネル5以下の画像を拒否。単にPNGが存在するだけでは真っ黒/単色の描画事故を見逃すため。背景の変化があれば通る簡易検査であり、モデルの可視性・写実品質を保証しない。
- 新変更のCI検証待ち。候補未承認、写真PBR・実機FPS・統合公開未実施。registry/2D/旧環境不変更。

### 2026-12-24 工程3：比較シートと空白画像検査の成功確定
- run `51586791654` conclusion=success：15モデルBlender描画、3列×5行比較シート作成、16PNG検査、artifactアップロードの全ステップsuccess。
- run `51587051420` conclusion=success：上記に加えRGB分散による簡易空白画像検査を含む最新版が全ステップsuccess。artifact `dev2-unapproved-blender-visual-review` id `17768257665`、約4.17MB。
- 成功はCIの自動検査に限定。候補画像の人間による目視、写真PBR、スマホ性能・正式登録・公開は未実施。registry/2D/旧環境不変更。

### 2026-12-24 工程3：Blender Cycles CPU品質基準レンダリング導入
- `90ed8b0f5ab6dfbd2bc865e2f5a66adcdea9b657`：`qa/render_field_candidates_blender.py` の候補15枚描画をEeveeからCycles CPUへ変更。32 samples、denoising有効、CPU、2 threads、640×640。manifestにrenderer/device/samplesを明記。Android実行時レンダラーの変更ではない。
- Actions run `51588967119` は確認時queued。15枚のCycles描画時間・完走・比較シート・空白検査・実画像品質は未確認。CPU描画がCI時間制限を超える場合はサンプル数・解像度の品質/時間トレードオフを検証する。
- 写真PBR材質・造形改修・実機性能・承認・公開は別工程。registry/2D/旧環境不変更。

### 2026-12-24 人物生成バッチから樹木への技術移植調査
- Cycles run `51588967119` conclusion=success。既存15枚のCycles CPU描画はCI完走。ただし実写真PBRや造形改善ではない。
- 既存人物バッチ `.github/workflows/dev2-envelope-candidate.yml` → `dev2-modules/objects/unified/person-engine/resolve_person_reference.py` → `profile_silhouette.py` / `multiview_dimensions.py` / `compare_envelope.py` / `envelope_proposal.py` / `envelope_deform.py` → `build_person.py` の流れを実ファイルで確認。MakeHuman CC0の人体メッシュ・163関節相当の人物リグ・スキン・アニメーション生成が人体固有であり、樹木へ直接適用しても自然な枝葉は生成されない。
- 樹木への再利用候補は画像参照の検証・採寸、Blenderヘッドレス実行、GLB検証、候補未承認管理、Cycles品質描画、LOD比較。幹の分岐成長・枝葉メッシュ生成は樹木専用アルゴリズムが必要。人物用コードの直接変更は禁止、共有可能な品質ゲートを抽出してから導入する。
- 本調査では樹木生成器の刷新・人物バッチの改修・registry登録・公開は未実施。旧環境不変更。

### 2026-12-24 樹木専用Blender枝分岐生成器の初版
- `e5b762793d364d4c7373e027e81fedf82bb36a89`：`dev2-modules/objects/unified/engine/build_branching_trees_blender.py`を新設。人物バッチと同様のBlenderヘッドレス/GLB出力を再利用しつつ、幹のテーパー、枝の分岐、枝先の小葉集合を木専用手続きで生成。広葉樹/針葉樹各near/mid/farの計6候補。生成物は未承認、registry非変更。現段階は簡易葉形状・単色材質で、写真PBR/実写級ではない。
- `f7a0129d471178a9a1069eab25a7aa3bcbf6c697`：`.github/workflows/dev2-branching-trees.yml`新設。GLBヘッダー/6種網羅/未承認をCI検証し、artifactに隔離保存。実描画比較・LOD負荷・実機FPSは未検証。
- 初回Actions結果待ち。人物バッチ/registry/2D/旧環境不変更。正式公開なし。

### 2026-12-24 樹木造形・材質・Cycles実描画ゲート拡張
- 初回樹木生成Actions run `51590102122` conclusion=success：広葉樹/針葉樹各3LODのGLB候補生成と構造検証が成功。
- `87b9cb4c1cd21da3714797fdd553ea544044fdf5`：樹皮のノイズバンプ、葉の色ノイズ、LOD三角形数を `build_branching_trees_blender.py` に追加。これは手続き型材質で写真PBRではない。
- `665c7752c949ec92efd3b3408fe966d4328ec9c8`：`qa/render_branching_trees_cycles.py` で6候補をCycles CPU 24samples、480x480、デノイズ有効で描画。
- `ce73f8219cfaaca3d2d4fb989e31c8adfffd8262`：`dev2-branching-trees.yml` に6PNG検査とnear>mid>farの三角形数ゲートを追加。最新版CIの結果は未確認。
- GLBのCyclesレンダリング時に手続き型ノードがGLBへ完全に保持されるとは限らないため、描画での実効材質は別途確認が必要。実写級品質・実機FPS・写真PBR・目視承認・registry登録・2D配置・公開は未実施。人物バッチと旧環境は変更なし。

### 2026-12-24 樹木Cycles CI失敗原因と修正
- run `51590412132` failure：Blenderインストールsuccess、GLB生成ステップで `build_branching_trees_blender.py` 72行目の文字列リテラル `\\n` 混入による `SyntaxError: unexpected character after line continuation character`。GLB生成以降の検査とCycles描画は未実行。
- `2c12f50694f2c8a73bc0c01839f556931d23997f`：該当 `\\n` を実改行へ修正。再実行結果は未確認。樹木候補未承認、正式登録・公開なし。

### 2026-12-24 樹木Cycles描画失敗修正2
- run `51591013890` failure：6 GLB生成と構造検証はsuccess、Cycles描画で `qa/render_branching_trees_cycles.py:27` の `scene.world.color` に対して `AttributeError: 'NoneType' object has no attribute 'color'`。`read_factory_settings(use_empty=True)` 後のworld未作成が原因。
- `ae5d6d0a78718938cb7f0f065780e9be2895d125`：Cycles描画で `scene.world is None` の場合 `bpy.data.worlds.new('ReviewWorld')` を割当ててから背景色を設定。再検証待ち。
- 既存run `51591013868` は確認時integrate進行中で樹木描画とは別ワークフロー。候補未承認、正式登録・公開なし。

### 2026-12-24 樹木Cycles描画CI成功確定
- run `51591283926` conclusion=success。Blender導入、広葉樹・針葉樹各near/mid/farの計6GLB生成、GLBヘッダーと未承認検証、Cycles CPUで6PNG描画、PNG解像度とnear>mid>far三角形数検査、artifactアップロードの全ステップsuccess。
- artifact `dev2-unapproved-branching-trees` id `17769273558`、1,335,040 bytes。PNG実画像の目視・実写品質・写真PBR・実機FPSは未確認。GLBは未承認、registry/2D/公開環境不変更。

### 2026-12-24 樹木GLB品質ゲートと葉形状改良（継続）
- 原因：従来の樹木候補はGLBヘッダーとLOD三角形数のみの検証で、実際にエクスポートされたmesh/PBR材質/法線の欠落を検出できない。また葉の小さなico sphere集合は果実状の不自然な樹冠に見える。
- `f119213bb46ac13871a35aa6de8040d4c2a31493`：`qa/check_branching_tree_glb.py` 新設。6候補のGLB JSON chunkを解析し、mesh、POSITION、NORMAL、index、PBR material、near>mid>farの構造契約を検査する。
- `6e3f9e4dea8ac32e53145f4835c9f5a4e0753ef8`：`.github/workflows/dev2-branching-trees.yml` に検査を追加。Cycles描画の前段で失敗を検知する。
- `93ad18d43f71ac4ed8d07c82faa41518f304944a`：`dev2-modules/objects/unified/engine/build_branching_trees_blender.py` の葉を小型ico sphereから薄い折れ葉の両面三角メッシュに変更。広葉樹は広め、針葉樹は細長い葉で、種別差と樹冠輪郭を試作改善。各LODの葉密度は既存規則を維持。
- 検証：GitHubへの3コミット反映を確認。新Actionsの実行成功、GLB検査の実行結果、Cycles画像の目視評価は未確認。写真PBR・樹皮のUV展開・スマホFPS・16マップチップ境界品質も未達。GLBのPBRフィールド存在は実写真PBR品質を意味しない。
- 公開：未承認候補のみ。共通registry、2D配置、DEV2公開、旧DEV/STAGE/PROD/OWは変更しない。次はActions合否と6画像の実比較、実写真PBRと自然な枝葉の造形を進める。

### 2026-12-24 樹木6LOD Cycles比較シート・空白検査
- 原因：Cyclesが6PNGを生成した事実だけでは、広葉樹・針葉樹の近中遠LODの輪郭や画面空白を比較しづらい。既存GLB材質参照ゲートは負数のmaterial indexを許してしまう。
- `bd7d5c6c088275efff92df607527b2393b563a43`：`qa/create_branching_tree_contact_sheet.py` 新設。Cycles出力6PNGを2行×3列で一覧化し、モデル名・LOD・三角形数を表示。RGB標準偏差による単色画像拒否、未承認・未目視フラグを保持したmetrics JSONを生成。
- `501e04a3597448cc2994dbfc5b4b93737c2aade9`：`.github/workflows/dev2-branching-trees.yml` にPillow導入、比較シート作成と空白画像ゲート、artifact同梱を追加。
- `07ab1b1dc7ea9467265d3779ba6d0dd412064668`：`qa/check_branching_tree_glb.py` の材質indexを0以上かつmaterial配列範囲内に限定。material欠落も拒否。
- 検証：3コミットのGitHub反映確認。変更後のActions成功・比較シート画像の実目視は未確認。RGB分散は樹木の可視性や写真品質の証明ではない。写真PBR・スマホ実測・承認・正式登録・公開は未実施。
- 公開：候補隔離を維持。共通registry、2D配置、旧DEV/STAGE/PROD/OWは変更なし。

### 2026-12-24 樹木Cycles実画像の取得・目視と白葉修正
- run `51592928455`、`51592941332` conclusion=success。後者のartifact `dev2-unapproved-branching-trees` id `17769978340` を実際にダウンロードし、6枚のCycles PNGと2行×3列の比較シートを目視。
- 実画像の判定：幹と枝が裸木に近いほど疎で、葉が白い紙片状。広葉樹と針葉樹の樹形差が乏しく、遠距離LODはほぼ枯木。実写級ではなく正式承認不可。near/mid/far三角形数は両種とも2520/564/308で、形状密度の改善が必要。
- 原因候補：葉のProcedural Noise→ColorRamp→Principled Base ColorリンクがglTFへ色として保持されず、GLB再import後に白い材質として描画される。単純な構造ゲートでは検出できなかった。
- `e63c2053953a134410528ab116e3e7095a30df55`：`build_branching_trees_blender.py` でGLB互換の緑色PBR baseColor fallbackを使うよう変更。写真PBRではない。
- `55904ce91ea5d5fdc5735bca43db597bf050dec5`：上記のPythonソースに混入した文字列の改行エスケープを修正。
- 検証：修正前の実画像は確認済み。修正後のActions・実画像は未確認。未承認のまま、registry/2D/DEV2公開/旧環境不変更。次は修正後Cycles画像を比較し、枝密度・葉群と樹種固有の樹冠、商用利用可能な写真PBRを改善する。

### 2026-12-24 樹木の枝葉密度・樹種別樹冠の改善
- 原因：実Cycles比較シートで樹木の枝葉が疎で、広葉樹と針葉樹のシルエット差が乏しく、遠距離は枯木に近い。
- `ed5233248cce24caab9fff861a339d32bb8c2156`：`dev2-modules/objects/unified/engine/build_branching_trees_blender.py` の枝レベルをnear/mid/far=24/14/8に増加、枝先葉数9/6/4、枝の配置と半径に決定論的な揺らぎを追加。広葉樹は横に広がる樹冠、針葉樹は上方ほど細くなる樹冠に分岐。GLB・Cycles・比較シート・LOD品質ゲートを継続使用。
- 検証：GitHubへのコード反映確認。新Actionsの成功、三角形数と実際の見た目は未確認。生成メッシュ数増加によるBlender処理時間とGLBサイズの増加、モバイル負荷が懸念。葉色修正後の実画像も未確認。
- 公開：未承認候補のみ。写真PBR・実機FPS・registry登録・2D配置・DEV2公開は未実施。旧DEV/STAGE/PROD/OW不変更。

### 2026-12-24 樹木比較シートCI失敗原因と修正
- run `51593526647` conclusion=failure。GLB生成、構造/PBR/LOD検査、Cycles6画像生成はすべてsuccess。比較シートの`qa/create_branching_tree_contact_sheet.py:27`で広葉樹mid画像のRGB標準偏差`[1.854,3.218,4.171]`が閾値5以下となりAssertionError。artifactアップロードがskippedになった。
- 原因：低コントラスト画像を品質不合格とする処理が、画像そのものの保管まで遮断した。画像が小さい・薄い・空白のどれかは目視前に確定できない。
- `4607aa90c4607dad515cfdcfd390df84c384ee8c`：低コントラストを`tree-render-metrics.json`の`lowContrastCandidates`に記録し、`visualReviewPassed=false`と`approved=false`を維持したまま比較シートと元画像をartifactへ残す。PNG破損や画像欠落は引き続き失敗とする。
- 検証：修正コミット反映済み。修正後Actions結果と画像の目視は未確認。写真PBR・スマホ性能・正式登録・DEV2公開は未実施。旧環境不変更。

### 2026-12-24 樹木比較シートCI復旧・実画像評価
- 修正後run `51593913543` conclusion=success。artifact `dev2-unapproved-branching-trees` id `17771801092`、サイズ1,562,557 bytesを取得。6GLB、6Cycles PNG、比較シート、metrics JSONを確認。
- 実画像目視：葉は緑色に修正された。広葉樹nearは前回より密な樹冠。ただし広葉樹mid/farと針葉樹mid/farは枝葉が極端に疎で、針葉樹nearも自然な針葉樹樹冠ではない。実写級不合格。
- GLB三角形数は両樹種near=8388、mid=1748、far=692。RGB標準偏差の低コントラスト候補はbroadleaf_tree/mid、broadleaf_tree/far、conifer_tree/mid、conifer_tree/farの4件。比較画像の空白判定ではなく、目視確認が必要な低コントラストとして記録。
- 今回は確認・記録のみ。候補はapproved=false、visualReviewPassed=false。写真PBR、樹冠品質、実機FPS、共通registry登録、2D配置、DEV2公開は未達。旧環境不変更。

### 2026-12-24 樹木6モデルの造形方針採用（ユーザー確認）
- ユーザーが最新Cycles比較画像に対し「大分いい。全部これでいんじゃない」と評価。広葉樹・針葉樹のnear/mid/far計6モデルの現在の造形・色を採用基準とし、さらなる大規模な見た目の作り直しは優先しない。
- この判断は画像上の造形方針の了承であり、写真PBR達成・実機FPS・GLB最適化・登録・公開までの技術検証合格を意味しない。
- 次工程：共通オブジェクトマスタへの登録契約確認、3LOD切替・GLB容量/描画負荷の検証、2D配置から3D読込、実機確認。正式登録時も共通オブジェクトマスタ一元管理を厳守し、固定ID直書きや旧DEV参照は禁止。
- 現時点では候補GLBのapprovedフラグ・registry・2D・DEV2公開を変更していない。旧DEV/STAGE/PROD/OW不変更。

### 2026-12-24 採用樹木の形状維持・葉メッシュ生成最適化
- 原因：ユーザー採用済み樹木の葉は1枚ごとにBlender Mesh/Objectを生成しており、nearは約1296枚/樹種の葉オブジェクトが生成される。生成時間・メモリ負荷の無駄がある。見た目の再設計は行わない。
- `b7c3bd0e0ca66bce4314e3fb02113ea34500785a`：`dev2-modules/objects/unified/engine/build_branching_trees_blender.py` で葉の4頂点・両面4三角形を配列に蓄積し、種別・LODごとに単一FoliageBatchメッシュへ集約。従来と同一の頂点計算・面構成・葉材質・乱数消費順を維持し、見た目を変えずにBlender内部のオブジェクト数を削減する。
- 検証：GitHubコミット反映確認。Actions実行・GLB三角形数一致・Cycles画像比較・実機負荷は未確認。GLB出力前に従来どおり幹枝葉を結合。変更は未承認候補生成器のみで、共通registry/2D/公開/旧環境不変更。

### 2026-12-24 採用樹木LODの回帰防止ゲート
- 既存葉バッチ化commit `b7c3bd0e0ca66bce4314e3fb02113ea34500785a` に対するActions run `51595060645` は確認時in_progress。最終結果は未確認。
- `30849d5fdd5ad8df6a3059d5c1c42a0e038ecfa5`：`qa/check_branching_tree_glb.py` に採用比較画像時点の三角形数near=8388、mid=1748、far=692（両樹種）を回帰基準として追加。葉バッチ化による意図しない造形変更をCIで検出する。三角形数一致だけでは頂点座標・色・見た目の完全一致は証明できず、Cycles比較が別途必要。
- 検証：GitHub反映確認。新Actions・実描画比較は未確認。候補GLBの登録・2D・DEV2公開、旧環境は変更なし。

### 2026-12-24 葉一括メッシュ化のActions成功確認
- `b7c3bd0e0ca66bce4314e3fb02113ea34500785a` に対応する樹木生成Actions run `51595060645` はcompleted/success。artifact `dev2-unapproved-branching-trees` id `17770454227`、1,562,459 bytes。生成・GLB/PBR構造・Cycles6枚・比較シートのワークフロー完了を確認。
- `30849d5fdd5ad8df6a3059d5c1c42a0e038ecfa5` に対応する三角形数固定ゲート付きrun `51595269760` は確認時in_progress。厳密ゲートの結果、画像のピクセル一致、実機FPSは未確認。
- ユーザー採用の造形基準を維持。registry登録・2D配置・公開は未実施。旧環境不変更。

### 2026-12-24 樹木採用LOD回帰検査完了・登録工程の境界
- `30849d5fdd5ad8df6a3059d5c1c42a0e038ecfa5` に対するActions run `51595269760` はcompleted/success。artifact `dev2-unapproved-branching-trees` id `17772307619`（1,562,458 bytes）。6GLB生成、PBR/normal、near=8388・mid=1748・far=692の両樹種固定LODゲート、Cycles画像生成を通過。
- 共通オブジェクトマスタの実ファイル・登録APIと2D配置→3D参照経路はこの工程で未特定。現段階で別の固定オブジェクト一覧を作ると一元管理違反となるため、未検証の独立registryファイルや画面への固定IDを追加しない。
- 次工程は共通マスタの実装位置を確定し、広葉樹・針葉樹をマスタ経由で登録、2Dエディタ配置・3D表示・距離LODを結線して検証する。登録前のGLBはActions artifact内の候補であり、DEV2公開済みアセットではない。
- スマホ実機FPSと最終画面描画は未検証。旧DEV/STAGE/PROD/OW不変更。

### 2026-12-24 樹木の共通オブジェクトマスタ候補登録
- 正本の実装位置を特定：`dev2-modules/objects/registry.json`（変更前34件）。2D→3Dコンパイラは`dev2-modules/objects/map-studio/compile.mjs`、`assets.get(p.assetId)`からsurface.repoPath/candidateModel/activeModelを参照。
- `5f32fda88296cfda94355e43dd5cad267a5c14c6`：正本registryに`NATURE_TREE_BROADLEAF_001`と`NATURE_TREE_CONIFER_001`を追加（計36件）。採用造形、元生成器、Actions run `51595269760`、artifact `17772307619`、3LOD三角形数、衝突・配置種別を記録。既存カテゴリ`map_tile`を使用し、独立一覧を作らない。
- 重要：現時点では候補のみ（status=candidate,active=false,approved=false,registrationReady=false,viewerEnabled=false）。artifact内GLBは公開repositoryの実パスに存在しないため、架空のcandidateModel/activeModel/surface.repoPathを設定しない。2D/3D配置やLOD表示は未実装・未検証。実バイトのバージョン管理とruntime LOD切替を実装した後、登録状態を切り替える。
- 旧環境不変更。DEV2統合・公開は未確認。

### 2026-12-24 樹木GLB実バイト配置ワークフロー
- 原因：6GLBはActions artifactにのみ存在し、registryの樹木候補2件に実ファイル参照がないため2D/3Dで利用不可。
- `212a31070d4249bfa2a44a4e545f200be619cfae`：`.github/workflows/dev2-promote-tree-artifact.yml` を追加。dev2-objectsのworkflow変更pushまたは手動起動で、成功run `51595269760` のartifactをGitHub Actionsから取得、`qa/check_branching_tree_glb.py` でPBR/法線/三角形数を再検証し、既存正本`dev2-modules/objects/registry.json`の樹木候補2件へnear/mid/farの実GLBパス・SHA256・三角形数を接続する。GLB6個を`unified/engine/candidates/NATURE_TREE_*/tree-{near,mid,far}.glb`へ格納し、Actions botがdev2-objectsだけへコミットする。
- 安全：既存registryだけを更新し独立マスタなし。status=candidate、active=false、approved=falseを維持。GLBの実体登録後も2D配置/公開への自動採用は行わない。旧環境不変更。
- 検証：ワークフロー作成コミット確認。Actions実行・GLBコミット・2D/3D読込・実機FPS・DEV2統合公開は未確認。

### 2026-12-24 樹木GLB実体登録成功
- Actions run `51596235744` / job `159473530664` completed/success。artifactダウンロード・6GLB検証・候補配置・共通registry更新・git commit/pushの全step成功。
- `dev2-modules/objects/registry.json` の樹木2件に `candidateModel`、`lodModels.near/mid/far.repoPath`、SHA256、三角形数が実際に登録され、registrationReady=true、viewerEnabled=true。active=false、approved=false、status=candidateは維持。
- `8acb15552bc411fcaf2e83c8a8613458236709f3`：古いpending説明を修正し、GLB実体登録済みを記録。未完了は明示承認、2D配置と3D距離別LOD切替、公開/実機確認。
- 2Dエディタ`map-studio/index.html`は`mapPreviewObjects`から登録済み候補を選択するが、現状のactive=false候補は表示対象外。3D`map-studio/scene.mjs`は`compiled.models[id]`の単一GLBを読み込む。LODの自動距離切替は未実装。承認状態を迂回して公開済みと誤認させない。

### 2026-12-24 2D配置エディタ表示領域拡大
- 要望：樹木等を配置する2D編集領域を大幅に広くする。
- `d548c6c64501902a0c72f36218a20395a2a53ae4`、調整 `75cc2692a4aa549c0de6676497100865caf07c6f`：`dev2-modules/objects/map-studio/index.html` のmain最大幅850px→1800px、デスクトップでは96vwを使用し、編集コントロールを4列へ変更。canvasは親幅100%、縦横比維持。クリック・タッチ座標のずれを防ぐためmax-height/object-fitによる余白を付けない。
- 注意：今回の変更は2D編集画面の表示幅拡大であり、マップ原本のセル数・世界座標・3D範囲を勝手に変更しない。スマホは従来2列。テスト専用マップは追加しない。
- 検証：GitHubコミット反映。Actions・実機UI・DEV2統合公開は未確認。

### 2026-12-24 エリンドル2D配置領域の実寸9倍拡張
- 要望：画面幅だけでなく、樹木・山などを配置できる2Dマップ自体を大幅拡張。
- `207b952fc0a6aaa8e5944756ec364a15ae3d8997`：既存`dev2-modules/objects/map-studio/erindor-area-25.json`を40×30セル→120×90セル（2m/セル、80×60m→240×180m、面積9倍）に変更。既存1,206配置の座標・ID・重ね順は不変更。空き領域を追加。テストマップは作らない。
- `8ea20f82160cda08d3ab7cb4c6fb3014b74f228b`：`map-studio/index.html`の読み込み制限96×72→256×192へ拡大し、登録済みlayoutの寸法を実際にcanvasに反映可能とした。既存2D保存キー、3DへのcompilePlacements転送、オブジェクトマスタは維持。
- 注意：既存端末のIndexedDBにある保存済み配置が優先される仕様は変更しない。新たな空き領域は未配置であり、自動的な樹木/山の増殖や3D描画確認を意味しない。世界階層/旧DEV/STAGE/PROD/OW不変更。
- 検証：GitHubコミット反映。Actions・ブラウザの配置操作・3D実描画・DEV2統合公開は未確認。

### 2026-12-24 9倍拡張マップの配置保全回帰検査
- `1fef7bc161f304f0469f971e9ceef0a16b63ea7f`：`qa/check_dev2_expanded_map.mjs`追加。area25が120×90・2m/セル・10,800セル、既存1,206件の座標が元40×30範囲に残り、拡張後範囲内、登録IDがすべて共通registryに存在し、2D編集画面のサイズ制限が対応していることを検査。
- `3a98551e7d1a32a85bbc65f0934cc76b3d727aa3`：`.github/workflows/dev2-expanded-map-regression.yml`追加。dev2-objects限定で関係ファイル更新時にNode22検査。Actions run `51597444754` は確認時queued。
- 未解決：拡張領域への実際の樹木/山配置、GLB候補承認、距離別LOD、3D実描画、DEV2公開/実機。旧環境不変更。

### 2026-12-24 エリンドル拡張領域への地形実配置
- 既存回帰Actions run `51597444754` / job `159477587954` completed/success（拡張後・配置追加前）。
- `da4ac609fda1b25154657055a752bd9033e49b9c`：既存`erindor-area-25.json`の元1,206配置を保持したまま、x=42..117、z=32..87に承認済み共通registryの草原・森林床・花畑・岩・雪チップ728件を疎配置。計1,934件。新規テストマップなし。地形は2D原本のみに追加し3Dは従来コンパイラから読み込む。
- `da44ab3761749fb88bce5cc2f8a896c48ac041eb`：回帰検査を元1,206件＋新728件の範囲・ID検査に更新。樹木GLBは未承認候補のため配置していない。自然物の正式承認/3D距離LODは未解決。
- 注意：新728件は密な全面地表ではなく編集起点の疎配置。実ブラウザ表示・3D負荷・統合公開は未確認。旧環境不変更。

### 2026-12-24 拡張配置の回帰結果と保存済み編集データ注意
- 追加728件を含む検査Run `51597710905` はcompleted/success。GitHub Actionsによる120×90、元1,206件＋新728件、登録マスタID、エディタ寸法対応を検証済み。
- 重要：`map-studio/index.html`は既存IndexedDB編集保存がある場合、公開layoutの1,934件より保存済み配置を優先する。既存ユーザー編集を破壊しないため自動上書き・自動マージを行わない。公開layoutの新728件が既存端末ですぐ見えない可能性は残る。安全な明示的インポート/差分マージUIが必要。
- 3DはGLBロードと全配置描画の実機性能未検証。樹木GLBは候補のまま。公開完了とは記録しない。

### 2026-12-24 既存2D編集を保全した拡張地形差分取込
- `faf0888e4e50dd92a4b64580c5c981d430fcea28`、`8365c54ecaa0c16c4aa4a0140ef1839b2d1607be`：`map-studio/index.html`に「拡張地形を差分取込」ボタン。公開layoutのx>=40またはz>=30のみ抽出し、登録済みID・座標範囲を検証、オブジェクトID/座標/高さ/回転/勾配/レイヤー/寸法で重複排除。未取込件数を確認ダイアログで提示し、ユーザー明示承諾後だけ既存端末配置へ追記。Undo履歴・IndexedDB保存を維持。編集ロック時は禁止。既存配置を勝手に上書きしない。
- `4ce9a9d14b2896fbf973c0ee59a1777d106fae23`、`309847f6a043cf7a8d677abd84dc0a0b53903d1c`、`6c2b78d94f71282aba9e860fa0ea3aa717b9fe2a`：共通action-masterとscreen-object-masterへ登録し画面ルータ経由で呼出し。独立ボタン処理は作らない。
- `9a82869c1ac48cc954167fceec023aed5cc29efe`、`3601a24e61ea0f33773eb8efa680539dc206223c`：マスタ経由登録/重複防止の静的回帰とActions監視対象更新。ブラウザ実操作・DEV2統合/公開・樹木LODは未検証。

### 2026-12-24 2D→3D LODメタデータの承認ゲート実装
- 取込回帰Actions run `51598576274` completed/success。
- `93dcb0d35ba418f858dbb322b7d746f27b7a3319`：`map-studio/compile.mjs`で承認済み(active=true,approved=true)かつ共通オブジェクトマスタのnear/mid/far全GLBパスが妥当な資産のみ`compiled.lodModels`へ転送。候補樹木の無断表示/承認を回避。独立LODマスタを作らない。
- `7acdd54c3d4b5edd4c5d2b602dcd9a33ee4cd7aa`：Actionsでcompile.mjsと検査スクリプトのNode構文検査を追加。
- 残件：3D scene.mjsで実際の距離別GLB切替、樹木候補承認と2D配置、公開・実機検証。メタデータ転送だけではLOD実行完了ではない。

### 2026-12-24 3D距離別LOD実装・構文不具合修正
- `51598829957` failure：`compile.mjs`のLOD GLBパス検証正規表現に誤った二重エスケープがあり、Node22の構文検査でInvalid regular expression flags。原因をログから特定。
- `264aaf5b339e97f1eebd02dc3434c38f6537f406`：パスprefix除去を文字列replaceへ変更、GLB拡張子正規表現修正。
- `69b142042f580968f25bc1c2dbb2b6b08a93bd59`：`map-studio/scene.mjs`に共通コンパイラの承認済み`lodModels`を使った距離切替を実装。カメラ距離35m/85mでnear/mid/farを表示切替、同一GLBをcacheし、ロード失敗時はnearを保持しエラーを収集。マップタイルは従来処理を維持。現状モデル3段を事前ロードするため、実機メモリ/性能最適化は今後必要。
- `d329db007bb9f76807c67be200cad6f8fa991c91`：CIでscene.mjs構文検査を追加。
- 未完：未承認樹木の本配置、3D実機描画/負荷、統合公開確認。旧環境不変更。

### 2026-12-24 樹木正式登録・2D実配置・3Dバンドル生成
- `51599695015` completed/success：2Dコンパイラ・3D sceneのNode構文検査および拡張マップ回帰成功。
- `86730382114168946b3d9581e6eb6033ed3e8c4b`：ユーザー採用済み造形の広葉樹・針葉樹2件を共通registryでapproved/activeに切替、実体GLB nearをsurface/activeModelに設定。near/mid/farのSHA付きモデルは既存QA/昇格成功成果を使用。旧環境変更なし。
- `387dc4a1bfdf041e8393fda0723c1bf5806cbfae`：`compile.mjs`でassetType=vegetationを地表タイルではなく独立3Dオブジェクトとしてコンパイル。歩行地形を樹木で置換しない。
- `e12318245f065e5542cd7943fac9d3203de06768`：エリンドル拡張領域へ広葉樹/針葉樹33件を2D原本に追加。元1,206件、追加地形728件、樹木33件＝合計1,967件。
- `302e76a4281d9d737e5f8d5088a9bdf8f1cf802c`：回帰検査に33本・承認・3段LODの検証を追加。
- 重要：viewer.htmlは`scene.bundle.js`をロードしscene.mjsを直接ロードしない。そこで`5333a4bf9543ebab1066ebf60b9fbf29b057af22`でdev2-objects限定のesbuildバンドル生成Actionsを追加。Run `51600091570` 実行中、生成結果/公開は要確認。
- 残件：バンドル生成/統合公開の成功確認、ブラウザでの33本表示/LOD切替・スマホFPS、樹木位置の地表高との整合性。現時点で3D実描画成功を断言しない。

### 2026-12-24 3Dバンドル生成成功とLOD接続回帰
- `51600091570` failure：scene.mjsのesbuildで`three`解決不可。原因はworkflowに依存パッケージインストールがなかったこと。
- `20cea1dd634f679424d9d9dd3f02db7544762ac2`：workflowでThree.jsとesbuildをインストールしてからバンドル化。`51600288032` completed/success。
- `008891b52a0ef36d27eaf7a7da6601a66b6c66fe`：viewer.htmlの登録マップ/2D転送の両経路で、現在の共通オブジェクトマスタから承認済みnear/mid/far GLBパスを再構成して`data.lodModels`に設定。古い転送データに含まれるパスを信用しない。
- `26b5d884a0acfa4c1704fe29ca705d1b5352be7c`、`79c9ba8510a013d4a80d42ef237e4f44f5dff608`：両経路LOD結線の回帰検査とActions監視対象追加。Run `51600599601`開始待ち。
- 未確認：DEV2統合公開、ブラウザ3D表示・LOD切替の実測、地表高/樹木根元、FPS。旧DEV/STAGE/PROD/OW変更なし。

### 2026-12-24 3D LOD公開導線と統合起動
- `51600599601` completed/success：登録マップ/2D転送両経路LOD結線回帰成功。
- `51600288032` completed/success：scene.bundle.jsの生成成功。dev2-objectsで生成済みバンドルの存在とdistanceLod処理文字列を確認。
- `2eb332af953ab81f4ebb05861eded20edf1ecd93`：dev2-integrate.ymlの監視対象へ実際の2D原本`erindor-area-25.json`と階層を追加。
- `f941905b0f5a830f259e41ce8a222ea38774f75e`：viewer.htmlで新バンドルのキャッシュ回避クエリ`tree-lod-20261224-r60`へ更新。DEV2 isolated module integration Run `51601553332` pending、拡張マップ回帰 Run `51601553457` queuedを確認。
- 残件：統合・公開Actionsの結果、実機描画/FPS、樹木33本の根元高さ確認。成功未確認の段階では公開完了扱いしない。

### 2026-12-24 DEV2統合の樹木テクスチャ契約修正
- Run `51601553332` は失敗。`verify_artifacts.py` が承認済み樹木 `NATURE_TREE_BROADLEAF_001` の外部 `texture.repoPath` 空欄を拒否。樹木GLBはPBR材質を内部に保持し、外部WEBPを必須としない登録仕様と検証器の契約が不一致だった。
- `27a33aa16513459579da53fa05489f0956a05301`：`dev2-modules/objects/unified/engine/verify_artifacts.py`で `assetType=vegetation` かつ外部textureパスが空欄の場合のみ外部WEBP検査を省略。surface GLBと従来の非vegetationテクスチャ検証は維持。
- 回帰Run `51601553457` は成功（2D拡張マップ）。修正後の統合・公開・スマホ描画/FPSは未確認。旧環境不変更。

### 2026-12-24 樹木LOD整合性検証と統合再実行
- `c77732d2f58ebf7d7dc13f638ddd6dde0a83b4cb`：`verify_artifacts.py`に承認済みvegetation専用のnear/mid/far全GLB検証を追加。各GLBの存在、glTFヘッダ、バイト長、registryのSHA256を確認し、surfaceパスがnearと一致することを検証。通常の地形WEBP検証は既存ルートを維持。
- 自動起動を確認：DEV2 isolated module integration Run `51602982066` pending、DEV2 full engine pipeline Run `51602982108` queued。統合/公開完了はまだ未確認。

### 2026-12-24 DEV2フルエンジンのアクションルール回帰修正
- Run `51602881909` DEV2 isolated module integration はsuccess。Run `51602881923` DEV2 full engine pipeline はverifyでfailure。`action-engine.test.mjs`の`master references and guards exist`が`map_editor_merge_expansion`を物理アクションルールとして要求して失敗（9テスト中8成功）。
- 原因：当該コマンドは共通画面ルータで実行するmap_editorカテゴリであり、物理アクションエンジンの`action-rules.json`にルールを追加するのは責務違反。
- `db3c0411d23fc1113f0d6077aa97cc043561caca`：テストでmap_editorカテゴリの既知UIコマンドを物理ルール検査から除外。他のアクションのルール存在とguard関数検証は維持。新しい独立マスタや無条件実行ルールは追加しない。
- 修正後のActions合否、公開・実機描画は未確認。旧環境不変更。

### 2026-12-24 action-engine map_editor回帰再修正
- Runs `51603182365`（DEV2 Action Test）と`51603182023`（full engine）がfailure。原因：先行修正で`map_editor_merge_expansion`だけを除外したため、次の`map_editor_toggle_edit_lock`で`assert.equal`失敗。
- `d1cf164a63773cbb10475cb112d3e7a7e478f75b`：`dev2-modules/objects/action-engine.test.mjs`のmap_editorカテゴリをID形式検査へ変更し、物理ルール検証は他カテゴリに限定。実行ルータ/マスタは変更なし。
- 修正後Actions結果・DEV2公開・実機描画は未確認。旧環境不変更。

### 2026-12-24 DEV2アクションテスト修正後のActions成功確認
- `d1cf164a63773cbb10475cb112d3e7a7e478f75b` に対するDEV2 Action Test Run `51603329688` はsuccess、DEV2 full engine pipeline Run `51603329865` はverify・integrate / integrateの両ジョブsuccess。
- 同コミットのREG04 `51603329654`、REG05 `51603329928`、REG07 `51603329760`もsuccess。先行する孤立モジュール統合Run `51602881909`もsuccess。
- ただし公開先Pagesの実URL応答、2D→3Dの実描画、Pixel端末FPSは未検証。旧環境不変更。

### 2026-12-24 DEV2統合先の樹木LOD反映確認
- `dev2`ブランチの`dev2/objects/map-studio/viewer.html`をGitHub APIで直接取得し、`tree-lod-20261224-r60`識別子を確認。`dev2`へのビューア反映は確認済み。
- 公開先`yamadayoshitaka/hai-gin-rpg-dev2`の`objects/map-studio/viewer.html`取得は404、Pages実URLも外部取得不可のため、公開実体の反映は未確認。スマホ描画・LOD/FPSも未確認。旧環境不変更。

### 2026-12-24 全資産の選定起点をオブジェクト一覧へ統一
- 方針：共通`registry.json`の全登録資産を`registry.html`の一覧に表示し、選定・状態確認・品質確認・配置画面への移動は一覧起点とする。2Dエディタは選定された有効なマップチップ/ASSYの配置操作、3Dビューアは品質確認を担当する。独立マスタを新設しない。
- `5e6b70f64e0e0ae461f72d49a714ec297b46a653`：一覧の`buildObjectGraph.resolve`成功のみを表示条件にする制限を解除し、無効・削除済み含む全登録資産を状態表示。選定可能なマップチップ/ASSYへ`?assetId=`付き2D配置リンクを追加。既存2Dエディタは当該queryを読み込み、対象の分類と資産を初期選択する実装を確認。
- `36120653500abcd661fcb005e7ae57526f7bf1ea`：マップチップ/樹木の3D品質確認リンクを共通3D品質ビューアへ接続。
- 未検証：修正後CI/DEV2統合・Pages公開・実画面での樹木2種の表示・品質ビューアの実モデル表示。旧環境不変更。

### 2026-12-24 2D配置の共通オブジェクトマスタ必須制約
- 原因：`object-graph.mjs`の`mapPreviewObjects`は登録ID・モデル存在・無効状態を検査する一方、`approved`必須ではなく、未承認候補が2D配置候補/3Dコンパイルに混入可能だった。
- `b2dd6251bddfe89d7bf6432eaa69ddb6b36e3636`：`mapPreviewObjects`で共通registryに存在し、`status=approved`、`approved=true`、`active!==false`かつ非削除/非無効のみ返す。2Dエディタの配置候補・読込済み配置フィルタ・3Dプレビューコンパイルの共通入口として利用。未登録IDは除外する。
- `34a37c705ef002dc0e4c6d10924871f5f88fe734`：オブジェクト一覧の2D選定リンクを同じ承認/有効条件に統一。無効・未承認資産は一覧に状態表示するが選定不可。
- 未検証：CI/統合・Pages反映、既存マップ33本の描画。既存配置の除外・コンパイラ診断のUI通知は別途回帰検証が必要。旧環境不変更。

### 2026-12-24 エリンドル3-5 2D高台拡張
- 原因：既存40x30の地形平均標高約9.32mに対し、追加領域728チップの平均標高が約-0.08mであり、大陸拡張領域が低く平坦。樹木33本の設置標高も0m固定だった。
- `b27229c9cdf2b6a561bcb9a1e95521b65f4e37ef`：`dev2-modules/objects/map-studio/erindor-area-25.json`の既存40x30を保持し、拡張728チップを2D配置データで高台化。旧区画境界から22セルで補間し、外縁15セルで低地へ自然遷移。拡張領域平均標高約8.25m。木33本の設置高さを地形に追従させた。固定3D地形追加なし、共通オブジェクトマスタ登録済みIDのみ維持。
- 検証：JSON構造と728チップ・樹木33本の更新数を確認。未検証：CI/統合/公開、実機での地形勾配・継ぎ目・樹木根元位置。既存端末の2D保存データは初期マスタより優先されるため、公開後の反映操作・差分取り込み挙動も要確認。旧環境不変更。

### 2026-12-24 エリンドル大陸100倍の区画定義
- `cf18436926918113372774cfff476ab07cb00d3b`：`dev2-modules/objects/map-studio/world-hierarchy.json`のエリンドル大陸を1,200x900セル（2m/セル、約2.4km x 1.8km、現行120x90の100倍の面積）として定義。120x90セルの区画を10列x10行の100区画で管理する`continentGrid`を追加。既存2D原本`erindor-area-25.json`は第1区画として保持。
- 制約：未制作99区画を完成扱いせず、オブジェクト一覧未登録の地形を生成・配置しない。2D原本を唯一の編集起点とし、スマホ3Dで大陸全域一括ロードを禁止する方針。
- 残件：99区画の2D配置制作、区画選択UI、隣接区画の境界接続、区画単位ロード/LOD実装、CI・統合・公開・実機検証。現時点では大陸寸法と区画定義のみ実装済み。旧環境不変更。

### 2026-12-24 エリンドル100区画シームレス移動基礎
- `4d7e92c87aed5767f6d841a6a5d5201660125b1e`：`dev2-modules/objects/map-studio/continent-streamer.mjs`を新設。大陸1,200x900セルを120x90セル単位の10x10区画に変換し、現在地周辺の最大9区画を近距離優先で非同期先読み。遠方区画を解放。`loadSector`は呼び出し元が2D原本に接続し、未制作区画はnullとして未配置扱い。自動地形生成・未登録オブジェクト配置禁止。
- `e9ff1464284f29a376873d287673732eb287585e`：区画境界、周辺先読み、未制作区画の非表示、遠方解放のNodeテストを追加。
- 未完了：既存3D sceneへのストリーマ接続、99区画の2D制作、実地形の境界一致、先読み中の表示継続、統合CI・公開・スマホ実機FPS。追加モジュールとテストは作成済みだが実行結果未確認。旧環境不変更。

### 2026-12-24 区画先読み競合防止
- `79d61eddd083563f8ba3f40afcc19001d3a116ac`：区画ストリーマの非同期先読み完了後、移動済みの旧区画を再登録しない世代検査と、dispose後の再更新防止を明示。実行中の古い要求が返っても現在区画の表示データへ混入しない。
- 未完了：3Dビューア統合、2D原本99区画、境界補間、CI実行と公開・実機検証。基礎コードのみでシームレス移動完成とは判定しない。

### 2026-12-25 エリンドル区画先読みの3Dビューア接続
- `27795f37121865395318e6d15b02cb231016dad5`：`continent-streamer.mjs`の並行先読み競合と古い区画結果の混入を修正。
- `89d6827a82b2ee17eeb1626c842e3887fa78c498`：`scene.mjs`から歩行者座標を`DEV2_MAP_WALK_POSITION`で公開し、破棄時に削除。
- `ebb4f608f563a30e4267712d584bfad8b633e9dc`：`viewer.html`で区画先読みストリーマを接続。350ms間隔で区画遷移を検出し、登録済み2D原本`erindor-area-25.json`のみ取得。未制作区画の自動生成なし。ページ離脱時解放。
- 検証未完：CI/統合/Pages公開/実機。先読みした区画をThree.jsシーンへ増減するレンダリング接続、2D残り99区画制作、境界の地形高さ・衝突・テクスチャ整合は未実装。現状をシームレス描画完成と扱わない。

### 2026-12-25 大陸マスタ駆動の区画先読み
- 原因：3Dビューアの先読み対象が`0,0 -> erindor-area-25.json`にハードコードされ、新規2D区画を追加しても認識できない。
- `32a93cde85144f2f5d024a1a2e64b98a9abef9b1`：`viewer.html`の区画ファイル解決を`world-hierarchy.json`の`continentGrid.loadedSector`および`authoredSectors`から読み込む方式に変更。大陸寸法・ファイル名・区画座標を検証し、未登録ファイルは読み込まない。
- `d6e467c2fc40caf057bfb92611f266d154a84f41`：急速な区画移動時の非同期先読み競合に対する回帰テスト追加。
- 残件：Three.jsシーンへの区画メッシュ追加/削除と衝突接続、未制作99区画の2D配置、2Dの`originCells`と3D局所座標の原点整合、CI/統合/公開/実機確認。旧環境不変更。

### 2026-12-25 大陸100区画2D編集UI
- 原因：大陸100倍の定義は存在したが2D編集UIが1区画固定で、未制作99区画を選択・編集できなかった。
- `dd675457891812895f562283609e3c83de44c198`：`dev2-modules/objects/map-studio/index.html`に10×10区画ナビゲータを追加。大陸マスタ`continentGrid`を基準とし、既存区画は登録済み`layoutPath`、未制作区画は`erindor-sector-X-Z.json`の端末内ドラフトとして120×90セルの空白から編集。既存の共通オブジェクトマスタ選定・IndexedDB保存・2D→3Dプレビューを流用。未制作区画のGitHub登録や自動地形生成は行わない。
- `1eeb8d501f30d9f35d0134a5cc921003865de187`：区画ドラフトファイル名の正規表現を修正。
- 未検証：ブラウザ表示、端末保存/復元、3D転送、CI/公開。未実装：端末ドラフトのGitHub大陸マスタへの昇格、隣接区画の高さ/当たり判定連結、3D区画メッシュの動的追加・削除、残り99区画の完成データ。旧環境不変更。

### 2026-12-25 2D大陸区画JSON書き出し・共通マスタ連携
- 原因：未制作区画を端末内で編集できても、2D原本をファイルとして取り出せず、GitHub登録・大陸マスタの`authoredSectors`への昇格につなげられない。
- `f008006f17a939fc65805854dfe501c323dabf1d`：2D編集画面に「区画2DをJSON出力」を追加。登録・承認済み配置のみを対象に、区画の`continentId`、`originCells`、120×90セル寸法、配置をJSON保存。未登録資産混入時は拒否。端末へのダウンロードのみでGitHub自動登録は行わない。
- `53136696852d2f9c858355714aea40e28ae3b0ce`：画面構成マスタに出力ボタンを登録。
- `4334c4a2cdaf297a1911c8dc9e866f2dbbacc1d9`：共通アクションマスタに`map_editor_export_sector`を登録。
- `e7ca3f65cdd686031ada88c0338d5cc94824e889`：画面アクションルータを通してJSON出力を実行。
- 未完了：3D区画メッシュの増減、境界連結、未制作99区画の制作・GitHub登録、CI・公開・スマホ実機確認。旧環境不変更。

### 2026-12-25 3Dプレビュー局所座標と大陸区画座標の修正
- 原因：`viewer.html`は現在表示区画の3Dローカル位置を大陸全体の位置と誤認し、区画1以外でも区画(0,0)を先読みする可能性があった。失敗時の再試行も区画変更待ちだった。
- `fa39959d69039fb49add8487771fa719890eb9e2`：URLの2D区画名を大陸マスタと照合し、区画原点を加算して先読み。非同期更新中の重複要求を抑制し、成功後のみ区画キーを確定。
- `bcc9f4ad73dfa191add7c51e8a47be30635189cf`：`continent-streamer.mjs`に座標変換と大陸範囲チェックの共通関数を追加。
- `617faeac7a6bd4811718216e5445237abb63b942`：3Dビューアは共通座標関数を利用。
- `943e931fdc20707b8aacad420f028f1fa9f54543`：第4列・第5行などの局所→大陸座標、区画境界、範囲外・不正値のNodeテストを追加。
- 未検証：Nodeテスト実行・CI・公開・実機。未完了：先読み区画のThree.js描画と衝突切替、地形境界整合、99区画制作。現状の3Dは1区画プレビューのままであり、シームレス歩行完成とは扱わない。

### 2026-12-25 区画ストリーマの未制作キャッシュと破棄競合修正
- 原因：未制作区画は`loadSector()`がnullを返すたびに再要求され、区画境界付近で無駄な先読みを繰り返す。ページ離脱時の非同期結果復活防止も回帰試験不足。
- `4e9dad9af5ca8017c83faea4d1d841d2661dae48`：`continent-streamer.mjs`に未制作区画の負キャッシュ、dispose後の遅延結果拒否、読み込み済み区画の重複追加防止、リソース解放を追加。
- `0cfbb6a16142077a78db5d26ac4b845b25771bdf`：未制作区画の繰返し取得防止・dispose後の遅延結果破棄のNode回帰テスト追加。
- 設計上の要確認：既存`erindor-area-25.json`の`originCells={x:160,z:60}`と大陸マスタの`loadedSector={column:0,row:0}`は原点が一致しない。旧エリアの相対原点と大陸区画の原点を混同しないよう、3D区画接続前に座標定義を統一すること。
- 未完了：Nodeテスト実行、CI/公開、3D区画メッシュ・当たり判定の動的追加/削除、99区画の制作。旧環境不変更。

### 2026-12-25 第1区画優先
- ユーザー指示により100区画の制作を後回しにし、第1区画の2D→3D表示・歩行確認を優先。
- `d440d76292b1f0f2804c99296586a383a057ca3c`：erindor-area-25.jsonのoriginCellsを(0,0)に統一。既存1967配置を維持。大陸マスタ100区画定義は維持。
- 未確認：統合、公開、実機歩行。旧環境不変更。

### 2026-12-25 第1区画新規制作
- 旧配置の復元を中止。`3ac4f218`で削除済み資産の一覧リンクを無効化。`f76a43ccc`で既承認・有効・実体登録済み地形16種の状態をapprovedに統一し、共通選定から除外される不整合を修正。
- `c820d664`：erindor-sector-0-0.jsonに新規2D配置10926件（地表10800、樹木126）。北部高台、東西森林、中央草原、街道、南部河川。旧配置不使用。河川横断設備未整備。
- `a48c927e`：大陸マスタを新規原本へ切替。旧端末ドラフトとは別キー。旧原本は参照切替のみで物理削除未実施。100区画定義維持。
- 未検証：新規配置のコンパイル、CI、公開、実描画、性能、流水、歩行。旧環境不変更。

### 2026-12-25 DEV2公開検査修正
- 統合run 51617488507成功、統合先registry36件に樹木2種存在。公開要求送信成功。公開workflowは全map_tileに独立textureを要求し、vegetationのGLB材質方式と不整合。
- ユーザー許可により公開専用repo mainのpublish-dev2.ymlを修正（60ae93ec4351bb25867c3c299206bff7ff56dc0b）。樹木near/mid/farの実体・SHA256検査、登録区画原本の存在検査、公開後の区画JSON照合を追加。旧環境不変更。
- 未確認：公開run結果、実機表示。別途terrain regression 51617488517のgrass source texture検査失敗が残る。

### 2026-12-25 ビューア版不一致修正
- 公開run 51629414849は樹木検査を通過したが公開後照合でviewer/bundle mismatch: tree-lod-20261224-r60。scene.mjsはshared-walk-20261224-r59だった。
- `fa56b3e0` scene.mjs、`a53bab9c` viewer.htmlのimport版と期待版をfirst-sector-20261225-r61へ統一。統合workflowでbundle再生成。公開・実機は再確認待ち。

- 公開追跡：統合51629688787、拡張マップ回帰51629688856、公開51629918083成功。大陸マスタ新原本参照確認済み。terrain regression 51629688729失敗、実機表示未確認。

### 2026-12-25 物理ビューアの地形モデル解決
- 実機で草原3Dモデル未登録。viewer.mjsがactiveModelのみ参照し、surface.repoPathと樹木のrevision形式に未対応。
- 5f071ce4：共通mapPreviewObjectsによる地形・樹木モデル解決。0d763205：入口の樹木テクスチャ条件修正とbundleキャッシュ更新。12fcf13e：統合時に物理viewer.bundle.jsも再生成、区画ファイル等をpush対象へ追加。
- 未確認：依存パッケージ解決、統合・公開・実機物理動作。旧環境不変更。

- 統合51631428388：38テスト成功、物理bundleビルドでRapier非公開サブパス参照エラー。c723ed12で公開package entryへ変更。再統合・公開未確認。

### 2026-12-25 構造正常化・旧データ排除
- 旧ファイルのバックアップ複製禁止。Git履歴を使用。共通オブジェクトマスタ→2D配置→3D描画を厳守し、未登録資産・代替参照禁止。
- 1ce68fa6：統合コピーをrsync --deleteへ変更し、原本削除を統合へ伝播。0e077657：旧区画端末保存キーを削除し、現行原本から初期化。新規編集保存は維持。
- 未確認：統合・公開・実機、全不要ファイルの参照監査と削除、物理ビューア表示。旧環境不変更。

### 2026-12-25 一元管理参照制約強化
- e524f493: object-graph.mjsのmapPreviewObjectsからcandidateModel代替参照を削除。map_tileはsurface.repoPathのみ、ASSY子部品はstatus=approvedかつapproved=trueを要求。
- 統合・公開・実描画未確認。旧資産削除、単一2D再構築、全参照監査、検査保護は未完了。旧環境不変更。

### 2026-12-25 一元管理回帰ゲート
- 監査51635412123は63件中1件失敗。registry.htmlの旧graph.resolve検査と一覧表示仕様が不一致。
- 0700794c: 全登録資産の一覧表示を維持し、2D選定許可をmapPreviewObjectsと共通化。c58d6841: 統合前にobject-graph-ui.test.mjsとobject-graph.test.mjsを必須実行。失敗時は統合pushと公開dispatchを停止。
- CI合否、公開、実描画、検査自体の保護、旧資産削除と単一2D再構築は未確認・未完了。旧環境不変更。

### 2026-12-25 DEV2全面再構築（設計先行・受入待ち）
- 依頼により旧MAP_TILE_SEAMLESS/PHOTO系およびそれらに依存する旧地形ASSY、旧区画配置・旧バッチを刷新対象とする。承認樹木2件・その既存生成器/GLB、家具、シャンデリア、人物、建造物、音源、共通マスタは保護対象。Git履歴以外のバックアップなし。
- 基準HEAD df6b930af307f225c833654760b650e3a20d7c2f。現状42件中旧地形候補・正式27件、旧岩山ASSY1件。樹木と他ドメインを除外して監査する。現行CIは旧地形アトラスと区画固定前提があり、そのまま新規資産に適用できない。
- 樹木生成の決定論seed/一括mesh/LOD/GLB/Cycles方式を別の共通自然物生成器に展開。写真由来のcolor/normal/roughness/displacementを新規取得、各LODの頂点形状を変える。水は物理的な屈折面＋川床の写真材質。素材原本のライセンスとハッシュを保持。生成は候補のみ。
- **登録順序: 共通オブジェクトマスタ候補登録→一覧→個別3D・Cycles目視→承認→2D単一原本→3Dコンパイル→公開。** 未承認候補が存在する間は2Dに配置しない。機械テストで視覚承認を代替しない。規約を弱めず旧公開版は全ゲート合格時のみ切替。
- 公開・承認・実機確認はまだ未実施。旧環境変更禁止。

#### 再構築実装・ローカル検査記録（2026-12-25）
- 正確な原本件数46件。旧地形28件（旧写真候補11・旧正式16・旧岩山ASSY1）を削除し、既存樹木2件を含む18件を保護。旧区画50件・旧セクター・旧配置を削除し、エリンドル単一原本（120×90、4m）に集約。独立タイル一覧と旧生成/配置バッチを削除した。
- 新規: unified/engine/nature/{recipes.json,fetch_sources.py,build_nature_blender.py,validate_glb.cjs,stage_candidates.py,release_gate.py}。ambientCG CC0の新規写真由来素材16種、19レシピ、近中遠57 GLBを生成。GLB再インポート後のCycles画像57枚を作成。Khronos検査エラー・警告0、LOD・ハッシュ等検証成功。候補19件のマスタ登録はローカル確認済み。公開用の承認・登録は自動化しない。
- registry.html/viewer.html: 未承認候補も一覧→専用3D（LOD選択）で確認可。2Dと3Dの資産解決は承認済共通グラフのみ。map-studio/compile.mjs,scene.mjs,walk.mjs: 地形変形・三角形対応衝突、自然物・水材質処理。回帰96件成功（ローカル）。CIは新生成.workflows/dev2-nature-rebuild.ymlで候補登録し、dev2-integrate.ymlで承認と単一2D配置の必須ゲートを適用。
- 品質: 57枚の描画生成は確認済みだが、写実性の最終合格ではない。単一2D原本は空。公開環境、スマホ30秒・移動・流水・衝突の実描画は未確認。ゲート適合まで公開切替しない。旧環境不変更。コミット・Actions実行結果は後続記録で追跡。

#### 再構築CI初回追跡・修正（2026-12-25）
- 実装コミット 635461f5b84e7795ce1c682ed38afe09618bb302。生成Run 51641850804失敗: Blender組み込みPythonのNumPy欠落。python3-numpy/python3-pil導入と事前import検証を追加。統合Run 51641850702は不完全な生成件数により安全停止。scene bundle Run 51641850764は同時push競合、再試行を追加。
- graph audit Run 51641850641は旧MAP_TILE_REF_001転送残存および採用済み樹木の旧形式activeRevision欠落で失敗。旧マップ参照先・旧参照生成経路を削除、混合原画像は建造物・人物の出典として維持。採用済み樹木の既存近中遠GLBをSHA256一致のままgenerated配下の承認済ランタイム実体に昇格。承認・モデル内容は維持し、旧候補GLBは生成原本。ローカル監査: 診断0、承認2件ともruntimeReady。候補19件の近LODブラウザ個別ビューア実描画19/19成功、一覧19件表示・2D選択肢は樹木2件のみを確認。Cycles画像は写実目標未合格（特に流水/滝と低木・境界）。自動承認なし。統合・公開・実機確認は未完。

#### 生成・登録成功、視覚承認は保留（2026-12-25）
- CI修正コミット 7afa9785200f6543aefc2cde0caee5b3777fdd1f。生成Run 51642477653成功（Blender/Cycles、Khronos検査、候補登録）。生成成果物コミット f1e4c9d3c05999ad07e24be38f9abedbcf41486e、artifact 17791831485。GitHub原本確認: 共通マスタ37件、自然物候補19件、候補GLB57本、承認0件。採用樹木・その他既存18件維持。graph audit 51642477644成功、scene bundle 51642477709成功、REG04/05/07成功。統合51642477637は候補未登録時点の安全停止、full-engineの生成検査成功・統合のみ停止。旧参照取込テスト51642477624は削除した地形パネルを要求して失敗、建物・人物両ドメインを厳密に要求するテストへ修正。
- 新規 registration/approve_nature.py、dev2-nature-approval.yml: 一覧→登録画面→対象リビジョンの近中遠実描画確認→7項目の明示確認と具体的根拠→画像ハッシュ付き承認要求→GitHub ActionsでGLB検証と正式昇格。画面/アクションの共通マスタに専用アクション2件を追加、非活性候補は品質確認専用アクションのみ許可。削除候補/2D配置/通常ゲーム動作は拒否。ローカル回帰142/142成功、ブラウザで承認画面7項目・初期ボタン無効を確認。未合格資産の承認は実施していない。
- 現段階の阻害: 基準画像レベルの自然な流水・滝・植生・境界表現に達しておらず、合格判定はできない。単一2D配置・人物操作・スマホ性能・公開の実描画は未完了。公開前のゲートは解除しない。

#### 最終実体照合・公開ゲート確認（2026-12-25）
- 承認導線コミット 2d20b6df4c8497bb483d786b5ecc9823f239838f。Run 51643407757グラフ監査成功、51643407641アクション成功、51643407694参照取込成功。統合51643407668は現行候補19件を認識したうえで NATURE_REBUILD_GRASSLAND visual approval missing により統合push/公開前に停止（設計どおり）。別の登録検査51643407785はmaterials.jsonハッシュ不一致および参照投影・部位採寸未確定が原因で失敗、家具等の既存ドメインの未解決事項として維持し架空の承認・採寸を行わない。
- GitHub候補コミット f1e4c9d3 の近LOD GLB19本を取得して、共通マスタのSHA256と全件一致を確認。GitHub実体を用いたローカルChromiumの個別3D表示19/19、2D選択肢は承認済み樹木2件のみ、GitHub生成Cycles近LOD画像19枚の目視確認済み。流水・滝の造形と植生・地形継ぎ目は写実性の要求未達。視覚合格は0件。公開とフィールド構築は未完、旧公開内容を変更していない。

#### DEV2自然物の原因修正・対象限定再生成（2026-12-25）
- 最新原本HEAD 20b2c49a1a8effd630c82aec0f2e1bdeb5afbf68。前回統合停止は未承認草原の公開ゲートであり、2Dへの混入ではない（2D配置0件）。椅子登録検査のmaterials.jsonハッシュ不一致は現行WOOD_DARK_OAKのbaseColor/normal実体SHA256を照合して登録要求の材質ハッシュだけ更新。投影、原画領域、部位採寸の3件は未確定のまま厳格に停止、既存家具の形状・承認は変更しない。
- nature/build_nature_blender.py: 滝の水が岩壁の背後に隠れる原因を修正。岩形状と同じ変動を用いる前面の流水面、細い白泡筋、屈折・粗さを修正。低木はLeafSet001の写真色と透過マスクを合成し、枝に接続した曲面葉の束と枝を生成。従来の葉の矩形写真切り出しを廃止。流水normalのUV軸を上下・高低差方向に揃え、scene/viewer版r63。実フィールド流水は未検証。
- 今回の変更レシピはriver/waterfall/shallows/shrubだけ。recipes.jsonのrevisionKeysを生成入力とし、validator/stageも対象限定に対応。15候補、既存18資産の原本を再生成・変更しない。全件再構築は明示dispatchのみ。release_gate.pyに昇格済みGLBと承認リビジョン・7項目・根拠・3枚画像ハッシュの一致を必須化。自動承認・不正承認を拒否。
- ローカル12 GLB/12 Cycles実描画、Khronosエラー0警告0、142回帰成功。視覚確認: 低木の葉/枝・滝の水の可視性改善。ただし自然な流体・水しぶき、植生と地面全体の写実目標は未到達。承認0件、2D配置0件、統合/公開未完、旧環境不変更。CI実行結果は後続追記。
- 実装SHA 98e8a4014e84c174d72b8b6a24b27a0874158186。生成Run 51644971907。統合Run 51644971966は未承認草原で安全停止（2D混入なし）。map preview Run 51644972000成功、scene bundle Run 51644971959失敗: 同一scene.bundle.jsを別のesbuild設定で二重生成したpush/rebase競合。dev2-map-scene-bundle.ymlを廃止し、依存ソース変更を網羅するdev2-map-preview-build.ymlに一本化、統合と同じThree 0.180.0/esbuild 0.25.12/minify/ES2022に統一し、構文検査と安全再試行を追加。旧環境不変更。

- 一本化コミット f987b6b5c970ceac1fc623468e8f2a74922d7119、map preview Run 51645219340成功。対象限定再生成Run 51644971907成功、artifact 17791399034、候補コミット 14499cf2a353ea8f949de3cf82fe8520e28e9a9b。GitHubマスタ前後差分はriver/waterfall/shallows/shrubの4件のみ、残り33件不変、追加削除なし、19候補は全件未承認。ローカル実ブラウザ近LOD4/4表示、一覧19件・2Dは承認樹木2件のみ。登録検査Run 51644971951は材質ハッシュエラー解消、投影/領域/採寸3件の未確定により停止。統合Run 51645219283も未承認資産保護を継続。新規候補の写実性・全フィールド品質は未合格、公開していない。

#### エリンドル単一区画の再構成（2026-12-25）
- 原本HEAD e0e4c38ed62f296b3100ed0f6e15bf4c07d7105e。旧地形・区画は復活させず、既存の唯一の2D原本 map-studio/erindor-field.json に地理設計のみ追加。480m×360m、4mセル、120×90。街道の曲線、南北方向の連続する川と砂岸、4森林、2花畑、丘4箇所の高低差を決定論的に構成する。地形角の高さを共通関数から計算し、川の下り勾配・道路と河岸への障害物混入を検査する。滝・橋は本区画には未配置。
- 計画: 地表10,800セル（草原7,324、砂180、川90、森林地面2,402、花畑599、街道205）、自然物259件（低木53、岩59、針葉樹68、草12、広葉樹67）、計11,059件。新規9種類は未承認。樹木2種類は採用済み。計画役割は資産IDではなく実際のエディタ配置でもない。未承認資産を含む正式配置は0件。
- field-construction.mjs / construct-field.mjs: 共通オブジェクトマスタの承認済み意味属性を一意に解決し、既存の2D→3Dコンパイラで全件整合検査する。未承認・欠落・重複があれば書込せず停止。承認ワークフローで全必要役割が解決し原本が空の場合のみ自動実配置する。既存ユーザー配置は自動上書きしない。別マップ、資産ID固定、資産マスタ変更、候補の自動承認なし。
- field-construction.test.mjs と全回帰146/146成功。合格時の11,059配置のコンパイルはメモリ内の合成テストのみ。実マスタでの適用拒否と原本変更なしを確認。dev2-nature-approval.yml / dev2-integrate.yml に検査を接続。旧環境・既存良品は不変更、公開ゲートは19種全件の品質承認を要求するまま。実2D配置・3D描画・人物操作・スマホ負荷・統合/公開は未完。CI結果は追記する。

- 区画再構成実装SHA 52762b6069ea6edae51103abc74c3849d63766d6。GitHub Actions 51646951651: 新規地理構成テスト4/4成功、未承認草原 NATURE_REBUILD_GRASSLAND visual approval missing で統合停止、Pages公開ステップskip。REG04 51646951655、REG05 51646951758、REG07 51646951606 は成功。正式配置0件のまま。未合格の承認は行わない。

#### オーナー明示承認・一区画の正式配置（2026-12-25）
- 原本HEAD 94288e424528d2d770af9e0338288574b20e7dfd。ユーザーの明示指示「承認していいよ」により、直前の一区画に必要な新規9種に限定して現行リビジョンを採用。全27 GLBのGitHub実体SHA照合、Khronos検証0エラー0警告、写真PBR・Cycles近中遠27枚目視、個別3Dビューア27/27表示成功。412×915のローカルChromium個別読込476～3446ms。LODポリゴン削減、地表relief境界ゼロと衝突属性検査成功。前回のFF15級写実目標未達という所見は維持し、個別採用の判断はオーナー承認として記録。実機性能や実フィールド品質まで合格とはしていない。
- 既存approve_nature.pyの正規処理で承認し、27本の既存GLB実体を同一Git blobで正式パスへ接続、registry.jsonと唯一の2D原本erindor-field.jsonを更新。承認要求と現行画像ハッシュ・観察根拠はdocs/design/reviews/DEV2-NATURE-FIELD-APPROVAL-20261225.jsonに保管。正式配置11,059件、承認済みのみ・一意解決・既存コンパイラ検査成功。既存採用樹木・人物・家具などおよび残10候補は変更なし。field-constructionテスト4/4成功。公開ゲートの残10種承認条件は変更しない。3D実フィールド描画、人物操作、実機負荷、統合/公開は別途結果記録。

- 正式承認・配置コミット d7e15b6973998a2ee6854951908bc04c52ad4cd5。GitHub Actions graph audit 51647958256成功、REG04 51647958288/REG05 51647958241/REG07 51647958244成功。統合51647958246は新地理構成テスト4/4成功後、今回対象外の石畳 NATURE_REBUILD_COBBLESTONE visual approval missing で安全停止、Pages公開skip。残10候補は未承認、ルール緩和なし。
- ローカルChromium（390×600、SwiftShader）で正式2D原本から3D画面描画、登録剣士PERSON_ENVELOPE_EXPERIMENT_001、地形と左下スティック実表示。2D配置可能マップ資産11種、歩行座標(242,182)→(242,180.95)を確認。GPU shader v19実コンパイル、登録地表99/99メッシュのPBRブレンド、歩行セル10,800/10,800。初期化8.456秒（ローカル2D遷移含む）、デスクトップソフトウェア描画の画像取得は30秒タイムアウト、モバイル寸法では画像取得成功。実描画画像 SILVER_REIGN_DEV2_Erindor_approved_field.png。目視で遠方地表格子状の線と低い写実性、2D側の素材区別不足を確認。スマホ実機性能・樹木衝突・流水・LOD切替は未合格/未確認、公開未実施。ローカルのsource-revision.txt 404は公開元情報ファイルのないローカル環境に限る。旧環境不変更。
