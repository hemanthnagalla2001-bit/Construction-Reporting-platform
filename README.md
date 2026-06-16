# Construction Reporting Platform

A construction project reporting and analytics platform that tracks costs,
documentation status, inspections, resource utilization, KPIs, and produces
automated reports across Python, SQL, Power BI, Excel, and a lightweight
JavaScript dashboard.

## Overview

The platform simulates a portfolio of 20 construction projects and turns raw
operational data (costs, inspections, RFIs/submittals, change orders,
manpower/equipment usage, safety observations) into:

- cleaned, validated datasets
- a portfolio of KPIs (cost performance, schedule risk, quality, safety)
- automated CSV/Excel reports
- a Power BI-ready star schema
- a browser-based dashboard

It's built as an end-to-end pipeline: generate -> clean -> validate ->
calculate KPIs -> report -> visualize.

## Features

- Realistic synthetic data generation with seeded data-quality issues for
  validation testing
- Pandas-based cleansing, transformation, and KPI calculation pipeline
- Automated data validation with a consolidated issue report
- Five CSV reports plus a multi-sheet, charted Excel executive workbook
- SQL schema, sample data, reporting views, and standalone KPI queries
- A Chart.js dashboard covering 7 reporting areas
- Power BI documentation: data model, DAX measures, dashboard layout, and a
  ready-to-import star-schema export

## Tech stack

| Layer | Technology |
|---|---|
| Data generation/cleaning/KPIs | Python, Pandas, Faker |
| Reporting | Pandas, openpyxl (Excel) |
| Database layer | SQL (PostgreSQL-flavored) |
| Dashboard | HTML, CSS, JavaScript, Chart.js |
| BI | Power BI (star schema + DAX) |

## Folder structure

```
construction-reporting-platform/
  data/
    raw/          # generated data, with seeded data-quality issues
    processed/     # cleaned data + calculated KPIs
    sample/        # small curated subset for docs/demos
  scripts/         # the six pipeline scripts (+ shared utils.py)
  dashboard/       # HTML/CSS/JS + Chart.js dashboard
  powerbi/         # data model docs, DAX measures, dashboard guide, exports
  excel/           # executive_kpi_summary.xlsx
  sql/             # schema, sample inserts, views, KPI queries
  reports/         # automated CSV/Excel report outputs
  README.md
  .gitignore
  requirements.txt
```

## Data pipeline

```
generate_sample_data.py   -> data/raw/*.csv          (synthetic, intentionally imperfect)
clean_transform_data.py   -> data/processed/*.csv     (cleaned, typed, derived columns)
validate_data.py          -> reports/data_validation_report.csv  (run against data/raw)
calculate_kpis.py          -> data/processed/kpi_by_project.csv, kpi_summary.csv
generate_reports.py        -> reports/*.csv, excel/executive_kpi_summary.xlsx,
                               dashboard/data/dashboard_data.json
export_for_powerbi.py      -> powerbi/exports/*.csv   (star schema)
```

Each script reads/writes only relative paths (via `scripts/utils.py`), so the
pipeline runs unmodified on any machine.

## Setup instructions

```bash
cd construction-reporting-platform
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
```

## How to run the Python scripts

Run from the `scripts/` directory, in order:

```bash
cd scripts
python generate_sample_data.py
python clean_transform_data.py
python validate_data.py
python calculate_kpis.py
python generate_reports.py
python export_for_powerbi.py
```

- `generate_sample_data.py` writes raw CSVs to `data/raw/` and a curated
  sample to `data/sample/`.
