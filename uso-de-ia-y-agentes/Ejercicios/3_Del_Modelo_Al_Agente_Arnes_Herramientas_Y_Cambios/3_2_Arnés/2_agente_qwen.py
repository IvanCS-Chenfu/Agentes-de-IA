#!/usr/bin/env python3
"""Bucle mínimo de agente Qwen/Ollama con lectura local siempre autorizada.

La única herramienta real es leer_archivo y su raíz es el directorio de este
script. El modo --self-check usa respuestas y lectores simulados: no contacta
Ollama ni abre archivos del workspace.
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath
from typing import Any, Callable

WORKSPACE = Path(__file__).resolve().parent
OLLAMA_CHAT_URL = "http://127.0.0.1:11434/api/chat"
DEFAULT_MODEL = "qwen3.5:9b"
MAX_FILE_BYTES = 16_000
DEFAULT_MAX_STEPS = 4

TOOL_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "leer_archivo",
            "description": (
                "Lee un archivo de texto dentro del workspace 3_2_Arnés. "
                "Usa una ruta relativa, por ejemplo dato_sintetico.txt. "
                "La persona deberá aprobar cada lectura."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Ruta relativa a un archivo del workspace aprobado.",
                    }
                },
                "required": ["path"],
                "additionalProperties": False,
            },
        },
    }
]

SYSTEM_MESSAGE = (
    "Eres un agente de demostración. Si necesitas el contenido del archivo "
    "para responder, solicita leer_archivo con una ruta relativa. No inventes "
    "el contenido. La herramienta solo se ejecutará después de la aprobación "
    "visible de la persona."
)


def log(message: str) -> None:
    print(f"[arnés] {message}")


def validate_relative_path(raw_path: Any) -> tuple[PurePosixPath | None, str | None]:
    """Valida la forma de la ruta sin abrir ni resolver ningún archivo."""
    if not isinstance(raw_path, str) or not raw_path.strip():
        return None, "el argumento 'path' debe ser un texto no vacío"
    if "\x00" in raw_path or "\\" in raw_path:
        return None, "la ruta contiene caracteres no admitidos"
    relative = PurePosixPath(raw_path)
    if relative.is_absolute() or any(part in ("..", "") for part in relative.parts):
        return None, "solo se admiten rutas relativas dentro del workspace"
    if relative.parts and relative.parts[0] == ".":
        relative = PurePosixPath(*relative.parts[1:])
    if not relative.parts:
        return None, "la ruta debe identificar un archivo"
    return relative, None


def ask_read_permission(relative_path: str) -> bool:
    """Pide permiso antes de resolver/acceder al archivo."""
    print(f"\nPermiso requerido: leer {relative_path}")
    print(f"Workspace permitido: {WORKSPACE}")
    try:
        answer = input("¿Autorizas esta lectura? [s/N]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    return answer in {"s", "si", "sí", "y", "yes"}


def read_file_after_permission(
    raw_path: Any,
    *,
    workspace: Path = WORKSPACE,
    approve: Callable[[str], bool] = ask_read_permission,
    reader: Callable[[Path], str] | None = None,
) -> dict[str, Any]:
    """Valida, solicita permiso y solo entonces abre un archivo bajo la raíz."""
    relative, error = validate_relative_path(raw_path)
    if error:
        return {"ok": False, "error": f"ruta rechazada: {error}"}

    displayed_path = relative.as_posix()
    if not approve(displayed_path):
        log(f"DENEGADA: no se leyó {displayed_path}")
        return {"ok": False, "denied": True, "error": "lectura denegada por la persona"}

    # El lector inyectado solo se usa en --self-check: permite simular la
    # operación sin resolver rutas ni inspeccionar archivos reales.
    if reader is not None:
        content = reader(Path(displayed_path))
        log(f"LECTURA simulada y aprobada: {displayed_path}")
        return {"ok": True, "path": displayed_path, "content": content, "simulated": True}

    try:
        root = workspace.resolve(strict=True)
        target = (root / Path(*relative.parts)).resolve(strict=True)
        target.relative_to(root)
    except ValueError:
        return {"ok": False, "error": "ruta rechazada: sale del workspace permitido"}
    except OSError as exc:
        return {"ok": False, "error": f"no se pudo resolver el archivo aprobado: {exc}"}

    if not target.is_file():
        return {"ok": False, "error": "la ruta aprobada no corresponde a un archivo regular"}
    try:
        if target.stat().st_size > MAX_FILE_BYTES:
            return {"ok": False, "error": f"el archivo supera el límite de {MAX_FILE_BYTES} bytes"}
        content = target.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return {"ok": False, "error": f"no se pudo leer el archivo: {exc}"}
    log(f"LECTURA aprobada y completada: {displayed_path} ({len(content.encode('utf-8'))} bytes)")
    return {"ok": True, "path": displayed_path, "content": content}


def validate_tool_call(call: Any) -> tuple[dict[str, Any] | None, str | None]:
    if not isinstance(call, dict):
        return None, "la llamada no es un objeto"
    function = call.get("function")
    if not isinstance(function, dict):
        return None, "falta el objeto function"
    name = function.get("name")
    arguments = function.get("arguments")
    if name != "leer_archivo":
        return None, f"herramienta no registrada: {name!r}"
    if not isinstance(arguments, dict):
        return None, "arguments debe ser un objeto JSON"
    if set(arguments) != {"path"}:
        return None, "argumentos inválidos: se exige únicamente 'path'"
    _, path_error = validate_relative_path(arguments.get("path"))
    if path_error:
        return None, f"argumento path inválido: {path_error}"
    return {"name": name, "arguments": arguments}, None


class OllamaClient:
    """Cliente mínimo de la API local POST /api/chat."""

    def __init__(self, model: str, timeout: float = 300.0) -> None:
        self.model = model
        self.timeout = timeout

    def chat(self, messages: list[dict[str, Any]]) -> dict[str, Any]:
        payload = {
            "model": self.model,
            "messages": messages,
            "tools": TOOL_SCHEMA,
            "stream": False,
            "think": False,
            "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 256},
        }
        request = urllib.request.Request(
            OLLAMA_CHAT_URL,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            return json.loads(response.read().decode("utf-8"))


def run_agent(
    prompt: str,
    client: Any,
    *,
    max_steps: int = DEFAULT_MAX_STEPS,
    approve: Callable[[str], bool] = ask_read_permission,
    reader: Callable[[Path], str] | None = None,
) -> str:
    if not 1 <= max_steps <= 10:
        raise ValueError("max_steps debe estar entre 1 y 10")

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_MESSAGE},
        {"role": "user", "content": prompt},
    ]

    for step in range(1, max_steps + 1):
        log(f"PASO {step}/{max_steps}: enviando {len(messages)} mensajes a Ollama")
        started = time.perf_counter()
        try:
            response = client.chat(messages)
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            return f"Error al consultar Ollama: {exc}"
        wall_seconds = time.perf_counter() - started

        message = response.get("message") if isinstance(response, dict) else None
        if not isinstance(message, dict) or message.get("role") != "assistant":
            return "Salida mal formada: se esperaba message.role = 'assistant'. No se ejecutó ninguna herramienta."
        content = message.get("content", "")
        calls = message.get("tool_calls", [])
        if not isinstance(content, str) or not isinstance(calls, list):
            return "Salida mal formada: content/tool_calls no tienen el formato esperado. No se ejecutó ninguna herramienta."

        api_ns = response.get("total_duration")
        api_timing = f"; Ollama total_duration={api_ns / 1e9:.3f} s" if isinstance(api_ns, (int, float)) else ""
        log(f"RESPUESTA del modelo: {wall_seconds:.3f} s de pared{api_timing}")

        assistant_message = {"role": "assistant", "content": content}
        if calls:
            assistant_message["tool_calls"] = calls
        messages.append(assistant_message)

        if not calls:
            return content.strip() or "El modelo terminó sin texto de respuesta."

        log(f"El modelo propone {len(calls)} llamada(s) estructurada(s)")
        if step == max_steps:
            word = "paso" if max_steps == 1 else "pasos"
            return f"Se alcanzó el límite de {max_steps} {word}; no ejecuté las llamadas pendientes."

        tool_results: list[dict[str, str]] = []
        for call in calls:
            normalized, call_error = validate_tool_call(call)
            if call_error:
                log(f"RECHAZADA antes de pedir permiso: {call_error}")
                raw_function = call.get("function") if isinstance(call, dict) else None
                requested_name = raw_function.get("name") if isinstance(raw_function, dict) else None
                result_name = requested_name if isinstance(requested_name, str) and requested_name else "__rechazada__"
                tool_results.append({"tool_name": result_name, "content": json.dumps({"ok": False, "error": call_error}, ensure_ascii=False)})
                continue

            args = normalized["arguments"]
            started_tool = time.perf_counter()
            result = read_file_after_permission(args["path"], approve=approve, reader=reader)
            tool_seconds = time.perf_counter() - started_tool
            log(f"HERRAMIENTA terminó en {tool_seconds:.3f} s (incluye la espera del permiso)")
            tool_results.append({"tool_name": normalized["name"], "content": json.dumps(result, ensure_ascii=False)})

        for result in tool_results:
            messages.append({"role": "tool", **result})

    word = "paso" if max_steps == 1 else "pasos"
    return f"Se alcanzó el límite de {max_steps} {word}."


class FakeClient:
    def __init__(self, responses: list[Any]) -> None:
        self.responses = list(responses)
        self.calls = 0

    def chat(self, messages: list[dict[str, Any]]) -> Any:
        self.calls += 1
        if not self.responses:
            raise AssertionError("FakeClient se quedó sin respuestas")
        return self.responses.pop(0)


def fake_tool_response(path: str = "dato_sintetico.txt") -> dict[str, Any]:
    return {
        "message": {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {"function": {"name": "leer_archivo", "arguments": {"path": path}}}
            ],
        },
        "total_duration": 10_000_000,
    }


def self_check() -> int:
    """Ejercita controles con dobles; no llama a Ollama ni abre archivos."""
    root = WORKSPACE
    events: list[str] = []
    fake_reader = lambda _path: (events.append("read") or "dato simulado")
    approve_yes = lambda _path: (events.append("approve") or True)
    approve_no = lambda _path: (events.append("deny") or False)

    result = read_file_after_permission(
        "dato_sintetico.txt", workspace=root, approve=approve_yes, reader=fake_reader
    )
    assert result["ok"] and result.get("simulated") and events == ["approve", "read"], "el permiso debe preceder a la lectura simulada"
    print("[OK] aprobación previa y lectura simulada")

    events.clear()
    complete_client = FakeClient([fake_tool_response(), {"message": {"role": "assistant", "content": "El código es SIM-123."}}])
    outcome = run_agent("lee el código", complete_client, approve=approve_yes, reader=fake_reader, max_steps=3)
    assert "SIM-123" in outcome and complete_client.calls == 2 and events == ["approve", "read"]
    print("[OK] ciclo completo simulado: tool call → permiso → resultado → respuesta")

    events.clear()
    result = read_file_after_permission(
        "dato_sintetico.txt", workspace=root, approve=approve_no, reader=fake_reader
    )
    assert result.get("denied") and events == ["deny"], "una denegación no debe leer"
    print("[OK] denegación sin lectura")

    events.clear()
    result = read_file_after_permission(
        "../fuera.txt", workspace=root, approve=approve_yes, reader=fake_reader
    )
    assert not result["ok"] and events == [], "una ruta ascendente debe rechazarse antes del permiso/lector"
    print("[OK] rechazo de ruta fuera del workspace")

    bad_client = FakeClient([{"message": {"role": "assistant", "content": "", "tool_calls": "mal formado"}}])
    outcome = run_agent("lee el archivo", bad_client, approve=approve_yes, reader=fake_reader)
    assert "Salida mal formada" in outcome and bad_client.calls == 1
    print("[OK] respuesta mal formada sin ejecución")

    invalid_client = FakeClient([fake_tool_response("../secreto.txt"), {"message": {"role": "assistant", "content": "rechazado"}}])
    events.clear()
    outcome = run_agent("lee fuera", invalid_client, approve=approve_yes, reader=fake_reader, max_steps=2)
    assert "rechazado" in outcome and events == [], "arguments inválidos no deben pedir permiso ni leer"
    print("[OK] argumentos/ruta inválidos no llegan al lector")
    parsed, error = validate_tool_call({"function": {"name": "leer_archivo", "arguments": {"path": "dato_sintetico.txt", "extra": True}}})
    assert parsed is None and error and "únicamente 'path'" in error
    print("[OK] argumentos adicionales rechazados por el esquema")

    looping_client = FakeClient([fake_tool_response(), fake_tool_response()])
    events.clear()
    outcome = run_agent("lee el archivo", looping_client, approve=approve_yes, reader=fake_reader, max_steps=1)
    assert "límite de 1 paso" in outcome and events == [], "no debe ejecutar si no queda paso para procesar el resultado"
    print("[OK] límite de pasos detiene llamadas pendientes")
    print("[SIMULACIÓN] Los casos anteriores usaron respuestas/lectores falsos; no contactaron Ollama ni leyeron el disco.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Agente mínimo Qwen/Ollama con lectura local aprobada.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"modelo de Ollama (predeterminado: {DEFAULT_MODEL})")
    parser.add_argument("--message", help="petición inicial; si se omite, se pregunta en consola")
    parser.add_argument("--max-steps", type=int, default=DEFAULT_MAX_STEPS, help="máximo de turnos de modelo (1–10)")
    parser.add_argument("--self-check", action="store_true", help="ejecuta comprobaciones simuladas sin Ollama ni lecturas reales")
    args = parser.parse_args()

    if args.self_check:
        return self_check()
    if not 1 <= args.max_steps <= 10:
        parser.error("--max-steps debe estar entre 1 y 10")
    prompt = args.message
    if prompt is None:
        try:
            prompt = input("Tarea para Qwen: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nCancelado.")
            return 130
    if not prompt:
        parser.error("la petición no puede estar vacía")

    print(f"Workspace del agente: {WORKSPACE}")
    print("Herramientas disponibles: leer_archivo (permiso requerido por llamada)")
    client = OllamaClient(args.model)
    result = run_agent(prompt, client, max_steps=args.max_steps)
    print("\nRespuesta final del agente:")
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
