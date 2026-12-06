"""Memoria a largo plazo · LoCoMo: ¿el agente encuentra el recuerdo que responde la pregunta?

Dataset: LoCoMo (snap-research/locomo), 10 conversaciones de ~20-30 sesiones entre dos personas,
con ~2 000 preguntas y, para cada una, los turnos de la conversación que la responden (evidencia).

Cada turno entra como un mensaje («Caroline: …»). Al final se hacen las preguntas y se mira si
algún recuerdo recuperado (top-k) viene de un turno de evidencia: **recall@k de evidencia**.
Es una medida de RECUPERACIÓN (no de redacción de la respuesta), sin LLM y reproducible.

Categorías de LoCoMo: 1 multi-salto · 2 temporal · 3 dominio abierto · 4 un salto.
La 5 (adversarial: preguntas sin respuesta) no tiene evidencia y no se usa aquí.

Variantes:
  A · memoria plana      guarda todos los turnos, búsqueda por similitud.
  C · organismo          órganos + sangre; sin grafo (activación propagada apagada).
  C · organismo + grafo  lo mismo, con el grafo de memoria (fase 2).
"""
from __future__ import annotations

import asyncio
import json
import sys
import time
from collections import defaultdict

from app.llm import LLM
from app.memoria.almacen import Almacen
from app.organismo import Organismo
from app.organos import cerebro as mod_cerebro
from app.sangre import Bus

from .descargar import LOCOMO

CATEGORIAS = {1: "multi_salto", 2: "temporal", 3: "dominio_abierto", 4: "un_salto"}
K = 5


def cargar() -> list[dict]:
    return json.loads(LOCOMO.read_text(encoding="utf-8"))


def turnos(muestra: dict) -> list[tuple[str, str]]:
    """[(dia_id, «Hablante: texto»)] en orden cronológico."""
    conv = muestra["conversation"]
    sesiones = sorted((int(k.split("_")[1]), k) for k in conv
                      if k.startswith("session_") and not k.endswith(("date_time", "summary")) and isinstance(conv[k], list))
    return [(t["dia_id"], f"{t['speaker']}: {t['text']}") for _, k in sesiones for t in conv[k]]


def nuevo_organismo(variante: str) -> Organismo:
    org = Organismo(Almacen(None), LLM(forzar_local=True), Bus(activo=False), paso=0, auto_sueno=False)
    if variante == "A":
        for o in ("higado", "ganglios", "rinones", "corazon"):
            org.organos[o].activo = False
        org.sangre.circulacion = False
        org.resolver_contradicciones = False
    return org


async def correr(muestra: dict, variante: str, peso_grafo: float) -> dict:
    org = nuevo_organismo(variante)
    de_turno: dict[str, str] = {}  # id de recuerdo → dia_id
    lista = turnos(muestra)
    for dia_id, texto in lista:
        res = await org.ingerir(texto, "usuario", "usuario")
        for x in res["resultados"]:
            if x["recuerdo"]:
                de_turno[x["recuerdo"]] = dia_id
    original = mod_cerebro.PESO_ASOCIACION
    mod_cerebro.PESO_ASOCIACION = peso_grafo
    try:
        aciertos, total = defaultdict(int), defaultdict(int)
        for q in muestra["qa"]:
            cat = CATEGORIAS.get(q.get("category"))
            evidencia = set(q.get("evidence") or [])
            if not cat or not evidencia:
                continue
            top, _ = org.cerebro.recuperar(q["question"], k=K)
            total[cat] += 1
            aciertos[cat] += any(de_turno.get(r.id) in evidencia for r, _ in top)
    finally:
        mod_cerebro.PESO_ASOCIACION = original
    return {"aciertos": dict(aciertos), "total": dict(total), "turnos": len(lista),
            "recuerdos_activos": len(org.almacen.todos(["sano"])), "tokens_memoria": org.almacen.tokens_activos()}


VARIANTES = {"A_memoria_plana": ("A", 0.0), "C_organismo": ("C", 0.0), "C_organismo_grafo": ("C", None)}


async def evaluar(n_conversaciones: int | None = None) -> dict:
    datos = cargar()[:n_conversaciones]
    t0 = time.perf_counter()
    salida = {}
    for nombre, (variante, peso) in VARIANTES.items():
        peso = mod_cerebro.PESO_ASOCIACION if peso is None else peso
        ac, tot = defaultdict(int), defaultdict(int)
        recuerdos = tokens = turnos_tot = 0
        for m in datos:
            r = await correr(m, variante, peso)
            for c, v in r["total"].items():
                tot[c] += v; ac[c] += r["aciertos"].get(c, 0)
            recuerdos += r["recuerdos_activos"]; tokens += r["tokens_memoria"]; turnos_tot += r["turnos"]
        salida[nombre] = {
            f"recall@{K}_pct": round(100 * sum(ac.values()) / sum(tot.values()), 1),
            "por_categoria_pct": {c: round(100 * ac[c] / tot[c], 1) for c in CATEGORIAS.values() if tot[c]},
            "recuerdos_activos": recuerdos, "tokens_memoria": tokens,
        }
    return {"dataset": "LoCoMo (locomo10)", "conversaciones": len(datos), "turnos": turnos_tot,
            "preguntas": sum(tot.values()), "k": K, "variantes": salida,
            "duracion_s": round(time.perf_counter() - t0, 1)}


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else None
    print(json.dumps(asyncio.run(evaluar(n)), ensure_ascii=False, indent=2))
