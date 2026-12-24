# DEV2 フィールド資産棚卸し

参照元: `dev2-modules/objects/registry.json` (blob `cc715dbdecf5357a603962bf5726466818fbf4c5`)。この文書は監査結果であり、実行時の資産供給源ではない。登録・承認・削除の唯一の基準は共通オブジェクトマスタ。

全34件 / 登録済16件 / 候補18件。

| 分類 | 登録済 | 候補 |
|---|---:|---:|
| 地表・水系 | 16 | 11 |
| 建造物・設備 | 0 | 2 |
| 人物 | 0 | 2 |
| 家具 | 0 | 2 |
| マップASSY | 0 | 1 |

## 共通マスタの全登録行

| ID | 名前 | 分類 | 状態 |
|---|---|---|---|
| `BUILDING_DETAILED_001` | 2階建て民家（登録家具・内装） | building | candidate |
| `MAP_TILE_SEAMLESS_GRASS` | 草原 | map_tile | registered |
| `MAP_TILE_SEAMLESS_SOIL` | 土 | map_tile | registered |
| `MAP_TILE_SEAMLESS_COBBLESTONE` | 石畳 | map_tile | registered |
| `MAP_TILE_SEAMLESS_ROCK` | 岩 | map_tile | registered |
| `MAP_TILE_SEAMLESS_SAND` | 砂 | map_tile | registered |
| `MAP_TILE_SEAMLESS_SNOW` | 雪 | map_tile | registered |
| `MAP_TILE_SEAMLESS_ICE` | 氷 | map_tile | registered |
| `MAP_TILE_SEAMLESS_MUD` | 泥 | map_tile | registered |
| `MAP_TILE_SEAMLESS_RIVER` | 川 | map_tile | registered |
| `MAP_TILE_SEAMLESS_WATERFALL` | 滝 | map_tile | registered |
| `MAP_TILE_SEAMLESS_SHALLOWS` | 浅瀬 | map_tile | registered |
| `MAP_TILE_SEAMLESS_FOREST_FLOOR` | 森林地面 | map_tile | registered |
| `MAP_TILE_SEAMLESS_FLOWER_MEADOW` | 花畑 | map_tile | registered |
| `MAP_TILE_SEAMLESS_WASTELAND` | 荒地 | map_tile | registered |
| `MAP_TILE_SEAMLESS_LAVA` | 溶岩 | map_tile | registered |
| `MAP_TILE_SEAMLESS_CLIFF` | 崖 | map_tile | registered |
| `PERSON_STRATEGIST_002` | 軍師（人体・戦闘モーション新試作） | person | candidate |
| `PERSON_ENVELOPE_EXPERIMENT_001` | 剣士（体型補正・未承認試作） | person | candidate |
| `CHAIR_001` | 椅子 | furniture | candidate |
| `TABLE_001` | テーブル | furniture | candidate |
| `MAP_TILE_PHOTO_GRASS` | 草原（写真PBR候補） | map_tile | candidate |
| `MAP_TILE_PHOTO_SOIL` | 土（写真PBR候補） | map_tile | candidate |
| `MAP_TILE_PHOTO_COBBLESTONE` | 石畳（写真PBR候補） | map_tile | candidate |
| `MAP_TILE_PHOTO_ROCK` | 岩（写真PBR候補） | map_tile | candidate |
| `MAP_TILE_PHOTO_SAND` | 砂（写真PBR候補） | map_tile | candidate |
| `MAP_TILE_PHOTO_SNOW` | 雪（写真PBR候補） | map_tile | candidate |
| `MAP_TILE_PHOTO_MUD` | 泥（写真PBR候補） | map_tile | candidate |
| `MAP_TILE_PHOTO_FOREST_FLOOR` | 森林地面（写真PBR候補） | map_tile | candidate |
| `MAP_TILE_PHOTO_FLOWER_MEADOW` | 花畑（写真PBR候補） | map_tile | candidate |
| `MAP_TILE_PHOTO_WASTELAND` | 荒地（写真PBR候補） | map_tile | candidate |
| `MAP_TILE_PHOTO_CLIFF` | 崖（写真PBR候補） | map_tile | candidate |
| `FIELD_GUARDRAIL_001` | 街道ガードレール（木・鉄・石） | building | candidate |
| `MAP_ASSY_ROCK_PASSAGE_001` | 岩山の通路（マップASSY） | map_assembly | candidate |

## 実写級フィールドの不足資産

- 独立3D樹木・低木・草花・独立岩：登録0件。地表の森林床・花畑・岩は別物。
- 登録済の橋・柵・ガードレール・建物：0件。民家とガードレールは未承認候補。
- 写真PBR地表：候補11件、承認0件。既存16種の登録済地表を置換しない。
- 優先生成対象：広葉樹、針葉樹、低木、草花、巨岩、礫、倒木、橋、柵、街道設備。
- 生成→候補→個別3D品質検証→承認→オブジェクト一覧→2D配置→3D再構成を維持。未承認資産の自動公開は禁止。
