# Tarragona: la Platja del Miracle al pie del anfiteatro romano (rehecha el 14/12/2026).
#   blender -b -P herramientas/blender/lugar_tarragona.py              (entero)
#   blender -b -P herramientas/blender/lugar_tarragona.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_tarragona.py -- --reusar  (retocar la luz)
#
# La primera (30/09) era de antes de la luz horneada, hecha con reglas rectas: la
# orilla, el pretil, la vía y la ladera eran tiras de trescientos metros en línea.
# Isidro, 14/12: «no se entiende del todo, parece muy básico; me gustaría que
# añadieras profundidad… las líneas están muy marcadas, es muy recto, sin vida; la
# vegetación y el entorno parece totalmente recto».
#
# Cómo es de verdad (fotos de Commons, desde el Balcó del Mediterrani), y cómo queda:
#   · la playa es una BAHÍA: la arena hace una curva larga entre la Punta del
#     Miracle (rocas y pinos, a la espalda) y el puerto (al fondo). Todo lo que corre
#     a lo largo —orilla, paseo, vía, muro y ladera— sigue la misma línea curva
#     (`C`), así que nada es recto: se coloca por (s, o), metros a lo largo de la
#     línea y metros hacia dentro desde el murete de la playa;
#   · del mar a la ciudad: la arena, el murete, el PASEO de baldosa roja con sus
#     palmeras, la VÍA doble con su catenaria, el muro, el ANFITEATRO (130 × 102 m,
#     a su tamaño) excavado en la ladera, los pinos, y arriba el Balcó, el hotel en
#     media luna y la ciudad con la catedral;
#   · es por la MAÑANA: mirando al puerto (suroeste), el sol sale por la izquierda,
#     sobre el mar, y algo a la espalda.
#
# La arena es una malla con relieve (hoyos, la duna que el viento arrima al murete y
# el escalón de la orilla) y encima una textura de los 80 m que se juegan. Las olas
# rompen: la tira `rompiente` la mueve el juego (`hacerRompiente` en world.js).
#
# En el paso de los bichos (±7,4) el suelo solo puede BAJAR de cero, nunca subir: las
# marcas del juego van a ras.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
H.HOJA_POR_CARA = True
H.BALDOSA_HOJA = 3.4

SOL = (-0.62, 0.5, 0.6)
iniciar('tarragona', 4101, eje=(60.0, -70.0), encendidas=0.0, reflejo=(0.12, 0.18, 0.24))

MAR_Y = -0.3
PASEO_Y = 0.5
NIVEL = 4.0                              # la arena del anfiteatro, sobre la de la playa
BASE = (-12.6, -44.0)

# ==================================================================================
# 0. LA LÍNEA DE LA COSTA
# ==================================================================================
# El pie del murete de la playa, de la Punta del Miracle (atrás) al puerto (fondo).
GUIA = [(-118, 300), (-74, 262), (-38, 215), (-12, 160), (3, 110), (9.2, 60), (9.9, 27), (9.4, 8), (9.2, -10), (9.8, -30), (9.4, -50),
        (9.9, -70), (9.2, -98), (5.5, -130), (-3.5, -168), (-19, -208), (-44, -252), (-80, -296), (-126, -336)]
def _linea ():
    g = [np.array(p, float) for p in GUIA]
    g = [2 * g[0] - g[1]] + g + [2 * g[-1] - g[-2]]
    pts = []
    for i in range(1, len(g) - 2):
        a, b, c, d = g[i - 1:i + 3]
        for t in np.linspace(0, 1, 40, endpoint=False):
            pts.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    pts.append(g[-2])
    pts = np.array(pts)
    acc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    cero = np.interp(0, -pts[:, 1], acc)                          # s = 0 en z = 0
    return pts, acc - cero
LIN, LS = _linea()
S0, S1 = float(LS[0]), float(LS[-1])
def C (s, o=0.0):
    """El punto (x, z) a `s` metros por la línea y `o` hacia dentro (negativo: hacia el mar).
    Cuanto más lejos de la línea, más suave la dirección: con la de cada metro, a
    trescientos de la costa las filas se cruzaban."""
    x, z = np.interp(s, LS, LIN[:, 0]), np.interp(s, LS, LIN[:, 1])
    e = 1.5 + min(110.0, max(0.0, abs(o) - 8.0) * 0.8)
    a, b = max(S0, s - e), min(S1, s + e)
    tx, tz = np.interp(b, LS, LIN[:, 0]) - np.interp(a, LS, LIN[:, 0]), np.interp(b, LS, LIN[:, 1]) - np.interp(a, LS, LIN[:, 1])
    n = math.hypot(tx, tz) or 1.0
    return float(x - tz / n * o), float(z + tx / n * o)
def rumbo (s):
    (ax, az), (bx, bz) = C(s - 1), C(s + 1)
    return math.atan2(-(bz - az), bx - ax) - math.pi / 2          # 0 mirando al fondo
def so (x, z):
    """Al revés: a qué `s` y `o` está un punto."""
    ab = np.diff(LIN, axis=0)
    ap = np.array((x, z)) - LIN[:-1]
    t = np.clip((ap * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-9), 0, 1)
    d = ap - ab * t[:, None]
    k = int(np.argmin((d * d).sum(1)))
    dist = math.hypot(*d[k])
    lado = -1 if (ab[k][0] * ap[k][1] - ab[k][1] * ap[k][0]) < 0 else 1
    return float(LS[k] + (LS[k + 1] - LS[k]) * t[k]), dist * lado
assert so(20, -40)[1] > 0 and so(-20, -40)[1] < 0, 'el lado de la costa está al revés'

# Ruido de valores, para que nada salga a regla. Azar propio (no gasta `random`).
_tabla = np.random.default_rng(77).random((256, 256))
def vn (x, z):
    ix, iz = math.floor(x), math.floor(z)
    fx, fz = x - ix, z - iz
    fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    q = lambda a, b: float(_tabla[a & 255, b & 255])
    return (q(ix, iz) * (1 - fx) + q(ix + 1, iz) * fx) * (1 - fz) + (q(ix, iz + 1) * (1 - fx) + q(ix + 1, iz + 1) * fx) * fz
def fbm (x, z, k=3):
    v, a, t = 0.0, 0.5, 0.0
    for i in range(k):
        v += a * vn(x + 17.3 * i, z - 9.1 * i); t += a
        x, z, a = x * 2.03, z * 2.03, a * 0.5
    return v / t

def ancho_playa (s):
    """De la orilla al murete. Con sus picos y senos: la marea no corta con regla."""
    w = 17.2 + 0.4 * math.sin(s / 5.3) + 0.28 * math.sin(s / 2.7 + 1.0) + 0.25 * math.sin(s / 13.0 + 2.0)
    return w + 9.0 * sm(70, 190, s) + 14.0 * sm(20, 170, -s) + 1.2 * math.sin(s / 21.0) * (sm(70, 110, s) + sm(20, 60, -s))

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -11.0, 10.6, -68.0, 12.0
PW, PH_ = 1024, 3072
KX, KZ = PW / (PX1 - PX0), PH_ / (PZ1 - PZ0)
def a_px (x, z):
    return int(round((x - PX0) * KX)), int(round((z - PZ0) * KZ))
# La orilla por cada z, para pintar.
_ori = sorted((C(s, -ancho_playa(s))[::-1] for s in np.arange(-20.0, 80.0, 0.5)))

