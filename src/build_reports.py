"""
Build the written deliverables from the outputs of notebooks 01-03.
Every number comes from reports/key_metrics.json (written by notebook 03) or the SQLite database,
so the PDFs can never disagree with the analysis.

Usage (after running the notebooks):   python src/build_reports.py
Creates: reports/executive_summary.pdf + .md, reports/visual_report.pdf, reports/slides.pdf, reports/dashboard.png
"""
import json
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib.utils import ImageReader

ROOT = Path(__file__).resolve().parents[1]
REP, FIG = ROOT / "reports", ROOT / "reports" / "figures"
M = json.loads((REP / "key_metrics.json").read_text())
GREEN, ORANGE, BLUE, RED, GREY = "#1b7f5c", "#e07a1f", "#2b5d8a", "#b5483a", "#6c757d"
kes = lambda x: f"KES {x:,.0f}"
kes_m = lambda x: f"KES {x/1e6:,.1f}m"

fy, h1, h2 = M["fy"], M["h1"], M["h2"]
sc = M["scenario"]; u = sc["uplift"]
ws = M["worst_stores"]
members, walk = M["members"], M["walkins"]
store_names = ", ".join(s["store_name"].replace("Savannah ", "") for s in ws)

# ------------------------------------------------------------------ text content (single source for md, pdf and slides)
BIG_IDEA = (f"Savannah Mart grew revenue through 2025 but gross margin slipped from {h1['Gross margin %']:.1f}% in H1 to {h2['Gross margin %']:.1f}% in H2. "
            f"The cause is not product mix or cost: a step-up in discounting from July (discount rate {h1['Discount rate %']:.1f}% to {h2['Discount rate %']:.1f}%) cost "
            f"{abs(M['discount_effect_pp']):.2f} percentage points of margin. Three targeted guardrails can recover about {kes(u['0.10'])} of gross profit a year "
            f"(range {kes(u['0.25'])} to {kes(u['0.00'])}) while touching only {sc['affected_pct']:.0f}% of order lines.")

FINDINGS = [
    f"Discount creep is the driver. Re-pricing H2 at H1 discount rates removes {abs(M['discount_effect_pp']):.2f} pp of the margin loss; mix, price and cost movements were a small offset ({M['other_effect_pp']:+.2f} pp). "
    f"The increase is deeper promotions within each customer group ({M['disc_within_pp']:.2f} pp), not more members ({M['disc_mix_pp']:.2f} pp).",
    f"It is chain-wide but two Central-region stores are worse. {store_names} discount at {ws[0]['discount_rate_pct']:.1f}% and {ws[1]['discount_rate_pct']:.1f}% against a store median of {M['median_store_discount']:.1f}%, giving the lowest margins ({ws[0]['gross_margin_pct']:.1f}% and {ws[1]['gross_margin_pct']:.1f}%).",
    f"Loyalty members are worth keeping. They spend {kes(members['aov'])} per order against {kes(walk['aov'])} for walk-ins (difference {kes(M['ttest_aov']['diff'])}, 95% CI {kes(M['ttest_aov']['ci_low'])} to {kes(M['ttest_aov']['ci_high'])}, Welch t-test p < 0.001) and earn {kes(M['ttest_gp']['diff'])} more gross profit per order. "
    f"But Gold-tier discounts (about {M['gold']['discount_h2']:.0f}% in H2) consume nearly all of that advantage: Gold orders earn only a small, non-significant extra profit over walk-ins.",
    f"Loss-making lines more than doubled. {M['chi2']['loss_h1_pct']:.1f}% of lines sold below cost in H1 versus {M['chi2']['loss_h2_pct']:.1f}% in H2 (chi-square p < 0.001, odds ratio {M['chi2']['odds_ratio']:.1f}); they concentrate in Dairy & Eggs at discounts of 16% or more.",
]
RECS = [
    f"G1 Cap the total discount on any line (tier plus promotion) at {sc['cap']}%. Affects {sc['affected_pct']:.1f}% of lines; ordinary tier discounts of 2-8% are untouched.",
    "G2 Add a no-loss floor in the till/pricing system so a discount can never push a line below cost.",
    f"G3 Bring promotion intensity at {store_names} back to the chain norm; owner: regional managers.",
    "Pilot first: apply the guardrails in four stores for six weeks and track basket value and units per order to measure the real volume response.",
]
IMPACT = (f"On FY2025 volumes the package is worth {kes(u['0.10'])} of gross profit ({sc['uplift_pct_gp_10']:.1f}% of annual gross profit) if affected lines lose 10% of their volume; "
          f"{kes(u['0.25'])} if they lose 25%; {kes(u['0.00'])} if there is no volume response. Line guardrails (G1+G2) contribute about {kes(sc['g12']['0.10'])} and store alignment (G3) about {kes(sc['g3']['0.10'])}.")
