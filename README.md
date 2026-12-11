# BottleNeck — Pilotage de la performance commerciale

Projet OpenClassrooms P9 : comparer les solutions d’accès aux données, préparer la base BottleNeck et construire un tableau de bord opérationnel avec des recommandations commerciales.

## Livrables du dépôt

- `deliverables/Bell_Steve_1_rapport_122026.pdf` — rapport d’analyse prêt à relire.
- `deliverables/Bell_Steve_1_rapport_122026.docx` — version modifiable du rapport.
- `powerbi/p9PowerBi.pbix` — rapport Power BI Desktop.
- `dashboard/index.html` — version HTML interactive complémentaire, alimentée par les fichiers générés.
- `powerbi/Mesures_DAX.dax` — mesures du modèle, avec variantes texte réservées aux cartes.
- `powerbi/Requete_FactPerformance.m` — requête Power Query pour l’import ODBC SQLite.
- `data/processed/` — tables CSV préparées pour le modèle et l’analyse.

Le rapport Power BI comporte les pages **Vue générale**, **Produits & segments** et **Prix, stocks & promotions**. La version HTML est un prototype distinct avec quatre vues. Pour la remise OpenClassrooms, le fichier `.pbix` doit rester la version de référence.

La mission demande au moins trois recommandations business dans le tableau de bord. Avant la remise, vérifier dans le PBIX que la page **Vue générale** affiche clairement les recommandations sur le portefeuille Vin, le développement progressif du sans alcool et l’évaluation des promotions par test contrôlé. Sur **Produits & segments**, un Top 10 est présent; un Bottom 10 permettrait aussi de repérer les références à examiner. Sur **Prix, stocks & promotions**, garder `month_label` trié par `month_key` et, si la couverture est affichée, la nommer « couverture indicative » : le stock est un instantané de fin de mois et ne permet pas de calculer une rotation comptable fondée sur le stock moyen. Le champ de taxe indique un statut, pas un taux de TVA; ne pas présenter le CA comme HT sans règle de taxe validée. Les mêmes recommandations et limites sont détaillées dans le rapport et dans le prototype HTML.

## Régénérer les données et le rapport

Python 3.10 ou plus récent suffit pour préparer les fichiers. Depuis la racine du dépôt :

```bash
python -m pip install -r requirements.txt
python scripts/prepare_data.py
python scripts/build_report.py
```

La génération du PDF requiert LibreOffice. Le script détecte `soffice` dans le `PATH` ainsi que les emplacements habituels sous Windows. Si LibreOffice est installé ailleurs, indique son exécutable dans PowerShell :

```powershell
$env:SOFFICE_PATH = "C:\Program Files\LibreOffice\program\soffice.exe"
python scripts/build_report.py
```

Le script lit `data/source/Bottleneck.db`, conserve la période du 1er octobre 2022 au 30 septembre 2023 et régénère les tables de faits, les dimensions date et produit, le JSON de synthèse, le jeu de données JavaScript du tableau HTML et le rapport PDF/DOCX. Les deux fichiers JSON/JavaScript sont des sorties générées et ne sont pas suivis dans Git.

## Ouvrir la version HTML

Depuis la racine du dépôt, exécuter d’abord `python scripts/prepare_data.py`, puis lancer :

```bash
python -m http.server 8000
```

Ouvrir ensuite `http://localhost:8000/dashboard/`. Les filtres de période et de segment pilotent les vues de la version HTML.

## Publier le tableau HTML

Le workflow `.github/workflows/pages.yml` régénère `dashboard/data.js` à partir de la base SQLite, puis publie le contenu du dossier `dashboard/` avec GitHub Pages. Il se lance après un changement pertinent sur `main` ou manuellement depuis l’onglet **Actions**. Pour le premier déploiement, sélectionner **GitHub Actions** comme source dans **Settings > Pages**. Le site sera public, car le dépôt est public; toute personne ayant son URL pourra consulter le tableau et les données qu’il charge.

## Actualiser le rapport Power BI

Le modèle utilise une table de faits au grain SKU-mois, reliée à `DimProduct` par `SKU` et à `DimDate` par `Date`. Pour une actualisation directe depuis SQLite :

1. Installer un pilote ODBC SQLite 64 bits et créer un DSN nommé `Bottleneck` pointant vers `data/source/Bottleneck.db`.
2. Ouvrir `powerbi/p9PowerBi.pbix` dans Power BI Desktop et vérifier les paramètres de source de données.
3. Utiliser `powerbi/Requete_FactPerformance.m` pour préparer la table de faits, puis les CSV préparés pour les dimensions si nécessaire.
4. Ajouter ou vérifier les mesures de `powerbi/Mesures_DAX.dax`.
5. Dans le modèle, trier `DimDate[month_label]` par `DimDate[month_key]` pour que les graphiques suivent l’ordre chronologique.
6. Après toute modification du rapport, enregistrer le PBIX dans `powerbi/p9PowerBi.pbix`.

Les mesures suffixées « affiché » utilisent `FORMAT` et renvoient du texte : les réserver aux cartes. Pour une carte qui affiche un suffixe abrégé (`K` ou `M`) ou arrondit le montant, remplacez son champ par la mesure texte correspondante dans la zone des champs du visuel : `CA promotionnel affiché`, `Marge promotionnelle affichée` ou `Stock fin de période affiché`. Ces mesures fournissent déjà les séparateurs français, les décimales voulues et, pour les montants, le symbole `€`. Garder les mesures numériques d’origine dans les graphiques, tris et calculs.

Pour la remise, nommer le fichier tableau selon la convention de l’énoncé, par exemple `Bell_Steve_2_tableau_122026.pbix`, puis placer le rapport PDF et le PBIX dans le ZIP demandé par OpenClassrooms.

## Périmètre et précautions

- Les montants utilisent les prix enregistrés; aucun taux de TVA exploitable n’est disponible pour produire un CA HT fiable.
- La marge brute calculée ne déduit pas les frais de campagne, de transport, de stockage ou les autres charges.
- Les promotions ne comprennent ni budget marketing ni groupe témoin : leur ROI causal et leur effet incrémental ne sont pas calculables avec cette base.
- Les 871 lignes Finance du 1er octobre 2023 sont exclues; le périmètre s’arrête au 30 septembre 2023.
- La copie de la base utilisée provient d’un miroir public des ressources de P9, car elle n’était pas présente dans le dossier transmis. Vérifier qu’elle correspond exactement à l’archive officielle avant le dépôt de certification.

## Sources

- Énoncé OpenClassrooms : [P9 — Améliorez les performances de l’entreprise](https://openclassrooms.edu/fr/paths/805/projects/1592/814-option-a---ameliorez-les-performances-de-l'entreprise).
- Base et documents d’appui référencés dans l’énoncé OpenClassrooms.
- Copie publique de la base : [P9 BottleNeck — dossier base_donnees](https://github.com/Paco-Humbert/P9-Performance-Commerciale-PowerBI/tree/main/base_donnees).
- Documentation Microsoft : [connecteur ODBC Power Query](https://learn.microsoft.com/power-query/connectors/odbc) et [projets Power BI Desktop](https://learn.microsoft.com/power-bi/developer/projects/projects-overview).
