# Lyon: el Pont Bonaparte, el Viejo Lyon y Fourvière (rehecho entero, 23/12/2026).
#   blender -b -P herramientas/blender/lugar_lyon.py              (entero)
#   blender -b -P herramientas/blender/lugar_lyon.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_lyon.py -- --reusar  (retocar la luz)
#
# Isidro: «Lyon el mapa es muy muy básico y poco realista, mejóralo totalmente». El de
# octubre era un muelle con cajas, una loma verde y una catedral de tres prismas.
#
# Ahora es Lyon de verdad: el plano sale de OpenStreetMap (© OpenStreetMap contributors,
# ODbL; `datos/lyon.mjs` lo pasa a metros del juego) y cada edificio, el río, las calles,
# el bosque de la colina y los árboles están en su sitio y con su planta. Se juega ENCIMA
# DEL PONT BONAPARTE mirando al oeste, que es la postal de la ciudad: el Saona a los dos
# lados, las casas de colores del muelle, el ábside de Saint-Jean a la derecha y, arriba,
# la basílica de Fourvière. De frente, la avenida Adolphe Max, que acaba en el funicular
# que baja de Fourvière.
#
# Se conserva lo que él eligió en octubre: el Saona, los alienz BAJANDO DE FOURVIÈRE, de
# día y llegada larga. Bajan por un conducto de resina que cae de la colina por encima de
# los tejados y se abre en una boca en mitad de la avenida.
#
# Ejes: +x es el norte (algo al este), -z el oeste. El puente va de z = 33 a z = -82.

import os, sys, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
H.EMPAQUE = 'estantes'
from vida import *
import autos
from mathutils.geometry import tessellate_polygon
from pista import pista_viva

SOL = (-0.5, 0.62, 0.6)                  # por la mañana, del sureste: da en las fachadas del muelle
iniciar('lyon', 1543, eje=(0.0, -40.0), encendidas=0.0, reflejo=(0.07, 0.12, 0.2))
DATOS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'datos', 'lyon.json'), encoding='utf8'))

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
def tex_rio ():
    Hh = W = 256
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    u, v = xx / W, yy / Hh
    b = np.zeros((Hh, W), np.float32)
    for fx, fy, f in ((1, 5, 0.0), (2, 9, 1.3), (3, 14, 2.1), (5, 8, 0.7)):
        b += np.sin(2 * np.pi * (u * fx + v * fy) + f + 0.9 * np.sin(2 * np.pi * (u * 3 - v * 2) + f))
    b = np.clip(b / 4, -1, 1)
    a = np.stack([0.17 + 0.03 * b, 0.27 + 0.045 * b, 0.235 + 0.045 * b], axis=-1)       # el Saona, verde botella
    return guardar('rio', a, 88)
def tex_bajos (nombre, piedra, tonos):
    """La planta baja de una casa del muelle: arcos de piedra con su tienda, su toldo y su portal."""
    a = lienzo(256, 1024, piedra) + ruido(256, 1024, 0.05)[..., None]
    yy, xx = np.mgrid[0:256, 0:1024]
    for y in range(0, 256, 32):
        a[y:y + 2] *= 0.86
    for c in range(8):
        cx = c * 128 + 64; med = 48 if c % 4 != 2 else 26
        arco = ((np.abs(xx - cx) < med) & (yy > 84)) | (((xx - cx) / med) ** 2 + ((yy - 84) / (med * 0.8)) ** 2 < 1)
        borde = ((np.abs(xx - cx) < med + 8) & (yy > 84)) | (((xx - cx) / (med + 8)) ** 2 + ((yy - 84) / (med * 0.8 + 8)) ** 2 < 1)
        a[borde] *= 1.1; a[arco] = (0.09, 0.09, 0.1)
        col = np.array(tonos[c % len(tonos)])
        if med < 30:                                                             # el portal
            puerta = arco & (yy > 96) & (np.abs(xx - cx) < med - 4)
            a[puerta] = col * 0.8; a[puerta & (np.abs(xx - cx) < 2)] *= 0.4
            continue
        m = arco & (yy > 100) & (np.abs(xx - cx) < med - 5)
        a[m] = col
        vid = arco & (yy > 124) & (yy < 226) & (np.abs(xx - cx) < med - 9)
        g = np.linspace(0.62, 0.2, 256)[:, None, None] * np.array((0.8, 0.72, 0.55))
        a[vid] = np.broadcast_to(g, a.shape)[vid]
        for k in range(5):                                                       # lo del escaparate
            x0 = cx - med + 14 + k * 15
            a[196 - 8 * (k % 3):224, x0:x0 + 9] = np.array(tonos[(k + c) % len(tonos)]) * 1.2
        a[104:118, cx - med + 12:cx + med - 12] = col * 1.5
        a[108:114, cx - med + 22:cx + med - 22] = (0.9, 0.86, 0.72)              # el rótulo
        a[124:226, cx - 2:cx + 2] = col * 0.6
    a[242:] *= 0.72
    return guardar(nombre, a)
def tex_gotico ():
    """Muro de Saint-Jean: sillar claro con dos lancetas de tracería por vano de 8 m."""
    a = H.foto('sandstone_blocks_08', 512, 0xcfc2a8, 0.7).copy()
    yy, xx = np.mgrid[0:512, 0:512]
    for cx in (160, 352):
        for k, tono in ((46, 0.78), (38, 1.12), (32, 0.0)):
            m = ((np.abs(xx - cx) < k) & (yy > 170) & (yy < 440)) | ((np.abs(xx - cx) / k + ((170 - yy).clip(0) / (k * 1.9)) ** 1.6 < 1) & (yy <= 170) & (yy > 60))
            if tono: a[m] = np.clip(a[m] * tono, 0, 1)
            else:
                n = ruido(512, 512, 0.5)[..., None]
                a[m] = (np.array((0.09, 0.12, 0.17)) + n * np.array((0.10, 0.07, 0.14)))[m]
        a[60:440, cx - 3:cx + 3] = np.where(((np.abs(xx - cx) < 3) & (yy > 110) & (yy < 440))[60:440, cx - 3:cx + 3, None], (0.7, 0.65, 0.55), a[60:440, cx - 3:cx + 3])
        for y in range(200, 440, 48): a[y:y + 3, cx - 31:cx + 31] *= 0.6
    return guardar('gotico', a)
def tex_fourviere ():
    """La basílica: mármol blanco, fajas, columnas adosadas y ventanas de arco."""
    a = H.foto('sandstone_blocks_08', 512, 0xe9e4d8, 0.45).copy()
    yy, xx = np.mgrid[0:512, 0:512]
    for c in range(4):
        cx = c * 128 + 64
        m = ((np.abs(xx - cx) < 26) & (yy > 190) & (yy < 380)) | ((xx - cx) ** 2 + (yy - 190) ** 2 < 26 ** 2)
        b = ((np.abs(xx - cx) < 36) & (yy > 190) & (yy < 384)) | ((xx - cx) ** 2 + (yy - 190) ** 2 < 36 ** 2)
        a[b] *= 0.86; a[m] = (0.13, 0.17, 0.23)
        a[60:420, c * 128 - 0:c * 128 + 9] = np.array((0.97, 0.95, 0.9)); a[60:420, c * 128 + 9:c * 128 + 13] *= 0.7
    for y in (40, 64, 420, 440): a[y:y + 7] *= 0.78
    for x in range(0, 512, 32): a[44:62, x + 5:x + 22] *= 0.72                    # el friso
    return guardar('fourviere', a)
def tex_calle ():
    """Asfalto claro de ciudad con sus juntas; se repite cada 8 m."""
    a = H.foto('asphalt_02', 512, 0xaaa69e, 0.6).copy()
    return guardar('calle', a)

SILLAR = material('sillar', de_polyhaven('sandstone_blocks_08', 512, 0xd8ccb4), rug=0.9)
SILLAR_RIO = material('sillar-rio', de_polyhaven('castle_wall_varriation', 512, 0xa79f90), rug=0.95)
PIEDRA = material('piedra', color=(0.62, 0.58, 0.49), rug=0.85)
PIEDRA_2 = material('piedra-2', color=(0.5, 0.46, 0.38), rug=0.85)
BLANCA = material('piedra-blanca', color=(0.78, 0.75, 0.68), rug=0.8)
GOTICO = material('gotico', tex_gotico(), rug=0.9)
FOURV = material('fourviere', tex_fourviere(), rug=0.8)
SUELO = material('suelo-ciudad', de_polyhaven('pavement_02', 512, 0xb0a898), rug=0.95)
MONTE = material('monte', de_polyhaven('leafy_grass', 512, 0x55692f), rug=1.0)
JARDIN = material('jardin', de_polyhaven('leafy_grass', 512, 0x6f8a3f), rug=1.0)
CALLE = material('calle', tex_calle(), rug=0.95)                      # después del suelo: va encima
MUELLE = material('muelle-bajo', de_polyhaven('cobblestone_floor_04', 512, 0xa89e8c), rug=0.95)
RIO = material('rio', tex_rio(), rug=0.1)
TEJAS = [material(f'teja-{i}', de_polyhaven('ceramic_roof_01', 512, c, contraste=0.95), rug=0.95) for i, c in enumerate((0x9c6a52, 0xa87a62, 0x8a6250))]
PIZARRA = material('pizarra', color=(0.13, 0.145, 0.165), rug=0.6)
ACERO = material('acero', color=(0.2, 0.23, 0.24), rug=0.5)
TORRE_METAL = material('torre-metal', color=(0.36, 0.36, 0.36), rug=0.5)
ORO = material('oro', color=(0.85, 0.52, 0.1), rug=0.3)
HUECO = material('hueco', color=(0.02, 0.022, 0.028))
FAROLA = material('brillo-farola', color=(1.0, 0.86, 0.6), emite=1.2)
RAYA = material('raya', color=(0.8, 0.8, 0.77), rug=0.9)
FORJA = material('forja', color=(0.035, 0.05, 0.045), rug=0.6)
# Los colores del Viejo Lyon: ocres, rosas, terracotas y algún crema, con sus postigos.
F_VIEJO = [material(f'f-viejo-{i}', tex_postigos(f'viejo-{i}', b, p)) for i, (b, p) in enumerate([
    ((0.86, 0.62, 0.52), (0.42, 0.36, 0.32)), ((0.88, 0.70, 0.45), (0.34, 0.42, 0.38)), ((0.91, 0.81, 0.58), (0.55, 0.5, 0.42)),
    ((0.82, 0.50, 0.36), (0.62, 0.6, 0.55)), ((0.84, 0.74, 0.62), (0.32, 0.4, 0.48)), ((0.78, 0.44, 0.38), (0.36, 0.34, 0.32)), ((0.90, 0.76, 0.66), (0.4, 0.46, 0.4))])]
