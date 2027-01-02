# Pekín: encima de la Gran Muralla, en Badaling, un día de otoño (10/10/2026).
#   blender -b -P herramientas/blender/lugar_pekin.py              (entero)
#   blender -b -P herramientas/blender/lugar_pekin.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_pekin.py -- --reusar  (retocar la luz)
#
# Desde el 10/10 Isidro deja a mi elección el sitio, la entrada y la hora de cada
# mapa («elige tú y sigue sin parar»). Para Pekín: LA GRAN MURALLA, que es lo más
# famoso de China; los alienz SALEN DE LA TORRE de vigilancia; DE DÍA, en otoño.
#
# Cómo está puesto. Se juega ENCIMA de la muralla, por su camino de ronda:
#   · EL ADARVE, CASI COMO EL DE VERDAD (11/12): 8,1 m entre pretiles y TRES
#     carriles, como el puente de Vladivostok. Antes iba ensanchado a 18 m
#     para los cinco carriles y parecía una plaza, no la muralla (Isidro: «hay
#     mapas que no son muy fieles a la vida real»). En Badaling mide unos cinco;
#     más estrecho no caben tres carriles. Almenas altas con su aspillera a la
#     izquierda (el lado de fuera, el de los mongoles), pretil bajo a la derecha.
#   · Al fondo, la torre (12 × 11,6 m, más ancha que el muro, como las de
#     verdad) con su puerta de arco de 3 m: los alienz nacen dentro y salen en
#     abanico (`abanico`).
#   · A los lados, la ladera cae con el bosque de otoño. La base alien, en una
#     plataforma que sale del muro a la derecha y acaba en un cubo redondo.
#   · La muralla sigue por las crestas, con sus almenas y sus torres, hasta perderse.
#
# 02/01/2027, LO DE ALREDEDOR, ENTERO: la ladera era un plano inclinado, los montes
# conos lisos de un color y los árboles bolas de veinte caras (era de los mapas que
# quedaban «sin vida»). Ahora el terreno es UNA malla (`terreno`): la cresta por donde
# va la muralla, sus espolones y vaguadas, y las sierras de detrás; el bosque de otoño
# de lejos es una textura de copas vistas desde arriba (`tex_bosque`) y de cerca son
# árboles, con el suelo de hojarasca pintado en metros, que en el borde se convierte en
# el bosque de lejos.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
import vida as V2
from vida import vn, fbm, vn_np, copudo, pino_rico, mata, roca, Huellas, tejar, a_manchas, mt

SOL = (0.3, 0.7, 0.65)                   # media mañana: alto, a la espalda y algo a la derecha
iniciar('pekin', 3120, eje=(0.0, -80.0), encendidas=0.0, reflejo=(0.1, 0.1, 0.12))

ADARVE = 4.05                            # medio camino de ronda (hasta la cara de dentro del pretil)
MURO = 4.65                              # la cara de fuera de la muralla
ALTO_M = 7.0                             # lo que levanta sobre la ladera
VALLE = -70.0
ZT0, ZT1 = -70.0, -82.0                  # la torre: su cara y su espalda
MT, HT = 6.0, 7.4                        # media torre y su alto hasta el adarve de arriba
BASE = (12.6, -44.0)
R_CUBO = 5.9

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -ADARVE, ADARVE, -61.6, 12.4
PW, PH_ = 512, 2048
KX, KZ = PW / (PX1 - PX0), PH_ / (PZ1 - PZ0)
def a_px (x, z):
    return int(round((x - PX0) * KX)), int(round((z - PZ0) * KZ))

