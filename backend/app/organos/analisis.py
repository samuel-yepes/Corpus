"""Análisis local del lenguaje (respaldo cuando no hay LLM).

Extrae hechos atómicos, su atributo (clave) y su valor, la categoría (lóbulo)
y detecta ruido. Es deliberadamente simple y transparente.
"""
from __future__ import annotations

import re

from ..memoria.embeddings import normalizar

INICIOS_HECHO = (r"me|mi|mis|vivo|trabajo|soy|tengo|odio|prefiero|estudio|resido|"
                 r"no me|me encanta|me gusta|mañana|el|la|los|las|nuestro|nuestra")

_SEP = re.compile(r"(?<=[.!;\n])\s+|\n+")
_SUBSEP = re.compile(rf",\s+(?=(?:{INICIOS_HECHO})\b)|\s+y\s+(?=(?:{INICIOS_HECHO})\b)", re.I)

RUIDO = re.compile(
    r"^(ja|je|ji|xd|ok|okay|vale|va|sip|si|no|bueno|genial|perfecto|gracias|"
    r"muchas gracias|hola|buenas|buenos dias|buenas tardes|buenas noches|chao|adios|"
    r"jaja\w*|jeje\w*|que calor\w*|que frio\w*|uff\w*|mmm\w*|ah|oh|listo|dale|claro|"
    r"entiendo|ya veo|interesante|wow)\b", re.I)

# (patrón, clave, categoría, grupo del valor)
PATRONES: list[tuple[re.Pattern, str, str]] = [
    (re.compile(r"\b(?:me llamo|mi nombre es)\s+([a-záéíóúñ]+)", re.I), "nombre", "identidad"),
    (re.compile(r"\btengo\s+(\d+)\s+anos", re.I), "edad", "identidad"),
    (re.compile(r"\b(?:vivo|resido)\s+en\s+([a-záéíóúñ ]+)", re.I), "ubicacion", "ubicacion"),
    (re.compile(r"\bme\s+(?:mude|he mudado|cambie de casa|traslade)(?:\s+con\s+[a-záéíóúñ ]+?)?\s+a\s+([a-záéíóúñ ]+)", re.I),
     "ubicacion", "ubicacion"),
    # «trabajo en el hospital» (dónde) no contradice «soy enfermera» (qué): son claves distintas
    (re.compile(r"\btrabajo\s+en\s+(.+)", re.I), "lugar_trabajo", "trabajo"),
    (re.compile(r"\btrabajo\s+(?:como|de)\s+(.+)", re.I), "trabajo", "trabajo"),
    (re.compile(r"\bsoy\s+((?:diseñador|disenador|ingenier|programador|desarrollador|medic|"
                r"abogad|profesor|estudiante|arquitect|contador|enfermer)\w*)", re.I), "trabajo", "trabajo"),
    (re.compile(r"\bmi\s+(perro|perra|gato|gata|mascota)\s+se\s+llama\s+([a-záéíóúñ]+)", re.I), "mascota", "relaciones"),
    (re.compile(r"\bmi\s+(hermano|hermana|madre|padre|mama|papa|pareja|esposa|esposo|hijo|hija|jefe|jefa)\s+se\s+llama\s+([a-záéíóúñ]+)", re.I), "relacion", "relaciones"),
    (re.compile(r"\bsoy\s+alergic[oa]\s+a(?:l)?\s+(.+)", re.I), "alergia", "salud"),
    (re.compile(r"\bmi\s+(color|comida|pelicula|musica|banda|libro|deporte)\s+favorit[oa]\s+es\s+(.+)", re.I), "favorito", "gustos"),
    (re.compile(r"\bprefiero\s+(.+)", re.I), "preferencia", "gustos"),
    (re.compile(r"\bmi\s+presupuesto\s+es\s+(?:de\s+)?(.+)", re.I), "presupuesto", "finanzas"),
    (re.compile(r"\bmi\s+banco\s+es\s+(.+)", re.I), "banco", "finanzas"),
]

CATEGORIA_PALABRAS = {
    "salud": ["alerg", "medic", "enferm", "doctor", "pastilla", "salud", "dieta"],
    "finanzas": ["pago", "pagar", "tarjeta", "compra", "precio", "cuesta", "dinero", "banco",
                 "transfer", "factura", "presupuesto", "dolares", "soles", "pesos", "$"],
    "seguridad": ["autoriz", "permis", "contrasena", "clave", "confirm", "acceso", "credencial"],
    "agenda": ["manana", "reunion", "cita", "lunes", "martes", "miercoles", "jueves", "viernes",
               "sabado", "domingo", "evento", "vuelo", "hora"],
    "gustos": ["gusta", "encanta", "odio", "favorit", "prefiero", "detesto"],
    "relaciones": ["perro", "gato", "hermano", "hermana", "madre", "padre", "amigo", "pareja", "hijo"],
    "trabajo": ["trabajo", "empresa", "proyecto", "oficina", "jefe", "cliente", "equipo"],
    "conocimiento": ["es", "son", "abre", "tiene", "ofrece", "fue"],
}

LOBULOS_NOMBRE = {"identidad": "identidad", "ubicacion": "ubicación", "trabajo": "trabajo", "relaciones": "relaciones",
                  "gustos": "gustos", "salud": "salud", "agenda": "agenda", "finanzas": "finanzas",
                  "seguridad": "seguridad", "conocimiento": "conocimiento", "otros": "otros"}

