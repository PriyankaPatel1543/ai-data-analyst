import pandas as pd, numpy as np

rng = np.random.default_rng(42)
dates = pd.date_range("2025-01-01", "2025-11-30")
prices = {"Widget": 50, "Gadget": 80, "Gizmo": 120}
rows = []

for d in dates:
    for region in ["North", "South", "East", "West"]:
        for product in ["Widget", "Gadget", "Gizmo"]:
            units = int(rng.poisson(20))
            # PLANTED PROBLEM: West + Gadget drops 50% in November
            if region == "West" and product == "Gadget" and d.month == 11:
                units = int(units * 0.5)
            price = prices[product]
            rows.append([d.strftime("%Y-%m-%d"), region, product, units, price, units * price])

df = pd.DataFrame(rows, columns=["date", "region", "product", "units", "price", "revenue"])

# Add mess: missing prices, inconsistent labels, duplicate rows
df.loc[df.sample(frac=0.02, random_state=1).index, "price"] = np.nan
df.loc[df.sample(frac=0.01, random_state=2).index, "region"] = "west "
df = pd.concat([df, df.sample(100, random_state=3)])

df.to_csv("data/sales.csv", index=False)
print("Created data/sales.csv with", len(df), "rows")