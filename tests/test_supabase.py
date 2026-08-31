from app.db.supabase import (
    create_incident,
    create_sandbox_run,
    get_incident_by_id,
    get_incidents,
    get_sandbox_run,
    search_knowledge_base,
    update_incident_status,
    update_sandbox_run,
)


def test_supabase_in_memory_crud():
    """Verify in-memory CRUD operations in offline mode."""
    # Create incident
    inc_data = {
        "id": "inc-test-999",
        "incident_number": 999,
        "title": "Out of memory error",
        "service_name": "worker-service",
        "severity": "P1",
        "status": "RECEIVED",
        "summary": "OOMKilled by Kubernetes",
    }
    created = create_incident(inc_data)
    assert created["id"] == "inc-test-999"

    # Get by ID (full and prefix)
    assert get_incident_by_id("inc-test-999") is not None
    assert get_incident_by_id("inc-test") is not None
    assert get_incident_by_id("nonexistent") is None

    # Get all incidents
    all_inc = get_incidents()
    assert len(all_inc) >= 2

    # Update status
    updated = update_incident_status("inc-test-999", "INVESTIGATING", {"confidence": 0.85})
    assert updated is not None
    assert updated["status"] == "INVESTIGATING"
    assert updated["confidence"] == 0.85

    # Sandbox runs CRUD
    run_data = {
        "id": "run-001-test",
        "incident_id": "inc-test-999",
        "status": "RUNNING",
        "verdict": "PENDING",
    }
    created_run = create_sandbox_run(run_data)
    assert created_run["id"] == "run-001-test"
    assert get_sandbox_run("run-001-test") is not None
    assert get_sandbox_run("nonexistent-run") is None

    updated_run = update_sandbox_run("run-001-test", {"verdict": "PASS", "status": "COMPLETED"})
    assert updated_run is not None
    assert updated_run["verdict"] == "PASS"

    # Search knowledge base offline returns empty list safely
    results = search_knowledge_base([0.1] * 384)
    assert results == []
