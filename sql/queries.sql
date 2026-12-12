-- =====================================================================================
-- Savannah Mart capstone (Track A) - SQL analysis on data/processed/savannah.db
-- Tables (grain):
--   sales     one row per order LINE (line_id)      -> measures: gross_revenue, discount_amount, net_revenue, cogs, gross_profit
--   stores    one row per store (store_id)
--   products  one row per product (product_id)
--   customers one row per loyalty member (customer_key, pseudonymised)
-- Definitions:  discount_rate = SUM(discount_amount) / SUM(gross_revenue)
--               gross_margin  = SUM(gross_profit)    / SUM(net_revenue)
-- Each query is tagged "-- name:" so notebooks/03_analysis.ipynb can load it with pd.read_sql.
-- =====================================================================================

-- name: q1_monthly_trend
-- question: How did revenue, discount rate and gross margin move month by month? (WINDOW FUNCTION: LAG)
WITH monthly AS (
    SELECT order_month,
           SUM(net_revenue)                                   AS net_revenue,
           ROUND(100.0 * SUM(discount_amount) / SUM(gross_revenue), 2) AS discount_rate_pct,
           ROUND(100.0 * SUM(gross_profit)    / SUM(net_revenue), 2)   AS gross_margin_pct
    FROM sales
    GROUP BY order_month
)
SELECT order_month,
       ROUND(net_revenue)                                                    AS net_revenue,
       discount_rate_pct,
       gross_margin_pct,
       ROUND(discount_rate_pct - LAG(discount_rate_pct) OVER (ORDER BY order_month), 2) AS discount_rate_change_pp,
       ROUND(gross_margin_pct  - LAG(gross_margin_pct)  OVER (ORDER BY order_month), 2) AS gross_margin_change_pp
FROM monthly
ORDER BY order_month;

-- name: q2_store_scorecard
-- question: Which stores earn the lowest margin and discount most? (JOIN + GROUP BY + HAVING + RANK window)
SELECT st.store_id,
       st.store_name,
       st.region,
       COUNT(DISTINCT s.order_id)                                         AS orders,
       ROUND(SUM(s.net_revenue))                                          AS net_revenue,
       ROUND(100.0 * SUM(s.discount_amount) / SUM(s.gross_revenue), 2)    AS discount_rate_pct,
       ROUND(100.0 * SUM(s.gross_profit)    / SUM(s.net_revenue), 2)      AS gross_margin_pct,
       RANK() OVER (PARTITION BY st.region
                    ORDER BY SUM(s.gross_profit) * 1.0 / SUM(s.net_revenue)) AS margin_rank_in_region_1_is_worst
FROM sales  AS s
JOIN stores AS st ON st.store_id = s.store_id
GROUP BY st.store_id, st.store_name, st.region
HAVING COUNT(DISTINCT s.order_id) >= 500            -- ignore stores with too little data to compare
ORDER BY gross_margin_pct;

-- name: q3_category_h1_vs_h2
-- question: Which categories lost margin in H2 and how much of that is discounting? (JOIN + conditional aggregation + HAVING)
SELECT p.category,
       ROUND(100.0 * SUM(CASE WHEN s.quarter IN ('Q1','Q2') THEN s.discount_amount END)
                   / SUM(CASE WHEN s.quarter IN ('Q1','Q2') THEN s.gross_revenue   END), 2) AS h1_discount_rate_pct,
       ROUND(100.0 * SUM(CASE WHEN s.quarter IN ('Q3','Q4') THEN s.discount_amount END)
                   / SUM(CASE WHEN s.quarter IN ('Q3','Q4') THEN s.gross_revenue   END), 2) AS h2_discount_rate_pct,
       ROUND(100.0 * SUM(CASE WHEN s.quarter IN ('Q1','Q2') THEN s.gross_profit END)
                   / SUM(CASE WHEN s.quarter IN ('Q1','Q2') THEN s.net_revenue  END), 2)    AS h1_margin_pct,
       ROUND(100.0 * SUM(CASE WHEN s.quarter IN ('Q3','Q4') THEN s.gross_profit END)
                   / SUM(CASE WHEN s.quarter IN ('Q3','Q4') THEN s.net_revenue  END), 2)    AS h2_margin_pct,
       ROUND(SUM(s.net_revenue))                                                          AS net_revenue
FROM sales s
JOIN products p ON p.product_id = s.product_id
GROUP BY p.category
HAVING SUM(s.net_revenue) > 1000000                  -- only categories that matter financially
ORDER BY h2_margin_pct - h1_margin_pct;

