#!/usr/bin/env bash
set -Eeuo pipefail

readonly MODEL="qwen3.5:9b"
readonly OLLAMA_HOST="127.0.0.1:11434"
export OLLAMA_HOST

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT=""
MODEL_DIR=""
candidate="$SCRIPT_DIR"
while [[ "$candidate" != "/" ]]; do
    if [[ -d "$candidate/repo/modelos" && -d "$candidate/wiki" ]]; then
        # Workspace educativo completo: los recursos publicados están dentro de repo/.
        PROJECT_ROOT="$candidate"
        MODEL_DIR="$PROJECT_ROOT/repo/modelos/almacen"
        break
    fi
    if [[ -d "$candidate/modelos" && -d "$candidate/uso-de-ia-y-agentes" ]]; then
        # Clon independiente del repositorio GitHub: su raíz equivale a repo/.
        PROJECT_ROOT="$candidate"
        MODEL_DIR="$PROJECT_ROOT/modelos/almacen"
        break
    fi
    candidate="$(dirname -- "$candidate")"
done

if [[ -z "$PROJECT_ROOT" ]]; then
    printf 'No encuentro la raíz del proyecto ni la carpeta modelos/.\n' >&2
    exit 1
fi

SERVER_PID=""
SERVER_LOG=""

cleanup() {
    local exit_code=$?
    trap - EXIT

    if [[ -n "$SERVER_PID" ]] && kill -0 "$SERVER_PID" 2>/dev/null; then
        kill "$SERVER_PID" 2>/dev/null || true
        wait "$SERVER_PID" 2>/dev/null || true
    fi

    if [[ -n "$SERVER_LOG" ]]; then
        rm -f -- "$SERVER_LOG"
    fi

    exit "$exit_code"
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

if ! command -v ollama >/dev/null 2>&1; then
    printf 'No encuentro el comando «ollama». Instala Ollama y vuelve a ejecutar este script.\n' >&2
    printf 'Guía oficial: https://ollama.com/download/linux\n' >&2
    exit 127
fi

if [[ ! -t 0 || ! -t 1 ]]; then
    printf 'Este script abre una conversación interactiva; ejecútalo desde una terminal.\n' >&2
    exit 2
fi

if ! ollama list >/dev/null 2>&1; then
    mkdir -p -- "$MODEL_DIR"
    SERVER_LOG="$(mktemp "${TMPDIR:-/tmp}/agentes-de-ia-ollama.XXXXXX")"
    printf 'No hay un servidor Ollama activo. Inicio uno usando el almacén del proyecto:\n  %s\n' "$MODEL_DIR"
    OLLAMA_MODELS="$MODEL_DIR" ollama serve >"$SERVER_LOG" 2>&1 &
    SERVER_PID=$!

    server_ready=false
    for ((attempt = 1; attempt <= 45; attempt++)); do
        if ollama list >/dev/null 2>&1; then
            server_ready=true
            break
        fi
        if ! kill -0 "$SERVER_PID" 2>/dev/null; then
            break
        fi
        sleep 1
    done

    if [[ "$server_ready" != true ]]; then
        printf 'No pude iniciar Ollama. Registro del servidor:\n' >&2
        cat -- "$SERVER_LOG" >&2
        exit 1
    fi
    printf 'Servidor Ollama listo.\n'
else
    printf 'Usaré el servidor Ollama que ya está activo en %s.\n' "$OLLAMA_HOST"
fi

if ! ollama show "$MODEL" >/dev/null 2>&1; then
    printf 'El modelo %s no está descargado. Ocupa aproximadamente 6,6 GB.\n' "$MODEL"
    printf '¿Quieres descargarlo ahora? [s/N] '
    answer=""
    read -r answer </dev/tty
    case "$answer" in
        s|S|si|Si|SI|sí|Sí|SÍ|y|Y|yes|Yes|YES)
            ollama pull "$MODEL"
            ;;
        *)
            printf 'No se descargó el modelo. Puedes hacerlo después con: ollama pull %s\n' "$MODEL"
            exit 0
            ;;
    esac
fi

printf '\nAbriendo conversación interactiva con %s. Escribe /bye para salir.\n\n' "$MODEL"
ollama run "$MODEL"
