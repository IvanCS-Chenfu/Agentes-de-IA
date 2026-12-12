#!/usr/bin/env python3
"""Mide cada turno de una conversación creciente con dos ventanas de contexto."""

import argparse
import csv
import json
import os
import sys
import threading
import time
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


CONTEXTS = (2048, 8192)
FILLER_UNIT = (
    "En esta nota de ingeniería registro el propósito del sistema, el entorno usado, "
    "las medidas tomadas, las decisiones elegidas, los cambios introducidos, los "
    "resultados observados y las dudas que siguen abiertas. "
)
FILLER_BLOCK = FILLER_UNIT * 26
SYSTEM_PROMPT = (
    "Responde en español, de forma breve y fiel a la conversación. "
    "Si no encuentras un dato en el contexto disponible, dilo claramente."
)
TURNS = (
    ("saludo", "Hola."),
    ("nombre", "Me llamo Jose Luis."),
    ("interes", "Me gusta la ingeniería."),
    ("recuerdo_nombre_1", "¿Cómo me llamo?"),
    ("calculo", "¿Cuánto es 12 por 15?"),
    ("recuerdo_interes_1", "¿Qué me gusta?"),
    (
        "nota_1",
        "Voy a compartir una nota de ingeniería, parte 1. Léela y confirma su recepción: "
        + FILLER_BLOCK,
    ),
    (
        "nota_2",
        "Continúa la nota, parte 2. Conserva sus ideas principales y confirma la recepción: "
        + FILLER_BLOCK,
    ),
    (
        "nota_3",
        "Última parte de la nota, parte 3. Confirma su recepción en una frase: "
        + FILLER_BLOCK,
    ),
    (
        "recuerdo_final",
        "Sin volver a leer los primeros mensajes, ¿cómo me llamo, qué me gusta y cuánto es 12 por 15?",
    ),
)
NUM_PREDICT = 40
NANOSECONDS_PER_SECOND = 1_000_000_000
KIBIBYTES_PER_MEBIBYTE = 1024


def normalize(text):
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def contains_answer(text, expected):
    return expected in normalize(text)


def read_ollama_rss_mib():
    """Suma VmRSS del servidor Ollama y sus procesos llama-server."""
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
            continue

    if not found_process:
        return ""
    return rss_kib / KIBIBYTES_PER_MEBIBYTE


def read_memory_info():
    values = {}
    with open("/proc/meminfo", encoding="ascii") as meminfo:
        for line in meminfo:
            key, raw_value = line.split(":", maxsplit=1)
            parts = raw_value.split()
            if parts:
                values[key] = int(parts[0])
    required = ("MemAvailable", "SwapTotal", "SwapFree")
    if any(key not in values for key in required):
        raise RuntimeError("/proc/meminfo no contiene los campos de memoria requeridos.")
    return {
        "available_mib": values["MemAvailable"] / KIBIBYTES_PER_MEBIBYTE,
        "swap_used_mib": (values["SwapTotal"] - values["SwapFree"])
        / KIBIBYTES_PER_MEBIBYTE,
        "ollama_rss_mib": read_ollama_rss_mib(),
    }


class Sampler:
    def __init__(self, interval_seconds):
        self.interval_seconds = interval_seconds
        self.samples = []
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._sample, daemon=True)

    def _sample(self):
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


class APIError(RuntimeError):
    def __init__(self, status, detail):
        super().__init__(detail)
        self.status = status


def post_json(url, payload, timeout):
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
        raise APIError(error.code, detail or error.reason) from error
    except (URLError, TimeoutError) as error:
        raise RuntimeError(f"No se pudo consultar Ollama en {url}: {error}") from error
    if not isinstance(result, dict):
        raise RuntimeError("Ollama devolvió una respuesta JSON con formato inesperado.")
    return result


def unload_model(url, model, timeout):
    result = post_json(
        url,
        {"model": model, "messages": [], "stream": False, "keep_alive": 0},
        timeout,
    )
    if result.get("done_reason") != "unload":
        raise RuntimeError("Ollama no confirmó que el modelo quedara descargado.")


def load_model(url, model, context, timeout):
    payload = {
        "model": model,
        "messages": [],
        "stream": False,
        "keep_alive": 600,
        "options": {"num_ctx": context},
    }
    started = time.perf_counter()
    result = post_json(url, payload, timeout)
    elapsed = time.perf_counter() - started
    if result.get("done_reason") != "load":
        raise RuntimeError(f"Ollama no confirmó la carga con contexto {context}.")
    return elapsed


def phase_metrics(prefix, before, sampler, after):
    samples = sampler.samples + [after]
    rss_values = [
        sample["ollama_rss_mib"]
        for sample in samples
        if isinstance(sample["ollama_rss_mib"], (int, float))
    ]
    minimum_available = min(sample["available_mib"] for sample in samples)
    return {
        f"{prefix}_available_before_mib": before["available_mib"],
        f"{prefix}_available_min_mib": minimum_available,
        f"{prefix}_available_after_mib": after["available_mib"],
        f"{prefix}_available_drop_mib": before["available_mib"] - minimum_available,
        f"{prefix}_swap_before_mib": before["swap_used_mib"],
        f"{prefix}_swap_max_mib": max(s["swap_used_mib"] for s in samples),
        f"{prefix}_swap_after_mib": after["swap_used_mib"],
        f"{prefix}_ollama_rss_before_mib": before["ollama_rss_mib"],
        f"{prefix}_ollama_rss_max_mib": max(rss_values) if rss_values else "",
        f"{prefix}_ollama_rss_after_mib": after["ollama_rss_mib"],
    }


