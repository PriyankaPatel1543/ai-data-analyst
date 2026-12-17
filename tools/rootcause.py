import pandas as pd

def root_cause(df, date_col="date", rev_col="revenue", dims=("region", "product")):
    df = df.copy()
    df["month"] = pd.to_datetime(df[date_col]).dt.to_period("M")
    monthly = df.groupby("month")[rev_col].sum()
    last, prev = monthly.index[-1], monthly.index[-2]
    change = monthly[last] - monthly[prev]

    result = {"last_month": str(last), "prev_month": str(prev),
              "revenue_last": float(monthly[last]), "revenue_prev": float(monthly[prev]),
              "change": float(change), "change_pct": float(change / monthly[prev] * 100),
              "contributors": []}

    # Decompose by each dimension, and by dimension pairs
    combos = [[d] for d in dims] + [list(dims)]
    for cols in combos:
        g = df.groupby(["month"] + cols)[rev_col].sum().unstack("month").fillna(0)
        g["delta"] = g[last] - g[prev]
        g["share_of_change"] = g["delta"] / change * 100 if change != 0 else 0
        top = g.sort_values("delta").head(3).reset_index()
        for _, r in top.iterrows():
            result["contributors"].append({
                "segment": {c: r[c] for c in cols},
                "delta": float(r["delta"]),
                "share_of_change_pct": float(r["share_of_change"]),
            })
    return result