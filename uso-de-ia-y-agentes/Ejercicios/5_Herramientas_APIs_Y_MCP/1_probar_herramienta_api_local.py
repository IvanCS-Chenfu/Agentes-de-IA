#!/usr/bin/env python3
"""Demostración didáctica de un modelo que solicita una herramienta HTTP local."""

from __future__ import annotations

import argparse
import json
import re
import secrets
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
DATA_PATH = HERE / "1_articulos_sinteticos.json"
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
DEFAULT_MODEL = "qwen3.5:9b"
QUESTION = "¿Cuántas palabras quedan por escribir del artículo ART-104?"
ARTICLE_ID = re.compile(r"^ART-[0-9]{3}$")
TIMEOUT_SECONDS = 300
MODEL_OPTIONS = {"temperature": 0, "num_ctx": 2048, "num_predict": 100}

TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "consultar_progreso_articulo",
        "description": "Consulta el progreso de un artículo ficticio por su identificador.",
        "parameters": {
            "type": "object",
            "required": ["articulo_id"],
            "additionalProperties": False,
            "properties": {
                "articulo_id": {
                    "type": "string",
                    "description": "Identificador con formato ART- seguido de tres cifras.",
                }
            },
        },
    },
}


class DemoAPIHandler(BaseHTTPRequestHandler):
    """API ficticia: usa solo loopback y los datos sintéticos del ejercicio."""

    server_version = "DemoAPI/1.0"

    def log_message(self, _format: str, *_args: Any) -> None:
        # El servidor no escribe solicitudes ni cabeceras en logs.
        return

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - nombre requerido por BaseHTTPRequestHandler
        expected = f"Bearer {self.server.demo_token}"  # type: ignore[attr-defined]
        if self.headers.get("Authorization") != expected:
            self._send_json(401, {"error": "no autorizado"})
            return

        match = re.fullmatch(r"/articulos/(ART-[0-9]{3})/progreso", self.path)
        if not match:
            self._send_json(400, {"error": "ruta no válida"})
            return

        article_id = match.group(1)
        article = self.server.articles.get(article_id)  # type: ignore[attr-defined]
        if article is None:
            self._send_json(404, {"error": "artículo no encontrado"})
            return

        remaining = article["palabras_totales"] - article["palabras_escritas"]
        self._send_json(
            200,
            {
                "articulo_id": article_id,
                "titulo": article["titulo"],
                "palabras_totales": article["palabras_totales"],
                "palabras_escritas": article["palabras_escritas"],
                "palabras_pendientes": remaining,
            },
        )


def load_articles() -> dict[str, dict[str, Any]]:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("El conjunto de datos debe ser un objeto JSON.")
    return data


def start_demo_api() -> tuple[ThreadingHTTPServer, threading.Thread, str]:
    token = secrets.token_urlsafe(24)
    server = ThreadingHTTPServer(("127.0.0.1", 0), DemoAPIHandler)
    server.demo_token = token  # type: ignore[attr-defined]
    server.articles = load_articles()  # type: ignore[attr-defined]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, token


def consultar_progreso_articulo(
    arguments: Any,
    *,
    permission_granted: bool,
    api_base: str,
    api_token: str,
) -> dict[str, Any]:
    """Función registrada en el arnés; el modelo no ejecuta esta función."""
    if not permission_granted:
        return {"ok": False, "error": "permiso denegado por el usuario"}
    if not isinstance(arguments, dict) or set(arguments) != {"articulo_id"}:
        return {"ok": False, "error": "argumentos no válidos: se requiere articulo_id"}

    article_id = arguments["articulo_id"]
    if not isinstance(article_id, str) or not ARTICLE_ID.fullmatch(article_id):
        return {"ok": False, "error": "articulo_id debe tener el formato ART-123"}

    url = f"{api_base}/articulos/{urllib.parse.quote(article_id)}/progreso"
    request = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {api_token}", "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = json.loads(response.read(4096).decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code == 401:
            return {"ok": False, "error": "la API rechazó la credencial"}
        if error.code == 404:
            return {"ok": False, "error": "artículo no encontrado"}
        return {"ok": False, "error": f"la API respondió HTTP {error.code}"}
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError):
        return {"ok": False, "error": "no se pudo consultar la API local"}

    if not isinstance(payload, dict) or payload.get("articulo_id") != article_id:
        return {"ok": False, "error": "respuesta de API inesperada"}
    return {"ok": True, "dato": payload}


def post_ollama(payload: dict[str, Any], ollama_url: str = OLLAMA_URL) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        ollama_url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.loads(response.read().decode("utf-8"))


def message_from_response(response: dict[str, Any]) -> dict[str, Any]:
    message = response.get("message")
    if not isinstance(message, dict):
        raise ValueError("Ollama devolvió una respuesta sin message.")
    return message


def run_direct(model: str) -> dict[str, Any]:
    response = post_ollama(
        {
            "model": model,
            "messages": [{"role": "user", "content": QUESTION}],
            "options": MODEL_OPTIONS,
            "think": False,
            "stream": False,
        }
    )
    message = message_from_response(response)
    return {
        "answer": message.get("content", ""),
        "tool_calls": message.get("tool_calls", []),
        "prompt_eval_count": response.get("prompt_eval_count"),
        "eval_count": response.get("eval_count"),
    }


