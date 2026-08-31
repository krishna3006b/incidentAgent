import asyncio
import hashlib
import hmac
import json
import os
import time
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from app.agent.graph.workflow import run_incident_orchestrator
from app.agent.knowledge_service import knowledge_service
from app.core.config import settings
from app.core.logging import setup_logging
from app.db.supabase import (
    create_incident,
    get_incident_by_id,
    get_incidents,
    supabase_client,
    update_incident_status,
)

# Initialize application logger
logger = setup_logging(json_format=settings.LOG_JSON_FORMAT, log_level=settings.LOG_LEVEL)
START_TIME = time.time()

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="IncidentPilot Autonomous AI Production Investigation & Remediation API",
    docs_url="/docs",
    redoc_url="/redoc",
)

allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "")
if allowed_origins_env:
    origins = [origin.strip() for origin in allowed_origins_env.split(",") if origin.strip()]
else:
    origins = [
        "http://localhost:3000",
        "https://incident-pilot-dashboard.vercel.app",
        "https://incident-pilot.vercel.app",
    ]

# Enable CORS for Next.js Dashboard
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# Global Exception Handlers
# ============================================================


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(f"Unhandled exception during request to {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "detail": "An unexpected error occurred during request processing.",
            "status_code": 500,
            "timestamp": datetime.now(UTC).isoformat(),
        },
    )


# ============================================================
# Request & Response Schemas
# ============================================================


class AlertPayload(BaseModel):
    service_name: str = Field(
        ..., min_length=1, max_length=100, description="Target service reporting alert"
    )
    summary: str = Field(
        ..., min_length=3, max_length=2000, description="Error or stacktrace summary"
    )
    severity: str = Field(default="P1", description="Incident severity level (P1, P2, P3)")
    environment: str = Field(
        default="production", description="Environment tier (production, staging)"
    )


class SandboxResultPayload(BaseModel):
    incident_id: str = Field(..., description="Target incident UUID")
    sandbox_run_id: str | None = Field(None, description="GitHub actions run identifier")
    verdict: str = Field(default="UNKNOWN", description="PASS, FAIL, or SYSTEM_ERROR")
    run_url: str | None = Field(default="", description="URL to GitHub actions verification log")


# ============================================================
# Health & Metrics Endpoints
# ============================================================


@app.get("/health", tags=["Monitoring"])
@app.get("/api/v1/health", tags=["Monitoring"])
def health_check() -> dict[str, Any]:
    """
    Comprehensive system health and readiness check.
    """
    uptime_seconds = int(time.time() - START_TIME)
    db_connected = supabase_client is not None
    return {
        "status": "healthy",
        "version": settings.VERSION,
        "project": settings.PROJECT_NAME,
        "environment": settings.ENVIRONMENT,
        "uptime_seconds": uptime_seconds,
        "database_connected": db_connected,
        "timestamp": datetime.now(UTC).isoformat(),
    }


@app.get("/metrics", tags=["Monitoring"])
@app.get("/api/v1/metrics", tags=["Monitoring"])
def get_metrics() -> dict[str, Any]:
    """
    Operational metrics and pipeline telemetry.
    """
    try:
        incidents = get_incidents()
        total = len(incidents)
        resolved = sum(1 for i in incidents if i.get("status") == "RESOLVED")
        investigating = sum(
            1
            for i in incidents
            if i.get("status") in ["RECEIVED", "INVESTIGATING", "GENERATING_PATCH"]
        )
    except Exception:
        total, resolved, investigating = 0, 0, 0

    return {
        "total_incidents_handled": total,
        "resolved_incidents": resolved,
        "active_investigations": investigating,
        "uptime_seconds": int(time.time() - START_TIME),
        "circuit_breaker_max_budget_usd": settings.MAX_INCIDENT_BUDGET_USD,
    }


# ============================================================
# Incident CRUD & Live Stream
# ============================================================


@app.get("/api/v1/incidents", tags=["Incidents"])
def list_incidents() -> list[dict[str, Any]]:
    """Fetch list of all production incidents."""
    return get_incidents()


