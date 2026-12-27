# DEV2 V4 基準マネキンと画像登録パイプライン
- 基準素体: `dev2-modules/characters/mannequin/v4/baseline_registry.json`。V4を不変の基準として固定し、個別人物は別IDで管理する。基準の写実審査は**未合格**であり、基準登録は品質承認を意味しない。
- 画像受付: `register_reference.py`。権利確認必須、PNG/JPEG/WebPのヘッダと容量検査、SHA256、画像とテクスチャの出所、任意のランドマークを候補JSONに記録する。既存候補の上書きを拒否する。
- 使用例: `python3 dev2-modules/characters/mannequin/v4/register_reference.py --image /path/authorized.png --character-id original_female_001 --rights-confirmed --out /tmp/original_female_001`
- **未実装**: 画像からの自動ランドマーク抽出、画像特徴からV4の179パラメータへの最適化、髪の形状推定、肌/目/髪の自動UV投影・オクルージョン補完、画像一致スコア、人手審査後の自動登録。現時点の登録器は「画像→似た人物」自動生成器ではない。
- V4生成器は既存の `--preset`、`--textures`、`--assets`、`--out` を使用。画像フィッティング後のプリセットが確定するまで参照画像人物のGLB生成・承認は不可。
- QA: 各候補最大5回、毎回レンダリング画像を人手審査。未合格は approved/placementAllowed/publicationAllowed=false。旧DEV/STAGE/PROD/MAIN/OWを変更しない。原本・履歴保護。

## 2026-12-27 追加実装：寸法比率フィッティングと独立CI
- `fit_landmarks.py` は人手確認済みの比率JSONとV4 `parameter_schema.json` を読み込み、該当するモーフ名が一意に解決できた項目のみ、[-1,1]等の実際の可変域内に初期推定値を出力する。未対応/曖昧な項目は警告し、**似ていると判定しない**。
- `test_fit_landmarks.py` は範囲クランプ、未対応項目の安全なスキップ、非有限数の拒否を検査。`test_register_reference.py` は登録時の権利確認、候補上書き拒否、未承認状態を検査。
- `.github/workflows/dev2-mannequin-v4-reference-intake.yml` で独立CIを追加。コミット `6c96b69d`、Run `52124416209` は登録直後 queued。CI成功を写実合格とは扱わない。
- **残課題**: 元画像の自動顔ランドマーク抽出、実在するV4モーフ名との全対応確認、複数モーフ同時最適化、顔/髪/体格の写真照合、画像からUV/PBRへの投影、実レンダリング目視審査、LODとPixel 8a実測。基準V4は写実不合格のまま、未承認・未配置・未公開。

## 2026-12-27 画像特徴抽出ライン追加
- `extract_face_landmarks.py`：任意導入のMediaPipe FaceMesh + OpenCVで単一人物の2D顔ランドマークを抽出。目間隔・鼻幅/長さ・口幅・唇厚・顎長などの比率を出力。複数顔/検出失敗は停止。耳・髪・3D奥行きは推定しない。外部依存がない環境では明示的に停止。
- `test_extract_face_landmarks.py` と独立CI `dev2-mannequin-v4-face-measurements.yml`：正規化の計算と欠落点拒否を検証。実画像での顔検出精度、MediaPipe環境の実動作、V4モーフ対応、参照女性の一致度は未検証。
- `fit_landmarks.py` はモーフ名の一意解決に失敗した項目を警告してスキップする。自動推定成功を保証しない。元画像の人物GLB生成、PBR投影、髪形状、目視QA、実機測定は未完了。基準素体の品質承認は不可。

## 2026-12-27 画像→人物候補プリセット統合
- `prepare_character_candidate.py` を追加。登録済み画像のSHA256検証→MediaPipeによる2D寸法抽出（または手動測定値）→実V4スキーマに存在するモーフのみ初期フィット→ `v4_candidate_preset.json` と `fit_audit.json` を出力。候補は未承認、髪は画像由来の値がない限り無効。既存出力上書き禁止。
- `test_prepare_character_candidate.py` と独立CI `dev2-mannequin-v4-character-pipeline.yml` を追加。コード・CI追加コミット `590262ab`。
- **重要**: このラインは元画像が実際に存在し、V4の実 `parameter_schema.json` を与えた場合にのみ稼働する。画像から髪形状、肌/目PBR、全身形状の自動復元はまだない。参照女性の画像ファイルを現在の候補として確定・入力できていないため、特定女性GLBと実レンダリングは未生成。
- 現在の線形フィッティングは近似初期値であり、顔向き・遠近法・表情の誤差を解決しない。実写品質は未合格。旧系統保護、5回上限、人手画像審査、未合格配置禁止は継続。

## 2026-12-27 新規参照画像と比較基準
- 新規生成の銀髪女性画像をV4の新しい比較基準として採用する。画像自体はこの会話の成果物であり、GitHubへバイナリ登録したとは扱わない。
- 現時点で利用できる比較画像は参照画像対**既存V3**。V4 GLB実レンダリングではない。画像に描かれた「完成イメージ」や類似度97%は実測値として扱わない。
- `compare_character_renders.py` は実際のGLBからレンダリングした画像ファイルが別途必要。比較CI Run `52125631951` は success。ただし実GLBの生成・画質・参照一致度の成功ではない。
- 次の実作業ゲート：参照画像をCIから参照できる保護された資産として配置→実V4スキーマ取得→対応モーフの実証→V4生成器実行→GLB実レンダリング→同条件比較。承認・配置・公開は人手審査まで禁止。

## 2026-12-28 銀髪参照候補のパラメータ方式固定
- 専用メッシュ作成は禁止。既存V4基準素体と既存モーフ・髪・目パラメータのみで個別候補を生成する。
- `preset_silver_reference_candidate.json` を基準女性プリセットのコピーから独立登録。虹彩を灰色系、髪色を銀灰色系へ変更。顔の形状値は未測定のため基準プリセットの値を保持。自動フィット済み・画像一致済みとは主張しない。
- 会話添付の比較パネルは実GLB証拠ではない。画像の97%表示は実測ではない。切り出し参照画像はGitHub/CIに未登録。
- `texture_v4.py` は外部Albedo使用時の古いNormal/Roughness混入を防止し、眼球Normal/Roughnessを出力。`generate_v4.py` は眼球マップを接続（コミット752ebc8c, a7e8618b）。外部画像のNormalは暫定フラットで写実合格を意味しない。
- 次のゲート：参照画像を権利確認のうえCI入力資産化、実V4パラメータによるフィット、候補専用PBR、実GLB再読込・正面側面顔アップ、最大5回の目視審査。未承認・未配置・未公開。
