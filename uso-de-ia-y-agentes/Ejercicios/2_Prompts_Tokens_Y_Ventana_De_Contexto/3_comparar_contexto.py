#!/usr/bin/env python3
"""Compara qué evidencia llega a Qwen directo y qué puede leer Codex del workspace."""

from __future__ import annotations

import argparse
import hashlib
import json
import secrets
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

OLLAMA_URL = "http://127.0.0.1:11434"
OLLAMA_MODEL = "qwen3.5:9b"
CODEX_MODEL = "gpt-6-luna"
DEFAULT_CONTEXT = 4096
DEFAULT_NUM_PREDICT = 64
DOCUMENT_TEMPLATE = Path(__file__).with_name("3_documento_sintetico.md")
QUESTION = (
    'En el informe de validación de la Estación Boreal, ¿cuál es el "Código de verificación"? '
    "Si el dato no está entre la información recibida, responde exactamente NO DISPONIBLE; no lo inventes."
)


def post_json(url: str, payload: dict[str, Any], timeout: int = 300) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[-1200:]
        raise RuntimeError(f"Ollama respondió HTTP {exc.code}: {detail or exc.reason}") from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"No se pudo completar la petición a {url}: {exc}") from exc
    if not isinstance(data, dict):
        raise RuntimeError("El servicio devolvió una respuesta JSON inesperada.")
    return data


def get_json(url: str, timeout: int = 30) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"Accept": "application/json"}, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[-1200:]
        raise RuntimeError(f"Ollama respondió HTTP {exc.code}: {detail or exc.reason}") from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"No se pudo consultar {url}: {exc}") from exc
    if not isinstance(data, dict):
        raise RuntimeError("El servicio devolvió una respuesta JSON inesperada.")
    return data


def ollama_chat(
    base_url: str,
    model: str,
    text: str,
    context: int,
    num_predict: int,
) -> dict[str, Any]:
    started = time.perf_counter()
    result = post_json(
        f"{base_url.rstrip('/')}/api/chat",
        {
            "model": model,
            "messages": [{"role": "user", "content": text}],
            "stream": False,
            "think": False,
            "keep_alive": "5m",
            "options": {
                "num_ctx": context,
                "num_predict": num_predict,
                "temperature": 0,
                "seed": 42,
            },
        },
    )
    elapsed = time.perf_counter() - started
    return {
        "model": result.get("model"),
        "response": result.get("message", {}).get("content", ""),
        "prompt_eval_count": result.get("prompt_eval_count"),
        "eval_count": result.get("eval_count"),
        "prompt_eval_seconds": round(result.get("prompt_eval_duration", 0) / 1e9, 3),
        "generation_seconds": round(result.get("eval_duration", 0) / 1e9, 3),
        "wall_seconds": round(elapsed, 3),
    }


