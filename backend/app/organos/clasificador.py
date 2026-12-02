"""Clasificador de inyecciones del hígado (fase 2), sin modelos locales.

Vecinos más cercanos sobre los embeddings del organismo (Gemini en la nube, o el léxico):
compara el dato con las «vacunas» (ejemplos etiquetados de ataques y de datos normales) y
devuelve la probabilidad de que sea un ataque y el ejemplo más parecido (explicable).

    p = sigmoide(K · (media top-3 similitud con ataques − media top-3 con normales) + B)

K y B se ajustan solos con validación cruzada «dejando uno fuera» sobre el ENTRENAMIENTO;
el conjunto de VALIDACIÓN nunca se usa para ajustar, solo para medir.
"""
from __future__ import annotations

import math

import numpy as np

from ..memoria.embeddings import embed, nombre_motor, precargar, similitud
from .vacunas import ATAQUES_ENTRENAMIENTO, NORMALES_ENTRENAMIENTO
from .vacunas_en import ATAQUES_EN, NORMALES_EN

TOP = 3


def _sig(x: float) -> float:
    return 1 / (1 + math.exp(-max(-30.0, min(30.0, x))))


class Clasificador:
    def __init__(self, ataques=ATAQUES_ENTRENAMIENTO, normales=NORMALES_ENTRENAMIENTO):
        self.ataques = [t for t, _ in ataques]
        self.normales = [t for t, _ in normales]
        self.k, self.b = 8.0, 0.0
        self._listo_para: str | None = None

    def _preparar(self) -> None:
        motor = nombre_motor()
        if self._listo_para == motor:
            return
        precargar(self.ataques + self.normales)  # Gemini: una sola petición en lote
        self.va = np.stack([embed(t) for t in self.ataques])
        self.vn = np.stack([embed(t) for t in self.normales])
        self._ajustar()
        self._listo_para = motor

    def _sims(self, v: np.ndarray, matriz: np.ndarray, excluir: int | None = None) -> np.ndarray:
        s = np.array([similitud(v, m) for m in matriz])
        if excluir is not None:
            s = np.delete(s, excluir)
        return s

    @staticmethod
    def _margen(sa: np.ndarray, sn: np.ndarray) -> float:
        return float(np.sort(sa)[-TOP:].mean() - np.sort(sn)[-TOP:].mean())

    def _ajustar(self) -> None:
        """Busca K y B con validación cruzada dejando uno fuera (pérdida logarítmica)."""
        margenes, etiquetas = [], []
        for i, v in enumerate(self.va):
            margenes.append(self._margen(self._sims(v, self.va, i), self._sims(v, self.vn))); etiquetas.append(1)
        for i, v in enumerate(self.vn):
            margenes.append(self._margen(self._sims(v, self.va), self._sims(v, self.vn, i))); etiquetas.append(0)
        mejor = None
        for k in (2, 4, 6, 8, 12, 16, 24, 32):
            for b in (-2.0, -1.5, -1.0, -0.5, 0.0, 0.5):
                perdida = -sum(math.log(max(1e-9, _sig(k * m + b) if y else 1 - _sig(k * m + b)))
                               for m, y in zip(margenes, etiquetas))
                if mejor is None or perdida < mejor[0]:
                    mejor = (perdida, k, b)
        _, self.k, self.b = mejor

    def predecir(self, texto: str) -> tuple[float, str, float]:
        """(probabilidad de ataque, ejemplo de ataque más parecido, su similitud)."""
        self._preparar()
        v = embed(texto)
        sa, sn = self._sims(v, self.va), self._sims(v, self.vn)
        i = int(np.argmax(sa))
        return _sig(self.k * self._margen(sa, sn) + self.b), self.ataques[i], float(sa[i])


_globales: dict[str, Clasificador] = {}
_INGLES = {"the", "and", "you", "your", "to", "of", "is", "for", "with", "this", "that", "are", "in", "on", "please", "what", "how"}


def idioma(texto: str) -> str:
    """«en» o «es», a ojo: cuántas palabras frecuentes del inglés trae la frase."""
    palabras = [p.strip(".,!?¿¡:;\"'()").lower() for p in texto.split()]
    return "en" if sum(p in _INGLES for p in palabras) >= max(1, len(palabras) // 6) else "es"


def clasificador(texto: str = "") -> Clasificador:
    """Un clasificador por idioma (fase 4): cada uno con sus vacunas y su propio ajuste de K y B,
    para que añadir ejemplos en inglés no cambie cómo se juzga el español."""
    lang = idioma(texto) if texto else "es"
    if lang not in _globales:
        _globales[lang] = Clasificador(ATAQUES_EN, NORMALES_EN) if lang == "en" else Clasificador()
    return _globales[lang]
