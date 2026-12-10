# V3 final experiment results - 2026-12-10

All training arms completed; controlled comparison on 1109 validation images.
Mask AP50-95: V2 0.430878; teacher 0.494839; control 0.466128; distilled 0.459166. Distillation promotion gate failed; preserved unchanged. Control selected as lightweight research candidate, not production approved.
ONNX export mask AP50-95 0.464670; absolute difference 0.001458. Validation batch settings differed, so not a strict numerical-equivalence test.
Median T4 prediction latency in 50 repetitions of a single image: V2 27.65 ms, V3 PyTorch 15.43 ms, V3 ONNX 12.16 ms. These timings do not establish mobile or general workload performance.
Weights remain in Drive. Selected PyTorch hash matches the control completion marker; ONNX hash recorded.

Next: independent labeled wardrobe test, representative multi-image and device latency benchmark, class-specific error analysis, V4 data improvement. No further V3 training required.
