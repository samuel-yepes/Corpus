"""Prepara el modelo humano de ORGANISMO a partir de human_body_anatomy.glb.

- Reduce la malla (1M → ~250k polígonos) para que vaya fluida en la web.
- Separa cada órgano en su propio objeto y COLECCIÓN (Cerebro, Corazón, Pulmones,
  Hígado, Estómago, Riñones, Intestinos) y el cuerpo en dos mitades (cristal y músculo),
  usando la posición de cada cara y el color de la textura.
- Crea materiales al estilo de la referencia: mitad de cristal con circuitos que brillan,
  mitad muscular, órganos con aspecto húmedo.
- Ilumina la escena, guarda humano.blend y hace un render de comprobación.
- Después, hornear_humano.py hornea la luz y exporta humano.glb para la web.

Uso:
  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" -b --factory-startup --python modelo\\humano\\preparar_humano.py
"""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

DIR = Path(__file__).resolve().parent
RAIZ = DIR.parent.parent
ORIGEN = DIR / "human_body_anatomy.glb"
SALIDA_BLEND = DIR / "humano.blend"
SALIDA_GLB = RAIZ / "frontend" / "public" / "modelos" / "humano.glb"
RENDER = DIR / "vista_humano.png"
REDUCCION = 0.25  # proporción de polígonos que se conserva

bpy.ops.wm.read_factory_settings(use_empty=True)
escena = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(ORIGEN))
cuerpo = next(o for o in bpy.data.objects if o.type == "MESH")
cuerpo.name = "Cuerpo"
# aplicar la transformación del padre "world" y desvincular
mw = cuerpo.matrix_world.copy()
cuerpo.parent = None
cuerpo.matrix_world = mw
bpy.context.view_layer.objects.active = cuerpo
cuerpo.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.data.objects):
    if o.type == "EMPTY":
        bpy.data.objects.remove(o)

