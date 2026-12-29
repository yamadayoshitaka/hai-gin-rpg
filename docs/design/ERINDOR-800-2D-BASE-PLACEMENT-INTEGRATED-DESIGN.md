# SILVER REIGN — エリンドル800区画・2Dベースインスタンス配置 統合内部詳細設計書
版: v1.0 / 2026-12-29 / 対象ブランチ: `dev2-objects`
状態: **設計書登録。2D編集UI、CRUD、接合ソルバ、3D反映の新規実装・CI・公開は未完了。**

## 1. 目的と確定事項
- 世界管理は **世界（World）→大陸（Continent: エリンドル）→800区画（Sector）** を維持。世界管理機能が階層・区画IDの正本。
- 2Dマップ編集は「世界管理→大陸選択→800区画から区画選択→選択区画の2D編集→共通地形ベースをインスタンス化して配置」。
- 800区画はベース800個という意味ではない。1区画に0～N個の可変サイズの共通ベースインスタンスを配置する。
- **登録・更新・削除は2Dマップ上の配置ベース1個（`basePlacementId`）を操作する意味**。世界/大陸/区画や共通ベース原本のCRUDではない。
- 2D配置データが唯一の正本。保存後に接合補正・形状生成・PBR/LOD/衝突最適化・検証を経て3Dへ反映。3Dから配置を直接編集しない。
- 旧DEV/STAGE/PROD/MAIN/OW、削除済み旧2D/3Dマップビューアは復活・変更しない。共通GLB・共通素材・オブジェクト一覧は保護。

## 2. 世界管理と配置の責務分離
```text
世界管理 [正本: worldId]
  └─ 大陸: エリンドル [continentId]
      └─ 陸地800区画 [sectorId, 区画輪郭・所属・世界座標]
          └─ 2D編集画面 [配置データ正本]
              ├─ BasePlacement B001 [basePlacementId]
              │   ├─ 6面レイヤー
              │   ├─ 配置オブジェクト
              │   ├─ 衝突/歩行/破壊状態
              │   └─ 接続/派生メッシュ/LOD
              ├─ BasePlacement B002
              └─ ... 0～N個
```
- 世界管理が `worldId/continentId/sectorId` の存在と所属を決定し、2Dは参照・検証のみ行う。ベースCRUDで世界管理レコードを変更しない。
- 2Dは選択区画の編集コンテキストを取得し、配置データを読み込む。区画変更時は未保存編集を明示処理。
- 800区画は論理陸地区画。周囲の海・島は世界管理の別定義とし、海を陸地800に加算しない。
- 40×20は旧設計上の索引案であり、実際の不規則な大陸輪郭や区画境界を長方形に固定する条件ではない。
- 区画境界をまたぐ配置の所有区画決定と越境許可条件は実装前に確定する。暫定的に複数区画へ同一ベースを重複登録しない。

## 3. 共通ベース原本とインスタンスの関係
### 3.1 正本ファイル
- `dev2-modules/objects/map-tiles/common-terrain-base/terrain-config.example.json` : `COMMON_TERRAIN_BASE_V2`
- `dev2-modules/objects/map-tiles/common-terrain-base/face-layer-stack.schema.json` : `COMMON_TERRAIN_LAYERED_V1`
- 両者は**共通マスタの定義**であり、2Dの配置操作では変更しない。
- `COMMON_TERRAIN_BASE_V2.glb` と `COMMON_TERRAIN_LAYERED_V1.glb` は共通資産として保護。

