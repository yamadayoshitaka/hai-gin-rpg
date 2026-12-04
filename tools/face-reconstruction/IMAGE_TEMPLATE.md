# P243 画像入力テンプレート（ChatGPT Images 用）
この規格は各キャラクター共通。入力は本人の承認済み原画だけ。旧GLB、他人の頭部・髪、手動採寸JSONを要求しない。
画像を生成する段階では3D完成と報告しない。本人の実画像がない場合は本人原画を取得してから作成する。

## P250 優先：成功済み女主人公を画像フォーマットにする二重参照指示
画像生成時には実際の画像を2種類添付する。Aは女主人公の成功済み制作資料（構図・画角・セル順・倍率・照明・パーツ分離形式のみ参照）、Bは対象人物の本人原画（顔立ち・骨格・年齢・目色・肌色・髪型・髪色・髭・固有装飾のみ参照）。Aの顔・髪・性別をBへ移植しない。Aの実画像が取得できなければその旨を記録し、文章のみを画像参照済みと扱わない。
共通生成指示：「画像Aの制作資料フォーマットをそのまま再現し、描かれる人物だけを画像Bの本人に置き換えてください。頭部の角度・大きさ・配置・各表情と母音の対応を揃え、本人の造形と髪型を厳密に維持してください。スキンヘッド、髪付き、独立髪、喜怒哀楽3段階、正面と側面の母音、眼球とまぶた、顎首、上下歯列と舌・口腔の全資料を用意してください。」
最初に人物別の統合制作資料を一括生成して内容の確認に用い、次にその同一構図をセット別の画像へ展開する。統合資料は参考用であり84セルの形式合格とは別。必要なセルを原寸512px以上（推奨1024px）で生成し、欠損・誤角度・別人化・低解像度だけを再生成する。縮小された統合資料の切り出し拡大でゲートを回避しない。新規人物は本人原画を個別に添付し、女主人公の顔・メッシュは流用しない。女主人公P245の承認済みGLB・実レンダーは品質比較専用。シオンとガランも同方式で刷新する。


