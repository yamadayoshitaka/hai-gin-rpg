# SILVER REIGN DEV2 — エリンドル完全ID管理・登録/更新/削除 内部詳細設計 v1
日付: 2026-12-29 / 対象: dev2-objects / 状態: **設計・未実装**
関連: ERINDOR-800-BASE-CONNECTION-INTERNAL-DESIGN.md, ERINDOR-800-BASE-JSON-COMPATIBILITY.md
既存 `COMMON_TERRAIN_BASE_V2` / `COMMON_TERRAIN_LAYERED_V1` の正本JSONを破壊しない。旧DEV/STAGE/PROD/MAIN/OWと削除済み旧マップビューアは変更しない。

## 1. 設計原則
- すべての永続エンティティに不変の `id`、`type`、`revision`、`lifecycleStatus` を付与する。名称・パス・配列順・座標を識別子として使わない。
- IDは再利用禁止。更新でIDは変えずrevisionを増やす。複製時は新ID。削除後は墓標（tombstone）で再利用防止。
- `owns` は排他的な所有関係、`references` は共有参照、`derives` は再生成可能な成果物の派生関係として区別。
- 削除時は対象が**所有する全子孫**と、対象に**依存する専有派生物**を再帰削除。共有資産は他の生存参照がある限り残す。
- 対象を参照する他の配置・接続があれば、参照を無効化するのではなく、関係レコードを削除・再計算・更新する。削除後のダングリング参照0を必須とする。
- 共有マスタ自体を明示削除する場合は、そのマスタに依存する全配置・派生物を削除計画へ含める。ただし他の保護マスタへの影響や禁止スコープがあれば実行をブロックする。
- 「全て消す」は**削除対象の依存閉包**を意味する。リポジトリ全体の共通資産や他の無関係な区画を無条件に消すことではない。

## 2. IDの対象
| エンティティ | ID例 | 主な依存 |
|---|---|---|
| 世界/大陸 | `WORLD-ERD` | sector |
| 世界区画 | `ERD-L-0001` | base instance, road/water segment membership |
| 共通ベース定義 | `COMMON_TERRAIN_BASE_V2` | base instanceから参照 |
| ベース実体 | `ERD-L-0001-B-0001` | face stack, mesh build, edge membership |
| 面レイヤースタック | `ERD-L-0001-B-0001-F-TOP` | layer |
| 面レイヤー | `...-L-0001` | PBR/GLB参照 |
| マップチップ定義 | `ERD_SURFACE_GRASSLAND` | 配置/材質参照 |
| GLB/LOD/テクスチャ | `ASSET-...`, `LOD-...` | 派生関係/ファイル実体 |
| 立体物配置 | `ERD-L-0001-I-0001` | 共通GLB参照 |
| 共有境界 | `EDGE-...` | 両端ベースとの関係 |
| 共有角 | `CORNER-...` | 参加ベースとの関係 |
| 河川/道路 | `WATER-...`, `ROAD-...` | 複数区画のsegment |
| 接続ポート | `PORT-...` | 接続対象 |
| ビルド成果物 | `BUILD-...` | input revision/hash |

ID例の文字列形式は人間可読の表示ID。内部主キーは衝突しないUUIDv7等の安定IDを推奨。現存の `ERD-L-0001` 等はexternalIdとして維持し、別のcanonicalIdと一意対応させる。

## 3. レコード構造
```json
{
  "id": "uuid-or-stable-id",
  "externalId": "ERD-L-0001-B-0001",
  "type": "terrain_base_instance",
  "revision": 1,
  "lifecycleStatus": "active",
  "ownerId": "sector-canonical-id",
  "schemaVersion": 1,
  "payloadRef": "content-addressed-json",
  "createdAt": "ISO-8601",
  "updatedAt": "ISO-8601",
  "deletedAt": null
}
```
依存エッジ:
```json
{
  "id": "relation-id",
  "fromId": "dependent-id",
  "toId": "dependency-id",
  "kind": "owns|references|derives|connects",
  "onDelete": "cascade|detach|rebuild|restrict",
  "required": true
}
```
- `owns`: owner→child、`cascade`。子はownerを1つだけ持つ。
- `references`: dependent→shared dependency、原則`detach`/必要参照なら`restrict`。マスタを削除する場合はdependent側を削除/再配置して整合させる。
- `derives`: derived→source、`rebuild`。source更新で成果物を無効化、source削除で専有派生成物を削除。
- `connects`: 両端IDを持つ接続関係。端点削除時は接続レコードを削除して相手側の接続ポート/境界キャッシュを再生成。
- `required=true` の参照を切断したままactiveに残すことは禁止。

