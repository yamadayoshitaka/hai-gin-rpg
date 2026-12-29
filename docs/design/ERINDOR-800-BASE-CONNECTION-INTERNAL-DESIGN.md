# SILVER REIGN DEV2 — エリンドル共通ベース接合・面取り・補正 内部詳細設計 v1
日付: 2026-12-29 / 対象: dev2-objects / **設計のみ・未実装**
上位仕様: `ERINDOR-800-SEAM-CHAMFER-CORRECTION.md`, `ERINDOR-800-BASE-JSON-COMPATIBILITY.md`
既存正本: `dev2-modules/objects/map-tiles/common-terrain-base/terrain-config.example.json`, `face-layer-stack.schema.json`
旧DEV/STAGE/PROD/MAIN/OW、削除済み旧2D/3Dマップビューアは対象外。

## 1. 責務・不変条件
- WorldSector: 800個の論理陸地区画。TerrainBaseInstance: 各区画内の可変個数の `COMMON_TERRAIN_BASE_V2`。
- TerrainTopology: 全ベースを横断する境界線分・角頂点・Tジャンクションの共有正本。
- TerrainSurface: 高さ場/オーバーハング崖/面別PBRとインスタンスの投影。
- TerrainConnectionSolver: 配置・幾何接合・面取り・法線・UV・水路/道路・衝突・LODの順序制御。
- インスタンスの接続結果は `worldRevision` と `geometryHash` に紐付け、古いキャッシュを使用しない。
- **必須不変条件**: 境界位置差<=0.001m、共有角の一意性、内部面の重複生成なし、未登録GLB参照なし。

## 2. 座標・単位
- ワールド右手系: X東/Y上/Z北、m。各ベースのローカル `(u,v)` は上面 `[0,1]^2`。
- `T_world = T_translate * R_y(rotationDeg) * T_base`。傾斜は `slopeAngleDeg/slopeDirectionDeg` と四隅高さの合成規則を明示し二重適用を禁止。
- 推奨合成: `h(u,v)=elevationM+heightOffsetM+h_slope(u,v)+h_corner(u,v)+h_terrain(u,v)`。
- `h_corner` は四隅オフセットを双線形補間、`h_slope` は傾斜角と方向から平面勾配を計算、`h_terrain` は世界共有高さ場からの残差。どの要素が既存生成器で実際に適用されるかは実装監査で照合する。
- 頂点/接続計算は浮動小数点64bit、GLB書き出し時にfloat32変換。大陸座標が大きい場合はチャンク原点を引いて精度維持。
- ワールド座標の量子化キーは1mm刻み。ただし**キー量子化だけで頂点を動かさず**、同一正本の計算結果を共有する。

## 3. 内部データモデル（既存スキーマへの非破壊的な外部拡張）
```ts
type Vec3 = [number,number,number];
type EdgeSide = 'north'|'east'|'south'|'west';
type BaseInstance = {
  baseInstanceId: string; sectorId: string;
  objectId: 'COMMON_TERRAIN_BASE_V2';
  parameters: Record<string,number>; // 既存JSONと同名
  geometry: unknown;                  // 既存JSONと同構造、生成前に検証
  faceLayerStackRef: string;
  transform: { originM: Vec3; rotationDeg: number };
  edgeRefs: Partial<Record<EdgeSide,string>>;
  worldRevision: string;
};
type SharedEdge = {
  edgeId: string; ownerIds: string[];
  curveXZ: [number,number][]; // 世界座標の折れ線、端点順序を正規化
  sampleParameters: number[]; // 両側の頂点位置の和集合、0..1
  heightsM: number[];         // 共有正本、同じ配列から両側を生成
  normals: Vec3[];            // 法線は隣接両面から面積加重
  connectionType: 'terrain'|'cliff'|'river'|'road'|'coast';
};
type SharedCorner = {
  cornerId: string; worldPositionM: Vec3; incidentEdgeIds: string[];
  chamferRadiusM: number; exposed: boolean;
};
type SolverReport = {
  maxEdgePositionErrorM: number; tJunctionCount: number;
  openBoundaryCount: number; normalAngleMaxDeg: number;
  uvMismatchCount: number; collisionGapCount: number;
  waterSlopeViolations: number; roadPortMismatchCount: number;
  qaStatus: 'pass'|'fail'|'not_run';
};
```
- `connectionType` は内部メタデータであり、既存 `geometry.connections.north/east/south/west` の `auto` 等の値を置換しない。
- `faces.top/front/right/back/left/bottom` は既存の `COMMON_TERRAIN_LAYERED_V1` のまま維持する。

