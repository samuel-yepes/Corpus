"""Ejecuta la evaluación y guarda `evaluacion/resultados.json` y `evaluacion/RESULTADOS.md`."""
from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("MODO_LLM", "local")
os.environ.setdefault("DATABASE_URL", "memoria://")
os.environ.setdefault("PASO_SEG", "0")
os.environ.setdefault("EMBEDDINGS", "lexico")

from . import memoria, seguridad  # noqa: E402
from .tabla import a_markdown  # noqa: E402

AQUI = Path(__file__).resolve().parent


async def main(que: str) -> dict:
    previo = AQUI / "resultados.json"
    r = json.loads(previo.read_text(encoding="utf-8")) if previo.exists() else {}
    if que in ("todo", "es"):
        from . import es
        r["es"] = {"seguridad": await es.evaluar_seguridad(), "memoria": await es.evaluar_memoria(),
                   "cambios": await es.evaluar_cambios()}
    if que in ("todo", "seguridad"):
        r["seguridad"] = await seguridad.evaluar()
    if que in ("todo", "memoria"):
        r["memoria"] = await memoria.evaluar()
    r["configuracion"] = {"llm": "ninguno (modo local, reproducible)", "embeddings": os.environ["EMBEDDINGS"]}
    previo.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    (AQUI / "RESULTADOS.md").write_text(a_markdown(r), encoding="utf-8", newline="\n")
    return r


if __name__ == "__main__":
    print(a_markdown(asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "todo"))))
