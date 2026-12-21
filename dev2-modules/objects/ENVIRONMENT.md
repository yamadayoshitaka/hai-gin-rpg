# DEV2 オブジェクト生成環境・障害対策

- 実行環境：GitHub Actions ubuntu-24.04、CPU、Blender 4.0.2（初回ログ実績）。
- 必須パッケージ：`blender python3-numpy`。aptで同時導入する。
- 事前検査：`blender -b --python-exit-code 1 --python-expr 'import numpy; print(numpy.__version__)'`。システムPythonではなくBlender内で検査する。
- 生成：`blender -b --python-exit-code 1 --python dev2-modules/objects/generate.py`。
- GLBヘッダ、ファイル長、質量正値を検査してから成果物を保存する。
- Draco圧縮はライブラリ未導入のため現状必須にしない。導入時は別途互換性検査する。
- 障害記録：Run 50726872049、GLB出力時に ModuleNotFoundError: No module named 'numpy'。修正SHA 9f49f4a8c0f57c6d4bc379d499200dea900d3b23。再実行成功は未確認。
- 新規バッチ・環境変更時は依存関係、バージョン、事前検査、障害原因、修正SHA、再検証結果を本書へ追記する。既知障害を繰り返さない。
- 生成はdev2-objects限定。統括バッチで検証後に一括統合・公開する。旧DEV等は変更しない。

## 再検証
- NumPy修正後 Run 50727333052 成功。
- 条件付き導入 SHA 57e4dd8c：Blender存在と内部NumPy importを確認し、不足時のみapt導入。Run 50728394812 成功。
- 統括 Run 50727939665 成功。Pages子バッチの公開結果は別途確認する。
