#!/usr/bin/env python3
"""Compara un modelo local único con una cascada pequeño→grande vía API Ollama.

La puerta de calidad consulta la respuesta esperada del conjunto sintético. Es un
verificador-oráculo útil para mostrar una cascada controlada, no una política
generalizable a tareas abiertas.
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
DEFAULT_TASKS = HERE / "3_tareas_routing.json"
DEFAULT_OUTPUT = HERE / "3_resultados_routing.json"
DEFAULT_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_SMALL_MODEL = "qwen3.5:0.8b"
DEFAULT_LARGE_MODEL = "qwen3.5:9b"
ANSWER_SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "integer"}},
    "required": ["answer"],
    "additionalProperties": False,
}
SYSTEM_MESSAGE = (
    "Resuelve el problema. Devuelve únicamente un objeto JSON que cumpla el "
    'esquema solicitado, por ejemplo {"answer": 42}. No añadas explicación.'
)


class RouterError(Exception):
    """Error controlado de configuración o de comunicación con Ollama."""


def load_tasks(path: Path) -> list[dict[str, Any]]:
    """Lee y valida el conjunto antes de contactar con el runtime."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RouterError(f"No se puede leer el conjunto de tareas: {error}") from error

    if document.get("schema_version") != 1 or not isinstance(document.get("tasks"), list):
        raise RouterError("El conjunto debe declarar schema_version=1 y una lista tasks.")
    tasks = document["tasks"]
    if not tasks:
        raise RouterError("El conjunto de tareas está vacío.")

    ids: set[str] = set()
    for task in tasks:
        if not isinstance(task, dict):
            raise RouterError("Cada tarea debe ser un objeto JSON.")
        task_id = task.get("id")
        prompt = task.get("prompt")
        expected = task.get("expected_answer")
        if not isinstance(task_id, str) or not task_id or task_id in ids:
            raise RouterError("Cada id debe ser una cadena única no vacía.")
        if not isinstance(prompt, str) or not prompt.strip():
            raise RouterError(f"La tarea {task_id} no tiene un prompt válido.")
        if isinstance(expected, bool) or not isinstance(expected, int):
            raise RouterError(f"La tarea {task_id} debe tener una respuesta entera esperada.")
        if not isinstance(task.get("class"), str) or not task["class"]:
            raise RouterError(f"La tarea {task_id} debe indicar su clase.")
        ids.add(task_id)
    return tasks


def parse_answer(content: str) -> tuple[int | None, str | None]:
    """Acepta solo JSON con una respuesta entera; no extrae números por heurística."""
    try:
        value = json.loads(content)
    except json.JSONDecodeError:
        return None, "salida_no_json"
    if not isinstance(value, dict) or set(value) != {"answer"}:
        return None, "esquema_incorrecto"
    answer = value["answer"]
    if isinstance(answer, bool) or not isinstance(answer, int):
        return None, "respuesta_no_entera"
    return answer, None


def assert_loopback_url(base_url: str) -> str:
    """Limita el ejercicio a un runtime local; no transmite prompts a un host remoto."""
    parsed = urllib.parse.urlparse(base_url)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise RouterError("Por privacidad, --base-url debe apuntar a Ollama en loopback HTTP.")
    return base_url.rstrip("/")


class OllamaClient:
    def __init__(self, base_url: str, timeout: float = 180.0) -> None:
        self.base_url = assert_loopback_url(base_url)
        self.timeout = timeout

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            raise RouterError(f"Falló la petición local a Ollama: {error}") from error
        if not isinstance(result, dict):
            raise RouterError("Ollama devolvió una respuesta JSON inesperada.")
        return result

    def generate(self, model: str, prompt: str) -> dict[str, Any]:
        started = time.monotonic()
        response = self._post(
            "/api/chat",
            {
                "model": model,
                "messages": [
                    {"role": "system", "content": SYSTEM_MESSAGE},
                    {"role": "user", "content": prompt},
                ],
                "format": ANSWER_SCHEMA,
                "stream": False,
                "think": False,
                "keep_alive": "5m",
                "options": {"temperature": 0, "num_ctx": 2048, "num_predict": 96},
            },
        )
        wall_ms = round((time.monotonic() - started) * 1000, 3)
        message = response.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str):
            raise RouterError("Ollama no devolvió message.content como texto.")
        answer, parse_error = parse_answer(content)
        return {
            "model": response.get("model", model),
            "content": content,
            "answer": answer,
            "parse_error": parse_error,
            "wall_ms": wall_ms,
            "total_duration_ns": response.get("total_duration"),
            "load_duration_ns": response.get("load_duration"),
            "prompt_eval_count": response.get("prompt_eval_count"),
            "eval_count": response.get("eval_count"),
        }

    def get_json(self, path: str) -> dict[str, Any]:
        request = urllib.request.Request(f"{self.base_url}{path}", method="GET")
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                value = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            raise RouterError(f"No se pudo consultar {path} en Ollama: {error}") from error
        if not isinstance(value, dict):
            raise RouterError(f"Ollama devolvió una respuesta inesperada en {path}.")
        return value


