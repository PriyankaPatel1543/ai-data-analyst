from typing import TypedDict, Any
from langgraph.graph import StateGraph, START, END
from tools.profiling import profile_dataset
from tools.cleaning import apply_cleaning
from tools.rootcause import root_cause
from tools.anomaly import detect_anomalies
from agents.agents import *

class State(TypedDict, total=False):
    question: str; df: Any; profile: dict; profile_summary: str
    cleaning_plan: list; clean_df: Any; rootcause: dict
    anomalies: list; analysis: str; report: dict

def n_profile(s):  p = profile_dataset(s["df"]); return {"profile": p, "profile_summary": profiling_agent(p)}
def n_plan(s):     return {"cleaning_plan": cleaning_agent(s["profile"])}
def n_clean(s):    return {"clean_df": apply_cleaning(s["df"], s["cleaning_plan"])}
def n_analyze(s):
    rc = root_cause(s["clean_df"]); an = detect_anomalies(s["clean_df"])
    return {"rootcause": rc, "anomalies": an, "analysis": analytics_agent(s["question"], rc, an)}
def n_report(s):   return {"report": report_agent(s["question"], s["analysis"], s["profile_summary"])}

# Phase 1: up to the cleaning proposal (user approves in the UI)
g1 = StateGraph(State)
g1.add_node("profile", n_profile); g1.add_node("plan", n_plan)
g1.add_edge(START, "profile"); g1.add_edge("profile", "plan"); g1.add_edge("plan", END)
phase1 = g1.compile()

# Phase 2: after approval
g2 = StateGraph(State)
g2.add_node("clean", n_clean); g2.add_node("analyze", n_analyze); g2.add_node("report", n_report)
g2.add_edge(START, "clean"); g2.add_edge("clean", "analyze")
g2.add_edge("analyze", "report"); g2.add_edge("report", END)
phase2 = g2.compile()