# EcomVision - EDA business

Ce rapport priorise les conclusions business issues de l'exploration.

## Insights prioritaires

### P1 - Saisonnalite

Graphique : `reports/figures/eda_temporal_kpis.png`

Observation : Le meilleur mois complet est 2017-11 avec 1,003,862.14 de CA et 7,421 commandes.

Interpretation : Le business connait un pic fort en fin d'annee, probablement lie aux campagnes commerciales et a la saisonnalite type Black Friday.

Action : Preparer stock, vendeurs et campagnes marketing avant novembre.

### P1 - Categories fortes

Graphique : `reports/figures/eda_top_categories_revenue.png`

Observation : La categorie health_beauty est premiere avec 1,255,695.13 de CA. Les 5 premieres categories pesent 39.8% du CA.

Interpretation : Le CA est concentre sur quelques familles produit structurantes.

Action : Prioriser ces categories pour les promotions, le stock et les analyses de marge.

### P2 - Produits volume

Graphique : `reports/figures/eda_top_products_volume.png`

Observation : Le produit le plus vendu en volume est aca2eb7d00ea1a7b8ebd4e68314663af avec 527 articles vendus.

Interpretation : Quelques produits peuvent porter une part importante du volume operationnel.

Action : Surveiller les ruptures et negocier les conditions avec les vendeurs de ces produits.

### P1 - Satisfaction produit

Graphique : `reports/figures/eda_low_rated_categories.png`

Observation : La categorie office_furniture a la note moyenne la plus faible (3.49/5) parmi les categories significatives.

Interpretation : Certaines categories generent plus de friction client que la moyenne.

Action : Auditer les fiches produit, la qualite fournisseur et les delais sur ces categories.

### P2 - Geographie

Graphique : `reports/figures/eda_revenue_by_state.png`

Observation : L'etat SP domine avec 5,165,166.12 de CA, alors que RR est tres faible.

Interpretation : La demande est concentree geographiquement, avec des zones fortes et faibles.

Action : Adapter les campagnes regionales et analyser les freins dans les zones faibles.

### P2 - Villes

Graphique : `reports/figures/eda_top_cities_orders.png`

Observation : La ville la plus active est sao paulo / SP avec 15,291 commandes.

Interpretation : Les grands centres urbains concentrent une part importante de l'activite.

Action : Renforcer les offres locales et optimiser la livraison dans ces villes.

### P1 - Vendeurs

Graphique : `reports/figures/eda_top_sellers_revenue.png`

Observation : Le vendeur leader genere 229,237.63 de CA sur 1,131 commandes.

Interpretation : Une partie du CA depend fortement de quelques vendeurs.

Action : Suivre les vendeurs strategiques et securiser leur qualite de service.

### P1 - Risque vendeur

Graphique : `reports/figures/eda_seller_late_rate_review.png`

Observation : Parmi les vendeurs avec au moins 50 commandes, 54965bbe3e4f07ae045b90b0b8541f52 a un taux de retard de 30.2%.

Interpretation : Certains vendeurs combinent volume significatif et risque logistique.

Action : Mettre en place un suivi vendeur avec seuils de retard et plan correctif.

### P1 - Logistique

Graphique : `reports/figures/eda_delivery_delay_distribution.png`

Observation : Le taux de retard global sur commandes livrees est 8.1%.

Interpretation : La livraison reste un levier majeur de qualite operationnelle.

Action : Suivre le taux de retard chaque mois et traiter les zones ou vendeurs responsables.

### P1 - Retard et satisfaction

Graphique : `reports/figures/eda_delay_vs_review.png`

Observation : Les commandes en retard ont une note moyenne de 2.57/5 contre 4.29/5 pour les commandes a l'heure. Correlation delai-note : -0.27.

Interpretation : Le retard de livraison est associe a une baisse de satisfaction client.

Action : Prioriser les actions logistiques car elles impactent directement les avis clients.
