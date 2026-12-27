## 2026-12-26 Run 51959122167 実障害と修正
- island_tree_01、fir_sapling の生成失敗原因: clustered_foliage_lodのfinallyでBlenderのjoinによって破棄されたStructRNA Objectにobj.nameでアクセスしReferenceError。e9200500で成功時cleanupを抑止、失敗時は保持済み名称からbpy.data.objects.getで生存確認して削除するよう修正。
- didelta_spinosaは別原因: factor=32までクラスタ統合してもCLUSTER_GLOBAL_BUDGET_UNMET 6007>4000。予算緩和・自動承認は禁止。更なるジオメトリ削減方式が必要。
- island_tree_01 part0 LOD0は11802/12000三角形、前0.6377・後0.6333で数値検査通過。全LOD/実画像合格ではない。
- Run 51959122167のfir_tree_01は確認時点で実行中。全体品質未承認。変更pushによる旧Runキャンセルの可能性に注意。

## 2026-12-26 LOD品質ゲート回帰テストをCIに接続
- e679c359: .github/scripts/test_dev2_lod_failure_summary.py に7件のunittestを新設（正常数値でも未承認、LOD欠落、予算超過、front下限、rear上限、比率欠落、未完了）。
- efc766c8: dev2-vegetation-spatial-lod.yml の各候補ジョブのBlender前にunittest discoverを追加。push監視対象へ診断・テストファイルを追加。実際のCIテスト結果は未確認。
- 既存Run 51958869082は確認時点で4素材ともRebuild independent individuals工程実行中、Artifactはまだ0件。実画像合格、正式配置、公開なし。

## 2026-12-26 新規空間LOD並列検証
- 自動起動Run 51958869082 (head 65d4353a): 4素材 fir_tree_01 / fir_sapling / didelta_spinosa / island_tree_01 の4ジョブ並列実行を確認。確認時点で3素材が再生成工程、didelta_spinosaがソースArtifact取得中。まだ成功・画像合格を主張しない。
- 4a4d9897: .github/scripts/dev2_lod_failure_summary.py がsilhouettePassedフラグだけでなく前後の実測値0.55〜1.45を独立検査するよう変更。欠損値・非数値は不合格。実Runとは別の診断コード変更であり、実行中Runへの適用は次回以降。

## 2026-12-26 空間クラスタLODの実装改修
- 52ea539c / 65d4353a: .github/scripts/dev2_vegetation_spatial_lod.py のclustered_foliage_lodを改修。従来の単一セル粒度でCLUSTER_BUDGET_INFEASIBLE / CLUSTER_GLOBAL_BUDGET_UNMETになる場合、factor=1/2/4/8/16/32で隣接クラスタを段階統合し、実三角形数を再計測。候補の全クラスタを残し、UV/材質を引き継ぐobject_fromを維持。失敗した試行の一時メッシュを削除。全試行失敗なら例外で閉じる。三角形予算/シルエット/実画像合格条件の緩和なし。
- この変更はソースコミット完了。新Runの成功、品質、画像、性能は未確認。承認・2D配置・3D公開は禁止を維持。

## 2026-12-26 LOD横断診断のフェイルクローズ修正
- 933150a4: .github/scripts/dev2_lod_failure_summary.py を実際のrebuild-review.jsonのsilhouetteCoverageRatio形式に整合。各partのLOD0/1/2の欠落を検出し、LOD別固定上限12000/4000/1500と実三角形数を再検証。expectedParts未設定・0・不一致を不合格とする。photorealApproved/placementAllowed/publicationAllowedは常にfalse。
- Run 51949451866の既知の4件失敗は未解消。新スクリプトのCIテスト・GLB画像の実審査・他カテゴリ並列実行・正式配置は未実施。

## 2026-12-26 最新樹冠Run 51949451866 実ログ確定
- head efe61428。4ジョブ全件completed/failure。fir_saplingは生成成功・品質監査失敗、残り3素材は生成中の予算不可能エラーで失敗。4素材とも未承認。
- fir_sapling: LOD1は3個体すべてシルエット数値合格。LOD2 front/rearはpart0 0.4393/0.5443、part1 0.4661/0.5670、part2 0.4894/0.5817で全個体不合格。
- fir_tree_01: part0 LOD0 front/rear 0.2793/0.2976で不合格。CLUSTER_GLOBAL_BUDGET_UNMET 4457>3440。
- island_tree_01: part0 LOD1 front/rear 0.4832/0.4748で不合格。CLUSTER_BUDGET_INFEASIBLE 1924>1350。
- didelta_spinosa: CLUSTER_GLOBAL_BUDGET_UNMET 6517>4000。
- Artifact: fir_sapling=17911739744、fir_tree_01=17912643991、island_tree_01=17912951356、didelta_spinosa=17912293858。存在確認済み、ZIP画像の目視審査は今回未実施。
- 診断: 空間クラスタを保つだけではLOD予算と密度を両立できない。アルファ/UV/材質の実証なしにカード化しない。新規表現の試作と多視点実画像審査が必要。旧環境・良品・2D正本は未変更。

## 2026-12-26 Run 51943279038 再監査と読取専用診断
- 旧Run 51943279038 (head 2b5afa06): fir_tree_01 / fir_sapling / island_tree_01 / didelta_spinosa の4ジョブはすべて completed/failure。Blender生成ステップは4件成功、LOD品質監査ステップは4件失敗。全4件でbudgetPassed=true、silhouettePassed=false。
- 代表値: fir_tree_01 part2 LOD2 front/rear=0.2482/0.2424、fir_sapling part2 LOD2=0.5016/0.5051、island_tree_01 part0 LOD2=0.3801/0.3745、didelta_spinosa part2 LOD2=1.4367/1.4912。許容0.55〜1.45に対して不合格。
- 成果物ID: fir_tree_01=17910606468、fir_sapling=17910591541、island_tree_01=17909753307、didelta_spinosa=17909904936。artifact存在は確認したが今回ZIP内のPNG/GLBは未展開・未目視審査。
- 10eece93: .github/scripts/dev2_lod_failure_summary.py を新設。複数のrebuild-review.jsonを読み取り専用で横断要約し、予算/シルエット/完了フラグの不合格を非ゼロ終了で返す。写実承認は常にfalse。新スクリプトのCI実行は未確認。
- 根本課題は葉の空間分布・材質/UV/アルファを維持した樹冠LOD再構成。倍率のみの調整は解決策としない。最新の別Run 51949451866と現行実装は本旧Runと混同しない。未承認GLBの2D配置・3D公開禁止。

## 2026-12-26 共通GLB品質の独立単体テスト
- 13dc5544: .github/scripts/tests/test_dev2_glb_structure.pyを新設。Blenderを起動せずASTでglb_structure関数を抽出し、スキン/ジョイント/アニメーションチャンネル/モーフターゲットの計数、空データ、破損ヘッダー拒否をテスト。
- 18b9e57b: dev2-glb-structure-tests.yml新設。dev2-objectsへの関連ファイルpushで軽量unittestを実行。ワークフロー新設直後のrun取得は0件でありCI成功未確認。
- 樹木LOD Run 51949451866は確認時4ジョブin_progress。共通品質バッチのBlenderレンダリング、実画像審査、承認/2D/3D/公開は未完了。

## 2026-12-26 人物GLBのジョイント・モーション・モーフ構造検査
- 50225603: 共通品質バッチの原本/候補GLB構造比較を強化。skins[*].joints、animations[*].channels、mesh primitive targetsの件数配列を比較し、不一致をGLB_ROUNDTRIP_STRUCTURE_LOSSで失敗扱い。件数一致は意味的同一性の証明ではない。
- 樹木Run 51949451866の4ジョブは確認時in_progress。完了・合格・写実承認の主張は不可。
- Blenderでの実行検証、4視点実画像評価、5回の人間確認回帰、2D配置/3D公開は未完了。

## 2026-12-26 樹木4ジョブ並列CIとGLB構造保護
- 樹木LOD Run 51949451866: 確認時 fir_sapling/fir_tree_01/didelta_spinosa/island_tree_01 の4ジョブがin_progress。結果未確定、旧Run 51947681987の失敗を成功扱いしない。
- 10456721: dev2_universal_quality.pyにGLB JSONチャンク検査を追加。原本と再出力候補のmeshes/skins/animationsの件数を比較し、減少時はGLB_ROUNDTRIP_STRUCTURE_LOSSで失敗。materials件数は診断のみ。
- 件数比較は骨格・モーションの意味的同一性や再生品質を保証しない。Blender実行/画像/CIでの再検証は未実施。写実承認/2D配置/公開は未実施。

## 2026-12-26 樹冠セルのメッシュ生成アルゴリズム刷新
- efe61428: dev2_vegetation_spatial_lod.pyのobject_fromを「元bmesh全体コピー→不要頂点削除」から「選択された連結成分の頂点・面のみを新規bmesh構築」に変更。面ごとの材質インデックス・smooth・UVを転写し、原本の材質スロットを維持。計算量を削減する狙い。
- 元メッシュにUV以外のカスタム属性・頂点カラー等がある場合の転写は未対応。Blender実行、画像比較、性能実測は未検証。写実品質基準・未承認ゲートは維持。
- 前回Run 51947681987はfir_sapling/didelta_spinosa失敗、island_tree_01/fir_tree_01キャンセル。現コードのCI再検証が必要。

## 2026-12-26 樹冠LOD2倍率回帰の実装
- Run 51947681987: island_tree_01/fir_tree_01は最終的にcancelled、fir_sapling/didelta_spinosaはfailure。前者を生成中と扱わない。
- f7145a4e: fir_saplingのLOD2個体別拡大倍率を実測シルエットから1.272/1.220/1.156倍へ調整。front/rear合格下限0.55、三角形予算、3D占有率基準は維持。
- 変更後のActions実行・画像評価は未検証。didelta_spinosaのLOD1 6515>4000は未解消。未承認の正式配置・公開は禁止。

## 2026-12-26 樹冠LOD回帰フィードバックの保存
- Run 51947681987: fir_saplingの3個体LOD2は三角形予算合格、シルエット不合格。実測front/rearは個体0=0.3400/0.4080、個体1=0.3694/0.4509、個体2=0.4119/0.4967。下限0.55は維持。
- 98a924a6: 不合格LODの現行倍率、推奨次回倍率、前後視点の不一致、実測比をlodN-scale-feedback.jsonに出力。次回の倍率調整用診断であり自動再試行・合格ではない。
- didelta_spinosaはLOD1で6515>4000の予算超過。island_tree_01/fir_tree_01は確認時生成中。樹冠の根本的な軽量表現は未完成。未承認資産の正式登録/2D/3D/公開は禁止。

## 2026-12-26 共通品質成果物の厳格な実体検査
- 5c816301: dev2-universal-quality.ymlで各候補のfront/back/left/right PNGが非空、candidate.glbが非空、quality-review.jsonのcandidateBytesと実ファイルサイズが一致することを検証。品質未承認ゲートは維持。
- 樹冠LOD Run 51947681987は確認時3種進行中、didelta_spinosaは6515>4000で不合格。生成中の樹冠コードは変更せず。
- 4分割共通品質バッチのCI成功、実画像の人間/ChatGPTによる目視合格、5回改善ループは未実施・未達。公開・2D配置不可。

## 2026-12-26 共通品質の画像証拠・サイズ・境界監査
- 7e93091c: dev2_universal_quality.pyに原本/候補GLBバイト数、容量比、ワールド座標のAABB、品質ゲート別JSONを追加。front/back/left/rightの4枚PNG存在を検証し、不足時はFOUR_VIEW_RENDER_INCOMPLETEで失敗。写実審査は常にfalse、正式配置/公開不可。
- 樹冠LOD Run 51947681987は確認時3ジョブ進行中、didelta_spinosa不合格。共通バッチのActions実行検証は未実施。画像生成コードがBlender実機で動作することは未確認。

## 2026-12-26 共通品質バッチ4分割並列化
- eddd869a: dev2-universal-quality.ymlをmatrix.shard=[0,1,2,3]、fail-fast:falseで4ジョブ並列化。入力GLBのソート順インデックスを4で剰余分配し、shard固有名で未承認成果物を保存。GLBが4件未満の場合の空shardを許容。
- 各shard内は逐次・失敗隔離、全ジョブの実画像とレポートは未承認。実際のworkflow_dispatch成功・性能向上は未検証。
- Run 51947681987の樹木3種は確認時進行中、didelta_spinosa不合格。樹冠スクリプト変更による実行中ジョブのキャンセルは避けた。

## 2026-12-26 全GLB品質候補の失敗隔離
- 66f6f009: dev2-universal-quality.ymlのGLBループをfail-isolatedに変更。個別Blender生成失敗後も残りの全GLBを処理し、全件終了後に失敗数>0でジョブ失敗。upload-artifact(if:always)により生成済み診断結果を回収可能。並列実行そのものではなく逐次処理の失敗隔離である。
- 樹冠LOD Run 51947681987は確認時3種進行中、didelta_spinosaは6515>4000で不合格。実行中Runのキャンセルを避け、樹冠生成スクリプトは変更していない。
- 共通品質バッチは未実行・未承認。品質改善の5回反復と実画像審査は未完成。正式登録/2D/3D/公開禁止。

