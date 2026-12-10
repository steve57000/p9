#!/usr/bin/env python3
"""Clean the BottleNeck SQLite export and produce dashboard-ready data."""

from __future__ import annotations

import csv
import html
import json
import sqlite3
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from statistics import mean


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "source" / "Bottleneck.db"
PROCESSED = ROOT / "data" / "processed"
DASHBOARD = ROOT / "dashboard"
START_DATE = date(2022, 10, 1)
END_DATE_EXCLUSIVE = date(2023, 10, 1)
MONTHS_FR = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]


def as_number(value):
    if value is None or str(value).strip() == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return float(str(value).strip().replace(" ", "").replace("\u00a0", "").replace(",", "."))


def as_integer(value):
    number = as_number(value)
    return None if number is None else int(number)


def parse_date(value):
    if not value:
        return None
    value = str(value).strip()
    for pattern in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, pattern).date()
        except ValueError:
            pass
    return None


def write_csv(path: Path, fields: list[str], rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: "" if row.get(key) is None else row.get(key) for key in fields})


def compact(value):
    if isinstance(value, float):
        return round(value, 6)
    if isinstance(value, dict):
        return {key: compact(item) for key, item in value.items()}
    if isinstance(value, list):
        return [compact(item) for item in value]
    return value


def build():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Base SQLite introuvable : {DB_PATH}")
    PROCESSED.mkdir(parents=True, exist_ok=True)
    DASHBOARD.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    raw_finance = connection.execute("SELECT * FROM Finance ORDER BY Date, SKU").fetchall()
    raw_sales = connection.execute("SELECT * FROM Sales").fetchall()
    raw_promos = connection.execute("SELECT * FROM Promo").fetchall()
    raw_web = connection.execute("SELECT * FROM Web").fetchall()
    connection.close()

    finance_by_key = {}
    in_scope_finance = []
    out_of_scope_finance = 0
    for row in raw_finance:
        row_date = parse_date(row["Date"])
        if row_date is None:
            raise ValueError(f"Date Finance illisible : {row['Date']!r}")
        if not (START_DATE <= row_date < END_DATE_EXCLUSIVE):
            out_of_scope_finance += 1
            continue
        key = str(row["Key_Finance"])
        if key in finance_by_key:
            raise ValueError(f"Clé Finance dupliquée : {key}")
        finance_by_key[key] = row
        in_scope_finance.append(row)

    sales_by_key = {}
    for row in raw_sales:
        key = str(row["Key_Sales"])
        if key in sales_by_key:
            raise ValueError(f"Clé Sales dupliquée : {key}")
        sales_by_key[key] = row

    promo_by_key = {}
    for row in raw_promos:
        key = str(row["Key_Promo"])
        if key in promo_by_key:
            raise ValueError(f"Clé Promo dupliquée : {key}")
        promo_by_key[key] = row

    web_by_sku = {}
    for row in raw_web:
        sku = as_integer(row["SKU"])
        if sku in web_by_sku:
            raise ValueError(f"SKU Web dupliqué : {sku}")
        web_by_sku[sku] = row

    facts = []
    products = {}
    for finance in in_scope_finance:
        key = str(finance["Key_Finance"])
        sku = as_integer(finance["SKU"])
        month_date = parse_date(finance["Date"])
        if sku not in products:
            web = web_by_sku.get(sku)
            title = html.unescape(str(web["Post_title"])) if web and web["Post_title"] else f"SKU {sku}"
            products[sku] = {
                "sku": sku,
                "title": title,
                "segment": str(web["Segment"]).strip() if web and web["Segment"] else "Non renseigné",
                "product_type": str(web["Product_type"]).strip() if web and web["Product_type"] else "Non renseigné",
                "capacity": str(web["Contenance"]).strip() if web and web["Contenance"] else "",
                "status": str(web["Post_status"]).strip() if web and web["Post_status"] else "Non renseigné",
                "web_catalogued": bool(web),
                "web_created": parse_date(web["Post_date"]).isoformat() if web and parse_date(web["Post_date"]) else "",
                "rating_count": as_integer(web["Rating_count"]) if web else None,
                "average_rating": as_number(web["Average_rating"]) if web else None,
            }

        sales = sales_by_key.get(key)
        promo = promo_by_key.get(key)
        sales_units = as_integer(sales["Sales"]) if sales else 0
        sales_units = 0 if sales_units is None else sales_units
        orders_units = as_integer(sales["Orders"]) if sales else None
        stock = as_integer(sales["Stock"]) if sales else None
        promo_units = as_integer(promo["Sales_Offer"]) if promo else 0
        promo_units = 0 if promo_units is None else promo_units

        price = as_number(finance["Price"])
        purchase_price = as_number(finance["Purchase_Price"])
        promo_price = as_number(promo["Price_Offer"]) if promo else None
        if price is None or purchase_price is None:
            raise ValueError(f"Prix ou coût absent pour {key}")
        if promo_units and promo_price is None:
            raise ValueError(f"Prix promotionnel absent pour {key}")

        promo_revenue = promo_units * (promo_price or 0)
        regular_revenue = sales_units * price
        regular_profit = sales_units * (price - purchase_price)
        promo_profit = promo_units * ((promo_price or 0) - purchase_price)
        revenue = regular_revenue + promo_revenue
        gross_profit = regular_profit + promo_profit
        discount_value = promo_units * max(price - (promo_price or price), 0)
        total_units = sales_units + promo_units
        month_key = month_date.strftime("%Y-%m")
        product = products[sku]
        fact = {
            "key": key,
            "date": month_date.isoformat(),
            "month": month_key,
            "month_label": f"{MONTHS_FR[month_date.month - 1].capitalize()} {month_date.year}",
            "sku": sku,
            "title": product["title"],
            "segment": product["segment"],
            "product_type": product["product_type"],
            "web_catalogued": product["web_catalogued"],
            "has_sales_record": sales is not None,
            "sales_units": sales_units,
            "orders_units": orders_units,
            "stock_eom": stock,
            "price": price,
            "purchase_price": purchase_price,
            "promo_units": promo_units,
            "promo_price": promo_price,
            "promo_start": parse_date(promo["Start_Date"]).isoformat() if promo and parse_date(promo["Start_Date"]) else "",
            "promo_end": parse_date(promo["End_Date"]).isoformat() if promo and parse_date(promo["End_Date"]) else "",
            "regular_revenue": regular_revenue,
            "promo_revenue": promo_revenue,
            "revenue": revenue,
            "regular_gross_profit": regular_profit,
            "promo_gross_profit": promo_profit,
            "gross_profit": gross_profit,
            "discount_value": discount_value,
            "total_units": total_units,
            "stock_cover_months": stock / total_units if stock is not None and total_units > 0 else None,
            "tax_status": str(finance["Taxe_Statut"] or ""),
            "on_sale_web": as_integer(finance["Onsale_Web"]),
        }
        facts.append(fact)

    facts.sort(key=lambda row: (row["date"], row["sku"]))
    product_list = sorted(products.values(), key=lambda row: row["sku"])
    fact_fields = list(facts[0].keys())
    product_fields = list(product_list[0].keys())

    write_csv(PROCESSED / "fact_performance.csv", fact_fields, facts)
    write_csv(PROCESSED / "dim_product.csv", product_fields, product_list)

    month_dates = sorted({parse_date(row["Date"]) for row in in_scope_finance})
    date_rows = []
    for month_date in month_dates:
        date_rows.append({
            "date": month_date.isoformat(),
            "year": month_date.year,
            "month_number": month_date.month,
            "month_label": MONTHS_FR[month_date.month - 1].capitalize(),
            "month_key": month_date.year * 100 + month_date.month,
            "quarter": f"T{((month_date.month - 1) // 3) + 1}",
        })
    date_fields = list(date_rows[0].keys())
    write_csv(PROCESSED / "dim_date.csv", date_fields, date_rows)

    month_map = {}
    segment_map = {}
    product_rollup = {}
    for fact in facts:
        m = month_map.setdefault(fact["month"], {
            "month": fact["month"], "label": fact["month_label"], "units": 0,
            "regular_units": 0, "promo_units": 0, "revenue": 0.0,
            "gross_profit": 0.0, "regular_gross_profit": 0.0,
            "promo_gross_profit": 0.0, "promo_revenue": 0.0,
            "discount_value": 0.0, "reported_stock": 0,
            "sales_record_rows": 0, "no_sales_record_rows": 0,
            "avg_purchase_price": [], "avg_selling_price": [],
            "stock_zero_sold_rows": 0,
        })
        m["units"] += fact["total_units"]
        m["regular_units"] += fact["sales_units"]
        m["promo_units"] += fact["promo_units"]
        m["revenue"] += fact["revenue"]
        m["gross_profit"] += fact["gross_profit"]
        m["regular_gross_profit"] += fact["regular_gross_profit"]
        m["promo_gross_profit"] += fact["promo_gross_profit"]
        m["promo_revenue"] += fact["promo_revenue"]
        m["discount_value"] += fact["discount_value"]
        m["sales_record_rows"] += int(fact["has_sales_record"])
        m["no_sales_record_rows"] += int(not fact["has_sales_record"])
        m["reported_stock"] += fact["stock_eom"] or 0
        m["avg_purchase_price"].append(fact["purchase_price"])
        m["avg_selling_price"].append(fact["price"])
        if fact["has_sales_record"] and fact["total_units"] > 0 and fact["stock_eom"] == 0:
            m["stock_zero_sold_rows"] += 1

        seg = segment_map.setdefault(fact["segment"], {
            "segment": fact["segment"], "units": 0, "revenue": 0.0,
            "gross_profit": 0.0, "promo_units": 0, "products": set(),
        })
        seg["units"] += fact["total_units"]
        seg["revenue"] += fact["revenue"]
        seg["gross_profit"] += fact["gross_profit"]
        seg["promo_units"] += fact["promo_units"]
        seg["products"].add(fact["sku"])

        p = product_rollup.setdefault(fact["sku"], {
            "sku": fact["sku"], "title": fact["title"], "segment": fact["segment"],
            "units": 0, "regular_units": 0, "promo_units": 0,
            "revenue": 0.0, "gross_profit": 0.0, "promo_revenue": 0.0,
            "discount_value": 0.0, "months_with_sales": 0, "stock_zero_months": 0,
            "minimum_stock_cover": None, "has_sales": False,
        })
        p["units"] += fact["total_units"]
        p["regular_units"] += fact["sales_units"]
        p["promo_units"] += fact["promo_units"]
        p["revenue"] += fact["revenue"]
        p["gross_profit"] += fact["gross_profit"]
        p["promo_revenue"] += fact["promo_revenue"]
        p["discount_value"] += fact["discount_value"]
        p["has_sales"] = p["has_sales"] or fact["total_units"] > 0
        p["months_with_sales"] += int(fact["total_units"] > 0)
        p["stock_zero_months"] += int(fact["total_units"] > 0 and fact["stock_eom"] == 0)
        cover = fact["stock_cover_months"]
        if cover is not None:
            p["minimum_stock_cover"] = cover if p["minimum_stock_cover"] is None else min(p["minimum_stock_cover"], cover)

    monthly = []
    for month in sorted(month_map):
        row = month_map[month]
        row["avg_purchase_price"] = mean(row["avg_purchase_price"])
        row["avg_selling_price"] = mean(row["avg_selling_price"])
        row["margin_rate"] = row["gross_profit"] / row["revenue"] if row["revenue"] else None
        row["promo_margin_rate"] = row["promo_gross_profit"] / row["promo_revenue"] if row["promo_revenue"] else None
        row["stock_cover_months"] = row["reported_stock"] / row["units"] if row["units"] else None
        row["sales_record_coverage"] = row["sales_record_rows"] / (row["sales_record_rows"] + row["no_sales_record_rows"])
        monthly.append(row)

    # Build month-over-month revenue change and cost-price movement.
    for index, row in enumerate(monthly):
        row["revenue_mom_pct"] = (row["revenue"] / monthly[index - 1]["revenue"] - 1) if index and monthly[index - 1]["revenue"] else None
        if index:
            previous = monthly[index - 1]["avg_purchase_price"]
            row["purchase_cost_mom_pct"] = row["avg_purchase_price"] / previous - 1 if previous else None
        else:
            row["purchase_cost_mom_pct"] = None

    segment_rows = []
    total_revenue = sum(row["revenue"] for row in monthly)
    total_profit = sum(row["gross_profit"] for row in monthly)
    for row in segment_map.values():
        segment_rows.append({
            "segment": row["segment"], "products": len(row["products"]),
            "units": row["units"], "revenue": row["revenue"],
            "gross_profit": row["gross_profit"], "promo_units": row["promo_units"],
            "margin_rate": row["gross_profit"] / row["revenue"] if row["revenue"] else None,
            "revenue_share": row["revenue"] / total_revenue if total_revenue else None,
            "profit_share": row["gross_profit"] / total_profit if total_profit else None,
        })
    segment_rows.sort(key=lambda row: row["revenue"], reverse=True)

    product_rows = []
    for row in product_rollup.values():
        row["margin_rate"] = row["gross_profit"] / row["revenue"] if row["revenue"] else None
        product_rows.append(row)
    product_rows.sort(key=lambda row: row["revenue"], reverse=True)

    promo_rows = [row for row in facts if row["promo_units"] > 0]
    promo_month_map = {}
    for row in promo_rows:
        p = promo_month_map.setdefault(row["month"], {
            "month": row["month"], "label": row["month_label"], "events": 0,
            "products": set(), "units": 0, "revenue": 0.0,
            "gross_profit": 0.0, "list_revenue": 0.0, "discount_value": 0.0,
        })
        p["events"] += 1
        p["products"].add(row["sku"])
        p["units"] += row["promo_units"]
        p["revenue"] += row["promo_revenue"]
        p["gross_profit"] += row["promo_gross_profit"]
        p["list_revenue"] += row["promo_units"] * row["price"]
        p["discount_value"] += row["discount_value"]
    promo_months = []
    for row in sorted(promo_month_map.values(), key=lambda item: item["month"]):
        row["products"] = len(row["products"])
        row["margin_rate"] = row["gross_profit"] / row["revenue"] if row["revenue"] else None
        row["discount_rate"] = row["discount_value"] / row["list_revenue"] if row["list_revenue"] else None
        promo_months.append(row)

    total_units = sum(row["units"] for row in monthly)
    total_promo_units = sum(row["units"] for row in promo_months)
    total_promo_revenue = sum(row["revenue"] for row in promo_months)
    total_promo_profit = sum(row["gross_profit"] for row in promo_months)
    total_list_revenue_promo = sum(row["list_revenue"] for row in promo_months)
    total_discount = sum(row["discount_value"] for row in promo_months)
    regular_revenue = sum(row["regular_units"] * 0 for row in [])  # set below from fact rows
    regular_revenue = sum(row["regular_revenue"] for row in facts)
    regular_profit = sum(row["regular_gross_profit"] for row in facts)
    promo_full_price_profit = sum(row["promo_units"] * (row["price"] - row["purchase_price"]) for row in facts)

    jan_cost = next((row["avg_purchase_price"] for row in monthly if row["month"] == "2023-01"), None)
    feb_cost = next((row["avg_purchase_price"] for row in monthly if row["month"] == "2023-02"), None)
    first_cost = monthly[0]["avg_purchase_price"]
    last_cost = monthly[-1]["avg_purchase_price"]
    jan_costs = {row["sku"]: row["purchase_price"] for row in facts if row["month"] == "2023-01"}
    feb_costs = {row["sku"]: row["purchase_price"] for row in facts if row["month"] == "2023-02"}
    common_cost_skus = set(jan_costs) & set(feb_costs)
    cost_changes = {
        "compared_products": len(common_cost_skus),
        "increased": sum(feb_costs[sku] > jan_costs[sku] for sku in common_cost_skus),
        "decreased": sum(feb_costs[sku] < jan_costs[sku] for sku in common_cost_skus),
        "unchanged": sum(feb_costs[sku] == jan_costs[sku] for sku in common_cost_skus),
        "feb_mean_change_pct": feb_cost / jan_cost - 1 if jan_cost else None,
        "period_mean_change_pct": last_cost / first_cost - 1 if first_cost else None,
    }

    active_inventory = [row for row in facts if row["total_units"] > 0 and row["stock_eom"] is not None]
    zero_stock_rows = [row for row in active_inventory if row["stock_eom"] <= 0]
    low_cover_rows = [row for row in active_inventory if row["stock_cover_months"] < 1]
    risk_products = [row for row in product_rows if row["stock_zero_months"]]
    risk_products.sort(key=lambda row: (row["stock_zero_months"], row["revenue"]), reverse=True)

    non_alcohol_summary = {
        "products": len({row["sku"] for row in facts if row["segment"] == "Sans Alcool"}),
        "first_sales_month": next((row["month"] for row in monthly if any(f["segment"] == "Sans Alcool" and f["month"] == row["month"] and f["total_units"] for f in facts)), None),
        "revenue": sum(row["revenue"] for row in facts if row["segment"] == "Sans Alcool"),
        "gross_profit": sum(row["gross_profit"] for row in facts if row["segment"] == "Sans Alcool"),
        "units": sum(row["total_units"] for row in facts if row["segment"] == "Sans Alcool"),
        "monthly": [],
    }
    for month in monthly:
        subset = [row for row in facts if row["segment"] == "Sans Alcool" and row["month"] == month["month"]]
        if subset:
            non_alcohol_summary["monthly"].append({
                "month": month["month"],
                "revenue": sum(row["revenue"] for row in subset),
                "units": sum(row["total_units"] for row in subset),
            })

    order_blanks = sum(row["Orders"] is None or str(row["Orders"]).strip() == "" for row in raw_sales)
    rating_blanks = sum(not str(row["Average_rating"] or "").strip() for row in raw_web)
    onsale_anomalies = sum(as_integer(row["Onsale_Web"]) not in (0, 1) for row in in_scope_finance)
    champagne_in_spirit = sum(
        row["Product_type"] == "Champagne" and row["Segment"] == "Spiritueux"
        for row in raw_web
    )
    unmatched_finance_products = sum(not product["web_catalogued"] for product in product_list)
    promo_keys_in_scope = sum(key in finance_by_key for key in promo_by_key)
    sales_keys_in_scope = sum(key in finance_by_key for key in sales_by_key)

    summary = {
        "period_start": START_DATE.isoformat(),
        "period_end": date(2023, 9, 30).isoformat(),
        "months": len(monthly),
        "finance_product_months": len(facts),
        "products_finance": len({row["sku"] for row in facts}),
        "products_web": len(web_by_sku),
        "units": total_units,
        "regular_units": sum(row["regular_units"] for row in monthly),
        "promo_units": total_promo_units,
        "revenue": regular_revenue + total_promo_revenue,
        "regular_revenue": regular_revenue,
        "promo_revenue": total_promo_revenue,
        "gross_profit": regular_profit + total_promo_profit,
        "regular_gross_profit": regular_profit,
        "promo_gross_profit": total_promo_profit,
        "margin_rate": (regular_profit + total_promo_profit) / (regular_revenue + total_promo_revenue),
        "promo_share_units": total_promo_units / total_units if total_units else None,
        "promo_share_revenue": total_promo_revenue / (regular_revenue + total_promo_revenue) if regular_revenue + total_promo_revenue else None,
        "promo_margin_rate": total_promo_profit / total_promo_revenue if total_promo_revenue else None,
        "regular_margin_rate": regular_profit / regular_revenue if regular_revenue else None,
        "promo_discount_value": total_discount,
        "promo_list_revenue": total_list_revenue_promo,
        "promo_discount_rate": total_discount / total_list_revenue_promo if total_list_revenue_promo else None,
        "promo_gp_at_list_price": promo_full_price_profit,
        "promo_volume_break_even_uplift": (promo_full_price_profit / total_promo_profit - 1) if total_promo_profit else None,
        "promotional_events": len(promo_rows),
        "promoted_products": len({row["sku"] for row in promo_rows}),
        "average_regular_profit_per_unit": regular_profit / sum(row["regular_units"] for row in monthly) if sum(row["regular_units"] for row in monthly) else None,
        "average_promo_profit_per_unit": total_promo_profit / total_promo_units if total_promo_units else None,
        "purchase_cost_changes": cost_changes,
        "non_alcohol": non_alcohol_summary,
        "inventory": {
            "latest_month": monthly[-1]["month"],
            "reported_stock_latest_month": monthly[-1]["reported_stock"],
            "active_product_months": len(active_inventory),
            "stock_zero_after_sales_rows": len(zero_stock_rows),
            "products_with_stock_zero_after_sales": len({row["sku"] for row in zero_stock_rows}),
            "cover_under_one_month_rows": len(low_cover_rows),
            "risk_products": risk_products[:12],
        },
        "data_quality": {
            "source_finance_rows": len(raw_finance),
            "excluded_out_of_period_rows": out_of_scope_finance,
            "sales_rows_source": len(raw_sales),
            "sales_rows_outside_period": len(raw_sales) - sales_keys_in_scope,
            "finance_rows_without_sales_record": sum(not row["has_sales_record"] for row in facts),
            "orders_blank_rows_source": order_blanks,
            "orders_blank_share_source": order_blanks / len(raw_sales) if raw_sales else None,
            "products_without_web_metadata": unmatched_finance_products,
            "web_rows_source": len(raw_web),
            "average_rating_blank_rows": rating_blanks,
            "onsale_web_anomalies_in_scope": onsale_anomalies,
            "champagne_classified_as_spiritueux": champagne_in_spirit,
            "promo_rows_source": len(raw_promos),
            "promo_keys_matching_finance": promo_keys_in_scope,
            "sales_keys_matching_finance": sales_keys_in_scope,
        },
        "notes": [
            "Les montants utilisent les prix enregistrés dans Finance; la TVA n'est pas retraitée.",
            "La marge brute est calculée comme prix de vente moins prix d'achat; les autres charges ne sont pas incluses.",
            "Une absence de ligne Sales dans un mois est comptée comme zéro vente, avec un indicateur séparé de ligne manquante.",
            "Les quantités Orders vides restent manquantes et ne sont pas remplacées par zéro.",
            "Le stock est un instantané de fin de mois; le ratio de couverture est un indicateur de repérage, pas une rotation comptable.",
            "Les résultats promotionnels sont descriptifs; le jeu ne contient ni dépenses de campagne, ni groupe témoin permettant de calculer un ROI causal.",
            "Les 871 lignes Finance d'octobre 2023 sont exclues; le périmètre demandé s'arrête au 30 septembre 2023.",
        ],
        "monthly": monthly,
        "segments": segment_rows,
        "products": product_rows,
        "promo_months": promo_months,
    }

    write_csv(PROCESSED / "fact_performance.csv", fact_fields, facts)
    write_csv(PROCESSED / "dim_product.csv", product_fields, product_list)
    write_csv(PROCESSED / "dim_date.csv", date_fields, date_rows)
    (PROCESSED / "dashboard.json").write_text(json.dumps(compact(summary), ensure_ascii=False, indent=2), encoding="utf-8")
    dashboard_data = {
        "summary": compact(summary),
        "facts": compact(facts),
        "products": compact(product_rows),
    }
    js_data = json.dumps(dashboard_data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    (DASHBOARD / "data.js").write_text(f"window.BOTTLENECK_DATA={js_data};\n", encoding="utf-8")

    print(json.dumps({
        "facts": len(facts),
        "products": len(product_list),
        "period": f"{START_DATE.isoformat()} to {date(2023, 9, 30).isoformat()}",
        "revenue": round(summary["revenue"], 2),
        "gross_profit": round(summary["gross_profit"], 2),
        "margin_rate": round(summary["margin_rate"] * 100, 2),
        "files": [
            str(PROCESSED / "fact_performance.csv"),
            str(PROCESSED / "dim_product.csv"),
            str(PROCESSED / "dim_date.csv"),
            str(PROCESSED / "dashboard.json"),
            str(DASHBOARD / "data.js"),
        ],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    build()
