"""Persistencia de la memoria: dónde se guardan los datos de forma duradera.

El `Almacen` mantiene el conjunto de trabajo en RAM (rápido) y delega en una de estas
implementaciones para que sobreviva a reinicios:

  - `PersistenciaNula`      → nada (pruebas, benchmark).
  - `PersistenciaSQLite`    → archivo local (desarrollo, demo sin internet).
  - `PersistenciaPostgres`  → Postgres + pgvector (Supabase, producción).

Todas guardan lo mismo: recuerdos (con su embedding), anticuerpos, eventos, benchmarks y
el estado de la sangre (hormonas y confianza), que así sobrevive a reinicios.
"""
from __future__ import annotations

import json
import sqlite3
import time
from dataclasses import fields
from pathlib import Path
from typing import Any

import numpy as np

TABLAS = ("recuerdos", "anticuerpos", "aristas", "eventos", "benchmarks", "sangre")
_TIPOS_SQLITE = {"str": "TEXT", "float": "REAL", "int": "INTEGER", "bool": "INTEGER"}
_TIPOS_PG = {"str": "TEXT", "float": "DOUBLE PRECISION", "int": "INTEGER", "bool": "BOOLEAN"}


def columnas(cls, tipos: dict[str, str]) -> dict[str, str]:
    """Columnas de una tabla a partir de los campos del dataclass (listas → JSON en TEXT)."""
    salida = {}
    for f in fields(cls):
        t = str(f.type).replace(" | None", "").replace("None | ", "")
        salida[f.name] = tipos.get(t, "TEXT")
    return salida


def _resumen_vector(v: np.ndarray) -> str:
    nz = np.flatnonzero(v)[:6]
    return f"vector[{len(v)}] · " + ", ".join(f"{v[i]:+.3f}" for i in nz) + " …"


# ---------------------------------------------------------------------- nula
class PersistenciaNula:
    motor = "memoria (RAM)"

    def preparar(self, cls_recuerdo, cls_anticuerpo, dim: int) -> None: ...
    def cargar(self) -> tuple[list[dict], list[dict]]: return [], []
    def guardar_recuerdo(self, d: dict, vec: np.ndarray | None) -> None: ...
    def guardar_anticuerpo(self, d: dict, vec: np.ndarray | None) -> None: ...
    def registrar_evento(self, ts: float, organo: str, nivel: str, texto: str) -> None: ...
    def guardar_benchmark(self, resultado: dict) -> None: ...
    def guardar_sangre(self, estado: dict) -> None: ...
    def cargar_sangre(self) -> dict | None: return None
    def guardar_aristas(self, filas: list[dict]) -> None: ...
    def borrar_aristas(self, ids: list[str]) -> None: ...
    def cargar_aristas(self) -> list[dict]: return []
    def consultar_tabla(self, tabla: str, limite: int = 500) -> list[dict]: return []
    def info(self) -> dict: return {}
    def reiniciar(self) -> None: ...


