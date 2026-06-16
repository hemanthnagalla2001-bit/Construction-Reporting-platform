"""Calculates project and portfolio KPIs from the cleaned datasets and
writes them to data/processed/kpi_by_project.csv and kpi_summary.csv.
"""

import pandas as pd

from utils import DATA_PROCESSED, ensure_dir, processed_path

TODAY = pd.Timestamp("2026-06-16")
MIN_PERCENT_COMPLETE = 0.05  # floor used to avoid forecast blow-up early in a project


def load_processed_tables():
    names = [
        "projects", "project_costs", "inspections", "documents",
        "resource_utilization", "change_orders", "safety_observations",
    ]
    tables = {name: pd.read_csv(processed_path(name)) for name in names}
    tables["projects"]["start_date"] = pd.to_datetime(tables["projects"]["start_date"])
    tables["projects"]["planned_end_date"] = pd.to_datetime(tables["projects"]["planned_end_date"])
    return tables


def percent_complete(project_row):
    if project_row["status"] == "Completed":
        return 1.0
    elapsed_days = (TODAY - project_row["start_date"]).days
    total_days = max(project_row["planned_duration_days"], 1)
    return min(1.0, max(MIN_PERCENT_COMPLETE, elapsed_days / total_days))


def calculate_cost_kpis(project_id, project_row, costs):
    project_costs = costs[costs["project_id"] == project_id]
    budget = project_row["total_budget"]
    actual_cost = project_costs["actual_cost"].sum()
    committed_cost = project_costs["committed_cost"].sum()
    cost_variance = budget - actual_cost
    cost_variance_pct = (cost_variance / budget * 100) if budget else 0.0

    pct_complete = percent_complete(project_row)
    forecast_at_completion = actual_cost / pct_complete if pct_complete else budget

    return {
        "total_budget": round(budget, 2),
        "actual_cost": round(actual_cost, 2),
        "committed_cost": round(committed_cost, 2),
        "cost_variance": round(cost_variance, 2),
        "cost_variance_pct": round(cost_variance_pct, 2),
        "percent_complete": round(pct_complete * 100, 1),
        "forecast_at_completion": round(forecast_at_completion, 2),
    }


def calculate_inspection_kpis(project_id, inspections):
    project_inspections = inspections[inspections["project_id"] == project_id]
    with_result = project_inspections[project_inspections["result"].notna() & (project_inspections["result"] != "")]
    passed = (with_result["result"] == "Pass").sum()
    pass_rate = (passed / len(with_result) * 100) if len(with_result) else 0.0
    open_count = (project_inspections["status"] == "Open").sum()

    return {
        "inspection_pass_rate": round(pass_rate, 1),
        "open_inspection_count": int(open_count),
    }


def calculate_document_kpis(project_id, documents):
    project_docs = documents[documents["project_id"] == project_id]
    project_docs = project_docs.copy()
    project_docs["is_overdue"] = project_docs["is_overdue"].astype(bool)

    overdue_rfi = ((project_docs["document_type"] == "RFI") & project_docs["is_overdue"]).sum()
    overdue_submittal = ((project_docs["document_type"] == "Submittal") & project_docs["is_overdue"]).sum()

    decided = project_docs[project_docs["approval_status"].isin(["Approved", "Rejected"])]
    approved = (decided["approval_status"] == "Approved").sum()
    approval_rate = (approved / len(decided) * 100) if len(decided) else 0.0

    return {
        "overdue_rfi_count": int(overdue_rfi),
        "overdue_submittal_count": int(overdue_submittal),
        "document_approval_rate": round(approval_rate, 1),
    }


def calculate_resource_kpis(project_id, resources):
    project_resources = resources[resources["project_id"] == project_id]
    labor = project_resources[project_resources["resource_type"] == "Labor"]
    equipment = project_resources[project_resources["resource_type"] == "Equipment"]

    manpower_rate = labor["utilization_rate"].mean() * 100 if len(labor) else 0.0
    equipment_rate = equipment["utilization_rate"].mean() * 100 if len(equipment) else 0.0

    return {
        "manpower_utilization_rate": round(manpower_rate, 1),
        "equipment_utilization_rate": round(equipment_rate, 1),
    }


def calculate_change_order_kpis(project_id, change_orders):
    project_cos = change_orders[change_orders["project_id"] == project_id]
    approved_value = project_cos.loc[project_cos["status"] == "Approved", "cost_impact"].sum()
    return {"change_order_value": round(approved_value, 2)}


