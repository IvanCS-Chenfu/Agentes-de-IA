#!/usr/bin/env python3
"""Compara controles de generación y validación de JSON en Ollama."""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


HERE = Path(__file__).resolve().parent
DATA_PATH = HERE / "5_datos_extraccion.json"
DEFAULT_OUTPUT = HERE / "5_resultados_generacion_json.json"
MODEL = "qwen3.5:9b"
PROMPT_TEMPLATE = """Extrae los datos del texto siguiente y devuélvelos como un único objeto JSON, sin Markdown ni explicaciones.

Campos obligatorios:
- pedido_id (cadena)
- cliente (cadena)
- producto (cadena)
- unidades (entero)
- precio_unitario_eur (número)
- transporte_eur (número)
- total_eur (número)

No inventes campos ni valores. Usa los datos explícitos del texto.
No incluyas propiedades distintas de las siete indicadas.

Texto:
{source}
"""
SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "pedido_id": {"type": "string"},
        "cliente": {"type": "string"},
        "producto": {"type": "string"},
        "unidades": {"type": "integer"},
        "precio_unitario_eur": {"type": "number", "minimum": 0},
        "transporte_eur": {"type": "number", "minimum": 0},
        "total_eur": {"type": "number", "minimum": 0},
    },
    "required": [
        "pedido_id",
        "cliente",
        "producto",
        "unidades",
        "precio_unitario_eur",
        "transporte_eur",
        "total_eur",
    ],
    "additionalProperties": False,
}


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


def seconds(value: Any) -> float | None:
    if not isinstance(value, (int, float)):
        return None
    return round(value / 1_000_000_000, 6)


