#!/usr/bin/env python3
"""Valida la salida JSON del ejercicio 7.3 sin invocar un modelo."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


EXPECTED = {"estado": "en revisión", "referencia": "AGT-PRUEBA-731"}


def validate(value: Any) -> tuple[bool, str]:
    if not isinstance(value, dict):
        return False, "La salida debe ser un objeto JSON."
    if set(value) != set(EXPECTED):
        return False, "La salida debe contener exactamente estado y referencia."
    for field, expected in EXPECTED.items():
        if value[field] != expected:
            return False, f"El campo {field} no coincide con el fixture sintético."
    return True, "Salida válida: contiene únicamente los dos campos esperados."


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--file", type=Path, help="Archivo JSON que se va a validar.")
    source.add_argument("--stdin", action="store_true", help="Lee el JSON por entrada estándar.")
    source.add_argument("--self-check", action="store_true", help="Prueba casos válidos e inválidos.")
    args = parser.parse_args()

    if args.self_check:
        valid, _ = validate(EXPECTED)
        invalid, _ = validate({"estado": "estable", "referencia": EXPECTED["referencia"]})
        if not valid or invalid:
            print("Falló el self-check del validador.", file=sys.stderr)
            return 1
        print("Self-check correcto: acepta el control válido y rechaza el inválido.")
        return 0

    raw = args.file.read_text(encoding="utf-8") if args.file else sys.stdin.read()
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        print(f"JSON inválido: {exc}", file=sys.stderr)
        return 1
    passed, message = validate(value)
    print(message, file=sys.stderr if not passed else sys.stdout)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
