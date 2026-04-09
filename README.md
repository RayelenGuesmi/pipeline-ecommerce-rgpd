# Pipeline de données e-commerce — Traitement RGPD & Visualisation

**Auteurs :** Rayelen GUESMI
**Contexte :** Ce projet consiste à concevoir un pipeline complet de traitement de données pour une entreprise fictive spécialisée dans l'e-commerce. Il intègre plusieurs technologies afin de produire un pipeline de qualité conforme aux bonnes pratiques RGPD.

---

## Stack technique

- **Python** — anonymisation, nettoyage et transformation des données
- **Apache NiFi** — orchestration du pipeline de bout en bout
- **Power BI** — visualisation et tableau de bord interactif

---

## Structure du dépôt

```
├── pipeline_ecommerce.py          # Script principal Python
├── requirements.txt               # Dépendances Python
├── data/
│   ├── raw/
│   │   └── dataset_ecommerce_raw.csv       # Dataset brut (avant traitement)
│   └── processed/
│       └── dataset_ecommerce_processed.csv # Dataset traité (après pipeline)
├── nifi/
│   ├── flow.json.gz               # Export du pipeline NiFi (à importer dans conf/)
│   └── screenshot_nifi.png        # Aperçu du pipeline NiFi
└── dashboard/
    ├── dashboard_ecommerce.pbix   # Tableau de bord Power BI (source)
    └── dashboard_ecommerce.pdf    # Tableau de bord Power BI (export PDF)
```

---

# Le pipeline en 3 étapes

## Étape 1 — Script Python (`pipeline_ecommerce.py`)

### Description

Le script Python traite le dataset brut et réalise les opérations suivantes dans l'ordre :

**Anonymisation RGPD**
- Pseudonymisation par hash SHA-256 des colonnes sensibles : `Email`, `Téléphone`, `NuméroCarteCrédit`, `TypeCarteCrédit`, `DateExpirationCarte`
- Agrégation de l'âge en tranches : `0-17`, `18-30`, `31-40`, `41-50`, `51-60`, `61+`
- Suppression des colonnes trop sensibles : `Nom`, `Prénom`, `Adresse`, `Ville`, `CodePostal`, `DateNaissance`

**Nettoyage des données**
- Harmonisation des dates au format `yyyy-mm-dd`
- Remplacement des valeurs manquantes par la médiane (colonnes numériques) ou `Inconnu` (colonnes texte)
- Suppression des doublons exacts

**Détection des anomalies**
- Méthode IQR (Interquartile Range) appliquée sur `MontantTotalAchats`
- Les transactions aberrantes sont supprimées du dataset final

**Colonnes dérivées créées**
- `TrancheAge` — regroupement de l'âge en tranches
- `MontantTotalDepenseClient` — montant total dépensé par client (agrégation par `ClientID`)
- `ClientActifPlus5Achats` — booléen indiquant si un client a effectué plus de 5 achats dans le mois

### Compatibilité NiFi

Le script est conçu pour fonctionner en mode `stdin → stdout` afin d'être intégré directement dans Apache NiFi via le processor `ExecuteStreamCommand`. Il ne génère aucun fichier en sortie sur le disque.

**Utilisation**

```bash
pip install -r requirements.txt
python pipeline_ecommerce.py < data/raw/dataset_ecommerce_raw.csv > data/processed/dataset_ecommerce_processed.csv
```

---

## Étape 2 — Pipeline Apache NiFi

Le fichier `nifi/flow.json.gz` est l'export du pipeline. Pour l'importer :
1. Copier `flow.json.gz` dans le dossier `conf/` de votre installation NiFi
2. Redémarrer NiFi

Le pipeline orchestre 3 processors :

- **GetFile** — lecture du fichier CSV brut depuis un répertoire local
- **ExecuteStreamCommand** — exécution du script Python sur les données en transit
- **PutFile** — export du fichier CSV traité et prêt pour Power BI

![Aperçu du pipeline NiFi](nifi/screenshot_nifi.png)

---
## Étape 3 — Tableau de bord Power BI

Le dashboard est composé de **3 pages interactives** avec un panneau de filtres synchronisé sur toutes les pages.

---

### Page 1 — Vue des Ventes

**4 cartes KPI :** Panier Moyen Global · Nombre de Clients · Taux Clients Actifs · CA Total

