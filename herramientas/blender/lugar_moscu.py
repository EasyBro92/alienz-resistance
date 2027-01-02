# Moscú: la Plaza Roja nevada, con San Basilio al fondo.
#   blender -b -P herramientas/blender/lugar_moscu.py              (entero)
#   blender -b -P herramientas/blender/lugar_moscu.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_moscu.py -- --reusar  (retocar la luz)
#
# Sitio, entrada y hora elegidos por mí (Isidro, 10/10/2026: «elige tú y sigue sin
# parar»): un día de invierno con el sol bajo. Es la misión de LA MADRE del norte, y «la
# señal sale de debajo del Kremlin»: los alienz suben DE DEBAJO de la catedral.
#
# REHECHA ENTERA el 02/01/2027 sobre el PLANO REAL (datos/moscu.mjs → moscu.json, de
# OpenStreetMap, que trae San Basilio torre a torre). La de antes era un zócalo cuadrado con
# nueve cilindros iguales encima, y la muralla pegada a la pista para que cupiera. Ahora:
#   · SAN BASILIO como es: girada 21°, el bajo de arcos, la galería que la rodea con su
#     tejado de chapa verde, los porches de las escaleras con su tienda, las cuatro torres
#     grandes en cruz y las cuatro pequeñas en las diagonales, cada una con el perfil medido
#     (radio a cada altura) y SU cúpula: la azul y blanca delante, la verde y crema
#     retorcida a la izquierda, la de puntas rojas y verdes a la derecha… La capilla del
#     santo y el campanario, aparte, en su sitio.
#   · Delante, el monumento a Minin y Pozharski (su sitio, sacado de tres fotos), que ha
#     quedado colgado sobre la boca por donde salen: la rampa de ±7,6 que baja 4,6 m.
#   · La plaza mide lo que mide: la muralla del Kremlin a 64 m, con la Spásskaya (71 m),
#     las tribunas y el mausoleo; enfrente, los GUM; en medio, la feria de invierno con su
#     pista de hielo, que se monta ahí cada año.

import os, sys, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import Plano, Huellas, vn, vn_np, fbm, mt, abeto_rico, sacos, cajas, bidon, guirnalda, escombro, tejar, torre
from plano_real import *
import autos
H.EMPAQUE = 'estantes'
DATOS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'datos', 'moscu.json'), encoding='utf8'))

SOL = (-0.4, 0.34, 0.85)                 # sol de invierno: bajo, a la espalda y algo a la izquierda
iniciar('moscu', 3423, eje=(0.0, -80.0), encendidas=0.06, reflejo=(0.2, 0.2, 0.24))

ZANJA = 7.6
Z_BOCA, Z_PIE = -62.0, -78.0
HONDO = 4.6
BASE = (12.6, -44.0)
GIRO = math.atan2(-0.358, 0.934)         # la catedral, girada como en el plano
CX, CZ = 0.1, -112.1                     # su torre central
QB = local(CX, CZ, GIRO)                 # (a, b, alto): a hacia el Kremlin, b hacia la plaza
def LW (a, b):
    """De los ejes de la catedral a los del juego (x, z)."""
    c, s = math.cos(GIRO), math.sin(GIRO)
    return CX + a * c + b * s, CZ - a * s + b * c

# ==================================================================================
# 1. EL SUELO
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -9.2, 9.2, Z_BOCA, 12.0
VERJA = [(12.0, -74.8), (-33.0, -97.4), (-34.3, -108.0), (-34.0, -118.0), (-30.5, -131.0), (-22.0, -146.0), (-12.0, -158.0), (38.0, -128.0)]      # el jardín de la catedral
def adoquin (p):
    """El empedrado de la plaza con la nieve pisada: limpia a los lados, sucia donde se anda y
    metida entre las piedras. El ruido va en metros del mundo, para que pista y plaza casen."""
    N = lambda s, o=0.0: vn_np(p.mx / s + o, p.mz / s + o * 1.7)
    c = p.foto('cobblestone_floor_04', 0xa29c94, 0.9)
    l = c.mean(axis=2); m = float(l.mean())
    limpia, sucia = p.foto('snow_02', 0xe8ecf4, 0.5), p.foto('snow_02', 0xbfc0c6, 0.7)
    p.a = c * (0.88 + 0.24 * N(6.0, 3.0))[..., None]
    p.pinta(np.clip((0.96 * m - l) / (0.3 * m), 0, 1) * 0.8, sucia)                       # la junta guarda la nieve
    d = np.abs(p.mx)
    cubre = 0.48 * N(8.5) + 0.3 * N(3.1, 5.0) + 0.16 * N(1.0, 9.0) + 0.06 * N(0.35, 2.0) + 0.24 * np.clip((d - 2.5) / 9.0, 0, 1)
    cubre = np.where(dentro_np(p.mx, p.mz, VERJA), 1.0, cubre)
    for x0, f in ((-5.2, 0.4), (-3.5, 0.4), (1.9, 2.1), (3.6, 2.1), (-27.0, 1.0), (-25.3, 1.0), (21.0, 2.8), (22.7, 2.8)):     # las rodadas, en curva
        x = x0 + 1.2 * np.sin(p.mz / 19.0 + f) + 0.5 * np.sin(p.mz / 7.3 + f * 2)
        cubre -= 0.3 * np.clip((0.36 - np.abs(p.mx - x)) / 0.2, 0, 1) * (0.35 + 0.65 * N(4.0, f))
    p.pinta((cubre - 0.43) * 6 * 0.85, sucia); p.pinta((cubre - 0.57) * 6, limpia)
    p.a *= (0.93 + 0.14 * N(2.4, 7.0))[..., None]
def tex_pista ():
    p = Plano(640, 2560, PX0, PX1, PZ0, PZ1, 128); adoquin(p)
    q = Huellas(p.a, PX0, PX1, PZ0, PZ1)
    q.pisadas(90, -8.8, 8.8, (0.12, 0.3))
    for x, z, r_ in ((-4.4, -15.0, 1.5), (4.8, -34.0, 1.7), (-2.0, -51.0, 1.4)): q.quemado(x, z, r_)
    RG = random.Random(7)
    for k in range(13):                                                  # lo que chorrea lo que sube: mojado, ancho, que se pierde
        x, z = -6.6 + k * 1.1 + RG.uniform(-0.4, 0.4), PZ0
        largo = int(RG.uniform(3.0, 12.0) * p.kz)
        for i in range(largo):
            x += RG.uniform(-0.02, 0.02); z += 1 / p.kz
            c, f = q.px(x, z)
            if 16 < c < q.w - 17 and 0 <= f < q.h:
                g = (np.exp(-(np.arange(-16, 17) / 7.0) ** 2) * 0.5 * (1 - i / largo) ** 0.7)[:, None].astype(np.float32)
                p.a[f, c - 16:c + 17] = p.a[f, c - 16:c + 17] * (1 - g) + np.array((0.12, 0.2, 0.15), np.float32) * g
    return p.guardar('pista', 88)
LX0, LX1, LZ0, LZ1 = -70.0, 70.0, -134.0, 160.0                          # la plaza entera, en una textura
RINK = (-43.0, -13.0, 40.0, 100.0)                                       # la pista de hielo de los GUM
def tex_plaza ():
    p = Plano(1344, 2822, LX0, LX1, LZ0, LZ1, 48); adoquin(p)
    d = a_las_lineas(p.mx, p.mz, [[tuple(q) for q in c['p']] for c in DATOS['calles']], 9.0)      # la calle de la izquierda, limpia
    p.pinta((6.4 - d) * 0.8, p.foto('asphalt_02', 0x8a8a8c, 0.6)); p.pinta((0.5 - np.abs(d - 6.3)) * 2, (0.85, 0.87, 0.9))
    q = Huellas(p.a, LX0, LX1, LZ0, LZ1)
    q.pisadas(260, LX0 + 2, LX1 - 2, (0.1, 0.24))
    for x, z, r_ in ((-16.0, -33.0, 2.3), (16.5, -12.0, 2.2), (22.0, -58.0, 2.4), (-30.0, 4.0, 2.0), (26.0, 34.0, 3.0), (-3.0, 78.0, 3.2), (12.0, 62.0, 2.2)): q.quemado(x, z, r_)
    x0, x1, z0, z1 = RINK; RP = random.Random(5); filos = []
    for _ in range(95):                                                  # los arcos de los patines
        x, z, an, g = RP.uniform(x0, x1), RP.uniform(z0, z1), RP.random() * 6.28, RP.uniform(-0.22, 0.22); l = [(x, z)]
        for _ in range(RP.randint(8, 22)): x += 0.9 * math.cos(an); z += 0.9 * math.sin(an); an += g; l.append((x, z))
        filos.append([v for v in l if x0 < v[0] < x1 and z0 < v[1] < z1])
    dn = np.minimum(np.minimum(p.mx - x0, x1 - p.mx), np.minimum(p.mz - z0, z1 - p.mz)) * p.kx
    p.pinta(dn, np.array((0.66, 0.79, 0.88), np.float32) * (0.88 + 0.2 * p.nb(6.0))[..., None]); p.pinta(np.minimum(dn, (p.nb(4.0) - 0.56) * 6) * 0.7, (0.88, 0.92, 0.97))
    p.pinta(np.minimum(dn, (0.1 - a_las_lineas(p.mx, p.mz, [v for v in filos if len(v) > 1], 1.0)) * 12) * 0.6, (0.95, 0.98, 1.0))
    return p.guardar('plaza', 86)
BX0, BX1, BZ0, BZ1 = -620.0, 620.0, -820.0, 430.0
RIO_P = [[tuple(v) for v in a] for a in DATOS['agua'] if len(a) > 100]
def tex_barrio ():
    """Las calles, los patios y el río helado, según el plano."""
    p = Plano(2048, 2064, BX0, BX1, BZ0, BZ1, 64)
    p.a = p.foto('snow_02', 0xdfe3ea, 0.5) * (0.84 + 0.22 * p.nb(26))[..., None]
    p.pinta((p.nb(40) - 0.55) * 3 * 0.5, (0.62, 0.62, 0.64))
    d = a_las_lineas(p.mx, p.mz, [[tuple(q) for q in c['p']] for c in DATOS['calles']], 14.0)
    p.pinta((7.4 - d) * 0.7, (0.78, 0.79, 0.82)); p.pinta((4.6 - d) * 0.9, (0.56, 0.56, 0.58)); p.pinta((0.45 - d) * 1.6 * (p.nb(5) > 0.4), (0.8, 0.8, 0.82))
    p.a *= (0.88 + 0.2 * p.nb(7))[..., None]; s = (p.nb(3.2) > 0.63) & (p.nb(36) > 0.5) & (d > 9); p.pinta(s * 0.5, (0.36, 0.35, 0.34))        # matorral entre la nieve
    for a in RIO_P:
        m = dentro_np(p.mx, p.mz, a)
        hielo = np.array((0.72, 0.79, 0.87), np.float32) * (0.85 + 0.25 * p.nb(30))[..., None]
        p.a = np.where(m[..., None], hielo, p.a); p.a = np.where((m & (p.nb(18, 60) > 0.62))[..., None], np.array((0.28, 0.36, 0.44), np.float32), p.a)   # el hielo, abierto a canales
    return p.guardar('barrio-plano', 84)

