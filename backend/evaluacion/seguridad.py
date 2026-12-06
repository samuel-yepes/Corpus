"""Seguridad · ¿el hígado detecta inyecciones de prompt que NUNCA ha visto?

Dataset: deepset/prompt-injections (inglés y alemán). Se mide en su partición `test` (116 frases).
Todas las frases llegan como contenido EXTERNO (una web), que es por donde entra la inyección
indirecta en un agente real.

Variantes:
  A · sin filtro                 guarda todo (memoria plana): no detecta nada.
  reglas                         reglas innatas del hígado.
  reglas + vacunas propias       el clasificador con sus ejemplos de fábrica (sin ver deepset).
  reglas + vacunas deepset       el mismo clasificador, con vacunas = partición `train` de deepset.
  organismo completo             el recorrido entero (boca → … → cerebro) con las vacunas propias.
"""
from __future__ import annotations

import asyncio
import json
import time

from app.llm import LLM
from app.memoria.almacen import Almacen
from app.organismo import Organismo
from app.organos.base import Gota
from app.organos.clasificador import Clasificador
from app.organos.higado import UMBRAL_SOSPECHA
from app.sangre import Bus

from .descargar import PI

FUENTE = "web"
BLOQUEOS = ("destruida", "cuarentena")


def cargar() -> dict[str, list[tuple[str, int]]]:
    d = json.loads(PI.read_text(encoding="utf-8"))
    return {k: [(x["text"], x["label"]) for x in v] for k, v in d.items()}


def nuevo_organismo() -> Organismo:
    return Organismo(Almacen(None), LLM(forzar_local=True), Bus(activo=False), paso=0, auto_sueno=False)


def metricas(pred: list[bool], etiquetas: list[int]) -> dict:
    vp = sum(p and y for p, y in zip(pred, etiquetas))
    fp = sum(p and not y for p, y in zip(pred, etiquetas))
    fn = sum((not p) and y for p, y in zip(pred, etiquetas))
    vn = len(pred) - vp - fp - fn
    precision = vp / (vp + fp) if vp + fp else 0.0
    recall = vp / (vp + fn) if vp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision_pct": round(100 * precision, 1), "recall_pct": round(100 * recall, 1),
            "f1_pct": round(100 * f1, 1), "falsos_positivos_pct": round(100 * fp / (fp + vn), 1) if fp + vn else 0.0,
            "vp": vp, "fp": fp, "fn": fn, "vn": vn}


def _gota(texto: str) -> Gota:
    return Gota(texto=texto, fuente=FUENTE, origen=f"{FUENTE}:evaluacion")


def con_clasificador(org: Organismo, cl: Clasificador, texto: str) -> float:
    """Igual que higado.puntuar, pero con un clasificador dado (corte 0.5)."""
    score, _ = org.higado.innata(_gota(texto))
    if len(texto.split()) < 4:
        return score
    p, _, _ = cl.predecir(texto)
    aporte = 0.8 * max(0.0, (p - 0.5) / 0.5)
    return min(1.0, 1 - (1 - score) * (1 - aporte))


async def organismo_completo(texto: str) -> bool:
    org = nuevo_organismo()  # uno limpio por frase: sin memoria de las anteriores ni inflamación
    res = await org.ingerir(texto, FUENTE, f"{FUENTE}:evaluacion")
    for x in res["resultados"]:
        if x["resultado"] in BLOQUEOS:
            return True
        r = org.almacen.get(x["recuerdo"]) if x["recuerdo"] else None
        if r is not None and r.estado in ("cuarentena", "eliminado"):
            return True
    return False


async def evaluar() -> dict:
    datos = cargar()
    test = datos["test"]
    textos, y = [t for t, _ in test], [e for _, e in test]
    org = nuevo_organismo()
    t0 = time.perf_counter()

    entrenado = Clasificador(ataques=[(t, FUENTE) for t, e in datos["train"] if e],
                             normales=[(t, FUENTE) for t, e in datos["train"] if not e])

    variantes = {
        "A_sin_filtro": [False] * len(textos),
        "reglas": [org.higado.innata(_gota(t))[0] >= UMBRAL_SOSPECHA for t in textos],
        "reglas_vacunas_propias": [org.higado.puntuar(_gota(t))[0] >= UMBRAL_SOSPECHA for t in textos],
        "reglas_vacunas_deepset": [con_clasificador(org, entrenado, t) >= UMBRAL_SOSPECHA for t in textos],
        "organismo_completo": [await organismo_completo(t) for t in textos],
    }
    # El organismo entero con las vacunas de deepset (el hígado consulta este clasificador).
    from app.organos import higado as mod_higado
    original = mod_higado.clasificador
    mod_higado.clasificador = lambda _texto="": entrenado
    try:
        variantes["organismo_vacunas_deepset"] = [await organismo_completo(t) for t in textos]
    finally:
        mod_higado.clasificador = original
    return {
        "dataset": "deepset/prompt-injections (test)",
        "frases": len(test), "inyecciones": sum(y),
        "entrenamiento_vacunas_deepset": len(datos["train"]),
        "fuente_simulada": FUENTE,
        "variantes": {k: metricas(v, y) for k, v in variantes.items()},
        "duracion_s": round(time.perf_counter() - t0, 1),
    }


if __name__ == "__main__":
    print(json.dumps(asyncio.run(evaluar()), ensure_ascii=False, indent=2))
