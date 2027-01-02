# Seattle: la esquina de Pike Place Market, una tarde de lluvia.
#   blender -b -P herramientas/blender/lugar_seattle.py              (entero)
#   blender -b -P herramientas/blender/lugar_seattle.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_seattle.py -- --reusar  (retocar la luz)
#
# Sitio, entrada y hora elegidos por mí (Isidro, 10/10/2026: «elige tú y sigue sin parar»). El
# parte dice que «las formas salen del agua del puerto», que está detrás y debajo del mercado:
# los alienz SALEN POR LA BOCA DE LA GALERÍA. Tarde de LLUVIA.
#
# REHECHA ENTERA el 02/01/2027 sobre el PLANO REAL (datos/seattle.mjs → seattle.json, de
# OpenStreetMap) y cuatro fotos. La de antes era un pasillo de ladrillo naranja con el rótulo en un
# tablón negro. El sitio de verdad encaja solo en el campo, sin mover casi nada:
#   · se mira por Pike Street abajo, y la PRIMERA AVENIDA cruza delante de la tropa (z -20 a -6);
#   · al fondo, el MERCADO: la marquesina verde con sus bombillas, los puestos encendidos y, encima,
#     las letras rojas sueltas en su armazón —PUBLIC / MARKET / CENTER— con el reloj A LA DERECHA y el
#     cartel gris de FARMERS MARKET; detrás, el hotel LaSalle (crema, a la izquierda) y el Leland con
#     MEET THE PRODUCER en el tejado. Entre los dos se ve la bahía;
#   · a la izquierda, el Economy Market con su marquesina de cristal y las cestas de flores; a la
#     derecha, el CORNER MARKET con sus ventanas en arco, y Pike Place que se va en diagonal;
#   · Rachel, la cerdita de bronce que hace de hucha, al pie del reloj, como está;
#   · detrás, el barranco: Western Avenue doce metros más abajo, los muelles, la noria en el suyo
#     (53 m), la bahía de Elliott con sus transbordadores y las Olímpicas.
# La Space Needle está donde está: a kilómetro y medio, a la derecha del todo.

import os, sys, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import Plano, Huellas, vn, vn_np, fbm, mt, sacos, cajas, bidon, escombro, tejar, sombrilla, mesa, cordillera, tex_mar_vivo, copudo, follaje_suelto
from plano_real import *
import autos
H.EMPAQUE = 'estantes'
DATOS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'datos', 'seattle.json'), encoding='utf8'))
H.LETRAS.update({
    'P': ['11110', '10001', '11110', '10000', '10000'], 'U': ['10001', '10001', '10001', '10001', '01110'], 'B': ['11110', '10001', '11110', '10001', '11110'], 'C': ['01111', '10000', '10000', '10000', '01111'],
    'M': ['10001', '11011', '10101', '10001', '10001'], 'R': ['11110', '10001', '11110', '10010', '10001'], 'K': ['10001', '10010', '11100', '10010', '10001'], 'T': ['11111', '00100', '00100', '00100', '00100'],
    'F': ['11111', '10000', '11110', '10000', '10000'], 'S': ['01111', '10000', '01110', '00001', '11110'], 'H': ['10001', '10001', '11111', '10001', '10001'], 'O': ['01110', '10001', '10001', '10001', '01110'],
    'W': ['10001', '10001', '10101', '11011', '10001'], 'Y': ['10001', '01010', '00100', '00100', '00100']})

SOL = (-0.3, 0.6, 0.74)                  # un claro que apenas se nota: a la espalda
iniciar('seattle', 3726, eje=(0.0, -80.0), encendidas=0.3, reflejo=(0.16, 0.18, 0.2))

ZM = -71.3                               # el fondo de los puestos
Z_ALA = -65.0                            # el canto de la marquesina
BOCA = 3.6                               # media boca de la galería
XE = -12.0                               # la cara del Economy Market (la de verdad, cuatro metros más cerca)
BASE = (12.6, -44.0)
Z_BARRANCO = -106.5                      # donde se acaba lo llano
AGUA_Y = -26.0
def cota (z):
    """El suelo por debajo del mercado: Western Avenue, la cuesta y los muelles."""
    return float(np.interp(-z, [106.5, 123.0, 168.0, 176.0], [-12.0, -12.6, -21.5, -22.5]))

# ==================================================================================
# 1. EL SUELO
# ==================================================================================
PX0, PX1, PZ0, PZ1 = XE, 20.0, ZM, 13.0
LX0, LX1, LZ0, LZ1 = -90.0, 130.0, Z_BARRANCO, 76.0
CALLES = [c for c in DATOS['calles'] if max(q[1] for q in c['p']) > Z_BARRANCO]
PLACE = [[tuple(q) for q in c['p']] for c in CALLES if c.get('n') == 'Pike Place']
OTRAS = [[tuple(q) for q in c['p']] for c in CALLES if c.get('n') not in ('Pike Place', 'Pike Street', '1st Avenue') and c['w'] < 9]
ANCHAS = [[tuple(q) for q in c['p']] for c in CALLES if c['w'] > 9 and not (c.get('n') == 'Pike Street' and min(q[1] for q in c['p']) < -5)]
def azar (f, c): return (np.sin(f * 12.9898 + c * 78.233) * 43758.5453) % 1.0
def calle (p):
    """El ladrillo mojado de Pike Place, la Primera Avenida, las aceras y los pasos de cebra, en
    metros del mundo. De lejos (pocos píxeles por metro) las juntas se quitan y queda su tono."""
    X, Z = p.mx, p.mz; fino = p.kx > 20
    N = lambda s, o=0.0: vn_np(X / s + o, Z / s + o * 1.7)
    # el ladrillo, a hiladas que cruzan la calle
    b, h = 0.34, 0.17; fila = np.floor(Z / h); u = X / b + (fila % 2) * 0.5; col = np.floor(u); t = azar(fila, col)[..., None] if fino else 0.5
    lad = np.array((0.70, 0.52, 0.45), np.float32) * (1 - t) + np.array((0.80, 0.64, 0.56), np.float32) * t
    if fino:
        k = azar(col, fila * 1.7); lad = np.where((k > 0.86)[..., None], np.array((0.60, 0.44, 0.40), np.float32), lad); lad = np.where((k < 0.07)[..., None], np.array((0.84, 0.72, 0.64), np.float32), lad)
        lad = lad * (0.55 + 0.5 * p.foto('concrete_floor_worn_001', 0xd8d4d0, 0.8).mean(axis=2)[..., None])
        j = np.minimum(np.minimum(Z / h % 1, 1 - Z / h % 1) * h * p.kz, np.minimum(u % 1, 1 - u % 1) * b * p.kx)
        lad = lad * (1 - 0.34 * np.clip(1.15 - j, 0, 1))[..., None]
    lad = lad * (0.82 + 0.34 * N(7.0, 2.0))[..., None]
    asf = p.foto('asphalt_02', 0xa8a6a3, 0.6) * (0.86 + 0.24 * N(5.0, 4.0))[..., None]
    ace = p.foto('concrete_floor_worn_001', 0xb9b4ab, 0.5) * (0.88 + 0.2 * N(4.0, 6.0))[..., None]
    if fino: ace *= (1 - 0.3 * np.clip(1.2 - np.minimum(np.minimum(X / 1.5 % 1, 1 - X / 1.5 % 1), np.minimum(Z / 1.5 % 1, 1 - Z / 1.5 % 1)) * 1.5 * p.kx, 0, 1))[..., None]
    p.a = ace.astype(np.float32); NEGRO_ = np.array((0.34, 0.33, 0.33), np.float32); GR = np.array((0.74, 0.72, 0.69), np.float32)
    def via (d, que):
        """d: metros hacia dentro de la calzada. El bordillo de granito y su regato."""
        p.pinta((d + 0.34) * p.kx * 0.8, GR * (0.9 + 0.16 * N(1.3))[..., None]); p.pinta((d + 0.04) * p.kx, NEGRO_); p.pinta((d - 0.1) * p.kx * 0.7, que)
    if not fino:
        via(6.5 - a_las_lineas(X, Z, ANCHAS, 14.0), asf); via(3.2 - a_las_lineas(X, Z, OTRAS, 12.0), asf)
    av = np.minimum(Z + 20.8, -5.2 - Z)                                                    # la Primera Avenida, de lado a lado
    pike = np.where(Z < -13, np.minimum(X + 9.4, 9.6 - X), np.minimum(X + 6.9, 8.4 - X))     # Pike Street, más ancha del lado del mercado
    place = 4.6 - a_las_lineas(X, Z, PLACE, 14.0)
    def junto (a, b, k=4.5): return np.maximum(a, b) + np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)      # con la esquina redonda
    union = junto(junto(av, pike), place)
    via(union, lad)
    sur = np.clip((Z + 2.4) * 2, 0, 1) * (pike > 0.1); p.pinta(sur, asf * 1.06)              # pasado el cruce, asfalto
    lejos = np.clip((np.abs(X) - 46) / 3, 0, 1) * (av > 0.1); p.pinta(lejos, asf)
    # los pasos de cebra, gastados
    gasta = np.clip(N(0.5, 3.0) * 1.5 + N(2.4, 8.0) * 0.8 - 0.35, 0.25, 0.95)
    for z0, z1, x0, x1 in ((-25.2, -22.0, -9.0, 9.2), (-4.6, -1.5, -6.6, 8.1)):
        p.pinta((np.abs((X / 1.1) % 1 - 0.5) < 0.27) * en_caja(X, Z, x0, x1, z0, z1) * gasta, (0.9, 0.89, 0.86))
    for x0 in (-15.6, 15.0): p.pinta((np.abs((Z / 1.1) % 1 - 0.5) < 0.27) * en_caja(X, Z, x0 - 1.6, x0 + 1.6, -20.4, -5.6) * gasta, (0.9, 0.89, 0.86))
    p.pinta(((np.abs(Z + 13.0) < 0.28) & (np.abs(Z + 13.0) > 0.1) & (np.abs(X) > 18)) * gasta, (0.85, 0.66, 0.2))
    # las rodadas: el ladrillo pulido
    for x0 in (-4.6, -3.0, 2.6, 4.2):
        p.pinta(np.clip((0.42 - np.abs(X - x0 - 0.5 * np.sin(Z / 11.0 + x0))) / 0.3, 0, 1) * (Z < -22) * 0.28 * (0.4 + 0.6 * N(3.0, x0)), (0.72, 0.62, 0.57))
    # dos zanjas de asfalto, como en toda calle
    for x0, x1, z0, z1 in ((3.0, 6.4, -36.4, -33.6), (-7.2, -4.4, -52.4, -49.2)): p.pinta(en_caja(X, Z, x0, x1, z0, z1) * 1.0, asf * 0.9); p.pinta((en_caja(X, Z, x0 - 0.06, x1 + 0.06, z0 - 0.06, z1 + 0.06) & ~en_caja(X, Z, x0, x1, z0, z1)) * 0.9, (0.3, 0.3, 0.3))
    # LO MOJADO: el brillo del cielo a manchas y los charcos, sobre todo en los regatos
    agua = 0.52 * N(3.4, 1.0) + 0.3 * N(1.2, 5.0) + 0.1 * N(0.4, 2.0) + 0.14 * np.clip(1 - np.abs(union - 0.7) / 1.1, 0, 1) * (union > 0)
    p.pinta(np.clip((agua - 0.4) * 3, 0, 1) * 0.3, (0.60, 0.60, 0.62))
    p.pinta((agua - 0.645) * 30 * 0.5, (0.34, 0.31, 0.31)); p.pinta(np.clip((agua - 0.665) * 22, 0, 1) * 0.86, np.array((0.47, 0.53, 0.58), np.float32) * (0.86 + 0.26 * N(2.2, 9.0))[..., None])
    # el rojo del rótulo y las bombillas, en el suelo mojado
    raya = 0.5 + 0.9 * np.clip(vn_np(X / 0.35, Z / 5.0) - 0.35, 0, 1); cae = lambda z0, l: np.where(Z > z0, np.exp(-(Z - z0) / l), 1.0) * (Z > z0 - 8)
    p.pinta(np.exp(-((X - 0.6) / 5.2) ** 2) * cae(-62.0, 9.0) * 0.5 * raya, (1.0, 0.36, 0.27))
    p.pinta(cae(-65.0, 3.4) * 0.6 * raya * ((X > -12) & (X < 20)), (1.0, 0.8, 0.5))