### 3.2 ベースの形状・環境パラメータ（既存JSON準拠）
```json
{
  "objectId": "COMMON_TERRAIN_BASE_V2",
  "parameters": {
    "widthM": 10, "depthM": 8, "thicknessM": 2,
    "elevationM": 5, "heightOffsetM": 0,
    "slopeAngleDeg": 12, "slopeDirectionDeg": 90,
    "rotationDeg": 0
  },
  "geometry": {
    "subdivisionsX": 8, "subdivisionsZ": 8,
    "corners": {
      "northWestHeightM": 0, "northEastHeightM": 0,
      "southWestHeightM": 0, "southEastHeightM": 0,
      "roundingRadiusM": 0, "smoothing": true
    },
    "connections": {
      "north": "auto", "east": "auto", "south": "auto", "west": "auto",
      "heightToleranceM": 0.001, "seamCorrection": true
    },
    "exposedFaces": {
      "mode": "auto", "generateSideWalls": true, "closeBottom": true,
      "sideMaterialId": "terrain_side", "cornerFill": true
    }
  },
  "environment": {
    "season": "winter", "weather": "snow", "temperatureC": -3,
    "timeOfDay": "night", "wetness": 0.2, "snowCoverage": 0.8
  }
}
```
数値は**既存サンプル値**であり、すべての配置ベースが10m×8mや冬で固定という意味ではない。

### 3.3 2D配置インスタンス（新規設計レコード）
```json
{
  "basePlacementId": "stable-uuid",
  "baseDefinitionId": "COMMON_TERRAIN_BASE_V2",
  "worldId": "world-id-from-world-management",
  "continentId": "erindor-id-from-world-management",
  "sectorId": "ERD-L-0001",
  "revision": 1,
  "status": "active",
  "transform": { "positionM": [0, 0, 0] },
  "parameters": {
    "widthM": 10, "depthM": 8, "thicknessM": 2,
    "elevationM": 5, "heightOffsetM": 0,
    "slopeAngleDeg": 12, "slopeDirectionDeg": 90,
    "rotationDeg": 0
  },
  "geometry": {
    "subdivisionsX": 8, "subdivisionsZ": 8,
    "corners": {
      "northWestHeightM": 0, "northEastHeightM": 0,
      "southWestHeightM": 0, "southEastHeightM": 0,
      "roundingRadiusM": 0, "smoothing": true
    },
    "connections": {
      "north": "auto", "east": "auto", "south": "auto", "west": "auto",
      "heightToleranceM": 0.001, "seamCorrection": true
    },
    "exposedFaces": {
      "mode": "auto", "generateSideWalls": true, "closeBottom": true,
      "sideMaterialId": "terrain_side", "cornerFill": true
    }
  },
  "faceLayerPlacementIds": [],
  "objectPlacementIds": [],
  "connectionIds": [],
  "derivedArtifactIds": []
}
```
- `transform.positionM` はワールド配置座標。回転は既存JSONの `parameters.rotationDeg` を唯一の正本とし、二重定義を避ける。
- `basePlacementId` は配置ごとに新規発行、更新しても不変、削除後再利用禁止。
- 配置パラメータと6面レイヤーは**インスタンス独自**。同じ原本から複数配置しても独立編集可能。
- `baseDefinitionId` と `objectId` の対応は一意に検証。存在しない共通マスタを参照しない。
- これは提案する**配置レコード形式**であり、現行の共通ベースJSONに既に実装されているフィールドだとは主張しない。

## 4. 6面独立レイヤーの構造
`COMMON_TERRAIN_LAYERED_V1` の既存定義:
```text
BasePlacement
  ├─ top    [axes: x,z]
  ├─ front  [axes: x,y]
  ├─ right  [axes: z,y]
  ├─ back   [axes: x,y]
  ├─ left   [axes: z,y]
  └─ bottom [axes: x,z]
       └─ 各面に0～N個の独立LayerPlacement
```
- 各面の座標は `normalized-uv`、範囲0～1、`scales-with-base-dimensions`。
- レイヤー種別: `pbr_surface`, `instanced_object`, `environment`, `collision`, `walkability`, `destruction`。
- レイヤーフィールド: `id, order, regionUV, assetId, blendMode, opacity, parentLayerId, environmentResponse, collision, walkable, destructible`。
- 各面でPBR素材、草/花/岩/樹木/建造物など登録済みオブジェクトのインスタンス、歩行・衝突・破壊情報を独立管理。
- オブジェクトの面への固定は `facePlacementId` と `regionUV` を基準に再投影し、サイズ・傾斜・面取り変更でも位置を追従。
- 永続状態: `damaged/destroyed/harvested/repaired`。状態変更時に衝突を再評価。
- 既存スキーマの実装状況: `faceLayerRuntime=data_evaluator_implemented_not_renderer_integrated`、`environmentShader=not_implemented`、`collisionDestructionBinding=not_implemented`。**スキーマの存在と3D表示/物理実装を混同しない**。