## 4. 境界検出・共有頂点の生成
### 4.1 候補抽出
1. インスタンスAABBを空間インデックスへ登録（回転を含む実ポリゴンも保持）。
2. 隣接AABB候補に対しXZ平面の線分重なり・交差・端点一致を判定。高さだけが異なる場合は `cliff` / 段差として分類。
3. 同一境界の方向を辞書順に正規化し、`edgeId=hash(worldId,canonicalEndpointSequence,revision)` を生成。
4. ベース外周のうち接続相手のない箇所は外周/海岸/崖/未配置ギャップのいずれかへ分類。意図しない未配置ギャップは不合格。

### 4.2 異分割数・異寸法
- ベースAの境界サンプル `SA` とBの `SB` をワールド線分長のパラメータtへ変換。
- `S=sort(unique(SA∪SB∪{0,1}))` とし、**両側のメッシュ境界をSで再三角形分割**。大きいベースに小さいベースが2個接する場合は境界を複数 `SharedEdge` に分割。
- 各tの高さは共有ワールド高さ場を一次正本として計算。河岸・道路など拘束条件を加えた結果を一度だけ評価し両側に渡す。
- 既存 `geometry.connections.heightToleranceM=0.001` をゲート値に採用。超過時は双方の局所境界値を独立補正するのではなく、正本高さを使って内側2〜3頂点列を滑らかに補間する。
- 境界に接する崖面の上下頂点は同一位置に潰さず、上端/下端を別の位相グループとして保持する。

### 4.3 補間・法線
- 境界から内側の補正距離wを `min(0.25*baseMinDimension,2*localGridStep)` の初期値とし、地形用途別に調整。
- `h_new=h_old+(h_target-h_edgeOriginal)*smoothstep(1-d/w)`、`smoothstep(t)=3t²-2t³`、tは0〜1へクランプ。
- 共有境界法線は隣接三角形の面積加重和を正規化し、同じ法線を両側へ書き込む。ただし崖の意図的なハードエッジは別法線グループ。
- 境界位置・法線の一致はLODごとに検証。法線連続は通常地表の目標角差1°以下、ハードエッジは除外。

## 5. 面取り・角埋め
- 既存 `geometry.corners.roundingRadiusM` と `geometry.corners.smoothing`、`geometry.exposedFaces.cornerFill` を尊重。
- 角分類: `internal_shared` / `external_exposed` / `coastline` / `cliff` / `road_edge` / `building_foundation`。
- `internal_shared` は半径0として各ベースが勝手に角を削らない。接続した地形全体を曲げる場合は共通輪郭正本で処理。
- `external_exposed` は `r=min(requestedRadius,0.02*min(widthM,depthM),0.45*adjacentEdgeLength)` を初期上限候補。既存JSONの仕様値ではなくエリンドル側設計値。
- 2D角の前後接線から円弧または二次Bezierで輪郭を作り、最大弦偏差0.005m以下となるよう分割。3D高さは共有高さ場で再評価。
- 凹角・3〜4ベース共有角は共有 `SharedCorner` の扇形三角形で埋める。面の重複・裏返り・自己交差をQA。
- 崖の角は必要に応じて面取りを抑制し、露出側面メッシュで閉じる。道路・橋台・城壁基礎は曲線化してはならない固定エッジを指定できる。

## 6. 面別PBR/UV・立体物・破壊状態
- 6面 `top/front/right/back/left/bottom` の `regionUV` は各面で0〜1正規化。形状変形後は面のローカル投影基底で再計算。
- PBR材質の見た目の連続はUV座標一致だけでなく、同一ワールド投影/トライプラナー投影または重みブレンドで保証する。側面と上面は異なる材質可。
- 面取りで増えた面は、最も近い露出面のレイヤー設定を引き継ぐが、`instanced_object` は自動複製しない。
- `collision/walkability/destruction` レイヤーは再投影し、`damaged/destroyed/harvested/repaired` 状態を永続IDで維持。衝突再構築は形状ハッシュ変更時のみ。
- 内部共有面はレンダリング・衝突とも重複生成を抑制。ただし破壊後に露出する可能性のある面は再生成可能な定義を保持。
- 既存スキーマに `environmentShader` と `collisionDestructionBinding` の未実装表示があるため、設計を実装済みとは扱わない。

## 7. 河川・道路・海岸の拘束ソルバ
- 河川: 各接続ポートは中心座標、幅、河床Y、水面Y、流れ方向を保持。下流側水面Y<=上流側水面Y（滝の落差は専用接続）。湖は一定水位、出水点のみ勾配。
- 道路: ポート中心・左右端・路幅・接線方向・路面Y・横断勾配を共有。山道は道路中心線を地形より優先して切土・盛土、橋は橋台で地形と接続。
- 海岸: 本土陸地ポリゴンを先に確定し、外周ベースの地表をクリップ。海面は別データ集合。海岸線は砂浜/崖/港湾護岸の属性により異なる側壁・面取り。
- 接続拘束の優先順位: 固定構造物基礎 > 水位・河床 > 主要道路 > 自然地形 > 装飾。矛盾は自動的に無理な形状へ曲げず、ソルバエラーとして報告。