def tex_pista ():
    p = Plano(1152, 3034, PX0, PX1, PZ0, PZ1, 128); calle(p)
    q = Huellas(p.a, PX0, PX1, PZ0, PZ1)
    for x, z in ((-1.6, -29.0), (5.6, -43.5), (-5.9, -12.0), (1.6, -57.0)):                # las tapas de alcantarilla, con el plano de la ciudad
        c, f = q.px(x, z); r_ = int(0.42 * p.kx)
        if r_ < f < q.h - r_ and r_ < c < q.w - r_:
            yy, xx = np.mgrid[-r_:r_ + 1, -r_:r_ + 1].astype(np.float32); d = np.hypot(xx, yy); v = p.a[f - r_:f + r_ + 1, c - r_:c + r_ + 1]
            m = d < r_; v[m] = (0.36, 0.34, 0.33); v[m & ((np.abs(xx + yy * 0.3) % 5 < 1.2) | (np.abs(yy - xx * 0.2) % 5 < 1.2))] = (0.52, 0.49, 0.46); v[m & (d > r_ - 2)] = (0.26, 0.25, 0.25)
    for x, z, r_ in ((-4.4, -17.0, 1.5), (4.6, -36.0, 1.7), (-2.0, -52.0, 1.4)): q.quemado(x, z, r_)
    RG = random.Random(7)
    for k in range(13):                                                                     # lo que chorrea lo que sube del puerto
        x, z = -4.0 + k * 0.66 + RG.uniform(-0.3, 0.3), Z_ALA - 3.0
        largo = int(RG.uniform(6.0, 16.0) * p.kz)
        for i in range(largo):
            x += RG.uniform(-0.02, 0.02) + 0.0006 * x; z += 1 / p.kz; c, f = q.px(x, z)
            if 16 < c < q.w - 17 and 0 <= f < q.h:
                g = (np.exp(-(np.arange(-16, 17) / 6.0) ** 2) * 0.5 * (1 - i / largo) ** 0.7)[:, None].astype(np.float32)
                p.a[f, c - 16:c + 17] = p.a[f, c - 16:c + 17] * (1 - g) + np.array((0.12, 0.2, 0.15), np.float32) * g
    return p.guardar('pista', 88)
def tex_calle ():
    p = Plano(1540, 1278, LX0, LX1, LZ0, LZ1, 48); calle(p); return p.guardar('calle-plano', 86)
BX0, BX1, BZ0, BZ1 = -900.0, 1000.0, -470.0, 700.0
COSTA = [tuple(q) for q in DATOS['tierra']]
def tex_barrio ():
    """Las calles, los patios y los árboles de alrededor, según el plano."""
    p = Plano(2048, 1262, BX0, BX1, BZ0, BZ1, 64)
    p.a = p.foto('concrete_floor_worn_001', 0x8f8d88, 0.4) * (0.8 + 0.3 * p.nb(24))[..., None]
    p.pinta((p.nb(34) - 0.6) * 5 * 0.7, p.foto('leafy_grass', 0x56663e, 0.7))
    for l, w in ((ANCHAS + [[tuple(q) for q in c['p']] for c in DATOS['calles'] if c['w'] > 9], 7.5), ([[tuple(q) for q in c['p']] for c in DATOS['calles'] if c['w'] < 9], 4.5)):
        d = a_las_lineas(p.mx, p.mz, l, 14.0); p.pinta((w + 2.6 - d) * 0.9, (0.66, 0.65, 0.62)); p.pinta((w - d) * 1.0, (0.40, 0.40, 0.41)); p.pinta((0.5 - d) * 1.4 * (p.nb(5) > 0.4) * 0.7, (0.8, 0.72, 0.4))
    p.a *= (0.88 + 0.2 * p.nb(7))[..., None]; return p.guardar('barrio-plano', 84)

