# EcomVision - Rapport table client RFM

Ce rapport controle la table `data/marts/mart_customers_rfm.parquet`.

## Formules

- `recency` = date max du dataset + 1 jour - derniere date d'achat client.
- `frequency` = nombre de commandes distinctes du client.
- `monetary` = somme du chiffre d'affaires produit du client.

## Controles

| controle | statut | detail |
| --- | --- | --- |
| Granularite client | OK | La table contient 1 ligne par customer_unique_id. |
| Nombre de clients | OK | rfm=94,989, attendu=94,989 |
| CA client coherent | OK | rfm=13,496,408.43, ventes=13,496,408.43 |
| Commandes client coherentes | OK | somme frequency=98,205, commandes=98,205 |
| Recency non negative | OK | Recency = date max dataset + 1 jour - derniere date d'achat. |
| Frequency positive | OK | Tous les clients RFM ont au moins une commande valide. |
| Monetary non negatif | OK | Le CA client est positif ou nul. |
| Date d'analyse | INFO | 2018-09-04 |
| Clients RFM | INFO | 94,989 |
| Commandes distinctes | INFO | 98,205 |
| CA total | INFO | 13,496,408.43 |

## Top 10 clients par monetary

| customer_unique_id | recency | frequency | monetary | avg_order_value | customer_state |
| --- | --- | --- | --- | --- | --- |
| 0a0a92112bd4c708ca5fde585afaa872 | 339 | 1 | 13,440.00 | 13,440.00 | RJ |
| da122df9eeddfedc1dc1f5349a1a690c | 520 | 2 | 7,388.00 | 3,694.00 | RJ |
| 763c8b1c9c68a0229c42c9fc6f662b93 | 50 | 1 | 7,160.00 | 7,160.00 | ES |
| dc4802a71eae9be1dd28f5d788ceb526 | 568 | 1 | 6,735.00 | 6,735.00 | MS |
| 459bef486812aa25204be022145caa62 | 40 | 1 | 6,729.00 | 6,729.00 | ES |
| ff4159b92c40ebe40454e3e6a7c35ed6 | 467 | 1 | 6,499.00 | 6,499.00 | SP |
| 4007669dec559734d6f53e029e360987 | 283 | 1 | 5,934.60 | 5,934.60 | MG |
| eebb5dda148d3893cdaf5b5ca3040ccb | 503 | 1 | 4,690.00 | 4,690.00 | SP |
| 48e1ac109decbb87765a3eade6854098 | 73 | 1 | 4,590.00 | 4,590.00 | PB |
| a229eba70ec1c2abef51f04987deb7a5 | 95 | 1 | 4,400.00 | 4,400.00 | RJ |
