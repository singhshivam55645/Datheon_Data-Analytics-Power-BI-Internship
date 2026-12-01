# Power BI model: Financial Sample

## 1. Load and clean (Power Query)
- Source: `financial_sample.xlsx` > `Sheet1`. The Sales column header is `" Sales"` with a leading space: apply **Transform > Format > Trim** to column names, then rename to `Net Sales`.
- Set types: Date = Date; Units/prices/amounts = Fixed decimal; Discount Band blank = `"None"` (53 rows).
- Verified in the file: Gross − Discounts = Net Sales and Net Sales − COGS = Profit on all 700 rows.

## 2. Star schema
Fact: `Financials` (the sheet). Dimensions: `DimDate` (calendar table), `DimSegment`, `DimCountry`, `DimProduct` (distinct values, relate 1:* on name).
Budget: the file has none. Create a `Budget` table (Date, Segment, Country, Product, Budget Net Sales, Budget COGS) from your plan and relate it to the same dimensions. Until then use the placeholder measures in section 4.

```DAX
DimDate = ADDCOLUMNS(CALENDAR(DATE(2013,9,1), DATE(2014,12,31)),
    "Year", YEAR([Date]), "Month No", MONTH([Date]), "Month", FORMAT([Date],"mmm yyyy"))
```

## 3. Core measures
```DAX
Gross Sales = SUM(Financials[Gross Sales])
Discounts   = SUM(Financials[Discounts])
Net Sales   = SUM(Financials[Net Sales])
COGS        = SUM(Financials[COGS])
Gross Profit = [Net Sales] - [COGS]

Gross Profit % = DIVIDE([Gross Profit], [Net Sales])
COGS Ratio     = DIVIDE([COGS], [Net Sales])
Discount Rate  = DIVIDE([Discounts], [Gross Sales])

-- Contribution of the current segment to total gross profit
Segment Margin $ = [Gross Profit]
Segment Margin % = DIVIDE([Gross Profit], CALCULATE([Gross Profit], ALL(Financials[Segment])))
```

## 4. Budget variance
```DAX
-- With a real Budget table:
Budget Net Sales = SUM(Budget[Budget Net Sales])
-- Placeholder if none: actual gross sales less a target discount rate
Target Discount Rate = SELECTEDVALUE('Discount Target'[Value], 0.05)
Budget Net Sales (placeholder) = [Gross Sales] * (1 - [Target Discount Rate])

Net Sales Var $ = [Net Sales] - [Budget Net Sales]
Net Sales Var % = DIVIDE([Net Sales Var $], [Budget Net Sales])
```

## 5. Waterfall (Gross > Discounts > Net > COGS > Profit)
Unpivot into a small disconnected table `WF` with columns `Step` and `Order`, then:
```DAX
WF Value =
SWITCH(SELECTEDVALUE(WF[Step]),
    "Gross Sales",  [Gross Sales],
    "Discounts",   -[Discounts],
    "Net Sales",    [Net Sales],
    "COGS",        -[COGS],
    "Gross Profit", [Gross Profit])
```
Use the native **Waterfall chart**: Category = `WF[Step]` (sorted by Order), Y = `[WF Value]`. Mark Net Sales and Gross Profit as **Set as total** in the visual's format pane.

## 6. Scenario sliders (What-if parameters)
Modeling > New parameter, one each: Volume % (−30..30), Price % (−15..15), Discount shift pts (−8..8), COGS inflation % (−10..20). Each creates `<Name> Value`.
```DAX
Fcst Gross Sales = [Gross Sales] * (1 + [Volume % Value]) * (1 + [Price % Value])
Fcst Discounts   = MAX(0, [Discounts] * (1 + [Volume % Value]) * (1 + [Price % Value])
                          + [Fcst Gross Sales] * [Discount Shift Value])
Fcst Net Sales   = [Fcst Gross Sales] - [Fcst Discounts]
Fcst COGS        = [COGS] * (1 + [Volume % Value]) * (1 + [COGS Inflation Value])
Fcst Gross Profit = [Fcst Net Sales] - [Fcst COGS]
Fcst GP %        = DIVIDE([Fcst Gross Profit], [Fcst Net Sales])
```

## 7. Data caveat for cost centres
`Manufacturing Price` varies by **Product**, but `COGS ÷ Units` is constant per **Segment** (Channel Partners 3, Midmarket 10, Enterprise 120, Small Business 250; Government varies). So COGS cannot be rebuilt from Manufacturing Price, and a "manufacturing cost centre" view by Product only reflects how COGS happens to fall across products. Use Segment x Product margin for cost analysis.
