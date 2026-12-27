# GardnAIze — Démonstration de soutenance

15 décembre 2026 — Bloc 3 (Random Forest) et Bloc 5 (ResNet-18)
https://us02web.zoom.us/j/89908692479

![Architecture et workflow de GardnAIze](./GardnAIze_Architecture.png)


## 1. Démarrage complet (depuis la racine du dépôt, sur main)

Si les notebooks exécutés sont sur la branche de soutenance, sauvegarder leurs modifications avant de changer de branche. Ne pas supprimer les volumes Docker.

```bash
docker compose -f compose.yaml -f compose.local.yaml -f compose.plant.yaml up --build -d --wait
```

Le jour de la soutenance, si les images ont déjà été construites et testées, utiliser la même commande sans `--build` pour éviter une reconstruction inutile.

```bash
docker compose -f compose.yaml -f compose.local.yaml -f compose.plant.yaml up -d --wait
docker compose -f compose.yaml -f compose.local.yaml -f compose.plant.yaml ps -a
```

Six services attendus : postgres, backend, frontend, ai-service, gdai-valid, gdai-plant. VISION utilise AI-SERVICE et Gemini ; le flux E2E nécessite son activation et une clé Gemini valide avec quota disponible. Ne jamais afficher la clé devant le jury.

## 2. Liens utiles

