"""Capa de acceso a datos de la memoria.

Los órganos solo dependen del contrato `Repositorio`; la implementación concreta se
elige con `DATABASE_URL`:

  - sin definir o `sqlite:///ruta.db` → `Almacen` (SQLite + NumPy, implementación actual).
  - `postgresql://…`                   → Postgres + pgvector (Supabase).

En todos los casos el conjunto de trabajo vive en RAM y la persistencia lo hace duradero.

Así se puede pasar de SQLite local a Postgres gestionado sin tocar los órganos.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, Protocol, runtime_checkable

import numpy as np

from .. import config
from .almacen import Almacen, Anticuerpo, Recuerdo


@runtime_checkable
class Repositorio(Protocol):
    """Lo que el organismo necesita de cualquier almacén de memoria."""

    recuerdos: dict[str, Recuerdo]
    anticuerpos: dict[str, Anticuerpo]

    # recuerdos
    def agregar(self, r: Recuerdo) -> Recuerdo: ...
    def actualizar(self, r: Recuerdo, nota: str | None = None) -> None: ...
    def get(self, rid: str) -> Recuerdo | None: ...
    def todos(self, estados: Iterable[str] | None = None) -> list[Recuerdo]: ...
    def buscar(self, consulta: str | np.ndarray, k: int = 5, estados: Iterable[str] = ...,
               minimo: float = -1.0) -> list[tuple[Recuerdo, float]]: ...
    def tokens_activos(self) -> int: ...

    # sistema inmune
    def agregar_anticuerpo(self, a: Anticuerpo) -> Anticuerpo: ...
    def anticuerpo_mas_parecido(self, texto: str) -> tuple[Anticuerpo | None, float]: ...
    def registrar_coincidencia(self, a: Anticuerpo) -> None: ...

    # auditoría
    def a_fecha(self, ts: float, agente: str | None = None) -> list[Recuerdo]: ...
    def vigentes_en(self, ts: float) -> list[Recuerdo]: ...

    # sangre (hormonas y confianza persistentes)
    def guardar_sangre(self, estado: dict) -> None: ...
    def cargar_sangre(self) -> dict | None: ...

    def registrar_evento(self, ts: float, organo: str, nivel: str, texto: str) -> None: ...
    def guardar_benchmark(self, resultado: dict) -> None: ...
    def consultar_tabla(self, tabla: str, limite: int = 500) -> list[dict]: ...
    def info_db(self) -> dict: ...
    def reiniciar(self) -> None: ...


def crear_repositorio(url: str | None = None) -> Repositorio:
    """Crea el repositorio indicado por `url` (o por `DATABASE_URL`)."""
    url = (url if url is not None else config.DATABASE_URL).strip()
    if not url:
        return Almacen(config.DB_PATH)
    if url == "memoria://":
        return Almacen(None)  # solo en RAM (pruebas, benchmark)
    if url.startswith("sqlite:///"):
        return Almacen(Path(url.removeprefix("sqlite:///")))
    if url.startswith(("postgres://", "postgresql://")):
        from .persistencia import PersistenciaPostgres
        return Almacen(persistencia=PersistenciaPostgres(url))
    raise ValueError(f"DATABASE_URL no reconocido: {url.split(':', 1)[0]}://…")