## 2026-12-26 並列回帰・共通品質診断の非破壊化
- Run 51947681987: didelta_spinosa CLUSTER_GLOBAL_BUDGET_UNMET 6515>4000で不合格、他3種は確認時Rebuild independent individuals進行中。樹冠LODは別ワークフローのため実行中コードを変更せず結果回収を優先。
- b644659f: 全カテゴリ共通品質候補バッチで無条件の面法線再計算を撤去し、looseEdges/nonmanifoldEdges/degenerateFacesを記録。既存の意図的な法線・UV・リグ・材質を保護し、破壊的補正はレビュー後に限定。
- 新共通バッチのActions実行・4方向画像の実検証・写実合格は未実施。全候補未承認、2D配置・3D反映・公開禁止。

## 2026-12-26 全カテゴリ共通品質バッチ・4方向実画像レビュー拡張
- 8424f224: 全GLB共通候補生成器に正面/背面/左右の512px EEVEE画像出力、UV/マテリアル欠落診断、三角形数、骨格/アクション一覧を追加。候補GLBはレビュー用カメラ/照明生成前に出力し、原本とアニメーションを保持する方針。
- 実画像出力は機械的な品質評価の証拠であり写実合格ではない。5回の原因別自動改善、写真PBR自動補修、ChatGPTによる毎回の実画像審査、Pixel 8a実機FPS検証は未完成。workflow_dispatchは未実行。品質基準緩和禁止、正式登録/2D配置/公開は禁止。
- 研究対象の樹冠LODと共通品質バッチは独立し、研究用CIの成果を正式登録に流さない。

## 2026-12-26 全カテゴリ共通GLB品質候補バッチ初版
- 7861008e: .github/scripts/dev2_universal_quality.py。GLBのメッシュ有無・非有限頂点を検査し、法線方向の再計算、原本を変更しないcandidate.glbとquality-review.jsonを出力。
- 255de1a8: .github/workflows/dev2-universal-quality.yml。workflow_dispatchで指定した既存Runの未承認artifactから全GLBを抽出し、順次候補生成・未承認ゲート検証・artifact保存。カテゴリに依存しないため樹木/草/花/岩/道路/水/建物/家具/人物を入力可能。
- 初版は品質改善の基盤であり、写真PBR再生成・骨格補正・形状再構築・複数視点レンダリング・自動5回回帰・ChatGPT実画像審査は未実装。GLBを読み込めることと写実合格は別。workflow_dispatch実行と成果物検証は未実施。
- 全候補photorealApproved=false, placementAllowed=false, publicationAllowed=false。オブジェクト一覧→個別実画像合格→2D保存→3D反映を厳守。旧環境は変更しない。

## 2026-12-26 空間クラスタ予算再配分
- Run 51947256441: didelta_spinosa CLUSTER_REDUCTION_UNMET 235>120、fir_sapling CLUSTER_REDUCTION_UNMET 29>2を実ログで確認。個別クラスタの比例予算とBlenderの削減可能下限が不一致。
- 04ae078d: 個別クラスタ超過で即失敗する判定を撤去し、全クラスタの実三角形数を合算。全体予算超過時は最大クラスタから追加削減、なお超過する場合はCLUSTER_GLOBAL_BUDGET_UNMETで停止。全体予算・シルエット・写実品質の基準は緩和しない。
- 最新Runの成功・実画像合格は未確認。未合格候補の正式登録・2D配置・公開は禁止。

## 2026-12-26 空間クラスタ初回実行の確定エラー
- Run 51947256441 didelta_spinosa（job 160610996343）でBlender 5.0.1の実行後CLUSTER_REDUCTION_UNMET: (-8,-1,15): 235>120を確認。各クラスタの比例予算120三角形に対して削減下限235三角形が残った。原理的にはクラスタ間の余剰予算再配分または表現変更が必要。
- 当該Runの他3素材は同時並列実行中のため、検証をキャンセルするコード変更は保留。artifact 17912215648は生成されたが実画像合格ではない。
- 品質閾値を緩和せず、未合格候補の正式登録・2D配置・公開は禁止。

## 2026-12-26 空間クラスタ葉LOD生成の初回実装
- 1674962a: LOD1/LOD2の葉を16分割座標の占有セルごとにグループ化。各クラスタに最低三角形数を割り当て、元の面数に比例した残余予算を配分。各クラスタを独立簡略化後に結合。削減不能時はCLUSTER_BUDGET_INFEASIBLE/CLUSTER_REDUCTION_UNMETで停止し、葉セルの丸ごと破棄をしない。
- LOD0は従来の葉面簡略化+全体削減を維持。clusterReduction診断をJSONに出力。
- 本実装は研究候補。Blender実行・実画像の写実合格・実機性能は未確認。特にクラスタ数が多いモデルでは予算不可能となる可能性がある。未合格品の登録・2D配置・公開は禁止。

## 2026-12-26 樹木LOD CIの滞留対策
- 96a5d9fb: dev2-vegetation-spatial-lod.ymlにbranch別concurrency/cancel-in-progressを追加。古いコードの4素材並列Runが新しい実験を待たせる問題を抑制。実行中の旧Runもキャンセルされ得るため、途中成果物を失うリスクあり。
- 変更前のRun 51946667933/51946747697は実行中、51946817850は全4ジョブqueuedを確認。設定後のキャンセル動作・新Runの完了は未確認。
- 葉面先行簡略化の実画像品質、樹冠密度、実機性能は未合格・未検証。正式配置・公開禁止。

## 2026-12-26 葉面先行簡略化の研究実装
- 83be5b5b: simplify_leaf_surfacesを追加。葉島を削除せず、1度以内の共平面面をDISSOLVEし、MATERIAL/UV/SHARP境界を保護してから全樹冠COLLAPSEへ進める。before/after trianglesを診断記録。
- 目的は既存葉パッチの空間分布を残して三角形削減すること。未検証の研究候補であり、実画像合格・Pixel 8a性能改善の主張はしない。
- 原本と合格済み資産を保護し、未合格候補のオブジェクト一覧正式登録・2D配置・公開は禁止。

## 2026-12-26 樹冠占有率の母集団修正
- 42de48fa: 3D占有率の原本母集団を木全体（幹・枝を含む）から葉メッシュのみへ修正。LOD葉メッシュとの比較条件を一致させる。作業用葉オブジェクトは計測後に削除。
- Run 51946667933は確認時4ジョブともqueued。新コードの実行・品質合格は未確認。
- この修正は診断の妥当性改善であり、樹冠再構成アルゴリズム自体の完成ではない。未承認候補の配置・公開は禁止。

## 2026-12-26 樹冠3D占有分布ゲート
- 6e3c3633: canopy_occupancyを追加し、正面/背面2Dシルエットとは独立に8^3空間セル占有率を測定。LOD1/2でソース占有セル保持率0.55未満はCANOPY_3D_OCCUPANCY_REGRESSIONとして停止。
- 3D占有率は造形品質の代用ではなく、樹冠消失を検出する追加ゲート。現実装は原本メッシュ全体を母集団とするため、木材と葉の厳密な分離評価は今後の課題。
- 新コードのCI成功、実レンダリング画像合格、Pixel 8a実機性能はいずれも未確認。正式登録・配置・公開は禁止のまま。

## 2026-12-26 LOD単位チェックポイント
- 1b215849: 各パーツ開始時にsource情報を記録し、LOD0/LOD1/LOD2の各画像・GLB診断後にrebuild-review.jsonを原子的に保存。長時間レンダリング中の故障原因をパーツ単位より細かく特定可能にした。
- 部分結果はcompleted=false、CI品質ゲートで不合格。GitHub Actionsのartifactアップロードが実行されない強制終了では回収できない。
- 葉クラスタの写実品質改善は未完。品質基準維持、正式配置・公開禁止。

## 2026-12-26 中途結果の品質ゲート
- 56df16e9: workflowのLOD品質監査にcompleted=trueとexpectedParts==parts.lengthを追加。途中保存されたJSONは監査上不合格として扱い、正式登録・2D配置・公開へ進めない。
- CI複数Runがキュー滞留中。予備診断高速化（384px/4samples）の実測結果は未確定。低サンプルのシルエット閾値通過は写実画像合格を意味しない。
- 葉クラスタ再構成は未実装。写実合格品のみ正式導線へ進める方針維持。

## 2026-12-26 予備シルエット診断のCycles試行数削減
- 8c501f27: --cycles-samplesを追加（4/8/12/24、既定4）。
- 98e06998: CI予備診断は384px×4samples。従来640px×12samples比、画素×サンプルの理論処理量は約12%（実時間保証なし）。
- 低サンプルはアルファ境界・影・微細な葉のシルエット比に影響し得る。最終写実承認は高解像度・高サンプル画像で別途実施。未合格品の公開禁止。

## 2026-12-26 LOD診断レンダリングの負荷削減
- 8d588b5c: 診断画像解像度を--render-size (256/384/512/640)で切替可能にし、レンダースレッド2を明示。
- b8ab92a1: 4素材並列のCIで384pxを指定（旧640px比、画素数36%）。これはシルエットの予備診断のみ。写実承認時は高解像度の実画像を別途確認し、判定基準を緩和しない。
- 既存のRun 51945923221は旧設定で起動。新しいpush起動Runの成否と品質は未確認。

## 2026-12-26 長時間LODジョブの途中結果保存
- 4c887812: dev2_vegetation_spatial_lod.pyにsave_checkpointを追加。処理開始時・各パーツ終了時にrebuild-review.jsonを原子的に保存し、完了フラグと期待パーツ数を明示。最終保存時にstorageAndRuntimeMetricsを付加。
- GitHub Actionsのupload-artifactが実行される場合のみ途中成果物を回収可能。ジョブ強制終了では保証しない。未承認・配置禁止は維持。
- Run 51944982824は3素材failure、fir_tree_01生成中（確認時点）。

## 2026-12-26 LOD不合格の追加実測と安全側停止
- Run 51944982824: island_tree_01 LOD1 front 0.0258、LOD2 0.0166。fir_saplingの3パーツはLOD1 front 0.1724/0.1904/0.1913、LOD2 0.1439/0.1523/0.1548。いずれも合格下限0.55を大幅に下回る。
- 9bb559ac: ポリゴン予算超過時に葉島を削除する空間フォールバックを禁止。CANOPY_PRESERVATION_BUDGET_CONFLICTとして不合格停止。品質を犠牲にして予算を通す動作を防止。
- 葉クラスタ再構成の実装・画像確認は未完。未合格品の登録・配置・公開禁止。

## 2026-12-26 容量と描画負荷の分離計測
- 098cf952: dev2_vegetation_spatial_lod.pyのrebuild-review.jsonにstorageAndRuntimeMetricsを追加。入力ファイル合計bytes、LOD別GLB bytes、三角形数、予算・シルエット判定を記録。
- GLB容量はGPUテクスチャ展開後メモリやPixel 8aのFPSを意味しない。実機性能は未検証。写実画像承認も別ゲート。
- 研究用成果物のみ。未合格品の登録・配置・公開なし。

## 2026-12-26 樹冠前処理の不合格・ロールバック
- Run 51944982824 / didelta_spinosa: part0 LOD1 front 0.3079、LOD2 front 0.1151（合格下限0.55）。LOD2の保持セルは25/158。part1 LOD2 0.3092、part2 LOD2 0.5127。空間分散の前処理は葉の密度を著しく破壊。
- d60665cc: 211b9909で追加した事前の葉間引きを撤回。後段フォールバックは残るが品質合格ではない。
- 新たな葉クラスタ生成・実画像審査が必要。未合格品は配置・公開禁止。

## 2026-12-26 空間分散初版の成果物実測
- Run 51944741797: island_tree_01とdidelta_spinosaがfailure。成果物artifact 17911106433 / 17909864682を取得しrebuild-review.jsonを解析。
- island_tree_01 part0: LOD1 front/rear 0.4896/0.4827、LOD2 0.3800/0.3744（0.55下限未達）。
- didelta_spinosa part0: LOD1 0.4417/0.4512、LOD2 0.4171/0.4235。part1 LOD1 0.4869/0.4580、LOD2 0.4660/0.4575。part2 LOD2 rear 1.4912（1.45上限超過）。
- didelta part0は空間分散保持セル124/124でもLOD1/2の投影面積不足。単なる分散間引きは写実合格に不足。画像審査と新Run 51944982824の比較は別途必要。
- すべて未承認、2D配置・3D公開なし。

## 2026-12-26 樹冠LOD1/2空間分散の前処理化
- 211b9909: 従来はdecimate後の予算超過時にしか動かなかったtrim_foliage_spatiallyを、LOD1/2かつ葉アイランド32個超・予算超過時の前処理に変更。UV/マテリアルを維持し、各セルへ葉を分散保持する研究方式。
- Run 51944741797: 4素材ジョブ全てin_progress（確認時）。このRunは前版a37314e9のもので、211b9909の改善効果はまだ含まない。
- 数値ゲート・実画像審査は維持し、未合格GLBの正式配置・公開は禁止。

## 2026-12-26 island_tree / fir_sapling 実画像審査
- 旧Run 51943876957のartifact 17910822098 (island_tree_01) / 17910756737 (fir_sapling) をダウンロードし、source・LOD0・LOD1・LOD2の正面PNGを原本比較。LOD1/2では葉が脱落し、枝が露出するため写実不合格。
- island_tree_01 part0: LOD0 front 0.6210/rear 0.6164; LOD1 0.4895/0.4827; LOD2 0.3800/0.3744（許容0.55〜1.45）。
- fir_sapling part0 LOD1 0.5374/0.5608、LOD2 0.5360/0.5668。part1 LOD2 0.5332/0.5537、part2 LOD2 0.5016/0.5051。
- 新方式Run 51944741797は4素材ジョブin_progress（確認時）。旧画像と新画像を混同しない。新方式の実画像合格は未確認。
- 構造監査Run 51944425504は6カテゴリ全success。構造監査成功は写実品質合格を意味しない。

