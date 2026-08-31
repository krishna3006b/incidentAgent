from app.agent.context_builder import ContextPacket, EvidenceItem, packet_builder


def test_evidence_item_creation():
    """Verify EvidenceItem fields and scoring."""
    item = EvidenceItem(
        id="EVID-001",
        type="stack_trace",
        source="slack_webhook",
        reference="PaymentService.ts:42",
        content="NullPointerException at line 42",
        relevance_score=0.95,
    )
    assert item.id == "EVID-001"
    assert item.relevance_score == 0.95


def test_context_packet_markdown_rendering():
    """Verify ContextPacket formats structured markdown for LLM reasoning."""
    item1 = EvidenceItem(
        id="EVID-001",
        type="stack_trace",
        source="slack_webhook",
        reference="PaymentService.ts:42",
        content="NullPointerException at line 42",
        relevance_score=0.95,
    )
    item2 = EvidenceItem(
        id="EVID-002",
        type="historical",
        source="resolution_memory",
        reference="INC-100",
        content="Fixed null check in payment",
        relevance_score=0.85,
    )

    packet = ContextPacket(
        incident_id="inc-test-123",
        service_name="payment-service",
        severity="P1",
        error_summary="HTTP 500 error",
        stack_trace="trace",
        target_file="src/payment.ts",
        commit_sha="abc1234",
        knowledge_version="v1.0",
        production_evidence=[item1],
        historical_evidence=[item2],
    )

    md = packet.to_markdown()
    assert "INCIDENT CONTEXT PACKET" in md
    assert "EVID-001" in md
    assert "EVID-002" in md
    assert len(packet.all_evidence) == 2
    assert "incident_id" in packet.to_dashboard_json()


def test_context_builder_assemble_packet():
    """Verify packet_builder parses alert and builds structured packet."""
    packet = packet_builder.assemble_packet(
        incident_id="inc-test-456",
        service_name="order-service",
        alert_text="2026-08-31 [ERROR] order-service - TypeError in src/orders/processor.ts",
    )
    assert packet.incident_id == "inc-test-456"
    assert packet.service_name == "order-service"
    assert len(packet.production_evidence) >= 1
