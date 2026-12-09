# Decisions Log - Member B (Perception, Fraud & Proof)

Ce document trace les choix techniques, scientifiques et éthiques concernant la vision, la fraude et l'évaluation. Conformément au plan, nous documentons ici les datasets utilisés, leurs licences et leurs limites pour garantir la transparence et éviter tout biais non déclaré.

## 1. Datasets utilisés

### A. VehiDE (Vehicle Damage Dataset)
- **Nom du dataset** : VehiDE (Vehicle Damage Dataset)
- **Source officielle** : Kaggle (`hendrichscullen/vehide-dataset-automatic-vehicle-damage-detection`). Recommandé par les organisateurs.
- **Licence annoncée** : Apache-2.0.
- **Taille** : ~2.35 GB.
- **Nombre d'images** : 13 945 photos.
- **Format des annotations** : JSON au format VIA (VGG Image Annotator) avec polygones/boîtes englobantes pour les dommages.
- **Utilisation dans le projet** : Entraînement d'un modèle YOLOv8n-seg (via GPU sur Kaggle/Colab) pour la détection des dommages (rayures, bosses, etc.) et l'identification de la zone (avant, arrière, côté). Les poids finaux (~7 MB) seront inclus dans `models/`.
- **Limites et biais identifiés** : 
  - Le dataset contient des images réelles, mais nos cas fournis (SYN-001 à 004) utilisent des images SVG synthétiques. Nous avons donc dû développer un adaptateur SVG déterministe (v0) pour compenser ce décalage.
  - Les images sont majoritairement issues d'un contexte nord-américain/européen, ce qui pourrait créer un biais sur des véhicules atypiques.
  - *Alternative rejetée* : Le dataset CarDD n'a pas été utilisé car il nécessite une signature de formulaire de licence externe, ce qui est incompatible avec la contrainte de temps et l'exigence de reproductibilité.

### B. Vehicle Claim Fraud Detection (Kaggle)
- **Nom du dataset** : Vehicle Insurance Claim Fraud Detection
- **Source officielle** : Kaggle (`shivamb/vehicle-claim-fraud-detection`).
- **Licence annoncée** : CC0 (Public Domain).
- **Taille** : ~1 MB (données tabulaires).
- **Nombre d'enregistrements** : ~15 420 lignes (variable selon la version exacte du dataset Kaggle).
- **Format des annotations** : Fichier CSV avec une colonne cible binaire `FraudFound_P` (1 = fraude, 0 = non-fraude) et des features démographiques, liées au véhicule et à la police d'assurance.
- **Utilisation dans le projet** : Entraînement d'un modèle LightGBM (Gradient Boosting) pour fournir un "prior" (probabilité a priori) de fraude. Ce modèle est utilisé **uniquement comme un signal supplémentaire pondéré** (weight ≤ 0.15) dans l'agrégateur de fraude (noisy-OR), et non comme décisionnaire final. Les valeurs SHAP seront utilisées pour expliquer les features les plus impactantes.
- **Limites et biais identifiés** :
  - **Pas de "vérité terrain" absolue** : Le label `FraudFound_P` est historique et peut contenir des biais de décision humaine passée (profiling).
  - **Pas de données multimodales** : Le dataset est purement tabulaire (pas d'images ni de PDF). Il ne peut donc pas corréler les signaux visuels avec les signaux de fraude.
  - **Honnêteté scientifique** : Conformément aux consignes, nous ne dirons jamais que le score "prouve" une fraude. Le score est un indicateur de risque qui déclenche une revue humaine (Human-in-the-loop).

---

## 2. Choix techniques et scientifiques (Résumé)

- **Vision (v0 vs v1)** : Utilisation d'un parseur SVG déterministe pour les cas fournis (v0), et de YOLOv8n-seg entraîné sur VehiDE pour les images réelles (v1). Le comportement est documenté dans `agents/vision.py`.
- **Fraude (Règles + ML)** : Le score est calculé via un noisy-OR sur les signaux explicites (F01 à F10). Un modèle ML (LightGBM) est ajouté comme un terme faible *uniquement* si les features tabulaires existent. L'explicabilité prime sur la performance brute.
- **Label "Unknown"** : Règle stricte : si une preuve requise est manquante (ex: pas d'estimation, pas d'image de dommage), le label de fraude est `unknown` (même si le score est élevé). La fraude n'est jamais déduite d'une absence de preuve.
- **Matérialité (SYN-004)** : Si la décision est `not_covered` (ex: exclusion contractuelle), le signal de mismatch de montant (F02) est pondéré par 0.0, car il n'y a pas d'enjeu financier (payout = 0).
- **Évaluation** : Le jeu de test (200 claims) sera verrouillé avec une seed différente. Les labels sont générés par des templates de scénarios (indépendants du moteur de décision) pour éviter tout data leakage.

---
*(Fin du document - Approuvé par B)*