"""
generate_sample_data.py
------------------------
Creates a small SYNTHETIC dataset that mirrors the column structure of the
real Kaggle 'Telco Customer Churn' dataset. This exists ONLY so the pipeline
can be test-run end-to-end without internet access.

For real results, download the actual dataset (see README) and place it at:
    data/raw/telco_churn.csv

Usage:
    python generate_sample_data.py
"""
import csv
import random
import os

random.seed(42)

OUT_PATH = os.path.join(os.path.dirname(__file__), "raw", "telco_churn_sample.csv")
os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)

CONTRACTS = ["Month-to-month", "One year", "Two year"]
PAYMENTS = ["Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"]
INTERNET = ["DSL", "Fiber optic", "No"]
YESNO = ["Yes", "No"]
YESNONS = ["Yes", "No", "No internet service"]

N = 800
rows = []
for i in range(1, N + 1):
    tenure = random.randint(0, 72)
    contract = random.choices(CONTRACTS, weights=[0.55, 0.25, 0.20])[0]
    internet = random.choices(INTERNET, weights=[0.35, 0.45, 0.20])[0]
    monthly = round(random.uniform(18.0, 120.0), 2)
    total = round(monthly * max(tenure, 1) * random.uniform(0.9, 1.05), 2)
    tech_support = random.choice(YESNONS) if internet != "No" else "No internet service"
    online_security = random.choice(YESNONS) if internet != "No" else "No internet service"

    # Bake in a realistic-ish churn signal so the sample model has something to learn:
    # short tenure + month-to-month + fiber + no tech support => higher churn risk
    risk_score = 0
    risk_score += 2 if contract == "Month-to-month" else 0
    risk_score += 1 if internet == "Fiber optic" else 0
    risk_score += 1 if tech_support in ("No",) else 0
    risk_score += 2 if tenure < 12 else (0 if tenure < 48 else -1)
    risk_score += 1 if monthly > 80 else 0
    churn_prob = min(0.95, max(0.03, 0.12 * risk_score + random.uniform(-0.1, 0.1)))
    churn = "Yes" if random.random() < churn_prob else "No"

    rows.append({
        "customerID": f"SAMP-{i:04d}",
        "gender": random.choice(["Male", "Female"]),
        "SeniorCitizen": random.choices([0, 1], weights=[0.84, 0.16])[0],
        "Partner": random.choice(YESNO),
        "Dependents": random.choice(YESNO),
        "tenure": tenure,
        "PhoneService": random.choices(YESNO, weights=[0.9, 0.1])[0],
        "MultipleLines": random.choice(["Yes", "No", "No phone service"]),
        "InternetService": internet,
        "OnlineSecurity": online_security,
        "OnlineBackup": random.choice(YESNONS) if internet != "No" else "No internet service",
        "DeviceProtection": random.choice(YESNONS) if internet != "No" else "No internet service",
        "TechSupport": tech_support,
        "StreamingTV": random.choice(YESNONS) if internet != "No" else "No internet service",
        "StreamingMovies": random.choice(YESNONS) if internet != "No" else "No internet service",
        "Contract": contract,
        "PaperlessBilling": random.choice(YESNO),
        "PaymentMethod": random.choice(PAYMENTS),
        "MonthlyCharges": monthly,
        "TotalCharges": total,
        "Churn": churn,
    })

with open(OUT_PATH, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

print(f"Synthetic sample dataset written to {OUT_PATH} ({N} rows)")
