import pandas as pd

def change_decomposition(df, time_col, metric_col, agg, dims, freq="M", top_n=5):
    d = df.copy()
    d["_p"] = pd.to_datetime(d[time_col], errors="coerce").dt.to_period(freq)
    d = d.dropna(subset=["_p", metric_col])
    periods = sorted(d["_p"].unique())
    if len(periods) < 2:
        return {"error": "Need at least two time periods"}
    p1, p0 = periods[-1], periods[-2]
    a, b = d[d["_p"] == p1], d[d["_p"] == p0]
    f = (lambda x: x[metric_col].sum()) if agg == "sum" else (lambda x: x[metric_col].mean())
    v1, v0 = float(f(a)), float(f(b))
    change = v1 - v0

    rows = []
    for dim in dims:
        ga = a.groupby(dim)[metric_col].agg(["sum", "mean", "count"])
        gb = b.groupby(dim)[metric_col].agg(["sum", "mean", "count"])
        seg = ga.join(gb, how="outer", lsuffix="_1", rsuffix="_0").fillna(0)
        if agg == "sum":
            seg["effect"] = seg["sum_1"] - seg["sum_0"]
        else:
            w1 = seg["count_1"] / seg["count_1"].sum()
            w0 = seg["count_0"] / seg["count_0"].sum()
            seg["effect"] = w1 * (seg["mean_1"] - seg["mean_0"]) + (w1 - w0) * seg["mean_0"]
        seg = seg.reset_index().rename(columns={dim: "segment"})
        seg["dimension"] = dim
        seg["share_pct"] = seg["effect"] / change * 100 if change else 0
        rows.append(seg[["dimension", "segment", "effect", "share_pct"]])

    allseg = pd.concat(rows, ignore_index=True)
    allseg = allseg.loc[allseg["effect"].abs().sort_values(ascending=False).index].head(top_n)
    return {"period_last": str(p1), "period_prev": str(p0),
            "value_last": v1, "value_prev": v0, "change": change,
            "contributors": allseg.to_dict("records")}


def segment_profile(df, metric_col, dims, min_rows=30, top_n=5):
    """No time column: which segments differ most from the overall average?"""
    overall = float(df[metric_col].mean())
    rows = []
    for dim in dims:
        g = df.groupby(dim)[metric_col].agg(["mean", "count"]).reset_index()
        g = g[g["count"] >= min_rows].rename(columns={dim: "segment"})
        g["dimension"] = dim
        g["diff_vs_overall"] = g["mean"] - overall
        rows.append(g)
    allseg = pd.concat(rows, ignore_index=True)
    allseg = allseg.loc[allseg["diff_vs_overall"].abs().sort_values(ascending=False).index].head(top_n)
    return {"overall": overall, "segments": allseg.to_dict("records")}