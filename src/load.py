from sqlalchemy import create_engine
from config.config import DB_URI

def load_to_database(clean_data):
    """
    Load all clean DataFrames into a SQLite database.
    SQLAlchemy handles the connection and table creation.
    pandas .to_sql() does the actual loading.
    After this runs, you'll have a file called
    'data/ecommerce.db' with all your tables.
    """

    print("\n" + "="*50)
    print("    LOAD PHASE")
    print("="*50)

    # Create a database connection
    # create_engine doesn't actually connect yet
    # it creates a 'recipe' for connecting
    # For SQLite, this also creates.db file if it doesn't exist
    engine  = create_engine(DB_URI, echo=False)
    # echo = False means don't print every SQL statement
    
    for table_name, df in clean_data.items():
        # .to_sql() creates  the table and inserts all rows
        #
        # if_exists='replace' means:
        #   - If the table already exists, DROP it and recreate
        #   - This makes the pipeline re-runnable (idempotent)
        #   - In production you might use 'append' instead
        #
        # index = False means:
        #   - Don't add pandas' row number as a column
        df.to_sql(
            name=table_name,
            con=engine,
            if_exists = "replace",
            index=False,
        )

        print(f"  Loaded {table_name}: {len(df):,} rows")
    
    print(f"\n Database saved to: {DB_URI}")
    print(f"   Tables: {list(clean_data.keys())}")

    return engine