F_PRESQU = [material(f'f-presqu-{i}', tex_crema(f'presqu-{i}', c, balcon=0.8)) for i, c in enumerate([(0.86, 0.81, 0.70), (0.80, 0.74, 0.64), (0.90, 0.85, 0.76)])]
LISOS = [material(f'liso-{i}', color=c, rug=0.9) for i, c in enumerate([(0.58, 0.33, 0.24), (0.62, 0.42, 0.19), (0.66, 0.55, 0.32), (0.55, 0.46, 0.35)])]
BAJOS = [material(f'bajos-{i}', tex_bajos(f'bajos-{i}', p, t)) for i, (p, t) in enumerate([
    ((0.80, 0.73, 0.60), [(0.45, 0.08, 0.07), (0.08, 0.2, 0.16), (0.3, 0.17, 0.08), (0.07, 0.14, 0.26)]),
    ((0.74, 0.69, 0.60), [(0.12, 0.12, 0.13), (0.5, 0.3, 0.08), (0.08, 0.24, 0.26), (0.38, 0.09, 0.14)])])]
RESINA = material('quitina', de_polyhaven('rock_face_03', 512, 0x3a4438, contraste=1.1), rug=0.5)
DIENTE = material('diente', color=(0.55, 0.52, 0.38), rug=0.5)
VERDE = material('brillo-alien', color=(0.2, 1.0, 0.45), emite=2.2)
DENTRO = material('boca-dentro', color=(0.012, 0.05, 0.03))
VAHO = material('boca-suelo', color=(0.03, 0.22, 0.10))
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.86, 0.90, 0.93)), (0.07, (0.76, 0.86, 0.95)), (0.25, (0.50, 0.70, 0.93)), (0.6, (0.28, 0.52, 0.86)), (1.0, (0.16, 0.37, 0.75))],
    (SOL[0], SOL[2]), 0.5, (0.25, 0.22, 0.15), ((1.0, 1.0, 1.0), (0.9, 0.93, 0.98)), cuanta_nube=0.3), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. EL TERRENO: LAS DOS ORILLAS Y LA COLINA
# ==================================================================================
Z_ESTE, Z_OESTE = 33.0, -82.0            # las puntas del puente
W, CALZ = 11.0, 7.1                      # medio puente, y media calzada
RIO_Y, BAJO_Y = -7.4, -5.6               # el agua y los muelles bajos
OESTE = [(-2200, -900), (-1200, -430), (-650, -225), (-400, -157), (-200, -112), (-20, -76), (110, -75), (118, -66), (200, -66), (300, -82), (400, -103), (600, -180), (1000, -420), (1700, -1000)]
ESTE = [(-2200, -760), (-1200, -300), (-650, -120), (-400, -66), (-250, -30), (-20, 34), (60, 47), (180, 65), (280, 60), (400, 30), (600, -50), (1000, -280), (1700, -860)]
zO = lambda x: float(np.interp(x, [p[0] for p in OESTE], [p[1] for p in OESTE]))
zE = lambda x: float(np.interp(x, [p[0] for p in ESTE], [p[1] for p in ESTE]))
PIE = [(-1500, -420), (-650, -330), (-400, -262), (-100, -236), (150, -272), (320, -318), (600, -400), (1500, -900)]
CIMA = [(-1500, -800), (-650, -600), (-400, -540), (0, -505), (140, -520), (320, -610), (600, -700), (1500, -1300)]
ALTA = [(-1500, 60), (-650, 92), (-300, 108), (110, 121), (320, 112), (600, 92), (1500, 50)]
def alto (x, z):
    """La colina: del pie (la calle Saint-Jean) a la cima (la explanada de la basílica)."""
    f = lambda t: float(np.interp(x, [p[0] for p in t], [p[1] for p in t]))
    p, c, h = f(PIE), f(CIMA), f(ALTA)
    k = min(1.0, max(0.0, (p - z) / (p - c)))
    s = k ** 1.15 * (1 - 0.22 * (1 - k)) if k < 1 else 1.0
    return h * s + (3.0 * (vn(x * 0.03, z * 0.03) - 0.5) * math.sin(math.pi * k) if 0 < k < 1 else 0.0)

def dentro_de (p, x, z):
    d, j = False, len(p) - 1
    for i in range(len(p)):
        (xi, zi), (xj, zj) = p[i], p[j]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi) + xi: d = not d
        j = i
    return d
caja_de = lambda p: (min(q[0] for q in p), max(q[0] for q in p), min(q[1] for q in p), max(q[1] for q in p))
BOSQUES = [(caja_de(p), p) for p in DATOS['bosque'] + DATOS['hierba'] if len(p) > 2]
def en_bosque (x, z):
    return any(a <= x <= b and c <= z <= d and dentro_de(p, x, z) for (a, b, c, d), p in BOSQUES)

config_suelo(-2200, 1700, -2300, 1500, (-330, 330), (-560, 220), pesos=(0.12, 0.76, 0.12))
def tierra (grupo, xs, zs, orilla, signo):
    """El suelo de una ribera, en cuadros recortados por el canto del muelle."""
    for x0, x1 in zip(xs, xs[1:]):
        a, b = orilla(x0), orilla(x1)
        for z0, z1 in zip(zs, zs[1:]):                         # z0 < z1
            q = [(x0, z1), (x1, z1), (x1, z0), (x0, z0)]
            sale = []
            f = lambda p: signo * (p[1] - (a + (b - a) * (p[0] - x0) / (x1 - x0)))
            for i in range(4):
                p, s = q[i], q[(i + 1) % 4]
                fp, fs = f(p), f(s)
                if fp >= 0: sale.append(p)
                if (fp > 0) != (fs > 0) and abs(fp - fs) > 1e-6:
                    t = fp / (fp - fs); sale.append((p[0] + (s[0] - p[0]) * t, p[1] + (s[1] - p[1]) * t))
            limpio = [p for i, p in enumerate(sale) if math.hypot(p[0] - sale[i - 1][0], p[1] - sale[i - 1][1]) > 0.02]
            if len(limpio) < 3: continue
            mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
            mat = MONTE if en_bosque(mx, mz) else JARDIN if alto(mx, mz) > 1.5 else SUELO
            cara(grupo, mat, [P(x, z, alto(x, z) - 0.05) for x, z in limpio], hacia=ARRIBA, baldosa=9.0)
xs = pasos((-2200, -330, 180), (-330, 330, 15), (330, 1700, 150))
tierra('G', xs, pasos((-2300, -760, 150), (-760, -560, 25), (-560, -220, 15), (-220, 0, 20)), zO, -1)
tierra('G', xs, pasos((-900, 0, 60), (0, 220, 22), (220, 1500, 140)), zE, 1)
# Los muros de los muelles, los muelles bajos y el agua.
MUELLE_BAJO = 7.5
def ribera (linea, orilla, signo):
    xx = sorted(set(pasos((-2200, -400, 90), (-400, 400, 12), (400, 1700, 90))) | {-W, W})
    for a, b in zip(xx, xx[1:]):
        puente = a >= -W and b <= W                     # ahí el pretil se abre: entra el puente
        g = 'EV' if -80 < (a + b) / 2 < 80 else 'T'
        za, zb = orilla(a), orilla(b)
        d = V((0, signo, 0)); n = -signo * MUELLE_BAJO
        cara(g, SILLAR_RIO, [P(a, za, BAJO_Y), P(b, zb, BAJO_Y), P(b, zb, -0.12 if puente else 0.9), P(a, za, -0.12 if puente else 0.9)], hacia=d, baldosa=5.0)
        if not puente: cara(g, PIEDRA, [P(a, za, 0.9), P(b, zb, 0.9), P(b, zb + signo * 0.5, 0.9), P(a, za + signo * 0.5, 0.9)], hacia=ARRIBA)
        if not puente: cara(g, SILLAR_RIO, [P(a, za + signo * 0.5, 0.9), P(b, zb + signo * 0.5, 0.9), P(b, zb + signo * 0.5, 0), P(a, za + signo * 0.5, 0)], hacia=-d, baldosa=5.0)
        cara(g, MUELLE, [P(a, za, BAJO_Y), P(b, zb, BAJO_Y), P(b, zb + n, BAJO_Y), P(a, za + n, BAJO_Y)], hacia=ARRIBA, baldosa=4.0)
        cara(g, SILLAR_RIO, [P(a, za + n, RIO_Y - 1), P(b, zb + n, RIO_Y - 1), P(b, zb + n, BAJO_Y), P(a, za + n, BAJO_Y)], hacia=d, baldosa=5.0)
ribera(OESTE, zO, -1); ribera(ESTE, zE, 1)
xx = pasos((-2200, -400, 200), (-400, 400, 40), (400, 1700, 200))
for a, b in zip(xx, xx[1:]):
    g = 'EP' if -170 < (a + b) / 2 < 170 else 'CP'
    q = [(a, zE(a) + 1), (b, zE(b) + 1), (b, zO(b) - 1), (a, zO(a) - 1)]
    cara(g, RIO, [P(x, z, RIO_Y) for x, z in q], uvs=[(x / 24, z / 24) for x, z in q], hacia=ARRIBA)
