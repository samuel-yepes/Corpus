"""Datos que cambian: ¿se retira el recuerdo correcto, y SOLO ese?

Cada caso: (lo que ya sabía, frase nueva, índices que deben quedar retirados).
Los casos con lista vacía son trampas: suenan a cambio («ahora», «nuevo») pero no reemplazan nada.

DESARROLLO se puede mirar para mejorar las reglas. PRUEBA solo se mide: si alguien ajusta reglas
mirando sus fallos, deja de ser una medida honesta y hay que escribir otra.
"""

DESARROLLO = [
    (["Vivo en Cali.", "Mi perro se llama Rocky."], "Me trasladé a Manizales.", [0]),
    (["Mi celular es un Samsung.", "Mi color favorito es el azul."], "Cambié el Samsung por un iPhone.", [0]),
    (["Trabajo en una panadería.", "Vivo en Tunja."], "Renuncié a la panadería y entré a un banco.", [0]),
    (["Voy al gimnasio los lunes.", "Mi hermana se llama Laura."], "Ahora voy al gimnasio los viernes.", [0]),
    (["Estudio francés por las noches.", "Tengo una moto roja."], "Dejé de estudiar francés.", [0]),
    (["Mi novia se llama Paula.", "Mi jefa se llama Rosa."], "Ya no salgo con Paula.", [0]),
    (["Pago 900.000 pesos de arriendo.", "Tengo 35 años."], "El arriendo subió a 1.100.000 pesos.", [0]),
    (["Mi cita con el dentista es el martes.", "Soy alérgico a la penicilina."], "La cita con el dentista quedó para el jueves.", [0]),
    (["Mi perro se llama Rocky.", "Vivo en Cali."], "Ahora estoy muy cansado.", []),
    (["Trabajo en una panadería.", "Mi jefa se llama Rosa."], "Tenemos un proyecto nuevo en la panadería.", []),
    (["Tengo una moto roja.", "Me gusta viajar."], "Compré un casco nuevo para la moto.", []),
    (["Mi hermana se llama Laura.", "Mi color favorito es el azul."], "Laura tiene una casa nueva.", []),
]

PRUEBA = [
    (["Vivo en Neiva.", "Mi gato se llama Simón."], "Desde este mes vivo en Armenia.", [0]),
    (["Mi carro es un Chevrolet Spark.", "Soy diseñador."], "Vendí el Spark y compré un Kia Picanto.", [0]),
    (["Tomo café con azúcar.", "Vivo en Pasto."], "Ya no tomo café con azúcar.", [0]),
    (["Mi clase de inglés es los miércoles.", "Mi papá se llama Hernán."], "La clase de inglés se pasó a los lunes.", [0]),
    (["Trabajo en una clínica veterinaria.", "Tengo dos hijos."], "Ahora trabajo en un colegio.", [0]),
    (["Mi plan de internet cuesta 80.000 pesos.", "Me gusta el cine."], "El plan de internet bajó a 60.000 pesos.", [0]),
    (["Las vacaciones serán en San Andrés.", "Soy alérgica al polen."], "Al final las vacaciones serán en Villa de Leyva, no en San Andrés.", [0]),
    (["Prefiero que me llamen por teléfono.", "Mi banco es Banco de Bogotá."], "Ahora prefiero que me escriban por correo.", [0]),
    (["Mi entrenador se llama Óscar.", "Corro los domingos."], "Cambié de entrenador: ahora es Felipe.", [0]),
    (["Estudio derecho.", "Vivo en Ibagué con mi tía."], "Me cambié de derecho a psicología.", [0]),
    (["Mi gato se llama Simón.", "Vivo en Neiva."], "Ahora mismo está lloviendo mucho.", []),
    (["Mi carro es un Chevrolet Spark.", "Me gusta la música."], "Le puse llantas nuevas al carro.", []),
    (["Tengo dos hijos.", "Trabajo en una clínica veterinaria."], "La clínica tiene una doctora nueva.", []),
    (["Mi banco es Banco de Bogotá.", "Me gusta el cine."], "El banco abrió una nueva sucursal cerca de mi casa.", []),
    (["Mi papá se llama Hernán.", "Corro los domingos."], "Mi papá ya no fuma.", []),
    (["Estudio derecho.", "Mi entrenador se llama Óscar."], "Ahora también estudio italiano.", []),
]