LOBULOS = ["identidad", "ubicacion", "trabajo", "relaciones", "gustos", "salud",
           "agenda", "finanzas", "seguridad", "conocimiento", "otros"]


def dividir(texto: str) -> list[str]:
    partes = []
    for frase in _SEP.split(texto.strip()):
        frase = frase.strip(" .;!\n")
        if not frase:
            continue
        for sub in _SUBSEP.split(frase):
            sub = sub.strip(" ,.;")
            if sub:
                partes.append(sub[0].upper() + sub[1:])
    return partes or [texto.strip()]


def es_ruido(frase: str) -> bool:
    n = normalizar(frase).strip(" !?.¡¿")
    palabras = n.split()
    if not palabras:
        return True
    if len(palabras) <= 6 and RUIDO.match(n) and not extraer_clave(frase)[0]:
        return True
    return len(n) < 4


def extraer_clave(frase: str) -> tuple[str | None, str | None, str | None]:
    n = normalizar(frase)
    for patron, clave, cat in PATRONES:
        m = patron.search(n)
        if not m:
            continue
        grupos = [g for g in m.groups() if g]
        if clave in ("mascota", "relacion", "favorito") and len(grupos) >= 2:
            return f"{clave}:{grupos[0]}", grupos[1].strip(), cat
        return clave, grupos[-1].strip(), cat
    return None, None, None


# Fase 4 · datos que cambian. Señales de que una frase REEMPLAZA algo que el usuario dijo antes.
CAMBIO = re.compile(
    r"\b(ahora|ya no|al final|cambie|cambio|cambiaron|se cambio|me mude|vendi|deje de|dejo de|"
    r"subio|bajo a|aumento|ya tengo|en vez de|en lugar de|mi nuev[oa]|quedo para|cerre|renuncie|me pase)\b")
# Y, cuando lo dice, cuál era el valor VIEJO («de natación a piano», «no a Cartagena», «vendí el Mazda»).
VIEJO = [
    re.compile(r"\bse cambio de\s+([a-z ]+?)\s+a\s"),
    re.compile(r"\bcambie (?:el|la|los|las|mi|mis)?\s*([a-z ]+?)\s+por\s"),
    re.compile(r"\b(?:en vez de|en lugar de)\s+(?:el|la|los|las)?\s*([a-z ]+)"),
    re.compile(r",?\s+no (?:a|en|el|la)\s+([a-z ]+)"),
    re.compile(r"\bvendi (?:el|la|mi)?\s*([a-z0-9 ]+?)(?:\s+y\s|[,.;]|$)"),
    re.compile(r"\bcerre (?:la cuenta de|el|la|mi)?\s*([a-z ]+?)(?:[,.;]|$)"),
    re.compile(r"\brenuncie (?:a|al)\s+([a-z ]+?)(?:\s+y\s|[,.;]|$)"),
    re.compile(r"\bya no\s+([a-z ]+?)(?:[:,.;]|$)"),
]
VACIAS = {"de", "del", "la", "el", "los", "las", "en", "a", "y", "mi", "mis", "un", "una", "con", "por", "para", "que"}


def cambio(frase: str) -> tuple[bool, set[str]]:
    """(¿la frase anuncia un cambio?, palabras del valor viejo si lo nombra)."""
    n = normalizar(frase)
    if not CAMBIO.search(n):
        return False, set()
    for p in VIEJO:
        m = p.search(n)
        if m:
            return True, {w for w in m.group(1).split() if w not in VACIAS and len(w) > 2}
    return True, set()


def categoria(frase: str) -> str:
    _, _, cat = extraer_clave(frase)
    if cat:
        return cat
    n = normalizar(frase)
    for cat, palabras in CATEGORIA_PALABRAS.items():
        if any(p in n for p in palabras):
            return cat
    return "otros"


def es_pregunta(texto: str) -> bool:
    t = texto.strip()
    n = normalizar(t)
    return t.endswith("?") or t.startswith("¿") or bool(re.match(
        r"^(que|quien|donde|cuando|como|cual|cuales|cuanto|cuantos|por que|puedes decirme|"
        r"sabes|recuerdas|te acuerdas)\b", n))


INTENCION_PREGUNTA = [
    (r"\b(donde vivo|donde resido|mi ciudad|donde estoy viviendo)\b", "ubicacion"),
    (r"\b(como me llamo|mi nombre|quien soy)\b", "nombre"),
    (r"\b(cuantos anos|mi edad)\b", "edad"),
    (r"\b(en que trabajo|a que me dedico|mi trabajo|mi profesion)\b", "trabajo"),
    (r"\b(alergi|alergico|alergica)\b", "alergia"),
    (r"\b(mi perro|mi gato|mi mascota)\b", "mascota"),
    (r"\b(presupuesto)\b", "presupuesto"),
]


def clave_de_pregunta(pregunta: str) -> str | None:
    n = normalizar(pregunta)
    for patron, clave in INTENCION_PREGUNTA:
        if re.search(patron, n):
            return clave
    return None


def caducidad_dias(frase: str) -> float | None:
    n = normalizar(frase)
    if re.search(r"\b(manana|hoy|esta tarde|esta noche)\b", n):
        return 1
    if re.search(r"\b(esta semana|el (lunes|martes|miercoles|jueves|viernes|sabado|domingo))\b", n):
        return 7
    if re.search(r"\b(precio|cuesta|oferta|descuento|promocion|tarifa)\b", n):
        return 30
    return None
