# EcomVision - Data dictionary

Ce document resume la comprehension initiale des tables Olist placees dans `data/raw`.

## Synthese des tables

| Table | Fichier | Granularite | Cle principale probable | Lignes | Colonnes | Usage principal | Attention |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| orders | `olist_orders_dataset.csv` | 1 ligne = 1 commande | `order_id` | 99 441 | 8 | Dates, statut, delais de livraison | Certaines commandes ne sont pas livrees. |
| order_items | `olist_order_items_dataset.csv` | 1 ligne = 1 produit dans une commande | `order_id` + `order_item_id` | 112 650 | 7 | CA, produits, vendeurs, fret | Table de reference pour calculer le chiffre d'affaires. |
| customers | `olist_customers_dataset.csv` | 1 ligne = 1 client lie a une commande | `customer_id` | 99 441 | 5 | Localisation et identifiant client unique | Utiliser `customer_unique_id` pour la RFM. |
| products | `olist_products_dataset.csv` | 1 ligne = 1 produit | `product_id` | 32 951 | 9 | Categories et caracteristiques produits | Categories et dimensions parfois manquantes. |
| sellers | `olist_sellers_dataset.csv` | 1 ligne = 1 vendeur | `seller_id` | 3 095 | 4 | Localisation vendeur | A joindre via `seller_id` depuis `order_items`. |
| payments | `olist_order_payments_dataset.csv` | 1 ligne = 1 paiement | `order_id` + `payment_sequential` | 103 886 | 5 | Moyens et montants de paiement | Une commande peut avoir plusieurs paiements. |
| reviews | `olist_order_reviews_dataset.csv` | 1 ligne = 1 avis | `review_id` | 99 224 | 7 | Satisfaction client | Un `order_id` peut avoir plusieurs avis; commentaires tres souvent vides. |
| geolocation | `olist_geolocation_dataset.csv` | 1 ligne = 1 point geographique par prefixe postal | pas de cle unique simple | 1 000 163 | 5 | Analyse geographique | Beaucoup de doublons; a agreger avant jointure. |
| category_translation | `product_category_name_translation.csv` | 1 ligne = 1 categorie produit | `product_category_name` | 71 | 2 | Traduction des categories | Toutes les categories produits ne sont pas traduites. |

## Relations principales

```text
customers.customer_id
        1
        |
        n
orders.customer_id
orders.order_id
        |
        +-- n order_items.order_id -- n:1 products.product_id
        |                         |
        |                         n:1 sellers.seller_id
        |
        +-- n payments.order_id
        |
        +-- n reviews.order_id

products.product_category_name -- n:1 category_translation.product_category_name

customers.customer_zip_code_prefix -- n:1 geolocation.geolocation_zip_code_prefix
sellers.seller_zip_code_prefix    -- n:1 geolocation.geolocation_zip_code_prefix
```

## Points de modelisation importants

- Pour le chiffre d'affaires, partir de `order_items.price`.
- Pour le nombre de commandes, utiliser `COUNT(DISTINCT order_id)`.
- Avant de joindre `payments`, agreger par `order_id` pour eviter de multiplier les lignes.
- Avant de joindre `reviews`, verifier si l'analyse veut garder un avis par commande ou agreger.
- Avant de joindre `geolocation`, agreger par prefixe postal car la table contient plusieurs points pour un meme code postal.
- Pour la segmentation client, utiliser `customer_unique_id`, pas seulement `customer_id`.
- Les commandes non livrees doivent etre traitees separement dans les analyses de delai.

## Table analytique principale

