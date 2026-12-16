#!/usr/bin/env python3
"""Compara Qwen sin conexión MCP y con un servidor MCP local de solo lectura."""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

import anyio
from mcp import Client
from mcp.client.stdio import StdioServerParameters
HERE = Path(__file__).resolve().parent
SERVER = HERE / "2_servidor_mcp_articulos.py"
DATA = HERE / "1_articulos_sinteticos.json"
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
QUESTION = "¿Cuántas palabras quedan por escribir del artículo ART-104?"
MODEL_OPTIONS = {"temperature": 0, "num_ctx": 2048, "num_predict": 100}
TIMEOUT_SECONDS = 300
TOOL_NAME = "consultar_progreso_articulo"


def post_ollama(payload: dict[str, Any]) -> dict[str, Any]:
    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.loads(response.read().decode("utf-8"))


def assistant_message(response: dict[str, Any]) -> dict[str, Any]:
    message = response.get("message")
    if not isinstance(message, dict):
        raise ValueError("Ollama devolvió una respuesta sin message.")
    return message


def run_direct(model: str) -> dict[str, Any]:
    started = time.perf_counter()
    response = post_ollama({
        "model": model,
        "messages": [{"role": "user", "content": QUESTION}],
        "options": MODEL_OPTIONS,
        "think": False,
        "stream": False,
    })
    message = assistant_message(response)
    return {
        "answer": message.get("content", ""),
        "tool_calls": message.get("tool_calls", []),
        "prompt_eval_count": response.get("prompt_eval_count"),
        "eval_count": response.get("eval_count"),
        "total_duration_ns": response.get("total_duration"),
        "wall_seconds": round(time.perf_counter() - started, 3),
    }


def ollama_tool(tool: Any) -> dict[str, Any]:
    schema = tool.input_schema
    if not isinstance(schema, dict):
        raise ValueError(f"El servidor anunció un esquema no compatible para {tool.name}.")
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description or "",
            "parameters": schema,
        },
    }


def server_parameters() -> StdioServerParameters:
    return StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER), "--data", str(DATA)],
        cwd=str(HERE),
    )


async def inspect_server() -> dict[str, Any]:
    async with Client(server_parameters()) as client:
        listing = await client.list_tools()
        return {
            "protocol_version": client.protocol_version,
            "server_name": client.server_info.name if client.server_info else None,
            "capabilities": client.server_capabilities.model_dump(mode="json", exclude_none=True),
            "tools": [
                {"name": item.name, "description": item.description, "input_schema": item.input_schema}
                for item in listing.tools
            ],
        }


async def server_self_check() -> dict[str, Any]:
    async with Client(server_parameters()) as client:
        listed = await client.list_tools()
        names = [tool.name for tool in listed.tools]
        if names != [TOOL_NAME]:
            raise AssertionError(f"Se esperaba una sola herramienta; el servidor anunció {names!r}.")
        success = await client.call_tool(TOOL_NAME, {"articulo_id": "ART-104"})
        if success.is_error or success.structured_content.get("palabras_pendientes") != 270:
            raise AssertionError(f"Resultado inesperado para ART-104: {success!r}")
        zero = await client.call_tool(TOOL_NAME, {"articulo_id": "ART-205"})
        if zero.is_error or zero.structured_content.get("palabras_pendientes") != 0:
            raise AssertionError(f"Resultado inesperado para ART-205: {zero!r}")
        missing = await client.call_tool(TOOL_NAME, {"articulo_id": "ART-999"})
        malformed = await client.call_tool(TOOL_NAME, {"articulo_id": "../etc"})
        missing_argument = await client.call_tool(TOOL_NAME, {})
        wrong_type = await client.call_tool(TOOL_NAME, {"articulo_id": 104})
        unknown_tool = await client.call_tool("herramienta_inexistente", {})
        if not (
            missing.is_error
            and malformed.is_error
            and missing_argument.is_error
            and wrong_type.is_error
            and unknown_tool.is_error
        ):
            raise AssertionError("El servidor no rechazó algún identificador, argumento requerido o nombre inválido.")
        return {
            "protocol_version": client.protocol_version,
            "tools_discovered": names,
            "ART-104_pending": success.structured_content["palabras_pendientes"],
            "ART-205_pending": zero.structured_content["palabras_pendientes"],
            "missing_article_rejected": missing.is_error,
            "malformed_id_rejected": malformed.is_error,
            "missing_argument_rejected": missing_argument.is_error,
            "wrong_argument_type_rejected": wrong_type.is_error,
            "unknown_tool_rejected": unknown_tool.is_error,
        }


