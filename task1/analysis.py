"""Superstore sales analysis: customers, seasonality, category revenue, discount sensitivity."""
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, seaborn as sns
from matplotlib.ticker import FuncFormatter

SRC = "/mnt/user-data/uploads/superstore_sales.csv"
OUT = "charts"
sns.set_theme(style="whitegrid", context="notebook", font="DejaVu Sans")
PAL = {"Furniture": "#4C72B0", "Office Supplies": "#55A868", "Technology": "#C44E52"}
k = FuncFormatter(lambda x, _: f"${x/1000:,.0f}K")

# ---------- 1. Load & clean ----------
raw = pd.read_csv(SRC)
df = raw.iloc[:9994].copy()                       # rows after 9,994 are appended 'People'/'Returns' lists
returns = raw.iloc[9994:]
returned_ids = set(returns.loc[returns["Row ID"] == "Yes", "Order ID"])
df["Order Date"] = pd.to_datetime(df["Order Date"].str.replace("-", "/"), format="%m/%d/%Y")
df["Ship Date"] = pd.to_datetime(df["Ship Date"].str.replace("-", "/"), format="%m/%d/%Y")
df["Postal Code"] = df["Postal Code"].astype("Int64")
df["Year"], df["Month"] = df["Order Date"].dt.year, df["Order Date"].dt.month
df["Returned"] = df["Order ID"].isin(returned_ids)
df["Margin"] = df["Profit"] / df["Sales"]
df["Discount Band"] = pd.cut(df["Discount"], [-0.01, 0, 0.10, 0.20, 0.30, 0.50, 0.80],
                             labels=["0%", "1-10%", "11-20%", "21-30%", "31-50%", "51-80%"])
df["New Order Flag"] = (~df.duplicated("Order ID")).astype(int)

# ---------- 2. Customer purchase volume ----------
cust = (df.groupby(["Customer ID", "Customer Name", "Segment"])
          .agg(Orders=("Order ID", "nunique"), Sales=("Sales", "sum"), Profit=("Profit", "sum"),
               Units=("Quantity", "sum"), First=("Order Date", "min"), Last=("Order Date", "max"))
          .reset_index().sort_values("Sales", ascending=False).reset_index(drop=True))
cust["AOV"] = cust["Sales"] / cust["Orders"]
cust["CumShare"] = cust["Sales"].cumsum() / cust["Sales"].sum()
yearly = (df.groupby("Year").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"),
          Orders=("Order ID", "nunique"), Customers=("Customer ID", "nunique")))
yearly["Orders/Customer"] = yearly["Orders"] / yearly["Customers"]
yearly["Margin"] = yearly["Profit"] / yearly["Sales"]
yearly["Sales YoY"] = yearly["Sales"].pct_change()

# ---------- 3. Seasonality ----------
monthly = df.groupby(["Year", "Month"])["Sales"].sum().unstack(0)
mavg = df.groupby("Month").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("Order ID", "nunique"))
mavg["Index"] = mavg["Sales"] / mavg["Sales"].mean()
mavg["Share"] = mavg["Sales"] / mavg["Sales"].sum()
mnames = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]

# ---------- 4. Category / sub-category ----------
cat = df.groupby("Category").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"),
                                 Units=("Quantity", "sum"), AvgDisc=("Discount", "mean"))
cat["Margin"] = cat["Profit"] / cat["Sales"]; cat["SalesShare"] = cat["Sales"] / cat["Sales"].sum()
cat["ProfitShare"] = cat["Profit"] / cat["Profit"].sum()
sub = df.groupby(["Category", "Sub-Category"]).agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"),
                                                   AvgDisc=("Discount", "mean")).reset_index()
sub["Margin"] = sub["Profit"] / sub["Sales"]

# ---------- 5. Discount sensitivity ----------
disc = df.groupby("Discount Band", observed=True).agg(
    Lines=("Sales", "size"), Sales=("Sales", "sum"), Profit=("Profit", "sum"),
    AvgQty=("Quantity", "mean"), LossShare=("Profit", lambda s: (s < 0).mean())).reset_index()
disc["Margin"] = disc["Profit"] / disc["Sales"]; disc["SalesShare"] = disc["Sales"] / disc["Sales"].sum()
region = df.groupby("Region").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"), AvgDisc=("Discount", "mean"))
region["Margin"] = region["Profit"] / region["Sales"]

