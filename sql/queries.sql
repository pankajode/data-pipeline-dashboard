-- Analytical queries behind the dashboard (pipeline/metrics.py).
-- Try them:  sqlite3 data/warehouse.db < sql/queries.sql

-- Headline KPIs
SELECT COUNT(*) AS orders, ROUND(SUM(revenue), 2) AS revenue,
       COUNT(DISTINCT customer_id) AS customers
FROM fact_orders;

-- Revenue trend (last 14 days with sales)
SELECT order_date, orders, units, revenue
FROM daily_sales ORDER BY order_date DESC LIMIT 14;

-- Top 5 products by revenue
SELECT product, category, units_sold, revenue
FROM dim_products ORDER BY revenue DESC LIMIT 5;

-- Customer segments (champion / loyal / new)
SELECT segment, COUNT(*) AS customers, ROUND(SUM(lifetime_revenue), 2) AS revenue
FROM dim_customers GROUP BY segment ORDER BY revenue DESC;

-- Refund rate by category
SELECT category,
       SUM(status = 'refunded') AS refunds,
       COUNT(*) AS orders,
       ROUND(100.0 * SUM(status = 'refunded') / COUNT(*), 1) AS refund_pct
FROM fact_orders GROUP BY category ORDER BY refund_pct DESC;

-- Latest data-quality results
SELECT check_name, passed, failed FROM data_quality_results
WHERE run_id = (SELECT MAX(run_id) FROM data_quality_results);

-- Pipeline run history
SELECT run_id, started_at, rows_read, rows_loaded, rows_quarantined,
       quality_score, status
FROM pipeline_runs ORDER BY run_id DESC LIMIT 10;
