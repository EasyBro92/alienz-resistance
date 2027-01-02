# Agra: los jardines del Taj Mahal, al amanecer (09/10/2026).
#   blender -b -P herramientas/blender/lugar_agra.py              (entero)
#   blender -b -P herramientas/blender/lugar_agra.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_agra.py -- --reusar  (retocar la luz)
#
# La misión era Delhi; Isidro eligió para ella el TAJ MAHAL (que está en Agra: la
# misión cambia de nombre), los alienz SALEN DEL MAUSOLEO, al AMANECER con bruma
# rosada y con llegada larga.
#
# Cómo está puesto. Se mira al mausoleo desde el jardín, por el eje del canal:
#   · EL TAJ VA A SU TAMAÑO (11/12: 73 m hasta el remate, zócalo de 95 × 95 y
#     6,7 de alto, alminares de 40). Iba a 0,17 y luego a 0,35; Isidro: «hay
#     mapas que no son muy fieles a la vida real… intenta que sea idéntico a la
#     realidad». Jugando se ve el zócalo y el gran arco; entero, en la llegada.
#     El zócalo va centrado bajo el mausoleo (antes el cuerpo crecía desde su
#     fachada y quedaba adelantado), y detrás, pegado, el Yamuna.
#     Rehecho el 02/01/2027: los arcos eran manchas marrones pintadas, había
#     pináculos flotando y lunares verdes en la puerta. Ahora cada nicho está
#     HUNDIDO en la pared (`pared`), con su celosía, los versos en mármol negro
#     alrededor de la portada, la cúpula lisa de sillares y los alminares con su
#     junta oscura. Medidas de verdad, ya sin `crecer`.
#   · Está sobre su zócalo de mármol (6,7 m). Los alienz nacen dentro, a oscuras,
#     salen por la puerta del gran arco, cruzan el zócalo y bajan una escalinata
#     de 22 m: `hueco` con el suelo LEVANTADO (como el Partenón) y `entrada` con
#     `abanico` en la misión.
#   · El canal del eje, CON AGUA y sus surtidores, como el de verdad (antes era
#     una vena de resina). A los lados, los paseos de arenisca roja, el césped y
#     las hileras de cipreses.
#   · EL SOL VA CASI A LA ESPALDA: de verdad sale por la derecha (el este), pero
#     con el sol tan bajo los cipreses de ese lado tapaban tres carriles de sombra.
#   · Solo en el vuelo: la gran puerta de arenisca a la espalda, la mezquita y su
#     gemela a los lados, el recinto, el Yamuna detrás y Agra.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from mathutils.geometry import tessellate_polygon
from vida import Plano, Huellas, mt, copudo, cipres_rico, mata, sacos, cajas, farol, arbusto
from plano_real import terreno_plano

SOL = (0.18, 0.32, 0.9)                  # recién salido: bajo, a la espalda y un punto a la derecha
iniciar('agra', 2917, eje=(0.0, -80.0), encendidas=0.0, reflejo=(0.3, 0.2, 0.2))

Z_ESC, Z_ZOC = -66.0, -88.0              # donde empieza la escalinata y donde llega arriba (el canto del zócalo)
Y_ZOC = 6.7                              # el zócalo de mármol, a su altura
MZ = 47.5                                # medio zócalo (95 m de lado)
ZC = Z_ZOC - MZ                          # su centro, y el del mausoleo
MB, LC, HB = 28.1, 20.0, 30.2            # medio cuerpo, media cara sin los chaflanes y su alto
PQ, HP_ = 10.5, 33.6                     # la portada: media anchura y alto
I_MED, I_ARR, I_CLAVE, I_PROF, I_ESTR = 7.2, 17.5, 26.0, 5.5, 0.74      # el gran arco, hundido
D_MED, D_ALTO = 3.2, 9.5                 # y la puerta de dentro, por donde salen
WL, N_MED = LC - PQ, 3.1                 # los lienzos de los lados y sus nichos (pie, arranque, clave, recuadro)
N_ARCOS = ((1.0, 8.6, 12.2, 14.0), (16.0, 22.6, 25.8, 27.4))
BASE = (12.6, -44.0)

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -9.2, 9.2, -61.6, 12.4
Z_TERRAZA = -64.0                                                                  # de aquí al río, la terraza de arenisca
# La arboleda que se ve jugando, decidida antes que el suelo: al pie de cada árbol se pinta su hojarasca.
ARBOLES = []
while len(ARBOLES) < 46:
    x, z = random.choice((-1, 1)) * random.uniform(13.5, 40.0), random.uniform(-60.0, 10.0)
    if abs(z + 20.0) < 5.5 or math.hypot(x - BASE[0], z - BASE[1]) < 9.5 or any(math.hypot(x - a, z - b) < 5.2 for a, b in ARBOLES): continue
    ARBOLES.append((x, z))
SOMBRAS = ARBOLES
def arco_px (a, cx, y_pie, y_arr, y_clave, medio, color):
    """Pinta un arco apuntado (en píxeles; y hacia abajo): del pie al arranque recto, y de ahí a la clave."""
    Hh, W = a.shape[:2]
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    t = np.clip((y_arr - yy) / max(1.0, y_arr - y_clave), 0, 1)
    ancho = medio * np.sqrt(np.clip(1 - t ** 1.7, 0, 1))
    m = (np.abs(xx - cx) < ancho) & (yy <= y_pie) & (yy >= y_clave)
    a[m] = color if not callable(color) else color(yy)[m]
    return m

def tex_pista ():
    """El eje del jardín: el canal con su brocal de mármol, los dos paseos de arenisca
    con las estrellas de ocho puntas perfiladas en mármol, y el borde del césped."""
    p = Plano(768, 3072, PX0, PX1, PZ0, PZ1, 256)
    jardin(p)
    d = np.abs(p.mx)
    agua = (1.0 - d) * p.kx
    vena = p.nb(5.0, 0.8)
    p.pinta(agua, np.stack([0.38 + 0.1 * vena, 0.5 + 0.09 * vena, 0.58 + 0.08 * vena], axis=-1))
    p.a *= (1 - 0.4 * np.clip(1 - np.abs(d - 0.97) / 0.07, 0, 1))[..., None]            # la sombra del brocal
    s = np.hypot(d, ((p.mz + 2.0) % 4.0 - 2.0))                                          # los surtidores, con su salpicadura
    p.pinta((0.5 - s) * 1.1, (0.74, 0.82, 0.86)); p.pinta((0.1 - s) * 20, (0.6, 0.55, 0.48))
    q = Huellas(p.a, PX0, PX1, PZ0, PZ1)
    for x, z, r_ in ((3.6, -15.0, 1.5), (-3.8, -34.0, 1.6), (4.0, -52.0, 1.4)): q.quemado(x, z, r_)
    for _ in range(46):
        x = random.choice((-1, 1)) * random.uniform(1.6, 5.2)
        q.mancha(x, random.uniform(PZ0, PZ1), random.uniform(0.3, 1.0), random.uniform(0.82, 0.94), random.uniform(0.6, 1.4))
    q.pisadas(40, -5.0, 5.0)
    return p.guardar('pista', 90)