def tex_pista ():
    """La arena de la Costa Daurada: dos arenas mezcladas a manchas, la mojada
    hacia la orilla, la raya de posidonia que deja la marea, rizos del viento,
    pisadas, rodadas del tractor de la playa y lo que la gente dejó."""
    tejar = lambda t: np.tile(t, (PH_ // t.shape[0] + 1, PW // t.shape[1] + 1, 1))[:PH_, :PW].copy()
    azar = lambda: H.E.rng.random((PH_, PW)).astype(np.float32)
    fina = tejar(foto('sand_01', 512, 0xe8cd98, 0.42))
    gruesa = tejar(foto('coast_sand_01', 512, 0xdcbd85, 0.6))
    m = np.clip((nube(PH_, PW, 26, 7) - 0.42) * 3.2, 0, 1)[..., None]
    a = fina * (1 - m) + gruesa * m
    a *= (0.9 + 0.2 * nube(PH_, PW, 11, 3))[..., None]
    a *= (0.95 + 0.1 * nube(PH_, PW, 90, 24))[..., None]
    a *= (0.97 + 0.06 * azar())[..., None]                                             # el grano, a la resolución de la textura
    yy, xx = np.mgrid[0:PH_, 0:PW].astype(np.float32)
    mx, mz = PX0 + xx / KX, PZ0 + yy / KZ
    zs = PZ0 + (np.arange(PH_) + 0.5) / KZ
    orilla = np.interp(zs, [p[0] for p in _ori], [p[1] for p in _ori]).astype(np.float32)[:, None]
    b = mx - orilla                                                                  # metros desde la orilla
    tuerce = (nube(PH_, PW, 40, 4) - 0.5) * 1.3
    # Rizos del viento, donde está seca y solo a trozos.
    fase = (mz * 0.93 + mx * 0.36 + 0.55 * nube(PH_, PW, 60, 16)) / 0.21
    donde = np.clip((nube(PH_, PW, 17, 5) - 0.5) * 4, 0, 1) * np.clip((b - 5.5) / 2, 0, 1)
    a *= (1 + 0.055 * np.sin(fase * 2 * np.pi) * donde)[..., None]
    # Mojada: un escalón blando, que hace lenguas.
    moja = np.clip((3.0 + tuerce - b) / 1.1, 0, 1)
    humeda = np.clip((5.2 + tuerce * 1.4 - b) / 2.4, 0, 1)
    a *= (1 - 0.13 * humeda - 0.27 * moja)[..., None]
    a = a * (1 - 0.16 * moja[..., None]) + np.array((0.5, 0.47, 0.4), np.float32) * 0.16 * moja[..., None]
    def raya (dist, ancho, fuerza, color, corte, celdas):
        t = np.exp(-((b - dist - tuerce * 0.9) / ancho) ** 2) * (nube(PH_, PW, *celdas) > corte) * fuerza
        t = t * (0.55 + 0.45 * azar())
        a[:] = a * (1 - t[..., None]) + np.array(color, np.float32) * t[..., None]
    raya(3.5, 0.13, 0.7, (0.3, 0.23, 0.13), 0.5, (420, 110))                            # la posidonia seca, en montoncitos
    raya(4.2, 0.28, 0.5, (0.36, 0.28, 0.17), 0.66, (500, 130))
    raya(2.8, 0.2, 0.4, (0.94, 0.9, 0.82), 0.72, (600, 160))                             # conchas
    def sello (x, z, w, h, ang, k, borde=0.07):
        """Una huella: hondo oscuro y, al otro lado del sol, el labio claro."""
        c, f = a_px(x, z)
        r = int(max(w, h) * KX * 1.3) + 2
        y0, y1, x0, x1 = max(0, f - r), min(PH_, f + r), max(0, c - r), min(PW, c + r)
        if y1 - y0 < 3 or x1 - x0 < 3:
            return
        my, mx_ = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        u, v = (mx_ - c) / KX, (my - f) / KZ
        uu, vv = u * math.cos(ang) + v * math.sin(ang), -u * math.sin(ang) + v * math.cos(ang)
        hondo = np.clip(1.3 - (uu / w) ** 2 - (vv / h) ** 2, 0, 1)
        labio = np.clip(1.5 - ((uu - 0.03) / w) ** 2 - ((vv + 0.03) / h) ** 2, 0, 1) * (1 - hondo)
        a[y0:y1, x0:x1] *= (1 - k * hondo + borde * labio)[..., None]
    for _ in range(95):                                                               # pisadas: gente que paseaba, en curva
        x, z = random.uniform(-5.5, 9.0), random.uniform(PZ0, PZ1)
        ang, gira = random.choice((0, math.pi, random.uniform(0, 6.28))) + random.uniform(-0.4, 0.4), random.uniform(-0.06, 0.06)
        hondo = random.uniform(0.1, 0.24)
        for k in range(random.randint(8, 34)):
            lado = 0.12 if k % 2 else -0.12
            sello(x + lado * math.cos(ang), z + lado * math.sin(ang), 0.055, 0.14, ang, hondo)
            x += 0.62 * math.sin(ang); z -= 0.62 * math.cos(ang); ang += gira
    trozos = np.clip((nube(PH_, PW, 13, 2) - 0.3) * 4, 0, 1)
    for dx in (0.0, 1.55):                                                              # el tractor que peinaba la playa
        d = np.abs(mx - (4.2 + 1.7 * np.sin(mz / 17.0 + 0.6) + 0.5 * np.sin(mz / 6.0) + dx))
        taco = 0.5 + 0.5 * np.sign(np.sin((mz + d * 0.9) * 2 * np.pi / 0.3))
        a *= (1 - np.clip((0.17 - d) / 0.04, 0, 1) * trozos * (0.07 + 0.12 * taco))[..., None]
        a *= (1 + 0.07 * np.clip(1 - np.abs(d - 0.22) / 0.05, 0, 1) * trozos)[..., None]
    # Las pasarelas de tablas que bajan del paseo: torcidas y a medio comer por la arena.
    for zc, x_fin, giro in ((-34.0, -1.6, 0.06), (-8.0, 3.0, -0.05)):
        u = (mx - 9.2) * math.cos(giro) + (mz - zc) * math.sin(giro)
        v = -(mx - 9.2) * math.sin(giro) + (mz - zc) * math.cos(giro)
        tabla = np.floor(u / 0.19)
        tono = np.sin(tabla * 12.9898) * 43758.5; tono = tono - np.floor(tono)
        largo_ok = (u < 0) & (u > x_fin - 9.2)
        dentro = (np.abs(v) < 0.78 + 0.1 * np.sin(tabla * 7.1)) & largo_ok
        junta = (u / 0.19 - tabla) < 0.16
        color = np.array((0.6, 0.5, 0.38), np.float32) * ((0.72 + 0.4 * tono) * (0.9 + 0.2 * nube(PH_, PW, 60, 200)) * np.where(junta, 0.35, 1.0))[..., None]
        punta = np.clip((x_fin + 3.0 - mx) * 0.2, 0, 0.6)                                # hacia la punta, más tapada
        arena = np.clip((nube(PH_, PW, 90, 12) * 0.75 + nube(PH_, PW, 260, 70) * 0.25 + np.clip((np.abs(v) - 0.45) * 0.6, 0, 0.3) + punta - 0.66) * 5, 0, 1)
        a *= (1 - 0.3 * np.clip(1 - np.abs(v - 0.9) / 0.14, 0, 1) * largo_ok * (1 - arena))[..., None]
        t = (dentro * (1 - arena))[..., None]
        a[:] = a * (1 - t) + color * t
    # Lo que se quedó: tres toallas a medio enterrar.
    for x, z, ang, c1, c2 in ((6.3, -20.5, 0.35, (0.78, 0.2, 0.16), (0.92, 0.88, 0.8)), (5.6, -47.0, -0.5, (0.12, 0.42, 0.58), (0.9, 0.86, 0.78)), (-3.6, -13.0, 0.9, (0.9, 0.62, 0.16), (0.2, 0.45, 0.5))):
        u, v = (mx - x) * math.cos(ang) + (mz - z) * math.sin(ang), -(mx - x) * math.sin(ang) + (mz - z) * math.cos(ang)
        arruga = 0.06 * np.sin(v * 5) + 0.05 * np.sin(u * 8)
        dentro = (np.abs(u + arruga) < 0.45) & (np.abs(v + arruga) < 0.9)
        arena = np.clip((nube(PH_, PW, 90, 26) - 0.5) * 8, 0, 1)
        col = np.where((np.floor((v + 2) / 0.22) % 2 == 0)[..., None], np.array(c1, np.float32), np.array(c2, np.float32)) * (0.85 + 0.15 * np.sin(u * 8 + v * 3))[..., None]
        t = (dentro * (1 - arena))[..., None]
        a[:] = a * (1 - t) + col * t
    def mancha (x, z, r_, k, forma=1.0):
        c, f_ = a_px(x, z)
        rc, rf = int(r_ * KX * forma * 1.4) + 2, int(r_ * KZ * 1.4) + 2
        y0, y1, x0, x1 = max(0, f_ - rf), min(PH_, f_ + rf), max(0, c - rc), min(PW, c + rc)
        if y1 <= y0 or x1 <= x0:
            return
        my, mx_ = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        an = np.arctan2((my - f_) / KZ, (mx_ - c) / KX)
        d = np.hypot((mx_ - c) / (r_ * KX * forma), (my - f_) / (r_ * KZ)) * (1 + 0.16 * np.sin(an * 5 + x) + 0.1 * np.sin(an * 11 + z))
        a[y0:y1, x0:x1] *= (1 - (1 - k) * np.clip(1 - d, 0, 1) ** 1.2)[..., None]
    for x, z, r_ in ((2.2, -15.5, 1.3), (-3.4, -38.0, 1.6), (3.4, -57.0, 1.5)):            # donde cayó algo
        mancha(x, z, r_ * 1.7, 0.78); mancha(x, z, r_, 0.36)
    mancha(-1.5, -26.0, 0.7, 0.3)                                                       # la hoguera de San Juan, con sus piedras
    for k in range(11):
        an = k / 11 * 6.28
        sello(-1.5 + 0.66 * math.cos(an), -26.0 + 0.66 * math.sin(an), 0.13, 0.1, an, -0.12, -0.3)
    for k in range(10):                                                                 # el rastro de los que ya pasaron
        x, z = random.uniform(-6, 6), PZ0
        for i in range(int(random.uniform(5.0, 17.0) * KZ)):
            x += random.uniform(-0.022, 0.022); z += 1 / KZ
            c, f = a_px(x, z)
            g = 1 + int(3 * vn(z * 2, x))
            if 5 < c < PW - 6 and 0 <= f < PH_:
                a[f, c - g:c + g + 1] = a[f, c - g:c + g + 1] * 0.62 + np.array((0.05, 0.16, 0.08), np.float32) * 0.38
    for _ in range(1500):                                                               # piedrecillas y conchas sueltas
        c, f = random.randrange(2, PW - 3), random.randrange(2, PH_ - 3)
        a[f + 1, c:c + 2] *= 0.8
        a[f, c:c + random.choice((1, 1, 2))] = random.choice(((0.93, 0.88, 0.8), (0.72, 0.6, 0.48), (0.52, 0.47, 0.42), (0.86, 0.66, 0.56)))
    # Hacia las dos puntas se va quedando en la arena del resto de la playa: cortada a
    # cuchillo se veía una raya de lado a lado.
    lisa = fina * 0.75 + gruesa * 0.25
    lisa *= (1 - 0.13 * humeda - 0.27 * moja)[..., None]
    t = np.clip(np.maximum((PZ0 + 9 - mz) / 8, (mz - (PZ1 - 7)) / 6) + (nube(PH_, PW, 60, 16) - 0.5) * 0.7, 0, 1)[..., None]
    a = a * (1 - t) + lisa * t
    return guardar('pista', np.clip(a * 1.05, 0, 1), 88)

LARGO_P = 110.0
def tex_arena ():
    """El resto de la playa: u, de la orilla (0) al murete (1); v, 110 m a lo largo (repite)."""
    W, Hh = 512, 2048
    tejar = lambda t: np.tile(t, (Hh // t.shape[0], W // t.shape[1], 1))[:Hh, :W].copy()
    cicl = lambda cy, cx: (lambda n: n * np.clip(np.minimum(np.arange(Hh), np.arange(Hh)[::-1]) / 120, 0, 1)[:, None] + 0.5 * (1 - np.clip(np.minimum(np.arange(Hh), np.arange(Hh)[::-1]) / 120, 0, 1)[:, None]))(nube(Hh, W, cy, cx))
    fina, gruesa = tejar(foto('sand_01', 128, 0xe8cd98, 0.4)), tejar(foto('coast_sand_01', 128, 0xdcbd85, 0.5))
    m = np.clip((cicl(24, 6) - 0.42) * 3.2, 0, 1)[..., None]
    a = fina * (1 - m) + gruesa * m
    a *= (0.88 + 0.24 * cicl(13, 3))[..., None]
    a *= (0.93 + 0.14 * cicl(80, 18))[..., None]
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    b, s = xx / W * 20.0, yy / Hh * LARGO_P                                        # metros, para una playa de veinte
    tuerce = (cicl(30, 3) - 0.5) * 1.6
    moja, humeda = np.clip((3.0 + tuerce - b) / 1.1, 0, 1), np.clip((5.2 + tuerce * 1.4 - b) / 2.4, 0, 1)
    a *= (1 - 0.13 * humeda - 0.27 * moja)[..., None]
    t = (np.exp(-((b - 3.9 - tuerce) / 0.3) ** 2) * (nube(Hh, W, 300, 70) > 0.56) * 0.55)[..., None]
    a = a * (1 - t) + np.array((0.36, 0.28, 0.17), np.float32) * t
    for k, (c, w) in enumerate(((9.0, 0.5), (12.5, 0.8), (16.5, 0.6))):                # los senderos pisados y el tractor
        d = np.abs(b - c - 1.5 * np.sin(s * 2 * np.pi / LARGO_P * (k + 2) + k))
        a *= (1 - 0.1 * np.clip(1 - d / w, 0, 1) * (0.5 + nube(Hh, W, 240, 60)))[..., None]
    huella = np.clip((nube(Hh, W, 420, 90) - 0.62) * 5, 0, 1) * np.clip((b - 4.5) / 2, 0, 1) * np.clip((cicl(18, 5) - 0.35) * 3, 0, 1)
    a *= (1 - 0.2 * huella)[..., None]
    return guardar('arena', np.clip(a * 1.05, 0, 1), 86)

def tex_mar ():
    """El Mediterráneo: de la orilla (u = 0, transparente y verdoso sobre la arena) al azul
    hondo (u = 1, 300 m), con las praderas de posidonia, que desde arriba son manchas oscuras."""
    n = 512
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    u = xx / n
    paradas = [(0.0, (0.66, 0.74, 0.6)), (0.016, (0.46, 0.72, 0.66)), (0.05, (0.2, 0.6, 0.63)), (0.14, (0.08, 0.46, 0.58)), (0.4, (0.035, 0.31, 0.5)), (1.0, (0.02, 0.2, 0.4))]
    a = np.zeros((n, n, 3), np.float32)
    v = np.clip(u + (H._manchas_fft(H.E.rng, n, 1.5) - 0.5) * 0.14 * np.clip(u * 9, 0, 1), 0, 1)
    for (u0, c0), (u1, c1) in zip(paradas, paradas[1:]):
        m = (v >= u0) & (v <= u1)
        t = ((v - u0) / (u1 - u0))[..., None]
        a = np.where(m[..., None], np.array(c0, np.float32) * (1 - t) + np.array(c1, np.float32) * t, a)
    prado = np.clip((H._manchas_fft(H.E.rng, n, 1.25) - 0.6) * 5, 0, 1) * np.clip((u - 0.07) * 14, 0, 1) * np.clip((0.75 - u) * 4, 0, 1)
    a *= (1 - 0.34 * prado)[..., None]
    return guardar('mar', np.clip(a, 0, 1), 88)

def tex_paseo ():
    """El paseo: baldosa hidráulica roja con franjas crema en ondas largas y el bordillo. 3 × 6 m."""
    W, Hh = 256, 512
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    mx, mz = xx / W * 3.0, yy / Hh * 6.0
    col = np.floor(mx / 0.2) + 31 * np.floor(mz / 0.2)
    t = np.sin(col * 12.9898) * 43758.5; t = t - np.floor(t)
    onda = np.abs(((mx + 0.35 * np.sin(mz * 2 * np.pi / 6.0)) % 1.5) - 0.75) < 0.14
    a = np.where(onda[..., None], np.array((0.82, 0.76, 0.64), np.float32), np.array((0.66, 0.36, 0.26), np.float32))
    a = a * (0.86 + 0.2 * t)[..., None]
    a[((mx % 0.2) < 0.018) | ((mz % 0.2) < 0.018)] *= 0.72
    a[:, :12] = (0.74, 0.71, 0.65); a[:, -12:] = (0.74, 0.71, 0.65)
    a *= (0.86 + 0.2 * H._manchas_fft(H.E.rng, 512, 1.3)[:, ::2])[..., None]
    arena = np.clip((H._manchas_fft(H.E.rng, 512, 1.2)[:, 1::2] + 0.5 * np.clip(0.35 - xx / W, 0, 1) - 0.62) * 6, 0, 1)[..., None]   # la arena que entra de la playa
    a = a * (1 - 0.8 * arena) + np.array((0.88, 0.78, 0.6), np.float32) * 0.8 * arena
    return guardar('paseo', np.clip(a, 0, 1), 88)

def tex_via ():
    """Las dos vías vistas desde arriba: balasto, traviesas, óxido y hierbajos. 5,3 m de ancho × 2,4."""
    W, Hh = 512, 256
    a = np.tile(foto('gravel_stones', 256, 0xa39a8c, 1.0), (1, 2, 1))[:Hh, :W].copy()
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    mx, mz = xx / W * 5.3, yy / Hh * 2.4
    for c in (1.35, 3.8):
        tr = (np.abs(mx - c) < 1.2) & ((mz % 0.6) < 0.24)
        a[tr] = np.array((0.62, 0.6, 0.56), np.float32) * (0.85 + 0.2 * H.E.rng.random(int(tr.sum())).astype(np.float32))[:, None]
        for r in (-0.75, 0.75):
            d = np.abs(mx - c - r)
            a *= (1 - 0.35 * np.clip(1 - d / 0.22, 0, 1))[..., None]
            a[d < 0.22] = a[d < 0.22] * 0.8 + np.array((0.4, 0.22, 0.12), np.float32) * 0.2
    verde = (np.clip((H._manchas_fft(H.E.rng, 512, 1.0)[:256] - 0.66) * 6, 0, 1) * (np.abs(mx - 2.6) < 0.5))[..., None]
    a = a * (1 - 0.6 * verde) + np.array((0.36, 0.42, 0.2), np.float32) * 0.6 * verde
    return guardar('via', np.clip(a, 0, 1), 86)

LX0, LX1, LZ0, LZ1 = 0.0, 130.0, -210.0, 90.0
def tex_ladera ():
    """La ladera del parque del anfiteatro, en planta: hierba, tierra y la roca caliza que asoma."""
    W, Hh = 768, 1536
    tejar = lambda t: np.tile(t, (Hh // t.shape[0] + 1, W // t.shape[1] + 1, 1))[:Hh, :W].copy()
    hierba, seca = tejar(foto('leafy_grass', 128, 0x7c8f4c, 0.8)), tejar(foto('sparse_grass', 128, 0xa8a065, 0.8))
    tierra, piedra = tejar(foto('dry_ground_rocks', 128, 0xc0a67c, 0.8)), tejar(foto('rock_face_03', 256, 0xd0bd98, 0.9))
    n = lambda cy, cx: nube(Hh, W, cy, cx) * 0.6 + nube(Hh, W, cy * 3, cx * 3) * 0.4
    m1, m2, m3 = [np.clip((x - c) * 7, 0, 1)[..., None] for x, c in ((n(22, 9), 0.46), (n(30, 13), 0.58), (n(26, 12), 0.66))]
    a = hierba * (1 - m1) + seca * m1
    a = a * (1 - m2) + tierra * m2
    a = a * (1 - m3) + piedra * m3
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    x, z = LX0 + xx / W * (LX1 - LX0), LZ0 + yy / Hh * (LZ1 - LZ0)
    for base, amp, lon in ((30.0, 9.0, 40.0), (74.0, 7.0, 55.0)):                          # los senderos, en curva
        d = np.abs(x - base - amp * np.sin(z / lon) - 3 * np.sin(z / 13.0))
        t = np.clip((1.5 - d) / 0.6, 0, 1)[..., None]
        a = a * (1 - t) + tierra * 1.12 * t
    a *= (0.86 + 0.26 * nube(Hh, W, 12, 5))[..., None]
    return guardar('ladera', np.clip(a, 0, 1), 86)

H.LETRAS.update({
    'X': ['10001', '01010', '00100', '01010', '10001'], 'R': ['11110', '10001', '11110', '10010', '10001'],
    'G': ['01111', '10000', '10011', '10001', '01110'], 'U': ['10001', '10001', '10001', '10001', '01110'],
    'T': ['11111', '00100', '00100', '00100', '00100'], 'O': ['01110', '10001', '10001', '10001', '01110']})
def tex_letrero ():
    a = lienzo(64, 512, (0.1, 0.36, 0.5)) + ruido(64, 512, 0.06)[..., None]
    a[:4] = a[-4:] = (0.94, 0.9, 0.8)
    escribir(a, 'XIRINGUITO', 46, 14, 7, (0.96, 0.92, 0.82))
    return guardar('letrero', np.clip(a, 0, 1), 90)
def tex_toldo ():
    a = lienzo(64, 256, (0.93, 0.9, 0.84))
    for k in range(0, 256, 32):
        a[:, k:k + 16] = (0.12, 0.42, 0.56)
    a = a + ruido(64, 256, 0.08)[..., None]
    return guardar('toldo', np.clip(a, 0, 1), 88)
def tex_tren ():
    """El costado de un cercanías: blanco con la franja naranja, ventanas y puertas. 24 m."""
    a = lienzo(128, 1024, (0.9, 0.89, 0.86))
    a[84:128] = (0.84, 0.3, 0.1); a[78:84] = (0.5, 0.5, 0.52)
    for k in range(60, 960, 62):
        a[26:66, k:k + 50] = (0.1, 0.13, 0.16); a[26:40, k:k + 50] = (0.22, 0.3, 0.36)
    for k in (214, 524, 834):
        a[18:118, k:k + 56] = (0.78, 0.26, 0.1); a[26:72, k + 6:k + 25] = (0.1, 0.13, 0.16); a[26:72, k + 31:k + 50] = (0.1, 0.13, 0.16)
        a[18:118, k + 27:k + 29] *= 0.5
    a = a + ruido(128, 1024, 0.05)[..., None]
    return guardar('tren', np.clip(a, 0, 1), 88)
def tex_sillar_roto ():
    """El sillar dorado de Tarraco, comido por la sal y con sus líquenes."""
    a = foto('sandstone_blocks_08', 512, 0xd9bf8c, 0.85) * (0.82 + 0.3 * H._manchas_fft(H.E.rng, 512, 1.4))[..., None]
    l = np.clip((H._manchas_fft(H.E.rng, 512, 1.1) - 0.68) * 5, 0, 1)[..., None]
    a = a * (1 - 0.35 * l) + np.array((0.42, 0.4, 0.3), np.float32) * 0.35 * l
    return guardar('sillar', np.clip(a, 0, 1), 86)

PISTA = material('pista', tex_pista(), rug=1.0)
ARENA = material('arena', tex_arena(), rug=1.0)
MAR = material('agua-mar', tex_mar(), rug=0.1)
ROMPIENTE = material('rompiente', color=(0.95, 0.98, 0.98), rug=0.5, alfa=0.98)
LADERA = material('ladera', tex_ladera(), rug=1.0)
CAMPO = material('campo', de_polyhaven('sparse_grass', 256, 0x9a9a62, 0.7), rug=1.0)
PASEO = material('paseo', tex_paseo(), rug=0.9)
VIA = material('via', tex_via(), rug=1.0)
ARENA_ANFI = material('arena-anfi', de_polyhaven('sand_01', 256, 0xd8bf90, 0.5), rug=1.0)
ASFALTO = material('asfalto', de_polyhaven('asphalt_02', 256, 0x77746f, 0.6), rug=1.0)
SILLAR = material('sillar', tex_sillar_roto(), rug=0.95)
GASTADO = material('gastado', de_polyhaven('seaworn_sandstone_brick', 512, 0xcdb488, 0.8), rug=0.95)
ROMANO = material('romano', de_polyhaven('castle_wall_varriation', 512, 0xb9a583, 0.9), rug=1.0)
ROCA = material('roca', de_polyhaven('rock_face_03', 512, 0xc8b088, 0.95), rug=1.0)
ESCOLLERA = material('escollera', de_polyhaven('rock_face_03', 256, 0xa09a8e, 0.95), rug=1.0)
TABLA = material('tabla', de_polyhaven('plywood', 256, 0x9c8562, 0.8), rug=0.95)
TEJA = material('teja', de_polyhaven('ceramic_roof_01', 256, 0xb5704a, 0.9), rug=0.95)
AZOTEA = material('azotea', tex_azotea((0.62, 0.56, 0.48)))
LETRERO = material('letrero', tex_letrero(), rug=0.8)
TOLDO = mecer(material('toldo', tex_toldo(), rug=0.9), 0.22)
TREN = material('tren', tex_tren(), rug=0.6)
FACHADAS = [material(f'f-{i}', tex_postigos(f'casa-{i}', c, p)) for i, (c, p) in enumerate([
    ((0.86, 0.74, 0.54), (0.3, 0.4, 0.3)), ((0.9, 0.82, 0.68), (0.4, 0.26, 0.16)), ((0.82, 0.62, 0.44), (0.36, 0.42, 0.44)), ((0.92, 0.88, 0.8), (0.5, 0.34, 0.22)), ((0.78, 0.5, 0.38), (0.22, 0.34, 0.26)), ((0.9, 0.78, 0.5), (0.28, 0.3, 0.36))])]
MODERNA = material('f-moderna', tex_crema('moderna', (0.84, 0.68, 0.46), balcon=0.95))
HOTEL = material('f-hotel', tex_crema('hotel', (0.94, 0.92, 0.87), balcon=1.0))
# OJO: los colores lisos van en LINEAL.
HIERRO = material('hierro', color=(0.06, 0.065, 0.07), rug=0.5)
GRIS = material('gris', color=(0.34, 0.34, 0.34), rug=0.8)
RAIL = material('rail', color=(0.3, 0.27, 0.24), rug=0.4)
OSCURO = material('hueco', color=(0.03, 0.025, 0.02), rug=1.0)
BLANCO = material('blanco', color=(0.82, 0.81, 0.77), rug=0.7)
ROJO = material('rojo', color=(0.56, 0.06, 0.04), rug=0.7)
AZUL = material('azul', color=(0.03, 0.2, 0.36), rug=0.7)
MADERA = material('madera', color=(0.22, 0.13, 0.07), rug=0.9)
QUEMADO = material('quemado', color=(0.018, 0.016, 0.015), rug=1.0)
TELAS = [material(f'tela-{i}', color=c, rug=0.9) for i, c in enumerate([(0.74, 0.22, 0.04), (0.03, 0.24, 0.42), (0.78, 0.72, 0.56), (0.72, 0.5, 0.06), (0.06, 0.36, 0.3)])]
VELA = mecer(material('vela', color=(0.86, 0.84, 0.78), rug=0.9), 0.14)
BANDERA = mecer(material('bandera', color=(0.8, 0.55, 0.03), rug=0.9), 0.7)
TRONCO = material('tronco', color=(0.17, 0.11, 0.07), rug=1.0)
TRONCO_P = material('tronco-palmera', color=(0.27, 0.19, 0.12), rug=1.0)
PALMA = [material(f'palma-{i}', color=c, rug=1.0) for i, c in enumerate([(0.07, 0.17, 0.04), (0.1, 0.2, 0.05), (0.14, 0.22, 0.07)])]
PALMA_SECA = material('palmaseca', color=(0.32, 0.21, 0.1), rug=1.0)
PINO = [material(f'pino-{i}', color=c, rug=1.0) for i, c in enumerate([(0.05, 0.13, 0.035), (0.08, 0.17, 0.045), (0.11, 0.19, 0.06)])]
CIPRES = material('cipres-0', color=(0.03, 0.085, 0.03), rug=1.0)
MATAS = [material(f'mata-{i}', color=c, rug=1.0) for i, c in enumerate([(0.09, 0.17, 0.04), (0.17, 0.21, 0.07), (0.13, 0.19, 0.08), (0.06, 0.13, 0.04)])]
FLOR = [material(f'mata-flor-{i}', color=c, rug=1.0) for i, c in enumerate([(0.55, 0.05, 0.25), (0.68, 0.2, 0.28)])]
BARRON = mecer(material('barron', color=(0.36, 0.36, 0.15), rug=1.0), 0.28)
AGAVE = material('agave', color=(0.16, 0.26, 0.2), rug=0.9)
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
MONTE_L = material('monte-lejos', color=(0.2, 0.27, 0.25), rug=1.0)
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.86, 0.9, 0.9)), (0.06, (0.72, 0.85, 0.93)), (0.22, (0.44, 0.69, 0.91)), (0.6, (0.18, 0.46, 0.83)), (1.0, (0.08, 0.3, 0.7))],
    (SOL[0], SOL[2]), 0.42, (0.36, 0.28, 0.16), ((1.0, 0.97, 0.92), (0.92, 0.94, 0.98)), cuanta_nube=0.2), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# El mapa de luz del suelo, con casi la mitad de su ancho para la arena que se juega.
_CX = ([-1500, -14, 10.5, 45, 130, 1500], [0, 0.03, 0.5, 0.74, 0.95, 1])
_CZ = ([-1500, -345, -150, -68, 12, 110, 330, 1500], [0, 0.03, 0.14, 0.28, 0.83, 0.93, 0.98, 1])
H.uv_suelo = lambda x, z: (float(np.interp(x, *_CX)), 1 - float(np.interp(z, *_CZ)))

def suave (grupo, mat):
    for f in lote(grupo, mat)[0].faces:
        f.smooth = True

# ==================================================================================
# 2. LA ARENA Y EL MAR
# ==================================================================================
def alto_arena (x, z, b, a, s):
    """b: metros desde la orilla; a: metros desde el murete."""
    if b <= 0:
        return MAR_Y + 0.35 * b
    y = MAR_Y * (1 - sm(0, 1.9, b))
    y -= 0.10 * fbm(x / 1.9, z / 2.3) * sm(1.0, 3.5, b) + 0.05 * vn(x / 0.75, z / 0.8) * sm(2.0, 4.0, b)
    lejos = sm(66, 84, s) + sm(9, 26, -s)
    y += lejos * (0.75 * fbm(x / 8.0, z / 10.0) - 0.2) * sm(1.5, 6.0, b)
    if a < 2.3:                                                  # la duna que el viento arrima al murete
        y += (0.2 + 0.75 * fbm(s / 4.0, 3.3)) * (1 - max(0.0, a) / 2.3) ** 1.4
    if abs(x) < 7.4 and -62 < z < 6:
        y = min(y, 0.0)
    return y
def suelo_en (x, z):
    s, o = so(x, z)
    return alto_arena(x, z, ancho_playa(s) + o, -o, s)
B_FIJAS = [-4.0, -1.4, 0.0, 0.5, 1.0, 1.6, 2.3]
N_COL = 19
def sitio_b (i, w):
    return B_FIJAS[i] if i < len(B_FIJAS) else 2.3 + (w - 2.3) * (i - len(B_FIJAS) + 1) / N_COL
def fila_arena (s):
    w = ancho_playa(s)
    bs = [sitio_b(i, w) for i in range(len(B_FIJAS) + N_COL)]
    out = []
    for b in bs:
        x, z = C(s, b - w)
        out.append((x, z, alto_arena(x, z, b, w - b, s)))
    return out
CERCA0, CERCA1 = -11.0, 67.0
def playa (ss, mat, pintada):
    antes = None
    for s in ss:
        fila = fila_arena(float(s))
        if antes:
            w0, w1 = ancho_playa(s_antes), ancho_playa(float(s))
            for i in range(len(fila) - 1):
                q = [antes[i], antes[i + 1], fila[i + 1], fila[i]]
                uv = [(min(0.999, max(0.001, (x - PX0) / (PX1 - PX0))), min(0.999, max(0.001, 1 - (z - PZ0) / (PZ1 - PZ0)))) for x, z, _ in q] if pintada else \
                    [(min(0.995, max(0.005, sitio_b(i + di, w_) / w_)), s_ / LARGO_P) for di, w_, s_ in ((0, w0, s_antes), (1, w0, s_antes), (1, w1, float(s)), (0, w1, float(s)))]
                cara('GN', mat, [P(*p) for p in q], uvs=uv, hacia=ARRIBA)
        antes, s_antes = fila, float(s)
playa(np.linspace(CERCA0, CERCA1, 98), PISTA, True)
playa(list(np.linspace(CERCA1, 110, 12)) + list(np.arange(116, S1 - 2, 7.0)), ARENA, False)
playa(list(np.arange(S0 + 2, -26, 7.0)) + list(np.linspace(-25, CERCA0, 6)), ARENA, False)
suave('GN', PISTA); suave('GN', ARENA)

# El mar: una rejilla, con el color según lo lejos que quede la orilla.
xs = [-3200, -1700, -900, -560, -400, -310, -250, -205, -170, -140, -115, -95, -78, -64, -52, -42, -34, -27, -22, -18, -14, -10, -6, -2, 4]
zs = [-3200, -1700, -900, -600, -470] + [float(v) for v in np.arange(-400, -160, 12.0)] + [float(v) for v in np.arange(-160, 60, 8.0)] + [float(v) for v in np.arange(60, 360, 12.0)] + [420, 600, 1000, 1800, 3200]
def lejos_orilla (x, z):
    s, o = so(x, z)
    return max(0.0, -o - ancho_playa(s))
tabla_mar = [[(x, z, lejos_orilla(x, z)) for x in xs] for z in zs]
for j in range(len(zs) - 1):
    for i in range(len(xs) - 1):
        q = [tabla_mar[j][i], tabla_mar[j][i + 1], tabla_mar[j + 1][i + 1], tabla_mar[j + 1][i]]
        cara('EP', MAR, [P(x, z, MAR_Y) for x, z, _ in q], uvs=[(min(0.995, d / 300.0 + 0.002), z / 240.0) for x, z, d in q], hacia=ARRIBA)

# La rompiente: una tira pegada a la orilla, de 2,6 m arena arriba a 16 mar adentro. La mueve
# el juego; la u son metros de través (u = 0 arriba) y la v, decenas de metros a lo largo.
def tira_rompiente (ss):
    bs = [2.6, 1.9, 1.2, 0.6, 0.0, -2.0, -5.0, -9.0, -16.0]
    antes = None
    for s in ss:
        s = float(s)
        w = ancho_playa(s)
        fila = []
        for b in bs:
            x, z = C(s, b - w)
            fila.append((P(x, z, max(MAR_Y, alto_arena(x, z, b, w - b, s)) + 0.07), ((2.6 - b) / 18.6, s / 10.0)))
        if antes:
            for i in range(len(bs) - 1):
                q = [antes[i], antes[i + 1], fila[i + 1], fila[i]]
                cara('RO', ROMPIENTE, [p for p, _ in q], uvs=[u for _, u in q], hacia=ARRIBA)
        antes = fila
tira_rompiente(list(np.arange(S0 + 4, -14, 6.0)) + list(np.arange(-12, 80, 1.6)) + list(np.arange(84, S1 - 4, 6.0)))

# ==================================================================================
# 3. PIEZAS SUELTAS: rocas, plantas y cosas de playa
# ==================================================================================
_bola = []
def roca (grupo, mat, x, z, y, r, chato=0.7):
    """Un bloque de piedra: una bola de veinte caras, rota a golpes."""
    if not _bola:
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        bm.verts.ensure_lookup_table()
        _bola.extend(([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])); bm.free()
    g = M.Rotation(random.uniform(0, 6.28), 3, 'Z')
    e = V((random.uniform(0.8, 1.25), random.uniform(0.75, 1.1), chato * random.uniform(0.8, 1.15))) * r
    c = P(x, z, y)
    vs = []
    for v in _bola[0]:
        k = random.uniform(0.82, 1.14)
        vs.append(c + g @ V((v.x * e.x * k, v.y * e.y * k, v.z * e.z * k)))
    for f in _bola[1]:
        pts = [vs[i] for i in f]
        cara(grupo, mat, pts, hacia=sum(pts, V((0, 0, 0))) / 3 - c, baldosa=2.4)

def palma_rica (grupo, x, z, y, alto, hacia=0.0, curva=0.8, hojas=15):
    """Una palmera de paseo: el tronco que se ensancha en el pie y se tuerce, la falda de hojas
    secas y la corona de hojas con sus flecos."""
    dx, dz = math.cos(hacia) * curva, math.sin(hacia) * curva
    pts = [P(x + dx * t ** 1.7, z + dz * t ** 1.7, y + alto * t) for t in (0, 0.12, 0.4, 0.7, 1.0)]
    for a_, b, g0 in zip(pts, pts[1:], (0.62, 0.44, 0.38, 0.34)):
        barra(grupo, TRONCO_P, a_, b, g0)
    cima = pts[-1]
    g0 = random.random() * 6.28
    def hoja (an, largo, sube, cae, ancho, mat, n=7 if hojas > 10 else 5):
        d = V((math.cos(an), math.sin(an), 0)); lado = V((-d.y, d.x, 0))
        p = [cima + d * largo * t + V((0, 0, sube * math.sin(math.pi * min(1, t * 1.15)) - cae * t * t)) for t in (i / n for i in range(n + 1))]
        for i in range(n):
            w = ancho * math.sin(math.pi * (0.16 + 0.78 * (i + 0.6) / n))
            for q in (-1, 1):                                     # cada lado cae un poco, y acaba en punta
                punta = p[i + 1] + lado * q * w + d * 0.12 * largo - V((0, 0, 0.34 * w))
                cara(grupo, mat, [p[i], p[i + 1], punta], hacia=ARRIBA)
    for i in range(hojas):
        hoja(g0 + i * 2.4, random.uniform(2.5, 3.3), random.choice((0.9, 0.5, 0.15)), random.uniform(1.0, 1.9), 0.62, random.choice(PALMA))
    for i in range(5):
        hoja(g0 + i * 1.3, 1.3, -0.1, 1.9, 0.4, PALMA_SECA, 2)

def fleco (grupo, mat, x, z, y, rx, ry, n, largo=0.42):
    """Puntas de rama que asoman de una copa: rompen el contorno de bola."""
    c = P(x, z, y)
    for _ in range(n):
        a1, a2 = random.random() * 6.283, math.asin(random.uniform(-0.35, 1.0))
        d = V((math.cos(a1) * math.cos(a2), math.sin(a1) * math.cos(a2), math.sin(a2)))
        p = c + V((d.x * rx, d.y * rx, d.z * ry)) * 0.93
        l = V((-d.y, d.x, 0)); l = (l.normalized() if l.length > 0.01 else V((1, 0, 0))) * largo * random.uniform(0.35, 0.6)
        u = (d + V((random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5), 0.25))).normalized() * largo * random.uniform(0.7, 1.3)
        cara(grupo, mat, [p - l, p + l, p + u + l * 0.3, p + u - l * 0.3], hacia=d + V((0, 0, 0.6)))

def pino_rico (grupo, x, z, y, tam=1.0, fino=2):
    """El pino piñonero: tronco torcido, dos o tres brazos y la copa en nubes achatadas."""
    alto = random.uniform(5.2, 7.6) * tam
    an, cae = random.random() * 6.28, random.uniform(0.3, 1.6) * tam
    codo = P(x + math.cos(an) * cae * 0.35, z + math.sin(an) * cae * 0.35, y + alto * 0.5)
    cx, cz = x + math.cos(an) * cae, z + math.sin(an) * cae
    barra(grupo, TRONCO, P(x, z, y - 0.6), codo, 0.42 * tam)
    barra(grupo, TRONCO, codo, P(cx, cz, y + alto), 0.32 * tam)
    for k in range(random.randint(4, 6)):
        a2, d = random.random() * 6.28, (0.4 if k == 0 else random.uniform(1.2, 2.6)) * tam
        px, pz, py = cx + d * math.cos(a2), cz + d * math.sin(a2), y + alto + random.uniform(-0.5, 0.9) * tam
        if k and fino > 1:
            barra(grupo, TRONCO, codo.lerp(P(cx, cz, y + alto), 0.5), P(px, pz, py), 0.16 * tam)
        r = random.uniform(1.5, 2.5) * tam
        mat, ry = random.choice(PINO), r * random.uniform(0.36, 0.5)
        copa(grupo, mat, px, pz, py + 0.3 * tam, r, ry, sub=fino, baila=0.12)
        fleco(grupo, mat, px, pz, py + 0.3 * tam, r, ry, 16 if fino > 1 else 5, 0.5 * tam)

def mata (grupo, x, z, y, r, mats_=MATAS, fino=2):
    mat = random.choice(mats_)
    for k in range(random.randint(2, 3)):
        r2 = r * random.uniform(0.55, 1.0)
        mx_, mz_, ry = x + random.uniform(-0.7, 0.7) * r, z + random.uniform(-0.7, 0.7) * r, r2 * random.uniform(0.55, 0.85)
        copa(grupo, mat, mx_, mz_, y + r2 * 0.35, r2, ry, sub=fino, baila=0.15)
        fleco(grupo, mat, mx_, mz_, y + r2 * 0.35, r2, ry, 12 if fino > 1 else 5, 0.3 + 0.2 * r)

def barron (grupo, x, z, y, r=0.5, n=9):
    """La hierba de las dunas: un manojo de hojas finas que se vencen."""
    for i in range(n):
        an = random.random() * 6.28
        d = V((math.cos(an), math.sin(an), 0)); l = V((-d.y, d.x, 0)) * 0.035
        p0 = P(x, z, y - 0.05) + d * 0.12 * r
        h = random.uniform(0.5, 1.0) * r * 1.3
        p1, p2 = p0 + d * 0.22 * r + V((0, 0, h * 0.7)), p0 + d * 0.7 * r + V((0, 0, h * 0.95))
        cara(grupo, BARRON, [p0 - l, p0 + l, p1 + l, p1 - l], hacia=ARRIBA)
        cara(grupo, BARRON, [p1 - l, p1 + l, p2], hacia=ARRIBA)

def agave (grupo, x, z, y, r=0.8):
    for i in range(11):
        an = i * 2.4; sube = random.uniform(0.35, 1.0)
        d = V((math.cos(an), math.sin(an), 0)); l = V((-d.y, d.x, 0)) * 0.13 * r
        p0 = P(x, z, y); p1 = p0 + d * 0.5 * r + V((0, 0, 0.55 * r * sube)); p2 = p0 + d * r + V((0, 0, 1.0 * r * sube))
        cara(grupo, AGAVE, [p0 - l, p0 + l, p1 + l * 1.1, p1 - l * 1.1], hacia=ARRIBA)
        cara(grupo, AGAVE, [p1 - l * 1.1, p1 + l * 1.1, p2], hacia=ARRIBA)

def en_linea (s, o, y=0.0, giro=0.0):
    x, z = C(s, o)
    return en(x, z, y, rumbo(s) + giro)

def cinta (grupo, mat, ss, o0, y0, o1, y1, uv=None, hacia=ARRIBA, baldosa=2.5):
    """Una tira que sigue la costa entre dos líneas; `o` e `y` pueden ser funciones de s.
    uv: (u en la primera línea, u en la segunda, metros por vuelta a lo largo)."""
    f = lambda q, s: q(s) if callable(q) else q
    antes = None
    for s in ss:
        s = float(s)
        fila = [P(*C(s, f(o0, s)), f(y0, s)), P(*C(s, f(o1, s)), f(y1, s))]
        if antes:
            pts = [antes[0][0], antes[0][1], fila[1], fila[0]]
            uvs = None
            if uv:
                ua, ub, v_m = uv
                uvs = [(ua, antes[1] / v_m), (ub, antes[1] / v_m), (ub, s / v_m), (ua, s / v_m)]
            cara(grupo, mat, pts, uvs=uvs, hacia=hacia(s) if callable(hacia) else hacia, baldosa=None if uv else baldosa)
        antes = (fila, s)
def al_mar (s):
    (ax, az), (bx, bz) = C(s, 1), C(s, 0)
    return V((bx - ax, -(bz - az), 0))

# ==================================================================================
# 4. EL MURETE, EL PASEO Y LA VÍA
# ==================================================================================
SS = list(np.arange(S0 + 3, -14, 6.0)) + list(np.arange(-12, 112, 3.0)) + list(np.arange(114, S1 - 3, 6.0))
cinta('GN', PASEO, SS, 0.3, PASEO_Y, 3.5, PASEO_Y, uv=(0, 1, 6.0))
cinta('GN', VIA, SS, 3.9, PASEO_Y + 0.12, 9.2, PASEO_Y + 0.12, uv=(0, 1, 2.4))
cinta('GN', VIA, SS, 3.5, PASEO_Y - 0.05, 3.9, PASEO_Y + 0.12, uv=(0.94, 1, 2.4))
# El murete, a tramos: con sus bocas de bajada a la playa y el canto comido.
BOCAS = [(6.2, 9.8), (32.2, 35.8), (70, 74), (102, 106)] + [(k, k + 4) for k in range(140, 330, 37)] + [(k, k + 4) for k in range(-300, -20, 41)]
ALTO_M = lambda s: 0.92 + 0.07 * math.sin(s / 3.1) + 0.1 * (vn(s / 1.7, 5.5) - 0.5)
for s in np.arange(S0 + 3, S1 - 5, 2.0):
    s = float(s)
    if any(a_ < s + 1.0 < b for a_, b in BOCAS):
        continue
    par = [s, s + 2.0]
    g = 'A' if -14 < s < 130 else 'T'
    cinta(g, GASTADO, par, 0.0, -0.4, 0.04, ALTO_M, hacia=al_mar, baldosa=1.8)
    cinta(g, GASTADO, par, 0.04, ALTO_M, 0.44, ALTO_M, baldosa=1.8)
    cinta(g, GASTADO, par, 0.44, ALTO_M, 0.44, PASEO_Y, hacia=lambda q: -al_mar(q), baldosa=1.8)
for a_, b in BOCAS[:4]:                                                            # los escalones de bajada
    for k in range(3):
        bloque('A', GASTADO, en_linea((a_ + b) / 2, 0.2 - 0.36 * k, -0.3), (0.5, b - a_ - 0.3, 0.3 + PASEO_Y - 0.17 * k), baldosa=1.6)
# El muro de la ladera, con su barriga, y encima lo que cuelga.
O_MURO = 9.4
ALTO_T = lambda s: NIVEL + 0.2 + 0.5 * (vn(s / 6.0, 8.8) - 0.4)
O_T = lambda s: O_MURO + 0.25 * vn(s / 5, 2)
cinta('A', ROMANO, [s for s in SS if -20 < s < 150], O_MURO - 0.2, 0.3, O_T, ALTO_T, hacia=al_mar, baldosa=3.2)
cinta('A', GASTADO, [s for s in SS if -20 < s < 150], O_T, ALTO_T, O_MURO + 0.9, NIVEL + 0.1, baldosa=2.0)
for trozo in ([s for s in SS if s <= -12], [s for s in SS if s >= 144]):
    cinta('T', ROMANO, trozo, O_MURO - 0.2, 0.3, O_T, ALTO_T, hacia=al_mar, baldosa=3.2)
# Carriles e hilos.
cerca_via = [s for s in SS if -20 < s < 240]
for o in (3.9 + 1.35, 3.9 + 3.8):
    for r in (-0.75, 0.75):
        cinta('EV', RAIL, cerca_via, o + r - 0.05, PASEO_Y + 0.3, o + r + 0.05, PASEO_Y + 0.3)
        cinta('EV', RAIL, cerca_via, o + r - 0.05, PASEO_Y + 0.12, o + r - 0.05, PASEO_Y + 0.3, hacia=al_mar)
postes = [float(v) for v in np.arange(-198.0, 330.0, 27.0)]
for s in postes:
    g = 'EV' if -20 < s < 240 else 'T'
    barra(g, HIERRO, P(*C(s, 8.95), 0.4), P(*C(s, 8.95), 8.1), 0.24)
    for y0, y1, o1 in ((7.5, 7.5, 4.6), (6.3, 7.4, 5.0), (7.4, 6.4, 6.4)):
        barra(g, HIERRO, P(*C(s, 8.95), y0), P(*C(s, o1), y1), 0.09)
for s0, s1 in zip(postes, postes[1:]):
    g = 'EV' if -20 < s0 < 220 else 'T'
    for o in (5.25, 7.7):
        barra(g, HIERRO, P(*C(s0, o), 6.2), P(*C(s1, o), 6.2), 0.045)
        medio = P(*C((s0 + s1) / 2, o), 6.5)                          # el sustentador, que hace barriga
        barra(g, HIERRO, P(*C(s0, o), 7.4), medio, 0.045); barra(g, HIERRO, medio, P(*C(s1, o), 7.4), 0.045)

# El cercanías que se quedó parado en la curva.
def vagon (s, largo=24.0, o=7.7, y=PASEO_Y + 0.5):
    (ax, az), (bx, bz) = C(s, o), C(s + largo, o)
    tx, tz = (bx - ax) / largo, (bz - az) / largo
    nx, nz = -tz * 1.45, tx * 1.45
    e = [(ax + nx, az + nz), (bx + nx, bz + nz), (bx - nx, bz - nz), (ax - nx, az - nz)]
    c = P((ax + bx) / 2, (az + bz) / 2)
    for i, (u0, u1) in enumerate(((0, 1), (0.02, 0.1), (0, 1), (0.02, 0.1))):
        p, q = e[i], e[(i + 1) % 4]
        pts = [P(*p, y), P(*q, y), P(*q, y + 3.3), P(*p, y + 3.3)]
        cara('A', TREN, pts, uvs=[(u0, 0), (u1, 0), (u1, 1), (u0, 1)], hacia=(pts[0] + pts[1]) / 2 - c - V((0, 0, y)))
    cara('A', TREN, [P(*p, y + 3.3) for p in e], uvs=[(0.02, 0.97), (0.98, 0.97), (0.98, 0.995), (0.02, 0.995)], hacia=ARRIBA)
    for f in (0.3, 0.7):                                                # los equipos de aire del techo
        bloque('A', GRIS, en(ax + (bx - ax) * f, az + (bz - az) * f, y + 3.3, rumbo(s + 12)), (1.7, 3.6, 0.35), mella=0.0)
    for f in (0.12, 0.88):
        bloque('EV', HIERRO, en(ax + (bx - ax) * f, az + (bz - az) * f, y - 0.7, rumbo(s + 12)), (2.2, 3.4, 0.7))
for k in range(4):
    vagon(138.0 + k * 24.8)

# --- lo que hay en el paseo y al pie del murete -----------------------------------
s = -13.0
while s < 250.0:                                                                  # las palmeras: ni a la misma distancia ni derechas
    if not 37.0 < s < 47.0:
        palma_rica('EV' if s < 130 else 'T', *C(s, random.uniform(1.0, 2.9)), PASEO_Y, random.uniform(6.0, 10.0), random.uniform(0, 6.28), random.uniform(0.2, 1.7), 15 if s < 110 else 9)
    s += random.uniform(5.5, 11.0)
s = -18.0
while s > -300.0:
    palma_rica('T', *C(s, random.uniform(1.0, 2.9)), PASEO_Y, random.uniform(6.0, 10.0), random.uniform(0, 6.28), random.uniform(0.2, 1.7), 9)
    s -= random.uniform(7.0, 13.0)
for s in (3.0, 21.0, 51.0, 66.0, 84.0, 101.0, 121.0):                               # farolas de dos globos
    x, z = C(s, 3.15)
    barra('EV', HIERRO, P(x, z, PASEO_Y), P(x, z, 4.6), 0.12)
    for q in (-1, 1):
        x2, z2 = C(s + q * 0.5, 3.0)
        barra('EV', HIERRO, P(x, z, 4.3), P(x2, z2, 4.6), 0.07)
        copa('EV', BLANCO, x2, z2, 4.8, 0.24, 0.24, baila=0.0)
for s, o in ((14.5, 2.6), (28.0, 2.6), (57.0, 2.6), (77.0, 2.6)):                      # bancos
    bloque('EV', TABLA, en_linea(s, o, PASEO_Y + 0.4), (0.5, 1.7, 0.08), baldosa=1.0)
    bloque('EV', TABLA, en_linea(s, o + 0.28, PASEO_Y + 0.55), (0.08, 1.7, 0.4), baldosa=1.0)
    for q in (-0.6, 0.6):
        bloque('EV', HIERRO, en_linea(s + q, o, PASEO_Y), (0.4, 0.08, 0.4))
# La valla de la vía: tela metálica vencida, solo los palos.
for s in np.arange(-12.0, 130.0, 2.9):
    if random.random() < 0.86:
        t = random.uniform(-0.12, 0.12)
        barra('EV', HIERRO, P(*C(float(s), 3.62), PASEO_Y - 0.1), P(*C(float(s) + t, 3.62 + random.uniform(-0.1, 0.16)), PASEO_Y + 1.05), 0.06)

# El chiringuito, entre el murete y el paseo.
def xiringuito (s0):
    for ds in (0.2, 6.2):
        for o in (0.8, 3.0):
            barra('EV', MADERA, P(*C(s0 + ds, o), PASEO_Y), P(*C(s0 + ds, o), 3.35), 0.14)
    bloque('A', TABLA, en_linea(s0 + 3.2, 1.9, PASEO_Y), (2.0, 5.6, 1.05), baldosa=1.6, mella=0.0)    # la barra
    bloque('A', BLANCO, en_linea(s0 + 3.2, 1.85, PASEO_Y + 1.05), (2.3, 5.9, 0.08), mella=0.0)
    bloque('A', AZUL, en_linea(s0 + 3.2, 2.9, PASEO_Y + 1.1), (0.1, 5.8, 1.7), mella=0.0)
    ss = [s0 - 0.2, s0 + 1.8, s0 + 4.4, s0 + 6.6]
    antes = None
    for s in ss:                                                                            # el toldo que vuela hacia la playa
        fila = [P(*C(s, -0.75), 2.75), P(*C(s, 1.0), 3.35)]
        if antes:
            u0, u1 = (antes[1] - s0) / 3.4, (s - s0) / 3.4
            cara('EV', TOLDO, [antes[0][0], antes[0][1], fila[1], fila[0]], uvs=[(u0, 0), (u0, 1), (u1, 1), (u1, 0)], hacia=ARRIBA)
        antes = (fila, s)
    cinta('A', TABLA, ss, 1.0, 3.35, 3.3, 3.15, baldosa=2.0)
    a_, b = P(*C(s0 + 0.2, 0.9), 3.4), P(*C(s0 + 6.2, 0.9), 3.4)
    cara('A', LETRERO, [b, a_, a_ + V((0, 0, 0.75)), b + V((0, 0, 0.75))], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=al_mar(s0))
    for ds in (1.0, 2.4, 4.6):                                                                # taburetes
        x, z = C(s0 + ds, 0.62)
        barra('EV', HIERRO, P(x, z, PASEO_Y), P(x, z, PASEO_Y + 0.7), 0.06)
        cubo('EV', random.choice(TELAS), P(x, z, PASEO_Y + 0.74), (0.36, 0.36, 0.07), random.random())
xiringuito(38.5)

def sombrilla (x, z, tela, caida=(0.0, 0.0), cerrada=False):
    m4 = en(x, z, suelo_en(x, z), 0.0, caida)
    barra('EV', BLANCO, m4 @ V((0, 0, -0.1)), m4 @ V((0, 0, 2.25)), 0.06)
    if cerrada:
        torno('EV', tela, m4, [(0.05, 0.9), (0.17, 1.15), (0.1, 1.9), (0.0, 2.2)], lados=6, tapas=(False, False))
        return
    for i in range(8):                                                                  # ocho gajos con la punta caída
        a0, a1 = i / 8 * 6.283, (i + 1) / 8 * 6.283
        am = (a0 + a1) / 2
        p = lambda r, an, h: m4 @ V((r * math.cos(an), r * math.sin(an), h))
        cara('EV', tela if i % 2 else TELAS[2], [p(0, 0, 2.2), p(1.2, a0, 1.82), p(1.13, am, 1.68), p(1.2, a1, 1.82)], hacia=m4.to_3x3() @ V((0, 0, 1)))
def socorrista (x, z, giro):
    m4 = en(x, z, -0.05, giro)
    q = lambda a_, b, c: m4 @ V((a_, b, c))
    for sx in (-1, 1):
        for sy in (-1, 1):
            barra('EV', BLANCO, q(0.68 * sx, 0.68 * sy, 0), q(0.5 * sx, 0.5 * sy, 2.0), 0.1)
        for h in (0.5, 1.0, 1.5):
            barra('EV', BLANCO, q(0.62 * sx, -0.62, h), q(0.62 * sx, 0.62, h), 0.06)
    for a_, t in (((0, 0, 2.0), (1.2, 1.2, 0.08)), ((0.0, 0.1, 2.35), (0.6, 0.55, 0.07)), ((0.28, 0.1, 2.7), (0.07, 0.55, 0.6))):
        cubo('EV', ROJO, q(*a_), t, giro)
    for sx, sy in ((-0.55, -0.55), (0.55, -0.55), (0.55, 0.55), (-0.55, 0.55)):
        barra('EV', BLANCO, q(sx, sy, 2.0), q(sx, sy, 3.5), 0.05)
    cara('EV', TELAS[3], [q(-0.8, -0.8, 3.45), q(0.8, -0.8, 3.45), q(0.8, 0.8, 3.6), q(-0.8, 0.8, 3.6)], hacia=ARRIBA)
    barra('EV', BLANCO, q(0.75, 0.75, 0), q(0.75, 0.75, 5.2), 0.06)
    cara('EV', BANDERA, [q(0.75, 0.75, 5.1), q(0.75, 1.75, 5.0), q(0.75, 1.75, 4.4), q(0.75, 0.75, 4.5)], hacia=V((-1, 0, 0)))
    cara('EV', BANDERA, [q(0.74, 0.75, 5.1), q(0.74, 0.75, 4.5), q(0.74, 1.75, 4.4), q(0.74, 1.75, 5.0)], hacia=V((1, 0, 0)))
socorrista(8.5, -22.5, 0.2)
for x, z, t, c, cerr in ((8.85, -13.2, 1, (0.16, 0.06), False), (8.8, -27.6, 0, (0.1, -0.06), False), (8.85, -46.5, 4, (1.35, 0.0), False), (8.8, -53.0, 1, (0.05, 0.08), False), (8.9, -58.5, 3, (0.2, 0.0), True)):
    sombrilla(x, z, TELAS[t], c, cerr)
def tumbona (x, z, giro, tela):
    m4 = en(x, z, suelo_en(x, z), giro)
    bloque('EV', BLANCO, m4 @ M.Translation(V((0, -0.25, 0.26))), (0.6, 1.3, 0.06))
    bloque('EV', tela, m4 @ M.Translation(V((0, -0.25, 0.32))), (0.52, 1.25, 0.04))
    bloque('EV', tela, m4 @ M.Translation(V((0, 0.4, 0.3))) @ M.Rotation(0.75, 4, 'X'), (0.55, 0.7, 0.05))
    for sx in (-0.26, 0.26):
        for sy in (-0.8, 0.3):
            barra('EV', BLANCO, m4 @ V((sx, sy, 0)), m4 @ V((sx, sy, 0.28)), 0.05)
for x, z, g, t in ((8.5, -15.4, 0.35, 2), (8.6, -29.9, -0.3, 3), (8.5, -31.4, 0.2, 2), (8.6, -51.0, 0.4, 2)):
    tumbona(x, z, g, TELAS[t])
for s, o in ((11.5, -0.25), (19.5, -0.2)):                                               # duchas
    x, z = C(s, o)
    barra('EV', AZUL, P(x, z, 0), P(x, z, 2.3), 0.1); barra('EV', AZUL, P(x, z, 2.25), P(x - 0.45, z, 2.2), 0.07)
for _ in range(130):                                                                    # las plantas de la duna: pegadas al murete, a corros
    s = random.uniform(-8, 110)
    o = -abs(random.gauss(0, 0.6)) - 0.1
    x, z = C(s, o)
    if vn(s / 5.0, 1.1) > 0.42 and not any(a_ - 0.4 < s < b + 0.4 for a_, b in BOCAS) and x > 8.2:
        barron('EV', x, z, suelo_en(x, z), random.uniform(0.4, 0.85))
for _ in range(34):                                                                    # hierbajos y matas en la vía y al pie del muro
    s, o = random.uniform(-10, 130), random.choice((random.uniform(3.4, 4.1), random.uniform(8.6, 9.2)))
    mata('EV', *C(s, o), PASEO_Y + 0.05, random.uniform(0.22, 0.5), fino=1)
for s in (11.0, 25.5, 48.5, 62.0, 80.0, 94.0):                                          # tamariscos y adelfas del paseo
    mata('EV', *C(s, 2.9), PASEO_Y + 0.5, random.uniform(0.6, 1.0), [MATAS[2], FLOR[1], MATAS[1]])

# --- lo que hay en la orilla --------------------------------------------------------
def pati (x, z, giro):
    """El patí català: dos cascos finos, los bancos y la vela, sin timón. Nació en estas playas."""
    m4 = en(x, z, -0.2, giro, (0.0, 0.07))
    q = lambda a_, b, c: m4 @ V((a_, b, c))
    for sx in (-0.75, 0.75):
        sec = [(-2.8, 0.03, 0.3), (-2.0, 0.16, 0.12), (0.0, 0.22, 0.0), (2.0, 0.19, 0.05), (2.75, 0.1, 0.2)]
        for (b0, w0, h0), (b1, w1, h1) in zip(sec, sec[1:]):
            for lado in (-1, 1):
                cara('EV', BLANCO, [q(sx, b0, h0), q(sx, b1, h1), q(sx + lado * w1, b1, 0.5), q(sx + lado * w0, b0, 0.5)], hacia=m4.to_3x3() @ V((lado, 0, -0.4)))
            cara('EV', BLANCO, [q(sx - w0, b0, 0.5), q(sx + w0, b0, 0.5), q(sx + w1, b1, 0.5), q(sx - w1, b1, 0.5)], hacia=ARRIBA)
    for b in (-1.2, -0.3, 0.6, 1.4):
        barra('EV', MADERA, q(-0.75, b, 0.56), q(0.75, b, 0.56), 0.13)
    barra('EV', HIERRO, q(0, -0.6, 0.5), q(0.1, 0.1, 6.2), 0.1)
    barra('EV', HIERRO, q(0, -0.4, 1.0), q(0.5, 2.5, 1.05), 0.07)
    grat = [(0.02, -0.35, 1.1), (0.04, -0.1, 3.4), (0.1, 0.1, 6.1)]
    baluma = [(0.5, 2.4, 1.15), (0.62, 1.5, 3.5), (0.14, 0.25, 6.15)]
    for i in range(2):
        pts = [q(*grat[i]), q(*baluma[i]), q(*baluma[i + 1]), q(*grat[i + 1])]
        cara('EV', VELA if i == 0 else TELAS[0], pts, hacia=V((1, 0, 0)))
        cara('EV', VELA if i == 0 else TELAS[0], [p + V((-0.02, 0, 0)) for p in pts], hacia=V((-1, 0, 0)))
pati(-9.9, -30.5, 0.5)
H.flota(-9.9, -30.5, 3.4)
def llagut (x, z, giro, vuelco, y, pintura):
    """La barca de pesca de toda la vida, de madera, varada de costado."""
    m4 = en(x, z, y, giro, vuelco)
    q3 = m4.to_3x3()
    n = 8
    sec = []
    for i in range(n + 1):
        t = i / n
        b = -2.9 + 5.8 * t
        w = 1.05 * math.sin(math.pi * (0.06 + 0.88 * t)) ** 0.6
        alza = 0.5 * (2 * t - 1) ** 2
        sec.append([(0, b, alza * 0.7), (w * 0.7, b, 0.22 + alza * 0.7), (w, b, 0.85 + alza)])
    for i in range(n):
        for k in range(2):
            for lado in (1, -1):
                pts = [m4 @ V((a_ * lado, b, c)) for a_, b, c in (sec[i][k], sec[i + 1][k], sec[i + 1][k + 1], sec[i][k + 1])]
                cara('EV', pintura if k else BLANCO, pts, hacia=q3 @ V((lado, 0, -0.3)))
                cara('EV', MADERA, [p + q3 @ V((-lado * 0.04, 0, 0.03)) for p in pts], hacia=q3 @ V((-lado, 0, 0.5)))
    for b in (-1.2, 0.2, 1.5):
        barra('EV', MADERA, m4 @ V((-0.85, b, 0.7)), m4 @ V((0.85, b, 0.7)), 0.2)
llagut(-11.2, -58.5, 0.7, (0.05, 0.42), -0.5, AZUL)
llagut(7.9, -68.5, 2.6, (0.0, -0.3), 0.0, ROJO)
# El espigón: la escollera que sale de la playa, con la base alien agarrada encima.
for _ in range(110):
    t = random.random()
    x = -8.6 - 17.0 * t
    z = BASE[1] + random.uniform(-1, 1) * (6.4 - 1.8 * t)
    if math.hypot(x - BASE[0], z - BASE[1]) < 5.0 or x > -9.4:
        continue
    roca('EV', ESCOLLERA, x, z, random.uniform(-0.5, 0.0) - 0.25 * t, random.uniform(0.65, 1.3), 0.75)
for k in range(26):                                                                    # el corro de bloques que la sujeta
    an = k / 26 * 6.283
    x, z = BASE[0] + 5.2 * math.cos(an), BASE[1] + 5.2 * math.sin(an)
    if x < -8.8:
        roca('EV', ESCOLLERA, x, z, -0.25, random.uniform(0.6, 0.95), 0.8)
for k in range(16):                                                                    # y piedras bajas hacia la arena, que no estorban
    roca('EV', ESCOLLERA, random.uniform(-8.3, -7.0), BASE[1] + random.uniform(-5.5, 5.5), -0.32, random.uniform(0.25, 0.5), 0.7)
torno('A', ROCA, en(*BASE), [(5.0, -0.8), (4.8, 0.1), (4.4, 0.3)], lados=22, u_rep=9, v_m=2.2, tapas=(False, True))
for i in range(28):
    a0, a1 = 2 * math.pi * i / 28, 2 * math.pi * (i + 1) / 28
    cara('EP', VERDE, [P(BASE[0] + r * math.cos(a_), BASE[1] + r * math.sin(a_), 0.34) for r, a_ in ((4.3, a0), (4.3, a1), (4.12, a1), (4.12, a0))], hacia=ARRIBA)
for k in range(9):                                                                     # las raíces de resina que bajan a la arena
    an = random.uniform(-0.9, 1.1)
    p = P(BASE[0] + 4.2 * math.cos(an), BASE[1] + 4.2 * math.sin(an), 0.2)
    for i in range(3):
        an += random.uniform(-0.4, 0.4)
        q = p + V((math.cos(an), -math.sin(an), 0)) * random.uniform(0.9, 1.5); q.z = max(-0.25, p.z - 0.2)
        barra('EV', RESINA, p, q, 0.24 - 0.06 * i); p = q

# ==================================================================================
# 5. LA LADERA Y EL ANFITEATRO
# ==================================================================================
# 130 × 102 m, a su tamaño; el lado del mar se lo llevó la vía.
A_ARENA, B_ARENA, A_FUERA, B_FUERA = 61.5 / 2, 38.5 / 2, 65.0, 51.0
CX, CZ = 39.4, -72.0
O_CORTE = 10.0
PODIO, FILAS, ALZA, N = 3.0, 16, 0.8, 112
def elipse (k, t):
    """k = 0 el borde de la arena, k = 1 el muro de fuera; t = pi/2 hacia la ciudad."""
    a_, b = A_ARENA + (A_FUERA - A_ARENA) * k, B_ARENA + (B_FUERA - B_ARENA) * k
    return CX + b * math.sin(t), CZ + a_ * math.cos(t)
def radio (x, z):
    return math.hypot((x - CX) / B_FUERA, (z - CZ) / A_FUERA)
def monte_ciudad (s):
    return 24.0 * (1 - 0.55 * sm(170, 300, s)) * (1 - 0.6 * sm(110, 260, -s))
def terreno (x, z, s=None, o=None):
    """La ladera: sube al Balcó en escalones rotos, con barrancos; arriba, la ciudad."""
    if s is None:
        s, o = so(x, z)
    k = max(0.0, min(1.0, (o - 9.8) / 76.0))
    y = NIVEL + monte_ciudad(s) * k ** 1.12
    y += math.sin(math.pi * min(1, k * 1.02)) * (6.5 * (fbm(x / 26, z / 26) - 0.5) + 2.6 * (fbm(x / 8, z / 8, 2) - 0.5))
    y += sm(10, 24, o) * 0.8 * (vn(x / 3, z / 3) - 0.5) * (1 - k)
    if o > 130:
        y += 14.0 * sm(130, 300, o) * (0.5 + fbm(x / 130, z / 130)) * (1 - sm(170, 330, abs(s)))
    r = radio(x, z)
    if r < 1.14:                                                                        # el hoyo del anfiteatro
        y = (NIVEL - 0.12) + (y - NIVEL) * sm(0.97, 1.14, r)
    return y
OS = [9.8, 12, 15, 18.5, 22.5, 27, 32, 38, 45, 52, 60, 69, 79, 90, 104, 122, 150, 190, 250, 340, 520, 900]
FS = list(np.arange(S0 + 2, -30, 8.0)) + list(np.arange(-30, 165, 4.5)) + list(np.arange(165, S1 - 1, 8.0))
antes = None
for s in FS:
    fila = []
    for o in OS:
        # Los puntos, movidos de su sitio: en cuadrícula se adivinaba la rejilla.
        o2 = o + (0 if o < 11 or o > 130 else random.uniform(-0.05, 0.05) * o)
        x, z = C(float(s), o2)
        fila.append((x, z, terreno(x, z, float(s), o2)))
    if antes:
        for i in range(len(OS) - 1):
            q = [antes[i], antes[i + 1], fila[i + 1], fila[i]]
            if all(LX0 < p[0] < LX1 and LZ0 < p[1] < LZ1 for p in q):
                cara('GN', LADERA, [P(*p) for p in q], uvs=[((p[0] - LX0) / (LX1 - LX0), 1 - (p[1] - LZ0) / (LZ1 - LZ0)) for p in q], hacia=ARRIBA)
            else:
                cara('GN', CAMPO, [P(*p) for p in q], hacia=ARRIBA, baldosa=14.0)
    antes = fila
suave('GN', LADERA); suave('GN', CAMPO)

alto_fila = [NIVEL + PODIO]
for i in range(FILAS):
    alto_fila.append(alto_fila[-1] + ALZA + (0.9 if i in (5, 10) else 0))                # dos pasillos entre los tres graderíos
ang = lambda i: i / N * 2 * math.pi
def vivas (i):
    """Cuántas filas quedan en pie en cada gajo: casi todas contra la ladera, menos y
    a mordiscos según se acerca al corte de la vía."""
    ciudad = max(0.0, math.sin(ang(i + 0.5)))
    return int(max(3, min(FILAS, round(7 + 9.5 * ciudad ** 0.55 + 5.0 * (fbm(i / 3.2, 4.4, 2) - 0.5)))))
VIVAS = [vivas(i) for i in range(N)]
VALE = [[so(*elipse(f / FILAS, ang(i)))[1] > O_CORTE for i in range(N)] for f in range(FILAS + 1)]
def viva (f, i):
    i %= N; j = (i + 1) % N
    return 0 <= f < VIVAS[i] and VALE[f][i] and VALE[f][j] and VALE[f + 1][i] and VALE[f + 1][j]
hacia_centro = lambda x, z: V((CX - x, -(CZ - z), 0))
roce = {}
def y_de (f, i):
    """Cada tramo de grada, a su altura: mil ochocientos años moviendo sillares."""
    clave = (f, (i % N) // 2)
    if clave not in roce:
        roce[clave] = random.uniform(-0.07, 0.05) - (0.42 if random.random() < 0.06 else 0)
    return alto_fila[f] + roce[clave]
# La arena.
anillos_ = [0.0, 0.35, 0.7, 1.0]
for a0, a1 in zip(anillos_, anillos_[1:]):
    for i in range(0, N, 2):
        p = lambda q, k: P(CX + B_ARENA * q * math.sin(ang(k)), CZ + A_ARENA * q * math.cos(ang(k)), NIVEL + 0.02)
        pts = [p(a0, i), p(a0, i + 2), p(a1, i + 2), p(a1, i)]
        cara('GN', ARENA_ANFI, pts[1:] if a0 == 0 else pts, hacia=ARRIBA, baldosa=4.0)
for i in range(N):
    j = (i + 1) % N
    (x0, z0), (x1, z1) = elipse(0, ang(i)), elipse(0, ang(j))
    if VALE[0][i] and VALE[0][j]:                                                       # el podio
        h = PODIO + 0.04 if viva(0, i) else PODIO * random.uniform(0.3, 0.75)
        u0 = i * 0.55
        cara('A', SILLAR, [P(x0, z0, NIVEL - 0.1), P(x1, z1, NIVEL - 0.1), P(x1, z1, NIVEL + h), P(x0, z0, NIVEL + h)],
             uvs=[(u0, 0), (u0 + 0.55, 0), (u0 + 0.55, 1), (u0, 1)], hacia=hacia_centro(x0, z0))
    for f in range(FILAS):
        if not viva(f, i):
            continue
        y, p00, p01 = y_de(f, i), elipse(f / FILAS, ang(i)), elipse(f / FILAS, ang(j))
        p10, p11 = elipse((f + 1) / FILAS, ang(i)), elipse((f + 1) / FILAS, ang(j))
        # Las filas bajas del lado de la ciudad están talladas en la propia roca.
        mat = ROCA if f < 5 and math.sin(ang(i)) > 0.45 else SILLAR
        cara('A', mat, [P(*p00, y), P(*p10, y), P(*p11, y), P(*p01, y)], hacia=ARRIBA, baldosa=2.6)
        sig = y_de(f + 1, i) if viva(f + 1, i) else None
        if sig is not None and sig > y:
            cara('A', mat, [P(*p10, y), P(*p11, y), P(*p11, sig), P(*p10, sig)], hacia=hacia_centro(*p10), baldosa=2.6)
        for k, (q0, q1) in ((i - 1, (p00, p10)), (i + 1, (p01, p11))):                       # el corte de la ruina, de lado
            abajo = y_de(f, k) if viva(f, k) else min(NIVEL, y - 1)
            if abajo < y - 0.01:
                t_ = ang(i if k < i else j)                                              # mirando hacia fuera de la ruina
                cara('A', ROMANO, [P(*q0, abajo), P(*q1, abajo), P(*q1, y), P(*q0, y)], hacia=V((B_FUERA * math.cos(t_), A_FUERA * math.sin(t_), 0)) * (-1 if k < i else 1), baldosa=3.0)
# De la última fila en pie al terreno: escombro y ladera, sin borde a regla. Los puntos son
# de los dos gajos que se tocan (el más bajo manda): cada uno con los suyos, quedaban aletas.
def corona (i):
    f = max([g for g in range(FILAS) if viva(g, i)], default=None)
    return None if f is None else ((f + 1) / FILAS, y_de(f, i))
CORONA = [corona(i) for i in range(N)]
def punto_falda (q, paso):
    q %= N
    c = [v for v in (CORONA[q], CORONA[q - 1]) if v]
    k0, y = max(v[0] for v in c), min(v[1] for v in c)                                  # el más ancho: hacia dentro, la cara colgaba y salía negra
    k1 = 1.24 if k0 > 0.9 else k0 + 0.24                                                # cae pronto: es un derrumbe, no una rampa
    x, z = elipse(k0 + (k1 - k0) * (paso + 0.1 * (vn(q * 1.7, paso * 13) - 0.5) * (paso < 1)), ang(q))
    s_, o_ = so(x, z)
    if o_ < O_CORTE + 0.4:                                                              # que no se vierta sobre la vía
        x, z = C(s_, O_CORTE + 0.4)
    ty = terreno(x, z)
    base = ty if paso == 1.0 else ty * paso ** 0.6 + y * (1 - paso ** 0.6)
    return P(x, z, base - 0.25 + 3.0 * (vn(q * 0.8, paso * 9) - 0.5) * (1 - paso) * min(1.0, paso * 4))
for i in range(N):
    if not CORONA[i]:
        continue
    k0, y = CORONA[i]
    prev = [P(*elipse(k0, ang(i)), y), P(*elipse(k0, ang(i + 1)), y)]
    for paso in (0.12, 0.3, 0.5, 0.75, 1.0):
        fila = [punto_falda(i, paso), punto_falda(i + 1, paso)]
        pts = [prev[0], prev[1], fila[1], fila[0]]
        fuera = ARRIBA if fila[0].z + fila[1].z >= prev[0].z + prev[1].z else -hacia_centro(*elipse(k0, ang(i + 0.5))).normalized() + V((0, 0, 0.5))
        if paso < 0.2:
            cara('A', ROCA, pts, hacia=fuera, baldosa=4.0)
        else:                                                                          # con la misma tierra de la ladera, en su sitio
            cara('A', LADERA, pts, uvs=[((p.x - LX0) / (LX1 - LX0), 1 - (-p.y - LZ0) / (LZ1 - LZ0)) for p in pts], hacia=fuera)
        prev = fila
# Entre dos gajos de distinta altura quedaba una rendija negra: su tapa.
for q in range(N):
    a_, b = CORONA[q], CORONA[q - 1]
    if a_ and b and a_ != b:
        alta = max(a_, b)
        sg = -1 if alta == a_ else 1
        x, z = elipse(alta[0], ang(q))
        cara('A', ROMANO, [P(x, z, alta[1]), P(x, z, min(a_[1], b[1]) - 2.0), punto_falda(q, 0.12)],
             hacia=V((B_FUERA * math.cos(ang(q)), A_FUERA * math.sin(ang(q)), 0)) * sg, baldosa=3.0)
# El corte de la vía: el muro de hormigón romano que quedó al aire, con la altura de la grada
# que había detrás y el canto roto.
def grada_en (x, z):
    """Qué altura tiene la ruina en un punto (None fuera de ella)."""
    if math.hypot((x - CX) / B_ARENA, (z - CZ) / A_ARENA) < 1:
        return NIVEL + 0.5
    lo, hi = 0.0, 1.3
    for _ in range(18):
        k = (lo + hi) / 2
        a_, b = A_ARENA + (A_FUERA - A_ARENA) * k, B_ARENA + (B_FUERA - B_ARENA) * k
        if math.hypot((x - CX) / b, (z - CZ) / a_) > 1: lo = k
        else: hi = k
    if lo >= 1:
        return None
    a_, b = A_ARENA + (A_FUERA - A_ARENA) * lo, B_ARENA + (B_FUERA - B_ARENA) * lo
    i = int((math.atan2((x - CX) / b, (z - CZ) / a_) % (2 * math.pi)) / (2 * math.pi) * N) % N
    f = int(lo * FILAS)
    return alto_fila[f] if f < VIVAS[i] else NIVEL + 1.2
antes = None
for s in np.arange(0.0, 150.0, 1.5):
    s = float(s)
    (x, z), (x2, z2) = C(s, O_CORTE + 0.15), C(s, O_CORTE + 2.2 + 0.8 * vn(s / 2.0, 4.0))
    h, h2 = grada_en(x, z), grada_en(x2, z2)
    if h is None or h2 is None:
        if antes:                                                                      # la punta, cerrada
            cara('A', ROMANO, list(antes), hacia=V((0, 1, 0)), baldosa=3.6)
        antes = None
        continue
    m_ = 0.9 * (vn(s / 2.3, 11.0) - 0.35) + 0.5 * (vn(s / 0.9, 3.0) - 0.5)
    fila = (P(x, z, NIVEL - 0.3), P(x, z, max(h, NIVEL + 0.6) + m_), P(x2, z2, max(h2, h, NIVEL + 0.6) + 0.3 + m_ * 0.6), P(x2, z2, NIVEL - 0.3))
    if antes:
        cara('A', ROMANO, [antes[0], fila[0], fila[1], antes[1]], hacia=al_mar(s), baldosa=3.6)
        cara('A', GASTADO, [antes[1], fila[1], fila[2], antes[2]], hacia=ARRIBA, baldosa=2.4)
        cara('A', ROMANO, [antes[2], fila[2], fila[3], antes[3]], hacia=-al_mar(s), baldosa=3.6)
    else:
        cara('A', ROMANO, list(fila), hacia=V((0, -1, 0)), baldosa=3.6)
    antes = fila
# Escaleras entre gradas, y las bocas de los pasillos.
for i in (6, 14, 22, 30, 38, 46, 53, 102, 109):
    for f in range(FILAS):
        if viva(f, i) and viva(f + 1, i):
            x, z = elipse((f + 0.72) / FILAS, ang(i) + 0.02)
            bloque('A', GASTADO, en(x, z, y_de(f, i) - 0.05, math.atan2(-(CZ - z), CX - x)), (0.8, 1.15, 0.48), baldosa=1.4)
for i in (10, 18, 26, 34, 42, 50, 106):
    for f in (5, 10):
        if viva(f + 1, i):
            p0, p1 = elipse((f + 0.98) / FILAS, ang(i) + 0.012), elipse((f + 0.98) / FILAS, ang(i + 1) - 0.012)
            y = y_de(f, i)
            q = lambda u, h: P(p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u, y + h)
            cara('A', OSCURO, [q(0, 0), q(1, 0), q(1, 1.0), q(0.8, 1.38), q(0.5, 1.52), q(0.2, 1.38), q(0, 1.0)], hacia=hacia_centro(*p0))

# Las fosas en cruz, con su brocal.
FOSA = material('fosa', color=(0.05, 0.04, 0.03), rug=1.0)
rect('GN', FOSA, CX - 1.4, CX + 1.4, CZ - 23, CZ + 23, NIVEL + 0.05, 3.0)
rect('GN', FOSA, CX - 14, CX + 14, CZ - 1.4, CZ + 1.4, NIVEL + 0.06, 3.0)
for q in (-1, 1):
    for k in range(22):
        bloque('A', GASTADO, en(CX + q * 1.6, CZ - 22 + k * 2.08, NIVEL, random.uniform(-0.04, 0.04)), (0.5, 1.95, random.uniform(0.2, 0.42)), baldosa=1.5)
    for k in range(13):
        if abs(-12.6 + k * 2.1) > 2.4:
            bloque('A', GASTADO, en(CX - 12.6 + k * 2.1, CZ + q * 1.6, NIVEL, 1.57 + random.uniform(-0.04, 0.04)), (0.5, 1.95, random.uniform(0.2, 0.42)), baldosa=1.5)
# Santa Maria del Miracle: la iglesia románica en ruinas, en medio de la arena.
def muro_roto (x0, z0, x1, z1, alto, grueso=0.95, semilla=0.0):
    """Un lienzo de muro con la rasante rota, en curva y no en escalera."""
    largo = math.hypot(x1 - x0, z1 - z0)
    n = max(2, int(largo / 0.9))
    ux, uz = (x1 - x0) / largo, (z1 - z0) / largo
    nx, nz = -uz * grueso / 2, ux * grueso / 2
    h = [alto * (0.42 + 0.75 * fbm(i * 0.42 + semilla * 7.7, semilla, 2)) for i in range(n + 1)]
    for i in range(n):
        a_, b = largo * i / n, largo * (i + 1) / n
        pa, pb = (x0 + ux * a_, z0 + uz * a_), (x0 + ux * b, z0 + uz * b)
        for q in (-1, 1):
            cara('A', SILLAR, [P(pa[0] + q * nx, pa[1] + q * nz, NIVEL - 0.1), P(pb[0] + q * nx, pb[1] + q * nz, NIVEL - 0.1), P(pb[0] + q * nx, pb[1] + q * nz, NIVEL + h[i + 1]), P(pa[0] + q * nx, pa[1] + q * nz, NIVEL + h[i])],
                 uvs=[(a_ / 2.6, 0), (b / 2.6, 0), (b / 2.6, h[i + 1] / 2.6), (a_ / 2.6, h[i] / 2.6)], hacia=V((nx * q, -nz * q, 0)))
        cara('A', GASTADO, [P(pa[0] - nx, pa[1] - nz, NIVEL + h[i]), P(pb[0] - nx, pb[1] - nz, NIVEL + h[i + 1]), P(pb[0] + nx, pb[1] + nz, NIVEL + h[i + 1]), P(pa[0] + nx, pa[1] + nz, NIVEL + h[i])], hacia=ARRIBA, baldosa=1.6)
    for k, (px, pz) in ((0, (x0, z0)), (n, (x1, z1))):
        cara('A', SILLAR, [P(px - nx, pz - nz, NIVEL - 0.1), P(px + nx, pz + nz, NIVEL - 0.1), P(px + nx, pz + nz, NIVEL + h[k]), P(px - nx, pz - nz, NIVEL + h[k])], hacia=V((ux, -uz, 0)) * (1 if k else -1), baldosa=2.6)
IX = CX - 2.0
for k, (x0, z0, x1, z1, h) in enumerate(((-12, 4.6, 8, 4.6, 5.6), (-12, -4.6, 8, -4.6, 5.0), (-12, 4.6, -12, 1.4, 3.6), (-12, -1.4, -12, -4.6, 4.4),
                                         (3, 4.6, 3, 10.5, 5.0), (8, 4.6, 8, 10.5, 4.6), (3, 10.5, 8, 10.5, 5.2), (3, -4.6, 3, -10.5, 4.6), (8, -4.6, 8, -10.5, 5.4), (3, -10.5, 8, -10.5, 4.2),
                                         (8, 3.2, 14.4, 3.2, 7.4), (8, -3.2, 14.4, -3.2, 7.0), (14.4, -3.2, 14.4, 3.2, 7.8))):
    muro_roto(IX + x0, CZ + z0, IX + x1, CZ + z1, h, semilla=k + 1.0)
for _ in range(60):                                                                    # sillares caídos por la arena
    an, d = random.random() * 6.28, random.uniform(0.35, 0.95)
    x, z = CX + B_ARENA * d * math.sin(an), CZ + A_ARENA * d * math.cos(an)
    bloque('A', random.choice((SILLAR, GASTADO)), en(x, z, NIVEL - 0.15, random.random() * 6, (random.uniform(-0.2, 0.2), random.uniform(-0.2, 0.2))), (random.uniform(0.5, 1.3), random.uniform(0.5, 0.9), random.uniform(0.35, 0.8)), mella=0.15)

# --- la vegetación de la ladera -----------------------------------------------------
def libre_l (x, z, margen=1.16):
    return radio(x, z) > margen
for s, o, t in ((7, 12.4, 1.0), (136, 14, 1.2), (146, 11.6, 1.0), (158, 16, 1.2)):           # los que asoman por encima del muro
    x, z = C(s, o); pino_rico('EV', x, z, terreno(x, z), t)
n = intentos = 0
while n < 120 and intentos < 4000:
    intentos += 1
    s, o = random.uniform(-260, 290), 12 + 74 * random.random() ** 0.8
    x, z = C(s, o)
    if not libre_l(x, z) or vn(x / 22, z / 22) < 0.36:                                     # a bosquetes, no repartidos
        continue
    cerca = -20 < s < 170 and o < 40
    pino_rico('EV' if cerca else 'T', x, z, terreno(x, z), random.uniform(0.75, 1.35), 2 if cerca else 1)
    n += 1
for k in range(22):                                                                     # la corona de pinos de detrás de las gradas
    an, r = random.uniform(0.35, 2.8), random.uniform(1.2, 1.5)
    x, z = CX + B_FUERA * r * math.sin(an), CZ + A_FUERA * r * math.cos(an)
    if so(x, z)[1] < 88:
        pino_rico('T', x, z, terreno(x, z), random.uniform(0.8, 1.25), 1)
for _ in range(26):
    x, z = C(random.uniform(-200, 260), random.uniform(24, 84))
    if libre_l(x, z):
        cipres('T', CIPRES, x, z, random.uniform(0.7, 1.15), terreno(x, z))
for _ in range(560):
    s, o = random.uniform(-230, 270), 10.6 + 76 * random.random() ** 1.4
    x, z = C(s, o)
    if libre_l(x, z, 1.1):
        mata('EV' if -15 < s < 165 and o < 26 else 'T', x, z, terreno(x, z), random.uniform(0.5, 1.7), MATAS if random.random() < 0.86 else FLOR, 2 if -15 < s < 165 and o < 20 else 1)
for s in np.arange(-14, 150, 5.3):                                                       # la buganvilla y la hiedra que cuelgan del muro
    s = float(s) + random.uniform(-1.8, 1.8)
    if vn(s / 9.0, 7.7) > 0.4:
        mat = random.choice((FLOR[0], MATAS[0], MATAS[3], MATAS[0]))
        for k in range(random.randint(3, 6)):
            x, z = C(s + random.uniform(-1.6, 1.6), O_MURO - 0.05)
            h, r1, r2 = random.uniform(1.6, 4.5), random.uniform(0.35, 0.8), random.uniform(0.3, 0.65)
            copa('EV', mat, x, z, h, r1, r2, sub=1, baila=0.2); fleco('EV', mat, x, z, h, r1, r2, 14, 0.34)
for _ in range(30):
    x, z = C(random.uniform(-10, 160), random.uniform(10.3, 13.5))
    if libre_l(x, z, 1.02):
        agave('EV', x, z, terreno(x, z), random.uniform(0.6, 1.2))

# ==================================================================================
# 6. COMPROBAR EL PASO
# ==================================================================================
comprobar_paso(('GN', 'EV', 'EP', 'A'), z_lejos=-62.0)

# ==================================================================================
# 7. LA CIUDAD, LA PUNTA DEL MIRACLE Y EL PUERTO
# ==================================================================================
def calle (o0, o1, s0, s1, mat, alza):
    alto = lambda s: max(terreno(*C(s, o), s, o) for o in (o0, (o0 + o1) / 2, o1)) + alza
    cinta('T', mat, np.arange(s0, s1, 5.0), o0, alto, o1, alto, baldosa=8.0)
calle(96.0, 105.0, -200, 260, ASFALTO, 0.4)                                              # la Via Augusta y el paseo de las Palmeras
for s in np.arange(-190, 250, 9.5):
    s = float(s)
    x, z = C(s + random.uniform(-1, 1), 94.0)
    palma_rica('T', x, z, terreno(x, z), random.uniform(6, 9), random.uniform(0, 6.28), 0.6, 8)
    if random.random() < 0.4:
        x, z = C(s, random.choice((98.5, 102.5)))
        coche('T', TELAS + [BLANCO], HIERRO, x, z, rumbo(s), terreno(x, z) + 0.6)
# El Balcó del Mediterrani: la terraza con su barandilla, de cara al mar.
B0, B1, OB = 150.0, 214.0, 84.0
Y_B = max(terreno(*C(s, OB + 8)) for s in (B0, (B0 + B1) / 2, B1)) + 0.4
ss = [float(v) for v in np.arange(B0, B1 + 1, 8.0)]
cinta('T', GASTADO, ss, OB, Y_B, OB + 13, Y_B, baldosa=5.0)
cinta('T', SILLAR, ss, OB - 0.6, Y_B - 12, OB, Y_B, hacia=al_mar, baldosa=4.0)
for y in (0.5, 1.1):
    for a_, b in zip(ss, ss[1:]):
        barra('T', HIERRO, P(*C(a_, OB + 0.2), Y_B + y), P(*C(b, OB + 0.2), Y_B + y), 0.08)
for s in np.arange(B0, B1, 1.6):
    barra('T', HIERRO, P(*C(float(s), OB + 0.2), Y_B), P(*C(float(s), OB + 0.2), Y_B + 1.1), 0.06)
def casa_en (s, o, frente, fondo, alto, mat):
    """Una casa con su giro: la planta sigue la costa y cada una se tuerce un poco."""
    x, z = C(s, o)
    y = terreno(x, z, s, o)
    g = random.uniform(-0.05, 0.05)
    planta = [C(s + ds, o + do + ds * g) for ds, do in ((-frente / 2, 0), (frente / 2, 0), (frente / 2, fondo), (-frente / 2, fondo))]
    a_teja = alto < 14 and random.random() < 0.72
    prisma('T', mat, planta, y - 4.0, y + alto, techo=TEJA if a_teja else AZOTEA, baldosa=12.0)
    if a_teja:                                                              # el tejado a dos aguas, con su alero
        (ax, az), (bx, bz), (cx_, cz_), (dx, dz) = planta
        sal = lambda p, q, k: (p[0] + (p[0] - q[0]) * k, p[1] + (p[1] - q[1]) * k)
        a1, b1, c1, d1 = sal(planta[0], planta[3], 0.05), sal(planta[1], planta[2], 0.05), sal(planta[2], planta[1], 0.05), sal(planta[3], planta[0], 0.05)
        m0, m1 = ((ax + dx) / 2, (az + dz) / 2), ((bx + cx_) / 2, (bz + cz_) / 2)
        h = random.uniform(1.9, 2.7)
        fuera = V((ax - dx, -(az - dz), 0)).normalized()
        for (p, q), sg in (((a1, b1), 1), ((d1, c1), -1)):
            cara('T', TEJA, [P(*p, y + alto - 0.1), P(*q, y + alto - 0.1), P(*m1, y + alto + h), P(*m0, y + alto + h)], hacia=fuera * sg + V((0, 0, 1)), baldosa=5.0)
        for p, q, m_, sg in ((planta[0], planta[3], m0, -1), (planta[1], planta[2], m1, 1)):
            cara('T', mat, [P(*p, y + alto), P(*q, y + alto), P(*m_, y + alto + h - 0.1)], hacia=V((bx - ax, -(bz - az), 0)) * sg, baldosa=12.0)
    elif random.random() < 0.6:
        cx_, cz_ = C(s + random.uniform(-0.2, 0.2) * frente, o + fondo * 0.6)
        caja('T', BLANCO, cx_ - 1.6, cx_ + 1.6, cz_ - 1.6, cz_ + 1.6, y + alto, y + alto + 2.6)
for fila_, o in enumerate((112, 134, 158, 184, 212, 246, 284, 330, 390)):
    s = -250.0 + random.uniform(0, 10)
    while s < 300:
        f = random.uniform(6.5, 13.5) * (1 + fila_ * 0.09)
        if not (fila_ < 2 and 52 < s < 128) and not (fila_ in (3, 4, 5) and -8 < s < 62) and random.random() < 0.93:
            casa_en(s + f / 2, o + random.uniform(-2, 2), f - 0.4, random.uniform(12, 17), random.choice((6, 9, 9, 12, 12, 12, 15, 18)) + random.uniform(-0.9, 0.9), random.choice(FACHADAS + [MODERNA]))
        s += f + (random.uniform(6, 9) if random.random() < 0.2 else random.uniform(0.0, 1.2))
# El hotel en media luna, encima del anfiteatro.
hx, hz = C(90.0, 150.0)
hy = terreno(hx, hz)
g0 = math.atan2(CZ - hz, CX - hx)
for i in range(14):
    a0, a1 = g0 - 1.3 + 2.6 * i / 14, g0 - 1.3 + 2.6 * (i + 1) / 14
    q = lambda r, an, y: P(hx + r * math.cos(an), hz + r * math.sin(an), y)
    u0, u1 = i * 0.46, (i + 1) * 0.46
    for r, sg in ((34.0, 1), (20.0, -1)):
        cara('T', HOTEL, [q(r, a0, hy - 6), q(r, a1, hy - 6), q(r, a1, hy + 24), q(r, a0, hy + 24)], uvs=[(u0, 0), (u1, 0), (u1, 2.5), (u0, 2.5)], hacia=V((math.cos(a0), -math.sin(a0), 0)) * sg)
    cara('T', AZOTEA, [q(20, a0, hy + 24), q(34, a0, hy + 24), q(34, a1, hy + 24), q(20, a1, hy + 24)], hacia=ARRIBA, baldosa=8.0)
# Los pisos de color tierra con tejado rojizo, junto al anfiteatro.
px, pz = C(-22.0, 48.0); py = terreno(px, pz)
caja('T', MODERNA, px - 9, px + 9, pz - 15, pz + 15, py - 5, py + 18, techo=TEJA)
caja('T', TEJA, px - 9.8, px + 9.8, pz - 15.8, pz + 15.8, py + 18, py + 18.7)
# La catedral, en lo alto de la Part Alta.
kx, kz = C(27.0, 232.0); ky = terreno(kx, kz) - 2
caja('T', SILLAR, kx - 30, kx + 34, kz - 9, kz + 9, ky, ky + 24, techo=TEJA, baldosa=6.0)
caja('T', SILLAR, kx + 2, kx + 18, kz - 22, kz + 22, ky, ky + 24, techo=TEJA, baldosa=6.0)
torno('T', SILLAR, en(kx + 10, kz, ky + 24), [(8.6, 0), (8.6, 9), (8.2, 9.4), (0.6, 13.0), (0.0, 13.4)], lados=8, u_rep=6, v_m=6.0, tapas=(False, False))
torno('T', SILLAR, en(kx + 22, kz + 14, ky + 4), [(5.6, 0), (5.6, 26), (4.4, 26.4), (4.4, 36), (0.0, 40)], lados=8, u_rep=5, v_m=6.0, tapas=(False, False))
torno('T', OSCURO, en(kx - 30.1, kz, ky + 15, 0, (0, math.pi / 2)), [(4.2, -0.15), (4.2, 0.3)], lados=16)

# La Punta del Miracle: la lengua de roca con sus pinos, a la espalda de la tropa.
def punta (u, v):
    """u: de tierra (0) al mar (1); v: de un lado a otro (-1 a 1)."""
    x, z = -92 - 210 * u, 318 - 8 * math.sin(u * 4) + v * (46 - 22 * u)
    h = 13.5 * (1 - 0.42 * u) * (1 - abs(v) ** 5) * (1 - u ** 9) + 3.5 * (fbm(x / 13, z / 13) - 0.5)
    return x, z, (h if abs(v) < 0.99 and u < 0.995 else -2.0)
NU, NV = 34, 14
gp = [[punta(i / NU, -1 + 2 * j / NV) for j in range(NV + 1)] for i in range(NU + 1)]
MONTE_BAJO = material('monte-bajo', de_polyhaven('sparse_grass', 256, 0x7d8a50, 0.8), rug=1.0)
for i in range(NU):
    for j in range(NV):
        q = [gp[i][j], gp[i + 1][j], gp[i + 1][j + 1], gp[i][j + 1]]
        bajo, alto = min(p[2] for p in q), max(p[2] for p in q)
        cara('T', MONTE_BAJO if alto - bajo < 3.4 and bajo > 4 else ROCA, [P(*p) for p in q], hacia=ARRIBA, baldosa=9.0)
for _ in range(95):
    x, z, y = punta(random.uniform(0.0, 0.8), random.uniform(-0.7, 0.7)); pino_rico('T', x, z, y - 0.3, random.uniform(0.8, 1.3), 1)
for k in range(6):                                                                      # las palmeras de la punta: salen en todas las fotos
    x, z, y = punta(0.84 + k * 0.013, -0.2 + 0.1 * k); palma_rica('T', x, z, y, random.uniform(7, 9), 0.0, 0.5, 8)
x, z, y = punta(0.55, 0.1)                                                                # el fortín de la Reina
caja('T', SILLAR, x - 13, x + 13, z - 10, z + 10, y - 3, y + 6, baldosa=6.0); caja('T', SILLAR, x - 7, x + 5, z - 5, z + 5, y + 6, y + 10, techo=TEJA, baldosa=6.0)

# El puerto, al fondo: el dique, las grúas, los silos, los barcos y el faro.
def caja_g (mat, x, z, y0, y1, w, d, g, baldosa=6.0):
    c_, s_ = math.cos(g), math.sin(g)
    prisma('T', mat, [(x + a_ * c_ - b * s_, z + a_ * s_ + b * c_) for a_, b in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))], y0, y1, baldosa=baldosa)
