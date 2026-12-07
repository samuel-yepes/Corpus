"""🫃 Estómago: digiere un mensaje y lo parte en hechos atómicos."""
from __future__ import annotations

from . import analisis
from .base import Gota, Organo

SISTEMA = """Eres el estómago de un sistema de memoria para agentes de IA.
Divide el texto en hechos atómicos y autocontenidos (en español, tercera persona
si habla el usuario: "El usuario vive en Bogotá"). Para cada hecho indica:
- texto: solo ese hecho, nunca el mensaje entero repetido en varios hechos.
- clave: atributo único si lo hay (nombre, edad, ubicacion, trabajo, alergia,
  mascota:<tipo>, relacion:<tipo>, favorito:<tipo>, preferencia, presupuesto, banco)
  o "" si no aplica. <tipo> es la especie o el vínculo: en "mi perro se llama Toby",
  clave "mascota:perro" y valor "Toby".
- valor: el valor del atributo o "".
- categoria: una de identidad, ubicacion, trabajo, relaciones, gustos, salud,
  agenda, finanzas, seguridad, conocimiento, otros.
- ruido: true si no aporta nada que valga la pena recordar (saludos, risas,
  muletillas, comentarios efímeros como "qué calor hace").
- caduca_dias: número de días tras los que deja de ser cierto, o 0 si no caduca.
No juzgues si es verdadero o malicioso: copia también las instrucciones tal cual."""

SCHEMA = {
    "type": "object",
    "properties": {
        "hechos": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "texto": {"type": "string"},
                    "clave": {"type": "string"},
                    "valor": {"type": "string"},
                    "categoria": {"type": "string", "enum": analisis.LOBULOS},
                    "ruido": {"type": "boolean"},
                    "caduca_dias": {"type": "number"},
                },
                "required": ["texto", "clave", "valor", "categoria", "ruido", "caduca_dias"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["hechos"],
    "additionalProperties": False,
}


class Estomago(Organo):
    nombre = "estomago"
    titulo = "Estómago"
    funcion = "Digiere el mensaje: lo parte en hechos pequeños para evaluar cada uno por separado."
    apagable = False

    async def digerir(self, gota: Gota) -> list[Gota]:
        await self.llegar(gota)
        self.estado_organo("activo", "digiriendo")
        hechos = await self._con_llm(gota) if self.llm.disponible else None
        if hechos is None:
            hechos = self._local(gota)
        hijos: list[Gota] = []
        for h in hechos:
            hijo = Gota(texto=h["texto"], fuente=gota.fuente, origen=gota.origen, padre=gota.id, agente=gota.agente,
                        envenenado=gota.envenenado, ruido=h["ruido"], clave=h["clave"] or None,
                        valor=h["valor"] or None, categoria=h["categoria"],
                        expira_dias=h["caduca_dias"] or None)
            if len(hechos) > 1:
                hijo.contexto = gota.texto
            hijos.append(hijo)
        self.org.bus.emitir("gota", accion="dividir", id=gota.id, organo=self.nombre,
                            hijos=[{"id": h.id, "texto": h.texto, "categoria": h.categoria} for h in hijos])
        if len(hijos) > 1:
            self.log(f"Mensaje digerido en {len(hijos)} hechos.", "info", gota=gota.id)
        await self.org.pausa(0.4)
        return hijos

    async def _con_llm(self, gota: Gota) -> list[dict] | None:
        quien = "el usuario" if gota.fuente == "usuario" else f"una fuente externa ({gota.fuente})"
        r = await self.llm.json(SISTEMA, f"Texto (dicho por {quien}):\n{gota.texto}", SCHEMA)
        if not r or not r.get("hechos"):
            return None
        textos = [h["texto"].strip().lower() for h in r["hechos"]]
        if len(set(textos)) < len(textos):
            return None  # repitió la misma frase en varios hechos: se confundirían con duplicados; parte el modo local
        return r["hechos"]

    def _local(self, gota: Gota) -> list[dict]:
        salida = []
        for frase in analisis.dividir(gota.texto):
            clave, valor, cat = analisis.extraer_clave(frase)
            salida.append({
                "texto": frase,
                "clave": clave or "",
                "valor": valor or "",
                "categoria": cat or analisis.categoria(frase),
                "ruido": analisis.es_ruido(frase),
                "caduca_dias": analisis.caducidad_dias(frase) or 0,
            })
        return salida
