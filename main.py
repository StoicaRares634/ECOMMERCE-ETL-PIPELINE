"""
E-Commerce ETL Pipeline
========================
Run with: python main.py
This script orchestrates the entire pipeline:
1. Extract raw CSVs from AWS S3
2. Transform (clean, normalize, build fact table)
3. Load into SQLite database
4. Run data quality checks
5. Execute analysis queries
Author: Rares-Nicolae Stoica
"""

import time
import sys

from src.extract import download_from_s3, load_raw_data
from src.transform import run_transformations
from src.load import load_to_database
from src.quality_checks import run_quality_checks
from src.queries import run_analysis

def main():
    """Run the ETL pipeline."""

    start_time = time.time()
    print("=" * 55)
    print("  E-COMMERCE ETL PIPELINE")
    print("  " + "=" * 51)
    print()

    # ---- STEP 1: EXTRACT ----
    print("[1/5] EXTRACT - Downloading from S3...")
    try:
        download_from_s3()
    except Exception as e:
        print(f" S3 download failed: {e}")
        print(" Trying to use local files instead...")

    raw_data = load_raw_data()
    print(f" Total tables loaded: {len(raw_data)}")

    # ---- STEP 2: TRANSFORM ----
    print("\n[2/5] TRANSFORM - Cleaning data...")
    clean_data = run_transformations(raw_data)

    # ---- STEP 3: LOAD ----
    print("\n[3/5] LOAD - Saving to database...")
    engine = load_to_database(clean_data)

    # ---- STEP 4: QUALITY CHECKS ----
    print("\n[4/5] QUALITY - Validating data...")
    checks_passed = run_quality_checks(clean_data, engine)

    if not checks_passed:
        print("\n WARNING: Some quality checks failed!")
        print(" In production, this would trigger an alert.")
        # We continue anyway for learning purposes
    
    # ---- STEP 5: ANALYSIS ----
    print("\n[5/5] ANALYZE - Running queries...")
    run_analysis(engine)

    # ---- DONE ----
    elapsed = round(time.time() - start_time, 1)
    print("\n" + "=" * 55)
    print(f" PIPELINE COMPLETE ({elapsed} seconds)")

    print("=" * 55)

if __name__ == "__main__":
    main()


    


