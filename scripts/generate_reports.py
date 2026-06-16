"""Builds the automated reporting outputs: five CSV reports plus a
multi-sheet, formatted, charted Excel executive summary workbook.

Also writes a consolidated JSON snapshot consumed by the JavaScript dashboard.
"""

import json

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from utils import DASHBOARD_DATA_DIR, EXCEL_DIR, REPORTS_DIR, ensure_dir, processed_path, report_path

TODAY = pd.Timestamp("2026-06-16")

HEADER_FILL = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True)
TITLE_FONT = Font(size=14, bold=True, color="1F4E78")


def load_tables():
    names = [
        "projects", "project_costs", "inspections", "documents",
        "resource_utilization", "change_orders", "safety_observations",
        "kpi_by_project", "kpi_summary",
    ]
    return {name: pd.read_csv(processed_path(name)) for name in names}


def build_weekly_project_summary(tables):
    kpis = tables["kpi_by_project"].copy()
    kpis["report_week"] = TODAY.date().isoformat()
    columns = [
        "report_week", "project_id", "project_name", "status", "percent_complete",
        "total_budget", "actual_cost", "cost_variance_pct", "open_inspection_count",
        "overdue_rfi_count", "overdue_submittal_count", "safety_observation_count",
        "project_health_score",
    ]
    return kpis[columns]


def build_monthly_cost_report(tables):
    costs = tables["project_costs"]
    projects = tables["projects"][["project_id", "project_name"]]
    grouped = costs.groupby(["project_id", "period"], as_index=False).agg(
        budget_amount=("budget_amount", "sum"),
        actual_cost=("actual_cost", "sum"),
        committed_cost=("committed_cost", "sum"),
    )
    grouped["cost_variance"] = grouped["budget_amount"] - grouped["actual_cost"]
    grouped["cost_variance_pct"] = (grouped["cost_variance"] / grouped["budget_amount"] * 100).round(2)
    merged = grouped.merge(projects, on="project_id", how="left")
    return merged[["project_id", "project_name", "period", "budget_amount", "actual_cost",
                    "committed_cost", "cost_variance", "cost_variance_pct"]].sort_values(
        ["project_id", "period"])


def build_inspection_status_report(tables):
    inspections = tables["inspections"]
    projects = tables["projects"][["project_id", "project_name"]]

    def summarize(group):
        with_result = group[group["result"].notna() & (group["result"] != "")]
        return pd.Series({
            "total_inspections": len(group),
            "passed": (with_result["result"] == "Pass").sum(),
            "failed": (with_result["result"] == "Fail").sum(),
            "conditional_pass": (with_result["result"] == "Conditional Pass").sum(),
            "open_count": (group["status"] == "Open").sum(),
            "pass_rate": round((with_result["result"] == "Pass").sum() / len(with_result) * 100, 1)
                          if len(with_result) else 0.0,
        })

    grouped = inspections.groupby(["project_id", "inspection_type"]).apply(summarize, include_groups=False).reset_index()
    merged = grouped.merge(projects, on="project_id", how="left")
    return merged[["project_id", "project_name", "inspection_type", "total_inspections", "passed",
                    "failed", "conditional_pass", "open_count", "pass_rate"]]


def build_document_control_report(tables):
    documents = tables["documents"]
    projects = tables["projects"][["project_id", "project_name"]]

    def summarize(group):
        decided = group[group["approval_status"].isin(["Approved", "Rejected"])]
        approved = (decided["approval_status"] == "Approved").sum()
        return pd.Series({
            "total_documents": len(group),
            "approved": approved,
            "rejected": (decided["approval_status"] == "Rejected").sum(),
            "pending": (group["approval_status"] == "Pending").sum(),
            "overdue": group["is_overdue"].astype(bool).sum(),
            "approval_rate": round(approved / len(decided) * 100, 1) if len(decided) else 0.0,
        })

    grouped = documents.groupby(["project_id", "document_type"]).apply(summarize, include_groups=False).reset_index()
    merged = grouped.merge(projects, on="project_id", how="left")
    return merged[["project_id", "project_name", "document_type", "total_documents", "approved",
                    "rejected", "pending", "overdue", "approval_rate"]]


