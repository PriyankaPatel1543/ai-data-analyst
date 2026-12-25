from tools.utils import to_native
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt
from storage import load_df, save_df
from tools.profiling import profile_dataset
from tools.cleaning import apply_cleaning
from tools.analysis import change_decomposition, segment_profile
from agents.agents import *

class State(TypedDict, total=False):
    question: str; dataset_id: str; profile: dict; profile_summary: str
    schema_proposal: dict; schema: dict
    cleaning_plan: list; clean_id: str
    facts: dict; analysis: str; report: dict

def n_profile(s):
    p = to_native(profile_dataset(load_df(s["dataset_id"])))
    return {"profile": p, "profile_summary": profiling_agent(p)}

def n_infer(s):
    raw = schema_agent(s["profile"], s["question"])
    return {"schema_proposal": to_native(validate_schema(raw, s["profile"]))}

def n_confirm_schema(s):
    decision = interrupt({"type": "confirm_schema", "proposal": s["schema_proposal"]})
    return {"schema": decision["schema"]}

def n_plan(s):
    return {"cleaning_plan": cleaning_agent(s["profile"])}

def n_approve(s):
    d = interrupt({"type": "approve_cleaning", "plan": s["cleaning_plan"]})
    return {"cleaning_plan": d["plan"] if d["approved"] else []}

def n_clean(s):
    clean = apply_cleaning(load_df(s["dataset_id"]), s["cleaning_plan"])
    return {"clean_id": save_df(clean)}

def n_change(s):
    sc = s["schema"]
    return {"facts": to_native(change_decomposition(load_df(s["clean_id"]), sc["time_col"],
                                                    sc["metric_col"], sc["agg"], sc["dimensions"]))}

def n_segments(s):
    sc = s["schema"]
    return {"facts": to_native(segment_profile(load_df(s["clean_id"]), sc["metric_col"], sc["dimensions"]))}

def n_explain(s):
    return {"analysis": analytics_agent(s["question"], s["facts"], [])}

def n_report(s):
    return {"report": report_agent(s["question"], s["analysis"], s["profile_summary"])}

def route(s):
    return "change" if s["schema"].get("time_col") else "segments"

g = StateGraph(State)
for name, fn in [("profile", n_profile), ("infer", n_infer), ("confirm_schema", n_confirm_schema),
                 ("plan", n_plan), ("approve", n_approve), ("clean", n_clean),
                 ("change", n_change), ("segments", n_segments),
                 ("explain", n_explain), ("report", n_report)]:
    g.add_node(name, fn)

g.add_edge(START, "profile"); g.add_edge("profile", "infer")
g.add_edge("infer", "confirm_schema"); g.add_edge("confirm_schema", "plan")
g.add_edge("plan", "approve"); g.add_edge("approve", "clean")
g.add_conditional_edges("clean", route, {"change": "change", "segments": "segments"})
g.add_edge("change", "explain"); g.add_edge("segments", "explain")
g.add_edge("explain", "report"); g.add_edge("report", END)

def build_graph(checkpointer):
    return g.compile(checkpointer=checkpointer)