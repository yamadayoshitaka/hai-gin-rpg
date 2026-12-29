# V9 中立共通マネキン・再現手順（未承認）

GitHub dev2-objects の V4 ソースから、保護R12 Library ID libfile_90b6d50acbac8191bde5944a91ad16f4（SHA256 9c611f92a6f386d16de7307eb252b749ff630bc5f1149da4dbb51bb6f2f58e66）だけを用いる。原画、従来の回帰結果を読み込まない。Python / NumPy / SciPy / Pillow / Blender 4.3.2 の既存環境。無料ツール・既存素材を再使用。全て新規出力先で実行。GitHubのアンカーJSONを再整形しない。

```sh
# dev2-modules/characters/mannequin/v4/ をカレントとする
# R12: 取得済み保護GLB、OUT: 新規作業ディレクトリ
mkdir -p "$OUT"
python numeric/complete_face_controls.py "$R12" "$OUT/v3_common.glb" "$OUT/v3.json"
python numeric/anatomical_precision_v4.py "$OUT/v3_common.glb" "$OUT/precision_common.glb" "$OUT/precision.json"
python numeric/dense_face_controls_v4.py "$OUT/precision_common.glb" "$OUT/dense_common.glb" "$OUT/dense.json"
python numeric/local_mannequin_v5.py build "$OUT/dense_common.glb" "$OUT/v5_master.json"
python numeric/refine_local_part_ranges_v5.py "$OUT/dense_common.glb" "$OUT/v5_master.json" "$OUT/v5_refined.json" "$OUT/v5_refine_report.json"
python numeric/hair_controls_v6.py build "$OUT/dense_common.glb" "$OUT/v6_hair_master.json" "$OUT/v6_hair_report.json"
python numeric/unified_local_master_v7.py build "$OUT/v5_refined.json" "$OUT/v6_hair_master.json" "$OUT/v7_master.json" "$OUT/v7_master_report.json"
python numeric/neutral_v8_bindings.py "$OUT/dense_common.glb" "$OUT/neutral_v8_editable.glb" "$OUT/neutral_v8_receipt.json"
python numeric/audit_neutral_v8_targets.py "$OUT/dense_common.glb" "$OUT/neutral_v8_editable.glb" "$OUT/v9_packed_targets.json"
python numeric/unified_numeric_dispatch_v9.py catalog "$OUT/neutral_v8_editable.glb" "$OUT/dense_common.glb" "$OUT/v7_master.json" "$OUT/dispatch_catalog.json"
python numeric/unified_numeric_dispatch_v9.py run "$OUT/neutral_v8_editable.glb" "$OUT/dense_common.glb" "$OUT/v7_master.json" evidence/v9_formative_profile.json "$OUT/v9_profile_full.glb" "$OUT/v9_profile_receipt.json"
python numeric/compact_review_glb.py "$OUT/v9_profile_full.glb" "$OUT/SILVER_REIGN_V9_formative_review.glb" "$OUT/v9_review_receipt.json"
V9_TEST_FIXTURES="$OUT" PYTHONPATH=numeric python -m unittest -v test_unified_numeric_dispatch_v9
blender -b -t 4 -P render_local_views_v8.py -- "$OUT/SILVER_REIGN_V9_formative_review.glb" "$OUT/front.png" --samples 64 --threads 4
# 同じコマンドで新しいファイル名を指定し --hide-hair / --yaw 45 / --yaw 90 / --yaw 180 を各実行
```

V8旧テストは保護V7確認用GLBと過去のV8形状/材質GLBを `V8_FIXTURE`, `V8_SHAPE_GLB`, `V8_MATERIAL_GLB` で指定して再現可能。本体の生成結果・個別値・数値入口・実稼働の7系統・実読取・確認用等価性は `evidence/v9_*.json`。全軸画像回帰を実行するものではない。観測不能な奥行きと遮蔽は別管理。正式品質・回帰開始条件は未達。
