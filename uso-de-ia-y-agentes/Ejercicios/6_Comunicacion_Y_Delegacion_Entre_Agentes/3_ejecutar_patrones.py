#!/usr/bin/env python3
"""Compara ejecución secuencial, en segundo plano y paralela.

El modo --self-check usa respuestas simuladas, no necesita Ollama y comprueba
estados, solapamiento, timeout y error. El modo --live usa solo Ollama local.
"""

from __future__ import annotations

import argparse
import asyncio
import json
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
BASE_URL = "http://127.0.0.1:11434"
MODEL = "qwen3.5:0.8b"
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
    def __init__(self, base_url: str = BASE_URL, model: str = MODEL, timeout: float = REQUEST_TIMEOUT_S) -> None:
        parsed = urllib.parse.urlparse(base_url)
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ExecutionTestError("La prueba solo permite Ollama local por HTTP en loopback.")
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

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
            "options": {"temperature": 0, "seed": 61, "num_ctx": NUM_CTX, "num_predict": MAX_TOKENS},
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
    log.add("pattern_finished", pattern=name, recommendation=final["recommendation"], request_windows_overlap=request_overlap)
    return {
        "pattern": name,
        "duration_ms": log.elapsed_ms(),
        "task_intervals": task_intervals,
        "client_request_intervals": client_intervals,
        "request_windows_overlap_at_client": request_overlap,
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


async def live_run(case: dict[str, Any], timeout_s: float) -> dict[str, Any]:
    worker = OllamaWorker(timeout=timeout_s)
    runtime = await asyncio.to_thread(worker.preflight)
    patterns = await run_all(case, worker, timeout_s)
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "experiment": "secuencial, segundo plano y fan-out paralelo en Ollama local",
        "case_id": case["case_id"],
        "runtime": runtime,
        "model_requested": MODEL,
        "settings": {
            "temperature": 0,
            "seed": 61,
            "num_ctx": NUM_CTX,
            "num_predict": MAX_TOKENS,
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--self-check", action="store_true", help="Comprueba estados y solapamientos con workers simulados; no usa Ollama")
    mode.add_argument("--live", action="store_true", help="Ejecuta una muestra limitada con Qwen 0.8B en Ollama local")
    parser.add_argument("--case", type=Path, default=CASE_PATH, help="Archivo JSON del caso sintético")
    parser.add_argument("--output", type=Path, default=RESULTS_PATH, help="Ruta del JSON de resultados live")
    parser.add_argument("--timeout", type=float, default=REQUEST_TIMEOUT_S, help="Timeout por llamada al modelo, en segundos")
    args = parser.parse_args()
    try:
        case = load_case(args.case)
        if args.self_check:
            asyncio.run(self_check(case))
            print("Self-check correcto: orden, solapamiento, timeout y fallo simulado verificados; Ollama no se consultó.")
            return 0
        if args.timeout <= 0 or args.timeout > 90:
            raise ExecutionTestError("--timeout debe estar entre 0 y 90 segundos.")
        results = asyncio.run(live_run(case, args.timeout))
        args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Resultados escritos en {args.output}")
    except (ExecutionTestError, OSError, ValueError) as error:
        parser.exit(2, f"Error: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