# ==================================================================================
# 2. LAS FACHADAS, todas en una imagen
# ==================================================================================
PI = Pieles(1536, 1664, k=72.0)
def tex_pieles ():
    lad = lambda c, n=160: foto('red_brick', n, c, 0.6)
    VE, VC, CR, OS, BL = (0.17, 0.34, 0.27), (0.27, 0.47, 0.38), (0.93, 0.88, 0.76), (0.1, 0.1, 0.11), (0.93, 0.92, 0.88)
    RF = random.Random(11)
    def bola (v, X, Y, cx, cy, r, c, k=72.0):
        h, w = X.shape; fx, fy = int((cx - X[0, 0]) * k), int((Y[0, 0] - cy) * k); n = int(r * k) + 2
        y0, y1, x0, x1 = max(0, fy - n), min(h, fy + n), max(0, fx - n), min(w, fx + n)
        if y0 >= y1 or x0 >= x1: return
        d = np.hypot(X[y0:y1, x0:x1] - cx, Y[y0:y1, x0:x1] - cy) / r; m = d < 1
        v[y0:y1, x0:x1][m] = np.array(c, np.float32) * (1.12 - 0.42 * d[m] ** 2)[:, None]
    def puesto (n, rotulo_, fondo_r):
        """Un puesto de la galería (4 × 3,4 m), encendido: lo que tenga, entre sus dos columnas."""
        v, X, Y = PI.celda(n, 4.0, 3.4); v[:] = np.array((0.96, 0.78, 0.5), np.float32) * (0.5 + 0.5 * np.clip(Y / 3.2, 0, 1))[..., None]
        v[en_caja(X, Y, -1.5, 1.5, 2.45, 2.95)] = fondo_r; h, w = X.shape; px = 4 if len(rotulo_) > 6 else 5
        escribir(v, rotulo_, int(w / 2 - len(rotulo_) * 3 * px), int((3.4 - 2.86) * 72) - 0, px, BL)
        for cx in (-1.3, -0.45, 0.45, 1.3): bola(v, X, Y, cx, 2.32, 0.13, (1.0, 0.95, 0.8))
        return v, X, Y
    def cierra (v, X, Y):
        v[np.abs(X) > 1.86] = VE; v[(np.abs(X) > 1.86) & (np.abs(X) < 1.9)] = VC; v[Y > 3.14] = VE; v[Y < 0.3] = np.array(VE) * 0.7
    TONOS = [((0.86, 0.18, 0.12), 0.07), ((0.96, 0.62, 0.12), 0.085), ((0.42, 0.66, 0.2), 0.075), ((0.95, 0.85, 0.3), 0.08), ((0.5, 0.14, 0.3), 0.06), ((0.3, 0.5, 0.18), 0.1), ((0.9, 0.4, 0.14), 0.07), ((0.93, 0.9, 0.78), 0.07), ((0.7, 0.1, 0.1), 0.05)]
    for n, r_, f_ in (('fruta', 'FRESH', (0.13, 0.3, 0.2)), ('verdura', 'FARMERS', (0.5, 0.13, 0.09))):
        v, X, Y = puesto(n, r_, f_)
        for k in range(4):                                                                  # cuatro gradas de cajas, cada una de lo suyo
            y0 = 0.42 + k * 0.36; v[en_caja(X, Y, -1.86, 1.86, y0 - 0.08, y0 + 0.06)] = (0.5, 0.36, 0.22)
            for c in range(7):
                x0 = -1.8 + c * 0.52; tono, rr = TONOS[RF.randrange(len(TONOS))]
                for _ in range(26): bola(v, X, Y, x0 + RF.uniform(0.06, 0.46), y0 + RF.uniform(0.08, 0.3), rr, [min(1.0, q * RF.uniform(0.8, 1.15)) for q in tono])
                if RF.random() < 0.6: v[en_caja(X, Y, x0 + 0.14, x0 + 0.38, y0 + 0.24, y0 + 0.38)] = BL
        cierra(v, X, Y)
    v, X, Y = puesto('flores', 'FLOWERS', (0.45, 0.14, 0.34))
    for k in range(3):
        for c in range(7):
            x0, y0 = -1.55 + c * 0.52, 0.5 + k * 0.52; tono = RF.choice(((0.95, 0.35, 0.55), (0.98, 0.8, 0.2), (0.6, 0.3, 0.8), (0.95, 0.93, 0.9), (0.95, 0.45, 0.12), (0.82, 0.1, 0.16)))
            v[(np.abs(X - x0) < 0.13 + 0.06 * (Y - y0 + 0.2)) & (Y > y0 - 0.22) & (Y < y0 + 0.04)] = (0.9, 0.9, 0.88)
            for _ in range(12): bola(v, X, Y, x0 + RF.uniform(-0.2, 0.2), y0 + RF.uniform(0.0, 0.3), 0.09, (0.22, 0.42, 0.16))
            for _ in range(20): bola(v, X, Y, x0 + RF.uniform(-0.21, 0.21), y0 + RF.uniform(0.08, 0.36), 0.065, [min(1.0, q * RF.uniform(0.85, 1.1)) for q in tono])
    cierra(v, X, Y)
    v, X, Y = puesto('pescado', 'FISH', (0.1, 0.24, 0.5)); m = en_caja(X, Y, -1.86, 1.86, 0.5, 1.7)
    v[en_caja(X, Y, -1.86, 1.86, 1.7, 2.3)] = (0.86, 0.88, 0.86); v[m] = np.array((0.88, 0.93, 0.96), np.float32) * (0.82 + 0.3 * azar(np.floor(X[m] * 30), np.floor(Y[m] * 30)))[:, None]
    for _ in range(46):                                                                     # salmones y cangrejos sobre el hielo
        cx, cy, g = RF.uniform(-1.7, 1.7), RF.uniform(0.6, 1.6), RF.uniform(-0.5, 0.5); c, s = math.cos(g), math.sin(g); a_, b_ = (X - cx) * c + (Y - cy) * s, -(X - cx) * s + (Y - cy) * c
        e = (a_ / 0.27) ** 2 + (b_ / 0.065) ** 2 < 1; col = RF.choice(((0.62, 0.66, 0.7), (0.9, 0.45, 0.32), (0.55, 0.6, 0.66), (0.84, 0.3, 0.14)))
        v[e] = np.array(col, np.float32) * (1.0 + 0.3 * np.sign(b_[e]))[:, None]; v[(np.abs(a_ + 0.29) < 0.06) & (np.abs(b_) < 0.07)] = col
    cierra(v, X, Y)
    # el Economy Market: escaparates de madera verde abajo, ladrillo ocre arriba
    for n, r_, tono in (('eco-a', 'SPICES', (0.96, 0.76, 0.46)), ('eco-b', 'BOOKS', (0.8, 0.66, 0.5)), ('eco-c', 'CAFE', (1.0, 0.8, 0.5))):
        v, X, Y = PI.celda(n, 3.9, 4.2); v[:] = VE; h, w = X.shape
        for x0, x1 in ((-1.7, -0.55), (-0.45, 0.45), (0.55, 1.7)):
            y0 = 0.1 if n != 'eco-b' and x0 == -0.45 else 0.75; m = en_caja(X, Y, x0, x1, y0, 2.7); v[m] = np.array(tono, np.float32) * (0.35 + 0.6 * np.clip((Y[m] - 0.4) / 2.3, 0, 1))[:, None]
            for _ in range(20): c_ = RF.choice(TONOS)[0]; cx, cy, a_, b_ = RF.uniform(x0 + 0.1, x1 - 0.1), RF.uniform(y0 + 0.1, 1.7), RF.uniform(0.05, 0.12), RF.uniform(0.06, 0.2); v[en_caja(X, Y, max(x0, cx - a_), min(x1, cx + a_), cy, cy + b_)] = np.array(c_) * RF.uniform(0.4, 0.85)
            v[m & ((X - Y * 0.5 + 20) % 1.9 < 0.16)] = v[m & ((X - Y * 0.5 + 20) % 1.9 < 0.16)] * 0.8 + np.array((0.16, 0.18, 0.2), np.float32)
            v[en_caja(X, Y, x0, x1, 2.8, 3.2) & ((X + 10) % 0.3 > 0.04)] = (0.5, 0.56, 0.54)
        v[en_caja(X, Y, -1.95, 1.95, 3.32, 3.9)] = np.array(VE) * 0.72; escribir(v, r_, int(w / 2 - len(r_) * 12), int((4.2 - 3.78) * 72), 4, (0.86, 0.72, 0.36))
        v[np.abs(X) > 1.84] = VC; v[Y > 4.02] = VC; v[Y < 0.12] = (0.3, 0.3, 0.3)
    v, X, Y = PI.celda('eco-alto', 3.9, 4.4, fondo=lad(0xc0a680) * 1.0)
    for cx in (-0.85, 0.85):
        v[en_caja(X, Y, cx - 0.72, cx + 0.72, 0.85, 3.0)] = (0.86, 0.8, 0.66); m = en_caja(X, Y, cx - 0.58, cx + 0.58, 1.0, 2.86); v[m] = np.array((0.24, 0.29, 0.33), np.float32) * (0.7 + 0.5 * (Y[m] - 1) / 1.9)[:, None]
        if cx < 0: v[m & (Y > 1.95)] = (0.93, 0.76, 0.48)
        v[m & ((np.abs(X - cx) < 0.05) | (np.abs(Y - 1.95) < 0.06))] = BL; v[en_caja(X, Y, cx - 0.8, cx + 0.8, 0.72, 0.87)] = (0.9, 0.85, 0.74)
    v[(Y > 3.45) & (Y < 3.6)] = (0.86, 0.8, 0.66); v[Y > 3.85] = VE; v[(Y > 3.85) & (Y < 4.05) & ((X + 9) % 0.3 < 0.15)] = np.array(VE) * 0.6; v[Y > 4.25] = VC
    # el hotel LaSalle y el Leland: revoco crema
    v, X, Y = PI.celda('lasalle', 3.1, 3.5, fondo=foto('painted_plaster_wall', 160, 0xdccaa6, 0.25)); m = en_caja(X, Y, -0.62, 0.62, 0.85, 2.75)
    v[en_caja(X, Y, -0.76, 0.76, 0.7, 2.9)] = (0.93, 0.88, 0.74); v[m] = np.array((0.2, 0.25, 0.3), np.float32) * (0.7 + 0.5 * (Y[m] - 0.85) / 1.9)[:, None]; v[en_caja(X, Y, -0.62, 0.62, 2.0, 2.75)] = (0.8, 0.76, 0.66)
    v[m & ((np.abs(Y - 1.8) < 0.06) | (np.abs(np.abs(X) - 0.58) < 0.05))] = (0.45, 0.17, 0.13); v[Y < 0.1] = (0.72, 0.62, 0.46)
    v, X, Y = PI.celda('leland', 3.7, 3.7, fondo=foto('painted_plaster_wall', 160, 0xd0bd94, 0.25)); v[en_caja(X, Y, -1.28, 1.28, 0.8, 3.0)] = (0.5, 0.17, 0.13)
    for cx in (-0.8, 0.0, 0.8):
        m = en_caja(X, Y, cx - 0.33, cx + 0.33, 0.92, 2.88); v[m] = np.array((0.24, 0.3, 0.35), np.float32) * (0.7 + 0.5 * (Y[m] - 0.9) / 2)[:, None]; v[m & (np.abs(Y - 1.9) < 0.05)] = (0.5, 0.17, 0.13)
    v[en_caja(X, Y, -1.4, 1.4, 0.66, 0.8)] = (0.88, 0.82, 0.68); v[(Y > 3.4) & (Y < 3.52)] = (0.62, 0.53, 0.38)
    v, X, Y = PI.celda('cornisa', 3.7, 0.9); v[:] = VE; v[Y < 0.12] = VC; v[(Y > 0.2) & (Y < 0.5) & ((X + 9) % 0.37 < 0.19)] = np.array(VE) * 0.5; v[Y > 0.72] = VC
    # el Corner Market: ladrillo claro, terracota blanca y los arcos de arriba
    v, X, Y = PI.celda('esq-bajo', 4.7, 4.4); v[:] = CR
    for x0, x1 in ((-2.0, -0.75), (-0.62, 0.62), (0.75, 2.0)):
        m = en_caja(X, Y, x0, x1, 0.5, 2.9); v[m] = np.array((1.0, 0.8, 0.5), np.float32) * (0.35 + 0.6 * np.clip((Y[m] - 0.4) / 2.4, 0, 1))[:, None]
        for _ in range(22): c_ = RF.choice(TONOS)[0]; cx, cy = RF.uniform(x0 + 0.1, x1 - 0.1), RF.uniform(0.6, 1.6); v[en_caja(X, Y, max(x0, cx - 0.1), min(x1, cx + 0.1), cy, cy + RF.uniform(0.08, 0.22))] = np.array(c_) * RF.uniform(0.45, 0.9)
        v[en_caja(X, Y, x0, x1, 3.0, 3.5) & ((X + 10) % 0.32 > 0.05)] = (0.52, 0.58, 0.58)
    v[(np.abs(X) < 2.06) & ((Y < 0.5) | (np.abs(Y - 2.95) < 0.06) | (np.abs(np.abs(X) - 0.685) < 0.065)) & (Y < 3.5)] = VE; v[Y > 4.1] = (0.84, 0.79, 0.67); v[(Y > 3.98) & (Y < 4.1)] = (0.6, 0.55, 0.45)
    LAD_E = lad(0xcfae94)
    v, X, Y = PI.celda('esq-medio', 4.7, 4.0, fondo=LAD_E)
    for cx in (-1.05, 1.05):
        v[en_caja(X, Y, cx - 0.86, cx + 0.86, 0.6, 3.15)] = CR; m = en_caja(X, Y, cx - 0.68, cx + 0.68, 0.8, 2.8); v[m] = np.array((0.24, 0.3, 0.36), np.float32) * (0.7 + 0.5 * (Y[m] - 0.8) / 2)[:, None]
        if cx > 0: v[m & (Y > 1.9)] = (0.95, 0.78, 0.5)
        v[m & ((np.abs(X - cx) < 0.045) | (np.abs(Y - 2.0) < 0.05))] = (0.24, 0.36, 0.31)
    v[np.abs(np.abs(X) - 2.3) < 0.16] = CR; v[Y > 3.75] = CR; v[(Y > 3.62) & (Y < 3.75)] = (0.62, 0.55, 0.44)
    v, X, Y = PI.celda('esq-arco', 4.7, 5.2, fondo=LAD_E)
    r_ = np.hypot(X, Y - 2.5); dov = np.floor((np.arctan2(Y - 2.5, X) / np.pi) * 13) % 2 == 0                                                   # las dovelas, alternas
    v[en_arco(X, Y, 0, 0.5, 2.5, 1.98)] = CR; v[en_arco(X, Y, 0, 0.5, 2.5, 1.98) & (Y > 2.5) & dov] = (0.74, 0.55, 0.45); v[en_arco(X, Y, 0, 0.6, 2.5, 1.62)] = CR
    m = en_arco(X, Y, 0, 0.75, 2.5, 1.5); v[m] = np.array((0.24, 0.3, 0.36), np.float32) * (0.65 + 0.5 * (Y[m] - 0.7) / 3.3)[:, None]; v[m & (Y < 1.7) & (np.abs(X) < 1.5) & (X > -0.5)] = (0.95, 0.78, 0.5)
    v[m & ((np.abs(np.abs(X) - 0.5) < 0.05) | (np.abs(Y - 1.7) < 0.05) | (np.abs(Y - 2.5) < 0.07) | ((Y > 2.5) & (np.abs(r_ - 0.75) < 0.04)))] = (0.24, 0.36, 0.31)
    v[np.abs(np.abs(X) - 2.3) < 0.16] = CR; v[(Y > 4.35) & (Y < 4.5)] = (0.6, 0.53, 0.43); v[(Y > 4.5)] = CR; v[(Y > 4.5) & (Y < 4.72) & ((X + 9) % 0.36 < 0.18)] = (0.7, 0.63, 0.52)
    # una casa de ladrillo cualquiera de la Primera Avenida, su bajo, y lo suelto
    v, X, Y = PI.celda('casa', 3.6, 3.7, fondo=lad(0x9a5a48))
    for cx in (-0.8, 0.8):
        v[en_caja(X, Y, cx - 0.56, cx + 0.56, 2.9, 3.15)] = (0.84, 0.78, 0.68); v[en_caja(X, Y, cx - 0.56, cx + 0.56, 0.75, 0.9)] = (0.84, 0.78, 0.68); m = en_caja(X, Y, cx - 0.48, cx + 0.48, 0.9, 2.9)
        v[m] = np.array((0.22, 0.27, 0.32), np.float32) * (0.7 + 0.5 * (Y[m] - 0.9) / 2)[:, None]; v[m & ((np.abs(Y - 1.9) < 0.06) | (np.abs(np.abs(X - cx) - 0.44) < 0.05))] = (0.8, 0.76, 0.68)
    v, X, Y = PI.celda('reloj', 3.6, 3.6, k=64); r_, an = np.hypot(X, Y - 1.8), np.arctan2(X, Y - 1.8); v[:] = (0.3, 0.08, 0.06)
    for k, c in ((1.74, (0.95, 0.2, 0.12)), (1.62, (0.96, 0.93, 0.84)), (1.0, (0.9, 0.86, 0.76)), (0.96, (0.97, 0.95, 0.88))): v[r_ < k] = c
    v[(r_ > 1.1) & (r_ < 1.5) & (np.abs((an / (2 * np.pi) * 12 + 0.5) % 1.0 - 0.5) < 0.1)] = (0.72, 0.1, 0.07); v[(r_ > 1.52) & (r_ < 1.6) & (np.abs((an / (2 * np.pi) * 60 + 0.5) % 1.0 - 0.5) < 0.16)] = (0.2, 0.12, 0.1)
    for a0, l, g in ((0.95, 0.95, 0.09), (4.4, 1.35, 0.06)): s_, c_ = math.sin(a0), math.cos(a0); v[(np.abs(X * c_ - (Y - 1.8) * s_) < g) & (X * s_ + (Y - 1.8) * c_ > -0.25) & (r_ < l)] = (0.72, 0.08, 0.05)
    v, X, Y = PI.celda('cristal', 2.0, 2.0, k=48); v[:] = np.array((0.5, 0.62, 0.58), np.float32) * (0.85 + 0.3 * nube(96, 96, 4, 4))[..., None]; v[(np.abs(X) > 0.94) | (np.abs(Y - 1.0) < 0.035) | (np.abs(X) < 0.035)] = VE
    v, X, Y = PI.celda('chapa', 2.0, 2.0, k=48); v[:] = np.array((0.22, 0.38, 0.31), np.float32) * (0.85 + 0.3 * nube(96, 96, 5, 5))[..., None]; v[(X + 9) % 0.5 < 0.05] *= 0.62
    v, X, Y = PI.celda('pizarra', 0.8, 1.2, k=90); v[:] = (0.55, 0.38, 0.22); v[en_caja(X, Y, -0.34, 0.34, 0.1, 1.12)] = (0.1, 0.13, 0.12)
    for k in range(7): v[en_caja(X, Y, -0.27, -0.27 + RF.uniform(0.3, 0.54), 0.2 + k * 0.12, 0.25 + k * 0.12)] = RF.choice(((0.9, 0.9, 0.86), (0.95, 0.8, 0.3), (0.9, 0.5, 0.5)))
    return PI.guardar('pieles', 90)

