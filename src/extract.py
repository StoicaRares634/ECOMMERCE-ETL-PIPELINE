import boto3
import os
import pandas as pd
from config.config import (
    S3_BUCKET, S3_RAW_PREFIX,
    LOCAL_RAW_DIR, SOURCE_FILES
)

def download_from_s3() :
    """
    Download raw CSV files from AWS S3 to local disk.
    This simulates a real-world scenario where source data
    lives in cloud storage (S3, Azure Blob, GCS) and your
    pipeline needs to pull it down for processing.
    """
    # Create an S3 client
    # boto3 automatically finds your credentials from
    # 'aws configure' (stored in ~/.aws/credentials)
    s3 = boto3.client("s3")
    os.makedirs(LOCAL_RAW_DIR, exist_ok=True)

    downloaded = 0

    for filename in SOURCE_FILES:
        # Build the S3 key (path inside the bucket)
        # Example: "raw/olist_orders_
        s3_key = f"{S3_RAW_PREFIX}{filename}"

        # Build the local path where we'll save the file
        # Example: "data/raw/olist_orders_dataset.csv"
        local_path = os.path.join(LOCAL_RAW_DIR, filename)

        try:
            print(f"  Downloading  {filename}...")

            # This is the magic line - download from S3!
            # Arguments: bucket name, S3 key, local file path
            s3.download_file(S3_BUCKET, s3_key, local_path)

            # Get file size for logging
            size_mb = os.path.getsize(local_path) / (1024 * 1024)
            print(f"   -> Saved ({size_mb:.1f} MB)")
            downloaded += 1
        except Exception as e:
            print(f"    ->ERROR: {e}")
        
    print(f"  Extracted {downloaded} / {len(SOURCE_FILES)} files")
    return downloaded

def load_raw_data():
    """
    Read all downloaded CSVs into pandas DataFrames.
    Returns a dictionary like:
    {
    "orders": DataFrame with 100k rows,
    "order_items": DataFrame with 113k rows,
    "customers": DataFrame with 100k rows,
    ...
    }
    """
    dataframes = {}

    for filename in SOURCE_FILES:
        path = os.path.join(LOCAL_RAW_DIR, filename)
        # Create a clean name from the filename
        # "olist_orders_dataset.csv" -> "orders"
        name = filename.replace("olist_", "")
        name = name.replace("_dataset.csv", "")
        name = name.replace(".csv", "")

        # pd.read_csv reads a CSV file into a DataFrame
        # A DataFrame is basically a table (rows + columns)

        dataframes[name] = pd.read_csv(path)

        rows = len(dataframes[name])
        cols = len(dataframes[name].columns)
        print(f"  Loaded {name}: {rows:,} rows  x {cols} cols")

    return dataframes





