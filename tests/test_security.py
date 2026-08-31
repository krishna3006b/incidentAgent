import hashlib
import hmac
import json
import time

from fastapi.testclient import TestClient


def test_slack_webhook_missing_signature_rejected(client: TestClient):
    """Verify Slack webhook without signature header is rejected with 401."""
    response = client.post("/api/v1/webhooks/slack", json={"text": "Alert test"})
    assert response.status_code == 401
    assert "Missing Slack Signature" in response.json()["error"]


def test_slack_webhook_expired_timestamp_rejected(client: TestClient):
    """Verify Slack webhook with expired timestamp (> 5 min) is rejected."""
    old_timestamp = str(int(time.time()) - 400)
    response = client.post(
        "/api/v1/webhooks/slack",
        data="text=test",
        headers={
            "X-Slack-Signature": "v0=invalid_sig",
            "X-Slack-Request-Timestamp": old_timestamp,
            "Content-Type": "application/x-www-form-urlencoded",
        },
    )
    assert response.status_code == 401
    assert "Request too old" in response.json()["error"]


def test_slack_webhook_valid_signature_accepted(client: TestClient):
    """Verify valid HMAC-SHA256 Slack signature is processed."""
    secret = "test_slack_signing_secret_32_characters"
    now_ts = str(int(time.time()))
    payload_body = json.dumps({"text": "🚨 HTTP 500 error in auth-service"})

    sig_basestring = f"v0:{now_ts}:{payload_body}"
    valid_sig = (
        "v0=" + hmac.new(secret.encode(), sig_basestring.encode(), hashlib.sha256).hexdigest()
    )

    response = client.post(
        "/api/v1/webhooks/slack",
        content=payload_body.encode("utf-8"),
        headers={
            "X-Slack-Signature": valid_sig,
            "X-Slack-Request-Timestamp": now_ts,
            "Content-Type": "application/json",
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "OK"


def test_github_webhook_invalid_signature_rejected(client: TestClient):
    """Verify GitHub webhook with invalid signature is rejected with 401."""
    response = client.post(
        "/api/v1/webhooks/github",
        json={"action": "created"},
        headers={"X-Hub-Signature-256": "sha256=invalid_hash"},
    )
    assert response.status_code == 401


def test_github_webhook_valid_signature_accepted(client: TestClient):
    """Verify GitHub webhook with valid HMAC signature is processed."""
    secret = "test_github_webhook_secret_32_characters"
    payload = json.dumps(
        {
            "action": "closed",
            "pull_request": {"merged": True, "html_url": "https://github.com/org/repo/pull/42"},
        }
    )
    signature = (
        "sha256=" + hmac.new(secret.encode(), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    )

    response = client.post(
        "/api/v1/webhooks/github",
        content=payload.encode("utf-8"),
        headers={"X-Hub-Signature-256": signature, "Content-Type": "application/json"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "OK"


def test_sandbox_webhook_unauthorized_rejected(client: TestClient):
    """Verify sandbox callback without valid secret is rejected."""
    payload = {"incident_id": "inc-001-test", "verdict": "PASS"}
    response = client.post(
        "/api/v1/webhooks/sandbox-result",
        json=payload,
        headers={"X-Sandbox-Secret": "wrong_secret"},
    )
    assert response.status_code == 401


def test_sandbox_webhook_valid_secret_accepted(client: TestClient):
    """Verify sandbox callback with valid secret is accepted."""
    secret = "test_github_webhook_secret_32_characters"
    payload = {
        "incident_id": "inc-001-test",
        "verdict": "PASS",
        "run_url": "https://github.com/org/repo/actions/runs/123",
    }
    response = client.post(
        "/api/v1/webhooks/sandbox-result", json=payload, headers={"X-Sandbox-Secret": secret}
    )
    assert response.status_code == 200
    assert response.json()["verdict"] == "PASS"