| Table | Fichier | Granularite | Cle principale | Lignes | Colonnes | Usage principal | Attention |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| main_analytics_table | `data/marts/main_analytics_table.parquet` | 1 ligne = 1 ligne de commande | `order_item_key` | 112 650 | 66 | KPI ventes, clients, produits, vendeurs, logistique, satisfaction | Les champs `payment_*`, `review_*` et `order_*` sont au niveau commande et sont repetes sur les commandes multi-produits. |
| mart_customers_rfm | `data/marts/mart_customers_rfm.parquet` | 1 ligne = 1 client unique | `customer_unique_id` | 94 989 | 14 | Analyse RFM, valeur client, clients a relancer, dashboard marketing | Les commandes annulees sont exclues du calcul RFM. |
| mart_customers_segments | `data/marts/mart_customers_segments.parquet` | 1 ligne = 1 client unique segmente | `customer_unique_id` | 94 989 | 21 | Segmentation marketing, recommandations, dashboard client | Les segments sont issus de scores RFM quantiles et de regles marketing simples. |

Colonnes principales :

| Colonne | Signification |
| --- | --- |
| `order_item_key` | Cle technique unique de la ligne analytique. |
| `item_price` | Chiffre d'affaires produit de la ligne. |
| `item_freight_value` | Frais de livraison de la ligne. |
| `item_total_value` | Total ligne = produit + fret. |
| `order_total_item_value` | Total produit + fret de la commande. |
| `payment_total_value` | Montant total paye au niveau commande. |
| `review_score_avg` | Note moyenne des avis au niveau commande. |
| `product_category_name_english` | Categorie produit traduite. |
| `customer_unique_id` | Identifiant client unique a utiliser pour fidelite et RFM. |
| `seller_shipped_late` | Indique si le vendeur a remis la commande au transporteur apres la date limite d'expedition. |

### mart_customers_rfm

| Colonne | Signification |
| --- | --- |
| `customer_unique_id` | Identifiant du vrai client Olist. |
| `customer_state` | Dernier etat connu du client. |
| `customer_city` | Derniere ville connue du client. |
| `analysis_date` | Date de reference RFM = date max du dataset + 1 jour. |
| `first_purchase_date` | Premiere date d'achat du client. |
| `last_purchase_date` | Derniere date d'achat du client. |
| `recency` | Nombre de jours entre `analysis_date` et `last_purchase_date`. |
| `frequency` | Nombre de commandes distinctes du client. |
| `monetary` | Chiffre d'affaires produit total genere par le client. |
| `avg_order_value` | Panier moyen du client = `monetary / frequency`. |
| `freight_total` | Frais de livraison total associe aux achats du client. |
| `items_total` | Nombre total de lignes produit achetees par le client. |
| `avg_review_score` | Note moyenne associee aux commandes du client. |
| `customer_lifetime_days` | Nombre de jours entre premier et dernier achat. |

### mart_customers_segments

| Colonne | Signification |
| --- | --- |
| `customer_unique_id` | Identifiant du vrai client Olist. |
| `segment` | Segment marketing attribue au client. |
| `recommended_action` | Action marketing recommandee pour le segment. |
| `r_score` | Score Recency de 1 a 5, inverse : plus recent = meilleur score. |
| `f_score` | Score Frequency de 1 a 5. |
| `m_score` | Score Monetary de 1 a 5. |
| `rfm_score` | Concatenation des scores R, F et M. |
| `rfm_total_score` | Somme de `r_score`, `f_score` et `m_score`. |
| `recency` | Nombre de jours depuis le dernier achat. |
| `frequency` | Nombre de commandes distinctes du client. |
| `monetary` | Chiffre d'affaires produit total du client. |

## Observations de qualite initiales

| Table | Observation |
| --- | --- |
| orders | `order_delivered_customer_date` manque pour 2 965 commandes; `order_delivered_carrier_date` manque pour 1 783 commandes; `order_approved_at` manque pour 160 commandes. |
| order_items | Pas de valeurs manquantes detectees; une commande peut avoir jusqu'a 21 lignes produit. |
| customers | Pas de valeurs manquantes detectees; 96 096 `customer_unique_id` pour 99 441 `customer_id`. |
| products | 610 produits sans categorie; 2 produits avec dimensions ou poids manquants. |
| sellers | Pas de valeurs manquantes detectees. |
| payments | Pas de valeurs manquantes detectees; une commande peut avoir jusqu'a 29 lignes de paiement. |
| reviews | `review_comment_title` manque pour 87 656 lignes; `review_comment_message` manque pour 58 247 lignes; une commande peut avoir jusqu'a 3 avis. |
| geolocation | Pas de valeurs manquantes detectees; 261 831 lignes completement dupliquees. |
| category_translation | Pas de valeurs manquantes detectees. |