## 2026-12-26 樹冠空間分散LOD修正
- a37314e9: Blender LOD生成器にtrim_foliage_spatiallyを追加。decimate/DISSOLVEで予算超過の場合、葉アイランドを8x8x8セルで分散保持し、残存セル数・アイランド数を診断記録。従来のcoverage/cost順の一括削除を代替。
- 研究候補であり写実品質合格ではない。UV/マテリアル保持、カード生成なし、三角形数とシルエットのゲートは従来通り。新Runの成功・実画像審査は未確認。
- 未合格GLBのマスタ承認・2D配置・3D公開は禁止。

## 2026-12-26 GLB accessor境界と樹木LOD並列確認
- 6162b703 / 41e916a3: dense accessorのcomponentType/type/count/byteOffset/byteStrideから必要バイト長を計算しbufferView範囲外をhard failureにする。特殊な小サイズMATは誤判定回避のため保留。
- 9425ebaa: 不正accessor境界の回帰テストを追加。新CI成功は未確認。
- 樹木LOD Run 51943876957: island_tree_01、fir_sapling、didelta_spinosaはシルエット回帰でfailure、fir_tree_01はin_progress（確認時）。葉カードはAlpha未検証で生成不可。
- Run 51944135159: 6カテゴリ監査は全ジョブsuccess。新しい構造監査の成功とは区別する。
- 実画像写実品質合格、マスタ承認、2D配置、3D公開は未実施。

## 2026-12-26 GLB bufferView境界監査
- 28f9381c: GLB bufferViewのbuffer索引、byteOffset、byteLengthが宣言されたbuffers[].byteLength内に収まるか検査し、範囲外を構造不良として拒否。
- 35f9c938: 範囲外bufferViewの回帰テスト追加。新コードのCI成功は未確認。
- Run 51944135159は6カテゴリ全ジョブsuccess（旧版）。樹木LOD Run 51943876957ではdidelta_spinosaがシルエット不合格、他3件実行中（直近確認）。
- GLB構造監査成功は写実品質承認ではない。未合格モデルの配置・公開禁止。

## 2026-12-26 didelta_spinosa実画像審査（Run 51943876957）
- artifact 17910322252のrebuild-review.jsonおよびpart-000/001のsource/lod0/lod1/lod2正面PNGを実際に比較。LOD1/2は葉が著しく脱落し枝だけの不自然な外観。写実不合格。
- 3パーツのdiff/normal/rough画像サンプルは全てalpha min=max=1.0、透明サンプル率0。葉カードの透過マスクが未検証でありカード生成禁止。
- silhouette part0 LOD1 front 0.4517, LOD2 front 0.4796; part1 LOD1 front 0.4869, LOD2 front 0.4876。part2 LOD2 rear 1.4912。許容0.55〜1.45に不合格。
- Run 51944065315の6カテゴリ監査は全ジョブsuccess。ただしtrees artifact 17911120020はinspected=2, evidenceGaps=2, missingRecipe=true, photorealQualityVerified=false。自動承認不可。
- 樹冠の再構成は葉密度・枝との接続を保持する別方式を要する。未合格資産のマスタ承認・2D配置・公開は禁止。

## 2026-12-26 並列監査実績と道路成果物の確認
- Run 51944065315: roads/vegetation/water/rock_mountain/other_terrain の5ジョブsuccess、trees実行中（確認時）。
- Run 51944135159: 6カテゴリ全ジョブqueued（確認時）。樹木LOD Run 51943876957は4ジョブin_progress。
- roads成果物17910413480のroads.jsonを実際に解析: inspected=5、hashMismatch=0、structuralIssues=0、evidenceGaps=1、photorealQualityVerified=false。
- FIELD_GUARDRAIL_001のcandidate.glbはTEXTUREPRESENT_NOT_VERIFIED。未承認を維持し、個別GLB実画像/PBR品質合格まで2D配置禁止。

## 2026-12-26 GLBバイナリ容量監査と並列Actions
- 5962e409: GLBのBINチャンク実容量がbuffers[].byteLength合計に満たない場合、DECLARED_BINARY_LENGTH_EXCEEDS_PAYLOADをhard failureとする。
- 75cf31cc: 破損GLBの回帰テスト追加。
- Run 51944065315: 6カテゴリのジョブ全てin_progress（確認時）。Run 51943876957: 4樹木ジョブ全てin_progress（確認時）。最新コードのCI成功・写実画像合格は未確認。
- 未合格GLBの2D配置・3D公開は引き続き禁止。

## 2026-12-26 並列GLB構造監査強化
- f3e60f09: GLBのbuffers[].byteLengthが正数なのにBINチャンクが存在しない場合、REQUIRED_BINARY_PAYLOAD_MISSINGをhard failureとして報告。全6カテゴリ共通のread-only監査。
- bb1b28f1: 上記欠落を検出するユニットテスト追加。新Actions Runは確認時未検出で、CI成功は未確認。
- 樹木Run 51943876957は4素材とも確認時in_progress。実画像合格・配置・公開は未実施。

## 2026-12-26 継続実行: Alphaサンプリング上限修正
- Run 51943279038再確認: fir_sapling/island_tree_01/didelta_spinosa failure、fir_tree_01 in_progress（確認時）。
- 0c76f94a: .github/scripts/dev2_vegetation_spatial_lod.py のRGBA実ピクセル診断を4096点上限に固定。既存のアルファ有無診断のメモリ/処理量を制限。新Runの検証・画像審査は未実施。
- 樹冠LOD再構成方式・独立カテゴリの追加生成は未実施。写実合格・配置・公開の状態に変更なし。

## 2026-12-26 追加並列調査とAlphaピクセル診断
- Run 51943279038: island_tree_01 はfailure確定、fir_sapling/didelta_spinosaもfailure、fir_tree_01は再確認時in_progress。全素材未承認。
- 1a5dda84: RGBA画像のAlpha値を最大約4096点抽出しmin/max/透明サンプル率を診断ログに追加。画像のAlphaチャネルだけで葉マスク有効と認めず、カード生成禁止を維持。新コードのCI結果は未確認。
- 独立カテゴリ監査ワークフローを調査。現在6分類のみで、建造物・家具・人物は監査グループ未定義。根拠なしにmatrixへ追加せず、分類と専用監査を設計する必要がある。
- 今回は新規GLB生成・実画像審査・独立カテゴリのActions起動・2D配置・公開を実施していない。

## 2026-12-26 Run 51943279038 再監査・アルファ診断強化
- GitHubジョブ確認時点: fir_sapling (160598494335) failure、didelta_spinosa (160598494636) failure、island_tree_01 (160598494632) in_progress、fir_tree_01 (160598494712) in_progress。後二者の最終結果は未確認。
- 前二者のログでは各パーツ uvLayers=1、画像diff/normal/roughnessあり、Principled BSDF Alphaへの入力リンクは空。双方LOD1/LOD2のシルエット回帰で失敗。Alphaリンクなしだけで画像ファイルのアルファ有無は断定できない。
- 原因: 単純な葉面削減/拡大では投影密度が保持されない。葉カードの有効な透明マスク・UV対応・実画像の証拠が不足。
- 修正: .github/scripts/dev2_vegetation_spatial_lod.py の診断に各画像のチャネル数、alphaInputConnected、alphaMaskValidated=false を追加（commit 23895d48）。候補の自動承認・カード生成は引き続き禁止。
- 検証: 既存Runのログ確認のみ。新コミットのActions再検証、Artifact PNGの今回の目視確認、GLBの写実審査、Pixel 8a性能確認は未実施。全素材未承認・2D配置/3D公開禁止。
- 次工程: 新コミットで診断Run実行→RGBA実ピクセルのマスクとUV領域確認→不透明ソースなら元の葉ジオメトリを使うクラスタ再構成を別候補で検証→原本/LOD0/1/2の正背面実画像を目視審査。独立カテゴリは既存並列監査の成果物から順に検証し、合格資産のみ正式経路へ進める。

## 2026-12-26 樹冠カード化の前提条件監査
- `2b5afa06`: 各GLTF個体のUV層、材質、画像テクスチャ、Principled BSDF Alpha入力接続を `LOD_FOLIAGE_CARD_FEASIBILITY` と `rebuild-review.json` に出力する研究用監査を追加。透明度の裏付けがない単純な四角板は不透明な板になるため自動生成しない。`cardGenerationPermitted:false` を固定し、実画像と権利・UV・アルファの検証が済むまで正式化しない。
- 現在の樹冠拡大方式は未合格。研究バッチでの画像生成・品質検査と、オブジェクト一覧→個別GLB審査→2D保存→3D表示の承認経路を厳守。

## 2026-12-26 Run 51942877727 パーツ別倍率検証結果と方式転換判断
- island_tree_01: LOD1 front/rear 0.4896/0.4828、LOD2 0.3799/0.3744で失敗。fir_sapling: パーツ0 LOD1 0.5374/0.5608、LOD2 0.5360/0.5668、パーツ2 LOD2 0.5016/0.5051で失敗。didelta_spinosa: パーツ0 LOD1 0.4517/0.4609、LOD2 0.4796/0.4852、パーツ2 LOD2 1.4367/1.4912で失敗。fir_tree_01 は確認時実行中。
- 葉パッチの一律/パーツ別拡大のみでは樹冠の密度と形状を両立できない。倍率の再試行を主解決策とせず、実際の葉のUV/アルファを保持するクラスタカード/樹冠インポスタの設計と実レンダリング比較に切り替える。未合格・未承認・正式登録/2D配置/公開不可。シルエット数値の合格だけでも写実合格としない。

## 2026-12-26 パーツ別樹冠LOD補正研究
- Run 51942544076: island_tree_01 LOD1 front/rear=0.4649/0.4575、LOD2=0.3387/0.3326。fir_sapling パーツ2 LOD1合格だが他LOD不合格。didelta_spinosa パーツ2 LOD2=1.4853/1.5358で上限超過。fir_tree_01 は当該時点実行中。
- `6e24ecc8`: 診断値から island_tree_01/fir_sapling/didelta_spinosa のパーツ別LOD1/LOD2葉パッチ拡大倍率を研究用設定に反映。過大倍率が不自然な葉の造形を生む可能性があり、実画像確認必須。三角形数/シルエット/写実品質の閾値は緩和せず、未合格素材の正式登録・2D配置・公開は禁止。

## 2026-12-26 Run 51941880184 樹冠パッチ拡大実験
- island_tree_01 LOD1正面 coverageRatio 0.3973→0.4648、LOD2 0.2872→0.3386（なお下限0.55未達）。fir_sapling パーツ2 LOD1のみ数値合格。didelta_spinosa パーツ2 LOD2は前後1.4853/1.5358で上限1.45超過。一律倍率は素材/パーツごとに過不足がある。
- `cde2aa9e`: 各パーツ・LODの正面/背面比から追加倍率の診断値を出力する研究用ログを追加。実際の倍率自動適用・合格閾値変更は行わない。実画像品質未承認・正式登録/2D配置/公開禁止。

## 2026-12-26 樹冠LOD投影面積補償の研究
- `2c0f3939`: LOD1/LOD2の葉パッチを連結島の重心周囲でそれぞれ1.35倍/1.65倍に拡大する実験コード。大きな連結島は対象外とし、既存UV/材質・三角形数を維持。葉の見た目が不自然になる可能性があるため写実合格を意味しない。
- Run 51940788947 は4素材とも失敗。前回 island_tree_01 の実画像ではLOD0も写実不合格。新方式の正面/背面画像を審査するまで正式承認・2D配置・3D公開を禁止。

## 2026-12-26 island_tree_01 実画像審査（Run 51940788947）
- Actions artifact `unapproved-spatial-lod-island_tree_01`（ID 17909925225）を取得し、source/LOD0/LOD1/LOD2の正面・背面PNGを並べて実目視審査。LOD0でも樹冠密度が顕著に減り、LOD1で枝の露出が増え、LOD2では樹冠がほぼ消失。**LOD0含め写実品質不合格**。数値上のLOD0 silhouettePassed:true は品質承認ではない。
- 原因：ソース1599403三角形からLOD0約11802、LOD1約3931まで削減すると、葉片の表面積・不透明ピクセル密度を維持できない。単純なCOLLAPSE/葉島削除の継続では改善困難。次工程はUV/材質のある葉の外観を保持した専用樹冠LOD（アトラス付きカード/クラスタ化、角度別比較）を研究。各LOD正面・背面実画像を必須とし、品質閾値緩和・承認・2D配置・公開を禁止。

## 2026-12-26 Run 51940788947 三角形予算改善
- `343a401e` 実三角形換算の修正後、fir_sapling（3パーツ）、island_tree_01（1パーツ）、didelta_spinosa（3パーツ）はすべて `budgetPassed:true`。ただしLOD1/2の樹冠シルエット不合格が残る。fir_tree_01は確認時実行中。
- 品質閾値は維持し、見た目の回復は未達。樹冠の輪郭と投影面積を保持する別方式の研究および実画像審査が必要。未承認GLBの正式登録・2D配置・3D公開はしない。