HORMI = material('hormigon', de_polyhaven('concrete_floor_worn_001', 256, 0xa9a397, 0.7), rug=1.0)
DIQUE = lambda x: -372 + (x + 110) * -0.12                                             # la z de su eje, según se va mar adentro (x negativa)
DG = math.atan(-0.12)
caja_g(HORMI, -250, DIQUE(-250) - 18, -2, 2.4, 330, 54, DG)
caja_g(HORMI, -490, DIQUE(-490), -2, 3.4, 220, 12, DG)
for k in range(170):                                                                    # la escollera, por fuera
    x = -96 - 500 * random.random()
    roca('T', ESCOLLERA, x, DIQUE(x) + (11 if x > -410 else 7) + random.uniform(-2.4, 2.4), 0.0, random.uniform(1.6, 3.0))
GRUA = material('grua', color=(0.08, 0.2, 0.34), rug=0.6)
for x in (-150, -205, -262, -330):
    z = DIQUE(x) - 8
    for dx in (-8, 8):
        for dz in (-7, 7):
            barra('T', GRUA, P(x + dx, z + dz, 2), P(x + dx * 0.8, z + dz, 32), 1.4)
    barra('T', GRUA, P(x - 8, z, 32), P(x + 8, z, 32), 2.4)
    barra('T', GRUA, P(x, z - 20, 33), P(x + 4, z + 38, 33 + random.choice((0, 0, 26))), 2.2)
    barra('T', GRUA, P(x, z, 33), P(x, z - 4, 47), 1.2)
    cubo('T', BLANCO, P(x, z - 9, 34.5), (6, 8, 5))
