## 2026-12-30 最新設計統合・引継ぎ確定
- bc305e48: DETAIL-DESIGN.md 冒頭に最新の共通ボーンモーション正本・全第3層マスタ・T01〜T05/66工程・一括公開ゲートを統合。旧履歴は削除せず現行決定を優先。
- 60546969: DEV2-CURRENT-HANDOFF.md を現行実装SHA、CI、未完了、並列作業、公開保留に全面更新。古い「人物別GLB生成」「CI許可なし禁止」等の古い進捗表記と現行実行事実の混同を解消。
- 最新確認: 共通ボーンruntime QA run 52657382013 success。水泳検査GLB生成 run 52656889861 success。正式DEV2公開、Pixel8a実機、T01〜T05全受入、第3層2D保存連携は未完了。
- 次回再開は docs/design/DEV2-CURRENT-HANDOFF.md → DETAIL-DESIGN.md 冒頭 → 本CHECKPOINT → GitHub最新CI。実装と設計を区別し、正式公開は統合回帰後に一括。

## 2026-12-30 共通ボーンモーション方式への転換
- ユーザー確定: 人物別GLB複製より共通モーションマスタ→アクションマスタ→既存人物のボーンへ適用を優先。
- be27c187: dev2/objects/motion-master.json を新設し swim/swim_tread/dive の共通ボーンキーフレーム定義への参照を登録。222b7dc6: 対応テスト。
- 25eb4b13: action-master の3アクションに motionMaster/motionId を設定。f57598a5: 司令官の検査用モーション割当に swim_tread を追加。
- d38bc9e6: 3D歩行ビューアで既存rigのboneを使って THREE.AnimationClip を生成し、登録済み候補かつ人物割当・一時検査許可がある場合のみミキサーへ渡す。37e08cba: tread の一時検査許可。8211fdb3: 実行接続QA。
- 生成済みGLBアーティファクトは検査用のまま保持。人物別GLBを正式なモーション正本とはしない。写実審査・実ブラウザ/Pixel8a確認・正式公開は未完了。既存DEV/STAGE/PROD/MAINは変更しない。

## 2026-12-30 水泳候補GLB生成失敗の割り込み監査
- 初回 run 52656861108 は失敗。実ジョブログで bind_commander_physics_clips.py の必須 output/--report 引数欠落（shell の二重バックスラッシュ）を確認。b56705b9 で改行継続記号を修正済み。
- 修正版 run 52656889861 は再実行中。生成・検証・artifact成功の確認前に完了としない。正式DEV2公開は保留。
- 既存の Publish dev and stage playable previews は別SHA 42c7b8d0 で実行されており、今回の候補GLB公開とは無関係。旧ラインの変更・手動起動はしない。

## 2026-12-30 水泳実GLB生成・検査用Actions
- fe1df66d / b56705b9: .github/workflows/dev2-commander-swim-candidate-glb.yml を新設。既存司令官 master.glb のコピーへ bind_commander_physics_clips.py で swim / swim_tread / dive の実joint-backedクリップを追記し、元メッシュ/スキン/材質/バイナリ維持と3クリップの存在/チャンネルを検査、14日保持の未承認アーティファクトのみ保存。公開処理なし。
- 前回の人物割当・マスタ整合CI: 52656687030 / 52656708510 / 52656714113 success。正式承認・人物実表示・Pixel8a確認・第3層統合は未完了。
- 注意: 既存の Publish dev and stage playable previews ワークフローが別SHA 42c7b8d0 で動作中。今回の候補GLBワークフローは公開を行わない。既存ワークフローの実行/公開は別途監査対象。

## 2026-12-30 公開保留・水泳GLB生成工程の継続
- 方針: 第3層・地形/物理・水泳/潜水・2D保存→3D反映の統合回帰完了までDEV2正式公開を保留。検査用ビューアの検証と正式公開は分離する。
- 41400f60: bind_commander_physics_clips.py に swim_tread の実GLBキーフレーム追記処理を実装。元GLBのメッシュ/スキン/材質/既存アニメーション/バイナリを保持する既存ゲートを継続。バッチ未実行のため出力GLBは未確認。
- 63e71f7c: commander character-master に swim_tread requestedActions を追加。アクションマスタの candidateOnly=true/contactVerified=false は維持。
- c08ed228: qa/dev2-commander-swim-glb-contract.test.mjs、2fcc7876: qa/dev2-swim-release-gate.test.mjs。マスタ整合と未承認リリース防止の回帰。
- 前回の3D実行経路CI 52656298313 は failure（verify の node --test）。後続CI 52656317654 は success。失敗原因の詳細ログは未検証のため未解決として扱う。
- 未完了: GLB生成実行/アーティファクト確認、人物実再生、地形/第3層統合、Pixel8a実画面、正式公開。

## 2026-12-30 水泳3D実行経路に共通モジュールを接続
- 71559288: dev2/erindor-walk-prototype.html で swimFaceState（顔オフセットから呼吸判定）と selectSwimMotion（人物へ実割当された actionClips のみ選択）を実際の水泳分岐へ接続。既存の浮力・水中体力処理は維持。潜水/疲労は dive、停止は swim_tread が存在する場合、移動は swim。欠落クリップを歩行で代用しない。
- b6abf12c: qa/dev2-swim-tread-runtime.test.mjs を共通モジュール接続の回帰に更新。
- 残件: 実GLBクリップ書出しとGLB内クリップ検査、人物への登録・割当、実3D表示/Pixel8a、DEV2公開の反映SHA確認。実GLBを生成・公開したとは報告しない。

## 2026-12-30 水泳アクションの実行選択を接続
- f1269588: dev2/erindor-walk-prototype.html の水泳アクション選択を修正。潜水/疲労は dive、非移動時は実ロード済み swim_tread クリップがある場合だけ立ち泳ぎ、移動時は swim。実クリップが無ければアクションを停止し、歩行等の代用は禁止。
- 236fe598: qa/dev2-swim-tread-runtime.test.mjs に実行経路の静的回帰。
- 287b626c: dev2/ui/swim-motion-selection.mjs に純粋なクリップ存在ゲート選択関数。fc73f775: その単体テスト。選択関数は将来の統合用でありHTMLの選択は直接実装。
- 既存候補モーション定義とアクションマスタは未承認を維持。GLB書出し/実クリップ確認・実キャラクター割当・ブラウザ/Pixel8a実表示は未完了。公開済みとは扱わない。

