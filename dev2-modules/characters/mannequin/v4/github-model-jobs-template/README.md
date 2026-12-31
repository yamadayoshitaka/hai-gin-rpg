# SILVER REIGN 人物モデル作成 — 非公開ワーカー
**専用リポジトリ: yamadayoshitaka/hai-gin-rpg-model-jobs のみ。必ず Private。**
旧MAINやDEV2の既存ワークフローにこのテンプレートを配置しない。
1. 非公開リポジトリをREADME付きで作成し、既定ブランチ main にこのディレクトリの model_job.py と .github/workflows/model-create.yml を配置。
2. Settings → Secrets and variables → Actions → Variables で ENGINE_REF を、DEV2 dev2-objects のこの実装を含む、検証済み完全40文字コミットSHAに設定する。
3. Private Release のタグ sr-common-v10 を作り、SILVER_REIGN_V10_editable_common.glb を資産としてアップロード。170223864 bytes、SHA256 9ff052dcbf97991eb4df15d7a56a21efcd9a7272bf8c915df36495429de39b9c。Library libfile_de12cce40e9881918ae6b9ba3a7f73b8 が検証済み共通原本。公開側に置かない。
4. 短期fine-grained PAT は専用リポジトリ1件のみに限定、ContentsおよびActionsのread/writeが必要。トークンをChatやGitに貼らず、人物モデル作成画面の接続設定に入力。タブを閉じると消える。共通GLB・workflow未設定の接続は拒否。
5. 画像選択が新しい最大5回・各100候補のジョブの明示起動。登録は非公開個別モデルのRelease（候補を保存するだけ、正式オブジェクト承認ではない）。削除は個別release/asset/生成データbranch/tagを除去。GitHubの不達参照blobやバックアップを即完全消去できる保証はない。
6. 自動採寸はV13の可視眼開口、虹彩、瞳孔、額の7領域のみ。鼻/口/眉/輪郭・全髪・RGB・不可視深度は自動回帰未接続。正式品質未承認。自動推定が不完全、形成検査NG、保存失敗の場合は失敗表示、追試の自動再起動なし。
7. Actions無料枠の範囲で使う。private runnerの分数・保管容量超過時はアカウント設定に応じ利用停止/課金があり得る。勝手に課金設定を変更しない。実行前に確認。
