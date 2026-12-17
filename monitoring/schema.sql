-- Run this SQL once in Neon SQL Editor before the first GitHub Actions run.
CREATE SCHEMA IF NOT EXISTS monitoring;

CREATE TABLE IF NOT EXISTS monitoring.pipeline_runs (
    id BIGSERIAL PRIMARY KEY,
    github_run_id BIGINT NOT NULL,
    github_run_attempt INTEGER NOT NULL DEFAULT 1,
    github_run_number BIGINT,
    workflow_name TEXT,
    branch TEXT,
    commit_sha TEXT,
    event_name TEXT,
    pipeline_status TEXT NOT NULL CHECK (pipeline_status IN ('SUCCESS', 'FAILURE')),
    dbt_build_outcome TEXT,
    started_at TIMESTAMPTZ NOT NULL,
    finished_at TIMESTAMPTZ NOT NULL,
    duration_seconds NUMERIC(12,3) NOT NULL DEFAULT 0,
    total_tests INTEGER NOT NULL DEFAULT 0,
    passed_tests INTEGER NOT NULL DEFAULT 0,
    failed_tests INTEGER NOT NULL DEFAULT 0,
    warned_tests INTEGER NOT NULL DEFAULT 0,
    skipped_tests INTEGER NOT NULL DEFAULT 0,
    success_rate NUMERIC(6,2) NOT NULL DEFAULT 0,
    artifact_available BOOLEAN NOT NULL DEFAULT FALSE,
    dbt_version TEXT,
    failure_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_pipeline_run_attempt UNIQUE (github_run_id, github_run_attempt)
);

CREATE INDEX IF NOT EXISTS idx_pipeline_runs_finished_at
    ON monitoring.pipeline_runs (finished_at DESC);
CREATE INDEX IF NOT EXISTS idx_pipeline_runs_status
    ON monitoring.pipeline_runs (pipeline_status);

CREATE TABLE IF NOT EXISTS monitoring.test_results (
    id BIGSERIAL PRIMARY KEY,
    run_id BIGINT NOT NULL REFERENCES monitoring.pipeline_runs(id) ON DELETE CASCADE,
    unique_id TEXT NOT NULL,
    test_name TEXT NOT NULL,
    status TEXT NOT NULL,
    execution_time NUMERIC(12,3),
    failures INTEGER,
    message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_test_per_run UNIQUE (run_id, unique_id)
);

CREATE INDEX IF NOT EXISTS idx_test_results_status ON monitoring.test_results(status);

-- After the first data upload, create a read-only role for Grafana.
-- Replace the password with a strong, unique password before running:
-- CREATE ROLE grafanareader LOGIN PASSWORD 'REPLACE_WITH_STRONG_PASSWORD';
-- GRANT CONNECT ON DATABASE neondb TO grafanareader;
-- GRANT USAGE ON SCHEMA monitoring TO grafanareader;
-- GRANT SELECT ON ALL TABLES IN SCHEMA monitoring TO grafanareader;
-- ALTER DEFAULT PRIVILEGES IN SCHEMA monitoring
--     GRANT SELECT ON TABLES TO grafanareader;
