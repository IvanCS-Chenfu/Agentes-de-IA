#!/usr/bin/env python3
"""Servidor MCP de solo lectura para los artículos sintéticos del ejercicio."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations


HERE = Path(__file__).resolve().parent
DEFAULT_DATA = HERE / "1_articulos_sinteticos.json"
ARTICLE_ID = re.compile(r"^ART-[0-9]{3}$")
server = MCPServer("articulos-sinteticos", instructions="Consulta de solo lectura de artículos de demostración.")


def load_articles(path: Path) -> dict[str, dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("El conjunto de datos debe ser un objeto JSON.")
    return data


@server.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
def consultar_progreso_articulo(articulo_id: str) -> dict[str, Any]:
    """Devuelve el progreso de un artículo ficticio identificado como ART-123."""
    if not ARTICLE_ID.fullmatch(articulo_id):
        raise ToolError("articulo_id debe tener el formato ART-123.")
    articles = load_articles(DATA_PATH)
    article = articles.get(articulo_id)
    if article is None:
        raise ToolError("Artículo no encontrado.")
    total = article["palabras_totales"]
    written = article["palabras_escritas"]
    if not isinstance(total, int) or not isinstance(written, int) or written > total:
        raise ToolError("El registro contiene un progreso no válido.")
    return {
        "articulo_id": articulo_id,
        "titulo": article["titulo"],
        "palabras_totales": total,
        "palabras_escritas": written,
        "palabras_pendientes": total - written,
    }


DATA_PATH = DEFAULT_DATA


def main() -> None:
    global DATA_PATH
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="JSON sintético que leerá el servidor")
    args = parser.parse_args()
    DATA_PATH = args.data.resolve()
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
