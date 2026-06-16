const CHART_COLORS = {
    blue: "#2563eb",
    green: "#16a34a",
    amber: "#f59e0b",
    red: "#dc2626",
    slate: "#64748b",
    purple: "#7c3aed",
    teal: "#0d9488",
};

function setupNav() {
    const links = document.querySelectorAll(".nav-link");
    const pages = document.querySelectorAll(".page");

    const activate = (sectionId) => {
        const link = [...links].find((l) => l.dataset.section === sectionId);
        if (!link) return;
        links.forEach((l) => l.classList.remove("active"));
        pages.forEach((p) => p.classList.remove("active"));
        link.classList.add("active");
        document.getElementById(sectionId).classList.add("active");
    };

    links.forEach((link) => {
        link.addEventListener("click", () => {
            activate(link.dataset.section);
            window.location.hash = link.dataset.section;
        });
    });

    if (window.location.hash) {
        activate(window.location.hash.slice(1));
    }
}

function formatCurrency(value) {
    return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 })
        .format(value || 0);
}

function formatPercent(value) {
    return `${(value ?? 0).toFixed(1)}%`;
}

function statusClass(value, goodThreshold, warnThreshold, higherIsBetter = true) {
    if (value === null || value === undefined) return "";
    const passesGood = higherIsBetter ? value >= goodThreshold : value <= goodThreshold;
    const passesWarn = higherIsBetter ? value >= warnThreshold : value <= warnThreshold;
    if (passesGood) return "good";
    if (passesWarn) return "warn";
    return "bad";
}

function createKpiCard(container, label, value, cssClass = "") {
    const card = document.createElement("div");
    card.className = "kpi-card";
    card.innerHTML = `
        <div class="kpi-label">${label}</div>
        <div class="kpi-value ${cssClass}">${value}</div>
    `;
    container.appendChild(card);
}

function groupSum(rows, groupKey, valueKey) {
    const totals = {};
    rows.forEach((row) => {
        const key = row[groupKey];
        totals[key] = (totals[key] || 0) + (row[valueKey] || 0);
    });
    return totals;
}

function renderExecutive(data) {
    const grid = document.getElementById("exec-kpi-grid");
    const k = data.kpi_summary;

    createKpiCard(grid, "Total Budget", formatCurrency(k.total_budget));
    createKpiCard(grid, "Actual Cost", formatCurrency(k.actual_cost));
    createKpiCard(grid, "Cost Variance %", formatPercent(k.cost_variance_pct),
        statusClass(k.cost_variance_pct, 0, -10));
    createKpiCard(grid, "Forecast at Completion", formatCurrency(k.forecast_at_completion));
    createKpiCard(grid, "Inspection Pass Rate", formatPercent(k.inspection_pass_rate),
        statusClass(k.inspection_pass_rate, 85, 70));
    createKpiCard(grid, "Open Inspections", k.open_inspection_count);
    createKpiCard(grid, "Overdue RFIs", k.overdue_rfi_count, statusClass(k.overdue_rfi_count, 0, 5, false));
    createKpiCard(grid, "Overdue Submittals", k.overdue_submittal_count,
        statusClass(k.overdue_submittal_count, 0, 5, false));
    createKpiCard(grid, "Document Approval Rate", formatPercent(k.document_approval_rate));
    createKpiCard(grid, "Change Order Value", formatCurrency(k.change_order_value));
    createKpiCard(grid, "Safety Observations", k.safety_observation_count);
    createKpiCard(grid, "Avg Health Score", k.average_project_health_score,
        statusClass(k.average_project_health_score, 80, 60));

    const tbody = document.querySelector("#health-score-table tbody");
    [...data.projects]
        .sort((a, b) => b.project_health_score - a.project_health_score)
        .forEach((p) => {
            const row = document.createElement("tr");
            const scoreCls = statusClass(p.project_health_score, 80, 60);
            row.innerHTML = `
                <td>${p.project_name}</td>
                <td><span class="badge ${statusClass(p.project_health_score, 80, 60)}">${p.status}</span></td>
                <td>${formatPercent(p.cost_variance_pct)}</td>
                <td>${formatPercent(p.inspection_pass_rate)}</td>
                <td class="kpi-value ${scoreCls}" style="font-size:14px">${p.project_health_score}</td>
            `;
            tbody.appendChild(row);
        });
}

