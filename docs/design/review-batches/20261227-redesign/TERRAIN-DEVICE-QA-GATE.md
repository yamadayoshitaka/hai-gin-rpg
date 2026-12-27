# DEV2 新設計候補の実地形・端末QAゲート（2026-12-27）

対象：`NATURE_OAK_THICKET_BRANCHING_V2`（低木4/5）、`FIELD_GUARDRAIL_HEWN_MODULAR_V2`（ガードレール3/5）。
根拠：`docs/design/review-batches/20261227-redesign/README.md`、`khronos-tangent-validation.json`。

## 現在確定していること
- 最新6 GLB（近・中・遠×2種）のKhronos検証：各エラー0、警告0。
- 低木・ガードレールは単体実画像審査で合格水準。ただし**正式承認0、2D配置0、ゲーム内3D反映0**。
- 氷 `NATURE_ICE_FRACTURED_SOLID_V2` は5/5最終不合格。旧履歴と原本を保護し再生成しない。
- 公開側Actions run 52079716917：publish成功（候補確認用公開でありゲーム配置承認ではない）。

## 残る必須ゲート（いずれか未確認なら正式承認しない）
1. **実地形**：低木の地面への接地・根元浮き・遠近LOD切替・連続配置、ガードレールの接続端・曲線・勾配・道路幅・当たり判定を、実GLBの複数視点画像で確認。テスト用シーンと正式2D正本は分離。
2. **Pixel 8a**：近中遠LOD、複数インスタンス、ロード、FPS/フレーム時間、メモリ・描画負荷を実機で測定し、測定条件・値・証跡を記録。CI上のデスクトップ試験だけで実機合格としない。
3. **権利・参照整合**：素材の商用ライセンス、オブジェクトマスタ参照、GLB SHA256、品質審査履歴を再照合。
4. **承認**：全ゲートの証跡と明示的承認が揃って初めて、`dev2-object-approval.yml` の既存手順に沿って承認。
5. **配置・反映**：承認後、唯一の正本である2Dマップで配置・保存。最適化、統合、3D描画、公開の順で検証。未承認IDを直接3D配置しない。

## 実行記録
- 2026-12-27：GitHubの既存審査記録と `dev2-object-approval.yml`、`dev2-map-smoke.yml` を確認。実地形画像とPixel 8a実測値は今回未取得。品質ゲートを緩和せず、正式承認・配置は実施しない。
- 次回：実地形レビュー用の独立テストシーンと端末計測証跡を作成・確認する。CI成功を品質合格と混同しない。

## 2026-12-27 QA実装監査（Run 52080673718 実行中時点）
- `render_candidate_terrain_qa.py` のコード監査：GLBの最小頂点Zをゼロへ移動するため、元配置での浮き・埋没は評価できない。地面は50m平面のみで、実起伏・道路曲線・勾配・継手・当たり判定は評価対象外。
- 2候補×3LOD×3視点のPNGと `report.json` を出力する構成。`review=PENDING_MANUAL_TERRAIN_REVIEW`、`formalApproval=false`、`placementAllowed=false` は維持。レンダリングの正常終了は正式承認ではない。
- Run `52080673718` は照会時 `terrain-qa` のレンダリングステップが `in_progress`、Artifact 0件。ジョブログ取得はGitHub側BlobNotFound (404) で不可。成功・画像合格は未確認。
- 次工程：Run完了後にPNG 18枚とJSONの整合を目視・機械確認。元座標を変えない接地試験、複数個体配置、実勾配・曲線・接続・衝突試験を別QAとして実装し、Pixel 8a実機計測を取得する。全証跡と明示承認が揃うまで未承認を維持する。

## 2026-12-27 Run完了・18枚実画像目視
- Run `52080673718` は `success`。Artifact `17964860288`（約11.6 MB、SHA256 `76221365846b9cb831e74ed3b4ab7840096c0533a2c5facc909a94c22f04b149`）を取得・展開。PNG18枚と `report.json` 1件を確認。
- 目視：ガードレール近中遠×正面/側面/上面は単体形状を確認。低木近中遠×3視点は葉と枝の形状を確認。ただし全体が小さく、平坦な地面と単一個体のため実地形接地・連続配置・道路勾配・曲線・接続・衝突は判定不可。低木の遠景シルエットと葉の見え方も実際のゲーム視距離での確認が必要。
- `report.json` の6LODはすべて `PENDING_MANUAL_TERRAIN_REVIEW`、`approved=false`、`devicePerformanceVerified=false`。全体も `formalApproval=false`、`placementAllowed=false`。これは形式・単体視点のQA成功であり、**実地形/端末QAゲートは未合格（証拠不足）**。正式承認0、配置0を維持。

## 2026-12-27 並列・非破壊の数値地形QA追加
- `nature/audit_candidate_terrain_geometry.py` (`01bd8954`)：2候補×近中遠6GLBの原本座標、境界、三角形数、起伏・傾斜を持つ合成高さ関数の6地点における未補正接地差をJSON出力。元GLBやマスタ、2D正本を変更しない。
- `.github/workflows/dev2-candidate-terrain-qa.yml` (`e225199b`) に独立 `terrain-geometry-qa` jobを追加し、従来の18画像レンダリングjobと並列化。Artifactsは分離、両方未承認。
- これは**数値診断のみ**であり、実2D地形での接地・道路曲線/継手・当たり判定・Pixel 8a性能の合格を意味しない。新workflowのRun成功とArtifact内容は未確認。回帰回数は変更しない。