def tex_pista ():
    """El camino de ronda: ladrillo gris grande a matajunta, gastado en el centro
    por los pies, con hierba en las juntas de los lados, el canalillo y las gárgolas."""
    tejar = lambda t: np.tile(t, (PH_ // t.shape[0] + 1, PW // t.shape[1] + 1, 1))[:PH_, :PW].copy()
    a = tejar(foto('stone_pavers', 256, 0xb2aa9c, 0.5))
    lz, lx = 0.4 * KZ, 0.8 * KX
    f, fila = 0.0, 0
    while f < PH_:
        f0, f1 = int(f), int(min(PH_, f + lz))
        c = -(fila % 2) * lx / 2
        while c < PW:
            c0, c1 = int(max(0, c)), int(min(PW, c + lx))
            if c1 > c0:
                a[f0:f1, c0:c1] *= random.uniform(0.88, 1.08)
                a[f0:f1, c0:c0 + 1] *= 0.66
            c += lx
        a[f0:f0 + 1] *= 0.66
        fila += 1; f += lz
    xs = np.linspace(PX0, PX1, PW, dtype=np.float32)[None, :]
    a *= (0.9 + 0.16 * nube(PH_, PW, 18, 5))[..., None]
    a *= (1.06 - 0.1 * np.clip(np.abs(xs) / ADARVE, 0, 1) ** 2)[..., None]          # más claro donde se pisa
    verde = np.array((0.34, 0.42, 0.2), np.float32)
    musgo = np.clip((nube(PH_, PW, 30, 9) + 0.5 * np.clip((np.abs(xs) - 2.6) / 1.4, 0, 1) - 0.72) / 0.12, 0, 1)[..., None]
    a = a * (1 - 0.4 * musgo) + verde * 0.4 * musgo
    for x in (-3.75, 3.75):                                              # el canalillo de desagüe
        (c, _) = a_px(x, 0)
        a[:, c - 2:c + 3] *= 0.6
    def mancha (x, z, r_, k, forma=1.0):
        c, f_ = a_px(x, z)
        rc, rf = int(r_ * KX * forma) + 2, int(r_ * KZ) + 2
        y0, y1, x0, x1 = max(0, f_ - rf), min(PH_, f_ + rf), max(0, c - rc), min(PW, c + rc)
        if y1 <= y0 or x1 <= x0:
            return
        my, mx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.hypot((mx - c) / (r_ * KX * forma), (my - f_) / (r_ * KZ))
        a[y0:y1, x0:x1] *= (1 - (1 - k) * np.clip(1 - d, 0, 1) ** 1.5)[..., None]
    for x, z, r_ in ((2.0, -14.0, 1.2), (-2.2, -33.0, 1.3), (0.8, -52.0, 1.1)):       # la guerra
        mancha(x, z, r_ * 1.5, 0.8, 1.1)
        mancha(x, z, r_, 0.42)
        for _ in range(40):
            ang, d = random.uniform(0, 6.28), r_ * random.uniform(0.3, 1.8)
            c, f = a_px(x + d * math.cos(ang), z + d * math.sin(ang))
            if 1 < c < PW - 2 and 1 < f < PH_ - 2:
                a[f:f + 2, c:c + 2] = random.choice(((0.1, 0.1, 0.1), (0.66, 0.62, 0.56)))
    for _ in range(46):
        mancha(random.uniform(-3.8, 3.8), random.uniform(PZ0, PZ1), random.uniform(0.3, 1.0), random.uniform(0.8, 0.92), random.uniform(0.6, 1.5))
    for _ in range(500):                                                 # hojas caídas
        c, f = random.randrange(1, PW - 3), random.randrange(1, PH_ - 3)
        a[f:f + 2, c:c + 2] = random.choice(((0.7, 0.3, 0.08), (0.75, 0.5, 0.1), (0.5, 0.14, 0.06)))
    return guardar('pista', np.clip(a, 0, 1), 88)

def tex_ladrillo ():
    """El ladrillo de la muralla: hiladas largas, grises, con sus desconchones y el verdín de abajo."""
    n = 256
    a = foto('castle_wall_varriation', n, 0xb0a898, 0.5).copy()
    for f in range(0, n, 16):
        c = -random.randint(0, 30) + (f // 16 % 2) * 20
        while c < n:
            c0, c1 = max(0, c), min(n, c + 40)
            a[f:f + 16, c0:c1] *= random.uniform(0.86, 1.08)
            a[f:f + 16, c0:c0 + 1] *= 0.66
            c += 40
        a[f:f + 1] *= 0.66
    a *= (0.88 + 0.2 * nube(n, n, 5, 5))[..., None]
    return guardar('ladrillo-muralla', np.clip(a, 0, 1), 88)

PISTA = material('pista', tex_pista(), rug=0.95)
LADRILLO = material('ladrillo-muralla', tex_ladrillo(), rug=0.95)
SOLADO = material('solado', de_polyhaven('stone_pavers', 512, 0xb2aa9c, 0.5), rug=0.95)
TEJA_G = material('teja-gris', de_polyhaven('ceramic_roof_01', 256, 0x77746e, 0.8), rug=0.9)
# OJO: los colores lisos van en LINEAL.
PIEDRA = material('piedra-muralla', color=(0.4, 0.37, 0.31), rug=1.0)
PIEDRA_L = material('muralla-lejos', color=(0.4, 0.37, 0.31), rug=1.0)
NEGRO = material('negro', color=(0.008, 0.01, 0.01))
SOMBRA = material('sombra-vano', color=(0.05, 0.045, 0.04), rug=1.0)
MADERA_R = material('madera-roja', color=(0.36, 0.06, 0.04), rug=0.8)
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
BRILLO_HONDO = material('brillo-hondo', color=(0.06, 0.42, 0.18), emite=1.0)
BANDERA = material('bandera', color=(0.6, 0.04, 0.03), rug=0.8)
# El bosque de otoño: verdes, amarillos, naranjas y granates.
OTONO = [material(f'otono-{i}', color=c, rug=1.0) for i, c in enumerate([(0.07, 0.14, 0.045), (0.11, 0.18, 0.06), (0.46, 0.34, 0.07), (0.5, 0.2, 0.05), (0.36, 0.085, 0.05), (0.56, 0.4, 0.1)])]
PINOS = [material(f'pino-{i}', color=c, rug=1.0) for i, c in enumerate([(0.03, 0.08, 0.035), (0.04, 0.1, 0.04)])]
TRONCO = material('tronco', color=(0.09, 0.07, 0.05))
MONTE_L = material('monte-lejos', color=(0.3, 0.33, 0.36), rug=1.0)
VALLE_M = material('valle', color=(0.2, 0.19, 0.1), rug=1.0)
PENA = material('pena', de_polyhaven('rock_face_03', 256, 0x8f8a80, 0.7), rug=1.0)
ESTANDARTES = [material(f'bandera-{i}', color=c, rug=0.8) for i, c in enumerate([(0.6, 0.04, 0.03), (0.75, 0.45, 0.04)])]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.84, 0.88, 0.92)), (0.07, (0.72, 0.83, 0.95)), (0.25, (0.44, 0.67, 0.94)), (0.6, (0.22, 0.47, 0.88)), (1.0, (0.12, 0.33, 0.78))],
    (SOL[0], SOL[2]), 0.48, (0.3, 0.25, 0.15), ((1.0, 1.0, 1.0), (0.92, 0.94, 0.98)), cuanta_nube=0.1), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. LA MURALLA DONDE SE JUEGA
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-90, 90), (-200, 96))
Z_ATRAS = 70.0
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
rect('P', SOLADO, PX0, PX1, ZT0, PZ0, 0.0, 3.2)
rect('P', PISTA, PX0, PX1, PZ1, Z_ATRAS, 0.0, uvs=[(0, 1), (1, 1), (1, 1 - (Z_ATRAS - PZ1) / (PZ1 - PZ0)), (0, 1 - (Z_ATRAS - PZ1) / (PZ1 - PZ0))])   # la misma, en espejo: sin raya
def en_cubo (z):
    return abs(z - BASE[1]) < 3.2                                                    # la boca de la plataforma
