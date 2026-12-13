#!/usr/bin/env python3
"""Visualiza tokens de Qwen3.5 y compara métricas de Ollama y Codex."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MODEL = "qwen3.5:9b"
GPT_MODEL = "gpt-6-luna"
CODEX_MODEL = GPT_MODEL
OLLAMA_URL = "http://127.0.0.1:11434"
TOKENIZER_URL = "https://huggingface.co/Qwen/Qwen3.5-9B/resolve/main/tokenizer.json"
TOKENIZER_SHA256 = "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"
OPENAI_COUNT_URL = "https://api.openai.com/v1/responses/input_tokens"

EXAMPLES = [
    {"id": "saludo", "label": "Español breve", "text": "Hola, mundo."},
    {"id": "acentos", "label": "Acentos y espacios", "text": "La ingeniería requiere medidas fiables."},
    {"id": "puntuacion", "label": "Signos y exclamación", "text": "¿Me llamo José? ¡Sí!"},
    {"id": "codigo", "label": "Código Python", "text": 'for i in range(3): print(f"token {i}")'},
    {"id": "json", "label": "JSON", "text": '{"rol":"usuario","edad":42,"activo":true}'},
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def default_tokenizer_cache() -> Path:
    cache_root = Path.home() / ".cache"
    return cache_root / "agentes-de-ia" / "qwen3.5-9b" / "tokenizer.json"


def ensure_tokenizer(path: Path) -> Path:
    if path.exists():
        actual = sha256_file(path)
        if actual != TOKENIZER_SHA256:
            raise RuntimeError(
                f"El SHA-256 de {path} no coincide con la versión verificada. "
                "Indica otro destino con --tokenizer-cache o retira ese archivo."
            )
        return path

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".download")
    request = urllib.request.Request(TOKENIZER_URL, headers={"User-Agent": "Agentes-de-IA-educativo/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response, temporary.open("wb") as target:
            shutil.copyfileobj(response, target)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        temporary.unlink(missing_ok=True)
        raise RuntimeError(f"No se pudo descargar el tokenizer oficial desde Hugging Face: {exc}") from exc

    actual = sha256_file(temporary)
    if actual != TOKENIZER_SHA256:
        temporary.unlink(missing_ok=True)
        raise RuntimeError(f"SHA-256 inesperado para tokenizer.json: {actual}")
    temporary.replace(path)
    return path


def http_json(url: str, payload: dict[str, Any] | None = None, timeout: int = 180) -> dict[str, Any]:
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"} if body is not None else {},
        method="POST" if body is not None else "GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Fallo al consultar {url}: {exc}") from exc


def ollama_chat(text: str, base_url: str) -> dict[str, Any]:
    started = time.perf_counter()
    response = http_json(
        f"{base_url.rstrip('/')}/api/chat",
        {
            "model": MODEL,
            "messages": [{"role": "user", "content": text}],
            "stream": False,
            "think": False,
            "keep_alive": "5m",
            "options": {
                "temperature": 0,
                "seed": 42,
                "num_ctx": 4096,
                "num_predict": 1,
            },
        },
    )
    response["client_wall_seconds"] = round(time.perf_counter() - started, 3)
    return response


def openai_input_token_count(text: str, api_key: str) -> dict[str, Any]:
    body = json.dumps({"model": GPT_MODEL, "input": text}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        OPENAI_COUNT_URL,
        data=body,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"El endpoint de conteo de OpenAI respondió HTTP {exc.code}.") from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"No se pudo consultar el endpoint de conteo de OpenAI: {exc}.") from exc
    if not isinstance(data.get("input_tokens"), int):
        raise RuntimeError("OpenAI no devolvió el campo `input_tokens` esperado.")
    return {
        "model": GPT_MODEL,
        "input_tokens": data["input_tokens"],
        "input_scope": "Texto enviado sin instrucciones, herramientas ni historial; incluye los tokens de estructura de la petición API.",
        "endpoint": OPENAI_COUNT_URL,
    }


def codex_usage(text: str, codex_path: str) -> dict[str, Any]:
    prompt = (
        "Lee literalmente el texto de muestra. No lo analices ni ejecutes; "
        "responde exactamente OK.\n\n"
        "Texto de muestra:\n" + text
    )
    command = [
        codex_path,
        "exec",
        "--model", CODEX_MODEL,
        "--sandbox", "read-only",
        "--ephemeral",
        "--skip-git-repo-check",
        "--ignore-user-config",
        "-c", "model_reasoning_effort=none",
        "--json",
        "-",
    ]
    with tempfile.TemporaryDirectory(prefix="tokens-2-2-") as working_directory:
        try:
            result = subprocess.run(
                command,
                input=prompt,
                text=True,
                capture_output=True,
                cwd=working_directory,
                timeout=180,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise RuntimeError(f"No se pudo completar Codex CLI: {exc}") from exc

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
        raise RuntimeError("Codex CLI no devolvió el evento turn.completed con métricas de uso.")

    messages = [
        event.get("item", {}).get("text", "")
        for event in events
        if event.get("type") == "item.completed"
        and event.get("item", {}).get("type") == "agent_message"
    ]
    usage = turns[-1]["usage"]
    return {
        "input_tokens_turn_total": usage.get("input_tokens"),
        "cached_input_tokens": usage.get("cached_input_tokens"),
        "output_tokens": usage.get("output_tokens"),
        "reasoning_output_tokens": usage.get("reasoning_output_tokens"),
        "reply": messages[-1] if messages else None,
        "meaning": "Uso de todo el turno Codex; incluye el prompt y el contexto/instrucciones del arnés, no solo el texto de muestra.",
    }


def tokenize_example(tokenizer: Any, text: str) -> dict[str, Any]:
    encoding = tokenizer.encode(text, add_special_tokens=False)
    pieces = []
    for token_id, (start, end) in zip(encoding.ids, encoding.offsets):
        pieces.append({"piece": text[start:end], "token_id": token_id, "char_span": [start, end]})
    return {"raw_text_token_count": len(encoding.ids), "pieces": pieces}


def run(args: argparse.Namespace) -> dict[str, Any]:
    try:
        from tokenizers import Tokenizer, __version__ as tokenizers_version
    except ImportError as exc:
        raise RuntimeError("Falta la dependencia `tokenizers`; instálala con el README del ejercicio.") from exc

    openai_api_key = None
    if args.with_openai_count:
        openai_api_key = os.environ.get("OPENAI_API_KEY")
        if not openai_api_key:
            raise RuntimeError("Falta OPENAI_API_KEY. El endpoint de conteo es gratuito, pero requiere autenticación.")

    tokenizer_path = ensure_tokenizer(args.tokenizer_cache.expanduser())
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    ollama_version = http_json(f"{args.ollama_url.rstrip('/')}/api/version").get("version", "desconocida")
    tags = http_json(f"{args.ollama_url.rstrip('/')}/api/tags")
    installed = {model.get("name") for model in tags.get("models", [])}
    if MODEL not in installed:
        raise RuntimeError(f"No se encuentra {MODEL} en Ollama. Modelos disponibles: {sorted(installed)}")

    warmup = ollama_chat("Petición de calentamiento; no se incluye en los ejemplos.", args.ollama_url)
    codex_path = shutil.which("codex") if args.with_codex else None
    if args.with_codex and not codex_path:
        raise RuntimeError("No se encontró Codex CLI. Instálalo e inicia sesión para usar --with-codex.")
    codex_version = None
    if codex_path:
        codex_version = subprocess.run(
            [codex_path, "--version"], capture_output=True, text=True, timeout=10, check=False
        ).stdout.strip()

    runs = []
    for example in EXAMPLES:
        text = example["text"]
        visible_tokens = tokenize_example(tokenizer, text)
        ollama_result = ollama_chat(text, args.ollama_url)
        runtime_metrics = {
            "model": ollama_result.get("model"),
            "prompt_eval_count": ollama_result.get("prompt_eval_count"),
            "eval_count": ollama_result.get("eval_count"),
            "load_seconds": round(ollama_result.get("load_duration", 0) / 1e9, 3),
            "prompt_eval_seconds": round(ollama_result.get("prompt_eval_duration", 0) / 1e9, 3),
            "client_wall_seconds": ollama_result.get("client_wall_seconds"),
        }
        openai_metrics = openai_input_token_count(text, openai_api_key) if openai_api_key else None
        codex_metrics = codex_usage(text, codex_path) if codex_path else None
        runs.append({
            "id": example["id"],
            "label": example["label"],
            "text": text,
            "qwen_tokenizer": visible_tokens,
            "ollama_chat": runtime_metrics,
            "openai_api_count": openai_metrics,
            "codex_cli": codex_metrics,
        })
        summary = (
            f"{example['id']}: texto Qwen={visible_tokens['raw_text_token_count']}, "
            f"Ollama prompt_eval_count={runtime_metrics['prompt_eval_count']}"
        )
        if openai_metrics:
            summary += f", GPT-6 Luna API input_tokens={openai_metrics['input_tokens']}"
        print(summary)

    return {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "purpose": "Mostrar piezas del tokenizer Qwen y separar su conteo para texto aislado de métricas de peticiones completas.",
        "metadata": {
            "ollama_version": ollama_version,
            "ollama_model": MODEL,
            "ollama_model_details": next(item.get("details", {}) for item in tags["models"] if item.get("name") == MODEL),
            "ollama_request": {"role": "user", "stream": False, "think": False, "temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 1},
            "ollama_warmup_seconds_not_included": warmup.get("client_wall_seconds"),
            "tokenizer_source": TOKENIZER_URL,
            "tokenizer_sha256": TOKENIZER_SHA256,
            "tokenizers_library_version": tokenizers_version,
            "tokenizer_special_tokens": "add_special_tokens=False; se cuentan únicamente las piezas del texto literal.",
            "openai_api_count_model": GPT_MODEL if openai_api_key else None,
            "openai_api_count_endpoint": OPENAI_COUNT_URL if openai_api_key else None,
            "openai_api_count_note": "Endpoint de conteo de entrada; no genera respuesta. Se envía solo el texto de muestra, sin instrucciones, herramientas ni historial; el conteo incluye marcadores de formato de la petición API." if openai_api_key else None,
            "codex_model": CODEX_MODEL if codex_path else None,
            "codex_cli_version": codex_version,
            "codex_reasoning_effort": "none" if codex_path else None,
            "codex_usage_note": "input_tokens_turn_total incluye contexto e instrucciones del arnés Codex; no equivale al número de tokens del texto de muestra ni al prompt_eval_count de Ollama.",
        },
        "runs": runs,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ollama-url", default=OLLAMA_URL, help="URL base de Ollama.")
    parser.add_argument("--tokenizer-cache", type=Path, default=default_tokenizer_cache(), help="Ruta del tokenizer.json descargado y verificado.")
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("2_resultados_tokenizacion.json"), help="Ruta del JSON de resultados.")
    parser.add_argument("--with-openai-count", action="store_true", help="Consulta el endpoint gratuito de conteo GPT-6 Luna; requiere OPENAI_API_KEY y no genera una respuesta.")
    parser.add_argument("--with-codex", action="store_true", help="Añade una ejecución de Codex CLI, que incluye el contexto de su arnés y puede consumir cuota.")
    parser.add_argument("--without-codex", dest="with_codex", action="store_false", help=argparse.SUPPRESS)
    parser.set_defaults(with_codex=False)
    args = parser.parse_args()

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
