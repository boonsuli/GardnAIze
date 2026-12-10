# GDAI-VALID — ResNet-18 V3 Run02

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB) ![FastAPI](https://img.shields.io/badge/API-FastAPI-009688) ![ResNet-18 V3 Run02](https://img.shields.io/badge/Model-ResNet--18%20V3%20Run02-EE4C2C) ![Three classes](https://img.shields.io/badge/Classes-3-7952B3) ![Docker](https://img.shields.io/badge/Deployment-Docker-2496ED)

[Local development wiki](https://github.com/boonsuli/GardnAIze/wiki)

## Objective

GDAI-VALID is the FastAPI service that validates photographs submitted by GDAI-BACK. It classifies images into three categories:

- `garden`: usable garden photograph.
- `not_garden`: photograph that does not depict a garden.
- `unusable`: unusable photograph.

Semantic segmentation is a separate optional module (GDAI-SEGMT), outside the current validation scope.

## Model and training

- Architecture: ResNet-18; model version: v3; training run: run02.
- Service version: 0.2.0; decision threshold: 0.70; maximum image size: 5 MiB.
- Transfer learning with ImageNet pretrained weights.
- Phase 1: classification head training.
- Phase 2: layer4 and classification head fine-tuning.
- Weighted cross-entropy loss, AdamW optimizer, 24 epochs.
- Run01 artifacts are retained for historical comparison; Run02 is the default deployed checkpoint.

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

### Artifacts

- `models/weights/garden_resnet18_v3_run02.pth`
- `models/metadata/garden_resnet18_v3_run02.json`
- `datasets/validation/resnet18/v3/training_manifest_run02.csv`
- [Training and evaluation notebooks](../notebooks/validation/README.md)


Dataset images are not distributed with the release; manifests preserve traceability.

## FastAPI service

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/api/v1/validation/photo` | Photo classification |
| GET | `/api/v1/health` | Service health and model readiness |
| GET | `/api/v1/model/info` | Loaded model metadata |
| GET | `/docs` | Swagger UI |
| GET | `/redoc` | ReDoc |
| GET | `/openapi.json` | OpenAPI JSON contract |

Swagger UI and ReDoc are generated from the same OpenAPI contract.

### Local startup

From the repository root:

```bash
source .venv/bin/activate
cd validation
VALID_MODEL_PATH="../models/weights/garden_resnet18_v3_run02.pth" \
VALID_METADATA_PATH="../models/metadata/garden_resnet18_v3_run02.json" \
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Ensure port 8001 is free before starting the standalone service.

### Health checks

```bash
curl -f http://127.0.0.1:8001/api/v1/health
curl -f http://127.0.0.1:8001/api/v1/model/info
curl -f http://127.0.0.1:8001/openapi.json
```

Expected readiness: `model_ready: true`, `ready: true`, architecture `resnet18`. An unavailable model must report `model_ready: false` and inference requests must return HTTP 503.

Manual Swagger checks were performed with one photograph from each class; these are functional checks, not independent statistical evaluation.

## Docker deployment

The Docker image embeds the Run02 checkpoint and metadata. No external model bind mount is required. The model checksum is verified during image construction.

From the repository root:

```bash
docker compose build gdai-valid
docker compose -f compose.yaml -f compose.local.yaml up -d --wait gdai-valid
```

The default model paths are `/models/weights/garden_resnet18_v3_run02.pth` and `/models/metadata/garden_resnet18_v3_run02.json`, configured through `VALID_MODEL_PATH` and `VALID_METADATA_PATH`.

## Release verification and CI

Historical release verification recorded 17 passing automated unit tests, Docker model-readiness checks, automatic container restart, and a successful full Windows PC restart on 2026-12-04 without external model bind mounts. Run02 loaded successfully after reboot.

GitHub Actions runs validation unit tests and checks model readiness before and after a container restart. These historical runtime checks are separate from the independent test metrics above.

## Scope and future work

The offline Run02 evaluation is complete for the two supported test classes. Independent evaluation of unusable photographs requires new held-out examples. Segmentation remains optional and outside the current validation scope.
