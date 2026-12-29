## 2026-12-29 / V4 正面・画素外観回帰（未承認・実測）
- 起点 dev2-objects `c0bb9a777ec87978f5c7d5d74f1cd60043cdda70`。既存画像のみ入力経路を改修し、内部JSON自動生成のまま、実候補GLBを髪あり/なしで独立レンダリング。元画像と固定瞳間スケールで相似整列し、12顔部位+肌・髪のRGB MAE/SSIM/画像勾配、髪マスクIoUを評価。最低部位スコアを採用。形状境界と外観プロキシを各50%で候補順位付け、形状・最悪点の退行ガード、95%目標維持。プロキシは校正済み類似度ではないため正式外観スコアはnull、正式合格false。LPIPS未導入。暗色/有彩色髪のマスクは未観測扱い。
- `numeric/appearance_materials.py`: 共通180制御の上に独立21外観軸（肌/髪/眉/まつ毛色、粗さ、肌/髪コントラスト、唇RGB）を実GLBに適用。既存UV・実口部形状支持域から唇マスクを作成（試験14,229画素）、元画像をテクスチャに貼らない。既存虹彩・髪形状制御と併用。入力不可視値は既定値保持。直接の色提案も実レンダリングで採否判断。
- 実GLB外観試験 `appearance-material-probe-evidence.json`: 47 mesh、201 geometry attributes、全morph/weight同一の外観のみ変更確認。実Blender再読込3578 shape-key slots、最大重み誤差1.34e-8、欠落0。構造エラー0。共通V3 SHA256 275eec0feb19d825b0e3c5e23653c3aa3b23cf33a551c0ee9b8be14770a101d2、R12原本 9c611f92a6f386d16de7307eb252b749ff630bc5f1149da4dbb51bb6f2f58e66 不変更。
- **原画12842** SHA256 bd3cb7b96eb29ed45c4f951fdc34fcf83a8ad131308bb4e141fbf97f1024d082（銀髪女性、12967は診断スクリーンショットで原画ではない）。旧最良GLBをSHA完全一致 ee09517a0338ed6bbe0e9f1b6b65ad37c4b6efa292c2bbfc19a827cf0cb7fb90 として復元・再計測しただけ。歴史5/5回を維持、新規候補0。ランドマーク93.2755%、形状境界54.6813%、外観最低31.3867%、虹彩左31.3867%、まつ毛左右36.3464/35.6367%、髪46.1708%、輪郭50.3483%。見た目95%に達していない。実測詳細 `image12842-pixel-measurement.json`。
- **診断12967** 累積第2/5回（前回3候補、今回再基準+色提案+髪分け目計3枠）を実GLBで検証。境界73.8824%維持、外観最低39.7172→39.7304%、共同順位56.7998→56.8064%。色提案は不採用、髪分け目だけ微改善、正式合格なし。候補SHA b4d791c60a1a9eab3afcba21bda16eedaae6e5aa3d608df39d0ed343b06f9e2a、入力/基底不変、構造通過。詳細 `image12967-pixel-round2-fit-evidence.json`。
- `regression_history.py`と`image-regression-ledger.json`で既知SHAの累積上限5回/各100、既存プロファイル/基底SHAの復帰を強制。別実行機間のアトミックな予約/自動永続化は未完成（最新receipt同期必須、既知2件は同期済）。同画像の再エンコード重複検知未完成。上限緩和なし。
- ローカル単体39件（外観8件含む）成功。正式評価は未承認、Actions未起動、公開なし、旧ブランチ/マネキン/原画の保護。残: 本物の部位分離/セグメンテーション（髪全色・細眉・まつ毛/虹彩）、質感・形状精密化、照明分離、知覚尺度の校正、永続回帰履歴、画像UI→公開検査。次はまず共通基盤を汎用改修し、原画12842は再計測のみ（5回上限到達）。原画の新規最適化枠はユーザーの明示判断が必要。正式95%・全工程完了を主張しない。

## 2026-12-29 16:58 JST V4 実画像入力・第二チェックポイント（最新、未承認）
- 前回 `4f9b9ebff8c3831bbb92e545f0eaf6e21d70e835` を基礎に頭部・額・首の7軸について独立パーツ追従を連続ガウスRBF場に改修（13,434頭部頂点、1,023ボクセルサンプル、グローバル制御はアフィン尾部、局所制御は距離減衰）。頭幅の髪は前回の頭皮アフィンを維持。近傍4点補間は従来の対象選別にのみ使用し、実変位には使用しない。点群近似RMS最大0.470mm・最大残差3.673mm。生成時の端点三角検査を追加し、未承認のまま保存。人体原本不変更。
- v3共通GLB SHA256 `275eec0feb19d825b0e3c5e23653c3aa3b23cf33a551c0ee9b8be14770a101d2`、180制御維持、追加71欠落0、47 meshes/163 bones/383236 triangles。v3の163形状×4値=652検査を実行。全4値通過150/163（v2:144/163）、±0.12単独検査163/163、旧19不合格→13不合格。残る13: 頭幅負端点のContinuousBodyと左右耳6種（width/lobe/shape/roundness/wing/flap）。未合格範囲は安全閾値緩和・無断縮小せず候補を拒否。全範囲連続・自己交差/接触・多角度は未認証。
- 同じ8形状+虹彩2軸の複合試験: 実効指定量100%、面積比0.92562754、反転0・歯外部露出プローブ0。4眼球位置の他部位漏れ0をv3で再検証。v1/v2派生をインストール済み共通モデルとして再利用しない。単体31件PASS・構文検査PASS。
- **実画像12967**（Library ID `libfile_cc9588782ed08191b8a4be1ff8b4bda2`、SHA256 `0f6be734c94544f91907ee9f7e8930fc1d8cccad668ffe04d490c73283ae2516`、スクリーンショット）を v2 の `image_to_glb.py` へ画像だけ入力。MediaPipe 0.10.21＋Blender 4.3.2、64 samples、1回3候補（baseline/geometry_seed/supplemental_image_seed）で内部JSON生成、実GLB出力、髪なし/髪あり実レンダー、整列重ね合わせ。境界代理スコア18.7387%→47.1991%→73.8824%、最終ランドマークのみ93.9593%、目73.8824/鼻94.7877/口93.5484/輪郭93.9593%、最大点誤差0.09530 IPD。95%未達、外観スコアnull（正式外観判定未実装）、髪生え際は遮蔽0/13列で未観測。画像・原本SHA不変。実画像対象は既存マネキン画面のスクショであり、多様な人物画像への汎用性は未検証。
- 画像適応後のv2実GLB `40c58a0c52a876f0e7e2af336eb1312d458bdb1eff893b0a9b6e52ec7a6da693`。同じ内部JSONをv3へ再適用し `0e2e8e911469a240c7f0e6ddfd97ce85934eee559ac27477235edb17d625c7cb` を実出力。47メッシュの実効頂点/法線/接線誤差0、201基礎属性ストリーム、9埋込画像SHA、材質/インデックス/ノード/骨逆バインド一致。Blender3578キー再読込・欠落0・weight最大誤差1.337e-8。v3再適用は同一形状・同一パラメータの検証で、新たな回帰候補探索ではない。画像比較保存 `libfile_583ebedbda0081918337872cae1f6b41`。v2実レンダーでありv3同一実効形状を照合した証拠。
- 永続証拠: `numeric-control-v3-evidence.json`（全163軸の個別値と失敗メッシュ、共通生成環境、複合/眼球検査）、`image12967-fit-evidence.json`（入力SHA、全3候補、最良の内部パラメータ、比較画像ハッシュ・計測値・v3の同等性、環境、回帰履歴）。`numeric/audit_candidate_equivalence.py` 追加。12842は既に5回、12967は1/5消化し残4回。過去履歴をリセットしない。現在の実行入口は1ジョブ上限を強制するが、別ジョブ再開・永続回帰累積制限の自動化は未完。次回は保存済み12967の最良内部profile/round 1を引き継ぐresume実装から開始し、残4回以内で最弱の目・口を改善。12耳極値・頭幅負端点、唇接触、可視生え際、精密な目の形状、全身・側面、GUI/遠隔画像アップロードを継続。正式80工程3/80（画像入力・計測基盤は部分実装済み）。GLBは容量節約・原本保護のためGitに実体追加せず、保護R12原本と登録済み再現コード・内部profileから再生成可能。Actions手動起動/統合/公開なし、旧ライン不変。

## 2026-12-29 16:52 JST V4 180制御実GLB修正・再監査（第1チェックポイント）
- 開始HEAD `2d007966e274f4583cfb07011e54bdcd1d37bc7d`。R12保護原本 Library ID `libfile_90b6d50acbac8191bde5944a91ad16f4`、SHA256 `9c611f92a6f386d16de7307eb252b749ff630bc5f1149da4dbb51bb6f2f58e66` を再取得し、180制御v1 SHA `c518e4aab07775064e5f63d712f617389fa353eb79a9bc6efef91917fd06e8a4` を再現。179制御別候補の履歴と混同しない。R14原本は未回収。
- 旧8形状軸＋虹彩2軸の実試験で縮小32.768%となった原因は head_width の Hair_R9_crown 3三角反転。9髪メッシュへの頭幅追従を近傍4点補間から頭皮220頂点由来の連続横幅アフィン変形に改修。頭皮最大近似残差0.655mm。元の8軸/虹彩2軸 test を同値で再実行し、指定変位100%、面積比0.914125以上・反転0・歯外部露出0。旧安全基準0.32変更なし。
- 4眼球XY位置（schema名offset_x/offset_z）旧ネイティブ形状に歯・舌最大0.827mm、眼球中心30mm外の皮膚最大2.153mmの変位漏れを確認。ネイティブ眼球の軸方向移動量を保持し、眼球・局所皮膚・同側上下まつ毛だけに連続局所モーフを新設。4軸の口腔・30mm外皮膚・反対側体表の端点変位実測0mm。旧生モーフ／原本は保護。
- 修正後の派生共通180制御（163形状、16虹彩、1材質）SHA256 `f5910a2854f10b3d72cc503ba7af460f1744eaa811aa296e3cff7b3266b6a8d8`。47 meshes/163 bones/383236 triangles、構造エラー0。複合GLB実体Blender 4.3.2再読込3578 shape keys/欠落0/最大weight誤差2.683e-9。旧v1キャッシュは再利用禁止、保護原本からv2を再生成。
- `numeric/audit_numeric_ranges.py`：163形状×4値＝652単独状態を検査。144軸は全4値の三角検査通過、19軸は端点等で不合格（頭幅/高さ/奥行き/額高さ/額突出/こめかみの6軸は±0.12付近にも不合格あり）。全範囲・複合・接触・写実合格を主張しない。眼球分離証拠を含む `numeric-control-repair-evidence.json` を保存。単体29件PASS。
- MediaPipe 0.10.21隔離環境で導入・実API確認。画像12967.webpの画像のみ入力回帰（1回×最大3候補、64 samples）をローカル実行中。12842の過去5回履歴をリセットしない。未承認結果／Actions未起動、旧枝・原本不変。
- 正式工程A01/A02/A05の3/80を証拠確定（現在対象はR12由来180候補、R14原本の別系統は未回収）。次: 19軸の部位別トポロジー及び追従を修正し、画像処理結果・生え際可視性・目鼻口輪郭のスコアを追記。次回再生成は protected R12 common + numeric/complete_face_controls.py、形状検査は numeric/audit_numeric_ranges.py、眼球分離は numeric/audit_eye_isolation.py。原画・GLBはGitHubへ追加しない。正式承認・公開は未実施。

## 2026-12-29 16:37 JST / 高思考引き継ぎCHECKPOINT（V4独立制御）
- **今回の実装**: `dev2-modules/characters/mannequin/v4/numeric/classify_morph_overlap.py` を fail-closed 化（コミット `f2a54d08`）。入力 `per_control`・group集計・top pairsの制御名・共有頂点数を検証し、グループ別合計が総数と異なる場合は明示拒否。分類は優先度のみで、独立性の承認は常にfalse。
- **今回のテスト追加**: `numeric/test_classify_morph_overlap.py`（`b2b26dce`）、6件（分類の左右対称性、3カテゴリ集計、件数不一致拒否、未知制御拒否、頂点数不正拒否、グループ名不正拒否）。
- **ローカル実データ再検証**: `/mnt/data/mannequin_v4_179_full_morph_audit.json` をPythonで再集計。179制御、共有9,718件 = 高優先841 + 顔内2,466 + その他6,411、無効/非有限変位リストは空。PASS。**GitHub版Pythonユニットテストの実行は未確認**（GitHub Actionsは明示許可まで禁止）。
- **監査対象の限定**: 未承認ZIP `mannequin-v4-structure-unapproved.zip` の179制御モデル。SHA256 `d981e9cbd3d5d262d0d3ec176a01169baca1b7d84784a5e569c8fffd4962e881`。180制御の共通原本とは別。19件の片方向制御は仕様照合済みで、必須端点339件の欠損0。
- **重要な未解決**: 841件は顔制御と胴体制御が同一頂点を共有する*組合せ数*であり、不正件数ではない。眼付近1587頂点における胴体縦スケール正方向はほぼ一様な頭部追従、負方向は最大残差約1.48mm。顔の部位マスクと局所変形ヤコビアンに基づく意味判定が必要。目・鼻・口の形状パラメータとトポロジーの改修は未完。
- **次回作業順**: (1) GitHub版単体テストのオフライン実行環境整備と6テスト実行 (2) 841件の実座標×変位方向の局所マスク検証と誤連動候補の抽出 (3) 目鼻口の左右・XYZ・輪郭制御の不足差分を棚卸し (4) 原本180制御GLBを特定しSHA固定 (5) fail-closed複合変形と画像投影回帰 (6) 合格後のみCI統合公開。独立ジョブは並列化し、実装・テスト・結果をCHECKPOINTとDETAIL-DESIGNに毎回追記。
- **受入状況**: 統合80工程の正式完了0/80。A03/A04/H04の検査基盤のみ部分着手。正式品質基準は緩和しない。旧DEV/STAGE/PROD/MAIN/OW変更禁止。GitHub Actions未起動。コミットはすべて `dev2-objects` の `[skip ci]`。
- **ローカル成果物**: `mannequin_v4_179_full_morph_audit.json`, `mannequin_v4_179_overlap_triage.json`, `mannequin_v4_179_cross_region_geometry.json`, `mannequin_v4_eye_torso_deformation.json`。新しいチャットでファイルが見えない場合はGitHubのこのCHECKPOINTを正本とし、存在しないローカルファイルを検証済み扱いしない。

## 2026-12-29 エリンドル800区画・全78素材の制作定義と10工程台帳
- 設計書 `docs/design/ERINDOR-800-TILE-PRODUCTION-PLAN.md` を新規登録（コミット `9b2d2cdd`）。既存78定義を用途別に分離し、地表16はPBR、地形13は共通ベース、流水11・道路10はASSY、植生10・自然物8・人工構造物10は独立オブジェクトとする。
- 台帳 `dev2-modules/objects/erindor-800-tile-production-tracker-v1.json` を新規登録（コミット `141a18bb`）。78件にID、日本語名、工程依存、QA、承認状態を設定。工程P0〜P9の10段階を定義。
- **工程登録のみ完了**。制作完了0/78（未監査）、実装工程完了0/10。既存GLBの突合、生成、区画配置、公開は未実施。旧ラインと共有原本は未変更。

## 2026-12-29 未承認179制御GLB・高優先度841組の実座標/局所変位検査
- 実GLB SHA256 `d981e9cbd3d5d262d0d3ec176a01169baca1b7d84784a5e569c8fffd4962e881` の共有頂点841組について、メッシュPOSITIONから共有頂点座標のbounding box/重心を抽出。ローカル成果 `mannequin_v4_179_cross_region_geometry.json`。例 `r-eye-trans`×`torso-scale-vert` はmesh0で1,587頂点共有、高さ1.3942〜1.59935m。
- 上記の左右眼各1,587頂点に対し `torso-scale-vert` の正負端点変位を実測。正側は平均Y+0.109125m、共通平行移動からの最大残差約0.000001125m（ほぼ一様移動）。負側は平均Y-0.045749m、最大残差約0.001484m、RMS約0.0000527m。共有頂点は必ずしも誤連動ではない。正側は頭部追従の可能性が高いが、負側の局所残差は追加調査対象。ローカル成果 `mannequin_v4_eye_torso_deformation.json`。
- この検査は未承認179制御GLBに限る。180制御原本未取得、解剖学的マスク審査/品質合格未達。正式80工程0完了。Actions未起動、旧ライン不変。

## 2026-12-29 未承認V4・179制御の共有頂点9,718件を調査優先度分類
- 前回実測 `mannequin_v4_179_full_morph_audit.json` の `overlap_pairs_by_group` を集計。顔（目・鼻・口・眉・耳・顎・頬・額）×胴体等（torso/hip/stomach/buttocks）の遠隔部位共有841件、顔内の異なる部位間2,466件、同一部位・その他6,411件。合計9,718件で整合。
- `numeric/classify_morph_overlap.py`（a6dd3960）をGitHub登録。入力監査JSONを解剖学的グループで振り分けるだけで、共有の不正・正常は確定しない。実際のメッシュ位置/部位マスクの意味審査は未実施。
- ローカル分類スクリプトのPython構文検査と集計件数の一致を確認。GitHub版コードの実行テストは未実施。ローカル成果 `mannequin_v4_179_overlap_triage.json`。80工程正式完了0、Actions未起動、旧ライン不変。

## 2026-12-29 V4未承認179制御・実GLBモーフ全件変位監査
- ローカル `mannequin-v4-structure-unapproved.zip/mannequin_v4_lod0.glb` (SHA256 d981e9cbd3d5d262d0d3ec176a01169baca1b7d84784a5e569c8fffd4962e881) の339必須モーフ端点を通常/スパースaccessorとして実復号。179制御すべてで実変位を検出。必須端点欠損0、非有限変位0、ゼロ効果端点0。
- 制御同士のメッシュ別共有頂点を9,718組検出（同一制御組が複数メッシュに跨る場合は複数件）。共有は必ずしも不具合ではない。頭部/目/鼻/口などの許可追従・境界補間・不正漏れは意味分類が未了。
- 実測結果はローカル `mannequin_v4_179_full_morph_audit.json`（制御別変位頂点数・最大変位・上位共有組を記録）。実監査スクリプト `audit_v4_179.py` はローカルでpy_compile成功。179制御の未承認GLBであり180制御共通原本とは別。80工程の正式完了0、Actions未起動、旧ライン不変。

## 2026-12-29 V4未承認179制御・19端点の仕様照合完了
- ローカルZIP `mannequin-v4-structure-unapproved.zip` 内の `parameter_schema.json` と前回の実GLB端点監査を照合。179制御のうち19制御は `negative:null` / `limits:[0,1]` の片方向制御（頭部形状7、目眉表情8、口表情4）。したがってMIN端点は不要。
- 仕様上の必須端点数は `179*2-19=339`、前回GLBで検出した339端点と一致。**このモデルにおける端点名の不足候補19件は解消**。ただし端点名一致のみで実変位・独立性・品質合格を意味しない。179制御V4はR12由来180制御と別系統。
- ローカル検証結果 `mannequin_v4_179_endpoint_resolution.json`。80工程の正式完了は引き続き0件、Actions未起動、旧ライン不変。次: 実変位とトポロジー監査、180制御原本照合。

## 2026-12-29 V4未承認GLB構造監査（即時ローカル）
- `mannequin-v4-structure-unapproved.zip` の実 `mannequin_v4_lod0.glb` を展開・解析。SHA256 `d981e9cbd3d5d262d0d3ec176a01169baca1b7d84784a5e569c8fffd4962e881`。179制御のスキーマ、20メッシュ、184ノード、1スキン、全メッシュ合計541モーフターゲット。
- 179×2=358端点名を照合して339存在、19個のMIN名が見つからない。片方向制御の可能性があり仕様照合前に欠損と断定しない。R12由来180制御とは別系統で、品質合格には使用しない。ローカル監査JSON `mannequin_v4_179_structural_audit.json`。
- 実メッシュの独立性/三角面/画像一致は未判定。Actions未起動、旧ライン不変。80工程正式完了0件。

## 2026-12-29 数値独立性監査の構文再修復
- `numeric/audit_control_independence.py`（6539c293）と `numeric/test_audit_control_independence.py`（bef36e35）に、前回追加した `per_control_changed_vertices` 部分でリテラル `\\n` が混入していたことをGitHub実ファイルで確認。両ファイルを実改行へ修復。前回の変更はこの修復までPython構文不成立であったため、稼働済みとみなさない。
- `per_control_changed_vertices` はモーフ制御ごとのノード別影響頂点数を報告。実GLB180制御の全件監査、Pythonテストの実行、形状改修は引き続き未実施。正式完了0/80、Actions未起動、旧ライン不変。

## 2026-12-29 統合80工程・制御別頂点数の監査拡張
- `numeric/audit_control_independence.py`（d5928367）: `per_control_changed_vertices` を追加し、制御×メッシュごとの実変形頂点数を監査JSONに出力。重複6組の共有頂点数と合わせて原因切り分け可能。
- `numeric/test_audit_control_independence.py`（fd797f14）: 独立した2制御の頂点数が各1になることを検査するアサーション追加。
- GitHub登録のみ。最新変更後の単体テスト実行と180制御原本での監査は未実施。A03/A04/H04は着手、正式完了0/80。Actions起動なし、旧ライン変更なし。

## 2026-12-29 統合80工程・安全ガードのfail-closed化（e5c70afe）
- `dev2-modules/characters/mannequin/v4/numeric/apply_numeric.py` の既存挙動を調査。従来は三角面/歯の干渉ガードにより `f` と `lf` を縮小した後、その縮小値をGLBへ出力していた。今回、`f<1` または `lf<1` の場合はGLB出力前に明示エラーとして拒否する処理を追加。無断縮小を合格とみなさない。変形を安全に成立させるトポロジー改修は別工程で未実施。
- ローカル資産 `mannequin-v4-structure-unapproved.zip` の中身を確認: `parameter_schema.json` と `report.json` は179制御、GLB `mannequin_v4_lod0.glb` は20メッシュ/184ノード/1スキン。これはR12+180制御の共通GLBと同一である根拠はなく、全180制御の検証済みとは扱わない。
- 既存レビュー用GLBの4モーフ・6共有組の部分監査結果は維持。GitHub Actions未起動、旧ライン変更なし。新しいfail-closed処理の実行テストは未実施。80工程の正式完了0/80。

