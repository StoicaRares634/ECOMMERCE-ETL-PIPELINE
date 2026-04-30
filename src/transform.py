import pandas as pd
import numpy as np

def clean_orders(df):
    """
    Clean the orders table.
    Problems we fix:
    1. Dates are strings -> convert to datetime
    2. Some orders have no purchase date -> remove them
    3. Missing delivery info -> keep but mark as incomplete
    4. Order status has inconsistent casing -> normalize
    5. No delivery time column ->
    """
        # ---- Fix dates ----
    # These columns contain dates stored as text strings
    # pd.to_datetime converts them to proper datetime objects
    # errors='coerce' means: if a date is invalid, make it NaT
    # (NaT = Not a Time, like NaN but for dates

    
    date_columns = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]

    for col in date_columns:
        df[col] = pd.to_datetime(df[col], errors="coerce")
    
    # --- Remove bad rows ---
    # An order without a purchase date is useless
    # dropna(subset[...]) removes rows where that column is null
    before = len(df)
    df = df.dropna(subset=["order_purchase_timestamp"])
    after = len(df)
    print(f"   Dropped  {before - after} rows with no purchase date")

    #  --- Calculate delivery time  ---
    # Subtracting two dates gives a Timedelta object
    # .dt.days extracts just the number of days
    df["delivery_days"] = (
        df["order_delivered_customer_date"]
        - df["order_purchase_timestamp"]
    ).dt.days

    # --- Was it late? ---
    # Compare actual delivery vs estimated delivery
    #.astype(int) converts True/False to 1/0
    df["is_late"] = (
        df["order_delivered_customer_date"]
        > df["order_estimated_delivery_date"]
    ).astype(int)

    # --- Normalize order status ---
    #.str.lower() converts to lowercase
    #.str.strip() removes leading/trailing spaces
    # "DELIVERED" -> "delivered"
    df["order_status"] = (
        df["order_status"].str.lower().str.strip()
    )
    print(f"     Orders after cleaning: {len(df):,} rows")
    return df

def clean_products(df, transitions_df):
    """
    Clean the products table.
    Problems we fix:
    1. Category names are in Portuguese -> translate to English
    2. Some products have no category -> fill with 'unknown'
    3. Physical dimensions have nulls -> fill with median
    """
    print("  Cleaning products...")

    # ---- Translate categories ----
    # translations_df has two columns:
    # product_category_name (Portuguese)
    # product_category_name_english (English)
    # merge = SQL JOIN equivalent in pandas
    # how='left' = keep all products even if no translation
    df = df.merge(
        transitions_df,
        on="product_category_name",
        how="left"
    )

    df["category"]  = (
        df["product_category_name_english"]
        .fillna("unknown") # Replace NaN with 'unknown'
        .str.lower() # Lowercase
        .str.strip() # Remove spaces
    )

    # ---- Fill missing dimensions ----
    # Some products have no weight or size info
    # We fill with the median (middle value) of that column
    # Why median not mean? Median is resistant to outliers
    # Example: weights [100, 200, 150, 50000] ->
    # mean = 12,612 (skewed by 50000)
    # median = 175 (reasonable middle value)

    numeric_columns = [
        "product_weight_g",
        "product_length_cm",
        "product_height_cm",
        "product_width_cm",
    ]
    
    for col in numeric_columns:
        median_val = df[col].median()
        null_count = df[col].isna().sum()
        df[col] = df[col].fillna(median_val)
        if null_count > 0:
            print(f"    Filled {null_count} nulls in {col} "
                  f"with median {median_val:.0f}")
    #Drop the original Portugese columns

    df = df.drop(columns=[
        "product_category_name",
        "product_category_name_english"
    ])

    print(f"    Products after cleaning: {len(df):,} rows")

    return df