async def run_mcp_condition(model: str, allow_tool: bool) -> dict[str, Any]:
    trace: list[dict[str, Any]] = []
    started = time.perf_counter()
    async with Client(server_parameters()) as client:
        listing = await client.list_tools()
        tools = [ollama_tool(tool) for tool in listing.tools]
        if [item["function"]["name"] for item in tools] != [TOOL_NAME]:
            raise ValueError("La prueba solo admite la herramienta sintética esperada.")
        messages: list[dict[str, Any]] = [{"role": "user", "content": QUESTION}]
        first = post_ollama({
            "model": model,
            "messages": messages,
            "tools": tools,
            "options": MODEL_OPTIONS,
            "think": False,
            "stream": False,
        })
        assistant = assistant_message(first)
        calls = assistant.get("tool_calls") or []
        messages.append(assistant)
        tool_result: dict[str, Any] | None = None
        if calls:
            if len(calls) != 1:
                raise ValueError(f"La prueba limita la ejecución a una llamada; recibidas {len(calls)}.")
            function = calls[0].get("function", {})
            name = function.get("name")
            arguments = function.get("arguments")
            trace.append({"name": name, "arguments": arguments})
            if not allow_tool:
                tool_result = {"ok": False, "error": "permiso denegado por el usuario"}
            elif name != TOOL_NAME or not isinstance(arguments, dict):
                tool_result = {"ok": False, "error": "nombre o argumentos no válidos"}
            else:
                result = await client.call_tool(name, arguments)
                tool_result = {
                    "ok": not result.is_error,
                    "data": result.structured_content,
                    "error": "la herramienta informó un error" if result.is_error else None,
                }
            messages.append({
                "role": "tool",
                "tool_name": str(name),
                "content": json.dumps(tool_result, ensure_ascii=False),
            })
            final = post_ollama({
                "model": model,
                "messages": messages,
                "tools": tools,
                "options": MODEL_OPTIONS,
                "think": False,
                "stream": False,
            })
            final_message = assistant_message(final)
        else:
            final = first
            final_message = assistant
        return {
            "answer": final_message.get("content", ""),
            "tool_calls": trace,
            "tool_result": tool_result,
            "discovered_tool_names": [tool.name for tool in listing.tools],
            "protocol_version": client.protocol_version,
            "prompt_eval_count": final.get("prompt_eval_count"),
            "eval_count": final.get("eval_count"),
            "total_duration_ns": final.get("total_duration"),
            "model_requests": [
                {
                    "stage": "tool_selection",
                    "prompt_eval_count": first.get("prompt_eval_count"),
                    "eval_count": first.get("eval_count"),
                    "total_duration_ns": first.get("total_duration"),
                },
                {
                    "stage": "final_answer",
                    "prompt_eval_count": final.get("prompt_eval_count"),
                    "eval_count": final.get("eval_count"),
                    "total_duration_ns": final.get("total_duration"),
                },
            ],
            "wall_seconds": round(time.perf_counter() - started, 3),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="qwen3.5:9b")
    parser.add_argument("--output", type=Path, default=HERE / "2_resultados_mcp.json")
    parser.add_argument("--allow-tool", action="store_true", help="autoriza la llamada de solo lectura en esta prueba")
    parser.add_argument("--self-check", action="store_true", help="prueba el servidor sin llamar al modelo")
    parser.add_argument("--inspect", action="store_true", help="descubre y muestra el servidor sin llamar al modelo")
    args = parser.parse_args()
    if args.self_check:
        print(json.dumps(anyio.run(server_self_check), ensure_ascii=False, indent=2))
        return
    if args.inspect:
        print(json.dumps(anyio.run(inspect_server), ensure_ascii=False, indent=2))
        return
    if not args.allow_tool:
        parser.error("para ejecutar la comparación MCP debes conceder --allow-tool")
    result = {
        "exercise": "MCP local, solo lectura",
        "model": args.model,
        "question": QUESTION,
        "ollama_options": MODEL_OPTIONS,
        "mcp_sdk": "2.3.0",
        "baseline_without_mcp": run_direct(args.model),
        "qwen_with_mcp": anyio.run(run_mcp_condition, args.model, True),
        "limitations": [
            "Una tarea y una ejecución por condición; no es un benchmark.",
            "El arnés adapta el esquema descubierto por MCP al formato de tool calling de Ollama.",
            "La llamada MCP se permite solo con --allow-tool; el servidor no modifica datos.",
        ],
    }
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
