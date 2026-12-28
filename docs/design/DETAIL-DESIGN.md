## 2026-12-28 — エリンドル908区画・今後の開発計画
- 共通土台：4m×4m、四隅標高・方向可変、0/15/30/60/90度、側面90度、水平底面、共有境界、崖別メッシュ、衝突、GLB/LOD/PBR。
- 素材：既存70登録を監査し草原・土・砂・岩・高原・山岳・崖・植生・雪氷・海岸・水系・道路・橋・洞窟入口/壁/天井の不足を補完。無料商用可素材、写実審査、最大5回回帰、仮承認と正式承認を分離。
- 状態変化：四季、積雪、濡れ、泥、水たまり、燃焼、炭化、破壊、再生、水流・滝アニメーションと音同期。共通土台と表面を分離。
- 本土800＋離島108＝908陸地区画、各120×90セル、計9,806,400セル。46ステージ予約定義済み。標高・勾配・自然接続・河床・流向・街道・橋・植生密度を補正し全区画検査。街・塔は平坦、洞窟は高原掘削。
- 凍風洞窟のみ内部制作：高原実掘削、入口と街道、床壁天井、岩盤厚、曲線通路・高低差、照明・環境音、衝突、独立ステージ遷移、実画像・歩行検証。他は予約のみ。
- 2D唯一の正本、保存時3D生成・GLB/LOD/インスタンス最適化、動的ロード・解放、Pixel 8a負荷、歩行・カメラ・衝突検証。
- 運用：最新状態監査、独立工程を細分化・並列実行、設計書/CHECKPOINT逐次更新、品質基準維持。旧DEV/STAGE/PROD/MAIN/旧OW変更禁止。全修正後に明示許可を得てActions起動、DEV2統合公開。
- 優先：共通土台と素材制作を並列、全区画適用と洞窟を独立進行。上記は計画であり未実装・未検証項目を完了扱いしない。直前確認コミットb619780a。

## 2026-12-28 — 凍風洞窟入口・岩盤検査
- 2e8771aa: 洞窟宿主中心標高を入口+24m、境界12セルで連続補間。2cab1d5c: 内部座標変換・南入口・幅12m高さ8m契約。
- 82c356cf: 南側進入路の掘削セル定義、勾配15度判定、全床セルの岩盤厚8m検査。47ff6a07: 内部南境界3セル開口修正。
- 実行未検証。外部地形への掘削セル適用・側壁・街道接続・入口遷移・実画像検証は未完了。CI手動起動なし、skip ci指定。

## 2026-12-28 — 洞窟宿主地形と空洞初期実装
- 8bcd686c / 9068aff6: 本土・離島のcave型予約地をhighland-excavation、flat=false、P1_PLATEAU_V1へ変更。f1c2f0c1: 平坦標高拘束から除外。6ea17730: 平坦回帰検査対象を修正。宿主実標高と入口900mの整合は未検証。
- cave-excavation.mjs: 内部床・天井・境界壁・衝突メッシュの初期生成。入口開口位置、外部土台の実掘削、岩盤厚検査、法線、実行検証は未完了。CI手動起動なし、公開なし。

## 2026-12-28 — 洞窟は高原掘削方式
- 洞窟は高原・山岳・崖側面をくり抜く独立ステージ。街・塔の平坦予約地とは区別。入口座標・標高・方向を外部地形と共有し、空洞・天井・岩盤を専用メッシュで生成する。高さマップのみでは不可。
- 9f1e22d4: 凍風洞窟の掘削仕様、宿主EL-09-04、入口900m、天井岩盤厚8m暫定を登録。既存本土予約地はまだ平坦草原であり、宿主高原への変更、入口面解析、実掘削、他洞窟の予約仕様変更は未完了。CI手動起動なし。

## 2026-12-28 — 自然物と凍風洞窟
- 2cbfbb8f: 登録素材の樹木・シダ・小石を別レイヤーへ決定論的配置。予約地・道路・河川・30度超を除外。未実行。
- 29676445: 凍風洞窟独立2D定義60×48セル、3広間・3通路、壁8m暫定。norvein-cave-stage.mjsで床・壁配置を生成。入口遷移・壁方向/実高さ・衝突・天井・照明・実画像検証未実装。残り45予約地維持。
- CI手動起動なし、skip ci指定、公開なし。

## 2026-12-28 — 908区画2D/3D転送修正
- 952860ec: viewerの908転送キー・離島ID対応。507b4121: editor四隅標高を既存compilerのNW NE SW SE相対offsetへ変換。既存共有頂点・法線・分割meshを再利用。実行未検証。
- erindor-908.test.mjs追加。全区画境界・予約地全セル・崖primitiveの回帰検査コード。未実行。Actions手動起動なし、skip ci指定。公開なし。

## 2026-12-28 — 908区画2D接続
- 963c7281: 区画経路を4mセルの道路・河川・橋へ変換。134fb42f: 道路12m、河川8m/深さ1.2m、橋高さ、15度道路警告の暫定値追加。実形状未検証。
- 3c370a9c: erindor-908-editor.mjs、選択区画10800セルを登録済み素材ID・四隅標高・勾配付き配置へ変換。新規draft/transfer名前空間で旧保存を上書きしない。
- 8cb9d34a: 既存index.htmlの30区画アダプタを908区画アダプタへ変更。ブラウザ実行、既存viewerの転送キー互換、保存・3D反映、GLB品質、全セル検証は未完了。公開なし、CI手動起動なし、skip ci指定。

## 2026-12-28 — 街道河川経路・共通土台初期実装
- d2c2813e: erindor-network-908.json、本土34街道（28地域ステージ接続＋6主要都市間）、下り河川12（海岸区画到達8、未解決流域4）。区画経路のみ、4m経路・橋・離島街道・水文検証未完了。
- cb65ca32: erindor-terrain-base.mjs、四隅標高の共通上面、露出垂直側面、水平底面基準、衝突メッシュ、90度崖壁プリミティブ。底面ポリゴン省略、法線・LOD・崖配置・実行検証・2D/3D統合未完了。
- 旧ライン変更なし、CI手動起動なし、skip ci指定。自動起動未確認。

## 2026-12-28 — 908区画地形定義・予約地境界修正
- 離島8島108区画・11予約ステージを9cc0647eで登録。本土800と座標重複なし。合計908区画・46ステージ、凍風洞窟のみ内部制作対象。
- cef1c226で4mセルの決定論的地形選択、共有頂点標高、勾配・方位算出を追加。実行検証未完了。
- 本土の異標高予約地隣接を修正（ace432bf）、離島の3予約地標高を島内共通値へ調整（3a935066）。全908区画の異標高予約地隣接（斜め含む）0件。主要都市位置・標高維持。旧ライン変更なし、CI手動起動なし、skip ci指定。
- 残件：道路河川・90度崖専用メッシュ・全セル検証・2D統合・凍風洞窟内部・公開。標高補間の最高峰再現と実際の傾斜上限も要検証。

## 2026-12-28 — エリンドル800区画・共通可変土台（最新）
- 本土800陸地区画、離島108別管理、海域除外。不規則円形、30×36外接グリッド、区画480×360m、セル4m、本土864万セル、面積138.24km²、円形換算直径13.27km。秒速4mで直線55分、街道67分、山岳83分（経路概算）。離島込み908区画、156.9024km²。
- 標高0～2400m、北部雪山、西部山脈、中央平原、東部高原、南部低地。主要都市標高：ノルヴェイン650、セレスティア120、ヴァルグラス850、レアンドル180、イリス550、アルマレスト80、エストリア15m。都市48区画、町14、洞窟/ダンジョン/塔21、自然717。全ステージ水平用地。凍風洞窟900mを初回内部制作対象、残り予約。
- 離島計画：氷霧島12/850m塔、天星島8/600m塔、黒竜島16/1200m地下神殿、風待島8/150m漁村、翡翠島24/450m街洞窟、蒼海島32/700m港町城塞塔、灯火島4/100m灯台、忘却島4/80m地下遺跡。
- 共通可変3D土台：底面水平、勾配反対面・左右側面90°、平面G0=0°＋G1=15°/G2=30°/G3=60°/G4=90°。角度連続可変、四隅共有標高、境界法線連続、垂直断崖は上下境界分離と専用壁面。内部面除去。表面材質・植生・凹凸を土台から分離。春夏秋冬、雨、積雪、凍結、燃焼、焼失、再生、破壊でメッシュ/材質/衝突を変化、地盤変形は共有境界同期。共通土台生成・個別表面生成・接続処理の3分離。LOD/インスタンス/ストリーミング。全組合せGLB量産禁止。
- 実績：dev2-modules/objects/map-studio/erindor-mainland-800.json を160176f7で登録。800件、35ステージ、83予約区画、717自然、登録済み5地形ID照合済み。現時点は区画代表標高と予約定義のみ。未完了：海岸/河川/道路詳細、共有頂点標高、最初の20区画の詳細セル、離島座標、2D読込統合、GLB/3D/実機検証。旧ライン変更なし。CI手動起動なし、コミットにskip ci指定。

## 2026-12-28 — V4 顔構造改修（銀髪正面参考・未承認）
- [MANNEQUIN-V4-STRUCTURE.md](MANNEQUIN-V4-STRUCTURE.md) に設計、既存履歴保護、12追加構造制御、実皮膚縁根付きまつ毛、虹彩/眉/毛流、検査および制約を集約。通常CIは旧5回探索ではなく単発構造候補、legacy-fiveは手動維持。
- ローカル実GLB・再読み込み・Cycles正面と同一GLB髪なし正面を確認。13,380頂点／13,378クアッド、非多様体0、163骨、126モーフ（部分鎖定素材）、面反転0、左右独立・人体不変。目開口縦横比0.371→0.289。髪・皮膚・口鼻の写実/類似性は未合格。405,820三角形の高品質原本候補でPixel 8a/LOD・全素材CI未確認。registry/2D/公開は変更せず、旧ライン維持。

## 2026-12-28 — Phase1 198枠の先行仮登録（正式品質承認と分離）
- `dev2-modules/objects/map-tiles/phase1-temporary-catalog.json` に66種類×3 LOD=198枠を永続化（58abcec2）。候補IDは既存V1を継承し、正式registry 28件は変更しない。各LODの実GLBパスは未検証のためnull、placementReady=false。正式 photorealApproved=false。
- 既存2Dのコンボはこの仮承認台帳を読込（a7d4be9b）、各名称に「（仮）」を付け、実GLB未接続には「［GLB未接続］」を表示。未接続候補は配置可能資産mapに含めず、偽のGLB参照を生成しない。
- 完了：66候補の仮登録と2Dコンボの表示コード。未完了：198実GLB照合・紐付け、実ブラウザ表示、2D保存、3D公開。GLBが接続された候補から順次配置可能化する。品質改善・正式承認はその後も独立して進める。

## 2026-12-28 — 198 GLB記録と仮承認2D統合の再監査（追記）
- 過去のV1 CIには66候補×3 LOD=198 GLBと198 PNGの生成成功記録がある。一方、現行のsource-backed実ファイルSHA照合は7候補×3 LOD=21 GLBであり、V1の198個すべての現物・出典・再読込レンダーは未再検証。198の生成記録を否定せず、21の検証数と混同しない。
- dev2-objects registry.json は28候補（map_tile 26、その他2）。2026-12-28の開発変更 aee6cde4 で28件に temporaryApproval=true を設定、object-graph.mjs dcbc894a で仮承認候補を既存2D/3Dの選択候補に含め、map-studio/index.html b67cf3a6 で名称末尾に「（仮）」を付与。正式 approved=false と品質審査フラグは維持。専用仮承認プレビュー画面は削除済み。
- 注意：28件の candidateModel は文字列参照があるだけで、全28 GLBの実ファイル存在は未検証。2D/3D実表示、保存、公開成功も未検証。仮承認は品質合格ではない。ファイルの404やロード失敗を実機で確認し、実在する候補だけを残す必要がある。
- 既存設計の「未承認品は2Dへ流さない」は正式公開経路に適用する。ユーザー指定の仮承認開発プレビューは明示フラグ付きで区別し、品質審査・正式公開の基準を緩和しない。
- 次：過去V1の198 GLB成果物を再回収・SHA照合、66種類にLOD3段を対応づけ、実在確認済み候補のみ既存オブジェクト一覧に統合。2D正本を破壊せず100区画へ配置・保存、3Dロード・公開を検証。旧ブランチ保護。

## 2026-12-28 — CI 52128432650 completed and visually reviewed
- All seven jobs success; 7 artifact ZIPs opened, 21 GLB SHA256 matches, 28 render PNGs reviewed. FERN r2 LOD fixed (780/420/180 triangles). PATH_FOOT r3, FOREST_GRASS r3 and RIVERBANK r3 remain visually REJECT; BOULDER r1, LEAF_LITTER r1 and SCATTERED_PEBBLES r1 HOLD. Zero formal approvals, registry/2D/published zero. Details: docs/design/DEV2-198-RUN-52128432650-REVIEW.md. Next: correct grass substrate, path geometry and water optics without quality relaxation or revision-history reset.

## 2026-12-28 198 GLB artifact visual and SHA audit (49eb9d74)
- Downloaded all seven Run 52125985595 artifact ZIPs. Inspected 28 PNG renders; GLB header, byte length and manifest SHA256 21/21 PASS (7 candidates x 3 LOD). Source manifests inspected, independent upstream source validation outstanding.
- Image findings: BOULDER appearance promising but game/device gate pending; LEAF_LITTER and SCATTERED_PEBBLES HOLD; FERN, PATH_FOOT, FOREST_GRASS, RIVERBANK REJECT. FERN near/mid/far triangles all 784, not effective LOD reduction.
- No fresh GLB rebuild, CI run, new revision, formal approval, placement or publication. Remaining 59 candidates pending. See docs/design/DEV2-198-ARTIFACT-IMAGE-AUDIT-20261228.md. All legacy and quality gates protected.

## 2026-12-28 198 GLB 7-lane GitHub audit (93ee3c85)
- Actions 52125985595: 7/7 success, 7 artifacts unexpired (2027-01-17 UTC); head ca565392. CI technical success only.
- Source-backed pilot 7 candidates / 21 unique LOD slots, 30 GLB outputs including nine revised outputs, 40 PNG documented; formal approval/registry/2D/3D all zero. 59 candidate slots pending.
- Review evidence: source-backed-pilot/REVIEW.md and qa-result.json. No fresh ZIP pixel review, new GLB generation, visual revision, or mobile benchmark in this audit.
- New audit record: docs/design/DEV2-198-AUDIT-20261228.md. Preserve quality gates, five-revision limit, legacy branches and histories. Do not place or walk before formal approval.