for k in range(9):                                                                       # los silos blancos
    x = -104 - k * 8.4
    torno('T', BLANCO, en(x, DIQUE(x) - 34, 2), [(4.1, 0), (4.1, 27 + (k % 3) * 2), (0.0, 30 + (k % 3) * 2)], lados=10, tapas=(False, False))
for k in range(70):
    mat = material(f'contenedor-{k % 5}', color=[(0.4, 0.06, 0.04), (0.04, 0.14, 0.34), (0.08, 0.26, 0.1), (0.55, 0.32, 0.04), (0.3, 0.3, 0.3)][k % 5], rug=0.8)
    x = random.uniform(-400, -190)
    caja_g(mat, x, DIQUE(x) - 22 - random.choice((0, 4, 8)), 2.4, 2.4 + 2.6 * random.randint(1, 4), 12, 2.5, DG)
def barco (x, z, largo, g, casco, alto=7.0):
    c_, s_ = math.cos(g), math.sin(g)
    f = lambda a_, b: (x + a_ * c_ - b * s_, z + a_ * s_ + b * c_)
    w = largo * 0.075
    prisma('T', casco, [f(-largo / 2, -w), f(largo * 0.36, -w), f(largo / 2, 0), f(largo * 0.36, w), f(-largo / 2, w)], -1.5, alto, baldosa=10.0)
    caja_g(BLANCO, *f(-largo * 0.38, 0), alto, alto + 13, largo * 0.1, w * 1.8, g)
    for k in range(5):
        caja_g(random.choice((ROJO, AZUL, TELAS[2])), *f(-largo * 0.22 + k * largo * 0.12, 0), alto, alto + random.choice((3, 5, 8)), largo * 0.1, w * 1.6, g)
