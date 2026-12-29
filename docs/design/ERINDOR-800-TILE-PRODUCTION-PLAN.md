# エリンドル800区画 地形・マップチップ・配置オブジェクト制作工程管理 v1
更新: 2026-12-29
状態: **78種類の定義・工程台帳登録完了／制作・実GLB生成・800区画配置は未着手**。
正本: `dev2-modules/objects/erindor-800-tile-production-tracker-v1.json`
入力定義: `dev2-modules/objects/erindor-tile-requirements-v1.json`
既存設計: `docs/design/ERINDOR-800-DETAIL-DESIGN-V1.md`、`docs/design/ERINDOR-800-BASE-CONNECTION-INTERNAL-DESIGN.md`、`docs/design/ERINDOR-800-ID-LIFECYCLE-INTERNAL-DESIGN.md`

## 1. 世界管理・画面階層
世界管理 → エリンドル大陸 → 800陸地区画 → 区画2D編集 → 共通ベースのインスタンス配置 → 2D保存 → 区画単位の3D最適化・反映。
800区画は世界管理の固定ID集合であり、地形ベース800個を意味しない。周辺海域と離島は別管理。旧マップビューアとその専用データは再利用・復元しない。

オブジェクト一覧の階層:
- **地形ベース**: 共通地形ベース原本 `COMMON_TERRAIN_BASE_V2`、6面レイヤー `COMMON_TERRAIN_LAYERED_V1`。各区画に0..Nの可変寸法インスタンスを配置。
- **オブジェクト → マップチップ**: 水系、道路・接続などのASSY。地表PBRとベース形状を独立したオブジェクトGLBとして重複登録しない。
- **オブジェクト → 建造物**: 門・柵・橋・擁壁・井戸・桟橋など。道路や河川の境界にまたがる構造は接続契約を持つ。
- **オブジェクト → 人物・モンスター**: 別の人物管理で扱う。地形78種類の件数には含めない。
- **オブジェクト → 植生**: 樹木、低木、草、花、葦、シダ、苔、倒木など。独立立体メッシュ／インスタンスで管理。
- **オブジェクト → 自然物**: 岩石、流木、切株、根、飛沫など。UI上は自然物分類とする。

## 2. 全78種類の定義と実装方式
| 分類 | 件数 | 実体 | 実装位置 |
|---|---:|---|---|
| 地表材質 | 16 | PBR材質・テクスチャ | 共通ベース6面の `pbr_surface` |
| 地形形状 | 13 | 形状パラメータ／地形メッシュ | 共通ベース `geometry` と `corners` |
| 水系 | 11 | 流路・水面・泡・滝のASSY | マップチップ |
| 道路・接続 | 10 | 地形表面加工＋必要な立体部品 | マップチップ、橋等は建造物との参照 |
| 植生 | 10 | 独立GLBと配置インスタンス | オブジェクト／植生 |
| 自然物 | 8 | 独立GLBと配置インスタンス | オブジェクト／自然物 |
| 人工構造物 | 10 | 独立GLBと配置インスタンス | オブジェクト／建造物 |
| **計** | **78** | | |

全78項目の永続ID、日本語名、分類、実装方式、依存工程、QA、承認状態、GLB/PBR参照は機械可読台帳に個別登録。現在すべて `not_started`。既存の候補GLBが存在しても照合未完了のため「制作済み」「合格」とみなさない。

