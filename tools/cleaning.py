import pandas as pd
ALLOWED = {"fill_null", "drop_duplicates", "standardize_category", "parse_date"}

def apply_cleaning(df: pd.DataFrame, plan: list) -> pd.DataFrame:
    df = df.copy()
    for step in plan:
        op = step["op"]
        if op not in ALLOWED:
            raise ValueError(f"Operation not allowed: {op}")
        if op == "drop_duplicates":
            df = df.drop_duplicates()
        elif op == "fill_null":
            c = step["col"]
            val = df[c].median() if step["strategy"] == "median" else df[c].mode()[0]
            df[c] = df[c].fillna(val)
        elif op == "standardize_category":
            c = step["col"]
            df[c] = df[c].str.strip().str.title()
        elif op == "parse_date":
            df[step["col"]] = pd.to_datetime(df[step["col"]], errors="coerce")
    return df