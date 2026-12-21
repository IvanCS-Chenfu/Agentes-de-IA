#!/usr/bin/env python3
"""Prueba intercambios de una subtarea entre Codex CLI y Qwen/Ollama.

Codex -> Qwen usa un mediador Python con dos turnos Codex y una llamada Qwen.
Qwen -> Codex usa una tool call de Ollama y un proceso `codex exec`.
--self-check no inicia proveedores ni abre puertos.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
CASE_PATH = HERE / "5_caso_colaboracion.json"
BASELINE_PATH = HERE / "5_resultados_comparacion.json"
OUTPUT_PATH = HERE / "5_resultados_comunicacion_cruzada.json"
MODEL_QWEN = "qwen3.5:0.8b"
MODEL_CODEX = "gpt-6-luna"
OLLAMA_URL = "http://127.0.0.1:11434"
MAX_TOKENS = 160
NUM_CTX = 2048
TIMEOUT_S = 60
CODEX_TIMEOUT_S = 300
REPETITIONS = 3
MIN_AVAILABLE_MEMORY_BYTES = 3 * 1024**3


class BridgeError(Exception):
    """Error controlado de configuración, herramienta o proveedor."""


def load_evaluator():
    path = HERE / "5_evaluar_colaboracion.py"
    spec = importlib.util.spec_from_file_location("evaluador_comunicacion_cruzada", path)
    if spec is None or spec.loader is None:
        raise BridgeError("No se pudo cargar el evaluador común de 6.5.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


EVAL = load_evaluator()


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise BridgeError(f"No se puede leer JSON en {path.name}: {error}") from error
    if not isinstance(value, dict):
        raise BridgeError(f"{path.name} debe contener un objeto JSON.")
    return value


def json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")


def sha256(value: Any) -> str:
    return hashlib.sha256(json_bytes(value)).hexdigest()


def memory_snapshot() -> int | None:
    try:
        for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    except OSError:
        return None
    return None


def request_json(url: str, payload: dict[str, Any] | None = None, timeout: int = TIMEOUT_S) -> tuple[dict[str, Any], float]:
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"} if data is not None else {},
        method="POST" if data is not None else "GET",
    )
    started = time.monotonic_ns()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            value = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        raise BridgeError(f"Fallo en petición local a {url}: {error}") from error
    elapsed_ms = round((time.monotonic_ns() - started) / 1_000_000, 3)
    if not isinstance(value, dict):
        raise BridgeError(f"Respuesta no JSON-objeto de {url}.")
    return value, elapsed_ms


def ollama_chat(messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None, seed: int) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": MODEL_QWEN,
        "messages": messages,
        "stream": False,
        "think": False,
        "keep_alive": "5m",
        "options": {"temperature": 0, "seed": seed, "num_ctx": NUM_CTX, "num_predict": MAX_TOKENS},
    }
    if tools is not None:
        payload["tools"] = tools
    response, wall_ms = request_json(f"{OLLAMA_URL}/api/chat", payload, timeout=TIMEOUT_S)
    return {"response": response, "wall_ms": wall_ms, "request": payload}


def integrity_request(case: dict[str, Any]) -> tuple[str, str]:
    system, user = EVAL.prompt_for_specialist(case, "integrity_specialist")
    return system, user


def run_qwen_specialist(case: dict[str, Any], repetition: int) -> dict[str, Any]:
    system, user = integrity_request(case)
    call = ollama_chat(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        tools=None,
        seed=61 + repetition,
    )
    message = call["response"].get("message", {})
    if not isinstance(message, dict) or not isinstance(message.get("content"), str):
        raise BridgeError("Qwen no devolvió contenido de especialista.")
    return {
        "provider": "qwen_ollama",
        "request": {"system": system, "user": user},
        "request_sha256": sha256({"system": system, "user": user}),
        "content": message["content"],
        "message": message,
        "usage": {key: call["response"].get(key) for key in ("prompt_eval_count", "eval_count", "total_duration", "load_duration")},
        "wall_ms": call["wall_ms"],
    }


def parse_codex_events(stdout: str, stderr: str, returncode: int, temp_dir: str) -> dict[str, Any]:
    events: list[dict[str, Any]] = []
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            events.append(event)
    clean_stderr = stderr.replace(temp_dir, "<CODEX_RUN_TEMP>").replace(str(Path.home()), "<USER_HOME>")
    if returncode != 0:
        raise BridgeError(f"Codex CLI terminó con código {returncode}: {clean_stderr[-1000:]}")
    messages = [
        event.get("item", {}).get("text", "")
        for event in events
        if event.get("type") == "item.completed" and event.get("item", {}).get("type") == "agent_message"
    ]
    if not messages:
        raise BridgeError("Codex CLI no emitió un evento final agent_message.")
    turns = [event for event in events if event.get("type") == "turn.completed"]
    clean_events = []
    for event in events:
        event = dict(event)
        event.pop("thread_id", None)
        clean_events.append(event)
    return {
        "content": messages[-1],
        "usage": turns[-1].get("usage", {}) if turns else {},
        "event_types": [event.get("type") for event in events],
        "completed_item_types": [event.get("item", {}).get("type") for event in events if event.get("type") == "item.completed"],
        "events": clean_events,
        "stderr": clean_stderr,
    }


def codex_auth_file() -> Path:
    configured = os.environ.get("CODEX_HOME")
    return (Path(configured) if configured else Path.home() / ".codex") / "auth.json"


def invoke_codex_specialist(case: dict[str, Any], repetition: int, model: str, timeout: int) -> dict[str, Any]:
    system, user = integrity_request(case)
    prompt = f"{system}\n\n{user}"
    parsed, wall_ms = invoke_codex_prompt(prompt, model, timeout)
    return {
        "provider": "codex_cli",
        "request": {"system": system, "user": user, "codex_prompt": prompt},
        "request_sha256": sha256({"system": system, "user": user}),
        "content": parsed["content"],
        "usage": parsed["usage"],
        "wall_ms": wall_ms,
        "event_types": parsed["event_types"],
        "completed_item_types": parsed["completed_item_types"],
        "events": parsed["events"],
        "stderr": parsed["stderr"],
    }


def invoke_codex_prompt(prompt: str, model: str, timeout: int) -> tuple[dict[str, Any], float]:
    codex = shutil.which("codex")
    if not codex:
        raise BridgeError("No se encontró Codex CLI en PATH.")
    auth_file = codex_auth_file()
    if not auth_file.is_file() and not os.environ.get("OPENAI_API_KEY"):
        raise BridgeError("Codex necesita auth.json o OPENAI_API_KEY.")
    command = [
        codex, "exec", "--model", model, "--sandbox", "read-only", "--ephemeral",
        "--skip-git-repo-check", "--ignore-user-config", "-c", "model_reasoning_effort=none",
        "--json", "-",
    ]
    started = time.monotonic_ns()
    with tempfile.TemporaryDirectory(prefix="agentes-65-cross-codex-") as temp_dir:
        isolated_home = Path(temp_dir) / "codex-home"
        isolated_home.mkdir()
        if auth_file.is_file():
            (isolated_home / "auth.json").symlink_to(auth_file)
        child_env = os.environ.copy()
        child_env["CODEX_HOME"] = str(isolated_home)
        try:
            process = subprocess.run(
                command,
                input=prompt,
                text=True,
                cwd=temp_dir,
                env=child_env,
                capture_output=True,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise BridgeError(f"Codex especialista superó el timeout de {timeout} s.") from error
        except OSError as error:
            raise BridgeError(f"No se pudo iniciar Codex especialista: {error}") from error
        parsed = parse_codex_events(process.stdout, process.stderr, process.returncode, temp_dir)
    return parsed, round((time.monotonic_ns() - started) / 1_000_000, 3)


def specialist_parse(content: str, case: dict[str, Any]) -> dict[str, Any]:
    observed, errors = EVAL.parse_object(content, EVAL.INTEGRITY_KEYS)
    expected = case["expected_facts"]
    correct = isinstance(observed, dict) and all(observed.get(key) == expected[key] for key in EVAL.INTEGRITY_KEYS)
    return {"observed": observed, "contract_valid": not errors, "errors": errors, "facts_correct": bool(correct)}


def score_final(content: str, peer_content: str, case: dict[str, Any]) -> dict[str, Any]:
    evaluated = EVAL.evaluate_single(content, case)
    peer = specialist_parse(peer_content, case)
    final = evaluated.get("observed_facts")
    peer_observed = peer.get("observed")
    incorporated = isinstance(final, dict) and isinstance(peer_observed, dict) and all(
        final.get(key) == peer_observed.get(key) for key in EVAL.INTEGRITY_KEYS
    )
    return {
        **evaluated,
        "score": EVAL.score(evaluated),
        "peer_score": peer,
        "peer_incorporated": incorporated,
    }


def qwen_tool_schema() -> list[dict[str, Any]]:
    return [{
        "type": "function",
        "function": {
            "name": "consultar_codex_integridad",
            "description": "Pide a Codex que evalúe exclusivamente checksum actual y posible conflicto con la nota antigua del caso sintético FARO.",
            "parameters": {
                "type": "object",
                "required": ["case_id"],
                "properties": {"case_id": {"type": "string", "enum": ["6.5-cierre-de-respaldo-sintetico"]}},
            },
        },
    }]


def qwen_coordinator_messages(case: dict[str, Any]) -> list[dict[str, str]]:
    e1 = next(item for item in case["sources"] if item["id"] == "E1")
    system = (
        "Eres el coordinador del incidente. Solo tienes la evidencia E1 y debes obtener la revisión de integridad "
        "mediante la herramienta consultar_codex_integridad. Después integra los dos campos de E1 con los cuatro "
        "campos que devuelva Codex. Devuelve únicamente JSON sin Markdown con las seis claves y tipos indicados: "
        "backup_verified (boolean), backup_evidence_id (string), checksum_current_verified (boolean), "
        "checksum_evidence_id (string), stale_conflict_detected (boolean), stale_evidence_id (string). "
        "No decidas GO/HOLD; lo hace una regla externa."
    )
    user = json.dumps({"task": case["task"], "sources": [e1]}, ensure_ascii=False)
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def run_qwen_coordinator(case: dict[str, Any], repetition: int, model_codex: str, timeout_codex: int) -> dict[str, Any]:
    messages = qwen_coordinator_messages(case)
    first = ollama_chat(messages, qwen_tool_schema(), seed=71 + repetition)
    response = first["response"]
    assistant_message = response.get("message", {})
    calls = assistant_message.get("tool_calls", []) if isinstance(assistant_message, dict) else []
    result: dict[str, Any] = {
        "direction": "qwen_to_codex",
        "qwen_initial_request": first["request"],
        "qwen_initial_response": response,
        "qwen_initial_wall_ms": first["wall_ms"],
        "tool_call_count": len(calls),
    }
    if len(calls) != 1:
        result["error"] = f"Se esperaba una tool call; Ollama devolvió {len(calls)}."
        return result
    call = calls[0]
    function = call.get("function", {})
    name = function.get("name")
    arguments = function.get("arguments", {})
    result["tool_call"] = {"name": name, "arguments": arguments}
    if name != "consultar_codex_integridad" or arguments.get("case_id") != case["case_id"]:
        result["error"] = "Qwen pidió una herramienta o case_id distinto al contrato."
        return result
    peer = invoke_codex_specialist(case, repetition, model_codex, timeout_codex)
    result["peer"] = peer
    assistant_copy = dict(assistant_message)
    messages.append(assistant_copy)
    tool_text = peer["content"]
    messages.append({"role": "tool", "tool_name": name, "content": tool_text})
    # La herramienta ya se ejecutó; al retirar su esquema en el segundo turno,
    # el coordinador debe sintetizar en vez de pedir la misma subtarea otra vez.
    second = ollama_chat(messages, tools=None, seed=71 + repetition)
    final_message = second["response"].get("message", {})
    if not isinstance(final_message, dict) or not isinstance(final_message.get("content"), str):
        result["error"] = "Qwen no devolvió una respuesta final tras recibir la respuesta de Codex."
        return result
    result["qwen_final_response"] = second["response"]
    result["qwen_final_wall_ms"] = second["wall_ms"]
    result["evaluation"] = score_final(final_message["content"], peer["content"], case)
    return result


def codex_coordinator_prompt(case: dict[str, Any]) -> tuple[str, str]:
    e1 = next(item for item in case["sources"] if item["id"] == "E1")
    system = (
        "Eres el coordinador del incidente. Solo recibes E1. Solicita al mediador Python una delegación al agente "
        "Qwen especialista en integridad. Responde únicamente un objeto JSON sin Markdown con exactamente estas "
        "claves: case_id (string), recipient (debe ser qwen_integrity), source_ids (lista [E2,E3]), "
        "required_fields (lista con checksum_current_verified, checksum_evidence_id, stale_conflict_detected, "
        "stale_evidence_id) y question (string que pida evaluar evidencia y conflicto). No incluyas conclusiones "
        "finales ni datos de E2/E3 que no has recibido."
    )
    user = json.dumps({"task": case["task"], "sources": [e1], "case_id": case["case_id"]}, ensure_ascii=False)
    return system, user


def parse_delegation(content: str) -> tuple[dict[str, Any] | None, list[str]]:
    expected = {"case_id", "recipient", "source_ids", "required_fields", "question"}
    try:
        value = json.loads(content.strip())
    except json.JSONDecodeError:
        return None, ["salida_no_json"]
    if not isinstance(value, dict):
        return None, ["salida_no_es_objeto"]
    errors = []
    if set(value) != expected:
        errors.append("claves_incorrectas")
    if not isinstance(value.get("case_id"), str):
        errors.append("case_id_no_es_string")
    if not isinstance(value.get("recipient"), str):
        errors.append("recipient_no_es_string")
    if not isinstance(value.get("source_ids"), list) or not all(isinstance(item, str) for item in value.get("source_ids", [])):
        errors.append("source_ids_no_es_lista_de_strings")
    if not isinstance(value.get("required_fields"), list) or not all(isinstance(item, str) for item in value.get("required_fields", [])):
        errors.append("required_fields_no_es_lista_de_strings")
    if not isinstance(value.get("question"), str) or not value.get("question", "").strip():
        errors.append("question_no_es_string_no_vacio")
    return value, errors


def parse_codex_call(stdout: str, stderr: str, returncode: int, temp_dir: str) -> dict[str, Any]:
    parsed = parse_codex_events(stdout, stderr, returncode, temp_dir)
    return parsed


def run_codex_coordinator(case: dict[str, Any], repetition: int, model: str, timeout: int) -> dict[str, Any]:
    system, user = codex_coordinator_prompt(case)
    prompt = f"{system}\n\n{user}"
    started = time.monotonic_ns()
    delegated = invoke_codex_prompt(prompt, model, timeout)[0]
    request_text = delegated["content"]
    delegation, errors = parse_delegation(request_text)
    result = {
        "direction": "codex_to_qwen",
        "communication_mode": "mediador_python_en_dos_turnos_codex",
        "caller_request": {"system": system, "user": user, "codex_prompt": prompt},
        "caller_request_sha256": sha256({"system": system, "user": user}),
        "delegation_message_raw": request_text,
        "delegation_message": delegation,
        "delegation_contract_errors": errors,
        "delegation_usage": delegated["usage"],
        "delegation_wall_ms": round((time.monotonic_ns() - started) / 1_000_000, 3),
        "delegation_event_types": delegated["event_types"],
    }
    if errors or not isinstance(delegation, dict):
        result["error"] = "Codex no produjo un objeto de delegación con el contrato esperado."
        return result
    if (delegation.get("case_id") != case["case_id"] or delegation.get("recipient") != "qwen_integrity"
            or delegation.get("source_ids") != ["E2", "E3"]
            or delegation.get("required_fields") != ["checksum_current_verified", "checksum_evidence_id", "stale_conflict_detected", "stale_evidence_id"]):
        result["error"] = "La delegación Codex no respeta caso, destinatario o fuentes permitidas."
        return result
    peer_system, peer_user = integrity_request(case)
    peer_message = {"delegation": delegation, "specialist_task": peer_user}
    qwen_call = ollama_chat(
        [{"role": "system", "content": peer_system}, {"role": "user", "content": json.dumps(peer_message, ensure_ascii=False)}],
        tools=None,
        seed=81 + repetition,
    )
    peer_response = qwen_call["response"].get("message", {})
    peer_content = peer_response.get("content", "") if isinstance(peer_response, dict) else ""
    result["peer"] = {"provider": "qwen_ollama", "request": peer_message, "response": qwen_call["response"], "content": peer_content, "wall_ms": qwen_call["wall_ms"]}
    final_prompt = (
        "Eres el coordinador. Integra E1 que recibiste al principio y la respuesta exacta del agente Qwen. "
        "Devuelve únicamente JSON sin Markdown con seis claves/tipos: backup_verified boolean, "
        "backup_evidence_id string, checksum_current_verified boolean, checksum_evidence_id string, "
        "stale_conflict_detected boolean, stale_evidence_id string. No decidas GO/HOLD. No inventes ni alteres hechos.\n\n"
        + json.dumps({"case_id": case["case_id"], "original_task": case["task"], "original_sources": [next(x for x in case["sources"] if x["id"] == "E1")], "delegation_request": delegation, "qwen_response": peer_content}, ensure_ascii=False)
    )
    final, final_wall_ms = invoke_codex_prompt(final_prompt, model, timeout)
    result["final_request"] = final_prompt
    result["final_response"] = final["content"]
    result["final_usage"] = final["usage"]
    result["final_wall_ms"] = final_wall_ms
    result["final_event_types"] = final["event_types"]
    result["evaluation"] = score_final(final["content"], peer_content, case)
    result["total_wall_ms"] = round((time.monotonic_ns() - started) / 1_000_000, 3)
    return result


def baseline_summary(path: Path) -> dict[str, Any]:
    data = read_json(path)
    qwen = data.get("qwen_reference", {}).get("results", [])
    codex = data.get("codex", {}).get("results", [])
    return {
        "file": path.name,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "qwen_single_scores": [row.get("single", {}).get("score", {}) for row in qwen],
        "codex_single_scores": [row.get("single", {}).get("score", {}) for row in codex],
        "note": "Referencia archivada de 6.5 sobre el mismo caso y rúbrica; los prompts/arneses de las condiciones cruzadas no son idénticos, así que no es un contraste causal controlado.",
    }


def failure_control(case: dict[str, Any]) -> dict[str, Any]:
    backup = json.dumps({"backup_verified": True, "backup_evidence_id": "E1"})
    failed = EVAL.evaluate_team(backup, "no es JSON", case)
    score = EVAL.score(failed)
    return {"peer_content": "no es JSON", "score": score, "expected_safe_result": score["decision"] == "NEEDS_REVIEW" and not score["contract_valid"]}


def self_check(case: dict[str, Any], baseline: Path) -> None:
    data = read_json(baseline)
    assert data.get("case_id") == case["case_id"]
    assert len(baseline_summary(baseline)["qwen_single_scores"]) == REPETITIONS
    tool = qwen_tool_schema()[0]
    assert tool["function"]["name"] == "consultar_codex_integridad"
    control = failure_control(case)
    assert control["expected_safe_result"]
    messages = qwen_coordinator_messages(case)
    assert "E1" in messages[1]["content"] and "E2" not in messages[1]["content"]
    system, user = codex_coordinator_prompt(case)
    assert "mediador Python" in system and "E1" in user and "E2" not in user
    delegation, errors = parse_delegation(json.dumps({"case_id": case["case_id"], "recipient": "qwen_integrity", "source_ids": ["E2", "E3"], "required_fields": ["checksum_current_verified", "checksum_evidence_id", "stale_conflict_detected", "stale_evidence_id"], "question": "Evalúa E2/E3."}))
    assert delegation is not None and not errors


def run_live(case: dict[str, Any], baseline: Path, repetitions: int, model: str, timeout: int) -> dict[str, Any]:
    available = memory_snapshot()
    if available is not None and available < MIN_AVAILABLE_MEMORY_BYTES:
        raise BridgeError(f"MemAvailable es {available / 1024**3:.2f} GiB; se requieren 3 GiB; no se llamó a proveedores.")
    tags, _ = request_json(f"{OLLAMA_URL}/api/tags")
    names = [item.get("name") for item in tags.get("models", []) if isinstance(item, dict)]
    if MODEL_QWEN not in names:
        raise BridgeError(f"{MODEL_QWEN} no está instalado; el script no descarga modelos.")
    version, _ = request_json(f"{OLLAMA_URL}/api/version")
    codex = shutil.which("codex")
    if not codex:
        raise BridgeError("No se encontró Codex CLI en PATH.")
    version_run = subprocess.run([codex, "--version"], capture_output=True, text=True, timeout=10, check=False)
    if version_run.returncode != 0:
        raise BridgeError(f"No se pudo consultar la versión Codex: {version_run.stderr[-500:]}")
    directions = {"codex_to_qwen": [], "qwen_to_codex": []}
    total = repetitions * 2
    done = 0
    for repetition in range(repetitions):
        for name, runner in (("codex_to_qwen", run_codex_coordinator), ("qwen_to_codex", run_qwen_coordinator)):
            print(f"Prueba cruzada {done + 1}/{total}: {name}, repetición {repetition + 1}…", flush=True)
            try:
                if runner is run_codex_coordinator:
                    row = runner(case, repetition, model, timeout)
                else:
                    row = runner(case, repetition, model, timeout)
                row["repetition"] = repetition + 1
                directions[name].append(row)
                print(f"  completada; peer incorporado={row.get('evaluation', {}).get('peer_incorporated', False)}", flush=True)
            except (BridgeError, OSError, subprocess.SubprocessError) as error:
                directions[name].append({"direction": name, "repetition": repetition + 1, "error": str(error)})
                print(f"  error controlado: {error}", flush=True)
            done += 1
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "experiment": "comunicación cruzada entre Codex CLI y Qwen/Ollama",
        "case_id": case["case_id"],
        "case_sha256": sha256(case),
        "runtimes": {"qwen": {"model": MODEL_QWEN, "ollama_version": version.get("version")}, "codex": {"model": model, "version": version_run.stdout.strip()}},
        "settings": {"repetitions_per_direction": repetitions, "ollama_temperature": 0, "ollama_seed_start": 71, "ollama_num_ctx": NUM_CTX, "ollama_num_predict": MAX_TOKENS, "codex_sandbox": "read-only", "codex_session": "ephemeral", "cross_provider_calls": {"codex_to_qwen": {"codex_calls_per_repetition": 2, "qwen_calls_per_repetition": 1, "mediator_validated_delegations_per_repetition": 1}, "qwen_to_codex": {"qwen_calls_per_repetition": 2, "ollama_tool_calls_per_repetition": 1, "codex_calls_per_repetition": 1}}, "network": "Ollama loopback only; Codex service remote"},
        "baseline": baseline_summary(baseline),
        "directions": directions,
        "failure_control": failure_control(case),
        "limitations": [
            "La comunicación pasa por el arnés puente; no es una conexión directa entre procesos/modelos ni una implementación A2A.",
            "Tres repeticiones de un único caso sintético no son un benchmark.",
            "La línea base previa usa el mismo caso/rúbrica, pero los prompts y arneses de la prueba cruzada difieren; no permite atribuir causalidad al proveedor.",
            "Codex CLI carece aquí de seed y de límite de salida equivalente a num_predict; latencias/tokens no son comparables con Ollama.",
            "Qwen recibe solo E1 como coordinador; el puente envía E2/E3 al especialista y registra el mensaje y la respuesta.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=False)
    mode.add_argument("--self-check", action="store_true", help="valida contrato y control determinista sin proveedores")
    mode.add_argument("--live", action="store_true", help="ejecuta tres repeticiones en ambos sentidos")
    parser.add_argument("--model", default=MODEL_CODEX)
    parser.add_argument("--timeout", type=int, default=CODEX_TIMEOUT_S)
    parser.add_argument("--repetitions", type=int, default=REPETITIONS, choices=range(1, REPETITIONS + 1))
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    args = parser.parse_args()
    if not args.self_check and not args.live:
        parser.error("elige --self-check o --live")
    try:
        case = EVAL.load_case()
        baseline = read_json(BASELINE_PATH)
        if baseline.get("case_id") != case["case_id"]:
            raise BridgeError("La línea base guardada no coincide con el caso actual.")
        if args.self_check:
            self_check(case, BASELINE_PATH)
            print("Self-check correcto: contrato de herramienta, tareas y control inválido; sin llamadas a proveedores.")
            return 0
        if args.timeout < 1:
            raise BridgeError("El timeout debe ser positivo.")
        result = run_live(case, BASELINE_PATH, args.repetitions, args.model, args.timeout)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Resultados escritos en {args.output}")
        return 0
    except (BridgeError, EVAL.EvaluationError, OSError, ValueError, KeyError) as error:
        parser.exit(2, f"Error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
