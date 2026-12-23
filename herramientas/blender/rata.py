# La rata de los mapas de ciudad (23/12/2026).
#
# Isidro: «en Marsella creo que pasa una rata, hazla mucho más realista, con animación en
# su movimiento». La de antes eran una bola y un palo que se deslizaban.
#
#   blender -b -P herramientas/blender/rata.py [-- --vista]
#
# Deja `public/models/rata.glb`: una malla con esqueleto (unos 4.000 triángulos) y cuatro
# animaciones que usa ambient.js: `corre` (galope: el lomo se dobla y se estira, las traseras
# empujan juntas), `anda`, `olfatea` (parada, el hocico no para) y `alza` (se levanta sobre
# las patas de atrás a oler). Es una rata de puerto, el doble de una de verdad: con la de
# verdad, a la distancia de la cámara, eran doce píxeles.
#
# Mira a -Y aquí, o sea a +Z en el juego. `s` son metros desde el hocico hacia la cola.
#
# El cuerpo es un tubo por alturas con las patas, fundido todo con un remallado de vóxeles;
# lo fino (orejas, dedos, cola, bigotes, mechones) se añade después, que el remallado se lo
# come. Los huesos no se animan con mandos de Blender: cada fotograma se calcula dónde va
# cada articulación (`postura`) y de ahí sale el giro de cada hueso.

import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector as V, Matrix as M, Quaternion as Q

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
random.seed(12)
bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene
esc.render.fps = 30
D = 0.25                                                       # el centro del cuerpo, al origen
p = lambda s, x, z: V((x, s - D, z))

# ==================================================================================
# LA FORMA
# ==================================================================================
#        s     alto   ancho  medio alto
LOMO = [(0.012, 0.072, 0.010, 0.009), (0.020, 0.074, 0.017, 0.016), (0.036, 0.079, 0.023, 0.022), (0.058, 0.087, 0.029, 0.029),
        (0.085, 0.095, 0.036, 0.037), (0.118, 0.099, 0.040, 0.042), (0.150, 0.099, 0.037, 0.041), (0.190, 0.097, 0.043, 0.048),
        (0.240, 0.101, 0.051, 0.057), (0.300, 0.106, 0.058, 0.065), (0.355, 0.106, 0.062, 0.068), (0.405, 0.099, 0.058, 0.063),
        (0.445, 0.090, 0.043, 0.048), (0.472, 0.082, 0.023, 0.027), (0.488, 0.079, 0.011, 0.012)]
# Patas: (s, x, alto, grueso) de cada punto, para el lado derecho.
MANO = [(0.215, 0.034, 0.088, 0.024), (0.238, 0.041, 0.050, 0.013), (0.214, 0.040, 0.019, 0.0085), (0.190, 0.040, 0.008, 0.0075)]
PATA = [(0.388, 0.040, 0.092, 0.036), (0.340, 0.054, 0.055, 0.023), (0.402, 0.050, 0.030, 0.0105), (0.345, 0.050, 0.008, 0.0085)]
COLA0, TRAMOS_COLA, LARGO_COLA = (0.480, 0.079), 8, 0.40

def malla_de (nombre, verts, caras):
    me = bpy.data.meshes.new(nombre); me.from_pydata(verts, [], caras); me.update()
    o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o)
    return o

def tubo (puntos, lados=16, aplasta=1.0):
    """puntos: [(centro V, radio x, radio z)]. Los anillos van a través de la marcha del tubo."""
    vs, fs = [], []
    n = len(puntos)
    for i, (c, rx, rz) in enumerate(puntos):
        d = (puntos[min(n - 1, i + 1)][0] - puntos[max(0, i - 1)][0]).normalized()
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
    t = np.array(tabla); s = np.linspace(t[0, 0], t[-1, 0], n)
    return [(float(a),) + tuple(float(np.interp(a, t[:, 0], t[:, k])) for k in range(1, t.shape[1])) for a in s]

