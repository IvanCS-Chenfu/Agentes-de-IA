#!/usr/bin/env python3
"""Compara Qwen y Codex usando mensajes y artefactos en dos topologías.

La coordinación y el transporte son código local. Los modelos solo resuelven
el mismo encargo sintético; las comprobaciones de permisos no se delegan al LLM.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
CASE_PATH = HERE / "4_caso_canales.json"
RESULTS_PATH = HERE / "4_resultados_modelos_canales.json"
BASE_URL = "http://127.0.0.1:11434"
QWEN_MODEL = "qwen3.5:0.8b"
CODEX_MODEL = "gpt-6-luna"
QWEN_TIMEOUT_S = 60.0
CODEX_TIMEOUT_S = 120.0
MAX_TOKENS = 128
NUM_CTX = 2048
MIN_AVAILABLE_MEMORY_BYTES = 3 * 1024**3
SYSTEM_PROMPT = (
    "Eres el trabajador de una tarea de revisión. Usa únicamente task y evidence "
    "del mensaje recibido. Copia exactamente task_id; state debe ser completed; "
    "value debe ser el booleano de la evidencia y evidence_id su identificador. "
    "Devuelve un único objeto JSON sin Markdown y con exactamente las claves "
    "task_id, state, value y evidence_id. No añadas explicación ni campos extra."
)
TOPOLOGIES = (
    ("same_harness", "message"),
    ("same_harness", "artifact"),
    ("separate_processes_http_loopback", "message"),
    ("separate_processes_http_loopback", "artifact"),
)
PROVIDERS = ("qwen", "codex")


_SPEC = importlib.util.spec_from_file_location("channels_base", HERE / "4_comparar_canales.py")
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError("No se puede cargar el ejercicio base de canales.")
BASE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = BASE
_SPEC.loader.exec_module(BASE)


class ModelChannelError(RuntimeError):
    """Error controlado al iniciar o consultar un proveedor/modelo."""


def build_user_prompt(message: dict[str, Any]) -> str:
    return "\n\n".join([
        SYSTEM_PROMPT,
        "Resuelve esta tarea usando los datos estructurados adjuntos.",
        "ENTRADA JSON:",
        json.dumps(message, ensure_ascii=False, indent=2),
    ])


def validate_output(content: str, expected: dict[str, Any]) -> dict[str, Any]:
    try:
        observed = json.loads(content)
    except json.JSONDecodeError as error:
        return {"accepted": False, "valid_json": False, "error": str(error), "observed": None}
    if not isinstance(observed, dict):
        return {"accepted": False, "valid_json": False, "error": "la salida no es un objeto JSON", "observed": observed}
    exact_keys = set(observed) == set(expected)
    value_is_bool = isinstance(observed.get("value"), bool)
    matches = exact_keys and value_is_bool and observed == expected
    return {
        "accepted": matches,
        "valid_json": True,
        "exact_keys": exact_keys,
        "boolean_value": value_is_bool,
        "matches_expected": matches,
        "expected": expected,
        "observed": observed,
    }


class QwenClient:
    def __init__(self, base_url: str, model: str, timeout: float, max_tokens: int) -> None:
        parsed = urllib.parse.urlparse(base_url)
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ModelChannelError("Ollama solo se permite por HTTP en loopback.")
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.runtime: dict[str, Any] | None = None

    def request(self, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}", data=data,
            headers={"Content-Type": "application/json"} if data is not None else {},
            method="POST" if data is not None else "GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            raise ModelChannelError(f"No se pudo consultar Ollama en {path}: {error}") from error
        if not isinstance(result, dict):
            raise ModelChannelError("Ollama devolvió una respuesta que no es un objeto JSON.")
        return result

    def preflight(self) -> dict[str, Any]:
        version = self.request("/api/version")
        tags = self.request("/api/tags")
        names = [entry.get("name") for entry in tags.get("models", []) if isinstance(entry, dict)]
        if self.model not in names:
            raise ModelChannelError(f"{self.model} no está instalado; el ejecutor no descarga modelos.")
        self.runtime = {"name": "Ollama", "version": version.get("version", "desconocida"), "model": self.model}
        return self.runtime

    def generate(self, message: dict[str, Any]) -> dict[str, Any]:
        request_data = {"prompt": build_user_prompt(message)}
        started = time.monotonic_ns()
        response = self.request("/api/chat", {
            "model": self.model,
            "messages": [{"role": "user", "content": request_data["prompt"]}],
            "stream": False,
            "think": False,
            "keep_alive": "5m",
            "options": {
                "temperature": 0,
                "seed": 61,
                "num_ctx": NUM_CTX,
                "num_predict": self.max_tokens,
            },
        })
        finished = time.monotonic_ns()
        content = response.get("message", {}).get("content")
        if not isinstance(content, str):
            raise ModelChannelError("Ollama no devolvió message.content de tipo texto.")
        return {
            "request": request_data,
            "content": content,
            "model_reported": response.get("model", self.model),
            "wall_ms": round((finished - started) / 1_000_000, 3),
            "total_duration_ns": response.get("total_duration"),
            "load_duration_ns": response.get("load_duration"),
            "prompt_eval_count": response.get("prompt_eval_count"),
            "eval_count": response.get("eval_count"),
            "error": None,
        }


def parse_codex_events(stdout: str, stderr: str, returncode: int) -> dict[str, Any]:
    events: list[dict[str, Any]] = []
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            events.append(event)
    if returncode != 0:
        raise ModelChannelError(f"Codex CLI terminó con código {returncode}: {stderr.strip()[-1200:] or stdout[-1200:]}")
    messages = [
        event.get("item", {}).get("text", "") for event in events
        if event.get("type") == "item.completed" and event.get("item", {}).get("type") == "agent_message"
    ]
    if not messages:
        raise ModelChannelError("Codex CLI no emitió un evento agent_message final.")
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
    }


def sanitize(value: str, temporary_directory: str) -> str:
    result = value.replace(temporary_directory, "<CODEX_RUN_TEMP>")
    system_temp = tempfile.gettempdir()
    if system_temp:
        result = result.replace(system_temp, "<SYSTEM_TEMP>")
    home = str(Path.home())
    if home:
        result = result.replace(home, "<USER_HOME>")
    return result


class CodexClient:
    def __init__(self, model: str, timeout: float) -> None:
        self.path = shutil.which("codex")
        if not self.path:
            raise ModelChannelError("No se encontró Codex CLI en PATH.")
        try:
            version = subprocess.run([self.path, "--version"], capture_output=True, text=True, timeout=10, check=False)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ModelChannelError(f"No se pudo comprobar Codex CLI: {error}") from error
        if version.returncode != 0:
            raise ModelChannelError(f"Falló codex --version: {version.stderr.strip()}")
        configured_home = os.environ.get("CODEX_HOME")
        self.auth_file = (Path(configured_home) if configured_home else Path.home() / ".codex") / "auth.json"
        self.api_key_available = bool(os.environ.get("OPENAI_API_KEY"))
        if not self.auth_file.is_file() and not self.api_key_available:
            raise ModelChannelError("Codex necesita auth.json o OPENAI_API_KEY; no se encontró una credencial disponible.")
        self.model = model
        self.timeout = timeout
        self.runtime = {"name": "Codex CLI", "version": version.stdout.strip(), "model": model}

    def generate(self, message: dict[str, Any]) -> dict[str, Any]:
        request_data = {"prompt": build_user_prompt(message)}
        prompt = request_data["prompt"]
        command = [
            self.path, "exec", "--model", self.model, "--sandbox", "read-only", "--ephemeral",
            "--skip-git-repo-check", "--ignore-user-config", "-c", "model_reasoning_effort=none", "--json", "-",
        ]
        started = time.monotonic_ns()
        try:
            with tempfile.TemporaryDirectory(prefix="agentes-64-codex-") as temp_dir:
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
                cleaned_stderr = sanitize(process.stderr, temp_dir)
                parsed = parse_codex_events(process.stdout, cleaned_stderr, process.returncode)
        except subprocess.TimeoutExpired as error:
            raise ModelChannelError(f"Codex CLI superó el timeout de {self.timeout:g} s.") from error
        except OSError as error:
            raise ModelChannelError(f"No se pudo iniciar Codex CLI: {error}") from error
        finished = time.monotonic_ns()
        return {
            "request": request_data,
            "content": parsed["content"],
            "model_reported": self.model,
            "wall_ms": round((finished - started) / 1_000_000, 3),
            "usage": parsed["usage"],
            "event_types": parsed["event_types"],
            "completed_item_types": parsed["completed_item_types"],
            "trace_events": parsed["trace_events"],
            "stderr": cleaned_stderr or None,
            "error": None,
        }


class FakeClient:
    """Proveedor determinista para self-check; no consulta modelos."""

    model = "fake"
    runtime = {"name": "FakeClient", "version": "self-check", "model": "fake"}
    max_tokens = MAX_TOKENS
    timeout = CODEX_TIMEOUT_S

    def preflight(self) -> dict[str, Any]:
        return self.runtime

    def generate(self, message: dict[str, Any]) -> dict[str, Any]:
        evidence = message["evidence"]
        content = json.dumps({
            "task_id": message["task_id"],
            "state": "completed",
            "value": evidence["value"],
            "evidence_id": evidence["evidence_id"],
        })
        return {
            "request": {"prompt": build_user_prompt(message)},
            "content": content,
            "model_reported": self.model,
            "wall_ms": 0.0,
            "error": None,
        }


class ModelWorker(BASE.Worker):
    """Worker que conserva el contrato de canal y delega solo el análisis al proveedor."""

    def __init__(self, store: Any, client: Any, expected: dict[str, Any]) -> None:
        super().__init__(store)
        self.client = client
        self.expected = expected

    def process(self, message: Any) -> dict[str, Any]:
        BASE.validate_message(message)
        try:
            model_call = self.client.generate(message)
            validation = validate_output(model_call["content"], self.expected)
            state = "completed"
            error = None
        except (ModelChannelError, OSError, ValueError) as exception:
            model_call = {"error": str(exception)}
            validation = {"accepted": False, "valid_json": False, "error": str(exception)}
            state = "failed"
            error = str(exception)
        output = validation.get("observed")
        result = {
            "task_id": message["task_id"],
            "state": state,
            "worker_output": output,
            "validation": validation,
            "model_call": model_call,
            "error": error,
        }
        self.memory[message["task_id"]] = result
        return result


def run_provider_case(
    case: dict[str, Any], provider: str, architecture: str, channel: str,
    client: Any, root: Path, worker_process: bool,
) -> dict[str, Any]:
    store = BASE.ArtifactStore(root, case["task_id"])
    if not worker_process:
        worker = ModelWorker(store, client, case["expected_result"])
        if channel == "message":
            request = BASE.make_message(case)
            response = worker.process(request)
            transport = {"request": request, "response": response}
            result = response
        else:
            store.write("coordinator", case["task_id"], BASE.make_message(case))
            acknowledgment = worker.handle_artifact(case["task_id"])
            result = store.read("coordinator", acknowledgment["result_artifact_id"])
            transport = {
                "request": {"artifact_id": case["task_id"]},
                "response": acknowledgment,
                "result_read_by_coordinator": result,
            }
        malformed_rejected = False
        unauthorized_rejected = False
        try:
            worker.process({"task_id": case["task_id"], "task": "malformed"})
        except BASE.ChannelError:
            malformed_rejected = True
        try:
            worker.handle_artifact(case["unauthorized_artifact_id"])
        except PermissionError:
            unauthorized_rejected = True
        return package_result(
            provider, architecture, channel, transport, result,
            "not_applicable_same_process", None,
            {"malformed_schema_rejected": malformed_rejected, "unauthorized_artifact_rejected": unauthorized_rejected},
        )

    server_process = WorkerProcess(case, provider, client, root)
    server_process.start()
    try:
        if channel == "message":
            request_data = BASE.make_message(case)
            response = server_process.request("POST", "/message", request_data)
            malformed = server_process.request("POST", "/message", {"task_id": case["task_id"], "task": "malformed"})
            unauthorized = server_process.request("POST", "/artifact", {"artifact_id": case["unauthorized_artifact_id"]})
            before = server_process.request("GET", f"/tasks/{case['task_id']}")
            server_process.restart()
            after = server_process.request("GET", f"/tasks/{case['task_id']}")
            return package_result(
                provider, architecture, channel,
                {"request": request_data, "response": response}, response,
                "lost_from_worker_memory" if after["http_status"] == 404 else "unexpectedly_available",
                {"before": before, "after": after},
                {"malformed_schema_http_status": malformed["http_status"], "unauthorized_artifact_http_status": unauthorized["http_status"]},
            )

        store.write("coordinator", case["task_id"], BASE.make_message(case))
        acknowledgment = server_process.request("POST", "/artifact", {"artifact_id": case["task_id"]})
        malformed = server_process.request("POST", "/message", {"task_id": case["task_id"], "task": "malformed"})
        unauthorized = server_process.request("POST", "/artifact", {"artifact_id": case["unauthorized_artifact_id"]})
        before = server_process.request("GET", f"/tasks/{case['task_id']}")
        server_process.restart()
        after = server_process.request("GET", f"/tasks/{case['task_id']}")
        result = store.read("coordinator", acknowledgment["result_artifact_id"])
        return package_result(
            provider, architecture, channel,
            {"request": {"artifact_id": case["task_id"]}, "response": acknowledgment, "result_read_by_coordinator": result}, result,
            after.get("source", "unavailable"), {"before": before, "after": after},
            {"malformed_schema_http_status": malformed["http_status"], "unauthorized_artifact_http_status": unauthorized["http_status"]},
        )
    finally:
        server_process.stop()


def package_result(
    provider: str, architecture: str, channel: str, transport: dict[str, Any],
    wrapped: dict[str, Any], state_after_restart: str, restart_trace: Any,
    negative_checks: dict[str, Any],
) -> dict[str, Any]:
    model_call = wrapped.get("model_call", {})
    validation = wrapped.get("validation", {})
    return {
        "provider": provider,
        "architecture": architecture,
        "channel": channel,
        "transport": transport,
        "worker_output": wrapped.get("worker_output"),
        "model_validation": validation,
        "model_call": model_call,
        "state_after_worker_restart": state_after_restart,
        "worker_state_trace": restart_trace,
        "negative_checks": negative_checks,
        "result_matches_expected": validation.get("accepted") is True,
    }


class WorkerProcess:
    def __init__(self, case: dict[str, Any], provider: str, client: Any, state_dir: Path) -> None:
        self.case = case
        self.provider = provider
        self.client = client
        self.state_dir = state_dir
        self.request_timeout = getattr(client, "timeout", CODEX_TIMEOUT_S) + 15
        probe = BASE.make_server(BASE.ArtifactStore(state_dir, case["task_id"]))
        self.port = probe.server_address[1]
        probe.server_close()
        self.log_file: Any = None
        self.process: subprocess.Popen[bytes] | None = None
        self.base_url = f"http://127.0.0.1:{self.port}"

    def start(self) -> None:
        self.log_file = (self.state_dir / "model-worker.log").open("ab")
        worker_provider = "fake" if isinstance(self.client, FakeClient) else self.provider
        args = [
            sys.executable, str(HERE / "4_comparar_canales_modelos.py"), "--worker",
            "--state-dir", str(self.state_dir), "--task-id", self.case["task_id"],
            "--port", str(self.port), "--provider", worker_provider,
        ]
        args.extend(["--qwen-model", getattr(self.client, "model", "")])
        args.extend(["--ollama-url", getattr(self.client, "base_url", BASE_URL)])
        args.extend(["--worker-timeout", str(getattr(self.client, "timeout", CODEX_TIMEOUT_S))])
        args.extend(["--max-tokens", str(getattr(self.client, "max_tokens", MAX_TOKENS))])
        args.extend(["--codex-model", getattr(self.client, "model", CODEX_MODEL)])
        self.process = subprocess.Popen(
            args, stdin=subprocess.DEVNULL, stdout=self.log_file, stderr=subprocess.STDOUT,
        )
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise ModelChannelError(f"El trabajador HTTP terminó al iniciar; log: {self.state_dir / 'model-worker.log'}")
            try:
                self.request("GET", "/health")
                return
            except (OSError, BASE.ChannelError):
                time.sleep(0.05)
        self.stop()
        raise ModelChannelError("Timeout esperando el worker HTTP de loopback.")

    def stop(self) -> None:
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=3)
        self.process = None
        if self.log_file is not None:
            self.log_file.close()
            self.log_file = None

    def restart(self) -> None:
        self.stop()
        self.start()

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}", data=data,
            headers={"Content-Type": "application/json"} if data is not None else {}, method=method,
        )
        try:
            with urllib.request.urlopen(request, timeout=self.request_timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            body = json.loads(error.read().decode("utf-8"))
            return {"http_status": error.code, **body}
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            raise BASE.ChannelError(f"Petición local fallida {method} {path}: {error}") from error
        if not isinstance(result, dict):
            raise BASE.ChannelError("Respuesta HTTP no es un objeto JSON.")
        return {"http_status": 200, **result}


def run_experiment(case: dict[str, Any], clients: dict[str, Any]) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="agentes-6-4-modelos-") as temporary:
        root = Path(temporary)
        for architecture, channel in TOPOLOGIES:
            for provider in PROVIDERS:
                case_root = root / f"{architecture}-{channel}-{provider}"
                case_root.mkdir()
                client = clients[provider]
                started = time.monotonic_ns()
                result = run_provider_case(
                    case, provider, architecture, channel, client, case_root,
                    worker_process=architecture == "separate_processes_http_loopback",
                )
                result["elapsed_ms"] = round((time.monotonic_ns() - started) / 1_000_000, 3)
                result["request_sha256"] = hashlib.sha256(build_user_prompt(BASE.make_message(case)).encode("utf-8")).hexdigest()
                results.append(result)
    grouped = {
        provider: [entry for entry in results if entry["provider"] == provider]
        for provider in PROVIDERS
    }
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "experiment": "Qwen y Codex: mensajes JSON o artefactos, en un arnés coordinador o con worker HTTP local",
        "case_id": case["case_id"],
        "case": case,
        "protocol": {
            "providers": list(PROVIDERS),
            "topologies": [{"architecture": architecture, "channel": channel} for architecture, channel in TOPOLOGIES],
            "calls_per_provider": len(TOPOLOGIES),
            "calls_total": len(TOPOLOGIES) * len(PROVIDERS),
            "model_calls_sequential": True,
            "shared_prompt": build_user_prompt(BASE.make_message(case)),
            "request_sha256_by_call": [entry["request_sha256"] for entry in results],
            "ollama_scope": "HTTP loopback; el ejecutor no descarga modelos",
            "codex_scope": "Codex CLI read-only, sesión efímera y workspace temporal",
            "worker_process_note": "Codex CLI es un proceso hijo en ambas topologías; la separación HTTP corresponde al proceso del coordinador/worker, no al motor remoto.",
        },
        "runtimes": {provider: clients[provider].runtime for provider in PROVIDERS},
        "settings": {
            "qwen": {"temperature": 0, "seed": 61, "num_ctx": NUM_CTX, "num_predict": clients["qwen"].max_tokens, "think": False, "timeout_seconds": clients["qwen"].timeout},
            "codex": {"sandbox": "read-only", "session": "ephemeral", "reasoning_effort": "none", "timeout_seconds": clients["codex"].timeout, "output_token_cap": "no comparable cap set by this CLI invocation"},
        },
        "results": results,
        "summary": {
            provider: {
                "accepted": sum(entry["result_matches_expected"] for entry in grouped[provider]),
                "total": len(grouped[provider]),
            }
            for provider in PROVIDERS
        },
        "limitations": [
            "Una llamada por variante y un único caso sintético ilustran los canales; no constituyen un benchmark ni permiten generalizar calidad.",
            "Qwen y Codex usan runtimes distintos; no se comparan directamente latencias, tokens ni consumo.",
            "En las variantes de arnés común, el adaptador invoca Ollama por HTTP o Codex CLI como proceso hijo: no se afirma que el motor del modelo comparta proceso con Python.",
            "La topología HTTP mide solo procesos locales en 127.0.0.1; no implementa A2A ni representa un servicio remoto.",
            "La ACL es una comprobación de aplicación, no autenticación HTTP ni aislamiento del sistema operativo.",
            "Qwen recibe el texto como mensaje user y Codex CLI como su prompt; sus instrucciones internas de producto no se pueden igualar ni inspeccionar con este ejecutor.",
            "La capacidad de un modelo para copiar el valor de este caso no mide autonomía ni calidad general del agente.",
        ],
    }


def available_memory_bytes() -> int:
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError) as error:
        raise ModelChannelError("No se pudo leer MemAvailable; por seguridad no se inicia Qwen.") from error
    raise ModelChannelError("/proc/meminfo no contiene MemAvailable; por seguridad no se inicia Qwen.")


def make_clients(args: argparse.Namespace) -> dict[str, Any]:
    memory = available_memory_bytes()
    if memory < MIN_AVAILABLE_MEMORY_BYTES:
        available_gib = memory / 1024**3
        raise ModelChannelError(
            f"Solo hay {available_gib:.2f} GiB disponibles; se requieren al menos 3 GiB antes de cargar Qwen."
        )
    clients = {
        "qwen": QwenClient(args.ollama_url, args.qwen_model, args.qwen_timeout, args.max_tokens),
        "codex": CodexClient(args.codex_model, args.codex_timeout),
    }
    clients["qwen"].preflight()
    return clients


def make_worker_client(provider: str, args: argparse.Namespace) -> Any:
    if provider == "qwen":
        return QwenClient(args.ollama_url, args.qwen_model, args.worker_timeout, args.max_tokens)
    if provider == "codex":
        return CodexClient(args.codex_model, args.worker_timeout)
    if provider == "fake":
        return FakeClient()
    raise ModelChannelError(f"Proveedor desconocido: {provider}")


def self_check(case: dict[str, Any]) -> None:
    fake = FakeClient()
    results = run_experiment(case, {"qwen": fake, "codex": fake})
    assert len(results["results"]) == 8
    assert results["summary"] == {"qwen": {"accepted": 4, "total": 4}, "codex": {"accepted": 4, "total": 4}}
    assert len(set(results["protocol"]["request_sha256_by_call"])) == 1
    assert all(entry["negative_checks"].get("malformed_schema_rejected", entry["negative_checks"].get("malformed_schema_http_status") == 400) for entry in results["results"])
    assert all(entry["negative_checks"].get("unauthorized_artifact_rejected", entry["negative_checks"].get("unauthorized_artifact_http_status") == 403) for entry in results["results"])
    results_by_key = {(entry["provider"], entry["architecture"], entry["channel"]): entry for entry in results["results"]}
    assert results_by_key[("qwen", "separate_processes_http_loopback", "message")]["state_after_worker_restart"] == "lost_from_worker_memory"
    assert results_by_key[("codex", "separate_processes_http_loopback", "artifact")]["state_after_worker_restart"] == "shared_artifact"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=False)
    mode.add_argument("--self-check", action="store_true", help="Comprueba las cuatro rutas con un proveedor simulado; no usa modelos ni red externa")
    mode.add_argument("--live", action="store_true", help="Ejecuta cuatro variantes con Qwen y cuatro con Codex, secuencialmente")
    parser.add_argument("--output", type=Path, default=RESULTS_PATH, help="Archivo JSON de resultados")
    parser.add_argument("--ollama-url", default=BASE_URL, help="Ollama solo en HTTP loopback")
    parser.add_argument("--qwen-model", default=QWEN_MODEL, help="Modelo local ya instalado")
    parser.add_argument("--codex-model", default=CODEX_MODEL, help="Modelo servido por Codex CLI")
    parser.add_argument("--qwen-timeout", type=float, default=QWEN_TIMEOUT_S, help="Timeout por llamada local a Qwen")
    parser.add_argument("--codex-timeout", type=float, default=CODEX_TIMEOUT_S, help="Timeout por llamada Codex CLI")
    parser.add_argument("--max-tokens", type=int, default=MAX_TOKENS, help="Máximo Qwen; Codex no expone aquí el mismo límite")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--state-dir", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--task-id", help=argparse.SUPPRESS)
    parser.add_argument("--port", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--provider", choices=("qwen", "codex", "fake"), help=argparse.SUPPRESS)
    parser.add_argument("--worker-timeout", type=float, default=CODEX_TIMEOUT_S, help=argparse.SUPPRESS)
    args = parser.parse_args()
    try:
        case = BASE.load_case(CASE_PATH)
        if args.worker:
            if args.state_dir is None or args.task_id is None or args.port is None or args.provider is None:
                parser.error("modo worker requiere state-dir, task-id, port y provider")
            if args.task_id != case["task_id"]:
                raise ModelChannelError("task-id del worker no coincide con el caso cargado.")
            client = make_worker_client(args.provider, args)
            server = BASE.WorkerHTTPServer(
                ("127.0.0.1", args.port),
                ModelWorker(BASE.ArtifactStore(args.state_dir, args.task_id), client, case["expected_result"]),
            )
            server.serve_forever(poll_interval=0.05)
            return 0
        if not args.self_check and not args.live:
            parser.error("elige --self-check o --live")
        if args.self_check:
            self_check(case)
            print("Self-check correcto: 8 recorridos simulados, prompts iguales, persistencia, ACL y errores; no se invocaron proveedores.")
            return 0
        if not 0 < args.max_tokens <= 512 or not 0 < args.qwen_timeout <= 180 or not 0 < args.codex_timeout <= 300:
            raise ModelChannelError("max-tokens debe estar entre 1 y 512; timeout Qwen entre 0 y 180 s y timeout Codex entre 0 y 300 s.")
        clients = make_clients(args)
        results = run_experiment(case, clients)
        args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for provider in PROVIDERS:
            summary = results["summary"][provider]
            print(f"{provider}: {summary['accepted']}/{summary['total']} variantes aceptadas")
        print(f"Resultados escritos en {args.output}")
        return 0
    except (ModelChannelError, BASE.ChannelError, OSError, ValueError, AssertionError) as error:
        parser.exit(2, f"Error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
