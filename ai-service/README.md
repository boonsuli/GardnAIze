# GDAI-VISION — Garden photo analysis

[GardnAIze home](../README.md) · [GDAI-PLANT](../gdai-plant/README.md)

GDAI-VISION is the external visual analysis module of GardnAIze, implemented in Python/FastAPI and deployed in the `ai-service` Docker container. It sends a garden photograph and a structured prompt to Google Gemini Vision to identify visible garden characteristics and returns a versioned JSON observation document.

Its purpose is to support the downstream machine-learning recommendation workflow, not to recommend plants itself.

## Workflow

```mermaid
flowchart TD
    A[GDAI-FRONT: photo and consent] --> B[GDAI-BACK: asynchronous orchestration]
    B --> C[GDAI-VALID: ResNet-18 validation]
    C -->|Accepted photo| D[GDAI-VISION: ai-service]
    D -->|Photo and prompt| E[Gemini generateContent]
    E -->|Structured JSON| D
    D -->|Validated observations| B
    B --> F[Persist analysis and select contextual question]
    F --> G[User questionnaire answers]
    G --> H[GDAI-PLANT: Random Forest recommendation]
    H --> B
```

The backend controls the sequence and persists the analysis. Visual evidence can drive contextual questions, for example about privacy screening when a fence is detected. The current PLANT worker maps submitted questionnaire answers into the recommendation profile; it requires completed VISION analysis but does not directly pass the entire VISION JSON to the Random Forest. GDAI-PLANT owns horticultural matching and ranking.

## Implementation and API

| File | Responsibility |
| --- | --- |
| [app/main.py](app/main.py) | FastAPI endpoint and HTTP error handling |
| [app/garden_analysis.py](app/garden_analysis.py) | Prompt, image validation, Gemini HTTPS request and JSON checks |
| [PhotoWorkflowWorker.java](../gdai-back/src/main/java/com/gardnaize/backend/service/PhotoWorkflowWorker.java) | Asynchronous backend orchestration |
| [PlantRecommendationWorker.java](../gdai-back/src/main/java/com/gardnaize/backend/service/PlantRecommendationWorker.java) | Downstream recommendation orchestration |

GDAI-BACK calls `POST /analyze` with `photoId`, `mimeType` and `imageBase64`. The adapter accepts JPEG, PNG and WebP up to 10 MiB decoded (the frontend has its own upload limit). It calls Gemini's REST `generateContent` endpoint with inline image data and the system prompt, requests JSON with temperature 0, and checks the response before returning it.

## Example observation JSON

Illustrative response, not an actual inference result:

```json
{
    "schemaVersion": "1.0",
    "isGarden": true,
    "isAnalyzable": true,
    "climateCode": "UNKNOWN",
    "description": {
        "summary": "Garden with lawn, shrubs and a fence.",
        "spaceType": "PRIVATE_GARDEN",
        "surfaces": ["LAWN", "SOIL"],
        "visibleVegetation": ["SHRUB", "GRASS"],
        "shadeLevel": "PARTIAL",
        "privacyExposure": "MODERATE",
        "plantableAreasDetected": true,
        "features": {
            "lawn": true,
            "terrace": false,
            "pathway": false,
            "trees": false,
            "shrubs": true,
            "fence": true,
            "lowWall": false,
            "stairs": false,
            "slope": false
        },
        "limitations": ["Exact soil type and sun hours cannot be determined."]
    }
}
```

A photograph cannot reliably establish climate, exact soil type, dimensions or daily sunlight duration. Climate is explicitly set to UNKNOWN by the adapter. Observations are not verified horticultural facts; questionnaire responses and the plant catalog supply additional information.

## Configuration and privacy

Configure local, untracked environment files:

```dotenv
VISION_ENABLED=true
VISION_BASE_URL=http://ai-service:8000
GEMINI_API_KEY=your_valid_api_key
GEMINI_MODEL=your_available_gemini_model_id
```

A valid key, supported model and sufficient quota are required. The model is runtime-configurable. Never commit credentials. External processing consent is separate from training-data consent. The adapter sends inline image data rather than using the Files API; it does not set a store:false parameter or establish a provider zero-retention guarantee. Verify provider settings and applicable terms separately.

Invalid input returns HTTP 422; provider or response-contract failures return HTTP 503. The adapter uses a 25-second URL request timeout and avoids exposing provider error bodies.

## Other AI-service functionality

The legacy `POST /recommendations` demo-rule endpoint is not a trained Random Forest prediction. GDAI-VALID, GDAI-PLANT, optional segmentation and research notebooks are separate responsibilities; see the [project overview](../README.md).

## Local development

```bash
cd ai-service
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q tests
uvicorn app.main:app --reload
```

OpenAPI: http://localhost:8000/docs. Health: http://localhost:8000/health (service availability, not proof of Gemini connectivity).

See [local deployment](../docs/deployment-local.md) and [workflow orchestration](../docs/GDAI_BACK_VISION_PLANT_ORCHESTRATION.md).
