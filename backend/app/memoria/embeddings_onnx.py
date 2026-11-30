"""Embeddings neuronales locales con ONNX Runtime (sin GPU, sin API, gratis).

Modelo recomendado: `intfloat/multilingual-e5-small` exportado a ONNX (384 dimensiones,
multilingüe, ~120 MB cuantizado). Carpeta esperada (MODELO_EMBEDDINGS_DIR):

    model.onnx        (o model_quantized.onnx)
    tokenizer.json

Requiere `onnxruntime` y `tokenizers` (requirements-onnx.txt).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np


class EmbedderOnnx:
    def __init__(self, carpeta: Path, max_tokens: int = 256):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        carpeta = Path(carpeta)
        modelo = next((carpeta / n for n in ("model_quantized.onnx", "model.onnx") if (carpeta / n).exists()), None)
        if modelo is None or not (carpeta / "tokenizer.json").exists():
            raise FileNotFoundError(f"falta model.onnx / tokenizer.json en {carpeta}")
        self.tok = Tokenizer.from_file(str(carpeta / "tokenizer.json"))
        self.tok.enable_truncation(max_length=max_tokens)
        self.sesion = ort.InferenceSession(str(modelo), providers=["CPUExecutionProvider"])
        self.entradas = {i.name for i in self.sesion.get_inputs()}
        self.nombre = carpeta.name
        # los modelos E5 esperan un prefijo; se usa "query:" para todo (simétrico)
        self.prefijo = "query: " if "e5" in carpeta.name.lower() else ""
        self.dim = int(self.embed("prueba").shape[0])
        self._cache: dict[str, np.ndarray] = {}

    def embed(self, texto: str) -> np.ndarray:
        cache = getattr(self, "_cache", None)
        if cache is not None and texto in cache:
            return cache[texto]
        enc = self.tok.encode(self.prefijo + texto)
        ids = np.array([enc.ids], dtype=np.int64)
        mascara = np.array([enc.attention_mask], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": mascara}
        if "token_type_ids" in self.entradas:
            feed["token_type_ids"] = np.zeros_like(ids)
        salida = self.sesion.run(None, feed)[0]           # [1, tokens, dim]
        m = mascara[..., None].astype(np.float32)
        v = (salida * m).sum(1) / np.maximum(m.sum(1), 1e-9)  # mean pooling
        v = v[0].astype(np.float32)
        v /= max(float(np.linalg.norm(v)), 1e-9)
        if cache is not None:
            if len(cache) > 5000:
                cache.clear()
            cache[texto] = v
        return v
