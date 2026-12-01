# Building the Superstore dashboard in Power BI Desktop

Power BI Desktop is a Windows application, so the `.pbix` file has to be created on your machine. Everything it needs is in this folder; the steps below take about 30 minutes.

## 1. Load the star schema
**Home > Get data > Text/CSV**, and load all five files from `star_schema/`:
`Fact_Orders`, `Dim_Customer`, `Dim_Product`, `Dim_Geography`, `Dim_Date`.

In Power Query (**Transform data**) check these data types:
- `Dim_Date[Date]` = Date. `Dim_Date[Year]`, `MonthNum` = Whole number.
- `Fact_Orders[Sales]`, `Profit`, `Discount` = Decimal number. `Quantity` = Whole number.
- Key columns (`DateKey`, `OrderDateKey`, `ShipDateKey`, `GeoKey`) = Whole number.

## 2. Model (Model view)
| From (many) | To (one) | State |
|---|---|---|
| Fact_Orders[OrderDateKey] | Dim_Date[DateKey] | Active |
| Fact_Orders[ShipDateKey] | Dim_Date[DateKey] | Inactive (use USERELATIONSHIP for ship-date analysis) |
| Fact_Orders[Customer ID] | Dim_Customer[Customer ID] | Active |
| Fact_Orders[Product ID] | Dim_Product[Product ID] | Active |
| Fact_Orders[GeoKey] | Dim_Geography[GeoKey] | Active |

All relationships: one-to-many, single direction (dimension filters fact).
Right-click `Dim_Date` > **Mark as date table** > choose `Date`. Set `Dim_Date[Month]` to sort by `MonthNum`.

## 3. Measures
Create an empty table `_Measures` (Home > Enter data), then paste each measure from `measures.dax` (Modeling > New measure). Format: Total Sales and Total Profit as currency, Profit Margin % and YoY as percentage with 1 decimal.

## 4. Report page (16:9, canvas background light grey)
| Visual | Fields |
|---|---|
| **Slicer** (Date) | `Dim_Date[Date]`, style **Between** |
| **Slicer** (Region) | `Dim_Geography[Region]`, style Tile |
| **Card** x3 | Total Sales, Total Profit, Orders |
| **KPI** or card | Profit Margin %, YoY Sales Growth % (colour via `Margin Colour`) |
| **Line chart** | X: `Dim_Date[YearMonth]`; Y: Total Sales, Sales PY |
| **Treemap** | Group: `Dim_Product[Category]`; Details: `Dim_Product[Sub-Category]`; Values: Total Sales; Format > Colors > fx > Rules/Gradient on `Profit Margin %` |
| **Treemap** (regional) | Group: `Dim_Geography[Region]`; Details: `Dim_Product[Category]`; Values: Total Sales |
| **Scatter** (profitability matrix) | Details: `Dim_Product[Sub-Category]`; X: Total Sales; Y: Profit Margin %; Size: Total Profit |
| **Matrix** | Rows: Category > Sub-Category; Values: Total Sales, Total Profit, Profit Margin % (conditional-format the margin cell background) |

Interactions are on by default: clicking a treemap tile or scatter bubble cross-filters the rest of the page. Use **Format > Edit interactions** to tune.

## 5. Export
- **File > Save as** `Superstore_Dashboard.pbix`.
- **File > Export > Export to PDF** for the high-resolution report. (`Superstore_Executive_Report.pdf` in this folder is a ready-made version.)

## Data notes
- Source CSV: rows after 9,994 hold appended Returns and People lists, excluded from the model.
- 32 Product IDs appear under more than one product name in the source; `Dim_Product` keeps one name per ID so the key is unique.
- `Dim_Geography` is keyed on postal code + city + state (632 combinations).
