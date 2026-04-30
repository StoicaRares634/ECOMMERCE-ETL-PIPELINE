import pandas as pd
from sqlalchemy import create_engine, text
from config.config import DB_URI

def run_analysis(engine):
    """
    Run business analysis queries on the clean data.
    Each query answers a business question and
    demonstrates a SQL concept.
    """
    print("\n" + "="*50)
    print("  ANALYSIS QUERIES")
    print("="*50)

    queries = {}

    # ---- Query 1: Revenue by State ----
    # Concepts: JOIN, GROUP BY, SUM, ORDER BY, LIMIT
    # Business: "Which states generate the most revenue?"

    queries["Top 10 States by Revenue"] =  """
        SELECT
            c.customer_state AS state,
            COUNT(DISTINCT f.order_id) AS total_orders,
            ROUND(SUM(f.order_total), 2) AS  revenue
        FROM fact_orders f
        JOIN  dim_customers c
            ON f.customer_id = c.customer_id
        GROUP BY c.customer_state
        ORDER BY revenue DESC
        LIMIT 10
    """

    # ---- Query 2: Delivery Performance ----
    # Concepts: AVG, conditional aggregation, WHERE
    # Business: "How fast do we deliver? How often late?"

    queries["Delivery Performance by State"] = """
        SELECT
            c.customer_state AS state,
            COUNT(*) AS orders,
            ROUND(AVG(f.delivery_days), 1) AS avg_days,
            ROUND(100.0 * SUM(f.is_late) / COUNT(*), 1)
                                    AS late_pct
            FROM fact_orders f
            JOIN dim_customers c
                ON f.customer_id = c.customer_id
            WHERE f.delivery_days IS NOT NULL
            GROUP BY c.customer_state
            ORDER BY late_pct DESC
            LIMIT 10
        """
    # ---- Query 3: Top Product Categories ----
    # Concepts: multiple JOINs, aggregation
    # Business: "What product types sell the most?"

    queries["Top 10 Product Categories"] = """
        SELECT
            p.category,
            COUNT(*) AS items_sold,
            ROUND(SUM(i.price), 2) AS revenue
        FROM dim_order_items i
        JOIN dim_products p
            ON i.product_id = p.product_id
        GROUP BY p.category
        ORDER BY revenue DESC
        LIMIT 10
    """

    # ---- Query 4: Monthly Revenue Trend ----
    # Concepts: date functions, time series
    # Business: "Is revenue growing or shrinking?"

    queries["Monthly Revenue Trend"] = """
        SELECT
            strftime('%Y-%m', 
            order_purchase_timestamp) AS month,
            COUNT(*) AS orders,
            ROUND(SUM(order_total), 2) AS revenue
        FROM fact_orders
        WHERE order_status = 'delivered'
        GROUP BY month
        ORDER BY month
    """

    # ---- Query 5: Payment Methods ----
    # Concepts: simple aggregation
    # Business: "How do customers pay?"

    queries["Payment Method Distribution"] = """
        SELECT
            payment_type,
            COUNT(*) AS transactions,
            ROUND(SUM(payment_value), 2) AS total_value,
            ROUND(AVG(payment_value), 2) AS avg_value
        FROM dim_order_payments
        GROUP BY payment_type
        ORDER BY total_value DESC
    """

    # ---- Query 6: Customer Lifetime Value ----
    # Concepts: HAVING, multiple aggregations
    # Business: "Who are our best repeat customers?"

    queries["Top Repeat Customers (CLV)"] = """
        SELECT
            c.customer_unique_id,
            c.customer_city,
            c.customer_state,
            COUNT(DISTINCT f.order_id) AS total_orders,
            ROUND(SUM(f.order_total), 2) AS total_spent,
            ROUND(AVG(f.order_total), 2) AS avg_order_value
        FROM fact_orders f
        JOIN dim_customers c
            ON f.customer_id = c.customer_id
        GROUP BY c.customer_unique_id, c.customer_city, c.customer_state
        HAVING total_orders > 1
        ORDER BY total_spent DESC
        LIMIT 15
    """

    # ---- Query 7: Seller Performance ----
    # Concepts: multiple JOINs, business metrics
    # Business: "Which sellers perform best?"

    queries["Top 10 Sellers"] = """
        SELECT
            s.seller_id,
            s.seller_city,
            COUNT(DISTINCT i.order_id) AS orders_fulfilled,
            ROUND(SUM(i.price), 2) AS total_revenue,
            ROUND(AVG(i.price), 2) AS avg_item_price
        FROM dim_order_items i
        JOIN dim_sellers s
            ON i.seller_id = s.seller_id
        GROUP BY s.seller_id, s.seller_city
        ORDER BY total_revenue DESC
        LIMIT 10
    """
    # ---- Run all queries ----
    for title, sql in queries.items():
        print(f"\n   {title}")
        print(" " + "-" *45)
        try:
            df = pd.read_sql(sql, engine)
            # Print nicely formatted
            print(df.to_string(index=False))
        except Exception as e:
            print(f"   ERROR: {e}")

        


