#!/usr/bin/env python3
"""Compara historial largo, compactación, reutilización de prefijos y lectura de métricas Ollama."""

from __future__ import annotations

import argparse
import json
import os
import secrets
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


OLLAMA_URL = "http://127.0.0.1:11434"
MODEL = "qwen3.5:9b"
DEFAULT_CONTEXT = 4096
DEFAULT_NUM_PREDICT = 48
SUMMARY_NUM_PREDICT = 160
DATA_FILE = Path(__file__).with_name("4_conversacion_sintetica.json")
QUESTION_TEMPLATE = (
    "Según la conversación, ¿cuál es el código de seguimiento que indiqué? "
    "Responde solo con el código exacto. Si no aparece en la información recibida, "
    "responde exactamente NO DISPONIBLE."
)
SYSTEM_PROMPT = (
    "Responde usando solo la conversación proporcionada. No inventes datos. "
    "Si la información pedida no está presente, responde exactamente NO DISPONIBLE."
)
NANOSECONDS_PER_SECOND = 1_000_000_000
KIBIBYTES_PER_MEBIBYTE = 1024


def get_json(url: str, timeout: int = 20) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"No se pudo consultar {url}: {exc}") from exc
    if not isinstance(data, dict):
        raise RuntimeError(f"Respuesta JSON inesperada de {url}.")
    return data


def post_json(url: str, payload: dict[str, Any], timeout: int = 300) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Accept": "application/json", "Content-Type": "application/json"},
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
        raise RuntimeError("Ollama devolvió una respuesta JSON inesperada.")
    return data


def read_memory_snapshot() -> dict[str, float | None]:
    """Lee memoria global y RSS de procesos Ollama visibles en Linux."""
    meminfo: dict[str, int] = {}
    try:
        with open("/proc/meminfo", encoding="ascii") as stream:
            for line in stream:
                key, _, remainder = line.partition(":")
                if key in {"MemAvailable", "SwapTotal", "SwapFree"}:
                    meminfo[key] = int(remainder.split()[0])
    except (OSError, ValueError, IndexError):
        pass

    rss_kib = 0
    found = False
    try:
        pids = os.listdir("/proc")
    except OSError:
        pids = []
    for pid in pids:
        if not pid.isdigit():
            continue
        try:
            with open(f"/proc/{pid}/comm", encoding="ascii") as stream:
                name = stream.read().strip().lower()
            if name == "llama-server":
                with open(f"/proc/{pid}/cmdline", "rb") as stream:
                    command = stream.read().decode("utf-8", errors="replace").lower()
                if "ollama" not in command:
                    continue
            elif name != "ollama" and not name.startswith("ollama_"):
                continue
            with open(f"/proc/{pid}/status", encoding="ascii") as stream:
                for line in stream:
                    if line.startswith("VmRSS:"):
                        rss_kib += int(line.split()[1])
                        found = True
                        break
        except (FileNotFoundError, PermissionError, ProcessLookupError, ValueError, IndexError):
            continue

    swap_used = None
    if "SwapTotal" in meminfo and "SwapFree" in meminfo:
        swap_used = max(0, meminfo["SwapTotal"] - meminfo["SwapFree"])
    return {
        "mem_available_mib": round(meminfo["MemAvailable"] / KIBIBYTES_PER_MEBIBYTE, 2)
        if "MemAvailable" in meminfo
        else None,
        "swap_used_mib": round(swap_used / KIBIBYTES_PER_MEBIBYTE, 2)
        if swap_used is not None
        else None,
        "ollama_rss_mib": round(rss_kib / KIBIBYTES_PER_MEBIBYTE, 2) if found else None,
    }


class MemorySampler:
    def __init__(self, interval: float = 0.2) -> None:
        self.interval = interval
        self.samples: list[dict[str, float | None]] = []
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._sample, daemon=True)

    def _sample(self) -> None:
        while not self.stop_event.is_set():
            self.samples.append(read_memory_snapshot())
            self.stop_event.wait(self.interval)

    def __enter__(self) -> "MemorySampler":
        self.thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self.stop_event.set()
        self.thread.join(timeout=2)
        self.samples.append(read_memory_snapshot())

    def summary(self) -> dict[str, float | None]:
        values: dict[str, float | None] = {}
        for field in ("mem_available_mib", "swap_used_mib", "ollama_rss_mib"):
            present = [sample[field] for sample in self.samples if sample[field] is not None]
            if not present:
                values[field + "_min"] = None
                values[field + "_max"] = None
            elif field == "mem_available_mib":
                values[field + "_min"] = min(present)
                values[field + "_max"] = max(present)
            else:
                values[field + "_min"] = min(present)
                values[field + "_max"] = max(present)
        return values