# ------------------------------------------------------------------ 1. soldar y reducir polígonos
# El GLB es una «sopa» de triángulos sueltos: hay que soldar los vértices antes de reducir,
# y borrar sus normales personalizadas (si no, la reducción deja el sombreado moteado).
bm = bmesh.new()
bm.from_mesh(cuerpo.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bm.to_mesh(cuerpo.data)
bm.free()
bpy.ops.mesh.customdata_custom_splitnormals_clear()
print("VERTICES soldados:", len(cuerpo.data.vertices))
md = cuerpo.modifiers.new("reducir", "DECIMATE")
md.ratio = REDUCCION
bpy.ops.object.modifier_apply(modifier="reducir")
print("POLIGONOS tras reducir:", len(cuerpo.data.polygons))

# ------------------------------------------------------------------ 2. clasificar cada cara
malla = cuerpo.data
n = len(malla.polygons)
centros = np.empty(n * 3, dtype=np.float32)
malla.polygons.foreach_get("center", centros)
centros = centros.reshape(n, 3)
x, y, z = centros[:, 0], centros[:, 1], centros[:, 2]

# Profundidad de cada cara: en cada celda de 1 cm (x, z) la piel frontal es la cara con menor y,
# la piel de la espalda la de mayor y; lo que queda entre las dos es el interior (órganos, vasos).
CELDA = 0.01
_, celda = np.unique(np.stack([np.floor(x / CELDA), np.floor(z / CELDA)], 1).astype(np.int32),
                     axis=0, return_inverse=True)
celda = celda.ravel()
ymin = np.full(celda.max() + 1, 9.0)
ymax = np.full(celda.max() + 1, -9.0)
np.minimum.at(ymin, celda, y)
np.maximum.at(ymax, celda, y)
# En este modelo los órganos forman parte de la superficie frontal (la cavidad está abierta),
# así que un órgano es: cara frontal + dentro de su zona + color intenso (el cristal es pálido).
frontal = ((y - ymin[celda]) < 0.015) & (y < 0.06)

img = bpy.data.images["albedo"]
ancho, alto = img.size
pix = np.empty(ancho * alto * 4, dtype=np.float32)
img.pixels.foreach_get(pix)
pix = pix.reshape(alto, ancho, 4)
uv = np.empty(len(malla.loops) * 2, dtype=np.float32)
malla.uv_layers.active.data.foreach_get("uv", uv)
uv = uv.reshape(-1, 2)
inicio = np.empty(n, dtype=np.int32)
malla.polygons.foreach_get("loop_start", inicio)
uvc = (uv[inicio] + uv[inicio + 1] + uv[inicio + 2]) / 3
px = np.clip((uvc[:, 0] % 1) * (ancho - 1), 0, ancho - 1).astype(np.int32)
py_ = np.clip((uvc[:, 1] % 1) * (alto - 1), 0, alto - 1).astype(np.int32)
col = pix[py_, px, :3]
r, g, b = col[:, 0], col[:, 1], col[:, 2]
saturacion = col.max(axis=1) - col.min(axis=1)
intenso = saturacion > 0.16
azul = (b > r * 1.15) & (b > g) & (saturacion > 0.15)


def elipse(cx, cz, rx, rz):
    return ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2 <= 1.0


etiqueta = np.full(n, "", dtype=object)
reglas = [  # (nombre, máscara); la primera regla que reclama una cara se la queda
    ("Cerebro", (z > 0.885) & (np.abs(x) < 0.085)),
    ("Vasos", frontal & azul),
    ("Corazon", frontal & intenso & elipse(0.03, 0.50, 0.085, 0.11)),
    ("Pulmones", frontal & intenso & (x > -0.235) & (x < -0.04) & (z > 0.38) & (z < 0.67)),
    ("Rinones", frontal & intenso & (elipse(-0.077, 0.205, 0.03, 0.045) | elipse(0.073, 0.205, 0.03, 0.045))),
    ("Higado", frontal & intenso & (x > -0.2) & (x < 0.015) & (z > 0.30) & (z < 0.395)),
    ("Estomago", frontal & intenso & (x > -0.045) & (x < 0.1) & (z > 0.24) & (z < 0.375)),
    ("Intestinos", frontal & intenso & (x > -0.17) & (x < 0.1) & (z > 0.01) & (z < 0.27)
     & ~(z < 1.19 * x - 0.074)),  # sin la franja de músculo abdominal (abajo a la derecha)
]
for nombre, mascara in reglas:
    etiqueta[(etiqueta == "") & mascara] = nombre
resto = etiqueta == ""
etiqueta[resto & (x < -0.004)] = "Cuerpo_cristal"
etiqueta[resto & (x >= -0.004)] = "Cuerpo_musculo"
for nombre in np.unique(etiqueta):
    print(f"  {nombre}: {(etiqueta == nombre).sum()} caras")

# ------------------------------------------------------------------ 3. separar en objetos
# Cada pieza es una copia de la malla a la que se le borran las caras que no le pertenecen.
nombres = [n_ for n_, _ in reglas] + ["Cuerpo_cristal", "Cuerpo_musculo"]
for nombre in nombres:
    sel = etiqueta == nombre
    if not sel.any():
        continue
    bm = bmesh.new()
    bm.from_mesh(malla)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not sel[f.index]], context="FACES")
    datos = bpy.data.meshes.new(nombre)
    bm.to_mesh(datos)
    bm.free()
    obj = bpy.data.objects.new(nombre, datos)
    escena.collection.objects.link(obj)
bpy.data.objects.remove(cuerpo)
bpy.data.meshes.remove(malla)

# ------------------------------------------------------------------ 4. colecciones (una por órgano)
TITULOS = {"Cerebro": "Cerebro", "Corazon": "Corazón", "Pulmones": "Pulmones", "Higado": "Hígado",
           "Estomago": "Estómago", "Rinones": "Riñones", "Intestinos": "Intestinos", "Vasos": "Vasos y tejidos",
           "Cuerpo_cristal": "Cuerpo · cristal", "Cuerpo_musculo": "Cuerpo · músculo"}
padre_org = bpy.data.collections.new("Órganos")
padre_cuerpo = bpy.data.collections.new("Cuerpo")
escena.collection.children.link(padre_org)
escena.collection.children.link(padre_cuerpo)
for obj in [o for o in bpy.data.objects if o.type == "MESH"]:
    c = bpy.data.collections.new(TITULOS.get(obj.name, obj.name))
    (padre_cuerpo if obj.name.startswith("Cuerpo") else padre_org).children.link(c)
    for viejo in list(obj.users_collection):
        viejo.objects.unlink(obj)
    c.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth()
    obj.select_set(False)

# ------------------------------------------------------------------ 5. materiales
base = bpy.data.materials["PrincipledMaterial"]
albedo = bpy.data.images["albedo"]
rugosidad = bpy.data.images.get("metallic_roughness")