# Las calles: cintas de asfalto encima, con sus esquinas a inglete.
def cinta (grupo, mat, p, w, y, baldosa=8.0):
    n = len(p); lados = []
    for i in range(n):
        a, b = p[max(0, i - 1)], p[min(n - 1, i + 1)]
        l = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        nx, nz = -(b[1] - a[1]) / l * w / 2, (b[0] - a[0]) / l * w / 2
        lados.append(((p[i][0] + nx, p[i][1] + nz), (p[i][0] - nx, p[i][1] - nz)))
    for (a, b), (c, d) in zip(lados, lados[1:]):
        cara(grupo, mat, [P(x, z, alto(x, z) + y) for x, z in (a, b, d, c)], hacia=ARRIBA, baldosa=baldosa)
def trocea (p, paso):
    out = [p[0]]
    for a, b in zip(p, p[1:]):
        k = max(1, math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / paso))
        out += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(1, k + 1)]
    return out
for c in DATOS['calles']:
    p = [q for q in c['p']]
    if all(abs(x) < 14 and Z_OESTE - 2 < z < Z_ESTE + 2 for x, z in p): continue      # el propio puente
    # En la avenida y el cruce del muelle el suelo es la pista pintada: ahí no se echa asfalto.
    p, tramo = trocea(p, 5 if min(abs(x) for x, _ in p) < 40 and max(z for _, z in p) > -230 else 14), []
    for q in p + [None]:
        if q and not (abs(q[0]) < 11 + c['w'] * 0.3 and -160 < q[1] < 40): tramo.append(q); continue
        if len(tramo) > 1: cinta('G', CALLE, tramo, c['w'] * 1.15, 0.05)
        tramo = []

# ==================================================================================
# 3. LOS EDIFICIOS, CADA UNO CON SU PLANTA
# ==================================================================================
def signo_de (p):
    return 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) > 0 else -1
def corrida (p, t):
    """La planta metida (t > 0) o sacada (t < 0) `t` metros, arista a arista."""
    s = signo_de(p); n = len(p); out = []
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        l1, l2 = math.hypot(b[0] - a[0], b[1] - a[1]) or 1, math.hypot(c[0] - b[0], c[1] - b[1]) or 1
        n1 = (-(b[1] - a[1]) / l1 * s, (b[0] - a[0]) / l1 * s); n2 = (-(c[1] - b[1]) / l2 * s, (c[0] - b[0]) / l2 * s)
        mx, mz = n1[0] + n2[0], n1[1] + n2[1]; m = max(0.35, (mx * mx + mz * mz) / 2)
        out.append((b[0] + mx / m * t, b[1] + mz / m * t))
    return out
def muros (grupo, mat, p, y0, y1, liso=None, vano=3.0, planta=3.0, vueltas=4, v0=0.0, alto_v=None, piso=None):
    s = signo_de(p); u = random.randint(0, 3) / 4
    for a, b in zip(p, p[1:] + p[:1]):
        l = math.hypot(b[0] - a[0], b[1] - a[1])
        if l < 0.05: continue
        d = V(((b[1] - a[1]) * s, (b[0] - a[0]) * s, 0))
        # `piso`: el muro arranca del terreno (enterrado, la luz por vértice sale negra).
        q = [P(*a, piso(*a) if piso else y0), P(*b, piso(*b) if piso else y0), P(*b, y1), P(*a, y1)]
        if liso and l < 2.2: cara(grupo, liso, q, hacia=d); continue
        n = max(1, round(l / vano)) / vueltas
        v = alto_v if alto_v else (y1 - y0) / planta / 4
        if isinstance(mat, list):                          # un bloque son varias casas: cada una, su color
            trozos = max(1, round(l / 12)); k0 = random.randrange(len(mat))
            for i in range(trozos):
                f0, f1 = i / trozos, (i + 1) / trozos; m_ = max(1, round(l / trozos / vano)) / vueltas
                e0, e1 = [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f) for f in (f0, f1)]
                cara(grupo, mat[(k0 + i * 3) % len(mat)], [P(*e0, y0), P(*e1, y0), P(*e1, y1), P(*e0, y1)], uvs=[(u, v0), (u + m_, v0), (u + m_, v0 + v), (u, v0 + v)], hacia=d)
            continue
        cara(grupo, mat, q, uvs=[(u, v0), (u + n, v0), (u + n, v0 + v), (u, v0 + v)], hacia=d)
def cubierta (grupo, mat, p, y, area, alero=0.45, pend=0.52, tapa=None):
    per = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(p, p[1:] + p[:1]))
    t = min(6.5, 0.9 * area / per)
    # En una planta con patios el alero de dentro se cruza consigo mismo y sale un tejado
    # negro: se mete menos hasta que cada lado siga mirando hacia donde miraba.
    def vale (q):
        return all((q[(i + 1) % len(p)][0] - q[i][0]) * (p[(i + 1) % len(p)][0] - p[i][0]) + (q[(i + 1) % len(p)][1] - q[i][1]) * (p[(i + 1) % len(p)][1] - p[i][1]) > 0 for i in range(len(p)))
    while t > 0.4 and not vale(corrida(p, t)): t *= 0.75
    fuera, arriba = corrida(p, -alero), corrida(p, t)
    for i in range(len(p)):
        j = (i + 1) % len(p)
        ca = y - 0.12 if alero > 0.3 else y
        q = [P(*fuera[i], ca), P(*fuera[j], ca), P(*arriba[j], y + t * pend), P(*arriba[i], y + t * pend)]
        l = math.hypot(p[j][0] - p[i][0], p[j][1] - p[i][1]) / 4
        cara(grupo, mat, q, uvs=[(0, 0), (l, 0), (l, t / 4), (0, t / 4)], hacia=ARRIBA)
        if alero > 0.3 and grupo != 'T':
            cara(grupo, PIEDRA_2, [P(*p[i], y - 0.3), P(*p[j], y - 0.3), P(*fuera[j], y - 0.12), P(*fuera[i], y - 0.12)], hacia=ABAJO)
    techo = [P(*q, y + t * pend) for q in arriba]
    if len(techo) > 6:                                   # con entrantes, a triángulos: de una pieza sale negro
        for tri in tessellate_polygon([techo]):
            q = [techo[i] for i in tri]
            if (q[1] - q[0]).cross(q[2] - q[0]).length > 0.02: cara(grupo, tapa or mat, q, hacia=ARRIBA, baldosa=5.0)
    else: cara(grupo, tapa or mat, techo, hacia=ARRIBA, baldosa=5.0)
    return t * pend
MONUMENTOS = {}
n_ed = {'E': 0, 'C': 0, 'T': 0}
for e in DATOS['edificios']:
    p, area = [tuple(q) for q in e['p']], e['a']
    cx, cz = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
    if e.get('q') and 'Vieux Lyon' not in e['q']:
        MONUMENTOS.setdefault(e['q'].split()[0] + ('-' + e['q'].split()[-1]), []).append(p); continue
    # Lo que cae dentro de un monumento (sus capillas y torres) lo hace el monumento.
    if (62 < cx < 124 and -212 < cz < -112 and area < 700) or (180 < cx < 285 and -214 < cz < -132) or (78 < cx < 140 and -625 < cz < -535 and area < 900): continue
    if abs(cx) < 13 and -76 < cz < 40: continue
    if z_rio := (zO(cx) - 3 < cz < zE(cx) + 3): continue
    oeste = cz < zO(cx)
    base = min(alto(*q) for q in p)
    lejos = math.hypot(cx, cz + 60)
    g = 'E' if (oeste and abs(cx) < 95 and cz > -330) else 'C' if lejos < 300 and cz > -300 else 'T'
    n = e['n']
    azar = random.random()
    if not n:
        if area < 60: n = 2
        elif not oeste: n = (5, 6, 6, 7)[int(azar * 4)]
        elif cz > -300: n = (4, 5, 5, 6)[int(azar * 4)]
        else: n = (2, 3, 3, 4)[int(azar * 4)]
    h = n * 3.0
    viejo = oeste
    k = int(random.random() * 7)
    mat = F_VIEJO[k] if viejo else F_PRESQU[k % 3]
    y0 = base
    if g != 'T' and base < 6 and area > 60:                              # la planta baja, con sus tiendas
        muros(g, BAJOS[k % 2], p, base, base + 4.0, PIEDRA_2, vano=4.0, vueltas=8, alto_v=1.0)
        y0 = base + 4.0
        if g == 'E':
            f = corrida(p, -0.16)
            muros(g, PIEDRA, f, y0 - 0.12, y0 + 0.2)
            cara(g, PIEDRA, [P(*q, y0 + 0.2) for q in f], hacia=ARRIBA)
    else:
        y0 = base - 2.0
    y1 = base + h + (1.0 if y0 > base else 0)
    muros(g, (F_VIEJO if viejo else F_PRESQU) if g != 'T' and area > 260 else mat, p, y0, y1, LISOS[k % 4], v0=0.0, piso=(lambda x, z: min(alto(x, z) + 0.05, y1 - 1)) if g == 'T' else None)
    lados = len(p)
    sube = cubierta(g, (PIZARRA if not viejo and azar < 0.55 else TEJAS[k % 3]), p, y1, area, alero=0.45 if g != 'T' else 0.0)
    if g != 'T' and area > 50:                                           # las chimeneas de ladrillo, anchas, tan de aquí
        for _ in range(1 + (area > 180) + (area > 400)):
            i = random.randrange(lados); q = corrida(p, 1.6)[i]
            if not dentro_de(p, *q): continue
            gx = math.atan2(-(p[(i + 1) % lados][1] - p[i][1]), p[(i + 1) % lados][0] - p[i][0])
            cubo('EV' if g == 'E' else 'T', LISOS[(k + 1) % 4], P(*q, y1 + sube * 0.5 + 0.7), (random.uniform(1.4, 3.0), 0.55, sube + 1.6), gx)
            for s in (-0.4, 0.1, 0.5):
                cubo('EV' if g == 'E' else 'T', LISOS[0], P(q[0] + s * math.cos(gx), q[1] - s * math.sin(gx), y1 + sube + 1.65), (0.26, 0.26, 0.45), gx)
    n_ed[g] += 1
