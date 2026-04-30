from sqlalchemy import create_engine, text
from config.config import DB_URI

def run_quality_checks(clean_data, engine):
    """
    Run automated data quality checks after loading.
    Returns True if all checks pass, False if any fail.
    In a real production pipeline, failed checks would:
    - Send an alert (email, Slack)
    - Stop downstream jobs from running
    - Log the issue for investigation
    """

    print ("\n" + "="*50)
    print("  DATA QUALITY CHECKS")
    print("="*50)

    issues = []

    # ============ CHECK 1: Row Counts ============
    # Compare what we loaded vs what's in the database
    # If these don't match, something went wrong

    print("\n   [Check 1] Row count validation:")

    with engine.connect() as conn:
        for table_name, df in clean_data.items() :
            # Query the database for row count
            result = conn.execute(
                text(f"SELECT COUNT(*) FROM {table_name}")
            )
            db_count = result.scalar()   # Get single value
            memory_count = len(df)

            # Compare
            if db_count == memory_count:
                print(f"   PASS {table_name}: "
                      f"{db_count:,} rows")
            else:
                print(f"   FAIL  {table_name}:"
                      f"expected {memory_count:,}, "
                      f"got  {db_count:,}")
                issues.append(
                    f"{table_name} row count mismatch"
                )
    # ============ CHECK 2: Null Percentage ============
    # Critical columns should NEVER be null
    # Warning columns can have some nulls but we track them

    print("\n    [Check 2] Null percentage in key columns:")

    critical_columns = {
        "fact_orders": [
            "order_id", "customer_id", "order_status"
        ],
        "dim_customers": [
            "customer_id", "customer_unique_id"
        ],
        "dim_products": ["product_id"],
    }

    with engine.connect() as conn:
        for table, columns  in critical_columns.items():
            for col in columns:
                result = conn.execute(text(
                    f"SELECT "
                    f"ROUND(100.0 * "
                    f"SUM(CASE WHEN {col} IS NULL "
                    f"THEN 1 ELSE 0 END) "
                    f"/ COUNT(*), 2) "
                    f"FROM {table}"
                ))
                null_pct = result.scalar()
                
                if null_pct == 0:
                    print(f"   PASS {table},{col}: "
                          f"0% nulls")
                elif null_pct < 5:
                    print(f"   WARN {table}.{col}: "
                          f"{null_pct}% nulls")
                else:
                    print(f"  FAIL  {table}.{col}: "
                          f"{null_pct}% nulls (>5%)")
                    issues.append(
                        f"{table}.{col} has {null_pct}% nulls"
                    )
    # ============ CHECK 3: Duplicate Primary Keys ============
    # Each order should appear exactly once in fact_orders
    print("\n [Check 3] Duplicate primary keys:")

    with engine.connect() as conn:
        result = conn.execute(text(
            "SELECT order_id, COUNT(*) as cnt "
            "FROM fact_orders "
            "GROUP BY order_id "
            "HAVING cnt > 1"
        ))
        dupes = result.fetchall()

        if len(dupes) == 0:
            print(f"   PASS No duplicate order IDs")
        else:
            print(f"   FAIL   {len(dupes)} duplicate"
                  f"order IDs found")
            issues.append(f"{len(dupes)} duplicate order_ids")

    # === Summary ===
    print("\n    " + "-"*40)
    if not issues:
        print("  ALL CHECKS PASSED")
    else:
        print(f"   {len(issues)}  ISSUE(S) FOUND:")
        for issue in issues:
            print(f"    -{issue}")

    return len(issues) == 0



    


