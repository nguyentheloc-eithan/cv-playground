# Dataset Sources

| Dataset | Version / Date | URL | License / Terms | Used in | Notes |
| ------- | -------------- | --- | --------------- | ------- | ----- |
| Anti-UAV-RGBT, test split (visible) | 1st Anti-UAV challenge; HF copy CornBac0n/Anti-UAV-RGBT | https://github.com/ZhaoJ9014/Anti-UAV | Research use; check with the authors before commercial use | Evaluation only (`evaluation/testsets.py antiuav`) | 23 of 91 sequences, 514 frames |
| PanoUAV-AntiUAV-V1, hand-labelled anchor frames | 2026-12-10 | https://huggingface.co/datasets/kkk2026/PanoUAV-AntiUAV-V1 | Apache-2.0 | Evaluation only (`evaluation/testsets.py panouav`) | 20 sequences, 119 frames; tracker-labelled frames not used |
| COCO val2017 | 2017 | https://cocodataset.org | Annotations CC BY 4.0; images under Flickr terms of use | Evaluation only (choosing the iPhone app's everyday-object model) | 5,000 images, 80 classes; in `datasets/raw/coco2017/` |
