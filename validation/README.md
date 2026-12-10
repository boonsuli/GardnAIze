# GDAI-VALID — ResNet-18 V3 Run02

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB) ![FastAPI](https://img.shields.io/badge/API-FastAPI-009688) ![ResNet-18 V3 Run02](https://img.shields.io/badge/Model-ResNet--18%20V3%20Run02-EE4C2C) ![Three classes](https://img.shields.io/badge/Classes-3-7952B3) ![Docker](https://img.shields.io/badge/Deployment-Docker-2496ED)

[Wiki de démarrage local](https://github.com/boonsuli/GardnAIze/wiki)

## Objectif

GDAI-VALID est le service FastAPI de validation des photographies transmises par GDAI-BACK. Il classe les images en trois catégories :

- `garden` : photographie de jardin exploitable ;
- `not_garden` : photographie ne représentant pas un jardin ;
- `unusable` : photographie inexploitable.

La segmentation des zones du jardin est confiée au module distinct **GDAI-SEGMT**.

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

## Service FastAPI

| Méthode | Endpoint | Fonction |
| --- | --- | --- |
| `POST` | `/api/v1/validation/photo` | Classification d'une photographie |
| `GET` | `/api/v1/health` | État du service et disponibilité du modèle |
| `GET` | `/api/v1/model/info` | Métadonnées du modèle chargé |
| `GET` | `/docs` | Swagger UI |
| `GET` | `/redoc` | ReDoc |
| `GET` | `/openapi.json` | Contrat OpenAPI JSON |

Swagger UI et ReDoc sont deux présentations du même contrat OpenAPI, générées automatiquement par FastAPI ; elles ne nécessitent pas de maintenance documentaire distincte.

### Démarrage local

Depuis la racine du dépôt :

```bash
source .venv/bin/activate
cd validation
VALID_MODEL_PATH="../models/weights/garden_resnet18_v3_run02.pth" \
VALID_METADATA_PATH="../models/metadata/garden_resnet18_v3_run02.json" \
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Le port `8001` permet de tester Run02 sans arrêter le conteneur existant exposé sur `8000`.

### Contrôles

```bash
curl -f http://127.0.0.1:8001/api/v1/health
curl -f http://127.0.0.1:8001/api/v1/model/info
curl -f http://127.0.0.1:8001/openapi.json
```

Attendu : `model_ready: true`, `ready: true`, `architecture: resnet18`.

Des essais manuels dans Swagger ont été effectués avec une photographie de chacune des trois catégories. Les prédictions et seuils de confiance exacts ne sont pas consignés ici ; ils restent à vérifier dans le compte rendu des essais.

## Intégration Docker

Le déploiement doit fournir les chemins configurés par `VALID_MODEL_PATH` et `VALID_METADATA_PATH`, par exemple via des montages en lecture seule :

```yaml
volumes:
  - ./models/weights:/models/weights:ro
  - ./models/metadata:/models/metadata:ro
environment:
  VALID_MODEL_PATH: /models/weights/garden_resnet18_v3_run02.pth
  VALID_METADATA_PATH: /models/metadata/garden_resnet18_v3_run02.json
```

Ces chemins supposent un fichier Compose situé à la racine du dépôt. Vérifier les chemins et le nom réel du service avant modification. Un modèle non chargé doit être signalé par l'état `model_ready: false` et les requêtes d'inférence doivent retourner `503`.

## Scope and future work

The offline Run02 evaluation is complete for the two supported test classes. Runtime health and integration checks remain separate from model evaluation. Segmentation is optional and outside the current validation scope.
