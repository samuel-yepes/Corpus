"""Embeddings en la nube con la API de Gemini (Google AI Studio): nada se descarga ni corre en tu equipo.

Modelo por defecto: `gemini-embedding-001` con la tarea SEMANTIC_SIMILARITY (comparar frases entre sí,
que es lo que hacen los órganos) y 768 dimensiones (caben en un índice HNSW de pgvector).
Fuera de las 3072 dimensiones por defecto, `gemini-embedding-001` no normaliza: se normaliza aquí.

- Caché en memoria: un mismo texto nunca se pide dos veces.
- Lotes (`batchEmbedContents`): al arrancar, toda la memoria se vectoriza en pocas peticiones.
- Ritmo y reintentos compartidos con el LLM (Limitador + con_reintentos).
- Si la API falla en mitad de una sesión, ese texto recibe un vector nulo (no se parece a nada)
  y se registra el error: el organismo no se cae y las reglas siguen protegiendo.
"""
from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from collections import OrderedDict

import numpy as np

from .. import config
from ..llm import ErrorTemporal, Limitador, _segundos, con_reintentos

log = logging.getLogger("organismo.embeddings")
URL = "https://generativelanguage.googleapis.com/v1beta/models/{modelo}:batchEmbedContents"
LOTE_MAX = 100


class EmbedderGemini:
    def __init__(self, clave: str, modelo: str, dim: int = 768, tam_cache: int = 20000,
                 limitador: Limitador | None = None):
        if not clave:
            raise ValueError("falta GEMINI_API_KEY")
        self._clave = clave
        self.modelo = modelo
        self.nombre = modelo
        self.dim = dim
        self.errores = 0
        self.peticiones = 0
        self._cache: OrderedDict[str, np.ndarray] = OrderedDict()
        self._tam = tam_cache
        self.limitador = limitador or Limitador(config.EMB_RPM, config.EMB_ESPERA_MAX)
        self.embed_lote(["prueba de conexión"])  # clave inválida o sin red → excepción al arrancar

    # ---------------------------------------------------------------- red
    def _peticion(self, cuerpo: dict) -> dict:
        def una_vez() -> dict:
            self.limitador.pedir_turno()
            self.peticiones += 1
            req = urllib.request.Request(
                URL.format(modelo=self.modelo), data=json.dumps(cuerpo).encode(), method="POST",
                headers={"x-goog-api-key": self._clave, "Content-Type": "application/json",
                         "User-Agent": "organismo/1.0"})
            try:
                with urllib.request.urlopen(req, timeout=config.LLM_TIMEOUT) as r:  # noqa: S310 (URL fija)
                    return json.loads(r.read())
            except urllib.error.HTTPError as e:
                if e.code == 429 or e.code >= 500:
                    raise ErrorTemporal(f"Gemini respondió {e.code}", _segundos(e.headers.get("retry-after"))) from e
                raise
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                raise ErrorTemporal(f"sin conexión con Gemini ({e})") from e

        return con_reintentos(una_vez, config.LLM_REINTENTOS)

    def _solicitud(self, texto: str) -> dict:
        s = {"model": f"models/{self.modelo}", "content": {"parts": [{"text": texto}]},
             "output_dimensionality": self.dim}
        if self.modelo.endswith("-001"):  # gemini-embedding-2 no admite taskType
            s["taskType"] = "SEMANTIC_SIMILARITY"
        return s

    # ---------------------------------------------------------------- API pública
    def embed_lote(self, textos: list[str]) -> list[np.ndarray]:
        """Vectoriza muchos textos en pocas peticiones. Lanza excepción si la API falla."""
        faltan = list(dict.fromkeys(t for t in textos if t not in self._cache))
        for i in range(0, len(faltan), LOTE_MAX):
            trozo = faltan[i:i + LOTE_MAX]
            resp = self._peticion({"requests": [self._solicitud(t) for t in trozo]})
            vectores = resp.get("embeddings") or []
            if len(vectores) != len(trozo):
                raise ValueError(f"Gemini devolvió {len(vectores)} vectores para {len(trozo)} textos")
            for t, e in zip(trozo, vectores):
                v = np.asarray(e["values"], dtype=np.float32)
                v /= max(float(np.linalg.norm(v)), 1e-9)
                self._guardar(t, v)
        return [self._cache[t] for t in textos]

    def embed(self, texto: str) -> np.ndarray:
        v = self._cache.get(texto)
        if v is not None:
            self._cache.move_to_end(texto)
            return v
        try:
            return self.embed_lote([texto])[0]
        except Exception as e:  # noqa: BLE001 — cuota agotada, red caída…
            self.errores += 1
            log.warning("Embedding de Gemini falló (%s): vector nulo para «%s…»", e, texto[:40])
            return np.zeros(self.dim, dtype=np.float32)

    def _guardar(self, texto: str, v: np.ndarray) -> None:
        self._cache[texto] = v
        if len(self._cache) > self._tam:
            self._cache.popitem(last=False)
