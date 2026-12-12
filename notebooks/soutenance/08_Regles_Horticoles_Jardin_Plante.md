# GardnAIze — Règles de labellisation jardin-plante

Support de soutenance — Bloc 3 Machine Learning — 15 décembre 2026.

## 1. Objectif

Construire une cible supervisée de compatibilité à partir de deux datasets : 50 scénarios synthétiques de jardins d'Île-de-France et 100 plantes candidates. Le produit cartésien donne 5 000 couples. Après qualification, 78 plantes et 3 900 couples sont éligibles à l'apprentissage. Le moteur déterministe V4 produit la cible `relevance_grade`, et non le Random Forest.

## 2. Les six règles horticoles

Les exemples ci-dessous sont pédagogiques, non des observations de terrain. Une règle satisfaite ne suffit pas à garantir la compatibilité globale.

| Règle | Comparaison jardin / plante | Exemple | Effet |
|---|---|---|---|
| HORT-001 — Exposition | sun_exposure / sun_exposure | Jardin ombragé, plante de plein soleil uniquement | Incompatible |
| HORT-002 — Rusticité | minimum_winter_temperature_c / hardiness_min_c | Jardin −5 °C, plante supportant −2 °C | Incompatible |
| HORT-002 — Marge | Même comparaison | Jardin −5 °C, plante supportant −6 °C | Conditionnelle |
| HORT-003 — Drainage | soil_drainage / soil_drainage | Sol mal drainé, plante exigeant un bon drainage | Incompatible |
| HORT-004 — Eau | water_availability / water_need | Eau faible, besoin élevé | Incompatible |
| HORT-005 — Texture | soil_texture / soil_type | Sol argileux, plante acceptant uniquement le sable | Conditionnelle |
| HORT-006 — Humidité saisonnière | soil_moisture_seasonality / soil_moisture_tolerance | Sol humide en hiver, plante exigeant un sol bien drainé | Conditionnelle |

Rusticité : si la température minimale du jardin est inférieure à la rusticité de la plante, incompatibilité. Sinon, si la différence est inférieure ou égale à 2 °C, condition. Au-delà, la règle est satisfaite.

Eau : LOW = 0, MEDIUM = 1, HIGH = 2. Différence = besoin de la plante − disponibilité du jardin.

| Disponibilité / besoin | Faible | Moyen | Élevé |
|---|---|---|---|
| Faible | Satisfait | Condition | Incompatible |
| Moyen | Satisfait | Satisfait | Condition |
| Élevé | Satisfait | Satisfait | Satisfait |

Une donnée indispensable absente entraîne un motif inconnu, pas une incompatibilité automatique.

## 3. Six règles complémentaires

| Règle | Fonctionnement |
|---|---|
| PAYS-001 | Espace restreint : hauteur disponible ≤ 100 cm OU largeur ≤ 80 cm. Un arbre est incompatible en V4. Pour arbuste, graminée ou vivace, une dimension minimale supérieure à l'espace entraîne une condition (exception arbuste en haie). |
| PAYS-003 | Contexte de plantation non accepté par la plante : condition. |
| PAYS-004 | Vivace, graminée ou couvre-sol dans un contexte de haie : condition. |
| ENTR-001 | Hauteur adulte maximale supérieure à la hauteur disponible : avertissement, sans effet direct sur la classe. |
| ENTR-002 | Envergure adulte maximale supérieure à la largeur disponible : avertissement, sans effet direct sur la classe. |
| PREF-001 | Si le feuillage persistant est souhaité et présent, préférence satisfaite. En V4, son absence ou son caractère inconnu ne bloque plus la compatibilité. |

## 4. Attribution de la cible

Ordre de priorité après traitement V4 :

1. Incompatibilité non résolue → 0.
2. Donnée indispensable inconnue → pas de classe.
3. Condition non résolue → 1.
4. Préférence satisfaite → 3.
5. Sinon → 2.

| Classe | Signification | Effectif éligible |
|---|---|---:|
| 0 | Incompatible | 1 675 |
| 1 | Conditionnelle | 1 342 |
| 2 | Compatible | 813 |
| 3 | Préférentielle | 70 |
| Total | | 3 900 |

La classe 3 est rare (1,79 %). Les quatre classes sont utilisées pour l'apprentissage ; seules les classes prédites 2 et 3 sont retenues pour les recommandations.

## 5. Compensation V4

Une condition peut être levée uniquement si une action est explicitement acceptée et évaluée comme réalisable : protection contre le gel marginal, arrosage complémentaire, amendement, amélioration du drainage, taille régulière d'un arbuste, paillage ou massif surélevé dans les cas prévus.

Les incompatibilités fortes d'exposition, de gel ou de manque d'eau ne sont pas levées. Le drainage est la seule exclusion explicitement prévue comme compensable. Le dataset final n'utilise aucun engagement non vérifié (NO_UNVERIFIED_COMMITMENTS).

La couleur et l'entretien peuvent faire l'objet d'une évaluation de préférence séparée mais ne modifient pas directement la classe V4.

## 6. Exemples de questions du jury

**Pourquoi un moteur de règles ?** Pour générer une cible supervisée explicite et reproductible en l'absence de labels horticoles indépendants.

**Une seule règle incompatible suffit-elle ?** Oui, si elle reste non résolue. Les autres critères favorables ne compensent pas automatiquement cette exclusion.

**Pourquoi le Random Forest ?** Pour apprendre à prédire les quatre classes à partir des caractéristiques des couples. Le moteur de règles sert de référence expérimentale pour l'apprentissage ; le modèle prédit ensuite sur de nouveaux profils.

**Le modèle est-il validé par des experts ?** Non. Les métriques mesurent l'accord avec les labels issus des règles, pas la réussite réelle des plantations. Les seuils et scénarios restent expérimentaux.

**Toutes les réponses du questionnaire sont-elles utilisées ?** Non. Il faut distinguer les champs du dataset, les variables encodées et les réponses effectivement transmises au modèle. Certaines préférences et contraintes seront intégrées dans une version ultérieure.

## 7. Parcours des sources

- [Configuration des 12 règles](../../gdai-plant/config/matching-rules-v3.json)
- [Règles horticoles](../../gdai-plant/matching/rules/horticultural.py)
- [Règles paysagères](../../gdai-plant/matching/rules/landscape.py)
- [Dimensions et entretien](../../gdai-plant/matching/rules/maintenance.py)
- [Préférences](../../gdai-plant/matching/rules/preferences.py)
- [Compensation V4](../../gdai-plant/matching/compensation_engine.py)
- [Construction des couples](../../gdai-plant/matching/label_candidate_pairs.py)
- [Rapport du dataset final](../../gdai-plant/data/matching/fr-idf-v1/matching-report.json)
- [Notebook 010 — Labellisation](../../ai-service/plant-ingestion/010_plant_matching_labelling.ipynb)
- [Notebook 011 — Random Forest](../../ai-service/plant-ingestion/011_random_forest_model_selection.ipynb)

La configuration historique porte le nom V3 ; le moteur de compensation V4 l'utilise pour produire le dataset final. Aucun appel API n'a été nécessaire à cette labellisation.
