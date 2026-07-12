"""
load_data.py
------------
Loads the raw Telco Churn CSV (Kaggle format) into a normalized SQLite
database (db/telecom.db) using the schema in db/schema.sql.

Usage:
    python data/load_data.py --csv data/raw/telco_churn.csv
    python data/load_data.py --csv data/raw/telco_churn_sample.csv   # test run
"""
import argparse
import csv
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "db", "telecom.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "db", "schema.sql")


def to_float(val, default=0.0):
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def build_db(csv_path):
    if not os.path.exists(csv_path):
        raise FileNotFoundError(
            f"CSV not found at {csv_path}. Download the dataset (see README) "
            f"or run data/generate_sample_data.py for a test run."
        )

    conn = sqlite3.connect(DB_PATH)
    with open(SCHEMA_PATH) as f:
        conn.executescript(f.read())

    cust_rows, svc_rows, churn_rows = [], [], []

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cid = row["customerID"]
            cust_rows.append((
                cid, row["gender"], int(row["SeniorCitizen"]), row["Partner"],
                row["Dependents"], int(row["tenure"]), row["Contract"],
                row["PaymentMethod"], row["PaperlessBilling"],
                to_float(row["MonthlyCharges"]), to_float(row["TotalCharges"]),
            ))
            svc_rows.append((
                cid, row["PhoneService"], row["MultipleLines"], row["InternetService"],
                row["OnlineSecurity"], row["OnlineBackup"], row["DeviceProtection"],
                row["TechSupport"], row["StreamingTV"], row["StreamingMovies"],
            ))
            # store ground-truth churn label temporarily; prediction script
            # will overwrite churn_probability/risk_band after scoring.
            churn_rows.append((cid, row.get("Churn", None)))

    conn.executemany(
        "INSERT INTO customers VALUES (?,?,?,?,?,?,?,?,?,?,?)", cust_rows
    )
    conn.executemany(
        "INSERT INTO services VALUES (?,?,?,?,?,?,?,?,?,?)", svc_rows
    )
    # seed churn_predictions with actual labels + placeholder scores (0.0)
    # so the table has a row per customer; predict.py fills in real values.
    from datetime import datetime
    now = datetime.utcnow().isoformat()
    conn.executemany(
        "INSERT INTO churn_predictions (customer_id, churn_actual, churn_probability, risk_band, top_reasons, predicted_at) "
        "VALUES (?,?,?,?,?,?)",
        [(cid, label, 0.0, "Low", "[]", now) for cid, label in churn_rows],
    )

    conn.commit()
    conn.close()
    print(f"Loaded {len(cust_rows)} customers into {DB_PATH}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, help="Path to raw Telco churn CSV")
    args = parser.parse_args()
    build_db(args.csv)
