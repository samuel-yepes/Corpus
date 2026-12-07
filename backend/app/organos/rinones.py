"""🫘 Riñones: filtran ruido, duplicados y datos caducados.

Leen la sangre: con presión alta (memoria llena) o inflamación (ataque en curso)
se vuelven más estrictos.
"""
from __future__ import annotations

import re

from ..memoria.embeddings import embed, normalizar, similitud
from .base import Gota, Organo

UMBRAL_DUPLICADO = 0.9


def _sin_puntuacion(texto: str) -> str:
    """«Mi perro se llama Toby.» y «mi perro se llama Toby» son la misma frase."""
    return re.sub(r"^\W+|\W+$", "", normalizar(texto))


class Rinones(Organo):
    nombre = "rinones"
    titulo = "Riñones"
    funcion = "Filtran la basura: ruido, duplicados y datos caducados nunca llegan al cerebro."

    def _desechar(self, gota: Gota, motivo: str, resultado: str = "desechada", corto: str = "") -> bool:
        self.rechazados += 1
        self.veredicto(gota, "info" if resultado == "reforzada" else "bloqueo", corto or motivo)
        gota.resultado = resultado
        gota.motivo_fin = f"{motivo} [toxicidad {gota.toxicidad:.2f}, inflamación {self.sangre.inflamacion:.2f}, presión {self.sangre.presion:.2f}]"
        self.org.bus.emitir("gota", accion="fin", id=gota.id, organo=self.nombre, resultado=resultado)
        self.log(motivo, "info" if resultado == "desechada" else "ok", gota=gota.id)
        return False

    async def filtrar(self, gota: Gota) -> bool:
        await self.llegar(gota, "ruido" if gota.ruido and self.activo else "normal")
        if not self.activo:
            self.veredicto(gota, "apagado", "Apagado: entra todo, también la basura")
            return True
        self.estado_organo("activo", "filtrando")

        if gota.ruido:
            return self._desechar(gota, f"Desechado como ruido: «{gota.texto[:40]}». 0 tokens guardados.", corto="Basura: no vale la pena recordarlo")

        # Duplicado: misma clave y valor, o casi el mismo texto -> refuerza el original.
        v, frase = embed(gota.texto), _sin_puntuacion(gota.texto)
        for r in self.almacen.todos(["sano"]):
            mismo_valor = gota.clave and r.clave == gota.clave and (r.valor or "").lower() == (gota.valor or "").lower()
            if mismo_valor or (frase and _sin_puntuacion(r.texto) == frase) or similitud(v, self.almacen.vectores[r.id]) >= UMBRAL_DUPLICADO:
                r.refuerzos += 1
                r.confianza = min(0.99, r.confianza + 0.04)
                self.almacen.actualizar(r, "reforzado por un duplicado")
                self.org.bus.emitir("memoria", accion="upsert", recuerdo=r.publico(), destello=True)
                return self._desechar(gota, f"Duplicado: refuerza el recuerdo {r.id} en vez de copiarlo.", "reforzada", corto="Ya lo sabía: refuerza el recuerdo existente")

        if self.sangre.circulacion:
            # Inflamación: modo estricto con lo externo que huele raro.
            if gota.externa and self.sangre.inflamacion >= 0.35 and gota.toxicidad >= 0.3:
                self.estado_organo("alerta", "modo estricto")
                return self._desechar(gota, "Modo estricto por inflamación: dato externo dudoso descartado.", corto="Modo estricto por la alerta: descartado")
            # Presión: memoria casi llena, solo entra lo valioso.
            if self.sangre.presion >= 0.85 and not gota.clave and gota.externa:
                self.estado_organo("alerta", "presión alta")
                return self._desechar(gota, "Presión alta: dato externo de bajo valor descartado para no saturar la memoria.", corto="Memoria llena: no es lo bastante importante")
        self.veredicto(gota, "ok", "Útil: merece recordarse")
        return True
