# DEV2 共通ファイル受け渡し・再開手順

対象：objects / buildings / characters / world / motion / audio / ui / battle / game / pipeline。原画、図面、テクスチャ、音声、JSON、GLB等で同じ手順を用いる。旧DEV・STAGE・PROD・旧OWは変更しない。MAINは統括バッチのDEV2公開のみ。

## チャットから実ファイルを登録
1. 対象のモジュール・資産ID・用途を確認。添付ファイルまたはLibraryの確定ファイルIDを取得。実データが必要なら Library prepare_materialize に添付メタデータを渡し、workspace_path の実ファイルを確認する。利用できるツールは毎回一覧を取得する。公開可能なゲーム資産だけを対象とする。
2. 画像は用途に合わせてPNG/JPEG等を選択する。今回の椅子は表示用JPEG（元解像度1536×1024、品質93）。テクスチャの透過等が必要ならPNGを維持。その他のファイルは原形式を基本とする。
3. サイズ、SHA-256、Git blob SHA（git hash-object）を計算する。バイナリはbase64を取得し、必要なら48,000文字ずつの出力に分割してツール内で結合し、長さを照合する。GitHub create_blob(encoding=base64) へ渡す。返却SHAがローカルのGit blob SHAと一致することを確認。バイナリを会話本文に貼らない。UTF-8テキスト専用create_fileにbase64を渡さない。
4. 対象の dev2-<module> の最新HEADとツリーを取得する。dev2-modules/<module>/ 以下だけを対象に create_tree(base_tree_sha=現在のツリー) → create_commit(parent_sha=現在のHEAD) → update_ref(expected_sha=同じHEAD, force=false) を実行。ファイル本体・マニフェスト・必要な参照変更を同一コミットにする。競合は最新HEADを読み直してから検討し、強制更新しない。
5. GitHubのディレクトリ取得でパス・サイズ・SHAを再確認。ファイルが登録済みでもGLB生成成功や承認とは別扱い。原画・候補・承認済み資産の用途を混同しない。
6. モジュール固有の生成・検査が必要なら成功を確認してから統括へ。手動dispatchができない場合は dev2/integration-request.json の requestId、module、sourceRevision を更新すると統括バッチが起動する。変更のたびにワークフローを書き換える必要なし。統合・MAIN同期・Pages公開の完了はActionsで別々に確認する。

## 共通マニフェスト
各モジュールの dev2-modules/<module>/asset-transfer.json を使用。version=1、module=<module>、files配列。各レコード：id（重複不可）、assetId、role、path（モジュール直下からの相対パス）、sourceName、mediaType、sizeBytes、sha256。ファイル名やroleは実際の用途に従う。承認状態は別の資産台帳で管理する。
統括時に scripts/dev2-validate-assets.py が全モジュールの各マニフェストを検査し、欠落・サイズ不一致・SHA-256不一致・重複・危険パスを拒否する。マニフェスト未導入の既存モジュールは検査対象外。将来追加する資産は同一形式を使用する。

## 実績・注意
- CHAIR_001: 2図面の実バイナリ登録 653bb3afe2efba6bdbdd938f1c56c177eaba521f。詳細図（座面42cm）を採用、基本図（45cm）は旧参考として保持。画像の登録は形状承認ではない。
- ChatGPT上のファイル取得とGitHubバイナリ登録は実際のツール呼出が必要。外部サービスへの自動公開を前提にしない。ユーザーのチャットからの作業指示で登録し、成功SHAを返す。
- 接続失敗時はツール名・エラー・未完工程を記録する。過去の成功SHAだけで今回の成功を宣言しない。

- メニュー検証 Run 50729977274: 旧テストが `if(x.publishedRevision)` の文字列存在を要求し失敗。検証用スタジオの entryAvailable 制御に合わせ、登録済み・未登録のリンク先を実行テストで検証する方式へ修正。
