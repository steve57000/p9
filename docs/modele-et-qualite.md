# Modèle de données et contrôles

## Grain et relations

Le grain d’analyse est une référence (`SKU`) par mois (`Date`). La table `Finance` fournit le prix de vente, le prix d’achat et le statut Web. `Sales` et `Promo` s’y rattachent avec une clé produit-mois. `Web` porte les attributs de catalogue et se rattache à `Finance` par `SKU`.

| Table | Grain | Clé de rapprochement | Champs utilisés |
|---|---|---|---|
| Finance | SKU-mois | `Key_Finance` | Date, SKU, Price, Purchase_Price, Onsale_Web |
| Sales | SKU-mois | `Key_Sales` | Sales, Orders, Stock |
| Promo | SKU-mois promotionné | `Key_Promo` | Start_Date, End_Date, Sales_Offer, Price_Offer |
| Web | SKU | SKU | Segment, Product_type, Post_title, Contenance, Post_status |

La clé de `Sales` et celle de `Promo` correspondent à `Finance.Key_Finance`. Les données sont rapprochées par jointures gauche depuis `Finance` pour conserver les mois sans ligne de vente. Le SKU Finance est stocké sous forme de texte alors que le SKU Web est numérique; le rapprochement doit normaliser cette différence de type.

## Règles de calcul

- **Unités vendues** = `Sales` + `Sales_Offer`.
- **CA enregistré** = `Sales × Price` + `Sales_Offer × Price_Offer`.
- **Marge brute calculée** = `Sales × (Price − Purchase_Price)` + `Sales_Offer × (Price_Offer − Purchase_Price)`.
- **Taux de marge brute** = marge brute calculée / CA enregistré.
- **Remise observée** = `Sales_Offer × (Price − Price_Offer)`.
- **Couverture indicative (mois)** = stock à la dernière date du contexte / moyenne des unités vendues par mois dans la période sélectionnée. Pour une sélection d’un seul mois, le dénominateur est celui du mois. Ce ratio est un indicateur simple, pas une rotation comptable fondée sur le stock moyen.

Dans `DimDate`, `month_label` doit être trié par `month_key` (format AAAAMM) pour conserver l’ordre chronologique dans Power BI. La table de dates contient une ligne par mois, au premier jour du mois.

Les champs numériques utilisant une virgule décimale sont convertis en nombres. Les dates de la table Web au format jour-mois-année sont normalisées. Une quantité `Orders` vide reste manquante; elle n’est pas remplacée par zéro. Une ligne `Sales` absente est comptée comme zéro vente pour les agrégats, tout en conservant un indicateur de présence afin de rendre cette hypothèse visible.

## Contrôles effectués

| Contrôle | Constat | Traitement |
|---|---:|---|
| Clés Finance dans la période | 10 452 lignes, 871 SKU × 12 mois | Grain conservé |
| Finance hors période | 871 lignes au 01/10/2023 | Exclues; l’énoncé s’arrête au 30/09/2023 |
| Correspondances Sales dans la période | 8 803 clés sur 8 803 lignes de vente dans la période | Jointure par clé produit-mois |
| Lignes Finance sans ligne Sales | 1 649 (15,8 %) | Ventes agrégées à zéro et indicateur conservé |
| Lignes Promo | 698 | Les 698 clés correspondent à Finance |
| SKU sans fiche Web | 110 sur 871 SKU Finance | Segment « Non renseigné »; aucune vente sur la période pour ces 110 SKU |
| `Orders` vide | 5 989 sur 9 564 lignes Sales source (62,6 %) | Exclu des KPI de commande |
| Note moyenne Web vide | 183 fiches sur 761 | Non utilisée comme KPI principal |
| `Onsale_Web` hors 0/1 | 1 valeur égale à 4, SKU 7087, juin 2023 | Anomalie à corriger à la source |
| Champagne classé dans « Spiritueux » | 28 fiches Web | Revoir la taxonomie produit |
| Dictionnaire Promo | Les descriptions de `Sales_Offer` et `Price_Offer` sont inversées | `Sales_Offer` traité comme unités; `Price_Offer` comme prix remisé, selon les types et valeurs observés |

## Limites d’interprétation

Les prix de vente ne sont pas explicitement indiqués HT ou TTC; le CA est donc libellé « CA enregistré ». La marge brute est une marge produit simplifiée sans coûts indirects. Le champ `Orders` est trop incomplet pour établir un volume de réapprovisionnement fiable. Le stock est un instantané en fin de mois; une valeur nulle après ventes signale une situation à examiner mais ne prouve pas une rupture en cours de mois.

Les périodes de promotion ne couvrent que novembre 2022, décembre 2022 et septembre 2023. Sans budget marketing, fréquentation, période témoin ou comparaison saisonnière robuste, la base permet de décrire le prix, les volumes et la marge observés, mais pas de mesurer un ROI causal.