## 2026-12-26 樹木LOD 実三角形数修正
- `343a401e`: DISSOLVE後の多角形を単なる1面として数えていた葉島削減フォールバックのコストを、`sum(max(1, len(face.verts)-2))` に変更。三角形予算超過の一因を修正。LOD1/2のシルエット比は前Runで island_tree_01 が約0.28～0.40、fir_saplingが約0.29～0.51で、合格下限0.55未達。形状再構成と実画像審査が別途必要。未承認・2D配置禁止。

## 2026-12-26 Run 51940083878 並列途中結果
- island_tree_01 と fir_sapling: LOD0シルエット合格、LOD1/2不合格。didelta_spinosa: `FOLIAGE_BUDGET_UNMET: 4019 > 4000`（前回5440から改善）。fir_tree_01は確認時実行中。
- 葉島フォールバックで三角形数の超過幅は減ったが、全体品質ゲート未合格。削減だけでなくLOD1/2の樹冠密度とシルエット維持を要する。実画像による写実審査未完了。正式承認・2D配置・3D公開は禁止。

## 2026-12-26 樹木LOD 予算超過フォールバック追加
- `cee23f77`: 全樹冠decimate→DISSOLVE→再decimate後も三角形数上限を超える場合に限り、投影面積/三角形数の寄与が小さい葉の連結島を最小限削除する研究用フォールバックを実装。UV/材質を持つ残存メッシュを維持するが、樹冠欠落のリスクがある。厳格な予算・シルエット・実画像品質ゲートを変更せず、自動承認・2D配置・公開は禁止。

## 2026-12-26 Run 51939398140 平面統合方式の判定
- 4ジョブ全件不合格。island_tree_01/fir_sapling はLOD0シルエット合格、LOD1/2不合格。fir_tree_01 は `3444 > 3440`、didelta_spinosa は `5440 > 4000` の予算超過。平面統合はdideltaの三角形数を6241から5440に減らしたが、合格に至らず。
- 同じCOLLAPSE/DISSOLVE再試行は効果が限定的。次の研究対象は葉の投影面積・樹冠輪郭を保つ専用LOD再構成（メッシュクラスタ/インポスタ等の比較）、ソース/LOD実画像による審査、UV/材質/Pixel 8a性能評価。数値シルエット合格も写実承認とみなさない。正式登録・2D配置・公開禁止。

## 2026-12-26 LOD葉面の平面統合フォールバック実験
- `73993f43`：全樹冠decimate後に三角形数予算超過が残る場合、Blender DECIMATE DISSOLVE（angle_limit=2度）を適用し、再度COLLAPSEで目標を試行。非連結葉島の削減停滞に対する実験であり、材質/UV/シルエットの保持は未検証。予算・写実品質のゲートは緩和しない。Run結果と実画像確認まで正式承認禁止。

## 2026-12-26 Run 51937553657 全件不合格
- island_tree_01 / fir_sapling: LOD0シルエット合格、LOD1・2不合格。didelta_spinosa: `FOLIAGE_BUDGET_UNMET 6241 > 4000`、fir_tree_01: `3444 > 3440`。再試行しても削減が止まるトポロジー制約を確認。4素材すべて品質不合格、未承認。
- 次の実装では単なるdecimate反復ではなく、LOD1/2の葉面・樹冠投影密度を維持する新手法の設計と原本/生成画像の目視比較が必要。`487bd6e2` はコードコメント追加のみで挙動変更なし。未承認の配置・公開は禁止。

## 2026-12-26 樹冠全体LOD 実検証と予算修正
- Run 51936895770 は4素材全件失敗。island_tree_01 と fir_sapling は LOD0 のシルエットゲートが合格し、LOD1/2 は不合格。fir_tree_01 は `FOLIAGE_BUDGET_UNMET: 3444 > 3440`、didelta_spinosa は `6241 > 4000` で停止。全体decimate方式はLOD0の数値改善を確認したが、実画像写実審査は未合格。
- `f9326e82` で葉メッシュの三角形削減が予算直上で止まった場合、目標の97%まで再削減する処理を追加。予算上限と品質判定は緩和しない。4並列CI再検証待ち。未承認資産は正式配置・公開禁止。

## 2026-12-26 樹冠全体保持LOD実験
- Run 51936032110 は4素材とも不合格。コミット `78c2e6c6` で葉島を間引く方式をやめ、葉全体を一体のメッシュとして保持し、全体decimateで三角形予算内へ削減する研究候補に変更。ソースUV/材質レイヤーを維持する設計だが、輪郭・写実性・UV劣化は実画像で未検証。予算超過は明示的失敗とし、自動承認しない。未合格資産の正式配置・公開禁止を継続。

## 2026-12-26 Run 51936032110 中間判定
- `5ab99967`（高い葉の構造誤分類修正）を検証。island_tree_01 / fir_sapling / didelta_spinosa は三角形予算合格・シルエット不合格。fir_tree_01 は確認時実行中。修正だけでは品質ゲートを突破できないことを確認。
- 葉島の単純選別では樹冠の投影密度・輪郭を保てないため、ソース葉の配置と面積分布を考慮した別方式を要検討。CI合格のみでも写実承認不可。未合格資産の配置・公開禁止を継続。

## 2026-12-26 樹木LOD構造誤分類修正
- `5ab99967`: `spatial_lod()` の `structure=wood or height>span.z*0.45` を廃止。高い連結葉メッシュが幹・枝用decimateへ誤分類される可能性を除去し、幹材質の判定のみで構造物を分類する。前回Run 51929002360は4素材全件シルエット不合格。新方式は未検証であり、実レンダリング審査と三角形数/シルエットゲート合格までは承認・2D配置・公開禁止。

## 2026-12-26 Run 51929002360 最終実画像判定
- 4素材すべて品質ゲート不合格で終了。`island_tree_01` artifact `17904578744` の `part-000/source-front.png` と `lod0-front.png` / `lod1-front.png` / `lod2-front.png` を取得して直接比較。原本は葉の密度が高い樹木だが、LOD0では葉がほぼ欠落して幹・枝が露出、LOD1/2では樹木自体がほぼ消失。**実画像で不合格**。
- 投影面積効率を優先したコミット `0704ff1c` でも解消せず。単純な葉島選択順変更・幹の予算配分変更では根本解決しない。葉の輪郭・樹冠密度・幹の継続性を維持するLOD構造再設計が必要。未合格資産は正式承認・2D配置・3D公開禁止。原本画像と3LOD画像の比較はチャット内 `island_tree_lod_comparison.jpg` とartifactで確認可能。

# DEV2 最新CHECKPOINT

正式仕様: [DETAIL-DESIGN.md](DETAIL-DESIGN.md)。古い実行・検証履歴（原文保存）: [archive/CHECKPOINT-2026-12-26-HISTORY.md](archive/CHECKPOINT-2026-12-26-HISTORY.md)。変更概要: [CHANGELOG.md](CHANGELOG.md)。

**絶対ゲート:** オブジェクト一覧 → 個別GLB実画像写実合格 → 2D保存 → 3D反映 → 統合・公開。未合格品の配置・公開禁止。最大5回の各回実画像審査、品質基準の緩和禁止。旧DEV/STAGE/PROD/MAIN/OW変更禁止。

**直近LOD研究:** Run 51928197761は4素材（fir_sapling / island_tree_01 / didelta_spinosa / fir_tree_01）すべて品質ゲート不合格で終了。三角形カード方式は数値合格でも実画像で葉が破片状となり不合格。完全葉島間引き方式は樹冠密度不足でシルエット不合格。幹・枝の三角形配分を減らしても3素材の不合格は解消せず。正式合格0件。同じコードでの再起動は品質改善につながらないため、代表1素材で原因を分析してから修正・横展開する。

**樹木LOD投影面積優先の実検証:** Run 51929002360で island_tree_01 / didelta_spinosa / fir_sapling の3ジョブは三角形予算合格、シルエット不合格。fir_tree_01は確認時実行中。投影面積優先への変更 `0704ff1c` は現時点で改善効果を確認できず、品質合格に昇格しない。次は葉島を残すだけでなく輪郭・密度を保持するLOD再設計と実画像比較が必要。

---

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


### 2026-12-26 樹木LOD実測・GLB構造監査（最新）
- Run 51961629447: didelta_spinosa は LOD1 上限4000三角形に対し、セル462→158→40→8→4と粗視化しても6515→6106→6010→6006→6007で下げ止まり不合格。葉島の最小面数が支配的で、セル統合だけでは解決しない。
- 同Run: island_tree_01 は LOD0=11802三角形/front0.6378 合格、LOD1=3037/front0.4907 不合格、LOD2=1290/front0.4679 不合格。三角形予算は満たすが前後シルエット下限0.55を満たさない。
- 同Run: fir_sapling は3個体すべてLOD0/1の前後シルエット合格、LOD2前面0.4393/0.4661/0.4921で不合格。fir_tree_01 は新Runへの切替でキャンセルされ結果未確定。
- d49529be: fir_sapling LOD2およびisland_tree_01 LOD1/2の葉島拡大率を上記実測に基づき研究調整。Run 51962419733で4素材並列再検証中。新Run結果の合格を先取りしない。
- ca5ef0df / a01a3ca0 / 967f385d / 91196079: GLBのアニメーション対象パス/ノードを構造検査と回帰テストに追加。Run 51961835760 success。
- 5e39ab56 / db749f27: GLB JSONチャンク長、切断、不正ルートを検査・テスト。Run 51962226649 success。
- 審査方針: 透明テクスチャ・UVを未確認の不透明板ポリゴン生成は禁止。予算/シルエット数値合格後も原本との実画像比較とPixel 8a性能検査が必要。photorealApproved=false、placementAllowed=false、publicationAllowed=false。未承認の2D配置・3D統合・公開禁止。

## 2026-12-27 DEV2 樹木LOD空間フォールバック統合・並列検証
- 研究ブランチ `dev2-lod-fallback-research-20261226` で、クラスタ削減が `CLUSTER_GLOBAL_BUDGET_UNMET` 等に達した場合のみ、元の葉島のUV/材質を保持して空間分散選択する研究フォールバックを追加。研究コミット a142ba2c / 4a9bf6fc。
- 決定的な葉島選択単体テスト成功 Run 51963932791。研究ブランチ構文・単体テスト成功 Run 51964855245。開発ブランチ `dev2-objects` に生成スクリプトをコミット 2d394a57 で反映。
- 旧Run 51962665473 は4樹木すべて不合格。fir_sapling LOD2前面0.5055/0.5179/0.5290（下限0.55）、fir_tree_01 LOD0前面0.2765、LOD1葉予算3440に対し最少3564。didelta_spinosa は葉予算4000に対し6006で下げ止まり。
- 新Run 51965164254: island_tree_01 / didelta_spinosa / fir_sapling / fir_tree_01 の4ジョブ並列実行中。フォールバック実画像・三角形数・樹冠占有率・前後シルエット・材質・性能の結果は未確定。
- フォールバックは過去に樹冠欠落を起こした葉島間引きの再研究であり、数値ゲートを通っても実画像を見ずに写実合格としない。photorealApproved=false / placementAllowed=false / publicationAllowed=false を維持。旧DEV/STAGE/PROD/MAIN/OWは変更しない。

### 2026-12-27 最新再実行・回帰修正
- 空間フォールバックの `trim_foliage_spatially` で `sourceSpatialCells` が未定義 `cells` を参照する不具合を静的監査で発見。選択結果 `selection["sourceCells"]` 参照へ修正（78c54349）。
- 追加3単体テスト（葉島index保持・非分割予算・予算不能fail-closed）を追加 08b3b43f、CI Run 51965333238 success。
- 旧Run 51965164254 は修正コミットにより4ジョブcancelled。最新Run 51965464918 は4ジョブすべてin_progress。旧Runと新Runの合否を混同しない。
- 生成スクリプトへの追加コミットは長時間CIをキャンセルするため、新Run完了までは非トリガー対象の監査・記録を優先。実GLB、実画像、占有率、シルエット、Pixel 8aの承認は未完了。正式配置・公開は禁止継続。

### 2026-12-27 Blender補助モジュール読込不具合・再検証
- Run 51965464918: fir_sapling / island_tree_01 / didelta_spinosa はfailure、fir_tree_01 は次Run開始でcancelled。
- fir_sapling: LOD2前面 0.5055/0.5179/0.5291 < 0.55、LOD0/1は前後シルエット数値合格。island_tree_01: LOD1前後 0.5123/0.5023、LOD2前後 0.4992/0.4773 < 0.55。
- didelta_spinosa: LOD1のクラスタ予算 4000 に対し 5997 でフォールバック起動したが、Blender `--python` のモジュール検索パスにより `ModuleNotFoundError: No module named 'dev2_spatial_island_selector'`。補助モジュールを `Path(__file__)` から明示ロードする修正 2770f1ab。
- 修正後Run 51966307013 は4樹木すべてin_progress。再実行の合否は未確定。シルエット・樹冠・実画像・材質・性能の基準緩和なし。未承認品は2D/3D配置・統合公開しない。

### 2026-12-27 Blenderフォールバック再発防止CI
- 06023f23: Blenderスクリプト隣接モジュールの明示読込、フォールバック起動条件、樹冠品質ゲートを検査する静的契約テストを追加。
- c34bdd29: 独立した軽量CI `dev2-blender-fallback-contract.yml` を追加。Run 51966484900 success。
- 新規テストはPython構文/静的契約の検証であり、実GLBの画質や端末性能を保証しない。樹木生成 Run 51966307013 は4ジョブin_progress（確認時点）。写実合格・2D配置・公開は未実施。

