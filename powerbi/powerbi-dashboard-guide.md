# Power BI Dashboard Guide

This guide describes how to build a Power BI report on top of the star
schema described in [data-model.md](data-model.md) using the measures in
[measure-definitions.md](measure-definitions.md).

## Getting started

1. Import the CSVs in `powerbi/exports/` into Power BI Desktop.
2. Build the relationships described in `data-model.md`.
3. Add the DAX measures from `measure-definitions.md` to a dedicated
   measures table (recommended: create a blank table named `_Measures` to
   keep them organized).

## Recommended page layout

### Page 1 - Executive Summary
- KPI cards across the top: Total Budget, Actual Cost, Cost Variance %,
  Forecast at Completion, Average Project Health Score.
- Table/matrix: project name, status, cost variance %, inspection pass
  rate, health score (conditional-formatted, red/amber/green).
- Donut chart: projects by status.
- Slicers: project type, status, date range (on `dim_date`).

### Page 2 - Cost Performance
- KPI cards: Total Budget, Actual Cost, Committed Cost, Cost Variance.
- Clustered bar chart: Budget vs Actual Cost by project.
- Line chart: Budget vs Actual Cost trend by month (use `dim_date[year_month]`
  on the axis).
- Table: cost by category (Labor/Material/Equipment/Subcontractor/Overhead).
- Slicers: project, cost category, period.

### Page 3 - Inspection Status
- KPI cards: Inspection Pass Rate, Open Inspections.
- Stacked bar chart: Pass/Fail/Conditional Pass/Open by project.
- Bar chart: pass rate by inspection type.
- Slicers: inspection type, status, project.

### Page 4 - Document Control
- KPI cards: Document Approval Rate, Open RFIs, Overdue Submittals.
- Stacked bar chart: Approved/Rejected/Pending/Overdue by document type.
- Table: overdue documents with days overdue, responsible party.
- Slicers: document type, approval status, project.

### Page 5 - Resource Utilization
- KPI cards: Manpower Utilization %, Equipment Utilization %.
- Horizontal bar chart: utilization rate by resource name.
- Line chart: utilization trend over time by resource type.
- Slicers: resource type, project.

### Page 6 - Change Orders
- KPI cards: Change Order Total, count of pending change orders.
- Line/area chart: change order value trend by month.
- Table: change order log (description, status, cost impact, schedule
  impact days).
- Slicers: status, project.

### Page 7 - Safety Metrics
- KPI cards: total safety observation count, high/critical severity count.
- Bar chart: observations by severity.
- Bar chart: observations by type.
- Slicers: severity, observation type, project.

## Slicers/filters to add globally

Add a slicer panel (or a bookmark-driven filter pane) available on every
page for:
- Project (`dim_projects[project_name]`)
- Project status (`dim_projects[status]`)
- Project type (`dim_projects[project_type]`)
- Date range (`dim_date[date]`)

## Visual style recommendations

- Use conditional formatting (red/amber/green) on health score and cost
  variance % so reviewers can scan for risk at a glance.
- Keep KPI cards at the top of every page in the same position so users
  build a consistent scanning pattern.
- Use a consistent color: blue for budget, amber for actual cost, red for
  rejected/overdue, green for approved/passed, to match the JavaScript
  dashboard in `/dashboard` for parity across tools.
