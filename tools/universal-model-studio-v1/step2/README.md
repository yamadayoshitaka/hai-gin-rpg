# STEP 2 CPU 四方向復元 / DEV候補
既存 universal-model-studio-v1 とそのレジストリを変更せず、その配下の step2 に追加する独立実行プログラム。人物・モンスター・建造物の共通座標は Z-up、GLBはY-up。無償CPUで動作し、AI API不要。入力画像は外部へ転送しない。

## 実行
```sh
python -m pip install -r requirements.txt
python reconstruct.py /path/to/manifest.json /path/to/output --size 96
python -m unittest -v test_reconstruct
python benchmark.py /path/to/benchmark
```
manifest の例:
```json
{"category":"human","views":{"front":"front.png","right":"right.png","back":"back.png","left":"left.png"},"height_m":1.7}
```
height_mは任意、未指定は身長1の正規化単位。正投影、同一姿勢、対象の完全な輪郭、正面/右/背面/左を前提とする。背景が透明でない場合は境界色推定。原画1枚の自動分割や透視補正は未実装。入力画像は変更しない。
任意の palette は部位ID→RGB配列の辞書。part_masks に4方向の同じ解像度の色ラベル画像パスを指定可能。指定なしならRGB近似。paletteなしは4方向共通の教師なし外観色クラスタ（意味的部位ではない）。奥行き方向の最前面候補に投票して対応、矛盾は未割当。部位境界/名称の自動意味認識と遮蔽補完は未実装。

出力 candidate.glb は視体積ボクセル表面の確認用。volume.npz は形状と離散曲率代理値、depth.npy は投影ごとの推定深さ（真値ではない）、visible_part_labels.npy は表面投票、report.json は採寸元・誤差と全補正候補、error.png は緑一致/赤不足/青余剰。反復で最悪方向と複合評価が悪化しない場合のみ採用。原画の反対面が矛盾すると完全一致はできない。
deform は独立メッシュ頂点と非共面4点以上の対応制御点からRBF変形、join_anchors は対応点で接合部の平行移動を算出。入力不正・過大変形を拒否。現在は単体検査済み関数であり、自動対応点抽出や実マスタへの自動適用、面反転/衝突保証は未実装。顔・毛束の写実形状、内部、材質、リグ、動的品質、LODは対象外。部品マスタへの自動登録や公開はしない。G0〜G5の髪品質承認には使用しない。

## 検証
benchmark.json は生成した既知形状の3カテゴリ（実キャラクター・実建物ではない）。real_reina_report.json はユーザーの既存4方向原画での実行結果、ソースSHAを含む。実画像マスクは自動抽出であり、手動の正解マスクとの比較ではない。95%は全方向で未達。実モンスター・建造物の独立原画、学習済み意味認識、部品単位のGLBおよび高品質なリトポロジー、ビューアからの実行連携は残課題。
