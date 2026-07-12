"""
simulate.py
-----------
Retention what-if logic: given a risk band and an offer (discount %), estimate
how many customers would likely be retained and the net revenue impact.

Assumption model (documented, not hidden):
- Each risk band has a baseline "save probability" if no offer is made
  (i.e. probability the customer stays despite being flagged at risk).
- A discount offer increases the save probability, with diminishing returns,
  modeled as: new_save_prob = base_save_prob + (1 - base_save_prob) * uplift_factor
  where uplift_factor scales with discount_percent (capped at reasonable bounds).
- This is a simplifying, transparent business assumption for demo purposes --
  in a real deployment these uplift factors would come from historical A/B
  test data, not be guessed.
"""
import sqlite3
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "db", "telecom.db")

BASE_SAVE_PROB = {"High": 0.15, "Medium": 0.45, "Low": 0.85}
MAX_UPLIFT = 0.5  # a discount can add at most 50 percentage points of save probability


def get_connection():
    return sqlite3.connect(DB_PATH)


def run_simulation(risk_band, offer_type, discount_percent):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT c.customer_id, c.monthly_charges
        FROM customers c
        JOIN churn_predictions p ON c.customer_id = p.customer_id
        WHERE p.risk_band = ?
    """, (risk_band,))
    rows = cur.fetchall()

    n_targeted = len(rows)
    total_monthly_revenue = sum(r[1] for r in rows)

    base_prob = BASE_SAVE_PROB.get(risk_band, 0.5)
    uplift = MAX_UPLIFT * min(discount_percent / 50.0, 1.0)  # saturates at 50% discount
    new_save_prob = min(0.98, base_prob + (1 - base_prob) * uplift)

    projected_retained = round(n_targeted * new_save_prob)
    projected_revenue_saved = round(projected_retained * (total_monthly_revenue / n_targeted if n_targeted else 0), 2)
    projected_offer_cost = round(total_monthly_revenue * (discount_percent / 100.0), 2)
    net_impact = round(projected_revenue_saved - projected_offer_cost, 2)

    now = datetime.utcnow().isoformat()
    cur.execute("""
        INSERT INTO retention_simulations
        (risk_band, offer_type, discount_percent, customers_targeted,
         projected_retained, projected_revenue_saved, projected_offer_cost, net_impact, created_at)
        VALUES (?,?,?,?,?,?,?,?,?)
    """, (risk_band, offer_type, discount_percent, n_targeted,
          projected_retained, projected_revenue_saved, projected_offer_cost, net_impact, now))
    conn.commit()
    conn.close()

    return {
        "risk_band": risk_band,
        "offer_type": offer_type,
        "discount_percent": discount_percent,
        "customers_targeted": n_targeted,
        "baseline_save_probability": round(base_prob, 3),
        "projected_save_probability": round(new_save_prob, 3),
        "projected_retained": projected_retained,
        "projected_revenue_saved_monthly": projected_revenue_saved,
        "projected_offer_cost_monthly": projected_offer_cost,
        "net_monthly_impact": net_impact,
    }