partes = [tubo([(p(s, 0, z), rx, rz) for s, z, rx, rz in interpola(LOMO, 44)], 22)]
for lado in (1, -1):
    for miembro in (MANO, PATA):
        pts = [p(s, x * lado, z) for s, x, z, _ in miembro]
        r = [q[3] for q in miembro]
        for i in range(3):
            fila = []
            for k in range(6):
                t = k / 5
                rr = r[i] + (r[i + 1] - r[i]) * t
                fila.append((pts[i].lerp(pts[i + 1], t), rr, rr))
            partes.append(tubo(fila, 12))
            partes.append(bola(pts[i], (r[i],) * 3))
    # El muslo es una masa aparte: es lo que hace redonda la grupa de una rata.
    partes.append(bola(p(0.378, 0.036 * lado, 0.082), (0.030, 0.050, 0.044)))
    partes.append(bola(p(0.225, 0.031 * lado, 0.084), (0.022, 0.034, 0.032)))
    # Los carrillos, donde nacen los bigotes, y las cejas.
    partes.append(bola(p(0.034, 0.010 * lado, 0.072), (0.013, 0.018, 0.011)))
    partes.append(bola(p(0.076, 0.021 * lado, 0.109), (0.012, 0.016, 0.011)))
vs, fs = [], []
for a, b in partes:
    n = len(vs); vs += a; fs += [tuple(i + n for i in f) for f in b]
cuerpo = malla_de('rata', vs, fs)
bpy.context.view_layer.objects.active = cuerpo; cuerpo.select_set(True)
m = cuerpo.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = 0.0032
bpy.ops.object.modifier_apply(modifier='r')
m = cuerpo.modifiers.new('s', 'SMOOTH'); m.factor = 0.5; m.iterations = 5
bpy.ops.object.modifier_apply(modifier='s')
m = cuerpo.modifiers.new('d', 'DECIMATE'); m.ratio = 2600 / (len(cuerpo.data.polygons) * 2)
bpy.ops.object.modifier_apply(modifier='d')
print('CUERPO', len(cuerpo.data.polygons))

# ==================================================================================
# EL ESQUELETO
# ==================================================================================
HUESOS = {}                                                    # nombre: (cabeza, cola, padre)
JS = [(0.430, 0.094), (0.365, 0.108), (0.285, 0.108), (0.205, 0.102), (0.135, 0.099), (0.0, 0.072)]
for i, n in enumerate(('cadera', 'lomo', 'pecho', 'cuello', 'cabeza')):
    HUESOS[n] = (p(JS[i][0], 0, JS[i][1]), p(JS[i + 1][0], 0, JS[i + 1][1]), None if i == 0 else ('cadera', 'lomo', 'pecho', 'cuello')[i - 1])
for i in range(TRAMOS_COLA):
    a = COLA0[0] + LARGO_COLA * i / TRAMOS_COLA; b = COLA0[0] + LARGO_COLA * (i + 1) / TRAMOS_COLA
    z = lambda t: COLA0[1] - 0.062 * (1 - math.exp(-t * 3.2))
    HUESOS[f'cola{i}'] = (p(a, 0, z(i / TRAMOS_COLA)), p(b, 0, z((i + 1) / TRAMOS_COLA)), 'cadera' if i == 0 else f'cola{i - 1}')
for lado, L in ((1, 'D'), (-1, 'I')):
    for miembro, n, padre in ((MANO, 'mano', 'pecho'), (PATA, 'pata', 'cadera')):
        pts = [p(s, x * lado, z) for s, x, z, _ in miembro]
        for k in range(3):
            HUESOS[f'{n}{L}{k}'] = (pts[k], pts[k + 1], padre if k == 0 else f'{n}{L}{k - 1}')
arm = bpy.data.armatures.new('rata-huesos'); oarm = bpy.data.objects.new('rata-esqueleto', arm)
bpy.context.collection.objects.link(oarm)
bpy.context.view_layer.objects.active = oarm
bpy.ops.object.mode_set(mode='EDIT')
for n, (a, b, padre) in HUESOS.items():
    e = arm.edit_bones.new(n); e.head, e.tail = a, b
    if padre: e.parent = arm.edit_bones[padre]
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT')
cuerpo.select_set(True); oarm.select_set(True); bpy.context.view_layer.objects.active = oarm
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
sin = sum(1 for v in cuerpo.data.vertices if not v.groups)
print('VERTICES SIN PESO', sin)

