# Santo Domingo: la Plaza de España, ante el Alcázar de Colón, de noche (10/10/2026).
#   blender -b -P herramientas/blender/lugar_santodomingo.py              (entero)
#   blender -b -P herramientas/blender/lugar_santodomingo.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_santodomingo.py -- --reusar  (retocar la luz)
#
# Sitio, entrada y hora elegidos por mí (Isidro, 10/10: «elige tú y sigue sin
# parar»). La misión ya era el Alcázar de Colón, y su parte habla del Faro a
# Colón, que «proyecta su cruz de luz» para guiar a las naves: es DE NOCHE. Los
# alienz, EN NAVE.
#
# Cómo está puesto. Se mira al Alcázar desde la plaza:
#   · EL ALCÁZAR VA A 0,8 DE SU TAMAÑO (10 m de alto y 35 de ancho): las dos
#     galerías de cinco arcos, una sobre otra, entre los dos cuerpos macizos,
#     iluminado de abajo arriba; la nave se posa delante;
#   · la plaza de losas de piedra coralina, con sus faroles, la estatua de Ovando
#     a la izquierda y los cañones de la muralla a la derecha; la base alien, en
#     un ruedo;
#   · solo en el vuelo: las Atarazanas con sus terrazas, la muralla, el río Ozama
#     y, al otro lado, el Faro con la cruz de luz en el cielo.
#   · LA LUZ: como en Chongqing, lo que brilla va sin luz y la claridad de los
#     faroles va pintada en el suelo.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H

SOL = (-0.3, 0.75, 0.6)                  # la luna
iniciar('santodomingo', 4231, eje=(0.0, -80.0), encendidas=0.3, reflejo=(0.2, 0.16, 0.1))

ZF = -80.0                               # la cara del Alcázar
MA, HA = 17.5, 10.0                      # medio ancho y alto
MG = 7.5                                 # media galería (los cinco arcos)
BASE = (12.6, -44.0)
Z_FAROLES = [float(z) for z in np.arange(6.0, -62.0, -13.0)]

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -9.2, 9.2, -61.6, 12.4
PW, PH_ = 512, 2048
KX, KZ = PW / (PX1 - PX0), PH_ / (PZ1 - PZ0)
def a_px (x, z):
    return int(round((x - PX0) * KX)), int(round((z - PZ0) * KZ))

