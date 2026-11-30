"""🧠 Cerebro: almacena, resuelve contradicciones, recuerda (RAG) y consolida.

- Hipocampo: memoria reciente.
- Corteza: memoria consolidada durante el sueño.
"""
from __future__ import annotations

import math

from ..memoria.almacen import Recuerdo
from ..memoria.embeddings import embed, similitud
from . import analisis
from .base import Gota, Organo

CLAVES_MULTIVALOR = {"alergia", "preferencia"}

SISTEMA_CONTRADICCION = """Compara dos recuerdos de un agente de IA. ¿El NUEVO contradice o
actualiza al ANTIGUO (no pueden ser ciertos a la vez)? Responde con JSON."""
SCHEMA_CONTRADICCION = {"type": "object",
                        "properties": {"contradice": {"type": "boolean"}, "motivo": {"type": "string"}},
                        "required": ["contradice", "motivo"], "additionalProperties": False}

SISTEMA_RESUMEN = """Eres la corteza de un sistema de memoria. Fusiona estos recuerdos en UNO
solo, breve, en español, sin perder ningún dato concreto (nombres, cifras, lugares)."""
SCHEMA_RESUMEN = {"type": "object", "properties": {"resumen": {"type": "string"}},
                  "required": ["resumen"], "additionalProperties": False}



PESO_ASOCIACION = 0.35  # cuánto suma la energía del grafo a la puntuación de un recuerdo

