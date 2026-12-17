
-- Temporary test used to validate the monitoring and alerting pipeline.
-- This test intentionally returns one row, so dbt marks it as failed.

SELECT
    'DEMO_FAILURE_FOR_GRAFANA' AS failure_reason
