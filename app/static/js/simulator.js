const discountInput = document.getElementById("sim-discount");
const discountValue = document.getElementById("sim-discount-value");
discountInput.addEventListener("input", () => {
  discountValue.textContent = discountInput.value;
});

document.getElementById("sim-run-btn").addEventListener("click", async () => {
  const risk_band = document.getElementById("sim-risk-band").value;
  const offer_type = document.getElementById("sim-offer-type").value;
  const discount_percent = Number(discountInput.value);

  const btn = document.getElementById("sim-run-btn");
  btn.textContent = "Running…";
  btn.disabled = true;

  try {
    const result = await api.post("/api/simulate", { risk_band, offer_type, discount_percent });

    document.getElementById("sim-results").innerHTML = `
      <div class="sim-result-item">
        <div class="label">Customers targeted</div>
        <div class="value">${result.customers_targeted}</div>
      </div>
      <div class="sim-result-item">
        <div class="label">Projected retained</div>
        <div class="value value-positive">${result.projected_retained}</div>
      </div>
      <div class="sim-result-item">
        <div class="label">Revenue saved / mo</div>
        <div class="value value-positive">$${result.projected_revenue_saved_monthly.toLocaleString()}</div>
      </div>
      <div class="sim-result-item">
        <div class="label">Net impact / mo</div>
        <div class="value ${result.net_monthly_impact >= 0 ? 'value-positive' : 'value-negative'}">
          $${result.net_monthly_impact.toLocaleString()}
        </div>
      </div>
    `;
    simulationImpactChart("#chart-sim", result);
  } catch (e) {
    document.getElementById("sim-results").innerHTML = `<p style="color:#F2624A">Simulation failed: ${e.message}</p>`;
  } finally {
    btn.textContent = "Run simulation";
    btn.disabled = false;
  }
});
