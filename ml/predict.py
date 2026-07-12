"""
predict.py
----------
Scores every customer in the database with the trained model, computes a
SHAP-based "top reasons" explanation for each prediction, and writes the
results back into the churn_predictions table.

Usage:
    python ml/predict.py
"""
import json
import os
import sqlite3
from datetime import datetime

import joblib
import numpy as np
import pandas as pd

try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "db", "telecom.db")
MODEL_PATH = os.path.join(BASE_DIR, "ml", "model.pkl")

NUMERIC_COLS = ["tenure_months", "monthly_charges", "total_charges", "senior_citizen"]
CATEGORICAL_COLS = [
    "gender", "partner", "dependents", "contract_type", "payment_method",
    "paperless_billing", "phone_service", "multiple_lines", "internet_service",
    "online_security", "online_backup", "device_protection", "tech_support",
    "streaming_tv", "streaming_movies",
]

RISK_BANDS = [(0.66, "High"), (0.33, "Medium"), (0.0, "Low")]


def risk_band_for(prob):
    for threshold, label in RISK_BANDS:
        if prob >= threshold:
            return label
    return "Low"


def readable_feature_name(raw_name):
    # Turns "cat__contract_type_Month-to-month" into "Contract: Month-to-month"
    name = raw_name.split("__")[-1]
    for col in NUMERIC_COLS + CATEGORICAL_COLS:
        if name.startswith(col):
            suffix = name[len(col):].lstrip("_")
            pretty_col = col.replace("_", " ").title()
            return f"{pretty_col}: {suffix}" if suffix else pretty_col
    return name


def main():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("""
        SELECT c.*, s.phone_service, s.multiple_lines, s.internet_service,
               s.online_security, s.online_backup, s.device_protection,
               s.tech_support, s.streaming_tv, s.streaming_movies
        FROM customers c
        JOIN services s ON c.customer_id = s.customer_id
    """, conn)

    pipe = joblib.load(MODEL_PATH)
    X = df[NUMERIC_COLS + CATEGORICAL_COLS]
    probs = pipe.predict_proba(X)[:, 1]

    reasons_per_row = [[] for _ in range(len(df))]
    if HAS_SHAP:
        try:
            model = pipe.named_steps["model"]
            prep = pipe.named_steps["prep"]
            X_trans = prep.transform(X)
            if hasattr(X_trans, "toarray"):
                X_trans = X_trans.toarray()
            feature_names = prep.get_feature_names_out()

            explainer = shap.TreeExplainer(model)
            shap_values = explainer.shap_values(X_trans)
            # for binary classifiers shap_values may be a list [class0, class1]
            sv = shap_values[1] if isinstance(shap_values, list) else shap_values

            for i in range(len(df)):
                row_shap = sv[i]
                top_idx = np.argsort(-np.abs(row_shap))[:3]
                reasons_per_row[i] = [
                    readable_feature_name(feature_names[j]) for j in top_idx
                ]
        except Exception as e:
            print(f"SHAP explanation skipped due to: {e}")

    now = datetime.utcnow().isoformat()
    cur = conn.cursor()
    for i, row in df.iterrows():
        prob = float(probs[i])
        band = risk_band_for(prob)
        reasons = json.dumps(reasons_per_row[i])
        cur.execute(
            """UPDATE churn_predictions
               SET churn_probability = ?, risk_band = ?, top_reasons = ?, predicted_at = ?
               WHERE customer_id = ?""",
            (prob, band, reasons, now, row["customer_id"]),
        )
    conn.commit()
    conn.close()
    print(f"Scored {len(df)} customers. Predictions written to churn_predictions table.")


if __name__ == "__main__":
    main()
