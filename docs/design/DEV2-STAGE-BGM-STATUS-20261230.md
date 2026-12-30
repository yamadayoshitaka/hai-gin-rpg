# DEV2 ステージBGM連携 実装・検証記録 (2026-12-30)

対象: dev2-objects のみ。旧DEV/STAGE/PROD/MAIN/OW、別作業ラインのマネキン関連は変更しない。

## 実装済み
- `dev2/objects/bgm-master.json`: 音源登録ID（BGM_FIELD, BGM_COAST, BGM_SNOW）と既存CC0音源パス。
- `dev2/objects/stage-bgm-bindings.json`: 暫定ステージID（ERINDOR_FIELD, ERINDOR_COAST, ERINDOR_SNOW）からBGM IDへの対応。
- `dev2/ui/stage-bgm-resolver.mjs`: 重複ID・未登録参照を拒否する共通解決処理。
- `dev2/erindor-walk-prototype.html`: マスタを読み込み、ステージID経由でBGMを選択。音源エラー時のボタン復旧と再試行時のソース再読み込み。
- `qa/dev2-walk-bgm-regression.test.mjs` / `.github/workflows/dev2-walk-bgm-qa.yml`: 6件の自動回帰検査。

## CI証跡
- BGM 4件成功: https://github.com/yamadayoshitaka/hai-gin-rpg/actions/runs/52700340296
- BGM 5件成功: https://github.com/yamadayoshitaka/hai-gin-rpg/actions/runs/52700417746
- BGM 6件: https://github.com/yamadayoshitaka/hai-gin-rpg/actions/runs/52700553808 （最終結果はActionsで確認）
- 水泳/物理 13件成功: https://github.com/yamadayoshitaka/hai-gin-rpg/actions/runs/52699909450

## 未完了・公開禁止
- 暫定ステージIDを正式なステージ管理の登録IDへ統合する作業は未完了。
- 城下町・建物固有BGMのマスタ登録、優先順位、エリア切替は未完了。
- 実ブラウザ・実機での音声再生、ステージ遷移、3D実表示は未検証。
- T01〜T05の正式受入は0/5。開発ブランチのCI成功だけでは正式公開しない。
- 他作業ラインと同時編集される巨大なCHECKPOINT.mdは、この記録作成では上書きしない。

## 追記: 建物BGMと最新CI
- `dev2/objects/building-bgm-bindings.json` を登録正本として追加。現時点の `buildings` は空であり、正式な建物IDや音源は捏造していない。
- `dev2/ui/stage-bgm-resolver.mjs` に `createLocationBgmResolver` を追加。登録済み建物BGMを優先し、未登録の建物ではステージBGMへフォールバックする。
- 歩行ビューアは `stageId` と `buildingId` のクエリ入力を受け、未登録の明示IDを拒否。建物BGMマスタを読み込んで共通解決器に接続。
- 回帰テスト12件成功: https://github.com/yamadayoshitaka/hai-gin-rpg/actions/runs/52701157112
- 水泳・物理13件と合計25件成功。ただし静的検査・単体テストであり実ブラウザの音声確認ではない。
- 未完了: 正式な建物/ステージ管理IDとの自動接続、実際の建物内外切替、実機音声確認、T01〜T05、統合と公開。

## 追加実装と品質ゲート（2026-12-30）
- ステージ変更イベント `sr:walk-stage-change` と建物変更イベント `sr:walk-building-change` を歩行ビューアで受信する。登録済みIDのみ許可。
- ステージ変更時は建物BGMコンテキストをクリアし、別ステージへの屋内音源持ち越しを防止。
- 実際の音源パスを再生状態の同一性判定に使い、変更時は旧音源を停止してから新音源を読み込む。
- テレメトリ: `document.documentElement.dataset.bgmStage`、`bgmBuilding`、`bgmSource`、`bgmTrack`、`bgmState`。
- CI #52701823136 は失敗。原因は旧形式の静的アサーションであり、`305960fa` にて修正。**再実行成功は未確認**。
- 正式なステージ/建物ID、地理的トリガー、実機音声再生、T01〜T05統合回帰は未完了。**公開禁止を継続**。
