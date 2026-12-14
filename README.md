# EcomVision - Data E-commerce

**🌐 Voir le projet en ligne : https://andriantsoa777.github.io/ecomvision/**


Projet d'analyse de donnees e-commerce base sur le dataset Olist Brazilian E-Commerce Public Dataset.

L'objectif est de construire un diagnostic business complet : ventes, clients, produits, logistique, vendeurs, satisfaction, segmentation RFM, dashboard Streamlit et rapport de recommandations.

## Documents de cadrage

- `docs/Cahier_des_charges_EcomVision_Data_Ecommerce.pdf`
- `docs/Plan_detaille_EcomVision_Data_Ecommerce.pdf`

## Etape 0 - Environnement

Etat actuel :

- Environnement virtuel Python cree dans `.venv`
- Dependances installees
- Versions figees dans `requirements.txt`
- Fichier `.gitignore` ajoute pour eviter de versionner les donnees brutes et fichiers generes
- Depot Git initialise

## Etape 1 - Structure du projet

Etat actuel :

- Structure data creee : `data/raw`, `data/processed`, `data/marts`
- Dossiers de travail crees : `notebooks`, `src`, `dashboard`, `reports/figures`, `sql`, `scripts`
- Application Streamlit minimale ajoutee dans `dashboard/app.py`
- Script de preparation du telechargement Olist ajoute dans `scripts/download_olist_data.py`

## Etape 2 - Dataset Olist

Etat actuel :

- Dataset telecharge avec `kagglehub` depuis `olistbr/brazilian-ecommerce`
- CSV originaux copies sans modification dans `data/raw`
- Toutes les tables attendues sont presentes
- Les fichiers CSV restent ignores par Git pour eviter de versionner les donnees brutes

Source des donnees : Olist Brazilian E-Commerce Public Dataset sur Kaggle.

| Table | Fichier | Role analytique |
| --- | --- | --- |
| orders | `olist_orders_dataset.csv` | Suivre les commandes, statuts, dates d'achat, dates de livraison et delais. |
| order_items | `olist_order_items_dataset.csv` | Analyser les lignes de commande, produits vendus, prix, fret et vendeurs. |
| customers | `olist_customers_dataset.csv` | Relier les commandes aux clients et analyser la localisation client. |
| products | `olist_products_dataset.csv` | Analyser les categories, dimensions et caracteristiques produits. |
| sellers | `olist_sellers_dataset.csv` | Comparer les vendeurs par localisation, ventes, delais et satisfaction. |
| payments | `olist_order_payments_dataset.csv` | Analyser les moyens de paiement, montants et paiements en plusieurs fois. |
| reviews | `olist_order_reviews_dataset.csv` | Mesurer la satisfaction client avec les notes et commentaires d'avis. |
| geolocation | `olist_geolocation_dataset.csv` | Ajouter une dimension geographique plus precise aux analyses. |
| category_translation | `product_category_name_translation.csv` | Traduire les categories produits du portugais vers l'anglais. |

Verification locale :

| Table | Lignes | Colonnes |
| --- | ---: | ---: |
| orders | 99 441 | 8 |
| order_items | 112 650 | 7 |
| customers | 99 441 | 5 |
| products | 32 951 | 9 |
| sellers | 3 095 | 4 |
| payments | 103 886 | 5 |
| reviews | 99 224 | 7 |
| geolocation | 1 000 163 | 5 |
| category_translation | 71 | 2 |

## Etape 3 - Comprendre les tables

Etat actuel :

- Notebook d'exploration cree : `notebooks/01_data_understanding.ipynb`
- Dictionnaire de donnees cree : `reports/data_dictionary.md`
- Interpretation des resultats creee : `reports/interpretation_etape_3.txt`
- Granularite et cles principales documentees pour chaque table
- Relations entre tables documentees
- Points de vigilance identifies : paiements multiples, avis multiples, geolocation dupliquee, categories manquantes, commandes non livrees

## Etape 4 - Script de chargement

Etat actuel :