## 4. 登録 (CREATE)
1. ID採番と外部IDの一意性を検査。IDが墓標に存在したら拒否。
2. 既存の共通ベース/素材スキーマと型・寸法・面レイヤーを検証。
3. ownerId存在、共有参照の存在と承認状態、循環所有なし、禁止ブランチ参照なしを検査。
4. トランザクションでエンティティ・依存エッジ・監査ログを一括書込。
5. 接続グラフ/地形/LOD/レンダラ成果物を非同期再生成キューへ追加（登録そのものと公開を分離）。
6. 重複リクエストは `idempotencyKey` で同一結果を返す。

## 5. 更新 (UPDATE)
- `PATCH /entities/{id}` は `expectedRevision` 必須。競合は409相当として拒否。
- ID、canonicalId、既存外部IDは変更不可。名前、配置、寸法、四隅標高、面別レイヤー、参照関係はrevision増分で更新。
- 依存エッジの変更も同一トランザクション。共有ベース定義更新時は逆参照を辿り全依存ベース・接続・LOD・衝突を再生成対象へ。
- 更新による削除・追加は差分計算し、不要な専有派生物だけ失効/回収。元のGLB等の共有マスタを上書き削除しない。
- `geometryHash` と `contentHash` で差分ビルド。更新が失敗したら旧revisionを維持。

## 6. 削除 (DELETE) — 完全依存削除
### 6.1 2段階
1. `POST /deletion-plans`: 対象IDから依存閉包を計算し、削除/切断/再構築/ブロックの一覧と影響件数を出力。
2. `POST /deletion-plans/{planId}/commit`: 対象revision、グラフrevision、権限、保護資産、実行許可を再検証して一括適用。
- 画面でのプレビューと確定操作を分離する。自動バッチは許可済みスコープ内のみ実行。
- 削除計画には `planHash` と有効期限を持たせ、途中で依存が変われば再計画。

### 6.2 依存閉包
```text
planDelete(rootId):
  assertExistsAndAuthorized(rootId)
  deleteSet = {rootId}
  repeat:
    for each entity in deleteSet:
      add all children reachable via owns
      add exclusively-owned derived artifacts via derives
      inspect reverse required references
      for every reverse reference:
        if dependent is inside deleteSet: continue
        if dependent is deletable in same authorized scope:
          add dependent if its mandatory dependency is being removed
        else if relationship permits safe detach/rebuild:
          schedule detach/rebuild
        else: mark BLOCKED
      schedule removal of connects edges touching deleteSet
  until fixed point
  for each shared asset:
    if active external references remain: retain
    else if exclusively owned by deleteSet and not protected: garbage-collect
  detect protected roots, cross-branch, cycles, live builds
  return orderedPlan(deleteSet,detachSet,rebuildSet,retainSet,blockedSet)
```
- `owns` の閉包は全件削除。参照先が別のオーナーに所有される共有GLB等は**参照を解除して保持**。
- マスタ削除で必須参照を持つ他区画が影響を受ける場合、削除範囲を明示して依存配置を連鎖削除するか、権限外ならブロック。黙って欠損状態を作らない。
- `EDGE`/`CORNER` は複数ベースの共有関係。片側ベース削除時は接続関係を消し、残る側の露出面/角埋めを再構築する。共有エンティティそのものは残存参照に応じ再利用/回収。
- `WATER`/`ROAD` のグローバル路線マスタは保持し、削除区画に属するsegment/portのみ削除。全路線削除の明示要求なら全依存segmentを削除。
- 永続状態 `damaged/destroyed/harvested/repaired` は削除されるインスタンスに従属して削除するが、独立した監査履歴は保持。