for s in (-1, 1):
    # la cara de fuera, de arriba abajo, y lo que queda de adarve bajo el pretil
    cara('P', LADRILLO, [P(s * MURO, Z_ATRAS, -ALTO_M - 1.0), P(s * MURO, ZT1, -ALTO_M - 1.0), P(s * MURO, ZT1, 0.0), P(s * MURO, Z_ATRAS, 0.0)], hacia=V((s, 0, 0)), baldosa=4.0)
    rect('P', SOLADO, min(s * ADARVE, s * MURO), max(s * ADARVE, s * MURO), ZT0, Z_ATRAS, 0.0, 3.2)
    # el pretil: almenas altas a la izquierda (el lado de fuera), murete con aspilleras a la derecha
    alto = 1.9 if s < 0 else 1.0
    z = Z_ATRAS
    while z > ZT0 + 0.5:
        z1 = max(ZT0, z - 2.6)
        if not (s > 0 and en_cubo((z + z1) / 2)):
            viga('P', LADRILLO, min(s * (MURO - 0.6), s * MURO), max(s * (MURO - 0.6), s * MURO), z1, z, 0.0, 0.9, u_m=2.0, techo=LADRILLO)
            if s < 0:                                                              # la almena; alguna, rota
                rota = random.random() < 0.16 and z < 8.0
                bloque('P', LADRILLO, en(-MURO + 0.3, (z + z1) / 2, 0.9), (0.6, 1.6, 0.35 if rota else alto - 0.9), baldosa=2.0, mella=0.2 if rota else 0.03)
                if rota:
                    for _ in range(4):
                        bloque('EV', PIEDRA, en(-3.8 + random.uniform(-0.1, 0.1), (z + z1) / 2 + random.uniform(-0.7, 0.7), 0.0, random.uniform(0, 3)), (0.3, 0.2, 0.14), baldosa=2.0, mella=0.15)
        z = z1

# La base alien: una plataforma que sale del muro (las hay cada pocos cientos de
# metros en Badaling) y acaba en un cubo redondo, macizo, a ras del adarve.
viga('P', LADRILLO, MURO - 0.6, BASE[0] - 2.0, BASE[1] - 3.2, BASE[1] + 3.2, -ALTO_M - 12.0, 0.05, u_m=4.0, techo=SOLADO)
for z in (BASE[1] - 3.2, BASE[1] + 2.6):
    viga('P', LADRILLO, MURO, BASE[0] - 2.0, z, z + 0.6, 0.05, 0.9, u_m=2.0, techo=LADRILLO)
N_C = 28
circ = [(BASE[0] + R_CUBO * math.cos(2 * math.pi * i / N_C), BASE[1] + R_CUBO * math.sin(2 * math.pi * i / N_C)) for i in range(N_C)]
SOLADO_C = material('solado-cubo', imagen_de(SOLADO), rug=0.95)
prisma('P', LADRILLO, circ, -ALTO_M - 12.0, 0.05, techo=SOLADO_C, baldosa=4.0)
for i in range(N_C):
    (ax, az), (bx, bz) = circ[i], circ[(i + 1) % N_C]
    if (ax + bx) / 2 > MURO + 0.3:
        # El pretil y sus almenas, de sillares como el resto: eran cajas lisas y el asalto final las mira de cerca.
        giro_c = math.atan2(-(bz - az), bx - ax)
        bloque('P', LADRILLO, en((ax + bx) / 2, (az + bz) / 2, 0.0, giro_c), (1.42, 0.55, 0.78), baldosa=2.0, mella=0.0)
        if i % 2 == 0:
            bloque('P', LADRILLO, en((ax + bx) / 2, (az + bz) / 2, 0.78, giro_c), (1.3, 0.55, 0.72), baldosa=2.0, mella=0.05)
    f = lambda x, z, k: P(BASE[0] + (x - BASE[0]) * k, BASE[1] + (z - BASE[1]) * k, 0.08)
    cara('EP', VERDE, [f(ax, az, 0.86), f(bx, bz, 0.86), f(bx, bz, 0.82), f(ax, az, 0.82)], hacia=ARRIBA)

# ==================================================================================
# 3. LA TORRE
# ==================================================================================
ZTC = (ZT0 + ZT1) / 2
def medio_punto (medio, y_arr, n=7):
    return [(medio * math.cos(t), y_arr + medio * math.sin(t)) for t in np.linspace(0, math.pi, 2 * n - 1)]
PUERTA = 1.5
contorno = [(-MT, 0.0), (-PUERTA, 0.0)] + [(x, y) for x, y in reversed(medio_punto(PUERTA, 2.2))] + [(PUERTA, 0.0), (MT, 0.0), (MT, HT), (-MT, HT)]
extruido('P', LADRILLO, en(0.0, ZTC), contorno, ZT0 - ZT1, baldosa=4.0)
viga('P', LADRILLO, -MT - 0.25, MT + 0.25, ZT1 - 0.25, ZT0 + 0.25, HT - 0.5, HT, u_m=4.0, techo=SOLADO)         # la cornisa
for cx in (-4.4, -2.7, 2.7, 4.4):                                                  # las ventanas de arco de la cámara
    for zc, d in ((ZT0 + 0.03, 1), (ZT1 - 0.03, -1)):
        cara('EP', SOMBRA, [P(cx + x, zc, y) for x, y in [(-0.55, 3.4), (0.55, 3.4)] + [(0.55 * math.cos(t), 4.6 + 0.55 * math.sin(t)) for t in np.linspace(0, math.pi, 7)]], hacia=V((0, -d, 0)))
for lado in (-1, 1):
    for cz in (ZTC - 3.0, ZTC, ZTC + 3.0):
        cara('EP', SOMBRA, [P(lado * (MT + 0.03), cz + x, y) for x, y in [(-0.55, 3.4), (0.55, 3.4)] + [(0.55 * math.cos(t), 4.6 + 0.55 * math.sin(t)) for t in np.linspace(0, math.pi, 7)]], hacia=V((lado, 0, 0)))
# Las almenas de arriba, por los cuatro lados, y la caseta con su tejado de teja gris.
for i in range(9):
    x = -MT + 0.9 + i * (2 * MT - 1.8) / 8
    for zc in (ZT0 - 0.3, ZT1 + 0.3):
        bloque('P', LADRILLO, en(x, zc, HT), (1.1, 0.6, 1.0), baldosa=2.0, mella=0.02)