def payload_for(
    model: str,
    messages: list[dict[str, str]],
    context: int,
    num_predict: int,
) -> dict[str, Any]:
    return {
        "model": model,
        "messages": messages,
        "stream": False,
        "think": False,
        "keep_alive": "5m",
        "options": {
            "num_ctx": context,
            "num_predict": num_predict,
            "temperature": 0,
            "seed": 42,
        },
    }


def run_call(
    base_url: str,
    payload: dict[str, Any],
    timeout: int,
    expected: str | None = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    with MemorySampler() as sampler:
        result = post_json(
            f"{base_url.rstrip('/')}/api/chat", payload, timeout=timeout
        )
    wall = time.perf_counter() - started
    response = result.get("message", {}).get("content", "")
    matched = bool(expected and expected in response)
    return {
        "response": response,
        "done_reason": result.get("done_reason"),
        "expected_value_found": matched if expected else None,
        "prompt_eval_count": result.get("prompt_eval_count"),
        "prompt_eval_cached_count": result.get("prompt_eval_cached_count"),
        "prompt_eval_duration_seconds": round(
            result.get("prompt_eval_duration", 0) / NANOSECONDS_PER_SECOND, 3
        ),
        "eval_count": result.get("eval_count"),
        "eval_duration_seconds": round(
            result.get("eval_duration", 0) / NANOSECONDS_PER_SECOND, 3
        ),
        "wall_seconds": round(wall, 3),
        **sampler.summary(),
    }


def build_history(
    turns: list[dict[str, str]], marker: str, depth: int, marker_turn: int
) -> list[dict[str, str]]:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for index, turn in enumerate(turns[:depth]):
        user_text = turn["user"]
        if index == marker_turn:
            user_text += f" Mi código de seguimiento es {marker}."
        messages.extend(
            [
                {"role": "user", "content": user_text},
                {"role": "assistant", "content": turn["assistant"]},
            ]
        )
    messages.append({"role": "user", "content": QUESTION_TEMPLATE})
    return messages


def ollama_ps(base_url: str) -> dict[str, Any] | None:
    try:
        data = get_json(f"{base_url.rstrip('/')}/api/ps")
    except RuntimeError:
        return None
    models = data.get("models", [])
    return models[0] if models else None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Mide historial creciente, compactación, caché de prompt y memoria observable en Ollama."
    )
    parser.add_argument("--base-url", default=OLLAMA_URL)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--context", type=int, default=DEFAULT_CONTEXT)
    parser.add_argument("--num-predict", type=int, default=DEFAULT_NUM_PREDICT)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("4_resultados_compactacion_cache.json"))
    args = parser.parse_args()
    if args.context <= 0 or args.num_predict <= 0:
        parser.error("--context y --num-predict deben ser mayores que cero.")
    if not DATA_FILE.is_file():
        parser.error(f"No se encuentra el diálogo sintético: {DATA_FILE}")

    fixture = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    turns = fixture["turns"]
    if len(turns) != 12:
        raise RuntimeError("El diálogo debe contener exactamente 12 turnos para esta prueba.")
    marker = secrets.token_hex(4).upper()
    base_url = args.base_url.rstrip("/")
    version = get_json(f"{base_url}/api/version").get("version", "desconocida")

    warmup = run_call(
        base_url,
        payload_for(
            args.model,
            [{"role": "user", "content": "Responde únicamente: LISTO"}],
            args.context,
            4,
        ),
        args.timeout,
    )

    cases: list[dict[str, Any]] = []
    def measured(case_id: str, messages: list[dict[str, str]], note: str) -> dict[str, Any]:
        call = run_call(
            base_url,
            payload_for(args.model, messages, args.context, args.num_predict),
            args.timeout,
            marker,
        )
        row = {"id": case_id, "note": note, **call}
        cases.append(row)
        return row

    # El marcador permanece en el primer turno mientras la conversación crece.
    for depth in (4, 8, 12):
        measured(
            f"historial_{depth}_turnos",
            build_history(turns, marker, depth, 0),
            "Pregunta fija; se añaden turnos ficticios al mismo historial y el marcador queda al principio.",
        )

    full_early_messages = build_history(turns, marker, 12, 0)
    # Repetir exactamente la petición completa permite observar una métrica de caché si el servidor la ofrece.
    full_repeat = measured(
        "historial_12_turnos_repetido",
        full_early_messages,
        "Repetición exacta del prompt completo de 12 turnos para comprobar reutilización observable.",
    )

    for label, marker_turn in (("medio", 5), ("final", 11)):
        measured(
            f"marcador_{label}",
            build_history(turns, marker, 12, marker_turn),
            "Mismo número de turnos y pregunta; se desplaza el dato relevante dentro del historial.",
        )

    full_messages = build_history(turns, marker, 12, 0)
    summary_messages = [
        {"role": "system", "content": fixture["summary_system"]},
        *full_messages[1:-1],
        {"role": "user", "content": fixture["summary_prompt"]},
    ]
    summary_result = run_call(
        base_url,
        payload_for(args.model, summary_messages, args.context, SUMMARY_NUM_PREDICT),
        args.timeout,
    )
    summary_text = summary_result["response"].strip()
    summary_may_be_truncated = summary_result.get("done_reason") == "length" or (
        summary_result.get("eval_count") is not None
        and summary_result["eval_count"] >= SUMMARY_NUM_PREDICT
    )
    compacted_messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "assistant", "content": f"Resumen de la conversación previa:\n{summary_text}"},
        {"role": "user", "content": QUESTION_TEMPLATE},
    ]
    compacted_result = measured(
        "resumen_compactado",
        compacted_messages,
        "Se genera un resumen desde el historial completo y se pregunta usando solo ese resumen.",
    )

    cache_metric_available = any(
        row["prompt_eval_cached_count"] is not None for row in cases
    )
    metadata = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "purpose": "Observar crecimiento del prompt, efecto de posición, compactación y métricas de caché expuestas por Ollama.",
        "model": args.model,
        "ollama_version": version,
        "request_options": {
            "temperature": 0,
            "seed": 42,
            "num_ctx": args.context,
            "num_predict": args.num_predict,
            "think": False,
            "keep_alive": "5m",
        },
        "marker": marker,
        "question": QUESTION_TEMPLATE,
        "turns": len(turns),
        "warmup": warmup,
        "cache_metric_returned_by_api": cache_metric_available,
        "summary_output_limit": SUMMARY_NUM_PREDICT,
        "summary_may_be_truncated": summary_may_be_truncated,
        "summary_contains_marker": marker in summary_text,
        "interpretation_limit": "RSS y RAM disponible son métricas del proceso/sistema, no una medición aislada de la caché KV. Si prompt_eval_cached_count falta, la API instalada no confirma directamente reutilización de prefijo; latencias por sí solas no la demuestran.",
    }
    output = {
        "metadata": metadata,
        "conversation_template": fixture,
        "summary_generation": summary_result,
        "summary_text": summary_text,
        "runs": cases,
        "ollama_process_after_run": ollama_ps(base_url),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Ollama {version} · {args.model} · num_ctx={args.context} · marcador={marker}")
    print("Caso                         prompt  caché  acierto  pared_s  prefill_s")
    for row in cases:
        prompt_count = row["prompt_eval_count"] if row["prompt_eval_count"] is not None else "n/d"
        cache_count = row["prompt_eval_cached_count"] if row["prompt_eval_cached_count"] is not None else "n/d"
        hit = "sí" if row["expected_value_found"] else "no"
        print(
            f"{row['id']:<28} {str(prompt_count):>6} {str(cache_count):>6} {hit:>7} "
            f"{row['wall_seconds']:>8.3f} {row['prompt_eval_duration_seconds']:>9.3f}"
        )
    print(f"Resumen generado ({len(summary_text)} caracteres); código presente: {marker in summary_text}")
    print(f"JSON: {args.output}")
    if not cache_metric_available:
        print("La API de esta instalación no devolvió prompt_eval_cached_count; no se atribuye la latencia a caché.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