def tex_pista ():
    """La plaza: losas de piedra coralina, gastadas. De noche, lo que se ve es el
    charco de cada farol y el resplandor cálido del Alcázar que llega del fondo.
    (04/12, lavado: era una cuadrícula de losas cuadradas todas iguales, «textura
    cutre»; ahora son hiladas a matajunta de losas de largo distinto, cada una de
    su tono entre el crema y el rosado del coral, con las aristas comidas, una
    cenefa de basalto a cada lado y bandas oscuras atravesadas cada diez metros,
    como en las plazas de la Zona Colonial; y encima, charcos con el farol dentro,
    rejillas, hojas de las palmeras y alguna losa rota.)"""
    tejar = lambda t: np.tile(t, (PH_ // t.shape[0] + 1, PW // t.shape[1] + 1, 1))[:PH_, :PW].copy()
    a = tejar(foto('concrete_floor_worn_001', 256, 0xd8c8aa, 0.6))
    grano = tejar(foto('yellow_stone_wall', 256, 0xcfb894, 0.7))
    a = a * 0.55 + grano * 0.45
    tonos = [np.array(c, np.float32) for c in ((1.0, 0.97, 0.9), (1.04, 0.95, 0.86), (0.95, 0.93, 0.9), (1.05, 0.93, 0.88), (0.92, 0.9, 0.86))]
    junta = np.array((0.36, 0.32, 0.28), np.float32)
    alto_h = 0.95                                                        # cada hilada, 95 cm (a 62 parecía una pared de ladrillo)
    f = 0.0
    while f < PH_:
        f0, f1 = int(f), int(min(PH_, f + alto_h * KZ))
        c = -random.uniform(0, 1.2) * KX
        while c < PW:
            largo = random.choice((1.2, 1.5, 1.8, 2.2)) * KX
            c0, c1 = int(max(0, c)), int(min(PW, c + largo))
            if c1 > c0:
                losa = a[f0:f1, c0:c1]
                losa *= tonos[random.randrange(len(tonos))] * random.uniform(0.86, 1.1)
                if random.random() < 0.05:                                  # una rota, con la grieta en diagonal
                    hh, ww = losa.shape[:2]
                    for t in range(max(hh, ww)):
                        yy_, xx_ = int(t * hh / max(hh, ww)), int(t * ww / max(hh, ww))
                        if yy_ < hh and xx_ < ww - 1:
                            losa[yy_, xx_:xx_ + 2] *= 0.45
                losa[:, :1] = losa[:, :1] * 0.45 + junta * 0.55              # la junta, fina
                losa[:1] = losa[:1] * 0.45 + junta * 0.55
                losa[1:3, 1:] *= 1.08                                       # la arista de arriba, gastada y más clara
            c += largo
        f += alto_h * KZ
    # Las bandas de basalto atravesadas, cada diez metros, y la cenefa de los lados.
    basalto = np.array((0.22, 0.21, 0.2), np.float32)
    for z in np.arange(PZ1 - 4.0, PZ0, -10.0):
        _, fb = a_px(0, float(z))
        fb0, fb1 = max(0, fb - int(0.35 * KZ)), min(PH_, fb + int(0.35 * KZ))
        a[fb0:fb1] = a[fb0:fb1] * 0.25 + basalto * 0.75 * (0.9 + 0.2 * np.random.default_rng(int(z) + 99).random((fb1 - fb0, PW, 1), dtype=np.float32))
        for c in range(0, PW, int(0.3 * KX)):                              # adoquines pequeños dentro de la banda
            a[fb0:fb1, c:c + 1] *= 0.5
    cen = int(0.45 * KX)
    for c0, c1 in ((0, cen), (PW - cen, PW)):
        a[:, c0:c1] = a[:, c0:c1] * 0.3 + basalto * 0.7
        for f_ in range(0, PH_, int(0.45 * KZ)):
            a[f_:f_ + 1, c0:c1] *= 0.5
    a *= (0.88 + 0.2 * nube(PH_, PW, 16, 4))[..., None]                  # suciedad y desgaste a manchas grandes
    yy, xx = np.mgrid[0:PH_, 0:PW].astype(np.float32)
    zs = PZ0 + yy / KZ
    cerca = np.clip((6.0 - zs) / 68.0, 0, 1) ** 1.8
    luz = np.zeros((PH_, PW), np.float32)
    for z in Z_FAROLES:
        for s in (-1, 1):
            c, f_ = a_px(s * 8.9, z)
            luz += np.exp(-(((xx - c) / (3.4 * KX)) ** 2 + ((yy - f_) / (3.4 * KZ)) ** 2))
    calida = np.array((1.0, 0.72, 0.4), np.float32)
    a = a * (0.5 + (0.45 * cerca + 0.8 * np.clip(luz, 0, 1))[..., None] * calida)      # 04/12: algo más de luz; era un gris apagado
    def mancha (x, z, r_, k, forma=1.0):
        c, f_ = a_px(x, z)
        rc, rf = int(r_ * KX * forma) + 2, int(r_ * KZ) + 2
        y0, y1, x0, x1 = max(0, f_ - rf), min(PH_, f_ + rf), max(0, c - rc), min(PW, c + rc)
        if y1 <= y0 or x1 <= x0:
            return
        my, mx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.hypot((mx - c) / (r_ * KX * forma), (my - f_) / (r_ * KZ))
        a[y0:y1, x0:x1] *= (1 - (1 - k) * np.clip(1 - d, 0, 1) ** 1.5)[..., None]
    for x, z, r_ in ((-4.0, -16.0, 1.5), (4.6, -35.0, 1.6), (-1.4, -53.0, 1.4)):
        mancha(x, z, r_ * 1.5, 0.8, 1.1)
        mancha(x, z, r_, 0.4)
    # Charcos de la última lluvia: oscuros, con el farol de al lado reflejado dentro.
    for x, z, rx, rz in ((-6.8, 0.0, 1.4, 0.8), (6.2, -12.5, 1.1, 0.7), (-7.2, -27.0, 1.6, 0.9), (2.0, -41.0, 1.2, 0.6), (7.0, -50.0, 1.3, 0.8)):
        c, f_ = a_px(x, z)
        d = np.hypot((xx - c) / (rx * KX), (yy - f_) / (rz * KZ)) * (0.9 + 0.2 * nube(PH_, PW, 30, 8))
        dentro = d < 1
        a[dentro] = a[dentro] * 0.62 + np.array((0.03, 0.03, 0.05), np.float32)      # agua: más oscura y fría, sin llegar a agujero
        lado = math.copysign(8.9, x)
        cf, ff = a_px(lado, min(Z_FAROLES, key=lambda zz: abs(zz - z)))
        brillo = np.exp(-(((xx - (c + (cf - c) * 0.35)) / (0.5 * KX)) ** 2 + ((yy - f_) / (0.25 * KZ)) ** 2)) * dentro
        a += brillo[..., None] * np.array((1.0, 0.75, 0.4), np.float32) * 0.9
    # Las rejillas del desagüe, a los lados.
    for z in (-4.0, -24.0, -44.0):
        for s_ in (-1, 1):
            c, f_ = a_px(s_ * 7.7, z)
            a[f_ - int(0.25 * KZ):f_ + int(0.25 * KZ), c - int(0.45 * KX):c + int(0.45 * KX)] = (0.06, 0.06, 0.06)
            for k in range(-int(0.4 * KX), int(0.4 * KX), 3):
                a[f_ - int(0.2 * KZ):f_ + int(0.2 * KZ), c + k] = (0.22, 0.21, 0.2)
    # Hojas secas de las palmeras, más hacia la derecha, que es donde están.
    for _ in range(260):
        x, z = random.uniform(-9.0, 9.0) ** 1 if random.random() < 0.4 else random.uniform(3.0, 9.0), random.uniform(PZ0, PZ1)
        c, f_ = a_px(x, z)
        if 2 <= c < PW - 6 and 2 <= f_ < PH_ - 3:
            a[f_:f_ + 2, c:c + random.randint(3, 6)] = np.array(random.choice(((0.36, 0.26, 0.12), (0.3, 0.3, 0.14), (0.42, 0.32, 0.16))), np.float32)
    return guardar('pista', np.clip(a, 0, 1), 88)

def tex_alcazar ():
    """La fachada entera (35 × 10 m), iluminada de abajo arriba: los dos cuerpos
    macizos con sus ventanas pequeñas y, en medio, las dos galerías de cinco arcos. Sin luz."""
    W, Hh = 1024, 320
    a = np.tile(foto('yellow_stone_wall', 128, 0xd8bc8c, 0.5), (3, 8, 1))[:Hh]
    for f in range(0, Hh, 20):                                           # las hiladas de sillar
        a[f:f + 1] *= 0.7
        for c in range((f // 20 % 2) * 22, W, 44):
            a[f:f + 20, c:c + 1] *= 0.78
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    foco = 0.5 + 0.7 * (yy / Hh) ** 1.4                                   # los focos, desde el suelo: más luz abajo
    a *= foco[..., None] * np.array((1.0, 0.86, 0.62), np.float32)
    fx = lambda x: (x + MA) / (2 * MA) * W
    fy = lambda y: (1 - y / HA) * Hh
    oscuro = np.array((0.1, 0.07, 0.05), np.float32)
    for piso, (y0, y1) in enumerate(((0.4, 4.2), (5.2, 8.8))):            # las dos galerías
        paso = 2 * MG / 5
        for k in range(5):
            cx = fx(-MG + paso * (k + 0.5))
            medio = (fx(paso) - fx(0)) * 0.36
            arco = ((np.abs(xx - cx) < medio) & (yy <= fy(y0)) & (yy >= fy(y1 - 1.0))) | ((((xx - cx) / medio) ** 2 + ((yy - fy(y1 - 1.0)) / (fy(y1 - 1.0) - fy(y1))) ** 2 < 1) & (yy <= fy(y1 - 1.0)))
            dentro = oscuro + np.array((0.5, 0.3, 0.1), np.float32) * np.clip(1 - np.abs(yy - fy(y0 + 1.2)) / 60.0, 0, 1)[..., None] * (0.5 if piso else 0.3)
            a[arco] = dentro[arco]
        if piso:                                                         # la balaustrada del piso alto
            a[int(fy(y0 + 0.9)):int(fy(y0)), int(fx(-MG)):int(fx(MG))] *= 0.8
    for s in (-1, 1):                                                    # las ventanas de los cuerpos macizos
        for x, y in ((11.0, 2.2), (14.6, 2.2), (11.0, 6.6), (14.6, 6.6), (12.8, 6.6)):
            c, f = int(fx(s * x)), int(fy(y))
            a[f - 12:f + 12, c - 7:c + 7] = oscuro
            a[f - 14:f - 12, c - 9:c + 9] *= 1.2
    a[:8] = np.clip(a[:8] * 1.2, 0, 1); a[8:12] *= 0.6                    # la cornisa
    return guardar('alcazar', np.clip(a, 0, 1), 90)

def tex_rio ():
    Hh = W = 256
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    b = np.sin(yy / 4.0 + 2.0 * np.sin(xx / 19.0)) * 0.5 + 0.5
    a = np.stack([0.02 + 0.03 * b, 0.03 + 0.04 * b, 0.06 + 0.06 * b], axis=-1)
    for _ in range(14):
        c, f = random.randrange(8, W - 8), random.randrange(0, Hh - 60)
        largo = random.randint(20, 50)
        a[f:f + largo, c:c + 2] += 0.6 * np.array(random.choice(((0.8, 0.5, 0.14), (0.7, 0.8, 1.0))), np.float32) * np.linspace(1, 0, largo, dtype=np.float32)[:, None, None]
    return guardar('rio-ozama', np.clip(a, 0, 1), 88)

def tex_colonial ():
    """Una casa colonial de noche: muro encalado apenas visible, y las puertas y ventanas con luz. Sin luz."""
    a = lienzo(128, 256, (0.2, 0.17, 0.14)) + ruido(128, 256, 0.02)[..., None]
    for k in range(4):
        cx = k * 64 + 32
        luz = random.random() < 0.6
        a[60:128, cx - 12:cx + 12] = (np.array((1.0, 0.7, 0.34)) * random.uniform(0.6, 1.0)) if luz else (0.05, 0.04, 0.04)
        a[60:128, cx - 1:cx + 1] = (0.1, 0.06, 0.04)
        a[14:40, cx - 8:cx + 8] = (np.array((1.0, 0.7, 0.34)) * random.uniform(0.3, 0.8)) if random.random() < 0.4 else (0.05, 0.04, 0.04)
    a[:6] = (0.3, 0.26, 0.2)
    return guardar('colonial-noche', np.clip(a, 0, 1), 88)

PISTA = material('pista', tex_pista(), rug=0.8)
LOSA = material('losa', de_polyhaven('concrete_floor_worn_001', 512, 0x4c463c, 0.5), rug=0.9)
ALCAZAR = material('alcazar', tex_alcazar(), rug=0.9)
CORAL = material('piedra-coral', de_polyhaven('yellow_stone_wall', 512, 0x76684e, 0.5), rug=0.95)
COLONIAL = material('colonial-noche', tex_colonial(), rug=0.9)
RIO = material('rio', tex_rio(), rug=0.1)
TEJA = material('teja', de_polyhaven('ceramic_roof_01', 256, 0x4e3428, 0.8), rug=0.9)
AZOTEA = material('azotea', tex_azotea((0.14, 0.13, 0.13)))
# OJO: los colores lisos van en LINEAL.
HIERRO = material('hierro', color=(0.03, 0.03, 0.035), rug=0.5)
BRONCE = material('bronce', color=(0.04, 0.06, 0.05), rug=0.5)
PIEDRA = material('piedra', color=(0.2, 0.17, 0.12), rug=0.9)
FAROL = material('brillo-farol', color=(1.0, 0.72, 0.36), emite=2.6)
FOCO = material('brillo-foco', color=(1.0, 0.86, 0.6), emite=2.4)
HAZ = material('brillo-haz', color=(0.72, 0.84, 1.0), emite=1.2, alfa=0.45)           # los rayos del Faro
CRUZ = material('brillo-cruz', color=(0.86, 0.92, 1.0), emite=1.6, alfa=0.6)
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
BOMBILLA = material('brillo-bombilla', color=(1.0, 0.82, 0.5), emite=3.0)
VELA = material('brillo-vela', color=(1.0, 0.6, 0.25), emite=2.4)
MANTEL = material('mantel', color=(0.6, 0.56, 0.5), rug=0.9)
MADERA = material('madera-silla', color=(0.12, 0.06, 0.03), rug=0.8)
SOMBRILLAS = [material(f'brillo-sombrilla-{i}', color=c, emite=0.35) for i, c in enumerate([(0.75, 0.12, 0.08), (0.9, 0.82, 0.6), (0.08, 0.3, 0.2)])]
BANDERA_RD = [material(f'brillo-bandera-rd-{i}', color=c, emite=0.5) for i, c in enumerate([(0.0, 0.12, 0.5), (0.8, 0.04, 0.06), (0.95, 0.95, 0.95)])]
FRUTA = [material(f'brillo-fruta-{i}', color=c, emite=0.4) for i, c in enumerate([(1.0, 0.55, 0.05), (0.9, 0.85, 0.1), (0.3, 0.6, 0.08), (0.75, 0.08, 0.05)])]
TELAS = [material(f'tela-{i}', color=c, rug=0.9) for i, c in enumerate([(0.3, 0.05, 0.04), (0.3, 0.26, 0.2), (0.05, 0.12, 0.2)])]
PALMA = [material(f'palma-{i}', color=c, rug=1.0) for i, c in enumerate([(0.02, 0.06, 0.03), (0.03, 0.08, 0.035)])]
HOJAS = [material(f'hojas-{i}', color=c, rug=1.0) for i, c in enumerate([(0.02, 0.05, 0.03), (0.03, 0.07, 0.035)])]
TRONCO = material('tronco', color=(0.05, 0.04, 0.03))
MONTE_L = material('monte-lejos', color=(0.04, 0.05, 0.08), rug=1.0)
TORRES = [material('t-noche-0', tex_oficina('sd-of-0', (0.16, 0.16, 0.2), (0.05, 0.08, 0.14))), material('t-noche-1', tex_vidrio('sd-0', (0.06, 0.09, 0.16)))]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.2, 0.18, 0.3)), (0.08, (0.12, 0.12, 0.26)), (0.3, (0.05, 0.07, 0.2)), (1.0, (0.015, 0.025, 0.1))],
    (SOL[0], SOL[2]), 0.6, (0.1, 0.1, 0.16), ((0.26, 0.26, 0.36), (0.1, 0.11, 0.2)), cuanta_nube=0.34), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. LA PLAZA
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-90, 90), (-200, 96))
PL0, PL1, PLZ0, PLZ1 = -46.0, 40.0, -112.0, 110.0                                    # la plaza: de las Atarazanas (izquierda) a la muralla (derecha)
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
suelo('GN', LOSA, PL0, PX0, PLZ0, PLZ1, 0.0, 2.8)
suelo('GN', LOSA, PX1, PL1, PLZ0, PLZ1, 0.0, 2.8)
suelo('GN', LOSA, PX0, PX1, PZ1, PLZ1, 0.0, 2.8)
suelo('GN', LOSA, PX0, PX1, PLZ0, PZ0, 0.0, 2.8)
def farol (x, z, alto=4.6):
    """El farol colonial: fuste de hierro y la linterna de cuatro cristales, encendida."""
    torno('EV', HIERRO, en(x, z), [(0.22, 0.0), (0.16, 0.5), (0.07, 0.8), (0.06, alto)], lados=6, tapas=(False, False))
    cubo('EP', FAROL, P(x, z, alto + 0.3), (0.36, 0.36, 0.5))
    torno('EV', HIERRO, en(x, z, alto + 0.55), [(0.3, 0.0), (0.0, 0.3)], lados=4, tapas=(False, False))
