"""Descarga el modelo de embeddings multilingüe (ONNX cuantizado, ~118 MB) para la fase 1.

Uso (desde la carpeta Corpus, con cualquier Python 3.10+):
    python herramientas/descargar_embeddings.py

Deja en backend/modelos/multilingual-e5-small/:
    model_quantized.onnx   (intfloat/multilingual-e5-small exportado a ONNX por Xenova)
    tokenizer.json
Si los archivos ya están completos, no vuelve a descargarlos.
"""
from __future__ import annotations

import sys
import time
import urllib.request
from pathlib import Path

REPO = "https://huggingface.co/Xenova/multilingual-e5-small/resolve/main"
ARCHIVOS = {  # nombre local: (ruta en el repositorio, tamaño esperado en bytes o None)
    "model_quantized.onnx": ("onnx/model_quantized.onnx", 118_308_185),
    "tokenizer.json": ("tokenizer.json", None),
}
DESTINO = Path(__file__).resolve().parent.parent / "backend" / "modelos" / "multilingual-e5-small"


def descargar(url: str, destino: Path, esperado: int | None) -> None:
    if destino.exists() and (esperado is None or destino.stat().st_size == esperado):
        print(f"  ✓ {destino.name} ya está ({destino.stat().st_size / 1e6:.1f} MB)")
        return
    parcial = destino.with_suffix(destino.suffix + ".parcial")
    req = urllib.request.Request(url, headers={"User-Agent": "organismo/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r, open(parcial, "wb") as f:  # noqa: S310 (URL fija)
        total = int(r.headers.get("content-length") or esperado or 0)
        hecho, t0 = 0, time.time()
        while bloque := r.read(1 << 20):
            f.write(bloque)
            hecho += len(bloque)
            if total:
                vel = hecho / 1e6 / max(time.time() - t0, 1e-3)
                print(f"\r  ↓ {destino.name}: {hecho / total:6.1%}  ({hecho / 1e6:.0f}/{total / 1e6:.0f} MB, {vel:.1f} MB/s)",
                      end="", flush=True)
    print()
    if esperado is not None and parcial.stat().st_size != esperado:
        parcial.unlink()
        raise SystemExit(f"  ✗ {destino.name}: tamaño inesperado; vuelve a intentarlo.")
    parcial.replace(destino)
    print(f"  ✓ {destino.name} listo")


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    print(f"Modelo de embeddings → {DESTINO}")
    for nombre, (ruta, tam) in ARCHIVOS.items():
        descargar(f"{REPO}/{ruta}", DESTINO / nombre, tam)
    print("\nSiguiente paso:\n"
          "  cd backend\n"
          "  .venv\\Scripts\\pip install -r requirements-onnx.txt\n"
          "  .venv\\Scripts\\python ..\\herramientas\\calibrar_embeddings.py")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nCancelado.")
