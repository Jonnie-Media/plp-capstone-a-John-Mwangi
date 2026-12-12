# Phase 1 - Project brief (Ask)

| | |
|---|---|
| **Organisation** | Savannah Mart, a fictional 12-store supermarket chain in Kenya (Nairobi, Mombasa, Kisumu, Nakuru, Eldoret, Central and Eastern regions) |
| **Stakeholder** | Head of Commercial, who owns pricing, promotions and the loyalty programme |
| **Business problem** | Net revenue grew through 2025, but gross margin fell between H1 and H2. Nobody has analysed which discounts or stores are responsible. |
| **Decision it informs** | In the January 2026 pricing review: approve, change or reject discount guardrails (caps, floors, store-level promotion limits, loyalty-tier rules). |
| **Scope** | Calendar 2025, all stores, all categories, all payment methods. Out of scope: supplier-cost negotiation, shrinkage, staffing, competitor prices. |

## Specific analytical questions

| # | Question | Method |
|---|---|---|
| Q1 | How did net revenue, discount rate and gross margin move month by month, and when did the change start? | SQL (monthly aggregate with `LAG`), margin bridge |
| Q2 | Which stores and which categories have the lowest margin and the deepest discounts? | SQL (`JOIN`, `GROUP BY ... HAVING`, `RANK`), segmentation |
| Q3 | Do loyalty members spend more per order than walk-ins, and do they earn enough extra profit to justify their discounts? | Welch t-test, Mann-Whitney check, tier-level comparison |
| Q4 | How many order lines are sold below cost, did this get worse in H2, and where is it concentrated? | SQL (`CASE`, `HAVING`), chi-square test |
| Q5 | What would discount guardrails be worth, and how sensitive is that to customers buying less? | Scenario simulation with volume-loss sensitivity |

## KPI definitions

- **Net revenue** = SUM(quantity x unit_price x (1 - discount %))
- **Gross profit** = net revenue - SUM(quantity x unit_cost)
- **Gross margin %** = gross profit / net revenue
- **Discount rate %** = SUM(discount amount) / SUM(revenue before discount)
- **Average order value** = net revenue / distinct orders
- **Loss-making lines %** = lines with gross profit < 0 / all lines

## How success will be measured

1. The analysis identifies drivers that explain **at least 80%** of the H1-to-H2 margin decline.
2. Every recommendation is **quantified in KES** with a low / central / high range and an owner.
3. At least one **formal statistical test** is run and interpreted correctly (assumptions, effect size, caveats).
4. The work is **reproducible**: a reviewer can clone the repository, install requirements and re-run every notebook in order.
5. The stakeholder can act on the **executive summary alone** (one to two pages).