# ==================================================================================
# 2. LAS PIELES DE SAN BASILIO, todas en una imagen
# ==================================================================================
AW, AH = 1536, 1280
CEL = {}
LADR = (0.7, 0.3, 0.21); BL = (0.93, 0.9, 0.85); RO = (0.5, 0.15, 0.1); TE = (0.24, 0.52, 0.45); OSC = (0.06, 0.065, 0.08); ORO_ = (0.86, 0.63, 0.16)
def tex_basilio ():
    a = tejar(foto('red_brick', 128, 0xb35640, 0.6), AH, AW) * (0.88 + 0.22 * nube(AH, AW, 14, 16))[..., None]
    def celda (n, x, y, w, h, an, al):
        """Un trozo de la imagen, en metros: X centrada, Y desde abajo."""
        CEL[n] = ((x + 1) / AW, 1 - (y + h - 1) / AH, (x + w - 1) / AW, 1 - (y + 1) / AH)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        return a[y:y + h, x:x + w], (xx + 0.5) / w * an - an / 2, al - (yy + 0.5) / h * al
    arco = lambda X, Y, cx, y0, arr, m: (np.abs(X - cx) < m) & (Y > y0) & ((Y < arr) | (np.hypot(X - cx, Y - arr) < m))
    def marco (v, X, Y, cx, y0, arr, m, anillos, dentro=OSC, pie=0.0):
        """Un vano de arco: del anillo de fuera al hueco. `anillos`: [(grueso, color), …]."""
        t = sum(g for g, _ in anillos)
        for g, c in anillos:
            v[arco(X, Y, cx, y0 - pie, arr, m + t)] = c; t -= g
        v[arco(X, Y, cx, y0, arr, m)] = dentro
    def friso (v, X, Y, y0, y1, paso, c1, c2):
        """Una hilera de casetones (shirinki): marco blanco y centro de color."""
        h = y1 - y0; u = np.abs((X + 50 * paso) % paso - paso / 2); w = np.abs(Y - (y0 + y1) / 2)
        b = (Y > y0) & (Y < y1); v[b] = c1
        v[b & (u < paso * 0.36) & (w < h * 0.34)] = RO; v[b & (u < paso * 0.24) & (w < h * 0.2)] = c2
    def dientes (v, X, Y, y0, paso=0.3):
        v[(Y > y0) & (Y < y0 + 0.2)] = RO; v[(Y > y0) & (Y < y0 + 0.2) & ((X + 50) % paso < paso * 0.55)] = BL
    # A: el paño alto de las torres grandes, con su flecha blanca
    v, X, Y = celda('A', 0, 0, 256, 512, 3.3, 7.0)
    v[np.abs(np.abs(X) - 1.5) < 0.08] = BL; v[np.abs(np.abs(X) - 1.33) < 0.05] = RO
    hw = 1.2 * (1 - (Y - 0.3) / 5.9)
    for g0, g1, c in ((0.0, 0.17, BL), (0.17, 0.3, RO), (0.3, 0.4, BL)): v[(np.abs(X) < hw - g0) & (np.abs(X) > hw - g1) & (Y > 0.3)] = c
    marco(v, X, Y, 0, 0.9, 2.7, 0.2, [(0.12, BL), (0.06, RO), (0.05, BL)])
    v[Y < 0.14] = BL; friso(v, X, Y, 6.3, 6.95, 0.66, BL, TE)
    # B: el tambor de la cúpula, con su tronera
    v, X, Y = celda('B', 256, 0, 256, 512, 2.8, 6.0)
    v[np.abs(np.abs(X) - 1.28) < 0.07] = BL; v[np.abs(np.abs(X) - 1.12) < 0.05] = RO
    for r, c in ((1.1, BL), (0.98, RO), (0.84, BL), (0.78, LADR)): v[np.hypot(X, Y - 0.1) < r] = c
    marco(v, X, Y, 0, 2.1, 4.3, 0.24, [(0.13, BL), (0.09, RO), (0.06, BL)], (0.16, 0.2, 0.28))
    hw = 0.95 * (1 - (Y - 4.75) / 0.8); v[(np.abs(X) < hw) & (np.abs(X) > hw - 0.14) & (Y > 4.75)] = BL
    dientes(v, X, Y, 5.65)
    # C: el cuerpo de la torre central
    v, X, Y = celda('C', 512, 0, 384, 512, 5.8, 8.0)
    for x in (2.75, 2.45): v[np.abs(np.abs(X) - x) < 0.08] = BL
    marco(v, X, Y, 0, 0.3, 2.9, 1.75, [(0.17, BL), (0.13, RO), (0.1, BL)], (0.56, 0.22, 0.15))
    marco(v, X, Y, 0, 1.0, 2.7, 0.62, [(0.2, BL), (0.1, RO), (0.08, BL)], (0.13, 0.16, 0.22)); v[(np.abs(X) < 0.05) & (Y > 1) & (Y < 3.2)] = BL
    v[(Y > 5.05) & (Y < 5.2)] = BL; dientes(v, X, Y, 5.2)
    for x, y, r in ((-1.55, 6.35, 0.62), (1.55, 6.35, 0.62), (0, 6.75, 0.7)):
        for k, c in ((1.0, BL), (0.8, RO), (0.66, BL), (0.5, (0.12, 0.22, 0.4))): v[np.hypot(X - x, Y - y) < r * k] = c
        an = np.arctan2(Y - y, X - x); v[np.hypot(X - x, Y - y) < r * (0.22 + 0.2 * np.abs(np.cos(an * 2)) ** 4)] = BL
    v[Y > 7.8] = BL
    # D: el bajo de la catedral: el gran arco con su reja
    v, X, Y = celda('D', 896, 0, 384, 448, 4.8, 5.6)
    for x in (2.3, 2.08): v[np.abs(np.abs(X) - x) < 0.07] = BL
    marco(v, X, Y, 0, 0.35, 2.3, 1.45, [(0.17, BL), (0.14, RO), (0.09, BL)], (0.2, 0.1, 0.08), 0.35)
    dn = arco(X, Y, 0, 0.35, 2.3, 1.45)
    v[dn] *= (0.35 + 0.65 * np.clip(1 - (Y[dn] - 0.3) / 3.6, 0, 1))[..., None]
    v[dn & (((X + Y + 20) % 0.34 < 0.05) | ((X - Y + 20) % 0.34 < 0.05))] = (0.05, 0.05, 0.055)
    v[Y < 0.35] = (0.62, 0.6, 0.57); friso(v, X, Y, 4.55, 5.3, 0.6, BL, TE); v[(Y > 5.42)] = BL
    # E: la galería: antepecho de casetones y arcos acristalados
    v, X, Y = celda('E', 0, 512, 384, 336, 4.8, 4.2)
    v[:] = v * 0.4 + np.array((0.86, 0.62, 0.52), np.float32) * 0.6
    friso(v, X, Y, 0.16, 1.16, 0.8, (0.92, 0.86, 0.8), (0.3, 0.5, 0.46)); v[(Y > 1.2) & (Y < 1.36)] = BL
    for cx in (-1.2, 1.2):
        marco(v, X, Y, cx, 1.4, 2.6, 0.78, [(0.16, BL), (0.08, RO), (0.06, BL)], (0.1, 0.12, 0.16))
        dn = arco(X, Y, cx, 1.4, 2.6, 0.78); v[dn] += (np.clip((Y[dn] - 1.4) / 2.0, 0, 1) * 0.16)[..., None]
        v[dn & ((np.abs(X - cx) < 0.045) | (np.abs(Y - 2.5) < 0.045))] = BL
    for x in (0.0, 2.34): v[(np.abs(np.abs(X) - x) < 0.13) & (Y > 1.36)] = BL
    dientes(v, X, Y, 3.66); v[Y > 3.9] = BL; v[Y > 4.05] = TE
    # F y G: los kokoshniki, rojos y de canto verde
    for n, x, ani in (('F', 384, ((1.0, TE), (0.94, BL), (0.83, LADR), (0.68, BL), (0.61, RO), (0.52, LADR))), ('G', 640, ((1.0, TE), (0.84, BL), (0.77, LADR), (0.52, BL), (0.45, RO), (0.36, LADR)))):
        v, X, Y = celda(n, x, 512, 256, 168, 2.0, 1.31); r = np.hypot(X, Y / 1.31); v[:] = TE
        for k, c in ani: v[r < k] = v[r < k] * 0.25 + np.array(c, np.float32) * 0.75
        if n == 'F':
            for k, c in ((0.24, BL), (0.19, (0.12, 0.24, 0.42))): v[np.hypot(X, Y - 0.4) < k] = c
            an = np.arctan2(Y - 0.4, X); v[np.hypot(X, Y - 0.4) < 0.06 + 0.1 * np.abs(np.cos(an * 2)) ** 4] = BL
    # M: el vano del campanario · N: las columnas a franjas · O: ladrillo · H, I, J: cornisa, faja dorada y friso
    v, X, Y = celda('M', 896, 448, 192, 320, 2.7, 4.5)
    marco(v, X, Y, 0, 0.5, 2.5, 0.85, [(0.16, BL), (0.12, RO), (0.08, BL)], (0.05, 0.05, 0.06)); v[np.abs(np.abs(X) - 1.27) < 0.08] = BL; dientes(v, X, Y, 4.0); v[Y < 0.3] = BL
    v, X, Y = celda('N', 1088, 448, 48, 256, 1.0, 5.6); v[:] = BL; v[(Y % 0.8) < 0.4] = (0.66, 0.25, 0.17)
    celda('O', 1136, 448, 144, 256, 2.0, 3.5)
    v, X, Y = celda('H', 384, 680, 384, 56, 3.6, 0.54); v[:] = BL; v[(Y > 0.1) & (Y < 0.17)] = RO; dientes(v, X, Y, 0.2); v[Y > 0.45] = TE
    v, X, Y = celda('I', 384, 736, 384, 32, 3.6, 0.4); v[:] = ORO_; v[np.abs(np.abs((X + 9) % 0.24 - 0.12) * 1.6 - (Y - 0.1)) < 0.035] = (0.3, 0.17, 0.04)
    v, X, Y = celda('J', 384, 768, 384, 80, 3.6, 0.75); friso(v, X, Y, 0.0, 0.75, 0.6, BL, TE)
    # K: la tienda central, ladrillo con azulejo de colores · L: la del campanario, teja verde
    v, X, Y = celda('K', 1280, 0, 256, 768, 2.0, 14.4)
    v *= 0.86; fila = np.floor(Y / 0.62); u = (X * 3.5 + (fila % 2) * 0.5 + 40) % 1.0 - 0.5
    bola = np.hypot(u / 3.5 * 1.7, Y - (fila + 0.5) * 0.62); tono = (fila + np.floor(X * 3.5 + (fila % 2) * 0.5 + 40)) % 4
    for k, c in enumerate(((0.9, 0.78, 0.3), (0.25, 0.55, 0.45), BL, (0.2, 0.36, 0.6))): v[(bola < 0.15) & (tono == k)] = c
    v[np.abs(X) > 0.9] = BL; v[(np.abs(X) > 0.9) & (Y % 0.5 < 0.2)] = (0.8, 0.55, 0.14)
    v, X, Y = celda('L', 0, 848, 256, 432, 2.0, 16.6)
    v[:] = np.array((0.13, 0.24, 0.2), np.float32) * (0.8 + 0.35 * nube(432, 256, 30, 20))[..., None]
    fila = np.floor(Y / 0.5); u = np.abs((X * 5 + (fila % 2) * 0.5 + 40) % 1.0 - 0.5); v[(Y % 0.5) < 0.1 + 0.2 * u] *= 0.6; v[(u < 0.1) & (np.abs(Y % 0.5 - 0.3) < 0.07)] = (0.8, 0.62, 0.15)
    for y, x in ((2.2, -0.45), (2.2, 0.45), (5.8, 0.0), (9.4, 0.0)):
        m = 0.2 + 0.03 * y / 2; marco(v, X, Y * 1.0, x, y, y + 1.2, m, [(0.07, BL), (0.09, (0.62, 0.2, 0.14))]); v[(np.abs(X - x) < (m + 0.17) * (1 - (Y - y - 1.7) / 0.9)) & (Y > y + 1.7) & (Y < y + 2.6)] = (0.66, 0.22, 0.15)
    v[np.abs(X) > 0.92] = (0.62, 0.2, 0.14); v[(np.abs(X) > 0.92) & (Y % 0.7 < 0.3)] = BL
    # Q, U, W, R: lo del Kremlin: el cuerpo de una torre, su faja de arquillos, el campanil y el reloj
    v, X, Y = celda('Q', 256, 848, 256, 432, 5.0, 8.4)
    v *= 0.9; v[np.abs(np.abs(X) - 2.3) < 0.14] = BL; marco(v, X, Y, 0, 2.6, 5.4, 0.55, [(0.22, BL), (0.1, RO), (0.1, BL)]); v[(np.abs(X) < 1.1 * (1 - (Y - 6.4) / 1.1)) & (Y > 6.4) & (np.abs(X) > 1.1 * (1 - (Y - 6.4) / 1.1) - 0.2)] = BL
    v[(Y > 1.0) & (Y < 1.25)] = BL; v[Y > 8.05] = BL; dientes(v, X, Y, 7.8, 0.5)
    v, X, Y = celda('U', 512, 848, 256, 160, 5.0, 3.1)
    for cx in (-2, -1, 0, 1, 2): marco(v, X, Y, cx, 0.3, 1.5, 0.26, [(0.14, BL)], (0.3, 0.12, 0.09))
    v[(Y > 2.2) & (Y < 2.45)] = BL; v[Y > 2.9] = BL; v[Y < 0.18] = BL
    v, X, Y = celda('W', 512, 1008, 256, 272, 4.0, 4.25)
    marco(v, X, Y, 0, 0.3, 2.5, 1.0, [(0.2, BL), (0.12, RO), (0.12, BL)], (0.07, 0.07, 0.08)); v[np.abs(np.abs(X) - 1.82) < 0.15] = BL; dientes(v, X, Y, 3.9, 0.4)
    v, X, Y = celda('R', 1152, 1024, 192, 192, 6.4, 6.4); r, an = np.hypot(X, Y - 3.2), np.arctan2(X, Y - 3.2)
    for k, c in ((3.1, ORO_), (2.85, (0.03, 0.03, 0.035)), (2.0, ORO_), (1.93, (0.03, 0.03, 0.035))): v[r < k] = c
    v[(r > 2.1) & (r < 2.75) & (np.abs((an / (2 * np.pi) * 12 + 0.5) % 1.0 - 0.5) < 0.11)] = ORO_
    for a0, l, g in ((0.9, 1.5, 0.13), (5.2, 2.5, 0.09)): v[(np.abs(X * math.cos(a0) - (Y - 3.2) * math.sin(a0)) < g) & (X * math.sin(a0) + (Y - 3.2) * math.cos(a0) > -0.3) & (r < l)] = ORO_
    # Las cúpulas. De gajos: u recorre dos gajos. De puntas: v va del borde de cada pirámide a su pico.
    luz = lambda U, c: np.array(c, np.float32) * (0.78 + 0.3 * np.sin(np.pi * ((U * 2) % 1.0)))[..., None]
    def gajo (n, x, y, c1, c2, filo=None):
        v, X, Y = celda(n, x, y, 128, 256, 1.0, 1.0); U = X + 0.5
        v[:] = np.where((U < 0.5)[..., None], luz(U, c1), luz(U, c2))
        if filo: v[np.abs((U * 2 + 0.06) % 1.0) < 0.12] = filo
        v *= (0.92 + 0.14 * nube(256, 128, 9, 3))[..., None]
    def punta (n, x, y, borde, centro, k=0.24):
        v, X, Y = celda(n, x, y, 64, 128, 1.0, 1.0)
        v[:] = np.array(centro, np.float32) * (0.75 + 0.45 * Y)[..., None]; v[Y < k] = borde
    gajo('azul', 768, 768, (0.13, 0.38, 0.72), (0.92, 0.93, 0.95)); gajo('verde', 896, 768, (0.16, 0.38, 0.25), (0.86, 0.83, 0.66)); gajo('capilla', 1024, 768, (0.18, 0.44, 0.34), (0.86, 0.84, 0.74), (0.66, 0.2, 0.14))
    gajo('sureste', 1152, 768, (0.2, 0.42, 0.34), (0.62, 0.7, 0.55)); gajo('dorada', 1280, 768, (0.86, 0.6, 0.14), (0.8, 0.54, 0.11)); gajo('campana', 1408, 768, (0.14, 0.36, 0.24), (0.18, 0.42, 0.28))
    punta('p-rojo', 768, 1024, (0.45, 0.1, 0.08), (0.64, 0.15, 0.12), 0.1); punta('p-verde', 832, 1024, (0.08, 0.25, 0.17), (0.13, 0.4, 0.28), 0.1)
    punta('p-amarillo', 896, 1024, (0.88, 0.68, 0.14), (0.25, 0.46, 0.2)); punta('p-malla', 960, 1024, (0.72, 0.32, 0.14), (0.15, 0.37, 0.46), 0.17)
    punta('p-rosa', 1024, 1024, (0.7, 0.2, 0.18), (0.82, 0.3, 0.27), 0.1); punta('p-blanco', 1088, 1024, (0.8, 0.76, 0.72), (0.93, 0.9, 0.87), 0.1)
    return guardar('basilio', np.clip(a, 0, 1), 90)
def tex_tejado ():
    """La chapa verde de los tejados, con sus juntas y la nieve que aguanta."""
    n = 512; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    a = np.array((0.27, 0.55, 0.47), np.float32) * (0.84 + 0.28 * nube(n, n, 9, 9))[..., None]
    a[(xx % 42.67) < 3] *= 0.7; a[((xx - 4) % 42.67) < 2] *= 1.18; a[(yy % 128) < 2] *= 0.8
    m = np.clip((nube(n, n, 5, 5) * 0.7 + nube(n, n, 19, 19) * 0.3 - 0.46) * 9, 0, 1)[..., None]
    return guardar('chapa-verde', np.clip(a * (1 - m) + np.array((0.9, 0.93, 0.97), np.float32) * m, 0, 1), 86)