## 2026-12-27 DEV2 198 実ソース再設計・ローカル実GLB/画像審査
- 旧V1/V2候補・5回履歴は保護。真の写真PBR/実モデルを使う別設計V3_SOURCE_REDESIGNとして7独立系統代表（66枠のうち7枠）を実生成。Blender 4.3.2で近中遠21 GLB、道/草境界/川の修正9 GLB、計30ファイル・40再読込Cycles画像を生成し、全SHA・埋込素材寸法・三角形予算・画像デコード検査を通過。
- 外観のみ大型岩1枠合格水準、6枠保留/不合格。正式承認0、2D配置0、公開0、Pixel 8a実測未確認。残59枠は源素材と固有造形待ち。木原本回収済、旧LODは樹冠欠落のため不可。198全体/歩行フィールドの完成ではない。
- 新規重複workflowを作らず、既存 dev2-phase1-v2-visual-evidence.yml を限定7独立laneの源素材復元・技術リトライ・GLB再読込/レンダー・ハッシュ検証専用へ置換。dev2-objectsの限定path pushで起動、公開/registry書込み禁止、主観品質の自動合格禁止。素材Artifact期限切れ時は該当lane停止（再取得/永続原本が必要）。
- 実作業/目視根拠/LOD集計: `dev2-modules/objects/map-tiles/source-backed-pilot/REVIEW.md`, `qa-result.json`, `scope.json`。詳細: [DEV2-198-PHOTOREAL-REDESIGN.md](DEV2-198-PHOTOREAL-REDESIGN.md)。旧環境変更なし。CIは別途確認。

## 2026-12-27 DEV2 汎用人体マネキン V3 初回実装・ローカル実画像審査
- 詳細は [MANNEQUIN-V3.md](MANNEQUIN-V3.md)。独立実装 `dev2-modules/characters/mannequin/v3/`。索引クアッド3342面・3344頂点の単一連結閉曲面。骨盤・首・左右腕脚・五指・眼窩・口・耳を連続分岐し、楕円体結合、Skin、voxel remeshは採用しない。
- 標準素体・独自女性（装備なし、独自髪）の近中遠6 GLBを実生成。53骨・近中31モーフ・遠モーフなし、全再インポート成功（4ウェイト、正規化誤差1.5e-7以下）。源メッシュ非隣接面交差候補0。正面・側面・背面と顔拡大の実画像を目視。顔・髪・人体ディテールは写実未達なので不合格、承認/配置/公開すべて不可。
- 体型・顔・髪可変パラメータ、ランドマーク支援の画像合わせ・肌アトラス入力契約、独立CIを追加。自動ランドマーク認識、詳細表情/関節補正駆動、5趾、商用品質UV/PBR、Pixel 8a実機性能は残る。特定既存ゲーム人物の再制作は行わない。
- 開発コミット 3436d075 / 61296731 / 1f4192bf / 969038b1 / 19a4ed47 / 6ff6268d / 0302d00f / CI 61632e16 / 設計 15155daf。Run 52119141151 completed/success。topology-contract、generate-and-roundtrip (base)、generate-and-roundtrip (original-female) の全3job成功。Artifact 17980615278（標準）、17979599946（独自女性）を確認。CI構造合格のみで、ローカル実画像の写実不合格・承認/配置/公開不可は維持。旧環境・既存資産・過去履歴保護、DEV2の未承認配置ゼロ。

## 2026-12-27 連続クアッド人体ベース生成の独立試作（cdbf7433）
- `dev2-modules/characters/mannequin/topology_base.py` を新設。骨盤から胸郭・首・頭・両腕・両脚までの単一連結グラフを構成し、Blender Skinモディファイアで連続したクアッド主体の表面を生成。形状寸法は既存 `body_parameters.profile` を使用。
- `test_topology_graph.py` にグラフ連結検証、`dev2-mannequin-quad-topology.yml` に独立Blender生成・3方向画像・GLB・検査レポートを追加。GLBは現段階では未リグ・未承認のトポロジー候補で、従来正式生成器はまだ変更しない。
- 制限：顔・五指のエッジループ、筋肉・関節の自然形状、UV・ウェイト・IK・写実品質は未完成。Skin出力の接続状態・実画像はCI結果で確認する。失敗時はログから回帰修正し、品質ゲートを緩和しない。

## 2026-12-27 連続人体プロキシへの変更（c1620b82）
- ユーザー実画像で、楕円体パーツが離れた不自然なマネキンを確認。これを正式な人体品質として扱わない。
- `continuous_body.py` を新設し、Blenderのvoxel remeshで各パーツを一体化したメッシュに置き換え、既存の共通ボーンへ最大4ウェイトでスキニングする。LODごとにボクセル寸法を変更。GLB manifestに surface_audit を記録する。
- 制限：解剖学的な顔・手指・関節のトポロジーはまだ未完成。元の離れた部位間に実際の交差がなければボクセルリメッシュだけでは接続されないため、生成プレビューの実画像審査で接続状態を確認し、未接続なら補間ブリッジを追加する。写実品質未承認、2D配置禁止。
- 開発コミット c1620b82。CIと実画像は確認待ち。

## 2026-12-27 Blender実リグの関節・アクション整合性監査（24d5bb1c）
- `rig_anatomy_audit.py` と `test_rig_anatomy_audit.py`、独立CI `dev2-mannequin-rig-anatomy-audit.yml` を追加。生成時に骨格必須20ボーン、関節可動域Limit Rotation、共通歩行アクションからの対応ボーンを監査し、不整合ならGLB出力前に失敗させる。
- `generate.py` のmanifestに `rig_audit` を含める。検査はBlender内部の実リグ対象であり、GLB再インポート時の拘束・IK・接地・写実品質を保証しない。
- 開発コミット24d5bb1c。既存生成ジョブは順次キュー投入、CI成功・GLB画像品質は確認待ち。旧環境は変更せず、未承認モデルの配置禁止を維持。

## 2026-12-27 共通アクション→汎用リグ対応（04263d30）
- `action_rig_adapter.py` を追加。共通アクションの shoulder/elbow/wrist/hip/knee/ankle/toe と既存Blenderリグの upper_arm/forearm/hand/thigh/shin/foot/toe を対応付ける。既存 `humanoid_motion_retarget.py` の歩行等のサンプルを変換する `adapt_action` を提供。
- 既存リグに独立前腕回旋ボーンがないため、forearm（回内回外）の非ゼロ角度は上書きせず未対応と記録。IK・接地・GLBランタイム制約は未実装、アクションの実再生・写実審査は未合格。
- `test_action_rig_adapter.py` と独立 `dev2-mannequin-action-adapter.yml` を追加。CIは実行結果の確認が必要。
- 以前の生成失敗 Run 52110766712/52110766767 は Blender の ModuleNotFoundError: body_parameters。修正 c47ce0bb はスクリプトディレクトリを sys.path に追加。修正後のGLB生成ジョブの成否は別途確認。

## 2026-12-27 人体関節可動域のBlenderリグ適用（6ce41c93）
- `rig_joint_limits.py` を追加。既存 `joint_combat_contract.py` の近似可動域（肩・肘・手首・股・膝・足首・足指・首・脊椎）を、生成GLBのBlenderポーズボーンにローカルXYZ Limit Rotation制約として適用。リグ骨名の対応表と制約数を検査する。
- `test_rig_joint_limits.py` と独立CI `dev2-mannequin-rig-limits.yml` を追加。生成器の身長・体重・体格可変機能は維持。共通アクションのリターゲット、IK接地、臨床的な人体可動域、連続人体メッシュ、写実品質は未達。GLBのアニメーション再生側でBlender制約が自動的に強制される保証はないため、アクション出力前に姿勢をクランプする実装が別途必要。
- 現状は候補未承認、2D配置不可。既存DEV系ブランチ変更なし。

## 2026-12-27 汎用マネキン可変体型バッチの実装
- 開発コミット e77a6b08：body_parameters.py と test_body_parameters.py、独立CI dev2-mannequin-body-parameters.yml を追加。生成スクリプトは --height-cm / --mass-kg / --build-type (slim,standard,muscular,large) を受け取り、骨長・肩腰幅・軟部組織の楕円断面をパラメータ調整。既定値は女性170cm/65kg、男性180cm/78kg。身長120〜210cm、体重30〜150kgを入力検証。
- 体重→形状は暫定的な体積比による近似であり、実測人体統計・物理質量計算・筋骨格変形ではない。既存メッシュは楕円の工学試作で写実未合格。骨格IDは保持し、共通アクションの本格リターゲットと関節制約のBlender実適用は未実装。
- 次：生成CIで異なる身長/体格のGLB・3方向PNGを比較、骨長とメッシュ整合性を確認。解剖学的関節可動域とIKの実装は別工程。画像認識はマネキンパラメータ推定・テクスチャ適用に使い、ゼロからの3D復元はしない。
- 地形V2 Run 52108646537 と人物CI Run 52110036159 / 52110036151 / 52110036125 / 52110036144 は success。ただし品質承認は別途必要。

## 2026-12-27 汎用女性マネキンと画像認識バッチのモード分離
- 既存の `female-reference-mannequin-001` は参照整合性維持のためIDを変更せず、表示名・種別を「汎用女性マネキン（人体可動検証用）」に変更。楕円メッシュの既存GLBは generic_mannequin / 未承認・配置不可として扱う。過去Artifactのファイル名 female_lod*.glb は維持し、既存履歴・共有資産は保護。
- `female_reference_candidate.json` は generic_mannequin と明示し、画像認識無効・元画像一致評価対象外。画像認識バッチ `image_regression_batch.py` は reference_candidate モードだけを受け付け、generic_mannequin での採点を拒否する。回帰履歴は誤った候補に記録しない。
- 将来の画像参照人物は別candidate IDと参照画像・部位マスク・実レンダリングを登録し、reference_candidate モードでのみ最大5回の手動審査を行う。画像認識そのもの（写真から自動3D形状復元）は未実装。品質基準緩和・自動合格なし。
- 既存の女性マネキン生成CIは6GLB・3方向プレビューを継続生成する。人物一覧の削除保護対象IDは変えない。旧DEV/STAGE/PROD/MAIN/OWは変更しない。

## 2026-12-27 DEV2 人物候補・並列契約QA監査（コミット準備）
- 開発ブランチ dev2-objects。女性マネキン生成 Run 52108678467 は female-prototype / asset-lifecycle とも success。Artifact 17975916968（未承認、2027-01-03期限）を確認。GLB/正面・側面・背面PNGの存在チェックはCI通過したが、画質・画像一致・可動・スマホ実機は未承認。
- 人物レジストリに female-reference-mannequin-001 を未承認・配置不可で登録。専用資産管理画面 dev2-character-assets.html と人物スタジオ導線を追加。削除対象は専用生成フォルダのマニフェスト列挙ファイルに限定、共有参照・他人物参照は保護、事前表示と人物ID再入力と競合検出。削除は未実施、Git履歴は保持される。現UIの参照走査は他人物JSON中心で、全形式・外部リポジトリ参照までの完全保証ではないため、実運用前に追加監査が必要。
- 独立4系統 lifecycle / image-regression / skeleton-contract / registry-ui-contract の並列CIを追加。静的契約検証はブラウザE2E・写実審査・削除実行の代替ではない。
- 地形V2 Run 52108646537 は監査時 in_progress。独立実行として継続、未承認候補を2D/3Dへ配置しない。人物と地形の工程は互いの待ち合わせ不要。
- 今後：新CI結果確認、3方向PNGの実画像審査と参照画像照合、骨格実機動作検証、人物一覧のブラウザE2E、地形7系統のGLB実検査・人手品質審査。旧ブランチ・V1原本は変更しない。

## 2026-12-27 V2生成CI復旧確認（Run 52097365048）
- GitHub Actions Run `52097365048` は `completed/success`、head SHA `183c0121bac3a0fcd4f4bc61ea6561b48e01f76b`。terrain/relief/vegetation/water/road/transition/detail の7独立jobがすべてsuccess。初回失敗Run `52097098845` のnumpy不足に対する修正後の生成CI復旧を確認。
- 未承認Artifactは7件：terrain `17971047267`、relief `17971312101`、vegetation `17970919472`、water `17970924723`、road `17971346407`、transition `17971052678`、detail `17970902773`。いずれも照会時expired=false。
- **検証範囲**：7jobとArtifact存在の確認のみ。ZIP内部198 GLBの個別検査・near/mid/far実画像レンダリング・人手写実審査は未実施。V2正式承認0、2D配置0、3D反映0。CI成功を品質合格として扱わない。
- 次工程：Artifact展開→66候補×3LODのGLB構造・ID・ライセンス・LOD検査→カテゴリ別レンダリング→毎回実画像の人手審査→合格品のみ承認。V1原本・旧環境・既存回帰履歴は保護する。

---

# SILVER REIGN DEV2 — 現行設計・引き継ぎインデックス（2026-12-27）

> この冒頭が最新の正本要約。以下の詳細節は履歴・実装根拠として保持し、過去の「最新」表記より本節とGitHub最新状態を優先する。作業前にCHECKPOINT、設計書、ARCHIVE、registry、候補回帰履歴、CIを再取得すること。

## 1. 現行環境と保護
- リポジトリ：`yamadayoshitaka/hai-gin-rpg`。開発`dev2-objects`→統合`dev2`→公開`yamadayoshitaka/hai-gin-rpg-dev2`。
- 旧DEV/STAGE/PROD/MAIN/OW、V1原本、候補審査履歴、正式registry、唯一の2D正本は無断変更禁止。
- 商用利用可能な無料OSS・素材のみ。Pixel 8a向けnear/mid/far LODとPBR、描画/メモリ最適化。CI成功は写実品質合格ではない。
- 唯一の経路：オブジェクト一覧→実GLB実画像を人手写実審査→正式承認→2D正本配置・保存→全体最適化→3D反映→統合公開。未合格品の直接配置は禁止。
- 各候補の回帰は最大5回、各回実画像の人手審査。上限到達時は旧履歴保護と抜本的別設計・別IDのみ。V2も自動合格・自動回数リセット禁止。

## 2. 直近の確定実績
- V1系66候補×near/mid/far=198 GLB生成成功（Run `52094774437`、7/7）。構造監査Run `52095346284`、7/7成功。198画像生成Run `52095319331`、21/21成功。
- V1系の修正版near66画像を実際に目視審査し**66/66不合格、写実合格0**。候補別判定：`dev2-modules/objects/map-tiles/phase1-near-visual-review-66.json`、commit `0cc2711b`。mid/far画像は生成済み・目視未審査。
- 200区画の設計専用配置案はQA 4/4成功（Run `52093525028`）。正式2D正本へは未配置。
- V2別設計候補66件：`phase1-v2-redesign-backlog.json`、commit `9744fcab`。設計安全QA Run `52096906069`、7/7成功。V2候補は設計専用で承認・配置なし。