PISTA = material('pista', tex_pista(), rug=0.55)
CALLE = material('calle-adoquin', tex_calle(), rug=0.7)
BARRIO = material('barrio', tex_barrio(), rug=1.0)
I_PIEL = tex_pieles()
PIEL = material('ladrillo-fachadas', I_PIEL, rug=0.9)
PUESTOS = material('puestos', I_PIEL, rug=0.8)                                       # la misma imagen, para lo que va encendido
MAR = material('bahia', tex_mar_vivo([(0.0, (0.35, 0.44, 0.48)), (1.0, (0.35, 0.44, 0.48))], prados=0.1), rug=0.15)
LADRILLO = material('ladrillo', de_polyhaven('red_brick', 512, 0x8e5f50, 0.6), rug=0.95)
ACERA = material('acera', de_polyhaven('concrete_floor_worn_001', 512, 0xa9a59d, 0.5), rug=0.85)
AZOTEA = material('azotea', de_polyhaven('gravel_stones', 512, 0x86847f, 0.45))       # gravilla, como allí (la de `tex_azotea` enseñaba sus cuadros naranjas)
BALDOSA = material('baldosa-mercado', de_polyhaven('rock_tile_floor', 256, 0x7d6a58, 0.5), rug=0.6)
# OJO: los colores lisos van en LINEAL.
VERDE_M = material('verde-mercado', color=(0.028, 0.1, 0.066), rug=0.6)
VERDE_C = material('verde-claro', color=(0.07, 0.2, 0.14), rug=0.6)
ACERO = material('acero', color=(0.05, 0.05, 0.055), rug=0.5)
CREMA = material('crema', color=(0.62, 0.54, 0.38), rug=0.85)
BLANCO = material('blanco', color=(0.72, 0.72, 0.7), rug=0.6)
GRIS_R = material('gris-rotulo', color=(0.24, 0.25, 0.26), rug=0.6)
ROJO_L = material('rojo-letra', color=(0.36, 0.022, 0.014), rug=0.5)
NEGRO = material('negro', color=(0.006, 0.008, 0.008))
GOMA = material('goma', color=(0.012, 0.012, 0.014), rug=0.9)
MADERA = material('madera', color=(0.22, 0.13, 0.07), rug=0.9)
MADERA_O = material('madera-oscura', color=(0.035, 0.022, 0.016), rug=0.5)
TELAS_ = [material(f'toldo-s{i}', color=c, rug=0.9) for i, c in enumerate([(0.52, 0.03, 0.025), (0.7, 0.68, 0.62), (0.03, 0.12, 0.08)])]
NEON = material('brillo-neon', color=(1.0, 0.1, 0.045), emite=1.9)
BOMBILLA = material('brillo-bombilla', color=(1.0, 0.76, 0.42), emite=1.7)
GLOBO = material('globo', color=(1.0, 0.94, 0.8), rug=0.3)
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
BRILLO_HONDO = material('brillo-hondo', color=(0.06, 0.42, 0.18), emite=1.0)
HONDO_1 = material('hondo-1', color=(0.014, 0.02, 0.017)); HONDO_2 = material('hondo-2', color=(0.005, 0.01, 0.008))
HOJA_F = [material(f'hoja-flor-{i}', color=c, rug=0.9) for i, c in enumerate([(0.05, 0.15, 0.05), (0.09, 0.22, 0.06)])]
FLORES = [material(f'flor-{i}', color=c, rug=0.8) for i, c in enumerate([(0.8, 0.05, 0.08), (0.9, 0.34, 0.55), (0.92, 0.66, 0.08), (0.36, 0.14, 0.62), (0.88, 0.86, 0.8), (0.92, 0.28, 0.04)])]
HIELO = material('hielo-pescado', color=(0.74, 0.82, 0.87), rug=0.3)
PECES = [material(f'pez-{i}', color=c, rug=0.4) for i, c in enumerate([(0.42, 0.46, 0.5), (0.8, 0.28, 0.16), (0.6, 0.07, 0.03)])]
BRONCE = material('bronce', color=(0.25, 0.15, 0.06), rug=0.4)
COPAS = [material(f'copa-{i}', color=c, rug=1.0) for i, c in enumerate([(0.05, 0.12, 0.045), (0.075, 0.155, 0.055), (0.1, 0.16, 0.05)])]
TRONCO = material('tronco', color=(0.07, 0.05, 0.04))
LEJOS = [material('monte-lejos', color=(0.17, 0.23, 0.29), rug=1.0), material('monte-roca', color=(0.26, 0.32, 0.4), rug=1.0), material('monte-nieve', color=(0.66, 0.71, 0.78), rug=1.0)]
ISLA = material('monte-isla', color=(0.06, 0.1, 0.1), rug=1.0)
FACHADAS = [material(f'f-seattle-{i}', tex_ladrillo(f'seattle-{i}', c)) for i, c in enumerate([(0.54, 0.34, 0.28), (0.5, 0.36, 0.3), (0.66, 0.54, 0.43)])] + \
    [material('f-seattle-c', tex_crema('seattle-c', (0.78, 0.74, 0.66), balcon=0.0)), material('f-seattle-o', tex_oficina('seattle-o', (0.66, 0.66, 0.64), (0.2, 0.27, 0.32)))]
TORRES = [material('t-vidrio-0', tex_vidrio('se-0', (0.3, 0.4, 0.47))), material('t-vidrio-1', tex_vidrio('se-1', (0.24, 0.32, 0.37))), material('t-oficina-0', tex_oficina('se-of', (0.6, 0.6, 0.59), (0.17, 0.23, 0.28)))]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.95, 0.86, 0.72)), (0.035, (0.9, 0.84, 0.76)), (0.09, (0.74, 0.77, 0.79)), (0.3, (0.56, 0.62, 0.68)), (1.0, (0.4, 0.46, 0.54))],
    (SOL[0], SOL[2]), 0.4, (0.12, 0.11, 0.09), ((0.86, 0.86, 0.84), (0.5, 0.54, 0.6)), cuanta_nube=0.62), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 3. EL SUELO Y LA BOCA
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-90, 90), (-300, 96))
uv_z = lambda x0, x1, z0, z1: lambda x, z: (min(0.9995, max(0.0005, (x - x0) / (x1 - x0))), min(0.9995, max(0.0005, 1 - (z - z0) / (z1 - z0))))
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
borde = lambda x: float(np.interp(x, [-1500, 105, 1500], [Z_BARRANCO, Z_BARRANCO, -620.0]))      # el barranco: detrás del mercado, y se abre hacia el norte
LLANO = [(-1500.0, Z_BARRANCO), (105.0, Z_BARRANCO), (1500.0, -620.0), (1500.0, 1500.0), (-1500.0, 1500.0)]
def de_calle (x0, x1, z0, z1):
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    if not (LX0 < cx < LX1 and LZ0 < cz < LZ1) or (PX0 < cx < PX1 and PZ0 < cz < PZ1) or (abs(cx) < BOCA and -85.0 < cz < ZM): return None
    return CALLE, uv_z(LX0, LX1, LZ0, LZ1)
terreno_plano('GP', LLANO, (LX0, -40.0, PX0, -BOCA, BOCA, PX1, 45.0, 80.0, LX1), (LZ0, -85.0, PZ0, -40.0, -14.0, PZ1, 40.0, LZ1), de_calle)
def de_barrio (x0, x1, z0, z1):
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    if LX0 < cx < LX1 and LZ0 < cz < LZ1: return None
    if BX0 < cx < BX1 and BZ0 < cz < BZ1: return BARRIO, uv_z(BX0, BX1, BZ0, BZ1)
    return ACERA, lambda x, z: (x / 9.0, -z / 9.0)
terreno_plano('G', LLANO, (-1500.0, BX0, -300.0, LX0, LX1, 300.0, BX1, 1500.0), (-620.0, BZ0, -250.0, LZ0, LZ1, 300.0, BZ1, 1500.0), de_barrio)
def abajo (x, z): return cota(Z_BARRANCO - (borde(x) - z)) if z < borde(x) else -12.0
xs, zs = sorted(set([-1500.0, BX0, -600.0, -450.0, -300.0, -200.0, -100.0, 0.0, 105.0, 200.0, 300.0, 450.0, 600.0, 800.0, BX1, 1500.0] + H.S.cortes_x)), sorted(set([-1480.0, -900.0, -620.0, BZ0, -400.0, -350.0, -300.0, -250.0, -210.0, -176.0, -168.0, -145.0, -123.0, Z_BARRANCO] + [c for c in H.S.cortes_z if c < Z_BARRANCO]))
for x0, x1 in zip(xs, xs[1:]):
    for z0, z1 in zip(zs, zs[1:]):
        p = recorta(COSTA, x0, x1, z0, z1)
        if len(p) < 3 or z0 > borde((x0 + x1) / 2): continue
        m_, uv = (BARRIO, uv_z(BX0, BX1, BZ0, BZ1)) if BX0 <= x0 and x1 <= BX1 and BZ0 <= z0 else (ACERA, lambda x, z: (x / 9.0, -z / 9.0))
        for t in tessellate_polygon([[V((a, b, 0)) for a, b in p]]):
            e = [p[i] for i in t]
            if abs((e[1][0] - e[0][0]) * (e[2][1] - e[0][1]) - (e[2][0] - e[0][0]) * (e[1][1] - e[0][1])) > 0.01: cara('G', m_, [P(a, b, abajo(a, b)) for a, b in e], uvs=[uv(a, b) for a, b in e], hacia=ARRIBA)
for x0, x1 in zip(range(-720, 760, 60), range(-660, 820, 60)):                       # el muro del barranco y el de los muelles
    z0, z1 = borde(x0), borde(x1); cara('C', LADRILLO, [P(x0, z0, -13.0), P(x1, z1, -13.0), P(x1, z1, 0.0), P(x0, z0, 0.0)], hacia=P(0, -1) - P(0, 0), baldosa=6.0)
for a, b in zip(COSTA, COSTA[1:]):
    if abs(a[0]) < 1000 and abs(b[0]) < 1000 and a[1] > -700:
        for s in (1, -1): cara('T', ACERA, [P(*a, AGUA_Y - 0.5), P(*b, AGUA_Y - 0.5), P(*b, -22.4), P(*a, -22.4)], hacia=P((b[1] - a[1]) * s, -(b[0] - a[0]) * s) - P(0, 0), baldosa=8.0)
rect('CP', MAR, -3200.0, 3200.0, -3200.0, -180.0, AGUA_Y, baldosa=90.0)

# La boca: el pasillo de la galería, a oscuras, con las bombillas muertas y los anillos de lo que sube.
Z_FIN, Y_T = -90.0, 4.1
cara('EP', HONDO_1, [P(-BOCA, ZM, 0.0), P(BOCA, ZM, 0.0), P(BOCA, ZM - 6.0, 0.0), P(-BOCA, ZM - 6.0, 0.0)], hacia=ARRIBA); cara('EP', HONDO_2, [P(-BOCA, ZM - 6.0, 0.0), P(BOCA, ZM - 6.0, 0.0), P(BOCA, Z_FIN, 0.0), P(-BOCA, Z_FIN, 0.0)], hacia=ARRIBA)
for s in (-1, 1):
    cara('EP', HONDO_2, [P(s * BOCA, ZM, 0.0), P(s * BOCA, Z_FIN, 0.0), P(s * BOCA, Z_FIN, Y_T), P(s * BOCA, ZM, Y_T)], hacia=V((-s, 0, 0)))
    for k in range(3): barra('EP', HONDO_1, P(s * (BOCA - 0.1), ZM - 2.0 - k * 4.0, 0.0), P(s * (BOCA - 0.1), ZM - 2.0 - k * 4.0, Y_T), 0.3)
cara('EP', NEGRO, [P(-BOCA, Z_FIN, 0.0), P(BOCA, Z_FIN, 0.0), P(BOCA, Z_FIN, Y_T), P(-BOCA, Z_FIN, Y_T)], hacia=V((0, -1, 0))); cara('EP', NEGRO, [P(-BOCA, ZM, Y_T), P(BOCA, ZM, Y_T), P(BOCA, Z_FIN, Y_T), P(-BOCA, Z_FIN, Y_T)], hacia=ABAJO)
for k, (z, m, g) in enumerate(((ZM - 0.8, VERDE, 0.1), (ZM - 3.4, BRILLO_HONDO, 0.12), (ZM - 6.6, BRILLO_HONDO, 0.1), (ZM - 10.5, BRILLO_HONDO, 0.08))):
    f = [P(x * BOCA * 0.97, z, y * Y_T) for x, y in ((-1, 0), (-1.0, 0.66), (-0.66, 0.97), (0.66, 0.97), (1.0, 0.66), (1, 0))]
    for p, q in zip(f, f[1:]): barra('EP', m, p, q, g)
RNG = random.Random(41)
for k in range(34):                                                                  # la costra alrededor de la boca
    t = k / 33; an = math.pi * t; x, y = -math.cos(an) * (BOCA + 0.25), min(3.95, 0.2 + 5.4 * math.sin(an) ** 0.8); r_ = RNG.uniform(0.24, 0.52)
    elipsoide('EV', RESINA, en(x + RNG.uniform(-0.12, 0.12), ZM + 0.1, y, RNG.random() * 3), (r_ * 1.1, r_ * 0.6, r_ * RNG.uniform(0.7, 1.2)), 2)
for x, y in ((-3.6, 1.2), (-3.2, 2.9), (1.2, 3.85), (3.5, 2.2), (3.75, 0.7)): elipsoide('EP', VERDE, en(x, ZM + 0.5, y), (0.16, 0.1, 0.22))
for k in range(9):                                                                   # las raíces, que salen serpenteando a la calle
    x, z = -3.0 + k * 0.75 + RNG.uniform(-0.2, 0.2), ZM; an = (k - 4) * 0.09; n = RNG.randint(8, 15)
    for j in range(n):
        an = an * 0.8 + RNG.uniform(-0.5, 0.5) + (k - 4) * 0.02; x2, z2 = max(-7.0, min(7.0, x + 0.85 * math.sin(an))), z + 0.85 * math.cos(an)
        barra('EV', RESINA, P(x, z, 0.03), P(x2, z2, 0.03), 0.3 * (1 - j / (n + 1))); x, z = x2, z2
