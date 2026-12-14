-- EcomVision - KPI SQL DuckDB
-- Objectif : interroger les donnees propres en SQL directement depuis les Parquet.
-- Execution recommandee :
--   duckdb < sql/kpi_queries.sql
-- ou :
--   python -m src.kpis

CREATE OR REPLACE VIEW mart_sales_order_items AS
SELECT *
FROM read_parquet('data/marts/main_analytics_table.parquet');

CREATE OR REPLACE VIEW mart_valid_sales_order_items AS
SELECT *
FROM mart_sales_order_items
WHERE COALESCE(is_canceled, false) = false;

CREATE OR REPLACE VIEW mart_orders AS
SELECT DISTINCT
    order_id,
    customer_unique_id,
    order_status,
    is_delivered,
    is_canceled,
    order_purchase_timestamp,
    purchase_month,
    purchase_year,
    order_product_value,
    order_freight_value,
    order_total_item_value,
    payment_total_value,
    delivery_days,
    delivery_delay_days,
    delivered_late,
    review_score_avg,
    primary_payment_type,
    payment_installments_max,
    customer_state
FROM mart_sales_order_items;

CREATE OR REPLACE VIEW mart_valid_orders AS
SELECT *
FROM mart_orders
WHERE COALESCE(is_canceled, false) = false;

