import json

from app.agent.tools import (
    create_github_pr,
    get_distributed_trace,
    get_logs,
    get_metric_timeseries,
    read_file,
    run_tests_in_sandbox,
    search_incident_history,
)


def test_get_logs():
    """Verify get_logs returns mock log records."""
    logs = get_logs.invoke({"service_name": "payment-service", "limit": 2})
    assert "payment-service" in logs
    assert "HTTP 500" in logs


def test_get_distributed_trace():
    """Verify get_distributed_trace returns structured trace json."""
    trace_json = get_distributed_trace.invoke({"trace_id": "tr_123"})
    data = json.loads(trace_json)
    assert data["trace_id"] == "tr_123"
    assert "spans" in data


def test_get_metric_timeseries():
    """Verify get_metric_timeseries returns timeseries json."""
    metrics_json = get_metric_timeseries.invoke({"service_name": "order-service"})
    data = json.loads(metrics_json)
    assert data["service"] == "order-service"
    assert "timestamps" in data


def test_search_code_and_read_file_security_filter():
    """Verify read_file refuses access to sensitive environment files."""
    assert (
        read_file.invoke({"repository": "repo", "filepath": ".env"})
        == "Access Denied: Security Policy Violation"
    )
    assert (
        read_file.invoke({"repository": "repo", "filepath": "secrets.json"})
        == "Access Denied: Security Policy Violation"
    )
    assert (
        read_file.invoke({"repository": "repo", "filepath": "nonexistent.ts"})
        == "// Target file not found"
    )


def test_search_incident_history():
    """Verify search_incident_history returns json list."""
    res = search_incident_history.invoke({"error_signature": "Null pointer error"})
    assert isinstance(json.loads(res), list)


def test_run_tests_in_sandbox():
    """Verify run_tests_in_sandbox execution."""
    res = run_tests_in_sandbox.invoke({"test_command": "pytest", "candidate_patch": "diff"})
    data = json.loads(res)
    assert "exit_code" in data
    assert "stdout" in data


def test_create_github_pr_mock_path():
    """Verify create_github_pr returns mock branch and PR response when offline."""
    res = create_github_pr.invoke(
        {
            "title": "Fix null pointer in checkout",
            "body": "Automated patch",
            "target_file": "src/checkout.ts",
            "patch": "patch content",
        }
    )
    data = json.loads(res)
    assert "pr_url" in data or "status" in data
