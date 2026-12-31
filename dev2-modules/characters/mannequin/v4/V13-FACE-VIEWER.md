# DEV2 顔画像インポート・V13回帰ビューア
2026-12-31 / dev2-objects / 検査用（正式未承認）

## 操作
開発メニュー → 顔回帰ビューア → 顔画像インポート → 自動採寸結果を確認・必要部位をタップで修正 → 新しい回帰枠を明示承認 → GLB生成 → 3D表示・部位別IoU・結果JSON・回帰履歴・GLB保存。
- JPEG/PNG/WebP 16MBまで、24MPまで、正面1人。EXIF回転を反映し、アスペクト比を変えず余白で正方形にする。
- MediaPipeの468+10点から目/虹彩の初期輪郭を生成。瞳孔は実画像内暗部、額露出域は実画像の局所肌色による推定。自動推定は確認必須。検出失敗/MediaPipe未導入時は7部位の手動輪郭入力を可能にする。原画12842用の固定座標は使わない。今回の再サンプリングは独立した光学採寸数ではない。
- 中立共通GLBの左右眼開口実投影に、入力画像の眼開口から固定一様類似変換（回転・幅のスケール・平行移動のみ）を求める。候補ごと/部位ごとの再位置合わせなし。遮蔽部分、鼻、口、眉、フェイスライン、テクスチャRGB、真の3D奥行きは今回のV13ビューア回帰の対象外。
- V13回帰の目60軸/髪ガード24局所軸を既存エンジンのまま使用。旧ファイルは上書きせず、Viewer専用の対象/計測/バッチ入口を追加。最大5回・各100候補、全7部位90%に到達した場合のみ早期停止。改善しなくても最良安全状態を結果とし、90%未達を明示。全パラメータ、全顔の一致率と誤認しない。
- 形状・既存毛束比較の新規接触・口腔検査、最終累積検査、実GLB再測定、表示用GLBの実効位置/材質等同等性検査。結果は非承認。編集用GLBはすべての旧モーフを維持、軽量表示用は既存compact_review_glbにより未使用モーフだけ省略。PNG比較は深度付き実GLBの投影輪郭。3Dの回転・ズーム・正面/斜め/側面/背面・髪非表示はThree.js既存版。ブラウザ表示の実機試験は残る。
- 画像と履歴はローカルの新規ジョブディレクトリに保存。再読み込み時は同じブラウザセッションのジョブに再接続。回帰の新規枠は1ジョブ1回のみ明示承認、既存5回枠をリセットしない。データをGitHubや外部APIへ転送しない。計算サーバーは127.0.0.1限定、同一Origin、固定ファイル許可リスト。未完了GLBは配信しない。外部インターネットはThree.jsのCDN取得/初期依存導入時のみ（画像送信なし）。

## 実行環境
GitHub Pagesは静的ホスティング。Python/C++/Blenderを実行できない。開発PC（Linux/WSL2を想定）でPython3.11、g++、Blender（PATH、4.3.2で検証）を用意。既存環境は再利用。
リポジトリのルートで:
```bash
python3 -m pip install -r dev2-modules/characters/mannequin/v4/requirements-face-viewer.txt
python3 dev2-modules/characters/mannequin/v4/portrait_viewer_server.py \
  --source /path/to/SILVER_REIGN_V10_editable_common.glb \
  --jobs "$HOME/silver-reign-face-jobs" --web-root .
```
ブラウザ http://127.0.0.1:8765/dev2-menu.html → 顔回帰ビューア。
MediaPipe tasks APIを使う場合は既存互換の478ランドマークモデルを --face-model /path/to/face_landmarker.task で指定。検出不可の場合は手動入口で利用可能。MediaPipeの実モデルはこの実行環境にないため自動検出そのものは未検証。MediaPipeは任意、自動採寸には必要。PCの計算環境をPixel 8aから使うには認証付きHTTPS環境の用意が別途必要（この版ではloopbackのみ）。公開静的画面でもローカルGLBの閲覧動作を用意したが公開・実ブラウザ検証は未実施。

中立編集用GLB: Library SILVER_REIGN_V10_editable_common.glb / libfile_de12cce40e9881918ae6b9ba3a7f73b8 / 170223864 bytes / SHA256 9ff052dcbf97991eb4df15d7a56a21efcd9a7272bf8c915df36495429de39b9c。編集原本を別名コピー保存（原本不変）。特定人物のV13個体ではない。画像ごとの結果はジョブ内で管理。

## 検証・公開
- 合成目標（V10中立GLBの小変形を投影・人工色で画像化）だけを使用し、既存原画回帰0。HTTP画像アップロード201、承認なし400、明示承認202、重複実行400、状態取得、実際の1回96候補、GLB再測定、GLB HTTPダウンロードSHA照合、投影PNGダウンロードを確認。7領域平均87.95→89.19%（合成試験のみ、人物類似率ではない）。レビューGLB 29354576 bytes、163骨維持、実効形状/材質同等。追加累積検査は別証跡。実画像の自動検出/実ブラウザWebGL/Pixel8aは未確認。WebGLテストのChromium実行ファイルが環境に存在しなかった。
- dev2-objectsの dev2-menu.html にのみ入口を追加。公開側の最新dev2/index.htmlは7項目であり、通常のmap統合は顔系のファイルをコピーしない。次の承認済み統合時、install_face_viewer_menu.py を隔離した統合作業ツリーに対して使う。実際の最新dev2メニューのコピーで7項目→8項目、2回目は入口重複なしを確認。既存地図・アクション・メニューを入れ替えない。
```bash
python3 dev2-modules/characters/mannequin/v4/install_face_viewer_menu.py \
  --source-root /path/to/dev2-objects-checkout \
  --integrated-root /path/to/dev2-checkout --dry-run
# 確認し、公開の明示許可後に --dry-run を外して適用。
```
- Actions起動、dev2統合、公開リポジトリ書換なし。旧DEV/STAGE/PROD/MAIN/OW不変更。正式80工程3/80、品質判定未承認を維持。

合成回帰テスト再現:
```bash
python3 dev2-modules/characters/mannequin/v4/test_face_viewer_http.py \
  --source /path/to/SILVER_REIGN_V10_editable_common.glb --web-root . \
  --work /path/to/new-synthetic-test
```
テストは原画でなく実GLBを小変形した合成画像を生成する。テスト用の一回を別ジョブ内で消費し、元の回帰履歴には一切触れない。
