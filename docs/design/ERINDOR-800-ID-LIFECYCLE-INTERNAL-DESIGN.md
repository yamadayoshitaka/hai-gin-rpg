# SILVER REIGN DEV2 — マップ上のベース配置ID管理・登録／更新／削除 内部詳細設計 v2
日付: 2026-12-29 / ブランチ: dev2-objects / **設計のみ、未実装**

## 0. v1からの重要な訂正
本機能は**マップへの共通地形ベース配置のCRUD**である。操作単位は常に**配置ベース1個**。世界区画の削除、共通マスタ削除、GLB原本削除、素材ファイル削除は本機能の対象外。v1のマスタ削除・共通GLB削除の連鎖処理案は本機能には適用しない。

- CREATE: 共通ベースをマップへ配置して `basePlacementId` を発行。
- UPDATE: `basePlacementId` を維持し、位置・寸法・高さ・傾斜・面取り・6面レイヤー・配置物等を更新。
- DELETE: `basePlacementId` を指定し、その配置に**所有従属**する全データを削除。共有定義や原本は維持。
- 800区画は配置先の論理コンテナ。区画IDは所有者・空間検索用であり、CRUDの最小単位ではない。

## 1. ID設計
- `basePlacementId`: UUIDv7等の不変ID。削除後再利用不可。
- `baseDefinitionId`: `COMMON_TERRAIN_BASE_V2` 等の共通定義参照。削除不可。
- `sectorId`: `ERD-L-0001` 等。配置位置から求める所属区画。
- `facePlacementId`: `basePlacementId + faceKey` から安定導出。6面 `top/front/right/back/left/bottom`。
- `layerPlacementId`, `objectPlacementId`, `connectionId`, `portId`, `collisionInstanceId`, `derivedArtifactId`: 各配置に属する固有ID。
- 共有エッジ/角の接続レコードは両端 `basePlacementId` を持つ。片側削除時は接続レコードを除去して相手を再計算する。
- `assetId`, `objectMasterId`, `glbMasterId`, `pbrMasterId`: 参照専用。CRUDによる物理削除禁止。
- 表示IDを付ける場合もcanonical IDとは別に管理。座標・ファイルパス・配列番号を主キーにしない。

## 2. 配置レコード
```json
{
  "basePlacementId": "uuid-v7",
  "baseDefinitionId": "COMMON_TERRAIN_BASE_V2",
  "sectorId": "ERD-L-0001",
  "revision": 1,
  "status": "active",
  "transform": {"positionM":[0,0,0],"rotationDeg":0},
  "parameters": {"widthM":10,"depthM":8,"thicknessM":2,"elevationM":5,"heightOffsetM":0,"slopeAngleDeg":12,"slopeDirectionDeg":90},
  "geometry": {"subdivisionsX":8,"subdivisionsZ":8,"corners":{"northWestHeightM":0,"northEastHeightM":0,"southWestHeightM":0,"southEastHeightM":0,"roundingRadiusM":0,"smoothing":true},"connections":{"north":"auto","east":"auto","south":"auto","west":"auto","heightToleranceM":0.001,"seamCorrection":true},"exposedFaces":{"mode":"auto","generateSideWalls":true,"closeBottom":true,"sideMaterialId":"terrain_side","cornerFill":true}},
  "faceLayerPlacementIds": [],
  "objectPlacementIds": [],
  "connectionIds": [],
  "derivedArtifactIds": []
}
```
これは**配置レコード案**であり、既存の共通ベースJSON本体の変更ではない。共通レイヤー `COMMON_TERRAIN_LAYERED_V1` は面別 `regionUV`、`pbr_surface/instanced_object/environment/collision/walkability/destruction` を維持。