## 3. 最新障害・修正と未検証点
- V2専用Blender生成器：`dev2-modules/objects/map-tiles/build_phase1_v2_redesign.py`（commit `ff0215e7`）。7カテゴリ並列CI：`.github/workflows/dev2-phase1-v2-glb-build.yml`（commit `f30cb652`）。
- **失敗Run `52097098845`：7/7ジョブ失敗。原因はBlender glTF exporterの`ModuleNotFoundError: No module named 'numpy'`。**
- 修正commit `183c0121`：CIにBlender内部`numpy`の存在検査と不足時のみ`python3-numpy`導入を追加。**修正後の再実行成功は未確認**。次の担当は新Runの実行結果とログを確認すること。失敗ならBlender内部Pythonの`sys.path`とapt配置を診断し、無根拠な成功宣言をしない。
- V2実GLBは現時点で全件成功未確認。V2実レンダリング・写実審査も未実施。正式承認0、正式配置0。

## 4. 次の独立並列実行レーン
1. **CI復旧**：V2 GLB生成Runの再検証、numpyとBlender依存関係の診断、7カテゴリ×3LODのGLB形式/候補ID/未承認ゲートを確認。
2. **造形**：terrain7・relief12・vegetation7・water11・road10・transition14・detail5を独立ジョブで改善。単純な平板・石畳・多面体・棒状植物・洞窟の偽開口を解消する。写実基準は緩和しない。
3. **画像審査**：V2実GLBのnear/mid/farを生成、実画像を毎回人手で審査。旧V1画像との比較、回帰5回上限、候補ごとの不合格理由を保存。品質合格前は承認不可。
4. **世界設計**：200区画の計画専用マップと91種のタイル定義を並行改善。未承認候補の正式2D配置は禁止。
5. **統合/公開**：合格候補が出た場合に限りオブジェクト一覧正式登録→2D保存→3D反映→統合/公開。既存DEV2契約QA（REG04/05/07・承認配置・隔離統合）を回帰確認。
6. **報告と記録**：完了/実行中/未着手、Run/コミットSHA、実画像審査数、合格数、正式配置数を混同せず記録。CHECKPOINTへ原因・変更・検証・残課題を追記。

---
## 恒久必須：全候補の独立並列進行（2026-12-27 ユーザー明示指示）
- 対象は現行registry全28候補（今後増減時は自動棚卸し）。低木・ガードレールだけに限定せず、**先行2候補／地形／植生／道路・水系**を独立ジョブで同時進行する。あるカテゴリの不合格・回帰待ちで別カテゴリを止めない。
- 各候補IDについて旧審査履歴、回帰回数、GLB/LOD実在・形式、実画像、商用ライセンス、実地形/接続、Pixel 8a負荷の証跡を照合。過去IDと新IDを混同しない。
- 依存関係を守り、各独立ラインは「候補生成・個別最適化→実GLB画像を毎回人手確認→品質合格→正式承認→唯一の2D正本に配置・保存→全体最適化→3D反映→統合公開」。未合格の直接配置は禁止。
- 回帰は候補IDごと最大5回、各回画像目視。上限到達候補は凍結し、別設計・別IDの明示許可がある場合のみ新系列を開始。品質基準の緩和、旧原本・旧DEV/STAGE/PROD/MAIN/OW変更は禁止。
- CIは対象別の独立matrix/jobを使い、全件棚卸しと各カテゴリの検証結果をArtifact化する。ジョブ成功は正式品質承認ではない。端末実測を偽装しない。
- 完成率は「2D正式配置保存=100%」とし、候補IDごと証拠のある工程のみ算定。旧候補の審査進捗を別IDに自動移植しない。次回以降、全件を並列に進めた結果とブロッカーを報告する。

---

## 2026-12-27 地形接地診断の実装更新（最新）
- `dev2-modules/objects/unified/engine/nature/audit_candidate_terrain_geometry.py` は、原本GLBの座標・境界・三角形数を維持し、起伏のある合成高さ関数上の6地点で接地を検査する。コミット `01bd8954`。
- `6e7d8ddf` でGLBピボットを各地点の地表に置く**仮定**を明示し、各頂点の地表との高低差、最小/最大クリアランス、5mm相当閾値を使った潜り込み頂点比率を追加。GLB座標単位の実寸・実2D配置ルールを未照合のため、5mm相当は暫定数値閾値であり合否判定に使用しない。
- 並列CI `dev2-candidate-terrain-qa.yml` の旧Run `52081195712` は2jobともsuccess、未承認Artifact2件生成。改善後Run `52081541992` は確認時点queued。実地形・曲線接続・当たり判定・Pixel 8a性能の承認を意味しない。
- 正式合格0、2D配置0、3D反映0を維持。実際の2D高さ基準・配置変換と比較してから画像審査、実機性能検証、正式承認へ進む。旧DEV/STAGE/PROD/MAIN/OWおよび旧GLB原本には変更しない。

---

## 2026-12-27 現行最優先：新設計候補の実地形QA（引き継ぎ用）
- 参照正本：[TERRAIN-DEVICE-QA-GATE.md](review-batches/20261227-redesign/TERRAIN-DEVICE-QA-GATE.md)、[審査README](review-batches/20261227-redesign/README.md)。本節は現在の状況を要約し、過去の研究履歴を置換しない。
- 低木 `NATURE_OAK_THICKET_BRANCHING_V2` 4/5、ガードレール `FIELD_GUARDRAIL_HEWN_MODULAR_V2` 3/5。単体写実画像は合格水準、最新6 GLBのKhronos検証はエラー0・警告0。ただし正式承認・2D配置・ゲーム内3D反映はすべて0。マスタの `approved=false`、`registrationReady=false` を維持。
- 氷 `NATURE_ICE_FRACTURED_SOLID_V2` は5/5最終不合格、再実行禁止。抜本的に別設計・別IDの新候補のみ、過去の明示許可と履歴保護を厳守する。
- 追加実装：`nature/render_candidate_terrain_qa.py` と `.github/workflows/dev2-candidate-terrain-qa.yml`。独立テスト地形で2候補×3LOD×3視点＝18 PNGと未承認レポートを生成する設計。**これは平坦なQA専用地面であり、実際の起伏・道路勾配やPixel 8a実機性能を証明しない。**
- 初回Run `52080444287` 失敗：UbuntuのBlenderがOpenImageDenoise非対応なのにCyclesデノイズ有効。修正 `64f4df79` でscene/view layerのデノイズ無効化。再Run `52080673718` は最終確認時点でin_progress。画像生成成功・実画像合格を未確認のまま主張しない。
- 次の順序：再Run完了・Artifact 18 PNGとJSON確認→実画像目視→実地形の継ぎ目・接地・曲線/勾配・当たり判定→Pixel 8a実測→全ゲート合格時だけ正式承認→2D保存→3D反映→統合公開。旧DEV/STAGE/PROD/MAIN/OWには触れない。

---

# SILVER REIGN DEV2 詳細設計 — 現行仕様インデックス

> この文書は設計決定と研究履歴を併記しています。**現行の品質ゲートは以下を優先**し、過去の成功Run・研究候補を正式承認と混同しないでください。実行履歴は [CHECKPOINT.md](CHECKPOINT.md)、旧履歴は [archive/CHECKPOINT-2026-12-26-HISTORY.md](archive/CHECKPOINT-2026-12-26-HISTORY.md)、変更要約は [CHANGELOG.md](CHANGELOG.md) を参照。

1. **唯一の導線:** オブジェクト一覧（GLB必須）→ 個別GLBの実レンダリング画像検査 → 写実品質合格 → 2D正本へ配置・保存 → 3D反映 → dev2統合・公開。数値ゲートだけで承認しない。
2. **品質と回帰:** 全資産に造形/PBR/継ぎ目/LOD/性能/ライセンスを検査。回帰は最大5回、毎回実画像を確認。5回で不合格なら停止し、履歴を保持して基準を緩めない。
3. **並列化:** 独立素材は並列生成可能。ただし同じ研究候補のCIを重複起動せず、代表素材の原因を特定してから横展開する。
4. **現在の樹木LOD課題:** 三角形カード方式はシルエット数値合格でも実画像で葉が破片状となり不合格。完全葉島間引き方式はシルエット不合格。未承認のため2D配置・3D公開禁止。最新CIはCHECKPOINT参照。
5. **環境保護:** 開発 `dev2-objects`、統合 `dev2`、公開 `hai-gin-rpg-dev2`。旧DEV/STAGE/PROD/MAIN/OWは変更禁止。無料・商用利用可能なOSSのみ採用。Pixel 8a性能検証は別途必須。

---


過去の詳細設計・研究記録: [archive/DETAIL-DESIGN-RESEARCH-2026-12.md](archive/DETAIL-DESIGN-RESEARCH-2026-12.md)。過去の実験は正式承認を意味しません。

## 5L. 2026-12-25 実写植生アトラス移行の実装状態と引き継ぎ判定
- **状態を厳密に区別**：§5Kの「未実装」は設計策定時の記録。現在は入力検証器 `nature/validate_vegetation_atlas.py`（`32612849`）、独立Blender生成器 `nature/build_photo_atlas_blender.py`（`98abf460`、互換 `5642e418`、群落配置 `bc35f7dd`）、回帰テスト `nature/test_validate_vegetation_atlas.py`（`b5f15a3a`、`7ee3625f`、`bf6354b3`）が**コード実装済み**。実写素材・実GLB・Cycles画像・実機表示は**未検証**であり、写実合格はゼロ。
- **素材取得検査**：`nature/photo_source_candidates.json`（`73adb713`）にambientCG Foliage005/007/008のPhotometric Stereo・CC0候補を記録。Grass002はProceduralなので実写植物アトラスとして不採用。`nature/inspect_photo_sources.py`（`9aa62499`）と`.github/workflows/dev2-photo-source-inspection.yml`（`42e1c953`）で公式ZIPの画像寸法・SHA256・Opacity有無を検査しArtifactに記録する。Run `51668243013` は起動確認済みだが結果未確認。**ZIPにOpacityがあっても葉の独立シルエットとは限らない**ため、出力画像の目視と領域抽出が必要。
- **入力契約**：manifestはassetId、sourceUrl、author、license/licenseUrl、commercialUse/redistribution/modificationの明示true、captureMethod（photography/photogrammetry/photometric_stereo）、retrievedAt、color/alphaの実ファイルとSHA256、UV regionsを要求。透過と不透過の両方を検査。形式検査だけでライセンス真偽や写真由来の真正性は証明できない。証拠と素材を必ず照合する。
- **生成器の限界**：現行生成器は両面アルファPBRカードの近中遠GLBを未承認で書き出す**プロトタイプ**。BVH地形接地、茎接続、境界の非矩形化、適切なインポスター、実機オーバードロー、GLB再読込、Cyclesレンダリング、個別ビューア接続は未実装または未検証。GLBの出力自体を品質合格と誤認しない。
- **品質・履歴保護**：`NATURE_REBUILD_GRASSLAND_REVISION`、`NATURE_REBUILD_FLOWERMEADOW_REVISION`、`NATURE_REBUILD_GRASS_REVISION` は5回不合格のまま `active=false`。自動第6回・同一候補上書き・2D配置は禁止。独立候補を新設する場合も方式・素材・造形が実質的に変わった実証を先に残し、単なるID付替えを禁止。既存良品とエリンドル2D原本を保護する。
- **CI区別**：旧自然物Run `51667729570` はregression/eligibility成功、generateは上限到達により正常skip。新アトラス生成器のBlender実動作や実写品質の成功ではない。最新変更のRunは都度確認し、成功/失敗/未確認をCHECKPOINTへ追記する。
- **次の最短実行順**：①Run `51668243013` の結果・ログ・Artifact確認、②素材実ファイルの色/Opacityと権利の検証、③有効な写真植物シルエットを抽出してmanifest/UV生成、④Blender独立GLB生成・再読込・Cycles近中遠画像取得、⑤共通マスタの非アクティブ候補として登録して専用ビューアで実画像審査、⑥品質合格した場合だけ2D原本配置・保存→3D実描画→統合・公開。並列で既存回帰を走らせる。
- **設計最適化ルール**：約10往復ごとに現行設計・原本アーカイブ・実装・Actions・CHECKPOINTの矛盾/重複/未解決を監査する。追記で済む箇所は重複節を増やさず統合し、過去の履歴・不合格証拠を削除しない。


## 5M. 全マップチップ並列回帰・写実化工程（2026-12-25）
- 草原だけでなく、草・花・樹木・低木・岩・山・崖・道・石畳・川・滝・浅瀬・砂・雪・氷・泥・林床・荒地・溶岩を対象とする。既存良品・共通マスタ・単一2D原本は保護する。
- 全資産に共通する工程：既存GLBと出典の棚卸し→実体/材質/LOD/継ぎ目/性能の回帰→個別3D描画と写実判定→必要なものだけ再生成・再検証→共通マスタでの有効性確認→品質合格品だけ2D配置→3D読込・統合・公開実描画。
- 草原の独立試作は `meadow-vegetation-only.glb` と検証用地面込みGLBを分離する。GLB出力と構造検査が通っても写実合格とはしない。既存地形との接地は未完了。
- 回帰監査バッチ `nature/audit_asset_categories.py` と並列CI `.github/workflows/dev2-parallel-asset-regression.yml` を追加。6カテゴリを独立ジョブで監査し、レシピ構造と未検証の品質証拠をJSON出力する。樹木カテゴリは現行レシピに該当キーがなく不足を報告する。
- **現在の自動化範囲**：レシピ構造監査・品質証拠不足の可視化のみ。実GLBの写実評価・自動形状修復・PBR写真検証・LOD/スマホ性能・2D→3D実描画の全件自動修復は未実装。CIの成功を品質合格に読み替えない。
- 並列作業ではカテゴリごとに対象を分離し、品質不合格の候補は配置しない。生成器の依存ツールは存在・バージョンを先に確認し不足時のみ導入。約10往復ごとに設計と実装を照合する。

## 6. 記録と引き継ぎ
- [CHECKPOINT.md](CHECKPOINT.md) に最新の実測進捗、未解決、次工程、検証/公開状態を記録。
- [CHANGELOG.md](CHANGELOG.md) は変更履歴の索引。完全な変更理由・対象ファイル・SHA・Run・実画像判定は[全文保存版](DETAIL-DESIGN-ARCHIVE-20261225.md)に保全。
- 新規変更では原因、修正、対象、コミットSHA、検証、公開、未解決を記録。過去の未検証記録を成功扱いしない。



