# DEV2 画像認識・共通入力プロンプト（v1）

## 即時モードの実行手順

1. 対象原画を `dev2-modules/objects/references/<objectId>/` に実バイトで登録する。既存 `registration/register_reference.py` で asset-transfer.json に reference-primary とハッシュを登録する。仮画像禁止。
2. 下記プロンプトで JSON を作り、`dev2-modules/objects/recognition-request.json` を dev2-objects へ更新する。これだけで DEV2 image recognition candidate が push 起動する。他環境・既存 GLB は変更しない。
3. Actions の run ID と結果を確認する。成功は候補作成成功であって正式登録ではない。artifact `recognition-candidate` の `<objectId>/verify.json`、`candidate/candidate.glb`、`structure-candidate.json`、`action-bindings.json` を確認する。
4. 形状・物理・モーション・承認を確認後、既存の候補登録・ASSY承認→dev2統合→独立公開へ接続する（この入口は正式登録に進めない）。修正は同じ JSON を更新。再開は同 workflow の resume_run。
5. 「つ」は未完工程の実行。正常成果と run ID を DETAIL-DESIGN に残し、成功済みを再生成しない。

## コピー用プロンプト

```text
SILVER REIGN DEV2 の登録済み原画を解析して、recognition-request.json v1 を作成してください。
対象ID、種別(object/building/person)、原画の登録済み相対パス、実寸、材質マスタIDを指定します。
正面・右・背面・左の原画を認識し、部品を識別してください。
部品IDは英数字・_・-、親をparentIdで指定。各部品の正面・右の矩形範囲を全体前景の外接矩形で正規化して[x0,y0,x1,y1]で出力。
X=幅、Y=奥、Z=上、床Z=0。pivotMはワールド座標[m]、回転は度。
実寸は[幅,奥行,高さ]m。未記載なら用途・原画比率から試作用の寸法を補完し、実測とは区別する。材質は既存マスタから適切な候補を選ぶ。
実在するアクションマスタIDとモーションクリップIDを分離し、対象部品、秒、相対移動[m]・相対回転[度]のキーフレームを出力。
不明な部品・モーション・寸法は用途と画像情報から候補を補完できる範囲で生成する。推定した箇所は必ずinferredFields:[{field,reason}] に記録し、観測値や承認済みと混同しない。補完不能なら空欄とする。
建物は階・室・開口・設備を、人物は身体・顔・髪・衣装・関節と骨格を考慮。
補助画像も役割を指定して入力（floorplan/section/interior/detail/face/motion）。
JSONだけを出力。登録・承認・公開を自動実行しない。
```

## 入力例（値は書式例。実原画の解析値に置換）

```json
{
  "schemaVersion": 1,
  "objectId": "EXAMPLE_001",
  "domain": "object",
  "sources": [
    {"role": "front", "path": "references/EXAMPLE_001/front.png"},
    {"role": "right", "path": "references/EXAMPLE_001/right.png"},
    {"role": "back", "path": "references/EXAMPLE_001/back.png"},
    {"role": "left", "path": "references/EXAMPLE_001/left.png"}
  ],
  "dimensionsM": [1.0, 0.5, 1.5],
  "materialId": "WOOD_DARK_OAK",
  "parts": [
    {"id": "frame", "regions": {"front": [0,0,1,0.2], "right": [0,0,1,0.2]}},
    {"id": "door", "parentId": "frame", "pivotM": [-0.4,0,0.7],
     "regions": {"front": [0.1,0.2,0.9,1], "right": [0.1,0.2,0.9,1]}}
  ],
  "actions": [
    {"id": "door_open", "actionId": "open", "durationSec": 1, "loop": false,
     "tracks": [{"partId": "door", "keyframes": [
       {"timeSec": 0, "rotationDeg": [0,0,0]},
       {"timeSec": 1, "rotationDeg": [0,0,90]}
     ]}]}
  ]
}
```

- 原画の役割sheetは既存の分割・OCR方向分類を利用する。最低front/rightが一意に必要。不明は停止。4方向推奨。
- 材質の部品個別指定はpart.materialId。512px原画投影アトラスをGLBに埋め込む。金属・布等はマスタに追加後使用。
- 同一グリッドによる前景交差で部品候補を構成。未認識内部、曲面精度、骨格スキニング、表情、布、階段/通行/衝突、音源、物理、LOD、レンダー比較は別途検証・実装。現行はボクセル候補と剛体パーツの明示キーフレームのみ。補助画像は出典として保持するが形状生成未接続。
- アクションは既存action-master.jsonのIDを検証し、既存registration/action_binding.pyに構成ターゲットを渡す。未登録IDは保留、クリップ生成成功だけでゲームでの再生を保証しない。

## 寸法未確定・上面図の扱い

- `dimensionsM:null` かつ `previewHeightM:1.0` のように確認用の仮の全高を明示すると、正面・右側面の前景比率から幅と奥行を暫定推定する。正式寸法ではない。
- `horizontalConstraintViews:["top"]` で上面の前景も形状交差に使用可能。指定しない場合は上下面は比較用のみ。向きが不明、投影に矛盾がある場合は拘束しない。
- CHANDELIER_001 の実原画パスは `references/CHANDELIER_001/reference.png`、role は sheet。原画の全高不明のため寸法を決めてから実行する。原画は登録済み（dd7b6e06）。

ユーザー指示（2026-12-22）：不足情報は可能な範囲で補完する。推定値・生成された参考画像・アクション候補は観測値と区別し、inferredFields に根拠を残す。推定情報がある候補は自動承認不可。原画の登録ハッシュ・存在しないアクションマスタID・正式承認を捏造してはならない。

## 原画不足時の補完ルール（ユーザー確定）
原画に必要な方向・寸法・材質・部品が不足している場合、ChatGPTが画像生成で必要な設計図を新規作成し、明示寸法・必要な方向・部品情報付きで登録してからJSONを作る。生成画像を既存の現物写真／観測値と混同しない。画像が十分なら再生成不要。複数方向の同一シートは各sourceにcropPx:[x0,y0,x1,y1]を指定可能。元画像ハッシュと切り出し座標を保持する。
