# SILVER REIGN DEV2 汎用人体マネキン V3 — 実装・審査記録

状態：独立の工学候補。写実品質 **不合格**、自動承認なし、配置・統合・公開禁止。旧環境や既存マスタは変更しない。

## 実装
- 入力パラメータから既存の頂点順と面接続を保った形状を生成する。楕円体結合、voxel remesh、Skin modifierを人体生成に使用しない。
- 3344頂点・3342クアッド（単一連結・閉曲面・Euler 2）。骨盤は共有股ループで両腿へ連続分岐。肩、腕、手・5指、脚、足、首、頭、耳、眼窩・口の凹部を接続した索引メッシュ。眼球等は補助メッシュ。
- 53ボーン（従来のroot/pelvis/spine/chest/neck/head、左右のclavicle/upper_arm/forearm/hand/thigh/shin/foot/toe/finger1..5名を保ち、指の3節と顎を追加）。最大4ウェイト、正規化。近中LODには21形状モーフ＋10関節補正形状。補正は局所膨らみの工学初期値で、動作駆動・関節座標・解剖学的な実測補正は未完成。
- 頂点の連続形状と同一索引を利用する。生成パラメータ28項目（体型、顔、髪）。体重kg→形態・性別/年齢の人体統計、骨長と形状モーフの同時ランタイム調整は未実装。人体比率は手作業の近似。再生成時に骨長も調整。
- 髪は前髪中央/左右、こめかみ左右、横髪左右、後髪上中下の10部位を独立生成。各部位の長さ・体積・曲率・スイープ・オフセット、全体色をJSONで指定。現状は毛束が太く、交差・描画コストの追加審査が必要。顔は独自原型、装備なし。
- 3LOD：LOD0 Catmull-Clark 1段、LOD1 索引ケージ、LOD2 低ポリ簡略化（骨格保持・モーフなし）。LOD2は距離に応じた形状合成済みの遠景専用にする。実機性能は未測定。
- 画像合わせ：authorized_original=true の権利確認付きランドマークJSONから形状パラメータ推定、分離した肌用4面素材で投影アトラスを作成し生成器へ渡す。自動ランドマーク検出・高品質UV/遮蔽補完・画像一致評価は未完成。添付の設計図の特定ゲーム人物・衣装・テクスチャはコピーしない。
- 利用ツール：Blender（GPL）、Python（PSF）、任意の画像アトラス処理にPillow（HPND）。外部の人体メッシュ/商用制限素材を取り込まない。生成コードと形状は独自。

## ローカル実測 2026-12-27
Blender 4.3.2 / Python 3.12、CPU Cycles。素体・独自女性（髪あり）を3 LOD生成し、正面・側面・背面、女性は顔拡大もレンダリングした。源メッシュのBVH非隣接面交差候補は両候補とも0。全6 GLBを再インポート：各53骨、最大4ウェイト、誤差1.5e-7未満、角度入力で頂点変形を確認。これは歩行・接地・複合ポーズ・IK・実機動作合格ではない。

| 候補 | LOD0 三角面 | LOD1 | LOD2 |
|---|---:|---:|---:|
| 標準素体 | 26736 | 6684 | 3208 |
| 独自女性・髪込 | 50018 | 12178 | 6326 |

初回は骨盤底プレートに段差、眼窩を追加した次段階で38組の非隣接面交差候補。股下を共有分岐ループに変更し、眼窩開口を拡張して交差候補を0にした。画像審査では現在も肩・手足・顔の形状、眼・唇、髪の毛束が玩具的で、写実基準は未達。正式承認なし。足の5趾ループ、独立した上下まぶた/眉・左右耳等の詳細モーフ、実用表情、詳細関節可動域、UV/PBR、人間の筋肉分布、関節補正駆動・Pixel 8a検証は残る。

## 実行
```sh
cd dev2-modules/characters/mannequin/v3
python3 test_v3.py
blender -b --python-exit-code 1 -P generate_v3.py -- --out /tmp/dev2-man-v3 --render
blender -b --python-exit-code 1 -P qa_v3.py -- --out /tmp/dev2-man-v3
blender -b --python-exit-code 1 -P generate_v3.py -- --out /tmp/dev2-original-v3 --params original_female.json --hair --hair-config hair_sections.json --render
python3 fit_reference_v3.py --reference-manifest authorized-reference.json --out /tmp/dev2-fit
```
生成・回帰のレポートは approved/placementAllowed/publicationAllowed=false を固定。CIの構造合格は写実承認とは別。独立CI `.github/workflows/dev2-mannequin-v3.yml` は標準・独自女性の生成と再インポート、純Pythonのトポロジー契約を並行実施。生成資産はArtifactsだけに留める。

## コミット・CI
- cage 3436d075 / generator 61296731 / QA 1f4192bf / fit 969038b1 / tests 19a4ed47 / preset 6ff6268d / hair 0302d00f / CI 61632e16
- Run 52119141151 completed/success。topology-contract、generate-and-roundtrip (base)、generate-and-roundtrip (original-female) の全3job成功。Artifact 17980615278（標準）、17979599946（独自女性）を確認。CI構造合格のみで、ローカル実画像の写実不合格・承認/配置/公開不可は維持。
- V2以前の試験、候補ID、履歴と旧環境は保持。新V3試験に既存正式資産の置換をしない。
