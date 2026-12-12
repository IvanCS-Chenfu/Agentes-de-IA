#!/usr/bin/env python3
"""Separa la carga del modelo de la generación y compara tres contextos."""

import argparse
import csv
import json
import os
import sys
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


CONTEXTS = (2048, 4096, 8192)
PROMPT_UNIT = (
    "La memoria de contexto conserva los tokens recientes que el modelo utiliza "
    "para interpretar una solicitud. "
)
PROMPT = PROMPT_UNIT * 100 + "Resume brevemente la idea repetida."
NUM_PREDICT = 64
NANOSECONDS_PER_SECOND = 1_000_000_000
KIBIBYTES_PER_MEBIBYTE = 1024


def read_ollama_rss_mib():
    """Suma VmRSS del servidor Ollama y de sus procesos llama-server."""
    rss_kib = 0
    found_process = False
    try:
        pids = os.listdir("/proc")
    except OSError:
        return ""

    for pid in pids:
        if not pid.isdigit():
            continue
        try:
            with open(f"/proc/{pid}/comm", encoding="ascii") as comm_file:
                process_name = comm_file.read().strip().lower()
            if process_name == "llama-server":
                with open(f"/proc/{pid}/cmdline", "rb") as cmdline_file:
                    executable = cmdline_file.read().split(b"\0", maxsplit=1)[0]
                executable = executable.decode("utf-8", errors="replace").lower()
                if "ollama" not in executable:
                    continue
            elif process_name != "ollama" and not process_name.startswith("ollama_"):
                continue
            with open(f"/proc/{pid}/status", encoding="ascii") as status_file:
                for line in status_file:
                    if line.startswith("VmRSS:"):
                        rss_kib += int(line.split()[1])
                        found_process = True
                        break
        except (FileNotFoundError, PermissionError, ProcessLookupError, ValueError):
            # El proceso puede terminar entre la enumeración y la lectura.
            continue

    if not found_process:
        return ""
    return rss_kib / KIBIBYTES_PER_MEBIBYTE


def read_memory_info():
    """Lee memoria global y RSS agregado de los procesos Ollama, en MiB."""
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
        "ollama_rss_mib": read_ollama_rss_mib(),
    }


class MemorySampler:
    """Muestrea RAM global, swap y RSS de Ollama durante una fase."""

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
                pass
            self.stop_event.wait(self.interval_seconds)

    def start(self):
        self.samples.append(read_memory_info())
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        self.thread.join()


def post_json(url, payload, timeout, action):
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.load(response)
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace").strip()
        raise RuntimeError(
            f"Ollama respondió HTTP {error.code} al {action}: {detail or error.reason}"
        ) from error
    except (URLError, TimeoutError) as error:
        raise RuntimeError(f"No se pudo consultar Ollama en {url}: {error}") from error

    if not isinstance(result, dict):
        raise RuntimeError("Ollama devolvió una respuesta JSON con formato inesperado.")
    return result


def seconds_from_nanoseconds(value):
    if not isinstance(value, (int, float)):
        return ""
    return value / NANOSECONDS_PER_SECOND


def unload_model(url, model, timeout):
    result = post_json(
        url,
        {"model": model, "messages": [], "stream": False, "keep_alive": 0},
        timeout,
        "descargar el modelo",
    )
    if result.get("done_reason") != "unload":
        raise RuntimeError("Ollama no confirmó que el modelo quedara descargado.")


def phase_memory(prefix, before, sampler, after):
    samples = sampler.samples + [after]
    rss_values = [
        sample["ollama_rss_mib"]
        for sample in samples
        if isinstance(sample["ollama_rss_mib"], (int, float))
    ]
    return {
        f"{prefix}_available_before_mib": before["available_mib"],
        f"{prefix}_available_min_mib": min(s["available_mib"] for s in samples),
        f"{prefix}_available_after_mib": after["available_mib"],
        f"{prefix}_available_drop_mib": before["available_mib"]
        - min(s["available_mib"] for s in samples),
        f"{prefix}_swap_before_mib": before["swap_used_mib"],
        f"{prefix}_swap_max_mib": max(s["swap_used_mib"] for s in samples),
        f"{prefix}_swap_after_mib": after["swap_used_mib"],
        f"{prefix}_ollama_rss_before_mib": before["ollama_rss_mib"],
        f"{prefix}_ollama_rss_max_mib": max(rss_values) if rss_values else "",
        f"{prefix}_ollama_rss_after_mib": after["ollama_rss_mib"],
    }


