-- Construction Reporting Platform - reporting views
-- Run after create_tables.sql (and insert_sample_data.sql, or your own
-- bulk-loaded data). Target: PostgreSQL.

CREATE OR REPLACE VIEW vw_project_cost_summary AS
SELECT
    p.project_id,
    p.project_name,
    p.status,
    p.total_budget,
    COALESCE(SUM(pc.actual_cost), 0)                                  AS actual_cost,
    COALESCE(SUM(pc.committed_cost), 0)                               AS committed_cost,
    p.total_budget - COALESCE(SUM(pc.actual_cost), 0)                 AS cost_variance,
    ROUND(
        (p.total_budget - COALESCE(SUM(pc.actual_cost), 0))
        / NULLIF(p.total_budget, 0) * 100, 2
    )                                                                   AS cost_variance_pct
FROM projects p
LEFT JOIN project_costs pc ON pc.project_id = p.project_id
GROUP BY p.project_id, p.project_name, p.status, p.total_budget;


CREATE OR REPLACE VIEW vw_monthly_cost_report AS
SELECT
    p.project_id,
    p.project_name,
    pc.period,
    SUM(pc.budget_amount)                                              AS budget_amount,
    SUM(pc.actual_cost)                                                AS actual_cost,
    SUM(pc.committed_cost)                                             AS committed_cost,
    SUM(pc.budget_amount) - SUM(pc.actual_cost)                        AS cost_variance
FROM project_costs pc
JOIN projects p ON p.project_id = pc.project_id
GROUP BY p.project_id, p.project_name, pc.period
ORDER BY p.project_id, pc.period;


CREATE OR REPLACE VIEW vw_inspection_status AS
SELECT
    p.project_id,
    p.project_name,
    i.inspection_type,
    COUNT(*)                                                           AS total_inspections,
    SUM(CASE WHEN i.result = 'Pass' THEN 1 ELSE 0 END)                 AS passed,
    SUM(CASE WHEN i.result = 'Fail' THEN 1 ELSE 0 END)                 AS failed,
    SUM(CASE WHEN i.status = 'Open' THEN 1 ELSE 0 END)                 AS open_count,
    ROUND(
        SUM(CASE WHEN i.result = 'Pass' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(CASE WHEN i.result IS NOT NULL THEN 1 ELSE 0 END), 0), 1
    )                                                                   AS pass_rate
FROM inspections i
JOIN projects p ON p.project_id = i.project_id
GROUP BY p.project_id, p.project_name, i.inspection_type;


CREATE OR REPLACE VIEW vw_document_control AS
SELECT
    p.project_id,
    p.project_name,
    d.document_type,
    COUNT(*)                                                           AS total_documents,
    SUM(CASE WHEN d.approval_status = 'Approved' THEN 1 ELSE 0 END)    AS approved,
    SUM(CASE WHEN d.approval_status = 'Rejected' THEN 1 ELSE 0 END)    AS rejected,
    SUM(CASE WHEN d.approval_status = 'Pending' THEN 1 ELSE 0 END)     AS pending,
    SUM(CASE WHEN d.approval_status = 'Pending' AND d.due_date < CURRENT_DATE
             THEN 1 ELSE 0 END)                                        AS overdue,
    ROUND(
        SUM(CASE WHEN d.approval_status = 'Approved' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(SUM(CASE WHEN d.approval_status IN ('Approved', 'Rejected') THEN 1 ELSE 0 END), 0), 1
    )                                                                   AS approval_rate
FROM documents d
JOIN projects p ON p.project_id = d.project_id
GROUP BY p.project_id, p.project_name, d.document_type;


CREATE OR REPLACE VIEW vw_resource_utilization AS
SELECT
    p.project_id,
    p.project_name,
    r.resource_type,
    r.resource_name,
    SUM(r.planned_hours)                                               AS planned_hours,
    SUM(r.actual_hours)                                                AS actual_hours,
    ROUND(SUM(r.actual_hours) * 100.0 / NULLIF(SUM(r.planned_hours), 0), 1) AS utilization_rate,
    SUM(r.actual_hours * r.cost_per_hour)                              AS actual_cost
FROM resource_utilization r
JOIN projects p ON p.project_id = r.project_id
GROUP BY p.project_id, p.project_name, r.resource_type, r.resource_name;


CREATE OR REPLACE VIEW vw_change_order_summary AS
SELECT
    p.project_id,
    p.project_name,
    COUNT(*)                                                           AS total_change_orders,
    SUM(CASE WHEN co.status = 'Approved' THEN co.cost_impact ELSE 0 END) AS approved_value,
    SUM(CASE WHEN co.status = 'Pending' THEN 1 ELSE 0 END)              AS pending_count
FROM change_orders co
JOIN projects p ON p.project_id = co.project_id
GROUP BY p.project_id, p.project_name;


CREATE OR REPLACE VIEW vw_executive_kpi_summary AS
SELECT
    cs.project_id,
    cs.project_name,
    cs.status,
    cs.total_budget,
    cs.actual_cost,
    cs.committed_cost,
    cs.cost_variance,
    cs.cost_variance_pct,
    insp.pass_rate                                                     AS inspection_pass_rate,
    insp.open_count                                                    AS open_inspection_count,
    doc.overdue_rfi_count,
    doc.overdue_submittal_count,
    doc.document_approval_rate,
    co.approved_value                                                  AS change_order_value,
    safety.safety_observation_count
FROM vw_project_cost_summary cs
LEFT JOIN (
    SELECT project_id,
           ROUND(SUM(CASE WHEN result = 'Pass' THEN 1 ELSE 0 END) * 100.0
                 / NULLIF(SUM(CASE WHEN result IS NOT NULL THEN 1 ELSE 0 END), 0), 1) AS pass_rate,
           SUM(CASE WHEN status = 'Open' THEN 1 ELSE 0 END)             AS open_count
    FROM inspections
    GROUP BY project_id
) insp ON insp.project_id = cs.project_id
LEFT JOIN (
    SELECT project_id,
           SUM(CASE WHEN document_type = 'RFI' AND approval_status = 'Pending'
                     AND due_date < CURRENT_DATE THEN 1 ELSE 0 END)     AS overdue_rfi_count,
           SUM(CASE WHEN document_type = 'Submittal' AND approval_status = 'Pending'
                     AND due_date < CURRENT_DATE THEN 1 ELSE 0 END)     AS overdue_submittal_count,
           ROUND(SUM(CASE WHEN approval_status = 'Approved' THEN 1 ELSE 0 END) * 100.0
                 / NULLIF(SUM(CASE WHEN approval_status IN ('Approved', 'Rejected') THEN 1 ELSE 0 END), 0), 1)
                                                                          AS document_approval_rate
    FROM documents
    GROUP BY project_id
) doc ON doc.project_id = cs.project_id
LEFT JOIN (
    SELECT project_id, SUM(CASE WHEN status = 'Approved' THEN cost_impact ELSE 0 END) AS approved_value
    FROM change_orders
    GROUP BY project_id
) co ON co.project_id = cs.project_id
LEFT JOIN (
    SELECT project_id, COUNT(*) AS safety_observation_count
    FROM safety_observations
    GROUP BY project_id
) safety ON safety.project_id = cs.project_id;
