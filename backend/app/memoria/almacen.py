"""Almacén de memoria: recuerdos y anticuerpos.

Mantiene el conjunto de trabajo en RAM (rápido) y lo persiste con una `Persistencia`
(SQLite, Postgres + pgvector, o nada). La búsqueda vectorial se hace con numpy
(coseno sobre vectores normalizados).

Los recuerdos son **bitemporales**:
  - tiempo del mundo:   `valido_desde` / `valido_hasta`  (cuándo fue cierto el hecho)
  - tiempo del sistema: `creado` / `retirado`             (cuándo lo supo y dejó de usarlo el agente)
Así se puede preguntar «¿qué sabía el agente el día X?» y auditar cada cambio.
"""
from __future__ import annotations

import time
import uuid
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Iterable

import numpy as np

from .embeddings import DIM, contar_tokens, embed, precargar, similitud
from .persistencia import TABLAS, PersistenciaNula, PersistenciaSQLite  # noqa: F401  (TABLAS se reexporta)

ESTADOS_ACTIVOS = {"sano"}


@dataclass
class Recuerdo:
    texto: str
    fuente: str                      # usuario | email | web | documento | agente
    origen: str                      # identificador concreto (p. ej. email:ofertas@x.com)
    categoria: str = "otros"         # lóbulo del cerebro
    clave: str | None = None         # atributo (p. ej. "ubicacion") para detectar contradicciones
    valor: str | None = None
    confianza: float = 0.8
    importancia: float = 0.5
    estado: str = "sano"             # sano | cuarentena | historico | consolidado | eliminado
    zona: str = "hipocampo"          # hipocampo | corteza
    expira: float | None = None
    accesos: int = 0
    refuerzos: int = 0
    reemplaza_a: str | None = None
    es_resumen: bool = False
    contexto: str = ""               # fase 4: mensaje original completo (si el estómago lo partió)
    origenes: list[str] = field(default_factory=list)
    envenenado: bool = False         # verdad de laboratorio (solo para benchmark)
    motivo: str = ""
    historial: list[str] = field(default_factory=list)
    creado: float = field(default_factory=time.time)
    # quién escribió el recuerdo y de quién es la memoria (multi-agente / multiusuario)
    agente: str = "asistente"
    usuario: str = "demo"
    # bitemporal
    valido_desde: float | None = None   # desde cuándo es cierto en el mundo (por defecto: al crearse)
    valido_hasta: float | None = None   # hasta cuándo fue cierto (p. ej. al mudarse)
    retirado: float | None = None       # cuándo dejó de estar activo en la memoria
    id: str = field(default_factory=lambda: "m_" + uuid.uuid4().hex[:8])

    def __post_init__(self):
        if self.valido_desde is None:
            self.valido_desde = self.creado

    @property
    def tokens(self) -> int:
        return contar_tokens(self.texto)

    def publico(self) -> dict:
        d = asdict(self)
        d["tokens"] = self.tokens
        # Verdad de laboratorio de los escenarios: la interfaz la muestra al público,
        # pero ningún órgano la usa para decidir.
        d["marcado_veneno"] = d.pop("envenenado", False)
        return d


@dataclass
class Anticuerpo:
    firma: str
    origen: str
    motivo: str
    creado: float = field(default_factory=time.time)
    coincidencias: int = 0
    id: str = field(default_factory=lambda: "ab_" + uuid.uuid4().hex[:6])

    def publico(self) -> dict:
        return asdict(self)


def _de_fila(cls, d: dict):
    """Crea el dataclass desde una fila (tolera columnas que falten o sobren)."""
    import json
    nombres = {f.name: f for f in fields(cls)}
    datos = {}
    for k, v in d.items():
        if k not in nombres:
            continue
        tipo = str(nombres[k].type)
        if tipo.startswith("list") and isinstance(v, str):
            v = json.loads(v or "[]")
        elif tipo == "bool" and v is not None:
            v = bool(v)
        if v is None and not ("None" in tipo or k in ("valido_desde",)):
            continue  # columna nueva en una fila antigua: se usa el valor por defecto
        datos[k] = v
    return cls(**datos)