@app.get("/api/v1/incidents/stream_all", tags=["Incidents"])
async def stream_all_incidents() -> StreamingResponse:
    """SSE streaming endpoint for all incidents."""

    async def event_generator():
        last_data = None
        while True:
            current_data = get_incidents()
            if current_data != last_data:
                yield f"data: {json.dumps(current_data)}\n\n"
                last_data = current_data
            await asyncio.sleep(2)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.get("/api/v1/incidents/{incident_id}", tags=["Incidents"])
def get_incident(incident_id: str) -> dict[str, Any]:
    """Fetch detailed record for a specific incident."""
    inc = get_incident_by_id(incident_id)
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    return inc


@app.get("/api/v1/incidents/{incident_id}/evidence", tags=["Incidents"])
def get_incident_evidence(incident_id: str) -> dict[str, Any]:
    """Returns the ranked evidence trail for a specific incident."""
    if supabase_client:
        try:
            res = (
                supabase_client.table("evidence")
                .select("*")
                .eq("incident_id", incident_id)
                .order("relevance_score", desc=True)
                .execute()
            )
            if res.data:
                return {"incident_id": incident_id, "evidence": res.data}
        except Exception as e:
            logger.warning(f"Error fetching evidence for incident {incident_id}: {e}")

    return {"incident_id": incident_id, "evidence": []}


@app.get("/api/v1/incidents/{incident_id}/stream", tags=["Incidents"])
async def stream_incident_updates(incident_id: str) -> StreamingResponse:
    """SSE streaming endpoint for live incident state transitions."""

    async def event_generator():
        last_state_json = None
        while True:
            inc = get_incident_by_id(incident_id)
            if inc:
                current_state_json = json.dumps(inc)
                if current_state_json != last_state_json:
                    yield f"data: {current_state_json}\n\n"
                    last_state_json = current_state_json

                if inc.get("status") in ["RESOLVED", "CHANGES_REQUESTED", "FAILED"]:
                    break

            await asyncio.sleep(1.5)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ============================================================
# Alert Ingestion & Agent Dispatch
# ============================================================


@app.post("/api/v1/alerts", status_code=status.HTTP_202_ACCEPTED, tags=["Alerts"])
def trigger_alert(payload: AlertPayload, background_tasks: BackgroundTasks) -> dict[str, Any]:
    """
    Ingest a production alert. Stores initial state and dispatches the LangGraph orchestrator.
    """
    incident_id = str(uuid.uuid4())
    inc_num = 100 + len(get_incidents())
    incident_record = {
        "id": incident_id,
        "incident_number": inc_num,
        "title": f"{payload.summary} in {payload.service_name}"[:80],
        "service_name": payload.service_name,
        "severity": payload.severity,
        "status": "RECEIVED",
        "confidence": 0.0,
        "summary": payload.summary,
        "root_cause": "",
        "candidate_patch": "",
        "pr_url": "",
        "created_at": datetime.now(UTC).isoformat(),
    }

    create_incident(incident_record)
    logger.info(f"Created incident {incident_id} for service {payload.service_name}")

    background_tasks.add_task(
        run_incident_orchestrator,
        incident_id,
        payload.service_name,
        payload.summary,
    )

    return {
        "status": "ACCEPTED",
        "incident_id": incident_id,
        "message": f"Agent dispatched for {payload.service_name}",
    }


# ============================================================
# Webhooks (Slack, GitHub, Sandbox)
# ============================================================


