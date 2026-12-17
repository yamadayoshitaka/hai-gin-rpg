# SILVER REIGN 基本設計 v0.1
## 要件
既存要件定義 SILVER-REIGN-REQUIREMENTS.md を上位仕様とする。固有22人と汎用20体を区別し、既存モデルを再利用する。主人公は最終章まで無所属。大陸ごとに一章、軍議を中心に進行し、最終章前の国家間戦争は禁止、内乱は50対50まで。最終章では所属変更、同盟、離反、三思想ルートを扱う。
## 人物・国家
character-master.json を人物の正本とする。灰銀・紅炎・翠嵐は旧勢力名を仮国名として使用。鐘守・記録院は国家とは別の組織。6大陸12国家の旧試案との対応は未確定。出身国、所属国、所属組織、現在地を分離する。年齢、身長、体重、モデルIDは旧台帳と照合して補完し、推測で確定しない。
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
22固有人物の重複なし、未確定値を明示、国別検索、人物名質問、要件質問、未知の質問で不明を返す。devのみ公開しstage/mainへの昇格は別途承認。