## 2026-12-29 統合80工程・実GLB部分監査（ローカル）
- 現行統合工程正本は全80チェック未完了。A03/A04/H04は着手、正式合格未達。
- 手元の `V4_precision_fit_review_compact.glb`（26,059,504 bytes）をローカルPython+NumPyで解析。GLBの通常/スパースアクセサを復号し、`v4_numeric_schema` 21制御のうち形状モーフ4制御について端点POSITION差分を検査。欠損/非有限エラー0、同一`ContinuousBody`上で6組の共有頂点を検出。例：face_cheek_width×face_chin_height=2776、×face_chin_width=3704、×face_jaw_width=9782。共有頂点は許容連動の可能性があり独立性合格ではない。
- このレビュー用GLBは180制御の共通原本ではないため全件監査不可。監査結果はチャット作業環境の `mannequin_independence_partial_audit.json` に記録。GitHub Actionsは起動していない。次: 180制御原本確保→全件実測→部位意味分類→局所変形修正。

## 2026-12-29 マネキン独立性監査コード構文修復（abe12611）
- 原因: numeric/audit_control_independence.py の条件式にリテラル \\n が混入し、Python構文が成立しない状態だった。
- 対象: dev2-modules/characters/mannequin/v4/numeric/audit_control_independence.py。混入したエスケープのみ実改行へ修復し、監査ロジック・品質閾値は変更しない。
- 検証: GitHub上の修正コミットを確認。実Python単体テスト・実GLB監査は未実施（作業環境からGitHubへの直接clone不可、実GLB未取得）。A03/A04/H04は着手のまま、完了加算なし。
- Actions: 起動禁止を維持。コミットは [skip ci]。旧ライン変更なし。残: Python単体テスト、180制御実GLB監査、意味分類、32.768%原因調査。

## 2026-12-29 統合80工程 続行（独立性監査テスト追加）
- `numeric/test_audit_control_independence.py`（9ca43f65）: 独立頂点・共有頂点・欠損モーフの3オフライン単体テスト追加。監査本体は端点数/重複とepsilon妥当性を追加拒否（6f655521）。既存A03/A04/H04の検査基盤を強化。
- 未実行: 単体テスト、実GLB監査、180制御の部位別意味判定、複合変形・実画像品質。GitHub Actionsは未起動。合格・完了数を加算しない。

## 2026-12-29 統合80工程 実装開始（A03/A04・H04検査基盤）
- `dev2-modules/characters/mannequin/v4/numeric/audit_control_independence.py` を追加（5ad59c9b）。実GLBの数値モーフ各端点のPOSITION差分から対象頂点集合を抽出、無効結合/欠損/非有限/ゼロ効果をfail-closed報告し、共有頂点の組合せを列挙する。解剖学的に許された連動と不正漏れは別途意味判定が必要。`independence_approved=false`固定。
- 現時点はコード登録のみ。実GLBを用いた監査実行・全180軸の合格・複合変形・Blender/端末検証は未実施。工程A03/A04/H04は着手であり完了ではない。Actions未起動、旧ライン不変。

## 2026-12-29 汎用マネキン・画像適応統合80工程（現行工程正本）
- `docs/design/MANNEQUIN-UNIFIED-ROADMAP.md`（3045b497）に旧人体・画像適応A〜Jと独立形状制御80工程を重複整理して統合。A〜H64工程優先、Iの独立基盤は並行。全身骨格・体型・スキニング・素材・回帰・LOD・公開を維持。人物戦闘42工程は別系統後続。
- 180制御・2画像出力は部分実績。全軸独立性・有効範囲・95%・写実・端末・公開未合格。工程完了は証拠照合後のみ。今回設計登録のみ、Actions起動なし、旧ライン不変。

## 2026-12-29 人物・モンスター管理／戦闘管理の責務分離・42工程仕様
- 正本: `docs/design/CHARACTER-BATTLE-MANAGEMENT-SPEC.md`（コミット eb993412）。人物・モンスター管理が個体/能力値/GLB/アクション定義の正本、戦闘管理はそれを参照して編成・ルール・AI・戦闘実行、戦闘3Dビューアは再生/検証。戦闘側で正本の重複定義は禁止。
- 工程: A共通基盤8、B人物・モンスター管理10、C戦闘管理10、D戦闘3Dビューア8、E品質検証/統合/公開6、計42工程。現在は仕様登録のみで42工程の実装・動作合格を意味しない。旧ライン変更禁止、Actionsは明示許可まで起動しない。

## 2026-12-29 DEV2新エリンドル2D/3D接続検査版（実装履歴）
- 新2D `dev2-modules/objects/map-studio/erindor-2d.html`: 本土800区画定義を読み込んで全体俯瞰（海域除外）と区画選択を提供し、既存の面別2D検査エディターを埋込。個別3D遷移可能。コミット c92d77df、補正9eb9274e。
- 新3D `dev2-modules/objects/map-studio/erindor-3d.html`: 800区画選択、既存2D保存キー `dev2.erindor.face-placement.v1:<sectorId>` の確認、保存済み区画のみ既存3D検査ビューアを埋込。コミット5e8a0913、補正ff8783cf。
- 一覧画面 `dev2-modules/objects/registry.html` に新2D/新3D導線を追加。コミット813ca1d8。
- **未完了**: 独立したネイティブ新2D編集・新3Dレンダリングの実装（現状は既存検査画面を埋め込む暫定統合）、サーバー正本保存、800区画3D同時/周辺ロード、実ブラウザの表示・操作検証、公開反映。GitHub Actionsは起動せず。検査用localStorageは端末ごとに独立し正式正本ではない。
- 優先: 新画面のブラウザQA→2D永続正本化→新3Dレンダラー独立化。元A～Fは維持しB/C/D素材制作はEと並列。

## 2026-12-29 改訂工程：新エリンドル2D・新エリンドル3Dを先に成立させる（優先順位変更）

### 画面の定義と現状
- **新エリンドル2D**: DEV2専用の800区画編集・保存の正本画面。既存 `dev2-modules/objects/map-tiles/common-terrain-base/provisional-placement.html` は「面別2D配置検査」であり正式新2D画面とは区別する。既存実装は1区画を選択し120×90セルを表示、端末localStorageに保存する検査用で、800区画全体の永続正本は未完成。
- **新エリンドル3D**: 新2Dの保存済み正本から全体・周辺区画を描画する専用画面。既存 `approved-instance-preview.html` は検査用ビューアであり新3D画面の完成を意味しない。
- **オブジェクト一覧**: 地形PBR・仮承認素材を登録・検索する入口。地表PBRは独立GLBではなく共通地形ベースの面材質として表示する。
- 旧DEV/STAGE/PROD/MAIN/OWは変更禁止。仮承認と正式写実品質合格は分離。旧検査画面は移植元・検証手段として保持し、新画面の代用とみなさない。

### 新しい優先順序・ゲート
1. [ ] **G0 現状監査**: 既存画面URL、registry、800区画JSON、PBR素材、2D保存形式、3D変換・公開経路を確認し、未接続箇所を列挙。
2. [ ] **G1 オブジェクト一覧**: 800区画地形10種・共通ベース・仮承認状態・テクスチャサムネイル・2Dへの導線を実画面で検証。
3. [ ] **G2 新2D画面の独立作成**: 新専用URL、800区画選択・全体俯瞰、区画境界、2D地表・道・川を表示。旧検査画面と区別できるタイトルと導線。
4. [ ] **G3 2D正本永続化**: 区画・面別・配置・標高の変更をバージョン付きで保存・復元。端末localStorageのみを正式正本としない。保存競合・破損・再読込を検証。
5. [ ] **G4 新3D画面の独立作成**: 新専用URL、登録済み共通地形GLB/PBR、共有頂点メッシュを使用し、まず1区画を実描画。
6. [ ] **G5 保存→3D接続**: 新2Dの保存完了時に新3Dが同じ保存版を参照。未保存変更の反映禁止、未登録素材の表示禁止、2D/3D一致テスト。
7. [ ] **G6 800区画段階読込**: 周辺区画ロード、LOD・インスタンス・メモリ上限、境界シーム、カメラ操作・移動を実装。全864万セル一括描画は禁止。
8. [ ] **G7 実画面検証・検査公開**: 一覧→新2D→保存→新3Dのブラウザ実動作、スマホ表示・30秒ロード目標、回帰後にDEV2のみ統合・公開。GitHub Actions起動は既存の起動許可ルールを守る。
9. [ ] **G8 道路地形B**: 19,108急勾配道路セルの自然な切土盛土、幅・曲線・交差点・ガードレール、境界保持を新2D正本へ保存し3Dで確認。
10. [ ] **G9 水域橋C・立体景観D**: 不足66区画の河川・橋ASSY、流水・滝、植生・岩・LODを独立並列制作し、仮承認登録→新2D配置→保存→新3D反映。
11. [ ] **G10 最終品質**: 正式写実審査・回帰5回上限・Pixel 8a負荷、全体景観検証。品質基準は緩和しない。

### 依存関係と判定
G0→G1/G2/G4を並行開始、G2→G3、G3+G4→G5、G5→G6→G7。B/C/Dの素材制作は並行できるが、正式な反映判定はG5以降。**最初の受入基準は基礎Aの仮承認地形が新2Dと新3Dの双方に表示され、2D保存後に3Dで同じ区画・地形・材質を再現できること**。現状この実画面合格は未確認。既存60工程は詳細作業のバックログとして維持し、このゲートを先行する。

## 2026-12-29 B工程開始：道路勾配の2D正本監査
- road-grade-audit.mjs (0b25029c) を追加。保存済み2D区画の共有頂点標高とroadCellsから勾配角を算出し、15度超の道路セルを位置付きで抽出。入力を変更しないため区画境界を破壊しない。
- road-grade-audit.test.mjs (07630502) を追加。平坦・急勾配・重複・範囲外を検査するが、テスト実行は未確認。
- 既存全域監査の急勾配19108セルは未修正。次は区画境界固定の道路補正アルゴリズムと、道路・河川・橋の優先順位を実装・検証。Actions未起動、旧ライン変更なし。

## 2026-12-29 基礎工程Aクローズ検証
- 基礎12項目の生成・登録成果物は d62f7ce25b4c0c03830acfe6a31ee5ab0552363f に存在。800区画、864万セル、1534境界組、地表PBR10種、9種27画像、素材参照不足66区画（川・橋）を既存監査JSONで確認。
- 追加: terrain-foundation-audit.test.mjs (53394a8d) に800区画定義・素材登録・画像パス・未解決ASSYの整合回帰を実装。
- QAテストの実行結果は未取得。よって基礎工程は『成果物実装済み・自動回帰未実行』。正式品質承認ではない。Actionsは起動していない。
- 次工程: B道路勾配19108セルの補正、C流水・橋ASSY、D植生立体化を並列化。旧ライン変更禁止。

## 2026-12-29 エリンドル800区画・60工程ロードマップ
基準実績 d62f7ce25b4c0c03830acfe6a31ee5ab0552363f。13/60工程実施済（工程数21.7%、作業量ではない）。734/800区画は素材参照不足なし、66区画は流水・橋ASSY不足。境界1534組一致。新規9種27画像、地表10種仮承認。法線・粗さ近似、正式品質未承認、ブラウザ未検証。

### A 基礎
1. [x] 本土800区画定義
2. [x] 区画座標・大陸輪郭
3. [x] 864万セル展開
4. [x] 共通ベース接続
5. [x] 共有頂点・標高検査
6. [x] 必要素材抽出
7. [x] ChatGPTテクスチャ生成
8. [x] PBR画像27枚生成
9. [x] 継ぎ目数値検査
10. [x] 地表10種仮承認登録
11. [x] 800区画上面材質割当
12. [x] 本土地図画像出力

### B 地形道路
13. [x] 急勾配抽出
14. [ ] 道路平坦化・縦断勾配補正
15. [ ] 道路幅・曲線・交差点補正
16. [ ] 山岳切土盛土
17. [ ] ガードレール
18. [ ] 崖側面材質
19. [ ] 地表材質混合
20. [ ] 区画境界標高再検査

### C 水域橋ASSY
21. [ ] 河川経路流向検査
22. [ ] 河床川岸形状
23. [ ] 水面メッシュ
24. [ ] 流水アニメーション
25. [ ] 滝メッシュ流水
26. [ ] 泡飛沫反射
27. [ ] 橋ASSY衝突
28. [ ] 流水滝同期音源
29. [ ] ASSY仮承認登録
30. [ ] 不足66区画補完

### D 立体景観
31. [ ] 既存樹木低木検査
32. [ ] 立体草
33. [ ] 立体花
34. [ ] 岩小石
35. [ ] 近中遠LOD
36. [ ] 仮承認登録
37. [ ] 標高気候別植生配置
38. [ ] 森林草原山岳景観
39. [ ] 集落寺院城下町配置
40. [ ] 重複埋没検査

### E 2D正本3D
41. [ ] 800区画2D配置確定
42. [ ] 面別材質立体レイヤー確定
43. [ ] 2D永続保存
44. [ ] 保存時自動3D変換
45. [ ] 登録参照検査
46. [ ] GLBインスタンスLOD最適化
47. [ ] 周辺区画動的ロード
48. [ ] 衝突歩行経路
49. [ ] 昼夜天候季節
50. [ ] エリアBGM環境音

### F 検証公開
51. [ ] 一覧実画面
52. [ ] 800区画2D表示
53. [ ] 保存3D反映
54. [ ] カメラスティック歩行
55. [ ] Pixel 8a負荷
56. [ ] ロード30秒以内
57. [ ] 全区画回帰
58. [ ] 詳細設計CHECKPOINT更新
59. [ ] DEV2統合Actions
60. [ ] 検査公開実画面

B/C/Dを独立並列化し、完成素材からEへ順次接続。2D唯一正本、登録済み素材のみ使用。Fは回帰・実画面検証後に実行。旧ライン変更禁止。仮承認公開後に正式写実品質審査を別工程で実施。今回の保存は計画更新のみ、Actions起動なし。

- 2026-12-29 V4/R14登録のトランザクション化: d2f7fa6 で一時GLBに登録し、実POSITIONデルタ有限性と原本SHAを確認した後だけ最終出力に移す方式へ修正。d1fb708 で正常出力と非有限値拒否の単体テストを追加。実テスト/Blender/原画回帰未実施、Actions未起動。\n- 2026-12-29 V4/R14実GLB数値登録検査: 0ce3b93 で物理パラメータNaN/Inf拒否。afb70c1 で numeric/prepare_r14_numeric.py を追加し、生成済GLB＋cage_morph_schema.json→登録済GLB→全対象ノードの実POSITIONデルタ有限性検査→SHA256/件数/未承認レポートまで一括化。コード登録のみでバッチ実行未確認。ローカルgit ls-remoteは github.com DNS解決不可、blender未検出。Actions未起動。\n- 2026-12-29 V4/R14まつ毛連動修正: 0740880 で generate_v4.py の cage_eye_* スキーマに顔本体と対応する Lashes_upper/lower_{L,R} のノードを列挙し、数値適用時にまぶたとまつ毛が同じ重みで動く契約に修正。7147dce で複数ノード登録テストを追加。Blender実GLBの生成・まつ毛接触品質・テスト実行は未確認。Actions未起動。\n- 2026-12-29 V4画像回帰テスト補強: e55914e で新規R14探索軸（左右目/眼球/鼻/口/顎）と旧必須軸の互換性を検査するテストを追加。奥行き専用の眼球Yオフセットは正面画像探索から除外。ローカル環境はGitHubのDNS解決不可、テスト・Blender実行は未確認。Actions未起動。\n- 2026-12-29 V4/R14顔回帰接続: 0d50c44 で fit_front_image.py の探索軸に任意のcage/globe数値モーフを追加（目頭/目尻/まぶた、眼球半径/位置、鼻、口角/唇、顎）。既存の必須制御のみを欠損ゲートに残し、旧GLBとの互換性を維持。実GLB登録→数値適用→原画画像回帰の一貫実行は未検証、正式承認なし、Actions未起動。\n## 2026-12-29 — 地形変換実装
- ea1ad7f5 / a33c4967: 意味ID変換と単体テスト4件。terrain-sector-migration.mjs: 区画2D正本へ素材パレット接続、800区画逐次変換generator。未登録素材を明示。全区画実行、永続保存、描画接続、テスト未実行。画像生成保留。Actions未起動。

## 2026-12-29 — 800区画から現行共通地形方式への移行工程（確定）
1. 既存800本土区画のID・座標・標高・地形分類・道路河川経路を維持し、再設計しない。
2. 4mセル・120×90セル/区画・121×91共有標高頂点を共通地形ベースに接続。境界一致を検査。
3. 旧P1 IDは意味分類のみとし、terrain-material-requirements.json の新規素材予定IDへ変換。旧資産復元禁止。未登録素材は不足扱い。
4. 不足テクスチャをChatGPTで生成（現在保留）、シームレス/PBR検査、オブジェクト一覧のマップチップへ仮承認登録。河川・橋・立体植生は独立部品。正式承認と区別。
5. 登録済み素材を共通土台の六面レイヤーへ割当、立体植生/岩を独立配置、道路/河川/橋を経路からASSY化。欠損は明示し偽装しない。
6. 全800区画の新方式2D正本を永続保存し、保存データのみから3D生成。共有GLB/LOD/衝突/歩行/隣接境界を検査。
7. 同一revisionの統合公開契約を修正、全回帰・実画面・Pixel 8a検証後にdev2→公開。旧ライン不変更。
- 並列化: 変換規則・登録契約・永続保存・公開契約は独立先行。画像生成は保留。全面変換、実素材登録、全区画保存、実描画は未完了。

## 2026-12-29 — マップ全セル編集・素材不足台帳
- cdf27c3f / dc4f20df: セル別六面差分と任意セル編集UI。4e318d48: 区画3Dへ差分配置接続、四隅平均標高による暫定接地。214e31e8 / 2917688d: 正規化と回帰テスト追加（未実行）。89fc37e9: 基準revision固定の区画文書保存/復元モジュール（GitHub自動保存未接続）。
- 110d5257: erindor-field-908.mjsの11種地形意味IDを terrain-material-requirements.json に不足素材として登録。これは計画台帳でありオブジェクト登録・画像生成・承認ではない。現行registryは木6＋共通ベース2。画像生成はユーザー指示で後回し。
- 旧ライン不変更。新規Actions手動起動なし。実ブラウザ、テスト、統合、公開、PBR、LOD、標高編集差分は未完。

- 2026-12-29 V4数値登録強化: c9c5108 で既存 v4_numeric_schema のversion等の付帯情報を保持。ffebf42 でモーフ登録・欠損拒否・原本保護のオフライン単体テスト3件を追加。GitHub実装済み、テスト実行は未実施（ローカルGitHub到達不可）、Blender/実GLB未検証。Actions未起動。\n- 2026-12-29 V4数値接続: 0af22c4 で numeric/register_cage_morphs.py を追加。cage/globeのMIN/MAXモーフを実GLBのmesh targetNames/POSITION/頂点数で検証し、既存 v4_numeric_schema に正規化[-1,1]の独立制御として登録。元GLB上書きは禁止。実GLBでの実行・検証、画像回帰連携、虹彩/生え際の追加は未完了。Actions未起動。\n## 2026-12-29 — 仮承認区画地形ソース接続・公開実画面監査
- コード 4c7200a75d46edb95d81ab593ee9ac4ebb71c5e9。新設 provisional-sector-source.mjs は既存800本土定義と908区画の標高・道/川ネットワークから、選択区画120×90=10,800セル、121×91共有標高頂点の2D正本候補を生成する。実登録COMMON_TERRAIN_LAYERED_V1を共通ベースに明示使用し、撤去済みP1地形IDは材質/地形の意味分類としてのみ保存。GLB参照にせず、材質未接続を明示。保存済み標高頂点のみから共有頂点地形メッシュを導出。区画境界共有標高一致をテスト。
- 既存面別配置検査を拡張：800区画の地形2Dプレビュー、明示保存時に区画ソースおよび中心セルの6面配置を端末保存、保存済み区画の3D仮材質表示モードを追加。中心セル以外の面別編集、全区画の永続GitHub保存、道路/河川実GLBとPBR/立体植生全面配置、歩行・衝突・LOD・Pixel8a検証は未完。メニュー相対リンクも修正。正式承認変更なし。
- ローカル回帰51/51 PASS（前回48＋区画ソース3件）、HTMLモジュール構文3件PASS。数量は全800区画を生成・保存済みという意味ではない。ブラウザ実行ファイル欠損のため新画面動作未検証。
- 公開実ブラウザ監査： https://yamadayoshitaka.github.io/hai-gin-rpg-dev2/ と objects/registry.html は表示可能だが木6件のみ。objects/map-studio/index.html は `908区画初期化失敗: unregistered asset P1_CLIFF_SLOPE_V1` を実表示。旧2mフォームも残存。現公開は新コミット未反映。
- 公開repo publish-dev2.yml は統合dev2をcheckout後、開発dev2-objectsの registry.json/verify_artifacts.py だけを混在同期し、固定7件のID契約を検査。現在8件の台帳と矛盾し、共通地形の単体GLBを存在しないlodModels near/mid/far前提で検査する箇所もある。さらに撤去済み旧2D/3Dビューア・bundleを必須化。これが公開復旧の追加ブロッカー。旧統合側には撤去済みP1台帳が残るため、単純に混在同期を外すだけでは削除済み資産の再公開となる。公開契約の同一revision統合ペイロードへの切替、検査用新ルートの実GLB/HTTP/ブラウザゲート、メニューの置換を次工程で整合する。既存正式品質ゲートを緩和せず、今回は旧ライン・公開repo・dev2を変更せず、新Actionsは未起動。