### 2026-12-27 実Blender再検証：didelta_spinosa
- Run 51966307013 / job 160670830376: failure。
- Blender補助モジュールの `ModuleNotFoundError` は解消し、`LOD_SPATIAL_FALLBACK_RESEARCH` まで実行。クラスタの LOD1 三角形予算4000に対して6004でフォールバック起動。
- フォールバック後、`CANOPY_3D_OCCUPANCY_REGRESSION: 0.3550 < 0.55` でfail-closed。樹冠の空間的欠損が残るため、削減率を達成しても品質不合格。
- 未承認成果物 artifact ID 17919511091（Run 51966307013）を生成。これは合格証拠ではない。実画像確認・配置・公開禁止。
- 原因仮説: 空間セルごとに最安の葉島を選ぶ現在のセレクタは、各セルを代表しても体積・シルエットを維持できない。次の改善では元の葉島分布に対する3D占有率と前後シルエットを目的関数にし、予算内で成立しない場合はfail-closed。閾値変更は禁止。

### 2026-12-27 全カテゴリ並列実行・品質保留状況
- 自然5カテゴリ候補 Run 51967553989: 5つのbuild-candidates jobはsuccessだが、全19レシピが品質保留のためBlender生成/画像出力/アップロードはすべてskip。successを新GLB生成成功と誤認しない。登録ジョブもsuccess（新規生成無し）。
- 5回修正上限: rock, road, river, waterfall, shallows, grassland, flowermeadow, grass。審査待ち: snowmountain, cliff, cobblestone, sand, snow, ice, mud, wasteland, lava, shrub, forestfloor。審査/原因解析なしに上限リセット・ゲート緩和禁止。
- 6カテゴリ監査 Run 51967627148: 6ジョブsuccess、各カテゴリの監査artifactあり。これは写実承認ではない。
- フィールド小物 Run 51967589040: success、未承認成果物 `dev2-unapproved-field-prototypes` artifact 17920035242。
- ガードレール Run 51967594558: success、未承認成果物 `dev2-guardrail-unapproved-review` artifact 17919387675。個別実画像審査・品質承認は未実施。
- 占有率優先樹冠セレクタは研究ブランチ `dev2-lod-fallback-research-20261226` のみ。単体CI Run 51967242052 success、実Blender品質は未検証。正式ブランチへの導入禁止継続。
- 優先後続: 既存未承認GLB/実画像をカテゴリ別に審査、欠点と必要な生成器変更を特定し、独立ラインで修正・再検証。承認済みのみ2D保存→3D反映→統合公開。

### 2026-12-27 実GLB・画像証拠棚卸しとレビューキュー
- 5カテゴリ並列証拠棚卸し Run 51967931194: vegetation 5、rock_mountain 3、roads 2、water 3、other_terrain 6、合計19候補すべて成功。欠損証拠0、未登録0、GLB/JPEG基本シグネチャ検査済み。画像の写実性・LOD品質の合格ではない。
- 画像審査一覧生成 `.github/scripts/dev2_nature_review_queue.py`、CI `dev2-nature-review-queue.yml`、Run 51968113849 起動。既存近中遠画像、GLB、修正回数、審査状態をリンクする未承認レビュー用artifact。個別の実画像目視判定は未実施。
- 樹木 Run 51966307013: didelta_spinosa 3D占有率0.3550<0.55、fir_sapling LOD2前面0.5055/0.5184/0.5290<0.55、island_tree_01 LOD1前/後0.5262/0.5164およびLOD2前/後0.5018/0.5056<0.55で不合格。fir_tree_01は実行中。基準を緩めず不合格保留。
- 研究ブランチの占有率優先葉島セレクタは単体CI 51967242052 success。研究用最適化 commit 5ad26ebc。実Blenderで合格するまで正式導入禁止。

### 2026-12-27 全カテゴリ並列CI実行チェックポイント
- dev2-all-assets-parallel-20261227 を dev2-objects から分岐し、4つの既存 workflow の研究ブランチ push を有効化。候補生成 Run 51968735475（5カテゴリ）、カテゴリ回帰 Run 51968741634（6カテゴリ）、ガードレール Run 51968747682、水系形状 Run 51968754029 を起動。
- 樹木4種は独立研究ブランチ Run 51968479172 で同時実行中。計17ジョブ。
- 初回確認で候補生成 rock-mountain / vegetation / roads / water の4件、カテゴリ監査 roads / water の2件が成功。次回確認でカテゴリ監査 vegetation / rock_mountain も成功。その他地形、樹木、ガードレール、水系詳細は未完了。
- CI成功は写実画像の目視合格を意味しない。候補生成は承認保留の設計。個別GLB画像・LOD・ライセンス・性能の検査前にオブジェクト登録/2D配置/3D公開しない。既存の合格資産を変更しない。

### 2026-12-27 並列生成監査チェックポイント
- Run 51968735475: vegetation / rock-mountain / roads / water / other-terrain の全5グループは `CANDIDATE_ONLY_KEYS []`。GLB新規生成0、Artifact0、登録0 (`REGISTER_UNAPPROVED []`)。CI成功を制作完了と誤認しない。
- 回帰5回上限: grassland, flowermeadow, grass, rock, road, river, waterfall, shallows。その他の該当カテゴリは実画像審査待ち。品質基準緩和・無審査リセット禁止。
- Run 51968479172: didelta_spinosa 三角形予算超過、fir_sapling と island_tree_01 はLODシルエット不足。fir_tree_01 は最終確認時実行中。
- Run 51968754029: ambientCG CC0 Rock051/Ground021 取得が各4回timeoutで停止。形状の写実審査未実施。
- 研究ブランチ dev2-all-assets-parallel-20261227 の登録先固定を修正 (3839683b)、ゼロ生成表示追加 (ee6ed14a)。本線統合・2D配置・公開は未実施。


## 2026-12-27 全カテゴリ生成・品質ゲート横断整理（研究ブランチ）
- 8d6f2348: 改訂9件・写真PBR研究4件が generationRecipeKey 不在で監査除外される不具合を修正。系譜により全26件を6分類へ重複なく割当（植生7・木2・岩山4・道路4・水3・他地形6）。森林床分類統一、欠損GLB/checkout外参照/参照なし/不明分類を失敗扱い。global単体テストと明示GLB検査を1回に統合。Run 51970721287 の7ジョブ全件success。写実承認ではない。
- 8d6f2348: candidate_policy.pyを生成preflightとstage_candidates.pyの書込境界で共有。未審査/5回上限/承認済・不明状態/不正な版数を変更禁止。既存承認品からの自動新規改訂は明示設計のない限り停止。共通Blender setupに統合し不足時のみAPT/NumPyを導入、APT等を時間制限。universal qualityはshard期待レポート集合と512×512 PNGヘッダを検証。共通バッチの実画像は未承認のまま。
- Run 51970721215 は5カテゴリのpreflight成功、当時の19レシピは11目視待ち・8上限到達・実生成0。登録ジョブはNode 40/41成功、1失敗（旧UIテストが以前のapproved canonical→自動revisionのソース文字列を固定）。共有保護ルールに合わせてテストを改訂。承認品保護は緩和しない。再実行結果は未確認。
- 現行11候補の登録済みnear/mid/far JPEG計33枚を実読取・目視。すべて写実不合格（石畳目地凹凸、雪の平板、雪山単峰、氷の反復と光沢、泥の乾燥感、荒地の均質、溶岩地殻、崖板状、砂の均質、林床の落葉欠如、低木LOD消失）。registryへreviewHistory（版数、候補ダイジェスト、3画像SHA256、理由、次改修）を追記しrejectedへ。版数・承認・配置許可は変更なし。次回生成時に5回以内の履歴を引継ぐ。
- build_nature_blender.py: 10地形の写真変位/多尺度起伏、雪風紋、砂風向、氷/泥/溶岩のクリアコート、雪山独立3峰、急崖3段岩棚を変更。surfaceReliefを実生成の同じ関数から取得。低木は全LODで36主枝・安定seed、代表葉を間引きながら形状LODを変更。Blender 4.3.2合成テスト: 10地形の有限値/辺0/64格子を通過、低木近10944、中5256、遠2736三角形（遠4000以内）、全軸の遠近AABB比0.8〜1.2を通過。合成fixtureは制作素材・写実品質の証明ではない。
- nature generationをeligibility動的matrixへ改修（最大12独立ジョブ、保留はジョブを作らない）、事前共通Blender形状テスト、カテゴリではなくレシピ単位で失敗隔離。実生成数・未承認成果物を記録し、検証成功候補だけ共通マスタへ。レポート失敗や未審査を合格としない。ローカル23単体テストとYAML/bash/埋込Python構文を確認。
- 今回の修正は dev2-all-assets-parallel-20261227 のみ。旧環境・2D原本・既存承認品は無変更。実PBR CC0取得・11新候補の生成/再輸入Cycles/実画像目視、樹冠LOD別研究、林床の写真葉・枝追加、キャラ/建物/モーション/音源・Pixel 8a実機性能・統合公開は未完了。画像を審査し5回基準を維持する。


### 2026-12-27 検証結果・全77ワークフロー棚卸し
- 実装SHA `0a7b6b529794535b5ebeda350c8ac7f23fc25abd`。修正後Nodeのオブジェクト/一覧/2D→3Dテスト41/41ローカル成功、Python 23/23。Run 51971521301 の7ジョブ全件success。
- Run 51971521235 の生成計画・Blender実形状smoke通過、雪/石畳/林床/低木/氷/砂/雪山/溶岩/崖/泥/荒地の11独立生成ジョブをin_progress確認。未承認、生成完了・素材取得・画像品質・公開は未確認。
- [BATCH-INVENTORY.md](BATCH-INVENTORY.md): 全77 DEV2ワークフローを静的棚卸し。Blender言及29・共通setup使用12・共通setup未使用かつAPT記述13、matrix12、artifact49、dev2-objects固定push14。固定pushは元来の本線仕様も含むため機械的変更不可。旧単独nature再構築と新parallel生成の重複入口の統合は正式開発ライン取り込み前の優先課題。

## 2026-12-27 生成結果の実画像判定・素材取得/LOD/バッチ統合
- Run 51971521235 完了。計画・Blender形状smoke成功、11レシピ中9生成成功（雪、石畳、林床、低木、氷、砂、雪山、溶岩、荒地）、崖 Rock051 と泥 Ground025 はキャッシュミス後の取得timeoutで失敗。登録ジョブ 160689447790 success、9件未承認登録 SHA `4c9c6a1e8272844df74d1a436944cd0e81a03543`、Node 41/41。Run 51971521301 は7監査成功。これらは視覚合格ではない。
- 新9件、上限3植生、旧樹木試作2件の14個別モデル、登録済み画像42枚を取得し目視不合格。樹木試作の3画像は同一GLBの別視点でLOD証拠ではない。低木の遠景保持・雪山の複数峰は進展したが、石畳目地、雪の布地状起伏、雪山の白い円錐、氷の水面風反復、荒地/砂の均一性、溶岩非発光、林床の落葉欠如、低木の人工的枝分岐、樹木板状葉・疎な針葉などを理由・画像SHA256・次修正とともにregistryのreviewHistoryへ記録。回帰回数と配置制限を維持。氷は固体氷に適した出典を確認するまでDESIGN_HOLD。19レシピ=10生成対象・8回帰上限停止・1設計保留。樹木空間LOD Run 51968479172 は4件失敗、上限/形状再設計なしに再起動しない。
- 共通素材取得はCC0出典URL・対象ID・archive SHA形式・必須マップ・画像寸法/実デコード・各SHAを検証、写真葉LeafSet030は確認済アーカイブSHAに固定。手続き型道路素材への代替を廃止。素材取得をBlenderセットアップから分離し最大試行/時間制限、旧キャッシュを検証再利用、素材取得成功時にレンダリング前に保存。素材失敗をSOURCE_FAILEDと分離。水系構造研究にも共通setup適用。キャッシュのメタデータ確認は写実品質証明ではない。
- 旧dev2-nature-rebuild入口は手動互換として新parallel workflow_callへ委譲、重複自動生成を廃止。最大12レシピ独立実行、品質保留は選択外。雪山実岩肌マップと雪/岩面分割、林床写真葉の曲面メッシュ・地形接触、物理的起伏96/40/16格子、砂/雪風紋、低木枝位置分散、溶岩は原典emissionまたは確認済色マップ由来の発光を改修。候補は再輸入GLBのnear/mid/farおよび反対側/近接の5画像と出典記録を必須化しビューアに追加。個別品質合格前の正式配置禁止。
- 実行前ローカルPython 28/28、Node 41/41、Blender 4.3.2合成geometry smoke PASS（10地形、雪山岩面1270/4096、低木10944/5256/2736、林床全体21528/4192/608三角形、発光接続）。合成fixtureは候補素材/写実審査に使用しない。YAML/bash/埋込Python構文検証済。GitHub生成結果と新5画像の目視、Pixel 8a実機負荷、全77バッチの残余個別改善、研究→dev2-objects→dev2→公開は未完了。既存合格品・旧環境・2D原本は変更しない。

