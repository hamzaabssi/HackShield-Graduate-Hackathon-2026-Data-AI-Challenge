# VeriClaim — HackShield Graduate Hackathon E2

**VeriClaim** est un prototype intelligent de traitement des sinistres automobiles. Nous avons développé ce système pour analyser un dossier de sinistre, extraire les informations importantes, vérifier les clauses du contrat d'assurance et produire une décision explicable et traçable.

Notre solution combine plusieurs composants : traitement de documents, analyse d'images de véhicules, gestion des preuves, recherche de clauses contractuelles, détection d'indicateurs de fraude et moteur de décision.

Le système peut orienter un dossier vers trois types de résultats : **couvert**, **non couvert** ou **revue humaine** lorsque les informations sont insuffisantes ou contradictoires.

---

## 1. Objectifs du projet

Notre objectif est de faciliter la première analyse d'un dossier de sinistre automobile tout en gardant une trace des informations utilisées pour prendre une décision.

Nous avons travaillé sur les fonctionnalités suivantes :

- Réception et validation des dossiers de sinistre.
- Extraction des informations des formulaires et des documents de réparation.
- Analyse des images pour détecter et localiser les dommages du véhicule.
- Centralisation des résultats dans un EvidenceStore.
- Recherche des clauses pertinentes du contrat d'assurance.
- Détection des incohérences et des indicateurs de fraude.
- Calcul d'un score de risque de fraude.
- Génération d'une décision et d'une lettre explicative.
- Orientation vers une revue humaine lorsque cela est nécessaire.

## 2. Architecture générale

Nous avons organisé VeriClaim sous forme d'une chaîne de traitement composée de plusieurs étapes.

1. **Claim Intake** : réception et validation du dossier.
2. **Document Processing** : extraction des informations des documents de réparation.
3. **Image Analysis** : contrôle de qualité des images et détection des dommages.
4. **EvidenceStore** : centralisation des preuves et des résultats des agents.
5. **Policy Retrieval** : recherche des clauses applicables du contrat.
6. **Fraud Detection** : analyse des indicateurs de fraude et calcul du risque.
7. **Consistency Audit** : détection des informations manquantes ou contradictoires.
8. **Decision Engine** : génération de la décision finale.
9. **Decision Letter** : création d'une lettre contenant le résultat et les références utilisées.

L'EvidenceStore joue un rôle central : les différents composants y enregistrent leurs résultats dans une structure commune. Cela permet de conserver la traçabilité entre les informations du dossier et la décision produite.

## 3. Technologies et modèles utilisés

| Composant | Technologies |
|---|---|
| Langage principal | Python 3.11 |
| Détection des dommages | YOLO / Ultralytics |
| Analyse de fraude | LightGBM, scikit-learn |
| Explicabilité du modèle | SHAP |
| Traitement des documents | PyMuPDF et outils d'extraction |
| Validation des données | Pydantic, JSON Schema |
| Interface | Streamlit |
| Tests | pytest |

### Analyse des dommages

Nous utilisons un modèle YOLO pour détecter les dommages présents dans les images des véhicules.

Le modèle configuré dans le pipeline principal est `models/best.pt`.

Nous avons également travaillé avec un modèle YOLOv8n-seg entraîné sur le dataset VehiDE, disponible dans `models/vehide_best.pt`. Ces deux modèles sont des artefacts distincts et leurs résultats ne doivent pas être confondus.

### Détection de fraude

Nous avons développé une première couche basée sur des règles explicables, identifiées de F01 à F10.

Un modèle LightGBM est également disponible dans `models/fraud_gbm.joblib`. Son utilisation nécessite les caractéristiques tabulaires attendues par le modèle.

Le score de risque sert à identifier les dossiers qui nécessitent une attention supplémentaire. Il ne constitue pas une preuve de fraude.

## 4. Structure du projet

```text
HackShield-Graduate-Hackathon-2026-Data-AI-Challenge/
│
├── app/
│   └── app.py
│
├── contracts/
│   └── evidence-store.schema.json
│
├── data/
│   ├── sample-claim/
│   ├── synthetic-dataset/
│   ├── output/
│   └── vehide/
│
├── docs/
│   └── VeriClaim_Technical_Report.pdf
│
├── models/
│   ├── best.pt
│   ├── vehide_best.pt
│   └── fraud_gbm.joblib
│
├── src/
│   └── vericclaim/
│
├── vericlaim/
│   ├── documents/
│   ├── evidence/
│   ├── perception/
│   └── reasoning/
│
├── tests/
│
├── README.md
└── requirements.txt
```

## 5. Installation

Nous avons utilisé Python 3.11 pour développer et exécuter le projet.

### Cloner le dépôt

