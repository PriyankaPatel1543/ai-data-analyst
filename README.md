# AI Data Analyst

An AI-powered data analyst for tabular data. Upload a CSV or Excel file, confirm what to analyze, approve an AI-proposed cleaning plan, and get a root-cause analysis with a downloadable PDF report.

**Live demo (v1, sales data):** https://ai-data-analyst15.streamlit.app/

**Key design idea:** the LLM plans and explains, but deterministic, tested code computes every number, so results are not hallucinated.

## Versions

| Version | Branch | Status |
|---|---|---|
| v1: sales-focused, two LangGraph graphs | `main` | Deployed |
| v2: generic datasets, one graph with `interrupt()` and Postgres | `generic-langgraph` | Working locally, not yet deployed |

## v2 workflow (single LangGraph)

profile, infer schema, **confirm schema (pause)**, plan cleaning, **approve cleaning (pause)**, clean, then a conditional branch:

- time column present: period-over-period change decomposition
- no time column: segment comparison against the overall average

then explain, report, PDF.

- An LLM proposes the metric, time column and dimensions. Code validates them against the real columns, and the user confirms.
- `interrupt()` pauses the graph at the two approval steps.
- A Postgres checkpointer saves state, so a run can be resumed from its URL (`?run=...`) after a refresh or restart.
- Datasets are stored in Postgres as Parquet, and the graph state holds only a `dataset_id`.
- The change decomposition handles sums and averages or rates, splitting a rate change into rate effect and mix effect.

## v1 workflow

Two graphs: profile and propose a cleaning plan, then (after human approval in the UI) clean, run root cause and anomaly detection, explain and report.

## Tech stack

Python, Streamlit, LangGraph, PostgreSQL (Neon), pandas, scikit-learn, Plotly, matplotlib, fpdf2, pydantic, Google Gemini API, pytest, GitHub, Streamlit Cloud

## Testing

Synthetic datasets with a planted cause (for example, West + Gadget drops 50% in November). Pytest checks that the analysis tools name the planted segment.

## Security choices

- Cleaning runs only whitelisted operations from a JSON plan, never generated code
- The SQL tool allows SELECT only (validated with sqlglot)
- Prompts tell the model to ignore instructions found inside data
- LLM schema proposals are validated by code before use
- Upload size limit; secrets kept out of git

## Setup

```
pip install -r requirements.txt
```

Create a `.env` file with:

```
GEMINI_API_KEY=your_key
DATABASE_URL=your_postgres_connection_string
```

Then run:

```
streamlit run app.py
```

## Known limitations

- Compares only the last two periods, with no significance testing or seasonality handling
- No auth or per-user isolation
- Not for real medical or financial data without privacy review
- Evaluated on a few synthetic datasets, not a full eval suite

## Roadmap

- Privacy mode (detect and mask identifier columns)
- Natural-language-to-SQL (the safe SQL tool exists but is not wired into the UI)
- Sandboxed Python execution
- Eval suite across many synthetic datasets
- Scheduled analyses, database connectors, authentication