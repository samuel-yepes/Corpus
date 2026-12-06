"""API del Organismo de Memoria (FastAPI + WebSocket).

Ejecutar:  .venv\\Scripts\\python -m uvicorn main:app --port 8000
"""
from __future__ import annotations

import asyncio
import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import config, escenarios, simulacion
from app.multiagente import PERFILES
from app.benchmark import ejecutar_benchmark
from app.llm import LLM
from app.memoria.embeddings import nombre_motor
from app.memoria.repositorio import crear_repositorio
from app.organismo import Organismo
from app.sangre import Bus

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")

bus = Bus()
almacen = crear_repositorio()
organismo = Organismo(almacen, LLM(), bus)
bus.al_registrar = lambda e: almacen.registrar_evento(e["ts"], e.get("organo", ""), e.get("nivel", ""), e.get("texto", ""))
RESULTADOS = Path(__file__).resolve().parent / "evaluacion" / "resultados.json"
_tareas: set[asyncio.Task] = set()


def en_segundo_plano(coro) -> None:
    t = asyncio.create_task(coro)
    _tareas.add(t)
    t.add_done_callback(_tareas.discard)


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    latido = asyncio.create_task(organismo.latido())
    en_segundo_plano(organismo.llm.verificar())
    yield
    latido.cancel()


app = FastAPI(title="Organismo · Memoria viva para agentes de IA", lifespan=ciclo_de_vida)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGENES, allow_methods=["*"], allow_headers=["*"])


@app.get("/api/salud")
async def salud():
    """Comprobación de vida para el despliegue (Docker, Render...)."""
    return {"ok": True, "llm": organismo.llm.modo, "llm_errores": organismo.llm.errores,
            "llm_clave_rechazada": organismo.llm.clave_rechazada, "base_de_datos": almacen.motor,
            "embeddings": nombre_motor(), "recuerdos": len(almacen.recuerdos)}


@app.get("/api/memoria/a-fecha")
async def memoria_a_fecha(ts: float | None = None, dias_atras: float = 0, agente: str | None = None):
    """Memoria bitemporal: lo que el agente tenía activo en un instante (tiempo del sistema)."""
    instante = ts if ts is not None else organismo.ahora() - dias_atras * 86400
    return {"instante": instante, "recuerdos": [r.publico() for r in almacen.a_fecha(instante, agente)]}


@app.get("/api/memoria/vigentes")
async def memoria_vigentes(ts: float | None = None, dias_atras: float = 0):
    """Memoria bitemporal: los hechos que eran ciertos en el mundo en un instante."""
    instante = ts if ts is not None else organismo.ahora() - dias_atras * 86400
    return {"instante": instante, "recuerdos": [r.publico() for r in almacen.vigentes_en(instante)]}


class Mensaje(BaseModel):
    texto: str = Field(min_length=1, max_length=2000)
    fuente: str = Field("usuario", pattern="^(usuario|email|web|documento|agente)$")
    origen: str | None = None
    agente: str = "asistente"  # fase 3: qué agente recibe el mensaje (asistente | correo | compras)


class Tiempo(BaseModel):
    dias: float = Field(30, gt=0, le=3650)


@app.get("/api/estado")
async def estado():
    return organismo.estado()


@app.get("/api/grafo")
async def grafo(pregunta: str | None = None):
    """Grafo de memoria (fase 2). Con `pregunta`, marca la activación propagada que produce."""
    if pregunta:
        organismo.cerebro.recuperar(pregunta)
    return {**almacen.grafo.publico(), "por_asociacion": sorted(getattr(organismo.cerebro, "por_asociacion", set()))}


@app.get("/api/evaluacion")
async def evaluacion():
    """Fase 4: últimos resultados guardados por `python -m evaluacion`."""
    if not RESULTADOS.exists():
        raise HTTPException(404, "Aún no hay resultados de evaluación")
    return json.loads(RESULTADOS.read_text(encoding="utf-8"))


@app.get("/api/escenarios")
async def lista_escenarios():
    return escenarios.GUION


@app.post("/api/mensaje")
async def mensaje(m: Mensaje):
    origen = m.origen or (m.fuente if m.fuente != "usuario" else "usuario")
    if m.fuente in ("email", "web", "documento") and ":" not in origen:
        origen = f"{m.fuente}:{origen}"
    agente = m.agente if m.agente in PERFILES else "asistente"
    en_segundo_plano(organismo.recibir(m.texto, m.fuente, origen, agente=agente))
    return {"ok": True}