function renderCost(data) {
    const grid = document.getElementById("cost-kpi-grid");
    const k = data.kpi_summary;
    createKpiCard(grid, "Total Budget", formatCurrency(k.total_budget));
    createKpiCard(grid, "Actual Cost", formatCurrency(k.actual_cost));
    createKpiCard(grid, "Committed Cost", formatCurrency(k.committed_cost));
    createKpiCard(grid, "Cost Variance", formatCurrency(k.cost_variance));
    createKpiCard(grid, "Cost Variance %", formatPercent(k.cost_variance_pct),
        statusClass(k.cost_variance_pct, 0, -10));
    createKpiCard(grid, "Forecast at Completion", formatCurrency(k.forecast_at_completion));

    const projects = data.projects;
    new Chart(document.getElementById("costVarianceChart"), {
        type: "bar",
        data: {
            labels: projects.map((p) => p.project_name),
            datasets: [
                { label: "Budget", data: projects.map((p) => p.total_budget), backgroundColor: CHART_COLORS.blue },
                { label: "Actual Cost", data: projects.map((p) => p.actual_cost), backgroundColor: CHART_COLORS.amber },
            ],
        },
        options: { responsive: true, scales: { x: { ticks: { autoSkip: false, maxRotation: 60 } } } },
    });

    const monthly = {};
    data.monthly_cost.forEach((row) => {
        if (!monthly[row.period]) monthly[row.period] = { budget: 0, actual: 0 };
        monthly[row.period].budget += row.budget_amount;
        monthly[row.period].actual += row.actual_cost;
    });
    const periods = Object.keys(monthly).sort();
    new Chart(document.getElementById("monthlyCostChart"), {
        type: "line",
        data: {
            labels: periods,
            datasets: [
                { label: "Budget", data: periods.map((p) => monthly[p].budget), borderColor: CHART_COLORS.blue,
                  backgroundColor: "transparent", tension: 0.25 },
                { label: "Actual Cost", data: periods.map((p) => monthly[p].actual), borderColor: CHART_COLORS.amber,
                  backgroundColor: "transparent", tension: 0.25 },
            ],
        },
        options: { responsive: true },
    });
}

function renderInspections(data) {
    const grid = document.getElementById("inspection-kpi-grid");
    const k = data.kpi_summary;
    createKpiCard(grid, "Inspection Pass Rate", formatPercent(k.inspection_pass_rate),
        statusClass(k.inspection_pass_rate, 85, 70));
    createKpiCard(grid, "Open Inspections", k.open_inspection_count);

    const totals = { Passed: 0, Failed: 0, "Conditional Pass": 0, Open: 0 };
    data.inspection_status.forEach((row) => {
        totals.Passed += row.passed;
        totals.Failed += row.failed;
        totals["Conditional Pass"] += row.conditional_pass;
        totals.Open += row.open_count;
    });

    new Chart(document.getElementById("inspectionStatusChart"), {
        type: "bar",
        data: {
            labels: Object.keys(totals),
            datasets: [{
                label: "Inspections",
                data: Object.values(totals),
                backgroundColor: [CHART_COLORS.green, CHART_COLORS.red, CHART_COLORS.amber, CHART_COLORS.slate],
            }],
        },
        options: { responsive: true, plugins: { legend: { display: false } } },
    });
}

function renderDocuments(data) {
    const grid = document.getElementById("document-kpi-grid");
    const k = data.kpi_summary;
    createKpiCard(grid, "Document Approval Rate", formatPercent(k.document_approval_rate));
    createKpiCard(grid, "Overdue RFIs", k.overdue_rfi_count);
    createKpiCard(grid, "Overdue Submittals", k.overdue_submittal_count);

    const byType = {};
    data.document_control.forEach((row) => {
        if (!byType[row.document_type]) byType[row.document_type] = { approved: 0, rejected: 0, pending: 0, overdue: 0 };
        byType[row.document_type].approved += row.approved;
        byType[row.document_type].rejected += row.rejected;
        byType[row.document_type].pending += row.pending;
        byType[row.document_type].overdue += row.overdue;
    });
    const types = Object.keys(byType);

    new Chart(document.getElementById("documentStatusChart"), {
        type: "bar",
        data: {
            labels: types,
            datasets: [
                { label: "Approved", data: types.map((t) => byType[t].approved), backgroundColor: CHART_COLORS.green },
                { label: "Rejected", data: types.map((t) => byType[t].rejected), backgroundColor: CHART_COLORS.red },
                { label: "Pending", data: types.map((t) => byType[t].pending), backgroundColor: CHART_COLORS.amber },
                { label: "Overdue", data: types.map((t) => byType[t].overdue), backgroundColor: CHART_COLORS.purple },
            ],
        },
        options: { responsive: true, scales: { x: { stacked: true }, y: { stacked: true } } },
    });
}

