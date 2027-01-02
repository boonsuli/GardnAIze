<div align="center">
  <img src="gdai-front/public/logo-gardnaize.svg" alt="GardnAIze" width="460" />
  <p><strong>Imagine. Design. Grow.</strong></p>
  <p>AI-assisted garden analysis and personalized plant recommendations</p>
  <p>
  <img alt="Deep Learning: ResNet-18" src="https://img.shields.io/badge/Deep%20Learning-ResNet--18-EE4C2C" />
  <img alt="Segmentation: DeepLabV3 candidate" src="https://img.shields.io/badge/Segmentation-DeepLabV3%20candidate-7952B3" />
  <img alt="Machine Learning: KNN" src="https://img.shields.io/badge/Machine%20Learning-KNN-3776AB" />
  <img alt="Clustering: K-Means" src="https://img.shields.io/badge/Clustering-K--Means-3776AB" />
  <img alt="Recommendation: Random Forest target" src="https://img.shields.io/badge/Recommendation-Random%20Forest%20target-228B22" />
  <img alt="Gemini API key required for vision" src="https://img.shields.io/badge/Gemini%20API-Key%20Required-4285F4" />
  <img alt="Vision: Gemini 3.8 Flash" src="https://img.shields.io/badge/Vision-Gemini%203.8%20Flash-4285F4" />
  <img alt="Frontend: Angular 21" src="https://img.shields.io/badge/Frontend-Angular%2021-DD0031" />
  <img alt="Backend: Spring Boot 3.5.7" src="https://img.shields.io/badge/Backend-Spring%20Boot%203.5.7-6DB33F" />
  <img alt="Java: Amazon Corretto 25" src="https://img.shields.io/badge/Java-Amazon%20Corretto%2025-ED8B00" />
  <img alt="AI API: FastAPI" src="https://img.shields.io/badge/AI%20API-FastAPI-009688" />
  <img alt="Database: PostgreSQL 18" src="https://img.shields.io/badge/Database-PostgreSQL%2018-4169E1" />
  <img alt="Containers: Docker Compose" src="https://img.shields.io/badge/Containers-Docker%20Compose-2496ED" />
  </p>
  
</div>

