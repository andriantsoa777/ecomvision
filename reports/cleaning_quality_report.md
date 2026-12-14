# EcomVision - Rapport qualite nettoyage

Ce rapport resume les controles effectues apres le nettoyage de l'etape 5.

| controle | statut | detail |
| --- | --- | --- |
| Dates orders converties | OK | Toutes les colonnes de dates de commandes sont en datetime. |
| Date shipping_limit_date convertie | OK | La date limite d'expedition est en datetime. |
| Dates reviews converties | OK | Les dates d'avis sont en datetime. |
| CA non negatif | OK | price et freight_value sont superieurs ou egaux a 0. |
| Paiements non negatifs | OK | payment_value est superieur ou egal a 0. |
| order_id non vide dans order_items | OK | Toutes les lignes order_items ont un order_id. |
| Granularite orders | OK | orders garde 1 ligne par order_id. |
| Granularite order_items | OK | order_items garde 1 ligne par order_id + order_item_id. |
| Granularite customers | OK | customers garde 1 ligne par customer_id. |
| Granularite products | OK | products garde 1 ligne par product_id. |
| Granularite sellers | OK | sellers garde 1 ligne par seller_id. |
| Granularite payments | OK | payments garde 1 ligne par order_id + payment_sequential. |
| Granularite category_translation | OK | category_translation garde 1 ligne par categorie. |
| Categories produits gerees | OK | Les categories manquantes sont remplacees par unknown. |
| Commentaires avis geres | OK | Les commentaires vides sont remplaces par une chaine vide. |
| Lignes orders | INFO | raw=99,441, clean=99,441 |
| Lignes order_items | INFO | raw=112,650, clean=112,650 |
| Lignes customers | INFO | raw=99,441, clean=99,441 |
| Lignes products | INFO | raw=32,951, clean=32,951 |
| Lignes payments | INFO | raw=103,886, clean=103,886 |
| Lignes reviews | INFO | raw=99,224, clean=99,224 |
| Lignes sellers | INFO | raw=3,095, clean=3,095 |
| Lignes geolocation | INFO | raw=1,000,163, clean=738,332 |
| Lignes category_translation | INFO | raw=71, clean=71 |

## Valeurs manquantes restantes

Certaines valeurs restent manquantes volontairement quand elles ont un sens business, par exemple une date de livraison absente pour une commande non livree.

| table | column | missing | missing_pct |
| --- | --- | --- | --- |
| orders | order_delivered_customer_date | 2965 | 2.98 |
| orders | delivery_days | 2965 | 2.98 |
| orders | delivery_delay_days | 2965 | 2.98 |
| orders | delivered_late | 2965 | 2.98 |
| orders | order_delivered_carrier_date | 1783 | 1.79 |
| orders | order_approved_at | 160 | 0.16 |
| products | product_name_length | 610 | 1.85 |
| products | product_description_length | 610 | 1.85 |
| products | product_photos_qty | 610 | 1.85 |
| products | product_weight_g | 2 | 0.01 |
| products | product_length_cm | 2 | 0.01 |
| products | product_height_cm | 2 | 0.01 |
| products | product_width_cm | 2 | 0.01 |
