#!/usr/bin/env python3
"""Create the P9 analysis report in editable DOCX and PDF formats."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "processed" / "dashboard.json"
ASSETS = ROOT / "docs" / "assets"
OUT = ROOT / "deliverables"
DOCX_PATH = OUT / "Bell_Steve_1_rapport_122026.docx"
PDF_PATH = OUT / "Bell_Steve_1_rapport_122026.pdf"

WINE = "8F1837"
INK = "282220"
MUTED = "6E625B"
GOLD = "D7A85A"
PAPER = "F7F2EC"
LINE = "E5DBD1"
CLAY = "BD644C"


def fr_number(value, decimals=0):
    if value is None:
        return "—"
    formatted = f"{value:,.{decimals}f}"
    return formatted.replace(",", " ").replace(".", ",")


def find_soffice():
    """Find LibreOffice on PATH or in its usual Windows installation folders."""
    configured = os.environ.get("SOFFICE_PATH")
    candidates = []
    if configured:
        candidates.append(Path(configured).expanduser())

    for command in ("soffice", "soffice.exe", "soffice.com"):
        resolved = shutil.which(command)
        if resolved:
            candidates.append(Path(resolved))

    if os.name == "nt":
        for variable in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432"):
            root = os.environ.get(variable)
            if not root:
                continue
            program_files = Path(root)
            candidates.extend(program_files.glob("LibreOffice*/program/soffice.exe"))

        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            candidates.extend(
                (Path(local_app_data) / "Programs").glob("LibreOffice*/program/soffice.exe")
            )

    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)

    raise FileNotFoundError(
        "LibreOffice est installé mais son exécutable est introuvable. "
        "Ajoutez son dossier 'program' au PATH ou définissez SOFFICE_PATH, "
        "par exemple C:\\Program Files\\LibreOffice\\program\\soffice.exe."
    )


def euro(value, decimals=0):
    return f"{fr_number(value, decimals)} €"


def percent(value, decimals=1):
    return "—" if value is None else f"{fr_number(value * 100, decimals)} %"


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_margins(cell, top=90, start=110, bottom=90, end=110):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    tr_pr.append(repeat)


def style_run(run, size=10, color=INK, bold=False, font="Aptos"):
    run.font.name = font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)
    run.bold = bold
    return run


def add_text(paragraph, text, size=10, color=INK, bold=False, italic=False, font="Aptos"):
    run = paragraph.add_run(str(text))
    style_run(run, size=size, color=color, bold=bold, font=font)
    run.italic = italic
    return run


def add_body(doc, text, *, size=10, color=INK, before=0, after=6, italic=False, bold=False):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(before)
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.line_spacing = 1.14
    add_text(paragraph, text, size, color, bold, italic)
    return paragraph


def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(13 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    size = 17 if level == 1 else 12
    add_text(p, text, size, WINE if level == 1 else INK, True)
    return p


def add_bullet(doc, text, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.left_indent = Cm(0.55 + level * 0.3)
    p.paragraph_format.first_line_indent = Cm(-0.2)
    add_text(p, text, 9.5, INK)
    return p


def add_table(doc, headers, rows, widths=None, font_size=8.5):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.style = "Table Grid"
    header = table.rows[0]
    set_repeat_table_header(header)
    for index, value in enumerate(headers):
        cell = header.cells[index]
        set_cell_shading(cell, WINE)
        set_cell_margins(cell)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        add_text(p, value, font_size, "FFFFFF", True)
    for row_index, values in enumerate(rows):
        cells = table.add_row().cells
        for index, value in enumerate(values):
            cell = cells[index]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell)
            if row_index % 2 == 1:
                set_cell_shading(cell, "F8F3ED")
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05
            add_text(p, value, font_size, INK)
    if widths:
        for row in table.rows:
            for index, width in enumerate(widths):
                row.cells[index].width = Inches(width)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return table


def add_callout(doc, title, text, fill=PAPER):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    set_cell_shading(cell, fill)
    set_cell_margins(cell, top=150, start=180, bottom=150, end=180)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(4)
    add_text(p, title, 10, WINE, True)
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_after = Pt(0)
    p2.paragraph_format.line_spacing = 1.12
    add_text(p2, text, 9.5, INK)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)


def add_chart(doc, path, caption, width=6.35):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(path), width=Inches(width))
    caption_p = doc.add_paragraph()
    caption_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption_p.paragraph_format.space_after = Pt(8)
    add_text(caption_p, caption, 8, MUTED, italic=True)


def set_page_field(paragraph):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(separate)
    run._r.append(text)
    run._r.append(end)


def make_charts(data):
    ASSETS.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.titlesize": 12,
        "axes.labelcolor": "#6e625b",
        "text.color": f"#{INK}",
        "axes.edgecolor": "#d8cec4",
        "xtick.color": "#756a63",
        "ytick.color": "#756a63",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.grid": True,
        "grid.color": "#eee7df",
        "grid.linewidth": .7,
        "axes.axisbelow": True,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })
    monthly = data["monthly"]
    labels = [row["month"][5:] + "/" + row["month"][2:4] for row in monthly]
    revenue = np.array([row["revenue"] for row in monthly])
    profit = np.array([row["gross_profit"] for row in monthly])
    margin = profit / np.maximum(revenue, 1)

    fig, axes = plt.subplots(2, 1, figsize=(10, 5.5), sharex=True, gridspec_kw={"height_ratios": [1.55, 1]})
    axes[0].plot(labels, revenue / 1000, marker="o", color=f"#{WINE}", linewidth=2.6, markersize=5, label="CA enregistré")
    axes[0].plot(labels, profit / 1000, marker="o", color=f"#{GOLD}", linewidth=2.3, markersize=4, label="Marge brute calculée")
    axes[0].set_ylabel("Milliers d’euros")
    axes[0].legend(frameon=False, loc="upper left", ncol=2)
    axes[0].set_title("Ventes et marge brute mensuelles", loc="left", pad=12, fontweight="bold")
    axes[1].plot(labels, margin * 100, marker="o", color=f"#{CLAY}", linewidth=2.4, markersize=4)
    axes[1].set_ylabel("Taux de marge (%)")
    axes[1].set_ylim(0, max(55, float(margin.max() * 110)))
    axes[1].set_xticks(range(len(labels)), labels, rotation=0)
    for ax in axes:
        ax.grid(axis="y")
        ax.grid(axis="x", visible=False)
        ax.tick_params(axis="y", length=0)
        ax.tick_params(axis="x", length=0)
    fig.tight_layout(h_pad=1.1)
    path = ASSETS / "evolution-mensuelle.png"
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)

    segments = [row for row in data["segments"] if row["revenue"] > 0]
    segments.sort(key=lambda row: row["revenue"])
    fig, ax = plt.subplots(figsize=(9.4, 4.1))
    y = np.arange(len(segments))
    bars = ax.barh(y, [row["revenue"] / 1000 for row in segments], color=[f"#{WINE}" if row["segment"] == "Vin" else f"#{CLAY}" for row in segments], height=.58)
    ax.set_yticks(y, [row["segment"] for row in segments])
    ax.set_xlabel("CA enregistré (milliers d’euros)")
    ax.set_title("Poids des segments et taux de marge", loc="left", pad=12, fontweight="bold")
    ax.grid(axis="x")
    ax.grid(axis="y", visible=False)
    for bar, row in zip(bars, segments):
        ax.text(bar.get_width() + 8, bar.get_y() + bar.get_height() / 2, f"{row['revenue']/1000:.0f} k€  ·  {row['margin_rate']*100:.1f} %", va="center", fontsize=8, color=f"#{MUTED}")
    ax.set_xlim(0, max(row["revenue"] for row in segments) / 1000 * 1.47)
    ax.tick_params(axis="both", length=0)
    fig.tight_layout()
    path = ASSETS / "segments.png"
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9.4, 4.1))
    ax.plot(labels, [row["avg_purchase_price"] for row in monthly], marker="o", color=f"#{GOLD}", linewidth=2.5, label="Prix d’achat moyen")
    ax.plot(labels, [row["avg_selling_price"] for row in monthly], marker="o", color=f"#{WINE}", linewidth=2.5, label="Prix de vente moyen")
    ax.set_title("Évolution du prix moyen par SKU", loc="left", pad=12, fontweight="bold")
    ax.set_ylabel("Euros par référence")
    ax.legend(frameon=False, loc="upper left", ncol=2)
    ax.grid(axis="y")
    ax.grid(axis="x", visible=False)
    ax.tick_params(axis="both", length=0)
    fig.tight_layout()
    path = ASSETS / "prix-moyen.png"
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)

    promo_rows = data["promo_months"]
    promo_labels = [row["month"][5:] + "/" + row["month"][2:4] for row in promo_rows]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), gridspec_kw={"width_ratios": [1.35, 1]})
    axes[0].bar(promo_labels, [row["units"] for row in promo_rows], color=f"#{WINE}", width=.52)
    axes[0].set_title("Unités vendues en promotion", loc="left", fontweight="bold")
    axes[0].set_ylabel("Unités")
    axes[0].grid(axis="y")
    axes[0].grid(axis="x", visible=False)
    axes[0].tick_params(axis="both", length=0)
    labels2 = ["Hors promotion", "En promotion"]
    values = [data["average_regular_profit_per_unit"], data["average_promo_profit_per_unit"]]
    bars = axes[1].bar(labels2, values, color=[f"#{GOLD}", f"#{CLAY}"], width=.54)
    axes[1].set_title("Marge brute par unité", loc="left", fontweight="bold")
    axes[1].set_ylabel("Euros / unité")
    axes[1].grid(axis="y")
    axes[1].grid(axis="x", visible=False)
    axes[1].tick_params(axis="both", length=0)
    for bar, value in zip(bars, values):
        axes[1].text(bar.get_x() + bar.get_width()/2, bar.get_height() + .25, f"{value:.2f} €", ha="center", fontsize=8, color=f"#{MUTED}")
    fig.tight_layout(w_pad=2.2)
    path = ASSETS / "promotions.png"
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return {
        "monthly": ASSETS / "evolution-mensuelle.png",
        "segments": ASSETS / "segments.png",
        "prices": ASSETS / "prix-moyen.png",
        "promotions": ASSETS / "promotions.png",
    }


def configure_document(doc):
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.7)
    section.bottom_margin = Cm(1.6)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.0)
    styles = doc.styles
    for name in ("Normal", "List Bullet", "List Bullet 2"):
        style = styles[name]
        style.font.name = "Aptos"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Aptos")
        style.font.size = Pt(9.5 if name == "Normal" else 9)
        style.font.color.rgb = RGBColor.from_string(INK)
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    add_text(header, "BOTTLENECK  /  RAPPORT D’ANALYSE", 8, MUTED, True)
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_text(footer, "Steve Bell  ·  P9  ·  10 décembre 2026  ·  Page ", 8, MUTED)
    set_page_field(footer)


def build_report(data):
    charts = make_charts(data)
    summary = data
    segments = {row["segment"]: row for row in data["segments"]}
    wine = segments["Vin"]
    spirits = segments["Spiritueux"]
    non_alcohol = segments["Sans Alcool"]
    inventory = data["inventory"]
    quality = data["data_quality"]
    cost = data["purchase_cost_changes"]
    doc = Document()
    configure_document(doc)

    # Cover
    cover = doc.add_paragraph()
    cover.paragraph_format.space_before = Pt(58)
    add_text(cover, "BOTTLE\nNECK", 34, WINE, True, font="Georgia")
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(21)
    p.paragraph_format.space_after = Pt(9)
    add_text(p, "RAPPORT D’ANALYSE", 12, GOLD, True)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(9)
    p.paragraph_format.line_spacing = 1.08
    add_text(p, "Solutions d’accès aux données\net tableau de bord commercial", 25, INK, True, font="Georgia")
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(27)
    add_text(p, "Projet OpenClassrooms P9 · Améliorez les performances de l’entreprise", 11, MUTED)
    add_callout(doc, "Décision proposée", "Pour l’export annuel fourni, centraliser les transformations dans Power Query et importer un modèle de faits mensuel relié au catalogue et au calendrier. Le rapport suit le CA enregistré, la marge brute calculée, les prix d’achat, les stocks de fin de mois et l’effet observé des remises.")
    add_body(doc, "Périmètre des données : du 1er octobre 2022 au 30 septembre 2023. Les données d’octobre 2023 présentes dans la copie source sont exclues.", size=10, color=MUTED, before=12)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    add_text(p, "Rédigé par Steve Bell  ·  10 décembre 2026", 10, INK, True)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    add_text(p, "Document de travail — montants en euros, TVA non retraitée", 9, MUTED, italic=True)
    doc.add_page_break()

    # Executive summary
    add_heading(doc, "Synthèse décisionnelle", 1)
    add_body(doc, "La base permet de suivre 871 références financières sur 12 mois. Sur le périmètre retenu, les ventes représentent 93 633 unités et 2,412 M€ au prix enregistré; la marge brute calculée atteint 1,108 M€, soit 45,9 % du CA enregistré. Ces montants ne sont pas un CA HT ni un résultat net.")
    add_table(doc, ["Indicateur", "Résultat", "Lecture"], [
        ["CA enregistré", euro(data["revenue"]), "Prix réguliers et prix promotionnels saisis"],
        ["Marge brute calculée", euro(data["gross_profit"]), "Avant frais indirects et marketing"],
        ["Taux de marge brute", percent(data["margin_rate"]), "Marge brute / CA enregistré"],
        ["Unités vendues", fr_number(data["units"]), f"dont {fr_number(data['promo_units'])} en promotion"],
    ], widths=[1.55, 1.6, 3.6], font_size=9)
    add_heading(doc, "Trois décisions à mettre en mouvement", 2)
    add_bullet(doc, f"Protéger l’assortiment Vin : {percent(wine['revenue_share'])} du CA enregistré et {percent(wine['profit_share'])} de la marge brute viennent de ce segment.")
    add_bullet(doc, f"Développer progressivement le sans alcool : {euro(non_alcohol['revenue'])} de CA avec {percent(non_alcohol['margin_rate'])} de marge brute observée, mais seulement {percent(non_alcohol['revenue_share'])} du CA.")
    add_bullet(doc, f"Soumettre les promotions à un test d’incrément : elles pèsent {percent(data['promo_share_units'])} des unités et leur marge brute est de {percent(data['promo_margin_rate'])}, contre {percent(data['regular_margin_rate'])} hors promotion.")
    add_callout(doc, "Point de prudence", "L’export ne fournit pas de taux de TVA exploitable, de budget promotionnel ou de groupe témoin. Le rapport évite donc de présenter un CA HT ou un ROI promotionnel causal.")

    add_heading(doc, "1. Contexte et besoin", 1)
    add_body(doc, "Bottleneck veut donner aux dirigeants et responsables produits une lecture quotidienne des ventes, des marges, des achats et des stocks. La note de cadrage insiste sur le suivi des hausses fournisseurs, l’analyse de la nouvelle gamme sans alcool, la performance par portefeuille et l’évaluation des promotions.")
    add_body(doc, "Le tableau de bord doit être thématique, filtrable, lisible par des utilisateurs non techniques et permettre de suivre plusieurs KPI dans le temps. La démonstration suit une mise en situation : examiner un indicateur, isoler un segment, puis proposer une action.")

    # Methods
    add_heading(doc, "2. Choix de la solution de mise à disposition", 1)
    add_body(doc, "Les trois solutions sont comparées selon la fraîcheur, la facilité de maintenance, les contraintes de connexion et la capacité à traiter les formats hétérogènes de l’export.")
    add_table(doc, ["Solution", "Atouts", "Limites", "Avis pour Bottleneck"], [
        ["Connexion directe", "Données consultées à la source lors de l’actualisation; moins de copies manuelles.", "SQLite est un fichier; accès concurrent, chemin réseau, pilote ODBC et passerelle à gérer. La connexion dépend de la disponibilité du fichier.", "À retenir si la source devient une base SQL centralisée et administrée."],
        ["Export CSV", "Format simple, lisible et facile à partager; import natif dans Power BI.", "Photographie statique; exports répétitifs; risque de colonnes mal typées, de mauvais séparateur ou de format décimal.", "Acceptable pour une analyse ponctuelle ou un secours, pas comme chaîne durable sans automatisation."],
        ["ETL avec Power Query", "Étapes reproductibles; nettoyage des virgules décimales, dates et jointures centralisés; modèle maîtrisé.", "Le pilote ODBC et la source doivent être configurés; actualisation en service à organiser.", "Recommandation pour cet export : importer depuis SQLite via ODBC, transformer avec Power Query, charger en mode Import."],
    ], widths=[1.15, 1.75, 2.1, 1.75], font_size=8)
    add_heading(doc, "Architecture proposée", 2)
    add_bullet(doc, "Base SQLite fournie → connecteur ODBC en lecture seule → transformations Power Query → modèle en étoile dans Power BI → actualisation contrôlée.")
    add_bullet(doc, "Mode Import pour l’export annuel : le volume est limité à 10 452 lignes au grain SKU-mois, ce qui facilite la navigation et découple l’analyse de la base pendant la lecture.")
    add_bullet(doc, "Pour la production, remplacer le fichier SQLite local par une base SQL partagée. Configurer une passerelle si le rapport est publié dans Power BI Service, un compte de lecture dédié et une actualisation après chaque mise à jour des données.")
    add_callout(doc, "Solution de repli", "Si l’accès ODBC ne peut pas être administré sur le poste, générer des exports CSV normalisés depuis la même requête et les importer par Power Query. Le nettoyage doit rester documenté et automatisé pour éviter les fichiers manuels divergents.")

    # Data model and quality
    add_heading(doc, "3. Modèle de données et qualité", 1)
    add_body(doc, "Le grain retenu est une référence par mois. La table Finance sert de socle; Sales et Promo s’y rattachent par une clé produit-mois. Web apporte les attributs de catalogue. Le calendrier contient un enregistrement par mois.")
    add_table(doc, ["Table", "Grain / rôle", "Relation cible"], [
        ["FactPerformance", "Finance jointe à Sales et Promo, une ligne par SKU-mois", "Clé produit-mois"],
        ["DimProduct", "Une ligne par SKU, segment, type, titre, contenance", "1 → * vers FactPerformance[SKU]"],
        ["DimDate", "Une ligne par premier jour du mois", "1 → * vers FactPerformance[Date]"],
    ], widths=[1.35, 3.15, 2.2], font_size=8.5)
    add_body(doc, "Règles de calcul : unités = ventes normales + ventes en promotion; CA = unités normales × prix + unités promotionnelles × prix remisé; marge brute calculée = CA − coût d’achat associé aux unités. Les prix et notes décimaux avec virgule sont convertis avant agrégation.")
    add_table(doc, ["Contrôle", "Constat", "Conséquence"], [
        ["Période source", "871 lignes Finance au 01/10/2023", "Exclues du périmètre qui se termine au 30/09/2023."],
        ["Lignes Sales absentes", "1 649 des 10 452 SKU-mois", "Agrégées comme zéro vente, avec un indicateur distinct; valider cette convention avec Nicolas."],
        ["Commandes fournisseur", "5 989/9 564 lignes Sales sans Orders", "Ne pas présenter de total de commandes comme complet."],
        ["Référentiel produit", "110 SKU Finance sans fiche Web; aucune vente observée pour ces SKU", "Conserver « Non renseigné » plutôt que les supprimer."],
        ["Classement", "28 produits Champagne sous le segment Spiritueux", "Revoir la taxonomie pour fiabiliser les comparaisons de segments."],
        ["Statut Web", "Une valeur Onsale_Web = 4, SKU 7087, juin 2023", "Anomalie à corriger à la source."],
        ["Dictionnaire Promo", "Descriptions de Sales_Offer et Price_Offer inversées", "Valeurs observées : Sales_Offer = unités; Price_Offer = prix remisé."],
    ], widths=[1.35, 2.65, 2.7], font_size=8)
    add_body(doc, "La copie contient 761 références Web. Les dates de la table Web sont au format jour-mois-année et les SKU Web sont numériques alors que les SKU Finance sont textuels. La jointure normalise les types. Le prix d’achat moyen est une moyenne simple par SKU, car la quantité Orders est trop incomplète pour calculer une moyenne pondérée fiable.", size=9, color=MUTED)

    # KPI
    add_heading(doc, "4. KPI proposés", 1)
    add_table(doc, ["KPI", "Calcul", "Décision associée / précaution"], [
        ["CA enregistré", "Ventes normales × Price + ventes remisées × Price_Offer", "Lire le niveau de ventes; statut TVA non documenté."],
        ["Marge brute calculée", "CA − unités × Purchase_Price", "Prioriser les références contributrices; ne comprend pas les autres charges."],
        ["Taux de marge brute", "Marge brute / CA", "Repérer une compression; comparer à mix et période identiques."],
        ["Unités vendues", "Sales + Sales_Offer", "Suivre la demande par mois et segment."],
        ["Coût d’achat moyen par SKU", "Moyenne des Purchase_Price du mois", "Moyenne simple, pas pondérée par Orders."],
        ["Stock de fin de mois", "Somme Stock sur les lignes renseignées du mois", "Instantané de fin de mois; couverture indicative = stock / ventes du mois."],
        ["Part promotionnelle des unités", "Sales_Offer / unités vendues", "Descriptif; ne mesure pas l’incrément causé par la promotion."],
        ["Remise observée", "Sales_Offer × (Price − Price_Offer)", "Montant théorique de remise; le coût de campagne est absent."],
    ], widths=[1.4, 2.7, 2.7], font_size=8)

    # Findings
    add_heading(doc, "5. Résultats observés", 1)
    add_heading(doc, "5.1 Ventes et marge", 2)
    add_body(doc, f"Le CA enregistré atteint {euro(data['revenue'])} pour {fr_number(data['units'])} unités. La marge brute calculée est de {euro(data['gross_profit'])}, soit {percent(data['margin_rate'])}. Le mois de décembre 2022 est le plus élevé, à {euro(max(data['monthly'], key=lambda row: row['revenue'])['revenue'])}. Le CA recule de 80,2 % entre décembre et janvier, puis remonte au printemps et rebondit de 78,0 % entre août et septembre. Ces variations doivent être relues avec le calendrier commercial et les promotions.")
    add_chart(doc, charts["monthly"], "Figure 1 — évolution mensuelle du CA enregistré, de la marge brute calculée et du taux de marge.")
    add_heading(doc, "5.2 Segments et gamme sans alcool", 2)
    add_body(doc, f"Le segment Vin représente {euro(wine['revenue'])}, soit {percent(wine['revenue_share'])} du CA, et {percent(wine['profit_share'])} de la marge brute. Le segment Spiritueux réalise {euro(spirits['revenue'])} avec {percent(spirits['margin_rate'])} de marge. La gamme Sans Alcool compte 47 SKU; ses premières ventes sont observées en mai 2023. Elle atteint {euro(non_alcohol['revenue'])} et {percent(non_alcohol['margin_rate'])} de marge brute, pour {percent(non_alcohol['revenue_share'])} du CA. Le CA mensuel de cette gamme progresse de mai à août, puis baisse en septembre; cinq mois ne suffisent pas à établir une tendance durable.")
    add_chart(doc, charts["segments"], "Figure 2 — CA enregistré par segment et taux de marge brute calculée.")
    add_heading(doc, "5.3 Évolution des prix d’achat", 2)
    add_body(doc, f"Le prix d’achat moyen simple passe de {euro(data['monthly'][0]['avg_purchase_price'], 2)} en octobre 2022 à {euro(data['monthly'][-1]['avg_purchase_price'], 2)} en septembre 2023, soit {percent(cost['period_mean_change_pct'])}. Entre janvier et février, la moyenne augmente de {percent(cost['feb_mean_change_pct'])}; {cost['increased']} SKU augmentent, {cost['decreased']} baissent et {cost['unchanged']} restent stables. La hausse de février est donc concentrée, et non généralisée dans la moyenne des références.")
    add_chart(doc, charts["prices"], "Figure 3 — moyennes simples des prix de vente et d’achat sur les références financières du mois.")
    add_heading(doc, "5.4 Promotions", 2)
    add_body(doc, f"Les promotions représentent {fr_number(data['promo_units'])} unités, soit {percent(data['promo_share_units'])} des unités et {percent(data['promo_share_revenue'])} du CA. Le taux de marge brute observé sur les ventes remisées est de {percent(data['promo_margin_rate'])}, contre {percent(data['regular_margin_rate'])} hors promotion. La marge brute moyenne par unité est de {euro(data['average_promo_profit_per_unit'], 2)} en promotion et {euro(data['average_regular_profit_per_unit'], 2)} hors promotion. La remise pondérée représente {percent(data['promo_discount_rate'])}, soit {euro(data['promo_discount_value'])} d’écart avec le prix courant des unités remisées.")
    add_chart(doc, charts["promotions"], "Figure 4 — volumes promotionnels et marge brute par unité; campagnes observées en novembre, décembre et septembre.")
    add_callout(doc, "Interprétation", f"À mix et coût inchangés, les unités promotionnelles auraient généré {euro(data['promo_gp_at_list_price'])} de marge brute au prix courant, contre {euro(data['promo_gross_profit'])} au prix remisé. Un volume d’environ {percent(data['promo_volume_break_even_uplift'])} supérieur serait nécessaire pour atteindre la même contribution brute si chaque unité additionnelle conserve la marge promotionnelle. C’est un seuil arithmétique, pas une estimation d’effet causal.", fill="F9F2E5")
    add_heading(doc, "5.5 Stocks", 2)
    add_body(doc, f"Le stock fin septembre totalise {fr_number(inventory['reported_stock_latest_month'])} unités sur les lignes Sales renseignées. Sur la période, 57 lignes SKU-mois combinent des ventes et un stock final nul, concernant 42 SKU. Dans 403 lignes avec ventes et stock renseigné, le stock final représente moins d’un mois de ventes. Ces signaux justifient une revue; ils ne démontrent pas à eux seuls une rupture en cours de mois.")

    # Recommendations
    add_heading(doc, "6. Recommandations business", 1)
    add_heading(doc, "1 — Protéger les meilleures références", 2)
    add_body(doc, "Mettre en place un suivi mensuel des 20 références les plus contributrices par marge brute et par CA. Pour chacune, comparer prix d’achat, prix de vente, marge, stock de fin de mois, ventes et commandes fournisseur disponibles. Définir un seuil de couverture et une alerte sur stock nul ou inférieur à un mois.")
    if inventory["risk_products"]:
        top_risk = inventory["risk_products"][:3]
        risk_text = "; ".join(f"SKU {row['sku']} — {row['title']} ({row['stock_zero_months']} mois avec stock final nul)" for row in top_risk)
        add_body(doc, f"Exemples à examiner en premier : {risk_text}.", size=9, color=MUTED)
    add_heading(doc, "2 — Développer le sans alcool par étapes", 2)
    add_body(doc, f"Lancer un test commercial sur les SKU sans alcool les plus contributrices et suivre le taux de conversion, le réachat, les unités, le CA et la marge après coût. L’objectif est de vérifier si les ventes du printemps 2023 se maintiennent, avant d’élargir l’assortiment ou d’augmenter le stock.")
    add_heading(doc, "3 — Mesurer l’incrément des promotions", 2)
    add_body(doc, "Mettre en place un groupe témoin ou une comparaison par produits et périodes similaires. Avant chaque opération, définir la marge minimale, le volume incrémental attendu et le budget maximum. Après campagne, comparer marge brute totale, unités additionnelles et coût marketing. Une hausse du volume observée pendant une remise ne prouve pas qu’elle a été causée par la remise.")
    add_heading(doc, "4 — Suivre les hausses fournisseurs et fiabiliser le référentiel", 2)
    add_body(doc, "Déclencher une alerte par SKU lorsque le prix d’achat évolue, puis examiner les hausses avant de renégocier ou d’ajuster le prix de vente. Compléter les champs Orders manquants, corriger la valeur Onsale_Web égale à 4 et revoir le classement des 28 champagnes dans Spiritueux.")
    add_table(doc, ["Action", "KPI de suivi", "Fréquence / seuil initial"], [
        ["Sécuriser le portefeuille Vin", "CA, marge brute, stock de fin de mois, couverture en mois", "Mensuelle; alerte sous 1 mois de couverture"],
        ["Tester la gamme sans alcool", "CA, marge, réachat, disponibilité", "Revue après chaque période de test"],
        ["Évaluer les promotions", "Unités incrémentales, marge après remise, coût campagne", "À chaque campagne; groupe témoin requis"],
        ["Réagir aux hausses d’achat", "Prix d’achat moyen et variation par SKU", "À chaque actualisation; alerte sur hausse SKU"],
    ], widths=[1.7, 3.05, 2.0], font_size=8)

    # Dashboard and close
    add_heading(doc, "7. Parcours du tableau de bord", 1)
    add_table(doc, ["Page", "Question utilisateur", "Visuels et filtres"], [
        ["Vue générale", "Que se passe-t-il sur la période ?", "Cartes CA, marge, unités; évolution mensuelle; répartition des segments; filtres période et segment."],
        ["Marchés & produits", "Quels segments et SKU contribuent le plus ?", "CA par segment, évolution du sans alcool, tableau de références filtrable."],
        ["Prix & stocks", "Où la marge ou la disponibilité se tend-elle ?", "Prix d’achat et de vente moyens, stock et ventes, tableau des stocks finaux nuls."],
        ["Promotions", "Quel volume est remisé et quelle marge reste-t-il ?", "Unités remisées, CA, marge par unité, remise pondérée et campagnes observées."],
        ["Recommandations", "Quelle action lancer ?", "Décisions, indicateurs de suivi et trame de démonstration."],
    ], widths=[1.3, 2.25, 3.2], font_size=8)
    add_heading(doc, "Mise à jour des données", 2)
    add_bullet(doc, "Déposer le nouvel export ou pointer le DSN vers la base mise à jour.")
    add_bullet(doc, "Rafraîchir les requêtes Power Query et contrôler le nombre de mois, les correspondances des clés, les types numériques et les lignes absentes.")
    add_bullet(doc, "Actualiser le modèle, vérifier les KPI contre une extraction source, puis publier selon les droits d’accès définis.")
    add_heading(doc, "Limites et étapes suivantes", 2)
    add_body(doc, "Avant toute décision financière, confirmer le statut HT/TTC des prix et la définition comptable du coût d’achat. Compléter les quantités de commande et les dépenses de campagne. Pour mesurer l’impact promotionnel, collecter une exposition au contrôle ou concevoir un test contrôlé. En production, déplacer la base vers un serveur SQL, versionner le dictionnaire, convenir d’un responsable de données et configurer la passerelle d’actualisation.")
    add_heading(doc, "Sources", 1)
    add_bullet(doc, "OpenClassrooms, mission P9 « Améliorez les performances de l’entreprise » et documents joints : note de cadrage, schéma relationnel, dictionnaire des données et base SQLite.")
    add_bullet(doc, "Microsoft Learn, connecteur ODBC Power Query : https://learn.microsoft.com/power-query/connectors/odbc")
    add_bullet(doc, "Microsoft Learn, projets Power BI Desktop : https://learn.microsoft.com/power-bi/developer/projects/projects-overview")
    add_body(doc, "Traçabilité de la copie source : la base n’était pas incluse dans le dossier transmis. La copie de travail a été récupérée depuis un miroir public des ressources de P9; vérifier qu’elle correspond exactement à l’archive officielle avant un dépôt de certification.", size=8.5, color=MUTED, italic=True)

    OUT.mkdir(parents=True, exist_ok=True)
    doc.save(DOCX_PATH)
    print(f"DOCX créé : {DOCX_PATH}")


def main():
    if not DATA_PATH.exists():
        raise FileNotFoundError("Lancer scripts/prepare_data.py avant la génération du rapport.")
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    build_report(data)
    result = subprocess.run(
        [find_soffice(), "--headless", "--convert-to", "pdf", "--outdir", str(OUT), str(DOCX_PATH)],
        check=True,
        capture_output=True,
        text=True,
    )
    print(result.stdout.strip())
    if not PDF_PATH.exists():
        raise RuntimeError("La conversion PDF n’a pas produit le fichier attendu.")
    print(f"PDF créé : {PDF_PATH}")


if __name__ == "__main__":
    main()
