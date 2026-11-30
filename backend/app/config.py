"""Configuración central del organismo.

Lee variables desde `backend/.env` (si existe) y del entorno.
"""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)


def _cargar_env() -> None:
    env = BASE_DIR / ".env"
    if not env.exists():
        return
    for linea in env.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


_cargar_env()

# --- LLM -------------------------------------------------------------------
# auto: Groq si hay GROQ_API_KEY, si no Claude si hay ANTHROPIC_API_KEY, si no local.
PROVEEDOR_LLM = os.getenv("PROVEEDOR_LLM", "auto").lower()  # auto | groq | claude | local
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
# Los Llama 3.x de Groq se retiraron (16/08/2026); sus reemplazos recomendados son los GPT-OSS.
GROQ_MODELO_ORGANOS = os.getenv("GROQ_MODELO_ORGANOS", "openai/gpt-oss-20b")
GROQ_MODELO_AGENTE = os.getenv("GROQ_MODELO_AGENTE", "openai/gpt-oss-120b")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
# Modelo rápido y barato para el "razonamiento" de cada órgano.
MODELO_ORGANOS = os.getenv("MODELO_ORGANOS", "claude-haiku-5-5")
# Modelo principal con el que el agente responde al usuario.
MODELO_AGENTE = os.getenv("MODELO_AGENTE", "claude-opus-5-5")
# "auto" usa Claude si hay clave; "local" fuerza el modo sin LLM.
MODO_LLM = os.getenv("MODO_LLM", "auto").lower()
# Uso responsable del plan gratuito: ritmo, reintentos, tiempo máximo y caché de juicios.
LLM_RPM = int(os.getenv("LLM_RPM", "25"))                    # peticiones por minuto (0 = sin límite)
LLM_ESPERA_MAX = float(os.getenv("LLM_ESPERA_MAX", "6"))     # si hay que esperar más, se usan reglas locales
LLM_REINTENTOS = int(os.getenv("LLM_REINTENTOS", "3"))       # intentos ante 429 / 5xx / cortes de red
LLM_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "25"))          # segundos por petición
LLM_CACHE = int(os.getenv("LLM_CACHE", "512"))               # juicios repetidos en memoria (0 = sin caché)

# --- Hígado: clasificador de inyecciones entrenado con ejemplos (fase 2, sin modelos locales)
HIGADO_CLASIFICADOR = os.getenv("HIGADO_CLASIFICADOR", "1").lower() not in ("0", "no", "false")

# --- Ritmo de la animación -------------------------------------------------
# Segundos que el backend espera entre órgano y órgano (para que el 3D se vea).
PASO_SEG = float(os.getenv("PASO_SEG", "1.6"))
# Velocidades que se pueden elegir desde la web (segundos por órgano)
VELOCIDADES = {"lenta": 2.4, "normal": 1.6, "rapida": 0.8}

# --- Homeostasis -----------------------------------------------------------
CAPACIDAD_TOKENS = int(os.getenv("CAPACIDAD_TOKENS", "420"))   # "presión" 100%
CAPACIDAD_HIPOCAMPO = int(os.getenv("CAPACIDAD_HIPOCAMPO", "14"))  # "fatiga" 100%
# --- Embeddings --------------------------------------------------------------
# auto (Gemini si hay GEMINI_API_KEY, si no léxico) | gemini (API en la nube) | lexico (sin red) | onnx (local)
EMBEDDINGS = os.getenv("EMBEDDINGS", "auto").lower()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODELO_EMBEDDINGS = os.getenv("GEMINI_MODELO_EMBEDDINGS", "gemini-embedding-001")
GEMINI_DIM = int(os.getenv("GEMINI_DIM", "768"))
EMB_RPM = int(os.getenv("EMB_RPM", "80"))                    # peticiones por minuto a la API de embeddings
EMB_ESPERA_MAX = float(os.getenv("EMB_ESPERA_MAX", "10"))
MODELO_EMBEDDINGS_DIR = Path(os.getenv("MODELO_EMBEDDINGS_DIR", str(BASE_DIR / "modelos" / "multilingual-e5-small")))

# Base de datos: vacío = SQLite en DB_PATH; "sqlite:///ruta.db"; "memoria://" (solo RAM);
# "postgresql://…" (Supabase + pgvector, fase 1).
DATABASE_URL = os.getenv("DATABASE_URL", "")
# Orígenes permitidos por CORS (separados por comas). "*" en desarrollo.
CORS_ORIGENES = [o.strip() for o in os.getenv("CORS_ORIGENES", "*").split(",") if o.strip()]
DB_PATH = Path(os.getenv("DB_PATH", str(DATA_DIR / "memoria.db")))