### 実CI確認・樹木再設計の診断（2026-12-27）
- 実装 SHA `58b488760d4d90bf1272854fb1b109b8640b1578` を研究ブランチに反映。Run 52031287091 はglobal/vegetation/trees/rock_mountain/roads/water/other_terrain 全7監査success。Run 52031285882 はplan success、geometry-smoke実行中。Run 52031285884 は水系素材確認中。生成・視覚・公開は未完了。
- 樹木研究 Run 51968479172 の4実ログを確認。didelta_spinosa: LOD0 11736/12000、前後被覆0.9492/0.9533合格、LOD1はクラスタ縮約が6006>4000で停止。fir_tree_01: LOD0 11803/12000、被覆0.279/0.2964不合格、LOD1も3564>3440の葉予算で停止。fir_sapling: 3個体のLOD2被覆不合格。island_tree_01: LOD1/2被覆不合格、LOD2前後0.5067/0.4998。いずれも未承認、樹木の完成とみなさない。
- 次期樹冠設計は連結成分単位の不可約三角形数と投影被覆を先に計測し、葉の実写真マスクが確認できた場合のみ枝/葉クラスター局所代理形状を試験する。単なる頂点削減・全体倍率拡大・品質閾値緩和・無審査の再実行は禁止。近景は元の立体葉・針葉を残し、LODごとに実GLB三角形/前後シルエット/空間セル/実画像を評価。既存樹木回帰カウントは維持し、研究設計を別枠で検証しても正式候補の回数をリセットしない。
- 残余バッチの優先順は共通setup未使用かつAPT記述の13件の依存・版数・ライセンス監査、固定push14件の本線/研究分離、登録/配置/配信のゲート整合、建造物・キャラ・動作・音源の制作と描画負荷検証。個別の成功証跡なしに全件改修済みとしない。

### 2026-12-27 エリンドル配置前品質監査・地形継ぎ目修正
- Run 52031285882: plan/geometry-smoke、10候補生成、未承認登録の全ジョブsuccess。研究ブランチ登録SHA `ffdb169e0563c4b2c333c6fe90b0f9df412a0239`。崖・泥の素材取得も成功。Run 52031285884 水系はGround021/Rock051取得timeoutでfailure（別バッチ）。Run 52031287091 全7カテゴリ監査成功。
- 新10候補の5方向/LOD画像50枚を全取得して目視。石畳・溶岩の材質改善、林床の立体落葉、低木のLOD維持を確認したが全10未合格。地形基盤の角欠損、雪山雪岩境界、雪/砂の平板、泥の乾いた色、崖ドーム、荒地の林床風、低木枝の束を記録。全画像SHAと理由をregistryのreviewHistoryへ追記、品質フラグ・版数・承認状態不変更。
- 地形の不規則な丸い外周が4mセルに物理的な穴を作るため、下地は正確な4m正方形へ変更。外周の高さは滑らかに0へ、自然境界は独立した既存seam overlayに限定。LOD別GLB POSITIONアクセサの水平範囲±2mを登録前検証。石畳・溶岩・泥の写真変位、林床の立体落葉密度、崖の段丘形状を改修。雪/砂/雪山/低木/荒地は最後の第5回を無駄にしないよう具体的な再設計待ち。氷既存保留、8種5回上限保持。次の並列対象は石畳、溶岩、泥、林床、崖の5種。未合格品の正式2D配置禁止。
- 2D正本 erindor-field.json は本線と研究とも120×90・配置0。全26行のマスタに承認済み0。実配置できる素材がないため正本改変・統合・公開は実施しない。walk.mjs はreliefなし地形も描画と同じ4×4分割三角形の高さ補間に統一。2×2不均一標高の共有端・交差点で頂点81個、接続辺4本、描画/当たり判定一致をfixtureでテスト。Node 42/42、Python 28/28、Blender合成形状PASS（8地形の16/40/96格子境界、林床全体25728/4928/676三角形）。合成GLBの正方形境界チェック正常・欠損の拒絶を確認。実GLB/画面で継ぎ目、Pixel 8a実機性能は未検証。研究ブランチのみ更新、旧環境不変更。

### 2026-12-27 第4/5回候補の個別審査・実GLB隣接確認
- Run 52034309492 全8ジョブ成功（計画、形状、5生成、未承認登録）。登録SHA `3fe8f45050d921f641c04df9a4230e55f66c3228`。25画像を個別目視し、石畳第4回と固化溶岩第5回は個別画像の条件付き通過・次段階 seam_review_pending、崖第4回/泥第4回/林床第5回は不合格。画像SHA256・理由・次修正をregistryへ追記。正式承認0、版数/active/approved/qualityReviewは不変更。固化溶岩は流水ではない。林床の第5回をリセットしない。泥は出典再設計保留。
- 石畳/溶岩を再生成から保護する AWAITING_SEAM_QA を追加（第5回でも上限の回帰再生成をしない）。個別写実の次段階は正式配置許可ではない。専用 read-only CI dev2-terrain-seam-review.yml により正確なマスタのGLBハッシュと4m境界高さ、実2×2配置（near×2/mid/far）の3枚のレンダリング・三角形数を各素材独立並列で確認。これは実2D正本配置、ゲーム表示やPixel 8aの性能合格ではない。手動審査必須。
- 崖の縦伸びを弧長UV（実メッシュ距離に比例したV）で改善、詳細格子96/40/16。次の自然生成は崖のみ最終第5回対象。泥および既存5素材の設計保留維持。他カテゴリ再生成の無審査ループを禁止。横断監査は別CI。
- release_gate.py の旧差替9候補が永久にcandidateを要求する矛盾を修正。ただし全品質、active、approved、証拠が揃った明示的承認のみ同じゲート通過。ローカルPython30/30・Node42/42・Blender合成geometry smoke成功（弧長UV含む）。実GLB隣接/CI未確認。2D正本・正式統合・公開・旧環境は変更なし。

### 2026-12-27 LOD境界・崖最終回復旧
- Run 52035442855: 石畳/固化溶岩とも実GLB 2×2 (near×2/mid/far) 3方向の描画成功、外周高さ誤差0、near 18432/mid 3200/far 512、合計40576三角形。目視では凹凸密度のLOD差が残り、継ぎ目品質は未合格。
- 正式2D配置のコンパイラでは距離別GLB切替ではなく、登録済みnear由来の共通4×4高さ格子を固定利用する。terrain-relief.mjsで格子の外周を共有標高に固定、内部起伏の勾配を法線へ反映、描画・衝突・異種境界オーバーレイの高さ補間を同じ三角形に統一。既存近中遠GLBは不変。候補回帰回数を消費/リセットしない。実GLBの原本3LODと共通格子・near PBRによる2×2の検証用レンダーを別出力する。後者はゲーム画面・正式配置・実機QAではない。4セル32×4=128地形三角形の静的予算、実FPSは未測定。
- 崖 Run 52035442803: plan/geometry/build成功、登録工程が旧release_gate.py文字列を期待するNodeテストで停止（release_gate自体はPASS）。artifact 17946071902を取得して第5回実画像5枚を確認。弧長UV後も岩肌が波状に折れ曲がり、背面は垂直の縞、遠景は丸い塊。写実不合格。テストを現在の明示的承認/候補分岐に対応させる。生成済み成果物の登録のみ復旧し、第6回は行わない。画像SHA256: near 1e56c2fa5f07a53896cc8cedf02f2dc12f3d035abeea66a6ed0dff10187a1465, mid e4ed921c4b50be836ffe59f53c7d888fa216d7f3513185e8382212aa5f6ae7dc, far 67042da9dd8af2e9c03ed03b93998dbd04110ed06ae0ab17c7d8138f5a32602e, opposite b4962d9445ef3e5fed56c4819a6bb5f21a5e9c1c13131b354670cc0e75f8343b, detail cbca4128aefe07488ea3b97d1517488ddbdacd99ad40ad213c249620ec804b34。
- Node 43/43ローカルPASS（共有端の高さ/法線、起伏、衝突、異種境界の一致、候補配置拒否）。Python構文確認PASS。正式承認0、正式2D配置0、Pixel 8a未測定、統合公開は保留。研究ブランチに限定し、旧環境不変更。

- 崖登録のみ再実行し成功（Run 52035442803 / job 160895935748、登録SHA `acf7dc3d86ac3a7c4f97ab48df9a16450a72ff8d`）。回収した全LOD GLB SHAが登録と一致。第5回の不合格を履歴登録し上限到達へ、承認フラグすべてfalseのまま。
- ローカルBlender 4.3.2の実GLB再取り込み+共有格子/near PBR描画で石畳・固化溶岩それぞれ3枚を確認。ローカル版はOIDN未搭載のため640×480、16サンプル、denoiseなし。レビュー画像: `docs/design/evidence/20261227-canonical-runtime-review.jpg` (SHA256 56caecc6e572acf21f218759ac28983b918275923d4188ffc3ea2d4f8811547b)。双方の実GLBハッシュ照合PASS、原本混合40576三角形、共有格子128三角形、外周高さ0。混合LODの大きな起伏差は解消したが、石畳の石個々の立体感・固化溶岩の隆起が失われ、平板/模様反復が残る。正式品質は未合格。次設計は元near GLBからより高密度の共通低周波高さと残差法線を得て、近景/遠景の共通境界と描画負荷を両立させる。既存GLB再生成・回数リセットは禁止。CI 52036755468 横断監査成功、52036755503 実画像CI実行中（この記録時点）。

### 2026-12-27 共通地形の16格子・原GLB材質スケール保持
- 4格子の実画像では立体感を失ったため、元near GLBのPOSITIONとTEXCOORD_0を直接読み取り。両GLBとも実UVは4mあたり2周期、GLTF X/Zの高さは旧5×5プロファイルのZ向きと反対。元GLBハッシュを厳密照合し、16×16格子の289高さ点を原本から抜き出してruntimeReliefに格納。元GLB・回帰回数・承認状態は無変更。対応SHAが一致する登録材質のみ16格子を使い、未知/古いプロファイルは従来4格子。頂点/衝突/境界の三角形を共通化。異解像度共有端の高さ・法線一致をfixtureで検証。実UV周期を単一地形と混合atlasの両経路に反映、明示的周期材質はwarpを無効化。混合atlasのGPU・発光再現は未検証。
- 4セルの静的予算2048三角形（従来原本混合40576、4格子128）。実際の描画/衝突やスマホ実測とは別。Node44/44、Python構文、JS構文PASS。追加CIと実画像目視は別途確認する。写実不合格・未承認の正式配置/公開は禁止。

- 16格子ローカル実GLB再検証（640×480、16サンプル、denoiseなし）で各3枚を目視。証跡 `docs/design/evidence/20261227-canonical-dense-review.jpg` SHA256 725ab834016e53e8cead8f17d4ba1d9d12fdda4ccd2e30c93cd41009d20a5931。全原GLB SHA一致、外周高さ0、共通格子2048三角形（混合40576に対して約95%削減）。石畳は元の石柄周期・ある程度の起伏が回復、固化溶岩も起伏と細かな発光柄が回復し、双方でLOD境界差が見えない。個々の石/地殻の近景立体感・同柄反復がなお残り、混合PBR atlas GPU/発光とPixel 8a実機は未確認なので正式合格にはしない。4格子CI 52036755503 は両job成功、監査 52037032595 成功。16格子CI 52037381501 および監査 52037381512 はこの時点で実行中。崖は第5回不合格確定、石畳4回・固化溶岩5回のまま。正式2D正本の配置0、正式承認0、旧環境・正式統合・公開に変更なし。

### 2026-12-27 石畳第5回の最終生成・個別形状と32格子
- Run 52037381501 両素材実画像CI成功。石畳artifact 17947056151、固化溶岩17946907364。個別石の厚み不足・溶岩反復により正式品質は未合格。第4回石畳の境界審査不合格を明示し、第5回だけ生成対象に戻す。溶岩・崖等の回帰回数と承認状態は変更しない。
- PavingStones070の検証済みCC0写真の変位値を滑らかな非線形変換（目地低部と石冠の高さ差を強調）、高さを有界とし元色・粗さ・法線とUV周期を保持。幾何との二重陰影を抑制する法線強度0.9。未確認の手続き型石柄や代替写真は使用しない。4m外周と法線連続性は維持。原GLB近96/中40/遠16格子、正式配置候補の共有格子は32×32（4セル8192三角形、元混合40576比約80%削減）。実機性能未測定。近／遠同じ共有高さ・当たり判定・原典UV周期を使用。32格子の抽出は原典near GLBハッシュ一致・外周高さ0を登録前に検証。5回目の候補が実生成・検証・登録されるまでは第4回のまま。
- 旧候補のreviewHistory/seamReviewHistoryを新候補に継承。登録直後の正確なコミットSHAから、未承認の第5回石畳の実GLB混合LODおよび32格子・PBR描画を別ジョブで実行し、証跡をartifactに保存する。個別実画像、境界画像、実機負荷を確認するまで正式承認しない。旧候補が不合格状態のとき従来のseam CIは実描画をskipと明示し、成功を合格と誤認しない。
- ローカルNode45/45、Python30/30、Python/JS/YAML構文、Blender 4.3.2合成geometry smoke正常。旧near GLBにより抽出機構の32格子1089サンプルとSHA一致を検証。合成fixtureや旧GLB試験は新候補制作成功の証明ではない。独立7カテゴリ監査を並行し、品質保留品を無審査で再生成しない。研究ブランチのみ変更、正式承認0・正式2D配置0・統合公開なし。

