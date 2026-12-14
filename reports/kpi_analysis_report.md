# EcomVision - Analyse des KPI principaux

Ce rapport est genere par `python -m src.analyze_kpis` a partir des vues DuckDB de `sql/kpi_queries.sql`.

## Synthese executive

- Le CA hors commandes annulees atteint 13,496,408.43, pour 98,205 commandes et 94,989 clients uniques.
- Le meilleur mois complet est 2017-11 avec 1,003,862.14 de CA. Le mois complet le plus faible est 2016-10 avec 46,514.99.
- La categorie la plus contributrice est health_beauty avec 1,255,695.13 de CA. Les 5 premieres categories representent 39.82% du CA total.
- Le taux de retard global est 8.11%. Le mois avec le taux de retard le plus eleve est 2018-03 avec 21.36%.
- La note moyenne globale est 4.12/5. Le mois avec la note moyenne la plus faible est 2018-03 avec 3.76/5.
- Le moyen de paiement principal est credit_card avec 75.47% des commandes payees.

## KPI globaux

| kpi | value |
| --- | --- |
| revenue | 13,496,408.43 |
| freight_revenue | 2,241,259.09 |
| total_revenue_with_freight | 15,737,667.52 |
| orders | 98,205 |
| customers | 94,989 |
| items_sold | 112,108 |
| avg_order_value | 137.43 |
| avg_review_score | 4.12/5 |
| late_delivery_rate_pct | 8.11% |
| avg_delivery_days | 12.56 jours |
| total_orders | 98,666 |
| canceled_orders | 461 |
| canceled_order_rate_pct | 0.47% |

## Graphiques

![Chiffre d'affaires mensuel](figures/kpi_monthly_revenue.png)

![Top categories](figures/kpi_top_categories.png)

![Taux de retard mensuel](figures/kpi_late_delivery_rate.png)

![Note moyenne mensuelle](figures/kpi_average_review_score.png)

## Top categories

| category | revenue | orders | items_sold | avg_order_value | avg_item_price | avg_review_score |
| --- | --- | --- | --- | --- | --- | --- |
| health_beauty | 1,255,695.13 | 8800 | 9634 | 142.69 | 130.34 | 4.15 |
| watches_gifts | 1,198,185.21 | 5604 | 5970 | 213.81 | 200.70 | 4.03 |
| bed_bath_table | 1,035,964.06 | 9399 | 11097 | 110.22 | 93.36 | 3.90 |
| sports_leisure | 979,740.92 | 7673 | 8590 | 127.69 | 114.06 | 4.12 |
| computers_accessories | 904,322.02 | 6654 | 7781 | 135.91 | 116.22 | 3.95 |
| furniture_decor | 727,465.05 | 6425 | 8298 | 113.22 | 87.67 | 3.92 |
| housewares | 626,825.80 | 5847 | 6915 | 107.20 | 90.65 | 4.07 |
| cool_stuff | 620,835.39 | 3617 | 3780 | 171.64 | 164.24 | 4.16 |
| auto | 586,620.73 | 3873 | 4205 | 151.46 | 139.51 | 4.08 |
| garden_tools | 481,009.94 | 3505 | 4328 | 137.24 | 111.14 | 4.06 |

## Geographie - Top etats clients

| customer_state | revenue | orders | customers | avg_order_value |
| --- | --- | --- | --- | --- |
| SP | 5,165,166.12 | 41128 | 39750 | 125.59 |
| RJ | 1,811,923.32 | 12698 | 12242 | 142.69 |
| MG | 1,573,667.19 | 11497 | 11135 | 136.88 |
| RS | 742,809.68 | 5416 | 5234 | 137.15 |
| PR | 676,883.06 | 4982 | 4824 | 135.87 |
| SC | 518,578.28 | 3599 | 3501 | 144.09 |
| BA | 507,108.83 | 3344 | 3244 | 151.65 |
| DF | 300,886.45 | 2120 | 2057 | 141.93 |
| GO | 287,870.46 | 1998 | 1934 | 144.08 |
| ES | 273,532.13 | 2018 | 1950 | 135.55 |

## Logistique - Etats les plus en retard

| customer_state | delivered_orders | late_delivered_orders | late_delivery_rate_pct | avg_delivery_days |
| --- | --- | --- | --- | --- |
| AL | 397 | 95 | 23.93 | 24.54 |
| MA | 717 | 141 | 19.67 | 21.57 |
| PI | 476 | 76 | 15.97 | 19.46 |
| CE | 1279 | 196 | 15.32 | 21.27 |
| SE | 335 | 51 | 15.22 | 21.52 |
| BA | 3256 | 457 | 14.04 | 19.34 |
| RJ | 12350 | 1664 | 13.47 | 15.31 |
| TO | 274 | 35 | 12.77 | 17.66 |
| PA | 946 | 117 | 12.37 | 23.77 |
| ES | 1995 | 244 | 12.23 | 15.79 |

## Satisfaction - Categories a surveiller

| category | orders | revenue | avg_review_score | bad_review_rate_pct |
| --- | --- | --- | --- | --- |
| office_furniture | 1262 | 270,696.03 | 3.49 | 26.13 |
| fashion_male_clothing | 110 | 10,553.82 | 3.66 | 27.69 |
| fixed_telephony | 211 | 57,224.24 | 3.71 | 24.81 |
| home_confort | 395 | 57,795.14 | 3.83 | 20.14 |
| audio | 346 | 50,388.91 | 3.84 | 21.45 |
| unknown | 1425 | 177,322.79 | 3.86 | 21.52 |
| construction_tools_safety | 164 | 39,560.02 | 3.88 | 20.21 |
| bed_bath_table | 9295 | 1,025,167.76 | 3.90 | 18.66 |
| furniture_living_room | 415 | 67,456.90 | 3.91 | 17.94 |
| furniture_decor | 6375 | 721,186.90 | 3.92 | 18.90 |

## Moyens de paiement

| primary_payment_type | orders | revenue | avg_order_value | avg_installments |
| --- | --- | --- | --- | --- |
| credit_card | 74118 | 10,649,351.85 | 143.68 | 3.55 |
| boleto | 19535 | 2,377,567.71 | 121.71 | 1.00 |
| voucher | 3037 | 288,243.18 | 94.91 | 1.15 |
| debit_card | 1514 | 181,110.72 | 119.62 | 1.00 |