-- KPI 1 : chiffre d'affaires mensuel et panier moyen.
CREATE OR REPLACE VIEW kpi_monthly_revenue AS
SELECT
    strftime(order_purchase_timestamp, '%Y-%m') AS month,
    ROUND(SUM(item_price), 2) AS revenue,
    ROUND(SUM(item_freight_value), 2) AS freight_revenue,
    ROUND(SUM(item_total_value), 2) AS total_revenue_with_freight,
    COUNT(DISTINCT order_id) AS orders,
    COUNT(DISTINCT customer_unique_id) AS customers,
    COUNT(*) AS items_sold,
    ROUND(SUM(item_price) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS avg_order_value,
    ROUND(COUNT(*)::DOUBLE / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS avg_items_per_order
FROM mart_valid_sales_order_items
WHERE order_purchase_timestamp IS NOT NULL
GROUP BY 1
ORDER BY 1;

-- KPI 2 : top categories par chiffre d'affaires.
CREATE OR REPLACE VIEW kpi_top_categories AS
SELECT
    product_category_name_english AS category,
    ROUND(SUM(item_price), 2) AS revenue,
    COUNT(DISTINCT order_id) AS orders,
    COUNT(*) AS items_sold,
    ROUND(SUM(item_price) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS avg_order_value,
    ROUND(AVG(item_price), 2) AS avg_item_price,
    ROUND(AVG(review_score_avg), 2) AS avg_review_score
FROM mart_valid_sales_order_items
GROUP BY 1
ORDER BY revenue DESC;

-- KPI 3 : taux de retard mensuel sur commandes livrees.
CREATE OR REPLACE VIEW kpi_late_delivery_rate AS
SELECT
    strftime(order_purchase_timestamp, '%Y-%m') AS month,
    COUNT(*) AS delivered_orders,
    CAST(SUM(CASE WHEN delivered_late THEN 1 ELSE 0 END) AS BIGINT) AS late_delivered_orders,
    ROUND(
        100.0 * SUM(CASE WHEN delivered_late THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0),
        2
    ) AS late_delivery_rate_pct,
    ROUND(AVG(delivery_days), 2) AS avg_delivery_days,
    ROUND(AVG(delivery_delay_days), 2) AS avg_delivery_delay_days
FROM mart_valid_orders
WHERE is_delivered = true
GROUP BY 1
ORDER BY 1;

-- KPI 4 : note moyenne mensuelle.
CREATE OR REPLACE VIEW kpi_average_review_score AS
SELECT
    strftime(order_purchase_timestamp, '%Y-%m') AS month,
    COUNT(*) AS reviewed_orders,
    ROUND(AVG(review_score_avg), 2) AS avg_review_score,
    ROUND(100.0 * SUM(CASE WHEN review_score_avg <= 2 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS bad_review_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN review_score_avg = 5 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS five_star_rate_pct
FROM mart_valid_orders
WHERE review_score_avg IS NOT NULL
GROUP BY 1
ORDER BY 1;

-- KPI 5 : synthese globale utilisable dans le dashboard.
CREATE OR REPLACE VIEW kpi_global_summary AS
WITH sales AS (
    SELECT
        SUM(item_price) AS revenue,
        SUM(item_freight_value) AS freight_revenue,
        SUM(item_total_value) AS total_revenue_with_freight,
        COUNT(DISTINCT order_id) AS orders,
        COUNT(DISTINCT customer_unique_id) AS customers,
        COUNT(*) AS items_sold
    FROM mart_valid_sales_order_items
),
reviews AS (
    SELECT AVG(review_score_avg) AS avg_review_score
    FROM mart_valid_orders
    WHERE review_score_avg IS NOT NULL
)
SELECT
    ROUND(sales.revenue, 2) AS revenue,
    ROUND(sales.freight_revenue, 2) AS freight_revenue,
    ROUND(sales.total_revenue_with_freight, 2) AS total_revenue_with_freight,
    sales.orders,
    sales.customers,
    sales.items_sold,
    ROUND(sales.revenue / NULLIF(sales.orders, 0), 2) AS avg_order_value,
    ROUND(reviews.avg_review_score, 2) AS avg_review_score
FROM sales
CROSS JOIN reviews;

-- KPI 6 : repartition des moyens de paiement principaux.
CREATE OR REPLACE VIEW kpi_payment_methods AS
SELECT
    primary_payment_type,
    COUNT(*) AS orders,
    ROUND(SUM(order_product_value), 2) AS revenue,
    ROUND(SUM(order_product_value) / NULLIF(COUNT(*), 0), 2) AS avg_order_value,
    ROUND(AVG(payment_installments_max), 2) AS avg_installments
FROM mart_valid_orders
WHERE primary_payment_type IS NOT NULL
GROUP BY 1
ORDER BY revenue DESC;

-- KPI 7 : chiffre d'affaires par etat client.
CREATE OR REPLACE VIEW kpi_revenue_by_customer_state AS
SELECT
    customer_state,
    ROUND(SUM(item_price), 2) AS revenue,
    COUNT(DISTINCT order_id) AS orders,
    COUNT(DISTINCT customer_unique_id) AS customers,
    ROUND(SUM(item_price) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS avg_order_value
FROM mart_valid_sales_order_items
WHERE customer_state IS NOT NULL
GROUP BY 1
ORDER BY revenue DESC;

-- KPI 8 : satisfaction par categorie, limitee aux categories avec volume significatif.
CREATE OR REPLACE VIEW kpi_satisfaction_by_category AS
SELECT
    product_category_name_english AS category,
    COUNT(DISTINCT order_id) AS orders,
    ROUND(SUM(item_price), 2) AS revenue,
    ROUND(AVG(review_score_avg), 2) AS avg_review_score,
    ROUND(100.0 * SUM(CASE WHEN review_score_avg <= 2 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS bad_review_rate_pct
FROM mart_valid_sales_order_items
WHERE review_score_avg IS NOT NULL
GROUP BY 1
HAVING COUNT(DISTINCT order_id) >= 100
ORDER BY avg_review_score ASC;

-- KPI 9 : performance logistique par etat client.
CREATE OR REPLACE VIEW kpi_delivery_by_customer_state AS
SELECT
    customer_state,
    COUNT(*) AS delivered_orders,
    CAST(SUM(CASE WHEN delivered_late THEN 1 ELSE 0 END) AS BIGINT) AS late_delivered_orders,
    ROUND(
        100.0 * SUM(CASE WHEN delivered_late THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0),
        2
    ) AS late_delivery_rate_pct,
    ROUND(AVG(delivery_days), 2) AS avg_delivery_days
FROM mart_valid_orders
WHERE is_delivered = true
  AND customer_state IS NOT NULL
GROUP BY 1
ORDER BY late_delivery_rate_pct DESC;

-- Requetes de consultation rapides.
-- SELECT * FROM kpi_global_summary;
-- SELECT * FROM kpi_monthly_revenue;
-- SELECT * FROM kpi_top_categories LIMIT 20;
-- SELECT * FROM kpi_late_delivery_rate;
-- SELECT * FROM kpi_average_review_score;
-- SELECT * FROM kpi_payment_methods;
-- SELECT * FROM kpi_revenue_by_customer_state;
-- SELECT * FROM kpi_satisfaction_by_category;
-- SELECT * FROM kpi_delivery_by_customer_state;
