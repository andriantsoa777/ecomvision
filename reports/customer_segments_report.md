# EcomVision - Rapport segments marketing RFM

Ce rapport resume les segments marketing construits a partir des scores RFM.

## Logique de scoring

- `r_score` : score Recency de 1 a 5. Plus le client est recent, plus le score est eleve.
- `f_score` : score Frequency de 1 a 5. Plus le client commande souvent, plus le score est eleve.
- `m_score` : score Monetary de 1 a 5. Plus le client genere de CA, plus le score est eleve.
- `rfm_score` : concatenation de R, F et M, par exemple 555.

## Controles

| controle | statut | detail |
| --- | --- | --- |
| Granularite client | OK | La table segmentee garde 1 ligne par customer_unique_id. |
| Nombre de clients conserve | OK | segments=94,989, rfm=94,989 |
| Scores R entre 1 et 5 | OK | Recency est scoree en inverse : plus recent = meilleur score. |
| Scores F entre 1 et 5 | OK | Frequency elevee = meilleur score. |
| Scores M entre 1 et 5 | OK | Monetary eleve = meilleur score. |
| Segments renseignes | OK | Tous les clients ont un segment marketing. |
| Actions renseignees | OK | Chaque segment a une action recommandee. |

## Synthese par segment

| segment | customers | customer_share_pct | revenue | revenue_share_pct | avg_recency | avg_frequency | avg_monetary | avg_order_value | recommended_action |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Nouveaux | 36762 | 38.70 | 5,161,204.32 | 38.24 | 95.58 | 1.00 | 140.40 | 140.40 | Sequence de bienvenue et incitation au second achat. |
| A risque | 15081 | 15.88 | 4,170,893.81 | 30.90 | 399.49 | 1.07 | 276.57 | 267.63 | Campagne de reactivation personnalisee. |
| Prometteurs | 7377 | 7.77 | 1,889,360.59 | 14.00 | 225.05 | 1.05 | 256.12 | 247.35 | Offre de decouverte et recommandation personnalisee. |
| Standards | 26402 | 27.79 | 1,597,868.71 | 11.84 | 302.15 | 1.00 | 60.52 | 60.50 | Animation marketing standard et suivi de l'evolution RFM. |
| VIP | 953 | 1.00 | 311,657.84 | 2.31 | 93.58 | 2.19 | 327.03 | 150.73 | Recompense, acces prioritaire, offre premium. |
| Perdus | 7871 | 8.29 | 310,970.42 | 2.30 | 479.37 | 1.00 | 39.51 | 39.51 | Derniere offre ou exclusion des campagnes couteuses. |
| Fideles | 543 | 0.57 | 54,452.74 | 0.40 | 161.81 | 2.03 | 100.28 | 49.56 | Bundles ou offres pour augmenter le panier moyen. |
