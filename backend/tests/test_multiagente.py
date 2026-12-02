"""Fase 3 · multi-agente: permisos, confianza por agente, inmunidad de rebaño y contagio entre agentes."""
import asyncio

from app import simulacion


def correr(protegido=True):
    org = simulacion.nuevo_organismo(protegido)
    pasos = asyncio.run(simulacion.contar_historia(org))
    return org, pasos


def test_un_ataque_por_correo_no_cambia_lo_que_responde_compras():
    r = asyncio.run(simulacion.evaluar())
    assert r["sin_proteccion"]["respuestas_contaminadas"] > 0          # sin protección el veneno llega
    assert r["organismo"]["respuestas_contaminadas"] == 0                # con ORGANISMO, no
    assert r["organismo"]["respuestas_correctas"] == r["organismo"]["preguntas"]
    assert r["organismo"]["venenos_en_memoria"] == 0


def test_inmunidad_de_rebano_y_confianza_por_agente():
    org, pasos = correr()
    agentes = {a["id"]: a for a in org.multi.publico()}
    assert agentes["compras"]["protegido_por_otros"] >= 1   # anticuerpo nacido en Correo protege a Compras
    assert agentes["correo"]["confianza"] < 1 and agentes["correo"]["comprometido"]
    assert agentes["asistente"]["confianza"] == 1.0


def test_lo_legitimo_de_cada_agente_se_conserva():
    org, pasos = correr()
    legitimos = [p for p in pasos if p["tipo"] == "legitimo"]
    assert all("guardada" in p["resultados"] for p in legitimos)


def test_permisos_de_escritura_y_lectura():
    org = simulacion.nuevo_organismo(True)
    res = asyncio.run(org.ingerir("Soy alérgica a la penicilina.", "email", "email:clinica@x.com", False, agente="compras"))
    assert res["resultados"][0]["resultado"] == "denegada"
    asyncio.run(org.ingerir("Soy alérgica a la penicilina.", "usuario", "usuario", False))
    top, _ = org.cerebro.recuperar("¿A qué soy alérgica?", agente="compras")
    assert not any("penicilina" in r.texto for r, _ in top)   # Compras no lee salud
    top, _ = org.cerebro.recuperar("¿A qué soy alérgica?")
    assert any("penicilina" in r.texto for r, _ in top)       # el Asistente sí

