"""Shared paths and helpers used across the reporting pipeline scripts."""

import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

DATA_DIR = os.path.join(PROJECT_ROOT, "data")
DATA_RAW = os.path.join(DATA_DIR, "raw")
DATA_PROCESSED = os.path.join(DATA_DIR, "processed")
DATA_SAMPLE = os.path.join(DATA_DIR, "sample")

REPORTS_DIR = os.path.join(PROJECT_ROOT, "reports")
EXCEL_DIR = os.path.join(PROJECT_ROOT, "excel")
POWERBI_DIR = os.path.join(PROJECT_ROOT, "powerbi")
DASHBOARD_DATA_DIR = os.path.join(PROJECT_ROOT, "dashboard", "data")

RAW_TABLES = [
    "projects",
    "project_costs",
    "inspections",
    "documents",
    "resource_utilization",
    "change_orders",
    "safety_observations",
]


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)
    return path


def raw_path(table_name):
    return os.path.join(DATA_RAW, f"{table_name}.csv")


def processed_path(table_name):
    return os.path.join(DATA_PROCESSED, f"{table_name}.csv")


def report_path(file_name):
    return os.path.join(REPORTS_DIR, file_name)