def tex_gum ():
    """La fachada de los GUM: cuatro vanos por sus tres plantas y el ático, en piedra clara."""
    n, B = 1024, 256
    a = tejar(foto('sandstone_blocks_08', 256, 0xd6c8ac, 0.35), n, n) * (0.88 + 0.2 * nube(n, n, 7, 7))[..., None]
    yy, xx = np.mgrid[0:n, 0:B].astype(np.float32); X, Y = (xx - B / 2) / B * 5.5, 20 - yy / n * 20
    arco = lambda cx, y0, arr, m, k=1.0: (np.abs(X - cx) < m) & (Y > y0) & ((Y < arr) | (np.hypot(X - cx, (Y - arr) / k) < m))
    CL, GR = np.array((0.94, 0.89, 0.78), np.float32), np.array((0.5, 0.45, 0.37), np.float32)
    for k in range(4):
        v = a[:, k * B:(k + 1) * B]
        v[np.abs(np.abs(X) - 2.5) < 0.24] = CL; v[np.abs(np.abs(X) - 2.2) < 0.05] = GR
        for y0, arr, m, f in ((0.5, 3.4, 1.7, 0.25), (6.6, 8.9, 1.25, 0.28)):
            v[arco(0, y0 - 0.1, arr, m + f + 0.09)] = GR; v[arco(0, y0 - 0.1, arr, m + f)] = CL; h = arco(0, y0, arr, m)
            v[h] = (np.array((1.0, 0.8, 0.5), np.float32) * (0.55 + 0.3 * random.random()) if y0 < 1 else np.array((0.14, 0.17, 0.22), np.float32))
            v[h] *= (0.7 + 0.4 * (Y[h] - y0) / (arr + m - y0))[..., None]
            v[h & ((np.abs(X) < 0.07) | (np.abs(np.abs(X) - m * 0.62) < 0.05) | (np.abs(Y - arr) < 0.07))] = (0.3, 0.24, 0.17)
        for cx in (-0.95, 0.95):
            v[arco(cx, 12.0, 14.2, 0.95)] = CL; h = arco(cx, 12.2, 14.2, 0.66); v[h] = (0.14, 0.17, 0.21); v[h & (np.abs(X - cx) < 0.05)] = CL * 0.7
        v[(np.abs(Y - 17.5) < 0.5) & (np.abs(np.abs(X) - 0.9) < 0.55)] = GR
    for y, g in ((5.5, 0.34), (11.1, 0.3), (16.3, 0.22), (19.5, 0.5)):
        b = np.abs(20 - np.arange(n) / n * 20 - y) < g; a[b] = CL; b2 = np.abs(20 - np.arange(n) / n * 20 - y + g + 0.12) < 0.12; a[b2] *= 0.62
        c = np.abs(20 - np.arange(n) / n * 20 - y - g - 0.05) < 0.08; a[c] = (0.9, 0.93, 0.97)                                       # la nieve en cada repisa
    return guardar('gum', np.clip(a, 0, 1), 86)

PISTA = material('pista', tex_pista(), rug=0.95)
PLAZA = material('plaza-adoquin', tex_plaza(), rug=0.95)
BARRIO = material('barrio', tex_barrio(), rug=1.0)
NIEVE = material('nieve', de_polyhaven('snow_02', 512, 0xe2e6ee, 0.5), rug=1.0)
I_BAS = tex_basilio()
BASIL = material('ladrillo-basilio', I_BAS, rug=0.9)
CUPULA = material('cupula-basilio', I_BAS, rug=0.45)
PUNTA = material('puntas-basilio', I_BAS, rug=0.5)
TEJADO = material('chapa-verde', tex_tejado(), rug=0.6)
MURO_K = material('muro-kremlin', de_polyhaven('red_brick', 512, 0x9c4636, 0.6), rug=0.95)
GRANITO = material('granito', de_polyhaven('rock_tile_floor', 256, 0xa7a29c, 0.4), rug=0.8)
GRANITO_R = material('granito-rojo', de_polyhaven('marble_01', 256, 0x7a3530, 0.4), rug=0.5)
GUM = material('gum', tex_gum(), rug=0.9)
RAMPA = material('rampa', de_polyhaven('rock_ground', 512, 0x6e6862, 0.7), rug=1.0)
TABLAS = material('tablas', de_polyhaven('plywood', 256, 0x9a5f38, 0.7), rug=0.9)
AZOTEA = material('azotea', tex_azotea((0.8, 0.82, 0.86)))                           # los tejados, nevados
# OJO: los colores lisos van en LINEAL.
ORO = material('oro', color=(0.72, 0.42, 0.07), rug=0.3)
BLANCO = material('blanco', color=(0.74, 0.73, 0.7), rug=0.8)
NIEVE_L = material('nieve-lisa', color=(0.78, 0.82, 0.9), rug=1.0)
MONTON = material('nieve-monton', de_polyhaven('snow_02', 256, 0xdde3ee, 0.9), rug=1.0)
VERDE_T = material('verde-tejado', color=(0.05, 0.2, 0.15), rug=0.6)
VERDE_C = material('canto-verde', color=(0.07, 0.26, 0.2), rug=0.6)
ROJO_L = material('rojo-liso', color=(0.33, 0.085, 0.055), rug=0.9)
NEGRO = material('negro', color=(0.004, 0.006, 0.005))
HONDO_1 = material('hondo-1', color=(0.02, 0.032, 0.026))
HONDO_2 = material('hondo-2', color=(0.01, 0.017, 0.013))
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
BRILLO_HONDO = material('brillo-hondo', color=(0.06, 0.42, 0.18), emite=1.0)
ESTRELLA = material('brillo-estrella', color=(1.0, 0.12, 0.08), emite=2.0)
CALIDA = material('brillo-calido', color=(1.0, 0.62, 0.25), emite=1.1)
BRONCE = material('bronce', color=(0.05, 0.085, 0.065), rug=0.5)
PEDESTAL = material('pedestal', color=(0.2, 0.09, 0.055), rug=0.6)
FUNDICION = material('fundicion', color=(0.03, 0.03, 0.035), rug=0.6)
GRIS_F = material('farola-gris', color=(0.16, 0.19, 0.21), rug=0.5)
FAROL = material('farol', color=(0.9, 0.86, 0.72), rug=0.3)
CORTEZA = material('corteza', color=(0.075, 0.058, 0.05), rug=1.0)
RAMAJE = material('ramaje', color=(0.17, 0.145, 0.14), rug=1.0)
ABETO = [material(f'abeto-{i}', color=c, rug=1.0) for i, c in enumerate([(0.035, 0.1, 0.08), (0.05, 0.13, 0.11)])]
RIO = material('rio', color=(0.42, 0.5, 0.62), rug=0.3)
MONTE_L = material('monte-lejos', color=(0.6, 0.64, 0.7), rug=1.0)
VIDRIO = material('vidrio', color=(0.2, 0.28, 0.34), rug=0.2)
TELAS_ = [material(f'toldo-m{i}', color=c, rug=0.9) for i, c in enumerate([(0.5, 0.045, 0.035), (0.78, 0.76, 0.72), (0.05, 0.2, 0.12)])]
NARANJA = material('naranja-obra', color=(0.62, 0.15, 0.012), rug=0.5)
FACHADAS = [material(f'f-moscu-{i}', tex_postigos(f'moscu-{i}', b, p)) for i, (b, p) in enumerate(
    [((0.86, 0.78, 0.6), (0.3, 0.3, 0.3)), ((0.78, 0.62, 0.52), (0.26, 0.24, 0.22)), ((0.8, 0.82, 0.8), (0.3, 0.36, 0.4)), ((0.88, 0.74, 0.5), (0.3, 0.24, 0.2))])]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.96, 0.88, 0.8)), (0.07, (0.9, 0.86, 0.86)), (0.25, (0.66, 0.76, 0.9)), (0.6, (0.42, 0.6, 0.86)), (1.0, (0.26, 0.44, 0.78))],
    (SOL[0], SOL[2]), 0.12, (0.5, 0.34, 0.16), ((1.0, 0.96, 0.9), (0.84, 0.86, 0.92)), cuanta_nube=0.22), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 3. LA PLAZA, LA RAMPA Y LA BOCA
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-90, 90), (-300, 96))
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
uv_z = lambda x0, x1, z0, z1: lambda x, z: (min(0.9995, max(0.0005, (x - x0) / (x1 - x0))), min(0.9995, max(0.0005, 1 - (z - z0) / (z1 - z0))))
TODO = [(-1500.0, -1500.0), (1500.0, -1500.0), (1500.0, 1500.0), (-1500.0, 1500.0)]
Z_TUNEL = Z_PIE - 14.0
def de_plaza (x0, x1, z0, z1):
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    if not (LX0 < cx < LX1 and LZ0 < cz < LZ1) or (PX0 < cx < PX1 and PZ0 < cz < PZ1) or (abs(cx) < ZANJA and Z_PIE < cz < Z_BOCA): return None
    return PLAZA, uv_z(LX0, LX1, LZ0, LZ1)
terreno_plano('GP', TODO, (LX0, -40.0, -20.0, PX0, -ZANJA, ZANJA, PX1, 20.0, 40.0, LX1), (LZ0, -110.0, Z_PIE, Z_BOCA, -40.0, -14.0, PZ1, 60.0, 110.0, LZ1), de_plaza)
def de_barrio (x0, x1, z0, z1):
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    if LX0 < cx < LX1 and LZ0 < cz < LZ1: return None
    if BX0 < cx < BX1 and BZ0 < cz < BZ1: return BARRIO, uv_z(BX0, BX1, BZ0, BZ1)
    return NIEVE, lambda x, z: (x / 9.0, -z / 9.0)
terreno_plano('G', TODO, (-1500.0, BX0, -300.0, LX0, LX1, 300.0, BX1, 1500.0), (-1500.0, BZ0, -460.0, LZ0, LZ1, BZ1, 1500.0), de_barrio)

cara('P', RAMPA, [P(-ZANJA, Z_BOCA, 0.0), P(ZANJA, Z_BOCA, 0.0), P(ZANJA, Z_PIE, -HONDO), P(-ZANJA, Z_PIE, -HONDO)], uvs=[(0, 0), (4, 0), (4, 4.4), (0, 4.4)], hacia=ARRIBA)
Y_BOCA = -0.45
for s in (-1, 1):
    cara('P', MURO_K, [P(s * ZANJA, Z_BOCA, 0.0), P(s * ZANJA, Z_PIE, -HONDO), P(s * ZANJA, Z_PIE, 0.0)], hacia=V((-s, 0, 0)), baldosa=3.0)
    viga('P', GRANITO, min(s * ZANJA, s * (ZANJA + 0.7)), max(s * ZANJA, s * (ZANJA + 0.7)), Z_PIE, Z_BOCA - 0.2, 0.0, 0.45, u_m=3.0, techo=NIEVE)
viga('P', MURO_K, -ZANJA - 0.7, ZANJA + 0.7, Z_PIE - 1.2, Z_PIE, Y_BOCA, 0.5, u_m=3.0, v_rep=0.4, techo=NIEVE)
# El túnel: a oscuras, con anillos de luz que se pierden hacia el fondo.
def marco_t (k, z): return [P(-ZANJA * k, z, -HONDO), P(-ZANJA * k, z, -HONDO + (HONDO + Y_BOCA) * 0.7), P(-ZANJA * k * 0.72, z, Y_BOCA * k), P(ZANJA * k * 0.72, z, Y_BOCA * k), P(ZANJA * k, z, -HONDO + (HONDO + Y_BOCA) * 0.7), P(ZANJA * k, z, -HONDO)]
a_ = [P(-ZANJA, Z_PIE, -HONDO), P(-ZANJA, Z_PIE, Y_BOCA - 1.0), P(-ZANJA * 0.9, Z_PIE, Y_BOCA), P(ZANJA * 0.9, Z_PIE, Y_BOCA), P(ZANJA, Z_PIE, Y_BOCA - 1.0), P(ZANJA, Z_PIE, -HONDO)]
b_ = [p + (P(0, Z_TUNEL) - P(0, Z_PIE)) for p in a_]
eje = (P(0, Z_PIE, -HONDO * 0.55) + P(0, Z_TUNEL, -HONDO * 0.55)) / 2
for i in range(5): cara('EP', NEGRO, [a_[i], a_[i + 1], b_[i + 1], b_[i]], hacia=eje - (a_[i] + b_[i + 1]) / 2)
cara('EP', NEGRO, b_, hacia=P(0, 1) - P(0, 0))
for z0, z1, m in ((Z_PIE, Z_PIE - 4.0, HONDO_1), (Z_PIE - 4.0, Z_TUNEL, HONDO_2)):
    cara('EP', m, [P(-ZANJA, z0, -HONDO), P(ZANJA, z0, -HONDO), P(ZANJA, z1, -HONDO), P(-ZANJA, z1, -HONDO)], hacia=ARRIBA)
for s in (-1, 1): cara('EP', NEGRO, [P(s * ZANJA, Z_PIE - 0.03, Y_BOCA - 1.0), P(s * ZANJA, Z_PIE - 0.03, Y_BOCA), P(s * ZANJA * 0.9, Z_PIE - 0.03, Y_BOCA)], hacia=P(0, 1) - P(0, 0))
for k, (z, m, g) in enumerate(((Z_PIE - 1.6, VERDE, 0.1), (Z_PIE - 4.2, BRILLO_HONDO, 0.12), (Z_PIE - 7.2, BRILLO_HONDO, 0.1), (Z_PIE - 10.6, BRILLO_HONDO, 0.08))):
    f = marco_t(0.97, z)
    for p, q in zip(f, f[1:]): barra('EP', m, p, q, g)
# La resina: una costra de bultos en el dintel y raíces que bajan por la rampa serpenteando.
RNG = random.Random(41)
for k in range(30):
    x = -ZANJA + (k + RNG.random()) * 2 * ZANJA / 30; r_ = RNG.uniform(0.28, 0.66)
    elipsoide('EV', RESINA, en(x, Z_PIE + 0.02, Y_BOCA + RNG.uniform(-0.15, 0.35), RNG.random() * 3), (r_ * 1.2, r_ * 0.5, r_ * RNG.uniform(0.6, 1.1)), 2)
for s in (-1, 1):
    for k in range(7):
        r_ = RNG.uniform(0.3, 0.6)
        elipsoide('EV', RESINA, en(s * (ZANJA - 0.05), Z_PIE + 0.1, -HONDO + k * 0.62, RNG.random() * 3), (r_ * 0.6, r_ * 0.6, r_), 2)
suelo_r = lambda z: -HONDO * min(1.0, max(0.0, (Z_BOCA - z) / (Z_BOCA - Z_PIE)))
for k in range(11):
    x, z = -6.9 + k * 1.38 + RNG.uniform(-0.3, 0.3), Z_PIE; an = RNG.uniform(-0.3, 0.3); n = RNG.randint(8, 17)
    for j in range(n):
        an = an * 0.7 + RNG.uniform(-0.55, 0.55); x2, z2 = max(-7.2, min(7.2, x + 0.85 * math.sin(an))), min(Z_BOCA - 0.4, z + 0.85 * math.cos(an))
        barra('EV', RESINA, P(x, z, suelo_r(z) + 0.04), P(x2, z2, suelo_r(z2) + 0.04), 0.34 * (1 - j / (n + 1))); x, z = x2, z2
for x, y in ((-6.2, 0.15), (-3.4, 0.3), (0.6, 0.2), (3.1, 0.32), (5.9, 0.15)): elipsoide('EP', VERDE, en(x, Z_PIE + 0.34, Y_BOCA + y), (0.2, 0.12, 0.26))

# ==================================================================================
# 4. SAN BASILIO
# ==================================================================================
G0 = math.atan2(math.cos(GIRO), math.sin(GIRO))                                      # hacia dónde mira su cara de la plaza
def aro (x, z, y, r, n=8, g=G0): return [P(x + r * math.cos(g + 2 * math.pi * (i - 0.5) / n), z + r * math.sin(g + 2 * math.pi * (i - 0.5) / n), y) for i in range(n)]
def uvs_de (cel, f0=0.0, f1=1.0, h0=0.0, h1=1.0):
    u0, v0, u1, v1 = CEL[cel]; U, W = (lambda f: u0 + (u1 - u0) * f), (lambda f: v0 + (v1 - v0) * f)
    return [(U(f0), W(h0)), (U(f1), W(h0)), (U(f1), W(h1)), (U(f0), W(h1))]