def clean_customers(df):
    """
    Clean the customers table.
    Problems we fix:
    1. City names inconsistent -> normalize to lowercase
    2. State codes inconsistent -> normalize to uppercase
    3. Duplicate customers -> keep only first occurrence
    """

    print("   Cleaning customers...")

    #Normalize city names
    # "sao paulo" / "Sao paulo" / "SAO PAULO" -> "sau paulo"
    df["customer_city"] = (
        df["customer_city"].str.lower().str.strip()
    )

    # Normalize state codes
    # "sp" / "Sp" -> "SP"

    df["customer_state"] = (
        df["customer_state"].str.upper().str.strip()
    )

    # Remove duplicate customers
    # One person can have multiple customer_ids (one per order)
    # but only one customer_unique_id
    # keep='first' means: keep the first row, drop the rest
    before = len(df)
    df = df.drop_duplicates(
        subset=["customer_unique_id"],
        keep="first"
    )
    after = len(df)
    print(f"    Removed {before - after} duplicate customers")
    print(f"    Customers after cleaning: {len(df):,} rows")
    return df

def create_fact_table(orders_df, items_df, payments_df):
    """
    Build the central fact table by combining:
    - orders (the base)
    - order_items (aggregated: total items, total price)
    - order_payments (aggregated: total payment)
    A FACT TABLE contains:
    - Measurable values (price, quantity, delivery days)
    - Foreign keys to dimension tables (customer_id, etc.)
    Think of it as: "one row per business event (order)"
    with all the numbers attached to it.
    """
    print("   Building fact table...")
    
    # --- Aggregate order items ---
    # One order can have mutiple items (like a shopping cart)
    # We want ONE row per order, so we aggregate:
    #   - count how many items
    #   - sum up the price
    #   - sum up the freight (shipping cost)
    order_items_agg = items_df.groupby("order_id").agg(
        total_items=("order_item_id", "count"),
        total_price=("price", "sum"),
        total_freight=("freight_value", "sum"),
    ).reset_index()
    # .reset_index() coverts order_id from index back to column

    # --- Aggregate payments ---
    # One order can have multiple payment methods
    # (e.g, part credit card, part voucher)
    order_payments_agg = payments_df.groupby("order_id").agg(
        total_payment = ("payment_value", "sum"),
        payment_installments=("payment_installments", "max"),
    ).reset_index()

    # --- Join  everything together ---
    # This is like SQL:
    # SELECT * FROM  orders
    # LEFT JOIN order_items_agg ON order_id
    # LEFT JOIN order_payments_agg ON order_id
    #
    # We use LEFT JOIN (how='left') because we want to keep
    # ALL orders, even if they somehow have no items/payments
    fact = orders_df.merge(
        order_items_agg, on="order_id", how="left"
    )
    fact = fact.merge(
        order_payments_agg, on="order_id", how="left"
    )

    # --- Calculate order total ---
    # Total = product price + shipping
    # .fillna(0) replaces NaN with 0 (for orders with no items)
    fact["order_total"] = (
        fact["total_price"].fillna(0)
        + fact["total_freight"].fillna(0)
    )

    print(f"   Fact table: {len(fact):,} rows,"
          f"{len(fact.columns)} columns")
    return fact



def run_transformations(raw_data):
    """
    Master function that runs all cleaning steps.
    Takes: dictionary of raw DataFrames
    Returns: dictionary of clean DataFrames, ready to load
    The returned dictionary follows a STAR SCHEMA:
    - 1 fact table: fact_orders (the center)
    - 5 dimension tables: customers, products, sellers,
    order_items, order_reviews
    """
    print("\n" + "="*50)
    print("  TRANSFORM PHASE")
    print("="*50)

    # Clean individual tables
    orders = clean_orders(raw_data["orders"])
    products = clean_products(
        raw_data["products"],
        raw_data["product_category_name_translation"]
    )
    customers = clean_customers(raw_data["customers"])

    # Build the central fact table
    fact_orders = create_fact_table(
        orders,
        raw_data["order_items"],
        raw_data["order_payments"]
    )

    # Return everything in a dictionary
    # Keys = table names in the database

    return {
        "fact_orders": fact_orders,
        "dim_customers": customers,
        "dim_products": products,
        "dim_sellers": raw_data["sellers"],
        "dim_order_items": raw_data["order_items"],
        "dim_order_reviews": raw_data["order_reviews"],
        "dim_order_payments": raw_data["order_payments"],
    }


        