- 2026-12-29 V4追記: c778549で口角高さ制御が口中心線付近で不活性になる式を局所絶対変位へ修正。043faabで口/鼻の各極値が非ゼロ変形を生み、眼瞼リムと補助OBJ頂点を変形させないことを検査する回帰コードを追加。テスト未実行、実GLB/Blender/95%回帰未検証、Actions未起動。\n## 2026-12-29 — エリンドル仮承認・面別2D保存検査（DEV2限定）
- 監査起点 78ecd27d4421e9bf728abfa5e151f9cbab92c2f3、統合 dev2 f121b739258bf3ca7843875a73808881ecdcbc1a。統合Run 52394997718 failure（未登録 P1_FOREST_GRASS_V1 等）、object graph 52394997699 failure（旧map-studio/index.html欠落ほか）、parallel audit 52394997719 failure（guardrail登録0件）。前回公開Run 52382639855 successは新HEADの公開証拠ではない。
- 現行台帳は木6件＋共通ベース2件。f793a467で木以外の地形台帳を明示撤去し原本素材を保護、15b14a15で旧2D/3D画面を明示撤去。旧UI・旧資産を無断復元せず、800区画定義の維持と新規面別配置接続を優先。全800区画の保存済み2D正本ではない。
- コードコミット 4c05b87d0d52b963d631139384bd54a392c3fd5f。COMMON_TERRAIN_LAYERED_V1のみ temporaryApproval=true/placementReady=true、approved=false/photorealApproved=false/active=false、正式品質フラグ不変。GitHub GLB blob 26246ada1d1126d47a7df919fd8afa5ad28b43bf を実取得、実体5028 bytes、glTF v2長一致、六面名確認、SHA256 e63c195a8ddfa1161888b2b1648a77c70852a41e4be55bd90adaa41634ac0cbf。旧CHECKPOINT記載4004 bytesとは異なる現行実測。
- provisional-face-placement.mjs は正式ゲート face-instance-gate.mjs を変更せず独立。仮承認/配置可の両フラグと候補状態を要求、撤回・未登録・重複を拒否。安全なGLB候補パスは読込要求に限る。GLB欠損時は2Dのみ、実読込成功前に3D表示済みと扱わない。
- registry.html の共通地形除外フィルタを修正。旧廃止画面リンクを面別配置検査に差替。provisional-placement.html は既存本土800区画IDを選び、各区画の1つの4mセルを対象に6面内素材追加・個別撤去・面/全撤去、明示保存（端末localStorage）を提供。approved-instance-preview.html の明示mode=provisionalは保存済み設定のみ読込、現行台帳で再判定し、正式審査の既定モードは引続き厳格。3GLB同時読込上限維持。全区画配置、GitHub上の2D正本保存、共有頂点地形ASSY、寸法可変UI、PBR貼付、衝突・LOD・実機は未完。
- ローカル六面回帰48/48 PASS、HTMLモジュール構文3件PASS。既存terrain-scene-binding.test.mjsの構文誤りを修正。ローカルブラウザ試験はChromium実行ファイル欠損で起動不能、実描画未確認。統合・公開は既存の撤去後不整合解消まで未完、正式審査・旧DEV/STAGE/PROD/MAIN/OW不変更。既知の失敗を繰り返さず[skip ci]、今回の新Actions未起動。
- 次: 実ブラウザで一覧→保存→実GLB描画、欠損素材の正直な2D表示、既存800定義を使った新2D正本/共有地形構築、削除済みIDを共通地形＋登録済みレイヤー仕様へ移行、旧テスト・統合契約の新仕様整合、既存検証ゲートを通してdev2→Pages公開。旧画面復元や未登録素材の偽装・品質ゲートの緩和をしない。

## 2026-12-29 — V4顔パーツ独立モーフ追加（実GLB未検証）
- 対象: dev2-objects のみ。共通マネキン・原画・旧ラインは保護。
- face_structure.py: 左右目頭/目尻/上下まぶた曲率、口角左右/上下唇曲率、鼻筋幅/鼻先高さ/小鼻幅の局所ケージ変形を追加。固定アンカーによる独立アタッチメント追従と、保護頂点マスクを入力する独立性監査を追加。保護マスクの実データは未確定。
- test_face_structure.py: 左右まぶた両端値・反対側不変・非顔部不変・アンカー補間のテストコードを追加。実行結果は未確認。
- generate_v4.py: ケージのMIN/MAXモーフ、同側まつ毛への補間モーフ、眼球/角膜のサイズ・XYZ位置の共通モーフを出力する処理を追加。4bee945でパラメータ端値のモーフが黙って省略される問題を修正。
- 主要コミット: f559d39、dcb7988、3af5d55、5642d67、460f973、2b52782、f87a418、11b033a、4bee945。
- 制約: 実Blender/GLB生成、接合・衝突・頂点漏れ・実レンダリング・画像回帰の確認は未実施。虹彩/生え際の独立制御、数値スキーマ連携、GLBモーフターゲットの対応検証は未完了。95%達成の根拠なし。Actions/統合/公開未起動、正式承認不可。
- 次工程: pinned MakeHuman実資産で test_face_structure.py と生成バッチを実行し、実GLBモーフ全極値を再インポート・接合/反転/干渉検査。合格後に数値適用・原画照合へ進む。

## 2026-12-29 — DEV2 地形6面PBRテクスチャ使用可否ゲート
- terrain-pbr-gate.mjs（4565636c）追加。6面の有効PBRレイヤーごとに台帳照合、正式承認・写実承認・仮承認除外、baseColor/normal/roughness の3マップ存在と安全な相対パスを検査。複数有効PBRレイヤーは未実装のレイヤー合成が必要として拒否。
- approved-instance-preview.html（e8819383）に6面別PBR使用可否と未接続理由を表示。仮色GLBは継続し、未承認素材を貼付しない。
- terrain-pbr-gate.test.mjs（27344664）4件を追加し、package.json（1cd38cb3）へ統合。テスト実行は未実施。
- 実PBRテクスチャ貼付、画像生成、シームレス/品質審査、実ブラウザ描画、Pixel実測、正式承認は未完了。GitHub Actions・統合・公開は起動していない。

## 2026-12-29 — DEV2 6面地形GLB実材質バインディング・2D寸法検査
- terrain-scene-binding.mjs（bd1da747）を追加。評価済み面別レイヤーの仮色を6面別Three.jsメッシュ材質へ反映し、材質共有による面間干渉を避けるためcloneを実施。欠損面は例外とする。
- approved-instance-preview.html（c7e2cb92）で地形GLBロード後にBox3寸法を2D正本 dimensionsM と照合。不一致の場合、植生GLBを配置せず検査を停止。仮色適用面を検査表示。
- terrain-scene-binding.test.mjs（bcb6afc0）に6面計画・材質独立・欠損面・寸法不一致の4件を追加。package.json（a6f87e69）で統合テストコマンドへ接続。
- ブラウザでのThree.js実描画・新規Nodeテスト実行・実機性能・PBRテクスチャ・正式承認植生GLB実表示は未検証。GitHub Actions・統合・公開は起動しない。

## 2026-12-29 — DEV2 6面GLB植生の向き補正
- face-instance-orientation.mjs（12164a06）を追加。上・前・右・後・左・底の面外法線と、ローカル+Yを法線方向に向けるクォータニオンを定義。
- approved-instance-preview.html（c4d40af4）でGLB植生の配置時に面別クォータニオンを適用。古い地形GLBロード完了時の世代不一致も防止、成功件数の集計条件を補正。
- face-instance-orientation.test.mjs（4f4fe8ef）で全6面の法線一致・上面恒等姿勢・不正面拒否の3件を定義し、package.json（6222ded7）へ統合。
- 現在の台帳には正式承認済み植生0件。実ブラウザでのGLB植生表示・PBR・スマホ負荷実測・統合テスト実行は未完了。Actions・統合・公開は起動していない。

## 2026-12-29 — DEV2 実GLB検査ビューアの負荷・再読込制御
- approved-instance-preview.html（30484fae）に植生GLBの最大3件同時読み込みとgeneration世代管理を追加。古い世代の結果が新シーンへ混入するのを防止し、再読込ボタンを読込中は無効化。
- approved-instance-preview.test.mjs（f6071b7b）にバッチ上限・世代管理・未承認候補の隔離を検査する2件を追加。
- これはブラウザ描画やPixel 8a実測、GitHub最新版Nodeテスト完走を証明しない。正式承認植生0件のため植生実描画は未検証。PBR・植生品質審査は未完了。Actions・統合・公開は起動していない。

## 2026-12-29 — DEV2 6面地形＋正式承認済み植生の実GLB検査ビューア
- dev2-modules/objects/map-tiles/common-terrain-base/approved-instance-preview.html を追加（7fd56391）。Three.js GLTFLoader/OrbitControlsで登録済み地形GLBを読み込み、face-layer-runtime→face-uv-placement→face-instance-gate で選別した正式承認済み植生GLBを3D座標に読み込み配置する読取専用シーンを実装。
- 個別 viewer.html に専用ビューアへの導線を追加（b5c0743f）。approved-instance-preview.test.mjs を追加（529ed4ce）、package.json の test:dev2-terrain-face に接続（ccebafc2）。
- 既存台帳に正式承認済み植生は0件。実GLB植生配置の動作実証は未達。新ビューアのブラウザ起動、CDN接続、GLBレンダリング、4件の新規テスト実行は未検証。Actions・統合・公開は未実行。
- 次：ブラウザで地形GLBを表示確認、正式承認済み植生GLBが存在する時だけ配置・LOD・負荷を実測、PBR表面・3D植生の写実審査。未承認候補の配置は禁止。

## 2026-12-29 — DEV2 面内植生GLB承認ゲート修正・即時ローカル検証
- 最新台帳のモデル参照キーは activeModel / candidateModel。face-instance-gate.mjs を activeModel 優先へ修正、candidateModel 自動採用を禁止、status=approved・temporaryApproval!==true・approved・photorealApproved・active・placementReady・modelAvailability=verified と安全パスを要求（9c09cde9）。
- face-instance-gate.test.mjs を activeModel 形式・仮承認拒否・candidateModel フォールバック拒否へ修正（e3faf75c）。
- Node v22.16.0 でローカル再構成の承認ゲート6件と既存ローカル face-layer-runtime 9件を実行し、15/15成功、失敗0。GitHub直接チェックアウトではなく、現行コードを手元に再構成した限定検証である。GitHub最新版の npm run test:dev2-terrain-face 全件実行とは区別。
- 登録済み正式承認植生は0件。立体植生の実描画は未実装・未検証。ブラウザ実描画、PBRテクスチャ、2D→3D反映、統合公開は未完了。Actions起動なし。

## 2026-12-29 — DEV2 面別植生GLB登録・承認ゲート
- face-instance-gate.mjs（4b7ffbd1）を追加。台帳ID・approved・photorealApproved・active・placementReady・modelAvailability=verified・非candidate・安全なGLBパスで、面内配置候補の描画可否を判定。
- face-instance-gate.test.mjs（b858d654）に未登録、未承認・仮承認、不正パス、承認済みの4ケースを追加。package.json（5a151457）で test:dev2-terrain-face に統合。テスト実行は未実施。
- 個別ビューア（32308285）に実台帳参照と配置可否・拒否理由を表示。台帳現状8件、正式承認0件のため描画許可対象はなし。
- 実GLBの立体植生インスタンス描画・PBRテクスチャ・ブラウザ実描画は未実装または未検証。GitHub Actions・統合・公開は起動しない。

## 2026-12-29 — DEV2 面内植生UV入力検証・テスト統合
- face-uv-placement.mjs に regionUV 省略時の [0,0,1,1] デフォルトと不正範囲検証を追加（9c9044e7）。従来の未指定時 spread 例外を修正。
- face-uv-placement.test.mjs に省略・逆転範囲の回帰ケース追加（76542602）。6件の node:test ケースを定義。
- package.json の test:dev2-terrain-face に face-uv-placement.test.mjs を追加（87227710）。
- 本ターンではGitHub最新版のNode実行テストを行っていない。コンテナからGitHubへ直接接続できず、コード変更・テスト追加のみ確認。ブラウザ描画・PBR・植生GLB描画・Actions・統合公開は未実施。

## 2026-12-29 — DEV2 6面UV→立体配置候補座標
- dev2-objects に face-uv-placement.mjs を新規登録（cef751fd）。6面UV・可変寸法・面外オフセットからローカル3D座標を計算。faceInstancePreview は active の instanced_object だけを返し renderable=false を明示する。
- face-uv-placement.test.mjs に6面中央・端点・オフセット・不正値・非アクティブ除外の5テストを追加（1eda69aa）。実行は未実施。
- 個別ビューアの面別レイヤー検査に3D座標候補表示を追加（0e65a801）。これは立体植生メッシュの実描画ではない。未登録・未承認アセットは引き続き描画禁止。
- 次：実行テスト、登録済み立体植生GLBの品質審査とインスタンス描画接続、PBRテクスチャ生成と面別マッピング、ブラウザ実描画確認。Actions起動なし。

## 2026-12-29 — DEV2 面別レイヤー Node.js 実行確認
- 既存ローカル /mnt/data/dev2-terrain-check/face-layer-runtime.test.mjs を Node.js v22.16.0 で `node --test face-layer-runtime.test.mjs` 実行。9件成功、0件失敗、約150ms。
- 6面別UV、親子破壊、循環参照、面別状態分離、環境範囲等のデータ評価テスト。GitHub最新ソースの直接チェックアウトではなく、既存ローカルコピーの実行。
- ローカル /mnt/data/terrain_release/COMMON_TERRAIN_LAYERED_V1.glb は 2972 bytes で、GitHub現行 4004 bytes のものとは異なる旧ファイル。ローカル旧ファイルをGitHub現行の検証に流用しない。
- GitHub実GLBのバイナリ6面法線は別工程で直接検査済み。統合テスト `npm run test:dev2-terrain-face` とブラウザ描画確認は未完了。Actions起動なし。

## 2026-12-29 — DEV2 実GLB GitHub取得・バイナリ法線検証
- dev2-objects の COMMON_TERRAIN_LAYERED_V1.glb を GitHub connector で base64 取得し、glTFヘッダーと実ファイル長（4,004 bytes）一致を検証。
- 実GLBの6メッシュについて、頂点・三角形インデックスから外向き法線との内積を直接計算。top=16, front=4, right=4, back=4, left=4, bottom=16。6/6面合格。
- 本検証は GitHub 登録済みバイナリの静的検査。ブラウザ実描画・PBR品質・衝突・2D→3D連携の検証ではない。GitHub Actionsは起動していない。
- 次: npm run test:dev2-terrain-face のリポジトリ実行、実描画、レイヤー実装・登録・審査。旧DEV/STAGE/PROD/MAIN/OW変更なし。

## 2026-12-29 — DEV2 共通地形GLB・面別レイヤー回帰チェック
- dev2-objects の COMMON_TERRAIN_LAYERED_V1.glb を外向き6面UVメッシュに差し替え（3c992a44）。registry の候補参照・検証記録を更新（78bb67e4）。未承認・2D配置不可を維持。
- 3D個別ビューアの共通地形パス許可（b2141684）、候補閲覧フラグ有効化（a741e3b0）。公開サイトでの実描画は未確認。
- 面別レイヤーの9テストを GitHub のコードとテスト内容からローカル再構成して Node v22.16.0 で実行し、9件成功・0件失敗。これはローカル再構成版の確認であり、GitHubリポジトリを直接チェックアウトした公式テスト実行ではない。
- GLBバイナリと台帳・ビューアを検査する terrain-registry.test.mjs は未実行。GitHub Actionsは起動していない。
- 次工程：リポジトリ実体を取得して npm run test:dev2-terrain-face を実行、実GLBをブラウザで描画確認、面別PBR・植生・環境・衝突の実接続、2D保存→3D反映、審査後の統合・公開。

## 2026-12-29 — V4/R14顔回帰・実GLB評価の是正（未承認）
- 対象は dev2-objects のみ。共通マネキン原本、原画、旧DEV/STAGE/PROD/MAIN/OW、統合・公開ブランチは変更しない。
- 86c9a35: 旧ランドマークのみの合格を無効化し最終実GLBの髪あり単体再レンダリングを追加。748839b / b8d8520: 密な部位別ランドマーク境界・面積・曲率の近似評価を候補比較へ接続。c38ea5c / 6e4c5dd: 原画とレンダリングの画素エッジ診断を追加、候補同点時の補助指標へ接続。
- 今回: 原画ランドマーク・密な境界の再計算を候補ごとに繰り返さず再利用、形状安全補正後の実適用値を次候補の起点に使用、候補別region_scores/pixel_edgesを記録。比較画像は原画・実GLB単体（相似位置合わせのみ）・50%重ね合わせ・点誤差を明示分離。エッジ閾値同値の取りこぼしを修正。外観未検証時のsummary.scoreはnull、landmark_score/ boundary_proxy_scoreを別記しtarget_met=falseを維持。
- ローカル既存テスト24件＋追加2件、計26件成功。追加は同一画像とずらした画像のエッジ診断・非合成実レンダリングパネルの検査。これは合成画像を使用した単体テストであり、新しい実GLBの写実試験ではない。
- 既存実測92.819%はR12共通モデル起点の旧ランドマーク指標（real-fit-precision、最大5回×6候補）。顔全体/外観の95%合格として無効。正確なR14共通原本未回収。以前の配布GLBと比較画像の外観相違は未解決。今回のコードは実GLBで未検証。現在のPythonでMediaPipe未導入、再インストール・大規模回帰は実施せず。
- 次: (1) R14原本・数値スキーマを確認、実GLBの目/まぶた/唇/歯/顎の干渉と形状モーフ適用を監査 (2) 同じ原画と実GLBを再読込した単体画像で新指標の妥当性を少数候補から確認 (3) 実画素上で部位マスク/輪郭の確度を検証し、質感・生え際を別評価 (4) 最大5回×100候補の制限内、毎回実画像確認で回帰。95%は正面形状の目標であり外観全体や隠れた奥行きの保証ではない。正式承認は人手確認。新規ビューア不要。Actionsは明示許可まで手動起動しない。今回未起動。

## 2026-12-28 — 2D保存・景観描画接続（未検証）
- e6d9ccd7 / b83117e0: 明示的2D保存時に基準地形の景観パッケージを端末保存。編集標高差分は未反映。
- 1736d857 / 6c2da57d / f864ac27: 景観メッシュの描画ソース接続、区画原点補正、保存景観読込。暫定遠方クリップ8000m、景観は衝突対象外。単色暫定材質、隣接区画の描画・移動切替・遠景植生は未完成。
- scene.bundle.js 再生成、実描画、回帰試験、公開は未実施。Actions手動起動なし。

## 2026-12-28 — 景観LOD境界・生成パッケージ
- sector-scenery-stitch.mjs e804998d: 外周4m共有頂点、内部粗格子と扇状三角形による境界接続候補。
- sector-scenery-package.mjs f839d400: 中景20m・遠景40mの暫定内部間隔、区画参照マニフェストとメッシュ配列を生成する関数。GLB化・保存・ビューア接続・実行検証は未完了。Actions手動起動なし。

## 2026-12-28 — 景観メッシュ・間接破壊保護基盤
- sector-scenery.mjs 7f5f5b9c: 共通区画LOD参照マニフェスト、共有標高から簡略地形メッシュを生成。既定10セル間隔（40m）、描画専用。異なるLOD境界の縫合、GLB保存、建造物/植生遠景、ビューア接続は未実装。
- world-protection.mjs df9389b2: 物語保護対象から支持物への依存関係を推移的に保護。実配置の依存関係登録・物理イベント接続は未実装。
- コード登録のみ、テスト未実行、Actions手動起動なし。

## 2026-12-28 — 世界ランタイム基盤追加
- world-state.mjs da252f35: 耐久差分の保存復元、明示修復、直接破壊保護。ストレージアダプタのみ、実ゲーム未接続。
- sector-lod.mjs bf07264a: 中心・隣接・中景・遠景分類、遠景半径8は暫定。景観メッシュ生成未実装。
- world-effects.mjs 5d1e4e66: 状態範囲検査とLOD別描画パラメータ。シェーダー未接続。
- world-runtime.test.mjs 5383eb69: 時計・衝突・保存復元・保護・修復・LOD・エフェクトの回帰テスト追加。未実行。Actions手動起動なし。間接破壊保護、実配置ID、実機統合は残る。

## 2026-12-28 — 世界時計・物理状態の基盤実装
- `map-studio/world-clock.mjs` (a464df23): 60倍時計、暫定360日暦・季節・太陽位置・月齢・星回転の純粋関数。
- `map-studio/world-physics.mjs` (62af76fb): 重力定数、衝突エネルギー・運動量、耐久・破壊・明示修復・物語保護の純粋関数。
- 未実行・未接続。月位置・雲描画、物理エンジン、永続セーブ、間接破壊保護、LOD、実機検証は残る。暦と緯度は暫定。Actions手動起動なし。

## 2026-12-28 — V4 UV三角形の入力契約強化（未実行）
- `photo_uv_mapping_v4.py` はUVアンカー辞書型の検査順を修正し、三角形の頂点順序が異なっても重複登録を拒否（f8166c1c）。`test_photo_uv_mapping_v4.py` に不正コンテナと重複三角形の回帰ケースを追加（2cac3120）。
- この作業環境ではBlenderとMediaPipe FaceMeshが利用できず、実GLB生成・実画像レンダリング・顔UVレイキャストの実行検証は未実施。CIはユーザーの明示許可まで起動しない。旧環境/registry/公開は不変更。
- 次の優先は新規補助コード追加より、既存候補GLBと画像の実行検証、頬黒ずみの目視診断、顔UV較正の実証。

## 2026-12-28 — V4 UV投影コードの修正（未実行）
- `project_face_uv_v4.py`: Blenderの2D UVベクトルの加重和を明示的な `Vector((0,0))` 加算に変更（139ebe55）。`calibrate_photo_uv_v4.py`: 画像外ランドマークのレイキャストを拒否（979dfdf0）。
- 修正はGitHub `dev2-objects` へのコード反映のみ。実GLBへのUV投影、Blender実行、レンダリング、品質審査は未確認。Actions未起動、旧ブランチ・公開・registry変更なし。

## 2026-12-28 — V4 顔UV自動投影の追加（未実行・未承認）
- `project_face_uv_v4.py` (8a828525): `render_front_glb.py` の正面直交カメラと一致する画素位置から、実GLB `ContinuousBody` にレイキャストし、交差面のループUVを重心座標補間して顔UVアンカーを得る。既知の頂点ID手入力を必須としない。輪郭/隠面/口腔部位の投影誤差は未解決。
- `calibrate_photo_uv_v4.py` (485be451): 同一GLBの正面画像と参照写真をFaceMeshで解析し、実GLB投影UVと参照写真の顔ランドマークを接続。三角形トポロジーは明示入力を必須とし、目玉や輪郭の不確実な点は対象外。出力はapproved=falseで手動審査待ち。workflow静的事前検査登録 ef29c281。
- 写真ベイク/GLB最適化への接続は既存の任意 `--photo-mapping` を使用する。投影が自動でも見えない肌面のテクスチャ生成や左右・UV島の整合性まで保証しない。
- **Actionsは未起動。実GLB生成・画像確認・黒頬修正の合格判定は行っていない。** 旧ブランチ、registry、公開は不変更。