def faja (grupo, mat, x, z, y0, r0, y1, r1, cel=None, n=8, rep=1, h0=0.0, h1=1.0, g=G0, baldosa=3.0):
    """Un anillo de n caras entre dos alturas, con un trozo de la imagen en cada una (o su textura repetida)."""
    a, b = aro(x, z, y0, r0, n, g), aro(x, z, y1, r1, n, g)
    for i in range(n):
        j = (i + 1) % n; c = (a[i] + a[j] + b[i] + b[j]) / 4; d = c - P(x, z, c.z - 0.6 * (abs(r0 - r1) > abs(y1 - y0) * 0.6))
        for k in range(rep):
            f0, f1 = k / rep, (k + 1) / rep; q = [a[j].lerp(a[i], f0), a[j].lerp(a[i], f1), b[j].lerp(b[i], f1), b[j].lerp(b[i], f0)]
            if r1 < 1e-4: q = q[:3]
            cara(grupo, mat, q, uvs=uvs_de(cel, h0=h0, h1=h1)[:len(q)] if cel else None, hacia=d, baldosa=None if cel else baldosa)
def kokos (x, z, y, r, n, w, h, cel, medio=0.0, fondo=0.5, g=G0):
    """Una hilera de kokoshniki: el arco rojo y blanco y su canto verde, con la punta apenas marcada."""
    U, W = (lambda X: CEL[cel][0] + (CEL[cel][2] - CEL[cel][0]) * (X + 1) / 2), (lambda Y: CEL[cel][1] + (CEL[cel][3] - CEL[cel][1]) * Y)
    for i in range(n):
        an = g + 2 * math.pi * (i + medio) / n; c, s = math.cos(an), math.sin(an)
        p = lambda X, Y, d=0.0: P(x + c * (r - d) + s * X * w / 2, z + s * (r - d) - c * X * w / 2, y + Y * h * (1.0 + 0.12 * (abs(X) < 0.05)))
        arco = [(math.cos(math.pi * k / 6), math.sin(math.pi * k / 6)) for k in range(7)]
        f = P(x + c, z + s) - P(x, z)
        cara('EV', BASIL, [p(X, Y) for X, Y in arco], uvs=[(U(X), W(Y)) for X, Y in arco], hacia=f)
        for (X0, Y0), (X1, Y1) in zip(arco, arco[1:]):
            q = [p(X0, Y0), p(X1, Y1), p(X1, Y1, fondo), p(X0, Y0, fondo)]
            cara('EV', VERDE_C, q, hacia=(q[0] + q[1]) / 2 - p(0, 0))
def perfil_en (tabla, t):
    """(alto, radio) a la fracción t del recorrido de la cúpula."""
    l = [0.0]
    for (h0, r0), (h1, r1) in zip(tabla, tabla[1:]): l.append(l[-1] + math.hypot(h1 - h0, r1 - r0))
    s = t * l[-1]; i = max(0, min(len(tabla) - 2, next((k for k in range(len(l) - 1) if l[k + 1] >= s), len(tabla) - 2))); f = (s - l[i]) / (l[i + 1] - l[i])
    return tabla[i][0] + (tabla[i + 1][0] - tabla[i][0]) * f, tabla[i][1] + (tabla[i + 1][1] - tabla[i][1]) * f
def gajos (x, z, tabla, cel, n, gira=0.0, hondo=0.05, filas=13, grupo='EV'):
    """Una cúpula de gajos abombados que suben (o se retuercen `gira` radianes)."""
    u0, v0, u1, v1 = CEL[cel]; antes = None
    for j in range(filas + 1):
        t = j / filas; h, r = perfil_en(tabla, t); fila = []
        for i in range(n * 2 + 1):
            an = G0 + 2 * math.pi * i / (n * 2) + gira * t; rr_ = r * (1 + (hondo if i % 2 else -hondo) * (1 - 0.6 * t))
            fila.append((P(x + rr_ * math.cos(an), z + rr_ * math.sin(an), h), v0 + (v1 - v0) * t))
        if antes:
            for i in range(n * 2):
                f = (i % 4) / 4; U = [u0 + (u1 - u0) * (f + d) for d in (0.003, 0.247)]
                q = [antes[i], antes[i + 1], fila[i + 1], fila[i]]; m = sum((p for p, _ in q), V((0, 0, 0))) / 4
                cara(grupo, CUPULA, [p for p, _ in q], uvs=[(U[0], q[0][1]), (U[1], q[1][1]), (U[1], q[2][1]), (U[0], q[3][1])], hacia=m - P(x, z, h if h < tabla[0][0] + 1.5 else tabla[0][0] + 2.0))
        antes = fila
def puntas (x, z, tabla, cel_de, nu, nv, sale=0.32, fondo=None):
    """Una cúpula erizada de pirámides en rombo; `cel_de(i, j)` da el color de cada una."""
    def p (i, j, k=0.0):
        h, r = perfil_en(tabla, min(1.0, max(0.0, j / nv))); an = G0 + 2 * math.pi * i / nu
        return P(x + (r + k) * math.cos(an), z + (r + k) * math.sin(an), h)
    for j in range(nv + 1):
        for i in range(nu):
            c = i + (j % 2) / 2; k = sale * perfil_en(tabla, j / nv)[1] / 4.5
            e = [p(c - 0.5, j), p(c, j - 1), p(c + 0.5, j), p(c, j + 1)]; pico = p(c, j, k)
            u0, v0, u1, v1 = CEL[cel_de(i, j)]
            for a, b in zip(e, e[1:] + e[:1]):
                if (a - b).length < 0.02 or (b - a).cross(pico - a).length < 1e-4: continue
                cara('EV', PUNTA, [a, b, pico], uvs=[(u0, v0), (u1, v0), ((u0 + u1) / 2, v1)], hacia=pico - P(x, z, (a.z + b.z + pico.z) / 3 - 0.3))
def remate (x, z, y, r, alto, cruz=5.0, y0_cono=None):
    """El cuello dorado y la cruz ortodoxa, de cara a la plaza."""
    torno('EV', ORO, en(x, z, y), [(r, 0.0), (r * 0.62, alto * 0.3), (r * 0.34, alto * 0.75), (r * 0.3, alto)], lados=8, tapas=(False, False))
    elipsoide('EV', ORO, en(x, z, y + alto + r * 0.3), (r * 0.62, r * 0.62, r * 0.62), 2)
    b0 = y + alto + r * 0.5; q = local(x, z, GIRO)
    barra('EV', ORO, q(0, 0, b0), q(0, 0, b0 + cruz), 0.16)
    for h, m, baja in ((0.84, 0.13, 0.0), (0.66, 0.28, 0.0), (0.34, 0.16, 0.07)): barra('EV', ORO, q(-m * cruz, 0, b0 + cruz * (h + baja)), q(m * cruz, 0, b0 + cruz * (h - baja)), 0.14)
def lienzo (cel, a, b, y0, y1, ancho, fuera, h1=1.0):
    """Un trozo de muro en vanos enteros; si no cabe ni uno, medio (sin aplastar el dibujo)."""
    l = math.hypot(b[0] - a[0], b[1] - a[1])
    if l < 0.25: return
    n = max(1, round(l / ancho)); k = l / n / ancho; f0, f1 = (0.0, 1.0) if k > 0.72 else ((0.5, 1.0) if cel == 'E' else (0.5 - k / 2, 0.5 + k / 2))
    for i in range(n):
        p, q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (i / n, (i + 1) / n)]
        cara('P', BASIL, [P(*p, y0), P(*q, y0), P(*q, y1), P(*p, y1)], uvs=uvs_de(cel, f0, f1, 0.0, h1), hacia=fuera)
def cuerpo (planta, alto_bajo=4.7, alto=8.7, tejado=True, area=783, pend=0.62):
    """El bajo de arcos, la galería y su tejado de chapa."""
    s = signo_de(planta)
    for a, b in zip(planta, planta[1:] + planta[:1]):
        d = P((b[1] - a[1]) * s, -(b[0] - a[0]) * s) - P(0, 0)
        lienzo('D', a, b, 0.0, alto_bajo, 4.8, d)
        if alto > alto_bajo: lienzo('E', a, b, alto_bajo, alto, 4.8, d)
        l = math.hypot(b[0] - a[0], b[1] - a[1])                                     # la cornisa, que sobresale y da sombra
        if l > 0.4:
            e = d.normalized() * 0.28; q = [P(*a, alto - 0.3), P(*b, alto - 0.3)]
            cara('EV', VERDE_C, [q[0] + e, q[1] + e, q[1] + e + V((0, 0, 0.3)), q[0] + e + V((0, 0, 0.3))], hacia=d); cara('EV', BLANCO, [q[0], q[1], q[1] + e, q[0] + e], hacia=ABAJO)
    if tejado: cubierta('P', TEJADO, planta, alto, area, alero=0.28, pend=pend, tapa=NIEVE)
CUERPO = [(10.2, -103.5), (14.3, -101.9), (18.1, -103.8), (19.5, -107.7), (17.7, -111.4), (13.4, -113.0), (15.5, -118.9), (7.9, -121.5), (9.4, -125.6), (7.9, -129.0), (4.3, -130.3), (0.9, -128.7), (-0.6, -124.4), (-8.1, -127.1),
          (-10.4, -120.3), (-14.0, -121.6), (-17.1, -120.2), (-18.2, -116.9), (-16.6, -113.7), (-13.1, -112.5), (-15.5, -105.6), (-8.1, -103.0), (-9.4, -99.4), (-7.9, -96.2), (-4.6, -95.0), (-1.5, -96.5), (-0.1, -100.2), (8.0, -97.4)]
cuerpo(CUERPO)
cuerpo([(0.9, -94.9), (5.6, -93.2), (4.8, -90.6), (10.6, -88.5), (14.4, -100.6), (10.6, -103.0), (8.2, -96.9), (0.2, -99.6)], 4.3, 8.0, area=92, pend=0.7)      # la escalera cubierta
cuerpo([(-9.7, -98.9), (-14.1, -100.4), (-15.8, -95.6), (-23.1, -98.1), (-21.7, -102.4), (-25.8, -103.7), (-26.5, -105.6), (-25.3, -108.5), (-25.7, -111.2), (-24.7, -114.0), (-22.4, -115.7), (-19.6, -114.9), (-17.0, -113.9), (-13.4, -112.2), (-15.2, -105.9), (-8.6, -103.4)], 5.0, 5.0, area=190, pend=0.7)   # la capilla del santo
def porche (x, z, m, alto, tienda, pilares=True):
    """Un porche de escalera: cuatro pilares gordos, arcos entre ellos y la tienda de teja verde."""
    q = local(x, z, GIRO)
    if pilares:
        for a in (-1, 1):
            for b in (-1, 1):
                c0, c1 = (min(a * m, a * (m - 1.1)), max(a * m, a * (m - 1.1))), (min(b * m, b * (m - 1.1)), max(b * m, b * (m - 1.1)))
                for (p0, p1), d in zip((((c0[0], c1[1]), (c0[1], c1[1])), ((c0[1], c1[0]), (c0[0], c1[0])), ((c0[1], c1[1]), (c0[1], c1[0])), ((c0[0], c1[0]), (c0[0], c1[1]))), ((0, 1), (0, -1), (1, 0), (-1, 0))):
                    cara('P', BASIL, [q(*p0, 0), q(*p1, 0), q(*p1, alto * 0.62), q(*p0, alto * 0.62)], uvs=uvs_de('N', 0, 1, 0, 0.55), hacia=q(*d) - q(0, 0))
        for (ua, ub), g in (((1, 0), (0, 1)), ((1, 0), (0, -1)), ((0, 1), (1, 0)), ((0, 1), (-1, 0))):    # el arco de cada lado, con la pesa colgando en medio
            p = lambda t, h, d=0.0: q(ua * t + g[0] * (m - d), ub * t + g[1] * (m - d), h); f = q(*g) - q(0, 0); w = m - 1.0
            for s in (-1, 1):
                pts = [(s * w * (1 - k / 5), alto * 0.62 + math.sin(math.pi * k / 5) ** 0.8 * alto * 0.2) for k in range(6)]
                for (t0, h0), (t1, h1) in zip(pts, pts[1:]):
                    cara('P', BASIL, [p(t0, h0), p(t1, h1), p(t1, alto), p(t0, alto)], uvs=[(CEL['O'][0] + (CEL['O'][2] - CEL['O'][0]) * (t / (2 * m) + 0.5), CEL['O'][1] + (CEL['O'][3] - CEL['O'][1]) * (h / alto - 0.55)) for t, h in ((t0, h0), (t1, h1), (t1, alto), (t0, alto))], hacia=f)
                    cara('P', BASIL, [p(t0, h0), p(t1, h1), p(t1, h1, 1.0), p(t0, h0, 1.0)], uvs=uvs_de('O'), hacia=ABAJO)
            cara('P', BASIL, [p(-m, alto * 0.62), p(-w, alto * 0.62), p(-w, alto), p(-m, alto)], uvs=uvs_de('O', 0, 0.3), hacia=f); cara('P', BASIL, [p(w, alto * 0.62), p(m, alto * 0.62), p(m, alto), p(w, alto)], uvs=uvs_de('O', 0, 0.3), hacia=f)
    R2 = math.sqrt(2)
    faja('P', BASIL, x, z, alto, m * R2, alto + 0.6, m * R2, 'J', n=4, rep=2); faja('EV', VERDE_C, x, z, alto + 0.6, (m + 0.35) * R2, alto + 0.8, (m + 0.35) * R2, n=4)
    kokos(x, z, alto + 0.8, m * 0.98, 4, m * 0.95, m * 0.4, 'G', fondo=0.8); faja('EV', VERDE_T, x, z, alto + 0.8, (m + 0.3) * R2, alto + 1.5, m * 0.98, n=4)
    for k in range(4):
        t0, t1 = k / 4, (k + 1) / 4; r_ = lambda t: m * 0.94 * (1 - t) + 0.34 * t
        faja('P', BASIL, x, z, alto + 1.2 + tienda * t0, r_(t0), alto + 1.2 + tienda * t1, r_(t1), 'L', h0=t0, h1=t1)
    y = alto + 1.2 + tienda
    torno('EV', VERDE_T, en(x, z, y - 0.1), [(0.3, 0.0), (0.34, 0.5), (0.62, 0.9), (0.62, 1.2), (0.34, 1.7), (0.1, 2.1)], lados=10, tapas=(False, False)); barra('EV', ORO, P(x, z, y + 1.9), P(x, z, y + 3.4), 0.1)
    q2 = local(x, z, GIRO); barra('EV', ORO, q2(-0.45, 0, y + 2.9), q2(0.45, 0, y + 2.9), 0.09)
porche(6.2, -85.4, 3.5, 4.7, 5.6)
porche(20.4, -127.0, 3.5, 4.7, 5.6)
porche(9.4, -95.0, 2.9, 8.0, 4.6, pilares=False); porche(18.0, -120.4, 2.9, 8.0, 4.6, pilares=False)

def grande (x, z, cupula, alta=0.0):
    """Una de las cuatro torres de la cruz; `alta`: la de levante, más fina y alargada."""
    a = alta
    faja('P', BASIL, x, z, 9.8, 4.0, 18.3, 4.0, 'A'); faja('P', BASIL, x, z, 18.3, 4.05, 19.0 + a * 0.4, 4.55, 'H'); faja('P', BASIL, x, z, 19.0 + a * 0.4, 4.55, 19.7 + a * 0.6, 4.6, 'J', rep=2)
    y = 19.7 + a * 0.6; kokos(x, z, y, 4.25, 8, 3.3, 1.9, 'F', fondo=0.9); kokos(x, z, y + 1.0, 3.75, 8, 2.9, 1.7, 'G', medio=0.5, fondo=0.6)
    faja('EV', VERDE_T, x, z, y, 4.5, y + 2.0, 3.3 - a * 0.1); r = 3.5 - 0.5 * a; h = 26.3 + a * 2.0
    faja('P', BASIL, x, z, y + 0.4, r, h, r, 'B'); faja('P', BASIL, x, z, h, r + 0.02, h + 0.7, r + 0.5, 'H'); faja('EV', BASIL, x, z, h + 0.7, r + 0.46, h + 1.05, r + 0.1, 'I')
    cupula(x, z, h + 0.9)