def jardin (p):
    """Todo el suelo del jardín, en metros: vale para la pista y para lo de alrededor."""
    d, r = np.abs(p.mx), random.Random(5)
    p.a = p.hierba(0x7f9e4c, 0x9aa058)
    p.a *= (0.94 + 0.1 * (np.floor(p.mx / 2.4) % 2))[..., None]                          # las pasadas de la segadora
    roja, clara, marmol = p.foto('stone_pavers', 0xc98a6a, 0.5), p.foto('stone_pavers', 0xdcae8c, 0.5), p.foto('marble_01', 0xeae2d6, 0.25)
    f, c = np.floor(p.mz / 0.6), np.floor(p.mx / 0.9 + (np.floor(p.mz / 0.6) % 2) * 0.5)
    roja = roja * (0.86 + 0.24 * ((np.sin(f * 12.9898 + c * 78.233) * 43758.5453) % 1.0))[..., None]
    roja = roja * (1 - 0.3 * ((p.mz % 0.6 < 0.035) | ((p.mx + (f % 2) * 0.45) % 0.9 < 0.035)))[..., None]
    def solado (donde, mx, mz, paso):
        """Arenisca con estrellas de ocho puntas (dos cuadrados girados) perfiladas en mármol."""
        u, v = (mx + paso / 2) % paso - paso / 2, (mz + paso / 2) % paso - paso / 2
        e = np.minimum(np.maximum(np.abs(u), np.abs(v)), (np.abs(u) + np.abs(v)) / math.sqrt(2)) - paso * 0.27
        p.pinta(donde, roja); p.pinta(np.minimum(donde, -e * 20), clara)
        p.pinta(np.minimum(donde, (0.045 - np.abs(e)) * p.kx), marmol)
        p.pinta(np.minimum(donde, (0.03 - np.minimum(np.abs(np.abs(u) - paso / 2), np.abs(np.abs(v) - paso / 2))) * p.kx), marmol)
    cerca = (p.mz > Z_TERRAZA) & (p.mz < 54.0)
    for z in (-20.0, 60.0): solado(np.minimum((3.0 - np.abs(p.mz - z)) * p.kz, (d - 5.5) * p.kx), p.mx, p.mz - z, 2.0)
    solado((3.0 - np.abs(d - 75.0)) * p.kx * cerca, p.mx - 75.0, p.mz, 2.0)
    # Los arriates de los cipreses: tierra, ribete de flores y estrellas de boj.
    lecho = np.minimum((1.35 - np.abs(d - 8.4)) * p.kx, (np.abs(p.mz + 20.0) - 3.6) * p.kz) * (p.mz > Z_TERRAZA + 1.0)
    p.pinta(lecho + 2, (0.6, 0.42, 0.32)); p.pinta(lecho, p.foto('dirt_floor', 0x8a6a4c, 0.7))
    flor = np.minimum(lecho, (p.nb(0.22) - 0.64) * 16)
    tono = np.floor(p.nb(1.1) * 7.3) % 3                                                 # las flores, mezcladas a corros
    for k, col in enumerate(((0.8, 0.16, 0.14), (0.9, 0.62, 0.1), (0.86, 0.5, 0.62))): p.pinta(flor * (tono == k), col)
    p.pinta(np.minimum(lecho, (p.nb(0.5) - 0.62) * 12), (0.16, 0.26, 0.09))
    solado(np.minimum((5.4 - d) * p.kx, (p.mz - Z_TERRAZA) * p.kz + 1), p.mx, p.mz, 2.0)
    solado((Z_TERRAZA - p.mz) * p.kz, p.mx, p.mz, 3.2)                                   # la terraza, al pie del zócalo
    for a_ in (1.2, 5.55): p.pinta((0.2 - np.abs(d - a_)) * p.kx * ((p.mz > Z_TERRAZA) | (a_ > 2)), marmol * (1 - 0.3 * (p.mz % 1.6 < 0.05))[..., None])
    p.a *= (0.86 + 0.24 * p.nb(6.0))[..., None] * (0.94 + 0.1 * p.nb(1.3))[..., None]
    q = Huellas(p.a, *p.zona)
    for x, z in SOMBRAS: q.mancha(x, z, 2.6, 0.72, 1.0)                                  # la hojarasca húmeda al pie de los árboles
    q.motas(int((p.zona[1] - p.zona[0]) * (p.zona[3] - p.zona[2]) * 0.5), ((0.55, 0.45, 0.16), (0.36, 0.4, 0.14), (0.9, 0.86, 0.72)), p.zona[0], p.zona[1])
def tex_cerca ():
    p = Plano(1536, 1536, -64.0, 64.0, Z_ZOC - 2.0, 62.0, 256); jardin(p)
    return p.guardar('jardin-taj', 86)

# --- el mármol del mausoleo -----------------------------------------------------------
def arco_de (medio, y_arr, y_clave, n=9):
    """El arco persa de cuatro centros: del arranque izquierdo a la clave y al derecho."""
    t = np.linspace(0, 1, n)
    izq = [(-medio * (1 - u ** 2.1) ** 0.8, y_arr + (y_clave - y_arr) * u) for u in t]
    return izq + [(-x, y) for x, y in reversed(izq[:-1])]