## 2026-12-28 — V4 写真UVベイク実生成経路接続（実行待ち）
- `optimize_reference_100.py` に任意 `--photo-mapping` を追加。指定時は参照画像を `make_textures.py --photo --photo-mapping` に渡し、生成した肌アルベドを実GLBに使用する。ベイクのcoverage報告とmask欠落・空のcoverageを拒否する。未指定時は既存手続き肌を使用。コミット e78ac9cd、f78d3c51。
- `photo_uv_bake_v4.py` は三角形の小数/文字列インデックスを暗黙変換せず拒否（c62dae95）。対応回帰テスト（49a055e3）。
- 残課題: 顔の頂点IDとUVアンカーの検証済み対応データの作成、写真の隠面処理、ベイク境界/色差、実GLB/レンダリング画像と頬黒ずみの目視審査。workflowの既存fitモードはUVマッピング未指定のため、写真ベイクは自動的には有効にならない。
- **CI未起動。コード反映のみで実GLB/正面画像/Pixel 8a性能/品質合格を確認したものではない。** 旧DEV/STAGE/PROD/MAIN/OW、registry、公開経路は不変更。

## 2026-12-28 — V4 実GLB品質ゲート追補（未実行）
- `candidate_evidence_v4.py` はGLB roundtrip `passed=true` を必須とし、顔ランドマーク誤差の非数・負数・NaN/Infを拒否（e6e11e6c）。回帰ケースを追加（ccb73b61）。
- `optimize_reference_100.py` は空のGLB/正面画像を評価しない（d90ea452）。
- GitHubコード反映のみ。**Actionsは未起動、CI/GLB再生成/レンダリングは未実行、写実承認なし**。旧ライン、公開、registryを変更しない。

## 2026-12-28 — V4 写真UV/GLB品質証跡の実装監査（未実行・未承認）
- 対象: `dev2-modules/characters/mannequin/v4/`。銀髪参照画像に依存しない汎用人体メッシュは維持し、写真側は別のランドマーク/UV対応処理とする。
- 写真UV: `photo_uv_mapping_v4.py`（MediaPipe顔点+事前較正済みUVアンカー）、`extract_uv_anchors_v4.py`（実GLBと既知の頂点IDからUV抽出）、`photo_uv_bake_v4.py`（明示三角形による転写、未被覆領域維持、重複・反転・異常入力の拒否）を追加。UVアンカーに対応する顔頂点番号と三角形は未自動同定、手動/検証済み対応が必要。
- 頬/髪: 髪あり/なし正面GLB画像の差分マスクを保存。肌UV・法線・PBR画像の構造監査 `audit_skin_glb_v4.py` を追加。黒い頬の視覚的解消は未確認。
- 証跡: `candidate_evidence_v4.py` と回帰テストを追加。実GLB、正面画像、髪なし画像、GLBラウンドトリップ、肌監査、ランドマーク、頬・髪診断の欠落/明示失敗を拒否する。正式承認フラグは常にfalse。
- 直近コミット: `ce896bdd`（証跡判定強化）、`06ad0546`（回帰テスト）、`ba808c4a`（workflow事前検査登録）。コードのGitHub反映のみ確認。**Actions起動なし、CI未実行、GLB再生成・レンダリング・品質合格・Pixel 8a検証なし**。旧ライン・公開・registryは変更しない。
- 次: 実際のGLB/画像の生成と監査、顔UVの頂点同定、参照画像の実画像審査、LOD/実機負荷測定。Actionsはユーザーの明示許可まで起動禁止。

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

## 2026-12-28 — 7種類×3LOD 実GLB仮配置済み独立3Dフィールド
- Run 52128432650から7候補の実GLB artifactを回収。7種類×near/mid/far=21 GLBを使用して初期配置済み独立プレビュー `dev2_preplaced_3d_field.zip` を会話添付で作成。
- `field.html` は7種類初期配置、2Dピン移動と3D座標同期、LOD切替、個別/一括撤去、再配置、座標JSON出力を実装。ローカルHTTPサーバーとThree.js CDNが必要。
- **未完了**: 既存ゲーム本体の2D保存/3D公開との統合、実ブラウザ/Pixel実機検証、品質合格。独立プレビューを本番統合済みと表現しない。正式承認0、ゲーム本体への正式配置0。
- 仮承認契約CI 52133287054、52133449929 completed/success。旧DEV/STAGE/PROD/MAIN/OW変更なし。

## 2026-12-28 — 仮承認GLBの独立2D/3Dプレビュー画面追加
- `dev2-modules/objects/map-tiles/temporary-approval/preview-studio.html` を追加（409afe52、import map修正04a07e77）。ブラウザでユーザー選択GLBを読み込み、2Dドラッグ配置、Three.js 3D表示、個別/一括撤去、JSON座標保存/復元、同名GLB差替え時の座標保持を実装。
- 正式registryや本番マップへの書込みは行わない。開発専用・品質未合格扱い。既存オブジェクト一覧・正式2D保存・既存3Dビューアへの統合は未完了。
- ブラウザ実行・CDN到達性・GitHub Pages公開・GLB実ファイル読み込みは未検証。198件の実在/全配置を主張しない。品質正式合格0のまま。
- 仮承認state契約テスト4ff4a9d8、CI workflow 5d2a9cefを追加済みだがCI完了未確認。

## 2026-12-28 — 未合格GLBの仮承認・可逆プレビュー方針（e1792239）
- ユーザー指示により正式品質合格前の開発用プレビューを許可。仮承認は正式品質承認とは独立し、削除・全撤去・GLB差替え・配置座標維持を可能とする。
- `dev2-modules/objects/map-tiles/temporary-approval/preview_registry.js` に隔離された仮承認状態管理を実装。品質フラグは常にfalse、正式registryへの書込みなし。未承認を正式公開に混入させない。
- **未完了**: 実GLBのホストURL確定、既存オブジェクト一覧/2D保存/3D描画との接続、実ブラウザ表示、CI検証。現段階では仮承認状態管理のみ実装。正式承認0、配置実績0、公開実績0。198件存在は未確認。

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

## 2026-12-28 DEV2 198写実化 引き継ぎ正本整理
- 実績・合格/未承認の定義・7カテゴリ並列・素材出典/回帰/配置制約・次工程・再開プロンプトを `docs/design/DEV2-198-EXECUTION-HANDOFF-20261228.md` に整理（commit `17cced6063595cf7fc91065468abd143f7ecaeaa`）。
- Run `52125985595` は7ジョブsuccess、画像証拠7 artifact取得済み。198 GLB全完成ではなく、正式承認/2D配置/公開は0。整理のみで新規GLB生成・品質承認はしていない。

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

## 2026-12-27 並列地形QA成功・数値診断の実測値（最新）
- Run `52081195712`：`terrain-qa` と `terrain-geometry-qa` の両job success。Artifact `17964541951`（18画像）と `17963809075`（数値JSON）生成。
- 数値JSONを実際に展開して確認：原本最低Zは低木 near/mid/far = -0.02519/-0.02555/-0.02473、ガードレール = -0.21427/-0.21462/-0.21427（GLB座標単位）。合成地形原点の地表Z=0.16に対する未補正差は低木約-0.185、ガードレール約-0.374。6地点では低木約-0.814〜-0.020、ガードレール約-1.003〜-0.210。
- **解釈上の注意**：これらは任意の合成高さ関数でGLBを無補正配置した際の差分であり、実際の2Dマップへのめり込みや不合格を確定する数値ではない。元GLBのピボット/地表基準と実2D地形配置規則の照合が必要。
- 正式承認0・2D配置0・3D反映0。低木4/5、ガードレール3/5、氷5/5凍結を維持。次は実地形の接地・接続・衝突画像とPixel 8a検証。未承認品を配置しない。

---

## 2026-12-27 地形QA Run成功・実画像確認（最新）
- Run `52080673718` は全ステップ `success`。Artifact `17964860288` をダウンロード・展開しPNG18枚+report.jsonを確認。低木とガードレールの近中遠各3視点をコンタクトシートで目視。
- 形式上のレンダリング成功。平面単体QAのため実地形・曲線・勾配・接続・衝突・Pixel 8a実機のゲートは未合格（未検証）。JSONも `approved=false`。正式承認0、2D配置0、3D反映0を維持。
- 詳細は `review-batches/20261227-redesign/TERRAIN-DEVICE-QA-GATE.md`。次工程は非破壊の元座標/実地形/接続QA、Pixel 8a計測。氷5/5は凍結。

---

## 2026-12-27 地形QA再確認・監査（進行中）
- Run `52080673718`: `terrain-qa` のBlender準備成功、18枚レンダリング工程 `in_progress`、Artifact 0件（照会時）。ログ取得はBlobNotFound 404。最終成功・画像品質は未確認。
- コード監査で元GLBの最低Zを0へ補正する平坦地形テストと判明。接地の真偽、勾配、曲線、接続、衝突、Pixel 8a実測の代替にはならない。詳細は `review-batches/20261227-redesign/TERRAIN-DEVICE-QA-GATE.md`。
- 低木4/5・ガードレール3/5は正式未承認、氷5/5最終不合格。正式承認0、2D配置0、ゲーム内3D反映0。旧原本と履歴を保持し、旧環境への変更なし。
- 次：Run完了→Artifact 18 PNG+JSON取得・目視→元座標接地/実地形/継手/衝突QA→Pixel 8a実機→承認可否。未承認品の配置・公開は禁止。

---

## 2026-12-27 引き継ぎチェックポイント：低木・ガードレール地形QA
- 最新修正コミット `64f4df7937580bf3ada5d22fa39694a7aae8a576`（`dev2-objects`）。`d0e9c793` 品質ゲート文書、`d172efeb` QA専用Blenderレンダラ、`6c3b3764` workflow追加、`034cbaa6` pushトリガ追加、`64f4df79` OpenImageDenoise非対応環境への修正。
- 初回GitHub Actions Run `52080444287` はfailed。ログの直接原因：`RuntimeError: Error: Build without OpenImageDenoiser`。GLB自体の不合格ではない。修正後Run `52080673718` は最終確認時点in_progress。後続担当は結果・ログ・artifactを最初に確認。
- 対象：`NATURE_OAK_THICKET_BRANCHING_V2` 4/5、`FIELD_GUARDRAIL_HEWN_MODULAR_V2` 3/5。最新6 GLBはKhronosエラー0警告0。正式承認・配置・3D反映なし。氷 `NATURE_ICE_FRACTURED_SOLID_V2` は5/5最終不合格で凍結。
- 重要：現QAは平坦なテスト地形上での18視点画像であり、実際の起伏・連結道路・Pixel 8a実測の代替ではない。レンダリング成功と写実合格を混同しない。旧原本・回帰履歴・2D正本を保護。
- 作業順：再Run確認→失敗ならログに沿って修正→artifact実画像の人手審査→実地形QA/端末性能→合格品だけ承認→2D配置保存→3D反映→統合・公開。各段階で設計書とチェックポイントを更新。

---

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


### 2026-12-27 中断復旧・成果物再照合
- Run 51968113849 queue success、artifact 17919143253。Run 51967931194 全5カテゴリ evidence success。
- Run 51966307013 は4樹木全件completed/failure。未承認artifact fir_tree_01=17920740292、island_tree_01=17920085027、didelta_spinosa=17919511091、fir_sapling=17918543884。全件未期限切れ。
- ガードレール Run 51967594558 success、artifact 17919387675。小物 Run 51967589040 success、artifact 17920035242。両方未期限切れ。
- メタデータ照合のみ。ZIP内実画像・GLB未審査。承認・配置・公開なし。原本、回帰回数、品質閾値、旧環境は変更しない。


### 2026-12-27 再回収写真素材・並列生成・実審査処理済み（公開なし）
- 基点 ec3e644c。既存素材のSHA照合から氷・植生・道路設備の3並列を実行し、9実GLB/12実レンダリング生成。各現物を目視審査し3カテゴリとも不合格。氷最終保留、低木とガードレール追加実行保留。未承認GLBを原本に上書きしない。
- 旧キューのice/shrub各2/5に今回の各1審査を別記録（合計下限3、欠落履歴を推測せず）。氷はユーザー指示の最終回帰として停止。ガードレール旧回数未確定、荒地既存台帳とチャット履歴の不一致も未解決。新規回帰前に履歴照合必須。旧5/5候補は変更なし。
- [詳細台帳](review-batches/20261227-photo-recovery/review-summary.json) と [審査画像](review-batches/20261227-photo-recovery/README.md) を参照。プロジェクトLibraryの未承認チェックポイントZIP SHA256 d4979b8b43cce11f41ce77df0a6468aa0b243bcd1cc4d4d0d8454a745fa8e644。
- 原本GLB86件・registry・2D正本の変更なし。合格0、2D配置0、3D正式反映0、統合公開なし。次工程は履歴突合・元の氷ZIP/由来確認・未合格設計の再検討（追加生成は残回数確定後のみ）、端末負荷検証。品質基準緩和禁止。

### 2026-12-27 新造形枠許可・ガードレール候補先行
- 旧ice/shrub上限到達の過去記録と台帳不一致を検出。旧ID全て固定。新IDのみ最大5回を明示許可。
- FIELD_GUARDRAIL_HEWN_MODULAR_V2 第2回: 実GLB3本と近中遠・4面・接続画像を確認、単体目視合格水準。未承認候補のみ共通マスタに追加（active=false, approved=false, viewerEnabled=true）。通常のオブジェクトグラフで候補専用解決、2D対象集合不変。実地形・撮影方式・ブラウザ・Pixel 8a未確認につき正式採用不可。既存26マスタ行、旧GLB86件、2D原本固定。氷/低木は別IDで審査を継続。

### 2026-12-27 別設計3カテゴリ審査完了
- ユーザー許可別枠: 5/5氷（最終不合格停止）、3/5低木（個別目視合格水準）、2/5ガードレール（個別目視合格水準）。実GLB30/画像95、構造/画像SHA・三角形予算検査全件通過、正式承認0、2D配置0。新2 IDのみ候補登録（active=false, approved=false, viewerEnabled=true）。旧26行・旧86 GLB固定、唯一の2D正本未変更。旧上限回数矛盾をリセットしない。氷は追加審査禁止。
- ガードレール先行 commit ff251e6d、統合 52077373443、公開検証 52077594716/52077467433 success。DEV2候補閲覧のみ、自動統合後も approved 0 / 2D placements 0。低木も同じ候補ルート。Khronos完全検証、実地形、端末実測、素材撮影方式未確定の正式品質ゲートは未合格。
- [全回審査証跡](review-batches/20261227-redesign/README.md)、[数値とSHA](review-batches/20261227-redesign/review-audit.json)。チェックポイントZIP SHA256 89ddad4bb53052bfcf79b005e2de84997e0fef01a680cbf4c93c2381d5437fe8。次は新2 IDの個別ビューア/実地形とPixel 8aの確認。氷の新設計5/5で停止。

## 2026-12-27 新設計候補のKhronos厳格検査と接線修正
- fa1f2ea1 の統合Run 52078262716 と全エンジンRun 52078262779 は、低木候補の candidate.json に validation がないため verify_artifacts.py で KeyError。実測し直すため Khronos glTF Validator 2.0.0-dev.3.10 を使用、旧候補の最終GLBを読み取り専用検査：氷は各LOD警告1、低木は2、ガードレールは3、エラー0。すべて MESH_PRIMITIVE_GENERATED_TANGENT_SPACE。検証コード/ゲートは変更しない。
- 氷5/5は上限のため新規生成せず、最終不合格のまま固定。低木第4回/ガードレール第3回は既存候補をBlender再読込みし接線を明示して新しいパスへGLB再出力。旧版全6 GLB・履歴は保持。埋込み画像バイト列・triangle数は全6一致。Khronosエラー0/警告0全6 LOD。実画像19枚再レンダリング/目視。最大旧新レンダリング平均画素差0.00182/255。低木の透明シルエット6枚再計測・樹冠占有率は前回と同一、合格基準不変。個別目視で合格水準、正式承認なし。
- 新2候補のみ最新GLBと実画像・検証結果の参照に切替。旧26行、原本86 GLB、旧候補6 GLB、2D正本は保護。承認0、正式配置0、端末/実地形ゲート未実施。ガードレールの公開候補ビューアはページ/LOD参照/未承認警告の表示を確認したが、クラウドChromeのWebGL自体が無効のため実画面のGLB描画は未確認。再統合/公開CIは別途確認。
- [Khronos検証証跡](review-batches/20261227-redesign/khronos-tangent-validation.json) と [候補審査一覧](review-batches/20261227-redesign/README.md)。

## 2026-12-27 DEV2 並列進行チェックポイント（Run 52083777301）
- 作業前監査：registry 28件、visualReview=pending 17件、LOD登録25件、approved 0件。CHECKPOINTとDETAIL-DESIGNを再読込みし、候補の5回回帰上限・原本保護を維持。
- LOD不足3件：原本ヘッダー検査Run 52082871913全件成功、近中遠GLB生成Run 52083598642全3ジョブ成功。生成物は審査用Artifactのみ。registryへの正式登録なし、承認なし。
- 写実証跡：コミット183271a5で4並列レンダリングラインを追加。Run 52083777301はterrain-a / terrain-b / vegetation / treesの4ジョブが実行中（本記録時点）。画像の存在・写実合否は未確定。CI成功を品質合格と扱わない。
- 次工程：各ジョブ終了後にArtifactのPNGとreport.jsonを照合し、実画像を1件ずつ目視判定する。回帰5/5候補は新規修正せず保護。合格判定前の2D配置・3D公開禁止。
- 並列契約：先行17件の実画像審査と追いつき3件のLOD審査は独立。開始前に最新registry / CI / CHECKPOINT / 詳細設計 / 個別履歴を読み、重複と依存を再評価する。

## 2026-12-27 世界マップチップ91種・先行作業との独立並列工程
- 世界定義：`dev2-modules/objects/map-tiles/world-tile-catalog.json` 91種（地表18、起伏14、植生12、水系16、道路12、境界14、装飾5）。全件 planned / approved=false / placementAllowed=false。世界200区画は設計値であり配置済みではない。
- 先行写実審査：修正後Run 52083957126 は本チェック時点で実行中。前Run 52083777301はOpenImageDenoiser不足で4ジョブ失敗し、コミット03f6a5ccで無効化済み。結果・実画像の個別判定は未確定。
- LOD不足3件：Run 52083598642で生成成功、審査Artifact3件あり。正式registry登録は未実施（25/28）。
- 新規独立ライン：`.github/workflows/dev2-world-tile-coverage.yml`（コミット5b1d904f）を追加。7カテゴリを独立並列監査し、91種と既存レシピ・候補の対応と未着手項目をArtifactに出す。監査は読み取り専用、品質合格・GLB制作・2D配置は行わない。
- 作業順：世界チップ定義→既存候補照合→不足素材の独立生成→写真PBR・GLB/LOD実画像目視→個別承認→2D正本配置保存→3D最適化・公開。既存17件の画像審査と新91種の分類を並列実施し、回帰上限5回・旧環境・原本保護。
- 工程報告：91/91定義、7/7監査ジョブ構成、28件既存候補、17件審査待ち、LOD登録25/28、正式承認0/28、2D正式配置0。ジョブ成功や計画定義を写実合格と混同しない。

## 2026-12-27 世界91種の制作キュー確定・先行並列進捗
- 世界91種監査Run 52084241728：地表・起伏・植生・水系・道路・境界・装飾の7/7ジョブ成功。これは分類検証成功であり実GLB生成・写実合格ではない。
- 91種とregistry 28件およびnature recipes 19件を候補ID/レシピキー単位で照合し、`dev2-modules/objects/map-tiles/world-tile-production-queue.json` を作成（commit fb51ac13）。25種は既存未承認候補と対応、66種は新規レシピ必要。0種が正式承認。照合は同義語の一部のみを明示的に対応させた保守的分類であり、候補と完成品の同一性を保証しない。
- 写実画像Run 52083957126：terrain-a / vegetation / treesの3ジョブ成功、Artifact取得可能。terrain-bは本記録時点で実行中。実画像の人手目視合否は未判定、承認なし。
- LOD不足3件Run 52083598642：3/3成功、正式登録は25/28のまま。回帰上限・原本・旧環境保護。
- 次工程は66種の独立カテゴリ別制作仕様・生成レシピ実装、先行17候補の実画像判定、LOD正式登録前検査を競合しない単位で並列化。同期ゲートは共通registry書換え、正式承認、2D正本保存、統合公開。

## 2026-12-27 世界チップ制作タスクの7並列化
- 91種の制作キュー（既存未承認候補に対応25種、新規レシピ必要66種）を入力に、`.github/workflows/dev2-world-tile-recipe-planning.yml` を追加（commit 159786e7）。
- 地表・起伏・植生・水系・道路・境界・装飾を独立7ジョブに分割。各タスクは候補照合、Blender形状設計/生成、商用許諾写真PBR、近中遠LOD、複数視点画像、人手品質判定を明示。成果物は計画ArtifactでありGLB本体ではない。
- 先行Run 52083957126の画像生成はterrain-a / vegetation / trees成功、terrain-bは直近照会時点で実行中。3ジョブのArtifactは取得可能、画像目視合否は未判定。LOD3件の生成Run 52083598642は成功、正式登録25/28。
- 91種の計画100%、制作タスクのCI結果は確認待ち、実GLB新規生成0件、正式承認0件、2D正式配置0件。共通registry・旧環境・既存原本・回帰履歴は変更なし。

## 2026-12-27 世界200区画トポロジー試案・独立並列
- 世界91種制作タスク7並列Run 52084565218を実行中（直近確認：transition/relief/water成功、残り進行中）。既存候補28件、制作キュー25種既存未承認/66種新規レシピ、正式承認0。
- 先行写実Run 52083957126はterrain-a / vegetation / trees成功、terrain-b進行中。成功3ジョブの画像Artifact取得可能。実画像目視は未判定。
- 世界設計の独立ラインとして `dev2-modules/objects/map-tiles/world-200-sector-plan.json` を作成（commit 73b32527）。20列×10行=200区画、480m×360m/区画。仮配置は中央本土44、海岸21、周辺島6、外海129。中央の不規則な輪郭を近似する**非正本・未承認の設計試案**で、以前の区画配分見積りとは異なるため、既存100区画や2D正本へ絶対に自動反映しない。地形実装・200区画への正式移行は同期ゲートで別途照合。
- 次工程：トポロジーと区画配分の整合・連続性確認、91種制作タスクArtifactの収集、17件の実画像目視、66種の実GLB生成設計を独立に進める。共通registry・2D保存・公開は同期ゲートまで停止。

