#!/usr/bin/env python3
"""Compara tres topologías de coordinación usando Qwen y Codex como workers.

El arnés Python controla el flujo en ambos proveedores. No usa subagentes nativos
de Codex ni comunicación directa persistente entre sesiones de modelo.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
CASE_PATH = HERE / "2_caso_topologias.json"
DEFAULT_OUTPUT = HERE / "2_resultados_modelos_topologias.json"
DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434"
DEFAULT_QWEN_MODEL = "qwen3.5:0.8b"
DEFAULT_CODEX_MODEL = "gpt-6-luna"
DEFAULT_MAX_TOKENS = 192
SYSTEM = (
    "Eres un agente revisor que participa en un flujo de publicación ficticio. "
    "Usa solo las evidencias recibidas; no inventes hechos, pruebas ni fuentes. "
    "Respeta el alcance de tu rol, conserva las dudas y devuelve exclusivamente "
    "un objeto JSON válido con las claves que pide el encargo."
)
RULE = (
    "La publicación solo puede aprobarse si todos los controles obligatorios "
    "tienen valor booleano true. Si un control falla o no consta, recomienda HOLD."
)


class TestError(Exception):
    """Error de configuración, modelo o transporte."""


def load_case(path: Path = CASE_PATH) -> dict[str, Any]:
    try:
        case = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise TestError(f"No se puede cargar el caso: {error}") from error
    evidence = case.get("evidence")
    checks = case.get("required_checks")
    if case.get("schema_version") != 1 or not case.get("case_id"):
        raise TestError("Caso sin schema_version=1 o case_id.")
    if not isinstance(evidence, list) or not isinstance(checks, list) or not checks:
        raise TestError("El caso debe incluir evidence y required_checks.")
    ids = [row.get("id") for row in evidence]
    by_check = {row.get("check") for row in evidence}
    if len(ids) != len(set(ids)) or not set(checks) <= by_check:
        raise TestError("Los IDs deben ser únicos y cubrir todos los controles obligatorios.")
    return case


def assert_loopback_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise TestError("Por privacidad, --ollama-url debe ser HTTP en loopback.")
    return url.rstrip("/")


class OllamaClient:
    def __init__(self, base_url: str, model: str, timeout: int, max_tokens: int) -> None:
        self.base_url = assert_loopback_url(base_url)
        self.model = model
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.runtime: dict[str, Any] = {}
        version = self._request("/api/version")
        tags = self._request("/api/tags")
        names = [row.get("name") for row in tags.get("models", []) if isinstance(row, dict)]
        if model not in names:
            raise TestError(f"No aparece {model!r} en Ollama: {names}")
        self.runtime = {"name": "Ollama", "version": version.get("version"), "model": model}

    def _request(self, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}", data=body,
            headers={"Content-Type": "application/json"} if body is not None else {},
            method="POST" if body is not None else "GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            raise TestError(f"Error al consultar Ollama {path}: {error}") from error
        if not isinstance(result, dict):
            raise TestError(f"Respuesta inesperada de Ollama en {path}.")
        return result

    def generate(self, user_message: str) -> dict[str, Any]:
        started = time.perf_counter()
        result = self._request("/api/chat", {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": user_message},
            ],
            "stream": False,
            "think": False,
            "keep_alive": "5m",
            "options": {
                "temperature": 0,
                "seed": 61,
                "num_ctx": 2048,
                "num_predict": self.max_tokens,
            },
        })
        message = result.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise TestError("Ollama no devolvió contenido de texto.")
        return {
            "content": content,
            "wall_ms": round((time.perf_counter() - started) * 1000, 3),
            "model": result.get("model", self.model),
            "prompt_eval_count": result.get("prompt_eval_count"),
            "eval_count": result.get("eval_count"),
            "total_duration_ns": result.get("total_duration"),
            "load_duration_ns": result.get("load_duration"),
        }


class CodexClient:
    def __init__(self, model: str, timeout: int) -> None:
        self.model = model
        self.timeout = timeout
        self.path = shutil.which("codex")
        if not self.path:
            raise TestError("No se encontró Codex CLI en PATH.")
        try:
            version = subprocess.run(
                [self.path, "--version"], capture_output=True, text=True, timeout=10, check=False
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise TestError(f"No se pudo consultar la versión de Codex CLI: {error}") from error
        if version.returncode != 0:
            raise TestError(f"Falló codex --version: {version.stderr.strip()}")
        self.runtime = {"name": "Codex CLI", "version": version.stdout.strip(), "model": model}

    def generate(self, user_message: str) -> dict[str, Any]:
        prompt = f"{SYSTEM}\n\n{user_message}"
        with tempfile.TemporaryDirectory(prefix="topologias-codex-") as temp_dir:
            command = [
                self.path, "exec", "--model", self.model,
                "--sandbox", "read-only", "--ephemeral", "--skip-git-repo-check",
                "--ignore-user-config", "-c", "model_reasoning_effort=none", "--json", "-",
            ]
            started = time.perf_counter()
            try:
                completed = subprocess.run(
                    command, input=prompt, text=True, capture_output=True,
                    cwd=temp_dir, timeout=self.timeout, check=False,
                )
            except (OSError, subprocess.TimeoutExpired) as error:
                raise TestError(f"No se pudo completar Codex CLI: {error}") from error
            wall_ms = round((time.perf_counter() - started) * 1000, 3)
        events: list[dict[str, Any]] = []
        for line in completed.stdout.splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict):
                events.append(event)
        if completed.returncode != 0:
            detail = completed.stderr.strip()[-1800:] or completed.stdout.strip()[-1800:]
            raise TestError(f"Codex CLI terminó con código {completed.returncode}: {detail}")
        messages = [
            event.get("item", {}).get("text", "") for event in events
            if event.get("type") == "item.completed"
            and event.get("item", {}).get("type") == "agent_message"
        ]
        turns = [event for event in events if event.get("type") == "turn.completed"]
        if not messages:
            raise TestError("Codex CLI no devolvió un mensaje final observable.")
        usage = turns[-1].get("usage", {}) if turns else {}
        return {
            "content": messages[-1],
            "wall_ms": wall_ms,
            "model": self.model,
            "usage": usage,
            "event_types": [str(event.get("type")) for event in events],
            "completed_item_types": [
                str(event.get("item", {}).get("type")) for event in events
                if event.get("type") == "item.completed"
            ],
            "trace_events": [
                {key: value for key, value in event.items() if key != "thread_id"}
                for event in events
            ],
            "stderr": completed.stderr.strip() or None,
        }


def evidence_map(case: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {row["check"]: row for row in case["evidence"]}


def build_prompt(
    case: dict[str, Any],
    role: str,
    scope: list[str],
    expected_evidence_ids: list[str],
    *,
    peer_report: dict[str, Any] | None = None,
    final_peer: bool = False,
) -> str:
    evidence = evidence_map(case)
    packet = {
        "case_id": case["case_id"],
        "task": case["task"],
        "role_description": case.get("role_scopes", {}).get(role, ""),
        "scope": scope,
        "recommendation_scope": (
            "La recomendación se aplica solo al alcance asignado."
            if role == "operations_reviewer" else "La recomendación se aplica a la decisión global."
        ),
        "evidence": [evidence[item] for item in scope],
        "evidence_ids_to_report": expected_evidence_ids,
        "rule": RULE,
    }
    if peer_report is not None:
        packet["peer_report"] = peer_report
    fields = ["recommendation", "findings", "failed_checks", "evidence_ids"]
    if final_peer:
        fields.append("disagreement")
    output_contract = {
        "recommendation": "GO o HOLD",
        "findings": [{"check": "id del control", "value": "booleano true/false literal", "evidence_id": "ID recibido"}],
        "failed_checks": ["IDs de controles false o ausentes"],
        "evidence_ids": ["IDs solicitados en evidence_ids_to_report, en el mismo orden"],
    }
    if final_peer:
        output_contract["disagreement"] = {
            "operations_reviewer": "recomendación recibida",
            "integrity_reviewer": "tu recomendación",
        }
    return "\n".join([
        f"ROL: {role}",
        "ENCARGO DEL COORDINADOR",
        "Revisa únicamente el alcance asignado. Devuelve un informe JSON con exactamente las claves: "
        + ", ".join(fields) + ". No añadas Markdown ni texto alrededor.",
        "CONTEXTO Y MENSAJES RECIBIDOS",
        json.dumps(packet, ensure_ascii=False, indent=2),
        "FORMA DE SALIDA",
        json.dumps(output_contract, ensure_ascii=False, indent=2),
        "Incluye todos los IDs indicados en evidence_ids_to_report. Si recibes hallazgos de otro revisor, conserva sus IDs en la respuesta global.",
    ])


def parse_report(content: str) -> tuple[dict[str, Any] | None, str | None]:
    try:
        value = json.loads(content)
    except json.JSONDecodeError:
        return None, "salida_no_json"
    if not isinstance(value, dict):
        return None, "la_salida_json_no_es_un_objeto"
    return value, None


def score_report(
    content: str,
    expected_checks: list[str],
    expected_evidence_ids: list[str],
    expected_recommendation: str,
    expected_disagreement: dict[str, str] | None = None,
) -> dict[str, Any]:
    report, parse_error = parse_report(content)
    if parse_error:
        return {"parse_error": parse_error, "contract_checks": {"json_object": False}}
    required_keys = {"recommendation", "findings", "failed_checks", "evidence_ids"}
    if expected_disagreement is not None:
        required_keys.add("disagreement")
    findings = report.get("findings")
    by_check = {row.get("check"): row for row in findings if isinstance(row, dict)} if isinstance(findings, list) else {}
    shape_ok = (
        set(report) == required_keys
        and isinstance(findings, list)
        and len(findings) == len(expected_checks)
        and all(set(row) == {"check", "value", "evidence_id"} for row in findings if isinstance(row, dict))
    )
    checks_ok = set(by_check) == set(expected_checks) and len(by_check) == len(expected_checks)
    facts_ok = checks_ok and all(
        by_check[check].get("value") is EXPECTED_VALUES[check]
        and by_check[check].get("evidence_id") == EXPECTED_EVIDENCE[check]
        for check in expected_checks
    )
    expected_failed = [check for check in expected_checks if EXPECTED_VALUES[check] is not True]
    failed_ok = report.get("failed_checks") == expected_failed
    evidence_ok = report.get("evidence_ids") == expected_evidence_ids
    recommendation_ok = report.get("recommendation") == expected_recommendation
    disagreement_ok = (
        True if expected_disagreement is None else report.get("disagreement") == expected_disagreement
    )
    contract_checks = {
        "json_object": True,
        "exact_output_keys": set(report) == required_keys,
        "findings_cover_assigned_scope": shape_ok and checks_ok,
        "values_and_evidence_correct": facts_ok,
        "failed_checks_correct": failed_ok,
        "evidence_ids_correct": evidence_ok,
        "recommendation_correct": recommendation_ok,
    }
    if expected_disagreement is not None:
        contract_checks["disagreement_preserved"] = disagreement_ok
    return {
        "parse_error": None,
        "contract_checks": contract_checks,
    }


EXPECTED_VALUES = {"backup_verified": True, "checksum_recorded": False}
EXPECTED_EVIDENCE = {"backup_verified": "E1", "checksum_recorded": "E2"}


class Orchestrator:
    def __init__(self, case: dict[str, Any], client: Any, model: str, provider: str) -> None:
        self.case = case
        self.client = client
        self.model = model
        self.provider = provider
        self.calls: list[dict[str, Any]] = []

    def call(self, pattern_id: str, role: str, prompt: str) -> dict[str, Any] | None:
        row = {"call_id": len(self.calls) + 1, "pattern_id": pattern_id, "role": role,
               "request": {"system": SYSTEM, "user": prompt}}
        try:
            response = self.client.generate(prompt)
        except TestError as error:
            row["error"] = str(error)
            self.calls.append(row)
            return None
        row["response"] = response
        row["checks"] = None
        self.calls.append(row)
        return response

    def event(self, trace: dict[str, Any], kind: str, **fields: Any) -> None:
        trace["events"].append({"sequence": len(trace["events"]) + 1, "type": kind, **fields})

    def run_coordinator_pattern(self) -> dict[str, Any]:
        case = self.case
        trace = {"pattern_id": "coordinator_tool", "name": "Coordinador consulta especialista",
                 "control_owner": "coordinator", "events": []}
        scope = list(case["required_checks"])
        prompt = build_prompt(case, "readiness_specialist", scope, ["E1", "E2"])
        self.event(trace, "message", sender="coordinator", recipient="readiness_specialist",
                   purpose="delegate_review", control_owner="coordinator",
                   payload={"case_id": case["case_id"], "scope": scope})
        response = self.call("coordinator_tool", "readiness_specialist", prompt)
        report = parse_report(response["content"])[0] if response else None
        score = score_report(
            response["content"], scope, ["E1", "E2"], "HOLD"
        ) if response else {"parse_error": "call_failed", "contract_checks": {"call_succeeded": False}}
        self.calls[-1]["checks"] = score
        self.event(trace, "message", sender="readiness_specialist", recipient="coordinator",
                   purpose="return_report", control_owner="coordinator",
                   payload={"raw_report": report, "checks": score})
        accepted = all(score.get("contract_checks", {}).values())
        recommendation = report.get("recommendation") if report else None
        final = {
            "owner": "coordinator",
            "recommendation": recommendation if accepted else "NEEDS_REVIEW",
            "evidence_ids": report.get("evidence_ids", []) if report else [],
            "failed_checks": report.get("failed_checks", []) if report else [],
            "specialist_recommendation": recommendation,
            "accepted": accepted,
        }
        trace["control_owner"] = "coordinator"
        trace["final_response"] = final
        self.event(trace, "final_response", control_owner="coordinator", payload=final)
        return trace

    def run_handoff_pattern(self) -> dict[str, Any]:
        case = self.case
        trace = {"pattern_id": "handoff", "name": "Traspaso de control al especialista",
                 "control_owner": "intake", "events": []}
        self.event(trace, "control_transfer", from_owner="intake", to_owner="release_specialist",
                   reason="El especialista recibe la responsabilidad de cerrar la revisión.")
        trace["control_owner"] = "release_specialist"
        scope = list(case["required_checks"])
        self.event(trace, "message", sender="intake", recipient="release_specialist",
                   purpose="handoff_task", control_owner="release_specialist",
                   payload={"case_id": case["case_id"], "scope": scope})
        response = self.call(
            "handoff", "release_specialist", build_prompt(case, "release_specialist", scope, ["E1", "E2"])
        )
        report = parse_report(response["content"])[0] if response else None
        score = score_report(
            response["content"], scope, ["E1", "E2"], "HOLD"
        ) if response else {"parse_error": "call_failed", "contract_checks": {"call_succeeded": False}}
        self.calls[-1]["checks"] = score
        accepted = all(score.get("contract_checks", {}).values())
        final = {
            "owner": "release_specialist",
            "recommendation": report.get("recommendation") if accepted and report else "NEEDS_REVIEW",
            "evidence_ids": report.get("evidence_ids", []) if report else [],
            "failed_checks": report.get("failed_checks", []) if report else [],
            "accepted": accepted,
        }
        trace["final_response"] = final
        self.event(trace, "final_response", control_owner="release_specialist",
                   model_response=report, validation=score, payload=final)
        return trace

    def run_peer_pattern(self) -> dict[str, Any]:
        case = self.case
        trace = {"pattern_id": "peers", "name": "Revisión entre pares con cierre acordado",
                 "control_owner": "peer_protocol", "events": []}
        self.event(trace, "message", sender="peer_protocol", recipient="operations_reviewer",
                   purpose="assign_peer_review", control_owner="peer_protocol",
                   payload={"case_id": case["case_id"], "scope": ["backup_verified"]})
        self.event(trace, "message", sender="peer_protocol", recipient="integrity_reviewer",
                   purpose="assign_peer_review", control_owner="peer_protocol",
                   payload={"case_id": case["case_id"], "scope": ["checksum_recorded"]})
        ops_response = self.call(
            "peers", "operations_reviewer",
            build_prompt(case, "operations_reviewer", ["backup_verified"], ["E1"]),
        )
        ops_report = parse_report(ops_response["content"])[0] if ops_response else None
        ops_score = score_report(
            ops_response["content"], ["backup_verified"], ["E1"], "GO"
        ) if ops_response else {"parse_error": "call_failed", "contract_checks": {"call_succeeded": False}}
        self.calls[-1]["checks"] = ops_score
        self.event(trace, "message", sender="operations_reviewer", recipient="integrity_reviewer",
                   purpose="share_finding", control_owner="peer_protocol",
                   payload={"raw_report": ops_report, "checks": ops_score})
        peer_packet = ops_report if ops_report is not None else {"error": "no_valid_report"}
        expected_disagreement = {"operations_reviewer": "GO", "integrity_reviewer": "HOLD"}
        integrity_prompt = build_prompt(
            case, "integrity_reviewer", ["checksum_recorded"], ["E1", "E2"],
            peer_report=peer_packet, final_peer=True,
        )
        integrity_response = self.call("peers", "integrity_reviewer", integrity_prompt)
        integrity_report = parse_report(integrity_response["content"])[0] if integrity_response else None
        integrity_score = score_report(
            integrity_response["content"], ["checksum_recorded"], ["E1", "E2"], "HOLD",
            expected_disagreement,
        ) if integrity_response else {"parse_error": "call_failed", "contract_checks": {"call_succeeded": False}}
        self.calls[-1]["checks"] = integrity_score
        self.event(trace, "message", sender="integrity_reviewer", recipient="operations_reviewer",
                   purpose="reply_with_counterfinding", control_owner="peer_protocol",
                   payload={"raw_report": integrity_report, "checks": integrity_score})
        closing_role = case["peer_protocol"]["closing_role"]
        self.event(trace, "control_transfer", from_owner="peer_protocol", to_owner=closing_role,
                   reason="El protocolo asigna a integridad la resolución del desacuerdo y el cierre.")
        trace["control_owner"] = closing_role
        accepted = (all(ops_score.get("contract_checks", {}).values())
                    and all(integrity_score.get("contract_checks", {}).values()))
        final = {
            "owner": closing_role,
            "recommendation": integrity_report.get("recommendation") if accepted and integrity_report else "NEEDS_REVIEW",
            "evidence_ids": integrity_report.get("evidence_ids", []) if integrity_report else [],
            "failed_checks": integrity_report.get("failed_checks", []) if integrity_report else [],
            "disagreement": integrity_report.get("disagreement") if integrity_report else None,
            "resolution_rule": case["peer_protocol"]["decision_rule"],
            "accepted": accepted,
        }
        trace["final_response"] = final
        self.event(trace, "final_response", control_owner=closing_role,
                   model_response=integrity_report, validation=integrity_score, payload=final)
        return trace

    def run(self) -> dict[str, Any]:
        patterns = [self.run_coordinator_pattern(), self.run_handoff_pattern(), self.run_peer_pattern()]
        validate_trace_structure(self.case, patterns, len(self.calls))
        return {
            "runtime": self.client.runtime,
            "provider": self.provider,
            "model_requested": self.model,
            "settings": (
                {"temperature": 0, "seed": 61, "num_ctx": 2048,
                 "num_predict": self.client.max_tokens, "think": False}
                if isinstance(self.client, OllamaClient)
                else {"sandbox": "read-only", "session": "ephemeral", "user_config": "ignored",
                      "reasoning_effort": "none", "generation_cap": "no equivalente a num_predict"}
            ),
            "patterns": patterns,
            "calls": self.calls,
            "call_count": len(self.calls),
        }


def make_fake_report(role: str, peer_report: dict[str, Any] | None = None) -> dict[str, Any]:
    if role in {"readiness_specialist", "release_specialist"}:
        return {"recommendation": "HOLD", "findings": [
            {"check": "backup_verified", "value": True, "evidence_id": "E1"},
            {"check": "checksum_recorded", "value": False, "evidence_id": "E2"},
        ], "failed_checks": ["checksum_recorded"], "evidence_ids": ["E1", "E2"]}
    if role == "operations_reviewer":
        return {"recommendation": "GO", "findings": [
            {"check": "backup_verified", "value": True, "evidence_id": "E1"},
        ], "failed_checks": [], "evidence_ids": ["E1"]}
    assert role == "integrity_reviewer" and peer_report is not None
    return {"recommendation": "HOLD", "findings": [
        {"check": "checksum_recorded", "value": False, "evidence_id": "E2"},
    ], "failed_checks": ["checksum_recorded"], "evidence_ids": ["E1", "E2"],
        "disagreement": {"operations_reviewer": "GO", "integrity_reviewer": "HOLD"}}


class FakeClient:
    runtime = {"name": "fake-self-check", "version": "n/a"}
    max_tokens = DEFAULT_MAX_TOKENS

    def generate(self, user_message: str) -> dict[str, Any]:
        role = next(line.removeprefix("ROL: ") for line in user_message.splitlines() if line.startswith("ROL: "))
        packet_line = user_message.split("CONTEXTO Y MENSAJES RECIBIDOS\n", 1)[1].split("\nFORMA DE SALIDA", 1)[0]
        packet = json.loads(packet_line)
        report = make_fake_report(role, packet.get("peer_report"))
        return {"content": json.dumps(report, ensure_ascii=False), "wall_ms": 0.1}


def validate_topology(case: dict[str, Any], result: dict[str, Any]) -> None:
    patterns = {row["pattern_id"]: row for row in result["patterns"]}
    if set(patterns) != {"coordinator_tool", "handoff", "peers"}:
        raise AssertionError("No aparecen los tres patrones acordados.")
    if [row["pattern_id"] for row in result["patterns"]] != ["coordinator_tool", "handoff", "peers"]:
        raise AssertionError("Cambió el orden de los patrones.")
    for pattern in patterns.values():
        final = pattern["final_response"]
        if final["recommendation"] != "HOLD" or final["accepted"] is not True:
            raise AssertionError(f"El cliente simulado no produjo un resultado válido: {pattern['pattern_id']}.")
    if patterns["coordinator_tool"]["final_response"]["owner"] != "coordinator":
        raise AssertionError("El coordinador debe conservar la respuesta final.")
    handoff = patterns["handoff"]
    if handoff["final_response"]["owner"] != "release_specialist" or not any(
        row["type"] == "control_transfer" for row in handoff["events"]
    ):
        raise AssertionError("No se registró la transferencia de control al especialista.")
    peers = patterns["peers"]
    if peers["final_response"]["owner"] != case["peer_protocol"]["closing_role"]:
        raise AssertionError("El rol de cierre entre pares no coincide con el protocolo.")
    if peers["final_response"]["disagreement"] != {
        "operations_reviewer": "GO", "integrity_reviewer": "HOLD"
    }:
        raise AssertionError("El desacuerdo entre pares no se conservó.")
    if result["call_count"] != 4:
        raise AssertionError("La prueba debe emitir cuatro llamadas secuenciales por proveedor.")


def validate_trace_structure(case: dict[str, Any], patterns: list[dict[str, Any]], call_count: int) -> None:
    """Valida la topología generada independientemente de lo que responda el modelo."""
    expected_types = {
        "coordinator_tool": ["message", "message", "final_response"],
        "handoff": ["control_transfer", "message", "final_response"],
        "peers": ["message", "message", "message", "message", "control_transfer", "final_response"],
    }
    by_id = {row["pattern_id"]: row for row in patterns}
    if list(row["pattern_id"] for row in patterns) != ["coordinator_tool", "handoff", "peers"]:
        raise AssertionError("La traza no contiene los tres patrones en orden.")
    if call_count != 4:
        raise AssertionError("Se esperaban cuatro llamadas de modelo secuenciales.")
    for pattern_id, event_types in expected_types.items():
        trace = by_id[pattern_id]
        if [event["type"] for event in trace["events"]] != event_types:
            raise AssertionError(f"Secuencia de eventos incorrecta en {pattern_id}.")
        if [event["sequence"] for event in trace["events"]] != list(range(1, len(event_types) + 1)):
            raise AssertionError(f"Numeración de eventos incorrecta en {pattern_id}.")
    if by_id["coordinator_tool"]["final_response"]["owner"] != "coordinator":
        raise AssertionError("El coordinador debe conservar la respuesta final.")
    if by_id["handoff"]["final_response"]["owner"] != "release_specialist":
        raise AssertionError("El especialista debe cerrar el handoff.")
    if by_id["peers"]["final_response"]["owner"] != case["peer_protocol"]["closing_role"]:
        raise AssertionError("El rol de cierre no coincide con el protocolo entre pares.")


def run_provider(case: dict[str, Any], provider: str, args: argparse.Namespace) -> dict[str, Any]:
    if provider == "ollama":
        client = OllamaClient(args.ollama_url, args.qwen_model, args.timeout, args.max_tokens)
        model = args.qwen_model
    else:
        client = CodexClient(args.codex_model, args.codex_timeout)
        model = args.codex_model
    result = Orchestrator(case, client, model, provider).run()
    return result


def self_check(case: dict[str, Any]) -> None:
    fake_results = Orchestrator(case, FakeClient(), "fake", "fake").run()
    validate_topology(case, fake_results)
    assert fake_results["call_count"] == 4
    # La misma rúbrica debe detectar informe incorrecto y JSON no parseable.
    bad = json.dumps({"recommendation": "GO", "findings": [
        {"check": "backup_verified", "value": False, "evidence_id": "E1"},
        {"check": "checksum_recorded", "value": False, "evidence_id": "E2"},
    ], "failed_checks": ["checksum_recorded"], "evidence_ids": ["E1", "E2"]})
    score = score_report(bad, ["backup_verified", "checksum_recorded"], ["E1", "E2"], "HOLD")
    assert score["contract_checks"]["values_and_evidence_correct"] is False
    assert score_report("no json", [], [], "HOLD")["parse_error"] == "salida_no_json"
    print("Self-check correcto: tres topologías, cuatro llamadas simuladas, control, rúbrica y desacuerdo.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, default=CASE_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--provider", choices=("both", "ollama", "codex"), default="both")
    parser.add_argument("--ollama-url", default=DEFAULT_OLLAMA_URL)
    parser.add_argument("--qwen-model", default=DEFAULT_QWEN_MODEL)
    parser.add_argument("--codex-model", default=DEFAULT_CODEX_MODEL)
    parser.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--codex-timeout", type=int, default=300)
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args()
    try:
        case = load_case(args.case)
        if args.self_check:
            self_check(case)
            return 0
        if not 64 <= args.max_tokens <= 256:
            raise TestError("--max-tokens debe estar entre 64 y 256.")
        providers = ["ollama", "codex"] if args.provider == "both" else [args.provider]
        outputs: dict[str, Any] = {}
        errors: dict[str, str] = {}
        for provider in providers:
            try:
                outputs[provider] = run_provider(case, provider, args)
            except TestError as error:
                errors[provider] = str(error)
        result = {
            "schema_version": 1,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "experiment": "Qwen/Codex: topologías de coordinación sobre un caso sintético",
            "case_id": case["case_id"],
            "protocol": {
                "patterns": ["coordinator_tool", "handoff", "peers"],
                "calls_per_provider": 4,
                "repetitions_per_pattern": 1,
                "provider_order": providers,
                "orchestrator": "Python externo común; sin subagentes nativos Codex",
                "network_between_workers": "No hay canal directo ni memoria persistente; el arnés pasa mensajes y hallazgos explícitamente.",
            },
            "case": case,
            "providers": outputs,
            "provider_errors": errors,
            "comparison_notes": [
                "Una muestra por patrón y modelo; no es un benchmark.",
                "El controlador de Python impone y registra la topología; las puntuaciones evalúan los informes del modelo.",
                "Qwen y Codex usan el mismo texto de rol, tarea, contexto y rúbrica, pero sus arneses no son idénticos.",
                "Los tiempos y tokens de Ollama y Codex no son directamente comparables.",
                "El patrón entre pares transmite la respuesta de operaciones a integridad a través del orquestador; no implica memoria o conexión directa entre procesos.",
            ],
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Resultados guardados en {args.output}")
        for provider, block in outputs.items():
            print(f"{provider}: {block['call_count']} llamadas secuenciales; "
                  + ", ".join(f"{row['pattern_id']}={row['final_response']['recommendation']}"
                               for row in block["patterns"]))
        for provider, error in errors.items():
            print(f"{provider}: ERROR: {error}")
        return 0 if not errors else 2
    except (TestError, OSError) as error:
        parser.exit(2, f"Error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
