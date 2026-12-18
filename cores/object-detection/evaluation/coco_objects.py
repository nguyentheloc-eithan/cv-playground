"""Score everyday-object detectors (the iPhone app's objects models) on COCO val2017, COCO's 80 classes.

    # once: images and labels into datasets/raw/coco2017/ (about 1 GB, not in Git)
    curl -O http://images.cocodataset.org/zips/val2017.zip && unzip -q val2017.zip -d datasets/raw/coco2017
    curl -O http://images.cocodataset.org/annotations/annotations_trainval2017.zip
    unzip -j annotations_trainval2017.zip annotations/instances_val2017.json -d datasets/raw/coco2017
    python evaluation/coco_objects.py datasets/raw/coco2017 results.json \
        models/exports/coreml/Everyday.mlpackage@640 models/exports/coreml/Wide.mlpackage@640

Objects365 models are scored by mapping their class names to COCO's (same name, or a finer class rolled into its
COCO parent). Reports mAP50 over the 80 classes (COCO's 101-point interpolation), and precision / recall over all
boxes at confidence 0.25, 0.40 and 0.50. Results are added to the JSON file, one entry per model.
"""
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from ultralytics import YOLO

PARENT = {  # Objects365 name -> COCO name, for classes Objects365 splits finer
    "wild bird": "bird", "pigeon": "bird", "parrot": "bird", "duck": "bird", "eagle": "bird", "goose": "bird",
    "swan": "bird", "chicken": "bird", "penguin": "bird",
    "soccer": "sports ball", "basketball": "sports ball", "baseball": "sports ball", "tennis ball": "sports ball",
    "volleyball": "sports ball", "golf ball": "sports ball", "american football": "sports ball",
    "suv": "car", "van": "car", "sports car": "car", "race car": "car",
    "pickup truck": "truck", "fire truck": "truck",
    "sailboat": "boat", "ship": "boat",
}


def iou_matrix(a, b):  # xyxy arrays
    ix1 = np.maximum(a[:, None, 0], b[None, :, 0]); iy1 = np.maximum(a[:, None, 1], b[None, :, 1])
    ix2 = np.minimum(a[:, None, 2], b[None, :, 2]); iy2 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(ix2 - ix1, 0, None) * np.clip(iy2 - iy1, 0, None)
    area = lambda x: (x[:, 2] - x[:, 0]) * (x[:, 3] - x[:, 1])
    return inter / (area(a)[:, None] + area(b)[None, :] - inter + 1e-9)


def main():
    coco_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
    ann = json.loads((coco_dir / "instances_val2017.json").read_text())
    cat_name = {c["id"]: c["name"] for c in ann["categories"]}
    coco_names = list(cat_name.values())
    gts = defaultdict(lambda: defaultdict(list))  # image -> class -> [(xyxy, crowd)]
    for a in ann["annotations"]:
        x, y, w, h = a["bbox"]
        gts[a["image_id"]][cat_name[a["category_id"]]].append(([x, y, x + w, y + h], a["iscrowd"]))
    images = sorted(ann["images"], key=lambda i: i["id"])
    results = json.loads(out.read_text()) if out.exists() else {}

    for spec in sys.argv[3:]:
        weights, imgsz = spec.rsplit("@", 1) if "@" in spec else (spec, "640")
        model = YOLO(weights, task="detect")
        to_coco = {}
        for k, v in model.names.items():
            name = PARENT.get(v.lower(), v.lower())
            if name in coco_names:
                to_coco[k] = name
        per_class = defaultdict(list)  # class -> [(conf, tp)]
        n_gt = defaultdict(int)
        ms = []
        for info in images:
            t = time.perf_counter()
            r = model.predict(str(coco_dir / "val2017" / info["file_name"]), imgsz=int(imgsz), conf=0.01, verbose=False)[0]
            ms.append((time.perf_counter() - t) * 1000)
            boxes = r.boxes.xyxy.cpu().numpy(); conf = r.boxes.conf.cpu().numpy(); cls = r.boxes.cls.cpu().numpy().astype(int)
            g_img = gts.get(info["id"], {})
            for name in coco_names:
                g = g_img.get(name, [])
                n_gt[name] += sum(1 for _, crowd in g if not crowd)
                keep = [i for i in range(len(cls)) if to_coco.get(cls[i]) == name]
                if not keep:
                    continue
                keep.sort(key=lambda i: -conf[i])
                p = boxes[keep]
                normal = np.array([b for b, crowd in g if not crowd]).reshape(-1, 4)
                crowd = np.array([b for b, c in g if c]).reshape(-1, 4)
                ious = iou_matrix(p, normal) if len(normal) else np.zeros((len(p), 0))
                crowd_iou = iou_matrix(p, crowd) if len(crowd) else np.zeros((len(p), 0))
                used = set()
                for row, i in enumerate(keep):
                    best, best_j = 0.5, -1
                    for j in range(ious.shape[1]):
                        if j not in used and ious[row, j] >= best:
                            best, best_j = ious[row, j], j
                    if best_j >= 0:
                        used.add(best_j)
                        per_class[name].append((float(conf[i]), True))
                    elif crowd_iou.shape[1] and crowd_iou[row].max() >= 0.5:
                        continue  # on a crowd region: neither right nor wrong, as in COCO's own scoring
                    else:
                        per_class[name].append((float(conf[i]), False))

        aps = []
        for name in coco_names:
            if n_gt[name] == 0:
                continue
            f = sorted(per_class[name], key=lambda x: -x[0])
            tp = np.cumsum([x[1] for x in f]); fp = np.cumsum([not x[1] for x in f])
            rec = tp / n_gt[name] if len(f) else np.array([]); pre = tp / np.maximum(tp + fp, 1) if len(f) else np.array([])
            envelope = np.flip(np.maximum.accumulate(np.flip(pre)))
            # 101-point interpolation, as COCO does
            idx = np.searchsorted(rec, np.linspace(0, 1, 101), side="left")
            aps.append(float(np.mean([envelope[i] if i < len(rec) else 0.0 for i in idx])))
        res = {"map50": round(float(np.mean(aps)), 3), "classes_scored": len(aps), "median_ms_mac": round(float(np.median(ms[5:])), 1)}
        total_gt = sum(n_gt.values())
        for t in (0.25, 0.40, 0.50):
            tp = sum(1 for v in per_class.values() for c, ok in v if c >= t and ok)
            fp = sum(1 for v in per_class.values() for c, ok in v if c >= t and not ok)
            res[f"conf_{t:.2f}"] = {"precision": round(tp / max(tp + fp, 1), 3), "recall": round(tp / total_gt, 3), "false_positives": fp}
        results[spec] = res
        print(spec, json.dumps(res), flush=True)
        out.write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
