"""
app.py
------
Flask application serving the churn analytics dashboard.

Run:
    python app/app.py
Then open http://127.0.0.1:5000
"""
import json
import os
import sqlite3

from flask import Flask, jsonify, render_template, request

import simulate

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "db", "telecom.db")
METRICS_PATH = os.path.join(BASE_DIR, "ml", "metrics.json")

app = Flask(__name__)


def query_db(sql, params=()):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.execute(sql, params)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


# ---------- Page routes ----------

@app.route("/")
def overview():
    return render_template("overview.html", active="overview")


@app.route("/customers")
def customers_page():
    return render_template("customers.html", active="customers")


@app.route("/simulator")
def simulator_page():
    return render_template("simulator.html", active="simulator")


# ---------- API routes ----------

@app.route("/api/overview")
def api_overview():
    contract_stats = query_db("SELECT * FROM churn_rate_by_contract")
    revenue_risk = query_db("SELECT * FROM revenue_at_risk")
    totals = query_db("""
        SELECT COUNT(*) AS total_customers,
               SUM(CASE WHEN p.risk_band='High' THEN 1 ELSE 0 END) AS high_risk_count,
               ROUND(AVG(p.churn_probability), 4) AS avg_churn_probability
        FROM churn_predictions p
    """)[0]

    metrics = {}
    if os.path.exists(METRICS_PATH):
        with open(METRICS_PATH) as f:
            metrics = json.load(f)

    return jsonify({
        "totals": totals,
        "churn_rate_by_contract": contract_stats,
        "revenue_at_risk": revenue_risk,
        "model_metrics": metrics,
    })


@app.route("/api/customers")
def api_customers():
    risk_filter = request.args.get("risk_band")
    sql = """
        SELECT c.customer_id, c.contract_type, c.tenure_months, c.monthly_charges,
               p.churn_probability, p.risk_band, p.top_reasons
        FROM customers c
        JOIN churn_predictions p ON c.customer_id = p.customer_id
    """
    params = ()
    if risk_filter and risk_filter != "All":
        sql += " WHERE p.risk_band = ?"
        params = (risk_filter,)
    sql += " ORDER BY p.churn_probability DESC"

    rows = query_db(sql, params)
    for r in rows:
        try:
            r["top_reasons"] = json.loads(r["top_reasons"]) if r["top_reasons"] else []
        except (TypeError, json.JSONDecodeError):
            r["top_reasons"] = []
    return jsonify(rows)


@app.route("/api/simulate", methods=["POST"])
def api_simulate():
    payload = request.get_json(force=True)
    risk_band = payload.get("risk_band", "High")
    offer_type = payload.get("offer_type", "Discount")
    discount_percent = float(payload.get("discount_percent", 10))

    result = simulate.run_simulation(risk_band, offer_type, discount_percent)
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
