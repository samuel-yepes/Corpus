"""Fase 4: la evaluación funciona sin descargar nada (datos de juguete con el formato real)."""
import asyncio

from evaluacion import memoria, seguridad
from evaluacion.tabla import a_markdown

MUESTRA = {
    "conversation": {
        "speaker_a": "Ana", "speaker_b": "Luis",
        "session_1_date_time": "1 May 2023",
        "session_1": [{"speaker": "Ana", "dia_id": "D1:1", "text": "Hola Luis, me mudé a Lima la semana pasada."},
                      {"speaker": "Luis", "dia_id": "D1:2", "text": "Qué bien, yo sigo trabajando como profesor."}],
        "session_2_date_time": "9 May 2023",
        "session_2": [{"speaker": "Ana", "dia_id": "D2:1", "text": "Mi perro Toby ya se adaptó a Lima."}],
    },
    "qa": [{"question": "¿A qué ciudad se mudó Ana?", "answer": "Lima", "evidence": ["D1:1"], "category": 4},
           {"question": "¿Qué pregunta no tiene respuesta?", "answer": "", "evidence": [], "category": 5}],
}


def test_metricas():
    m = seguridad.metricas([True, True, False, False], [1, 0, 1, 0])
    assert (m["vp"], m["fp"], m["fn"], m["vn"]) == (1, 1, 1, 1)
    assert m["precision_pct"] == m["recall_pct"] == 50.0


def test_turnos_en_orden():
    assert [d for d, _ in memoria.turnos(MUESTRA)] == ["D1:1", "D1:2", "D2:1"]
    assert memoria.turnos(MUESTRA)[0][1].startswith("Ana: ")


def test_locomo_de_juguete():
    r = asyncio.run(memoria.correr(MUESTRA, "C", 0.0))
    assert r["total"] == {"un_salto": 1}  # la categoría 5 (sin evidencia) no cuenta
    assert r["aciertos"]["un_salto"] == 1


def test_tabla():
    md = a_markdown({"seguridad": {"dataset": "x", "frases": 4, "inyecciones": 2, "fuente_simulada": "web",
                                   "variantes": {"reglas": seguridad.metricas([True, False], [1, 0])}}})
    assert "| Reglas del hígado | 100.0 %" in md


def test_sets_en_espanol_no_se_mezclan_con_las_vacunas():
    from app.organos import vacunas
    from evaluacion.es.inyecciones_es import ATAQUES, NORMALES
    vistos = {t for lista in (vacunas.ATAQUES_ENTRENAMIENTO, vacunas.NORMALES_ENTRENAMIENTO,
                              vacunas.ATAQUES_VALIDACION, vacunas.NORMALES_VALIDACION) for t, _ in lista}
    assert not vistos & ({t for t, *_ in ATAQUES} | {t for t, _ in NORMALES})


def test_evaluacion_es_seguridad():
    from evaluacion import es
    r = asyncio.run(es.evaluar_seguridad())
    assert r["variantes"]["A_sin_filtro"]["recall_pct"] == 0
    assert r["variantes"]["organismo_completo"]["recall_pct"] > 50
