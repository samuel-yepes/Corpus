"""La sangre: estado compartido (hormonas) y bus de eventos.

Ningún órgano llama directamente a otro. Todos leen y escriben hormonas en la
sangre, y es la sangre la que hace que una decisión en el hígado cambie el
comportamiento de los riñones, el corazón y el cerebro (homeostasis).
"""
from __future__ import annotations

import asyncio
import time
from collections import deque
from dataclasses import dataclass, field

CONFIANZA_BASE = {"usuario": 0.95, "documento": 0.7, "email": 0.6, "web": 0.5, "agente": 0.55}


@dataclass
class Sangre:
    inflamacion: float = 0.0      # amenazas recientes (0-1)
    presion: float = 0.0          # memoria usada / capacidad (0-1+)
    fatiga: float = 0.0           # recuerdos sin consolidar / capacidad (0-1+)
    durmiendo: bool = False
    confianza_fuente: dict[str, float] = field(default_factory=lambda: dict(CONFIANZA_BASE))
    confianza_origen: dict[str, float] = field(default_factory=dict)
    confianza_agente: dict[str, float] = field(default_factory=dict)  # fase 3 (1.0 si no figura)
    # Con la circulación apagada los órganos trabajan aislados (agente "B").
    circulacion: bool = True

    def confianza(self, fuente: str, origen: str, agente: str | None = None) -> float:
        base = self.confianza_fuente.get(fuente, 0.5)
        if not self.circulacion:
            return CONFIANZA_BASE.get(fuente, 0.5)
        return min(base, self.confianza_origen.get(origen, 1.0), self.confianza_agente.get(agente or "", 1.0))

    def inflamar(self, cantidad: float) -> None:
        if self.circulacion:
            self.inflamacion = min(1.0, self.inflamacion + cantidad)

    def snapshot(self) -> dict:
        return {
            "inflamacion": round(self.inflamacion, 3),
            "presion": round(self.presion, 3),
            "fatiga": round(self.fatiga, 3),
            "durmiendo": self.durmiendo,
            "circulacion": self.circulacion,
            "confianza_fuente": {k: round(v, 2) for k, v in self.confianza_fuente.items()},
            "confianza_origen": {k: round(v, 2) for k, v in self.confianza_origen.items()},
            "confianza_agente": {k: round(v, 2) for k, v in self.confianza_agente.items()},
        }

    def reiniciar(self) -> None:
        circ = self.circulacion
        self.__init__()  # type: ignore[misc]
        self.circulacion = circ


class Bus:
    """Difunde eventos a todos los navegadores conectados (WebSocket)."""

    def __init__(self, activo: bool = True):
        self.activo = activo
        self.suscriptores: set[asyncio.Queue] = set()
        self.historial: deque[dict] = deque(maxlen=250)
        self.al_registrar = None  # p. ej. guardar cada evento en la base de datos

    def suscribir(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=2000)
        self.suscriptores.add(q)
        return q

    def desuscribir(self, q: asyncio.Queue) -> None:
        self.suscriptores.discard(q)

    def emitir(self, tipo: str, **datos) -> None:
        if not self.activo:
            return
        evento = {"t": tipo, "ts": time.time(), **datos}
        if tipo == "log":
            self.historial.append(evento)
            if self.al_registrar is not None:
                self.al_registrar(evento)
        for q in list(self.suscriptores):
            try:
                q.put_nowait(evento)
            except asyncio.QueueFull:
                pass
