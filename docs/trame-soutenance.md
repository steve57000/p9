# Trame de soutenance — 15 minutes

## Ouverture — besoin et choix de méthode (2 min)

« Bottleneck avait les données réunies dans une base, mais les équipes n’avaient pas de lecture commune de la performance. J’ai construit une chaîne d’import simple à rafraîchir, puis un tableau de bord par décision : synthèse, produits, prix et stocks, promotions. »

Présenter les trois options étudiées : connexion à la base, extraction CSV et préparation ETL. Pour la base fournie, recommander l’import avec Power Query et un modèle en étoile; une base SQL centralisée est la cible si l’usage devient multi-utilisateur ou si les volumes augmentent.

## Démonstration du tableau de bord (6 min)

1. **Vue générale** : modifier les filtres de période et de segment; lire CA enregistré, marge brute calculée et unités vendues.
2. **Marchés & produits** : montrer que le segment Vin réalise 79,8 % du CA; isoler la gamme sans alcool, qui représente 2,2 % du CA avec 54,0 % de marge brute.
3. **Prix & stocks** : suivre le coût d’achat moyen par SKU; il progresse de 7,0 % entre octobre 2022 et septembre 2023. Signaler les 57 fins de mois où le stock est nul malgré des ventes.
4. **Promotions** : lire la part des unités remisées, la remise observée et la marge par unité. Dire explicitement que l’effet incrémental et le ROI ne sont pas mesurables sans témoin et coûts de campagne.

## Recommandations (4 min)

1. Protéger les meilleures références Vin avec des seuils de couverture et une revue de marge mensuelle.
2. Développer le sans alcool par tests progressifs sur les SKU les plus contributrices, en suivant CA, marge et réachat.
3. Exiger une mesure incrémentale avant de généraliser une promotion; comparer à un groupe témoin et suivre la marge après remise.
4. Mettre une alerte de hausse de coût par SKU et traiter les anomalies de taxonomie et de statut Web.

## Conclusion et mise à jour (3 min)

Décrire le rafraîchissement : mettre à jour la base source, lancer la préparation Power Query, actualiser le modèle, contrôler la période et les anomalies, puis publier la nouvelle version. En production, planifier une actualisation sur une base centralisée via une passerelle et attribuer des droits par équipe.

## Questions probables

- **Les nouveaux produits sont-ils normalisés ?** Les SKU sont uniques; toutefois, 28 champagnes sont classés dans « Spiritueux », 110 SKU financiers n’ont pas de fiche Web et une valeur `Onsale_Web=4` est à corriger.
- **Quels segments sont les plus prolifiques ?** Vin pour le CA et la marge absolue; Sans Alcool pour le taux de marge observé, mais sa part de CA reste modeste.
- **La promotion dynamise-t-elle les ventes ?** Les promotions génèrent 5,5 k unités et 7,3 % du CA observé; elles ont une marge inférieure. Sans groupe témoin, il est impossible d’attribuer l’écart de volume à la promotion.
- **La hausse de février est-elle généralisée ?** Le coût moyen simple progresse de 1,0 % de janvier à février; 53 SKU augmentent, 6 diminuent et 812 restent stables. Cela ressemble à des hausses concentrées plutôt qu’à une hausse uniforme.
- **Pourquoi ne pas afficher le CA HT ?** Le taux ou le montant de TVA n’est pas fourni dans les champs exploitables; produire un CA HT nécessiterait de confirmer les règles de taxe.