# ==================================================================================
# LO FINO: cola, orejas, ojos, dedos, dientes, bigotes y mechones
# ==================================================================================
finos = []                                                     # (verts, caras, color por vértice, pesos por vértice)
ROSA, UÑA, PELO = (0.50, 0.27, 0.23), (0.55, 0.45, 0.38), (0.115, 0.082, 0.056)
def fino (vs, fs, color, hueso):
    cs = color if isinstance(color, list) else [color] * len(vs)
    ps = hueso if isinstance(hueso, list) else [{hueso: 1.0}] * len(vs)
    finos.append((vs, fs, cs, ps))
# La cola: escamada, gruesa en la raíz, rosa grisácea y más oscura por encima.
n = 40; anillos, pesos, tonos = [], [], []
for i in range(n + 1):
    t = i / n; k = min(TRAMOS_COLA - 1, int(t * TRAMOS_COLA)); f = t * TRAMOS_COLA - k
    a, b, _ = HUESOS[f'cola{k}']
    r = 0.0105 * (1 - t) ** 0.75 + 0.0016
    anillos.append((a.lerp(b, f), r * (1.06 if i % 2 else 0.96), r * (1.06 if i % 2 else 0.96)))
    w = {f'cola{k}': 1.0}
    if f < 0.35 and k > 0: q = 0.5 - f / 0.7; w = {f'cola{k}': 1 - q, f'cola{k - 1}': q}
    elif f > 0.65 and k < TRAMOS_COLA - 1: q = (f - 0.65) / 0.7; w = {f'cola{k}': 1 - q, f'cola{k + 1}': q}
    for j in range(8):
        arriba = math.sin(2 * math.pi * j / 8)
        g = (0.72 if i % 2 else 0.95) * (1 - 0.22 * arriba)
        pesos.append(w); tonos.append(tuple(c * g for c in (0.40, 0.25, 0.21)))
