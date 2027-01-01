# El animal típico de cada país (01/01/2027).
#
# Isidro: «la gracia de la rata es solo para París… en algunos mapas puntuales cambia la rata
# por un animal típico de ese país». Siete, cada uno en su sitio: el gato de Roma, la cabra de
# Creta, el dromedario de Gizeh, la vaca de Agra, el panda de Chongqing, la capibara de Manaos
# y el alce de Anchorage.
#
#   blender -b -P herramientas/blender/animales.py -- gato [--vista] [--rapido]
#
# Deja `public/models/animal-<nombre>.glb`: una malla con esqueleto, una llamada, y tres
# animaciones que usa `src/systems/fauna.js`: `anda` (al paso, cada pata a su tiempo),
# `quieto` (respira, rumia, mueve la cola) y `gracia` (lo suyo: el gato se sienta y se lava, el
# panda se sienta a comer bambú, el alce baja los cuernos…). Lleva apuntado en `paso` a cuántos
# metros por segundo pisa el ciclo, para que el juego no lo haga patinar.
#
# Todos salen de la misma receta y cada uno es su TABLA: un tubo del hocico a la grupa, cuatro
# patas de cuatro huesos y sus cosas (cuernos, giba, manta). Mira a -Y aquí, o sea a +Z en el
# juego; `s` son metros desde el hocico hacia la cola. Como en `rata.py`, los huesos no se
# animan con mandos: cada fotograma se calcula dónde va cada articulación.
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector as V, Matrix as M, noise
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUE = ARGS[0]
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
random.seed(7); noise.seed_set(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene; esc.render.fps = 30

# ==================================================================================
# LAS TABLAS
# ==================================================================================
# tubo: (s, alto, medio ancho, medio alto). del_/tras: hombro-codo-muñeca-menudillo-punta y
# cadera-rodilla-corvejón-menudillo-punta, (s, x, alto, grueso). espina: por dónde va el
# espinazo, de la grupa al hocico. masas: (s, x, z, radios); con x, a los dos lados.
# cola: (s, z, largo, cuánto cae, tramos, grueso raíz, grueso punta).
# ciclo: (cuadros, medio paso, alto del pie, desfase de mano y pata del mismo lado).
T = {
 'gato': dict(
  tubo=[(0, .262, .013, .012), (.008, .264, .024, .021), (.022, .272, .037, .033), (.045, .284, .049, .046), (.073, .287, .051, .049), (.100, .277, .043, .045),
        (.130, .256, .038, .047), (.165, .234, .044, .058), (.21, .221, .052, .066), (.28, .217, .055, .067), (.35, .222, .052, .060), (.41, .226, .048, .056), (.455, .215, .036, .044), (.480, .205, .018, .022)],
  del_=[(.185, .036, .235, .030), (.215, .040, .150, .020), (.195, .036, .065, .0130), (.190, .036, .020, .0125), (.166, .036, .012, .0130)],
  tras=[(.415, .033, .225, .043), (.375, .043, .140, .031), (.455, .038, .080, .0135), (.435, .038, .020, .0120), (.408, .038, .012, .0130)],
  espina=[(.465, .225), (.34, .235), (.21, .232), (.150, .248), (.122, .262), (.098, .275), (0, .264)],
  masas=[(.013, .013, .259, (.014, .014, .011)), (.045, .032, .268, (.017, .020, .018))], cola=(.472, .222, .30, -1.15, 7, .0125, .0085),
  vox=.0035, tris=6000, ciclo=(22, .082, .034, .25)),
 'cabra': dict(
  tubo=[(0, .800, .022, .024), (.03, .812, .035, .037), (.09, .845, .042, .050), (.15, .885, .053, .062), (.20, .900, .050, .065), (.245, .860, .048, .065), (.29, .790, .055, .080),
        (.34, .710, .075, .110), (.40, .630, .105, .155), (.50, .585, .135, .175), (.65, .575, .155, .180), (.80, .585, .150, .165), (.93, .600, .120, .140), (1.02, .595, .080, .100), (1.06, .585, .035, .050)],
  del_=[(.43, .070, .600, .075), (.48, .080, .430, .050), (.455, .075, .250, .029), (.455, .075, .075, .021), (.425, .075, .027, .026)],
  tras=[(.92, .065, .600, .100), (.84, .090, .450, .072), (.98, .080, .290, .030), (.955, .080, .075, .021), (.925, .080, .027, .026)],
  espina=[(1.03, .62), (.78, .64), (.48, .64), (.34, .71), (.26, .83), (.205, .895), (0, .80)],
  masas=[(.90, .060, .56, (.085, .12, .15)), (.45, .070, .56, (.060, .09, .13))], cola=(1.05, .640, .13, -.9, 3, .020, .010),
  vox=.0095, tris=3600, ciclo=(30, .17, .075, .25)),
 'dromedario': dict(
  tubo=[(0, 1.93, .035, .040), (.05, 1.94, .065, .075), (.15, 1.975, .075, .090), (.27, 2.03, .090, .110), (.38, 2.05, .095, .120), (.47, 2.00, .085, .115), (.55, 1.86, .085, .120), (.62, 1.68, .095, .130),
        (.70, 1.51, .110, .150), (.82, 1.38, .135, .190), (.98, 1.345, .185, .270), (1.20, 1.36, .270, .370), (1.50, 1.385, .330, .390), (1.80, 1.40, .330, .350), (2.05, 1.41, .270, .290), (2.25, 1.40, .200, .230), (2.40, 1.36, .110, .150), (2.46, 1.32, .050, .070)],
  del_=[(1.12, .16, 1.35, .150), (1.22, .18, 1.02, .092), (1.16, .165, .56, .064), (1.16, .165, .13, .044), (1.07, .165, .045, .072)],
  tras=[(2.15, .14, 1.40, .170), (1.98, .18, 1.05, .125), (2.22, .165, .66, .060), (2.17, .165, .13, .044), (2.08, .165, .045, .072)],
  espina=[(2.38, 1.45), (1.80, 1.50), (1.15, 1.48), (.80, 1.40), (.62, 1.70), (.44, 2.03), (0, 1.93)],
  masas=[(1.62, 0, 1.84, (.21, .44, .30)), (1.58, 0, 2.02, (.11, .22, .17)), (2.10, .12, 1.30, (.15, .22, .26)), (1.13, .12, 1.28, (.13, .18, .27))], cola=(2.43, 1.42, .62, 1.25, 4, .038, .018),
  vox=.026, tris=4600, ciclo=(38, .42, .14, .12)),
 'vaca': dict(
  tubo=[(0, 1.06, .075, .070), (.04, 1.07, .095, .090), (.13, 1.12, .090, .100), (.25, 1.19, .100, .125), (.36, 1.24, .118, .135), (.44, 1.235, .110, .140), (.53, 1.19, .115, .170), (.65, 1.12, .140, .225),
        (.80, 1.05, .190, .290), (1.0, 1.00, .260, .340), (1.25, .98, .310, .360), (1.50, .99, .310, .350), (1.75, 1.03, .270, .310), (1.95, 1.06, .210, .250), (2.08, 1.07, .130, .170), (2.14, 1.06, .060, .080)],
  del_=[(.88, .15, 1.05, .150), (.95, .17, .74, .092), (.92, .155, .42, .058), (.92, .155, .13, .043), (.87, .155, .047, .056)],
  tras=[(1.90, .13, 1.08, .190), (1.74, .18, .76, .120), (1.98, .16, .50, .058), (1.94, .16, .13, .043), (1.88, .16, .047, .056)],
  espina=[(2.08, 1.15), (1.55, 1.17), (.95, 1.17), (.68, 1.17), (.53, 1.22), (.40, 1.26), (0, 1.05)],
  masas=[(.82, 0, 1.36, (.10, .20, .15)), (.64, 0, .84, (.035, .22, .17)), (.95, 0, .66, (.045, .18, .11)), (1.86, .11, 1.00, (.15, .22, .27)), (.92, .10, .98, (.13, .16, .26)), (1.72, 0, .66, (.12, .14, .10))], cola=(2.11, 1.18, .82, 1.45, 5, .030, .014),
  vox=.021, tris=4600, ciclo=(38, .30, .10, .25)),
 'panda': dict(
  tubo=[(0, .55, .040, .035), (.03, .56, .078, .068), (.10, .59, .115, .108), (.19, .64, .172, .170), (.29, .66, .195, .190), (.38, .645, .180, .182), (.46, .61, .178, .190), (.58, .56, .220, .240),
        (.75, .53, .270, .270), (.95, .53, .295, .290), (1.15, .53, .285, .280), (1.30, .51, .240, .240), (1.42, .47, .150, .160), (1.47, .45, .060, .080)],
  del_=[(.62, .16, .55, .150), (.68, .185, .33, .108), (.63, .175, .135, .084), (.60, .172, .070, .078), (.50, .162, .052, .066)],
  tras=[(1.25, .15, .48, .170), (1.13, .20, .31, .125), (1.27, .185, .125, .088), (1.23, .182, .070, .080), (1.11, .172, .052, .068)],
  espina=[(1.36, .56), (1.05, .58), (.72, .58), (.54, .60), (.46, .63), (.36, .66), (0, .55)],
  masas=[(.17, .085, .585, (.085, .095, .085))], cola=(1.455, .52, .11, 1.0, 2, .050, .035),
  vox=.0155, tris=4200, ciclo=(34, .15, .060, .25)),
 'capibara': dict(
  tubo=[(0, .430, .050, .052), (.022, .435, .072, .076), (.10, .455, .076, .086), (.20, .475, .083, .095), (.28, .470, .088, .100), (.36, .430, .100, .125), (.48, .385, .140, .170),
        (.65, .365, .170, .190), (.85, .365, .178, .195), (1.00, .370, .165, .185), (1.10, .350, .120, .145), (1.16, .320, .050, .070)],
  del_=[(.46, .085, .36, .085), (.51, .100, .22, .055), (.475, .095, .095, .034), (.46, .095, .036, .028), (.41, .095, .022, .028)],
  tras=[(.98, .085, .34, .120), (.88, .115, .22, .075), (.99, .105, .105, .037), (.95, .105, .036, .030), (.89, .105, .022, .030)],
  espina=[(1.08, .43), (.82, .44), (.54, .43), (.38, .455), (.32, .47), (.26, .48), (0, .43)],
  masas=[(.95, .07, .32, (.11, .13, .13))], cola=(1.15, .36, .03, 1.0, 1, .022, .014),
  vox=.0105, tris=3200, ciclo=(28, .085, .040, .25)),
 'alce': dict(
  tubo=[(0, 1.50, .062, .068), (.05, 1.515, .088, .108), (.16, 1.575, .086, .118), (.30, 1.66, .084, .112), (.46, 1.76, .100, .135), (.58, 1.80, .105, .145), (.68, 1.78, .110, .160), (.80, 1.72, .140, .220),
        (.95, 1.62, .190, .310), (1.15, 1.50, .260, .400), (1.40, 1.42, .300, .380), (1.70, 1.40, .310, .350), (1.95, 1.41, .280, .310), (2.15, 1.40, .220, .260), (2.30, 1.37, .130, .170), (2.37, 1.34, .050, .070)],
  del_=[(1.10, .17, 1.42, .170), (1.19, .18, 1.05, .098), (1.14, .165, .60, .061), (1.14, .165, .15, .041), (1.07, .165, .050, .055)],
  tras=[(2.08, .15, 1.42, .200), (1.90, .19, 1.06, .128), (2.16, .17, .72, .056), (2.11, .17, .15, .041), (2.04, .17, .050, .055)],
  espina=[(2.30, 1.48), (1.75, 1.54), (1.15, 1.62), (.84, 1.72), (.70, 1.80), (.57, 1.84), (0, 1.48)],
  masas=[(1.15, 0, 1.80, (.13, .30, .17)), (2.04, .12, 1.36, (.16, .23, .28)), (1.12, .11, 1.36, (.14, .18, .30)), (.50, 0, 1.52, (.030, .07, .15))], cola=(2.36, 1.46, .12, 1.2, 2, .035, .020),
  vox=.024, tris=4600, ciclo=(36, .40, .17, .25)),
}[QUE]
TUBO, DEL, TRAS, ESPINA = T['tubo'], T['del_'], T['tras'], T['espina']
LARGO = TUBO[-1][0]; D = LARGO * 0.52
ALTO = max(z + rz for _, z, _, rz in TUBO)
p = lambda s, x, z: V((x, s - D, z))
suaviza = lambda x: max(0.0, min(1.0, x)) ** 2 * (3 - 2 * max(0.0, min(1.0, x)))
mezcla = lambda a, b, k: tuple(x + (y - x) * max(0.0, min(1.0, k)) for x, y in zip(a, b))

# ==================================================================================
# PIEZAS
# ==================================================================================
def malla_de (nombre, verts, caras):
    me = bpy.data.meshes.new(nombre); me.from_pydata(verts, [], caras); me.update()
    o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o)
    return o

