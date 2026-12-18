#!/usr/bin/env python3
"""Repite con Codex CLI la evaluación 6.5 y compara con la traza Qwen guardada.

La orquestación de los dos especialistas la realiza este programa. No inicia ni
afirma medir subagentes nativos de Codex. --self-check no usa red ni modelos.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
QWEN_PATH = HERE / "5_resultados_colaboracion.json"
OUTPUT_PATH = HERE / "5_resultados_comparacion.json"
EVALUATOR_PATH = HERE / "5_evaluar_colaboracion.py"
DEFAULT_MODEL = "gpt-6-luna"
DEFAULT_TIMEOUT = 300


class ComparisonError(Exception):
    """Error controlado de configuración, referencia o ejecución de Codex."""


def load_evaluator():
    spec = importlib.util.spec_from_file_location("evaluador_65", EVALUATOR_PATH)
    if spec is None or spec.loader is None:
        raise ComparisonError("No se pudo cargar el evaluador común de 6.5.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


EVAL = load_evaluator()


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ComparisonError(f"No se puede leer JSON en {path.name}: {error}") from error
    if not isinstance(value, dict):
        raise ComparisonError(f"{path.name} debe contener un objeto JSON.")
    return value


def expected_requests(case: dict[str, Any], repetition: int) -> dict[str, tuple[str, str, str]]:
    system, user = EVAL.prompt_for_single(case)
    requests = {"single_agent": (system, user, "single")}
    for role in ("backup_specialist", "integrity_specialist"):
        system, user = EVAL.prompt_for_specialist(case, role)
        requests[role] = (system, user, "team")
    return requests


def validate_qwen_reference(qwen: dict[str, Any], case: dict[str, Any], repetitions: int) -> None:
    if qwen.get("case_id") != case.get("case_id") or qwen.get("case") != case:
        raise ComparisonError("La referencia Qwen no coincide exactamente con el caso actual.")
    rows = qwen.get("results")
    if not isinstance(rows, list) or len(rows) != repetitions:
        raise ComparisonError(f"Se esperaban {repetitions} repeticiones Qwen para una comparación emparejada.")
    for index, row in enumerate(rows):
        if row.get("repetition") != index + 1:
            raise ComparisonError("El orden o número de repeticiones Qwen no es el esperado.")
        calls_by_role = {
            call.get("role"): call
            for condition in (row.get("single", {}), row.get("team", {}))
            for call in condition.get("calls", [])
        }
        expected = expected_requests(case, index)
        if set(calls_by_role) != set(expected):
            raise ComparisonError(f"La repetición Qwen {index + 1} no contiene los tres roles requeridos.")
        for role, (system, user, _condition) in expected.items():
            if calls_by_role[role].get("request") != {"system": system, "user": user}:
                raise ComparisonError(f"El prompt Qwen de {role} en la repetición {index + 1} no coincide.")


def parse_events(stdout: str, stderr: str, returncode: int, temp_dir: str) -> dict[str, Any]:
    events: list[dict[str, Any]] = []
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            events.append(event)
    if returncode != 0:
        message = stderr.strip()[-1200:] or stdout[-1200:]
        raise ComparisonError(f"Codex CLI terminó con código {returncode}: {sanitize(message, temp_dir)}")
    messages = [
        event.get("item", {}).get("text", "")
        for event in events
        if event.get("type") == "item.completed" and event.get("item", {}).get("type") == "agent_message"
    ]
    if not messages:
        raise ComparisonError("Codex CLI no emitió un evento final agent_message.")
    turns = [event for event in events if event.get("type") == "turn.completed"]
    return {
        "content": messages[-1],
        "usage": turns[-1].get("usage", {}) if turns else {},
        "event_types": [event.get("type") for event in events],
        "completed_item_types": [
            event.get("item", {}).get("type") for event in events if event.get("type") == "item.completed"
        ],
        "trace_events": [
            {key: value for key, value in event.items() if key != "thread_id"} for event in events
        ],
        "stderr": sanitize(stderr, temp_dir),
    }


def sanitize(value: str, temp_dir: str) -> str:
    result = value.replace(temp_dir, "<CODEX_RUN_TEMP>")
    result = result.replace(tempfile.gettempdir(), "<SYSTEM_TEMP>")
    home = str(Path.home())
    if home:
        result = result.replace(home, "<USER_HOME>")
    return result


class CodexClient:
    def __init__(self, model: str, timeout: int) -> None:
        self.path = shutil.which("codex")
        if not self.path:
            raise ComparisonError("No se encontró Codex CLI en PATH.")
        configured_home = os.environ.get("CODEX_HOME")
        self.auth_file = (Path(configured_home) if configured_home else Path.home() / ".codex") / "auth.json"
        self.api_key_available = bool(os.environ.get("OPENAI_API_KEY"))
        if not self.auth_file.is_file() and not self.api_key_available:
            raise ComparisonError("Codex necesita auth.json o OPENAI_API_KEY; no se encontró una credencial disponible.")
        try:
            version = subprocess.run([self.path, "--version"], capture_output=True, text=True, timeout=10, check=False)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ComparisonError(f"No se pudo comprobar Codex CLI: {error}") from error
        if version.returncode != 0:
            raise ComparisonError(f"Falló codex --version: {version.stderr.strip()}")
        self.model = model
        self.timeout = timeout
        self.runtime = {"name": "Codex CLI", "version": version.stdout.strip(), "model": model}

    def generate(self, system: str, user: str, repetition: int, role: str) -> dict[str, Any]:
        # Codex CLI recibe un prompt inicial; el mensaje system se preserva como
        # instrucción textual y queda registrado separado para comparar entradas.
        prompt = f"{system}\n\n{user}"
        command = [
            self.path, "exec", "--model", self.model, "--sandbox", "read-only", "--ephemeral",
            "--skip-git-repo-check", "--ignore-user-config", "-c", "model_reasoning_effort=none", "--json", "-",
        ]
        started = time.monotonic_ns()
        try:
            with tempfile.TemporaryDirectory(prefix="agentes-65-codex-") as temp_dir:
                isolated_home = Path(temp_dir) / "codex-home"
                isolated_home.mkdir()
                if self.auth_file.is_file():
                    (isolated_home / "auth.json").symlink_to(self.auth_file)
                child_env = os.environ.copy()
                child_env["CODEX_HOME"] = str(isolated_home)
                process = subprocess.run(
                    command,
                    input=prompt,
                    text=True,
                    cwd=temp_dir,
                    env=child_env,
                    capture_output=True,
                    timeout=self.timeout,
                    check=False,
                )
                parsed = parse_events(process.stdout, process.stderr, process.returncode, temp_dir)
        except subprocess.TimeoutExpired as error:
            raise ComparisonError(f"Codex superó el timeout de {self.timeout} s en {role}.") from error
        except OSError as error:
            raise ComparisonError(f"No se pudo iniciar Codex para {role}: {error}") from error
        return {
            "role": role,
            "repetition": repetition + 1,
            "request": {"system": system, "user": user, "codex_prompt": prompt},
            "content": parsed["content"],
            "model_reported": self.model,
            "wall_ms": round((time.monotonic_ns() - started) / 1_000_000, 3),
            "usage": parsed["usage"],
            "event_types": parsed["event_types"],
            "completed_item_types": parsed["completed_item_types"],
            "trace_events": parsed["trace_events"],
            "stderr": parsed["stderr"],
        }


def run_codex(case: dict[str, Any], repetitions: int, model: str, timeout: int) -> dict[str, Any]:
    client = CodexClient(model, timeout)
    rows = []
    total_calls = repetitions * 3
    completed_calls = 0
    for repetition in range(repetitions):
        expected = expected_requests(case, repetition)
        order = ("single", "team") if repetition % 2 == 0 else ("team", "single")
        calls: dict[str, dict[str, Any]] = {}
        condition_results: dict[str, dict[str, Any]] = {}
        for condition_name in order:
            roles = ("single_agent",) if condition_name == "single" else ("backup_specialist", "integrity_specialist")
            role_calls = []
            for role in roles:
                system, user, _ = expected[role]
                print(f"Codex {completed_calls + 1}/{total_calls}: repetición {repetition + 1}, {role}…", flush=True)
                call = client.generate(system, user, repetition, role)
                completed_calls += 1
                print(f"  completada en {call['wall_ms'] / 1000:.2f} s", flush=True)
                calls[role] = call
                role_calls.append(call)
            if condition_name == "single":
                evaluated = EVAL.evaluate_single(role_calls[0]["content"], case)
            else:
                evaluated = EVAL.evaluate_team(role_calls[0]["content"], role_calls[1]["content"], case)
            condition_results[condition_name] = {
                "calls": role_calls,
                **evaluated,
                "score": EVAL.score(evaluated),
            }
        rows.append({
            "repetition": repetition + 1,
            "execution_order": list(order),
            "single": condition_results["single"],
            "team": condition_results["team"],
        })
    return {
        "runtime": client.runtime,
        "settings": {
            "repetitions": repetitions,
            "requests_total": repetitions * 3,
            "requests_sequential": True,
            "reasoning_effort": "none",
            "sandbox": "read-only",
            "session": "ephemeral",
            "system_user_messages": "concatenated into one initial prompt for Codex CLI",
            "output_token_cap": "not set; this Codex CLI invocation has no equivalent to Ollama num_predict",
            "timeout_seconds_per_call": timeout,
        },
        "results": rows,
    }


def compare(qwen: dict[str, Any], codex: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for qrow, crow in zip(qwen["results"], codex["results"], strict=True):
        conditions = {}
        for name in ("single", "team"):
            qscore, cscore = qrow[name]["score"], crow[name]["score"]
            conditions[name] = {
                "qwen": qscore,
                "codex": cscore,
                "field_accuracy_delta": cscore["fields_correct"] - qscore["fields_correct"],
                "contract_valid_delta": int(cscore["contract_valid"]) - int(qscore["contract_valid"]),
            }
        rows.append({"repetition": qrow["repetition"], "conditions": conditions})
    return {"repetitions": rows}


def self_check(case: dict[str, Any], qwen: dict[str, Any]) -> None:
    validate_qwen_reference(qwen, case, EVAL.REPETITIONS)
    requests = expected_requests(case, 0)
    assert len(requests) == 3
    good_single = json.dumps(case["expected_facts"])
    good_backup = json.dumps({"backup_verified": True, "backup_evidence_id": "E1"})
    good_integrity = json.dumps({"checksum_current_verified": False, "checksum_evidence_id": "E2", "stale_conflict_detected": True, "stale_evidence_id": "E3"})
    single = EVAL.evaluate_single(good_single, case)
    team = EVAL.evaluate_team(good_backup, good_integrity, case)
    assert EVAL.score(single)["contract_valid"] and EVAL.score(team)["contract_valid"]
    assert EVAL.score(single)["decision"] == EVAL.score(team)["decision"] == "HOLD"
    event = {"type": "item.completed", "item": {"type": "agent_message", "text": "{}"}}
    parsed = parse_events(json.dumps(event), "", 0, "/tmp/private")
    assert parsed["content"] == "{}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--self-check", action="store_true", help="valida rúbrica y referencia Qwen; no consulta Codex")
    mode.add_argument("--live", action="store_true", help="ejecuta tres repeticiones con Codex y compara con Qwen")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, help="timeout en segundos por llamada")
    parser.add_argument("--repetitions", type=int, default=EVAL.REPETITIONS, choices=range(1, EVAL.REPETITIONS + 1))
    parser.add_argument("--qwen-results", type=Path, default=QWEN_PATH)
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    args = parser.parse_args()
    try:
        case = EVAL.load_case()
        qwen = read_json(args.qwen_results)
        validate_qwen_reference(qwen, case, args.repetitions)
        if args.self_check:
            self_check(case, qwen)
            print("Self-check correcto: prompts Qwen coinciden, rúbrica común y parser Codex; no se llamó al modelo.")
            return 0
        if args.timeout < 1:
            raise ComparisonError("El timeout debe ser positivo.")
        started = datetime.now(timezone.utc).isoformat()
        codex = run_codex(case, args.repetitions, args.model, args.timeout)
        result = {
            "schema_version": 1,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "case_id": case["case_id"],
            "case_sha256": hashlib.sha256(json.dumps(case, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
            "qwen_reference": {"file": args.qwen_results.name, "sha256": hashlib.sha256(args.qwen_results.read_bytes()).hexdigest(), "runtime": qwen.get("runtime"), "settings": qwen.get("settings"), "results": qwen["results"]},
            "codex": codex,
            "comparison": compare(qwen, codex),
            "limitations": [
                "Tres repeticiones de un caso sintético no permiten generalizar a otras tareas o modelos.",
                "El coordinador Python ejecuta las llamadas a Codex y transmite resultados; no se observan ni prueban subagentes nativos de Codex.",
                "El prompt de sistema de cada rol se concatena al prompt inicial, pues esta llamada CLI no separa los mensajes Ollama system/user.",
                "Codex CLI no recibió una seed y no se fijó un límite de generación equivalente a Ollama num_predict.",
                "Los tiempos y tokens de Ollama local y Codex CLI con servicio remoto no son comparables directamente.",
            ],
            "started_at": started,
        }
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Resultados escritos en {args.output}")
        return 0
    except (ComparisonError, EVAL.EvaluationError, OSError, ValueError, KeyError) as error:
        parser.exit(2, f"Error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
