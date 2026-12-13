#!/usr/bin/env python3
"""Envía la misma imagen y pregunta a Qwen/Ollama y Codex CLI."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import shutil
import struct
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
QUESTION_PATH = HERE / "6_pregunta_vision.json"
IMAGE_PATH = (
    REPO_ROOT
    / "uso-de-ia-y-agentes"
    / "Figuras"
    / "2_Prompts_Tokens_Y_Ventana_De_Contexto"
    / "6_Imagen_Prueba_Vision.png"
)
DEFAULT_OUTPUT = HERE / "6_resultados_vision.json"
DEFAULT_OLLAMA_MODEL = "qwen3.5:9b"
DEFAULT_CODEX_MODEL = "gpt-6-luna"


def get_json(url: str, timeout: float) -> dict[str, Any]:
    request = Request(url, method="GET")
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Ollama respondió HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"No se pudo contactar con Ollama: {exc.reason}") from exc


def post_json(url: str, payload: dict[str, Any], timeout: float) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = Request(url, data=body, headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Ollama respondió HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"No se pudo contactar con Ollama: {exc.reason}") from exc


def seconds(value: Any) -> float | None:
    if not isinstance(value, (int, float)):
        return None
    return round(value / 1_000_000_000, 6)


def save(path: Path, result: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def warmup_ollama(base_url: str, model: str, context: int, timeout: float) -> dict[str, Any]:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "Responde únicamente: LISTO"}],
        "stream": False,
        "keep_alive": "5m",
        "think": False,
        "options": {
            "temperature": 0,
            "seed": 42,
            "num_ctx": context,
            "num_predict": 8,
        },
    }
    started = time.perf_counter()
    response = post_json(f"{base_url.rstrip('/')}/api/chat", payload, timeout)
    return {
        "wall_seconds": round(time.perf_counter() - started, 6),
        "load_seconds": seconds(response.get("load_duration")),
        "response": response.get("message", {}).get("content", ""),
    }


def run_ollama(
    base_url: str,
    model: str,
    prompt: str,
    image_b64: str,
    context: int,
    max_tokens: int,
    timeout: float,
) -> dict[str, Any]:
    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": prompt,
                "images": [image_b64],
            }
        ],
        "stream": False,
        "keep_alive": "5m",
        "think": False,
        "options": {
            "temperature": 0,
            "seed": 42,
            "num_ctx": context,
            "num_predict": max_tokens,
        },
    }
    started = time.perf_counter()
    response = post_json(f"{base_url.rstrip('/')}/api/chat", payload, timeout)
    return {
        "model": response.get("model", model),
        "response": response.get("message", {}).get("content", ""),
        "wall_seconds": round(time.perf_counter() - started, 6),
        "load_seconds": seconds(response.get("load_duration")),
        "prompt_eval_seconds": seconds(response.get("prompt_eval_duration")),
        "generation_seconds": seconds(response.get("eval_duration")),
        "prompt_tokens_reported": response.get("prompt_eval_count"),
        "generated_tokens": response.get("eval_count"),
        "done_reason": response.get("done_reason"),
        "input_method": "POST /api/chat; prompt en messages[0].content e imagen Base64 en messages[0].images[0].",
    }


def parse_codex_events(stdout: str) -> tuple[str, dict[str, Any], list[str]]:
    events: list[dict[str, Any]] = []
    for line in stdout.splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    turns = [event for event in events if event.get("type") == "turn.completed"]
    if not turns or not isinstance(turns[-1].get("usage"), dict):
        raise RuntimeError("Codex CLI no devolvió `turn.completed` con métricas de uso.")
    messages = [
        str(event.get("item", {}).get("text", ""))
        for event in events
        if event.get("type") == "item.completed"
        and event.get("item", {}).get("type") == "agent_message"
    ]
    item_types = [
        str(event.get("item", {}).get("type"))
        for event in events
        if event.get("type") == "item.completed"
    ]
    return (messages[-1] if messages else ""), turns[-1]["usage"], item_types


def run_codex(
    codex_path: str,
    model: str,
    prompt: str,
    image_path: Path,
    timeout: float,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="vision-2-6-") as temp_dir:
        workspace = Path(temp_dir)
        staged_image = workspace / image_path.name
        shutil.copyfile(image_path, staged_image)
        staged_hash = hashlib.sha256(staged_image.read_bytes()).hexdigest()
        source_hash = hashlib.sha256(image_path.read_bytes()).hexdigest()
        if staged_hash != source_hash:
            raise RuntimeError("La copia temporal de la imagen no coincide con el archivo de Figuras.")

        command = [
            codex_path,
            "exec",
            "--image",
            str(staged_image),
            "--model",
            model,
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
            completed = subprocess.run(
                command,
                input=prompt,
                text=True,
                capture_output=True,
                cwd=workspace,
                timeout=timeout,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise RuntimeError(f"No se pudo completar Codex CLI: {exc}") from exc
        elapsed = time.perf_counter() - started

    if completed.returncode != 0:
        detail = completed.stderr.strip()[-1800:] or completed.stdout.strip()[-1800:]
        raise RuntimeError(f"Codex CLI terminó con código {completed.returncode}: {detail}")
    message, usage, item_types = parse_codex_events(completed.stdout)
    return {
        "model": model,
        "response": message,
        "wall_seconds": round(elapsed, 6),
        "image_sha256_attached": staged_hash,
        "input_tokens_turn_total": usage.get("input_tokens"),
        "cached_input_tokens": usage.get("cached_input_tokens"),
        "output_tokens": usage.get("output_tokens"),
        "reasoning_output_tokens": usage.get("reasoning_output_tokens"),
        "input_method": "Codex CLI: imagen adjunta al prompt inicial con --image <ruta>; el mismo texto del prompt se lee desde stdin mediante el argumento '-'.",
        "execution": {
            "sandbox": "read-only",
            "ephemeral": True,
            "user_config_ignored": True,
            "reasoning_effort": "none",
            "completed_item_types": item_types,
        },
        "usage_note": "Uso del turno entero de Codex; incluye el arnés e instrucciones y no equivale a prompt_eval_count de Ollama.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Compara Qwen local y Codex con la misma imagen y pregunta.")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434", help="URL base de Ollama.")
    parser.add_argument("--ollama-model", default=DEFAULT_OLLAMA_MODEL, help="Modelo local en Ollama.")
    parser.add_argument("--codex-model", default=DEFAULT_CODEX_MODEL, help="Modelo que Codex CLI debe usar.")
    parser.add_argument("--context", type=int, default=4096, help="Ventana local solicitada a Ollama.")
    parser.add_argument("--max-tokens", type=int, default=160, help="Máximo de tokens de salida local.")
    parser.add_argument("--timeout", type=float, default=240.0, help="Timeout por petición en segundos.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Ruta del JSON de resultados.")
    args = parser.parse_args()

    if not IMAGE_PATH.is_file():
        raise SystemExit(f"No se encuentra la imagen de Figuras: {IMAGE_PATH}")
    if not QUESTION_PATH.is_file():
        raise SystemExit(f"No se encuentra la pregunta/rúbrica: {QUESTION_PATH}")
    codex_path = shutil.which("codex")
    if not codex_path:
        raise SystemExit("No se encuentra Codex CLI en PATH; instálalo e inicia sesión antes de ejecutar el ejercicio.")

    question_data = json.loads(QUESTION_PATH.read_text(encoding="utf-8"))
    prompt = question_data["prompt"]
    image_bytes = IMAGE_PATH.read_bytes()
    if image_bytes[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("La imagen de prueba no es un PNG válido.")
    image_width, image_height = struct.unpack(">II", image_bytes[16:24])
    image_b64 = base64.b64encode(image_bytes).decode("ascii")
    image_hash = hashlib.sha256(image_bytes).hexdigest()
    prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    base_url = args.ollama_url.rstrip("/")
    version = get_json(f"{base_url}/api/version", args.timeout)
    tags = get_json(f"{base_url}/api/tags", args.timeout)
    model_info = next((item for item in tags.get("models", []) if item.get("name") == args.ollama_model), None)
    if model_info is None:
        raise SystemExit(f"No se encuentra {args.ollama_model!r} en Ollama.")
    capabilities = model_info.get("capabilities", [])
    if "vision" not in capabilities:
        raise SystemExit(f"Ollama no declara capacidad vision para {args.ollama_model!r}: {capabilities}")

    warmup = warmup_ollama(base_url, args.ollama_model, args.context, args.timeout)
    result: dict[str, Any] = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "purpose": "Comparar la comprensión visible de una imagen sintética con igual imagen y pregunta.",
        "image": {
            "path_in_repo": "uso-de-ia-y-agentes/Figuras/2_Prompts_Tokens_Y_Ventana_De_Contexto/6_Imagen_Prueba_Vision.png",
            "sha256": image_hash,
            "bytes": len(image_bytes),
            "width_height": f"{image_width}x{image_height}",
        },
        "prompt": prompt,
        "prompt_sha256": prompt_hash,
        "expected_facts_and_rubric": question_data["expected_facts"],
        "rubric": question_data["rubric"],
        "metadata": {
            "ollama_version": version.get("version"),
            "ollama_model": args.ollama_model,
            "ollama_model_capabilities": capabilities,
            "ollama_options": {
                "temperature": 0,
                "seed": 42,
                "num_ctx": args.context,
                "num_predict": args.max_tokens,
                "think": False,
            },
            "ollama_warmup_excluded": warmup,
            "codex_cli_version": subprocess.run(
                [codex_path, "--version"], capture_output=True, text=True, timeout=10, check=False
            ).stdout.strip(),
            "codex_model": args.codex_model,
            "comparison_limit": "Comparación entre el cliente directo Ollama/Qwen y Codex CLI; no aísla solo los pesos porque Codex añade su arnés y la ruta es remota.",
            "latency_limit": "Las latencias de CPU local y servicio Codex no son comparables como benchmark.",
        },
        "runs": {},
    }
    save(args.output, result)
    result["runs"]["qwen_ollama"] = run_ollama(
        base_url,
        args.ollama_model,
        prompt,
        image_b64,
        args.context,
        args.max_tokens,
        args.timeout,
    )
    save(args.output, result)
    result["runs"]["codex"] = run_codex(
        codex_path,
        args.codex_model,
        prompt,
        IMAGE_PATH,
        args.timeout,
    )
    save(args.output, result)

    print(f"Resultados guardados en {args.output}")
    for name, run in result["runs"].items():
        print(f"{name}: {run.get('response', '').strip()} ({run.get('wall_seconds')} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
