# EcomVision - Rapport table analytique principale

Ce rapport resume les controles effectues apres la creation de la table analytique principale de l'etape 6.

## Granularite

La table `data/marts/main_analytics_table.parquet` contient 1 ligne par ligne de commande Olist (`order_id` + `order_item_id`).

Les paiements, avis et coordonnees geographiques sont agreges avant jointure pour eviter la multiplication des lignes.

## Controles

| controle | statut | detail |
| --- | --- | --- |
| Granularite table analytique | OK | La table garde 1 ligne par order_id + order_item_id. |
| Cle order_item_key unique | OK | La cle technique de ligne de commande ne contient pas de doublons. |
| Commandes jointes | OK | Chaque ligne de commande est rattachee a une commande. |
| Clients joints | OK | Chaque ligne de commande est rattachee a un client unique. |
| Produits joints | OK | Chaque ligne de commande est rattachee a une categorie produit. |
| Vendeurs joints | OK | Chaque ligne de commande est rattachee a un vendeur. |
| CA ligne non negatif | OK | Les montants item_price et item_freight_value sont positifs ou nuls. |
| Pas de multiplication par paiements | OK | Les paiements sont agreges par order_id avant jointure. |
| Pas de multiplication par avis | OK | Les avis sont agreges par order_id avant jointure. |
| Lignes table analytique | INFO | 112,650 lignes, 66 colonnes |
| Commandes distinctes | INFO | 98,666 commandes |
| Clients uniques distincts | INFO | 95,420 clients uniques |
| CA produits | INFO | 13,591,643.70 |
| Frais de livraison | INFO | 2,251,909.54 |
| Lignes sans paiement joint | INFO | 3 lignes |
| Lignes sans avis joint | INFO | 942 lignes |
| Lignes sans geolocalisation client | INFO | 302 lignes |
| Lignes sans geolocalisation vendeur | INFO | 253 lignes |

## Utilisation analytique

- Chiffre d'affaires produits : sommer `item_price`.
- Frais de livraison : sommer `item_freight_value`.
- Montant total ligne : sommer `item_total_value`.
- Nombre de commandes : compter les `order_id` distincts.
- Nombre de clients : compter les `customer_unique_id` distincts.
- Satisfaction : moyenner `review_score_avg` en tenant compte de la granularite commande.
- Paiements : les champs `payment_*` sont au niveau commande et sont repetes sur chaque ligne produit de la commande.