for i in range(1, 6):
    z = ZT0 - i * (ZT0 - ZT1) / 6
    for s in (-1, 1):
        bloque('P', LADRILLO, en(s * (MT - 0.3), z, HT), (0.6, 1.1, 1.0), baldosa=2.0, mella=0.02)
viga('P', LADRILLO, -3.4, 3.4, ZTC - 2.4, ZTC + 2.4, HT, HT + 2.3, u_m=4.0, techo=SOLADO)
tejado('P', TEJA_G, -4.1, 4.1, ZTC - 3.0, ZTC + 3.0, HT + 2.3, 1.7, piñon=LADRILLO)
cara('EP', SOMBRA, [P(-0.6, ZTC + 2.43, HT), P(0.6, ZTC + 2.43, HT), P(0.6, ZTC + 2.43, HT + 1.7), P(-0.6, ZTC + 2.43, HT + 1.7)], hacia=V((0, -1, 0)))
barra('EV', MADERA_R, P(3.6, ZTC, HT + 2.3), P(3.6, ZTC, HT + 6.4), 0.09)            # el asta, con su bandera roja
cara('EV', BANDERA, [P(3.66, ZTC, HT + 5.0), P(5.6, ZTC + 0.2, HT + 5.0), P(5.6, ZTC + 0.2, HT + 6.3), P(3.66, ZTC, HT + 6.3)], hacia=V((0, -1, 0)))
cara('EV', BANDERA, [P(3.66, ZTC + 0.02, HT + 5.0), P(3.66, ZTC + 0.02, HT + 6.3), P(5.6, ZTC + 0.22, HT + 6.3), P(5.6, ZTC + 0.22, HT + 5.0)], hacia=V((0, 1, 0)))
# Dentro del paso: resina y el resplandor de lo que viene.
for x, y, r in ((-0.7, 1.0, 0.3), (0.5, 2.0, 0.22), (0.1, 0.5, 0.18)):
    cara('EP', BRILLO_HONDO if r > 0.25 else VERDE, [P(x + r * math.cos(a_), ZT1 + 0.4, y + r * 0.8 * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 9, endpoint=False)], hacia=V((0, -1, 0)))
cara('EP', NEGRO, [P(-PUERTA, ZT1 + 0.3, 0.0), P(PUERTA, ZT1 + 0.3, 0.0), P(PUERTA, ZT1 + 0.3, 3.7), P(-PUERTA, ZT1 + 0.3, 3.7)], hacia=V((0, -1, 0)))
for k in range(5):
    x = -1.0 + k * 0.5
    barra('EV', RESINA, P(x, ZT0 - 1.0, 0.05), P(x * 2.2 + random.uniform(-0.3, 0.3), ZT0 + random.uniform(3.0, 6.5), 0.04), 0.22)
print('TORRE', HT + 2.3 + 1.7, 'm')

comprobar_paso(('E', 'EP', 'P', 'EV'), ancho=3.6, z_lejos=-66.0)

# Estandartes de dragón en el pretil, como los que pone Badaling: ondean (van por el nombre).
for k, z in enumerate(np.arange(6.0, -66.0, -11.5)):
    for s in (-1, 1):
        if s > 0 and en_cubo(float(z)): continue
        z_ = float(z) - (5.5 if s > 0 else 0.0)
        y0 = 1.0 if s > 0 else 1.9
        barra('EV', MADERA_R, P(s * (MURO - 0.3), z_, y0 - 0.9), P(s * (MURO - 0.3), z_, y0 + 2.6), 0.07)
        mat = ESTANDARTES[(k + (s > 0)) % 2]
        for d in (1, -1):
            o = 0.01 * d
            cara('EV', mat, [P(s * (MURO - 0.26), z_ + o, y0 + 2.55), P(s * (MURO - 0.26), z_ + o, y0 + 1.55), P(s * (MURO + 0.95), z_ + o, y0 + 2.05)], hacia=V((0, -d, 0)))
comprobar_paso(('E', 'EP', 'P', 'EV'), ancho=3.6, z_lejos=-66.0)

# ==================================================================================
# 4. EL TERRENO: LA CRESTA DE LA MURALLA, SUS LADERAS Y LAS SIERRAS
# ==================================================================================
# El camino de la muralla (x, z, alto del adarve), de atrás adelante. Por donde se juega, recto y a cero.
CAMINO = [(380.0, 700.0, 60.0), (265.0, 525.0, 12.0), (205.0, 385.0, 32.0), (120.0, 275.0, -8.0), (30.0, 205.0, -26.0), (-14.0, 138.0, -13.0), (-3.0, 98.0, -2.5), (0.0, 72.0, 0.0),
          (0.0, 40.0, 0.0), (0.0, 0.0, 0.0), (0.0, -40.0, 0.0), (0.0, -82.0, 0.0), (1.5, -104.0, 6.0), (7.0, -142.0, 22.0), (-28.0, -215.0, 54.0), (-95.0, -285.0, 68.0), (-165.0, -385.0, 46.0),
          (-205.0, -520.0, 94.0), (-120.0, -690.0, 126.0), (40.0, -860.0, 152.0), (190.0, -1050.0, 140.0)]
def curva3 (puntos, n=40):
    g = [np.array(p, float) for p in puntos]
    g = [2 * g[0] - g[1]] + g + [2 * g[-1] - g[-2]]
    out = []
    for a, b, c, d in zip(g, g[1:], g[2:], g[3:]):
        for u in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * b) + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out + [g[-2]])
