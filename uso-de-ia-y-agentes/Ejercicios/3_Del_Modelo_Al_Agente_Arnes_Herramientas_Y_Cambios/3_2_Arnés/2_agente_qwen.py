#!/usr/bin/env python3
"""Bucle mínimo de agente Qwen/Ollama con lectura y escritura aprobadas.

El modo predeterminado solo permite leer. --enable-write añade una herramienta
de escritura que muestra un diff y pide permisos separados para leer y guardar.
La raíz del agente es el directorio de este script. --self-check usa dobles:
no contacta Ollama ni lee/escribe el contenido de archivos de prueba reales.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
import stat
import sys
import tempfile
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

WRITE_TOOL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "escribir_archivo",
        "description": (
            "Propone el contenido completo de un archivo de texto dentro del "
            "workspace 3_2_Arnés. El arnés pide permiso para leer el archivo "
            "y preparar un diff, y vuelve a pedir permiso antes de escribir."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Ruta relativa del archivo."},
                "content": {"type": "string", "description": "Contenido UTF-8 propuesto."},
            },
            "required": ["path", "content"],
            "additionalProperties": False,
        },
    },
}

WRITE_SYSTEM_MESSAGE = (
    SYSTEM_MESSAGE
    + " Si la persona pide crear o modificar un archivo, usa escribir_archivo "
    "con el contenido completo; no afirmes que se guardó hasta recibir el "
    "resultado de la herramienta. El arnés mostrará un diff y pedirá permisos "
    "separados para leer y escribir. No solicites ejecutar el código."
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


def ask_write_permission(relative_path: str, diff_text: str) -> bool:
    """Muestra el cambio completo y pide aprobación para esa escritura."""
    print(f"\nDiff propuesto para {relative_path}:")
    sys.stdout.write(diff_text)
    if diff_text and not diff_text.endswith("\n"):
        print()
    print(f"Permiso requerido: escribir {relative_path}")
    print(f"Workspace permitido: {WORKSPACE}")
    try:
        answer = input("¿Autorizas esta escritura? [s/N]: ").strip().lower()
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


def _resolve_write_target(raw_path: Any, workspace: Path) -> tuple[PurePosixPath | None, Path | None, str | None]:
    relative, error = validate_relative_path(raw_path)
    if error:
        return None, None, f"ruta rechazada: {error}"
    try:
        root = workspace.resolve(strict=True)
        target = (root / Path(*relative.parts)).resolve(strict=False)
        target.relative_to(root)
        target.parent.resolve(strict=True).relative_to(root)
    except ValueError:
        return None, None, "ruta rechazada: sale del workspace permitido"
    except OSError as exc:
        return None, None, f"no se pudo resolver el destino: {exc}"
    return relative, target, None


def _stat_token(path: Path) -> tuple[int, int, int, int]:
    info = path.stat()
    return (info.st_dev, info.st_ino, info.st_mtime_ns, info.st_size)


def _atomic_write_inside_workspace(
    target: Path,
    content: str,
    *,
    workspace: Path,
    existed: bool,
    original_stat: tuple[int, int, int, int] | None,
) -> None:
    """Writes atomically and aborts if the destination changed after review."""
    root = workspace.resolve(strict=True)
    current = target.resolve(strict=False)
    current.relative_to(root)
    current.parent.resolve(strict=True).relative_to(root)
    if existed:
        if original_stat is None or not current.is_file() or _stat_token(current) != original_stat:
            raise RuntimeError("el archivo cambió desde que se mostró el diff; no se escribió")
    elif current.exists():
        raise RuntimeError("el archivo apareció después de revisar el diff; no se sobrescribió")

    temp_path: Path | None = None
    try:
        fd, temp_name = tempfile.mkstemp(prefix=".agente-", suffix=".tmp", dir=current.parent)
        temp_path = Path(temp_name)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        if existed and original_stat is not None:
            os.chmod(temp_path, stat.S_IMODE(current.stat().st_mode))

        # Revalidate the canonical destination immediately before replacement.
        rechecked = (root / Path(*current.relative_to(root).parts)).resolve(strict=False)
        rechecked.relative_to(root)
        if existed:
            if not rechecked.is_file() or _stat_token(rechecked) != original_stat:
                raise RuntimeError("el archivo cambió durante la escritura; se canceló")
            os.replace(temp_path, rechecked)
        else:
            # link() fails if another process created the destination meanwhile.
            os.link(temp_path, rechecked)
            temp_path.unlink()
        temp_path = None
    finally:
        if temp_path is not None:
            try:
                temp_path.unlink()
            except OSError:
                pass


def write_file_after_permission(
    raw_path: Any,
    content: Any,
    *,
    workspace: Path = WORKSPACE,
    approve_read: Callable[[str], bool] = ask_read_permission,
    approve_write: Callable[[str, str], bool] = ask_write_permission,
    reader: Callable[[Path], str | None] | None = None,
    writer: Callable[[Path, str], None] | None = None,
) -> dict[str, Any]:
    """Reads for a diff with permission, then asks separately before writing."""
    relative, error = validate_relative_path(raw_path)
    if error:
        return {"ok": False, "error": f"ruta rechazada: {error}"}
    if not isinstance(content, str):
        return {"ok": False, "error": "content debe ser texto"}
    if len(content.encode("utf-8")) > MAX_FILE_BYTES:
        return {"ok": False, "error": f"el contenido supera el límite de {MAX_FILE_BYTES} bytes"}

    shown_path = relative.as_posix()
    print(f"\nPermiso requerido: leer {shown_path} para preparar y revisar el diff")
    print(f"Workspace permitido: {workspace}")
    try:
        answer = input("¿Autorizas esta lectura? [s/N]: ").strip().lower() if approve_read is ask_read_permission else None
    except (EOFError, KeyboardInterrupt):
        print()
        answer = None
    if approve_read is ask_read_permission:
        read_allowed = answer in {"s", "si", "sí", "y", "yes"}
    else:
        read_allowed = approve_read(shown_path)
    if not read_allowed:
        log(f"DENEGADA: no se inspeccionó ni escribió {shown_path}")
        return {"ok": False, "denied": True, "error": "lectura para preparar el diff denegada"}

    relative, target, error = _resolve_write_target(raw_path, workspace)
    if error or target is None or relative is None:
        return {"ok": False, "error": error or "destino inválido"}

    existed = False
    original = ""
    original_stat: tuple[int, int, int, int] | None = None
    try:
        if reader is not None:
            read_value = reader(Path(relative.as_posix()))
            existed = read_value is not None
            original = read_value or ""
        elif target.exists():
            if not target.is_file():
                return {"ok": False, "error": "el destino aprobado no es un archivo regular"}
            if target.stat().st_size > MAX_FILE_BYTES:
                return {"ok": False, "error": f"el archivo supera el límite de {MAX_FILE_BYTES} bytes"}
            original_stat = _stat_token(target)
            original = target.read_text(encoding="utf-8")
            existed = True
    except (OSError, UnicodeError) as exc:
        return {"ok": False, "error": f"no se pudo leer el destino aprobado: {exc}"}

    from_name = f"a/{shown_path}" if existed else "/dev/null"
    diff_text = "".join(
        difflib.unified_diff(
            original.splitlines(keepends=True),
            content.splitlines(keepends=True),
            fromfile=from_name,
            tofile=f"b/{shown_path}",
        )
    )
    if not diff_text:
        log(f"SIN CAMBIOS: {shown_path}")
        return {"ok": True, "unchanged": True, "path": shown_path, "written": False}

    if approve_write is ask_write_permission:
        write_allowed = ask_write_permission(shown_path, diff_text)
    else:
        write_allowed = approve_write(shown_path, diff_text)
    if not write_allowed:
        log(f"DENEGADA: no se escribió {shown_path}")
        return {"ok": False, "denied": True, "error": "escritura denegada; el archivo queda intacto"}

    try:
        if writer is not None:
            writer(Path(shown_path), content)
        else:
            _atomic_write_inside_workspace(
                target,
                content,
                workspace=workspace,
                existed=existed,
                original_stat=original_stat,
            )
    except (OSError, RuntimeError) as exc:
        return {"ok": False, "error": f"no se pudo guardar el archivo: {exc}"}

    status = "ESCRITURA simulada" if writer is not None else "ESCRITURA aprobada y completada"
    log(f"{status}: {shown_path} ({len(content.encode('utf-8'))} bytes)")
    return {
        "ok": True,
        "path": shown_path,
        "written": True,
        "operation": "updated" if existed else "created",
        "bytes_written": len(content.encode("utf-8")),
        "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
    }


def validate_tool_call(call: Any, *, allow_write: bool = False) -> tuple[dict[str, Any] | None, str | None]:
    if not isinstance(call, dict):
        return None, "la llamada no es un objeto"
    function = call.get("function")
    if not isinstance(function, dict):
        return None, "falta el objeto function"
    name = function.get("name")
    arguments = function.get("arguments")
    if name == "leer_archivo":
        allowed_arguments = {"path"}
    elif name == "escribir_archivo" and allow_write:
        allowed_arguments = {"path", "content"}
    else:
        return None, f"herramienta no registrada: {name!r}"
    if not isinstance(arguments, dict):
        return None, "arguments debe ser un objeto JSON"
    if set(arguments) != allowed_arguments:
        expected = " y ".join(f"'{key}'" for key in sorted(allowed_arguments))
        return None, f"argumentos inválidos: se exigen únicamente {expected}"
    _, path_error = validate_relative_path(arguments.get("path"))
    if path_error:
        return None, f"argumento path inválido: {path_error}"
    if name == "escribir_archivo":
        text = arguments.get("content")
        if not isinstance(text, str):
            return None, "argumento content debe ser texto"
        if len(text.encode("utf-8")) > MAX_FILE_BYTES:
            return None, f"argumento content supera {MAX_FILE_BYTES} bytes"
    return {"name": name, "arguments": arguments}, None


class OllamaClient:
    """Cliente mínimo de la API local POST /api/chat."""

    def __init__(self, model: str, timeout: float = 300.0, tools: list[dict[str, Any]] | None = None) -> None:
        self.model = model
        self.timeout = timeout
        self.tools = tools if tools is not None else TOOL_SCHEMA

    def chat(self, messages: list[dict[str, Any]]) -> dict[str, Any]:
        payload = {
            "model": self.model,
            "messages": messages,
            "tools": self.tools,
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
    approve_write: Callable[[str, str], bool] = ask_write_permission,
    reader: Callable[[Path], str] | None = None,
    writer: Callable[[Path, str], None] | None = None,
    enable_write: bool = False,
) -> str:
    if not 1 <= max_steps <= 10:
        raise ValueError("max_steps debe estar entre 1 y 10")

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": WRITE_SYSTEM_MESSAGE if enable_write else SYSTEM_MESSAGE},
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
            normalized, call_error = validate_tool_call(call, allow_write=enable_write)
            if call_error:
                log(f"RECHAZADA antes de pedir permiso: {call_error}")
                raw_function = call.get("function") if isinstance(call, dict) else None
                requested_name = raw_function.get("name") if isinstance(raw_function, dict) else None
                result_name = requested_name if isinstance(requested_name, str) and requested_name else "__rechazada__"
                tool_results.append({"tool_name": result_name, "content": json.dumps({"ok": False, "error": call_error}, ensure_ascii=False)})
                continue

            args = normalized["arguments"]
            started_tool = time.perf_counter()
            if normalized["name"] == "leer_archivo":
                result = read_file_after_permission(args["path"], approve=approve, reader=reader)
            else:
                result = write_file_after_permission(
                    args["path"],
                    args["content"],
                    approve_read=approve,
                    approve_write=approve_write,
                    reader=reader,
                    writer=writer,
                )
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


def fake_write_tool_response(path: str, content: str) -> dict[str, Any]:
    return {
        "message": {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "function": {
                        "name": "escribir_archivo",
                        "arguments": {"path": path, "content": content},
                    }
                }
            ],
        },
        "total_duration": 10_000_000,
    }


def self_check() -> int:
    """Ejercita controles con dobles; no llama a Ollama ni lee/escribe contenido real."""
    print("[SIMULACIÓN] Las aprobaciones, lectores y escritores de esta opción son dobles.")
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

    write_events: list[str] = []
    generated_code = "def sumar(a, b):\n    return a + b\n"
    read_for_diff = lambda _path: (write_events.append("read") or None)
    approve_diff_read = lambda _path: (write_events.append("approve_read") or True)
    deny_write = lambda _path, _diff: (write_events.append("deny_write") or False)
    fake_writer = lambda _path, _text: write_events.append("write")
    result = write_file_after_permission(
        "3_suma.py",
        generated_code,
        workspace=root,
        approve_read=approve_diff_read,
        approve_write=deny_write,
        reader=read_for_diff,
        writer=fake_writer,
    )
    assert result.get("denied") and write_events == ["approve_read", "read", "deny_write"], "una denegación debe impedir la escritura"
    print("[OK] muestra de diff y denegación sin escritura")

    write_events.clear()
    allow_write = lambda _path, diff: (write_events.append("approve_write") or "def sumar" in diff)
    result = write_file_after_permission(
        "3_suma.py",
        generated_code,
        workspace=root,
        approve_read=approve_diff_read,
        approve_write=allow_write,
        reader=read_for_diff,
        writer=fake_writer,
    )
    assert result.get("written") and result.get("operation") == "created"
    assert write_events == ["approve_read", "read", "approve_write", "write"], "la lectura y escritura deben aprobarse por separado"
    print("[OK] diff, permisos separados y escritura simulada en orden")

    write_events.clear()
    result = write_file_after_permission(
        "../fuera.py",
        generated_code,
        workspace=root,
        approve_read=approve_diff_read,
        approve_write=allow_write,
        reader=read_for_diff,
        writer=fake_writer,
    )
    assert not result["ok"] and write_events == [], "una ruta externa no debe pedir permisos ni escribir"
    print("[OK] rechazo de escritura fuera del workspace")

    write_events.clear()
    write_client = FakeClient(
        [
            fake_write_tool_response("3_suma.py", generated_code),
            {"message": {"role": "assistant", "content": "He creado la función sumar."}},
        ]
    )
    outcome = run_agent(
        "crea la función sumar",
        write_client,
        max_steps=3,
        approve=approve_diff_read,
        approve_write=allow_write,
        reader=read_for_diff,
        writer=fake_writer,
        enable_write=True,
    )
    assert "función sumar" in outcome and write_client.calls == 2
    assert write_events == ["approve_read", "read", "approve_write", "write"]
    print("[OK] loop completo simulado: tool call → diff → permisos → escritura → respuesta")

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
    print("[SIMULACIÓN] Casos con dobles; no se contactó Ollama ni se leyó/escribió contenido de archivos reales.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Agente Qwen/Ollama con lectura aprobada y escritura opcional revisable.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"modelo de Ollama (predeterminado: {DEFAULT_MODEL})")
    parser.add_argument("--message", help="petición inicial; si se omite, se pregunta en consola")
    parser.add_argument("--max-steps", type=int, default=DEFAULT_MAX_STEPS, help="máximo de turnos de modelo (1–10)")
    parser.add_argument("--enable-write", action="store_true", help="habilita escribir_archivo con diff y permisos separados para lectura/escritura")
    parser.add_argument("--self-check", action="store_true", help="ejecuta comprobaciones simuladas sin Ollama ni contenido real del workspace")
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
    tools = TOOL_SCHEMA + ([WRITE_TOOL_SCHEMA] if args.enable_write else [])
    available = "leer_archivo"
    if args.enable_write:
        available += ", escribir_archivo (permisos separados y diff)"
    print(f"Herramientas disponibles: {available}")
    client = OllamaClient(args.model, tools=tools)
    result = run_agent(prompt, client, max_steps=args.max_steps, enable_write=args.enable_write)
    print("\nRespuesta final del agente:")
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
