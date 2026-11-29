"""Hornea la iluminación del humano en una textura 4K y exporta el GLB para la web.

Parte de humano.blend (lo crea preparar_humano.py). Con Cycles hornea la luz difusa
(directa + indirecta + color) y el brillo de los circuitos en UNA textura de 4096 px
que comparten todos los órganos (usan el mismo mapa UV del modelo original).
En la web esa textura se muestra sin iluminación en tiempo real (MeshBasicMaterial):
lo que se ve es exactamente lo que calculó Cycles, nítido y sin coste de luces.

Uso:
  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" -b modelo\\humano\\humano.blend --python modelo\\humano\\hornear_humano.py
"""
import sys
from pathlib import Path

import bpy
import numpy as np

DIR = Path(__file__).resolve().parent
RAIZ = DIR.parent.parent
SALIDA_GLB = RAIZ / "frontend" / "public" / "modelos" / "humano.glb"
TEXTURA = DIR / "horneado.png"          # copia para revisar (no se sube a git)
RENDER = DIR / "vista_horneado.png"     # cómo se verá en la web
LADO = 4096
MUESTRAS = int(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else 256

escena = bpy.context.scene
mallas = [o for o in escena.objects if o.type == "MESH"]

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
    gpus = [d for d in prefs.devices if d.type == tipo]
    if gpus:
        for d in prefs.devices:
            d.use = d.type == tipo
        escena.cycles.device = "GPU"
        dispositivo = tipo
        break
escena.cycles.samples = MUESTRAS
escena.cycles.use_denoising = False
print(f"HORNEO con {dispositivo}, {MUESTRAS} muestras, {LADO}px")

# ------------------------------------------------------------------ 2. textura destino
img = bpy.data.images.new("horneado", LADO, LADO, alpha=False)
img.colorspace_settings.name = "sRGB"
for o in mallas:
    for m in o.data.materials:
        nt = m.node_tree
        nodo = nt.nodes.get("destino_horneado") or nt.nodes.new("ShaderNodeTexImage")
        nodo.name = "destino_horneado"
        nodo.image = img
        nt.nodes.active = nodo

bpy.ops.object.select_all(action="DESELECT")
for o in mallas:
    o.select_set(True)
bpy.context.view_layer.objects.active = mallas[0]

# Luz difusa (directa + indirecta) × color + emisión de los circuitos.
# Los reflejos (glossy) dependen del punto de vista: no se hornean.
escena.render.bake.use_pass_direct = True
escena.render.bake.use_pass_indirect = True
escena.render.bake.use_pass_diffuse = True
escena.render.bake.use_pass_emit = True
escena.render.bake.use_pass_glossy = False
escena.render.bake.use_pass_transmission = False
escena.render.bake.margin = 16
bpy.ops.object.bake(type="COMBINED", use_clear=True, margin=16)

# ------------------------------------------------------------------ 3. exposición
# Ajusta el brillo para que la zona frontal bien iluminada quede como el color original.
albedo = bpy.data.images["albedo"]
a = np.empty(albedo.size[0] * albedo.size[1] * 4, np.float32)
albedo.pixels.foreach_get(a)
a = a.reshape(albedo.size[1], albedo.size[0], 4)[:, :, :3]
if a.shape[0] != LADO:
    paso = a.shape[0] // LADO
    a = a[::paso, ::paso]
h = np.empty(LADO * LADO * 4, np.float32)
img.pixels.foreach_get(h)
h = h.reshape(LADO, LADO, 4)
validos = (a.mean(2) > 0.08) & (h[:, :, :3].mean(2) > 0.002)
luz = (h[:, :, :3].mean(2) / np.maximum(a.mean(2), 1e-3))[validos]
factor = 1.08 / max(np.percentile(luz, 92), 1e-3)
h[:, :, :3] = np.clip(h[:, :, :3] * factor, 0, 1)
h[:, :, 3] = 1
img.pixels.foreach_set(h.ravel())
img.update()
print(f"EXPOSICION x{factor:.2f} ({validos.mean() * 100:.0f}% de la textura con datos)")
img.filepath_raw = str(TEXTURA)
img.file_format = "PNG"
img.save()
img.pack()

# ------------------------------------------------------------------ 4. material final (sin luces)
final = bpy.data.materials.new("Horneado")
final.use_nodes = True
nt = final.node_tree
bsdf = nt.nodes["Principled BSDF"]
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 1.0
for o in mallas:
    o.data.materials.clear()
    o.data.materials.append(final)
for lz in [o for o in escena.objects if o.type == "LIGHT"]:
    lz.hide_render = True

# ------------------------------------------------------------------ 5. exportar
SALIDA_GLB.parent.mkdir(parents=True, exist_ok=True)
opciones = dict(filepath=str(SALIDA_GLB), export_format="GLB", export_cameras=False, export_lights=False,
                export_apply=True, export_yup=True, use_selection=False,
                export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6)
try:
    bpy.ops.export_scene.gltf(**opciones, export_image_format="WEBP", export_image_quality=92)
except TypeError:
    bpy.ops.export_scene.gltf(**opciones, export_image_format="JPEG", export_jpeg_quality=94)
print("GLB", SALIDA_GLB, round(SALIDA_GLB.stat().st_size / 1e6, 1), "MB")

# ------------------------------------------------------------------ 6. vista previa: tal cual la web
for o in mallas:
    o.hide_render = False
nt.links.clear()
emi = nt.nodes.new("ShaderNodeEmission")
nt.links.new(tex.outputs["Color"], emi.inputs["Color"])
nt.links.new(emi.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
escena.render.engine = "BLENDER_EEVEE"
escena.view_settings.view_transform = "Standard"
escena.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
cam = escena.camera
cam.data.type = "PERSP"
cam.location = (0, -4.6, 0.05)
escena.render.resolution_x, escena.render.resolution_y = 900, 1300
escena.render.filepath = str(RENDER)
bpy.ops.render.render(write_still=True)
print("RENDER", RENDER)
# primer plano del torso para juzgar la nitidez
cam.data.type = "ORTHO"
cam.data.ortho_scale = 0.62
cam.location = (0, -4.6, 0.42)
escena.render.resolution_x = escena.render.resolution_y = 1200
escena.render.filepath = str(DIR / "vista_horneado_torso.png")
bpy.ops.render.render(write_still=True)
