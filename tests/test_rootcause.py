# tests/test_rootcause.py
def test_finds_planted_cause():
    import pandas as pd
    from tools.rootcause import root_cause
    df = pd.read_csv("data/sales.csv").drop_duplicates()
    df["region"] = df["region"].str.strip().str.title()
    r = root_cause(df)
    top = [c for c in r["contributors"] if len(c["segment"]) == 2][0]
    assert top["segment"] == {"region": "West", "product": "Gadget"}