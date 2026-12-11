> P542: 旧構図テンプレート。現行共通テンプレートはリュシアP503の60セル（three-sheet-v1）です。以下は履歴として保持し、新規共通制作の既定値にしないでください。

# 固定画像テンプレート（女主人公）
元の6枚はGit管理下の実画像。manifest.jsonのGit blob SHA-1・サイズで検証できる。旧ブランチや過去チャットに依存しない。
別チャットでは次の指示を使用する：
「https://github.com/yamadayoshitaka/hai-gin-rpg/blob/main/tools/face-reconstruction/SKILL.md を参照し、tools/face-reconstruction/templates/commander-female の元画像を実取得して、対応画像の人物だけを対象キャラに変更して生成。既存スキームを変更しない。」
取得方法：
1. GitHub連携が可能ならこのディレクトリの各ファイルを取得（fetch_fileのbase64取得、またはGitHub ActionsのZIPダウンロード）。
2. Actionsの Fixed heroine template export を Run workflow で実行すれば、実バイト検証後に heroine-fixed-template のZIPが生成される。Artifactは7日で期限切れになるが、元画像はGitに残るので再生成可能。
3. リポジトリを取得できる環境なら git clone または git archive でこのディレクトリを取得する。
固定元画像は構図専用。84セル全体の制作入力ではない。P235投影用原画、P244まぶた原画、顎・歯列の追加資料は現時点でGit未保存。旧チャットにある作業用ZIPを使用するか、別途正式登録する必要がある。画像の参照と実生成は別チャットで画像生成機能・GitHubアクセスが利用できる場合に限る。