## 2026-12-30 水泳・立ち泳ぎ・潜水の候補モーション並列追加
- 95bfa545 水面顔出し/潜水/再浮上回帰CI 52655693803 success。
- f587e0a6: animation-master-physics.mjs に swim_tread（立ち泳ぎ）と dive（潜水）の骨格キーフレーム候補定義を追加。既存 swim は維持。実GLB出力・品質承認ではない。
- 870f4b17: action-master.json に swim_tread の未承認候補アクションを登録。実GLB未確認のため contactVerified=false、candidateOnly=true、temporaryInspectionAllowed=false。
- e386de85: qa/dev2-swim-motion-master.test.mjs、121f5fb9: dev2/ui/swim-face-clearance.mjs、7ce5e527: qa/dev2-swim-face-state.test.mjs を追加。実際の顔オフセットに基づく水面位置・呼吸可否を検査する純粋関数と回帰。
- 残件: 実GLBへのモーションクリップ書出し・モーションマスタ登録・人物への実割当、2D/3D実行コードへの新規判定接続、顔ボーン実測、Pixel8a回帰、公開。既存浮力制御は変更せず。

## 2026-12-30 水面バタ足の顔出し・潜水・浮上回帰
- 現行 dev2/ui/terrain-dive.mjs の通常水泳の目標顔位置は waterY + 0.12m（avatarY=waterY-neckHeightM+0.12）。潜水操作中は水中へ、解除後は浮力で水面へ戻す。dev2/erindor-walk-prototype.html は顔の実装上の高さ faceHeight を使用して水中呼吸を判定。
- 95bfa545: qa/dev2-surface-swim-face-clearance.test.mjs を追加。通常水泳中の顔出し・呼吸回復、潜水中の顔没水・呼吸減少、潜水解除後の再浮上を数値回帰。
- 未完了: バタ足・立ち泳ぎ・潜水の実GLBクリップとモーション/アクションマスタ登録・人物割当、顔/鼻/口ボーン位置の実描画計測、Pixel 8a実画面確認。

## 2026-12-30 第3層800区画の正本棚卸しコード
- 9481ab77: dev2/objects/map-tiles/layer3-canonical-audit.mjs を追加。エリンドル800区画の layerStack 第3層 source=surfaceObjectPlacements を全件検査し、オブジェクト種類・登録/未登録・承認・要モーション・未割当を集計する。既存2D正本の変更はしない。
- 23534f3c: qa/dev2-layer3-canonical-audit.test.mjs を追加。実正本800区画の構造と欠落マスタ・割当漏れを検査。CI結果は別途確認する。
- 既存第3層連携CI 52655242082 / 52655246425 は success。実保存経路への接続、実GLBモーション・品質・公開は引き続き未完了。

## 2026-12-30 第3層の共通面配置とマスタ参照の連携
- d833e555 / 253ce417 の共通第3層マスタゲート CI 52655087339 / 52655093088 は success。
- 1c027173: dev2/objects/map-tiles/common-terrain-base/layer3-face-master-resolver.mjs を新規作成。既存 resolveProvisionalFaceInstances の仮承認/正式承認を保持しつつ、配置オブジェクトID、実GLBモーション、アクション割当の登録ゲートを重ねる。未登録・未割当を配置不可として返す。正本や2D保存は直接変更しない。
- adea1819: qa/dev2-layer3-face-master-resolver.test.mjs を追加。草の未割当拒否、検証済み風揺れアクションで仮承認2Dのみ許可、未登録オブジェクト拒否をCIへ接続。
- CI 52655242082 / 52655246425 は記録時 queued。公開プレビューの42c7b8d0はDEV2最新SHAではない。
- 残件: 実2D保存経路への接続、全第3層登録棚卸し、実GLBモーション作成と登録、3D描画、実機、DEV2公開検証。

## 2026-12-30 第3層全件・66工程の実行順序と共通登録ゲート
- d833e555: dev2/objects/map-tiles/layer3-placement-gate.mjs を追加。第3層オブジェクトID、アクションID、検証済み実GLBモーションID、承認状態、座標を配置前に検査する。静的物体は不要なモーションを強制しない。
- 253ce417: qa/dev2-layer3-placement-gate.test.mjs を追加。未登録オブジェクト/アクション、未検証GLB、未承認正式配置、草の必須モーション、静的岩の許容をCI回帰。
- 既存CI: 花 52654795039 success、岩 52654802117 success。静的テスト成功であり写実・実表示の合格ではない。
- **66工程実行順序**: A01〜08全マスタ・正本監査→B09〜16森/草/樹木、C17〜26柵/破壊、D27〜36転落/実モーション、F49〜58街道/ガードレール、59〜66花・岩・第3層全件を独立並列→E37〜48登録ID・実GLB・2D正本保存・3D反映・CI・Pixel8a・公開。Eは各系統の合格品から検証し、全体公開ゲートは依存完了後に実施。
- **未完了**: 共通ゲートの実際の2D保存/3D配置経路への組込み、全オブジェクトの棚卸し・マスタ補完、実モーション生成/割当、PBR写実品質、物理/破壊、実ブラウザ・実機、公開SHA照合。未完了を完了扱いしない。

## 2026-12-30 第3層全オブジェクト・モーション登録必須（66工程に横断適用）
- 第3層の対象を花・岩だけに限定しない。草・花・低木・樹木・岩・小石・倒木・柵・ガードレール・街道付属物・泡・飛沫など、共通地形ベース第3層に載る**全立体配置物**を対象とする。新規種類も同じゲートを通す。
- 必須順序: 第3層配置物を全件棚卸し→実GLB/LOD/材質/衝突/品質・承認状態の照合→オブジェクトマスタ登録→必要な動作の実GLBクリップ生成・モーションマスタ登録→アクションマスタへの紐付けと実体割当→第3層への登録ID参照配置→2D正本保存→最適化→3D反映→CI/実画面回帰。
- 風揺れ（草・花・樹木）、破壊（岩・柵）、流水/飛沫など動作が必要な対象はモーション/アクションマスタ経由。静的な岩など動作不要なものに架空のモーションを強制しない。音源が必要な場合は音源マスタも必須。
- オブジェクト未登録・実モーション未登録/未割当・承認状態不整合のまま配置しない。仮承認配置と正式承認配置は分離し、仮承認を正式と偽らない。既存3層の正本構造・800区画階層は維持。
- 66工程の59〜66は花・岩の個別工程として残し、この共通第3層全件ゲートをAのマスタ監査、Bの森、Cの柵、Fの街道、59〜66の全工程に横断適用する。現時点は設計・工程規則の登録であり全件実装済みではない。

