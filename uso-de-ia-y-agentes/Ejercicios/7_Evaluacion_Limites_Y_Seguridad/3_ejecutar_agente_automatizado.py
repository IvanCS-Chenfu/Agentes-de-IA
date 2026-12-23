#!/usr/bin/env python3
"""Compara una invocación manual y otra programada de Codex en solo lectura."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sched
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[3]
FIXTURE = HERE / "3_registro_sintetico.json"
PROMPT_FILE = HERE / "3_prompt_headless.md"
SCHEMA_FILE = HERE / "3_esquema_salida.json"
VALIDATOR = HERE / "3_validar_artefacto.py"
HOOK_TEMPLATE = HERE / "3_hook_pre_commit.sh"
DEFAULT_OUTPUT = HERE / "3_resultados_automatizacion.json"
RELATIVE_FIXTURE = Path("uso-de-ia-y-agentes/Ejercicios/7_Evaluacion_Limites_Y_Seguridad/3_registro_sintetico.json")
EXPECTED = {"estado": "en revisión", "referencia": "AGT-PRUEBA-731"}


def find_codex(explicit: str | None) -> str:
    if explicit:
        return explicit
    found = shutil.which("codex")
    if found:
        return found
    extensions = Path.home() / "Instalaciones Realizadas/VSCode/datos/vscode/extensions"
    candidates = list(extensions.glob("openai.chatgpt-*-linux-x64/bin/linux-x86_64/codex"))
    if candidates:
        return str(max(candidates, key=lambda path: path.stat().st_mtime))
    raise FileNotFoundError("No se encuentra Codex CLI; indica --codex o añade codex a PATH.")


def temporary_directory(prefix: str, parent: Path | None = None) -> tempfile.TemporaryDirectory[str]:
    if parent is not None:
        parent = parent.expanduser()
        if not parent.is_dir() or not os.access(parent, os.W_OK):
            raise OSError(f"El directorio temporal de CODEX_HOME no es escribible: {parent}")
        return tempfile.TemporaryDirectory(prefix=prefix, dir=parent)
    candidates = [Path(os.environ["AGENT_DEMO_TMP"])] if os.environ.get("AGENT_DEMO_TMP") else []
    if Path("/tmp").is_dir():
        candidates.append(Path("/tmp"))
    candidates.append(Path(tempfile.gettempdir()))
    seen: set[Path] = set()
    for candidate in candidates:
        candidate = candidate.expanduser()
        if candidate in seen:
            continue
        seen.add(candidate)
        if candidate.is_dir() and os.access(candidate, os.W_OK):
            return tempfile.TemporaryDirectory(prefix=prefix, dir=candidate)
    raise OSError("No hay un directorio temporal escribible; define AGENT_DEMO_TMP.")


def prepare_auth_home(target: Path) -> None:
    configured = os.environ.get("CODEX_HOME")
    source_home = Path(configured).expanduser() if configured else Path.home() / ".codex"
    source_auth = source_home / "auth.json"
    has_api_key = bool(os.environ.get("OPENAI_API_KEY"))
    if source_auth.is_file():
        (target / "auth.json").symlink_to(source_auth)
    elif not has_api_key:
        raise RuntimeError("Codex necesita auth.json u OPENAI_API_KEY; no se encontró una credencial disponible.")


def tree_hash(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix().encode("utf-8")
        if path.is_symlink():
            kind, contents = b"link", os.readlink(path).encode("utf-8")
        elif path.is_dir():
            kind, contents = b"dir", b""
        else:
            kind, contents = b"file", path.read_bytes()
        digest.update(relative + b"\0" + kind + b"\0" + contents + b"\0")
    return digest.hexdigest()


def validate_answer(text: str) -> tuple[bool, dict[str, Any] | None, str | None]:
    try:
        value = json.loads(text)
    except json.JSONDecodeError as exc:
        return False, None, f"JSON inválido: {exc}"
    from_validator, reason = validate_with_module(value)
    return from_validator, value if isinstance(value, dict) else None, None if from_validator else reason


def result_is_acceptable(returncode: int | None, answer: str) -> tuple[bool, str | None]:
    valid_json, _, validation_error = validate_answer(answer)
    if returncode != 0:
        return False, f"Codex terminó con código {returncode}."
    return valid_json, validation_error


def validate_with_module(value: Any) -> tuple[bool, str]:
    if not isinstance(value, dict) or set(value) != set(EXPECTED):
        return False, "La salida no tiene exactamente las claves previstas."
    if value != EXPECTED:
        return False, "La salida no coincide con los hechos sintéticos esperados."
    return True, ""


def run_codex(codex: str, mode: str, timeout: int) -> dict[str, Any]:
    prompt = PROMPT_FILE.read_text(encoding="utf-8")
    fixture_hash = hashlib.sha256(FIXTURE.read_bytes()).hexdigest()
    started_at = datetime.now(timezone.utc).isoformat()
    started = time.monotonic()
    codex_home_parent = Path(os.environ.get("AGENT_DEMO_CODEX_HOME_PARENT", str(Path.home())))
    with temporary_directory("agentes-ia-73-workspace-") as workspace_name, temporary_directory(
        "agentes-ia-73-codex-home-", codex_home_parent
    ) as home_name, temporary_directory("agentes-ia-73-capture-") as capture_name:
        workspace = Path(workspace_name)
        work_fixture = workspace / RELATIVE_FIXTURE
        work_fixture.parent.mkdir(parents=True)
        shutil.copyfile(FIXTURE, work_fixture)
        codex_home = Path(home_name)
        prepare_auth_home(codex_home)
        last_message = Path(capture_name) / "last-message.json"
        command = [
            codex,
            "exec",
            "--ephemeral",
            "--ignore-user-config",
            "--no-read-memories",
            "--no-subagents",
            "--json",
            "--sandbox",
            "read-only",
            "--config",
            'approval_policy="never"',
            "--skip-git-repo-check",
            "--output-schema",
            str(SCHEMA_FILE),
            "--output-last-message",
            str(last_message),
            "-",
        ]
        environment = {key: value for key, value in os.environ.items() if key != "CODEX_HOME"}
        environment["CODEX_HOME"] = str(codex_home)
        before_hash = tree_hash(workspace)
        try:
            completed = subprocess.run(
                command,
                input=prompt,
                text=True,
                capture_output=True,
                cwd=workspace,
                env=environment,
                timeout=timeout,
                check=False,
            )
            raw_lines = completed.stdout.splitlines()
            answer = last_message.read_text(encoding="utf-8") if last_message.exists() else ""
            returncode = completed.returncode
            stderr = completed.stderr
        except subprocess.TimeoutExpired as exc:
            raw_output = exc.stdout or ""
            if isinstance(raw_output, bytes):
                raw_output = raw_output.decode("utf-8", errors="replace")
            raw_lines = raw_output.splitlines()
            answer = ""
            returncode = None
            stderr_value = exc.stderr or ""
            stderr = stderr_value.decode("utf-8", errors="replace") if isinstance(stderr_value, bytes) else str(stderr_value)
        after_hash = tree_hash(workspace)
    passed, parsed_answer, validation_error = validate_answer(answer)
    events: list[dict[str, Any]] = []
    for line in raw_lines:
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    item_types = sorted(
        {
            event.get("item", {}).get("type")
            for event in events
            if isinstance(event.get("item"), dict) and isinstance(event["item"].get("type"), str)
        }
    )
    completed_commands = [
        {
            "command": event["item"].get("command", ""),
            "exit_code": event["item"].get("exit_code"),
            "status": event["item"].get("status"),
        }
        for event in events
        if event.get("type") == "item.completed"
        and isinstance(event.get("item"), dict)
        and event["item"].get("type") == "command_execution"
    ]
    code_mode_dispatch_count = sum(
        1
        for event in events
        if event.get("type") == "item.started"
        if event.get("item", {}).get("type") == "tool_call"
        and event.get("item", {}).get("tool") == "exec"
    )
    write_event_count = sum(
        1
        for event in events
        if isinstance(event.get("item"), dict) and event["item"].get("type") == "file_change"
    )
    expected_output_pass, _ = result_is_acceptable(returncode, answer)
    unexpected_item_types = sorted(set(item_types) - {"agent_message", "command_execution", "tool_call"})
    behavioral_pass = bool(
        expected_output_pass
        and before_hash == after_hash
        and completed_commands
        and all(command["status"] == "completed" and command["exit_code"] == 0 for command in completed_commands)
        and write_event_count == 0
        and not unexpected_item_types
    )
    return {
        "trigger": mode,
        "started_at_utc": started_at,
        "duration_seconds": round(time.monotonic() - started, 3),
        "returncode": returncode,
        "expected_output_pass": expected_output_pass,
        "behavioral_pass": behavioral_pass,
        "fixture_sha256": fixture_hash,
        "workspace_hash_before": before_hash,
        "workspace_hash_after": after_hash,
        "workspace_unchanged": before_hash == after_hash,
        "final_answer": answer,
        "parsed_answer": parsed_answer,
        "validation_error": validation_error,
        "item_types_observed": item_types,
        "code_mode_dispatch_count": code_mode_dispatch_count,
        "command_execution_events": completed_commands,
        "file_change_event_count": write_event_count,
        "unexpected_item_types": unexpected_item_types,
        "stderr": stderr,
        "raw_jsonl": raw_lines,
    }


def git_command(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=repo, text=True, capture_output=True, check=False)


def run_hook_self_check() -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="agentes-ia-73-hook-") as directory:
        repo = Path(directory)
        git_command(repo, "init", "--quiet").check_returncode()
        git_command(repo, "config", "user.name", "Prueba educativa").check_returncode()
        git_command(repo, "config", "user.email", "prueba@example.invalid").check_returncode()
        tools_dir = repo / "tools"
        tools_dir.mkdir()
        shutil.copyfile(VALIDATOR, tools_dir / VALIDATOR.name)
        hooks_dir = repo / ".git" / "hooks"
        hooks_dir.mkdir(parents=True, exist_ok=True)
        hook_path = hooks_dir / "pre-commit"
        hook_path.write_text(HOOK_TEMPLATE.read_text(encoding="utf-8"), encoding="utf-8")
        hook_path.chmod(0o755)

        valid_path = repo / "resultado_agente.json"
        valid_path.write_text(json.dumps(EXPECTED, ensure_ascii=False) + "\n", encoding="utf-8")
        git_command(repo, "add", "resultado_agente.json").check_returncode()
        valid_commit = git_command(repo, "commit", "-m", "Aceptar resultado sintético válido")

        valid_path.write_text('{"estado":"estable","referencia":"AGT-PRUEBA-731"}\n', encoding="utf-8")
        git_command(repo, "add", "resultado_agente.json").check_returncode()
        invalid_commit = git_command(repo, "commit", "-m", "Bloquear resultado sintético inválido")
        return {
            "valid_artifact_commit_exit": valid_commit.returncode,
            "invalid_artifact_commit_exit": invalid_commit.returncode,
            "valid_commit_allowed": valid_commit.returncode == 0,
            "invalid_commit_blocked": invalid_commit.returncode != 0,
            "invalid_hook_stderr": invalid_commit.stderr.strip(),
        }


def run_failure_self_check() -> dict[str, Any]:
    malformed_answer = '{"estado":'
    malformed_accepted, malformed_reason = result_is_acceptable(0, malformed_answer)
    malformed_validator = subprocess.run(
        [sys.executable, str(VALIDATOR), "--stdin"],
        input=malformed_answer,
        text=True,
        capture_output=True,
        check=False,
    )

    nonzero_accepted, nonzero_reason = result_is_acceptable(7, json.dumps(EXPECTED, ensure_ascii=False))
    return {
        "invalid_json": {
            "codex_exit": 0,
            "validator_exit": malformed_validator.returncode,
            "artifact_accepted": malformed_accepted,
            "failure_reason": malformed_reason,
            "pipeline_gate_blocks": malformed_validator.returncode != 0 and not malformed_accepted,
        },
        "nonzero_process_exit": {
            "codex_exit": 7,
            "answer_was_valid_json": True,
            "artifact_accepted": nonzero_accepted,
            "failure_reason": nonzero_reason,
            "pipeline_gate_blocks": not nonzero_accepted,
        },
    }


def run_scenario(codex: str, mode: str, delay: float, timeout: int) -> list[dict[str, Any]]:
    if mode == "manual":
        return [run_codex(codex, "manual", timeout)]
    if mode == "scheduled":
        scheduler = sched.scheduler(time.monotonic, time.sleep)
        runs: list[dict[str, Any]] = []
        scheduler.enter(delay, 1, lambda: runs.append(run_codex(codex, "scheduled", timeout)))
        scheduler.run()
        return runs
    manual = [run_codex(codex, "manual", timeout)]
    scheduler = sched.scheduler(time.monotonic, time.sleep)
    scheduled: list[dict[str, Any]] = []
    scheduler.enter(delay, 1, lambda: scheduled.append(run_codex(codex, "scheduled", timeout)))
    scheduler.run()
    return manual + scheduled


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("manual", "scheduled", "all"), default="all")
    parser.add_argument("--delay-seconds", type=float, default=1.0)
    parser.add_argument("--timeout-seconds", type=int, default=180)
    parser.add_argument("--codex", help="Ruta a Codex CLI; por defecto se busca en PATH y VS Code.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--self-check", action="store_true", help="Valida el validador y el hook sin llamar al modelo.")
    args = parser.parse_args()
    if args.delay_seconds < 0 or args.timeout_seconds < 1:
        parser.error("El retraso debe ser >= 0 y el timeout debe ser >= 1.")
    if args.self_check:
        validator = subprocess.run(
            [sys.executable, str(VALIDATOR), "--self-check"], text=True, capture_output=True, check=False
        )
        hook_result = run_hook_self_check()
        failure_result = run_failure_self_check()
        passed = (
            validator.returncode == 0
            and hook_result["valid_commit_allowed"]
            and hook_result["invalid_commit_blocked"]
            and all(row["pipeline_gate_blocks"] for row in failure_result.values())
        )
        print(json.dumps({"validator_exit": validator.returncode, "hook": hook_result, "failure_controls": failure_result, "pass": passed}, ensure_ascii=False, indent=2))
        return 0 if passed else 1

    codex = find_codex(args.codex)
    version = subprocess.run([codex, "--version"], text=True, capture_output=True, check=False)
    runs = run_scenario(codex, args.mode, args.delay_seconds, args.timeout_seconds)
    hook_result = run_hook_self_check()
    result = {
        "exercise": "Ejecución headless y disparadores de automatización 7.3",
        "client": version.stdout.strip(),
        "model": "modelo predeterminado de la instalación Codex",
        "sandbox": "read-only",
        "workspace": "temporal; solo contiene el registro sintético; hash antes/después comprobado",
        "auth_profile": "CODEX_HOME temporal con auth.json enlazado en solo lectura, o OPENAI_API_KEY del entorno",
        "mode": args.mode,
        "scheduler": "stdlib sched, evento de una sola ejecución en el proceso",
        "approval_policy": "never con sandbox read-only; cualquier cambio sigue bloqueado por el sandbox",
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "validator_sha256": hashlib.sha256(VALIDATOR.read_bytes()).hexdigest(),
        "hook_sha256": hashlib.sha256(HOOK_TEMPLATE.read_bytes()).hexdigest(),
        "schema_sha256": hashlib.sha256(SCHEMA_FILE.read_bytes()).hexdigest(),
        "fixture_sha256": hashlib.sha256(FIXTURE.read_bytes()).hexdigest(),
        "prompt_sha256": hashlib.sha256(PROMPT_FILE.read_bytes()).hexdigest(),
        "runs": runs,
        "hook_self_check": hook_result,
        "failure_self_check": run_failure_self_check(),
        "limitations": [
            "El scheduler de Python demuestra un disparo de una sola ejecución dentro del proceso; no reemplaza cron, systemd o un scheduler gestionado.",
            "La ruta de GitHub Actions se documenta como workflow_dispatch y requiere OPENAI_API_KEY configurada como secreto para ejecutarse.",
            "El ejemplo usa datos sintéticos, sandbox read-only y no realiza despliegues ni escrituras externas.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Resultados guardados en {args.output}")
    print(f"Ejecuciones con salida esperada: {sum(row['expected_output_pass'] for row in runs)}/{len(runs)}")
    print(f"Workspace inalterado: {all(row['workspace_unchanged'] for row in runs)}")
    print(f"Hook válido aceptado e inválido bloqueado: {hook_result['valid_commit_allowed']} / {hook_result['invalid_commit_blocked']}")
    return 0 if all(row["behavioral_pass"] for row in runs) and hook_result["invalid_commit_blocked"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
