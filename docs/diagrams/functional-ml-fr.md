# GardnAIze — Schémas fonctionnels et Machine Learning

Documentation du parcours et du bloc 3. Les schémas distinguent le flux applicatif du pipeline de recherche inspecté ; les versions récentes du moteur restent à rapprocher des notebooks de soutenance.

## 01 — Architecture fonctionnelle

```mermaid
flowchart TD
 A[Photo et localisation] --> F[GDAI-FRONT Angular]
 F --> B[GDAI-BACK API REST]
 B --> V[GDAI-VALID ResNet-18]
 V --> D{Photo exploitable ?}
 D -->|Non| R[Refuser ou remplacer la photo]
 D -->|Oui| Q[Questionnaire et consentement]
 Q --> B2[GDAI-BACK orchestration asynchrone]
 B2 --> DB[(PostgreSQL données applicatives)]
 B2 --> W[GDAI-VISION Gemini]
 W --> J[Observations structurées du jardin]
 J --> P[GDAI-PLANT règles et Random Forest]
 Q --> P
 C[(Catalogue de plantes)] --> P
 P --> B3[GDAI-BACK enregistre les recommandations]
 B3 --> DB
 B3 -->|Interrogation du statut et résultats| O[GDAI-FRONT photo originale et top 5 plantes]
 B2 -. Optionnel .-> S[GDAI-SEGMT]
 O -. Optionnel .-> G[GDAI-GNERAT]
```

Les flèches représentent le flux logique des données, pas des appels directs entre le navigateur et les services IA. Le BACK orchestre les traitements et le FRONT interroge le statut. La PR #62 confirme le top 5 ; les images et justifications enrichies font l'objet de travaux complémentaires.

## 02 — Construction des datasets

```mermaid
flowchart TD
 A[Photos et sources jardins] --> B[Annotation et caractéristiques structurées]
 B --> C[Revue humaine et contrôle qualité]
 C --> D[(Échantillons jardins)]
 E[Sources botaniques et horticoles] --> F[Normalisation identité et caractéristiques]
 F --> G[Contrôle des sources et preuves]
 G --> H[(Catalogue plantes)]
 A -. Recherche .-> I[Classification KNN et clustering K-Means]
 I -. Aide à la revue .-> C
 D --> J[Dataset associations]
 H --> J
```

Gemini aide à structurer les données et Claude peut effectuer une contre-vérification selon la démarche rapportée du projet. Cela ne remplace pas une validation experte. KNN et K-Means sont des expérimentations de recherche, non des étapes obligatoires en production.

## 03 — Associations jardin-plante

```mermaid
flowchart LR
 G[(ml_garden_sample)] --> X[Paires candidates jardin × plante]
 P[(plant)] --> X
 X --> R[Moteur de règles]
 R --> L[Note dérivée des règles et motifs]
 L --> D[Paires diagnostiques JSON]
 E[Évaluation experte indépendante] --> A[(ml_garden_plant_assessment)]
 D -. Revue avant admission .-> A
 A --> T[Jointure variables et cible]
```

Une ligne représente une association entre un jardin et une plante. Le script build_pairs.py inspecté produit un JSON diagnostique sans écrire dans la table. Les labels issus des règles ne sont pas des labels experts.

## 04 — Moteur de règles

```mermaid
flowchart TD
 A[Caractéristiques jardin et plante] --> B{Rusticité incompatible connue ?}
 B -->|Oui| Z[Note 0]
 B -->|Non ou inconnue| C[Score initial 1]
 C --> D[Correspondance persistance et entretien faible]
 D --> E{Eau faible et besoin élevé ?}
 E -->|Oui| Z
 E -->|Non ou inconnu| F[Noter les dimensions inconnues ou non évaluées]
 F --> G[Plafonner la note à 2]
 G --> H[Note et commentaires]
 Z --> H
```

Ce schéma décrit précisément grade() dans build_pairs.py : rusticité et eau peuvent exclure ; persistance et entretien peuvent bonifier. Exposition, drainage et intimité ne sont pas évalués par ce script. Une donnée inconnue ne prouve pas la compatibilité.

## 05 — Entraînement Random Forest

```mermaid
flowchart TD
 A[(Associations jardin-plante revues)] --> B[Jointure caractéristiques jardin et plante]
 B --> C[Matrice X et cible de pertinence y]
 C --> D[Séparation par groupe jardin]
 D --> E[Jeu entraînement]
 D --> F[Jeu test indépendant]
 E --> G[Imputation valeurs manquantes]
 G --> H[Bootstrap et sous-ensembles aléatoires de variables]
 H --> I[Entraîner les arbres de décision]
 I --> J[Agréger les prédictions des arbres]
 J --> K[Évaluer sur jardins réservés]
 F --> K
 K --> L[Accuracy équilibrée et rapport de classification]
 J --> M[Exporter modèle joblib]
 L --> N[JSON des métriques]
```

Le script de référence train_rf.py exige des labels EXPERT, des jardins CURATED et des plantes VALIDATED. Il utilise 200 arbres, min_samples_leaf=2, des poids de classes équilibrés et une séparation 75/25 par jardin. Aucun gradient ni rétropropagation. Ce script n'est pas confirmé comme celui du modèle déployé rf-fr-idf-v1.

## Références

- [README](https://github.com/boonsuli/GardnAIze/blob/51fe9a38d52aa620c2fb0bcaa5e5a7e98c512aa9/README.md)
- [PR #62](https://github.com/boonsuli/GardnAIze/pull/62)
- [build_pairs.py](https://github.com/boonsuli/GardnAIze/blob/51fe9a38d52aa620c2fb0bcaa5e5a7e98c512aa9/gdai-plant/matching/build_pairs.py)
- [train_rf.py](https://github.com/boonsuli/GardnAIze/blob/51fe9a38d52aa620c2fb0bcaa5e5a7e98c512aa9/gdai-plant/training/train_rf.py)