- Script cree : `src/load_data.py`
- Constante `RAW_DIR` ajoutee pour pointer vers `data/raw`
- Dictionnaire `RAW_FILES` ajoute avec les 9 CSV Olist
- Fonction `load_raw_tables()` creee pour charger automatiquement les CSV dans un dictionnaire de DataFrames
- Messages de chargement ajoutes : table chargee, nombre de lignes, nombre de colonnes
- Script teste avec `python -m src.load_data`

## Etape 5 - Nettoyage des donnees

Etat actuel :

- Script de nettoyage cree : `src/clean_data.py`
- Notebook de nettoyage cree : `notebooks/02_cleaning.ipynb`
- Tables nettoyees exportees en Parquet dans `data/processed`
- Rapport qualite cree : `reports/cleaning_quality_report.md`
- Interpretation detaillee creee : `reports/interpretation_etape_5.txt`
- Dates importantes converties en datetime
- Colonnes creees : `purchase_month`, `delivery_days`, `delivery_delay_days`, `delivered_late`
- Categories produits manquantes remplacees par `unknown`
- Commentaires d'avis manquants geres
- Doublons exacts de `geolocation` retires dans la version nettoyee

## Etape 6 - Table analytique principale

Etat actuel :

- Script de modelisation analytique cree : `src/build_marts.py`
- Table analytique principale generee : `data/marts/main_analytics_table.parquet`
- Granularite retenue : 1 ligne par ligne de commande (`order_id` + `order_item_id`)
- Paiements agreges par commande avant jointure pour eviter de multiplier les lignes
- Avis agreges par commande avant jointure pour eviter de multiplier les lignes
- Geolocalisation agregee par prefixe postal avant jointure
- Colonnes analytiques ajoutees : `item_total_value`, `order_total_item_value`, `purchase_year`, `purchase_quarter`, `is_delivered`, `is_canceled`, `seller_shipped_late`, `payment_vs_item_total_gap`
- Rapport de controle cree : `reports/analytics_mart_report.md`

## Etape 7 - SQL avec DuckDB

Etat actuel :

- Moteur SQL retenu : DuckDB
- Vues SQL creees directement sur le Parquet de `data/marts`
- Requetes KPI sauvegardees dans `sql/kpi_queries.sql`
- Script d'execution cree : `src/kpis.py`
- Rapport de resultats genere : `reports/kpi_results.md`
- KPI disponibles : chiffre d'affaires mensuel, panier moyen, top categories, taux de retard, note moyenne, moyens de paiement

## Etape 8 - KPI et analyses exploratoires

Etat actuel :

- Notebook d'analyse cree : `notebooks/03_sales_analysis.ipynb`
- Fonctions KPI Pandas ajoutees dans `src/kpis.py` : `compute_revenue`, `compute_orders`, `compute_avg_order_value`, `compute_late_rate`
- KPI globaux calcules sur toute la periode
- KPI calcules par mois, categorie, etat client et vendeur
- RFM client calcule : recency, frequency, monetary
- Formules et interpretations business documentees dans le notebook
- Comparaison Pandas vs SQL ajoutee pour verifier la coherence des resultats
- Script d'analyse complementaire disponible : `src/analyze_kpis.py`

## Etape 9 - EDA business

Etat actuel :

- EDA business ajoutee dans `notebooks/03_sales_analysis.ipynb`
- Script reproductible cree : `src/business_eda.py`
- Graphiques propres sauvegardes dans `reports/figures`
- Rapport d'insights priorises cree : `reports/business_eda_insights.md`
- Analyses couvertes : temporel, produit, geographie, vendeur, logistique, relation retard-note
- Chaque graphique est commente avec la methode `Observation -> Interpretation -> Action`
- Insights priorises avec niveaux P1 et P2

## Etape 10 - Table client RFM

Etat actuel :