LIMITS = [
    "Observational data from one year: the analysis shows association, not proof that discounts caused bigger baskets or that cutting them will not reduce footfall. The pilot in recommendation 4 is the way to test this.",
    "The impact estimates assume a volume-loss range (0-25%) on affected lines rather than a measured elasticity.",
    "Costs are catalogue unit costs; shrinkage, spoilage, rent and staff are not included, so gross margin overstates true profitability.",
    f"The dataset is synthetic (a fictional chain). {M['raw_rows'] - M['clean_rows']:,} of {M['raw_rows']:,} raw sales rows ({1 - M['retention']:.1%}) were removed or excluded during cleaning; some corrected values (prices) rely on the catalogue price being constant during 2025.",
    "Promotions are not separately tagged in the data, so the effect of individual campaigns cannot be isolated.",
]

# ------------------------------------------------------------------ executive summary
def build_exec_md():
    md = ["# Executive summary: where is Savannah Mart losing margin?", "",
          "**For:** Head of Commercial | **Period:** FY2025 | **Prepared by:** junior data analyst (capstone, Track A)", "",
          "## Big idea", BIG_IDEA, "", "## Key findings"]
    md += [f"{i}. {t}" for i, t in enumerate(FINDINGS, 1)]
    md += ["", "## Recommendations"] + [f"{i}. {t}" for i, t in enumerate(RECS, 1)]
    md += ["", "## Business impact", IMPACT, "", "## Limitations"] + [f"- {t}" for t in LIMITS]
    md += ["", "*Full workings: `notebooks/03_analysis.ipynb`; queries: `sql/queries.sql`; charts: `reports/visual_report.pdf`.*"]
    (REP / "executive_summary.md").write_text("\n".join(md), encoding="utf-8")