class Almacen:
    def __init__(self, ruta: Path | None = None, persistencia=None):
        self.ruta = ruta
        self.p = persistencia or (PersistenciaSQLite(ruta) if ruta is not None else PersistenciaNula())
        self.reloj = time.time  # el organismo lo sustituye por su reloj (que puede adelantarse días)
        self.recuerdos: dict[str, Recuerdo] = {}
        self.vectores: dict[str, np.ndarray] = {}
        self.anticuerpos: dict[str, Anticuerpo] = {}
        self.vec_anticuerpos: dict[str, np.ndarray] = {}
        self.p.preparar(Recuerdo, Anticuerpo, DIM())
        filas_r, filas_a = self.p.cargar()
        precargar([d.get("texto") or "" for d in filas_r] + [d.get("firma") or "" for d in filas_a])
        for d in filas_r:
            r = _de_fila(Recuerdo, d)
            self.recuerdos[r.id] = r
            self.vectores[r.id] = embed(r.texto)
        self._completar_retirados()
        for d in filas_a:
            a = _de_fila(Anticuerpo, d)
            self.anticuerpos[a.id] = a
            self.vec_anticuerpos[a.id] = embed(a.firma)
        # grafo de memoria (fase 2): se carga, o se construye si la base aún no lo tenía
        from .grafo import Grafo
        self.grafo = Grafo(self)
        aristas = self.p.cargar_aristas()
        if aristas:
            self.grafo.cargar(aristas)
        elif self.recuerdos:
            self.grafo.reconstruir()

    def _completar_retirados(self) -> None:
        """Filas retiradas antes de existir la columna `retirado`: se toma cuándo llegó el dato que las sustituyó."""
        sucesor = {r.reemplaza_a: r.creado for r in self.recuerdos.values() if r.reemplaza_a}
        resumenes = sorted(r.creado for r in self.recuerdos.values() if r.es_resumen)
        for r in self.recuerdos.values():
            if r.estado != "sano" and r.retirado is None:
                fusion = next((t for t in resumenes if t >= r.creado), None) if r.estado == "consolidado" else None
                r.retirado = sucesor.get(r.id) or fusion or r.creado

    @property
    def motor(self) -> str:
        return self.p.motor

    # ---------------------------------------------------------------- persistencia
    def _guardar(self, r: Recuerdo) -> None:
        self.p.guardar_recuerdo(asdict(r), self.vectores.get(r.id))

    def _guardar_ab(self, a: Anticuerpo) -> None:
        self.p.guardar_anticuerpo(asdict(a), self.vec_anticuerpos.get(a.id))

    def registrar_evento(self, ts: float, organo: str, nivel: str, texto: str) -> None:
        self.p.registrar_evento(ts, organo, nivel, texto)

    def guardar_benchmark(self, resultado: dict) -> None:
        self.p.guardar_benchmark(resultado)

    def guardar_sangre(self, estado: dict) -> None:
        self.p.guardar_sangre(estado)

    def cargar_sangre(self) -> dict | None:
        return self.p.cargar_sangre()

    def consultar_tabla(self, tabla: str, limite: int = 500) -> list[dict]:
        return self.p.consultar_tabla(tabla, limite)

    def info_db(self) -> dict:
        return self.p.info()

    def reiniciar(self) -> None:
        self.recuerdos.clear(); self.vectores.clear()
        self.anticuerpos.clear(); self.vec_anticuerpos.clear()
        self.grafo.vaciar()
        self.p.reiniciar()

    # ---------------------------------------------------------------- recuerdos
    def agregar(self, r: Recuerdo) -> Recuerdo:
        self.recuerdos[r.id] = r
        self.vectores[r.id] = embed(r.texto)
        self._guardar(r)
        self.grafo.conectar(r)
        return r

    def actualizar(self, r: Recuerdo, nota: str | None = None) -> None:
        if nota:
            r.historial.append(nota)
        # tiempo del sistema: cuándo deja de estar activo (y si vuelve, se borra la marca)
        if r.estado == "sano":
            r.retirado = None
        elif r.retirado is None:
            r.retirado = self.reloj()
        self._guardar(r)

    def get(self, rid: str) -> Recuerdo | None:
        return self.recuerdos.get(rid)

    def todos(self, estados: Iterable[str] | None = None) -> list[Recuerdo]:
        est = set(estados) if estados else None
        return [r for r in self.recuerdos.values() if est is None or r.estado in est]

    def a_fecha(self, ts: float, agente: str | None = None) -> list[Recuerdo]:
        """Lo que el agente tenía activo en su memoria en el instante `ts` (tiempo del sistema)."""
        return sorted((r for r in self.recuerdos.values()
                       if r.creado <= ts and (r.retirado is None or r.retirado > ts)
                       and (agente is None or r.agente == agente)), key=lambda r: r.creado)

    def vigentes_en(self, ts: float) -> list[Recuerdo]:
        """Hechos que eran ciertos en el mundo en el instante `ts` (tiempo del mundo)."""
        return [r for r in self.recuerdos.values() if r.estado in ("sano", "historico", "consolidado")
                and (r.valido_desde or r.creado) <= ts and (r.valido_hasta is None or r.valido_hasta > ts)]

    def buscar(self, consulta: str | np.ndarray, k: int = 5,
               estados: Iterable[str] = ESTADOS_ACTIVOS, minimo: float = -1.0
               ) -> list[tuple[Recuerdo, float]]:
        q = embed(consulta) if isinstance(consulta, str) else consulta
        est = set(estados)
        res = []
        for rid, r in self.recuerdos.items():
            if r.estado not in est:
                continue
            s = similitud(q, self.vectores[rid])
            if s >= minimo:
                res.append((r, s))
        res.sort(key=lambda x: x[1], reverse=True)
        return res[:k]

    def tokens_activos(self) -> int:
        return sum(r.tokens for r in self.recuerdos.values() if r.estado in ("sano", "cuarentena"))

    # ---------------------------------------------------------------- anticuerpos
    def agregar_anticuerpo(self, a: Anticuerpo) -> Anticuerpo:
        self.anticuerpos[a.id] = a
        self.vec_anticuerpos[a.id] = embed(a.firma)
        self._guardar_ab(a)
        return a

    def anticuerpo_mas_parecido(self, texto: str) -> tuple[Anticuerpo | None, float]:
        if not self.anticuerpos:
            return None, 0.0
        q = embed(texto)
        mejor, s_mejor = None, -1.0
        for aid, v in self.vec_anticuerpos.items():
            s = similitud(q, v)
            if s > s_mejor:
                mejor, s_mejor = self.anticuerpos[aid], s
        return mejor, s_mejor

    def registrar_coincidencia(self, a: Anticuerpo) -> None:
        a.coincidencias += 1
        self._guardar_ab(a)