def run_with_tool(model: str, api_base: str, token: str, allow_tool: bool) -> dict[str, Any]:
    messages: list[dict[str, Any]] = [{"role": "user", "content": QUESTION}]
    trace: list[dict[str, Any]] = []
    tool_output: dict[str, Any] | None = None
    last_response: dict[str, Any] = {}

    for _step in range(2):
        last_response = post_ollama(
            {
                "model": model,
                "messages": messages,
                "tools": [TOOL_SCHEMA],
                "options": MODEL_OPTIONS,
                "think": False,
                "stream": False,
            }
        )
        assistant_message = message_from_response(last_response)
        messages.append(assistant_message)
        calls = assistant_message.get("tool_calls") or []
        if not calls:
            return {
                "answer": assistant_message.get("content", ""),
                "tool_calls": trace,
                "tool_result": tool_output,
                "prompt_eval_count": last_response.get("prompt_eval_count"),
                "eval_count": last_response.get("eval_count"),
            }

        for call in calls:
            function = call.get("function", {})
            name = function.get("name")
            arguments = function.get("arguments")
            trace.append({"name": name, "arguments": arguments})
            if name != "consultar_progreso_articulo":
                tool_output = {"ok": False, "error": "herramienta no disponible"}
            else:
                tool_output = consultar_progreso_articulo(
                    arguments,
                    permission_granted=allow_tool,
                    api_base=api_base,
                    api_token=token,
                )
            messages.append(
                {
                    "role": "tool",
                    "tool_name": str(name),
                    "content": json.dumps(tool_output, ensure_ascii=False),
                }
            )

    return {
        "answer": "Se alcanzó el límite didáctico de dos llamadas al modelo.",
        "tool_calls": trace,
        "tool_result": tool_output,
        "prompt_eval_count": last_response.get("prompt_eval_count"),
        "eval_count": last_response.get("eval_count"),
    }


def self_check() -> None:
    server, thread, token = start_demo_api()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        assert consultar_progreso_articulo(
            {"articulo_id": "ART-104"}, permission_granted=False, api_base=base, api_token=token
        ) == {"ok": False, "error": "permiso denegado por el usuario"}
        assert consultar_progreso_articulo(
            {"articulo_id": "../etc"}, permission_granted=True, api_base=base, api_token=token
        )["error"].startswith("articulo_id debe")
        assert consultar_progreso_articulo(
            {}, permission_granted=True, api_base=base, api_token=token
        )["error"].startswith("argumentos no válidos")
        assert consultar_progreso_articulo(
            {"articulo_id": "ART-104", "extra": True},
            permission_granted=True,
            api_base=base,
            api_token=token,
        )["error"].startswith("argumentos no válidos")
        good = consultar_progreso_articulo(
            {"articulo_id": "ART-104"}, permission_granted=True, api_base=base, api_token=token
        )
        assert good["ok"] and good["dato"]["palabras_pendientes"] == 270
        complete = consultar_progreso_articulo(
            {"articulo_id": "ART-205"}, permission_granted=True, api_base=base, api_token=token
        )
        assert complete["ok"] and complete["dato"]["palabras_pendientes"] == 0
        assert consultar_progreso_articulo(
            {"articulo_id": "ART-999"}, permission_granted=True, api_base=base, api_token=token
        ) == {"ok": False, "error": "artículo no encontrado"}
        assert consultar_progreso_articulo(
            {"articulo_id": "ART-104"}, permission_granted=True, api_base=base, api_token="incorrecto"
        ) == {"ok": False, "error": "la API rechazó la credencial"}
        assert token not in json.dumps(good, ensure_ascii=False)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
    print("Self-check correcto: permiso, esquema, consulta, 404, 401 y ausencia de credencial en el resultado.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-check", action="store_true", help="pruebas locales sin modelos")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"modelo Ollama (por defecto: {DEFAULT_MODEL})")
    parser.add_argument("--allow-tool", action="store_true", help="autoriza explícitamente la consulta del dato ficticio")
    parser.add_argument("--output", type=Path, default=HERE / "1_resultados_herramienta_api.json")
    args = parser.parse_args()

    if args.self_check:
        self_check()
        return 0
    if not args.allow_tool:
        parser.error("para ejecutar la llamada al servicio local, añade --allow-tool")

    server, thread, token = start_demo_api()
    api_base = f"http://127.0.0.1:{server.server_port}"
    try:
        results = {
            "experiment": "Qwen directo frente a Qwen con herramienta que consulta una API HTTP local",
            "model": args.model,
            "generation": {**MODEL_OPTIONS, "think": False},
            "question": QUESTION,
            "dataset": "sintético; ART-104 tiene 800 palabras totales y 530 escritas",
            "permission": "--allow-tool dado explícitamente al proceso",
            "direct": run_direct(args.model),
            "with_tool": run_with_tool(args.model, api_base, token, allow_tool=True),
            "api_request_log": [{"method": "GET", "path": "/articulos/ART-104/progreso"}],
            "secret_saved": False,
            "limitations": [
                "Una ejecución exploratoria; no es una comparación estadística.",
                "Codex CLI no se incluye en esta ejecución local; su producto y sus herramientas no son una interfaz de modelo equivalente.",
            ],
        }
        args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(results, ensure_ascii=False, indent=2))
        print(f"\nResultado guardado en {args.output}")
        return 0
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


if __name__ == "__main__":
    raise SystemExit(main())