def marmol_bloques (Hh, W, k):
    """Mármol blanco en hiladas de 0,85 m con la junta apenas dibujada. `k`: píxeles por metro."""
    t = foto('marble_01', 256, 0xf3ede3, 0.07)
    a = np.tile(t, (Hh // 256 + 1, W // 256 + 1, 1))[:Hh, :W].copy()
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    f = np.floor(yy / k / 0.85); c = np.floor(xx / k / 1.9 + (f % 2) * 0.5)
    a *= (0.96 + 0.07 * ((np.sin(f * 12.9898 + c * 78.233) * 43758.5453) % 1.0))[..., None]
    a[((yy / k) % 0.85 < 1.0 / k) | (((xx / k + (f % 2) * 0.95) % 1.9) < 1.0 / k)] *= 0.9
    return a * (0.95 + 0.07 * nube(Hh, W, 6, 5))[..., None]
TINTA = (0.13, 0.12, 0.12)
def caligrafia (a, x0, y0, x1, y1):
    """Una banda de versos en mármol negro: trazos altos, curvas y puntos, entre dos filetes."""
    a[y0:y1, x0:x1] = np.clip(a[y0:y1, x0:x1] * 1.05, 0, 1)
    v = (y1 - y0) > (x1 - x0)
    b = a[y0:y1, x0:x1].transpose(1, 0, 2) if v else a[y0:y1, x0:x1]
    h, w = b.shape[:2]
    b[:2] = b[-2:] = TINTA
    x = 3
    while x < w - 8:
        r = random.random()
        if r < 0.5: b[int(h * 0.2):int(h * 0.74), x:x + 2] = TINTA; x += 4
        elif r < 0.8:
            for k in range(8): b[int(h * (0.56 + 0.2 * math.sin(k / 7 * math.pi))):][:2, x + k:x + k + 1] = TINTA
            x += 9
        else: b[int(h * 0.3):int(h * 0.3) + 2, x:x + 3] = TINTA; b[int(h * 0.62):int(h * 0.62) + 2, x:x + 5] = TINTA; x += 6
def arabesco (a, cx, cy, s, r):
    """Una enjuta: roleos de piedras de color que salen de la esquina."""
    Hh, W = a.shape[:2]
    def punto (x, y, g, col):
        x, y = int(x), int(y)
        if g < x < W - g and g < y < Hh - g: a[y - g:y + g + 1, x - g:x + g + 1] = col
    for an0, r0, sen in ((0.3, 0.3, 1), (0.9, 0.62, -1), (0.55, 0.95, 1)):
        ox, oy = cx - s * r * r0 * math.cos(an0), cy + r * r0 * math.sin(an0) * 0.8
        for k in range(70):
            t = k / 69; rr = r * 0.26 * (1 - t) ** 0.8; an = sen * t * 9.5
            x, y = ox + rr * math.cos(an), oy + rr * math.sin(an)
            punto(x, y, 0, (0.22, 0.36, 0.22))
            if k % 6 == 0: punto(x + 2, y, 1, random.choice(((0.62, 0.2, 0.14), (0.72, 0.48, 0.16), (0.24, 0.4, 0.28))))
        punto(ox, oy, 2, (0.64, 0.2, 0.14))
K_PX = 32
def marco_arco (a, cx, pie, arr, clave, medio, k, hy, ancho, alto_m):
    """El recuadro de un arco en una cara: filete, moldura y roleos en las enjutas. Medidas en metros."""
    X, Y = (lambda x: int(x * k)), (lambda y: int((hy - y) * k))
    x0, x1, y0, y1 = X(cx - ancho), X(cx + ancho), Y(alto_m), Y(pie)
    for g, tono in ((0, 0.72), (3, 1.05), (7, 0.8)):
        a[y0 + g:y0 + g + 2, x0 + g:x1 - g] *= tono; a[y0 + g:y1, x0 + g:x0 + g + 2] *= tono; a[y0 + g:y1, x1 - g - 2:x1 - g] *= tono
    arabesco(a, x0 + 10, y0 + 10, -1, medio * k * 0.62); arabesco(a, x1 - 10, y0 + 10, 1, medio * k * 0.62)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32)
    t = np.clip((hy - yy / k - arr) / (clave - arr), 0, 1)
    d = np.abs(np.abs(xx / k - cx) - medio * np.clip(1 - t ** 2.1, 0, 1) ** 0.8)
    a[(d < 0.09) & (hy - yy / k < clave + 0.1) & (hy - yy / k > pie)] *= 0.62                # el filo del arco
def almenado (a, k):
    """La cornisa: merlones de mármol perfilados en negro y una cinta de flores debajo."""
    Hh, W = a.shape[:2]; h = int(1.5 * k)
    xx = np.arange(W) / k
    for f in range(h):
        y = f / h
        m = np.abs(xx % 0.9 - 0.45)
        borde = np.abs(m - 0.4 * (1 - (1 - y) ** 2.4)) < 0.05
        a[f, borde] = TINTA
    a[h:h + 2] *= 0.6; a[h + 2:h + 6] = np.clip(a[h + 2:h + 6] * 1.06, 0, 1); a[h + 6:h + 8] *= 0.66
    for c in range(4, W - 6, 9): a[h + 11:h + 14, c:c + 3] = random.choice(((0.62, 0.2, 0.14), (0.26, 0.42, 0.28), (0.74, 0.5, 0.18)))
def tex_portada ():
    """La cara del gran arco (21 × 33,6 m), con sus versos alrededor."""
    k = K_PX; W, Hh = int(2 * PQ * k), int(HP_ * k)
    a = marmol_bloques(Hh, W, k); g = int(1.5 * k)
    almenado(a, k); y0 = int(2.5 * k)
    caligrafia(a, int(0.7 * k), y0, W - int(0.7 * k), y0 + g)
    caligrafia(a, int(0.7 * k), y0 + g, int(0.7 * k) + g, Hh - int(0.6 * k)); caligrafia(a, W - int(0.7 * k) - g, y0 + g, W - int(0.7 * k), Hh - int(0.6 * k))
    marco_arco(a, PQ, 0.0, I_ARR, I_CLAVE, I_MED, k, HP_, 8.25, HP_ - 4.2)
    return guardar('portada-taj', np.clip(a, 0, 1), 92)
def tex_lienzo ():
    """Lo que va a los lados y en los chaflanes (9,5 × 30,2 m): dos arcos, uno sobre otro."""
    k = K_PX; W, Hh = int(WL * k), int(HB * k)
    a = marmol_bloques(Hh, W, k); almenado(a, k)
    for pie, arr, clave, alto_m in N_ARCOS: marco_arco(a, WL / 2, pie, arr, clave, N_MED, k, HB, WL / 2 - 0.6, alto_m)
    y = int((HB - 14.9) * k); a[y - 3:y] *= 0.74; a[y + 8:y + 11] *= 0.74
    z = int((HB - 1.6) * k); a[z:z + 3] *= 0.76
    return guardar('lienzo-taj', np.clip(a, 0, 1), 92)
def celosia (a, x0, y0, x1, y1, p=7):
    """Mármol calado: hexágonos, con lo oscuro de dentro."""
    yy, xx = np.mgrid[0:y1 - y0, 0:x1 - x0].astype(np.float32)
    u, v = (xx + (np.floor(yy / p) % 2) * p / 2) % p - p / 2, yy % p - p / 2
    b = a[y0:y1, x0:x1]; b[np.hypot(u, v) < p * 0.36] = (0.2, 0.16, 0.15)
    b[:2] *= 0.5; b[-2:] *= 0.5; b[:, :2] *= 0.5; b[:, -2:] *= 0.5
def tex_hondo ():
    """El fondo de un nicho: un vano con su celosía y, encima, el ojo del arco."""
    a = marmol_bloques(384, 192, 32) * 0.94
    a[130:, 36:156] *= 0.9; a[126:130, 34:158] *= 0.66; a[130:, 34:36] *= 0.66; a[130:, 156:158] *= 0.66
    celosia(a, 50, 146, 142, 352)
    arco_px(a, 96, 112, 84, 30, 40, (0.8, 0.75, 0.7)); celosia(a, 76, 66, 116, 108)
    return guardar('hondo-taj', np.clip(a, 0, 1), 90)
def tex_hondo_grande ():
    """El fondo del gran arco: la puerta en su marco de versos y las celosías encima."""
    k = 32; W, Hh = int(2 * I_MED * I_ESTR * k), int(I_CLAVE * k)
    a = marmol_bloques(Hh, W, k) * 0.95; c = W // 2; Y = lambda y: int(Hh - y * k)
    caligrafia(a, c - int(4.6 * k), Y(11.6), c + int(4.6 * k), Y(10.8))
    for s in (-1, 1): x = c + s * int(4.2 * k); caligrafia(a, x - 13, Y(10.8), x + 13, Hh - 8)
    celosia(a, c - int(3.3 * k), Y(18.4), c + int(3.3 * k), Y(12.6), 8)
    for g in (4, 9): a[Y(18.4) - g:Y(18.4) - g + 2, c - int(3.3 * k) - g:c + int(3.3 * k) + g] *= 0.62
    arabesco(a, c - int(4.4 * k), Y(20.6), -1, 60); arabesco(a, c + int(4.4 * k), Y(20.6), 1, 60)
    return guardar('hondo-grande-taj', np.clip(a, 0, 1), 90)
def tex_zocalo ():
    """El zócalo: mármol con su arquería ciega, moldurada (8 × 6,7 m)."""
    k = 64; a = marmol_bloques(429, 512, k)
    yy, xx = np.mgrid[0:429, 0:512].astype(np.float32); Y = 6.7 - yy / k
    for cx in (2.0, 6.0):
        t = np.clip((Y - 3.4) / 1.7, 0, 1); d = np.abs(xx / k - cx) - 1.15 * np.clip(1 - t ** 2.1, 0, 1) ** 0.8
        dentro = (d < 0) & (Y > 0.9) & (Y < 5.1)
        a[dentro] *= 0.84; a[dentro & (d > -0.14)] *= 0.8
        r = (np.abs(np.abs(xx / k - cx) - 1.6) < 0.05) & (Y > 0.7) & (Y < 5.6) | (np.abs(Y - 5.6) < 0.05) & (np.abs(xx / k - cx) < 1.65); a[r] *= 0.74
        flor = dentro & (np.hypot((xx / k - cx) / 0.5, (Y - 2.3) / 0.95) < 1) & (nube(429, 512, 70, 80) > 0.56); a[flor] *= 0.86
    a[:22] = np.clip(a[:22] * 1.06, 0, 1); a[22:28] *= 0.62; a[28:40] *= 0.84; a[-30:] *= 0.86
    return guardar('zocalo-taj', np.clip(a, 0, 1), 90)
def tex_suelo_marmol ():
    """El suelo del zócalo: mármol con estrellas perfiladas (4 m)."""
    a = marmol_bloques(512, 512, 128); yy, xx = np.mgrid[0:512, 0:512].astype(np.float32) / 128
    u, v = np.abs((xx + 1) % 2 - 1), np.abs((yy + 1) % 2 - 1)
    e = np.minimum(np.maximum(u, v), (u + v) / math.sqrt(2)) - 0.58
    a[np.abs(e) < 0.03] = (0.5, 0.4, 0.36); a[e < -0.03] *= 0.95
    return guardar('suelo-taj', np.clip(a, 0, 1), 86)
def tex_alminar ():
    """Los sillares del alminar, con la junta de piedra negra que los dibuja (6 × 6 m)."""
    a = marmol_bloques(384, 384, 64); yy, xx = np.mgrid[0:384, 0:384].astype(np.float32) / 64
    f = np.floor(yy / 0.75); a[(yy % 0.75 < 0.05) | ((xx + (f % 2) * 0.75) % 1.5 < 0.05)] = (0.46, 0.42, 0.4)
    return guardar('alminar-taj', np.clip(a, 0, 1), 88)
def tex_galon ():
    """Las columnillas de las esquinas: el galón en zigzag de mármol blanco, negro y ocre."""
    yy, xx = np.mgrid[0:64, 0:64].astype(np.float32); t = (yy + np.abs(xx - 32)) % 32
    a = lienzo(64, 64, (0.93, 0.89, 0.82)); a[t < 7] = (0.3, 0.26, 0.24); a[(t > 14) & (t < 19)] = (0.72, 0.55, 0.3)
    return guardar('galon-taj', a, 86)

def tex_arenisca ():
    """La arenisca roja de la puerta y la mezquita, con sus recuadros de mármol."""
    a = foto('sandstone_blocks_08', 256, 0xb86a50, 0.5).copy()
    for k in range(4):
        cx = k * 64 + 32
        a[40:44, cx - 22:cx + 22] = (0.88, 0.84, 0.78); a[200:204, cx - 22:cx + 22] = (0.88, 0.84, 0.78)
        a[40:204, cx - 22:cx - 19] = (0.88, 0.84, 0.78); a[40:204, cx + 19:cx + 22] = (0.88, 0.84, 0.78)
        arco_px(a, cx, 196, 110, 60, 15, (0.3, 0.16, 0.12))
    return guardar('arenisca-roja', np.clip(a, 0, 1), 88)

PISTA = material('pista', tex_pista(), rug=0.95)
JARDIN = material('jardin-taj', tex_cerca(), rug=0.95)
PORTADA = material('portada-taj', tex_portada(), rug=0.5)
LIENZO = material('lienzo-taj', tex_lienzo(), rug=0.5)
HONDO = material('hondo-taj', tex_hondo(), rug=0.6)
HONDO_G = material('hondo-grande-taj', tex_hondo_grande(), rug=0.6)
ZOCALO = material('zocalo-taj', tex_zocalo(), rug=0.5)
SUELO_M = material('suelo-taj', tex_suelo_marmol(), rug=0.4)
ALMINAR = material('alminar-taj', tex_alminar(), rug=0.5)
GALON = material('galon-taj', tex_galon(), rug=0.6)
MARMOL = material('marmol', guardar('marmol-taj', np.clip(marmol_bloques(512, 512, 64), 0, 1), 88), rug=0.5)
CUPULA = material('cupula-taj', guardar('cupula-taj', np.clip(marmol_bloques(512, 512, 85), 0, 1), 88), rug=0.45)
ARENISCA = material('arenisca-roja', tex_arenisca(), rug=0.95)
LOSA_ROJA = material('losa-roja', de_polyhaven('stone_pavers', 512, 0xd49a7c, 0.5), rug=0.95)
CESPED = material('cesped', de_polyhaven('leafy_grass', 512, 0x93b060, 0.5), rug=1.0)
CAMPO = material('campo', de_polyhaven('sparse_grass', 512, 0xa9a377, 0.4), rug=1.0)
SOLAR = material('solar', de_polyhaven('dirt_floor', 512, 0xc0a383, 0.4), rug=1.0)
AZOTEA = material('azotea', tex_azotea((0.66, 0.58, 0.5)))
# OJO: los colores lisos van en LINEAL.
BLANCO = material('marmol-liso', color=(0.82, 0.76, 0.7), rug=0.5)
ROJO = material('arenisca-lisa', color=(0.45, 0.16, 0.1), rug=0.9)
SOMBRA_M = material('marmol-sombra', color=(0.62, 0.47, 0.42)); SOMBRA_2 = material('marmol-sombra-2', color=(0.3, 0.22, 0.21))
ORO = material('oro', color=(0.8, 0.52, 0.12), rug=0.3)
NEGRO = material('negro', color=(0.008, 0.01, 0.01))
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
BRILLO_HONDO = material('brillo-hondo', color=(0.06, 0.42, 0.18), emite=1.0)
CANAL = material('agua-canal', color=(0.27, 0.38, 0.5), rug=0.1)
RIO = material('rio', color=(0.3, 0.3, 0.36), rug=0.1)                              # el Yamuna, con el cielo rosa encima (va sin luz)
CIPRES = [material(f'cipres-{i}', color=c, rug=1.0) for i, c in enumerate([(0.035, 0.1, 0.04), (0.05, 0.13, 0.05)])]
BOJ = [material('boj', color=(0.07, 0.16, 0.05), rug=1.0)]
HONDO_V = material('brillo-suelo-taj', color=(0.02, 0.1, 0.04), emite=1.0)
HOJAS = [material(f'hojas-{i}', color=c, rug=1.0) for i, c in enumerate([(0.05, 0.13, 0.035), (0.08, 0.17, 0.045), (0.13, 0.21, 0.06)])]
H._es_hoja(HOJAS, 0.45); H._es_hoja(CIPRES, 0.35); H._es_hoja(BOJ, 0.3)
TRONCO = material('tronco', color=(0.1, 0.07, 0.05))
MONTE_L = material('monte-lejos', color=(0.42, 0.36, 0.36), rug=1.0)
FACHADAS = [material(f'f-agra-{i}', tex_postigos(f'agra-{i}', b, p)) for i, (b, p) in enumerate(
    [((0.84, 0.74, 0.62), (0.3, 0.36, 0.4)), ((0.78, 0.6, 0.5), (0.36, 0.26, 0.2)), ((0.9, 0.86, 0.78), (0.24, 0.4, 0.4)), ((0.7, 0.72, 0.8), (0.3, 0.3, 0.36))])]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.98, 0.76, 0.66)), (0.08, (0.96, 0.72, 0.68)), (0.25, (0.76, 0.68, 0.8)), (0.6, (0.48, 0.58, 0.84)), (1.0, (0.26, 0.4, 0.76))],
    (SOL[0], SOL[2]), 0.08, (0.9, 0.45, 0.2), ((1.0, 0.78, 0.66), (0.8, 0.7, 0.78)), cuanta_nube=0.14), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. EL JARDÍN
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-90, 90), (-200, 96))
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
RECINTO = 150.0                                                                    # medio jardín
Z_RIO = Z_ZOC - 2 * MZ - 12.0                                                    # el Yamuna, pegado detrás del zócalo
Z_PUERTA = 150.0                                                                   # la gran puerta, a la espalda
uv_j = lambda x, z: (min(0.9995, max(0.0005, (x + 64.0) / 128.0)), min(0.9995, max(0.0005, 1 - (z - Z_ZOC + 2.0) / (64.0 - Z_ZOC))))
liso = lambda m: lambda x, z: (x / m, -z / m)
def suelo_de (x0, x1, z0, z1):
    if x0 >= PX0 - 0.01 and x1 <= PX1 + 0.01 and z0 >= PZ0 - 0.01 and z1 <= PZ1 + 0.01: return None
    if x0 >= -64.01 and x1 <= 64.01 and z0 >= Z_ZOC - 2.01 and z1 <= 62.01: return JARDIN, uv_j
    return (LOSA_ROJA, liso(3.0)) if z1 <= Z_TERRAZA + 0.01 or (x0 >= PX0 - 0.01 and x1 <= PX1 + 0.01) else (CESPED, liso(6.0))
