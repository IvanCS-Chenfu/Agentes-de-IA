#!/usr/bin/env python3
"""Compara dos peticiones secuenciales y simultáneas contra Ollama.

El ajuste OLLAMA_NUM_PARALLEL se configura al iniciar el servidor; este cliente
no lo cambia. Ejecuta el mismo programa con el servidor configurado a 1 y a 2.
Es una demostración controlada, no un benchmark universal.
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
from typing import Any, Dict, List, Optional, Tuple


PROMPT = (
    "Copia sin comillas exactamente esta frase: La inferencia local procesa "
    "solicitudes mediante un modelo cargado; el servidor administra la "
    "ejecución, el cliente envía mensajes y las métricas permiten comparar "
    "latencia, memoria y rendimiento."
)
EXPECTED = (
    "La inferencia local procesa solicitudes mediante un modelo cargado; el "
    "servidor administra la ejecución, el cliente envía mensajes y las métricas "
    "permiten comparar latencia, memoria y rendimiento."
)
FIELDS = [
    "repeticion", "paralelismo_servidor_declarado", "caso", "cliente",
    "resultado", "respuesta_correcta", "duracion_s", "ttft_s",
    "tokens_entrada", "tokens_salida", "prefill_api_s", "generacion_api_s",
    "tokens_s_api", "tokens_s_pared", "rss_ollama_pico_mib",
    "ram_disponible_min_mib", "swap_max_mib", "error",
]
NANOSECONDS_PER_SECOND = 1_000_000_000
KIBIBYTES_PER_MEBIBYTE = 1024


def normalize_base_url(value: str) -> str:
    value = value.strip()
    if not value.startswith(("http://", "https://")):
        value = f"http://{value}"
    return value.replace("0.0.0.0", "127.0.0.1").rstrip("/")


def request_json(base_url: str, payload: Dict[str, Any]) -> urllib.request.Request:
    return urllib.request.Request(
        f"{base_url}/api/chat",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )


def seconds(value: Any) -> Any:
    if isinstance(value, (int, float)):
        return round(value / NANOSECONDS_PER_SECOND, 6)
    return ""


def read_process_rss_mib() -> Any:
    """Suma RSS del proceso Ollama y sus procesos llama-server en Linux."""
    rss_kib = 0
    found = False
    try:
        pids = os.listdir("/proc")
    except OSError:
        return ""
    for pid in pids:
        if not pid.isdigit():
            continue
        try:
            with open(f"/proc/{pid}/comm", encoding="ascii") as stream:
                name = stream.read().strip().lower()
            if name == "llama-server":
                with open(f"/proc/{pid}/cmdline", "rb") as stream:
                    executable = stream.read().split(b"\0", maxsplit=1)[0]
                if "ollama" not in executable.decode("utf-8", errors="replace").lower():
                    continue
            elif name != "ollama" and not name.startswith("ollama_"):
                continue
            with open(f"/proc/{pid}/status", encoding="ascii") as stream:
                for line in stream:
                    if line.startswith("VmRSS:"):
                        rss_kib += int(line.split()[1])
                        found = True
                        break
        except (FileNotFoundError, PermissionError, ProcessLookupError, ValueError):
            continue
    return round(rss_kib / KIBIBYTES_PER_MEBIBYTE, 2) if found else ""


def read_memory_mib() -> Tuple[Any, Any]:
    try:
        values: Dict[str, int] = {}
        with open("/proc/meminfo", encoding="ascii") as stream:
            for line in stream:
                key, raw = line.split(":", maxsplit=1)
                parts = raw.split()
                if parts:
                    values[key] = int(parts[0])
        available = values.get("MemAvailable")
        swap_total = values.get("SwapTotal")
        swap_free = values.get("SwapFree")
        if available is None or swap_total is None or swap_free is None:
            return "", ""
        return round(available / KIBIBYTES_PER_MEBIBYTE, 2), round(
            (swap_total - swap_free) / KIBIBYTES_PER_MEBIBYTE, 2
        )
    except (OSError, ValueError):
        return "", ""


class ResourceSampler:
    def __init__(self) -> None:
        self.samples: List[Tuple[Any, Any, Any]] = []
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._sample, daemon=True)

    def _sample(self) -> None:
        while not self.stop_event.is_set():
            available, swap = read_memory_mib()
            self.samples.append((read_process_rss_mib(), available, swap))
            self.stop_event.wait(0.1)

    def __enter__(self) -> "ResourceSampler":
        available, swap = read_memory_mib()
        self.samples.append((read_process_rss_mib(), available, swap))
        self.thread.start()
        return self

    def __exit__(self, *_: Any) -> None:
        self.stop_event.set()
        self.thread.join()

    def summary(self) -> Tuple[Any, Any, Any]:
        rss = [row[0] for row in self.samples if isinstance(row[0], (int, float))]
        available = [row[1] for row in self.samples if isinstance(row[1], (int, float))]
        swap = [row[2] for row in self.samples if isinstance(row[2], (int, float))]
        return (
            round(max(rss), 2) if rss else "",
            round(min(available), 2) if available else "",
            round(max(swap), 2) if swap else "",
        )


def run_request(
    base_url: str,
    model: str,
    context: int,
    max_tokens: int,
    client: str,
    case: str,
    barrier: Optional[threading.Barrier] = None,
) -> Tuple[Dict[str, Any], str]:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": PROMPT}],
        "stream": True,
        "think": False,
        "keep_alive": "5m",
        "options": {
            "temperature": 0,
            "seed": 42,
            "num_ctx": context,
            "num_predict": max_tokens,
        },
    }
    row: Dict[str, Any] = {field: "" for field in FIELDS}
    row.update({"caso": case, "cliente": client, "resultado": "error"})
    chunks: List[str] = []
    metrics: Dict[str, Any] = {}
    started = time.perf_counter()
    try:
        request = request_json(base_url, payload)
        if barrier is not None:
            barrier.wait(timeout=30)
        with urllib.request.urlopen(request, timeout=600) as response:
            row["resultado"] = str(response.status)
            for raw_line in response:
                line = raw_line.strip()
                if not line:
                    continue
                event = json.loads(line)
                part = event.get("message", {}).get("content", "")
                if part:
                    if not chunks:
                        row["ttft_s"] = round(time.perf_counter() - started, 6)
                    chunks.append(part)
                if event.get("done"):
                    metrics = event
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace").strip()
        row["resultado"] = str(error.code)
        row["error"] = detail or str(error.reason)
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as error:
        row["error"] = str(error)
    except Exception as error:
        row["error"] = f"{type(error).__name__}: {error}"

    elapsed = time.perf_counter() - started
    answer = "".join(chunks).strip()
    normalized = " ".join(answer.split())
    expected = " ".join(EXPECTED.split())
    row["duracion_s"] = round(elapsed, 6)
    row["respuesta_correcta"] = str(normalized == expected).lower()
    row["tokens_entrada"] = metrics.get("prompt_eval_count", "")
    row["tokens_salida"] = metrics.get("eval_count", "")
    row["prefill_api_s"] = seconds(metrics.get("prompt_eval_duration"))
    row["generacion_api_s"] = seconds(metrics.get("eval_duration"))
    output_tokens = metrics.get("eval_count")
    generation_ns = metrics.get("eval_duration")
    if isinstance(output_tokens, (int, float)) and isinstance(generation_ns, (int, float)) and generation_ns > 0:
        row["tokens_s_api"] = round(output_tokens / (generation_ns / NANOSECONDS_PER_SECOND), 3)
    if isinstance(output_tokens, (int, float)) and elapsed > 0:
        row["tokens_s_pared"] = round(output_tokens / elapsed, 3)
    return row, answer


def print_csv(rows: List[Dict[str, Any]]) -> None:
    writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="qwen3.5:9b", help="etiqueta que ya existe en Ollama")
    parser.add_argument(
        "--base-url", default=os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434"),
        help="origen del servidor Ollama",
    )
    parser.add_argument(
        "--server-parallelism", type=int, choices=(1, 2), required=True,
        help="valor con el que se inició Ollama; solo queda anotado en el CSV",
    )
    parser.add_argument("--context", type=int, default=2048, help="num_ctx de cada petición")
    parser.add_argument("--max-tokens", type=int, default=64, help="límite de salida corto")
    parser.add_argument("--repetitions", type=int, default=1, help="repeticiones por caso")
    args = parser.parse_args()
    if args.context < 128 or args.max_tokens < 1 or args.repetitions < 1:
        parser.error("context debe ser >=128 y max-tokens/repetitions deben ser positivos")
    base_url = normalize_base_url(args.base_url)

    warmup_payload = {
        "model": args.model,
        "messages": [{"role": "user", "content": "Responde solo: listo."}],
        "stream": False,
        "think": False,
        "keep_alive": "5m",
        "options": {"temperature": 0, "seed": 42, "num_ctx": args.context, "num_predict": 8},
    }
    try:
        with urllib.request.urlopen(request_json(base_url, warmup_payload), timeout=600) as response:
            warmup = json.load(response)
        if response.status != 200 or not warmup.get("message", {}).get("content", "").strip():
            raise RuntimeError("la respuesta de calentamiento llegó vacía")
    except Exception as error:
        print(f"No se pudo calentar {args.model} en {base_url}: {error}", file=sys.stderr)
        return 1

    rows: List[Dict[str, Any]] = []
    answers: List[Tuple[str, str]] = []
    for repetition in range(1, args.repetitions + 1):
        for case in ("secuencial", "simultaneo"):
            sampler = ResourceSampler()
            with sampler:
                if case == "secuencial":
                    pair = [
                        run_request(base_url, args.model, args.context, args.max_tokens,
                                    f"cliente-{i}", case)
                        for i in (1, 2)
                    ]
                else:
                    barrier = threading.Barrier(2)
                    with ThreadPoolExecutor(max_workers=2) as pool:
                        futures = [
                            pool.submit(run_request, base_url, args.model, args.context,
                                        args.max_tokens, f"cliente-{i}", case, barrier)
                            for i in (1, 2)
                        ]
                        pair = [future.result() for future in futures]
            peak_rss, min_available, max_swap = sampler.summary()
            for row, answer in pair:
                row.update({
                    "repeticion": repetition,
                    "paralelismo_servidor_declarado": args.server_parallelism,
                    "rss_ollama_pico_mib": peak_rss,
                    "ram_disponible_min_mib": min_available,
                    "swap_max_mib": max_swap,
                })
                rows.append(row)
                answers.append((f"{case}/{row['cliente']}", answer))

    print_csv(rows)
    for label, answer in answers:
        print(f"[{label}] {answer}", file=sys.stderr)
    failed = [row for row in rows if row["resultado"] != "200" or row["respuesta_correcta"] != "true"]
    if failed:
        print("Al menos una petición falló o no reprodujo la respuesta fijada.", file=sys.stderr)
        return 1
    # Resumen descriptivo: el CSV conserva todas las observaciones individuales.
    for case in ("secuencial", "simultaneo"):
        times = [float(row["duracion_s"]) for row in rows if row["caso"] == case]
        if times:
            print(
                f"Resumen {case}: mediana por petición "
                f"{statistics.median(times):.3f} s ({len(times)} observaciones).",
                file=sys.stderr,
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
