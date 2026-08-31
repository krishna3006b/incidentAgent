from unittest.mock import patch

from app.agent.graph.workflow import orchestrator_graph, run_incident_orchestrator


def test_orchestrator_graph():
    """Verify LangGraph workflow compilation."""
    assert orchestrator_graph is not None


def test_run_incident_orchestrator():
    """Verify run_incident_orchestrator executes workflow state machine."""
    with patch("app.agent.graph.workflow.orchestrator_graph") as mock_graph:
        mock_graph.invoke.return_value = {
            "incident_id": "inc-orch-1",
            "service_name": "payment-service",
            "status": "PR_READY",
            "pr_url": "https://github.com/org/repo/pull/123",
            "step_count": 4,
            "fix_attempts": 1,
            "token_usage": 800,
            "tool_calls_used": 3,
            "evidence_ids": ["EVID-1"],
            "root_cause": "Null pointer",
            "fixed_code": "code",
            "error": None,
        }

        res = run_incident_orchestrator(
            incident_id="inc-orch-1",
            service_name="payment-service",
            summary="HTTP 500 in payment",
        )
        assert res is not None
        assert res["status"] == "PR_READY"
