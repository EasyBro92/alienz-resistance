# Pega fotogramas sueltos en un vídeo MP4 con el editor de vídeo de Blender (en
# este PC no hay ffmpeg, y Blender lo trae dentro).
#
#   blender -b --factory-startup -P herramientas/navegador/montar-video.py -- <salida.mp4> <fps> <toma> [<toma>…]
#
# Cada toma es una carpeta/prefijo y los fotogramas que se usan, en tramos:
#   vistas/v-platillo-juego-:0-150,300-420
# Los tramos se pegan uno detrás de otro, y las tomas también. El tamaño del
# vídeo lo pone el primer fotograma.
import bpy, os, sys

args = sys.argv[sys.argv.index("--") + 1:]
salida, fps, tomas = os.path.abspath(args[0]), int(args[1]), args[2:]

fotos = []
for t in tomas:
    prefijo, tramos = t.rsplit(":", 1)
    for tramo in tramos.split(","):
        a, b = (int(x) for x in tramo.split("-"))
        fotos += [os.path.abspath(f"{prefijo}{i:04d}.jpg") for i in range(a, b)]
faltan = [f for f in fotos if not os.path.exists(f)]
if faltan:
    sys.exit(f"Faltan {len(faltan)} fotogramas, el primero {faltan[0]}")

esc = bpy.context.scene
se = esc.sequence_editor_create()
tiras = getattr(se, "strips", None)
if tiras is None:
    tiras = se.sequences
img = bpy.data.images.load(fotos[0])
r = esc.render
r.fps, r.fps_base = fps, 1
r.resolution_x, r.resolution_y, r.resolution_percentage = img.size[0], img.size[1], 100
# Los colores, tal cual: sin esto Blender les aplica su revelado y salen lavados.
esc.view_settings.view_transform = "Standard"
t = tiras.new_image("fotos", fotos[0], 1, 1)
for f in fotos[1:]:
    t.elements.append(os.path.basename(f))
esc.frame_start, esc.frame_end = 1, len(fotos)
try:
    r.image_settings.media_type = "VIDEO"
except Exception:
    pass
r.image_settings.file_format = "FFMPEG"
r.ffmpeg.format = "MPEG4"
r.ffmpeg.codec = "H264"
r.ffmpeg.constant_rate_factor = "HIGH"
r.ffmpeg.ffmpeg_preset = "GOOD"
r.ffmpeg.audio_codec = "NONE"
r.filepath = salida
bpy.ops.render.render(animation=True)
print("HECHO", salida, len(fotos), "fotogramas")
