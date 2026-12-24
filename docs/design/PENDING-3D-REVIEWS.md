# DEV2 未承認マップチップ 個別3D品質確認台帳

更新: 2026-12-25。候補は**未承認**。本書は検査対象の索引であり、画像の目視合格や承認を意味しない。

検査順序: オブジェクト一覧 → 個別3D品質確認（近・中・遠LOD） → 造形/材質/照明/継ぎ目/LOD/衝突/性能の記録 → 明示承認 → 2D配置 → 3D描画。

| 候補 | ID | 3Dビューア | 画像証跡 | 状態 |
|---|---|---|---|---|
| 石畳（再構築候補） | `NATURE_REBUILD_COBBLESTONE` | `objects/viewer.html?objectId=NATURE_REBUILD_COBBLESTONE` | near/mid/far | 未承認・2D配置禁止 |
| 雪原（再構築候補） | `NATURE_REBUILD_SNOW` | `objects/viewer.html?objectId=NATURE_REBUILD_SNOW` | near/mid/far | 未承認・2D配置禁止 |
| 雪山（再構築候補） | `NATURE_REBUILD_SNOWMOUNTAIN` | `objects/viewer.html?objectId=NATURE_REBUILD_SNOWMOUNTAIN` | near/mid/far | 未承認・2D配置禁止 |
| 氷（再構築候補） | `NATURE_REBUILD_ICE` | `objects/viewer.html?objectId=NATURE_REBUILD_ICE` | near/mid/far | 未承認・2D配置禁止 |
| 泥（再構築候補） | `NATURE_REBUILD_MUD` | `objects/viewer.html?objectId=NATURE_REBUILD_MUD` | near/mid/far | 未承認・2D配置禁止 |
| 滝（再構築候補） | `NATURE_REBUILD_WATERFALL` | `objects/viewer.html?objectId=NATURE_REBUILD_WATERFALL` | near/mid/far | 未承認・2D配置禁止 |
| 浅瀬（再構築候補） | `NATURE_REBUILD_SHALLOWS` | `objects/viewer.html?objectId=NATURE_REBUILD_SHALLOWS` | near/mid/far | 未承認・2D配置禁止 |
| 荒地（再構築候補） | `NATURE_REBUILD_WASTELAND` | `objects/viewer.html?objectId=NATURE_REBUILD_WASTELAND` | near/mid/far | 未承認・2D配置禁止 |
| 溶岩（再構築候補） | `NATURE_REBUILD_LAVA` | `objects/viewer.html?objectId=NATURE_REBUILD_LAVA` | near/mid/far | 未承認・2D配置禁止 |
| 崖・自然斜面（再構築候補） | `NATURE_REBUILD_CLIFF` | `objects/viewer.html?objectId=NATURE_REBUILD_CLIFF` | near/mid/far | 未承認・2D配置禁止 |

## 品質判定条件
- 3 LODの実モデルとnear/mid/farの実画像を目視で比較。候補メタデータの検証結果とモデルSHAを照合。
- 自然な曲線と透明重ね合わせ、継ぎ目、PBRの写真品質、遠景の格子・ジャギー、Android負荷、衝突と流水を必要に応じて確認。
- 不合格は生成バッチへ差し戻す。合格と判断できる証拠が揃うまで承認しない。
- 公開ゲートを緩和せず、未承認候補を2D配置・3Dフィールドに流さない。

対象候補数: **10件**。GitHub上の候補マスタを基に生成。
