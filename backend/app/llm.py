"""Cliente LLM con proveedores intercambiables y respaldo local.

Proveedores (se elige con `PROVEEDOR_LLM`, por defecto `auto`):
  - groq   → API compatible con OpenAI, gratuita con límites (por defecto si hay GROQ_API_KEY).
  - claude → API de Anthropic (si hay ANTHROPIC_API_KEY).
  - local  → sin LLM: cada órgano usa sus reglas.

Cada órgano le pide al LLM un juicio en JSON. Si no hay clave, falla la red, el modelo
se niega o el JSON no trae los campos del esquema, `json()` devuelve `None` y el órgano
usa sus reglas locales: el organismo nunca se cae.
"""
from __future__ import annotations

import asyncio
import json
import logging
import urllib.request
from typing import Protocol

from . import config

log = logging.getLogger("organismo.llm")

try:  # el SDK de Anthropic es opcional
    import anthropic
except ImportError:  # pragma: no cover
    anthropic = None  # type: ignore


# ---------------------------------------------------------------------- proveedores
class Proveedor(Protocol):
    nombre: str
    modelo_organos: str
    modelo_agente: str

    def json(self, sistema: str, usuario: str, schema: dict, max_tokens: int) -> dict | None: ...

    def texto(self, sistema: str, mensajes: list[dict], max_tokens: int) -> str | None: ...


class ProveedorGroq:
    """Groq: endpoint compatible con OpenAI (chat/completions)."""

    nombre = "groq"
    URL = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self, clave: str):
        self._clave = clave
        self.modelo_organos = config.GROQ_MODELO_ORGANOS
        self.modelo_agente = config.GROQ_MODELO_AGENTE

    def _post(self, cuerpo: dict) -> dict:
        req = urllib.request.Request(
            self.URL, data=json.dumps(cuerpo).encode(), method="POST",
            headers={"Authorization": f"Bearer {self._clave}", "Content-Type": "application/json",
                     "User-Agent": "organismo/1.0"})
        with urllib.request.urlopen(req, timeout=25) as r:  # noqa: S310 (URL fija)
            return json.loads(r.read())

    def json(self, sistema: str, usuario: str, schema: dict, max_tokens: int) -> dict | None:
        instruccion = (f"{sistema}\n\nResponde SOLO con un objeto JSON válido que cumpla este esquema "
                       f"JSON Schema (sin texto extra):\n{json.dumps(schema, ensure_ascii=False)}")
        resp = self._post({
            "model": self.modelo_organos, "max_tokens": max_tokens, "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": instruccion}, {"role": "user", "content": usuario}],
        })
        eleccion = resp["choices"][0]
        if eleccion.get("finish_reason") == "length":
            return None
        return json.loads(eleccion["message"]["content"])

    def texto(self, sistema: str, mensajes: list[dict], max_tokens: int) -> str | None:
        resp = self._post({
            "model": self.modelo_agente, "max_tokens": max_tokens, "temperature": 0.3,
            "messages": [{"role": "system", "content": sistema}, *mensajes],
        })
        return (resp["choices"][0]["message"]["content"] or "").strip() or None


class ProveedorClaude:
    nombre = "claude"

    def __init__(self, clave: str):
        self._cliente = anthropic.Anthropic(api_key=clave, timeout=25.0, max_retries=1)
        self.modelo_organos = config.MODELO_ORGANOS
        self.modelo_agente = config.MODELO_AGENTE

    def json(self, sistema: str, usuario: str, schema: dict, max_tokens: int) -> dict | None:
        resp = self._cliente.messages.create(
            model=self.modelo_organos, max_tokens=max_tokens, system=sistema,
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": schema}},
            messages=[{"role": "user", "content": usuario}],
        )
        if resp.stop_reason in ("refusal", "max_tokens"):
            return None
        return json.loads("".join(b.text for b in resp.content if b.type == "text"))

    def texto(self, sistema: str, mensajes: list[dict], max_tokens: int) -> str | None:
        kwargs = dict(model=self.modelo_agente, max_tokens=max_tokens, system=sistema,
                      output_config={"effort": "low"}, messages=mensajes)
        try:  # respaldo del lado del servidor si el modelo principal declina
            resp = self._cliente.beta.messages.create(
                betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs)
        except TypeError:  # SDK sin soporte para `fallbacks`
            resp = self._cliente.messages.create(**kwargs)
        if resp.stop_reason == "refusal":
            return None
        return "".join(b.text for b in resp.content if b.type == "text").strip() or None


def elegir_proveedor() -> Proveedor | None:
    """Devuelve el proveedor configurado, o None para el modo local."""
    pedido = config.PROVEEDOR_LLM
    if config.MODO_LLM == "local" or pedido == "local":
        return None
    if pedido in ("groq", "auto") and config.GROQ_API_KEY:
        return ProveedorGroq(config.GROQ_API_KEY)
    if pedido in ("claude", "auto") and config.ANTHROPIC_API_KEY and anthropic is not None:
        return ProveedorClaude(config.ANTHROPIC_API_KEY)
    if pedido not in ("auto",):
        log.warning("Proveedor LLM '%s' sin clave: uso modo local", pedido)
    return None


def cumple_esquema(dato: object, schema: dict) -> bool:
    """Comprobación mínima: es un objeto y trae todos los campos `required` con su tipo."""
    if not isinstance(dato, dict):
        return False
    tipos = {"string": str, "number": (int, float), "integer": int, "boolean": bool,
             "array": list, "object": dict}
    props = schema.get("properties", {})
    for campo in schema.get("required", []):
        if campo not in dato:
            return False
        esperado = tipos.get(props.get(campo, {}).get("type"))
        if esperado and not isinstance(dato[campo], esperado):
            return False
    return True


# ---------------------------------------------------------------------- fachada
class LLM:
    """Fachada que usan los órganos y el agente; nunca lanza excepciones."""

    def __init__(self, forzar_local: bool = False, proveedor: Proveedor | None = None):
        self.llamadas = 0
        self.errores = 0
        self.ahorradas = 0  # decisiones resueltas sin LLM (anticuerpos / reglas)
        self.proveedor = None if forzar_local else (proveedor or elegir_proveedor())

    @property
    def disponible(self) -> bool:
        return self.proveedor is not None

    @property
    def modo(self) -> str:
        return self.proveedor.nombre if self.proveedor else "local"

    @property
    def modelos(self) -> dict:
        if not self.proveedor:
            return {"organos": "reglas locales", "agente": "reglas locales"}
        return {"organos": self.proveedor.modelo_organos, "agente": self.proveedor.modelo_agente}

    async def json(self, sistema: str, usuario: str, schema: dict, max_tokens: int = 2000) -> dict | None:
        if not self.proveedor:
            return None
        self.llamadas += 1
        try:
            dato = await asyncio.to_thread(self.proveedor.json, sistema, usuario, schema, max_tokens)
        except Exception as e:  # red, cuota, JSON inválido, errores propios de cada SDK...
            return self._fallo(e)
        if dato is not None and not cumple_esquema(dato, schema):
            return self._fallo(ValueError("JSON sin los campos del esquema"))
        return dato

    async def responder(self, sistema: str, mensajes: list[dict], max_tokens: int = 4000) -> str | None:
        if not self.proveedor:
            return None
        self.llamadas += 1
        try:
            return await asyncio.to_thread(self.proveedor.texto, sistema, mensajes, max_tokens)
        except Exception as e:
            return self._fallo(e)

    def _fallo(self, e: Exception) -> None:
        self.errores += 1
        log.warning("LLM (%s) falló, uso respaldo local: %s", self.modo, e)
        return None
