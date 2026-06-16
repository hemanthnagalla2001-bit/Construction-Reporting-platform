# Suggested DAX Measures

Create these as new measures on `fact_project_costs` / the relevant fact
table (not calculated columns), so they recalculate per filter context
(project, date range, status, etc.).

## Cost measures

```DAX
Total Budget = SUM(dim_projects[total_budget])

Actual Cost = SUM(fact_project_costs[actual_cost])

Committed Cost = SUM(fact_project_costs[committed_cost])

Cost Variance = [Total Budget] - [Actual Cost]

Cost Variance % = DIVIDE([Cost Variance], [Total Budget], 0)

Forecast at Completion =
VAR PercentComplete =
    DIVIDE(
        DATEDIFF(MIN(dim_projects[start_date]), TODAY(), DAY),
        DATEDIFF(MIN(dim_projects[start_date]), MAX(dim_projects[planned_end_date]), DAY)
    )
RETURN
    DIVIDE([Actual Cost], MAX(PercentComplete, 0.05))
```

## Inspection measures

```DAX
Inspection Pass Rate =
DIVIDE(
    CALCULATE(COUNTROWS(fact_inspections), fact_inspections[result] = "Pass"),
    CALCULATE(COUNTROWS(fact_inspections), NOT ISBLANK(fact_inspections[result])),
    0
)

Open Inspections = CALCULATE(COUNTROWS(fact_inspections), fact_inspections[status] = "Open")
```

## Document control measures

```DAX
Open RFIs =
CALCULATE(
    COUNTROWS(fact_documents),
    fact_documents[document_type] = "RFI",
    fact_documents[approval_status] = "Pending"
)

Overdue Submittals =
CALCULATE(
    COUNTROWS(fact_documents),
    fact_documents[document_type] = "Submittal",
    fact_documents[approval_status] = "Pending",
    fact_documents[due_date] < TODAY()
)

Document Approval Rate =
DIVIDE(
    CALCULATE(COUNTROWS(fact_documents), fact_documents[approval_status] = "Approved"),
    CALCULATE(COUNTROWS(fact_documents), fact_documents[approval_status] IN {"Approved", "Rejected"}),
    0
)
```

## Resource measures

```DAX
Resource Utilization % =
DIVIDE(
    SUM(fact_resource_utilization[actual_hours]),
    SUM(fact_resource_utilization[planned_hours]),
    0
)

Manpower Utilization % =
CALCULATE([Resource Utilization %], fact_resource_utilization[resource_type] = "Labor")

Equipment Utilization % =
CALCULATE([Resource Utilization %], fact_resource_utilization[resource_type] = "Equipment")
```

## Change order measures

```DAX
Change Order Total =
CALCULATE(SUM(fact_change_orders[cost_impact]), fact_change_orders[status] = "Approved")
```

## Composite measure

```DAX
Project Health Score =
VAR CostPenalty = MIN(40, MAX(0, -[Cost Variance %] * 100)) * 0.6
VAR InspectionPenalty = (100 - [Inspection Pass Rate] * 100) * 0.2
VAR OverdueDocsPenalty =
    MIN(20, ([Open RFIs] + [Overdue Submittals]) * 2)
VAR SafetyPenalty =
    MIN(15, CALCULATE(COUNTROWS(fact_safety_observations), fact_safety_observations[severity] IN {"High", "Critical"}) * 3)
RETURN
    MAX(0, MIN(100, 100 - CostPenalty - InspectionPenalty - OverdueDocsPenalty - SafetyPenalty))
```

These mirror the Python implementation in `scripts/calculate_kpis.py` so the
Power BI numbers and the Excel/dashboard numbers stay consistent.