for z in Z_FAROLES:
    farol(-9.5, z)
    if abs(z - BASE[1]) > 9.0:
        farol(9.5, z)
# 04/12 (lavado: «los lados estaban vacíos y a oscuras»). Lo que se ve jugando de
# los lados es solo el fondo (z de -38 a -62, |x| de 9,5 a 14): ahí va la vida de
# la plaza de noche, que es la de verdad: las terrazas de las Atarazanas con sus
# mesas, velas y sombrillas, guirnaldas de bombillas de farol a farol, un carrito
# de frutas y dos banderas dominicanas que dicen dónde estamos.
def guirnalda (x, z0, z1, y0=4.2, cae=0.7):
    pasos = max(2, int(abs(z1 - z0) / 0.8))
    prev = None
    for i in range(pasos + 1):
        t = i / pasos
        p = P(x, z0 + (z1 - z0) * t, y0 - cae * 4 * t * (1 - t))
        if prev is not None:
            barra('EV', HIERRO, prev, p, 0.02)
        if 0 < i < pasos:
            cubo('EP', BOMBILLA, p - V((0, 0, 0.1)), (0.1, 0.1, 0.13))
        prev = p
for s_ in (-1, 1):
    zs = [z for z in Z_FAROLES if s_ < 0 or abs(z - BASE[1]) > 9.0]
    for a_, b_ in zip(zs, zs[1:]):
        if abs(a_ - b_) < 14.0:
            guirnalda(s_ * 9.5, a_, b_)
