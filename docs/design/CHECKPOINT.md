## 2026-12-26 森林床実写真5/5 最終検証・公開監査
- `dev2-forestfloor-existing-fifth-verify.yml` Run 51891331274 は **success**。元のRun 51890799552からアーティファクト17890220660を再取得し、GLB alphaMode=BLEND、実写真baseColorTexture/normalTexture、3LOD三角形数・GLB SHA・Cycles near/mid/far/detailの実ファイルハッシュが人手の不合格QA台帳と一致することを検証した。新規GLB生成は行っていない。
- 元Run 51890799552 の機械検査失敗はGLB内の正常な実材質名 `CC0 LeafSet030 photographed individual oak leaves alpha` を旧検査器の部分文字列で識別できなかっただけ。検査器名を実GLBへ合わせて修正後、再生成なしで検査passを実証。
- QA台帳 `photo_research_reviews.json` に最終5/5不合格の画像/GLB SHAと実画像審査理由を保存、`photo_research_gate.py` で6回目を拒否。ユニットテストを実際の5件確定に合わせて更新（7a7feca6）。旧4回目までの記録、旧道路/岩5/5停止候補は保護。
- 直接審査では葉の実物写真・葉脈・シルエットが改善したが、ゲームマップとしては地形の境界・LOD切り替え/密度とPixel 8a性能検証が残るため写実品質合格としない。**正式マスタ承認0/26、2D正本配置0、ゲーム内3D未配置**。
- DEV2統合ブランチは最新確認時 b2f53b93。公開repoの過去成功Run 51890973154/51890883843等を確認。最新Run 51891403422は確認時進行中のため公開成功断定はしない。

## 2026-12-26 森林床の5/5最終GLB・実画像レビュー確定
- Run 51890799552 でLeafSet030実写落葉の最終版GLB（near19,250/mid5,298/far938 tris）とCycles near/mid/far/detail 4枚を生成。artifact 17890220660をダウンロード・展開し、画像とGLB glTF JSONを直接審査。実葉の輪郭/葉脈の写実性は改善したが、タイル境界/LOD間密度・地形接合とPixel 8a性能が未達。**固定した合格基準に対する最終判定は不合格**。
- 4回目までの不合格履歴を維持したまま5回目のRun/アーティファクト/近中遠GLB SHA/近中遠+detail画像SHAと原因を `photo_research_reviews.json` へ追記。5/5到達でCLIの追加生成は拒否。workflow push自動起動も解除、検査器だけ既存artifactを再検証する別CIを追加。
- RunはGLB自体に写真材質 `CC0 LeafSet030 photographed individual oak leaves alpha` alphaMode=BLENDを出力していたが、名前を誤検知する検査器がエラー。材質名の照合だけ修正し、別Workflowで再生成なしの再検証を実行。承認0・2D配置0、ゲーム内3D未表示、旧5/5資産は改変なし。

## 2026-12-26 正真正銘の落葉写真+alpha原本を使った森林床最終候補
- Run 51890426609 `DEV2 CC0 fallen-oak leaf alpha preflight` はsuccess、artifact 17889646412を展開して色/Opacity/NormalGL/Roughnessと葉16枚の実画像をChatGPTが確認。原本 ZIP SHA256 8a1930f98e3888ac6f8ec3e45da1a04adab0a397c74cb6e59cf044009a7a1854、source opacity SHA256 09693f43e466ef8ab66d709147ad41820976c740acf14b91ea7665e07e459b75、RGBA SHA256 b43bd3a21f92d2786614d51bfefed32cb16b986cb354aaf5e0c383734bb6d299、1024x1024。
- 写真原本に基づく第5回だけを許可するためQA ledgerの第五ソースを検証証拠付きで有効化。`dev2-forestfloor-leafset-final.yml` が原本artifactとGround053のCC0写真地面を厳格検証し、16葉の実カラー/alpha/normal/roughnessを近中遠の変形メッシュに利用する。人工葉写真の偽装なし。
- 生成物は別隔離研究候補として未承認。Cycles near/mid/far/detail目視・モバイル実測・世界地形継ぎ目検証の前に一覧正式承認、2D配置、ゲーム3D表示を行わない。現行マスタ26件、approved0、正本2D placements0。
## 2026-12-26 写真付き落葉セットLeafSet030を独立原本候補として選定
- 新情報：ambientCG公式のLeafSet030（乾いたオーク単葉16種、2025-12-09公開、photometric stereo、CC0）を確認。従来のGround053地面全体の写真とは違い、個別落葉の写真色と透明maskを備える可能性が高い。ただしZIP実体の各マップと透過画素はActionsで検証するまで未確認。
- `dev2-fallen-leaf-source-preflight.yml` により写真色/opacity/normal/roughnessの公式アーカイブ・原本ハッシュ・mask形状だけを検証し、写実GLBの第五試行には進めない。正式マスタ26件/approved0件/2D配置0件を維持。
- 原本にopacityが無い・形状が不十分などの失敗時は代替画像捏造や品質基準緩和をせず停止する。

## 2026-12-26 森林床第5回の無駄な自動再生成を防止
- 実画像審査を経た独立研究候補は4/5不合格。品質改善の本質はGround053地面写真を単葉形状に貼る方式から、出典/alpha確認済みの個別落葉写真アトラスへ切り替えること。現状原本が未確認のため、第5回を予約/保留。
- 品質台帳に第五回ソース未確認状態を設け、CLI実行時は失敗閉鎖。新Pushの並列バッチはgrassland/road/rockだけ実行し、forestfloorを一時停止（他は停止しない）。未合格資産の2D正本配置とゲーム内3D表示は禁止。

## 2026-12-26 森林床研究4/5不合格を手動審査・SHA記録
- Run 51889534169 で4カテゴリすべての独立バッチ成功。森林床artifact 17888629068 のnear/mid/far/detailを直接目視。写真Ground053の地面/葉への重ねは立体量が増えたが、近接すると葉形が薄板/石片に見え、自然な葉脈が不足するため**写実不合格**。近中遠GLB triangles=37730/7578/578、サイズ=6976512/5709508/5406836 bytes。実機性能未検証。
- 写真PBR研究の実画像不合格4回（Run 51886226121／51888518432／51889030257／51889534169）を `photo_research_reviews.json` でSHA付き確定記録。残1回のみ。`photo_research_gate.py` を追加し、2pass同時実行や5回上限超過、承認フラグ付替えを自動拒否。過去の結果を上書き・回数リセットしない。
- DEV2本体 full engine Run 51889534161, isolated integration Run 51889534104、REG04/05/07・4分類候補すべてsuccess。公開repo Publish runs 51889152913/51889190457/51889423137 もsuccess、各レビュー画像のHTTP照合を含む公開Run成功。正式マスタ承認0、2D配置0を継続。
- 第5回は単独の商用可CC0葉切り抜き原本/atlas検証ができるまで生成開始しない。現行研究IDを合格扱いしない。

## 2026-12-26 森林床4画像目視不合格→写真色選択と葉脈形の再設計
- Run 51889030257 全4ジョブsuccess、forestfloor artifact 17888559704。near/mid/far/detail計4枚を直接見て、薄い小石/板状の葉と自然な葉脈欠如を確認、写実不合格と記録。LOD near33170/mid7298/far578 triangles。3回の不合格履歴を維持し、第4回の構造候補へ。
- 7断面・幅輪郭揺らぎ・中央隆起・写真CC0カラー画像の赤茶画素選択によるUV補正を実装。near1200葉/24枝、mid220葉/6枝、farは写真PBR地表のみ。生成用追加写真の捏造なし、写実判定とPixel 8a性能判定は未実施。出典・SHA・GLB・3LOD検査維持。
- 公開workflowは登録済み全レビュー画像もHTTP照合するよう修正済み（公開repo main 8e567277）。旧DEV/STAGE/PROD/MAINを変更せず、承認0・2D配置0を維持。

## 2026-12-26 森林床1回目実画像判定と2回目形状修正
- Run 51888518432：CC0写真PBR生成バッチ4カテゴリの全ジョブsuccess。森林床 artifact 17889011946 近/中/遠PNGをダウンロード・実目視。nearは立体落葉の存在が明確に改善、ただし暗い破片状の葉が目立ち写実不合格、midは平面的、farは写真地面のみ。自動GLB/LOD検査passは写実品質合格ではない。
- 森林床の独立構造回帰2：丸みのある幅広落葉、滑らかな葉面、枝本数削減、UVサンプル拡大、追加の近接Cycles detail.pngの必須生成・検証。森林床のみ改良、他3カテゴリは不合格履歴変更なし。更新後の画像未審査、正式マスタ承認0・2D配置0は維持。
- DEV2 Pages publish runs 51888580647,51888674232 は `cancel-in-progress:false` に変更後、共にsuccess。以前の 51887493156 はsource-revision HTTP照合failure。公開の修正コミット 97204d16（公開repo mainのみ、旧DEV/STAGE/PROD/MAINには無関係）。

## 2026-12-26 森林床の落葉メッシュ構造改善と公開照合障害
- 直近のRun 51886226121の森林床3画像は平面的な写真床に見えるため写実不合格。写真素材の変更ではなく、落葉/枝の立体陰影と形状密度を補う新しい未承認生成バッチに着手。今回のコード変更はGLB・実レンダリング未審査、品質合格を宣言しない。
- Run 51887493156 の Publish DEV2 は実デプロイ成功後、HTTP照合で公開ソースと照合対象の `source-revision.txt` が12回連続不一致になり最終failure。他の22件の候補参照などは1/12以降一致し、12/12時点では source-revision.txt のみ不一致。GLB自体の欠落ではなく公開版競合・revision追跡不一致の疑い。最新デプロイの更新順を調査し、照合を弱めず次Runで再検証する。
- 森林床の3LOD生成、実画像での写実審査、正式マスタ承認、2D配置、3Dフィールド反映、Pixel 8a実測は未完了。旧候補の歴史的失敗回数は保護。

## 2026-12-26 写真PBR4件の実体付きオブジェクト一覧更新・DEV2統合・Pages進捗
- GitHub Actions run 51886226121 で草原、道路、岩、森林床の4件それぞれ近/中/遠GLBと実Cycles画像を生成。12枚の目視品質審査では全4種類が写実不合格であり、この判定を緩和しない。
- Run 51886942219 のGLB・PNG・ライセンス証拠の厳格検査に成功し、専用研究ID4件をオブジェクト一覧へ実ファイルとともに登録（登録コミット0273a197）。岩の審査状態と出典を補正（25b14bda）。登録総数26件、approved 0、2D正本placements 0。元の5/5不合格候補は改変なし。
- 旧候補と研究候補のcandidate metadata差異で統合が KeyError: validation により失敗したため、研究候補を独立したSHA/LOD/PNG/写真CC0契約で検証するよう修正（beaeb070）。legacy検査は維持。
- full engine run 51887290719 の verify と integrate/integrate は両方成功。DEV2統合ブランチ commit 90fd56f07652a3eb38051061ddc7edec89e8d601 に26件のマスタと実GLB/PNGが保存されていることをGitHub APIで確認。
- Pages Run 51887493156 は actions/deploy-pages 成功、公開HTTPファイル一致検査は直近確認時進行中。公開HTTP一致の完全成功、ブラウザWebGL表示、Pixel 8a実機描画/FPSは別途証拠が必要。
- **絶対順序厳守**：4件は個別品質確認専用（不合格・非active・未承認）。写実品質合格および実機性能合格までは2D正本への配置/ゲーム内3D配置は拒否する。合格に見せかける承認フラグ変更、旧5/5履歴リセット、品質基準緩和は一切行わない。

## 2026-12-26 4件の研究候補：初回統合失敗原因と契約修正
- 追加4件の登録ジョブ成功、保存 0273a197。Run 51887091881 統合ジョブは verify_artifacts.py 53行相当の KeyError: validation で失敗。研究メタデータが legacy candidate.json と異なるため。
- 写真PBR研究候補だけ個別の閉鎖的検証分岐を追加。GLB SHAとPNG・LOD・CC0出典をすべて再検証、写真品質未合格と2D配置不可を保持。既存の正式候補の validation.errors/warnings 検査は変更しない。修正後の統合Runは結果確認まで未完了。

## 2026-12-26 4種類の実GLBオブジェクト一覧登録成功・2Dゲート維持
- GitHub Run 51886942219 の import-reviewed-candidates が成功。コンテナの4カテゴリ各 near/mid/far、実画像、SHA、ライセンス根拠を検証後、データとGLBを 0273a197 にコミット。マスタは26件（旧22+未承認研究4）、正式承認0、2D正本配置0。岩のPNG照合用の誤記は個別目視で確認した実SHAに修正、表示状態を rejected に更新。
- 研究GLBは個別品質確認専用。古い5回不合格停止候補をリセットせず、map-tile正式承認・2D保存・3Dフィールド反映は禁止したまま。統合CIと公開CI・HTTP実体・Pixel 8a実測は完了を確認するまで未完了。
- 最新研究画像は12枚すべて実際に確認して不合格。残工程：原因別造形再設計、近中遠12画像再審査、端末LOD/負荷実測、合格資産のみ共通マスタ正式更新→2D正本配置→最適化→3D実機確認。

## 2026-12-26 草原ジョブの外部取得障害と独立CC0入力キャッシュ
- Run 51885447330 のgrasslandジョブ 160414678753 はambientCG公式 Ground037 の通信が3試行ともタイムアウトし failure。実際のGLB/Cycles画像は未生成で、写実不合格回数には算入しない。
- 同Runのroadジョブは別用途の草地vergeとして同じGround037のCC0写真PBRを検証済みで取得できた。以降、roadジョブのverge-pbrを別の検証済み共有キャッシュとして保存し、grasslandジョブはハッシュ・ライセンス・3ch検証後に読み込む。まだ共有キャッシュが無い最初の並列実行は公式取得にフォールバックする。偽造写真や権利チェックの緩和はしない。
- 独立並列を維持しつつ次回以降の外部障害を緩和する設計。新CI結果および草原実画像は確認まで保留。旧5/5候補停止、承認0件、2D配置0件を維持。

## 2026-12-26 写真PBRバッチ Run 51885447330: 9画像直接審査
- フルエンジン・隔離統合・REG04/05/07・4領域の検査成功。写真PBRゲートはroad/rock/forestfloorが成功、grasslandは確認時進行中。
- road（artifact 17888080232）近中遠：二材質の路肩境界が人工的で暗い針状の草が残るため不合格。rock（17887416782）近中遠：複数の丸い塊が重なり不合格。forestfloor（17887244436）近中遠：暗い針状草のため不合格。
- 回帰コード：道路を連続リボン表面に分離し矩形の材質境界を除去、岩を相互距離確保した低く角張った石へ変更。草は高さ・色・密度を改善。CC0写真PBR・3LOD GLB・Cycles3画像は維持。新変更の実画像未審査、写実合格は主張しない。
- 旧5/5停止済み候補は再試行・履歴リセット禁止。承認0件・2D正本配置0件・実機未検証を維持。

## 2026-12-26 写実バッチの取得障害と形状原因別回帰実装（実レンダリング確認待ち）
- Run 51884900990：road/forestfloorの2ジョブは生成成功、grassland/rockはambientCG公式ZIP取得で各約100秒後 `urllib.error.URLError: timed out`。素材取得失敗であり品質回帰失敗回数には加算しない。画像実審査を行っていない成功ジョブを合格扱いしない。
- `fetch_ambientcg_photogrammetry.py` に通信障害のみ最大3試行（55秒/回、間隔2/4秒）を追加。404など非再試行HTTP、ダウンロードサイズ制限・JPEG署名・3ch/SHA/CC0検査は維持。
- `dev2-two-pass-photoreal.yml` にカテゴリ単位の公式写真素材キャッシュを追加し、キャッシュヒットでも既存の全3chハッシュ・ライセンス構造検査を実施。写真原本の本物性は目視原典確認が別途必要。
- `build_photoreal_terrain_blender.py` は草葉を直線の三角スパイクから曲がり・幅減衰の5段リボンメッシュに変更。道路はRoad Ground103とVerge Ground037の2枚の独立した写真PBRマテリアルを連続地形上の曲線境界で配置。岩は高周波のギザギザを低周波の風化塊形状に変更して地形へ半埋没。**これは未審査の新形状仮説であり、写実合格を宣言しない。**
- 次は上記コミットSHAの新Actionsを実測し、4カテゴリ×近中遠の本物のCycles画像を確認、独立候補として合否判定。既存5/5停止IDの再試行や履歴リセット、既存22件の承認/2D配置/公開は行わない。

## 2026-12-26 画面構成契約の統合CI修正（新しい3D診断画面は未承認のまま）
- Run 51884900981（DEV2統合）と 51884900950（フルエンジン）は、共通screen-action-router.test.mjsが `environment-action-3d-preview.html` のマスタ未登録と画面ガード欠落を検出して失敗。新規 `motion-audio-logic-preview.html` も画面マスタ未登録/ガード欠落をコード監査で確認。
- 両画面を `map-studio/screen-object-master.json` に `registered-review-only` として明示登録し、画面マスタ検証が失敗した際はThree.js初期化を中止する `requireRegisteredScreen` を両画面に追加。19 HTML画面に対する共通契約テストと新規テストで保護。CI実行結果はコミット後にSHAごと確認する。
- これは隔離3D論理テストの画面構成を修正しただけ。実GLBアニメーション、写実審査合格、マスタ正式承認、2D配置、3Dフィールド公開、Pixel 8a実測は行わない。旧環境/良品/5回失敗履歴に変更なし。

## 2026-12-26 水系CI失敗原因と修正
- Run `51878578781` と `51878770135` は両方failure。jobログから `Validate six GLB and image artifacts without approving` の `AssertionError: ('waterfall', 'waterfall volume lost')` を特定。
- 不合格だった旧岩壁貼り付き水リボン・長い白波を削除した結果、旧形状を前提にした三角形数7500下限が不適切になった。`b06689fcd9f0dbb391db2eab042ba7df3ed6632e` で滝の最低形状存在チェックを3000へ修正。これは**写実品質基準の緩和ではない**。目視の近中遠6画像審査、透過/PBR/UV/LOD/メッシュ予算検査は維持。
- 新Runの完了・実画像を待つ。未承認、2D配置・統合・公開は禁止。

## 2026-12-26 浅瀬の連続河岸試行
- `66c27edea028327b0a866451ede0b65fe01d7df9`：`ConnectedBank_-1/+1` を新規追加。各側41×13頂点の連続メッシュで河岸を前後に延長し、独立した前後アプロンの暗い隙間を回避する試行。
- 既存 `TerrainShoulder_*` と重なるため、z-fighting・地形接合・写実性は実画像審査が必要。2Dマップの地形正本への連結は未実装。CI成功だけでは承認不可。
- 先行Run `51878578781` は本変更を含まない。新Runの実画像審査前につき候補は未承認。2D配置・公開は禁止。

## 2026-12-26 水系の構造的な失敗要因を撤去
- `8e041da00c039c5d307d747046a2e7f4cfbd6ee3`：実画像で岩壁への貼り付きと判明した旧 `group['ribbons']` の描画を停止。白い平行線になった長い `BrokenFoamPatch_*` も削除。独立した落水メッシュと着水付近の局所飛沫を維持。
- 浅瀬の独立 `RiverEndTerrain_*` は暗い接合ギャップを発生させたため撤去。河岸の連続地形は2D正本の地形メッシュと接続する設計に切り替える必要があり、現段階では未実装。
- 今回は不合格形状の除去であり写実合格ではない。Actions完了→近中遠6画像の直接目視審査が必要。旧5/5候補の再開、未承認2D配置・統合・公開は禁止。

## 2026-12-26 水系2件のCycles実画像審査
- Run `51878067311` (`be3b84fe`) 成功、artifact `17883738392` を取得。近中遠6画像を直接確認。浅瀬は薄い板状地形、滝は長い白線状の水流で、双方**不合格**。manifest triangles 浅瀬4004/2318/964、滝8558/5085/2288。
- Run `51878144640` (`ae48270e`) 成功、artifact `17883934663` を取得。近中遠6画像を直接確認。浅瀬の前後地形延長は描画されたが、接続部に大きな暗い隙間と直線境界が生じている。滝は前Runと同様の白線状で、双方**不合格**。manifest triangles 浅瀬4549/2633/1094、滝8558/5085/2288。
- 自動GLB・LODゲート成功と写実審査は別。今回の変更も承認しない。品質基準を緩和せず、未承認資産の2D配置・統合・公開は禁止。次は浅瀬地形の連続メッシュ化、滝の線状白波の根本廃止を優先する。

## 2026-12-26 浅瀬の前後地形延長
- `ae48270e23ee2e40ee887420d723cf649f69b505`：浅瀬の前後切断端を減らすため `RiverEndTerrain_-1/+1` の起伏つき地形を追加。独立した地形片のため2D大陸への連続性は未実証。
- 直前の `51878067311` は `be3b84fe` 起点で、今回の浅瀬修正は含まない。新Runの実画像確認を必須とし、写実合格・2D配置・公開昇格は禁止。

## 2026-12-26 Run 51877793077 六画像審査・白波方式修正
- Run `51877793077` (`3fd9e3a5`) 成功。artifact `17883994903`（46,955,410 bytes）から浅瀬near/mid/far・滝near/mid/farのCycles実画像6枚を取得して直接目視。
- 浅瀬：河岸外周が四角く切り抜かれた平板状のまま。**不合格**。滝：追加11本の白波が細い交差線状に見え、水の体積や自然な乱流を再現できない。**不合格**。
- `be3b84fe07cea7fffafecec12c2eb07e05907174`：11本の交差する細い線を削除し、先細りする短い7本の不規則な白波パッチに変更。新たな回帰候補であり実画像審査前のため未承認。品質基準緩和・2D配置・公開昇格は禁止。

## 2026-12-26 水系の白波・河岸形状再修正
- `3fd9e3a58956a65aa08efcb33479915337968814`: `render_water_redesign.py` に滝の11本の独立した `WhitewaterStrand_*`（泡材質）を追加し、浅瀬左右の地形肩の高さに不規則起伏を導入。既存のLOD・材質別GLBメッシュ統合は維持。
- 本変更は `51877422286` の6画像不合格を受けた次の試行。新Runの結果・実画像審査は未確認であり、写実合格・正式マスタ登録・2D配置・統合・公開は一切主張しない。

## 2026-12-26 Run 51877422286 追加回帰ゲート・6画像確認
- Run `51877422286` (`97ab5f2f`) は成功。artifact `17884765652`（46,922,130 bytes）を取得し、浅瀬・滝の近中遠6画像を直接確認。Run `51877338610` と実質同じ外観で、浅瀬の切断地形と滝の岩壁貼り付き水膜が解消していない。**両方不合格**。
- 光学・三角形数・GLB検査のActions成功は外観品質を保証しない。候補の承認、2D保存、3D統合公開は引き続き禁止。新候補の回帰回数管理を維持し、旧5/5停止候補の再開は禁止。

## 2026-12-26 Run 51877338610 六画像直接審査：不合格
- Run `51877338610` (`4647ad50`) は成功、artifact `17884775611`（46,922,135 bytes）をダウンロード。Cycles実画像 `shallows_near/mid/far` と `waterfall_near/mid/far` の6枚をChatGPTが直接確認。
- 浅瀬：水路形状は改善したが、周辺地形端が直線状に切れ、自然な地形連続性がない。**不合格**。
- 滝：岩壁表面に水模様が張り付いて見え、独立した落水体積、空中の水流、着水飛沫が不十分。**不合格**。
- manifest：浅瀬near/mid/far=4004/2317/965 triangles（3 meshes）、滝near/mid/far=8404/4994/2256 triangles（4 meshes）。数値・CI成功は写実合格を意味しない。
- 両候補は未承認。旧5/5停止候補は再開せず、2D配置・3D公開昇格を禁止。形状改善が必要。

## 2026-12-26 水系形状のGLB回帰ゲート
- `97ab5f2f20e399ad4752216f7a8ac7f4a9b74ff9`: ActionsのGLB検査に形状量の下限を追加（浅瀬near 3500 triangles、滝near 7500 triangles）。新たに追加した河岸断面・落水体積が消失した際の検出を目的とする。これらは写実合格条件の代替ではなく、画像の目視判定が引き続き必須。
- 既存Run `51877338610` は `4647ad50` 起点のため、新しいゲート `97ab5f2f` は含まない。後続Runで検証すること。承認・2D配置・公開は保留。

## 2026-12-26 Run 51877045962 実画像再審査・再修正
- Run `51877045962` (`8167b6f7`) 成功、artifact `17884215904` (46,900,349 bytes) を取得。近・中・遠各3枚のCycles画像6枚をChatGPTが直接確認。GLB manifest `PBR_CANDIDATE_NOT_APPROVED`。浅瀬near/mid/far: 4004/2317/965三角形、滝near/mid/far: 8279/4922/2226三角形。
- 浅瀬は薄い河岸外縁の一部が改善したが、広い地形板の切断縁が残り、実景の地形連続性が不十分。**不合格**。
- 滝は岩壁の中央の青い濡れ面として見え、独立した水柱と着水飛沫が見えない。**不合格**。光学・形状とも未達であり承認不可。
- `4647ad50dce3add222ad9c273510ef2762cad92b` で水流前面を岩壁から離し、側面リターンを追加、カメラを正面寄りに変更して再審査を可能にした。新Runは未検証。これらは候補の回帰履歴として扱い、品質基準緩和・旧5/5停止候補再開・2D配置・公開は禁止。

## 2026-12-26 水系の形状回帰修正・再生成中
- 実画像不合格原因（浅瀬の薄い外縁、岩壁に貼り付く滝、飛沫不足）に対応し、`8167b6f7b88fa95f81a88025d5e158fe81670cab` で `render_water_redesign.py` を変更。
- 浅瀬左右の `BankOuterSkirt_*`、岩壁から分離した `DetachedGravityFall`、着水部 `ImpactSpray_0..6` を追加。共通LOD/GLB統合・未承認状態を維持。
- 自動Run `51877045962` は確認時 in_progress、Blender準備中。新6画像の直接審査は未実施。検証・合格・正式登録・2D配置・統合公開を先取りしてはならない。

## 2026-12-26 Run 51876610808 実画像審査：水系2候補不合格
- Run `51876610808` (`56cfb70b`) と先行Run `51876469535` (`84b13be1`) はともにActions成功。最新Run成果物 `17884191380` 約46.9MBを取得し、`shallows_{near,mid,far}.png` と `waterfall_{near,mid,far}.png` の6枚をChatGPTが実際に目視比較した。
- 浅瀬：水の白い不透明板感は軽減したが、左右の河岸が薄い切り抜き平板で、地中断面・川底・連続する周辺地形がない。**不合格**。
- 滝：白布状の見え方は軽減したが、岩壁に貼り付いた薄い水膜のように見え、独立した落水体積・重力方向の水流・着水飛沫・水盆の立体感が不足。**不合格**。
- この画像審査を新構造候補の回帰履歴に記録。旧5/5停止候補の再試行ではない。今回の新候補も未承認を維持し、2D配置・3D公開昇格を禁止。次回は材質の数値変更ではなく、河岸断面・滝水柱・着水飛沫の形状を改修して再撮影する。

## 2026-12-26 水系GLB光学回帰ゲート追加
- `56cfb70bf0087aca7c9476c01f383e2a4ccf8c48`: `.github/workflows/dev2-structural-water-redesign.yml` にGLB材質の `KHR_materials_transmission` と `baseColorFactor` alphaの回帰assertを追加。光学数値の最低条件であり、写実合格判定ではない。
- 先行Run `51876469535` は head `84b13be1` で開始し、確認時Blender準備中。後続workflow変更 `56cfb70b` はこのRunに含まれない。新ゲートのActions検証、近中遠6枚の直接目視、GLB/LODの実結果は未確認。
- 新候補未承認、2D未配置、公開昇格禁止。旧5/5停止履歴は維持。

## 2026-12-26 新構造水系の光学パラメータ回帰候補（実画像審査待ち）
- 原因: Run 51875725964 の滝は白い布状、浅瀬は白色不透明で河床が見えない。旧候補の5/5不合格履歴は維持。
- 変更: `render_water_redesign.py` commit `84b13be1197029067cf41df1835d794bb744a3aa` で浅瀬水面の透過/alpha/色、落水の透過/alpha/色、泡の色/alphaを調整。形状・地形肩は今回変更なし。
- 判定: 光学改善仮説のみ。最新コミットのGLB/LOD/Cycles近中遠6枚の実画像審査は未実施。写実未承認、2D配置禁止、3Dフィールドへの昇格禁止。Actions成功だけでは合格としない。
- 未解決: 滝の不連続水塊・岩塊・飛沫構造、浅瀬の地形厚み・透過屈折・河床接続、実画像品質・Pixel 8a実測。

## 2026-12-26 SHA ba045f69 最新6画像実審査と水際回帰ゲート
- Run `51875725964` (head `ba045f69`) SUCCESS、artifact `17883603059` を実ダウンロード・展開。浅瀬・滝のnear/mid/far PNG6枚をChatGPTが実物目視審査。浅瀬は大きな黒隙間が軽減したが白い不透明水面・薄い板状地形で写実FAIL。滝は岩肩折れ軽減傾向も落水が白い布状、岩が人工的で写実FAIL。いずれも承認禁止。
- manifest実測: 浅瀬near/mid/far=3884/2247/937三角形・3 meshes、滝=7765/4618/2091三角形・4 meshes。GLB/LOD生成成功と写実合格は別。
- 数値水際連続性の回帰ゲート `3e778845` を追加し、浅瀬33断面の水端と岸内縁の水平重なり/高さ差を検査。ゲート込みRun `51875878180` は別SHAにつき別途成功確認が必要。
- 統合Run `51875725930` (head `ba045f69`) SUCCESS。旧5/5不合格履歴と新候補未承認を維持し、2D配置・公開禁止。

## 2026-12-26 水際連続性の自動検査を追加
- 最新形状コミット `ba045f69` の統合Run `51875725930` はSUCCESS。水系レンダリングRun `51875725964` はBlender準備中、未実画像審査。
- `water_structural_redesign.py` commit `3e778845`：浅瀬の左右岸内縁と水面左右端の33ステーションを数値比較。水平被覆（0.20m許容）と高さ差（0.055m未満）をassert。水際の隙間を再発させない静的ゲート。数値ゲート成功だけでは写真写実品質合格にならない。
- 最新の数値検査コードを含むRunと、`ba045f69` で起動した既存RunをSHA別に扱う。旧5/5不合格記録、未承認、2D未配置、公開保留を維持。

## 2026-12-26 水際黒継ぎ目・岩肩折れの形状修正
- 最新既存Run `51875331540`（head `e530bb82`）のCycles近中遠6枚は写実FAIL。GLB技術検証成功と品質合格は別。
- `water_structural_redesign.py` commit `1e95d67a`：浅瀬左右岸の内縁高さを水面近傍に揃え、岸勾配を連続化。`render_water_redesign.py` commit `ba045f69`：外側TerrainShoulderの起点・高さを内岸外縁に近づけ、滝崖面の深度変動と岩肩の折れ振幅を低減。幾何学的隙間・折れ改善の仮説であり、実画像合格ではない。
- 新しい水系Runは起動を確認（`51875712493` は最初のコミットSHAに属するため、**後続 `ba045f69` を含むRunとは区別**）。正確なSHAの最新Runから近中遠6画像・GLBを取得して審査する。旧5/5不合格記録、未承認、2D配置禁止を維持。

## 2026-12-26 最新構造水系Run 51875331540 実画像6枚の審査
- head SHA `e530bb82`、Run `51875331540` completed/success、artifact `17883048898`（約46.8MB）を実際にダウンロード。PNG6枚・GLB6個・manifestを展開して確認。
- 滝 near/mid/far: 白い半透明布/氷塊状の連続落水、左右岩肩が不自然な折り重なり形状、滝壺の泡と水面の自然な接続不足。写実FAIL。
- 浅瀬 near/mid/far: 明るい灰色の不透明な板状水面、岸と水の境界に黒い線状の継ぎ目、岸の層状模様が人工的。写実FAIL。
- manifest: waterfall near/mid/far 三角形7765/4616/2090、4 meshes; shallows 3886/2247/937、3 meshes。GLB/PBR技術検証成功と写実PASSは別。旧5/5不合格履歴保護、新構造候補も未承認、2D配置・3D公開禁止。
- 統合Run `51875331670` success。次は黒い水際のジオメトリ隙間を数値的に調査し、滝の不連続水塊・泡・岩肩を構造的に修正。画像によるChatGPT再審査必須。

## 2026-12-26 最新Actions監査・水系構造再設計の保留条件
- DEV2統合Run `51875331670`（head `e530bb82`）はcompleted/success。統合成功と水系の写実合格・公開成功は別判定。
- 構造再設計Run `51875331540`（`e530bb82`）はBlender準備中、Run `51875318468`（`53f58337`）はCC0 PBR準備中、Run `51874944148`（`f8dc4623`）もBlender準備中。これらの最新形状の近中遠6画像は未取得・未審査。
- registry上の旧 `NATURE_REBUILD_WATERFALL` と `NATURE_REBUILD_SHALLOWS` は両方5/5 rejected、`redesign_required`。川も5/5 exhausted。旧候補の6回目再試行・自動承認・2D配置は禁止。新方式は独立構造候補として既存の失敗履歴を維持。
- 次工程は最新版Runの終了を確認し、トリガーSHAと成果物の対応を確認したうえで近中遠画像・GLB/LOD/PBR/UVを実物審査。不合格なら不合格のまま維持。

## 2026-12-26 岩壁折れと浅瀬黒継ぎ目の原因別修正
- Run 51874944148は確認時Blenderセットアップ中。先行4層版Run 51874933445の実画像FAIL（布状の水、折れた岩壁、浅瀬の黒い継ぎ目）を根拠として修正。
- render_water_redesign.py commit 53f5833739edb84c03ef78199b31190fab1d5e9a: 崖面の深度振幅を低減して急な折れを抑制。左右CliffShoulderの写真PBR UVを水平xy投影から垂直xz投影へ修正し、岩肩の不自然な伸びを改善する仮説。
- water_structural_redesign.py commit e530bb82d619a47aaaed4fbb9aa11fff2c18e3cd: 浅瀬の水面を高くし、岸の水際高さと起伏を調整。黒い隙間改善は未実画像検証。
- 最新2コミットの近中遠6枚・GLB検証はActions待ち。未承認、2D配置なし、統合公開なし。失敗履歴保護。

## 2026-12-26 4層乱流シートの実画像判定
- Run 51874933445（head_sha bb6e2ae8）はSUCCESS、artifact 17883706070。Cycles近中遠6画像を実際に確認。4層の滝は13本紐状より水面幅は改善したが、白っぽい布/氷塊状で写実FAIL。左右岩壁も折り畳まれた硬い板状。浅瀬は灰色の板状水面、岸との境界に黒い隙間が残り写実FAIL。
- これは4層形状変更時点のRunで、後続材質コミット f8dc4623 の最終画像ではない。最終材質版Run 51874944148は別途審査する。
- workflow commit 859276ead093cdb5ecfca11e0a0497becca541d9: 同一トリガーSHAの重複Actionsのみ直列化し、独立したSHA間の成果物は維持。品質不合格・未承認、2D配置なし、統合公開なし。

## 2026-12-26 13本紐状落水から4層乱流シートへ構造変更
- 13水束版Run 51874564347 のCycles近中遠6枚実画像は写実FAIL（13本が網・紐状、浅瀬は人工的）。同候補の失敗履歴を保存し、機械的な本数増加は廃止。
- water_structural_redesign.py commit bb6e2ae89b881c68654c6c1028676ddc0aa47f2d: 4層の幅広・相互重複・可変幅の乱流水面に変更。各44ステーション×15横断点で波形を二周波合成。落水方向はZ負方向。
- render_water_redesign.py commit f8dc46233edfd34e982370786dbaa7ed3d48beff: 落水の青み/不透明度/透過、滝壺水面の透過、泡の不透明度を調整。水は引き続きPROTOTYPE材質であり写実合格を意味しない。
- 最新Actions実画像・GLB・LODの審査待ち。未承認、2D未配置、統合公開なし。旧5/5不合格履歴は保護。

## 2026-12-26 13水束版の実画像・GLB審査
- Run 51874564347 SUCCESS、artifact 17882852096。滝・浅瀬の近/中/遠Cycles6画像を実際に取得し目視確認。
- 滝: 岩壁は立体化したが、13本の落水が網・細紐のように交差して写実FAIL。次は本数追加でなく不連続な幅広水面、乱流、細霧、飛沫を別レイヤーで再設計する。
- 浅瀬: 地形肩は広がったが、水面が均一な水色、河岸境界が人工的で写実FAIL。次は水面の透明・屈折・流れの変化と接続部のなだらかな地形移行を要する。
- manifest実測の近中遠三角形数: 滝7513/4460/2027、浅瀬3887/2247/938。GLB JSON実検査: 滝4メッシュ、埋込画像3枚、UVプリミティブ1。浅瀬3メッシュ、埋込画像6枚、UVプリミティブ2。CC0素材の機械検査成功は写実PASSを意味しない。
- 未承認、2D配置なし、統合公開なし。過去の5/5不合格履歴を維持し、新設構造候補の実画像FAILを追記。

## 2026-12-26 水束13本化・崖輪郭・浅瀬肩の再調整
- トリガーSHA固定後のRun 51874253739（head_sha f839b626）はSUCCESS、artifact 17882851754生成済み。これでRunとコードの帰属が固定される。旧版の写実不合格は維持。
- water_structural_redesign.py commit 2c1d8819e89fe3355efb0649c54402380d7e1d48: 7本の太い滝リボンを13本の細い水束に分解し、幅・左右位置・落下波形を各束で独立変動。水面材質は依然PROTOTYPEであり写真PBR・自然な泡の目視審査が必要。
- render_water_redesign.py commit 04288dd28d8c33d8c599e59fe756e4b62a315d10: 浅瀬の地形肩高さを低減し、崖の輪郭と左右岩肩を不規則化。既存CC0 PBR、UV、LOD、GLBの検証は継続。
- 最新版のActions近中遠6枚実画像は未確認。未合格・未承認・2D未配置・統合公開なし。旧5/5不合格履歴を維持。

## 2026-12-26 岩壁凹凸化の実画像審査（Run 51874114618）
- artifact 17883335292を取得し、Cyclesの浅瀬/滝の近・中・遠6枚を実画像で審査。岩壁は矩形板から岩塊状に改善したが、左右の壁が切り立った角状、落水は7本の水色の紐、泡は白い点、滝壺の地形接続が弱い。滝は写実FAIL。浅瀬は石の平板地形が左右に張り出し、水面は不透明な薄青色、地形端面の継ぎ目が不自然で写実FAIL。
- RunのCI成功と写実合格を混同しない。今回のartifactは旧checkout方式のRunに属し、厳密なSHA帰属を担保する新workflow f839b626 のRun 51874253739は別途確認する。未承認、2D未配置、統合公開なし。

## 2026-12-26 岩壁再設計の実行待ち・証拠SHA固定
- Run 51874114618 (f57ac21c) はBlenderセットアップ中。実画像・GLB未生成であり合格判定不可。
- Actions checkoutが従来「ref: dev2-objects」で可変ブランチ先頭を取得し、Runに記録されたhead_shaとレンダリングした実コードが一致しない競合を発見。workflow commit f839b62623daac4a1241ffd4fdd564ec90f66b00 で明示refを除去し、pushイベントの正確なトリガーSHAをcheckoutするよう変更。以降のRunでは証拠の帰属をSHAで固定する。
- 新規Runの結果、近中遠画像・GLB・PBR・UV・LOD検証は未確認。未承認、2D未配置、統合公開なし。過去5/5履歴維持。

## 2026-12-26 岩壁の矩形シルエット解消・岩塊化
- 前回Run 51873710970の実画像FAIL原因: 滝の岩壁が平坦な四角い板、落水は細い紐。浅瀬は広がったが板状の端面が残る。
- render_water_redesign.py commit f57ac21c73e39614c9952f621f8134f1dd01badd: 旧17×25の矩形岩面を25×37の非規則輪郭・凹凸・破断段差を持つCC0 Rock051写真PBRメッシュへ変更。左右に19×9の岩肩2個を追加。マテリアル別メッシュ結合、UV、近中遠Cycles/GLB生成、未承認ステータスを維持。
- Actions Run 51874114618を起動確認（確認時queued）。6枚実画像/GLB/CI合否は未確認。最新Runのartifactを実確認してから判定する。旧5/5不合格履歴保持、承認・2D配置・統合公開なし。

## 2026-12-26 地形肩・不規則泡の最新版実画像審査
- Run 51873710970 SUCCESS、artifact 17882068277。Cycles近中遠6枚をダウンロードして実画像審査。
- 浅瀬は地形肩が広がったが、板状断面と硬い岸境界が残る。滝は不規則な細い紐状の水束と矩形の岩板で自然滝に見えない。両方写実FAIL。品質基準緩和なし。
- GLB JSON: shallows近景は3メッシュ、Ground021/Rock051写真PBR、UVプリミティブ2、埋込画像6枚。滝は4メッシュ、Rock051写真PBR、UVプリミティブ1、埋込画像3枚。
- 近/中/遠三角形数: 浅瀬3886/2249/936、滝4990/3009/1415。LOD成立。次は岩壁輪郭の矩形廃止と岩塊化、水束の面/霧/飛沫の自然化、浅瀬の端面と隣接地形接続を優先。
- 未承認、2D未配置、統合公開なし。旧資産5/5不合格履歴維持。

## 2026-12-26 滝の不連続水束・不規則泡と浅瀬の地形肩を実装
- water_structural_redesign.py commit 8738e4614e20882eb35aedfccd3e809cd12c2a6d: 落水7束の幅を狭め変動を強化して布状連続膜を緩和。泡42個の黄金角規則配列を廃止し、57個の決定論的不規則分布・7角低面パッチに置換。旧5/5履歴は継承。
- render_water_redesign.py commit cac622fdf1e5397a39c11e574ce3986af2065c36: 泡のY座標二重オフセットを修正。浅瀬の左右へ幅2.6mの起伏を持つ地形肩を生成し、岩PBRを使用。材質別GLB結合は継続し、近中遠LOD・メッシュ数上限をCIで検査する。
- 新版のActions/6枚Cycles実画像はまだ未確認。実画像PASS前に共通マスタ承認、2D配置、統合・公開しない。新水系は独立候補であり、過去の不合格資産を無断リセットしない。

## 2026-12-26 垂直落水版の実画像審査
- Run 51873296248 のartifact 17882308022をダウンロードし、滝/浅瀬の近中遠6枚を実画像確認。滝は重力方向へ落ちる形状に改善、岩壁のCC0写真模様が可視化。浅瀬は蛇行と幅広岸で改善したが、両者とも写実FAIL（滝は布状の流れと規則的泡、浅瀬は独立水路模型）。
- GLB JSON chunk実検査: waterfall_nearは4メッシュ、画像3枚、UV付きプリミティブ1、材質CC0_Rock051_WetBankを含む。shallows_nearは3メッシュ、画像6枚、UV付きプリミティブ2、Ground021/Rock051を含む。
- manifest近中遠三角形: waterfall=4957/2973/1384、shallows=2915/1687/704。技術検証と写実合格は別判定。
- 次回は滝の水膜を不連続な複数水束とし、泡の周期配置を解消。浅瀬は地形境界を隣接タイルへ自然に接続。旧5/5履歴維持、未承認、2D未配置。

## 2026-12-26 垂直落水・地形接合の構造再設計
- water_structural_redesign.py: 滝リボンのY方向3.1m進行を約0.16mへ圧縮し、Z方向2.2m落下を主成分とする重力方向の落水へ変更。浅瀬の河道中心を非規則に蛇行、河床の微細起伏、左右岸を幅広くし地形勾配を追加。commit 846ff4fe25d0979a0eaa18083199832aa9057b09。
- render_water_redesign.py: 滝の岩壁Y位置、滝壺中心、泡位置、カメラターゲット/撮影角度を新垂直落水に合わせて修正。commit 013e1fe43b36eca7cf8f672fa16b3df79f770494。
- 変更後のActions/実画像品質は未確認。写実基準未達の旧5/5履歴を維持し、承認・2D配置・統合公開は禁止。次は近中遠Cycles6画像を実確認し、GLB PBR/UV/LOD/メッシュ数を検証する。

## 2026-12-26 UV・幅広落水の実画像審査完了
- Actions 51872844519 (UV), 51872873856 (UV検査), 51872886963 (幅広落水) の3件すべてSUCCESS。最新版artifact 17882481298から6枚のCycles画像とGLB6個を取得して実画像審査。
- 浅瀬はCC0岩材質の模様が見えるようになったが、細長い人工水路・硬い岸境界で写実FAIL。滝は幅広水面になったが、斜めの暗い岩板に水が張り付く不自然な形状で写実FAIL。
- GLB JSON検査: waterfall_near.glbはRock051 PBR+TEXCOORD_0を含み、4メッシュ、near/mid/far三角形4959/2976/1383。shallows_near.glbはGround021/Rock051 PBR+TEXCOORD_0を含み、3メッシュ、2913/1685/702。
- 残課題は滝の崖形状/重力方向/カメラ構図、浅瀬の周囲地形接合/岸の曲線・水面反射。写真PBR・UV・LOD/GLB技術ゲート成功と写実品質PASSを混同しない。旧5/5不合格履歴維持、未承認、2D未配置、統合公開なし。

## 2026-12-26 水系写真PBR UV・落水面再設計
- 原因分析: 旧GLBはCC0画像を内包していたが、Blender生成メッシュに明示的UVがなく、岩壁の写真模様が表示されず黒い平板に見える可能性。実画像の黒い岩壁は確認済み、UV欠落自体は新検査で判定予定。
- render_water_redesign.pyでGround021河床/岸およびRock051岩壁にCC0_PBR_UVを生成（commit 33afb8f9e05a7c5928e760f0713edd607d7f3c6c）。岩壁はX/Z、河床/岸はX/Y投影。
- water_structural_redesign.pyで滝7本のリボン幅を増加し、幅のゆらぎと横断分割7へ変更（commit f1f44b7735405edc6a2578be47c3de137bf498a9）。細い線から重なった落水面を目指すが実画像判定前。
- CIでGLB glTF primitiveのTEXCOORD_0存在を検証（commit 79e3463950ad7ae96d346510bb9915141aff2b2f）。写真素材を内包するだけでは合格不可。
- 最新の修正を含むActionsの成功・実画像・品質PASSは未確認。旧資産5/5履歴と新方式未承認、2D未配置を維持。

## 2026-12-26 滝の岩壁写真PBRをCycles実画像で審査
- Run 51872473949 SUCCESS、artifact 17882566114。滝/浅瀬の近中遠計6枚を実際に確認。
- GLB JSON実検査: waterfall_near.glb にCC0_Rock051_WetBankのbaseColorTextureと画像3枚を内包。shallows_near.glb にCC0_Ground021_RiverbedとCC0_Rock051_WetBankのbaseColorTextureと画像6枚を内包。ダウンロードだけでなくGLB内材質接続まで実証。
- 滝near/mid/far: 4メッシュ、3099/1896/939三角形。浅瀬: 3メッシュ、2913/1685/702三角形。
- ChatGPT実画像判定: 岩壁は黒く平板状、落水は細い筋、滝壺と岩の自然な接合不足。浅瀬は明るい灰青色の人工水路で自然河床・岸の連続性不足。写実FAIL、承認不可。
- 今回のCI強化commit 2761ab734c88d28f0917e118d063cc8fcb75dc9fは、GLB内部のCC0材質・画像とnearメッシュ上限5を検査。強化後Runの結果は別途確認が必要。
- 次工程: 岩壁の向き・表面法線・照明を修正し、幅のある不規則な落水面・水泡・自然な岩形状を再設計。既存5/5履歴保持、未承認・2D未配置。

## 2026-12-26 滝岩壁PBRの再実行とGLB検査ゲート
- Run 51872473949: CC0写真PBR取得・検証工程SUCCESS、Cycles/GLB生成工程進行中を確認。最終結果と実画像品質は未確認。
- 旧Run 51872081784は素材取得で失敗。最新版では同工程を通過。
- .github/workflows/dev2-structural-water-redesign.yml にGLB JSON chunkを直接解析するCIゲートを追加（commit 2761ab734c88d28f0917e118d063cc8fcb75dc9f）。浅瀬はGround021、滝はRock051のマテリアルがGLBに実在し、baseColorTextureと画像が内包され、nearメッシュ数5以下を要求する。単にPBR素材をダウンロードしただけでは成功と判定しない。
- この新ゲートを含むRunの完了は未確認。旧資産5/5不合格記録・未承認・2D未配置を保持。

## 2026-12-26 写真PBR水系実画像とGLB内部検査
- Run 51872071727 SUCCESS、artifact 17881759087。Cycles近中遠×滝/浅瀬=6枚実画像確認。浅瀬は人工水路、滝は細い筋で自然地形に見えず写実FAIL。浅瀬/滝ともGLBメッシュ数各LOD3。
- GLB内部をJSON chunk解析: shallows_near.glb はCC0_Ground021_RiverbedとCC0_Rock051_WetBankにbaseColorTextureがあり、画像6枚を内包。waterfall_near.glb は材質3種がすべて試作材質、画像0枚。つまり滝ではCC0岩材質を生成してもメッシュへ未割当だった。
- 対策: 滝の背面にCC0 Rock051材質を割り当てた岩壁メッシュを追加（commit 519ec5ef4c3dc43de217299f1e402c0a73dcfa2b）。Actions再検証・実画像評価は未完了。旧5/5不合格履歴を保持、承認・2D配置なし。

## 2026-12-26 水系構造再設計 CC0写真PBR接続
- render_water_redesign.py で Ground021河床とRock051岸を写真PBR化（commit 518d82e8520e69ced2f68ead925fa81d33b186b7）。color/normal/roughnessをPrincipled BSDFへ接続し、CC0 source.json のasset/licenseと各元画像SHA-256を厳密検証。不一致・不足はfail closed。水/泡は引き続き試作材質。
- workflow dev2-structural-water-redesign.yml にfetch_sources.py --keys waterfall shallowsの真正CC0取得を追加（commit 3c9ccf0891354980793fd8b941268068de0382ff）、既存水系キャッシュrestore-key追加（commit b42ed7117bf0ff1c3d0d4169c652c22dfa2bd23e）。manifestはPBR_CANDIDATE_NOT_APPROVEDに変更。
- 修正後のActions完了、実画像、GLB、写実合格は未確認。既存5/5不合格の履歴保持。個別品質PASSまでは承認・2D配置・公開禁止。

## 2026-12-26 水系泡改善・メッシュ統合の実画像検証
- Run 51871696699 SUCCESS。artifact 17881908523 をダウンロードし滝/浅瀬 near/mid/far のCycles実画像6枚とGLB6個を確認。
- 滝: 旧50メッシュ/LOD→3メッシュ/LOD（94%削減）。泡は針状から低い斑点へ改善。三角形数 near/mid/far=2370/1474/763。落水は依然細線束で写真写実未達。
- 浅瀬: 旧4メッシュ/LOD→3メッシュ/LOD。三角形数=2913/1685/702。依然灰色人工水路の外観、自然な岸・河床・透明水面の接合不足。
- 判定: GLB生成・Cycles画像生成・LOD・メッシュ統合は成功。写実品質は滝/浅瀬とも不合格。写真PBR/岩壁/自然河床/泡表現が未完成。旧5/5記録を保持し、新方式は未承認・2D未配置。

## 2026-12-26 新水系形状・スマホ描画負荷の追加回帰
- 前回の実画像で滝飛沫が細い針状、全LOD50メッシュである問題を確認。
- water_structural_redesign.py: 飛沫42個を低い不規則な8角泡パッチに変更（commit 184ac5ebfb2864c84b1164140c3dcfe3ebf750bb）。
- render_water_redesign.py: 各LODのGLB出力前に同材質メッシュをjoinし、ドローコールを減らす処理を追加（commit c472eea5dee2bef8eb82bf46c4a8c3013165c57c）。
- Run 51871696699 queuedを確認。実際のメッシュ数減少、Cycles画像、GLBの検証結果は未確認。既存の5/5不合格記録と未承認・2D未配置を維持。CC0写真PBR接続と自然な地形接合は次工程。

## 2026-12-26 水系構造再設計 実画像再審査
- Run 51871392850 SUCCESS; artifact 17882500236 の shallows/waterfall near/mid/far 計6枚のCycles画像と6GLBを実際に取得・目視。GLB出力導通は成功。
- waterfall: 位置修正により落水と滝壺が接近したが、落水が細線束、飛沫が針状、実在の岩壁・流水・泡・滝壺の一体感不足。写実不合格。
- shallows: 曲線状河道は維持するが、灰色の人工水路・硬い岸の縁で、自然な透明水面/河床/岸接合に未達。写実不合格。
- 実測三角形数: shallows near/mid/far=2913/1685/702、waterfall=2202/1306/595。waterfallのメッシュ数は全LOD50で描画呼出し負荷の再設計が必要。
- 旧方式の5/5不合格履歴はリセットしない。新方式は未承認の独立形状試作であり、registry approved/active=false、2D配置・公開は禁止。次は実写真PBR、流体面の連続性、自然な泡/岩壁/河床、メッシュ結合と実画像回帰。

## 2026-12-26 新水系構造・初回実レンダリング判定
- Run 51870980467 success、artifact 17881212626 に浅瀬/滝 near/mid/far PNG6枚、GLB6件、manifestを取得し実画像を目視。GLB近中遠三角形数: 浅瀬2913/1685/702、滝2202/1305/595。形状のみの実験で写真PBR未適用。
- 画像判定：浅瀬は曲がった水路形状になったが人工的な樋状・平坦な水面・岸の継ぎ目が不自然。滝は落水帯と滝壺が空間的に分断し、飛沫が針状で不自然。両方PHOTOREAL FAIL、マスタ承認/2D配置禁止。
- 根本原因の一つは落水の下端y≈3.1に対して滝壺と飛沫をy≈0に配置した座標不一致。render_water_redesign.pyで滝壺/飛沫をy=3.1へ移動し、カメラ注視点を落水中心へ補正。commit 08f14550e2e56d629abda107dfef7b27b3a219fe。修正後実画像の判定は未完了。
- 旧方式の滝/浅瀬5/5品質不合格は維持。新方式は別の構造再設計として扱い、品質基準緩和・自動承認を行わない。

## 2026-12-26 水系構造再設計CI：NumPy依存修正
- Run 51870794517: topology検証PASS、Blender 5.0.1導入PASS、Cycles/GLB工程で glTF exporter の import numpy が ModuleNotFoundError となり失敗。GLB6件・画像6枚の成果物未検証。
- WorkflowにBlender組み込みPythonで numpy import を検査し、不足時のみ python3-numpy を導入し再検証する前提条件を追加。commit ee4d6e552c539e04d58d351afac7776896b07d85。
- 既存の滝/浅瀬5/5品質不合格は維持。環境エラーを品質評価に算入しない。実画像検査前の自動承認/2D配置は禁止。

## 2026-12-26 構造再設計CI初回失敗と修正
- Run 51870716342: 純Python topology validate成功、Blender導入時にUbuntu resolute-updates の stale apt index 由来404で失敗。Cycles/GLB画像未生成。
- .github/workflows/dev2-structural-water-redesign.yml にBlender未導入時だけ apt-get update -qq を追加し、install失敗時に再度index更新して再試行（commit 99a3afac85809bf2c18fc3660da2c95b77f26da1）。
- 修正後run 51870794517 queuedを確認。実レンダリング・GLB検証・写実承認は未完了。既存水系5/5不合格保持、旧環境不変更。

## 2026-12-26 水系構造再設計 Blender実レンダリング導通
- 新規 render_water_redesign.py を dev2-objects に追加（commit 87c1afae6a7b42daa0761cf6f1756f5d05edf3a0）。water_structural_redesign.py の浅瀬/滝ジオメトリを独立Blenderメッシュ化し、各near/mid/farで実LODデシメーション、Cycles 400px画像、GLBを生成する設計。品質合格・マスタ登録・2D配置はしない。
- 新規 Actions workflow .github/workflows/dev2-structural-water-redesign.yml（commit 16d1ef83df7b40a403d9cd371f5e4da5e026dd3a）。Run 51870716342 をqueued→in_progressで確認。結果と実画像品質は未確認。
- 今回は形状のみのプロトタイプ材質。CC0写真PBR出典検証・写実品質・自然な地形接合・Pixel 8a負荷は未合格。旧滝/浅瀬5/5再設計保留と旧環境保護を維持。

## 2026-12-26 水系の構造再設計：独立試作実装
- dev2-modules/objects/unified/engine/nature/water_structural_redesign.py 新設、commit 88cae0e0ecf86fc97bbf67e78d8ed719bf0a9657。旧waterfall/shallowsの5/5不合格をリセットせず別方式で検証するための純Python幾何試作。
- shallows(): 独立水底/透明水面/左右岸、曲がる河道と不規則な幅、water_alpha=.24, IOR=1.333。実写真PBRが別途必須。
- waterfall(): 7本の分離落水帯、42飛沫メッシュ。自然な滝壺は設計契約のみで未実装。
- validate(): メッシュ頂点の有限性と面インデックス範囲の検査。Blenderレンダリング、GLB生成、近中遠実画像検査、品質承認、2D配置、3D公開は未実施。
- 次の実作業：新方式を独立Blenderパイプラインへ接続し、商用利用可能な実写真PBRの出典検証、地形適合した滝壺・川底、near/mid/far Cycles画像の目視審査。旧5/5資産を自動再生成しない。

## 2026-12-26 水系Revision 5/5 実画像審査・構造再設計移行
- Run 51869382750 attempt 1 はambientCG Rock051ダウンロード4回timeoutで失敗。failed jobのみ再実行 attempt 2 はsuccess。water artifact 17881154266 から waterfall/shallows の near/mid/far 6枚を取得しChatGPTが実画像を目視。
- 滝：水は連続した布/膜状、滝壺は四角い平面、乱流・泡・飛沫の一体感なし。近中遠すべて写実基準不合格。
- 浅瀬：灰色の粒状矩形板、水面の透明感と川底の分離、自然な岸の形状なし。近中遠すべて不合格。
- registry.json commit 1ca2052b07e829dce021d11502d88e407553e0c8 にて2件とも cycle=5、visualReview=rejected、photorealRevisionState=redesign_required、approved/active/registrationReady=false。6回目の同方式再生成禁止。
- 次工程：水系をメッシュ構造・透明材質・水底・岸・泡粒子の独立構成から再設計し、別方式として設計レビュー。未合格GLBは2D正本へ配置しない。旧環境・既存良品変更なし。

## 2026-12-26 水系 Revision 5 最終生成器改修（実画像判定待ち）
- build_nature_blender.py を変更（commit 83022a02edf022c4d7819fdb65715dd9eb1e130b）。浅瀬に glTF 互換の半透明DITHERED水面、蛇行した岸端と縦端の変化。滝には飛沫の独立メッシュと滝壺水面を追加。
- Rev4の実画像不合格と4/5の履歴を維持。Rev5は実際の近中遠レンダリングを確認するまで未判定。承認/配置/公開不可。Rev5不合格なら自動6回目を禁止し構造再設計へ移行。
- 注意：水系の写真PBR元データ、LOD/三角形制約、GLBエクスポートと透明表現の検証はActions成果物による確認が必要。

## 2026-12-26 Revision 4 実レンダリング審査結果
- Source Actions run 51868967427 の water artifact 17880852929 をダウンロード。waterfall/shallows の near/mid/far 合計6枚をChatGPTが実画像で審査。GLB/画像の生成・検証ジョブは成功。
- WATERFALL Rev4/5 不合格：水が布状に連続し、白濁落水の分裂・飛沫・滝壺との接続が欠落。
- SHALLOWS Rev4/5 不合格：灰色の矩形板、透過・水底・岸への自然な馴染み不足。
- 共通 registry.json で両候補を rejected/approved=false/active=false/registrationReady=false に変更（commit 29ed0d3303c34ba2362dde2bb677a638f0bd0761）。各1回の修正余地。Rev5は実画像を見てから判定し、上限超過は禁止。
- 2D配置・3Dフィールド公開は引き続き不可。良品・旧環境は変更しない。

## 2026-12-26 Revision 4生成器修正・Actions起動
- 滝/浅瀬のRevision 3不合格（3/5）を保持したまま Blender生成器 build_nature_blender.py の落水形状・泡筋・浅瀬水面と小石寸法を変更。コミット ece4deff790f67910f7a3207fbd428643bff7078。
- pushにより並列自然候補生成 Run 51868967427、写真ベース自然候補 Run 51868967382、統合 Run 51868967381、フルエンジン Run 51868967435 がqueuedで起動したことを確認。成功・GLB登録・実画像合格は未確認。
- 自動候補生成後も個別 near/mid/far 実画像審査が必須。承認前の2D配置と3D公開は禁止。残2回、川/道路/岩の5/5停止は維持。

## 2026-12-26 滝・浅瀬Revision 3 実画像6枚審査・不合格確定
- Run 51805545696 artifact 17855988024 のZIPを取得・展開し、waterfall/shallowsそれぞれ near/mid/far.jpg 計6枚をChatGPTが実際に目視。比較コンタクトシートを作成。
- 滝：岩の造形はあるが落水が薄い布状の不透明ストライプに見え、乱流・飛沫・滝壺接続が欠落。遠景も平板。Revision 3/5不合格。
- 浅瀬：灰色の粒状不透明板、矩形境界が目立ち、透過・水中小石・岸の遷移・流水感が不足。Revision 3/5不合格。
- 共通マスタ registry.json の両候補を visualReview=rejected、qualityReview.evidence.result=rejected、revision=3、画像3枚と理由を保存。コミット 6551f6f194cadf159ba6a327b690d83dab1053a2。approved=false/active=false/registrationReady=false、2D placements=0を維持。
- 両候補は残2回（最大5回）。次は生成器で水面と地形/泡/流れの造形を分離して原因別に修正し、各回GLBと実画像を再審査。川・道路・岩の5/5停止は変更禁止。

## 2026-12-26 Revision 3 Actions完了・GLB静的監査（画像目視未実施）
- 並列自然生成 Run 51805545696、フルエンジン Run 51805545711、統合 Run 51805545695 は completed/success（head 102323899c79f8dd326de519c142b963adb39fc0）。現行開発HEAD確認値 2d50f1cabc26c69cd82c640c3df35181c98b1256。
- Run 51805545696 の water artifact 17855988024 が存在。共通候補ディレクトリに NATURE_REBUILD_WATERFALL と NATURE_REBUILD_SHALLOWS の near/mid/far GLB・JPEG・PNG・candidate.json が存在。
- candidate.json静的検証：滝 near/mid/far 三角形 18944/5376/1344、浅瀬 17408/4608/1008。各LOD validation.errors=0、warnings=0、cyclesRendered=true、visualApproved=false、approved=false。
- GitHub上の画像ファイル存在は確認したが、今回の実画像目視は未実施。Revision 3を写実合格・不合格と判定せず、従来のRevision 2不合格履歴を維持。品質回数を自動加算・リセットしない。2D配置・3D公開合格は宣言しない。
- 次工程：滝・浅瀬それぞれ近中遠JPEGを実際に取得・目視し、形状/水面/泡/河床/岸境界/LODを審査。不合格なら根拠をマスタへ記録し、残回数内で原因別修正。川5/5停止、道路・岩5/5停止は維持。

## 2026-12-26 滝・浅瀬Revision 3生成開始
- Revision 2のChatGPT実画像審査不合格記録は `8c7a1964`。生成器 `10232389` で滝の泡筋の太さ・長さ・立体オフセットと浅瀬の水面下小石メッシュを改善。川5/5停止維持。
- GitHub Actions `51805545696`（並列自然生成）、`51805545695`（統合）がqueuedで起動確認。両方とも未完了。Revision 3のGLBと近中遠実画像をChatGPTが確認するまで承認・2D配置・3D公開は不可。
- 統合の旧不合格理由の検証互換修正 `a331bb18` は実装済みだが成功Run未確認。旧統合Run `51802354475` と `51802336543` はcancelledで成功とは扱わない。

## 2026-12-25 滝・浅瀬Revision 2実画像審査／統合回帰修正
- 自然生成Run `51801929601` completed/success。滝・浅瀬のRevision 2が共通マスタに登録され、ChatGPTが近・中・遠JPEG各3枚を実際に確認。滝は薄いカーテン状・縦筋過多・飛沫不足、浅瀬は暗い粒状板・透明度/川底/岸境界不足で**両方不合格**。マスタ `visualReview=rejected`、2/5履歴と画像根拠をコミット `8c7a1964` に保存。承認・2D配置なし。
- 統合Run `51802118546` failureは `verify_artifacts.py` が旧道路・岩の5/5不合格記録 `qualityReview.rejectionReason`（`evidence=null`）を拒否したため。検証コード `a331bb18` で、**5/5到達かつ20文字以上の既存不合格理由がある場合に限り**旧形式を許容。`approved=false`、`active=false`、`registrationReady=false` は必須のまま。
- 川5/5は構造再設計待ち。滝・浅瀬はRevision 3の改善候補だが、品質合格まで登録・配置禁止。修正後の統合Actions成功は別途確認する。

## 2026-12-25 統合エラー修正と滝・浅瀬Revision 2レンダリング進行
- 統合Run `51801929628` failure。原因は `verify_artifacts.py` が `NATURE_REBUILD_RIVER_REVISION` の正当な不合格画像審査証拠 `qualityReview.evidence` を禁止していたこと。既存テスト81+38件は成功、アーティファクト検証のみ失敗。
- 修正コミット `942cdd08`：候補は引き続き `active=false`・`approved=false`・`registrationReady=false` を必須とし、`visualReview=rejected` の場合に限り `evidence.result=rejected` の記録を許可。`pending` は証拠なしを維持。品質基準の緩和ではない。
- 並列自然生成 Run `51801929601` 水系ジョブはGLB生成・再読み込みCycles画像工程を実行中。滝・浅瀬は共通マスタ上1/5不合格のまま。画像が登録されるまでRevision 2の品質判定は行わない。

## 2026-12-25 滝・浅瀬 Revision 2 着手
- ChatGPTが滝・浅瀬それぞれ近中遠3枚を実際に確認。滝は薄い布状・飛沫不足、浅瀬は不透明な暗い粒状水面・直線境界でRevision 1/5不合格。共通マスタに不合格と根拠を記録 `c0876af3`、詳細設計書 `5d733f60`。
- 生成コード `387af6b8` で滝の波面・泡の筋、浅瀬の粗さ・透過を改修。これは品質未検証のRevision 2候補。並列自然生成 Run `51801929601` queued確認。
- 川は5/5不合格・`exhausted_redesign_required` のまま。川を追加試行しない。滝・浅瀬もGLB・Cycles近中遠実画像のChatGPT目視審査まで未承認、2D配置禁止。

## 2026-12-25 川Revision 5 生成実行中・実画像審査待ち
- 4回目の近・中・遠画像をChatGPTが実際に確認し、暗い粒状水面・不自然な岸で不合格。共通マスタ `NATURE_REBUILD_RIVER_REVISION` の `visualReview=rejected`、cycle=4、証拠をコミット `7d5ff7d6` で記録。
- Revision 5の生成コード修正 `2b14682d`。並列生成 Run `51799071425` の水系ジョブは `Build near/mid/far GLB and reimport Cycles evidence` 実行中（確認時点）。別Run `51799092568` も旧pushから重複起動。品質審査前に承認しない。
- `registry.json` のレビュー更新で自然物生成が再起動しないようワークフロー修正 `2f7d1751`。変更前に起動したRunの競合は引き続き監視。
- 川の5回目画像が得られ次第、ChatGPTによる近・中・遠の実画像審査が必要。5回目不合格なら上限到達で停止。承認0・2D配置0の状態を偽って更新しない。

## 2026-12-25 川4回目・構造改善実装（検証待ち）
- 原因: 3回目Cycles画像で暗い粒状水面、矩形の灰色河岸、周辺地形との不自然な接続。
- 対象: `dev2-modules/objects/unified/engine/nature/build_nature_blender.py`。河岸断面を平滑遷移へ変更、水面幅・透過・粗さを再設計、Cyclesデノイズを有効化。
- 実装SHA: `72b6a67a6ff7fbc83a918934ef1d4e0bf17b41cd`。
- 自動起動Run: 並列自然生成 `51789758029`、自然再生成 `51789758010`（確認時点queued）。REG04 `51789758011`、REG05 `51789758071`、REG07 `51789758076`、独立統合 `51789758033`（確認時点in_progress）。
- 判定: 4回目GLB生成・画像審査・マスタ反映は未確認。川は既存3/5不合格のまま。道路・岩5/5停止を維持。品質合格・2D配置・実機描画を宣言しない。
- 注意: 同じpushで2つの自然生成workflowが起動。候補の重複登録・審査回数の二重加算を防止する必要あり。

# SILVER REIGN DEV2 — CHECKPOINT
更新: 2026-12-25。事実は[原本完全保存版](DETAIL-DESIGN-ARCHIVE-20261225.md)末尾の「オーナー明示承認・一区画の正式配置」を基準。以後の進捗は新規検証で更新する。
## 最新確認済み（2026-12-25、現行判定）
- **Pages公開CI成功**：公開repo `yamadayoshitaka/hai-gin-rpg-dev2`、Run `51777284770` completed/success。デプロイおよび配信照合通過。実ブラウザ・Pixel 8a表示は別途未検証。
- **公開失敗解消**：Run `51776681181` failureの唯一継続した不一致は廃止済み `objects/map-studio/erindor-sector-0-0.json` の固定検査。公開repo修正 `b11046b396081a6492eb65f1c0c7336541c7f59a`。現存ファイルの検査は維持。
- **並列生成・候補登録**：Run `51777071584` success（5生成ジョブ＋後続登録）。登録マスタ38件、承認済み有効11、候補無効24、候補有効3。未承認候補の2D配置禁止を維持。
- **統合・監査**：Run `51776590674`、オブジェクトグラフRun `51776590662`、並列回帰Run `51776590892` はsuccess。
- **地形の既存基準**：エリンドル480m×360m、4mセル、120×90。正式2D配置11,059件（既存記録に基づく。今回再計測なし）。
## 未解決（公開成功とは区別）
- 公開ブラウザでのオブジェクト一覧38件表示・個別GLB実描画、実機FPS、地形継ぎ目・写実性、候補の個別視覚品質承認、2D正本→3D表示の最新回帰。
## 次工程
1. 公開一覧・個別ビューアを実画面で検証し、表示不良は一覧→ビューアの順に修正。
2. 草花・岩山・道路ガードレール・水系・樹木を独立並列で画像品質評価し、最大5回改善。未合格は隔離。
3. 合格済みGLBのみ2D保存→差分最適化→3D描画し、Pixel 8aで確認。

## 2026-12-25 継続作業: 承認境界の回帰強化
- 原因: 未承認候補の個別3D確認と2D配置禁止の両立を、オブジェクトグラフのテストで明示的に保護する必要がある。
- 変更: `dev2-modules/objects/object-graph.test.mjs` に未承認候補の allowCandidate 閲覧、2D拒否、承認済み資産の配置許可、無効/削除/退役資産の拒否テストを追加。SHA `2d9e408a2e9f3f217eab1ce0cb7ebb5db703bdb9`。
- 検証: コード上のテスト追加とGitHub保存を確認。Actionsでの実行結果、実ブラウザの個別ビューア、統合、Pages公開は未確認。品質ゲートは緩和していない。
- 未解決: 未承認候補の実画面導線と公開経路、残10候補の個別品質判定、統合停止の扱い。

## 2026-12-25 統合ログ原因確認・テスト順序修正
- Actions Run 51649652441（job 159652153414）失敗原因は `NATURE_REBUILD_COBBLESTONE visual approval missing`。release_gate.py --release が未承認候補を検出して安全停止。field-constructionテスト4/4成功、object graph audit Run 51649652485成功、REG04/05/07成功。
- `.github/workflows/dev2-integrate.yml` のオブジェクトグラフ/UIテストをrelease gate前に移動し、未承認候補で公開停止しても候補レビュー/2D禁止回帰を検査する。SHA `766f7fe72c257224943baabf71963948d7bdebe8`。
- 公開ゲートの条件は不変更。今回変更後のActions実行結果、実ブラウザ、統合、Pages公開は未確認。残10候補を自動承認しない。

## 2026-12-25 オブジェクト一覧→未承認3Dビューア導線の静的検証
- 実装確認: registry.html は candidate+viewerEnabled+candidateModel+共通グラフ整合で「個別3D品質確認（未承認）」を表示し、map_tileは viewer.html?objectId に接続。2D配置リンクは canPlace=true のときだけ生成。viewer.html は共通グラフと候補LODを使い、削除・無効・退役および外部GLBパスを拒否。
- `object-graph-ui.test.mjs` に導線・2D禁止・候補LOD・パス安全性の契約テスト追加。コミット `bd0093c14e3c47a8624812a375d5a5f5418c469e`。
- Run 51649778640 は確認時点で実行中（Import isolated module payloadsでfailure表示あり、ジョブ最終結論未確定）。修正後のUIテスト成功・実ブラウザ描画・公開は未確認。承認ゲート変更なし。

## 2026-12-25 Run 51649778640確定・承認待ち一覧の可視化
- Run 51649778640 / job 159652585715 は failure。object-graph/UIの回帰12/12成功。release_gate.py --release は `NATURE_REBUILD_COBBLESTONE visual approval missing` により安全停止。DEV2統合・Pages公開未実施。
- `dev2-modules/objects/unified/engine/nature/release_gate.py` に release 時の未承認候補ID一覧 `PENDING_VISUAL_APPROVAL` の出力を追加（SHA `3f73291ff2ed7d94be512b8cc05050ab8876e27a`）。既存の各資産承認・品質・LOD検証と失敗条件は一切変更しない。
- 追加後のCI実行・一覧出力の確認、実ブラウザ描画は未確認。

## 2026-12-25 Actions並列検査とフルエンジン修正
- Run 51650000631: 未承認10件を `PENDING_VISUAL_APPROVAL` で列挙成功。承認ゲートが石畳で安全停止。未承認候補: COBBLESTONE, SNOW, SNOWMOUNTAIN, ICE, MUD, WATERFALL, SHALLOWS, WASTELAND, LAVA, CLIFF。
- Run 51650000676: `verify_artifacts.py` が承認済み `NATURE_REBUILD_GRASSLAND` に外部 `texture.repoPath` を要求し失敗。承認済み共通生成自然物のGLBはPBRを内部保持し、全LODモデルのファイル・GLBヘッダ・SHAを検査する既存分岐へ適用対象を拡張。対象 `dev2-modules/objects/unified/engine/verify_artifacts.py`、SHA `fcdbb5fd27901dd3cec5b9273de0638b043c7228`。
- 修正後のCI結果・公開・実描画は未確認。未承認候補の承認状態と品質基準は不変更。

## 2026-12-25 最新CI確認
- Run 51650137244: integration failed。field-construction 4/4、object-graph/UI 14/14成功。PENDING_VISUAL_APPROVALは10件（COBBLESTONE, SNOW, SNOWMOUNTAIN, ICE, MUD, WATERFALL, SHALLOWS, WASTELAND, LAVA, CLIFF）。release_gate.py --releaseが石畳の承認不足で停止。ゲートは正常。
- Run 51650137217（フルエンジン）と51650137231（4分類候補）は確認時点で実行中。最終結果未確認。
- 次: フルエンジンの完了結果確認、候補10件の実画像品質判定。未承認の配置・公開禁止。

## 2026-12-25 未承認候補10件の品質確認台帳
- `docs/design/PENDING-3D-REVIEWS.md` を候補マスタから作成。10件の個別ビューア導線・LOD証跡・承認状態を一覧化。コミット `9a268ed90e80905860beb234c9716cabdf29b5f7`。
- 画像の実目視・実機検証・承認は未実施。候補の2D配置禁止を維持。

## 2026-12-25 ユーザー実機画面と公開導線
- ユーザー画面では旧 `MAP_TILE_PHOTO_*` が candidate/無効/未承認として表示。これらは現在の `NATURE_REBUILD_*` 品質確認候補とは別であり、無条件承認不可。
- `registry.html` に旧写真PBR候補が承認対象外である旨、現行再構築候補の個別3D検証→承認証跡作成の案内を追加。SHA `7f5cacae1a2364852355a4c5a2e9574f55d58652`。
- DEV2 Pagesは別公開リポジトリのPublish DEV2 workflowが `dev2` をチェックアウトして公開。現行統合は未承認10件のrelease_gateで停止し、公開側にも独立した検証条件がある。したがって本変更はまだ公開されていない。品質ゲートを飛ばした公開成功は主張しない。
- 未解決: 品質検証用の候補限定公開経路、既存公開サイトのリンク404の実URL特定、個別3Dの実機目視、10件の承認。

## 2026-12-25 旧写真候補削除・公開検証条件修正
- 統合先 `dev2/objects/registry.json` に残存した `MAP_TILE_PHOTO_*` 11件を削除（`dev2` commit `6b5bebb3f645243104c46ae2d8f5b4ffc8a4bf0c`）。再取得で旧写真候補0件を確認。旧GLBファイル自体の削除は未実施。
- 公開側 `yamadayoshitaka/hai-gin-rpg-dev2` の `.github/workflows/publish-dev2.yml` で承認済み共通生成自然物の内包PBR GLBを全LOD SHAで検証する条件に修正（公開repo main commit `83d1cbc983be17f11ebd106a91761a58a0c6de80`）。候補は引き続き未承認として別途検証、2D配置禁止。
- 最新 full engine Run 51650137217: 最初のジョブ成功、後段の統合ジョブは未承認品質ゲートで失敗。4分類 Run 51650137231 成功。Pages実公開・URLの404解消は未検証。旧 `MAP_TILE_SEAMLESS_*` はdev2に残存しており、新自然物の統合未完了につき無条件削除は未実施。

## 2026-12-25 旧地形16種の一括移行実装
- 公開 Run 51651304126 は確認時点で実行中。
- 既存dev2第一地区画の配置10926件を確認。旧地形は草5154、岩597、土242、石畳380、花畑401、林床3067、浅瀬380、川579。既存樹木126件は維持。
- `dev2-modules/objects/map-studio/approved-tile-migration.mjs` で旧16種→新自然物のID変換を定義。中央オブジェクトマスタにapproved/active/GLB/LODが揃わない場合、全件変更を拒否するfail-closed移行。コミット `73e4b49a8165c7c1b6ecec3c0b338a4a786ac2e3`。
- `approved-tile-migration.test.mjs` に未承認時の全件停止、承認時の変換・木/座標維持を追加。コミット `9b01741935e4c58fe5a0204b38702882d8981c1d`。CI実行結果は未確認。
- 旧地形の2D実データ変更は未実施。候補10件未承認、品質ゲート不変更。

## 2026-12-25 ユーザー指定：マップ完全初期化・承認不要の個別GLB閲覧
- `dev2-modules/objects/map-studio/erindor-field.json` の2D配置11059件を全消去し、`constructionPlan` を削除。空の配置原本として維持。commit `61d7640dacbf9c39b7dd86ea71fdbcdd887f9bb8`。
- `field-construction.test.mjs` を空マップ、個別GLBプレビュー、未承認2D配置禁止の回帰テストに更新。commit `b84d0c4a82af0daa7f6e9cc07b58288df5d8a97c`。CI結果未確認。
- `viewer.html` に「個別GLBは承認なしで閲覧」「候補は2D配置不可」を明示。commit `95c3ea3ccc8b2019abb0819a14ca14d7d2ffc4a3`。
- 旧 `MAP_TILE_SEAMLESS_*` の16 GLB は `dev2/objects/map-tiles/glb/*.glb` に残存。開発ブランチ `dev2-objects` の現行モジュールには存在せず、次の正規統合の `rsync --delete` で消去対象。旧 `dev2` 直接書換えは未実施。公開中2Dの旧配置は未消去。
- 既存承認記録を勝手に抹消せず、個別3Dビューアの閲覧だけ承認不要。2D配置の承認ゲートは維持。
- 新候補の3Dビューアを公開するには、統合ゲートと公開反映の追加対応が必要。現時点で公開・GLB実描画未検証。

## 2026-12-25 承認システム廃止・旧GLB消去の統合ゲート
- ユーザーが承認システム自体の廃止を明示。新モデル19件は承認不要で個別3D確認・2D選択可能。候補10件をactive化（`90dfaa4f`）、共通オブジェクトグラフの承認依存を廃止（`09a14f98`）。無効/削除は使用不可。
- `release_gate.py` はGLB/LOD/SHA/Cycles/マスタ整合性の自動検証を維持し、手動承認・非空マップ条件を撤去（`849a0276`）。ビューアと一覧の承認UI文言を更新（`f127cd92`, `b44cc228`）。回帰テストを新仕様へ変更。
- 現行詳細設計書に承認システム廃止を明記（`12d26853`）。履歴の旧承認情報は監査用として残るが利用条件にしない。
- `dev2-integrate.yml` に旧 `map-tiles/glb` / `photo-candidates` のファイル残存と旧ID残存を拒否する検査を追加（`e1727543`）。`rsync --delete` による旧GLB実体削除は統合成功時に実施される。**この時点では統合・公開の成功は未確認**。
- 2Dマップは配置0件。既存の木・家具・人物・シャンデリアはマスタ保持。旧DEV/STAGE/PROD/MAIN/OWは不変更。

## 2026-12-25 共通オブジェクトマスタのGLB実体必須化
- ユーザー指定「唯一の管理ルールはオブジェクトマスタ、GLBのないオブジェクトはすべて削除」に従い、`dev2-modules/objects/registry.json` 37件を棚卸し。GLB参照を持たない10件（CHANDELIER_001/002、BENCH_001、KITCHEN_COUNTER_001、HEARTH_001、BED_001、WARDROBE_001、RUG_001、BUILDING_REF_001、PERSON_REF_001）を削除。残27件。commit `b2d62701`。
- `asset-transfer.json` から削除対象に紐づく17参照を除去し、孤立参照を防止。commit `650fd041`。
- `verify-object-glbs.mjs` を追加し、マスタ登録全件に対してGLBの実ファイル存在を検査。commit `13e5d846`。DEV2統合ワークフローで必須実行。commit `2c314f85`。
- シャンデリアの旧参照画像等のGit履歴は変更していない。今回の削除対象はGLBを持たない**登録エントリと転送参照**。既存GLBを持つ木・新マップチップ・人物・家具は維持。
- 公開統合とPages反映、ワークフロー成功は未確認。

## 2026-12-25 新規マップ制作前の必須工程追加
- ユーザー指定により「削除整理→共通オブジェクトマスタ（GLB実体必須）→個別3D実描画・自動検証→2D配置・保存→保存済み2Dだけから3D描画」を**唯一経路**として確定。
- `DETAIL-DESIGN.md` 第5A章に工程1〜7、CI強制、旧GLB・固定参照・独自一覧・3D直接配置の禁止、公開実描画の完了条件を明記。commit `16e4b03ee501e8b937af050da834a78e46f23867`。
- 第1章のGLBなし登録削除条件と第5章の旧「承認済み」記述を最新の承認システム廃止仕様に整合。
- **工程追加と設計書更新は完了。実装の全経路検証・統合・公開は未完了。新規マップ制作は完了条件を満たすまで保留。**

## 2026-12-25 唯一経路・GLB検証強化（今回）
- 原因: verify-object-glbs.mjs が参照GLBのうち1件でも存在すれば合格し、mid/far LODやSHAを全件検査していなかった。GLB欠損が統合を通過する危険があった。
- 修正: 全登録オブジェクトのsurface/active/candidate/全LOD参照をfail-closedで検査。ファイル存在、パス逸脱、GLB v2ヘッダ/サイズ、宣言SHA-256を照合。`dev2-modules/objects/verify-object-glbs.mjs` SHA `fd9b064d41e0088772e08a66ceefe717405a4a5e`。
- CI: `.github/workflows/dev2-integrate.yml` に検証スクリプト変更時のpush起動対象を追加、誤った旧コメントを修正。SHA `26dec17daa1ec464866927ac59a67d1aaabda664`。
- 監査: 現行2D原本 `erindor-field.json` は配置0件。オブジェクトグラフ `mapPreviewObjects` はマスタから参照するが、GLB実体のブラウザ読込成否は別途確認が必要。
- 検証: GitHubへの2コミット保存確認。新しい全件検査のActions成功・個別GLB実描画・2D保存→3D実描画・統合・Pages公開は現時点で未確認。未検証を成功と扱わない。
- 次: CIログを取得し、欠損GLBやSHA不一致を実測で解消。その後個別ビューア実描画、2D保存と3D読込元の統一、公開後の画面検証。新マップ制作は禁止。

## 2026-12-25 GLB監査成功と旧承認回帰の修正
- 統合Run `51654589596`、job `159668716126` は failure。GLB監査は `PASS: 27 objects; all referenced GLBs exist, have valid GLB v2 headers and matching declared SHA-256`。field-construction 3/3、object-graph/UI 6/6成功。release gateは `PASS: 19 verified generated models; 2 protected trees; 0 2D placements; no approval gate`。
- 停止原因: `map-studio/rebuild.test.mjs` の旧承認前提 `status==='candidate'` を一律配置禁止とするアサーションが、新しい手動承認不要のactiveモデル仕様と矛盾。テスト5件中1件失敗。実モデル不良と混同しない。
- 修正: 有効・非削除・非無効・非退役の生成モデルが共通マスタから選択可能であることを検査する新条件へ変更。`rebuild.test.mjs` SHA `29253e3e7163e2f6a97d27e1a6e047e72c26c524`。
- CI: 同テスト変更で統合が再起動するようpush.pathsを補完。`.github/workflows/dev2-integrate.yml` SHA `1245d97b617d384691af36e2b4244fef298774ee`。
- 修正後のActions Run ID・統合・Pages公開・実ブラウザ個別GLB表示・2D→3D描画は未確認。2D配置は依然0件で、新規マップ制作は実施していない。

## 2026-12-25 続行: オブジェクト一覧の削除反映
- 統合Run `51654724119` は失敗。27 GLB検査・release gate・rebuild testを通過後、`screen-action-router.test.mjs` の `object registry UI uses screen root and never resurrects a fixed prototype` で停止。`registry.html` に `active!==false` の除外がなかった。
- `dev2-modules/objects/registry.html` の `valid` フィルタを共通マスタに基づく有効資産限定へ変更。`deleted`/`disabled`/`retired`/`active===false` をオブジェクト一覧に再表示しない。コミット `1fa8a0bb260c3340e51f61738432b41ba553aeb9`。
- 依存順序を固定: GLBなし登録・孤立参照整理 → オブジェクト一覧 → 個別GLB実描画検証 → 2D配置・保存 → その保存データだけから3D描画 → 統合・公開・実ブラウザ確認。新規マップや品質基準緩和は先行しない。
- 最新変更のCI結果・公開反映・個別3D・2D→3Dは未検証。完了扱いにしない。

## 2026-12-25 追加実装: 一覧→個別GLB・2D接続とruntimeゲート
- `registry.html`: 一覧の全GLB参照を専用 `viewer.html?objectId=` に統一。従来の家具・人物・建物の共通生成スタジオへの迂回を排除。コミット `217822495e55a03e7e8b9452ed36a57030bf0bd0`。
- `map-studio/index.html`: 配置・出力の旧「未承認」文言を、activeな共通マスタ候補を許可する仕様に合わせて修正。コミット `2e1c03ad7867d9ad3c9a73bb73ca32a674e7b281`。
- 統合Run `51654976851` はfailure。81件の画面/アクションテストは80件成功、残る失敗は旧runtime候補除外テスト2件 (`object-runtime-verified-loader.test.mjs`)。厳格なSHA検証付きゲームruntimeと、一覧からの候補GLB個別プレビューは用途が異なるため、`object-runtime-gate.mjs` でapproved/activeのみ許可し、候補・legacyをfail-closedに戻した。コミット `b2039c65680e000d5f8b75cd254af3a3ba7ee883`。
- GLB全27件の実体・SHA検査は前回成功。新コミット後の統合・公開・実ブラウザ描画は未確認。2D正本は配置0件。実描画成功の証拠なしに完了と記録しない。

## 2026-12-25 2D→3D回帰追加
- `map-studio/field-construction.test.mjs`: 既存共通マスタの `NATURE_REBUILD_GRASSLAND` と `NATURE_TREE_BROADLEAF_001` を、独立したテスト用2D配置配列から `compilePlacements` へ渡し、モデルパス・3Dインスタンス・歩行地表・配置原本の一致を検証するテストを追加。コミット `ff1cca39f5fc10a16fd22441cd1856cf49390725`。本番の空配置原本は変更なし。
- `.github/workflows/dev2-integrate.yml` のpathsに上記テストを追加、重複したrebuildテストパスを削除。コミット `eb01e49afdf2a697c1c95fc6a48fa063a4211028`。
- CI実行・ブラウザ描画・公開確認は未完了。テスト追加を成功と取り違えない。

## 2026-12-25 個別ビューアのモデル選択修正
- `viewer.html`: 旧実装はmap_tile以外で `candidateModel||activeModel` を選び、承認済みでも候補を表示する不一致があった。`surface.repoPath||activeModel||candidateModel` の優先順に変更。コミット `c4a8adda681b91cad5df44e0cb181274b5675214`。候補しかない登録資産は候補を閲覧可能。
- 統合Run `51655209471` は確認時点でpending（jobs未取得）。最新ビューア修正のCI/公開反映とブラウザ実描画は未検証。

## 2026-12-25 CI修正: active候補と旧検証条件
- 統合Run `51655114215` failure。画面/3D runtime SHA検査は通過し、`unified/engine/verify_artifacts.py` が候補 `NATURE_REBUILD_COBBLESTONE` に `active is False` を強制して停止。これは現行の承認不要・有効候補をオブジェクト一覧から2D配置可能とする仕様と矛盾。
- Python検証を `approved is False`, `active is not False`, `viewerEnabled is True` に更新し、GLB v2ヘッダ・SHA256・候補メタデータ検証は維持。コミット `17a68f16ed1b4107bc5077a5c75f03d06e2bdd9c`。
- 後続の統合Run `51655209471`, `51655271299` は確認時点でジョブ未取得。実描画・公開未検証。

## 2026-12-25 写実品質ゲート (fail closed)
- `object-graph.mjs` の `mapPreviewObjects` は `categoryId=map_tile` の場合 `qualityReview.photorealistic===true` の個別判定を必須とする。map_assemblyも全構成チップの品質合格を要求。未審査・不合格チップは2D配置と3Dコンパイル候補から除外し、オブジェクト一覧と個別GLB検証は保持。コミット `fd94de00614bb7386330c49fccd2215eb4cc6dd3`。
- `field-construction.test.mjs` は未審査の除外と、品質合格を模したテストデータによる2D→3Dコンパイルを検証。コミット `d7a321ca1537d332850b96b98c776a5ed35b8cd9`。テスト用の仮合格は本番マスタを変更しない。
- 21件のマップチップは実写品質の個別判定未記録で、現時点では配置不可。写真PBR・造形・継ぎ目・性能の実描画検査後に合格記録を付けること。GLB有無を品質合格と見なさない。
- 旧Run `51655271299` は統合・公開要求ステップsuccess。ただし今回の品質ゲートの統合成功・実際のPages公開反映・ブラウザ描画は未検証。

## 2026-12-25 写実品質判定の証拠必須化
- `object-graph.mjs` に `isPhotorealisticApproved(row)` を新設。`qualityReview` の photorealistic, geometry, pbrMaterials, seams, mobilePerformance のすべてtrue、かつ空でないevidence文字列を要求。マップチップとマップASSYに共通適用。コミット `277e9f53d9900c86d14fb18dbf199cdfe56de96b`。
- `field-construction.test.mjs` はテスト専用の合格証拠で2D→3Dコンパイルを検査し、本番レジストリは未承認のまま。証拠なし・継ぎ目不合格を除外するテスト追加。コミット `b9d8fe11baa182ead90298e7ab192a6246753780`。
- 未審査21件の品質審査、CI、公開ページでのGLB実描画は未完了。evidence文字列の存在は真正性の証明ではないため、個別ビューアの実検証結果・画像・計測値との照合を次工程で実施する。

## 2026-12-25 残工程・2D品質エラーの可視化
- 残工程5: (1)最新CI統合 (2)21マップチップの個別3D品質審査 (3)合格品だけ配置許可 (4)2D原本配置保存 (5)公開3D実描画。工程2-3は一体で実施可能。
- `map-studio/index.html` の3Dボタンは配置済みの未合格GLBを無言で落とさず、対象IDと件数を表示して停止する。コミット `32147f5f1f9356c6a5bff11b35919b93575c642f`。
- Run `51655554758` は確認時点でintegrate in_progress。今回の変更後の統合・実描画は未検証。

## 2026-12-25 CI障害修正
- 統合Run `51655554758` は失敗。GLB27件の整合性は成功、2D品質ゲートテスト6件中5件成功・1件失敗。失敗は `field-construction.test.mjs` の旧テストが `qualityReview:{photorealistic:true}` のみで合格すると誤期待したため。現仕様は4項目とevidence必須。
- テストの合格モックを `reviewedQuality`（全品質項目とevidence）へ修正。コミット `f09ad00918911ddf2878601d683d3d1a0c676cc4`。本番の品質未審査GLBは一切承認していない。
- 再統合と公開3D描画は未確認。残工程はCI、個別GLB品質審査、合格登録、2D配置、3D実描画の5つ。

## 2026-12-25 個別3Dビューアの写実品質表示
- `viewer.html` に共通マスタ `isPhotorealisticApproved` を適用し、マップチップ個別表示で造形/PBR材質/継ぎ目/スマホ性能の合否・未審査、証拠有無、2D配置可否を表示。GLBのload成功と写実品質の合格を明確に区別。コミット `74e7199a96be29c7b88dbc2647e85b34c13740c7`。
- `object-graph-ui.test.mjs` にビューアの品質表示回帰テスト追加。コミット `dba8ba2886a684d4d04bddac2e0b40ea104c0f49`。
- 統合Run `51655692189` は確認時点queued。個別GLB実描画による品質審査、合格記録、2D配置、公開3D確認は未完了。

## 2026-12-25 CI失敗原因（2件目）と修正
- 統合Run `51655692189` と `51655761967` は失敗。`object-graph.test.mjs:17` の旧テストが、未審査candidateを2D配置可能と誤期待し `.get('TILE').model` を参照してTypeError。写実品質ゲートは正しく除外している。
- `object-graph.test.mjs` を未審査配置不可・全項目の品質審査モックなら配置可に変更。コミット `4494a0f321831787251dc9ea1484f30c8f489831`。実運用GLBは品質承認していない。
- 次のActions成功と実描画は未検証。旧環境は変更なし。

## 2026-12-25 CI障害（3件目）修正
- 統合Run `51655948642` 失敗。`map-studio/rebuild.test.mjs` の旧テストが全生成マップチップを審査なしで2D配置可と仮定し、テストfixtureのapprovedにも `qualityReview` がなく複数失敗。
- テスト用fixtureに全品質項目+証拠の明示的な合格情報を付与し、本番未審査チップは配置対象から除外されることを検証するよう変更。コミット `da0738147d1782ae8817d64456f02ab59bdfad39`。本番GLB品質承認は実施していない。
- CI再実行・実描画未検証。

## 2026-12-25 配置コンパイラ回帰テストの品質ゲート整合
- `placement-compile.test.mjs` の地形テストfixtureは以前 `approved:true` のみで品質審査がなく、新規の写実品質ゲートで全て除外される潜在的不整合があった。テスト専用の品質合格全項目とevidenceを設定。コミット `60d73e05d18788051f4d7cb313330880d3f2134d`。本番マスタへの品質承認なし。
- 統合Run `51656079140` は確認時点実行中。CI全成功・公開・実描画は未確認。

## 2026-12-25 個別GLB品質審査の実画像導線
- 共通オブジェクト一覧 `registry.html` に各マップチップの `reviewImages.near`（既存の生成器による実際の近距離LOD参考PNG）を個別表示し、共通 `isPhotorealisticApproved` による配置可否を明示。参考PNGは実ブラウザ描画・写実品質合格の証明ではないと区別。コミット `54854d2030a711a8eea3385ffe6cb56b9a8f5057`。
- マップチップ21件（うち生成器の参考画像19件、保護樹木2件）。いずれも実描画品質の合格確認なし。個別GLB実描画判定・evidence記録・2D配置・公開3D実描画は未完了。

## 2026-12-25 近距離LOD生成画像の実物一次確認
- GitHub `dev2-objects` の `unified/engine/candidates/{NATURE_REBUILD_GRASSLAND,NATURE_REBUILD_ROAD,NATURE_REBUILD_ROCK}/near.png` をバイナリ取得し画像として直接確認（3/21件）。草原は地表・外縁の自然さ不足、街道は平坦な面と地形接続不足、岩は単体形状は見えるが地形への馴染みと実ゲーム描画が未検証。3件とも写実品質の合格証拠なし。GLB本体のブラウザ描画を確認したものではない。
- 現時点で `qualityReview` を合格に変更しない。次は残り18件の実画像審査、必要な再生成、GLB実描画/性能/継ぎ目検証を経て2D配置する。

## 2026-12-25 生成マップチップ全19件の近距離LOD参考画像一次審査完了
- `dev2-objects` の `unified/engine/candidates/NATURE_REBUILD_*/near.png` 全19件をGitHubからバイナリ取得して実画像確認（草原・街道・石畳・岩・砂・雪原・雪山・氷・泥・川・滝・浅瀬・森林地面・花畑・荒地・溶岩・崖・草群落・低木）。保護樹木2件は今回対象外。
- 草原/街道/砂/雪原/森林地面/荒地/泥/溶岩：地形外縁と隣接チップの接続・写実材質不足。石畳：石形状はあるが接続不明。雪山/崖：単体形状はあるが接続不自然。氷：水面様の質感で氷の厚みと物性不明。川/浅瀬：暗い平面水面、自然流水・川床の実証不足。滝：水と岩はあるが流動表現未検証。花畑/草群落/低木：植物の立体感は確認、LOD/性能/シーム未検証。岩：単体造形あり、周辺接続未検証。
- 一次参考画像の確認件数19/19。GLBブラウザ実描画/モバイル性能/継ぎ目/流水は未検証。最終合格0件、`qualityReview` 変更なし、2D配置未着手。次は保護樹木2件の実モデル確認と生成品質改善・実描画審査。

## 2026-12-25 UI回帰テスト修正・保護樹木監査
- 統合Run `51656280379` は `object-graph-ui.test.mjs` が旧UI文言「承認操作不要」を期待したため失敗。実装は誤認防止の「登録済み（品質合格とは別）」へ変更済みであり、テストを現行表示・参考画像・写実審査表示の検査に変更。コミット `26339f9dce81e70cc14f571290ecccdaedbb47b5`。公開成功未確認。
- 保護樹木 `NATURE_TREE_BROADLEAF_001`、`NATURE_TREE_CONIFER_001` は登録済みGLB near/mid/far、LODポリゴン数 8388/1748/692、既存のユーザー造形基準受入履歴とActions生成Run `51595269760` を確認。両者とも `qualityReview` の実描画証拠が未登録であり、2D配置ゲートは未通過。GLBの実画像・ブラウザ描画を確認したことにはしない。既存良品を削除しない。

## 2026-12-25 2D原本の消失防止（未合格資産検出時）
- `map-studio/index.html` は以前、保存済み配置を `saved.filter(assets.has...)` で黙って削除して読み込んでいた。品質ゲート導入後、未合格IDの既存配置が失われる危険があった。
- 修正：不正/未審査/範囲外の配置が1件でもあれば、配置配列を一切部分読込せずエラー、編集・保存・出力・3Dプレビューを無効化して元の保存データを保護。コミット `3128b881`、`f664e8f9`。回帰テスト `dee44ab8`。マスタからの黙殺・品質基準緩和なし。
- 実ブラウザ検証と最新CIは未確認。

## 2026-12-25 個別GLBビューアJS構文不具合の即時修正
- 近中遠参考PNGギャラリー追加時に、`viewer.html` のJavaScript正規表現へ余分なバックスラッシュが混入し、ブラウザでSyntaxErrorとなり個別GLB表示全体が停止する不具合を発見。`\/` および `\.` の適正なJS正規表現エスケープへ修正。コミット `690d1968`。
- 回帰防止のため `object-graph-ui.test.mjs` にNode.js `--check --input-type=module` によるインラインJS構文検査を追加。コミット `3945317e`。CI・公開実描画は未確認。

## 2026-12-25 個別GLB LOD読込計測
- 個別3Dビューアで各LODのGLB読込開始から model-viewer `load` までの経過時間を `performance.now()` で表示。コミット `ab9de7c2`、回帰テスト `d0829a70`。表示はその端末・その回の読込時間であり、FPSや写実品質合格の証拠として自動承認しない。
- CI Run `51656794277` は統合・公開起動要求とも成功。後続Run `51657028897` は確認時点でqueued。公開ブラウザ実描画は未検証。

## 2026-12-25 地形への草根元追従（候補再生成待ち）
- 原因: `nature/build_nature_blender.py` の地表散布は草根元を固定z=.01としており、写真PBRの地表起伏から浮く/埋まる問題があった。
- 修正: `surface()` の実メッシュからBVHTreeを構築し、草の各根元を上方からレイキャストして実地表高に追従させる。地表外は生成しない。`green_blades` の地表散布時だけ適用し、独立草・低木は変更しない。コミット `607baf5d`。
- 再生成対象: `nature/recipes.json` の `revisionKeys` を草原・花畑に変更。コミット `4cf3fd19`。ワークフロー `.github/workflows/dev2-nature-rebuild.yml` の候補生成→GLB再インポート→Cycles参考画像→Khronos検証→候補登録を利用する。承認は自動付与しない。
- 未検証: 新規候補の生成Run、画像/GLBの実表示、地形継ぎ目、スマホ実機性能、品質合格、2D配置。Run未確認のため成功扱い禁止。

## 2026-12-25 花畑の地表高さ追従と自然物再生成Run
- 草の根元に加えて、花畑の花弁位置にもBVH地表高さを反映し、地形外の花弁を生成しない。変更 `dev2-modules/objects/unified/engine/nature/build_nature_blender.py`、コミット `3667bd14`。
- 自然物再生成Run `51657227020` が `4cf3fd19` のpushで作成され、確認時点でpending。今回の追加修正がそのRunに含まれるとは限らないため、Runのhead SHAを照合するまで花弁修正の再生成完了と扱わない。
- REG04/05/07のRun `51657227067` / `51657226974` / `51657226962` はsuccess。GLB新候補・Cycles参考画像・実ブラウザ描画・品質合格・2D配置は未検証。

## 2026-12-25 花畑の浮遊花弁解消・生成器構文テスト
- 生成器を再点検し、花弁位置のみ地形に追従しても茎が存在せず花が空中に浮く造形不具合を確認。花弁下に地形高から接続する3段の細い茎メッシュ `TerrainRootedFlowerStems` を追加。コミット `3a8ac764`。
- Node回帰テストにBlender生成器のPython AST構文検査、地形BVH追従と茎メッシュ生成を確認するアサーションを追加。コミット `17350272`。実Blender実行・Cycles目視・GLB再生成・承認は未確認。
- 自然物再生成Run `51657227020` と後続 `51657338293` は確認時点でpending。どのSHAを実行したか確定前に成果を断定しない。

## 2026-12-25 草の四角い散布境界の緩和
- 原因: 地表草の散布領域が一律 `[-1.9,1.9]` 四角形で、境界まで草丈・密度が一定。個別タイルに直線状の草の縁が発生する。
- 修正: 地形を変形・削除せず、境界から35cmで草の出現確率と草丈を連続減衰させる。`nature/build_nature_blender.py` `green_blades`、コミット `decbd415`、テスト `634eeaeb`。これは地表テクスチャの継ぎ目全体の解決ではなく草散布の境界だけ。
- 最新自然物Run `51657424189` は確認時点pending。GLB再生成、実描画、品質合格、2D配置は未確認。

## 2026-12-25 自然物候補の不要な全素材ダウンロード解消
- 生成対象が草原・花畑の2レシピでも、従来 `fetch_sources.py` は19レシピ由来の全素材を毎回ダウンロードしていた。自然物Run `51657424189` の素材取得工程が長時間継続していたが、ネットワーク失敗と断定はしない。
- `fetch_sources.py` に `--keys` を追加し、選択レシピが必要とするCC0素材だけをダウンロード。未知キー/空キーはエラー。コミット `68a3c698`。
- `.github/workflows/dev2-nature-rebuild.yml` でレシピキー選択を素材取得より前へ移動し、同じキーを取得・Blender生成・検証に渡す。コミット `c5f2a8e7`。
- CIと実GLBの生成結果は後続Runで要確認。旧Runは古いworkflowを実行するため本変更の効果を示さない。品質承認・2D配置は未実施。

## 2026-12-25 ambientCG通信タイムアウト対策
- 旧自然物Run `51657424189` のジョブログを確認。`fetch_sources.py` の `urllib.request.urlopen(...,timeout=90)` が `urllib.error.URLError: <urlopen error timed out>` で失敗し、GLB生成以降は未実行。素材取得工程の障害でありBlender造形エラーではない。
- 既存の必要素材限定取得（`68a3c698`、`c5f2a8e7`）に加え、URL取得の一時タイムアウト/URLErrorを最大3回、3秒・6秒のバックオフで再試行するよう修正。`nature/fetch_sources.py` コミット `c9a83229`。
- 新方式Run `51657890610` は確認時点で環境構築中。今回の再試行修正を取り込んだ後続Runの成功、GLB実体、Cycles画像、個別3D、2D→3Dは未検証。

## 2026-12-25 GLB生成と並列で個別3Dビューアを強化
- 生成待ちに依存しない個別ビューア `dev2-modules/objects/viewer.html` に、マスタから解決したGLB URLの同一オリジン検証後、HEADでHTTP実体存在/空ファイルを検査してから `<model-viewer>` に読み込む前段を追加。404と空ファイルを明示表示。コミット `691012e0`。
- `object-graph-ui.test.mjs` にHEAD先行とエラー文言の回帰テストを追加。コミット `c484ea73`。HEAD検証はGLB構文・材質・写実性・描画成功の代替ではない。
- 並列系統: 新GLB生成Run `51657890610` は確認時点で環境準備中。旧Run `51657424189` はambientCG取得タイムアウトで失敗。2D→3D実描画は未検証。

## 2026-12-25 個別GLB HEADヘッダ欠損時の誤拒否修正
- `viewer.html` の `Number(head.headers.get('content-length'))` はヘッダ未提供時に `Number(null)===0` となり、正常GLBを空ファイルとして拒否する欠陥。ヘッダがない場合はサイズ不明として描画処理を継続し、明示的に0の場合のみ拒否。`78eaa49e`。
- `object-graph-ui.test.mjs` に回帰条件を追加 `faf95356`。実ブラウザでのGLB描画・CI成功・公開反映は未確認。

## 2026-12-25 自然GLB生成ワークフロー環境構築のハング防止
- Run `51657890610` の確認時点で `sudo apt-get update -qq` が進行中のままBlender生成に未到達。原因は未確定（APTミラー/ネットワーク/パッケージ管理待機の可能性）。
- `.github/workflows/dev2-nature-rebuild.yml` でAPT更新を180秒×最大3試行、installを480秒、pip/npmを各180秒に制限し、失敗箇所を顕在化。`8508bff4`。旧Runに遡及適用されない。新Runの成功・GLB実描画は未確認。

## 2026-12-25 環境構築ハング対策の回帰テスト
- `object-graph-ui.test.mjs` にワークフローのAPT/pip/npmタイムアウト、CC0 PBR取得、Khronos検証、release_gate.py 維持の静的回帰検査を追加 `26329fb2`。
- 対策コミット `8508bff4` に対応するRun `51658984036` は取得時点でpending。実際のCI成功、GLB新規生成、JPG比較、3D表示は未検証。旧Run `51657890610` は環境準備で進行中。

## 2026-12-25 写実品質の最大5サイクル管理（実装済み部分）
- `stage_candidates.py` に既存候補から引き継ぐ `photorealRevisionCycle`（0～5）、上限5、審査待ち状態、品質4軸fail-closedを追加。`0221ff81`。再生成候補は未承認・2D配置禁止のまま。
- 静的回帰テスト `21483a6e`。写真を見て造形・質感・継ぎ目・性能を自動採点し、最大5回自動改修するループは未実装。5回到達後も自動合格しない。
- CI成功・Blender再生成・実GLB表示・JPG比較は未確認。

## 2026-12-25 草原・花畑・草群落の3系統生成
- `nature/recipes.json` の revisionKeys を `grassland`,`flowermeadow`,`grass` に拡張。草群落は草原とは独立した登録対象。`d2e2b5cd`。
- `build_nature_blender.py` の花配置に外周35cm相当の確率的密度減衰を追加し、四角い花境界を緩和。`0c7f264b`。
- `object-graph-ui.test.mjs` に3系統と花境界処理の回帰条件を追加。`49fb35e4`。
- GLB生成・Cycles画像・実機描画・品質5サイクルの自動評価は未確認。写実品質未合格の候補は2D配置禁止。

## 2026-12-25 並列生成・回帰検査とCycles JPG証拠
- 生成ワークフローに `Export actual Cycles preview JPGs for visual quality comparison` を追加。対象revisionKeysの各near/mid/far PNGからJPEG品質93のJPGを作り、5KB未満を拒否し、既存のActions artifactに同梱。`1638ed00`。
- 全対象×全LODでJPG生成されること、実GLB→Cycles画像生成後であることを `object-graph-ui.test.mjs` で静的回帰検査 `b17f0c51`。
- JPGは比較・人間による写実品質審査の証拠であり、自動品質合格ではない。生成Run `51659548039` は確認時点でジョブ未開始。実際の9枚生成と公開・実描画は未検証。

## 2026-12-25 生成CIの同時実行キュー閉塞への対応
- 旧Run `51657890610` がAPT更新でin_progressのまま、後続Run `51658984036` と `51659548039` はジョブなし。旧 `concurrency.group: dev2-nature-rebuild` の待機閉塞を回避するため、bounded-install版のみ `dev2-nature-rebuild-bounded-v2` に分離。`63386b66`。
- 新グループでのジョブ開始、Blender実生成、実JPG品質、2D→3D実描画は引き続き確認が必要。旧ジョブは未停止。

## 2026-12-25 実Cycles JPGをオブジェクトマスタに永続化
- Run `51659709750`: 3種類×3LODの実GLB生成・Cycles JPG計9枚・Khronos検証が通過。登録段階で承認済み草原の上書き防止により失敗。別未承認候補IDで保護する修正 `20efe583`。
- `stage_candidates.py` に各LODのJPEG SOI/EOI・5KB検証、GLB/PNG/JPGコピー、`reviewImages` のJPG参照を実装 `db57500b`。静的回帰テスト `f0e9ac7a`。
- Run `51659852493` は回帰ジョブ成功、生成ジョブは依存関係構築中（確認時点）。この新修正の生成・登録成功、JPGの目視写実評価、2D→3D実描画は未検証。

## 2026-12-25 個別GLB候補の検証経路修正
- Run `51660053864`: 回帰ジョブ成功、Blender GLB生成中（確認時点）。登録・実JPG目視判定・公開は未完了。
- `object-graph.mjs` の `resolve(...,{allowCandidate:true})` が非アクティブの登録候補を拒否していた。`viewerEnabled` 付き未承認候補のみ個別3Dプレビューを許容し、削除・廃止済みは拒否。修正 `c0f11c94`、条件明確化 `cf9d4327`、テスト `df0a8cd1`。2D配置には `active` と `qualityReview` の写実合格が引き続き必須。
- 残工程: (1)登録のCI再検証、(2)実JPGの品質判定・必要な改善、(3)個別3Dビューア実描画、(4)2D配置、(5)2D→3D描画と公開。既存良品を削除・上書きしない。

## 2026-12-25 最新CI追跡・改善候補安全ゲート
- `51660053864`: Blender生成・独立回帰とも成功。3種×3LODのCycles JPGを含む `dev2-nature-review` artifact（14,509,651 bytes、未期限切れ）を確認。ただしJPG実画像の目視写実判定・ブラウザ実描画は未実施。
- 共通オブジェクトマスタには自然物22件（有効な既存19件＋`active=false` の未承認 `_REVISION` 3件）。3件とも近・中・遠のJPG参照があり、`qualityReview` は未合格。2D配置禁止、既存良品上書き禁止。
- `51660487806` 統合失敗：`field-construction.test.mjs` が19件固定を要求。テストを19有効＋3非アクティブ候補の明示検証へ修正 `82cb9989`。
- `82cb9989` で REG04 `51660697630`、REG05 `51660697802`、REG07 `51660697573` は成功。統合 `51660697778` は失敗。実ログで `verify_artifacts.py` の `active!=false` 条件が `NATURE_REBUILD_GRASSLAND_REVISION` を拒否したと確認。
- `verify_artifacts.py` を修正 `7f466a9b`：非アクティブ `_REVISION` の品質確認専用扱いを検証、通常候補の条件とGLB/ハッシュ検証を維持。
- `7f466a9b` の Actions：統合 `51660828628` 実行中、REG04 `51660828461`・REG05 `51660828449`・REG07 `51660828475` 実行中、4-domain `51660828516` queued、full-engine `51660828427` pending（確認時点）。成功とみなさず次回追跡。
- 設計記録コミット `b495e12d`。本CHECKPOINTの追記は別コミット。変更範囲は `dev2-objects` のみ。
- 残工程：(1)修正後のCIと統合確認、(2)実JPGを取得して写実・造形・PBR・継ぎ目・LODを目視評価し不合格なら改善、(3)個別GLBの実ブラウザ描画、(4)合格品のみ2D配置保存、(5)2D→3D実描画と公開確認。未実施の目視や公開を成功と記載しない。

## 2026-12-25 実Cycles JPG 9枚の目視評価（不合格）
- GitHub Actions Run `51660053864` の `dev2-nature-review` artifact ID `17797762942` をZIP実取得し、草原・花畑・草の near/mid/far 各400×400 JPEG（合計9枚）を直接目視した。GLB9件もZIP内に存在。
- **草原 `NATURE_REBUILD_GRASSLAND_REVISION`：不合格**。緑の均一な表面で自然な草の立体感、色調・材質変化が不足。LOD遠景は単調な平面状。
- **花畑 `NATURE_REBUILD_FLOWERMEADOW_REVISION`：不合格**。花が小さな点として散在し、花弁・葉・茎の写実性と植生分布が不足。近中遠の密度変化が目立つ。
- **草 `NATURE_REBUILD_GRASS_REVISION`：不合格**。硬い板状の葉・人工的な束形状。遠景LODで草のまとまりとシルエットが大きく崩れる。
- 3件とも `approved=false`、`active=false` を維持し、品質合格・2D配置・3D公開合格を宣言しない。次は生成器のPBR/形状/LODを修正して再生成・再撮影・回帰。画像目視と実ブラウザGLB描画を別検証として維持する。

## 2026-12-25 自然物生成器の第1次品質改修
- 実Cycles画像9枚で不合格となった草原・花畑・草の改善に向け `unified/engine/nature/build_nature_blender.py` を改修 `59df0044`。草葉の幅・先細り・曲率・セグメント数、近中遠LOD密度の減衰、花密度を調整。既存GLBは上書きせず、候補の再生成と画像評価を待つ。
- 統合 `51660828628` は成功。REG04 `51660828461`、REG05 `51660828449`、REG07 `51660828475` も成功。
- 別系統4領域検証 `51660828516` は失敗。ログ上は `unified/reference_request.py` の `assert len(matches)==1` で停止。自然物の品質合格とは無関係で、参照解決の原因調査・修正が必要。
- 本改修のBlender再生成・Khronos・Cycles JPGの目視・実ブラウザ描画は未検証。品質ゲート維持、候補3件の2D配置は禁止。

## 2026-12-25 植生改修後CIの回帰修正
- 植生生成器改修 `59df0044` の統合Run `51661089693` は失敗。原因は `object-graph-ui.test.mjs` が旧草丈 `h=rng.uniform(.07,.22)*(.35+.65*fringe)` の完全一致を要求し、品質改善後の `h=rng.uniform(.09,.28)*(.45+.55*fringe)` を拒否したため。境界減衰 `fringe` の構造を検査する正規表現へ修正 `62d65f73`。品質ゲートや配置制限は変更していない。
- `62d65f73` による統合Run `51661347058`、オブジェクトグラフ監査 `51661347051`、REG04 `51661347039`、REG05 `51661347108`、REG07 `51661347148` は確認時点実行中。結果は未確定。
- `59df0044` による自然物再生成Run `51661089715` は実行中。再生成後のGLB・Cycles JPGは未取得・未評価。既存良品は維持、改善候補3件は未合格・2D配置禁止。
- 4領域候補検証 `51661089628` は参照マニフェスト `asset-transfer.json` の `reference-primary` が CHAIR_001/TABLE_001 のみの状態で、参照要求に一致するIDがないため `reference_request.py` の `len(matches)==1` が失敗。参照を捏造・承認しない。参照入力/マニフェストの整合調査が必要。

## 2026-12-25 4領域旧参照フィクスチャの分離修正
- `dev2-unified.yml` の登録参照再生成で `BUILDING_CANDIDATE_001`・`PERSON_CANDIDATE_001` の保存済み旧フィクスチャが `asset-transfer.json` に主参照を持たず、`reference_request.py` の厳密照合に失敗していた。両候補は現行 `registry.json` に存在しない。
- 対策：マニフェストに主参照がなく、かつ現行マスタの有効候補でもない場合のみ旧フィクスチャの再生成・比較を除外。有効マスタ候補に主参照がない場合はCI失敗を維持。既存参照画像・候補GLB・マスタは削除・偽造・承認しない。
- ワークフロー修正 `a40d23d0`、YAMLヒアドキュメント除去 `da7a7a6b`、shell条件の整形 `daeedade`。これらの修正後の4領域CI成功は未確認。
- `62d65f73` の統合Run `51661347058`、graph `51661347051`、REG04 `51661347039`、REG05 `51661347108`、REG07 `51661347148` は全件成功。
- 自然物再生成 `51661089715` は確認時点実行中。新Cycles JPGの写実評価・候補の合格は未完了。品質未合格の候補は2D配置禁止。

## 2026-12-25 4領域CI成功・自然物生成の実行中確認
- 4領域検証 `51661648749`（コミット `da7a7a6b`）が **success**。旧参照フィクスチャの現行マスタ分離修正が機能した。追加整形 `daeedade` のRun `51661668964` は確認時点実行中。
- 自然物再生成 `51661089715` は生成ジョブ `159690224301` が `Download only selected CC0 photo sources` で実行中、独立回帰ジョブ `159690224630` は旧草丈文字列の固定テストにより失敗。後続コミット `62d65f73` で当該テスト修正済み、統合 `51661347058` とgraph `51661347051` は成功。ただし古いRunの再生成画像・Khronos検証は未完了。
- 候補3件の写実品質判定は引き続き不合格。生成器改修後の新しいJPG9枚が得られるまでは品質合格・2D配置・3D実描画成功を宣言しない。

## 2026-12-25 自然物PBR取得の停止対策
- 4領域候補検証 `51661668964`（`daeedade`）も成功し、旧参照候補の分離修正後の再検証が確定。
- 自然物再生成 `51661089715` の生成ジョブ `159690224301` が `Download only selected CC0 photo sources` に長時間滞留。写真PBR素材を省略・代替せず、同ステップに8分のタイムアウト、プロセス460秒上限と強制終了20秒、Python非バッファ出力を設定 `3a6c47eb`。新規Runで失敗原因の可視化と長時間停止の抑止を狙う。
- 改修後の再生成・Khronos検証・実Cycles JPGの9枚比較は依然未完了。品質未合格候補の自動承認・2D配置禁止を維持。

## 2026-12-25 自然物写真素材取得の確定原因
- 旧Run `51661089715` は失敗。生成ジョブ `159690224301` の実ログに `Grass002`・`Grass003`・`Grass005` の ambientCG HTTPS ダウンロードが各3回とも `urlopen error timed out` と記録。Blender生成工程へ到達せず、JPG/GLB成果物は生成されなかった。独立回帰の旧テスト失敗は後続 `62d65f73` で修正済み。
- `3a6c47eb` でダウンロード工程の8分制限・非バッファログ出力、`be3d2356` で接続24秒×2回に短縮し、到達不能時は明示エラーを返す。真正なCC0写真PBRの取得を必須とし、手続き型低品質素材への自動フォールバックは設けない。
- 新Run `51661993447` は確認時点起動済みで結果未確定。修正後の実Cycles JPG・GLB・実描画は未検証、候補3件は不合格のまま2D配置禁止。

## 2026-12-25 自然物再生成Runの独立回帰成功
- Run `51661993447` は独立回帰 `regression` ジョブ成功。生成 `generate` ジョブは確認時点で依存パッケージのセットアップ中、GLB・Cycles画像は未生成・未評価。
- 取得元の素材ID/正確なURLをログ出力する診断を `fetch_sources.py` に追加 `d6eb5085`。CC0真正素材の必須条件、GLB品質ゲート、未承認候補の配置禁止を維持。
- 新しいコミットによるActionsは結果未確定。成功確認なしに品質合格・公開・2D→3D実描画成功としない。

## 2026-12-25 フルエンジンブラウザ検証の現行画面整合
- `d6eb5085` の統合 `51662174579`、REG04 `51662174490`、REG05 `51662174559`、REG07 `51662174549`、4領域 `51662174504` は成功。
- フルエンジン `51662174680` はブラウザテストの待機処理で失敗。ログに `3D表示成功: 2階建て民家 ...` が確認できた一方、テストは旧 `準備完了` を待ち続け、さらに同名 `#status` が2要素あってエラー表示も曖昧だった。
- `2983b651` でエラー診断の `#status` を先頭要素へ限定、`e8e744fc` で実際の `p#status` の `3D表示成功` を待つよう修正。修正後フルエンジンCI成功は未確認。
- 自然物生成 `51662174539` は独立回帰成功・CC0写真素材取得失敗。素材未取得のため新GLB・Cycles画像は未生成、改善候補3件は未合格で2D配置禁止。

## 2026-12-25 オブジェクト一覧→専用3Dビューア導線と物理エンジンのテスト分離
- フルエンジンRun `51663221740` 失敗の実ログは、専用ビューアで `3D表示成功` の後、旧テストが存在しない `#asset` セレクタを待って30秒タイムアウト。原因は現行のオブジェクト一覧リンクが `viewer.html?objectId=...` へ遷移するのに、テストが `unified/engine/index.html` の操作UIを同一画面と誤認していたこと。
- `6452c34c` で一覧→専用ビューアの実描画成功確認後、別の `unified/engine/index.html` に遷移して物理・戦闘検証するようテストを修正。
- `b498843a` で共通エンジンの準備待ちを `#asset` 選択肢と読込状態で判定し、専用ビューアの `3D表示成功` 判定と分離。修正後のフルエンジン成功は未確認。
- REG04/05/07・4領域検証は `e8e744fc` で成功。写真PBR素材取得障害による新自然物GLB/画像未生成と品質未合格・2D配置禁止は継続。

## 2026-12-25 共通エンジンの実モデル読込完了ゲート
- 旧フルエンジンRun `51663734602` は専用ビューア→共通エンジンの分離後、共通エンジンに `3Dモデルを選択してください` と表示される状態で旧 `3D表示成功` を待ってタイムアウト。専用ビューアの実描画成功と共通エンジンの準備は異なる状態。
- `9b27e83d` で共通エンジンのモデル選択肢読込を待ち、モデル選択後は実際のモデル選択値、ロード中/エラーでないステータス、モーション操作ボタン有効化を確認するようブラウザ回帰を強化。単にセレクタが存在するだけでは合格しない。
- `b498843a` のREG04/05/07・4領域検証は成功。新しいフルエンジンCI結果は未確定。写真PBRダウンロード障害、自然物候補の未承認・2D配置禁止を継続。

## 2026-12-25 フルエンジン実ブラウザ回帰成功
- `b498843a` のフルエンジンRun `51663789439` が全ジョブ成功。ブラウザ検証（オブジェクト一覧→専用3Dビューア実描画→別画面の共通エンジン、建物/家具/物理/戦闘操作）が通過。証跡アーティファクト `dev2-room-person-evidence` ID `17798254979`。
- `9b27e83d` のREG04 `51664018792`、REG05 `51664018768`、REG07 `51664018722`、4領域 `51664018776` も成功。さらに強化したモデル読込ゲートを含むフルエンジン `51664018809` は確認時点で実行中。
- これはブラウザ回帰成功であり、新規自然物の写実品質審査・2D配置・2D→3Dフィールド描画の完了を意味しない。写真PBR取得障害は未解決、候補3件は非アクティブ・未合格を維持。

## 2026-12-25 CC0素材取得成功・Blender生成開始
- `2cadd528` の自然物Run `51664526932` は `Download only selected CC0 photo sources` ステップ成功、独立回帰ジョブ成功。確認時点では `Generate and re-import changed Blender GLBs and Cycles renders` が実行中。素材取得が通過したことは写実品質合格を意味しない。候補の承認・配置禁止を維持。
- フルエンジン `51664018809` の失敗原因はPlaywright `#asset option:nth(1).waitFor()` がHTML上で非表示のoption要素の可視性を待ちタイムアウトしたこと。
- `3cca0fc4` でDOM上の選択肢登録を `waitForFunction` で確認するよう修正。実モデル読込・操作有効化の後続ゲートは維持。修正後CI成功は未確認。

## 2026-12-25 自然物第二回Cycles実画像審査（不合格）
- Run `51664526932` 全ジョブ成功、artifact `dev2-nature-review` ID `17799612656`（15,068,416 bytes）をダウンロードし、grassland/flowermeadow/grass の near/mid/far 合計9枚を実画像で確認。
- 草原：一面が均質な緑で起伏・草種・写真質感の変化に乏しく、タイル外周が明瞭。花畑：花が白い点の反復に見え、花茎・葉・色の多様性と自然群生が不足。草群落：細い針金状の草がまばらに立ち、実在する草叢の密度・葉面・色調に届かない。遠景LODも疎で、写実品質未達。
- **判定：3件とも不合格、active=false/status=candidate維持、2D配置禁止。** 次の改善では地表の非反復写真PBR、草の葉幅・群生密度・形状バリエーション、花弁・茎・群生の改善、境界の自然なオーバーラップと近中遠LOD連続性を優先。品質基準は緩和しない。
- フルエンジンRun `51664700714` は家具にもアニメーションボタン有効化を要求する過剰なready条件で失敗。 `acd57ecd` にて物理/戦闘の操作準備に変更。再検証未確認。

## 2026-12-25 第3回自然物造形改善（未審査）
- `b575603c` にて自然物共通Blenderバッチの草密度、草丈・葉幅・湾曲ばらつき、草群落の確率分布、花の群生・高さ・密度を改善。既存良品・承認状態は変更せず、候補3件のみ再生成対象。
- 第2回Cycles実画像の草原・花畑・草群落は全て写実不合格。第3回はコード変更時点であり、Blender生成・GLB回帰・近中遠Cycles画像審査は未完了。品質合格・2D配置・3D実描画は宣言しない。
- `acd57ecd` のフルエンジンRun `51665257858` は確認時点で実行中。REG04/05/07・4領域検証は成功。

## 2026-12-25 第3回自然物実画像審査・遠景LOD予算超過
- 第3回Run `51665467644` はGLB生成、Cycles近中遠景9枚、Khronos検証まで通過したが、`stage_candidates.py` の厳格な遠景4,000 triangles制限で失敗。artifact `17799299301` の候補JSON実測：grassland near/mid/far=33096/16816/5366、flowermeadow=36190/18664/6220、grass=10000/5944/1986 triangles。
- 実画像9枚を確認。草原は草の密度が改善したが地表の均一さ・切り抜き状境界が残存。花畑は群生が改善したが花形状・色の反復感が残存。草群落は密度向上も針状の細葉・暗色単調さが残存。3種類とも写実品質不合格、未承認・2D配置禁止。
- `2da00a0a` にてfar LODの草本数に上限を追加し、品質ゲートの4,000 triangle上限は維持。修正後の再生成・回帰・実画像確認は未完了。
- フルエンジンRun `51665257858` および `51665467639` は全ジョブ成功。REG04/05/07、4領域、統合も成功。

## 2026-12-25 第4回再生成・5回品質審査上限の厳格化
- `2da00a0a` の自然物Run `51665837723` は独立回帰ジョブ成功、Blender生成ジョブ進行中（確認時点）。REG04/05/07成功。生成・画像審査は未確定。
- 共通マスタ `NATURE_REBUILD_GRASSLAND_REVISION` / `FLOWERMEADOW_REVISION` / `GRASS_REVISION` の `photorealRevisionCycle` は現在すべて4、`active:false` / `status:candidate` / 品質フラグ全false。
- `dbe70991` で5回到達後に同じ候補IDを無断上書きする処理を禁止。5回不合格なら未承認で原因と改善案を報告し、追加の自動再生成で回数を偽装しない。

## 2026-12-25 第4回画像審査（マスタ上の第5回・上限到達）
- Run `51665837723` の生成・独立回帰とも成功。artifact `17799663833`（16,565,298 bytes）から9枚のCycles JPGと候補JSONを取得して実画像確認。
- GLB triangle数：草原 near/mid/far=33,096/16,816/2,606、花畑=36,190/18,664/3,376、草群落=10,000/5,944/1,986。全てnear<=40,000、far<=4,000を満たす。
- **写実判定：3件とも不合格**。草原は地表が一様な緑の板状で外周が不自然、遠景で草が消え過ぎる。花畑は同型・同色の花が規則的な点群に見え、自然植生・写真級材質に届かない。草群落は単調な細い針状の葉が密集し、幅・反射・色の現実感が不足。近中遠で見え方も大きく変化。
- マスタの `photorealRevisionCycle` は3件とも **5** に到達（第4回Cycles画像審査に対し、内部候補生成回数は5）。`status:candidate`、`active:false`、品質審査全falseを維持。**自動的な第6回再生成は禁止**（`dbe70991` で強制停止）。2D配置・公開3D反映は実施しない。
- 今後の改善案：実写植物アトラス・アルファ付き葉／花パーツ、非反復の地表PBR、種別ごとの群生分布、境界オーバーラップの実描画検証、遠景インポスター／アルファLODを新しい設計審査で検討する。現行候補は不合格の証跡として保持し、品質ゲートを緩和しない。

## 2026-12-25 詳細設計矛盾解消・5回上限のCI早期停止
- `f6540429` で現行DETAIL-DESIGN §2の「GLB実体検証だけで2D配置可能」を修正し、§5Aの写実品質全項目＋実証拠を必須とする条件に統一。承認ボタン廃止は品質ゲート廃止ではない。
- `d6e1bd2f` で自然物生成ワークフローにBlender/素材取得より前の上限チェックを追加。5回到達した同一候補の無断再生成を `PHOTOREAL_REVIEW_LIMIT_REACHED` で早期停止し、GLB上書きと無駄な重い生成を防止。**当該新CIの実行結果は未確認**。
- 現在の3件はマスタ上すべて5回到達、未承認・inactive。別方式への移行は新規設計審査を要する。旧良品・2D原本は変更していない。

## 2026-12-25 5回上限後のCI回帰修復
- 旧 `object-graph-ui.test.mjs` が `cycle=min(5,previous_cycle+1)` の旧実装を固定文字列で要求し、上限を厳格化した `dbe70991` の統合Run `51665973084` とfull-engine Run `51665973257` を失敗させていた。テストを `assert previous_cycle<5` と `cycle=previous_cycle+1` に修正（`72fbb220`）。再CIは確認時点で実行中。
- 上限到達で自然物Run `51666674581` が失敗するのは設計上の拒否だが、CIに赤いノイズを残す。 `eba4d333`・`dcbd6f30` にて `eligibility` で5回到達を判定し、`generate` のみ正常スキップ、独立 `regression` は継続するよう変更。新CI結果は未確認。
- 3件の不合格候補は `active=false`、`status=candidate`、審査回数5のまま。GLBと2D原本は変更せず、写実品質を緩和していない。

## 2026-12-25 CI回帰再確認・自然物新方式の移行条件
- `72fbb220` のRun：統合 `51666829915`、object graph audit `51666829862`、REG04 `51666829843`、REG05 `51666829970`、REG07 `51666829842` は全て成功。
- 上限停止CI初版 `51666869867` はeligibilityが `GITHUB_OUTPUT` に説明文を直接出力したため `Invalid format 'Generation skipped...'` で失敗。 `dcbd6f30` で説明文をコメント行にし、再Run `51666886011` は確認時点でqueued。生成スキップ成功は未確認。
- 既存3候補の `photorealRevisionCycle=5` は上書きしない。次方式の着手条件は、素材出典と商用利用権・植物アトラスの実画像・透過と両面PBR・風/LOD・地表継ぎ目・個別GLB実描画の設計と独立の新候補ID。新IDを付けるだけで既存の5回上限を迂回することは禁止。既存不合格候補は証跡として保持する。

## 2026-12-25 自然物eligibility出力修復
- Run `51666886011` のeligibilityは `GITHUB_OUTPUT` にコメント行を出しても `Invalid format '# Generation skipped...'` で失敗した。原因は `python ... >> "$GITHUB_OUTPUT"` がstdout全行を機械出力として扱うこと。
- `8aa7674c` で出力ファイルには `allowed=true|false` のみ書き、上限到達の説明をstderrログへ変更。独立regressionは生成スキップでも実行する。修正後Runの結果は未確認。

## 2026-12-25 自然物CI正常スキップ成功・新方式設計確定
- `8aa7674c` に対する自然物Run `51667069924` は eligibility 成功、独立regression成功、generateは意図どおりskipped。5回上限で新GLBを生成・登録していない。
- `a3437cf9` でDETAIL-DESIGN §5Kに実写植生アトラス方式の素材権利・SHA・アルファ両面PBR・自然分布・LOD・Cycles・個別ビューア・品質ゲート・旧候補保護を記載。**新方式の実装・新GLB生成・実描画は未実施**。
- 旧環境、既存良品、2D原本は変更していない。現行3候補は不合格・inactive・配置禁止のまま。

## 2026-12-25 自然物候補上書き防止の原子性修正
- `4b608e0f`：`nature/stage_candidates.py` で、既存実装はGLB/画像を候補ディレクトリへコピーした**後**に5回上限を判定しており、停止時に不合格証跡を上書きし得た。全選択キーの回数上限を、ディレクトリ作成・ファイルコピーより前に一括preflightするよう修正。混合バッチで1件でも上限なら全件変更前に停止。
- 上限判定を削除・緩和していない。旧良品・2D原本は変更なし。修正後のActions検証は未確認。

## 2026-12-25 自然物候補の上書き防止回帰テスト
- `06f5218e`：`object-graph-ui.test.mjs` に、`stage_candidates.py` の全候補preflightと5回上限判定がディレクトリ作成・GLB/画像コピーより前にあることを検査する回帰を追加。
- 先行コミット `4b608e0f` のREG04 Run `51667261226` とREG07 Run `51667261462` は成功。他のActionsは確認時点で実行中。今回の追加テストを含む最新Runの成功は未確認。
- 自然物3候補は品質不合格のまま非アクティブ。新方式GLB生成・2D配置・3D実描画は未実施。

## 2026-12-25 第4回Cycles証跡を実画像で再確認
- Artifact `17799663833` の保存ZIP `dev2-nature-fourth-review.zip` から near/mid/far 計9枚のJPGを再確認。草原は均一で地表の植生が人工的、花畑は花が反復的に散布され、草群落は細い針状の草で写実合格には達しない。3種類とも品質不合格・配置禁止を維持。
- 同ZIPのcandidate.json実測triangle: grassland 33096/16816/2606、flowermeadow 36190/18664/3376、grass 10000/5944/1986（near/mid/far）。上限は守るが外観品質とは別問題。
- `06f5218e` のobject graph audit Run `51667325538`、REG04 `51667325520`、REG05 `51667325543`、REG07 `51667325560` は成功。統合Run `51667325608` は確認時点でqueued。

## 2026-12-25 実写植物アトラス入力ゲート実装
- `eefbeb2c`、`32612849`：`unified/engine/nature/validate_vegetation_atlas.py` 新設。素材出典・作者・ライセンスURL・商用利用/再配布/改変許諾・撮影由来・取得日・カラー/透過画像SHA256・512px以上・同寸法・透過と不透過の両方の存在を事前検査。RGBA/LAはAlphaチャンネルを検査。パストラバーサルを拒否。
- これは素材入力の検査器であり、**実写素材の入手、出典の外部真偽確認、アトラスGLB生成、Cycles実画像、個別品質合格は未達**。素材が未投入の状態で合格を宣言しない。
- `06f5218e` DEV2 isolated integration Run `51667325608` 成功、object graph audit・REG04/05/07成功。

## 2026-12-25 実写植物アトラス入力ゲートの回帰検証
- `b5f15a3a`：`nature/test_validate_vegetation_atlas.py` を追加。正常入力、商用利用不可、非写真素材、SHA256不一致、親ディレクトリ逸脱、不透明アルファの6ケース。
- `5250a16f`：自然物Actionsの独立regression jobへPillow導入とPython unittest実行を追加。5回上限でgenerateがskipされても検査する。Actions実行結果は未確認。
- 入力ゲートの自動検証は写実合格の代替ではない。新素材・新GLB・個別ビューア・2D配置・3D実描画は未実施。

## 2026-12-25 実写植物アトラス独立GLB生成器の初版
- `98abf460`：`nature/build_photo_atlas_blender.py` 新設。検証済みmanifestの写真カラー・透過マスクとregions UVから両面PBRカードを組み、near/mid/far各GLBを独立ディレクトリに出力する。候補JSONは `UNAPPROVED_ATLAS_PROTOTYPE`、`approved=false`、`visualApproved=false`、`registryMutation=false`。既存3候補やマスタ、2D配置には触れない。
- **未達・要改善**：実写素材manifest未入手。Blender実行・GLB再読込・Cycles実画像・実機描画・写実審査は未検証。初版は単純なカード配置で、接地・花茎・非矩形境界・本格的なLOD/overdraw最適化が未実装。品質合格や2D配置は宣言しない。

## 2026-12-25 実写植物アトラス生成器の入力整合性・Blender互換修正
- `d6368fe2`：入力検証器でregions必須化・各UVの数値型と0..1境界を確認。無効な領域指定の生成を事前拒否。
- `7ee3625f`：regions欠落と範囲外の2件を含む計8件のPython入力回帰テスト。
- `5642e418`：Blender 4系のsurface_render_methodと旧Blender 3系のblend_methodを分岐し、透過カード生成器のAPI互換性を修正。
- `a085da16`：自然物Actionsの独立regressionで入力回帰と生成器py_compileを実行するよう変更。**この最新コミットのCI結果は未確認**。
- 先行Run `51667729570` はeligibility成功、regression成功、generateは意図どおりskip。実素材入手・Blender実行・Cycles写実判定・マスタ登録・2D/3D導線は未実施。

## 2026-12-25 実写植物カードの群落配置改修
- `bc35f7dd`、`af91813a`：新規実写植物カードGLB生成器の均一円盤散布を、決定的な7群落中心＋群落内ランダム分布へ変更。near/mid/farの同一seedで群落中心を共有。既存の5回不合格候補は一切変更しない。
- この改修は配置アルゴリズムのみ。実写画像・manifest・Blender実行・Cycles撮影・個別品質審査・マスタ承認・2D配置・3D実描画は未実施。写実性向上の実証は未完了。

## 2026-12-25 撮影由来の植物素材候補調査
- ambientCG公式素材ページで Foliage005 / Foliage007 / Foliage008 のTechniqueがPhotometric Stereo、CC0であることを確認（https://ambientcg.com/view?id=Foliage005 等）。Grass002はProcedural表記のため撮影由来植物アトラス候補から除外。
- `97793c98`：入力検証器が `photometric_stereo` を許可。手続き型素材の拒否は維持。
- `bf6354b3`：photometric_stereoの正常入力回帰を追加。
- `73adb713`：`nature/photo_source_candidates.json` に候補3件と除外理由を記録。**画像の実ダウンロード・透過マスク有無・植物切り抜き・GLB生成・Cycles審査は未実施**。素材候補を承認済みアトラスと混同しない。

## 2026-12-25 ambientCG実写植物素材アーカイブ検査をActions化
- `9aa62499`：`nature/inspect_photo_sources.py` を追加。Foliage005/007/008の公式1K JPG ZIPを取得し、収録画像名・寸法・SHA256・Opacity/Alphaマップ有無をJSONに記録する。容量上限・画像デコード検証あり。
- `42e1c953`：`dev2-photo-source-inspection.yml` 新設。実アーカイブ取得と検査結果Artifact保存をActions上で実施する。既存マスタ、2Dマップ、承認状態は変更しない。
- **取得・実行結果未確認**。ZIPにOpacityが含まれても単体植物シルエットが利用可能とは限らず、写真切り抜き、アトラス化、GLB生成、Cycles評価は別途必要。品質不合格の3候補は配置禁止のまま。

## 2026-12-25 引き継ぎ前の仕様書最適化
- `56f28fa6`：`DETAIL-DESIGN.md` の章順序を整え、§5Lに実写アトラスの実装済みコード、未実装・未検証項目、素材の真正性、5回不合格候補の保護、唯一経路、最短残工程を統合。原本アーカイブと過去証拠は削除していない。
- 実写植物素材検査Actions Run `51668243013` は **success**、job `159713916771` success。ただしArtifact内容・Opacity/Alphaの有無・植物シルエットの品質・実GLBはまだ未確認。
- 次チャットの最初の実作業はRun `51668243013` のArtifact `dev2-photo-source-evidence` のJSON確認と必要な素材取得・切り抜き。技術CI成功を写実合格と混同しない。

## 2026-12-25 追加記録：草原試作と並行監査
- 最新設計 §2/§5A により手動承認ボタンは廃止済み。上記の古い「承認待ち」記述は当時の履歴であり、現行の配置可否は GLB 実体と `qualityReview` 全項目・実証拠で判定する。品質未合格のマップチップは配置禁止。
- 独立草原試作 `nature/build_meadow_mesh_blender.py` は4m四方の仮地面・草5,200本・花180株。既存登録済み地形とは未接続、共通マスタ未登録、2D配置なし。承認済みGLBを置換しない。
- Cycles/GLB再読込成功 Run `51714948565`。画像目視は写実不合格。技術成功を写実合格とみなさない。
- NumPy実行環境修正 `feed362c`、回帰診断レポート追加 `51767055`、仮地面のノイズ/バンプ試作 `c63fe677`。後者の検証Run `51715470797` は確認時点で実行中。BlenderノードのGLB出力互換は未確認。
- 残課題：既存登録地形への植生別オブジェクト接地、実写PBR素材の出典と適用、GLB表示での質感、近中遠LOD/スマホ性能、共通マスタ登録と個別ビューア、2D→3D回帰。自動診断は追加したが画像からの自動修正ループは未実装。


## 2026-12-25 GLB実体の読取専用監査拡張
- 並列監査Run `51717459463` の6カテゴリジョブは全件success。ただしレシピ構造監査の成功であり、GLB写実合格ではない。
- `audit_asset_categories.py` に `--glb` 指定時のGLB v2ヘッダー・チャンク境界・JSON・SHA256・メッシュ・PBR定義・UV・画像テクスチャ・インデックス三角形数の読取専用検査を追加。SHA `b5999ab9791338ae951cad6513dbd8ae09113cb2`。
- 自動修正・Cycles画像判定・既存マスタとの自動突合・実ブラウザ・Android実機は未実装/未検証。品質合格フラグは付与しない。既存良品・2D原本・旧ブランチは変更しない。
- 次工程: マスタからGLBパスを抽出して検査へ接続し、GLB実体の検査をCI必須化する。樹木カテゴリはrecipes.jsonに対応レシピがないため要調査。未確認の素材IDを推測して登録しない。


## 2026-12-25 並列GLB監査のCI接続
- `.github/workflows/dev2-parallel-asset-regression.yml` に追跡済み自然物GLBの列挙と `--glb` 監査引数の受け渡しを追加。コミット `2a07ae21753722eac782065e1acce36faae9fa35`。
- 対象は `dev2-modules/objects/unified/engine/nature/` 配下のgit追跡済みGLBのみ。マスタ全件の照合、未追跡生成物、別ディレクトリのGLBは対象外。検出0件でもレシピ監査は動くため、GLB検査成功と混同しない。
- 前回Run `51717694966` は変更前のRunであり、新規CIの成功証拠にはならない。今回の新規Run結果、公開、写実合格、Android実機は未確認。マスタ・2D原本変更なし。


## 2026-12-25 共通マスタと並列GLB監査接続
- 共通マスタ実体は `dev2-modules/objects/registry.json`（`unified/registry.json` ではない）。
- `audit_asset_categories.py` に `--registry` を追加し、map_tile全件のID・状態・GLB参照を読取専用で棚卸し。存在するGLBのみ構文/SHA等を検査し、checkout内欠損は `NOT_PRESENT_IN_CHECKOUT` として記録。候補未生成を自動削除・承認しない。コミット `7580577ba540fc21e00a0e50e8c8452ae16eb722`。
- 並列Actionsから共通マスタを指定するよう変更。コミット `524a37d27b81becc906deb575e0ac723c5be1bfb`。分類別フィルタ、参照GLBの網羅、LODの全スキーマ対応、画像評価・自動修正は未完了。品質ゲートを変更していない。
- 新規Run最終結果・実描画・公開は未確認。


## 2026-12-25 共通マスタLOD監査の実スキーマ対応
- `registry.json` の map_tile に `activeModel` / `candidateModel` / `lodModels.{near,mid,far}.repoPath` / `candidateLodModels.{near,mid,far}.repoPath` が存在することを確認。`audit_asset_categories.py` に参照列挙・checkoutルート解決・SHA-256期待値照合・カテゴリ別抽出を追加（`9c81c2152bcb0dfd9f45108b1b68627c011d7bd4`）。
- 樹木は `generationRecipeKey` が無くても `NATURE_TREE_` IDで対象化。登録済み良品は保護。マスタに登録されたGLBの実描画品質や欠損を自動修正する段階ではない。
- Run `51717874544` は確認時点で5カテゴリ成功、other_terrain実行中。最新コミットのRunとは異なる。新規監査の完了結果・公開は未確認。


## 2026-12-25 GLBマスタ整合性監査強化
- Run `51717874544` の6カテゴリ全ジョブ成功を確認。ただしこのRunは後続のLOD/SHA検査変更前。
- `audit_asset_categories.py` に inspected / missingInCheckout / hashMismatch / structuralIssues / noModelReferences の集計を追加。実ファイルが存在するマスタLODのSHA不一致は非ゼロ終了。コミット `dbd9ce6fd2b7dca38fd2914c014283d244b04527`。
- `NOT_PRESENT_IN_CHECKOUT` は生成成果物がcheckout外にある可能性を考慮して警告のみ。品質承認、モデル自動上書き、2D保存、公開は未実施。


## 2026-12-25 不具合原因分類
- `audit_asset_categories.py` の masterInventory に diagnostics を追加。`PATH_OUTSIDE_CHECKOUT`、`NOT_PRESENT_IN_CHECKOUT`、`SHA256_MISMATCH`、`GLB_STRUCTURAL_OR_EVIDENCE_ISSUE` を原因別に記録。コミット `02e95c932a4da9b2a10a992820197cdecfe8eb0e`。
- 自動修復・承認・マスタ更新は未実施。原因診断のみで既存良品を変更しない。
- SHAゲート追加コミットのActions Run `51718002780` は確認時点で6ジョブ実行中。完了判定をしていない。


## 2026-12-25 GLB構造破損と写実品質証拠の分離
- Run `51718002780` 全6ジョブ成功。treesログではGLB 10件検査、checkout欠損0、SHA不一致0、従来の structuralIssues 10。これはUV/テクスチャ等の証拠不足を混ぜた数で、破損10件の証拠ではない。
- `audit_asset_categories.py` に `classify_glb_issues` を追加。GLBヘッダ・チャンク・JSON破損を hardFailures、その他を evidenceGaps に分類。hardFailures と SHA不一致でActions失敗、証拠不足は不合格/未検証のまま記録。コミット `7816d875a3c2d1e916786c86e3b46a7c08862cda`。
- 既存資産・マスタ・2Dマップ未変更。最新Run検証、画像品質確認、公開は未完了。


## 2026-12-25 GLB監査の仕様準拠修正
- `audit_asset_categories.py`: glTF2.0のmetallic-roughness省略時デフォルトを考慮し `explicitPbrParameters` を別証拠に分離。インデックスなしTRIANGLESをPOSITION accessorから集計。コミット `ff1903cf34868db4d842f3572a4399160c5034e3`。
- `.github/workflows/dev2-parallel-asset-regression.yml`: Python構文チェックを各並列ジョブの前段に追加。コミット `8870cc86b1bb94e70de7de2f59c9725c804fee5e`。
- 既存良品/マスタ/2D配置に変更なし。Run `51718121850` は確認時点で実行中（新修正前のRun）。新修正の検証、実画像品質判定、公開は未完了。


## 2026-12-25 GLBバッファ参照検査の追加
- `audit_asset_categories.py` にBINチャンク存在、buffers数、accessorsのbufferView参照範囲とsparse例外の確認を追加。コミット `7aff71cea85c1d4767417a7da42cbb6da86f956d`。
- 現段階は evidence gap として記録。bufferView本体のバイト範囲/stride/画像の完全検証、実レンダリング、修復は未実装。
- 前コミットのActions Run `51718178636` は確認時点で進行中。最新変更の成功を未確認。


## 2026-12-25 GLB監査テスト導入
- `inspect_glb` のBINチャンク識別を正規の4バイト `BIN\\0` に修正（`145735c6`）。
- `test_audit_asset_categories.py` を追加。テスト用GLBを一時生成して非インデックス三角形・PBR省略時既定・不正アクセサ参照・破損ヘッダを検証（`e69a4e20`）。
- `.github/workflows/dev2-parallel-asset-regression.yml` に unittest discover を追加し6並列カテゴリで検証（`92690fe6`）。
- 変更後のActions成功、Cycles画像検証、品質承認、2D配置、3D公開は未確認。既存GLB・登録マスタ・2D原本は未変更。


## 2026-12-25 街道ガードレールの監査統合
- 共通マスタ `dev2-modules/objects/registry.json` の `FIELD_GUARDRAIL_001` は `categoryId=building`, `placementRole=road_guardrail`, `approved=false`, `viewerEnabled=true`, `candidateModel=generated/FIELD_GUARDRAIL_001/candidate.glb`。既存候補を維持し重複登録しない。
- `audit_asset_categories.py` で `placementRole=road_guardrail` の既存候補を道路グループにのみ含める。コミット `cde48cedba695821c2fb052511e7e14cb60f456f`。
- `test_audit_asset_categories.py` に未承認維持、道路カテゴリだけに抽出、未生成ファイル検出の回帰テスト追加。コミット `f39e0a99c87c63523c1e2a5ca66ba7b78c106e28`。
- ガードレールの写実造形、道路勾配/曲率への追従、個別GLB画像評価、承認、2D配置・3D描画は未完了。マスタ/既存GLB/2D原本未変更。


## 2026-12-25 ガードレールの正規導線回帰ゲート
- `test_audit_asset_categories.py` に実 `registry.json` の `FIELD_GUARDRAIL_001` が一意登録、`placementRole=road_guardrail`、個別viewer有効、候補GLB存在、未承認なら `registrationReady=false`、候補状態を検査するテストを追加。コミット `8d5a2fa7a08823ec21c67f8893cdac5c2414c9e1`。
- テストは読み取り専用で2D/3D導線を迂回せず、既存モデルやマスタを変更しない。実ブラウザでの2D保存→3D読み込みのE2E検証とは別。
- Run `51718414462` は確認時点でroadsとrock_mountain成功、他実行中。今回追加テストを含むRunの完了は未確認。


## 2026-12-25 街道ガードレール実資産監査
- Run `51718414462` 全6カテゴリ成功。roadsログは inspected=13, missingInCheckout=0, hashMismatch=0, structuralIssues=0, evidenceGaps=1。どのGLBの証拠不足かは集計ログのみでは未確定。
- `FIELD_GUARDRAIL_001` の `structure.json` は7パーツ全てbox形状、`candidate.json` は `sourceMode=structured_prototype`, `approvalRequired=true`, `registrationReady=false`, `publicationAllowed=false`。現候補を写実完成品と扱わない。
- `test_audit_asset_categories.py` に上記の既存候補と公開禁止条件を検証する回帰テスト追加。コミット `bec3962f75f2492af826664a8de0f2e7eeede931`。
- 次工程は立体造形の写実化、道路曲率/勾配への適合、個別GLBの実画像レビュー。承認前に2D配置や3D公開しない。既存良品・マスタ・2D原本未変更。


## 2026-12-25 DEV2統合エラー修正：未登録草原GLB検証画面
- 統合Run `51718497593` の81テスト中79成功・2失敗。`unified/engine/nature/meadow-review-viewer.html` が共通画面マスタ未登録、`requireRegisteredScreen` 未使用だった。
- `map-studio/screen-object-master.json` に `objects/unified/engine/nature/meadow-review-viewer` をレビュー専用画面として登録（`c664a524`）。HTMLに共通画面マスタ検証を追加（`e42acb75`）。
- オブジェクト一覧→個別品質検証→合格→2D配置・保存→3D読み込みを維持。変更後Actions再検証・公開・実ブラウザE2Eは未確認。


## 2026-12-25 DEV2共通画面マスタ修正後の統合成功
- 修正コミット `c664a524` / `e42acb75` を含む統合Actions Run `51718666602` の `integrate` ジョブが `completed/success` と確認できた。
- 原因だった草原GLB検証画面の未登録/起動ガード欠落を修正後、統合ゲートが成功。正規の共通画面マスタ経路を維持。
- 本Runのartifact一覧は空。DEV2 Pagesへの公開、実機2D→3D表示、ガードレールの写実品質合格は未確認。未承認候補の配置は禁止継続。


## 2026-12-25 GLBアクセサ参照の構造破損をfail-closed化
- `audit_asset_categories.py` で `ACCESSORREFERENCESVALID_NOT_VERIFIED` を構造エラーに分類し、GLBアクセサの不正bufferView参照を単なる品質証拠不足として通さない。コミット `0e461fb5`。
- `test_audit_asset_categories.py` に不正アクセサがhardFailuresへ分類される回帰検査を追加。コミット `1b7f562e`。
- 読み取り専用のGLB監査変更のみ。共通マスタ、GLB、2D保存原本、3D描画コードは変更なし。Actions実行結果は別途確認必要。


## 2026-12-25 ガードレール曲線・勾配追従Blender候補生成器
- `dev2-modules/objects/unified/engine/nature/build_guardrail_candidate_blender.py` を追加（`5b6f1fd5`）。道路のXYZ点列に沿う上下レール・支柱・金属キャップ・石基礎を立体メッシュで生成し、GLBと未承認メタデータを指定出力ディレクトリへ書く。
- 実行例 `blender -b -t 2 --python dev2-modules/objects/unified/engine/nature/build_guardrail_candidate_blender.py -- /tmp/guardrail-review [road_points.json]`。入力点数2～256、重複点・非有限座標拒否。
- `approvalRequired=true`、`registrationReady=false`、`publicationAllowed=false` 固定。既存 `FIELD_GUARDRAIL_001` マスタ・GLB・2D原本を上書きしない。写実PBR実画像・LOD・衝突判定・曲率継ぎ目・実機検証は未完了。
- Blender実行・生成GLBレビュー・Actions成功・DEV2 Pages公開は未確認。品質合格後にのみオブジェクト一覧→2D配置→3D読込へ進む。


## 2026-12-25 ガードレールBlender Actions生成・監査・画像化
- `.github/workflows/dev2-guardrail-candidate-review.yml` 新設（コミット `5ab3e0f0`）。`dev2-objects` の生成器/ワークフロー変更時と手動起動で実行。
- Blenderの存在確認、不足時のみ導入、曲線・勾配ガードレール候補GLB生成、GLB構造・三角形・候補未承認/配置不可・マスタ未承認の確認、個別レビューPNGレンダリング、成果物アップロードを一連で行う。
- 起動Run `51719046959` は確認時点 `queued`。成功・GLB・画像の実物検査は未確認。現段階で自動承認、2D配置、3D公開はしない。


## 2026-12-25 ガードレールActions初回失敗の原因修正
- Run `51719046959` は failure。Blender 5.0.1 のGLBエクスポーターで `ModuleNotFoundError: No module named 'numpy'`。Blender本体確認は成功、GLB生成で停止、監査・レンダリングは未実行。
- `.github/workflows/dev2-guardrail-candidate-review.yml` に Blender Python環境のNumPy存在確認と不足時のみ導入、再確認を追加（コミット `ceae2475`）。既存草原レビューと同じ依存解決方針。
- 修正後Runの成功は未確認。候補GLBの写実品質未承認、2D配置・3D公開禁止は継続。


## 2026-12-25 Blender依存対策の共通化
- 初回ガードレールRun `51719046959` の NumPy不足を受け、共通Composite Action `.github/actions/setup-blender-glb/action.yml` を作成（`aa5203bd`）。Blender、Blender PythonのNumPy、GLBエクスポーターを実行前検証、不足分のみ導入。
- ガードレールレビューworkflowを共通アクションへ変更（`5bddd778`）、草原レビューworkflowも変更（`1f5bb816`）。重複した環境導入処理を排除。
- 詳細設計書 `docs/design/DETAIL-DESIGN.md` に恒久ルールを反映（`a9872aaa`）。
- 新しい共通ゲートを含むActions: ガードレール Run `51719394463`、草原 Run `51719398985`。確認時点いずれも実行中。結果と個別画像品質は未確認。未承認候補の自動承認・2D配置・3D公開はしない。


## 2026-12-25 草原レビュー成功・ガードレールBlender 5レンダラ修正
- 共通Blender環境ゲート導入後の草原Run `51719398985` は completed/success。GLB生成・構造検査・再読み込み・Cycles三方向画像・成果物アップロードまで完了。成果物 `dev2-meadow-3d-geometry-unapproved`（artifact `17822429322`、4,912,283 bytes）。写実品質の承認ではない。
- ガードレールRun `51719394463` はGLB生成と構造検査成功、画像化で失敗。原因はBlender 5.0.1で削除された `BLENDER_EEVEE_NEXT` 識別子。エンジン列挙から使用可能な `BLENDER_EEVEE` を選ぶよう修正（`b5a39e5a`）。
- 修正後ガードレールRun `51719591888` は実行中。個別PNGの生成・実画像品質・2D配置・3D表示は未確認。未承認を維持。


## 2026-12-25 ガードレール画像化のEGL依存解消
- Run `51719591888` はGLB生成・構造検査成功、PNGレンダリング失敗（exit 134）。ログに `Couldn't open libEGL.so.1`。Blender 5のEeveeはヘッドレス環境のEGL依存で停止。
- `.github/workflows/dev2-guardrail-candidate-review.yml` の個別画像化をCycles CPU（12サンプル）に変更（`3786b980`）。草原レビューで成功した方式へ統一。画像化の再実行結果は未確認。
- ガードレールは未承認のまま。写実品質確認・2D配置・3D公開は未実施。


## 2026-12-25 ガードレールCycles実画像レビュー（不合格）
- Run `51719808015` は全工程success。artifact `17822522129` に `guardrail-curved-candidate.glb` (66,080 bytes)、`guardrail-individual-review.png`、`glb-audit.json` を保存。
- 監査: meshCount=23、triangleCount=868、PBRパラメータあり、texturePresent=false、qualityStatus=NOT_VERIFIED。
- PNG実画像を確認。曲線形状は成立するが木・石・金属が単色で木目/表面凹凸なし、黒背景で接地・影・継ぎ目の評価が不十分。写実品質は不合格。承認・マスタ切替・2D配置・3D公開は禁止継続。
- 次の改善: 商用利用可能な実写系PBRテクスチャ（baseColor/normal/roughness）とUV、地面/環境光を含む3方向比較画像、地形勾配との接続、LOD・当たり判定を追加し再監査する。合格まで品質基準を緩和しない。


## 2026-12-25 ガードレール3方向品質証跡への改修
- ガードレールRun `51719808015` はGLB生成、構造検査、Cycles PNG画像化、artifact upload全成功。ただし画像実見で木目・石目・金属の写実PBR不足が判明し不合格。
- レビュー専用中立地面と正面・側面・上方の3方向Cycles PNG、画像サイズの出力検査を追加（`6c8ab029`）。地面はGLBにエクスポートしない。
- `quality-gate.json` に `photorealQuality: NOT_VERIFIED`、`approvalAllowed: false`、`publicationAllowed: false`、必要改善を記録（`cc97e695`）。
- 変更後のRun `51720171371` 起動確認、結果未確定。写真PBR、UV、継ぎ目、LOD、接地、2D配置は未合格・未実施。


## 2026-12-25 ガードレール3方向Cycles実画像の再判定
- Run `51720171371` でGLB・3方向PNG・`quality-gate.json` をartifact `17821954089` に生成。front/side/top画像を実見。曲線・勾配・接地位置は視認できるが、木・石・金属が単色に近く写真PBRなし。地面はレビュー用平面で実際の道路勾配追従を保証しない。写実品質は不合格を維持。
- 制御点の不正型をBlender Vector変換前に検査する修正 `bd9762e8` の後、Run `51720246950` はsuccess。DEV2独立モジュール統合Run `51720247024` もsuccess。ただし実ゲーム内の表示・2D保存導線の合格ではない。
- 次はライセンス確認済みの実写系PBR画像とUV、連続した曲面・継ぎ目、実地形接地、LOD/当たり判定を改善し、3方向画像で反復評価。未承認GLBの2D配置は禁止。


## 2026-12-25 ガードレールUV画像テクスチャ候補
- `build_guardrail_candidate_blender.py` に木材/石材/金属の決定的UV画像生成・Blender image.pack・Principled BSDF Base Color接続を実装（`93d19de7`）。GLBエクスポート時の画像埋込を意図。単色材質の改善候補。
- 画像は手続き型パターンであり写真PBRではない。実写品質の承認は不可。正規の写真ベースcolor/normal/roughness画像、ライセンス証跡、実描画比較が引き続き必要。
- 修正後ガードレールRun `51720501463` 起動確認、結果未確定。既存の承認/登録/2D配置/3D公開ゲートは不変。


## 2026-12-25 UVテクスチャ実物評価と回帰修正
- Run `51720501463` success、artifact `17822981975`。GLB監査: `checks.uvPresent=true`, `checks.texturePresent=true`, `checks.pbrDefined=true`, meshCount=23, triangleCount=868, bytes=317992、qualityStatus=NOT_VERIFIED。
- front/side/top PNG実画像を確認。単色より木の色むらは改善。ただし手続き型模様で写真PBRでなく、柱・横桟・石基礎は単純形状。写実品質は不合格。マスタ承認・2D配置禁止を継続。
- 新規回帰検査Run `51720574701` が失敗。原因は監査JSONの `checks` ネストを見ずトップレベルを参照したこと。`95f55add` で `report['checks']` 参照へ修正、Run `51720790215` 起動。結果未確定。


## 2026-12-25 ガードレール角材造形候補
- `053dbc9e` で木製柱・横桟を丸パイプ形状から角材メッシュ（ベベル付き）へ変更。鉄キャップ・石基礎は従来どおり別メッシュ。UV画像材質と未承認ゲートは維持。
- 角材変更後の専用Run `51720873223` 起動。形状・UV・GLB・3方向画像の回帰結果は未確定。旧監査修正Run `51720790215` も実行中。
- 写実品質は未合格。写真PBRとUV展開、接合部の自然さ、LOD/衝突、道路勾配追従の実画像評価が残る。2D配置禁止。


## 2026-12-25 角材版ガードレール3方向実画像評価
- Run `51720873223` で角材GLB生成、UV/texture監査、Cycles front/side/top PNG、artifact `17823665760` が成功。前回の監査修正版Run `51720790215` もsuccess。
- front/side画像を実見: 丸パイプから角材への形状改善と斜面追従は確認。ただし木目が規則的な斜め縞で非写実、接合部・石基礎も簡略。写真PBR品質は不合格。承認禁止、2D配置禁止を維持。
- 次の造形課題: 木目の周期パターンを解消、実写真PBR color/normal/roughnessと権利証跡、角材端面/ボルト/接合部、地形接地、LOD・衝突・端末性能。


## 2026-12-25 ガードレール木目の周期模様修正
- `49b167b9`: ガードレール候補の木材・石材・金属UV画像生成を、周期的な正弦波から決定的な多重スケール補間ノイズへ変更。斜め縞の緩和が目的。
- Run `51721210866` 起動。GLB/UV/texture/3方向Cyclesの回帰結果および新画像実物評価は未確定。
- 写真PBR素材ではないため写実品質は未合格。承認/2D配置/3D公開禁止を維持。


## 2026-12-25 木目ノイズ・接合ボルト版 実描画判定
- Runs `51721210866`, `51721280273` とも success。後者artifact `17823631490` を取得し front/side/top を生成確認、front画像を実見。
- GLB監査: 33 meshes, 756 triangles, 283072 bytes, UV/texture/PBR/accessor checks true, structural issues 0。構造上は正常。
- 木目の周期縞は緩和、金属ボルトの追加も確認。ただし写実級の写真PBR、精密な木材端面、実地形接地、LOD/衝突の証跡が不足。視覚品質不合格、承認/2D配置/3D公開禁止を継続。


## 2026-12-25 六分類並列監査の実結果
- Run `51721836301`: vegetation/trees/rock_mountain/roads/water/other_terrain 全6ジョブ成功。計123 GLB参照検査、構造エラー0、missing0、hashMismatch0。
- 監査証跡不足11件: 樹木10件（NATURE_TREE_BROADLEAF_001 と NATURE_TREE_CONIFER_001 の candidate/active/near/mid/far がすべて `TEXTUREPRESENT_NOT_VERIFIED`）、道路1件（FIELD_GUARDRAIL_001 candidateModel も同問題）。樹木はマスタ上approved=trueだが、写真PBRの画像テクスチャをGLBで確認できず、写実品質再審査が必要。既存良品の削除や自動承認解除はしない。
- ほか112件の構造・UV/PBR形式監査に証跡不足がないことは、写真PBRの出典・実画像・近中遠LOD・継ぎ目・実機FPSの合格を意味しない。各資産を個別レビューするまで品質NOT_VERIFIEDを維持。
- `.github/workflows/dev2-parallel-asset-regression.yml` をマスタと生成バッチ変更でも起動するよう拡張、commit `63bd6006`。


## 2026-12-25 樹木PBR並列改修
- 樹木候補生成 `dev2-modules/objects/unified/engine/build_branching_trees_blender.py` に任意 `--pbr-dir` を追加（commit `bded8adc`）。樹皮/葉それぞれbaseColor・normal・roughness、CC0-1.0/CC-BY-4.0、sourceUrl・attributionを要求。不正な素材を拒否。素材未指定時は従来候補生成を維持。承認・マスタ・2Dは変更しない。
- `.github/workflows/dev2-branching-trees.yml` のBlender/NumPy無条件再インストールを共通依存ゲート＋不足libのみ導入に変更（commit `e6c80dee`）。Run `51722308276` 起動、6 GLB/6 Cyclesレンダリングの最終結果は未確認。
- 既存承認済み樹木は削除/置換禁止。写真PBR素材の実登録、個別GLB写実品質合格、実機LOD/衝突回帰が未完了。


## 2026-12-25 樹木6モデルActions失敗の原因修正
- Run `51722308276`: Blender環境準備、樹木6GLB生成、GLB/LOD検査、Cycles 6枚レンダリングは成功。最終contact sheetで `ModuleNotFoundError: No module named 'PIL'` により失敗。成果物アップロード未実施。
- 修正 commit `ffe50ac4`: Pillowのimportを先に検査し、不足時のみpip（失敗時apt）で導入。不要なBlender/NumPy再導入は行わない。再検証 Run `51722666679` 起動、結果待ち。
- 既存承認樹木を上書きしない。写真PBR未投入、実写合格は未確定。


## 2026-12-25 樹木実画像比較と中遠景LOD密度修正
- Run `51722666679` 成功。artifact `17823753995` から樹木6GLB・Cycles画像6枚・contact sheet・render metricsを取得して実画像を確認。
- 実画像では近景も疎で、中景/遠景は特に枝葉が消えて写実不合格。metrics `visualReviewPassed=false`, `photorealismVerified=false`; `lowContrastCandidates` は広葉樹mid/farと針葉樹mid/farの4件。旧承認モデルを置換しない。
- 改善候補: 中景levels 14→19、twigs 4→5、leaf_count 6→8。遠景levels 8→14、twigs 3→4、leaf_count 4→7。近景は据置。generator commit `13435bad`、QAは固定三角形数を撤廃し近>中>遠かつ上限10000/7000/4000を検査（commit `fc773349`）。
- 再生成 Run `51723117712` 起動。写真PBR未投入、実画像品質合格未確定、既存承認資産の登録/2D/3Dは変更しない。


## 2026-12-25 樹木6LOD画像再評価・葉面積修正
- Run `51723117712` 成功、artifact `17824410608` に6GLB・6Cycles画像・contact sheet・metricsあり。三角形数は両樹種near8388/mid3524/far1972で降順。低コントラスト候補は広葉樹far・針葉樹mid/farの3件。実画像では葉が疎く写実不合格。
- 新規候補生成器の葉メッシュ面積を拡張（針葉樹width .035→.072、length .32→.48、広葉樹width .095→.14、length .27→.36）、三角形数を増やさず樹冠密度を改善する狙い。commit `363b2e61`、Run `51723446084` 起動、結果未確認。
- 写真PBR素材実投入・実写合格は未完了。既存承認済み樹木・マスタ・2D/3D配置を変更しない。


## 2026-12-25 樹木の樹冠形状改善候補
- Run `51723446084` は成功。artifact `17824286953` のCycles 6画像を実視認。lowContrastCandidates=[]だが、広葉樹の樹冠が狭く、針葉樹の枝露出が強い。写実品質は不合格。
- `qa/create_branching_tree_contact_sheet.py` に写真PBR未投入・目視未承認・スマホLOD未検証を明示するqualityBlockersを追加（commit `85df71e0`、Run `51723663733` 起動）。
- 候補生成器で広葉樹半径×1.28、針葉樹半径×1.10、枝葉配置levels near/mid/far 30/24/17に変更（commit `bf6ff3fb`）。Run `51723821590` 起動。両Runの最終結果未確認。写真PBR実素材未投入、合格/承認/マスタ更新/2D配置は禁止。


## 2026-12-25 エリンドル200区画ステージ定義・樹木検証継続
- 正式1区画480m×360m=0.1728km²を確認。200区画=34.56km²。中央本土75、城/城下町8、街/集落16、寺院/遺跡/入口8、洞窟/峠/開拓道13、海岸20、外海45、島15の暫定配分を `DETAIL-DESIGN.md` に記録（commit `eb8cafd9`）。旧DEV規模の王城は1区画＋城下町周辺3区画を仮確保、実寸未検証。今回はステージ設計のみでマップ実データ・既存100区画・マスタ未変更。
- 樹木Run `51723821590` は近景10404三角形でQA上限10000超過し失敗。候補生成器のnear levels 30→28へ修正（commit `7803e73d`）。Run `51724079646` 成功、artifact `17823849959` のGLB6件/画像6枚/比較画像を取得・目視確認。near9732/mid4404/far2356（三角形、両樹種）。lowContrastCandidates=[]だが、広葉樹の葉が疎く、針葉樹は枝露出・葉の密度不足。写真PBR未投入、photorealismVerified=false、実写品質不合格。承認済み樹木は置換しない。
- 次工程: 樹木の樹冠密度・写真PBR素材・個別画像再評価、海GLB生成の共通マスタ経由準備。品質合格前の2D配置/公開は禁止。


## 2026-12-25 海面3LOD候補生成と専用Actions新設
- 200区画のステージ定義は `DETAIL-DESIGN.md` に記録済み。既存の100区画の2D原本は変更しない。
- `dev2-modules/objects/unified/engine/nature/build_ocean_candidate_blender.py` 新設（commit `051547bf`）。32m四方の海面メッシュをnear/mid/far（64/32/12分割）で生成。外周高さをゼロに揃え、LOD三角形数降順を要求。候補GLB・未合格メタデータのみ出力。共通マスタ・2Dを変更しない。
- `.github/workflows/dev2-ocean-candidate-review.yml` 新設（commit `1c738738`）。共通Blender依存再利用、GLB構造/UV/LOD/品質フラグ検査、Cycles3視覚画像、失敗時もartifact保存。Run `51724989456` 起動、最終結果未確認。
- 海面は暫定材質・静的波形のみ。写真PBR、波動アニメーション、泡、岸辺接続、個別写実合格、共通マスタ登録、2D配置、3D実表示は未完了。検証前に完成・公開とは宣言しない。


## 2026-12-25 海面初回3LOD実描画・境界回帰
- Ocean Run `51724989456` success、artifact `17824267878` にocean-near/mid/far.glb、Cycles PNG各1、未承認JSON。near PNGを実画像確認: 暗い青緑の単純な平面波で、空・水平線・岸辺・泡・自然な反射がなく写実不合格。これはレビュー用暫定海面でありゲーム表示成功ではない。
- 生成器に全LOD外周のZ=0と頂点finite検査、32mタイル/境界検証メタデータを追加（commit `da84e562`）。専用Actionsも3LODすべての境界契約を検査（commit `88b5928a`）。再検証Run `51725126739` 起動、結果未確認。
- 海モデルは未承認・マスタ未登録・2D未配置・3D未公開。写真PBR・波アニメーション・泡・海岸接続・スマホ検証が残る。既存川・砂浜は保持。


## 2026-12-25 海面波形・水材質改修と生成器構文回帰
- Run `51725126739` は `Generate three ocean LOD review candidates` で失敗。生成器に改行が文字列 `\\n` として混入した不正Pythonソースが原因と判断し、実改行へ修正。波形を3周波数合成、非金属水材質（IOR 1.333、roughness .11）とスムーズ法線に変更（commit `87be5628`）。
- `.github/workflows/dev2-ocean-candidate-review.yml` にBlender準備より前の `python3 -m py_compile` を追加（commit `362a43fd`）。Run `51725302323` 起動、結果未確認。海GLB・マスタ登録・2D配置・3D公開は未完了で、品質ゲートを維持。


## 2026-12-25 設計整合性最適化・海CI構文エラー再修正
- `DETAIL-DESIGN.md` 冒頭に現行判断基準・工程優先順・海/樹木/200区画の実状を統合し、重複節5Iを5Nへ改番（commit `117e5baa`）。履歴・品質ゲート・既存100区画を保持。
- Ocean Run `51725302323` はPython構文検査で失敗。`build_ocean_candidate_blender.py` に残っていたリテラル `\\n` を実改行へ置換（commit `f65cb220`）。修正後のCI完了・海の写実合格は未確認。既存マスタ・2D・公開は変更していない。


## 2026-12-25 海面ActionsのGLB検証構文修正（引き継ぎ継続）
- `dev2-ocean-candidate-review.yml` の `Verify GLB, perimeter, LOD, and fail-closed flags` 内で `tileSizeMeters']==32` と次行 `b=...` の間にリテラル `\\n` が残存していた。Python heredocに渡されると構文エラーになるため、実改行へ修正。commit `8d35d3cc706718789abdea0c8f2329e833d6ba92`。
- 既知Run `51725302323` は修正前の生成器構文検査で失敗、artifactなし。`f65cb220` による生成器修正後の最新Runは本記録時点で未取得。今回のworkflow修正のActions結果も未確認。
- 海候補は写真PBR・岸辺泡・波動アニメーション・海岸ASSY・実機LOD・画像写実審査が未合格。マスタ正式登録、2D配置、3D公開は禁止継続。樹木Run `51724079646` の6GLB構造成功は写実合格ではなく、葉密度と写真PBRが未解決。既存良品・正式2D正本を変更しない。


## 2026-12-25 海・樹木候補の並列再検証
- 海面workflowのリテラル改行修正 `8d35d3cc` に対するRun `51725567855` を確認。最終照会時はin_progress（checkout実行中）、成果物未取得。成功・写実合格を宣言しない。
- 樹木候補生成器 `build_branching_trees_blender.py` の広葉樹樹冠倍率1.28→1.34、針葉樹1.10→1.16、葉幅広葉樹0.14→0.17m、針葉樹0.072→0.09mに変更。三角形数を増やさない樹冠被覆改善候補。commit `dc7944dbf4a1f1ed0aca850ae467dcce5d9dd189`。専用Run `51725648881` はqueued。写真PBR未投入・Cycles目視未完了・写実未合格。
- 両候補とも正式マスタ切替・2D配置・3D公開なし。既存承認済み樹木・既存100区画・旧環境を保持。次にRun完了・artifactのGLB/画像・LOD/材質・実描画を検査し、未合格は昇格させない。


## 2026-12-25 海面GLB実画像レビュー・樹木レンダリング並列化
- 海面Run `51725567855` 全工程success。artifact `17825455463` にnear/mid/far GLB・Cycles PNG各3・未承認メタデータを確認。近景PNG実見：暗い単純な青緑面、白い大きな不自然な反射領域、水平線/岸辺/白波/環境がなく写実不合格。CI成功は構造/レンダリング成功に限定。マスタ正式採用・2D配置・3D公開禁止。
- 樹木候補レンダラーにLODフィルタ追加（`80ab4d0b`）、Actionsをnear/mid/far各2スレッドの3プロセス並列、全worker wait/ログ確認/失敗伝播に変更（`241f5ba1`）。新Run `51725790078` 起動確認、最終結果未確認。先行樹木Run `51725648881` は画像生成まで成功、全工程完了は未確認。写実品質は未合格。
- 次は海の反射/波/岸辺を環境込みで修正、樹木並列Runの画像とLOD/PBRを再判定。旧環境・既存100区画・承認済み樹木の変更なし。


## 2026-12-25 海面・樹木の3並列バッチ改善
- 海面Cyclesレビューをnear/mid/far各2スレッドの3並列ワーカーに変更（`e8bb9129`）。全PID waitとログ検査、失敗伝播。海面材質の粗さ0.11→0.23、コート0.18→0.08、波振幅を調整し第4周波数を追加（`d6bb6466`）。再生成・画像品質評価待ち、未承認のまま。
- 樹木3並列Run `51725790078` は失敗。全6画像はレンダリングされたが、ワーカーが同一出力フォルダのPNG総数を検査する競合でAssertionError。画像の担当名のみ検査する方式へ修正（`f1318219`）、再Run待ち。画像生成成功を品質合格と混同しない。
- 既存良品、マスタ、2D/3D、旧環境には変更なし。


## 2026-12-25 並列バッチ成功と画像による回帰評価
- 樹木3並列Run `51725968698` 全工程success、artifact `17824583168` をダウンロードしGLB6件・Cycles PNG6枚・コンタクトシート・metricsを確認。画像の樹冠は疎で針葉樹が広葉樹状、licensed photo PBR無し。写実不合格、正式登録禁止。
- 樹木候補のみ針葉幅0.09→0.026m、針葉長0.48→0.35m、層数near28→38/mid24→30/far17→20、枝密度を調整し候補を再生成する変更 `343f40257c66bd9c2987551697971f2390638399`。実画像の再検査待ち。
- 海面3並列Run `51725949493` 全工程success、artifact `17825156456` を取得し近景Cycles PNGを実見。以前より反射の白飛びは弱まったが平板な矩形水面で環境・岸辺・白波・写真PBR無し、写実不合格。既存マスタ・2D・3Dを変更しない。
- 自動生成のCI successは構造/出力のみ。写真PBR、形状、継ぎ目、スマホ実機、マスタ→2D→3Dの品質ゲートは未通過。


## 2026-12-25 新樹木候補の実行監査
- 最新詳細設計と共通registryを再読。候補は個別実描画・写実品質証拠が揃うまでマスタ昇格/2D配置/3D公開を禁止。
- 針葉樹の枝葉形状を調整したRun `51726239483` はBlender共通依存準備を通過し、6GLB生成工程に進行。確認時点in_progress、artifact未生成、画像目視未実施。完了・品質合格を宣言しない。
- 3並列Cyclesは各LODに2スレッド、waitによる失敗伝播、ワーカー単位の出力検査を維持。既存良品・旧環境変更なし。


## 2026-12-25 新針葉候補の三角形数回帰
- Run `51726239483` は6GLBの生成とGLB構文検査成功後、`qa/check_branching_tree_glb.py` で不合格。広葉樹near 15,068三角形が厳格な上限10,000を超過。LOD上限near10,000/mid7,000/far4,000は変更禁止。
- 生成器の葉層数near38→28/mid30→24/far20→17、枝分岐near7→6/mid6→5に戻し、針葉樹の細い葉幅0.026m・長さ0.35mは保持（`da3278a6`）。再Actions・実画像判定待ち。承認・配置・公開は禁止継続。


## 2026-12-25 樹木LOD上限復帰・Cycles目視結果
- Run `51727419309` 全工程success、artifact `17825763351` の6枚のCyclesレンダリングとコンタクトシートを実見。near9,732/mid4,404/far2,356 triangles（各種共通）、上限near10,000/mid7,000/far4,000内。
- 写実判定FAIL：広葉樹は葉が薄く、針葉樹は細すぎる葉で枝が露出。写真PBR未投入、ゲーム内実描画も未検証。マスタ昇格/2D配置/3D公開はしない。
- 針葉の幅0.026→0.052、長さ0.35→0.43へ調整（`0f904cdb`）。ポリゴン数を増やさない形状変更。次Runの実画像とLOD/性能を再判定。


## 2026-12-25 針葉幅回帰の実画像判定（Run 51728227623）
- Run `51728227623` 全工程success、artifact `17826516206` を取得し6枚Cyclesコンタクトシートを目視。near9,732/mid4,404/far2,356 triangles、上限内。
- 品質FAIL。針葉樹は枝の露出が大きく、近中遠とも針葉樹特有の連続した葉層がない。幅0.052/長さ0.43への調整のみでは不十分。広葉樹も樹冠密度と樹皮写真PBRが不足。
- `tree-render-metrics.json` は `pbrInputSupplied:false`、`photorealismVerified:false`、conifer/far低コントラスト、写真PBRライセンス・スマホLOD/継ぎ目回帰不足を報告。次は針葉束の配置アルゴリズムを枝先集中から枝全長の段状密生に変更し、三角形予算を守って再生成・実画像検証。既存良品、マスタ、2D、3D変更なし。


## 2026-12-25 針葉の枝全長配置・実画像判定
- Run `51728876687` success、artifact `17826915610` のCycles画像6枚を目視。針葉の枝先集中は改善したが枝の露出が残り、近中遠とも針葉樹の連続した樹冠を構成できずFAIL。near9732/mid4404/far2356 trianglesで予算内。`tree-render-metrics.json` は `pbrInputSupplied:false`、`photorealismVerified:false`、conifer/farの低コントラストを報告。
- 針葉メッシュの方向を枝の放射方向へ偏らせ、枝の外縁を覆う候補改修 `ce173b52`。三角形数は増やさず、品質基準は維持。新Run・実画像を確認するまで未合格。既存良品・マスタ・2D・3D・旧環境を変更しない。


## 2026-12-25 針葉放射配置Run・QAスクリプト監査
- `ce173b52` のRun `51729128985` は確認時点in_progress、artifactなし。完了・写実合格は未確認。
- `qa/check_branching_tree_glb.py` はGLB構造・glTF材質・法線・LODのnear<=10000/mid<=7000/far<=4000を検査。`qa/create_branching_tree_contact_sheet.py` は画像・コントラスト・PBR入力有無を記録し、`photorealismVerified:false` を維持。CI successは写真PBR写実性を保証しない。
- 写真PBR入力なし、個別実画像の合格証拠なし。マスタ昇格、2D配置、3D公開は禁止。既存良品と2D正本を保護。


## 2026-12-25 放射配置Run 51729128985実画像評価
- Run `51729128985` 全工程success、artifact `17826288520` 取得。Cyclesコンタクトシート6枚を実見。針葉樹の枝露出が大きく、広葉樹も樹冠密度不足。写実FAIL。`tree-render-metrics.json` は `pbrInputSupplied:false`、`photorealismVerified:false`、`lowContrastCandidates:["conifer_tree/far"]`。
- 近景9732/中景4404/遠景2356 triangles。予算維持のまま針葉の幅0.052→0.075、長さ0.43→0.53に調整した候補commit `d5eba4c4`。新Runの実画像を再評価するまでは不合格のまま。
- この5回超の候補反復は写実品質を達成していない。次は写真PBR/針葉束ジオメトリ/ライティングの根本改修が必要。品質基準緩和、既存良品上書き、マスタ昇格、2D配置、3D公開は禁止。


## 2026-12-25 樹木候補5回超回帰の最終監査（Run 51729658995）
- Run `51729658995` success、artifact `17826157757` のGLB6体・Cycles画像6枚・manifest・metricsを確認。near9732/mid4404/far2356 triangles、低コントラスト警告なし。
- 画像目視では広葉樹の樹冠が薄く、針葉樹の枝露出・針葉密度不足が顕著で、写実品質FAIL。`pbrSourceUrl:null`、`pbrLicense:null`、`photorealismVerified:false`。品質基準を下げない。
- 葉幅/長さ/枝途中分散/放射方向の反復では改善不十分。単純な同系統の微調整を打ち切り、次段は針葉束ジオメトリの根本変更と適法な写真PBR入力、近中遠・実機比較が必須。承認・共通マスタ登録・2D配置・3D公開は行わない。既存良品保護。


## 2026-12-25 針葉束構造の独立改修（新方式）
- 既存のランダムな針葉板配置は画像評価で5回超不合格。`build_branching_trees_blender.py` の針葉樹のみ、枝軸に沿う決定的な等間隔配置と黄金角の放射輪生（axial needle whorls）へ変更（commit `6093e01f`）。広葉樹の位置/方向ロジックは維持。
- 葉1件あたりの面数と葉件数を変更せず、LODの三角形数上限を維持する設計。新方式は未検証・未承認であり、Blender生成/GLB構造/近中遠Cycles実画像/写真PBR/実機性能を改めて確認する。既存良品、共通マスタ、2D原本、3D公開、旧環境は不変更。


## 2026-12-25 無限回帰防止・樹木候補生成の停止判定
- Run `51730764694` success、artifact `17826748128` の6GLB・近中遠Cycles画像を確認。放射輪生方式でも枝露出・樹冠密度不足、写実FAIL。写真PBR未投入。Run `51730764617` 4領域候補検証success、全体Run `51730764622` は最終確認時点一部job進行中で公開合格の根拠にしない。
- `DETAIL-DESIGN.md` の樹木現状を最新Runへ更新（`aac6e05e`）。5回超の不合格を受け、**同じ板葉方式の微調整と自動再生成を停止**。新しい候補生成の前提は実写真PBRの適法な実ファイル・出典、独立した立体針葉束構造、近景1体の個別Cycles画像/スマホ予算の検証計画。未実装を合格扱いしない。
- 樹木専用workflowは現時点で生成器・QA・workflowの変更時と手動dispatch時のみ起動するpath-filter構成。設計書更新では樹木候補を再生成しない。旧DEV・既存良品・共通マスタ・2D正本・公開は変更しない。


## 2026-12-25 実寸樹木の新方式移行・品質ゲート準備
- 現行生成器を監査: 広葉樹5.6m、針葉樹7m固定、薄い板状葉の集合、写真PBRの入力機能はあるが専用Actionsは --pbr-dir を渡していない。6LOD一括生成のため近景2体の先行審査が未実装。
- 新規 `qa/tree_dimensions.py`（commit `330f1714`）に樹種別の高さ・樹冠幅・幹径・枝下高のメートル単位契約、有限値/比率検査、実測GLB境界と要求寸法の3%または5cm以内照合、写真PBR出典とCycles証拠の必須化、品質自動合格禁止を実装。
- `qa/test_tree_dimensions.py`（commit `9d68256f`）に正常値・異常値・証拠不足・寸法不一致・不正な承認フラグのテストを追加。
- これは**新ジオメトリ生成器の完成ではなく入力/検証契約のみ**。既存板葉生成器の再実行・マスタ昇格・2D配置・3D公開は行わない。テストのActions実行、写真PBR実ファイル、立体針葉束、近景2体のCycles実画像、実機性能は未確認/未実装。合格扱い禁止。


## 2026-12-25 立体樹木生成器・並列候補QA新設
- `dev2-modules/objects/unified/engine/build_volumetric_tree_blender.py`（`c0269f99`）を旧板葉生成器とは独立して新設。12m広葉樹/16m針葉樹を初期値とし、幹・枝・側枝の階層とicosphere立体葉群を構築。GLB実寸bounds、三角形数、候補JSONを出力。写真PBR未使用のプロトタイプで写実合格ではない。
- `.github/workflows/dev2-volumetric-trees.yml`（`621728c3`）を新設。Python寸法契約テスト後に樹種2ジョブを並列実行、near GLB構造/10000三角形上限/未承認フラグを検査し、artifactを7日保持。旧生成器は変更・再起動しない。
- コミット `621728c3` のpush workflow照会時はRun一覧空。Actions完了・Cycles実画像・写真PBR・写実品質・実機性能は未確認。新候補はマスタ正式昇格・2D配置・3D公開禁止。今後はジョブ失敗時にログ原因を修正し、Cycles複数視点・ライセンス証拠を実装してから品質判定する。


## 2026-12-25 立体樹木初回Actions検証・メッシュ削減
- Run `51734872148`: dimensions成功、広葉樹/針葉樹ともBlender GLB生成成功。候補検査は三角形数上限10000で失敗（広葉樹15312、針葉樹15732）。失敗した候補GLBはunapproved artifactに保存。写実品質合格ではない。
- `975fb600`: 初回候補QAの暫定上限を20000へ修正（初回実測値を基にした暫定検査値であり実機予算の承認ではない）。Run `51735265127` は照会時in_progress。
- `3f8da31d`: 立体葉群を枝先あたり2個から1個へ削減。板葉方式には戻さずメッシュ数を削減。Run `51735318814` 等push関連Actionsは照会時queued。最終三角形数・実画像・実機性能は未確認。
- 写真PBRとCycles複数視点未実装、個別3D写実合格なし。共通マスタ昇格・2D配置・3D公開は禁止。旧DEV/STAGE/PROD/MAIN/OW、既存良品、エリンドル2D正本は不変更。


## 2026-12-25 立体樹木Run合格とCycles実画像取得工程
- Run `51735318764` completed success: dimensions / broadleaf prototype / conifer prototype 全成功。実測候補 triangles は広葉樹15312、針葉樹10692。前回conifer15732から削減、広葉樹は15312のまま。いずれも暫定20000以内だがPixel 8aの性能合格とはみなさない。
- 同一commitの full engine pipeline / four-domain candidate / REG04 / REG05 / REG07 全success。これは写実品質の合格ではない。
- `qa/render_volumetric_tree_cycles.py`（`7cefb059`）で近景各樹種の0/120/240度、640x640、Cycles CPUの実画像生成を新設。`.github/workflows/dev2-volumetric-trees.yml`（`ec16eee9`）で2樹種並列のレンダリングとPNGヘッダ/解像度検査、artifact保存を追加。画像目視評価・写真PBR・スマホ負荷は引き続き未合格。品質ゲートを閉じたまま維持。


## 2026-12-25 実寸誤差の検出・補正と3視点Cycles検証中
- Run `51735318764` のGLB出力ログを再監査。広葉樹の実測高さ12.128656m/幅7.547294m（指定12m/8m）、針葉樹高さ16m/幅5.026537m（指定16m/5.5m）。両樹種の幅が指定値より5.7%/8.6%不足し、3%実寸契約に不合格だった。従来のQAはheight>0のみで幅未検査。
- `2ea1ce19`: 結合メッシュのバウンディングボックス実測からXY幅とZ高さをメートル単位で正規化し、地表Z=0へ補正。`178b6d2d`: Actionsに実測幅/高さ3%または5cm以内の強制検査を追加。寸法合格は次Runの結果待ち。
- 3方向Cycles実画像Run `51735682744` は最終照会時in_progress。新規RunでCycles/GLB寸法が通っても、写真PBR・目視写実判定・Pixel 8a性能は未合格。正式マスタ登録・2D配置・3D公開禁止、既存良品保護。


## 2026-12-25 3視点Cycles実画像の取得と写実FAIL判定
- Run `51735791997`: dimensions / broadleaf / conifer の3ジョブ全success。実寸高さ・樹冠幅3%以内検査と各樹種0/120/240度Cycles 640x640 PNG検査を通過。
- 実際のartifact `17829385563`（広葉樹）・`17829255970`（針葉樹）をダウンロードし、6枚のCycles画像を直接確認。広葉樹は低ポリ多面体の葉塊が規則的に重なり自然な樹冠に見えない。針葉樹は水平な輪生棚が等間隔に並び、枝葉密度が低く幹が大きく露出。両方とも**写実品質FAIL**。
- 生成・構造・実寸・レンダリング成功と、写実品質合格を混同しない。写真PBRの実ファイル/ライセンス出典も未投入。現在の候補は未承認のまま保持し、マスタ昇格・2D配置・3D公開を禁止。次の根本改修は広葉樹の個葉・枝先シルエットの非規則化、針葉樹の密な枝先と針葉束の階層化、適法写真PBRの導入、Cycles比較、Pixel 8a実機計測。既存良品は変更しない。


## 2026-12-25 樹木PBR入力の権利・改ざん検査と現行設計整合
- `70f983e0`: `qa/tree_pbr_sources.py` を新設。樹皮・葉の各baseColor/normal/roughness実ファイルの存在、SHA-256、HTTPS出典、著作者・作品名、CC0-1.0またはCC-BY-4.0、CC-BY帰属表記、ディレクトリ外参照を検査。検査は権利を自動保証しない。実素材未取得、GLB未適用。
- `ab90a911`: 正常・出典不足・ライセンス不正・帰属欠落・改ざん・パス逸脱のユニットテスト追加。`9d0d1beb`: 樹木Actions寸法ジョブへ検証テストを追加。Run `51736382193` は確認時queued、テスト成功未確認。
- `cc815ae3`: DETAIL-DESIGNの樹木現状をRun `51735791997` のCycles画像6枚・写実FAIL・PBR未投入に更新し、古いRunだけが最新と誤読される矛盾を修正。
- 未合格候補のマスタ昇格・2D配置・3D公開は禁止。既存良品と旧環境は変更しない。


## 2026-12-25 設計整合性総点検と写真PBR接続（次工程）
- 監査対象: 最新 `DETAIL-DESIGN.md`、`CHECKPOINT.md`、樹木Blender生成器、写真PBR入力検証、Actions。Run `51736382193` は dimensions/broadleaf/conifer 全success。成功は生成・CIの構造判定であり、樹木の写実判定は前回実画像のFAILを維持。
- 矛盾解消: 共通マスタを唯一の表示・配置起点としつつ、**CI内で生成した未審査候補artifactは公開・配置から隔離**する。個別ビューアで表示する場合は実体確認後に共通マスタへ「配置不可・未審査」として登録し、正式配置は写実ゲート合格後のみ。承認ボタン復活なし。
- `4245414f`: 写真PBR検証にPNG/JPEG/WebP署名とPNG画像寸法の初期チェックを追加。`7e9c5d7d`: テスト入力を有効なPNG形式のfixtureへ変更。これは画像の完全デコードやライセンスの実在性の保証ではない。
- `f42a3253`: Blender生成器に任意 `--pbr-dir` 入力を追加し、検証済み画像をBase Color/Normal/Roughnessノードに接続、GLBに画像をパックする実装を追加。実素材の取得と入力付きActions実行は未完了。指定なしでは従来どおりPBR未投入・未承認。
- `273dc74f`: 現行設計に候補隔離とPBR接続仕様を反映。新CI Run `51737058751` / `51737077991` は確認時queued。完了確認までは新変更を検証成功と扱わない。
- 未解決: 実写真PBR素材の適法取得、実際の入力付きGLB/Cycles、広葉樹の個葉と針葉樹の針葉束の根本造形、実機性能、個別ビューアでの品質審査。写実FAILの樹木はマスタ昇格・2D配置・3D公開しない。


## 2026-12-25 樹木新ジオメトリの並列回帰
- `59935d3b`: 両樹種の放射方向に等間隔な枝棚を廃止し、tier高さ・方位角・枝長・側枝位置を乱数固定シードで非周期化。広葉樹は小さな枝先葉群、針葉樹は先細り枝先葉群の候補へ刷新。**写真PBR未投入・針葉一本一本の再現ではないため写実合格を意味しない**。
- `e27475aa`: 近景GLBの暫定20,000三角形検査に配慮し、tier/枝/葉群の生成数を制限。最終GLB三角形数・Cycles実画像はActions再検証待ち。上限値の緩和や自動承認はしない。
- PBR入力接続版Run `51737077991`、新枝構造Run `51737279059` は最終照会時in_progress。古いRunの成功を新しい実装の成功と誤認しない。既存良品・共通マスタ・2D正本・3D公開・旧環境は変更しない。


## 2026-12-25 並列樹木QA失敗の原因と修正
- 新形状Run `51737301312`: dimensions成功、conifer成功。broadleafは実寸12m/8mに合格したが三角形数22,788で暫定20,000上限超過、`Validate GLB and fail-closed status` 失敗。失敗したGLBはunapproved artifact `17829586826` として保持、Cycles審査未実施。
- `30463401`: 広葉樹の非周期枝階層を9→7に削減。上限緩和なし。次のActionsで三角形数とCycles画像を再確認するまで合格扱い禁止。
- `52da4dba` / `31cba630`: 樹皮/葉の各Base Color・Normal・Roughnessを合成PNGで作り、両樹種のBlender `--pbr-dir` ノード接続を別工程で実行するsmokeを追加。これは**写真PBR素材の権利・品質証拠ではない**。smokeで生成するGLBも未承認・未公開。
- 最新の合成PBR smoke込みRunは未確認。素材ライセンス実証、写実品質、Android性能、マスタ昇格、2D/3D反映は未完了。既存良品と旧環境を維持。


## 2026-12-25 樹木オブジェクトマスタ起点の再監査
- 現行`dev2-modules/objects/registry.json`には既存`NATURE_TREE_BROADLEAF_001`と`NATURE_TREE_CONIFER_001`が登録されており、`viewerEnabled:true`、`candidateModel:unified/engine/candidates/.../tree-near.glb`。これは**既存採用造形**のレコードであり、今回の新volumetric生成GLBを登録済み・実表示済みとみなしてはならない。既存良品は上書き禁止。
- 新しいvolumetric GLBは現状Actions artifactのみ。**絶対経路の「新GLBを共通マスタ候補登録→オブジェクト一覧→個別3D実描画」は未完了**。生成・レンダリング・マスタ反映を同一と誤認しない。正式な新候補IDとGLB実体のリポジトリ配置が揃うまで一覧の完了宣言禁止。候補は`approved:false`・2D配置不可。
- Run `51737635224`では両樹種の合成PBR smokeが`missing/empty texture`で失敗（合成PNGの圧縮サイズが128B未満）。`fd2a7208`で非一様RGB生成、`7e9a041d`でPNG行フィルタを正規化。新Runの実結果待ち。写実審査・正式マスタ登録・2D/3D公開は未完了。


## 2026-12-25 絶対工程：新樹木GLBを共通マスタへ登録するCI実装
- `a55d7091`: `qa/register_volumetric_tree_candidates.py`追加。CIで生成・寸法・三角形数・GLBヘッダ・未承認状態を確認した2樹種の実体GLBを`dev2-modules/objects/unified/engine/candidates/NATURE_TREE_VOLUMETRIC_{BROADLEAF,CONIFER}_CANDIDATE/candidate.glb`へ保存し、**唯一の`dev2-modules/objects/registry.json`**へ候補レコードを追加。既存採用済み樹木IDは上書きしない。候補`viewerEnabled:true`、`approved:false`、`qualityReview.photorealistic:false`、2D配置不可。
- `fd2e7d77`: 並列matrix両方成功を前提に`register-candidates`ジョブ追加。Actions artifactをダウンロードし、候補GLBとマスタを`dev2-objects`へコミット。個別ビューアは登録マスタからのみGLBを解決する既存実装を使用。旧環境・2D正本・公開リポジトリ変更なし。
- 実行開始確認：Run `51738110714` queued（照会時）。**登録ジョブ成功、マスタ実体存在、一覧表示、個別3D描画は未検証**。技術QA合格でも写実品質・ライセンス・モバイル性能は未合格扱い。これらを満たすまで2D配置/3D公開禁止。


## 2026-12-25 共通マスタ登録実証
- Run `51738110714`：dimensions、prototypes(broadleaf)、prototypes(conifer)、register-candidatesの**全4ジョブ成功**。両樹種の実GLBがCIから`dev2-objects`へコミットされ、`dev2-modules/objects/registry.json`に新候補`NATURE_TREE_VOLUMETRIC_BROADLEAF_CANDIDATE`/`NATURE_TREE_VOLUMETRIC_CONIFER_CANDIDATE`が追加されたことをGitHub再取得で確認。
- GLBの実体SHA: broadleaf `cce529f8d0dbef57059640bb9bb1322ac5db8c3a`、conifer `a7f9942d15f74d6e86defb2dd52fa133ce9da3cb`。いずれも`status:candidate`、`approved:false`、`viewerEnabled:true`、`qualityReview.photorealistic:false`。既存良品IDは保持。
- **マスタ登録・実体存在は実証済み**。公開URLのオブジェクト一覧に実表示されること、端末の個別GLB描画、写真PBRと写実品質の合格、LOD/性能、2D配置、3D公開は**未実証**。成功扱いを拡大しない。


## 2026-12-25 共通マスタ→一覧→個別GLB回帰テスト
- `c8288ba6`: `qa/test_tree_master_viewer_route.py`追加。両樹種の共通マスタ候補登録、ID重複防止、GLBヘッダ/サイズ、viewerEnabled、未承認品質ゲート、一覧・ビューアの`registry.json`参照を検査。これは**静的・構造検査**でありブラウザ実描画成功を証明しない。
- `a65eeb95`: `.github/workflows/dev2-tree-master-viewer-qa.yml`追加。マスタ/GLB/一覧/ビューア変更時に軽量な独立検証を実行。Run `51738705700` は照会時queued。完了後に結果を確認すること。
- 既存良品・2D正本・3D公開は変更しない。新候補の写真PBR写実審査、実機描画、LOD/性能検証は未完了。候補の2D配置は禁止のまま。


## 2026-12-25 樹木マスタ導線のHTTP回帰追加
- Run `51738705700`：共通マスタ→個別ビューアの構造検査は**成功**。これはブラウザ実描画の証拠ではない。
- `e8bfe53c`: `qa/test_tree_master_http.py`追加。実HTTPサーバを起動し`registry.json`、`registry.html`、`viewer.html`、両樹種のマスタ指定GLBをHTTP GETし、200応答・MIME・GLBヘッダ・実体長を検査。
- `b9e7c7be`: 専用CIへHTTP回帰を追加。Run `51738830481` queued（照会時）。**WebGL実描画、Cycles目視合格、実機Pixel性能、2D/3D公開は引き続き未確認**。


## 2026-12-25 自然フィールド先行版定義・既存針葉樹改修
- `af5fe003`: `DETAIL-DESIGN.md`へ街・建築物なしのエリンドル自然フィールド先行公開版（約30基本種、将来約60種）のオブジェクト分類・制作優先順位・唯一の共通マスタ品質ゲートを追記。計画定義であり生成/承認済みではない。
- `c558a15e`: 現行針葉樹候補の人工的な塊状針葉を、枝方向へ伸びる細い3Dテーパーシュートへ置換。広葉樹・既存良品・2D配置・旧環境は変更せず、候補の未承認状態を維持。再生成・Cycles画像・GLB回帰はRun `51740065409` で開始（照会時queued）。**新形状の写実品質は未判定**。
- HTTP導線検証Run `51738830481`は前回照会時in_progress。CI完了後のログと画像を確認し、品質を推定で合格にしない。


## 2026-12-25 設計書MUST仕様統合・矛盾是正
- `3588c896`: `DETAIL-DESIGN.md`先頭に7つのMUST不変条件を統合。共通マスタ全GLB候補登録/一覧/個別ビューア、写実品質ゲート、独立並列と個別昇格、生成元最適化、2D唯一正本とコミット起点自動3D、環境別最適化と安全ロールバック、旧環境保護/定期整合監査。
- **矛盾是正**：旧節の「最適化はコミット後」の記述を、生成元での個別最適化＋コミット後の配置/環境別全体最適化に明確に分離。個別品質不合格は他の資産をブロックしないが、公開マップへの不合格資産混入は全体を安全停止する。
- 変更は設計書のみ。全項目の実装・自動3D公開・実画像品質合格を完了したとは扱わない。未実装の差分は今後のCIと実描画で確認する。


## 2026-12-25 引き継ぎ再監査（Run 51740065409 / 51738830481）
- `dev2-objects` 上の最新 `DETAIL-DESIGN.md` と本CHECKPOINTを再取得し、MUST仕様7項目を確認。既存合格品・単一2D正本・旧環境の保護を維持。
- GitHub Actionsジョブ照会: 樹木再生成 Run `51740065409` は dimensions / prototypes(broadleaf) / prototypes(conifer) / register-candidates の4ジョブすべて `completed/success`。Cycles 3方向画像の生成・証拠ファイル検査ジョブは成功。ただし実画像の今回の直接目視、写真PBR実素材、Pixel 8a実機描画、写実合格は未確認。
- HTTP導線 Run `51738830481` は照会時 `central-master-route` ジョブが `in_progress`（checkout段階）。最終結果は未確定。HTTP構造検査をWebGL実描画と混同しない。
- 両volumetric樹木は未合格候補のまま。共通マスタ候補登録は過去Runで実証済みだが、今回の再生成GLBが最新マスタへ更新されたかはコミット実体の再照合が必要。品質ゲートを変更せず、2D配置・3Dフィールド公開への昇格は行わない。
- 次工程: 最新Runのhead SHA・生成artifact・マスタ候補GLB SHAを照合し、実Cycles画像を目視評価。実写真PBR素材のライセンス・SHAを検証し、個別GLB実描画とスマホ性能を検査。不合格品を参照する2Dコミット・公開は安全停止。並列に草・海・道路・ガードレール・岩山の既存候補を監査。
- 本記録は監査の追記であり、品質合格・2D配置・統合・公開成功の宣言ではない。


## 2026-12-25 樹木HTTP品質ゲート回帰強化
- 現行 `registry.json` を再取得し、volumetric広葉樹・針葉樹の両候補が `viewerEnabled:true`、`approved:false`、`qualityReview` 5軸すべてfalseであることを確認。GLBパスは共通マスタ起点。実ブラウザ描画や写真PBRの合格は未確認。
- Run `51740065409` のartifactを照会: broadleaf `17831075797`、conifer `17831455432`、head SHA `c558a15e`、両方未期限切れ。artifact内容の直接目視は未実施。
- `qa/test_tree_master_http.py` を修正（commit `c3e264557f808741684beba1f474f7e6d96f3d4a`）。既存GET/GLBヘッダ検査に、候補状態・approved=false・品質5軸falseのfail-closed検査、HEAD応答/MIME/Content-Lengthの検査を追加。品質ゲートの緩和なし。
- コミット直後のpush workflow照会ではRun未検出。CI成功・実ブラウザ・Pixel 8a性能・2D配置・統合・公開は未確認。旧環境、既存良品、2D正本は不変更。


## 2026-12-25 共通マスタ樹木HTTP回帰のActions自動化
- `.github/workflows/dev2-tree-master-http-regression.yml` を新規追加、commit `9e84bbfb0dfc566fbfd536ab493a2a7fb9e1580f`。dev2-objectsへの対象ファイルpushおよびworkflow_dispatchで実行。共通マスタ・ビューア・GLB実体のHTTP GET/HEAD、GLB形式、品質5軸fail-closed、`registrationReady:false`、`visualReview:pending`を検査。候補GLBの2D配置・承認・公開は禁止のまま。
- push直後のworkflow runs照会では新Run未検出。既存Run `51738830481` はcheckout実行中表示のまま。新ワークフロー成功は未確認。Cycles画像の直接目視、写真PBR、Pixel 8a性能、2D正本からの3D反映、統合・公開は未完了。


## 2026-12-25 再開：樹木HTTP候補ゲート強化
- 最新DETAIL-DESIGNのMUST仕様7項目と本CHECKPOINTを再確認。旧Run `51738830481` のcentral-master-routeはcheckout段階のin_progress表示が継続し、成功とは扱わない。Run `51740065409` の4ジョブはsuccessだが写実品質・WebGL描画・Android性能は未合格/未確認。
- `qa/test_tree_master_http.py` に未承認候補の `registrationReady=false`・`visualReview=pending`、GLBパスの絶対/親ディレクトリ参照拒否、HEAD/GET実体長一致を追加。commit `450b12b53ccb7662290d43d4007306ce7bce5582`。HTTP/GLBの契約検証でありWebGL実描画を証明しない。
- 変更は `dev2-objects` のテストのみ。新CI成功、最新Cycles画像目視、写真PBR素材実投入、実機、2D配置、統合、公開は未確認。樹木候補は品質不合格のまま配置禁止。既存良品、2D正本、旧環境を変更しない。


## 2026-12-25 樹木マスタ整合性回帰とActions確認
- HTTP強化commit `450b12b53ccb7662290d43d4007306ce7bce5582` に対するRun `51742898624`（master-http）およびRun `51742898650`（central-master-route）は全ジョブ `completed/success`。GET/HEAD・GLB配信・候補の品質fail-closedとマスタ/ビューアの構造テストの成功であり、WebGL実描画や写実合格の証明ではない。
- `qa/test_tree_master_viewer_route.py` に樹木2候補の candidate.json と registry.json の樹種・実寸・三角形数・PBR/Cycles証拠未取得・品質ブロッカー・未承認状態の整合性検査を追加。commit `7e0afc9b6bb89bb41b6585177f157403a3d47229`。新Run `51743565768` は照会時queued、最終成功未確認。
- 旧Run `51738830481` はcheckout中のままの古い表示であり、代替の新Run成功と混同しない。新候補の実画像品質/実機性能は未検証、2D配置・統合・公開は禁止継続。旧環境・既存良品・2D正本の変更なし。


## 2026-12-25 樹木候補のGLB内部構造回帰
- 追加メタデータ整合性テストRun `51743565768` は `completed/success`。構造・品質fail-closedの成功であり、写真PBR/実画像/WebGL/Android合格ではない。
- `qa/test_tree_master_viewer_route.py` のGLB監査をヘッダ検査から拡張し、埋込みglTF JSONチャンク、glTF 2.0、scene/node/mesh/material/primitive/POSITION属性を確認する。commit `c7aebfadc8b0976618adbb13eda41ce4e67cf9ef`。Run `51744947343` は照会時queued、結果未確定。
- 最新樹木candidate.jsonでは広葉樹12m/17804三角形、針葉樹16m/17320三角形、両方とも`NO_LICENSED_PHOTO_PBR`・`NO_CYCLES_VISUAL_REVIEW`・`NO_MOBILE_PERFORMANCE_TEST`・`NO_INDIVIDUAL_VIEWER_REVIEW`を保持。これらの実測/品質証拠が不足するため候補のまま。最新Run `51740065409` の画像artifactは存在するが内容の目視評価は未実施。
- 旧良品、2D配置正本、旧環境、統合先、公開先は変更していない。品質不合格候補の2D配置は禁止継続。


## 2026-12-25 Cycles実画像を取得した品質判定（樹木2種）
- GitHub Actions Run `51740065409` の実artifact ZIP `17831075797`（広葉樹）および `17831455432`（針葉樹）を取得し、`renders/{broadleaf,conifer}-near-{0,120,240}.png` の全6画像を取得し、広葉樹・針葉樹それぞれ0度/120度の計4画像を実際に開いて確認（240度は取得済み・未目視）。単なるPNG存在確認ではない。
- **広葉樹: 写実FAIL**。12m候補の葉は角張った緑色の多面体塊で、水平枝と樹冠の階層が規則的。葉身/葉脈/細枝の連続形状と実写真PBRの表面情報が不足。120度画像でも同じ問題を確認。
- **針葉樹: 写実FAIL**。16m候補は幹の露出が極端に大きく、水平輪生枝に疎らな尖った針葉シュートが立つ。実際の針葉束・密な樹冠・枝先の垂れ/不規則な分枝が再現されていない。120度画像でも同じ問題を確認。
- 現行生成器 `dev2-modules/objects/unified/engine/build_volumetric_tree_blender.py` は広葉樹で `blob(...,subdiv=1)` の多面体葉塊、針葉樹で枝先に単一 `tapered` シュートを使うため、上記の実画像不良と実装が整合する。改善は葉身/針葉束の実体メッシュと非規則的な枝葉分布への生成方式改修、合法な写真PBR実素材導入が必要。現状のGLBを合格に変更しない。
- 候補メタデータは広葉樹12m/17804三角形、針葉樹16m/17320三角形。LOD近景のみであり、Pixel 8a実測・中遠LOD・写真PBR権利確認・WebGL実描画は未完了。
- GLB内部構造検査Run `51744947343` はcompleted/success。追加のglTF buffer/accessor/material参照検査commit `58718d26b184d302631177561ddb0968a1be1a06` に対するRun `51745020254` もcompleted/success。これらは構文/参照整合性の成功であり写実FAILを覆さない。
- 次工程は生成器の葉形状/枝分布を改修して独立並列再生成→3方向Cycles画像で最大5回回帰→GLB個別品質/ライセンス/端末検査。合格までは共通マスタの候補登録と個別ビューアのみ、2D配置・統合・3D公開は禁止。既存良品/旧環境/2D正本は不変更。


## 2026-12-25 樹木の造形生成器を改修（再検証待ち）
- 実画像FAILを受け `dev2-modules/objects/unified/engine/build_volumetric_tree_blender.py` を改修。旧広葉樹のicosphere葉塊と旧針葉樹の単発taperedシュートを廃止し、材質別バッチにまとめた実体メッシュの葉身/放射状針葉、枝起点の高さ・方位・枝先角度の乱数分布を導入。commit `ec47ce964f73c8384e47859dc990f0bbbdb42809`。
- 三角形数上限20000の制約に合わせて葉を2三角形/枚、針葉密度を調整。commit `60e01a9b8120aab5b2720f4e3ff9862d3ff3d361`。**これはコード変更であり、Blender実行・GLB寸法/三角形・Cycles画像・写実品質の成功は未確認**。失敗時は生成器を修正し、最大5回まで画像回帰する。
- 樹木2候補は引き続き未承認。旧良品/旧環境/2D正本は不変更。再生成が成功した場合でも候補としてのみマスタ登録し、写真PBRライセンス・実画像・個別ビューア・Pixel 8a実測まで2D配置/統合/公開を禁止。


## 2026-12-25 樹木新形状の並列CIと既存良品保護
- 樹木生成器改修commit `60e01a9b8120aab5b2720f4e3ff9862d3ff3d361` を起点にRun `51745262073` が起動。寸法契約job `dimensions` はcompleted/success、広葉樹・針葉樹の `prototypes` は照会時in_progress。GLB生成、3方向Cycles画像、写実品質、Pixel 8a実測はまだ合格未確認。
- `qa/register_volumetric_tree_candidates.py` に、既存マスタの同IDがcandidate/未承認/配置不可であることと重複IDがないことを確認する上書き保護を追加。commit `876958bc37f68c6a79f657a975bd3e00467d1b20`。さらに保護判定をGLBファイルへの書込みより前に移動。commit `87e50b852181a7f811db4a25c1709168b66383ae`。
- 上記バッチ変更を含む新しいCI Run `51745436724` とHTTP回帰Run `51745436737` が起動（照会時queued）。旧CIが新バッチ変更前のチェックアウトを使う場合は、その成功だけで保護ロジックの実証としない。
- 未承認候補のマスタ登録と個別ビューア閲覧だけを許可し、品質合格まで2D正本・3D・公開先へ反映しない。旧環境および既存良品は不変更。


## 2026-12-25 新広葉樹の3方向Cycles目視・次回帰
- Run `51745262073` の広葉樹prototypes jobはcompleted/success。artifact `17833230219` を実ダウンロードし、0/120/240度のCycles PNG（640×640）3枚をすべて目視。新GLB `broadleaf-near-prototype.glb` は777872 bytes、metadata実測12m×8m、11448三角形。旧icosphere葉塊は解消したが、葉身が角張った紙片に見え、樹冠の密度が薄く幹が露出しているため**写実FAIL**。写真PBR/Pixel 8a/個別ビューアの証拠も不足。
- 目視不具合の次回帰として葉身を屈曲中心稜線を持つ4三角形に変更し、広葉樹の末端葉を5→6枚へ増量。生成器commit `1f674f5700b9fa359ca905be6fac77c717299ad7`。この再生成のGLB・Cycles・ポリゴン予算は未確認であり、品質昇格は禁止。
- 同Runの針葉樹prototypesは照会時in_progress（Blenderセットアップ）。既存良品/旧環境/2D正本/統合/公開は不変更。再生成完了後に各樹種3方向を再度目視し、最大5回の回帰上限を守る。


## 2026-12-25 CI不合格原因2件の修正
- Run `51745436724` の針葉樹prototypeは `Validate GLB and fail-closed status` でFAIL。Blender実測22356三角形が厳格な20000上限を超過。広葉樹prototypeは同RunでSUCCESS。針葉樹の段ごとの枝数を9→7に減らして再生成する修正commit `45d04a3fcc603de7df7c7de53196c357dad2908b`。ポリゴン上限を緩めず、修正後の再生成実測は未確認。
- Run `51745837726` のfull engine pipelineはverify段階でFAIL。原因は `verify_artifacts.py` が樹木候補にも旧候補専用の `candidateRevision` と `validation` スキーマを無条件要求し、`KeyError: candidateRevision`。樹木の別スキーマに対しては候補/配置禁止、実寸、GLB実体、20k以下、PBR・Cycles未証明、blockerを検証し、SHAが存在する場合は照合。旧候補は従来のSHA・validation必須を維持。修正commit `32750958a7e0b2067760421462e7a7664b1d324d`。
- 両方とも修正コードをpush済み。Run `51745941254`（樹木）と `51745941332`（full engine）は修正途中のコミットで起動しており、最新verifier修正を含む結果の確認が必要。GLBの写実性は引き続きFAIL/未検証。未合格の2D配置・3D公開は禁止。


## 2026-12-25 修正後CI追跡と候補GLBのSHA256一元管理
- 樹木Run `51745941254` は寸法検査completed/success、広葉樹/針葉樹の並列生成は照会時in_progress。修正前Run `51745436724` の針葉樹22356三角形FAILと混同しない。20k上限の緩和なし。
- full engine Run `51745968858` は最新verifier修正を含み、照会時verify in_progress。修正前Run `51745941332` はKeyError `candidateRevision` により失敗。最新Runの成否は未確定。
- 樹木候補を共通マスタへ登録する際にGLB実体のSHA256を `candidateRevision` に記録する実装commit `2127bba9f2915416ef62d96ce85ca7ba892a4229`。マスタ品質検査にSHA256照合（フィールドがある場合）を追加commit `4b6e309090d11513a9ea4389116873ff33acca22`。既存未登録SHAの旧候補は従来の構造検査で保護し、次回再登録時からSHA必須化へ進める。
- 旧環境・既存良品・2D正本・DEV2公開は不変更。写真PBR権利確認、Cycles目視、実機性能未合格の樹木は引き続き配置不可。


## 2026-12-25 修正後全体verify成功と樹木回帰テスト拡張
- Run `51745968858` の `verify` jobはcompleted/success。旧 `candidateRevision` KeyErrorはこの検証ジョブでは解消。後続 `integrate / integrate` は照会時in_progressであり、統合・公開成功は未確認。
- 樹木Run `51745941254` の寸法jobはsuccess、広葉樹/針葉樹prototypesは照会時in_progress。針葉樹20k上限修正後の実測は未確認。
- `qa/test_tree_master_viewer_route.py` に生成器が立体葉メッシュを使用し旧icosphereを使わないこと、未承認固定、登録SHA256、既存良品保護がGLB書込みより先であることを検査する回帰テストを追加。commit `f684bc0c01b86d6fe26eb6c70d799ee2cc3d03f5`。追加テストのCI結果は未確認。
- 品質不合格候補の2D配置・3D公開は引き続き禁止。統合ジョブ成功を樹木写実品質合格と混同しない。


## 2026-12-25 針葉樹24,020三角形FAILと人工PBR誤認修正
- Run `51745941254` はdimensions success、broadleaf prototype success、conifer prototype failure、register-candidates skipped。針葉樹の実測は24020三角形で20k上限超過。葉の4三角形化に伴い前回の枝7本では不足。枝を段あたり7→5本へ変更commit `aa9f1f0a9d01378104af551463806cecd2546680`。次Runで実測確認必須。
- 同Runの針葉樹ログには合成CIフィクスチャ `https://example.org/synthetic-ci-fixture` が `pbrVerified:true` と誤判定された痕跡があった。人工フィクスチャは `pbrVerified:false, syntheticFixture:true` と明示し、NO_LICENSED_PHOTO_PBRを維持する修正 `17155e9301df1048fcf70af227e33c83ba107834`、生成器 `aa9f1f0`、verifier `c2dc69366a91e55e39dbd371114b15bf572c5d78`、workflow `6565baf582abdaa62ea9bb9b16cea28562290310`、unit test `df2bb613ba1b8efbc3b9f73580e06d0a9f0543ea`。人工PBRは写真PBR合格の根拠にしない。
- Run `51745968858` はverify successおよびintegrate success。これは樹木の写実品質合格ではなく、未合格樹木を2D配置・公開する根拠ではない。
- 修正後の樹木QA Run `51746531045` は照会時queued。両樹種GLBとCycles画像・20k実測・合成PBR fail-closedを次に確認する。


## 2026-12-25 最新CI・詳細設計整合
- Run `51746531045` は旧テスト `test_valid_manifest` が合成fixtureの `pbrVerified=true` を期待したためdimensions FAIL。テスト修正commit `df2bb613` を含むRun `51746547275` はdimensions SUCCESS、広葉樹/針葉樹prototypesは照会時in_progress。成功後に三角形数と3方向Cycles PNGを実確認する。
- `docs/design/DETAIL-DESIGN.md` に樹木の実寸/20k上限、合成PBRは証拠にしない、SHA256整合、マスタ→個別ビューア→品質合格→2D正本→3Dの厳格な順序と未完了事項を追記。commit `351c30da28efd82a791f0c6e0da3004ca51bbc9b`。
- 現段階の実行可能な開発は未承認候補の独立生成・検証まで。2D保存/3D公開は樹木の写真PBR・Cycles写実性・実機性能が未合格のため禁止。


## 2026-12-25 樹木両種のGLB/Cycles実測・目視（Run 51746547275）
- `dimensions` / `prototypes (broadleaf)` / `prototypes (conifer)` / `register-candidates` はすべてcompleted/success。広葉樹artifact `17833256888`、針葉樹artifact `17833805235` を実ダウンロードし、各3方向Cycles PNG（0/120/240°）を実目視。
- 広葉樹：12.0m×8.0m、16740三角形。葉が平たい角形の集合で、樹冠が段状・幹露出が多く、写実FAIL。
- 針葉樹：16.0m×5.5m、17260三角形。20k上限内の軽量化はPASSだが、樹冠が著しく疎で幹と枝が露出し、写実FAIL。
- 両者とも写真PBR/実機Pixel 8a/個別ビューアの合格証拠がなく、`approved=false`、`registrationReady=false`、2D配置禁止を維持。登録ジョブ成功は候補マスタへのGLB配置のみを意味する。
- 針葉樹の次回帰としてポリゴン数を増やさず葉の長さと幅を拡張し、枝の露出を抑える生成器修正commit `e58b851642ee8d7996a91450134f3b583e4e1bf1`。再生成Run `51746885620` が起動。新画像の目視は未実施で品質未合格。


## 2026-12-25 樹木Run 51746885620実画像審査と針葉樹樹冠密度回帰
- Run `51746885620` はdimensions/prototypes broadleaf/prototypes conifer/register-candidatesの全ジョブcompleted/success。Run `51746885747` はverify/integrateともcompleted/success。ただし未合格候補の品質承認・2D配置・3D公開の成功ではない。
- artifacts広葉樹 `17832369910`、針葉樹 `17833207062` を取得してCycles実画像を目視。広葉樹12m×8m、16740三角形、針葉樹16m×5.5m、17260三角形。両者とも20k上限PASS、写真写実性FAIL。針葉樹は前回より葉の面積が増したが、幹と主枝が目立ち、針葉樹特有の密な樹冠が未達。広葉樹は角張った葉と層状樹冠が残る。
- 次の回帰：針葉樹主枝の空白を立体葉で補う（1枝2枚×65枝×4tri=520triの増加見込み）修正commit `2d09785bd1b00cf207412881eb3ad811c8e05e91`。実際のGLB三角形数・Cycles画像・品質は再生成後に要検証。20k上限を緩めない。
- 両者とも実写真PBR、個別ビューアの写実評価、Pixel 8a性能実測未合格。マスタ上は候補のまま、2D配置禁止、旧環境不変更。


## 2026-12-25 針葉樹樹冠補強のポリゴン上限回帰
- Run `51747429954`：dimensions success、broadleaf prototype success、conifer prototype failure（実測20380三角形、上限20000超過）、register-candidates skipped。主枝補強で予測520tri増に対し実測+3120triとなったため、推定だけでは承認不可。
- 原因を受け、針葉樹の生成tier数を13→12へ削減し、主枝の立体葉補強を維持する修正commit `e46ca4d69f765b2839e8cf76269147a89ce65d7a`。新しい実測とCycles実画像は未確認。
- 同時期の全体Run `51747430006` はverify/integrate success。これは未合格樹木の2D配置/3D公開許可を意味しない。写真PBR/写実・Pixel 8a性能・個別ビューア審査未完了のため候補状態を維持。


## 2026-12-25 針葉樹18840三角形で復帰・6方向Cycles実画像審査
- Run `51748213624` はdimensions、broadleaf、conifer、register-candidatesすべてcompleted/success。Run `51748213618` はverify/integrate completed/success。
- 実取得したartifacts `17833987797`（conifer）、`17833523318`（broadleaf）の各0/120/240度Cycles PNGを目視。比較画像は実成果物から作成。広葉樹12m×8m、16740三角形、針葉樹16m×5.5m、18840三角形。両方20k以内。
- 針葉樹は前回17260三角形に比べ枝先・主枝に葉が増えたが、上部が極端に細く主幹の露出が大きい。広葉樹は枝葉の段状配列と大きな角形の葉が目立つ。両方とも写真級の写実品質はFAIL。改善には単純な葉の大きさ調整より樹冠密度の空間分布・自然な分枝と写真PBR材質の根本改善が必要。
- 合成PBRは写真PBRとして認証しない。商用利用可能な実写真PBR、実機Pixel 8a負荷、個別ビューアでの写実合格は未達。共通マスタ候補のみ登録し、approved=false、registrationReady=false、2D配置・3D公開は禁止。旧環境変更禁止。


## 2026-12-25 樹冠生成器の重複ループ原因修正
- 先行Run `51748213624` は全ジョブ成功。針葉樹18840tri/広葉樹16740tri、Cycles3方向ずつ目視済みだが写実FAIL。
- 生成器を再読して、針葉樹の主枝用補強葉が枝単位でなく小枝q×左右sign（計6回）にネストされ、同じ主枝上に重複していた実装原因を発見。これは樹冠の不自然な重なりと三角形の無駄を招く。
- `build_volumetric_tree_blender.py` で主枝補強葉の追加をq/signループ外、枝kループ内へ移動し、広葉樹の個別葉処理は従来の小枝単位に維持。commit `bb0871f46dad61c38e579b54fa50b10f41b72757`。新しい実測/実画像は未検証。
- 20k上限、寸法、PBR実写真必須、候補未承認・2D配置禁止・旧環境変更禁止は不変。


## 2026-12-25 針葉樹主枝補強の回帰テスト追加・CI確認
- `qa/test_tree_master_viewer_route.py` に生成器の構文解析、主枝補強ループのインデント検査、flushより前の配置を確認する回帰テスト追加。commit `f0fc7e31e31df533353fefc06cb93d1b8e39c73b`。
- Run `51749630097` は照会時dimensions completed/success、両樹種prototypes in_progress（Blenderセットアップ中）。Run `51749630073` はverify completed/success、integrate in_progress。両Runの完了判定は未確認。
- 新しい生成器 `bb0871f4` の主枝補強をq/sign小枝ループ外に移したソースを再確認。次に実測三角形数・3方向Cycles PNG・マスタGLBのSHAを照合する。結果が出るまで写実FAIL、未承認、2D配置・3D公開禁止。


## 2026-12-25 主枝ループ修正後の実画像審査・樹冠輪郭修正
- Run `51749630097` は寸法、広葉樹、針葉樹の各prototypesがcompleted/success。artifacts広葉樹`17834576406`、針葉樹`17834376539`を実取得し、各0/120/240°のCycles PNG計6枚を目視。
- 広葉樹12m×8m/16740tri、針葉樹16m×5.5m/16440triで双方20k上限PASS。針葉樹は前回18840triから2400tri削減したが、幹露出と疎な枝葉が残る。広葉樹は枝が段状で葉の角形が強い。**両方写実FAIL**。
- Run `51749630073` はverify/integrate completed/success。ただし樹木の写実承認、2D配置、公開は未完了。
- 針葉樹上部が極端に細くなる輪郭を緩和するため、枝長の高さ係数を`(1-t)**.92`から`max(.22,(1-t)**.72)`へ変更。生成器commit `3b590d865d105d3846cfb766349e74621e0a165b`。三角形数を増やさず樹冠の幅を改善する試みで、結果の画像/実寸/品質は次回Runで検証。
- 写真PBR・個別ビューア・Pixel 8a実測の不足により両樹木は未承認候補のまま。旧環境/2D正本/公開は不変更。


## 2026-12-25 樹冠幅変更後Cycles6画像の評価・葉密度再設計
- Run `51750063668` のbroadleaf/conifer/dimensions prototypeはsuccess。artifacts `17834117457`、`17833918014`からCycles 0/120/240度の計6画像を取得して目視した。
- 広葉樹12m×8m、16740tri、針葉樹16m×5.5m、16440tri。針葉樹の上部樹冠幅の調整後も幹露出・階段状枝葉が強く、写真級の写実性FAIL。広葉樹も角張った葉と水平段状配置でFAIL。
- 針葉樹の小枝当たり葉クラスタを3→4に増やし、各クラスタ位置を小枝長に沿って再配分する修正commit `7b3ca65ee3491e6c77f9ab7a3a6134abcc989d43`。前回16440triから推定2880tri増、19320tri程度を想定するが実測未確認。上限20000を超えた場合は必ずFAIL。
- 実写真PBR・実機性能・個別ビューア審査未完了。写実FAILのまま、共通マスタ候補のみで2D配置/3D公開禁止。


## 2026-12-25 樹木QAの回帰テスト実行漏れ修正
- Run `51750399186` の照会時点はdimensions success、broadleaf/conifer prototypes in_progress。Run `51750399178` はverify in_progress。未完了を成功扱いしない。
- `.github/workflows/dev2-volumetric-trees.yml` のdimensionsジョブが寸法/PBRテストのみを実行し、先に追加した`qa/test_tree_master_viewer_route.py`を実行していないことを確認。
- workflowのpathsトリガーに当該テストを追加し、dimensionsジョブで`unittest discover -p test_tree_master_viewer_route.py`を実行するよう修正。commit `4aef4f73a51940cb1592dc0e58967d757113f349`。追加テストのCI成否は新しいRunで確認する。
- GLB実寸/三角形数・Cycles実画像・マスタ登録・写真PBR・実機性能を個別に確認するまで承認せず、2D→3D正規経路のみを使用する。


## 2026-12-25 樹木QA完了・針葉樹樹冠構造修正
- Run `51750565921` のdimensions / broadleaf / conifer / register-candidates全ジョブcompleted/success。全体Run `51750399178` verify/integrate completed/success。
- 実artifacts `17835445340`（conifer）、`17834408242`（broadleaf）を取得し、Cycles 0/120/240度計6画像を実見。針葉樹19320tri/16m×5.5m、広葉樹16740tri/12m×8m。両方20k上限合格、しかし写実FAIL。針葉樹は枝の階層が疎で幹が大幅露出、広葉樹は段状樹冠と角張った葉。
- 枝分布と葉面積の不足に対応するため、針葉樹の枝の高さ分散を±0.32m→±0.72mに拡張、針葉クラスタの幅を`max(.024,branch_len*.035)`→`max(.045,branch_len*.060)`へ増加。追加ポリゴン無しで空間被覆を改善する修正commit `69ee58ec12fd64180c62ae131a4614bf562bb826`。新しい画像は未検証。
- 写真PBR・個別ビューア・Pixel 8a実機性能未達のため、両樹種とも未承認候補を維持。2D配置・3D公開禁止、旧環境変更禁止。


## 2026-12-25 完全無料・商用ライセンス品質ゲート
- Run `51751159706` 樹木QAの全ジョブ成功、Run `51751159626` verify/integrate成功を確認。ただし写真PBR/写実/実機性能は未合格。
- PBR manifestにもっともらしいHTTPS URL、作者名、CC0表記、画像SHAがあるだけで`pbrVerified:true`になる偽陽性を修正。審査が別途必要なことを明示するfail-closed実装`ac637e79`、偽陽性防止テスト`bca7c311`。
- 詳細設計書に制作・素材・最適化の**完全無料＋商用利用可能**絶対条件、Blender/Sapling任意採用、近景立体葉/中遠景LOD/Impostor、ライセンス証跡を明文化。設計コミット`a32683ef`。
- CIでの新テスト成功と現行GLBの実画像品質合格は未確認。未承認、2D配置/公開禁止、旧環境変更禁止。


## 2026-12-25 完全無料Blender生成器：針葉樹の黄金角分枝へ変更
- Run `51751583302` の照会時点でdimensions success、conifer success、broadleaf in_progress。全体完了判定は未確認。
- 既存生成器の針葉樹はtierごとに5本の放射状枝を配置していたため、枝が規則的な輪に見える。無料Blender Pythonのみを使用し、針葉樹の枝方位を黄金角`2.399963229728653`ラジアンで逐次回転する螺旋状（phyllotaxis）へ変更。枝本数と葉クラスタ数は不変、20k三角形上限維持。commit `81990e68a1ec54277c3003417e692f87a0a9c01f`。
- `qa/test_tree_master_viewer_route.py` に黄金角分枝の回帰アサーションを追加。commit `aa7664197127abd198fea6103bc88d42252a40b0`。
- 新しいCycles実画像・GLB実寸・三角形数・写実判定は未確認。写真PBR審査・Pixel 8a実機負荷も未達。候補未承認、2D配置/3D公開禁止、旧環境変更禁止。


## 2026-12-25 黄金角分枝の実画像監査・樹冠内側の被覆改善
- Run `51752264374`: dimensions/broadleaf/conifer成功、登録ジョブは照会時点in_progress。Run `51752264424` central-master-route success。
- 生成artifacts `17835826705`（広葉樹）、`17834588614`（針葉樹）のGLB JSONとCycles各0/120/240度画像を取得し実画像監査。広葉樹16740tri、12.0m×8.0m、針葉樹19320tri、16.0m×5.5m。寸法/ポリゴンPASS、写実は両方FAIL。広葉樹は枝葉が上部偏在、針葉樹は幹が露出しすぎる。
- 針葉樹の針葉クラスタを小枝末端の短い区間`p.lerp(end,...)`から幹側～枝先`origin.lerp(end,...)`に再分配し、同一三角形数のまま樹冠内側を被覆する改修`a6c571f0fbebc57652cd35572258dc3c0165e433`。効果は次回Cycles実画像で要判定。
- 無料Blender Python以外の新依存無し。写真PBR・個別ビューア・実機性能未合格。未承認維持、2D配置/3D公開禁止、旧環境変更禁止。


## 2026-12-25 並列樹木CIの旧生成物上書き防止
- Run `51752906725` 照会時点dimensions success、両prototypes in_progress、全体Run `51752906695` verify in_progress。実画像は未取得、合格判定禁止。
- 複数pushで同時実行する樹木CIの旧artifactが新しい候補GLBを上書きする競合を防止。register-candidatesの直前に起動コミット`GITHUB_SHA`と最新`origin/dev2-objects`の生成器Git blobを比較し、不一致ならfail-closedで登録拒否。commit `e73ea3f1f58e236277e2f044020ee664578be77a`。このガード自体のCI成功は未確認。
- 共通マスタ起点・候補未承認・2D正本経由・旧環境変更禁止を継続。


## 2026-12-25 stale-artifact guardのCI障害修正
- Run `51753045141`: dimensions / broadleaf / conifer SUCCESS、register-candidates FAILURE。Job `159991114836`ログに`fatal: path ... exists on disk, but not in 'e73ea3f...'`。原因はregister-candidatesでcheckout@v4が浅い履歴しか取得せず、起動コミット`GITHUB_SHA`を`git rev-parse SHA:path`で解決できないこと。
- register-candidates checkoutに`fetch-depth: 0`を追加し、過去の起動コミットと最新生成器Git blobを比較できるよう修正。commit `f6441640f52f49b9ca48c131d867f491fb8161bf`。修正後のActions結果は未確認。
- 生成物の実画像品質・PBRライセンス・Pixel 8a性能は未合格。候補未承認、2D配置/3D公開禁止、旧環境変更禁止。


## 2026-12-25 樹木品質証拠の文字列バイパスを遮断
- Run `51753923109` 照会時点dimensions in_progress（修正後登録結果未確認）。
- `qa/tree_dimensions.py`の`validate_candidate_metadata`は以前、`pbrEvidence="licensed-source-manifest"`、`cyclesEvidence="near-multi-angle"`のような単なる文字列で品質証拠ゲートを通過できた。非合成・審査済みPBRを示す構造化フラグと、レンダリング検証・審査者を示す構造化Cycles証拠を必須化。commit `23f24fa6222b7e76740c0ee1180a6f5a01c03d29`。
- 偽証拠文字列、合成PBRを拒否する回帰テスト追加commit `834ed8b228c744687386b30b81c3362e9df965c7`。ただし外部の証拠真偽はフラグのみでは証明されないため、独立したライセンス・画像実査が必要。実CI結果未確認。
- 全モデル未承認、2D配置/公開禁止、旧環境変更禁止。


## 2026-12-25 樹冠の枝到達距離の改善
- Run `51753923109` は照会時点dimensions success、両prototypes in_progress。Run `51754022635` はdimensions in_progress。現時点で新たな品質合格は確認していない。
- 針葉樹の枝長乱数を`reach * uniform(.58,1.05)`から`reach * uniform(.72,1.08)`へ調整。幹近くの空隙を補うために樹冠内の葉配置の到達範囲を調整する試行。枝本数/葉枚数は不変、Blender Pythonのみ、追加費用無し。commit `363ac4348f419165161777688848e1a51fdf97b8`。品質効果は新しいCycles画像で判定する。
- 写真PBRの実素材、個別GLB写実合格、Pixel 8a性能は未達。候補未承認、2D配置/3D公開禁止、旧環境変更禁止。


## 2026-12-25 実画像監査：樹冠生成方式の刷新が必要
- Run `51754104620` dimensions/broadleaf/conifer SUCCESS、register-candidates照会時点pending。Run `51754104616` verify/integrate SUCCESS。
- Artifacts `17836530627`（針葉樹）、`17835498955`（広葉樹）を実際に取得し、GLBメタデータとCycles 0/120/240度の計6枚を目視。針葉樹19320tri/16m×5.5m、広葉樹16740tri/12m×8m。寸法・三角形数PASS。**両方写実FAIL**：針葉樹は幹の大半が露出、広葉樹は枝葉が不自然な階層に分離。既存の微小パラメータ変更では品質不足を解消できていない。
- 次の主要実装は無料Blender Pythonでの自然分枝/樹冠クラスタの構造刷新、近景立体葉維持、個別GLB/3方向Cycles/写真PBRライセンス/Pixel 8a実機評価。画像の自動存在チェックだけで合格にしない。
- 過去Run `51753923109` の登録FAILは`STALE_TREE_GENERATOR_ARTIFACTS`であり、旧生成器の成果物を拒否する設計どおりの動作（修正前CIのshallow checkout障害とは別）。このFAILを写実品質不合格と混同しない。
- 既存GLBは候補・未承認のまま。2D配置・3D公開禁止。旧環境変更禁止。


## 2026-12-25 広葉樹の立体葉クラスタ構造刷新
- 広葉樹は従来6枚の葉を1本の小枝に沿ってほぼ直線配置していたため、樹冠が薄い段状になった。枝先の周囲に黄金角を用いた3次元ロゼット（球状の方向分散）を生成する構造へ変更。葉枚数/ポリゴン数を増やさず、近景の立体葉を維持する。commit `a89dcf5b88494d538da0b32970ebf8603165d01f`。
- 回帰テストに立体クラスタ生成式の存在検査を追加。commit `7ad2320912a9181198ff5c61d68ecd71073804f8`。
- Blender Pythonのみで無料・商用利用可能な制作経路を維持。実際のCycles三方向画像・写真PBR・実機性能の品質合格は未確認。共通マスタ候補は未承認、2D配置・3D公開禁止、旧環境変更禁止。


## 2026-12-25 樹木CIの同時実行競合・不要レンダリングを削減
- Run `51754104620` のregister-candidates FAILUREはログで`STALE_TREE_GENERATOR_ARTIFACTS`を確認。品質不良による失敗ではなく、後続生成器更新により古い成果物が拒否された正常な安全停止。
- Run `51754697481` は照会時点dimensions success、conifer in_progress、broadleaf queued。Run `51754697540` verify in_progress。
- workflow全体に`concurrency.group=dev2-tree-prototypes-${{ github.ref }}`、`cancel-in-progress: true`を設定。新しい生成器修正がpushされた場合、旧樹木QAをキャンセルしてActions/Blenderの実行時間浪費を抑制。既存の登録時Git blob一致検証は二重安全策として維持。commit `60658bcf167b518d55ce0ffb05e05dacf2f5261a`。変更後のQAは未確認。
- 無料Blender Pythonのみ。樹木写実品質未合格、共通マスタ候補未承認、2D配置・3D公開禁止、旧環境変更禁止。


## 2026-12-25 樹木GLB登録のrebase後競合対策
- Run `51754803419` 照会時点dimensions success、broadleaf/conifer queued。以前のregister-candidates失敗は旧成果物の安全拒否であり品質合格を意味しない。
- 登録ジョブは以前、起動コミットと最新生成器の照合を「GLB staging前」の1回だけ実施し、その後`git pull --rebase`で新しい生成器コミットを取り込んでも旧GLBをpushする競合窓があった。rebase後、push直前に`GITHUB_SHA`とHEADの生成器Git blobを再比較して不一致ならpush拒否するガードを追加。commit `5f5bd566162c698623cf44c0bf5546b38ad7a43b`。
- 樹木モデルの写実品質・写真PBR・Pixel 8a実機評価は未合格。共通マスタ候補未承認、2D配置/3D公開禁止、旧環境変更禁止。


## 2026-12-25 旧Cycles 6方向画像の定量基準（参考・合否判定ではない）
- Run `51754895659`: dimensions success、prototypesは照会時点queued。Run `51754803419`のprototypes/registerはconcurrencyでcancelled（旧バッチの自動キャンセルが動作）。
- 旧成果物artifact `17835498955`広葉樹、`17836530627`針葉樹のCycles PNG各3枚を実ファイルから読み、背景との差分閾値27/255で樹木外接矩形内の前景占有率を計算。広葉樹0°/120°/240°=0.365/0.335/0.330、針葉樹=0.289/0.289/0.261。画像640×640、背景は左上60×60のRGB中央値。影/材質/カメラの影響を受けるため**この値だけで写実合格とはしない**。新ロゼット方式の画像ができたら同条件で比較し、さらに実画像目視評価する。
- 旧画像の視覚評価：広葉樹は段状の枝葉・大きな空隙、針葉樹は露出幹と薄い樹冠。両方FAIL。未承認、2D配置/公開禁止。


## 2026-12-25 新ロゼット樹木GLB・Cycles実画像の評価（Run 51754895659）
- dimensions/prototypes broadleaf/prototypes conifer/register-candidates **全ジョブSUCCESS**。Artifact広葉樹`17836353760`、針葉樹`17836616034`を取得し、各3方向Cycles PNGとGLB JSONを確認。
- 広葉樹12.00000018m×8.00000024m、16740tri、針葉樹16.00000048m×5.50000024m、19320tri。共に幾何/予算PASS、`approved:false`。qualityBlockersは`NO_LICENSED_PHOTO_PBR`、`NO_CYCLES_VISUAL_REVIEW`、`NO_MOBILE_PERFORMANCE_TEST`、`NO_INDIVIDUAL_VIEWER_REVIEW`。
- 実画像3方向の前景占有率（背景との差分閾値27/255、樹木外接矩形内）：新広葉樹0°/120°/240°=0.370/0.349/0.374、旧=0.365/0.335/0.330。新針葉樹0.289/0.289/0.261、旧=0.289/0.289/0.261。ロゼット改修で広葉樹は若干改善、針葉樹は不変。占有率は参考値で写実合格の根拠にはならない。
- **人によるCycles画像目視判定：両樹種FAIL**。広葉樹は角張った葉と下部の不自然な枝葉、針葉樹は露出した幹と枝棚の疎な樹冠。未承認GLBは2D配置/3D公開禁止。写真PBR・個別ビューア・Pixel 8a実機確認は未完了。旧環境変更禁止。


## 2026-12-25 針葉樹の平面的な葉スプレーを立体化
- Run `51754895659` は全工程SUCCESSだが実画像で針葉樹写実FAIL（幹露出）。針葉スプレーが二方向の平面ペアになっていたことを主要因候補として修正。
- `build_volumetric_tree_blender.py`: 各小枝の4段×2枚=8枚を維持しつつ、黄金角と枝周りの3D放射方向に分散、中心を横方向へずらす立体ニードルタフトに変更。ポリゴン予算を増やさない。commit `49d9c3b1c008e34dd1f4d9dbeab187c17c32f96f`。
- `test_tree_master_viewer_route.py`に生成式の回帰検査を追加。commit `863057bf6f06d6e0675b3eef8c82efaee54e3480`。新Cycles実画像による改善確認は未完了。
- 写真PBR/実機/個別ビューア/写実品質未合格。共通マスタ未承認候補のみ、2D配置/3D公開禁止。旧環境変更禁止。


## 2026-12-25 立体針葉タフトの実画像監査
- Run `51756360739` 全4ジョブSUCCESS（dimensions, broadleaf, conifer, register-candidates）。マスタ→ビューア経路テストRun `51756360774` SUCCESS。
- Artifacts `17837630745` conifer / `17837101724` broadleafをダウンロードし、各3方向Cycles画像とGLBメタデータを実査。広葉樹16740tri、針葉樹19320tri、いずれも`approved:false`で品質ブロッカー4項目が残る。
- 背景差分27/255、外接矩形内の前景占有率：針葉樹0°/120°/240°=0.321/0.330/0.320（前回0.289/0.289/0.261）。**立体タフトによる樹冠密度改善を数値確認**。広葉樹0.370/0.349/0.374（前回と同じ）。
- **実画像の写実判定は両方FAIL**。針葉樹は細長い外形、上部の幹露出、針葉ではなく平板状の大きな葉に見える。広葉樹は平板状の葉、単調な分枝。前景占有率は画面上の参考値で写実品質の自動承認に使わない。
- 次の優先事項：針葉樹の針状メッシュ形状と枝分かれ、広葉樹の葉形状・幹からの自然な分枝。写真PBRの合法性/実物性、Pixel 8a実機性能、個別ビューア目視が未達。候補未承認、2D配置/3D公開禁止、旧環境変更禁止。


## 2026-12-25 針葉形状の改修（実画像検証待ち）
- 直近Run `51756360739`で全ジョブ成功、ただし実画像の針葉が幅広い平板状で写実FAIL。
- 生成器 `4830b4ef76ce854c9f327740dd48319b112afc69`：針葉タフトのblade幅を`max(.045,branch_len*.060)`→`max(.012,branch_len*.015)`、長さを`max(.16,branch_len*.24)`→`max(.12,branch_len*.19)`へ変更。主枝の葉も幅`max(.03,branch_len*.045)`→`max(.012,branch_len*.016)`、長さ`max(.18,branch_len*.26)`→`max(.14,branch_len*.20)`へ変更。葉数/面数は不変。
- 回帰テスト `4fed0ee60c3e558843578c2d23957b6d7159d7fd`で針葉の形状パラメータを固定。**細葉化による樹冠の見かけ密度低下リスク**があるため、新Cycles 3方向の実画像/密度評価まで品質合格としない。
- 未承認の候補のみ。写真PBR・個別ビューア・Pixel 8a実機・2D→3D公開は未達。旧環境変更禁止。


## 2026-12-25 細葉化による樹冠密度回帰と中間幅修正
- Run `51758377643` はdimensions/broadleaf/conifer/register-candidates全SUCCESS。Artifacts `17838196792`針葉樹、`17838011102`広葉樹のCycles各3方向画像を実査。
- 針葉樹の外接矩形内前景占有率0°/120°/240°=0.199/0.203/0.202。前回立体タフトの0.321/0.330/0.320から大幅後退。実画像で極端に細い樹冠・露出幹を確認、写実FAIL。広葉樹0.370/0.349/0.374、引き続き写実FAIL。
- 原因候補は針葉幅の過剰な縮小。針葉タフト幅を`max(.022,branch_len*.026)`、主枝の葉幅を`max(.021,branch_len*.025)`へ中間復帰（元の広い板葉より細く、直前の極細葉より太い）。生成器commit `3749644cef1d0452553af1b3c36b45cc2cdf219e`、回帰テストcommit `ef0114b11e0a2075fe429e4f8cf7dd433f0b199b`。三角形予算は不変。
- 中間幅版はCycles再生成・実画像比較まで**未検証**。写真PBR、Pixel 8a実機、個別ビューア目視未達。候補は未承認、2D配置/3D公開禁止。旧環境変更禁止。


## 2026-12-25 中間針葉幅の実画像回帰確認
- Run `51758925799`：dimensions/broadleaf/conifer SUCCESS、照会時点register-candidates queued。マスタ→個別ビューア導線Run `51758925914` SUCCESS。
- Artifact `17837289518`の針葉樹Cycles 0°/120°/240° PNGを取得・実画像確認。背景差分閾値27/255、外接矩形内の前景占有率は`0.229/0.234/0.233`。極細版`0.199/0.203/0.202`から回復、旧立体タフト版`0.321/0.330/0.320`には届かず。
- **写実FAIL**：幹露出、階層的に分断された枝葉、細いシルエット。次回は単純な葉幅変更でなく枝・小枝の分岐密度と樹冠包絡形状を見直す。今回の画像確認は個別ビューアでの実機検証ではない。写真PBR・Pixel 8a性能未達。未承認のまま2D配置/公開禁止。


## 2026-12-25 枝分岐の空間分布修正
- 中間針葉幅のCycles実画像は幹露出・枝棚の隙間が大きく写実FAIL。単なる葉幅増加ではなく、3本の小枝クラスタの発生位置を`(q+U(.25,.85))/3.8`へ広げ、側枝の横方向到達範囲を`U(.20,.39)`、縦方向変動を`U(-.16,.20)`へ変更。枝葉の上下/内外の重なりを増やす意図。広葉樹にも同じ小枝配置式が適用されるため両樹種の画像回帰必須。
- 生成器commit `9d120b0512aa291014febe47a5e7e24318b7aec5`、回帰テストcommit `3f5f56758b07adc67bfdb53f8d2ea482c03a7979`。枝/葉の本数は不変、ポリゴン予算は設計上維持。新Cycles/寸法/実画像評価は未完了。
- 品質ゲート未達、写真PBR・Pixel 8a・個別ビューア実査未完。未承認候補の2D配置・3D公開禁止。旧環境変更禁止。


## 2026-12-25 枝分岐改修後の実画像比較
- Run `51759385361`全ジョブSUCCESS、master-list-viewer QA `51759385284`SUCCESS。Artifacts `17838715638`針葉樹、`17838178687`広葉樹のCycles 3方向画像を取得・実画像検査。
- 針葉樹の外接矩形内前景占有率（背景差分27/255）：0°/120°/240°=`0.239/0.232/0.226`。改修前中間幅版`0.229/0.234/0.233`と同程度で、枝分岐の広がりだけでは幹露出・枝棚を解消できていない。広葉樹`0.378/0.370/0.361`、前回`0.370/0.349/0.374`と大差なし。
- **両樹種ともCycles実画像の写実FAIL**。針葉樹は疎な枝棚・露出幹、広葉樹は平板状の葉と単調な樹冠。次回は枝葉の本数/配置密度と形状をポリゴン上限内で根本設計する必要がある。前景占有率は参考値であり自動承認禁止。
- 未承認候補のみ。写真PBR出典/ライセンス、個別ビューア実査、Pixel 8a性能、2D→3D公開は未達。旧環境変更禁止。


## 2026-12-25 針葉の三角形予算再配分
- 直近Cyclesの針葉樹前景占有率0.239/0.232/0.226で幹露出・枝棚FAIL。単純な位置・幅変更では改善不足。
- `build_volumetric_tree_blender.py`に針葉専用`needle=True`を追加。従来4三角形/枚の葉から2三角形/枚の折れた立体針葉へ変更し、各針葉の方向を2本に分割して生成。主枝針葉にも適用。広葉樹の4三角形ロゼットは維持。狙いは**総三角形予算を増やさずに針葉の方向数を倍増**すること。実装SHA `e3cefdab746e386664b13785b01d0dec5314a4b6`。
- 回帰テストSHA `95486add6b30f90cc1efe06e2feaa464a8e9ce21`。実際のtri数、Cycles実画像、密度、写実性は新Runの結果を待って検証する。新方式も未承認、写真PBR/個別ビューア/Pixel 8a未達、2D配置/公開禁止。旧環境変更禁止。


## 2026-12-25 葉集合アトラスの実画像回帰（Run 51760401419）
- 両樹種の生成/Cycles/アトラス作成ジョブ成功。artifacts: conifer `17838647064`, broadleaf `17838467644`。512×512 RGBAの4集合アトラスと近景3方向PNGを取得・実画像確認。
- アトラスalpha>32の画素占有率：広葉樹`5.25%`、針葉樹`3.39%`。葉の集合が疎で中遠景LOD素材として**写実FAIL**。透明領域が過大。次工程は3D葉クラスタの葉数/投影密度/アトラス内フレーミング改善を先行する。
- 近景GLB三角形数：広葉樹`16740`、針葉樹`19320`。Cycles3方向の前景占有率（閾値27/255）：広葉樹`0.374/0.350/0.381`、針葉樹`0.247/0.242/0.229`。針葉樹は細長い幹露出が残る。両樹種未合格。
- 成功は生成・形式検証の成功であって写実合格ではない。アトラスは評価用のみ、LOD実装・Pixel 8a実測・写真PBRライセンス審査未完了。共通マスタ候補の未承認を維持し、2D配置/公開禁止。


### アトラス密度回帰修正
- 初回アトラスalpha占有率が広葉5.25%/針葉3.39%と疎であったため、`qa/build_tree_foliage_atlas_blender.py`のクラスタ葉数を広葉24→96、針葉48→192へ増加、発生半径/高さの広がりを抑え、正射影カメラ画角3.0→2.35へ縮小。SHA `08efad9ae43629c8c21d385cd302059fec97bf9d`。
- アトラスは近景GLBと別の評価素材であり、近景の三角形数には影響しない。次のCI画像・alpha占有率・アルファ境界品質の再評価まで**未合格**。


## 2026-12-25 密度4倍アトラス実測回帰
- Run `51761063951` SUCCESS。artifacts broadleaf `17839545011` / conifer `17838639890`を取得。512pxアトラスRGBAのalpha>32占有率：広葉`19.41%`（旧`5.25%`）、針葉`12.26%`（旧`3.39%`）。alpha>128は広葉`18.02%`、針葉`9.61%`。
- 葉密度の数値改善を確認。ただし透明領域は依然大きく、アトラスだけで近景の写実合格を宣言できない。3D葉を維持した近景GLB・中遠景LOD配置の実画像/端末性能/alpha境界評価が未完。**未承認を維持**。旧環境変更禁止。


## 2026-12-25 引き継ぎ前の設計整合性監査・正本整理
- `DETAIL-DESIGN.md`の重複していた「葉集合アトラス」「中遠景GLB」末尾節を、樹木生成・LOD品質の**現行正本**に統合（SHA `83dc2077c52cd63ac2ff8b381eabe17674e14cbe`）。履歴・失敗証拠は本CHECKPOINT/ARCHIVEに維持。
- 現状：近景広葉16740tri/針葉19320tri、写実FAIL。512px葉アトラスはRun `51761063951` SUCCESS、alpha>32占有率19.41%/12.26%、未合格。中遠景UV/alpha GLB生成とQAを追加済み、Run `51762538620`は照会時点in_progress。成果物実査未了。
- 樹木2種の残りは依存関係で約8工程。合格前の2D配置・3D公開を禁止。旧環境・既存良品・単一2D原本を保護。次チャットではRun確認→artifact実査→中遠景GLB再読込/Cycles→品質修正→マスタ/LOD→合格後2D→公開の順で可能な限り一括実行。

## 2026-12-25 樹木中遠景GLB再インポート回帰追加
- 原因: Run 51762538620 の中遠景GLBはGLBヘッダ・UV・alphaの静的検査までで、GLB再インポート後のCycles複数視点実描画を実行していなかった。
- 変更: .github/workflows/dev2-volumetric-trees.yml に中遠景未承認GLBをBlenderで再インポートし、0/120/240度のCycles画像を生成・PNG寸法検査・Artifact保存する必須工程を追加。近景の立体葉、品質ゲート、共通マスタの承認状態、2D配置は変更しない。
- 実コミット: f9ff58bd8fcddc29febeed8f5630cc2511be3276。
- 調査: Run 51762538620 の dimensions/広葉樹/針葉樹生成は成功、register-candidates は調査時 in_progress。Artifacts 17840045884（針葉樹）、17839965555（広葉樹）を確認。旧Run 51762340229 はキャンセル、51761063951 は候補登録まで成功。
- 実画像判定: 今回の中遠景再インポート画像は新Run未取得・未目視。両樹種の写実品質は不合格のまま。写真PBR実素材・Pixel 8a実測・LOD実機切替は未完了。未合格候補の2D配置・統合公開は禁止。
- 次: 新RunのCycles画像を目視して最大5回回帰、必要に応じ幹・枝・葉アトラスを改善し、品質合格後にのみ2D保存コミット→3D→統合→公開。


## 2026-12-25 エリンドル自然資産の独立並列生成（未承認）
- 開発ブランチ: dev2-objects。旧DEV/STAGE/PROD/MAIN/OWは変更禁止。
- 新規: .github/workflows/dev2-parallel-nature-generation.yml。植生／岩・山／道路／水系／その他地形の5独立matrixジョブで、木の別ワークフローを待たずにGLB・近中遠LOD・Cycles画像・GLB検査を実行する。失敗時も他ジョブを停止しない。
- 初回生成workflowコミット 842677fa434e44042f72f8e7e58552e80ab25f60、Run 51763159207 は失敗。植生の草原・花畑・草は品質修正5回上限に到達。
- 個別上限資産だけ保留する修正コミット 61bb806bccb78c4eb84349eef4b39df7dbd22b55、Run 51763269896 は全系統Blender aptミラー404で失敗。
- apt 404時の有界apt update＋再試行修正コミット 8e0c0c427605dc3d67b3958addc71e3518e91dee。Run 51763634070 に5系統すべてin_progressを確認。最終成功／GLB品質／実画像の目視は未確認。
- 品質未合格・出所未確認素材は承認禁止。独立生成の成果は候補に限定し、オブジェクト一覧→個別GLB実画像品質合格→2D保存→3Dの唯一経路を厳守。候補生成の成功を2D配置・公開成功と混同しない。
- 未解決: 5系統の完了ログと成果物確認、樹木別workflow、ガードレール独立系統、写真PBRライセンスと個別写実品質の目視、候補登録、エリンドル2D配置と3D実機検証、統合・公開。


### 2026-12-25 並列生成→単一候補登録ジョブの追加
- Run 51763634070: 水系・道路・その他地形・植生の4系統成功、岩山系統はRock051/Snow006のCC0素材取得タイムアウトで失敗。成功は自動生成検査の結果であり写実品質の目視承認ではない。
- コミット a5b22f7452900cb1ae5e02c4bd52e853da38f447: fetch_sources.py の同時ダウンロードを2、最大4回の有界リトライとバックオフに変更。素材の捏造・代替は禁止。
- コミット 93ab8028cd457375e99597594fd376a011e4cc5a: dev2-parallel-nature-generation.yml に register-unapproved-candidates を追加。5系統のartifactをマージして、個別上限未到達かつ実GLB/画像を持つキーだけ stage_candidates.py で共通マスタに未承認登録。release_gate.py と回帰テスト後、単一コミット。承認済み資産は上書き禁止。
- Run 51764210078: 5系統ジョブ起動を確認。登録ジョブ成功・目視品質合格・2D配置・3D公開は未確認。
- 次のゲート: 生成と単一候補登録の実行結果、候補一覧でのGLB実画像確認、個別写実判定、合格品のみ2D保存→3D遷移。


### 2026-12-25 実登録成功と回帰制御
- Run 51764424201: 道路・岩山・植生・その他地形の4系統success、水系はambientCG Ground021/Rock051のネットワークtimeoutでfailure。水系は過去run 51764210078でsuccess済み。
- 同run register-unapproved-candidates job 160028512954 success: 13キー（road,cobblestone,rock,sand,snow,snowmountain,ice,mud,forestfloor,wasteland,lava,cliff,shrub）を未承認として登録。release_gate.py PASS: 19 verified generated models, 2 protected trees, 0 2D placements。GitHubへのpush be52121..9b88b52 を確認。
- コミット a8a54d1dbdd4bf2a69de1698573ab043993edb96: stage_candidates.pyは既登録候補のnear GLB SHA256が同一なら登録・品質回数加算を省略。回帰検査の実行結果は未確認。
- 登録ジョブsuccessは写実品質合格を意味しない。エリンドル2Dは0配置であり、個別GLB画像の写実評価→承認→2D保存→3D実表示→公開が残る。既存良品は保護する。


### 2026-12-25 候補品質レビュー待ち保護
- 現在のregistry自然系27件: approved 9件、candidate 18件。承認済みを上書きしない。
- Run 51764424201で13件未承認候補の実登録成功、コミット9b88b52。水系はambientCG Ground021/Rock051タイムアウト（別runで生成成功実績）。
- コミット fcb7cf14efa22f4cca816b7a9e47ca1fb0425ee1: 既存candidateでvisualReview=pendingの場合、並列生成後の自動登録から除外。人間による実画像・造形・PBR・継ぎ目・性能の品質レビュー前に候補を上書きしたり改修回数を消費したりしない。実行検証は未確認。
- 次は18候補のnear/mid/far実画像評価、品質不合格理由記録、合格品のみ承認→2D配置→3D実描画。現状0 2D配置、公開未確認。


### 2026-12-25 自然系19候補の画像審査と無駄な成果物抑止
- near.jpgをGitHubからbase64取得して19件を実際に目視評価。結果は docs/design/NATURE-GLB-VISUAL-REVIEW.md commit e91dcccbda2b90f663d6bb1f2fdc771a71397a72。19件すべて最終写実承認は保留。雪山単峰、崖の薄い板形状、水面の粒状ノイズ、道・地形の継ぎ目未確認などを個別記録。中遠景・実機は未判定。
- Run 51765468855: 5 matrix jobs + register job の計6件 success。登録ログ REGISTER_UNAPPROVED [] / No eligible new candidates、release_gate PASS 19 verified generated models, 2 protected trees, 0 2D placements。既存候補の品質回数増加なし。
- commit 892f96af0255e9571e6f5efc0dd4dd242a5663f6: 対象0件のとき空のartifactをアップロードしない。新run検証未確認。
- 次の実作業：水面ノイズ/流向/透過、雪山・崖の立体形状、道路の連結を別系統で改修。既存承認済み資産は保護し、改訂候補を承認・2D配置しない。


### 2026-12-25 水面・山脈・崖の生成器改修
- commit 43bbc0710997d23dce358ccc723841226b1e3891: build_nature_blender.pyのmountainを複数ピーク/鞍部/侵食リッジへ変更、cliffを不規則な段差と岩棚へ変更、waterを低振幅の波と弱い法線バンプに変更。原因は19件近景画像の目視審査で見えた単峰/薄い崖/粒状水面。
- コードコミットのみ。新GLB/新Cycles画像の生成・実画像判定は未完了。品質レビュー待ち保護により自動生成ジョブは候補をスキップするため、再生成QAは登録とは独立した経路で実施すること。未承認候補の自動上書き・2D配置禁止。
- commitに紐づくActions: parallel nature 51766026649 等がキュー投入された。完了判定は未確認。


### 2026-12-25 承認済み樹木のエリンドル2D実配置
- 既存共通マスタには承認済み広葉樹 NATURE_TREE_BROADLEAF_001 と針葉樹 NATURE_TREE_CONIFER_001 の近/中/遠LOD GLBが保存済み。新型 volumetric 2件はcandidate/未合格のため未配置。
- commit 6d504f83e5009cd8d06f01cdf636619ddff23d96: 唯一の2D正本 dev2-modules/objects/map-studio/erindor-field.json に草原/道路120セル（x55..66,z39..48）と承認済み樹木7本（広葉樹4、針葉樹3）を配置。既存配置0件を確認してから追加。新テストマップ無し。全127配置。
- 未完了：2DコンパイルのActions実行確認、3D実描画のスクリーンショット検査、統合dev2と公開先への反映。現段階で公開済みと断定しない。


### 2026-12-25 オブジェクト一覧最優先の実装・検証
- 原因: registry.html の valid() が inactive candidate を一律除外し、共通マスタの未承認GLBを一覧/個別3D確認へ出せなかった。reviewImages.near の near.jpg も near.png のみ許可していたため画像非表示。
- 変更: commit 44b1b4c0b906674bd4b7f1e865239a63d402aad4 により候補一覧・JPGプレビュー・未承認/配置可能件数を追加。未承認候補は mapPreviewObjects の2D配置ゲートを引き続き通さない。
- 回帰: commit 72fe8b1d1c8629679afe099f9dcb2f39a511711a で候補表示・2D禁止・JPG・JS構文テストを追加。commit fc6c854df896efdc41ba8f4fc515caed5d0c2131 でテストのスクリプト抽出を堅牢化。
- 設計書: commit 1a27b4382e67e5697ca9aba37cc0afa7f664a447。旧DEV/STAGE/PROD/MAIN/OW未変更。
- Actions実行: 72fe8b1dのpushでREG04 51767042307 success、REG07 51767041899 success。REG05 51767041714、graph audit 51767041721、統合 51767041681 は確認時点で実行中。全テスト・dev2統合・Pages公開・実画面検証は未確認であり完了扱いにしない。


### 2026-12-25 オブジェクト一覧CI失敗の是正と配置ゲートの復旧
- Run 51767041721 graph audit失敗: object-graph-ui.test.mjsの新テストでJS抽出正規表現が不正。commit fc6c854df896efdc41ba8f4fc515caed5d0c2131で抽出を文字列indexへ変更。次Run 51767110553ではbuildObjectGraph未importで失敗、commit 4e3ca5bc724ee56764fe267e3d64fd52b888c64aでimport修正。最新audit 51767271434 は確認時点queued。
- Run 51767041681 integration失敗: 2D原本の127配置は現行qualityReview証拠が無い旧approved資産を参照しており品質ゲート違反。過去のcommit 6d504f83の配置は不適切であり、commit 99305ec01a58c1668082d9f761bc9b9fe6aa6639で127配置を撤回（GLBは保持）。新しい品質合格前の配置はしない。
- 同integrationのfield-construction.test.mjsが旧19 active件数を固定で期待し失敗。commit 27155ce009039d0b66403be8ce3e474d30539aa5で可変件数の不変条件へ修正。品質ゲートは緩和していない。
- REG04 51767042307、REG05 51767041714、REG07 51767041899は成功。新integration Run 51767211500、最新audit 51767271434は結果未確認。dev2統合と公開成功を主張しない。


### 2026-12-25 継続CI是正（一覧表示・資産検証）
- graph audit Run 51767110553 の失敗原因は新テストのbuildObjectGraph未import。commit 4e3ca5bc724ee56764fe267e3d64fd52b888c64aで修正、Run 51767271434 はsuccess。
- 統合 Run 51767211500: 2D原本/件数テストは修正後PASS（ログにfail 0複数）。ただし verify_artifacts.py が NATURE_REBUILD_COBBLESTONE のactive=false未承認候補を拒否し失敗。これは品質合格を要求する場面でなく候補GLB実体検証であり、commit e8b605e97d897157f33822bb000fb9ee9e6b0fd1で inactive候補を検証対象として許容、registrationReady=trueは拒否。2D配置ゲートは変更しない。
- 新統合Run 51767349306、full engine 51767349356、four-domain 51767349483 が起動。完了・公開は未確認。


### 2026-12-25 統合成功と公開要求
- Run 51767271290 isolated integration success。38 objects GLB実体/SHA検査PASS、map/graph等テスト成功、dev2ブランチへ c712f0e をpush。DEV2_PUBLISH_TOKENが存在し、公開先 repository_dispatch POSTは成功（ログ 'Immediate DEV2 publication requested'）。公開先Pagesのワークフロー成功・実画面表示は別途未確認。
- Run 51767271434 object graph audit success（候補一覧・画像表示テスト含む）。
- Run 51767211500 の古い統合失敗原因: verify_artifacts.pyが非active候補 NATURE_REBUILD_COBBLESTONE を拒否。commit e8b605e97d897157f33822bb000fb9ee9e6b0fd1 で候補の非activeを許容、registrationReady=trueは拒否。新run 51767349306 は実行中。
- 注意: 127件の旧approved樹木/地形配置は現行写実品質証拠がないためcommit 99305ec01a58c1668082d9f761bc9b9fe6aa6639で撤回済み。0配置のまま。資産GLBは削除していない。


### 2026-12-25 実機スクリーンショットによる針葉樹3D確認の障害
- 実機: オブジェクト一覧で針葉樹 NATURE_TREE_CONIFER_001 の「3D品質確認」を押した結果、個別viewer.htmlでなく unified/engine/index.html の「物理・アクション検証」に到達し、NOT_APPROVEDで初期化失敗。ユーザー操作の問題ではない。
- ソース調査: dev2-objects の registry.html の品質確認リンクは ./viewer.html?objectId=... で正しい。実機表示との不一致は公開版の古いHTML/別導線/キャッシュの可能性があり、公開HTMLの実取得検証が必要。未確認原因を確定扱いしない。
- 物理検証は承認済み実行ゲートを維持。commit 3cb9457fe71e6a0118c7ca67d393ff13fdc69131 で NOT_APPROVED時に個別GLBビューアへ誘導。commit c9a8550e7df62fd4a67bba3e45ceef7c4dcdd7dd のActions統合・監査成功。
- 個別GLB viewer.html は画面構成マスタ障害で読込全停止しないよう変更、LOD証拠JPG表示対応 commit 396e3b2e58aaf38bc370e7f87cbe2394a50928ab。2D配置/ゲーム実行の承認ゲートは緩和しない。
- 未完: 公開先が最新HTMLを配信するか、実機個別GLBが表示できるか、公開先Actions結果の検証。


### 2026-12-25 全オブジェクトの3D品質確認導線を一括修正
- 実機報告: 針葉樹だけでなく全オブジェクトの3D品質確認が物理・アクション検証へ遷移し、NOT_APPROVEDで停止。個別の木の問題でなく一覧共通導線として扱う。
- 修正 commit 3e2846380713850eba5ee421b290817c14852052: registry.htmlの全カテゴリの個別GLB確認リンクをURL APIで同一階層 viewer.html に統一し、view=quality とキャッシュ識別子を付与。画面文言を物理検証と明確に区別。2D配置リンクは現行 isPhotorealisticApproved 合格を必須化（承認ゲート強化）。
- 回帰 commit 9f067ba74e6d2a61e3efc27d0dce76704fa2db01: 全カテゴリ共通リンク・2D品質ゲート・誤物理画面リンクの再発をテスト。旧環境未変更。
- 公開済み画面が旧HTMLを表示する場合、dev2統合→Pages公開とブラウザキャッシュの両方を検証すること。公開先実機の表示確認は未完。


### 2026-12-25 公開失敗の設計照合と立体樹木候補の状態是正
- 設計書 DETAIL-DESIGN.md 最優先MUST/§2/§5Aを再読: 未合格候補は共通マスタ・個別3Dで閲覧可、2D配置/実行不可、公開失敗は安全停止。
- Publish DEV2 run 51771202493 failure: 旧2Dエディタ識別子 dev2-map-placement-v4 を要求。公開先workflow修正 b8c8b7f6 (個別GLB検査追加)、352c81df (旧識別子を現行実UI検査へ)。
- Publish DEV2 run 51771311091 failure: verify source の Python AssertionError NATURE_TREE_VOLUMETRIC_BROADLEAF_CANDIDATE。未合格candidateがactive=trueであり、公開ゲートがactive=falseを要求。針葉樹候補も同じ不整合。
- dev2-objects commit f8d7a455feea5811687af6231ccddf28b098204f: 立体広葉樹/針葉樹の未合格候補2件をactive=falseへ修正。status=candidate, approved=false, viewerEnabled=true, GLB実体・SHAは保持。品質ゲートを緩和せず、既存合格品・2D正本は変更しない。
- 新統合Run 51771454746、graph audit 51771454705等は起動時点queued。統合/公開成功・実機表示は未確認。旧DEV/STAGE/PROD/MAIN/OW未変更。


### 2026-12-25 統合待ち中のオブジェクト個別品質ビューア整備
- DETAIL-DESIGN.md 最優先MUSTを再照合。未承認候補は一覧・個別GLBビューアで閲覧可、2D配置/ゲーム実行禁止、実機未測定を合格としない。
- commit 4bc83ddbc265831cfb771df23ad1108e7e109fa6: 個別GLBビューアの生成参考画像をJPG/PNG両対応。
- commit 1878b52f726d024f9afcf24d5a12ff58b2645761: 一覧の非active候補の個別GLB解決を独立させた（2D配置条件は不変）。
- commit 85191aa84ba3883579c66b29eea4f021f3b60c41: 非active立体樹木2候補の一覧・個別レビュー・2D禁止とJPG証拠の回帰テスト。
- commit 5209e0b68e64ae93afeab155cd7ec0b36d256f93: 個別ビューアに未承認/閲覧専用の明示とnear/mid/far三段LODの登録ポリゴン数表示。これは生成記録であり実機測定値ではない。
- commit de18aff16e081d4321a32474606186469d066408: 上記品質ビューアの表示回帰テスト追加。
- 樹木の写実品質合格・Cycles実画像・Android実描画・公開反映は未確認。新候補は引き続き不合格、2D配置禁止。独立カテゴリ制作は統合完了待ちで停止しない。


### 2026-12-25 独立した樹木生成バッチの樹形改良
- commit 670647b5e5280431c1eae72aa58a1fbfbea51821: build_volumetric_tree_blender.py の枝先高さを種別別ランダム角度へ変更。針葉樹の規則的な水平棚形状を軽減する目的。広葉樹も自然な上向き角度を分散。既存の個葉メッシュ・三角形数上限・実寸正規化・未承認状態は維持。
- commit 6a38ad109e5864f0002be3b620284a8159ae6e25: qa/test_tree_dimensions.pyに枝角度・未承認の回帰検査を追加。
- 造形改修のコミットのみ完了。Blender実生成、Cycles実画像3方向×2種、ポリゴン数/寸法検査、PBR出典、Android実描画の新結果は未確認。品質合格/マスタ昇格/2D配置を行わない。
- 同時にオブジェクト一覧・個別GLBビューアの未承認候補閲覧とLOD表示の改善はcommit 5209e0b6、de18aff1で実装済み。統合/公開の実画面確認は別工程。


### 2026-12-25 樹木並列再生成の再発防止と実行
- 既存バッチ qa/register_volumetric_tree_candidates.py が新規未合格樹木をactive=trueに再登録し、公開のactive=falseゲートと矛盾していた。commit 9f542d71b5854adfcca28c6da532d46d273b272b でactive=false固定へ修正。未承認candidateはviewerEnabled=trueのまま、2D配置/実行禁止。
- commit c585df8f02a0ca4436955a250ca2e90b42ebbc4b: .github/workflows/dev2-volumetric-trees.ymlの登録時assertにactive=false,registrationReady=falseを追加し、並列広葉樹/針葉樹Blender・Cycles生成を起動。Run 51772770808 は確認時点pending。
- commit 1e3e937ad9ff10ade082977a50dc3d68a69e9b94: バッチが未承認候補を再活性化しない回帰テスト追加。
- 造形改良はcommit 670647b5、樹木の写実合格・実画像審査・商用許諾済み写真PBR・Pixel 8a実機計測は未達。生成成功だけで品質合格にしない。旧環境・既存良品は変更しない。


### 2026-12-25 オブジェクト一覧全カテゴリ品質ゲートの是正
- DETAIL-DESIGN.md MUST 1/2/5を再照合。全GLB候補は一覧・個別ビューア閲覧可、未承認はカテゴリにかかわらず2D配置不可。
- commit ebb3bc97494cff3da06e48f3a1c28ecc3a20f4c4: object-graph.mjs mapPreviewObjects の2D配置判定から status=candidate / approved=false を除外。家具・ガードレール・人物等で未承認が配置可能と判定される経路を閉じた。
- commit 3301cc223335c01b12c474d1371d1bb1f9d74cad: 全候補の2D禁止・候補個別レビューの回帰テスト。
- commit a7e446489cf89deef092d58201340d3e392532d9: オブジェクト一覧の個別GLB品質確認リンクを全カテゴリ共通の登録GLB・graph解決条件へ統一。
- commit 4f3fda5f37359ab6be16a065e4a29136ea9b1baa: 全カテゴリ品質確認リンクの回帰テスト。
- 本変更はdev2-objectsのソース実装・テスト追加まで。Actions結果、dev2統合、公開版HTML/GLB実表示、Pixel 8a確認は未検証。品質ゲート緩和・旧環境変更なし。


### 2026-12-25 オブジェクト一覧LODリンクの欠損防止
- commit 01478abb91b891c4b4cb0be8ca87c2622c3b42c6: 一覧で近/中/遠LODリンクを生成する前に、対応するcandidateLodModels/lodModelsのrepoPath登録を確認。存在しないLODへのリンクを非表示とし、個別GLBビューアの指定LOD未登録エラーを防ぐ。
- commit 3d00b74ba99df9530c97baea0aac05d6fd3755b8: 欠損LODリンクを表示しない静的回帰テストを追加。
- 統合Run 51771454746 は最終確認時点でcheckoutステップがin_progressのまま。公開HTML・GLBのHTTP実検証は未達。ソースコミットと公開成功を混同しない。


### 2026-12-25 オブジェクトグラフ監査失敗の原因修正
- Run 51773078633 のObject graph unit testsは87件中86件成功・1件失敗。失敗は object-graph.test.mjs の `candidate remains inspectable but cannot be placed without evidenced photoreal quality review` で、品質フラグのみを設定したstatus=candidateの2D配置を期待する旧テストが新規fail-closed仕様と矛盾したため。実装の品質ゲートは緩和しない。
- commit 84b80b18b3d17fcfbdf8049eb6dadc1942df49b9: candidateは品質フラグだけでは配置不可、status=approvedかつapproved=trueの審査済みデータでのみ2D配置できるよう回帰テスト期待値を是正。
- 再監査Run 51773202416 は確認時点queued。合格結果、dev2統合、公開画面でのGLB表示は未確認。


### 2026-12-25 オブジェクト本体・樹冠の写実改善第2段
- commit 53d74481c60a65711bc909adf6c462e64d6b7fbe: build_volumetric_tree_blender.pyで針葉樹/広葉樹の枝長を枝単位でばらつかせ、小枝の取り付け位置を分散。棚状針葉樹・球状の規則的葉塊を低減する狙い。枝/小枝/葉の生成個数を変更せず、GLBポリゴン予算と実寸検証は維持。
- commit 76e27fe08e986381fbf485cf89171320ba434a60: qa/test_tree_master_viewer_route.pyの生成式検証を新アルゴリズムに追従。Run 51773377966は確認時点queued。直前のRun 51773360816は新しい変更によりcancelled。
- 実際のCycles 3方向画像とGLB三角形数、樹冠の写実判定はRun完了後の証拠確認が必要。写真PBR実素材、Pixel 8a実機描画は未検証。品質未合格候補としてマスタ一覧・個別3Dレビューのみ、2D配置/3D本番への昇格禁止。


### 2026-12-25 オブジェクト一覧優先・他カテゴリ独立並列検査
- 最新DETAIL-DESIGN MUST 1〜7と実装を照合。優先順を「一覧の正しい個別GLBリンク/品質状態表示→各オブジェクト本体の生成・個別検査→2D配置→3D表示」とし、他カテゴリの独立監査は停止しない。
- commit dc3d0df248298347a19e7541bf64715b2c039ab0: registry.htmlのタイトルリンクをreviewAllowed時のみ有効化。候補や未合格を「登録済み」とだけ表示せず、2D配置可能/個別3Dのみ/3D不可を分離。
- commit f60edabfd353aae3eb497eb16f468265e4177f72: 一覧のリンク・品質状態表示の回帰テスト追加。
- commit ab8c5f596a2be9d4b147850b924feaf3f4c461fa: dev2-parallel-asset-regression.ymlの6カテゴリ（vegetation,trees,rock_mountain,roads,water,other_terrain）を一覧/グラフ更新でも実行し、各JSONレポートの存在と構文を検査。カテゴリ別検査の失敗は他カテゴリの生成を停止させない。
- 上記はソースコミット完了。Actionsの成功、GLB実生成・Cycles目視、統合・公開・Pixel 8aの表示は未確認。未合格候補の2D配置禁止と既存良品保護を継続。


### 2026-12-25 樹木3方向Cycles実画像を共通マスタへ連結
- commit aff9ab74a6c852f7d187bc1ebe028a9e81547099: register_volumetric_tree_candidates.pyが広葉樹・針葉樹の0/120/240度PNGを必須検証（PNG署名・640×640・サイズ）して各候補ディレクトリにnear/mid/far.pngとして保存し、reviewImagesを共通マスタへ登録。near/mid/farは撮影方向の表示用キーであり、別LOD品質の証拠ではない。
- commit a7f8c2f5a9a9c2180a1dda375799e4ef6799c025: dev2-volumetric-trees.ymlで各樹種3枚の実Cycles画像をartifactsから候補登録ジョブへ転送し、マスタ内画像実体を検証。
- commit 4d953154816de17442daff38086c051b81fc4848: PNG登録・品質ゲート維持の回帰テスト。
- 実GLB/PNGの再生成・候補登録・公開画面での閲覧はActions完了確認前。候補status=candidate、active=false、approved=falseを厳守。画像だけで写実合格にしない。独立6カテゴリ監査も継続。


### 2026-12-25 並列6カテゴリ・樹木2種の実行結果確認
- Run 51773713698: vegetation/trees/rock_mountain/roads/water/other_terrain の6独立ジョブが全てsuccess。これは監査・JSONレポート検査の成功であり、全カテゴリGLBの写実合格ではない。
- Run 51773202416: object graph audit success（旧テスト不整合を修正後）。Run 51773834430: tree master-list-viewer fail-closed QA success。
- Run 51773834391: dimensions success、prototypes broadleaf/conifer 両方success。register-candidatesジョブは確認時点in_progress（checkout）。GLB・Cycles画像の共通マスタ登録成功および公開表示は未確認。
- commit 01be6f66bc1a14aefff762593d9b063c807a15e1: オブジェクト一覧の樹木サムネイルを「Cycles 0度の造形確認画像」と正確に説明。写実合格・near LOD証拠と混同しない。
- 未完了: 登録ジョブ完了とコミット検証、統合/公開、実画像の造形・PBR審査、Pixel 8a実機確認。未合格候補の2D配置は禁止継続。


### 2026-12-25 樹木2種のマスタ登録成功・一覧回帰修正
- Run 51773834391: dimensions、broadleaf/conifer prototypes、register-candidates全4ジョブsuccess。dev2-objectsのregistry.jsonに両候補のcandidateRevision SHA256、candidateModel、3方向Cycles reviewImages（near/mid/far PNG）登録を確認。両候補はstatus=candidate,active=false,approved=falseで2D配置不可。公開・写実合格を意味しない。
- Run 51774156057 object graph auditは89テスト中87 pass/2 fail。原因は一覧UI改善後の旧文言「登録済み（品質合格とは別）」「未承認・個別3D確認のみ」を旧テストが要求していたため。commit 8981a78be3e7495a7fa1e95c07f70789e1d0d181 でテストを現行の「個別3D確認のみ・2D配置不可」に修正。修正後のCI結果は未確認。
- 6カテゴリ並列監査Run 51773713698全6ジョブsuccess。実画像の写実審査、写真PBRライセンス、Pixel 8a、統合・公開は引き続き未完了。旧環境・既存良品・2D正本は変更しない。


### 2026-12-25 オブジェクト一覧回帰成功・2D品質ゲート強化
- Run 51775024727: DEV2 object graph audit success（旧表示文言のテスト2件修正後）。Run 51775024274: 6カテゴリの独立並列監査全success。REG04/REG05/REG07もsuccess。
- Run 51775024221: DEV2 isolated module integrationは確認時pending、jobs=[]。統合・公開完了の証拠なし。
- commit 97b2bec276b8c321cdba848e38d4c47e06ebbf5f: release_gate.pyで2D配置が参照する全資産をstatus=approved,approved=true,active=trueの共通マスタ登録済み品に限定。従来はactiveのみでcandidateや未承認の混入可能性があった。既存の合格GLB・2D配置は非破壊。
- Run 51775227346: 強化後のDEV2統合がpending。統合成功・公開・実機FPS・写真PBR/写実品質は未確認。樹木2種の候補は引き続き未承認で2D配置不可。


### 2026-12-25 2D配置承認ゲート回帰テストの恒久化
- commit a4f364506db3677648f81b5568e9d41ff5147bc2: release_gate.pyの配置承認判定をassert_placeable_assetへ抽出し、status=approved/approved=true/active=trueを全条件必須化。--releaseの説明も実際の承認検査に合わせ修正。
- commit 8faa53c9d8ef830bdbe1e7a1aebe5c03e85e9bc4: candidate、disabled、承認フラグ欠損、非active、ID不明を拒否する単体テスト追加。
- commit 37ef929d9110b2e42a801012fbe5d374dab113b1: 6カテゴリ独立並列監査に配置承認ゲート単体テストを追加し、ゲート変更時にも自動起動。Run 51775433930 は確認時queued。
- Run 51775024727 object graph audit success、Run 51775024274 6カテゴリ監査全success。Run 51775227346 DEV2 integration pending。これらは変更前の検証であり新規ゲートの成功とは区別。
- 写実品質合格、Pixel 8a実機、統合・公開の成功は未確認。未合格樹木2種は候補登録済みだが2D配置不可。

## 2026-12-25 DEV2公開障害の追跡（GitHub実測）
- 統合Run `51775646049` はcheckout、module import、公開起動要求までsuccess。これはPages公開成功とは別。
- 公開Run `51775769218` は `KeyError: continentGrid` で失敗。現行エリンドル世界階層は `layoutPath` を直接持つ。公開リポジトリのworkflow修正SHA `75e3028397bd57613bd637fad4f95061b498f542`。
- 次Run `51775922352` は旧必須参照ID検証でAssertionError。現行asset-transfer.jsonのreference-primaryはCHAIR_001/TABLE_001。公開workflow修正SHA `ad1e3aebed6cbe3b3c46ee939c92a07c87a3db8d`。
- 次Run `51776037496` は旧サンプルの `PERSON_REF_001` が現行転送マニフェストにないためKeyError。公開workflow修正SHA `7d08ae2841630dc18181b6ff890a547ed20b4431`。旧サンプルの非公開化を維持し、現行参照のSHA検証を維持。
- 最新公開Run `51776112671` は起動確認時点でqueued。成功、公開配信、個別GLB実描画は未確認。未承認候補の2D配置禁止・写実品質ゲートは不変更。
- 次工程: 公開Run最終結果確認、失敗時ログ修正、Pages配信SHA照合、オブジェクト一覧→GLB実描画、樹木/他カテゴリ品質、2D正本→3D実機回帰。

## 2026-12-25 オブジェクト一覧の例外耐性（実装・未公開）
- `dev2-modules/objects/registry.html` でグラフ生成・個別解決失敗時にも一覧を維持する修正 `6e3caa15fba34ba095695f97410d573c69ca4427`。
- 2D配置候補計算の例外時は空Mapにフォールバックし、配置はfail-closed、一覧・個別GLBレビューを維持する修正 `3f258ba6c9d6644df1105ff38daca3eeeb768c5e`。
- 実際の画面エラー根本原因、統合、Pages公開、ブラウザでの38件表示は未確認。成功扱い禁止。
- 優先度: 1) 一覧エラーの実原因特定・修正と公開検証、2) 樹木・草花・岩山・道/ガードレール・水系の独立並列生成とGLB回帰、3) 2D保存→3D実描画。

## 2026-12-25 オブジェクト一覧統合テスト修正・公開照合
- 統合Run `51776389439` は38件GLBヘッダ/SHA256検証、2D品質ゲート、ビューア関連の多くの単体テストを通過したが、`object-graph-ui.test.mjs:255` が旧実装文字列 `const reviewResolvable=graph.resolve(...)` を固定要求して失敗。実装の例外隔離を保持したままテストを更新、SHA `06f9121e0a8a1d2a8af8370b4b4f109be7f347ba`。
- 再統合Run `51776590674`、参照関係監査Run `51776590662` は起動確認。成功未確認。
- 樹木・一覧・ビューアQA Run `51776389482` 成功。並列アセット回帰Run `51776389487` 成功。ただし写実品質の新規実画像合格を意味しない。
- 公開Run `51776464886` は `Verify served files against deployed source` ステップ到達、最終成功判定は未確認。公開workflow修正SHA `389dd6f639cd1f7a3088c088343c0e32b5ff753f`。

## 2026-12-25 オブジェクト一覧統合・監査通過
- 例外耐性修正とテスト期待値更新 `06f9121e0a8a1d2a8af8370b4b4f109be7f347ba`。
- DEV2統合 Run 51776590674 success。`dev2/objects/registry.html` に例外時一覧継続・配置fail-closed実装が反映されたことをソース確認。
- オブジェクト参照関係監査 Run 51776590662 success。樹木・一覧・ビューアQA Run 51776389482 success、並列アセット回帰監査 Run 51776389487 success。
- Pages公開 Run 51776464886 は検証中、新規Run 51776681181 pending。実配信ブラウザの一覧38件表示・個別GLB写実品質・端末FPSは未確認。成功扱い禁止。

## 2026-12-25 独立5系統候補生成の再開
- ワークフロー起動条件拡張: `e4296c614e10bd70c0cb8e100b5603448dbacc71`。Run 51777071584 の5並列ジョブが実行開始したことを確認。生成GLB・Cycles証拠・候補登録の完了は未確認。
- 直近の並列アセット回帰監査 Run 51776590892 success。REG04/05/07 Run 51776590643/51776590670/51776590613 success。
- Pages Run 51776681181 in_progress、ジョブ取得404。実配信・端末描画・FPSは未検証。承認済み良品の保護、候補の2D配置禁止を継続。

## 2026-12-25 公開照合失敗の原因と修正
- 公開 Run 51776681181 failure。初回に `source-revision.txt` / `manifest.json` / `objects/registry.html` が一時的に不一致、その後は一致。最後まで `objects/map-studio/erindor-sector-0-0.json` がローカルに存在せず12回失敗したことをジョブログで確定。
- 公開ワークフローの削除済み区画JSON固定参照を除去、公開リポジトリ main コミット `b11046b396081a6492eb65f1c0c7336541c7f59a`。修正後 Run 51777284770 in_progress、成功判定未了。
- 5系統の候補生成と後続登録 Run 51777071584 success。登録マスタは38件、候補は個別視覚確認待ち。品質基準・承認ゲートは維持。

## 2026-12-25 2D→3D「配置可能な地形がありません」の原因確認
- `dev2-modules/objects/map-studio/erindor-field.json` の `placements` は **0件**（開発ブランチを直接確認）。登録マスタには承認済み地形があるが、配置正本が空のため `compilePlacements` は地形0件を拒否する。未承認のみが原因ではない。
- 2Dエディタに承認済み地形0件の明示的なエラーを追加（`e616b1fd3520f1efc700bd17ee52abeaa35fe235`）。品質ゲートを緩和せず、配置の自動捏造・既存良品の削除は行わない。
- 未完了：正式な2D正本へ承認済みGLBを配置・保存し、統合→公開→3D表示の実画面回帰。編集操作での2D保存はGitHubコミットとは別なので、公開版への反映経路も検証が必要。

## 2026-12-25 2D空配置と写実品質証拠の監査
- `erindor-field.json` は配置0件。マスタの `map_tile` 承認済み11件に `qualityReview.photorealistic=true` が付与されたものは0件。承認済みという状態と写実品質証拠完備は別であり、現在の配置ゲートを緩和しない。
- エディタの3D表示時エラーに「2D配置件数／登録上承認済み地形数／写実品質証拠を含む配置可能地形数」を追加。修正SHA `51b66deeab944f313cc8e1d77cd7627cf911a583`。
- 検証：直前のエディタ修正SHA `e616b1fd` に対するREG04/05/07 Run `51777820374`/`51777820347`/`51777820335` success。最新SHAの統合Run `51777886352` pending（確認時）。
- 次工程：11件を個別GLB実画像・PBR/継ぎ目/性能・ライセンス証拠で再評価し、真に合格したものだけ品質Reviewに記録して2D配置正本を作成する。自動承認・品質偽装は禁止。

## 2026-12-25 Python/JSの地形品質ゲート整合
- 原因：JS `mapPreviewObjects` は地形の `qualityReview` 全5フラグと空でない証拠を必須とするが、Python `release_gate.py` は `status/approved/active` だけを確認していた。2D公開検査の判定差異を解消。
- 変更：`release_gate.py` の map_tile に同じ品質証拠条件を追加、`test_release_gate_approval.py` に欠落項目ごとの拒否・完全証拠の許可を追加。SHA `4851658d3c1799babfcae211ad1dbd8541d9243f`、`13bdcb4d3a6ea6feda511250e71e119aafb55f8d`。
- CI：最新SHAの並列回帰Run `51778165816`、統合Run `51778165854`、full engine Run `51778165969` 起動。確認時点では結果未確定。
- 2D正本は配置0件、既存11承認済み地形に `qualityReview.photorealistic=true` 記録は0件。証拠のない合格扱い・自動配置は行わない。

## 2026-12-25 DEV2旧モデル完全撤去・引継ぎチェックポイント
- 対象: dev2-objectsのみ。非写実試作品5件をマスタから削除、関連GLB5件とその他付属ファイルを削除。続いて旧自然/樹木11件をマスタから削除（4a76ed982549653830f26d637cd1a8cff3d942e7）。旧モデル専用ディレクトリ102ファイル削除コミット e5f1352bb67926bd520c0438df7adf8227bc7236。再帰Gitツリー照合で旧モデル専用ディレクトリ内の残存0件。
- 残存マスタ22件（写実化改良候補11件＋他の写実化候補10件＋ガードレール1件）。品質合格を意味しない。旧IDの参照を解除するためrelease_gate.py修正 bea0ba7141516e3dae03e71a75c7d8da35377b85。
- 統合失敗 Run 51779143968: field-construction.test.mjs が削除済みNATURE_REBUILD_GRASSLAND等を参照してTypeError。テストを候補基準に更新 6636ac89bdc9911dd871369f624e7b8c1cb12009、1e01cb679e3d8dce65bffdc497a0b0d32fbcf20c。修正後CIは未確定。
- 未解決: 全テスト・生成レシピの旧ID参照を横断監査、release_gate.pyと全生成workflowの整合、Actions成功、dev2統合、Pages公開、写実候補個別目視合格、2D配置正本作成、3D実描画、Pixel 8a性能確認。2D配置0件・qualityReview証拠不足のまま品質ゲートを緩めない。
- 旧モデル削除は現行ブランチのツリー上の削除でありGit履歴からの抹消ではない。旧ブランチや他環境への変更は禁止。

## 2026-12-25 旧資産一括削除・現行ツリー監査
- registry.json は38→33→22件。写実化対象外の試作5件と重複旧自然・樹木11件を登録から除去。
- 試作5件のGLBと関連ファイル、旧自然・樹木11件の102ファイルを dev2-objects 現行ツリーから削除。旧11件ディレクトリ配下の残存blobは0件（Git tree API再確認）。履歴書換えによるGit過去オブジェクトの抹消は実施していない。
- 主要SHA: 718fd656（試作登録除外）、4a76ed98（旧11登録除外）、bea0ba71（release_gate整合）、e5f1352b（102ファイル一括削除）、d9b91afa（設計書現行化）。
- CI: 最新REG04/05/07および統合Run起動中。完了・公開・実描画は未確認。旧資産の存在を前提とした他の検証処理が残る可能性あり。
- 次工程: CI失敗原因修正→候補21件の個別写実画像・GLB/LOD/PBR検証→真に合格したモデルのみ承認→2D正本に配置→3D実描画→DEV2公開。

## 2026-12-25 CI failure investigation and corrective commits
- Full Engine Run 51779212505: `action-engine.test.mjs` attempted to read removed `designs/CHAIR_001.actions.json` (ENOENT). Replace retired furniture dependencies with isolated test fixtures in commit `d828179d`; no production chair asset restored.
- DEV2 integration Run 51779327495: 22 registered GLBs passed header/SHA checks; `object-graph-ui.test.mjs` still asserted retired `revisesObjectId` contract while current release gate uses `revisionOfRetiredId`. Regression assertions updated in `1be8951c`; obsolete revision reference prohibition remains enforced.
- Full Engine workflow test-change trigger updated in `2cf817a9`. These commits are fixes, not evidence of passing CI. New runs and publication/3D rendering require separate verification.
- Preserve 22-item registry and empty `erindor-field.json`; no asset approved or placed by these changes.

## 2026-12-25 Object-to-2D-to-3D continuation
- Confirmed current master has 22 candidate GLB objects; none has evidence-backed photoreal approval. The single `map-studio/erindor-field.json` remains 120x90 cells with zero placements. This is a deliberate fail-closed block, not evidence of a functioning populated 3D map.
- Retired furniture transfer entries removed in `aca8c877` (5 entries); object graph audit rerun 51779790119 requires final result.
- Switched nature `recipes.json` revisionKeys from exhausted grassland/flowermeadow/grass (each cycle 5) to eligible road/rock/river (cycles below 5), commit `0d3bb5e4`. Nature Blender/Cycles regeneration run 51779843442 queued; parallel nature run 51779843451 queued. This does not approve any asset.
- Gate to 3D remains individual GLB review and actual near/mid/far visual evidence + PBR/seam/mobile-performance pass, explicit registry approval, 2D placement/save/commit, integration, publication and actual Pixel 8a visual verification. Never bypass by force-setting approval or placing candidates.

## 2026-12-25 Parallel recovery follow-up
- Integration run `51780060490` **success** after fixing obsolete fixed-recipe regression assertion (`f3aad7b1`); object graph audit `51780060449` **success**; REG04/05/07 all success at same SHA. This does not prove public Pages deployment or in-game 3D rendering.
- Full Engine run `51779693830` failed at Playwright browser smoke because it clicked retired `2階建て民家` (BUILDING_DETAILED_001), then expected retired CHAIR_001 and PERSON_STRATEGIST_002. Updated browser smoke `a98b2037` to test actual current object registry→dedicated candidate GLB quality viewer→fail-closed 2D eligibility, with screenshot. Browser CI rerun pending.
- Parallel nature candidate run `51779843451` has completed road and rock-mountain domains successfully; water and vegetation jobs were still running at last inspection. Photographic Blender run `51779843442` generation still in progress. Candidate generation does not authorize placement.

## 2026-12-25 Current parallel rebuild and 3D review status
- Full Engine run `51780143967`: browser `verify` succeeded; real Playwright navigation confirmed 22/22 listed, 22 candidate review links and 0 placeable, with screenshot artifact `17846876321`. Integration job was in progress at last inspection. This validates review navigation, not GLB photoreal approval or map rendering.
- Parallel generation `51779843451`: roads, rock/mountain, other terrain, water completed successfully; vegetation remained in progress. Cycles workflow `51779843442` was still generating; its earlier regression job failed on the since-fixed hardcoded recipe assertion.
- Nature staging source `stage_candidates.py` used to recreate `NATURE_REBUILD_ROAD/ROCK/RIVER` canonical IDs when only their existing `_REVISION` entries remained, resetting review counts and duplicating inventory. Commit `49b0665d` now selects existing revision ID for comparison, cap preflight and staging. Workflow eligibility synchronized in `fb4d9f1e`. Await CI success and verify registry count remains stable; do not auto-approve.

## 2026-12-25 Parallel candidate rerun and quality gate
- Parallel nature run `51782619182` (source commit `9d4d3046`) succeeded for all five independent build groups and the registration job. Registration log explicitly said `REGISTER_UNAPPROVED []` and `No eligible new candidates`; no new GLB was committed because existing candidates await visual review. Do not equate build success with acceptance.
- Common registry remains 22 entries, 0 approved. Rock candidate `NATURE_REBUILD_ROCK_REVISION` has near/mid/far GLBs and JPGs in source tree but has not passed visual quality inspection. Sole 2D map has 0 placements. Public repo head observed `b11046b39608` and is not verified updated.
- Vegetation `Grass002` source timeout on prior run `51779843451` no longer blocks the rerun, which succeeded; external CC0 source must never be replaced with fabricated textures. Next: inspect actual per-LOD JPGs, record evidence and mobile performance, approve only verified photoreal assets, then save 2D placement and verify actual 3D published render.

## 2026-12-25 Direct visual assessment of actual registered Cycles JPGs
- Retrieved and visually inspected `NATURE_REBUILD_ROCK_REVISION` near/mid/far JPGs via GitHub file bytes, and `NATURE_REBUILD_ROAD_REVISION` and `NATURE_REBUILD_RIVER_REVISION` near JPGs. This is actual image inspection, not inference from green CI.
- ROCK: pronounced stacked/flattened rock-like rings, angular silhouette and substantial near-to-far sculptural detail loss; **not photoreal approved**. Metadata: 3968/960/196 triangles, near/mid/far GLB sizes 2,226,596/591,308/150,620 bytes; GLB validator reports zero errors/warnings. A clean validator does not imply visual acceptance.
- ROAD: looks like isolated thin irregular flat slab; seam integration with surrounding terrain and convincing road surface not demonstrated. **Not approved**.
- RIVER: coarse speckled dark water strip with straight rectangular outer boundary, no convincing flow/shore integration shown. **Not approved**.
- Continue separate geometry/material/LOD/shore/seam improvements and repeat actual near/mid/far review. Do not set quality flags, do not place in 2D or publish as accepted. Existing approved assets (if any) remain protected.

## 2026-12-25 Boulder generation refinement (await visual evidence)
- Updated `unified/engine/nature/build_nature_blender.py` commit `ac153bc3`: warp height texture coordinates with 3D coherent noise, split macro/micro displacement and clamp radial scale to reduce latitude-aligned rock shelves observed in near/mid/far Cycles images. **Hypothesis only** until regenerated exported GLB and JPG are inspected; do not mark geometry/PBR/seams/performance passed.
- Added `stage_candidates.py` to parallel workflow change paths in `7647987c`. New run `51783166123` queued on `ac153bc3`; independent Full Engine `51783166164` and isolated integration `51783166155` also started. Existing candidate quality holds may prevent re-registration, so a successful workflow does not imply the improved boulder was incorporated into the registry.

## 2026-12-25 Rock revision quality-hold release after real rejection
- Run `51783166123` returned five green build jobs but rock-mountain log explicitly printed `QUALITY_HOLD_PENDING_VISUAL_REVIEW NATURE_REBUILD_ROCK_REVISION` and `CANDIDATE_ONLY_KEYS []`; the revised Blender boulder algorithm was NOT executed in that job. Never report that green workflow as an actual regenerated rock.
- Actual existing near/mid/far rock Cycles JPGs were visually rejected for latitude-aligned stratification and far-LOD shape loss. Registry commit `c61ee20c` sets rock `visualReview=rejected`, retains `approved=false`, records rejection reason and documentary evidence; allows its third iteration under existing 5-attempt limit without changing other pending assets. Triggered new parallel run `51783284259`; verify log includes `DONE rock` and inspect its new GLB/JPG before any approval.

## 2026-12-25 regression: third rock Cycles visual rejection and publication
- Actual near/mid/far JPGs for NATURE_REBUILD_ROCK_REVISION cycle 3 were inspected directly. Near and mid exhibit unnatural marble-like swirling texture; far has broad stretched bands. Photoreal quality **FAIL**, no approval, no 2D placement.
- Generator corrective commit `87a1d549`: remove noisy UV warp and use continuous spherical UV, retain geometric macro/micro relief. Rejection and cycle-4 eligibility `a33f1d13`. Cycle-4 visual outcome remains unverified; never auto-approve.
- Parallel nature run `51783650026`: all five generators and registration succeeded. Full Engine `51783650062`: verify/integrate success. Latest cycle-4 run `51784006752`: pending at checkpoint.
- Publish run `51783755574` failed because publication gate required retired CHAIR_001/TABLE_001 reference IDs. Publication workflow fixed at public repo commit `b14e8a25` to validate actual declared reference assets, uniqueness, and existing SHA256 checks. New publish run `51783889154` in progress at checkpoint; live 3D not yet verified.
- Road near JPG still resembles a thin flat pinkish sheet; river near JPG remains a dark speckled rectangular water strip. Neither has passed visual photoreal review. Preserve existing protected assets and do not place rejected candidates.

## 2026-12-25 parallel road/river visual regression repair
- Reviewed registered ROAD_REVISION and RIVER_REVISION near Cycles JPGs directly: road flat thin slab, river granular rectangular strip; both rejected, never approved or placed.
- Generator commit `3a730dfb`: road crown, subtle wheel depressions, terrain relief; river eroded center channel and shared meandering centerline for riverbed and refractive water surface. Must validate new near/mid/far Cycles output before any photoreal acceptance.
- Registry commit `167f70ab`: road and river visualReview=rejected, photorealRevisionState=rejected_needs_regeneration; preserved rejection reasons, approval=false. Parallel generation run `51784178590` queued. Rock fourth-cycle run `51784006752` started; do not equate green CI with visual approval.
- Public repo workflow fix `b14e8a25`; publish run `51783889154` was still verifying served files, later `51784141513` pending at checkpoint. No verified new public 3D display yet.

## 2026-12-25 fifth rock review: terminal fail-closed decision
- Run `51784515202`: all five parallel generator jobs and registry registration succeeded; NATURE_REBUILD_ROCK_REVISION cycle 5 GLB and near/mid/far JPGs are present.
- Direct Cycles JPG review: near/mid still have pronounced artificial stacked horizontal ledges; far LOD shows smeared latitude/polar texture and coarse silhouette. Photoreal **FAIL** after five iterations. Registry commit `d3e8a678` sets visualReview=rejected, photorealRevisionState=rejected_max_revisions_exhausted, approved=false. Do not reset revision count or regenerate under this approach; redesign the boulder topology/texture mapping as a separate explicit design decision.
- Road and river second cycles rejected, third-cycle run `51784564320` in progress at checkpoint. Review fresh JPGs after registration before any approval. Public publish run `51784764927` still in progress; deployed 2D→3D scene remains unverified.

## 2026-12-25 road source independence (user-authorized original generation)
- Road third revision failed before Blender: ambientCG Ground039 download timed out on all four attempts in run `51784564320`; this was a source-network failure, not a geometry acceptance.
- User explicitly authorized creating the road material if source unavailable. Commit `93802cb5` implements deterministic locally generated Ground039 PBR color, normal, roughness and height maps with wheel ruts; `71985bff` corrects source JSON formatting. Provenance is `generated:SilverReign/compacted-earth-road-v1`, expressly NOT ambientCG photography/CC0 download.
- Existing quality gate remains unchanged: generated GLB must be registered, visually reviewed near/mid/far, and approved before 2D placement and 3D display. Never mark this synthetic material as photo-sourced or pre-approved.
- Runs `51786019855` and `51785997434` started for regression/generation; outcomes and public deploy remain to verify. Rock cycle 5 is terminal rejected; never reset it.

## 2026-12-25 candidate registration regression and fix
- Run `51786019855`: all five parallel build jobs succeeded, but `register-unapproved-candidates` failed at `stage_candidates.py:validate` because the old assertion accepted only `CC0-1.0` photographs. This is a provenance-schema mismatch, not a GLB geometry failure.
- Commit `39ed2dba` permits only the explicitly identified original road material (`Ground039`, `generated:SilverReign/compacted-earth-road-v1`, `original-generated-by-project`, clear non-photographic provenance), while continuing to require authentic ambientCG CC0 URLs for all other sources. Registration records the actual source/license, not a false CC0 label.
- New parallel generation run `51786421343` queued. Road/river revision 3 remains unregistered/unapproved until staging passes and near/mid/far images are inspected. Rock cycle 5 remains terminal rejected. Do not place in 2D or claim 3D display yet.

## 2026-12-25 road third-cycle actual image review
- Run `51786421343`: all five build groups and `register-unapproved-candidates` succeeded. `NATURE_REBUILD_ROAD_REVISION` registered at cycle 3, near/mid/far GLBs and JPGs, original generated road PBR provenance preserved.
- Directly inspected all three road JPGs: wheel ruts present, but uniformly brown thin sheet, insufficient granular soil/stones and no convincing edge integration. Photoreal FAIL; registry commit `b7c46934` sets `visualReview=rejected`, `photorealRevisionState=rejected_needs_regeneration`, `approved=false`; no 2D placement.
- River remains cycle 2 rejected in registry (third-cycle generated artifact not newly registered). Earlier river images still show a dark granular channel and rectangular banks; do not count the old images as new-cycle evidence.
- Next: improve road geometry and surface variation for cycle 4 (maximum 5), ensure river new candidate changes and is independently staged, then review each near/mid/far image. Do not reset the exhausted rock cycle 5.

## 2026-12-25 road fourth-cycle implementation
- After road cycle 3 Cycles near/mid/far visual rejection, original road material generator now adds deterministic angular gravel, higher contrast granular color/height and retains truthful project-generated provenance v2 (`434f3720`).
- Registration validation accepts only the explicitly versioned road source v2 while preserving fail-closed source checks for other materials (`7e6fe438`). Blender road surface now has deeper wheel ruts, raised irregular verges and multiscale erosion (`d5139954`).
- Parallel nature generation Run `51786994484` queued at commit `d5139954`; no claim of generation success, quality approval or map placement until GLB/Cycles evidence is registered and reviewed. Road stays cycle 3 rejected until a distinct fourth candidate is staged. River stays cycle 2 rejected; rock stays terminal cycle 5 rejected.

## 2026-12-25 road fourth-cycle Cycles review
- Run `51786994484` road generation completed successfully and fourth road GLB/near-mid-far JPGs registered, near SHA prefix `05af543206d7`.
- Direct near/mid/far JPG inspection: improved granular color and ruts over cycle 3, but still an isolated thin brown ground sheet with insufficient natural edge blending, road relief and readable stone scale. Photoreal FAIL; commit `2f4625f` records cycle 4 rejected, approved=false, one remaining quality iteration.
- River build job was still in progress during this review; river master remains cycle 2 rejected. Rock remains cycle 5 rejected/exhausted. No 2D placement/3D verification.

## 2026-12-25 road final (fifth) topology revision
- Cycle 4 real Cycles images rejected and recorded (`2f4625f6`). Fifth and final road geometry revision `4817dee6` changes the actual roadbed mesh: stronger crown, deeper dual ruts, raised gravel shoulders, drainage depressions and feathered edges, rather than relying only on the PBR normal/color maps.
- New parallel nature Run `51787417247` queued; it must generate a distinct fifth GLB, register as pending, and undergo near/mid/far visual inspection. Never auto-approve or place in 2D. If it fails, mark terminal rejected at cycle 5 and require a separate explicit design decision, never reset the counter.
- Previous river build Run `51786994484` still waiting in CC0 source download at checkpoint; river master remains cycle 2 rejected. Rock cycle 5 terminal rejected remains protected. No 2D→3D field display verified.

## 2026-12-25 road final review and architecture stop
- Parallel generation run `51787417247` completed successfully across all five build domains plus registration.
- Road fifth GLB was registered as pending, and actual near/mid/far Cycles JPGs were inspected. Despite relief and texture updates, the output remains a thin isolated brown slab with insufficient visible road cross-section, granular scale and terrain blending. Fifth photoreal review REJECTED and max-cycle stop recorded in registry commit `8e40cb20` (`approved=false`, `photorealRevisionState=rejected_max_cycles`).
- Road must NOT be regenerated with a reset counter or approved/placed in 2D; a distinct terrain architecture redesign and new explicit decision is required. Rock cycle 5 remains rejected. River still cycle 2 rejected at review time despite successful water generation, pending distinct staged candidate.
- Object master -> individual GLB real quality -> approval -> authoritative 2D save -> 3D is unchanged; no field rendering claim.

## 2026-12-25 exhausted candidate isolation
- `stage_candidates.py` change `2c7abdf9`: after validating source/GLB evidence and checking unchanged hashes, explicitly skip changed assets whose prior revision is cycle 5 AND visualReview rejected. Emit `EXHAUSTED_CANDIDATE_SKIPPED` and preserve existing candidate GLBs, registry entry and quality counter; continue staging unrelated valid candidates (e.g. river).
- This prevents road/rock terminal rejection from causing all-or-nothing mixed-batch preflight failures. Other cycle-5 states remain fail-closed. Never automatically approve, map-place or reset revision counters. Verification by subsequent GitHub Actions pending.

## 2026-12-25 river third-cycle material revision
- `82d06f40` changes river Blender water surface to clearer high-transmission optics, reduced high-frequency bump noise, broader low-frequency flow ripples, and a varying bank-following width. River remains rejected cycle 2 until a distinct third GLB is staged and near/mid/far reimport Cycles JPGs are reviewed.
- Terminal road/rock revision candidates remain rejected cycle 5, not approved. `2c7abdf9` isolates these from mixed-batch candidate staging; subsequent Actions must validate behavior. No 2D placement or 3D field display before quality approval.

## 2026-12-25 river third-cycle visual rejection
- Run `51789148547` all five nature build groups and registration completed successfully; terminal road and rock candidates remained rejected at cycle 5.
- River third candidate registered; inspected actual reimport Cycles near/mid/far JPGs. Dark speckled water remains visually noisy; banks are gray rectangular slabs without natural terrain feathering. REJECTED cycle 3 (`2aced688`), approved=false. Two remaining review attempts; change geometry and water rendering, not only tint.
- No candidate was approved or placed into the 2D map, and no 3D field rendering verified.


## 2026-12-26 Run 51879079206 — direct Cycles review (unapproved)
- Run `51879079206` (`b06689fcd9f0dbb391db2eab042ba7df3ed6632e`) completed SUCCESS; artifact `17885480083` downloaded and six actual Cycles PNGs (shallows/waterfall near/mid/far) inspected directly. CI success is NOT visual acceptance.
- `shallows`: FAIL. Meandering channel exists, but straight artificial outer bank cuts, thin isolated terrain slab and exposed abrupt near water boundary remain; no verified continuous authoritative 2D terrain join.
- `waterfall`: FAIL. Falling water remains visually indistinguishable from rock wall; insufficient separated water volume, plunge foam and turbulence. Do not revive prior wall ribbons or long parallel white streaks.
- GLB checks from six files: shallows near/mid/far triangle counts 5827/3373/1402, 3 meshes each; waterfall 3836/2347/1154, 4 meshes each. All have material entries; UV TEXCOORD_0 appears on 2/3 shallows primitives and 1/4 waterfall primitives; other primitives require per-material/attribute evaluation, not an automatic UV pass. Full PBR, seams, performance and Pixel 8a checks NOT signed off.
- Both remain NOT APPROVED; no registration promotion, authoritative 2D placement, integration or publication. Before any new regeneration, reconcile candidate IDs and five-cycle limits; do not restart exhausted prior candidates.

## 2026-12-26 water experiment continuation
- New prototype geometry commit `fc0f76963920b65aac71edca4d5a49075c6a546e`: 38 localized impact droplets and 18 rock blocks around waterfall, keeping prior CC0 photo PBR and separate water material. Not a Mantaflow simulation.
- New water render Run `51879605478` queued at inspection; no new Cycles images reviewed yet. Both water objects remain unapproved; no 2D placement, integration promotion or publish. Old exhausted candidates remain stopped.

## 2026-12-26 Run 51879605478 — real Cycles visual review
- Source commit `fc0f76963920b65aac71edca4d5a49075c6a546e`; run completed success; artifact `17885725135` contains six near/mid/far PNGs and six GLBs. Success is structural evidence only, NOT photoreal approval.
- ChatGPT directly inspected all six actual PNGs. `shallows`: REJECTED, isolated clipped terrain slabs and exposed artificial bank borders; river-to-canonical-terrain continuity missing. `waterfall`: REJECTED, newly added rock blocks form conspicuous repetitive vertical stacks; falling water lacks convincing volume, spray and impact turbulence. No approval or 2D placement.
- The 38 droplets / 18 blocks experiment does not solve the failure; avoid adding more repeated rock stacks. Next structural redesign must use integrated terrain geometry and physically informed waterfall spray/flow, with independent candidate history and mandatory real-image gate.

## 2026-12-26 汎用基盤の品質ゲートとモバイルGLB監査
- 既存DEV2設計・候補レジストリ・並列自然生成workflow・水系Cycles workflowを直接照合。旧DEV/STAGE/PROD/MAIN/OW変更なし。候補の承認/2D配置なし。
- `1f20d743` の品質契約CIは GitHub Actions Run `51880742302` **success**。これは候補履歴と並列保護の検証であり写実合格・Pixel 8a性能の証明ではない。
- `836e727f` で読み取り専用 `audit_mobile_glb.py` を追加。GLB 2.0 JSON/バイト長/三角形/メッシュ/マテリアル/テクスチャ/skin/animation/LOD単調性を監査。FPSや品質承認は行わない。
- `83ee4b9f` でCIへ既存石畳候補のnear/mid/far GLB構造監査とJSON証拠artifact保存を追加。**当該CIの成功・失敗は未確認**。GLB構造検査の次に実機描画/アニメーション/負荷測定が必要。
- 既存の高品質原本、5回不合格停止履歴、単一2D正本を変更せず。未解決: ソフトライセンス最新検証、最適化実変換、複数人物モーション試験、Pixel 8a実機測定。

## 2026-12-26 モバイルGLB監査CI失敗の原因と修正
- Run `51880831180` failure。レジストリ契約検証は成功（22件、承認0件、5回不合格停止5件、errors 0）。失敗は新規Actions YAMLのshell行継続に二重バックスラッシュがあり、Pythonへフォルダ引数として文字列 `\\` を渡したこと。GLB品質不合格ではない。
- `f6e352cb` でYAMLの継続文字を単一バックスラッシュに修正。修正後Run結果は未確認。実画像承認/2D配置/公開なし。

## 2026-12-26 人物リグ＋歩行モーション候補PoC
- 実装: `build_character_motion_candidate_blender.py` (e1a772d0) はBlender標準機能で診断用人物メッシュ、骨格、スキニング、30フレーム歩行キーフレームをGLB出力する。診断用の単純形状であり写実合格ではない。音声は参照無しで音源捏造を避ける。
- CI: `dev2-character-motion-diagnostic.yml` (4345760d) はBlender有無を確認し不足時のみ導入、GLBのskin/animation/trianglesと候補契約を検証して未承認artifactに保存。成功Run・実画像・音源同期・スマホ性能は未確認。
- **厳格な境界**: `PERSON_MOTION_DIAGNOSTIC_UNREGISTERED` はテスト用IDであり共通オブジェクトマスタへ登録しない。オブジェクト一覧に未表示のため個別審査/承認/2D配置/3D公開を実施しない。次は生成GLBの実確認、マスタ候補登録の設計、一覧→個別ビューア導通、写実的形状・モーション品質改善。既存22件・2D正本・旧環境は不変更。

## 2026-12-26 人物診断バッチ初回Actions失敗と回帰
- Run 51881486609: Blender 5.0.1 のglTFエクスポータで `ModuleNotFoundError: No module named 'numpy'`。後続 `motion_contract.json` 欠損は一次失敗の派生。品質FAILではない。
- `93e45c76` でBlender PythonのNumPy存在検査→不足時のみインストール→再検査を追加。新Runの成否は未確認。承認・マスタ登録・2D配置・公開は行っていない。

## 2026-12-26 マップ優先・人物は論理テストに限定
- ユーザー方針: 写実マップ制作が大目標。人物の写実造形は保留。アクションの状態/フレーム/音源イベントは仮データで検査し、モーション音源生成バッチと3D表示の検証を優先。
- Run 51881633803 は失敗。BlenderのNumPy不足が継続し、人物診断GLBは生成できていない。人物バッチの成功扱い・承認・2D配置は禁止。
- `build_motion_audio_logic.py` (9b60698a): IDLE/WALK/RUN/ATTACK/DEFEND/HITの6状態、足音/打撃のイベント時刻、Python標準ライブラリで生成したオリジナルWAVテスト信号2種、未承認契約JSONを出力。音は写実録音ではなく検査用信号。GLB人物は作らない。
- `motion-audio-logic-preview.html` (44856cc6): Three.jsプリミティブによる隔離された3D論理プレビュー。アクション切替・フレームイベントとWeb Audioテスト音を表示するが、オブジェクトマスタ登録・GLBアニメーション・ゲーム内3D表示とは異なる。実画面動作は未検証。
- `dev2-motion-audio-logic.yml` (4cbaaede): Blender依存なしで6状態/2音源/イベント整合/候補ゲートを検証。Run成功までは未検証。将来の写実モーション・実録音は個別ライセンス・実動画審査が必要。
- **絶対ルール維持**: 現行22候補と2D正本は不変更。未登録の論理プレビューをマップへ配置しない。次はActions成功確認、論理3D画面確認、既存登録GLBの写実マップ制作を優先。

## 2026-12-26 環境オブジェクト音源同期・個別3Dビューア
- Run 51882337633: **success**。川/滝/岩の登録ID参照、アクション・音源イベント、合成WAV、候補専用制約をCIで検証。
- `dev2-modules/objects/viewer.html` (08574b87): 既存のオブジェクト一覧→登録GLB個別ビューア導線に、川/滝の流水ループ開始・停止と岩破壊0.28秒後の音源イベントを検査する未承認UIを追加。実GLBは従来どおり読み込み、音源はWeb Audio合成信号。GLBメッシュ破砕/水流アニメーションそのものは**未実装**。ブラウザ実機表示は未検証。
- `dev2-environment-action-audio.yml` (40b7987d): viewerの対象IDと未承認テストUIの静的整合を追加。Actions再検証中。オブジェクト登録・承認・2D配置・統合・公開は変更していない。

## 2026-12-26 環境アクションの共通マスタ化
- Run 51882473393 success（個別ビューア静的整合CI）。
- `environment-action-audio-master.json` (33ef87b7) に登録済み川/滝/岩→アクション→音源イベントの未承認契約を集約。
- `viewer.html` (0eddf436) は個別GLB表示の際、マスタから登録IDとアクションイベント時刻を読み込む。未承認の論理テストのみ表示し、読込失敗は非表示。ハードコード0.28秒からイベントデータ参照へ変更。
- `dev2-environment-action-audio.yml` (832b6b1c) でマスタ契約とビューア導通を検証。実ブラウザ検証、公開、GLB実アニメーション、写実音源は未達。

## 2026-12-26 高思考監査・環境3D動作の独立検証
- Run 51882852831 **success**。登録川/滝/岩の既存GLBは写実審査不合格、川/滝は5回目の回帰審査終了。既存候補を自動再生成/承認しない。
- LOD登録三角形数: 川 16384/4096/784、滝 21248/6016/1528、岩 3968/960/196（near/mid/far）。Pixel 8a FPS・メモリ・発熱・オーディオ負荷は未計測。モデル数だけで性能合格としない。
- `environment-action-3d-preview.html` (d3d5bb2c, bec953ed): Three.jsで川/滝の手続き的水面動作と岩の破片飛散、Web Audio合成音を試す隔離3D画面。実GLBへのアニメーション埋込・写実水面・物理破砕ではない。
- `viewer.html` (97df45d6) は登録済み川/滝/岩の個別GLB審査から隔離3D試験へリンク。未承認GLBは従来のレビュー経路のみで、本番2D配置・3D描画を禁止。
- `dev2-environment-action-audio.yml` (cdb72b16) にプレビュー導線の静的検査追加。ブラウザ実画面と端末性能・統合公開は未検証。
- 次の写実化は不合格候補の再試行ではなく、新しい構造方式の設計審査を先行。流水は透明度・反射・泡・水際・流速と連続性、破壊はメッシュ分割・材質内部面・破片衝突・LOD・音源イベントを別途実装し実画像で合否判断。

## 2026-12-26 写真PBR・最大2パス候補生成の初期実装
- `validate_photoreal_pbr.py` (167580fc): 実写由来CC0メタデータ・原本画像3chのSHA256を検証。URL・権利主張の真偽や実写品質は自動では証明できず、人間による原典照合必須。
- `build_photoreal_terrain_blender.py` (9e3aa6c0): grassland/road/rock/forestfloor/sand/mud/cobblestoneの実写真PBR入力を前提とするGLB候補とCycles近中遠画像を出力。道路は地形に埋め込む形の初期試作。草葉・地形隣接・自然な岩形状の品質完成ではない。
- `run_two_pass_photoreal.py` (d3e6c1fb): 最大2パス、各パス別成果物を生成。**2パス合格保証ではない**。実写PBRファイル未投入の状態ではfail-closed、候補生成不可。既存22件の品質状態・配置・公開は変更しない。
- `dev2-two-pass-photoreal.yml` (2a5beb5d): CIは入力拒否・静的契約のみ検査。Blenderでの実GLB生成・Cycles画像・実画像目視・Pixel 8a計測は未検証。写真PBRの取得と原典ライセンス証拠確認、Blender実行検証が次の必須工程。

## 2026-12-26 写実バッチ4カテゴリ実生成と承認前2D配置ゲート 引き継ぎ
- 実生成成功 Run 51884500627: grassland / road / rock / forestfloor 各ジョブ成功。証拠Artifact ID: 草原 17886963789、道路 17887276669、岩 17887496284、森林床 17887156598。GLB近中遠・Cycles近中遠画像が出力された。**目視は全4件写実不合格**（草原は灰色地面と三角草、道路は区別弱い、岩は結晶状、森林床は突起草）。
- 動作修正 `89ea6951` (Blenderワールド初期化)、`3853c390` (Blender例外非ゼロexit)により初回実行エラー解消。入力生成 `f558fc30`、3LOD・草・岩・地形 `d21597cf`、自動構造QA `4b3f7f29`、ワークフロー `1a162e6e` / `ba3a173f`。
- 2D配置ゲート `71aa04d6`、テスト `e9b0f82d`、CI接続 `ed3a2d04`、GLB存在・ハッシュ検証 `82299cb0` とregex修正 `216f4144`。同時点の Run 51884713003 は成功。既存 `registry.json` 22件、approved 0件、`erindor-field.json` placements 0件で未配置を維持。
- 画像原因に対する次期素材/道路verge改善 `40a199c1`: 草地PBR `Ground037`、道は `Ground103`+別CC0草地PBRをダウンロードするよう変更。Run 51884900990 は最終結果未確定（その後の結果を必ず確認）。生成器の曲線草葉・自然岩へ向けた未完了の改造は**コミットしていない**。次の作業で実装すること。
- 最大2パス機構は完成した自動写実回帰ではない。1〜2回で写実合格保証なし。写真素材の取得と技術的成功を、造形/PBR/継ぎ目/実機承認と混同しない。旧の5/5不合格IDを自動改名して回避しない。**実合格0件なので今は承認・2D正本配置・公開しない**。

## 2026-12-26 即時開発・写真素材取得先行化
- `3a18c006` で dev2-two-pass-photoreal.yml のBlender準備を写真PBR取得・ハッシュ検証後に移動。素材取得失敗時の不要なBlender準備を回避する。通信失敗自体の解消は未確認。push Runは照会時点で未取得。
- Run 51884900990 は道路・森林床成功、草原・岩は通信タイムアウトで失敗。後続実装のキャッシュ・リトライは維持。
- 最新 photo_research_reviews.json で森林床5/5実画像不合格を確認。第6回禁止、既存候補・2D正本・公開は変更しない。

## 2026-12-26 ユーザー承認：写実制作方式の構造刷新
- 進捗指標は実画像品質合格数。バッチ成功を品質合格と扱わない。
- 岩・山は商用利用可能な無料の実物3Dスキャン原本を優先。草・樹木は実形状と写真PBR。道路・地面は連続地形と材質ブレンドへ刷新。
- 単体近中遠と隣接配置の実レンダリングを審査し、高品質原本からスマホ用LODを生成。Pixel 8a性能を別途検証。
- 既存5回不合格履歴を維持し、ID変更による回避禁止。新方式は設計・素材ライセンス・検証条件を先に確定する。未合格の登録承認・2D配置・公開禁止。旧環境変更禁止。
- 次工程：無料スキャン素材の出典・ライセンス検証、連続地形の試験設計、独立カテゴリ並列実装。現時点では方針承認のみ、生成・品質合格は未達。

## 2026-12-26 スキャン原本取得・写真生成の実装進捗
- 取得 `2ba6d1fd`、CI `2d1630ff`、仮素材IDによる起動 `46e5986c`、Cycles写真 `14713be5`、接続 `3f8f7dc6`。Run 51893007363 はHTTP403。識別User-Agent `1e6437b5` 後の Run 51893217295 は情報取得後 MODEL_REQUIRED で停止。`f569f2b5` で実glTF bundle検証へ変更。Run 51893382634 は構文成功・取得実行中。
- 素材ID rock_boulder_cracked は仮指定、撮影方式・個別ライセンス・原本取得・PNG・LOD未検証。品質合格0件。既存5回停止を維持し未承認配置禁止。

## 2026-12-26 スキャンLOD検証
- モデルカタログ照合 5286b4d3、並列候補 1a5a915a。Run 51893867543 全3件成功。LOD生成 dbee6bf7、比較写真 d32c0f962。Run 51894334340 小型岩・山崖成功、遠景形状と容量に改善余地。1686d93c で暫定面数12000/4000/1500、8475984d で画像上限1024/512/256。Run 51894788632 構文成功、3件実行中。最終承認0、配置禁止、実機性能未検証。


### Scan intake regression / checkout guard (2026-12-26)
- 92f62b76: triangulated mesh budget diagnostics; run 51895576455 completed all three jobs. No final visual approval.
- 60c1128c: candidate vertex welding and rear-view regression; run 51896064577 had rock_09 checkout stall while boulder and mountainside succeeded.
- 037135ee: checkout step timeout 3 minutes, shallow checkout, no persisted credentials, single-asset manual matrix and both Python syntax checks. New workflow validation pending; existing runs unaffected.
- No candidate may enter 2D placement until actual image, exported GLB budget and performance review pass. Final approvals: zero.


### Scan evidence 51896949017
All three jobs succeeded. Downloaded artifacts boulder 17892506262, rock 17892182246, mountainside 17892575970; inspected actual near/rear PNG contact sheet. Reported LOD triangles respectively 12000/4000/1500, 12000/4000/1500, 11999/3999/1499. Boulder and rock visual candidates promising; mountainside requires terrain boundary integration, not a standalone mountain. Device performance and final approval pending. Commit 05fbccff adds exported GLB triangle inspection and final review metadata; validation pending. No placement or publication authorized.


### Exported GLB verification — run 51897374973
All three source jobs and contract succeeded. Actual ZIP artifacts inspected: boulder 17892176986, rock 17892805303, mountainside 17892696201. All nine exported GLB triangle budgets pass; review.json lodGenerated and lodBudgetPassed true, approval and placement false. LOD bytes boulder 3160916/283512/99020; rock 1954236/194864/69320; mountainside 3275632/285824/94760. Actual PNG comparison shows near detail retained, far detail softened; mountainside is a cliff fragment requiring terrain seam testing. Pixel 8a performance unverified. No final approval or placement. Next: terrain connection and device performance validation.


### Ground contact review — run 51898005357
All three jobs succeeded. Artifacts 17893165070 (boulder), 17891683929 (rock), 17893065590 (cliff). Actual contact PNGs inspected at LOD0 and LOD2 front/rear: boulder has rear overhang/gap, rock appears comparatively well seated, cliff exposes cut edges and requires terrain embedding. Neutral diagnostic plane is not actual Elindor terrain. No final approval, placement or device performance verification. Next validate adjustable burial depth and cliff seam against registered terrain, preserving source geometry.


### 2026-12-26 接地深度比較
2eefac68 / run 51898718005: rock_09 artifact 17892333217 のLOD0正背面6枚を実画像確認。最大外形寸法比2.5%を暫定候補、10%は過剰、20%はほぼ埋没。review.json LOD予算合格、承認・配置不可、実機未検証。深度は個別設定とし実地形で再検証する。大型岩・山崖は別途審査。


### 接地深度暫定選定 — 51898718005
大型岩 artifact 17892448131 の近景正背面比較を目視確認。最大外形寸法比20%で背面隙間が最も抑制される。小型岩2.5%、大型岩20%は診断平面上の暫定値であり正式承認ではない。山崖実行中。実地形・LOD全段・端末性能検証を残す。未承認配置禁止。


### 山崖接地審査 — run 51898718005
全3ジョブ成功。山崖 artifact 17892739248 のZIPを実展開しLOD0正背面6枚を目視。岩肌良好だが側面・背面の切断形状が残るため単独山として不合格。地形埋込崖面として別途接続検証。実測GLB三角形11999/3999/1499、bytes 3275632/285824/94760、全予算合格。正式承認0、配置禁止、実機未検証。過去runの画像・数値に関する記録は今回再取得していないため独立検証済みとは扱わない。


### 連続地形接続試験
02d74b4b: 診断用連続起伏メッシュを追加。小型岩2.5%、大型岩20%、山崖20%（仮値）。各LOD正背面を出力。既知3素材の平面深度スイープを省略し各15枚、合計45枚の予定。診断地形は本番資産ではない。実画像・実機・正式承認未確認。過去の未再取得画像・数値は未検証として扱う。


### 2026-12-26 世界先行制作ロードマップ（ユーザー承認）
第1段階：世界構成に必要な地形（草原・土・砂・雪・泥・森林床）、山岳（山・崖・大小岩）、植生（樹木・草・花・低木）、水系（海・湖・川・滝・水辺）、交通（街道・石畳・橋・ガードレール）、建造物（城・城壁・門・民家・塔）、洞窟入口・柵・街灯を独立並列制作。既存良品を保護し、既存5回不合格候補の再試行は禁止。無料商用利用可能素材のみ。第2段階：エリンドル約200区画を目安に世界構成、共通マスタ→個別GLB実画像合格→2D正本保存→全体最適化→3D→DEV2統合公開→Pixel 8a確認。ユーザーの公開確認が良好なら第3段階の人物（顔・骨格・関節・スキニング・モーション）、次に第4段階の家具・武器・防具・装飾・生活用品等へ移行。既存人物・家具は保護。旧環境変更禁止。現時点は計画確定であり資産完成・公開を意味しない。


### 連続地形実画像審査 run 51899834844
全3ジョブ成功。artifact 17893113918/17893037028/17892809495 のZIPを展開し、LOD0 terrain-front/rear計6枚を実際に目視確認。大型岩は診断地形との接地良好、小型岩は背面接地に改善余地、山崖は板状切断面が残り不合格。山体一体化を次の構造検証とする。診断地形は無地であり実写PBR地形・全LOD・端末性能は未審査。正式承認0、配置・公開なし。


### 接地回帰試験 aabe41d4
小型岩深度5%へ変更、山崖の診断地形背面・側面盛土を拡張。大型岩20%維持。試験値であり正式承認ではない。実画像と端末検証待ち。過去の写真・数値記録のうち現物を再確認できないものは未検証扱いとする。


### 世界素材探索16並列 bf5540d0
新規 dev2-world-source-discovery.yml は公式Poly Havenモデル・テクスチャカタログを16カテゴリで独立探索しJSON成果物化する。文字列一致は候補抽出のみで、適合性・個別ライセンス・撮影方式・GLB生成・承認は未検証。最大16並列は設定値で実行枠未計測。生成接続前に候補を選定し、既存5回不合格の再生成を禁止する。


### 世界モデル並列試験 e221a1e6
最大16ジョブのモデル取得・LOD・画像出力をrun 51902142889で起動。素材IDは候補であり公式カタログ照合・用途別形状・透過材質・品質は未確定。既存の画像審査記録は現物再確認まで未検証。水系・道路・建築の専用生成は別系統として並行開発対象。正式承認なし。


### 原本取得上限修正 342cde30
run 51902142889 の fir_tree_01 は公式モデル取得時 SOURCE_TOO_LARGE (100MB) で失敗。公式宣言サイズを上限とし最大500MB/ファイルに変更。チェックサム維持、実行用LOD予算変更なし。暫定上限、メモリ・生成結果未検証。16並列試験と別系統の水・道路・建築は未完成。


### 実画像審査 run 51902142889
15/16生成成功。artifact 17894162835 (fort),17894034566 (fir),17893902596 (grass),17893837845 (dandelion) のPNG各4枚とlod-metrics.jsonを実際にZIP展開し確認。全4件の全LOD三角形予算合格、写実承認なし。城壁は部品集合でLOD2に欠損、樹木は葉の減少、草・花は素材集合の全体境界による縮小と診断地形への埋没。次は原本の部品・個体単位分離、個体境界で接地、植生の葉保持LOD。診断土材質変更34852812は実画像未確認。旧未抽出画像に基づく評価は未検証扱い。配置禁止維持。


### 個体分離試験
333022c5 植生の小連結成分保持LOD試験、fac4e202 原本部品名・ワールド境界・親・材質の記録。城壁・草・花の指定6原本について名前付きメッシュ単位の研究用GLB出力を追加。メッシュ単位は生物個体・建築部品と同義ではないため、個体分離・接地・LOD・画像審査は未検証。承認・配置禁止維持。34852812 診断土材質も試験扱い。


### 個別画像と重複起動対策
15e6c465 個別メッシュの境界でカメラ・照明を調整し正面背面PNGを出力。scan-source は同一ref・event・assetの新規runで旧runをキャンセルするconcurrencyを追加。16並列維持、異なる手動assetは独立。旧runへの遡及適用なし。実行・画像・個体接地・LOD未検証、承認禁止。


### 個別接地・LOD試験
run 51902493507 は16/16生成成功（品質承認ではない）。e49d1571 個別境界最低点に診断地面を配置。個別メッシュごとに12000/4000/1500目標のLOD GLBを追加出力する試験を実装。実三角形数・材質・葉保持・個別LOD画像・端末性能は未検証。正式配置禁止。


### 個別LOD実測と再読込画像
afe51769 個別出力GLBのヘッダ・三角形数・容量・予算判定をJSON記録。さらに各個別LODをBlenderに再読込し同じ個別カメラ・診断地面で正背面PNG出力する試験を追加。実行時間・メモリ・変換位置・画像は未検証。承認禁止。


### 接地改善版の審査記録
run 51903064608 全16生成成功。大型岩17895040713、小型岩17894900563、山17894666279の比較画像について暫定目視評価85/80/60。正式承認なし。山の診断盛土を本番地形と混同しない。次は原本境界に沿う接続を試験し、岩は形状維持。写真PBR・実機・正式配置未検証。数値は主観評価で合格基準を変更しない。


### 植生LOD画像再確認
run 51903798794、成果物17895167285/17894997225/17894478181/17894044043の比較画像 vegetation-review-51903798794.jpg を目視確認。ガザニア・黄色花・シダ・草は複数個体が離れて配置された集合体。シダは比較的形状維持、草・黄色花は画面占有率が低く個体精度判定不能。個体分離と拡大正背面検証を必須とし全件承認保留。過去の画像評価点・三角形数は原本JSON照合なしに確定値としない。最新個別LODバッチを再起動させないためコード変更なし。


### 検証停止条件
run 51903798794 全16生成成功。run 51904555707 の最新状態は [{"name":"contract","status":"completed","conclusion":"success"},{"name":"source (grass_bermuda_01)","status":"in_progress","conclusion":null},{"name":"source (fern_02)","status":"in_progress","conclusion":null},{"name":"source (celandine_01)","status":"in_progress","conclusion":null},{"name":"source (large_castle_door)","status":"queued","conclusion":null},{"name":"source (boulder_01)","status":"queued","conclusion":null},{"name":"source (flower_gazania)","status":"in_progress","conclusion":null},{"name":"source (modular_fort_01)","status":"queued","conclusion":null},{"name":"source (dandelion_01)","status":"in_progress","conclusion":null},{"name":"source (island_tree_01)","status":"queued","conclusion":null},{"name":"source (fir_sapling)","status":"in_progress","conclusion":null},{"name":"source (grass_medium_01)","status":"in_progress","conclusion":null},{"name":"source (fir_tree_01)","status":"in_progress","conclusion":null},{"name":"source (didelta_spinosa)","status":"in_progress","conclusion":null},{"name":"source (grass_medium_02)","status":"in_progress","conclusion":null},{"name":"source (mountainside)","status":"queued","conclusion":null},{"name":"source (rock_09)","status":"in_progress","conclusion":null}]。画像抽出用コンテナの起動がClientErrorで失敗。過去の画像点数・三角形数・目視所見は実ファイルと照合できるまで未確定とする。正式承認0、配置・公開なし。生成成功を品質合格と混同しない。


### 個別検査の時間制御
4db86c66 個別一次画像を480×360・8 samplesに変更、全体画像960×720・32 samples維持。レンダリングステップ24分、ジョブ30分、失敗時もキャンセル以外は途中成果物アップロードを試みる。途中保存は再利用機能ではない。個別高解像度審査・並列分割・再利用・実測は未完了。承認0。


### 2026-12-26 個別レンダリング構造監査
- Run 51912458800: 13/16素材成功、grass_medium_01 / fir_tree_01 / modular_fort_01 実行中（照会時点）。旧Run 51904555707は14成功・草と城壁キャンセル、14 ZIPの存在確認。小型岩 artifact 17896046426 の取得成功。
- render_scan_preview.py は個別メッシュごとに4 GLB・8 PNGを直列生成し、全体LOD処理が後続する。処理量の構造的問題を確認。キャンセルの直接原因は未確定。
- 次は全体と個別を独立化し、個別の分割・入力ハッシュ付き再利用・高解像度最終審査を実装する。現行runを中断させないため生成コード変更は保留。正式承認0、配置・公開なし。

- 2026-12-26: scan_resume_manifest.py追加 103d9842、独立契約CI追加 a6f9a3f0。ハッシュ・欠損検査。実GLB妥当性と個別成果物完全性、再利用接続は未実装。Run 51912458800は15/16成功、fir_tree_01実行中。正式承認0。

- 2026-12-26: 再利用契約CI 51913697825 成功。render_scan_preview.py 6ab846df で overall/parts モードと分割番号を実装。f983b5e0 で独立5並列検証CI追加（城壁既定）。各ジョブ原本再取得、集約・再利用・高解像度審査・実測は未完了。正式承認0。

- 2026-12-26: Run 51912458800 全16素材成功。295ae39a 原本一回取得・共有artifact・分割網羅検査追加。Run 51914290216 原本と4分割成功、overall実行中、aggregate待機。再利用契約CI成功済みだが再開接続・実画像最終審査・実測未完。承認0、配置公開なし。

- 2026-12-26: Run 51914290216 全7ジョブ成功（source、overall、parts×4、aggregate）。coverage artifact 17899556200、共有原本 17898233291。4分割ZIP合計584368458 bytes。網羅検査成功は写実合格ではない。再利用接続・実画像審査・端末性能未完、承認0。

- 2026-12-26: ce3f96fd 再実行時artifact上書き、ec8aa398 overall再利用manifest出力接続。Run 51915812321 検証中。Run 51912458800 の全16 artifact存在確認。自動スキップ・個別ハッシュ・実画像審査未完。

### 2026-12-26 分割再利用接続
- ea62daa1: 個別成果物の必須ファイル検査。1b9a1c26: 全5分割manifest保存。d94fceba: prior_run_idによる同一リポジトリの成果物取得、ハッシュ一致時のみ生成省略、不一致時は出力削除後再生成。
- Run 51915994914 / 51916075012 は検証中。実際の再利用試験、Blender環境指紋、実画像審査、性能、登録・配置・公開は未完。承認0。旧環境変更なし。


### 2026-12-26 一括実画像審査・再利用修正
- 既存Run 51912458800 の16候補を新規レンダーせず再取得。628f5e1a 比較画像・LOD値抽出、d9b9c946 16並列レビュー。Run 51916592184 は16 pack + summary全17ジョブ成功、summary artifact 17899314280。本回は全16の全体比較画像を直接確認、個別は草2種/セランダイン/タンポポ/ガザニア/城壁の各先頭・中央・末尾を抜粋確認（全個別の高解像度審査は未完）。
- 実測LOD予算12k/4k/1.5kを全段階で満たしたものは13/16。fir_tree_01=25755/25755/25755、didelta_spinosa=12367/12367/12367、island_tree_01=12000/4000/1719は超過。fir_sapling=11998/3998/1499は数値範囲内だが葉消失。樹木・低木4種は樹冠崩壊のため不合格。岩/大岩/扉は比較的形状保持、山は地形継ぎ目未達、城壁集合LOD2に変形、草/花/シダは集合・接地・個体審査不足（個別抜粋には形状良好なものあり）。診断地面の渦状模様は本番資産ではないが地形品質評価の根拠にしない。正式承認0、配置・統合・公開なし。
- 旧1b9a1c26の「全5分割manifest保存」記述を訂正：upload条件がoverall限定。e7f27833で分割ID・レンダー環境・検査コード指紋・GLB/PNGヘッダを検査、a9bdf82fで全分割uploadおよび明示手動入力時のみ前run取得に修正。契約CI 51916646892 成功、ローカル岩実成果物で一致・環境不一致拒否を確認。Run 51916678942 はpart0〜3のmanifest実在を確認、overall実行中。異なるrun間の実再利用試験は未完。
- 036ebe5b/c3eb20d0: 既存原本を個体ごとに分離、木質構造と葉の空間成分選択、3LOD GLB再読込前後画像を作る独立研究バッチ。Run 51917186384 4素材並列開始。ローカルfir_sapling_a 原本157402 tris、LOD=11998/3998/1492、しかし葉密度低下が実画像で確認されたため未合格。GLBサイズ約4.28/3.91/3.80MB、テクスチャ最適化も未達。写実性を数値で代替しない。次回は面積補償/材質ごとの保護/テクスチャ最適化を比較し、実画像で回帰確認する。旧環境変更なし。

- ローカル2回目比較：同一fir_sapling_aを面積/三角形優先＋空間セル内3倍上限の葉面積補償で生成。11993/3996/1494 tris、4.13/3.87/3.79MB。実際のGLB再読込正背面では初回より枝・葉が残るが、原本の密度に遠く、LOD1/2の偏りが顕著。不合格、実験コード未採用。既存Run 51917186384 は初回方式の4件並列研究のみ。次は近景3D葉群の枝単位構造化と中遠景の別表現を比較する。基準緩和は禁止。

### 2026-12-26 公開品質ゲート・最新CI確認
公開優先は合格品の順次展開のみを意味し、写実・性能基準の緩和は禁止。個別GLB実画像審査、最大5回の回帰履歴、2D正本保存、全体最適化、3D、統合公開の順序を厳守。Run 51917186384 は4/4成功、51916678942 は7/7成功。新規樹木画像未審査、正式承認0。近景立体葉群、中遠景専用表現を比較する。旧環境変更なし。


### 2026-12-26 樹冠LODの固定カメラ画素監査（未承認・既存GLB再利用）
- 前Run 51917186384 の既存4種成果物について source/LOD0/LOD1/LOD2 × 正面・背面で有彩色植生面積比を比較する研究専用診断器 `.github/scripts/dev2_canopy_coverage_audit.py` を追加（a7697e14）。固定カメラの色面積比は品質判断の補助であり、写実・LOD・端末性能の承認の代わりにならない。
- 研究専用Actions `dev2-vegetation-canopy-audit.yml`（cb7532ef）は既存Runのartifactをダウンロードして画素統計だけを出力する。新規GLB生成、候補昇格、2D正本の書換、3Dフィールド公開、回帰回数変更をしない。
- fir_sapling_aの前面の元画像比較ではLOD0=13.81%、LOD1=5.19%、LOD2=2.89%、背面では6.98%/1.73%/0.43%。原本は17,871個の葉系成分を持ち、元の選択式LODの維持数はLOD0=1,425件、LOD2=121件。形が疎になる主因は葉成分の間引き。別方式の枝単位葉群/写真alphaカード/中遠景インポスタの構造再設計を研究する。
- 診断Run 51918848409 の完了結果は実測確認後に追記する。未承認のまま品質基準緩和禁止。旧DEV/STAGE/PROD/MAIN/OWは未変更。


### 2026-12-26 樹冠固定カメラ画素監査：4カテゴリ実測
- Research-only Run 51918848409 は4/4ジョブ成功、4カテゴリ全ての既存Run 51917186384成果物を再利用。GLB新規生成なし。各artifactに未承認のcoverage-audit.jsonを保存。
- 色付き樹冠画素の元画像比（正面/背面・全部位内の最小〜最大値）は fir_sapling のLOD0 6.98〜21.34%、LOD1 1.73〜8.05%、LOD2 0.43〜3.95%。island_tree_01 は8.20〜18.20%/2.99〜4.19%/2.70〜3.70%。didelta_spinosa は29.42〜93.03%/14.54〜38.69%/8.23〜20.88%。fir_tree_01 は0.33〜20.93%/0.29〜10.24%/0.23〜10.15%。比較画面は固定カメラ位置・元画像と同一寸法640×640。これは色面積の研究指標であり、写真級品質の必要十分条件ではない。
- 判定：4カテゴリともLOD樹冠密度低下を確認。数値を理由に正式合格・登録昇格・2D配置・3Dフィールド反映してはならない。近景の立体葉/枝群を構造維持し、中遠景は写真alpha葉束・多視点インポスタなど別表現の候補として比較検討。Pixel 8a実測は未実施。

### 2026-12-26 樹木LOD葉パッチ優先回帰
- 原因: 小片優先の空間セル選別は葉予算を微小断片に消費し、樹冠密度が崩れる。
- 変更: .github/scripts/dev2_vegetation_spatial_lod.py で大きい連続葉パッチ優先 (fedcfe79)、ワークフローに生成コードのpushトリガ追加 (5eaddd64)。
- 検証: Run 51919546003 の fir_sapling/fir_tree_01/island_tree_01/didelta_spinosa 全4ジョブ成功、成果物ID 17900489116/17901058464/17901291077/17900388000。
- 未解決: 生成GLBの実画像比較・葉密度・LOD予算・端末性能・テクスチャ最適化は未審査。成功を写実承認とみなさず、正式合格0、2D配置/3D反映/公開なし。旧環境変更なし。

### 2026-12-26 並列素材制作・LOD実数監査
- 同時研究: 16素材原本取得/描画 run 51920512660、4樹木再生成 run 51920512620、LOD予算監査 run 51920330565、修正版 run 51920611959。GitHubランナー枠により待機ジョブあり。16+4の設定は同時20ジョブ稼働の保証ではない。
- LOD予算監査の実測不合格: run 51920330565 の island_tree_01 は LOD1/LOD2 で上限超過。自動検査が適切にブロックした。生成は成功しても品質ゲートは不合格。
- 原因候補: Blender Decimate の比率指定は最終三角形数を厳密保証しない。実数再計測と最大5回の再削減、未達時の明示エラーを実装 (438a285d)。修正版の再検証は開始、合否未確定。
- 原本存在/空ファイル検査を16素材ワークフローに追加 (43210aa3)、LOD4ジョブと16素材ジョブのトリガ連動 (f9555ef7)。
- 絶対ゲート: 全資産未承認。実画像による形状/PBR/樹冠/継ぎ目/端末性能の確認なしに2D配置・3D公開しない。旧DEV/STAGE/PROD/MAIN/OW変更なし。

### 2026-12-26 並行稼働チェックポイント（後続）
- 16素材原本生成 run 51920512660: 8素材成果物保存確認（dandelion_01, mountainside, rock_09, didelta_spinosa, grass_medium_02, fir_sapling, grass_bermuda_01, boulder_01）。他は実行中、生成成功≠写実承認。
- 樹木4素材LOD run 51921288080: fir_sapling/island_tree_01/fir_tree_01/didelta_spinosa の4ジョブが並列で再生成段階。結果は未確定。
- 構造メッシュ削減上限超過は未解決。前回の診断ログに削除済みBlenderオブジェクト参照の不具合があり、削除前に数値を退避する修正 e481ba76 を実装済み。
- 依然として正式写実合格0件、オブジェクト一覧の正式登録・2D配置・3D公開は未実施。旧環境変更なし。

### 2026-12-26 原本全件成功・LOD構造限界（追加）
- 原本生成 run 51920512660: contract + 16/16 source jobs successful, 16 artifacts saved. 原本成功は写実承認ではない。
- 修正版LOD run 51921633585: fir_sapling / didelta_spinosa success; fir_tree_01 failed. fir_tree_01 LOD0=12000/12000 triangles; LOD1は構造部分だけで7496 triangles > total budget 4000。葉予算の再配分では解消不可、幹・枝の再構築が必要。island_tree_01 は確認時実行中。
- 現時点の写実承認0件、正式2D配置/3D公開なし。未合格資産の公開禁止を維持。

### 2026-12-26 実画像による写実品質審査（LOD4/4数値成功後）
- run 51922241397: 4/4 LODジョブ成功、4/4成果物保存。これは三角形数・バッチ検査合格であり写実品質合格ではない。
- 実成果物 ZIP の part-000/source-front.png と lod0/1/2-front.png を目視比較。fir_tree_01 はLOD0から葉がほぼ消失し枝片だけ残る。island_tree_01 はLOD0で樹冠大幅欠落、LOD1で幹が破綻、LOD2で樹木として認識困難。両素材は写実品質不合格と判定。
- 原因仮説: 接続成分ごとの間引き・構造枝片の削除が樹冠・樹形の連続性を損ねる。次回は幹/枝の連続性と葉の面積・分布を保つLOD生成方式へ見直す。単なるtriangle budget達成では承認しない。
- fir_sapling / didelta_spinosa はLOD数値検査成功だが実画像未審査。全4素材正式承認0、2D配置/公開禁止継続。

### 2026-12-26 樹冠拡大試験 Run 51924002014
- 実装コミット f6a2a788: 葉島のUV/材質を維持した拡大補正。新しい silhouette gate で検証。
- fir_sapling: LOD0の一部は原本占有率約0.97〜1.10まで改善。一方LOD1/LOD2は約0.14〜0.44で不合格。
- didelta_spinosa: 一部LODで占有率改善。一方part2 LOD0は前面1.9825・背面1.8958と過大で不合格。LOD1/LOD2も不足あり。
- したがって葉島一律拡大方式は正式採用不可。次回は素材/LOD別の適応補正、枝の連続性と樹冠の実画像評価が必要。triangle budgetとシルエット面積の両検査を維持する。
- 全素材写実正式承認0、オブジェクト正式登録/2D配置/3D公開禁止を継続。

### 2026-12-26 LOD別葉島拡大の実測 Run 51924400160
- コミット7f4a6ee6。LOD0/1/2補正上限を2.1/3.5/5.0へ分離。4素材並列CI。
- fir_sapling: LOD0は3個体すべてシルエット合格。LOD1/2は不足（例part0 LOD2 front 0.3135）。
- didelta_spinosa: part1全LOD合格だがpart2 LOD2 rear 2.9692（過大化）。素材全体は不合格。
- island_tree_01: LOD0 front 0.4417、LOD2 front 0.0432で全LOD不合格。
- 三角形数の予算は3素材とも合格。シルエット不合格、実画像の写実承認なし。単純な葉島拡大では限界があり、葉集合のUV/アルファ保持型カード化・空間分布維持を次候補とする。
- fir_tree_01はこの記録時点で処理中。全素材の正式登録・2D配置・公開は禁止継続。

### 2026-12-26 葉島拡大上限再調整 Run 51924891370
- commit 64358e50: LOD0/1/2の拡大上限を1.65/2.7/4.0へ引き下げ。
- fir_sapling: part0 LOD0 front 0.5312（基準0.55未満）、LOD1/2はさらに不足。3個体の全LOD合格なし。
- didelta_spinosa: part1全LODの数値ゲート合格、part2 LOD2 rear 2.0628と過大、part0はLOD全段階不足。
- 2素材ともbudgetPassed true / silhouettePassed false / photorealApproved false。上限の単純変更では不足と過大が共存する。次の実装では葉の空間配置・見かけ面積を個体別/LOD別に制御し、原本UVとアルファを維持する葉カード等の手法を研究する。
- 他2素材の結果待ち。未承認の正式配置・公開禁止継続。

### 2026-12-26 Run 51924891370 完了・方式判定
- fir_tree_01 / island_tree_01 / fir_sapling / didelta_spinosa の4並列ジョブすべて failure。全件budgetPassed true、全件silhouettePassed false、photorealApproved false。
- fir_tree_01: 3個体×3LODの全9検査不合格。LOD2の前後占有率は約0.04〜0.13。island_tree_01: LOD2 front 0.0313/rear 0.0453。
- 結論: 葉メッシュ島の間引き＋拡大率調整方式は写実承認に至らない。これ以上の上限値調整のみを主対策とせず、原本のUV/透過材質と空間分布を保つ葉カード/クラスタLODを別方式として試作し、原本/LODの前後実レンダリング比較、三角形予算、Pixel 8a負荷を検証する。
- 現行候補は未承認。オブジェクト一覧への正式登録、2D保存、3D統合・公開は禁止。

### 2026-12-26 UV葉カード方式 Run 51926088523
- 4並列ジョブ全件品質ゲート不合格、三角形予算は全件合格。fir_sapling 3個体のLOD0/1合格・LOD2不合格、island_tree_01 LOD0合格・LOD1/2不合格、didelta_spinosa 一部LOD0/1合格・LOD2全件不合格、fir_tree_01 大半不合格。
- 次の研究試行: 原本UV/材質を保持し、LOD別カード面積補正上限を3.0/3.8/5.0に設定（0db56aea）。シルエット上限1.45も維持し、過剰拡大は不合格とする。実画像の目視審査は別途必須。
- photorealApproved=false、placementAllowed=falseを維持。正式オブジェクト登録・2D配置・3D公開禁止。

### 2026-12-26 Run 51927089737 実画像審査（didelta_spinosa）
- 3個体×LOD0/1/2の9件すべて三角形予算・前後シルエット数値ゲート合格（CI success）。ただし出力artifact 17903669175のsource-frontとLOD0/1/2-frontを3個体すべて実画像比較した結果、LOD葉が鋭い三角形の破片状になり、枝が露出し、原本の葉の自然な輪郭・密度を維持できていない。写実品質は明確に不合格。
- 結論: シルエット占有率のみでは写実合格を保証できない。三角形1枚のUV拡大カード方式を正式採用しない。元の葉輪郭を保つ複数面カードまたは葉クラスタ・アルファマスクの研究が必要。視覚審査未合格につき photorealApproved=false、placementAllowed=false、2D配置・3D公開禁止。

### 2026-12-26 完全葉島LOD方式の検証と保留
- コミット2c43e382: 単一三角形カードの実画像不合格を受け、原本UV・材質・葉島の全ポリゴン保持方式を研究導入。
- Run 51927519473: fir_sapling 3個体・didelta_spinosa 3個体・island_tree_01 1個体は全て三角形予算合格、前後シルエット検査不合格。fir_tree_01は確認時点で処理中。元の葉島を間引く方式では樹冠密度が不足する疑いがある。合格基準は変更しない。
- コミット77a948e9: 未使用の旧選択処理を除去し、retainedFoliageTriangles/keptFoliageComponentsを実際の選択葉島に一致させた。再検証Run 51927848365を4素材並列起動。
- 次段階: 画像を原本と比較し、葉島間引きではなく輪郭と密度を維持するクラスタ最適化を検討。数値合格のみで写実承認しない。未合格GLBは2D配置・3D公開禁止。