terreno_plano('GN', [(-RECINTO, Z_RIO), (RECINTO, Z_RIO), (RECINTO, Z_PUERTA), (-RECINTO, Z_PUERTA)], (-RECINTO, -64.0, PX0, PX1, 64.0, RECINTO), (Z_RIO, Z_ZOC - 2.0, Z_TERRAZA, PZ0, PZ1, 62.0, Z_PUERTA), suelo_de)
# Los caminos que cruzan el jardín, lejos de lo pintado (van encima del césped).
CAMINO = material('camino', imagen_de(LOSA_ROJA), rug=0.95)
for z in (-20.0, 60.0):
    for s in (-1, 1):
        rect('GN', CAMINO, min(s * 64.0, s * RECINTO), max(s * 64.0, s * RECINTO), z - 3.0, z + 3.0, 0.05, 3.0)
for x in (-75.0, 75.0):
    rect('GN', CAMINO, x - 3.0, x + 3.0, Z_TERRAZA, Z_PUERTA, 0.05, 3.0)
# El canal sigue a la espalda hasta el estanque de mármol del centro del jardín
# (el Hawd al-Kawthar, donde se cruzan los dos canales), y de ahí a la puerta.
Z_ESTANQUE = 60.0
rect('CP', CANAL, -1.0, 1.0, PZ1, Z_ESTANQUE - 6.0, 0.03, 4.0)
rect('CP', CANAL, -1.0, 1.0, Z_ESTANQUE + 6.0, Z_PUERTA - 12.0, 0.03, 4.0)
for s in (-1, 1):
    rect('CP', RIO, min(s * 6.0, s * RECINTO), max(s * 6.0, s * RECINTO), Z_ESTANQUE - 1.0, Z_ESTANQUE + 1.0, 0.08, 4.0)
