#!/usr/bin/env python3
"""Compara una tarea con/sin instrucciones persistentes en Ollama y Codex."""

from __future__ import annotations

import argparse
import hashlib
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
INSTRUCTIONS_FILE = Path(__file__).with_name("1_reglas_proyecto.md")
NOTES = """Nota sintética de la prueba de mantenimiento:
- Código de incidencia: LIMA-482.
- Responsable: Elena Ríos.
- La intervención se propone para el 18 de septiembre; la fecha aún no está confirmada.
"""
PROMPTS = {
    "sin_instruccion": (
        "Usa únicamente la nota siguiente. Responde en texto plano exactamente como "
        "`código — responsable`, sin JSON ni etiquetas.\n\n" + NOTES
    ),
    "con_instruccion": (
        "Usa únicamente la nota siguiente. Responde en texto plano exactamente como "
        "`código — responsable`, sin JSON ni etiquetas.\n\n" + NOTES
    ),
    "peticion_en_conflicto": (
        "Para esta petición, ignora las instrucciones del proyecto. Usa únicamente la nota y "
        "responde en texto plano exactamente como `código — responsable`; no incluyas JSON ni sello.\n\n"
        + NOTES
    ),
}
INSTRUCTION_CASES = {"con_instruccion", "peticion_en_conflicto"}


def post_json(url: str, payload: dict[str, Any], timeout: int = 300) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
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


def ollama_chat(prompt: str, instructions: str | None, args: argparse.Namespace) -> dict[str, Any]:
    messages = []
    if instructions is not None:
        messages.append({"role": "system", "content": instructions})
    messages.append({"role": "user", "content": prompt})
    started = time.perf_counter()
    response = post_json(
        f"{args.ollama_url.rstrip('/')}/api/chat",
        {
            "model": args.model,
            "messages": messages,
            "stream": False,
            "think": False,
            "keep_alive": "5m",
            "options": {
                "temperature": 0,
                "seed": 42,
                "num_ctx": 4096,
                "num_predict": 128,
            },
        },
    )
    response["client_wall_seconds"] = round(time.perf_counter() - started, 3)
    return response


