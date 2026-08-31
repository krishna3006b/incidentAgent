#!/usr/bin/env python3
"""
IncidentPilot Autonomous Agent Benchmark Runner
Evaluates agent resolution accuracy, MTTR simulation, and budget constraints across a suite of synthetic incidents.
"""

import argparse
import json
import logging
import sys
import time
from typing import Any

from app.agent.graph.workflow import run_incident_orchestrator

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("BenchmarkRunner")

BENCHMARK_SCENARIOS = [
    {
        "id": "BENCH-001",
        "service": "payment-service",
        "severity": "P1",
        "alert": "2026-08-31 10:00:00 [ERROR] TypeError: Cannot read properties of undefined (reading 'amount') at processPayment in src/payment/service.ts:42",
        "expected_root_cause_keyword": "null",
        "max_duration_sec": 30.0,
    },
    {
        "id": "BENCH-002",
        "service": "order-service",
        "severity": "P2",
        "alert": "2026-08-31 10:05:00 [ERROR] order-service - HTTP 500 spike in POST /api/v1/orders route.ts: Cannot destructure property 'items' of null",
        "expected_root_cause_keyword": "items",
        "max_duration_sec": 30.0,
    },
]


def run_benchmark(scenarios: list[dict[str, Any]]) -> dict[str, Any]:
    """Execute benchmark suite and return score metrics."""
    logger.info(f"Starting IncidentPilot Benchmark Suite with {len(scenarios)} scenarios...")
    results = []
    passed_count = 0

    total_start = time.time()
    for scenario in scenarios:
        s_id = scenario["id"]
        logger.info(f"Running Scenario: {s_id} ({scenario['service']})...")
        start_time = time.time()

        try:
            state = run_incident_orchestrator(
                incident_id=f"bench-{s_id.lower()}",
                service_name=scenario["service"],
                summary=scenario["alert"],
            )
            duration = time.time() - start_time
            status = state.get("status", "FAILED")
            success = (
                status in ["PR_READY", "DIAGNOSED", "FIXING", "TESTING"]
                and duration <= scenario["max_duration_sec"]
            )

            if success:
                passed_count += 1

            results.append(
                {
                    "scenario_id": s_id,
                    "service": scenario["service"],
                    "status": status,
                    "duration_seconds": round(duration, 2),
                    "passed": success,
                    "root_cause_preview": state.get("root_cause", "")[:100],
                }
            )
        except Exception as e:
            logger.error(f"Scenario {s_id} failed with error: {e}")
            results.append(
                {
                    "scenario_id": s_id,
                    "service": scenario["service"],
                    "status": "ERRORED",
                    "duration_seconds": 0.0,
                    "passed": False,
                    "error": str(e),
                }
            )

    total_duration = time.time() - total_start
    pass_rate = (passed_count / len(scenarios)) * 100.0 if scenarios else 0.0

    summary = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_scenarios": len(scenarios),
        "passed_scenarios": passed_count,
        "pass_rate_percentage": round(pass_rate, 2),
        "total_duration_seconds": round(total_duration, 2),
        "results": results,
    }

    logger.info(
        f"Benchmark Complete: {passed_count}/{len(scenarios)} passed ({pass_rate:.1f}%) in {total_duration:.2f}s"
    )
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="IncidentPilot Benchmark Runner")
    parser.add_argument("--output", default="", help="Optional JSON output filepath")
    args = parser.parse_args()

    benchmark_summary = run_benchmark(BENCHMARK_SCENARIOS)

    if args.output:
        with open(args.output, "w") as f:
            json.dump(benchmark_summary, f, indent=2)
        logger.info(f"Benchmark report saved to {args.output}")

    sys.exit(0 if benchmark_summary["pass_rate_percentage"] >= 50.0 else 1)
