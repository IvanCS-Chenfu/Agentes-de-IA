#!/usr/bin/env python3
"""Compara dos solicitudes a Ollama con distinto contexto y observa la RAM del sistema."""

import argparse
import csv
import json
import os
import sys
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


CONTEXTS = (2048, 4096)
PROMPT = (
    "Explica en español, en pocas frases, por qué el tamaño de un modelo en disco "
    "no basta para estimar la memoria necesaria durante la inferencia."
)
NANOSECONDS_PER_SECOND = 1_000_000_000
KIBIBYTES_PER_MEBIBYTE = 1024


def read_memory_info():
    """Devuelve memoria disponible y swap usada, en MiB, desde /proc/meminfo."""
    values = {}
    with open("/proc/meminfo", encoding="ascii") as meminfo:
        for line in meminfo:
            key, raw_value = line.split(":", maxsplit=1)
            parts = raw_value.split()
            if parts:
                values[key] = int(parts[0])

    if "MemAvailable" not in values or "SwapTotal" not in values or "SwapFree" not in values:
        raise RuntimeError("/proc/meminfo no contiene los campos de memoria requeridos.")

    return {
        "available_mib": values["MemAvailable"] / KIBIBYTES_PER_MEBIBYTE,
        "swap_used_mib": (values["SwapTotal"] - values["SwapFree"])
        / KIBIBYTES_PER_MEBIBYTE,
    }


class MemorySampler:
    """Muestrea memoria global del sistema mientras Ollama procesa una solicitud."""

    def __init__(self, interval_seconds):
        self.interval_seconds = interval_seconds
        self.samples = []
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._sample_until_stopped, daemon=True)

    def _sample_until_stopped(self):
        while not self.stop_event.is_set():
            try:
                self.samples.append(read_memory_info())
            except (OSError, ValueError, RuntimeError):
                # La lectura puede fallar en sistemas sin procfs; se informa al terminar.
                pass
            self.stop_event.wait(self.interval_seconds)

    def start(self):
        self.samples.append(read_memory_info())
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        self.thread.join()


def seconds_from_nanoseconds(value):
    if not isinstance(value, (int, float)):
        return ""
    return value / NANOSECONDS_PER_SECOND


def unload_model(url, model, timeout):
    """Descarga el modelo para que cada contexto parta del mismo estado."""
    request = Request(
        url,
        data=json.dumps(
            {"model": model, "messages": [], "stream": False, "keep_alive": 0}
        ).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.load(response)
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace").strip()
        raise RuntimeError(
            f"Ollama no pudo descargar el modelo (HTTP {error.code}): "
            f"{detail or error.reason}"
        ) from error
    except (URLError, TimeoutError) as error:
        raise RuntimeError(f"No se pudo consultar Ollama en {url}: {error}") from error

    if not isinstance(result, dict) or result.get("done_reason") != "unload":
        raise RuntimeError("Ollama no confirmó que el modelo quedara descargado.")


def request_context(url, model, context, timeout, sample_interval):
    before = read_memory_info()
    sampler = MemorySampler(sample_interval)
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": PROMPT}],
        "stream": False,
        "think": False,
        "options": {
            "num_ctx": context,
            "num_predict": 96,
            "temperature": 0,
            "seed": 42,
        },
    }
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    sampler.start()
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.load(response)
        if not isinstance(result, dict):
            raise RuntimeError("Ollama devolvió una respuesta JSON con formato inesperado.")
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"Ollama respondió HTTP {error.code}: {detail or error.reason}") from error
    except (URLError, TimeoutError) as error:
        raise RuntimeError(f"No se pudo consultar Ollama en {url}: {error}") from error
    finally:
        sampler.stop()

    after = read_memory_info()
    samples = sampler.samples + [after]
    memory_min = min(sample["available_mib"] for sample in samples)
    swap_max = max(sample["swap_used_mib"] for sample in samples)
    generated_tokens = result.get("eval_count")
    generation_seconds = seconds_from_nanoseconds(result.get("eval_duration"))
    tokens_per_second = ""
    if isinstance(generated_tokens, (int, float)) and generation_seconds:
        tokens_per_second = generated_tokens / generation_seconds

    return {
        "model": result.get("model", model),
        "context_requested_tokens": context,
        "prompt_tokens": result.get("prompt_eval_count", ""),
        "generated_tokens": generated_tokens if generated_tokens is not None else "",
        "load_seconds": seconds_from_nanoseconds(result.get("load_duration")),
        "prompt_seconds": seconds_from_nanoseconds(result.get("prompt_eval_duration")),
        "generation_seconds": generation_seconds,
        "total_seconds": seconds_from_nanoseconds(result.get("total_duration")),
        "generation_tokens_per_second": tokens_per_second,
        "available_before_mib": before["available_mib"],
        "available_min_sampled_mib": memory_min,
        "available_after_mib": after["available_mib"],
        "available_drop_mib": before["available_mib"] - memory_min,
        "swap_used_before_mib": before["swap_used_mib"],
        "swap_used_max_sampled_mib": swap_max,
        "swap_used_after_mib": after["swap_used_mib"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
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
        "--timeout",
        type=float,
        default=600,
        help="tiempo máximo de espera por consulta, en segundos (por defecto: 600)",
    )
    parser.add_argument(
        "--sample-interval",
        type=float,
        default=0.1,
        help="intervalo entre muestras de memoria, en segundos (por defecto: 0.1)",
    )
    args = parser.parse_args()

    if args.timeout <= 0 or args.sample_interval <= 0:
        parser.error("--timeout y --sample-interval deben ser mayores que cero.")

    try:
        rows = []
        for context in CONTEXTS:
            # Asegura que ambas solicitudes incluyan la carga del modelo en la medición.
            unload_model(args.url, args.model, args.timeout)
            try:
                row = request_context(
                    args.url, args.model, context, args.timeout, args.sample_interval
                )
            finally:
                unload_model(args.url, args.model, args.timeout)
            rows.append(row)
    except (OSError, RuntimeError, ValueError) as error:
        print(f"No se completó la medición: {error}", file=sys.stderr)
        return 1

    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
    print(
        "\nMemAvailable y swap son medidas globales del sistema, no memoria atribuible "
        "solo a Ollama. Los mínimos/máximos son muestras periódicas y pueden no capturar "
        "picos breves. Compara los tiempos con cautela: cada contexto se consulta una vez.",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