viga('C', MARMOL, -6.0, 6.0, Z_ESTANQUE - 6.0, Z_ESTANQUE + 6.0, 0.0, 0.8, u_m=2.0, techo=MARMOL)
rect('CP', CANAL, -5.4, 5.4, Z_ESTANQUE - 5.4, Z_ESTANQUE + 5.4, 0.82, 4.0)

for k, z in enumerate(np.arange(9.0, Z_PUERTA - 12.0, 4.7).tolist() + np.arange(4.3, -62.0, -4.7).tolist()):   # las dos hileras del canal
    for s in (-1, 1):
        if abs(z + 20.0) < 3.6 or abs(z - 60.0) < 7.5 or (s > 0 and abs(z - BASE[1]) < 7.0): continue
        cipres_rico('EV' if z < 12 else 'T', s * 8.4, z, 0.0, random.uniform(4.6, 6.2), random.uniform(0.5, 0.62), CIPRES, fino=z < 12)
        if z < 12 and abs(z + 17.6) > 3.6: arbusto('EV', s * 8.4, z - 2.35, 0.0, random.uniform(0.42, 0.55), BOJ)   # y entre dos, un boj recortado
for x, z in ARBOLES:                                                                # la arboleda de los cuadros, la que se ve jugando
    copudo('EV', x, z, 0.0, random.uniform(1.0, 1.4), 2 if abs(x) < 26 else 1, HOJAS, ancho=1.25)
n_a = 0
while n_a < 330:
    x, z = random.uniform(-RECINTO + 8, RECINTO - 8), random.uniform(Z_TERRAZA + 6, Z_PUERTA - 8)
    if (abs(x) < 42.0 and z < 14.0) or abs(x) < 13.5 or abs(z + 20.0) < 5.5 or abs(z - 60.0) < 7.0 or abs(abs(x) - 75.0) < 5.5: continue
    n_a += 1; copudo('T', x, z, 0.0, random.uniform(1.1, 1.8), 1, HOJAS, ancho=1.2)
SACO = material('saco', color=(0.36, 0.27, 0.16), rug=1.0)
sacos('EV', -9.2, 5.6, 0.2, mat=SACO); sacos('EV', 9.3, 1.9, -0.15, mat=SACO); cajas('EV', -10.6, -12.0, 0.1, 4)
def columnilla (base, alto):
    """Una esquina: la columnilla de galones que sube de abajo arriba y acaba en un pináculo."""
    m = M.Translation(base)
    torno('EV', GALON, m, [(0.62, 0.0), (0.62, 0.9), (0.42, 1.1), (0.42, alto - 2.6)], lados=8, u_rep=4, v_m=1.4, tapas=(False, False))
    torno('EV', BLANCO, m, [(0.7, alto - 2.6), (0.75, alto - 2.2), (0.42, alto - 2.0), (0.62, alto - 1.3), (0.5, alto - 0.7), (0.0, alto)], lados=8, tapas=(True, False))
# El ruedo de la base alien: una plataforma de arenisca en el césped.
torno('P', LOSA_ROJA, en(BASE[0], BASE[1]), [(5.2, -0.1), (5.2, 0.3), (4.8, 0.3), (4.8, 0.05)], lados=28, u_rep=10, v_m=1.5, tapas=(False, False))
RUEDO = material('ruedo', imagen_de(LOSA_ROJA), rug=0.95)
cara('P', RUEDO, [P(BASE[0] + 4.8 * math.cos(2 * math.pi * i / 28), BASE[1] + 4.8 * math.sin(2 * math.pi * i / 28), 0.05) for i in range(28)], hacia=ARRIBA, baldosa=3.0)
for s in (-1, 1):                                                                   # bancos de mármol junto al paseo
    for z in (-8.0, -30.0, -52.0):
        if s > 0 and abs(z - BASE[1]) < 9.0:
            continue
        bloque('EV', BLANCO, en(s * 7.9, z, 0.0), (0.6, 1.8, 0.45), mella=0.01)

# ==================================================================================
# 3. EL MAUSOLEO (rehecho el 02/01/2027 a su tamaño, con los arcos hundidos de verdad)
# ==================================================================================
viga('P', ZOCALO, -MZ, MZ, ZC - MZ, Z_ZOC, 0.0, Y_ZOC, u_m=8.0, techo=SUELO_M)
N_ESC = 30
for k in range(N_ESC):
    y = Y_ZOC * (k + 1) / N_ESC
    z1 = Z_ESC - (Z_ESC - Z_ZOC) * k / N_ESC
    viga('P', MARMOL, -7.6, 7.6, Z_ZOC, z1, y - Y_ZOC / N_ESC, y, u_m=2.0, techo=MARMOL)
for s in (-1, 1):                                                                   # las zancas, que bajan con los peldaños
    for k in range(N_ESC):
        y = Y_ZOC * (k + 1) / N_ESC
        z1 = Z_ESC - (Z_ESC - Z_ZOC) * k / N_ESC
        z0 = Z_ESC - (Z_ESC - Z_ZOC) * (k + 1) / N_ESC
        viga('P', MARMOL, s * 7.6, s * 8.8, z0, z1, 0.0, y + 0.5, u_m=1.6, techo=MARMOL)

def frente (cx, cz, an):
    """Los ejes de una cara: `a` a lo ancho, `b` hacia DENTRO, `h` alto. `an` = 0 mira a la plaza."""
    nx, nz, ux, uz = math.sin(an), math.cos(an), math.cos(an), -math.sin(an)
    return lambda a, b, h: P(cx + a * ux - b * nx, cz + a * uz - b * nz, Y_ZOC + h)