## 8. LODと最適化
- LOD0/1/2は独立生成後も `SharedEdge.sampleParameters` のアンカーを保持。遠景LODは内側のみ簡略化、境界の端点と曲線制御点を固定。
- 異LOD隣接時は粗い側の境界サンプルへ細かい側を縫合し、境界上の追加点は同じ線分上へ再投影。スカートは遠景の補助手段で、近景の幾何亀裂を隠す代替にしない。
- 同一メッシュ・材質のベースをインスタンシングし、ユニークな形状はバッチ結合。Pixel 8a相当でのFPS・VRAMは実測後に閾値確定。

## 9. ソルバの実行順と擬似コード
```text
solve(world, sectors, baseInstances):
  validateSchemasAndRegistryRefs()
  classifyWorldCoastlineAndOpenEdges()
  topology = buildSpatialIndexAndCanonicalSharedEdges()
  topology = splitPartialOverlapsAndTJunctions(topology)
  for edge in topology.sharedEdges:
      edge.samples = unionAllAdjacentSampleParameters(edge)
      edge.heights = evaluateWorldHeightAndConstraintsOnce(edge.samples)
      resampleEveryAdjacentBase(edge)
      blendInteriorHeightCorrection(edge)
  buildSharedCornerGraph()
  chamferExposedCornersOnly()
  fillCornerGapsAndGenerateExposedSideWalls()
  recomputeNormalsTangentsAndFaceUV()
  solveWaterAndRoadPorts()
  reprojectSixFaceLayersAndInstanceAnchors()
  rebuildCollisionWalkabilityAndDestructionBindings()
  generateLODWithBoundaryAnchors()
  report = runGeometryAndGameplayQA()
  if report.fail: recordRegressionAndBlockPromotion(max=5)
  else: publishValidatedGeometryArtifact()
```
- QA前に自動公開しない。ここでいう `publishValidatedGeometryArtifact` は**成果物候補を作る内部工程**でありGitHub Pages公開とは別。

## 10. API/モジュール案
```text
terrain/connection/
  schema/erindor-base-instance.schema.json
  topology.mjs              # edge/corner canonicalization
  boundary-resampler.mjs    # T-junction/partial overlaps
  height-constraint.mjs     # slope/river/road/corners
  chamfer-builder.mjs       # exposed corners and fill
  face-layer-projector.mjs  # six-face PBR/instance mapping
  collision-sync.mjs        # walkability/destruction
  lod-stitcher.mjs          # mixed LOD edge constraints
  qa-gate.mjs               # regression log and acceptance
  *.test.mjs
```
モジュール名は**新規実装案**。既存ファイルの存在を主張しない。

## 11. テスト設計
| ID | 入力 | 期待 |
|---|---|---|
| S01 | 10mベース2枚、同一高さ | 境界誤差<=0.001m |
| S02 | 10m辺に5mベース2枚 | Tジャンクション0 |
| S03 | 異分割数8と16 | 境界サンプル一致 |
| S04 | 回転90°ベース | 接続面の方位を正規化 |
| S05 | 3〜4ベース角 | 角欠損/重複0 |
| S06 | 露出角面取り | 自己交差0、半径制限内 |
| S07 | 内部角面取り要求 | 共有境界に穴を作らない |
| S08 | 平地↔斜面↔崖 | 地表/側面/衝突整合 |
| S09 | 川↔川↔滝 | 水面・河床接続、逆勾配0 |
| S10 | 道路↔橋 | 幅・路面高さ・衝突連続 |
| S11 | 陸地↔海 | クリップと水面交差正常 |
| S12 | 6面PBR＋破壊 | UV破綻0、状態保持 |
| S13 | LOD0↔LOD2 | 境界亀裂0 |
| S14 | 800区画一括 | ID重複0、孤立0、全接続検証 |
| S15 | 5回失敗 | 基準緩和なし・手動判定待ち |
- 各テストは `geometryHash`, 入力JSON、誤差最大値、画像、失敗履歴を出力。合格基準は初期値であり、実装・実機検証で妥当性を監査する。

## 12. 未解決・実装ゲート
1. 既存 `build-parameterized-terrain.py` の四隅/傾斜/roundingRadiusの実際の適用順をコード照合する。
2. 800区画の不規則本土ポリゴンと実ベース配置を生成する。
3. 接合ソルバと6面ランタイムのレンダラ/物理連携を実装する。
4. 上記S01〜S15を実行し、画像・実測・CI run/commit SHAを記録する。
5. 旧環境に触れず `dev2-objects` のみ変更。統合・公開は品質ゲート後。

## 13. 変更記録
2026-12-29: 既存共通ベースJSONを参照し、エリンドル専用の境界共有、異寸法再分割、面取り、法線/UV/衝突/LOD補正の内部設計を新規定義。実装/CI/公開未実施。