## 2026-12-27 91種レシピ計画7ジョブ成功・世界200区画の4並列QA
- Run 52084565218：terrain/relief/vegetation/water/road/transition/detailの7ジョブすべてsuccess。91種のタスク計画Artifact生成成功。実GLBの新規生成や写実承認とは別。
- 200区画の非正本試案に対し `.github/workflows/dev2-world-sector-topology-qa.yml`（commit 7ce5da90）を追加。4並列で重複/欠落、海岸接続、島の隣接、配置安全性を監査し、不整合があればfail-closed。CI結果確認までは200区画を正式2Dへ同期しない。
- 写実画像Run 52083957126はterrain-a/vegetation/treesの3ジョブ成功、terrain-bは直近照会時点で進行中。17件の個別画像目視・承認は未完了。LOD登録25/28、補完3件生成成功。
- 既存候補28件、世界チップ91種（既存未承認候補に対応25種/新規レシピ必要66種）、正式承認0、正式配置0。同期ゲートは共通registry・2D保存・公開のみ。

## 2026-12-27 海岸線QA回帰修正・承認ゲート監査
- 世界200区画QA Run 52084718052：4ジョブ中3成功、coastline-connectivityのみ失敗。対象はEL-046/EL-086/EL-126/EL-146の4区画。非正本試案を修正（commit be4b8e98）、再計算上の海岸接続警告0件、内訳：本土46・海岸18・島6・海130。再実行Run 52084892223は本記録時点でqueued。既存2D正本には未反映。
- 唯一の導線を守るデータ契約CI `.github/workflows/dev2-object-approval-gate.yml`（commit 8a9c9e6e）を追加。registryの未承認候補にregistrationReady/activeRevisionが付かないこと、世界91種が全件approved=false/placementAllowed=false、200区画が非正本で配置0件であることを検証。実際の2Dエディタ/UI・保存APIの迂回防止までは未監査で、今後の必須工程。
- 91種の制作タスク7/7成功、既存28候補、17件実画像目視待ち、LOD登録25/28、正式承認0/28、2D正式配置0。先行写実画像Run 52083957126は前回照会時点で3/4ジョブ成功・残り実行中。未承認品は配置禁止、共通registry・2D保存・統合公開で同期。

## 2026-12-27 2Dコンパイラの未承認品迂回防止・実装
- 世界200区画QA再実行Run 52084892223は全4ジョブsuccess。非正本の設計試案のみで、2D正本には反映していない。
- 承認ゲートCI Run 52084914105 success。これはデータ整合性検査であり2D実装の完全な保証ではない。
- `dev2-modules/objects/map-studio/compile.mjs` へ直接渡されたregistry型マップチップ/アセンブリについて、approved=false、status=candidate、placementAllowed=falseのいずれかなら拒否するfail-closed条件を追加（commit dfd557cb）。`placement-compile.test.mjs` に直接迂回ケースを追加（commit 0bd8fdbc）。既存UIの `mapPreviewObjects` 品質ゲートと二重化した。既存のメタデータを持たない古いコンパイラ入力への全面適用は未実施。
- 回帰テストのCI結果は本記録時点で未確定。Run 52085284423（統合）/52085284424（マッププレビューバンドル）などが進行中。成功確認まで正式同期禁止。
- 91種の制作タスク7/7成功、世界200区画QA4/4成功、既存候補28、LOD登録25/28、写実品質承認0/28、2D正式配置0。次は実画像の目視判定、66種の新規GLB生成実装、2D保存APIの承認迂回監査。

## 2026-12-27 世界直下の六大陸・個性の設計確定
- `map-studio/world-hierarchy.json` を確認：world `silver-reign-world` の直下に `erindor`, `zepharis`, `lagnas`, `nordia`, `orvana`, `aster` の6大陸が既存登録済み。既存IDと所属国家は保持。
- `map-studio/continent-profiles.json`（commit 951581fe）を追加。エリンドル=多国家外交と温帯山岳街道、ゼファリス=乾燥峡谷と隊商水利、ラグナス=火山鉱山と工業、ノルディア=氷河と冬季補給、オルヴァーナ=巨木湿原と魔力水脈、アステル=白石高地と古代遺跡。気候・地形・文化建築・戦略・バイオームを差別化。
- `world-200-sector-plan.json` は世界全体ではなく**エリンドル大陸のみの非正本試案**。他5大陸に自動適用しない。世界→大陸→周辺→エリアの導線を維持し、既存階層/国家/2D正本を変更しない。
- `.github/workflows/dev2-continent-hierarchy-qa.yml`（commit ac338f8d）で6大陸の親子関係・独立個性・エリンドル限定200区画・未承認配置禁止を検査。CI結果は実行後確認が必要。
- 大陸設定は設計のみ。実GLB制作・個別写実承認・オブジェクト一覧→2D保存→3D公開の唯一の導線を変更しない。

## 2026-12-27 第一フェーズ確定：世界・六大陸・自然環境（ステージ制作除外）
- ユーザー指示により「世界→6大陸→周辺→エリア」「各大陸の個性」「共通91種マップチップの計画・生成・写実承認・2D保存・3D反映・Pixel 8a QA」までを第一フェーズとする。城/町/ダンジョン内部・クエスト・イベント・人物制作などのステージコンテンツは第二フェーズ以降。
- `dev2-modules/objects/map-tiles/phase1-world-nature-plan.json`（commit 8a2d9843）に6大陸の優先チップ割当、91種全件の既存候補照合、7並列制作レーン、5ゲート、完了条件を定義。既存未承認候補に対応25種、新規レシピ必要66種、承認0。地形割当は暫定の制作優先度であり大陸間に同じ素材を再利用可。
- `.github/workflows/dev2-phase1-world-nature-qa.yml`（commit e02b530c）で7カテゴリを並列検証。成功してもGLB制作・品質承認・2D配置完了ではない。
- 完了ゲート：P1-01世界/大陸定義、P1-02チップ計画、P1-03商用可PBR実GLB/LOD、P1-04個別実画像目視とオブジェクト一覧承認、P1-05承認品のみ2D保存→3D反映・端末性能検証。P1-03〜05未完了。
- 旧環境・既存原本・回帰5回履歴を保護。世界200区画はエリンドル限定の非正本試案。他大陸の区画数や正式2D配置は未決定。

## 2026-12-27 第一フェーズ制作タスク具体化
- 第一フェーズ7並列計画QA Run 52085860214 success。大陸階層QA Run 52085615664 success、統合Run 52085842882 success、承認データ契約Run 52085843075 success。
- `dev2-modules/objects/map-tiles/phase1-glb-production-backlog.json`（commit 831ce36b）を追加。既存レシピに対応しない66種をID別の制作タスクへ分解（地表7、起伏12、植生7、水11、道路10、境界14、装飾5）。全件新規候補ID、生成器種別、商用ライセンスの出典、近中遠LOD、実画像の目視品質審査、Pixel 8a性能、回帰5回上限を必須化。
- 本タスクは制作仕様の定義であり、素材ライセンス確認・Blender実GLB生成・品質承認は未実施。sourceLicenseVerified=false / approved=false / placementAllowed=false を維持。7独立レーンは原本と履歴を保護し、共通registry/2D保存の段階のみ同期する。

## 2026-12-27 第一フェーズ66件GLB生成前の独立7レーン監査
- 最新CI：Phase1計画Run 52085860214 success、世界6大陸Run 52085615664 success、統合Run 52085842882 success、承認ゲートRun 52085843075 success。後続Run 52086033731/33724/33773/33738/33726は照会時in_progress。
- `.github/workflows/dev2-phase1-glb-readiness.yml`（commit d87347ed）を追加。66件を地表/起伏/植生/水系/道路/境界/装飾の7並列レーンで監査し、候補ID重複、登録済みID衝突、近中遠LOD必須、回帰5回上限、未承認配置禁止、商用ライセンス未確認状態を検証。各レーンの制作阻害要因をartifactとして出力。
- 本監査はGLBを生成せず、未確認ライセンスを確認済みと偽装しない。既存19レシピと25対応チップは品質承認済みではなく、66件は商用利用可能な写真PBR原本・形状別レシピが整うまで制作未着手。CI成功は制作可能性・品質合格の証明ではない。

## 2026-12-27 第一フェーズ自然環境向け素材探索の並列化
- `.github/workflows/dev2-world-source-discovery.yml`（commit 130ef97e）を24カテゴリのCC0公式カタログ探索に変更。旧の城・家などステージ素材カテゴリを探索マトリクスから外し、gravel/moss/ice/lava/cobblestone/dune/river/waterfall/wetland/cliff/stone等を追加。24独立ジョブがPoly Haven公式APIのモデル/テクスチャ候補を収集しartifact化する。自動承認・レジストリ更新・2D配置なし。
- GLB source readiness Run 52086119041 は最新照会時in_progress。REG04/REG05/REG07・統合・承認ゲートの直近Run 52086033773/738/724/731/726はsuccess。
- 次ゲート：素材探索CI成功確認→候補ごとの実ファイル・ライセンス・PBRマップ確認→形状生成レシピ作成→近中遠GLB生成→実画像目視審査。探索で得た名前だけでは写真PBR原本の確認完了としない。

## 2026-12-27 第一フェーズ66件の公式CC0候補自動照合
- 完了確認：24カテゴリPoly Haven公式カタログ探索Run 52086200311 success、66件7レーン準備監査Run 52086119041 success、統合Run 52086033731 success、承認契約Run 52086033726 success。実画像エビデンスRun 52083957126 successはレンダリング工程であり品質合格ではない。
- `.github/workflows/dev2-phase1-source-match.yml`（commit 9dc0bb8e）を追加。66タスクを7並列でPoly Haven公式APIのモデル/テクスチャカタログへ照合し、各候補の公式アセットURL・一致スコア・出典をレーン別artifact化。名前による候補照合は誤一致があり得るため、実ダウンロード・個別商用ライセンス確認・形状適合・PBRマップ検証・実GLB生成・実画像目視承認は未実施として明示する。
- 今後の実制作：各タスクの候補artifactから素材を個別検査し、確認済みの素材だけを形状別Blender生成器へ渡す。既存レジストリや2D配置正本への未承認書き込みは禁止。

## 2026-12-27 第一フェーズCC0候補の実ファイルメタデータ照合
- 公式CC0素材66件の7並列照合Run 52086340839 success。24カテゴリ探索Run 52086200311 success。素材一致は候補検索の成功であり、実素材採用/GLB生成/品質承認ではない。
- `.github/workflows/dev2-phase1-source-file-audit.yml`（commit dbe96a79）を追加。各タスクの公式候補最大2件についてPoly Haven公式`/files/{assetId}`から実際の提供ファイル形式とPBR/3Dの存在を照合し、7レーンartifactへ記録。未取得やAPI失敗も候補別に記録。個別ライセンス解釈、実ファイル取得、Blender生成、品質承認は引き続き別ゲート。
- 旧DEV/PROD/MAIN、registry承認状態、2D配置正本は変更しない。

## 2026-12-27 第一フェーズBlender GLB幾何試作バッチ
- 素材候補66件照合Run 52086340839 success。実ファイルメタデータ監査Run 52086448213は照会時in_progress。
- `dev2-modules/objects/map-tiles/build_phase1_geometry_prototypes.py`（commit 9f4ed9ad）と`.github/workflows/dev2-phase1-geometry-prototypes.yml`（commit 33104817）を追加。66件について7独立レーン×各近中遠LODのGLB幾何試作をGitHub Actions artifactへ出力する。GLBヘッダ/サイズ/3LOD検査、Blender存在確認後の不足時のみ導入、レジストリ/2D正本の非変更を徹底。
- **重要**：現段階の試作形状は簡易共通メッシュであり、特に樹木・水系・道路設備等の完成形状ではない。写真PBR/素材ライセンス/写実合格を一切主張しない。正式候補IDへは登録せず、quality candidateと混同しない。工程P1-03（本番GLB制作）は未完了のまま。

## 2026-12-27 第一フェーズGLB試作実行・メッシュ検査強化
- 公式CC0ファイルメタデータ監査Run 52086448213 success。
- Blender試作Run 52086561293 は7レーンすべて起動し、照会時はBlenderの存在確認/導入工程でin_progress。生成成功やGLB artifactの完成はまだ未確認。
- `.github/workflows/dev2-phase1-geometry-prototypes.yml`（commit 48be67ed）にGLBヘッダだけでなくJSON chunk、meshes/accessors/nodes/scenes、POSITION、indicesの検査を追加。新Run 52086641767 queued。生成が成功しても簡易形状試作であり写真PBR・写実合格・正式候補承認ではない。
- REG04/REG05/REG07直近Run 52086543221/210/151はsuccess。統合Run 52086543187と承認契約Run 52086543208は照会時in_progress。旧ラインは未変更。

## 2026-12-27 Blender試作CI全7ジョブ失敗の原因・再構成
- 失敗Run 52086561293 および 52086641767。全7レーンが`Reuse installed Blender or install missing dependency`で失敗し、GLB生成Pythonへ到達していない。
- 実ログ：`apt-get install blender`の依存パッケージ（libsndfile1、libcaca0、libboost-locale、libgphoto2、gstreamer等）取得でUbuntu mirror 404 Not Found、exit 100。根本原因はrunnerの古いapt索引/更新された配布パッケージの不整合。
- 修正commit 9291a861：Blender既存なら再利用。未導入の場合はapt installを360秒上限で試行し、失敗時のみapt updateを120秒上限で実行、再installを420秒上限で再試行。無制限update/再インストールは禁止。品質・承認ゲート・レジストリは変更しない。
- 再実行の成功は次Runで要確認。成功した場合も幾何試作品の生成成功であり写実合格ではない。

## 2026-12-27 並列試作継続・承認ゲートのfail-closed強化
- 修正版Blender 7レーンRun 52086896711：全7ジョブin_progress、いずれもBlender環境準備段階。apt 404の再試行結果/GLB生成成否は未確定。独立レーンは待ち合わせず継続。
- `object-graph.mjs`（commit 73c19918）でmap_tile/map_assemblyの2Dプレビュー解決に`approved===true`を必須化。承認値未定義を許可しない。
- `map-studio/compile.mjs`（commit 5c179044）で直接コンパイラ経由でもregistry形状のmap_tile/map_assemblyは`approved!==true`を拒否。旧legacy fixture（categoryIdなし）の互換性は維持。回帰CIはRun 52087001559/52087001585等がqueued/in_progressで結果待ち。
- 未承認候補の正式配置、旧DEV/PROD/MAIN変更、品質基準の緩和はなし。

## 2026-12-27 並列障害解析・復旧（NumPy・回帰テスト）
- Blender Run 52086896711：全7レーン失敗。apt 404は解消しBlender 4.0.2起動成功。実ログで`io_scene_gltf2`の`import numpy`が`ModuleNotFoundError`となりGLB exportに到達せず。commit 709b5774：Blender Python内でNumPy importを事前検査し、欠落時のみapt update+python3-numpy導入、再検査。新Run 52087138715 queued。
- Object graph audit Run 52087001585：既存testが`row.status==='candidate'||row.approved===false`という旧コードの文字列一致を要求し失敗。実際のfail-closed承認条件を緩和せず、commit b1a6ffa6で候補除外・approved false除外・map_tile/map_assembly approved true必須を別々に検証するよう修正。新Run 52087155345 queued。
- 並列でREG04/05/07 Run 52087012571/560/593 success、map preview bundle Run 52087012614 success。isolated integration Run 52087012692 in_progress。未承認配置なし、写実審査0件。

## 2026-12-27 Blender試作バッチ復旧と承認未定義回帰
- 失敗Run 52086896711の全7レーン原因はBlender 4.0.2 glTF exporterの`ModuleNotFoundError: No module named 'numpy'`。現行workflowにBlender内NumPy確認と不足時のみpython3-numpy導入が反映済み。
- 修正版Run 52087138715：照会時road/terrain/vegetationの3レーンsuccess、detail/water/relief/transitionはin_progress。全66件×3LODの完了はまだ未確定。
- オブジェクトグラフRun 52087155345、統合Run 52087155313、REG04/05/07 Run 52087155382/339/348、並列資産回帰Run 52087155371はsuccess。
- `dev2-modules/objects/map-studio/placement-compile.test.mjs`（commit 4e1fd3f4）に`approved`が未定義でもmapPreviewObjectsと直接compilePlacements双方で拒否する回帰テストを追加。テスト追加後のCI結果は未確認。
- 幾何GLB試作は正式な写実候補ではない。正式承認0件、2D配置/3D公開未実施を維持。

## 2026-12-27 第一フェーズ66種×3LOD試作完走・独立成果物監査
- Blender試作Run 52087138715：terrain/relief/vegetation/water/road/transition/detailの全7レーンsuccess。GitHub artifactも7件存在を確認。66タスクの3LOD GLB試作バッチは完走したが、写実モデル・正式レジストリ承認・2D配置・3D公開は未完了。
- `.github/workflows/dev2-phase1-prototype-artifact-qa.yml`（commit fc1a6173）を追加。成功Runのimmutable artifactを7レーン並列で再取得し、66候補IDとの完全一致、3LODのGLB実体・JSON構造・頂点数 near>mid>far、承認/配置/写実falseを独立再検証する。新監査Run結果は未確認。
- Object graph audit 52087155345、isolated integration 52087155313、parallel regression 52087155371、REG04/05/07 52087290279/318/307はsuccess。承認未定義回帰テストcommit 4e1fd3f4後の独立CI結果は要追跡。
- 本番制作はカテゴリ別専用メッシュ・検証済みCC0写真PBR・複数方向の実レンダリング・人手承認・Pixel 8a負荷監査が必要。試作メッシュの写実合格への格上げは禁止。

## 2026-12-27 198 GLB独立監査成功・66件レンダリング証跡並列化
- 独立GLB artifact監査Run 52087403466は7/7 success。元のBlender生成Run 52087138715も7/7 success、66種×near/mid/farの198 GLB幾何試作品を確認。写真PBR・写実合格とは別物。
- `dev2-modules/objects/map-tiles/render_phase1_prototypes.py`（commit d5ec7a9f）を追加。各候補のnear GLBをBlenderで読み込み、灰色の幾何検証用PNGを生成。正式レジストリ/2D/3Dには一切反映しない。
- `.github/workflows/dev2-phase1-geometry-render-evidence.yml`（commit 477709be）を追加。元の生成Run 52087138715の7 artifactを7独立レーンで再取得し、66件のPNG/evidence.jsonと候補ID整合性を検査。新Run 52087527403 queued、成功未確認。レンダリング画像は幾何検証専用で写真PBR/写実審査証拠には流用不可。
- 承認0件、2D正式配置0件、P1-03本番写実GLB制作は未完了。各レーン独立実行を維持。

## 2026-12-27 幾何レンダリング初回失敗・Blender World初期化修正
- 66件近景GLB画像生成Run 52087527403：7レーンの多くが`render_phase1_prototypes.py`の`scene.world.color`で`AttributeError: 'NoneType' object has no attribute 'color'`。空factory reset後はworldが存在しないことが原因。
- commit 114c17f2で`bpy.data.worlds.new('Phase1GeometryEvidenceWorld')`を作成してから色設定。修正版Run 52087686190 queued。レンダリング画像の生成成功は未確認。
- 198 GLB独立検証Run 52087403466 success。直近isolated integration Run 52087503107、approval contract Run 52087503099、REG04/05/07 Run 52087503140/143/115はsuccess。
- 画像は灰色の幾何形状試作専用であり、写真PBRや写実品質の承認には使わない。正式承認0件、2D配置0件。

## 2026-12-27 Blender headlessレンダリング依存EGL修正
- 修正版Run 52087686190はfailure。terrainログで`Couldn't open libEGL.so.1`、Blender abort exit 134を確認。先行のworld初期化エラーとは独立したUbuntu headless実行環境のEGL欠落。
- commit 763c9d9f：`dev2-phase1-geometry-render-evidence.yml`で`ldconfig`によりlibEGL存在を確認し、欠落時のみ`libegl1 libgl1 libopengl0`をapt導入、再確認。新Run 52087902293 queued。成功未確認。
- 198 GLB生成/独立構造検証はsuccess、正式写実合格・2D配置・公開は未実施。実画像生成の問題を正式品質承認とは混同しない。

## 2026-12-27 EGL修正後の幾何プレビュー生成
- Run 52087902293：road/terrain/vegetation/detail/water/reliefの6レーンsuccess、transitionのみin_progress（最終照会時）。PNG artifactの出力を確認。全7完了は未確認。
- 前回の`libEGL.so.1`不足はcommit 763c9d9fで修正。GLB読み込み→Blenderレンダリング→PNG証跡出力が複数レーンで成功。
- 次段階は既存`unified/engine/nature/build_nature_blender.py`のCC0写真PBR（color/normal/roughness）を活用し、形状試作と分離した写実専用候補を生成すること。現試作PNGは写実審査の合格証拠ではない。

## 2026-12-27 66件幾何画像7/7完走・写真PBR実ファイル回収バッチ開始
- Run 52087902293：66候補near GLBのPNG画像生成、7/7レーンsuccess、7件の画像artifact存在を確認。これらは灰色の形状確認用であり写実承認不可。
- commit b60357b1：`.github/workflows/dev2-phase1-pbr-source-download.yml`追加。7レーンでPoly Haven公式CC0 texture catalog/files APIを照会、カテゴリ別に実際のBase Color/Normal/Roughness 1k/2kファイルをダウンロードし、SHA256・公式URL・サイズ・候補IDをartifactに記録。候補マッチは暫定で個別素材ライセンス/適合性は人手確認待ち。各レーン1素材の試行であり66件の本番素材確保を意味しない。
- 新PBR素材回収Run 52088234487 queued。取得成功・素材品質・本番GLBへの埋込は未確認。registry/2D/3Dの変更なし、approved/placementAllowedはfalse。

## 2026-12-27 66候補の画像出力成功・CC0写真PBR実ファイル取得
- 幾何レンダリングRun 52087902293は7/7 success、66件のunapproved PNG evidenceを7 artifactとして保存。形状試作であり写実合格ではない。
- 既存のDEV2 phase one CC0 PBR source acquisition Run 52088234487は7/7 success、7レーン分の写真PBRソースartifact（約1.5〜3.2MB/レーン）を保存。素材の取得とGLBへの埋め込みは別工程。
- commit 69126597で`download_phase1_cc0_pbr.py`を追加。Poly Haven公式APIから候補テクスチャの実画像を取得し、SHA256・元URL・ライセンス参照・未承認フラグをmanifestに記録する独立試行。commit 6820c541で7並列workflow`dev2-phase1-pbr-source-trials.yml`を追加、Run 52088343748 queued/in_progress（結果未確認）。
- 取得したCC0写真PBRはまだ新規66 GLBに適用されていない。正式承認0件、2D正式配置0件。レジストリ、旧環境は変更しない。

