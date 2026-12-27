# 2026-12-27 独立新設計審査

ユーザー明示許可の別ID、最大5回。旧原本・回数保持。**目視合格水準2、正式承認0、配置0。** 氷のみ5/5で最終不合格、新規生成停止。

|対象|回数|判定|実画像|
|---|---:|---|---|
|氷|1/5|不合格・再設計|[実GLBコンタクト画像](ice-attempt1-contact.jpg)|
|氷|2/5|不合格・再設計|[実GLBコンタクト画像](ice-attempt2-contact.jpg)|
|氷|3/5|不合格・再設計|[実GLBコンタクト画像](ice-attempt3-contact.jpg)|
|氷|4/5|不合格・再設計|[実GLBコンタクト画像](ice-attempt4-contact.jpg)|
|氷|5/5|最終不合格|[実GLBコンタクト画像](ice-attempt5-contact.jpg)|
|低木|1/5|不合格・再設計|[実GLBコンタクト画像](vegetation-attempt1-contact.jpg)|
|低木|2/5|不合格・再設計|[実GLBコンタクト画像](vegetation-attempt2-contact.jpg)|
|低木|3/5|個別目視合格水準（正式未承認）|[実GLBコンタクト画像](vegetation-attempt3-contact.jpg)|
|ガードレール|1/5|不合格・再設計|[実GLBコンタクト画像](guardrail-attempt1-contact.jpg)|
|ガードレール|2/5|個別目視合格水準（正式未承認）|[実GLBコンタクト画像](guardrail-attempt2-contact.jpg)|

[全30 GLB/95画像、ハッシュ・数値・回帰判定](review-audit.json)、[低木投影面積](silhouette-project-threshold.json)、[樹冠占有率](occupancy.json)。実GLBと画像のうち不合格／未登録データはプロジェクトLibraryチェックポイント（SILVER_REIGN_DEV2_20261227_REDESIGN_REVIEW_CHECKPOINT.zip、45,799,277 bytes、SHA256 89ddad4bb53052bfcf79b005e2de84997e0fef01a680cbf4c93c2381d5437fe8）。候補登録2 IDのモデル・近中遠正面は開発リポに保存。候補は閲覧だけ可能、ゲーム配置・正式承認・公開不可。生成器は今回実行した新造形系列の記録、再実行は事前台帳確認必須。旧オブジェクトを上書きしない。

## 接線修正追加審査（正式承認なし）
- [低木 第4回 実画像](vegetation-attempt4-tangent-contact.jpg)、[ガードレール 第3回 実画像](guardrail-attempt3-tangent-contact.jpg)。氷は5回最終不合格のため再生成せず。
- [Khronos修正前](khronos-validation.json)、[修正後6 GLB](khronos-tangent-validation.json)：全6エラー0・警告0、三角形数および全内蔵画像のバイト列一致。19枚再レンダリング/目視、[低木投影面積](vegetation-attempt4-silhouette.json) [樹冠占有率](vegetation-attempt4-occupancy.json) は前回同一。総計36 GLB/114実画像/12マスク。旧6 GLBのパスを変更せず、最新候補の参照先だけを変更。正式承認・配置・ゲーム公開0。
