# Bottleneck — Pilotage de la performance commerciale

Projet OpenClassrooms P9 : préparer les données BottleNeck, documenter la méthode d’accès et fournir un tableau de bord de pilotage avec des recommandations commerciales.

## Livrables

- `deliverables/Bell_Steve_1_rapport_122026.pdf` — rapport documenté sur les modes d’accès, les données, les KPI et les recommandations.
- `deliverables/Bell_Steve_1_rapport_122026.docx` — version modifiable du rapport.
- `dashboard/index.html` — tableau de bord interactif; ses données sont générées par le script de préparation.
- `powerbi/Mesures_DAX.dax` et `powerbi/Requete_FactPerformance.m` — mesures et requête de préparation pour la réalisation du rapport dans Power BI Desktop.
- `data/processed/` — tables nettoyées et agrégats utilisés par les visuels.

## Reproduire les exports

Python 3.10 ou plus récent suffit pour préparer les fichiers CSV et le jeu de données du tableau de bord. Pour régénérer aussi le rapport, installer les dépendances :

```bash
python -m pip install -r requirements.txt
python scripts/prepare_data.py
python scripts/build_report.py
```

La génération du PDF requiert aussi LibreOffice. Le script détecte automatiquement son emplacement habituel sous Windows et cherche `soffice` dans le `PATH`.

Si LibreOffice est installé dans un autre dossier, indique son exécutable avant de lancer le script :

```powershell
$env:SOFFICE_PATH = "C:\Program Files\LibreOffice\program\soffice.exe"
python scripts/build_report.py
```

Le script lit `data/source/Bottleneck.db`, garde les mois du 1er octobre 2022 au 30 septembre 2023 et produit les tables de faits, les dimensions date et produit, puis les données du tableau de bord.

## Ouvrir le tableau de bord

Depuis la racine du dépôt :

```bash
python -m http.server 8000
```

Après avoir exécuté `python scripts/prepare_data.py`, ouvrir `http://localhost:8000/dashboard/` dans un navigateur. Les filtres de période et de segment pilotent les pages « Vue générale », « Marchés & produits », « Prix & stocks » et « Promotions ».

## Préparer la version Power BI

Power BI Desktop n’est pas disponible dans l’environnement Linux qui a servi à produire ce dépôt. Le tableau HTML constitue donc la démonstration interactive immédiate; les mesures DAX, les règles de préparation et le modèle cible sont fournis pour finaliser le `.pbix` dans Power BI Desktop.

Pour connecter directement Power BI à la base SQLite, installer un pilote ODBC SQLite 64 bits, créer un DSN nommé `Bottleneck` pointant vers `data/source/Bottleneck.db`, puis utiliser la requête M de `powerbi/Requete_FactPerformance.m`. Créer les relations décrites dans `docs/modele-et-qualite.md`, ajouter les mesures de `powerbi/Mesures_DAX.dax`, puis enregistrer le rapport sous `Bell_Steve_2_tableau_122026.pbix`.

Le mode d’import avec Power Query est adapté au volume de cet export. En production, la base SQLite locale devrait être remplacée par une base SQL centralisée et un rafraîchissement planifié via une passerelle si les équipes consomment le rapport dans le service Power BI.

## Périmètre et précautions

- Les montants sont calculés aux prix saisis dans la base; aucun taux de TVA n’est disponible pour produire un CA HT fiable.
- La marge brute calculée ne déduit pas les frais de campagne, de transport, de stockage ou les autres charges.
- Les promotions ne contiennent ni coût marketing ni groupe témoin : leur ROI et leur effet incrémental ne sont pas calculables avec cette base.
- Les lignes Finance datées du 1er octobre 2023 sont exclues, conformément à la période annoncée dans la mission.
- La base source n’était pas jointe aux fichiers de travail transmis. La copie de travail a été récupérée depuis un miroir public des ressources de P9 et doit être remplacée par l’archive officielle si son contenu diffère.

## Sources

- Énoncé OpenClassrooms : [P9 — Améliorez les performances de l’entreprise](https://openclassrooms.edu/fr/paths/805/projects/1592/814-option-a---ameliorez-les-performances-de-l'entreprise).
- Base et documents d’appui référencés dans l’énoncé OpenClassrooms.
- Copie publique de la base utilisée pour reproduire le schéma et les analyses : [P9 BottleNeck — dossier base_donnees](https://github.com/Paco-Humbert/P9-Performance-Commerciale-PowerBI/tree/main/base_donnees).
- Documentation Microsoft : [connecteur ODBC Power Query](https://learn.microsoft.com/power-query/connectors/odbc) et [projets Power BI Desktop](https://learn.microsoft.com/power-bi/developer/projects/projects-overview).
