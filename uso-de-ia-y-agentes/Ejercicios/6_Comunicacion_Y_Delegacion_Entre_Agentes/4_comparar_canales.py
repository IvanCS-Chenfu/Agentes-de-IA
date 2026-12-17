#!/usr/bin/env python3
"""Compara mensajes JSON y artefactos en un arnés y entre procesos locales.

No usa modelos ni dependencias externas. El trabajador es determinista; el
servidor HTTP de la demostración solo escucha en loopback.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
CASE_PATH = HERE / "4_caso_canales.json"
RESULTS_PATH = HERE / "4_resultados_canales.json"
ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$")
MAX_BODY = 16_384


class ChannelError(Exception):
    """Error controlado de contrato, transporte o acceso al artefacto."""


class ArtifactStore:
    """Almacenamiento JSON con ACL educativa por rol e identificador."""

    def __init__(self, root: Path, task_id: str) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self.permissions = {
            "coordinator": {"write": {task_id}, "read": {f"result-{task_id}"}},
            "worker": {"read": {task_id, f"result-{task_id}"}, "write": {f"result-{task_id}"}},
        }

    def _path(self, artifact_id: str) -> Path:
        if not isinstance(artifact_id, str) or not ID_RE.fullmatch(artifact_id):
            raise ChannelError("artifact_id inválido")
        path = self.root / f"{artifact_id}.json"
        if path.resolve().parent != self.root.resolve():
            raise ChannelError("ruta de artefacto fuera del almacén")
        return path

    def _allowed(self, role: str, action: str, artifact_id: str) -> None:
        if artifact_id not in self.permissions.get(role, {}).get(action, set()):
            raise PermissionError(f"rol {role!r} no autorizado para {action} {artifact_id!r}")

    def write(self, role: str, artifact_id: str, value: dict[str, Any]) -> None:
        self._allowed(role, "write", artifact_id)
        path = self._path(artifact_id)
        temp = path.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")
        temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(temp, path)

    def read(self, role: str, artifact_id: str) -> dict[str, Any]:
        self._allowed(role, "read", artifact_id)
        path = self._path(artifact_id)
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError as error:
            raise ChannelError(f"artefacto {artifact_id!r} inexistente") from error
        except json.JSONDecodeError as error:
            raise ChannelError(f"artefacto {artifact_id!r} contiene JSON inválido") from error
        if not isinstance(value, dict):
            raise ChannelError("el artefacto debe contener un objeto JSON")
        return value


def load_case(path: Path = CASE_PATH) -> dict[str, Any]:
    try:
        case = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ChannelError(f"no se puede leer el caso: {error}") from error
    required = {"schema_version", "case_id", "task_id", "task", "evidence", "expected_result", "unauthorized_artifact_id"}
    if not isinstance(case, dict) or set(case) != required or case.get("schema_version") != 1:
        raise ChannelError("esquema de caso inválido")
    if not isinstance(case.get("evidence"), dict) or not isinstance(case.get("expected_result"), dict):
        raise ChannelError("evidence y expected_result deben ser objetos")
    if not ID_RE.fullmatch(case["task_id"]):
        raise ChannelError("task_id inválido")
    return case


def make_message(case: dict[str, Any]) -> dict[str, Any]:
    return {
        "task_id": case["task_id"],
        "task": case["task"],
        "evidence": case["evidence"],
    }


def validate_message(message: Any) -> None:
    if not isinstance(message, dict) or set(message) != {"task_id", "task", "evidence"}:
        raise ChannelError("mensaje con esquema incorrecto")
    if not isinstance(message["task_id"], str) or not ID_RE.fullmatch(message["task_id"]):
        raise ChannelError("task_id inválido")
    if not isinstance(message["task"], str) or not isinstance(message["evidence"], dict):
        raise ChannelError("task y evidence tienen tipos incorrectos")
    evidence = message["evidence"]
    if set(evidence) != {"evidence_id", "check", "value"} or not isinstance(evidence["value"], bool):
        raise ChannelError("evidence no cumple el esquema esperado")


class Worker:
    def __init__(self, store: ArtifactStore) -> None:
        self.store = store
        self.memory: dict[str, dict[str, Any]] = {}

    def process(self, message: Any) -> dict[str, Any]:
        validate_message(message)
        result = {
            "task_id": message["task_id"],
            "state": "completed",
            "value": message["evidence"]["value"],
            "evidence_id": message["evidence"]["evidence_id"],
        }
        self.memory[message["task_id"]] = result
        return result

    def handle_artifact(self, artifact_id: Any) -> dict[str, Any]:
        task = self.store.read("worker", artifact_id)
        result = self.process(task)
        result_id = f"result-{task['task_id']}"
        self.store.write("worker", result_id, result)
        return {"task_id": task["task_id"], "result_artifact_id": result_id}

    def task_state(self, task_id: str) -> dict[str, Any] | None:
        if task_id in self.memory:
            return {"source": "process_memory", "result": self.memory[task_id]}
        result_id = f"result-{task_id}"
        try:
            value = self.store.read("worker", result_id)
        except (ChannelError, PermissionError):
            return None
        return {"source": "shared_artifact", "result": value}


def in_process_case(case: dict[str, Any], channel: str, root: Path) -> dict[str, Any]:
    store = ArtifactStore(root, case["task_id"])
    worker = Worker(store)
    if channel == "message":
        request = make_message(case)
        response = worker.process(request)
        transport = {"request": request, "response": response}
    else:
        task_id = case["task_id"]
        store.write("coordinator", task_id, make_message(case))
        response = worker.handle_artifact(task_id)
        result = store.read("coordinator", response["result_artifact_id"])
        transport = {
            "request": {"artifact_id": task_id},
            "response": response,
            "result_read_by_coordinator": result,
        }
    negative_checks = {"malformed_schema_rejected": False, "unauthorized_artifact_rejected": False}
    try:
        worker.process({"task_id": case["task_id"], "task": "malformed"})
    except ChannelError:
        negative_checks["malformed_schema_rejected"] = True
    try:
        worker.handle_artifact(case["unauthorized_artifact_id"])
    except PermissionError:
        negative_checks["unauthorized_artifact_rejected"] = True
    return {
        "architecture": "same_process_same_harness",
        "channel": channel,
        "transport": transport,
        "result": response if channel == "message" else transport["result_read_by_coordinator"],
        "state_after_worker_restart": "not_applicable_same_process",
        "access_control": "prueba de ACL de aplicación incluida en self-check",
        "negative_checks": negative_checks,
    }


class WorkerHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address: tuple[str, int], worker: Worker) -> None:
        self.worker = worker
        super().__init__(address, WorkerHandler)


class WorkerHandler(BaseHTTPRequestHandler):
    server: WorkerHTTPServer

    def log_message(self, fmt: str, *args: Any) -> None:
        return

    def _send(self, status: int, value: dict[str, Any]) -> None:
        raw = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > MAX_BODY:
            raise ChannelError("tamaño de mensaje fuera de límite")
        value = json.loads(self.rfile.read(length).decode("utf-8"))
        if not isinstance(value, dict):
            raise ChannelError("el cuerpo debe ser un objeto JSON")
        return value

    def do_GET(self) -> None:  # noqa: N802 - API de BaseHTTPRequestHandler.
        if self.path == "/health":
            self._send(200, {"status": "ready"})
            return
        match = re.fullmatch(r"/tasks/([a-zA-Z0-9_-]{1,64})", self.path)
        if match:
            result = self.server.worker.task_state(match.group(1))
            if result is None:
                self._send(404, {"error": "estado_no_disponible"})
            else:
                self._send(200, result)
            return
        self._send(404, {"error": "ruta_no_encontrada"})

    def do_POST(self) -> None:  # noqa: N802 - API de BaseHTTPRequestHandler.
        try:
            body = self._body()
            if self.path == "/message":
                result = self.server.worker.process(body)
                self._send(200, result)
            elif self.path == "/artifact":
                if set(body) != {"artifact_id"}:
                    raise ChannelError("se esperaba solo artifact_id")
                result = self.server.worker.handle_artifact(body["artifact_id"])
                self._send(200, result)
            else:
                self._send(404, {"error": "ruta_no_encontrada"})
        except PermissionError as error:
            self._send(403, {"error": "acceso_denegado", "detail": str(error)})
        except (ChannelError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            self._send(400, {"error": "peticion_invalida", "detail": str(error)})


def make_server(store: ArtifactStore, port: int = 0) -> WorkerHTTPServer:
    return WorkerHTTPServer(("127.0.0.1", port), Worker(store))


class ProcessWorker:
    def __init__(self, state_dir: Path, task_id: str) -> None:
        self.state_dir = state_dir
        self.task_id = task_id
        probe = make_server(ArtifactStore(state_dir, task_id))
        self.port = probe.server_address[1]
        probe.server_close()
        self.log_path = state_dir / "worker.log"
        self.log_file: Any = None
        self.process: subprocess.Popen[bytes] | None = None
        self.base_url = f"http://127.0.0.1:{self.port}"

    def start(self) -> None:
        self.log_file = self.log_path.open("ab")
        self.process = subprocess.Popen(
            [sys.executable, str(HERE / "4_comparar_canales.py"), "--worker", "--state-dir", str(self.state_dir), "--task-id", self.task_id, "--port", str(self.port)],
            stdin=subprocess.DEVNULL,
            stdout=self.log_file,
            stderr=subprocess.STDOUT,
        )
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise ChannelError(f"el worker terminó al iniciar; log: {self.log_path}")
            try:
                self.request("GET", "/health")
                return
            except (OSError, ChannelError):
                time.sleep(0.03)
        self.stop()
        raise ChannelError("timeout esperando al servidor worker de loopback")

    def stop(self) -> None:
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=2)
        self.process = None
        if self.log_file is not None:
            self.log_file.close()
            self.log_file = None

    def restart(self) -> None:
        self.stop()
        self.start()

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}", data=body,
            headers={"Content-Type": "application/json"} if body is not None else {},
            method=method,
        )
        try:
            with urllib.request.urlopen(request, timeout=1.5) as response:
                value = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            value = json.loads(error.read().decode("utf-8"))
            return {"http_status": error.code, **value}
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            raise ChannelError(f"falló la petición local {method} {path}: {error}") from error
        if not isinstance(value, dict):
            raise ChannelError("respuesta HTTP no es un objeto JSON")
        return {"http_status": 200, **value}


def separate_process_case(case: dict[str, Any], channel: str, root: Path) -> dict[str, Any]:
    store = ArtifactStore(root, case["task_id"])
    worker = ProcessWorker(root, case["task_id"])
    worker.start()
    try:
        if channel == "message":
            request = make_message(case)
            received = worker.request("POST", "/message", request)
            malformed = worker.request("POST", "/message", {"task_id": case["task_id"], "task": "malformed"})
            unauthorized = worker.request("POST", "/artifact", {"artifact_id": case["unauthorized_artifact_id"]})
            before = worker.request("GET", f"/tasks/{case['task_id']}")
            worker.restart()
            after = worker.request("GET", f"/tasks/{case['task_id']}")
            return {
                "architecture": "separate_processes_http_loopback",
                "channel": channel,
                "transport": {"request": request, "response": received},
                "result": {key: value for key, value in received.items() if key != "http_status"},
                "worker_state_before_restart": before,
                "worker_state_after_restart": after,
                "state_after_worker_restart": "lost_from_worker_memory" if after["http_status"] == 404 else "unexpectedly_available",
                "access_control": "el trabajador no lee archivos en el canal de mensaje",
                "negative_checks": {"malformed_schema_http_status": malformed["http_status"], "unauthorized_artifact_http_status": unauthorized["http_status"]},
            }
        task_id = case["task_id"]
        store.write("coordinator", task_id, make_message(case))
        request = {"artifact_id": task_id}
        received = worker.request("POST", "/artifact", request)
        malformed = worker.request("POST", "/message", {"task_id": task_id, "task": "malformed"})
        unauthorized = worker.request("POST", "/artifact", {"artifact_id": case["unauthorized_artifact_id"]})
        before = worker.request("GET", f"/tasks/{task_id}")
        worker.restart()
        after = worker.request("GET", f"/tasks/{task_id}")
        result = store.read("coordinator", received["result_artifact_id"])
        return {
            "architecture": "separate_processes_http_loopback",
            "channel": channel,
            "transport": {"request": request, "response": received, "result_read_by_coordinator": result},
            "result": result,
            "worker_state_before_restart": before,
            "worker_state_after_restart": after,
            "state_after_worker_restart": after.get("source", "unavailable"),
            "access_control": "worker lee tarea permitida y coordinador lee resultado permitido desde almacén compartido",
            "negative_checks": {"malformed_schema_http_status": malformed["http_status"], "unauthorized_artifact_http_status": unauthorized["http_status"]},
        }
    finally:
        worker.stop()


def run_experiment(case: dict[str, Any]) -> dict[str, Any]:
    outputs = []
    with tempfile.TemporaryDirectory(prefix="agentes-6-4-") as temp:
        root = Path(temp)
        for architecture, channel in (
            ("same_harness", "message"),
            ("same_harness", "artifact"),
            ("separate_processes", "message"),
            ("separate_processes", "artifact"),
        ):
            case_root = root / f"{architecture}-{channel}"
            case_root.mkdir()
            started = time.monotonic_ns()
            if architecture == "same_harness":
                result = in_process_case(case, channel, case_root)
            else:
                result = separate_process_case(case, channel, case_root)
            result["elapsed_ms"] = round((time.monotonic_ns() - started) / 1_000_000, 3)
            result["result_matches_expected"] = result["result"] == case["expected_result"]
            outputs.append(result)
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "experiment": "mensajes JSON y artefactos compartidos en un arnés y entre procesos locales",
        "case_id": case["case_id"],
        "worker": "determinista; no usa modelo de IA",
        "network_scope": "solo 127.0.0.1; puertos efímeros",
        "case_results": outputs,
        "limitations": [
            "El prototipo compara rutas de datos y persistencia, no la calidad de agentes autónomos.",
            "La ACL es una comprobación de aplicación, no aislamiento del sistema operativo ni autenticación HTTP.",
            "El directorio compartido entre procesos simula un almacenamiento común local; no es una base de datos transaccional.",
            "Los tiempos solo describen esta ejecución local y no son una comparación de rendimiento.",
            "No implementa el protocolo A2A; lo usa la Wiki como referencia conceptual de interoperabilidad.",
        ],
    }


def self_check(case: dict[str, Any]) -> None:
    results = run_experiment(case)
    assert len(results["case_results"]) == 4
    assert all(item["result_matches_expected"] for item in results["case_results"])
    assert results["case_results"][0]["result"] == results["case_results"][1]["result"]
    assert results["case_results"][2]["result"] == results["case_results"][3]["result"]
    direct = results["case_results"][2]
    artifact = results["case_results"][3]
    assert direct["state_after_worker_restart"] == "lost_from_worker_memory"
    assert artifact["state_after_worker_restart"] == "shared_artifact"
    assert all(item["negative_checks"]["malformed_schema_rejected"] for item in results["case_results"][:2])
    assert all(item["negative_checks"]["unauthorized_artifact_rejected"] for item in results["case_results"][:2])
    assert all(item["negative_checks"]["malformed_schema_http_status"] == 400 for item in results["case_results"][2:])
    assert all(item["negative_checks"]["unauthorized_artifact_http_status"] == 403 for item in results["case_results"][2:])

    with tempfile.TemporaryDirectory(prefix="agentes-6-4-acl-") as temp:
        store = ArtifactStore(Path(temp), case["task_id"])
        worker = Worker(store)
        try:
            worker.store.read("worker", case["unauthorized_artifact_id"])
        except PermissionError:
            pass
        else:
            raise AssertionError("la ACL debía rechazar el artefacto no autorizado")
        try:
            worker.process({"task_id": case["task_id"], "task": "malformed"})
        except ChannelError:
            pass
        else:
            raise AssertionError("el contrato debía rechazar el mensaje malformado")
        try:
            store._path("../secret")
        except ChannelError:
            pass
        else:
            raise AssertionError("el identificador traversal debía rechazarse")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=False)
    mode.add_argument("--self-check", action="store_true", help="ejecuta las cuatro rutas y aserciones; usa solo loopback y temporales")
    mode.add_argument("--run", action="store_true", help="ejecuta las cuatro rutas y escribe el JSON de resultados")
    parser.add_argument("--output", type=Path, default=RESULTS_PATH, help="ruta del resultado JSON")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--state-dir", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--task-id", help=argparse.SUPPRESS)
    parser.add_argument("--port", type=int, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        if args.state_dir is None or args.task_id is None or args.port is None:
            parser.error("modo worker requiere state-dir, task-id y port")
        server = make_server(ArtifactStore(args.state_dir, args.task_id), args.port)
        server.serve_forever(poll_interval=0.05)
        return 0
    if not args.self_check and not args.run:
        parser.error("elige --self-check o --run")
    try:
        case = load_case()
        if args.self_check:
            self_check(case)
            print("Self-check correcto: cuatro variantes, resultados equivalentes, persistencia, ACL y rechazo de esquema/traversal verificados.")
            return 0
        result = run_experiment(case)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Resultados escritos en {args.output}")
        return 0
    except (ChannelError, OSError, ValueError, AssertionError) as error:
        parser.exit(2, f"Error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
