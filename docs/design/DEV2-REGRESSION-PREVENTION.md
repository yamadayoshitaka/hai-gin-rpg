# SILVER REIGN DEV2 — 先祖返り防止／並行開発の契約（2026-12-31）

## 適用範囲
旧 DEV/STAGE/PROD/MAIN/OW やマネキン並行開発には適用・変更しない。
DEV2マップの「世界→エリンドル→800区画→2D保存（唯一の正本）→共通ベース三層→3D表示」を保全する。

## 正本と保護領域
- 2D世界・第3層配置: `dev2/erindor-natural-base-placements.json`。800区画、軽量森林 `ERD_FOREST_TEXTURE_CLUSTER_V1` の3,010配置を固定する。
- 実行用オブジェクト登録: `dev2/objects/registry.json`。樹木幹と `FIELD_GUARDRAIL_HEWN_MODULAR_V2` の柱・横桟の材質別衝突IDを保つ。仮承認を正式承認に昇格しない。
- 共通アクション・モーション: `dev2/objects/action-master.json`、`dev2/objects/motion-master.json`。泳ぎ、立ち泳ぎ、潜水、攻撃クリップの登録を保つ。
- 3D実行: `dev2/erindor-walk-prototype.html`。三人称カメラ11m初期・8m下限、人物サイズ、軽量葉シルエット、街道105本・動的ガードレール（120m/最大96件/移動8m）、第3層衝突連携。
- 正式な防止契約: `dev2/contracts/runtime-safety-v1.json`。このファイルの内容だけを緩めても防止できないよう、検証スクリプト `scripts/dev2-regression-lock.mjs` に基準IDと最低限の値を二重定義。

`data/map-studio/objects.json` には別体系の編集用マスタが存在する。DEV2実行登録IDとの統一は未完了。**現時点で両マスタを同一の正本と断定しない**。統一するときは専用移行と双方の参照整合チェックが必要。

## 並行開発時の衝突防止
1. 独立モジュールは `dev2-objects` 等の担当ブランチで編集し、DEV2共有正本のファイルを古いスナップショットから丸ごとコピーしない。
2. `dev2-integrate.yml` は統合前後に正本契約と全DEV2テストを実行する。独立モジュール取り込みによって契約の `protectedFiles` の中身が1バイトでも変更されたら、コミット／プッシュ前に失敗させる。
3. 統合時のベースSHAと最新の `dev2` HEADを比較する。進行中に別チャットがプッシュした場合は統合を拒否し、最新HEADからの再取得を要求する。**force push禁止**。
4. 共有正本の意図的な変更は統合バッチから切り離し、単一の変更単位で差分を確認してから行う。正本ID変更や品質基準変更は契約の新バージョン、テスト、変更理由、影響、公開検証を同時更新する。

## 検証と公開ゲート
- `dev2-object-master.yml` はDEV2の**全pushとPR**で契約検査＋`node --test qa/dev2-*.test.mjs`を実施する。
- `qa/dev2-ancestor-reversion-mutation.test.mjs` は森林削除、植林の重量候補への差し替え、ガードレール衝突定義の消失、立ち泳ぎ消失、ガードレールストリーミング停止、一人称化を安全な一時コピー上でわざと再現し、**すべて拒否されることを検証**する。
- `dev2-branch-publish.yml` はpush SHAを固定し、`scripts/dev2-release-freshness.mjs` で最新版と比較する。共有ランタイム・登録マスタ・検証・公開フローが変更されていれば古い公開を拒否する。設計書など無関係な文書だけが更新された場合は、実行コードが同一なので不用意に公開を停止しない。
- 全DEV2テストと契約検査に合格したときのみ既存PagesへDEV2配下を上書きする。復元元の公開資産がない場合は既存サイトを保護して停止する。
- 公開物に `dev2/runtime-provenance.json` を付け、コミットSHAと実行IDを記録する。公開後にビューアHTML、登録マスタ、2D配置JSON、アクションマスタと公開物の一致を確認する。
- CI合格≠実機合格。スマホで第三者視点、移動・泳ぎ・接触、ガードレール、負荷を検証するまでは実機合格と報告しない。

## GitHub所有者が有効化すべき最後の強制設定
2026-12-31時点の `dev2` ブランチはGitHub API上 **protected:false**。
GitHubアプリ連携の現在の操作にはブランチ保護ルールを**直接作成・編集する権限付き操作がない**ため、下記はGitHubのリポジトリ管理画面で別途実施する必要がある。

1. `yamadayoshitaka/hai-gin-rpg` → **Settings → Rules → Rulesets**（またはBranches）で`dev2`のみ対象とするブランチルールを作成。
2. PRを経た変更・成功した**DEV2 object master verification / verify**チェック・強制プッシュ禁止・削除禁止を必須とする。バイパス権限は最小化する。
3. 一人開発の場合、本人が自分のPRを承認できないため「承認者1人必須／CODEOWNERS承認必須」を無条件に選択しない。別の承認者を用意する場合にだけ `.github/CODEOWNERS` を必須レビューに用いる。
4. このルールが適用されるまでは、CIと公開は不正な先祖返りを検知・遮断できても、**dev2への直接pushそのものを禁止することはできない**。絶対保証とは主張しない。

## 原因切り分けと対応
- テストFAIL: SHA、テスト名、差分を調べる。テストを削除・緩和せず、共有正本と実装を整合させる。
- stale publish: 新しいHEADのCIが合格したリリースだけを公開する。
- 旧MAINによるPages上書き: 本ワークフローはMAINに触れないため、MAIN側Publisherとの完全排他は未完成。公開後のファイルハッシュ照合で検出し、公開経路の独立は別途検討する。
- 変更記録: `docs/design/DETAIL-DESIGN.md`、`docs/design/CHECKPOINT.md` に原因・対象・SHA・CI・公開結果と未解決を残す。
