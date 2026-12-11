# Trame de soutenance — 15 minutes

## Ouverture — besoin et choix de méthode (2 min)

« Bottleneck avait les données réunies dans une base, mais les équipes n’avaient pas de lecture commune de la performance. J’ai construit une chaîne d’import reproductible et un tableau de bord organisé autour des décisions commerciales. »

Présenter les trois solutions étudiées : connexion directe, extraction CSV et ETL avec Power Query. Pour l’export annuel fourni, recommander l’import avec Power Query et un modèle en étoile. Si l’usage devient multi-utilisateur, proposer une base SQL centralisée et une actualisation planifiée.

## Démonstration du tableau de bord (6 min)

1. **Vue générale** : modifier les filtres Année et Segment; lire le CA enregistré, la marge brute, le taux de marge et les unités vendues. Présenter les trois recommandations affichées sur cette page : protéger les références Vin, développer progressivement la gamme sans alcool et mesurer l’effet incrémental des promotions avec un test contrôlé.
2. **Produits & segments** : montrer que le segment Vin réalise 79,8 % du CA; isoler la gamme sans alcool, qui représente 2,2 % du CA avec 54,0 % de marge brute observée. Parcourir le Top 10 et le détail des références.
3. **Prix, stocks & promotions** : suivre le prix d’achat moyen, sa variation mensuelle, le stock de fin de mois et les résultats promotionnels. Le prix d’achat moyen progresse de 7,0 % entre octobre 2022 et septembre 2023; signaler les 57 couples SKU-mois où le stock final est nul malgré des ventes, répartis sur 42 SKU. Les promotions sont observées en novembre, décembre et septembre. Leur effet incrémental et leur ROI ne sont pas mesurables sans témoin et coûts de campagne.

## Recommandations (4 min)

1. Protéger les meilleures références Vin avec des seuils de couverture et une revue mensuelle de la marge.
2. Développer le sans alcool par tests progressifs sur les SKU les plus contributrices, en suivant le CA, la marge, le réachat et la disponibilité.
3. Tester l’effet incrémental des promotions avec un groupe témoin avant de généraliser une campagne.
4. Mettre une alerte de hausse de coût par SKU et corriger les anomalies de taxonomie et de statut Web.

## Conclusion et mise à jour (3 min)

Décrire le rafraîchissement : mettre à jour la base source, lancer la préparation Power Query, actualiser le modèle, contrôler la période et les anomalies, puis enregistrer ou publier la nouvelle version. En production, planifier une actualisation sur une base centralisée via une passerelle et attribuer des droits par équipe.

## Questions probables

- **Les nouveaux produits sont-ils normalisés ?** Les SKU sont uniques; toutefois, 28 champagnes sont classés dans « Spiritueux », 110 SKU financiers n’ont pas de fiche Web et une valeur `Onsale_Web=4` est à corriger.
- **Quels segments sont les plus prolifiques ?** Vin pour le CA et la marge absolue; Sans Alcool pour le taux de marge observé, mais sa part de CA reste modeste.
- **La promotion dynamise-t-elle les ventes ?** Les promotions génèrent 5 500 unités, soit 5,9 % des unités et 7,3 % du CA observé. Leur marge brute observée est de 31,7 %, contre 47,1 % hors promotion. Sans groupe témoin, il est impossible d’attribuer l’écart de volume à la promotion.
- **La hausse de février est-elle généralisée ?** Le coût moyen simple progresse de 1,0 % de janvier à février; 53 SKU augmentent, 6 diminuent et 812 restent stables. Cela ressemble à des hausses concentrées plutôt qu’à une hausse uniforme.
- **Pourquoi ne pas afficher le CA HT ?** Le taux ou le montant de TVA n’est pas fourni dans les champs exploitables; produire un CA HT nécessiterait de confirmer les règles de taxe.
