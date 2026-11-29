"""Hornea la iluminación del humano y exporta el GLB para la web.

Parte de humano.blend (lo crea preparar_humano.py).

Por qué en los VÉRTICES y no en una textura: el mapa UV del modelo original tiene caras
apiladas sobre los mismos texeles (hasta 13 por celda). Al hornear a textura, las caras
interiores (a oscuras) sobrescriben a las visibles y aparecen motas negras (medido: 2-5 %
de las caras frontales). Horneando la luz en cada vértice no hay colisiones; además la
textura original de 4096 px se conserva intacta, así que el detalle es el máximo posible.

En la web: color final = textura original × luz horneada (MeshBasicMaterial + vertexColors),
sin luces en tiempo real.

Uso:
  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" -b modelo\\humano\\humano.blend --python modelo\\humano\\hornear_humano.py -- 256
"""
import sys
from pathlib import Path

import bpy
import numpy as np

DIR = Path(__file__).resolve().parent
RAIZ = DIR.parent.parent
SALIDA_GLB = RAIZ / "frontend" / "src" / "assets" / "humano.glb"
RENDER = DIR / "vista_horneado.png"
MUESTRAS = int(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else 256
LUZ_MINIMA = 0.5      # ningún vértice visible queda más oscuro que esto (evita manchas)
SUAVIZADO = 2         # pasadas de suavizado de la luz entre vértices vecinos

escena = bpy.context.scene
mallas = [o for o in escena.objects if o.type == "MESH"]
albedo = bpy.data.images["albedo"]

# ------------------------------------------------------------------ 1. Cycles (GPU si hay)
escena.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
dispositivo = "CPU"
for tipo in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
    try:
        prefs.compute_device_type = tipo
    except TypeError:
        continue
    prefs.get_devices()
    if any(d.type == tipo for d in prefs.devices):
        for d in prefs.devices:
            d.use = d.type == tipo
        escena.cycles.device = "GPU"
        dispositivo = tipo
        break
escena.cycles.samples = MUESTRAS
print(f"HORNEO en vértices con {dispositivo}, {MUESTRAS} muestras")

# ------------------------------------------------------------------ 2. hornear solo la LUZ (sin color)
for o in mallas:
    me = o.data
    for viejo in [a for a in me.color_attributes]:
        me.color_attributes.remove(viejo)
    attr = me.color_attributes.new("luz", "FLOAT_COLOR", "POINT")
    me.color_attributes.active_color = attr
bpy.ops.object.select_all(action="DESELECT")
for o in mallas:
    o.select_set(True)
bpy.context.view_layer.objects.active = mallas[0]
escena.render.bake.target = "VERTEX_COLORS"
escena.render.bake.use_pass_direct = True
escena.render.bake.use_pass_indirect = True
escena.render.bake.use_pass_color = False
bpy.ops.object.bake(type="DIFFUSE")

# ------------------------------------------------------------------ 3. limpiar, suavizar y exponer
todas = []
for o in mallas:
    me = o.data
    n = len(me.vertices)
    c = np.empty(n * 4, np.float32)
    me.color_attributes["luz"].data.foreach_get("color", c)
    luz = c.reshape(n, 4)[:, :3].mean(1)
    # suavizado entre vecinos: quita vértices sueltos a oscuras sin borrar el modelado de la luz
    ar = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get("vertices", ar)
    ar = ar.reshape(-1, 2)
    grado = np.bincount(ar.ravel(), minlength=n).astype(np.float32)
    for _ in range(SUAVIZADO):
        suma = np.zeros(n, np.float32)
        np.add.at(suma, ar[:, 0], luz[ar[:, 1]])
        np.add.at(suma, ar[:, 1], luz[ar[:, 0]])
        vecinos = np.where(grado > 0, suma / np.maximum(grado, 1), luz)
        # un vértice mucho más oscuro que sus vecinos es un artefacto: se iguala a ellos
        luz = np.where(luz < vecinos * 0.6, vecinos, 0.5 * luz + 0.5 * vecinos)
    todas.append((o, luz))
ref = np.percentile(np.concatenate([l for _, l in todas]), 90)
for o, luz in todas:
    me = o.data
    l = np.clip(luz / ref, LUZ_MINIMA, 1.0)   # la zona bien iluminada = color original de la textura
    c = np.ones((len(l), 4), np.float32)
    c[:, 0] = c[:, 1] = c[:, 2] = l
    me.color_attributes["luz"].data.foreach_set("color", c.ravel())
    me.update()
print(f"LUZ normalizada (p90 = {ref:.3f})")

# ------------------------------------------------------------------ 4. material final: textura × luz
final = bpy.data.materials.new("Horneado")
final.use_nodes = True
nt = final.node_tree
bsdf = nt.nodes["Principled BSDF"]
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = albedo
tex.interpolation = "Cubic"
attr = nt.nodes.new("ShaderNodeVertexColor")
attr.layer_name = "luz"
mezcla = nt.nodes.new("ShaderNodeMix")
mezcla.data_type = "RGBA"
mezcla.blend_type = "MULTIPLY"
mezcla.inputs["Factor"].default_value = 1.0
nt.links.new(tex.outputs["Color"], mezcla.inputs["A"])
nt.links.new(attr.outputs["Color"], mezcla.inputs["B"])
nt.links.new(mezcla.outputs["Result"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 1.0
for o in mallas:
    o.data.materials.clear()
    o.data.materials.append(final)

# ------------------------------------------------------------------ 5. exportar
SALIDA_GLB.parent.mkdir(parents=True, exist_ok=True)
base = dict(filepath=str(SALIDA_GLB), export_format="GLB", export_cameras=False, export_lights=False,
            export_apply=True, export_yup=True,
            export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
            export_draco_color_quantization=12)
intentos = [
    dict(export_vertex_color="ACTIVE", export_image_format="WEBP", export_image_quality=96),
    dict(export_colors=True, export_image_format="WEBP", export_image_quality=96),
    dict(export_colors=True, export_image_format="JPEG", export_jpeg_quality=96),
]
for extra in intentos:
    try:
        bpy.ops.export_scene.gltf(**base, **extra)
        print("EXPORTADO con", extra)
        break
    except TypeError as e:
        print("opción no disponible:", e)
print("GLB", SALIDA_GLB, round(SALIDA_GLB.stat().st_size / 1e6, 1), "MB")

# ------------------------------------------------------------------ 6. vistas previas: tal cual la web
nt.links.remove(bsdf.outputs[0].links[0])
emi = nt.nodes.new("ShaderNodeEmission")
nt.links.new(mezcla.outputs["Result"], emi.inputs["Color"])
nt.links.new(emi.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
for lz in [o for o in escena.objects if o.type == "LIGHT"]:
    lz.hide_render = True
escena.render.engine = "BLENDER_EEVEE"
escena.view_settings.view_transform = "Standard"
escena.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
cam = escena.camera
cam.data.type = "PERSP"
cam.location = (0, -4.6, 0.05)
escena.render.resolution_x, escena.render.resolution_y = 900, 1300
escena.render.filepath = str(RENDER)
bpy.ops.render.render(write_still=True)
cam.data.type = "ORTHO"
cam.data.ortho_scale = 0.62
cam.location = (0, -4.6, 0.42)
escena.render.resolution_x = escena.render.resolution_y = 1400
escena.render.filepath = str(DIR / "vista_horneado_torso.png")
bpy.ops.render.render(write_still=True)
print("RENDER listo")
