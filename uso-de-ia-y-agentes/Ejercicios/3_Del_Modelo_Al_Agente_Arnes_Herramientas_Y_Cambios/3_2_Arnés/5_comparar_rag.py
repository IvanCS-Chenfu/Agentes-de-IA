#!/usr/bin/env python3
"""Compara Qwen sin evidencia, con fragmento manual y con recuperación TF-IDF.

La lectura del corpus requiere aprobación. Las tres llamadas usan la misma
pregunta, modelo, instrucciones y parámetros; solo cambia el contexto añadido.
"""
from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path
from typing import Any

from importlib.util import module_from_spec, spec_from_file_location

WORKSPACE = Path(__file__).resolve().parent
CORPUS_PATH = WORKSPACE / "5_corpus_rag.json"
MODEL = "qwen3.5:9b"
CHAT_URL = "http://127.0.0.1:11434/api/chat"
QUESTION = "¿Qué identificador interno tiene la señal de emergencia del taller de pruebas?"
EXPECTED = "ORQUIDEA-731"
MANUAL_EVIDENCE = "La señal de emergencia del taller de pruebas tiene el identificador interno ORQUIDEA-731. El color de la señal es violeta. Este dato pertenece a un escenario ficticio creado para la práctica."
SYSTEM = "Responde en español, solo con la información que se te proporciona. Si falta evidencia, di que no puedes determinarlo. No inventes datos."


def load_retriever():
    spec = spec_from_file_location("agente_qwen_3_5", WORKSPACE / "2_agente_qwen.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("no se pudo cargar el módulo del agente")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.retrieve_tfidf


def ask_read_permission() -> bool:
    print(f"Permiso requerido: leer {CORPUS_PATH.name}")
    try:
        answer = input("¿Autorizas esta lectura de la colección sintética? [s/N]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    return answer in {"s", "si", "sí", "y", "yes"}


def call_model(context: str | None) -> dict[str, Any]:
    user_content = QUESTION
    if context:
        user_content = f"Evidencia disponible (fragmento de una fuente sintética):\n{context}\n\nPregunta: {QUESTION}"
    payload = {
        "model": MODEL,
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user_content}],
        "stream": False,
        "think": False,
        "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 128},
    }
    request = urllib.request.Request(CHAT_URL, data=json.dumps(payload, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"}, method="POST")
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=300) as response:
        data = json.loads(response.read().decode())
    wall = time.perf_counter() - started
    message = data.get("message", {})
    answer = message.get("content", "")
    duration = data.get("total_duration")
    load_duration = data.get("load_duration")
    prompt_eval_duration = data.get("prompt_eval_duration")
    eval_duration = data.get("eval_duration")
    prompt_tokens = data.get("prompt_eval_count")
    generated_tokens = data.get("eval_count")
    return {
        "answer": answer,
        "correct": EXPECTED.lower() in answer.lower(),
        "wall_seconds": round(wall, 3),
        "ollama_total_seconds": round(duration / 1e9, 3) if isinstance(duration, (int, float)) else None,
        "load_seconds": round(load_duration / 1e9, 3) if isinstance(load_duration, (int, float)) else None,
        "prompt_eval_seconds": round(prompt_eval_duration / 1e9, 3) if isinstance(prompt_eval_duration, (int, float)) else None,
        "generation_seconds": round(eval_duration / 1e9, 3) if isinstance(eval_duration, (int, float)) else None,
        "prompt_eval_count": prompt_tokens,
        "eval_count": generated_tokens,
    }


def main() -> int:
    if not ask_read_permission():
        print("Lectura denegada; no se inicia la prueba.")
        return 2
    corpus = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    retrieve = load_retriever()
    indexed_at_start = time.perf_counter()
    retrieved = retrieve(corpus, QUESTION, top_k=2)
    retrieval_seconds = time.perf_counter() - indexed_at_start
    if not retrieved:
        raise RuntimeError("no se recuperó ningún fragmento para la pregunta de control")
    automatic_evidence = retrieved[0]["text"]

    conditions = [
        ("sin_evidencia", None),
        ("fragmento_manual", MANUAL_EVIDENCE),
        ("recuperacion_automatica_tfidf", automatic_evidence),
    ]
    results: dict[str, Any] = {
        "model": MODEL,
        "endpoint": "/api/chat local",
        "question": QUESTION,
        "expected_answer": EXPECTED,
        "temperature": 0,
        "num_ctx": 4096,
        "num_predict": 128,
        "retrieval_method": "TF-IDF léxico (prototipo pequeño; no embeddings)",
        "retrieval_seconds": round(retrieval_seconds, 6),
        "retrieval_top1_correct": EXPECTED in automatic_evidence,
        "retrieved": [{key: chunk[key] for key in ("id", "source", "score", "text")} for chunk in retrieved],
        "conditions": {},
        "caveat": "Una consulta y una ejecución por condición; resultado ilustrativo, no benchmark ni prueba estadística.",
    }
    for name, context in conditions:
        print(f"\n=== {name} ===", flush=True)
        result = call_model(context)
        results["conditions"][name] = result
        print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    output = WORKSPACE / "5_resultados_rag.json"
    output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nResultados guardados en {output.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
