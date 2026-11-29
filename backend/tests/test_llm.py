"""La fachada LLM nunca rompe el organismo: un proveedor que falla o responde mal → respaldo local."""
import asyncio

from app import config
from app.llm import LLM, ProveedorGroq, cumple_esquema, elegir_proveedor

SCHEMA = {"type": "object", "required": ["contradice"], "properties": {"contradice": {"type": "boolean"}}}


class Falso:
    nombre = "falso"
    modelo_organos = modelo_agente = "falso-1"

    def __init__(self, respuesta=None, error=None):
        self.respuesta, self.error = respuesta, error

    def json(self, *_):
        if self.error:
            raise self.error
        return self.respuesta

    def texto(self, *_):
        if self.error:
            raise self.error
        return "hola"


def test_cumple_esquema():
    assert cumple_esquema({"contradice": True}, SCHEMA)
    assert not cumple_esquema({}, SCHEMA)
    assert not cumple_esquema({"contradice": "sí"}, SCHEMA)
    assert not cumple_esquema(["x"], SCHEMA)


def test_json_valido_pasa():
    llm = LLM(proveedor=Falso({"contradice": False}))
    assert asyncio.run(llm.json("s", "u", SCHEMA)) == {"contradice": False}
    assert llm.modo == "falso" and llm.errores == 0


def test_json_incompleto_vuelve_a_reglas_locales():
    llm = LLM(proveedor=Falso({"otra_cosa": 1}))
    assert asyncio.run(llm.json("s", "u", SCHEMA)) is None
    assert llm.errores == 1


def test_error_de_red_vuelve_a_reglas_locales():
    llm = LLM(proveedor=Falso(error=TimeoutError("sin red")))
    assert asyncio.run(llm.json("s", "u", SCHEMA)) is None
    assert asyncio.run(llm.responder("s", [{"role": "user", "content": "x"}])) is None
    assert llm.errores == 2


def test_modo_local_sin_claves(monkeypatch):
    monkeypatch.setattr(config, "MODO_LLM", "auto")
    monkeypatch.setattr(config, "GROQ_API_KEY", "")
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "")
    assert elegir_proveedor() is None
    assert LLM().modo == "local"


def test_groq_se_elige_con_su_clave(monkeypatch):
    monkeypatch.setattr(config, "MODO_LLM", "auto")
    monkeypatch.setattr(config, "PROVEEDOR_LLM", "auto")
    monkeypatch.setattr(config, "GROQ_API_KEY", "clave-de-prueba")
    assert isinstance(elegir_proveedor(), ProveedorGroq)


def test_groq_interpreta_la_respuesta(monkeypatch):
    p = ProveedorGroq("clave-de-prueba")
    enviado = {}

    def post(cuerpo):
        enviado.update(cuerpo)
        return {"choices": [{"finish_reason": "stop", "message": {"content": '{"contradice": true}'}}]}

    monkeypatch.setattr(p, "_post", post)
    assert asyncio.run(LLM(proveedor=p).json("sistema", "usuario", SCHEMA)) == {"contradice": True}
    assert enviado["response_format"] == {"type": "json_object"}
    assert "contradice" in enviado["messages"][0]["content"]
