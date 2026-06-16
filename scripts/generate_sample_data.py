"""Generates realistic, intentionally-imperfect construction datasets.

Writes the raw tables to data/raw/ (with a handful of seeded data-quality
issues so validate_data.py has real problems to catch) and a smaller, clean
curated copy to data/sample/ for documentation and demo purposes.
"""

import random
from datetime import timedelta

import numpy as np
import pandas as pd
from faker import Faker

from utils import DATA_RAW, DATA_SAMPLE, ensure_dir

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
fake = Faker()
Faker.seed(SEED)

NUM_PROJECTS = 20
TODAY = pd.Timestamp("2026-06-16")

PROJECT_TYPES = ["Commercial", "Residential", "Infrastructure", "Industrial"]
PROJECT_STATUSES = ["Active", "Completed", "On Hold", "Delayed"]
COST_CATEGORIES = ["Labor", "Material", "Equipment", "Subcontractor", "Overhead"]
INSPECTION_TYPES = ["Structural", "Electrical", "Plumbing", "Safety", "Fire", "Final"]
INSPECTION_RESULTS = ["Pass", "Fail", "Conditional Pass"]
DOCUMENT_TYPES = ["RFI", "Submittal", "Drawing", "Permit"]
RESOURCE_TYPES = {
    "Labor": ["Carpentry Crew", "Electrical Crew", "Plumbing Crew", "Concrete Crew",
              "Masonry Crew", "General Labor Crew"],
    "Equipment": ["Excavator", "Crane", "Concrete Mixer", "Bulldozer", "Forklift",
                  "Generator", "Scaffolding Set"],
}
CHANGE_ORDER_REASONS = [
    "Scope addition requested by owner",
    "Unforeseen site condition",
    "Design clarification",
    "Material substitution",
    "Schedule acceleration",
    "Code compliance update",
]
SAFETY_TYPES = ["Near Miss", "Hazard", "Violation", "Positive Observation"]
SAFETY_SEVERITIES = ["Low", "Medium", "High", "Critical"]


def generate_projects():
    rows = []
    for i in range(1, NUM_PROJECTS + 1):
        project_id = f"PRJ-{i:04d}"
        start_date = TODAY - timedelta(days=random.randint(120, 720))
        planned_duration = random.randint(180, 540)
        planned_end_date = start_date + timedelta(days=planned_duration)
        status = random.choice(PROJECT_STATUSES)
        actual_end_date = ""
        if status == "Completed":
            actual_end_date = (planned_end_date + timedelta(days=random.randint(-20, 30))).date().isoformat()
        total_budget = round(random.uniform(500_000, 12_000_000), 2)

        rows.append({
            "project_id": project_id,
            "project_name": f"{fake.city()} {random.choice(['Tower', 'Plaza', 'Bridge', 'Complex', 'Facility', 'Center'])}",
            "client_name": fake.company(),
            "project_manager": fake.name(),
            "location": f"{fake.city()}, {fake.state_abbr()}",
            "project_type": random.choice(PROJECT_TYPES),
            "status": status,
            "start_date": start_date.date().isoformat(),
            "planned_end_date": planned_end_date.date().isoformat(),
            "actual_end_date": actual_end_date,
            "total_budget": total_budget,
        })

    df = pd.DataFrame(rows)

    # Seed a couple of invalid dates (planned end before start) for validation testing.
    bad_idx = df.sample(1, random_state=SEED).index
    df.loc[bad_idx, "planned_end_date"] = df.loc[bad_idx, "start_date"]

    return df


def generate_project_costs(projects):
    rows = []
    cost_id = 1
    for _, project in projects.iterrows():
        start = pd.Timestamp(project["start_date"])
        months = pd.date_range(start, TODAY, freq="MS")
        months = months if len(months) > 0 else pd.DatetimeIndex([start])
        monthly_budget_total = project["total_budget"] / max(len(months), 1)

        for month in months:
            for category in COST_CATEGORIES:
                category_share = random.uniform(0.1, 0.35)
                budget_amount = round(monthly_budget_total * category_share, 2)
                variance_factor = random.uniform(0.75, 1.25)
                actual_cost = round(budget_amount * variance_factor, 2)
                committed_cost = round(actual_cost * random.uniform(0.05, 0.2), 2)

                rows.append({
                    "cost_id": f"CST-{cost_id:06d}",
                    "project_id": project["project_id"],
                    "period": month.strftime("%Y-%m"),
                    "cost_category": category,
                    "budget_amount": budget_amount,
                    "actual_cost": actual_cost,
                    "committed_cost": committed_cost,
                    "recorded_date": (month + timedelta(days=random.randint(0, 27))).date().isoformat(),
                })
                cost_id += 1

    df = pd.DataFrame(rows)

    # Seed negative cost values.
    bad_idx = df.sample(n=min(5, len(df)), random_state=SEED).index
    df.loc[bad_idx, "actual_cost"] = -df.loc[bad_idx, "actual_cost"].abs()

    # Seed a few duplicate rows.
    dup_rows = df.sample(n=min(3, len(df)), random_state=SEED + 1)
    df = pd.concat([df, dup_rows], ignore_index=True)

    return df