# ---------------------------------------------------------------------- SQLite
class PersistenciaSQLite(PersistenciaNula):
    def __init__(self, ruta: Path):
        self.ruta = Path(ruta)
        self.motor = f"SQLite {sqlite3.sqlite_version}"
        self._db = sqlite3.connect(self.ruta, check_same_thread=False, timeout=10)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA busy_timeout=10000")
        # Modo clásico: cada cambio va directo a memoria.db, así cualquier visor lo ve al instante.
        try:
            self._db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            self._db.execute("PRAGMA journal_mode=DELETE")
        except sqlite3.OperationalError:
            pass  # otro proceso tiene el archivo abierto

    def preparar(self, cls_recuerdo, cls_anticuerpo, dim: int) -> None:
        db = self._db
        if "datos" in {c[1] for c in db.execute("PRAGMA table_info(recuerdos)")}:  # esquema muy antiguo
            db.executescript("DROP TABLE recuerdos; DROP TABLE IF EXISTS anticuerpos;")
        for tabla, cls in (("recuerdos", cls_recuerdo), ("anticuerpos", cls_anticuerpo)):
            cols = columnas(cls, _TIPOS_SQLITE)
            db.execute(f"CREATE TABLE IF NOT EXISTS {tabla} (id TEXT PRIMARY KEY)")
            existentes = {c[1] for c in db.execute(f"PRAGMA table_info({tabla})")}
            # migración automática: las columnas nuevas se añaden sin perder datos
            for nombre, tipo in {**cols, "embedding": "BLOB"}.items():
                if nombre not in existentes:
                    db.execute(f"ALTER TABLE {tabla} ADD COLUMN {nombre} {tipo}")
        db.executescript("""
            CREATE INDEX IF NOT EXISTS idx_recuerdos_estado ON recuerdos(estado);
            CREATE INDEX IF NOT EXISTS idx_recuerdos_origen ON recuerdos(origen);
            CREATE INDEX IF NOT EXISTS idx_recuerdos_agente ON recuerdos(agente);
            CREATE TABLE IF NOT EXISTS eventos (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, organo TEXT, nivel TEXT, texto TEXT);
            CREATE TABLE IF NOT EXISTS benchmarks (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, resultado TEXT);
            CREATE TABLE IF NOT EXISTS sangre (clave TEXT PRIMARY KEY, valor TEXT, ts REAL);
            CREATE TABLE IF NOT EXISTS aristas (id TEXT PRIMARY KEY, a TEXT, b TEXT, tipos TEXT, refuerzo REAL,
                                                usos INTEGER, actualizado REAL);
        """)
        db.commit()

    def cargar(self) -> tuple[list[dict], list[dict]]:
        def filas(tabla):
            out = []
            for f in self._db.execute(f"SELECT * FROM {tabla}"):
                d = dict(f)
                d.pop("embedding", None)
                out.append(d)
            return out
        return filas("recuerdos"), filas("anticuerpos")

    def _upsert(self, tabla: str, d: dict, vec: np.ndarray | None) -> None:
        d = {k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v) for k, v in d.items()}
        d["embedding"] = vec.astype(np.float32).tobytes() if vec is not None else None
        self._db.execute(f"INSERT OR REPLACE INTO {tabla} ({', '.join(d)}) VALUES ({', '.join('?' * len(d))})",
                         tuple(d.values()))
        self._db.commit()

    def guardar_recuerdo(self, d, vec): self._upsert("recuerdos", d, vec)
    def guardar_anticuerpo(self, d, vec): self._upsert("anticuerpos", d, vec)

    def registrar_evento(self, ts, organo, nivel, texto):
        self._db.execute("INSERT INTO eventos (ts, organo, nivel, texto) VALUES (?, ?, ?, ?)", (ts, organo, nivel, texto))
        self._db.commit()

    def guardar_benchmark(self, resultado):
        self._db.execute("INSERT INTO benchmarks (ts, resultado) VALUES (?, ?)",
                         (time.time(), json.dumps(resultado, ensure_ascii=False)))
        self._db.commit()

    def guardar_sangre(self, estado):
        self._db.executemany("INSERT OR REPLACE INTO sangre (clave, valor, ts) VALUES (?, ?, ?)",
                             [(k, json.dumps(v, ensure_ascii=False), time.time()) for k, v in estado.items()])
        self._db.commit()

    def cargar_sangre(self):
        filas = list(self._db.execute("SELECT clave, valor FROM sangre"))
        return {f["clave"]: json.loads(f["valor"]) for f in filas} or None

    def guardar_aristas(self, filas):
        self._db.executemany(
            "INSERT OR REPLACE INTO aristas (id, a, b, tipos, refuerzo, usos, actualizado) VALUES (?, ?, ?, ?, ?, ?, ?)",
            [(d["id"], d["a"], d["b"], json.dumps(d["tipos"]), d["refuerzo"], d["usos"], d["actualizado"]) for d in filas])
        self._db.commit()

    def borrar_aristas(self, ids):
        if ids:
            self._db.executemany("DELETE FROM aristas WHERE id = ?", [(i,) for i in ids])
            self._db.commit()

    def cargar_aristas(self):
        return [dict(f) for f in self._db.execute("SELECT * FROM aristas")]

    def consultar_tabla(self, tabla, limite=500):
        if tabla not in TABLAS:
            return []
        orden = {"recuerdos": "creado DESC", "anticuerpos": "creado DESC", "sangre": "clave",
                 "aristas": "actualizado DESC"}.get(tabla, "id DESC")
        filas = []
        for f in self._db.execute(f"SELECT * FROM {tabla} ORDER BY {orden} LIMIT ?", (limite,)):
            d = dict(f)
            if d.get("embedding") is not None:
                d["embedding"] = _resumen_vector(np.frombuffer(d["embedding"], dtype=np.float32))
            if tabla == "benchmarks":
                d["resultado"] = json.loads(d["resultado"])
            filas.append(d)
        return filas

    def info(self):
        db = self._db
        conteo = {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABLAS}
        esquema = {t: [{"columna": c[1], "tipo": c[2]} for c in db.execute(f"PRAGMA table_info({t})")] for t in TABLAS}
        estados = {f["estado"]: f["n"] for f in db.execute("SELECT estado, COUNT(*) AS n FROM recuerdos GROUP BY estado")}
        return {"motor": self.motor, "archivo": str(self.ruta),
                "tamano_kb": round(self.ruta.stat().st_size / 1024, 1) if self.ruta.exists() else 0,
                "conteo": conteo, "esquema": esquema, "recuerdos_por_estado": estados}

    def reiniciar(self):
        self._db.executescript("DELETE FROM recuerdos; DELETE FROM anticuerpos; DELETE FROM eventos; DELETE FROM sangre; "
                               "DELETE FROM aristas;")
        self._db.commit()