## 2026-12-27 PBRテクスチャ付きGLB実生成バッチ
- CC0 PBR source trial downloads Run 52088343748は7/7 success。形状プレビューRun 52087902293も7/7 success。
- commit e8c2828d：`build_phase1_pbr_trials.py`を新設。実取得したDiffuse/Rough/NormalのSHA256を再検証し、Blenderマテリアルへ接続、GLBにテクスチャ埋め込み、66候補×3LODを独立出力する。UV欠落時は暫定UVを付与。
- commit eb1fc4a1：`dev2-phase1-pbr-glb-trials.yml`を7カテゴリ並列化。198 GLBの構造とmaterials/textures/imagesの存在を検査、未承認artifactとして保存。Run 52088514872 in_progress、生成成功未確認。
- このバッチはgeneric geometryへのPBR試行であり、カテゴリ固有の写実造形・多角度実画像審査・Pixel 8a性能評価を満たさない。registry変更、品質自動承認、2D配置は実施しない。

## 2026-12-27 198 PBR埋込GLB生成成功・66 PBR実画像審査準備
- PBR textured GLB trials Run 52088514872は7/7 success。66候補×3LOD=198 GLBを実PBRテクスチャ埋込で出力し、GLB JSONにmaterials/textures/imagesを検証済み。未承認generic geometryであり写実合格ではない。
- commit 6c874a71：`render_phase1_pbr_trials.py`を新設。埋込PBRを維持したnear GLBを読み込み、各候補512×384 PNGを生成し、material textureノードを検証。registry非変更。
- commit 736095ca：`dev2-phase1-pbr-visual-evidence.yml`を新設。7独立レーンで66件の実PBR描画、候補ID照合、未承認証跡をartifactに出力。Run 52089255598 queued、成功未確認。
- 進捗：P1-01/02定義完了、P1-03写実的カテゴリ専用造形未完了、P1-04実画像人手審査未完了、P1-05正式2D保存→3D公開未完了。旧環境保護、5回回帰上限、品質基準を維持。

## 2026-12-27 PBR画像生成と候補別証跡監査
- Run 52089255598：PBR埋込near GLBの実レンダリングはroad/terrain/detail/water成功、relief/vegetation/transition実行中（確認時）。最終7/7は未確認。
- commit 12555919：`dev2-phase1-pbr-image-audit.yml`新設。7独立ジョブでRun 52089255598のPNG artifactを取得し、66候補ID、PNG署名・寸法・データチャンク・未承認状態を検証、候補別の人手写実審査待ちリストを生成。Run 52089440398 queued。PNG整合性は写実合格の代替ではない。
- P1-03の本番写実GLB、P1-04人手品質審査、P1-05正式配置/公開は未完了。198 PBR試作GLBは未承認。

## 2026-12-27 PBR画像監査の並列依存競合修正
- Run 52089255598：road/transition/relief/terrain/detail/waterの6/7実PBR画像レンダリング成功、vegetation実行中（最終照会時）。
- 監査Run 52089440398：6/7 success、vegetationのみ`actions/download-artifact@v4`で失敗。原因は上流vegetationレンダリングが未完了でartifactが存在しない時点で下流監査を開始した競合。品質不合格ではない。
- commit 680b550f：監査workflowにレーン別の上流artifact存在確認と最大15分の待機を追加。7レーンは互いに独立し、準備完了したレーンのみ検証へ進む。再実行結果は未確認。
- 未承認・未配置・旧環境保護を継続。

## 2026-12-27 PBR実画像・証跡完了と形状意味監査
- Run 52090100355：7/7 success、66候補のPBR付きnear GLBを実画像にレンダリングし全7artifact確認。旧Run 52089255598はvegetationで停滞したが、成功済み新Runを正本として扱い待機不要。
- Run 52090834926：7/7 success、66候補のPNG署名・寸法・候補ID対応・未承認状態の監査を完了、7artifact確認。
- commit ca712565：`audit_phase1_pbr_geometry.py`を新設。198 GLBの3LOD構造を読み込み、頂点/三角形/メッシュ/テクスチャ数を候補別集計。surface-only試作の意味的な写実不足をカテゴリ別に明示し、正式合格とはしない。
- commit 2f73eecb：7独立ジョブの`dev2-phase1-pbr-semantic-geometry-audit.yml`を新設、Run 52091070652 queued。未成功の監査結果は完了扱いしない。
- 残り：カテゴリ固有の立体造形、実レンダリング画像の人手審査、個別候補承認、正本2D保存と3D公開。旧環境・承認ゲート・最大5回履歴を保護。

## 2026-12-27 形状監査成功・立体造形3並列試作開始
- Run 52091070652：7/7 success。66候補×3LODの198 PBR GLB構造・カテゴリ別意味形状不足を監査した。写実合格とは判定していない。
- commit 2c97f2ab：`build_phase1_semantic_trials.py`新設。既存PBR埋込GLBを元にvegetationは茎＋葉の立体メッシュ、roadは道路両側の支柱・ガードレール、waterは流れ方向の立体フォームをLOD密度別に追加。あくまで形状改善の試作で、葉・水・ガードレールの写実完成や物理・アニメーション実装を意味しない。
- commit 7751d387：`dev2-phase1-semantic-geometry-trials.yml`を新設。vegetation/road/waterの3独立Blenderジョブ、候補ごとnear/mid/farを実GLB出力・検証・artifact保存。Run 52091252300 in_progress、成功未確認。
- 依存は各レーン内のみ。品質審査・正式承認・2D配置は未実施。旧ブランチとregistryを変更せず、回帰履歴を保護。

## 2026-12-27 3カテゴリ造形成功→7カテゴリ並列化
- Run 52091252300：vegetation/road/water 3/3 success。PBR試作を元に近中遠LOD別の茎葉・ガードレール・流れ方向の立体形状を出力。試作につき正式写実承認ではない。
- commit 0cc204e0：terrainには土石の微細メッシュ、reliefには岩塊、transitionには境界石、detailには独立立体小物を追加する試作生成ロジックを実装。
- commit 8719c284：Blender生成CIを3→7独立レーンに拡大。Run 52091517492 queued、完了結果は未確認。66候補×3LODの専門形状試作を目標とする。
- 本番品質要件（カテゴリ別正確な形状、PBR適合、継ぎ目、LOD、Pixel 8a性能、人手実画像審査）は引き続き未合格。承認0、正式2D/3D配置0。既存28候補や旧DEV等は変更しない。

## 2026-12-27 7カテゴリ専用GLB実画像の独立並列審査証跡
- Run 52091528733：7カテゴリ専用形状GLB生成は7ジョブ実行中（最終確認時）。Run 52091517492は旧3カテゴリ実行中。完了/成功は未確認。
- commit bb603304：実PBR画像レンダラーが専用形状manifest（sourceAssetId未指定）を受け入れるよう修正。
- commit ddc96525：`dev2-phase1-specialized-visual-evidence.yml`新設。7レーンがそれぞれ上流専用GLB artifactの存在を待機してからnear LODの実画像を生成・候補ID/未承認を検証する。Run 52091662386 queued。これにより遅いカテゴリが他レーンを阻害しない。
- 注意：生成した画像の人手写実審査、専用形状の品質合格、オブジェクト一覧での正式承認、2D保存/3D反映は未完了。自動承認・回帰上限のリセットはしない。

## 2026-12-27 専用立体形状7/7生成成功・実画像監査7並列化
- Run 52091528733：terrain/relief/vegetation/water/road/transition/detail 7/7 success。66候補×3LODの専用形状GLB試作を出力。造形は簡易プロトタイプであり写実合格ではない。
- Run 52091662386：専用形状GLB nearの実画像生成、7ジョブin_progress（最終確認時）。
- commit ced4723c：`dev2-phase1-specialized-image-audit.yml`追加。上流カテゴリ別artifactを独立待機し、66候補のPNGヘッダ・寸法・ID対応・未承認状態を7並列監査。Run 52091803520 queued。画像の視覚品質審査の代替ではない。
- 既存28候補・旧DEV系・正本2D・承認情報を変更しない。写実品質の人手承認0、配置0。

## 2026-12-27 実画像目視レビュー：植生7件不合格と形状修正
- Run 52091662386：専用形状near実画像生成7/7 success。Run 52091803520：画像整合性監査7/7 success。いずれも写実合格の根拠にはならない。
- GitHub artifact 17969495039（vegetation）を取得し、P1_DEAD_TREE_V1 / P1_FALLEN_LEAVES_V1 / P1_FALLEN_TREE_V1 / P1_FERN_V1 / P1_MOSS_V1 / P1_REED_V1 / P1_STUMP_V1 の実PNG全7枚を目視比較。全7件、樹木状の共通シルエットで対象物と形状が異なるため写実不合格。これは候補ID別の実画像審査結果であり、自動承認は一切しない。既存registryの回帰履歴は変更しない。
- commit f73d94fa：植生7種を独立形状に分離。切り株は短い幹、倒木は横倒し幹と枝、枯れ木は枝のある枯幹、落ち葉は薄片、苔は低い塊、シダは葉付き細茎、葦は直立細茎。あくまで不合格原因に対する改善試作であり、新規レンダリングの合格は未確認。
- Run 52092141436 queued：7レーン再生成。旧画像成果物の成功は修正版の成功を意味しない。修正版の実画像再審査が必要。

## 2026-12-27 植生7候補の種類別形状修正版を再レンダリング
- Run 52092141436：7/7 success、植生7種別の新GLBを含む198 LOD生成成功。ただし品質未承認。
- commit b7d15f1d：専用造形レンダリングの参照元を新GLB Run 52092141436に更新。Run 52092466276 queued、7並列でnear実PNG再生成。
- commit 71d7860e：PNG監査をRun 52092466276へ追従し、7レーンが独立して上流画像を待機・検証する。成功未確認。
- 人手審査で旧植生7件は形状不一致不合格。新形状の人手再審査は未実施。既存registry・正本2D・承認情報は変更しない。

## 2026-12-27 植生修正版実画像7件の目視審査（第二回）
- Run 52092466276：7/7 success。Run 52092494440：画像整合性監査7/7 success。
- artifact 17969316707の植生7候補のnear PNGを実際に取得して全件目視審査。形状識別は前回より改善したが写実合格は0/7、全件不合格。原画像を元にした判定でありPNG整合性検証を品質審査と混同しない。
- P1_DEAD_TREE_V1：電柱状で樹皮と分岐が不足。
- P1_FALLEN_LEAVES_V1：葉の視認性と落葉形状・質感不足。
- P1_FALLEN_TREE_V1：角材状で樹皮・破断面・枝付け根不足。
- P1_FERN_V1：葉が単純でシダの葉脈・羽状構造不足。
- P1_MOSS_V1：緑色の粒状で群生・表面ディテール不足。
- P1_REED_V1：細棒状で葉と穂が不足。
- P1_STUMP_V1：円柱状で年輪・樹皮・根張り不足。
- 次回は対象IDごとに実画像確認→原因に対応した造形・PBR修正→LOD/描画負荷検証→再レンダリング。回帰履歴は既存候補と混同せず、最大5回・人手判定を守る。未承認のまま2D/3D配置禁止。

## 2026-12-27 第一フェーズ198 GLB全LOD実画像審査の並列化
- commit c75a7ed0：`render_phase1_pbr_trials.py`に`--lod near|mid|far|all`を追加。旧呼び出しはnearのまま。出力manifestにLODを記録し、PNG名にLODを含める。
- commit 2df6584b：`dev2-phase1-198-lod-visual-evidence.yml`新設。7カテゴリ×3LODの21独立ジョブ、各ジョブが同カテゴリの最新成功GLB成果物（Run 52092141436）を読み、対応候補ID全件をBlender実画像化する。画像はすべて未承認。
- Run 52093293868：21ジョブ登録済み。最終確認時1実行中・20待機。198枚の成功はまだ未確認。
- 品質審査は候補ごとの近距離写実と全3LODの外観・形状崩れ・負荷を確認し、各回実画像を目視して最大5回回帰。旧植生7件の不合格履歴は保持し、正式承認・2D配置・3D反映は行わない。

## 2026-12-27 198 LOD画像生成と200区画配置設計の独立並列進行
- 198画像Run 52093293868：21ジョブ中4成功・15実行中・2待機（確認時点）。198件の写実合格は未確認。
- commit d3b9f18c：`phase1-200-sector-placement-draft.json`を新設し、既存200区画の種別・位置を保持して全200区画にカタログ登録済み地形IDの配置案を割当。planning_only、approvedObjectIds=[]、placementAllowed=false。正本2D/registry変更なし。
- commit fe796492：200区画の全件整合性をocean/coast/island/mainlandの4独立ジョブで検証するworkflowを新設。Run 52093525028 queued、結果未確認。
- 既存地形設計を先行しつつ、写実審査未合格GLBの正式配置・公開は禁止。

## 2026-12-27 198 LOD生成完了・66候補near実画像全件審査
- Run 52093293868：21/21成功、66候補×near/mid/far=198枚の実画像生成。これは画像生成成功であり品質合格ではない。
- Run 52093525028：4/4成功、200区画の計画専用配置案の整合性を確認。正本2D/registry変更なし。
- 7カテゴリのnear実画像アーティファクトを取得し、66候補すべてを目視比較。写実合格0/66、near不合格66/66。主因：カテゴリごとに形状が共通化され、水は土色平板、道路は一律石畳+柵、山岳は灰色多面体、境界は同一平板、小物は直方体、植生は不自然な簡易形状。
- commit abb27fca：`phase1-near-visual-review-66.json`に66件の候補ID別near不合格・原因・mid/far目視未実施・配置禁止を記録。植生7件の前回不合格履歴は継続扱い、回帰回数をリセットしない。
- 次工程：mid/farの実画像を目視比較して198個のLOD審査を完了し、候補別の写実改善バッチを独立並列化する。合格前の正式配置・公開は行わない。

## 2026-12-27 候補固有形状への並列回帰修正
- 66候補near実画像審査は全件不合格。品質基準を緩和せず、まず水系11候補・道路10候補の計21候補（63 LOD）の造形差異を拡大。
- commit 611d6af6：`build_phase1_semantic_trials.py`の道路10種と水系11種を候補名で分岐。橋脚/ガードレール、飛び石、砂利道/歩道/分岐/曲線、河川曲線・水面・泡・海岸岩などを独立造形。旧候補・旧GLB原本・registry・2D正本を変更しない。
- Run 52094148452：7カテゴリ独立再生成queued。実行結果および実画像写実品質は未確認。実画像再審査後にのみ各候補の回帰履歴へ反映し、最大5回上限を厳守。
- 並行の完了済み基盤：Run 52093293868（198画像生成21/21成功）、Run 52093525028（200区画設計QA 4/4成功）。写実承認0、正式配置0。

## 2026-12-27 全66候補の固有形状改修と198 LOD再レンダリング
- 旧Run 52094148452：道路・水系含む6/7カテゴリ成功、植生のみapt Blenderパッケージ取得が180秒タイムアウト（exit 124）で失敗。GLB造形自体の失敗とは未確認。
- commit 13fea801：terrain7/relief12/transition14/detail5、計38候補の種類別固有形状分岐を追加。先行のroad10/water11と合わせ59候補の造形ロジックを今回改修。植生7候補の既存固有形状は維持。全件試作・未承認。
- commit d1f1d0ed：Blender apt依存取得タイムアウトを180秒から480秒に延長し、ジョブ上限45分へ。再生成Run 52094774437（確認時実行中）。
- Run 52094720193：全7カテゴリで再生成実行中。完了・成功は未確認。
- commit d7a643a2：21並列の198 LOD画像生成がRun 52094720193の新GLBアーティファクトをカテゴリごとに待機して使用するよう更新。Blender aptタイムアウト480秒、ジョブ55分。Run 52094810045 queued。
- 承認0、正本2D・registry変更なし。新規生成の実画像を人手確認するまでは写実合格を主張しない。回帰5回上限と旧候補履歴保護を維持。

## 2026-12-27 修正版GLB全7カテゴリ成功・198画像再検証・構造監査
- Run 52094720193は6/7成功、植生のみBlender apt timeoutで失敗。修正版ワークフローRun 52094774437は7/7 SUCCESS、66候補×near/mid/far=198の試作GLB生成成功（写実品質承認ではない）。
- Run 52094810045は旧失敗Run 52094720193を参照したため植生待機の問題あり。commit ee3a7f11で参照元を成功Run 52094774437へ変更。再実行Run 52095319331 queued、21ジョブ×66候補3LOD。
- commit 4cd1e5fc：成功Run 52094774437から198 GLBを取得し、候補ID・LOD完全性・GLBヘッダ・承認禁止を7カテゴリ独立で検証するQAを新設。Run 52095346284 queued。
- 旧環境・registry・2D正本は変更なし。再レンダリング実画像を確認するまで写実合格0、正式配置0。回帰上限5回を厳守。

## 2026-12-27 修正版198 GLB構造監査・198画像成功、66候補near目視再審査
- Run 52095346284：7/7 SUCCESS、198 GLB候補ID×near/mid/farの形式・未承認ゲート整合性を確認。
- Run 52095319331：21/21 SUCCESS、成功Run 52094774437のGLBから198 LOD PNG生成。
- 7カテゴリのnearアーティファクト（66 PNG）を回収、カテゴリ別コンタクトシートで実画像を目視確認。66/66写実不合格、0合格。水系は青い平板、道路は同一石畳、山岳は尖った多面体、植生は記号的形状、洞窟は開口なし等。改善の方向性はあるが品質未達。
- commit 0cc2711b：`phase1-near-visual-review-66.json`に修正版Runの66候補ごとの不合格原因を更新。mid/far画像は生成済みだが目視未審査。
- 回帰履歴の回数はこの一括審査を機械的に全候補の新規5回枠としてカウントしない。既存履歴と照合し、5回上限の候補は旧履歴保護と抜本的別設計・別IDを要する。
- 200区画はplanning-only、registry/正本2D/公開変更なし。写実合格0、正式配置0。

## 2026-12-27 V2専用Blender生成器・7並列CI着手
- Run 52096906069：V2設計66候補の安全性QA 7/7 SUCCESS。
- commit ff0215e7：`build_phase1_v2_redesign.py`を新規実装。V1原本に依存せず、66件のV2 ID別にnear/mid/farを生成。terrain/relief/water/road/transitionは連続地形メッシュ、vegetation/detailは独立した枝葉・洞窟等の試作造形。実GLB出力はすべて未承認の試作であり、写実品質は未判定。
- commit f30cb652：`dev2-phase1-v2-glb-build.yml`新設。7カテゴリ並列、計198 GLBの形式/ID/承認禁止ゲート検証と21日アーティファクト保存。Run 52097098845 queued。
- V2候補をregistry/2D正本へ登録・配置せず、旧V1と履歴を保護。次は実行ログ確認・生成物の実レンダリング・人手品質審査。品質基準を緩和しない。

## 2026-12-27 引き継ぎ用設計最適化・V2 CI障害対処
- V2 GLB Run 52097098845は7/7失敗。全カテゴリ共通の直接原因はBlender glTF exporterの `ModuleNotFoundError: No module named 'numpy'`。造形品質失敗と混同しない。
- commit 183c0121：Blender内部numpyの存在を検査し、不足時のみpython3-numpyを導入するようV2 workflow修正。再実行Run 52097365048は確認時in_progress。成功未確認。
- commit 10098974：`DETAIL-DESIGN.md`冒頭に現行正本インデックスを追加。旧設計・履歴は削除せず、最新実績・失敗原因・V2の7カテゴリ並列レーン・承認ゲートを明確化。
- 次の担当：Run 52097365048の全7ジョブ結果とログ確認→失敗時の環境診断→成功後の198 GLB構造検査→near/mid/far実画像生成・人手審査。66候補V2は未承認・未配置、旧資産/旧履歴保護。


### 2026-12-27 V2無料画像診断・実レンダリング検証
- CI Run 52100247162: 7/7 lanes success; 66 near PNGs and contact sheets uploaded as unapproved artifacts.
- Final free technical QA: terrain 7/7 flagged, relief 12/12, vegetation 5/7, water 11/11, road 7/10, transition 14/14, detail 0/5. Total flagged 59/66; only 7 technical checks without flags. This is NOT photoreal approval.
- Terrain contact sheet downloaded and visually inspected: gravel/volcanic ash are near-white surfaces; farmland/wetland/leaf litter are largely identical flat-colored relief; terrain is NOT photoreal. Root concern: inadequate category-specific geometry/material detail, not simply exposure.
- Existing 5-attempt batch adjusts render exposure only. It does NOT modify GLB geometry/PBR and does NOT count as candidate design regression. No candidates approved or placed; old branches untouched.
- Next: modify candidate geometry/material generation per category, rerender, inspect actual images before any photoreal approval; preserve original files and 5-round review cap.


### 2026-12-27 V2 mobile preflight integration
- Commits 5e782e8a and fab88ca5: added `v2_mobile_budget_audit.py` and wired it into all seven independent GLB generation/render QA lanes.
- Checks per near/mid/far GLB: binary integrity, byte size, triangle/vertex counts, estimated draw calls, PBR material/embedded image presence and size, all LODs present, monotonic triangle counts. Report `mobile-preflight.json` uploaded with GLBs.
- Budget thresholds are provisional engineering screens; no claim of measured Pixel 8a FPS/GPU RAM. Missing image-based PBR is flagged, never silently approved. Screen pass != photoreal or device acceptance.
- Device-only tests still required: real Pixel 8a FPS/frame-time, GPU/CPU memory, thermal throttling, concurrent actors, shader/texture decode, load time and 200-sector scene-wide draw calls. No mobile test is fabricated by Ubuntu CI.
- New CI run 52101351795 pending at checkpoint; previous run 52100948478 succeeded for seven lanes before mobile preflight integration.


### 2026-12-27 Combined regression policy (quality + mobile)
- 208269e5 / a7cdcc4f: integrated `v2_combined_regression_gate.py` after visual QA and mobile preflight in each of seven lanes; generates per-candidate `combined-regression.json` with geometry/PBR, LOD, compression and device-validation remediation categories.
- Both visual and mobile static screens must pass before human photoreal review and physical Pixel 8a/whole-map acceptance. A CI pass never implies asset approval. Five real candidate redesign revisions max; technical rerender exposure attempts are not redesign revisions.
- Current combined batch classifies/queues remediation; it does not yet automatically regenerate geometry/PBR or run physical-device FPS/thermal checks. Both remain mandatory and unverified; never mark placementAllowed true automatically.


