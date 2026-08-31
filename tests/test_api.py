from fastapi.testclient import TestClient


def test_health_check_endpoints(client: TestClient):
    """Verify /health and /api/v1/health return 200 with structured readiness payload."""
    for endpoint in ["/health", "/api/v1/health"]:
        response = client.get(endpoint)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "uptime_seconds" in data
        assert "environment" in data


def test_metrics_endpoint(client: TestClient):
    """Verify /metrics returns operational metrics."""
    response = client.get("/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "total_incidents_handled" in data
    assert "uptime_seconds" in data


def test_list_incidents(client: TestClient):
    """Verify /api/v1/incidents lists active incidents."""
    response = client.get("/api/v1/incidents")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert data[0]["id"] == "inc-001-test"


def test_get_incident_by_id_success(client: TestClient):
    """Verify fetching existing incident by UUID."""
    response = client.get("/api/v1/incidents/inc-001-test")
    assert response.status_code == 200
    assert response.json()["service_name"] == "payment-service"


def test_get_incident_by_id_not_found(client: TestClient):
    """Verify 404 response for nonexistent incident."""
    response = client.get("/api/v1/incidents/nonexistent-uuid")
    assert response.status_code == 404
    assert response.json()["error"] == "Incident not found"


def test_trigger_alert_accepted(client: TestClient):
    """Verify POST /api/v1/alerts ingests alert and returns 202 ACCEPTED."""
    payload = {
        "service_name": "checkout-service",
        "summary": "Database connection pool exhausted",
        "severity": "P1",
        "environment": "production",
    }
    response = client.post("/api/v1/alerts", json=payload)
    assert response.status_code == 202
    data = response.json()
    assert data["status"] == "ACCEPTED"
    assert "incident_id" in data


def test_trigger_alert_validation_error(client: TestClient):
    """Verify 422 error on invalid payload."""
    payload = {"service_name": ""}
    response = client.post("/api/v1/alerts", json=payload)
    assert response.status_code == 422


def test_get_knowledge_stats(client: TestClient):
    """Verify /api/v1/knowledge/stats returns repo manifest info."""
    response = client.get("/api/v1/knowledge/stats")
    assert response.status_code == 200
    data = response.json()
    assert "repository" in data
    assert "status" in data


def test_get_incident_evidence(client: TestClient):
    """Verify /api/v1/incidents/{id}/evidence returns evidence payload."""
    response = client.get("/api/v1/incidents/inc-001-test/evidence")
    assert response.status_code == 200
    assert "evidence" in response.json()


def test_slack_url_verification_challenge(client: TestClient):
    """Verify Slack URL verification challenge response."""
    import hashlib
    import hmac
    import json
    import time

    secret = "test_slack_signing_secret_32_characters"
    now_ts = str(int(time.time()))
    payload = json.dumps({"challenge": "challenge_token_xyz123"})
    sig = (
        "v0="
        + hmac.new(secret.encode(), f"v0:{now_ts}:{payload}".encode(), hashlib.sha256).hexdigest()
    )

    response = client.post(
        "/api/v1/webhooks/slack",
        content=payload.encode("utf-8"),
        headers={
            "X-Slack-Signature": sig,
            "X-Slack-Request-Timestamp": now_ts,
            "Content-Type": "application/json",
        },
    )
    assert response.status_code == 200
    assert response.json() == {"challenge": "challenge_token_xyz123"}


def test_slack_system_event_ignored(client: TestClient):
    """Verify Slack system event (bot_add) is ignored gracefully."""
    import hashlib
    import hmac
    import json
    import time

    secret = "test_slack_signing_secret_32_characters"
    now_ts = str(int(time.time()))
    payload = json.dumps({"event": {"subtype": "bot_add", "text": "bot joined"}})
    sig = (
        "v0="
        + hmac.new(secret.encode(), f"v0:{now_ts}:{payload}".encode(), hashlib.sha256).hexdigest()
    )

    response = client.post(
        "/api/v1/webhooks/slack",
        content=payload.encode("utf-8"),
        headers={
            "X-Slack-Signature": sig,
            "X-Slack-Request-Timestamp": now_ts,
            "Content-Type": "application/json",
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "IGNORED"
