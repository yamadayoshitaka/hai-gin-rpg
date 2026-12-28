# DEV2 ChatGPT設計画像 → Blender → マップチップ登録

- 200区画の配置は変更せず、現行 `P1_*` マップチップID（66種類）を維持。
- `chatgpt-tile-designs.json` は現在の登録済み66種に対する初期寸法・メッシュ・材質パラメータ。寸法は暫定値で、ChatGPTが画像を実際に検討した測定結果ではない。
- ChatGPTで作った、商用利用可能な画像を `chatgpt-images/P1_XXX.png` として配置。画像がない場合は waiting_for_image として停止。画像生成APIの自動実行は未実装。
- GitHub Actions `DEV2 ChatGPT image to Blender map tiles` を手動実行すると、BlenderがUV/PBR画像付きの実GLBを出力し、再読み込み検査する。成果物はActions artifact。出力先を直接本番GLBにしない。
- 検査済みGLBを `temporary-glb/P1_XXX_CHATGPT_IMAGE_near.glb` にコミットし、`register-tile-candidates.py` をQAレポートとともに実行すると既存IDの参照先を切り替える。SHA256不一致、未登録ID、GLB欠損は全件拒否。
- 登録は仮承認のまま。写実品質の正式合格やPixel 8a実機動作は自動的に宣言しない。画像1枚のUV貼付けでは立体形状の完全復元、シームレス化、側面テクスチャ、LOD生成は保証されない。
- 旧DEV/STAGE/PROD/MAIN/OWは変更しない。既存GLBを消さず、実画像審査後に参照先を切り替える。