def tubo (puntos, lados=16, cara=None):
    """puntos: [(centro, radio a lo ancho, radio a lo alto)]. `cara`: hacia dónde mira lo plano."""
    vs, fs = [], []; n = len(puntos)
    for i, (c, rx, rz) in enumerate(puntos):
        d = (puntos[min(n - 1, i + 1)][0] - puntos[max(0, i - 1)][0]).normalized()
        if cara is not None:
            arr = (cara - d * cara.dot(d)).normalized(); lado = d.cross(arr).normalized()
        else:
            lado = V((1, 0, 0)) if abs(d.x) < 0.9 else V((0, 1, 0))
            arr = lado.cross(d).normalized(); lado = d.cross(arr).normalized()
        for k in range(lados):
            a = 2 * math.pi * k / lados
            vs.append(c + lado * math.cos(a) * rx + arr * math.sin(a) * rz)
    for i in range(n - 1):
        for k in range(lados):
            k2 = (k + 1) % lados
            fs.append((i * lados + k, i * lados + k2, (i + 1) * lados + k2, (i + 1) * lados + k))
    fs.append(tuple(range(lados))[::-1]); fs.append(tuple((n - 1) * lados + k for k in range(lados)))
    return vs, fs

def bola (c, r, sub=2):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    vs = [V((v.co.x * r[0], v.co.y * r[1], v.co.z * r[2])) + c for v in bm.verts]
    fs = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free()
    return vs, fs

def interpola (tabla, n):
    t = np.array(tabla, float); s = np.linspace(t[0, 0], t[-1, 0], n)
    return [(float(a),) + tuple(float(np.interp(a, t[:, 0], t[:, k])) for k in range(1, t.shape[1])) for a in s]

# ==================================================================================
# EL CUERPO: tubo, patas y masas, fundido todo con un remallado
# ==================================================================================
partes = [tubo([(p(s, 0, z), rx, rz) for s, z, rx, rz in interpola(TUBO, 60)], 24)]
for lado in (1, -1):
    for miembro in (DEL, TRAS):
        pts = [p(s, x * lado, z) for s, x, z, _ in miembro]; r = [q[3] for q in miembro]
        for i in range(4):
            fila = [(pts[i].lerp(pts[i + 1], k / 5), r[i] + (r[i + 1] - r[i]) * k / 5, r[i] + (r[i + 1] - r[i]) * k / 5) for k in range(6)]
            partes.append(tubo(fila, 12)); partes.append(bola(pts[i], (r[i],) * 3))
        partes.append(bola(pts[4], (r[4], r[4] * 1.1, r[4] * 0.85)))
    for s, x, z, rr in T['masas']:
        if x or lado > 0: partes.append(bola(p(s, x * lado, z), rr))
vs, fs = [], []
for a, b in partes:
    n = len(vs); vs += a; fs += [tuple(i + n for i in f) for f in b]
cuerpo = malla_de('cuerpo', vs, fs)
bpy.context.view_layer.objects.active = cuerpo; cuerpo.select_set(True)
for tipo, ajustes in (('REMESH', dict(mode='VOXEL', voxel_size=T['vox'])), ('SMOOTH', dict(factor=0.5, iterations=5))):
    m = cuerpo.modifiers.new('m', tipo)
    for k, v in ajustes.items(): setattr(m, k, v)
    bpy.ops.object.modifier_apply(modifier='m')
m = cuerpo.modifiers.new('m', 'DECIMATE'); m.ratio = min(1, T['tris'] / (len(cuerpo.data.polygons) * 2))
bpy.ops.object.modifier_apply(modifier='m')
# Que nada quede bajo el suelo.
bajo = min(v.co.z for v in cuerpo.data.vertices)
for v in cuerpo.data.vertices:
    if v.co.z < 0.10 * ALTO: v.co.z -= bajo * (1 - v.co.z / (0.10 * ALTO))
print('CUERPO', len(cuerpo.data.polygons), 'caras, pisa a', round(bajo, 4))

# ==================================================================================
# EL ESQUELETO
# ==================================================================================
HUESOS = {}                                                    # nombre: (cabeza, cola, padre)
ESP = ('cadera', 'lomo', 'pecho', 'cuello', 'nuca', 'cabeza')
for i, n in enumerate(ESP):
    HUESOS[n] = (p(ESPINA[i][0], 0, ESPINA[i][1]), p(ESPINA[i + 1][0], 0, ESPINA[i + 1][1]), ESP[i - 1] if i else None)