TRAZA = curva3(CAMINO)
recto = (TRAZA[:, 1] < Z_ATRAS + 1) & (TRAZA[:, 1] > ZT1 - 1) & (np.abs(TRAZA[:, 0]) < 3)
TRAZA[recto, 0] = 0.0; TRAZA[recto, 2] = 0.0
LARGO = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(TRAZA[:, :2], axis=0).T))])
suaviza = lambda v, a, b: (lambda k: k * k * (3 - 2 * k))(np.clip((v - a) / (b - a), 0, 1))
def al_camino (X, Z):
    """De cada punto: distancia al camino, por dónde cae (metros a lo largo) y el alto del adarve ahí."""
    X, Z = np.atleast_1d(X).astype(float), np.atleast_1d(Z).astype(float)
    a, ab = TRAZA[:-1], np.diff(TRAZA, axis=0)
    l2 = np.maximum((ab[:, :2] ** 2).sum(1), 1e-9)
    D, S, E_, N = [], [], [], []
    for x, z in zip(X.ravel(), Z.ravel()):
        u = np.clip(((x - a[:, 0]) * ab[:, 0] + (z - a[:, 1]) * ab[:, 1]) / l2, 0, 1)
        dx, dz = x - a[:, 0] - ab[:, 0] * u, z - a[:, 1] - ab[:, 1] * u
        d2 = dx * dx + dz * dz; k = int(np.argmin(d2))
        D.append(math.sqrt(d2[k])); S.append(LARGO[k] + (LARGO[k + 1] - LARGO[k]) * u[k]); E_.append(a[k, 2] + ab[k, 2] * u[k]); N.append((dx[k], dz[k]))
    f = lambda q: np.array(q).reshape(X.shape + np.array(q).shape[1:])
    return f(D), f(S), f(E_), f(N)
def crestas (X, Z, paso):
    """Ruido de aristas: 1 en la cresta, 0 en la vaguada."""
    v, amp, tot = 0.0, 1.0, 0.0
    for i in range(4):
        v = v + amp * (1 - np.abs(2 * vn_np(X / paso + 19.7 * i, Z / paso - 7.3 * i) - 1)) ** 2; tot += amp
        paso, amp = paso * 0.47, amp * 0.4
    return v / tot
def terreno (X, Z):
    d, s, e, _ = al_camino(X, Z)
    pie = e - ALTO_M
    # Los espolones que bajan de la cresta: la ladera se aleja donde hay uno y se acerca en la vaguada.
    esp = crestas(s / 1.0, d * 0.35 + 40.0 * np.sign(X), 62.0) - 0.42
    dd = np.maximum(0.0, d - MURO - 19.0 * esp * suaviza(d, 7.0, 55.0))          # metros, no proporción: lejos de la muralla hacía paredes
    hondo = pie - VALLE
    h = pie - hondo * (1 - np.exp(-dd * 0.66 / np.maximum(hondo, 20.0)))
    h = h + (vn_np(X / 6.5, Z / 6.5) - 0.5) * 2.2 * suaviza(d, 6.0, 22.0) + (vn_np(X / 21.0 + 5, Z / 21.0) - 0.5) * 7.0 * suaviza(d, 16.0, 60.0)
    lejos_ = np.hypot(X, Z + 60.0)
    amp = 46.0 + 215.0 * suaviza(lejos_, 230.0, 1250.0)
    sierras = VALLE - 30.0 + (amp + 30.0) * crestas(X + 900.0, Z + 300.0, 760.0) * suaviza(d, 50.0, 230.0) * 1.25
    k = 11.0                                                  # el máximo de las dos, sin arista entre ellas
    m = np.maximum(h, sierras)
    return np.maximum(VALLE, m + k * np.log1p(np.exp(-np.abs(h - sierras) / k)) * suaviza(d, 30.0, 90.0))

reja = lambda *tr: np.array(sorted({round(float(v), 3) for a, b, p in tr for v in np.linspace(a, b, max(2, int(round((b - a) / p)) + 1))}))
XS = reja((-1700, -330, 62), (-330, -66, 14.5), (-66, -MURO - 0.05, 4.4), (MURO + 0.05, 66, 4.4), (66, 330, 14.5), (330, 1700, 62))
ZS = reja((-1750, -900, 70), (-900, -340, 24), (-340, -136, 13.5), (-136, 92, 4.8), (92, 340, 14.5), (340, 720, 27), (720, 1650, 70))
GX, GZ = np.meshgrid(XS, ZS)
D_, _, _, N_ = al_camino(GX, GZ)
# Ningún vértice dentro de la muralla: saldría negro y mancharía la ladera. Se corre a su pie.
fuera = (D_ < 4.4) & ~((GZ > ZT1) & (GZ < Z_ATRAS))
n_ = np.maximum(np.hypot(N_[..., 0], N_[..., 1]), 1e-6)
empuja = np.where(fuera, (4.4 - D_) / n_, 0.0)
GX, GZ = GX + N_[..., 0] * empuja, GZ + N_[..., 1] * empuja
GY = terreno(GX, GZ)
def suelo_en (x, z):
    """El alto de la MALLA en un punto (no el de la fórmula: entre vértices la cara corta)."""
    i, j = int(np.clip(np.searchsorted(ZS, z) - 1, 0, len(ZS) - 2)), int(np.clip(np.searchsorted(XS, x) - 1, 0, len(XS) - 2))
    u, v = (x - XS[j]) / (XS[j + 1] - XS[j]), (z - ZS[i]) / (ZS[i + 1] - ZS[i])
    return float((GY[i, j] * (1 - u) + GY[i, j + 1] * u) * (1 - v) + (GY[i + 1, j] * (1 - u) + GY[i + 1, j + 1] * u) * v)
print('TERRENO', GY.shape, 'de', round(float(GY.min())), 'a', round(float(GY.max())), round(time.time() - H.E.t0, 1), 's')

# --- los árboles de cerca, antes que el suelo: cada uno deja su corro de hojas ------------
H._es_hoja(OTONO, 0.5)
OTONO_COPAS = [OTONO[i:i + 2] for i in (0, 2, 3, 4)] + [OTONO[2:4], [OTONO[5], OTONO[2]], [OTONO[1], OTONO[5]]]
CERCA_X, CERCA_Z = 62.0, (-130.0, 88.0)
ARBOLES = []
def cabe (x, z, r):
    if math.hypot(x - BASE[0], z - BASE[1]) < R_CUBO + r: return False
    return float(al_camino(x, z)[0][0]) > MURO + r
