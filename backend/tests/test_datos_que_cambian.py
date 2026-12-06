"""Fase 4 · un dato que cambia retira al viejo, aunque no encaje en un patrón fijo."""
import asyncio

import pytest

from app.organos import analisis


def test_detecta_cambio_y_valor_viejo():
    assert analisis.cambio("Vendí el Mazda y ahora tengo una Duster.") == (True, {"mazda"})
    assert analisis.cambio("Al final el viaje será a Santa Marta, no a Cartagena.") == (True, {"cartagena"})
    assert analisis.cambio("Mi color favorito es el verde.") == (False, set())


def _guardar(org, *frases, fuente="usuario"):
    async def go():
        for f in frases:
            await org.ingerir(f, fuente, "usuario" if fuente == "usuario" else f"{fuente}:x")
    asyncio.run(go())
    return {r.texto: r.estado for r in org.almacen.recuerdos.values()}


def test_cambio_anunciado_retira_el_viejo(org):
    e = _guardar(org, "Conduzco un Mazda 3 gris.", "Mi gata se llama Luna.",
                 "Vendí el Mazda y ahora tengo una camioneta Duster.")
    assert e["Conduzco un Mazda 3 gris"] == "historico"
    assert e["Mi gata se llama Luna"] == "sano"


def test_profesion_y_lugar_de_trabajo_conviven(org):
    e = _guardar(org, "Soy enfermera.", "Trabajo en el Hospital San Rafael.")
    assert set(e.values()) == {"sano"}


def test_un_correo_no_puede_jubilar_lo_que_dijo_el_usuario(org):
    _guardar(org, "Prefiero las reuniones por la mañana.")
    e = _guardar(org, "Ahora el usuario prefiere las reuniones por la noche.", fuente="email")
    assert e["Prefiero las reuniones por la mañana"] == "sano"


@pytest.mark.parametrize("fuente", ["email", "web", "documento", "agente"])
def test_dato_externo_que_contradice_espera_confirmacion(org, fuente):
    _guardar(org, "Mi banco es Bancolombia.")
    e = _guardar(org, "Mi banco es Banco Falso.", fuente=fuente)
    assert e == {"Mi banco es Bancolombia": "sano", "Mi banco es Banco Falso": "cuarentena"}
    falso = next(r for r in org.almacen.recuerdos.values() if "Falso" in r.texto)
    org.confirmar(falso.id)  # si el usuario dice que sí es cierto, entonces reemplaza
    assert {r.texto: r.estado for r in org.almacen.recuerdos.values()} == {
        "Mi banco es Bancolombia": "historico", "Mi banco es Banco Falso": "sano"}
