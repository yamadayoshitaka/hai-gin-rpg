# SILVER REIGN character-engine-v1 (DEV checkpoint 1)
即時モードで運用するための独立CPUエンジン。最高思考や有料APIへの実行時依存なし。現段階は外形候補生成・4LODとV8部品造形のみ。完成人物ではない。
## 実行
Python 3.11/3.12 と Blender 4.3系（検証は4.3.2）を準備。リポジトリのこのディレクトリで:
```sh
python -m pip install -r requirements.txt
python -m unittest -v test_engine.py
python engine.py /path/to/manifest.json --out /path/to/output --resume
python legacy_v8.py /path/to/v8/design.json --out /path/to/legacy-output
```
原画とmanifestは同じフォルダに置く。reina-example.jsonは過去の原画11354.webp用の既存V8矩形（原画自体は同梱なし）。別キャラは固有ID・画像・必要なら矩形を指定し、手動サイズ固定は不要。横一列4方向はviews省略で検出するが曖昧なレイアウトは明示領域を要求する。提供maskはcropと同寸法、白=前景。
ONNX実験: onnxruntimeを別途導入し source.semantic_model に path, sha256, license.commercial_approved, input_size [w,h], mean/std 各3値、labels、min_probability を設定。モデル仕様に従う必要がある（RGB NCHW、単一logits出力）。ONNX環境・モデル推論は未テスト。
## 保存物
analysis.json と analysis/（ネイティブRGBA、正規化マスク、構造テンソル）、geometry.json、regression.json、review/（4方向差分と6推定方向）、character_LOD0–3.glb、mesh_audit.json、quality.json、status.json、Blenderログ。差分は灰=一致、赤=不足、青=余剰。輪郭IoUは自動抽出参照マスクとの比較で、人物画像の真値ではない。
## 運用
即時指示「DEV character-engine-v1 を、原画とmanifestから実行してquality.jsonとGLBを提示して」で再利用。最高/中思考による個別手修正は禁止。ゲートは未達を理由付きで止め、自動登録しない。ワークフローは手動のみ、公開処理なし。GitHubの手動dispatchはデフォルトブランチに定義が必要な場合があるため、DEV-only期間中はCLI実行が正本。STAGE/MAINには反映しない。
要件・設計と実績は同フォルダのrequirements-definition.md、basic-design.md、detail-design.md、checkpoint.json。旧生成エンジンや公開用ファイルには触れない。

## マスク・動作の部分機能
独立パーツ候補: parts[].source_masks（方向別・crop同寸法の白黒マスク）または semantic_label を指定し、外形分析後に:
```sh
python part_reconstruct.py /path/to/manifest.json --analysis /path/to/output --out /path/to/part-output
blender -b -t 4 --python-exit-code 1 -P render_review.py -- /path/to/output
```
部品候補は part_candidates.glb と part_audit.json。4方向で観測されない部位を自動補完したことにしない。part-taxonomy.jsonは論理部位の契約。master_contract.pyは共通部品の個体上書き・参照検証、motion_primitives.pyは外部タイムスタンプから口形補間、質量二重計上防止、毛束の固定根と球衝突つき距離制約の基礎。実モデルへのスキニング・音素抽出・布/髪/身体の統合物理・52モーフは未実装。
