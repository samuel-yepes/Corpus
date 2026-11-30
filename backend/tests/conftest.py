"""Configuración común: todo corre en RAM, sin LLM y sin pausas de animación."""
import os
import sys
from pathlib import Path

os.environ["DATABASE_URL"] = "memoria://"
os.environ["MODO_LLM"] = "local"
os.environ["PASO_SEG"] = "0"
os.environ["EMBEDDINGS"] = "lexico"  # las pruebas nunca llaman a APIs de pago o con cuota
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from app.llm import LLM  # noqa: E402
from app.memoria.almacen import Almacen  # noqa: E402
from app.organismo import Organismo  # noqa: E402
from app.sangre import Bus  # noqa: E402


@pytest.fixture
def org() -> Organismo:
    return Organismo(Almacen(None), LLM(forzar_local=True), Bus(activo=False), paso=0, auto_sueno=False)
