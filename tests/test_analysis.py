import pandas as pd
from tools.analysis import change_decomposition

def test_finds_west_gadget():
    df = pd.read_csv("data/sales.csv").drop_duplicates()
    df["region"] = df["region"].str.strip().str.title()
    r = change_decomposition(df, "date", "revenue", "sum", ["region", "product"])
    top = r["contributors"][0]
    assert top["segment"] in ("West", "Gadget")
    assert r["change"] < 0