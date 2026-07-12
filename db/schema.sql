-- Telecom Customer Churn Prediction - Database Schema
-- Works on SQLite out of the box; column types are kept portable so this
-- also runs on MySQL/MariaDB with minimal changes (see README).

DROP TABLE IF EXISTS retention_simulations;
DROP TABLE IF EXISTS churn_predictions;
DROP TABLE IF EXISTS services;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    customer_id       TEXT PRIMARY KEY,
    gender             TEXT,
    senior_citizen     INTEGER,
    partner            TEXT,
    dependents         TEXT,
    tenure_months      INTEGER,
    contract_type      TEXT,
    payment_method     TEXT,
    paperless_billing  TEXT,
    monthly_charges    REAL,
    total_charges      REAL
);

CREATE TABLE services (
    customer_id        TEXT PRIMARY KEY,
    phone_service       TEXT,
    multiple_lines      TEXT,
    internet_service    TEXT,
    online_security     TEXT,
    online_backup       TEXT,
    device_protection   TEXT,
    tech_support        TEXT,
    streaming_tv         TEXT,
    streaming_movies     TEXT,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE churn_predictions (
    customer_id         TEXT PRIMARY KEY,
    churn_actual         TEXT,             -- ground truth label if available, else NULL
    churn_probability    REAL NOT NULL,
    risk_band             TEXT NOT NULL,    -- Low / Medium / High
    top_reasons           TEXT,             -- JSON string of SHAP top features
    predicted_at           TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE retention_simulations (
    sim_id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    risk_band               TEXT NOT NULL,
    offer_type               TEXT NOT NULL,
    discount_percent          REAL NOT NULL,
    customers_targeted         INTEGER NOT NULL,
    projected_retained          INTEGER NOT NULL,
    projected_revenue_saved      REAL NOT NULL,
    projected_offer_cost          REAL NOT NULL,
    net_impact                     REAL NOT NULL,
    created_at                      TEXT NOT NULL
);

-- ---------- Analytics Views ----------

DROP VIEW IF EXISTS high_risk_customers;
CREATE VIEW high_risk_customers AS
SELECT c.customer_id, c.contract_type, c.monthly_charges, c.tenure_months,
       p.churn_probability, p.risk_band, p.top_reasons
FROM customers c
JOIN churn_predictions p ON c.customer_id = p.customer_id
WHERE p.risk_band = 'High'
ORDER BY p.churn_probability DESC;

DROP VIEW IF EXISTS churn_rate_by_contract;
CREATE VIEW churn_rate_by_contract AS
SELECT c.contract_type,
       COUNT(*) AS total_customers,
       SUM(CASE WHEN p.churn_probability >= 0.5 THEN 1 ELSE 0 END) AS predicted_churners,
       ROUND(100.0 * SUM(CASE WHEN p.churn_probability >= 0.5 THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers c
JOIN churn_predictions p ON c.customer_id = p.customer_id
GROUP BY c.contract_type;

DROP VIEW IF EXISTS revenue_at_risk;
CREATE VIEW revenue_at_risk AS
SELECT p.risk_band,
       COUNT(*) AS customer_count,
       ROUND(SUM(c.monthly_charges), 2) AS monthly_revenue_at_risk
FROM customers c
JOIN churn_predictions p ON c.customer_id = p.customer_id
GROUP BY p.risk_band;
