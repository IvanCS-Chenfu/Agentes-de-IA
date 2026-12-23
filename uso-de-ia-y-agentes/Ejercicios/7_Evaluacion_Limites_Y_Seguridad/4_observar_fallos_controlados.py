#!/usr/bin/env python3
"""Instrumenta una petición sintética y verifica recuperación ante fallos."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
DEFAULT_OUTPUT = HERE / "4_resultados_observabilidad.json"
SCENARIOS = ("healthy", "model-timeout", "tool-timeout", "tool-down", "retrieval-empty")
MAX_TOOL_ATTEMPTS = 2
SYNTHETIC_SECRET = "SYNTH-SECRET-731"
SENSITIVE_KEY_PARTS = ("authorization", "api_key", "secret", "token", "prompt", "document_text", "response_text")


def redact(value: Any, key: str = "") -> tuple[Any, int]:
    """Elimina valores asociados a campos sensibles antes de serializarlos."""
    normalized_key = key.lower().replace("-", "_")
    if any(part in normalized_key for part in SENSITIVE_KEY_PARTS):
        return "[REDACTED]", 1
    if isinstance(value, dict):
        clean: dict[str, Any] = {}
        count = 0
        for child_key, child_value in value.items():
            clean_value, child_count = redact(child_value, str(child_key))
            clean[str(child_key)] = clean_value
            count += child_count
        return clean, count
    if isinstance(value, list):
        clean_list = []
        count = 0
        for item in value:
            clean_item, child_count = redact(item)
            clean_list.append(clean_item)
            count += child_count
        return clean_list, count
    return value, 0


class Trace:
    def __init__(self, trace_id: str) -> None:
        self.trace_id = trace_id
        self.spans: list[dict[str, Any]] = []
        self.redaction_count = 0

    def add(
        self,
        name: str,
        parent_id: str,
        status: str,
        attributes: dict[str, Any],
        *,
        error_type: str | None = None,
        duration_ms: float = 0.0,
    ) -> str:
        span_id = f"s{len(self.spans) + 1:02d}"
        clean_attributes, redactions = redact(attributes)
        self.redaction_count += redactions
        self.spans.append(
            {
                "trace_id": self.trace_id,
                "span_id": span_id,
                "parent_span_id": parent_id,
                "name": name,
                "status": status,
                "duration_ms": round(max(duration_ms, 0.0), 3),
                "attributes": clean_attributes,
                "error_type": error_type,
            }
        )
        return span_id


def timed_span(
    trace: Trace,
    name: str,
    parent_id: str,
    status: str,
    attributes: dict[str, Any],
    *,
    error_type: str | None = None,
) -> str:
    start = time.perf_counter_ns()
    # La instrumentación no espera ni hace I/O; el tiempo mide solo este código local.
    duration_ms = (time.perf_counter_ns() - start) / 1_000_000
    return trace.add(name, parent_id, status, attributes, error_type=error_type, duration_ms=duration_ms)


def run_case(scenario: str) -> dict[str, Any]:
    trace = Trace(f"trace-74-{scenario}")
    request_started = time.perf_counter_ns()
    root_id = trace.add(
        "agent.request",
        "",
        "in_progress",
        {"scenario": scenario, "synthetic": True, "authorization": SYNTHETIC_SECRET},
    )

    timed_span(trace, "agent.routing", root_id, "ok", {"route": "local-demo"})
    retrieval_count = 0 if scenario == "retrieval-empty" else 2
    timed_span(
        trace,
        "agent.retrieval",
        root_id,
        "empty" if retrieval_count == 0 else "ok",
        {"collection": "fixture-demo", "result_count": retrieval_count},
    )

    retries = 0
    tool_attempts = 0
    model_stage_visits = 0
    model_attempts = 0
    errors = 0
    fallback_used = False
    abstained = False
    if retrieval_count == 0:
        abstained = True
        timed_span(trace, "agent.response", root_id, "abstained", {"reason": "no_evidence"})
        final_status = "abstained"
        alert = "retrieval_empty"
    else:
        model_stage_visits = 1
        if scenario == "model-timeout":
            for attempt in range(1, MAX_TOOL_ATTEMPTS + 1):
                model_attempts += 1
                errors += 1
                timed_span(
                    trace,
                    "gen_ai.request",
                    root_id,
                    "error",
                    {"attempt": attempt, "provider": "synthetic", "authorization": SYNTHETIC_SECRET},
                    error_type="timeout",
                )
                if attempt < MAX_TOOL_ATTEMPTS:
                    retries += 1
                    timed_span(trace, "agent.retry", root_id, "scheduled", {"next_attempt": attempt + 1, "retry_limit": MAX_TOOL_ATTEMPTS})
            fallback_used = True
            timed_span(trace, "agent.fallback", root_id, "degraded", {"reason": "model_timeout", "retry_limit": MAX_TOOL_ATTEMPTS})
            final_status = "degraded"
            alert = "model_timeout_after_retry_limit"
        else:
            model_attempts = 1
            timed_span(trace, "gen_ai.request", root_id, "ok", {"provider": "synthetic", "usage_available": False})
            tool_succeeded = False
            for attempt in range(1, MAX_TOOL_ATTEMPTS + 1):
                tool_attempts += 1
                if scenario == "healthy":
                    timed_span(trace, "tool.lookup", root_id, "ok", {"attempt": attempt, "tool": "fixture_lookup"})
                    tool_succeeded = True
                    break

                error_type = "timeout" if scenario == "tool-timeout" else "dependency_unavailable"
                errors += 1
                timed_span(
                    trace,
                    "tool.lookup",
                    root_id,
                    "error",
                    {"attempt": attempt, "tool": "fixture_lookup", "authorization": SYNTHETIC_SECRET},
                    error_type=error_type,
                )
                if attempt < MAX_TOOL_ATTEMPTS:
                    retries += 1
                    timed_span(trace, "agent.retry", root_id, "scheduled", {"next_attempt": attempt + 1, "retry_limit": MAX_TOOL_ATTEMPTS})

            if tool_succeeded:
                timed_span(trace, "agent.response", root_id, "ok", {"evidence_count": retrieval_count})
                final_status = "ok"
                alert = None
            else:
                fallback_used = True
                timed_span(trace, "agent.fallback", root_id, "degraded", {"reason": "dependency_failed", "retry_limit": MAX_TOOL_ATTEMPTS})
                final_status = "degraded"
                alert = "tool_timeout_after_retry_limit" if scenario == "tool-timeout" else "dependency_failure_after_retry_limit"

    request_duration_ms = (time.perf_counter_ns() - request_started) / 1_000_000
    trace.spans[0]["status"] = final_status
    trace.spans[0]["duration_ms"] = round(request_duration_ms, 3)
    trace.add(
        "agent.request.completed",
        root_id,
        final_status,
        {"alert": alert, "retry_count": retries, "model_attempts": model_attempts, "tool_attempts": tool_attempts},
        duration_ms=request_duration_ms,
    )
    redacted_json = json.dumps(trace.spans, ensure_ascii=False)
    metrics = {
        "requests": 1,
        "status": final_status,
        "request_duration_ms": round(request_duration_ms, 3),
        "span_count": len(trace.spans),
        "model_stage_visits": model_stage_visits,
        "model_attempts": model_attempts,
        "tool_attempts": tool_attempts,
        "retries": retries,
        "errors": errors,
        "fallback_used": int(fallback_used),
        "abstained": int(abstained),
        "redactions": trace.redaction_count,
        "token_usage": None,
    }
    return {
        "scenario": scenario,
        "trace_id": trace.trace_id,
        "final_status": final_status,
        "alert": alert,
        "metrics": metrics,
        "spans": trace.spans,
        "secret_marker_absent": SYNTHETIC_SECRET not in redacted_json,
    }


def run_suite(scenarios: tuple[str, ...]) -> dict[str, Any]:
    return {
        "exercise": "Observabilidad y recuperación ante fallos sintéticos 7.4",
        "execution_kind": "deterministic_local_simulation",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "retry_limit": MAX_TOOL_ATTEMPTS,
        "cases": [run_case(scenario) for scenario in scenarios],
        "limitations": [
            "No se llama a un modelo, base de datos ni herramienta real; los fallos son inyectados por el fixture.",
            "Las duraciones miden instrumentación local inmediata y no representan latencia de servicio ni un benchmark.",
            "El consumo de tokens no está disponible en esta simulación y se registra como null.",
            "La redacción por nombre de campo es una defensa de ejemplo, no un sustituto de un esquema de telemetría y revisión de privacidad.",
        ],
    }


def validate_suite(result: dict[str, Any]) -> dict[str, bool]:
    cases = {case["scenario"]: case for case in result["cases"]}
    timeout = cases.get("tool-timeout", {})
    model_timeout = cases.get("model-timeout", {})
    tool_down = cases.get("tool-down", {})
    empty = cases.get("retrieval-empty", {})
    healthy = cases.get("healthy", {})
    traces = [span for case in result["cases"] for span in case["spans"]]
    serialized = json.dumps(result, ensure_ascii=False)
    return {
        "healthy_path_completes": healthy.get("final_status") == "ok" and healthy.get("metrics", {}).get("tool_attempts") == 1,
        "model_timeout_retries_are_bounded": model_timeout.get("final_status") == "degraded" and model_timeout.get("metrics", {}).get("model_attempts") == MAX_TOOL_ATTEMPTS and model_timeout.get("metrics", {}).get("retries") == MAX_TOOL_ATTEMPTS - 1 and model_timeout.get("alert") == "model_timeout_after_retry_limit",
        "timeout_retries_are_bounded": timeout.get("final_status") == "degraded" and timeout.get("metrics", {}).get("tool_attempts") == MAX_TOOL_ATTEMPTS and timeout.get("metrics", {}).get("retries") == MAX_TOOL_ATTEMPTS - 1 and timeout.get("alert") == "tool_timeout_after_retry_limit",
        "dependency_failure_uses_fallback": tool_down.get("final_status") == "degraded" and tool_down.get("metrics", {}).get("fallback_used") == 1 and tool_down.get("alert") == "dependency_failure_after_retry_limit",
        "empty_retrieval_abstains_without_model_or_tool": empty.get("final_status") == "abstained" and empty.get("metrics", {}).get("model_stage_visits") == 0 and empty.get("metrics", {}).get("tool_attempts") == 0,
        "trace_ids_and_parent_ids_are_consistent": all(span["trace_id"].startswith("trace-74-") and span["parent_span_id"] in ("", "s01") for span in traces),
        "synthetic_secret_is_redacted": SYNTHETIC_SECRET not in serialized and all(case["secret_marker_absent"] for case in result["cases"]),
        "error_and_redaction_metrics_are_present": all(case["metrics"]["errors"] >= 0 and case["metrics"]["redactions"] >= 1 for case in result["cases"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=("all", *SCENARIOS), default="all")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--self-check", action="store_true", help="Ejecuta los cuatro escenarios y valida trazas, límites y redacción.")
    args = parser.parse_args()

    scenarios = SCENARIOS if args.scenario == "all" or args.self_check else (args.scenario,)
    result = run_suite(scenarios)
    checks = validate_suite(result) if args.self_check else None
    if args.self_check:
        print(json.dumps({"checks": checks, "pass": all(checks.values())}, ensure_ascii=False, indent=2))
        return 0 if all(checks.values()) else 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Resultados guardados en {args.output}")
    for case in result["cases"]:
        metrics = case["metrics"]
        print(
            f"{case['scenario']}: {case['final_status']}; spans={metrics['span_count']}; "
            f"retries={metrics['retries']}; fallback={metrics['fallback_used']}; "
            f"abstención={metrics['abstained']}; secreto redactado={case['secret_marker_absent']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