def mesa (x, z):
    torno('EV', MADERA, en(x, z), [(0.06, 0.0), (0.06, 0.72)], lados=6, tapas=(False, False))
    torno('EV', MANTEL, en(x, z, 0.72), [(0.0, 0.0), (0.42, 0.0), (0.46, -0.18)], lados=10, tapas=(False, False))
    cubo('EP', VELA, P(x, z, 0.8), (0.07, 0.07, 0.1))
    for t in (0.0, math.pi):
        cx, cz = x + 0.7 * math.cos(t), z + 0.7 * math.sin(t) * 0.3 + (0.0 if t == 0.0 else 0.0)
        cubo('EV', MADERA, P(x + 0.7 * math.cos(t + 0.4), z + 0.7 * math.sin(t + 0.4), 0.45), (0.4, 0.4, 0.06))
        barra('EV', MADERA, P(x + 0.7 * math.cos(t + 0.4) + 0.18 * math.cos(t), z + 0.7 * math.sin(t + 0.4), 0.45), P(x + 0.7 * math.cos(t + 0.4) + 0.2 * math.cos(t), z + 0.7 * math.sin(t + 0.4), 0.95), 0.05)
def sombrilla (x, z, mat):
    barra('EV', MADERA, P(x, z, 0.0), P(x, z, 2.3), 0.05)
    torno('EP', mat, en(x, z, 2.3), [(1.3, 0.0), (0.0, 0.55)], lados=8, tapas=(False, False))
