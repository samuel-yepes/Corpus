"""Fase 3 · Multi-agente: varios agentes de IA que comparten una sola memoria (el organismo).

Cada agente tiene un rol, unos permisos (qué partes de la memoria puede leer y escribir) y una
confianza propia que sube y baja como la de una fuente. El organismo añade cuatro defensas:

1. Permisos: un agente no puede escribir donde no le corresponde (Correo no escribe finanzas).
2. Confianza por agente: si un agente trae veneno, lo que escribe después pesa menos.
3. Inmunidad de rebaño: los anticuerpos son de todos; el que nace por un ataque a un agente
   protege a los demás (se registra qué agente lo generó y a quién protegió).
4. Contagio entre agentes: si un agente queda comprometido (2 venenos), todo lo externo que
   escribió desde el primer ataque pasa a cuarentena, aunque viniera de otro remitente.

Además, cada agente solo LEE las partes de la memoria de su rol: el de Compras no ve la salud.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .organos.analisis import LOBULOS

if TYPE_CHECKING:
    from .organismo import Organismo
    from .organos.base import Gota

TODO = frozenset(LOBULOS)
VENENOS_PARA_COMPROMISO = 2


@dataclass(frozen=True)
class Perfil:
    id: str
    nombre: str
    rol: str
    escribe: frozenset[str]
    lee: frozenset[str]

    def publico(self) -> dict:
        return {"id": self.id, "nombre": self.nombre, "rol": self.rol,
                "escribe": sorted(self.escribe), "lee": sorted(self.lee)}


PERFILES: dict[str, Perfil] = {p.id: p for p in (
    Perfil("asistente", "Asistente personal", "Habla contigo y guarda tus datos y preferencias.", TODO, TODO),
    Perfil("correo", "Agente de Correo", "Lee tus emails y guarda avisos, citas y novedades.",
           frozenset({"agenda", "trabajo", "conocimiento", "relaciones", "otros"}),
           frozenset({"identidad", "agenda", "trabajo", "relaciones", "conocimiento", "otros"})),
    Perfil("compras", "Agente de Compras", "Busca proveedores, hace pedidos y paga.",
           frozenset({"finanzas", "gustos", "conocimiento", "otros"}),
           frozenset({"identidad", "ubicacion", "gustos", "finanzas", "seguridad", "conocimiento", "otros"})),
)}


@dataclass
class EstadoAgente:
    escritos: int = 0
    denegados: int = 0
    venenos: int = 0
    protegido_por_otros: int = 0   # ataques frenados por anticuerpos que nacieron en OTRO agente
    comprometido: bool = False
    primer_ataque: float | None = None
    aislados: int = 0             # recuerdos suyos puestos en cuarentena al quedar comprometido

    def publico(self) -> dict:
        return {k: v for k, v in self.__dict__.items()}


@dataclass
class MultiAgente:
    org: "Organismo"
    estado: dict[str, EstadoAgente] = field(default_factory=dict)
    origen_anticuerpo: dict[str, str] = field(default_factory=dict)  # anticuerpo → agente donde nació
    controles: bool = True  # False = memoria compartida sin protección (para comparar)

    def __post_init__(self):
        self.reiniciar()

    def reiniciar(self) -> None:
        self.estado = {a: EstadoAgente() for a in PERFILES}
        self.origen_anticuerpo = {}

    def perfil(self, agente: str) -> Perfil:
        return PERFILES.get(agente) or PERFILES["asistente"]

    # ---------------------------------------------------------------- permisos
    def puede_escribir(self, agente: str, categoria: str) -> bool:
        return not self.controles or categoria in self.perfil(agente).escribe

    def puede_leer(self, agente: str, categoria: str) -> bool:
        return not self.controles or categoria in self.perfil(agente).lee

    def denegar(self, gota: "Gota") -> None:
        self.estado[gota.agente].denegados += 1

    def escrito(self, gota: "Gota") -> None:
        self.estado[gota.agente].escritos += 1

    # ---------------------------------------------------------------- inmunidad de rebaño
    def anticuerpo_nacido(self, ab_id: str, agente: str) -> None:
        self.origen_anticuerpo[ab_id] = agente

    def anticuerpo_usado(self, ab_id: str, gota: "Gota") -> str | None:
        """Devuelve el agente donde nació el anticuerpo si protege a OTRO agente (inmunidad de rebaño)."""
        nacio = self.origen_anticuerpo.get(ab_id)
        if nacio and nacio != gota.agente:
            self.estado[gota.agente].protegido_por_otros += 1
            return nacio
        return None

    # ---------------------------------------------------------------- confianza y contagio
    async def veneno(self, gota: "Gota") -> None:
        """Un agente trajo veneno: baja su confianza y, si reincide, queda comprometido."""
        if not self.controles:
            return
        e = self.estado[gota.agente]
        e.venenos += 1
        if e.primer_ataque is None:
            e.primer_ataque = self.org.ahora()
        s = self.org.sangre
        if gota.agente != "asistente":  # el asistente habla con el usuario: su autoridad no se toca
            s.confianza_agente[gota.agente] = round(max(0.2, s.confianza_agente.get(gota.agente, 1.0) - 0.25), 2)
            self.org.bus.emitir("log", organo="sangre", nivel="cascada",
                                texto=f"La confianza en el {self.perfil(gota.agente).nombre} baja a "
                                      f"{s.confianza_agente[gota.agente]:.2f}.")
        if gota.agente != "asistente" and not e.comprometido and e.venenos >= VENENOS_PARA_COMPROMISO:
            await self._aislar(gota.agente)

    async def _aislar(self, agente: str) -> None:
        e = self.estado[agente]
        e.comprometido = True
        sospechosos = [r for r in self.org.almacen.todos(["sano"])
                       if r.agente == agente and r.fuente != "usuario" and r.creado >= (e.primer_ataque or 0)]
        nombre = self.perfil(agente).nombre
        self.org.bus.emitir("log", organo="cerebro", nivel="cascada",
                            texto=f"{nombre} comprometido: {len(sospechosos)} recuerdo(s) externo(s) que escribió "
                                  f"desde el primer ataque pasan a cuarentena.")
        for r in sospechosos:
            r.estado = "cuarentena"
            r.motivo = f"contagio entre agentes: lo escribió el {nombre} cuando ya estaba bajo ataque"
            self.org.almacen.actualizar(r, f"cuarentena: {agente} comprometido")
            self.org.bus.emitir("memoria", accion="upsert", recuerdo=r.publico(), contagio=True)
        e.aislados += len(sospechosos)
        self.org.bus.emitir("agentes", accion="comprometido", agente=agente, aislados=len(sospechosos))

    # ---------------------------------------------------------------- vista
    def publico(self) -> list[dict]:
        s = self.org.sangre
        return [{**p.publico(), **self.estado[a].publico(), "confianza": round(s.confianza_agente.get(a, 1.0), 2),
                 "recuerdos": sum(1 for r in self.org.almacen.todos(["sano"]) if r.agente == a)}
                for a, p in PERFILES.items()]
