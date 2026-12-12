# Executive summary: where is Savannah Mart losing margin?

**For:** Head of Commercial | **Period:** FY2025 | **Prepared by:** junior data analyst (capstone, Track A)

## Big idea
Savannah Mart grew revenue through 2025 but gross margin slipped from 20.1% in H1 to 19.0% in H2. The cause is not product mix or cost: a step-up in discounting from July (discount rate 3.1% to 4.5%) cost 1.16 percentage points of margin. Three targeted guardrails can recover about KES 83,923 of gross profit a year (range KES 66,093 to KES 95,809) while touching only 4% of order lines.

## Key findings
1. Discount creep is the driver. Re-pricing H2 at H1 discount rates removes 1.16 pp of the margin loss; mix, price and cost movements were a small offset (+0.10 pp). The increase is deeper promotions within each customer group (1.33 pp), not more members (0.05 pp).
2. It is chain-wide but two Central-region stores are worse. Kerugoya, Thika Road discount at 4.8% and 4.7% against a store median of 3.7%, giving the lowest margins (18.7% and 18.7%).
3. Loyalty members are worth keeping. They spend KES 1,855 per order against KES 1,298 for walk-ins (difference KES 557, 95% CI KES 519 to KES 595, Welch t-test p < 0.001) and earn KES 59 more gross profit per order. But Gold-tier discounts (about 10% in H2) consume nearly all of that advantage: Gold orders earn only a small, non-significant extra profit over walk-ins.
4. Loss-making lines more than doubled. 0.8% of lines sold below cost in H1 versus 1.9% in H2 (chi-square p < 0.001, odds ratio 2.3); they concentrate in Dairy & Eggs at discounts of 16% or more.

## Recommendations
1. G1 Cap the total discount on any line (tier plus promotion) at 15%. Affects 4.5% of lines; ordinary tier discounts of 2-8% are untouched.
2. G2 Add a no-loss floor in the till/pricing system so a discount can never push a line below cost.
3. G3 Bring promotion intensity at Kerugoya, Thika Road back to the chain norm; owner: regional managers.
4. Pilot first: apply the guardrails in four stores for six weeks and track basket value and units per order to measure the real volume response.

## Business impact
On FY2025 volumes the package is worth KES 83,923 of gross profit (1.9% of annual gross profit) if affected lines lose 10% of their volume; KES 66,093 if they lose 25%; KES 95,809 if there is no volume response. Line guardrails (G1+G2) contribute about KES 53,313 and store alignment (G3) about KES 30,609.

## Limitations
- Observational data from one year: the analysis shows association, not proof that discounts caused bigger baskets or that cutting them will not reduce footfall. The pilot in recommendation 4 is the way to test this.
- The impact estimates assume a volume-loss range (0-25%) on affected lines rather than a measured elasticity.
- Costs are catalogue unit costs; shrinkage, spoilage, rent and staff are not included, so gross margin overstates true profitability.
- The dataset is synthetic (a fictional chain). 2,096 of 66,743 raw sales rows (3.1%) were removed or excluded during cleaning; some corrected values (prices) rely on the catalogue price being constant during 2025.
- Promotions are not separately tagged in the data, so the effect of individual campaigns cannot be isolated.

*Full workings: `notebooks/03_analysis.ipynb`; queries: `sql/queries.sql`; charts: `reports/visual_report.pdf`.*