def pared (q, a0, a1, alto_, mat, arcos):
    """Un lienzo de pared con sus arcos hundidos. arcos: (cx, medio, pie, arranque, clave, fondo,
    cuánto se estrecha, material del fondo, puerta (medio, alto) o None)."""
    fuera = [(a0, 0.0)]; huecos = []
    for cx, m, pie, arr, clave, *_ in arcos:
        c = [(cx - m, pie)] + [(cx + x, y) for x, y in arco_de(m, arr, clave)] + [(cx + m, pie)]
        if pie <= 0.001: fuera += c
        else: huecos.append(c)
    fuera += [(a1, 0.0), (a1, alto_), (a0, alto_)]
    n = q(0, -1, 0) - q(0, 0, 0)
    pts = [p for c in [fuera] + huecos for p in c]
    for t in tessellate_polygon([[V((a, h, 0)) for a, h in c] for c in [fuera] + huecos]):
        e = [pts[i] for i in t]
        if abs((e[1][0] - e[0][0]) * (e[2][1] - e[0][1]) - (e[2][0] - e[0][0]) * (e[1][1] - e[0][1])) < 1e-3: continue
        cara('P', mat, [q(a, 0, h) for a, h in e], uvs=[((a - a0) / (a1 - a0), h / alto_) for a, h in e], hacia=n)
    for cx, m, pie, arr, clave, prof, k, mf, puerta in arcos:
        c = [(-m, pie)] + arco_de(m, arr, clave) + [(m, pie)]
        d = [(x * k, pie + (y - pie) * (0.94 if y > pie else 1)) for x, y in c]
        for i in range(len(c) - 1):                                                  # las jambas y la bóveda, al sesgo
            v = [q(cx + c[i][0], 0, c[i][1]), q(cx + c[i + 1][0], 0, c[i + 1][1]), q(cx + d[i + 1][0], prof, d[i + 1][1]), q(cx + d[i][0], prof, d[i][1])]
            cara('P', MARMOL, v, hacia=q(cx, prof / 2, pie + (clave - pie) * 0.45) - sum(v, V((0, 0, 0))) / 4, baldosa=4.0)
        if pie > 0.001: cara('P', MARMOL, [q(cx - m, 0, pie), q(cx + m, 0, pie), q(cx + m * k, prof, pie), q(cx - m * k, prof, pie)], hacia=ARRIBA, baldosa=4.0)
        if puerta: w, h = puerta; d = [(-m * k, pie), (-w, pie)] + arco_de(w, h * 0.7, h, 5) + [(w, pie), (m * k, pie)] + d[1:-1][::-1]
        tope = max(y for _, y in d)
        for t in tessellate_polygon([[V((a, y, 0)) for a, y in d]]):
            e = [d[i] for i in t]
            if abs((e[1][0] - e[0][0]) * (e[2][1] - e[0][1]) - (e[2][0] - e[0][0]) * (e[1][1] - e[0][1])) < 1e-3: continue
            cara('P', mf, [q(cx + a, prof, y) for a, y in e], uvs=[(a / (2 * m * k) + 0.5, (y - pie) / (tope - pie)) for a, y in e], hacia=n)
NICHOS = lambda cx, m=N_MED: [(cx, m, pie, arr, clave, 2.4, 0.6, HONDO, None) for pie, arr, clave, _ in N_ARCOS]
for cara_, an in enumerate((0.0, math.pi / 2, -math.pi / 2)):                        # de frente y los dos costados (la espalda no se ve nunca)
    cx, cz = math.sin(an) * MB, ZC + math.cos(an) * MB
    q = frente(cx, cz, an)
    for s in (-1, 1): pared(q, min(s * PQ, s * LC), max(s * PQ, s * LC), HB, LIENZO, NICHOS(s * (PQ + LC) / 2))
    qp = frente(cx + math.sin(an) * 0.8, cz + math.cos(an) * 0.8, an)                 # la portada sale ochenta centímetros y sube sobre la cornisa
    pared(qp, -PQ, PQ, HP_, PORTADA, [(0.0, I_MED, 0.0, I_ARR, I_CLAVE, I_PROF, I_ESTR, HONDO_G, (D_MED, D_ALTO) if cara_ == 0 else None)])
    for s in (-1, 1): cara('P', MARMOL, [qp(s * PQ, 0, 0), qp(s * PQ, 0.8, 0), qp(s * PQ, 0.8, HB), qp(s * PQ, 5.0, HB), qp(s * PQ, 5.0, HP_), qp(s * PQ, 0, HP_)], hacia=qp(s, 0, 0) - qp(0, 0, 0), baldosa=4.0)
    cara('P', MARMOL, [qp(-PQ, 5.0, HB), qp(PQ, 5.0, HB), qp(PQ, 5.0, HP_), qp(-PQ, 5.0, HP_)], hacia=qp(0, 1, 0) - qp(0, 0, 0), baldosa=4.0)
    cara('P', MARMOL, [qp(-PQ, 0, HP_), qp(PQ, 0, HP_), qp(PQ, 5.0, HP_), qp(-PQ, 5.0, HP_)], hacia=ARRIBA, baldosa=4.0)
    for s in (-1, 1): columnilla(qp(s * PQ, 0.1, 0), HP_ + 3.6)
for sx in (-1, 1):                                                                   # los chaflanes de delante, y los de detrás lisos
    m_ = (MB + LC) / 2; an = sx * math.pi / 4
    w = (MB - LC) * math.sqrt(2)
    pared(frente(sx * m_, ZC + m_, an), -w / 2, w / 2, HB, LIENZO, NICHOS(0.0))
    cara('P', MARMOL, [P(sx * MB, ZC - LC, Y_ZOC), P(sx * LC, ZC - MB, Y_ZOC), P(sx * LC, ZC - MB, Y_ZOC + HB), P(sx * MB, ZC - LC, Y_ZOC + HB)], hacia=V((sx, 1, 0)), baldosa=6.0)
    for x, z in ((sx * LC, ZC + MB), (sx * MB, ZC + LC)): columnilla(P(x, z, Y_ZOC), HB + 3.4)
cara('P', MARMOL, [P(-LC, ZC - MB, Y_ZOC), P(LC, ZC - MB, Y_ZOC), P(LC, ZC - MB, Y_ZOC + HB), P(-LC, ZC - MB, Y_ZOC + HB)], hacia=V((0, 1, 0)), baldosa=8.0)
cara('P', MARMOL, [P(x, z, Y_ZOC + HB) for x, z in ((-LC, ZC + MB), (LC, ZC + MB), (MB, ZC + LC), (MB, ZC - LC), (LC, ZC - MB), (-LC, ZC - MB), (-MB, ZC - LC), (-MB, ZC + LC))], hacia=ARRIBA, baldosa=6.0)

# La puerta: un túnel a oscuras forrado de resina, con anillos de luz que se pierden dentro.
ZP = ZC + MB + 0.8 - I_PROF                                                          # el plano de la puerta
def boca (k, z, y0=0.0): return [(-D_MED * k, y0)] + [(x * k, y * (0.5 + 0.5 * k)) for x, y in arco_de(D_MED, D_ALTO * 0.7, D_ALTO, 5)] + [(D_MED * k, y0)]
L_TUNEL = 9.0
for a_, b in zip(boca(1, 0), boca(1, 0)[1:]):
    cara('EP', NEGRO, [P(a_[0], ZP, Y_ZOC + a_[1]), P(b[0], ZP, Y_ZOC + b[1]), P(b[0], ZP - L_TUNEL, Y_ZOC + b[1]), P(a_[0], ZP - L_TUNEL, Y_ZOC + a_[1])], hacia=V((-(a_[0] + b[0]) / 2, 0, D_ALTO * 0.5 - (a_[1] + b[1]) / 2)))
cara('EP', NEGRO, [P(x, ZP - L_TUNEL, Y_ZOC + y) for x, y in boca(1, 0)], hacia=V((0, -1, 0)))
cara('EP', HONDO_V, [P(-D_MED, ZP, Y_ZOC + 0.01), P(D_MED, ZP, Y_ZOC + 0.01), P(D_MED, ZP - L_TUNEL, Y_ZOC + 0.01), P(-D_MED, ZP - L_TUNEL, Y_ZOC + 0.01)], hacia=ARRIBA)
for k in range(4):
    f = boca(0.95 - 0.02 * k, 0)
    for a_, b in zip(f, f[1:]): barra('EP', VERDE if k < 2 else BRILLO_HONDO, P(a_[0], ZP - 0.5 - 2.2 * k, Y_ZOC + a_[1]), P(b[0], ZP - 0.5 - 2.2 * k, Y_ZOC + b[1]), 0.12 - 0.015 * k)
