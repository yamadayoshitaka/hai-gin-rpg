# SILVER REIGN DEV2 — 現行引継ぎ入口（2026-12-30 JST）
## 最初に読む
1. [DETAIL-DESIGN.md](DETAIL-DESIGN.md) の先頭D2-01〜07: 現行仕様、三層、正本、アクション、T01–T05、QA・残工程。
2. [CHECKPOINT.md](CHECKPOINT.md) の先頭: 現在の実測・未解決・次作業。
3. [基本設計](BASIC-DESIGN.md)、[要件定義](../SILVER-REIGN-REQUIREMENTS.md)、[AGENTS.md](../../AGENTS.md)。
設計と事実と承認を分離。古い途中報告を現行の完了判定に使わない。旧アーカイブ DETAIL-DESIGN-ARCHIVE-20261225.md は dev2-objects に存在、dev2にはない。必要な履歴のみ開く。

## 再開順序（マップ専任）
- 最新GitHub HEAD・登録台帳・2D保存・実装・CIログを照合。旧DEV/STAGE/PROD/MAIN/OW・並行マネキンを保護する。
- T01–T05を最優先（現在全受入0/5）。既存ポーンへの実GLB割当・既存画面再生と第1層判定接続を独立並列で着手し、次に衝突→落下→泳ぎ。実装前にD2規約との対応を明示し、設計と違うコードは直す。無断の画面追加・別公開・正本変更は禁止。
- 設計準拠のQA01–13、既存の公開経路で同一revisionの公開実表示まで。コミット・CI成功だけでは完了にしない。直近公開失敗と実ログはCHECKPOINT参照。
- 完了後のみ道路/PBR/植林/破壊/全体最適化を進める。作業中のユーザー割り込みと回帰バグを優先し、その都度状態を更新する。独立作業は並列、依存を守る。

## 開発経路
yamadayoshitaka/hai-gin-rpg dev2-objects → dev2 → yamadayoshitaka/hai-gin-rpg-dev2（既存publish-dev2.yml）。公開はソースrevisionを照合し、画面URLで確認。今回は文書整備のみ。
