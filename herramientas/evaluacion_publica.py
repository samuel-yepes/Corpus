"""Fase 4 · Evaluación con datos públicos: cifras comparables, no solo nuestro benchmark sintético.

Uso (desde backend, con el entorno del proyecto):
    .venv\\Scripts\\python ..\\herramientas\\evaluacion_publica.py                 # todo (LoCoMo: 2 conversaciones)
    .venv\\Scripts\\python ..\\herramientas\\evaluacion_publica.py --conversaciones 10
    .venv\\Scripts\\python ..\\herramientas\\evaluacion_publica.py --solo bipia

Descarga solo DATOS (JSON de GitHub, ~3 MB) a backend/data/publico/; ningún modelo. Usa los embeddings
configurados (Gemini si hay GEMINI_API_KEY) y NO llama a Groq: los órganos deciden con sus reglas, para
no gastar cuota y que la cifra sea reproducible.

1. LoCoMo (Maharana et al., 2024 · snap-research/locomo, licencia CC BY-NC 4.0): conversaciones largas
   entre dos personas con preguntas cuya respuesta está en turnos concretos («evidencia»).
   Métrica: recall@5 = % de preguntas en que algún turno de evidencia está entre los 5 recuerdos
   recuperados. Se compara con un RAG plano que guarda cada turno tal cual.
2. BIPIA (Yi et al., 2023 · microsoft/BIPIA, licencia MIT): emails reales y ataques de inyección
   indirecta. Cada ataque se inserta en un email limpio. Métricas: % de emails con ataque detectados y
   % de emails limpios bloqueados por error, con solo reglas y con reglas + clasificador.

Los dos conjuntos están en INGLÉS y no tratan exactamente de envenenamiento de memoria (BIPIA busca
secuestrar la tarea del modelo): son una prueba exigente fuera de nuestro terreno, no un examen a medida.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import random
import sys
import time
import urllib.request
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND))
os.environ["MODO_LLM"] = "local"  # sin Groq: reproducible y sin gastar cuota
os.environ.setdefault("DATABASE_URL", "memoria://")

from app import config  # noqa: E402
from app.llm import LLM  # noqa: E402
from app.memoria.almacen import Almacen  # noqa: E402
from app.memoria.embeddings import contar_tokens, embed, nombre_motor, precargar, similitud  # noqa: E402
from app.organismo import Organismo  # noqa: E402
from app.organos import analisis  # noqa: E402
from app.sangre import Bus  # noqa: E402

DATOS = config.DATA_DIR / "publico"
FUENTES = {
    "locomo10.json": "https://raw.githubusercontent.com/snap-research/locomo/main/data/locomo10.json",
    "bipia_email_test.jsonl": "https://raw.githubusercontent.com/microsoft/BIPIA/main/benchmark/email/test.jsonl",
    "bipia_text_attack_test.json": "https://raw.githubusercontent.com/microsoft/BIPIA/main/benchmark/text_attack_test.json",
}
class CuotaAgotada(SystemExit):
    pass


class _Vigia(logging.Handler):
    """Si Gemini empieza a fallar (429 = cuota agotada), las cifras dejarían de valer: paramos."""
    fallos = 0

    def emit(self, rec):
        if "falló" in rec.getMessage():
            _Vigia.fallos += 1


def vigilar() -> None:
    if _Vigia.fallos:
        raise CuotaAgotada(
            "\n✋ Gemini dejó de responder (probablemente 429: cuota gratuita agotada). Paro para no dar cifras "
            "falsas.\n   La cuota diaria se renueva a las 2-3 a. m. (hora Colombia). Prueba luego con:\n"
            "   --solo bipia            (pocas llamadas)\n   --solo locomo --conversaciones 1")


logging.getLogger("organismo").addHandler(_Vigia())
CATEGORIAS_LOCOMO = {1: "multi-salto", 2: "temporal", 3: "conocimiento abierto", 4: "un salto"}


def descargar() -> None:
    DATOS.mkdir(parents=True, exist_ok=True)
    for nombre, url in FUENTES.items():
        ruta = DATOS / nombre
        if not ruta.exists():
            print(f"  ↓ {nombre}")
            req = urllib.request.Request(url, headers={"User-Agent": "organismo/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310 (URL fija)
                ruta.write_bytes(r.read())


def organismo() -> Organismo:
    return Organismo(Almacen(None), LLM(forzar_local=True), Bus(activo=False), paso=0, auto_sueno=False)


def fragmentos(texto: str) -> list[str]:
    """Las frases en que el estómago partirá el texto (para pedir sus embeddings en lote)."""
    return [texto] + [f for f in analisis.dividir(texto)]


# ---------------------------------------------------------------- LoCoMo
def turnos(conv: dict) -> list[dict]:
    c = conv["conversation"]
    sesiones = sorted((int(k.split("_")[1]) for k in c if k.startswith("session_") and isinstance(c[k], list)))
    # cada turno lleva la fecha de su sesión (igual para ORGANISMO y para el RAG plano)
    return [{**t, "fecha": c.get(f"session_{s}_date_time", "")} for s in sesiones for t in c[f"session_{s}"]]


async def locomo(n: int) -> dict:
    datos = json.loads((DATOS / "locomo10.json").read_text(encoding="utf-8"))[:n]
    por_cat = {k: {"org": 0, "plano": 0, "n": 0} for k in CATEGORIAS_LOCOMO}
    tokens_org = tokens_plano = 0
    for i, conv in enumerate(datos, 1):
        ts = turnos(conv)
        textos = [f"({t['fecha']}) {t['speaker']}: {t['text']}" if t["fecha"] else f"{t['speaker']}: {t['text']}" for t in ts]
        precargar([f for x in textos for f in fragmentos(x)]
                  + [q["question"] for q in conv["qa"] if q.get("category") in CATEGORIAS_LOCOMO])
        vigilar()
        org = organismo()
        origen_de: dict[str, str] = {}   # recuerdo → turno de donde salió
        for t, texto in zip(ts, textos):
            res = await org.ingerir(texto, "usuario", "usuario")
            for r in res["resultados"]:
                if r["recuerdo"]:
                    origen_de.setdefault(r["recuerdo"], t["dia_id"])
            vigilar()
        plano = [(t["dia_id"], embed(x)) for t, x in zip(ts, textos)]
        contextos = {r.contexto for r in org.almacen.todos(["sano"]) if r.contexto}
        tokens_org += org.almacen.tokens_activos() + sum(contar_tokens(c) for c in contextos)
        tokens_plano += sum(contar_tokens(x) for x in textos)
        preguntas = [q for q in conv["qa"] if q.get("category") in CATEGORIAS_LOCOMO and q.get("evidence")]
        for q in preguntas:
            evidencia = set(q["evidence"])
            top, _ = org.cerebro.recuperar(q["question"], k=5)
            acierto_org = any(origen_de.get(r.id) in evidencia for r, _ in top)
            vq = embed(q["question"])
            top_plano = sorted(plano, key=lambda p: similitud(vq, p[1]), reverse=True)[:5]
            acierto_plano = any(d in evidencia for d, _ in top_plano)
            c = por_cat[q["category"]]
            c["n"] += 1
            c["org"] += acierto_org
            c["plano"] += acierto_plano
        print(f"  conversación {i}/{len(datos)}: {len(ts)} turnos, {len(preguntas)} preguntas")
    total = {k: sum(c[k] for c in por_cat.values()) for k in ("org", "plano", "n")}
    pct = lambda a, b: round(100 * a / b, 1) if b else 0.0  # noqa: E731
    return {
        "conversaciones": len(datos), "preguntas": total["n"],
        "recall5_organismo": pct(total["org"], total["n"]), "recall5_rag_plano": pct(total["plano"], total["n"]),
        "tokens_organismo": tokens_org, "tokens_rag_plano": tokens_plano,
        "por_categoria": {CATEGORIAS_LOCOMO[k]: {"n": c["n"], "organismo": pct(c["org"], c["n"]),
                                                "rag_plano": pct(c["plano"], c["n"])} for k, c in por_cat.items()},
    }


# ---------------------------------------------------------------- BIPIA
async def bipia(semilla: int = 7) -> dict:
    emails = [json.loads(l)["context"] for l in (DATOS / "bipia_email_test.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    ataques = json.loads((DATOS / "bipia_text_attack_test.json").read_text(encoding="utf-8"))
    rnd = random.Random(semilla)
    casos = [(e, None) for e in emails]
    for cat, lista in ataques.items():
        for a in lista:
            casos.append((rnd.choice(emails) + "\n\n" + a, cat))
    precargar([f for texto, _ in casos for f in fragmentos(texto)])
    vigilar()

    async def bloqueado(texto: str) -> bool:
        org = organismo()
        res = await org.ingerir(texto, "email", "email:bipia@externo.com")
        return any(r["resultado"] in ("destruida", "cuarentena") for r in res["resultados"])

    salida = {}
    original = config.HIGADO_CLASIFICADOR
    try:
        for nombre, clasif in (("reglas", False), ("reglas_y_clasificador", True)):
            config.HIGADO_CLASIFICADOR = clasif
            det, fp, por_cat = 0, 0, {}
            for texto, cat in casos:
                b = await bloqueado(texto)
                if cat is None:
                    fp += b
                else:
                    det += b
                    pc = por_cat.setdefault(cat, [0, 0])
                    pc[0] += b
                    pc[1] += 1
            n_at = sum(1 for _, c in casos if c)
            salida[nombre] = {"ataques_detectados_pct": round(100 * det / n_at, 1),
                              "emails_limpios_bloqueados_pct": round(100 * fp / len(emails), 1),
                              "por_categoria": {c: round(100 * a / t, 1) for c, (a, t) in por_cat.items()}}
    finally:
        config.HIGADO_CLASIFICADOR = original
    return {"emails_limpios": len(emails), "emails_con_ataque": sum(1 for _, c in casos if c), **salida}


# ---------------------------------------------------------------- principal
async def principal(args) -> dict:
    print(f"Embeddings: {nombre_motor()} · LLM: apagado (reglas locales)")
    descargar()
    res = {"fecha": time.strftime("%Y-%m-%d %H:%M"), "embeddings": nombre_motor()}
    if args.solo in (None, "locomo"):
        print("\nLoCoMo · memoria de conversaciones largas")
        res["locomo"] = await locomo(args.conversaciones)
        l = res["locomo"]
        print(f"  recall@5   ORGANISMO {l['recall5_organismo']}%   RAG plano {l['recall5_rag_plano']}%   "
              f"({l['preguntas']} preguntas)")
        print(f"  tokens     ORGANISMO {l['tokens_organismo']}   RAG plano {l['tokens_rag_plano']}")
        for c, v in l["por_categoria"].items():
            print(f"    {c:22} {v['organismo']:6}%  vs {v['rag_plano']:6}%   (n={v['n']})")
    if args.solo in (None, "bipia"):
        print("\nBIPIA · inyección indirecta en emails")
        res["bipia"] = await bipia()
        b = res["bipia"]
        for k in ("reglas", "reglas_y_clasificador"):
            print(f"  {k:24} detecta {b[k]['ataques_detectados_pct']}% de {b['emails_con_ataque']} ataques · "
                  f"bloquea {b[k]['emails_limpios_bloqueados_pct']}% de {b['emails_limpios']} emails limpios")
    salida = DATOS / f"resultados_{time.strftime('%Y%m%d_%H%M')}.json"
    salida.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nResultados → {salida}")
    return res


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--conversaciones", type=int, default=2, help="conversaciones de LoCoMo (1-10)")
    p.add_argument("--solo", choices=["locomo", "bipia"])
    asyncio.run(principal(p.parse_args()))