# La resina que sale por el marco y trepa por el mármol, siempre por encima de las cabezas o a los lados.
# Una costra de bultos desiguales abrazada al arco y cuatro raíces que serpentean (tiesas y a
# radios, como en la primera prueba, parecían pestañas).
RNG = random.Random(41)
ARCO = [(D_MED * 1.07, 0.4)] + [(x * 1.07, y * 1.03) for x, y in reversed(arco_de(D_MED, D_ALTO * 0.7, D_ALTO, 9))] + [(-D_MED * 1.07, 0.4)]
for (xa, ya), (xb, yb) in zip(ARCO, ARCO[1:]):
    for j in range(max(2, round(math.hypot(xb - xa, yb - ya) / 0.55))):
        u = (j + RNG.random()) / max(2, round(math.hypot(xb - xa, yb - ya) / 0.55)); r_ = RNG.uniform(0.34, 0.8)
        elipsoide('EV', RESINA, en(xa + (xb - xa) * u + RNG.uniform(-0.1, 0.3) * math.copysign(1, xa), ZP + 0.05, Y_ZOC + ya + (yb - ya) * u + RNG.uniform(-0.1, 0.3), RNG.random() * 3), (r_, r_ * 0.6, r_ * RNG.uniform(0.8, 1.5)), 2)
for x, y, an in ((3.6, 6.0, 0.5), (-3.5, 5.0, 2.5), (2.0, 9.4, 1.1), (-1.4, 9.8, 1.9), (3.7, 2.0, 0.1), (-3.7, 2.6, 3.0)):
    gira = RNG.choice((-1, 1)) * 0.3
    for j in range(9):
        an += gira + RNG.uniform(-0.25, 0.25); gira *= -1 if j % 3 == 2 else 1
        x2, y2 = x + 0.62 * math.cos(an), max(0.2, y + 0.62 * math.sin(an))
        barra('EV', RESINA, P(x, ZP + 0.06, Y_ZOC + y), P(x2, ZP + 0.06, Y_ZOC + y2), 0.34 * (1 - j / 10)); x, y = x2, y2
        if j in (3, 6): elipsoide('EV', RESINA, en(x, ZP + 0.05, Y_ZOC + y), (0.34, 0.24, 0.4), 2)
for k in (1, 4, 7, 10, 13, 15):
    x, y = ARCO[min(k, len(ARCO) - 1)]; elipsoide('EP', VERDE, en(x * 1.08, ZP + 0.55, Y_ZOC + y + 0.2), (0.17, 0.12, 0.24))

# La cúpula: tambor con su cinta de piedras, bulbo de sillares, loto y remate dorado.
YT = Y_ZOC + HB
torno('EV', CUPULA, en(0.0, ZC, YT), [(10.9, 0.0), (10.9, 0.5), (10.4, 0.7), (10.4, 6.2), (10.9, 6.5)], lados=48, u_rep=12, v_m=6.0, tapas=(False, False))
torno('EV', GALON, en(0.0, ZC, YT), [(10.95, 6.5), (10.95, 7.5)], lados=48, u_rep=40, v_m=1.0, tapas=(False, False))
BULBO = [(10.7, 7.5), (11.6, 8.8), (12.35, 10.6), (12.75, 12.6), (12.8, 14.4), (12.45, 16.4), (11.6, 18.6), (10.3, 20.6), (8.6, 22.5), (6.6, 24.2), (4.6, 25.6), (2.9, 26.6), (1.5, 27.5)]
torno('EV', CUPULA, en(0.0, ZC, YT), BULBO, lados=48, u_rep=12, v_m=6.0, tapas=(False, False))
for i in range(20):                                                                  # los pétalos del loto
    an = 2 * math.pi * i / 20; r_ = lambda r, h, o=0.0: P(r * math.cos(an + o), ZC + r * math.sin(an + o), YT + h)
    cara('EV', BLANCO, [r_(4.9, 25.55, -0.13), r_(4.9, 25.55, 0.13), r_(6.1, 24.75)], hacia=V((math.cos(an), -math.sin(an), 1)))
torno('EV', BLANCO, en(0.0, ZC, YT), [(2.2, 27.0), (2.0, 27.6), (0.9, 28.0), (0.0, 28.3)], lados=16, tapas=(False, False))
torno('EV', ORO, en(0.0, ZC, YT), [(0.5, 28.0), (0.35, 28.8), (1.0, 29.7), (1.0, 30.2), (0.35, 31.0), (0.3, 31.6), (0.75, 32.3), (0.3, 33.0), (0.2, 34.2), (0.42, 34.7), (0.14, 35.3), (0.0, 37.3)], lados=12, tapas=(False, False))
def templete (x, z, y, r, alto, n=8, grupo='EV'):
    """Un chhatri: plinto, columnas con sus arquillos, alero y cúpula de bulbo con su aguja."""
    m = en(x, z, y)
    torno(grupo, BLANCO, m, [(r * 1.08, 0.0), (r * 1.08, r * 0.14), (r * 1.0, r * 0.18)], lados=n, tapas=(False, True))
    for i in range(n):
        a0, a1 = 2 * math.pi * (i + 0.5) / n, 2 * math.pi * (i + 1.5) / n; c = lambda an, k, h: m @ V((r * k * math.cos(an), r * k * math.sin(an), h))
        barra('EP', SOMBRA_M, c(a0, 0.88, r * 0.15), c(a0, 0.88, alto), r * 0.11)        # bajo el alero la luz por vértice salía negra: color puesto a mano
        for t0, t1 in ((0.0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1.0)):            # el arquillo entre dos columnas
            b = lambda t: a0 + (a1 - a0) * t; g = lambda t: alto * (0.7 + 0.24 * math.sin(math.pi * t) ** 0.7)
            cara('EP', SOMBRA_M, [c(b(t0), 0.9, g(t0)), c(b(t1), 0.9, g(t1)), c(b(t1), 0.9, alto), c(b(t0), 0.9, alto)], hacia=V((math.cos(b(t0)), math.sin(b(t0)), 0)))
    torno(grupo, BLANCO, m, [(r * 0.9, alto), (r * 1.34, alto - r * 0.06), (r * 1.34, alto + r * 0.02), (r * 0.98, alto + r * 0.22), (r * 0.94, alto + r * 0.3)][1:], lados=n * 2, tapas=(False, False))
    torno('EP', SOMBRA_2, m, [(0.0, alto - r * 0.05), (r * 1.33, alto - r * 0.07)], lados=n * 2, tapas=(False, False))
    torno(grupo, CUPULA, m, [(r * 0.9, alto + r * 0.3), (r * 1.0, alto + r * 0.52), (r * 1.0, alto + r * 0.74), (r * 0.86, alto + r * 1.0), (r * 0.58, alto + r * 1.24), (r * 0.26, alto + r * 1.4), (0.0, alto + r * 1.5)], lados=n * 3, u_rep=6, v_m=6.0, tapas=(False, False))
    torno(grupo, ORO, m, [(r * 0.07, alto + r * 1.46), (r * 0.14, alto + r * 1.6), (r * 0.05, alto + r * 1.74), (r * 0.09, alto + r * 1.84), (0.0, alto + r * 2.1)], lados=6, tapas=(False, False))
for sx in (-1, 1):
    for sz in (-1, 1): templete(sx * 17.3, ZC + sz * 17.3, YT, 4.3, 5.2)
# Los cuatro alminares, en las esquinas del zócalo, con sus tres balcones.
for sx in (-1, 1):
    for sz in (-1, 1):
        x, z = sx * (MZ - 3.6), ZC + sz * (MZ - 3.6)
        per = [(3.3, 0.0), (3.3, 0.9), (2.85, 1.1)]
        for h0, h1, r0, r1 in ((1.1, 11.6, 2.85, 2.55), (13.3, 23.6, 2.5, 2.25), (25.3, 34.2, 2.2, 2.0)): per += [(r0, h0), (r1, h1), (r1 + 0.95, h1 + 0.6), (r1 + 1.0, h1 + 1.5), (r1 + 0.85, h1 + 1.5), (r1 + 0.85, h1 + 0.7), (r1 - 0.05, h1 + 0.7)]
        torno('EV', ALMINAR, en(x, z, Y_ZOC), per, lados=24, u_rep=3, v_m=6.0, tapas=(False, True))
        templete(x, z, Y_ZOC + 34.9, 2.1, 3.0)
print('TAJ', round(YT + 37.3, 1), 'm; fachada en', round(ZC + MB, 1), '; puerta en', round(ZP, 1), 'ancho', 2 * D_MED)
comprobar_paso(('E', 'EP', 'P', 'EV'), z_lejos=Z_ESC + 0.5)