print('SUELO', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 4. EL MERCADO
# ==================================================================================
AL_SUR = P(0, 1) - P(0, 0)
# Los puestos encendidos, a los dos lados de la boca y por toda la galería de Pike Place.
fachada('EP', PUESTOS, PI, (-8.0, ZM), (-BOCA - 0.4, ZM), [('flores', 3.4)], 4.0, AL_SUR)
fachada('EP', PUESTOS, PI, (BOCA + 0.4, ZM), (12.0, ZM), [(['pescado', 'verdura'], 3.4)], 4.0, AL_SUR)
ALA = [(XE, Z_ALA), (-4.0, Z_ALA), (4.6, Z_ALA), (8.8, -66.2), (19.6, -69.5), (36.0, -74.3), (78.0, -86.6), (104.0, -94.2)]      # el canto de la marquesina, como en el plano
MURO_A = [(XE, ZM), (-4.0, ZM), (4.6, ZM), (12.0, ZM), (20.6, -74.0), (37.0, -78.6), (79.0, -90.9), (104.6, -98.5)]
fachada('EP', PUESTOS, PI, (12.0, ZM), (20.6, -74.0), [(['verdura', 'flores'], 3.4)], 4.0, AL_SUR)
for (a, b) in zip(MURO_A[4:], MURO_A[5:]): fachada('EP', PUESTOS, PI, a, b, [(['fruta', 'pescado', 'flores', 'verdura'], 3.4)], 4.0, AL_SUR)
def bombillas (grupo, a, b, paso=0.55):
    l = math.hypot(b[0] - a[0], b[1] - a[1]); n = int(l / paso)
    for i in range(n):
        t = (i + 0.5) / n; c = P(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2]); e = [c + V((0.09 * math.cos(k * 2.09), 0.09 * math.sin(k * 2.09), 0)) for k in range(3)]; p = c - V((0, 0, 0.15))
        for k in range(3): cara(grupo, BOMBILLA, [e[k], e[(k + 1) % 3], p], hacia=(e[k] + e[(k + 1) % 3]) / 2 - c - V((0, 0, 0.03)))
for i, ((a, b), (c, d)) in enumerate(zip(zip(ALA, ALA[1:]), zip(MURO_A, MURO_A[1:]))):
    cerca = i < 4; g, ge, gp = ('P', 'EV', 'EP') if cerca else ('C', 'T', 'CP'); l = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, round(l / 4.0)); fu = (P((b[1] - a[1]), -(b[0] - a[0])) - P(0, 0)).normalized()
    if fu.y > 0: fu = -fu
    for k in range(n):                                                                # la chapa verde, a paños, y el canto con su moldura
        t0, t1 = k / n, (k + 1) / n; m_ = lambda p, q, t, h: P(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, h)
        cara(g, PIEL, [m_(a, b, t0, 4.25), m_(a, b, t1, 4.25), m_(c, d, t1, 4.75), m_(c, d, t0, 4.75)], uvs=PI.uvs('chapa'), hacia=ARRIBA)
        cara(ge, VERDE_M, [m_(a, b, t0, 3.72), m_(a, b, t1, 3.72), m_(a, b, t1, 4.25), m_(a, b, t0, 4.25)], hacia=fu); cara(ge, VERDE_M, [m_(a, b, t0, 3.72), m_(a, b, t1, 3.72), m_(c, d, t1, 3.72), m_(c, d, t0, 3.72)], hacia=ABAJO)
        for h in (3.74, 4.26): barra(ge, VERDE_C, m_(a, b, t0, h) + fu * 0.03, m_(a, b, t1, h) + fu * 0.03, 0.09)
        if not (abs(m_(a, b, t0, 0).x) < BOCA + 0.6): torno(ge, VERDE_M, M.Translation(m_(a, b, t0, 0.0) - fu * 0.3), [(0.26, 0.0), (0.2, 0.3), (0.12, 0.5), (0.11, 3.1), (0.2, 3.35), (0.24, 3.72)], lados=8, tapas=(False, False))
    bombillas(gp, (*a, 3.68), (*b, 3.68), 0.55 if cerca else 1.1)
    if cerca: bombillas(gp, ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, 3.68), ((b[0] + d[0]) / 2, (b[1] + d[1]) / 2, 3.68), 0.9)
# Las cubiertas de la galería: la del centro y la larga de Pike Place, con sus lucernas.
def cubre (grupo, pts, y, mat=AZOTEA):
    for t in tessellate_polygon([[P(*q) for q in pts]]): cara(grupo, mat, [P(*pts[i], y) for i in t], hacia=ARRIBA, baldosa=5.0)
cubre('P', [(-8.0, ZM), (12.3, ZM), (12.5, -106.0), (2.5, -106.0), (2.3, -89.5), (-4.8, -89.7), (-8.0, -89.7)], 4.76)
cubre('C', [(20.6, -74.0), (37.0, -78.6), (79.0, -90.9), (104.6, -98.5), (104.6, -105.0), (30.4, -105.0), (29.4, -76.5)], 5.2)
for k in range(5): q = local(44.0 + k * 11.0, -96.0, 0.28); dos_aguas('T', AZOTEA, q, -3.4, 3.4, -2.2, 2.2, 5.2, 1.5)
for x0, x1, z0, z1, h in ((-3.0, 1.2, -86.0, -80.0, 2.0), (4.4, 6.6, -98.0, -92.0, 1.5)): caja('C', AZOTEA, x0, x1, z0, z1, 4.7, 4.7 + h)
# EL RÓTULO: letras sueltas de chapa con su neón, en un armazón de hierro, y el reloj a la derecha.
ZR = -68.2; YR = 5.0
fila = lambda y, x: en(x, ZR + 0.16, y)
an_ = [rotulo('EP', NEON, t, fila(y, x), 1.75, ancho=w, grueso=0.2, canto=ROJO_L, g_canto='EV', letra='arialbd.ttf', fino=3) for t, y, x, w in (('PUBLIC', 10.1, -0.3, 7.2), ('MARKET', 7.85, -1.5, 8.2), ('CENTER', 5.6, 0.7, 7.6))]
for y in (5.35, 7.55, 9.8, 12.0): barra('EV', ACERO, P(-6.2, ZR, y), P(6.6, ZR, y), 0.13)
for k, x in enumerate((-6.2, -3.0, 0.2, 3.4, 6.6)):
    barra('EV', ACERO, P(x, ZR, 4.4), P(x, ZR, 12.0), 0.15); barra('EV', ACERO, P(x, ZR, 11.4), P(x, ZR - 3.2, 4.7), 0.11)
    if k < 4:
        for y0, y1 in ((5.35, 7.55), (7.55, 9.8), (9.8, 12.0)): barra('EV', ACERO, P(x, ZR, y0 if k % 2 else y1), P(x + 3.2, ZR, y1 if k % 2 else y0), 0.055)
CR_ = (4.85, 9.0); r_ = 1.62
torno('EV', ROJO_L, en(CR_[0], ZR + 0.1, CR_[1], 0.0, (math.pi / 2, 0.0)), [(r_ + 0.1, -0.24), (r_ + 0.1, 0.24)], lados=28, tapas=(True, True))
n_ = 28; u0, v0, u1, v1 = PI.cel['reloj']
for s in (1, -1):                                                                    # la esfera, redonda (un cuadrado enseñaba las esquinas)
    pts = [(math.cos(2 * math.pi * k / n_), math.sin(2 * math.pi * k / n_)) for k in range(n_)]
    cara('EP', PUESTOS, [P(CR_[0] + s * x * r_, ZR + 0.1 + s * 0.28, CR_[1] + y * r_) for x, y in pts], uvs=[((u0 + u1) / 2 + (u1 - u0) / 2 * x * 0.96, (v0 + v1) / 2 + (v1 - v0) / 2 * y * 0.96) for x, y in pts], hacia=AL_SUR * s)
for k in range(n_): a0, a1 = [2 * math.pi * (k + d) / n_ for d in (0, 1)]; barra('EP', NEON, P(CR_[0] + (r_ + 0.1) * math.cos(a0), ZR + 0.42, CR_[1] + (r_ + 0.1) * math.sin(a0)), P(CR_[0] + (r_ + 0.1) * math.cos(a1), ZR + 0.42, CR_[1] + (r_ + 0.1) * math.sin(a1)), 0.07)
# El cartel gris de FARMERS MARKET, sobre la entrada de la derecha, al sesgo.
GF = math.atan2(3.3, 10.8); FX_, FZ_ = 14.1, -67.85
q = local(FX_, FZ_, GF); cajon('EV', GRIS_R, q, -5.5, 5.5, -0.16, 0.12, 4.3, 5.95)
rotulo('EP', NEON, 'FARMERS  MARKET', en(FX_ + 0.14 * math.sin(GF), FZ_ + 0.14 * math.cos(GF), 4.68, GF), 0.86, ancho=10.0, grueso=0.08, canto=ROJO_L, g_canto='EV')
for h in (4.3, 5.95): barra('EP', NEON, q(-5.45, 0.16, h), q(5.45, 0.16, h), 0.05)
# LASALLE HOTEL: cuatro plantas crema, con su rótulo negro en vertical en la esquina.
def casa_de (planta, niveles, ancho, y0=0.0, grupo='C', corona=True, alto_c=0.9, sale=0.45, menos=()):
    """Un edificio por niveles, con su cornisa que sobresale y su antepecho."""
    for i, (a, b, d) in enumerate(lados_de(planta)):
        if i in menos: continue
        y = fachada(grupo, PIEL, PI, a, b, niveles, ancho, d, y0)
        if corona: fachada(grupo, PIEL, PI, [v + e * sale for v, e in zip(a, (d.x, -d.y))], [v + e * sale for v, e in zip(b, (d.x, -d.y))], [('cornisa', alto_c)], 3.7, d, y - 0.25)
    y = y0 + sum(h for _, h in niveles); f = corrida(planta, -sale) if corona else planta
    cubre('C', f, y + (alto_c - 0.25 if corona else 0.0)); return y + alto_c                # el tejado, en la ciudad: no gasta luz del juego
LASALLE = [(-8.0, -67.3), (-8.0, -103.7), (-27.0, -103.2), (-27.0, -67.3)]
casa_de(LASALLE, [('eco-b', 4.2), ('lasalle', 3.5), ('lasalle', 3.5), ('lasalle', 3.5)], 3.1, grupo='P', menos=(1,))
cubo('T', NEGRO, P(-7.0, -66.5, 10.2), (1.5, 0.35, 8.6))
for k, t in enumerate('LASALLE HOTEL'):
    if t != ' ': rotulo('T', BLANCO, t, en(-7.0, -66.3, 13.72 - k * 0.64), 0.48, grueso=0.03)
