"""Cleans and transforms the raw construction datasets into analysis-ready
tables written to data/processed/.
"""

import pandas as pd

from utils import RAW_TABLES, DATA_PROCESSED, ensure_dir, raw_path, processed_path

TODAY = pd.Timestamp("2026-06-16")
DEFAULT_PROJECT_DURATION_DAYS = 180


def load_raw_tables():
    return {name: pd.read_csv(raw_path(name)) for name in RAW_TABLES}


def drop_duplicates(df):
    return df.drop_duplicates().reset_index(drop=True)


def drop_missing_project_ids(df):
    if "project_id" not in df.columns:
        return df
    mask = df["project_id"].notna() & (df["project_id"].astype(str).str.strip() != "")
    return df[mask].reset_index(drop=True)


def strip_text_columns(df):
    text_columns = df.select_dtypes(include="object").columns
    for col in text_columns:
        df[col] = df[col].astype(str).str.strip().replace({"nan": ""})
    return df


def clean_projects(df):
    df = drop_duplicates(df)
    df = strip_text_columns(df)
    df["start_date"] = pd.to_datetime(df["start_date"])
    df["planned_end_date"] = pd.to_datetime(df["planned_end_date"])

    invalid_range = df["planned_end_date"] <= df["start_date"]
    df.loc[invalid_range, "planned_end_date"] = (
        df.loc[invalid_range, "start_date"] + pd.Timedelta(days=DEFAULT_PROJECT_DURATION_DAYS)
    )

    df["actual_end_date"] = pd.to_datetime(df["actual_end_date"], errors="coerce")
    df["total_budget"] = df["total_budget"].abs()
    df["planned_duration_days"] = (df["planned_end_date"] - df["start_date"]).dt.days
    return df


def clean_project_costs(df, valid_project_ids):
    df = drop_duplicates(df)
    df = drop_missing_project_ids(df)
    df = df[df["project_id"].isin(valid_project_ids)].reset_index(drop=True)
    df = strip_text_columns(df)

    for col in ["budget_amount", "actual_cost", "committed_cost"]:
        df[col] = df[col].abs()

    df["recorded_date"] = pd.to_datetime(df["recorded_date"])
    df["cost_variance"] = df["budget_amount"] - df["actual_cost"]
    return df


def clean_inspections(df, valid_project_ids):
    df = drop_duplicates(df)
    df = drop_missing_project_ids(df)
    df = df[df["project_id"].isin(valid_project_ids)].reset_index(drop=True)
    df = strip_text_columns(df)

    df["scheduled_date"] = pd.to_datetime(df["scheduled_date"])
    df["completed_date"] = pd.to_datetime(df["completed_date"], errors="coerce")

    invalid_range = df["completed_date"].notna() & (df["completed_date"] < df["scheduled_date"])
    df.loc[invalid_range, "completed_date"] = df.loc[invalid_range, "scheduled_date"]

    df["is_open"] = df["status"] == "Open"
    return df


def clean_documents(df, valid_project_ids):
    df = drop_duplicates(df)
    df = drop_missing_project_ids(df)
    df = df[df["project_id"].isin(valid_project_ids)].reset_index(drop=True)
    df = strip_text_columns(df)

    df["submitted_date"] = pd.to_datetime(df["submitted_date"])
    df["due_date"] = pd.to_datetime(df["due_date"])
    df["response_date"] = pd.to_datetime(df["response_date"], errors="coerce")

    invalid_range = df["due_date"] < df["submitted_date"]
    df.loc[invalid_range, "due_date"] = df.loc[invalid_range, "submitted_date"] + pd.Timedelta(days=14)

    df["is_overdue"] = (df["approval_status"] == "Pending") & (df["due_date"] < TODAY)
    df["days_overdue"] = 0
    df.loc[df["is_overdue"], "days_overdue"] = (TODAY - df.loc[df["is_overdue"], "due_date"]).dt.days
    return df


def clean_resource_utilization(df, valid_project_ids):
    df = drop_duplicates(df)
    df = drop_missing_project_ids(df)
    df = df[df["project_id"].isin(valid_project_ids)].reset_index(drop=True)
    df = strip_text_columns(df)

    df["record_date"] = pd.to_datetime(df["record_date"])
    df["planned_hours"] = df["planned_hours"].abs()
    df["actual_hours"] = df["actual_hours"].abs()
    df["utilization_rate"] = (df["actual_hours"] / df["planned_hours"]).round(4)
    return df


def clean_change_orders(df, valid_project_ids):
    df = drop_duplicates(df)
    df = drop_missing_project_ids(df)
    df = df[df["project_id"].isin(valid_project_ids)].reset_index(drop=True)
    df = strip_text_columns(df)

    df["submitted_date"] = pd.to_datetime(df["submitted_date"])
    df["approved_date"] = pd.to_datetime(df["approved_date"], errors="coerce")
    return df


def clean_safety_observations(df, valid_project_ids):
    df = drop_duplicates(df)
    df = drop_missing_project_ids(df)
    df = df[df["project_id"].isin(valid_project_ids)].reset_index(drop=True)
    df = strip_text_columns(df)

    df["observation_date"] = pd.to_datetime(df["observation_date"])
    return df


def main():
    ensure_dir(DATA_PROCESSED)
    raw = load_raw_tables()

    projects = clean_projects(raw["projects"])
    valid_project_ids = set(projects["project_id"])

    cleaned = {
        "projects": projects,
        "project_costs": clean_project_costs(raw["project_costs"], valid_project_ids),
        "inspections": clean_inspections(raw["inspections"], valid_project_ids),
        "documents": clean_documents(raw["documents"], valid_project_ids),
        "resource_utilization": clean_resource_utilization(raw["resource_utilization"], valid_project_ids),
        "change_orders": clean_change_orders(raw["change_orders"], valid_project_ids),
        "safety_observations": clean_safety_observations(raw["safety_observations"], valid_project_ids),
    }

    for name, df in cleaned.items():
        df.to_csv(processed_path(name), index=False)
        raw_count = len(raw[name])
        print(f"{name:<22} {raw_count:>5} raw -> {len(df):>5} cleaned rows")

    print("\nCleaning and transformation complete.")


if __name__ == "__main__":
    main()