print('EDIFICIOS', n_ed, 'MONUMENTOS', {k: len(v) for k, v in MONUMENTOS.items()})

# ==================================================================================
# 4. LOS MONUMENTOS
# ==================================================================================
def local (cx, cz, giro, y=0.0):
    c, s = math.cos(giro), math.sin(giro)
    return lambda a, b, h=0.0: P(cx + a * c + b * s, cz - a * s + b * c, y + h)
def cajon (grupo, mat, q, a0, a1, b0, b1, h0, h1, techo=None, vano=4.0, v=None, tapa=True):
    e = [(a0, b1), (a1, b1), (a1, b0), (a0, b0)]; c = q((a0 + a1) / 2, (b0 + b1) / 2, (h0 + h1) / 2)
    for (a, b), (d, f) in zip(e, e[1:] + e[:1]):
        l = math.hypot(d - a, f - b); pts = [q(a, b, h0), q(d, f, h0), q(d, f, h1), q(a, b, h1)]
        n = max(1, round(l / vano)) / 2
        cara(grupo, mat, pts, uvs=[(0, 0), (n, 0), (n, v or 1), (0, v or 1)], hacia=(pts[0] + pts[2]) / 2 - c)
    if tapa: cara(grupo, techo or mat, [q(*k, h1) for k in e], hacia=ARRIBA, baldosa=5.0)
def dos_aguas (grupo, mat, q, a0, a1, b0, b1, h, sube, muro=None):
    """Cumbrera a lo largo de b."""
    m = (a0 + a1) / 2
    for a, d in ((a0, -1), (a1, 1)):
        cara(grupo, mat, [q(a, b0, h), q(a, b1, h), q(m, b1, h + sube), q(m, b0, h + sube)], hacia=ARRIBA, baldosa=5.0)
    for b in (b0, b1):
        c = q(m, (b0 + b1) / 2, h)
        pts = [q(a0, b, h), q(a1, b, h), q(m, b, h + sube)]
        cara(grupo, muro or PIEDRA, pts, hacia=pts[2] - c, baldosa=8.0)

# --- la catedral de Saint-Jean: el ábside al río, cuatro torres y arbotantes ---
CJ = local(95.5, -165.0, 0.03)
cajon('C', GOTICO, CJ, -7.5, 7.5, -36, 30, 0, 29, techo=TEJAS[0], vano=8, v=2.0)
dos_aguas('C', TEJAS[0], CJ, -8.3, 8.3, -36, 30, 28.8, 9.5, SILLAR)
for s in (-1, 1):
    cajon('C', GOTICO, CJ, *sorted((s * 7.5, s * 16)), -36, 14, 0, 14, techo=TEJAS[1], vano=8)
    for b in range(-32, 14, 8):                                            # contrafuertes, pináculos y arbotantes
        cajon('C', SILLAR, CJ, *sorted((s * 16, s * 18)), b - 0.7, b + 0.7, 0, 18, vano=8)
        cara('T', PIEDRA, [CJ(s * 17.6, b - 0.4, 17.2), CJ(s * 17.6, b + 0.4, 17.2), CJ(s * 7.6, b + 0.4, 25.5), CJ(s * 7.6, b - 0.4, 25.5)], hacia=ARRIBA)
        cara('T', PIEDRA_2, [CJ(s * 17.6, b - 0.4, 15.6), CJ(s * 17.6, b + 0.4, 15.6), CJ(s * 7.6, b + 0.4, 24.4), CJ(s * 7.6, b - 0.4, 24.4)], hacia=ABAJO)
        torno('T', PIEDRA, M.Translation(CJ(s * 17, b, 18)), [(0.8, 0), (0.7, 1.2), (0.0, 4.2)], lados=6, tapas=(False, False))
    cajon('C', GOTICO, CJ, *sorted((s * 7.5, s * 21)), 14, 26, 0, 27, techo=TEJAS[1], vano=8, v=2)       # el crucero
    for b0, h in ((15.0, 44.0), (-44.0, 44.0)):                                                              # las cuatro torres
        a0, a1 = sorted((s * 9.5, s * 19.5)); 
        cajon('C', GOTICO, CJ, a0, a1, b0, b0 + 10, 0, h, techo=PIEDRA_2, vano=8, v=3.0)
        for a in (a0, a1):
            for b in (b0, b0 + 10):
                cajon('C', SILLAR, CJ, a - 0.9, a + 0.9, b - 0.9, b + 0.9, 0, h + 1.2, vano=8)
                torno('T', PIEDRA, M.Translation(CJ(a, b, h + 1.2)), [(0.9, 0), (0.8, 1.0), (0.0, 4.6)], lados=6, tapas=(False, False))
        for k in range(1, 8):
            for q_ in ((a0 + k * 1.25, b0), (a0 + k * 1.25, b0 + 10), (a0, b0 + k * 1.25), (a1, b0 + k * 1.25)):
                cubo('T', PIEDRA, CJ(*q_, h + 0.7), (0.45, 0.45, 1.4))