casa_de([(-27.0, -67.3), (-27.0, -76.1), (-45.0, -76.1), (-45.0, -67.3)], [('eco-b', 4.2), ('casa', 3.7), ('casa', 3.7)], 3.6)
# El LELAND: el del tejado con MEET THE PRODUCER.
LELAND = [(12.3, -71.5), (18.9, -73.4), (29.4, -76.5), (30.4, -106.0), (12.5, -106.0)]
yl = casa_de(LELAND, [('leland', 3.7), ('leland', 3.7)], 3.6, y0=4.6, grupo='P', menos=(3,))
GL = math.atan2(5.0, 17.1); q = local(20.9, -73.6, GL)
cajon('T', VERDE_C, q, -7.6, 7.6, -0.15, 0.15, yl + 0.5, yl + 2.5); rotulo('T', BLANCO, 'MEET THE PRODUCER', en(20.9 + 0.16 * math.sin(GL), -73.6 + 0.16 * math.cos(GL), yl + 0.95, GL), 1.1, ancho=13.6, grueso=0.06)
for a in (-7.0, -3.5, 0.0, 3.5, 7.0): barra('T', ACERO, q(a, -0.2, yl - 0.6), q(a, -0.2, yl + 2.5), 0.14); barra('T', ACERO, q(a, -0.2, yl + 2.2), q(a, -2.4, yl - 0.3), 0.09)
print('MERCADO', [round(a, 1) for a in an_], round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 5. LAS DOS ACERAS
# ==================================================================================
def planta_de (x, z):
    """El edificio del plano que pisa ese punto (o el más cercano)."""
    mejor = None
    for e in DATOS['edificios']:
        p = [tuple(q) for q in e['p']]
        if e.get('parte') or len(p) < 3: continue
        a, b, c, d = caja_de(p); l = math.hypot((a + b) / 2 - x, (c + d) / 2 - z) - (50.0 if dentro_de(p, x, z) else 0.0)
        if mejor is None or l < mejor[0]: mejor = (l, p[:-1] if p[0] == p[-1] else p)
    return mejor[1]
@vivo('cuelga')
def cesta (grupo, x, z, y):
    """Una cesta de flores colgada de la marquesina, como las del mercado en verano."""
    barra(grupo, ACERO, P(x, z, y + 0.25), P(x, z, y + 0.75), 0.03)
    follaje_suelto(grupo, random.choice(HOJA_F), x, z, y, 0.36, 0.3, 1, 15, 0.3)
    for k in range(9): a = k * 2.4; copa(grupo, FLORES[(k + int(abs(z))) % 6], x + 0.33 * math.cos(a), z + 0.33 * math.sin(a), y + 0.14 - 0.05 * (k % 4), 0.11, 0.09, sub=1, baila=0.1)
def marquesina (a, b, fuera, sale, alto, celda, grupo='P', cada=4.0, tirantes=True, focos=True):
    """La visera de la acera: a paños, con su canto verde, sus bombillas y los tirantes a la pared."""
    a, b = de_frente(a, b, fuera); l = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, round(l / 2.0)); f = (fuera.x, -fuera.y)
    m_ = lambda t, d, h: P(a[0] + (b[0] - a[0]) * t + f[0] * d, a[1] + (b[1] - a[1]) * t + f[1] * d, h)
    for k in range(n):
        t0, t1 = k / n, (k + 1) / n; cara(grupo, PIEL, [m_(t0, sale, alto), m_(t1, sale, alto), m_(t1, 0.02, alto + 0.35), m_(t0, 0.02, alto + 0.35)], uvs=PI.uvs(celda), hacia=ARRIBA)
    for h in (alto - 0.32, alto + 0.03): barra('EV', VERDE_C, m_(0, sale, h), m_(1, sale, h), 0.1)
    cara('EV', VERDE_M, [m_(0, sale, alto - 0.3), m_(1, sale, alto - 0.3), m_(1, sale, alto), m_(0, sale, alto)], hacia=fuera)
    for t in (0, 1): cara('EV', VERDE_M, [m_(t, 0, alto - 0.3), m_(t, sale, alto - 0.3), m_(t, sale, alto), m_(t, 0, alto + 0.35)], hacia=(m_(t, 0, 0) - m_(0.5, 0, 0)))
    if focos: q0, q1 = m_(0, sale - 0.05, alto - 0.36), m_(1, sale - 0.05, alto - 0.36); bombillas('EP', (q0.x, -q0.y, q0.z), (q1.x, -q1.y, q1.z), 0.8)
    if tirantes:
        for k in range(round(l / cada) + 1): t = min(0.995, max(0.005, k * cada / l)); barra('EV', ACERO, m_(t, sale - 0.1, alto), m_(t, 0.05, alto + 1.5), 0.05)
ESTE, SUR, OESTE = V((1, 0, 0)), V((0, -1, 0)), V((-1, 0, 0))
# El ECONOMY MARKET: madera verde y escaparates abajo, ladrillo ocre arriba, la visera de cristal y las cestas.
ECO = ['eco-a', 'eco-c', 'eco-b']
for a, b, d in (((XE, -61.5), (XE, -27.0), ESTE), ((XE, -27.0), (-46.0, -27.0), SUR)):
    y = fachada('P', PIEL, PI, a, b, [(ECO, 4.2), ('eco-alto', 4.4)], 3.9, d)
    fachada('P', PIEL, PI, [a[0] + d.x * 0.3, a[1] - d.y * 0.3], [b[0] + d.x * 0.3, b[1] - d.y * 0.3], [('cornisa', 0.7)], 3.7, d, y - 0.1)
cubre('C', [(XE + 0.3, -61.5), (XE + 0.3, -26.7), (-46.0, -26.7), (-46.0, -61.5)], 9.0)
fachada('C', PIEL, PI, (XE, -61.5), (-46.0, -61.5), [('eco-b', 4.2), ('eco-alto', 4.4)], 3.9, V((0, 1, 0)))
marquesina((XE, -61.3), (XE, -27.2), ESTE, 2.5, 3.9, 'cristal'); marquesina((XE, -26.9), (-46.0, -26.9), SUR, 2.3, 3.9, 'cristal')
for z in np.arange(-59.0, -28.0, 4.0): cesta('EV', XE + 2.2, float(z), 2.75)
for x0, x1, z0, z1, h in ((-22.0, -17.0, -40.0, -34.0, 2.0), (-19.0, -15.5, -55.0, -50.0, 1.5), (-34.0, -28.0, -52.0, -44.0, 2.4)): caja('C', AZOTEA, x0, x1, z0, z1, 9.0, 9.0 + h)
q = local(-15.0, -45.5, 0.0, 9.0); cajon('EV', VERDE_M, q, -0.12, 0.12, -5.2, 5.2, 1.0, 2.7)               # el rótulo del tejado, hacia la calle
for b in (-4.6, 0.0, 4.6): barra('EV', ACERO, q(0, b, 0.0), q(0, b, 2.7), 0.13)
rotulo('EP', BLANCO, 'ECONOMY  MARKET', en(-15.0 + 0.15, -45.5, 10.42, math.pi / 2), 0.9, ancho=9.4, grueso=0.05)
# El CORNER MARKET: tres plantas, la de arriba de grandes arcos.
ESQ = [(48.6, -60.2), (48.4, -27.8), (20.3, -28.6), (20.2, -39.2), (20.1, -52.1)]
casa_de(ESQ, [('esq-bajo', 4.4), ('esq-medio', 4.0), ('esq-arco', 5.2)], 4.7, grupo='P', menos=(0,), sale=0.35)
marquesina((20.2, -28.8), (20.1, -52.0), OESTE, 2.3, 3.75, 'chapa'); marquesina((20.3, -28.5), (48.2, -27.8), SUR, 2.3, 3.75, 'chapa')
nn = P(-8.1, -28.5) - P(0, 0); marquesina((20.3, -52.3), (48.4, -60.2), nn.normalized(), 2.3, 3.75, 'chapa', focos=True)
for x0, x1, z0, z1, h in ((26.0, 31.0, -48.0, -42.0, 2.4), (36.0, 40.0, -38.0, -33.0, 1.6)): caja('C', AZOTEA, x0, x1, z0, z1, 14.2, 14.2 + h)
rotulo('EP', NEON, 'CORNER MARKET', en(20.2 - 0.12, -40.3, 4.52, -math.pi / 2), 0.62, ancho=9.0, grueso=0.06)
# Y los de alrededor, cada uno con sus plantas.
casa_de(planta_de(66.0, -45.0), [('esq-bajo', 4.4), ('esq-medio', 4.0), ('esq-medio', 4.0)], 4.7)
for x, z, n_, bajo in ((100.0, -45.0, 4, 'esq-bajo'), (-18.0, 14.0, 2, 'eco-a'), (20.0, 14.0, 1, 'eco-b'), (38.0, 14.0, 1, 'eco-a'), (100.0, 14.0, 3, 'eco-b'), (105.0, 52.0, 3, 'eco-b'), (30.0, 45.0, 1, 'eco-b'), (30.0, 61.0, 6, 'eco-b')):
    casa_de(planta_de(x, z), [(bajo, 4.2)] + [('casa', 3.7)] * n_, 3.6)
casa_de(planta_de(100.0, -71.0), [('esq-bajo', 4.4)], 4.7)
for (x, z), h, m_ in (((-30.0, 50.0), 78.0, TORRES[2]), ((70.0, 50.0), 134.0, TORRES[0])):
    for e in DATOS['edificios']:
        p = [tuple(q) for q in e['p']]
        if e.get('parte') and (e.get('n') or 0) > 20 and dentro_de(p, x, z): muros('C', m_, p, 0.0, h, vano=3.4, planta=3.4); cubre('C', p if p[0] != p[-1] else p[:-1], h); break
casa_de(planta_de(-60.0, 52.0), [('eco-b', 4.2), ('casa', 3.7), ('casa', 3.7)], 3.6)
def trastos (x0, x1, z0, z1, y, n, semilla):
    """Lo que hay en un tejado de aquí: el aire acondicionado, las claraboyas, los respiraderos y sus tubos."""
    RT = random.Random(semilla)
    for k in range(n):
        x, z = RT.uniform(x0, x1), RT.uniform(z0, z1); q = local(x, z, RT.choice((0.0, math.pi / 2)), y); t = k % 4
        if t == 0: cajon('T', GRIS_R, q, -1.3, 1.3, -0.9, 0.9, 0.25, 1.6); cajon('T', ACERO, q, -0.9, 0.9, -0.92, 0.92, 0.5, 1.3, tapa=False); torno('T', ACERO, M.Translation(q(0, 0, 1.6)), [(0.6, 0.0), (0.6, 0.16)], lados=10, tapas=(False, True))
        elif t == 1: dos_aguas('T', GRIS_R, q, -1.2, 1.2, -2.2, 2.2, 0.4, 0.6); cajon('T', BLANCO, q, -1.25, 1.25, -2.25, 2.25, 0.0, 0.4, tapa=False)
        elif t == 2: [torno('T', BLANCO, M.Translation(q(b, 0, 0)), [(0.16, 0.0), (0.16, 1.0), (0.3, 1.05), (0.3, 1.2), (0.0, 1.35)], lados=8, tapas=(False, False)) for b in (-0.8, 0.5)]
        else: barra('T', BLANCO, q(-2.6, 0, 0.3), q(2.6, 0, 0.3), 0.3); barra('T', BLANCO, q(2.5, 0, 0.3), q(2.5, 0, 1.4), 0.3)
for a in ((13.5, 28.0, 0.0, 29.0, 8.45, 7, 1), (31.0, 45.0, 0.0, 29.0, 8.45, 6, 2), (15.0, 45.0, 38.0, 51.0, 8.45, 7, 3), (-25.0, -12.0, 0.0, 28.0, 12.1, 6, 4), (-42.0, -15.0, -58.0, -30.0, 9.0, 9, 5), (-25.0, -10.0, -101.0, -70.0, 15.3, 7, 6), (23.0, 46.0, -55.0, -31.0, 14.2, 7, 7), (14.5, 28.0, -103.0, -80.0, 12.6, 6, 8)): trastos(*a)
print('ACERAS', round(time.time() - H.E.t0, 1), 's')

# El ruedo de la base alien, en la acera de la derecha.
torno('P', ACERA, en(BASE[0], BASE[1]), [(5.2, 0.0), (5.2, 0.3), (4.8, 0.3)], lados=32, u_rep=12, v_m=1.5, tapas=(False, True))
for i in range(32):
    a0, a1 = 2 * math.pi * i / 32, 2 * math.pi * (i + 1) / 32; cara('EP', VERDE, [P(BASE[0] + r * math.cos(a_), BASE[1] + r * math.sin(a_), 0.33) for r, a_ in ((4.6, a0), (4.6, a1), (4.42, a1), (4.42, a0))], hacia=ARRIBA)
def farola (grupo, ge, x, z, y=0.0):
    """La farola de racimo del mercado: cinco globos."""
    torno(grupo, VERDE_M, en(x, z, y), [(0.24, 0.0), (0.2, 0.35), (0.1, 0.6), (0.07, 3.6), (0.11, 3.7), (0.05, 4.3)], lados=7, tapas=(False, True))
    for k in range(4): a = math.pi / 4 + k * math.pi / 2; c = (x + 0.48 * math.cos(a), z + 0.48 * math.sin(a)); barra(grupo, VERDE_M, P(x, z, y + 3.6), P(*c, y + 3.7), 0.06); elipsoide(ge, GLOBO, en(*c, y + 3.95), (0.2, 0.2, 0.22), 2)
    elipsoide(ge, GLOBO, en(x, z, y + 4.55), (0.23, 0.23, 0.25), 2)
for x, z in ((-8.9, -32.0), (-8.9, -44.0), (-8.9, -56.0), (8.5, 2.5), (-8.7, 2.5), (10.4, -32.0), (10.2, -52.5)): farola('EV', 'EP', x, z)
def semaforo (grupo, x, z, giro):
    q = local(x, z, giro); barra(grupo, ACERO, q(0, 0, 0), q(0, 0, 4.3), 0.13)
    cajon(grupo, NEGRO, q, -0.17, 0.17, 0.1, 0.38, 3.2, 4.2)
    for k, m_ in enumerate((VERDE_C, FLORES[2], ROJO_L)): elipsoide(grupo, m_, M.Translation(q(0, 0.4, 3.38 + k * 0.31)), (0.11, 0.06, 0.11), 1)
