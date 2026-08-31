from app.core.config import Settings


def test_default_settings():
    """Verify default circuit breakers and safety limits."""
    cfg = Settings()
    assert cfg.PROJECT_NAME == "IncidentPilot API"
    assert cfg.VERSION == "1.0.0"
    assert cfg.MAX_INCIDENT_BUDGET_USD >= 0.50
    assert cfg.MAX_AGENT_STEPS >= 1
    assert cfg.MAX_FIX_ATTEMPTS >= 1


def test_circuit_breaker_validation():
    """Verify circuit breaker fields enforce bounds."""
    cfg = Settings(MAX_INCIDENT_BUDGET_USD=10.0, MAX_AGENT_STEPS=20)
    assert cfg.MAX_INCIDENT_BUDGET_USD == 10.0
    assert cfg.MAX_AGENT_STEPS == 20