for k, z in enumerate((-40.0, -44.5, -49.0, -53.5, -58.0)):
    for x in (-11.0, -13.6):
        mesa(x, z + (0.8 if x < -12 else 0.0))
    sombrilla(-12.3, z + 0.4, SOMBRILLAS[k % 3])
guirnalda(-14.8, -38.0, -60.0, y0=3.0, cae=0.4)                                       # la de la terraza, a lo largo
# El carrito de frutas, a la derecha, entre la base y el fondo.
CX_, CZ_ = 10.6, -55.0
caja('EV', MADERA, CX_ - 0.6, CX_ + 0.6, CZ_ - 1.0, CZ_ + 1.0, 0.45, 1.0, baldosa=1.0)
for dz in (-0.9, 0.9):
    torno('EV', HIERRO, en(CX_ + 0.65, CZ_ + dz, 0.35) @ M.Rotation(math.pi / 2, 4, 'Y'), [(0.35, -0.04), (0.35, 0.04)], lados=10)
for i in range(18):
    cubo('EP', FRUTA[i % 4], P(CX_ + random.uniform(-0.45, 0.45), CZ_ + random.uniform(-0.85, 0.85), 1.08), (0.18, 0.18, 0.16))
sombrilla(CX_, CZ_, SOMBRILLAS[0])
def bandera_rd (x, z):
    """La bandera dominicana: cuatro cuarteles, azul y rojo cruzados, con la cruz blanca."""
    barra('EV', HIERRO, P(x, z, 0.0), P(x, z, 5.4), 0.07)
    s_ = math.copysign(1, x)
    an, al = 1.6, 1.0
    for cx, cy, mat in ((0, 1, 0), (1, 1, 1), (0, 0, 1), (1, 0, 0)):
        cubo('EP', BANDERA_RD[mat], P(x + s_ * (0.08 + an / 4 + cx * an / 2), z, 5.2 - al / 4 - (1 - cy) * al / 2), (an / 2 - 0.08, 0.03, al / 2 - 0.08))
    cubo('EP', BANDERA_RD[2], P(x + s_ * (0.08 + an / 2), z - 0.01, 5.2 - al / 2), (an, 0.04, 0.14))
    cubo('EP', BANDERA_RD[2], P(x + s_ * (0.08 + an / 2), z - 0.01, 5.2 - al / 2), (0.14, 0.04, al))
