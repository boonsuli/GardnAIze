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

| [07_resnet18_unusable_qualification_v3_run02](07_resnet18_unusable_qualification_v3_run02.ipynb) | Synthetic candidate qualification, split selection and exact hash audit. |
| [08_resnet18_complementary_evaluation_v3_run02](08_resnet18_complementary_evaluation_v3_run02.ipynb) | Frozen-checkpoint inference and historical versus extended metrics. |

## Evaluation workflow

```mermaid
flowchart TD
    A["Inventory and visual review"] --> B["Frozen 265-image manifest"]
    B --> C["Train: 190 images"]
    C --> D["Transfer learning and fine-tuning: 24 epochs"]
    D --> E["Frozen Run02 checkpoint"]
    B --> F["Historical validation and test"]
    G["Private photo contributions"] --> H["Synthetic degradation and qualification"]
    H --> I["18 validation / 19 test additions"]
    F --> J["Extended evaluation"]
    I --> J
    E --> J
    J --> K["Metrics and confusion matrices"]
```

## Recommended reading order

Inventory → visual review → Run02 training → Run02 evaluation. V2 and Run01 document earlier iterations. Read the actual saved metrics and class supports before making performance claims.

## Execution and safety

Restore local images, manifests and checkpoints; use the appropriate PyTorch environment and kernel. Historical notebooks may write annotations, manifests or checkpoints: run selectively, never bypass existing-output guards. Run02 training deliberately refuses to overwrite existing outputs. Evaluation is separate from training; do not tune on test results. Preserve original weights and data, and save notebook outputs for offline review. See the [parent index](../README.md).


Common validation comparison (37 images): V2 27/37 (72.97%), V3 Run01 32/37 (86.49%), V3 Run02 37/37 (100%).

## ResNet-18 V3 Run02 — historical evaluation

| Split | garden | not_garden | unusable | Total |
| --- | ---: | ---: | ---: | ---: |
| Train | 75 | 96 | 19 | 190 |
| Validation | 16 | 21 | 0 | 37 |
| Test | 17 | 21 | 0 | 38 |
| Total | 108 | 138 | 19 | 265 |

The frozen checkpoint was selected after transfer learning and fine-tuning (24 epochs). The independent test correctly classified 36/38 images: accuracy **94.74%**, balanced accuracy and macro F1 **0.946779** (two supported classes), weighted cross-entropy **0.216371**. Wilson 95% accuracy interval: 82.71–98.54%. Validation accuracy was 100% (37/37). All 265 image hashes were verified; no cross-split hash or group overlap was detected. In the original frozen manifest, synthetic images are training-only.

| Actual / predicted | garden | not_garden | unusable |
| --- | ---: | ---: | ---: |
| garden | 16 | 1 | 0 |
| not_garden | 1 | 20 | 0 |
| unusable | 0 | 0 | 0 |

The two errors concern a terrace-dominated residential garden and an apparent horticultural nursery. These suggest possible visual shortcuts, not proven causes. The test set is small and contains no unusable examples; independent three-class performance was not established by this historical test. Do not tune on this test set. Future work should collect new independent examples, particularly unusable images.

## Complementary three-class evaluation (13 December 2026)

The original 265-image training manifest and Run02 checkpoint remain unchanged. A separate local evaluation adds 18 validation and 19 test images generated from private garden photographs using Gaussian blur, motion blur, underexposure, overexposure and obstruction. No retraining or threshold tuning was performed.

| Split | garden | not_garden | unusable | Total |
| --- | ---: | ---: | ---: | ---: |
| Train (unchanged) | 75 | 96 | 19 | 190 |
| Extended validation | 16 | 21 | 18 | 55 |
| Extended test | 17 | 21 | 19 | 57 |
| Total | 108 | 138 | 56 | 302 |

| Evaluation | Correct / total | Accuracy | Macro F1 | Unusable recall |
| --- | ---: | ---: | ---: | ---: |
| Historical validation (2 classes) | 37/37 | 100% | 1.000000 | N/A |
| Extended validation (3 classes) | 55/55 | 100% | 1.000000 | 100% |
| Historical test (2 classes) | 36/38 | 94.74% | 0.946779 | N/A |
| Extended test (3 classes) | 55/57 | 96.49% | 0.964519 | 100% |

Extended test confusion matrix (argmax classification, not the service threshold decision):

| Actual / predicted | garden | not_garden | unusable |
| --- | ---: | ---: | ---: |
| garden | 16 | 1 | 0 |
| not_garden | 1 | 20 | 0 |
| unusable | 0 | 0 | 19 |

All 37 added images were correctly classified. The two historical errors remain unchanged. The higher aggregate accuracy reflects the changed evaluation composition, not an improved checkpoint. Exact SHA-256 checks, including historical parent hashes, found no overlap; perceptual and garden-level independence checks remain pending. Contributor permissions for redistribution remain unconfirmed; do not publish private images without authorization. These preliminary local results concern synthetic degradations, not representative real-world unusable photos. Do not tune on the test set.

See [service documentation](../../validation/README.md).