## 5N. 2026-12-25 GLB監査の段階的実装
- Run `51717459463`: 6カテゴリのレシピ構造監査は全件success。写実品質の認定ではない。
- `nature/audit_asset_categories.py` は `--glb <path>` を繰り返し指定でき、明示したGLB実体のSHA256、GLB v2構文、メッシュ、PBR材質定義、UV、テクスチャ存在、インデックス三角形数を読取専用で記録する（SHA `b5999ab9791338ae951cad6513dbd8ae09113cb2`）。不備はエラーとして停止し、修正・承認・配置はしない。
- 監査の対象GLBをマスタから自動列挙する接続、実PBR画像の品質、接地・継ぎ目、Cycles複数視点、LODとAndroid性能、原因別安全修正は未完了。これらの証拠が揃うまで `qualityReview` は不合格/未確認を維持する。樹木レシピ欠落は調査対象。


### Blender/GLB生成の共通依存環境ゲート（2026-12-25）
- GitHub ActionsでGLB生成・レビューを行うワークフローは、個別のBlender/NumPy導入コードを重複させず、`.github/actions/setup-blender-glb/action.yml` を `actions/checkout` 後に呼び出す。
- 共通アクションは Blender 本体、Blender内蔵Pythonからの NumPy import、glTF/GLBエクスポーターの存在を検査する。既に使えるものは再インストールせず、不足時だけ導入する。依存が解決しなければ生成前に失敗させる。
- 適用済み: `.github/workflows/dev2-guardrail-candidate-review.yml`、`.github/workflows/dev2-meadow-geometry-review.yml`。今後の人物・建造物・マップチップ生成にも同一ゲートを適用する。
- Run `51719046959` の Blender 5.0.1 GLB出力失敗（NumPy不足）を契機に共通化。新しい共通ゲートのActions成功・実GLB・個別PNG品質は未検証。未承認GLBをオブジェクト一覧の承認なしに2D配置・3D公開してはならない。


### 2026-12-25 Blender/GLB生成の依存環境共通化（DEV2）
- `dev2-objects` の `.github/actions/setup-blender-glb/action.yml` を唯一の共通準備処理として、草原レビューとガードレール候補生成ワークフローから `uses: ./.github/actions/setup-blender-glb` で呼び出す。
- 実行前にBlenderとBlender内NumPyを確認し、不足時のみ導入する。導入後にBlender、NumPy、glTFエクスポーターの存在を検査し、失敗した場合はGLB生成前に停止する。既存環境の無条件再インストールを禁止する。
- 原因: ガードレール初回Run `51719046959` はBlender 5.0.1のGLBエクスポーターでNumPy不足により失敗。共通化コミット `aa5203bd`、適用 `5bddd778`（ガードレール）、`1f5bb816`（草原）。
- 検証: 共通化後Run `51719394463` / `51719398985` は起動確認済み、最終成否未確定。未承認候補の品質基準・マスタ一元管理・2D配置禁止は変更しない。


### ガードレール写真PBR入力契約（2026-12-25）
`dev2-modules/objects/unified/engine/nature/build_guardrail_candidate_blender.py` は `blender -b --python ... -- OUTPUT_DIR [road_points.json] [PBR_DIR]` で候補GLBを生成する。PBR_DIRを指定する場合、`manifest.json` に `license`（CC0-1.0 または CC-BY-4.0）、`sourceUrl`、`attribution`、`materials.wood/stone/iron` の各 `baseColor`・`normal`・`roughness` ファイル名を記述する。ファイル名は同ディレクトリ直下のbasenameのみ許容し、不足・不正ライセンス・出典不足は生成前にエラー。各画像はBlenderへ読み込み、GLB向けにpackし、Principled BSDFのBase Color/Roughness/Normalへ接続する。Normal/RoughnessはNon-Color。現時点で写真素材の実登録は未実施で、既定生成は手続き型候補のまま。外部素材が入力されても視覚合格・権利確認・LOD/性能確認までは `approved=false`、`registrationReady=false`、`publicationAllowed=false` を厳守し、2D配置・3D公開は禁止。


## 海・海岸の未実装仕様（2026-12-25）
- 共通マスタ監査: NATURE_REBUILD_RIVER（川）と NATURE_REBUILD_SAND（砂浜）は登録済み承認モデル、NATURE_REBUILD_SHALLOWS（浅瀬）と NATURE_REBUILD_WATERFALL（滝）は未承認候補。海専用ID・波打ち際・沖合・水平線の一元管理登録は未確認。**海完成の表示・承認は禁止**。
- 実装時の唯一経路: 海面/海岸境界/波/泡を共通オブジェクトマスタの別資産またはASSYとして登録→個別GLB実描画→写実・PBR・動作・性能・継ぎ目検査→品質合格→2D編集で砂浜/浅瀬と重ね合わせ配置→保存された2Dから3Dフィールド読込。画面側の海面ハードコード・マスタ外生成・テストマップ増設は禁止。
- 海の見た目: 近景の波形・泡と岸への寄せ引き、中景の反射/うねり、遠景の水平線までLODと繰返しの見えない連続性を検証。海面は潮位/時刻/天候/風・海岸勾配に整合し、スマホ負荷・透明材質のソート・Z-fighting・境界継ぎ目を回帰検査する。川の流水を海の代用品として流用しない。
- 現時点は設計追加のみで、海GLB生成・登録・承認・2D配置・3D実表示は未完了。優先して海候補生成バッチと個別品質検証を実装する。


## エリンドル200区画・ステージ定義（2026-12-25、設計のみ）
- 現行の正式1区画は **480m×360m=172,800㎡=0.1728km²**（4mセル120×90）。旧回答の80m×60mは誤り。200区画は総面積34.56km²（区画は管理単位であり実際の陸地面積ではない）。
- 200区画の概算内訳（合計200）：中央大陸自然地形/山岳/高山75、城・城下町8、その他の街・集落16、寺院・遺跡・地上ダンジョン入口8、洞窟・峠・開拓街道13、海岸・砂浜・浅瀬20、外海45、周辺島嶼15。**仮の割当であり既存100区画を上書き・移動しない**。中央本土はオーストラリア風の不規則な輪郭、外周は海と島々。区画境界に輪郭を合わせない。
- 王城（旧DEVの規模をコピー基準とし旧DEVへの実行時参照禁止）は敷地・城壁・中庭に1区画、城下町・周辺道路に3区画、合計4区画を初期仮確保。城の実寸が未確認のため確定せず、必要なら隣接区画を割り当て直す。城・街・寺院・集落はそれぞれステージ定義を持つ。
- 街→街、街→洞窟の街道は自然の山岳を開拓した切通し・盛土・平坦化・峠・法面・高山の残存を表現し、道路中心線の標高と左右の斜面を連続補正する。急勾配・宙に浮く道・断崖の無理な接続・境界の角張りは禁止。既存道路を無条件に置換しない。
- 洞窟入口はマップチップで管理。洞窟内部・城内・街の建築材を使うダンジョンは地上200区画とは別の階層ステージとして定義。寺院・集落も同じステージマスタ体系に収容。共通オブジェクトマスタIDを参照し、個別の固定資産一覧は持たない。
- ステージ種別案: WORLD_ELINDOR（200区画の親）、CASTLE、CASTLE_TOWN、TOWN、SETTLEMENT、TEMPLE、CAVE_ENTRANCE、CAVE_INTERIOR、DUNGEON_INTERIOR、ISLAND、COAST、OPEN_SEA、MOUNTAIN_PASS。親子・接続先・入口位置・ロード範囲をデータ定義し、画面遷移は画面構成マスタ→アクションマスタを経由する。
- 今回は**区画見積もりとステージ設計の記録のみ**。実際の200区画へのマップ拡張、海生成、城の移植、道路補正、ステージマスタ実装・公開は行わない。これらは後続工程とする。


## エリンドル自然フィールド先行公開版：オブジェクト定義（2026-12-25）
目的：城・街・集落・屋内建築物を除いたエリンドルの自然フィールドを先行3D公開する。既存100区画・既存良品は保護し、200区画は別途段階展開。**以下は必要種類の計画定義であり、共通マスタへの実体登録・写実合格を意味しない。**
- **第1優先（先行公開の最小25〜30種）**：草原、土、砂、砂利、森林床、岩、崖、山、自然斜面、広葉樹、針葉樹、低木、立体草、野花、川、水面、滝、海、浅瀬、砂浜、波打ち際、街道直線、街道曲線、山道、道路法面、ガードレール、草土境界、草岩境界、砂海境界、岩石装飾。道路は地形の標高・勾配と連続させる。
- **第2優先（自然フィールド充実、総計約60種）**：泥、石畳、雪原、畑、雪山、谷、峠、切通し、シダ、枯木、倒木、湖、池、白波、岩礁、海岸崖、海岸遷移、島地形、道路分岐、苔、落葉、流木、切株、小石、巨岩、岩群、湿地、雪岩境界、水辺土境界、各種地形接続・重ね合わせ。
- **共通システム**：空・雲・昼夜・季節・天候・時間・水面表現、人物操作、衝突、エリア遷移、近中遠LOD、Pixel 8a性能予算、保存済み2Dを唯一の3D配置正本とすること。これらはGLB種類数と別管理。
- **共通オブジェクトマスタ**を全オブジェクトの唯一の存在起点とする。候補登録→一覧表示→個別GLBの実描画/写真PBR・Cycles複数方向・継ぎ目/衝突/LOD/実機性能を回帰（不合格は最大5回改善しても未合格維持）→写実品質合格→2D配置・保存→3D描画→dev2統合→DEV2公開。**未合格候補は一覧/個別ビューアに表示しても2D配置・公開禁止。**
- **現行優先作業**：新広葉樹・針葉樹候補（`NATURE_TREE_VOLUMETRIC_BROADLEAF_CANDIDATE`、`NATURE_TREE_VOLUMETRIC_CONIFER_CANDIDATE`）の造形・写真PBR・3方向Cycles・実機品質を改善し、海・草・道路・ガードレールの既存候補を独立並列に品質回帰する。新60種を一括して未検証登録・承認しない。


## 2D配置コミットを唯一のトリガーとする3D自動反映・環境適応最適化（2026-12-25）
- **唯一の配置正本は保存・コミット済みの2Dマップデータ**。3D画面・シーン・生成スクリプトに独立した配置リスト、固定ID、手作業の再配置・同期ボタンを持たせない。2D配置・変更・削除・回転・縮尺・標高・勾配・重ね順は3Dに一方向で反映する。
- **コミット駆動**：2Dエディタで保存→保存データを検証してGitHubの開発ブランチへコミット→対象マップ差分をトリガーにCIを起動→共通オブジェクトマスタ参照整合性・写実品質合格・GLB実体・配置制約を検査→環境別ビルド最適化→dev2統合→DEV2公開→3Dビューアが公開済みマップの新リビジョンを自動取得して描画する。成功時のみ新リビジョンを有効化し、失敗時は直前の正常公開版を維持する。CI未完了を「3D反映済み」と表示しない。
- **コミット後は配置・環境別の全体最適化を実施**。オブジェクト固有の造形/PBR/LOD/容量は生成元で先行最適化し、重複実行しない。地形/オブジェクトの空間分割、同一GLBのインスタンシング、近中遠LOD・距離カリング、テクスチャ圧縮・解像度/メモリ予算、メッシュ/マテリアルの重複排除、地形境界/重ね合わせ/当たり判定、段階ロード、表示優先度を環境プロファイルに応じて調整する。元の2D配置データと承認済みGLBを破壊的に変更せず、環境別の派生成果物・マニフェストを生成する。
- **環境プロファイル**：Pixel 8aを主対象とし、実測FPS・GPU/CPU・メモリ・ロード時間・画質・視距離を基に品質プリセットを選択する。未測定の性能数値や最適化効果は推測で合格扱いにしない。高性能端末・PC用派生ビルドも同じ2D正本を参照する。
- **差分ビルド**：変更区画・参照資産のみ再検査・再生成し、未変更区画/既存良品は再利用。独立カテゴリの生成・回帰は並列、各資産は個別合格した場合のみ次段階へ進める。Actionsの依存環境・キャッシュを再利用する。
- **安全ゲート**：候補・未承認・欠損GLB・削除済みIDが配置に混入したコミットは公開しない。品質基準を下げない。3D反映の完了条件は、該当コミットSHAと最適化マニフェストSHAの一致、公開先でのHTTP取得、実3D描画の検証である。
- **実装状態**：この節は目標仕様。2D保存時コミット→自動最適化→統合→公開→3D実表示の一気通貫成功は未検証。現行ワークフローを調査して差分実装し、成功Run・公開SHA・実画面で確認するまで完成扱いにしない。


## 樹木候補の生成・PBR証拠・品質ゲート（2026-12-25更新）
- 立体樹木は広葉樹12m×8m、針葉樹16m×5.5mを実寸の契約とし、近景候補GLBの三角形数上限を20,000とする。上限超過は候補登録せず失敗扱い。樹種ごとの独立並列生成と3方向Cycles PNGを成果物とする。
- CIの合成テクスチャ（`example.org`等のfixture）はBlenderの画像読込・ノード接続・GLB出力の動作確認だけに使い、写真PBR/商用利用ライセンス/写実性の証拠にしてはならない。`pbrVerified=false`、`syntheticFixture=true`、`NO_LICENSED_PHOTO_PBR`を維持する。実写真素材は正当な権利・出典・ハッシュの照合と実画像レビューが別途必要。
- 共通マスタの候補GLBは `candidateRevision`（SHA-256）を登録時に記録し、検証時にGLBバイト列と照合する。未合格の `approved=false`、`registrationReady=false`、`visualReview=pending` を維持し、個別ビューア閲覧のみ可。旧候補スキーマの `validation` は樹木候補に要求しないが、既存候補の検証は緩和しない。
- 実行証跡：針葉樹Run `51745941254` は24020三角形で不合格、枝数削減commit `aa9f1f0a` 後のRun `51746547275` は寸法/PBR単体検査成功、両樹種生成中。全体Run `51745968858` はverify/integrate成功。樹木の写実・実機・2D配置・3D公開の完了証拠はない。


