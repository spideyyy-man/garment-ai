# Training status - 2026-12-10

V1 mask AP50-95: 0.2657 (historical result). V2 baseline: 0.43087849. V3 teacher: 0.494839107. V3 distilled student: 0.46251 (epoch 8 training validation; rounded final validation 0.463).
Student completed 10 epochs on 55288 effective training images and 1109 validation images. Ultralytics 8.4.225, T4, batch 16, image size 640, seed 42.
Student checkpoint SHA256 verified against finished.json. Model weights and datasets remain in Drive; not committed because dataset and checkpoint redistribution rights have not been established.

Pending: ordinary fine-tune control (10 epochs, identical baseline and settings), comparative evaluation on the same validation split, promotion gate (distilled mask AP >= max(V2,control)+0.01, recall >= V2-0.02), per-class regression review, independent wardrobe test, conditional ONNX export and latency validation.
No production approval or proof of distillation-specific gains yet. Reports here are snapshots; the control comparison is not complete.