v_, f_ = tubo(anillos, 8); fino(v_, f_, tonos, pesos)
for lado in (1, -1):
    # La oreja: un cuenco fino, rosa por dentro. Mira adelante y afuera.
    c = p(0.116, 0.027 * lado, 0.128)
    eje = V((0.62 * lado, -0.66, 0.30)).normalized(); arr = (V((0.42 * lado, 0.32, 1)) - eje * V((0.42 * lado, 0.32, 1)).dot(eje)).normalized(); lat = eje.cross(arr)
    vs, cs = [], []
    for cara_, prof in ((0, 0.0), (1, -0.0022)):
        for r in range(5):
            for j in range(12):
                a = 2 * math.pi * j / 12; q = r / 4
                vs.append(c + arr * (0.0245 * q * math.sin(a) + 0.013) + lat * 0.0200 * q * math.cos(a) + eje * (0.0095 * q * q - 0.007 + prof))
                g = 0.62 + 0.38 * q
                cs.append(tuple(x * g for x in (0.46, 0.25, 0.21)) if cara_ == 0 else tuple(x * 1.15 for x in PELO))
    fs = []
    for cara_ in (0, 1):
        o = cara_ * 60
        for r in range(4):
            for j in range(12):
                k = (j + 1) % 12; f = (o + r * 12 + j, o + r * 12 + k, o + (r + 1) * 12 + k, o + (r + 1) * 12 + j)
                fs.append(f if (cara_ == 0) == (lado > 0) else f[::-1])
    for j in range(12):
        k = (j + 1) % 12; f = (48 + j, 48 + k, 108 + k, 108 + j); fs.append(f if lado > 0 else f[::-1])
    fino(vs, fs, cs, 'cabeza')
    # El ojo: negro, saltón, con su brillo.
    v_, f_ = bola(p(0.069, 0.0290 * lado, 0.1010), (0.0064, 0.0078, 0.0078)); fino(v_, f_, (0.004, 0.003, 0.003), 'cabeza')
    v_, f_ = bola(p(0.0655, 0.0346 * lado, 0.1050), (0.0014, 0.0017, 0.0017), 1); fino(v_, f_, (0.95, 0.95, 0.95), 'cabeza')
    # Bigotes: cuatro por lado, triángulos finísimos hacia atrás.
    for k in range(5):
        a = p(0.027 + 0.004 * k, 0.018 * lado, 0.077 - 0.003 * (k % 3))
        b = a + V((lado * (0.040 + 0.006 * (k % 2)), 0.006 + 0.010 * k, 0.012 - 0.008 * k))
        fino([a + V((0, 0, 0.0007)), a - V((0, 0, 0.0007)), b], [(0, 1, 2)], (0.42, 0.40, 0.36), 'cabeza')
    # Dedos: manos de cuatro y pies de cinco, cada uno con su uña.
    for miembro, hueso, nd, largo, gr in ((MANO, 'mano', 4, 0.014, 0.0026), (PATA, 'pata', 5, 0.021, 0.0030)):
        s, x, z, _ = miembro[3]
        for k in range(nd):
            ab = (k - (nd - 1) / 2) / ((nd - 1) / 2)
            a = p(s + 0.006, x * lado + ab * 0.0045, 0.0062); b = p(s - largo * (1 - 0.25 * abs(ab)), x * lado + ab * 0.0125, 0.0032)
            h = f'{hueso}{"D" if lado > 0 else "I"}2'
            v_, f_ = tubo([(a, gr * 1.25, gr * 1.25), (a.lerp(b, 0.55), gr, gr), (b, gr * 0.8, gr * 0.8)], 5); fino(v_, f_, ROSA, h)
            v_, f_ = tubo([(b, gr * 0.6, gr * 0.6), (b + V((ab * 0.002, -0.006, -0.0022)), 0.0003, 0.0003)], 4); fino(v_, f_, UÑA, h)
v_, f_ = bola(p(0.0105, 0, 0.0740), (0.0070, 0.0052, 0.0056), 1); fino(v_, f_, (0.48, 0.20, 0.18), 'cabeza')      # la nariz
for x in (-0.0018, 0.0018):                                    # los incisivos, amarillos
    v_, f_ = tubo([(p(0.0205, x, 0.0640), 0.0016, 0.0012), (p(0.019, x, 0.0570), 0.0014, 0.0009)], 4); fino(v_, f_, (0.62, 0.40, 0.12), 'cabeza')

# El color del pelaje, vértice a vértice: lomo casi negro, costado pardo, panza clara,
# manos y pies de piel. Ruido por mechones para que no sea un degradado liso.
def pelaje (c, normal):
    s = c.y + D
    ruido = 0.5 + 0.5 * math.sin(c.x * 420 + 3 * math.sin(c.z * 260)) * math.sin(c.z * 330 + 4 * math.sin(s * 150)) * math.cos(s * 240 + c.x * 90)
    arriba = max(0.0, min(1.0, (normal.z + 0.45) / 1.2))
    base = V((0.36, 0.29, 0.22)).lerp(V((0.135, 0.092, 0.060)), min(1, arriba * 1.9)).lerp(V((0.042, 0.032, 0.026)), max(0, arriba - 0.5) * 1.7)
    base = base * (0.72 + 0.56 * ruido)
    if c.z < 0.030 and (s < 0.25 or s > 0.32): base = base.lerp(V(ROSA), min(1, (0.030 - c.z) / 0.012))
    if s < 0.030: base = base.lerp(V((0.30, 0.19, 0.15)), (0.030 - s) / 0.018 * 0.8)
    if 0.056 < s < 0.084 and abs(c.x) > 0.020 and abs(c.z - 0.1010) < 0.012: base = base * 0.45      # el cerco del ojo
    return tuple(base)