def build_resource_utilization_report(tables):
    resources = tables["resource_utilization"]
    projects = tables["projects"][["project_id", "project_name"]]
    resources = resources.copy()
    resources["actual_cost"] = resources["actual_hours"] * resources["cost_per_hour"]

    grouped = resources.groupby(["project_id", "resource_type", "resource_name"], as_index=False).agg(
        planned_hours=("planned_hours", "sum"),
        actual_hours=("actual_hours", "sum"),
        actual_cost=("actual_cost", "sum"),
    )
    grouped["utilization_rate"] = (grouped["actual_hours"] / grouped["planned_hours"] * 100).round(1)
    merged = grouped.merge(projects, on="project_id", how="left")
    return merged[["project_id", "project_name", "resource_type", "resource_name", "planned_hours",
                    "actual_hours", "utilization_rate", "actual_cost"]]


def style_header_row(ws, row_idx, num_cols):
    for col_idx in range(1, num_cols + 1):
        cell = ws.cell(row=row_idx, column=col_idx)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center")


def autosize_columns(ws, df, start_col=1):
    for i, col in enumerate(df.columns):
        width = max(12, min(40, df[col].astype(str).str.len().max() if len(df) else 10, len(str(col)) + 2))
        ws.column_dimensions[get_column_letter(start_col + i)].width = width


def write_dataframe(ws, df, start_row=1, title=None):
    row = start_row
    if title:
        ws.cell(row=row, column=1, value=title).font = TITLE_FONT
        row += 2

    header_row = row
    for col_idx, col_name in enumerate(df.columns, start=1):
        ws.cell(row=header_row, column=col_idx, value=col_name)
    style_header_row(ws, header_row, len(df.columns))

    for r_idx, record in enumerate(df.itertuples(index=False), start=header_row + 1):
        for c_idx, value in enumerate(record, start=1):
            ws.cell(row=r_idx, column=c_idx, value=value)

    data_end_row = header_row + len(df)
    autosize_columns(ws, df)
    ws.auto_filter.ref = f"A{header_row}:{get_column_letter(len(df.columns))}{data_end_row}"
    return header_row, data_end_row


def add_total_row(ws, df, header_row, data_end_row, sum_columns):
    total_row = data_end_row + 1
    ws.cell(row=total_row, column=1, value="TOTAL").font = Font(bold=True)
    for col_name in sum_columns:
        col_idx = df.columns.get_loc(col_name) + 1
        col_letter = get_column_letter(col_idx)
        cell = ws.cell(row=total_row, column=col_idx)
        cell.value = f"=SUM({col_letter}{header_row + 1}:{col_letter}{data_end_row})"
        cell.font = Font(bold=True)
    return total_row


def add_bar_chart(ws, anchor, title, data_min_col, data_max_col, min_row, max_row, cats_col):
    chart = BarChart()
    chart.title = title
    chart.style = 10
    chart.y_axis.title = "Value"
    data = Reference(ws, min_col=data_min_col, max_col=data_max_col, min_row=min_row, max_row=max_row)
    cats = Reference(ws, min_col=cats_col, max_col=cats_col, min_row=min_row + 1, max_row=max_row)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.width = 18
    chart.height = 9
    ws.add_chart(chart, anchor)


def add_pie_chart(ws, anchor, title, data_col, min_row, max_row, cats_col):
    chart = PieChart()
    chart.title = title
    data = Reference(ws, min_col=data_col, max_col=data_col, min_row=min_row, max_row=max_row)
    cats = Reference(ws, min_col=cats_col, max_col=cats_col, min_row=min_row + 1, max_row=max_row)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.width = 12
    chart.height = 9
    ws.add_chart(chart, anchor)


