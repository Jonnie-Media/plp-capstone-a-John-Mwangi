# Live code walk-through: notes for the 3-minute demo

You must be able to explain this code yourself. Rehearse it out loud twice. Total: 7 minutes of story, then 3 minutes of code.

## The 3-minute route
1. **`src/cleaning.py` (60 s).** Open `clean_dataset()`. Say: "One function cleans all four tables and returns the clean data plus a log. Each rule records the issue, the number of rows, the action and why." Scroll to `clean_sales`: show the date parsing in fixed order (day-first, no guessing), the price correction from the catalogue, and `pseudonymise_id`.
2. **`sql/queries.sql` (60 s).** Open `q1_monthly_trend`. Say: "`LAG() OVER (ORDER BY order_month)` gives the month-on-month change without a self-join." Then `q2_store_scorecard`: "JOIN to stores, GROUP BY store, HAVING at least 500 orders so tiny samples are ignored, and RANK() inside each region."
3. **`notebooks/03_analysis.ipynb`, Welch t-test cell (60 s).** Say: "Members versus walk-ins, order-level. Welch's test because the variances differ; Mann-Whitney as a check because baskets are skewed. The result is a KES 557 difference, CI 519 to 595, effect size 0.48. It is observational, so it shows association, not cause."

## Questions the panel is likely to ask (with short answers)
| Question | Answer |
|---|---|
| Why did you drop rows instead of fixing them? | Only where the true value cannot be recovered (non-positive quantity, discount outside policy). Prices were corrected from the catalogue. Everything is in the cleaning log, and 96.9% of rows were retained. |
| Why Welch and not a normal t-test? | Welch does not assume equal variances, and the two groups' variances differ. |
| Why also Mann-Whitney? | Basket values are right-skewed; Mann-Whitney does not assume normality, and it agrees. |
| What does the p-value mean? | If members and walk-ins had the same average order, a difference this large would be extremely unlikely. It does not tell us the size; the confidence interval and Cohen's d do. |
| How do you know discounts caused the margin fall? | The bridge shows discounting accounts for 1.16 pp while mix and cost offset +0.10 pp; the step happens in July across all categories. It is strong evidence but not an experiment, so I recommend a pilot. |
| Why a 15% cap? | It is the lowest candidate cap that affects at most 5% of lines, so most customers and all ordinary tier discounts are untouched. |
| What is the biggest weakness? | Volume response is assumed (0-25% loss), not measured; and the data is synthetic and single-year. |
| How is privacy protected? | Names, phones and emails are removed, IDs hashed with a secret salt, age generalised to bands, groups under 10 suppressed, dashboard source excludes customer keys. |
| How would you reproduce it? | Clone, `pip install -r requirements.txt`, run notebooks 01-03 in order, then `python src/build_reports.py`. |

## Seven-minute story outline (matches `reports/slides.pdf`)
1. Problem and decision (slide 2) 2. Data quality (3) 3. Margin fell from July (4) 4. Discount creep bridge (5) 5. Two outlier stores (6) 6. Members and Gold tier (7) 7. Loss-making lines (8) 8. Recommendations and impact (9) 9. Limits (10).
