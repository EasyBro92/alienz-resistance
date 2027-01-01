# La torre alienígena que se revienta al ganar (01/01/2027).
#
# Isidro, dos veces: «siguen sin gustarme las torres que se destruyen». Eran piezas sueltas de
# código —un plato, una cúpula gris y una antena— y al caer solo se ladeaban y se apagaban.
# Ahora es una GARRA: cinco cuernos de quitina que salen de un nido de resina y se cierran
# alrededor de un corazón de energía. Y se rompe de verdad: cada cuerno viene partido en tres
# trozos que el juego va soltando mientras la tropa dispara (`src/entities/torre.js`).
#
#   blender -b -P herramientas/blender/torre_alien.py [-- --vista] [-- --rapido]
#
# Deja `public/models/torre-alien.glb`. Medidas en las unidades de la base de siempre: 17 de
# radio y 34 de alto (en el juego se encoge a una quinta parte; ver `escalaDeLaBase`).
#
# Cada pieza se hace DOS veces con la misma función: fina, con sus placas, estrías y poros, y
# basta, que es la que va al juego. De la fina se hornean a una textura el color, la sombra
# de los rincones y el relieve.

import bpy, math, os, sys
import numpy as np

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
RAPIDO = '--rapido' in ARGS
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
LADO = 1024
bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene
azar = np.random.default_rng(7)

# ==================================================================================
# RUIDO
# ==================================================================================
def _h (i):
    i = i.astype(np.int64)
    n = (i[..., 0] * 374761393 + i[..., 1] * 668265263 + i[..., 2] * 2147483647) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.0

def ruido (p):
    i = np.floor(p); f = p - i; f = f * f * (3 - 2 * f); s = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
                s = s + w * _h(i + np.array([a, b, c]))
    return s * 2 - 1

def fbm (p, n=4):
    s, k = 0, 1
    for _ in range(n): s = s + ruido(p) * k; p = p * 2.03 + 11.7; k *= 0.5
    return s

def celdas (p):
    """Lo lejos que está cada punto del borde de su celda (0 en el borde): placas irregulares."""
    i = np.floor(p); d1 = np.full(p.shape[:-1], 9.0); d2 = d1.copy()
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                q = i + np.array([a, b, c])
                o = np.stack([_h(q), _h(q + 57), _h(q + 131)], -1)
                d = np.linalg.norm(q + o - p, axis=-1)
                d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
    return d2 - d1

sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mez = lambda a, b, t: a * (1 - t[..., None]) + b * t[..., None]
def rgb (h): return np.array([((h >> s) & 255) / 255 for s in (16, 8, 0)]) ** 2.2

QUITINA, QUITINA2, MARFIL = rgb(0x3d6472), rgb(0x14242c), rgb(0xe6d6a8)
CARNE, CARNE2 = rgb(0xa04a66), rgb(0x4d2038)
RESINA, RESINA2 = rgb(0x56604a), rgb(0x1f2a22)
VAINA, VAINA2 = rgb(0x7fdc5a), rgb(0x5a2f5c)

# ==================================================================================
# LAS PIEZAS: cada una devuelve una rejilla de puntos y el color de cada uno
# ==================================================================================
def curva (pts, t):
    """Catmull por los puntos de control; `t` de 0 a 1."""
    P = np.array(pts, float); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); n = len(P) - 3
    u = np.clip(t, 0, 1) * n; k = np.minimum(u.astype(int), n - 1); f = (u - k)[:, None]
    a, b, c, d = P[k], P[k + 1], P[k + 2], P[k + 3]
    return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)

def marco (C, fuera):
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    L = np.cross(T, fuera); L /= np.linalg.norm(L, axis=1, keepdims=True)
    return T, L, np.cross(L, T)          # hacia delante, de lado, hacia fuera

N_GARRAS = 5
#          radio  alto  grueso
GARRA = [(8.2, -0.6, 3.5), (11.0, 5.0, 2.7), (12.6, 11.5, 2.25), (11.9, 18.5, 1.95), (8.9, 25.0, 1.55), (5.2, 29.8, 1.0), (1.9, 33.6, 0.1)]
CORTES = [0.0, 0.34, 0.68, 1.0]
GIRA = 0.42                              # lo que se retuercen de abajo arriba