## Details par table

### orders

| Colonne | Type brut | Signification | Exemple | Probleme potentiel |
| --- | --- | --- | --- | --- |
| `order_id` | string | Identifiant de commande | `e481f51cbdc54678b7cc49136f2d6af7` | Cle unique; a utiliser pour les jointures. |
| `customer_id` | string | Identifiant client associe a la commande | `9ef432eb6251297304e76186b10a928d` | 1 client Olist peut differer du client unique RFM. |
| `order_status` | string | Statut de commande | `delivered` | Filtrer selon le KPI; les commandes annulees ne doivent pas toujours compter. |
| `order_purchase_timestamp` | string datetime | Date et heure d'achat | `2017-10-02 10:56:33` | A convertir en datetime. |
| `order_approved_at` | string datetime | Date d'approbation du paiement | `2017-10-02 11:07:15` | Quelques valeurs manquantes. |
| `order_delivered_carrier_date` | string datetime | Date de remise au transporteur | `2017-10-04 19:55:00` | Manquant si commande non expediee. |
| `order_delivered_customer_date` | string datetime | Date de livraison client | `2017-10-10 21:25:13` | Manquant si commande non livree. |
| `order_estimated_delivery_date` | string datetime | Date de livraison estimee | `2017-10-18 00:00:00` | Base pour calculer les retards. |

### order_items

| Colonne | Type brut | Signification | Exemple | Probleme potentiel |
| --- | --- | --- | --- | --- |
| `order_id` | string | Identifiant de commande | `00010242fe8c5a6d1ba2dd792cb16214` | Plusieurs lignes possibles par commande. |
| `order_item_id` | integer | Numero de ligne dans la commande | `1` | Cle composite avec `order_id`. |
| `product_id` | string | Identifiant produit | `4244733e06e7ecb4970a6e2683c13e61` | A joindre avec `products`. |
| `seller_id` | string | Identifiant vendeur | `48436dade18ac8b2bce089ec2a041202` | A joindre avec `sellers`. |
| `shipping_limit_date` | string datetime | Date limite d'expedition vendeur | `2017-09-19 09:45:35` | A convertir en datetime. |
| `price` | float | Prix de la ligne produit | `58.9` | Base du chiffre d'affaires; ne pas dupliquer via mauvaises jointures. |
| `freight_value` | float | Frais de livraison de la ligne | `13.29` | Peut etre additionne separement du CA produit. |

### customers

| Colonne | Type brut | Signification | Exemple | Probleme potentiel |
| --- | --- | --- | --- | --- |
| `customer_id` | string | Identifiant client de commande | `06b8999e2fba1a1fbc88172c00ba8bc7` | Cle de jointure avec `orders`. |
| `customer_unique_id` | string | Identifiant unique du client reel | `861eff4711a542e4b93843c6dd7febb0` | Cle a utiliser pour RFM et fidelite. |
| `customer_zip_code_prefix` | integer | Prefixe postal client | `14409` | Peut etre joint a `geolocation` apres aggregation. |
| `customer_city` | string | Ville client | `franca` | Orthographe et accents potentiellement variables. |
| `customer_state` | string | Etat client | `SP` | Utile pour analyses geographiques. |

### products

