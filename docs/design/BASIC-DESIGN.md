# SILVER REIGN 基本設計 v0.1
## 要件
既存要件定義 SILVER-REIGN-REQUIREMENTS.md を上位仕様とする。固有人物と汎用モデルを区別し、既存モデルを再利用する。主人公は最終章まで無所属。大陸ごとに一章、軍議を中心に進行し、最終章前の国家間戦争は禁止、内乱は50対50まで。最終章では所属変更、同盟、離反、三思想ルートを扱う。
## 人物・国家
character-master.json を人物の正本とする。現行国家への割当は地図ID照合後に確定する。出身国、所属国、所属組織、現在地を分離する。年齢、身長、体重、モデルIDは旧台帳と照合して補完し、推測で確定しない。
## 論理設計
Character(id,name,originCountryId,currentFactionId,occupation,personality,role,age,heightCm,weightKg,modelId,status)
Country(id,continentId,name,government)
Faction(id,countryId,name,type)
AffiliationHistory(characterId,factionId,chapterId,eventId)
Relationship(fromId,toId,trust,alliance,eventId)
Council(id,chapterId,participants,agenda,choices,effects)
Chapter(id,continentId,warPolicy)
Event(id,conditions,effects)
Save(schemaVersion,chapterId,affiliations,relationships,councilHistory,eventFlags)
IDは不変。国家と勢力は別管理。所属変更はイベントで履歴を追加する。
## 画面設計
資料ビューア：人物一覧、国・勢力絞り込み、プロフィール、要件一覧、基本設計、質問欄。質問回答は資料検索方式で根拠と暫定状態を表示。外部AI/APIキー不要。自由推論型AIではない。
## 受入条件
旧台帳の全固有人物を復元し重複なし、未確定値を明示、国別検索、人物名質問、要件質問、未知の質問で不明を返す。devのみ公開しstage/mainへの昇格は別途承認。

## 地理マスターの正本（確定）
現行オープンワールドの地図データを大陸・国家・都市・領土・位置の唯一の正本とする。人物の所属は現行地図の国家IDに紐付ける。地図ID未照合の値は未確定とする。章は現行大陸単位。固有人物総数は旧原本照合後に確定する。

## 世界地図・人物配置
現行ランタイムと同じ world-preview/design/silver-reign/world-tile-layout.json、eryndor-locations.json、world-preview/regional/manifest.json を参照する。地形、街道、首都、街、村、塔、洞窟、ダンジョンのID・座標を変更しない。生成済み地図の実データは公開成果物から照合する。6大陸の章順・人物配属案：
1. eryndor: リュシア、ガラン、イリス、ミナ
2. zepharis: オルフェ、カイ、レオン
3. lagnas: ヴァルド、セリカ、ザハル
4. nordia: ライゼン、グラド、フィオ
5. orvana: アルテア、ノエル、メーヴ
6. aster: エルネ、ヴェス、エド、シオン
7. 最終章：全大陸。主人公は第6章まで無所属。人物の大陸配属は設計案であり、国家・拠点IDは現行地図との照合後に確定する。追加固有人物は旧台帳から復元後に配属する。

## エリンドル地理マスター（公開原本取得済み）
原本は docs/design/world/ に保存済み。国家7、地点35。配置座標は manifest.json を優先し、ランタイムの双塔入替も別途反映する。他5大陸の国家・地点は未照合。
- {"id":"celestia","name":"セレスティア連邦"}： 王都セレスティア (celestia-capital)、白銀の宿場町 (celestia-town)、星見の洞窟 (celestia-cave)、旧王国地下遺構 (celestia-dungeon)、黎明の塔 (celestia-tower)
- {"id":"norvein","name":"ノルヴェイン王国"}： 王都ノルヴェイン (norvein-capital)、霜麦の村 (norvein-town)、凍風洞窟 (norvein-cave)、北境砦地下牢 (norvein-dungeon)、白狼の監視塔 (norvein-tower)
- {"id":"valgras","name":"ヴァルグラス帝国"}： 帝都ヴァルグラス (valgras-capital)、黒鉄の鉱山町 (valgras-town)、赤鉄坑道 (valgras-cave)、帝国旧兵器庫 (valgras-dungeon)、黒鷲の塔 (valgras-tower)
- {"id":"leandor","name":"レアンドル公国"}： 公都レアンドル (leandor-capital)、風車の町 (leandor-town)、風鳴りの洞窟 (leandor-cave)、自由騎士の廃砦 (leandor-dungeon)、西境の灯塔 (leandor-tower)
- {"id":"iris","name":"イリス教国"}： 聖都イリス (iris-capital)、巡礼宿場 (iris-town)、聖泉洞窟 (iris-cave)、封印の地下聖堂 (iris-dungeon)、月祈りの塔 (iris-tower)
- {"id":"almarest","name":"アルマレスト王国"}： 商都アルマレスト (almarest-capital)、黄金市の町 (almarest-town)、琥珀の洞窟 (almarest-cave)、没落貴族の地下宮殿 (almarest-dungeon)、黄金の塔 (almarest-tower)
- {"id":"estria","name":"エストリア同盟"}： 港都エストリア (estria-capital)、潮風の町 (estria-town)、海蝕洞窟 (estria-cave)、密輸団の地下水路 (estria-dungeon)、海峡の灯塔 (estria-tower)

