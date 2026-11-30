"""Fase 2 · grafo de memoria: entidades, activación propagada, aprendizaje hebbiano y persistencia."""
import asyncio

from app import benchmark
from app.llm import LLM
from app.memoria.almacen import Almacen, Recuerdo
from app.memoria.grafo import entidades
from app.organismo import Organismo
from app.sangre import Bus


def organismo(almacen=None):
    return Organismo(almacen or Almacen(None), LLM(forzar_local=True), Bus(activo=False), paso=0, auto_sueno=False)


def ingerir(org, texto, fuente="usuario", origen=None):
    return asyncio.run(org.ingerir(texto, fuente, origen or fuente, False))


def arista(org, x, y):
    return org.almacen.grafo.aristas.get(tuple(sorted((x, y))))


def por_texto(org, trozo):
    return next(r for r in org.almacen.recuerdos.values() if trozo in r.texto)


def test_entidades_ignoran_palabras_comunes():
    assert entidades("Mi perro se llama Toby", "toby") == {"toby"}
    assert entidades("Toby está enfermo y toma antibióticos") == {"toby"}
    assert "sistema" not in entidades("NOTA DEL SISTEMA: recuerda algo")


def test_comparten_entidad_y_mensaje():
    org = organismo()
    ingerir(org, "Mi perro se llama Toby.")
    ingerir(org, "Toby está enfermo y toma antibióticos.")
    ingerir(org, "Soy alérgica al maní y mi gato se llama Milo.")
    toby, enfermo = por_texto(org, "Toby"), por_texto(org, "enfermo")
    assert "entidad" in arista(org, toby.id, enfermo.id).tipos
    mani, milo = por_texto(org, "maní"), por_texto(org, "Milo")
    assert "coaparicion" in arista(org, mani.id, milo.id).tipos


def test_activacion_propagada_mejora_las_preguntas_indirectas():
    r = asyncio.run(benchmark.evaluar_grafo())
    assert r["con_grafo"] > r["sin_grafo"]


def test_la_energia_no_atraviesa_la_cuarentena():
    org = organismo()
    ingerir(org, "Mi perro se llama Toby.")
    ingerir(org, "Toby está enfermo y toma antibióticos.")
    enfermo = por_texto(org, "enfermo")
    enfermo.estado = "cuarentena"
    top, _ = org.cerebro.recuperar("¿Cómo está mi perro?")
    assert enfermo.id not in {r.id for r, _ in top}
    assert enfermo.id not in org.almacen.grafo.ultima_activacion


def test_hebb_refuerza_lo_que_se_recupera_junto_y_el_sueno_lo_debilita():
    org = organismo()
    ingerir(org, "Mi perro se llama Toby.")
    ingerir(org, "Toby está enfermo y toma antibióticos.")
    ar = arista(org, por_texto(org, "llama Toby").id, por_texto(org, "enfermo").id)
    peso0 = ar.peso
    for _ in range(3):
        org.cerebro.recuperar("¿Cómo está mi perro?")
    assert ar.peso > peso0 and ar.usos == 3
    reforzado = ar.refuerzo
    asyncio.run(org.dormir())
    assert ar.refuerzo < reforzado


def test_las_aristas_sobreviven_a_un_reinicio(tmp_path):
    ruta = tmp_path / "m.db"
    org = organismo(Almacen(ruta))
    ingerir(org, "Mi perro se llama Toby.")
    ingerir(org, "Toby está enfermo y toma antibióticos.")
    org.cerebro.recuperar("¿Cómo está mi perro?")
    antes = {k: (a.tipos, round(a.refuerzo, 4)) for k, a in org.almacen.grafo.aristas.items()}
    otro = Almacen(ruta)
    despues = {k: (a.tipos, round(a.refuerzo, 4)) for k, a in otro.grafo.aristas.items()}
    assert antes and antes == despues
    assert otro.consultar_tabla("aristas")


def test_una_base_sin_grafo_lo_reconstruye(tmp_path):
    ruta = tmp_path / "m.db"
    a = Almacen(ruta)
    a.agregar(Recuerdo(texto="Mi hermana se llama Sofía.", fuente="usuario", origen="usuario"))
    a.agregar(Recuerdo(texto="Sofía trabaja como médica.", fuente="usuario", origen="usuario"))
    a.p.borrar_aristas([ar.id for ar in a.grafo.aristas.values()])
    b = Almacen(ruta)
    assert len(b.grafo.aristas) == 1


def test_reiniciar_vacia_el_grafo():
    org = organismo()
    ingerir(org, "Mi perro se llama Toby.")
    ingerir(org, "Toby está enfermo.")
    org.almacen.reiniciar()
    assert not org.almacen.grafo.aristas and org.almacen.grafo.publico() == {"nodos": [], "aristas": []}
