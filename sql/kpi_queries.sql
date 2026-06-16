-- Construction Reporting Platform - standalone KPI queries
-- Run after create_tables.sql + insert_sample_data.sql (or reporting_views.sql
-- for the view-based shortcuts). Target: PostgreSQL.

-- 1. Total budget (portfolio-wide)
SELECT SUM(total_budget) AS total_budget
FROM projects;

-- 2. Actual cost (portfolio-wide)
SELECT SUM(actual_cost) AS actual_cost
FROM project_costs;

-- 3. Cost variance (budget - actual, per project)
SELECT
    p.project_id,
    p.project_name,
    p.total_budget,
    SUM(pc.actual_cost)                          AS actual_cost,
    p.total_budget - SUM(pc.actual_cost)         AS cost_variance
FROM projects p
JOIN project_costs pc ON pc.project_id = p.project_id
GROUP BY p.project_id, p.project_name, p.total_budget;

-- 4. Cost variance percentage (per project)
SELECT
    p.project_id,
    p.project_name,
    ROUND((p.total_budget - SUM(pc.actual_cost)) / NULLIF(p.total_budget, 0) * 100, 2) AS cost_variance_pct
FROM projects p
JOIN project_costs pc ON pc.project_id = p.project_id
GROUP BY p.project_id, p.project_name, p.total_budget;

-- 5. Committed cost (portfolio-wide)
SELECT SUM(committed_cost) AS committed_cost
FROM project_costs;

-- 6. Forecast at completion (time-based estimate: actual cost / percent complete)
SELECT
    p.project_id,
    p.project_name,
    SUM(pc.actual_cost) AS actual_cost,
    ROUND(
        SUM(pc.actual_cost) / GREATEST(
            LEAST(1.0, (CURRENT_DATE - p.start_date)::NUMERIC / NULLIF(p.planned_end_date - p.start_date, 0)),
            0.05
        ), 2
    ) AS forecast_at_completion
FROM projects p
JOIN project_costs pc ON pc.project_id = p.project_id
GROUP BY p.project_id, p.project_name, p.start_date, p.planned_end_date;

-- 7. Inspection pass rate (portfolio-wide)
SELECT
    ROUND(
        SUM(CASE WHEN result = 'Pass' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(CASE WHEN result IS NOT NULL THEN 1 ELSE 0 END), 0), 1
    ) AS inspection_pass_rate
FROM inspections;

-- 8. Open inspection count (per project)
SELECT project_id, COUNT(*) AS open_inspection_count
FROM inspections
WHERE status = 'Open'
GROUP BY project_id;

-- 9. Overdue RFI count (per project)
SELECT project_id, COUNT(*) AS overdue_rfi_count
FROM documents
WHERE document_type = 'RFI'
  AND approval_status = 'Pending'
  AND due_date < CURRENT_DATE
GROUP BY project_id;

-- 10. Overdue submittal count (per project)
SELECT project_id, COUNT(*) AS overdue_submittal_count
FROM documents
WHERE document_type = 'Submittal'
  AND approval_status = 'Pending'
  AND due_date < CURRENT_DATE
GROUP BY project_id;

-- 11. Document approval rate (portfolio-wide)
SELECT
    ROUND(
        SUM(CASE WHEN approval_status = 'Approved' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(CASE WHEN approval_status IN ('Approved', 'Rejected') THEN 1 ELSE 0 END), 0), 1
    ) AS document_approval_rate
FROM documents;

-- 12. Change order value (approved, per project)
SELECT project_id, SUM(cost_impact) AS change_order_value
FROM change_orders
WHERE status = 'Approved'
GROUP BY project_id;

-- 13. Manpower utilization rate (per project)
SELECT
    project_id,
    ROUND(SUM(actual_hours) * 100.0 / NULLIF(SUM(planned_hours), 0), 1) AS manpower_utilization_rate
FROM resource_utilization
WHERE resource_type = 'Labor'
GROUP BY project_id;

-- 14. Equipment utilization rate (per project)
SELECT
    project_id,
    ROUND(SUM(actual_hours) * 100.0 / NULLIF(SUM(planned_hours), 0), 1) AS equipment_utilization_rate
FROM resource_utilization
WHERE resource_type = 'Equipment'
GROUP BY project_id;

-- 15. Safety observation count (per project)
SELECT project_id, COUNT(*) AS safety_observation_count
FROM safety_observations
GROUP BY project_id;

-- 16. Project health score (simplified weighted composite, 0-100)
-- 100, minus penalties for cost overrun, inspection failures,
-- overdue documents, and high/critical safety observations.
WITH cost AS (
    SELECT p.project_id,
           ROUND((p.total_budget - SUM(pc.actual_cost)) / NULLIF(p.total_budget, 0) * 100, 2) AS cost_variance_pct
    FROM projects p
    JOIN project_costs pc ON pc.project_id = p.project_id
    GROUP BY p.project_id, p.total_budget
),
inspection AS (
    SELECT project_id,
           ROUND(SUM(CASE WHEN result = 'Pass' THEN 1 ELSE 0 END) * 100.0
                 / NULLIF(SUM(CASE WHEN result IS NOT NULL THEN 1 ELSE 0 END), 0), 1) AS pass_rate
    FROM inspections
    GROUP BY project_id
),
overdue_docs AS (
    SELECT project_id, COUNT(*) AS overdue_count
    FROM documents
    WHERE approval_status = 'Pending' AND due_date < CURRENT_DATE
    GROUP BY project_id
),
safety AS (
    SELECT project_id, COUNT(*) AS high_severity_count
    FROM safety_observations
    WHERE severity IN ('High', 'Critical')
    GROUP BY project_id
)
SELECT
    p.project_id,
    p.project_name,
    GREATEST(0, LEAST(100,
        100
        - LEAST(40, GREATEST(0, -COALESCE(cost.cost_variance_pct, 0))) * 0.6
        - (100 - COALESCE(inspection.pass_rate, 100)) * 0.2
        - LEAST(20, COALESCE(overdue_docs.overdue_count, 0) * 2)
        - LEAST(15, COALESCE(safety.high_severity_count, 0) * 3)
    )) AS project_health_score
FROM projects p
LEFT JOIN cost ON cost.project_id = p.project_id
LEFT JOIN inspection ON inspection.project_id = p.project_id
LEFT JOIN overdue_docs ON overdue_docs.project_id = p.project_id
LEFT JOIN safety ON safety.project_id = p.project_id;
