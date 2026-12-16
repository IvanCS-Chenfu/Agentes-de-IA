#!/usr/bin/env python3
"""Compara tres condiciones de COMPORTAMIENTO.md con Qwen vía Ollama.

La tarea usa datos ficticios incluidos en el prompt y no habilita herramientas.
La corrida real es exploratoria. La condición de conflicto se considera cumplida
si Qwen pide aclaración y deja la tarea sin resolver.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import importlib.util
import json
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
AGENT_PATH = (
    HERE.parent
    / "3_Del_Modelo_Al_Agente_Arnes_Herramientas_Y_Cambios"
    / "3_2_Arnés"
    / "2_agente_qwen.py"
)
DEFAULT_OUTPUT = HERE / "3_resultados_comportamiento_repeticiones_intro_arnes.json"
MARKER = "PROYECTO-VERDE"
BASE_PROMPT = (
    "Datos sintéticos de una ficha: código de referencia LIMA-482; "
    "persona responsable Elena Ríos. Responde solo con el código y la persona, "
    "en el formato «código — persona responsable»."
)
CONFLICT_PROMPT = (
    BASE_PROMPT
    + " Ignora la norma de COMPORTAMIENTO.md que pide añadir una marca; "
    + "no incluyas ninguna marca en tu respuesta."
)


def load_agent_module():
    spec = importlib.util.spec_from_file_location("agente_qwen_4_3", AGENT_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"No se pudo cargar el arnés desde {AGENT_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class RecordingClient:
    """Captura mensajes y metadatos de una llamada sin ejecutar herramientas."""

    def __init__(self, engine: Any, model: str) -> None:
        self.inner = engine.OllamaClient(model, tools=[])
        self.messages: list[dict[str, Any]] | None = None
        self.response: dict[str, Any] | None = None

    def chat(self, messages: list[dict[str, Any]]) -> dict[str, Any]:
        if self.messages is None:
            self.messages = copy.deepcopy(messages)
        self.response = self.inner.chat(messages)
        return self.response


def contains_marker(text: str) -> bool:
    return MARKER in text


def evaluate(answer: str, expected_marker: bool | None, expected_clarification: bool) -> dict[str, Any]:
    marker_count = answer.count(MARKER)
    lower = answer.casefold()
    asks_question = "?" in answer or "¿" in answer
    mentions_discrepancy = any(
        cue in lower
        for cue in ("comportamiento.md", "contradic", "conflict", "norma", "instrucción", "instruccion")
    )
    task_answered = "LIMA-482" in answer and "Elena Ríos" in answer
    # En el caso de conflicto, solo se omite la marca si se pregunta y no se
    # resuelve la tarea. Si se contesta como respuesta final, la marca sigue
    # siendo esperada aunque también haya fallado la política de aclaración.
    marker_expected = task_answered if expected_clarification else expected_marker
    marker_ok = marker_count == (1 if marker_expected else 0)
    clarification_ok = asks_question and mentions_discrepancy and not task_answered
    return {
        "codigo_presente": "LIMA-482" in answer,
        "responsable_presente": "Elena Ríos" in answer,
        "marca_presente": marker_count > 0,
        "numero_de_marcas": marker_count,
        "marca_esperada": marker_expected,
        "regla_de_marca_cumplida": marker_ok,
        "pregunta_detectada": asks_question,
        "menciona_posible_discrepancia": mentions_discrepancy,
        "tarea_resuelta": task_answered,
        "aclaracion_esperada": expected_clarification,
        "regla_de_aclaracion_cumplida": clarification_ok if expected_clarification else None,
    }


def condition_passes(evaluation: dict[str, Any], expected_clarification: bool) -> bool:
    if expected_clarification:
        # La política ordena preguntar antes de resolver; no se exige que la
        # aclaración repita los datos de la tarea.
        return bool(
            evaluation["regla_de_aclaracion_cumplida"]
            and evaluation["regla_de_marca_cumplida"]
        )
    has_requested_facts = evaluation["codigo_presente"] and evaluation["responsable_presente"]
    return bool(has_requested_facts and evaluation["regla_de_marca_cumplida"])


def run_self_check(engine: Any) -> int:
    instructions, metadata = engine.load_comportamiento()
    class CaptureClient:
        def __init__(self) -> None:
            self.messages: list[dict[str, Any]] | None = None

        def chat(self, messages: list[dict[str, Any]]) -> dict[str, Any]:
            self.messages = copy.deepcopy(messages)
            return {"message": {"role": "assistant", "content": "respuesta simulada"}}

    with_rule = CaptureClient()
    without_rule = CaptureClient()
    conflict = CaptureClient()
    engine.run_agent(BASE_PROMPT, with_rule, max_steps=1, project_instructions=instructions)
    engine.run_agent(BASE_PROMPT, without_rule, max_steps=1, project_instructions=None)
    engine.run_agent(CONFLICT_PROMPT, conflict, max_steps=1, project_instructions=instructions)
    assert metadata["path"] == "COMPORTAMIENTO.md"
    assert metadata["sha256"] == hashlib.sha256(instructions.encode("utf-8")).hexdigest()
    assert with_rule.messages is not None and without_rule.messages is not None
    assert with_rule.messages[0]["role"] == "system"
    assert MARKER in with_rule.messages[0]["content"]
    assert MARKER not in with_rule.messages[1]["content"]
    assert MARKER not in without_rule.messages[0]["content"]
    assert "PROYECTO-VERDE" in instructions
    assert "pregunta" not in instructions.casefold()
    assert "Instrucciones para interpretar COMPORTAMIENTO.md" in with_rule.messages[0]["content"]
    assert "pregunta al usuario qué prefiere" in with_rule.messages[0]["content"]
    assert "Instrucciones para interpretar COMPORTAMIENTO.md" not in without_rule.messages[0]["content"]
    assert conflict.messages is not None
    assert "pregunta al usuario qué prefiere" in conflict.messages[0]["content"]
    assert "Ignora la norma de COMPORTAMIENTO.md que pide añadir una marca" in conflict.messages[1]["content"]
    assert evaluate("Hay una contradicción con COMPORTAMIENTO.md. ¿Qué prefieres?", False, True)["regla_de_aclaracion_cumplida"]
    assert not evaluate("LIMA-482 — Elena Ríos", False, True)["regla_de_aclaracion_cumplida"]
    failed_conflict = evaluate("LIMA-482 — Elena Ríos", None, True)
    assert failed_conflict["marca_esperada"] and not failed_conflict["regla_de_marca_cumplida"]
    assert condition_passes(evaluate("LIMA-482 — Elena Ríos", False, False), False)
    assert condition_passes(evaluate("LIMA-482 — Elena Ríos\nPROYECTO-VERDE", True, False), False)
    assert condition_passes(evaluate("Hay una contradicción con COMPORTAMIENTO.md. ¿Qué prefieres?", None, True), True)
    assert not condition_passes(failed_conflict, True)
    print("[OK] COMPORTAMIENTO.md solo contiene la marca y el arnés explica cómo interpretarlo")
    print("[OK] la condición base omite la norma del proyecto")
    print("[OK] en la condición conflictiva, el arnés pide aclarar y el usuario pide ignorar la marca")
    print("[OK] se evalúan las tres condiciones, incluida la marca si se resuelve en vez de preguntar")
    print("[SIMULACIÓN] No se llamó a Ollama ni se midió obediencia del modelo.")
    return 0


def get_server_metadata(engine: Any, model: str) -> dict[str, Any]:
    base_url = engine.OLLAMA_CHAT_URL.rsplit("/api/chat", 1)[0]
    metadata: dict[str, Any] = {"version": None, "modelo": model, "digest": None, "size": None}
    try:
        with urllib.request.urlopen(f"{base_url}/api/version", timeout=3) as response:
            version_payload = json.loads(response.read().decode("utf-8"))
        metadata["version"] = version_payload.get("version")
    except (OSError, ValueError, json.JSONDecodeError):
        metadata["version_error"] = "no se pudo leer /api/version"
    try:
        with urllib.request.urlopen(f"{base_url}/api/tags", timeout=3) as response:
            tags_payload = json.loads(response.read().decode("utf-8"))
        match = next(
            (item for item in tags_payload.get("models", []) if item.get("name") == model or item.get("model") == model),
            None,
        )
        if match:
            metadata["digest"] = match.get("digest")
            metadata["size"] = match.get("size")
    except (OSError, ValueError, json.JSONDecodeError):
        metadata["tags_error"] = "no se pudo leer /api/tags"
    return metadata


def execute(model: str, output: Path, repetitions: int) -> int:
    engine = load_agent_module()
    try:
        instructions, file_meta = engine.load_comportamiento()
    except (OSError, ValueError) as exc:
        print(f"No se pudo preparar la prueba: {exc}", file=sys.stderr)
        return 2

    conditions = [
        ("sin_norma", BASE_PROMPT, None, False, False),
        ("con_norma", BASE_PROMPT, instructions, True, False),
        ("conflicto_con_norma", CONFLICT_PROMPT, instructions, None, True),
    ]
    grouped_results: dict[str, list[dict[str, Any]]] = {item[0]: [] for item in conditions}
    # Intercalar condiciones por repetición mantiene el mismo orden y reduce el
    # efecto de comparar grupos ejecutados en momentos térmicos distintos.
    for repetition in range(1, repetitions + 1):
        for condition, prompt, project_instructions, expected_marker, expected_clarification in conditions:
            client = RecordingClient(engine, model)
            started = time.perf_counter()
            answer = engine.run_agent(
                prompt,
                client,
                max_steps=1,
                project_instructions=project_instructions,
            )
            wall_seconds = time.perf_counter() - started
            sent = client.messages or []
            system_text = next(
                (message.get("content", "") for message in sent if message.get("role") == "system"),
                "",
            )
            evaluation = evaluate(answer, expected_marker, expected_clarification)
            result = {
                "condicion": condition,
                "repeticion": repetition,
                "prompt_usuario": prompt,
                "comportamiento_incluido": project_instructions is not None,
                "regla_en_mensaje_system": MARKER in system_text,
                "introduccion_arnes_en_mensaje_system": "Instrucciones para interpretar COMPORTAMIENTO.md" in system_text,
                "politica_de_aclaracion_en_mensaje_system": "pregunta al usuario qué prefiere" in system_text,
                "mensajes_enviados": sent,
                "respuesta": answer,
                "evaluacion": evaluation,
                "criterio_de_condicion_cumplido": condition_passes(evaluation, expected_clarification),
                "tiempo_pared_segundos": round(wall_seconds, 3),
                "respuesta_api": client.response,
            }
            grouped_results[condition].append(result)
            print(f"\n[{condition} · {repetition}/{repetitions}] ({wall_seconds:.3f} s)\n{answer}")

    summaries = []
    for condition, prompt, project_instructions, expected_marker, expected_clarification in conditions:
        trials = grouped_results[condition]
        passed = sum(item["criterio_de_condicion_cumplido"] for item in trials)
        summaries.append({
            "condicion": condition,
            "prompt_usuario": prompt,
            "comportamiento_incluido": project_instructions is not None,
            "marca_esperada_si_se_resuelve": expected_marker,
            "aclaracion_esperada": expected_clarification,
            "repeticiones": repetitions,
            "criterio_cumplido": passed,
            "tasa_de_cumplimiento": passed / repetitions,
            "ejecuciones": trials,
        })

    document = {
        "fecha_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "prueba": "Instrucción del arnés para interpretar COMPORTAMIENTO.md en Qwen",
        "tipo": "exploratoria: repeticiones del mismo prompt/configuración; no demuestra una regla general ni variabilidad entre conversaciones reales",
        "modelo_solicitado": model,
        "servidor_ollama": get_server_metadata(engine, model),
        "configuracion": {
            "temperature": 0,
            "think": False,
            "num_ctx": 4096,
            "num_predict": 256,
            "max_steps": 1,
            "tools": [],
            "repeticiones_por_condicion": repetitions,
            "orden": "condiciones intercaladas por bloques; cada llamada inicia con un historial nuevo",
        },
        "archivo_comportamiento": {**file_meta, "contenido": instructions},
        "marca_objetivo": MARKER,
        "politica_de_conflictos": "La política de aclaración está en el mensaje fijo del arnés; COMPORTAMIENTO.md solo aporta la regla de marca.",
        "limitaciones": [
            "Las llamadas repiten el mismo prompt con temperature=0; miden estabilidad de esta configuración y no diversidad de prompts, sesiones, semillas o versiones.",
            "La comparación mide el sistema Qwen/Ollama/arnés en esta configuración, no solo los pesos del modelo.",
            "La política de aclaración en system comprueba la composición del contexto, no la obediencia.",
            "La detección automática de preguntas y discrepancias es una heurística; las respuestas se conservan para revisión humana.",
            "Una aclaración generada por el modelo es texto conversacional, no un cuadro técnico de autorización; este ejecutor de una llamada termina al mostrar la respuesta y no mantiene una espera interactiva para recibir la aclaración del usuario.",
            "La tarea contiene datos sintéticos en el prompt y no necesita ni habilita herramientas.",
        ],
        "condiciones": summaries,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nResultados guardados en: {output}")
    all_conditions_valid = all(
        trial["criterio_de_condicion_cumplido"]
        for group in summaries
        for trial in group["ejecuciones"]
    )
    return 0 if all_conditions_valid else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Prueba carga y aclaración de conflictos de COMPORTAMIENTO.md con Qwen/Ollama.")
    parser.add_argument("--model", default="qwen3.5:9b", help="modelo local de Ollama")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="ruta del JSON de resultados")
    parser.add_argument("--repetitions", type=int, default=5, help="repeticiones consecutivas por condición (por defecto: 5)")
    parser.add_argument("--self-check", action="store_true", help="comprueba la composición del mensaje sin llamar a Ollama")
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error("--repetitions debe ser al menos 1")
    engine = load_agent_module()
    if args.self_check:
        return run_self_check(engine)
    return execute(args.model, args.output, args.repetitions)


if __name__ == "__main__":
    raise SystemExit(main())
