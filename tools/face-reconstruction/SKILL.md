---
name: p29-multiview-head-reconstruction
description: 多方向高密度画像入力・独立頭部再構成・自動品質収束方式（基盤実装）
---
# P29 実行手順（候補形状のみ）
P28_face_master.zip と正式見本・採寸・コードを先に復元する。P28が取得できない場合は生成を完了扱いしない。P19の共通変形方式に戻さない。既存の表情・口腔・髪・全身アクションを上書きしない。

## 実装済みの範囲
p29_visual_hull.py は、独立原画と髪を除いた頭部シルエットマスク、校正済み正投影行列を読み込み、符号付き距離場の積集合から閉曲面候補を生成する。360枚の異なる水平入力を必須化し、上下±30度各8方向を追加する。初期閉曲面を生成後、実画像上のランドマークを三角測量し、顎40回・首30回・顔20回・耳10回の計100回の局所修正候補を順次評価する。局所誤差・シルエットIoU・面反転を検査し、悪化候補は採用しない。水平360度と上下144方向の幾何学的投影監査を出力する。閉曲面・面向き・単一連結体を検査する。原画とマスクのSHA-256、境界座標、投影行列、探索履歴を保存する。

これは顔の凹部や口腔を推定できる完全なフォトグラメトリではない。頭部と首の独立マスク、深度・精密局所曲面・再トポロジ、遮蔽付きUV融合、PBR、独立髪・ヒゲ、眼球・口腔、リグ・発話、実機検証は追加実装が必要。自動マスク生成・追加画像生成・校正も未実装。出力は head_geometry_CANDIDATE.glb とし、releaseApproved=false を強制する。未観測方向には正解画像がないので、360度検査は外形監査のみ。完成版GLBの名前を使用してはならない。

## 入力
人物単位の manifest.json。id は commander-male, garan, shion 等。units="m"、bounds_m=[[xmin,ymin,zmin],[xmax,ymax,zmax]]。views は配列。各要素は image, image_sha256, head_mask, mask_sha256, azimuth, elevation, projection, provenance, weight を持つ。projection はメートル座標[x,y,z,1]から画像画素[u,v]への2行4列正投影行列（vは下向き）。provenance は official-reference または aligned-generated-reference。生成補完画像は独立した実測ではない。元モデルのレンダーを正解として登録しない。水平0〜359度の1度刻み360枚（異なるSHA-256）、上下±30度の45度刻み各8枚を最低限準備する。各viewのlandmarks_pxには可視のjaw_left, jaw_right, chin, submental, neck_front, neck_back, neck_left, neck_right, nose_tip, mouth_left, mouth_right, eye_left, eye_right, ear_left, ear_rightを画素座標で登録する。各点に3方向以上の整合した観測が必要。不可視点を捏造しない。頭頂と顎下、局所パーツ画像も別資産として保管する。
 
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

## P29 局所回帰の実装状況
コード登録済み。正式画像を使った実行は未実施。100回は候補試行数であり、採用回数・実画像比較回数はaudit.jsonに分けて記録する。候補の法線・閉曲面検査だけでは自己交差や解剖学的妥当性を保証しない。頭部/首の独立メッシュ接合、凹部、色、髪、口腔、リグ、デプロイは未完。正式見本が取得できない場合は停止し、診断用断面モデルを生成・公開しない。


## P49 共通多方向・部位別高密度採寸フィット（部分実装）
p49_dense_fit.py を追加。独立原画から校正済みの可視頂点対応点を入力し、視点・部位別の加重RMSを評価する。正面の顎・エラと側面・上下の拘束を同時に扱える。疎行列のエッジ正則化、面積・面反転検査、悪化候補棄却、入力SHA-256付きチェックポイント、中断再開、候補回数と実レンダー回数の分離を実装。入力NPZは vertices[N,3] (m), faces[F,3], projections[V,2,4] (校正済み正投影), view[K], vertex[K], uv[K,2], region[K] (Unicode), confidence[K] (任意)。実行: python tools/face-reconstruction/p49_dense_fit.py input.npz output --iterations 100。候補上限は100万、実行実績ではない。観測の生成、輪郭対応付け、可視性判定、実レンダリング、自己交差検査、UV/PBR、髪、表情・口腔・音声、GLB書き戻しは未実装。releaseApproved=false固定。
2026-12-01: P48復元ZIPと3GLB、P47/P39復元ZIPはライブラリに存在するが実行環境へのraw-byte取得が拒否された。シオン実画像の検証は0回、P49 GLB生成なし。P48を変更・削除せず、mainへの統合・デプロイ禁止。ローカル合成2視点/8点テストは成功したが人物外観の検証ではない。原画を既存モデルのレンダーで代替しない。P49正式版は360方向と上下・局所原画、別パーツ、顔面アクション、完全復元を実証してから承認。


## P49 方針変更（ユーザー指示）：新規生成の入口
P48 GLB/ZIPを新規生成の入力条件から外す。P48は比較用に保持。画像1枚を入力とする p49_from_image.py を登録した。既存GLBを読まず、校正済み多方向マスクの符号付き距離場を交差させ、独立メッシュを生成し、複数候補の全方向投影IoUを評価する。候補の悪化を棄却する。依存パッケージ numpy scipy opencv-python-headless scikit-image trimesh。起動: python tools/face-reconstruction/p49_from_image.py input.png work --backend-json '["python","your_view_backend.py"]'。バックエンドは未実装。生成ビュー・マスク・校正・由来・ハッシュを含むviews.jsonが必要。正式モードは水平360方向および上下±30度各8方向を要求する。バックエンドがないときは停止する。
ローカル合成楕円画像16方向による実行結果：候補5、輪郭描画80、平均IoU97.02%、最低96.00%、3332頂点、6660面、閉曲面。既存GLBなし。人物モデルではない。シオンの正式GLB未生成。多視点AIバックエンド、共通中立顔トポロジ、部位別採寸との統合、UV/PBR、髪、口腔、モーフ、音声、実外観監査が未完了。releaseApproved=false固定。メイン統合・配信・既存資産削除は行わない。