### 6.3 物理ファイル回収
- DB/JSONの論理削除を先に確定し、GLB/LOD/PBR/テクスチャ/キャッシュ/Actions成果物は `artifactId` と参照カウントで回収候補を作る。
- `contentHash` で共有する物理ファイルは**生存参照数0かつ保護対象外**のときのみ削除。
- Gitの履歴は書き換えない。Git管理ファイルの削除は新コミットとして記録。公開成果物の削除は次回正常ビルド/公開で反映。
- 実ファイル回収失敗時は `pending_gc` を記録し再試行。メタデータとの不整合を隠さない。

## 7. 一貫性・障害対応
- 実行前に影響範囲ロック/楽観的revision照合。メタデータの登録/更新/論理削除は原子的。
- JSON/GitHubはDBトランザクションを直接持たないため、**manifestスナップショットを一度に更新**するか、staging→検証→commit→reconcileのジャーナル方式を使う。複数ファイル更新が完全原子的であると偽らない。
- 削除の論理commit後に派生成果物再構築・GCを実行。失敗したら `pending_reconcile` にして再実行可能にする。
- 削除済みIDへの参照は即座に拒否。undoは新revisionによる復元操作で、同一IDの墓標再利用とは区別。
- 全操作にactor, timestamp, requestId, planHash, before/after revision, changedIds, outcomeを監査記録。

## 8. API案
```text
POST   /entities                     register
PATCH  /entities/{id}                update(expectedRevision)
GET    /entities/{id}/dependencies   forward/reverse graph
POST   /deletion-plans               dry-run + impact
POST   /deletion-plans/{id}/commit   commit approved plan
GET    /operations/{id}              status/reconciliation
POST   /integrity-check             orphan/dangling/ownership audit
```
これは**内部API契約案**であり、現在稼働するHTTP APIではない。

## 9. QA・受入条件
| ケース | 必須結果 |
|---|---|
| ベース1件削除 | 6面レイヤー・専有LOD/衝突・配置は削除、共有GLBは保持 |
| 区画1件削除 | 配下の全ベース/パッチ/配置/専有派生物削除、隣接境界再構築 |
| 共通GLB削除 | 全逆参照を検出、許可範囲内なら依存配置も削除、保護範囲ならブロック |
| 河川segment削除 | 両端ポート/接続を更新、残存水路の欠落をQA |
| 共有素材更新 | 依存成果物のみ再生成、ID不変 |
| 重複登録 | 拒否または同一idempotencyKeyの結果再利用 |
| revision競合 | 更新・削除を拒否し再計画 |
| 所有循環 | 登録拒否 |
| 処理途中障害 | ジャーナルから再開しダングリング参照0 |
| 旧ブランチ/保護資産 | 変更・削除をブロック |
| 800区画全体 | 孤立所有0、ダングリング参照0、重複ID0 |
- 自動回帰は最大5回。品質ゲートの緩和禁止。
- 削除完了条件は `metadataCommitted && graphValid && dependentRebuildPassed && gcStatusRecorded`。物理GCが未完了なら完了と表示しない。

## 10. 実装モジュール案
```text
dev2-modules/objects/erindor-lifecycle/
  schemas/entity.schema.json
  schemas/relation.schema.json
  id-registry.mjs
  dependency-graph.mjs
  create-update.mjs
  delete-planner.mjs
  delete-committer.mjs
  artifact-gc.mjs
  integrity-gate.mjs
  operation-journal.mjs
  tests/*.test.mjs
```
- 既存オブジェクト一覧・共通ベース・GLBレジストリと統合する際は、先に現行registryのID/ファイル構造を監査し、既存IDを変更しない移行表を作る。
- 本設計は実装・CI・公開を行ったという意味ではない。

## 11. 次の工程
1. 現行registry/ベース/面レイヤー/GLB成果物の実IDを監査しIDマッピングを作る。
2. 正規化されたentity/relationスキーマと依存グラフ検証器を実装。
3. 登録・更新・削除計画dry-runと保護資産ゲートを実装。
4. 依存閉包削除・ジャーナル・参照カウントGCを実装。
5. 800区画データに適用し、削除/復元/障害/競合の回帰テストを実施。