-- name: q4_member_vs_walkin
-- question: Do loyalty members spend more per order, and what do their discounts cost? (CTE + GROUP BY)
WITH orders AS (
    SELECT order_id,
           customer_status,
           SUM(net_revenue)     AS order_net_revenue,
           SUM(gross_profit)    AS order_gross_profit,
           SUM(discount_amount) AS order_discount,
           SUM(gross_revenue)   AS order_gross_revenue,
           COUNT(*)             AS lines
    FROM sales
    WHERE customer_status IN ('member', 'walk_in')   -- 'unverified' orphan-key rows are excluded
    GROUP BY order_id, customer_status
)
SELECT customer_status,
       COUNT(*)                                                    AS orders,
       ROUND(AVG(order_net_revenue), 0)                            AS avg_order_value,
       ROUND(AVG(lines), 2)                                        AS avg_lines_per_order,
       ROUND(100.0 * SUM(order_discount) / SUM(order_gross_revenue), 2) AS discount_rate_pct,
       ROUND(100.0 * SUM(order_gross_profit) / SUM(order_net_revenue), 2) AS gross_margin_pct,
       ROUND(AVG(order_gross_profit), 0)                           AS avg_gross_profit_per_order
FROM orders
GROUP BY customer_status
ORDER BY customer_status;

-- name: q5_loss_making_lines
-- question: How many lines are sold at a loss, and where do they concentrate? (JOIN + CASE + HAVING)
SELECT p.category,
       CASE WHEN s.discount_pct = 0 THEN '0%'
            WHEN s.discount_pct <= 5 THEN '1-5%'
            WHEN s.discount_pct <= 10 THEN '6-10%'
            WHEN s.discount_pct <= 15 THEN '11-15%'
            ELSE '16%+' END                                         AS discount_band,
       COUNT(*)                                                     AS lines,
       SUM(CASE WHEN s.gross_profit < 0 THEN 1 ELSE 0 END)          AS loss_lines,
       ROUND(100.0 * SUM(CASE WHEN s.gross_profit < 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS loss_line_pct,
       ROUND(SUM(CASE WHEN s.gross_profit < 0 THEN s.gross_profit ELSE 0 END))          AS loss_amount_kes
FROM sales s
JOIN products p ON p.product_id = s.product_id
GROUP BY p.category, discount_band
HAVING COUNT(*) >= 200 AND SUM(CASE WHEN s.gross_profit < 0 THEN 1 ELSE 0 END) > 0
ORDER BY loss_amount_kes;

-- name: q6_top_products_per_category
-- question: Which 3 products earn the most gross profit in each category? (WINDOW FUNCTION: ROW_NUMBER)
WITH product_profit AS (
    SELECT p.category, p.product_name,
           ROUND(SUM(s.gross_profit)) AS gross_profit,
           ROUND(100.0 * SUM(s.gross_profit) / SUM(s.net_revenue), 1) AS margin_pct
    FROM sales s JOIN products p ON p.product_id = s.product_id
    GROUP BY p.category, p.product_name
), ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY category ORDER BY gross_profit DESC) AS rn
    FROM product_profit
)
SELECT category, rn AS rank_in_category, product_name, gross_profit, margin_pct
FROM ranked
WHERE rn <= 3
ORDER BY category, rn;

-- name: q7_customer_concentration
-- question: How concentrated is revenue among members? (WINDOW FUNCTION: NTILE + CTE)
WITH cust AS (
    SELECT customer_key, SUM(net_revenue) AS net_revenue, SUM(gross_profit) AS gross_profit
    FROM sales
    WHERE customer_status = 'member'
    GROUP BY customer_key
), decile AS (
    SELECT *, NTILE(10) OVER (ORDER BY net_revenue DESC) AS spend_decile FROM cust
)
SELECT spend_decile,
       COUNT(*)                                                        AS members,
       ROUND(SUM(net_revenue))                                         AS net_revenue,
       ROUND(100.0 * SUM(net_revenue) / (SELECT SUM(net_revenue) FROM cust), 1) AS share_of_member_revenue_pct,
       ROUND(100.0 * SUM(gross_profit) / SUM(net_revenue), 1)          AS gross_margin_pct
FROM decile
GROUP BY spend_decile
ORDER BY spend_decile;

-- name: q8_discount_by_tier_and_half
-- question: Is discount depth rising for every loyalty tier, or only for some? (JOIN customers + GROUP BY)
SELECT c.loyalty_tier,
       CASE WHEN s.quarter IN ('Q1','Q2') THEN 'H1' ELSE 'H2' END                 AS half,
       COUNT(*)                                                                    AS lines,
       ROUND(100.0 * SUM(s.discount_amount) / SUM(s.gross_revenue), 2)             AS discount_rate_pct,
       ROUND(100.0 * SUM(s.gross_profit)    / SUM(s.net_revenue), 2)               AS gross_margin_pct
FROM sales s
JOIN customers c ON c.customer_key = s.customer_key
GROUP BY c.loyalty_tier, half
ORDER BY c.loyalty_tier, half;
