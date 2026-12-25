import io, os, uuid, psycopg, pandas as pd

def _conn():
    return psycopg.connect(os.environ["DATABASE_URL"], autocommit=True)

def init_storage():
    with _conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS datasets
                     (id text PRIMARY KEY, data bytea, created_at timestamptz DEFAULT now())""")

def save_df(df: pd.DataFrame) -> str:
    buf = io.BytesIO(); df.to_parquet(buf)
    did = str(uuid.uuid4())
    with _conn() as c:
        c.execute("INSERT INTO datasets (id, data) VALUES (%s, %s)", (did, buf.getvalue()))
    return did

def load_df(did: str) -> pd.DataFrame:
    with _conn() as c:
        row = c.execute("SELECT data FROM datasets WHERE id = %s", (did,)).fetchone()
    return pd.read_parquet(io.BytesIO(row[0]))