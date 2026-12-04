# GDAI-VALID — ResNet-18 V3 Run02

## Release

- Model architecture: ResNet-18
- Model version: v3
- Training run: run02
- Service version: 0.2.0
- Decision threshold: 0.70
- Maximum image size: 5 MiB

## Model artifacts

- models/weights/garden_resnet18_v3_run02.pth
- models/metadata/garden_resnet18_v3_run02.json

Run01 artifacts are retained for historical comparison.
Run02 is the default deployed checkpoint.

## Training

- Transfer learning with ImageNet pretrained weights.
- Three output classes: garden, not_garden, unusable.
- Phase 1: classification head training.
- Phase 2: layer4 and classification head fine-tuning.
- Weighted cross-entropy loss.
- AdamW optimizer.
- 24 training epochs.
- 265 dataset samples.
- Training: 190 samples.
- Validation: 37 samples.
- Test: 38 samples.

Validation accuracy reached 100% on the 37 validation
samples. This result is exploratory and does not
establish generalization to unseen garden photographs.

The validation and test splits do not contain unusable
samples. Performance on that class remains to be
evaluated independently.

Dataset images are not distributed with this release.
The manifests preserve dataset traceability.

## Docker deployment

The Docker image embeds the Run02 checkpoint and its
metadata. No external model bind mount is required.

The model checksum is verified during image construction.

Build from the repository root:

    docker compose build gdai-valid

Start the local service:

    docker compose -f compose.yaml -f compose.local.yaml \
        up -d --wait gdai-valid

## API

- Swagger: http://localhost:8001/docs
- Health: http://localhost:8001/api/v1/health
- Model: http://localhost:8001/api/v1/model/info
- Validation: POST /api/v1/validation/photo

## Verification

- 17 automated unit tests passed locally.
- Docker healthcheck verifies model readiness.
- Automatic container restart verified.
- Full Windows PC restart verified on 2026-12-04.
- The same container restarted without model bind mounts.
- ResNet-18 V3 Run02 loaded successfully after reboot.

## Continuous integration

GitHub Actions runs the validation unit tests and checks
model readiness before and after a container restart.