def build_executive_summary_sheet(wb, kpi_summary, kpi_by_project):
    ws = wb.active
    ws.title = "Executive Summary"
    ws.cell(row=1, column=1, value="Construction Portfolio Executive Summary").font = TITLE_FONT
    ws.cell(row=2, column=1, value=f"As of {TODAY.date().isoformat()}")

    summary_row = kpi_summary.iloc[0]
    labels = [
        ("Total Budget", summary_row["total_budget"]),
        ("Actual Cost", summary_row["actual_cost"]),
        ("Committed Cost", summary_row["committed_cost"]),
        ("Cost Variance", summary_row["cost_variance"]),
        ("Cost Variance %", summary_row["cost_variance_pct"]),
        ("Forecast at Completion", summary_row["forecast_at_completion"]),
        ("Inspection Pass Rate %", summary_row["inspection_pass_rate"]),
        ("Open Inspections", summary_row["open_inspection_count"]),
        ("Overdue RFIs", summary_row["overdue_rfi_count"]),
        ("Overdue Submittals", summary_row["overdue_submittal_count"]),
        ("Document Approval Rate %", summary_row["document_approval_rate"]),
        ("Change Order Value", summary_row["change_order_value"]),
        ("Manpower Utilization %", summary_row["manpower_utilization_rate"]),
        ("Equipment Utilization %", summary_row["equipment_utilization_rate"]),
        ("Safety Observations", summary_row["safety_observation_count"]),
        ("Average Project Health Score", summary_row["average_project_health_score"]),
        ("Active Projects", summary_row["active_project_count"]),
        ("Total Projects", summary_row["total_project_count"]),
    ]
    row = 4
    ws.cell(row=row, column=1, value="KPI").font = Font(bold=True)
    ws.cell(row=row, column=2, value="Value").font = Font(bold=True)
    style_header_row(ws, row, 2)
    for label, value in labels:
        row += 1
        ws.cell(row=row, column=1, value=label)
        ws.cell(row=row, column=2, value=value)
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 18

    # Project health score table + bar chart by project.
    health_table = kpi_by_project[["project_name", "project_health_score"]].sort_values(
        "project_health_score", ascending=False)
    header_row, data_end_row = write_dataframe(ws, health_table, start_row=row + 3,
                                                 title="Project Health Scores")
    add_bar_chart(ws, f"E{header_row}", "Project Health Score by Project",
                  data_min_col=2, data_max_col=2, min_row=header_row, max_row=data_end_row, cats_col=1)

    # Status distribution pie chart.
    status_counts = kpi_by_project["status"].value_counts().reset_index()
    status_counts.columns = ["status", "project_count"]
    pie_header_row, pie_end_row = write_dataframe(ws, status_counts, start_row=data_end_row + 22,
                                                    title="Project Status Distribution")
    add_pie_chart(ws, f"E{pie_header_row}", "Projects by Status",
                  data_col=2, min_row=pie_header_row, max_row=pie_end_row, cats_col=1)


def build_cost_report_sheet(wb, kpi_by_project):
    ws = wb.create_sheet("Cost Report")
    cost_table = kpi_by_project[["project_id", "project_name", "total_budget", "actual_cost",
                                  "committed_cost", "cost_variance", "cost_variance_pct",
                                  "forecast_at_completion"]]
    header_row, data_end_row = write_dataframe(ws, cost_table, title="Cost Performance by Project")
    add_total_row(ws, cost_table, header_row, data_end_row,
                  ["total_budget", "actual_cost", "committed_cost", "cost_variance"])
    add_bar_chart(ws, f"K{header_row}", "Budget vs Actual Cost",
                  data_min_col=3, data_max_col=4, min_row=header_row, max_row=data_end_row, cats_col=2)


def build_inspection_sheet(wb, inspection_report):
    ws = wb.create_sheet("Inspection Status")
    by_project = inspection_report.groupby(["project_id", "project_name"], as_index=False).agg(
        total_inspections=("total_inspections", "sum"),
        passed=("passed", "sum"),
        failed=("failed", "sum"),
        open_count=("open_count", "sum"),
    )
    by_project["pass_rate"] = (by_project["passed"] / by_project["total_inspections"] * 100).round(1)
    header_row, data_end_row = write_dataframe(ws, by_project, title="Inspection Status by Project")
    add_bar_chart(ws, f"I{header_row}", "Inspection Pass Rate by Project",
                  data_min_col=6, data_max_col=6, min_row=header_row, max_row=data_end_row, cats_col=2)


def build_document_control_sheet(wb, document_report):
    ws = wb.create_sheet("Document Control")
    by_project = document_report.groupby(["project_id", "project_name"], as_index=False).agg(
        total_documents=("total_documents", "sum"),
        approved=("approved", "sum"),
        pending=("pending", "sum"),
        overdue=("overdue", "sum"),
    )
    header_row, data_end_row = write_dataframe(ws, by_project, title="Document Control by Project")
    add_bar_chart(ws, f"H{header_row}", "Overdue Documents by Project",
                  data_min_col=5, data_max_col=5, min_row=header_row, max_row=data_end_row, cats_col=2)


def build_resource_utilization_sheet(wb, resource_report):
    ws = wb.create_sheet("Resource Utilization")
    by_type = resource_report.groupby(["project_id", "project_name", "resource_type"], as_index=False).agg(
        planned_hours=("planned_hours", "sum"),
        actual_hours=("actual_hours", "sum"),
    )
    by_type["utilization_rate"] = (by_type["actual_hours"] / by_type["planned_hours"] * 100).round(1)
    header_row, data_end_row = write_dataframe(ws, by_type, title="Resource Utilization by Project")
    add_bar_chart(ws, f"H{header_row}", "Utilization Rate by Project/Resource Type",
                  data_min_col=6, data_max_col=6, min_row=header_row, max_row=data_end_row, cats_col=2)


