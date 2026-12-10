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
| [06_resnet18_evaluation_v3_run02](06_resnet18_evaluation_v3_run02.ipynb) | Run02 checkpoint and manifest integrity, saved learning curves, comparative evaluation without retraining. |

## Recommended reading order

Inventory → visual review → Run02 training → Run02 evaluation. V2 and Run01 document earlier iterations. Read the actual saved metrics and class supports before making performance claims.

## Execution and safety

Restore local images, manifests and checkpoints; use the appropriate PyTorch environment and kernel. Historical notebooks may write annotations, manifests or checkpoints: run selectively, never bypass existing-output guards. Run02 training deliberately refuses to overwrite existing outputs. Evaluation is separate from training; do not tune on test results. Preserve original weights and data, and save notebook outputs for offline review. See the [parent index](../README.md).

