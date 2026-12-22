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