## 5. ID・依存関係モデル
| ID | 対象 | 削除時 |
|---|---|---|
| `worldId/continentId/sectorId` | 世界管理の正本 | 変更禁止 |
| `basePlacementId` | 2D配置ベース1個 | 指定対象を削除 |
| `facePlacementId` | 6面の各面 | 所属ベースと連鎖削除 |
| `layerPlacementId` | 面の個別レイヤー | 所属ベースと連鎖削除 |
| `objectPlacementId` | 草・樹木・建造物等の配置 | 所属ベースと連鎖削除 |
| `collisionInstanceId` | 衝突・歩行・破壊の配置状態 | 所属ベースと連鎖削除 |
| `connectionId/portId` | ベース間接続・道路/河川ポート | 接続削除、隣接を再構築 |
| `derivedArtifactId` | 専有メッシュ/LOD/キャッシュ | 失効・回収 |
| `baseDefinitionId/assetId/glbMasterId/pbrMasterId` | 共通マスタ・原本 | **維持** |

- `owns` = 配置ベースが子データを排他的に所有。再帰削除。
- `references` = 共通マスタへの参照。配置削除時は参照を外すだけ。
- `connects` = 隣接ベースとの関係。相手ベースを削除せず接続を再計算。
- `derives` = 配置から生成した成果物。更新時失効・再生成、削除時回収。
- すべての永続IDは重複不可・再利用不可。名前・配列順・座標を主キーにしない。

## 6. 2D編集画面の操作仕様
1. 世界管理から大陸「エリンドル」を選択。
2. 800区画から区画を選択。区画境界と既存配置を読み込む。
3. オブジェクト一覧に登録された共通地形ベースを選択。
4. 「配置」で新しい `basePlacementId` を生成し、2D上の位置を決める。
5. 配置したベースの寸法、角度、高さ、傾斜、四隅、面取り、接続、6面レイヤー、立体オブジェクトを編集。
6. 「更新」は同一配置IDのrevisionを増加。「削除」は選択した配置ベースと所有子のみ削除。
7. 「保存」は区画の2D配置スナップショットを正本として確定し、接合・最適化・検証を実行。
8. 検証済みの派生成果物を3D表示へ反映。検査用仮承認と正式品質承認を混同しない。

### 6.1 登録
`createBasePlacement(sectorId, baseDefinitionId, placementParams, idempotencyKey)`
- 世界管理の区画・マスタ登録・配置パラメータ・素材参照を検証。
- 新ID、6面の配置レコード、所有関係、空間索引を作成。
- 隣接エッジを検出して接合計画を生成。登録の二重送信は冪等化。

### 6.2 更新
`updateBasePlacement(basePlacementId, expectedRevision, patch)`
- IDは不変。配置位置、回転、寸法、高さ、傾斜、レイヤー、配置物などを差分更新。
- 隣接接続、面別UV、オブジェクト固定、衝突、LODを再生成。
- 競合revisionは拒否。検証失敗なら旧revisionを保持。

### 6.3 削除
`deleteBasePlacement(basePlacementId, expectedRevision, planHash)`
- dry-runで対象の所有子、専有成果物、接続、隣接再構築対象を列挙。
- 指定ベースと**すべての所有子孫**（6面レイヤー、立体物配置、局所河川/道路ポート、破壊状態、専有キャッシュ等）を削除。
- 接続先の他ベースは残し、露出側面・角埋め・法線・衝突・LODを再計算。
- 共通ベース原本、共通GLB、PBR素材、オブジェクトマスタ、世界・大陸・800区画は**削除しない**。
- 共有物理キャッシュは参照数0の場合のみ回収。墓標と監査ログを保持。参照切れ0をゲートにする。

