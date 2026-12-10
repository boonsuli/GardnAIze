# GDAI-VALID — ResNet-18 validation notebooks

The model classifies input photographs into garden, not_garden and unusable. This directory preserves dataset preparation, training and evaluation history.

| Notebook | Purpose |
| --- | --- |
| [01_dataset_selection](01_dataset_selection.ipynb) | V2 human selection, licence and provenance review, exact deduplication and grouped stratified splits. |
| [02_resnet18_training](02_resnet18_training.ipynb) | V2 transfer learning: train classification head, then unfreeze layer4; validation-loss early stopping and final test. |
| [03_dataset_inventory_v3](03_dataset_inventory_v3.ipynb) | V3 image inventory, SHA-256 and perceptual duplicate detection, candidate manifests. |
| [04_dataset_visual_review_v3](04_dataset_visual_review_v3.ipynb) | V3 interactive annotation, rights and group review, dataset construction. |
| [05_resnet18_training_v3](05_resnet18_training_v3.ipynb) | Historical Run01 training, including some Run02 preparation cells; not a clean Run02 pipeline. |
| [06_resnet18_evaluation_v3](06_resnet18_evaluation_v3.ipynb) | Historical Run01 evaluation and reports; some cells modify annotations. |
| [05_resnet18_training_v3_run02](05_resnet18_training_v3_run02.ipynb) | Run02 transfer learning and fine-tuning on the frozen 265-image manifest, grouped splits, train-only synthetic images and augmentation, weighted cross-entropy. |
| [06_resnet18_evaluation_v3_run02](06_resnet18_evaluation_v3_run02.ipynb) | Run02 checkpoint and manifest integrity, saved learning curves, comparative validation and independent test without retraining. |

## Recommended reading order

Inventory → visual review → Run02 training → Run02 evaluation. V2 and Run01 document earlier iterations. Read the actual saved metrics and class supports before making performance claims.

## Execution and safety

Restore local images, manifests and checkpoints; use the appropriate PyTorch environment and kernel. Historical notebooks may write annotations, manifests or checkpoints: run selectively, never bypass existing-output guards. Run02 training deliberately refuses to overwrite existing outputs. Evaluation is separate from training; do not tune on test results. Preserve original weights and data, and save notebook outputs for offline review. See the [parent index](../README.md).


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
