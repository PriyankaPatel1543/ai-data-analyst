import streamlit as st, pandas as pd, json
from dotenv import load_dotenv; load_dotenv(override=True)
from graph import phase1, phase2
from tools.pdf import monthly_chart, build_pdf
import plotly.express as px

st.set_page_config(page_title="AI Data Analyst", layout="wide")
st.title("AI Data Analyst")

file = st.file_uploader("Upload CSV or Excel", type=["csv", "xlsx"])
question = st.text_input("Ask a question", "Why did revenue decrease last month?")

if file:
    df = pd.read_csv(file) if file.name.endswith(".csv") else pd.read_excel(file)
    if len(df) > 200_000: st.error("File too large (max 200k rows)"); st.stop()
    st.dataframe(df.head())

    if st.button("Step 1: Profile & propose cleaning"):
        with st.spinner("Profiling..."):
            st.session_state.s1 = phase1.invoke({"question": question, "df": df})

    if "s1" in st.session_state:
        s1 = st.session_state.s1
        st.subheader("Data quality summary"); st.write(s1["profile_summary"])
        st.subheader("Proposed cleaning plan (editable)")
        edited = st.text_area("JSON plan", json.dumps(s1["cleaning_plan"], indent=2), height=200)

        if st.button("Approve & run analysis"):
            with st.spinner("Analyzing..."):
                s1["cleaning_plan"] = json.loads(edited)
                st.session_state.s2 = phase2.invoke(s1)

    if "s2" in st.session_state:
        s2 = st.session_state.s2
        st.subheader("Analysis"); st.write(s2["analysis"])
        monthly = s2["clean_df"].assign(month=lambda d: pd.to_datetime(d["date"]).dt.to_period("M").astype(str)) \
                                .groupby("month")["revenue"].sum().reset_index()
        st.plotly_chart(px.line(monthly, x="month", y="revenue", markers=True, title="Monthly revenue"))
        st.subheader("Top contributors to change"); st.json(s2["rootcause"]["contributors"])
        s2["clean_df"]["date"] = pd.to_datetime(s2["clean_df"]["date"])
        chart = monthly_chart(s2["clean_df"])
        pdf = build_pdf(s2["report"], chart)
        st.download_button("Download PDF report", open(pdf, "rb"), "report.pdf")