**📖 [Wiki développeur : comprendre, configurer et démarrer GardnAIze en local](https://github.com/boonsuli/GardnAIze/wiki)** · [Déploiement détaillé](docs/deployment-local.md)

## Overview

GardnAIze is an AI-powered garden recommendation product designed for **individual gardeners (B2C)** and **garden retailers, nurseries and e-commerce platforms (B2B)**. Individuals can analyze their garden and discover suitable plants; merchants can eventually integrate personalized recommendations into their online shopping experience. The project is currently developed as part of the Alyra AI Development program.

**Demonstration objective:** an integrated end-to-end (E2E) MVP demonstration on **15 December 2026**, as a technical validation milestone toward a commercial product. This is not a product launch date or a claim that the entire AI pipeline is already operational.

## Product audiences and distribution

- **B2C — Individual gardeners:** garden-photo analysis, personalized plant selection, understandable recommendations and optional visual previews.
- **B2B — Garden retailers and plant e-commerce websites:** potential integration through GardnAIze APIs and UI components to guide customers toward suitable products and support purchasing decisions.
- **Retail catalog examples:** Truffaut, Leroy Merlin, botanic, Willemse and other garden merchants are possible data-source or distribution examples, **not confirmed partners or authorized commercial data providers**.

Research-stage collection or scraping does not automatically authorize commercial reuse of product descriptions, photos, prices or catalog databases. Commercial ingestion and retailer integration require verification of applicable rights, source terms, provenance and, where needed, permission or a licensing agreement.

## User experience

1. Upload or capture a garden photo and provide location and optional description.
2. Confirm the information and check whether the image is usable.
3. Answer garden-preference questions and provide the relevant consents.
4. Analyze garden characteristics and identify relevant planting zones.
5. Recommend compatible plants with clear explanations.
6. Optionally visualize recommended plants in the garden photo.

## Application modules

| Module | Responsibility |
| --- | --- |
| [GDAI-FRONT](gdai-front/) | Angular user interface, photo, confirmation, questionnaire and results |
| [GDAI-BACK](gdai-back/) | Spring Boot REST API, asynchronous orchestration, persistence and status tracking |
| [GDAI-VALID](validation/) | FastAPI photo validation with ResNet-18; segmentation is handled separately by optional GDAI-SEGMT |
| [GDAI-VISION](ai-service/README.md) | Gemini Vision photo analysis and structured garden observations supporting the GDAI-PLANT ML workflow (runtime activation configurable) |
| [GDAI-PLANT](gdai-plant/README.md) | Horticultural compatibility and Random Forest recommendation engine |
| GDAI-SEGMT | Optional semantic segmentation of garden zones |
| GDAI-GNERAT | Optional external image generation/editing after recommendations; never blocks E2E |
| [ML data](database/) | PostgreSQL horticultural catalog, provenance and training data |
| [Research](notebooks/) | KNN, K-Means and deep-learning experiments |

## AI and machine learning

| Method | Role | Integration note |
| --- | --- | --- |
| **ResNet-18** | Supervised deep learning to validate garden photos | V3 Run02 trained and evaluated: 94.74% historical test accuracy (38 images); 96.49% on a preliminary extended three-class test (57 images, including 19 synthetic unusable images); [evaluation details](notebooks/validation/README.md) |
| **Semantic segmentation** | Detect garden regions useful for planting recommendations | Local model under development; DeepLabV3 is a candidate, not a confirmed deployed model |
| **KNN** | Supervised image-classification experiments | Research notebooks |
| **K-Means** | Unsupervised image clustering | Research notebooks |
| **Random Forest** | Supervised garden-to-plant compatibility ranking | Target recommendation model; training and serving not claimed complete |
| **Gemini Vision** | External garden image interpretation (runtime activation configurable) | Subject to API configuration and consent |
| **Gemini Image** | Optional illustrative photo editing | GDAI-GNERAT, separate from recommendation delivery |

Segmentation outputs should become structured observations (such as zone type and estimated usable area) that can be combined with questionnaire responses and verified horticultural data. A photo alone cannot reliably determine soil properties.

## High-level architecture

```mermaid
flowchart TD
    F["GDAI-FRONT — Angular"] <-->|REST and status polling| B["GDAI-BACK — Spring Boot"]
    B <--> DB[("PostgreSQL application data")]
    B <-->|Photo validation| V["GDAI-VALID — ResNet-18"]
    B <-->|Garden observations| A["GDAI-VISION — Gemini"]
    B <-->|Plant recommendations| P["GDAI-PLANT — Random Forest and rules"]
    P --- ML[("Horticultural catalog / ML data")]
    B -.-> G["GDAI-GNERAT — optional"]
```

GDAI-FRONT communicates only with GDAI-BACK, not directly with private AI services. The backend coordinates asynchronous processing and exposes its progress to the frontend. Image processing and model training require explicit data permissions.

## Gemini API prerequisite

See the [GDAI-VISION module README](ai-service/README.md) for the analysis API, JSON observations, privacy limitations and downstream ML integration.

**A valid Google Gemini API key is required for the full garden-photo analysis workflow (GDAI-VISION).** Local services and health checks may start without one, but the real Gemini-powered end-to-end recommendation flow cannot operate normally. The key must have access to the selected model and sufficient quota; billing may be necessary.

Obtain a key from [Google AI Studio](https://aistudio.google.com/apikey), then configure the untracked `.env` file:

```dotenv
GEMINI_API_KEY=your_valid_gemini_api_key
GEMINI_MODEL=gemini-3.8-flash
VISION_ENABLED=true
```

**Important:** `gemini-3.8-flash` is the repository's current configured value, not a guarantee that Google serves that model ID. Check available model identifiers for your account and update `GEMINI_MODEL` as needed. The backend also has a separate `VISION_API_KEY` setting; consult the integration configuration if authentication fails. Never commit or share your actual key.

## Local development

```bash
cp .env.example .env
# Configure local credentials; never commit secrets.
docker compose -f compose.yaml -f compose.local.yaml up --build -d --wait
docker compose -f compose.yaml -f compose.local.yaml ps
```

- Web application: http://localhost:8080
- Backend Swagger UI: http://localhost:8081/swagger-ui.html
- Backend health: http://localhost:8081/actuator/health
- AI-service OpenAPI: http://localhost:8000/docs

See [local deployment](docs/deployment-local.md), [photo workflow](docs/GDAI_BACK_VISION_PLANT_ORCHESTRATION.md), and each module README for the actual API contracts and setup instructions. The Compose services and standalone VALID service are not necessarily identical deployments.

## Scope and responsible data use

The MVP focuses on European outdoor gardens. Recommendations depend on climate, exposure, soil, water requirements and user preferences. Botanical sources and photo datasets must be checked for provenance, licenses and reuse permissions. User consent for external vision processing is separate from consent to reuse photos for training.

GardnAIze is an evolving MVP intended to become a commercial B2C/B2B product, not yet a production-certified horticultural advisory service. Models, datasets and optional providers may be unavailable in a local installation.

### Future merchant Web connectors (B2B)

A future GardnAIze offering will provide **Web connectors** that merchants can embed in their own garden retail and plant e-commerce sites. After analyzing a customer's garden and preferences, GardnAIze could propose an **editable, pre-filled shopping basket** with compatible plants and relevant complementary gardening supplies (for example potting soil, mulch, fertilizer, planting tools and watering equipment), matched to the merchant's authorized product catalog and stock information where available. The merchant retains control of its checkout, payments, orders and fulfillment; GardnAIze does not process the sale. **These connectors, basket integrations and merchant catalog mappings are future product capabilities, not implemented for the 15 December 2026 E2E demonstration.**

### Future paid B2B API

In addition to ready-to-embed merchant Web connectors, GardnAIze plans to offer a **paid B2B API** for businesses that want to build their own customer experiences using garden analysis and plant recommendation capabilities. Potential commercial models include subscription, usage-based billing or a hybrid model; pricing, authentication, quotas, service-level commitments and packaging are not yet defined. The paid API is a **future commercial offering**, not an available paid service or a requirement for the 15 December 2026 E2E demonstration.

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