### 実画像テンプレートAの取得先（P250）
GitHub `p232-heroine-image-build` ブランチの `assets/face-source/commander-female/` の以下6ファイルを実取得し、Git blob SHA-1を照合済み。新規人物の生成時は対象セットに対応するAを実際に添付すること。旧6セットのレイアウト参照であり、P243の84セル規格を満たす入力一式ではない。表情20セル・顎首・歯列・多方向まぶた・側面母音は最新版の規格に従って追加する。
- [01_bald.webp](https://github.com/yamadayoshitaka/hai-gin-rpg/blob/p232-heroine-image-build/assets/face-source/commander-female/01_bald.webp) — blob 82a945d50d5a28751e456ee6924338af8d329a27
- [02_hair.webp](https://github.com/yamadayoshitaka/hai-gin-rpg/blob/p232-heroine-image-build/assets/face-source/commander-female/02_hair.webp) — blob f4407d30f4d07f5afae7555e2cee45f41318a5d2
- [03_groom.webp](https://github.com/yamadayoshitaka/hai-gin-rpg/blob/p232-heroine-image-build/assets/face-source/commander-female/03_groom.webp) — blob 66f1080d0881bfe4ebb43e6abc3d5788b178dc81
- [04_expression.webp](https://github.com/yamadayoshitaka/hai-gin-rpg/blob/p232-heroine-image-build/assets/face-source/commander-female/04_expression.webp) — blob 4d7a63b8b2132d9f17900a0efab7ba261e53ac6e
- [05_viseme.webp](https://github.com/yamadayoshitaka/hai-gin-rpg/blob/p232-heroine-image-build/assets/face-source/commander-female/05_viseme.webp) — blob 089b3b1826b87973e2360e4da9b7f5b231566a52
- [06_detail.webp](https://github.com/yamadayoshitaka/hai-gin-rpg/blob/p232-heroine-image-build/assets/face-source/commander-female/06_detail.webp) — blob c5ee4939513bf7802187552004cacda03e5dbb0a

## 共通プロンプト
添付した本人原画の顔立ち・年齢・骨格・肌色・目色・髪型・髪色を厳密に保った、3Dゲーム制作向けの同一人物資料を作成する。FF13/FF15相当を目標とする自然な人体造形。全画像は正射影、望遠パースなし、同じ撮影距離、同じ頭部尺度、同じ頭頂・眼・顎の高さ、均一な拡散光、背景は無地の中間灰色。首は鎖骨手前まで、衣服とアクセサリーは描かず、髪あり資料では長髪の先端を切らない。画像内部に文字・線・枠・影付き背景・番号を入れない。別人化、左右反転での疑似側面、誇張した表情を禁止。同一人物の非観測面は推定資料として扱う。
各画像はPNG、正方形、独立ファイル推奨1024px以上（下限512px）。シートを使う場合は隙間なしの等サイズ正方形セルで、左上から行優先の指定順。拡大補間のみで解像度条件を満たしたことにしない。位置合わせは頭頂と顎・眼位置を揃えるが、顔の形を変形させて合わせない。

## 必須画像セット
キャラIDごとに次の10シート、または同名フォルダ内の個別PNGを提出。
方向名は front=0°, front45=45°, side90=90°, back=180°, side270=270°, front315=315°。角度は正面から見てカメラがキャラの左側へ回る向きを正とする。
- 01_bald.png：3列×2行。front, front45, side90, back, side270, front315。髪・ひげ・装飾なし、無表情、自然な閉口、眼は開く。耳と頭頂と首を完全表示。
- 02_hair.png：3列×2行。同じ方向順・同じ頭部尺度。本人の本来の髪型・色・分け目・生え際・毛束・長さ。ひげがある本人はひげも表示。
- 03_groom.png：3列×2行。同じ方向順。本人の髪だけを位置・形・尺度を保って描画する。頭皮と顔は描かず、毛束の根元と前後・側面の層が判別できること。見えない根元は推定。
- 04_expression.png：5列×4行。neutral, joy, joy_mid, joy_strong, anger, anger_mid, anger_strong, sad, sad_mid, sad_strong, fun, fun_mid, fun_strong, blink, look_left, look_right, look_up, look_down, brow_up, brow_down。各感情は弱・中・強の3段階で、眉・目・頬・口角・顎の解剖学的連動を別々に描く。単なる拡大・誇張は禁止。正面、同じ本人、スキンヘッド、同一照明。喜=口角上昇、怒=眉間と眼の緊張、哀=内眉と口角の変化、楽=自然な笑い。眼球とまぶた、頬の連動を見せる。
- 05_viseme.png：3列×2行。neutral, A, I, U, E, O。正面スキンヘッド、本人の口・顎・頬・歯列・舌が自然に発音形へ変形する。ア=顎開口、イ=口角横引き、ウ=口唇突出/すぼめ、エ=横引きと中開口、オ=丸い開口。口周囲のみの貼付画像は禁止。
- 06_detail.png：3列×2行。eyes_front, eye_side, nose_side, lips_closed, mouth_open, ear_side。本人の部分拡大。口腔画像は自然な開口、上下歯列・歯茎・舌の形と位置。眼の画像は眼球・上下まぶた・涙丘・目頭/目尻。耳内部の耳甲介・耳輪を含む。
- 07_jaw_neck.png：3列×2行。front_neutral, front45_neutral, side90_neutral, side270_neutral, underside_neutral, side90_open。スキンヘッドで耳・下顎角・オトガイ・顎下・首の前後面を遮らない。下顎角と顎先の自然な曲率、左右幅、顎下から首への接続、開口時の下顎回転を同一人物・同一尺度で示す。顎下は視線を上向きにせずカメラを下から向ける。正面だけで奥行きを決定しない。
- 08_dental_oral.png：3列×2行。closed_front, slightly_open_front, A_front, A_side90, upper_arch, lower_arch。最初の4セルは唇・口角・顎までを含む拡大、後2セルは上下歯列弓の制作用解剖資料。個々の切歯・犬歯・小臼歯・大臼歯、歯間、歯茎、舌、口腔奥行きを区別。閉口時は歯の露出なし、軽い開口で自然な上歯列、Aで上下歯列と舌、側面で前突・噛み合わせ・顎回転を確認。歯の色・形・本数は人物の年齢・設定に合わせる。原画で見えない口腔と歯列弓は解剖学的推定として明記する。
- 07/08は初期入力の必須資料であり、後工程の追加オプションではない。各セルは可能なら独立1024px以上。今回の女主人公の3方向＋口元4コマの資料画は品質目標であり、不足する角度・歯列弓の資料は別生成して補完する。資料画をそのまま完成3D・測定済み実形状と扱わない。
- 09_eyelids.png：4列×4行。行優先で open_front, quarter_front, half_front, closed_front / open_front45, quarter_front45, half_front45, closed_front45 / open_side90, quarter_side90, half_side90, closed_side90 / wink_L_front, wink_R_front, closed_front315, closed_side270。quarterは閉鎖率約25%、halfは約50%、closedは100%。髪なし、両眉・眼窩・目頭・目尻・涙丘・涙袋を含む眼周囲拡大、視線と頭部姿勢・カメラ倍率は固定。上まぶたは球面に沿って下がり、下まぶたも自然に追従。閉眼時には細い連続した接触線と自然なまつ毛が見え、眼球・白目・虹彩は露出しない。厚い楕円の蓋、貼付板、皮膚で塗りつぶした眼、閉じても眼の形の輪が残る描写は禁止。左右の独立閉眼も必須。原画由来の推定形状であり実測ではない。16セルの内容・角度・閉鎖率・本人一致を別途審査する。
- 10_viseme_side.png：3列×2行。neutral, A, I, U, E, O。真横からのスキンヘッド顔と首。同じ顎関節・歯列・舌の動きを正面05と対応させる。唇の突出・口角の閉鎖・下顎回転を確認。
推奨追加：頭頂、斜め後ろ135/225、髪生え際。

## 保存パス
assets/face-input/<character-id>/01_bald.png ... 10_viseme_side.png
または assets/face-input/<character-id>/01_bald/front.png ... といった各セル個別PNG。
正式ID：commander-female / commander-male / iris / lucia。他キャラも同規格。
画像だけを入力として受け付け、マスク・校正・特徴点・メッシュ・UV・ボーン・モーフは処理側で生成。
異なる形式のシートを無理に切断しない。欠損・不一致は原画の再生成を要求し、代替人物やカタログ髪を自動使用しない。

## 制作開始の呼び出し例
「P243画像テンプレートでイリスを生成して」→本人原画から10シート（計84セル）を用意。
「P243でイリスの顔を作って」→GitHub上に揃った画像からBlenderで全工程を1回起動。
現時点ではテンプレート仕様。Blenderの一括生成器が合格したことを意味しない。

## 必須の入力ゲート
p243_image_intake.py を対象キャラの assets/face-input/<id>/ に対して実行。10セット84セル、PNG、512px以上、空白・同一グループ内の完全重複・欠損を拒否する。欠損一覧を返して停止。1024px推奨。合格前に3D処理を呼び出さない。形式合格は本人一致・角度・表情・解剖の内容合格ではない。内容検査を別途実行する必要があり、現状の形式ゲートでは generation_allowed=false を維持する。
新規キャラ選択時はこのテンプレートを全セット一括の生成指示として使用し、不足・不合格セルだけを再生成する。一度の画像生成で84セルが揃うとは保証せず、1回の制作依頼から内部で必要な生成を行う設計とする。旧6/8セットは新規のP243合格にしない。

旧P242の09は6セルで不合格。P243ではまぶた専用16セル・表情20セルを必須とする。形式検査後も内容審査を満たさない限り生成許可を出さない。正面・斜め・側面の目元資料を先に確保してから眼窩を設計し、後付けで閉眼板を追加しない。
