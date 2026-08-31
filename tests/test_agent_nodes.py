from app.agent.graph.routing import route_after_test
from app.agent.graph.states import IncidentState, RetrievalBudget


def test_retrieval_budget_limits():
    """Verify tool call budgeting and circuit breaker enforcement."""
    budget = RetrievalBudget(max_tool_calls=3, max_read_file=2, max_search=1)

    assert budget.can_call("search") is True
    budget.record_call("search")
    assert budget.can_call("search") is False  # Reached max_search

    assert budget.can_call("read_file") is True
    budget.record_call("read_file")
    budget.record_call("read_file")
    assert budget.can_call("read_file") is False  # Reached max_read_file

    assert budget.can_call("generic") is False  # Reached total max_tool_calls (3)

    summary = budget.summary()
    assert summary["total_calls"] == 3
    assert summary["search_calls"] == 1
    assert summary["read_file_calls"] == 2


def test_routing_after_sandbox_pass():
    """Verify route_after_test transitions to create_pr on PASS."""
    state: IncidentState = {
        "incident_id": "test-123",
        "service_name": "payment",
        "alert_summary": "500 spike",
        "status": "TESTING",
        "logs": "",
        "trace": "",
        "root_cause": "null ref",
        "candidate_patch": "patch code",
        "fixed_code": "code",
        "confidence": 0.9,
        "test_results": "OK",
        "sandbox_status": "PASS",
        "pr_url": "",
        "step_count": 5,
        "fix_attempts": 1,
        "token_usage": 500,
        "tool_calls_used": 2,
        "evidence_ids": [],
        "error": None,
    }
    assert route_after_test(state) == "create_pr"


def test_routing_after_sandbox_fail_retry():
    """Verify route_after_test transitions to fix when attempts < max."""
    state: IncidentState = {
        "incident_id": "test-123",
        "service_name": "payment",
        "alert_summary": "500 spike",
        "status": "TESTING",
        "logs": "",
        "trace": "",
        "root_cause": "null ref",
        "candidate_patch": "patch code",
        "fixed_code": "code",
        "confidence": 0.9,
        "test_results": "FAIL",
        "sandbox_status": "FAIL",
        "pr_url": "",
        "step_count": 5,
        "fix_attempts": 1,
        "token_usage": 500,
        "tool_calls_used": 2,
        "evidence_ids": [],
        "error": None,
    }
    assert route_after_test(state) == "fix"


def test_routing_after_sandbox_fail_exhausted():
    """Verify route_after_test fails closed when attempts >= max."""
    state: IncidentState = {
        "incident_id": "test-123",
        "service_name": "payment",
        "alert_summary": "500 spike",
        "status": "TESTING",
        "logs": "",
        "trace": "",
        "root_cause": "null ref",
        "candidate_patch": "patch code",
        "fixed_code": "code",
        "confidence": 0.9,
        "test_results": "FAIL",
        "sandbox_status": "FAIL",
        "pr_url": "",
        "step_count": 5,
        "fix_attempts": 3,
        "token_usage": 500,
        "tool_calls_used": 2,
        "evidence_ids": [],
        "error": None,
    }
    assert route_after_test(state) == "failed"