**Graphique à barres horizontales** — Chiffre d'affaires total par catégorie de produit

**Graphique en courbes** — Évolution du chiffre d'affaires par année

**Graphique en secteurs** — Répartition du chiffre d'affaires entre Particuliers et Entreprises

---

### Page 2 — Comportement Clients

**Tableau récapitulatif par catégorie de produit** — CA Total, Panier Moyen, Score Fidélité, Remboursement Moyen, Nombre de Clients

**Graphique à barres** — Comparaison du Panier Moyen et du Score Fidélité par type de client (Entreprise / Particulier)

**Graphique en anneau** — Répartition des clients actifs (plus de 5 achats/mois) vs non actifs

**Jauge** — Moyenne de la fréquence d'achat mensuel

---

### Page 3 — Analyse Avancée

**Carte géographique** — Chiffre d'affaires total par pays, avec bulles proportionnelles au CA

**Graphique en anneau** — Répartition des clients par statut de compte (Actif / Inactif / Suspendu)

**Graphique à barres empilées** — Nombre de clients par catégorie de produit et par avis client

**Graphique à barres** — Score de fidélité moyen par tranche d'âge et par sexe

**Graphique à barres** — Nombre de clients par type de paiement préféré

---

### Filtres interactifs synchronisés sur les 3 pages

- **Type de Client** — Entreprise / Particulier (boutons)
- **Sexe** — F / M (boutons)
- **Tranche d'Âge** — liste déroulante
- **Pays** — liste déroulante
- **Catégorie** — liste déroulante
- **Statut Compte** — liste déroulante
- **Avis Client** — liste déroulante
- **Date d'Achat** — plage de dates (11/02/2023 → 10/02/2025)

---

### Mesures DAX utilisées

```dax
CA Total = SUM('dataset_projet_evaluation'[MontantTotalAchats])
Panier Moyen Global = AVERAGE('dataset_projet_evaluation'[PanierMoyen])
Nb Clients = DISTINCTCOUNT('dataset_projet_evaluation'[ClientID])
Taux Clients Actifs = DIVIDE(
    COUNTROWS(FILTER('dataset_projet_evaluation', 'dataset_projet_evaluation'[ClientActifPlus5Achats] = TRUE())),
    COUNTROWS('dataset_projet_evaluation')
) * 100
Score Fidelite Moyen = AVERAGE('dataset_projet_evaluation'[ScoreFidélité])
Remboursement Moyen = AVERAGE('dataset_projet_evaluation'[MontantTotalRemboursé])
```

---

## Résultats du pipeline (sur dataset complet 1000 lignes)

| Indicateur | Valeur |
|---|---|
| Lignes en entrée | 1 000 |
| Doublons supprimés | 0 |
| Anomalies supprimées (IQR) | 9 |
| Lignes en sortie | 991 |
| Colonnes en sortie | 25 |
| CA Total | 2 526 440,83 € |
| Panier moyen | 236,18 € |
| Clients actifs (> 5 achats/mois) | 436 (44 %) |
| Fréquence d'achat mensuel moyenne | 4,86 |

---

## Conformité RGPD

| Donnée | Traitement appliqué |
|---|---|
| Email | Pseudonymisation SHA-256 |
| Téléphone | Pseudonymisation SHA-256 |
| Numéro de carte de crédit | Pseudonymisation SHA-256 |
| Type de carte de crédit | Pseudonymisation SHA-256 |
| Date d'expiration de carte | Pseudonymisation SHA-256 |
| Âge | Agrégation en tranches |
| Nom, Prénom | Suppression |
| Adresse, Ville, Code postal | Suppression |
| Date de naissance | Suppression |

---

## Avant / Après le pipeline

**Avant** (`data/raw/`) — colonnes sensibles en clair :
```
ClientID | Nom | Prénom | Email | Téléphone | Adresse | ... | Âge | NuméroCarteCrédit | ...
```

**Après** (`data/processed/`) — données anonymisées et enrichies :
```
ClientID | Email (hash) | Téléphone (hash) | ... | TrancheAge | MontantTotalDepenseClient | ClientActifPlus5Achats
```
> **Note :** Le dataset utilisé dans ce projet est entièrement fictif. Il a été généré synthétiquement à des fins de démonstration et ne contient aucune donnée personnelle réelle.