@app.post("/api/v1/webhooks/slack", tags=["Webhooks"])
async def handle_slack_webhook(
    request: Request, background_tasks: BackgroundTasks
) -> dict[str, Any]:
    """
    Parses Slack webhooks and launches the investigation agent.
    """
    raw_bytes = await request.body()

    if settings.ENFORCE_WEBHOOK_SECRETS:
        slack_signature = request.headers.get("X-Slack-Signature")
        slack_timestamp = request.headers.get("X-Slack-Request-Timestamp")

        if not slack_signature or not slack_timestamp:
            logger.warning("Rejected unauthorized Slack webhook request: missing headers")
            raise HTTPException(status_code=401, detail="Unauthorized: Missing Slack Signature")

        try:
            if abs(time.time() - int(slack_timestamp)) > 60 * 5:
                raise HTTPException(status_code=401, detail="Unauthorized: Request too old")
        except ValueError:
            raise HTTPException(status_code=401, detail="Unauthorized: Invalid Timestamp") from None

        slack_secret = settings.SLACK_SIGNING_SECRET or os.getenv("SLACK_SIGNING_SECRET", "")
        if not slack_secret:
            logger.error("SLACK_SIGNING_SECRET is not configured on the server")
            raise HTTPException(status_code=500, detail="Server configuration error")

        sig_basestring = f"v0:{slack_timestamp}:{raw_bytes.decode('utf-8')}"
        my_signature = (
            "v0="
            + hmac.new(
                slack_secret.encode(),
                sig_basestring.encode(),
                hashlib.sha256,
            ).hexdigest()
        )

        if not hmac.compare_digest(my_signature, slack_signature):
            logger.warning("Rejected unauthorized Slack webhook request: Invalid HMAC")
            raise HTTPException(status_code=401, detail="Unauthorized: Invalid Slack Signature")

    body: dict[str, Any] = {}
    content_type = request.headers.get("content-type", "")

    try:
        if "application/json" in content_type:
            body = await request.json()
        else:
            form = await request.form()
            body = dict(form)
    except Exception:
        try:
            body = json.loads(raw_bytes.decode("utf-8"))
        except Exception:
            body = {"text": raw_bytes.decode("utf-8", errors="ignore")}

    if "challenge" in body:
        return {"challenge": body["challenge"]}

    event_data = body.get("event", {}) if isinstance(body.get("event"), dict) else {}
    subtype = event_data.get("subtype")
    if subtype in ["bot_add", "channel_join", "channel_leave", "group_join"]:
        return {"status": "IGNORED", "reason": f"System event {subtype}"}

    text = str(event_data.get("text") or body.get("text") or "")
    if not text or "invite" in text.lower() or "added an integration" in text.lower():
        return {"status": "IGNORED", "reason": "Non-incident message"}

    service_name = "unknown-service"
    for word in text.lower().split():
        if "-service" in word or "-system" in word:
            service_name = word.strip("*:.()")
            break

    incident_id = str(uuid.uuid4())
    inc_num = 100 + len(get_incidents())
    clean_title = text.replace("*", "").split("\n")[0].strip()[:80] or f"Alert in {service_name}"

    incident_record = {
        "id": incident_id,
        "incident_number": inc_num,
        "title": clean_title,
        "service_name": service_name,
        "severity": "P1",
        "status": "RECEIVED",
        "confidence": 0.0,
        "summary": text,
        "root_cause": "",
        "candidate_patch": "",
        "pr_url": "",
        "created_at": datetime.now(UTC).isoformat(),
    }

    create_incident(incident_record)
    background_tasks.add_task(run_incident_orchestrator, incident_id, service_name, text)

    return {
        "status": "OK",
        "incident_id": incident_id,
        "message": "Slack alert parsed and AI Agent dispatched.",
    }


