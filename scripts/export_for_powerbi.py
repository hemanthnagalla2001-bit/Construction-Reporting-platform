"""Exports a Power BI-ready star schema (dimension + fact tables, plus a
calendar table) to powerbi/exports/.
"""

import pandas as pd

from utils import POWERBI_DIR, ensure_dir, processed_path

TODAY = pd.Timestamp("2026-06-16")


def export_dim_projects(out_dir):
    projects = pd.read_csv(processed_path("projects"))
    projects.to_csv(f"{out_dir}/dim_projects.csv", index=False)
    return projects


def export_fact_tables(out_dir):
    fact_tables = [
        "project_costs", "inspections", "documents", "resource_utilization",
        "change_orders", "safety_observations",
    ]
    for name in fact_tables:
        df = pd.read_csv(processed_path(name))
        df.to_csv(f"{out_dir}/fact_{name}.csv", index=False)


def export_kpi_table(out_dir):
    kpi_by_project = pd.read_csv(processed_path("kpi_by_project"))
    kpi_by_project.to_csv(f"{out_dir}/fact_kpi_by_project.csv", index=False)


def build_date_dimension(projects):
    date_columns = [pd.to_datetime(projects["start_date"]), pd.to_datetime(projects["planned_end_date"])]
    min_date = min(col.min() for col in date_columns)
    max_date = max(TODAY, max(col.max() for col in date_columns))

    calendar = pd.DataFrame({"date": pd.date_range(min_date, max_date, freq="D")})
    calendar["year"] = calendar["date"].dt.year
    calendar["month"] = calendar["date"].dt.month
    calendar["month_name"] = calendar["date"].dt.strftime("%B")
    calendar["quarter"] = calendar["date"].dt.quarter
    calendar["year_month"] = calendar["date"].dt.strftime("%Y-%m")
    calendar["week_of_year"] = calendar["date"].dt.isocalendar().week
    calendar["day_of_week"] = calendar["date"].dt.strftime("%A")
    return calendar


def main():
    out_dir = ensure_dir(f"{POWERBI_DIR}/exports")

    projects = export_dim_projects(out_dir)
    export_fact_tables(out_dir)
    export_kpi_table(out_dir)

    calendar = build_date_dimension(projects)
    calendar.to_csv(f"{out_dir}/dim_date.csv", index=False)

    print(f"Power BI star-schema export complete -> powerbi/exports/")
    print(f"  dim_projects.csv, dim_date.csv ({len(calendar)} days)")
    print("  fact_project_costs.csv, fact_inspections.csv, fact_documents.csv,")
    print("  fact_resource_utilization.csv, fact_change_orders.csv,")
    print("  fact_safety_observations.csv, fact_kpi_by_project.csv")


if __name__ == "__main__":
    main()
