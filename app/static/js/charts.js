// Reusable D3.js chart helpers for the Signal dashboard.
// Colors pulled to match style.css tokens.
const COLORS = {
  accent: "#22D3AA",
  alert: "#F2624A",
  warn: "#F4A340",
  muted: "#8A97AC",
  line: "#223049",
  text: "#E7ECF3",
};

function tooltip() {
  let el = d3.select("body").select(".d3-tooltip");
  if (el.empty()) {
    el = d3.select("body").append("div").attr("class", "d3-tooltip").style("opacity", 0);
  }
  return el;
}

function barChart(selector, data, { xKey, yKey, colorKey, colorMap, valueFormat }) {
  const container = d3.select(selector);
  container.selectAll("*").remove();
  const width = container.node().clientWidth || 500;
  const height = 260;
  const margin = { top: 10, right: 20, bottom: 40, left: 50 };

  const svg = container.append("svg")
    .attr("width", width)
    .attr("height", height);

  const x = d3.scaleBand()
    .domain(data.map(d => d[xKey]))
    .range([margin.left, width - margin.right])
    .padding(0.35);

  const y = d3.scaleLinear()
    .domain([0, d3.max(data, d => d[yKey]) * 1.15 || 1])
    .range([height - margin.bottom, margin.top]);

  svg.append("g")
    .attr("transform", `translate(0,${height - margin.bottom})`)
    .call(d3.axisBottom(x).tickSize(0))
    .call(g => g.select(".domain").attr("stroke", COLORS.line))
    .selectAll("text").attr("fill", COLORS.muted).attr("font-size", "11px");

  svg.append("g")
    .attr("transform", `translate(${margin.left},0)`)
    .call(d3.axisLeft(y).ticks(5))
    .call(g => g.select(".domain").remove())
    .call(g => g.selectAll(".tick line").attr("stroke", COLORS.line))
    .selectAll("text").attr("fill", COLORS.muted).attr("font-size", "11px");

  const tt = tooltip();

  svg.selectAll("rect.bar")
    .data(data)
    .join("rect")
    .attr("class", "bar")
    .attr("x", d => x(d[xKey]))
    .attr("y", d => y(d[yKey]))
    .attr("width", x.bandwidth())
    .attr("height", d => (height - margin.bottom) - y(d[yKey]))
    .attr("rx", 4)
    .attr("fill", d => (colorMap ? colorMap[d[colorKey]] || COLORS.accent : COLORS.accent))
    .on("mousemove", (event, d) => {
      tt.style("opacity", 1)
        .html(`<strong>${d[xKey]}</strong><br>${valueFormat ? valueFormat(d[yKey]) : d[yKey]}`)
        .style("left", `${event.pageX + 12}px`)
        .style("top", `${event.pageY - 10}px`);
    })
    .on("mouseleave", () => tt.style("opacity", 0));
}

function simulationImpactChart(selector, result) {
  const container = d3.select(selector);
  container.selectAll("*").remove();
  const data = [
    { label: "Revenue saved", value: result.projected_revenue_saved_monthly, color: COLORS.accent },
    { label: "Offer cost", value: result.projected_offer_cost_monthly, color: COLORS.alert },
    { label: "Net impact", value: result.net_monthly_impact, color: result.net_monthly_impact >= 0 ? COLORS.accent : COLORS.alert },
  ];
  barChart(selector, data, {
    xKey: "label",
    yKey: "value",
    colorKey: "label",
    colorMap: Object.fromEntries(data.map(d => [d.label, d.color])),
    valueFormat: v => `$${v.toLocaleString()}`,
  });
}