def oracle_accepts(prediction: dict[str, Any], expected: int) -> bool:
    """Puerta del ensayo: esquema válido y coincidencia con la clave sintética."""
    return prediction.get("answer") == expected and prediction.get("parse_error") is None


def invoke(client: Any, model: str, prompt: str, expected: int) -> dict[str, Any]:
    try:
        result = client.generate(model, prompt)
    except RouterError as error:
        return {"model": model, "error": str(error), "answer": None, "correct": False}
    return {
        **result,
        "correct": oracle_accepts(result, expected),
    }


def run_experiment(
    client: Any,
    tasks: list[dict[str, Any]],
    small_model: str,
    large_model: str,
) -> dict[str, Any]:
    # Mide cada condición como una fase separada: evita que la llamada de
    # referencia al modelo grande caliente el modelo justo antes del fallback.
    small_only = {
        task["id"]: invoke(client, small_model, task["prompt"], task["expected_answer"])
        for task in tasks
    }
    large_only = {
        task["id"]: invoke(client, large_model, task["prompt"], task["expected_answer"])
        for task in tasks
    }

    rows: list[dict[str, Any]] = []
    for task in tasks:
        small_first = invoke(client, small_model, task["prompt"], task["expected_answer"])

        if small_first["correct"]:
            cascade = {
                "path": [small_model],
                "escalated": False,
                "reason": "verificador_oraculo_acepta_respuesta",
                "first": small_first,
                "final": small_first,
                "wall_ms": small_first.get("wall_ms", 0),
            }
        else:
            large_fallback = invoke(client, large_model, task["prompt"], task["expected_answer"])
            cascade = {
                "path": [small_model, large_model],
                "escalated": True,
                "reason": small_first.get("parse_error") or "respuesta_no_coincide_con_clave_sintetica",
                "first": small_first,
                "final": large_fallback,
                "fallback": large_fallback,
                "wall_ms": small_first.get("wall_ms", 0) + large_fallback.get("wall_ms", 0),
            }

        rows.append(
            {
                "id": task["id"],
                "class": task["class"],
                "expected_answer": task["expected_answer"],
                "small_only": small_only[task["id"]],
                "large_only": large_only[task["id"]],
                "cascade": cascade,
            }
        )

    return {
        "tasks": rows,
        "summary": summarize(rows),
    }


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    count = len(rows)

    def accuracy(key: str) -> int:
        return sum(bool(row[key].get("correct")) for row in rows)

    escalations = [row for row in rows if row["cascade"]["escalated"]]
    cascade_correct = sum(bool(row["cascade"]["final"].get("correct")) for row in rows)
    fallback_success = sum(bool(row["cascade"].get("fallback", {}).get("correct")) for row in escalations)
    by_class: dict[str, dict[str, Any]] = {}
    for row in rows:
        group = by_class.setdefault(
            row["class"],
            {
                "task_count": 0,
                "small_only_correct": 0,
                "large_only_correct": 0,
                "cascade_final_correct": 0,
                "cascade_escalations": 0,
            },
        )
        group["task_count"] += 1
        group["small_only_correct"] += int(bool(row["small_only"].get("correct")))
        group["large_only_correct"] += int(bool(row["large_only"].get("correct")))
        group["cascade_final_correct"] += int(bool(row["cascade"]["final"].get("correct")))
        group["cascade_escalations"] += int(bool(row["cascade"]["escalated"]))
    return {
        "task_count": count,
        "by_class": by_class,
        "accuracy": {
            "small_only_correct": accuracy("small_only"),
            "large_only_correct": accuracy("large_only"),
            "cascade_final_correct": cascade_correct,
        },
        "cascade": {
            "escalations": len(escalations),
            "accepted_small_answers": count - len(escalations),
            "fallback_successes": fallback_success,
            "fallback_failures": len(escalations) - fallback_success,
            "model_calls": count + len(escalations),
        },
        "latency_ms": {
            "small_only_total": round(sum(row["small_only"].get("wall_ms", 0) for row in rows), 3),
            "large_only_total": round(sum(row["large_only"].get("wall_ms", 0) for row in rows), 3),
            "cascade_total": round(sum(row["cascade"].get("wall_ms", 0) for row in rows), 3),
        },
        "token_counts": {
            "small_only_generated": sum(row["small_only"].get("eval_count", 0) or 0 for row in rows),
            "large_only_generated": sum(row["large_only"].get("eval_count", 0) or 0 for row in rows),
            "cascade_generated": sum(
                (row["cascade"]["first"].get("eval_count", 0) or 0)
                + (row["cascade"].get("fallback", {}).get("eval_count", 0) or 0)
                for row in rows
            ),
        },
        "total_model_calls_across_conditions": 2 * count + count + len(escalations),
    }