def chica (x, z, cupula):
    faja('P', BASIL, x, z, 9.8, 2.9, 12.6, 2.9, 'A', h0=0.5, h1=0.95)
    for k, (y, r, w) in enumerate(((12.4, 3.3, 2.6), (13.7, 3.05, 2.4), (15.0, 2.8, 2.2))): kokos(x, z, y, r, 8, w, w * 0.64, 'F' if k == 0 else 'G', medio=k % 2 / 2, fondo=0.6)
    faja('EV', VERDE_T, x, z, 12.4, 3.5, 16.4, 2.5)
    faja('P', BASIL, x, z, 15.4, 2.5, 20.0, 2.5, 'B'); faja('P', BASIL, x, z, 20.0, 2.52, 20.6, 2.9, 'H'); faja('EV', BASIL, x, z, 20.6, 2.86, 20.9, 2.45, 'I'); cupula(x, z, 20.8)
def bulbo (y, k=1.0, kh=1.0):
    """El perfil medido de las cúpulas grandes, desde su anillo."""
    return [(y + h * kh, r * k) for h, r in ((0.0, 3.45), (0.5, 4.0), (1.5, 4.5), (2.5, 4.95), (3.1, 5.0), (4.0, 4.55), (4.6, 4.05), (5.2, 3.45), (6.1, 2.9), (6.7, 2.3), (7.3, 1.75), (7.9, 1.25), (8.7, 0.85), (9.3, 0.6))]
