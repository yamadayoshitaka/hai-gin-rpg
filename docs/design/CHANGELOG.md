- 2026-12-26 / 原因: 森林床第5回で葉の実写形状は改善したが自然な地形接合/LOD/スマホ検証が未合格 / 変更: 実Cycles4画像・GLB3LODのSHAと5/5不合格を記録、同一資産の6回目自動生成禁止。既存GLBのphoto alpha材質名検査器の文字列不一致を修正し再生成なしで元artifactのみ監査 / 対象: photo_research_reviews.json、verify_final_oak_leaf_glb.py、dev2-forestfloor-leafset-final.yml、dev2-forestfloor-existing-fifth-verify.yml / Run:51890799552／artifact17890220660 / 未解決: 写実品質・自然境界・Pixel8a・正式2D→3D配置。

- 2026-12-26 / 原因: 森林床の4回目の実Cycles目視で写真地面に重ねた葉が板/石片に見え、写真級品質が未達 / 変更: 写真PBR研究4件の独立Run・artifact・SHAと失敗理由を `photo_research_reviews.json` に記録し、残り1回を厳格ゲートで保護 / 対象: `photo_research_reviews.json`, `photo_research_gate.py`, `run_two_pass_photoreal.py`, workflow / SHA: (this checkpoint commit) / CI: commit後のRunで検証 / 未解決: 実葉写真alpha原本・写真級合格・Pixel 8a実測・正式2D→3D。

## 2026-12-26 水系構造再設計・光学回帰
- 原因: 既存実画像で滝の白布状落水と浅瀬の不透明な水面が写実FAIL。
- 変更: `render_water_redesign.py` の水・落水・泡のalpha/透過/色/roughness調整。コミット `84b13be1197029067cf41df1835d794bb744a3aa`。
- CHECKPOINT更新 `bee1c32ab4d3dee290e0d60bfefdf5ddbf37f1e4`。新規Cycles近中遠6枚・GLB・LODの検証待ち。未承認、2D未配置。旧5/5候補は停止を継続。

## 2026-12-25 川Revision 4 実装
- `72b6a67a6ff7fbc83a918934ef1d4e0bf17b41cd`: 河岸の平滑な掘削断面、水面の光学設定と幅、Cyclesデノイズを変更。対象 `build_nature_blender.py`。
- 自動Actions: parallel nature `51789758029`、nature rebuild `51789758010`。いずれも実画像・品質結果未確定。未承認維持。道路/岩の5回上限は変更なし。

# DEV2 変更履歴索引
- [2026-12-25以前の全履歴（原本完全保存）](DETAIL-DESIGN-ARCHIVE-20261225.md) — 旧DEV記録を含む全文433,239文字、Git blob `d5fee7bbcf42291a0f2b948ed3c4f4f08fc5cb83`。各日付・コミットSHA・Run・失敗/未確認の記述を省略せず保持。
- 2026-12-25: 詳細設計書を現行仕様、履歴索引、CHECKPOINTに分離。原本の内容は削除せずアーカイブへ完全複製。原本保存コミット `8b669210cd68dc7e50de379cc02f582e1aa54bb1`。
- 今後の追記形式: 日付 / 原因 / 変更 / 対象ファイル / SHA / CI・実描画 / 統合・公開 / 未解決。

- 2026-12-25 / 原因: Pages Run `51776681181` で廃止済み区画JSONの固定必須検査が残存 / 変更: 公開workflowから `objects/map-studio/erindor-sector-0-0.json` の固定参照を除去、既存SHA照合は維持 / 対象: 公開repo `.github/workflows/publish-dev2.yml` / SHA: `b11046b396081a6492eb65f1c0c7336541c7f59a` / 検証: Pages Run `51777284770` **success** / 未解決: 実ブラウザ・Android描画確認。
- 2026-12-25 / 原因: 独立候補生成を公開待ちで停止させない / 変更: 並列生成起動条件拡張 / 対象: `.github/workflows/dev2-parallel-nature-generation.yml` / SHA: `e4296c614e10bd70c0cb8e100b5603448dbacc71` / 検証: 5生成ジョブと後続候補登録 Run `51777071584` **success** / 未解決: 各候補の写実品質の目視合格。

- 2026-12-25 / 原因: 写実化対象外の試作と重複した旧自然・樹木モデルが一覧を汚染 / 変更: マスタ38→22件、旧11件の102ファイルと試作5件の関連ファイルを現行dev2-objectsから削除、release_gateを候補主体に更新 / SHA: 718fd656、4a76ed98、bea0ba71、e5f1352b / 検証: 現行Git treeに旧11件の専用ディレクトリ配下blob 0件 / 未解決: CI、統合公開、GLB写実品質合格、2D→3D実描画、Git履歴内の過去データ。

## 2026-12-25 CI regression follow-up
- `d828179d`: remove retired CHAIR_001 file dependency from shared action test; DEV2 Action Test run 51779675505 succeeded.
- `1be8951c`: update object graph release-integrity assertions to current `revisionOfRetiredId` replacement contract; no quality gate relaxation.
- `2cf817a9`: include action-engine.test.mjs in Full Engine workflow trigger paths.
- `20952f7a`: record verified failure root causes and preservation of 22-object registry/empty 2D source in CHECKPOINT.
- REG04 run 51779679924 and REG07 run 51779675455 succeeded. Full Engine and integration still require terminal successful runs before claiming release.

## 2026-12-25 現行設計の再監査・引き継ぎ
- 原因: 詳細設計とCHECKPOINT冒頭に過去の38件/承認11件/配置11,059件/旧CIを現行のように読める記載が残っていた。
- 変更: DETAIL-DESIGN冒頭に現行スナップショットを新設。共通マスタ22件、承認0件、2D配置0件、道路/岩5回不合格・停止、川3回不合格・残2回、生成Run 51789148547 success、統合Run 51789455637 successを明示。履歴は削除せず旧数値を歴史的記録と明示。
- 対象: `docs/design/DETAIL-DESIGN.md` / SHA: `a91b1bed`。
- 品質関連: 道路最終拒否 `8e40cb20`、川3回目拒否 `2aced688`、上限資産を他候補から隔離 `2c7abdf9`、川水面改良 `82d06f40`。実画像審査は道路/川とも不合格。
- 未解決: 川の4回目構造改良、未審査候補の個別GLB品質、2D→3D実描画、最新変更の公開反映・Pixel 8a実測。承認・配置・公開を推測で完了扱いしない。

## 2026-12-26 water prototype geometry experiment
- `fc0f7696`: added 38 independent plunge droplets and 18 fractured cliff blocks to the isolated unapproved water render generator. No legacy candidate reset or approval.
- Cycles evidence run `51879605478` queued when checked. Await six near/mid/far images and GLB structure review before accepting or iterating.