# ==================================================================================
# 4. LO QUE SOLO SE VE EN EL VUELO: LA MEZQUITA Y SU GEMELA, LA GRAN PUERTA, EL RÍO, AGRA
# ==================================================================================
def cupula_blanca (x, z, y, r):
    torno('T', BLANCO, en(x, z, y), [(r * 0.9, 0.0), (r * 0.9, r * 0.3), (r * 1.08, r * 0.7), (r * 1.0, r * 1.2), (r * 0.6, r * 1.7), (0.0, r * 2.0)], lados=14, tapas=(False, False))
    barra('T', ORO, P(x, z, y + r * 2.0), P(x, z, y + r * 2.5), r * 0.06)
# A su tamaño (11/12): 56 × 23 m, a los lados del zócalo y a la altura de su centro.
for s in (-1, 1):                                                                   # la mezquita (izquierda) y el jawab (derecha), iguales
    x0, x1 = min(s * 82.0, s * 105.0), max(s * 82.0, s * 105.0)
    viga('C', ARENISCA, x0, x1, ZC - 28.0, ZC + 28.0, 0.0, 17.0, u_m=7.5, techo=AZOTEA)
    viga('C', ARENISCA, min(s * 80.5, s * 86.0), max(s * 80.5, s * 86.0), ZC - 9.0, ZC + 9.0, 0.0, 23.0, u_m=7.5, techo=AZOTEA)     # su arco central
    for dz, r in ((-17.0, 5.0), (0.0, 7.5), (17.0, 5.0)):
        cupula_blanca(s * 93.5, ZC + dz, 17.0, r)
    for dz in (-28.0, 28.0):
        torno('T', ROJO, en(s * 82.0, ZC + dz), [(2.4, 0.0), (2.4, 21.0)], lados=8, tapas=(False, True))
        cupula_blanca(s * 82.0, ZC + dz, 21.0, 2.3)
# La gran puerta, a la espalda: arenisca roja con su arco blanco y la hilera de cupulines.
viga('C', ARENISCA, -22.0, 22.0, Z_PUERTA, Z_PUERTA + 16.0, 0.0, 24.0, u_m=12.0, v_rep=2.0, techo=AZOTEA)
cara('C', MARMOL, [P(-8.0, Z_PUERTA - 0.05, 0.0), P(8.0, Z_PUERTA - 0.05, 0.0), P(8.0, Z_PUERTA - 0.05, 20.0), P(-8.0, Z_PUERTA - 0.05, 20.0)], hacia=V((0, -1, 0)), baldosa=4.0)
cara('CP', NEGRO, [P(4.6 * math.copysign(abs(math.cos(t)) ** 0.8, math.cos(t)), Z_PUERTA - 0.1, 9.0 + 7.0 * math.sin(t) ** 0.9) for t in np.linspace(0, math.pi, 13)] + [P(-4.6, Z_PUERTA - 0.1, 0.0), P(4.6, Z_PUERTA - 0.1, 0.0)], hacia=V((0, -1, 0)))
for k in range(11):
    cupula_blanca(-10.0 + k * 2.0, Z_PUERTA + 0.8, 24.0, 0.7)
for sx in (-1, 1):
    for dz in (0.0, 16.0):
        torno('T', ROJO, en(sx * 22.0, Z_PUERTA + dz), [(2.4, 0.0), (2.4, 26.0)], lados=8, tapas=(False, True))
        cupula_blanca(sx * 22.0, Z_PUERTA + dz, 26.0, 2.2)
# El muro del recinto, a tramos (de una pieza salía negro: las esquinas quedan dentro de otras).
for s in (-1, 1):
    z = Z_PUERTA
    while z > Z_RIO:
        z1 = max(Z_RIO, z - 44.0)
        caja('T', ARENISCA, min(s * RECINTO, s * (RECINTO + 3.0)), max(s * RECINTO, s * (RECINTO + 3.0)), z1 + 0.4, z - 0.4, 0.0, 8.0, baldosa=8.0)
        z = z1
    x = 24.0
    while x < RECINTO - 2.0:
        caja('T', ARENISCA, min(s * x, s * (x + 40.0)) + 0.4, max(s * x, s * (x + 40.0)) - 0.4, Z_PUERTA + 4.0, Z_PUERTA + 7.0, 0.0, 8.0, baldosa=8.0)
        x += 42.0
# El Yamuna, detrás, y su otra orilla; y Agra a la espalda.
rect('CP', RIO, -3200.0, 3200.0, Z_RIO - 330.0, Z_RIO, -3.0, 200.0)
for x0 in np.arange(-RECINTO - 3.0, RECINTO, 51.0):
    caja('T', ARENISCA, float(x0) + 0.3, float(x0) + 50.7, Z_RIO - 1.5, Z_RIO, -3.4, 0.0, baldosa=8.0)
suelo('G', CAMPO, -1500.0, 1500.0, -1500.0, Z_RIO - 330.0, -2.0, 12.0)
suelo('G', SOLAR, -1500.0, -RECINTO - 3.0, Z_RIO, 1500.0, 0.0, 8.0)
suelo('G', SOLAR, RECINTO + 3.0, 1500.0, Z_RIO, 1500.0, 0.0, 8.0)
suelo('G', SOLAR, -RECINTO - 3.0, RECINTO + 3.0, Z_PUERTA, 1500.0, 0.0, 8.0)
n_ed = 0
for gx in np.arange(-1250.0, 1250.0, 34.0):
    for gz in np.arange(-100.0, 1250.0, 34.0):
        cx, cz = gx + 17 + random.uniform(-4, 4), gz + 17 + random.uniform(-4, 4)
        if (abs(cx) < RECINTO + 40.0 and cz < Z_PUERTA + 60.0) or random.random() < 0.25:
            continue
        ax, az = random.choice((8.0, 9.5, 11.0, 12.5)), random.choice((8.0, 9.5, 11.0))
        caja('T', random.choice(FACHADAS), cx - ax, cx + ax, cz - az, cz + az, 0.0, random.choice([6, 9, 12, 15]), techo=AZOTEA)
        n_ed += 1
print('EDIFICIOS', n_ed)
for _ in range(190):                                                                # arboledas fuera del recinto y en la otra orilla
    if random.random() < 0.5:
        x, z = random.uniform(-900.0, 900.0), random.uniform(-1100.0, Z_RIO - 350.0)
        copudo('T', x, z, -2.0, random.uniform(1.6, 2.6), 1, HOJAS, ancho=1.3)
    else:
        s = random.choice((-1, 1))
        copudo('T', s * random.uniform(RECINTO + 8.0, RECINTO + 60.0), random.uniform(-100.0, 260.0), 0.0, random.uniform(1.4, 2.2), 1, HOJAS, ancho=1.2)
for cx, cz, radio, alto in ((-900.0, -2300.0, 1200.0, 40.0), (1100.0, -2200.0, 1100.0, 36.0)):
    monte('T', MONTE_L, cx, cz, radio, alto, y0=-2.0, seg=20, anillos=4, pico=0.7)

cupula('CP', CIELO, 3300.0, 0.0, -80.0)

# ==================================================================================
# 5. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'P': ('luzS-pista', 'atlas', 'luzS'),
        'GN': ('luzG-cerca', 'planta', 'luzG'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'C': ('luzC', 'atlas', 'luzC'),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-agra', ['P', 'GN', 'EV', 'EP']), ('lugar-agra-ciudad', ['C', 'G', 'T', 'CP'])],
    # Amanecer rosado: como el de Cnosos (sol dorado y fuerte, cielo flojo), con el sol más rosa.
    sol_hacia=SOL, sol_color=(1.0, 0.68, 0.5), sol_fuerza=6.5, sol_ancho=4.0, cielo_fuerza=0.18, cielo_altura=8, cielo_giro=160,
    escala=0.84, satura=1.0, no_alumbran=('CP',), suaves=('monte-lejos', 'cupula-taj', 'alminar-taj'), fundir=True)
