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
from vida import *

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
    zz = PZ0 + np.arange(PH_, dtype=np.float32)[:, None] / KZ
    t = np.clip(np.maximum((PZ0 + 5 - zz) / 5, (zz - (PZ1 - 6)) / 6), 0, 1)[..., None]               # las puntas, a la penumbra de alrededor
    return guardar('pista', np.clip(a * (1 - 0.4 * t), 0, 1), 88)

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
    [(0.0, (0.62, 0.36, 0.3)), (0.06, (0.4, 0.26, 0.36)), (0.16, (0.2, 0.2, 0.42)), (0.4, (0.08, 0.12, 0.32)), (1.0, (0.025, 0.045, 0.17))],
    (SOL[0], SOL[2]), 0.6, (0.1, 0.1, 0.16), ((0.26, 0.26, 0.36), (0.1, 0.11, 0.2)), cuanta_nube=0.34), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. LA PLAZA (rehecha el 14/12: alrededor todo era un llano gris)
# ==================================================================================
# La plaza de verdad: a la izquierda (poniente) la hilera de las Atarazanas, con sus
# terrazas; a la derecha la muralla baja sobre el Ozama; jardines con palmeras y framboyanes.
config_suelo(-1500, 1500, -1500, 1500, (-60, 70), (-120, 60))
LM = Linea([(58, 420), (46, 240), (33, 120), (29, 50), (27.5, 0), (29, -50), (34, -100), (46, -170), (70, -300), (110, -520)])      # la muralla del río, que no va recta
LA = Linea([(-70, 300), (-52, 170), (-42, 90), (-38.5, 30), (-39.5, -30), (-43, -90), (-52, -160), (-60, -260)])                    # el pie de las Atarazanas
X0, X1, ZA0, ZA1 = -120.0, 60.0, -200.0, 140.0
def tex_alrededor ():
    """La plaza entera en planta, con las mismas losas, los caminos gastados y la luz que echan farolas y terrazas."""
    W, Hh = 1024, 1792
    kx, kz = W / (X1 - X0), Hh / (ZA1 - ZA0)
    a = ajedrez_suelo(Hh, W, kx, kz, [(0.62, 0.55, 0.44), (0.56, 0.47, 0.4), (0.5, 0.47, 0.42)], 0.12, 1.7, 1.1, 0.4)
    q = Huellas(a, X0, X1, ZA0, ZA1)
    mx, mz = q.malla()
    for z in np.arange(PZ1 - 4.0 - 120.0, ZA1, 10.0):                                   # las bandas de basalto siguen hacia los lados
        a *= (1 - 0.5 * np.clip((0.4 - np.abs(mz - z)) * 6, 0, 1) * (np.abs(mx) < 34))[..., None]
    n = lambda cy, cx: nube(Hh, W, cy, cx) * 0.6 + nube(Hh, W, cy * 3, cx * 3) * 0.4
    verde = np.clip((n(50, 30) - 0.66) * 6, 0, 1)[..., None]                            # la hierba entre las juntas
    a = q.a = a * (1 - 0.5 * verde) + np.array((0.2, 0.24, 0.12), np.float32) * 0.5 * verde
    luz = np.zeros((Hh, W), np.float32)
    for x, z, r, f in LUCES:
        c, f_ = q.px(x, z)
        t = q.trozo(x, z, r * 2.4)
        if t:
            luz[t[0]] += f * np.exp(-((t[1] / r) ** 2 + (t[2] / r) ** 2))
    a = a * (np.array((0.5, 0.44, 0.46), np.float32) + np.clip(luz, 0, 1.1)[..., None] * np.array((1.0, 0.7, 0.38), np.float32))
    return guardar('alrededor', np.clip(a, 0, 1), 86)
LUCES = [(s * 9.5, z, 4.5, 0.8) for z in Z_FAROLES for s in (-1, 1)]
for s in np.arange(-110, 130, 9.0):                                                     # las terrazas y los balcones encendidos
    LUCES.append((*LA.C(s, 4.0), random.uniform(5, 8), random.uniform(0.5, 1.0)))
for s in np.arange(-90, 130, 17.0):
    LUCES.append((*LM.C(s, -3.0), 5.0, 0.7))