## 3. 依存工程・並列化
| 工程 | 作業 | 依存 | 完了条件 |
|---|---|---|---|
| P0 | 既存レジストリ・GLB・PBR照合、ID参照、スキーマ・接続契約 | なし | 78件の再利用/新規/不足判定、既存原本保護 |
| P1 | 13地形形状・共通ベースの可変寸法/角/傾斜/崖 | P0 | メッシュ・境界・面取り・法線・衝突QA |
| P2 | 16面別PBR、UV、シームレス材質 | P0 | 六面レイヤー表示・PBR/UV・季節条件検証 |
| P3 | 11水系、流れ・合流・滝・飛沫 | P1,P2 | 上下流接続、落差、反射、流水動作 |
| P4 | 10道路・曲線・交差・橋・ガードレール | P1,P2 | 幅/勾配/接続・歩行/衝突・橋の整合 |
| P5 | 植生10・自然物8、既存GLB再利用と不足生成 | P2 | 個別近距離GLB・PBR・写実QA |
| P6 | 人工構造物10、既存GLB再利用と不足生成 | P1,P4 | 構造物・配置・衝突・接続QA |
| P7 | 800区画のベース配置と境界共有 | P1,P2,P3,P4 | 800区画ID不変、全境界・海岸線・区画配置QA |
| P8 | 2D保存→区画単位の結合・LOD・最適化・3D反映 | P5,P6,P7 | 近中遠LOD、Pixel 8a負荷・衝突・保存整合 |
| P9 | DEV2公開、スマホ実機、品質/回帰・承認 | P8 | Actions成功・公開URL検証・実表示・品質審査 |

P1とP2、P3とP4、P5の独立GLB群は依存が満たされれば並列実行。品質未合格でも仮承認は別管理し、正式承認と混同しない。回帰は最大5回、品質基準を緩和しない。

## 4. 共通ベースのインスタンス契約
`baseDefinitionId` は原本参照、`basePlacementId` は区画内で作成した配置個体の不変ID。位置・寸法・厚み・高さ・傾斜・回転・四隅高さ・面取り・6面レイヤー・植生等の子配置・衝突・破壊状態・接続・revisionを配置単位で管理する。
作成/更新/削除は配置個体IDを対象とし、削除は配置所有の子レコード・派生GLB/LOD/キャッシュに連鎖。共通GLB原本、他の配置個体、世界/大陸/800区画は削除しない。隣接生存ベースは接続・側壁を再計算する。

## 5. 継ぎ目・面取り・品質
共通の境界頂点を単一正本とし、異寸法のT字接続は共有位置へ再サンプル。高さ誤差許容 `0.001m`、継ぎ目の穴0、内部側壁非表示、外周側壁/底面生成。面取りは露出角にのみ適用し、隣接共有辺を独立に削らない。UV/PBR連続性、法線・接線、川の上下流、道路の段差、LOD切替、衝突・破壊/修復状態を検証。JSONに項目があるだけでレンダラー実装済みとはみなさない。

## 6. 登録・進捗更新のルール
台帳の `taskId` を工程管理キー、`assetId` を既存マスタIDとする。各項目に `status`（not_started/in_progress/blocked/qa_pending/completed）、`sourceStatus`、`masterAssetId`、`glbPath`、`pbrPaths`、`qualityStatus`、`approval`、`verification`、担当・開始・完了時刻を記録。
工程完了は **GitHub登録済みの実物＋自動テスト＋必要な目視/実機検証** が揃った場合のみ。コミットだけで公開完了としない。変更時は本書・台帳・CHECKPOINTに対象、原因、SHA、検証、公開状態、未解決を記載する。
開発は `dev2-objects`、統合 `dev2`、公開 `hai-gin-rpg-dev2`。旧DEV/STAGE/PROD/MAIN/OWには触れない。

## 7. 現在の進捗
- **完了**: 78項目の日本語定義、用途分類、10工程の依存関係、機械可読台帳の登録。
- **未完了**: 既存GLBとIDの突合、78項目の生成/修正、共通ベースへのランタイム接続、800区画配置、区画LOD、実機QA、公開。
- **進捗**: 工程管理の設計登録は完了。制作工程P0〜P9の完了数は **0/10**。78件の制作完了数 **0/78（台帳上・未監査）**。


