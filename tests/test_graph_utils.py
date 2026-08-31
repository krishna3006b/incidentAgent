from app.agent.graph.utils import (
    _calculate_evidence_confidence,
    _detect_language_and_framework,
    find_and_read_target_code,
    initialize_llm,
)


def test_initialize_llm():
    """Verify LLM initialization."""
    llm = initialize_llm()
    assert llm is not None


def test_find_and_read_target_code():
    """Verify regex extraction of file path from alert string."""
    path, code = find_and_read_target_code("TypeError in src/app/api/checkout/route.ts at line 45")
    assert path == "src/app/api/checkout/route.ts"


def test_calculate_evidence_confidence():
    """Verify confidence score calculations."""
    conf = _calculate_evidence_confidence(
        alert_summary="TypeError in route.ts: Cannot read property 'id' of undefined",
        rel_path="src/app/api/route.ts",
        code_content="const user = req.body.user; return user.id;",
        root_cause="TypeError: Null pointer dereference in user object.",
    )
    assert 0.5 <= conf <= 1.0


def test_detect_language_and_framework():
    """Verify language and framework detection across Java, Python, Next.js, Express."""
    java_meta = _detect_language_and_framework(
        "Payment.java", "@RestController public class Payment {}"
    )
    assert java_meta["language"] == "Java"
    assert "Spring Boot" in java_meta["framework"]

    py_meta = _detect_language_and_framework(
        "main.py", "from fastapi import FastAPI\napp = FastAPI()"
    )
    assert py_meta["language"] == "Python"
    assert py_meta["framework"] == "FastAPI"

    next_meta = _detect_language_and_framework(
        "src/app/api/route.ts", "import { NextResponse } from 'next/server';"
    )
    assert "Next.js" in next_meta["framework"]

    express_meta = _detect_language_and_framework("routes.ts", "const router = express.Router();")
    assert "Express.js" in express_meta["framework"]

    generic_meta = _detect_language_and_framework("script.rb", "puts 'hello'")
    assert generic_meta["language"] == "RB"
