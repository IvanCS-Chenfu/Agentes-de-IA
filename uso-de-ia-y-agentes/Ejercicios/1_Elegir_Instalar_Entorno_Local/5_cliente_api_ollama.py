#!/usr/bin/env python3
"""Mide chat completo, streaming y dos solicitudes simultáneas a Ollama.

Solo usa la biblioteca estándar. Requiere un servidor Ollama activo y el modelo
indicado ya descargado. Es una demostración local, no un benchmark universal.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import statistics
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional, Tuple, Union


FIELDS = [
    "caso", "cliente", "resultado", "duracion_s", "ttft_s", "fragmentos",
    "intervalo_fragmentos_mediano_ms", "tokens_entrada", "tokens_salida",
    "carga_api_s", "prefill_api_s", "generacion_api_s", "tokens_s_api",
    "tokens_s_pared", "error",
]


def build_request(base_url: str, payload: Dict[str, Any]) -> urllib.request.Request:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return urllib.request.Request(
        f"{base_url.rstrip('/')}/api/chat",
        data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )


def seconds(value: Any) -> Union[float, str]:
    if not isinstance(value, (int, float)):
        return ""
    return round(value / 1_000_000_000, 6)


def normalize_base_url(value: str) -> str:
    value = value.strip()
    if not value.startswith(("http://", "https://")):
        value = f"http://{value}"
    return value.replace("0.0.0.0", "127.0.0.1").rstrip("/")


def run_request(
    base_url: str,
    model: str,
    prompt: str,
    stream: bool,
    case: str,
    client: str,
    barrier: Optional[threading.Barrier] = None,
) -> Tuple[Dict[str, Any], str]:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": stream,
        "think": False,
        "keep_alive": "5m",
        "options": {"temperature": 0, "seed": 42, "num_ctx": 2048, "num_predict": 80},
    }
    row: Dict[str, Any] = {field: "" for field in FIELDS}
    row.update({"caso": case, "cliente": client, "resultado": "error"})
    response_text = ""
    content_parts: List[str] = []
    content_times: List[float] = []
    metrics: Dict[str, Any] = {}
    start = time.perf_counter()

    try:
        request = build_request(base_url, payload)
        if barrier is not None:
            barrier.wait(timeout=30)
        with urllib.request.urlopen(request, timeout=900) as response:
            row["resultado"] = str(response.status)
            if stream:
                for raw_line in response:
                    line = raw_line.strip()
                    if not line:
                        continue
                    event = json.loads(line)
                    message = event.get("message", {})
                    part = message.get("content", "")
                    if part:
                        now = time.perf_counter()
                        content_parts.append(part)
                        content_times.append(now - start)
                    if event.get("done"):
                        metrics = event
            else:
                result = json.loads(response.read().decode("utf-8"))
                content_parts.append(result.get("message", {}).get("content", ""))
                metrics = result
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace").strip()
        row["resultado"] = str(error.code)
        row["error"] = details or str(error.reason)
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError, threading.BrokenBarrierError) as error:
        row["error"] = str(error)
    except Exception as error:  # convierte fallos imprevistos en una fila visible
        row["error"] = f"{type(error).__name__}: {error}"

    elapsed = time.perf_counter() - start
    response_text = "".join(content_parts)
    row["duracion_s"] = round(elapsed, 6)
    row["fragmentos"] = len(content_times) if stream else "no medido"
    if stream and content_times:
        row["ttft_s"] = round(content_times[0], 6)
        intervals = [b - a for a, b in zip(content_times, content_times[1:])]
        if intervals:
            row["intervalo_fragmentos_mediano_ms"] = round(statistics.median(intervals) * 1000, 3)
    row["tokens_entrada"] = metrics.get("prompt_eval_count", "")
    row["tokens_salida"] = metrics.get("eval_count", "")
    row["carga_api_s"] = seconds(metrics.get("load_duration"))
    row["prefill_api_s"] = seconds(metrics.get("prompt_eval_duration"))
    row["generacion_api_s"] = seconds(metrics.get("eval_duration"))
    eval_count = metrics.get("eval_count")
    eval_duration = metrics.get("eval_duration")
    if isinstance(eval_count, (int, float)) and isinstance(eval_duration, (int, float)) and eval_duration > 0:
        row["tokens_s_api"] = round(eval_count / (eval_duration / 1_000_000_000), 3)
    if isinstance(eval_count, (int, float)) and elapsed > 0:
        row["tokens_s_pared"] = round(eval_count / elapsed, 3)
    return row, response_text


def print_csv(rows: List[Dict[str, Any]]) -> None:
    writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="qwen3.5:9b", help="etiqueta que ya existe en Ollama")
    parser.add_argument(
        "--base-url",
        default=os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434"),
        help="origen del servidor (por defecto, localhost:11434)",
    )
    parser.add_argument(
        "--prompt",
        default=(
            "Explica en español qué diferencia hay entre un cliente Python y un servidor Ollama. "
            "Responde en una frase de hasta 40 palabras."
        ),
        help="prompt idéntico usado en todos los casos",
    )
    args = parser.parse_args()
    base_url = normalize_base_url(args.base_url)

    # La petición de calentamiento carga el modelo antes de iniciar la tabla.
    warmup, _ = run_request(
        base_url, args.model, "Responde únicamente: listo.", False, "calentamiento", "cliente-0"
    )
    if warmup["resultado"] != "200":
        print_csv([warmup])
        return 1

    rows: List[Dict[str, Any]] = []
    complete, complete_text = run_request(
        base_url, args.model, args.prompt, False, "respuesta-completa", "cliente-1"
    )
    rows.append(complete)
    streamed, streamed_text = run_request(
        base_url, args.model, args.prompt, True, "streaming", "cliente-1"
    )
    rows.append(streamed)

    barrier = threading.Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(run_request, base_url, args.model, args.prompt, True,
                        "dos-clientes-simultaneos", f"cliente-{index}", barrier)
            for index in (1, 2)
        ]
        concurrent = [future.result() for future in futures]
    rows.extend(result[0] for result in concurrent)

    print_csv(rows)
    for label, answer in [
        ("respuesta-completa", complete_text),
        ("streaming", streamed_text),
        ("concurrencia cliente-1", concurrent[0][1]),
        ("concurrencia cliente-2", concurrent[1][1]),
    ]:
        print(f"\n[{label}] {answer}", file=sys.stderr)
    return 0 if all(row["resultado"] == "200" for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
