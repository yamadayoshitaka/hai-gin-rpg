# P335 ChatGPT → GitHub → Blender 受付契約

起動例「source64でリュシアを作って、そのままバッチ実行」。対象IDだけ変更。まずmanifest.json、PROMPT_TEMPLATE.md、本人profileを取得し、本人原画の実画像を読み込む。原画未登録の人物は停止。固定レイアウトSVGは配置のみ。各ページ用プロンプトは p335_source64.py prompts --character ID --layout two_sheets で展開可能。ChatGPT Imagesで生成（API追加課金なし、生成上限厳守）。実画像の解像度とセル配置を検査。足りなければ compact_pages を使用し、生成予算不足なら未完のまま保存。

実PNGを assets/face-jobs/ID/source64/ に保存。全ページのSHA256と本人原画SHA256を記入したready.jsonを最後に同一コミット、または最後のコミットで登録する。画像へのURLだけでは不可。GitHub Actionsはready.json変更で受付を起動。手動も可、scheduleなし。画像バイナリの受け渡しは現チャットで実転送が可能な場合のみ実行し、できない場合はユーザーによるPNGアップロードを必要とする。チャット側の画像生成はGitHub runnerから直接呼べない。

受付は64セルの形式・ハッシュ・空白・完全重複・原寸を検査し、原画保持・個別PNG・JPG・監査JSONを保存。内容品質（本人性、角度、耳、髪型）、全64セルを使う設計・深度・Blender造形アダプタは未接続。受付成功を3D成功扱いしない。P334は34セル専用なのでそのまま呼ばない。P335の次工程は補足資料の拘束を実装し、合格後のみP245品質ゲートと公開へ接続する。既存公開モデル・P334原画は変更しない。

## P335 個別セル回収方式（2026-12-06）
ChatGPT Imagesが指定ページ順を守らない場合、画像を原寸のまま切り出し、内容確認済みのセルだけを個別PNGとして蓄積できる。manifestのindividual_cellsは64個の名前付きPNGを要求する。個別セルのready.jsonはlayout=individual_cells、pagesに全64個の実SHA256、cell_mapping_reviewed=trueを記録。候補段階はcandidates/へ隔離し、ready.jsonを作らない。左右・角度が不確実な候補を正式セルとして登録しない。WebP等は拡大せずPNGに変換可能。形式検査は独立内容品質保証ではない。生成上限・原画同一性を維持する。

## P335 リュシア補足候補の実データ転送と試作（2026-12-06）
ChatGPT Images生成の4実画像をGit blob SHA-1照合で登録（front_views、overview_A/B、ears）。64セル正式入力は未完成、overviewは解像度/配置不足、耳の左右校正未検証。既存34セルと候補を使う専用Blender試作 p335_candidate_blender.py では、耳原画の暫定輪郭・既存正側面の耳位置から独立耳メッシュ、局所頭部膨らみ抑制、髪色実画像サンプル、後頭部の閉じた立体お団子と毛束を追加。P334全工程を継承、実行結果未確認、品質ゲートはsource64_complete=falseで必ず未合格。既存モデル・原画維持、公開なし、スケジュールOFF。正式64セル・汎用Blender接続とは区別する。
