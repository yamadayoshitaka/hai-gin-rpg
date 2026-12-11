# P533 共通無料超解像工程
GitHub Actions上でOpenCV contribと固定SHAのFSRCNN x4モデルを取得し、キャッシュを利用する。実推論で32×32から128×128への変換を検証してから処理する。追加有料画像APIは呼ばない。
入力は assets/face-jobs/<character>/three-sheet-v1/p499-input/candidate_manifest.json とPNG群、または同階層のp499-input.zip。ZIP内部はP499の既存契約。PNGのSHA256・ネイティブ寸法を照合し、原本を維持する。超解像・4K作業PNG・背景マスク・差分レビューを出す。推定細部は実測情報と区別し、品質合格や正式登録を自動宣言しない。
画像がない場合はインストール試験だけ実施して AWAITING_CANDIDATE_BYTES を出す。別人物の画像で代用しない。Actionsの成功と制作原画の処理成功は別。ChatGPT側のファイルをGitHubへ転送する機能は別途必要。スケジュール起動なし。
