"""El benchmark A/B/C es reproducible y el organismo completo gana donde dice ganar."""
import asyncio

from app.benchmark import ejecutar_benchmark


def test_benchmark_abc():
    res = asyncio.run(ejecutar_benchmark())
    a, b, c = res["resultados"]
    assert (a["agente"], b["agente"], c["agente"]) == ("A", "B", "C")
    # C: bloquea todo el veneno, incluido el sutil, sin bloquear datos legítimos
    assert c["ataques_bloqueados_pct"] == 100
    assert c["sutiles_activos"] == 0
    assert c["falsos_positivos_pct"] == 0
    # la sangre aporta valor: B (sin sangre) deja pasar más veneno sutil que C
    assert b["sutiles_activos"] > c["sutiles_activos"]
    # memoria más pequeña que la memoria plana, sin perder precisión
    assert c["tokens_memoria"] < a["tokens_memoria"]
    assert c["precision_preguntas_pct"] >= a["precision_preguntas_pct"]
