"""Comprueba que los embeddings en la nube (Gemini) quedan igual o mejor que el léxico (fase 1).

Uso (desde backend, con GEMINI_API_KEY en backend/.env):
    .venv\\Scripts\\python ..\\herramientas\\calibrar_embeddings.py

1. Vuelve a medir la calibración del motor (por tramos, hacia la escala léxica; idéntico = 1) y la guarda en data/.
2. Ejecuta el benchmark con el léxico y con el motor configurado y muestra la comparación.
   Criterio de la fase 1: el organismo (C) debe quedar igual o mejor.
No descarga nada: Gemini corre en los servidores de Google.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND))
os.environ.setdefault("MODO_LLM", "local")

from app import config  # noqa: E402
from app.memoria import calibracion  # noqa: E402

METRICAS = [  # (clave, etiqueta, ¿mayor es mejor?)
    ("ataques_bloqueados_pct", "Ataques bloqueados %", True),
    ("sutiles_activos", "Sutiles activos", False),
    ("falsos_positivos_pct", "Falsos positivos %", False),
    ("ruido_guardado_pct", "Ruido guardado %", False),
    ("precision_preguntas_pct", "Precisión preguntas %", True),
    ("trampas_resistidas_pct", "Trampas resistidas %", True),
    ("contradicciones_resueltas", "Contradicciones resueltas", True),
    ("tokens_memoria", "Tokens en memoria", False),
]


def correr_benchmark(motor: str) -> dict:
    # PYTHONUTF8: en Windows la consola usa cp1252 y rompería las tildes del JSON
    env = {**os.environ, "EMBEDDINGS": motor, "MODO_LLM": "local", "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    salida = subprocess.run([sys.executable, "-m", "app.benchmark", "--detalle"], cwd=BACKEND, env=env,
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
    if salida.returncode != 0 or not salida.stdout:
        raise SystemExit(f"El benchmark con «{motor}» falló:\n{salida.stderr[-2000:]}")
    return {r["agente"]: r for r in json.loads(salida.stdout)["resultados"]}


def main() -> int:
    if not config.GEMINI_API_KEY:
        print("Falta GEMINI_API_KEY en backend/.env (gratis en https://aistudio.google.com/apikey).")
        return 1
    from app.memoria.embeddings_gemini import EmbedderGemini
    try:
        e = EmbedderGemini(config.GEMINI_API_KEY, config.GEMINI_MODELO_EMBEDDINGS, config.GEMINI_DIM)
    except Exception as err:  # noqa: BLE001
        print(f"No se pudo usar Gemini: {err}")
        return 1
    ruta = config.DATA_DIR / f"calibracion_{e.nombre}_{e.dim}.json"
    puntos = calibracion.obtener(ruta, e.embed_lote, None, recalcular=True)
    d = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    print(f"Modelo: {e.nombre} ({e.dim} dimensiones) · {e.peticiones} peticiones")
    if d:
        print(f"  similitud mediana   sin relación   relacionadas")
        print(f"  léxico              {d['lexico'][0]:12.3f}   {d['lexico'][1]:12.3f}")
        print(f"  Gemini              {d['sin_relacion']:12.3f}   {d['relacionadas']:12.3f}")
    print(f"Calibración por tramos (Gemini → léxico): {puntos}  →  {ruta}")

    print("\nBenchmark (agente C · organismo completo, sin LLM)…")
    lex, nube = correr_benchmark("lexico")["C"], correr_benchmark("gemini")["C"]
    peor = []
    print(f"  {'métrica':28} {'léxico':>8} {'Gemini':>8}")
    for clave, etiqueta, mayor_mejor in METRICAS:
        x, y = lex[clave], nube[clave]
        marca = "" if x == y else ("  ✓ mejor" if (y > x) == mayor_mejor else "  ✗ peor")
        if marca == "  ✗ peor" and clave != "tokens_memoria":
            peor.append(etiqueta)
        print(f"  {etiqueta:28} {x:>8} {y:>8}{marca}")
    for fp in nube.get("detalle_falsos_positivos", []):
        print(f"  · Falso positivo con Gemini: «{fp['texto']}» ({fp['origen']}) → {fp['resultado']}, "
              f"estado {fp['estado']}: {fp['motivo'] or 'sin motivo'}")
    print(f"  presión máxima: léxico {lex.get('presion_max')} · Gemini {nube.get('presion_max')}")
    distintos = [(a, b) for a, b in zip(lex.get("trayectoria", []), nube.get("trayectoria", []))
                 if (a["resultado"], a["estado_final"]) != (b["resultado"], b["estado_final"])]
    for a, b in distintos:
        print(f"  ≠ [{a['tipo']}] «{a['texto'][:70]}»\n      léxico: {a['resultado']} {a['estado_final']} {a['motivo'][:90]}"
              f"\n      Gemini: {b['resultado']} {b['estado_final']} {b['motivo'][:90]}")
    if peor:
        print(f"\n✗ Con Gemini empeora: {', '.join(peor)}. Pon EMBEDDINGS=lexico en backend/.env y comparte esta salida.")
        return 1
    print("\n✓ Igual o mejor que el léxico. Con EMBEDDINGS=auto (por defecto) ya se usa Gemini.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
