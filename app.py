import os, uuid, json
import streamlit as st, pandas as pd
import plotly.express as px
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from dotenv import load_dotenv; load_dotenv(override=True)

st.set_page_config(page_title="AI Data Analyst", layout="wide")

try:
    for k in ("GEMINI_API_KEY", "DATABASE_URL"):
        if k in st.secrets:
            os.environ[k] = st.secrets[k]
except Exception:
    pass

from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.types import Command
from graph import build_graph
from storage import init_storage, save_df, load_df
from tools.pdf import build_pdf


@st.cache_resource
def get_graph():
    pool = ConnectionPool(
        os.environ["DATABASE_URL"],
        min_size=1,
        max_size=5,
        max_idle=60,                                   # drop connections idle for 60s
        max_lifetime=300,                              # recycle every 5 minutes
        check=ConnectionPool.check_connection,         # test a connection before handing it out
        kwargs={
            "autocommit": True,
            "prepare_threshold": 0,
            "row_factory": dict_row,
            "keepalives": 1,
            "keepalives_idle": 30,
            "keepalives_interval": 10,
            "keepalives_count": 5,
        },
    )
    cp = PostgresSaver(pool)
    cp.setup()
    init_storage()
    return build_graph(cp)


graph = get_graph()
st.title("AI Data Analyst")

if "run" not in st.session_state:
    st.session_state.run = st.query_params.get("run") or str(uuid.uuid4())
    st.query_params["run"] = st.session_state.run

if st.sidebar.button("Start a new analysis"):
    new_id = str(uuid.uuid4())
    st.session_state.run = new_id
    st.query_params["run"] = new_id
    st.rerun()

st.sidebar.caption(f"Run id: {st.session_state.run[:8]}")
config = {"configurable": {"thread_id": st.session_state.run}}
state = graph.get_state(config)


def resume(value):
    with st.spinner("Working..."):
        graph.invoke(Command(resume=value), config)
    st.rerun()


# ---------- 1. New run: upload ----------
if not state.values:
    file = st.file_uploader("Upload CSV or Excel", type=["csv", "xlsx"])
    question = st.text_input("Ask a question", "What changed most recently, and why?")
    if file:
        df = pd.read_csv(file) if file.name.endswith(".csv") else pd.read_excel(file)
        if len(df) > 200_000:
            st.error("File too large (max 200k rows)"); st.stop()
        st.dataframe(df.head())
        if st.button("Start analysis"):
            for c in df.select_dtypes("object"):
                df[c] = df[c].where(df[c].isna(), df[c].astype(str))
            with st.spinner("Profiling and inferring columns..."):
                graph.invoke({"question": question, "dataset_id": save_df(df)}, config)
            st.rerun()

# ---------- 2. Paused at an interrupt ----------
elif state.next:
    interrupts = state.tasks[0].interrupts if state.tasks else []
    if not interrupts:
        st.warning("This run stopped before finishing (for example an API error).")
        if st.button("Retry from the last step"):
            with st.spinner("Retrying..."):
                graph.invoke(None, config)
            st.rerun()
        st.stop()

    payload = interrupts[0].value
    st.subheader("Data quality summary")
    st.write(state.values.get("profile_summary", ""))

    if payload["type"] == "confirm_schema":
        st.subheader("Confirm what to analyze")
        prop = payload["proposal"]
        cols = list(state.values["profile"]["columns"].keys())
        if prop.get("domain_guess"):
            st.caption(f"Looks like: {prop['domain_guess']}")

        time_opts = ["(none)"] + cols
        time_idx = time_opts.index(prop["time_col"]) if prop.get("time_col") in cols else 0
        time_col = st.selectbox("Time column (optional)", time_opts, index=time_idx)
        metric_col = st.selectbox("Metric column", cols,
                                  index=cols.index(prop["metric_col"]) if prop["metric_col"] in cols else 0)
        agg = st.selectbox("How to combine", ["sum", "mean"],
                           index=0 if prop.get("agg", "sum") == "sum" else 1,
                           help="Use mean for rates, e.g. a 0/1 default or readmitted column")
        dims = st.multiselect("Dimensions to compare", [c for c in cols if c != metric_col],
                              default=[d for d in prop.get("dimensions", []) if d in cols and d != metric_col])

        if st.button("Confirm and continue"):
            if not dims:
                st.error("Pick at least one dimension.")
            else:
                resume({"schema": {"time_col": None if time_col == "(none)" else time_col,
                                   "metric_col": metric_col, "agg": agg,
                                   "dimensions": dims, "domain_guess": prop.get("domain_guess", "")}})

    elif payload["type"] == "approve_cleaning":
        st.subheader("Proposed cleaning plan (editable)")
        edited = st.text_area("JSON plan", json.dumps(payload["plan"], indent=2), height=220)
        c1, c2 = st.columns(2)
        if c1.button("Approve and run analysis"):
            try:
                plan = json.loads(edited)
            except json.JSONDecodeError:
                st.error("The plan is not valid JSON.")
            else:
                resume({"approved": True, "plan": plan})
        if c2.button("Skip cleaning"):
            resume({"approved": False, "plan": []})

# ---------- 3. Finished ----------
else:
    v = state.values
    facts = v["facts"]
    st.subheader("Analysis"); st.write(v["analysis"])

    if "contributors" in facts:
        rows = pd.DataFrame(facts["contributors"])
        rows["label"] = rows["dimension"] + ": " + rows["segment"].astype(str)
        value_col, title = "effect", f"Top contributors to change ({facts['period_prev']} to {facts['period_last']})"
    else:
        rows = pd.DataFrame(facts["segments"])
        rows["label"] = rows["dimension"] + ": " + rows["segment"].astype(str)
        value_col, title = "diff_vs_overall", "Segments that differ most from the overall average"

    st.plotly_chart(px.bar(rows, x=value_col, y="label", orientation="h", title=title), use_container_width=True)
    st.dataframe(rows.drop(columns=["label"]))

    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.barh(rows["label"], rows[value_col], color="#4C78A8")
    ax.set_title(title); fig.tight_layout(); fig.savefig("chart.png"); plt.close(fig)
    pdf = build_pdf(v["report"], "chart.png")
    with open(pdf, "rb") as f:
        st.download_button("Download PDF report", f, "report.pdf")