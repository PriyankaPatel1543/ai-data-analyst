import pandas as pd
def profile_dataset(df: pd.DataFrame) -> dict:
    return {
        "rows": len(df),
        "columns": {c: {"dtype": str(df[c].dtype),
                        "null_pct": round(df[c].isna().mean()*100, 2),
                        "unique": int(df[c].nunique())} for c in df.columns},
        "duplicates": int(df.duplicated().sum()),
        "category_samples": {c: df[c].dropna().unique()[:15].tolist()
                             for c in df.select_dtypes("object").columns
                             if df[c].nunique() < 30},
    }