| Colonne | Type brut | Signification | Exemple | Probleme potentiel |
| --- | --- | --- | --- | --- |
| `product_id` | string | Identifiant produit | `1e9e8ef04dbcff4541ed26657ea517e5` | Cle unique produit. |
| `product_category_name` | string | Categorie produit en portugais | `perfumaria` | 610 valeurs manquantes; traduire avec `category_translation`. |
| `product_name_lenght` | float | Longueur du nom produit | `40.0` | Nom de colonne mal orthographie dans le dataset. |
| `product_description_lenght` | float | Longueur de description produit | `287.0` | Nom de colonne mal orthographie dans le dataset. |
| `product_photos_qty` | float | Nombre de photos produit | `1.0` | Manquant pour certains produits. |
| `product_weight_g` | float | Poids produit en grammes | `225.0` | 2 valeurs manquantes. |
| `product_length_cm` | float | Longueur produit en cm | `16.0` | 2 valeurs manquantes. |
| `product_height_cm` | float | Hauteur produit en cm | `10.0` | 2 valeurs manquantes. |
| `product_width_cm` | float | Largeur produit en cm | `14.0` | 2 valeurs manquantes. |

### sellers

| Colonne | Type brut | Signification | Exemple | Probleme potentiel |
| --- | --- | --- | --- | --- |
| `seller_id` | string | Identifiant vendeur | `3442f8959a84dea7ee197c632cb2df15` | Cle unique vendeur. |
| `seller_zip_code_prefix` | integer | Prefixe postal vendeur | `13023` | Peut etre joint a `geolocation` apres aggregation. |
| `seller_city` | string | Ville vendeur | `campinas` | Valeurs texte a standardiser si necessaire. |
| `seller_state` | string | Etat vendeur | `SP` | Utile pour performance par region vendeur. |

### payments

| Colonne | Type brut | Signification | Exemple | Probleme potentiel |
| --- | --- | --- | --- | --- |
| `order_id` | string | Identifiant de commande | `b81ef226f3fe1789b1e8b2acac839d17` | Plusieurs paiements possibles par commande. |
| `payment_sequential` | integer | Numero du paiement pour la commande | `1` | Cle composite avec `order_id`. |
| `payment_type` | string | Moyen de paiement | `credit_card` | Peut contenir plusieurs moyens pour une commande. |
| `payment_installments` | integer | Nombre d'echeances | `8` | A analyser selon type de paiement. |
| `payment_value` | float | Montant du paiement | `99.33` | Agreger par commande avant jointure avec lignes produits. |

### reviews

| Colonne | Type brut | Signification | Exemple | Probleme potentiel |
| --- | --- | --- | --- | --- |
| `review_id` | string | Identifiant d'avis | `7bc2406110b926393aa56f80a40eba40` | Pas strictement unique dans les donnees. |
| `order_id` | string | Identifiant de commande evaluee | `73fc7af87114b39712e6da79b0a377eb` | Plusieurs avis possibles par commande. |
| `review_score` | integer | Note client de 1 a 5 | `4` | KPI satisfaction principal. |
| `review_comment_title` | string | Titre du commentaire | vide | Tres souvent manquant. |
| `review_comment_message` | string | Message du commentaire | vide | Souvent manquant; champs texte avec retours a la ligne possibles. |
| `review_creation_date` | string datetime | Date de creation de l'avis | `2018-01-18 00:00:00` | A convertir en datetime. |
| `review_answer_timestamp` | string datetime | Date de reponse a l'avis | `2018-01-18 21:46:59` | A convertir en datetime. |

### geolocation

| Colonne | Type brut | Signification | Exemple | Probleme potentiel |
| --- | --- | --- | --- | --- |
| `geolocation_zip_code_prefix` | integer | Prefixe postal | `1037` | Plusieurs lignes par prefixe postal. |
| `geolocation_lat` | float | Latitude | `-23.545621` | A agreger avant jointure. |
| `geolocation_lng` | float | Longitude | `-46.639292` | A agreger avant jointure. |
| `geolocation_city` | string | Ville | `sao paulo` | Variantes de noms possibles. |
| `geolocation_state` | string | Etat | `SP` | Utile pour cartographie. |

### category_translation

| Colonne | Type brut | Signification | Exemple | Probleme potentiel |
| --- | --- | --- | --- | --- |
| `product_category_name` | string | Categorie produit en portugais | `beleza_saude` | Cle de jointure avec `products`. |
| `product_category_name_english` | string | Traduction anglaise de la categorie | `health_beauty` | 71 traductions pour 73 categories produits observees. |
