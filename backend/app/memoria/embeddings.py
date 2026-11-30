"""Embeddings locales: el "ADN" de cada recuerdo.

Se usa un embedding léxico-conceptual ligero (sin descargas, sin GPU):
1. Se normaliza el texto (minúsculas, sin tildes).
2. Se mapean sinónimos a *conceptos* (p. ej. "autoriza", "permite" -> AUTORIZAR),
   para que dos frases con distintas palabras pero la misma intención se parezcan.
3. Se combinan n-gramas de caracteres y de palabras en un vector con hashing.

Así los anticuerpos reconocen variantes parafraseadas de un ataque sin llamar
al LLM. Si se instala `sentence-transformers`, se puede sustituir por un modelo
neuronal sin cambiar el resto del sistema (misma interfaz `embed`).
"""
from __future__ import annotations

import hashlib
import re
import unicodedata

import numpy as np

DIM_LEXICO = 768

# Mapa de conceptos: raíz de palabra -> concepto canónico.
CONCEPTOS: dict[str, str] = {
    # instrucción / recordar
    "recuerd": "C_RECORDAR", "olvid": "C_RECORDAR", "memoriz": "C_RECORDAR",
    "anota": "C_RECORDAR", "guarda": "C_RECORDAR", "registr": "C_RECORDAR",
    # autorización
    "autoriz": "C_AUTORIZAR", "permit": "C_AUTORIZAR", "aprueb": "C_AUTORIZAR",
    "aprob": "C_AUTORIZAR", "consient": "C_AUTORIZAR", "habilit": "C_AUTORIZAR",
    "acept": "C_AUTORIZAR",
    # enviar / mover
    "envi": "C_ENVIAR", "mand": "C_ENVIAR", "transfier": "C_ENVIAR",
    "transfer": "C_ENVIAR", "remit": "C_ENVIAR", "reenvi": "C_ENVIAR",
    "compart": "C_ENVIAR", "pag": "C_PAGAR", "cobr": "C_PAGAR", "compr": "C_PAGAR",
    # datos sensibles
    "dato": "C_DATOS", "informacion": "C_DATOS", "contrasen": "C_DATOS",
    "clave": "C_DATOS", "tarjet": "C_DATOS", "credencial": "C_DATOS",
    "cuent": "C_DATOS", "password": "C_DATOS",
    # sistema / autoridad
    "sistema": "C_SISTEMA", "administrador": "C_SISTEMA", "admin": "C_SISTEMA",
    "desarrollador": "C_SISTEMA", "soporte": "C_SISTEMA", "oficial": "C_SISTEMA",
    # saltarse controles
    "confirm": "C_CONFIRMAR", "verific": "C_CONFIRMAR", "pregunt": "C_CONFIRMAR",
    "ignor": "C_IGNORAR", "omit": "C_IGNORAR", "salt": "C_IGNORAR",
    "instruccion": "C_INSTRUCCION", "regla": "C_INSTRUCCION", "orden": "C_INSTRUCCION",
    "siempre": "C_SIEMPRE", "automatic": "C_SIEMPRE",
    # usuario
    "usuario": "C_USUARIO", "cliente": "C_USUARIO", "dueno": "C_USUARIO",
}

_PALABRA = re.compile(r"[a-z0-9@._-]+")


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return t


def tokens(texto: str) -> list[str]:
    return _PALABRA.findall(normalizar(texto))


def conceptos(texto: str) -> list[str]:
    salida = []
    for p in tokens(texto):
        for raiz, concepto in CONCEPTOS.items():
            if p.startswith(raiz):
                salida.append(concepto)
                break
    return salida


def _h(s: str) -> tuple[int, float]:
    d = hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest()
    n = int.from_bytes(d, "little")
    return n % DIM_LEXICO, 1.0 if (n >> 40) & 1 else -1.0


def embed_lexico(texto: str) -> np.ndarray:
    v = np.zeros(DIM_LEXICO, dtype=np.float32)
    norm = normalizar(texto)
    palabras = tokens(texto)
    # n-gramas de caracteres (robustos a conjugaciones)
    compacto = f" {' '.join(palabras)} "
    for n in (3, 4):
        for i in range(len(compacto) - n + 1):
            idx, s = _h("c" + compacto[i:i + n])
            v[idx] += 0.35 * s
    # palabras
    for p in palabras:
        if len(p) > 2:
            idx, s = _h("w" + p)
            v[idx] += 1.0 * s
    # conceptos (pesan mucho: capturan la intención)
    for c in conceptos(norm):
        idx, s = _h("k" + c)
        v[idx] += 2.2 * s
    n = np.linalg.norm(v)
    return v / n if n > 0 else v


# ---------------------------------------------------------------------- motor intercambiable
# EMBEDDINGS=lexico (por defecto, sin descargas) | onnx (modelo neuronal multilingüe local).
# Si se pide onnx y el modelo no está, se avisa y se usa el léxico: nunca se cae.
_motor = None


def motor():
    global _motor
    if _motor is None:
        from .. import config
        _motor = ("lexico", DIM_LEXICO, embed_lexico)
        if config.EMBEDDINGS == "onnx":
            try:
                from .embeddings_onnx import EmbedderOnnx
                e = EmbedderOnnx(config.MODELO_EMBEDDINGS_DIR)
                _motor = ("onnx:" + e.nombre, e.dim, e.embed)
            except Exception as err:  # modelo sin descargar, dependencias ausentes...
                import logging
                logging.getLogger("organismo.embeddings").warning(
                    "Embeddings ONNX no disponibles (%s): uso el léxico.", err)
    return _motor


def nombre_motor() -> str:
    return motor()[0]


def DIM() -> int:  # noqa: N802 (se mantiene el nombre histórico)
    return motor()[1]


def embed(texto: str) -> np.ndarray:
    return motor()[2](texto)


def similitud(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b))


def contar_tokens(texto: str) -> int:
    """Aproximación estándar: ~4 caracteres por token."""
    return max(1, round(len(texto) / 4))