```bash
git clone https://github.com/BendaoudHamza/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge.git

cd HackShield-Graduate-Hackathon-2026-Data-AI-Challenge
```

### Créer un environnement virtuel

Sous Windows :

```bash
python -m venv .venv
.venv\Scripts\activate
```

Sous Linux :

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Installer les dépendances

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Les modèles nécessaires doivent être présents dans le dossier `models/`. Les fichiers de données externes doivent être récupérés séparément lorsque leur téléchargement est nécessaire.

## 6. Exécution

### Lancer l'interface

```bash
streamlit run app/app.py
```

L'interface permet de consulter les résultats du traitement et les informations produites par le système.

### Exécuter les tests

```bash
python -m pytest -q
```

Lors de notre dernière exécution enregistrée, les tests ont donné le résultat suivant :

**37 tests réussis.**

### Données de démonstration

Nous avons utilisé des dossiers synthétiques pour vérifier les différents chemins de traitement, notamment :

- Un dossier couvert.
- Un dossier avec un document de réparation manquant.
- Un dossier contenant une contradiction sur le montant déclaré.
- Un dossier correspondant à une exclusion contractuelle.

Les résultats du pipeline sont enregistrés dans les fichiers de sortie du projet, notamment `data/output/pipeline-decisions.json`.

## 7. Résultats de démonstration

Les quatre dossiers synthétiques utilisés pendant nos tests ont produit les résultats suivants :

| Dossier | Situation | Résultat |
|---|---|---|
| CLM-SYN-001 | Sinistre couvert | Covered |
| CLM-SYN-002 | Devis manquant | Human Review |
| CLM-SYN-003 | Contradiction sur le montant | Fraud Review |
| CLM-SYN-004 | Exclusion pour panne mécanique | Not Covered |

Pour le premier dossier, le montant estimé était de 1 850 €, avec une franchise de 300 €, ce qui donne un montant éligible de 1 550 €.

Ces résultats montrent les différents comportements du prototype sur les cas de démonstration. Ils ne représentent pas une mesure de précision sur des dossiers réels.

## 8. Évaluation des modèles

Les résultats des modèles sont présentés séparément dans notre rapport technique.

Pour le modèle YOLO principal (`best.pt`), nous avons obtenu les métriques suivantes :

- mAP50 : 0.4064
- mAP50-95 : 0.2513
- Precision : 0.5046
- Recall : 0.3989
- F1-score : 0.4456

Pour le modèle de segmentation VehiDE (`vehide_best.pt`) :

- mAP50 : 0.3994
- mAP50-95 : 0.2141

Pour le modèle LightGBM de détection de fraude, les résultats rapportés sont :

- PR-AUC : 0.714
- Precision : 0.518
- Recall : 0.854
- F1-score : 0.645

Ces métriques dépendent des jeux de données et des protocoles d'évaluation utilisés. Elles ne représentent pas directement la précision globale de VeriClaim sur des dossiers réels.

## 9. Documentation technique

Nous avons préparé un rapport technique détaillé qui présente :

- L'architecture complète du système.
- Les différents agents et leurs responsabilités.
- Les modèles et algorithmes utilisés.
- Les datasets et les résultats obtenus.
- Les scénarios de test.
- Les limites rencontrées et les améliorations possibles.

**Rapport complet :** [`docs/VeriClaim_Technical_Report.pdf`](docs/VeriClaim_Technical_Report.pdf)

## 10. Limites et améliorations

Pendant le développement, nous avons identifié plusieurs points qui peuvent être améliorés :

- Améliorer la détection des dommages avec davantage d'images représentatives.
- Tester les modèles sur des images réelles et variées.
- Améliorer l'extraction des informations depuis les documents scannés.
- Réduire les faux positifs dans la détection de fraude.
- Évaluer le système sur un plus grand nombre de dossiers.
- Mesurer le temps complet de traitement d'un dossier.
- Renforcer la sécurité et la protection des données.

Le prototype reste une aide à l'analyse. La décision finale sur un dossier réel doit rester sous le contrôle d'un professionnel de l'assurance.

## 11. Données et confidentialité

Les dossiers utilisés pour les démonstrations sont synthétiques. Nous avons également travaillé avec le dataset VehiDE pour l'analyse des dommages automobiles.

Les données externes doivent être utilisées conformément à leurs licences respectives. Les données personnelles réelles et les informations confidentielles ne doivent pas être ajoutées au dépôt GitHub.

---

## Équipe

**Team HUMBLES**


- Hamza Abssi — hamzaabssi55@gmail.com
- Soufiane El Amraoui — elamraouisoufiane2@gmail.com

**HackShield Graduate Hackathon — E2 Data & AI Challenge**