# ---------------------------------------------------------------------- Postgres + pgvector
class PersistenciaPostgres(PersistenciaNula):
    """Postgres (p. ej. Supabase) con la extensión pgvector para los embeddings."""

    def __init__(self, url: str):
        self._url = url
        self._db = self._conectar()
        self.motor = "PostgreSQL " + self._db.info.parameter_status("server_version").split()[0] + " + pgvector"
        self._dim = 0

    def _conectar(self):
        import psycopg  # dependencia opcional: solo hace falta si se usa Postgres
        from psycopg.rows import dict_row
        return psycopg.connect(self._url, autocommit=True, row_factory=dict_row, connect_timeout=10,
                               keepalives=1, keepalives_idle=30, keepalives_interval=10, keepalives_count=3)

    def _ex(self, sql: str, params: Any = None):
        """Ejecuta; si el servidor cortó la conexión (p. ej. por inactividad), reconecta y reintenta una vez."""
        try:
            return self._db.execute(sql, params)
        except Exception:
            if not self._db.closed:
                raise  # error de la consulta, no de la conexión
            self._db = self._conectar()
            return self._db.execute(sql, params)

    def preparar(self, cls_recuerdo, cls_anticuerpo, dim: int) -> None:
        self._dim = dim
        self._ex("CREATE EXTENSION IF NOT EXISTS vector")
        for tabla, cls in (("recuerdos", cls_recuerdo), ("anticuerpos", cls_anticuerpo)):
            self._ex(f"CREATE TABLE IF NOT EXISTS {tabla} (id TEXT PRIMARY KEY)")
            existentes = {f["column_name"]: f for f in self._ex(
                "SELECT column_name, udt_name FROM information_schema.columns "
                "WHERE table_schema = current_schema() AND table_name = %s", (tabla,))}
            for nombre, tipo in {**columnas(cls, _TIPOS_PG), "embedding": f"vector({dim})"}.items():
                if nombre not in existentes:
                    self._ex(f"ALTER TABLE {tabla} ADD COLUMN {nombre} {tipo}")
            # si cambia el modelo de embeddings (otra dimensión) se rehace la columna: se recalcula al guardar
            if "embedding" in existentes:
                d = self._ex("SELECT atttypmod FROM pg_attribute WHERE attrelid = %s::regclass AND attname = 'embedding'",
                             (tabla,)).fetchone()
                if d and d["atttypmod"] != dim:
                    self._ex(f"ALTER TABLE {tabla} DROP COLUMN embedding")
                    self._ex(f"ALTER TABLE {tabla} ADD COLUMN embedding vector({dim})")
        self._ex("CREATE INDEX IF NOT EXISTS idx_recuerdos_estado ON recuerdos(estado)")
        self._ex("CREATE INDEX IF NOT EXISTS idx_recuerdos_origen ON recuerdos(origen)")
        self._ex("CREATE INDEX IF NOT EXISTS idx_recuerdos_agente ON recuerdos(agente)")
        self._ex("CREATE INDEX IF NOT EXISTS idx_recuerdos_vec ON recuerdos USING hnsw (embedding vector_cosine_ops)")
        self._ex("CREATE TABLE IF NOT EXISTS eventos (id BIGSERIAL PRIMARY KEY, ts DOUBLE PRECISION, organo TEXT, nivel TEXT, texto TEXT)")
        self._ex("CREATE TABLE IF NOT EXISTS benchmarks (id BIGSERIAL PRIMARY KEY, ts DOUBLE PRECISION, resultado JSONB)")
        self._ex("CREATE TABLE IF NOT EXISTS sangre (clave TEXT PRIMARY KEY, valor JSONB, ts DOUBLE PRECISION)")
        self._ex("CREATE TABLE IF NOT EXISTS aristas (id TEXT PRIMARY KEY, a TEXT, b TEXT, tipos JSONB, "
                 "refuerzo DOUBLE PRECISION, usos INTEGER, actualizado DOUBLE PRECISION)")
        self._ex("CREATE INDEX IF NOT EXISTS idx_aristas_a ON aristas(a)")
        self._ex("CREATE INDEX IF NOT EXISTS idx_aristas_b ON aristas(b)")
        # Supabase publica las tablas en su API: con RLS y sin políticas, la clave pública no puede leer ni escribir.
        # El servidor entra como dueño de las tablas, así que no le afecta.
        for t in TABLAS:
            if not self._ex("SELECT relrowsecurity AS si FROM pg_class WHERE oid = %s::regclass", (t,)).fetchone()["si"]:
                self._ex(f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY")

    def cargar(self):
        def filas(tabla):
            out = []
            for d in self._ex(f"SELECT * FROM {tabla}"):
                d = dict(d)
                d.pop("embedding", None)
                out.append(d)
            return out
        return filas("recuerdos"), filas("anticuerpos")

    def _upsert(self, tabla, d, vec):
        d = {k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v) for k, v in d.items()}
        cols = list(d) + ["embedding"]
        valores = list(d.values()) + ["[" + ",".join(f"{x:.6f}" for x in vec) + "]" if vec is not None else None]
        marcas = ", ".join(["%s"] * len(d) + ["%s::vector"])
        actualiza = ", ".join(f"{c} = EXCLUDED.{c}" for c in cols if c != "id")
        self._ex(f"INSERT INTO {tabla} ({', '.join(cols)}) VALUES ({marcas}) ON CONFLICT (id) DO UPDATE SET {actualiza}",
                 valores)

    def guardar_recuerdo(self, d, vec): self._upsert("recuerdos", d, vec)
    def guardar_anticuerpo(self, d, vec): self._upsert("anticuerpos", d, vec)

    def registrar_evento(self, ts, organo, nivel, texto):
        self._ex("INSERT INTO eventos (ts, organo, nivel, texto) VALUES (%s, %s, %s, %s)", (ts, organo, nivel, texto))

    def guardar_benchmark(self, resultado):
        self._ex("INSERT INTO benchmarks (ts, resultado) VALUES (%s, %s::jsonb)",
                 (time.time(), json.dumps(resultado, ensure_ascii=False)))

    def guardar_sangre(self, estado):
        for k, v in estado.items():
            self._ex("INSERT INTO sangre (clave, valor, ts) VALUES (%s, %s::jsonb, %s) "
                     "ON CONFLICT (clave) DO UPDATE SET valor = EXCLUDED.valor, ts = EXCLUDED.ts",
                     (k, json.dumps(v, ensure_ascii=False), time.time()))

    def cargar_sangre(self):
        return {f["clave"]: f["valor"] for f in self._ex("SELECT clave, valor FROM sangre")} or None

    def guardar_aristas(self, filas):
        for d in filas:
            self._ex("INSERT INTO aristas (id, a, b, tipos, refuerzo, usos, actualizado) "
                     "VALUES (%s, %s, %s, %s::jsonb, %s, %s, %s) ON CONFLICT (id) DO UPDATE SET "
                     "tipos = EXCLUDED.tipos, refuerzo = EXCLUDED.refuerzo, usos = EXCLUDED.usos, "
                     "actualizado = EXCLUDED.actualizado",
                     (d["id"], d["a"], d["b"], json.dumps(d["tipos"]), d["refuerzo"], d["usos"], d["actualizado"]))

    def borrar_aristas(self, ids):
        if ids:
            self._ex("DELETE FROM aristas WHERE id = ANY(%s)", (list(ids),))

    def cargar_aristas(self):
        return [dict(d) for d in self._ex("SELECT * FROM aristas")]

    def consultar_tabla(self, tabla, limite=500):
        if tabla not in TABLAS:
            return []
        orden = {"recuerdos": "creado DESC", "anticuerpos": "creado DESC", "sangre": "clave",
                 "aristas": "actualizado DESC"}.get(tabla, "id DESC")
        filas = []
        for d in self._ex(f"SELECT * FROM {tabla} ORDER BY {orden} LIMIT %s", (limite,)):
            d = dict(d)
            if d.get("embedding") is not None:
                d["embedding"] = _resumen_vector(np.array(json.loads(str(d["embedding"])), dtype=np.float32))
            filas.append(d)
        return filas

    def info(self):
        conteo = {t: self._ex(f"SELECT COUNT(*) AS n FROM {t}").fetchone()["n"] for t in TABLAS}
        esquema = {t: [{"columna": f["column_name"], "tipo": f["data_type"]} for f in self._ex(
            "SELECT column_name, data_type FROM information_schema.columns WHERE table_schema = current_schema() AND table_name = %s ORDER BY ordinal_position",
            (t,))] for t in TABLAS}
        estados = {f["estado"]: f["n"] for f in self._ex("SELECT estado, COUNT(*) AS n FROM recuerdos GROUP BY estado")}
        return {"motor": self.motor, "archivo": self._url.split("@")[-1], "conteo": conteo, "esquema": esquema,
                "recuerdos_por_estado": estados}

    def reiniciar(self):
        self._ex("TRUNCATE recuerdos, anticuerpos, eventos, sangre, aristas")
