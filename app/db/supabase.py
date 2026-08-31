import logging
from typing import Any

from app.core.config import settings

try:
    from supabase import Client, create_client
except ImportError:
    create_client = None
    Client = None

logger = logging.getLogger(__name__)

supabase_client: Client | None = None

# In-memory storage for offline development and isolated test execution
_in_memory_incidents: dict[str, dict[str, Any]] = {
    "inc-001-test": {
        "id": "inc-001-test",
        "incident_number": 101,
        "title": "HTTP 500 spike in payment-service",
        "service_name": "payment-service",
        "severity": "P1",
        "status": "RECEIVED",
        "confidence": 0.0,
        "summary": "Simulated memory leak and HTTP 500 burst",
        "root_cause": "",
        "candidate_patch": "",
        "pr_url": "https://github.com/org/repo/pull/42",
        "created_at": "2026-08-31T00:00:00Z",
    }
}
_in_memory_sandbox_runs: dict[str, dict[str, Any]] = {}

if create_client and settings.SUPABASE_URL and settings.SUPABASE_KEY:
    try:
        supabase_client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
        logger.info("Connected to Supabase successfully.")
    except Exception as e:
        logger.warning(f"Failed to connect to Supabase: {e}. Falling back to in-memory store.")
        supabase_client = None
else:
    logger.info("SUPABASE_URL or SUPABASE_KEY not provided. Running in offline/mock mode.")
    supabase_client = None


def get_incidents() -> list[dict[str, Any]]:
    """Fetch all incidents from Supabase (or in-memory store if offline)."""
    if supabase_client:
        try:
            res = (
                supabase_client.table("incidents")
                .select("*")
                .order("created_at", desc=True)
                .execute()
            )
            return res.data if res.data else []
        except Exception as e:
            logger.warning(f"Supabase get_incidents failed: {e}. Falling back to in-memory store.")

    return list(_in_memory_incidents.values())


def get_incident_by_id(incident_id: str) -> dict[str, Any] | None:
    """Fetch a single incident by ID."""
    if supabase_client:
        try:
            if len(incident_id) < 32:
                all_res = supabase_client.table("incidents").select("id").execute()
                for i in all_res.data or []:
                    if i["id"].startswith(incident_id):
                        full_res = (
                            supabase_client.table("incidents")
                            .select("*")
                            .eq("id", i["id"])
                            .execute()
                        )
                        return full_res.data[0] if full_res.data else None
                return None
            else:
                res = supabase_client.table("incidents").select("*").eq("id", incident_id).execute()
                return res.data[0] if res.data else None
        except Exception as e:
            logger.warning(
                f"Supabase get_incident_by_id failed: {e}. Falling back to in-memory store."
            )

    if incident_id in _in_memory_incidents:
        return _in_memory_incidents[incident_id]
    for k, v in _in_memory_incidents.items():
        if k.startswith(incident_id):
            return v
    return None


def create_incident(data: dict[str, Any]) -> dict[str, Any]:
    """Create a new incident entry."""
    incident_id = data.get("id")
    if supabase_client:
        try:
            res = supabase_client.table("incidents").insert(data).execute()
            if res.data:
                return res.data[0]
        except Exception as e:
            logger.warning(f"Supabase create_incident failed: {e}. Storing in-memory.")

    if incident_id:
        _in_memory_incidents[incident_id] = data
    return data


def update_incident_status(
    incident_id: str, status: str, extra: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Update status and metadata for an incident."""
    update_data = {"status": status}
    if extra:
        update_data.update(extra)

    if supabase_client:
        try:
            res = (
                supabase_client.table("incidents")
                .update(update_data)
                .eq("id", incident_id)
                .execute()
            )
            if res.data:
                return res.data[0]
        except Exception as e:
            logger.warning(f"Supabase update_incident_status failed: {e}. Updating in-memory.")

    if incident_id in _in_memory_incidents:
        _in_memory_incidents[incident_id].update(update_data)
        return _in_memory_incidents[incident_id]
    return None


def create_sandbox_run(data: dict[str, Any]) -> dict[str, Any]:
    """Create a new sandbox execution record."""
    run_id = data.get("id")
    if supabase_client:
        try:
            res = supabase_client.table("sandbox_runs").insert(data).execute()
            if res.data:
                return res.data[0]
        except Exception as e:
            logger.warning(f"Supabase create_sandbox_run failed: {e}. Storing in-memory.")

    if run_id:
        _in_memory_sandbox_runs[run_id] = data
    return data


def get_sandbox_run(run_id: str) -> dict[str, Any] | None:
    """Fetch a single sandbox run by ID."""
    if supabase_client:
        try:
            res = supabase_client.table("sandbox_runs").select("*").eq("id", run_id).execute()
            return res.data[0] if res.data else None
        except Exception as e:
            logger.warning(f"Supabase get_sandbox_run failed: {e}. Checking in-memory.")

    return _in_memory_sandbox_runs.get(run_id)


def update_sandbox_run(run_id: str, update_data: dict[str, Any]) -> dict[str, Any] | None:
    """Update status and metadata for a sandbox run."""
    if supabase_client:
        try:
            res = (
                supabase_client.table("sandbox_runs").update(update_data).eq("id", run_id).execute()
            )
            if res.data:
                return res.data[0]
        except Exception as e:
            logger.warning(f"Supabase update_sandbox_run failed: {e}. Updating in-memory.")

    if run_id in _in_memory_sandbox_runs:
        _in_memory_sandbox_runs[run_id].update(update_data)
        return _in_memory_sandbox_runs[run_id]
    return None


def search_knowledge_base(
    query_embedding: list[float] | str, limit: int = 5, top_k: int | None = None
) -> list[dict[str, Any]]:
    """Search knowledge base using vector similarity."""
    actual_limit = top_k if top_k is not None else limit
    if isinstance(query_embedding, str):
        from app.services.embedding import generate_embeddings

        query_embedding = generate_embeddings([query_embedding])[0]

    if supabase_client:
        try:
            res = supabase_client.rpc(
                "match_code_embeddings",
                {"query_embedding": query_embedding, "match_count": actual_limit},
            ).execute()
            return res.data if res.data else []
        except Exception as e:
            logger.warning(f"Supabase search_knowledge_base failed: {e}")

    return []
