# CPU向けモデル調査（未導入・未承認）
- MobileSAM: 公式モデル説明にApache-2.0である旨がある。https://github.com/ChaoningZhang/MobileSAM/blob/master/app/README.md 。公式デモはCPUフォールバック可能 https://github.com/ChaoningZhang/MobileSAM/blob/master/app/app.py 。インスタンスマスク候補として試験する。SAMは部位名を自動付与する意味モデルではない。原画人物で性能・精度・配布する重みの版/SHA/ライセンス・依存条件を確認するまで未採用。
- MediaPipe Face Landmarker: https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker 。478点と52表情係数が候補。係数推定は52個の変形可能なメッシュの生成と同義ではない。原画の斜め/横/背面・顔拡大への精度とバンドル個別ライセンス確認が残る。
- MediaPipe Pose Landmarker: https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker 。人体ランドマーク、可視性、身体の骨格初期値に評価する。衣装の下の人体構造は推定。
- ONNX Runtime: https://github.com/microsoft/onnxruntime/blob/main/LICENSE (MIT)。CPU実行基盤候補。ランタイムの許諾と重みの許諾は別。
- VOICEVOX engine: https://github.com/VOICEVOX/voicevox_engine/blob/master/LICENSE 。LGPL v3/別契約のデュアルライセンス。声モデル固有の規約、配布形態、クレジット、音素時刻取得方法を確認後に採用。ゲーム内にエンジンを同梱する必要はなく生成時のみの外部実行を候補。今回音声合成・ライセンス承認なし。
