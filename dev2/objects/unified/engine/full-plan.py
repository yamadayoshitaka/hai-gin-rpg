"""146 stage inventory and resumable execution evidence. No task automatically approved."""
import json,sys
from pathlib import Path
groups=[
('A','共通基盤',['4分類共通入力テンプレート','原画生成プロンプト','不足原画補完','原画アップロード','永続登録・ハッシュ','自動起動','チェックポイント','重複・資産保護']),
('C','画像認識',['背景除去','多方向画像分割','OCR寸法','輪郭特徴点','部品認識・分離','3軸・角度採寸','不足寸法・矛盾検査','材質・模様認識','部品接続分析','ASSY自動生成']),
('D','オブジェクト',['部品3D生成','多方向立体復元','曲面装飾','テクスチャ投影','組立接合','可動関節','GLB出力','原画一致度']),
('E','建築物',['外観構造認識','壁柱梁屋根','窓ドア開閉','階層床天井','部屋間取り','階段踊り場手すり','地下屋上昇降機','家具設備','内外装テクスチャ','室内照明','内外通行・衝突','GLB出力']),
('F','地形',['地形高さ認識','高低差メッシュ','隣接境界','道路坂階段','河川湖海滝','植生・岩','建築物配置','地形材質','地形衝突歩行','大陸統合']),
('G','人物',['全身多方向認識','顔ランドマーク','顔採寸造形','目瞼眉睫毛眼球','鼻唇耳口腔','髪毛束','身体筋肉関節','手指足指','衣装装備','骨格ボーン','スキニング','肌髪衣装テクスチャ','表情瞬き視線','52表情','口形音声','髪衣装揺れ','GLB出力','顔全身比較']),
('H','物理',['体積重量','重心慣性','材質耐久','衝突形状','重力落下反発','持ち上げ運ぶ','押す引きずる','投げる打撃','床材摩擦','衝撃ダメージ','部分分離','全体崩壊','燃焼延焼','炎煙煤炭化焼失','経年劣化','風水外力','実物理エンジン','リセット']),
('I','アクション',['アクションマスター','部品紐付け','可動機構','待機歩行走行','ジャンプしゃがみ壁','武器攻撃','防御パリィ回避','被弾ノックバックダウン','モーションブレンド','IK接触','アクション物理','ゲーム操作']),
('I','音源',['音源マスター','音源登録','材質別衝突音','摩擦音','破壊崩壊音','燃焼環境音','足音装備','攻撃被弾掛け声','ドア家具操作','衝撃音量','空間音響','BGM切替','物理モーション音同期','Android音声']),
('K','最適化',['ポリゴン削減','LOD','テクスチャ統合','テクスチャ圧縮解像度','インスタンシング','静的統合','キャッシュ差分','メモリGPU','Pixel FPS','品質負荷自動調整']),
('J','品質承認',['GLB整合','多方向確認','原画自動比較','寸法誤差','自動修正ループ','ASSY検査','物理アクション試験','音源試験','承認管理','一括承認','永続正式登録','版管理ロールバック']),
('L','ビューア公開',['階層一覧','共通スタジオ','4分類ビューア','原画比較','物理操作','モーション試験','音源試験','スマホUI','DEV2統合','専用公開','公開一致','設計実行記録','自動継続・再試行','ゲーム接続'])]
def create():
 tasks=[];i=0
 verified={1,2,5,8,25,38,40,65,121,134,141,142,143,144}
 # Evidence partial explicitly distinguishes unit tests from acceptance.
 partial={3,4,6,7,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,26,27,28,29,30,31,32,34,35,37,39,41,46,47,49,55,57,58,59,60,65,66,67,68,69,70,71,72,73,74,75,76,77,78,79,80,81,83,84,85,86,87,88,90,95,97,98,99,100,101,102,105,106,109,111,112,114,122,123,124,125,126,127,128,129,130,131,132,133,135,136,137,138,139,140,145}
 handlers={'recognition':[9,10,11,12,13,14,16,27,39,49], 'legacy-hull':[20,26,49,66,111,112,123,125], 'rig':[55,58,59,65,88,90], 'building':[28,29,30,31,32,34,35,38], 'terrain':[40,41,47], 'physics':[67,70,71,72,73,74,75,76,77,78,79,80,83,84,95,127], 'audio':[97,98,99,100,101,102,105,106,109,128], 'viewer':[135,137,138,139,140], 'publication':[141,142,143,144]}
 for batch,group,labels in groups:
  for title in labels:
   i+=1;h=[k for k,ids in handlers.items() if i in ids];status='verified_previous' if i in verified else 'partial' if i in partial else 'pending'
   tasks.append({'id':f'SR{i:03d}','group':group,'batch':batch,'title':title,'state':status,'automatedChecks':h,'acceptance':'actual artifact + relevant test + visual/device/approval gate where required'})
 assert i==146
 return {'version':1,'policy':{'maxAttempts':5,'branch':'dev2-objects','integration':'dev2','publishRepo':'hai-gin-rpg-dev2','approvalRequired':True,'preserveExisting':True,'noLegacyWrites':True,'skipVerifiedIdenticalInput':True},'tasks':tasks,'executionOrder':['recognition','legacy-hull','rig','building','terrain','physics','audio','viewer','publication'],'blockedAcceptance':['full semantic parts and face quality','true IK/ragdoll','realistic structural failure','Android physical device','human approval']}
if __name__=='__main__':
 p=Path(sys.argv[1]);p.write_text(json.dumps(create(),ensure_ascii=False,indent=2)+'\n')