if __name__ == "__main__":
    # --- charts ---
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
    oc = cust["Orders"].value_counts().sort_index()
    sns.barplot(x=oc.index, y=oc.values, color="#4C72B0", ax=ax[0])
    ax[0].set(title="Customers by number of orders placed (2015-18)", xlabel="Orders per customer", ylabel="Customers")
    x = np.arange(1, len(cust) + 1) / len(cust) * 100
    ax[1].plot(x, cust["CumShare"] * 100, color="#C44E52", lw=2)
    ax[1].axvline(20, ls="--", c="grey"); ax[1].axhline(cust["CumShare"].iloc[int(len(cust)*.2)-1]*100, ls="--", c="grey")
    ax[1].set(title="Pareto: cumulative sales by customer rank", xlabel="% of customers", ylabel="% of sales")
    plt.tight_layout(); plt.savefig(f"{OUT}/01_customers.png", dpi=150); plt.close()

    fig, ax = plt.subplots(1, 3, figsize=(17, 4.8))
    ys = yearly.reset_index()
    sns.barplot(data=ys, x="Year", y="Orders", color="#55A868", ax=ax[0]); ax[0].set_title("Orders per year")
    sns.barplot(data=ys, x="Year", y="Customers", color="#4C72B0", ax=ax[1]); ax[1].set_title("Active customers per year")
    sns.barplot(data=ys, x="Year", y="Orders/Customer", color="#C44E52", ax=ax[2]); ax[2].set_title("Orders per active customer")
    plt.tight_layout(); plt.savefig(f"{OUT}/02_growth_drivers.png", dpi=150); plt.close()

    fig, ax = plt.subplots(1, 2, figsize=(15, 5), gridspec_kw={"width_ratios": [1.1, 1]})
    sns.lineplot(data=monthly.rename(index=dict(zip(range(1, 13), mnames))), dashes=False, markers=True, ax=ax[0])
    ax[0].yaxis.set_major_formatter(k); ax[0].set(title="Monthly sales by year", xlabel="", ylabel="Sales"); ax[0].legend(title="Year")
    colors = ["#C44E52" if v > 1.25 else "#999999" if v < 0.8 else "#4C72B0" for v in mavg["Index"]]
    ax[1].bar(mnames, mavg["Index"], color=colors); ax[1].axhline(1, c="black", lw=1)
    ax[1].set(title="Seasonality index (1.0 = average month)", ylabel="Index")
    plt.tight_layout(); plt.savefig(f"{OUT}/03_seasonality.png", dpi=150); plt.close()

    fig, ax = plt.subplots(figsize=(8, 5))
    hm = monthly.copy(); hm.index = mnames
    sns.heatmap(hm / 1000, annot=True, fmt=".0f", cmap="YlOrRd", cbar_kws={"label": "Sales ($K)"}, ax=ax)
    ax.set_title("Sales heatmap, $K (month x year)"); plt.tight_layout(); plt.savefig(f"{OUT}/04_heatmap.png", dpi=150); plt.close()

    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
    c2 = cat.reset_index().melt(id_vars="Category", value_vars=["Sales", "Profit"])
    sns.barplot(data=c2, x="Category", y="value", hue="variable", palette=["#4C72B0", "#55A868"], ax=ax[0])
    ax[0].yaxis.set_major_formatter(k); ax[0].set(title="Revenue vs profit by category", ylabel="", xlabel="")
    ax[0].legend(title="")
    for p, m in zip(ax[0].patches[len(cat):], cat["Margin"]): ax[0].annotate(f"{m:.1%}", (p.get_x()+p.get_width()/2, p.get_height()), ha="center", va="bottom", fontsize=9)
    cy = df.groupby(["Year", "Category"])["Sales"].sum().unstack()
    cy.plot(kind="bar", stacked=True, color=[PAL[c] for c in cy.columns], ax=ax[1], rot=0)
    ax[1].yaxis.set_major_formatter(k); ax[1].set(title="Category sales by year", xlabel="", ylabel="")
    plt.tight_layout(); plt.savefig(f"{OUT}/05_category.png", dpi=150); plt.close()

    s = sub.sort_values("Profit")
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh(s["Sub-Category"], s["Profit"], color=["#C44E52" if v < 0 else PAL[c] for v, c in zip(s["Profit"], s["Category"])])
    ax.xaxis.set_major_formatter(k); ax.axvline(0, c="black", lw=1); ax.set_title("Profit by sub-category (red = loss-making)")
    plt.tight_layout(); plt.savefig(f"{OUT}/06_subcategory_profit.png", dpi=150); plt.close()

    fig, ax = plt.subplots(1, 3, figsize=(17, 4.8))
    sns.barplot(data=disc, x="Discount Band", y="Margin", color="#4C72B0", ax=ax[0])
    ax[0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}")); ax[0].set_title("Profit margin by discount band"); ax[0].axhline(0, c="black", lw=1)
    sns.barplot(data=disc, x="Discount Band", y="LossShare", color="#C44E52", ax=ax[1])
    ax[1].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}")); ax[1].set_title("Share of order lines losing money")
    sns.barplot(data=disc, x="Discount Band", y="AvgQty", color="#55A868", ax=ax[2]); ax[2].set_title("Avg units per line (volume response)")
    for a in ax: a.set_xlabel("Discount band"); a.tick_params(axis="x", rotation=30)
    plt.tight_layout(); plt.savefig(f"{OUT}/07_discount.png", dpi=150); plt.close()

    # --- print headline numbers ---
    print(yearly.round(3)); print(mavg.round(3)); print(cat.round(3)); print(disc.round(3)); print(region.round(3))
    print("Q4 share", mavg.loc[[10, 11, 12], "Share"].sum(), "Sep+Nov+Dec", mavg.loc[[9, 11, 12], "Share"].sum(), "Jan+Feb", mavg.loc[[1, 2], "Share"].sum())
    print("repeat", (cust.Orders > 1).mean(), "avg orders", cust.Orders.mean(), "AOV", df.groupby("Order ID").Sales.sum().mean())
    print("top20 share", cust.CumShare.iloc[int(len(cust) * .2) - 1], "n cust", len(cust), "max cust share", cust.Sales.iloc[0] / cust.Sales.sum())
    print("returned order share", df[df.Returned]["Order ID"].nunique() / df["Order ID"].nunique(), "ret sales share", df[df.Returned].Sales.sum() / df.Sales.sum())
    print("disc>20 sales share", df[df.Discount > .2].Sales.sum() / df.Sales.sum(), df[df.Discount > .2].Profit.sum(), "corr qty", df.Discount.corr(df.Quantity))
    print("loss lines", (df.Profit < 0).mean(), df[df.Profit < 0].Profit.sum(), "profit ex >20%", df[df.Discount <= .2].Profit.sum())
