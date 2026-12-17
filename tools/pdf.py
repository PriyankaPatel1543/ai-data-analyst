# tools/pdf.py
from fpdf import FPDF
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

def monthly_chart(df, path="chart.png"):
    m = df.assign(month=df["date"].dt.to_period("M").astype(str)).groupby("month")["revenue"].sum()
    m.plot(kind="bar", figsize=(8, 3.5), color="#4C78A8"); plt.title("Monthly revenue")
    plt.tight_layout(); plt.savefig(path); plt.close(); return path

def build_pdf(report: dict, chart_path: str, out="report.pdf"):
    pdf = FPDF(); pdf.add_page(); pdf.set_auto_page_break(True, 15)
    def block(title, text):
        pdf.set_font("Helvetica", "B", 13); pdf.cell(0, 9, title, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 11); pdf.multi_cell(0, 6, text); pdf.ln(3)
    pdf.set_font("Helvetica", "B", 18); pdf.multi_cell(0, 10, report["title"]); pdf.ln(3)
    block("Executive Summary", report["executive_summary"])
    pdf.image(chart_path, w=180); pdf.ln(3)
    block("Key Findings", "\n".join(f"- {x}" for x in report["key_findings"]))
    block("Recommendations", "\n".join(f"- {x}" for x in report["recommendations"]))
    block("Caveats", "\n".join(f"- {x}" for x in report["caveats"]))
    pdf.output(out); return out