## 樹木・植生の完全無料/商用利用可能パイプライン（2026-12-25）
- **絶対条件**：開発ツール、生成器、レンダラ、素材、テクスチャ、最適化、ランタイムの全てを無料で利用でき、想定する商用ゲーム販売に適合するライセンスに限定する。有料プラン/有料API/有料アセット/有料ライセンス前提のSpeedTree等は使用しない。ライセンス不明素材も不採用。
- Blender（GPL、制作物は原則独立）+標準Pythonで幹・枝・立体葉を生成。Sapling Tree Genは**無料で利用可能なバージョンの存在・利用条件・Blender互換性を検証してから**任意導入する。導入できない場合は既存Blender Pythonで自然分枝アルゴリズムを実装し、有料依存を追加しない。
- テクスチャは商用利用可能なCC0を優先、CC BY 4.0は必要なクレジット表示と配布条件を満たす場合のみ採用。素材ごとに原著作者、取得元URL、ライセンス証拠、取得日、ハッシュ、ゲーム同梱条件を管理する。素材サイト名だけで許諾済みと推定しない。
- **写真PBRの自動合格禁止**：manifestの記載・画像署名・SHA・HTTPSは真正な写真・商用許諾の証明ではない。qa/tree_pbr_sources.pyは`pbrVerified:false`と`requiresManualPhotoAndLicenseReview:true`を返し、独立した画像/出典審査なしでは承認不可（commit `ac637e79f967805181ceb42bfc5b30e75af164b7`、回帰テスト`bca7c311964df801b5041388cf6795cf46818eee`）。
- 近景：自然な分枝と立体メッシュ葉（写真板不可）。中景：LODで枝葉を簡略化、遠景：必要に応じて自前生成したImpostor。GPU Instancingで同一GLBの大量配置を最適化。LOD/Impostorは**個別モデルの写実合格後**に派生させる。性能はPixel 8a実測が必要。
- 絶対導線は共通オブジェクトマスタ→個別GLB実画像・品質検査→写実承認→2D正本に配置・保存→3D描画。未承認候補は2Dに配置不可。旧環境変更禁止。


## 樹木生成・LOD品質の現行正本（2026-12-25 最適化）
この節を樹木アトラス/中遠景LODの**最新仕様・進捗の正本**とする。上位節の古いRunや「未実装」記述は当時の履歴であり、以下の最新状態を優先する。過去の失敗と証拠はCHECKPOINT/ARCHIVEに保持する。

### 絶対ゲートと対象
- 共通オブジェクトマスタ→オブジェクト一覧→個別GLB実描画・写実品質検査→合格/承認→単一2D正本配置・保存・コミット→3D描画→dev2統合→DEV2公開。未承認候補の2D配置/公開禁止。
- 開発変更は`dev2-objects`のみ。旧DEV/STAGE/PROD/MAIN/OW変更禁止。既存良品を維持し、未検証GLBを承認済みに置換しない。
- Blender標準Python/Cycles等、完全無料かつ商用利用可能な構成だけ使用。外部写真PBRは出典・商用許諾・実ファイル・SHA256を審査し、合成fixtureを写真証拠としない。
- 近景実寸：広葉樹12m×樹冠8m、針葉樹16m×樹冠5.5m。近景は立体葉メッシュを維持し、各20,000三角形以下。LODで近景の葉を写真板に置換しない。

### 現在の実装と検証の境界
1. `build_volumetric_tree_blender.py`で両樹種の未承認近景GLBを生成。直近確認値：広葉16,740tri、針葉19,320tri。Cycles各0/120/240度を生成する。**写実FAIL**（幹露出・段状枝・平板葉）。
2. `qa/build_tree_foliage_atlas_blender.py`は3D葉クラスタを広葉96枚×4、針葉192枚×4でCycles撮影し、256px×4→512px RGBAアトラスを生成。Run `51761063951` SUCCESS、alpha>32占有率は広葉19.41%、針葉12.26%。密度改善を確認したが写実合格ではない。
3. 同生成器はアトラスをUV/alpha材質に結線した**中遠景専用の未承認候補GLB**（4クラスタ×3交差平面）を生成する処理を実装。これは近景GLBと別ファイル。新規QAはGLB v2ヘッダ、画像/テクスチャ埋込み、アルファモード、UVを検査する。Run `51762538620`は最終成否未確認。GLB実生成成功や描画成功を未確認のまま断言しない。
4. 中遠景GLBの個別3Dビューア実描画、LOD距離切替、2D正本からの配置、Pixel 8a実測は**未実装または未検証**。近景・中遠景とも`approved:false`、`lodPromoted:false`を維持する。形式検査の成功は写実合格ではない。

### 次回の最短8工程（樹木2種限定、独立作業は並列）
1. 最新Run `51762538620`と旧Run `51762340229`の完了/キャンセル/失敗原因を照合。成果物・GLB・PNG・ログを取得。
2. 中遠景GLBをBlenderで再インポートしてCycles複数視点を撮影し、アルファ縁・UV・透過ソート・枝葉の厚みを実画像で評価する。
3. 葉集合アトラスと近景樹冠を別々に改善。単純な幅/密度指標だけで承認せず、幹露出・段状枝・葉形状・色むら・自然な奥行きを判定する。
4. 三角形/寸法/GLB材質/UV/透明度/ライセンス/3方向Cycles/既存良品保護を回帰し、最大5回の改善後も不合格なら停止・原因を記録する。
5. 品質合格した近景・中景・遠景のGLBを共通マスタへ正しい親子/LOD参照で登録し、オブジェクト一覧→個別ビューアで表示確認する。候補の先行登録は未承認で許容するが配置不可。
6. 近中遠LODの距離切替・ヒステリシス・カリング/インスタンスを実装し、2D正本を唯一の配置入力にする。画面側の独自固定配置は禁止。
7. **合格/承認された場合のみ**2D編集・保存・コミット→全体最適化→3D描画の実動作を確認。未合格ならここで停止する。
8. Pixel 8a実測、公開先HTTP/実画像、Actions成功、SHA整合を確認してdev2統合・DEV2公開。失敗時は旧正常公開版を保持する。

### 完了条件と記録
- 各工程で変更ファイル・原因・commit SHA・Run ID・artifact・3方向画像・目視判定・残課題をCHECKPOINTに記録。約10往復ごとに設計の重複/矛盾を監査し、追記だけで肥大化させず現行正本を更新する。
- 8工程は依存関係の区分であり、写実品質の合格や所要時間を保証する数字ではない。品質未達なら工程7〜8を強行しない。


## 2026-12-25 オブジェクト一覧・未承認GLB表示の修正
- 原因: registry.htmlの一覧フィルタがactive=falseを一律除外し、未承認候補の共通マスタ登録済みGLBを一覧・個別品質確認から隠していた。near.jpgのプレビューもnear.png限定正規表現で表示されなかった。
- 変更: active=falseでもstatus=candidate、viewerEnabled=true、candidateModelありの候補は一覧表示し、allowCandidateで個別GLBへ誘導。未承認候補は2D配置禁止のまま。JPG/PNGプレビュー対応、未承認レビュー対象件数・2D配置可能件数を表示。コミット44b1b4c0b906674bd4b7f1e865239a63d402aad4。
- 回帰: object-graph-ui.test.mjsに候補表示・配置禁止・JPG・JS構文の検査を追加、コミット72fe8b1d1c8629679afe099f9dcb2f39a511711a。Actions実行結果は別途CHECKPOINTに記録。
- 対象: dev2-objects/dev2-modules/objects/registry.html と object-graph-ui.test.mjs。既存の承認済みGLBと2D配置正本は変更しない。旧環境変更禁止。

## 2026-12-25 DEV2現行正本：旧モデル廃止と写実化候補専用化
- **現行の共通オブジェクトマスタは22件**。自然・地形の写実化候補と街道ガードレールのみ維持。旧建造物・試作人物・椅子・テーブル5件は登録および実ファイルを削除。
- 同用途の旧地形9件（GRASSLAND/FLOWERMEADOW/GRASS/ROAD/ROCK/SAND/FORESTFLOOR/SHRUB/RIVER）と旧樹木2件（BROADLEAF/CONIFER）を登録から削除し、旧モデル専用ディレクトリ102ファイルを現行ブランチから削除。写実化REVISION9件とVOLUMETRIC樹木候補2件を保護。旧版の復元・自動再登録は禁止。
- **未承認候補を承認済みと偽装しない**。GLB個別実画像、造形、PBR、継ぎ目、近中遠LOD、Pixel 8a性能、ライセンスを検査し、証拠付きqualityReview全項目合格後のみ2D配置可能。最大5回改善して不合格なら未合格で停止。
- **唯一の配置経路**：共通オブジェクト一覧→候補GLB個別3Dレビュー→写実合格→2D正本保存/コミット→全体最適化→2Dから3D描画。現在2D正本は配置0件であり、3D表示完成とは言わない。
- **旧モデル依存テスト・生成レシピを監査**。削除後の統合Run 51779143968 は旧IDを使うfield-construction.test.mjsで失敗したため、候補基準のテストに修正。後続Run成功・統合・Pages・実描画は未確認。
- **削除の意味**：現在のdev2-objectsツリーから除外。Git履歴の破壊的な書換えや他ブランチ削除はしない。旧DEV/STAGE/PROD/MAIN/旧OWは変更禁止。対象外の良品（例：シャンデリア）は今回のDEV2マスタ整理と混同しない。
- **並列化**：樹木、草花、岩山、道路・ガードレール、水系を独立並列実行し、各生成で回帰検査。実際の承認はカテゴリごとに独立判定。

## 2026-12-25 DEV2現行資産の整理（正本）
- 対象ブランチは dev2-objects のみ。旧DEV/STAGE/PROD/MAIN/旧OWは変更しない。
- 共通マスタ registry.json は **22件**。自然・地形の写実化候補21件とガードレール1件。旧建造物・人物試作・椅子・テーブル5件、および自然・樹木の旧版11件は登録から除去済み。
- 旧自然・樹木11件に属するGLB/画像/メタデータ102ファイルは現行ブランチから削除。Git tree再監査で旧11件のディレクトリ配下に残るblobは0件。試作5件のGLBと関連ファイルも削除済み。Git履歴の過去オブジェクトは履歴書換えしていないため残る。
- 写実化改良候補は未承認のまま保護。旧版削除を品質承認とみなさない。2D配置は qualityReview の写実性・造形・PBR・継ぎ目・スマホ性能の全合格と根拠記録が必須。未合格モデルは一覧と個別ビューアでのみ確認可能。
- 2D唯一正本 erindor-field.json は配置0件のため3D表示は未復旧。個別GLBの実画像確認・最大5回回帰→品質承認→2D保存コミット→統合→公開→3D実機確認の順を守る。
- release_gate.py は旧承認モデルの存在必須を撤廃し、置換候補9件・立体樹木候補2件を確認するよう変更。その他の生成レシピ、CI、統合の回帰は未確定であり成功を宣言しない。
- 現行の削除コミット: 登録22件化 `4a76ed982549653830f26d637cd1a8cff3d942e7`、品質ゲート調整 `bea0ba7141516e3dae03e71a75c7d8da35377b85`、旧資産102ファイル削除 `e5f1352bb67926bd520c0438df7adf8227bc7236`。

## 2026-12-25 並列制作・CI統合の追加監査
- オブジェクトグラフ監査 run `51779790119` は旧家具5転送参照削除コミット `aca8c877` により成功。22登録候補と未承認ゲートは維持。
- 自然再生成は grassland / flowermeadow / grass の各改善上限5回を尊重し、`0d3bb5e4` で選択対象を road / rock / river に切替。独立した道路・岩山・他地形・水系・植生の並列バッチ `51779843451` とCyclesバッチ `51779843442` は同時実行。バッチ成功と品質承認は別。
- 統合run `51779843467` の失敗は `object-graph-ui.test.mjs` が以前の `revisionKeys` 固定値を期待したため。`475b6e68` で現行レシピの集合・重複・存在整合性検査へ改修。造形・材質・性能の合格基準は変更しない。修正後統合run `51779953071` は結果確認が必要。
- 2D正本は `map-studio/erindor-field.json` の120×90セル・配置0件。全22件がcandidateであり、承認の偽装・候補の直接2D投入は禁止。画像とGLBの実検査→個別承認→2Dコミット→3D実表示までを最優先し、旧環境変更禁止。

## 2026-12-26 汎用3D・モーション・音響生成最適化基盤（工程1〜10：設計確定案）
### 非交渉の既存契約
- 対象は `dev2-objects` のみ。旧DEV/STAGE/PROD/MAIN/OWへの書込禁止。良品・既存マスタ・単一2D正本・失敗履歴を維持。旧5/5候補のカウンターをリセットしない。
- 共通マスタ候補登録→個別GLB/近中遠Cycles実画像→形状/PBR/継ぎ目/LOD/アニメーション/音/ライセンス/性能審査→証拠付き承認→単一2D正本保存コミット→全体最適化→3D読込→dev2統合→DEV2公開。未承認は配置・公開禁止。
### 技術選定（採用前のライセンス・実環境検証を必須）
- 制作原本: Blender Python、Geometry Nodes、Cycles、Rigify（Blender同梱アドオンの利用可能性を検証）、Blender物理/流体。高密度原本とゲーム用GLBを分離し、原本を勝手に削除しない。
- 材質: ambientCG/Poly Havenの個別素材ごとにCC0根拠、URL、取得日時、SHA256、カラースペースを記録。写真PBR未使用の手続き材質を写真素材と偽らない。
- 造形: 地形は2D正本の標高/境界に接続した連続メッシュ、植生はGeometry Nodes→実体化/インスタンス、人物は骨格/スキニング/リターゲティング。流体シミュレーションは制作時の参照/ベイク用途であり、Android実行時のリアルタイム流体を要求しない。
- ランタイム: 既存Web/Three.js・glTF経路を維持。Web Audio APIによる距離減衰・同時発音制限・イベント参照。ゲーム中のCycles使用禁止。
- 最適化: glTF-Transform / meshoptimizer / KTX2(Basis Universal)を候補とし、実行環境のデコーダ互換性と配信方式を確認後に有効化。圧縮前後のGLB・アニメーション・材質一致を回帰検査する。
- 追加OSS/素材は商用利用可能性・依存ライセンス・Android/Web互換・GitHub Actions導入時間を比較した上で採用。MakeHuman系・外部BVH・音源は一律に安全とみなさず個別の権利証跡がない限り取り込まない。
### 共通データ契約
- `assetId`, `candidateRevision`, `sourceProvenance`, `generatorVersion`, `modelSource`, `modelGlb`, `lods[near,mid,far]`, `pbrMaterials`, `skeleton`, `animations`, `actionRefs`, `audioRefs`, `collision`, `qualityReview`, `performanceEvidence`, `approvalState` を論理項目とする。既存registry.jsonへ一括破壊的スキーマ変更はせず、互換アダプタと段階移行テストを先行。
- モーション/音はオブジェクトごとに重複埋込せず、既存共通アクションマスタ・音源マスタIDで参照。再利用可能な骨格規約、単位m、Y-up/glTF座標変換、フレームレート、ループ・イベント時刻、アニメーション圧縮誤差を検査。
### GitHub Actions並列構造と品質ゲート
- 共通準備ジョブでBlender/Python/ライブラリの存在・バージョンを確認し不足のみ導入。CC0キャッシュをSHA256で検証。地形/植生/水/人物/建築/音を独立ジョブ化し、カテゴリごとの成果物とログを保存。重いCycles/流体は同時実行数・メモリ制限を設定し、キャッシュキーにツール版/入力SHAを含める。
- 生成時に形状/PBR/法線/UV/GLB/LOD/骨格/アニメーション/音源参照/ライセンスを自動検証。近中遠の実画像をChatGPTが直接審査し、原因別に最大5回修正。CI successは写実合格を意味しない。旧5/5停止候補は別IDへ自動付替えしない。
- 2D保存コミットでのみ配置整合性・LOD/インスタンス・区画読み込み・公開リビジョンの最適化を開始。失敗時は前回正常版を維持。未承認候補の公開経路への混入はfail closed。
### Pixel 8a初期性能予算（仮説、実測で改定）
- 通常プレイ30fps（33.3ms/フレーム）を優先、軽負荷60fpsは努力目標。5/10/20/30体を段階試験し、移動・戦闘・エフェクト・音を同時実行。平均FPSだけでなくp95/p99フレーム時間、長時間の熱低下、メモリ、描画コール、GPU/CPU負荷、アニメーション更新数を計測。
- 可視/距離別LOD、スキンメッシュ・骨数・影・透明描画・テクスチャ解像度・物理更新・音声同時数を端末別予算へ調整。人物の顔/髪/シルエットの品質差分も近中遠画像で比較。数値達成は実機計測前には主張しない。
### フェーズ1〜2完了条件と未解決
- 本節は工程1〜10の**設計案のGitHub記録**。OSSライセンスの個別最新検証、既存コードとのスキーマ照合、PoCベンチ、Actions成功、実機測定は未実施。これらを実施して初めて技術選定確定とする。
- 次は現行マスタ/Action/音源/3Dビューアの実装照合→ライセンス台帳→圧縮/リギング/水の小規模PoC→共通生成・最適化バッチ実装。既存未承認資産の昇格・2D配置・公開は行わない。