def calculate_safety_kpis(project_id, safety_observations):
    project_safety = safety_observations[safety_observations["project_id"] == project_id]
    high_severity = project_safety["severity"].isin(["High", "Critical"]).sum()
    return {
        "safety_observation_count": int(len(project_safety)),
        "high_severity_safety_count": int(high_severity),
    }


def calculate_project_health_score(kpis):
    score = 100.0
    score -= min(40, max(0, -kpis["cost_variance_pct"])) * 0.6
    score -= (100 - kpis["inspection_pass_rate"]) * 0.2
    score -= min(20, (kpis["overdue_rfi_count"] + kpis["overdue_submittal_count"]) * 2)
    score -= min(15, kpis["high_severity_safety_count"] * 3)
    return round(max(0.0, min(100.0, score)), 1)


def calculate_project_kpis(tables):
    projects = tables["projects"]
    rows = []

    for _, project_row in projects.iterrows():
        project_id = project_row["project_id"]
        kpis = {"project_id": project_id, "project_name": project_row["project_name"], "status": project_row["status"]}
        kpis.update(calculate_cost_kpis(project_id, project_row, tables["project_costs"]))
        kpis.update(calculate_inspection_kpis(project_id, tables["inspections"]))
        kpis.update(calculate_document_kpis(project_id, tables["documents"]))
        kpis.update(calculate_resource_kpis(project_id, tables["resource_utilization"]))
        kpis.update(calculate_change_order_kpis(project_id, tables["change_orders"]))
        kpis.update(calculate_safety_kpis(project_id, tables["safety_observations"]))
        kpis["project_health_score"] = calculate_project_health_score(kpis)
        rows.append(kpis)

    return pd.DataFrame(rows)


def calculate_portfolio_summary(kpi_by_project):
    weighted_avg = lambda col: round((kpi_by_project[col] * kpi_by_project["total_budget"]).sum()
                                       / kpi_by_project["total_budget"].sum(), 1)

    total_budget = kpi_by_project["total_budget"].sum()
    actual_cost = kpi_by_project["actual_cost"].sum()
    cost_variance = total_budget - actual_cost

    summary = {
        "total_budget": round(total_budget, 2),
        "actual_cost": round(actual_cost, 2),
        "committed_cost": round(kpi_by_project["committed_cost"].sum(), 2),
        "cost_variance": round(cost_variance, 2),
        "cost_variance_pct": round((cost_variance / total_budget * 100) if total_budget else 0, 2),
        "forecast_at_completion": round(kpi_by_project["forecast_at_completion"].sum(), 2),
        "inspection_pass_rate": weighted_avg("inspection_pass_rate"),
        "open_inspection_count": int(kpi_by_project["open_inspection_count"].sum()),
        "overdue_rfi_count": int(kpi_by_project["overdue_rfi_count"].sum()),
        "overdue_submittal_count": int(kpi_by_project["overdue_submittal_count"].sum()),
        "document_approval_rate": weighted_avg("document_approval_rate"),
        "change_order_value": round(kpi_by_project["change_order_value"].sum(), 2),
        "manpower_utilization_rate": weighted_avg("manpower_utilization_rate"),
        "equipment_utilization_rate": weighted_avg("equipment_utilization_rate"),
        "safety_observation_count": int(kpi_by_project["safety_observation_count"].sum()),
        "average_project_health_score": round(kpi_by_project["project_health_score"].mean(), 1),
        "active_project_count": int((kpi_by_project["status"] == "Active").sum()),
        "total_project_count": int(len(kpi_by_project)),
    }
    return pd.DataFrame([summary])


def main():
    ensure_dir(DATA_PROCESSED)
    tables = load_processed_tables()

    kpi_by_project = calculate_project_kpis(tables)
    kpi_summary = calculate_portfolio_summary(kpi_by_project)

    kpi_by_project.to_csv(processed_path("kpi_by_project"), index=False)
    kpi_summary.to_csv(processed_path("kpi_summary"), index=False)

    print(f"Calculated KPIs for {len(kpi_by_project)} projects.")
    print(f"Portfolio health score: {kpi_summary['average_project_health_score'].iloc[0]}")
    print("Written to data/processed/kpi_by_project.csv and kpi_summary.csv")


if __name__ == "__main__":
    main()