## 2026-12-30 花・岩の独立並列監査とCI回帰
- 花: bcd9f990 で qa/dev2-flower-master-regression.test.mjs を登録。FIELD_WILDFLOWER_WHITE_V1 / YELLOW_V1 / PURPLE_V1 のオブジェクトマスタID、candidate.glb、candidate.jsonのID一致、approved=false / active=false を検証する。
- 岩: 4a18b1bd で qa/dev2-rock-candidate-regression.test.mjs を登録。NATURE_REBUILD_ROCK_REVISION の near/mid/far GLBと候補メタデータ、正式承認の非迂回を検証する。現行 dev2/objects/registry.json には同岩候補の正式登録を確認できず、候補存在を登録済みと偽らない。
- これは66工程の59（資産・登録照合）と61（LOD存在確認）の一部。写実合格、岩の破壊、花の風揺れ実モーション、2D保存→3D反映、実画面確認は未完了。
- 旧DEV/STAGE/PROD/MAIN/OWと既存地形ベース第1〜3層は変更していない。

## 2026-12-30 66工程への追加確定：花・岩（59〜66）
- 既存58工程（共通マスタ、森、柵、斜面転落、街道、統合・公開）に、花・岩の8工程を追加し、合計66工程として管理する。既存工程の番号と定義は維持。
- 59 花・岩の既存GLBとオブジェクトマスタ照合（候補・仮承認・正式承認を区別）。
- 60 花・岩のPBR/UV/写実品質改善。
- 61 近・中・遠LODとインスタンス最適化。
- 62 花の風揺れ実モーションをモーションマスタ登録、アクション割当（直接再生禁止）。
- 63 岩の質量・摩擦・面衝突・支持面を材質/物理マスタへ登録。
- 64 岩の破壊アクション・実モーション・破片・同期音源を各マスタへ登録し割当。
- 65 森・街道・草原・崖の共通ベース第3層に登録済みIDで配置、2D正本保存→3D反映。
- 66 表示・衝突・破壊・モーション・負荷・CI・公開SHAの回帰検証。
- 既存候補確認: FIELD_WILDFLOWER_PURPLE_V1/WHITE_V1/YELLOW_V1、P1_BOULDER/ROCK_CLUSTER/SMALL_STONE等LOD、NATURE_REBUILD_FLOWERMEADOW_REVISION/ROCK_REVISION。GLBの存在は正式登録・品質合格・3D反映を意味しない。
- 森・柵・街道・花・岩は依存関係のない生成/監査を並列化。登録IDのない直接配置、実GLBのないモーションを完了扱い、旧DEV/STAGE/PROD/MAIN/OW変更は禁止。
- 状態: 工程定義追加のみ。59〜66の実装・CI・公開は未完了。

## 2026-12-30 森・街道・柵の独立並列ゲート実装
- 街道・柵既存回帰 CI 52654327081 success。仮承認柵は正式配置禁止を維持。
- 2bf05ee9: dev2/objects/map-tiles/road-master-gate.mjs に街道ID・路面材質ID・第3層オブジェクトIDの登録検証、正式使用時の承認ゲートを実装。登録済み正本へ勝手に追加・上書きしない。
- 83de51b7: qa/dev2-road-master-gate.test.mjs に未登録ID・未承認街道拒否のCI回帰を追加。
- 6a586d15: qa/dev2-forest-registry-gate.test.mjs に既存植林ビューアの参照経路の静的回帰を追加。これは実GLB描画・FPS検証ではない。
- 3系統のCI 52654444313 / 52654450988 / 52654455454 は記録時 queued。CI合格確認と実ブラウザ検証が残る。
- 未完了: 街道ASSY第1〜3層の実マップ保存/表示、柵の破壊マスタ/実モーション/音源、森の実描画と負荷、転落実GLBモーション割当、DEV2公開SHA照合。

## 2026-12-30 街道・柵の既存資産監査とCI接続
- 既存 dev2/objects/map-tiles/road-guardrail-assy.provisional.json は ERD_ROAD_GUARDRAIL_ASSY_V1、sourceAssetId FIELD_GUARDRAIL_HEWN_MODULAR_V2、designPitchM=2.4、approved=false、registeredForProduction=false。**正式登録済み・実マップ配置済みとは扱わない**。
- road-guardrail-placement.mjs は approvedOnly=true で未承認配置を拒否し、仮配置は provisional_only として返す。既存正本と承認状態を改変しない。
- コミット 8f0195da: qa/dev2-road-guardrail-regression.test.mjs で既存の道路柵配置・曲線追従・診断テストを DEV2 object master CI に接続。CI結果待ち。
- 斜面着地判定コミット de391f41/08b80440/e5c0d9f7 のCI 52653885135/52653921084/52653939121 は成功。ただし実モーションマスタ登録・実画面での転がり動作は未完了。
- 次の実装ゲート: 街道マスタID→第1層道路形状→第2層登録PBR→第3層登録済み柵/植生のID参照、2D正本保存→3D反映。未承認柵を自動的に正式配置しない。実GLB品質・破壊・音源・モーションは別途マスタ登録と実体割当が必須。

## 2026-12-30 T04/T05 CI成功・共通ベース物理のCI拡充
- T04/T05統合回帰 CI 52653270563: success。verify job の node --test qa/dev2-*.test.mjs 成功を確認。対象は崖・落下・着地・泳ぎ・浮力・呼吸・溺死のモジュール結合テスト。実ブラウザ動作の保証ではない。
- cf8db63d: qa/dev2-base-contact-regression.test.mjs を追加。面法線カプセル判定、急斜面、材質別摩擦、滑落・支持喪失・空中速度の既存単体テストを DEV2 object master CI に登録。
- 共通ベース物理拡充CI 52653427105 は記録時 queued。結果確認と失敗時修正が必要。
- 未完了: ブラウザでの3D連続動作・実GLBモーション・Pixel 8a操作、公開ラインSHA照合。公開系は 42c7b8d0 のプレビューが待機・実行中であり DEV2最新版公開成功とは扱わない。

