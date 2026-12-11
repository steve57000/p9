// Requête Power Query de préparation de la table de faits mensuelle.
// Pré-requis : installer un pilote ODBC SQLite 64 bits et créer un DSN « Bottleneck »
// pointant vers data/source/Bottleneck.db.
let
    Sql = "
        SELECT
            f.Key_Finance AS Key_Finance,
            f.Date AS Date,
            CAST(f.SKU AS INTEGER) AS SKU,
            f.Taxe_Statut AS Tax_Status,
            f.Onsale_Web AS OnSale_Web,
            CAST(NULLIF(REPLACE(TRIM(CAST(f.Price AS TEXT)), ',', '.'), '') AS REAL) AS Price_Raw,
            CAST(NULLIF(REPLACE(TRIM(CAST(f.Purchase_Price AS TEXT)), ',', '.'), '') AS REAL) AS Purchase_Price_Raw,
            CASE WHEN s.Key_Sales IS NULL THEN 0 ELSE 1 END AS Has_Sales_Record,
            CASE WHEN s.Key_Sales IS NULL THEN 0 ELSE COALESCE(CAST(NULLIF(s.Sales, '') AS INTEGER), 0) END AS Sales_Units,
            CAST(NULLIF(s.Orders, '') AS INTEGER) AS Orders_Units,
            CAST(NULLIF(s.Stock, '') AS INTEGER) AS Stock_EOM,
            COALESCE(CAST(NULLIF(p.Sales_Offer, '') AS INTEGER), 0) AS Promo_Units,
            CAST(NULLIF(REPLACE(TRIM(CAST(p.Price_Offer AS TEXT)), ',', '.'), '') AS REAL) AS Promo_Price_Raw,
            p.Start_Date AS Promo_Start,
            p.End_Date AS Promo_End,
            w.Segment AS Segment,
            w.Product_type AS Product_Type,
            w.Post_title AS Product_Title,
            w.Contenance AS Capacity,
            w.Post_status AS Web_Status
        FROM Finance f
        LEFT JOIN Sales s ON s.Key_Sales = f.Key_Finance
        LEFT JOIN Promo p ON p.Key_Promo = f.Key_Finance
        LEFT JOIN Web w ON CAST(w.SKU AS TEXT) = CAST(f.SKU AS TEXT)
        WHERE f.Date >= '2022-10-01' AND f.Date < '2023-10-01'
    ",
    Source = Odbc.Query("dsn=Bottleneck", Sql),
    NumberFR = (value as any) as nullable number =>
        if value = null then null
        else if Value.Is(value, type number) then Number.From(value)
        else
            let
                TextValue = Text.Trim(Text.From(value, "en-US"))
            in
                if TextValue = "" then null
                else Number.FromText(Text.Replace(TextValue, ",", "."), "en-US"),
    CleanedAmounts = Table.TransformColumns(Source, {
        {"Price_Raw", each NumberFR(_), type nullable number},
        {"Purchase_Price_Raw", each NumberFR(_), type nullable number},
        {"Promo_Price_Raw", each NumberFR(_), type nullable number}
    }),
    RenamedAmounts = Table.RenameColumns(CleanedAmounts, {
        {"Price_Raw", "Price"},
        {"Purchase_Price_Raw", "Purchase_Price"},
        {"Promo_Price_Raw", "Promo_Price"}
    }),
    Typed = Table.TransformColumnTypes(RenamedAmounts, {
        {"Date", type date},
        {"SKU", Int64.Type},
        {"Has_Sales_Record", Int64.Type},
        {"Sales_Units", Int64.Type},
        {"Orders_Units", Int64.Type},
        {"Stock_EOM", Int64.Type},
        {"Promo_Units", Int64.Type},
        {"Promo_Start", type date},
        {"Promo_End", type date}
    }, "fr-FR"),
    AddedRegularRevenue = Table.AddColumn(Typed, "Regular_Revenue", each [Sales_Units] * [Price], type number),
    AddedPromoRevenue = Table.AddColumn(AddedRegularRevenue, "Promo_Revenue", each [Promo_Units] * (if [Promo_Price] = null then 0 else [Promo_Price]), type number),
    AddedRegularProfit = Table.AddColumn(AddedPromoRevenue, "Regular_Gross_Profit", each [Sales_Units] * ([Price] - [Purchase_Price]), type number),
    AddedPromoProfit = Table.AddColumn(AddedRegularProfit, "Promo_Gross_Profit", each [Promo_Units] * ((if [Promo_Price] = null then 0 else [Promo_Price]) - [Purchase_Price]), type number),
    AddedDiscountValue = Table.AddColumn(AddedPromoProfit, "Discount_Value", each [Promo_Units] * (if [Promo_Price] = null then 0 else [Price] - [Promo_Price]), type number),
    AddedTotalUnits = Table.AddColumn(AddedDiscountValue, "Total_Units", each [Sales_Units] + [Promo_Units], Int64.Type)
in
    AddedTotalUnits
