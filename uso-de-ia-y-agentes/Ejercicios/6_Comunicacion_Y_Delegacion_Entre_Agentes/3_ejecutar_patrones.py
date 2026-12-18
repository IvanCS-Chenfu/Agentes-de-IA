#!/usr/bin/env python3
"""Compara ejecución secuencial, en segundo plano y paralela.

El modo --self-check usa respuestas simuladas, no necesita Ollama y comprueba
estados, solapamiento, timeout y error. El modo --live usa solo Ollama local.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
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
CASE_PATH = HERE / "3_caso_ejecucion.json"
RESULTS_PATH = HERE / "3_resultados_ejecucion.json"
COMPARISON_PATH = HERE / "3_resultados_comparacion.json"
BASE_URL = "http://127.0.0.1:11434"
MODEL = "qwen3.5:0.8b"
CODEX_MODEL = "gpt-6-luna"
MAX_TOKENS = 96
NUM_CTX = 2048
REQUEST_TIMEOUT_S = 45.0
SYSTEM_PROMPT = (
    "Eres un revisor que recibe una subtarea acotada. Usa únicamente el contexto. "
    "Devuelve un único objeto JSON sin Markdown con las claves task_id, check, value "
    "(booleano JSON) y evidence_id. No añadas explicación ni campos adicionales."
)


class ExecutionTestError(Exception):
    """Error de configuración, caso de prueba o comunicación con Ollama."""


def load_case(path: Path = CASE_PATH) -> dict[str, Any]:
    try:
        case = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExecutionTestError(f"No se puede leer el caso: {error}") from error
    if case.get("schema_version") != 1:
        raise ExecutionTestError("El caso debe declarar schema_version=1.")
    if not isinstance(case.get("context"), dict) or not isinstance(case.get("required_checks"), list):
        raise ExecutionTestError("El caso necesita context y required_checks.")
    subtasks = case.get("subtasks")
    if not isinstance(subtasks, list) or len(subtasks) != 2:
        raise ExecutionTestError("La prueba requiere exactamente dos subtareas independientes.")
    task_ids = [item.get("id") for item in subtasks]
    checks = [item.get("check") for item in subtasks]
    if len(set(task_ids)) != 2 or set(checks) != set(case["required_checks"]):
        raise ExecutionTestError("Las subtareas deben cubrir una vez cada control requerido.")
    evidence = case["context"].get("evidence")
    if not isinstance(evidence, list):
        raise ExecutionTestError("context.evidence debe ser una lista.")
    evidence_ids = [item.get("id") for item in evidence]
    evidence_checks = [item.get("check") for item in evidence]
    if len(evidence_ids) != len(set(evidence_ids)) or set(evidence_checks) != set(case["required_checks"]):
        raise ExecutionTestError("Cada control debe tener una evidencia con ID único.")
    return case


def build_prompt(case: dict[str, Any], subtask: dict[str, Any]) -> str:
    return "\n".join([
        f"TAREA GENERAL: {case['task']}",
        f"SUBTAREA {subtask['id']}: {subtask['instruction']}",
        "CONTEXTO:",
        json.dumps(case["context"], ensure_ascii=False, indent=2),
        "Devuelve exactamente las cuatro claves indicadas en el mensaje system.",
    ])


def expected_for(case: dict[str, Any], subtask: dict[str, Any]) -> dict[str, Any]:
    item = next(row for row in case["context"]["evidence"] if row["check"] == subtask["check"])
    return {
        "task_id": subtask["id"],
        "check": subtask["check"],
        "value": item["value"],
        "evidence_id": item["id"],
    }


def validate_output(content: str, expected: dict[str, Any]) -> dict[str, Any]:
    try:
        observed = json.loads(content)
    except json.JSONDecodeError:
        return {"valid_json": False, "matches_case": False, "error": "salida_no_json", "observed": None}
    if not isinstance(observed, dict):
        return {"valid_json": False, "matches_case": False, "error": "salida_no_es_objeto", "observed": observed}
    exact_keys = set(observed) == set(expected)
    typed = isinstance(observed.get("value"), bool)
    core_fields_match = typed and all(observed.get(key) == expected[key] for key in ("value", "evidence_id"))
    task_metadata_match = all(observed.get(key) == expected[key] for key in ("task_id", "check"))
    matches = exact_keys and typed and core_fields_match and task_metadata_match
    return {
        "valid_json": True,
        "exact_keys": exact_keys,
        "boolean_value": typed,
        "core_fields_match": core_fields_match,
        "task_metadata_match": task_metadata_match,
        "matches_case": matches,
        "expected": expected,
        "observed": observed,
    }


class EventLog:
    def __init__(self) -> None:
        self.started_ns = time.monotonic_ns()
        self.events: list[dict[str, Any]] = []

    def elapsed_ms(self) -> float:
        return round((time.monotonic_ns() - self.started_ns) / 1_000_000, 3)

    def add(self, event: str, **details: Any) -> None:
        self.events.append({"sequence": len(self.events) + 1, "at_ms": self.elapsed_ms(), "event": event, **details})


def parse_response(response: dict[str, Any]) -> str:
    message = response.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip():
        raise ExecutionTestError("Ollama no devolvió message.content con texto.")
    return content


class OllamaWorker:
    def __init__(
        self, base_url: str = BASE_URL, model: str = MODEL,
        timeout: float = REQUEST_TIMEOUT_S, max_tokens: int = MAX_TOKENS,
    ) -> None:
        parsed = urllib.parse.urlparse(base_url)
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ExecutionTestError("La prueba solo permite Ollama local por HTTP en loopback.")
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.max_tokens = max_tokens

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
            raise ExecutionTestError(f"Error al consultar Ollama {path}: {error}") from error
        if not isinstance(result, dict):
            raise ExecutionTestError(f"Respuesta inesperada de Ollama en {path}.")
        return result

    def preflight(self) -> dict[str, Any]:
        version = self._request("/api/version")
        tags = self._request("/api/tags")
        names = [item.get("name") for item in tags.get("models", []) if isinstance(item, dict)]
        if self.model not in names:
            raise ExecutionTestError(f"El modelo {self.model} no aparece en Ollama local; no se descarga automáticamente.")
        return {"version": version.get("version", "desconocida"), "model": self.model}

    def generate(self, case: dict[str, Any], subtask: dict[str, Any], log: EventLog) -> dict[str, Any]:
        started = log.elapsed_ms()
        user_message = build_prompt(case, subtask)
        response = self._request("/api/chat", {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            "stream": False,
            "think": False,
            "keep_alive": "5m",
            "options": {"temperature": 0, "seed": 61, "num_ctx": NUM_CTX, "num_predict": self.max_tokens},
        })
        finished = log.elapsed_ms()
        return {
            "request": {"system": SYSTEM_PROMPT, "user": user_message},
            "content": parse_response(response),
            "model_reported": response.get("model", self.model),
            "client_started_ms": started,
            "client_finished_ms": finished,
            "wall_ms": round(finished - started, 3),
            "total_duration_ns": response.get("total_duration"),
            "load_duration_ns": response.get("load_duration"),
            "prompt_eval_count": response.get("prompt_eval_count"),
            "eval_count": response.get("eval_count"),
        }


def parse_codex_events(stdout: str, stderr: str, returncode: int) -> dict[str, Any]:
    """Extrae el mensaje final y métricas de los eventos JSONL de Codex CLI."""
    events: list[dict[str, Any]] = []
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            events.append(event)
    if returncode != 0:
        detail = stderr.strip()[-1800:] or stdout.strip()[-1800:]
        raise ExecutionTestError(f"Codex CLI terminó con código {returncode}: {detail}")
    messages = [
        event.get("item", {}).get("text", "") for event in events
        if event.get("type") == "item.completed"
        and event.get("item", {}).get("type") == "agent_message"
    ]
    turns = [event for event in events if event.get("type") == "turn.completed"]
    if not messages:
        raise ExecutionTestError("Codex CLI no devolvió un mensaje final observable.")
    return {
        "content": messages[-1],
        "usage": turns[-1].get("usage", {}) if turns else {},
        "event_types": [str(event.get("type")) for event in events],
        "completed_item_types": [
            str(event.get("item", {}).get("type")) for event in events
            if event.get("type") == "item.completed"
        ],
        "trace_events": [
            {key: value for key, value in event.items() if key != "thread_id"}
            for event in events
        ],
        "stderr": stderr.strip() or None,
    }


def sanitize_codex_stderr(stderr: str, temporary_directory: str) -> str:
    """Elimina rutas personales del registro conservado para publicación."""
    sanitized = stderr.replace(temporary_directory, "<CODEX_RUN_TEMP>")
    system_temp = tempfile.gettempdir()
    if system_temp:
        sanitized = sanitized.replace(system_temp, "<SYSTEM_TEMP>")
    return sanitized


class CodexWorker:
    """Invoca Codex CLI en procesos efímeros y permite fan-out asíncrono."""

    def __init__(self, model: str = CODEX_MODEL) -> None:
        self.model = model
        self.path = shutil.which("codex")
        if not self.path:
            raise ExecutionTestError("No se encontró Codex CLI en PATH.")
        try:
            version = subprocess.run(
                [self.path, "--version"], capture_output=True, text=True,
                timeout=10, check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ExecutionTestError(f"No se pudo consultar la versión de Codex CLI: {error}") from error
        if version.returncode != 0:
            raise ExecutionTestError(f"Falló codex --version: {version.stderr.strip()}")
        self.runtime = {"name": "Codex CLI", "version": version.stdout.strip(), "model": model}
        configured_home = os.environ.get("CODEX_HOME")
        self.auth_file = (Path(configured_home) if configured_home else Path.home() / ".codex") / "auth.json"
        self.use_api_key = bool(os.environ.get("OPENAI_API_KEY"))
        if not self.auth_file.is_file() and not self.use_api_key:
            raise ExecutionTestError("Codex CLI no tiene auth.json legible ni OPENAI_API_KEY disponible.")

    async def generate(self, case: dict[str, Any], subtask: dict[str, Any], log: EventLog) -> dict[str, Any]:
        user_message = build_prompt(case, subtask)
        prompt = f"{SYSTEM_PROMPT}\n\n{user_message}"
        command = [
            self.path, "exec", "--model", self.model,
            "--sandbox", "read-only", "--ephemeral", "--skip-git-repo-check",
            "--ignore-user-config", "-c", "model_reasoning_effort=none", "--json", "-",
        ]
        client_started = log.elapsed_ms()
        wall_started = time.perf_counter()
        process: asyncio.subprocess.Process | None = None
        with tempfile.TemporaryDirectory(prefix="ejecucion-codex-") as temp_dir:
            isolated_home = Path(temp_dir) / "codex-home"
            isolated_home.mkdir()
            if self.auth_file.is_file():
                try:
                    (isolated_home / "auth.json").symlink_to(self.auth_file)
                except OSError as error:
                    raise ExecutionTestError(
                        "No se pudo enlazar en solo lectura el archivo de autenticación de Codex."
                    ) from error
            child_env = os.environ.copy()
            child_env["CODEX_HOME"] = str(isolated_home)
            try:
                process = await asyncio.create_subprocess_exec(
                    *command,
                    cwd=temp_dir,
                    env=child_env,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout_bytes, stderr_bytes = await process.communicate(prompt.encode("utf-8"))
            except asyncio.CancelledError:
                if process is not None and process.returncode is None:
                    try:
                        process.kill()
                    except ProcessLookupError:
                        pass
                    await process.wait()
                raise
            except OSError as error:
                raise ExecutionTestError(f"No se pudo iniciar Codex CLI: {error}") from error
        wall_ms = round((time.perf_counter() - wall_started) * 1000, 3)
        client_finished = log.elapsed_ms()
        parsed = parse_codex_events(
            stdout_bytes.decode("utf-8", "replace"),
            sanitize_codex_stderr(stderr_bytes.decode("utf-8", "replace"), temp_dir),
            process.returncode if process is not None else 1,
        )
        return {
            "request": {"system": SYSTEM_PROMPT, "user": user_message},
            "content": parsed["content"],
            "model_reported": self.model,
            "client_started_ms": client_started,
            "client_finished_ms": client_finished,
            "wall_ms": wall_ms,
            "usage": parsed["usage"],
            "event_types": parsed["event_types"],
            "completed_item_types": parsed["completed_item_types"],
            "trace_events": parsed["trace_events"],
            "stderr": parsed["stderr"],
        }


class FakeWorker:
    def __init__(self, delay_s: float = 0.06, fail_task: str | None = None, wrong_task_id: bool = False) -> None:
        self.delay_s = delay_s
        self.fail_task = fail_task
        self.wrong_task_id = wrong_task_id

    async def generate(self, case: dict[str, Any], subtask: dict[str, Any], log: EventLog) -> dict[str, Any]:
        await asyncio.sleep(self.delay_s)
        if subtask["id"] == self.fail_task:
            raise ExecutionTestError("fallo simulado del agente")
        value = expected_for(case, subtask)
        if self.wrong_task_id:
            value["task_id"] = "1"
        return {"request": {"system": "fake", "user": build_prompt(case, subtask)}, "content": json.dumps(value), "client_started_ms": None, "client_finished_ms": None, "wall_ms": self.delay_s * 1000}


def local_coordinator_check(case: dict[str, Any]) -> dict[str, Any]:
    evidence_checks = {item["check"] for item in case["context"]["evidence"]}
    missing = [check for check in case["required_checks"] if check not in evidence_checks]
    return {"required_checks": case["required_checks"], "missing_evidence_for": missing, "ready_to_synthesize": not missing}


def intervals_overlap(first: dict[str, Any], second: dict[str, Any]) -> bool:
    if first.get("started_ms") is None or second.get("started_ms") is None:
        return False
    return max(first["started_ms"], second["started_ms"]) < min(first["finished_ms"], second["finished_ms"])


async def execute_task(
    case: dict[str, Any],
    subtask: dict[str, Any],
    worker: Any,
    log: EventLog,
    timeout_s: float,
    states: dict[str, str],
) -> dict[str, Any]:
    task_id = subtask["id"]
    states[task_id] = "running"
    log.add("task_started", task_id=task_id, state="running")
    started = log.elapsed_ms()
    try:
        if isinstance(worker, OllamaWorker):
            response = await asyncio.wait_for(asyncio.to_thread(worker.generate, case, subtask, log), timeout=timeout_s + 2)
        else:
            response = await asyncio.wait_for(worker.generate(case, subtask, log), timeout=timeout_s)
    except asyncio.TimeoutError:
        states[task_id] = "timed_out"
        log.add("task_timed_out", task_id=task_id, state="timed_out", timeout_s=timeout_s)
        return {"task_id": task_id, "state": "timed_out", "started_ms": started, "finished_ms": log.elapsed_ms()}
    except Exception as error:  # noqa: BLE001 - la traza debe conservar el fallo individual y continuar.
        states[task_id] = "failed"
        log.add("task_failed", task_id=task_id, state="failed", error=str(error))
        return {"task_id": task_id, "state": "failed", "started_ms": started, "finished_ms": log.elapsed_ms(), "error": str(error)}

    validation = validate_output(response["content"], expected_for(case, subtask))
    states[task_id] = "completed"
    finished = log.elapsed_ms()
    log.add("task_completed", task_id=task_id, state="completed", output_valid=validation["matches_case"])
    return {
        "task_id": task_id,
        "state": "completed",
        "started_ms": started,
        "finished_ms": finished,
        "response": response,
        "validation": validation,
    }


async def run_pattern(name: str, case: dict[str, Any], worker: Any, timeout_s: float, fake_local_delay_s: float = 0) -> dict[str, Any]:
    log = EventLog()
    tasks = {item["id"]: item for item in case["subtasks"]}
    states = {task_id: "pending" for task_id in tasks}
    log.add("pattern_started", pattern=name, task_states=dict(states))
    task_results: dict[str, dict[str, Any]] = {}
    local_result = None
    local_interval = {"started_ms": None, "finished_ms": None}

    async def run_local_work() -> None:
        nonlocal local_result
        local_interval["started_ms"] = log.elapsed_ms()
        log.add("coordinator_work_started", work=case["local_coordinator_work"])
        if fake_local_delay_s:
            await asyncio.sleep(fake_local_delay_s)
        local_result = local_coordinator_check(case)
        local_interval["finished_ms"] = log.elapsed_ms()
        log.add("coordinator_work_completed", result=local_result)

    if name == "sequential":
        task_results["A"] = await execute_task(case, tasks["A"], worker, log, timeout_s, states)
        task_results["B"] = await execute_task(case, tasks["B"], worker, log, timeout_s, states)
        await run_local_work()
    elif name == "background":
        task_results["A"] = await execute_task(case, tasks["A"], worker, log, timeout_s, states)
        log.add("background_task_created", task_id="B", state="pending")
        background_task = asyncio.create_task(execute_task(case, tasks["B"], worker, log, timeout_s, states))
        await asyncio.sleep(0)  # Permite que B inicie antes del trabajo local del coordinador.
        await run_local_work()
        task_results["B"] = await background_task
        log.add("background_result_collected", task_id="B", state=task_results["B"]["state"])
    elif name == "parallel":
        task_a = asyncio.create_task(execute_task(case, tasks["A"], worker, log, timeout_s, states))
        task_b = asyncio.create_task(execute_task(case, tasks["B"], worker, log, timeout_s, states))
        await asyncio.sleep(0)  # Agenda ambas llamadas antes de que el coordinador haga su parte local.
        await run_local_work()
        task_results["A"], task_results["B"] = await asyncio.gather(task_a, task_b)
        log.add("fan_in_completed", task_ids=["A", "B"])
    else:
        raise ValueError(f"Política de ejecución desconocida: {name}")

    log.add("synthesis_started", task_states=dict(states))
    local_ok = bool(local_result and local_result["ready_to_synthesize"])
    tasks_valid = all(
        task_results.get(task_id, {}).get("state") == "completed"
        and task_results[task_id].get("validation", {}).get("matches_case") is True
        for task_id in tasks
    )
    all_calls_completed = all(task_results.get(task_id, {}).get("state") == "completed" for task_id in tasks)
    all_checks_pass = tasks_valid and local_ok and all(
        task_results[task_id]["validation"]["observed"]["value"] is True for task_id in tasks
    )
    final = {
        "status": "complete" if tasks_valid and local_ok else "needs_review" if all_calls_completed and local_ok else "partial_or_failed",
        "recommendation": "GO" if all_checks_pass else "HOLD",
        "owner": "coordinator",
        "task_states": dict(states),
        "evidence_ids": [
            task_results[task_id].get("validation", {}).get("observed", {}).get("evidence_id")
            for task_id in tasks if task_results.get(task_id, {}).get("validation", {}).get("valid_json")
        ],
        "failed_or_missing_tasks": [task_id for task_id in tasks if not task_results.get(task_id, {}).get("validation", {}).get("matches_case")],
    }
    log.add("final_synthesis", result=final)

    client_intervals = []
    for task in task_results.values():
        response = task.get("response", {})
        if response.get("client_started_ms") is not None:
            client_intervals.append({"task_id": task["task_id"], "started_ms": response["client_started_ms"], "finished_ms": response["client_finished_ms"]})
    request_overlap = len(client_intervals) > 1 and intervals_overlap(client_intervals[0], client_intervals[1])
    task_intervals = [
        {"task_id": item["task_id"], "started_ms": item["started_ms"], "finished_ms": item["finished_ms"]}
        for item in task_results.values()
    ]
    local_work_overlaps = {
        task_id: intervals_overlap(task_result, local_interval)
        for task_id, task_result in task_results.items()
    }
    log.add("pattern_finished", pattern=name, recommendation=final["recommendation"], request_windows_overlap=request_overlap)
    return {
        "pattern": name,
        "duration_ms": log.elapsed_ms(),
        "task_intervals": task_intervals,
        "client_request_intervals": client_intervals,
        "request_windows_overlap_at_client": request_overlap,
        "local_work_overlaps_tasks": local_work_overlaps,
        "local_work_interval": local_interval,
        "task_states": dict(states),
        "local_coordinator_result": local_result,
        "tasks": task_results,
        "final_response": final,
        "events": log.events,
    }


async def run_all(case: dict[str, Any], worker: Any, timeout_s: float, fake_local_delay_s: float = 0) -> list[dict[str, Any]]:
    results = []
    for name in ("sequential", "background", "parallel"):
        results.append(await run_pattern(name, case, worker, timeout_s, fake_local_delay_s))
    return results


async def check_failure_paths(case: dict[str, Any]) -> None:
    log = EventLog()
    states = {"A": "pending"}
    task = await execute_task(case, case["subtasks"][0], FakeWorker(fail_task="A"), log, 1, states)
    assert task["state"] == "failed" and states["A"] == "failed"
    log = EventLog()
    states = {"A": "pending"}
    task = await execute_task(case, case["subtasks"][0], FakeWorker(delay_s=0.1), log, 0.001, states)
    assert task["state"] == "timed_out" and states["A"] == "timed_out"
    assert sum(event["event"] == "task_timed_out" for event in log.events) == 1
    mismatch = await run_pattern("sequential", case, FakeWorker(wrong_task_id=True), timeout_s=1)
    assert mismatch["final_response"]["status"] == "needs_review"
    assert all(state == "completed" for state in mismatch["task_states"].values())


async def self_check(case: dict[str, Any]) -> None:
    worker = FakeWorker(delay_s=0.06)
    patterns = await run_all(case, worker, timeout_s=1, fake_local_delay_s=0.02)
    by_name = {item["pattern"]: item for item in patterns}
    assert set(by_name) == {"sequential", "background", "parallel"}
    assert all(item["final_response"]["recommendation"] == "HOLD" for item in patterns)
    assert by_name["sequential"]["tasks"]["A"]["finished_ms"] <= by_name["sequential"]["tasks"]["B"]["started_ms"]
    assert intervals_overlap(by_name["background"]["tasks"]["B"], by_name["background"]["local_work_interval"])
    assert intervals_overlap(by_name["parallel"]["tasks"]["A"], by_name["parallel"]["tasks"]["B"])
    await check_failure_paths(case)


async def live_run(
    case: dict[str, Any], timeout_s: float, base_url: str = BASE_URL,
    model: str = MODEL, max_tokens: int = MAX_TOKENS,
) -> dict[str, Any]:
    worker = OllamaWorker(base_url=base_url, model=model, timeout=timeout_s, max_tokens=max_tokens)
    runtime = await asyncio.to_thread(worker.preflight)
    patterns = await run_all(case, worker, timeout_s)
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "experiment": "secuencial, segundo plano y fan-out paralelo en Ollama local",
        "case_id": case["case_id"],
        "runtime": runtime,
        "model_requested": model,
        "settings": {
            "temperature": 0,
            "seed": 61,
            "num_ctx": NUM_CTX,
            "num_predict": max_tokens,
            "think": False,
            "timeout_seconds": timeout_s,
            "max_concurrent_model_requests": 2,
            "repetitions_per_pattern": 1,
            "requests_per_pattern": 2,
        },
        "patterns": patterns,
        "limitations": [
            "Una ejecución por patrón es una observación, no un benchmark.",
            "Las ventanas de petición se miden en el cliente; el runtime puede ejecutar inferencias simultáneamente o encolarlas.",
            "Una salida correcta en este caso sintético no mide la calidad general del modelo.",
            "El modo live envía hasta dos peticiones concurrentes solo al Ollama de loopback y no descarga modelos.",
        ],
    }


def load_qwen_reference(case: dict[str, Any], path: Path) -> dict[str, Any]:
    try:
        reference = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExecutionTestError(f"No se puede leer el resultado Qwen de referencia: {error}") from error
    if reference.get("case_id") != case["case_id"]:
        raise ExecutionTestError("El resultado Qwen no corresponde al mismo case_id.")
    patterns = {row.get("pattern"): row for row in reference.get("patterns", []) if isinstance(row, dict)}
    if set(patterns) != {"sequential", "background", "parallel"}:
        raise ExecutionTestError("La referencia Qwen no contiene las tres políticas esperadas.")
    for pattern_name, pattern in patterns.items():
        recorded_tasks = pattern.get("tasks", {})
        for subtask in case["subtasks"]:
            recorded = recorded_tasks.get(subtask["id"], {})
            response = recorded.get("response", {})
            request = response.get("request", {})
            validation = recorded.get("validation", {})
            if request.get("system") != SYSTEM_PROMPT or request.get("user") != build_prompt(case, subtask):
                raise ExecutionTestError(
                    f"El prompt Qwen de {pattern_name}/{subtask['id']} no coincide con el caso y la rúbrica actuales."
                )
            if validation.get("expected") != expected_for(case, subtask):
                raise ExecutionTestError(
                    f"La respuesta esperada Qwen de {pattern_name}/{subtask['id']} no coincide con el evaluador actual."
                )
    return reference


def summarize_pattern(pattern: dict[str, Any]) -> dict[str, Any]:
    tasks = pattern.get("tasks", {})
    valid_count = sum(
        task.get("validation", {}).get("matches_case") is True
        for task in tasks.values()
    )
    return {
        "policy": pattern["pattern"],
        "accepted_task_count": valid_count,
        "task_count": len(tasks),
        "final_status": pattern.get("final_response", {}).get("status"),
        "recommendation": pattern.get("final_response", {}).get("recommendation"),
        "task_request_windows_overlap_at_client": pattern.get("request_windows_overlap_at_client"),
        "background_b_overlapped_local_work": (
            pattern.get("local_work_overlaps_tasks", {}).get(
                "B", intervals_overlap(pattern.get("tasks", {}).get("B", {}), pattern.get("local_work_interval", {}))
            ) if pattern["pattern"] == "background" else None
        ),
    }


async def codex_comparison_run(
    case: dict[str, Any], timeout_s: float, model: str, qwen_reference_path: Path,
) -> dict[str, Any]:
    qwen_reference = load_qwen_reference(case, qwen_reference_path)
    worker = CodexWorker(model=model)
    patterns = await run_all(case, worker, timeout_s)
    comparisons = []
    qwen_by_name = {row["pattern"]: row for row in qwen_reference["patterns"]}
    for codex_pattern in patterns:
        policy = codex_pattern["pattern"]
        comparisons.append({
            "policy": policy,
            "qwen": summarize_pattern(qwen_by_name[policy]),
            "codex": summarize_pattern(codex_pattern),
        })
    calls = [
        {
            "pattern": pattern["pattern"],
            "task_id": task_id,
            "state": task.get("state"),
            "request": task.get("response", {}).get("request"),
            "response": task.get("response", {}).get("content"),
            "validation": task.get("validation"),
            "wall_ms": task.get("response", {}).get("wall_ms"),
            "usage": task.get("response", {}).get("usage"),
            "event_types": task.get("response", {}).get("event_types"),
            "completed_item_types": task.get("response", {}).get("completed_item_types"),
            "trace_events": task.get("response", {}).get("trace_events"),
            "stderr": task.get("response", {}).get("stderr"),
            "error": task.get("error"),
        }
        for pattern in patterns
        for task_id, task in pattern["tasks"].items()
    ]
    reference_bytes = qwen_reference_path.read_bytes()
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "experiment": "comparación de ejecución secuencial, segundo plano y fan-out paralelo: Qwen/Ollama frente a Codex CLI",
        "case_id": case["case_id"],
        "case": case,
        "protocol": {
            "policies": ["sequential", "background", "parallel"],
            "calls_per_provider": 6,
            "calls_per_policy": 2,
            "repetitions_per_policy": 1,
            "max_concurrent_codex_processes": 2,
            "orchestrator": "Python externo común; sin subagentes nativos Codex",
            "qwen_reference_file": qwen_reference_path.name,
            "qwen_reference_sha256": hashlib.sha256(reference_bytes).hexdigest(),
        },
        "codex_runtime": worker.runtime,
        "codex_settings": {
            "sandbox": "read-only",
            "session": "ephemeral",
            "user_config": "ignored",
            "reasoning_effort": "none",
            "timeout_seconds_per_call": timeout_s,
            "output_token_cap": "no comparable cap set by this Codex CLI invocation",
        },
        "qwen_reference": qwen_reference,
        "codex_patterns": patterns,
        "codex_calls": calls,
        "comparison": comparisons,
        "limitations": [
            "Una pasada por política y caso sintético no es un benchmark ni permite generalizar calidad.",
            "Las ventanas medidas para Codex corresponden a procesos CLI en el cliente; no revelan si el servicio solapa inferencias internamente.",
            "El trabajo local C es muy breve; el patrón de segundo plano demuestra estado y planificación, no una mejora de latencia apreciable.",
            "Qwen y Codex usan runtimes/arneses distintos; Codex no tiene aquí un límite de generación equivalente a num_predict=96.",
            "El resultado Qwen se reutiliza sin volver a llamar a Ollama; su prompt y contrato se cotejan con el caso actual antes de ejecutar Codex.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--self-check", action="store_true", help="Comprueba estados, solapamientos, timeout y parsing simulado; no usa proveedores")
    mode.add_argument("--live", action="store_true", help="Ejecuta una muestra con el proveedor seleccionado")
    parser.add_argument("--provider", choices=("ollama", "codex"), default="ollama", help="Ollama mantiene la modalidad live original; Codex genera la comparación con la referencia Qwen guardada")
    parser.add_argument("--case", type=Path, default=CASE_PATH, help="Archivo JSON del caso sintético")
    parser.add_argument("--output", type=Path, default=None, help="Ruta de salida; por defecto se elige según proveedor")
    parser.add_argument("--timeout", type=float, default=REQUEST_TIMEOUT_S, help="Timeout por tarea; entre 0 y 300 segundos")
    parser.add_argument("--ollama-url", default=BASE_URL, help="URL local de Ollama; solo loopback")
    parser.add_argument("--qwen-model", default=MODEL, help="Modelo local de Ollama")
    parser.add_argument("--max-tokens", type=int, default=MAX_TOKENS, help="num_predict para Qwen; Codex no tiene un límite equivalente en este ejecutor")
    parser.add_argument("--codex-model", default=CODEX_MODEL, help="Modelo de Codex CLI")
    parser.add_argument("--qwen-reference", type=Path, default=RESULTS_PATH, help="JSON Qwen que se coteja y conserva en la comparación Codex")
    args = parser.parse_args()
    try:
        case = load_case(args.case)
        if args.self_check:
            asyncio.run(self_check(case))
            fake_stdout = "\n".join([
                json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps({"ok": True})}}),
                json.dumps({"type": "turn.completed", "usage": {"output_tokens": 1}}),
            ])
            parsed = parse_codex_events(fake_stdout, "", 0)
            assert json.loads(parsed["content"]) == {"ok": True} and parsed["usage"]["output_tokens"] == 1
            sample_path = f"{tempfile.gettempdir()}/ejecucion-codex-xyz/codex-home"
            sanitized = sanitize_codex_stderr(sample_path, f"{tempfile.gettempdir()}/ejecucion-codex-xyz")
            assert "ejecucion-codex-xyz" not in sanitized and tempfile.gettempdir() not in sanitized
            print("Self-check correcto: políticas, solapamientos, fallo, timeout único y parsing Codex simulados; no se consultaron proveedores.")
            return 0
        if args.timeout <= 0 or args.timeout > 300:
            raise ExecutionTestError("--timeout debe estar entre 0 y 300 segundos.")
        if args.max_tokens <= 0:
            raise ExecutionTestError("--max-tokens debe ser un entero positivo.")
        if args.provider == "ollama":
            results = asyncio.run(live_run(case, args.timeout, args.ollama_url, args.qwen_model, args.max_tokens))
            output_path = args.output or RESULTS_PATH
        else:
            results = asyncio.run(codex_comparison_run(case, args.timeout, args.codex_model, args.qwen_reference))
            output_path = args.output or COMPARISON_PATH
            for row in results["comparison"]:
                print(
                    f"{row['policy']}: Qwen={row['qwen']['final_status']}/{row['qwen']['recommendation']} "
                    f"({row['qwen']['accepted_task_count']}/{row['qwen']['task_count']} tareas válidas); "
                    f"Codex={row['codex']['final_status']}/{row['codex']['recommendation']} "
                    f"({row['codex']['accepted_task_count']}/{row['codex']['task_count']} tareas válidas)"
                )
        output_path.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Resultados escritos en {output_path}")
    except (ExecutionTestError, OSError, ValueError) as error:
        parser.exit(2, f"Error: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
