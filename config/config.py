import os
# ---- AWS S3 Settings ----
# The name of your S3 bucket (change this to YOUR bucket name)
S3_BUCKET = "ecommerce-etl-rares"
# The "folder" inside S3 where raw files are stored
# (S3 doesn't really have folders, but prefixes act like them)
S3_RAW_PREFIX = "raw/"
# ---- Local Paths ----
# Where to save downloaded files on your computer
LOCAL_RAW_DIR = "data/raw/"
# ---- Database Settings ----
# SQLite database file path
DB_PATH = "data/ecommerce.db"
# Connection string that SQLAlchemy understands
# sqlite:/// means "use SQLite, and the file is at this path"
DB_URI = f"sqlite:///{DB_PATH}"
# ---- Source Files ----
# List of CSV files to process
# We skip geolocation (1M rows, not needed for our analysis)
SOURCE_FILES = [
    "olist_orders_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_customers_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
]
