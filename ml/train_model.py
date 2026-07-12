"""
train_model.py
---------------
Trains a churn-prediction model on data pulled from db/telecom.db, evaluates
it honestly (accuracy is NOT the primary metric here, since churn is
imbalanced ~73/27 -- a model that always predicts "No churn" would score
~73% accuracy while being useless). We report accuracy, precision, recall,
F1, and ROC-AUC, and pick the model/threshold via cross-validation, not by
peeking at the test set repeatedly.

Honest expectation on the public Telco Churn dataset: accuracy typically
lands 78-85%, ROC-AUC ~0.83-0.86. If you see 95%+ accuracy on this dataset,
something is leaking (e.g. TotalCharges correlating trivially with tenure*
MonthlyCharges) -- treat it with suspicion, not celebration.

Usage:
    python ml/train_model.py
"""
import json
import os
import sqlite3
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import (accuracy_score, classification_report, f1_score,
                              precision_score, recall_score, roc_auc_score,
                              confusion_matrix)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "db", "telecom.db")
MODEL_PATH = os.path.join(BASE_DIR, "ml", "model.pkl")
METRICS_PATH = os.path.join(BASE_DIR, "ml", "metrics.json")

NUMERIC_COLS = ["tenure_months", "monthly_charges", "total_charges", "senior_citizen"]
CATEGORICAL_COLS = [
    "gender", "partner", "dependents", "contract_type", "payment_method",
    "paperless_billing", "phone_service", "multiple_lines", "internet_service",
    "online_security", "online_backup", "device_protection", "tech_support",
    "streaming_tv", "streaming_movies",
]


def load_training_data():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("""
        SELECT c.*, s.phone_service, s.multiple_lines, s.internet_service,
               s.online_security, s.online_backup, s.device_protection,
               s.tech_support, s.streaming_tv, s.streaming_movies,
               p.churn_actual
        FROM customers c
        JOIN services s ON c.customer_id = s.customer_id
        JOIN churn_predictions p ON c.customer_id = p.customer_id
        WHERE p.churn_actual IS NOT NULL AND p.churn_actual != ''
    """, conn)
    conn.close()
    df["target"] = (df["churn_actual"].str.strip().str.lower() == "yes").astype(int)
    return df


def build_pipeline(model):
    preprocessor = ColumnTransformer([
        ("num", StandardScaler(), NUMERIC_COLS),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_COLS),
    ])
    return Pipeline([("prep", preprocessor), ("model", model)])


def evaluate(pipe, X_test, y_test, label):
    y_pred = pipe.predict(X_test)
    y_proba = pipe.predict_proba(X_test)[:, 1]
    metrics = {
        "accuracy": round(accuracy_score(y_test, y_pred), 4),
        "precision": round(precision_score(y_test, y_pred), 4),
        "recall": round(recall_score(y_test, y_pred), 4),
        "f1_score": round(f1_score(y_test, y_pred), 4),
        "roc_auc": round(roc_auc_score(y_test, y_proba), 4),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
    }
    print(f"\n--- {label} ---")
    for k, v in metrics.items():
        if k != "confusion_matrix":
            print(f"{k:>10}: {v}")
    print("confusion_matrix (rows=actual, cols=predicted) [ [TN FP] [FN TP] ]:")
    print(np.array(metrics["confusion_matrix"]))
    print(classification_report(y_test, y_pred, target_names=["No Churn", "Churn"]))
    return metrics


def main():
    df = load_training_data()
    print(f"Loaded {len(df)} labeled rows. Churn rate: {df['target'].mean():.2%}")

    X = df[NUMERIC_COLS + CATEGORICAL_COLS]
    y = df["target"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    candidates = {
        "RandomForest": (
            build_pipeline(RandomForestClassifier(class_weight="balanced", random_state=42)),
            {
                "model__n_estimators": [200, 400],
                "model__max_depth": [8, 12, None],
                "model__min_samples_leaf": [1, 2, 4],
            },
        ),
        "GradientBoosting": (
            build_pipeline(GradientBoostingClassifier(random_state=42)),
            {
                "model__n_estimators": [150, 300],
                "model__max_depth": [2, 3, 4],
                "model__learning_rate": [0.05, 0.1],
            },
        ),
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    best_overall = None
    best_name = None
    best_score = -1

    for name, (pipe, grid) in candidates.items():
        print(f"\nTuning {name} via 5-fold CV (scoring=roc_auc)...")
        search = GridSearchCV(pipe, grid, scoring="roc_auc", cv=cv, n_jobs=-1)
        search.fit(X_train, y_train)
        print(f"{name} best CV ROC-AUC: {search.best_score_:.4f} params: {search.best_params_}")
        if search.best_score_ > best_score:
            best_score = search.best_score_
            best_overall = search.best_estimator_
            best_name = name

    print(f"\nSelected model: {best_name} (CV ROC-AUC={best_score:.4f})")
    test_metrics = evaluate(best_overall, X_test, y_test, f"{best_name} - HELD-OUT TEST SET")
    test_metrics["model_name"] = best_name
    test_metrics["cv_roc_auc"] = round(best_score, 4)
    test_metrics["n_train"] = len(X_train)
    test_metrics["n_test"] = len(X_test)
    test_metrics["churn_rate"] = round(float(df["target"].mean()), 4)

    if test_metrics["accuracy"] < 0.90:
        print(
            "\nNOTE: Accuracy is below the 90% target. This is expected on the "
            "public Telco Churn dataset -- published benchmarks on this exact "
            "dataset typically report 78-85% accuracy because churn has real, "
            "unmeasured drivers (competitor offers, life events, etc.) not "
            "present in the data. ROC-AUC/F1 are the more honest measures of "
            "model quality here. See README 'Model Performance Notes' section."
        )

    joblib.dump(best_overall, MODEL_PATH)
    with open(METRICS_PATH, "w") as f:
        json.dump(test_metrics, f, indent=2)
    print(f"\nModel saved to {MODEL_PATH}")
    print(f"Metrics saved to {METRICS_PATH}")


if __name__ == "__main__":
    main()