barco(-300, DIQUE(-300) + 30, 120, DG, AZUL)
barco(-760, -60, 170, 0.5, QUEMADO, 10); barco(-980, -420, 190, -0.3, ROJO, 10); barco(-900, 380, 150, 0.2, AZUL, 9)    # los que esperan fondeados
def velero (x, z, g, tam=1.0):
    c_, s_ = math.cos(g), math.sin(g)
    f = lambda a_, b: (x + (a_ * c_ - b * s_) * tam, z + (a_ * s_ + b * c_) * tam)
    prisma('T', BLANCO, [f(-4, -1.2), f(2, -1.3), f(5, 0), f(2, 1.3), f(-4, 1.2)], -0.8, 0.9)
    tope = P(*f(0.6, 0), 11 * tam)
    barra('T', BLANCO, P(*f(0.6, 0), 0), tope, 0.14)
    for sg in (1, -1):
        cara('T', TELAS[2], [P(*f(0.4, 0), 1.6), P(*f(-3.6, 0.5), 1.8), tope], hacia=V((s_ * sg, c_ * sg, 0)))
        cara('T', TELAS[2], [P(*f(4.6, 0), 1.2), P(*f(1.0, -0.6), 1.6), tope - V((0, 0, 2 * tam))], hacia=V((s_ * sg, c_ * sg, 0)))