bandera_rd(-10.2, -61.0)
bandera_rd(10.2, -61.0)
# La estatua de Nicolás de Ovando, a la izquierda.
OX, OZ = -15.0, -34.0
viga('P', CORAL, OX - 1.6, OX + 1.6, OZ - 1.6, OZ + 1.6, 0.0, 0.5, u_m=2.0, techo=CORAL)
viga('P', CORAL, OX - 1.0, OX + 1.0, OZ - 1.0, OZ + 1.0, 0.5, 3.0, u_m=2.0, techo=CORAL)
elipsoide('EV', BRONCE, en(OX, OZ, 4.1), (0.42, 0.36, 1.1))
elipsoide('EV', BRONCE, en(OX, OZ, 5.36), (0.2, 0.2, 0.24))
cubo('EP', FOCO, P(OX, OZ + 2.2, 0.16), (0.4, 0.3, 0.2))
# La muralla, a la derecha, con sus cañones mirando al río.
MX = 26.0
z = 30.0
while z > -76.0:
    z1 = max(-76.0, z - 22.0)
    caja('P', CORAL, MX, MX + 2.4, z1 + 0.2, z - 0.2, 0.0, 1.5, techo=CORAL, baldosa=3.0)
    z = z1
for z in (-8.0, -22.0, -62.0):
    bloque('EV', PIEDRA, en(MX - 1.4, z, 0.0), (1.0, 1.4, 0.6), mella=0.02)
    barra('EV', BRONCE, P(MX - 2.0, z, 0.9), P(MX + 0.6, z, 1.2), 0.36)
for z in (-14.0, -52.0, 4.0):
    palmera('EV', TRONCO, PALMA, 18.0, z, alto=8.0)
