# AI Data Analyst

An AI-powered data analyst that takes a CSV, cleans it with human approval, finds the root cause of a revenue change, and produces a PDF report.

**Key design idea:** the LLM plans and explains, but deterministic, tested code computes every number, so the system doesn't hallucinate figures.

## How it works

1. Upload a CSV or Excel file and ask a question (e.g. "Why did revenue decrease last month?")
2. **Profiling:** code computes nulls, duplicates and categories, and the LLM summarizes data quality
3. **Cleaning plan:** the LLM proposes a structured JSON plan, using only whitelisted operations
4. **Human approval:** you review and edit the plan before anything is applied
5. **Root-cause analysis:** month-over-month change decomposed by region and product, ranked by contribution
6. **Anomaly detection:** IsolationForest on daily revenue
7. **Report:** the LLM explains the findings using only the computed facts, and a PDF is generated

## Tech stack

Python, LangGraph, Streamlit, pandas, DuckDB, sqlglot, scikit-learn, Plotly, fpdf2, Google Gemini API

## Testing

A synthetic dataset has a planted problem (West + Gadget drops 50% in November). A pytest asserts the root-cause tool finds it.

## Security choices

- Cleaning runs only whitelisted operations from a JSON plan, never generated code
- SQL tool allows SELECT only (validated with sqlglot)
- Prompts instruct the model to ignore instructions found inside data
- Upload size limit; API keys kept out of git

## Setup

```
pip install -r requirements.txt
```

Create a `.env` file containing `GEMINI_API_KEY=your_key`, then:

```
python data/make_data.py
streamlit run app.py
```

## Roadmap (not built yet)

- Sandboxed Python execution (Docker/E2B)
- Durable approvals with the LangGraph Postgres checkpointer and `interrupt()`
- Background jobs (Celery), auth, scheduled analyses
- Database connectors with read-only credentials
- Eval suite across many synthetic datasets