def generate_inspections(projects):
    rows = []
    inspection_id = 1
    for _, project in projects.iterrows():
        for _ in range(random.randint(8, 18)):
            start = pd.Timestamp(project["start_date"])
            scheduled_date = start + timedelta(days=random.randint(0, 600))
            if scheduled_date > TODAY:
                scheduled_date = TODAY - timedelta(days=random.randint(0, 30))
            is_completed = random.random() > 0.15
            completed_date = ""
            result = ""
            status = "Open"
            if is_completed:
                completed_date = (scheduled_date + timedelta(days=random.randint(0, 5))).date().isoformat()
                result = random.choices(INSPECTION_RESULTS, weights=[0.7, 0.15, 0.15])[0]
                status = "Closed"

            rows.append({
                "inspection_id": f"INS-{inspection_id:05d}",
                "project_id": project["project_id"],
                "inspection_type": random.choice(INSPECTION_TYPES),
                "scheduled_date": scheduled_date.date().isoformat(),
                "completed_date": completed_date,
                "inspector_name": fake.name(),
                "result": result,
                "status": status,
            })
            inspection_id += 1

    df = pd.DataFrame(rows)

    # Seed missing inspection results on a few completed records.
    closed_idx = df[df["status"] == "Closed"].sample(n=4, random_state=SEED).index
    df.loc[closed_idx, "result"] = ""

    return df


def generate_documents(projects):
    rows = []
    document_id = 1
    for _, project in projects.iterrows():
        for _ in range(random.randint(10, 25)):
            doc_type = random.choice(DOCUMENT_TYPES)
            start = pd.Timestamp(project["start_date"])
            submitted_date = start + timedelta(days=random.randint(0, 600))
            if submitted_date > TODAY:
                submitted_date = TODAY - timedelta(days=random.randint(0, 60))
            review_window = random.randint(7, 21)
            due_date = submitted_date + timedelta(days=review_window)

            is_resolved = random.random() > 0.3
            response_date = ""
            approval_status = "Pending"
            status = "Open"
            if is_resolved:
                response_date = (due_date - timedelta(days=random.randint(-5, 5))).date().isoformat()
                approval_status = random.choices(["Approved", "Rejected"], weights=[0.8, 0.2])[0]
                status = approval_status
            elif due_date < TODAY:
                status = "Overdue"

            rows.append({
                "document_id": f"DOC-{document_id:05d}",
                "project_id": project["project_id"],
                "document_type": doc_type,
                "title": f"{doc_type} - {fake.bs().title()}",
                "submitted_date": submitted_date.date().isoformat(),
                "due_date": due_date.date().isoformat(),
                "response_date": response_date,
                "approval_status": approval_status,
                "status": status,
                "responsible_party": fake.name(),
            })
            document_id += 1

    return pd.DataFrame(rows)


def generate_resource_utilization(projects):
    rows = []
    record_id = 1
    for _, project in projects.iterrows():
        for resource_type, resource_names in RESOURCE_TYPES.items():
            for resource_name in random.sample(resource_names, k=min(3, len(resource_names))):
                for _ in range(random.randint(3, 6)):
                    start = pd.Timestamp(project["start_date"])
                    record_date = start + timedelta(days=random.randint(0, 600))
                    if record_date > TODAY:
                        record_date = TODAY - timedelta(days=random.randint(0, 30))
                    planned_hours = round(random.uniform(40, 200), 1)
                    utilization_factor = random.uniform(0.55, 1.05)
                    actual_hours = round(planned_hours * utilization_factor, 1)
                    cost_per_hour = round(
                        random.uniform(35, 85) if resource_type == "Labor" else random.uniform(60, 250), 2
                    )

                    rows.append({
                        "record_id": f"RES-{record_id:05d}",
                        "project_id": project["project_id"],
                        "resource_type": resource_type,
                        "resource_name": resource_name,
                        "record_date": record_date.date().isoformat(),
                        "planned_hours": planned_hours,
                        "actual_hours": actual_hours,
                        "cost_per_hour": cost_per_hour,
                    })
                    record_id += 1

    return pd.DataFrame(rows)