cajon('C', GOTICO, CJ, -9.5, 9.5, -44, -34, 0, 32, techo=PIEDRA_2, vano=8, v=2)                              # la fachada oeste
dos_aguas('C', TEJAS[0], CJ, -9.5, 9.5, -44, -34, 32, 9, SILLAR)
abs_ = [(8.5 * math.sin(a), 30 + 13 * math.cos(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 9)]        # el ábside poligonal
for (a, b), (c, d) in zip(abs_, abs_[1:]):
    cara('C', GOTICO, [CJ(a, b, 0), CJ(c, d, 0), CJ(c, d, 25), CJ(a, b, 25)], uvs=[(0.06, 0), (0.56, 0), (0.56, 1.6), (0.06, 1.6)], hacia=CJ(a, b, 0) - CJ(0, 30, 0))
    cara('C', TEJAS[0], [CJ(a * 1.05, b, 25), CJ(c * 1.05, d, 25), CJ(0, 30, 35)], hacia=ARRIBA, baldosa=5.0)
    m = V((a, b, 0)); cajon('C', SILLAR, CJ, a - 0.6, a + 0.6, b - 0.6, b + 0.6, 0, 27, vano=8)
    torno('T', PIEDRA, M.Translation(CJ(a, b, 27)), [(0.6, 0), (0.0, 3.2)], lados=5, tapas=(False, False))
for s in (-1, 1): cajon('C', GOTICO, CJ, *sorted((s * 8.5, s * 17)), 26, 35, 0, 12, techo=TEJAS[1], vano=8)

# --- el Palacio de Justicia, las veinticuatro columnas sobre el muelle ---
pj = max(MONUMENTOS.get('Palais-Lyon', []), key=len, default=[(190, -140), (272, -155), (272, -210), (190, -210)])
muros('C', SILLAR, pj, 0, 15, vano=6, planta=6); cubierta('C', TEJAS[1], pj, 15, 5000, pend=0.25)
fr = max(((a, b) for a, b in zip(pj, pj[1:] + pj[:1]) if (a[1] + b[1]) / 2 > -175), key=lambda e: math.hypot(e[1][0] - e[0][0], e[1][1] - e[0][1]))
A, B = sorted(fr)
largo_pj = math.hypot(B[0] - A[0], B[1] - A[1]); g_pj = math.atan2(-(B[1] - A[1]), B[0] - A[0])
PJ = local((A[0] + B[0]) / 2, (A[1] + B[1]) / 2, g_pj)
w = largo_pj / 2 - 1
cajon('C', SILLAR, PJ, -w, w, 0, 5.5, 0, 2.6, vano=5); cajon('C', BLANCA, PJ, -w, w, 0, 5.2, 14, 17.5)
cara('C', HUECO, [PJ(-w, 0.4, 2.6), PJ(w, 0.4, 2.6), PJ(w, 0.4, 14), PJ(-w, 0.4, 14)], hacia=PJ(0, 5, 0) - PJ(0, 0, 0))
for k in range(24):
    torno('T', BLANCA, M.Translation(PJ(-w + 1 + (2 * w - 2) * k / 23, 4.2, 2.6)), [(0.85, 0), (0.75, 0.4), (0.68, 0.5), (0.58, 10.2), (0.9, 11.2)], lados=9)
# --- la iglesia de Saint-Georges: la aguja del sur ---
sg = max(MONUMENTOS.get('Église-Saint-Georges', [[(-290, -205), (-272, -205), (-272, -160), (-290, -160)]]), key=len)
muros('C', GOTICO, sg, 0, 16, vano=8, planta=4); cubierta('C', PIZARRA, sg, 16, 916, pend=0.9)
x0, x1, z0, z1 = caja_de(sg); SG = local((x0 + x1) / 2, z1 - 8, 0)
cajon('C', GOTICO, SG, -4, 4, -4, 4, 0, 30, vano=8, v=2)
torno('T', PIEDRA, M.Translation(SG(0, 0, 30)), [(4.6, 0), (3.2, 4), (0.0, 34)], lados=8, tapas=(False, False))

# --- la basílica de Fourvière: cuatro torres octogonales con corona, y el ábside a la ciudad ---
FB = [q for v in MONUMENTOS.values() for p in v for q in p if q[1] < -530 and 60 < q[0] < 150]
FX_, FZ_ = 111.0, -583.0
YF = alto(FX_, FZ_ + 40)
BF = local(FX_, FZ_, math.radians(-12), YF)
muros('C', SILLAR_RIO, [(70, -528), (150, -528), (152, -640), (62, -640)], YF - 16, YF + 0.2, vano=6, planta=6)          # la explanada, con su muro
cara('C', SUELO, [P(x, z, YF + 0.2) for x, z in ((70, -528), (150, -528), (152, -640), (62, -640))], hacia=ARRIBA, baldosa=8)
cajon('C', FOURV, BF, -12.5, 12.5, -33, 28, 0, 27, techo=PIZARRA, vano=8, v=1.6)
dos_aguas('C', PIZARRA, BF, -12.5, 12.5, -33, 28, 27, 7.5, BLANCA)
for s in (-1, 1): cajon('C', FOURV, BF, *sorted((s * 12.5, s * 17)), -26, 22, 0, 15, techo=PIZARRA, vano=8)
for b in np.arange(-32, 28, 1.7):
    for s in (-1, 1): cubo('T', BLANCA, BF(s * 12.5, b, 28), (0.9, 0.9, 2.0), math.radians(-12))
ab = [(12.5 * math.sin(a), 28 + 13 * math.cos(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 11)]
for (a, b), (c, d) in zip(ab, ab[1:]):
    cara('C', FOURV, [BF(a, b, 0), BF(c, d, 0), BF(c, d, 27), BF(a, b, 27)], uvs=[(0, 0), (0.25, 0), (0.25, 1.6), (0, 1.6)], hacia=BF(a, b, 0) - BF(0, 28, 0))
    cara('C', PIZARRA, [BF(a, b, 27), BF(c, d, 27), BF(0, 28, 36)], hacia=ARRIBA)
    torno('T', BLANCA, M.Translation(BF(a * 1.12, 28 + (b - 28) * 1.12, 12)), [(0.6, 0), (0.45, 0.5), (0.42, 9), (0.8, 10)], lados=7)       # la galería de columnas
    torno('T', BLANCA, M.Translation(BF(a, b, 27)), [(0.7, 0), (0.6, 1.5), (0, 4)], lados=6, tapas=(False, False))
    cara('T', BLANCA, [BF(a * 1.16, 28 + (b - 28) * 1.16, 22), BF(c * 1.16, 28 + (d - 28) * 1.16, 22), BF(c, d, 23.4), BF(a, b, 23.4)], hacia=ARRIBA)
torno('T', ORO, M.Translation(BF(0, 38, 34)), [(0.9, 0), (0.6, 2.5), (1.1, 4.0), (0.3, 6.5)], lados=7)                                   # San Miguel
for a in (-14.5, 14.5):
    for b in (-31, 27):
        m = M.Translation(BF(a, b, 0))
        torno('C', FOURV, m, [(5.0, -2), (5.0, 36)], lados=8, u_rep=2, v_m=17, tapas=(False, True))
        torno('T', BLANCA, m, [(5.0, 34.6), (5.7, 36), (5.7, 38.5), (4.9, 38.6), (4.9, 44)], lados=8)
        for k in range(8):                                                 # la corona almenada
            an = 2 * math.pi * k / 8
            cubo('T', BLANCA, m @ V((5.0 * math.cos(an), 5.0 * math.sin(an), 45)), (1.7, 1.7, 3.0), an)
            cubo('T', HUECO, m @ V((4.75 * math.cos(an + 0.39), 4.75 * math.sin(an + 0.39), 41.4)), (1.0, 1.4, 3.4), an + 0.39)
# el campanario de la capilla vieja, con la Virgen dorada
CV = local(84, -572, math.radians(-12), YF)
cajon('C', SILLAR, CV, -4, 4, -4, 4, 0, 30, vano=8, v=2); torno('T', BLANCA, M.Translation(CV(0, 0, 30)), [(4.4, 0), (3.4, 2), (3.2, 8), (2, 11)], lados=8)
torno('T', ORO, M.Translation(CV(0, 0, 41)), [(1.4, 0), (1.0, 2.6), (0.75, 4.2), (0.9, 4.9), (0.2, 6)], lados=8)
# --- la torre metálica: la hermana pequeña de la Eiffel ---
TX, TZ = 268.0, -690.0; ty = alto(TX, TZ)
r_t = lambda h: 9.0 * (1 - h / 86) ** 1.9 + 0.7
hs = [0, 9, 18, 26, 34, 42, 50, 58, 66, 74, 84]
for h0, h1 in zip(hs, hs[1:]):
    c0 = [P(TX + sx * r_t(h0), TZ + sz * r_t(h0), ty + h0) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    c1 = [P(TX + sx * r_t(h1), TZ + sz * r_t(h1), ty + h1) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4):
        barra('T', TORRE_METAL, c0[i], c1[i], 0.75 - h0 * 0.005); barra('T', TORRE_METAL, c0[i], c1[(i + 1) % 4], 0.3); barra('T', TORRE_METAL, c0[(i + 1) % 4], c1[i], 0.3)
        barra('T', TORRE_METAL, c1[i], c1[(i + 1) % 4], 0.35)
for h, r in ((26, 6.6), (74, 2.6)): caja('T', TORRE_METAL, TX - r, TX + r, TZ - r, TZ + r, ty + h, ty + h + 1.6)
barra('T', TORRE_METAL, P(TX, TZ, ty + 84), P(TX, TZ, ty + 102), 0.4)

# ==================================================================================
# 5. EL PONT BONAPARTE
# ==================================================================================
BASE = (-12.6, -44.0)
def rayas (a, X, Z):
    """La calzada: asfalto claro remendado, líneas, flechas, el paso de cebra y el carril del bus."""
    H_, W_ = X.shape
    dentro = (np.abs(X) < CALZ) | ((Z < -88) & (Z > -99))                 # y el muelle, que cruza
    asf = V_tejar(H.foto('asphalt_02', 256, 0xa39e95, 0.7), H_, W_)
    g = nube(H_, W_, 40, 6)[..., None]
    asf = asf * (0.9 + 0.2 * g)
    for x0, x1, z0, z1, t in ((-6.4, -3.6, -31, -24, 0.86), (1.2, 3.0, -58, -39, 0.9), (3.4, 6.8, -12, -8, 1.08), (-2.2, 0.4, -92, -83, 0.88), (-6.9, -5.2, 2, 11, 0.9)):
        m = (X > x0) & (X < x1) & (Z > z0) & (Z < z1); asf[m] *= t
        b = m & ((np.abs(X - x0) < 0.07) | (np.abs(X - x1) < 0.07) | (np.abs(Z - z0) < 0.07) | (np.abs(Z - z1) < 0.07)); asf[b] *= 0.55
    a = np.where(dentro[..., None], asf, a)
    usado = nube(H_, W_, 260, 26) > 0.34
    blanco = np.zeros(X.shape, bool)
    puente = Z > -84
    for x in (-3.5, 0.0, 3.5):
        blanco |= puente & (np.abs(X - x) < 0.07) & (np.mod(Z, 4.5) < 2.0)
    for x in (-6.8, 6.8): blanco |= puente & (np.abs(X - x) < 0.06)
    blanco |= (np.abs(Z + 86.5) < 1.7) & dentro & (np.mod(X, 1.0) < 0.5)               # la cebra del muelle
    blanco |= (np.abs(Z + 83.6) < 0.22) & dentro
    for x in (-5.2, 5.2):                                                             # flechas
        for z in (-66.0, -20.0):
            blanco |= (np.abs(X - x) < 0.09) & (Z > z) & (Z < z + 3) | ((np.abs(X - x) < (Z - z + 1.2) * 0.42) & (Z > z - 1.2) & (Z < z + 0.1))
    m = (blanco & usado)[..., None]
    a = np.where(m, a * 0.3 + np.array((0.86, 0.85, 0.81), np.float32) * 0.7, a)
    # las rodadas, más oscuras, y la junta de dilatación del tablero
    for x in (-5.9, -4.5, -2.4, -1.0, 1.0, 2.4, 4.5, 5.9): a[puente & (np.abs(X - x) < 0.24)] *= 0.955
    for z in (33.0, -5.3, -43.6, -82.0): a[(np.abs(Z - z) < 0.09) & (np.abs(X) < W)] = (0.2, 0.2, 0.2)
    return a
from vida import tejar as V_tejar
import vida as V_
nube = V_.nube
PZ0, PZ1 = -160.0, 14.0
PISTA, uv_p = pista_viva(
    'pista', -W, W, PZ0, PZ1, kpx=23.0, losa=(0.9, 0.6), junta=0.022,
    tonos=((1.0, 0.99, 0.96), (1.07, 1.04, 0.98), (0.92, 0.91, 0.9), (1.02, 0.97, 0.9)),
    foto=('concrete_floor_worn_001', 0xb9b1a2), foto2=('rock_tile_floor', 0xada595), junta_color=(0.36, 0.34, 0.31),
    cenefas=[(-CALZ - 0.32, -CALZ, (0.60, 0.59, 0.57), (0.32, 1.1)), (CALZ, CALZ + 0.32, (0.60, 0.59, 0.57), (0.32, 1.1))],
    extra=rayas, charcos=[(-5.4, -27.0, 0.7, 1.4), (4.2, -61.0, 0.8, 1.2)], quemados=[(2.4, -34.0, 1.3), (-3.6, -71.0, 1.6), (1.0, -103.0, 1.2)],
    manchas=60, grietas=44, rastro=12, pisadas=14, semilla=7)
rect('S', PISTA, -W, W, PZ0, PZ1, 0.0, uvs=[uv_p(-W, PZ1), uv_p(W, PZ1), uv_p(W, PZ0), uv_p(-W, PZ0)])
rect('S', PISTA, -W, W, PZ1, 60.0, 0.0, uvs=[uv_p(-W, PZ1 - 46), uv_p(W, PZ1 - 46), uv_p(W, PZ1), uv_p(-W, PZ1)])
# Los tres arcos rebajados: tímpanos, bóvedas y tajamares.
ARCOS = [(-82.0, -44.5), (-42.8, -6.2), (-4.5, 33.0)]
def intrados (z):
    for a, b in ARCOS:
        if a <= z <= b:
            t = (z - (a + b) / 2) / ((b - a) / 2)
            return RIO_Y + 1.2 + (6.0 - 1.4) * math.sqrt(max(0.0, 1 - t * t * 0.96))
    return RIO_Y - 1.0
zz = sorted({float(z) for a, b in ARCOS for z in (a, b)} | {float(z) for z in np.linspace(-82, 33, 58)})
for a, b in zip(zz, zz[1:]):
    ha, hb = intrados(a + 1e-4), intrados(b - 1e-4)
    for s in (-1, 1):
        cara('E', SILLAR, [P(s * W, a, ha), P(s * W, b, hb), P(s * W, b, -0.1), P(s * W, a, -0.1)], uvs=[(a / 5, ha / 5), (b / 5, hb / 5), (b / 5, 0), (a / 5, 0)], hacia=V((s, 0, 0)))
        cara('EV', PIEDRA, [P(s * (W + 0.14), a, ha), P(s * (W + 0.14), b, hb), P(s * (W + 0.14), b, hb + 0.8), P(s * (W + 0.14), a, ha + 0.8)], hacia=V((s, 0, 0)))   # las dovelas
    cara('E', SILLAR_RIO, [P(-W, a, ha), P(W, a, ha), P(W, b, hb), P(-W, b, hb)], hacia=ABAJO, baldosa=5.0)
for z in (-43.65, -5.35):
    for s in (-1, 1):
        m = [P(s * W, z - 2.2, 0), P(s * (W + 3.0), z, 0), P(s * W, z + 2.2, 0)]
        for p, q in zip(m, m[1:]):
            cara('E', SILLAR, [V((p.x, p.y, RIO_Y - 1)), V((q.x, q.y, RIO_Y - 1)), V((q.x, q.y, -3.2)), V((p.x, p.y, -3.2))], hacia=V((s, 0, 0)), baldosa=5.0)
        cara('E', PIEDRA, [V((p.x, p.y, -3.2)) for p in m], hacia=ARRIBA)
# El pretil: basa, paños rehundidos con balaustres, pasamanos y pilares con farola.
def pretil (s, z0, z1):
    x0, x1 = sorted((s * (W - 0.45), s * W))
    caja('EV', PIEDRA, x0 - 0.05, x1 + 0.05, z0, z1, -0.25, 0.26)
    caja('EV', PIEDRA, x0 - 0.1, x1 + 0.12, z0, z1, 0.86, 1.04)
    n = max(1, int(abs(z1 - z0) / 0.42))
    for k in range(n):
        z = z0 + (z1 - z0) * (k + 0.5) / n
        torno('EV', BLANCA, en(s * (W - 0.22), z, 0.26), [(0.10, 0), (0.06, 0.08), (0.13, 0.24), (0.06, 0.48), (0.10, 0.6)], lados=6, tapas=(False, False))
def pilar (s, z, luz=True):
    x = s * (W - 0.22)
    caja('EV', PIEDRA, x - 0.36, x + 0.36, z - 0.36, z + 0.36, -0.25, 1.12); caja('EV', PIEDRA, x - 0.44, x + 0.44, z - 0.44, z + 0.44, 1.12, 1.26)
    if not luz: return
    m = en(x, z, 1.26)
    torno('EV', FORJA, m, [(0.26, 0), (0.22, 0.25), (0.10, 0.45), (0.13, 0.9), (0.07, 1.05), (0.055, 3.6), (0.12, 3.75), (0.03, 4.3)], lados=8)
    for d in (-1, 1):                                                      # dos brazos en voluta con su farol
        cur = [P(x, z + d * 0.75 * math.sin(k * math.pi / 8), 1.26 + 3.2 + 0.55 * (1 - math.cos(k * math.pi / 5)) / 2) for k in range(5)]
        for a, b in zip(cur, cur[1:]): barra('EV', FORJA, a, b, 0.05)
        f = M.Translation(P(x, z + d * 0.75, 1.26 + 3.28))
        torno('EP', FAROLA, f, [(0.10, 0), (0.17, 0.42)], lados=6); torno('EV', FORJA, f, [(0.21, 0.42), (0.13, 0.56), (0.02, 0.72)], lados=6)
Z_ROTO = {-1: (-49.5, -38.5), 1: (-66.0, -62.5)}                          # donde ya no hay pretil: el nido y un boquete
for s in (-1, 1):
    a, b = Z_ROTO[s]
    marcas = sorted({float(z) for z in np.linspace(-82, 33, 13)} | {a, b})
    for z0, z1 in zip(marcas, marcas[1:]):
        if a - 0.1 <= z0 and z1 <= b + 0.1: continue
        pretil(s, z0 + 0.36, z1 - 0.36)
    for z in marcas:
        if a + 0.1 < z < b - 0.1: continue
        pilar(s, z, luz=z not in (a, b))
def piedras (cx, cz, r, n, y=0.0, mats_=(PIEDRA, PIEDRA_2)):
    for _ in range(n):
        an, d = random.random() * 6.3, r * math.sqrt(random.random()); t = random.uniform(0.18, 0.6)
        bloque('EV', random.choice(mats_), en(cx + d * math.cos(an), cz + d * math.sin(an), y + t * 0.2, random.random() * 3, (random.uniform(-0.4, 0.4), random.uniform(-0.4, 0.4))), (t, t * random.uniform(0.7, 1.6), t * 0.7), mella=0.2)
piedras(9.8, -64.0, 1.3, 12); piedras(-8.9, -37.4, 1.0, 7); piedras(-8.8, -50.6, 1.0, 7)
# Lo que quedó en las aceras al cortar el puente.
autos.auto('EV', 8.95, -24.0, 0.06, tipo='utilitario', chapa=autos.pintura(6))
autos.auto('EV', 8.95, -34.5, -0.1, tipo='berlina', chapa=autos.pintura(9))
autos.auto('EV', -8.95, -20.5, math.pi + 0.08, tipo='furgoneta', chapa=autos.pintura(0))
autos.auto('EV', 9.0, -52.0, 0.12, tipo='berlina', quemado=True)
autos.auto('EV', -8.95, -66.0, math.pi - 0.05, tipo='todoterreno', chapa=autos.pintura(7))
autos.escuter('EV', -9.0, -12.5, 1.2, chapa=autos.pintura(6)); autos.escuter('EV', -8.8, -13.8, 1.35, chapa=autos.pintura(3)); autos.escuter('EV', 8.9, -14.6, 0.7, chapa=autos.pintura(9), caida=True)
for x, z, g in ((9.2, 1.0, 0.0), (9.2, -1.4, 0.05), (-9.2, 1.4, 0.0), (-9.2, -1.0, -0.05)): sacos('EV', x, z, g, n=4, filas=3)
banco('EV', 9.9, -9.0, 0.0); banco('EV', -9.9, -28.0, math.pi)
cajas('EV', -9.4, 4.5, n=4); bidon('EV', 9.6, 3.6); bidon('EV', 10.0, 4.4)
for x, z in ((8.0, -5.0), (-8.0, -5.0)):                                    # vallas de corte
    for k in range(3):
        cubo('EV', RAYA if k % 2 else mt('v-tela-5'), P(x + (k - 1) * 0.0, z, 0.55 + k * 0.2), (1.3, 0.05, 0.17))
    for d in (-0.55, 0.55): barra('EV', FORJA, P(x + d, z - 0.25, 0), P(x + d, z + 0.05, 1.1), 0.05)

# --- el nido de la antena, agarrado por fuera del pretil roto ---
bx, bz = BASE
for i in range(28):
    a0, a1 = 2 * math.pi * i / 28, 2 * math.pi * (i + 1) / 28
    cara('E', RESINA, [P(bx, bz, 0.03), P(bx + 5.0 * math.cos(a0), bz + 5.0 * math.sin(a0), 0.03), P(bx + 5.0 * math.cos(a1), bz + 5.0 * math.sin(a1), 0.03)], hacia=ARRIBA, baldosa=3.0)
torno('E', RESINA, en(bx, bz, 0.02), [(0.4, RIO_Y - 1), (1.0, RIO_Y + 0.6), (0.9, -5.0), (1.9, -3.4), (4.0, -1.8), (5.0, -0.7), (5.0, 0.0)], lados=18, tapas=(False, False))
for k in range(11):
    z = bz - 5.5 + k * 1.1
    barra('EV', RESINA, P(bx + 3.6, bz + (z - bz) * 0.7, -0.5), P(-W + 0.2, z, 0.12), 0.3); barra('EV', RESINA, P(bx + 2.6, bz + (z - bz) * 0.6, -2.4), P(-W, z * 1.0, -2.0), 0.35)
for _ in range(9):
    an, r = random.uniform(0, 6.28), random.uniform(3.4, 4.9)
    elipsoide('EP', VERDE, en(bx + r * math.cos(an), bz + r * math.sin(an), -random.uniform(0.8, 1.6)), (0.28, 0.28, 0.28))

# ==================================================================================
# 6. EL CONDUCTO DE RESINA QUE BAJA DE FOURVIÈRE, Y SU BOCA
# ==================================================================================
def tubo (grupo, camino, radio, costillas=True, lados=16, n=70, boca=False):
    pts = [np.array(p, float) for p in camino]
    pts = [2 * pts[0] - pts[1]] + pts + [2 * pts[-1] - pts[-2]]
    curva = []
    for i in range(1, len(pts) - 2):
        a, b, c, d = pts[i - 1:i + 3]
        for t in np.linspace(0, 1, max(2, n // (len(pts) - 3)), endpoint=False):
            curva.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    curva.append(pts[-2])
    filas = []
    for i, c in enumerate(curva):
        d = curva[min(len(curva) - 1, i + 1)] - curva[max(0, i - 1)]
        d /= np.linalg.norm(d) or 1
        lado = np.cross(d, (0, 0, 1.0)); lado /= np.linalg.norm(lado) or 1
        arr = np.cross(lado, d)
        f = i / (len(curva) - 1)
        r = radio(f) * (1 + 0.10 * math.sin(i * 2.1))
        fila = []
        for k in range(lados):
            an = 2 * math.pi * k / lados; rr_ = r * (1 + 0.12 * (vn(i * 0.7, k * 1.3) - 0.5))
            q = c + lado * math.cos(an) * rr_ + arr * math.sin(an) * rr_
            fila.append(P(q[0], q[1], q[2]))
        filas.append((fila, P(*c)))
    for (f0, c0), (f1, c1) in zip(filas, filas[1:]):
        for k in range(lados):
            k2 = (k + 1) % lados
            cara(grupo, RESINA, [f0[k], f0[k2], f1[k2], f1[k]], hacia=(f0[k] + f0[k2]) / 2 - c0, baldosa=5.0).smooth = True
    if costillas:
        for i in range(3, len(filas) - 1, 5):
            f, c = filas[i]
            for k in range(lados):
                a, b = f[k], f[(k + 1) % lados]
                barra('EP', VERDE, c + (a - c) * 1.02, c + (b - c) * 1.02, 0.22 if i < len(filas) * 0.6 else 0.13)
Z_BOCA = -126.0
tubo('EV', [(78, -520, YF - 4), (52, -452, 92), (30, -385, 66), (14, -318, 45), (5, -262, 31), (3, -212, 20.5), (1, -172, 9.5), (0, -146, 4.0)], lambda f: 4.6 + 1.6 * f)
for x, z, y in ((52, -452, 92), (30, -385, 66), (14, -318, 45), (5, -262, 31), (3, -212, 20.5)):            # las raíces con las que se agarra
    for _ in range(6):
        an, r = random.random() * 6.3, random.uniform(8, 15)
        q = (x + r * math.cos(an), z + r * math.sin(an)); piso = alto(*q)
        barra('EV', RESINA, P(x + 3 * math.cos(an), z + 3 * math.sin(an), y - 2), P(*q, piso + (12 if z > -300 and abs(q[0] - 6) > 11 else 0)), 0.8)
def boca (cx, z0, largo, ancho, alto_, n_t=12, n_a=18):
    """La salida: un caparazón abierto hacia el puente, con dientes y encendido por dentro."""
    def seccion (t, k=1.0):
        w = ancho / 2 * (1 - 0.22 * t); ht = alto_ * (1 + 0.12 * math.sin(math.pi * t)) * (1 - 0.1 * t)
        return [(cx + w * math.copysign(abs(math.cos(a)) ** 0.75, math.cos(a)) * k, ht * math.sin(a) ** 0.85 * k) for a in (math.pi * j / n_a for j in range(n_a + 1))]
    s = [(z0 - largo * i / n_t, seccion(i / n_t), seccion(i / n_t, 0.94)) for i in range(n_t + 1)]
    for (za, fa, da), (zb, fb, db) in zip(s, s[1:]):
        for j in range(n_a):
            c = V((cx, -(za + zb) / 2, 1.0))
            for g, mat, p, q, sg_ in (('EV', RESINA, fa, fb, 1), ('EP', DENTRO, da, db, -1)):
                pts = [P(p[j][0], za, p[j][1]), P(p[j + 1][0], za, p[j + 1][1]), P(q[j + 1][0], zb, q[j + 1][1]), P(q[j][0], zb, q[j][1])]
                cara(g, mat, pts, hacia=((pts[0] + pts[2]) / 2 - c) * sg_, baldosa=3.0)
        cara('EP', VAHO, [P(da[0][0], za, 0.04), P(da[-1][0], za, 0.04), P(db[-1][0], zb, 0.04), P(db[0][0], zb, 0.04)], hacia=ARRIBA)
    f, d = s[0][1], s[0][2]
    for j in range(n_a):
        cara('EV', DIENTE, [P(f[j][0], z0, f[j][1]), P(f[j + 1][0], z0, f[j + 1][1]), P(d[j + 1][0], z0 + 0.3, d[j + 1][1]), P(d[j][0], z0 + 0.3, d[j][1])], hacia=V((0, -1, 0)))
        if 0 < j < n_a:
            x, y = d[j]; dx, dy = cx - x, alto_ * 0.35 - y; l = math.hypot(dx, dy) or 1; lar = 0.9 + 0.5 * (j % 2)
            pu = P(x + dx / l * lar, z0 + 0.7, y + dy / l * lar); tx, ty_ = -dy / l * 0.3, dx / l * 0.3
            b1, b2, b3 = P(x + tx, z0 + 0.2, y + ty_), P(x - tx, z0 + 0.2, y - ty_), P(x, z0 - 0.4, y)
            for tri in ((b1, b2, pu), (b2, b3, pu), (b3, b1, pu)): cara('EV', DIENTE, list(tri))
        barra('EP', VERDE, P(d[j][0], z0 + 0.05, d[j][1]), P(d[j + 1][0], z0 + 0.05, d[j + 1][1]), 0.13)
    for i in range(2, n_t + 1, 2):
        z, _, p = s[i]
        for a, b in zip(p, p[1:]): barra('EP', VERDE, P(a[0] * 0.985, z, a[1] * 0.985), P(b[0] * 0.985, z, b[1] * 0.985), 0.09)
    cara('EP', DENTRO, [P(x, s[-1][0], y) for x, y in s[-1][2]], hacia=V((0, -1, 0)))
boca(0.0, Z_BOCA, 20.0, 17.0, 8.2)
for _ in range(26):                                                       # raíces por el adoquín de la avenida
    s = random.choice((-1, 1)); x, z = s * random.uniform(8.6, 10.5), Z_BOCA - random.uniform(-3, 16); y = random.uniform(0.6, 3.5)
    q = (s * random.uniform(10.5, 14.5), z + random.uniform(-3, 8))
    barra('EV', RESINA, P(x * 0.86, z, y), P(*q, 0.05), random.uniform(0.25, 0.6))

# ==================================================================================
# 7. LO QUE VIVE EN LA CIUDAD: PLÁTANOS, BARCOS, TRÁFICO, LA OTRA PASARELA
# ==================================================================================
PLATANO = [material(f'platano-{i}', color=c, rug=1.0) for i, c in enumerate([(0.10, 0.17, 0.035), (0.14, 0.22, 0.05), (0.19, 0.26, 0.07)])]
n_arb = [0, 0, 0]
def hay_paso (x, z): return abs(x) < 12.5 and z > -168
puestos = []
for x, z in DATOS['arboles']:
    if hay_paso(x, z) or zO(x) - 1 < z < zE(x) + 1: continue
    if any((x - a) ** 2 + (z - b) ** 2 < 9 for a, b in puestos[-60:]): continue
    puestos.append((x, z)); y = alto(x, z)
    cerca = z < zO(x) and abs(x) < 60 and z > -240
    if cerca: copudo('EV', x, z, y, random.uniform(1.15, 1.5), 2, PLATANO, ancho=1.15); n_arb[0] += 1
    elif math.hypot(x, z + 60) < 300: copudo('T', x, z, y, random.uniform(1.1, 1.5), 1, PLATANO); n_arb[1] += 1
    else: arbol('T', mt('tronco'), PLATANO, x, z, random.uniform(1.2, 1.7), y=y)
# Las hileras de los muelles, que en el plano vienen a trozos.
for s, orilla in ((-1, zO), (1, zE)):
    for x in np.arange(-330.0, 330.0, 8.6):
        x = float(x) + random.uniform(-0.8, 0.8); z = orilla(x) + s * 4.6
        if abs(x) < 17 or any((x - a) ** 2 + (z - b) ** 2 < 30 for a, b in puestos): continue
        cerca = s < 0 and abs(x) < 60
        copudo('EV' if cerca else 'T', x, z, 0.0, random.uniform(1.15, 1.45), 2 if cerca else 1, PLATANO, ancho=1.1); n_arb[0 if cerca else 1] += 1
# El bosque de la colina: copas apretadas y desiguales, de tres verdes según el corro.
intentos = 0
while n_arb[2] < 1500 and intentos < 40000:
    intentos += 1
    x, z = random.uniform(-420, 520), random.uniform(-760, -255)
    if not en_bosque(x, z) or (62 < x < 152 and -645 < z < -527): continue
    y = alto(x, z); r = random.uniform(2.6, 4.8); v = vn(x * 0.02, z * 0.02)
    mat = PLATANO[min(2, int(3 * (0.55 * v + 0.45 * random.random())))]
    bm, _, _ = lote('T', mat)
    H._es_hoja([mat], 0.5)
    ico = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0, matrix=M.Translation(P(x, z, y + r * 1.25)) @ M.Rotation(random.random() * 6.3, 4, 'Z') @ M.Diagonal((r, r, r * random.uniform(0.9, 1.45), 1)))
    for q in ico['verts']: q.co += V((random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3))) * r * 0.75
    n_arb[2] += 1
print('ARBOLES', n_arb)
# Las péniches amarradas a los muelles bajos: viviendas flotantes con sus macetas.
CASCOS = [material(f'peniche-{i}', color=c, rug=0.5) for i, c in enumerate([(0.03, 0.06, 0.1), (0.22, 0.03, 0.03), (0.03, 0.12, 0.08), (0.06, 0.06, 0.065)])]
def _peniche (grupo, x, z, giro, largo, casco):
    q = local(x, z, giro, RIO_Y); L = largo / 2
    med = lambda f: 2.5 * (1 - max(0.0, (abs(f) - 0.78) / 0.22) ** 2.2)
    est = [-1, -0.94, -0.86, -0.7, 0, 0.7, 0.86, 0.94, 1]
    reg = lambda f: 1.15 + 0.9 * max(0.0, (abs(f) - 0.65) / 0.35) ** 2
    for f0, f1 in zip(est, est[1:]):
        for s in (-1, 1):
            cara(grupo, casco, [q(f0 * L, s * med(f0) * 0.94, -0.4), q(f1 * L, s * med(f1) * 0.94, -0.4), q(f1 * L, s * med(f1), reg(f1)), q(f0 * L, s * med(f0), reg(f0))], hacia=q(0, s, 0) - q(0, 0, 0))
            cara(grupo, mt('v-blanco'), [q(f0 * L, s * (med(f0) + 0.03), reg(f0) - 0.16), q(f1 * L, s * (med(f1) + 0.03), reg(f1) - 0.16), q(f1 * L, s * (med(f1) + 0.03), reg(f1)), q(f0 * L, s * (med(f0) + 0.03), reg(f0))], hacia=q(0, s, 0) - q(0, 0, 0))
        cara(grupo, mt('v-gris'), [q(f0 * L, -med(f0), reg(f0) - 0.1), q(f1 * L, -med(f1), reg(f1) - 0.1), q(f1 * L, med(f1), reg(f1) - 0.1), q(f0 * L, med(f0), reg(f0) - 0.1)], hacia=ARRIBA)
    cajon(grupo, mt('v-blanco'), q, -L * 0.6, L * 0.42, -1.9, 1.9, 1.0, 2.5, techo=mt('v-madera'))
    for s in (-1, 1):
        for k in range(9):
            a = -L * 0.55 + k * L * 0.108
            cara(grupo, HUECO, [q(a, s * 1.92, 1.5), q(a + L * 0.07, s * 1.92, 1.5), q(a + L * 0.07, s * 1.92, 2.15), q(a, s * 1.92, 2.15)], hacia=q(0, s, 0) - q(0, 0, 0))
    cajon(grupo, casco, q, L * 0.5, L * 0.7, -1.5, 1.5, 1.0, 3.5, techo=mt('v-blanco'))
    for a, b, d in ((L * 0.705, 0, (1, 0)), (L * 0.495, 0, (-1, 0))): cara(grupo, HUECO, [q(a, -1.3, 2.3), q(a, 1.3, 2.3), q(a, 1.3, 3.2), q(a, -1.3, 3.2)], hacia=q(*d) - q(0, 0))
    for k in range(5):
        c = q(-L * 0.5 + k * 2.6, (-1) ** k * 1.0, 2.5); torno(grupo, mt('v-barro'), M.Translation(c), [(0.2, 0), (0.28, 0.35)], lados=7); elipsoide(grupo, uno('mata', 3), M.Translation(c + V((0, 0, 0.6))), (0.42, 0.42, 0.36))
peniche = vivo('flota')(_peniche)
i = 0
for orilla, s in ((zO, 1), (zE, -1)):
    x = -300.0
    while x < 300:
        largo = random.uniform(24, 36); x2 = x + largo / 2
        if abs(x2) > 34 and random.random() < 0.85 and not 150 < x2 < 235:
            z = orilla(x2) + s * (MUELLE_BAJO + 3.4); g = math.atan2(-(orilla(x2 + 8) - orilla(x2 - 8)), 16)
            peniche('EV' if abs(x2) < 70 and s > 0 else 'T', x2, z, g, largo, CASCOS[i % 4]); i += 1
        x += largo + random.uniform(4, 22)
# El tráfico abandonado de los muelles y la avenida.
for x in np.arange(-280.0, 280.0, 7.4):
    for s, orilla in ((-1, zO), (1, zE)):
        if random.random() < 0.45 or abs(x) < 15: continue
        z = orilla(float(x)) + s * random.choice((9.5, 13.0)); g = math.atan2(-(orilla(x + 5) - orilla(x - 5)), 10) - math.pi / 2 + math.pi * (random.random() < 0.5)
        cerca = s < 0 and abs(x) < 70
        if cerca: autos.auto('EV', float(x), z, g + random.gauss(0, 0.05), tipo=random.choice(('utilitario', 'utilitario', 'berlina', 'todoterreno', 'furgoneta')), chapa=autos.pintura(random.randrange(10)))
        else: coche_vivo('T', float(x), z, g, chapa=autos.pintura(random.randrange(10)))
autos.autobus('EV', 27.0, -91.5, math.pi / 2 + 0.05, chapa=autos.pintura(0), franja=autos.pintura(6))         # el C20, cruzado en el muelle
autos.auto('EV', -10.6, -104.0, 0.2, tipo='berlina', chapa=autos.pintura(1)); autos.auto('EV', 10.8, -112.0, -0.15, tipo='utilitario', chapa=autos.pintura(4))
for x, z in ((-22, -98.5), (-26, -99.5), (-30, -100.5), (34, -97.0), (38, -97.0), (42, -97.0)):                  # terrazas del muelle
    mesa('EV', x, z, sillas=3); sombrilla('EV', x + 0.4, z, r=1.7, alto=2.5, tela=mt('v-tela-5') if x < 0 else mt('v-tela-3'), otra=mt('v-tela-2'))
# Farolas del muelle del Viejo Lyon.
for x in np.arange(-66.0, 67.0, 16.5):
    if abs(x) > 14: farol('EV', float(x), zO(float(x)) - 2.2, alto=4.4, brazos=2, luz=FAROLA)
# La pasarela del Palacio de Justicia: un mástil inclinado y sus tirantes.
def cruza (ax, az, bx_, bz_, w=2.2, y=0.6):
    d = math.atan2(bx_ - ax, -(bz_ - az)); nx, nz = math.cos(d) * w, math.sin(d) * w
    cara('T', mt('v-gris'), [P(ax - nx, az - nz, y), P(ax + nx, az + nz, y), P(bx_ + nx, bz_ + nz, y), P(bx_ - nx, bz_ - nz, y)], hacia=ARRIBA)
    for s in (-1, 1):
        cara('T', ACERO, [P(ax + s * nx, az + s * nz, y - 0.7), P(bx_ + s * nx, bz_ + s * nz, y - 0.7), P(bx_ + s * nx, bz_ + s * nz, y + 1.0), P(ax + s * nx, az + s * nz, y + 1.0)])
        cara('T', ACERO, [P(ax + s * nx * 1.01, az + s * nz * 1.01, y + 1.0), P(bx_ + s * nx * 1.01, bz_ + s * nz * 1.01, y + 1.0), P(bx_ + s * nx * 1.01, bz_ + s * nz * 1.01, y - 0.7), P(ax + s * nx * 1.01, az + s * nz * 1.01, y - 0.7)])
    return nx, nz
nx, nz = cruza(208, -64, 236, 66)
ma = P(212, -44, 31)
for s in (-1, 1): barra('T', ACERO, P(210 + s * nx * 1.4, -46 + s * nz, RIO_Y), ma, 0.9)
for k in range(1, 9):
    f = k / 9
    for s in (-1, 1): barra('T', ACERO, ma, P(208 + 28 * f + s * nx, -64 + 130 * f + s * nz, 0.8), 0.13)
# la pasarela Saint-Georges, colgada, río abajo
cruza(-292, -132, -262, -34)
for ax, az in ((-289, -124), (-265, -44)):
    for s in (-1, 1): barra('T', ACERO, P(ax + s * 2.6, az, RIO_Y), P(ax + s * 2.2, az, 12), 0.6)
    barra('T', ACERO, P(ax - 2.4, az, 11.4), P(ax + 2.4, az, 11.4), 0.5)
for s in (-1, 1):
    cab = [P(-289 + 24 * f + s * 2.2, -124 + 80 * f, 12 - 40 * f * (1 - f)) for f in np.linspace(0, 1, 13)]
    for a, b in zip(cab, cab[1:]):
        barra('T', ACERO, a, b, 0.2); barra('T', ACERO, b, V((b.x, b.y, 0.6)), 0.08)
# dos puentes de piedra más, lejos
for x in (-690.0, 560.0):
    a, b = zO(x) - 2, zE(x) + 2
    caja('T', SILLAR, x - 8, x + 8, a, b, -1.6, 0.6, techo=CALLE, baldosa=5, tapa_abajo=True)
    for k in (0.25, 0.5, 0.75): caja('T', SILLAR, x - 7, x + 7, a + (b - a) * k - 2, a + (b - a) * k + 2, RIO_Y - 1, -1.6, baldosa=5)
# La ciudad de más allá, donde acaba el plano.
def cabe_lejos (x, z):
    if zO(x) - 25 < z < zE(x) + 25: return False
    return not (-600 < x < 640 and -790 < z < 420)
n_l = 0
for _ in range(5200):
    x, z = random.uniform(-1900, 1500), random.uniform(-1900, 1300)
    if not cabe_lejos(x, z) or random.random() < math.hypot(x, z) / 2600: continue
    oeste = z < zO(x); y = alto(x, z); w_, d_ = random.uniform(11, 24), random.uniform(11, 20); h = random.choice((9, 12, 15) if oeste else (15, 18, 21))
    p = [(x, z), (x + w_, z), (x + w_, z + d_), (x, z + d_)]
    muros('T', random.choice(F_VIEJO if oeste else F_PRESQU), p, y - 3, y + h, piso=lambda a, b: min(alto(a, b) + 0.05, y + h - 1)); cubierta('T', random.choice(TEJAS), p, y + h, w_ * d_, alero=0.0); n_l += 1
print('LEJOS', n_l)
cordillera('T', (MONTE, MONTE), [(-3200, 20), (-2200, 110), (-1300, 170), (-500, 130), (300, 160), (1200, 210), (2100, 120), (3000, 30)], -100, -2500, 500, nx=80, nz=7)
cupula('CP', CIELO, 3400.0, 0.0, -100.0)
comprobar_paso(('E', 'EP', 'S', 'EV'), ancho=7.3)

# ==================================================================================
# 8. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'S': ('suelo-puente', 'juego', None),
        'E': ('luzE', 'atlas', 'luzE'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'C': ('luzC', 'atlas', 'luzC'),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-lyon', ['S', 'E', 'EV', 'EP']), ('lugar-lyon-ciudad', ['C', 'G', 'T', 'CP'])],
    sol_hacia=SOL, sol_color=(1.0, 0.87, 0.69), sol_fuerza=7.0, cielo_fuerza=0.26, cielo_altura=45, cielo_giro=120,
    escala=0.6, satura=0.85, no_alumbran=('CP',), fundir=True, suaves=('platano-0', 'platano-1', 'platano-2', 'monte', 'quitina'))
