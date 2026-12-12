# Savannah Mart: where is the margin leaking?

**PLP Data Analytics capstone | Track A | Retail margin and discount diagnostic**

> Replace the placeholders in **Author** and **Dashboard** below before submitting.

## Business problem

Savannah Mart is a (fictional) 12-store Kenyan supermarket chain. Sales grew through 2025, yet **gross margin fell from 20.1% in H1 to 19.0% in H2**. The Head of Commercial must decide in the January 2026 pricing review which discount rules to change. This project answers: *where is the margin leaking, why, and what are the guardrails worth?*

| Phase 1 brief | |
|---|---|
| Stakeholder | Head of Commercial |
| Decision | Which discount guardrails to approve for 2026 |
| Analytical questions | Q1 How did revenue, discount rate and margin move? Q2 Which stores and categories lose most? Q3 Do loyalty members' bigger baskets pay for their discounts? Q4 How much is sold below cost, and where? Q5 What are guardrails worth? |
| Success criteria | Explain at least 80% of the margin decline; quantify recommendations in KES with a range; at least one formal statistical test, correctly interpreted |

Full brief: [`docs/project_brief.md`](docs/project_brief.md)

## Key findings

All figures come from `reports/key_metrics.json`, produced by notebook 03.

1. **Discount creep is the driver.** The discount rate stepped up from 3.1% to 4.5% in July and stayed there. Re-pricing H2 at H1 discount rates shows it costs **1.16 pp** of margin (the whole net decline is 1.06 pp; mix and cost offset +0.10 pp).
2. **Two Central-region stores discount deepest:** Kerugoya (4.8%) and Thika Road (4.7%) versus a 3.7% store median, giving the lowest margins in the chain.
3. **Members are worth keeping but Gold stacking leaks.** Members' orders are KES 557 larger (95% CI 519 to 595; Welch t-test p < 0.001) and earn KES 59 more gross profit per order. Gold orders, however, earn only a small, non-significant extra profit over walk-ins.
4. **Loss-making lines more than doubled** (0.8% to 1.9% of lines; chi-square p < 0.001), concentrated in Dairy & Eggs at 16%+ discount.
5. **Recommendation:** cap total line discounts at 15%, add a no-loss floor, and align promotions at the two outlier stores. Estimated gross-profit uplift **KES 83,923** (range KES 66,093 to 95,809 depending on volume response) on FY2025 volumes, touching 4.5% of lines. Pilot before rollout.

## Tools

Python 3.11+ (pandas, NumPy, SciPy, Matplotlib, Seaborn), SQLite, Jupyter, openpyxl, ReportLab, Looker Studio (dashboard).

## Repository structure

```
.
├── README.md
├── requirements.txt
├── data/
│   ├── README.md              data source, licence, date, grain, Ethics and Privacy Statement
│   ├── generate_data.py       synthetic data generator (seed 42)
│   ├── raw/                   4 raw CSVs (deliberately messy)
│   └── processed/             savannah.db (SQLite, rebuilt by notebook 01)
├── src/
│   ├── cleaning.py            reusable cleaning function -> (clean tables, cleaning log); six-dimension audit; SQLite loader
│   └── build_reports.py       builds PDFs, slides and dashboard preview from the notebook outputs
├── notebooks/
│   ├── 01_cleaning.ipynb      six-dimension audit, cleaning log, load to SQLite
│   ├── 02_eda.ipynb           univariate, bivariate, segmentation
│   └── 03_analysis.ipynb      SQL via pd.read_sql, KPI scorecard, statistical tests, scenarios, exports
├── sql/queries.sql            8 commented queries (JOIN, GROUP BY + HAVING, window functions)
├── reports/
│   ├── executive_summary.pdf / .md
│   ├── visual_report.pdf
│   ├── dashboard.png          layout preview; live Looker Studio link below
│   ├── slides.pdf             10 slides
│   ├── stakeholder_summary.xlsx
│   ├── cleaning_log.csv, data_quality_audit.csv, key_metrics.json
│   └── figures/               every chart as PNG
├── dashboard/
│   ├── dashboard_data.csv     de-identified data source for Looker Studio
│   └── looker_studio_guide.md build steps for the dashboard
└── docs/
    ├── project_brief.md       Phase 1 brief
    └── code_walkthrough.md    notes for the 3-minute live code demo
```

## How to run

```bash
git clone https://github.com/<your-username>/plp-capstone-a-<firstname-lastname>.git
cd plp-capstone-a-<firstname-lastname>
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Re-run the three notebooks in order (01 builds the SQLite database that 02 and 03 read)
jupyter nbconvert --to notebook --execute --inplace notebooks/01_cleaning.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/02_eda.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/03_analysis.ipynb

# Rebuild the PDFs, slides and dashboard preview from the notebook outputs
python src/build_reports.py
```

Or open the notebooks in JupyterLab and use *Run All*, in order 01, 02, 03. The raw data is committed; `python data/generate_data.py` recreates it identically. Optional: set `PSEUDO_SALT` to your own secret before running notebook 01 (the default is a demo value for synthetic data).

## Dashboard

**Live Looker Studio dashboard:** `<paste your public Looker Studio link here>`

Data source: [`dashboard/dashboard_data.csv`](dashboard/dashboard_data.csv). Build instructions: [`dashboard/looker_studio_guide.md`](dashboard/looker_studio_guide.md). Layout preview: `reports/dashboard.png`.

## Author

- **Name:** `<Your Name>`
- **Track:** A
- **GitHub:** `<your-username>`
- **Contact:** `<your email>`
- **Cohort / programme:** PLP Data Analytics
