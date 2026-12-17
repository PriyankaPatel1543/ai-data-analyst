import duckdb, sqlglot
from sqlglot import exp

def run_sql(df, query: str, limit=500):
    tree = sqlglot.parse_one(query, read="duckdb")
    if not isinstance(tree, exp.Select):
        raise ValueError("Only SELECT queries are allowed")
    con = duckdb.connect(":memory:")
    con.register("data", df)
    return con.execute(f"SELECT * FROM ({query}) LIMIT {limit}").df()