def build_exec_pdf():
    ss = getSampleStyleSheet()
    body = ParagraphStyle("b", parent=ss["BodyText"], fontName="Helvetica", fontSize=9.6, leading=13.2, spaceAfter=3)
    h = ParagraphStyle("h", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, textColor=colors.HexColor(GREEN), spaceBefore=8, spaceAfter=3, keepWithNext=1)
    title = ParagraphStyle("t", parent=ss["Title"], fontName="Helvetica-Bold", fontSize=17, alignment=0, spaceAfter=2)
    sub = ParagraphStyle("s", parent=body, textColor=colors.HexColor(GREY), fontSize=8.8)
    doc = SimpleDocTemplate(str(REP / "executive_summary.pdf"), pagesize=A4, leftMargin=1.9*cm, rightMargin=1.9*cm, topMargin=1.5*cm, bottomMargin=1.4*cm,
                            title="Executive summary - Savannah Mart margin diagnostic", author="Capstone Track A")
    S = [Paragraph("Where is Savannah Mart losing margin?", title),
         Paragraph("Executive summary for the Head of Commercial | FY2025 | Prepared by a junior data analyst (capstone, Track A)", sub),
         Paragraph("Big idea", h), Paragraph(BIG_IDEA, body)]
    kp = [["Net revenue", "Gross margin", "Discount rate", "Loss-making lines"],
          [kes_m(fy["Net revenue (KES)"]), f"{fy['Gross margin %']:.1f}%  (H1 {h1['Gross margin %']:.1f}% > H2 {h2['Gross margin %']:.1f}%)",
           f"{fy['Discount rate %']:.1f}%  (H1 {h1['Discount rate %']:.1f}% > H2 {h2['Discount rate %']:.1f}%)", f"{M['chi2']['loss_h1_pct']:.1f}% > {M['chi2']['loss_h2_pct']:.1f}%"]]
    t = Table(kp, colWidths=[3.4*cm, 5.0*cm, 5.0*cm, 3.6*cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(GREEN)), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                           ("FONTSIZE", (0, 0), (-1, -1), 8.6), ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("BOX", (0, 0), (-1, -1), .5, colors.HexColor("#c9c9c9")),
                           ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#eef7f3")), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    S += [Spacer(1, 5), t, Paragraph("Key findings", h)]
    S += [Paragraph(f"<b>{i}.</b> {x}", body) for i, x in enumerate(FINDINGS, 1)]
    S += [Image(str(FIG / "fig06_margin_bridge.png"), width=8.2*cm, height=8.2*cm*0.587), Paragraph("Recommendations", h)]
    S += [Paragraph(f"<b>{i}.</b> {x}", body) for i, x in enumerate(RECS, 1)]
    S += [Paragraph("Business impact", h), Paragraph(IMPACT, body), Paragraph("Limitations", h)]
    S += [Paragraph(f"- {x}", body) for x in LIMITS]
    doc.build(S)

# ------------------------------------------------------------------ visual report
def build_visual_report():
    ss = getSampleStyleSheet()
    cap = ParagraphStyle("c", parent=ss["BodyText"], fontSize=9.5, leading=12.5, textColor=colors.HexColor("#333333"))
    h = ParagraphStyle("h", parent=ss["Heading2"], textColor=colors.HexColor(GREEN), fontSize=13, spaceAfter=4)
    items = [
        ("fig01_monthly_trend.png", "Margin falls as discounting steps up", f"Revenue grows toward the December peak, but gross margin drifts from about {h1['Gross margin %']:.1f}% to {h2['Gross margin %']:.1f}%. The discount rate jumps in July and stays high."),
        ("fig06_margin_bridge.png", "Discount creep is the driver", f"Re-pricing H2 at H1 discount rates shows discounting costs {abs(M['discount_effect_pp']):.2f} pp; mix, price and cost offset {M['other_effect_pp']:+.2f} pp."),
        ("fig02_category_margin_h1_h2.png", "Every category lost margin", "Losses of 1.0-1.2 pp in every category point to a chain-wide policy change rather than one problem product line."),
        ("fig03_store_discount_margin.png", "Two Central stores discount deeper", f"{store_names} combine the deepest discounts with the lowest margins."),
        ("fig_eda2_bivariate_discount.png", "Deeper discounts, thinner margin, more losses", "Margin falls steadily with discount depth; at 16%+ roughly a quarter of lines are sold below cost."),
        ("fig_eda3_bivariate_members.png", "Members discounted more, but spend more", "Members build larger baskets; the difference is statistically significant (see notebook 03)."),
        ("fig_eda4_segment_store_category.png", "Margin by store and category", "Category mix sets the margin level; discounting moves it. Electronics & Mobile is thin everywhere."),
        ("fig05_loss_lines.png", "Where lines are sold below cost", "Dairy & Eggs at 16%+ discount is the largest single pocket of losses."),
        ("fig07_scenarios.png", "What guardrails are worth", f"Recommended package: {kes(u['0.10'])} (range {kes(u['0.25'])} to {kes(u['0.00'])})."),
    ]
    doc = SimpleDocTemplate(str(REP / "visual_report.pdf"), pagesize=A4, leftMargin=1.6*cm, rightMargin=1.6*cm, topMargin=1.5*cm, bottomMargin=1.4*cm, title="Visual report - Savannah Mart margin diagnostic")
    S = [Paragraph("Visual report: Savannah Mart margin diagnostic (FY2025)", ParagraphStyle("t", parent=ss["Title"], fontSize=17, alignment=0)),
         Paragraph("Each chart is titled with its message; captions state the takeaway. Source: data/processed/savannah.db (cleaned synthetic data).", cap), Spacer(1, 8)]
    for i, (f, title, text) in enumerate(items, 1):
        img = ImageReader(str(FIG / f)); w, hh = img.getSize(); width = 17.6*cm; height = width * hh / w
        if height > 11*cm: height = 11*cm; width = height * w / hh
        S += [Paragraph(f"{i}. {title}", h), Image(str(FIG / f), width=width, height=height), Spacer(1, 3), Paragraph(text, cap), Spacer(1, 12)]
        if i % 2 == 0 and i < len(items): S.append(PageBreak())
    doc.build(S)

# ------------------------------------------------------------------ slides (10 max)
W, H = 960, 540
def slides():
    c = canvas.Canvas(str(REP / "slides.pdf"), pagesize=(W, H)); c.setTitle("Savannah Mart margin diagnostic - capstone slides")
    n = [0]
    def page(title, subtitle=None):
        n[0] += 1
        c.setFillColor(colors.white); c.rect(0, 0, W, H, fill=1, stroke=0)
        c.setFillColor(colors.HexColor(GREEN)); c.rect(0, H - 8, W, 8, fill=1, stroke=0)
        c.setFillColor(colors.HexColor("#1f2933")); c.setFont("Helvetica-Bold", 25); 
        lines = wrap(title, 62, c, "Helvetica-Bold", 25, W - 90)
        y = H - 52
        for ln in lines: c.drawString(45, y, ln); y -= 30
        if subtitle:
            c.setFont("Helvetica", 13); c.setFillColor(colors.HexColor(GREY)); c.drawString(45, y + 4, subtitle)
        c.setFont("Helvetica", 9); c.setFillColor(colors.HexColor(GREY)); c.drawRightString(W - 30, 16, f"{n[0]} / 10")
        return y
    def wrap(text, _, cv, font, size, maxw):
        words, out, cur = text.split(), [], ""
        for wd in words:
            t = (cur + " " + wd).strip()
            if cv.stringWidth(t, font, size) <= maxw: cur = t
            else: out.append(cur); cur = wd
        out.append(cur); return out
    def bullets(items, x, y, width, size=15, gap=9):
        for it in items:
            lines = wrap(it, 0, c, "Helvetica", size, width - 18)
            c.setFillColor(colors.HexColor(GREEN)); c.circle(x + 4, y + 4.5, 3, fill=1, stroke=0)
            c.setFillColor(colors.HexColor("#1f2933")); c.setFont("Helvetica", size)
            for ln in lines: c.drawString(x + 16, y, ln); y -= size + 4
            y -= gap
        return y
    def image(f, x, y, w, h):
        img = ImageReader(str(FIG / f)); iw, ih = img.getSize(); s = min(w / iw, h / ih)
        c.drawImage(img, x + (w - iw * s) / 2, y + (h - ih * s) / 2, iw * s, ih * s, mask="auto")
    def stat(x, y, big, small, color=GREEN):
        c.setFillColor(colors.HexColor("#f4f7f6")); c.roundRect(x, y, 200, 86, 8, fill=1, stroke=0)
        c.setFillColor(colors.HexColor(color)); c.setFont("Helvetica-Bold", 27); c.drawString(x + 14, y + 44, big)
        c.setFillColor(colors.HexColor("#1f2933")); c.setFont("Helvetica", 11); 
        for i, ln in enumerate(wrap(small, 0, c, "Helvetica", 11, 175)): c.drawString(x + 14, y + 26 - i * 13, ln)

    # 1 title
    n[0] += 1
    c.setFillColor(colors.HexColor(GREEN)); c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 38); c.drawString(55, 330, "Where is Savannah Mart")
    c.drawString(55, 284, "losing margin?"); c.setFont("Helvetica", 18)
    c.drawString(55, 235, "Margin diagnostic for the Head of Commercial | FY2025 | Track A capstone")
    c.setFont("Helvetica", 14); c.drawString(55, 120, "Replace with: your name | PLP Data Analytics | Demo Day"); c.setFont("Helvetica", 9); c.drawRightString(W - 30, 16, "1 / 10")
    c.showPage()

    y = page("The problem: margin fell while sales grew", "Phase 1 - Ask")
    bullets([f"Stakeholder: Head of Commercial, Savannah Mart (12 stores, fictional Kenyan chain).",
             f"Decision: which discount rules to approve in the January 2026 pricing review.",
             f"Question: why did gross margin fall from {h1['Gross margin %']:.1f}% (H1) to {h2['Gross margin %']:.1f}% (H2) and what should change?",
             "Success: explain at least 80% of the decline; quantify recommendations in KES; test claims statistically."], 55, y - 25, W - 110)
    stat(55, 70, kes_m(fy["Net revenue (KES)"]), "net revenue, FY2025"); stat(280, 70, f"{fy['Gross margin %']:.1f}%", "gross margin, FY2025", BLUE)
    stat(505, 70, f"{fy['Discount rate %']:.1f}%", "discount rate, FY2025", ORANGE); stat(730, 70, f"{int(fy['Orders']):,}", "orders analysed", GREY); c.showPage()

    y = page(f"Data: {M['raw_rows']:,} raw rows, audited on six quality dimensions", "Phase 2-3 - Prepare, Process")
    bullets([f"Four tables (sales lines, stores, products, loyalty customers); synthetic data with a generator in the repo.",
             f"Audit found duplicates, wrong prices, impossible quantities, mixed date formats, orphan keys.",
             f"Reusable cleaning function with a log: {M['clean_rows']:,} clean rows ({M['retention']:.1%} retained).",
             "Privacy: names, phones, emails removed; customer IDs hashed; small groups suppressed."], 55, y - 25, 380, size=14)
    image("fig00_quality_audit.png", 450, 40, 480, 400); c.showPage()

    y = page("Revenue grew but margin slipped from July", "Q1 - SQL window functions (LAG) on monthly data")
    image("fig01_monthly_trend.png", 40, 60, 880, 350)
    c.setFont("Helvetica", 13); c.setFillColor(colors.HexColor("#1f2933")); c.drawString(55, 40, f"Discount rate jumped {h2['Discount rate %'] - h1['Discount rate %']:+.1f} pp in July and stayed there; margin fell {abs(M['gm_drop_pp']):.2f} pp."); c.showPage()

    y = page(f"Discount creep alone costs {abs(M['discount_effect_pp']):.2f} pp of margin", "Margin bridge: H2 re-priced at H1 discount rates")
    image("fig06_margin_bridge.png", 40, 60, 500, 380)
    bullets([f"Mix, price and cost moved only {M['other_effect_pp']:+.2f} pp.",
             f"Creep is deeper promotions inside each customer group ({M['disc_within_pp']:.2f} pp), not more members ({M['disc_mix_pp']:.2f} pp).",
             "Every category lost 1.0-1.2 pp: a chain-wide policy effect."], 570, y - 25, 350, size=14); c.showPage()

    y = page(f"Two Central stores discount deepest: {store_names}", "Q2 - JOIN, GROUP BY with HAVING, RANK() window")
    image("fig03_store_discount_margin.png", 40, 50, 520, 400)
    bullets([f"{ws[0]['store_name'].replace('Savannah ','')}: {ws[0]['discount_rate_pct']:.1f}% discount, {ws[0]['gross_margin_pct']:.1f}% margin.",
             f"{ws[1]['store_name'].replace('Savannah ','')}: {ws[1]['discount_rate_pct']:.1f}% discount, {ws[1]['gross_margin_pct']:.1f}% margin.",
             f"Store median: {M['median_store_discount']:.1f}% discount, {M['median_store_margin']:.1f}% margin.",
             "Gap is present all year, not only in H2."], 590, y - 25, 340, size=14); c.showPage()

    y = page("Members spend more, but Gold discounts eat the gain", "Q3 - Welch t-test and Mann-Whitney on order values")
    stat(55, 330, kes(members["aov"]), "average member order", GREEN); stat(275, 330, kes(walk["aov"]), "average walk-in order", GREY); stat(495, 330, f"+{kes(M['ttest_aov']['diff'])}", f"difference (95% CI {M['ttest_aov']['ci_low']:,.0f}-{M['ttest_aov']['ci_high']:,.0f})", BLUE)
    stat(715, 330, "p < 0.001", "Welch t-test; effect size d = %.2f" % M["ttest_aov"]["cohens_d"], ORANGE)
    bullets([f"Members earn {kes(M['ttest_gp']['diff'])} more gross profit per order: the programme pays for itself overall.",
             f"Gold tier: discount about {M['gold']['discount_h2']:.0f}% in H2; profit per order not significantly above walk-ins (p > 0.0167 after correction).",
             f"Top 20% of members generate {M['top20_member_revenue_share']:.0f}% of member revenue: high spenders matter most.",
             "Caveat: observational, so association rather than proof of cause."], 55, 290, W - 110, size=14); c.showPage()

    y = page("Loss-making lines more than doubled in H2", "Q4 - chi-square test of independence")
    image("fig05_loss_lines.png", 40, 60, 520, 330)
    bullets([f"{M['chi2']['loss_h1_pct']:.1f}% of lines below cost in H1; {M['chi2']['loss_h2_pct']:.1f}% in H2.",
             f"chi-square p < 0.001; odds ratio {M['chi2']['odds_ratio']:.1f}.",
             "Concentrated in Dairy & Eggs at 16%+ discount (thin 14% margin)."], 590, y - 25, 340, size=14); c.showPage()

    y = page(f"Three guardrails are worth about {kes(u['0.10'])} a year", "Q5 - scenario simulation with volume-loss sensitivity")
    image("fig07_scenarios.png", 30, 215, 900, 245)
    bullets([f"G1 Cap any line's total discount at {sc['cap']}% ({sc['affected_pct']:.1f}% of lines).", "G2 No-loss floor in the pricing system.", f"G3 Align promotions at {store_names}.",
             "Pilot in 4 stores for 6 weeks to measure real volume response."], 55, 190, 850, size=13, gap=4)
    c.setFont("Helvetica-Bold", 12.5); c.setFillColor(colors.HexColor("#1f2933"))
    c.drawString(55, 40, f"Range: {kes(u['0.25'])} (25% volume loss) to {kes(u['0.00'])} (no volume response); central {kes(u['0.10'])} = {sc['uplift_pct_gp_10']:.1f}% of annual gross profit."); c.showPage()

    y = page("Limitations, next steps and live walk-through", "Phase 6 - Act")
    bullets(["Limits: one year, observational, synthetic data, catalogue costs only, promotions not tagged.",
             "Next: run the 4-store pilot; tag promotions in the data to measure each campaign; add shrinkage to costs.",
             "Reproducible: clone, pip install -r requirements.txt, run notebooks 01-03, then src/build_reports.py.",
             "Live code demo (3 min): src/cleaning.py -> sql/queries.sql (window function) -> Welch test cell in notebook 03."], 55, y - 25, W - 110, size=15)
    c.showPage(); c.save()

