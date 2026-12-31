# DEV2 700工程 再開時の証跡照合・公開禁止監査 (2026-12-31)

## 進捗の取り扱い
- ユーザー引き継ぎ値: 484/700。今回の新規検証完了: 0。**484は今回のGitHub台帳から独立に検証できていない**。
- dev2 の DEV2-700-WORK-LEDGER.md: 168/700。
- dev2-base-editor-20261231 の同台帳: 395/700。
- 数値差を埋めるための推定加算、古い台帳による進捗巻き戻し、同一工程の二重加算は禁止。
- 進捗加算前に、484までの各作業ID、変更SHA、CI run、受入証跡を突合する。

## 分岐と隔離
- dev2 と dev2-base-editor-20261231 は diverged (隔離側 ahead 256, behind 85)。自動マージしない。
- 本監査は dev2-progress-audit-20261231 のみで実施。旧DEV/STAGE/PROD/MAIN/OW、マネキン関連資産、公開先は変更禁止。
- 既存800区画、105道路、森林3010配置、2D唯一正本、三層ベースを保護。

## 確認した既存CI（今回の新規実行ではない）
- 52920171082: syntax / audit 両ジョブ success。
- 52920171115: chromium-smoke / dev2-qa 両ジョブ success。
- これらの成功を484以降の新規完了として加算しない。

## 並列実装対象と依存ゲート
1. 保存・2D正本: 4正本digest、競合拒否、Git認証保存実試験。
2. 第2層HD PBR: 画質承認と登録素材整合。
3. 第3層: 3倍密度の正式2D保存、GLB品質、道路・水域・斜面干渉。
4. 音源: ステージ/物理アクション割当、Androidライフサイクル。
5. 物理・性能: T01〜T05、三人称操作、Pixel 8a実機FPS、LOD。

## 公開ゲート
実認証保存→正本SHA/派生索引照合→登録素材正式承認→3倍密度正式保存→アクション・物理・音源回帰→実機・ブラウザ・CI→公開SHA一致の全条件合格まで **統合・本番公開禁止**。

## 次の実装前確認
進捗484/700の根拠となる最新作業ID台帳を特定し、隔離ブランチ間の重複・競合を解決する。未検証項目は未完了のまま記録する。

## 2026-12-31 追加実装（隔離、未受入）
- release gate に完了行の証跡欄空白を拒否する検査を追加。qa/dev2-release-quality-gate.mjs、コード bdb19315。
- qa/dev2-release-quality-gate.test.mjs に欠落証跡の拒否回帰を追加。コード 051fa412。
- 同SHAの push workflow runs を照会したが0件。Node/Chromium CIは今回未実行・未確認。**新規進捗加算0**。
- 本番公開禁止、統合禁止。次回は隔離CIを起動・照合し、回帰成功後に台帳の未完了作業IDと対応付ける。

## 2026-12-31 品質ゲート追加バッチ
- 完了行の証跡空欄に加え、ハイフン・未確認・未検証・TODO・TBD・N/Aを拒否。実装SHA 488ddab2。
- qa/dev2-release-quality-gate.test.mjs に7種類の負例回帰を追加。テストSHA d8f0a0f8。
- 隔離ブランチだけを既存の非公開Chromium smoke workflowのpush対象に追加。設定SHA 97d16e95。公開workflowは起動しない。
- GitHub Actions run 52985171395 は確認時queued。CI未合格のため新規受入0、484/700据え置き。

## 2026-12-31 CI実行分離
- 隔離ブランチのpushでNode22の構文検査とqa/dev2-release-quality-gate.test.mjsを実行するisolated-release-gate-testsを追加。commit 45cb1d91。
- CI run 52985285132 は取得時queued。既存Chromium run 52985171395 はin_progress。
- 結果確定前に工程完了としない。公開禁止・旧ラインとマネキンの変更禁止を維持。

## 2026-12-31 10件の独立回帰追加
- qa/dev2-release-quality-gate.test.mjs に区画ID重複・799区画・106道路・104道路・未承認配置・未承認写実・配置準備未了・無効公開phase・公開SHA不一致・699/700未完了の計10ケースを追加。SHA f7dfee82。
- 直前CI run 52985285132 の isolated-release-gate-tests は success（この10件追加前のSHA）。
- 追加後CI run 52985392558 は確認時 queued。10件の新規ケースはCI未確認、工程加算なし。484/700据え置き。本番公開禁止。

