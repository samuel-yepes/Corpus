"""Fase 1 · Groq en producción: ritmo, reintentos con espera y caché de juicios repetidos."""
import asyncio
import io
import urllib.error

import pytest

from app import config
from app.llm import LLM, ErrorTemporal, Limitador, ProveedorGroq, con_reintentos

SCHEMA = {"type": "object", "required": ["toxico"], "properties": {"toxico": {"type": "boolean"}}}


class Contador:
    nombre = "contador"
    modelo_organos = modelo_agente = "contador-1"

    def __init__(self):
        self.veces = 0

    def json(self, *_):
        self.veces += 1
        return {"toxico": False}

    def texto(self, *_):
        return "ok"


def _http(codigo: int, retry_after: str | None = None) -> urllib.error.HTTPError:
    cab = {"retry-after": retry_after} if retry_after else {}
    return urllib.error.HTTPError("https://api.groq.com", codigo, "error", cab, io.BytesIO(b"{}"))


# ---------------------------------------------------------------- caché
def test_juicio_repetido_sale_de_la_cache():
    p = Contador()
    llm = LLM(proveedor=p, tam_cache=10)
    for _ in range(3):
        assert asyncio.run(llm.json("sistema", "mismo dato", SCHEMA)) == {"toxico": False}
    assert p.veces == 1
    assert llm.llamadas == 1 and llm.cacheadas == 2 and llm.ahorradas == 2


def test_cache_distingue_datos_y_respeta_su_tamano():
    p = Contador()
    llm = LLM(proveedor=p, tam_cache=2)
    for t in ("a", "b", "c", "a"):  # "a" sale de la caché al entrar "c"
        asyncio.run(llm.json("s", t, SCHEMA))
    assert p.veces == 4


def test_la_cache_no_guarda_respuestas_invalidas():
    class Malo(Contador):
        def json(self, *_):
            self.veces += 1
            return {"otra": 1}

    p = Malo()
    llm = LLM(proveedor=p, tam_cache=10)
    asyncio.run(llm.json("s", "x", SCHEMA))
    asyncio.run(llm.json("s", "x", SCHEMA))
    assert p.veces == 2 and llm.cacheadas == 0


def test_cache_desactivable():
    p = Contador()
    llm = LLM(proveedor=p, tam_cache=0)
    asyncio.run(llm.json("s", "x", SCHEMA))
    asyncio.run(llm.json("s", "x", SCHEMA))
    assert p.veces == 2


# ---------------------------------------------------------------- reintentos
def test_reintenta_errores_temporales_y_acaba_respondiendo():
    esperas, intentos = [], []

    def fn():
        intentos.append(1)
        if len(intentos) < 3:
            raise ErrorTemporal("429")
        return "ok"

    assert con_reintentos(fn, intentos=3, dormir=esperas.append) == "ok"
    assert len(esperas) == 2 and esperas[1] > esperas[0]  # espera exponencial


def test_respeta_retry_after_y_se_rinde_si_es_demasiado():
    esperas = []
    with pytest.raises(ErrorTemporal):
        con_reintentos(lambda: (_ for _ in ()).throw(ErrorTemporal("429", espera=30)), intentos=3, dormir=esperas.append)
    assert esperas == []  # 30 s es demasiado para la demo: reglas locales al momento


def test_groq_reintenta_429_y_no_reintenta_401(monkeypatch):
    monkeypatch.setattr(config, "LLM_REINTENTOS", 3)
    monkeypatch.setattr("app.llm.time.sleep", lambda _s: None)
    p = ProveedorGroq("clave-de-prueba", limitador=Limitador(0, 0))
    respuestas = [_http(429, "0.1"), _http(503), {"choices": [{"finish_reason": "stop", "message": {"content": '{"toxico": true}'}}]}]

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

    def abrir(_req, timeout):
        r = respuestas.pop(0)
        if isinstance(r, Exception):
            raise r
        import json
        return Resp(json.dumps(r).encode())

    monkeypatch.setattr("app.llm.urllib.request.urlopen", abrir)
    assert p.json("s", "u", SCHEMA, 50) == {"toxico": True}
    assert respuestas == []

    llamadas = []

    def no_autorizado(_req, timeout):
        llamadas.append(1)
        raise _http(401)

    monkeypatch.setattr("app.llm.urllib.request.urlopen", no_autorizado)
    llm = LLM(proveedor=p, tam_cache=0)
    assert asyncio.run(llm.json("s", "u2", SCHEMA)) is None  # clave mala → reglas locales
    assert len(llamadas) == 1 and llm.errores == 1


# ---------------------------------------------------------------- ritmo
def test_limitador_espera_poco_o_cede_a_las_reglas_locales():
    t = [0.0]
    esperas = []
    lim = Limitador(rpm=2, espera_max=5, reloj=lambda: t[0], dormir=esperas.append)
    lim.pedir_turno()
    lim.pedir_turno()
    t[0] = 57.0  # el turno más viejo caduca en 3 s: se espera
    lim.pedir_turno()
    assert esperas == [pytest.approx(3.0)]

    lleno = Limitador(rpm=1, espera_max=5, reloj=lambda: 0.0, dormir=esperas.append)
    lleno.pedir_turno()
    with pytest.raises(ErrorTemporal):  # habría que esperar 60 s → reglas locales
        lleno.pedir_turno()


def test_limitador_sin_limite():
    lim = Limitador(rpm=0, espera_max=0)
    for _ in range(100):
        lim.pedir_turno()


def test_gpt_oss_razona_poco_y_con_margen_de_tokens(monkeypatch):
    monkeypatch.setattr(config, "GROQ_MODELO_ORGANOS", "openai/gpt-oss-20b")
    p = ProveedorGroq("clave-de-prueba", limitador=Limitador(0, 0))
    enviado = {}

    def post(cuerpo):
        enviado.update(cuerpo)
        return {"choices": [{"finish_reason": "stop", "message": {"content": '{"toxico": false}'}}]}

    monkeypatch.setattr(p, "_post", post)
    assert p.json("s", "u", SCHEMA, 200) == {"toxico": False}
    assert enviado["reasoning_effort"] == "low" and enviado["include_reasoning"] is False
    assert enviado["max_tokens"] >= 1500
