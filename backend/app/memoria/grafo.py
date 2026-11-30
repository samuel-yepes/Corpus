"""Grafo de memoria (fase 2): los recuerdos se conectan entre sí y la búsqueda se propaga.

Nodos = recuerdos. Aristas = razones para relacionarlos, cada una con su peso:
  entidad      comparten un nombre propio o un valor («Toby», «Sofía», «Lima»)       0.70
  coaparicion  llegaron en el mismo mensaje                                          0.50
  clave        hablan del mismo atributo (ubicación, trabajo…)                        0.40
  origen       vienen del mismo remitente externo                                    0.25
  similitud    se parecen en significado (embeddings)                          0.6 × similitud
El peso de una arista combina sus razones (1 − ∏(1 − wᵢ)) más un refuerzo aprendido.

Activación propagada (spreading activation): al preguntar, los recuerdos más parecidos a la
pregunta se «encienden» y pasan parte de su energía a sus vecinos (2 saltos, atenuándose). Así se
recupera «Toby está enfermo» al preguntar «¿cómo está mi perro?», aunque no comparta palabras.
La energía solo viaja por recuerdos SANOS: nada en cuarentena o envenenado se cuela por asociación.

Aprendizaje hebbiano: lo que se recupera junto se refuerza junto (el refuerzo crece con el uso)
y se debilita con el tiempo (al dormir), hasta que las aristas inútiles desaparecen.
"""
from __future__ import annotations

import math
import re
import time
from dataclasses import dataclass, field

from .embeddings import normalizar, similitud

PESOS = {"entidad": 0.70, "coaparicion": 0.50, "clave": 0.40, "origen": 0.25}
SIM_MINIMA = 0.35          # similitud (escala léxica) para crear una arista semántica
SIM_VECINOS = 3            # aristas semánticas por recuerdo nuevo
ATENUACION = 0.5           # energía que pasa de un nodo a sus vecinos en cada salto
SALTOS = 2
REFUERZO_HEBB = 0.08
OLVIDO_SUENO = 0.8         # el refuerzo se multiplica por esto en cada sueño
PESO_MINIMO = 0.05

_PALABRA = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ][\wÁÉÍÓÚÜÑáéíóúüñ-]+")
_COMUNES = set(normalizar(
    "mi mis me yo soy el la los las un una unos unas y o de del al en con por para que se es está esta "
    "vivo trabajo tengo tiene ahora hoy ayer recuerda nota aviso mensaje sistema usuario cliente su sus "
    "nuestro nuestra el ella ellos su lo le les ya muy mas más pero si no también tambien hola gracias").split())


@dataclass
class Arista:
    a: str
    b: str
    tipos: dict[str, float] = field(default_factory=dict)
    refuerzo: float = 0.0
    usos: int = 0
    actualizado: float = field(default_factory=time.time)

    @property
    def id(self) -> str:
        return f"{self.a}|{self.b}"

    @property
    def peso(self) -> float:
        base = 1 - math.prod(1 - w for w in self.tipos.values())
        return min(1.0, base + self.refuerzo)

    def fila(self) -> dict:
        return {"id": self.id, "a": self.a, "b": self.b, "tipos": self.tipos, "refuerzo": round(self.refuerzo, 4),
                "usos": self.usos, "actualizado": self.actualizado}

    def publica(self) -> dict:
        return {"a": self.a, "b": self.b, "peso": round(self.peso, 3), "tipos": sorted(self.tipos),
                "refuerzo": round(self.refuerzo, 3), "usos": self.usos}


def entidades(texto: str, valor: str | None = None) -> set[str]:
    """Nombres propios y valores de un recuerdo, normalizados (sin tildes, minúsculas)."""
    out = {normalizar(p) for p in _PALABRA.findall(texto) if p[0].isupper()}
    if valor:
        out |= {p for p in normalizar(valor).split() if len(p) >= 3}
    return {e for e in out if e not in _COMUNES and len(e) >= 3}


