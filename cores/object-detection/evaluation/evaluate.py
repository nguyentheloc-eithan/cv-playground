"""Score drone detectors on an evaluation set (evaluation/testsets.py) at IoU 0.5.

    # a model file through Ultralytics, at its input size
    python evaluation/evaluate.py datasets/processed/eval/panouav_anchors --model models/checkpoints/yolo26s-drone-1280.pt@1280
    # the running detection service (start it with conf_threshold 0.01 to get a full AP50)
    python evaluation/evaluate.py datasets/processed/eval/panouav_anchors --service http://127.0.0.1:8300

Only drone predictions count (classes named drone, uav or quad*). Reports AP50, then precision, recall, F1 and
false positives at confidence 0.25, 0.40 and the best-F1 threshold, and the median time per image.
"""
import argparse
import json
import time
import urllib.request
from pathlib import Path

import numpy as np

DRONE_WORDS = ("drone", "uav", "quad")


def iou(a, b) -> float:  # boxes are [x, y, w, h]
    iw = max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    ih = max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    inter = iw * ih
    return inter / (a[2] * a[3] + b[2] * b[3] - inter + 1e-9)


def score(labels: dict, preds: dict, thresholds=(0.25, 0.40)) -> dict:
    names = sorted(labels)
    n_gt = sum(len(labels[n]["boxes"]) for n in names)
    flat = []  # (confidence, true positive)
    for n in names:
        gts, used = labels[n]["boxes"], set()
        for conf, box in sorted(preds.get(n, []), key=lambda p: -p[0]):
            best, best_i = 0.0, -1
            for i, g in enumerate(gts):
                v = iou(box, g)
                if i not in used and v > best:
                    best, best_i = v, i
            if best >= 0.5:
                used.add(best_i)
            flat.append((conf, best >= 0.5))
    flat.sort(key=lambda f: -f[0])
    tps = np.cumsum([f[1] for f in flat])
    fps = np.cumsum([not f[1] for f in flat])
    recall = tps / max(n_gt, 1)
    precision = tps / np.maximum(tps + fps, 1)
    mrec = np.concatenate([[0], recall, [1]])
    mpre = np.flip(np.maximum.accumulate(np.flip(np.concatenate([[1], precision, [0]]))))
    result = {"ap50": float(np.sum((mrec[1:] - mrec[:-1]) * mpre[1:])), "drones": n_gt, "images": len(names)}

    def at(t):
        tp = sum(1 for c, ok in flat if c >= t and ok)
        fp = sum(1 for c, ok in flat if c >= t and not ok)
        p, r = tp / max(tp + fp, 1), tp / max(n_gt, 1)
        return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(2 * p * r / max(p + r, 1e-9), 3), "false_positives": fp}

    best = max((at(t)["f1"], round(float(t), 2)) for t in np.arange(0.05, 0.95, 0.05))
    for t in (*thresholds, best[1]):
        result[f"conf_{t:.2f}"] = at(t)
    return result


def run_model(spec: str, testset: Path, names: list[str], device: str):
    from ultralytics import YOLO

    weights, imgsz = spec.rsplit("@", 1) if "@" in spec else (spec, "640")
    model = YOLO(weights)
    drone_ids = {i for i, c in model.names.items() if c.lower().startswith(DRONE_WORDS)} or set(model.names)
    preds, ms = {}, []
    for n in names:
        r = model.predict(str(testset / "images" / n), imgsz=int(imgsz), conf=0.01, device=device, verbose=False)[0]
        ms.append(r.speed["preprocess"] + r.speed["inference"] + r.speed["postprocess"])
        preds[n] = [(float(c), [x1, y1, x2 - x1, y2 - y1])
                    for (x1, y1, x2, y2), c, k in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist(), r.boxes.cls.tolist())
                    if int(k) in drone_ids]
    return preds, ms


def run_service(url: str, testset: Path, names: list[str]):
    preds, ms = {}, []
    for i, n in enumerate(names):
        request = urllib.request.Request(f"{url}/v1/detect?frame_index={i}", data=(testset / "images" / n).read_bytes(),
                                         headers={"Content-Type": "image/jpeg"})
        start = time.perf_counter()
        with urllib.request.urlopen(request) as r:
            out = json.load(r)
        ms.append((time.perf_counter() - start) * 1000)
        preds[n] = [(d["confidence"], d["bbox"]) for d in out["detections"]
                    if d["class_name"].lower().startswith(DRONE_WORDS)]
    return preds, ms


def main() -> None:
    parser = argparse.ArgumentParser(description="Score drone detectors on an evaluation set.")
    parser.add_argument("testset", type=Path)
    parser.add_argument("--model", action="append", default=[], help="weights@imgsz, repeatable")
    parser.add_argument("--service", action="append", default=[], help="detection service URL, repeatable")
    parser.add_argument("--device", default="cpu", help="Ultralytics device: cpu, mps, 0, ...")
    parser.add_argument("--out", type=Path, help="write the results as JSON")
    args = parser.parse_args()

    labels = json.loads((args.testset / "labels.json").read_text())
    names = sorted(labels)
    results = {}
    runs = [(m, lambda m=m: run_model(m, args.testset, names, args.device)) for m in args.model]
    runs += [(s, lambda s=s: run_service(s, args.testset, names)) for s in args.service]
    for label, run in runs:
        preds, ms = run()
        res = score(labels, preds)
        res["median_ms"] = round(float(np.median(ms[3:] or ms)), 1)
        results[label] = res
        ops = " | ".join(f"{k[5:]}: P {v['precision']} R {v['recall']} F1 {v['f1']} FP {v['false_positives']}"
                         for k, v in res.items() if k.startswith("conf_"))
        print(f"{label}\n  AP50 {res['ap50']:.3f}  {res['median_ms']} ms  | {ops}", flush=True)
    if args.out:
        args.out.write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