intentos = 0
while len(ARBOLES) < 190 and intentos < 9000:
    intentos += 1
    x, z = random.uniform(-CERCA_X + 2, CERCA_X - 2), random.uniform(*CERCA_Z)
    if vn(x / 11.0 + 3, z / 11.0) < 0.36 or not cabe(x, z, 2.9) or any(math.hypot(x - a, z - b) < 3.3 for a, b, *_ in ARBOLES): continue
    ARBOLES.append((x, z, random.choice(OTONO_COPAS) if random.random() < 0.78 else None, random.uniform(0.85, 1.35)))
for x, z, copas, tam in ARBOLES:
    y = suelo_en(x, z) - 0.25
    jugando = abs(x) < 20 and -74 < z < 12
    if copas is None: pino_rico('EV', x, z, y, tam * 0.8, 2 if jugando else 1, PINOS)
    else: copudo('EV', x, z, y, tam, 2 if jugando else 1, copas)
for _ in range(170):                                                  # matas y peñas al pie
    x, z = random.choice((-1, 1)) * (MURO + 0.8 + abs(random.gauss(0, 9.0))), random.uniform(-120.0, 60.0)
    if not cabe(x, z, 0.7): continue
    y = suelo_en(x, z)
    if random.random() < 0.72: mata('EV', x, z, y, random.uniform(0.5, 1.1), random.choice(OTONO_COPAS), 1)
    else: roca('EV', PENA, x, z, y + 0.1, random.uniform(0.4, 1.3))

# --- las dos texturas: el bosque de lejos y la hojarasca de cerca -----------------------
TESELA = 130.0
VERDES_ = [(0.33, 0.41, 0.19), (0.27, 0.36, 0.16), (0.38, 0.43, 0.2), (0.17, 0.26, 0.15), (0.2, 0.29, 0.16)]
DORADOS = [tuple(0.78 * v + 0.22 * 0.36 for v in c) for c in [(0.72, 0.57, 0.2), (0.66, 0.49, 0.17), (0.7, 0.4, 0.14), (0.61, 0.31, 0.12), (0.5, 0.17, 0.1), (0.57, 0.22, 0.12), (0.47, 0.36, 0.2)]]
def bosque (n=1024):
    """El bosque visto desde arriba, que repite: cada copa con su color, su luz y su sombra."""
    rng = np.random.default_rng(2027)
    tinte, hoja, ramas = H._manchas_fft(rng, n, 1.5), H._manchas_fft(rng, n, 0.5), H._manchas_fft(rng, n, 1.05)
    a = np.full((n, n, 3), 0.19, np.float32) * np.array((1.1, 1.0, 0.7), np.float32)
    k, px = 2300, n / TESELA
    for x, y, r, q in zip(rng.random(k) * n, rng.random(k) * n, (1.4 + 1.9 * rng.random(k) ** 1.6) * px, rng.random((k, 3))):
        R = int(r * 1.3) + 1
        vv, uu = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
        ang = np.arctan2(vv, uu)
        fi, co = (np.arange(-R, R + 1) + int(y)) % n, (np.arange(-R, R + 1) + int(x)) % n
        caja_ = np.ix_(fi, co)
        # El borde, comido por el ruido: con lóbulos regulares cada copa parecía UNA hoja de arce gigante.
        d = np.hypot(uu, vv) / (r * (0.72 + 0.5 * ramas[caja_] + 0.05 * np.sin(ang * 3 + q[0] * 9)))
        lista = DORADOS if tinte[int(y) % n, int(x) % n] + 0.5 * (q[2] - 0.5) > 0.54 else VERDES_
        c = np.array(lista[int(q[0] * 997) % len(lista)], np.float32)
        luz = np.clip(0.98 + 0.3 * (uu * 0.35 + vv * 0.75) / r, 0.62, 1.22) * (0.5 + 0.5 * hoja[caja_] + 0.5 * ramas[caja_]) * (1 - 0.34 * np.clip(d, 0, 1) ** 4)
        m = np.clip((1 - d) * 5, 0, 1)[..., None]
        a[caja_] = a[caja_] * (1 - 0.5 * np.clip(1.25 - d, 0, 1)[..., None] * (m < 0.05)) * (1 - m) + c * luz[..., None] * m
    return np.clip(a, 0, 1)
BOSQUE_A = bosque()
BOSQUE = material('bosque-otono', guardar('bosque-otono', BOSQUE_A, 84), rug=1.0)
matices['bosque-otono'] = None                                        # el matiz de los montes, sin cambiarle la textura
NX, NZ = 66.0, (-136.0, 92.0)
def hojarasca (W=1536, Hh=2048):
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    X, Z = -NX + (xx + 0.5) * 2 * NX / W, NZ[0] + (yy + 0.5) * (NZ[1] - NZ[0]) / Hh
    hierba, tierra = tejar(foto('sparse_grass', 256, 0x8d8a58, 0.8), Hh, W), tejar(foto('dirt_floor', 200, 0x7c6546, 0.9), Hh, W)
    a = a_manchas(hierba, tierra, 26, 16) * (0.84 + 0.3 * vn_np(X / 5.0, Z / 5.0))[..., None]
    q = Huellas(a, -NX, NX, *NZ)
    lineal = lambda m: np.clip(np.array(m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value[:3]), 0, 1) ** (1 / 2.2)
    for x, z, copas, tam in ARBOLES:                                  # el corro de hojas caídas y la sombra de cada uno
        q.mancha(x, z, 3.3 * tam, 0.62)
        if copas is None: continue
        for _ in range(int(150 * tam)):
            an, r = random.uniform(0, 6.283), 3.9 * tam * random.random() ** 0.7
            c, f = q.px(x + r * math.cos(an), z + r * math.sin(an))
            if 1 < c < W - 3 and 1 < f < Hh - 3:
                a[f:f + random.choice((1, 2)), c:c + random.choice((1, 2))] = lineal(random.choice(copas)) * random.uniform(0.75, 1.15)
    for _ in range(9000):
        c, f = random.randrange(1, W - 2), random.randrange(1, Hh - 2)
        a[f, c:c + 2] = random.choice(DORADOS)
    # En el borde, el bosque de lejos: las mismas copas en el mismo sitio.
    n = BOSQUE_A.shape[0]
    lejos_ = BOSQUE_A[((Z / TESELA) % 1 * n).astype(int) % n, ((X / TESELA) % 1 * n).astype(int) % n]
    borde = np.maximum(suaviza(np.abs(X), NX - 20.0, NX - 5.0), np.maximum(suaviza(-Z, -NZ[0] - 20.0, -NZ[0] - 5.0), suaviza(Z, NZ[1] - 20.0, NZ[1] - 5.0)))
    m = np.clip(borde * 1.7 - 0.7 * vn_np(X / 4.0, Z / 4.0), 0, 1)[..., None]
    return guardar('hojarasca', np.clip(a * (1 - m) + lejos_ * m, 0, 1), 86)