- CI 52038600640: plan/geometry-smoke成功、石畳のみ生成ジョブへ進み、検証済みCC0キャッシュ再利用成功。独立監査 52038600628 の7カテゴリ全件success。対象19件の事前ポリシー内訳はELIGIBLE 1（石畳）、EXHAUSTED 10、DESIGN_HOLD 7、AWAITING_SEAM_QA 1（固化溶岩）。他カテゴリの無審査再生成はしない。
- 200セル同一材質の合成fixtureで実コンパイラをホストNodeで計測（正式2D原本や実候補は配置していない）。16格子102400三角形・57800頂点・packed推定3078400 bytes・170ms、32格子409600三角形・217800頂点・packed推定11884800 bytes・350ms。各2バッチ・diagnostics=0。実際のGPUメモリ/FPS・Pixel 8aの性能を証明しない。全120×90セルを32格子で埋めるのは非現実的な負荷になり得るため密集配置・ロード範囲の検証必須。合格ゲートは維持する。

### 2026-12-27 石畳第5回完了・最終審査・実行負荷改善
- Run 52038600640 のplan/geometry-smoke/build-candidates/register-unapproved-candidates/cobblestone-final-seam-review 全5ジョブsuccess。第5回の登録SHA `cf53f06d50c45264a488128ee561df1a0e6076af`、near候補 `42f974aa051456b09322c1850d14e808a318eaff1156143930fc577abac5b4ec`、中d209ffbadd6dfd2d01a1a8cdb1da205cc528b4b2e3d2bca86f7182b6436cdf28、遠b4ab2f0b5e337e9736728e2d66edae301988b7ba8c50a65ad5d5d3b559c487b0。候補artifact 17947816536、連結artifact 17947861759。全LODの実GLBと個別5画像・原本混合3画像・実32格子3画像を取得・目視。登録したハッシュ一致。
- 個別近景は石の厚み/苔目地/材質が改善。2×2境界の高さ誤差0、共有格子で大きなLOD境界差が消失、8192三角形（原本混合40576比79.8%削減）。ただし近接で石の角が局所的に尖り、凹凸の4m周期反復、原本混合はLOD差が残る。ローカル試験で3×3 tent低域通過を試したが平板化するため採用しない。正式写実不合格・第5回上限、再生成禁止。個別とローカル32格子証跡 `docs/design/evidence/20261227-cobblestone-cycle5-review.jpg` SHA256 87c46e2c1728c160b1354fc003cea3c6aa5c767558eb3761a89a6cd8f8fb0df4、実CI6画像 `docs/design/evidence/20261227-cobblestone-cycle5-seams-ci.jpg` SHA256 f4317e0812a40611d5f821e7aae5499fcc935381f782c0a1fd6360d52c2bcf13。
- 高密度地形の描画バッチを4×4セル（32格子）、8×8セル（16格子）へ空間分割。全頂点・法線・UV・三角形と衝突を維持し、各バッチ65535頂点以下で16bitインデックス化可能にする。200セルfixture再計測は32格子409600三角形・217800頂点・15バッチ・最大17424頂点、packed推定9427200 bytes（旧32bit推定11884800から約21%減）・457ms、16格子102400三角形・6バッチ・最大18496頂点・2464000 bytes・165ms。描画カリング・実FPSは未測定、バッチ数増加によるCPU/ドローコール負荷も実機で要検証。Node46/46成功。未承認の石畳/溶岩など個別候補再生成なし、全カテゴリの正式承認0・正式2D原本0配置・本線統合/公開なし、旧環境無変更。


### 2026-12-27 描画・歩行一致と混合PBR発光の隔離研究
- 横断監査CI 52039597392 の7カテゴリ全件成功（技術監査であり写実合格ではない）。石畳の第5回不合格は確定、固化溶岩第5回の境界審査保留、崖第5回不合格を維持。再生成・回数リセット・正式配置は禁止。
- 実sceneの歩行map構築でsurfaceReliefとshapeが脱落していた。buildWalkMapでコンパイル出力を維持し、変更不可な正規化プロファイルを一度だけ検証。32格子凹凸の中心高さと歩行判定の一致テスト追加。単一材質のatlas未使用を正常系として扱う。
- 混合PBR atlasが登録GLBの発光色/強度/テクスチャを失う問題を修正。同一材質ID/境界ミックスと発光を対応させ、非発光材質はゼロ、共有atlasの破棄は所有者のみ。実GPU/Pixel 8aは未確認。隔離CIでテスト・ブラウザbundle構築、成果物のみ取得し、dev2-objects/dev2/公開への自動pushは禁止。
- 原典SHA固定の近96/遠32格子の0.25m外周残差フェードを研究用スクリプトで試す。GLB再生成も実マップ配置もしない。近・遠の境界高さ同一。2×2で40960三角形は静的予算であり実FPSではない。研究画像の目視とランタイム実装可否は別判定。
- SHA一致の実原本2件で640×480 Cycles画像を各2枚生成・目視（証跡 docs/design/evidence/20261227-detail-morph-research.jpg SHA256 a53d38386a860398059534515dea1e292f4af2a5cd33489617a78df6f9bc7b6e）。石畳は近景形状がある程度回復したが遠景32格子の角張りと近遠の外観差が残る。溶岩は発光の立体感は確認したが反復と解像度差が残る。境界高さ差は数値0だが写実性・負荷の合格条件を満たさず、96/32モーフの本番採用は見送る。4セル40960三角形で32共通8192の5倍。実機未計測。候補/正式マスタ/2D/公開は無変更。

- 隔離実装SHA fd6d8dcab7eac2ba7152918fa005e60ee989a403、shader回帰修正SHA c45a503182eccd65d16ef9169f233e1f4aece98e。初回CI 52040714593 は旧shader定型テスト不一致で失敗、テストを原典UV分岐と新cache keyへ整合。修正後CI 52040786752 は全ステップsuccess（全Node回帰と実ブラウザbundle構築）。ローカルNode110/110成功（Three依存のshaderテストはCIで実施）。artifact 17947409992 の実bundleを取得・SHA256 187b5108cd6c7f1310ad948f2ffd8804df324fcd867e154ba3d13dc234530d1b を確認し研究ブランチのscene.bundle.jsへ同期。実GPU描画や実機性能は未確認。正式承認0、正式2D配置0、正式統合・公開・旧環境は変更なし。

- 最新同期コミット5799e74f6caf40d43311b72f142e77d1e4b94e01 の隔離CI 52040963220 runtime job completed/successを確認。正式承認・実GPU・実機性能の証明ではない。回帰上限と正式配置禁止を維持。

## 2026-12-27 隔離原本保護・実WebGL再設計検証 r65
- 回帰5/5は石畳、滝、浅瀬、固化溶岩、崖、草原、花畑、草、街道、岩、森林床、川の12件。near/mid/far計36 GLBの登録SHA、回帰番号、審査履歴を frozen-research-originals.json に固定し、独立CI originalsで原本の実ファイルSHAを並列照合する。履歴の改変・新規6回目・未合格正式配置を禁止。原本と登録マスタは今回無変更。
- 概念再設計はカテゴリ別に分離する。地表（石畳/街道/岩/崖/溶岩/砂/泥/荒地/積雪/雪山/氷/森林床）は写真由来の商用可PBRを基に、スケール整合、実形状とnormalの分業、外周残差の連続性、近中遠の同一輪郭を検査。植生（草原/草/花畑/低木/広葉樹/針葉樹）は近景立体、葉/枝の中景LOD、遠景輪郭と影の一貫性、インスタンス負荷を独立評価。水系（川/滝/浅瀬）は水面・岸/岩・泡を分離、流れを地形と整合、透明/反射の過剰負荷を測定。道路設備は外径・曲率・支柱・材質を別工程。4件の写真PBR研究枠は原本の回帰リセットに使用しない。各カテゴリの新生成はこのコミットでは未実行。未上限品（雪/雪山/氷/泥/荒地/砂/低木）は次回生成前に現在の実画像を判定し、上限を保持すること。
- 共通描画r65：天候・時間更新時に不要な材質needsUpdateと重複色更新を削除、季節が変わった場合のみ共有材質ごと1回色を更新。地形geometryの境界box/sphereを生成時に計算、dispose時の診断クロージャ解放、実描画calls/triangles/texture/geometries/programsと季節更新回数を読み取り専用診断に追加。ローカルNode 110/110成功、構文確認済み。実ブラウザは別CIで検証中。
- 隔離WebGL CIは実GLBのSHAを照合し石畳/溶岩2×2混合と単一材質の実描画、atlas/発光、エラー、天候/季節変更時の材質更新回数、program数、破棄を検証し実PNG/JSONを保存。未合格品はメモリ上の独立QAに限り、正式mapPreviewObjectsから排除することを確認。ソフトウェアWebGLはPixel 8a性能の代替ではない。描画実画像の目視合格と端末測定は未完了。
- ガードレール研究artifact 17919387675の実GLB SHA256 59437fb10e7cbd01197c9491d0136229a334d9b67a2f0730301f8a44b1242e16、756三角形、3方向画像を目視。湾曲形状は確認したが木材・金具の写実性/接続/勾配/登録GLB同一性が未確認。登録品とは別hashのため未合格・配置禁止。画像証跡 docs/design/evidence/20261227-guardrail-research-contact.jpg (SHA256 fdbf146c34995f2de4dbba334918fd271299ef8c3221a9b8124b84e9a003c95f)。
- 現在正式承認0/26、120×90正式2D配置0。dev2-objects/dev2/公開/旧環境への書込みなし。研究CI結果と実画像の審査後も、品質合格した個体だけ正式経路へ進める。

### 既存候補7件の追加実画像審査（回帰回数変更なし）
- GitHub登録画像27枚（near/mid/far/near-detail、氷は3方向のみ）のGit blob一致を確認し目視。全7件は未合格、正式登録/2D配置禁止。証跡と画像blobは docs/design/evidence/20261227-held-candidates-review.json。
- NATURE_REBUILD_SNOW： 雪の微細粒子・圧雪の密度差・光散乱が不足、黒い外周側面が目立つ。雪粒のスケールと地表接続を再設計。
- NATURE_REBUILD_SNOWMOUNTAIN： 左右の尖峰が人工的に反復、雪の堆積分布が不足、farで基部に三角形の突出。地質層、傾斜別雪堆積、全LODの地形基部輪郭を共通化。
- NATURE_REBUILD_ICE： 青緑色の網目模様が水面に見え、氷の厚み/亀裂/半透明感の区別が不足。実測厚み・色吸収・階層亀裂の分離が必要。
- NATURE_REBUILD_MUD： 乾燥した茶色い一様な土に見える。湿潤粗さ、局所的な泥の盛り上がり、水溜まり/足跡密度と反射を分離。
- NATURE_REBUILD_WASTELAND： 小粒の色ノイズが強く、構造的な乾燥地面や砂礫の粒径階層が弱い。風化岩・亀裂・裸地の分布を地形形状と一致。
- NATURE_REBUILD_SAND_REVISION： 一様な明色、風紋/砂粒スケール・稜線が不足し黒い側面が見える。風成リップル・細粒normalと共有境界を設計。
- NATURE_REBUILD_SHRUB_REVISION： 枝に対して葉が疎らで枝束と葉の材質が人工的、近中遠ほぼ同じ見た目。枝分岐・葉房密度・葉厚/透過・LOD輪郭を再設計。
- r65実装コミット d5fce68515406303904db21dd16ef08fc6bf8f2e、CI 52041974126 の runtime=success、originals=success（12件36 GLBの実SHA照合成功）を確認。webglは実行中、実PNG審査・Pixel 8a測定未完了。正式承認0/26、正式配置0、旧環境/正式統合/公開は無変更。

- CI 52041974126 の webgl は ubuntu-latest が Ubuntu 26.04 に更新され Playwright 1.56.1 が未対応のため依存導入で失敗（GLB/WebGL試験未到達）。webglジョブを Ubuntu 24.04 に固定、既存ブラウザの存在・バージョンを先に確認して再利用、不足時のみインストールに修正。再実行結果待ち。描画品質の合格扱いなし。

### r65再実行確定・実画像審査
- CI 52042209830 の originals/runtime/webgl 全3ジョブ completed/success。実PNG+JSON artifact 17948876919 を回収、ZIP SHA256 6b42a14bec060e78d59ddea07d680fc397d2923bd596aa2d6c2b5ef0e62f4921 一致。画像証跡 docs/design/evidence/20261227-webgl-r65-contact.jpg SHA256 6c92c3d49a8a10cbafd36cb30810f4c9a8394417a3f1c854208924affad71e9c、実測値 docs/design/evidence/20261227-webgl-r65-report.json。実原本SHA一致・混合atlasと発光shader実コンパイル・エラー0・単一材質正常を確認。
- 2×2隔離マップ実描画：混合3 draw calls/5312三角形/5 texture/2 programs、単一1 draw call/8192三角形/3 texture/1 program。天候変更で季節材質更新回数は混合2→2、単一1→1、季節変更で2→4/1→2。program数不変。ソフトウェアWebGLの小規模描画指標であり、Pixel 8a実機FPS・全マップの性能証明ではない。
- 実PNG2枚を目視。混合発光・曲線境界は描画できたが、石畳の規則的反復と目地接合線、溶岩の反復と人工的な境界が残る。写実合格0、配置不可。改善方式の実装は共通描画側のみであり、全カテゴリの新GLB生成は未実行。成果物bundleはCI artifact 17948432576（研究用）、正式統合・公開・旧環境は変更しない。正式2D配置0を維持。

