-- Construction Reporting Platform - schema definition
-- Target: PostgreSQL (types/constraints are ANSI-SQL compatible with minor
-- adjustments for MySQL/SQLite - see README for notes).

DROP TABLE IF EXISTS safety_observations;
DROP TABLE IF EXISTS change_orders;
DROP TABLE IF EXISTS resource_utilization;
DROP TABLE IF EXISTS documents;
DROP TABLE IF EXISTS inspections;
DROP TABLE IF EXISTS project_costs;
DROP TABLE IF EXISTS projects;

CREATE TABLE projects (
    project_id              VARCHAR(20)     PRIMARY KEY,
    project_name            VARCHAR(150)    NOT NULL,
    client_name             VARCHAR(150)    NOT NULL,
    project_manager         VARCHAR(100)    NOT NULL,
    location                VARCHAR(150),
    project_type            VARCHAR(30)     NOT NULL,
    status                  VARCHAR(20)     NOT NULL,
    start_date               DATE            NOT NULL,
    planned_end_date        DATE            NOT NULL,
    actual_end_date         DATE,
    total_budget            NUMERIC(14, 2)  NOT NULL CHECK (total_budget >= 0),
    CONSTRAINT chk_project_dates CHECK (planned_end_date > start_date)
);

CREATE TABLE project_costs (
    cost_id          VARCHAR(20)     PRIMARY KEY,
    project_id       VARCHAR(20)     NOT NULL REFERENCES projects (project_id),
    period           VARCHAR(7)      NOT NULL,             -- YYYY-MM
    cost_category    VARCHAR(30)     NOT NULL,
    budget_amount    NUMERIC(14, 2)  NOT NULL CHECK (budget_amount >= 0),
    actual_cost      NUMERIC(14, 2)  NOT NULL CHECK (actual_cost >= 0),
    committed_cost   NUMERIC(14, 2)  NOT NULL CHECK (committed_cost >= 0),
    recorded_date    DATE            NOT NULL
);

CREATE TABLE inspections (
    inspection_id     VARCHAR(20)     PRIMARY KEY,
    project_id        VARCHAR(20)     NOT NULL REFERENCES projects (project_id),
    inspection_type   VARCHAR(30)     NOT NULL,
    scheduled_date    DATE            NOT NULL,
    completed_date    DATE,
    inspector_name    VARCHAR(100),
    result            VARCHAR(20),
    status            VARCHAR(20)     NOT NULL
);

CREATE TABLE documents (
    document_id          VARCHAR(20)     PRIMARY KEY,
    project_id           VARCHAR(20)     NOT NULL REFERENCES projects (project_id),
    document_type        VARCHAR(20)     NOT NULL,         -- RFI, Submittal, Drawing, Permit
    title                 VARCHAR(200)    NOT NULL,
    submitted_date       DATE            NOT NULL,
    due_date              DATE            NOT NULL,
    response_date        DATE,
    approval_status       VARCHAR(20)     NOT NULL,        -- Approved, Rejected, Pending
    status                VARCHAR(20)     NOT NULL,
    responsible_party    VARCHAR(100),
    CONSTRAINT chk_document_dates CHECK (due_date >= submitted_date)
);

CREATE TABLE resource_utilization (
    record_id        VARCHAR(20)     PRIMARY KEY,
    project_id       VARCHAR(20)     NOT NULL REFERENCES projects (project_id),
    resource_type    VARCHAR(20)     NOT NULL,             -- Labor, Equipment
    resource_name    VARCHAR(100)    NOT NULL,
    record_date      DATE            NOT NULL,
    planned_hours    NUMERIC(10, 2)  NOT NULL CHECK (planned_hours >= 0),
    actual_hours     NUMERIC(10, 2)  NOT NULL CHECK (actual_hours >= 0),
    cost_per_hour    NUMERIC(10, 2)  NOT NULL CHECK (cost_per_hour >= 0)
);

CREATE TABLE change_orders (
    change_order_id        VARCHAR(20)     PRIMARY KEY,
    project_id             VARCHAR(20)     NOT NULL REFERENCES projects (project_id),
    description             VARCHAR(255)    NOT NULL,
    submitted_date         DATE            NOT NULL,
    approved_date           DATE,
    status                  VARCHAR(20)     NOT NULL,       -- Pending, Approved, Rejected
    cost_impact             NUMERIC(14, 2)  NOT NULL,
    schedule_impact_days    INTEGER         NOT NULL DEFAULT 0
);

CREATE TABLE safety_observations (
    observation_id       VARCHAR(20)     PRIMARY KEY,
    project_id           VARCHAR(20)     NOT NULL REFERENCES projects (project_id),
    observation_date     DATE            NOT NULL,
    observation_type     VARCHAR(30)     NOT NULL,
    severity              VARCHAR(20)     NOT NULL,
    location               VARCHAR(150),
    reported_by           VARCHAR(100),
    corrective_action      VARCHAR(255),
    status                 VARCHAR(20)     NOT NULL
);

CREATE INDEX idx_project_costs_project_id ON project_costs (project_id);
CREATE INDEX idx_inspections_project_id ON inspections (project_id);
CREATE INDEX idx_documents_project_id ON documents (project_id);
CREATE INDEX idx_resource_utilization_project_id ON resource_utilization (project_id);
CREATE INDEX idx_change_orders_project_id ON change_orders (project_id);
CREATE INDEX idx_safety_observations_project_id ON safety_observations (project_id);
