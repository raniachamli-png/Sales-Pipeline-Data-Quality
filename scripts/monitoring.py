"""Upload dbt run_results.json metrics to PostgreSQL for Grafana."""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import psycopg

ROOT = Path(__file__).resolve().parents[1]
RUN_RESULTS = ROOT / "target" / "run_results.json"


def parse_dt(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def read_artifact() -> tuple[dict[str, Any], list[dict[str, Any]], bool]:
    if not RUN_RESULTS.exists():
        return {}, [], False
    try:
        payload = json.loads(RUN_RESULTS.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"::warning::Could not read dbt run_results.json: {exc}")
        return {}, [], False
    results = payload.get("results", [])
    tests = [
        item for item in results
        if item.get("resource_type") == "test"
        or str(item.get("unique_id", "")).startswith("test.")
    ]
    return payload.get("metadata", {}), tests, True


def main() -> int:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print("::warning::DATABASE_URL is not configured; monitoring upload skipped.")
        return 0

    metadata, tests, artifact_available = read_artifact()
    build_outcome = os.getenv("DBT_BUILD_OUTCOME", "skipped").lower()
    pipeline_status = "SUCCESS" if build_outcome == "success" else "FAILURE"

    passed = sum(1 for x in tests if x.get("status", "").lower() in {"pass", "success"})
    failed = sum(1 for x in tests if x.get("status", "").lower() in {"fail", "error"})
    warned = sum(1 for x in tests if x.get("status", "").lower() == "warn")
    skipped = sum(1 for x in tests if x.get("status", "").lower() == "skipped")
    total = len(tests)
    success_rate = round((passed / total) * 100, 2) if total else 0.0

    started_at = parse_dt(os.getenv("PIPELINE_STARTED_AT"))
    finished_at = datetime.now(timezone.utc)
    duration = max(0.0, (finished_at - started_at).total_seconds())

    failed_messages = [
        f"{x.get('unique_id', 'unknown')}: {x.get('message') or x.get('status')}"
        for x in tests if x.get("status", "").lower() in {"fail", "error"}
    ]
    if pipeline_status == "FAILURE" and not failed_messages:
        failed_messages.append(f"dbt build outcome: {build_outcome}")
    failure_message = " | ".join(failed_messages)[:8000] or None

    run_id = int(os.getenv("GITHUB_RUN_ID", "0"))
    run_attempt = int(os.getenv("GITHUB_RUN_ATTEMPT", "1"))
    run_number = int(os.getenv("GITHUB_RUN_NUMBER", "0"))
    workflow = os.getenv("GITHUB_WORKFLOW", "dbt CI")
    branch = os.getenv("GITHUB_REF_NAME", "local")
    commit_sha = os.getenv("GITHUB_SHA", "local")
    event_name = os.getenv("GITHUB_EVENT_NAME", "local")
    dbt_version = metadata.get("dbt_version")

    try:
        with psycopg.connect(database_url, connect_timeout=15) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO monitoring.pipeline_runs (
                        github_run_id, github_run_attempt, github_run_number,
                        workflow_name, branch, commit_sha, event_name,
                        pipeline_status, dbt_build_outcome, started_at, finished_at,
                        duration_seconds, total_tests, passed_tests, failed_tests,
                        warned_tests, skipped_tests, success_rate, artifact_available,
                        dbt_version, failure_message
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                    )
                    ON CONFLICT (github_run_id, github_run_attempt) DO UPDATE SET
                        github_run_number = EXCLUDED.github_run_number,
                        workflow_name = EXCLUDED.workflow_name,
                        branch = EXCLUDED.branch,
                        commit_sha = EXCLUDED.commit_sha,
                        event_name = EXCLUDED.event_name,
                        pipeline_status = EXCLUDED.pipeline_status,
                        dbt_build_outcome = EXCLUDED.dbt_build_outcome,
                        started_at = EXCLUDED.started_at,
                        finished_at = EXCLUDED.finished_at,
                        duration_seconds = EXCLUDED.duration_seconds,
                        total_tests = EXCLUDED.total_tests,
                        passed_tests = EXCLUDED.passed_tests,
                        failed_tests = EXCLUDED.failed_tests,
                        warned_tests = EXCLUDED.warned_tests,
                        skipped_tests = EXCLUDED.skipped_tests,
                        success_rate = EXCLUDED.success_rate,
                        artifact_available = EXCLUDED.artifact_available,
                        dbt_version = EXCLUDED.dbt_version,
                        failure_message = EXCLUDED.failure_message
                    RETURNING id
                """, (
                    run_id, run_attempt, run_number, workflow, branch, commit_sha,
                    event_name, pipeline_status, build_outcome, started_at, finished_at,
                    Decimal(str(duration)), total, passed, failed, warned, skipped,
                    Decimal(str(success_rate)), artifact_available, dbt_version, failure_message,
                ))
                db_id = cur.fetchone()[0]
                cur.execute("DELETE FROM monitoring.test_results WHERE run_id = %s", (db_id,))
                for item in tests:
                    unique_id = str(item.get("unique_id", "unknown"))
                    test_name = unique_id.rsplit(".", 1)[-1]
                    cur.execute("""
                        INSERT INTO monitoring.test_results
                            (run_id, unique_id, test_name, status, execution_time, failures, message)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (run_id, unique_id) DO UPDATE SET
                            test_name = EXCLUDED.test_name,
                            status = EXCLUDED.status,
                            execution_time = EXCLUDED.execution_time,
                            failures = EXCLUDED.failures,
                            message = EXCLUDED.message
                    """, (
                        db_id, unique_id, test_name, str(item.get("status", "unknown")),
                        item.get("execution_time"), item.get("failures"), item.get("message"),
                    ))

        print(f"Monitoring saved: run={run_id}/{run_attempt}, status={pipeline_status}, "
              f"tests={total}, passed={passed}, failed={failed}, success_rate={success_rate}%")
        summary_path = os.getenv("GITHUB_STEP_SUMMARY")
        if summary_path:
            with open(summary_path, "a", encoding="utf-8") as summary:
                summary.write("## Data Quality Monitoring\n\n")
                summary.write(f"- Pipeline: **{pipeline_status}**\n")
                summary.write(f"- Tests: **{total}** | Passed: **{passed}** | Failed: **{failed}**\n")
                summary.write(f"- Success rate: **{success_rate}%**\n")
                summary.write(f"- Monitoring artifact: **{'available' if artifact_available else 'missing'}**\n")
        return 0
    except Exception as exc:  # monitoring errors must not hide the dbt result
        print(f"::error::Could not save monitoring data: {type(exc).__name__}: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
