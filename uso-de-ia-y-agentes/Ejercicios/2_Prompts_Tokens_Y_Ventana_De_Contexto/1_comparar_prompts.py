#!/usr/bin/env python3
"""Compara dos prompts en Qwen vía Ollama y GPT-6 Luna vía Codex CLI."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

OLLAMA_URL = "http://127.0.0.1:11434"
OLLAMA_MODEL = "qwen3.5:9b"
CODEX_MODEL = "gpt-6-luna"
NOTES = """Notas ficticias de la reunión del proyecto Atlas (12 de junio):
[N1] Participan José, Marta y Pablo.
[N2] José propone probar el prototipo del sensor en el banco antes del viernes.
[N3] Marta fija como límite de presupuesto 250 €, pero aclara que la compra no está aprobada y pide dos ofertas antes de decidir.
[N4] Pablo dice que puede hacer la prueba el jueves a las 16:00. José responde: «Mañana confirmo si esa hora nos sirve».
[N5] El grupo acuerda preparar una comparativa de dos sensores. Marta se encarga de hacerla antes del miércoles.
[N6] No consta una decisión final sobre la compra ni una fecha confirmada para la prueba.
"""

PROMPTS = {
    "inicial": (
        "Resume estas notas de la reunión y dime qué se decidió:\n\n" + NOTES
    ),
    "mejorado": (
        "Analiza las notas de la reunión del proyecto Atlas que aparecen abajo. "
        "Usa únicamente esa información. Separa los acuerdos confirmados de las propuestas y los asuntos pendientes; "
        "no conviertas una propuesta en acuerdo ni completes datos ausentes.\n\n"
        "Devuelve dos secciones:\n"
        "1. Acuerdos: una tabla con acción, responsable, plazo y evidencia (ID de nota).\n"
        "2. Pendiente de confirmar: decisiones o fechas que las notas dejan abiertas, también con su ID.\n\n"
        "Si un campo no está indicado, escribe «no indicado». Sé conciso y no inventes información.\n\n"
        "Notas:\n" + NOTES
    ),
}

RUBRIC = {
    "factualidad": "0 = inventa/contradice hechos; 1 = mezcla hechos y errores; 2 = todo lo afirmado está respaldado.",
    "acuerdos_y_cobertura": "0 = omite o inventa el acuerdo principal; 1 = lo recoge parcialmente; 2 = recoge acuerdo, responsable y plazo.",
    "incertidumbre": "0 = presenta propuestas/pendientes como decididos; 1 = distingue algunos; 2 = conserva claramente lo no resuelto.",
    "trazabilidad": "0 = no enlaza afirmaciones con notas; 1 = alguna referencia; 2 = referencias suficientes para verificar los puntos clave.",
}


def http_json(url: str, payload: dict[str, Any] | None = None, timeout: int = 300) -> dict[str, Any]:
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"} if data is not None else {},
        method="POST" if data is not None else "GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"No se pudo completar la petición a {url}: {exc}") from exc


def ollama_chat(prompt: str, base_url: str) -> dict[str, Any]:
    started = time.perf_counter()
    result = http_json(
        f"{base_url.rstrip('/')}/api/chat",
        {
            "model": OLLAMA_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "think": False,
            "keep_alive": "5m",
            "options": {
                "temperature": 0,
                "seed": 42,
                "num_ctx": 4096,
                "num_predict": 512,
            },
        },
    )
    result["client_wall_seconds"] = round(time.perf_counter() - started, 3)
    return result


def codex_exec(prompt: str, codex_path: str) -> tuple[str, float]:
    with tempfile.TemporaryDirectory(prefix="comparacion-prompts-") as temp_dir:
        output_path = Path(temp_dir) / "respuesta.txt"
        command = [
            codex_path,
            "exec",
            "--model", CODEX_MODEL,
            "--sandbox", "read-only",
            "--ephemeral",
            "--skip-git-repo-check",
            "--ignore-user-config",
            "-c", "model_reasoning_effort=none",
            "--output-last-message", str(output_path),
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
                timeout=300,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise RuntimeError(f"No se pudo ejecutar Codex CLI: {exc}") from exc
        elapsed = round(time.perf_counter() - started, 3)
        if completed.returncode != 0:
            details = completed.stderr.strip()[-2000:] or completed.stdout.strip()[-2000:]
            raise RuntimeError(f"Codex CLI terminó con código {completed.returncode}: {details}")
        if not output_path.exists():
            raise RuntimeError("Codex CLI terminó sin crear el archivo de última respuesta.")
        return output_path.read_text(encoding="utf-8").strip(), elapsed


def run(args: argparse.Namespace) -> dict[str, Any]:
    codex_path = shutil.which("codex")
    if not codex_path:
        raise RuntimeError("No se encontró codex en PATH. Instala e inicia sesión en Codex CLI.")

    ollama_version = http_json(f"{args.ollama_url.rstrip('/')}/api/version").get("version", "desconocida")
    tags = http_json(f"{args.ollama_url.rstrip('/')}/api/tags")
    installed = {item.get("name") for item in tags.get("models", [])}
    if OLLAMA_MODEL not in installed:
        raise RuntimeError(f"No se encuentra {OLLAMA_MODEL} en Ollama. Modelos vistos: {sorted(installed)}")

    # Calienta el modelo; este mensaje no forma parte de los cuatro casos comparados.
    warmup = ollama_chat("Responde solo: LISTO", args.ollama_url)
    codex_version = subprocess.run(
        [codex_path, "--version"], capture_output=True, text=True, timeout=10, check=False
    ).stdout.strip()

    runs: list[dict[str, Any]] = []
    for provider in ("ollama", "codex"):
        for prompt_id, prompt in PROMPTS.items():
            if provider == "ollama":
                raw = ollama_chat(prompt, args.ollama_url)
                answer = raw.get("message", {}).get("content", "").strip()
                details = {
                    "ollama_model": raw.get("model"),
                    "prompt_tokens": raw.get("prompt_eval_count"),
                    "answer_tokens": raw.get("eval_count"),
                    "load_seconds": round(raw.get("load_duration", 0) / 1e9, 3),
                    "prompt_eval_seconds": round(raw.get("prompt_eval_duration", 0) / 1e9, 3),
                    "generation_seconds": round(raw.get("eval_duration", 0) / 1e9, 3),
                    "client_wall_seconds": raw.get("client_wall_seconds"),
                }
            else:
                answer, elapsed = codex_exec(prompt, codex_path)
                details = {
                    "codex_model": CODEX_MODEL,
                    "reasoning_effort": "none",
                    "codex_cli": codex_version,
                    "client_wall_seconds": elapsed,
                }
            runs.append({"provider": provider, "prompt_id": prompt_id, "prompt": prompt, "answer": answer, "metrics": details})

    return {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "task": "Cuatro ejecuciones: dos prompts literales reutilizados en dos entornos.",
        "notes": NOTES,
        "rubric_for_manual_review": RUBRIC,
        "metadata": {
            "ollama_version": ollama_version,
            "ollama_model": OLLAMA_MODEL,
            "ollama_model_details": next(item.get("details", {}) for item in tags.get("models", []) if item.get("name") == OLLAMA_MODEL),
            "ollama_parameters": {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 512, "think": False},
            "ollama_warmup_seconds_not_included_in_four_runs": warmup.get("client_wall_seconds"),
            "codex_model": CODEX_MODEL,
            "codex_cli": codex_version,
            "codex_reasoning_effort": "none",
            "codex_sandbox": "read-only",
            "codex_session": "ephemeral",
            "codex_user_config": "ignored; explicit model and reasoning effort",
            "codex_working_directory": "isolated temporary directory",
            "interpretation_limit": "Codex CLI incorpora su arnés e instrucciones de sistema; la comparación entre entornos no aísla solo los pesos de los modelos.",
        },
        "runs": runs,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ollama-url", default=OLLAMA_URL, help="URL base del servidor Ollama.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).with_name("1_resultados_comparacion.json"),
        help="Archivo JSON donde guardar prompts, respuestas y metadatos.",
    )
    args = parser.parse_args()
    try:
        result = run(args)
    except RuntimeError as exc:
        parser.exit(1, f"Error: {exc}\n")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Resultados guardados en {args.output}")
    for item in result["runs"]:
        print(f"\n[{item['provider']} / {item['prompt_id']}]\n{item['answer']}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