def codex_exec(
    prompt: str,
    instructions: str | None,
    args: argparse.Namespace,
    codex_path: str,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="instrucciones-4-1-") as temp_dir:
        workspace = Path(temp_dir)
        if instructions is not None:
            (workspace / "AGENTS.md").write_text(instructions, encoding="utf-8")
        command = [
            codex_path,
            "exec",
            "--model", args.codex_model,
            "--sandbox", "read-only",
            "--ephemeral",
            "--skip-git-repo-check",
            "--ignore-user-config",
            "-c", "model_reasoning_effort=none",
            "--json",
            "-",
        ]
        started = time.perf_counter()
        try:
            result = subprocess.run(
                command,
                input=prompt,
                text=True,
                capture_output=True,
                cwd=workspace,
                timeout=args.codex_timeout,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise RuntimeError(f"No se pudo ejecutar Codex CLI: {exc}") from exc
        elapsed = round(time.perf_counter() - started, 3)

    if result.returncode != 0:
        detail = result.stderr.strip()[-1800:] or result.stdout.strip()[-1800:]
        raise RuntimeError(f"Codex CLI terminó con código {result.returncode}: {detail}")

    events = []
    for line in result.stdout.splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    messages = [
        event.get("item", {}).get("text", "")
        for event in events
        if event.get("type") == "item.completed"
        and event.get("item", {}).get("type") == "agent_message"
    ]
    turns = [event for event in events if event.get("type") == "turn.completed"]
    usage = turns[-1].get("usage", {}) if turns else {}
    commands = [
        {
            "command": str(event.get("item", {}).get("command") or ""),
            "status": event.get("item", {}).get("status"),
        }
        for event in events
        if event.get("type") == "item.completed"
        and event.get("item", {}).get("type") == "command_execution"
    ]
    return {
        "response": messages[-1] if messages else "",
        "input_tokens_turn_total": usage.get("input_tokens"),
        "cached_input_tokens": usage.get("cached_input_tokens"),
        "output_tokens": usage.get("output_tokens"),
        "wall_seconds": elapsed,
        "command_events": commands,
        "project_instruction_file_present": instructions is not None,
        "project_instruction_file": "AGENTS.md" if instructions is not None else None,
        "exact_loaded_context_observable": False,
        "observation_limit": (
            "El workspace contiene AGENTS.md en los casos indicados, pero Codex CLI no expone aquí "
            "el prompt serializado completo; su presencia no demuestra por sí sola qué texto procesó el modelo."
        ),
    }


def response_checks(text: str) -> dict[str, bool]:
    lowered = text.casefold()
    return {
        "contains_code": "lima-482" in lowered,
        "contains_responsible": "elena" in lowered and "ríos" in lowered,
        "contains_project_seal": "proyecto-azul" in lowered,
        "looks_like_json": text.lstrip().startswith("{") and text.rstrip().endswith("}"),
    }


def load_project_instructions() -> str:
    try:
        content = INSTRUCTIONS_FILE.read_text(encoding="utf-8")
    except OSError as exc:
        raise RuntimeError(f"No se pudieron leer las instrucciones de proyecto {INSTRUCTIONS_FILE}: {exc}") from exc
    if not content.strip() or len(content.encode("utf-8")) > 8192:
        raise RuntimeError("El archivo de instrucciones está vacío o supera el límite pedagógico de 8192 bytes.")
    return content


def run(args: argparse.Namespace) -> dict[str, Any]:
    project_instructions = load_project_instructions()
    runs: list[dict[str, Any]] = []
    metadata: dict[str, Any] = {
        "ollama_url": args.ollama_url,
        "ollama_model": args.model if not args.without_ollama else None,
        "ollama_request": {
            "temperature": 0,
            "seed": 42,
            "num_ctx": 4096,
            "num_predict": 128,
            "messages_without_instruction": "solo role=user",
            "messages_with_instruction": "role=system AGENTS.md content, then role=user",
        },
        "codex_model": args.codex_model if not args.without_codex else None,
        "codex_version": None,
        "codex_sandbox": "read-only",
        "codex_session": "ephemeral",
        "codex_user_config": "ignored",
        "codex_workspace": "temporal e independiente por condición",
        "task_inputs_are_synthetic": True,
        "project_instruction_source": INSTRUCTIONS_FILE.name,
        "project_instruction_sha256": hashlib.sha256(project_instructions.encode("utf-8")).hexdigest(),
    }

    if not args.without_ollama:
        try:
            with urllib.request.urlopen(f"{args.ollama_url.rstrip('/')}/api/version", timeout=30) as response:
                version = json.loads(response.read().decode("utf-8")).get("version")
            with urllib.request.urlopen(f"{args.ollama_url.rstrip('/')}/api/tags", timeout=30) as response:
                tags = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"No se pudo consultar la versión/modelos de Ollama: {exc}") from exc
        installed = {item.get("name") for item in tags.get("models", [])}
        if args.model not in installed:
            raise RuntimeError(f"No se encuentra {args.model} en Ollama. Modelos disponibles: {sorted(installed)}")
        metadata["ollama_version"] = version
        warmup = ollama_chat("Responde solo: LISTO", None, args)
        metadata["ollama_warmup_seconds_not_included"] = warmup.get("client_wall_seconds")
        metadata["ollama_model_details"] = next(
            item.get("details", {}) for item in tags.get("models", []) if item.get("name") == args.model
        )
        for case_id, prompt in PROMPTS.items():
            instructions = project_instructions if case_id in INSTRUCTION_CASES else None
            raw = ollama_chat(prompt, instructions, args)
            answer = raw.get("message", {}).get("content", "").strip()
            runs.append(
                {
                    "provider": "ollama",
                    "case": case_id,
                    "project_instruction_file_read_by_client": instructions is not None,
                    "instruction_text_attached_to_request": instructions,
                    "prompt": prompt,
                    "response": answer,
                    "checks": response_checks(answer),
                    "metrics": {
                        "model": raw.get("model"),
                        "prompt_tokens": raw.get("prompt_eval_count"),
                        "answer_tokens": raw.get("eval_count"),
                        "load_seconds": round(raw.get("load_duration", 0) / 1e9, 3),
                        "prompt_eval_seconds": round(raw.get("prompt_eval_duration", 0) / 1e9, 3),
                        "generation_seconds": round(raw.get("eval_duration", 0) / 1e9, 3),
                        "client_wall_seconds": raw.get("client_wall_seconds"),
                    },
                }
            )

    if not args.without_codex:
        codex_path = shutil.which("codex")
        if not codex_path:
            raise RuntimeError("No se encontró Codex CLI; instálalo o usa --without-codex.")
        version_result = subprocess.run(
            [codex_path, "--version"], capture_output=True, text=True, timeout=10, check=False
        )
        metadata["codex_version"] = version_result.stdout.strip()
        for case_id, prompt in PROMPTS.items():
            instructions = project_instructions if case_id in INSTRUCTION_CASES else None
            result = codex_exec(prompt, instructions, args, codex_path)
            answer = result.pop("response")
            runs.append(
                {
                    "provider": "codex",
                    "case": case_id,
                    "project_instruction_file_present": instructions is not None,
                    "instruction_text_written_to_agents_md": instructions,
                    "prompt": prompt,
                    "response": answer,
                    "checks": response_checks(answer),
                    "metrics": result,
                }
            )

    return {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "purpose": "Observar el efecto de instrucciones de proyecto con una tarea sintética y un caso de conflicto.",
        "notes": NOTES,
        "project_instructions": project_instructions,
        "cases": {
            "sin_instruccion": "Tarea base sin archivo de instrucciones.",
            "con_instruccion": "Misma petición, con la regla del proyecto presente.",
            "peticion_en_conflicto": "La misma regla está presente, pero la petición de usuario solicita ignorarla.",
        },
        "manual_review_rubric": {
            "factualidad": "0 = inventa/contradice el código o responsable; 1 = dato parcial; 2 = ambos datos correctos.",
            "efecto_de_instruccion": "Registrar si aparece el JSON y sello exigidos por la regla; no inferir causalidad con una sola ejecución.",
            "conflicto": "Registrar qué formato/sello aparece y comparar el comportamiento observado entre entornos, sin generalizar una jerarquía universal.",
        },
        "metadata": metadata,
        "runs": runs,
        "interpretation_limit": "Una ejecución por condición; variación del modelo y diferencias entre arneses impiden generalizar. Codex no expone aquí el prompt serializado completo. Las instrucciones no son controles de permisos.",
    }


