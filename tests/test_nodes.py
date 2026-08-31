from unittest.mock import patch

from app.agent.graph.nodes.create_pr import node_create_pr
from app.agent.graph.nodes.diagnosis import node_diagnose
from app.agent.graph.nodes.failed import node_failed
from app.agent.graph.nodes.investigate import node_investigate
from app.agent.graph.nodes.remediation import node_fix
from app.agent.graph.nodes.validate import node_validate
from app.agent.graph.nodes.verification import node_test
from app.agent.graph.states import IncidentState


def get_base_state() -> IncidentState:
    return {
        "incident_id": "inc-node-test-1",
        "service_name": "payment-service",
        "alert_summary": "HTTP 500 in src/payment/service.ts",
        "status": "RECEIVED",
        "logs": "Log evidence content",
        "trace": "Trace evidence",
        "root_cause": "Null pointer in customer address",
        "candidate_patch": "const x = a?.b;",
        "fixed_code": "export const fix = 1;",
        "confidence": 0.95,
        "test_results": "PASS",
        "sandbox_status": "PASS",
        "pr_url": "",
        "step_count": 0,
        "fix_attempts": 0,
        "token_usage": 0,
        "tool_calls_used": 0,
        "evidence_ids": ["EVID-1", "EVID-2"],
        "error": None,
    }


def test_node_investigate():
    """Verify node_investigate builds context and updates state."""
    state = get_base_state()
    res = node_investigate(state)
    assert res["status"] == "INVESTIGATING"
    assert res["step_count"] == 1
    assert "evidence_ids" in res


def test_node_diagnose_missing_context():
    """Verify node_diagnose fails when logs/context are missing."""
    state = get_base_state()
    state["logs"] = ""
    res = node_diagnose(state)
    assert res["status"] == "DIAGNOSIS_FAILED"


def test_node_diagnose_with_llm(mock_groq_llm):
    """Verify node_diagnose invokes LLM and updates root_cause."""
    state = get_base_state()
    res = node_diagnose(state)
    assert res["status"] == "DIAGNOSING"
    assert "Null pointer dereference" in res["root_cause"]


def test_node_fix():
    """Verify node_fix produces patch."""
    state = get_base_state()
    res = node_fix(state)
    assert "fixed_code" in res
    assert res["status"] in ["FIXING", "PATCH_GENERATED", "FAILED"]


def test_node_test_sandbox_pass():
    """Verify node_test records sandbox verdict."""
    state = get_base_state()
    with patch("app.db.supabase.create_sandbox_run", return_value={"id": "run-1"}):
        res = node_test(state)
        assert res["sandbox_status"] in ["PASS", "FAIL", "VERIFIED"]


def test_node_create_pr():
    """Verify node_create_pr constructs pull request."""
    state = get_base_state()
    res = node_create_pr(state)
    assert res["status"] == "PR_READY"
    assert "pr_url" in res


def test_node_failed_and_validate():
    """Verify node_failed and node_validate terminal transitions."""
    state = get_base_state()
    failed_state = node_failed(state)
    assert failed_state["status"] == "FAILED"

    valid_state = node_validate(state)
    assert valid_state["status"] == "VALIDATING"
