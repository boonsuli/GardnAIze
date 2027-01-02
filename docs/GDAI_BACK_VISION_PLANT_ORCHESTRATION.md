# GDAI-BACK — staged VALID, VISION and PLANT workflow

Current MVP reference (2026-12-09). The public API is owned by GDAI-BACK; FRONT never calls Gemini or Python services directly.

## Functional flow

1. Confirm a garden photo (maximum 5 MiB) and validate it with GDAI-VALID (ResNet-18).
2. Record explicit external-processing consent before Gemini dispatch; model-training consent is separate and optional.
3. Accept the staged photo request durably (HTTP 202); VALID and VISION run asynchronously.
4. Collect questionnaire answers while VISION is running; poll for the contextual question. The current controller exposes a single optional question.
5. Submit final answers; the worker dispatches GDAI-PLANT using the qualified garden context and questionnaire.
6. Persist ranked recommendations and expose them through BACK. The MVP targets five compatible plants; do not invent plants when insufficient candidates qualify. Segmentation and image generation are outside the critical path.

## Current staged REST endpoints

All paths below are relative to `/api/v1/gardens/{gardenId}`.

| Method | Path | Purpose |
| --- | --- | --- |
| POST | /photos/staged | Multipart file, optional description, consentKey and optional trainingConsent; 202 with Location and Retry-After |
| GET | /photo-requests/{requestId} | Poll durable request status |
| GET | /photo-requests/{requestId}/context-question | Read WAITING, READY, SKIPPED or UNAVAILABLE and optional question key |
| PUT | /photo-requests/{requestId}/answers | Submit JSON answers; 204 |
| GET | /photo-requests/{requestId}/recommendations | Read persisted results; no inference on GET |

The recommendation response includes requestId, status and recommendations; completed results also include recommendationCount, method and modelVersion.

## Persistence and reliability

Flyway V17 and V18 extend the original PR35 workflow. Request states include ACCEPTED, RUNNING, WAITING_ANSWERS, READY_FOR_PLANT, COMPLETED, FAILED, REJECTED and RECONCILIATION_REQUIRED. V18 adds PLANT_PROCESSING and COMPLETED to the photo workflow and stores recommendation JSON in public.garden_photo_recommendations. Preserve lease fencing and reconciliation; do not replay potentially billable calls blindly. A technical failure is not a garden rejection. Do not fabricate VISION observations or expose secrets in logs.

The original PR35 endpoint remains a legacy contract; see [historical baseline](PHOTO_WORKFLOW_PR35.md). For exact schemas use the current controllers, OpenAPI and Flyway migrations in [backend](../gdai-back/). See [GDAI-PLANT](../gdai-plant/README.md) for model and matching details. A valid Gemini API key with sufficient quota is required for the full workflow. This document describes the code structure, not a new execution of E2E tests.