for x, z, g in ((-150, -150, 0.4), (-210, -40, 2.2), (-120, 90, 1.0), (-330, -210, 0.2), (-96, -235, 2.6), (-260, 170, 0.8)):
    velero(x, z, g, random.uniform(0.8, 1.2))
    H.flota(x, z, 8)
torno('T', BLANCO, en(-594, DIQUE(-594), 2), [(4, 0), (2.6, 18), (3.4, 18.2), (3.4, 19), (1.6, 19), (1.6, 22), (0, 24)], lados=10, tapas=(False, False))
# El llano pasado el puerto, la costa que sigue y los montes de Prades.
cara('CP', material('llano', color=(0.3, 0.32, 0.22), rug=1.0), [P(-100, -380, -0.1), P(1500, -300, -0.1), P(1500, -1900, -0.1), P(-620, -1700, -0.1)], hacia=ARRIBA)
cara('CP', material('llano-e', color=(0.36, 0.4, 0.3), rug=1.0), [P(-20, 3300, -2.2), P(3300, 3300, -2.2), P(3300, -3300, -2.2), P(-20, -400, -2.2)], hacia=ARRIBA)
sierra('T', MONTE_L, 1900, 900, 1200, -1700, 620, 190, y0=-3.0, n=24)
sierra('T', MONTE_L, 700, -1300, -700, -1900, 420, 150, y0=-3.0, n=24)
sierra('T', MONTE_L, 1100, 900, -300, 1500, 360, 130, y0=-3.0, n=22)
cupula('CP', CIELO, 3100.0, 0.0, -60.0)

# ==================================================================================
# 8. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'GN': ('luzG-suelo', 'planta', 'luzG'),
        'A': ('luzA', 'atlas', 'luzA'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'RO': ('planoR', 'plano', None),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-tarragona', ['GN', 'A', 'EV', 'EP', 'RO']), ('lugar-tarragona-ciudad', ['T', 'CP'])],
    # La mañana sobre el mar: sol bajo y dorado, cielo flojo (si no, el azul se come la arena).
    sol_hacia=SOL, sol_color=(1.0, 0.86, 0.64), sol_fuerza=7.6, sol_ancho=1.6, cielo_fuerza=0.13, cielo_altura=40, cielo_giro=120,
    escala=0.62, satura=0.9, no_alumbran=('CP', 'RO'), suaves=('monte-lejos', 'roca', 'escollera'), fundir=True)