## 2026-12-27 上限未到達7種・独立一回限定の抜本改修候補
- 先行の実画像27枚審査に基づき、held_redesign_blender.py と held-redesign-recipes.json を新設。既存生成器のエクスポート・GLB再取り込み・5視点Cycles・技術検査を再利用し、地形形状/UV/材質・雪山の連続マスク・低木の階層分岐を別実装。従来の生成器、正式registry、2D正本、上限到達12種36 GLBは無変更。
- 雪/雪山はSnow006写真測量材質。雪原は風食・圧雪を低周波形状と写真凹凸に分離。雪山は非対称連続稜線と支尾根に変更、標高/傾斜に基づく連続マスクを色・normal・roughnessへ焼き込み、ポリゴンごとのギザギザ材質境界を避ける。氷は旧Ice002が手続き型で水面状のため不使用。Snow006は写真測量の圧雪/氷混合であり純粋な固体氷の出典が未確認なので霜氷仮説としてのみ試験、正式承認不可。泥は写真測量Ground083と出典由来の湿潤色/粗さ補正・排水溝、荒地は写真測量Ground109とRock051礫形状、砂はGround060写真と3周期UV/非対称風紋、低木はLeafSet001写真とBark005樹皮・14幹×5小枝房・全LODの枝葉房保持に変更。
- 出典候補公式ページ: https://ambientcg.com/view?id=Snow006 , https://ambientcg.com/view?id=Ground083 , https://ambientcg.com/view?id=Ground109 , https://ambientcg.com/view?id=Ground060 , https://ambientcg.com/view?id=Bark005 。公式説明CC0、写真測量記載を確認したが現物画像とアーカイブ検証はCIで行う。元の写真を置換する生成テクスチャは用いず、既存写真の色/粗さ/法線合成を明示。
- 新CI dev2-held-seven-redesign.yml は隔離ブランチ限定、read-only、原本実SHA照合後7キー最大7並列、1回限定（run_attempt=1、manifestのpushのみ起動）。既存回帰3/4を確認し次回4/5の試行番号をattempt.jsonに記録。正式マスタへの書込みなし。生成完了した候補は技術/実画像審査に関わらず今回の1回として履歴へ反映する必要があり、自動再実行・回数リセット禁止。ソース取得や生成未到達の失敗は区別して報告。候補/旧資料のハッシュ同一性確認と画像を経るまで登録/配置なし、Pixel 8a性能未計測。ローカルPython構文確認済み、CI実際の生成・写実品質は未確定。

- CI 52043527541原本保護success・7並列開始。雪/砂はnear GLB出力後にUbuntu24.04のBlender4.0.2がOpenImageDenoiserなしで実レンダー前に失敗、低木は同バージョンにsurface_render_methodなしで失敗（いずれも完全候補なし）。成功済み候補の再生成はしない。失敗確定3種のみ既存成功実績のubuntu-latestへ戻し、Blender4.2以上/材質APIを事前確認、同じ未完了試行を復旧。別4種は元CIを継続。ローカルBlender4.3.2で地形6種の合成形状96/40/16格子・4m外周高さ0・有限頂点・mesh.validate正常を確認（実画像未合格）。回帰番号/原本/2D正本不変。

- 元CI 52043527541 の残り4素材はCC0アーカイブ取得で3回タイムアウト（Snow006/Rock051/Ground083/Ground109）、Blender未到達。失敗確定4種のみ、実績あるRunnerと既存のCC0ソースキャッシュ復元・写真ハッシュ再検証を使う別回復ジョブに移行。3種回復CI 52043892446 と独立並列。出典未検証時は停止、同試行の技術復旧であり第6回を行わない。

- 元CIの部分成果物雪17949776099・砂17949361617から実near GLBを回収。ZIP SHA一致、near SHA256 雪 eca975311d33d5d37d6c59a7dc655327785c91d1bb4e165c03935e09408db6ad、砂 d40b9189e9d928647cff06b0077da355b3cb123e1537fcf490af58e02a8cb34d。ローカルBlender4.3.2で同一GLBを再取り込み400px/48samples/Cycles/denoiseなしの各3画像を確認。雪は正方形基盤連続性・微細な起伏が改善したが粒状感・圧雪差・境界が不足。砂は風紋と粒状感が改善したが過度に反復する風紋・平板な基盤が残る。予備近景不合格、正式審査は完全3LOD候補と同一hashの画像が必要。証跡 docs/design/evidence/20261227-held-redesign-partial-near.jpg SHA256 3eb85c82bf0a79801674b1a35baf4658daa01bb33ce5ee99bebeefafac398278。元CI部分成果物→回復CIは同じ設計・同一予定試行。正式承認0、正式配置0、旧環境不変更。回復CI 52043892446 (3種)、52043968539 (4種) は原本保護成功・生成工程進行中。

- 回復3ジョブはBlender5.0.1取得成功後の不適切なクラスレベルRNA属性assertで失敗し、生成前に停止。ローカルBlender4.3.2で bpy.types.Material のhasattr=false、生成したMaterialインスタンスのhasattr=true を実証。インスタンス検査に修正。7種の前回回復ジョブの完了/失敗・正常レンダー未到達をGitHub Actions APIで個別に確認してから同一試行を復旧する最終技術再開を起動（成功済み候補の重複生成を禁止）。正式承認/配置/公開未実施。

### 最終技術復旧CI 52044258627・6候補の実画像審査確定
- 原本36 GLB保護成功。雪・砂・泥・雪山・氷・低木の3LOD実GLB計18件、実画像30枚、Khronos errors/warnings=0を確認、各ZIPのSHA一致。荒地は前回ジョブの停止確認待ちが上限120秒に達し重複防止ゲートで止まったため生成未完了、従来4回を保持。6種は技術合格だが写実不合格、正式承認0/26・2D配置0・公開なし。各候補の実SHAと画像SHA、理由は held-redesign-reviewed.json を参照。
- snow 5/5: 正方形と微細凹凸は改善したが、雪粒の密度差、圧雪の立体感、地面との境界が不足し遠景が平板。  near ec7f062c40d8bddc12314e3355dc7ba8387084f817e6d1806d472c2df27d349b
- sand 5/5: 近景の風紋は改善したが同方向の縞が反復し、mid/farで風紋が消失。細粒形状不足。  near 37c32d191e886647cf1367339fc2f29318b21516496884b4208ca1933c0504fe
- mud 5/5: 湿潤色は改善したが反対方向から白い過剰反射が目立ち、深さ・水溜まりと泥の形状差が未成立。  near 46e531feaa08e04244adac7d25906694a5ba80115ce3ad1fa9926328e411820f
- snowmountain 5/5: 雪岩の連続境界は改善したが山体に大きな尖峰と引き伸ばされた岩肌が残り、自然な地質層が不足。  near bfb2cb36467a0b8e82bd65821c291da90f3dad0e8f24aee0c766c6930228b3ce
- ice 4/5: 水面状の旧柄は消えたが一様な青い平板で固体氷の厚み・階層亀裂・透明感不足。純固体氷出典未確認。  near 13ec7d5c6470922bd28a81cac144d2683dacf5938f704994a3abafb80ca0a4a1
- shrub 5/5: 枝葉房の密度と近中遠の輪郭は改善したが幹の束と葉の人工的な角張り、枝先の自然な分岐・質感不足。  near f1e355694c19e9563734107eece691fac008e9d7785164a53bd56af7dc356ff9
- 証跡 docs/design/evidence/20261227-held-redesign-final-three.jpg (SHA256 d7c32698b4a8d97e2e0a0f8502a007835a5d68ca246f94b76caaf3c7d874d518)、docs/design/evidence/20261227-held-redesign-final-other-three.jpg (SHA256 873da20708729c8801e8a982cd48e6349bb6edcbd7b66276a74781b45987168b)。
- 承認ではなく、研究ブランチ限定の登録CIで実GLBと画像を回収し、原本12件を照合、対象6件の旧candidate hash/回帰番号を照合し、既存stageを用いて未承認候補を登録、実画像不合格履歴を記録する。雪/砂/泥/雪山/低木は5/5へ到達し原本保護に51 GLB（既存36+新15）へ拡張する。氷は4/5、適切な固体氷出典まで保留。研究ブランチ以外にpushしない。登録CI完了待ち、Pixel 8a実機性能非計測。

### 6件の未承認登録・原本保護の確定
- 登録CI 52044855281 stage success、実登録コミット 06ccd585073951ee1390b04cf8e8c5503a61019d。GitHubマスタ再取得で雪/雪山/泥/砂/低木=第5回不合格、氷=第4回不合格、荒地=第4回のまま、26件承認0を確認。保護対象17件51 GLBへ拡張、登録CIで旧12件と新5件の原本SHA照合success。ローカルの別コピーでも同一6候補登録を再現しapproved 0/frozen 17を確認。正式2D配置/3D/統合公開は実施していない。
- 荒地だけは先行job 160919346949がBlender準備中で、重複防止のため前回52044258627で生成しなかった。新しい専用ワークフローは前ジョブの失敗確定・完全候補未生成を最大10分待って確認し、登録済み6件を再生成せず荒地のみ第5回を技術復旧する。原本51 GLBの照合を先行し、未合格正式配置は禁止。荒地の生成成功/画像審査は未確認。


### 荒地の最終復旧待ち・独立7候補の登録ゲート再監査
- CI 52045048944 の原本51 GLB照合成功。旧job 160919346949 はBlender準備中でレンダー未開始、新jobは旧停止確認ゲートで待機（2026-12-27時点）。旧ジョブのログAPIは未完成で404、失敗確定前に重複生成しない。荒地回帰4/5を維持。
- 正確な候補metadataを再取得して独立7件を確認：広葉樹/針葉樹は写真PBR・Cycles実画像・個別ビューア・実機性能が未検証（16,740/19,320 triangles）、ガードレールはstructured_prototype、registrationReady=false。写真PBR研究4件は継ぎ目・写実実画像・Pixel 8aの検証不足、registrationReady=false。承認済みとして扱わない。既存正式配置0、登録候補26件承認0。
- 荒地が完全候補を出力し、実際の手動審査で不合格が確定した場合のみ、単一専用manifestのpushで該当CI 52045048944のartifactをSHA照合して最終履歴を登録する専用stageを準備。現時点ではmanifestなし、起動なし、原本/正式配置/公開は不変。登録の場合のみ保護18件54 GLBへ拡張する。


### 2026-12-27 荒地最終登録確定・次の原材料品質ゲート
- CI 52045048944 complete/success、artifact 17950870216 ZIP SHA256 d5392baa9baca203c2a5454edd35c79e35942bb98b3ab04d369a861c1d83fc3d、実GLB3件と実PNG/JPG5視点の一致を確認。礫/凹凸改善は確認したが地形の起伏、礫の立体密度/LOD外観、平板な外周が残るため第5回不合格。専用バッチ `.github/workflows/dev2-stage-held-wasteland.yml`、manifest `held-wasteland-reviewed.json`、stage CI 52046602434 success。登録commit 682ff39c1cb50c3906d5753525c5c0bc01ef7552、register 26件承認0・荒地5/5・凍結18件54 GLBを再取得確認。正式2D・統合・公開は変更なし。
- 氷は4/5を保持。固体氷の実写真としてTed.nsのバイカル湖上空写真（CC BY 4.0、元ページ https://commons.wikimedia.org/wiki/File:Трещина_на_льду_Байкала.jpg ）とJenn Richardsonの氷洞写真（CC0、 https://commons.wikimedia.org/wiki/File:Ice_Texture.jpg ）を原典で目視。前者はテクスチャ候補、後者は厚み/光学参照のみ。原本SHA1・寸法・サイズ固定で回収し、色の境界補正と亀裂マスク、normal/roughness仮説を分離する研究コードを新設。実測PBRではないため現行正式stageのCC0/ambientCGの出典ゲートは変更せず、最終回のGLB生成・承認は未実施。実写真入力と仮説マップを別々にレビューする。
- 独立並列の写真入力準備として植生Bark005/LeafSet030と道路設備Wood080/Rock051（CC0）を既存取り込み器で照合し、氷と3ジョブ並列。ガードレール金具の適切な写真素材と樹種/幹枝葉造形は未確定。研究CIはread-only、原本54 GLB照合、原本・回帰数・正式2D/公開無変更、出典欠落時停止。既存品質基準は維持する。


### 写真入力の実GLB試験（氷最終・独立植生/道路設備）
- CI 52046951962 全4ジョブ成功、3 artifact ZIPのSHA256照合完了（17950113674 ice, 17951215230 vegetation, 17950688755 roadside）。氷はTed.ns CC BY 4.0の写真を加工した色/亀裂/推定normal/粗さ（非計測）、氷洞写真は光学参考のみ。葉は秋の広葉樹LeafSet030、樹皮Bark005、木材Wood080/礫Rock051を使用。樹種未確定・針葉樹に流用しない。金属は写真源未確保の物理材質仮説であり写真PBRではない。
- ユーザーの最終回帰指定により氷の第5回を1回のみ隔離CIへ投入。厚さ16cm仮説、共有外周0、写真亀裂由来の微地形・IOR/coat、全LOD同源。既存CC0測量ゲートは緩和せず正式承認には独立資格検証が必要。秋葉の曲面個別メッシュと階層幹枝、道路設備の連続miterレール/斜路追従を独立に生成。3LOD実GLBを再importして5視点Cycles、SHAとKhronos検証。研究CIはread-only、54原本保護、正式registry/2D/公開未変更。実生成と画像審査待ち、氷は完全候補が生成された時点で第5回として履歴記録し、第6回は不可。再実行禁止。
