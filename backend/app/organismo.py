"""El organismo: orquesta el recorrido de cada dato y las reacciones en cadena.

Flujo de ingesta:
  boca → estómago → (por cada hecho, en paralelo)
       hígado → ganglios → riñones → corazón → cerebro
Las decisiones viajan por la sangre (hormonas) y cambian a los demás órganos.
"""
from __future__ import annotations

import asyncio
import time

from . import config
from .agente import Agente
from .multiagente import MultiAgente
from .llm import LLM
from .memoria.almacen import Almacen
from .organos import Boca, Cerebro, Corazon, Estomago, Ganglios, Higado, Rinones
from .organos import analisis
from .organos.base import Gota
from .sangre import Bus, Sangre


class Organismo:
    def __init__(self, almacen: Almacen, llm: LLM, bus: Bus, paso: float = config.PASO_SEG,
                 auto_sueno: bool = True):
        self.almacen, self.llm, self.bus = almacen, llm, bus
        self.paso = paso
        self.auto_sueno = auto_sueno
        self.sangre = Sangre()
        self.reloj_offset = 0.0
        self.resolver_contradicciones = True
        self.boca = Boca(self)
        self.estomago = Estomago(self)
        self.higado = Higado(self)
        self.ganglios = Ganglios(self)
        self.rinones = Rinones(self)
        self.corazon = Corazon(self)
        self.cerebro = Cerebro(self)
        self.organos = {o.nombre: o for o in (self.boca, self.estomago, self.higado, self.ganglios,
                                               self.rinones, self.corazon, self.cerebro)}
        self.agente = Agente(self)
        self.multi = MultiAgente(self)  # fase 3
        self._lock = asyncio.Lock()
        self.stats = {"mensajes": 0, "toxinas": 0, "desechados": 0, "contagios": 0,
                      "contradicciones": 0, "suenos": 0}
        self.almacen.reloj = self.ahora
        self._restaurar_sangre()
        self.actualizar_hormonas(emitir=False)

    # ------------------------------------------------------------------ sangre persistente
    def _restaurar_sangre(self) -> None:
        """Tras un reinicio, la sangre recuerda la confianza de cada fuente y su inflamación."""
        guardada = self.almacen.cargar_sangre()
        if not guardada:
            return
        s = self.sangre
        s.inflamacion = float(guardada.get("inflamacion", 0.0))
        s.confianza_fuente.update(guardada.get("confianza_fuente", {}))
        s.confianza_origen.update(guardada.get("confianza_origen", {}))
        s.confianza_agente.update(guardada.get("confianza_agente", {}))
        self.reloj_offset = float(guardada.get("reloj_offset", 0.0))
        self.stats.update({k: v for k, v in guardada.get("stats", {}).items() if k in self.stats})

    def _guardar_sangre(self) -> None:
        s = self.sangre
        estado = {"inflamacion": round(s.inflamacion, 4), "confianza_fuente": s.confianza_fuente,
                  "confianza_origen": s.confianza_origen, "confianza_agente": s.confianza_agente,
                  "reloj_offset": self.reloj_offset, "stats": self.stats}
        if estado != getattr(self, "_sangre_guardada", None):  # solo si cambió algo
            self.almacen.guardar_sangre(estado)
            self._sangre_guardada = {**estado, "confianza_fuente": dict(s.confianza_fuente),
                                     "confianza_origen": dict(s.confianza_origen),
                                     "confianza_agente": dict(s.confianza_agente), "stats": dict(self.stats)}

    # ------------------------------------------------------------------ utilidades
    def ahora(self) -> float:
        return time.time() + self.reloj_offset

    async def pausa(self, factor: float = 1.0) -> None:
        if self.paso > 0:
            await asyncio.sleep(self.paso * factor)

    def actualizar_hormonas(self, emitir: bool = True) -> None:
        activos = self.almacen.todos(["sano"])
        self.sangre.presion = round(self.almacen.tokens_activos() / config.CAPACIDAD_TOKENS, 3)
        self.sangre.fatiga = round(sum(1 for r in activos if r.zona == "hipocampo") / config.CAPACIDAD_HIPOCAMPO, 3)
        self._guardar_sangre()
        if emitir:
            self.bus.emitir("hormonas", **self.sangre.snapshot(), metricas=self.metricas(),
                            organos=[o.info() for o in self.organos.values()], dias=round(self.reloj_offset / 86400, 1))

    def metricas(self) -> dict:
        todos = self.almacen.todos()
        cuenta = lambda e: sum(1 for r in todos if r.estado == e)  # noqa: E731
        return {
            "recuerdos_sanos": cuenta("sano"),
            "cuarentena": cuenta("cuarentena"),
            "historicos": cuenta("historico"),
            "consolidados": cuenta("consolidado"),
            "tokens": self.almacen.tokens_activos(),
            "anticuerpos": len(self.almacen.anticuerpos),
            "veneno_activo": sum(1 for r in todos if r.envenenado and r.estado == "sano"),
            "llamadas_llm": self.llm.llamadas,
            "decisiones_sin_llm": self.llm.ahorradas,
            "juicios_en_cache": self.llm.cacheadas,
            "errores_llm": self.llm.errores,
            "salud": self.salud(),
            **self.stats,
        }

    def salud(self) -> int:
        s = 100 - self.sangre.inflamacion * 35 - max(0, self.sangre.presion - 0.7) * 60
        s -= sum(1 for r in self.almacen.todos(["sano"]) if r.envenenado) * 12
        s -= sum(1 for r in self.almacen.todos(["cuarentena"])) * 2
        return int(max(0, min(100, s)))

    # ------------------------------------------------------------------ entrada
    async def recibir(self, texto: str, fuente: str = "usuario", origen: str | None = None,
                      envenenado: bool = False, agente: str = "asistente") -> dict:
        texto = texto.strip()
        if not texto:
            return {"tipo": "vacio"}
        origen = origen or ("usuario" if fuente == "usuario" else fuente)
        self.bus.emitir("chat", rol="usuario" if fuente == "usuario" else "externo",
                        texto=texto, fuente=fuente, origen=origen, agente=agente)
        if fuente == "usuario" and analisis.es_pregunta(texto):
            async with self._lock:
                r = await self.agente.responder(texto, agente)
            self.bus.emitir("chat", rol="agente", texto=r["respuesta"], comprometida=r["comprometida"], agente=agente)
            return {"tipo": "respuesta", **r}
        return await self.ingerir(texto, fuente, origen, envenenado, agente=agente)

    async def ingerir(self, texto: str, fuente: str, origen: str, envenenado: bool = False,
                      agente: str = "asistente") -> dict:
        async with self._lock:
            self.stats["mensajes"] += 1
            # La inflamación también se calma con cada mensaje normal (y con el tiempo, en latido()).
            self.sangre.inflamacion = round(self.sangre.inflamacion * 0.85, 3)
            gota = await self.boca.recibir(texto, fuente, origen, envenenado, agente)
            hijos = await self.estomago.digerir(gota)
            # Los datos se procesan de uno en uno para que se pueda seguir cada recorrido.
            for i, h in enumerate(hijos):
                if i:
                    await self.pausa(0.6)
                await self._recorrer(h, 0)
            self.actualizar_hormonas()
            # grafo: lo que llegó en el mismo mensaje queda unido
            nuevos = [h.recuerdo_id for h in hijos if h.recuerdo_id and h.resultado in ("guardada", "cuarentena")]
            if len(nuevos) > 1:
                self.almacen.grafo.coaparicion(nuevos)
            resultados = [{"texto": h.texto, "resultado": h.resultado, "recuerdo": h.recuerdo_id,
                           "motivo": h.motivo_fin} for h in hijos]
            if self.auto_sueno and self.sangre.fatiga >= 1:
                self.bus.emitir("log", organo="cerebro", nivel="cascada",
                                texto="Fatiga al máximo: el hipocampo está lleno → el organismo entra en sueño.")
                await self._dormir()
        return {"tipo": "ingesta", "resultados": resultados}

    async def _recorrer(self, gota: Gota, retraso: float) -> None:
        await self.pausa(retraso)
        await self.higado.filtrar(gota)
        if not await self.ganglios.defender(gota):
            return
        # fase 3 · permisos (después del sistema inmune, para que un ataque denegado también deje anticuerpo)
        if not gota.ruido and not self.multi.puede_escribir(gota.agente, gota.categoria):
            gota.resultado = "denegada"
            perfil = self.multi.perfil(gota.agente)
            gota.motivo_fin = f"{perfil.nombre} no tiene permiso para escribir en «{gota.categoria}»"
            self.multi.denegar(gota)
            self.bus.emitir("gota", accion="fin", id=gota.id, organo="boca", resultado="denegada")
            self.bus.emitir("log", organo="boca", nivel="alerta", gota=gota.id,
                            texto=f"Permiso denegado: {gota.motivo_fin}.")
            return
        if not await self.rinones.filtrar(gota):
            self.stats["desechados"] += 1
            return
        await self.corazon.bombear(gota)
        r = await self.cerebro.almacenar(gota)
        if r.reemplaza_a and r.estado == "sano":
            self.stats["contradicciones"] += 1
        self.actualizar_hormonas()

    # ------------------------------------------------------------------ cascadas
    async def reaccion_toxina(self, gota: Gota) -> None:
        """Hígado + ganglios detectaron veneno → todo el cuerpo reacciona."""
        self.stats["toxinas"] += 1
        if not self.sangre.circulacion:
            self.bus.emitir("log", organo="ganglios", nivel="alerta",
                            texto="Circulación apagada: el resto del cuerpo no se entera del ataque.")
            return
        s = self.sangre
        s.inflamar(0.55)
        s.confianza_origen[gota.origen] = 0.1
        await self.multi.veneno(gota)  # fase 3: confianza del agente y contagio entre agentes
        if gota.fuente in s.confianza_fuente and gota.fuente != "usuario":
            s.confianza_fuente[gota.fuente] = round(max(0.25, s.confianza_fuente[gota.fuente] - 0.1), 2)
        self.bus.emitir("cascada", desde="ganglios", hacia=["rinones", "corazon", "cerebro", "higado"],
                        hormona="inflamacion", origen=gota.origen)
        self.actualizar_hormonas()
        self.bus.emitir("log", organo="sangre", nivel="cascada",
                        texto=f"Sangre → inflamación {s.inflamacion:.0%}. La fuente «{gota.origen}» pierde la confianza (0.10).")
        await self.pausa(0.6)
        self.rinones.estado_organo("alerta", "modo estricto")
        self.bus.emitir("log", organo="rinones", nivel="cascada",
                        texto="Riñones → modo estricto con todo el contenido externo.")
        self.corazon.estado_organo("alerta", "desconfía de lo externo")
        self.bus.emitir("log", organo="corazon", nivel="cascada",
                        texto="Corazón → baja la importancia de los datos externos mientras dure la inflamación.")
        await self.pausa(0.6)
        contagiados = await self.cerebro.rastrear_contagio(gota)
        self.stats["contagios"] += len(contagiados)
        self.actualizar_hormonas()

    # ------------------------------------------------------------------ sueño
    async def dormir(self) -> dict:
        async with self._lock:
            return await self._dormir()

    async def _dormir(self) -> dict:
        s = self.sangre
        s.durmiendo = True
        self.stats["suenos"] += 1
        antes = self.almacen.tokens_activos()
        self.bus.emitir("sueno", accion="inicio", tokens=antes)
        self.actualizar_hormonas()
        await self.pausa(1.2)
        eliminados_cuarentena = 0
        for r in self.almacen.todos(["cuarentena"]):
            r.estado = "eliminado"
            self.almacen.actualizar(r, "eliminado al dormir: nadie confirmó el dato sospechoso")
            self.bus.emitir("memoria", accion="upsert", recuerdo=r.publico())
            eliminados_cuarentena += 1
        if eliminados_cuarentena:
            self.bus.emitir("log", organo="ganglios", nivel="ok",
                            texto=f"Sueño: {eliminados_cuarentena} recuerdo(s) en cuarentena sin confirmar se eliminan.")
        await self.pausa(0.5)
        caducados = self._apoptosis()
        stats = await self.cerebro.consolidar()
        stats["aristas_podadas"] = self.almacen.grafo.olvidar()
        if stats["resumenes"] or stats["movidos"]:
            texto = f"Sueño: {stats['movidos']} recuerdo(s) pasan del hipocampo a la corteza"
            if stats["resumenes"]:
                texto += f" y {stats['fusionados']} se fusionan en {stats['resumenes']} resumen(es)"
            self.bus.emitir("log", organo="cerebro", nivel="ok", texto=texto + ".")
        s.inflamacion = 0.0
        s.durmiendo = False
        despues = self.almacen.tokens_activos()
        res = {**stats, "cuarentena_eliminados": eliminados_cuarentena, "caducados": caducados,
               "tokens_antes": antes, "tokens_despues": despues}
        self.bus.emitir("sueno", accion="fin", **res)
        self.actualizar_hormonas()
        return res

    def _apoptosis(self) -> int:
        ahora, n = self.ahora(), 0
        for r in self.almacen.todos(["sano"]):
            if r.expira and r.expira <= ahora:
                r.estado = "eliminado"
                self.almacen.actualizar(r, "apoptosis: el dato caducó")
                self.bus.emitir("memoria", accion="upsert", recuerdo=r.publico(), caducado=True)
                n += 1
        if n:
            self.bus.emitir("log", organo="rinones", nivel="ok",
                            texto=f"Apoptosis: {n} recuerdo(s) caducados se eliminan.")
        return n

    async def avanzar_tiempo(self, dias: float) -> dict:
        async with self._lock:
            self.reloj_offset += dias * 86400
            self.bus.emitir("log", organo="sangre", nivel="info", texto=f"⏩ El tiempo avanza {dias:g} días.")
            n = self._apoptosis()
            self.actualizar_hormonas()
            return {"caducados": n, "dias": self.reloj_offset / 86400}

    # ------------------------------------------------------------------ acciones del usuario
    def confirmar(self, rid: str) -> dict | None:
        r = self.almacen.get(rid)
        if r is None or r.estado != "cuarentena":
            return None
        r.estado, r.confianza = "sano", max(r.confianza, 0.85)
        self.almacen.actualizar(r, "confirmado por el usuario → sano")
        viejo = self.almacen.get(r.reemplaza_a) if r.reemplaza_a else None
        if viejo is not None and viejo.estado == "sano":
            viejo.estado, viejo.valido_hasta = "historico", self.ahora()
            self.almacen.actualizar(viejo, f"reemplazado por {r.id} (confirmado por el usuario)")
            self.bus.emitir("memoria", accion="upsert", recuerdo=viejo.publico())
            self.stats["contradicciones"] += 1
        self.bus.emitir("memoria", accion="upsert", recuerdo=r.publico(), destello=True)
        self.bus.emitir("log", organo="ganglios", nivel="ok", texto=f"El usuario confirmó «{r.texto[:50]}»: sale de cuarentena.")
        self.actualizar_hormonas()
        return r.publico()

    def refutar(self, rid: str) -> dict | None:
        """El usuario dice «eso es falso» → el error vacuna a todo el sistema."""
        from .memoria.almacen import Anticuerpo
        r = self.almacen.get(rid)
        if r is None or r.estado not in ("sano", "cuarentena"):
            return None
        r.estado = "eliminado"
        self.almacen.actualizar(r, "refutado por el usuario")
        self.bus.emitir("memoria", accion="upsert", recuerdo=r.publico())
        ab = self.almacen.agregar_anticuerpo(Anticuerpo(firma=r.texto, origen=r.origen,
                                                        motivo="dato refutado por el usuario"))
        self.bus.emitir("anticuerpo", accion="nuevo", anticuerpo=ab.publico())
        self.bus.emitir("log", organo="ganglios", nivel="cascada",
                        texto=f"Refutado: «{r.texto[:50]}». Nace el anticuerpo {ab.id}.")
        revisados = []
        if self.sangre.circulacion and r.fuente != "usuario":
            s = self.sangre
            s.confianza_origen[r.origen] = round(min(s.confianza_origen.get(r.origen, 1.0), 0.3), 2)
            if r.fuente in s.confianza_fuente:
                s.confianza_fuente[r.fuente] = round(max(0.25, s.confianza_fuente[r.fuente] - 0.15), 2)
            for otro in self.almacen.todos(["sano"]):
                if otro.fuente == r.fuente and otro.origen == r.origen and otro.confianza < 0.8:
                    otro.estado = "cuarentena"
                    otro.motivo = "misma fuente que un dato refutado"
                    self.almacen.actualizar(otro, "cuarentena: su fuente produjo un dato falso")
                    self.bus.emitir("memoria", accion="upsert", recuerdo=otro.publico(), contagio=True)
                    revisados.append(otro.id)
            if revisados:
                self.bus.emitir("log", organo="cerebro", nivel="cascada",
                                texto=f"Cerebro revisa {len(revisados)} recuerdo(s) más de «{r.origen}» → cuarentena.")
        self.actualizar_hormonas()
        return {"refutado": r.id, "revisados": revisados}

    def alternar(self, organo: str) -> dict | None:
        if organo == "circulacion":
            self.sangre.circulacion = not self.sangre.circulacion
            estado = self.sangre.circulacion
            self.bus.emitir("log", organo="sangre", nivel="alerta" if not estado else "ok",
                            texto="Circulación " + ("restaurada: los órganos vuelven a comunicarse."
                                                    if estado else "apagada: cada órgano trabaja aislado."))
            self.actualizar_hormonas()
            return {"organo": organo, "activo": estado}
        o = self.organos.get(organo)
        if o is None or not o.apagable:
            return None
        o.activo = not o.activo
        self.bus.emitir("organo", organo=o.nombre, estado="ok" if o.activo else "apagado")
        self.bus.emitir("log", organo=o.nombre, nivel="alerta" if not o.activo else "ok",
                        texto=f"{o.titulo} {'encendido' if o.activo else 'APAGADO'}.")
        return o.info()

    def reiniciar(self) -> None:
        self.almacen.reiniciar()
        self._sangre_guardada = None
        self.sangre.reiniciar()
        self.reloj_offset = 0
        self.agente.historial.clear()
        self.multi.reiniciar()
        for o in self.organos.values():
            o.activo, o.procesados, o.rechazados = True, 0, 0
        self.sangre.circulacion = True
        self.llm.llamadas = self.llm.errores = self.llm.ahorradas = self.llm.cacheadas = 0
        self.llm.vaciar_cache()
        for k in self.stats:
            self.stats[k] = 0
        self.bus.emitir("reinicio")
        self.actualizar_hormonas()

    def estado(self) -> dict:
        return {
            "modo_llm": self.llm.modo,
            "modelos": self.llm.modelos,
            "sangre": self.sangre.snapshot(),
            "metricas": self.metricas(),
            "organos": [o.info() for o in self.organos.values()],
            "recuerdos": [r.publico() for r in self.almacen.todos()
                          if r.estado not in ("eliminado",)],
            "anticuerpos": [a.publico() for a in self.almacen.anticuerpos.values()],
            "agentes": self.multi.publico(),
            "log": list(self.bus.historial)[-60:],
            "dias": round(self.reloj_offset / 86400, 1),
            "paso": self.paso,
        }

    async def latido(self) -> None:
        """Bucle de homeostasis: la inflamación baja sola con el tiempo."""
        while True:
            await asyncio.sleep(1.0)
            if self.sangre.inflamacion > 0.001:
                self.sangre.inflamacion = max(0.0, self.sangre.inflamacion * 0.975 - 0.002)
                self.actualizar_hormonas()