def validate(value: Any, expected: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {
            "structure_valid": False,
            "structure_errors": ["La raíz JSON no es un objeto."],
            "semantic_valid": False,
            "semantic_errors": ["No hay objeto que comparar con los datos esperados."],
        }

    required = set(expected)
    actual = set(value)
    errors: list[str] = []
    for key in sorted(required - actual):
        errors.append(f"Falta el campo {key!r}.")
    for key in sorted(actual - required):
        errors.append(f"Campo no permitido: {key!r}.")

    for key in ("pedido_id", "cliente", "producto"):
        if key in value and not isinstance(value[key], str):
            errors.append(f"{key!r} debe ser una cadena.")
    if "unidades" in value and (not isinstance(value["unidades"], int) or isinstance(value["unidades"], bool)):
        errors.append("'unidades' debe ser un entero.")
    for key in ("precio_unitario_eur", "transporte_eur", "total_eur"):
        if key in value and (not isinstance(value[key], (int, float)) or isinstance(value[key], bool)):
            errors.append(f"{key!r} debe ser un número.")
        elif key in value and value[key] < 0:
            errors.append(f"{key!r} no puede ser negativo.")

    semantic_errors: list[str] = []
    for key, expected_value in expected.items():
        if key not in value:
            continue
        actual_value = value[key]
        if isinstance(expected_value, float) and isinstance(actual_value, (int, float)):
            if abs(float(actual_value) - expected_value) > 0.001:
                semantic_errors.append(f"{key}: se esperaba {expected_value}, se recibió {actual_value}.")
        elif actual_value != expected_value:
            semantic_errors.append(f"{key}: se esperaba {expected_value!r}, se recibió {actual_value!r}.")

    if all(key in value and isinstance(value[key], (int, float)) for key in ("unidades", "precio_unitario_eur", "transporte_eur", "total_eur")):
        calculated = value["unidades"] * value["precio_unitario_eur"] + value["transporte_eur"]
        if abs(calculated - value["total_eur"]) > 0.001:
            semantic_errors.append(
                f"La suma no cuadra: unidades × precio + transporte = {calculated}, no {value['total_eur']}."
            )

    return {
        "structure_valid": not errors,
        "structure_errors": errors,
        "semantic_valid": not errors and not semantic_errors,
        "semantic_errors": semantic_errors,
    }


def make_request(
    base_url: str,
    model: str,
    prompt: str,
    mode: str,
    temperature: float,
    seed: int,
    context: int,
    max_tokens: int,
    timeout: float,
    expected: dict[str, Any],
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "think": False,
        "stream": False,
        "keep_alive": "5m",
        "options": {
            "temperature": temperature,
            "top_p": 0.9,
            "top_k": 40,
            "seed": seed,
            "num_ctx": context,
            "num_predict": max_tokens,
        },
    }
    if mode == "json":
        payload["format"] = "json"
    elif mode == "schema":
        payload["format"] = SCHEMA

    started = time.perf_counter()
    response = post_json(f"{base_url.rstrip('/')}/api/chat", payload, timeout)
    wall_seconds = time.perf_counter() - started
    content = response.get("message", {}).get("content", "")
    try:
        parsed = json.loads(content)
        parse_error = None
    except json.JSONDecodeError as exc:
        parsed = None
        parse_error = f"{exc.msg} (línea {exc.lineno}, columna {exc.colno})"

    validation = validate(parsed, expected)
    return {
        "mode": mode,
        "temperature": temperature,
        "seed": seed,
        "content": content,
        "json_parseable": parse_error is None,
        "json_parse_error": parse_error,
        "parsed": parsed,
        **validation,
        "wall_seconds": round(wall_seconds, 6),
        "server_total_seconds": seconds(response.get("total_duration")),
        "load_seconds": seconds(response.get("load_duration")),
        "prompt_eval_seconds": seconds(response.get("prompt_eval_duration")),
        "prompt_eval_cached_tokens": response.get("prompt_eval_cached_count"),
        "generation_seconds": seconds(response.get("eval_duration")),
        "prompt_tokens": response.get("prompt_eval_count"),
        "generated_tokens": response.get("eval_count"),
        "done_reason": response.get("done_reason"),
    }


def summarize(runs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for run in runs:
        key = f"{run['mode']}_temp_{run['temperature']}"
        groups.setdefault(key, []).append(run)

    summaries = []
    for condition, items in groups.items():
        count = len(items)
        summaries.append(
            {
                "condition": condition,
                "runs": count,
                "json_valid": sum(item["json_parseable"] for item in items),
                "structure_valid": sum(item["structure_valid"] for item in items),
                "semantically_correct": sum(item["semantic_valid"] for item in items),
                "mean_wall_seconds": round(statistics.mean(item["wall_seconds"] for item in items), 6),
                "mean_generation_seconds": round(statistics.mean(item["generation_seconds"] for item in items if item["generation_seconds"] is not None), 6),
                "mean_prompt_eval_seconds": round(statistics.mean(item["prompt_eval_seconds"] for item in items if item["prompt_eval_seconds"] is not None), 6),
            }
        )
    return summaries


def validator_control(expected: dict[str, Any]) -> dict[str, Any]:
    """Demuestra que un JSON bien formado puede fallar la comprobación semántica."""
    wrong_but_well_formed = dict(expected)
    wrong_but_well_formed["total_eur"] = round(float(expected["total_eur"]) + 1.0, 2)
    serialized = json.dumps(wrong_but_well_formed, ensure_ascii=False)
    parsed = json.loads(serialized)
    return {
        "purpose": "Control didáctico creado por el programa; no es una respuesta del modelo.",
        "serialized_json": serialized,
        "json_parseable": True,
        **validate(parsed, expected),
    }


def save(path: Path, result: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Mide variación de generación y validez de JSON con Ollama.")
    parser.add_argument("--base-url", default="http://127.0.0.1:11434", help="URL base del servidor Ollama.")
    parser.add_argument("--model", default=MODEL, help="Etiqueta de modelo instalada en Ollama.")
    parser.add_argument("--context", type=int, default=4096, help="Ventana de contexto solicitada.")
    parser.add_argument("--max-tokens", type=int, default=160, help="Límite de tokens generados por petición.")
    parser.add_argument("--repeats", type=int, default=3, help="Repeticiones por condición (mínimo 2).")
    parser.add_argument("--timeout", type=float, default=300.0, help="Tiempo máximo por petición en segundos.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Ruta del JSON de resultados.")
    args = parser.parse_args()
    if args.repeats < 2:
        parser.error("--repeats debe ser al menos 2 para observar variación.")

    dataset = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    expected = dataset["expected"]
    prompt = PROMPT_TEMPLATE.format(source=dataset["source"])
    base_url = args.base_url.rstrip("/")
    version = get_json(f"{base_url}/api/version", args.timeout)
    tags = get_json(f"{base_url}/api/tags", args.timeout)
    known_models = {item.get("name") for item in tags.get("models", [])}
    if args.model not in known_models:
        raise SystemExit(f"No se encuentra {args.model!r}. Modelos disponibles: {sorted(known_models)}")

    # Calienta el modelo antes de recoger las condiciones medidas.
    warmup = make_request(base_url, args.model, "Responde únicamente: LISTO", "prompt", 0.0, 42, args.context, 8, args.timeout, expected)
    conditions = [
        ("prompt", 0.0),
        ("json", 0.0),
        ("schema", 0.0),
        ("schema", 0.8),
    ]
    result: dict[str, Any] = {
        "metadata": {
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "ollama_version": version.get("version"),
            "model": args.model,
            "model_details": next(item.get("details", {}) for item in tags["models"] if item.get("name") == args.model),
            "platform": platform.platform(),
            "context": args.context,
            "max_tokens": args.max_tokens,
            "repeats_per_condition": args.repeats,
            "fixed_options": {"top_p": 0.9, "top_k": 40, "num_ctx": args.context, "num_predict": args.max_tokens, "think": False},
            "conditions": [
                {"mode": mode, "temperature": temperature}
                for mode, temperature in conditions
            ],
            "warmup_wall_seconds_excluded": warmup["wall_seconds"],
            "dataset": DATA_PATH.name,
            "prompt": prompt,
            "schema": SCHEMA,
            "codex_comparison": "No se incluye: Codex CLI no expone en esta prueba controles de muestreo directamente comparables con temperature/top_p/top_k de Ollama.",
        },
        "expected": expected,
        "validator_control": validator_control(expected),
        "runs": [],
        "summary": [],
    }
    save(args.output, result)
    total = len(conditions) * args.repeats
    for repeat in range(args.repeats):
        for mode, temperature in conditions:
            seed = 42 + repeat
            print(f"[{len(result['runs']) + 1}/{total}] modo={mode}, temperature={temperature}, semilla={seed}", flush=True)
            run = make_request(
                base_url,
                args.model,
                prompt,
                mode,
                temperature,
                seed,
                args.context,
                args.max_tokens,
                args.timeout,
                expected,
            )
            result["runs"].append(run)
            result["summary"] = summarize(result["runs"])
            save(args.output, result)
            print(
                f"  JSON={run['json_parseable']} estructura={run['structure_valid']} "
                f"contenido={run['semantic_valid']} tiempo={run['wall_seconds']:.2f}s",
                flush=True,
            )

    print(f"Resultados guardados en {args.output}")
    for item in result["summary"]:
        print(
            f"{item['condition']}: JSON {item['json_valid']}/{item['runs']}, "
            f"estructura {item['structure_valid']}/{item['runs']}, "
            f"semántica {item['semantically_correct']}/{item['runs']}, "
            f"media {item['mean_wall_seconds']:.2f}s"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