## 2026-12-26 キャラクター・アクション・音源の候補契約（実装差分）
- **唯一の入口**: キャラクター生成は共通オブジェクトマスタの人物候補IDに紐づける。オブジェクト一覧→個別GLB/骨格/モーション/音源同期レビュー→証拠付き承認→2D正本配置→3D表示。アクション一覧/音源一覧は共通参照マスタであり、別ルートから未承認人物を2Dへ直接配置しない。
- `dev2-modules/objects/unified/engine/validate_character_action_audio.py` は候補のみの論理契約を検証する。objectId、骨格jointNames、actionId、clipName、fps、frames、animatedJoints、イベントframe、audioId、音源licenseVerifiedを検査し、未知参照・重複・フレーム範囲外・ライセンス未確認を失敗にする。候補契約の`approved=false`と`placementAllowed=false`は固定。
- このスクリプトは**生成バッチではない**。実際の人物造形、リギング、GLBアニメーション、音源制作、アクション一覧UI接続、実動画審査、Pixel 8a測定は未実装/未検証。自己テスト成功だけで写実合格や承認を宣言しない。
- モーション写実審査は足接地/重心/慣性/関節制限/貫通/遷移/剣撃・足音イベント同期を実動画で判定する。無料・商用利用可能なライセンス証拠がない外部BVH/声/音源は取り込まない。最大5回の回帰履歴を保持し、既存5/5不合格候補は再利用しない。
- 変更はdev2-objectsのみ。旧環境、既存22候補、既存2D正本を変更しない。CIの新規契約テスト結果はRunで確認するまで未確認。

## 2026-12-26 共通オブジェクト起点の環境アクション・音源同期
- **起点は人物ではなく全オブジェクト**。共通オブジェクトマスタのID→共通アクションマスタID→アクション内の時刻付き音源イベント→共通音源マスタID。岩の破壊/落石/崩壊、川/滝の流水、樹木の揺れ/倒木、建物の破壊、人物の歩行/戦闘を同じ契約で扱う。音源はアクションの開始・イベント・停止に同期し、継続水音はループ管理する。
- 実装: `build_environment_action_audio.py` で現行マスタの `NATURE_REBUILD_RIVER_REVISION`、`NATURE_REBUILD_WATERFALL`、`NATURE_REBUILD_ROCK_REVISION` に対応する未承認テスト参照とオリジナル合成WAVを生成。`validate_object_action_audio.py` はオブジェクトID実在、アクション/音源ID一意性、参照整合、イベント時刻、ループ開始、出典、未承認のruntimeEnabled=falseを検査。
- CI `dev2-environment-action-audio.yml` で論理値・WAVを検査。**実際の岩GLBの破砕・水面UV流動・写実音源・マスタ永続登録・個別ビューア再生・2D配置・3Dフィールド公開は未実装/未検証**。テスト音源を写実録音と偽らない。
- 実ゲーム内実行は、当該GLBが個別写実合格・承認され、2D正本に配置された後のみ許可。未承認の現行22候補はマスタ上の候補のまま維持し、テスト参照を本番に昇格させない。

## 2026-12-26 写実マップチップ制作・承認・2D配置の最新確定ゲート

- 最優先の目標は**写実的な草原・道路・岩・森林床→承認→エリンドル単一2D正本保存→ゲーム3D実表示→ユーザー実機検証**。従来の仮アクション・音源は後順位。変更許可は `dev2-objects` のみ。旧DEV/STAGE/PROD/MAIN/OWを変更しない。
- 無料・商用利用可能なBlender/Cycles、ambientCGのCC0写真測量PBR（個別出典・SHA・素材適合は証跡照合）、標準Pythonを用いる。 `fetch_ambientcg_photogrammetry.py` が許可リストの4種類を取得し、`validate_photoreal_pbr.py` がCC0メタデータ、原本画像3chとハッシュ検証（**ライセンスの真正性・写実合格の証明ではない**）。
- `build_photoreal_terrain_blender.py` は1パスにつき3LOD GLB、Cycles near/mid/far画像、未承認review JSONを出す。`run_two_pass_photoreal.py` は最大1〜2パスで出力検査。`verify_photoreal_output.py` がGLBのglTF2形式・三角形数・LOD順序・PNG証拠を確認。2パスは現状**別候補生成であり、不合格原因を自動理解して回帰修正する完成ループではない**。実画像を毎回ChatGPTが確認して原因別修正をする。
- `.github/workflows/dev2-two-pass-photoreal.yml` が4カテゴリを独立並列生成。Run **51884500627 は4生成ジョブすべて成功**、画像も実物審査済みで全4カテゴリ**不合格**。草の三角突起、草原の灰色地面、道路が見えない/道路・周辺の区別不足、岩の尖った結晶形、森林床の不自然な草を確認。CI成功と写実合格は厳密に区別。
- 初回障害: Blender `read_factory_settings(use_empty=True)` 後の `world=None` を `89ea6951` で補修。Blender例外の終了コードを `3853c390` で修正。写真PBRの草原素材と道路の別verge PBR入力を `40a199c1` で変更、実画像合否は再検証必要。
- `map-studio/approved-photoreal-pilot.mjs` は、4件全てに正規の登録済み合格証拠、active GLB/SHA、near/mid/far LOD、mobilePerformance=true が揃い、単一2D原本が空の時のみ、576セルの検証区画を2D正本へ書き出す実装。既存の `erindor-field.json` は `placements:[]`、未承認22件で**書込禁止**。 `approved-photoreal-pilot.test.mjs` でフェイルクローズと疑似承認fixtureのみのコンパイルを検証。疑似承認fixtureは絶対に本マスタに反映しない。
- **絶対経路**: オブジェクト一覧（マスタ存在）→個別GLB/実画像近中遠審査→写真PBR・造形・継ぎ目・LOD・実機負荷を全合格→承認記録と正規GLB資産登録→2D正本保存→3D描画→検証。未合格は候補・Artif​actとして隔離。自動承認・無断2D配置・公開は禁止。既存5/5不合格候補（道路・川・滝・岩など）は再利用して6回目にせず、新構造方式の独立審査として扱う。
- 次工程: 最新Actionsのエラー監査→4カテゴリの第1回実画像不合格原因に基づくメッシュ・写真PBR採用/ブレンド・草の曲線帯形状・岩の自然形状を修正→新Cycles3LOD画像を実確認→合格後のマスタ/GLB資産接続と実機計測→最後に承認/2D/3D。ゲーム公開は写実審査・実機性能・統合が揃うまで行わない。

## 2026-12-26 写真地形境界の勾配連続化
- `49ff5574` で写真地形候補の境界係数に smoothstep を適用し、平坦な隣接面に対する境界の高さと一次微分をゼロにする。既存の単純な高さ減衰より法線の急変を抑える設計。任意の隣接標高・異種PBR・道路境界・LOD間の継ぎ目の解消を証明するものではない。
- 実画像、隣接配置、Pixel 8a性能、Actions結果は未確認。森林床の5回停止を維持し、未合格資産の2D配置・公開は禁止。

## 2026-12-26 ユーザー承認：写実制作方式の構造刷新
- 進捗指標は実画像品質合格数。バッチ成功を品質合格と扱わない。
- 岩・山は商用利用可能な無料の実物3Dスキャン原本を優先。草・樹木は実形状と写真PBR。道路・地面は連続地形と材質ブレンドへ刷新。
- 単体近中遠と隣接配置の実レンダリングを審査し、高品質原本からスマホ用LODを生成。Pixel 8a性能を別途検証。
- 既存5回不合格履歴を維持し、ID変更による回避禁止。新方式は設計・素材ライセンス・検証条件を先に確定する。未合格の登録承認・2D配置・公開禁止。旧環境変更禁止。
- 次工程：無料スキャン素材の出典・ライセンス検証、連続地形の試験設計、独立カテゴリ並列実装。現時点では方針承認のみ、生成・品質合格は未達。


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


### 世界先行制作の並列化方針
独立資産をオブジェクト単位で分割し、10〜20ジョブを目標に、実際のGitHub Actions同時実行枠・待ち時間・費用・メモリに応じて調整する。生成・LOD・実画像出力は並列、画像審査は個別、合格資産から順次2D配置。共通マスタ更新と統合は競合防止のため直列化する。既存良品保護、最大5回の回帰制限、無料商用利用条件を維持。並列数と短縮時間は未計測の計画値であり実装完了ではない。


### 世界素材探索16並列 bf5540d0
新規 dev2-world-source-discovery.yml は公式Poly Havenモデル・テクスチャカタログを16カテゴリで独立探索しJSON成果物化する。文字列一致は候補抽出のみで、適合性・個別ライセンス・撮影方式・GLB生成・承認は未検証。最大16並列は設定値で実行枠未計測。生成接続前に候補を選定し、既存5回不合格の再生成を禁止する。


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


### 個別検査の時間制御
4db86c66 個別一次画像を480×360・8 samplesに変更、全体画像960×720・32 samples維持。レンダリングステップ24分、ジョブ30分、失敗時もキャンセル以外は途中成果物アップロードを試みる。途中保存は再利用機能ではない。個別高解像度審査・並列分割・再利用・実測は未完了。承認0。


### 2026-12-26 個別レンダリング構造監査
- Run 51912458800: 13/16素材成功、grass_medium_01 / fir_tree_01 / modular_fort_01 実行中（照会時点）。旧Run 51904555707は14成功・草と城壁キャンセル、14 ZIPの存在確認。小型岩 artifact 17896046426 の取得成功。
- render_scan_preview.py は個別メッシュごとに4 GLB・8 PNGを直列生成し、全体LOD処理が後続する。処理量の構造的問題を確認。キャンセルの直接原因は未確定。
- 次は全体と個別を独立化し、個別の分割・入力ハッシュ付き再利用・高解像度最終審査を実装する。現行runを中断させないため生成コード変更は保留。正式承認0、配置・公開なし。

- 2026-12-26: Run 51912458800 全16素材成功。295ae39a 原本一回取得・共有artifact・分割網羅検査追加。Run 51914290216 原本と4分割成功、overall実行中、aggregate待機。再利用契約CI成功済みだが再開接続・実画像最終審査・実測未完。承認0、配置公開なし。

### 2026-12-26 分割再利用接続
- ea62daa1: 個別成果物の必須ファイル検査。1b9a1c26: 全5分割manifest保存。d94fceba: prior_run_idによる同一リポジトリの成果物取得、ハッシュ一致時のみ生成省略、不一致時は出力削除後再生成。
- Run 51915994914 / 51916075012 は検証中。実際の再利用試験、Blender環境指紋、実画像審査、性能、登録・配置・公開は未完。承認0。旧環境変更なし。


### 2026-12-26 一括実画像審査・再利用修正
- 既存Run 51912458800 の16候補を新規レンダーせず再取得。628f5e1a 比較画像・LOD値抽出、d9b9c946 16並列レビュー。Run 51916592184 は16 pack + summary全17ジョブ成功、summary artifact 17899314280。本回は全16の全体比較画像を直接確認、個別は草2種/セランダイン/タンポポ/ガザニア/城壁の各先頭・中央・末尾を抜粋確認（全個別の高解像度審査は未完）。
- 実測LOD予算12k/4k/1.5kを全段階で満たしたものは13/16。fir_tree_01=25755/25755/25755、didelta_spinosa=12367/12367/12367、island_tree_01=12000/4000/1719は超過。fir_sapling=11998/3998/1499は数値範囲内だが葉消失。樹木・低木4種は樹冠崩壊のため不合格。岩/大岩/扉は比較的形状保持、山は地形継ぎ目未達、城壁集合LOD2に変形、草/花/シダは集合・接地・個体審査不足（個別抜粋には形状良好なものあり）。診断地面の渦状模様は本番資産ではないが地形品質評価の根拠にしない。正式承認0、配置・統合・公開なし。
- 旧1b9a1c26の「全5分割manifest保存」記述を訂正：upload条件がoverall限定。e7f27833で分割ID・レンダー環境・検査コード指紋・GLB/PNGヘッダを検査、a9bdf82fで全分割uploadおよび明示手動入力時のみ前run取得に修正。契約CI 51916646892 成功、ローカル岩実成果物で一致・環境不一致拒否を確認。Run 51916678942 はpart0〜3のmanifest実在を確認、overall実行中。異なるrun間の実再利用試験は未完。
- 036ebe5b/c3eb20d0: 既存原本を個体ごとに分離、木質構造と葉の空間成分選択、3LOD GLB再読込前後画像を作る独立研究バッチ。Run 51917186384 4素材並列開始。ローカルfir_sapling_a 原本157402 tris、LOD=11998/3998/1492、しかし葉密度低下が実画像で確認されたため未合格。GLBサイズ約4.28/3.91/3.80MB、テクスチャ最適化も未達。写実性を数値で代替しない。次回は面積補償/材質ごとの保護/テクスチャ最適化を比較し、実画像で回帰確認する。旧環境変更なし。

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

