# DEV2 人物モデル作成（新規UI）
旧顔回帰ビューアと別ページ。入力画像選択 → Private GitHub Actions（1ジョブ/最大5回×100候補）→ 実GLB SHA検査と3D表示 → 登録/削除。数値編集・回帰起動画面は置かない。
- 開発メニュー入口 character-model-creator.html。独立 iframe で実GLB正面/斜め/側面/背面/髪非表示、トークンはiframeに送らない。登録には3D描画完了が必要。スマホレスポンシブ。実ブラウザ/Pixel 8aは未検証。
- 入力は非公開draft releaseの一意ID+Git blob、共通GLBは固定SHA/サイズの非公開release。実行中・失敗・完了状態、前回履歴を保持。生成GLB/receipt/history/trace/target/approval/projectionは非公開release。軽量reviewは1MiB以下のチャンクを個別private branchで保持してJSON Git blob APIから再構築・SHA確認。登録はdraftを非公開published releaseへ、削除は個別release/asset/refのみ。原画・不達blob/バックアップの物理完全消去は保証しない。
- V13既存回帰実体を再利用。自動輪郭のprovenanceを手動確認と区別。自動採寸未確認の推定値で全顔90%または人間の一致率とは異なる。鼻/口/眉/顎/全髪・RGB・奥行きの新規接続なし。無断品質承認なし。
- private template は dev2-modules/characters/mannequin/v4/github-model-jobs-template/ 以下で管理（source側ではworkflow非アクティブ）。詳細セットアップREADME。GitHub Pagesは静的なので計算はActionsの専用リポジトリでのみ実施。
- 開発側の install_model_creator_menu.py は承認済み統合時に最新版dev2/index.htmlへこのメニューだけ追加/置換し他メニュー・マップを保持。既存ローカル顔回帰ビューアコードを削除しない。
- 検証: Node API模擬5/5、worker Python模擬4/4、メニュー冪等、構文・workflow_dispatch限定。原画への今回の追加回帰0。ライブGitHub認証・送受信・Actions・MediaPipe・WebGL、公開は未検証。正式80工程3/80据置。