cs, cz, cl, cae, TC, cr0, cr1 = T['cola']
def cola_en (t):                                               # sale hacia atrás y se dobla hacia donde cae
    n = 14; q = V((0, cs - D, cz)); a0 = 0.25 * cae
    for i in range(int(round(t * n))):
        a = a0 + (cae - a0) * min(1, (i + 1) / n * 2.2); q = q + V((0, math.cos(a), -math.sin(a))) * (cl / n)
    return q
for i in range(TC):
    HUESOS[f'cola{i}'] = (cola_en(i / TC), cola_en((i + 1) / TC), 'cadera' if i == 0 else f'cola{i - 1}')
for lado, L in ((1, 'D'), (-1, 'I')):
    for miembro, n, padre in ((DEL, 'mano', 'pecho'), (TRAS, 'pata', 'cadera')):
        pts = [p(s, x * lado, z) for s, x, z, _ in miembro]
        for k in range(4): HUESOS[f'{n}{L}{k}'] = (pts[k], pts[k + 1], padre if k == 0 else f'{n}{L}{k - 1}')
arm = bpy.data.armatures.new('huesos'); oarm = bpy.data.objects.new('esqueleto', arm)
bpy.context.collection.objects.link(oarm); bpy.context.view_layer.objects.active = oarm
bpy.ops.object.mode_set(mode='EDIT')
for n, (a, b, padre) in HUESOS.items():
    e = arm.edit_bones.new(n); e.head, e.tail = a, b
    if padre: e.parent = arm.edit_bones[padre]
bpy.ops.object.mode_set(mode='OBJECT')
# El reparto automático falla con mallas muy pequeñas o muy grandes: se hace con todo a la
# misma talla y se devuelve.
k_ = 2.0 / LARGO
for o in (cuerpo, oarm): o.scale = (k_,) * 3
bpy.ops.object.select_all(action='DESELECT'); cuerpo.select_set(True); oarm.select_set(True)
bpy.context.view_layer.objects.active = oarm
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
me = cuerpo.data
grupos = {g.index: g.name for g in cuerpo.vertex_groups}
pes = [{grupos[g.group]: g.weight for g in v.groups if g.weight > 0.01} for v in me.vertices]
cuerpo.parent = None
for m in list(cuerpo.modifiers): cuerpo.modifiers.remove(m)
for o in (cuerpo, oarm): o.scale = (1 / k_,) * 3
bpy.ops.object.select_all(action='DESELECT'); cuerpo.select_set(True); oarm.select_set(True)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
print('VERTICES SIN PESO', sum(1 for w in pes if not w))
def sin_mezclar (w, c):
    """Una pata no tira de la de enfrente, ni la mano de la panza."""
    q = {h: x for h, x in w.items() if not ((h[4:5] == 'I' and c.x > 0.01) or (h[4:5] == 'D' and c.x < -0.01)) or h[:4] not in ('mano', 'pata')}
    return q or w
pes = [sin_mezclar(w, v.co) for w, v in zip(pes, me.vertices)]
ARBOL = BVHTree.FromObject(cuerpo, bpy.context.evaluated_depsgraph_get())
CERCA = KDTree(len(me.vertices))
for i, v in enumerate(me.vertices): CERCA.insert(v.co, i)
CERCA.balance()
pesos_cerca = lambda q: dict(pes[CERCA.find(q)[1]])
def piel (s, z, lado):
    """El punto de la piel a esa altura, visto de lado, y hacia dónde mira."""
    q, nn, _, _ = ARBOL.ray_cast(p(s, 3 * lado, z), V((-lado, 0, 0)))
    return (q, nn) if q else (p(s, 0.05 * lado, z), V((lado, 0, 0)))

# ==================================================================================
# LO SUELTO: cola, orejas, ojos, cuernos, pezuñas y lo que lleve puesto
# ==================================================================================
finos = []                                                     # (verts, caras, color por vértice, pesos por vértice)
def fino (vs, fs, color, hueso):
    cs_ = [color(v) for v in vs] if callable(color) else (color if isinstance(color, list) else [color] * len(vs))
    ps = [hueso(v) for v in vs] if callable(hueso) else (hueso if isinstance(hueso, list) else [hueso if isinstance(hueso, dict) else {hueso: 1.0}] * len(vs))
    finos.append((vs, fs, cs_, ps))
def ojo (s, z, r, color=(.006, .004, .003), blanco=0.0):
    for lado in (1, -1):
        q, nn = piel(s, z, lado)
        if blanco: fino(*bola(q - nn * r * 0.55, (r * 1.45,) * 3), (.012, .008, .006), 'cabeza')
        fino(*bola(q - nn * r * 0.35, (r,) * 3), color, 'cabeza')
        fino(*bola(q + nn * r * 0.55 + V((0, -r * 0.25, r * 0.45)), (r * 0.24,) * 3, 1), (.95, .95, .95), 'cabeza')
def oreja (s, x, z, hacia, largo, ancho, dentro, fuera, cara=(0, -1, 0.1), punta=0.15, dobla=0.0):
    for lado in (1, -1):
        d = V((hacia[0] * lado, hacia[1], hacia[2])).normalized(); c = V((cara[0] * lado, cara[1], cara[2]))
        a = p(s, x * lado, z); fila = []
        for k in range(7):
            t = k / 6; gr = math.sin(math.pi * (0.16 + 0.84 * t) ** 0.8) if k < 6 else punta
            fila.append((a + d * largo * t - V((0, 0, dobla * t * t)), ancho * max(punta, gr), ancho * 0.22 * max(punta, gr)))
        c_ = (c - d * c.dot(d)).normalized(); eje = [q[0] for q in fila]
        def tono (v): return dentro if min((v - e for e in eje), key=lambda w: w.length).dot(c_) > ancho * 0.03 else fuera
        fino(*tubo(fila, 10, c_), tono, 'cabeza')