me = cuerpo.data
colores = [pelaje(v.co, v.normal) for v in me.vertices]
grupos = {g.index: g.name for g in cuerpo.vertex_groups}
pes = [{grupos[g.group]: g.weight for g in v.groups} for v in me.vertices]
# Mechones: puntas de pelo echadas hacia atrás que rompen el contorno liso.
puntas = 0; peinado = []
for v in random.sample(list(me.vertices), min(1100, len(me.vertices))):
    s = v.co.y + D
    if v.co.z < 0.045 or s < 0.075 or s > 0.468 or random.random() > 0.35 + max(0, v.normal.z): continue
    atras = (V((0, 1, 0)) - v.normal * v.normal.y).normalized()
    lat = v.normal.cross(atras).normalized() * random.uniform(0.0022, 0.0038)
    largo = random.uniform(0.013, 0.023) * (0.6 if s < 0.17 else 1)
    a = v.co - v.normal * 0.002; b = v.co + atras * largo + v.normal * largo * random.uniform(0.22, 0.42)
    col = pelaje(v.co, v.normal); g = random.uniform(0.7, 1.5)
    # (del lado del pelo de debajo: vuelta del revés, la luz la deja negra)
    if (2 * lat).cross(b - a + lat).dot(v.normal) < 0: lat = -lat
    fino([a - lat, a + lat, b], [(0, 1, 2)], [col, col, tuple(min(1, x * g * 1.25) for x in col)], [pes[v.index]] * 3); puntas += 1
    peinado.append((len(finos) - 1, v.normal.copy()))
print('MECHONES', puntas)

# Todo a una malla, con sus pesos y su color.
vs = [v.co.copy() for v in me.vertices]; fs = [tuple(f.vertices) for f in me.polygons]
liso = [True] * len(fs); peinado = dict(peinado); luz = {}
for q_, (v_, f_, c_, p_) in enumerate(finos):
    n = len(vs)
    if q_ in peinado: luz.update({n + i: peinado[q_] for i in range(3)})
    vs += v_; fs += [tuple(i + n for i in f) for f in f_]; colores += c_; pes += p_; liso += [len(f_) > 2] * len(f_)
bpy.data.objects.remove(cuerpo)
rata = malla_de('rata', vs, fs); me = rata.data
for f, l in zip(me.polygons, liso): f.use_smooth = True
# A los mechones les da la luz como al pelo del que salen: con la suya salían a rayas negras.
me.normals_split_custom_set_from_vertices([luz.get(v.index, v.normal) for v in me.vertices])
at = me.color_attributes.new('Col', 'BYTE_COLOR', 'POINT'); me.color_attributes.active_color = at
for i, c in enumerate(colores): at.data[i].color = (*[max(0, min(1, x)) for x in c], 1)
for h in HUESOS: rata.vertex_groups.new(name=h)
for i, w in enumerate(pes):
    w = dict(sorted(w.items(), key=lambda q: -q[1])[:4]); t = sum(w.values()) or 1
    if not w: w, t = {'pecho': 1.0}, 1
    for h, x in w.items(): rata.vertex_groups[h].add([i], x / t, 'REPLACE')
mat = bpy.data.materials.new('pelo'); mat.use_nodes = True
b = mat.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.78
nc = mat.node_tree.nodes.new('ShaderNodeVertexColor'); nc.layer_name = 'Col'
mat.node_tree.links.new(nc.outputs[0], b.inputs['Base Color'])
me.materials.append(mat)
rata.parent = oarm
mo = rata.modifiers.new('arm', 'ARMATURE'); mo.object = oarm
print('RATA', len(me.vertices), 'vértices', sum(len(f.vertices) - 2 for f in me.polygons), 'triángulos')