# El ruedo de la base alien.
torno('P', CORAL, en(BASE[0], BASE[1]), [(5.2, -0.1), (5.2, 0.34), (4.8, 0.34), (4.8, 0.05)], lados=28, u_rep=10, v_m=1.5, tapas=(False, False))
RUEDO = material('ruedo', imagen_de(LOSA), rug=0.9)
cara('P', RUEDO, [P(BASE[0] + 4.8 * math.cos(2 * math.pi * i / 28), BASE[1] + 4.8 * math.sin(2 * math.pi * i / 28), 0.05) for i in range(28)], hacia=ARRIBA, baldosa=3.0)
for i in range(28):
    a0, a1 = 2 * math.pi * i / 28, 2 * math.pi * (i + 1) / 28
    cara('EP', VERDE, [P(BASE[0] + r * math.cos(a_), BASE[1] + r * math.sin(a_), 0.08) for r, a_ in ((4.5, a0), (4.5, a1), (4.3, a1), (4.3, a0))], hacia=ARRIBA)

# ==================================================================================
# 3. EL ALCÁZAR DE COLÓN
# ==================================================================================
FONDO_A = 12.0
cara('EP', ALCAZAR, [P(-MA, ZF, 0.0), P(MA, ZF, 0.0), P(MA, ZF, HA), P(-MA, ZF, HA)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=V((0, -1, 0)))
caja('P', CORAL, -MA, MA, ZF - FONDO_A, ZF - 0.05, 0.0, HA, techo=AZOTEA, baldosa=4.0)
for s in (-1, 1):                                                                    # los dos cuerpos macizos sobresalen un poco de las galerías
    viga('P', CORAL, min(s * MG, s * MA), max(s * MG, s * MA), ZF, ZF + 0.6, 0.0, 0.5, u_m=2.0, techo=CORAL)
viga('P', CORAL, -MG - 0.4, MG + 0.4, ZF, ZF + 1.6, 0.0, 0.4, u_m=2.0, techo=CORAL)   # la grada de la galería
for k in range(6):                                                                   # las columnas de las dos galerías, de bulto
    x = -MG + 2 * MG / 5 * k
    for y0, y1 in ((0.4, 3.2), (5.2, 7.8)):
        barra('EV', PIEDRA, P(x, ZF + 0.3, y0), P(x, ZF + 0.3, y1), 0.34)
for x in np.arange(-MA + 2.0, MA, 4.0):                                              # los focos que lo alumbran, en el suelo
    cubo('EP', FOCO, P(float(x), ZF + 3.0, 0.14), (0.5, 0.3, 0.2))
print('ALCÁZAR', HA, 'm de alto;', 2 * MA, 'de ancho')

comprobar_paso(('E', 'EP', 'P', 'EV', 'GN'))

# ==================================================================================
# 4. LO QUE SOLO SE VE EN EL VUELO: LAS ATARAZANAS, EL RÍO Y EL FARO CON SU CRUZ
# ==================================================================================
def casa (x0, x1, z0, z1, alto, hacia_x):
    caja('T', CORAL, x0, x1, z0, z1, 0.0, alto, techo=AZOTEA, baldosa=4.0)
    x = x1 if hacia_x > 0 else x0
    cara('CP', COLONIAL, [P(x + hacia_x * 0.05, z1 if hacia_x > 0 else z0, 0.0), P(x + hacia_x * 0.05, z0 if hacia_x > 0 else z1, 0.0), P(x + hacia_x * 0.05, z0 if hacia_x > 0 else z1, min(alto, 5.0)), P(x + hacia_x * 0.05, z1 if hacia_x > 0 else z0, min(alto, 5.0))],
         uvs=[(0, 0), (max(1, round(abs(z1 - z0) / 10.0)), 0), (max(1, round(abs(z1 - z0) / 10.0)), 1), (0, 1)], hacia=V((hacia_x, 0, 0)))
z = PLZ1
while z > PLZ0:                                                                      # las Atarazanas: la hilera de casas con terraza, a la izquierda
    z1 = max(PLZ0, z - random.choice((12.0, 16.0, 20.0)))
    casa(PL0 - 14.0, PL0, z1 + 0.2, z - 0.2, random.choice((5.0, 6.5, 8.0)), 1)
    if random.random() < 0.7:                                                        # su toldo y su luz
        cara('T', random.choice(TELAS), [P(PL0, z1 + 1.0, 3.2), P(PL0, z - 1.0, 3.2), P(PL0 + 3.0, z - 1.0, 2.6), P(PL0 + 3.0, z1 + 1.0, 2.6)], hacia=ARRIBA)
        cubo('CP', FAROL, P(PL0 + 1.6, (z + z1) / 2, 2.4), (0.3, 0.3, 0.3))
    z = z1
suelo('G', LOSA, -1500.0, PL0, -1500.0, 1500.0, 0.0, 6.0)
suelo('G', LOSA, PL0, PL1, PLZ1, 1500.0, 0.0, 6.0)
suelo('G', LOSA, PL0, PL1, -1500.0, PLZ0, 0.0, 6.0)
RX0, RX1 = PL1 + 14.0, PL1 + 330.0                                                    # el Ozama, a la derecha, bajo la muralla
rect('CP', RIO, RX0, RX1, -3200.0, 3200.0, -8.0, 40.0)
z = -700.0
while z < 700.0:                                                                     # el paredón del río
    caja('T', CORAL, PL1, RX0, z + 0.3, z + 59.7, -9.0, 0.0, techo=LOSA, baldosa=5.0)
    z += 60.0
suelo('G', LOSA, RX1, 1500.0, -1500.0, 1500.0, 0.0, 6.0)
n_ed = 0
for gx in np.arange(-1250.0, PL0 - 20.0, 30.0):                                      # la ciudad colonial, baja, de tejados
    for gz in np.arange(-900.0, 900.0, 30.0):
        if random.random() < 0.22:
            continue
        cx, cz = gx + 15, gz + 15
        a = random.uniform(9.0, 12.0)
        alto = random.choice((5.0, 6.5, 8.0)) if cx > -500.0 else random.choice((12.0, 20.0, 40.0, 70.0))
        if cx > -500.0:
            casa(cx - a, cx + a, cz - a, cz + a, alto, random.choice((-1, 1)))
        else:
            caja('CP', random.choice(TORRES), cx - a, cx + a, cz - a, cz + a, 0.0, alto, techo=AZOTEA, baldosa=17.0)
        n_ed += 1
for gx in np.arange(RX1 + 20.0, 1250.0, 36.0):                                       # la otra orilla
    for gz in np.arange(-900.0, 900.0, 36.0):
        if random.random() < 0.5 and math.hypot(gx - 760.0, gz + 300.0) > 150.0:
            casa(float(gx), float(gx) + 22.0, float(gz), float(gz) + 22.0, random.choice((5.0, 8.0)), -1)
            n_ed += 1
print('EDIFICIOS', n_ed)
# El Faro a Colón: la mole de hormigón en cruz tumbada, y sus rayos subiendo a pintar la cruz en las nubes.
FX_, FZ_ = 760.0, -300.0
caja('T', CORAL, FX_ - 20.0, FX_ + 20.0, FZ_ - 105.0, FZ_ + 105.0, 0.0, 30.0, baldosa=8.0)
caja('T', CORAL, FX_ - 60.0, FX_ + 60.0, FZ_ + 40.0, FZ_ + 70.0, 0.0, 30.0, baldosa=8.0)
Y_NUBE = 900.0
for dz in np.arange(-100.0, 101.0, 25.0):
    barra('CP', HAZ, P(FX_, FZ_ + dz, 30.0), P(FX_, FZ_ + dz * 3.4, Y_NUBE), 1.6)
for dx in (-50.0, 0.0, 50.0):
    barra('CP', HAZ, P(FX_ + dx, FZ_ + 55.0, 30.0), P(FX_ + dx * 3.4, FZ_ + 55.0 * 3.4, Y_NUBE), 1.6)
barra('CP', CRUZ, P(FX_, FZ_ - 340.0, Y_NUBE), P(FX_, FZ_ + 340.0, Y_NUBE), 9.0)
barra('CP', CRUZ, P(FX_ - 190.0, FZ_ + 187.0, Y_NUBE), P(FX_ + 190.0, FZ_ + 187.0, Y_NUBE), 9.0)
for cx, cz, radio, alto in ((-1900.0, -1900.0, 1000.0, 120.0), (1900.0, 1900.0, 1000.0, 80.0)):
    monte('T', MONTE_L, cx, cz, radio, alto, y0=0.0, seg=16, anillos=4, pico=0.7)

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
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-santodomingo', ['P', 'GN', 'EV', 'EP']), ('lugar-santodomingo-ciudad', ['G', 'T', 'CP'])],
    # Noche, la receta de Chongqing: una luna azulada, poco cielo y la escala alta.
    sol_hacia=SOL, sol_color=(0.7, 0.8, 1.0), sol_fuerza=2.4, sol_ancho=6.0, cielo_fuerza=0.12, cielo_altura=30, cielo_giro=150,
    escala=1.5, satura=0.8, no_alumbran=('CP',), suaves=('monte-lejos',), fundir=True)
