"""
export_for_bi_tools.py
-----------------------
OPTIONAL bonus script. The core dashboard runs entirely inside the Flask
website (D3.js) and does NOT need this. This script exports clean CSVs from
the analytics views so you can optionally build a Tableau Public or
Power BI workbook on top of the same data, e.g. for a resume artifact.

Note: Tableau Public / Power BI's free "Publish to Web" both require
uploading your workbook to the vendor's public cloud to get a shareable
embed link -- so only run this on non-sensitive/sample data if you plan to
publish it.

Usage:
    python powerbi/export_for_bi_tools.py
"""
import os
import sqlite3
import csv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "db", "telecom.db")
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(OUT_DIR, exist_ok=True)

VIEWS = ["churn_rate_by_contract", "revenue_at_risk", "high_risk_customers"]


def export():
    conn = sqlite3.connect(DB_PATH)
    for view in VIEWS:
        cur = conn.execute(f"SELECT * FROM {view}")
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        out_path = os.path.join(OUT_DIR, f"{view}.csv")
        with open(out_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(cols)
            writer.writerows(rows)
        print(f"Exported {len(rows)} rows -> {out_path}")
    conn.close()


if __name__ == "__main__":
    export()
