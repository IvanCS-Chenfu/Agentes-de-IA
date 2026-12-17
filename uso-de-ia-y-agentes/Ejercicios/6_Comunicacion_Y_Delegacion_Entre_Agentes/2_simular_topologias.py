#!/usr/bin/env python3
"""Simula tres topologías de coordinación con roles locales deterministas.

No llama a un LLM, no crea procesos/agentes autónomos y no usa red. Sirve para
inspeccionar mensajes, propiedad del control y responsabilidad por el cierre.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
CASE_PATH = HERE / "2_caso_topologias.json"
RESULTS_PATH = HERE / "2_resultados_topologias.json"


def load_case(path: Path = CASE_PATH) -> dict[str, Any]:
    case = json.loads(path.read_text(encoding="utf-8"))
    if case.get("schema_version") != 1:
        raise ValueError("Versión de esquema no admitida")
    if not case.get("case_id") or not case.get("task"):
        raise ValueError("El caso debe incluir case_id y task")
    checks = case.get("required_checks")
    evidence = case.get("evidence")
    if not isinstance(checks, list) or not checks or not isinstance(evidence, list):
        raise ValueError("Se requieren controles y una lista de evidencias")
    ids = [item.get("id") for item in evidence]
    if len(ids) != len(set(ids)) or any(not item for item in ids):
        raise ValueError("Las evidencias deben tener IDs únicos")
    known_checks = {item.get("check") for item in evidence}
    if not set(checks) <= known_checks:
        raise ValueError("Falta evidencia para algún control obligatorio")
    return case


def evidence_by_check(case: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {item["check"]: item for item in case["evidence"]}


def evaluate_all_checks(case: dict[str, Any]) -> dict[str, Any]:
    evidence = evidence_by_check(case)
    failed = [check for check in case["required_checks"] if evidence[check]["value"] is not True]
    used_ids = [evidence[check]["id"] for check in case["required_checks"]]
    return {
        "recommendation": "GO" if not failed else "HOLD",
        "failed_checks": failed,
        "evidence_ids": used_ids,
    }


def synthesize_specialist_report(report: dict[str, Any]) -> dict[str, Any]:
    failed = report["failed_checks"]
    return {
        "recommendation": "GO" if not failed else "HOLD",
        "failed_checks": failed,
        "evidence_ids": report["evidence_ids"],
        "specialist_recommendation": report["recommendation"],
    }


def record_message(
    trace: dict[str, Any],
    sender: str,
    recipient: str,
    purpose: str,
    payload: dict[str, Any],
) -> None:
    trace["events"].append(
        {
            "sequence": len(trace["events"]) + 1,
            "type": "message",
            "sender": sender,
            "recipient": recipient,
            "purpose": purpose,
            "payload": payload,
            "control_owner": trace["control_owner"],
        }
    )


def transfer_control(trace: dict[str, Any], new_owner: str, reason: str) -> None:
    old_owner = trace["control_owner"]
    trace["events"].append(
        {
            "sequence": len(trace["events"]) + 1,
            "type": "control_transfer",
            "from": old_owner,
            "to": new_owner,
            "reason": reason,
        }
    )
    trace["control_owner"] = new_owner


def record_final(
    trace: dict[str, Any],
    owner: str,
    recommendation: str,
    evidence_ids: list[str],
    explanation: str,
    **extra: Any,
) -> None:
    final = {
        "owner": owner,
        "recommendation": recommendation,
        "evidence_ids": evidence_ids,
        "explanation": explanation,
        **extra,
    }
    trace["events"].append(
        {
            "sequence": len(trace["events"]) + 1,
            "type": "final_response",
            "control_owner": trace["control_owner"],
            "payload": final,
        }
    )
    trace["final_response"] = final


def new_trace(pattern_id: str, name: str, initial_owner: str) -> dict[str, Any]:
    return {
        "pattern_id": pattern_id,
        "name": name,
        "control_owner": initial_owner,
        "events": [],
    }


def coordinator_with_specialist(case: dict[str, Any]) -> dict[str, Any]:
    trace = new_trace("coordinator_tool", "Coordinador consulta especialista", "coordinator")
    report = evaluate_all_checks(case)
    record_message(
        trace,
        "coordinator",
        "readiness_specialist",
        "delegate_review",
        {"case_id": case["case_id"], "task": case["task"], "scope": "all_required_checks"},
    )
    record_message(trace, "readiness_specialist", "coordinator", "return_report", report)
    final = synthesize_specialist_report(report)
    record_final(
        trace,
        "coordinator",
        final["recommendation"],
        final["evidence_ids"],
        "El coordinador conserva el control y sintetiza el informe del especialista con la regla de aceptación.",
        failed_checks=final["failed_checks"],
        specialist_recommendation=final["specialist_recommendation"],
    )
    return trace


def handoff_to_specialist(case: dict[str, Any]) -> dict[str, Any]:
    trace = new_trace("handoff", "Traspaso de control al especialista", "intake")
    transfer_control(trace, "release_specialist", "El especialista se hace responsable de completar la revisión.")
    record_message(
        trace,
        "intake",
        "release_specialist",
        "handoff_task",
        {"case_id": case["case_id"], "task": case["task"], "scope": "all_required_checks"},
    )
    report = evaluate_all_checks(case)
    record_final(
        trace,
        "release_specialist",
        report["recommendation"],
        report["evidence_ids"],
        "El especialista recibe el control, evalúa los controles y emite la respuesta final.",
        failed_checks=report["failed_checks"],
    )
    return trace


def peer_review(case: dict[str, Any]) -> dict[str, Any]:
    trace = new_trace("peers", "Revisión entre pares con cierre acordado", "peer_protocol")
    evidence = evidence_by_check(case)
    closing_role = case["peer_protocol"]["closing_role"]
    if closing_role != "integrity_reviewer":
        raise ValueError("Esta versión de la simulación designa integrity_reviewer como rol de cierre")
    ops = {
        "recommendation": "GO",
        "scope": "solo backup_verified",
        "evidence_ids": [evidence["backup_verified"]["id"]],
    }
    integrity = {
        "recommendation": "HOLD",
        "scope": "checksum_recorded",
        "failed_checks": ["checksum_recorded"],
        "evidence_ids": [evidence["checksum_recorded"]["id"]],
    }
    record_message(
        trace,
        "peer_protocol",
        "operations_reviewer",
        "assign_peer_review",
        {"case_id": case["case_id"], "task": case["task"], "scope": "backup_verified"},
    )
    record_message(
        trace,
        "peer_protocol",
        "integrity_reviewer",
        "assign_peer_review",
        {"case_id": case["case_id"], "task": case["task"], "scope": "checksum_recorded"},
    )
    record_message(trace, "operations_reviewer", "integrity_reviewer", "share_finding", ops)
    record_message(trace, "integrity_reviewer", "operations_reviewer", "reply_with_counterfinding", integrity)
    transfer_control(trace, closing_role, "El protocolo designa este rol para aplicar la regla común y cerrar la revisión.")
    all_checks = evaluate_all_checks(case)
    record_final(
        trace,
        closing_role,
        all_checks["recommendation"],
        all_checks["evidence_ids"],
        "La copia está verificada, pero falta el checksum; la regla exige superar ambos controles.",
        failed_checks=all_checks["failed_checks"],
        disagreement={"operations_reviewer": ops["recommendation"], "integrity_reviewer": integrity["recommendation"]},
        resolution_rule=case["peer_protocol"]["decision_rule"],
    )
    return trace


def run(case: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "execution": {
            "mode": "deterministic_simulation",
            "model_calls": 0,
            "network_requests": 0,
            "agents_are_functions_in_one_python_process": True,
            "case_id": case["case_id"],
        },
        "patterns": [
            coordinator_with_specialist(case),
            handoff_to_specialist(case),
            peer_review(case),
        ],
    }


def self_check(case: dict[str, Any], results: dict[str, Any]) -> None:
    patterns = {item["pattern_id"]: item for item in results["patterns"]}
    assert set(patterns) == {"coordinator_tool", "handoff", "peers"}
    assert all(item["final_response"]["recommendation"] == "HOLD" for item in patterns.values())
    assert patterns["coordinator_tool"]["final_response"]["owner"] == "coordinator"
    assert patterns["handoff"]["final_response"]["owner"] == "release_specialist"
    assert any(event["type"] == "control_transfer" for event in patterns["handoff"]["events"])
    peers = patterns["peers"]
    assert peers["final_response"]["owner"] == case["peer_protocol"]["closing_role"]
    assert peers["final_response"]["disagreement"] == {
        "operations_reviewer": "GO",
        "integrity_reviewer": "HOLD",
    }
    assert case["peer_protocol"]["preserve_dissent"] is True
    peer_messages = [event for event in peers["events"] if event["type"] == "message" and event["sender"].endswith("reviewer") and event["recipient"].endswith("reviewer")]
    assert len(peer_messages) == 2
    assert peers["final_response"]["evidence_ids"] == ["E1", "E2"]
    assert results["execution"]["model_calls"] == 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, default=CASE_PATH, help="Archivo JSON con la tarea sintética")
    parser.add_argument("--output", type=Path, default=RESULTS_PATH, help="Ruta del JSON de resultados")
    parser.add_argument("--self-check", action="store_true", help="Comprueba invariantes sin guardar resultados")
    args = parser.parse_args()

    case = load_case(args.case)
    results = run(case)
    self_check(case, results)
    if args.self_check:
        print("Self-check correcto: tres patrones, control, desacuerdo y evidencias verificados.")
    else:
        args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Resultados escritos en {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