def codex_read_file(
    codex_path: str,
    codex_model: str,
    document: str,
    timeout: int,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="contexto-2-3-") as working_directory:
        document_path = Path(working_directory) / "documento_sintetico.md"
        document_path.write_text(document, encoding="utf-8")
        prompt = (
            'En el workspace hay un archivo llamado "documento_sintetico.md". '
            "Léelo usando una operación de solo lectura y busca el campo Código de verificación. "
            "Devuelve exclusivamente su valor exacto, sin comillas ni explicación. "
            "Si no lo encuentras, responde NO DISPONIBLE."
        )
        command = [
            codex_path,
            "exec",
            "--model",
            codex_model,
            "--sandbox",
            "read-only",
            "--ephemeral",
            "--skip-git-repo-check",
            "--ignore-user-config",
            "-c",
            "model_reasoning_effort=none",
            "--json",
            "-",
        ]
        started = time.perf_counter()
        try:
            result = subprocess.run(
                command,
                input=prompt,
                text=True,
                capture_output=True,
                cwd=working_directory,
                timeout=timeout,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise RuntimeError(f"No se pudo ejecutar Codex CLI: {exc}") from exc
        elapsed = time.perf_counter() - started

    if result.returncode != 0:
        detail = result.stderr.strip()[-1800:] or result.stdout.strip()[-1800:]
        raise RuntimeError(f"Codex CLI terminó con código {result.returncode}: {detail}")

    events = []
    for line in result.stdout.splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    turns = [event for event in events if event.get("type") == "turn.completed"]
    if not turns or "usage" not in turns[-1]:
        raise RuntimeError("Codex CLI no devolvió `turn.completed` con uso del turno.")

    messages = [
        event.get("item", {}).get("text", "")
        for event in events
        if event.get("type") == "item.completed"
        and event.get("item", {}).get("type") == "agent_message"
    ]
    commands = []
    for event in events:
        item = event.get("item", {})
        if event.get("type") == "item.completed" and item.get("type") == "command_execution":
            commands.append(
                {
                    "command": str(item.get("command") or ""),
                    "status": item.get("status"),
                }
            )
    file_read_observed = any("documento_sintetico.md" in item["command"] for item in commands)
    usage = turns[-1]["usage"]
    return {
        "model": codex_model,
        "response": messages[-1] if messages else "",
        "input_tokens_turn_total": usage.get("input_tokens"),
        "cached_input_tokens": usage.get("cached_input_tokens"),
        "output_tokens": usage.get("output_tokens"),
        "wall_seconds": round(elapsed, 3),
        "read_only_command_events": commands,
        "file_read_observed": file_read_observed,
        "scope_note": "Métrica del turno completo de Codex; incluye el arnés y sus instrucciones, no equivale al contenido del archivo.",
    }


def run(args: argparse.Namespace) -> dict[str, Any]:
    if not DOCUMENT_TEMPLATE.is_file():
        raise RuntimeError(f"No se encuentra la plantilla sintética: {DOCUMENT_TEMPLATE}")
    template = DOCUMENT_TEMPLATE.read_text(encoding="utf-8")
    if template.count("{{MARCADOR}}") != 1:
        raise RuntimeError("La plantilla debe contener exactamente un marcador {{MARCADOR}}.")
    marker = secrets.token_hex(4).upper()
    document = template.replace("{{MARCADOR}}", marker)
    document_hash = hashlib.sha256(document.encode("utf-8")).hexdigest()

    version = get_json(f"{args.ollama_url.rstrip('/')}/api/version")
    tags = get_json(f"{args.ollama_url.rstrip('/')}/api/tags")
    installed = {model.get("name") for model in tags.get("models", [])}
    if args.model not in installed:
        raise RuntimeError(f"No se encuentra {args.model} en Ollama. Modelos disponibles: {sorted(installed)}")

    warmup = ollama_chat(args.ollama_url, args.model, "Prueba breve de calentamiento.", args.context, 1)
    question_only = ollama_chat(args.ollama_url, args.model, QUESTION, args.context, args.num_predict)
    document_in_message = f"{QUESTION}\n\n--- Inicio del documento recibido como texto ---\n{document}\n--- Fin del documento ---"
    qwen_with_document = ollama_chat(
        args.ollama_url, args.model, document_in_message, args.context, args.num_predict
    )

    codex_result = None
    codex_version = None
    if not args.without_codex:
        codex_path = shutil.which("codex")
        if not codex_path:
            raise RuntimeError("No se encontró Codex CLI; instálalo o usa --without-codex.")
        codex_version = subprocess.run(
            [codex_path, "--version"], capture_output=True, text=True, timeout=10, check=False
        ).stdout.strip()
        codex_result = codex_read_file(codex_path, args.codex_model, document, args.codex_timeout)

    runs = [
        {
            "id": "qwen_sin_documento",
            "path": "Qwen directo; una petición con el texto de la pregunta y sin historial ni archivo.",
            "evidence_in_model_input": False,
            "expected_marker_found": marker in question_only["response"],
            "expected_abstention_found": "NO DISPONIBLE" in question_only["response"].upper(),
            **question_only,
        },
        {
            "id": "qwen_documento_en_mensaje",
            "path": "Qwen directo; una petición con la pregunta y el documento completo como texto del mensaje user.",
            "evidence_in_model_input": True,
            "expected_marker_found": marker in qwen_with_document["response"],
            **qwen_with_document,
        },
    ]
    if codex_result is not None:
        runs.append(
            {
                "id": "codex_archivo_en_workspace",
                "path": "Codex CLI en un workspace temporal; se le pide leer documento_sintetico.md con una operación de solo lectura.",
                "evidence_in_model_input": "El arnés puede incorporar el resultado de la lectura; la petición no contiene el texto del archivo.",
                "expected_marker_found": marker in codex_result["response"],
                **codex_result,
            }
        )

    for run_result in runs:
        print(
            f"{run_result['id']}: marcador encontrado={run_result['expected_marker_found']}; "
            f"respuesta={run_result['response'][:180]!r}"
        )
    if codex_result is not None:
        print(f"Codex leyó el archivo en un comando observado: {codex_result['file_read_observed']}")

    return {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "purpose": "Distinguir límite de ventana de contexto, contenido enviado por el cliente y lectura de archivo por un arnés.",
        "metadata": {
            "ollama_version": version.get("version"),
            "ollama_model": args.model,
            "ollama_request": {
                "role": "user",
                "history": "sin historial; cada condición es una llamada independiente",
                "temperature": 0,
                "seed": 42,
                "num_ctx": args.context,
                "num_predict": args.num_predict,
                "think": False,
            },
            "warmup_seconds_excluded": warmup["wall_seconds"],
            "document_template": DOCUMENT_TEMPLATE.name,
            "document_sha256": document_hash,
            "document_characters": len(document),
            "document_marker": marker,
            "codex_model": args.codex_model if codex_result is not None else None,
            "codex_cli_version": codex_version,
            "codex_reasoning_effort": "none" if codex_result is not None else None,
            "interpretation": "Se mide acceso a la evidencia y tamaño observado de la petición. El modelo no obtiene acceso al disco por sí solo: lo proporciona Codex al ejecutar una lectura. Las métricas Codex incluyen su arnés y no se comparan numéricamente con prompt_eval_count.",
        },
        "question": QUESTION,
        "runs": runs,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ollama-url", default=OLLAMA_URL, help="URL base del servidor Ollama.")
    parser.add_argument("--model", default=OLLAMA_MODEL, help="Modelo local instalado en Ollama.")
    parser.add_argument("--codex-model", default=CODEX_MODEL, help="Modelo indicado a Codex CLI.")
    parser.add_argument("--context", type=int, default=DEFAULT_CONTEXT, help="Ventana solicitada a Ollama.")
    parser.add_argument("--num-predict", type=int, default=DEFAULT_NUM_PREDICT, help="Máximo de tokens de salida local.")
    parser.add_argument("--codex-timeout", type=int, default=240, help="Tiempo máximo de la ejecución Codex, en segundos.")
    parser.add_argument("--without-codex", action="store_true", help="Ejecuta solo los dos casos de Qwen.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).with_name("3_resultados_contexto.json"),
        help="Archivo JSON donde guardar las entradas, respuestas y métricas.",
    )
    args = parser.parse_args()
    if args.context <= 0 or args.num_predict <= 0 or args.codex_timeout <= 0:
        parser.error("--context, --num-predict y --codex-timeout deben ser positivos.")

    try:
        results = run(args)
    except RuntimeError as exc:
        parser.exit(1, f"Error: {exc}\n")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Resultados guardados en {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