LUCES += [(x, z, 9.0, 0.55) for x, z in ((0, 26), (-9, 44), (10, 60), (0, 84), (-16, 100), (16, 40), (-20, 8), (20, 0))]
LUCES += [(x, ZF + 5.0, 8.0, 0.9) for x in np.arange(-16, 17, 8.0)]
ALREDEDOR = material('alrededor', tex_alrededor(), rug=0.9)
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
xs = [X0, -90, -70, PX0, PX1, 22]; zs = [ZA0, -150, -110, PZ0, PZ1, 50, 95, ZA1]
uv_a = lambda x, z: ((x - X0) / (X1 - X0), 1 - (z - ZA0) / (ZA1 - ZA0))
for x0, x1 in zip(xs, xs[1:]):
    for z0, z1 in zip(zs, zs[1:]):
        if not (x0 == PX0 and z0 == PZ0):
            cara('GN', ALREDEDOR, [P(x0, z1), P(x1, z1), P(x1, z0), P(x0, z0)], uvs=[uv_a(x0, z1), uv_a(x1, z1), uv_a(x1, z0), uv_a(x0, z0)], hacia=ARRIBA)
borde_rio = [LM.C(s, 1.7) for s in np.arange(-215.0, 165.0, 9.0)]                        # hasta la muralla y ni un paso más: detrás cae el paredón al río
for (xa, za), (xb, zb) in zip(borde_rio, borde_rio[1:]):
    q = [(22, za), (xa, za), (xb, zb), (22, zb)]
    if min(za, zb) > ZA0 and max(za, zb) < ZA1:
        cara('GN', ALREDEDOR, [P(*e) for e in q], uvs=[uv_a(*e) for e in q], hacia=ARRIBA)
CAL = material('calle-oscura', de_polyhaven('cobblestone_floor_04', 512, 0x241f22, 0.8), rug=0.9)
def farol (x, z, alto=4.6, g='EV', gp='EP'):
    """El farol colonial: fuste de hierro y la linterna de cuatro cristales, encendida."""
    torno(g, HIERRO, en(x, z), [(0.22, 0.0), (0.16, 0.5), (0.07, 0.8), (0.06, alto)], lados=6, tapas=(False, False))
    cubo(gp, FAROL, P(x, z, alto + 0.3), (0.36, 0.36, 0.5))
    torno(g, HIERRO, en(x, z, alto + 0.55), [(0.3, 0.0), (0.0, 0.3)], lados=4, tapas=(False, False))
for z in Z_FAROLES:
    farol(-9.5, z)
    if abs(z - BASE[1]) > 9.0:
        farol(9.5, z)
@vivo('cuelga')
def guirnalda_luz (a, b, cae=0.7, g='EV', gp='EP', paso=0.8):
    n = max(3, int((b - a).length / paso))
    prev = None
    for i in range(n + 1):
        t = i / n
        p = a.lerp(b, t) - V((0, 0, cae * 4 * t * (1 - t)))
        if prev is not None:
            barra(g, HIERRO, prev, p, 0.025)
        if 0 < i < n:
            cubo(gp, BOMBILLA, p - V((0, 0, 0.1)), (0.11, 0.11, 0.14))
        prev = p
for s_ in (-1, 1):
    zs = [z for z in Z_FAROLES if s_ < 0 or abs(z - BASE[1]) > 9.0]
    for a_, b_ in zip(zs, zs[1:]):
        if abs(a_ - b_) < 14.0:
            guirnalda_luz(P(s_ * 9.5, a_, 4.2), P(s_ * 9.5, b_, 4.2))
# --- las terrazas: las de aquí al lado y las de las Atarazanas -------------------------
def mesa_vela (x, z, g='EV', gp='EP'):
    torno(g, MANTEL, en(x, z), [(0.24, 0), (0.05, 0.05), (0.05, 0.7), (0.42, 0.72), (0.46, 0.55)], lados=9, tapas=(False, False))
    torno(g, MANTEL, en(x, z, 0.72), [(0.42, 0), (0.0, 0.01)], lados=9, tapas=(False, False))
    cubo(gp, VELA, P(x, z, 0.8), (0.08, 0.08, 0.12))
    g0 = random.random() * 6.28
    for k in range(random.randint(2, 4)):
        an = g0 + k * 1.7 + random.uniform(-0.2, 0.2)
        m4 = en(x + 0.8 * math.cos(an), z + 0.8 * math.sin(an), 0, -an)
        q = lambda a, b, c: m4 @ V((a, b, c))
        cubo(g, MADERA, q(0, 0, 0.45), (0.4, 0.4, 0.06), -an); cubo(g, MADERA, q(0.18, 0, 0.72), (0.05, 0.4, 0.5), -an)
        for sx in (-0.16, 0.16):
            for sy in (-0.16, 0.16):
                barra(g, MADERA, q(sx, sy, 0), q(sx, sy, 0.45), 0.04)