- Script de construction RFM cree : `src/build_customer_rfm.py`
- Notebook de segmentation client cree : `notebooks/04_customer_segmentation.ipynb`
- Table client RFM generee : `data/marts/mart_customers_rfm.parquet`
- Granularite retenue : 1 ligne par `customer_unique_id`
- Indicateurs calcules : `recency`, `frequency`, `monetary`, derniere date d'achat, premiere date d'achat, panier moyen client
- Date d'analyse fixee a la date max du dataset + 1 jour : 2018-09-04
- Rapport de controle cree : `reports/customer_rfm_report.md`

## Etape 11 - Segments marketing RFM

Etat actuel :

- Module de features marketing cree : `src/features.py`
- Scores RFM crees : `r_score`, `f_score`, `m_score` de 1 a 5
- Score Recency inverse : plus le client est recent, plus `r_score` est eleve
- Segments marketing crees : VIP, Fideles, Nouveaux, A risque, Perdus, Prometteurs, Standards
- Actions recommandees ajoutees pour chaque segment
- Table segmentee sauvegardee : `data/marts/mart_customers_segments.parquet`
- Synthese par segment creee : clients, contribution au CA, moyennes RFM
- Rapport de controle cree : `reports/customer_segments_report.md`
- Notebook `notebooks/04_customer_segmentation.ipynb` enrichi avec les segments et recommandations

## Installation locale

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Recuperer les donnees Olist

Le script utilise `kagglehub` pour telecharger le dataset Olist puis copier les CSV dans `data/raw`.

```bash
source .venv/bin/activate
python scripts/download_olist_data.py
```

Les CSV dans `data/raw` ne sont pas envoyes sur GitHub.

## Charger les tables brutes

```bash
source .venv/bin/activate
python -m src.load_data
```

Depuis un notebook ou un script Python :

```python
from src.load_data import load_raw_tables

tables = load_raw_tables()
orders = tables["orders"]
```

## Nettoyer les donnees

```bash
source .venv/bin/activate
python -m src.clean_data
```

Les fichiers Parquet generes dans `data/processed` ne sont pas envoyes sur GitHub.

## Creer la table analytique principale

```bash
source .venv/bin/activate
python -m src.build_marts
```

La table generee dans `data/marts` n'est pas envoyee sur GitHub.

## Executer les KPI SQL avec DuckDB

```bash
source .venv/bin/activate
python -m src.kpis
```

Les vues et requetes SQL sont dans `sql/kpi_queries.sql`.

## Generer l'analyse des KPI principaux

```bash
source .venv/bin/activate
python -m src.kpis
```

Le notebook principal de l'etape 8 est `notebooks/03_sales_analysis.ipynb`.

Pour executer le notebook en ligne de commande :

```bash
source .venv/bin/activate
jupyter nbconvert --to notebook --execute --inplace notebooks/03_sales_analysis.ipynb
```

Pour generer le rapport complementaire :

```bash
source .venv/bin/activate
python -m src.analyze_kpis
```

Le rapport d'analyse est genere dans `reports/kpi_analysis_report.md`.

## Generer l'EDA business

```bash
source .venv/bin/activate
python -m src.business_eda
```

Les graphiques sont sauvegardes dans `reports/figures` et les insights dans `reports/business_eda_insights.md`.

## Construire la table client RFM

```bash
source .venv/bin/activate
python -m src.build_customer_rfm
```

Pour executer le notebook de segmentation client :

```bash
source .venv/bin/activate
jupyter nbconvert --to notebook --execute --inplace notebooks/04_customer_segmentation.ipynb
```

La table client est sauvegardee dans `data/marts/mart_customers_rfm.parquet`.

## Creer les segments marketing RFM

```bash
source .venv/bin/activate
python -m src.features
```

La table segmentee est sauvegardee dans `data/marts/mart_customers_segments.parquet`.

## Stack principale

- Python
- Pandas et NumPy
- Matplotlib et Plotly
- DuckDB
- PyArrow / Parquet
- Scikit-learn
- Streamlit
- Jupyter

## Prochaine etape

Etape 12 : exploiter les segments dans le dashboard et les recommandations business.