## 8. ベースを最上位とする材料階層（確定・2026-12-29）
ユーザー確定方針: 河床・湖底・滝の落差・道路の形状/幅/勾配/接続は共通ベースのパラメータで制御し、水面・流水・泡・飛沫などの表示要素のみを独立オブジェクトとして参照する。地形専用GLBの量産を行わない。

階層は **世界 → 大陸 → 区画 → ベース配置ID → 6面 → 材料レイヤー**。ベース配置を地形・材料の所有単位とし、各面の材料は `materialPlacementId` で識別する。原本PBR/GLBは共有マスタ参照とし、配置ごとの複製原本を作らない。

材料の区分（`materialCategory`）:
1. **テクスチャ**: `pbr_surface`。草原・土・砂・岩・雪等のPBR材質、UV、混合率、季節別差分。
2. **植生**: `instanced_object`。花、草、低木、樹木等。植生の種類 `vegetationType`（flower/grass/shrub/tree等）と原本 `assetId` を参照し、密度・配置・成長状態を個別管理。
3. **水・環境演出**: 水面・流水・飛沫などのオブジェクト参照、および `environment` レイヤー。
4. **衝突・歩行・破壊**: 既存 `collision`/`walkability`/`destruction` レイヤーを配置材料と関連付ける。

**季節は材料区分と同じ階層の別オブジェクトではなく、各材料に適用する条件階層**とする。例: `ベース → 上面 → テクスチャ（草原）→ 花（野花）→ 季節（春/夏/秋/冬）` というUI上の絞り込み・編集導線を提供し、データは `materialPlacementId` と `seasonalVariants` で管理する。春の開花/夏の密度/秋の枯れ色/冬の非表示等を設定。季節を切り替えても配置IDは不変。

推奨配置データ例（**新しいエリンドル側の配置スキーマ案**。既存 `face-layer-stack.schema.json` にこの構造が実装済みという意味ではない）:
```json
{
  "basePlacementId": "ERD-BP-000001",
  "sectorId": "ERD-L-0001",
  "baseDefinitionId": "COMMON_TERRAIN_BASE_V2",
  "faces": {
    "top": {
      "materials": [
        {
          "materialPlacementId": "ERD-MAT-000001",
          "materialCategory": "texture",
          "layerType": "pbr_surface",
          "assetId": "ERD_SURFACE_GRASSLAND",
          "regionUV": [0, 0, 1, 1],
          "seasonalVariants": {
            "spring": {"colorVariant": "fresh_green"},
            "summer": {"colorVariant": "deep_green"},
            "autumn": {"colorVariant": "dry_green"},
            "winter": {"snowCoverage": 0.7}
          }
        },
        {
          "materialPlacementId": "ERD-MAT-000002",
          "materialCategory": "vegetation",
          "vegetationType": "flower",
          "layerType": "instanced_object",
          "assetId": "ERD_VEGETATION_WILDFLOWER",
          "parentMaterialPlacementId": "ERD-MAT-000001",
          "seasonalVariants": {
            "spring": {"visible": true, "density": 0.8},
            "summer": {"visible": true, "density": 0.5},
            "autumn": {"visible": true, "density": 0.1},
            "winter": {"visible": false, "density": 0}
          }
        }
      ]
    }
  }
}
```
ID管理: `basePlacementId` 削除時に所有材料 `materialPlacementId` と植生等の配置子レコードを連鎖削除。材料更新は配置IDとrevisionを維持。共通テクスチャ原本、GLB、他のベース配置を削除しない。隣接面は境界/UV/法線を再評価する。

工程修正: P1は共通ベースの地形形状パラメータ検証、P2は6面の材料区分・PBR・季節条件、P3はベース形状上の水演出、P4はベース形状上の路面と独立橋/ガードレール、P5は花/草/木等の原本と季節別配置、P7は800区画での材料階層配置、P8は区画単位のLOD・最適化。実装時は既存の面レイヤースキーマとエリンドル側の配置拡張を接続し、UI/レンダラー/保存/QAを別途実装・検証する。