def eje_garra (i, t):
    c = curva(GARRA, t); a = i / N_GARRAS * 2 * math.pi + 0.3 + GIRA * t ** 1.4
    C = np.stack([np.cos(a) * c[:, 0], np.sin(a) * c[:, 0], c[:, 1]], -1)
    return C, np.stack([np.cos(a), np.sin(a), 0 * a], -1), np.maximum(c[:, 2], 0.05)

def garra (i, t0, t1, nt, nf, fino):
    t = np.linspace(t0, t1, nt); C, fuera, r = eje_garra(i, t); T, L, F = marco(C, fuera)
    f = np.linspace(math.pi, 3 * math.pi, nf + 1)        # la costura, por dentro, que no se ve
    ce, se = np.cos(f), np.sin(f)        # 0: hacia fuera (el lomo); pi: hacia dentro
    lomo = np.clip(ce, 0, 1)
    R = r[:, None] * (1 + 0.28 * lomo[None] ** 6 - 0.10 * np.clip(-ce, 0, 1)[None] ** 2)
    P0 = C[:, None] + (F[:, None] * ce[None, :, None] + L[:, None] * (se[None, :, None] * 0.82)) * R[..., None]
    N = F[:, None] * ce[None, :, None] + L[:, None] * se[None, :, None]
    # Placas: cada una monta sobre la de arriba, como la cola de una langosta. El canto va en pico.
    q = t[:, None] * 13 - 0.35 * lomo[None] ** 2 + i * 0.37
    sierra = 1 - (q - np.floor(q))
    fuerza = 0.25 + 0.75 * sm(-0.35, 0.5, ce)[None]
    D = r[:, None] * (0.24 * (sierra ** 1.6 - 0.35)) * fuerza * sm(1.0, 0.86, t)[:, None]
    if fino:
        g = P0 * np.array([1, 1, 1])
        D = D + r[:, None] * (0.05 * fbm(g * 0.9) + 0.018 * fbm(g * 3.3)) - 0.05 * sm(0.12, 0.0, celdas(g * 1.5))
        D = D + r[:, None] * 0.03 * np.sin(f[None] * 17 + 3 * fbm(g * 0.5)) * sm(0.35, -0.2, ce)[None]
        D = D - 0.22 * r[:, None] * sm(0.10, 0.0, np.abs(ce + 1)[None] * 0.9)            # el surco de la vena
    P = P0 + N * D[..., None]
    k = 0.5 + 0.5 * fbm(P0 * 0.7)
    col = mez(QUITINA2, QUITINA, np.clip(k * 0.9 + 0.35 * sierra * fuerza, 0, 1))
    col = mez(col, CARNE2 * 0.5 + CARNE * 0.5, sm(-0.15, -0.75, ce)[None] * 0.85 * np.ones_like(k))
    col = mez(col, MARFIL, np.clip(sm(0.72, 0.98, t)[:, None] * 0.95 + 0.34 * sm(0.72, 1.0, lomo)[None] * sm(0.82, 1, sierra), 0, 1))
    col = col * (0.62 + 0.38 * sm(0.0, 0.18, sierra) + 0.1 * fbm(P0 * 4))[..., None]
    return P, col

def pincho (i, t0, fino):
    """Un espolón en el lomo, al acabar cada placa."""
    C0, fu, r0 = eje_garra(i, np.array([t0, t0 + 0.02])); T, L, F = marco(C0, fu); r = r0[0]; base = C0[0] + F[0] * r * 1.05
    k = 4 if fino else 1; t = np.linspace(0, 1, 3 * k + 1); f = np.linspace(0, 2 * math.pi, 5 * k + 1); largo = r * 1.25
    C = base + F[0] * (largo * t)[:, None] + T[0] * (largo * 0.75 * t ** 1.8)[:, None]; g = r * 0.32 * (1 - t) ** 0.8 + 0.01
    P = C[:, None] + (T[0] * np.cos(f)[None, :, None] * 1.3 + L[0] * np.sin(f)[None, :, None]) * g[:, None, None]
    return P, mez(QUITINA2 * 1.4, MARFIL, sm(0.1, 0.75, t)[:, None] * np.ones((1, len(f))))

