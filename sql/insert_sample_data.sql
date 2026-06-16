-- Construction Reporting Platform - representative sample inserts
-- A small, valid subset for exercising the schema/views/queries directly in
-- a SQL client. The full generated dataset lives in data/raw and data/processed
-- (load it with any CSV import tool if you need volume for testing).

INSERT INTO projects
    (project_id, project_name, client_name, project_manager, location, project_type, status,
     start_date, planned_end_date, actual_end_date, total_budget)
VALUES
    ('PRJ-0001', 'North Judithbury Plaza', 'Taylor Inc', 'Stephanie Miller', 'Johnsonland, IL',
     'Commercial', 'On Hold', '2025-10-25', '2026-04-25', NULL, 3316256.32),
    ('PRJ-0002', 'New Carolyn Tower', 'Gonzalez, Santos and Gardner', 'Kevin Pacheco', 'Port Lindachester, MA',
     'Residential', 'Delayed', '2024-08-07', '2025-03-19', NULL, 865500.81),
    ('PRJ-0003', 'Ericmouth Center', 'Davis Inc', 'Gregory Baker', 'Lake Stephenville, MS',
     'Industrial', 'Active', '2025-06-23', '2026-09-04', NULL, 6954318.22);

INSERT INTO project_costs
    (cost_id, project_id, period, cost_category, budget_amount, actual_cost, committed_cost, recorded_date)
VALUES
    ('CST-000001', 'PRJ-0001', '2025-11', 'Labor', 140300.02, 166666.11, 14918.01, '2025-11-17'),
    ('CST-000002', 'PRJ-0001', '2025-11', 'Material', 120417.64, 120880.14, 7973.45, '2025-11-21'),
    ('CST-000003', 'PRJ-0001', '2025-11', 'Equipment', 72381.94, 77410.66, 10941.65, '2025-11-05'),
    ('CST-000004', 'PRJ-0002', '2025-09', 'Labor', 38210.55, 35992.10, 4102.30, '2025-09-12'),
    ('CST-000005', 'PRJ-0003', '2025-07', 'Subcontractor', 210400.00, 198875.40, 22150.00, '2025-07-19');

INSERT INTO inspections
    (inspection_id, project_id, inspection_type, scheduled_date, completed_date, inspector_name, result, status)
VALUES
    ('INS-00001', 'PRJ-0001', 'Safety', '2025-12-04', '2025-12-08', 'Zachary Ferrell', 'Pass', 'Closed'),
    ('INS-00002', 'PRJ-0001', 'Plumbing', '2026-05-24', '2026-05-26', 'Daniel Baker', 'Pass', 'Closed'),
    ('INS-00003', 'PRJ-0002', 'Structural', '2026-01-09', '2026-01-13', 'Shirley Suarez', 'Fail', 'Closed'),
    ('INS-00004', 'PRJ-0003', 'Electrical', '2026-06-20', NULL, 'Daniel Baker', NULL, 'Open');

INSERT INTO documents
    (document_id, project_id, document_type, title, submitted_date, due_date, response_date,
     approval_status, status, responsible_party)
VALUES
    ('DOC-00001', 'PRJ-0001', 'Permit', 'Permit - Facilitate 24/7 E-Markets',
     '2026-06-06', '2026-06-25', '2026-06-24', 'Approved', 'Approved', 'Maurice Christensen'),
    ('DOC-00002', 'PRJ-0001', 'RFI', 'RFI - Cultivate Scalable Technologies',
     '2026-03-16', '2026-04-05', '2026-04-09', 'Approved', 'Approved', 'Heather Lane'),
    ('DOC-00003', 'PRJ-0002', 'Submittal', 'Submittal - Architect B2C Web Services',
     '2026-04-22', '2026-05-07', NULL, 'Pending', 'Overdue', 'Dr. Gregory Hawkins'),
    ('DOC-00004', 'PRJ-0003', 'RFI', 'RFI - Streamline Site Logistics',
     '2026-05-30', '2026-06-13', NULL, 'Pending', 'Open', 'Heather Lane');

INSERT INTO resource_utilization
    (record_id, project_id, resource_type, resource_name, record_date, planned_hours, actual_hours, cost_per_hour)
VALUES
    ('RES-00001', 'PRJ-0001', 'Labor', 'General Labor Crew', '2026-01-02', 53.2, 46.7, 70.68),
    ('RES-00002', 'PRJ-0001', 'Equipment', 'Excavator', '2026-06-12', 115.3, 79.5, 143.07),
    ('RES-00003', 'PRJ-0002', 'Labor', 'Concrete Crew', '2025-11-12', 137.1, 87.6, 41.21),
    ('RES-00004', 'PRJ-0003', 'Equipment', 'Crane', '2026-05-01', 96.0, 91.4, 210.50);

INSERT INTO change_orders
    (change_order_id, project_id, description, submitted_date, approved_date, status, cost_impact, schedule_impact_days)
VALUES
    ('CO-0001', 'PRJ-0001', 'Scope addition requested by owner', '2026-06-07', '2026-06-14', 'Approved', 243925.17, 23),
    ('CO-0002', 'PRJ-0001', 'Design clarification', '2026-06-09', '2026-06-13', 'Approved', 51441.02, 19),
    ('CO-0003', 'PRJ-0002', 'Unforeseen site condition', '2026-02-11', NULL, 'Pending', 88200.00, 12),
    ('CO-0004', 'PRJ-0003', 'Material substitution', '2026-06-11', '2026-07-03', 'Approved', 111223.31, 19);

INSERT INTO safety_observations
    (observation_id, project_id, observation_date, observation_type, severity, location, reported_by,
     corrective_action, status)
VALUES
    ('SAF-00001', 'PRJ-0001', '2026-05-27', 'Near Miss', 'Medium', 'Armstrong Freeway', 'Blake Orr',
     'Reinforced barricade placement at site entrance.', 'Closed'),
    ('SAF-00002', 'PRJ-0001', '2025-12-03', 'Positive Observation', 'Low', 'Stacy Mission', 'William Stanton',
     NULL, 'Closed'),
    ('SAF-00003', 'PRJ-0002', '2026-06-06', 'Hazard', 'High', 'David Manors', 'Michael Harris',
     'Crew briefed on fall-protection requirements.', 'Open'),
    ('SAF-00004', 'PRJ-0003', '2026-05-15', 'Violation', 'Critical', 'North Loading Dock', 'Heather Lane',
     'Equipment operator retrained and re-certified.', 'Closed');
