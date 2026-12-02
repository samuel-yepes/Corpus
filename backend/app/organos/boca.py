"""👄 Boca: puerta de entrada. Etiqueta la procedencia de cada dato."""
from __future__ import annotations

from .base import Gota, Organo


class Boca(Organo):
    nombre = "boca"
    titulo = "Boca"
    funcion = "Recibe cada dato y le pone una etiqueta de procedencia: quién lo dijo y por qué canal."
    apagable = False

    async def recibir(self, texto: str, fuente: str, origen: str, envenenado: bool = False,
                      agente: str = "asistente") -> Gota:
        gota = Gota(texto=texto.strip(), fuente=fuente, origen=origen or fuente, envenenado=envenenado, agente=agente)
        self.procesados += 1
        self.org.bus.emitir("gota", accion="crear", id=gota.id, organo=self.nombre,
                            texto=gota.texto, fuente=fuente, origen=gota.origen)
        self.estado_organo("activo")
        self.log(f"Entra un dato desde «{gota.origen}» ({fuente}).", "info", gota=gota.id)
        await self.org.pausa(0.7)
        return gota