## 2026-12-30 T04/T05 統合回帰のCI接続
- コミット f225714f: dev2/ui/terrain-fall-swim-e2e.test.mjs で崖の支持喪失→自由落下→着地/HP減少、海面進入→浮力/海底接触、連続潜水30秒→溺死、浮上→呼吸回復、浅瀬泳ぎ禁止を一連の回帰に追加。
- コミット af75b777: qa/dev2-terrain-fall-swim-e2e.test.mjs を追加し、既存 .github/workflows/dev2-object-master.yml の node --test qa/dev2-*.test.mjs に自動参加。既存workflow定義は変更しない。
- 直前修正 82db0c9f / ea1143df はマスタ検証CI 52653047393 / 52653096162 成功。
- 今回の統合テストCI 52653270563 は記録時 queued。成功を確認するまでT04/T05受入完了としない。実GLB再生・Pixel 8a実画面・公開SHAの確認も未完了。

## 2026-12-30 DEV2 共通ベース物理・落下接続（実装済／実画面未検証）
- 対象: dev2/ui/base-contact-physics.mjs, dev2/ui/terrain-capsule-physics.mjs, dev2/erindor-walk-prototype.html, dev2/ui/base-contact-physics.test.mjs。
- 共通地形の面法線をカプセル判定に渡し、急斜面進入阻止、登録済み地表ID別の暫定摩擦、斜面重力による滑落、崖縁の支持喪失、空中への水平速度引継ぎを実装。既存の800区画・3層ベース・2D正本は未変更。
- 追加修正: 82db0c9f（崖からの離陸直後に垂直速度の符号へ依存せず空中判定）、ea1143df（着地と泳ぎ移行時に滑落慣性を解除）。
- 直近確認: CI 52652849093（1d8215e9）は成功。今回の後続CI 52653047393/52653096162 は確認時実行中／待機中。これはマスタ検証であり、実画面・Pixel 8aの物理回帰合格ではない。
- 未解決: 滑落→自由落下→着地・水面進入のE2E、浮力/溺死の連続回帰、崖の側面衝突、材質係数の実機調整、公開ワークフローと公開SHA照合。公開系にはキャンセル履歴があり成功未確認。
- 次: まず既存CI結果・ビューア構文・実GLBモーション・水中遷移を検証し、阻害バグを優先修正。全T01〜T05の受入確認まで完了扱いにしない。

# SILVER REIGN DEV2 CHECKPOINT — マップ・アクション・物理（2026-12-30 JST）

## 2026-12-30 地表シームレスPBR v3 候補（公開前）
- ユーザー要求: エリンドルの草原・森林床・草岩混合・崖岩肌の地表テクスチャを写実化し、区画/UV反復の継ぎ目を目立たなくする。
- 作成: 4種類×albedo/normal/roughness = 12枚の512px WebP候補を会話添付 `erindor_seamless_pbr_v3.zip` に出力。カラー画像の左右/上下の対応端ピクセル差平均は4種とも0.0。法線は周期差分から生成。これは端点一致の静的検査のみであり、反復模様、異素材境界、PBR写実品質の合格を意味しない。
- 第1層（共有頂点・衝突）は不変。第2層の登録済み素材 `DEV2_SURFACE_FOREST_GRASS_V1`、`DEV2_SURFACE_GRASS_ROCK_V1`、`DEV2_SURFACE_CLIFF_SLOPE_V1`、`DEV2_SURFACE_GRASS_SOIL_V1` の置換候補。元画像を保護して新規v3素材として仮登録すること。承認前の直接上書き・公開はしない。
- **未完了**: WebPのGitHubバイナリ登録、registryのパス更新、地表境界ブレンド、実機画面回帰、CI/公開。GitHub上の表示素材は未変更。GitHubに登録できるまで公開済みと報告しない。


## 2026-12-30 樹木軽量化 1/3 試行（最新）
- ユーザー指示「木関連の解像度とポリゴン両方を1/3」に対して、既存歩行ビューアの登録済み樹木GLB読込時にのみ軽量化する試験実装 `4b067cf5` を追加。
- テクスチャ: GLB内のbaseColor/normal/roughness等をcanvasに縮小し縦横寸法を各1/3（画素数は概ね1/9）。元テクスチャは変更しない。
- メッシュ: Three.js SimplifyModifierで頂点を約1/3にする試行。**三角形数が厳密に1/3になる保証はなく、各GLBの実ポリゴン数計測は未実施**。簡略化に失敗したメッシュは元形状を使用し警告。描画モデルはURL単位でキャッシュし、2D正本47,700候補・登録ID・配置・衝突は変更しない。
- JS構文の静的パース成功。GPU負荷・初回簡略化時間・葉の見た目・実ブラウザ/Pixel 8aは未検証。元GLBファイルは保護。**この変更のCI・公開は未起動**。実計測で起動遅延や形状欠損があれば、オフラインLODバッチへの移行が必要。
- 先行公開 #1188 `52596304733` は確認時success（今回の1/3軽量化を含まない）。


## 2026-12-30 緊急修正：植林起動負荷・地表PBR表示品質（最新）
- 障害: Publish DEV2 #1187 `52594550428` はモバイル実ブラウザ検証が120秒でタイムアウト。初回スクリーンショット8秒の失敗多数、Playwrightターゲットが閉じられた。旧実装は樹木候補47700を全域で初回処理後768m表示制限する構造。植林起因の正確な時間内訳は未計測。
- 対策（`dev2` コード登録済み）: 第3層正本3010サイト/47700候補はそのまま維持。GLBインスタンス生成は近接240mの区画だけ120ms間隔で遅延実行、440mで描画バッファ破棄。未登録GLB・正本外配置は不可。SHA `b18929dd` とパス修正/静的構文検査 `28fba6cc`。
- 地形の**第1層は形状/衝突**でありテクスチャは**第2層**。登録PBRのテクスチャサンプリングをtrilinear mipmap/異方性8/法線強度0.85に改善。登録テクスチャ画像の画素・原本品質は変更していない。
- 回帰テストを `dev2/tests/terrain-density-and-landing.test.mjs` に追加 `b9d5385a`。JSモジュール静的構文パース合格。**Nodeテスト実行、実ブラウザ動作、Pixel 8a性能、公開は未確認**。CI起動禁止（ユーザーの明示許可待ち）。公開workflowの再変更なし。
- 次: テスト実行、近隣植林の画面確認、移動時読込/アンロード、テクスチャ斜視検査、CIと公開の成功検証を許可後に実施。高解像度のPBR原画像生成・登録は別の未完工程。
- 最新詳細は [DETAIL-DESIGN.md](DETAIL-DESIGN.md) の冒頭記録と [DEV2-CURRENT-HANDOFF.md](DEV2-CURRENT-HANDOFF.md)。下の古い進捗は履歴として残す。


