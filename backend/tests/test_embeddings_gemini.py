"""Embeddings en la nube (Gemini): lotes, caché, normalización, calibración y respaldo al léxico."""
import io
import json
import urllib.error

import numpy as np
import pytest

from app import config
from app.llm import Limitador
from app.memoria import calibracion
from app.memoria import embeddings as emb
from app.memoria.embeddings_gemini import EmbedderGemini


class Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


@pytest.fixture
def api(monkeypatch):
    """API de Gemini falsa: vector = bolsa de letras (determinista), sin normalizar."""
    # el motor elegido es global: se guarda y se restaura entero al terminar cada prueba
    for nombre in ("_motor", "_calib", "_lote"):
        monkeypatch.setattr(emb, nombre, getattr(emb, nombre))
    estado = {"peticiones": [], "fallar": None}

    def vector(texto):
        v = np.zeros(8)
        for c in texto.lower():
            v[ord(c) % 8] += 1
        return (v * 3).tolist()

    def abrir(req, timeout):
        if estado["fallar"]:
            raise estado["fallar"]
        cuerpo = json.loads(req.data)
        estado["peticiones"].append(cuerpo)
        assert req.headers["X-goog-api-key"] == "clave-de-prueba"
        return Resp(json.dumps({"embeddings": [{"values": vector(r["content"]["parts"][0]["text"])}
                                               for r in cuerpo["requests"]]}).encode())

    monkeypatch.setattr("app.memoria.embeddings_gemini.urllib.request.urlopen", abrir)
    monkeypatch.setattr("app.llm.time.sleep", lambda _s: None)
    return estado


def nuevo(dim=8):
    return EmbedderGemini("clave-de-prueba", "gemini-embedding-001", dim, limitador=Limitador(0, 0))


def test_lote_normaliza_y_usa_la_cache(api):
    e = nuevo()
    vs = e.embed_lote(["hola", "adiós", "hola"])
    assert all(abs(np.linalg.norm(v) - 1) < 1e-5 for v in vs)
    assert np.allclose(vs[0], vs[2])
    n = len(api["peticiones"])
    e.embed("hola")
    e.embed_lote(["adiós"])
    assert len(api["peticiones"]) == n  # todo salió de la caché
    pedido = api["peticiones"][-1]["requests"][0]
    assert pedido["taskType"] == "SEMANTIC_SIMILARITY" and pedido["output_dimensionality"] == 8


def test_lotes_de_cien(api):
    e = nuevo()
    e.embed_lote([f"texto {i}" for i in range(250)])
    assert [len(p["requests"]) for p in api["peticiones"][1:]] == [100, 100, 50]


def test_si_la_api_cae_a_mitad_de_sesion_da_vector_nulo(api):
    e = nuevo()
    api["fallar"] = urllib.error.HTTPError("u", 400, "mal", {}, io.BytesIO(b""))
    v = e.embed("texto nuevo")
    assert not v.any() and e.errores == 1


def test_clave_invalida_al_arrancar_vuelve_al_lexico(api, monkeypatch):
    api["fallar"] = urllib.error.HTTPError("u", 403, "prohibido", {}, io.BytesIO(b""))
    monkeypatch.setattr(config, "EMBEDDINGS", "gemini")
    monkeypatch.setattr(config, "GEMINI_API_KEY", "clave-de-prueba")
    monkeypatch.setattr(emb, "_motor", None)
    assert emb.nombre_motor() == "lexico"


def test_auto_elige_gemini_con_clave_y_lexico_sin_ella(api, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "EMBEDDINGS", "auto")
    monkeypatch.setattr(config, "GEMINI_DIM", 8)
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "GEMINI_API_KEY", "")
    monkeypatch.setattr(emb, "_motor", None)
    assert emb.nombre_motor() == "lexico"
    monkeypatch.setattr(config, "GEMINI_API_KEY", "clave-de-prueba")
    monkeypatch.setattr(emb, "_motor", None)
    assert emb.nombre_motor() == "gemini:gemini-embedding-001"
    assert (tmp_path / "calibracion_gemini-embedding-001_8.json").exists()  # se calibró sola


def test_calibracion_hace_coincidir_las_medianas():
    sesgo = np.ones(emb.DIM_LEXICO) / np.sqrt(emb.DIM_LEXICO)

    def lote(textos):  # modelo falso que "infla" la similitud de todo, como E5 o Gemini
        out = []
        for t in textos:
            w = emb.embed_lexico(t) + 1.5 * sesgo
            out.append(w / np.linalg.norm(w))
        return out

    d = calibracion.calcular(lote)
    assert d["sin_relacion"] > 0.5
    u, p = d["lexico"]
    assert d["puntos"] == [[d["sin_relacion"], u], [d["relacionadas"], p], [1.0, 1.0]]