def build_change_orders_sheet(wb, tables):
    ws = wb.create_sheet("Change Orders")
    change_orders = tables["change_orders"].merge(
        tables["projects"][["project_id", "project_name"]], on="project_id", how="left")
    columns = ["change_order_id", "project_id", "project_name", "description", "status",
               "cost_impact", "schedule_impact_days"]
    header_row, data_end_row = write_dataframe(ws, change_orders[columns], title="Change Order Log")
    add_total_row(ws, change_orders[columns], header_row, data_end_row, ["cost_impact"])

    by_project = change_orders.groupby(["project_id", "project_name"], as_index=False)["cost_impact"].sum()
    co_header_row, co_end_row = write_dataframe(ws, by_project, start_row=data_end_row + 4,
                                                  title="Change Order Value by Project")
    add_bar_chart(ws, f"H{co_header_row}", "Change Order Value by Project",
                  data_min_col=3, data_max_col=3, min_row=co_header_row, max_row=co_end_row, cats_col=2)


def build_excel_workbook(tables, inspection_report, document_report, resource_report):
    wb = Workbook()
    build_executive_summary_sheet(wb, tables["kpi_summary"], tables["kpi_by_project"])
    build_cost_report_sheet(wb, tables["kpi_by_project"])
    build_inspection_sheet(wb, inspection_report)
    build_document_control_sheet(wb, document_report)
    build_resource_utilization_sheet(wb, resource_report)
    build_change_orders_sheet(wb, tables)
    return wb


def records(df):
    """DataFrame -> list of dicts with NaN/NaT replaced by None (valid JSON null)."""
    return df.astype(object).where(pd.notnull(df), None).to_dict(orient="records")


def build_dashboard_json(tables, weekly_summary, monthly_cost, inspection_report, document_report,
                          resource_report):
    payload = {
        "generated_at": TODAY.date().isoformat(),
        "kpi_summary": records(tables["kpi_summary"])[0],
        "projects": records(tables["kpi_by_project"]),
        "weekly_summary": records(weekly_summary),
        "monthly_cost": records(monthly_cost),
        "inspection_status": records(inspection_report),
        "document_control": records(document_report),
        "resource_utilization": records(resource_report),
        "change_orders": records(tables["change_orders"]),
        "safety_observations": records(tables["safety_observations"]),
    }
    return payload


def main():
    ensure_dir(REPORTS_DIR)
    ensure_dir(EXCEL_DIR)
    ensure_dir(DASHBOARD_DATA_DIR)

    tables = load_tables()

    weekly_summary = build_weekly_project_summary(tables)
    monthly_cost = build_monthly_cost_report(tables)
    inspection_report = build_inspection_status_report(tables)
    document_report = build_document_control_report(tables)
    resource_report = build_resource_utilization_report(tables)

    weekly_summary.to_csv(report_path("weekly_project_summary.csv"), index=False)
    monthly_cost.to_csv(report_path("monthly_cost_report.csv"), index=False)
    inspection_report.to_csv(report_path("inspection_status_report.csv"), index=False)
    document_report.to_csv(report_path("document_control_report.csv"), index=False)
    resource_report.to_csv(report_path("resource_utilization_report.csv"), index=False)

    workbook = build_excel_workbook(tables, inspection_report, document_report, resource_report)
    excel_path = f"{EXCEL_DIR}/executive_kpi_summary.xlsx"
    workbook.save(excel_path)
    workbook.save(report_path("executive_kpi_summary.xlsx"))

    dashboard_payload = build_dashboard_json(tables, weekly_summary, monthly_cost, inspection_report,
                                              document_report, resource_report)
    with open(f"{DASHBOARD_DATA_DIR}/dashboard_data.json", "w", encoding="utf-8") as f:
        json.dump(dashboard_payload, f, indent=2, default=str)

    print("Generated reports:")
    print("  reports/weekly_project_summary.csv")
    print("  reports/monthly_cost_report.csv")
    print("  reports/inspection_status_report.csv")
    print("  reports/document_control_report.csv")
    print("  reports/resource_utilization_report.csv")
    print("  excel/executive_kpi_summary.xlsx")
    print("  dashboard/data/dashboard_data.json")


if __name__ == "__main__":
    main()
