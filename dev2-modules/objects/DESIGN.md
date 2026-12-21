# オブジェクト生成・承認契約
安定したobjectIdを正本とし、旧DEVのマスタID、所作、物理、衝突、接続点を棚卸しして対応付ける。建築物ASSYと世界配置はobjectId参照。旧DEV実行時参照禁止。
ChatGPT生成原画を四方向画像・寸法・補助画像として登録し、ビューアで確認する。認証済み生成要求ボタンからActionsへ接続し、採寸・Blender・GLB検証を実行。秘密情報をPagesに置かない。
状態：image_registered→generating→candidate→approved。失敗時failed。候補と有効版を分離し、承認時のみactiveRevisionを切り替える。承認済みモデルの再生成・上書き可。旧有効版は新承認まで維持し、参照ID・所作を継承。衝突・接続点互換性を検証。公開は統括バッチで一括。
原画のチャットからGitHubへの転送経路、認証済みボタン、旧ID対応表は実装・検証が必要。
工程：旧マスタ棚卸し、ID対応、画像登録、生成要求、GLB生成、3D確認、承認切替、上書き回帰試験、統合公開。
## 正式採用：PART／ASSY共通マスタ
OBJECTを安定IDの正本とし、OBJECT_PART、OBJECT_ASSY、OBJECT_IMAGE、OBJECT_MODEL、OBJECT_BEHAVIOR、OBJECT_PHYSICS、OBJECT_MATERIAL、OBJECT_CONNECTORを論理分離する。ASSYはPARTまたはASSYを参照し、配置インスタンスごとに座標・回転・縮尺・接続点を保持する。循環参照は禁止。同一部品を複数配置してもマスタは重複させない。
建築物Studioは階数・部屋割り・内装配置・全体設計と検証を担当し、ASSYの正本はオブジェクト側に置く。世界配置も共通ID参照。可動・破壊ノードは独立保持し静的部分のみ統合する。既存214件のIDは維持し、実データ検査に基づいて再分類する。承認済み版の変更は依存ASSYの互換性検査後に反映する。
最初の試験対象は木製椅子を候補とする。既存所作実装の確認、原画登録、部品生成、ASSY組立、GLB確認、承認、上書き回帰試験を一巡させる。
