# GardnAIze — AI notebooks

This directory contains exploratory image experiments, database inspection and the GDAI-VALID ResNet-18 development history. The plant recommendation training pipeline is separate: [plant ingestion and ML](../ai-service/plant-ingestion/).

## Root notebooks

| Notebook | Purpose |
| --- | --- |
| [01_verify_ml_database](01_verify_ml_database.ipynb) | Inspect the independent PostgreSQL gardnaize_ml database after Flyway migrations. |
| [02_plant_images_dl](02_plant_images_dl.ipynb) | Exploratory supervised plant-image classification template; requires a licensed labelled corpus. |
| [03_garden_scenes_dl](03_garden_scenes_dl.ipynb) | Exploratory garden-scene classification template; not the deployed validation model. |
| [04_explore_garden_images](04_explore_garden_images.ipynb) | Inspect image classes, provenance and potential leakage. |
| [05_train_garden_classifier](05_train_garden_classifier.ipynb) | Historical ResNet-18 transfer-learning experiment, frozen backbone and trained classification head. |
| [06_evaluate_garden_classifier](06_evaluate_garden_classifier.ipynb) | Evaluate historical weights on a separate test corpus, classification report and confusion matrix. |
| [07_review_garden_images](07_review_garden_images.ipynb) | Interactive visual annotation review; exports decisions without moving original images. |

## GDAI-VALID — validation notebooks

See the [validation directory guide](validation/README.md) for the V2 and V3 sequence, including Run01 and Run02. The final Run02 evaluation includes an independent test of 38 images (94.74% accuracy; two supported classes). Saved outputs can be reviewed without execution. The validation task distinguishes garden, not_garden and unusable images. Historical notebooks are retained for traceability, not all are safe to rerun end-to-end.

## Execution

Use a Python 3.12 environment with the dependencies required by each notebook (PyTorch/torchvision for ResNet-18, pandas, NumPy, matplotlib, scikit-learn, Pillow and ipywidgets where needed; TensorFlow for the early templates). Select the correct kernel and restore local licensed images, manifests and weights. Follow each notebook's working-directory instructions. Do not bypass overwrite guards, reuse test images for training, or publish unlicensed images. Save outputs after execution if needed for review.

## Plant catalogue provenance

The [qualified horticultural profiles](../gdai-plant/data/enrichment/mvp-100/qualified-v1/profiles-provisional.json) contain 100 candidate plants and 1,700 trait records: 1,643 SUGGESTED and 57 UNKNOWN. Gemini supplied structured traits and reference URLs; Claude performed a separate plausibility review without independent browsing. Recorded URL occurrences: RHS 906, Promesse de Fleurs 561, AuJardin 258, Truffaut 12. Counts are references, not unique pages or verified evidence. No blanket commercial reuse licence or independent horticultural expert validation is established. Taxonomic identifiers and individually licensed photographs are separate from horticultural training traits. The [RF metadata](../gdai-plant/models/rf-fr-idf-v1/metadata.json) records RULE_DERIVED labels and PENDING horticultural validation.