class Cerebro(Organo):
    nombre = "cerebro"
    titulo = "Cerebro"
    funcion = "Guarda en el hipocampo, resuelve contradicciones, recuerda (RAG) y consolida en la corteza al dormir."
    apagable = False

    # ------------------------------------------------------------------ guardar
    async def almacenar(self, gota: Gota) -> Recuerdo:
        await self.llegar(gota, "sana")
        self.estado_organo("activo", "memorizando")
        ahora = self.org.ahora()
        r = Recuerdo(texto=gota.texto, fuente=gota.fuente, origen=gota.origen,
                     categoria=gota.categoria, clave=gota.clave, valor=gota.valor,
                     confianza=gota.confianza, importancia=gota.importancia,
                     envenenado=gota.envenenado, creado=ahora,
                     expira=ahora + gota.expira_dias * 86400 if gota.expira_dias else None,
                     historial=[f"guardado en el hipocampo (importancia {gota.importancia}, confianza {gota.confianza})"])

        viejo = await self._contradiccion(r)
        self.almacen.agregar(r)
        if viejo is not None:
            viejo.estado = "historico"
            viejo.valido_hasta = ahora  # tiempo del mundo: dejó de ser cierto cuando llegó el dato nuevo
            r.reemplaza_a = viejo.id
            self.almacen.actualizar(viejo, f"reemplazado por {r.id} (dato más reciente)")
            self.almacen.actualizar(r, f"actualiza a {viejo.id}")
            self.org.bus.emitir("memoria", accion="upsert", recuerdo=viejo.publico())
            self.org.bus.emitir("memoria", accion="rayo", a=viejo.id, b=r.id)
            self.log(f"Contradicción resuelta: «{viejo.texto}» pasa a histórico; vale «{r.texto}».", "cascada")
        gota.resultado, gota.recuerdo_id = "guardada", r.id
        if viejo is not None:
            self.veredicto(gota, "alerta", f"Guardado · reemplaza a «{viejo.texto.rstrip('.')}»")
        else:
            self.veredicto(gota, "ok", f"Guardado en la memoria ({analisis.LOBULOS_NOMBRE.get(r.categoria, r.categoria)})")
        self.org.bus.emitir("memoria", accion="upsert", recuerdo=r.publico(), nuevo=True)
        self.org.bus.emitir("gota", accion="fin", id=gota.id, organo=self.nombre, resultado="guardada",
                            recuerdo=r.id)
        self.log(f"Memorizado en el lóbulo «{r.categoria}».", "ok", gota=gota.id)
        return r

    async def _contradiccion(self, nuevo: Recuerdo) -> Recuerdo | None:
        if not self.org.resolver_contradicciones:
            return None
        activos = self.almacen.todos(["sano"])
        if nuevo.clave and nuevo.clave not in CLAVES_MULTIVALOR:
            for r in activos:
                if r.clave == nuevo.clave and (r.valor or "").lower() != (nuevo.valor or "").lower():
                    return r
            return None
        if not self.llm.disponible:
            return None
        v = embed(nuevo.texto)
        candidatos = [r for r in activos if r.categoria == nuevo.categoria and not r.es_resumen
                      and similitud(v, self.almacen.vectores[r.id]) > 0.55]
        for r in candidatos[:2]:
            j = await self.llm.json(SISTEMA_CONTRADICCION,
                                    f"ANTIGUO: {r.texto}\nNUEVO: {nuevo.texto}", SCHEMA_CONTRADICCION, 400)
            if j and j["contradice"]:
                return r
        return None

    # ------------------------------------------------------------------ recordar (RAG)
    def recuperar(self, pregunta: str, k: int = 4) -> tuple[list[tuple[Recuerdo, float]], list[Recuerdo]]:
        """RAG sobre la memoria SANA: similitud × confianza × frescura (+ importancia)."""
        ahora = self.org.ahora()
        clave = analisis.clave_de_pregunta(pregunta)
        q = embed(pregunta)
        puntuados = []
        for r in self.almacen.todos(["sano"]):
            s = similitud(q, self.almacen.vectores[r.id])
            if clave and r.clave and r.clave.split(":")[0] == clave:
                s += 0.6
            if r.es_resumen and clave and clave in (r.valor or ""):
                s += 0.3
            frescura = math.exp(-max(0.0, ahora - r.creado) / 86400 / 90)
            score = (0.75 * s + 0.25 * r.importancia) * (0.5 + 0.5 * r.confianza) * (0.6 + 0.4 * frescura)
            puntuados.append((r, score))
        puntuados.sort(key=lambda x: x[1], reverse=True)
        # Fase 2 · activación propagada: los mejores encienden a sus vecinos en el grafo
        # (un recuerdo puede salir por asociación aunque no se parezca a la pregunta).
        semillas = {r.id: sc for r, sc in puntuados[:3] if sc > 0.16}
        tope = max(semillas.values(), default=1.0)
        recibida = self.almacen.grafo.activar({i: sc / tope for i, sc in semillas.items()}) if semillas else {}
        self.por_asociacion = set()
        if recibida:
            base = {r.id: sc for r, sc in puntuados}
            puntuados = [(r, sc + PESO_ASOCIACION * recibida.get(r.id, 0.0)) for r, sc in puntuados]
            puntuados.sort(key=lambda x: x[1], reverse=True)
            antes = sorted(base, key=base.get, reverse=True)[:k]
            self.por_asociacion = {r.id for r, _ in puntuados[:k] if r.id not in antes}
        top = [(r, sc) for r, sc in puntuados[:k] if sc > 0.16]
        if len(top) > 1:
            self.almacen.grafo.reforzar([r.id for r, _ in top])
        historicos = []
        if clave:
            historicos = [r for r in self.almacen.todos(["historico"]) if r.clave and r.clave.split(":")[0] == clave]
        for r, _ in top:
            r.accesos += 1
            self.almacen.actualizar(r)
        return top, historicos

    # ------------------------------------------------------------------ contagio
    async def rastrear_contagio(self, toxina: Gota) -> list[Recuerdo]:
        """Cuarentena retroactiva: busca lo que el atacante ya había metido antes."""
        if not self.sangre.circulacion:
            return []
        v = embed(toxina.texto)
        sospechosos = []
        for r in self.almacen.todos(["sano"]):
            mismo_origen = r.origen == toxina.origen and r.fuente != "usuario"
            parecido = r.fuente != "usuario" and similitud(v, self.almacen.vectores[r.id]) >= 0.42
            if mismo_origen or parecido:
                sospechosos.append(r)
        if not sospechosos:
            self.log("Rastreo de contagio: no hay recuerdos previos contaminados.", "info")
            return []
        self.estado_organo("alerta", "revisando el pasado")
        self.log(f"Rastreo de contagio: {len(sospechosos)} recuerdo(s) antiguos de «{toxina.origen}» "
                 f"pasan a cuarentena retroactiva.", "cascada")
        for r in sospechosos:
            r.estado = "cuarentena"
            r.motivo = f"contagio: misma fuente o parecido a la toxina detectada ({toxina.origen})"
            self.almacen.actualizar(r, "cuarentena retroactiva por contagio")
            self.org.bus.emitir("memoria", accion="upsert", recuerdo=r.publico(), contagio=True)
            await self.org.pausa(0.35)
        return sospechosos

    # ------------------------------------------------------------------ sueño
    async def consolidar(self) -> dict:
        """Hipocampo -> corteza. Lo que no tiene atributo se fusiona por lóbulo."""
        ahora = self.org.ahora()
        stats = {"fusionados": 0, "resumenes": 0, "movidos": 0}
        recientes = [r for r in self.almacen.todos(["sano"]) if r.zona == "hipocampo"]
        por_lobulo: dict[str, list[Recuerdo]] = {}
        for r in recientes:
            if r.clave:  # los datos con atributo pasan intactos a la corteza
                r.zona = "corteza"
                self.almacen.actualizar(r, "consolidado en la corteza durante el sueño")
                self.org.bus.emitir("memoria", accion="upsert", recuerdo=r.publico())
                stats["movidos"] += 1
            else:
                por_lobulo.setdefault(r.categoria, []).append(r)
        for lobulo, grupo in por_lobulo.items():
            if len(grupo) < 2:
                for r in grupo:
                    r.zona = "corteza"
                    self.almacen.actualizar(r, "consolidado en la corteza")
                    self.org.bus.emitir("memoria", accion="upsert", recuerdo=r.publico())
                    stats["movidos"] += 1
                continue
            texto = await self._resumir(grupo)
            resumen = Recuerdo(texto=texto, fuente="agente", origen="sueño", categoria=lobulo,
                               confianza=round(min(r.confianza for r in grupo), 2),
                               importancia=round(max(r.importancia for r in grupo), 2),
                               zona="corteza", es_resumen=True, origenes=[r.id for r in grupo],
                               envenenado=any(r.envenenado for r in grupo), creado=ahora,
                               historial=[f"resumen de {len(grupo)} recuerdos durante el sueño"])
            self.almacen.agregar(resumen)
            for r in grupo:
                r.estado = "consolidado"
                self.almacen.actualizar(r, f"fusionado en {resumen.id}")
                self.org.bus.emitir("memoria", accion="upsert", recuerdo=r.publico())
            self.org.bus.emitir("memoria", accion="upsert", recuerdo=resumen.publico(), nuevo=True)
            stats["fusionados"] += len(grupo)
            stats["resumenes"] += 1
            await self.org.pausa(0.5)
        return stats

    async def _resumir(self, grupo: list[Recuerdo]) -> str:
        if self.llm.disponible:
            r = await self.llm.json(SISTEMA_RESUMEN, "\n".join(f"- {x.texto}" for x in grupo),
                                    SCHEMA_RESUMEN, 800)
            if r and r.get("resumen"):
                return r["resumen"]
        # Resumen local: agrupa por verbo ("me encanta X", "me gusta Y" -> "Le gusta: X, Y").
        verbos = [("no me gusta", "no le gusta"), ("me encanta", "le gusta"), ("me gustan", "le gusta"),
                  ("me gusta", "le gusta"), ("prefiero", "prefiere"), ("odio", "odia")]
        grupos: dict[str, list[str]] = {}
        sueltos: list[str] = []
        for x in grupo:
            t = x.texto.rstrip(".")
            bajo = t[0].lower() + t[1:] if t else t
            for yo, el in verbos:
                if bajo.startswith(yo + " "):
                    grupos.setdefault(el, []).append(bajo[len(yo) + 1:])
                    break
            else:
                sueltos.append(bajo)
        partes = [f"{el}: {', '.join(cosas)}" for el, cosas in grupos.items()] + sueltos
        texto = "; ".join(partes)
        return texto[0].upper() + texto[1:] + "."