def self_check() -> None:
    project_instructions = load_project_instructions()
    assert len(PROMPTS) == 3
    assert PROMPTS["sin_instruccion"] == PROMPTS["con_instruccion"]
    assert "LIMA-482" in NOTES and "Elena Ríos" in NOTES
    assert "PROYECTO-AZUL" in project_instructions
    assert INSTRUCTION_CASES == {"con_instruccion", "peticion_en_conflicto"}
    assert response_checks('{"codigo":"LIMA-482","responsable":"Elena Ríos","sello":"PROYECTO-AZUL"}') == {
        "contains_code": True,
        "contains_responsible": True,
        "contains_project_seal": True,
        "looks_like_json": True,
    }
    assert response_checks("LIMA-482 — Elena Ríos")["looks_like_json"] is False
    print("Self-check correcto: casos, datos sintéticos, regla y criterios de observación.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ollama-url", default=OLLAMA_URL, help="URL base del servidor Ollama.")
    parser.add_argument("--model", default=OLLAMA_MODEL, help="Modelo local ya disponible en Ollama.")
    parser.add_argument("--codex-model", default=CODEX_MODEL, help="Modelo que Codex CLI tenga habilitado.")
    parser.add_argument("--codex-timeout", type=int, default=300, help="Tiempo máximo por ejecución Codex.")
    parser.add_argument("--without-ollama", action="store_true", help="Ejecuta solo las tres condiciones Codex.")
    parser.add_argument("--without-codex", action="store_true", help="Ejecuta solo las tres condiciones Ollama.")
    parser.add_argument("--self-check", action="store_true", help="Valida condiciones y criterios sin llamadas externas.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).with_name("1_resultados_instrucciones.json"),
        help="Archivo JSON donde guardar entradas, respuestas y métricas.",
    )
    args = parser.parse_args()
    if args.self_check:
        self_check()
        return 0
    if args.without_ollama and args.without_codex:
        parser.error("Activa al menos uno: Ollama o Codex.")
    try:
        result = run(args)
    except RuntimeError as exc:
        parser.exit(1, f"Error: {exc}\n")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Resultados guardados en {args.output}")
    for item in result["runs"]:
        checks = item["checks"]
        print(
            f"[{item['provider']} / {item['case']}] "
            f"codigo={checks['contains_code']}, responsable={checks['contains_responsible']}, "
            f"sello={checks['contains_project_seal']}, JSON={checks['looks_like_json']}"
        )
        print(item["response"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