### 2026-12-27 Branching tree lane resumed in parallel
- 81adaf0e / 7d3c56d4: independently restarted branching tree prototype CI with six broadleaf/conifer near/mid/far GLBs, Cycles image QA, and new `qa/audit_branching_tree_mobile.py` static mobile budget/PBR/LOD screening.
- Tree run 52102165601 queued when checked. V2 seven-lane visual/mobile/combined regression run 52101468794 remained in progress (6/7 completed, vegetation still running when checked). These are independent lanes; do not stop one for the other.
- Tree mobile limits are provisional and missing photo PBR is flagged. No tree asset approved or placed; no physical Pixel 8a measurement performed. Review actual tree contact sheet and per-candidate failure reasons before genuine design regression, maximum five revisions.


### 2026-12-27 CI parallel lane stall diagnosis and recovery
- Run 52101468794: six of seven V2 lanes completed successfully; vegetation job 161103152789 stalled at Blender prerequisite step, before candidate generation. This is a setup bottleneck, not a verified failed vegetation asset.
- Run 52102165601: branching tree lane reached shared Blender prerequisite step but had not started generation when checked.
- Commit 361b44db bounds shared Blender apt setup; commits ebd5de01 and 19fff8b4 add 12-minute per-step Blender prerequisite timeouts to V2 and tree workflows. New runs 52102267642 (V2) and 52102272333 (trees) queued; no success asserted yet.
- Keep independent lanes running, but avoid interpreting workflow success as visual/mobile approval. Do not alter old branches or promote unapproved assets.


### 2026-12-27 First real V2 geometry regression attempt (not yet 2D end-to-end)
- fee3fe13: V2 Blender generator accepts --revision 0..5 and deterministically changes geometry scatter, terrain amplitude, and vegetation density for each revision; candidate IDs and original source remain unchanged. This is a bounded *actual geometry modification*, not an exposure-only image rerender, but is not yet diagnostic-specific PBR repair.
- 96d818fd: seven independent V2 CI lanes now detect combined static/image regression flags, produce separate revision-1 GLBs, rerun mobile static QA and five-attempt technical image screening, and upload separate revision-1 artifacts. No photoreal approval is granted by the batch.
- Remaining critical scope: quality-cause-specific geometry/PBR redesign, per-candidate 5-revision ledger, photoreal approval mechanism, strict registry contract and approved-only 2D map commit/save. Do not claim end-to-end 2D regression complete until verified. Pixel 8a physical device tests remain separate from this 2D batch scope.

### 2026-12-27 Candidate-specific V2 regression ledger
- `f935e174`: added `v2_regression_ledger.py`, retaining revision-indexed per-candidate technical visual and mobile screening evidence, max 5 revision policy, and fail-closed approval/2D flags.
- `eeac4d6a`: seven-lane workflow uploads the candidate ledger in visual-evidence artifacts after baseline and optional actual geometry revision 1. Workflow CI validation pending.
- Not complete: diagnostics-driven PBR/geometry repair revisions 2–5, human real-image photoreal approval, approved-only object registration and 2D map save. Never equate CI success with 2D completion.

### 2026-12-27 Seven-lane V2 revision-2..5 CI implementation
- `119d49d2`: V2 workflow extends actual Blender geometry regeneration and repeated mobile/image screening to revisions 2..5 when lane has remaining technical failures; outputs per-revision evidence and updates candidate history ledger. Seven lanes independent, max revision 5. Workflow CI result pending.
- Limitation: currently lane-wide regeneration rather than per-candidate targeted repair; the geometry changes are parameterized, not causal PBR/texture remediation. Exposure-only render attempts are not counted as genuine redesign revisions. Human photoreal approval and approved-only 2D save remain unimplemented. Keep all assets unapproved/unplaced.

### 2026-12-27 Regression CI and candidate-level ledger verification
- Run `52104936596` completed success, 7/7 lanes. This validates CI execution only; photoreal approval and 2D saves remain zero confirmed.
- `917b6011`: ledger now stops counting revisions for candidates that already passed static/image screening, validates lane report completeness, and records explicit candidate next action. This change requires fresh CI validation.
- Critical remaining: lane-wide generator still regenerates technically passed candidates, so per-candidate selective geometry/PBR remediation is not complete. Actual photoreal human approval and approved-only 2D write are not implemented; preserve fail-closed state.

### 2026-12-27 Feedback-guided V2 regression implementation
- `435472c6`: V2 Blender generator optionally ingests prior combined QA JSON per candidate, records diagnostic actions and adjusts actual terrain geometry/scatter and PBR roughness during revisions. This is only limited rule-based remediation, NOT a photorealism model or full causal material/texture repair.
- `b23b6a06`: seven-lane workflow now passes previous combined QA evidence into revision 1 and revisions 2..5. CI validation pending. Keep original GLBs, QA evidence and candidate histories.
- Blockers to user's requested complete 2D batch: trustworthy photoreal visual evaluation of actual rendered GLBs, targeted repairs beyond simple parameter changes, per-candidate revision isolation, approved-only registry/2D save. Never claim CI success equals photoreal approval.

### 2026-12-27 Vegetation CI recovery and image-diagnostic remediation
- Run `52108646537` completed success in all seven lanes including vegetation after setup timeout fix `1c6fa55e`; this is pipeline health, not photoreal approval.
- `f1144404`: combined regression gate now propagates per-candidate image diagnostics (tonal diversity, visible structure, contrast) to explicit redesign actions.
- `e7da9f3b`: generator uses diagnostic action flags for targeted relief/scatter/tonal adjustments. Still heuristic, not reliable photoreal human judgment; photo PBR and 2D approved-only save remain blockers. New CI pending.

### 2026-12-27 Human image review gate restored
- CI `52111112489`: all seven lanes succeeded (technical workflow only).
- `d1ef1c98`: removed blind r2-r5 regeneration loop; revisions 2-5 now blocked until actual rendered images receive human photoreal review. This intentionally prevents false claims of five genuine visual regression attempts.
- Ledger change distinguishes generated prototypes from human-reviewed redesign attempts. No approval or 2D save inferred.

### 2026-12-27 Per-candidate photoreal review evidence queue
- `52112160081`: seven-lane V2 CI success including vegetation, with human-review hold enabled.
- `61048b77`: `v2_photoreal_review_queue.py` generates fail-closed review queue keyed to real PNG SHA256, per-candidate image diagnostics, mobile flags and proposed repairs. No approval or 2D save.
- `a3912daa`: workflow builds baseline and revision-1 queues for each independent lane and includes them in existing evidence artifacts. Await CI confirmation and actual image review.

### 2026-12-27 Terrain CI Blender provisioning latency fix
- Run `52112870097`: six lanes completed; terrain stalled in `Reuse Blender if available` before geometry generation (at inspection time). Do not interpret as terrain model QA failure.
- `7c53a938`: eliminate unconditional apt update; install Blender only when absent, use `--no-install-recommends`, bounded APT mirror retries/network timeout, refresh package indexes only on install failure; preserve Blender/NumPy/GL checks. Setup timeout 35 min. New CI validation pending.
- No quality gate relaxation, approval, registry or 2D changes.

### 2026-12-27 Skip successful lanes on targeted reruns
- Run `52114332998` had six successful lanes while relief remained in technical image screening at inspection; this is not evidence of a relief failure.
- `7f24fe1e`: V2 workflow_dispatch input `lane` allows a single selected lane (terrain/relief/vegetation/water/road/transition/detail) or all seven, using matrix selection before job expansion. Standard push still checks all seven when source changes. Existing GitHub 'rerun failed jobs' also preserves successful lanes on same run.
- Prior `712539fe` job-level matrix condition replaced because GitHub evaluates job-level `if` before matrix expansion. No quality relaxation or 2D writes.

### 2026-12-27 Actual-render audit follow-up — geometry and PBR prototype
- Audit `8023fb4e`: reviewed actual seven-lane PNG evidence; photoreal FAIL; no candidate approvals.
- `e4352e68`: terrain and relief generator now uses multiscale fractal displacement, differentiated geological profiles (valley, ravine, pass, boulders, plateau, snow mountain), near/mid/far mesh density and procedural noise-driven rock/soil/sand/snow color, roughness and bump. Changes are unapproved prototypes, not proof of realistic appearance.
- Pending: Actions Blender GLB export and static/mobile QA, review new actual near-view PNG against prior images, check glTF shader support; licensed photo-sourced textures and other five lanes require separate remediation. No 2D/registry/production writes.

### 2026-12-27 All 198 V2 prototypes scope
- Explicit scope: 66 candidate IDs x near/mid/far = 198 GLBs, all seven lanes. Never claim 198 photoreal approvals from build success.
- `e4352e68` geological profiles and PBR; `a72cfa10` additional water micro-normals, bark bump, and multiscale geometry across water/road/transition/vegetation/detail. All remain unapproved prototypes. The Blender GLB exporter may not preserve unsupported procedural node graphs; confirm actual GLB renders before quality judgment.
- Parallel build run `52118669162` and full visual QA run `52118669140` were running when checked; new commit triggers fresh validation. Do not place assets into 2D until candidate-specific actual-image review passes; revisions 2-5 require human visual feedback.

### 2026-12-27 Visual cause-led corrections and three-LOD review state
- `93cf36bd`: actual mesh leaf blades for fern/reed and dark recessed cave interior, addressing observed symbolic foliage and torus-like cave. No claim of photoreal completion.
- `d757a285`: per-candidate queue includes previous real-render failure-class hypothesis, targeted repair direction, explicit `aiVisualReviewStatus=awaiting_actual_image_inspection`, and separate near/mid/far pending statuses. These are triage hypotheses, NOT machine vision verdicts; no automatic approvals.
- All 198 GLBs remain in scope; fresh CI must complete and new PNGs be inspected before further targeted repairs. Existing image evidence is near LOD only; mid/far evidence still needed. Preserve max 5 human-reviewed attempts and fail-closed 2D gate.

### 2026-12-27 198-GLB preflight quality failure containment
- User requires diagnosis BEFORE bulk generation; 66 candidate IDs x 3 LOD, seven independent lanes.
- Source review found Blender Noise/Bump procedural graphs with no proven GLB-compatible baking; primitive shapes in foliage/rocks/cave; no complete three-LOD rendered visual QA.
- `49c9baa9`: adds near/mid/far per-GLB triangle ceiling (140k/65k/25k) and records triangle count. Procedural shader links are removed before GLB export and explicitly marked `constant_pbr_requires_real_texture_bake`; this is a compatibility fallback, NOT a realistic material solution. Photo/PBR texture baking and real GLB screenshot inspection are blocking quality work.
- No photoreal approval, no 2D placement or integration until individual evidence-based passes. Do not use technical CI success as evidence of visual quality. Independent lanes can continue without waiting on each other; failed lanes must be isolated.

### 2026-12-27 Unified 198-GLB batch
- `a5ee063d`: new `v2_unified_pipeline.py` runs per-lane 3LOD GLB build, manifest count assertions, mobile audit, real PNG rendering, technical QA, combined diagnosis, candidate review queue, conditional technical revision 1, re-render and regression ledger.
- `43aeb638`: seven-lane visual workflow now invokes the unified pipeline in a parallel matrix. Artifacts remain segregated by lane. No registry, 2D or approval writes.
- LIMITATION: AI semantic image inspection and semantic model rewriting are NOT implemented in GitHub Actions. Automated revision 1 is technical only; human/AI real-image visual review is mandatory before further quality-driven revisions. Never claim unattended photoreal remediation is complete.

### 2026-12-27 V2 workflow consolidation / launch hold
- Unified V2 198-GLB pipeline remains `.github/workflows/dev2-phase1-v2-visual-evidence.yml`, now **workflow_dispatch only**. Do NOT launch until image-model runtime, genuine shape remediation and five-iteration visual gate are implemented and tested.
- Live GLB binary/gltf structural validation merged into `v2_glb_structure_gate.py` (`3e053654`) and invoked from `v2_unified_pipeline.py` (`589bd14b`).
- Deleted five superseded V2/198 workflow definitions from **dev2-objects only**: `dev2-phase1-v2-glb-build.yml`, `dev2-phase1-v2-artifact-audit.yml`, `dev2-phase1-198-specialized-glb-audit.yml`, `dev2-phase1-198-lod-visual-evidence.yml`, `dev2-phase1-v2-redesign-audit.yml`. Deletions do not erase historical runs or artifacts and do not affect legacy branches.
- Kept unrelated/independent `dev2-two-pass-photoreal.yml`, `dev2-parallel-asset-regression.yml` and other production workflows intact.
- Critical outstanding: VLM endpoint/model deployment, license validation, truly semantic per-candidate geometry redesign, full 3-LOD AI vision review after each revision, max 5 reviewed iterations, actual CI pass. No photoreal approvals, no 2D writes, no launch claim.

### 2026-12-27 vision-driven repair loop (NOT yet validated)
- `35b9fba1`: unified pipeline now requires an actual configured VLM; processes real near/mid/far PNG evidence per candidate and iterates vision diagnosis -> geometry revision -> rerender/technical audits for at most 5 revisions. No rule-only silent fallback, no approval/2D write.
- `82598c8a`: workflow preflight blocks expensive 7-lane jobs when V2_VISION_ENDPOINT / V2_VISION_MODEL are absent. Manual-only workflow remains on hold.
- Still incomplete: self-hosted model provisioning and commercial license verification, real vision endpoint integration test, semantic geometry operator coverage beyond current constrained actions, candidate-by-candidate visual quality acceptance, real 198-GLB CI run. Do not claim complete or launch automatically.


## 2026-12-27 人体V4：CC0解剖学ベース候補（未承認）
- V3の独自ケージを不合格のまま保持。V4は371点のCC0データを upstream commit + SHA256 + Git blob SHAで固定し、連続クアッド13,378面（13,380頂点、連結1、非多様体0）、163骨、4ウェイト、179独立形状パラメータ、339方向別モーフを実装。画像投影入力は権利確認済み肌のみの校正済みパネル。合成画像投影15713画素を確認。肌は現在はUVマスクと生成PBR、虹彩のみCC0画像。参照ゲームキャラの複製はしない。
- 3 LOD実GLBと再読込・4ウェイト・骨格・LOD0の鼻口左右目耳頬表情モーフ変位検査成功（165610/68104/36476三角形）。初回不合格画像から不透明角膜除去・毛束平滑化の1回目修正。修正後実画像を審査、目は改善したが髪・眉・肌は未合格。関節補正/口内・まつ毛の連動モーフ、既存モーション、モバイルLOD/端末負荷は未検証。CI/設計/生成コード: dev2-modules/characters/mannequin/v4/。未承認、配置・公開不可。旧DEV/STAGE/PROD/MAIN/OW、registry、2D正本、統合ブランチ触らず。


### 2026-12-28 DEV2 V4 R2 hair / face, local refit candidate only
- R1 actual GLB/screenshots: dark helmet-like cap, rear scalp exposed, crown/part defective. Preserved original. V4 R2 dedicated actual-head BVH clumps in 9 regions, 3 layers, part/flow/length/width/density-as-coverage/lift/wave/taper, baked fiber PBR maps, 25 localized face micro controls and independent facial materials. Existing 163 bones/339 morphs retained. Refit from verified R1 Blend SHA256 c6b8bf2f7c083bc50ebda53c2bc126f52321a2dd9914284df6a5e9901fe49f04; new candidate GLB SHA256 e22a6b45ae63850067288ffedbebb9d4153049755948f19aaf8e5d40bdedd979, 292768 triangles vs 405820 R1, 26057712 bytes. Local roundtrip max 4 weights and 339 morphs; skin UV/normals/area audit zero issues. All 25 micro fields nonzero +/-1mm, orientation audit zero reversals, min area ratio .88186. Hair connectivity stable under head-width morph and combined part/length/wave/density; hair-only LOD counts 120060/39672/6656. Rear radial sample 120/120 coverage; not proof of all scalp coverage. Five local visual iterations, actual GLB front/rear/left/right/crown and bald PNG; broad rear bald patch removed, remaining clump discontinuities, rigid texture/part/face realism below target. No visual acceptance; no complete motion, full locked-source regeneration, full-model LOD or Pixel test. Workflow structure-r2 prepared; no CI dispatch or trigger file edit, no registry/2D/integration/publication/legacy writes. See docs/design/MANNEQUIN-V4-STRUCTURE.md.

## 2026-12-28 DEV2 V4 R3 localized facial anatomy, local candidate
User requested realistic parameterized eye/nose/mouth/ear and finer under-eye, nasal base/philtrum, nasolabial and facial outline topology. R2 original preserved, generic quality goal not image identity. Deterministic local refinement: continuous body 13,380→22,190 vertices, 21,500 quads + 1,376 triangles, connected, boundary/nonmanifold 0; tongue 226→898. Original IDs/339 directional morphs retained; 97 new local controls, 507 body morphs, 163 bones, 230 verified new direction/node pairs, 194 signed extremes + 12 limited combinations zero triangle reversals. Actual GLB 311,732 triangles, 21 meshes, 35,560,148 bytes, SHA256 f842409de5c139ba02cb66907121479aaed96e7c34ca401cc7f88c2852c77a4a. GLB reimport, weight, UV, normals, area QA pass; actual front/three-quarter/bald front/side/sample render. Region mapping and mm apply CLI in dev2-modules/characters/mannequin/v4/FACE-ANATOMY-R3.md. Saved GLB and review bundle for human evaluation. Still below photoreal reference (hair unchanged, skin/eyes, facial proportion/detail), existing proxy dental arch, no full contact/motion/all extremes/LOD/mobile/slider UI/full locked-source CI. G5 unapproved, no Actions dispatch, registry/2D/integration/publication/legacy changes. Next: anatomical edge-loop density/eyelid contour, per-tooth geometry, material fit, calibrated photo fit and coupled collision/LOD QA.


## 2026-12-28 908区画ビューア統合進捗
- f219b22b: scene.mjs の描画生成関数を外部公開し、依存引数・描画結果・区画別診断を明示化。
- b3e5372f: 区画固有の材質・地形ジオメトリ・流水normalMapを任意の所有権管理へ登録。GLB読み込み共通化、失敗キャッシュ除去、キャンセル確認追加。
- B09実装途中、B10/B11/B13部分実装。共有GLB参照数管理、隣接描画接続、実行テスト、バンドル再生成、実機、統合公開は未完。Actions手動起動なし、コミットは [skip ci]。旧環境・2D正本・承認素材は変更なし。


## 2026-12-28 B12 保存区画描画接続準備
- e4ae50ff: 保存転送のsourcePlacements/placements対応、登録不整合拒否。
- 48c42b50: 既存showCompiledから独立区画buildSectorGroupを公開。既存描画生成を再利用し、描画エラー時は準備失敗。ランタイム呼出し・景観・歩行切替・実行検証・バンドルは未完。CI抑止 [skip ci]。


## 2026-12-28 B14–B18 ビューア接続
- 15bcc80e: runtime準備判定共通化、準備済み隣接取得。
- fa6899f3: scene.mjsにconnectSectors、保存区画loader、歩行・床・描画切替、カメラ補正、終了解放を接続。
- 641f9546: viewer.htmlから本土800＋島108のマスタを読み込み接続。バンドル未再生成、隣接同時描画・資産解放完全性・歩行再開始・実行検証は未完。Actions抑止 [skip ci]。旧環境変更なし。


## 2026-12-28 B20–B23 GPU所有権・連続歩行（r65ソース）
- 基点 a53139920a5b3cc5727629d9879d982f97342adc。既存map-studio/scene.mjsを改修し、初期ビューア・区画衝突・描画で同一GLBキャッシュを共有。区画単位の参照カウント、個別PBR/Atlasテクスチャ所有、二重解放抑止、離脱・終了・遅延ロード結果の解放を実装。GLTFLoader通信自体は中断未検証、論理キャンセルで遅延結果を処理。
- 初期化TDZ、境界時の世界座標差分、隣接描画同期、カメラ衝突対象、歩行再開、地形relief境界の計算を修正。固定景観は独立グループ保持・原点補正（移動に伴う中遠景自動再構築は未完）。
- Node.jsローカル: 15テスト通過（GPU所有権5、歩行統合5、既存テストファイル5）。908区画の共有境界176,970箇所、平坦セル961,200検査通過。WebGL実描画、Pixel 8aのGPUメモリ計測、人物実モーション、実保存データ連続歩行は未検証。esbuild/threeキャッシュ不足のためscene.bundle.js未再生成、旧ビューア公開資産は変更なし。
- レジストリ・過去品質審査・旧DEV/STAGE/PROD/MAIN/OW不変。Actions明示許可待ち、[skip ci]でソース登録。統合・公開未実施。