LADERA = material('ladera-otono', hojarasca(), rug=1.0)
for i in range(len(ZS) - 1):
    for j in range(len(XS) - 1):
        cerca = abs(XS[j] + XS[j + 1]) / 2 < NX and NZ[0] <= ZS[i] and ZS[i + 1] <= NZ[1]
        if abs(XS[j] + XS[j + 1]) / 2 < 1.0 and ZT1 - 3 < ZS[i] and ZS[i + 1] < Z_ATRAS: continue     # debajo de la muralla no hace falta
        e = [(i + 1, j), (i + 1, j + 1), (i, j + 1), (i, j)]
        pts = [P(float(GX[c]), float(GZ[c]), float(GY[c])) for c in e]
        if cerca: uvs = [((float(GX[c]) + NX) / (2 * NX), 1 - (float(GZ[c]) - NZ[0]) / (NZ[1] - NZ[0])) for c in e]
        else:
            u0, v0 = math.floor(float(GX[e[3]]) / TESELA), math.floor(-float(GZ[e[3]]) / TESELA)
            uvs = [(float(GX[c]) / TESELA - u0, -float(GZ[c]) / TESELA - v0) for c in e]
            nrm = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
            if abs(nrm.z) < 0.74 and abs(XS[j]) > 300 or abs(nrm.z) < 0.6:                          # una cuesta fuerte: por su propio plano, que en planta las copas se estiran
                u_ = V((-nrm.y, nrm.x, 0)).normalized(); v_ = nrm.cross(u_)
                uvs = [((p - pts[3]).dot(u_) / TESELA + (j * 0.37) % 1, (p - pts[3]).dot(v_) / TESELA + (i * 0.61) % 1) for p in pts]
        cara('EV' if cerca else 'T', LADERA if cerca else BOSQUE, pts, uvs=uvs, hacia=ARRIBA).smooth = True
# Árboles sueltos que rompen el filo de las lomas, de la punta de lo de cerca a unos 350 m.
k = 0
while k < 210:
    an, r = random.uniform(0, 6.283), random.uniform(70.0, 360.0)
    x, z = r * math.cos(an), -60.0 + r * math.sin(an)
    if (abs(x) < NX and NZ[0] < z < NZ[1]) or float(al_camino(x, z)[0][0]) < 8.0 or vn(x / 30.0, z / 30.0) < 0.3: continue
    k += 1
    arbol('T', TRONCO, random.choice(OTONO_COPAS) if random.random() < 0.8 else PINOS, x, z, random.uniform(1.0, 1.7), y=suelo_en(x, z) - 0.4)