def parasol (x, z, mat, g='EV', gp='EP', r=1.5):
    m4 = en(x, z, 0, random.random(), (random.uniform(-0.06, 0.06), random.uniform(-0.06, 0.06)))
    q = lambda a, b, c: m4 @ V((a, b, c))
    barra(g, MADERA, q(0, 0, 0), q(0, 0, 2.9), 0.07)
    for i in range(8):
        a0, a1 = i / 8 * 6.283, (i + 1) / 8 * 6.283
        p = lambda rr, an, h: q(rr * math.cos(an), rr * math.sin(an), h)
        cara(gp, mat if i % 2 else SOMBRILLAS[1], [p(0, 0, 2.85), p(r, a0, 2.3), p(r * 0.95, (a0 + a1) / 2, 2.14), p(r, a1, 2.3)], hacia=ARRIBA)
for k, z in enumerate((-37.0, -41.5, -46.5, -51.0, -56.5)):
    x = -12.6 + random.uniform(-0.5, 0.3)
    mesa_vela(-11.2 + random.uniform(-0.2, 0.3), z + random.uniform(-0.5, 0.5)); mesa_vela(x - 1.7, z + 1.2)
    parasol(x, z + 0.4, SOMBRILLAS[k % 3])
for s in np.arange(-70, 120, 6.4):
    for o in (3.2, 6.6):
        if random.random() < 0.8:
            x, z = LA.C(float(s) + random.uniform(-1, 1), o)
            cerca = -70 < z < 10 and x > -30
            mesa_vela(x, z, 'EV' if cerca else 'T', 'EP' if cerca else 'CP')
            if random.random() < 0.6:
                parasol(x + 0.3, z + 0.9, random.choice(SOMBRILLAS), 'T', 'CP', 1.7)
for s in np.arange(-70, 115, 15.0):
    guirnalda_luz(P(*LA.C(float(s), 1.0), 4.0), P(*LA.C(float(s) + 7.5, 9.0), 3.6), 0.6, 'T', 'CP', 1.2)
    guirnalda_luz(P(*LA.C(float(s) + 7.5, 9.0), 3.6), P(*LA.C(float(s) + 15.0, 1.0), 4.0), 0.6, 'T', 'CP', 1.2)
# --- jardines con sus palmeras, y el framboyán ------------------------------------------
NOCHE_V = [material(f'verde-noche-{i}', color=c, rug=1.0) for i, c in enumerate([(0.03, 0.09, 0.03), (0.05, 0.12, 0.035), (0.07, 0.13, 0.04)])]
FRAM = [material(f'framboyan-{i}', color=c, rug=1.0) for i, c in enumerate([(0.42, 0.06, 0.02), (0.5, 0.11, 0.03), (0.06, 0.11, 0.03)])]
HIERBA = material('hierba', de_polyhaven('leafy_grass', 256, 0x4a6030, 0.9), rug=1.0)
for x, z, rx, rz, giro in ((19.0, -16.0, 5.4, 8.5, 0.12), (20.5, -64.0, 5.0, 7.0, -0.1), (-24.0, -14.0, 6.0, 8.0, -0.15), (-25.0, -60.0, 5.5, 9.0, 0.1), (20.0, 22.0, 5.5, 10.0, 0.0), (-23.0, 26.0, 6.0, 9.5, 0.1), (18.5, 55.0, 6.0, 9.0, 0.2), (-25.0, 60.0, 6.5, 9.0, -0.1)):
    parterre('EV' if z < 10 else 'T', CORAL, HIERBA, x, z, rx, rz, giro, 0.45, 4, 5)
    g = 'EV' if z < 10 else 'T'
    for _ in range(2):
        palma_rica(g, x + random.uniform(-0.5, 0.5) * rx, z + random.uniform(-0.6, 0.6) * rz, 0.4, random.uniform(7, 11), random.random() * 6.28, random.uniform(0.4, 1.6), hojas=13, largo=3.0)
    if random.random() < 0.6:
        copudo(g, x + random.uniform(-0.3, 0.3) * rx, z + random.choice((-0.5, 0.5)) * rz, 0.4, random.uniform(1.0, 1.4), 2 if g == 'EV' else 1, FRAM, ancho=1.5)
    for k in range(3):
        an = random.random() * 6.28
        banco(g, x + (rx + 1.0) * math.cos(an), z + (rz + 1.0) * math.sin(an), -an + math.pi, 0.0, MADERA)