def load_context(url, model, context, timeout, sample_interval):
    """Carga el modelo con una ventana concreta y mide solo esa fase."""
    before = read_memory_info()
    sampler = MemorySampler(sample_interval)
    payload = {
        "model": model,
        "messages": [],
        "stream": False,
        "keep_alive": 600,
        "options": {"num_ctx": context},
    }
    sampler.start()
    started = time.perf_counter()
    try:
        result = post_json(url, payload, timeout, "cargar el modelo")
    finally:
        sampler.stop()
    elapsed = time.perf_counter() - started
    after = read_memory_info()
    if result.get("done_reason") != "load":
        raise RuntimeError(
            f"Ollama no confirmó una carga nueva para num_ctx={context}; "
            "comprueba que el modelo estaba descargado antes de iniciar."
        )
    return elapsed, phase_memory("load", before, sampler, after)


def run_inference(url, model, context, timeout, sample_interval):
    """Mide una generación después de que el modelo ya está cargado."""
    before = read_memory_info()
    sampler = MemorySampler(sample_interval)
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": PROMPT}],
        "stream": False,
        "think": False,
        "keep_alive": 600,
        "options": {
            "num_ctx": context,
            "num_predict": NUM_PREDICT,
            "temperature": 0,
            "seed": 42,
        },
    }
    sampler.start()
    try:
        result = post_json(url, payload, timeout, "generar la respuesta")
    finally:
        sampler.stop()
    after = read_memory_info()
    generated_tokens = result.get("eval_count")
    generation_seconds = seconds_from_nanoseconds(result.get("eval_duration"))
    tokens_per_second = ""
    if isinstance(generated_tokens, (int, float)) and generation_seconds:
        tokens_per_second = generated_tokens / generation_seconds

    row = {
        "context_requested_tokens": context,
        "prompt_tokens": result.get("prompt_eval_count", ""),
        "generated_tokens": generated_tokens if generated_tokens is not None else "",
        "execution_load_seconds": seconds_from_nanoseconds(result.get("load_duration")),
        "prompt_seconds": seconds_from_nanoseconds(result.get("prompt_eval_duration")),
        "generation_seconds": generation_seconds,
        "execution_total_seconds": seconds_from_nanoseconds(result.get("total_duration")),
        "generation_tokens_per_second": tokens_per_second,
    }
    row.update(phase_memory("execution", before, sampler, after))
    return row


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
        help="tiempo máximo para cada fase, en segundos (por defecto: 600)",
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
            unload_model(args.url, args.model, args.timeout)
            try:
                load_seconds, load_memory = load_context(
                    args.url, args.model, context, args.timeout, args.sample_interval
                )
                execution = run_inference(
                    args.url, args.model, context, args.timeout, args.sample_interval
                )
            finally:
                unload_model(args.url, args.model, args.timeout)
            row = {
                "context_requested_tokens": context,
                "load_wall_seconds": load_seconds,
            }
            row.update(load_memory)
            row.update(
                {
                    key: value
                    for key, value in execution.items()
                    if key != "context_requested_tokens"
                }
            )
            rows.append(row)
    except (OSError, RuntimeError, ValueError) as error:
        print(f"No se completó la medición: {error}", file=sys.stderr)
        return 1

    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
    print(
        "\nLa fase de carga usa una petición vacía; la de ejecución genera una respuesta "
        "con el modelo ya cargado. MemAvailable y swap son globales. RSS suma procesos "
        "del servidor Ollama y sus procesos llama-server; puede incluir otras instancias. "
        "Cada contexto "
        "se mide una vez, en orden fijo; los valores orientan, no son un benchmark.",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
