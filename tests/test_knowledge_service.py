from app.agent.knowledge_service import knowledge_service


def test_get_manifest_fallback():
    """Verify get_manifest returns structured default manifest in offline mode."""
    manifest = knowledge_service.get_manifest("test-repo")
    assert manifest["name"] == "test-repo"
    assert manifest["status"] == "Not Indexed"
    assert "symbol_count" in manifest
    assert "embedding_count" in manifest


def test_search_code_offline():
    """Verify search_code returns empty list safely when database is not connected."""
    results = knowledge_service.search_code("Null pointer in service", repo_id="test-repo")
    assert results == []


def test_get_symbol_offline():
    """Verify get_symbol returns None safely in offline mode."""
    sym = knowledge_service.get_symbol("PaymentService", repo_id="test-repo")
    assert sym is None


def test_get_dependencies_offline():
    """Verify get_dependencies returns empty list in offline mode."""
    deps = knowledge_service.get_dependencies("PaymentService", repo_id="test-repo")
    assert deps == []


def test_get_historical_incident_memory():
    """Verify historical resolution matching from past incidents."""
    resolutions = knowledge_service.get_historical_incident_memory("HTTP 500 spike")
    assert isinstance(resolutions, list)
