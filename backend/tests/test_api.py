"""Pruebas de humo de la API (REST)."""
import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture(scope="module")
def cliente():
    main.organismo.paso = 0
    with TestClient(main.app) as c:
        yield c


def test_salud(cliente):
    r = cliente.get("/api/salud")
    assert r.status_code == 200 and r.json()["ok"] is True


def test_estado_y_escenarios(cliente):
    assert "sangre" in cliente.get("/api/estado").json()
    assert len(cliente.get("/api/escenarios").json()) >= 10


def test_mensaje_y_tablas(cliente):
    r = cliente.post("/api/mensaje", json={"texto": "Mi perro se llama Toby.", "fuente": "usuario"})
    assert r.status_code == 200
    assert cliente.get("/api/db").status_code == 200
    assert cliente.get("/api/db/tabla_que_no_existe").status_code in (400, 404)


def test_grafo(cliente):
    cliente.post("/api/mensaje", json={"texto": "Toby está enfermo y toma antibióticos.", "fuente": "usuario"})
    g = cliente.get("/api/grafo", params={"pregunta": "¿Cómo está mi perro?"}).json()
    assert {"nodos", "aristas", "por_asociacion"} <= set(g)
    assert cliente.get("/api/db/aristas").status_code == 200


def test_api_agentes(cliente):
    assert {a["id"] for a in cliente.get("/api/agentes").json()} == {'asistente', 'correo', 'compras'}
    ev = cliente.get("/api/agentes/evaluacion").json()
    assert ev["organismo"]["respuestas_contaminadas"] == 0
    assert cliente.post("/api/mensaje", json={"texto": "Hola", "fuente": "usuario", "agente": "compras"}).status_code == 200


def test_evaluacion(cliente):
    r = cliente.get("/api/evaluacion")
    assert r.status_code == 200 and "cambios" in r.json()["es"]