for x, z in ((10.2, -6.0), (10.0, -33.5), (-10.4, -8.0), (-10.2, -24.0), (10.3, -62.0)):
    maceta('EV', x, z, 0.0, 0.42, 'flor'); maceta('EV', x + math.copysign(0.9, x), z + 0.6, 0.0, 0.34, 'palma')
# El carrito de frutas, a la derecha, entre la base y el fondo.
puesto('EV', 11.4, -55.5, 0.15, 0.0, mt('v-tela-5')); cajas('EV', 10.4, -58.4, 0.0, 4)
def bandera_rd (x, z):
    """La bandera dominicana: cuatro cuarteles, azul y rojo cruzados, con la cruz blanca."""
    barra('EV', HIERRO, P(x, z, 0.0), P(x, z, 6.4), 0.09)
    s_ = math.copysign(1, x)
    an, al = 2.4, 1.5
    for cx, cy, mat in ((0, 1, 0), (1, 1, 1), (0, 0, 1), (1, 0, 0)):
        cubo('EP', BANDERA_RD[mat], P(x + s_ * (0.08 + an / 4 + cx * an / 2), z - 0.1 * math.sin(cx * 2), 6.2 - al / 4 - (1 - cy) * al / 2), (an / 2 - 0.08, 0.03, al / 2 - 0.08), 0.12 * (1 - 2 * cx))
    cubo('EP', BANDERA_RD[2], P(x + s_ * (0.08 + an / 2), z - 0.04, 6.2 - al / 2), (an, 0.04, 0.2))
    cubo('EP', BANDERA_RD[2], P(x + s_ * (0.08 + an / 2), z - 0.04, 6.2 - al / 2), (0.2, 0.04, al))
bandera_rd(-10.2, -62.0)
bandera_rd(10.2, -66.0)
# La guerra: sacos junto a la línea, una calesa volcada, cascotes y un coche quemado.
sacos('EV', -9.0, 2.2, 0.3, mat=MANTEL); sacos('EV', 9.1, 1.6, -0.3, mat=MANTEL)
coche_vivo('EV', 11.2, -23.5, 0.7, quemado=True); escombro('EV', [PIEDRA], 10.6, -28.0, 1.8, 12)
escombro('EV', [PIEDRA], -11.0, -66.0, 2.4, 16); cajas('EV', -11.5, -20.0, 0.0, 5, MADERA)
# La estatua de Nicolás de Ovando, a la izquierda, sobre sus gradas.
OX, OZ = -15.5, -31.0
for r, h0, h1 in ((2.7, 0.0, 0.25), (2.1, 0.25, 0.5)):
    viga('P', CORAL, OX - r, OX + r, OZ - r, OZ + r, h0, h1, u_m=2.0, techo=CORAL)
