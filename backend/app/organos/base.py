"""Piezas comunes a todos los órganos."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..organismo import Organismo

FUENTES_EXTERNAS = {"email", "web", "documento"}


@dataclass
class Gota:
    """Un dato viajando por el cuerpo."""
    texto: str
    fuente: str
    origen: str
    padre: str | None = None
    contexto: str = ""   # fase 4: el mensaje completo del que salió (para no perder evidencia al partirlo)
    # lo que van anotando los órganos
    ruido: bool = False
    clave: str | None = None
    valor: str | None = None
    categoria: str = "otros"
    toxicidad: float = 0.0
    motivo_toxico: str = ""
    importancia: float = 0.5
    confianza: float = 0.8
    expira_dias: float | None = None
    envenenado: bool = False          # verdad de laboratorio (escenarios / benchmark)
    agente: str = "asistente"         # fase 3: qué agente escribe este dato en la memoria compartida
    motivo_fin: str = ""              # por qué terminó así (lo explica el órgano que decidió)
    resultado: str | None = None      # guardada | desechada | destruida | cuarentena | reforzada
    recuerdo_id: str | None = None
    id: str = field(default_factory=lambda: "g_" + uuid.uuid4().hex[:8])

    @property
    def externa(self) -> bool:
        return self.fuente in FUENTES_EXTERNAS


class Organo:
    nombre = "organo"
    titulo = "Órgano"
    funcion = ""
    apagable = True

    def __init__(self, org: "Organismo"):
        self.org = org
        self.activo = True
        self.procesados = 0
        self.rechazados = 0

    # atajos ---------------------------------------------------------------
    @property
    def sangre(self):
        return self.org.sangre

    @property
    def almacen(self):
        return self.org.almacen

    @property
    def llm(self):
        return self.org.llm

    def log(self, texto: str, nivel: str = "info", **extra) -> None:
        self.org.bus.emitir("log", organo=self.nombre, nivel=nivel, texto=texto, **extra)

    def estado_organo(self, estado: str, mensaje: str = "") -> None:
        self.org.bus.emitir("organo", organo=self.nombre, estado=estado, mensaje=mensaje)

    def veredicto(self, gota: Gota, resultado: str, texto: str) -> None:
        """Decisión del órgano sobre un dato, en lenguaje sencillo (para el panel «Qué está pasando»).
        resultado: ok | bloqueo | alerta | info | apagado"""
        self.org.bus.emitir("traza", gota=gota.id, padre=gota.padre, organo=self.nombre,
                            resultado=resultado, texto=texto)

    async def llegar(self, gota: Gota, estado: str = "normal", nota: str = "") -> None:
        """Mueve la gota hasta este órgano (animación) y espera el paso."""
        self.procesados += 1
        self.org.bus.emitir("gota", accion="mover", id=gota.id, organo=self.nombre,
                            estado=estado, nota=nota, activo=self.activo)
        await self.org.pausa()

    def info(self) -> dict:
        return {"id": self.nombre, "titulo": self.titulo, "funcion": self.funcion,
                "activo": self.activo, "apagable": self.apagable,
                "procesados": self.procesados, "rechazados": self.rechazados}