## 3. 所有依存グラフ
```text
Map
 └─ Sector（配置先）
     └─ BasePlacement ID = B（CRUDルート）
         ├─ FacePlacement(B,top/front/right/back/left/bottom)
         │   └─ LayerPlacement / face-bound object instances
         ├─ ObjectPlacement / vegetation placement
         ├─ CollisionInstance / walkability / destruction state
         ├─ LocalPort / local road/river segment
         └─ DerivedMesh / LOD / PBR bake / local cache
B ── references ──> COMMON_TERRAIN_BASE_V2 (維持)
B ── references ──> GLB / PBR / object registry (維持)
B ── connects ────> adjacent BasePlacement C (Cは維持)
```
- `ownedByBasePlacementId=B` の全レコードが削除閉包に入る。依存の深さに上限を設けない。
- 配置Bを参照する**配置専用**接続・派生物は無効化・削除・再構築する。共有GLB原本等は絶対に削除閉包へ入れない。
- `BasePlacement C` はBの子ではない。Cの接続・露出面・法線・衝突・LODだけを更新する。
- B上のオブジェクト配置は削除するが、オブジェクトマスタは維持。
- Bにまたがる河川・道路はBに属する局所セグメント/ポートを除去し、グローバルな河川・道路定義は維持。接続断のQAを行う。

## 4. 登録
1. `baseDefinitionId` が共通レジストリに存在することを検証。
2. 配置位置/寸法/回転/標高/面レイヤー/参照素材を検証。
3. 新しい `basePlacementId` を発行し、所有子レコードに同IDを付与。
4. 空間索引から隣接ベースを検出し、共有エッジ/角と接続ポートを生成。
5. 接合・面取り・法線・UV・衝突・LODを検証し、マップの保存スナップショットを更新。
6. `idempotencyKey` による二重登録防止。

## 5. 更新
- `basePlacementId` をキーに `expectedRevision` と一致する場合のみ更新。IDは不変。
- 位置/サイズ変更により所属区画が変わっても同一配置IDを維持し、sectorIdと空間索引を更新。
- 面レイヤーの追加・削除は当該ベースの所有子に限定。隣接する接続は差分再構築。
- 共通GLB/PBR/ベース定義を更新するのではなく、**配置側の参照・パラメータを更新**。
- 検証失敗時は変更を確定せず旧revisionを保持。

## 6. 削除 — 配置ベース1個に限定
```text
deleteBasePlacement(basePlacementId, expectedRevision):
  B = lookupActivePlacement(basePlacementId)
  assertRevisionAndAuthorization(B)
  owned = recursiveDescendants(ownerBasePlacementId=B.id)
  touching = connectionsAndPortsTouching(B.id)
  adjacent = survivingNeighborPlacementIds(touching)
  plan = {delete: [B, ...owned, ...touching],
          rebuild: adjacent,
          preserve: [allSharedMasters, allOtherBasePlacements]}
  validatePlanNoMasterOrNeighborDeletion(plan)
  stageNewMapSnapshot(plan)
  validateNoDanglingPlacementReferences()
  validateNeighborSeamsAndPorts()
  commitMapSnapshotAtomically()
  enqueueGarbageCollection(placementOwnedDerivedArtifactsOnly)
  recordAuditAndTombstone(B.id)
```
- `owned` には6面レイヤー、植生/建物等の配置、専有メッシュ、LOD、衝突、破壊状態、局所キャッシュを含める。
- 接続先のCは**削除しない**。CのB向きの接続情報を取り消し、露出面/角埋めを再計算する。
- 他ベースも参照する物理キャッシュは生存参照があれば保持。GLB原本・共通テクスチャは常に保持。
- 削除対象の局所キャッシュ回収が未完了なら `pending_gc` として追跡。完了を偽装しない。

## 7. トランザクション・安全性
- `planDeleteBasePlacement` で対象B、所有子数、接続数、隣接再構築数をdry-run表示。
- `commitDeleteBasePlacement` でID、revision、graphRevision、planHashを再検証。
- GitHub上の複数ファイル更新は原子的でないため、単一マップmanifestの新revisionをstaging→検証→commitで切替え、派生物はジャーナルに基づいて後追い再構築する設計。
- 旧DEV等への書込を禁止。監査ログと削除ID墓標を保持。復元は明示操作のみ。
- UIの削除確認は**ベース1個**を対象にし、関連配置データの削除件数と隣接再構築件数を表示。

## 8. 内部API契約（新規案、未実装）
```text
POST   /map/base-placements
PATCH  /map/base-placements/{basePlacementId}
POST   /map/base-placements/{basePlacementId}/delete-plan
DELETE /map/base-placements/{basePlacementId}?expectedRevision=N&planHash=...
GET    /map/base-placements/{basePlacementId}/dependencies
POST   /map/base-placements/integrity-check
```