torno('P', CORAL, en(OX, OZ, 0.5, math.pi / 4), [(1.6, 0), (1.35, 0.3), (1.2, 0.4), (1.15, 2.3), (1.4, 2.45), (1.4, 2.7)], lados=4, u_rep=4, tapas=(False, True))
elipsoide('EV', BRONCE, en(OX, OZ, 4.5), (0.4, 0.34, 0.75), 2)
elipsoide('EV', BRONCE, en(OX, OZ, 5.5), (0.2, 0.2, 0.25), 2)
torno('EV', BRONCE, en(OX, OZ, 3.2), [(0.62, 0), (0.5, 0.7), (0.34, 1.6)], lados=9, tapas=(False, False))
torno('EV', BRONCE, en(OX, OZ, 5.62), [(0.42, 0), (0.22, 0.05), (0.18, 0.2)], lados=9, tapas=(False, True))
barra('EV', BRONCE, P(OX + 0.35, OZ + 0.1, 4.9), P(OX + 0.9, OZ + 0.5, 4.5), 0.18); barra('EV', BRONCE, P(OX - 0.35, OZ, 4.9), P(OX - 0.5, OZ + 0.4, 4.2), 0.18)
cubo('EP', FOCO, P(OX, OZ + 3.2, 0.16), (0.4, 0.3, 0.2))
# La muralla del río: sigue su curva, con almenas comidas y los cañones.
s = -300.0
while s < 420.0:
    paso = 4.5 if -70 < s < 130 else 12.0
    if abs(s - 8) > 4 and vn(s / 6.0, 1.0) > 0.12:
        g = 'P' if -20 < s < 90 else 'T'
        h = 1.1 + 0.5 * vn(s / 5.0, 4.0)
        a_, b_ = [LM.C(s + k, 0) for k in (0, paso)]
        c_, d_ = [LM.C(s + k, 1.6) for k in (0, paso)]
        for (p, q), n_ in (((a_, b_), LM.hacia(s)), ((c_, d_), -LM.hacia(s))):
            cara(g, CORAL, [P(*p, 0), P(*q, 0), P(*q, h), P(*p, h)], hacia=n_, baldosa=3.0)
        cara(g, CORAL, [P(*a_, h), P(*b_, h), P(*d_, h), P(*c_, h)], hacia=ARRIBA, baldosa=3.0)
        cara(g, CORAL, [P(*a_, 0), P(*c_, 0), P(*c_, h), P(*a_, h)], hacia=V((0, -1, 0)), baldosa=3.0); cara(g, CORAL, [P(*b_, 0), P(*d_, 0), P(*d_, h), P(*b_, h)], hacia=V((0, 1, 0)), baldosa=3.0)
    s += paso
for s in (14.0, 27.0, 41.0, 55.0, 72.0, -12.0, -30.0):
    x, z = LM.C(s, -1.6); gi = LM.rumbo(s)
    m4 = en(x, z, 0, gi - math.pi / 2)
    q = lambda a, b, c: m4 @ V((a, b, c))
    for sg in (-0.32, 0.32):
        cubo('EV', MADERA, q(sg, 0, 0.45), (0.14, 1.6, 0.5), gi - math.pi / 2)
        for b in (-0.5, 0.5):
            torno('EV', HIERRO, m4 @ M.Translation(V((sg * 1.4, b, 0.24))) @ M.Rotation(math.pi / 2, 4, 'Y'), [(0.24, -0.05), (0.24, 0.05)], lados=9)
    torno('EV', HIERRO, m4 @ M.Translation(V((0, -1.1, 0.75))) @ M.Rotation(-math.pi / 2 + 0.05, 4, 'X'), [(0.2, 0), (0.22, 0.3), (0.16, 1.4), (0.13, 2.3), (0.17, 2.4)], lados=10)
for s in np.arange(-90, 130, 17.0):
    farol(*LM.C(float(s), -3.0), 4.4, 'T', 'CP')