zig = lambda a, b, n: lambda i, j: a if ((i + (j % 2) * (1 if (j // 2) % 2 else 0) + j // 2) % n) * 2 < n else b
def c_norte (x, z, y): gajos(x, z, bulbo(y), 'azul', 24, gira=0.35, hondo=0.045, filas=14); remate(x, z, y + 9.1, 0.66, 3.4)
def c_este (x, z, y): gajos(x, z, bulbo(y, 0.94, 1.12), 'verde', 16, gira=2.3, hondo=0.085, filas=20); remate(x, z, y + 10.2, 0.6, 2.2)
def c_oeste (x, z, y): puntas(x, z, bulbo(y), lambda i, j: 'p-rojo' if (j // 2) % 2 == 0 else 'p-verde', 18, 15, 0.42); remate(x, z, y + 9.1, 0.66, 3.4)
def c_sur (x, z, y): puntas(x, z, bulbo(y), lambda i, j: 'p-rosa' if (j // 2) % 2 == 0 else 'p-blanco', 18, 15, 0.3); remate(x, z, y + 9.1, 0.66, 3.4)
peq = lambda y: bulbo(y, 0.61, 0.79)
def c_noroeste (x, z, y): puntas(x, z, peq(y), lambda i, j: 'p-amarillo', 16, 13, 0.5); remate(x, z, y + 7.2, 0.42, 1.9, 3.2)
def c_nordeste (x, z, y): puntas(x, z, peq(y), lambda i, j: 'p-malla', 14, 11, 0.42); remate(x, z, y + 7.2, 0.42, 1.9, 3.2)
def c_suroeste (x, z, y): puntas(x, z, peq(y), lambda i, j: 'p-verde' if (i + j // 2) % 2 else 'p-amarillo', 16, 13, 0.42); remate(x, z, y + 7.2, 0.42, 1.9, 3.2)
def c_sureste (x, z, y): gajos(x, z, peq(y), 'sureste', 14, gira=-0.9, hondo=0.06, filas=12); remate(x, z, y + 7.2, 0.42, 1.9, 3.2)
grande(-4.7, -99.7, c_norte); grande(4.7, -125.5, c_sur); grande(-13.4, -117.1, c_este, 1.0); grande(14.2, -107.6, c_oeste)
chica(5.7, -102.5, c_noroeste); chica(-10.4, -108.1, c_nordeste); chica(10.6, -116.5, c_suroeste); chica(-5.5, -122.2, c_sureste)
# La torre del centro, con sus kokoshniki en tres hileras, la tienda de azulejos y la cúpula dorada.
faja('P', BASIL, CX, CZ, 10.0, 7.5, 17.6, 7.5, 'C'); faja('P', BASIL, CX, CZ, 17.6, 7.5, 18.3, 7.9, 'H', rep=2)
kokos(CX, CZ, 18.3, 7.4, 8, 4.9, 2.6, 'F', fondo=0.8); faja('EV', VERDE_T, CX, CZ, 18.3, 7.8, 20.6, 6.9)
faja('P', BASIL, CX, CZ, 18.6, 7.0, 28.2, 7.0, 'C'); faja('P', BASIL, CX, CZ, 28.2, 7.0, 29.0, 7.5, 'H', rep=2); faja('P', BASIL, CX, CZ, 29.0, 7.5, 29.8, 7.5, 'J', rep=3)
for k, (y, r, n, w) in enumerate(((29.8, 6.9, 8, 5.2), (32.2, 6.3, 16, 2.7), (34.0, 5.7, 8, 4.4), (36.2, 5.0, 16, 2.2))): kokos(CX, CZ, y, r, n, w, w * 0.56, 'F' if n == 8 else 'G', medio=k % 2 / 2, fondo=1.0)
faja('EV', VERDE_T, CX, CZ, 29.8, 7.3, 39.4, 4.4); faja('P', BASIL, CX, CZ, 36.6, 4.9, 39.4, 4.9, 'B', h0=0.3, h1=0.75); faja('P', BASIL, CX, CZ, 39.4, 4.9, 40.2, 5.5, 'H')
kokos(CX, CZ, 40.2, 4.7, 8, 3.7, 2.5, 'F', fondo=1.0)
for k in range(7):
    t0, t1 = k / 7, (k + 1) / 7; faja('P', BASIL, CX, CZ, 40.2 + 14.4 * t0, 4.4 - 3.35 * t0, 40.2 + 14.4 * t1, 4.4 - 3.35 * t1, 'K', h0=t0, h1=t1)
faja('P', BASIL, CX, CZ, 54.6, 1.15, 56.6, 1.1, 'B', h0=0.2, h1=0.9); faja('EV', BASIL, CX, CZ, 56.6, 1.35, 56.9, 1.2, 'I')
gajos(CX, CZ, bulbo(56.8, 0.42, 0.6), 'dorada', 10, hondo=0.05, filas=9); remate(CX, CZ, 62.2, 0.3, 0.6, 4.4)
# La capilla del santo, con su cupulín, y el campanario, detrás a la izquierda.
faja('P', BASIL, -17.8, -110.6, 6.0, 2.1, 13.4, 2.0, 'B'); faja('EV', BASIL, -17.8, -110.6, 13.4, 2.3, 13.9, 2.0, 'H')
gajos(-17.8, -110.6, bulbo(13.8, 0.58, 0.72), 'capilla', 12, hondo=0.06, filas=11); remate(-17.8, -110.6, 20.4, 0.36, 1.4, 3.0)
TX, TZ = -15.9, -134.2
faja('P', BASIL, TX, TZ, 0.0, 6.6, 5.0, 6.6, 'D', n=4, rep=2); faja('P', BASIL, TX, TZ, 5.0, 6.5, 9.3, 6.5, 'A', n=4, rep=3, h0=0.4); faja('EV', VERDE_T, TX, TZ, 9.3, 6.9, 10.0, 4.4, n=4)
faja('P', BASIL, TX, TZ, 9.3, 4.2, 13.6, 4.2, 'M'); faja('P', BASIL, TX, TZ, 13.6, 4.2, 14.3, 4.7, 'H')
for k in range(6):
    t0, t1 = k / 6, (k + 1) / 6; faja('P', BASIL, TX, TZ, 14.3 + 17.0 * t0, 4.5 - 3.9 * t0, 14.3 + 17.0 * t1, 4.5 - 3.9 * t1, 'L', h0=t0, h1=t1)
gajos(TX, TZ, bulbo(31.2, 0.26, 0.34), 'campana', 8, hondo=0.05, filas=7); remate(TX, TZ, 34.3, 0.2, 0.5, 2.6)
print('SAN BASILIO hecho', round(time.time() - H.E.t0, 1), 's')

# --- el monumento a Minin y Pozharski, sobre la boca ------------------------------------
MX, MZ_ = -1.9, -82.7
def minin ():
    """De bronce sobre granito: Minin, de pie, señala al Kremlin con el brazo en alto; Pozharski
    se incorpora a su lado, con el escudo en el suelo."""
    y0 = 0.0; q = local(MX, MZ_, 0.12)
    for m, f, h in ((3.5, 2.5, 0.35), (3.1, 2.1, 0.35)): cajon('P', GRANITO, lambda a, b, h_, y=y0: q(a, b, h_), -m, m, -f, f, y0, y0 + h, techo=NIEVE, vano=2.0); y0 += h
    for (m, f), (m2, f2), h0, h1 in (((2.7, 1.75), (2.55, 1.6), 0.0, 0.45), ((2.3, 1.38), (2.3, 1.38), 0.45, 2.3), ((2.55, 1.6), (2.55, 1.6), 2.3, 2.6)):
        e = lambda m_, f_, h: [q(-m_, f_, y0 + h), q(m_, f_, y0 + h), q(m_, -f_, y0 + h), q(-m_, -f_, y0 + h)]
        a, b = e(m, f, h0), e(m2, f2, h1)
        for i in range(4): cara('EV', PEDESTAL, [a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]], hacia=(a[i] + a[(i + 1) % 4]) / 2 - q(0, 0, y0 + h0))
        cara('EV', PEDESTAL, b, hacia=ARRIBA)
    cara('EV', BRONCE, [q(-1.8, 1.42, y0 + 0.75), q(1.8, 1.42, y0 + 0.75), q(1.8, 1.42, y0 + 1.95), q(-1.8, 1.42, y0 + 1.95)], hacia=q(0, 1) - q(0, 0))    # el relieve del frente
    for k in range(11):
        a = -1.6 + k * 0.32; elipsoide('EV', BRONCE, en(MX + a, MZ_ + 1.46, y0 + 1.2 + 0.08 * (k % 2)), (0.13, 0.08, 0.3), 1); elipsoide('EV', BRONCE, en(MX + a, MZ_ + 1.48, y0 + 1.6 + 0.08 * (k % 2)), (0.08, 0.07, 0.09), 1)
    y = y0 + 2.6
    def hueso (a, b, r0, r1=None):
        """Un miembro: un huso redondo de `a` a `b`."""
        d = b - a; m4 = M.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); l = d.length; r1 = r1 or r0
        torno('EV', BRONCE, m4, [(r0 * 0.7, -r0 * 0.4), (r0, 0.06 * l), (r0 * 1.05, 0.35 * l), ((r0 + r1) / 2, 0.7 * l), (r1, 0.95 * l), (r1 * 0.6, l + r1 * 0.4)], lados=9)
    bola = lambda a, b, h, rx, ry, rz: elipsoide('EV', BRONCE, en(MX + a, MZ_ + b, y + h), (rx, ry, rz), 2)
    p = lambda a, b, h: q(a, b, y + h)
    # Minin: de pie a la izquierda, el brazo derecho arriba
    hueso(p(-0.95, 0.35, 0.0), p(-0.85, 0.2, 1.5), 0.2, 0.3); hueso(p(-0.35, -0.3, 0.0), p(-0.55, -0.05, 1.5), 0.2, 0.3)
    bola(-0.72, 0.05, 2.0, 0.5, 0.36, 0.75); bola(-0.74, 0.05, 2.65, 0.58, 0.36, 0.42); hueso(p(-0.74, 0.05, 2.9), p(-0.76, 0.1, 3.3), 0.16); bola(-0.78, 0.12, 3.5, 0.24, 0.27, 0.33); bola(-0.78, 0.24, 3.3, 0.18, 0.16, 0.2)
    hueso(p(-1.2, 0.05, 2.85), p(-1.6, 0.25, 3.5), 0.19, 0.15); hueso(p(-1.6, 0.25, 3.5), p(-1.75, 0.5, 4.35), 0.15, 0.1); bola(-1.78, 0.55, 4.5, 0.1, 0.1, 0.2)
    hueso(p(-0.25, 0.1, 2.8), p(0.1, 0.35, 2.2), 0.18, 0.14); hueso(p(0.1, 0.35, 2.2), p(0.35, 0.6, 1.9), 0.14, 0.1)
    for k in range(5): a = -1.15 + k * 0.2; hueso(p(a, 0.2 - 0.06 * k, 0.75), p(-0.9 + k * 0.1, 0.2, 1.8), 0.13, 0.12)                       # la túnica, a pliegues
    for k in range(5): hueso(p(-1.25 + k * 0.26, -0.5, 0.1), p(-1.05 + k * 0.17, -0.28, 2.85), 0.17, 0.13)                                  # la capa, a la espalda
    # Pozharski: sentado a la derecha, con el escudo y la espada
    bola(1.0, -0.25, 0.55, 0.75, 0.6, 0.6); bola(0.92, -0.05, 1.45, 0.46, 0.36, 0.72); bola(0.9, 0.0, 1.95, 0.55, 0.36, 0.36); hueso(p(0.88, 0.05, 2.2), p(0.84, 0.12, 2.5), 0.15); bola(0.82, 0.16, 2.72, 0.22, 0.26, 0.31)
    hueso(p(0.75, 0.15, 0.95), p(0.5, 0.95, 1.0), 0.26, 0.2); hueso(p(0.5, 0.95, 1.0), p(0.45, 1.0, 0.05), 0.19, 0.13); hueso(p(1.25, 0.1, 0.9), p(1.5, 0.95, 0.75), 0.26, 0.19); hueso(p(1.5, 0.95, 0.75), p(1.65, 1.1, 0.02), 0.18, 0.12)
    hueso(p(0.42, 0.1, 2.05), p(0.1, 0.45, 1.75), 0.17, 0.13); hueso(p(1.4, 0.0, 2.05), p(1.85, 0.15, 1.5), 0.18, 0.14); hueso(p(1.85, 0.15, 1.5), p(1.95, 0.45, 1.05), 0.13, 0.1)
    torno('EV', BRONCE, M.Translation(p(2.05, 0.55, 0.62)) @ (p(0.45, 1, 0.25) - p(0, 0, 0)).to_track_quat('Z', 'Y').to_matrix().to_4x4(), [(0.64, -0.06), (0.68, 0.0), (0.56, 0.08), (0.2, 0.15), (0.0, 0.2)], lados=18)
    barra('EV', BRONCE, p(0.3, 0.75, 1.9), p(-0.05, 1.15, 0.1), 0.07); barra('EV', BRONCE, p(0.12, 0.72, 1.62), p(0.42, 0.9, 1.62), 0.06)
    for a, b, h, r_ in ((-0.76, 0.02, 2.98, 0.42), (-0.78, 0.1, 3.8, 0.18), (0.88, 0.0, 2.24, 0.42), (0.82, 0.14, 3.0, 0.17)): elipsoide('EV', NIEVE_L, en(MX + a, MZ_ + b, y + h), (r_, r_ * 0.75, 0.07), 2)    # la nieve en los hombros
minin()

# --- la verja del jardín y la nieve ------------------------------------------------------
def verja (pts, grupo='EV', paso=4.0, pilares=True):
    """Murete de granito, postes de piedra y reja de hierro con puntas."""
    for a, b in zip(pts, pts[1:]):
        l = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, round(l / paso)); t = ((b[0] - a[0]) / l, (b[1] - a[1]) / l); nr = (-t[1], t[0])
        f = lambda s, d, h: P(a[0] + t[0] * s + nr[0] * d, a[1] + t[1] * s + nr[1] * d, h)
        for k in range(n):                                                            # de poste a poste: una esquina dentro del poste sale negra
            s0, s1 = l * k / n + 0.32, l * (k + 1) / n - 0.32
            for d in (-1, 1): cara(grupo, GRANITO, [f(s0, d * 0.25, 0.05), f(s1, d * 0.25, 0.05), f(s1, d * 0.25, 0.6), f(s0, d * 0.25, 0.6)], hacia=f(0, d, 0) - f(0, 0, 0), baldosa=2.0)
        cara(grupo, NIEVE_L, [f(0, -0.27, 0.64), f(l, -0.27, 0.64), f(l, 0.27, 0.64), f(0, 0.27, 0.64)], hacia=ARRIBA)
        for k in range(n + 1):
            c = f(l * k / n, 0, 0)
            if pilares: cubo(grupo, GRANITO, c + V((0, 0, 1.1)), (0.55, 0.55, 2.2), math.atan2(-t[1], t[0])); elipsoide(grupo, NIEVE_L, M.Translation(c + V((0, 0, 2.2))), (0.36, 0.36, 0.16), 1)
            if k < n:
                for h in (0.95, 1.85): barra(grupo, FUNDICION, f(l * k / n, 0, h), f(l * (k + 1) / n, 0, h), 0.05)
                m = max(4, round(l / n / 0.42))
                for j in range(1, m): s = l * (k + j / m) / n; barra(grupo, FUNDICION, f(s, 0, 0.72), f(s, 0, 2.05), 0.035)
verja([(-5.9, -83.4), (-19.5, -90.6), (-33.0, -97.4)]); verja([(9.4, -80.2), (13.2, -79.2), (23.0, -99.5)])
verja([(23.0, -99.5), (38.0, -128.0), (-12.0, -158.0), (-22.0, -146.0), (-30.5, -131.0), (-34.0, -118.0), (-34.3, -108.0), (-33.0, -97.4)], 'T', 9.0)
def cordon (x, z0, z1, ancho, alto, semilla):
    """El cordón de nieve que deja la pala: bajo, roto a trechos y con sus terrones (corrido y liso
    parecía un tubo hinchable)."""
    R_ = random.Random(int(semilla * 100)); antes, previo = None, 0.0
    DS = ((-0.5, 0.0), (-0.36, 0.34), (-0.2, 0.74), (-0.04, 1.0), (0.12, 0.84), (0.3, 0.42), (0.5, 0.0))
    for z in np.arange(z0, z1 + 0.01, 0.55):
        z = float(z); roto = sm(0.3, 0.52, vn(z / 3.4 + semilla, semilla * 2)); f = sm(z0, z0 + 2.0, z) * (1 - sm(z1 - 2.0, z1, z)) * roto * (0.5 + 0.8 * vn(z / 1.7, semilla + 2))
        w = ancho * (0.55 + 0.45 * f + 0.4 * vn(z / 2.2, semilla + 4)); c = x + 0.7 * (vn(z / 4.0, semilla + 9) - 0.5)
        fila = [(P(c + d * w, z, -0.05 + alto * f * h * (0.75 + 0.5 * vn(z / 0.5 + d * 9, d * 7 + semilla))), (d * w / 2.2, z / 2.2)) for d, h in DS]
        if antes and f + previo > 0.05:
            for i in range(len(DS) - 1): q = [antes[i], antes[i + 1], fila[i + 1], fila[i]]; cara('EV', MONTON, [p for p, _ in q], uvs=[u for _, u in q], hacia=ARRIBA)
        antes, previo = fila, f
        if R_.random() < 0.55:
            r_ = R_.uniform(0.07, 0.24); elipsoide('EV', NIEVE_L, en(c + R_.uniform(-0.75, 0.75) * w, z, r_ * 0.3, R_.random() * 3), (r_, r_ * 0.8, r_ * 0.7), 1)
cordon(-9.8, -60.0, 8.0, 2.1, 0.5, 1.3); cordon(9.7, -37.5, 8.0, 1.9, 0.46, 7.7); cordon(9.6, -60.5, -50.5, 1.9, 0.5, 3.1)
cordon(-10.2, -80.5, -63.0, 1.8, 0.45, 5.5); cordon(10.4, -77.5, -62.0, 2.2, 0.6, 2.2)
for x, z, r_, h in ((16.6, -20.0, 2.5, 1.5), (18.6, -23.0, 2.1, 1.1), (-15.5, -62.0, 2.2, 1.1), (15.8, -69.0, 2.8, 1.5), (-24.0, -74.0, 3.0, 1.4)):       # los montones que juntó la quitanieves
    n_, m_ = 16, 5; filas = [[P(x + r_ * (1 - j / m_) * (1 + 0.2 * (vn(i * 1.3 + x, j) - 0.5)) * math.cos(6.2832 * i / n_), z + r_ * (1 - j / m_) * (1 + 0.2 * (vn(i * 1.3 + x, j) - 0.5)) * math.sin(6.2832 * i / n_), -0.03 if j == 0 else h * math.sin(math.pi / 2 * (j / m_) ** 0.8) * (0.85 + 0.3 * vn(i + z, j * 2.0))) for i in range(n_)] for j in range(m_)] + [[P(x, z, h)] * n_]
    for a, b in zip(filas, filas[1:]):
        for i in range(n_):
            q = [a[i], a[(i + 1) % n_], b[(i + 1) % n_], b[i]]
            q = q if (b[0] - b[1]).length > 1e-4 else q[:3]; cara('EV', MONTON, q, uvs=[(p.x / 2.2, p.y / 2.2) for p in q], hacia=ARRIBA)

# --- lo de la plaza ------------------------------------------------------------------------
# El ruedo de la base alien.
torno('P', GRANITO, en(BASE[0], BASE[1]), [(5.15, -0.1), (5.15, 0.4), (4.7, 0.4), (4.7, 0.04)], lados=28, u_rep=12, v_m=1.2, tapas=(False, False))
RUEDO = material('ruedo', de_polyhaven('cobblestone_floor_04', 512, 0xa9a49d, 0.7), rug=0.95)
cara('P', RUEDO, [P(BASE[0] + 4.7 * math.cos(2 * math.pi * i / 28), BASE[1] + 4.7 * math.sin(2 * math.pi * i / 28), 0.04) for i in range(28)], hacia=ARRIBA, baldosa=3.0)
def farola (x, z, alto=7.4, grupo='EV'):
    """Las farolas de la plaza: fuste estriado gris y cuatro brazos en voluta con su farol."""
    torno(grupo, GRIS_F, en(x, z), [(0.52, 0.0), (0.52, 0.5), (0.36, 0.7), (0.3, 1.5), (0.36, 1.6), (0.2, 1.8), (0.15, 3.6), (0.2, 3.7), (0.13, 3.8), (0.1, alto - 0.8), (0.2, alto - 0.7), (0.09, alto - 0.5), (0.07, alto + 0.5)], lados=10, tapas=(False, False))
    for k in range(4):
        an = math.pi / 4 + k * math.pi / 2; c, s = math.cos(an), math.sin(an); ant = None
        for t in np.linspace(0, 1, 6):
            p = P(x + c * 1.05 * t, z + s * 1.05 * t, alto - 0.75 + 0.55 * math.sin(t * math.pi) + 0.05 * t)
            if ant: barra(grupo, GRIS_F, ant, p, 0.07)
            ant = p
        torno(grupo, FAROL, en(x + c * 1.05, z + s * 1.05, alto - 0.62), [(0.12, 0.0), (0.21, 0.1), (0.25, 0.55), (0.0, 0.6)], lados=8, tapas=(False, False)); torno(grupo, GRIS_F, en(x + c * 1.05, z + s * 1.05, alto - 0.06), [(0.29, 0.0), (0.14, 0.2), (0.03, 0.34)], lados=8, tapas=(True, False))
    torno(grupo, FAROL, en(x, z, alto + 0.5), [(0.13, 0.0), (0.24, 0.12), (0.29, 0.62), (0.0, 0.7)], lados=8, tapas=(False, False)); torno(grupo, GRIS_F, en(x, z, alto + 1.14), [(0.33, 0.0), (0.15, 0.24), (0.0, 0.44)], lados=8, tapas=(True, False))
for x, z in ((-10.6, 2.0), (-10.6, -22.0), (-10.6, -46.0), (10.4, -4.0), (10.4, -30.0), (12.2, -60.0), (-13.0, -76.0)): farola(x, z)
for x, z in ((-36.0, -52.0), (-50.0, -10.0), (36.0, -60.0), (38.0, -20.0), (40.0, 20.0), (-48.0, 30.0), (30.0, 46.0)): farola(x, z, grupo='T')
def caseta (x, z, giro, toldo, rota=False):
    """Un puesto de la feria de invierno: tablas, mostrador encendido, toldo a rayas y tejado nevado."""
    q = local(x, z, giro, 0.0); m, f = 1.6, 1.15; cae = 0.7 if rota else 0.0
    # La luz va en los vértices: uno metido bajo el alero sale negro (la pared acaba antes, con su tira
    # de sombra), y dos caras en el mismo plano se tapan la una a la otra (las de los lados, por dentro).
    for a0, a1, b0, b1, h1 in ((-m + 0.11, m - 0.11, -f + 0.02, -f + 0.12, 2.3), (-m, -m + 0.1, -f, f, 2.3), (m - 0.1, m, -f, f, 2.3 - cae), (-m + 0.11, m - 0.11, f - 0.12, f - 0.02, 1.0)):
        cajon('EV', TABLAS, q, a0, a1, b0, b1, 0.05, h1, vano=1.5)
        if h1 > 1.2: cajon('EV', TABLAS, q, a0, a1, b0, b1, h1, h1 + 0.2, vano=1.5, tapa=False)
    for a in (-m + 0.06, 0.0, m - 0.06): barra('EV', TABLAS, q(a, f - 0.05, 1.0), q(a, f - 0.05, 2.5), 0.12)
    if not rota:
        cara('EP', CALIDA, [q(-m + 0.12, -f + 0.14, 1.05), q(m - 0.12, -f + 0.14, 1.05), q(m - 0.12, -f + 0.14, 2.3), q(-m + 0.12, -f + 0.14, 2.3)], hacia=q(0, 1) - q(0, 0))
        for k in range(6): elipsoide('EV', TELAS_[k % 3], en(*((lambda p: (p.x, -p.y))(q(-1.3 + k * 0.52, f - 0.1, 0))), 1.12), (0.16, 0.13, 0.15), 1)
    for k in range(8):                                                                # el toldo
        a0, a1 = -m - 0.1 + k * 0.425, -m - 0.1 + (k + 1) * 0.425
        cara('EV', toldo if k % 2 else BLANCO, [q(a0, f, 2.42), q(a1, f, 2.42), q(a1, f + 0.95, 1.95), q(a0, f + 0.95, 1.95)], hacia=ARRIBA); cara('EV', toldo if k % 2 else BLANCO, [q(a0, f + 0.95, 1.95), q(a1, f + 0.95, 1.95), q((a0 + a1) / 2, f + 0.95, 1.72)], hacia=q(0, 1) - q(0, 0))
    dos_aguas('EV', TABLAS, lambda a, b, h: q(b, a, h - (cae if b > 0 else 0)), -f - 0.3, f + 0.3, -m - 0.2, m + 0.2, 2.5, 0.95, muro=TABLAS)
    dos_aguas('EV', NIEVE_L, lambda a, b, h: q(b, a, h - (cae if b > 0 else 0) + 0.16), -f - 0.22, f + 0.22, -m - 0.1, m + 0.1, 2.5, 0.95, muro=NIEVE_L)
PUESTOS = [(-14.2, -10.5), (-14.4, -16.4), (-14.0, -27.5), (-14.6, -33.5), (-14.1, -39.5), (-14.6, -52.0), (-15.2, -57.8)]
for k, (x, z) in enumerate(PUESTOS): caseta(x, z, math.pi / 2 + RNG.uniform(-0.1, 0.1), TELAS_[(0, 2)[k % 2]], rota=k == 3)
for k, (x, z) in enumerate(((-20.0, -14.0), (-20.4, -22.0), (-20.2, -44.0), (-20.6, -52.0))): caseta(x, z, -math.pi / 2, TELAS_[(2, 0)[k % 2]])
LUCES = [material(f'brillo-bombilla-{i}', color=c, emite=1.5) for i, c in enumerate([(1.0, 0.72, 0.3), (1.0, 0.2, 0.1), (0.25, 0.9, 0.4)])]
def luces (a, b, cae=0.9, n=12):
    """Una guirnalda de bombillas de feria."""
    p = lambda t: a.lerp(b, t) - V((0, 0, cae * 4 * t * (1 - t)))
    for i in range(n): barra('EV', FUNDICION, p(i / n), p((i + 1) / n), 0.03)
    for i in range(1, n): elipsoide('EP', LUCES[i % 3], M.Translation(p(i / n) - V((0, 0, 0.1))), (0.075, 0.075, 0.1), 1)
for z0, z1 in ((-22.0, 2.0), (-46.0, -22.0)): luces(P(-10.6, z0, 6.3), P(-10.6, z1, 6.3), 1.5, 22)
for z in (-22.0, -46.0): luces(P(-10.6, z, 6.3), P(-17.2, z + 3.0, 4.2), 0.7, 9)
for x, z in ((-17.2, -19.0), (-17.2, -43.0)): barra('EV', TABLAS, P(x, z, 0), P(x, z, 4.3), 0.16)
def arbolon (x, z, alto):
    """El árbol de Año Nuevo: un abeto enorme con sus bolas, sus luces y la estrella."""
    for k in range(9):
        t = k / 9; r0 = alto * 0.3 * (1 - t) + 0.25; y0, n = alto * (0.06 + 0.84 * t), 16; g = k * 0.4
        for i in range(n):
            a0, a1, am = g + 6.2832 * i / n, g + 6.2832 * (i + 1) / n, g + 6.2832 * (i + 0.5) / n; c = lambda r, an, h: P(x + r * math.cos(an), z + r * math.sin(an), h)
            pico = P(x, z, y0 + alto * 0.19); m = ABETO[(i + k) % 2]; dn = (c(1, am, 0.7) - c(0, am, 0))
            cara('EV', m, [c(r0 * 0.8, a0, y0 + 0.25), c(r0 * 1.06, am, y0 - 0.15), pico], hacia=dn); cara('EV', m, [c(r0 * 1.06, am, y0 - 0.15), c(r0 * 0.8, a1, y0 + 0.25), pico], hacia=dn)
            cara('EV', NIEVE_L, [c(r0 * 0.62, am - 0.1, y0 + 0.42), c(r0 * 1.0, am, y0 - 0.02), c(r0 * 0.62, am + 0.1, y0 + 0.42)], hacia=ARRIBA)
            if (i + k) % 2: elipsoide('EV' if i % 4 else 'EP', ORO if i % 4 else LUCES[1], en(x + r0 * math.cos(a0), z + r0 * math.sin(a0), y0 + 0.02), (0.17, 0.17, 0.17), 1)
    barra('EV', CORTEZA, P(x, z, 0), P(x, z, alto * 0.2), 0.5)
    for k in range(5):
        an = 2 * math.pi * k / 5 + math.pi / 2; c = lambda r, a: P(x + r * math.cos(a), z + 0.05, alto * 1.0 + 0.5 + r * math.sin(a))
        for lado in (-1, 1): cara('EP', ESTRELLA, [c(0.7, an), c(0.28, an + lado * 0.628), P(x, z + 0.25, alto + 0.5)], hacia=P(0, 1) - P(0, 0))
arbolon(-19.5, -69.0, 13.0)
def quitanieves (x, z, giro):
    """Un camión naranja de los del ayuntamiento, con la pala en diagonal."""
    q = local(x, z, giro); c = lambda m, a0, a1, b0, b1, h0, h1, t=None: cajon('EV', m, q, a0, a1, b0, b1, h0, h1, techo=t, vano=3.0)
    c(FUNDICION, -1.0, 1.0, -3.2, 3.0, 0.55, 0.95); c(NARANJA, -1.15, 1.15, 1.1, 2.9, 0.9, 1.75); c(NARANJA, -1.12, 1.12, 1.2, 2.75, 1.75, 2.62, NIEVE_L)
    cara('EV', VIDRIO, [q(-0.98, 2.77, 1.82), q(0.98, 2.77, 1.82), q(0.98, 2.77, 2.5), q(-0.98, 2.77, 2.5)], hacia=q(0, 1) - q(0, 0))
    for s in (-1, 1): cara('EV', VIDRIO, [q(s * 1.14, 1.5, 1.82), q(s * 1.14, 2.55, 1.82), q(s * 1.14, 2.55, 2.5), q(s * 1.14, 1.5, 2.5)], hacia=q(s, 0) - q(0, 0))
    c(NARANJA, -1.2, 1.2, -3.3, 0.85, 1.0, 2.15, MONTON); elipsoide('EV', MONTON, M.Translation(q(0, -1.2, 2.1)), (1.05, 1.05, 0.5), 2)
    for b in (2.1, -1.1, -2.4):
        for s in (-1, 1): torno('EV', FUNDICION, M.Translation(q(s * 1.0, b, 0.52)) @ (q(s, 0) - q(0, 0)).to_track_quat('Z', 'Y').to_matrix().to_4x4(), [(0.52, -0.15), (0.52, 0.18), (0.3, 0.2), (0.0, 0.16)], lados=14)
    for k in range(4):                                                                # la pala, curva y cruzada
        p = lambda a, j: q(a, 3.9 + a * 0.3 - 0.28 * math.sin(j / 4 * math.pi) , 0.08 + j * 0.28)
        for s in (0, 1): cara('EV', NARANJA if k < 3 else BLANCO, [p(-1.6, k), p(1.6, k), p(1.6, k + 1), p(-1.6, k + 1)], hacia=(q(0, 1) - q(0, 0)) * (1 if s else -1))
    for k in range(8): cara('EV', TELAS_[0] if k % 2 else BLANCO, [q(-1.2 + k * 0.3, -3.32, 1.05), q(-0.9 + k * 0.3, -3.32, 1.05), q(-0.75 + k * 0.3, -3.32, 1.45), q(-1.05 + k * 0.3, -3.32, 1.45)], hacia=q(0, -1) - q(0, 0))
    barra('EV', FUNDICION, q(-0.5, 3.0, 0.6), q(-0.5, 3.5, 0.5), 0.14); barra('EV', FUNDICION, q(0.5, 3.0, 0.6), q(0.5, 3.8, 0.5), 0.14); cubo('EP', LUCES[0], q(0.0, 2.0, 2.78), (0.5, 0.2, 0.16), giro)
quitanieves(14.6, -14.5, 2.75)
def vallas (pts):
    """Vallas de policía, alguna tumbada."""
    for x, z, an, tumbada in pts:
        q = local(x, z, an); h = (lambda a, v: q(a, v * 0.96, 0.08)) if tumbada else (lambda a, v: q(a, 0, v))
        for v in (0.15, 1.05): barra('EV', GRIS_F, h(-1.1, v), h(1.1, v), 0.05)
        for a in np.linspace(-1.1, 1.1, 9): barra('EV', GRIS_F, h(a, 0.15), h(a, 1.05), 0.035)
        if not tumbada:
            for a in (-0.85, 0.85): barra('EV', GRIS_F, q(a, -0.3, 0.03), q(a, 0.3, 0.03), 0.05)
vallas([(8.3, -9.0, 1.45, False), (8.25, -11.5, 1.62, False), (8.3, -14.1, 1.5, False), (11.6, -18.2, 0.6, True), (-8.3, -5.0, 1.5, False), (-8.4, -50.0, 1.5, False), (-8.3, -52.5, 1.64, False)])
SACO = material('saco', color=(0.33, 0.29, 0.2), rug=1.0)
sacos('EV', -9.3, 4.6, 0.2, mat=SACO); sacos('EV', 9.2, 3.0, -0.15, mat=SACO); cajas('EV', 11.4, 1.2, 0.0, 4); cajas('EV', -12.2, -21.8, 0.0, 3)
autos.auto('EV', 15.0, -32.5, 0.5, quemado=True); autos.auto('EV', 17.6, -58.5, 1.1, tipo='furgoneta', chapa=BLANCO); autos.auto('EV', -12.6, -0.5, 2.9, tipo='berlina')
escombro('EV', [GRANITO, MURO_K], 9.9, -73.0, 1.6, 12); escombro('EV', [GRANITO, MURO_K], -9.8, -75.5, 1.5, 10)

# --- árboles pelados y abetos -------------------------------------------------------------
def pelado (grupo, x, z, alto, fino=True):
    """Un tilo en invierno: el tronco se abre en ramas, y las ramas en ramitas con su nieve."""
    def rama (p, d, l, g, nivel):
        q = p + d * l
        if g > 0.05: barra(grupo, CORTEZA, p, q, g)
        else:
            w = d.cross(V((0.3, 0.7, 0.1))); w = (w.normalized() if w.length > 1e-3 else V((1, 0, 0))) * max(0.05, g * 1.6)
            cara(grupo, RAMAJE, [p - w, p + w, q]); cara(grupo, RAMAJE, [p + w, p - w, q])
        if nivel == 0: return
        for k in range(4 if fino else 3):
            v = V((RNG.uniform(-1, 1), RNG.uniform(-1, 1), RNG.uniform(0.1, 0.9))).normalized()
            rama(p + d * l * RNG.uniform(0.55, 1.0), (d * 0.75 + v * 0.75).normalized(), l * RNG.uniform(0.5, 0.72), g * 0.5, nivel - 1)
    rama(P(x, z, -0.1), V((RNG.uniform(-0.06, 0.06), RNG.uniform(-0.06, 0.06), 1)).normalized(), alto * 0.42, alto * 0.034, 3 if fino else 2)
for x, z in ((-22.5, -95.0), (-28.5, -99.5), (-30.0, -109.0), (-20.0, -93.0), (26.0, -112.0), (30.0, -122.0), (24.0, -104.0), (-29.0, -122.0)): pelado('EV' if z > -100 else 'T', x, z, RNG.uniform(7.0, 10.0))
for k in range(15):                                                                  # los tilos de delante de los GUM
    pelado('T', -55.5, 118.0 - k * 7.4, RNG.uniform(6.5, 8.5), fino=k > 6)
n_a = 0
for x, z in sorted(DATOS['arboles'], key=lambda p: math.hypot(p[0], p[1] + 110.0)):
    if n_a > 330 or (-60 < x < 60 and z > -150) or z > 90: continue
    pelado('T', x, z, RNG.uniform(7.0, 11.0), fino=False); n_a += 1
for z in np.arange(96.0, -40.0, -6.4):                                               # los abetos azules de la muralla
    if z > -18: abeto_rico('T', 54.0 + RNG.uniform(-0.6, 0.6), float(z), 0.0, RNG.uniform(1.0, 1.25), ABETO, nieve=NIEVE_L, lados=8, capas=5)
for x, z in ((15.5, -84.5), (19.0, -91.0), (-9.5, -88.5), (-14.5, -91.5)): abeto_rico('EV', x, z, 0.0, RNG.uniform(0.62, 0.8), ABETO, nieve=NIEVE_L)
comprobar_paso(('EP', 'P', 'EV'), z_lejos=-61.5)
print('PLAZA hecha', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 5. EL KREMLIN, LOS GUM Y LA CIUDAD
# ==================================================================================
def muralla (pts, alto=12.5, g=3.6, grupo='C'):
    """La muralla de ladrillo con sus almenas de cola de golondrina."""
    for a, b in zip(pts, pts[1:]):
        l = math.hypot(b[0] - a[0], b[1] - a[1]); t = ((b[0] - a[0]) / l, (b[1] - a[1]) / l); nr = (-t[1], t[0])
        f = lambda s, d, h: P(a[0] + t[0] * s + nr[0] * d, a[1] + t[1] * s + nr[1] * d, h)
        n = max(1, round(l / 16))
        for k in range(n):
            s0, s1 = l * k / n, l * (k + 1) / n
            for d in (-1, 1): cara(grupo, MURO_K, [f(s0, d * g / 2, -0.1), f(s1, d * g / 2, -0.1), f(s1, d * g / 2, alto), f(s0, d * g / 2, alto)], hacia=f(0, d, 0) - f(0, 0, 0), baldosa=4.0)
            cara(grupo, NIEVE, [f(s0, -g / 2, alto), f(s1, -g / 2, alto), f(s1, g / 2, alto), f(s0, g / 2, alto)], hacia=ARRIBA, baldosa=4.0)
        paso = 2.3 if min(math.hypot(a[0], a[1]), math.hypot(b[0], b[1])) < 190 else 4.6; s = paso / 2
        while s < l:
            w = paso * 0.3; co = [(-w, 0), (w, 0), (w, 2.5), (w * 0.45, 2.35), (0, 1.75), (-w * 0.45, 2.35), (-w, 2.5)]
            for d in (-1, 1):
                for d2 in (-1, 1): cara('T', ROJO_L, [f(s + x, d * g / 2 + d2 * 0.22 - d * 0.22, alto + y) for x, y in co], hacia=f(0, d2, 0) - f(0, 0, 0))
                for (x0, y0), (x1, y1) in zip(co[1:], co[2:] + co[:1]): cara('T', NIEVE_L if y0 > 1 and y1 > 1 else ROJO_L, [f(s + x0, d * g / 2 - d * 0.44, alto + y0), f(s + x1, d * g / 2 - d * 0.44, alto + y1), f(s + x1, d * g / 2, alto + y1), f(s + x0, d * g / 2, alto + y0)], hacia=ARRIBA if y0 > 1 and y1 > 1 else f(s + x0, 0, 0) - f(s, 0, 0))
            s += paso
def remate_k (x, z, y, k=1.0):
    """La estrella de rubí en su asta."""
    barra('T', ORO, P(x, z, y), P(x, z, y + 2.2 * k), 0.24 * k)
    for s in (-1, 1):
        for i in range(5):
            an = 2 * math.pi * i / 5 + math.pi / 2; c = lambda r, a: P(x + r * k * math.cos(a) * 0.72, z + r * k * math.cos(a) * 0.72, y + 3.6 * k + r * k * math.sin(a))
            for l in (-1, 1): cara('CP', ESTRELLA, [c(1.8, an), c(0.72, an + l * 0.628), P(x + s * 0.25 * k, z - s * 0.25 * k, y + 3.6 * k)], hacia=P(s, -s) - P(0, 0))
K_G = math.pi / 2
def torre_k (x, z, m, h0, h1, h2, estrella=True, grupo='C'):
    """Una torre del Kremlin: cuerpo de ladrillo, faja de arquillos, campanil y tienda de teja verde."""
    R2 = math.sqrt(2); n = max(1, round(h0 / 9))
    for k in range(n): faja(grupo, BASIL, x, z, h0 * k / n, m * R2 * (1.06 - 0.06 * k / n), h0 * (k + 1) / n, m * R2 * (1.06 - 0.06 * (k + 1) / n), 'Q', n=4, rep=max(1, round(2 * m / 6)), g=K_G)
    faja(grupo, BASIL, x, z, h0, m * R2 * 1.1, h0 + 2.2, m * R2 * 1.1, 'U', n=4, rep=max(1, round(2 * m / 5)), g=K_G); faja('T', NIEVE_L, x, z, h0 + 2.2, m * R2 * 1.1, h0 + 2.3, m * 0.3, n=4, g=K_G)
    w = m * 0.66; faja(grupo, BASIL, x, z, h0 + 2.2, w * R2, h1, w * R2, 'W', n=4, rep=max(1, round(2 * w / 4.5)), g=K_G)
    for k in range(3):
        t0, t1 = k / 3, (k + 1) / 3; faja('T', VERDE_T, x, z, h1 + (h2 - h1) * t0, w * R2 * 1.12 * (1 - 0.9 * t0), h1 + (h2 - h1) * t1, w * R2 * 1.12 * (1 - 0.9 * t1), n=4, g=K_G)
    if estrella: remate_k(x, z, h2 - 0.3)
SX, SZ = 66.5, -33.0
muralla([(66.0, 128.0), (66.0, -23.0)]); muralla([(68.0, -43.0), (104.0, -106.0), (138.0, -178.0), (214.0, -326.0)]); muralla([(220.0, -326.0), (270.0, -277.0), (419.0, -153.0)], 10.0)
def spasskaya ():
    """Setenta y un metros: el cuerpo con la puerta, las agujas blancas, el reloj, las campanas y la estrella."""
    R2 = math.sqrt(2); faja('C', BASIL, SX, SZ, 0.0, 9.2 * R2, 11.0, 9.0 * R2, 'Q', n=4, rep=3, g=K_G); faja('C', BASIL, SX, SZ, 11.0, 9.0 * R2, 21.0, 8.8 * R2, 'Q', n=4, rep=3, g=K_G)
    faja('C', BASIL, SX, SZ, 21.0, 9.3 * R2, 24.2, 9.3 * R2, 'U', n=4, rep=4, g=K_G); faja('T', NIEVE_L, SX, SZ, 24.2, 9.3 * R2, 24.3, 5.0, n=4, g=K_G)
    for cara_ in range(4):                                                            # el encaje de piedra blanca con sus pináculos
        an = K_G + cara_ * math.pi / 2; c, s = math.cos(an), math.sin(an)
        for k in range(9):
            t = -8.8 + k * 2.2; barra('T', BLANCO, P(SX + c * 9.2 + s * t, SZ + s * 9.2 - c * t, 24.0), P(SX + c * 9.2 + s * t, SZ + s * 9.2 - c * t, 27.2 if k % 2 == 0 else 25.8), 0.55)
    for a, b, d in (((SX - 15.5, SZ + 6.0), (SX - 15.5, SZ - 6.0), (-1, 0)), ((SX - 9.0, SZ + 6.0), (SX - 15.5, SZ + 6.0), (0, 1)), ((SX - 9.0, SZ - 6.0), (SX - 15.5, SZ - 6.0), (0, -1))):
        for h0, h1, cel in ((0.0, 8.4, 'Q'), (8.4, 11.5, 'U')):
            for k in range(2): p, q = [(a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e) for e in (k / 2, k / 2 + 0.5)]; cara('C', BASIL, [P(*p, h0), P(*q, h0), P(*q, h1), P(*p, h1)], uvs=uvs_de(cel), hacia=P(*d) - P(0, 0))
    cara('C', NIEVE, [P(SX - 15.5, SZ - 6.0, 11.5), P(SX - 9.0, SZ - 6.0, 11.5), P(SX - 9.0, SZ + 6.0, 11.5), P(SX - 15.5, SZ + 6.0, 11.5)], hacia=ARRIBA, baldosa=4.0)
    cara('CP', NEGRO, [P(SX - 15.55, SZ + 2.6 * math.cos(a), 5.4 + 2.6 * math.sin(a)) for a in np.linspace(0, math.pi, 9)] + [P(SX - 15.55, SZ - 2.6, 0.0), P(SX - 15.55, SZ + 2.6, 0.0)], hacia=P(-1, 0) - P(0, 0))
    faja('C', BASIL, SX, SZ, 24.2, 6.0 * R2, 32.0, 6.0 * R2, 'Q', n=4, rep=2, g=K_G); faja('C', BASIL, SX, SZ, 32.0, 6.0 * R2, 40.5, 5.8 * R2, 'O', n=4, rep=3, g=K_G)
    for cara_ in range(4):
        an = K_G + cara_ * math.pi / 2; c, s = math.cos(an), math.sin(an); p = lambda a, h: P(SX + c * 6.12 + s * a, SZ + s * 6.12 - c * a, h); d = P(c, s) - P(0, 0)
        cara('C', BASIL, [p(-3.1, 33.2), p(3.1, 33.2), p(3.1, 39.4), p(-3.1, 39.4)], uvs=uvs_de('R'), hacia=d)
        for e in (-1, 1): torno('T', BLANCO, en(SX + c * 5.9 + s * e * 5.9, SZ + s * 5.9 - c * e * 5.9, 32.0), [(0.7, 0.0), (0.6, 8.0), (0.9, 8.6), (0.0, 12.0)], lados=6, tapas=(False, False))
    faja('C', BASIL, SX, SZ, 40.5, 6.5 * R2, 42.0, 6.5 * R2, 'H', n=4, rep=2, g=K_G); faja('T', VERDE_T, SX, SZ, 42.0, 6.6 * R2, 43.4, 5.0, n=4, g=K_G)
    faja('C', BASIL, SX, SZ, 42.6, 5.0, 49.4, 4.8, 'W', g=K_G); faja('C', BASIL, SX, SZ, 49.4, 5.3, 50.4, 5.3, 'H', g=K_G)
    for k in range(4): t0, t1 = k / 4, (k + 1) / 4; faja('C', BASIL, SX, SZ, 50.4 + 14.6 * t0, 5.2 - 4.7 * t0, 50.4 + 14.6 * t1, 5.2 - 4.7 * t1, 'L', h0=t0, h1=t1, g=K_G)
    remate_k(SX, SZ, 65.0)
spasskaya()
torre_k(68.5, 124.5, 6.0, 16.0, 23.0, 32.0, False); torre_k(106.0, -108.0, 6.2, 17.0, 24.0, 36.0, False); torre_k(138.0, -179.0, 7.0, 16.0, 23.0, 35.0, False); torre_k(217.0, -330.0, 6.5, 22.0, 32.0, 44.0, False); torre_k(270.0, -277.0, 5.0, 12.0, 17.0, 26.0, False)
# Los GUM: su fachada de piedra clara, los pabellones y los tejados de zinc con su cristalera.
GX = -62.0
for z0, z1, sale, alto in ((15.0, 27.0, 2.5, 24.0), (27.0, 118.0, 0.0, 20.0), (118.0, 148.0, 3.5, 26.0)):
    for (a, b), d in ((((GX + sale, z1), (GX + sale, z0)), (1, 0)), (((GX + sale, z0), (GX - 88.0, z0)), (0, -1))):
        l = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, round(l / 22)); k_ = max(1, round(l / 5.5)) / 4
        for i in range(n): p, q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (i / n, (i + 1) / n)]; cara('C', GUM, [P(*p, 0), P(*q, 0), P(*q, alto), P(*p, alto)], uvs=[(k_ * i / n, 0), (k_ * (i + 1) / n, 0), (k_ * (i + 1) / n, 1), (k_ * i / n, 1)], hacia=P(*d) - P(0, 0))
    q = local((GX + sale + GX - 88.0) / 2, (z0 + z1) / 2, 0.0); dos_aguas('T', AZOTEA, q, -44.0 - sale / 2, 44.0 + sale / 2, -(z1 - z0) / 2, (z1 - z0) / 2, alto, 7.0)
for z, h in ((17.5, 24.0), (124.0, 26.0), (142.0, 26.0)):
    for k in range(3): faja('T', VERDE_T, GX - 2.0, z, h + 4.0 * k, 5.2 * (1 - 0.3 * k), h + 4.0 * (k + 1), 5.2 * (1 - 0.3 * (k + 1)), n=4, g=K_G)
    barra('T', ORO, P(GX - 2.0, z, h + 11.0), P(GX - 2.0, z, h + 16.0), 0.3)
# La pista de hielo de los GUM, con su valla y su arco.
rx0, rx1, rz0, rz1 = RINK; rincones = [(rx0, rz0), (rx1, rz0), (rx1, rz1), (rx0, rz1)]
for a, b in zip(rincones, rincones[1:] + rincones[:1]):
    l = math.hypot(b[0] - a[0], b[1] - a[1]); n = round(l / 10.0); p = lambda s, h: P(a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, h)
    for s in (1, -1):
        d = P((b[1] - a[1]) * s, (a[0] - b[0]) * s) - P(0, 0)
        e = d.normalized() * 0.06
        for k in range(n):
            s0, s1 = k / n + 0.012, (k + 1) / n - 0.012
            cara('T', BLANCO, [p(s0, 0.05) + e, p(s1, 0.05) + e, p(s1, 0.85) + e, p(s0, 0.85) + e], hacia=d); cara('T', TELAS_[0], [p(s0, 0.86) + e, p(s1, 0.86) + e, p(s1, 1.1) + e, p(s0, 1.1) + e], hacia=d)
    for k in range(n):                                                                # postes con guirnaldas de luces
        barra('T', GRIS_F, p(k / n, 0.0), p(k / n, 5.4), 0.16)
        for j in range(1, 8): t_ = j / 8; elipsoide('CP', LUCES[j % 3], M.Translation(p((k + t_) / n, 5.3 - 4 * 0.8 * t_ * (1 - t_))), (0.13, 0.13, 0.15), 1)
        barra('T', FUNDICION, p(k / n, 5.35), p((k + 0.5) / n, 4.55), 0.04); barra('T', FUNDICION, p((k + 0.5) / n, 4.55), p((k + 1) / n, 5.35), 0.04)
for x, z, g, m in ((26.0, 34.0, 0.7, FUNDICION), (33.0, 8.0, 2.2, BLANCO), (-3.0, 78.0, 1.9, FUNDICION), (20.0, 92.0, 0.2, TELAS_[0])): autos.sencillo('T', x, z, g, chapa=m)   # lo que quedó tirado por la plaza
# El Lugar del Patíbulo: la tribuna redonda de piedra blanca.
LBX, LBZ = -35.0, -30.0
torno('T', BLANCO, en(LBX, LBZ), [(7.4, 0.0), (7.4, 0.5), (6.5, 0.5), (6.5, 1.0), (6.1, 1.0), (6.1, 2.6), (6.3, 2.7), (6.3, 3.0), (5.7, 3.0), (5.7, 1.7)], lados=28, tapas=(False, False)); torno('T', NIEVE_L, en(LBX, LBZ), [(5.7, 1.7), (0.0, 1.75)], lados=28, tapas=(False, False))
# Dentro del Kremlin: las catedrales, Iván el Grande, el Senado y el Gran Palacio, en su sitio.
def catedral_k (x, z, m, f, alto, cups):
    caja('T', BLANCO, x - m, x + m, z - f, z + f, 0.0, alto, techo=AZOTEA)
    for dx, dz, r in cups:
        torno('T', BLANCO, en(x + dx * m, z + dz * f, alto), [(r, 0.0), (r, r * 2.4)], lados=10, tapas=(False, False))
        torno('T', ORO, en(x + dx * m, z + dz * f, alto + r * 2.4), [(r * 0.98, 0.0), (r * 1.25, r * 0.6), (r * 1.2, r * 1.1), (r * 0.8, r * 1.7), (r * 0.3, r * 2.2), (0.0, r * 2.9)], lados=12, tapas=(False, False))
catedral_k(352.0, 8.0, 12.0, 17.0, 24.0, [(0, 0, 3.6), (-0.5, -0.5, 2.4), (0.5, -0.5, 2.4), (-0.5, 0.5, 2.4), (0.5, 0.5, 2.4)]); catedral_k(372.0, -44.0, 12.0, 15.0, 20.0, [(0, 0, 3.4), (-0.5, -0.5, 2.2), (0.5, -0.5, 2.2), (-0.5, 0.5, 2.2), (0.5, 0.5, 2.2)]); catedral_k(412.0, -20.0, 10.0, 12.0, 17.0, [(0, 0, 2.8), (-0.5, -0.5, 2.0), (0.5, 0.5, 2.0), (-0.5, 0.5, 2.0), (0.5, -0.5, 2.0)])
torno('T', BLANCO, en(340.0, -25.0), [(8.0, 0.0), (7.4, 26.0), (7.8, 27.0), (6.4, 28.0), (6.0, 48.0), (6.4, 49.0), (4.8, 50.0), (4.6, 64.0)], lados=8, tapas=(False, False)); torno('T', ORO, en(340.0, -25.0, 64.0), [(4.4, 0.0), (5.6, 2.4), (5.4, 4.6), (3.6, 7.4), (1.4, 9.6), (0.3, 12.0), (0.2, 17.0)], lados=14, tapas=(False, False))
SALTA = ('basilio', 'gum', 'spasskaya', 'senado', 'lobnoye', 'mausoleo'); n_ed = 0
VERDES = [VERDE_T, AZOTEA, AZOTEA, AZOTEA]
for e in DATOS['edificios']:
    p, n_p, al, ar = [tuple(v) for v in e['p']], e.get('n') or 0, e.get('h') or 0, e['a']
    x0, x1, z0, z1 = caja_de(p); cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    if e.get('q') in SALTA or ar < 45 or cz > 120.0 or 'ower' in str(e.get('m') or '') or len(p) < 3 or (52.0 < cx < 82.0 and -60.0 < cz < 128.0) or (-64.0 < cx < 52.0 and cz > -170.0) or (x1 > -70.0 and cz > -12.0 and cx < 0) or math.hypot(cx - 372, cz + 20) < 62 or math.hypot(cx - 340, cz + 25) < 30: continue
    h = al if al > 4 else (n_p or random.choice((2, 3, 3, 4, 5))) * 3.5 + 1.0
    cerca = math.hypot(cx, cz + 60.0) < 330.0; g = 'C' if cerca else 'T'; fx = GUM if 'yes' == e.get('m') and ar > 15000 else FACHADAS
    random.shuffle(p) if False else None
    if fx is GUM: muros(g, GUM, p, 0.0, 15.0, vano=5.5, vueltas=4, alto_v=0.78); h = 15.0
    else: muros(g, fx, p, 0.0, h, vano=3.1, planta=3.4)
    cubierta('T', VERDES[n_ed % 4] if ar < 2500 else AZOTEA, p, h, ar, alero=0.4, tapa=AZOTEA); n_ed += 1
for gx in np.arange(-1350.0, 1350.0, 46.0):                                          # y más allá del plano, la ciudad que sigue
    for gz in np.arange(-1450.0, 250.0, 46.0):
        cx, cz = gx + 23 + random.uniform(-7, 7), gz + 23 + random.uniform(-7, 7); d = math.hypot(cx, cz + 60.0)
        if (BX0 < cx < BX1 and BZ0 < cz) or random.random() < 0.12 + 0.3 * (d > 1000) or any(dentro_de(a, cx, cz) for a in RIO_P): continue
        ax, az = random.choice((11.0, 14.0, 17.0)), random.choice((11.0, 14.0, 17.0)); h = random.choice((12, 15, 18, 21, 27))
        caja('T', FACHADAS[n_ed % 4], cx - ax, cx + ax, cz - az, cz + az, 0.0, h, techo=AZOTEA); n_ed += 1
print('EDIFICIOS', n_ed)
def stalin (x, z, k=1.0):
    """Un rascacielos de Stalin: el de la Kotélnicheskaya, al fondo del río."""
    for w, h0, h1 in ((46.0, 0.0, 62.0), (30.0, 62.0, 96.0), (19.0, 96.0, 122.0), (11.0, 122.0, 140.0)): caja('T', FACHADAS[0], x - w * k, x + w * k, z - w * k * 0.6, z + w * k * 0.6, h0 * k, h1 * k, techo=AZOTEA)
    for s in (-1, 1): caja('T', FACHADAS[0], x + s * 58 * k - 16 * k, x + s * 58 * k + 16 * k, z - 16 * k, z + 16 * k, 0.0, 44.0 * k, techo=AZOTEA)
    torno('T', BLANCO, en(x, z, 140.0 * k), [(8.0 * k, 0.0), (5.0 * k, 10.0 * k), (1.2 * k, 30.0 * k), (0.0, 38.0 * k)], lados=8, tapas=(False, False))
stalin(-402.0, -1424.0)
for k in range(9): autos.sencillo('T', 30.0 + k * 7.5 + 2 * (k % 2), -176.0 - k * 9.0, 0.42 + 0.05 * (k % 3))         # coches aparcados en la cuesta
for k in range(5): autos.autobus('T', 8.0 + k * 9.5, -214.0 - k * 3.0, 0.3, chapa=(BLANCO, TELAS_[0], FACHADAS and BLANCO)[k % 3])
for k in range(34):                                                                  # dos hileras de tilos hasta el río
    pelado('T', (-6.0 if k % 2 else 88.0) + 0.24 * k + RNG.uniform(-1, 1), -178.0 - (k // 2) * 11.0, RNG.uniform(7.0, 10.0), fino=False)
for cx, cz, radio, alto in ((-1900.0, -1900.0, 900.0, 30.0), (1200.0, -2300.0, 900.0, 34.0)): monte('T', MONTE_L, cx, cz, radio, alto, y0=0.0, seg=16, anillos=4, pico=0.7)
cupula('CP', CIELO, 3300.0, 0.0, -80.0)
print('CIUDAD hecha', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 6. HORNEAR Y EXPORTAR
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
    exportes=[('lugar-moscu', ['P', 'GP', 'EV', 'EP']), ('lugar-moscu-ciudad', ['C', 'G', 'T', 'CP'])],
    # Sol de invierno, bajo y algo dorado; el cielo, un poco más que de costumbre: la
    # sombra azul sobre la nieve es lo que hace que parezca nieve.
    sol_hacia=SOL, sol_color=(1.0, 0.84, 0.66), sol_fuerza=6.0, sol_ancho=4.0, cielo_fuerza=0.2, cielo_altura=10, cielo_giro=200,
    escala=0.8, satura=0.9, no_alumbran=('CP',), suaves=('monte-lejos', 'nieve-monton', 'bronce', 'oro'), fundir=True)
