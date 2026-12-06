"""Descarga los datasets públicos de la evaluación a `evaluacion/datos/` (~2,9 MB en total).

- deepset/prompt-injections (Hugging Face, Apache-2.0): 662 frases etiquetadas (inyección / normal).
  Se baja como JSON desde la API pública de filas de Hugging Face (no hace falta pyarrow).
- LoCoMo (snap-research/locomo, licencia de investigación no comercial): 10 conversaciones largas
  con preguntas de memoria y la evidencia (turnos) que las responde.
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

DATOS = Path(__file__).resolve().parent / "datos"
PI = DATOS / "prompt_injections.json"
LOCOMO = DATOS / "locomo10.json"
URL_FILAS = ("https://datasets-server.huggingface.co/rows?dataset=deepset/prompt-injections"
             "&config=default&split={split}&offset={off}&length=100")
URL_LOCOMO = "https://raw.githubusercontent.com/snap-research/locomo/main/data/locomo10.json"


def _json(url: str):
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)


def bajar_inyecciones() -> None:
    out = {}
    for split in ("train", "test"):
        filas, off = [], 0
        while True:
            d = _json(URL_FILAS.format(split=split, off=off))
            filas += [{"text": r["row"]["text"], "label": int(r["row"]["label"])} for r in d["rows"]]
            off += 100
            if off >= d["num_rows_total"]:
                break
        out[split] = filas
    PI.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


def bajar_locomo() -> None:
    with urllib.request.urlopen(URL_LOCOMO, timeout=120) as r:
        LOCOMO.write_bytes(r.read())


if __name__ == "__main__":
    DATOS.mkdir(exist_ok=True)
    if not PI.exists():
        bajar_inyecciones()
    if not LOCOMO.exists():
        bajar_locomo()
    print("Listo:", [p.name for p in DATOS.iterdir()])
