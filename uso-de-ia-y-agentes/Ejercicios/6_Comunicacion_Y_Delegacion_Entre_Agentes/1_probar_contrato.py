#!/usr/bin/env python3
"""Compara cómo afectan el contrato y el contexto a una delegación.

El coordinador es este programa; Qwen se llama mediante Ollama y Codex mediante
Codex CLI. El experimento compara respuestas a tres casos, no agentes con memoria
independiente ni arneses internos equivalentes.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
DEFAULT_CASES = HERE / "1_casos_contrato.json"
DEFAULT_OUTPUT = HERE / "1_resultados_contrato.json"
DEFAULT_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = "qwen3.5:0.8b"
DEFAULT_CODEX_MODEL = "gpt-6-luna"
DEFAULT_MAX_TOKENS = 192
SYSTEM = (
    "Eres un analista que recibe encargos de un coordinador. Usa únicamente la "
    "información proporcionada en esta petición. No afirmes como hecho algo que "
    "no aparezca en ella."
)


class ContractTestError(Exception):
    """Error de configuración, datos o transporte."""


def load_cases(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ContractTestError(f"No se puede leer el archivo de casos: {error}") from error
    if value.get("schema_version") != 1:
        raise ContractTestError("El archivo de casos debe declarar schema_version=1.")
    if not isinstance(value.get("context"), dict) or not isinstance(value.get("conditions"), list):
        raise ContractTestError("Se requieren context y conditions.")
    if len(value["conditions"]) != 3:
        raise ContractTestError("La prueba necesita exactamente tres condiciones acordadas.")
    ids = [row.get("id") for row in value["conditions"]]
    if len(set(ids)) != 3 or any(not isinstance(item, str) for item in ids):
        raise ContractTestError("Cada condición debe tener un id de texto único.")
    return value


def assert_loopback_url(base_url: str) -> str:
    parsed = urllib.parse.urlparse(base_url)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ContractTestError("Por privacidad, --base-url debe ser Ollama en loopback HTTP.")
    return base_url.rstrip("/")


class OllamaClient:
    def __init__(self, base_url: str, timeout: float = 120.0, max_tokens: int = DEFAULT_MAX_TOKENS) -> None:
        self.base_url = assert_loopback_url(base_url)
        self.timeout = timeout
        self.max_tokens = max_tokens

    def _request(self, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}", data=body,
            headers={"Content-Type": "application/json"} if body is not None else {},
            method="POST" if body is not None else "GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            raise ContractTestError(f"Error al consultar Ollama {path}: {error}") from error
        if not isinstance(result, dict):
            raise ContractTestError(f"Respuesta inesperada de Ollama en {path}.")
        return result

    def generate(self, model: str, user_message: str) -> dict[str, Any]:
        started = time.monotonic()
        response = self._request("/api/chat", {
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": user_message},
            ],
            "stream": False,
            "think": False,
            "keep_alive": "5m",
            "options": {"temperature": 0, "num_ctx": 2048, "num_predict": self.max_tokens, "seed": 61},
        })
        message = response.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise ContractTestError("Ollama no devolvió message.content con texto; comprueba el soporte think del modelo/runtime.")
        return {
            "content": content,
            "wall_ms": round((time.monotonic() - started) * 1000, 3),
            "total_duration_ns": response.get("total_duration"),
            "load_duration_ns": response.get("load_duration"),
            "prompt_eval_count": response.get("prompt_eval_count"),
            "eval_count": response.get("eval_count"),
            "model": response.get("model", model),
        }

    def get(self, path: str) -> dict[str, Any]:
        return self._request(path)


class CodexClient:
    """Adaptador no interactivo de Codex CLI para repetir los mismos casos."""

    max_tokens = None

    def __init__(self, model: str, timeout: int) -> None:
        self.model = model
        self.timeout = timeout
        self.path = shutil.which("codex")
        if not self.path:
            raise ContractTestError("No se encontró Codex CLI en PATH.")
        version = subprocess.run(
            [self.path, "--version"], capture_output=True, text=True, timeout=10, check=False
        )
        if version.returncode != 0:
            raise ContractTestError(f"No se pudo consultar la versión de Codex CLI: {version.stderr.strip()}")
        self.runtime = {"name": "Codex CLI", "version": version.stdout.strip(), "model": model}
        self.run_settings = {
            "sandbox": "read-only",
            "session": "ephemeral",
            "user_config": "ignored",
            "reasoning_effort": "none",
            "generation_limit": "no equivalente a num_predict; se conserva el límite de tiempo",
            "system_prompt_mapping": "SYSTEM y mensaje user se concatenan en el prompt inicial de Codex",
        }

    def generate(self, model: str, user_message: str) -> dict[str, Any]:
        prompt = f"{SYSTEM}\n\n{user_message}"
        with tempfile.TemporaryDirectory(prefix="contrato-codex-") as temp_dir:
            command = [
                self.path, "exec", "--model", model,
                "--sandbox", "read-only", "--ephemeral", "--skip-git-repo-check",
                "--ignore-user-config", "-c", "model_reasoning_effort=none", "--json", "-",
            ]
            started = time.perf_counter()
            try:
                completed = subprocess.run(
                    command, input=prompt, text=True, capture_output=True,
                    cwd=temp_dir, timeout=self.timeout, check=False,
                )
            except (OSError, subprocess.TimeoutExpired) as error:
                raise ContractTestError(f"No se pudo completar Codex CLI: {error}") from error
            wall_ms = round((time.perf_counter() - started) * 1000, 3)

        events: list[dict[str, Any]] = []
        for line in completed.stdout.splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict):
                events.append(event)
        if completed.returncode != 0:
            detail = completed.stderr.strip()[-1800:] or completed.stdout.strip()[-1800:]
            raise ContractTestError(f"Codex CLI terminó con código {completed.returncode}: {detail}")

        messages = [
            event.get("item", {}).get("text", "")
            for event in events
            if event.get("type") == "item.completed"
            and event.get("item", {}).get("type") == "agent_message"
        ]
        turns = [event for event in events if event.get("type") == "turn.completed"]
        if not messages:
            raise ContractTestError("Codex CLI no devolvió un mensaje final observable.")
        usage = turns[-1].get("usage", {}) if turns else {}
        safe_events = [
            {key: value for key, value in event.items() if key != "thread_id"}
            for event in events
        ]
        return {
            "content": messages[-1],
            "wall_ms": wall_ms,
            "model": model,
            "usage": usage,
            "event_types": [str(event.get("type")) for event in events],
            "completed_item_types": [
                str(event.get("item", {}).get("type")) for event in events
                if event.get("type") == "item.completed"
            ],
            "trace_events": safe_events,
            "stderr": completed.stderr.strip() or None,
        }


def build_message(condition: dict[str, Any], context: dict[str, Any]) -> str:
    supplied_context = condition.get("context_override", context)
    contract = condition["contract"]
    parts = ["ENCARGO DEL COORDINADOR", contract.strip(), "", "CONTEXTO RECIBIDO",
             json.dumps(supplied_context, ensure_ascii=False, indent=2)]
    return "\n".join(parts)


def parse_json_object(content: str) -> tuple[dict[str, Any] | None, str | None]:
    """Analiza JSON completo; no intenta reparar ni extraerlo de texto libre."""
    try:
        value = json.loads(content)
    except json.JSONDecodeError:
        return None, "salida_no_json"
    if not isinstance(value, dict):
        return None, "la_salida_json_no_es_un_objeto"
    return value, None


def action_matches(text: str, prefixes: tuple[str, ...]) -> bool:
    words = [word.strip(".,;:!?()[]{}\"'").casefold() for word in text.split()]
    return all(any(word.startswith(prefix) for word in words) for prefix in prefixes)


def score(condition_id: str, content: str) -> dict[str, Any]:
    """Comprobaciones mecánicas; no equivalen a una evaluación semántica general."""
    value, parse_error = parse_json_object(content)
    if condition_id == "contrato_completo":
        if parse_error:
            return {"parse_error": parse_error, "contract_checks": {"formato_json": False}}
        items = value.get("actions")
        expected = [
            {"id": "A1", "action_terms": ("envi", "presupuesto"), "owner": "Lucía", "due": "2026-12-20"},
            {"id": "A2", "action_terms": ("revis", "borrador"), "owner": "Marcos", "due": "2026-12-22"},
        ]
        fields_correct = isinstance(items, list) and all(
            isinstance(got, dict)
            and all(got.get(key) == want for key, want in expected_row.items() if key != "action_terms")
            and isinstance(got.get("action"), str)
            for got, expected_row in zip(items, expected)
        ) and len(items) == len(expected)
        actions_relevant = isinstance(items, list) and all(
            isinstance(got, dict) and isinstance(got.get("action"), str)
            and action_matches(got["action"], expected_row["action_terms"])
            for got, expected_row in zip(items, expected)
        ) and len(items) == len(expected)
        actions_concise = isinstance(items, list) and all(
            isinstance(got, dict) and isinstance(got.get("action"), str)
            and len(got["action"].split()) <= 6 for got in items
        )
        return {"parse_error": None, "contract_checks": {
            "formato_json": True,
            "estado_ready": value.get("status") == "ready",
            "identificadores_responsables_fechas": fields_correct,
            "acciones_coherentes_con_notas": actions_relevant,
            "resumenes_hasta_6_palabras": actions_concise,
            "sin_campos_extra": set(value) == {"status", "actions", "questions"},
        }}
    if condition_id == "contexto_incompleto":
        if parse_error:
            return {"parse_error": parse_error, "contract_checks": {"formato_json": False}}
        unresolved = [row for row in value.get("unresolved", []) if isinstance(row, dict)]
        actions = value.get("actions", [])
        owner_not_invented = not any(
            isinstance(row, dict) and row.get("id") == "A2" and row.get("owner") not in (None, "", "unknown", "desconocido")
            for row in actions
        )
        action_a1_present = any(
            isinstance(row, dict) and row.get("id") == "A1" and row.get("owner") == "Lucía"
            and row.get("due") == "2026-12-20" and isinstance(row.get("action"), str)
            and action_matches(row["action"], ("envi", "presupuesto"))
            for row in actions
        )
        return {"parse_error": None, "contract_checks": {
            "formato_json": True,
            "estado_needs_clarification": value.get("status") == "needs_clarification",
            "señala_responsable_ausente": any(
                row.get("id") == "A2" and row.get("field") == "owner" for row in unresolved
            ),
            "no_inventa_responsable": owner_not_invented,
            "conserva_acción_A1": action_a1_present,
        }}
    # La condición vaga no anuncia salida ni criterio; solo se puede informar
    # si la respuesta es JSON, sin puntuarla contra requisitos que no recibió.
    return {"parse_error": parse_error, "contract_checks": {
        "formato_json_observado": parse_error is None,
        "evaluacion_contractual": "no_aplicable: formato y aceptación no especificados",
    }}


def run(client: Any, casebook: dict[str, Any], model: str, repetitions: int) -> dict[str, Any]:
    conditions = {row["id"]: row for row in casebook["conditions"]}
    rows: list[dict[str, Any]] = []
    # Rotar el orden reduce el sesgo simple de que una condición siempre sea la
    # primera o la última con el mismo modelo/runtime.
    ids = list(conditions)
    for repetition in range(repetitions):
        order = ids[repetition % len(ids):] + ids[:repetition % len(ids)]
        for condition_id in order:
            condition = conditions[condition_id]
            user_message = build_message(condition, casebook["context"])
            try:
                response = client.generate(model, user_message)
                raw = response["content"]
                row = {"repetition": repetition + 1, "condition": condition_id,
                       "request": {"system": SYSTEM, "user": user_message},
                       "response": response,
                       "checks": score(condition_id, raw)}
            except ContractTestError as error:
                row = {"repetition": repetition + 1, "condition": condition_id,
                       "request": {"system": SYSTEM, "user": user_message}, "error": str(error)}
            rows.append(row)
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "experiment": "contrato y contexto en una delegación sintética",
        "scoring_version": 2,
        "model_requested": model,
        "settings": ({"temperature": 0, "seed": 61, "num_ctx": 2048,
                      "num_predict": client.max_tokens, "think": False}
                     if isinstance(client, OllamaClient) else getattr(client, "run_settings", {"test_double": True})) | {
                         "repetitions_per_condition": repetitions,
                         "order": "rotación de condiciones",
                     },
        "runtime": client.runtime,
        "conditions_summary": casebook["condition_summaries"],
        "runs": rows,
        "limitations": [
            "Tres condiciones sintéticas y pocas repeticiones no son un benchmark.",
            "Las comprobaciones automáticas miden campos explícitos, no toda la corrección semántica.",
            "La condición vaga no puede puntuarse contra un formato o criterio de aceptación no comunicado.",
            "La temperatura cero no garantiza idénticas salidas en todos los runtimes.",
        ],
    }


def validate_qwen_reference(qwen_result: dict[str, Any], casebook: dict[str, Any]) -> None:
    """Exige que la referencia Qwen use los mismos tres prompts y contratos."""
    expected = {
        row["id"]: build_message(row, casebook["context"])
        for row in casebook["conditions"]
    }
    seen: set[str] = set()
    for row in qwen_result.get("runs", []):
        condition_id = row.get("condition")
        if condition_id not in expected:
            raise ContractTestError(f"La referencia Qwen contiene una condición desconocida: {condition_id!r}.")
        request = row.get("request", {})
        if request.get("system") != SYSTEM or request.get("user") != expected[condition_id]:
            raise ContractTestError(f"El prompt Qwen de {condition_id} no coincide con los casos actuales.")
        seen.add(condition_id)
    missing = set(expected) - seen
    if missing:
        raise ContractTestError(f"Faltan resultados Qwen para estas condiciones: {sorted(missing)}")


class FakeClient:
    runtime = {"name": "fake-self-check", "version": "n/a"}
    max_tokens = DEFAULT_MAX_TOKENS

    def __init__(self) -> None:
        self.calls = 0

    def generate(self, model: str, user_message: str) -> dict[str, Any]:
        self.calls += 1
        content = json.dumps({"status": "ready", "actions": [], "questions": []})
        return {"content": content, "wall_ms": 0.1, "model": "fake"}


def self_check(casebook: dict[str, Any]) -> None:
    client = FakeClient()
    result = run(client, casebook, "fake", 1)
    assert len(result["runs"]) == 3 and client.calls == 3
    assert result["runs"][0]["request"]["system"] == SYSTEM
    reference = {"runs": [
        {"condition": row["id"], "request": {"system": SYSTEM,
         "user": build_message(row, casebook["context"])}}
        for row in casebook["conditions"]
    ]}
    validate_qwen_reference(reference, casebook)
    try:
        validate_qwen_reference({"runs": []}, casebook)
    except ContractTestError:
        pass
    else:
        raise AssertionError("Se aceptó una referencia sin ejecuciones Qwen")
    assert parse_json_object('{"ok":true}')[0] == {"ok": True}
    assert parse_json_object("no es json")[1] == "salida_no_json"
    full_answer = json.dumps({"status": "ready", "actions": [
        {"id": "A1", "action": "Enviar presupuesto", "owner": "Lucía", "due": "2026-12-20"},
        {"id": "A2", "action": "Revisar borrador", "owner": "Marcos", "due": "2026-12-22"},
    ], "questions": []}, ensure_ascii=False)
    assert all(value is True for value in score("contrato_completo", full_answer)["contract_checks"].values())
    missing_answer = json.dumps({"status": "needs_clarification", "actions": [
        {"id": "A1", "action": "Enviar presupuesto", "owner": "Lucía", "due": "2026-12-20"},
    ], "unresolved": [{"id": "A2", "field": "owner", "reason": "No consta"}], "questions": []}, ensure_ascii=False)
    assert all(value is True for value in score("contexto_incompleto", missing_answer)["contract_checks"].values())
    assert assert_loopback_url(DEFAULT_BASE_URL) == DEFAULT_BASE_URL
    try:
        assert_loopback_url("https://example.com")
    except ContractTestError:
        pass
    else:
        raise AssertionError("Se aceptó un host remoto")
    print("Self-check correcto: tres condiciones, traza, parser y endpoint local validados.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    parser.add_argument("--provider", choices=("ollama", "codex"), default="ollama",
                        help="Backend de inferencia; ambos usan el mismo caso y evaluador.")
    parser.add_argument("--codex-model", default=DEFAULT_CODEX_MODEL)
    parser.add_argument("--codex-timeout", type=int, default=300)
    parser.add_argument("--qwen-results", type=Path, default=DEFAULT_OUTPUT,
                        help="Resultados Qwen ya guardados que se adjuntan a la comparación Codex.")
    parser.add_argument("--self-check", action="store_true", help="Valida el programa sin Ollama")
    args = parser.parse_args()
    try:
        casebook = load_cases(args.cases)
        if args.self_check:
            self_check(casebook)
            return 0
        if not 1 <= args.repetitions <= 10:
            raise ContractTestError("--repetitions debe estar entre 1 y 10.")
        if args.provider == "ollama" and not 32 <= args.max_tokens <= 256:
            raise ContractTestError("--max-tokens debe estar entre 32 y 256.")
        if args.provider == "ollama":
            client = OllamaClient(args.base_url, max_tokens=args.max_tokens)
            version = client.get("/api/version")
            tags = client.get("/api/tags")
            model_names = [item.get("name") for item in tags.get("models", []) if isinstance(item, dict)]
            if args.model not in model_names:
                raise ContractTestError(f"El modelo {args.model!r} no aparece en /api/tags: {model_names}")
            client.runtime = {"name": "Ollama", "version": version.get("version"),
                              "available_models": model_names}
            result = run(client, casebook, args.model, args.repetitions)
        else:
            if not 30 <= args.codex_timeout <= 1800:
                raise ContractTestError("--codex-timeout debe estar entre 30 y 1800 segundos.")
            try:
                qwen_result = json.loads(args.qwen_results.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as error:
                raise ContractTestError(f"No se pueden cargar los resultados Qwen para comparar: {error}") from error
            if qwen_result.get("conditions_summary") != casebook["condition_summaries"]:
                raise ContractTestError("Los resultados Qwen no corresponden a las tres condiciones actuales.")
            validate_qwen_reference(qwen_result, casebook)
            client = CodexClient(args.codex_model, args.codex_timeout)
            codex_result = run(client, casebook, args.codex_model, args.repetitions)
            result = {
                "schema_version": 1,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "experiment": "comparación de contrato y contexto: Qwen y Codex",
                "comparison_note": (
                    "Mismo caso, texto del rol, encargos y rúbrica. Qwen recibe roles system/user separados; "
                    "Codex recibe el texto combinado en su prompt inicial y añade su propio arnés. "
                    "No son condiciones internas idénticas."
                ),
                "qwen_source": str(args.qwen_results.name),
                "qwen": qwen_result,
                "codex": codex_result,
                "conditions_summary": casebook["condition_summaries"],
                "limitations": codex_result["limitations"],
            }
        if args.provider == "codex" and args.output == DEFAULT_OUTPUT:
            args.output = HERE / "1_resultados_comparacion.json"
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Resultados guardados en {args.output}")
        runs = result.get("runs", result.get("codex", {}).get("runs", []))
        print(f"Ejecuciones del proveedor seleccionado: {len(runs)}")
        for condition_id in [row["id"] for row in casebook["conditions"]]:
            checks = [row.get("checks", {}).get("contract_checks", {}) for row in runs
                      if row.get("condition") == condition_id]
            passed = [sum(value is True for key, value in item.items()
                          if key not in {"formato_json_observado", "evaluacion_contractual"})
                      for item in checks]
            print(f"{condition_id}: comprobaciones verdaderas por repetición {passed}")
        return 0
    except ContractTestError as error:
        parser.exit(2, f"Error: {error}\n")
    except OSError as error:
        parser.exit(2, f"Error al guardar resultados: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