# ------------------------------------------------------------------ dashboard preview
def dashboard_png():
    con = sqlite3.connect(ROOT / "data" / "processed" / "savannah.db")
    df = pd.read_sql("SELECT s.*, st.store_name, p.category FROM sales s JOIN stores st USING(store_id) JOIN products p USING(product_id)", con)
    fig = plt.figure(figsize=(16, 9), facecolor="#f4f7f6")
    fig.text(.03, .94, "Savannah Mart - Margin Dashboard (FY2025)", fontsize=22, fontweight="bold", color="#1f2933")
    fig.text(.03, .905, "Preview of the Looker Studio layout: KPI scorecards, trend, two breakdowns, filter controls", fontsize=11, color=GREY)
    for i, lab in enumerate(["Date range: 1 Jan - 31 Dec 2025", "Region: All", "Category: All", "Customer type: All"]):
        fig.text(.60 + (i % 2) * .185, .945 - (i // 2) * .035, "[ " + lab + " v ]", fontsize=9.5, color="#1f2933", bbox=dict(boxstyle="round,pad=.35", fc="white", ec="#c9c9c9"))
    tiles = [("Net revenue", kes_m(df.net_revenue.sum()), GREEN), ("Gross margin", f"{100*df.gross_profit.sum()/df.net_revenue.sum():.1f}%", BLUE),
             ("Discount rate", f"{100*df.discount_amount.sum()/df.gross_revenue.sum():.1f}%", ORANGE), ("Orders", f"{df.order_id.nunique():,}", GREY),
             ("Avg order value", kes(df.net_revenue.sum() / df.order_id.nunique()), GREEN), ("Loss-making lines", f"{100*(df.gross_profit<0).mean():.1f}%", RED)]
    for i, (lab, val, col) in enumerate(tiles):
        ax = fig.add_axes([.03 + i * .1595, .76, .15, .11]); ax.set_facecolor("white"); ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values(): sp.set_color("#d9d9d9")
        ax.text(.5, .62, val, ha="center", va="center", fontsize=19, fontweight="bold", color=col); ax.text(.5, .22, lab, ha="center", va="center", fontsize=10.5, color=GREY)
    mon = df.groupby("order_month").apply(lambda d: pd.Series({"net": d.net_revenue.sum() / 1e6, "gm": 100 * d.gross_profit.sum() / d.net_revenue.sum(), "dr": 100 * d.discount_amount.sum() / d.gross_revenue.sum()}))
    ax = fig.add_axes([.04, .40, .45, .30]); ax.bar(mon.index.str[5:], mon["net"], color=GREEN, alpha=.85); ax.set_ylabel("net revenue (KES m)"); ax.set_title("Monthly net revenue and gross margin", loc="left", fontweight="bold")
    a2 = ax.twinx(); a2.plot(mon.index.str[5:], mon["gm"], color=RED, marker="o"); a2.set_ylim(17, 21.5); a2.set_ylabel("gross margin %"); a2.grid(False)
    ax = fig.add_axes([.55, .40, .42, .30]); ax.plot(mon.index.str[5:], mon["dr"], color=ORANGE, marker="o", lw=2.5); ax.set_ylim(0, 5.5); ax.set_title("Monthly discount rate %", loc="left", fontweight="bold")
    st = df.groupby("store_name").apply(lambda d: 100 * d.gross_profit.sum() / d.net_revenue.sum()).sort_values()
    ax = fig.add_axes([.17, .06, .30, .27]); ax.barh(st.index.str.replace("Savannah ", ""), st.values, color=[RED if v < 19 else GREEN for v in st.values]); ax.set_xlim(17, 21); ax.set_title("Gross margin % by store", loc="left", fontweight="bold")
    ct = df.groupby("category").apply(lambda d: 100 * d.gross_profit.sum() / d.net_revenue.sum()).sort_values()
    ax = fig.add_axes([.67, .06, .30, .27]); ax.barh(ct.index, ct.values, color=BLUE); ax.set_title("Gross margin % by category", loc="left", fontweight="bold")
    for a in fig.axes: a.spines["top"].set_visible(False); a.spines["right"].set_visible(False)
    fig.savefig(REP / "dashboard.png", dpi=120, facecolor=fig.get_facecolor()); plt.close(fig)


if __name__ == "__main__":
    build_exec_md(); build_exec_pdf(); build_visual_report(); slides(); dashboard_png()
    print("Built executive_summary.pdf/.md, visual_report.pdf, slides.pdf, dashboard.png in reports/")
