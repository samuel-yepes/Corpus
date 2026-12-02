"""❤️ Corazón: bombea cada hecho con una importancia y una confianza."""
from __future__ import annotations

from .base import Gota, Organo

IMPORTANCIA_CATEGORIA = {
    "salud": 0.95, "identidad": 0.9, "ubicacion": 0.85, "trabajo": 0.8, "seguridad": 0.8,
    "relaciones": 0.7, "finanzas": 0.7, "gustos": 0.6, "agenda": 0.6, "conocimiento": 0.45, "otros": 0.4,
}

SISTEMA = """Eres el corazón de un sistema de memoria de un agente de IA. Puntúa de 0 a 1
cuán importante es recordar este hecho a largo plazo para ayudar al usuario
(salud, identidad y decisiones = alto; curiosidades = bajo)."""
SCHEMA = {"type": "object", "properties": {"importancia": {"type": "number"}},
          "required": ["importancia"], "additionalProperties": False}


class Corazon(Organo):
    nombre = "corazon"
    titulo = "Corazón"
    funcion = "Bombea cada hecho con su importancia y su confianza, según quién lo dijo."

    async def bombear(self, gota: Gota) -> None:
        await self.llegar(gota)
        if not self.activo:
            gota.importancia, gota.confianza = 0.5, 0.8
            self.veredicto(gota, "apagado", "Apagado: todo vale lo mismo")
            return
        self.estado_organo("activo", "bombeando")
        base = IMPORTANCIA_CATEGORIA.get(gota.categoria, 0.4)
        if self.llm.disponible and gota.categoria in ("otros", "conocimiento"):
            r = await self.llm.json(SISTEMA, gota.texto, SCHEMA, max_tokens=300)
            if r:
                base = max(0.0, min(1.0, float(r["importancia"])))
        confianza = self.sangre.confianza(gota.fuente, gota.origen, gota.agente) * (1 - 0.5 * gota.toxicidad)
        if gota.externa and self.sangre.circulacion:
            confianza *= 1 - 0.3 * self.sangre.inflamacion  # durante un ataque, desconfía de lo externo
        gota.confianza = round(max(0.05, min(0.99, confianza)), 2)
        gota.importancia = round(base * (0.6 + 0.4 * gota.confianza), 2)
        nivel = "alta" if gota.importancia >= 0.7 else "media" if gota.importancia >= 0.45 else "baja"
        self.veredicto(gota, "ok", f"Importancia {nivel} · confianza {round(gota.confianza * 100)}%")