## 9. 必須テスト
- Bを登録→6面子レコードがBに所有され、共通GLBは参照のみ。
- Bを移動/回転/寸法変更→ID不変、revision増加、旧接続を消し新接続を生成。
- B削除→全所有子が消える、Bを参照する配置レコード0、共有GLB/マスタは残る。
- B削除→隣接Cは残り、接続・側面・LODが再計算される。
- B削除→B上の樹木配置は消えるが、樹木の共通マスタは残る。
- B削除→道路/河川のB側局所ポートが消え、残存側の切断を検出。
- 競合revision、処理中断、二重削除、所有循環、共有キャッシュを検証。
- 800区画全体で配置ID重複0、参照切れ0、誤マスタ削除0、未修復接合0。
- 自動回帰最大5回、品質基準を緩和しない。

## 10. 実装状況
設計書の訂正のみ完了。配置CRUDエンジン、依存削除実装、800区画への適用、CI、公開は未実施。既存マスタ・GLB・配置データは今回削除していない。

## 11. 世界管理階層の不変条件（確定仕様）
- **世界（World）→大陸（Continent: エリンドル）→800区画（Sector）** が世界管理の唯一の階層。既存の世界管理機能・ID・区画数は変更しない。
- `BasePlacement` はSector内に配置される地形ベースの実体であり、**世界管理階層を追加・置換する概念ではない**。配置管理サブシステムの対象に限る。
- 世界管理が `worldId`, `continentId`, `sectorId` の存在・所属を決定する。ベース配置CRUDはそれらを参照するだけで、世界・大陸・区画を登録/更新/削除しない。
- 配置時に `sectorId` を検証。区画間移動時は同一 `basePlacementId` の所属参照のみ更新し、800区画の構成を変えない。
- ベース削除はその配置に所有従属するレイヤー・配置物・専有派生データを削除し、世界・大陸・区画、共通ベースマスタ・GLB原本を保持。
- 800区画は地形ベースの個数ではない。各区画に0..N個のベースを配置できる。
- 旧来の40×20インデックス案は区画の実際の形状や世界管理構造を規定するものではない。世界管理の既存定義との整合が確定するまで物理区画形状を固定しない。
- 受入テスト: ベースCRUDの前後で世界ID、大陸ID、800区画ID集合が完全一致すること。世界管理データへの書き込みが0件であること。

## 12. 2D配置UIの確定導線（2026-12-29）
- 世界管理 → 大陸（エリンドル）選択 → 800区画から区画選択 → **選択区画の2D編集画面** → 登録済み共通ベースのインスタンスを配置。
- 2D画面は配置インスタンスの作成・移動・回転・寸法/標高/傾斜/面別レイヤー編集・削除を行う**正本編集画面**。3D表示は保存済み配置の派生結果であり、3D側からマップ配置を直接変更しない。
- `worldId/continentId/sectorId` は世界管理から受け取り、2D側は読み取り・所属検証に利用。区画ID集合・大陸定義・世界定義は2D配置CRUDで変更しない。
- 共通ベースのオブジェクト一覧登録済み `baseDefinitionId` を選び、**新規 `basePlacementId`** を発行して配置する。共通ベース原本GLBは参照のみ。
- ベースの位置・向き・サイズ・四隅高さ・接続設定・6面レイヤーは配置インスタンスのデータ。原本JSONを上書きしない。
- 区画境界を跨ぐベースの配置は、世界管理の区画所属を一意に定めつつ、隣接区画との境界接合グラフで共有する。越境可否・所属判定規則は実装前に別途確定する。
- 保存時: 2D配置スナップショットをコミット → 共通境界の接合・面取り・補正 → PBR/衝突/LOD最適化 → QA → 3D反映。QA失敗は正式反映しない。仮承認検査用反映は正式承認と区別する。
- 削除操作は選択 `basePlacementId` 1件をルートとし、従属配置・面レイヤー・専有キャッシュ・接続を再帰削除。隣接ベースや共有GLB原本は保持。
- 削除済み旧2D/3Dマップビューアの復活を意味しない。ここでいう2D編集画面は**新しい確定導線の機能仕様**であり、実装・公開は未実施。
- 受入テスト: 大陸→区画→2D→配置→保存→再読込でID/位置/パラメータ一致、削除後の参照切れ0、世界管理の800区画ID不変、原本資産不変。