# ==================================================================================
# EL MOVIMIENTO
# ==================================================================================
REPOSO = {n: b.matrix_local.copy() for n, b in arm.bones.items()}
def postura (J0, espina, manos, patas, cola, cab=(0.0, 0.0)):
    """J0: cuánto se mueve la cadera (s, alto). espina: inclinación de cadera, lomo, pecho,
    cuello y cabeza (positivo, morro arriba) y giro a los lados. manos/patas: dónde pisa cada
    una (s, alto, giro del pie) o nada para que cuelgue. cola: (lado, alto) de cada tramo."""
    pose = {}
    def pon (n, cabeza, giro):                                 # giro: matriz 3x3 sobre el reposo
        mm = giro.to_4x4() @ REPOSO[n]; mm.translation = cabeza; pose[n] = mm
    c = HUESOS['cadera'][0] + V((0, J0[0], J0[1]))
    for n, (inc, lado) in zip(('cadera', 'lomo', 'pecho', 'cuello', 'cabeza'), espina):
        R = M.Rotation(lado, 3, 'Z') @ M.Rotation(-inc, 3, 'X')
        if n == 'cabeza' and cab[1]: R = R @ M.Rotation(cab[1], 3, 'Y')
        pon(n, c, R); a, b, _ = HUESOS[n]; c = c + R @ (b - a)
    for n, pisa, padre in (('mano', manos, 'pecho'), ('pata', patas, 'cadera')):
        for L, lado in (('D', 1), ('I', -1)):
            a0, a1, _ = HUESOS[f'{n}{L}0']; a2 = HUESOS[f'{n}{L}2'][0]; a3 = HUESOS[f'{n}{L}2'][1]
            h = pose[padre] @ REPOSO[padre].inverted() @ a0
            s, z, g = pisa[L]
            t = V((a2.x, s - D, z))                            # el tobillo
            l1, l2 = (a1 - a0).length, (a2 - a1).length
            d = t - h; largo = min(d.length, (l1 + l2) * 0.985); d.normalize(); t = h + d * largo
            x = (l1 * l1 - l2 * l2 + largo * largo) / (2 * largo); y = math.sqrt(max(0, l1 * l1 - x * x))
            polo = V((0.25 * lado, 1 if n == 'mano' else -1, 0.1)); polo = (polo - d * polo.dot(d)).normalized()   # el codo, atrás; la rodilla, adelante
            k = h + d * x + polo * y
            gira = lambda de, a: de.normalized().rotation_difference(a.normalized()).to_matrix()
            pon(f'{n}{L}0', h, gira(a1 - a0, k - h)); pon(f'{n}{L}1', k, gira(a2 - a1, t - k))
            pon(f'{n}{L}2', t, M.Rotation(-g, 3, 'X'))
    R0 = pose['cadera'].to_3x3() @ REPOSO['cadera'].to_3x3().inverted()
    c = pose['cadera'] @ REPOSO['cadera'].inverted() @ HUESOS['cola0'][0]
    for i, (lado, alto) in enumerate(cola):
        a, b, _ = HUESOS[f'cola{i}']
        R = M.Rotation(lado, 3, 'Z') @ M.Rotation(alto, 3, 'X')
        if i == 0: R = R0.lerp(R, 0.6) if hasattr(R0, 'lerp') else R
        pon(f'cola{i}', c, R.to_3x3()); c = c + R @ (b - a)
    return pose

def escribir (nombre, cuadros, f):
    ac = bpy.data.actions.new(nombre)
    oarm.animation_data_create(); oarm.animation_data.action = ac
    for i in range(cuadros + 1):
        pose = f(i / cuadros)
        for n, mm in pose.items():
            pb = oarm.pose.bones[n]; pb.rotation_mode = 'QUATERNION'
            padre = HUESOS[n][2]
            if padre: loc = (REPOSO[padre].inverted() @ REPOSO[n]).inverted() @ pose[padre].inverted() @ mm
            else: loc = REPOSO[n].inverted() @ mm
            t, r, _ = loc.decompose()
            if i and r.dot(antes[n]) < 0: r.negate()
            antes[n] = r
            pb.location = t if not padre else V((0, 0, 0)); pb.rotation_quaternion = r
            if not padre: pb.keyframe_insert('location', frame=i)
            pb.keyframe_insert('rotation_quaternion', frame=i)
    ac.use_fake_user = True
    return ac