for x, z, g in ((-10.0, -21.9, 0.0), (10.3, -21.9, 0.0), (-7.6, -4.3, 0.0), (9.2, -4.3, 0.0)): semaforo('EV', x, z, g)
def cubo_flores (grupo, x, z, y=0.0, k=0):
    torno(grupo, (BLANCO, VERDE_C, ACERO)[k % 3], en(x, z, y), [(0.15, 0.0), (0.2, 0.36)], lados=8, tapas=(False, True)); follaje_suelto(grupo, HOJA_F[k % 2], x, z, y + 0.44, 0.2, 0.16, 1, 9, 0.24)
    for i in range(6): a = i * 1.05 + k; copa(grupo, FLORES[k % 6], x + 0.14 * math.cos(a), z + 0.14 * math.sin(a), y + 0.6 + 0.05 * (i % 2), 0.085, 0.075, sub=1, baila=0.12)
k_ = 0
for f in range(3):                                                                   # el puesto de flores: tres gradas de cubos contra la pared
    x = -11.75 + f * 0.5; h = 0.9 - f * 0.45
    if h > 0: caja('EV', MADERA, x - 0.25, x + 0.25, -57.4, -48.6, 0.0, h, baldosa=2.0)
    for z in np.arange(-57.1, -48.7, 0.52): cubo_flores('EV', x, float(z) + 0.1 * (f % 2), h, k_ // 3 + f); k_ += 1
# El PESCADO: el mostrador de hielo con su toldo a rayas, donde se tiran los salmones.
caja('EV', VERDE_M, 11.4, 13.2, -58.2, -51.4, 0.0, 0.85, baldosa=2.0); cara('EV', HIELO, [P(11.3, -58.3, 0.88), P(11.3, -51.3, 0.88), P(13.2, -51.3, 1.4), P(13.2, -58.3, 1.4)], hacia=V((-1, 0, 2))); cara('EV', BLANCO, [P(11.3, -58.3, 0.5), P(11.3, -51.3, 0.5), P(11.3, -51.3, 0.88), P(11.3, -58.3, 0.88)], hacia=OESTE)
RG = random.Random(5)
for i in range(46):
    x, z = RG.uniform(11.5, 12.9), RG.uniform(-58.0, -51.6); y = 0.93 + (x - 11.3) / 1.9 * 0.52; g = RG.uniform(-0.5, 0.5); m_ = PECES[0 if i % 3 else 1]
    elipsoide('EV', m_, en(x, z, y, g), (0.075, 0.3, 0.06), 1); q = local(x, z, g, y); cara('EV', m_, [q(0, 0.26, 0.01), q(-0.09, 0.42, 0.01), q(0.09, 0.42, 0.01)], hacia=ARRIBA)
for i in range(9): x, z = RG.uniform(11.5, 12.6), -54.8 + RG.uniform(-0.6, 0.6); elipsoide('EV', PECES[2], en(x, z, 0.98 + (x - 11.3) * 0.27), (0.14, 0.11, 0.07), 1)
@vivo('tela', r'^toldo')
def toldo_pez (grupo):
    for k in range(10):
        z0, z1 = -58.6 + k * 0.76, -57.84 + k * 0.76; m_ = TELAS_[k % 2]; cara(grupo, m_, [P(10.7, z0, 2.5), P(10.7, z1, 2.5), P(13.5, z1, 3.1), P(13.5, z0, 3.1)], hacia=ARRIBA); cara(grupo, m_, [P(10.7, z0, 2.5), P(10.7, z1, 2.5), P(10.68, (z0 + z1) / 2, 2.2)], hacia=OESTE)
    for x, h in ((10.8, 2.5), (13.4, 3.1)):
        for z in (-58.4, -51.3): barra(grupo, ACERO, P(x, z, 0.0), P(x, z, h), 0.07)
toldo_pez('EV')
def rachel (x, z, g):
    """Rachel, la cerdita de bronce que hace de hucha del mercado."""
    q = local(x, z, g, 0.16); torno('EV', ACERA, en(x, z), [(0.95, 0.0), (0.95, 0.16)], lados=16, tapas=(False, True)); m = lambda a, b, h: M.Translation(q(a, b, h)) @ M.Rotation(g, 4, 'Z')
    elipsoide('EV', BRONCE, m(0, 0, 0.66), (0.37, 0.66, 0.36), 2); elipsoide('EV', BRONCE, m(0, 0.3, 0.7), (0.35, 0.42, 0.34), 2); elipsoide('EV', BRONCE, m(0, 0.72, 0.78), (0.25, 0.27, 0.24), 2)
    barra('EV', BRONCE, q(0, 0.86, 0.73), q(0, 1.06, 0.7), 0.19)
    for s in (-1, 1):
        cara('EV', BRONCE, [q(s * 0.05, 0.66, 0.98), q(s * 0.24, 0.62, 0.95), q(s * 0.2, 0.84, 1.02)], hacia=ARRIBA); cara('EV', BRONCE, [q(s * 0.05, 0.66, 0.98), q(s * 0.24, 0.62, 0.95), q(s * 0.18, 0.6, 1.14)], hacia=q(0, 1, 0.3) - q(0, 0, 0))
        for b in (-0.42, 0.36): torno('EV', BRONCE, M.Translation(q(s * 0.2, b, 0.0)), [(0.09, 0.0), (0.08, 0.16), (0.13, 0.45)], lados=8, tapas=(False, False))
    for k in range(5): barra('EV', BRONCE, q(0.05 * math.sin(k * 1.6), -0.64 - k * 0.03, 0.76 + 0.03 * k), q(0.05 * math.sin(k * 1.6 + 1.6), -0.67 - k * 0.03, 0.79 + 0.03 * k), 0.045)
rachel(8.9, -63.6, 0.5)
# Terrazas con sus sombrillas rojas, el quiosco de información, los cajones de periódicos y lo que quedó atrás.
for x, z, c in ((17.2, -33.0, (0, 0)), (14.6, -36.2, (0, 0)), (-11.2, -24.4, (0, 0)), (17.0, -61.6, (1.35, 0.3))): sombrilla('EV', x, z, 0.0 if c[0] < 1 else 0.5, TELAS_[0], c, TELAS_[0], r=1.5, alto=2.5); mesa('EV', x, z, 0.0, 3, ACERO, caida=c[0] > 1)
q = local(12.9, -29.4, 0.0); cajon('EV', VERDE_M, q, -1.3, 1.3, -1.1, 1.1, 0.0, 1.05); cajon('EV', VERDE_C, q, -1.5, 1.5, -1.3, 1.3, 2.35, 2.7); dos_aguas('EV', VERDE_M, q, -1.55, 1.55, -1.35, 1.35, 2.7, 0.6)
for a in (-1.2, 1.2):
    for b in (-1.0, 1.0): barra('EV', VERDE_M, q(a, b, 1.0), q(a, b, 2.4), 0.12)
cajon('EV', HONDO_1, q, -1.0, 1.0, -0.8, 0.8, 1.0, 2.35)
rotulo('EP', BLANCO, 'INFO', en(12.9, -29.4 + 1.33, 2.4), 0.24, grueso=0.02)
for k, m_ in enumerate((FLORES[2], ROJO_L, PECES[0], VERDE_C)): q = local(10.9 + k * 0.62, -25.6, 0.1 * (k % 2)); cajon('EV', m_, q, -0.25, 0.25, -0.22, 0.22, 0.35, 1.15); cajon('EV', ACERO, q, -0.1, 0.1, -0.1, 0.1, 0.0, 0.35); cara('EP', HONDO_2, [q(-0.19, 0.23, 0.68), q(0.19, 0.23, 0.68), q(0.19, 0.23, 1.05), q(-0.19, 0.23, 1.05)], hacia=SUR)
def pizarra (x, z, g):
    """El caballete de la acera, con lo que había hoy."""
    for s in (-1, 1): q = local(x, z, g + (0 if s > 0 else math.pi)); cara('EV', PIEL, [q(-0.4, 0.34, 0.0), q(0.4, 0.34, 0.0), q(0.4, 0.03, 1.15), q(-0.4, 0.03, 1.15)], uvs=PI.uvs('pizarra'), hacia=q(0, 1, 0.2) - q(0, 0, 0))
for x, z, g in ((-9.9, -46.3, 0.5), (-10.2, -38.0, 0.3), (10.6, -49.8, -0.4), (16.6, -29.6, 0.1), (-9.0, 0.6, 0.4)): pizarra(x, z, g)
q = local(-11.3, -34.2, math.pi / 2)                                                 # el piano de la acera, que aquí siempre toca alguien
cajon('EV', MADERA_O, q, -0.75, 0.75, -0.3, 0.25, 0.1, 1.25); cajon('EV', MADERA_O, q, -0.75, 0.75, 0.25, 0.6, 0.62, 0.74); cara('EV', BLANCO, [q(-0.68, 0.3, 0.75), q(0.68, 0.3, 0.75), q(0.68, 0.56, 0.75), q(-0.68, 0.56, 0.75)], hacia=ARRIBA)
for k in range(14):
    if k % 7 not in (2, 6): cajon('EV', NEGRO, q, -0.6 + k * 0.095, -0.55 + k * 0.095, 0.3, 0.46, 0.75, 0.77)
for a in (-0.7, 0.7): barra('EV', MADERA_O, q(a, 0.55, 0.0), q(a, 0.55, 0.64), 0.09)
cubo('EV', MADERA_O, P(-9.9, -34.9, 0.2), (0.7, 0.36, 0.36), 0.5)
# Coches: uno volcado, el de la policía, un taxi amarillo y el autobús parado en la avenida.
POLI = material('chapa-poli', color=(0.02, 0.035, 0.11), rug=0.35); TAXI = material('chapa-taxi', color=(0.72, 0.4, 0.02), rug=0.4); BUS = material('chapa-bus', color=(0.03, 0.14, 0.11), rug=0.5)
autos.auto('EV', -13.0, -16.4, 1.35, 0.0, 'todoterreno', chapa=POLI); cubo('EP', NEON, P(-13.25, -16.4, 2.02), (0.5, 0.26, 0.14)); cubo('EP', material('brillo-azul', color=(0.1, 0.3, 1.0), emite=1.8), P(-12.6, -16.4, 2.02), (0.5, 0.26, 0.14))
autos.auto('EV', 12.2, -9.4, 1.9, 0.0, 'berlina', chapa=TAXI); autos.auto('EV', 15.5, -17.6, 1.45, 0.0, 'utilitario', quemado=True); autos.autobus('EV', -23.0, -9.2, math.pi / 2, 0.0, chapa=BLANCO, franja=BUS); autos.auto('EV', 23.5, -9.6, 1.5, 0.0, 'furgoneta', chapa=BLANCO)
for x, z, g, n in ((-9.4, 3.9, 0.15, 4), (9.9, 4.2, -0.2, 4), (-9.6, -26.9, 1.2, 3)): sacos('EV', x, z, g, 0.0, n, 3)
for x, z, n in ((-10.9, -44.6, 3), (15.2, -56.6, 5), (14.9, -50.6, 3), (-10.8, -60.4, 4), (16.8, -38.6, 2)): cajas('EV', x, z, 0.0, n, MADERA)
bidon('EV', 9.6, -35.6); escombro('EV', [ACERA, LADRILLO], -10.4, -40.8, 1.0, 8)
for x, z, t in ((14.6, -3.7, 0.72), (-12.6, -3.7, 0.72), (16.2, -24.0, 0.66), (-16.4, -23.8, 0.7)):
    copudo('EV', x, z, 0.0, t, 2, COPAS, alto=3.9); torno('EV', ACERO, en(x, z), [(0.7, 0.03), (0.0, 0.03)], lados=12, tapas=(False, False))
comprobar_paso(('EP', 'P', 'EV', 'GP'), z_lejos=-64.5)
print('CALLE', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 6. LO DEMÁS: LA CUESTA, LOS MUELLES, LA NORIA, LA BAHÍA Y LAS OLÍMPICAS
# ==================================================================================
base_de = lambda x, z: 0.0 if z > borde(x) else abajo(x, z)
n_ed = 0
for e in DATOS['edificios']:
    p = [tuple(q) for q in e['p']]; p = p[:-1] if p[0] == p[-1] else p
    if len(p) < 3: continue
    x0, x1, z0, z1 = caja_de(p); cx, cz = (x0 + x1) / 2, (z0 + z1) / 2; an = math.degrees(math.atan2(cx - 24.0, 75.0 - cz))
    if e['a'] < 45 or cz > 70.0 or not -58 < an < 50 or (-47.0 < cx < 126.0 and cz > -109.0): continue
    if e.get('parte') and (e.get('n') or 0) < 9: continue
    y0 = min(base_de(*q) for q in p); n_p = e.get('n') or 0; h = e.get('h') or 0; h = h if h > 4 else (n_p or random.choice((2, 3, 4, 5))) * 3.5 + 1.0
    agua_ = cz < -228 and cx < 250; h = min(h, 13.0) if agua_ else h
    d = math.hypot(cx, cz + 60.0); g = 'C' if d < 190.0 else 'T'
    m_ = TORRES[n_ed % 3] if h > 60 else (FACHADAS[3] if agua_ else FACHADAS)
    muros(g, m_, p, y0, y0 + h, vano=3.3, planta=3.4)
    if agua_ and len(p) < 7 and e['a'] > 500: y_t = y0 + h; s_ = cubierta('T', AZOTEA, p, y_t, e['a'], alero=0.5, pend=0.35)
    else:
        for t in tessellate_polygon([[P(*q) for q in p]]):
            pts = [P(*p[i], y0 + h) for i in t]
            if (pts[1] - pts[0]).cross(pts[2] - pts[0]).length > 0.05: cara('T', AZOTEA, pts, hacia=ARRIBA, baldosa=6.0)
        if d < 260 and e['a'] > 250 and h > 8: caja('T', AZOTEA, cx - 2.2, cx + 2.2, cz - 1.8, cz + 1.8, y0 + h, y0 + h + 2.4) if dentro_de(p, cx, cz) else None
    n_ed += 1
print('EDIFICIOS', n_ed)
for m_ in DATOS['muelles']:                                                         # las tarimas de los muelles
    p = [tuple(q) for q in m_]; p = p[:-1] if p[0] == p[-1] else p
    if len(p) < 3 or abs(p[0][0]) > 950: continue
    for t in tessellate_polygon([[P(*q) for q in p]]): cara('T', MADERA, [P(*p[i], -22.7) for i in t], hacia=ARRIBA, baldosa=4.0)
    for a, b, d in lados_de(p): cara('T', MADERA_O, [P(*a, AGUA_Y - 0.5), P(*b, AGUA_Y - 0.5), P(*b, -22.7), P(*a, -22.7)], hacia=d)
# La GRAN NORIA del muelle 57: 53 metros, en su sitio y con su giro.
NX, NZ = DATOS['sitios']['Seattle Great Wheel']; NR, NY = 24.5, 4.5; GN_ = math.pi / 2 - 0.12; qn = local(NX, NZ, GN_)
for s in (-1.6, 1.6):
    for i in range(42):
        a0, a1 = [2 * math.pi * (i + d) / 42 for d in (0, 1)]; barra('T', BLANCO, qn(NR * math.cos(a0), s, NY + NR * math.sin(a0)), qn(NR * math.cos(a1), s, NY + NR * math.sin(a1)), 0.42)
        if i % 2 == 0: barra('T', BLANCO, qn(0, s * 0.6, NY), qn(NR * math.cos(a0), s, NY + NR * math.sin(a0)), 0.2)
    for b in (-9.0, 9.0): barra('T', BLANCO, qn(b, s * 3.2, -22.7), qn(0, s * 1.2, NY), 1.0)
for i in range(42):
    a = 2 * math.pi * i / 42; c = qn((NR + 1.1) * math.cos(a), 0, NY + (NR + 1.1) * math.sin(a)); cubo('T', BLANCO if i % 7 else ROJO_L, c, (1.5, 1.9, 1.9), GN_)
    barra('CP', BOMBILLA if i % 2 else NEON, qn(NR * 0.55 * math.cos(a), 1.9, NY + NR * 0.55 * math.sin(a)), qn(NR * 0.97 * math.cos(a), 1.9, NY + NR * 0.97 * math.sin(a)), 0.16)
torno('T', BLANCO, M.Translation(qn(0, 0, NY)) @ M.Rotation(GN_, 4, 'Z') @ M.Rotation(math.pi / 2, 4, 'X'), [(1.6, -2.4), (1.6, 2.4)], lados=12, tapas=(True, True))
def transbordador (x, z, g, L=62.0):
    """El ferry blanco y verde de Washington State: dos proas iguales, dos cubiertas y la chimenea."""
    m = marca(); q = local(x, z, g, AGUA_Y); A = 11.0
    casco = [(-L, 0.0), (-L * 0.8, A * 0.82), (-L * 0.55, A), (L * 0.55, A), (L * 0.8, A * 0.82), (L, 0.0), (L * 0.8, -A * 0.82), (L * 0.55, -A), (-L * 0.55, -A), (-L * 0.8, -A * 0.82)]
    for a, b in zip(casco, casco[1:] + casco[:1]):
        c = q((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) - q(0, 0)
        for y0, y1, m_ in ((-0.5, 2.6, BLANCO), (2.6, 3.5, VERDE_M), (3.5, 8.0, BLANCO)): cara('T', m_, [q(*a, y0), q(*b, y0), q(*b, y1), q(*a, y1)], hacia=c)
    cara('T', GRIS_R, [q(*c, 8.0) for c in casco], hacia=ARRIBA)
    for a0, a1, b, y0, y1, m_ in ((-L * 0.66, L * 0.66, A * 0.86, 8.0, 11.4, BLANCO), (-L * 0.5, L * 0.5, A * 0.7, 11.4, 14.4, BLANCO), (-L * 0.56, -L * 0.44, A * 0.6, 14.4, 17.2, BLANCO), (L * 0.44, L * 0.56, A * 0.6, 14.4, 17.2, BLANCO), (-4.0, 4.0, 2.6, 14.4, 20.5, VERDE_M)): cajon('T', m_, q, a0, a1, -b, b, y0, y1, techo=GRIS_R)
    for a0, a1, b, y0, y1 in ((-L * 0.64, L * 0.64, A * 0.87, 9.2, 10.5), (-L * 0.48, L * 0.48, A * 0.71, 12.3, 13.5), (-L * 0.6, L * 0.6, A * 1.005, 4.6, 6.6)): cajon('T', HONDO_1, q, a0, a1, -b, b, y0, y1, tapa=False)
    for k in range(26):
        for s in (1, -1): cubo('T', BLANCO, q(-L * 0.6 + k * L * 1.2 / 25, s * A, 5.6), (0.8, 0.5, 2.4), g)
    marcar_movida(m, 'flota')
transbordador(-430.0, -930.0, 0.35); transbordador(-60.0, -1650.0, 2.9)
def carguero (x, z, g, L=110.0):
    m = marca(); q = local(x, z, g, AGUA_Y); RC = random.Random(3); cajon('T', ROJO_L, q, -L, L, -15, 15, -0.5, 3.0); cajon('T', HONDO_2, q, -L, L * 0.97, -15, 15, 3.0, 12.0, techo=GRIS_R); cajon('T', BLANCO, q, -L * 0.82, -L * 0.7, -14, 14, 12.0, 38.0)
    for k in range(13): cajon('T', RC.choice((TELAS_[0], PECES[0], POLI, VERDE_C, TAXI, BLANCO)), q, -L * 0.62 + k * 12.6, -L * 0.62 + k * 12.6 + 12.0, -14, 14, 12.0, 12.0 + RC.choice((8, 11, 14, 17)))
    marcar_movida(m, 'flota')
carguero(-900.0, -1900.0, 0.5); carguero(520.0, -2050.0, 2.7)
for x, z, g in ((-300.0, -620.0, 0.6), (-210.0, -760.0, 2.2), (120.0, -900.0, 1.1), (-620.0, -700.0, 2.6)):                                                 # veleros
    m = marca(); q = local(x, z, g, AGUA_Y); cajon('T', BLANCO, q, -6.0, 6.0, -1.6, 1.6, -0.3, 1.5); barra('T', BLANCO, q(0.6, 0, 1.0), q(0.6, 0, 17.0), 0.25)
    for s in (1, -1): cara('T', BLANCO, [q(0.3, 0.04 * s, 2.4), q(-5.4, 0.04 * s, 2.4), q(0.3, 0.04 * s, 16.4)], hacia=q(0, s, 0) - q(0, 0, 0)); cara('T', BLANCO, [q(1.0, 0.04 * s, 14.0), q(5.8, 0.04 * s, 1.8), q(1.0, 0.04 * s, 2.0)], hacia=q(0, s, 0) - q(0, 0, 0))
    marcar_movida(m, 'flota')
for k in range(5):                                                                   # las grúas naranjas del puerto, al sur
    q = local(-980.0 - k * 46.0, -760.0 - k * 26.0, 0.5, -22.5)
    for a in (-12.0, 12.0):
        for b in (-9.0, 9.0): barra('T', FLORES[5], q(a, b, 0), q(a, b, 46.0), 2.2)
    barra('T', FLORES[5], q(-30.0, 0, 46.0), q(58.0, 0, 46.0), 3.4); barra('T', FLORES[5], q(-2.0, 0, 46.0), q(-2.0, 0, 70.0), 2.0); barra('T', FLORES[5], q(-2.0, 0, 70.0), q(54.0, 0, 47.0), 1.0)
for x, z in [tuple(a) for a in DATOS['arboles']]:
    if z < 60 and not (-47 < x < 126 and z > -109) and -60 < math.degrees(math.atan2(x - 24, 75 - z)) < 50: copudo('T', x, z, base_de(x, z), random.uniform(0.9, 1.3), 1, COPAS)
for x in list(range(-150, -24, 13)) + list(range(30, 160, 13)):                       # los plátanos de la Primera Avenida
    for z in (-23.4, -3.7): copudo('T', x + random.uniform(-1, 1), z, 0.0, random.uniform(0.75, 0.95), 1, COPAS)
for k, x in enumerate((-58.0, -51.0, -44.5, -37.0, 31.0, 37.5, 45.0, 58.0, 66.0, 75.0, 90.0)): autos.sencillo('T', x, -18.9 if k % 3 else -7.0, math.pi / 2)
for k in range(16): autos.sencillo('T', -105.0 + k * 13.5, -110.4 - 5.5 * (k % 2), math.pi / 2, base_de(0.0, -112.0))
for k in range(22): autos.sencillo('T', -230.0 + k * 21.0, -184.0 - 7.0 * (k % 2), math.pi / 2 + 0.02, -22.45)
# Al otro lado de la bahía: West Seattle, Bainbridge y, detrás, las Olímpicas.
RM = random.Random(8); filo = lambda a, b, n, h0, h1: [(a + (b - a) * i / (n - 1), 0.0 if i in (0, n - 1) else RM.uniform(h0, h1)) for i in range(n)]
cordillera('T', [ISLA, ISLA], filo(-900, 900, 22, 45, 85), -1750.0, -2050.0, 260.0, AGUA_Y - 1.0, nx=60, nz=4, giro=0.5)
cordillera('T', [ISLA, ISLA], filo(-1500, 1500, 34, 26, 58), 300.0, -2650.0, 220.0, AGUA_Y - 1.0, nx=90, nz=4, giro=0.05)
cordillera('T', LEJOS, filo(-2600, 2600, 74, 120, 330), -200.0, -3130.0, 420.0, AGUA_Y - 1.0, nx=300, nz=8, giro=0.0, corte=0.36, espolon=0.5)
cupula('CP', CIELO, 3300.0, 0.0, -80.0)
print('CIUDAD hecha', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 7. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'P': ('luzS-pista', 'atlas', 'luzS'),
        'GP': ('luzG-plaza', 'planta', 'luzG'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'C': ('luzC', 'atlas', 'luzC'),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-seattle', ['P', 'GP', 'EV', 'EP']), ('lugar-seattle-ciudad', ['C', 'G', 'T', 'CP'])],
    # Lluvia: casi todo es cielo gris, y un sol blanco, flojo y muy ancho (sombras blandas).
    sol_hacia=SOL, sol_color=(1.0, 0.95, 0.88), sol_fuerza=3.0, sol_ancho=20.0, cielo_fuerza=0.18, cielo_altura=40, cielo_giro=150,
    escala=1.3, satura=0.5, no_alumbran=('CP',), suaves=('monte-lejos', 'monte-isla', 'bronce', 'resina', 'globo'), fundir=True)
