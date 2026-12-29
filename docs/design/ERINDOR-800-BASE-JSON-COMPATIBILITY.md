# エリンドル800区画 — 既存共通ベースJSON適合監査
日付: 2026-12-29 / ブランチ: dev2-objects
状態: **設計差分の確定・修正方針**。実メッシュ未生成。

## 監査した実ファイル
- `dev2-modules/objects/map-tiles/common-terrain-base/terrain-config.example.json`
- `dev2-modules/objects/map-tiles/common-terrain-base/face-layer-stack.schema.json`
- `dev2-modules/objects/map-tiles/common-terrain-base/face-layer-preview.example.json`
- `dev2-modules/objects/erindor-800-base-sector-plan-v1.json`
- `docs/design/ERINDOR-800-BASE-UNIT-MAP-DESIGN.md`

## 確定事項
1. `COMMON_TERRAIN_BASE_V2` は `parameters.widthM/depthM/thicknessM/elevationM/heightOffsetM/slopeAngleDeg/slopeDirectionDeg/rotationDeg` と、`geometry.subdivisionsX/subdivisionsZ/corners/connections/exposedFaces` を持つ。寸法や分割数を固定していない。
2. `geometry.connections.heightToleranceM` の既存例は **0.001m**、`seamCorrection=true`。以前の800区画設計の0.01mは不整合。
3. `COMMON_TERRAIN_LAYERED_V1` は可変寸法 `dimensionMode=variable`、6面 `top/front/right/back/left/bottom`、各面独立のUVとレイヤーを持つ。種類: `pbr_surface/instanced_object/environment/collision/walkability/destruction`。
4. `faceCoordinateSystem` は `normalized-uv` 0〜1。サイズ変更でも面別UV領域を維持。
5. 面別インスタンスの永続状態 `damaged/destroyed/harvested/repaired`、LOD `near/mid/far`、Pixel 8a最適化が定義済み。
6. **実装上の注意**: 既存スキーマ自身が `faceLayerRuntime=data_evaluator_implemented_not_renderer_integrated`、`environmentShader=not_implemented`、`collisionDestructionBinding=not_implemented` と明記。JSON仕様があることと実描画対応は別。

## 以前の設計との差分と修正ルール
| 項目 | 旧800案 | 正しい適合方針 |
|---|---|---|
| 256m×256m | ベース固定のように記述 | **世界区画の管理寸法の暫定値**。共通ベースの寸法とは分離 |
| 17×17頂点 | 共通ベースの固定仕様のように記述 | 世界区画の高度サンプリング例。ベースの `subdivisionsX/Z` に合わせ可変 |
| 4×4パッチ | 共通ベースの必須構造のように記述 | 区画内の編集・配置グループの任意分割 |
| 中心標高 | 1点のみ | 各ベースの四隅標高・標高オフセット・傾斜・接続面を定義 |
| 1cm許容 | 0.01m | **0.001m** に修正 |
| 上面PBR中心 | 側面のレイヤー不足 | 上/前/右/後/左/底の6面すべてにレイヤー定義可能 |
| 衝突・破壊 | 区画レベルで概略のみ | 面別レイヤーの `collision/walkability/destruction` と永続状態を設計 |
| 800区画=800ベース | 誤解の余地 | **800は世界区画数**。1区画内の共通ベースインスタンス数は可変 |

## 1区画内のベース配置（正規構造案）
```text
ERD-L-XXXX  （世界区画、寸法は計画値256m）
  ├─ terrainBaseInstances[] （COMMON_TERRAIN_BASE_V2 のインスタンスを0..N）
  │    ├─ baseInstanceId
  │    ├─ objectId: COMMON_TERRAIN_BASE_V2
  │    ├─ parameters: widthM/depthM/thicknessM/elevationM/heightOffsetM/...
  │    ├─ geometry: subdivisionsX/Z, corners, connections, exposedFaces
  │    └─ faceLayers: COMMON_TERRAIN_LAYERED_V1
  │         ├─ top: pbr_surface + instanced_object + collision...
  │         ├─ front: ...
  │         ├─ right: ...
  │         ├─ back: ...
  │         ├─ left: ...
  │         └─ bottom: ...
  ├─ waterNetworkRefs[]
  ├─ roadNetworkRefs[]
  └─ objectRegistryRefs[]
```
- 山・谷・崖・道路・河川の地形ベースは区画境界を跨ぐ場合、隣接ベースの接続情報を同期する。
- 800区画の初期JSONは論理インデックス・地域・中心標高の**計画案**として維持。既存ベースJSONの実インスタンス定義に使う前に変換・検証が必要。
- 共通ベースの既存スキーマを変更するのではなく、エリンドル側のインスタンス配置データを適合させる。

## 残工程
1. 800区画ごとの実ポリゴン・高さ場生成。
2. 共通ベースの可変サイズ・四隅高さ・傾斜を使う個別インスタンス配置。
3. 全可視面の独立UVレイヤー・材質・植生・衝突・破壊設定。
4. 接続誤差0.001m以下の境界検証。
5. 実レジストリ参照、GLB/LOD、描画・物理の未統合部分の実装。
6. QA、公開。旧マップビューアは復活させない。