class FakeClient:
    """Respuestas programadas para validar decisiones sin runtime ni modelos."""

    def __init__(self, answers: dict[str, list[str]]) -> None:
        self.answers = {name: list(values) for name, values in answers.items()}

    def generate(self, model: str, prompt: str) -> dict[str, Any]:
        del prompt
        value = self.answers[model].pop(0)
        answer, parse_error = parse_answer(value)
        return {
            "model": model,
            "content": value,
            "answer": answer,
            "parse_error": parse_error,
            "wall_ms": 1.0,
            "eval_count": 2,
        }


def self_check() -> None:
    task = [{"id": "T1", "class": "simple", "prompt": "2 + 2", "expected_answer": 4}]
    success = run_experiment(
        FakeClient({"small": ['{"answer":4}', '{"answer":4}'], "large": ['{"answer":4}']}),
        task,
        "small",
        "large",
    )
    assert success["summary"]["cascade"]["escalations"] == 0
    assert success["summary"]["accuracy"]["cascade_final_correct"] == 1

    fallback = run_experiment(
        FakeClient({"small": ['{"answer":5}', '{"answer":5}'], "large": ['{"answer":4}', '{"answer":4}']}),
        task,
        "small",
        "large",
    )
    assert fallback["summary"]["cascade"]["escalations"] == 1
    assert fallback["summary"]["cascade"]["fallback_successes"] == 1
    assert fallback["summary"]["cascade"]["model_calls"] == 2

    invalid = run_experiment(
        FakeClient({"small": ["not-json", "not-json"], "large": ['{"answer":7}', '{"answer":4}']}),
        task,
        "small",
        "large",
    )
    assert invalid["tasks"][0]["cascade"]["reason"] == "salida_no_json"
    assert invalid["summary"]["cascade"]["fallback_successes"] == 1

    try:
        assert_loopback_url("https://example.com")
    except RouterError:
        pass
    else:
        raise AssertionError("El cliente debe rechazar destinos remotos.")

    print("Self-check correcto: aceptación, escalado, JSON inválido y endpoint remoto rechazado.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", type=Path, default=DEFAULT_TASKS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--small-model", default=DEFAULT_SMALL_MODEL)
    parser.add_argument("--large-model", default=DEFAULT_LARGE_MODEL)
    parser.add_argument(
        "--max-loaded-models",
        default="no declarado",
        help="Límite configurado al iniciar Ollama; se guarda para interpretar las cargas.",
    )
    parser.add_argument("--self-check", action="store_true", help="Valida decisiones con respuestas falsas, sin modelos.")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.self_check:
        self_check()
        return 0
    if args.small_model == args.large_model:
        raise RouterError("El modelo pequeño y el grande deben ser distintos.")

    tasks = load_tasks(args.tasks)
    client = OllamaClient(args.base_url)
    version = client.get_json("/api/version").get("version")
    tags = client.get_json("/api/tags").get("models", [])
    digests = {item.get("name"): item.get("digest") for item in tags if isinstance(item, dict)}
    missing = [model for model in (args.small_model, args.large_model) if model not in digests]
    if missing:
        raise RouterError(f"Modelos no instalados: {', '.join(missing)}. Instálalos antes de ejecutar el ensayo.")

    results = run_experiment(client, tasks, args.small_model, args.large_model)
    output = {
        "schema_version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "experiment": "modelo_pequeno_vs_modelo_grande_y_cascada",
        "runtime": {"name": "Ollama", "version": version, "base_url": args.base_url},
        "models": {
            args.small_model: {"digest": digests[args.small_model]},
            args.large_model: {"digest": digests[args.large_model]},
        },
        "configuration": {
            "temperature": 0,
            "num_ctx": 2048,
            "num_predict": 96,
            "repeats": 1,
            "host": "local loopback; model API only; no MCP",
            "ollama_max_loaded_models": args.max_loaded_models,
            "condition_order": ["small_only", "large_only", "cascade"],
            "conditions_are_independent_calls": True,
        },
        "gate": {
            "type": "oracle_de_respuestas_exactas",
            "description": "Compara con la clave del conjunto sintético; permite observar el techo de una cascada con verificador perfecto, no representa un evaluador generalizable.",
        },
        **results,
        "interpretation_limit": "Una pasada sobre ocho tareas sintéticas; ilustrativa, no benchmark. Las latencias incluyen el estado de carga de Ollama y solo describen este equipo.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output["summary"], ensure_ascii=False, indent=2))
    print(f"Resultados guardados en {args.output}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RouterError as error:
        raise SystemExit(f"Error: {error}")
