(async function () {
  try {
    const data = await api.get("/api/overview");

    document.getElementById("stat-total").textContent = data.totals.total_customers ?? "—";
    document.getElementById("stat-high-risk").textContent = data.totals.high_risk_count ?? "—";
    document.getElementById("stat-avg-prob").textContent =
      data.totals.avg_churn_probability != null ? `${(data.totals.avg_churn_probability * 100).toFixed(1)}%` : "—";
    document.getElementById("stat-roc-auc").textContent =
      data.model_metrics.roc_auc != null ? data.model_metrics.roc_auc : "N/A";

    barChart("#chart-contract", data.churn_rate_by_contract, {
      xKey: "contract_type",
      yKey: "churn_rate_pct",
      valueFormat: v => `${v}% predicted churn`,
    });

    barChart("#chart-revenue", data.revenue_at_risk, {
      xKey: "risk_band",
      yKey: "monthly_revenue_at_risk",
      colorKey: "risk_band",
      colorMap: { High: COLORS.alert, Medium: COLORS.warn, Low: COLORS.accent },
      valueFormat: v => `$${v.toLocaleString()} / mo`,
    });

    const m = data.model_metrics;
    if (m && m.accuracy != null) {
      document.getElementById("model-note").textContent =
        m.accuracy >= 0.90
          ? `Model: ${m.model_name}. Accuracy ${(m.accuracy * 100).toFixed(1)}% meets the 90% target.`
          : `Model: ${m.model_name}. Accuracy ${(m.accuracy * 100).toFixed(1)}% — below 90% target. This is expected on the public Telco dataset (churn has real-world drivers not present in the data); ROC-AUC and F1 are the more reliable quality signals here.`;

      const rows = [
        ["Accuracy", (m.accuracy * 100).toFixed(1) + "%"],
        ["Precision", (m.precision * 100).toFixed(1) + "%"],
        ["Recall", (m.recall * 100).toFixed(1) + "%"],
        ["F1 Score", (m.f1_score * 100).toFixed(1) + "%"],
        ["ROC-AUC", m.roc_auc],
        ["Cross-val ROC-AUC", m.cv_roc_auc],
        ["Train / Test size", `${m.n_train} / ${m.n_test}`],
      ];
      const table = document.createElement("table");
      table.className = "data-table";
      table.innerHTML = "<tbody>" + rows.map(r => `<tr><td>${r[0]}</td><td>${r[1]}</td></tr>`).join("") + "</tbody>";
      const holder = document.getElementById("metrics-table");
      holder.innerHTML = "";
      holder.appendChild(table);
    } else {
      document.getElementById("model-note").textContent =
        "No trained model metrics found yet — run ml/train_model.py first.";
    }
  } catch (e) {
    console.error(e);
    document.querySelector(".content").insertAdjacentHTML(
      "afterbegin",
      `<div class="panel" style="border-color:#F2624A">Could not load data. Make sure the database is loaded and scored (see README). Error: ${e.message}</div>`
    );
  }
})();