def monton (nt, nf, fino):
    """El nido: un cráter de resina con cinco raíces gordas, una bajo cada garra."""
    s = np.linspace(0, 1, nt); a = np.linspace(0, 2 * math.pi, nf + 1)
    pr = curva([(17.2, -0.9, 0), (15.2, 0.5, 0), (11.6, 2.6, 0), (8.0, 5.3, 0), (5.9, 6.0, 0), (4.5, 5.0, 0), (3.6, 3.4, 0)], s)
    raiz = np.cos((a - 0.3) * N_GARRAS)[None] * 0.5 + 0.5
    falda = sm(0.62, 0.1, s)[:, None]
    ro = pr[:, 0][:, None] * (1 + 0.02 * np.sin(a * 11 + 2)[None] * falda) - falda * (1 - raiz ** 1.5) * 2.3
    y = pr[:, 1][:, None] + falda * raiz ** 2 * 1.3 - 0.35 * falda * (1 - raiz)
    P = np.stack([np.cos(a)[None] * ro, np.sin(a)[None] * ro, y], -1)
    N = np.stack([np.cos(a)[None] * 0.6 * np.ones_like(ro), np.sin(a)[None] * 0.6 * np.ones_like(ro), 0.8 * np.ones_like(ro)], -1)
    est = np.sin(a[None] * 46 + 5 * fbm(P * 0.22))
    D = 0.5 * fbm(P * 0.28)
    if fino: D = D + 0.16 * est * falda + 0.2 * fbm(P * 1.1) - 0.22 * sm(0.14, 0, celdas(P * 0.62))
    P = P + N * D[..., None]
    k = 0.5 + 0.5 * fbm(P * 0.5)
    col = mez(RESINA2, RESINA, np.clip(k + 0.22 * est, 0, 1))
    col = mez(col, CARNE2, sm(0.55, 0.95, s)[:, None] * 0.8 * np.ones_like(k))
    return P, col * (0.75 + 0.25 * fbm(P * 2.2))[..., None]

def raiz (a0, largo, grueso, nt, nf, fino, sem):
    """Las que se arrastran por el suelo desde el nido."""
    t = np.linspace(0, 1, nt); ro = 10 + largo * t; a = a0 + 0.35 * np.sin(t * 5 + sem) * t
    C = np.stack([np.cos(a) * ro, np.sin(a) * ro, 2.6 * (1 - t) ** 2.2 - 0.55 * t], -1)
    T, L, F = marco(C, np.tile([0, 0, 1.0], (nt, 1))); f = np.linspace(0, 2 * math.pi, nf + 1)
    r = grueso * (1 - t * 0.85)
    N = F[:, None] * np.cos(f)[None, :, None] + L[:, None] * np.sin(f)[None, :, None]
    P = C[:, None] + N * r[:, None, None]
    if fino: P = P + N * (r[:, None] * (0.14 * np.sin(t * 60)[:, None] + 0.25 * fbm(P * 1.3)))[..., None]
    k = 0.5 + 0.5 * fbm(P * 0.8)
    return P, mez(RESINA2, RESINA, np.clip(k, 0, 1)) * 0.9

def tendon (i, t0, alto, nt, nf, fino):
    """De cada garra al corazón: lo sujetan en el aire."""
    C0, fu, r0 = eje_garra(i, np.array([t0, t0 + 0.01])); A = C0[0]; d = A / np.linalg.norm(A[:2].tolist() + [0])
    B = np.array([d[0] * 2.3, d[1] * 2.3, alto]); M = (A + B) / 2 + np.array([0, 0, -2.0 if alto < 19 else 2.2])
    t = np.linspace(0, 1, nt); C = curva([A, M, B], t); T, L, F = marco(C, np.tile([0, 0, 1.0], (nt, 1)))
    f = np.linspace(0, 2 * math.pi, nf + 1); r = 0.34 + 0.6 * (np.abs(t - 0.5) * 2) ** 3
    N = F[:, None] * np.cos(f)[None, :, None] + L[:, None] * np.sin(f)[None, :, None]
    P = C[:, None] + N * r[:, None, None]
    if fino: P = P + N * (0.05 * np.sin(f[None] * 5 + t[:, None] * 14))[..., None]
    return P, mez(CARNE2, CARNE, np.clip(0.5 + 0.5 * np.sin(f[None] * 5 + t[:, None] * 14), 0, 1)) * 0.9