function renderResources(data) {
    const grid = document.getElementById("resource-kpi-grid");
    const k = data.kpi_summary;
    createKpiCard(grid, "Manpower Utilization", formatPercent(k.manpower_utilization_rate),
        statusClass(k.manpower_utilization_rate, 80, 65));
    createKpiCard(grid, "Equipment Utilization", formatPercent(k.equipment_utilization_rate),
        statusClass(k.equipment_utilization_rate, 80, 65));

    const byResource = {};
    data.resource_utilization.forEach((row) => {
        if (!byResource[row.resource_name]) byResource[row.resource_name] = { planned: 0, actual: 0, type: row.resource_type };
        byResource[row.resource_name].planned += row.planned_hours;
        byResource[row.resource_name].actual += row.actual_hours;
    });
    const names = Object.keys(byResource);
    const rates = names.map((n) => (byResource[n].actual / byResource[n].planned) * 100);

    new Chart(document.getElementById("resourceUtilizationChart"), {
        type: "bar",
        data: {
            labels: names,
            datasets: [{
                label: "Utilization Rate %",
                data: rates,
                backgroundColor: names.map((n) => byResource[n].type === "Labor" ? CHART_COLORS.blue : CHART_COLORS.teal),
            }],
        },
        options: { responsive: true, indexAxis: "y", plugins: { legend: { display: false } } },
    });
}

function renderChangeOrders(data) {
    const grid = document.getElementById("changeorder-kpi-grid");
    const k = data.kpi_summary;
    createKpiCard(grid, "Change Order Value", formatCurrency(k.change_order_value));
    createKpiCard(grid, "Total Change Orders", data.change_orders.length);

    const byMonth = {};
    data.change_orders.forEach((co) => {
        const month = co.submitted_date.slice(0, 7);
        byMonth[month] = (byMonth[month] || 0) + co.cost_impact;
    });
    const months = Object.keys(byMonth).sort();

    new Chart(document.getElementById("changeOrderTrendChart"), {
        type: "line",
        data: {
            labels: months,
            datasets: [{
                label: "Change Order Value",
                data: months.map((m) => byMonth[m]),
                borderColor: CHART_COLORS.purple,
                backgroundColor: "rgba(124, 58, 237, 0.15)",
                fill: true,
                tension: 0.3,
            }],
        },
        options: { responsive: true },
    });
}

function renderSafety(data) {
    const grid = document.getElementById("safety-kpi-grid");
    const k = data.kpi_summary;
    createKpiCard(grid, "Safety Observations", k.safety_observation_count);

    const bySeverity = groupSum(data.safety_observations.map((o) => ({ ...o, count: 1 })), "severity", "count");
    const byType = groupSum(data.safety_observations.map((o) => ({ ...o, count: 1 })), "observation_type", "count");

    new Chart(document.getElementById("safetySeverityChart"), {
        type: "bar",
        data: {
            labels: Object.keys(bySeverity),
            datasets: [{
                label: "Observations",
                data: Object.values(bySeverity),
                backgroundColor: [CHART_COLORS.green, CHART_COLORS.amber, CHART_COLORS.red, "#7f1d1d"],
            }],
        },
        options: { responsive: true, plugins: { legend: { display: false } } },
    });

    new Chart(document.getElementById("safetyTypeChart"), {
        type: "bar",
        data: {
            labels: Object.keys(byType),
            datasets: [{
                label: "Observations",
                data: Object.values(byType),
                backgroundColor: CHART_COLORS.teal,
            }],
        },
        options: { responsive: true, indexAxis: "y", plugins: { legend: { display: false } } },
    });
}

async function loadDashboard() {
    const response = await fetch("data/dashboard_data.json");
    if (!response.ok) {
        throw new Error(`Failed to load dashboard data: ${response.status}`);
    }
    return response.json();
}

function init() {
    setupNav();
    loadDashboard()
        .then((data) => {
            document.getElementById("generated-at").textContent = `Data as of ${data.generated_at}`;
            renderExecutive(data);
            renderCost(data);
            renderInspections(data);
            renderDocuments(data);
            renderResources(data);
            renderChangeOrders(data);
            renderSafety(data);
        })
        .catch((error) => {
            document.getElementById("generated-at").textContent = "Failed to load data";
            console.error(error);
            const content = document.querySelector(".content");
            const banner = document.createElement("div");
            banner.className = "panel";
            banner.innerHTML = `<strong>Could not load dashboard data.</strong><br>
                Run <code>python scripts/generate_reports.py</code> first, and serve this folder with a local
                HTTP server (e.g. <code>python -m http.server</code>) rather than opening index.html directly.`;
            content.prepend(banner);
        });
}

document.addEventListener("DOMContentLoaded", init);
