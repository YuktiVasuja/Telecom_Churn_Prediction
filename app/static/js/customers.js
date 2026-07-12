async function loadCustomers(riskBand) {
  const rows = await api.get(`/api/customers?risk_band=${encodeURIComponent(riskBand)}`);
  const tbody = document.getElementById("customer-table-body");
  tbody.innerHTML = rows.map(r => `
    <tr>
      <td>${r.customer_id}</td>
      <td>${r.contract_type}</td>
      <td>${r.tenure_months}</td>
      <td>$${r.monthly_charges.toFixed(2)}</td>
      <td>${(r.churn_probability * 100).toFixed(1)}%</td>
      <td><span class="risk-pill risk-${r.risk_band}">${r.risk_band}</span></td>
      <td>${(r.top_reasons || []).map(t => `<span class="reason-tag">${t}</span>`).join("")}</td>
    </tr>
  `).join("");
  document.getElementById("row-count").textContent = `${rows.length} customers`;
}

document.getElementById("risk-filter").addEventListener("change", (e) => {
  loadCustomers(e.target.value);
});

loadCustomers("All");