| Service | Lien |
|---|---|
| **Bloc 3 — GDAI-PLANT** | [Swagger Random Forest](http://localhost:8002/docs) |
| **Bloc 5 — GDAI-VALID** | [Swagger ResNet-18](http://localhost:8001/docs) |
| Backend | [Swagger Spring Boot](http://localhost:8081/swagger-ui/index.html) |
| AI-SERVICE / VISION | [Swagger AI](http://localhost:8000/docs) |
| Frontend | [GardnAIze](http://localhost:8080) |

Ports locaux par défaut ; Ctrl+clic dans VS Code pour ouvrir dans le navigateur.

## 3. Bloc 3 — Random Forest

### Vérification préalable

```bash
curl -fsS http://localhost:8002/health | python3 -m json.tool
curl -fsS http://localhost:8002/v1/models | python3 -m json.tool
```

Vérifier `loaded_models` supérieur à zéro et le modèle `rf-fr-idf-v1`.

### Exemple 1 — Jardin mi-ombragé en Île-de-France

Dans [Swagger PLANT](http://localhost:8002/docs), ouvrir `POST /v1/recommendations`, cliquer sur **Try it out**, effacer tout le corps existant, coller uniquement le JSON (sans les balises Markdown) et cliquer sur **Execute**.

```json
{
  "request_id": "soutenance-ml-01",
  "garden": {
    "continent": "EUROPE",
    "country": "FR",
    "region": "Île-de-France",
    "climate_zone": "TEMPERATE_TRANSITIONAL",
    "sun_exposure": "PARTIAL_SHADE",
    "soil_drainage": "GOOD",
    "water_availability": "MEDIUM",
    "minimum_winter_temperature_c": -10,
    "evergreen_preferred": true
  },
  "limit": 5
}
```

Équivalent terminal :

```bash
curl -fsS http://localhost:8002/v1/recommendations \
  -H 'Content-Type: application/json' \
  -d '{"request_id":"soutenance-ml-01","garden":{"continent":"EUROPE","country":"FR","region":"Île-de-France","climate_zone":"TEMPERATE_TRANSITIONAL","sun_exposure":"PARTIAL_SHADE","soil_drainage":"GOOD","water_availability":"MEDIUM","minimum_winter_temperature_c":-10,"evergreen_preferred":true},"limit":5}' \
  | python3 -m json.tool
```

### Exemple 2 — Jardin en plein soleil, peu d'eau

```json
{
  "request_id": "soutenance-ml-02",
  "garden": {
    "continent": "EUROPE",
    "country": "FR",
    "region": "Île-de-France",
    "climate_zone": "TEMPERATE_TRANSITIONAL",
    "sun_exposure": "FULL_SUN",
    "soil_drainage": "GOOD",
    "water_availability": "LOW",
    "minimum_winter_temperature_c": -10,
    "evergreen_preferred": false
  },
  "limit": 5
}
```

Comparer les recommandations, sans supposer qu'elles seront nécessairement différentes ou au nombre de cinq.

### Exemple 3 — Données environnementales manquantes

```json
{
  "request_id": "soutenance-ml-03",
  "garden": {
    "continent": "EUROPE",
    "country": "FR",
    "region": "Île-de-France",
    "climate_zone": "TEMPERATE_TRANSITIONAL"
  },
  "limit": 5
}
```

Attendu : `INSUFFICIENT_DATA`, liste vide, avertissement sur les données manquantes (si le modèle du périmètre est chargé).

### À expliquer au jury

- `status` : COMPLETED ou INSUFFICIENT_DATA.
- `model_version` : modèle utilisé.
- `recommendations` : jusqu'à cinq plantes ; nom scientifique, noms communs, score, raisons, méthode et métadonnées d'image si disponibles.
- Le score n'est pas une garantie de réussite horticole. Les labels sont issus de règles ; validation indépendante encore nécessaire.
- Le Swagger utilise le modèle déployé, pas le modèle réentraîné en mémoire dans le notebook.
- Temps d'entrainement et métriques : gdai-plant/models/rf-fr-idf-v1/metrics.json

## 4. Bloc 5 — ResNet-18

### Vérification préalable

```bash
curl -fsS http://localhost:8001/api/v1/health | python3 -m json.tool
curl -fsS http://localhost:8001/api/v1/model/info | python3 -m json.tool
```

Vérifier la disponibilité du modèle et sa version réelle avant de présenter les résultats.

### Trois exemples de classification

Préparer trois fichiers locaux avant la soutenance : une photo de jardin, une photo sans jardin, une photo inexploitable (par exemple très floue). Choisir des fichiers dont le résultat a été vérifié avant la démonstration.

Dans [Swagger VALID](http://localhost:8001/docs), ouvrir `POST /api/v1/validation/photo` → **Try it out** → sélectionner le fichier dans `photo`, renseigner `description` (facultatif) et `request_id` (facultatif, par exemple `soutenance-dl-01`) → **Execute**. Répéter pour chaque image.

Équivalent terminal (remplacer les chemins par les vrais fichiers) :

```bash
curl -fsS -F 'photo=@/chemin/vers/jardin.jpg' \
  http://localhost:8001/api/v1/validation/photo | python3 -m json.tool

curl -fsS -F 'photo=@/chemin/vers/non-jardin.jpg' \
  http://localhost:8001/api/v1/validation/photo | python3 -m json.tool

curl -fsS -F 'photo=@/chemin/vers/inexploitable.jpg' \
  http://localhost:8001/api/v1/validation/photo | python3 -m json.tool
```

| Image | Classe souhaitée |
|---|---|
| Jardin exploitable | garden |
| Non-jardin | not_garden |
| Photo inexploitable | unusable |

Les classes souhaitées ne sont pas des prédictions garanties. Montrer la réponse réelle, le score et la décision selon le contrat Swagger.

### À expliquer au jury

Prétraitement RGB et 224 × 224, ResNet-18, trois logits, softmax, décision. La démonstration est une inférence : pas de backward, pas de mise à jour des poids. Trois exemples fonctionnels ne constituent pas une évaluation statistique.
Temps d'entrainement et métriques : models/metadata/garden_resnet18_v3.json

## 5. GDAI-VISION — Gemini Vision

Swagger : [GDAI-VISION](http://localhost:8000/docs). Ouvrir `POST /analyze`.
images : jardin-soutenance1.png


terminal req :
python3 - <<'PY'
import base64
import json
from pathlib import Path

photo = Path("jardin-soutenance1.png")

payload = {
    "photoId": "soutenance-vision-01",
    "mimeType": "image/png",
    "imageBase64": base64.b64encode(
        photo.read_bytes()
    ).decode("ascii"),
    "requirements": {}
}

Path("vision-request.json").write_text(
    json.dumps(payload, indent=2),
    encoding="utf-8"
)
PY

lawn,    pathway, shrubs,   fence,   lowwall, stairs,   slope
pelouse, allée,   arbustes, clôture, muret,   escalier, pente

Cette API attend un JSON avec une photo encodée en Base64, et non un formulaire multipart. Utiliser une photo JPEG de démonstration autorisée pour l'envoi à Gemini.

```json
{
  "photoId": "soutenance-vision-01",
  "mimeType": "image/jpeg",
  "imageBase64": "REMPLACER_PAR_LE_BASE64_REEL",
  "requirements": {}
}
```

### Générer le JSON réel depuis WSL2

Placer `jardin.jpg` dans le répertoire courant ou adapter le chemin.

```bash
python3 - <<'PYCODE'
import base64
import json
from pathlib import Path
photo = Path("jardin.jpg")
payload = {
    "photoId": "soutenance-vision-01",
    "mimeType": "image/jpeg",
    "imageBase64": base64.b64encode(photo.read_bytes()).decode("ascii"),
    "requirements": {}
}
Path("vision-request.json").write_text(json.dumps(payload), encoding="utf-8")
PYCODE
```

Copier uniquement le contenu de `vision-request.json` dans Swagger, ou appeler directement :

```bash
curl -sS -X POST http://localhost:8000/analyze \
  -H 'Content-Type: application/json' \
  --data-binary @vision-request.json | python3 -m json.tool
```

### Réponse illustrative (les valeurs dépendent de la photo)

```json
{
  "schemaVersion": "1.0",
  "isGarden": true,
  "isAnalyzable": true,
  "climateCode": "UNKNOWN",
  "description": {
    "summary": "Private garden with lawn and shrubs",
    "spaceType": "PRIVATE_GARDEN",
    "surfaces": ["LAWN", "SOIL", "PAVING"],
    "visibleVegetation": ["TREE", "SHRUB", "GRASS"],
    "shadeLevel": "PARTIAL",
    "privacyExposure": "MODERATE",
    "plantableAreasDetected": true,
    "features": {
      "lawn": true, "terrace": true, "pathway": false,
      "trees": true, "shrubs": true, "fence": true,
      "lowWall": false, "stairs": false, "slope": false
    },
    "limitations": ["Exact soil type cannot be determined"]
  }
}
```

Gemini décrit les éléments visibles ; le climat reste UNKNOWN. Le questionnaire complète les informations non déductibles de la photo. Une clé GEMINI_API_KEY valide et un quota disponible sont nécessaires ; ne jamais afficher la clé. Un HTTP 503 peut signaler un problème de clé, de quota, de modèle ou de connexion. Le flag VISION_ENABLED concerne l'orchestration backend, pas l'appel direct à /analyze.

## 6. En cas de problème

```bash
docker compose -f compose.yaml -f compose.local.yaml -f compose.plant.yaml logs --tail 80 gdai-plant backend gdai-valid frontend ai-service
```

Si PLANT ne démarre pas, vérifier les montages locaux :

```bash
ls -lh gdai-plant/models/rf-fr-idf-v1/
ls -lh gdai-plant/data/metadata/v1/
ls -ld gdai-plant/data/metadata/v1/images
```

Ne pas lancer de `down -v`, de prune ou de réentraînement avant la soutenance.

## 7. Références et limites

- [Configuration PLANT](https://github.com/boonsuli/GardnAIze/blob/main/compose.plant.yaml)
- [Contrat API PLANT](https://github.com/boonsuli/GardnAIze/blob/main/gdai-plant/api/main.py)
- [Documentation VALID](https://github.com/boonsuli/GardnAIze/blob/main/validation/README.md)
- Les exemples PLANT respectent le contrat et le périmètre du modèle consultés sur GitHub ; les réponses locales n'ont pas été exécutées ni vérifiées ici. Les chemins des photos sont à remplacer. Tester les trois Swagger avant la soutenance.

- [Contrôleur VALID](https://github.com/boonsuli/GardnAIze/blob/main/validation/app/api/v1/validation_controller.py)
- [API VISION](https://github.com/boonsuli/GardnAIze/blob/main/ai-service/app/main.py)
- [Adaptateur Gemini](https://github.com/boonsuli/GardnAIze/blob/main/ai-service/app/garden_analysis.py)
- Routes vérifiées sur main ; appels locaux non exécutés.