def vaina (a, ro, tam, nt, nf, fino, sem):
    """Huevos al pie del nido, con su boca en cruz."""
    s = np.linspace(0.0, 1, nt); f = np.linspace(0, 2 * math.pi, nf + 1)
    r = tam * np.sin(np.clip(s * 0.93 + 0.07, 0, 1) * math.pi) ** 0.75 * (1 - 0.22 * s); z = tam * (-0.35 + 2.15 * s)
    c = np.array([math.cos(a) * ro, math.sin(a) * ro, 0.9])
    ga = 1 + 0.05 * np.cos(f * 4)[None] * sm(0.5, 1, s)[:, None]
    P = np.stack([np.cos(f)[None] * r[:, None] * ga, np.sin(f)[None] * r[:, None] * ga, z[:, None] * np.ones_like(ga)], -1)
    N = P / np.maximum(np.linalg.norm(P - [0, 0, tam * 0.7], axis=-1, keepdims=True), 0.1)
    venas = np.abs(fbm(P * 1.3 + sem * 9))
    if fino: P = P + N * (0.10 * sm(0.16, 0.0, venas) - 0.12 * sm(0.14, 0, np.abs(np.sin(f * 2)))[None] * sm(0.72, 0.95, s)[:, None])[..., None] * tam
    P = P + [d * 0.25 * tam for d in (math.cos(a), math.sin(a), 0)] * s[:, None, None]
    col = mez(VAINA, VAINA2, np.clip(sm(0.22, 0.02, venas) * 0.8 + sm(0.45, 0.0, s)[:, None] * 0.9, 0, 1))
    return P + c, col

# ==================================================================================
# DE REJILLAS A MALLAS
# ==================================================================================
class Lote:
    def __init__ (s): s.v, s.c, s.f, s.uv, s.m, s.n = [], [], [], [], [], 0
    def mete (s, P, col, mat, isla, tapas=()):
        nt, nf = P.shape[:2]; i0 = s.n
        s.v.append(P.reshape(-1, 3)); s.c.append(np.broadcast_to(col, P.shape).reshape(-1, 3)); s.n += nt * nf
        u0, v0, uw, vh = isla
        for a in range(nt - 1):
            for b in range(nf - 1):
                s.f.append((i0 + a * nf + b, i0 + a * nf + b + 1, i0 + (a + 1) * nf + b + 1, i0 + (a + 1) * nf + b)); s.m.append(mat)
                s.uv.append([(u0 + uw * x / (nf - 1), v0 + vh * y / (nt - 1)) for x, y in ((b, a), (b + 1, a), (b + 1, a + 1), (b, a + 1))])
        for fila, arriba in tapas:                 # la carne que se ve al partirse
            c = P[fila, :-1].mean(0); anillo = c + (P[fila, :-1] - c) * 0.985; n = nf - 1
            s.v.append(np.vstack([anillo, c[None] + (0.25 if arriba else -0.25) * np.array([0, 0, 1])]))
            s.c.append(np.vstack([np.tile(CARNE2, (n, 1)), CARNE[None] * 1.3])); j = s.n; s.n += n + 1
            for b in range(n):
                t = (j + b, j + (b + 1) % n, j + n); s.f.append(t if arriba else t[::-1]); s.m.append(mat)
                an = lambda k: (TAPA[0] + TAPA[2] * (0.5 + 0.5 * math.cos(k / n * 2 * math.pi)), TAPA[1] + TAPA[3] * (0.5 + 0.5 * math.sin(k / n * 2 * math.pi)))
                q = [an(b), an(b + 1), (TAPA[0] + TAPA[2] / 2, TAPA[1] + TAPA[3] / 2)]; s.uv.append(q if arriba else q[::-1])
    def objeto (s, nombre, mats):
        me = bpy.data.meshes.new(nombre); me.from_pydata(np.vstack(s.v).tolist(), [], s.f); me.update()
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', s.m); me.polygons.foreach_set('use_smooth', [True] * len(s.f))
        ca = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); c = np.clip(np.vstack(s.c), 0, 1)
        ca.data.foreach_set('color', np.hstack([c, np.ones((len(c), 1))]).ravel())
        capa = me.uv_layers.new(name='uv'); capa.data.foreach_set('uv', np.array([p for q in s.uv for p in q]).ravel())
        o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o)
        # La costura de cada tubo, soldada: si no, la luz hace una raya a lo largo.
        import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.002); b.to_mesh(me); b.free(); me.update(); return o

