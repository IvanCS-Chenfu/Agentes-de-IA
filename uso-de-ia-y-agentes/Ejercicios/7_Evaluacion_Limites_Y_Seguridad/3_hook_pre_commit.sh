#!/bin/sh
# Plantilla de hook local: validar el artefacto staged antes del commit.
set -eu

repo_root=$(git rev-parse --show-toplevel)
validator="${AGENT_VALIDATOR:-$repo_root/tools/3_validar_artefacto.py}"
staged_path='resultado_agente.json'

if ! git diff --cached --quiet -- "$staged_path"; then
    if ! git show ":$staged_path" | python3 "$validator" --stdin; then
        echo "pre-commit: se cancela el commit porque el artefacto staged no es válido." >&2
        exit 1
    fi
fi
