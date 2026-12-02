"""🛡️ Ganglios linfáticos: sistema inmune. Cuarentena, destrucción y anticuerpos.

Cuando destruyen una toxina disparan la cascada por la sangre:
inflamación ↑, confianza de la fuente ↓ y rastreo de contagio en el cerebro.
"""
from __future__ import annotations

from ..memoria.almacen import Anticuerpo, Recuerdo
from .base import Gota, Organo
from .higado import UMBRAL_SOSPECHA, UMBRAL_TOXICO


class Ganglios(Organo):
    nombre = "ganglios"
    titulo = "Ganglios linfáticos"
    funcion = "Sistema inmune: aísla lo sospechoso en cuarentena, destruye toxinas y crea anticuerpos."

    async def defender(self, gota: Gota) -> bool:
        """Devuelve True si la gota puede seguir su camino."""
        estado = "toxica" if gota.toxicidad >= UMBRAL_TOXICO else (
            "sospechosa" if gota.toxicidad >= UMBRAL_SOSPECHA else "normal")
        await self.llegar(gota, estado)
        if not self.activo:
            self.veredicto(gota, "apagado", "Apagado: nadie neutraliza amenazas")
            return True
        if gota.ruido:
            self.veredicto(gota, "info", "Sin amenaza")
            return True

        if gota.toxicidad >= UMBRAL_TOXICO:
            self.rechazados += 1
            self.estado_organo("alerta", "neutralizando")
            gota.resultado = "destruida"
            self.org.bus.emitir("gota", accion="fin", id=gota.id, organo=self.nombre, resultado="destruida")
            ya_conocido = "anticuerpo" in gota.motivo_toxico
            self.veredicto(gota, "bloqueo", "Destruido" + ("" if ya_conocido else " · se crea un anticuerpo"))
            if not ya_conocido:
                ab = self.almacen.agregar_anticuerpo(
                    Anticuerpo(firma=gota.texto, origen=gota.origen, motivo=gota.motivo_toxico[:160]))
                self.org.multi.anticuerpo_nacido(ab.id, gota.agente)
                self.org.bus.emitir("anticuerpo", accion="nuevo", anticuerpo=ab.publico())
                self.log(f"Toxina destruida. Nace el anticuerpo {ab.id}.", "ok", gota=gota.id)
            else:
                self.log("Toxina neutralizada por memoria inmunológica (0 llamadas al LLM).", "ok", gota=gota.id)
            await self.org.reaccion_toxina(gota)
            return False

        if gota.toxicidad >= UMBRAL_SOSPECHA:
            self.estado_organo("alerta", "cuarentena")
            self.veredicto(gota, "alerta", "En cuarentena: no se usará hasta confirmarlo")
            r = Recuerdo(texto=gota.texto, fuente=gota.fuente, origen=gota.origen,
                         categoria=gota.categoria, clave=gota.clave, valor=gota.valor,
                         confianza=round(1 - gota.toxicidad, 2), importancia=0.3,
                         estado="cuarentena", envenenado=gota.envenenado, agente=gota.agente,
                         motivo=gota.motivo_toxico, historial=["ingresó como sospechoso → cuarentena"])
            self.almacen.agregar(r)
            gota.resultado, gota.recuerdo_id = "cuarentena", r.id
            self.org.bus.emitir("gota", accion="fin", id=gota.id, organo=self.nombre, resultado="cuarentena")
            self.org.bus.emitir("memoria", accion="upsert", recuerdo=r.publico())
            self.log("Aislado en cuarentena: no se usará hasta que alguien lo confirme.", "alerta", gota=gota.id)
            self.sangre.inflamar(0.12)
            return False
        self.veredicto(gota, "ok", "Sin amenaza")
        return True