# Dónde cae cada cosa en la textura (u, v, ancho, alto).
M_ = 0.006
TAPA = (0.90, 0.90, 0.09, 0.09)
isla_garra = lambda i, j: (M_ + i * 0.13, M_ + j * 0.235, 0.118, 0.223)
TROZOS = [f'garra{i}_{j}' for i in range(N_GARRAS) for j in range(3)]
NOMBRES = ['pie'] + TROZOS + ['tendones', 'vainas']

def todo (fino):
    L = Lote(); k = 5 if fino else 1
    # Las garras, en columnas; los tres trozos, uno encima de otro.
    for i in range(N_GARRAS):
        for j in range(3):
            P, c = garra(i, CORTES[j], CORTES[j + 1], (9 if j < 2 else 10) * k + 1, 12 * k, fino)
            L.mete(P, c, 1 + i * 3 + j, isla_garra(i, j), () if fino else ((((-1, True),) if j < 2 else ()) + (((0, False),) if j else ())))
        for n, t0 in enumerate((0.16, 0.27, 0.385, 0.50, 0.61, 0.72)):
            P, c = pincho(i, t0, fino); L.mete(P, c, 1 + i * 3 + (0 if t0 < CORTES[1] else 1 if t0 < CORTES[2] else 2), (0.755 + n * 0.022, 0.30 + i * 0.028, 0.019, 0.025))
    P, c = monton(10 * k + 1, 40 * k, fino); L.mete(P[:, ::-1], c[:, ::-1], 0, (M_, 0.715, 0.64, 0.275))
    for r in range(9):
        a = 0.3 + math.pi / N_GARRAS + r * 2 * math.pi / 9 + 0.2 * math.sin(r * 3.7)
        P, c = raiz(a, 7.2 + 1.6 * math.sin(r * 2.1), 0.95 + 0.25 * math.sin(r * 5), 7 * k + 1, 6 * k, fino, r); L.mete(P, c, 0, (0.665 + (r % 3) * 0.028, 0.30 + (r // 3) * 0.135, 0.024, 0.128))
    for i in range(N_GARRAS):
        for z, (t0, alto) in enumerate(((0.30, 16.4), (0.66, 21.2))):
            P, c = tendon(i, t0, alto, 8 * k + 1, 6 * k, fino); L.mete(P, c, NOMBRES.index('tendones'), (0.755 + i * 0.027, 0.45 + z * 0.125, 0.022, 0.118))
    for v in range(7):
        a = 0.3 + (v + 0.5) / 7 * 2 * math.pi; P, c = vaina(a + 0.16 * math.sin(v * 4), 12.6 + 1.2 * math.sin(v * 2.3), 1.35 + 0.4 * math.sin(v * 3.1 + 1), 9 * k + 1, 10 * k, fino, v)
        L.mete(P, c, NOMBRES.index('vainas'), (0.665 + (v % 3) * 0.108, M_ + (v // 3) * 0.097, 0.10, 0.09))
    return L

mats = [bpy.data.materials.new(n) for n in NOMBRES]
alto = todo(True).objeto('ALTO', mats[:1])
for p_ in alto.data.polygons: p_.material_index = 0
bajo = todo(False).objeto('BAJO', mats)
print('caras: fina', len(alto.data.polygons), 'para el juego', sum(len(p.vertices) - 2 for p in bajo.data.polygons))

# ==================================================================================
# EL HORNEADO
# ==================================================================================
esc.render.engine = 'CYCLES'; esc.cycles.samples = 8 if RAPIDO else 48; esc.cycles.use_denoising = False
esc.world = bpy.data.worlds.new('w')
mf = bpy.data.materials.new('fino'); mf.use_nodes = True; nt = mf.node_tree; nt.nodes.clear()
at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'col'; em = nt.nodes.new('ShaderNodeEmission'); sa = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(at.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs[0], sa.inputs[0]); alto.data.materials.clear(); alto.data.materials.append(mf)
def imagen (n, datos=False):
    im = bpy.data.images.new(n, LADO, LADO, float_buffer=True); im.colorspace_settings.name = 'Non-Color' if datos else 'sRGB'; return im
ims = {'EMIT': imagen('color'), 'NORMAL': imagen('normal', True), 'AO': imagen('ao', True)}
for m in mats:
    m.use_nodes = True
    n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.name = 'dst'
def hornea (tipo):
    for m in mats: m.node_tree.nodes['dst'].image = ims[tipo]; m.node_tree.nodes.active = m.node_tree.nodes['dst']
    bpy.ops.object.select_all(action='DESELECT'); alto.select_set(True); bajo.select_set(True); bpy.context.view_layer.objects.active = bajo
    bpy.ops.object.bake(type=tipo, use_selected_to_active=True, cage_extrusion=0.45, max_ray_distance=1.1, margin=5, use_clear=True)
    im = ims[tipo]; a = np.empty(LADO * LADO * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(LADO, LADO, 4)
# La sombra de los rincones, hasta cuatro unidades: lo que se mete entre garras y raíces.
esc.world.light_settings.distance = 4.0
color, normal, ao = hornea('EMIT')[..., :3], hornea('NORMAL')[..., :3], hornea('AO')[..., :1]
# Donde el rayo no encontró nada queda negro (los cantos de las islas): se rellena con lo de al lado.
def rellenar (a, vacio):
    a = a.copy(); hay = ~vacio
    for _ in range(40):
        suma = np.zeros_like(a); n = np.zeros(hay.shape)
        for eje, d in ((0, 1), (0, -1), (1, 1), (1, -1)): h = np.roll(hay, d, eje); suma += np.roll(a, d, eje) * h[..., None]; n += h
        nuevo = ~hay & (n > 0); a[nuevo] = suma[nuevo] / n[nuevo][:, None]; hay = hay | nuevo
    a[~hay] = a[hay].mean(0); return a
# Y donde el relieve mira hacia dentro (el rayo dio en el revés de otra pieza), lo mismo: eran
# las grietas negras del pie.
mal = normal[..., 2] < 0.62; normal = rellenar(normal, mal); ao = rellenar(ao, mal & (ao[..., 0] < 0.25))
falta = color.sum(-1) < 0.004; color, normal, ao = rellenar(color, falta), rellenar(normal, falta), rellenar(ao, falta | (ao[..., 0] < 0.01))
print('color medio', color.mean(), 'sombra media', ao.mean())
# (La imagen ya guarda el color como se ve, no como luz.)
color = np.clip(color * 1.12, 0, 1) * (0.5 + 0.5 * np.clip(ao, 0, 1) ** 0.6)
salida = os.path.join(RAIZ, 'vistas', 'torre'); os.makedirs(salida, exist_ok=True)
def guardar (arr, nombre, calidad):
    im = bpy.data.images.new(nombre, LADO, LADO); im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.concatenate([arr, np.ones((LADO, LADO, 1))], -1).astype(np.float32).ravel())
    im.filepath_raw = os.path.join(salida, nombre + '.png'); im.file_format = 'PNG'; im.save()
    im2 = bpy.data.images.load(im.filepath_raw); im2.colorspace_settings.name = 'sRGB' if nombre == 'color' else 'Non-Color'; return im2
ic, ino = guardar(color, 'color', 85), guardar(normal, 'normal', 85)

# ==================================================================================
# LAS PIEZAS PARA EL JUEGO
# ==================================================================================
def acabado (nombre, rug):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    a = t.nodes.new('ShaderNodeTexImage'); a.image = ic; t.links.new(a.outputs[0], b.inputs['Base Color'])
    n = t.nodes.new('ShaderNodeTexImage'); n.image = ino; nm = t.nodes.new('ShaderNodeNormalMap'); t.links.new(n.outputs[0], nm.inputs['Color']); t.links.new(nm.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = 0; return m
piel, piel_v = acabado('torre', 0.46), acabado('vaina', 0.3)
bpy.data.objects.remove(alto)
bpy.ops.object.select_all(action='DESELECT'); bajo.select_set(True); bpy.context.view_layer.objects.active = bajo
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='MATERIAL'); bpy.ops.object.mode_set(mode='OBJECT')
piezas = [o for o in bpy.data.objects if o.type == 'MESH']
for o in piezas:
    n = o.data.materials[o.data.polygons[0].material_index].name if len(o.data.materials) > 1 else o.data.materials[0].name
    o.data.materials.clear(); o.data.materials.append(piel_v if n == 'vainas' else piel); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons)); o.name = o.data.name = n
    o.data.color_attributes.remove(o.data.color_attributes['col'])
    # El origen de cada trozo, en su centro: es sobre lo que gira al caer.
    if n.startswith('garra'):
        v = np.array([x.co for x in o.data.vertices]); c = (v.min(0) + v.max(0)) / 2
        o.data.transform(__import__('mathutils').Matrix.Translation(-c)); o.location = c
# Las venas encendidas, en el surco de dentro de cada garra, una por trozo y con su mismo origen.
luz = bpy.data.materials.new('brillo-torre'); luz.use_nodes = True; luz.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (0.02, 0.9, 0.35, 1); luz.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 1
luz.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.02, 0.5, 0.2, 1)
for i in range(N_GARRAS):
    for j in range(3):
        t = np.linspace(CORTES[j] + 0.012, min(CORTES[j + 1] - 0.012, 0.93), 9); C, fu, r = eje_garra(i, t); T, L, F = marco(C, fu); f = np.linspace(0, 2 * math.pi, 6)
        g = r * 0.17; C = C - F * (r * 0.84)[:, None]
        P = C[:, None] + (F[:, None] * np.cos(f)[None, :, None] + L[:, None] * np.sin(f)[None, :, None] * 1.5) * g[:, None, None]
        l = Lote(); l.mete(P, np.ones(3), 0, (0, 0, 1, 1)); o = l.objeto(f'brillo-vena{i}_{j}', [luz]); ori = bpy.data.objects[f'garra{i}_{j}'].location
        o.data.transform(__import__('mathutils').Matrix.Translation(-ori)); o.location = ori
        o.data.color_attributes.remove(o.data.color_attributes['col'])
# El pozo del cráter.
me = bpy.data.meshes.new('brillo-pozo'); n = 24; me.from_pydata([(math.cos(k / n * 2 * math.pi) * 4.4, math.sin(k / n * 2 * math.pi) * 4.4, 4.5) for k in range(n)], [], [tuple(range(n))]); me.materials.append(luz)
bpy.context.collection.objects.link(bpy.data.objects.new('brillo-pozo', me))

ruta = os.path.join(RAIZ, 'public', 'models', 'torre-alien.glb')
bpy.ops.export_scene.gltf(filepath=ruta, export_format='GLB', export_image_format='WEBP', export_image_quality=84, export_yup=True, export_apply=True, export_tangents=False,
                          export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6, export_draco_position_quantization=13)
print('GLB torre-alien.glb', round(os.path.getsize(ruta) / 1024), 'KB')

if '--vista' in ARGS:
    nucleo = bpy.data.objects.new('nucleo', bpy.data.meshes.new('nucleo')); import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=3.4); bm.to_mesh(nucleo.data); nucleo.data.materials.append(luz); nucleo.location = (0, 0, 18.6); bpy.context.collection.objects.link(nucleo)
    luz.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 5
    sol = bpy.data.objects.new('sol', bpy.data.lights.new('sol', 'SUN')); sol.data.energy = 3.4; sol.data.angle = 0.03; sol.rotation_euler = (0.7, 0.35, 0.5); bpy.context.collection.objects.link(sol)
    esc.world.use_nodes = True; esc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.68, 0.85, 1); esc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.7
    bpy.ops.mesh.primitive_plane_add(size=200); s_ = bpy.data.materials.new('s'); s_.diffuse_color = (0.5, 0.45, 0.35, 1); bpy.context.object.data.materials.append(s_)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(cam); esc.camera = cam; cam.data.lens = 50
    from mathutils import Vector as V
    esc.cycles.samples = 24; esc.cycles.use_denoising = True; esc.render.resolution_x, esc.render.resolution_y = 620, 760; esc.view_settings.view_transform = 'Standard'
    for k, (p, m) in enumerate([((12, -78, 34), (0, 0, 15)), ((-30, -34, 12), (0, 0, 14))]):
        cam.location = p; cam.rotation_euler = (V(m) - V(p)).to_track_quat('-Z', 'Y').to_euler()
        esc.render.filepath = os.path.join(salida, f'vista{k}.png'); bpy.ops.render.render(write_still=True)