## 7. 接合・継ぎ目・面取り・補正の内部アルゴリズム
### 7.1 座標・高さ
- X東/Y上/Z北、単位m。ワールド変換は平行移動と `rotationDeg` を適用。
- 傾斜平面・四隅高さ・地形残差を合成するが、既存生成器の演算順は実装前に照合し二重加算しない。
- 共有境界・共有角はワールド座標の正本を持つ。局所ベースごとに境界高さを独立決定しない。
- 既存の接続許容値 `heightToleranceM=0.001`（1mm）を維持。

### 7.2 サイズ・分割数の異なるベースの接続
- 回転を含む実形状と空間索引で隣接候補を検出。
- 境界が部分的に重なる場合は共有エッジを分割。各側のサンプル位置の和集合を作り、双方の境界を再分割。
- 共有高さを一度だけ計算し、両側に反映。境界から内側の複数頂点列へ滑らかに補間。
- Tジャンクションを0にし、境界位置誤差を1mm以下にする。

### 7.3 面取り・角埋め
- `roundingRadiusM` と `smoothing` を使用。**内部共有角は各ベースが勝手に面取りしない**。
- 露出角のみ輪郭を円弧/Bezier等で補正。半径上限の初期案は `min(requestedRadius,0.02*min(widthM,depthM),0.45*adjacentEdgeLength)`。この式はエリンドル側の追加設計で、既存JSONの実装値ではない。
- 3～4ベースの共有角・凹角は共有角グラフを使い欠損面を埋める。
- 崖は上端/下端を別グループとして扱い、露出側壁を生成。道路・橋台・建物基礎の固定輪郭は勝手に丸めない。

### 7.4 法線・PBR・6面UV
- 接続面の法線/接線を再計算し、通常地表の見た目を連続化。崖のハードエッジは維持。
- 6面の正規化UVをサイズ・面取り後の形状へ再投影。
- PBRの継ぎ目はワールド投影/材質ブレンド等で解消。亀裂をデカールで隠して合格としない。
- 内部共有側面は描画・衝突の重複を抑制し、破壊後の露出に備えて再生成可能にする。

### 7.5 河川・道路・海岸
- 河川ポート: 中心/幅/河床高/水面高/流向を接続。滝は落差を専用接続として扱う。
- 道路ポート: 中心線/幅/路面高/横断勾配を接続。橋は橋台と地形を整合。
- 海岸: 世界管理の本土輪郭で地表をクリップし、海面は別データとして接続。海岸の砂浜/崖/護岸ごとに側壁を処理。
- 拘束の初期優先順位: 固定構造物基礎→水位/河床→主要道路→自然地形→装飾。矛盾はQAエラー。

### 7.6 LOD・最適化
- 近/中/遠LODで共有境界アンカーを維持。異LOD接合時に追加頂点を再投影し亀裂を抑止。
- GLB・LOD・インスタンシング・PBR結合をPixel 8aを目標に最適化。
- 負荷・FPS/VRAMの閾値は実機測定後に確定。30秒等の未検証性能を保証しない。

## 8. 保存・3D反映パイプライン
```text
2Dで配置/更新/削除
  ↓
変更対象basePlacementIdと所有子の検証
  ↓
2D配置スナップショット（revision）を保存
  ↓
隣接ベースの共有境界/角/Tジャンクション解決
  ↓
高さ補正 → 面取り/側面 → 法線/UV
  ↓
6面レイヤー/立体配置/河川・道路/衝突の再投影
  ↓
GLB/LOD/インスタンシング/負荷最適化
  ↓
QAゲート（失敗は正式反映をブロック）
  ↓
3D表示へ保存revisionの成果物を反映
```
- 保存とビルド・公開は別の状態遷移。ビルド失敗時に古い3D成果物を新revisionのものと誤表示しない。
- GitHubの複数ファイル更新は完全原子的ではないため、manifest revision、staging、ジャーナル、reconcileで整合性を担保する。
- 検査用仮承認配置は取り消し可能で、正式承認とは区別する。

