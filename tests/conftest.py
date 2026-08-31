import os
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

# Ensure test environment variables are set before app imports
os.environ["ENFORCE_WEBHOOK_SECRETS"] = "true"
os.environ["GITHUB_WEBHOOK_SECRET"] = "test_github_webhook_secret_32_characters"
os.environ["SLACK_SIGNING_SECRET"] = "test_slack_signing_secret_32_characters"
os.environ["GROQ_API_KEY"] = "mock_groq_api_key"
os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_KEY"] = ""
os.environ["TESTING"] = "true"

from app.main import app


@pytest.fixture(scope="session")
def client():
    """TestClient instance for API integration tests."""
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def mock_agent_orchestrator():
    """Mock async background tasks."""
    with patch("app.agent.graph.workflow.run_incident_orchestrator", return_value=None):
        yield


@pytest.fixture
def mock_groq_llm():
    """Mock Groq LLM API responses."""
    import json

    mock_response = MagicMock()
    mock_response.content = json.dumps(
        {
            "root_cause": "Null pointer dereference in order processor.",
            "confidence": 0.95,
            "evidence": ["EVID-1"],
        }
    )
    with patch("langchain_groq.ChatGroq.invoke", return_value=mock_response):
        yield mock_response
