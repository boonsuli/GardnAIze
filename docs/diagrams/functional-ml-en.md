# GardnAIze — Functional and machine learning diagrams

Application flow and ML documentation. The inspected research baseline is distinguished from the deployed workflow; the latest model training notebooks still require reconciliation.

## 01 — Functional architecture

```mermaid
flowchart TD
 A[Photo and location] --> F[GDAI-FRONT Angular]
 F --> B[GDAI-BACK REST API]
 B --> V[GDAI-VALID ResNet-18]
 V --> D{Usable garden photo?}
 D -->|No| R[Reject or replace photo]
 D -->|Yes| Q[Questionnaire and consent]
 Q --> B2[GDAI-BACK async orchestration]
 B2 --> DB[(PostgreSQL application data)]
 B2 --> W[GDAI-VISION Gemini]
 W --> J[Structured garden observations]
 J --> P[GDAI-PLANT rules and Random Forest]
 Q --> P
 C[(Plant catalog)] --> P
 P --> B3[GDAI-BACK persist recommendations]
 B3 --> DB
 B3 -->|Status polling and results| O[GDAI-FRONT original photo and top 5 plants]
 B2 -. Optional .-> S[GDAI-SEGMT]
 O -. Optional .-> G[GDAI-GNERAT]
```

Logical data flow: all frontend calls pass through BACK. Optional modules are outside the critical path. PR #62 confirms the top-five display; enriched explanations and images are follow-up work.

## 02 — Dataset construction

```mermaid
flowchart TD
 A[Garden images and sources] --> B[Annotation and structured garden traits]
 B --> C[Human review and quality checks]
 C --> D[(Garden samples)]
 E[Botanical and horticultural sources] --> F[Normalize plant identity and traits]
 F --> G[Provenance and evidence review]
 G --> H[(Plant catalog)]
 A -. Research .-> I[KNN classification and K-Means clustering]
 I -. Supports review .-> C
 D --> J[Association dataset]
 H --> J
```

Gemini-assisted annotation and Claude cross-review are project-reported methods; neither establishes expert ground truth. GBIF validates identity, not growing conditions.

## 03 — Garden–plant associations

```mermaid
flowchart LR
 G[(ml_garden_sample)] --> X[Candidate garden × plant pairs]
 P[(plant)] --> X
 X --> R[Rule engine]
 R --> L[Rule-derived grade and reasons]
 L --> D[Diagnostic pairs JSON]
 E[Independent expert assessment] --> A[(ml_garden_plant_assessment)]
 D -. Review before admission .-> A
 A --> T[Join features and target]
```

The inspected build_pairs.py exports diagnostic JSON, not database writes. Rule-derived and expert labels must remain distinct.

## 04 — Rule engine

```mermaid
flowchart TD
 A[Garden and plant traits] --> B{Known hardiness mismatch?}
 B -->|Yes| Z[Grade 0]
 B -->|No or unknown| C[Start score at 1]
 C --> D[Evergreen and low-maintenance preference matches]
 D --> E{Low water vs high requirement?}
 E -->|Yes| Z
 E -->|No or unknown| F[Record unknown or unevaluated dimensions]
 F --> G[Cap relevance grade at 2]
 G --> H[Grade and assessment notes]
 Z --> H
```

This is the inspected diagnostic rule implementation, not a claim that every runtime filter uses the same rules. Unknown does not establish compatibility.

## 05 — Random Forest training

```mermaid
flowchart TD
 A[(Reviewed garden–plant assessments)] --> B[Join garden and plant features]
 B --> C[Feature matrix X and relevance target y]
 C --> D[Group split by garden]
 D --> E[Training set]
 D --> F[Held-out test set]
 E --> G[Missing value imputation]
 G --> H[Bootstrap samples and random feature subsets]
 H --> I[Train decision trees]
 I --> J[Aggregate tree predictions]
 J --> K[Evaluate on held-out gardens]
 F --> K
 K --> L[Balanced accuracy and classification report]
 J --> M[Export joblib model]
 L --> N[Metrics JSON]
```

Inspected train_rf.py baseline requires EXPERT labels, CURATED gardens and VALIDATED plants; 200 trees, min_samples_leaf=2, balanced class weights, grouped 75/25 split. It is not verified as the deployed rf-fr-idf-v1 training pipeline.

## References

- [README](https://github.com/boonsuli/GardnAIze/blob/51fe9a38d52aa620c2fb0bcaa5e5a7e98c512aa9/README.md)
- [PR #62](https://github.com/boonsuli/GardnAIze/pull/62)
- [build_pairs.py](https://github.com/boonsuli/GardnAIze/blob/51fe9a38d52aa620c2fb0bcaa5e5a7e98c512aa9/gdai-plant/matching/build_pairs.py)
- [train_rf.py](https://github.com/boonsuli/GardnAIze/blob/51fe9a38d52aa620c2fb0bcaa5e5a7e98c512aa9/gdai-plant/training/train_rf.py)