antes = {}
S = lambda a: math.sin(2 * math.pi * a)
C = lambda a: math.cos(2 * math.pi * a)
suaviza = lambda x: x * x * (3 - 2 * x)
def pie (fase, apoyo, s0, barre, alto, z0, giro=0.7):
    """Un pie del ciclo: apoyado va hacia atrás a ritmo parejo; por el aire, vuelve en arco."""
    fase %= 1
    if fase < apoyo:
        t = fase / apoyo; return (s0 - barre + 2 * barre * t, z0 + (0.012 * max(0, t - 0.7) / 0.3), -giro * 0.6 * max(0, t - 0.6) / 0.4)
    t = (fase - apoyo) / (1 - apoyo); e = suaviza(t)
    return (s0 + barre - 2 * barre * e, z0 + 0.012 * (1 - t) + alto * math.sin(math.pi * t), -giro * (1 - t) * 1.2 + giro * 0.4 * math.sin(math.pi * t))
Zm, Zp = MANO[2][2], PATA[2][2]
Sm, Sp = MANO[2][0], PATA[2][0]

def galope (t):
    # El lomo se arquea al recoger las traseras y se estira al empujar.
    f = S(t + 0.02)
    esp = [(-0.26 * f, 0), (-0.06 * f, 0), (0.20 * f, 0), (0.12 * f, 0), (-0.06 * f, 0)]
    J = (-0.006 * f, 0.012 + 0.012 * C(2 * t + 0.1))
    ma = {'D': pie(t - 0.00, 0.30, Sm + 0.012, 0.048, 0.026, Zm), 'I': pie(t - 0.09, 0.30, Sm + 0.004, 0.048, 0.026, Zm)}
    pa = {'D': pie(t - 0.46, 0.30, Sp + 0.002, 0.056, 0.030, Zp, 0.9), 'I': pie(t - 0.53, 0.30, Sp - 0.006, 0.056, 0.030, Zp, 0.9)}
    cola = [(0.10 * S(t - 0.07 * i) * (i / 7), 0.16 - 0.03 * i + 0.13 * S(t - 0.1 * i)) for i in range(TRAMOS_COLA)]
    return postura(J, esp, ma, pa, cola)
def paso (t):
    lat = 0.10 * S(t)
    esp = [(0.0, lat), (0.01, lat * 0.4), (0.0, -lat * 0.5), (-0.10, -lat * 0.4), (-0.12 + 0.03 * S(2 * t), 0.04 * S(t))]
    ma = {'D': pie(t, 0.6, Sm + 0.004, 0.030, 0.014, Zm), 'I': pie(t + 0.5, 0.6, Sm + 0.004, 0.030, 0.014, Zm)}
    pa = {'D': pie(t + 0.55, 0.6, Sp, 0.034, 0.014, Zp), 'I': pie(t + 0.05, 0.6, Sp, 0.034, 0.014, Zp)}
    cola = [(-0.22 * S(t - 0.09 * i) * (0.3 + i / 7), 0.05 * S(2 * t - 0.1 * i)) for i in range(TRAMOS_COLA)]
    return postura((0, 0.002 * C(2 * t)), esp, ma, pa, cola)
QUIETA = ({'D': (Sm, Zm, 0), 'I': (Sm - 0.012, Zm, 0)}, {'D': (Sp - 0.004, Zp, 0), 'I': (Sp + 0.008, Zp, 0)})
def olfateo (t):
    # Busca a un lado y al otro con golpes secos de hocico (a ocho por segundo, como las de verdad).
    n = 0.035 * S(t * 16) * (0.6 + 0.4 * S(t * 2))
    lado = 0.34 * S(t) + 0.16 * S(t * 3)
    baja = -0.20 + 0.16 * S(t * 2 + 0.15)
    esp = [(0.0, 0), (0.02, 0.02 * S(t)), (-0.02, lado * 0.25), (baja * 0.5, lado * 0.6), (baja + n, lado)]
    cola = [(0.30 * S(t - 0.08 * i) * (i / 7) + 0.05 * i, 0.02) for i in range(TRAMOS_COLA)]
    return postura((0, 0.0015 * S(t * 6)), esp, *QUIETA, cola, (0, 0.10 * S(t * 2)))
