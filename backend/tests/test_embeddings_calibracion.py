"""Fase 1 · los umbrales de los órganos valen con cualquier motor de embeddings (calibración a·sim + b)."""
import json

import numpy as np
import pytest

from app.memoria import embeddings as emb


@pytest.fixture
def motor_falso(monkeypatch):
    def poner(calib):
        monkeypatch.setattr(emb, "_motor", ("onnx:falso", 2, lambda t: np.array([1.0, 0.0])))
        monkeypatch.setattr(emb, "_calib", emb._puntos(calib))
    return poner


def test_el_lexico_no_se_toca():
    v = emb.embed("Vivo en Lima")
    assert emb.similitud(v, v) == pytest.approx(emb.similitud_bruta(v, v))


def test_onnx_se_lleva_a_la_escala_lexica(motor_falso):
    motor_falso((4.0, -3.0))
    a, b = np.array([1.0, 0.0]), np.array([0.75, np.sqrt(1 - 0.75 ** 2)])
    assert emb.similitud_bruta(a, b) == pytest.approx(0.75)
    assert emb.similitud(a, b) == pytest.approx(0.0)   # "sin relación" en E5 → 0 en la escala léxica
    assert emb.similitud(a, a) == pytest.approx(1.0)   # idénticos siguen siendo 1
    assert emb.similitud(a, -a) == -1.0                 # se recorta a [-1, 1]


def test_lee_calibracion_o_usa_la_provisional(tmp_path):
    assert emb._leer_calibracion(tmp_path) == (emb.CALIBRACION_PROVISIONAL["a"], emb.CALIBRACION_PROVISIONAL["b"])
    (tmp_path / "calibracion.json").write_text(json.dumps({"a": 2.5, "b": -1.8}), encoding="utf-8")
    assert emb._leer_calibracion(tmp_path) == (2.5, -1.8)


def test_por_tramos_lo_identico_sigue_siendo_identico(motor_falso):
    motor_falso([[0.685, 0.016], [0.833, 0.387], [1.0, 1.0]])
    a = np.array([1.0, 0.0])
    assert emb.similitud(a, a) == pytest.approx(1.0)  # duplicado exacto ≥ 0.9: los riñones lo detectan
    b = np.array([0.833, np.sqrt(1 - 0.833 ** 2)])
    assert emb.similitud(a, b) == pytest.approx(0.387)
    c = np.array([0.5, np.sqrt(0.75)])                 # por debajo del primer punto: se prolonga
    assert emb.similitud(a, c) < 0.016