## 2026-12-26 樹冠LODアルファ証拠ゲート
- Run 51943279038: fir_sapling / didelta_spinosa はLOD1/2シルエット不合格。UVは各パーツ1層、画像テクスチャあり、Principled Alpha入力リンクなし。画像そのもののアルファ有無は未確定。
- 変更 23895d48: .github/scripts/dev2_vegetation_spatial_lod.py に画像チャネル数とAlpha入力接続の診断を追加。透明マスクの実ピクセル・UV対応・正背面画像を検証するまでカード生成を禁止する。
- 次の方式: 有効な透明マスクがあれば葉クラスタカードを研究。なければ不透明な板を生成せず、元の葉形状の空間クラスタ再構成を研究。数値ゲートと実画像写実品質は独立に判定する。
- 新コミットのActions検証・実画像審査・Pixel 8a性能評価は未実施。正式承認・2D配置・3D公開は禁止。詳細な状態はCHECKPOINTを参照。

## 2026-12-26 Alphaピクセル診断と並列カテゴリ監査の境界
- 1a5dda84で葉画像のAlpha実ピクセルを限定サンプリングし、透明領域の存在を診断する。Alpha画像の存在だけではカード生成を許可せず、UV対応・葉の輪郭・正背面の実画像検査を必須とする。
- 現行dev2-parallel-asset-regression.ymlの監査対象は植生、樹木、岩山、道路、水、その他地形の6分類。建造物・家具・人物はaudit_asset_categories.pyにグループが未定義のため、単純にmatrixを増やすとCIが失敗する。専用分類と検査契約の実装後に拡張する。

## 2026-12-26 Alpha診断サンプル上限の補正
- コミット0c76f94a: 診断用RGBAピクセルサンプルを最大4096点に制限。これは研究ログの負荷対策であり、葉マスクの真偽や写実性を証明しない。画像実審査、LOD再構成、Pixel 8a実機検証は引き続き必須。

## 2026-12-26 GLB BINチャンク必須性検査
- GLB監査ではbuffers[].byteLengthが正数の場合、BINチャンク欠落をREQUIRED_BINARY_PAYLOAD_MISSINGとして構造不良扱いにする（f3e60f09）。テスト追加（bb1b28f1）。6カテゴリの並列検査に共通適用。これは写実品質合格を意味しない。

## 2026-12-26 GLB BIN長さの構造ゲート
- 5962e409で宣言されたバイナリ容量と実BINチャンク容量を比較し、足りない場合は構造不良として失敗させる。75cf31ccで回帰テストを追加。品質承認やマスタ登録を自動実行しない。

## 2026-12-26 道路カテゴリ実測監査証拠
- Run 51944065315 / artifact 17910413480 のroads.json: 5 GLB検査、ハッシュ不一致0、構造不良0、証拠不足1。FIELD_GUARDRAIL_001のcandidate.glbにTEXTUREPRESENT_NOT_VERIFIED。監査ジョブsuccessは写実承認ではない。マスタ承認・2D配置・3D公開は変更しない。

## 2026-12-26 樹冠実画像比較の不合格判定
- didelta_spinosa artifact 17910322252: part-000/001の正面画像を原本とLOD0/1/2で比較し、LOD1/2で葉が大幅に消失することを確認。数値ゲートと実画像の両方で不合格。Alpha実測は3パーツのdiff/normal/roughすべて透明率0で、透過カード方式は許可しない。part2 LOD2 rear 1.4912で上限1.45も超過。
- 樹木カテゴリの構造監査Run 51944065315は成功したが、trees.jsonのmissingRecipe=true、evidenceGaps=2、photorealQualityVerified=false。構造監査成功と写実品質承認は別の判定。

## 2026-12-26 bufferView参照範囲の構造監査
- 28f9381cでGLB bufferViewsのバッファ索引・offset・lengthが宣言されたバッファ範囲内にあることを検証し、不正参照をhard failureに分類。35f9c938で回帰テスト追加。全6カテゴリに適用、承認・配置・公開は変更しない。

## 2026-12-26 GLB accessorバイト範囲ゲート
- dense accessorのbyteOffset、count、componentType、type、bufferView.byteStrideから参照最終位置を計算し、bufferView.byteLength超過をACCESSORBYTERANGESVALID_NOT_VERIFIEDとしてhard failure扱いにする（6162b703、41e916a3）。小サイズのMATパディングは誤判定回避のため自動拒否しない。回帰テスト9425ebaa。未承認モデルの配置はしない。

## 2026-12-26 空間分散型葉アイランド保持（研究LOD）
- a37314e9で葉削減の最終フォールバックを空間セル優先方式へ変更。8分割/軸のセルに残存葉を分散し、元のUVと材質を保持する。元のcoverage/cost優先の葉削除は使わず、予算超過時のみ発動。実画像の写実判定と三角形/シルエット検査は引き続き必須で、自動承認しない。

## 2026-12-26 原本対LOD実画像比較
- 旧Run 51943876957のisland_tree_01/fir_sapling成果物を実画像比較し、LOD1/2で葉が大幅に消失して枝が露出することを確認。island_tree_01 part0のLOD2シルエット比はfront 0.3800/rear 0.3744。葉のPBR画像が存在することとLOD樹冠維持は別問題。新方式Run 51944741797の品質は未検証。

## 2026-12-26 空間分散LODの前処理適用
- 211b9909でLOD1/2の多数の葉アイランドを、グローバルdecimateより先に空間セル分散保持する。従来の予算超過時フォールバックだけでは、数値上予算内でも樹冠欠落を起こすため。三角形数/シルエット/写実画像の合格ゲートは変更しない。新方式は未検証候補。

## 2026-12-26 空間分散初版の数値回帰
- Run 51944741797でisland_tree_01およびdidelta_spinosaがシルエット不合格。island LOD2 front 0.3800、didelta part0 LOD2 front 0.4171。didelta part0は124/124空間セルを保持しても投影面積不足。次段階は葉形状/面積の維持方式の再設計が必要。未承認のまま。

## 2026-12-26 空間分散の前処理は不採用
- Run 51944982824でdidelta_spinosa part0 LOD2のfront silhouette比0.1151、保持セル25/158に悪化。前処理方式をd60665ccでロールバック。空間分散を使うだけでは樹冠面積を維持できないため、葉クラスタ生成方式の再設計を課題とする。

## 2026-12-26 4素材LOD不合格の実測監査と次方式
- Run 51943279038 (head 2b5afa06) は4素材すべて生成ステップ成功、品質監査失敗。全4素材の三角形予算は合格、シルエットは不合格。fir_tree_01 part2 LOD2 front/rear=0.2482/0.2424、fir_sapling part2 LOD2=0.5016/0.5051、island_tree_01 part0 LOD2=0.3801/0.3745、didelta_spinosa part2 LOD2=1.4367/1.4912。個別ログで確認。Artifactは存在確認済み、今回の画像目視は未実施。
- 読取専用横断診断スクリプト .github/scripts/dev2_lod_failure_summary.py をコミット10eece93で追加。既存の品質閾値・正式承認経路・GLBを変更せず、複数のrebuild-review.jsonの未完了/予算/シルエットを要約する。CI動作は未検証。
- 次方式の設計条件: 葉アイランドの位置・向き・UV・アルファ材質を保持する空間クラスタ簡略化を優先し、アルファ未確認のカード/インポスタは生成しない。LOD0/1/2を正面・背面・左右から原本と比較し、投影密度/隙間/枝露出/材質/継ぎ目/LOD遷移を実画像で審査。数値合格のみで写実承認しない。Pixel 8a実測も別ゲート。
- 最新の研究実装や別Runは旧Run 51943279038の結果と混同しない。独立カテゴリの候補監査は並列可能だが、承認・2D配置・3D公開は品質合格まで禁止。

### 樹木LOD: 空間分散フォールバック（2026-12-27研究仕様）
- 実装: `.github/scripts/dev2_spatial_island_selector.py` と `.github/scripts/dev2_vegetation_spatial_lod.py`。クラスタLODが三角形予算で下げ止まる場合に限り、元の葉島を空間セルごとに決定的な順序で選び直す。元の葉島のUV/材質を保持し、三角形数上限を超える選択はしない。候補生成は正式承認を意味しない。
- 単体CI: Run 51963932791 成功。研究構文/単体CI: Run 51964855245 成功。研究コミット a142ba2c、開発反映コミット 2d394a57。GLB実行検証 Run 51965164254 は4素材並列で進行中（結果未確定）。
- 既知の重大リスク: 葉島の削減は樹冠投影密度と占有セルを減らす。既存の間引きはシルエット回帰で不合格になった実績がある。よって前後シルエット下限、樹冠占有率、GLB実構造、PBR材質、原本との実レンダリング画像比較、Pixel 8a負荷検証を全て維持する。品質ゲートを下げず、5回まで各回の実画像確認と原因別修正を行う。
- 正式配置経路は共通オブジェクト一覧→個別GLB実画像写実合格→2D保存→3D反映→統合公開のみ。未合格候補は配置・公開しない。旧開発ラインは変更禁止。


## 2026-12-27 回収済み素材の再照合・3系統実GLB画像審査（全件不合格・公開禁止）
- 実行基点 dev2-objects `ec3e644cdb60de489cae25b8ab68173295eb90ff`。ユーザー指示に従い、欠落した前回3 ZIPを新規検索素材で代替せず、既存の検証済み素材から読み取り専用で再回収。Ice002/Rock051は既存GLBに埋め込まれた派生PBRであり、元ZIP復元とはみなさない。LeafSet030はActions artifact 17889646412の実ZIP/色・透過・法線・粗さのSHA-256照合済み（CC0, photometric stereo）。樹皮/枝はisland_tree_01 artifact 17893814855、木材/金属はlarge_castle_door artifact 17894541079の既存原本ハッシュ照合済み（撮影方式未確認、記録済みライセンス参照 https://polyhaven.com/license）。ライセンス/由来の確実性を水増ししない。
- Blender 4.3.2/Cycles CPUで氷・低木・ガードレールを3並列生成。3段階LOD、9実GLB生成後に再インポートして実画像12枚を出力。初回のOIDN非対応中断は審査画像完成前の環境エラーで、修正後の1回のみ実画像を審査。GLBヘッダー・メタデータ（既存dev2_universal_quality.pyのglb_structure）・BIN範囲・三角形・画像復号・実画像SHA/寸法の読み取り専用チェックは9件通過。Khronos完全検証、4面全方位画像・実マップ接地、端末実測は未完了。
- 判定: 氷はREJECTED_FINAL_HOLD（水面風の模様・氷の厚み/亀裂不足、縁の反射差）、低木はREJECTED_HOLD（枝の人工的な放射形、葉量不足、中遠景の疎化）、ガードレールはREJECTED_HOLD（石脚露出、UV木目反復、遠景の1024px画像残留）。実測三角形 near/mid/far は氷8192/2048/512、低木10752/2928/1248、ガードレール2244/1252/356。遠景GLBはそれぞれ95,264 / 298,072 / 3,040,200 bytes。いずれも正式承認・配置・公開不可。
- 回帰履歴: 既存キュー artifact 17919143253ではice/shrub各2/5、wasteland 2/5、8種は5/5。チャット上の氷最終回帰および荒地最終不合格記録と台帳数値に不一致があるため既存回数を下げず、今回の実審査1回を別台帳へ追記。ice/shrubは台帳2+今回1以上であるが、欠落回を推定しない。氷は最終扱いで追加生成停止。低木/ガードレールも次回開始前に残余・旧審査履歴を照合し、5回上限を超えない場合のみ実行。荒地・5/5の既存候補は再生成しない。自動承認・自動再試行・上限リセット禁止。
- 原本保護: dev2-modules/objects配下の既存GLB86件（NATURE_REBUILD内57件、指定54原本を包含）、registry.json `26bd3c405f98977bb7b7bbcc61b5b6b0c19d555b`、唯一の2D正本 erindor-field.json `d6097932c333122ab5092c660dc777e8668e0590` を変更しない。新規成果物はレビュー専用、ランタイム資産・マスタ・配置ファイルには入れない。全件不合格につき2D配置0、3D正式反映0、統合・公開実行なし。統合dev2の初期SHA `63100e72316a910ed9d6ccc7509b212579f67668`。
- 詳細: [回収・審査証跡](review-batches/20261227-photo-recovery/README.md)、[数値・ハッシュ・不合格台帳](review-batches/20261227-photo-recovery/review-summary.json)、[素材証跡](review-batches/20261227-photo-recovery/source-evidence.json)。実GLB/レンダリング/使用素材は未承認専用のプロジェクトLibraryチェックポイントに保存（ZIP 27,811,814 bytes / SHA256 `d4979b8b43cce11f41ce77df0a6468aa0b243bcd1cc4d4d0d8454a745fa8e644`）。再生不能時は証跡を優先し、回帰を消費して再生成しない。

## 2026-12-27 新造形の独立審査枠・ガードレール先行候補登録
- ユーザーは「許可する：抜本的な別設計の新規候補を作る」を選択。旧ID・不合格履歴・原本GLBは固定し、別設計／別IDのみ最大5回。過去チャット再照合で旧氷4/5→最終5/5以上、旧低木は前回作業前に5/5の記録あり（前回隔離実試験は上限超過の可能性、GitHub台帳2/5と矛盾。再実行凍結）。旧ガードレールは第1回Run 51719808015・第2回Run 51720171371、後続画像審査回数は未確定のため旧ID凍結。今回旧候補には一切生成・更新しない。
- 新ID FIELD_GUARDRAIL_HEWN_MODULAR_V2 第2回: 実GLB／再インポート実画像10枚を確認。複数UV領域を使う木製角材、石根入れ、金具、両端連結を再設計。近中遠・4面画像および診断地面での2区間接続は目視合格水準。near/mid/far=784/608/352三角形、4,574,008/1,555,708/418,900 bytes。遠景全埋込256px。実測外形2.424×0.575×1.504m（設計ピッチ2.4m）。
- 個別目視審査合格水準だが正式承認は未完。Poly Haven公式FAQ https://docs.polyhaven.com/en/faq は写真由来材料を一般説明するが当該モデルの撮影方式は未特定。診断接続はエリンドル実地形と別、Khronos完全検証・個別ブラウザ実描画・Pixel 8a実測も未完。候補専用active=false/approved=false/viewerEnabled=true/registrationReady=false、品質ゲートpbrMaterials/seams/mobilePerformance=false。2D保存・3D正式反映・公開不可。既存object-graph.mjsで既存26行一致、候補プレビュー解決、正式解決拒否、2D候補集合不変、正式承認falseを検証した。
- [第2回実画像](review-batches/20261227-redesign/guardrail-attempt2-contact.jpg)。氷・低木は独立審査継続。旧ブランチ・86既存GLB・2D正本は不変更。