def cuerno (puntos, radios, color, lados=8, anillado=0.0):
    n = 20; t = np.linspace(0, 1, len(puntos)); fila = []
    for i in range(n + 1):
        q = V([float(np.interp(i / n, t, [a[j] for a in puntos])) for j in range(3)]); r = float(np.interp(i / n, t, radios))
        fila.append((q, r * (1 + anillado * (i % 2)), r * (1 + anillado * (i % 2))))
    for lado in (1, -1):
        f = [(V((q.x * lado, q.y, q.z)), a, b) for q, a, b in fila]
        v_, c_ = tubo(f, lados); cols = [mezcla(color[0], color[1], (i // lados) / n) for i in range(len(v_))]
        fino(v_, c_ if lado > 0 else c_, cols, 'cabeza')
def suave (puntos, n=5):                                       # una curva por los puntos, en coordenadas de p()
    q = [V(a) for a in puntos]; r = []
    for i in range(len(q) - 1):
        a, b, c, d = q[max(0, i - 1)], q[i], q[i + 1], q[min(len(q) - 1, i + 2)]
        for k in range(n):
            t = k / n; r.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return r + [q[-1]]

ru = lambda c, f, o=3: noise.fractal(c * f, 1.0, 2.0, o) * 0.5 + 0.5
s_de = lambda c: c.y + D
def tope (c): return max(0.0, min(1.0, c))

# Cómo es cada uno: su color (en lineal) y sus cosas.
MECHONES = (0, 0.0, None)
if QUE == 'gato':
    NAR, OSC, BLA = (.55, .235, .070), (.17, .046, .012), (.74, .68, .58)
    def pelaje (c, nn):
        s = s_de(c); f = 0.72 + 0.5 * ru(c, 60)
        raya = math.sin(s * 104 + 16 * (c.z - .2) + 2.0 * noise.noise(c * 22)) if s > .13 else math.sin(c.x * 190 + 2 * noise.noise(c * 40)) * (c.z > .300)
        pata = c.z < .15 and abs(c.x) > .018
        if pata: raya = math.sin(c.z * 150 + 3 * noise.noise(c * 30))
        b = mezcla(NAR, OSC, suaviza((raya + .05) / .55) * .95 * (1 if s > .12 or c.z > .29 else .3))
        claro = max(suaviza((.195 - c.z) / .03) * (not pata), suaviza((.045 - s) / .02) * (c.z < .272), suaviza((.045 - c.z) / .015), suaviza((.25 - c.z) / .04) * suaviza((.20 - s) / .03) * (abs(c.x) < .028))
        b = mezcla(b, BLA, claro)
        return tuple(x * f for x in b)
    oreja(.072, .027, .318, (.32, .10, 1), .050, .023, (.42, .20, .15), (.34, .13, .04), (.25, -1, .1), .04)
    ojo(.026, .288, .0090, (.16, .26, .045))
    fino(*bola(p(.0005, 0, .268), (.0062, .0045, .0045), 1), (.46, .17, .15), 'cabeza')
    for lado in (1, -1):
        q, nn = piel(.026, .288, lado); fino(*bola(q + nn * .0060, (.0036, .0026, .0068), 1), (.004, .003, .003), 'cabeza')
        for k in range(4):
            a = p(.010, .018 * lado, .261 - .003 * k); fino([a + V((0, 0, .0008)), a - V((0, 0, .0008)), a + V((.055 * lado, .012 * k - .008, .010 - .007 * k))], [(0, 1, 2)], (.75, .72, .66), 'cabeza')
    COLA_TONO = lambda t: mezcla(NAR, OSC, suaviza((math.sin(t * 34) - .1) / .5) * .85) if t < .9 else OSC
    MECHONES = (900, .013, lambda c: c.z > .07 and s_de(c) > .05)
elif QUE == 'cabra':
    PAR, NEG, CLA = (.25, .135, .068), (.035, .024, .018), (.56, .46, .34)
    def pelaje (c, nn):
        s = s_de(c); f = 0.65 + 0.6 * ru(c, 26)
        b = mezcla(PAR, CLA, suaviza((.50 - c.z) / .10) * (abs(c.x) < .11 or c.z > .42) * (s > .36))
        b = mezcla(b, NEG, suaviza((.020 - abs(c.x)) / .012) * (nn.z > .5) * (s > .25))                 # la lista del lomo
        b = mezcla(b, NEG, suaviza((.085 - abs(s - .40 - (.72 - c.z) * .2)) / .05) * (c.z > .42) * .75)   # la cruz del hombro
        if c.z < .40: b = mezcla(b, NEG if c.y < p(.46, 0, 0).y + .002 or c.z < .09 else CLA, suaviza((.40 - c.z) / .08))
        if c.z < .05: b = (.030, .024, .020)
        if s < .17 and c.z > .7: b = mezcla(b, NEG, suaviza((.030 - abs(c.x)) / .02) * .8); b = mezcla(b, CLA, suaviza((.035 - s) / .02))
        return tuple(x * f for x in b)
    def arco (t):
        a = math.radians(188 - 176 * t); r = .19 + .03 * t; return V((.024 + .11 * t * t, p(.358 + r * math.cos(a), 0, 0).y, .955 + r * 1.05 * math.sin(a)))
    cuerno([arco(i / 8) for i in range(9)], [.025, .024, .022, .020, .018, .015, .012, .008, .003], ((.20, .15, .10), (.07, .05, .035)), 8, .10)
    oreja(.185, .045, .915, (1, .15, -.12), .14, .030, (.42, .26, .20), (.20, .11, .06), (.1, -.9, -.35), .1)
    ojo(.105, .895, .0135, (.30, .17, .03))
    for lado in (1, -1):
        q, nn = piel(.105, .895, lado); fino(*bola(q + nn * .0075, (.0060, .0095, .0030), 1), (.004, .003, .003), 'cabeza')
    for k in range(16):                                        # la barba
        a = p(.062 + random.uniform(-.02, .025), random.uniform(-.014, .014), .792); b = a + V((random.uniform(-.012, .012), .03, -random.uniform(.09, .15)))
        w = V((.006, 0, 0)); fino([a - w, a + w, b], [(0, 1, 2)], [NEG, NEG, PAR], 'cabeza')
    COLA_TONO = lambda t: mezcla(PAR, NEG, t)
    MECHONES = (1500, .045, lambda c: c.z > .36 and s_de(c) > .24)
elif QUE == 'dromedario':
    ARE, PAR, CLA = (.50, .315, .165), (.24, .125, .055), (.66, .49, .31)
    def pelaje (c, nn):
        s = s_de(c); f = 0.70 + 0.5 * ru(c, 9)
        b = mezcla(ARE, PAR, suaviza((c.z - 1.86) / .25) * (s > .9) * .9)
        b = mezcla(b, PAR, suaviza((.12 - abs(s - .52)) / .1) * (c.z > 1.9) * .7)                        # el copete
        b = mezcla(b, CLA, max(suaviza((1.10 - c.z) / .2) * (abs(c.x) < .14), suaviza((.9 - c.z) / .3) * .5))
        b = mezcla(b, PAR, suaviza((.45 + .25 * noise.noise(c * 2.2) - abs(c.z - 1.45)) / .5) * (s > 1) * .25)
        for z0, r in ((.56, .09),): b = mezcla(b, PAR, suaviza((r - abs(c.z - z0)) / r) * .6 * (s < 1.5))   # las callosidades
        if c.z < .07: b = (.16, .10, .06)
        if s < .05: b = mezcla(b, PAR, .5)
        return tuple(x * f for x in b)
    oreja(.43, .062, 2.13, (.55, .35, .7), .11, .028, (.34, .20, .12), (.33, .19, .09), (.5, -.9, .1), .1)
    ojo(.225, 2.075, .024)
    for lado in (1, -1):                                       # las pestañas y los ollares
        q, nn = piel(.225, 2.075, lado); fino(*bola(q + V((0, 0, .020)) - nn * .004, (.020, .036, .010), 1), (.10, .055, .026), 'cabeza')
        q, nn = piel(.030, 1.955, lado); fino(*bola(q - nn * .004, (.006, .016, .007), 1), (.02, .012, .010), 'cabeza')
    # La manta de feria: roja, con sus cenefas y sus borlas; la cincha y la cabezada.
    ROJ, AMA, AZU, CRE = (.42, .028, .022), (.72, .42, .045), (.028, .10, .26), (.70, .60, .42)
    gr = []; ns, na = 20, 23; S0, S1 = 1.24, 1.98
    for i in range(ns + 1):
        s = S0 + (S1 - S0) * i / ns; fila = []
        for k in range(na):
            a = (k / (na - 1) - .5) * 2 * 1.72; d = V((math.sin(a), 0, math.cos(a))); c0 = p(s, 0, 1.45)
            q, _, _, _ = ARBOL.ray_cast(c0 + d * 2, -d); fila.append((q or c0 + d * .35) + d * .022)
        for m_ in (range(na // 2, na), range(na // 2, -1, -1)):  # lo que cuelga, cuelga recto
            x = 0
            for k in m_:
                x = max(x, abs(fila[k].x)); fila[k].x = math.copysign(x, fila[k].x) if k != na // 2 else 0
        gr.append(fila)
    v_ = [q for f in gr for q in f]; f_ = [(i * na + k, i * na + k + 1, (i + 1) * na + k + 1, (i + 1) * na + k) for i in range(ns) for k in range(na - 1)]
    def tela (i, k):
        u = i / ns; w = abs(k / (na - 1) - .5) * 2
        if u < .07 or u > .93 or w > .95: return AMA
        if w > .84: return AZU if (i // 1) % 2 else CRE
        if .46 < u < .54 or .60 < w < .66: return AMA
        return AZU if (abs((i % 10) - 5) + abs((k % 6) - 3) * 1.3) < 2.2 else ROJ
    fino(v_, f_, [tela(i, k) for i in range(ns + 1) for k in range(na)], pesos_cerca)
    for i in range(0, ns + 1, 2):
        for k in (0, na - 1):
            a = gr[i][k]; c_ = (ROJ, AMA, AZU)[i // 2 % 3]; fino(*tubo([(a, .008, .008), (a - V((0, 0, .035)), .020, .020), (a - V((0, 0, .11)), .024, .024)], 6), c_, pesos_cerca(a))
    def aro (s, z, n, r, color, hueso, mn=0.012, incl=0.0):
        pts = []
        for k in range(n):
            a = 2 * math.pi * k / n; d = V((math.sin(a), math.cos(a) * math.sin(incl), math.cos(a) * math.cos(incl))); c0 = p(s, 0, z)
            q, _, _, _ = ARBOL.ray_cast(c0 + d * 1.2, -d); pts.append((q if q and (q - c0).length < .17 else c0 + d * .11) + d * mn)
        pts.append(pts[0]); pts.append(pts[1]); fino(*tubo([(q, r, r) for q in pts], 6), color, hueso)
    aro(.12, 1.965, 16, .011, ROJ, 'cabeza'); aro(.395, 2.05, 16, .011, ROJ, 'cabeza', incl=-.5)
    COLA_TONO = lambda t: mezcla(ARE, PAR, t * 1.3)
    MECHONES = (1100, .075, lambda c: c.z > 1.92 or (s_de(c) > .5 and s_de(c) < 1.0 and c.y > p(.60, 0, 0).y - (c.z - 1.6) * .3))
elif QUE == 'vaca':
    BLA, GRI, ROS = (.66, .62, .55), (.27, .245, .22), (.30, .17, .14)
    def pelaje (c, nn):
        s = s_de(c); f = 0.80 + 0.32 * ru(c, 12)
        k = max(suaviza((.38 - abs(s - .82)) / .3) * suaviza((c.z - .9) / .4) * .85, suaviza((.16 - s) / .12) * .9, suaviza((.5 - c.z) / .3) * .35)
        b = mezcla(BLA, GRI, k * (.45 + .7 * ru(c, 3.5)))
        b = mezcla(b, (.26, .115, .050), suaviza((noise.noise(c * 1.9 + V((3.1, 0, 1.7))) + .22 * noise.noise(c * 7) - .06) / .07) * (.16 < s < 2.2) * (c.z > .35) * (1 - .9 * suaviza((.05 - abs(c.x)) / .03) * (s < .4)))
        b = mezcla(b, ROS, suaviza((.80 - c.z) / .1) * (1.5 < s < 1.85) * (abs(c.x) < .13) * .8)
        if s < .035: b = (.045, .034, .032)
        if c.z < .075: b = (.045, .036, .030)
        return tuple(x * f for x in b)
    cuerno([(.085, p(.40, 0, 0).y, 1.345), (.17, p(.41, 0, 0).y, 1.40), (.235, p(.38, 0, 0).y, 1.50), (.240, p(.355, 0, 0).y, 1.57), (.215, p(.345, 0, 0).y, 1.63)], [.036, .034, .028, .019, .004], ((.30, .24, .17), (.045, .035, .03)))
    oreja(.40, .095, 1.28, (1, .22, -.38), .25, .058, (.46, .27, .22), (.55, .50, .44), (.1, -.9, -.5), .1)
    ojo(.215, 1.245, .023, blanco=1)
    for lado in (1, -1): q, nn = piel(.018, 1.085, lado); fino(*bola(q - nn * .006, (.012, .018, .011), 1), (.008, .006, .006), 'cabeza')
    fino(*bola(p(.262, 0, 1.318), (.016, .010, .016), 2), (.55, .02, .02), 'cabeza')                     # el tilak
    for s, z, n, dr in ((.60, 1.14, 26, .030), (.66, 1.09, 30, .028)):                                   # la guirnalda de caléndulas
        for k in range(n):
            a = 2 * math.pi * k / n; d = V((math.sin(a), -.45 * math.cos(a), math.cos(a))).normalized(); c0 = p(s, 0, z)
            q, _, _, _ = ARBOL.ray_cast(c0 + d * 1.5, -d); q = (q if q and q.z > .72 and (q - c0).length < .42 else c0 + d * .36) + d * .018
            r = dr * random.uniform(.85, 1.15); fino(*bola(q, (r, r, r), 1), random.choice([(.80, .26, .015), (.84, .42, .02), (.72, .17, .012)]), 'cuello' if s < .63 else pesos_cerca(q))
    COLA_TONO = lambda t: BLA if t < .78 else (.05, .04, .035)
    MECHONES = (0, 0, None)
elif QUE == 'panda':
    BLA, NEG = (.70, .655, .575), (.020, .017, .016)
    def pelaje (c, nn):
        s = s_de(c); f = 0.78 + 0.4 * ru(c, 18); w = .05 * noise.noise(c * 7)
        hombro = suaviza((.135 + w - abs(s - .62 - (c.z - .5) * .12)) / .035)
        b = mezcla(BLA, (.48, .40, .30), suaviza((.42 - c.z) / .2) * .8)
        b = mezcla(b, NEG, max(hombro * (s > .44), suaviza((.36 + w - c.z) / .05) * (abs(c.x) > .07) * ((.42 < s < .84) or s > 1.0), suaviza((.25 - c.z) / .04) * (s > .44)))
        if s < .44:                                            # los antifaces
            for lado in (1, -1):
                d = V(((c.x - .092 * lado) / .046, (s - .125) / .07, (c.z - .665 + .30 * (abs(c.x) - .092)) / .050)).length
                b = mezcla(b, NEG, suaviza((1.05 - d) / .2))
            if s < .020 and c.z > .545: b = (.012, .010, .010)
        return tuple(x * f for x in b)
    for lado in (1, -1): fino(*bola(p(.30, .135 * lado, .835), (.062, .034, .062), 2), lambda v: tuple(x * (.8 + .4 * ru(v, 30)) for x in NEG), 'cabeza')
    ojo(.108, .668, .0165)
    for k, (dx, dz, l) in enumerate(((0, 0, .58), (.02, -.012, .40))):                                   # el bambú, atravesado en la boca
        a = p(.050 + dx, -l * .55, .505 + dz); b = p(.065 + dx, l * .45, .520 + dz); fila = [(a.lerp(b, i / 12), .0125 if i % 4 else .0155, .0125 if i % 4 else .0155) for i in range(13)]
        fino(*tubo(fila, 7), (.13, .24, .045), 'cabeza')
        for j in range(9):
            q = a.lerp(b, .02 + .022 * j if k else .98 - .03 * j); d = V((random.uniform(-.5, .5) + (-.6 if k else .6), random.uniform(-.5, .3), random.uniform(-.7, .6))).normalized() * random.uniform(.11, .19)
            w = d.cross(V((0, 0, 1))).normalized() * .014; fino([q, q + d * .45 + w, q + d, q + d * .45 - w], [(0, 1, 2, 3), (3, 2, 1, 0)], random.choice([(.10, .25, .035), (.16, .33, .05), (.20, .34, .07)]), 'cabeza')
    COLA_TONO = lambda t: BLA
    MECHONES = (1700, .050, lambda c: s_de(c) > .10 and c.z > .12)
elif QUE == 'capibara':
    PAR, ROJ, OSC = (.255, .145, .072), (.33, .165, .070), (.085, .050, .030)
    def pelaje (c, nn):
        s = s_de(c); f = 0.62 + 0.7 * ru(c, 34)
        b = mezcla(PAR, ROJ, ru(c, 6)); b = mezcla(b, (.38, .26, .15), suaviza((.26 - c.z) / .08) * (abs(c.x) < .11))
        b = mezcla(b, OSC, max(suaviza((.07 - s) / .05) * .85, suaviza((.11 - c.z) / .05)))
        return tuple(x * f for x in b)
    oreja(.285, .058, .545, (.55, .45, .75), .044, .024, (.10, .06, .045), (.13, .07, .04), (.5, -.9, .2), .5)
    ojo(.165, .538, .0115)
    for lado in (1, -1): q, nn = piel(.012, .478, lado); fino(*bola(q - nn * .003, (.006, .010, .006), 1), (.008, .006, .006), 'cabeza')
    # El pájaro que llevan encima, que en el Amazonas lo llevan: un suirirí de panza amarilla.
    L0 = .80; q, _, _, _ = ARBOL.ray_cast(p(L0, 0, 2), V((0, 0, -1))); w = pesos_cerca(q); q = q + V((0, 0, .062))
    fino(*bola(q, (.030, .050, .034)), lambda v: (.78, .58, .05) if v.z < q.z + .008 else (.17, .15, .09), w)
    fino(*bola(q + V((0, -.046, .036)), (.022, .025, .021)), lambda v: (.36, .35, .32), w)
    fino(*tubo([(q + V((0, -.066, .034)), .006, .006), (q + V((0, -.092, .030)), .001, .001)], 5), (.03, .025, .02), w)
    fino(*tubo([(q + V((0, .040, .004)), .014, .006), (q + V((0, .105, -.006)), .018, .004)], 6), (.10, .085, .06), w)
    for lado in (1, -1):
        fino(*bola(q + V((.019 * lado, -.056, .040)), (.0038,) * 3, 1), (.004, .003, .003), w)
        fino(*tubo([(q + V((.012 * lado, 0, -.026)), .0032, .0032), (q + V((.014 * lado, -.004, -.066)), .0032, .0032)], 4), (.05, .04, .035), w)
    COLA_TONO = lambda t: PAR
    MECHONES = (1700, .034, lambda c: c.z > .15 and s_de(c) > .08)
elif QUE == 'alce':
    PAR, NEG, CLA = (.105, .062, .036), (.040, .026, .018), (.30, .245, .19)
    def pelaje (c, nn):
        s = s_de(c); f = 0.65 + 0.62 * ru(c, 11)
        b = mezcla(PAR, (.17, .105, .060), suaviza((c.z - 1.55) / .3) * ru(c, 3) * (s > .7)); b = mezcla(b, NEG, suaviza((1.35 - c.z) / .3) * (s > .9) * .8)
        if c.z < .98: b = mezcla(b, CLA, suaviza((.98 - c.z) / .22))
        if c.z < .085: b = (.030, .024, .020)
        if s < .25: b = mezcla(b, (.16, .115, .080), suaviza((.25 - s) / .2))
        return tuple(x * f for x in b)
    oreja(.56, .085, 1.925, (.85, .40, .42), .25, .058, (.26, .18, .13), (.12, .075, .045), (.35, -.9, .1), .1)
    ojo(.365, 1.785, .021)
    for lado in (1, -1): q, nn = piel(.035, 1.545, lado); fino(*bola(q - nn * .006, (.010, .024, .013), 1), (.010, .008, .007), 'cabeza')
    # Las palas: una lámina gruesa con sus candiles, abierta hacia fuera y un poco hacia arriba.
    HU0, HU1 = (.20, .125, .070), (.46, .36, .23)
    cuerno([(.055, p(.55, 0, 0).y, 1.915), (.17, p(.56, 0, 0).y, 1.945), (.30, p(.57, 0, 0).y, 1.985)], [.036, .034, .036], (HU0, HU0))
    PALA = [(0, -.035), (.09, -.12), (.15, -.30), (.185, -.33), (.20, -.17), (.27, -.24), (.37, -.36), (.395, -.34), (.345, -.17), (.44, -.20), (.56, -.25), (.575, -.225), (.465, -.09), (.60, -.065), (.70, -.045), (.70, -.015), (.56, .025), (.62, .085), (.67, .15), (.645, .165), (.51, .12), (.49, .20), (.465, .285), (.44, .28), (.395, .165), (.27, .15), (.12, .085), (0, .04)]
    for lado in (1, -1):
        def pt (u, w, g):                                      # u hacia fuera, w hacia atrás (+) o delante (-)
            return V((lado * (.28 + u * .93), p(.57, 0, 0).y + w * 1.05, 1.985 + .36 * (u / .7) ** 1.5 + .25 * w * w * 3 + .10 * abs(w) + g))
        n = len(PALA); c_ = [(.17, -.02), (.33, -.03), (.45, 0)]
        bm = bmesh.new(); arriba = [bm.verts.new(pt(u, w, .014)) for u, w in PALA]; abajo = [bm.verts.new(pt(u, w, -.014)) for u, w in PALA]
        f1 = bm.faces.new(arriba); f2 = bm.faces.new(abajo[::-1])
        for i in range(n): bm.faces.new((arriba[i], abajo[i], abajo[(i + 1) % n], arriba[(i + 1) % n]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.triangulate(bm, faces=bm.faces); bm.verts.index_update()
        v_ = [v.co.copy() for v in bm.verts]; f_ = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free()
        fino(v_, f_, lambda v: mezcla(HU0, HU1, (abs(v.x) - .30) / .5), 'cabeza')
    COLA_TONO = lambda t: NEG
    MECHONES = (1500, .085, lambda c: (c.z > 1.15 and s_de(c) > .62) or (c.z < 1.64 and .42 < s_de(c) < .62))

# La cola, común a todos: del color que diga cada uno.
n = 6 * max(1, TC) if TC > 1 else 5; an, pw, to = [], [], []
for i in range(n + 1):
    t = i / n; k = min(TC - 1, int(t * TC)); f = t * TC - k; a, b, _ = HUESOS[f'cola{k}']
    r = cr0 + (cr1 - cr0) * t
    if QUE in ('vaca', 'dromedario') and t > .78: r = cr1 + .034 * math.sin((t - .78) / .22 * math.pi * .93) * (1 if QUE == 'vaca' else .8)
    if t > .97: r *= .55
    an.append((a.lerp(b, f), r, r)); w = {f'cola{k}': 1.0}
    if f < .35 and k: q = .5 - f / .7; w = {f'cola{k}': 1 - q, f'cola{k - 1}': q}
    elif f > .65 and k < TC - 1: q = (f - .65) / .7; w = {f'cola{k}': 1 - q, f'cola{k + 1}': q}
    pw += [w] * 8; to += [COLA_TONO(t)] * 8
fino(*tubo(an, 8), to, pw)

# ==================================================================================
# TODO A UNA MALLA: color, mechones y la sombra que se hace a sí mismo
# ==================================================================================
colores = [pelaje(v.co, v.normal) for v in me.vertices]
cuantos, largo_m, zona = MECHONES; peinado = {}
for v in random.sample(list(me.vertices), min(cuantos, len(me.vertices))):
    if not zona(v.co) or v.normal.length < .5: continue
    # Echado hacia atrás y hacia abajo, como cae el pelo.
    atras = V((0, 1, -.7)); atras = (atras - v.normal * v.normal.dot(atras))
    if atras.length < .05: continue
    atras.normalize(); lat = v.normal.cross(atras).normalized() * largo_m * random.uniform(.13, .22); l = largo_m * random.uniform(.6, 1.15)
    a = v.co - v.normal * largo_m * .08; b = v.co + atras * l + v.normal * l * random.uniform(.08, .22); col = pelaje(v.co, v.normal); g = random.uniform(.86, 1.28)
    if (2 * lat).cross(b - a + lat).dot(v.normal) < 0: lat = -lat
    peinado[len(finos)] = (v.normal.copy(), v.index); fino([a - lat, a + lat, b], [(0, 1, 2)], [col, col, tuple(min(1, x * g) for x in col)], [pes[v.index]] * 3)
print('MECHONES', len(peinado))
vs = [v.co.copy() for v in me.vertices]; fs = [tuple(f.vertices) for f in me.polygons]; liso = [True] * len(fs); luz = {}; dueno = {}
for q_, (v_, f_, c_, p_) in enumerate(finos):
    n = len(vs)
    if q_ in peinado: luz.update({n + i: peinado[q_][0] for i in range(3)}); dueno.update({n + i: peinado[q_][1] for i in range(3)})
    vs += v_; fs += [tuple(i + n for i in f) for f in f_]; colores += c_; pes += p_; liso += [len(f_) > 3] * len(f_)
bpy.data.objects.remove(cuerpo)
bicho = malla_de(QUE, vs, fs); me = bicho.data
for f, l in zip(me.polygons, liso): f.use_smooth = l
normales = [luz.get(v.index, v.normal.copy()) for v in me.vertices]
# La oclusión: cuánto cielo ve cada vértice, con el cuerpo y el suelo por delante.
RAYOS = 8 if '--rapido' in ARGS else 26
ARB = BVHTree.FromPolygons(vs, fs); alcance = ALTO * .45; oc = []
DIRS = []
for i in range(RAYOS):
    z = 1 - 2 * (i + .5) / RAYOS; a = i * 2.39996; DIRS.append(V((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z), z)))
for i_, (v, nn) in enumerate(zip(vs, normales)):
    if i_ in dueno: oc.append(oc[dueno[i_]]); continue      # el mechón, con la sombra de la piel de la que sale
    libre = peso = 0
    for d in DIRS:
        k = d.dot(nn)
        if k <= .05: continue
        peso += k; q = ARB.ray_cast(v + nn * ALTO * .012, d, alcance)[0]
        if q is None: libre += k * (1 if d.z > -.1 or v.z > alcance else .55)
    oc.append(libre / peso if peso else 1)
at = me.color_attributes.new('Col', 'BYTE_COLOR', 'POINT'); me.color_attributes.active_color = at
for i, c in enumerate(colores):
    k = .34 + .66 * oc[i]; at.data[i].color = (*[max(0, min(1, x * k)) for x in c], 1)
me.normals_split_custom_set_from_vertices(normales)
for h in HUESOS: bicho.vertex_groups.new(name=h)
for i, w in enumerate(pes):
    w = dict(sorted(w.items(), key=lambda q: -q[1])[:4]) or {'pecho': 1.0}; t = sum(w.values()) or 1
    for h, x in w.items(): bicho.vertex_groups[h].add([i], x / t, 'REPLACE')
mat = bpy.data.materials.new('pelo'); mat.use_nodes = True; b = mat.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .82
nc = mat.node_tree.nodes.new('ShaderNodeVertexColor'); nc.layer_name = 'Col'; mat.node_tree.links.new(nc.outputs[0], b.inputs['Base Color'])
me.materials.append(mat); bicho.parent = oarm
mo = bicho.modifiers.new('arm', 'ARMATURE'); mo.object = oarm
print('ANIMAL', QUE, len(me.vertices), 'vértices', sum(len(f.vertices) - 2 for f in me.polygons), 'triángulos')

# ==================================================================================
# EL MOVIMIENTO
# ==================================================================================
REPOSO = {n: b.matrix_local.copy() for n, b in arm.bones.items()}
Rx = lambda a: M.Rotation(a, 3, 'X'); Rz = lambda a: M.Rotation(a, 3, 'Z'); Ry = lambda a: M.Rotation(a, 3, 'Y')
def postura (J, esp, manos, patas, cola, ladea=0.0):
    """J: cuánto se mueve la cadera (s, alto). esp: por cada hueso del espinazo, (inclinación
    —positivo, morro arriba—, giro a los lados). manos/patas: por lado, dónde va el menudillo
    (s, alto), cuánto se pliega la caña hacia atrás y cuánto baja la punta. cola: (lado, alto)."""
    pose = {}
    def pon (n, c, R):
        mm = R.to_4x4() @ REPOSO[n]; mm.translation = c; pose[n] = mm
    c = HUESOS['cadera'][0] + V((0, J[0], J[1]))
    for n, (inc, lado) in zip(ESP, esp):
        R = Rz(lado) @ Rx(-inc)
        if n == 'cabeza': R = R @ Ry(ladea)
        pon(n, c, R); a, b, _ = HUESOS[n]; c = c + R @ (b - a)
    for n, pisa, padre, atras in (('mano', manos, 'pecho', 1), ('pata', patas, 'cadera', -1)):
        for L in 'DI':
            a = [HUESOS[f'{n}{L}{k}'][0] for k in range(4)]
            h = pose[padre] @ REPOSO[padre].inverted() @ a[0]; s, z, plie, punta = pisa[L]
            Rc = Rx(plie); cana = Rc @ (a[3] - a[2]); t = V((a[3].x, s - D, z)) - cana
            l1, l2 = (a[1] - a[0]).length, (a[2] - a[1]).length
            d = t - h; lg = max(abs(l1 - l2) * 1.05, min(d.length, (l1 + l2) * .995)); d.normalize(); t = h + d * lg
            x = (l1 * l1 - l2 * l2 + lg * lg) / (2 * lg); y = math.sqrt(max(0, l1 * l1 - x * x))
            polo = V((0, atras, 0)); polo = (polo - d * polo.dot(d)).normalized(); k = h + d * x + polo * y
            gira = lambda de, a_: de.normalized().rotation_difference(a_.normalized()).to_matrix()
            pon(f'{n}{L}0', h, gira(a[1] - a[0], k - h)); pon(f'{n}{L}1', k, gira(a[2] - a[1], t - k))
            pon(f'{n}{L}2', t, Rc); pon(f'{n}{L}3', t + cana, Rx(punta))
    c = pose['cadera'] @ REPOSO['cadera'].inverted() @ HUESOS['cola0'][0]; inc = esp[0][0]
    for i in range(TC):
        lado, alto = cola[i] if i < len(cola) else (0, 0); a, b, _ = HUESOS[f'cola{i}']
        R = Rz(lado) @ Rx(alto - inc * (.7 if i == 0 else .4)); pon(f'cola{i}', c, R); c = c + R @ (b - a)
    return pose

antes = {}
def escribir (nombre, cuadros, f):
    ac = bpy.data.actions.new(nombre); oarm.animation_data_create(); oarm.animation_data.action = ac
    for i in range(cuadros + 1):
        pose = f(i / cuadros)
        for n, mm in pose.items():
            pb = oarm.pose.bones[n]; pb.rotation_mode = 'QUATERNION'; padre = HUESOS[n][2]
            loc = (REPOSO[padre].inverted() @ REPOSO[n]).inverted() @ pose[padre].inverted() @ mm if padre else REPOSO[n].inverted() @ mm
            t, r, _ = loc.decompose()
            if i and r.dot(antes[n]) < 0: r.negate()
            antes[n] = r; pb.location = V((0, 0, 0)) if padre else t; pb.rotation_quaternion = r
            if not padre: pb.keyframe_insert('location', frame=i)
            pb.keyframe_insert('rotation_quaternion', frame=i)
    ac.use_fake_user = True
S = lambda a: math.sin(2 * math.pi * a)
C = lambda a: math.cos(2 * math.pi * a)
CUADROS, MEDIO, SUBE, DESF = T['ciclo']; APOYO = .64
Sm, Zm, Sp, Zp = DEL[3][0], DEL[3][2], TRAS[3][0], TRAS[3][2]; Hm, Hp = DEL[0][2], TRAS[0][2]
PASO = 2 * MEDIO / (APOYO * CUADROS / 30)
def pie (fase, s0, z0, H, pliega):
    """Apoyado, va hacia atrás a ritmo parejo y la caña se vence con él; por el aire vuelve en
    arco con la pata recogida y la pezuña caída."""
    fase %= 1; inc = MEDIO / H
    if fase < APOYO:
        t = fase / APOYO; k = max(0, t - .78) / .22
        return (s0 - MEDIO + 2 * MEDIO * t, z0 + SUBE * .22 * k * k, inc * (2 * t - 1) + .22 * k, .5 * k)
    t = (fase - APOYO) / (1 - APOYO); e = suaviza(t); ar = math.sin(math.pi * min(1, t * 1.06) ** .8) if t < .99 else 0
    return (s0 + MEDIO - 2 * MEDIO * e, z0 + SUBE * (.22 * (1 - t) ** 2 + ar), inc * (1 - 2 * e) + .22 * (1 - t) + pliega * math.sin(math.pi * t ** .75), .5 * (1 - t) + .55 * math.sin(math.pi * t) - .12 * t * (1 - t) * 4)
REPM = {L: (Sm, Zm, 0, 0) for L in 'DI'}; REPP = {L: (Sp, Zp, 0, 0) for L in 'DI'}
PLM, PLP = (.9, .55) if QUE not in ('panda', 'capibara') else (.6, .35)
def anda (t):
    pa = {'D': pie(t, Sp, Zp, Hp, PLP), 'I': pie(t + .5, Sp, Zp, Hp, PLP)}
    ma = {'D': pie(t - DESF, Sm, Zm, Hm, PLM), 'I': pie(t - DESF + .5, Sm, Zm, Hm, PLM)}
    b = .010 * ALTO; la = {'panda': .13, 'capibara': .07, 'gato': .07}.get(QUE, .035); cab = {'dromedario': .07, 'vaca': .05, 'alce': .045, 'cabra': .05, 'panda': .05}.get(QUE, .03)
    nod = S(2 * t + .1)
    esp = [(.012 * S(2 * t), la * S(t)), (0, la * .3 * S(t)), (-.012 * S(2 * t), -la * .7 * S(t)), (cab * nod * .6, -la * .5 * S(t)), (cab * nod, 0), (-cab * .5 * nod, la * .3 * S(t))]
    if QUE == 'panda': esp[3] = (esp[3][0] - .22, esp[3][1]); esp[5] = (esp[5][0] + .10, esp[5][1])
    col = [((.16 if QUE != 'gato' else .10) * S(t - .1 * i) * (.3 + i / max(1, TC)), .05 * S(2 * t - .1 * i)) for i in range(TC)]
    return postura((0, -b * .5 + b * C(2 * t + .1) * .6), esp, ma, pa, col, .05 * la * 10 * S(t) * .3)
def quieto (t):
    rumia = {'vaca': 9, 'dromedario': 8, 'cabra': 12, 'alce': 7, 'capibara': 14, 'panda': 10}.get(QUE, 0)
    bo = S(t * rumia) * suaviza(3 * abs(S(t * 1))) if rumia else 0
    esp = [(0, 0), (.006 * S(3 * t), 0), (.010 * S(3 * t), .010 * S(t)), (.03 * S(t) + .008 * S(3 * t), .05 * S(t + .2)), (.02 * S(2 * t), .05 * S(t + .25)), (.03 * S(t + .4) + .018 * bo, .07 * S(t + .3))]
    golpe = lambda i: (1.0 if QUE in ('vaca', 'dromedario', 'alce', 'cabra') else .5) * S(t * 2 - .08 * i) * suaviza(2.2 * max(0, S(t + .05))) * (.25 + .5 * i / max(1, TC))
    return postura((0, .0025 * ALTO * S(3 * t)), esp, REPM, REPP, [(golpe(i), .05 * S(t - .1 * i)) for i in range(TC)], .045 * (S(t * rumia + .25) if rumia else 0) * suaviza(3 * abs(S(t))))
def al (a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))
def entra (t, a=.16, z=.84):                                   # se pone, aguanta y vuelve
    return suaviza(t / a) if t < .5 else suaviza((1 - t) / (1 - z))
BAJA = [-.35 * TRAS[0][2]]
def sentado (k, alza, baja, pies, esp1, manos=None):
    """La grupa al suelo: cuánto se alza el pecho, cuánto baja la cadera y a dónde van los pies."""
    esp = [(alza[i] * k + e[0], e[1]) for i, e in enumerate(esp1)]; baja = (baja[0], BAJA[0])
    pa = {L: al(REPP[L], pies, k) for L in 'DI'}
    return esp, (baja[0] * k, baja[1] * k), pa, manos or REPM
def gracia (t):
    k = entra(t); col = [(.25 * S(t * 2 - .1 * i) * (i / max(1, TC)) * k, 0) for i in range(TC)]; ladea = 0
    if QUE == 'gato':                                          # se sienta y se lava la pata
        l = suaviza((t - .22) / .08) * suaviza((.80 - t) / .08); lam = S(t * 11) * l
        esp, J, pa, ma = sentado(k, (.80, .70, .42, .12, .0, -.10), (-.050, 0), (Sp - .075, Zp, -.75, 0), [(0, 0)] * 3 + [(-.18 * l, .05 * l), (-.22 * l, .10 * l), (-.30 * l + .10 * lam, .08 * l)])
        ma = {'I': REPM['I'], 'D': al(REPM['D'], (Sm - .105 + .004 * lam, .215 + .014 * lam, -1.5, .5), l)}
        col = [(.30 * k * (i / TC) + .12 * S(t * 3 - .1 * i) * k, .55 * k * (i < 3)) for i in range(TC)]; ladea = .25 * l
    elif QUE == 'panda':                                       # se sienta, agarra el bambú y mastica
        l = suaviza((t - .14) / .08) * suaviza((.88 - t) / .08); m = S(t * 16) * l
        esp, J, pa, ma = sentado(k, (1.05, 1.12, 1.05, .50, .20, -.15), (-.02, 0), (Sp - .46, .15, -1.15, -1.25), [(0, .05 * S(t * 2) * k)] * 3 + [(-.12 * l, 0), (-.05 * l, 0), (.05 * m, .10 * S(t * 2) * l)])
        ma = {'D': al(REPM['D'], (Sm + .10, .62 + .012 * m, -1.3, -.5), k), 'I': al(REPM['I'], (Sm + .10, .60 - .012 * m, -1.3, -.5), k)}; ladea = .09 * m
    elif QUE == 'capibara':                                    # se sienta y cierra el asunto con un bostezo
        esp, J, pa, ma = sentado(k, (.40, .36, .24, .10, .04, -.02), (.02, -.155), (Sp - .05, Zp, -.5, 0), [(.008 * S(t * 5), 0)] * 3 + [(.02 * S(t * 2), .10 * S(t) * k), (.06 * suaviza(4 * S(t * 1.5)), .10 * S(t) * k), (.20 * suaviza((S(t * 1.5) - .6) * 3) * k, .12 * S(t) * k)])
    else:
        J, pa, ma = (0, 0), REPP, REPM; esp = [(0, 0)] * 6
        if QUE == 'cabra':                                     # baja los cuernos, escarba y amaga una topada
            e = suaviza((t - .12) / .1) * suaviza((.62 - t) / .05); g = math.exp(-((t - .70) / .045) ** 2)
            ma = {'I': REPM['I'], 'D': al(REPM['D'], (Sm - .05 + .11 * S(t * 9), Zm + .045 + .035 * C(t * 9), .35, .3), e)}
            J = (.05 * k - .17 * g, -.015 * k); esp = [(-.03 * k, 0), (-.04 * k, 0), (-.08 * k, 0), (-.55 * k + .25 * g, 0), (-.50 * k + .2 * g, 0), (-.42 * k - .1 * g, 0)]
        elif QUE == 'dromedario':                              # se estira, te mira por encima y escupe
            m = S(t * 11); g = math.exp(-((t - .66) / .030) ** 2); r = suaviza((t - .46) / .14) * suaviza((.66 - t) / .03)
            esp = [(0, 0), (0, 0), (.02 * k, 0), (.20 * k - .15 * r - .30 * g, .05 * k), (.10 * k + .28 * r - .45 * g, .06 * k), (.22 * k + .22 * r - .20 * g + .02 * m * k, .08 * k)]; ladea = .09 * m * k * (1 - r)
        elif QUE == 'vaca':                                    # estira el cuello y muge
            g = suaviza((t - .30) / .10) * suaviza((.72 - t) / .10)
            esp = [(0, 0), (0, 0), (.01 * k, 0), (-.12 * k + .22 * g, .05 * k), (-.05 * k + .24 * g, .08 * k), (.10 * k + .42 * g + .012 * S(t * 22) * g, .10 * k)]; ladea = .05 * S(t * 8) * k * (1 - g)
        elif QUE == 'alce':                                    # baja las palas y las sacude
            g = suaviza((t - .24) / .08) * suaviza((.74 - t) / .08); m = S(t * 6) * g
            esp = [(0, 0), (-.01 * k, 0), (-.04 * k, .03 * m), (-.42 * k, .10 * m), (-.30 * k, .14 * m), (-.38 * k, .22 * m)]; ladea = .30 * m
            ma = {'I': REPM['I'], 'D': al(REPM['D'], (Sm - .10 + .12 * S(t * 5), Zm + .07 + .05 * C(t * 5), .3, .3), suaviza((t - .30) / .06) * suaviza((.62 - t) / .06))}
    return postura(J, esp, ma, pa, col, ladea)
if QUE in ('gato', 'panda', 'capibara'):
    # Cuánto baja la cadera sale de la propia malla: hasta que la grupa toca el suelo.
    gr_ = [i for i, w in enumerate(pes) if sum(x for h, x in w.items() if h in ('cadera', 'lomo', 'pataD0', 'pataI0')) > .55]
    for _ in range(6):
        po = gracia(.5); lleva = {n: po[n] @ REPOSO[n].inverted() for n in po}
        BAJA[0] -= min(sum((lleva[h] @ vs[i] * x for h, x in pes[i].items()), V()).z / sum(pes[i].values()) for i in gr_) * .9
    print('SE SIENTA bajando', round(BAJA[0], 3))
escribir('anda', CUADROS, anda); escribir('quieto', 180, quieto); escribir('gracia', {'gato': 165, 'panda': 190, 'capibara': 170}.get(QUE, 130), gracia)
oarm.animation_data.action = None
for pb in oarm.pose.bones: pb.matrix_basis = M.Identity(4)
oarm['paso'] = round(PASO, 3); oarm['largo'] = round(LARGO, 2); oarm['alto'] = round(ALTO, 2)
print('PASO', round(PASO, 3), 'm/s')

ruta = os.path.join(RAIZ, 'public', 'models', f'animal-{QUE}.glb')
bpy.ops.object.select_all(action='DESELECT'); bicho.select_set(True); oarm.select_set(True)
bpy.ops.export_scene.gltf(filepath=ruta, export_format='GLB', use_selection=True, export_yup=True, export_animations=True, export_extras=True,
                          export_animation_mode='ACTIONS', export_force_sampling=True, export_optimize_animation_size=True,
                          export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_lights=False, export_cameras=False)
print('EXPORTADO', os.path.getsize(ruta), 'bytes')

if '--vista' in ARGS:
    w = bpy.data.worlds.new('w'); esc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.6, .65, .72, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .7
    sol = bpy.data.lights.new('sol', 'SUN'); sol.energy = 3.4; os_ = bpy.data.objects.new('sol', sol); os_.rotation_euler = (.75, .35, .4); bpy.context.collection.objects.link(os_)
    suelo = malla_de('suelo', [V((-30, -30, 0)), V((30, -30, 0)), V((30, 30, 0)), V((-30, 30, 0))], [(0, 1, 2, 3)])
    ms = bpy.data.materials.new('s'); ms.use_nodes = True; ms.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.45, .42, .37, 1); suelo.data.materials.append(ms)
    cam = bpy.data.cameras.new('c'); cam.lens = 60; oc_ = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(oc_); esc.camera = oc_
    esc.render.engine = 'CYCLES'; esc.cycles.samples = 10; esc.cycles.use_denoising = False; esc.render.resolution_x, esc.render.resolution_y = 400, 320; esc.render.image_settings.file_format = 'JPEG'
    dv = os.path.join(RAIZ, 'vistas', 'animales'); os.makedirs(dv, exist_ok=True); R_ = max(LARGO, ALTO * 1.15) * 2.35
    def mira (az, el):
        a = V((0, 0, ALTO * .50)); d = V((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))); oc_.location = a + d * R_; oc_.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    for nombre, cuadros in (('quieto', ((0, 1.57, .08), (0, .75, .30))), ('anda', ((.0, 1.57, .08), (.25, 1.57, .08), (.5, .9, .25))), ('gracia', ((.5, 1.2, .12), (.35, .6, .15), (.66, 1.57, .08)))):
        ac = bpy.data.actions[nombre]; oarm.animation_data.action = ac
        if hasattr(oarm.animation_data, 'action_slot') and ac.slots: oarm.animation_data.action_slot = ac.slots[0]
        for j, (t, az, el) in enumerate(cuadros):
            esc.frame_set(int(t * ac.frame_range[1])); mira(az, el); esc.render.filepath = os.path.join(dv, f'{QUE}-{nombre}-{j}.jpg'); bpy.ops.render.render(write_still=True)
