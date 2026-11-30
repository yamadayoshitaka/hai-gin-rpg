---
name: p29-multiview-head-reconstruction
description: 多方向高密度画像入力・独立頭部再構成・自動品質収束方式（基盤実装）
---
# P29 実行手順（候補形状のみ）
P28_face_master.zip と正式見本・採寸・コードを先に復元する。P28が取得できない場合は生成を完了扱いしない。P19の共通変形方式に戻さない。既存の表情・口腔・髪・全身アクションを上書きしない。

## 実装済みの範囲
p29_visual_hull.py は、独立原画と髪を除いた頭部シルエットマスク、校正済み正投影行列を読み込み、符号付き距離場の積集合から閉曲面候補を生成する。最大100候補を比較し、観測方向ごとのIoUが悪化しない候補を保持する。水平360度と上下144方向の幾何学的投影監査を出力する。閉曲面・面向き・単一連結体を検査する。原画とマスクのSHA-256、境界座標、投影行列、探索履歴を保存する。

これは顔の凹部や口腔を推定できる完全なフォトグラメトリではない。頭部と首の独立マスク、ランドマーク・深度・局所曲面・再トポロジ、遮蔽付きUV融合、PBR、独立髪・ヒゲ、眼球・口腔、リグ・発話、実機検証は追加実装が必要。自動マスク生成・追加画像生成・校正も未実装。出力は head_geometry_CANDIDATE.glb とし、releaseApproved=false を強制する。未観測方向には正解画像がないので、360度検査は外形監査のみ。完成版GLBの名前を使用してはならない。

## 入力
人物単位の manifest.json。id は commander-male, garan, shion 等。units="m"、bounds_m=[[xmin,ymin,zmin],[xmax,ymax,zmax]]。views は配列。各要素は image, image_sha256, head_mask, mask_sha256, azimuth, elevation, projection, provenance, weight を持つ。projection はメートル座標[x,y,z,1]から画像画素[u,v]への2行4列正投影行列（vは下向き）。provenance は official-reference または aligned-generated-reference。生成補完画像は独立した実測ではない。元モデルのレンダーを正解として登録しない。水平0, ±22.5, ±45, ±67.5, ±90, ±135, 180度、上方・下方の画像を最低限準備する。頭頂と顎下、局所パーツ画像も別資産として保管する。
 
## 実行
```sh
python -m pip install -r tools/face-reconstruction/requirements-p29.txt
python tools/face-reconstruction/p29_visual_hull.py references/commander-male/manifest.json output/commander-male --iterations 100
```
人物ごとに異なるマスク・校正・範囲を使用する。出力の audit.json、measurements.json、候補GLBを確認する。入力資産欠落時は停止する。実画像のテスト前は本番配信禁止。
 
## 永続運用
P29が復元・検証・品質承認されるまではP28および必要な旧世代を保持。P29最終モデルと完全復元ZIPは全工程実装後に作成する。試作GLBを正式モデルとして配信しない。顔だけの差分デプロイを原則とし、本番女性・全身・ステージ資産は変更しない。

## 2026-12-01: P28復元不能時の独立採寸診断（本番禁止）
P28 ZIPおよび単体GLBのraw-byte取得は権限エラー。代替として main の src/face-reference-p19.mjs の既存手採寸値（正面・側面、3人別）から、女性メッシュを一切流用せず、独立閉曲面の頭部断面診断をPythonで実行した。頬幅・顎幅・鼻・口・顎先の5点を断面補間に使用。後頭部・首の位置およびメートル換算は仮定であり、正式原画との画像比較ではない。
診断用生成コード p29_trace_probe.py、入力JSON、3体GLB、各504方向の投影検査JSON、summary.jsonを個人ライブラリ /RPGゲーム①/P29_P19_trace_diagnostic.zip に保存。各3394頂点・6784面、閉曲面、面向き整合、投影上の穴/分離/フレーム外0。実画像回帰0回。PBRは単色材質のみ、髪・ヒゲ・眼球・口腔・表情・音声は未実装。この診断はP29の品質承認や本番配信を一切許可しない。P28原画を添付または正規取得後、正式な多視点入力に戻る。
