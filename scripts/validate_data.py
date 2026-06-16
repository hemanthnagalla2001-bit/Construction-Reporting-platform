"""Runs data-quality checks against the raw construction datasets and
writes a consolidated issue report to reports/data_validation_report.csv.
"""

import pandas as pd

from utils import RAW_TABLES, ensure_dir, raw_path, report_path, REPORTS_DIR

OVER_BUDGET_THRESHOLD = 1.2  # flag periods where actual cost exceeds budget by 20%+
TODAY = pd.Timestamp("2026-06-16")

ID_COLUMNS = {
    "projects": "project_id",
    "project_costs": "cost_id",
    "inspections": "inspection_id",
    "documents": "document_id",
    "resource_utilization": "record_id",
    "change_orders": "change_order_id",
    "safety_observations": "observation_id",
}


def load_tables():
    return {name: pd.read_csv(raw_path(name)) for name in RAW_TABLES}


def add_issue(issues, table, issue_type, record_id, project_id, detail):
    issues.append({
        "table": table,
        "issue_type": issue_type,
        "record_id": record_id,
        "project_id": project_id,
        "detail": detail,
    })


def check_missing_project_ids(tables, issues):
    for name, df in tables.items():
        if "project_id" not in df.columns:
            continue
        missing = df[df["project_id"].isna() | (df["project_id"].astype(str).str.strip() == "")]
        id_col = ID_COLUMNS.get(name)
        for _, row in missing.iterrows():
            add_issue(issues, name, "missing_project_id", row.get(id_col, ""), "", "project_id is blank")


def check_duplicate_records(tables, issues):
    for name, df in tables.items():
        id_col = ID_COLUMNS.get(name)
        dupes = df[df.duplicated(keep=False)]
        for _, row in dupes.iterrows():
            add_issue(issues, name, "duplicate_record", row.get(id_col, ""), row.get("project_id", ""),
                       "exact duplicate row")


def check_negative_costs(tables, issues):
    cost_fields = {
        "projects": ["total_budget"],
        "project_costs": ["budget_amount", "actual_cost", "committed_cost"],
    }
    for name, fields in cost_fields.items():
        df = tables[name]
        id_col = ID_COLUMNS.get(name)
        for field in fields:
            negative = df[df[field] < 0]
            for _, row in negative.iterrows():
                add_issue(issues, name, "negative_cost_value", row.get(id_col, ""), row.get("project_id", ""),
                           f"{field} = {row[field]}")


def check_invalid_dates(tables, issues):
    projects = tables["projects"]
    bad_projects = projects[
        pd.to_datetime(projects["planned_end_date"]) <= pd.to_datetime(projects["start_date"])
    ]
    for _, row in bad_projects.iterrows():
        add_issue(issues, "projects", "invalid_date_range", row["project_id"], row["project_id"],
                   "planned_end_date is not after start_date")

    documents = tables["documents"]
    bad_docs = documents[
        pd.to_datetime(documents["due_date"]) < pd.to_datetime(documents["submitted_date"])
    ]
    for _, row in bad_docs.iterrows():
        add_issue(issues, "documents", "invalid_date_range", row["document_id"], row.get("project_id", ""),
                   "due_date precedes submitted_date")

    inspections = tables["inspections"]
    completed = inspections[inspections["completed_date"].notna() & (inspections["completed_date"] != "")]
    bad_inspections = completed[
        pd.to_datetime(completed["completed_date"]) < pd.to_datetime(completed["scheduled_date"])
    ]
    for _, row in bad_inspections.iterrows():
        add_issue(issues, "inspections", "invalid_date_range", row["inspection_id"], row.get("project_id", ""),
                   "completed_date precedes scheduled_date")


def check_actual_cost_exceeds_budget(tables, issues):
    df = tables["project_costs"]
    over_budget = df[df["actual_cost"] > df["budget_amount"] * OVER_BUDGET_THRESHOLD]
    for _, row in over_budget.iterrows():
        add_issue(issues, "project_costs", "actual_cost_exceeds_threshold", row["cost_id"], row.get("project_id", ""),
                   f"actual_cost {row['actual_cost']} exceeds {int(OVER_BUDGET_THRESHOLD * 100)}% of budget "
                   f"{row['budget_amount']}")


def check_overdue_documents(tables, issues):
    df = tables["documents"]
    unresolved = df[df["approval_status"] == "Pending"]
    overdue = unresolved[pd.to_datetime(unresolved["due_date"]) < TODAY]
    for _, row in overdue.iterrows():
        add_issue(issues, "documents", "overdue_document", row["document_id"], row.get("project_id", ""),
                   f"due_date {row['due_date']} has passed with no response")


def check_missing_inspection_results(tables, issues):
    df = tables["inspections"]
    missing = df[(df["status"] == "Closed") & (df["result"].isna() | (df["result"].astype(str).str.strip() == ""))]
    for _, row in missing.iterrows():
        add_issue(issues, "inspections", "missing_inspection_result", row["inspection_id"], row.get("project_id", ""),
                   "inspection is closed but has no recorded result")


def run_validation():
    tables = load_tables()
    issues = []

    check_missing_project_ids(tables, issues)
    check_duplicate_records(tables, issues)
    check_negative_costs(tables, issues)
    check_invalid_dates(tables, issues)
    check_actual_cost_exceeds_budget(tables, issues)
    check_overdue_documents(tables, issues)
    check_missing_inspection_results(tables, issues)

    return pd.DataFrame(issues)


def main():
    ensure_dir(REPORTS_DIR)
    issues_df = run_validation()
    issues_df.to_csv(report_path("data_validation_report.csv"), index=False)

    print(f"Validation complete: {len(issues_df)} issue(s) found.")
    if not issues_df.empty:
        print(issues_df["issue_type"].value_counts().to_string())
    print(f"\nFull report written to reports/data_validation_report.csv")


if __name__ == "__main__":
    main()
