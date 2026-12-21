# DEV2 即時読み込み用要約
正本: 同階層 DESIGN.md。旧設計原典: docs/design/DETAIL-DESIGN.md（参照のみ）。本書は抜粋であり詳細仕様を廃止しない。
## 開発規約
即時モード維持。dev2-objectsを開発対象とする。MAINはDEV2統合・公開に必要な場合のみ変更可。devは参照のみ、STAGE/PROD/旧OW変更禁止。「つ」「次」は実行指示。Actionsで改修・検証・差分再開。工程ID、SHA、run ID、結果、エラー、残工程を記録し文書更新を完了条件とする。
## DEV2全体方針（過去チャット抜粋）
DEV2をルートとし各管理機能を下位ブランチで開発、共通ID・データ連携で統合。人間向けStudioは単純な構築・確認UI、実データはChatGPT生成・バッチ反映を基本とする。戦闘管理、共通画面部品管理も対象。詳細なブランチ対応は別途確認。
## オブジェクト正本
安定objectId、PART/ASSY再帰構造（循環禁止）、材質・物性・接続点・ACTION・音源・エフェクト参照。構造階層とACTION実行階層は独立。OBJECT登録一回から各工程と管理画面へ遷移。候補とactiveRevision分離、明示承認、旧有効版保持。画像JPG優先、採寸用RGBA PNG優先。意味認識JSONとPython採寸JSONを統合しBlenderへ。多方向レンダリング比較と回帰補正。詳細はDESIGN.mdのACT/REG/ENV節。
## 再開位置
前回引継ぎ値: 共通基盤42.9%。SHA aadff88fe2661de24784eec8d491f3e0fd7d99c6。診断run 50753084477成功（ログ・成果物の再確認要）。ENV-07設計済み、実装未完了。
残: Python/Blender独立ジョブ、JSON/GLB/PNG成果物連携、ハッシュ再利用、共通環境検証、REG-08-04c椅子実データ、既存12バッチ適用、引継ぎ更新。
文書工程: DEV2設計書特定・取得済み。本要約初版作成。旧DEV抜粋作業は中止。DEV2開始以降のチャット照合と進捗台帳更新を優先。

## 2026-12-21 DEV2開始以降の引継ぎ（過去チャット報告値、実リポジトリ再照合待ち）
- DEV2を新開発ルートとし旧devへの逆反映・自動同期・既存ゲーム上書き禁止。孤立ブランチ要求に対し既存資産・親コミットが残るとの報告あり。独立性は未確認。
- 子ブランチ world/objects/buildings/characters/battle/motion/audio/ui/game/pipeline の10本、manifest dev2/manifest.json（報告SHA d19186f2）。統合メニュー622f58ca、検証バッチd71a6ec（短縮報告値）。
- MAINのDEV2メニュー追加 ad4501eb/4d8c9698/d99e34af、DEVELOPMENT.md 00f9810a、progress.json 519c86e7。統合設定 c508c1e0、統括バッチ754f4073、候補自動公開仕様4525bdb7。候補公開と承認済み切替は区別。実行・公開・キャッシュ検証は未確認。
- objects: 83ebdd0aでmeasure.py/part_measure.py/generate.py再利用方針記録。画像解析・採寸接続は未完了。詳細なACT/REG/ENV仕様はDESIGN.md参照。
- 本チャットの文書コミット87746a92/7264c4c7/b48c6ecf。旧DEV仕様の混在を防ぐため本書から旧仕様抜粋を除外。旧DEV原典・過去チャットは必要時のみ参照し、DEV2採用済みと誤認しない。

## DEV2追加チェックポイント（過去チャット報告値・再検証待ち）
下位ブランチ統合59b9c021、REG-01登録要求4cacbea4、検証run 50742323959成功報告、REG引継ぎ21dcf436、ENV診断統合a150bfe7。Blender GLB・透過PNG基本診断成功報告。Draco不足・非推奨警告は影響未確認。報告値を実装完了・実機承認と同一視しない。次回は実コミット・Actions結果と照合し進捗台帳を更新する。