## 2026-12-27 新候補並列回帰完了・30実GLB/95実画像、正式承認は保留
- 新規枠はユーザーの明示許可済み。別ID氷 NATURE_ICE_FRACTURED_SOLID_V2 5/5、低木 NATURE_OAK_THICKET_BRANCHING_V2 3/5、ガードレール FIELD_GUARDRAIL_HEWN_MODULAR_V2 2/5。10回の実生成・各回実画像判定（30 GLB、95枚、6透明シルエット診断画像）。全30 GLBの既存公式ヘッダー検査、BIN/bufferView/accessor範囲、三角形・埋込み画像復号・画像SHA/寸法照合通過。Khronos完全検証未実施。全LOD12k/4k/1.5k三角形上限維持。原本86 GLB固定、旧26マスタ行固定、旧候補・回帰履歴のリセットなし。
- 氷：提供元公式ページ https://ambientcg.com/view?id=Ice002 でIce002が手続き生成由来と判明。既存Snow006（https://ambientcg.com/view?id=Snow006、Surface Photogrammetry、CC0）mid/near GLBをSHA照合し写真測量由来の霜PBRを派生抽出、5回目でnear解像度を使用。実画像上、濡れた水面表現から凍結霜・細亀裂・埋込み厚さへ改善したが、最終も表面が雪/つや消しコンクリートに近く、Ice002の手続き生成部分・繰り返しが残る。REJECTED_FINAL_HOLD。新枠も5/5、再実行・候補登録/配置/公開禁止。氷専用の真の撮影素材が必要（Snow006は固まった雪/氷表面であり、純氷の新規写真原本ZIPではない）。
- 低木：LeafSet030の現物CC0写真葉と既存枝PBRを用い、中心幹・分岐・樹冠を非対称に再設計。第3回は近景写真葉、多層の自然な樹冠、正面背面の形状維持が改善。近中遠=10800/3160/1360 triangles、3,408,248/1,041,448/340,408 bytes、alphaMode MASK。プロジェクトの閾値（alpha>0.15、0.55〜1.45）を維持し mid front/rear .9720/.9704、far .9293/.9591。既存canopy_occupancy 8^3式の近景対中/遠 .9364/.8602、0.55以上。診断数値と近中遠実画像から個別目視合格水準、正式未承認。既存枝素材の個別撮影方式・実地形・Pixel 8a未確認。候補専用active=false/approved=false/viewerEnabled=true、pbrMaterials/seams/mobilePerformance=false。
- ガードレール第2回コミット ff251e6d（開発登録）後、既存自動統合Run 52077373443 success、DEV2 Pages検証公開Run 52077594716/52077467433 success、全11検査/統合系Run success（個別目視/端末の合格とは別）。統合は未承認候補の専用ビューア閲覧用であり、正式ゲーム配置/公開ではない。統合後reg 27件・approved 0・新候補active=false、erindor-field.json は blob d6097932c333122ab5092c660dc777e8668e0590、placements=[]を実確認。今回の低木も同じ候補閲覧のみの経路、公開CI完了は別確認する。
- 共通マスタへ新2 IDのみ追加し、旧26行を深い一致で保持。既存object-graph.mjsで新2 ID候補専用解決・正式解決拒否・写実正式承認false・mapPreviewObjects集合不変。正式合格0、2D配置0、3D正式反映0。実機・マップ接地検証前に承認しない。
- 実データ/証跡: [統合審査台帳](review-batches/20261227-redesign/review-audit.json)、[画像一覧](review-batches/20261227-redesign/README.md)。候補登録済みGLB計6本は開発リポにGit blob実SHA一致で保存、残24 GLB/89画像および透明投影画像は未承認専用チェックポイント ZIP 45,799,277 bytes / SHA256 89ddad4bb53052bfcf79b005e2de84997e0fef01a680cbf4c93c2381d5437fe8（Library、CRC全件確認）。旧環境・原本保護維持。

## 2026-12-27 新設計候補のKhronos厳格検査と接線修正
- fa1f2ea1 の統合Run 52078262716 と全エンジンRun 52078262779 は、低木候補の candidate.json に validation がないため verify_artifacts.py で KeyError。実測し直すため Khronos glTF Validator 2.0.0-dev.3.10 を使用、旧候補の最終GLBを読み取り専用検査：氷は各LOD警告1、低木は2、ガードレールは3、エラー0。すべて MESH_PRIMITIVE_GENERATED_TANGENT_SPACE。検証コード/ゲートは変更しない。
- 氷5/5は上限のため新規生成せず、最終不合格のまま固定。低木第4回/ガードレール第3回は既存候補をBlender再読込みし接線を明示して新しいパスへGLB再出力。旧版全6 GLB・履歴は保持。埋込み画像バイト列・triangle数は全6一致。Khronosエラー0/警告0全6 LOD。実画像19枚再レンダリング/目視。最大旧新レンダリング平均画素差0.00182/255。低木の透明シルエット6枚再計測・樹冠占有率は前回と同一、合格基準不変。個別目視で合格水準、正式承認なし。
- 新2候補のみ最新GLBと実画像・検証結果の参照に切替。旧26行、原本86 GLB、旧候補6 GLB、2D正本は保護。承認0、正式配置0、端末/実地形ゲート未実施。ガードレールの公開候補ビューアはページ/LOD参照/未承認警告の表示を確認したが、クラウドChromeのWebGL自体が無効のため実画面のGLB描画は未確認。再統合/公開CIは別途確認。
- [Khronos検証証跡](review-batches/20261227-redesign/khronos-tangent-validation.json) と [候補審査一覧](review-batches/20261227-redesign/README.md)。

## 2026-12-27 エリンドル自然世界マップチップ91種の計画マスタ
- 今日の世界地形制作を目的として、城・街・集落の個別ステージ配置を除外した91種の世界マップチップを `dev2-modules/objects/map-tiles/world-tile-catalog.json` に追加（コミット cba21889）。
- 内訳：地表18、山岳14、植生12、水系16、道路12、境界14、自然装飾5。草原・土・砂・砂利・森林床・泥・雪・氷・荒地・畑・湿地・溶岩、山・崖・谷・峠、広葉樹・針葉樹・草・花、海・湖・池・川・滝・浅瀬・海岸、直線/曲線/分岐道路・山道・橋・ガードレール、各種地形境界、洞窟入口を網羅。
- 全91種は **definitionStatus=planned, approved=false, placementAllowed=false** とし、候補GLBや実装済みと誤認させない。既存registry.jsonの28候補、既存19レシピ、旧100区画、旧DEV/STAGE/PROD/MAIN/OWは変更しない。
- 91種は制作分類の種類数であり、曲線半径・斜面勾配・地形境界の方向・四隅接続などの実バリエーション数ではない。地形チップは4mセル/地形境界、地形高さ・道路幅・長さ・傾斜・LOD・水面連続性をパラメータで派生させる。2D保存が唯一の3D配置正本。
- 未完了：91種の個別GLB生成・写真PBRライセンス検証・実画像品質審査・登録・2D配置・200区画の地形実装・公開。完成済みのように表示しない。次に各項目を既存候補/レシピ/未着手に機械照合し、独立カテゴリごとに並列制作・人手審査する。

## Phase 1 V2抜本的写実再設計（2026-12-27）
- 根拠：66候補×nearの2巡目実レンダリング審査で0/66写実合格。修正版198 GLB構造監査7/7成功、198 PNG生成21/21成功（Run 52095346284, 52095319331）。生成成功は写実品質合格を意味しない。
- `dev2-modules/objects/map-tiles/phase1-v2-redesign-backlog.json`（commit 9744fcab）：66候補に既存V1と異なる `_V2_REDESIGN` IDを付与した**設計専用**台帳。旧V1と回帰履歴は保護し、既存候補の回帰5回上限を無断リセットしない。新候補の制作開始前に実際の履歴と設計差異を照合する。
- 7カテゴリ独立設計：terrain（連続heightfield・侵食・材質）、relief（地層・崖谷・雪マスク）、vegetation（枝葉メッシュ・樹皮・種別LOD）、water（流路・水深・岸・反射）、road（路床・橋脚・ガードレール・地形接続）、transition（継ぎ目・曲線・勾配）、detail（開口のある洞窟・実形状・PBR）。
- CI `.github/workflows/dev2-phase1-v2-redesign-audit.yml`（commit 857169cf）：7並列で66候補IDの重複防止、V1からの分離、設計専用状態、実画像審査必須、回帰履歴照合必須、承認禁止を検証。Run 52096906069。
- 正式経路：V2設計→独立GLB生成→near/mid/far実レンダリング→人手写実審査（各回、最大5回）→合格品のみregistry正式承認→2D正本配置保存→3D反映→統合公開。現時点でV2の実GLB生成・写実合格・正式配置は未実施。


## 2026-12-27 人体V4：CC0解剖学ベース候補（未承認）
- V3の独自ケージを不合格のまま保持。V4は371点のCC0データを upstream commit + SHA256 + Git blob SHAで固定し、連続クアッド13,378面（13,380頂点、連結1、非多様体0）、163骨、4ウェイト、179独立形状パラメータ、339方向別モーフを実装。画像投影入力は権利確認済み肌のみの校正済みパネル。合成画像投影15713画素を確認。肌は現在はUVマスクと生成PBR、虹彩のみCC0画像。参照ゲームキャラの複製はしない。
- 3 LOD実GLBと再読込・4ウェイト・骨格・LOD0の鼻口左右目耳頬表情モーフ変位検査成功（165610/68104/36476三角形）。初回不合格画像から不透明角膜除去・毛束平滑化の1回目修正。修正後実画像を審査、目は改善したが髪・眉・肌は未合格。関節補正/口内・まつ毛の連動モーフ、既存モーション、モバイルLOD/端末負荷は未検証。CI/設計/生成コード: dev2-modules/characters/mannequin/v4/。未承認、配置・公開不可。旧DEV/STAGE/PROD/MAIN/OW、registry、2D正本、統合ブランチ触らず。

### V4 R2：実頭型追従・毛束/顔パーツ多段階品質改修（設計先行、承認待ち）
- 2026-12-28。構造R1実GLBの後頭部に水平なキャップ境界、頭頂の欠損、細い直線群による透け、過度の規則性を確認。R1原本・データロック・骨格・UV・モーフ履歴は保持する。
- 毛束は実連続頭部メッシュへのレイ投影から作り、前・左右・頭頂・後・襟足を独立する多層クランプで覆う。分け目の位置/幅/角度/曲がり、根元と中間の幅/厚さ、毛束流れ・長さ・レイヤー・先細り・離れ毛・色・粗さを独立化。毛束断面/UV/細分は決定論的な固定トポロジー（LOD別）とし、形状パラメータによる頂点順変更を禁止。既存のflow経路は保護、R2は独立preset。
- 顔は連続クアッド基盤を維持し、実頂点/解剖学アンカーに基づく局所変形を加える。パーツの再フィット、閉鎖/面反転/局所つぶれ/接触監査を行う。ライブ変更と再生成用パラメータを区別する。画像依存の固有形状や既存キャラクター複製は禁止。
- 10段階を品質向上の設計目標とし、1採寸 2毛根 3分け目 4外形/被覆 5層 6毛流れ/質感 7目/眉/瞼 8鼻/唇/頬/顎 9再フィット/GLB構造 10実画像/実機。10段階完了や品質10倍は実証なしに宣言しない。詳細は MANNEQUIN-V4-STRUCTURE.md の R2 節。CIの起動はユーザー明示許可まで保留。registry、2D、公開、旧ライン変更なし。
- ローカル検証結果：R1保護BlendからV4 R2実GLB 292,768 triangles（27.9%減）/163骨/339モーフを出力、GLB再読込と皮膚UV/法線/ゼロ面検査合格。25顔パラメータ50方向非ゼロ・反転0。頭幅＋髪複合パラメータ変更で9領域の接続ハッシュ不変。後頭レイ120/120を覆うが全頭皮・動的干渉は未検証。5方向画像で地肌露出は軽減するが毛束段差・質感・顔の写実性が残るため正式品質不合格。CIはユーザー許可まで未起動。詳細証跡はMANNEQUIN-V4-STRUCTURE.md。

### V4 R3：顔面解剖学的局所トポロジー・97追加制御（2026-12-28、未承認）
- 要求：現在の重ね合わせ方式で左右目・鼻・口・耳、涙袋/涙溝、鼻下/人中、ほうれい線、フェイスライン、歯・舌に独立した局所パラメータを持たせ、細部の形状追従を可能にする。提示画像は写実品質の方向性のみ。汎用R2原本、既存骨格/UV/モーフ/毛束を保護し、未校正写真の投影を形状の代替にしない。
- 実装候補：既存連続皮膚の実測アンカーから、局所クアッド細分と遷移三角形を決定論的に生成。既存頂点IDと既存キーの元頂点は不変。UVループ補間、最大4正規化ウェイト、左右独立モーフ、まつ毛/眉の同名連動、口内独立モーフ、mm範囲スキーマ、部位別頂点索引、適用CLI、実GLB監査・撮影を追加。旧179形状パラメータ・339方向モーフを保持、追加97制御（84皮膚、13口内）、推奨刻み0.05mm、各限界±0.75–2.8mm。詳細は dev2-modules/characters/mannequin/v4/FACE-ANATOMY-R3.md。
- ローカル結果：連続皮膚13,380→22,190頂点（21,500クアッド＋1,376遷移三角形、閉殻・連結1・非多様体0）、舌226→898頂点。旧モーフ原点誤差0、body 507方向モーフ、163骨、21メッシュ、311,732三角形、35,560,148 bytes。GLB実バイトで新規230対象ノード/方向モーフ非ゼロ・符号一致・旧名全保持、最大4ウェイト、最大誤差1.788e-7。194方向＋限定複合12試験で面反転0、複合最低面積比0.92058。実GLB再読込、皮膚UV/法線/ゼロ面0異常。SHA256 f842409de5c139ba02cb66907121479aaed96e7c34ca401cc7f88c2852c77a4a。正面/斜め/髪なし正面・側面/パラメータ変更画像を確認。口内白線軽減、しかし髪・肌・目・顔形の写実性不足のためG5不合格。歯は既存アーチ代理形状、個別歯冠・咬合・全組合せの衝突・全身動作・全LOD・Pixel・ビューア操作UI・完全ロック素材CIは未検証/未実装。ローカル候補、CI明示許可待ち、registry/2D/公開/旧ラインは変更しない。
