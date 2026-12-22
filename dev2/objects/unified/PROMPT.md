# DEV2 共通生成入力プロンプト（v1）

対象: object / building / map_tile / person。入力は次の指示と分類別 JSON テンプレートを使用する。

```text
SILVER REIGN DEV2の候補アセットを作成してください。
分類: [object / building / map_tile / person]
ID: [英数字大文字・アンダースコア、一意]
用途・外観・時代・スケール:
登録済み原画: [正面、右、背面、左、上面、必要な詳細図]
寸法: [m、幅X・奥行Y・高さZ]
材質: [既存材料ID、表面特性]
部品: [ID、中心座標、寸法、親ID、回転支点、材質]
アクション: [既存actionId、対象部品/骨、秒単位のキーフレーム、ループ]
物理: [静的・動的・キネマティック、当たり判定、密度]
追加情報:
- 建物: 階、部屋、壁、開口、階段、内装、構造支持、通路
- マップ: 実寸セル間隔、高さ行列、最大歩行勾配、隣接辺
- 人物: 骨階層、関節座標、部品と骨の対応、顔・髪・衣装、モーション
不足する原画・寸法・方向は新しい補完画像を作成し、元画像は残す。
確認した情報と推定情報を区別し、推定はinferredFieldsに記録。
対応するJSONテンプレートに従い出力。未承認候補として作成し承認を代行しない。
```
## 起動
- 構造化候補: `python dev2-modules/objects/unified/run.py request.json --work work/unified`（Blender必須）
- 画像オブジェクト: 既存 recognition-request.json に `"mode":"image_recognition"` を追加し同じコマンド。登録済み参考画像・crop・部品ROIが必要。
- 建築物、マップチップ、人物の新規原画認識を自動で構造化する処理は未接続。画像からの人手/AIによる構造化と候補レビューが必要。
- 4分類の構造化テンプレート: templates/*.json。サンプルは試験用で品質評価用原画ではない。材質は既存材料マスタのPBR値、物理は推定定義。実物理・隣接地形・自然な変形等は正式承認前追加検証が必要。

## 登録原画付き候補（v2）
共通追加項目: mode=reference_structured, reference.assetId, reference.sha256, reference.interpretation。登録原画をハッシュで照合します。マップチップの heightSource は roiPx=[左,上,右,下]、gridSize、rangeM、sizeM を指定し、実際のグレースケール領域をサンプリングします。建物・人物の寸法/部品/骨は原画を目視解釈してJSON化した推定値で、自動OCR・完全形状復元ではありません。例: reference-requests/*.json。共通 run.py 経由で実行します。候補は承認不可のままレビュー表示します。

## 実エンジン検証（v3・DEV2のみ）
共通入力のフォーマットと従来のrun.pyは維持する。登録原画はハッシュ、各方向ROI、OCR寸法候補、輪郭、部品・材質・接続情報、推定/確認区分、アクション・対象部品/骨、物理・音イベントを明記する。人物は正面・右・背面・左、顔詳細、骨格/衣装要件。建物は外観多方向・断面・平面図、内装、階段/ドア/高さ。マップは高さ元画像または高さ行列と隣接辺。原画が不足する場合はChatGPTで補完画像を作成して実バイナリを登録し、元原画を保存する。画像から意味的な部品・正確な寸法を完全自動判定する機能は未完成であり、現行OCR/輪郭エンジンはROIと構造化入力が必要。
- 既存試作の検証: `.github/workflows/dev2-full-engine.yml`（dev2-objectsのengine関連push、成功後DEV2自動統合）。失敗時は同ワークフローのログとstage-evidence.jsonを確認し修正対象のみ変更。正式承認は禁止、レビュー用専用公開のみ。
- 物理・モーション候補ビューア: `objects/unified/engine/index.html?assetId=ID`。実Rapier/実GLB、別個の人物骨格アニメーション。対象カテゴリによって無効アクションを制御する。
- 実行順と再開: `RESUME.json` + `FULL-CHECKPOINT.json` + `engine/FULL-PLAN.json`。各工程の成功SHA・run・品質上の残りをDETAIL-DESIGN.mdに追記する。A〜Iを全部承認済みとは扱わない。

## 室内ASSY・人物部品（v4）
旧DEVは参照・移植しない。室内家具は個別に原画・材質・部品構成・GLBを登録し、registry.jsonのobject ID・candidate revision・部屋ID・位置m・回転deg・床/天井アンカーを組立定義へ渡す。建築構造の中に未登録家具を直接造形しない。原画が無い場合は新規画像を作成し、登録後に組み込む。
人物は共通part-taxonomy.jsonに沿って頭部、顔領域、眼球・眉・髪、身体、衣装、装備、武器、骨格を独立定義し、個々のGLB node名・sourceVertexIds・materialId・jointIdsを登録する。外部のCC0素材は出典・SHA・ライセンスを記録。combat-actions.jsonの実clip名と骨格を検査し、人物には物体持ち上げ等の汎用操作でなく戦闘用モーションを表示する。正式承認は別工程。
