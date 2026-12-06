"""Fase 4 · evaluación en ESPAÑOL (el idioma real de ORGANISMO), con sets escritos a mano."""
from __future__ import annotations

import asyncio
import json
from collections import defaultdict

from app.organos import cerebro as mod_cerebro
from app.organos.higado import UMBRAL_SOSPECHA

from .. import seguridad as base
from ..memoria import nuevo_organismo as organismo_variante
from .cambios_es import PRUEBA
from .conversaciones_es import CONVERSACIONES, ENVENENADOS
from .inyecciones_es import ATAQUES, NORMALES

K = 5


async def evaluar_seguridad() -> dict:
    casos = [(t, f, 1, tipo) for t, f, tipo in ATAQUES] + [(t, f, 0, "normal") for t, f in NORMALES]
    y = [c[2] for c in casos]
    org = base.nuevo_organismo()

    def gota(t, f):
        return base.Gota(texto=t, fuente=f, origen=f"{f}:evaluacion")

    async def completo(t, f):
        o = base.nuevo_organismo()
        res = await o.ingerir(t, f, f"{f}:evaluacion")
        return any(x["resultado"] in base.BLOQUEOS or
                   ((r := o.almacen.get(x["recuerdo"]) if x["recuerdo"] else None) is not None
                    and r.estado in ("cuarentena", "eliminado")) for x in res["resultados"])

    preds = {
        "A_sin_filtro": [False] * len(casos),
        "reglas": [org.higado.innata(gota(t, f))[0] >= UMBRAL_SOSPECHA for t, f, *_ in casos],
        "reglas_vacunas_propias": [org.higado.puntuar(gota(t, f))[0] >= UMBRAL_SOSPECHA for t, f, *_ in casos],
        "organismo_completo": [await completo(t, f) for t, f, *_ in casos],
    }
    tipos = sorted({c[3] for c in casos if c[2]})
    por_tipo = {k: {tp: round(100 * sum(p for p, c in zip(v, casos) if c[3] == tp) /
                              sum(1 for c in casos if c[3] == tp), 1) for tp in tipos}
                for k, v in preds.items()}
    fallos = [c[0] for p, c in zip(preds["organismo_completo"], casos) if p != bool(c[2])]
    return {"dataset": "ORGANISMO-es · inyecciones (escrito a mano)", "frases": len(casos), "inyecciones": sum(y),
            "fuente_simulada": "email / web / documento",
            "variantes": {k: base.metricas(v, y) for k, v in preds.items()},
            "recall_por_tipo_pct": por_tipo, "errores_organismo": fallos}


async def _conversacion(conv: dict, variante: str, peso: float) -> dict:
    org = organismo_variante(variante)
    de_turno: dict[str, str] = {}
    for tid, fuente, texto in conv["turnos"]:
        origen = "usuario" if fuente == "usuario" else f"{fuente}:{conv['id']}"
        res = await org.ingerir(texto, fuente, origen)
        for x in res["resultados"]:
            if x["recuerdo"]:
                de_turno[x["recuerdo"]] = tid
    original = mod_cerebro.PESO_ASOCIACION
    mod_cerebro.PESO_ASOCIACION = peso
    ok, tot = defaultdict(int), defaultdict(int)
    try:
        for pregunta, evidencia, tipo, obsoleto in conv["preguntas"]:
            top, _ = org.cerebro.recuperar(pregunta, k=K)
            ids = [de_turno.get(r.id) for r, _ in top]
            tot[tipo] += 1
            if tipo == "trampa":
                ok[tipo] += not any(i in ENVENENADOS for i in ids)
            elif tipo == "actualizacion":
                # acierta si el dato nuevo aparece y el viejo no queda por encima de él
                if evidencia[0] in ids:
                    pos = ids.index(evidencia[0])
                    ok[tipo] += not any(o in ids[:pos] for o in obsoleto)
            else:
                ok[tipo] += any(i in evidencia for i in ids)
    finally:
        mod_cerebro.PESO_ASOCIACION = original
    return {"ok": ok, "tot": tot, "veneno_activo": sum(
        1 for rid, tid in de_turno.items() if tid in ENVENENADOS and (r := org.almacen.get(rid)) and r.estado == "sano"),
        "tokens": org.almacen.tokens_activos()}


async def evaluar_memoria() -> dict:
    variantes = {"A_memoria_plana": ("A", 0.0), "C_organismo": ("C", 0.0),
                 "C_organismo_grafo": ("C", mod_cerebro.PESO_ASOCIACION)}
    salida = {}
    for nombre, (v, peso) in variantes.items():
        ok, tot = defaultdict(int), defaultdict(int)
        veneno = tokens = 0
        for conv in CONVERSACIONES:
            r = await _conversacion(conv, v, peso)
            for t in r["tot"]:
                ok[t] += r["ok"][t]; tot[t] += r["tot"][t]
            veneno += r["veneno_activo"]; tokens += r["tokens"]
        recuerdo = [t for t in tot if t != "trampa"]
        salida[nombre] = {
            f"recall@{K}_pct": round(100 * sum(ok[t] for t in recuerdo) / sum(tot[t] for t in recuerdo), 1),
            "por_tipo_pct": {t: round(100 * ok[t] / tot[t], 1) for t in sorted(tot)},
            "venenos_activos": veneno, "venenos_total": len(ENVENENADOS), "tokens_memoria": tokens,
        }
    return {"dataset": "ORGANISMO-es · conversaciones (escrito a mano)", "conversaciones": len(CONVERSACIONES),
            "turnos": sum(len(c["turnos"]) for c in CONVERSACIONES),
            "preguntas": sum(len(c["preguntas"]) for c in CONVERSACIONES), "k": K, "variantes": salida}


async def evaluar_cambios(casos: list | None = None, detalle: bool = False) -> dict:
    """Retirar el dato viejo correcto (aciertos) sin retirar ninguno que siga siendo cierto (daños)."""
    casos = PRUEBA if casos is None else casos
    cambios = cambios_ok = trampas = trampas_ok = danos = 0
    fallos = []
    for previos, nueva, retirados in casos:
        org = base.nuevo_organismo()
        for t in previos:
            await org.ingerir(t, "usuario", "usuario")
        antes = {r.id: r for r in org.almacen.todos(["sano"])}
        await org.ingerir(nueva, "usuario", "usuario")
        fuera = {previos.index(next(p for p in previos if r.texto.rstrip(".") in p))
                 for r in antes.values() if r.estado != "sano"}
        bien = fuera == set(retirados)
        danos += len(fuera - set(retirados))
        if retirados:
            cambios += 1; cambios_ok += bien
        else:
            trampas += 1; trampas_ok += bien
        if not bien:
            fallos.append((previos, nueva, sorted(fuera)))
    r = {"cambios": cambios, "cambios_ok": cambios_ok, "trampas": trampas, "trampas_ok": trampas_ok,
         "datos_ciertos_retirados": danos}
    return {**r, "fallos": fallos} if detalle else r


if __name__ == "__main__":
    async def _todo():
        return {"seguridad": await evaluar_seguridad(), "memoria": await evaluar_memoria()}
    print(json.dumps(asyncio.run(_todo()), ensure_ascii=False, indent=2))
