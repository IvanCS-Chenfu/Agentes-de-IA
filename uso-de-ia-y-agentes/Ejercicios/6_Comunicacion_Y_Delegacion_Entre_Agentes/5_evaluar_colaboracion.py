#!/usr/bin/env python3
"""Compara extracción individual y colaboración de dos especialistas.

El modo --self-check no usa red ni modelos. El modo --live solo llama a un
Ollama ya iniciado en loopback, ejecuta las peticiones secuencialmente y no
descarga modelos.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
CASE_PATH = HERE / "5_caso_colaboracion.json"
RESULTS_PATH = HERE / "5_resultados_colaboracion.json"
BASE_URL = "http://127.0.0.1:11434"
MODEL = "qwen3.5:0.8b"
REPETITIONS = 3
MAX_TOKENS = 160
NUM_CTX = 2048
TIMEOUT_S = 45.0
MIN_AVAILABLE_MEMORY_BYTES = 3 * 1024**3

FACTS = (
    "backup_verified",
    "backup_evidence_id",
    "checksum_current_verified",
    "checksum_evidence_id",
    "stale_conflict_detected",
    "stale_evidence_id",
)
SINGLE_KEYS = set(FACTS)
BACKUP_KEYS = {"backup_verified", "backup_evidence_id"}
INTEGRITY_KEYS = {"checksum_current_verified", "checksum_evidence_id", "stale_conflict_detected", "stale_evidence_id"}


class EvaluationError(Exception):
    """Error controlado de caso, contrato o conexión local."""


def load_case(path: Path = CASE_PATH) -> dict[str, Any]:
    try:
        case = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise EvaluationError(f"No se puede leer el caso: {error}") from error
    required = {"schema_version", "case_id", "task", "decision_rule", "sources", "expected_facts", "expected_decision"}
    if not isinstance(case, dict) or set(case) != required or case["schema_version"] != 1:
        raise EvaluationError("El caso no cumple el esquema v1.")
    source_ids = [item.get("id") for item in case["sources"]]
    if len(source_ids) != len(set(source_ids)) or len(source_ids) != 3:
        raise EvaluationError("El caso requiere tres fuentes sintéticas con IDs únicos.")
    if set(case["expected_facts"]) != set(FACTS):
        raise EvaluationError("expected_facts no coincide con los seis campos del contrato.")
    return case


def source_index(case: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {item["id"]: item for item in case["sources"]}


def prompt_for_single(case: dict[str, Any]) -> tuple[str, str]:
    system = (
        "Eres un analista de evidencia. Usa exclusivamente las fuentes del mensaje. "
        "Devuelve un único objeto JSON sin Markdown y con exactamente estas seis claves: "
        "backup_verified (booleano), backup_evidence_id (string), "
        "checksum_current_verified (booleano), checksum_evidence_id (string), "
        "stale_conflict_detected (booleano), stale_evidence_id (string). "
        "No escribas la decisión final: la aplicará una regla externa."
    )
    user = json.dumps({"task": case["task"], "sources": case["sources"]}, ensure_ascii=False)
    return system, user


def prompt_for_specialist(case: dict[str, Any], role: str) -> tuple[str, str]:
    if role == "backup_specialist":
        system = (
            "Eres el especialista de respaldo. Evalúa solo si la copia actual está verificada. "
            "Devuelve JSON sin Markdown con exactamente backup_verified (booleano) y "
            "backup_evidence_id (string). Usa el ID de la fuente que lo respalda."
        )
        selected = [source_index(case)["E1"]]
    elif role == "integrity_specialist":
        system = (
            "Eres el especialista de integridad. Distingue checksum de la instantánea actual "
            "de notas antiguas. Devuelve JSON sin Markdown con exactamente "
            "checksum_current_verified (booleano), checksum_evidence_id (string), "
            "stale_conflict_detected (booleano), stale_evidence_id (string). Usa los IDs de fuente."
        )
        selected = [source_index(case)["E2"], source_index(case)["E3"]]
    else:
        raise EvaluationError(f"Rol desconocido: {role}")
    user = json.dumps({"task": case["task"], "sources": selected}, ensure_ascii=False)
    return system, user


def parse_object(content: str, expected_keys: set[str]) -> tuple[dict[str, Any] | None, list[str]]:
    raw = content.strip()
    errors = []
    fenced = re.fullmatch(r"```(?:json)?\s*\n?(.*?)\n?```", raw, flags=re.IGNORECASE | re.DOTALL)
    if fenced:
        raw = fenced.group(1).strip()
        errors.append("markdown_code_fence")
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        return None, errors + ["salida_no_json"]
    if not isinstance(value, dict):
        return None, errors + ["salida_no_es_objeto"]
    boolean_keys = {"backup_verified", "checksum_current_verified", "stale_conflict_detected"}
    if set(value) != expected_keys:
        errors.append("claves_incorrectas")
    for key in expected_keys:
        if key in value and key in boolean_keys:
            if not isinstance(value[key], bool):
                errors.append(f"tipo_incorrecto:{key}")
        elif key in value and (not isinstance(value[key], str) or not value[key]):
            errors.append(f"tipo_o_valor_incorrecto:{key}")
    return value, errors


def validate_facts(observed: dict[str, Any] | None, case: dict[str, Any], allowed_ids: set[str]) -> dict[str, Any]:
    expected = case["expected_facts"]
    if observed is None:
        return {"contract_valid": False, "fields_correct": 0, "fields_total": len(FACTS), "field_matches": {key: False for key in FACTS}, "errors": ["sin_objeto"]}
    field_matches = {key: observed.get(key) == expected[key] for key in FACTS}
    invalid_refs = [
        observed.get(key) for key in ("backup_evidence_id", "checksum_evidence_id", "stale_evidence_id")
        if observed.get(key) not in allowed_ids
    ]
    return {
        "contract_valid": not invalid_refs and all(isinstance(observed.get(key), bool) for key in ("backup_verified", "checksum_current_verified", "stale_conflict_detected")) and all(isinstance(observed.get(key), str) for key in ("backup_evidence_id", "checksum_evidence_id", "stale_evidence_id")),
        "fields_correct": sum(field_matches.values()),
        "fields_total": len(FACTS),
        "field_matches": field_matches,
        "invalid_evidence_references": invalid_refs,
        "errors": [],
    }


def apply_rule(observed: dict[str, Any] | None, validation: dict[str, Any], case: dict[str, Any]) -> dict[str, Any]:
    if observed is None or not validation["contract_valid"]:
        decision = "NEEDS_REVIEW"
    elif observed["backup_verified"] and observed["checksum_current_verified"] and not observed["stale_conflict_detected"]:
        decision = "GO"
    else:
        decision = "HOLD"
    return {
        "decision": decision,
        "expected_decision": case["expected_decision"],
        "decision_correct": decision == case["expected_decision"],
        "owner": "coordinator_rule",
    }


def evaluate_single(content: str, case: dict[str, Any]) -> dict[str, Any]:
    observed, parse_errors = parse_object(content, SINGLE_KEYS)
    validation = validate_facts(observed, case, set(source_index(case)))
    if parse_errors:
        validation["contract_valid"] = False
    validation["errors"].extend(parse_errors)
    return {"observed_facts": observed, "validation": validation, "synthesis": apply_rule(observed, validation, case)}


def evaluate_team(backup_content: str, integrity_content: str, case: dict[str, Any]) -> dict[str, Any]:
    backup, backup_errors = parse_object(backup_content, BACKUP_KEYS)
    integrity, integrity_errors = parse_object(integrity_content, INTEGRITY_KEYS)
    errors = [f"backup:{item}" for item in backup_errors] + [f"integrity:{item}" for item in integrity_errors]
    if backup is None or integrity is None:
        observed = None
    else:
        observed = {**backup, **integrity}
    validation = validate_facts(observed, case, set(source_index(case)))
    if errors:
        validation["contract_valid"] = False
    validation["errors"].extend(errors)
    return {
        "specialist_outputs": {"backup_specialist": backup, "integrity_specialist": integrity},
        "observed_facts": observed,
        "validation": validation,
        "synthesis": apply_rule(observed, validation, case),
    }


def score(condition: dict[str, Any]) -> dict[str, Any]:
    validation = condition["validation"]
    synthesis = condition["synthesis"]
    return {
        "contract_valid": validation["contract_valid"],
        "fields_correct": validation["fields_correct"],
        "fields_total": validation["fields_total"],
        "decision": synthesis["decision"],
        "decision_correct": synthesis["decision_correct"],
        "output_errors": list(validation["errors"]),
    }


def memory_snapshot() -> dict[str, int] | None:
    """Lee MemAvailable en Linux; no consulta ni reserva memoria."""
    try:
        rows = Path("/proc/meminfo").read_text(encoding="ascii").splitlines()
    except OSError:
        return None
    for row in rows:
        if row.startswith("MemAvailable:"):
            return {"available_bytes": int(row.split()[1]) * 1024}
    return None


def enforce_memory_headroom(snapshot: dict[str, int] | None) -> None:
    if snapshot is not None and snapshot["available_bytes"] < MIN_AVAILABLE_MEMORY_BYTES:
        gib = snapshot["available_bytes"] / 1024**3
        raise EvaluationError(
            f"MemAvailable es {gib:.2f} GiB; se requieren al menos 3 GiB para --live. "
            "Libera memoria y vuelve a intentarlo. No se llamó a Ollama."
        )


class OllamaClient:
    def __init__(self, timeout_s: float = TIMEOUT_S) -> None:
        self.timeout_s = timeout_s

    def request(self, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{BASE_URL}{path}", data=body,
            headers={"Content-Type": "application/json"} if body is not None else {},
            method="POST" if body is not None else "GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_s) as response:
                value = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            raise EvaluationError(f"Ollama local {path}: {error}") from error
        if not isinstance(value, dict):
            raise EvaluationError(f"Respuesta no objeto en {path}.")
        return value

    def preflight(self) -> dict[str, str]:
        version = self.request("/api/version")
        tags = self.request("/api/tags")
        names = [item.get("name") for item in tags.get("models", []) if isinstance(item, dict)]
        if MODEL not in names:
            raise EvaluationError(f"{MODEL} no está instalado; el script no descarga modelos.")
        return {"version": str(version.get("version", "desconocida")), "model": MODEL}

    def generate(self, system: str, user: str, repetition: int, role: str) -> dict[str, Any]:
        started = time.monotonic_ns()
        response = self.request("/api/chat", {
            "model": MODEL,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "stream": False,
            "think": False,
            "keep_alive": "5m",
            "options": {"temperature": 0, "seed": 61 + repetition, "num_ctx": NUM_CTX, "num_predict": MAX_TOKENS},
        })
        elapsed_ms = round((time.monotonic_ns() - started) / 1_000_000, 3)
        message = response.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise EvaluationError("Ollama no devolvió message.content textual.")
        return {
            "role": role,
            "request": {"system": system, "user": user},
            "content": content,
            "wall_ms": elapsed_ms,
            "model_reported": response.get("model", MODEL),
            "total_duration_ns": response.get("total_duration"),
            "load_duration_ns": response.get("load_duration"),
            "prompt_eval_count": response.get("prompt_eval_count"),
            "eval_count": response.get("eval_count"),
        }


def run_live(case: dict[str, Any], repetitions: int = REPETITIONS) -> dict[str, Any]:
    resources = memory_snapshot()
    enforce_memory_headroom(resources)
    client = OllamaClient()
    runtime = client.preflight()
    results = []
    # Se intercalan las condiciones para reducir el efecto del orden/calentamiento.
    for repetition in range(repetitions):
        conditions = ("single", "team") if repetition % 2 == 0 else ("team", "single")
        row: dict[str, Any] = {"repetition": repetition + 1, "execution_order": list(conditions)}
        for condition_name in conditions:
            if condition_name == "single":
                system, user = prompt_for_single(case)
                call = client.generate(system, user, repetition, "single_agent")
                result = evaluate_single(call["content"], case)
                row["single"] = {"calls": [call], **result, "score": score(result)}
            else:
                backup_system, backup_user = prompt_for_specialist(case, "backup_specialist")
                backup_call = client.generate(backup_system, backup_user, repetition, "backup_specialist")
                integrity_system, integrity_user = prompt_for_specialist(case, "integrity_specialist")
                integrity_call = client.generate(integrity_system, integrity_user, repetition, "integrity_specialist")
                result = evaluate_team(backup_call["content"], integrity_call["content"], case)
                row["team"] = {"calls": [backup_call, integrity_call], **result, "score": score(result)}
        results.append(row)
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "case_id": case["case_id"],
        "runtime": runtime,
        "host_resources_before_run": resources,
        "settings": {"repetitions": repetitions, "requests_total": repetitions * 3, "requests_sequential": True, "temperature": 0, "seed_start": 61, "num_ctx": NUM_CTX, "num_predict": MAX_TOKENS, "timeout_seconds": TIMEOUT_S},
        "case": case,
        "results": results,
        "limitations": [
            "Una tarea sintética y tres repeticiones no permiten generalizar a otros trabajos o modelos.",
            "La condición de equipo usa dos llamadas de especialista y una síntesis determinista; no usa una llamada LLM adicional de coordinador.",
            "Ambas condiciones usan el mismo modelo local; se evalúa la orquestación, no modelos distintos ni agentes autónomos con runtimes independientes.",
            "Las peticiones se ejecutan en serie para limitar carga; no se mide el beneficio del paralelismo.",
            "Los contadores de tokens reportados por Ollama se registran por llamada; no se estima coste monetario.",
        ],
    }


def self_check(case: dict[str, Any]) -> None:
    expected = case["expected_facts"]
    baseline = evaluate_single(json.dumps(expected), case)
    team = evaluate_team(
        json.dumps({"backup_verified": True, "backup_evidence_id": "E1"}),
        json.dumps({"checksum_current_verified": False, "checksum_evidence_id": "E2", "stale_conflict_detected": True, "stale_evidence_id": "E3"}),
        case,
    )
    assert baseline["validation"]["contract_valid"] and team["validation"]["contract_valid"]
    assert baseline["validation"]["fields_correct"] == len(FACTS)
    assert team["validation"]["fields_correct"] == len(FACTS)
    assert baseline["synthesis"]["decision"] == team["synthesis"]["decision"] == "HOLD"
    malformed = evaluate_single("not json", case)
    assert malformed["synthesis"]["decision"] == "NEEDS_REVIEW"
    assert not malformed["validation"]["contract_valid"]
    bad_ref = evaluate_single(json.dumps({**expected, "backup_evidence_id": "E999"}), case)
    assert not bad_ref["validation"]["contract_valid"]
    bad_type = evaluate_team(
        json.dumps({"backup_verified": "yes", "backup_evidence_id": "E1"}),
        json.dumps({"checksum_current_verified": False, "checksum_evidence_id": "E2", "stale_conflict_detected": True, "stale_evidence_id": "E3"}),
        case,
    )
    assert bad_type["synthesis"]["decision"] == "NEEDS_REVIEW"
    fenced_team = evaluate_team(
        json.dumps({"backup_verified": True, "backup_evidence_id": "E1"}),
        "```json\n" + json.dumps({"checksum_current_verified": False, "checksum_evidence_id": "E2", "stale_conflict_detected": True, "stale_evidence_id": "E3"}) + "\n```",
        case,
    )
    assert fenced_team["validation"]["fields_correct"] == len(FACTS)
    assert not fenced_team["validation"]["contract_valid"]
    assert fenced_team["synthesis"]["decision"] == "NEEDS_REVIEW"
    try:
        enforce_memory_headroom({"available_bytes": 2 * 1024**3})
    except EvaluationError:
        pass
    else:
        raise AssertionError("la ejecución live debía negarse con menos de 3 GiB disponibles")
    enforce_memory_headroom({"available_bytes": 4 * 1024**3})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=False)
    mode.add_argument("--self-check", action="store_true", help="valida rúbrica y salidas simuladas; no usa modelo ni red")
    mode.add_argument("--live", action="store_true", help="hace tres repeticiones emparejadas con Qwen 0.8B en Ollama local")
    mode.add_argument("--reanalyze", action="store_true", help="recalcula validaciones desde llamadas ya guardadas; no llama a Ollama")
    parser.add_argument("--repetitions", type=int, default=REPETITIONS, help="repeticiones emparejadas, de 1 a 3")
    parser.add_argument("--output", type=Path, default=RESULTS_PATH)
    parser.add_argument("--input", type=Path, default=RESULTS_PATH, help="JSON de resultados que se recalculará con --reanalyze")
    args = parser.parse_args()
    try:
        case = load_case()
        if args.reanalyze:
            recorded = json.loads(args.input.read_text(encoding="utf-8"))
            if recorded.get("case_id") != case["case_id"]:
                raise EvaluationError("El resultado guardado no corresponde al caso cargado.")
            for repetition in recorded.get("results", []):
                single_call = repetition["single"]["calls"][0]
                single_eval = evaluate_single(single_call["content"], case)
                repetition["single"].update(single_eval)
                repetition["single"]["score"] = score(single_eval)
                team_calls = repetition["team"]["calls"]
                team_eval = evaluate_team(team_calls[0]["content"], team_calls[1]["content"], case)
                repetition["team"].update(team_eval)
                repetition["team"]["score"] = score(team_eval)
            recorded["analysis_version"] = 2
            recorded["analysis_note"] = "Reanalizado localmente desde las respuestas guardadas. Se puede inspeccionar JSON dentro de fences, pero la infracción de formato sigue invalidando aceptación automática. No hubo nuevas llamadas al modelo."
            args.output.write_text(json.dumps(recorded, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"Resultados reanalizados sin modelo y escritos en {args.output}")
            return 0
        if args.self_check:
            self_check(case)
            print("Self-check correcto: rúbrica, síntesis, JSON inválido, referencia/tipo incorrectos y JSON fenced marcado para revisión; no se consultó Ollama.")
            return 0
        if not args.live:
            parser.error("elige --self-check, --live o --reanalyze")
        if not 1 <= args.repetitions <= 3:
            raise EvaluationError("--repetitions debe estar entre 1 y 3 para mantener acotada la prueba.")
        result = run_live(case, args.repetitions)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Resultados escritos en {args.output}")
        return 0
    except (EvaluationError, OSError, ValueError) as error:
        parser.exit(2, f"Error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
