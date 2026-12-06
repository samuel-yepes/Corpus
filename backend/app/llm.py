"""Cliente LLM con proveedores intercambiables y respaldo local.

Proveedores (se elige con `PROVEEDOR_LLM`, por defecto `auto`):
  - groq   → API compatible con OpenAI, gratuita con límites (por defecto si hay GROQ_API_KEY).
  - claude → API de Anthropic (si hay ANTHROPIC_API_KEY).
  - local  → sin LLM: cada órgano usa sus reglas.

Cada órgano le pide al LLM un juicio en JSON. Si no hay clave, falla la red, el modelo
se niega o el JSON no trae los campos del esquema, `json()` devuelve `None` y el órgano
usa sus reglas locales: el organismo nunca se cae.

Para el plan gratuito de Groq (fase 1, "Groq en producción"):
  - Limitador de ritmo: no supera LLM_RPM peticiones por minuto. Si para respetarlo habría que
    esperar más de LLM_ESPERA_MAX segundos, no espera: ese juicio se resuelve con reglas locales.
  - Reintentos con espera exponencial ante 429 / 5xx / cortes de red (respeta `retry-after`).
  - Caché de juicios repetidos (temperatura 0 → misma pregunta, misma respuesta).

Comprobar la clave sin arrancar la web:  .venv\\Scripts\\python -m app.llm
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import random
import threading
import time
import urllib.error
import urllib.request
from collections import OrderedDict, deque
from typing import Callable, Protocol, TypeVar

from . import config

log = logging.getLogger("organismo.llm")

try:  # el SDK de Anthropic es opcional
    import anthropic
except ImportError:  # pragma: no cover
    anthropic = None  # type: ignore


T = TypeVar("T")


# ---------------------------------------------------------------------- ritmo y reintentos
class ErrorTemporal(Exception):
    """Fallo que puede resolverse esperando: límite de uso (429), 5xx o corte de red."""

    def __init__(self, motivo: str, espera: float | None = None):
        super().__init__(motivo)
        self.espera = espera


class Limitador:
    """Ventana deslizante de 60 s: como máximo `rpm` peticiones por minuto (seguro entre hilos)."""

    def __init__(self, rpm: int, espera_max: float, reloj: Callable[[], float] = time.monotonic,
                 dormir: Callable[[float], None] = time.sleep):
        self.rpm, self.espera_max = rpm, espera_max
        self._reloj, self._dormir = reloj, dormir
        self._marcas: deque[float] = deque()
        self._candado = threading.Lock()

    def pedir_turno(self) -> None:
        if self.rpm <= 0:
            return
        with self._candado:
            ahora = self._reloj()
            while self._marcas and ahora - self._marcas[0] >= 60:
                self._marcas.popleft()
            espera = 0.0
            if len(self._marcas) >= self.rpm:
                espera = 60 - (ahora - self._marcas[0])
                if espera > self.espera_max:
                    raise ErrorTemporal(f"límite local de {self.rpm} peticiones/min", espera)
            # se reserva el turno antes de soltar el candado
            self._marcas.append(ahora + espera)
        if espera > 0:
            self._dormir(espera)


def con_reintentos(fn: Callable[[], T], intentos: int, base: float = 0.8, tope: float = 8.0,
                   dormir: Callable[[float], None] | None = None) -> T:
    """Ejecuta `fn`; ante ErrorTemporal reintenta con espera exponencial (o la que pida el servidor)."""
    dormir = dormir or time.sleep
    for n in range(max(1, intentos)):
        try:
            return fn()
        except ErrorTemporal as e:
            if n == intentos - 1:
                raise
            espera = e.espera if e.espera is not None else base * (2 ** n) + random.uniform(0, 0.3)
            if espera > tope:  # el servidor pide esperar demasiado: mejor reglas locales
                raise
            log.info("LLM: %s, reintento %d en %.1f s", e, n + 1, espera)
            dormir(espera)
    raise RuntimeError("inalcanzable")  # pragma: no cover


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

    def __init__(self, clave: str, limitador: Limitador | None = None):
        self._clave = clave
        self.modelo_organos = config.GROQ_MODELO_ORGANOS
        self.modelo_agente = config.GROQ_MODELO_AGENTE
        self.limitador = limitador or Limitador(config.LLM_RPM, config.LLM_ESPERA_MAX)

    def _post(self, cuerpo: dict) -> dict:
        return con_reintentos(lambda: self._post_una_vez(cuerpo), config.LLM_REINTENTOS)

    def _post_una_vez(self, cuerpo: dict) -> dict:
        self.limitador.pedir_turno()
        req = urllib.request.Request(
            self.URL, data=json.dumps(cuerpo).encode(), method="POST",
            headers={"Authorization": f"Bearer {self._clave}", "Content-Type": "application/json",
                     "User-Agent": "organismo/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=config.LLM_TIMEOUT) as r:  # noqa: S310 (URL fija)
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                raise ErrorTemporal(f"Groq respondió {e.code}", _segundos(e.headers.get("retry-after"))) from e
            raise  # 400/401/403…: clave o petición mal formada, no tiene sentido reintentar
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            raise ErrorTemporal(f"sin conexión con Groq ({e})") from e

    @staticmethod
    def _razonamiento(modelo: str, cuerpo: dict) -> dict:
        """GPT-OSS razona antes de responder: esfuerzo bajo, sin devolver el razonamiento y margen de tokens."""
        if modelo.startswith("openai/gpt-oss"):
            cuerpo.update(reasoning_effort="low", include_reasoning=False,
                          max_tokens=max(cuerpo.get("max_tokens", 0), 1500))
        return cuerpo

    def json(self, sistema: str, usuario: str, schema: dict, max_tokens: int) -> dict | None:
        instruccion = (f"{sistema}\n\nResponde SOLO con un objeto JSON válido que cumpla este esquema "
                       f"JSON Schema (sin texto extra):\n{json.dumps(schema, ensure_ascii=False)}")
        resp = self._post(self._razonamiento(self.modelo_organos, {
            "model": self.modelo_organos, "max_tokens": max_tokens, "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": instruccion}, {"role": "user", "content": usuario}],
        }))
        eleccion = resp["choices"][0]
        if eleccion.get("finish_reason") == "length":
            return None
        return json.loads(eleccion["message"]["content"])

    def texto(self, sistema: str, mensajes: list[dict], max_tokens: int) -> str | None:
        resp = self._post(self._razonamiento(self.modelo_agente, {
            "model": self.modelo_agente, "max_tokens": max_tokens, "temperature": 0.3,
            "messages": [{"role": "system", "content": sistema}, *mensajes],
        }))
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


def _segundos(valor: str | None) -> float | None:
    try:
        return max(0.0, float(valor)) if valor else None
    except ValueError:
        return None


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

    def __init__(self, forzar_local: bool = False, proveedor: Proveedor | None = None,
                 tam_cache: int | None = None):
        self.llamadas = 0
        self.errores = 0
        self.clave_rechazada: str | None = None  # proveedor cuya clave dio 401 (la web lo avisa en Ajustes)
        self.ahorradas = 0  # decisiones resueltas sin LLM (anticuerpos / reglas / caché)
        self.cacheadas = 0  # juicios repetidos servidos desde la caché
        self.proveedor = None if forzar_local else (proveedor or elegir_proveedor())
        self._cache: OrderedDict[str, dict] = OrderedDict()
        self._tam_cache = config.LLM_CACHE if tam_cache is None else tam_cache

    def _clave_cache(self, sistema: str, usuario: str, schema: dict) -> str:
        p = self.proveedor
        bruto = json.dumps([p.nombre, p.modelo_organos, sistema, usuario, schema], ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(bruto.encode()).hexdigest()

    def vaciar_cache(self) -> None:
        self._cache.clear()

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
        clave = self._clave_cache(sistema, usuario, schema) if self._tam_cache > 0 else None
        if clave and clave in self._cache:
            self._cache.move_to_end(clave)
            self.cacheadas += 1
            self.ahorradas += 1
            return dict(self._cache[clave])
        self.llamadas += 1
        try:
            dato = await asyncio.to_thread(self.proveedor.json, sistema, usuario, schema, max_tokens)
        except Exception as e:  # red, cuota, JSON inválido, errores propios de cada SDK...
            return self._fallo(e)
        if dato is not None and not cumple_esquema(dato, schema):
            return self._fallo(ValueError("JSON sin los campos del esquema"))
        if clave and dato is not None:
            self._cache[clave] = dict(dato)
            if len(self._cache) > self._tam_cache:
                self._cache.popitem(last=False)
        return dato

    async def responder(self, sistema: str, mensajes: list[dict], max_tokens: int = 4000) -> str | None:
        if not self.proveedor:
            return None
        self.llamadas += 1
        try:
            return await asyncio.to_thread(self.proveedor.texto, sistema, mensajes, max_tokens)
        except Exception as e:
            return self._fallo(e)

    async def verificar(self) -> str:
        """Al arrancar: una llamada mínima para saber ya si la clave sirve. Devuelve el modo real."""
        await self.responder("Responde solo: ok", [{"role": "user", "content": "ok"}], 200)
        return self.modo

    def _fallo(self, e: Exception) -> None:
        self.errores += 1
        if getattr(e, "code", None) == 401 or getattr(e, "status_code", None) == 401:
            log.error("La clave de %s no es válida: sigo en modo local. Cámbiala en backend/.env y reinicia.", self.modo)
            self.clave_rechazada = self.modo
            self.proveedor = None  # así la web muestra «local» y no se insiste en cada mensaje
            return None
        log.warning("LLM (%s) falló, uso respaldo local: %s", self.modo, e)
        return None


# ---------------------------------------------------------------------- diagnóstico
def _diagnostico() -> int:
    """`python -m app.llm`: comprueba la clave y el modelo sin arrancar la web (no muestra la clave)."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    p = elegir_proveedor()
    if p is None:
        print("Modo local: no hay GROQ_API_KEY ni ANTHROPIC_API_KEY en backend/.env ni en el entorno.")
        return 1
    print(f"Proveedor: {p.nombre} · órganos: {p.modelo_organos} · agente: {p.modelo_agente}")
    esquema = {"type": "object", "required": ["ok"], "properties": {"ok": {"type": "boolean"}}}
    t0 = time.perf_counter()
    try:
        r = p.json("Eres una prueba de conexión.", 'Responde {"ok": true}', esquema, 50)
    except urllib.error.HTTPError as e:
        try:
            detalle = json.loads(e.read()).get("error", {}).get("message", "")
        except Exception:  # noqa: BLE001
            detalle = ""
        pista = {401: "clave inválida o revocada.", 403: "clave sin permiso.",
                 404: "el modelo no existe o se retiró: revisa GROQ_MODELO_ORGANOS / GROQ_MODELO_AGENTE."}
        print(f"ERROR {e.code}: {pista.get(e.code, e.reason)} {detalle}".strip())
        return 1
    except Exception as e:  # noqa: BLE001
        print(f"ERROR: {e}")
        return 1
    ok = cumple_esquema(r, esquema)
    print(("OK órganos" if ok else "Respuesta inesperada") + f" en {time.perf_counter() - t0:.2f} s → {r}")
    try:
        t0 = time.perf_counter()
        txt = p.texto("Responde en una frase corta en español.", [{"role": "user", "content": "Di hola."}], 300)
        print(f"OK agente en {time.perf_counter() - t0:.2f} s → {txt!r}")
    except Exception as e:  # noqa: BLE001
        print(f"ERROR en el modelo del agente ({p.modelo_agente}): {e}")
        return 1
    return 0 if ok else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(_diagnostico())