## 2026-12-31 初回の検証済み工程加算
- GitHub Actions run 52985392558 isolated-release-gate-tests success。品質ゲートの追加異常系10件を含むNode回帰成功を確認。
- 台帳 35-03-D（品質ゲート受入証跡）を未監査→完了に更新。隔離台帳395→396/700、ユーザー引き継ぎ進捗484→485/700（重複加算防止のため作業ID明記）。
- Chromium smoke は確認時in_progress。Nodeの成功だけを受入証跡とし、Chromiumや実機の成功は主張しない。
- 484件の過去証跡との完全突合は依然未了。未検証の残工程を完了にしない。本番公開・統合禁止。

## 2026-12-31 SHA公開照合の追加検査
- 35-05（SHA確認）の公開前検査として、40文字小文字hex SHAの厳格一致・欠落・大小文字・長さ・別revisionの負例を追加。テストSHA ed34dd9b。
- CI run 52985627355 は確認時in_progress。実公開SHA照合は未実施のため35-05-Dは未完了。
- CI成功と台帳IDの受入証跡が揃うまで進捗485/700据え置き。

## 2026-12-31 追加受入と配置ID検査
- 35-05-A/B/CはNode run 52985627355 isolated-release-gate-tests successに基づき完了と記録。台帳396→399、引き継ぎ進捗485→488/700。35-05-Dは実公開を行わないため未完了。
- 追加実装：登録オブジェクトID重複・道路ID重複・道路ID欠損を公開前に拒否。実装4054957d、回帰テストbc9b63f2。
- 追加検査CI run 52985734423 は確認時in_progress。成功確定までこの追加検査を完了計上しない。
- 本番公開・統合・旧開発ライン・マネキン変更は実施しない。

## 2026-12-31 地形境界・ID回帰バッチ
- 第1層support samplerの区画境界を半開区間 [0, sectorSize) に変更し、隣接区画の二重支持面サンプルを拒否。実装c5a0f2bf、回帰cfa0b7df。
- isolated Node CIにsupport sampler回帰を追加。workflow SHA 6d69fcf4、run 52985888280 は確認時queued。
- 登録ID・道路IDの重複欠損回帰はrun 52985734423 isolated-release-gate-tests success。Chromiumは確認時未完了。
- 10-04-Bは3Dアバター実接続が未実施のため完了にしない。ID検査は既存の35-03品質ゲート強化であり、完了済み作業の二重加算をしない。進捗488/700維持。

## 2026-12-31 地形CI失敗の原因と修正
- CI run 52985888280 のNode 29テストは28成功・1失敗。区画境界の支持面期待値6.99998と実測6.999980000000001のIEEE-754丸め差による厳密比較失敗。
- 境界の仕様（半開区間、隣接区画二重所有禁止）は維持し、数値比較を絶対誤差1e-10未満へ修正。commit 7c47e5f8。
- 再検証CI run 52986087373 は確認時in_progress。成功前の工程加算禁止。進捗488/700据え置き。
- 追加並列候補：10-02崖、10-03海底、10-05衝突形、30-01攻撃音、30-02破壊音。各A/B/C/Dは証跡単位で計上し、未実装を完了扱いにしない。

## 2026-12-31 10並列QA実行
- .github/workflows/dev2-isolated-editor-qa.yml に audit branch限定のisolated-parallel-node-qaを追加。DEV2 Node回帰を決定的に10シャード分割、fail-fast:falseで独立検証。commit b5a48206。
- run 52986174133 は確認時queued。品質ゲート/Chromiumと併走。CI失敗は全件解析し、成功証跡を個別の未完了作業IDに対応付けるまで工程加算なし。
- 旧開発ライン・マネキン・公開・統合への書込なし。進捗488/700維持。

## 2026-12-31 10並列QA合格と世界支持面防御
- run 52986174133 のisolated-parallel-node-qa 10シャード全件success、isolated-release-gate-tests successを確認。Chromiumは確認時in_progress。
- createCanonicalWorldSupportが不正なterrain.height/seaLevelを区画解決前に拒否する防御を追加（de5d3747）。区画境界の一意サンプル・不正地形拒否のNode回帰を追加（7c9b9114）。
- 最新run 52986283442は確認時queued。未完了の10-04-B（3D実接続）とD（受入）は未計上。488/700を維持。

## 2027-01-01 並列物理防御実装
- 地形衝突三角形サンプラの非有限頂点値/危険なグリッド寸法を拒否。実装46205668、回帰0323f273。CI 52986608883は確認時in_progress。
- 独立して浮力計算の有限入力からの力オーバーフローを拒否。実装ebb24ee2、回帰11ea738c。CI 52986678961は確認時queued。
- 10シャードNode・Chromium・品質ゲートは並列。いずれも本番公開・統合なし。実プレイ受入未実施のため進捗488/700維持。