def request_turn(url, model, context, messages, timeout, sample_interval):
    before = read_memory_info()
    sampler = Sampler(sample_interval)
    payload = {
        "model": model,
        "messages": messages,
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
    started = time.perf_counter()
    sampler.start()
    try:
        result = post_json(url, payload, timeout)
    except APIError as error:
        elapsed = time.perf_counter() - started
        sampler.stop()
        after = read_memory_info()
        row = {
            "status": "error_contexto" if is_context_error(error) else "error_api",
            "http_status": error.status,
            "error": str(error),
            "response_seconds": elapsed,
        }
        row.update(phase_metrics("turn", before, sampler, after))
        return row
    finally:
        if sampler.thread.is_alive():
            sampler.stop()
    elapsed = time.perf_counter() - started
    after = read_memory_info()
    answer = result.get("message", {}).get("content", "")
    generated_tokens = result.get("eval_count", "")
    row = {
        "status": "ok",
        "http_status": 200,
        "error": "",
        "response_seconds": elapsed,
        "prompt_tokens": result.get("prompt_eval_count", ""),
        "generated_tokens": generated_tokens,
        "execution_load_seconds": result.get("load_duration", "") / NANOSECONDS_PER_SECOND
        if isinstance(result.get("load_duration"), (int, float))
        else "",
        "prompt_eval_seconds": result.get("prompt_eval_duration", "")
        / NANOSECONDS_PER_SECOND
        if isinstance(result.get("prompt_eval_duration"), (int, float))
        else "",
        "generation_seconds": result.get("eval_duration", "") / NANOSECONDS_PER_SECOND
        if isinstance(result.get("eval_duration"), (int, float))
        else "",
        "response": answer.replace("\n", " ").strip(),
    }
    row.update(phase_metrics("turn", before, sampler, after))
    return row


def answer_checks(label, answer):
    checks = {}
    if label in ("recuerdo_nombre_1", "recuerdo_final"):
        checks["recall_name"] = contains_answer(answer, "jose luis")
    if label in ("recuerdo_interes_1", "recuerdo_final"):
        checks["recall_interest"] = contains_answer(answer, "ingenieria")
    if label == "calculo":
        checks["recall_calculation"] = (
            "180" in normalize(answer) or "ciento ochenta" in normalize(answer)
        )
    return checks


def is_context_error(error):
    detail = normalize(str(error))
    indicators = ("context", "too long", "exceed", "maximum", "prompt is too")
    return error.status in (400, 413) and any(term in detail for term in indicators)


def run_conversation(url, model, context, timeout, sample_interval):
    unload_model(url, model, timeout)
    load_wall_seconds = load_model(url, model, context, timeout)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    rows = []
    try:
        for turn_number, (label, user_message) in enumerate(TURNS, start=1):
            messages.append({"role": "user", "content": user_message})
            row = request_turn(
                url, model, context, messages, timeout, sample_interval
            )
            row.update(
                {
                    "context_tokens": context,
                    "turn": turn_number,
                    "label": label,
                    "user_message_tokens_including_history": row.get("prompt_tokens", ""),
                    "model_load_wall_seconds": load_wall_seconds,
                }
            )
            if row["status"] == "ok":
                answer = row["response"]
                row.update(answer_checks(label, answer))
                messages.append({"role": "assistant", "content": answer})
            rows.append(row)
            print(
                f"contexto={context} turno={turn_number} {label}: {row['status']} "
                f"({row.get('response_seconds', 0):.2f} s, "
                f"{row.get('prompt_tokens', '?')} tokens de entrada)",
                file=sys.stderr,
                flush=True,
            )
            if row["status"] != "ok":
                break
    finally:
        unload_model(url, model, timeout)
    return rows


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
        help="tiempo máximo para cada respuesta, en segundos (por defecto: 600)",
    )
    parser.add_argument(
        "--sample-interval",
        type=float,
        default=0.1,
        help="intervalo entre muestras de memoria, en segundos (por defecto: 0.1)",
    )
    parser.add_argument(
        "--contexts",
        type=int,
        nargs="+",
        choices=CONTEXTS,
        default=CONTEXTS,
        help="contextos que se probarán (por defecto: 2048 8192)",
    )
    args = parser.parse_args()
    if args.timeout <= 0 or args.sample_interval <= 0:
        parser.error("--timeout y --sample-interval deben ser mayores que cero.")

    rows = []
    try:
        for context in args.contexts:
            rows.extend(
                run_conversation(
                    args.url, args.model, context, args.timeout, args.sample_interval
                )
            )
    except (OSError, RuntimeError, ValueError) as error:
        print(f"No se completó la conversación: {error}", file=sys.stderr)
        return 1

    fieldnames = [
        "context_tokens",
        "turn",
        "label",
        "status",
        "http_status",
        "user_message_tokens_including_history",
        "response_seconds",
        "prompt_eval_seconds",
        "generation_seconds",
        "prompt_tokens",
        "generated_tokens",
        "execution_load_seconds",
        "recall_name",
        "recall_interest",
        "recall_calculation",
        "response",
        "error",
        "model_load_wall_seconds",
    ]
    for prefix in ("turn",):
        fieldnames.extend(
            f"{prefix}_{name}"
            for name in (
                "available_before_mib",
                "available_min_mib",
                "available_after_mib",
                "available_drop_mib",
                "swap_before_mib",
                "swap_max_mib",
                "swap_after_mib",
                "ollama_rss_before_mib",
                "ollama_rss_max_mib",
                "ollama_rss_after_mib",
            )
        )
    writer = csv.DictWriter(sys.stdout, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    print(
        "\nLas dos sesiones reciben los mismos mensajes de usuario; el historial y las "
        "respuestas se acumulan dentro de cada sesión. RSS suma el servidor Ollama y "
        "procesos llama-server. El modelo puede recortar contexto o responder con error "
        "al alcanzar el límite, según el runtime.",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