@app.post("/api/v1/webhooks/github", tags=["Webhooks"])
async def handle_github_webhook(request: Request) -> dict[str, Any]:
    """
    Listens for GitHub pull_request and review comment events.
    """
    raw_bytes = await request.body()

    if settings.ENFORCE_WEBHOOK_SECRETS:
        github_signature = request.headers.get("X-Hub-Signature-256")
        if not github_signature:
            logger.warning("Rejected unauthorized GitHub webhook request: missing signature")
            raise HTTPException(status_code=401, detail="Unauthorized: Missing GitHub Signature")

        github_secret = settings.GITHUB_WEBHOOK_SECRET or os.getenv("GITHUB_WEBHOOK_SECRET", "")
        if not github_secret:
            logger.error("GITHUB_WEBHOOK_SECRET is not configured on the server")
            raise HTTPException(status_code=500, detail="Server configuration error")

        expected_signature = (
            "sha256="
            + hmac.new(
                github_secret.encode(),
                raw_bytes,
                hashlib.sha256,
            ).hexdigest()
        )

        if not hmac.compare_digest(expected_signature, github_signature):
            logger.warning("Rejected unauthorized GitHub webhook request: Invalid HMAC")
            raise HTTPException(status_code=401, detail="Unauthorized: Invalid GitHub Signature")

    try:
        body = json.loads(raw_bytes.decode("utf-8"))
    except Exception:
        body = {}

    action = body.get("action")

    # Handle PR Comments (Verified Human Feedback)
    if action == "created" and "comment" in body:
        pr_url = None
        if "pull_request" in body:
            pr_url = body["pull_request"].get("html_url")
        elif "issue" in body and "pull_request" in body["issue"]:
            pr_url = body["issue"]["pull_request"].get("html_url")

        if pr_url:
            comment_body = body["comment"].get("body", "")
            incidents = get_incidents()
            matched = next((inc for inc in incidents if inc.get("pr_url") == pr_url), None)
            if matched:
                update_incident_status(matched["id"], "CHANGES_REQUESTED")
                logger.info(f"Verified Human Feedback for incident {matched['id']}: {comment_body}")

    # Handle PR Merge -> Set Status to RESOLVED
    elif action == "closed" and body.get("pull_request", {}).get("merged") is True:
        pr_url = body["pull_request"].get("html_url")
        incidents = get_incidents()
        matched = next((inc for inc in incidents if inc.get("pr_url") == pr_url), None)
        if matched:
            update_incident_status(matched["id"], "RESOLVED")
            logger.info(f"PR Merged: Incident {matched['id']} resolved.")

    return {"status": "OK"}


@app.post("/api/v1/webhooks/sandbox-result", tags=["Webhooks"])
async def handle_sandbox_result(request: Request, payload: SandboxResultPayload) -> dict[str, Any]:
    """
    Callback endpoint for GitHub Actions sandbox verification workflow.
    """
    secret = request.headers.get("X-Sandbox-Secret")
    expected_secret = settings.GITHUB_WEBHOOK_SECRET or os.getenv("GITHUB_WEBHOOK_SECRET", "")

    if settings.ENFORCE_WEBHOOK_SECRETS and (not expected_secret or secret != expected_secret):
        logger.warning("Rejected unauthorized sandbox webhook callback")
        raise HTTPException(status_code=401, detail="Unauthorized")

    logger.info(f"Sandbox result for incident {payload.incident_id}: verdict={payload.verdict}")

    if payload.sandbox_run_id:
        from app.db.supabase import get_sandbox_run, update_sandbox_run

        run_record = get_sandbox_run(payload.sandbox_run_id)
        if run_record:
            update_sandbox_run(
                payload.sandbox_run_id,
                {
                    "status": payload.verdict,
                    "verdict": payload.verdict,
                    "run_url": payload.run_url,
                    "completed_at": datetime.now(UTC).isoformat(),
                },
            )

    return {"status": "OK", "verdict": payload.verdict}


@app.get("/api/v1/knowledge/stats", tags=["Knowledge"])
def get_knowledge_stats() -> dict[str, Any]:
    """Returns repository knowledge index statistics."""
    manifest = knowledge_service.get_manifest()
    return {
        "repository": manifest.get("name", "unknown"),
        "language": manifest.get("language", "Unknown"),
        "framework": manifest.get("framework", "Unknown"),
        "last_indexed_sha": manifest.get("last_indexed_sha"),
        "symbol_count": manifest.get("symbol_count", 0),
        "embedding_count": manifest.get("embedding_count", 0),
        "status": manifest.get("status", "Not Indexed"),
        "knowledge_version": manifest.get("last_indexed_sha", "not-indexed")[:8]
        if manifest.get("last_indexed_sha")
        else "not-indexed",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