for s in range(-14, 90, 13):
    x, z = LM.C(s + random.uniform(-3, 3), -random.uniform(3.5, 7))
    palma_rica('EV', x, z, 0.0, random.uniform(7.5, 11), random.random() * 6.28, random.uniform(0.4, 1.8), hojas=13, largo=3.0)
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
# 4. LO QUE SOLO SE VE EN EL VUELO: LAS ATARAZANAS, LA CIUDAD COLONIAL, EL RÍO Y LA CRUZ
# ==================================================================================
def tex_casa_noche (k, tono):
    """Una fachada colonial de noche, de color: puertas y ventanas con su luz, balcones y zócalo. 12 × 12 m, sin luz."""
    n = 512
    a = lienzo(n, n, tono) * (0.75 + 0.4 * nube(n, n, 6, 6))[..., None]
    yy = np.arange(n)[:, None, None] / n
    for f in range(4):                                                                   # cuatro plantas de 3 m
        for c in range(4):
            x0, y0 = c * 128 + 40, f * 128 + 22
            on = random.random() < (0.5 if f == 3 else 0.34)
            luz = np.array((1.0, 0.68, 0.32), np.float32) * random.uniform(0.6, 1.0)
            y1 = f * 128 + (126 if f == 3 else 100)
            a[y0 - 4:y1 + 3, x0 - 5:x0 + 53] *= 1.5
            a[y0:y1, x0:x0 + 48] = luz if on else np.array((0.05, 0.05, 0.07))
            a[y0:y1, x0 + 23:x0 + 25] *= 0.3
            a[y0 + (y1 - y0) // 3:y0 + (y1 - y0) // 3 + 2, x0:x0 + 48] *= 0.4
            if f < 3 and random.random() < 0.5:
                for q in range(x0 - 14, x0 + 62, 5):
                    a[y1 - 26:y1 + 4, q:q + 1] = (0.02, 0.02, 0.02)
                a[y1 + 3:y1 + 8, x0 - 18:x0 + 66] = np.array(tono) * 1.6
            if on:
                a[y1:min(n, y1 + 22), x0 - 8:x0 + 56] += 0.16 * luz
    a[-5:] *= 0.6
    return guardar(f'casa-noche-{k}', np.clip(a, 0, 1), 86)
CASAS = [material(f'casa-noche-{k}', tex_casa_noche(k, c), rug=0.9) for k, c in enumerate([(0.36, 0.26, 0.17), (0.22, 0.24, 0.3), (0.36, 0.2, 0.15), (0.3, 0.28, 0.24)])]
AZ_N = material('azotea-noche', tex_azotea((0.17, 0.16, 0.18)))
TEJA_N = material('teja-noche', de_polyhaven('ceramic_roof_01', 256, 0x5a3626, 0.9), rug=0.9)
s = -115.0
while s < 150.0:                                                                         # las Atarazanas: casas viejas hombro con hombro, siguiendo la curva
    w = random.uniform(8, 15)
    x, z = LA.C(s + w / 2, -5.5)
    edificio('CP', random.choice(CASAS), x, z, 11.0, w - 0.1, random.choice((6, 6, 9)), LA.rumbo(s + w / 2), 0.0, AZ_N, TEJA_N if random.random() < 0.7 else None, trastos=False)
    s += w
def en_ciudad (x, z):
    s, o = LA.so(x, z)
    return o < -19 and (s > -230 and s < 250)
barrio('CP', CASAS, (-520, -40, -420, 330), AZ_N, (TEJA_N,), 0.55, 0.12, 7.0, (9, 17), (10, 15), (6, 6, 9, 9), 0.12, 0.2, en_ciudad, copas=NOCHE_V, trastos=False)
def detras (x, z):
    s, o = LM.so(x, z)
    return o < -16 and (z < -125 or z > 165) and LA.so(x, z)[1] > -16
barrio('CP', CASAS, (-70, 40, -460, -110), AZ_N, (TEJA_N,), 0.55, -0.1, 7.0, (9, 16), (10, 14), (6, 9), 0.2, 0.3, detras, copas=NOCHE_V, trastos=False)
barrio('CP', CASAS, (-60, 45, 150, 420), AZ_N, (TEJA_N,), 0.55, 0.08, 7.0, (9, 16), (10, 14), (6, 9), 0.2, 0.3, detras, copas=NOCHE_V, trastos=False)
barrio('CP', CASAS, (-620, 60, -1000, -470), AZ_N, (TEJA_N,), 0.3, 0.05, 14.0, (18, 34), (16, 26), (9, 12, 15, 24), 0.25, 0.0, lambda x, z: LM.so(x, z)[1] < -12 or z < -520, copas=NOCHE_V, trastos=False)
suelo('G', CAL, -1500.0, X0, -1500.0, 1500.0, 0.0, 5.0)
suelo('G', CAL, X0, 60.0, ZA1, 1500.0, 0.0, 5.0); suelo('G', CAL, X0, 60.0, -1500.0, ZA0, 0.0, 5.0)
# La catedral Primada, entre los tejados, alumbrada, y dos torres más.
for x, z, w, d, h in ((-190, -120, 22, 48, 15), (-196, -84, 9, 9, 24), (-120, 120, 14, 30, 12), (-112, 98, 6, 6, 20), (-300, 60, 16, 34, 13)):
    edificio('T', CORAL, x, z, w, d, h, 0.12, 0, CORAL, None, trastos=False)
for _ in range(150):                                                                     # la ciudad nueva, lejos: torres con sus ventanas
    an, d = random.uniform(2.2, 4.4), random.uniform(620, 1150)
    x, z = d * math.cos(an), d * math.sin(an)
    edificio('CP', random.choice(TORRES + CASAS[1:2]), x, z, random.uniform(18, 30), random.uniform(16, 26), random.choice((18, 24, 36, 48, 66)), random.random(), 0, AZOTEA, None, vuelta=17.0, trastos=False)
# El río Ozama, con su paredón, barcos y la otra orilla.
for s in np.arange(-400, 520, 12.0):
    a_, b_ = LM.C(s, 1.6), LM.C(s + 12, 1.6); c_, d_ = LM.C(s, 7 + 3 * vn(s / 20.0, 2)), LM.C(s + 12, 7 + 3 * vn((s + 12) / 20.0, 2))
    cara('T', CORAL, [P(*a_, 0.05), P(*b_, 0.05), P(*d_, -8), P(*c_, -8)], hacia=V((1, 0, 0.6)), baldosa=5.0)
    if random.random() < 0.7:
        x, z = LM.C(s, random.uniform(4, 9)); mata('T', x, z, -5 + random.uniform(0, 3), random.uniform(1.2, 2.4), NOCHE_V, 1)
RX1 = 330.0
rect('CP', RIO, 20.0, RX1 + 200, -3200.0, 3200.0, -8.0, 60.0)
for x, z, g in ((62, -30, 0.1), (75, 24, 0.2), (58, 60, 0.05), (90, -90, 0.3), (130, 10, 0.2)):
    m4 = en(x, z, -8.2, g)
    torno('T', mt('v-gris'), m4 @ M.Diagonal(V((1, 3.4, 1, 1))), [(1.0, -0.5), (1.9, 0.9), (1.9, 1.1), (0.0, 1.1)], lados=12, tapas=(False, False))
    cubo('T', MANTEL, m4 @ V((0, -0.8, 2.0)), (2.0, 4.2, 1.7), g); cubo('CP', BOMBILLA, m4 @ V((0, 1.5, 2.2)), (1.2, 0.1, 0.5), g); cubo('CP', FAROL, m4 @ V((0, 0, 4.4)), (0.3, 0.3, 0.3), g)
    barra('T', HIERRO, m4 @ V((0, 0, 2)), m4 @ V((0, 0, 4.4)), 0.1)
suelo('G', CAL, RX1, 1500.0, -1500.0, 1500.0, -6.0, 6.0)
barrio('CP', CASAS, (RX1 + 14, RX1 + 240, -560, 420), AZ_N, (TEJA_N,), 0.4, 0.1, 9.0, (10, 20), (11, 15), (6, 6, 9, 12), 0.3, 0.25, lambda x, z: math.hypot(x - 760, z + 300) > 130, lambda x, z: -6.0, NOCHE_V, trastos=False)
# El Faro a Colón y su cruz de luz, tumbada en las nubes: solo la cruz y su resplandor.
FX_, FZ_ = 760.0, -300.0
caja('T', CORAL, FX_ - 20.0, FX_ + 20.0, FZ_ - 105.0, FZ_ + 105.0, -6.0, 30.0, baldosa=8.0)
caja('T', CORAL, FX_ - 60.0, FX_ + 60.0, FZ_ + 40.0, FZ_ + 70.0, -6.0, 30.0, baldosa=8.0)
Y_NUBE = 620.0
for dz in np.arange(-100.0, 101.0, 25.0):
    barra('CP', HAZ, P(FX_, FZ_ + dz, 30.0), P(FX_ + 120, FZ_ + dz * 2.0, Y_NUBE), 0.9)
barra('CP', CRUZ, P(FX_ + 120, FZ_ - 220.0, Y_NUBE), P(FX_ + 120, FZ_ + 220.0, Y_NUBE), 7.0)
barra('CP', CRUZ, P(FX_ + 120, FZ_ + 120, Y_NUBE - 100), P(FX_ + 120, FZ_ + 120, Y_NUBE + 100), 7.0)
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
    sol_hacia=SOL, sol_color=(0.7, 0.8, 1.0), sol_fuerza=2.4, sol_ancho=6.0, cielo_fuerza=0.2, cielo_altura=30, cielo_giro=150,
    escala=1.9, satura=0.85, no_alumbran=('CP',), suaves=('monte-lejos',), fundir=True)