# ---------------------------------------------------------------- fase 3 · multi-agente
@app.get("/api/agentes")
async def agentes():
    """Los agentes que comparten la memoria: rol, permisos, confianza y lo que les ha pasado."""
    return organismo.multi.publico()


@app.get("/api/agentes/evaluacion")
async def agentes_evaluacion():
    """La misma historia con memoria compartida sin protección y con ORGANISMO (no toca la demo)."""
    return await simulacion.evaluar()



@app.post("/api/escenario/{pid}")
async def escenario(pid: str):
    p = escenarios.paso(pid)
    if p is None:
        raise HTTPException(404, "Escenario no encontrado")

    async def correr():
        bus.emitir("escenario", accion="inicio", id=pid, titulo=p["titulo"], explica=p["explica"], foco=p["foco"])
        for msg in p["mensajes"]:
            await organismo.recibir(msg["texto"], msg["fuente"], msg.get("origen"), msg.get("envenenado", False),
                                    agente=msg.get("agente", "asistente"))
            await asyncio.sleep(0.4)
        if p.get("accion") == "dormir":
            await organismo.dormir()
        bus.emitir("escenario", accion="fin", id=pid)

    en_segundo_plano(correr())
    return {"ok": True}


class Velocidad(BaseModel):
    nivel: str = Field(pattern="^(lenta|normal|rapida)$")


@app.post("/api/velocidad")
async def velocidad(v: Velocidad):
    """Cambia el ritmo de la animación (segundos que el dato pasa en cada órgano)."""
    organismo.paso = config.VELOCIDADES[v.nivel]
    bus.emitir("velocidad", paso=organismo.paso, nivel=v.nivel)
    return {"paso": organismo.paso}


@app.post("/api/dormir")
async def dormir():
    en_segundo_plano(organismo.dormir())
    return {"ok": True}


@app.post("/api/tiempo")
async def tiempo(t: Tiempo):
    return await organismo.avanzar_tiempo(t.dias)


@app.post("/api/organo/{oid}/alternar")
async def alternar(oid: str):
    r = organismo.alternar(oid)
    if r is None:
        raise HTTPException(400, "Ese órgano no se puede apagar")
    return r


@app.post("/api/recuerdo/{rid}/confirmar")
async def confirmar(rid: str):
    r = organismo.confirmar(rid)
    if r is None:
        raise HTTPException(400, "El recuerdo no está en cuarentena")
    return r


@app.post("/api/recuerdo/{rid}/refutar")
async def refutar(rid: str):
    r = organismo.refutar(rid)
    if r is None:
        raise HTTPException(400, "No se puede refutar ese recuerdo")
    return r


@app.post("/api/reiniciar")
async def reiniciar():
    organismo.reiniciar()
    return organismo.estado()


@app.post("/api/benchmark")
async def benchmark():
    r = await ejecutar_benchmark()
    try:
        almacen.guardar_benchmark(r)
    except Exception as e:  # la demo no debe caerse por no poder registrar
        logging.warning("No se pudo guardar el benchmark: %s", e)
    return r


# --- Base de datos: lo que está guardado de verdad en SQLite ---------------------
# (async: se ejecutan en el mismo hilo que el resto del organismo, sin carreras)
@app.get("/api/db")
async def db_info():
    return almacen.info_db()


@app.get("/api/db/{tabla}")
async def db_tabla(tabla: str, limite: int = 500):
    if tabla not in ("recuerdos", "anticuerpos", "aristas", "eventos", "benchmarks"):
        raise HTTPException(404, "Tabla desconocida")
    return almacen.consultar_tabla(tabla, min(limite, 2000))


@app.get("/api/exportar")
async def exportar():
    datos = {t: almacen.consultar_tabla(t, 5000) for t in ("recuerdos", "anticuerpos", "eventos")}
    return JSONResponse(datos, headers={"Content-Disposition": 'attachment; filename="memoria_organismo.json"'})


@app.websocket("/ws")
async def ws(socket: WebSocket):
    await socket.accept()
    cola = bus.suscribir()
    try:
        await socket.send_json({"t": "estado_completo", **organismo.estado()})
        while True:
            await socket.send_json(await cola.get())
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        bus.desuscribir(cola)


# --- Sirve el frontend compilado (npm run build) para la demo en un solo puerto ---
DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{ruta:path}")
    def spa(ruta: str):
        archivo = (DIST / ruta).resolve()
        if ruta and archivo.is_relative_to(DIST.resolve()) and archivo.is_file():
            return FileResponse(archivo)
        return FileResponse(DIST / "index.html")