## 残り5大陸の地理定義の照合結果
取得済み world-tile-layout.json には6大陸の中心座標・半径が存在するが、objects はセレスティアの城1件のみ。取得済み地点台帳はエリンドル専用であり、他5大陸の国家・都市・ダンジョンの既存名称は確認できない。未確認の国家IDや施設IDを捏造せず、人物の大陸配属のみ維持する。追加の既存台帳を発見した場合に照合して登録する。

## 人物資産の継承範囲（確定）
過去の設定から継承するのは固有人物のID・名前・容姿・原画・職業・プロフィール・性格のみ。所属、関係、物語、国家、地理、章、戦争ルールは現行設計を正本とし、新規定義する。既存OWの実装資産は維持する。


## 物語・シナリオ基本設計 v0.1（新規案）
### 世界観と導入
六大陸はそれぞれ異なる政治・経済・文化を持つ。大陸間の交易が拡大する一方、国内では貧富の差、権力争い、資源不足が深刻化している。主人公は特定国家に仕えない軍師として王都セレスティアを訪れ、地方の反乱に巻き込まれる。戦場で勝つだけでは平和を維持できないことを知り、各大陸の問題を解決しながら世界の統治のあり方を探る。
### 第1章 エリンドル：分裂する王冠
リュシアから国内の反乱鎮圧を依頼される。白銀の宿場町でミナと出会い、徴税と物資不足の実態を知る。旧王国地下遺構で不正な物資移送の証拠を探す。ガランと防衛策を協議し、イリスと救護・避難計画を立てる。セレスティア連邦内の反乱勢力との交渉または50対50の戦闘を経て、統治改革・停戦・強硬鎮圧のいずれかを選ぶ。他国への訪問は外交・調査に限定する。
### 第2章 ゼファリス：閉ざされた航路
オルフェ、カイ、レオンと出会う。港湾の利権争いと国内の武装商団により交易が停滞する。護送、潜入、帳簿調査、軍議を経て、航路の共同管理・商団との妥協・武装解除を選ぶ。
### 第3章 ラグナス：帝位の代償
ヴァルド、セリカ、ザハルを中心とする継承問題。宮廷派閥と地方反乱の背景を調べ、軍議で後継者支持、権限分散、現体制維持を選ぶ。国家間戦争は発生させない。
### 第4章 ノルディア：凍土の誓い
ライゼン、グラド、フィオと共に補給危機と軍内部の反乱に対処する。避難路確保、物資輸送、防衛陣地の設営を行い、軍議で救援優先・防衛優先・反乱軍との停戦を決定する。
### 第5章 オルヴァーナ：森と境界
アルテア、ノエル、メーヴと出会う。森林資源の開発を巡る国内対立を調査し、住民・開発派・保護派の利害を調整する。保護協定、共同利用、強制的な統制から方針を選ぶ。
### 第6章 アステル：世界の選択
エルネ、ヴェス、エド、シオンと共に各大陸の危機の共通要因を調査する。古代文明の遺構に残る広域交通・資源管理技術を巡り、各勢力が異なる利用方針を提示する。情報公開・限定共有・管理権集中を選び、最終章の国際軍議へ進む。
### 第7章 最終章：銀の覇権
主人公は初めて所属先を選ぶ。過去の協力・対立・約束・戦果により各国家の同盟条件が変化する。国際軍議、外交、潜入、国家間戦争を解禁する。所属変更・同盟解除・裏切り・再交渉が可能。結末は所属国ではなく最終的な政治方針と行動で決まる。
- 世界秩序：共同規約と国際的な紛争調停機構を成立させる。
- 独占覇権：単一勢力が世界の軍事・政治的主導権を握る。
- 大陸自治：各大陸の独立性を守り、限定的な相互協力を成立させる。
### 共通シナリオ進行
導入会話→現地探索→情報収集→軍議→方針選択→任務（交渉・潜入・探索・戦闘）→結果判定→人物関係・地域状態更新→次の軍議。戦闘勝利のみを進行条件とせず、交渉や救援による解決も可能にする。各章で選択に応じた後日談を発生させる。
### シナリオデータと分岐
Scenario(id,chapterId,title,synopsis,locationIds,characterIds,prerequisites,eventIds)
Scene(id,scenarioId,locationId,speakers,dialogue,voice,animation,camera,next)
Choice(id,sceneId,conditions,effects,nextSceneId)
Ending(id,ideology,conditions,epilogue)
信頼、約束、民間被害、地域安定、同盟履歴、思想傾向を保存する。最終章前は国家間戦争を禁止し、国内戦闘は最大50対50。選択の数値・閾値・具体的台詞は詳細設計で決定する。
### 未確定事項
第2〜6章の国家・施設IDは現行地図との照合待ち。上記の事件、古代技術、人物の役割、章題は新規設計案であり既存設定の復元ではない。追加固有人物は発見後に配役する。ゲーム実装・公開は別工程。
