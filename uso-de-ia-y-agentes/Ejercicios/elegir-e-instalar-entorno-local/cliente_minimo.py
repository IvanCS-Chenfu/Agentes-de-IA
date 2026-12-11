#!/usr/bin/env python3
"""Envía un único mensaje al servidor local de Ollama y muestra su respuesta."""

import argparse
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def segundos(valor):
    return round(valor / 1_000_000_000, 3) if isinstance(valor, (int, float)) else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt", help="mensaje que recibirá el modelo")
    parser.add_argument(
        "--model",
        default=os.environ.get("OLLAMA_MODEL", "qwen3.5:9b"),
        help="etiqueta local del modelo (por defecto: qwen3.5:9b)",
    )
    parser.add_argument(
        "--url",
        default=os.environ.get("OLLAMA_CHAT_URL", "http://127.0.0.1:11434/api/chat"),
        help="endpoint de chat de Ollama",
    )
    parser.add_argument(
        "--context",
        type=int,
        default=4096,
        help="límite de contexto solicitado (por defecto: 4096)",
    )
    args = parser.parse_args()

    payload = {
        "model": args.model,
        "messages": [{"role": "user", "content": args.prompt}],
        "stream": False,
        "think": False,
        "options": {"num_ctx": args.context, "num_predict": 256, "temperature": 0.2},
    }
    request = Request(
        args.url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=600) as response:
            result = json.load(response)
    except (HTTPError, URLError, TimeoutError) as error:
        print(f"No se pudo consultar Ollama: {error}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as error:
        print(f"Ollama devolvió una respuesta JSON no válida: {error}", file=sys.stderr)
        return 1

    print(result.get("message", {}).get("content", ""))

    metrics = {
        "model": result.get("model"),
        "context_requested": args.context,
        "prompt_tokens": result.get("prompt_eval_count"),
        "load_seconds": segundos(result.get("load_duration")),
        "prompt_seconds": segundos(result.get("prompt_eval_duration")),
        "generated_tokens": result.get("eval_count"),
        "generation_seconds": segundos(result.get("eval_duration")),
        "total_seconds": segundos(result.get("total_duration")),
    }
    generation_seconds = metrics["generation_seconds"]
    if generation_seconds and metrics["generated_tokens"] is not None:
        metrics["generation_tokens_per_second"] = round(
            metrics["generated_tokens"] / generation_seconds, 2
        )
    print("\nMétricas disponibles:")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