class Grafo:
    def __init__(self, almacen):
        self.almacen = almacen
        self.aristas: dict[tuple[str, str], Arista] = {}
        self.vecinos: dict[str, set[str]] = {}
        self.ultima_activacion: dict[str, float] = {}
        self._ents: dict[str, set[str]] = {}

    def _entidades(self, r) -> set[str]:
        e = self._ents.get(r.id)
        if e is None:
            e = self._ents[r.id] = entidades(r.texto, r.valor)
        return e

    # ---------------------------------------------------------------- estructura
    def _arista(self, x: str, y: str) -> Arista | None:
        if x == y:
            return None
        a, b = sorted((x, y))
        ar = self.aristas.get((a, b))
        if ar is None:
            ar = self.aristas[(a, b)] = Arista(a, b)
            self.vecinos.setdefault(a, set()).add(b)
            self.vecinos.setdefault(b, set()).add(a)
        return ar

    def _unir(self, x: str, y: str, tipo: str, peso: float) -> Arista | None:
        ar = self._arista(x, y)
        if ar is not None:
            ar.tipos[tipo] = round(max(ar.tipos.get(tipo, 0.0), peso), 4)
            ar.actualizado = self.almacen.reloj()
        return ar

    def cargar(self, filas: list[dict]) -> None:
        for d in filas:
            if d["a"] not in self.almacen.recuerdos or d["b"] not in self.almacen.recuerdos:
                continue
            ar = self._arista(d["a"], d["b"])
            tipos = d.get("tipos") or {}
            if isinstance(tipos, str):
                import json
                tipos = json.loads(tipos)
            ar.tipos = {k: float(v) for k, v in tipos.items()}
            ar.refuerzo, ar.usos = float(d.get("refuerzo") or 0), int(d.get("usos") or 0)
            ar.actualizado = float(d.get("actualizado") or time.time())

    def reconstruir(self) -> None:
        """Crea las aristas estructurales de toda la memoria (migración desde una base sin grafo)."""
        for r in sorted(self.almacen.recuerdos.values(), key=lambda r: r.creado):
            self.conectar(r, guardar=False)
        self.guardar_todo()

    def conectar(self, r, guardar: bool = True) -> list[Arista]:
        """Une un recuerdo nuevo con los que ya había (entidad, clave, origen, similitud)."""
        if r.estado == "eliminado":
            return []
        tocadas: list[Arista] = []
        ents = self._entidades(r)
        raiz = r.clave.split(":")[0] if r.clave else None
        vr = self.almacen.vectores.get(r.id)
        parecidos = []
        for o in self.almacen.recuerdos.values():
            if o.id == r.id or o.estado == "eliminado" or o.creado > r.creado:
                continue
            if ents and ents & self._entidades(o):
                tocadas.append(self._unir(r.id, o.id, "entidad", PESOS["entidad"]))
            if raiz and o.clave and o.clave.split(":")[0] == raiz:
                tocadas.append(self._unir(r.id, o.id, "clave", PESOS["clave"]))
            if r.fuente != "usuario" and o.origen == r.origen:
                tocadas.append(self._unir(r.id, o.id, "origen", PESOS["origen"]))
            vo = self.almacen.vectores.get(o.id)
            if vr is not None and vo is not None:
                s = similitud(vr, vo)
                if s >= SIM_MINIMA:
                    parecidos.append((s, o.id))
        for s, oid in sorted(parecidos, reverse=True)[:SIM_VECINOS]:
            tocadas.append(self._unir(r.id, oid, "similitud", round(0.6 * min(s, 1.0), 4)))
        tocadas = [t for t in tocadas if t is not None]
        if guardar:
            self._guardar(tocadas)
        return tocadas

    def coaparicion(self, ids: list[str]) -> None:
        """Los datos que llegaron en el mismo mensaje quedan unidos."""
        ids = [i for i in dict.fromkeys(ids) if i in self.almacen.recuerdos]
        tocadas = [self._unir(x, y, "coaparicion", PESOS["coaparicion"])
                   for i, x in enumerate(ids) for y in ids[i + 1:]]
        self._guardar([t for t in tocadas if t is not None])

    # ---------------------------------------------------------------- activación y aprendizaje
    def activar(self, semillas: dict[str, float], saltos: int = SALTOS) -> dict[str, float]:
        """Propaga la energía de las semillas por el grafo (solo a través de recuerdos sanos).

        Devuelve la energía RECIBIDA por asociación de cada recuerdo (sin contar la propia de las semillas).
        """
        sano = lambda i: (r := self.almacen.recuerdos.get(i)) is not None and r.estado == "sano"  # noqa: E731
        energia = {i: e for i, e in semillas.items() if sano(i)}
        recibida: dict[str, float] = {}
        frente = dict(energia)
        for _ in range(saltos):
            nuevo: dict[str, float] = {}
            for i, e in frente.items():
                for j in self.vecinos.get(i, ()):
                    if not sano(j):
                        continue
                    aporte = e * self.aristas[tuple(sorted((i, j)))].peso * ATENUACION
                    if aporte > max(nuevo.get(j, 0.0), recibida.get(j, 0.0)):
                        nuevo[j] = aporte
            frente = {j: e for j, e in nuevo.items() if e > 0.01}
            recibida.update(frente)
            for j, e in frente.items():
                energia[j] = max(energia.get(j, 0.0), e)
        self.ultima_activacion = {i: round(e, 4) for i, e in energia.items()}
        return recibida

    def reforzar(self, ids: list[str]) -> None:
        """Hebb: lo que se recupera junto se refuerza junto (solo aristas que ya existen)."""
        tocadas = []
        for i, x in enumerate(ids):
            for y in ids[i + 1:]:
                ar = self.aristas.get(tuple(sorted((x, y))))
                if ar is not None:
                    ar.refuerzo = min(1.0, ar.refuerzo + REFUERZO_HEBB * (1 - ar.peso))
                    ar.usos += 1
                    ar.actualizado = self.almacen.reloj()
                    tocadas.append(ar)
        self._guardar(tocadas)

    def olvidar(self, factor: float = OLVIDO_SUENO) -> int:
        """Al dormir: el refuerzo aprendido decae y se podan las aristas sin fuerza. Devuelve las podadas."""
        borrar = []
        for k, ar in self.aristas.items():
            ar.refuerzo *= factor
            if ar.peso < PESO_MINIMO or ar.a not in self.almacen.recuerdos or ar.b not in self.almacen.recuerdos:
                borrar.append(k)
        for k in borrar:
            ar = self.aristas.pop(k)
            self.vecinos.get(ar.a, set()).discard(ar.b)
            self.vecinos.get(ar.b, set()).discard(ar.a)
        self.almacen.p.borrar_aristas([f"{a}|{b}" for a, b in borrar])
        self.guardar_todo()
        return len(borrar)

    # ---------------------------------------------------------------- persistencia y vista
    def _guardar(self, aristas: list[Arista]) -> None:
        if aristas:
            self.almacen.p.guardar_aristas([a.fila() for a in {a.id: a for a in aristas}.values()])

    def guardar_todo(self) -> None:
        self._guardar(list(self.aristas.values()))

    def vaciar(self) -> None:
        self.aristas.clear()
        self.vecinos.clear()
        self._ents.clear()
        self.ultima_activacion = {}

    def publico(self, estados: tuple[str, ...] = ("sano", "cuarentena", "historico")) -> dict:
        nodos = [{"id": r.id, "texto": r.texto, "estado": r.estado, "categoria": r.categoria, "fuente": r.fuente,
                  "grado": len(self.vecinos.get(r.id, ())), "activacion": self.ultima_activacion.get(r.id, 0.0)}
                 for r in self.almacen.recuerdos.values() if r.estado in estados]
        ids = {n["id"] for n in nodos}
        aristas = [a.publica() for a in self.aristas.values() if a.a in ids and a.b in ids]
        return {"nodos": nodos, "aristas": aristas}
