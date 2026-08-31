from unittest.mock import MagicMock, patch

from app.agent.graph.nodes.remediation import node_fix
from app.agent.graph.nodes.verification import node_test
from app.agent.graph.states import IncidentState


def test_node_fix_llm_code_fences():
    """Verify node_fix extracts code from markdown fences."""
    state: IncidentState = {
        "incident_id": "inc-fix-1",
        "service_name": "checkout-service",
        "alert_summary": "TypeError in src/checkout.ts",
        "status": "INVESTIGATING",
        "logs": "Error log context",
        "trace": "",
        "root_cause": "Unchecked property dereference",
        "candidate_patch": "",
        "fixed_code": "",
        "confidence": 0.9,
        "test_results": "",
        "sandbox_status": "",
        "pr_url": "",
        "step_count": 2,
        "fix_attempts": 0,
        "token_usage": 0,
        "tool_calls_used": 0,
        "evidence_ids": ["EVID-1"],
        "error": None,
    }

    mock_llm_resp = MagicMock()
    mock_llm_resp.content = "```typescript\nexport function safeCheckout(req: any) {\n  return req?.body?.id ?? null;\n}\n```"

    with (
        patch("app.agent.graph.nodes.remediation.initialize_llm") as mock_init,
        patch(
            "app.agent.graph.nodes.remediation.find_and_read_target_code",
            return_value=("src/checkout.ts", "const raw = 1;"),
        ),
    ):
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = mock_llm_resp
        mock_init.return_value = mock_llm

        res = node_fix(state)
        assert res["status"] in ["PATCH_GENERATED", "FIXING"]
        assert "safeCheckout" in res["fixed_code"]


def test_node_test_syntax_validation():
    """Verify node_test performs static syntax validation."""
    valid_patch = (
        "import { NextResponse } from 'next/server';\n"
        "export async function POST(req: Request) {\n"
        "  const body = await req.json();\n"
        "  return NextResponse.json({ id: body?.user?.id ?? null });\n"
        "}"
    )
    state: IncidentState = {
        "incident_id": "inc-test-val-1",
        "service_name": "checkout-service",
        "alert_summary": "TypeError in src/checkout.ts",
        "status": "FIXING",
        "logs": "Error log",
        "trace": "",
        "root_cause": "Null ref",
        "candidate_patch": valid_patch,
        "fixed_code": valid_patch,
        "confidence": 0.95,
        "test_results": "",
        "sandbox_status": "",
        "pr_url": "",
        "step_count": 3,
        "fix_attempts": 1,
        "token_usage": 0,
        "tool_calls_used": 0,
        "evidence_ids": [],
        "error": None,
    }

    res = node_test(state)
    assert res["status"] == "TESTING"
    assert "test_results" in res
