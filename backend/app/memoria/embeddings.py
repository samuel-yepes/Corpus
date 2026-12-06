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
# EMBEDDINGS = auto (por defecto: Gemini si hay GEMINI_API_KEY, si no léxico) | gemini | lexico | onnx.
# Si el motor pedido no está disponible (sin clave, sin red, sin modelo) se avisa y se usa el léxico:
# el organismo nunca se cae. La memoria guardada se re-vectoriza al arrancar, así que cambiar de motor es seguro.
#
# Calibración: los umbrales de los órganos se ajustaron con el embedding léxico; la similitud de un
# modelo neuronal se reescala a esa escala con a·sim + b (ver calibracion.py). Para Gemini se mide
# sola la primera vez y se guarda en data/; para ONNX la mide herramientas/calibrar_embeddings.py.
CALIBRACION_PROVISIONAL = {"a": 4.0, "b": -3.0}  # ≈ lleva 0.75 → 0 y 1 → 1
_motor = None
_calib = None  # None = sin reescalar; si no, puntos [(sim_modelo, sim_lexica), …] crecientes
_lote = None  # función opcional para vectorizar muchos textos de una vez


def _leer_calibracion(carpeta) -> tuple[float, float]:
    import json
    import logging
    from pathlib import Path

    ruta = Path(carpeta) / "calibracion.json"
    if ruta.exists():
        try:
            d = json.loads(ruta.read_text(encoding="utf-8"))
            return float(d["a"]), float(d["b"])
        except (ValueError, KeyError, TypeError) as err:
            logging.getLogger("organismo.embeddings").warning("calibracion.json inválido (%s)", err)
    logging.getLogger("organismo.embeddings").warning(
        "Embeddings ONNX sin calibrar: uso una calibración provisional. Ejecuta herramientas/calibrar_embeddings.py")
    return CALIBRACION_PROVISIONAL["a"], CALIBRACION_PROVISIONAL["b"]


def _pedido() -> str:
    from .. import config
    pedido = config.EMBEDDINGS
    if pedido == "auto":
        return "gemini" if config.GEMINI_API_KEY else "lexico"
    return pedido


def motor():
    global _motor, _calib, _lote
    if _motor is None:
        import logging
        from .. import config
        _motor, _calib, _lote = ("lexico", DIM_LEXICO, embed_lexico), None, None
        pedido = _pedido()
        try:
            if pedido == "gemini":
                from . import calibracion
                from .embeddings_gemini import EmbedderGemini
                e = EmbedderGemini(config.GEMINI_API_KEY, config.GEMINI_MODELO_EMBEDDINGS, config.GEMINI_DIM)
                _motor, _lote = ("gemini:" + e.nombre, e.dim, e.embed), e.embed_lote
                ruta = config.DATA_DIR / f"calibracion_{e.nombre}_{e.dim}.json"
                _calib = _puntos(calibracion.obtener(ruta, e.embed_lote, [[0.68, 0.0], [0.83, 0.39], [1.0, 1.0]]))
            elif pedido == "onnx":
                from .embeddings_onnx import EmbedderOnnx
                e = EmbedderOnnx(config.MODELO_EMBEDDINGS_DIR)
                _motor = ("onnx:" + e.nombre, e.dim, e.embed)
                _calib = _puntos(_leer_calibracion(config.MODELO_EMBEDDINGS_DIR))
        except Exception as err:  # sin clave, sin red, sin modelo, dependencias ausentes...
            _motor, _calib, _lote = ("lexico", DIM_LEXICO, embed_lexico), None, None
            logging.getLogger("organismo.embeddings").warning(
                "Embeddings «%s» no disponibles (%s): uso el léxico.", pedido, err)
    return _motor


def _puntos(c) -> tuple[np.ndarray, np.ndarray]:
    """Acepta una recta (a, b) o una lista de puntos [(x, y), …] y la deja como tramos."""
    if isinstance(c, tuple) and len(c) == 2 and not isinstance(c[0], (list, tuple)):
        a, b = c
        c = [[-1.0, b - a], [1.0, a + b]]
    xs, ys = zip(*sorted((float(x), float(y)) for x, y in c))
    return np.array(xs), np.array(ys)


def precargar(textos: list[str]) -> None:
    """Vectoriza muchos textos de una vez si el motor lo permite (Gemini: pocas peticiones al arrancar)."""
    motor()
    if _lote and textos:
        try:
            _lote(textos)
        except Exception as err:  # noqa: BLE001 — cada texto se intentará luego por separado
            import logging
            logging.getLogger("organismo.embeddings").warning("Precarga de embeddings falló: %s", err)


def nombre_motor() -> str:
    return motor()[0]


def DIM() -> int:  # noqa: N802 (se mantiene el nombre histórico)
    return motor()[1]


_cache: dict[tuple[str, str], np.ndarray] = {}
_CACHE_MAX = 20000


def embed(texto: str) -> np.ndarray:
    """Vector del texto, con caché: la búsqueda vuelve a comparar los mismos contextos en cada
    pregunta y sin caché el coste crecía con el tamaño de la memoria (LoCoMo: 1,5 s por pregunta)."""
    nombre, _, f = motor()
    clave = (nombre, texto)
    v = _cache.get(clave)
    if v is None:
        if len(_cache) >= _CACHE_MAX:
            _cache.clear()
        v = f(texto)
        v.flags.writeable = False  # compartido: nadie debe modificarlo en sitio
        _cache[clave] = v
    return v


def similitud_bruta(a: np.ndarray, b: np.ndarray) -> float:
    """Coseno sin calibrar (los vectores ya vienen normalizados)."""
    return float(np.dot(a, b))


def similitud(a: np.ndarray, b: np.ndarray) -> float:
    """Coseno en la escala del embedding léxico, para que los umbrales sirvan con cualquier motor."""
    motor()
    v = float(np.dot(a, b))
    if _calib is None:
        return v
    xs, ys = _calib
    if v < xs[0]:  # por debajo del primer punto: se prolonga el primer tramo
        v = ys[0] + (v - xs[0]) * (ys[1] - ys[0]) / (xs[1] - xs[0])
    else:
        v = float(np.interp(v, xs, ys))
    return max(-1.0, min(1.0, v))


def contar_tokens(texto: str) -> int:
    """Aproximación estándar: ~4 caracteres por token."""
    return max(1, round(len(texto) / 4))