def generate_change_orders(projects):
    rows = []
    co_id = 1
    for _, project in projects.iterrows():
        for _ in range(random.randint(1, 5)):
            start = pd.Timestamp(project["start_date"])
            submitted_date = start + timedelta(days=random.randint(10, 550))
            if submitted_date > TODAY:
                submitted_date = TODAY - timedelta(days=random.randint(0, 45))
            status = random.choices(["Approved", "Pending", "Rejected"], weights=[0.6, 0.25, 0.15])[0]
            approved_date = ""
            if status == "Approved":
                approved_date = (submitted_date + timedelta(days=random.randint(3, 25))).date().isoformat()

            rows.append({
                "change_order_id": f"CO-{co_id:04d}",
                "project_id": project["project_id"],
                "description": random.choice(CHANGE_ORDER_REASONS),
                "submitted_date": submitted_date.date().isoformat(),
                "approved_date": approved_date,
                "status": status,
                "cost_impact": round(random.uniform(-25_000, 250_000), 2),
                "schedule_impact_days": random.randint(-5, 30),
            })
            co_id += 1

    return pd.DataFrame(rows)


def generate_safety_observations(projects):
    rows = []
    obs_id = 1
    for _, project in projects.iterrows():
        for _ in range(random.randint(4, 14)):
            start = pd.Timestamp(project["start_date"])
            observation_date = start + timedelta(days=random.randint(0, 600))
            if observation_date > TODAY:
                observation_date = TODAY - timedelta(days=random.randint(0, 30))
            obs_type = random.choice(SAFETY_TYPES)
            severity = random.choices(SAFETY_SEVERITIES, weights=[0.45, 0.3, 0.18, 0.07])[0]
            status = random.choices(["Open", "Closed"], weights=[0.25, 0.75])[0]

            rows.append({
                "observation_id": f"SAF-{obs_id:05d}",
                "project_id": project["project_id"],
                "observation_date": observation_date.date().isoformat(),
                "observation_type": obs_type,
                "severity": severity,
                "location": fake.street_name(),
                "reported_by": fake.name(),
                "corrective_action": "" if obs_type == "Positive Observation" else fake.sentence(nb_words=8),
                "status": status,
            })
            obs_id += 1

    return pd.DataFrame(rows)


def inject_missing_project_ids(df, n=2):
    idx = df.sample(n=min(n, len(df)), random_state=SEED).index
    df.loc[idx, "project_id"] = ""
    return df


def main():
    ensure_dir(DATA_RAW)
    ensure_dir(DATA_SAMPLE)

    projects = generate_projects()
    project_costs = generate_project_costs(projects)
    inspections = generate_inspections(projects)
    documents = generate_documents(projects)
    resource_utilization = generate_resource_utilization(projects)
    change_orders = generate_change_orders(projects)
    safety_observations = generate_safety_observations(projects)

    # Seed a few missing project IDs across tables to exercise validation.
    project_costs = inject_missing_project_ids(project_costs, n=2)
    documents = inject_missing_project_ids(documents, n=2)

    tables = {
        "projects": projects,
        "project_costs": project_costs,
        "inspections": inspections,
        "documents": documents,
        "resource_utilization": resource_utilization,
        "change_orders": change_orders,
        "safety_observations": safety_observations,
    }

    for name, df in tables.items():
        df.to_csv(f"{DATA_RAW}/{name}.csv", index=False)
        print(f"Generated {len(df):>5} rows -> data/raw/{name}.csv")

    # Curated, clean sample subset (first 5 projects) for docs/demo purposes.
    sample_project_ids = set(projects["project_id"].head(5))
    for name, df in tables.items():
        if "project_id" in df.columns:
            sample_df = df[df["project_id"].isin(sample_project_ids)]
        else:
            sample_df = df
        sample_df.to_csv(f"{DATA_SAMPLE}/{name}.csv", index=False)

    print("\nSample data generation complete.")


if __name__ == "__main__":
    main()