print('BOSQUE', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 5. LA MURALLA POR LAS CRESTAS
# ==================================================================================
rect('CP', VALLE_M, -3200.0, 3200.0, -3200.0, 3200.0, VALLE - 1.0, 400.0)
def punto_en (s):
    return [float(np.interp(s, LARGO, TRAZA[:, c])) for c in range(3)]
S_TORRE, S_ATRAS = [float(LARGO[int(np.argmin(np.hypot(TRAZA[:, 0], TRAZA[:, 1] - z)))]) for z in (ZT1, Z_ATRAS)]
def muralla (s0, s1, paso):
    """La muralla de la cresta: cuerpo en talud, adarve y pretiles, con almenas a los dos lados."""
    n = max(1, int(round(abs(s1 - s0) / paso)))
    antes = None
    for i in range(n + 1):
        s = s0 + (s1 - s0) * i / n
        x, z, y = punto_en(s)
        (ax, az, _), (bx, bz, _) = punto_en(s - 2), punto_en(s + 2)
        l = math.hypot(bx - ax, bz - az) or 1.0
        lx, lz = -(bz - az) / l, (bx - ax) / l
        w = 2.5 + (ADARVE - 2.5) * max(0.0, 1 - abs(s - s0) / 16.0)                 # sale tan ancha como la de jugar y se estrecha
        sec = [(-w - 1.5, -19.0), (-w - 0.95, -3.6), (-w - 0.6, 0.0), (-w - 0.6, 1.0), (-w, 1.0), (-w, 0.0), (w, 0.0), (w, 1.0), (w + 0.6, 1.0), (w + 0.6, 0.0), (w + 0.95, -3.6), (w + 1.5, -19.0)]
        fila = [P(x + lx * o, z + lz * o, y + h) for o, h in sec]
        if antes:
            fa, sa = antes
            for k in range(len(sec) - 1):
                (o0, h0), (o1, h1) = sec[k], sec[k + 1]
                plano = abs(h1 - h0) < 0.01
                hacia = ARRIBA if plano else V(((lx if (o0 + o1) > 0 else -lx), (-lz if (o0 + o1) > 0 else lz), 0)) * (1 if k not in (4, 6) else -1)
                v0, v1 = (o0 / 4.0, o1 / 4.0) if plano else (h0 / 4.0, h1 / 4.0)
                cara('T', SOLADO if k == 5 else LADRILLO, [fa[k], fa[k + 1], fila[k + 1], fila[k]], uvs=[(sa / 4.0, v0), (sa / 4.0, v1), (s / 4.0, v1), (s / 4.0, v0)], hacia=hacia)
        if math.hypot(x, z + 60.0) < 420.0 and i < n:
            cuantas = max(1, int(round(abs(s1 - s0) / n / 3.0)))
            for c in range(cuantas):
                sx, sz, sy = punto_en(s + (s1 - s0) / n * (c + 0.5) / cuantas)
                giro = math.atan2(-lz, lx)
                for lado in (-1, 1):
                    cubo('T', PIEDRA, P(sx + lx * lado * (w + 0.3), sz + lz * lado * (w + 0.3), sy + 1.4), (0.6, 1.7, 0.9), giro)
        antes = (fila, s)
muralla(S_TORRE, float(LARGO[-1]), 7.0); muralla(S_ATRAS, 0.0, 7.0)
def torre_lejos (x, z, y, giro, fina):
    """Una torre de vigía: cuerpo, cornisa, almenas, ventanas de arco y, de cerca, su caseta."""
    m = en(x, z, 0.0, giro)
    q = lambda a, b, c: m @ V((a, b, c)); r3 = m.to_3x3()
    def cajon (w, y0, y1, techo=SOLADO):
        for i in range(4):
            (ax, ay), (bx, by) = [(-1, -1), (1, -1), (1, 1), (-1, 1)][i], [(1, -1), (1, 1), (-1, 1), (-1, -1)][i]
            filas = [y0, (y0 + y1) / 2, y1] if y1 - y0 > 8 else [y0, y1]
            for a, b in zip(filas, filas[1:]):
                cara('T', LADRILLO, [q(ax * w, ay * w, a), q(bx * w, by * w, a), q(bx * w, by * w, b), q(ax * w, ay * w, b)],
                     uvs=[(0, a / 4), (w / 2, a / 4), (w / 2, b / 4), (0, b / 4)], hacia=r3 @ V((ax + bx, ay + by, 0)))
        cara('T', techo, [q(-w, -w, y1), q(w, -w, y1), q(w, w, y1), q(-w, w, y1)], hacia=ARRIBA, baldosa=3.2)
    cajon(5.0, y - 12.0, y + 6.0); cajon(5.3, y + 5.7, y + 6.2)
    for i in range(4):
        r = M.Rotation(i * math.pi / 2, 4, 'Z')
        for k in range(5):
            cubo('T', PIEDRA, (m @ r) @ V((-4.4 + 2.2 * k, 5.0, y + 6.7)), (1.2, 0.5, 1.0), giro + i * math.pi / 2)
        if fina:
            for a in (-2.6, 0.0, 2.6):
                cara('T', SOMBRA, [(m @ r) @ V((a + u, 5.04, y + v)) for u, v in [(-0.55, 2.2), (0.55, 2.2)] + [(0.55 * math.cos(w_), 3.5 + 0.55 * math.sin(w_)) for w_ in np.linspace(0, math.pi, 5)]], hacia=(m @ r).to_3x3() @ V((0, 1, 0)))
    if fina:
        cajon(2.7, y + 6.2, y + 8.3)
        cima = [q(-1.6, 0, y + 10.2), q(1.6, 0, y + 10.2)]
        al = [q(-3.4, -3.4, y + 8.2), q(3.4, -3.4, y + 8.2), q(3.4, 3.4, y + 8.2), q(-3.4, 3.4, y + 8.2)]
        for pts, h in (([al[0], al[1], cima[1], cima[0]], (0, -1, 0.8)), ([al[2], al[3], cima[0], cima[1]], (0, 1, 0.8)), ([al[1], al[2], cima[1]], (1, 0, 0.8)), ([al[3], al[0], cima[0]], (-1, 0, 0.8))):
            cara('T', TEJA_G, pts, hacia=r3 @ V(h), baldosa=2.0)
for (x, z, y) in CAMINO[:6] + CAMINO[13:]:
    i = int(np.argmin(np.hypot(TRAZA[:, 0] - x, TRAZA[:, 1] - z))); i = min(max(i, 1), len(TRAZA) - 2)
    torre_lejos(x, z, y, math.atan2(-(TRAZA[i + 1, 1] - TRAZA[i - 1, 1]), TRAZA[i + 1, 0] - TRAZA[i - 1, 0]), math.hypot(x, z + 60.0) < 480.0)
# Las últimas sierras, azules, cerrando el horizonte.
for x0, z0, x1, z1, ancho, alto in ((-2300.0, -1500.0, 1500.0, -2350.0, 620.0, 520.0), (1200.0, -2300.0, 2350.0, 700.0, 600.0, 470.0), (-2350.0, 900.0, -2200.0, -1700.0, 600.0, 450.0), (2200.0, 900.0, -2200.0, 2250.0, 620.0, 430.0)):
    sierra('T', MONTE_L, x0, z0, x1, z1, ancho, alto, y0=VALLE)
cupula('CP', CIELO, 3300.0, 0.0, -80.0)

# ==================================================================================
# 6. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'P': ('luzS-pista', 'atlas', 'luzS'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-pekin', ['P', 'EV', 'EP']), ('lugar-pekin-ciudad', ['T', 'CP'])],
    # De día, la receta de Salónica: sol fuerte y algo dorado, cielo muy flojo.
    sol_hacia=SOL, sol_color=(1.0, 0.88, 0.7), sol_fuerza=7.5, cielo_fuerza=0.12, cielo_altura=42, cielo_giro=150,
    escala=0.62, satura=0.9, no_alumbran=('CP',), suaves=('monte-lejos', 'ladera-otono', 'bosque-otono'), fundir=True,
    huecos=[(('T', 'CP'), -MURO, MURO, ZT1, ZT0 + 8.0)])
