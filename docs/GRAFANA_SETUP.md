# Grafana Cloud Monitoring Setup

This extension monitors the existing `sales_pipeline` dbt + DuckDB project. It does not replace dbt tests or DuckDB.

## Architecture

`customers.csv -> dbt/DuckDB -> GitHub Actions -> target/run_results.json -> scripts/monitoring.py -> Neon PostgreSQL -> Grafana Cloud`

## 1. Create the Neon PostgreSQL database

1. Open https://neon.tech/ and create a project.
2. Open the SQL Editor for the project.
3. Run the complete contents of `monitoring/schema.sql` (the commented Grafana-role commands are run later, after choosing a password).
4. In Neon, open **Connect** and copy the PostgreSQL connection string. Keep `sslmode=require` in the URL. Do not put the URL in Git or commit it.

## 2. Add the GitHub Actions secret

In the GitHub repository:

1. Settings -> Secrets and variables -> Actions.
2. New repository secret.
3. Name: `DATABASE_URL`.
4. Value: the Neon PostgreSQL connection string.
5. Save.

The workflow reads this secret as an environment variable. It is never printed intentionally in the logs.

## 3. Commit and run the workflow

The updated workflow is `.github/workflows/dbt-ci.yml`.

- `dbt build` runs as before.
- `continue-on-error: true` allows the monitoring step to run after a failing dbt build.
- `scripts/monitoring.py` reads `target/run_results.json` and writes one row per pipeline run plus one row per dbt test.
- The final step restores the original CI behavior: the GitHub job still fails if `dbt build` failed.
- `target/run_results.json` and `target/manifest.json` are also uploaded as GitHub artifacts.

If `DATABASE_URL` is absent, dbt CI still runs, but PostgreSQL/Grafana monitoring is skipped.

## 4. Verify data in Neon

Run:

```sql
SELECT * FROM monitoring.pipeline_runs ORDER BY finished_at DESC;
SELECT * FROM monitoring.test_results ORDER BY id DESC LIMIT 30;
```

For a healthy run, the row should show `pipeline_status = 'SUCCESS'`, `total_tests = 17` (if the current project still has the same 17 tests), and the matching passed/failed counts. The actual numbers depend on the run, not on this guide.

## 5. Create a read-only Grafana database role

After the first run creates data, execute this in Neon SQL Editor. Replace the password with a long unique password:

```sql
CREATE ROLE grafanareader LOGIN PASSWORD 'REPLACE_WITH_A_STRONG_PASSWORD';
GRANT CONNECT ON DATABASE neondb TO grafanareader;
GRANT USAGE ON SCHEMA monitoring TO grafanareader;
GRANT SELECT ON ALL TABLES IN SCHEMA monitoring TO grafanareader;
ALTER DEFAULT PRIVILEGES IN SCHEMA monitoring
  GRANT SELECT ON TABLES TO grafanareader;
```

If your Neon database is not named `neondb`, replace it with the actual database name. Use this read-only role in Grafana, not the owner role used by GitHub Actions.

## 6. Add PostgreSQL as a Grafana Cloud data source

1. Open https://grafana.com/products/cloud/ and create/open your Grafana Cloud stack.
2. Connections -> Add new connection -> PostgreSQL.
3. Set the connection values from Neon:
   - Host URL: hostname plus `:5432` (do not paste the full URL here).
   - Database: database name.
   - Username: `grafanareader`.
   - Password: the read-only role password.
   - TLS/SSL mode: `require` (or the stronger mode supported by your provider/certificate setup).
4. Save & test. Grafana Cloud cannot directly connect to localhost or private IP databases; use a publicly reachable managed DB endpoint or configure PDC for private networks.

## 7. Import the dashboard

1. In Grafana: Dashboards -> New -> Import.
2. Upload `grafana/dashboard.json`.
3. When prompted, map `DS_POSTGRES` to the PostgreSQL data source you created.
4. Import and select a time range such as Last 30 days.

Panels included:
- Latest total / passed / failed tests.
- Latest success rate and pipeline status.
- Pipeline duration.
- Passed vs failed test history.
- Recent failing test details.

## 8. Create an alert for failed tests

1. Alerting -> Alert rules -> New alert rule.
2. Select the PostgreSQL data source.
3. Use a **Time series** query:

```sql
SELECT
  finished_at AS time,
  CASE WHEN pipeline_status = 'FAILURE' OR failed_tests > 0
       THEN 1 ELSE 0 END::double precision AS value
FROM monitoring.pipeline_runs
WHERE $__timeFilter(finished_at)
ORDER BY finished_at;
```

4. Set the condition to alert when `last()` is above `0`.
5. Evaluate every 1 minute (or 5 minutes) and set a pending period of 0m for immediate notification, or 1m to reduce transient alerts.
6. Choose a contact point (email, Slack, etc.) and save.

PostgreSQL alert queries must return a time column and numeric value column and use Time series format.

## 9. Test both scenarios

### PASS

Restore the original valid `seeds/customers.csv`, push to `chaymae` or open a PR to `main`, and verify:
- GitHub Actions is green.
- Neon has a `SUCCESS` row.
- `failed_tests = 0`.
- Grafana shows the latest run.

### FAIL

Use the project's documented test-failure scenario on a temporary branch only. Do not commit a corrupted CSV to `main`.
Verify:
- GitHub Actions is red (the final step preserves the failure).
- The monitoring step still executes.
- Neon has a `FAILURE` row and the failed test is in `monitoring.test_results`.
- Grafana displays the failed test and the alert fires.

Restore the valid CSV after the demonstration.

## Important notes

- `run_results.json` is the source of test-level results; `manifest.json` is uploaded for debugging/metadata but is not required by the current script.
- If `dbt debug` fails before `dbt build`, the script still attempts to record a failed pipeline with no dbt test artifact.
- Monitoring upload errors are marked as warnings/errors in the workflow log but do not hide the original dbt build outcome.
- Never commit `.env`, database URLs, passwords, or API keys.