## 9. 実装モジュールとAPI案
```text
world-management (既存正本)
  └─ sector selector
2d-map-editor (新規設計)
  ├─ sector-loader
  ├─ base-placement-controller
  ├─ face-layer-editor
  ├─ dependency-graph
  ├─ deletion-planner
  ├─ map-snapshot-store
  └─ save-and-build-dispatcher
terrain-connection (新規設計)
  ├─ shared-edge-topology
  ├─ boundary-resampler
  ├─ chamfer-corner-fill
  ├─ pbr-face-projector
  ├─ road-water-ports
  ├─ collision-and-destruction-sync
  └─ lod-stitcher
```
```text
POST   /map/base-placements
PATCH  /map/base-placements/{basePlacementId}
POST   /map/base-placements/{basePlacementId}/delete-plan
DELETE /map/base-placements/{basePlacementId}
GET    /map/base-placements/{basePlacementId}/dependencies
POST   /map/sectors/{sectorId}/save
POST   /map/base-placements/integrity-check
```
上記は内部API/モジュール**案**であり、現時点で稼働しているAPIを意味しない。

## 10. QA受入条件
| ID | 検証 | 合格条件 |
|---|---|---|
| W01 | 世界→大陸→区画→2D | 世界管理のID・800区画集合が不変 |
| P01 | 同一共通ベースから複数配置 | 配置ID一意、独立編集可能 |
| P02 | 保存・再読込 | ID/位置/寸法/6面設定が一致 |
| P03 | 配置移動・回転・寸法変更 | ID不変、revision増加、接続再構築 |
| P04 | 配置ベース削除 | 所有子全削除、共有GLB/マスタ保護 |
| P05 | 隣接ベースB削除 | C維持、接続/側壁/LOD再構築 |
| G01 | 異寸法・異分割の隣接 | Tジャンクション0、境界誤差<=0.001m |
| G02 | 3～4ベース角・面取り | 穴/重複/自己交差0 |
| G03 | 平地・斜面・崖 | 法線/側壁/衝突が整合 |
| L01 | 6面PBR・立体配置 | UVと面固定の破綻0 |
| R01 | 川/滝/道路/橋/海岸 | ポート・水位・路面の整合 |
| O01 | LOD0/1/2混在 | 境界亀裂0、登録済みGLBのみ |
| I01 | 800区画全体の参照整合 | 重複ID0、参照切れ0、誤削除0 |
| F01 | 障害/競合/回帰 | 旧revision維持、最大5回で人手判定 |

## 11. 保護対象・未解決事項
- 旧DEV/STAGE/PROD/MAIN/OWを変更しない。削除済み旧マップビューアを復元しない。
- 世界管理の実IDと800区画の境界ポリゴン、越境ベースの所有規則は実装前に照合・確定する。
- `build-parameterized-terrain.py` の四隅/傾斜/面取りの実演算と既存ランタイムの実装状況をコード監査する。
- 2D編集UI、配置ID管理、接合補正、6面レイヤー描画/物理連携、保存後3D反映、テスト実行は未完了。
- 設計書の登録自体は既存配置・マスタ・GLBを変更・削除しない。

## 12. 参照設計書
- `docs/design/ERINDOR-800-DETAIL-DESIGN-V1.md`
- `docs/design/ERINDOR-800-BASE-UNIT-MAP-DESIGN.md`
- `docs/design/ERINDOR-800-BASE-JSON-COMPATIBILITY.md`
- `docs/design/ERINDOR-800-SEAM-CHAMFER-CORRECTION.md`
- `docs/design/ERINDOR-800-BASE-CONNECTION-INTERNAL-DESIGN.md`
- `docs/design/ERINDOR-800-ID-LIFECYCLE-INTERNAL-DESIGN.md`

## 13. 更新履歴
2026-12-29 v1.0: 世界→エリンドル→800区画の固定階層、2Dのベースインスタンス配置、共通ベース/6面JSON、配置単位ID CRUDと依存削除、継ぎ目/面取り/補正、保存・最適化・3D反映、QAを独立した統合内部詳細設計書として新規整理。