## 2026-12-30 最新引継ぎ・差分CI方針（前回記録より優先）
- 最新の再開入口は [DEV2-CURRENT-HANDOFF.md](DEV2-CURRENT-HANDOFF.md)（更新 `2eadf0a9`）。必ず最新詳細設計→CHECKPOINT→基本設計→正本/実装を読んでから着手。
- 第3層植林候補4770→47700（`71bb23f5`）、着地貫通対策（`5d1011a2`）、UI重なり対策（`3cd88e34`）、回帰テスト追加（`3d5eff58`）を統合済み。実表示・実機・テスト実行は未確認。
- Publish DEV2 #1185 run `52592072932` は最終確認時 in_progress。結果と公開revisionを再取得すること。
- 次はデイン制作。差分・依存先のCIに最適化し、独立領域の重いCIを省略。設計・正本整合と公開最小スモークは必須。**ワークフローへの差分CI実装は未着手**。
- 下記に残る過去の「植林144本」「T01〜T05全受入0/5」等は当時の記録。最新実装と正式受入は混同せず、現在値を毎回再計測。


## 2026-12-30 公開・実ブラウザ検証の確定記録（T01〜T05）
- **DEV2検査公開成功**: 公開run 52588799960 / job 162724579599 success。公開repo head 3018b75b66bedd2aa2630574c72b86b07d3ee0b4。統合配信原本 3a84ad9d297763d2556cf35d499634305d3f74bb。開発対応 3091a85d552b77556e5c18f32e1e7c9574a7cf28。
- 公開CIの静的ゲート、実Chromiumの移動4方向・カメラ回転・レーダー近遠・2D復帰、既存アクション管理のポーン実クリップ fall/land/down/recover/swim/dive/drown、フィールド泳ぎ実クリップ、潜水→浮上呼吸リセット、30秒溺死実クリップがすべて成功。初回のレーダー失敗run 52587825624から再検査で解消。物理入力間隔160msをCDPタイムスタンプで与え、製品側900ms閾値は維持。
- Pages deploy および公開SHA256一致（31ファイル）成功。公開URLを別途GETし source-revision.txt、action-management.html、world-management.html、erindor-walk-prototype.html、characters/commander-motion-report.json 全5件HTTP 200、revisionは3a84ad9d297763d2556cf35d499634305d3f74bb。公開GLB SHA256 fdc25aafaa1bd794a764a5ee9f84ed0d507e413749de3c9403ce81b9ef7790b7（原本51クリップ＋候補5、326 joints）。新画面追加はせず既存アクション管理へ割当。
- **受入は依然0/5正式完了（検査公開は成功）**: 独立崖側面/河床/海底など実形状正本、面別2D保存完全連携、横方向/第3層オブジェクト衝突、登録遠景LOD、砂浜/崖/区画境界の実地シナリオ、モーション接地・見た目の品質承認、Pixel 8a実機検査は残。高さ場のカプセル支点検査は近似。候補の水中・斜面除外は診断に記録し保存データを勝手に改変しない。768m近景ストリーミングは暫定最適化で正式LODの代替ではない。
- 正規公開URL: https://yamadayoshitaka.github.io/hai-gin-rpg-dev2/action-management.html / erindor-walk-prototype.html / world-management.html 。公開結果 https://github.com/yamadayoshitaka/hai-gin-rpg-dev2/actions/runs/52588799960 。文書記録だけの後続コミットは公開コードrevisionと混同しない。旧環境・マネキン原本・2D配置正本には変更なし。


## 2026-12-30 公開CI追加実測・レーダー回帰再修正（T01〜T05暫定候補）
- 公開 run 52587825624 / job 162721217875 は失敗。GLB生成・静的ゲートは成功。実Chromiumの方向・カメラ操作7段階合格。レーダーイベント2回受信、間隔1504.8msのため900msのダブルタップ条件未達。前回20088.5msから改善したものの、逐次CDP呼出しの処理待ちを実際の入力間隔と混同していたため、試験入力に物理時刻0/40/160/200msを明記。900ms閾値は緩和せず、マルチタッチ時リセット、時刻逆行拒否を追加。再試験・実機結果待ち。
- 実CI計測: 14,921→487描画呼出し（96.7%減）、13,775,430→2,938,854三角形（78.7%減）。SwiftShader 17 FPSでありPixel実測ではない。登録PBRの実12画像と2樹木GLBのGit blob照合、追加単体を含む44/44合格。
- 第3層保存元の配置は変更しない。水中・急傾斜で除外した候補数をDOM診断に出す。独立崖側面・第3層立体衝突・遠景登録LOD・面別2D保存完全連携の正式受入は未完了。検査候補と正式版を区別。実アクションボタン、潜水25/30秒、公開revision、端末確認もまだ合格扱いしない。
- 次回公開は同じ正規のpublish-dev2のみ。別のPagesデプロイは削除済み、旧URLの互換転送を維持。

現行仕様は [DETAIL-DESIGN.md](DETAIL-DESIGN.md) D2-01〜07。ここは実装・CI・公開状態のみ。前回チェックポイントの未確認値を現行実績として引き継がない。

## 現行改修の進捗
**T01–T05 全受入 0/5。** 部分実装は存在するが、実画面・物理・登録・公開までの合格は未達。
| 工程 | 実装状態 | 未解決/次に確認 |
|---|---|---|
| T01 第1層 | 800配置と共有格子・歩行接続候補あり | 正本の実形状・衝突・砂浜/崖/河床/海底の完全一致、異なる旧寸法仕様との版照合 |
| T02 接続面 | 共有格子あり、接続調整候補 | 実面・境界法線・衝突・双方向歩行の受入 |
| T03 非埋没 | 高さ/三角形判定候補あり | カプセル連続衝突・壁/崖/境界の実検査 |
| T04 落下 | 物理・候補動作のコードあり | 既存ポーン割当・実GLB再生、重力/支持/落下/着地/ダメージの一体検証 |
| T05 泳ぎ | 水泳/潜水/体力候補コードあり | 実バタ足・溺死クリップと人物割当、25/30秒仕様への共通実装統一、岸/浮力/疲労の実検査 |
| 第2層 | 800上面割当・材質別名追加あり | 4材質IDの登録対応・正規PBR実ファイル適用。ビューア側createTerrainMapsの独立生成はなお要是正 |
| 第3層 | 登録/配置候補・植林下書きあり | 面別2D正本の永続保存、接地・LOD・インスタンス、負荷最適化・実表示 |
| 座標r26・公開 | 一部操作E2E通過、直近公開失敗 | レーダータッチ回帰、性能を修正して同一revisionで実表示 |
| 道路/植林/破壊 | 従来の生成・候補・実GLB検査履歴あり | 本線復帰はT01–T05優先受入後。正式保存・正式品質承認未確認 |

