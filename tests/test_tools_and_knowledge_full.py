from unittest.mock import MagicMock, patch

from app.agent.knowledge_service import RepositoryKnowledgeService
from app.agent.tools import create_github_pr


def test_create_github_pr_api_dispatch():
    """Verify create_github_pr API path when GitHub token is provided."""
    with (
        patch("os.getenv") as mock_env,
        patch("httpx.post") as mock_post,
        patch("httpx.get") as mock_get,
    ):
        mock_env.side_effect = lambda k, default="": (
            "mock_token" if k == "GITHUB_TOKEN" else "owner/repo"
        )

        mock_repo_resp = MagicMock()
        mock_repo_resp.status_code = 200
        mock_repo_resp.json.return_value = {"object": {"sha": "base123"}}
        mock_get.return_value = mock_repo_resp

        mock_ref_resp = MagicMock()
        mock_ref_resp.status_code = 201
        mock_post.return_value = mock_ref_resp

        res = create_github_pr.invoke(
            {
                "title": "Fix crash",
                "body": "PR description",
                "target_file": "src/app.ts",
                "patch": "const a = 1;",
            }
        )
        assert res is not None


def test_knowledge_service_with_mocked_supabase():
    """Verify knowledge service methods with active Supabase client mocks."""
    mock_supabase = MagicMock()
    mock_supabase.table.return_value.select.return_value.eq.return_value.limit.return_value.execute.return_value.data = [
        {"id": "sym-1", "symbol_name": "processOrder", "repository_id": "repo-1"}
    ]
    mock_supabase.table.return_value.select.return_value.eq.return_value.execute.return_value.data = [
        {"id": "edge-1", "source_symbol_id": "sym-1", "target_symbol_id": "sym-2"}
    ]
    mock_supabase.table.return_value.select.return_value.limit.return_value.execute.return_value.data = [
        {"id": "kb-1", "title": "Payment Runbook", "content": "Restart worker"}
    ]

    with patch("app.agent.knowledge_service.supabase_client", mock_supabase):
        ks = RepositoryKnowledgeService()
        sym = ks.get_symbol("processOrder", repo_id="repo-1")
        assert sym is not None
        assert sym["id"] == "sym-1"

        deps = ks.get_dependencies("processOrder", repo_id="repo-1")
        assert len(deps) >= 1

        dependents = ks.get_dependents("processOrder", repo_id="repo-1")
        assert len(dependents) >= 1

        runbooks = ks.get_runbook_entries("payment-service")
        assert len(runbooks) >= 1