def material(nombre, alpha=1.0, transmision=0.0, rough=0.45, clearcoat=0.0, circuitos=False):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = albedo
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Coat Weight"].default_value = clearcoat
    if alpha < 1:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
    if transmision:
        bsdf.inputs["Transmission Weight"].default_value = transmision
    if circuitos:  # los puntos verde-amarillos de la textura brillan como circuitos
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(tex.outputs["Color"], sep.inputs["Color"])
        resta = nt.nodes.new("ShaderNodeMath")
        resta.operation = "SUBTRACT"
        nt.links.new(sep.outputs["Green"], resta.inputs[0])
        nt.links.new(sep.outputs["Blue"], resta.inputs[1])
        rampa = nt.nodes.new("ShaderNodeValToRGB")
        rampa.color_ramp.elements[0].position = 0.12
        rampa.color_ramp.elements[1].position = 0.45
        nt.links.new(resta.outputs[0], rampa.inputs["Fac"])
        nt.links.new(rampa.outputs["Color"], bsdf.inputs["Emission Strength"])
        bsdf.inputs["Emission Color"].default_value = (0.75, 1.0, 0.35, 1)
    return m


MATS = {
    "Cuerpo_cristal": material("Cristal", rough=0.18, clearcoat=1.0, circuitos=True),
    "Cuerpo_musculo": material("Musculo", rough=0.5, clearcoat=0.25),
}
for nombre in ("Cerebro", "Corazon", "Pulmones", "Higado", "Estomago", "Rinones", "Intestinos", "Vasos"):
    MATS[nombre] = material(f"Organo_{nombre}", rough=0.35, clearcoat=0.6)
for obj in [o for o in bpy.data.objects if o.type == "MESH"]:
    obj.data.materials.clear()
    obj.data.materials.append(MATS[obj.name])
bpy.data.materials.remove(base)

# la textura se mantiene a 4096 px (nitidez); la de rugosidad no se usa
if rugosidad:
    bpy.data.images.remove(rugosidad)

# ------------------------------------------------------------------ 6. luces y cámara
def luz(tipo, nombre, loc, energia, color=(1, 1, 1), tam=1.0, rot=(0, 0, 0)):
    bpy.ops.object.light_add(type=tipo, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = nombre
    o.data.energy = energia
    o.data.color = color
    if tipo == "AREA":
        o.data.size = tam
    return o


iluminacion = bpy.data.collections.new("Iluminación")
escena.collection.children.link(iluminacion)
for l in (luz("AREA", "Luz_principal", (1.6, -2.4, 1.6), 70, (1, 0.97, 0.92), 2.5, (math.radians(55), 0, math.radians(30))),
          luz("AREA", "Luz_relleno", (-2.2, -1.8, 0.6), 30, (0.85, 0.92, 1), 3, (math.radians(70), 0, math.radians(-50))),
          luz("AREA", "Luz_contorno", (0, 2.4, 1.4), 60, (0.75, 0.88, 1), 2, (math.radians(-60), 0, 0))):
    for c in list(l.users_collection):
        c.objects.unlink(l)
    iluminacion.objects.link(l)
mundo = bpy.data.worlds.new("Estudio")
escena.world = mundo
mundo.use_nodes = True
mundo.node_tree.nodes["Background"].inputs["Color"].default_value = (0.86, 0.85, 0.83, 1)
mundo.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
bpy.ops.object.camera_add(location=(0, -4.6, 0.05), rotation=(math.radians(90), 0, 0))
camara = bpy.context.object
camara.name = "Camara"
camara.data.lens = 60
escena.camera = camara

bpy.ops.wm.save_as_mainfile(filepath=str(SALIDA_BLEND))

# (el GLB para la web lo exporta hornear_humano.py, con la luz horneada)

# ------------------------------------------------------------------ 7. render de comprobación
escena.render.engine = "BLENDER_EEVEE"
escena.render.resolution_x, escena.render.resolution_y = 900, 1300
escena.view_settings.view_transform = "Standard"
escena.render.filepath = str(RENDER)
bpy.ops.render.render(write_still=True)
print("RENDER", RENDER)

# render de control: solo los órganos separados, en primer plano del torso
for o in bpy.data.objects:
    if o.name.startswith("Cuerpo"):
        o.hide_render = True
camara.data.type = "ORTHO"
camara.data.ortho_scale = 1.15
camara.location = (0, -4.6, 0.42)
escena.render.resolution_x, escena.render.resolution_y = 800, 1100
escena.render.filepath = str(DIR / "vista_organos.png")
bpy.ops.render.render(write_still=True)
print("RENDER", escena.render.filepath)
