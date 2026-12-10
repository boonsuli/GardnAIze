# GardnAIze — local deployment modes

Docker Compose is the reference local MVP deployment. `compose.local.yaml` overrides local settings.

## Docker Compose

Prerequisites: Docker Compose v2.24.4+ (supports `!override`). From repository root:

```bash
cp .env.example .env
# Edit .env: DB_PASSWORD, valid GEMINI_API_KEY, VISION_ENABLED=true.
docker compose -f compose.yaml -f compose.local.yaml config --quiet
docker compose -f compose.yaml -f compose.local.yaml up --build -d --wait
docker compose -f compose.yaml -f compose.local.yaml ps
```

- Frontend: http://localhost:8080
- Spring Boot: http://localhost:8081/actuator/health
- FastAPI: http://localhost:8000/health
- GDAI-VALID: http://localhost:8001/health
- PostgreSQL: localhost:5432 (local-only, override with DB_PORT).

```bash
docker compose -f compose.yaml -f compose.local.yaml logs -f
docker compose -f compose.yaml -f compose.local.yaml down
```

PostgreSQL persists in a named volume. **Do not use `down -v` unless intentionally deleting all local data.** The Nginx container proxies `/api` to Spring Boot. `VISION_ENABLED` defaults to false; enable only after configuring Gemini and reviewing photo consent.

## Full recommendation prerequisites

Set `GEMINI_API_KEY` to a valid key with access to the configured `GEMINI_MODEL` and sufficient quota; set `VISION_ENABLED=true`. Obtain a key at https://aistudio.google.com/apikey. Never commit secrets. Check the actual model ID with the provider.

Compose includes GDAI-PLANT and defaults to the ResNet-18 V3 run02 checkpoint and metadata. See [VALID](../validation/README.md) and [PLANT](../gdai-plant/README.md) for model artifacts and service-specific setup. Use the [staged workflow](GDAI_BACK_VISION_PLANT_ORCHESTRATION.md) for API details.

For ML database ingestion, use the separate compose.ml.yaml profile and the instructions in [database](../database/README.md). Native debugging is module-specific; use module READMEs rather than the old incomplete three-process recipe. AWS deployment is not required for the local demo.

See the [official Wiki](https://github.com/boonsuli/GardnAIze/wiki) for project onboarding.

## External AI providers — API keys, billing and credits

For optimal GardnAIze development, configure API access and sufficient quota or paid billing for the external providers used by your workflow.

| Provider | API access | Billing |
| --- | --- | --- |
| Google Gemini | [Google AI Studio](https://aistudio.google.com/) · [API keys](https://aistudio.google.com/apikey) | [Google Cloud Billing](https://console.cloud.google.com/billing) · [API pricing](https://ai.google.dev/gemini-api/docs/pricing) |
| Anthropic Claude | [Developer Console](https://platform.claude.com/) · [API keys](https://console.anthropic.com/settings/keys) | [Billing and credits](https://console.anthropic.com/settings/billing) |

- Gemini: required for the full garden-photo analysis and recommendation workflow. Enable billing if free quota is insufficient.
- Claude: used by applicable dataset enrichment and review pipelines. Purchase API credits if running these pipelines; not required for normal inference with existing trained models and metadata.
- API billing is separate from consumer chatbot subscriptions. Costs depend on usage and model availability. Configure spending controls where available.

Set the following in your local `.env` (never commit actual keys):

```dotenv
GEMINI_API_KEY=your_gemini_api_key
VISION_ENABLED=true
ANTHROPIC_API_KEY=your_anthropic_api_key
```

Check the configured GEMINI_MODEL and CLAUDE_MODEL against the models available to your API accounts.
