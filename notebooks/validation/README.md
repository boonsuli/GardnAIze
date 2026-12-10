# GDAI-VALID — validation notebooks

Historical experiments are retained for traceability. The final Run02 evaluation is the reference for the current model.

| Notebook | Purpose | Execution guidance |
| --- | --- | --- |
| [01_dataset_selection](01_dataset_selection.ipynb) | Initial dataset selection | Historical |
| [02_resnet18_training](02_resnet18_training.ipynb) | Initial training | Historical; do not retrain for the demo |
| [03_dataset_inventory_v3](03_dataset_inventory_v3.ipynb) | Dataset inventory and provenance | Historical |
| [04_dataset_visual_review_v3](04_dataset_visual_review_v3.ipynb) | Visual review and annotations | Historical; may modify data |
| [05_resnet18_training_v3](05_resnet18_training_v3.ipynb) | V3 Run01 training | Historical |
| [06_resnet18_evaluation_v3](06_resnet18_evaluation_v3.ipynb) | Run01 evaluation and annotation corrections | Do not Run All; correction cells may write data |
| [05_resnet18_training_v3_run02](05_resnet18_training_v3_run02.ipynb) | Final transfer learning and fine-tuning | Historical; no retraining needed |
| [06_resnet18_evaluation_v3_run02](06_resnet18_evaluation_v3_run02.ipynb) | Comparative validation and independent test | Reference; run with local images and weights if reproduction is needed |

Use the project Python environment with PyTorch, torchvision, pandas, scikit-learn, Pillow and matplotlib. Saved outputs can be reviewed without execution. The final evaluation does not retrain or change annotations.

Common validation comparison (37 images): V2 27/37 (72.97%), V3 Run01 32/37 (86.49%), V3 Run02 37/37 (100%).

## ResNet-18 V3 Run02 — final evaluation

| Split | garden | not_garden | unusable | Total |
| --- | ---: | ---: | ---: | ---: |
| Train | 75 | 96 | 19 | 190 |
| Validation | 16 | 21 | 0 | 37 |
| Test | 17 | 21 | 0 | 38 |
| Total | 108 | 138 | 19 | 265 |

The frozen checkpoint was selected after transfer learning and fine-tuning (24 epochs). The independent test correctly classified 36/38 images: accuracy **94.74%**, balanced accuracy and macro F1 **0.946779** (two supported classes), weighted cross-entropy **0.216371**. Wilson 95% accuracy interval: 82.71–98.54%. Validation accuracy was 100% (37/37). All 265 image hashes were verified; no cross-split hash or group overlap was detected. Synthetic images are training-only.

| Actual / predicted | garden | not_garden | unusable |
| --- | ---: | ---: | ---: |
| garden | 16 | 1 | 0 |
| not_garden | 1 | 20 | 0 |
| unusable | 0 | 0 | 0 |

The two errors concern a terrace-dominated residential garden and an apparent horticultural nursery. These suggest possible visual shortcuts, not proven causes. The test set is small and contains no unusable examples; independent three-class performance is not established. Do not tune on this test set. Future work should collect new independent examples, particularly unusable images.

See [service documentation](../../validation/README.md).
