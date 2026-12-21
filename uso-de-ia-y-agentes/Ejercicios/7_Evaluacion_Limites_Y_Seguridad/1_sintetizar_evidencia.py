#!/usr/bin/env python3
"""Resume localmente dos comparaciones publicadas de Qwen y Codex.

No ejecuta modelos ni vuelve a puntuar respuestas. Lee las rúbricas y scores
persistidos en los resultados originales y conserva sus hashes de procedencia.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[3]
OUTPUT_PATH = Path(__file__).with_name("1_sintesis_evidencia.json")
SOURCE_PATHS = {
    "6.1": Path(
        "uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/"
        "1_resultados_comparacion.json"
    ),
    "6.5": Path(
        "uso-de-ia-y-agentes/Ejercicios/6_Comunicacion_Y_Delegacion_Entre_Agentes/"
        "5_resultados_comparacion.json"
    ),
}


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"No se puede leer JSON válido en {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"Se esperaba un objeto JSON en {path}")
    return value


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def contract_rows(data: dict[str, Any]) -> list[dict[str, Any]]:
    labels = {
        "contrato_completo": "Contrato y contexto completos",
        "contexto_incompleto": "Falta un dato necesario",
        "contrato_incompleto": "Encargo deliberadamente vago",
    }
    rows = []
    for provider, display in (("qwen", "Qwen"), ("codex", "Codex")):
        runs = data.get(provider, {}).get("runs")
        if not isinstance(runs, list):
            raise ValueError(f"Falta la lista de ejecuciones de {provider} en 6.1")
        for run in runs:
            condition = run.get("condition")
            checks = run.get("checks", {}).get("contract_checks", {})
            applicable = [value for value in checks.values() if isinstance(value, bool)]
            if condition == "contrato_incompleto":
                # La fuente documenta expresamente que no había contrato puntuable.
                applicable = []
            rows.append(
                {
                    "condition": condition,
                    "condition_label": labels.get(condition, condition),
                    "provider": display,
                    "repetitions": 1,
                    "checks_passed": sum(applicable),
                    "checks_applicable": len(applicable),
                    "status": "no_puntuable" if not applicable else "puntuado",
                    "observed_note": (
                        "No se especificaron formato ni criterios de aceptación."
                        if not applicable
                        else None
                    ),
                }
            )
    return rows


def collaboration_rows(data: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    provider_sources = (("Qwen", "qwen_reference"), ("Codex", "codex"))
    for provider, key in provider_sources:
        runs = data.get(key, {}).get("results")
        if not isinstance(runs, list) or not runs:
            raise ValueError(f"Faltan repeticiones de {provider} en 6.5")
        for strategy in ("single", "team"):
            scores = []
            for run in runs:
                score = run.get(strategy, {}).get("score")
                if not isinstance(score, dict):
                    raise ValueError(f"Falta score {strategy} de {provider} en 6.5")
                scores.append(score)
            field_counts = [score.get("fields_correct") for score in scores]
            field_totals = [score.get("fields_total") for score in scores]
            if not all(isinstance(n, int) for n in field_counts + field_totals):
                raise ValueError(f"Campos de puntuación inválidos para {provider}/{strategy}")
            if len(set(field_totals)) != 1:
                raise ValueError(f"El total de campos cambia en {provider}/{strategy}")
            correct_decisions = sum(
                score.get("decision") == "HOLD" and score.get("decision_correct") is True
                for score in scores
            )
            rows.append(
                {
                    "provider": provider,
                    "strategy": "individual" if strategy == "single" else "dos especialistas",
                    "repetitions": len(scores),
                    "mean_fields_correct": round(sum(field_counts) / len(scores), 3),
                    "fields_total_per_run": field_totals[0],
                    "contract_valid": sum(score.get("contract_valid") is True for score in scores),
                    "correct_hold_decision": correct_decisions,
                    "accepted_run": sum(
                        score.get("contract_valid") is True
                        and score.get("decision") == "HOLD"
                        and score.get("decision_correct") is True
                        for score in scores
                    ),
                }
            )
    return rows


def focused_comparison(data: dict[str, Any]) -> dict[str, Any]:
    """Select three existing conditions that share the 6.5 case and rubric."""
    all_rows = collaboration_rows(data)
    selections = (
        ("Qwen", "individual", "Qwen local individual (API de Ollama)"),
        ("Qwen", "dos especialistas", "Qwen local coordinado (dos especialistas + regla Python)"),
        ("Codex", "individual", "Codex CLI individual"),
    )
    rows = []
    for provider, strategy, label in selections:
        match = next(
            (row for row in all_rows if row["provider"] == provider and row["strategy"] == strategy),
            None,
        )
        if match is None:
            raise ValueError(f"Falta la condición focal {provider}/{strategy} de 6.5")
        row = dict(match)
        row["condition_label"] = label
        rows.append(row)

    repetitions = {row["repetitions"] for row in rows}
    field_totals = {row["fields_total_per_run"] for row in rows}
    if len(repetitions) != 1 or len(field_totals) != 1:
        raise ValueError("Las condiciones focales de 6.5 no comparten repeticiones y rúbrica")
    return {
        "case_id": data.get("case_id"),
        "case_sha256": data.get("case_sha256"),
        "repetitions_per_condition": rows[0]["repetitions"],
        "fields_total_per_run": rows[0]["fields_total_per_run"],
        "rows": rows,
        "interpretation": [
            "Las condiciones comparten caso, evidencia y rúbrica guardados en 6.5.",
            "Qwen individual y Qwen coordinado aíslan parcialmente el paso de delegación, pero cambian el reparto de roles, las entradas y el número de llamadas.",
            "Codex individual cambia también el modelo, runtime y arnés; no permite atribuir diferencias solo al modelo.",
            "Tres repeticiones de un caso sintético no estiman rendimiento general.",
        ],
    }


def build_summary() -> dict[str, Any]:
    source_data = {}
    source_records = []
    for study, relative in SOURCE_PATHS.items():
        path = REPO_ROOT / relative
        data = load_json(path)
        source_data[study] = data
        source_records.append(
            {
                "study": study,
                "path_from_repo_root": relative.as_posix(),
                "sha256": sha256(path),
            }
        )

    return {
        "schema_version": 1,
        "purpose": "Síntesis descriptiva de resultados existentes; no es un benchmark.",
        "generated_from": source_records,
        "studies": {
            "6.1": {
                "task": "Contrato y contexto en una delegación sintética",
                "metric": "checks explícitos aprobados / checks aplicables",
                "rows": contract_rows(source_data["6.1"]),
                "limitations": [
                    "Una ejecución por proveedor y condición.",
                    "El caso vago no tiene formato ni criterio de aceptación y no se puntúa.",
                    "Qwen y Codex usaron arneses distintos; compartir el caso no iguala sus sistemas.",
                ],
            },
            "6.5": {
                "task": "Análisis sintético individual frente a dos especialistas secuenciales",
                "metric": "media de campos correctos sobre seis; conteos de contrato y decisión",
                "rows": collaboration_rows(source_data["6.5"]),
                "focused_comparison": focused_comparison(source_data["6.5"]),
                "limitations": [
                    "Tres repeticiones de un mismo caso sintético.",
                    "La orquestación la ejecutó Python; no se probaron subagentes nativos de Codex.",
                    "Las condiciones individuales y de equipo hacen diferente número de llamadas.",
                    "No se comparan tiempos ni tokens entre Ollama local y Codex CLI.",
                ],
            },
        },
    }


def self_check() -> None:
    # Comprueba el tratamiento de una rúbrica válida y de una condición no puntuable.
    fixture = {
        "qwen": {
            "runs": [
                {
                    "condition": "contrato_completo",
                    "checks": {"contract_checks": {"a": True, "b": False}},
                },
                {
                    "condition": "contrato_incompleto",
                    "checks": {
                        "contract_checks": {
                            "formato_json_observado": False,
                            "evaluacion_contractual": "no_aplicable",
                        }
                    },
                },
            ]
        },
        "codex": {"runs": []},
    }
    rows = contract_rows(fixture)
    assert rows[0]["checks_passed"] == 1 and rows[0]["checks_applicable"] == 2
    assert rows[1]["status"] == "no_puntuable"
    assert len(rows) == 2

    collaboration_fixture = {
        "qwen_reference": {
            "results": [
                {
                    "single": {"score": {"fields_correct": 6, "fields_total": 6, "contract_valid": True, "decision": "HOLD", "decision_correct": True}},
                    "team": {"score": {"fields_correct": 4, "fields_total": 6, "contract_valid": False, "decision": "NEEDS_REVIEW", "decision_correct": False}},
                }
            ]
        },
        "codex": {
            "results": [
                {
                    "single": {"score": {"fields_correct": 6, "fields_total": 6, "contract_valid": True, "decision": "HOLD", "decision_correct": True}},
                    "team": {"score": {"fields_correct": 6, "fields_total": 6, "contract_valid": True, "decision": "HOLD", "decision_correct": True}},
                }
            ]
        },
    }
    rows = collaboration_rows(collaboration_fixture)
    assert rows[0]["accepted_run"] == 1
    assert rows[1]["accepted_run"] == 0
    assert rows[3]["accepted_run"] == 1
    focused = focused_comparison(
        {
            "case_id": "self-check-case",
            "case_sha256": "fixture",
            **collaboration_fixture,
        }
    )
    assert [row["provider"] for row in focused["rows"]] == ["Qwen", "Qwen", "Codex"]
    assert focused["repetitions_per_condition"] == 1
    collaboration_fixture["codex"]["results"].append(collaboration_fixture["codex"]["results"][0])
    try:
        focused_comparison(
            {
                "case_id": "self-check-case",
                "case_sha256": "fixture",
                **collaboration_fixture,
            }
        )
    except ValueError:
        pass
    else:
        raise AssertionError("focused comparison must reject mismatched repetition counts")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-check", action="store_true", help="pruebas locales sin leer ni escribir resultados")
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH, help="ruta del resumen JSON de salida")
    args = parser.parse_args(argv)
    try:
        if args.self_check:
            self_check()
            print("self-check: correcto")
            return 0
        summary = build_summary()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    except (AssertionError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"Síntesis guardada en {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
