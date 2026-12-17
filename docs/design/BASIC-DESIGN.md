# SILVER REIGN 基本設計 v0.1
## 要件
既存要件定義 SILVER-REIGN-REQUIREMENTS.md を上位仕様とする。固有人物と汎用モデルを区別し、既存モデルを再利用する。主人公は最終章まで無所属。大陸ごとに一章、軍議を中心に進行し、最終章前の国家間戦争は禁止、内乱は50対50まで。最終章では所属変更、同盟、離反、三思想ルートを扱う。
## 人物・国家
character-master.json を人物の正本とする。旧勢力名は歴史資料として保持し、現行国家への割当は地図ID照合後に確定する。鐘守・記録院は国家とは別の組織。出身国、所属国、所属組織、現在地を分離する。年齢、身長、体重、モデルIDは旧台帳と照合して補完し、推測で確定しない。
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
現行オープンワールドの地図データを大陸・国家・都市・領土・位置の唯一の正本とする。旧戦争シミュレーションの地理・三国構成で上書きしない。人物の旧所属は別属性に保存し、現行所属は地図の国家IDに紐付ける。地図ID未照合の値は未確定とする。章は現行大陸単位。固有人物総数は旧原本照合後に確定する。

## 世界地図・人物配置
現行ランタイムと同じ world-preview/design/silver-reign/world-tile-layout.json、eryndor-locations.json、world-preview/regional/manifest.json を参照する。地形、街道、首都、街、村、塔、洞窟、ダンジョンのID・座標を変更しない。生成済み地図の実データは公開成果物から照合する。6大陸の章順・人物配属案：
1. eryndor: リュシア、ガラン、イリス、ミナ
2. zepharis: オルフェ、カイ、レオン
3. lagnas: ヴァルド、セリカ、ザハル
4. nordia: ライゼン、グラド、フィオ
5. orvana: アルテア、ノエル、メーヴ
6. aster: エルネ、ヴェス、エド、シオン
7. 最終章：全大陸。主人公は第6章まで無所属。人物の大陸配属は設計案であり、国家・拠点IDは現行地図との照合後に確定する。追加固有人物は旧台帳から復元後に配属する。