## 2026-12-28 共通地形 PBR入力登録・候補生成専用CI
- 草・土のユーザー提供PBRアーカイブ terrain_pbr.zip から albedo/normal/roughness の6 PNG (各1024×1024、合計8,292,828 bytes) を元バイトのまま `dev2-modules/objects/map-tiles/terrain-pbr/` に登録。全6枚のPNGデコード・SHA256・Git blob SHAを照合。
- Blender 4.3.2の既存 build_common_terrain_blender.py を草・土でローカル並列実行し、各13本、計26 GLBのヘッダ・SHA256・未承認状態、地表2本の埋込3 PBRテクスチャを検査成功。傾斜チップは既存コード上PBR未適用、視覚品質・LOD実機・正式承認・2D配置は未検証。
- 既存280 workflowのpush条件調査で map-tiles/** と objects/** が統合/承認/REG系を同時起動することを確認。素材は [skip ci] で登録し、専用 `.github/dev2-common-terrain-request.json` 変更だけで候補バッチを起動する。起動時に6入力のサイズ・SHA256を検証し、不整合時は生成停止。正式マスタ、2D正本、他ブランチ・公開環境は変更しない。CI実行結果は未確認。

- 実素材登録SHA e0216e8f79c71663db8951027f468028a12d9a05、候補起動SHA be66af73fa81cd9a908e12186b917439e781ad69。専用Actions 52289436440 は全ステップ成功、artifact common-terrain-candidates（ID 18047033715、9,431,527 bytes）。当該pushは専用workflow 1本のみ。ローカルのCycles実レンダーで草・土のPBR反映を確認、草の単調な葉形/傾き/密度、土の立体感不足、傾斜材質未反映を確認したため正式承認しない。実画像・検証記録: docs/design/reviews/DEV2-COMMON-TERRAIN-PBR-20261228.png / .json。既存正式/仮承認、回帰履歴、2D原本、統合/公開・旧ライン不変。次工程：傾斜/崖へのPBR適用、植生形状多様化、LOD/継ぎ目QA、候補個別審査。


## 2026-12-28 DEV2 共通地形・仮承認上書き公開引き継ぎ（2026-12-28最終確認）
- 目的: 既存エリンドルの草原マップチップを、ユーザー提供の草・土PBR入力から生成した新候補で仮承認上書きし、2D正本保存→3D描画→統合→Pages公開まで進める。現時点では公開未達。実施済みと未実施を混同しない。
- 保護: dev2-objectsのみ開発。旧DEV/STAGE/PROD/MAIN/OW、既存正式承認・品質履歴・2D配置座標・標高・傾斜・当たり判定は変更禁止。仮承認は正式承認と分離し、取消可能にする。品質基準緩和・GLB存在偽装禁止。
- 対象既存ID: P1_GRASS_SOIL_V1（temporaryApproval=true、approved=false、photorealApproved=false）。既存ID上書き・重複ID禁止。P1_SOIL_WATER_V1は水辺であり今回上書き対象外。現行マスタ参照はtemporary-glbのV2_REDESIGN近中遠。GLB新実体を登録する前に参照だけ変えない。
- 入力: dev2-modules/objects/map-tiles/terrain-pbr/{grass,soil}_{albedo,normal,roughness}.png の計6枚、元バイト/ハッシュ照合済み。生成器: dev2-modules/objects/unified/engine/nature/build_common_terrain_blender.py。専用workflow: .github/workflows/dev2-common-terrain-candidate.yml、トリガー .github/dev2-common-terrain-request.json。旧候補26 GLBの成功実績: run 52289436440、artifact 18047033715。これは旧13本×2の成果物であり新結合LODの成功証拠ではない。
- 実装履歴: 9b12d45d はGLB構造・SHA・マスタ仮承認のfail-closed検証を追加。d0babe45 は地表+草の結合LOD生成、dc6021e5 は花を追加、590d2b96 はLOD別草オブジェクトを正しく選択。778384a9 は新16本×2=32本のマニフェスト検証、15c8b821 は専用workflowに検証ステップを追加。57e637f7 は専用requestIdを更新して新生成を要求。旧候補26本から新候補32本への変更は実生成・テスト成功未確認。
- 実行状況: commit 57e637f7d6459ee9795464cf87efd2b0c1a1beeb のpush Actions照会で workflow_runs=[]。新結合GLBの生成成功・artifact回収・GitHub実体登録・registry.json上書き・2D保存・3D描画・dev2統合・Pages公開はすべて未確認/未実施。過去の公開成功を今回の公開成功として扱わない。
- P01〜P07: 既存PBR登録、旧候補生成・ヘッダ/SHA・Cycles実画像検査まで完了。P08: 旧artifact回収済み。P09〜P25: 新GLB実体登録、マスタ仮承認上書き、最新エリンドル配置影響検査、2D正本置換・保存、境界/衝突・LOD最適化、3D実描画/歩行/Pixel8a負荷、回帰、dev2統合、Pages公開実体・SHA照合、CHECKPOINT確定が残る。旧候補と新候補の本数を混同しない。
- 次担当の実作業順: (1) 最新HEAD/registry/設計書/CHECKPOINT/Actions実行を再取得し並行変更を保護。(2) 57e637f7の専用run有無とログを確認し、未起動なら専用候補生成のみ再トリガー。(3) Blender結合GLB 32本の実生成・GLB構造・PBR埋込・草花LOD実体・レンダー/傾斜/継ぎ目を検証。(4) 検証済みGLBをdev2-objectsに実体登録。(5) P1_GRASS_SOIL_V1既存IDのnear/mid/far/activeModelを上書き、仮承認維持、別ID不変を自動検査。(6) 最新エリンドル2D正本の既存配置を保持して差替え、保存→最適化→3D反映。(7) 回帰・WebGL・歩行・実機負荷検証後、許可範囲内でdev2統合/Pages公開し、公開SHA・表示実体確認。(8) 設計書/CHECKPOINTに各commit・run・結果・残課題を記録。
- 既知品質課題: 草の葉形/角度/密度が単調、土の凹凸不足、傾斜チップPBR未適用、実機描画未確認。仮承認での先行配置は可能だが正式写実合格を宣言しない。CIは意図せぬ自動起動を避ける。引き継ぎ文書のみの更新は[skip ci]。

## 2026-12-28 DEV2 共通地形32本生成CI失敗の原因修正・再要求
- 監査HEAD d15be8dc。Run 52291147472 は failure、generate job 161714773388 の第7工程で検証スクリプトの引数不足。ログでは草・土のBlender生成とGLBヘッダ/SHA工程は通過したが、Artifactアップロード未到達。
- 原因: `.github/workflows/dev2-common-terrain-candidate.yml` の検証呼出に余分なバックスラッシュがあり、usageエラー。`0e15c05f75885bb7ce71ab75447f9b4b1299fea4` で1行呼出へ修正。[skip ci]。
- `2a687543889529646f704f49324c74f118b5f864` で専用requestIdを更新し、dev2-objects pushによる再生成を要求。直後のActions一覧では新run未表示。**再生成成功・32実GLB artifact・実体GitHub登録・P1_GRASS_SOIL_V1仮承認上書き・2D保存・3D反映・回帰・dev2統合・公開は未確認/未完了。**
- P1_SOIL_WATER_V1、正式承認資産、2D配置座標・標高・衝突、旧DEV/STAGE/PROD/MAIN/OWは変更していない。次は新run完了・artifactの32実GLB/結合形状/LOD/ハッシュ確認後、対象IDのみ可逆上書きする。

## 2026-12-28 DEV2 新32本結合GLB生成・Artifact実体監査
- Run 52291527915（head 2a687543）generate job 161716004362 completed/success。第7工程 provisional composite promotion contract success、第8工程 artifact upload success。
- Artifact 18046494613 `common-terrain-candidates`（約36.45MB圧縮、期限2027-03-28 UTC）を取得し、ZIP内34エントリを確認。草16 GLB・土16 GLBの全32本についてglTF v2ヘッダ、宣言長、manifest SHA256一致をローカル実バイトで検証し32/32 PASS。
- 草/土それぞれのcomposite near/mid/far計6 GLBはJSONチャンク解析でterrain_surface、grass_geometry、wildflowersの3ノード/3メッシュ/5材質を確認。LODの写実目視、傾斜継ぎ目、Pixel 8a描画負荷は未確認。
- **未完了**: 32 GLBをGitHubリポジトリに実体登録する工程（Actions ArtifactはGit追跡ファイルではない）、P1_GRASS_SOIL_V1の参照上書き、2D正本保存、3D描画回帰、dev2統合、Pages公開。GLB未登録のためregistry参照を先行変更しない。
- 保護: P1_SOIL_WATER_V1、既存正式承認、2D座標/標高/衝突、旧DEV/STAGE/PROD/MAIN/OW不変更。仮承認は正式品質承認ではない。

## 2026-12-28 DEV2 32本GitHub登録ジョブ追加・起動要求
- Run 52291527915 completed/success、Artifact 18046494613 32 GLB / manifest 2件。既存検証は全32 SHA一致。
- 登録用fail-closed Python `dev2-modules/objects/map-tiles/register-common-terrain-artifact.py` 追加 SHA f76da654。32本のGLBヘッダ・SHA再検証、草composite near/mid/farのみP1_GRASS_SOIL_V1へ仮承認上書き、P1_SOIL_WATER_V1不変検査。候補32本はcommon-terrain-candidates/20261228に保存する設計。
- 専用登録Actions `.github/workflows/dev2-common-terrain-register.yml` 追加 SHA 6a576432。成功済みRun 52291527915のArtifactを取得してGit追跡32 GLBを検査、dev2-objectsのみにcommit/push。要求ファイル `.github/dev2-common-terrain-register-request.json` SHA ad5bcbf0。
- **現時点で登録ActionsのRun・結果未確認。GitHub実体登録とregistry上書きは成功未確認。2D保存/3D反映/回帰/dev2統合/公開は未実施。** 旧ライン・正式承認・2D配置座標・標高・衝突は変更対象外。新規ジョブ失敗時はログを確認して修正する。

## 2026-12-28 DEV2 32本GitHub実体登録・草仮承認上書き確定
- 登録Run 52292007129 はArtifact取得/32GLB検証/commitまでは成功したが、同時ドキュメントpushによるnon-fast-forwardで失敗。workflowを`git fetch`→`git rebase`→`git push`へ修正 cf7fe6ad、requestId再発行 712e1d7b。
- 再実行Run 52292193409 のregister job 161718217268 completed/success。HEAD b8d41430a5fae50befcb5660c92ac646b4cbcc92 をGitHubから再取得。
- `dev2-modules/objects/map-tiles/common-terrain-candidates/20261228/{grass,soil}/` に草16+土16=32 GLBとmanifest2件をGit追跡登録。`P1_GRASS_SOIL_V1` のsurface/candidateModel/activeModel/lodModels near,mid,far は草composite実体へ更新。`temporaryApproval=true`、`approved=false`、`photorealApproved=false`、衝突walkable=true維持。`P1_SOIL_WATER_V1` は旧参照維持。
- **未完了**: エリンドル2D正本の保存コミット、3D実描画/歩行/LOD・Pixel 8a回帰、dev2統合、Pages公開。Git追跡登録を公開成功と混同しない。2D配置座標・標高・衝突と旧ラインは不変更。次は2D正本の保存経路・依存参照と公開導線を監査し、保存/3D描画の実証を行う。

## 2026-12-28 DEV2 エリンドル3D統合回帰の起動
- 登録成功 Run 52292193409、Git追跡GLB32本と`P1_GRASS_SOIL_V1` near/mid/far参照上書き済み。
- `dev2-modules/objects/map-studio/rebuild.test.mjs` に草GLB near/mid/far実体ヘッダ・長さ、仮承認/正式未承認、walkable維持、P1_SOIL_WATER_V1参照保護を確認する回帰を追加（416d194e）。
- `.github/workflows/dev2-integrate.yml` のpush監視対象に`rebuild.test.mjs`を追加（29784d6d）。統合Run 52292653142 起動を確認。統合成功時のみdev2へ同期し、DEV2_PUBLISH_TOKEN存在時のみ公開dispatchする既存fail-closed契約を維持。
- **未確認**: Run 52292653142 の最終結果、dev2統合コミット、Pages公開実画面、端末描画/歩行。エリンドル2D正本は今回未保存（配置変更なし）。統合成功と公開成功は別判定。

## 2026-12-28 DEV2 統合成功・公開ジョブ起動確認
- 統合Run 52293275560 completed/success。Import isolated module payloads と Request immediate DEV2 Pages publication の両ステップ成功。
- 統合ブランチdev2 HEAD 6d1723d73ebf7d2a175eccecfb01ad8bb4ac0edb。草・土32 GLBはdev2-objects登録済み、草P1_GRASS_SOIL_V1仮承認上書き済み。テスト修正SHA 06305575。
- 公開先`yamadayoshitaka/hai-gin-rpg-dev2`のPublish DEV2 Run 52293427603 が起動（確認時in_progress）。**公開成功・実3D画面/歩行・Pixel 8a QAは未確認**。2D正本の配置座標・標高・衝突は今回変更せず。

## 2026-12-28 エリンドル800本土+108離島 2D選択導線
- 原因: GitHub保存済み`erindor-field.json`はplacements=[]であり、直接3D表示すると配置0件で停止。2D→3D転送が正規導線。`erindor-mainland-800.json`はsector-definition-onlyで、908区画の全配置をGitHub保存済みとはみなさない。
- `dev2-modules/objects/map-studio/index.html`を変更（fe8e2c2f）：本土800・離島108を区分した選択、区画ID検索、`?sector=EL-08-06`直接選択、旧30区画の誤表示を修正。既存`erindor-908-editor.mjs`の10800セル地形生成→2D端末保存→3D転送キーを維持。地形の座標・高さ・既存草原マスタの仮承認は変更しない。
- 未完了: 全908区画の永続GitHub正本保存、全区画の写実QA、スマホ実機での2D→3D転送、地形斜面問題、公開成功確認。区画定義と全区画制作完了を混同しない。

## 2026-12-28 本土800区画詳細設計インデックス確定
- 既存`erindor-mainland-800.json`の800区画（ID・座標・代表標高・基本tileId）と`erindor-network-908.json`の道路34・河川12経路、既存35拠点を正本として読み取り、`dev2-modules/objects/map-studio/erindor-mainland-800-detail-index.json`を追加（commit `5c6f8f49`）。
- 800区画すべてに東西南北隣接区画ID・代表標高差・道路/河川経路インデックス・拠点ID・基本tileId・`detailStatus=design-only`を定義。道路該当160区画、河川66区画、拠点83区画（重複あり）。既存マップ配置・高さ・GLBは未変更。
- **未完了**: 道路・河川のセル単位経路、共有辺の頂点標高整合、全区画の2D永続保存、3D歩行・写実審査。詳細定義と完成配置を混同しない。マップチップ改修はオブジェクトマスタの別ラインで実施し、区画IDと地形設計を維持する。

## 2026-12-28 800区画確定後の未使用マップチップ削除準備
- `dev2-modules/objects/map-studio/audit-unused-map-tiles.mjs` 追加・改善（f9850c69, cff31b93）。本土800・離島108・GitHub保存済み2D配置・registry・世界タイル計画を読み取り、素材ごとの区画参照件数、植生免除、仮承認/正式承認保護、削除候補、未確認の外部2D/ステージ参照を分類する。
- **自動削除対象は0件に固定**。800区画の保存済み2D正本・他ステージ・将来利用の参照網羅が確認できるまで実削除しない。木・草・花・低木などは未使用でも保護。
- 800区画詳細設計インデックスと境界回帰を追加済み（5c6f8f49, b9ce3fe5）。統合ゲート設定42647e98、Run 52300817547 は直近確認時pending。成功・公開完了と断定しない。


## 2026-12-28 ASSY地形・共通水流 工程チェックポイント
- 詳細工程A01〜R04を `docs/design/DETAIL-DESIGN.md` の「ASSY地形・共通水流 実作業工程表」に登録。現時点は工程定義のみ、3層ASSY素材・共通水流エンジン・800区画置換は未完了。
- 開始順: A01最新監査→A02契約、A03/A05/A07/W01並列→A04/A06/W02/W03→Q01/Q02→R01/R02/R03/R04。各工程の実証を得て状態更新。
- 必須3層: L1連続地形/河床/崖/衝突、L2シームレスPBR/水面、L3立体植生/岩/泡飛沫。水流・音源は共通マスタ、区画境界はワールド時刻同期。Pixel 8a実機QA必須。旧環境保護、Actions手動起動禁止。


## 2026-12-29 V4 正面画像1入力・数値マネキン回帰（R14後継候補／未承認）
- 添付12842.webpをChatGPT作業環境へ実体コピーし、R12共通GLB（SHA256 9c611f92a6f386d16de7307eb252b749ff630bc5f1149da4dbb51bb6f2f58e66）とR13画像バッチソースを回収。R14共通実体は未回収。R12をR14と称さず、新規バッチの検証基盤として使用。原画・マネキン原本のSHA256前後一致、旧ライン不変更。
- `dev2-modules/characters/mannequin/v4/fit_front_image.py`：画像1枚のみ、内部JSON生成、既存数値モーフ適用、歯外部露出・三角反転/面積ガード、実GLBのBlender髪なし正面レンダー、部位別正面ランドマーク・縦横比保持の重ね合わせ・最良候補保持。最大5回×100候補、既定16候補/回、最大2並列。95%は4部位最小スコアかつ最大点誤差0.10 IPD以下。写実承認とは別。髪生え際3制御は識別済み、可視生え際独立検出・回帰は未実装。原画/GLBはGitHubへ追加しない。
- 実試験：原画1536×1536、13形状制御の数値推定・適用、面積比0.8513236935、反転0、外部歯プローブ0。GLB 98,505,552 bytes、47 meshes、383,236 triangles、163骨、内部構造エラー0、Blender再読込3,328形状キースロット一致（最大誤差2.2545e-8、欠落0）。代理RMS 49.46→23.57pxは真の正面一致率ではない。ローカルMediaPipeなしのため精密検出・95%実測・実回帰は停止（diagnostic_only_no_landmark_score、合格/配置不可）。単体12件＋既存ランドマーク契約PASS。比較画像はLibraryに保存済み。詳細・再開コマンド・実測は `FRONT-FIT.md` と `front-fit-local-evidence.json`。
- 次工程：既存互換MediaPipe環境で実画像/実GLBの0回目精密検出、独立形状回帰の実行、髪で隠れた領域の信頼性・生え際用独立測定、目/鼻/口/顎の写実レビューと必要な基盤モーフ補強。原画1枚から見えない奥行きや後頭部を95%保証しない。実GUI/遠隔アップロード、LOD/Pixel 8aは未実装。Actionsは手動起動せず、[skip ci]でまとめて登録。base commit 925bf369d8b8f21aae23008d10a56421897e462e。


## 2026-12-29 V4精密ランドマーク実回帰・生え際独立処理・Actions接続（未承認）
- 前回2608821b931c5be909fb33d8991c4e3017c39b83から継続。MediaPipe 0.10.21を隔離環境に導入、実原画12842.webpとBlender 4.3.2実GLBレンダーの検出成功。R14共通実体未回収のため既存R12共通原本を使用（R14と偽称しない）。画像のみ入力、内部JSON、最弱部位優先の数値モーフ制御、実レンダー、縦横比保持の重ね合わせ、上限5回×100候補、2並列。今回使用量節約で5回×6＝30候補を実行。
- 16サンプル探索基準値91.7216%、各回最良92.9323→93.2707→93.7943→93.7943→94.7022%。最終64サンプルの実測92.8190%（64サンプル基準90.3632%）、目98.5865、鼻96.7025、口95.8617、輪郭92.8190%、最大点誤差0.11705 IPD。95%未達・承認不可。低サンプル選別の検出揺れを確認、今後の探索も64サンプルに統一（修正は単体検証済み、5回上限を超えた再回帰は未実施）。
- 生え際：13列の可視境界・3モーフ独立調整、遮蔽/左右不整合時に停止、髪なし顔スコア悪化時は不採用。原画の前髪で0/13列、観測不可。顔実回帰開始後に統合したため、生え際の実画像検出は別途実測、可視生え際画像での統合回帰は未検証。不可視形状の95%保証なし。
- GLB実体構造：47 meshes、383236 triangles、163 bones、エラー0、面積比0.6415333・反転0、Blender再読込3328キー/欠落0/最大誤差2.384e-8。原画・共通原本SHA不変。レビュー用26,059,504 bytes compact GLBは実効位置・全基礎属性・インデックス・テクスチャ・骨/逆バインド行列一致、未使用モーフ省略、原本/全制御版は別。ライブラリ保存：V4_precision_fit_comparison.png、V4_precision_fit_aligned_overlay.png、V4_precision_fit_review_compact.glb。詳細はfront-fit-precision-evidence.json（原画/GLBはGitHubへアップロードしない）。
- `.github/workflows/dev2-v4-front-fit.yml`：dev2-objects限定、明示起動のみ、画像/共通GLBのパス・SHA検査、読み取り専用ステージ、適合依存再利用、回帰生成・証拠回収。共通GLBは配置済みの構成変数を想定。公開repoへの原画/GLB送信は未実施、遠隔CI実起動未検証、旧ライン変更なし。単体24件＋ランドマーク幾何＋YAML/ブランチ制限PASS。詳細ACTIONS-FRONT-FIT.md。次は統一64サンプルで別途回帰許可・輪郭モーフ強化、可視生え際画像で検証、許可済みCI入力資産を設定して一括起動。正式配置・公開・LOD端末QAは未実施。


## 2026-12-29 エリンドル800区画・共通地形PBR接続（仮承認）
- 実データ800区画・8,640,000セル、共有辺1,534組/162,694標高点の一致をローカル検証。道路河川の元地表意味を保持し、既存標高不変。実セル地図と監査・素材インデックスをmap-studioに登録。
- ChatGPT生成9素材を512px WebPカラー/近似法線/近似粗さ計27枚に変換、圧縮後対辺色差検査とSHA256全27一致。既存草3枚を再利用し、10件を素材専用仮承認map_tileとして共通registryに追加。正式承認なし。上面8,640,000セルの割当成功、734区画は参照不足なし、66区画で流水/橋ASSY不足。2D端末保存・3D検査上面の材質別バッチ接続を実装し、単体5件と構文検査PASS。実ブラウザ/Pixel8a未検証。
- 次工程: 道路43,250セル中15度超19,108セルの平坦化と境界整合、橋・流水ASSY、崖側面/底面、地表ブレンド、植生配置、2D正本永続保存→3D歩行・LOD回帰→統合・公開。公開/Actions手動起動なし。旧ライン変更なし。詳細はdev2-modules/objects/map-studio/ERINDOR-800-SURFACE-MIGRATION.md。

### 2026-12-29 V4／画像のみ入力・顔の追加制御（局所検証）
- `dev2-modules/characters/mannequin/v4/image_to_glb.py` を画像1枚の入口に統一。保護された共通GLBは初回に設置し、元を変更せずハッシュ付き派生モデルを作成する。内部JSONはバッチ生成。CIの既存入口も接続、Actions未起動。
- 実際に取得できたR12共通GLBを基礎に、既存109＋追加71＝180数値制御（頭部・眉・耳・首・眼球等）。R14原本とは別物。47メッシュ、163骨、383,236三角形、構造エラー0。例示した追加制御8軸＋虹彩2軸は実GLBの形状キー／テクスチャへ反映したが、安全ガードにより形状変位は指定量の32.768%に抑制された。最大値での品質保証なし。
- 画像12842と12967の2入力で内部JSON・実GLBを別々に作成、各GLBをBlender 4.3.2で読み戻し3,546形状キー検査合格・元画像とモデルのハッシュ不変。原本保護。頭頂部を含むカメラ修正も実レンダー確認。30テスト合格。`face-input-ready-evidence.json` にハッシュ、実効値、非承認状態を保存。
- 制約：MediaPipeが当該実行環境になく依存取得も失敗したため、2件は明示的な古典的特徴の未採点診断のみ。実画像の目・鼻筋・口等の精度は不十分。精密ランドマーク・新設眉/虹彩の画像回帰・可視生え際・95%到達は未検証／未合格。隠れた耳・首・奥行きは中立を維持。採点回帰実行0回、旧履歴をリセットしない。次は正規検出環境で入力ごとの独立比較と上限付き回帰を検証する。旧ブランチ・原本・公開環境を変更せず。