- `validate_data.py` checks the raw data and writes
  `reports/data_validation_report.csv` (intentionally finds issues - that's
  the point: it's validating the *raw* data before cleaning).
- `clean_transform_data.py` produces analysis-ready tables in
  `data/processed/`.
- `calculate_kpis.py` adds `kpi_by_project.csv` and `kpi_summary.csv` to
  `data/processed/`.
- `generate_reports.py` builds the CSV reports, the Excel workbook, and the
  JSON file the dashboard reads.
- `export_for_powerbi.py` builds the star-schema CSVs in `powerbi/exports/`.

## How to run the dashboard

The dashboard reads `dashboard/data/dashboard_data.json` via `fetch()`,
which requires serving the folder over HTTP (opening `index.html` directly
will fail due to browser file:// restrictions):

```bash
cd dashboard
python -m http.server 8000
```

Then open `http://localhost:8000` in a browser. Use the sidebar to switch
between Executive Summary, Cost Performance, Inspection Status, Document
Control, Resource Utilization, Change Orders, and Safety Metrics. Each
section deep-links via URL hash (e.g. `#cost`).

## SQL setup instructions

The scripts in `sql/` target PostgreSQL syntax (a couple of casts in
`kpi_queries.sql` are Postgres-specific; everything else is portable to
MySQL/SQLite with minor adjustments).

```bash
psql -d your_database -f sql/create_tables.sql
psql -d your_database -f sql/insert_sample_data.sql
psql -d your_database -f sql/reporting_views.sql
psql -d your_database -f sql/kpi_queries.sql
```

- `create_tables.sql` - schema with primary keys, foreign keys, and check
  constraints (no negative costs, valid date ranges).
- `insert_sample_data.sql` - a small, valid set of representative rows
  across all seven tables (for exercising the schema directly).
- `reporting_views.sql` - views matching the CSV reports (cost summary,
  monthly cost, inspection status, document control, resource utilization,
  change orders, executive KPI summary).
- `kpi_queries.sql` - one standalone query per KPI in the list below.

## Excel report

`excel/executive_kpi_summary.xlsx` (also copied to `reports/`) has six
sheets, each with a styled header row, autosized columns, an autofilter,
`SUM()` formulas on totals rows, and at least one chart:

| Sheet | Contents |
|---|---|
| Executive Summary | Portfolio KPIs, project health score table + bar chart, status pie chart |
| Cost Report | Budget/actual/committed/variance by project + bar chart |
| Inspection Status | Pass/fail/open counts by project + pass-rate chart |
| Document Control | Approved/pending/overdue counts by project + chart |
| Resource Utilization | Planned vs actual hours by project/resource type + chart |
| Change Orders | Change order log + value-by-project chart |

## Power BI integration

See `powerbi/data-model.md` for the star schema and relationships,
`powerbi/measure-definitions.md` for ready-to-paste DAX measures, and
`powerbi/powerbi-dashboard-guide.md` for a page-by-page layout
recommendation. Import the CSVs from `powerbi/exports/` to get started.

## KPI definitions

| KPI | Definition |
|---|---|
| Total budget | Sum of `projects.total_budget` |
| Actual cost | Sum of `project_costs.actual_cost` |
| Cost variance | Total budget - actual cost |
| Cost variance % | Cost variance / total budget |
| Committed cost | Sum of `project_costs.committed_cost` (POs/contracts not yet spent) |
| Forecast at completion | Actual cost / time-based percent complete (floored at 5%) |
| Inspection pass rate | Passed inspections / inspections with a recorded result |
| Open inspection count | Inspections with `status = Open` |
| Overdue RFI count | RFIs pending past their due date |
| Overdue submittal count | Submittals pending past their due date |
| Document approval rate | Approved documents / (approved + rejected) |
| Change order value | Sum of `cost_impact` for approved change orders |
| Manpower utilization rate | Mean(actual hours / planned hours) for labor resources |
| Equipment utilization rate | Mean(actual hours / planned hours) for equipment resources |
| Safety observation count | Count of safety observations |
| Project health score | 100 minus weighted penalties for cost overrun, inspection failures, overdue documents, and high/critical safety observations (see `scripts/calculate_kpis.py::calculate_project_health_score`) |

## Reporting workflow

1. Generate or refresh the underlying data (`generate_sample_data.py`, or
   replace with a real data export in the same schema).
2. Clean and validate (`clean_transform_data.py`, `validate_data.py`) -
   review `reports/data_validation_report.csv` for anything that needs
   attention before reporting on it.
3. Calculate KPIs (`calculate_kpis.py`).
4. Generate the reporting outputs (`generate_reports.py`) - this is what
   feeds the weekly/monthly CSV reports, the Excel workbook, and the
   dashboard JSON in one pass.
5. Export to Power BI (`export_for_powerbi.py`) if you need the BI layer.
6. Distribute: `reports/*.csv` for ad hoc analysis, `excel/*.xlsx` for
   stakeholders who want Excel, the dashboard for a live view, Power BI for
   deeper self-service exploration.

## Screenshots

_Add dashboard and Excel report screenshots here._

- `docs/screenshots/dashboard-executive-summary.png`
- `docs/screenshots/dashboard-cost-performance.png`
- `docs/screenshots/excel-executive-summary.png`

## Future improvements

- Replace the synthetic data generator with a real ingestion connector
  (e.g. Procore, Autodesk Construction Cloud, or a project ERP export).
- Add a scheduling layer (cron/Task Scheduler/Airflow) to run the pipeline
  and refresh the dashboard/Power BI dataset automatically.
- Add authentication and a small API layer in front of the dashboard JSON
  instead of a static file, for live multi-user access.
- Add trend/forecast modeling (e.g. EVM-based S-curves) instead of the
  simplified time-based forecast-at-completion calculation.
- Add automated tests around the KPI calculations and validation rules.