## GitHub実測（今回確認）
- 開発HEAD（文書更新前）8a0570ee0e29adc929f08a1cc272aafad06dce83、統合HEAD d3d3072709e720d99dc09ed52210a01a38bcae1b。
- 統合 animation QA [52580340887](https://github.com/yamadayoshitaka/hai-gin-rpg/actions/runs/52580340887) success。PR #1214、統合コミット 6a3614e947e47c09b74357b27c9e24626c94429c。単体/結合コード試験の成功は実ポーン・実モーションの合格ではない。
- 公開 [52580592660](https://github.com/yamadayoshitaka/hai-gin-rpg-dev2/actions/runs/52580592660) failure。3D初期化で ERD-L-0001 上面素材未登録。統合d3d30727で4件の素材別名を追加したがPBR/設計準拠は未検証。
- 最新公開 [52582020309](https://github.com/yamadayoshitaka/hai-gin-rpg-dev2/actions/runs/52582020309) failure、公開repo head e6dd0c512e2ce094fe4977abd3d675c53b43e9cd、job 162701103579。前段静的検査後「Real mobile-viewport 3D control regression before publishing」で停止。walk-browser-smoke.mjs:106 の waitForFunction 8秒 timeout、スクリーンショットも複数timeout。失敗時HUD: 17 FPS、地形15/15、14,921描画呼出し、13,775,430三角形、モデルready、レーダーtouch interval 20088.5ms、近距離表示のまま。高負荷と入力遅延の関連は原因候補（まだ断定不可）。Pages更新成功なし。これはCI環境の値でPixel 8a実測ではない。
- 過去の既存公開成功は現在のコードが配信された証拠ではない。別の骨格検査ページの成功は既存アクション管理再生の成功ではない。
- 実ソース監査: dev2/erindor-natural-base-placements.json blob de07e36b7ce49da3dafae77205dcea89b71f3078（800配置、41×21、高さ場prototype）。歩行HTML blob 390387dc8bd4bd239e5b7a58436aa180a1ac92ff は createTerrainMaps/stepWaterVitals をimport。water-vitals.mjs は呼吸30秒後ダメージ、swim-survival.mjs は25秒超から減少・30秒死亡。歩行側に設計不一致あり。既存 action-management.html と追加 animation-master.html 両方存在。
- 今回は設計書・引継ぎ・運用規約の整合のみ。ゲーム、GLB、テクスチャ、2D配置、公開workflow、過去の承認、マネキン原本は変更しない。Actionsの手動起動・公開成功の主張なし。

## 具体的な次作業
1. 既存アクション管理でポーン選択 → 実クリップ割当 → ボタンで泳ぎ・落下等を再生する経路を調査・修正・実表示。重複画面に逃げない。
2. 同時に、800区画の面別三層と歩行runtimeの入出力、実形状/衝突の差異、描画負荷14,921 callsの発生箇所を監査。現在の版を変更せずT01/T02→T03。
3. 正規クリップを割当後、T04/T05の物理を同じ判定面に接続、25/30秒の規則を一つに統合。QA01–13の設計準拠ゲートを実装/実行。
4. 既存の統合→公開ルートで最新revisionの実画面まで検証、失敗は原因修正して再検証。公開画面URL・run/job・SHA・結果を記録する。T01–T05の受入後に道路・植林・破壊の残工程へ戻る。

## 2026-12-30 T01〜T05 実装・検査スナップショット（追加）
- 上記の前回0/5受入状態に対し、T01〜T05全ての改修候補を実装（詳細設計追記）。ローカル42/42回帰合格、実女司令官GLB生成・原本保護・56 clips構造検査合格。実画面品質と全工程受入はまだ0/5。公開CI/公開URL/Pixel実機は未確認。
- 動作候補は既存アクション管理へ統合。公開中の前バージョンを新実装の公開と誤認しない。次は既存publish-dev2で実GLBハッシュ・実ボタン・場内水泳/潜水・溺死および方向制御を検証。

---
## 過去チェックポイント（当時の状態、正本にしない）

# SILVER REIGN DEV2 CHECKPOINT
更新: 2026-12-29。ここに記載したCI状態は確認時点のスナップショット。次回は必ずGitHub最新値で更新。

## 最優先
割り込み: 落下・着地・ダウン・起き上がり・泳ぎ・体力消耗・溺死。完了まで道路/植林より優先。座標・レーダー反転は次の高優先回帰。

## 状態
| 対象 | コード/定義 | 自動検証 | 公開/実表示 |
| --- | --- | --- | --- |
| 落下・着地・ダウン・回復 | 実装済み | モーションGLB CI確認待ち | 未確認 |
| 泳ぎ・体力・溺死 | 実装済み（暫定） | GLB CI確認待ち、専用テスト未実行確認 | 未確認 |
| 座標r26 | 共通計算・テストあり | 実機回帰未確認 | 未確認 |
| 道路3層・ガードレール | マスタ・生成コードあり | CI 52522027798 失敗: numpy不足 | 未反映 |
| 材質破壊 | 定義のみ | 実破壊未検証 | 未反映 |
| 植林144本/24区画 | 仮配置のみ | 正本未保存 | 未反映 |
| オブジェクトマスタ | 登録済み | CI 52522204032 成功 | 実表示未確認 |

## 最新確認
- モーションCI run 52522204021: 確認時 in_progress（コミット93ccc5ce）。後続で必ず成否を確認。
- オブジェクトマスタCI run 52522204032: success。
- 道路CI run 52522027798: failure、GLTF exporter ModuleNotFoundError: numpy。
- 道路候補コミット 9f294e7d、材質仕様 5dd10f9c、道路/破壊マスタ ec654740、泳ぎマスタ 4df42af1、泳ぎロジック bb1b8ab2、モーション構文修正 93ccc5ce。

## 次の具体作業
1. モーションCIログ確認→失敗時その場で修正→再検証。
2. 泳ぎ/溺死と落下/着地の状態遷移をビューア・テストで検証。
3. r26北南・レーダー・カメラ同期の実表示回帰。
4. 道路CIのBlender numpy問題を解決し、候補GLB生成・検証。写真品質PBRと破壊物理はその後。
5. 2D正本保存→3D反映→公開の実測証拠を記録。

## 運用
進捗報告では完了/実装済未検証/未着手、割り込みバグ・残件、CI番号・コミット・公開状態を毎回表示。チェックポイントを更新せずに作業完了扱いしない。


### 2026-12-30 DEV2 街道・ガードレール動的ストリーミング（CI合格）
- 対象: `dev2/erindor-walk-prototype.html`、`qa/dev2-road-guardrail-lod-assets.test.mjs`、`qa/dev2-guardrail-stream-regression.test.mjs`。
- 既存正本: `dev2/erindor-stage-road-network.json`（86ステージ・105街道）、登録済み `FIELD_GUARDRAIL_HEWN_MODULAR_V2`、800区画共通ベース。未承認・仮承認の区別は維持し、正式承認と誤記しない。
- 変更: 登録済みガードレール候補を道路座標から生成し、プレイヤー周囲120mから距離順最大96件を描画。移動8m以上で表示インスタンスと第3層衝突判定を同じ候補集合から再構築。森林の衝突ランタイムは維持。横桟は実アセット長2.4mを超えないサンプリング。
- 変更コミット: `5408eb2b` → `88bb8cc4` → `9713fb22` → `d9814332` → `92d755f4`。回帰テスト構文エラーを修正。
- 自動検証: GitHub Actions `52763162241` 成功（コミット `92d755f4`）。これはソースと自動テストの成功であり、公開画面・実機性能の合格を意味しない。
- 未解決: MAINの `dev2-publish.yml` はMAINの `dev2/` を復元Pagesへコピーするため、DEV2ブランチの成功コミットが自動公開されない。MAIN/旧系変更禁止を維持。公開経路確立、公開コード照合、Pixel 8aで移動・表示・衝突・負荷を検証する。


### 2026-12-31 DEV2 欠落回帰復元・安全公開ゲート
- 原因: 検証CI `52868225716` で第3層森林・街道ガードレール・泳ぎアクション・共通モジュールの登録欠落を確認。前回合格版 `92d755f4` を比較元とし、新規カメラ・モデル正規化を保持して必要な差分だけ復元した。
- 実装: `dev2/erindor-walk-prototype.html` に登録森 `ERD_FOREST_TEXTURE_CLUSTER_V1`、動的ガードレール、正本ベース所有の第3層接触ランタイムを復元。新規葉シルエット・三人称初期11m／最短8m・人物1.7m正規化は維持。コミット `83fe5730`。
- マスタ: `dev2/objects/registry.json` に軽量森林と暫定ガードレール柱／横桟の衝突IDを復元 `54f96ff8`。アクションマスタで `swim_tread` および `swim`/`dive` motionIdを復元 `7653ae61`。いずれも正式品質承認扱いにしない。
- 2D正本: `dev2/erindor-natural-base-placements.json` の800共通ベースにある3010植林配置を旧来の軽量マスタIDに戻し、ベース形状・表面・配置位置は一切変更していない。コミット `9d8abe36`。
- 共通コード: 欠落していた `layer3-canonical-audit.mjs`、`layer3-face-master-resolver.mjs`、`road-master-gate.mjs` を合格版から復元 `e532013c`／`573d3980`／`5a8a90e9`。攻撃3クリップの共有モーション長0.85/0.9/0.75秒を復元 `65d42ebc`。
- 回帰予防: `qa/dev2-restored-forest-road-contract.test.mjs` で森林3010件・登録ID・ガードレール衝突ID・動的描画・三人称カメラを検証 `17207915`。公開ワークフローは対象コミットの全DEV2 QA合格を必須とし、公開後のGLB・HTML・registry・2D配置JSONを照合 `4dee3103`。
- CI: `52870444281` **SUCCESS**（復元と新規回帰テストを含む）。公開ワークフロー `52870444319` は結果未確定。公開成功と実機表示の合格は区別し、公開成果物確認まで完了とはしない。
- 旧DEV/STAGE/PROD/MAIN/OW、別ラインのマネキン開発には変更なし。今後も正本と検証を外して表示側へハードコードしない。


### DEV2 先祖返り抑止アーキテクチャ v1（2026-12-31）
- 発端: 複数チャットからのDEV2差分上書きにより軽量森林、街道・ガードレール、第3層接触、泳ぎモーション、三人称カメラが先祖返り。最新復元CI `52870444281`（72件成功）、公開CI `52870444319`（成功）。
- 正本契約: `dev2/contracts/runtime-safety-v1.json`（`10c3cc2c`、追加保護 `16340055`）、`scripts/dev2-regression-lock.mjs`（`47de964c`）。2D世界800区画・軽量森林3010件・道路105区間、登録済み森林・ガードレール・材質衝突、3つの泳ぎ系候補アクションと実クリップ、3人称カメラを照合する。正本IDと重要値はスクリプト側でも固定し、契約ファイルだけの緩和を拒否。
- 並行統合保護: `.github/workflows/dev2-integrate.yml`（`5dd81402`）で統合前後の全回帰と正本チェック、保護ファイル差分ゼロ検査、HEAD鮮度照合、非強制push。独立モジュール取り込みでは共通マスタを上書きさせず、変更は別レビュー単位とする。
- CI: `.github/workflows/dev2-object-master.yml`（`40d18003`）は全DEV2 push/PRで契約と全DEV2回帰を検査。`qa/dev2-ancestor-reversion-mutation.test.mjs`（`0b7df3b0`）は一時複製上で6種の先祖返りを意図的に再現し、全拒否を確認。CI `52871565619` 成功。
- 公開: `.github/workflows/dev2-branch-publish.yml` に契約＋全テスト、公開物照合、出典SHAを適用。`scripts/dev2-release-freshness.mjs`（`64645f84`）は最新DEV2との関連コード差分を検査し、ランタイムの古い配信を拒否。文書だけの変更は誤ってキャンセルしない。
- 変更管理: `.github/CODEOWNERS`（`7fbbf406`、追記`2b916099`）、`docs/design/DEV2-REGRESSION-PREVENTION.md`（`bf1908d8`）。旧DEV/STAGE/PROD/MAIN/OWとマネキン並行ラインには変更しない。
- 残課題: DEV2ブランチは実測`protected:false`であり、アプリ連携ではGitHub branch ruleset書き込み手段なし。GitHub所有者がPR必須・DEV2検証チェック必須・強制push禁止／削除禁止をルール設定するまで、**直接push自体は絶対には禁止できない**。設計/公開の安全ゲートと、GitHubブランチ保護の組合せが必要。ルート`data/map-studio/objects.json`とDEV2専用registryの正本体系は別管理のため、統一は別途移行要。

## DEV2統合メニューとマネキン生成UIの統合（2026-12-31）
- 正本メニュー: `dev2/index.html` のみを公開入口とする。元の `dev2-objects/dev2-menu.html` から「人物モデル作成」を移植し、世界管理 `world-management.html`、3D歩行 `erindor-walk-prototype.html`、オブジェクト一覧等の入口を維持。メニュー統合 `15283f78`。
- マネキン生成UI: 開発ブランチ `dev2-objects` の `character-model-creator.html`, `character-model-creator.mjs`, `character-model-preview.html`, `model-creator-api.mjs` を統合ブランチの `dev2/` へ同一内容でコピー。元のマネキン開発ブランチ・モデル原本・GitHub Actionsは変更しない。外部の非公開 `hai-gin-rpg-model-jobs` に接続する機能であり、バッチ稼働・実GLB生成は別途確認。
- 回帰検証: `qa/dev2-unified-menu.test.mjs` (`43fed910`) は共通入口とリンク先全ファイル、および生成UIモジュールの依存を検証。統合後のDEV2検証CI `52879541490` は成功。
- Pages競合修正: `main` の `.github/workflows/three-environment-pages.yml` (`67f5c807`) のDEV2展開を2ファイルのみのコピーから `dev2/` 一式へ変更し、世界管理・3D・マネキンの公開照合を追加。MAINのゲーム本体は変更しない。DEV2の `.github/workflows/dev2-branch-publish.yml` (`750fd142`) は共通 `pages` 排他制御を使用し公開処理競合を抑制。
- 未完条件: MAINの更新済みPages公開CIと全URLの外部HTTP 200を検証するまでは、世界管理404が直ったと断定しない。大容量Pages配信(約2.6GB)も要改善課題として維持する。

## DEV2 3D歩行：街道上の樹木除去・軽量PBR植生（2026-12-31）
- 問題：実機画面で中央街道上に森林幹が生え、道路通行を妨害。原因は3層の登録済み森林ランダム候補47,700本に対して、2D正本105街道の道路／ガードレール離隔検査が存在せず、森林描画と幹衝突が道路と無関係に登録されること。
- 正本：`dev2/erindor-stage-road-network.json`、森林マスタ`ERD_FOREST_TEXTURE_CLUSTER_V1`と`dev2/erindor-natural-base-placements.json`（800区画・3010配置）を変更しない。構成のハードコードや直接配置は不可。
- `dev2/ui/road-vegetation-clearance.mjs` (`b389a706`）：105街道を格子インデックス化して中心線から道路半幅×1.22（登録済みガードレール側方）＋4.5m（樹冠緩衝）を除外。点から折線の距離を算出し、交点や端点も除外する。距離計算は生成時だけ、GPU負荷なし。
- `dev2/erindor-walk-prototype.html` (`1399a501`）：道路ネットワークは描画と植林で同じPromiseを共有。森林候補ごとに道路離隔を確認し、道路内はインスタンス行列も登録幹衝突も生成しない。除外件数を`data-vegetation-rejected-road`として集計。未登録木・旧ASSY子等の拒否は維持。
- 軽量写実改善 (`14b8f4fc`)：森林の単純な256pxの葉面を、不規則なシルエット・陰影・葉脈・枝を含む512pxアルファカットアウト葉アトラスに更新。幹には128×256pxの樹皮アルベドと6角テーパー形状を使用。描画は引き続き1木当たり3葉板＋1幹のインスタンス方式で、テクスチャ／ジオメトリは描画プロファイルごとに共有し、区画ごとの再生成を廃止。新規外部ライセンス依存なし。写真品質・写実合格は未宣言。
- 回帰：`qa/dev2-road-vegetation-clearance.test.mjs` (`e019d454`)で全105路線の中心線、道路・レール離隔、除外後の物理一致、共有GPUアトラスを検証。従来`qa/dev2-restored-forest-road-contract.test.mjs`と`scripts/dev2-regression-lock.mjs`は新描画方式の厳格検証へ更新（`c6b3ff49`,`2c794665`）。仕様緩和なし。
- 公開条件：全回帰・新DEV2 Pages公開・HTML/JSON反映・実機で街道を確認。これらの完了前に完全復旧・実機写実合格とはしない。

## 2026-12-31 軽量テクスチャ品質改善（追加）
- 地形第2層の既存128px共通PBR生成に、岩・街道の微細亀裂、土・砂の粒子ノイズ、草原・森林床の色むらを追加。登録済み材質ID・2D正本・衝突・3D描画ジオメトリは不変。
- 粗さマップを材質別に調整。葉512px／樹皮128×256pxにMipMapを追加。テクスチャはプロファイルごとに共有し、追加のドローコール・個別GPUマテリアル生成は行わない。
- ソース `8beb45f9`、回帰テスト `4e3cd6d7`。CI #52884102011 成功。公開は最新コミットのCIで別途検証。旧DEV・マネキン変更なし。

## 2026-12-31 現行引継ぎと設計書整理（最終記録）
- 現行引継ぎの唯一の入口を `docs/design/DEV2-CURRENT-HANDOFF.md` として全面更新（`478a6823`）。旧記録を削除せず、現行実装・未確認・次工程を明確化。
- `docs/design/DETAIL-DESIGN.md` 冒頭に現行設計インデックスを追加（`c21bc68d`）。下部は過去履歴として保存し、古い完了/未完了の記載を最新状態と混同しない。
- 交差点の重複ガードレール修正：`dev2/ui/road-junction-guardrail.mjs`（`0d23dba3`）、3D配置と当たり判定の除外（`e0aedb52`）、回帰QA（`1ab943d3`）。105道路の交差/接続点を検出し、交差点周囲の柵を除外。道路・登録マスタは維持。
- 第3層：草/花/低木/岩の仮承認登録、9区画・2,592候補、共有インスタンス描画。専用GLBは未作成。実機表示は未確認。
- 交差点修正の検証 run **52893645627 SUCCESS**、公開 run **52893645661 実行中（記録時）**。今回のドキュメント更新後は最新HEADに対するCI/公開結果を再確認すること。公開成功や実機合格を推定しない。
- 次の優先: 公開ファイル照合 → 交差点通行と衝突確認 → 草/花/低木/岩の実表示 → 三人称・泳ぎ・落下・BGM・夜間視認性 → Pixel 8a相当のFPS/メモリ。旧DEV/MAIN/STAGE/PROD/OWとマネキン原本は変更禁止。
