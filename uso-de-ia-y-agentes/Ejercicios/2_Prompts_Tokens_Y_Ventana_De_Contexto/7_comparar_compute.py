#!/usr/bin/env python3
"""Compara una respuesta con tres muestras y votación por mayoría."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import statistics
import subprocess
import tempfile
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
DATA_PATH = HERE / "7_problemas_raciocinio.json"
DEFAULT_OUTPUT = HERE / "7_resultados_compute.json"
DEFAULT_OLLAMA_MODEL = "qwen3.5:9b"
DEFAULT_CODEX_MODEL = "gpt-6-luna"
NUM_SAMPLES = 3
SEED_START = 42


def get_json(url: str, timeout: float) -> dict[str, Any]:
    request = Request(url, method="GET")
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Ollama respondió HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"No se pudo consultar Ollama en {url}: {exc}") from exc


def post_json(url: str, payload: dict[str, Any], timeout: float) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = Request(url, data=body, headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Ollama respondió HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"No se pudo completar la petición a Ollama: {exc}") from exc


def seconds(value: Any) -> float | None:
    if not isinstance(value, (int, float)):
        return None
    return round(value / 1_000_000_000, 6)


def save(path: Path, result: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def answer_integer(text: str) -> int | None:
    """Acepta solo una respuesta que consista en un entero, sin explicación."""
    match = re.fullmatch(r"\s*(-?\d+)\s*", text)
    return int(match.group(1)) if match else None


def warmup_ollama(base_url: str, model: str, context: int, timeout: float) -> dict[str, Any]:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "Responde únicamente con el número 1."}],
        "stream": False,
        "keep_alive": "5m",
        "think": False,
        "options": {
            "temperature": 0,
            "seed": SEED_START,
            "num_ctx": context,
            "num_predict": 2,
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
    seed: int,
    context: int,
    max_tokens: int,
    temperature: float,
    timeout: float,
) -> dict[str, Any]:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "keep_alive": "5m",
        "think": False,
        "options": {
            "temperature": temperature,
            "top_p": 0.9,
            "top_k": 40,
            "seed": seed,
            "num_ctx": context,
            "num_predict": max_tokens,
        },
    }
    started = time.perf_counter()
    response = post_json(f"{base_url.rstrip('/')}/api/chat", payload, timeout)
    return {
        "model": response.get("model", model),
        "response": response.get("message", {}).get("content", "").strip(),
        "wall_seconds": round(time.perf_counter() - started, 6),
        "server_total_seconds": seconds(response.get("total_duration")),
        "load_seconds": seconds(response.get("load_duration")),
        "prompt_eval_seconds": seconds(response.get("prompt_eval_duration")),
        "prompt_eval_tokens": response.get("prompt_eval_count"),
        "prompt_eval_cached_tokens": response.get("prompt_eval_cached_count"),
        "generation_seconds": seconds(response.get("eval_duration")),
        "generated_tokens": response.get("eval_count"),
        "seed": seed,
        "temperature": temperature,
    }


def parse_codex_events(stdout: str) -> tuple[str, dict[str, Any] | None]:
    events: list[dict[str, Any]] = []
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            events.append(event)

    messages = [
        str(event.get("item", {}).get("text", ""))
        for event in events
        if event.get("type") == "item.completed"
        and event.get("item", {}).get("type") == "agent_message"
    ]
    turns = [event for event in events if event.get("type") == "turn.completed"]
    usage = turns[-1].get("usage") if turns else None
    return (messages[-1].strip() if messages else ""), (usage if isinstance(usage, dict) else None)


def run_codex(
    codex_path: str,
    model: str,
    prompt: str,
    timeout: float,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="compute-2-7-") as temp_dir:
        command = [
            codex_path,
            "exec",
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
                cwd=temp_dir,
                timeout=timeout,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise RuntimeError(f"No se pudo completar Codex CLI: {exc}") from exc
        wall_seconds = time.perf_counter() - started

    if completed.returncode != 0:
        detail = completed.stderr.strip()[-1800:] or completed.stdout.strip()[-1800:]
        raise RuntimeError(f"Codex CLI terminó con código {completed.returncode}: {detail}")
    response, usage = parse_codex_events(completed.stdout)
    if not response:
        raise RuntimeError("Codex CLI no devolvió un mensaje final del agente.")
    return {
        "model": model,
        "response": response,
        "wall_seconds": round(wall_seconds, 6),
        "input_tokens_turn_total": usage.get("input_tokens") if usage else None,
        "cached_input_tokens": usage.get("cached_input_tokens") if usage else None,
        "output_tokens": usage.get("output_tokens") if usage else None,
        "reasoning_output_tokens": usage.get("reasoning_output_tokens") if usage else None,
    }


def majority_answer(candidates: list[dict[str, Any]]) -> tuple[int | None, dict[str, int]]:
    votes = [item["parsed_answer"] for item in candidates if item.get("parsed_answer") is not None]
    counts = Counter(votes)
    vote_counts = {str(answer): count for answer, count in sorted(counts.items())}
    if not counts:
        return None, vote_counts
    answer, count = counts.most_common(1)[0]
    if count <= len(candidates) / 2:
        return None, vote_counts
    return answer, vote_counts


def candidate_totals(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    successful = [item for item in candidates if item.get("status") == "ok"]
    return {
        "successful_calls": len(successful),
        "wall_seconds": round(sum(item.get("wall_seconds", 0) or 0 for item in successful), 6),
        "prompt_tokens": sum(item.get("prompt_eval_tokens", 0) or 0 for item in successful),
        "prompt_cached_tokens": sum(item.get("prompt_eval_cached_tokens", 0) or 0 for item in successful),
        "generated_tokens": sum(item.get("generated_tokens", 0) or 0 for item in successful),
        "codex_input_tokens": sum(item.get("input_tokens_turn_total", 0) or 0 for item in successful),
        "codex_cached_input_tokens": sum(item.get("cached_input_tokens", 0) or 0 for item in successful),
        "codex_output_tokens": sum(item.get("output_tokens", 0) or 0 for item in successful),
    }


def median_or_none(values: list[Any]) -> float | None:
    numbers = [value for value in values if isinstance(value, (int, float))]
    return round(statistics.median(numbers), 6) if numbers else None


def summarize_system(system: dict[str, Any], samples: int) -> dict[str, Any]:
    task_records = system["tasks"]
    task_count = len(task_records)
    one_answers = [item["single_generation"]["correct"] for item in task_records]
    multi_answers = [item["majority_vote"]["correct"] for item in task_records]
    pass_at_three = [
        any(
            candidate.get("parsed_answer") == item["expected_answer_for_scoring_only"]
            for candidate in item["candidates"][:samples]
            if candidate.get("status") == "ok"
        )
        for item in task_records
    ]
    first_candidates = [item["candidates"][:1] for item in task_records]
    all_candidates = [item["candidates"][:samples] for item in task_records]
    flat_first = [candidate for group in first_candidates for candidate in group]
    flat_all = [candidate for group in all_candidates for candidate in group]
    one_metrics = candidate_totals(flat_first)
    multi_metrics = candidate_totals(flat_all)
    one_task_times = [item["single_generation"]["wall_seconds"] for item in task_records]
    multi_task_times = [item["majority_vote"]["wall_seconds"] for item in task_records]
    return {
        "task_count": task_count,
        "single_generation": {
            "correct": sum(bool(item) for item in one_answers),
            "accuracy": round(sum(bool(item) for item in one_answers) / task_count, 4),
            "calls": one_metrics["successful_calls"],
            "sum_wall_seconds": one_metrics["wall_seconds"],
            "median_wall_seconds_per_task": median_or_none(one_task_times),
            "metrics": one_metrics,
        },
        "three_samples_majority": {
            "correct": sum(bool(item) for item in multi_answers),
            "accuracy": round(sum(bool(item) for item in multi_answers) / task_count, 4),
            "no_majority": sum(item["majority_vote"]["answer"] is None for item in task_records),
            "calls": multi_metrics["successful_calls"],
            "sum_wall_seconds_sequential": multi_metrics["wall_seconds"],
            "median_wall_seconds_per_task_sequential": median_or_none(multi_task_times),
            "metrics": multi_metrics,
        },
        "candidate_accuracy": {
            "correct": sum(
                candidate.get("parsed_answer") == item["expected_answer_for_scoring_only"]
                for item in task_records
                for candidate in item["candidates"]
                if candidate.get("status") == "ok"
            ),
            "total_successful_candidates": sum(
                candidate.get("status") == "ok"
                for item in task_records
                for candidate in item["candidates"]
            ),
        },
        "pass_at_three_diagnostic": {
            "tasks_with_at_least_one_correct_candidate": sum(pass_at_three),
            "rate": round(sum(pass_at_three) / task_count, 4),
            "note": "Diagnóstico con la clave después de generar; no selecciona la respuesta y no equivale a la exactitud de la mayoría.",
        },
    }


def run(args: argparse.Namespace) -> dict[str, Any]:
    codex_path = shutil.which("codex")
    if not args.without_codex and not codex_path:
        raise RuntimeError("No se encontró Codex CLI en PATH; instala e inicia sesión o usa --without-codex.")

    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    base_url = args.ollama_url.rstrip("/")
    version = get_json(f"{base_url}/api/version", args.timeout)
    tags = get_json(f"{base_url}/api/tags", args.timeout)
    model = next(
        (item for item in tags.get("models", []) if item.get("name") == args.ollama_model),
        None,
    )
    if model is None:
        raise RuntimeError(f"No se encuentra {args.ollama_model!r} en Ollama.")

    warmup = warmup_ollama(base_url, args.ollama_model, args.context, args.timeout)
    codex_version = None
    if codex_path:
        version_result = subprocess.run(
            [codex_path, "--version"], capture_output=True, text=True, timeout=10, check=False
        )
        codex_version = version_result.stdout.strip()

    result: dict[str, Any] = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "task": "Compara una respuesta individual con la selección por mayoría de tres muestras independientes.",
        "dataset": DATA_PATH.name,
        "prompt_template": data["prompt_template"],
        "selection_rule": data["selection_rule"],
        "n_samples": NUM_SAMPLES,
        "metadata": {
            "task_count": len(data["tasks"]),
            "ollama_version": version.get("version"),
            "ollama_model": args.ollama_model,
            "ollama_capabilities": model.get("capabilities", []),
            "ollama_parameters": {
                "temperature": args.temperature,
                "top_p": 0.9,
                "top_k": 40,
                "seed_start": SEED_START,
                "seed_policy": "42, 43 y 44 por problema; el candidato 42 es también la condición N=1.",
                "num_ctx": args.context,
                "num_predict": args.max_tokens,
                "think": False,
            },
            "ollama_warmup_excluded": warmup,
            "ollama_cache_note": "Se registran los tokens de prompt leídos de caché porque las tres llamadas de cada problema pueden compartir prefijo; no se interpreta el tiempo como si la caché estuviera desactivada.",
            "codex_cli_version": codex_version,
            "codex_model": args.codex_model if codex_path else None,
            "codex_reasoning_effort": "none",
            "codex_controls_limit": "Esta ruta Codex CLI no permite emparejar temperature ni seed con los controles de Ollama; se comparan N=1 y N=3 dentro de Codex y se presentan sus métricas aparte.",
            "codex_usage_note": "Los tokens informados por Codex pertenecen al turno completo e incluyen su arnés e instrucciones; no son equivalentes a los campos de tokens de Ollama.",
            "latency_note": "Las comparaciones N=1/N=3 se interpretan dentro de cada sistema. No se comparan latencias absolutas entre Qwen local y Codex remoto.",
            "scoring_note": "La clave numérica se usa solo después de seleccionar la respuesta; el generador y el selector no reciben la respuesta esperada.",
            "financial_cost": "No se calcula un coste monetario; el uso de Codex puede consumir la cuota o facturación aplicable.",
        },
        "systems": {},
    }
    output = args.output
    if args.resume and output.is_file():
        previous = json.loads(output.read_text(encoding="utf-8"))
        if previous.get("dataset") != DATA_PATH.name or previous.get("n_samples") != NUM_SAMPLES:
            raise RuntimeError("El JSON existente no corresponde a este conjunto o número de muestras.")
        saved_parameters = previous.get("metadata", {}).get("ollama_parameters", {})
        expected_parameters = {
            "temperature": args.temperature,
            "num_ctx": args.context,
            "num_predict": args.max_tokens,
        }
        if any(saved_parameters.get(key) != value for key, value in expected_parameters.items()):
            raise RuntimeError("La configuración actual difiere de la guardada; reanuda con los mismos parámetros.")
        result = previous
    elif args.resume:
        raise RuntimeError("--resume necesita un archivo de resultados parcial en --output.")
    save(output, result)

    providers = (
        ([] if args.without_codex else ["codex"])
        if "ollama" in result["systems"]
        else ["ollama"]
    )
    if "ollama" not in result["systems"] and not args.without_codex:
        providers.append("codex")
    for provider in providers:
        if provider in result["systems"]:
            existing_system = result["systems"][provider]
            complete = (
                len(existing_system.get("tasks", [])) == len(data["tasks"])
                and all(len(task.get("candidates", [])) == NUM_SAMPLES for task in existing_system["tasks"])
            )
            if not complete:
                raise RuntimeError(
                    f"El sistema {provider} tiene resultados parciales por tarea; no se reanudó para evitar duplicados."
                )
            existing_system["summary"] = summarize_system(existing_system, NUM_SAMPLES)
            save(output, result)
            continue

        system = {
            "model": args.ollama_model if provider == "ollama" else args.codex_model,
            "method": "POST /api/chat" if provider == "ollama" else "codex exec --json -",
            "tasks": [],
        }
        result["systems"][provider] = system
        save(output, result)

        for task in data["tasks"]:
            prompt = data["prompt_template"].format(question=task["question"])
            candidates: list[dict[str, Any]] = []
            record: dict[str, Any] = {
                "task_id": task["id"],
                "question": task["question"],
                "prompt": prompt,
                "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                "expected_answer_for_scoring_only": task["expected_answer"],
                "verification": task["verification"],
                "candidates": candidates,
            }
            system["tasks"].append(record)
            for sample_index in range(NUM_SAMPLES):
                try:
                    raw = (
                        run_ollama(
                            base_url,
                            args.ollama_model,
                            prompt,
                            SEED_START + sample_index,
                            args.context,
                            args.max_tokens,
                            args.temperature,
                            args.timeout,
                        )
                        if provider == "ollama"
                        else run_codex(codex_path or "codex", args.codex_model, prompt, args.timeout)
                    )
                    parsed = answer_integer(raw.get("response", ""))
                    candidates.append(
                        {
                            "sample_index": sample_index + 1,
                            "status": "ok",
                            **raw,
                            "parsed_answer": parsed,
                            "matches_expected": parsed == task["expected_answer"],
                        }
                    )
                except RuntimeError as exc:
                    candidates.append(
                        {
                            "sample_index": sample_index + 1,
                            "status": "error",
                            "error": str(exc),
                            "response": "",
                            "parsed_answer": None,
                            "matches_expected": False,
                        }
                    )
                save(output, result)

            first = candidates[0]
            first_answer = first.get("parsed_answer") if first.get("status") == "ok" else None
            majority, votes = majority_answer(candidates)
            first_time = first.get("wall_seconds") if first.get("status") == "ok" else None
            total_time = round(
                sum(item.get("wall_seconds", 0) or 0 for item in candidates if item.get("status") == "ok"),
                6,
            )
            record["single_generation"] = {
                "candidate_index": 1,
                "answer": first_answer,
                "correct": first_answer == task["expected_answer"],
                "wall_seconds": first_time,
            }
            record["majority_vote"] = {
                "answer": majority,
                "correct": majority == task["expected_answer"],
                "vote_counts": votes,
                "wall_seconds": total_time,
                "selection_status": "strict_majority" if majority is not None else "no_majority",
            }
            save(output, result)

        system["summary"] = summarize_system(system, NUM_SAMPLES)
        save(output, result)

    # Reconstruye resúmenes para todos los sistemas guardados. Esto permite
    # cerrar un archivo parcial si una ejecución anterior guardó las respuestas
    # pero falló al calcular el resumen o al imprimir el informe final.
    for existing_system in result["systems"].values():
        complete = (
            len(existing_system.get("tasks", [])) == len(data["tasks"])
            and all(len(task.get("candidates", [])) == NUM_SAMPLES for task in existing_system["tasks"])
        )
        if not complete:
            raise RuntimeError("Hay un sistema con tareas incompletas; no se puede cerrar el informe.")
        existing_system["summary"] = summarize_system(existing_system, NUM_SAMPLES)

    result["status"] = "complete"
    result["interpretation_limit"] = "Una pasada sobre ocho problemas sintéticos; ilustra el compromiso entre exactitud, llamadas, tokens y latencia, no mide capacidad general ni garantiza que más muestras ayuden."
    save(output, result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434", help="URL base de Ollama.")
    parser.add_argument("--ollama-model", default=DEFAULT_OLLAMA_MODEL, help="Modelo local en Ollama.")
    parser.add_argument("--codex-model", default=DEFAULT_CODEX_MODEL, help="Modelo de Codex CLI.")
    parser.add_argument("--context", type=int, default=4096, help="Contexto local solicitado a Ollama.")
    parser.add_argument("--max-tokens", type=int, default=24, help="Máximo de tokens de salida local por muestra.")
    parser.add_argument("--temperature", type=float, default=0.7, help="Temperatura fija de las muestras de Ollama.")
    parser.add_argument("--timeout", type=float, default=180.0, help="Timeout por llamada en segundos.")
    parser.add_argument("--without-codex", action="store_true", help="Ejecuta solo Qwen/Ollama.")
    parser.add_argument("--resume", action="store_true", help="Continúa con el sistema pendiente si el guardado ya contiene completo el otro sistema.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Ruta del JSON de resultados.")
    args = parser.parse_args()
    try:
        result = run(args)
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Error: {exc}\n")

    print(f"Resultados guardados en {args.output}")
    for name, system in result["systems"].items():
        summary = system["summary"]
        one = summary["single_generation"]
        majority = summary["three_samples_majority"]
        print(
            f"{name}: N=1 {one['correct']}/{summary['task_count']} aciertos, "
            f"{one['sum_wall_seconds']:.2f} s; N=3 mayoría "
            f"{majority['correct']}/{summary['task_count']}, "
            f"{majority['sum_wall_seconds_sequential']:.2f} s"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