def alzada (t):
    # Se levanta, huele el aire y vuelve al suelo.
    k = suaviza(min(1, t / 0.16)) if t < 0.5 else suaviza(min(1, (1 - t) / 0.16))
    n = 0.05 * S(t * 20) * k; lado = 0.42 * S(t * 2) * k
    esp = [(0.86 * k, 0), (1.02 * k, 0.03 * S(t * 2) * k), (0.98 * k, lado * 0.2), (0.62 * k, lado * 0.5), (0.22 * k - 0.10 * (1 - k) + n, lado)]
    J = (-0.012 * k, 0.004 * k)
    # Las manos se recogen contra el pecho, temblando un poco.
    ma = {L: tuple(a + (b - a) * k for a, b in zip(QUIETA[0][L], (0.300 + 0.006 * S(t * 10 + (L == 'I') * 0.3), 0.198, -1.1))) for L in 'DI'}
    pa = {L: (QUIETA[1][L][0] - 0.004 * k, Zp, 0) for L in 'DI'}
    cola = [(0.22 * S(t * 2 - 0.08 * i) * (i / 7), -0.03 * k) for i in range(TRAMOS_COLA)]
    return postura(J, esp, ma, pa, cola)
escribir('corre', 12, galope); escribir('anda', 18, paso); escribir('olfatea', 75, olfateo); escribir('alza', 90, alzada)
oarm.animation_data.action = None
for pb in oarm.pose.bones: pb.matrix_basis = M.Identity(4)

ruta = os.path.join(RAIZ, 'public', 'models', 'rata.glb')
bpy.ops.object.select_all(action='DESELECT'); rata.select_set(True); oarm.select_set(True)
bpy.ops.export_scene.gltf(filepath=ruta, export_format='GLB', use_selection=True, export_yup=True, export_animations=True,
                          export_animation_mode='ACTIONS', export_force_sampling=True, export_optimize_animation_size=True,
                          export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_lights=False, export_cameras=False)
print('EXPORTADO', os.path.getsize(ruta), 'bytes')

if '--vista' in ARGS:
    w = bpy.data.worlds.new('w'); esc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.6, 0.65, 0.72, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.7
    sol = bpy.data.lights.new('sol', 'SUN'); sol.energy = 3.2; os_ = bpy.data.objects.new('sol', sol); os_.rotation_euler = (0.7, 0.35, 0.4); bpy.context.collection.objects.link(os_)
    suelo = malla_de('suelo', [V((-3, -3, 0)), V((3, -3, 0)), V((3, 3, 0)), V((-3, 3, 0))], [(0, 1, 2, 3)])
    ms = bpy.data.materials.new('s'); ms.use_nodes = True; ms.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (0.45, 0.42, 0.37, 1); suelo.data.materials.append(ms)
    cam = bpy.data.cameras.new('c'); cam.lens = 60; oc = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(oc); esc.camera = oc
    esc.render.engine = 'CYCLES'; esc.cycles.samples = 8; esc.cycles.use_denoising = False
    esc.render.resolution_x, esc.render.resolution_y = 460, 320
    dv = os.path.join(RAIZ, 'vistas'); os.makedirs(dv, exist_ok=True)
    def mira (de, a):
        oc.location = de; oc.rotation_euler = (V(a) - V(de)).to_track_quat('-Z', 'Y').to_euler()
    for nombre, cuadros, pos in (('corre', (0, 2, 4, 6, 8, 10), (1.35, -0.25, 0.42)), ('anda', (0, 9), (1.35, -0.25, 0.42)), ('olfatea', (12, 40), (0.75, -1.15, 0.5)), ('alza', (6, 45), (0.75, -1.15, 0.5))):
        ac = bpy.data.actions[nombre]; oarm.animation_data.action = ac
        if hasattr(oarm.animation_data, 'action_slot') and ac.slots: oarm.animation_data.action_slot = ac.slots[0]
        mira(pos, (0, 0.05, 0.09))
        for c in cuadros:
            esc.frame_set(c); esc.render.filepath = os.path.join(dv, f'rata-{nombre}-{c:02d}.png'); bpy.ops.render.render(write_still=True)
