# Nápoles: el Lungomare con el Castel dell'Ovo y el Vesubio, hecho en Blender (06/10/2026).
#   blender -b -P herramientas/blender/lugar_napoles.py              (entero)
#   blender -b -P herramientas/blender/lugar_napoles.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_napoles.py -- --reusar  (retocar la luz)
#
# Isidro pidió para Italia «lo mismo que en los de España y Francia» y eligió para
# Nápoles: el sitio MÁS FAMOSO que no sean ruinas, los alienz EN NAVE como siempre,
# DE DÍA y llegada larga. El más famoso es la postal de la bahía: el paseo
# marítimo (Via Partenope) con el Castel dell'Ovo en su islote y el Vesubio al
# otro lado del agua. Misma receta que Madrid, Valencia, Marsella y Lyon
# (horneado.py).
#
# Cómo es de verdad: el Lungomare corre de oeste a este pegado al mar, que queda
# al sur. Aquí se juega en el paseo mirando al ESTE:
#   · a la DERECHA la balaustrada blanca, la escollera de rocas claras y el mar,
#     con las barcas de pesca; más allá, el Castel dell'Ovo de toba amarilla en su
#     islote, unido a tierra por su puente, con el Borgo Marinari al pie;
#   · a la IZQUIERDA la calzada con sus palmeras y la fila de grandes hoteles de
#     colores con terrazas y sombrillas;
#   · al FONDO la bahía y, cerrándola, el Vesubio con el monte Somma a su izquierda.
# REHECHA el 02/01/2027 con su PLANO REAL (datos/napoles.mjs): el muro del paseo es una recta de
# 230 metros, los hoteles de la izquierda son los suyos (con la planta que tienen), el castillo
# ocupa su roca con el Borgo Marinari y su puerto deportivo detrás, y la costa sigue por Santa
# Lucia y el muelle de San Vincenzo hasta Torre del Greco. Antes era una caja amarilla, filas de
# casas repetidas y un volcán de papel.
#
# Jugando, en un móvil en vertical, la cámara mira al suelo: se ven el paseo, la
# balaustrada con el mar y el pie de los hoteles. El castillo, la bahía y el
# volcán los enseña el vuelo.

import os, sys, math, random, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
import autos
from vida import vn, vn_np, mt, pasos, roca, palma_rica
from plano_real import *
H.EMPAQUE = 'estantes'
AQUI = os.path.dirname(os.path.abspath(__file__)); DATOS = json.load(open(os.path.join(AQUI, 'datos', 'napoles.json'), encoding='utf8'))

SOL = (0.55, 0.66, 0.52)                 # la tarde: del suroeste, que es cuando alumbra el castillo y el volcán
iniciar('napoles', 1647, eje=(40.0, -120.0), encendidas=0.0, reflejo=(0.05, 0.1, 0.2))

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
def tex_mar ():
    """El golfo, azul y de UN tono: con ondas dibujadas, repetido se veía a rayas."""
    n = 256; a = lienzo(n, n, (0.11, 0.35, 0.50)) * (0.9 + 0.2 * nube(n, n, 5, 5))[..., None]
    a *= (0.97 + 0.06 * E.rng.random((n, n)).astype(np.float32))[..., None]
    return guardar('mar-napoles', np.clip(a, 0, 1), 86)

def tex_via ():
    """La calzada, gris clara: la de siempre salía casi negra y los soldados se perdían al cruzarla."""
    a = np.tile(foto('asphalt_02', 128, 0x86837e, 0.8), (4, 1, 1)) * (0.92 + 0.16 * nube(512, 128, 9, 3))[..., None]; a[40:260, 0:5] = (0.90, 0.89, 0.85); a[:, 56:70] *= 0.94; return guardar('via-napoles', np.clip(a, 0, 1), 84)

def tex_basalto ():
    """El basolato: losas grandes de lava gris a matajunta."""
    a = lienzo(256, 256, (0.60, 0.59, 0.57)) + ruido(256, 256, 0.06)[..., None]
    for i in range(4):
        y0 = i * 64
        desp = (i % 2) * 48
        a[y0:y0 + 2] *= 0.7
        for x in range(desp, 256 + 96, 96):
            a[y0:y0 + 64, x % 256:(x % 256) + 2] *= 0.72
            a[y0 + 2:y0 + 64, (x % 256) + 2:min(256, (x % 256) + 96)] *= 0.93 + 0.12 * random.random()
    return guardar('basalto', a)

BASALTO = material('basalto', tex_basalto(), rug=0.8)
PIEDRA = material('piedra-clara', de_polyhaven('pavement_02', 512, 0xd8d2c4), rug=0.85)
BLANCO = material('piedra-blanca', de_polyhaven('sandstone_blocks_08', 512, 0xf1ede2), rug=0.8)
TUFO = material('tufo', de_polyhaven('sandstone_blocks_08', 512, 0xc9ab78), rug=0.9)
TUFO_VIEJO = material('tufo-viejo', de_polyhaven('castle_wall_varriation', 512, 0xae9670), rug=0.9)
MUELLE = material('muelle', de_polyhaven('castle_wall_varriation', 512, 0xa39a8a), rug=0.9)
ROCA = material('roca', de_polyhaven('rock_face_03', 512, 0xc4bcac), rug=0.95)
ROCA_MOJ = material('roca-mojada', de_polyhaven('rock_face_03', 512, 0x9c9584), rug=0.8)
ROCA_ISLA = material('roca-isla', de_polyhaven('rock_face_03', 512, 0xa89a7c), rug=0.95)
MAR = material('mar', tex_mar(), rug=0.1)
CALZADA = material('calzada', tex_via(), rug=0.95)
ACERA = material('acera', de_polyhaven('pavement_02', 512, 0xa9a39a), rug=0.9)
TEJA = material('teja', de_polyhaven('ceramic_roof_01', 512, 0xb0603c, contraste=0.9), rug=0.9)
AZOTEA = material('azotea', tex_azotea((0.6, 0.55, 0.48)))
HIERRO = material('hierro', color=(0.13, 0.15, 0.14), rug=0.5)
GRUA = material('grua', color=(0.9, 0.62, 0.12), rug=0.6)
NEGRO = material('negro', color=(0.03, 0.03, 0.035))
CASCO_AZUL = material('casco-azul', color=(0.1, 0.2, 0.42), rug=0.5)
BARCO_BLANCO = material('barco-blanco', color=(0.93, 0.93, 0.9), rug=0.5)
CHIMENEA = material('chimenea', color=(0.8, 0.16, 0.12), rug=0.5)
# Los colores de Nápoles: ocre, salmón, rojo pompeyano, crema y amarillo, con postigos verdes.
PALETA = [((0.9, 0.72, 0.42), (0.22, 0.38, 0.28)), ((0.9, 0.62, 0.5), (0.3, 0.42, 0.34)), ((0.74, 0.32, 0.25), (0.86, 0.82, 0.72)),
          ((0.93, 0.87, 0.72), (0.25, 0.4, 0.3)), ((0.95, 0.84, 0.52), (0.36, 0.3, 0.24)), ((0.86, 0.78, 0.7), (0.4, 0.26, 0.2))]
FACHADAS = [material(f'f-napoles-{i}', tex_postigos(f'napoles-{i}', b, p)) for i, (b, p) in enumerate(PALETA)]
HOTELES = [material(f'f-hotel-{i}', tex_crema(f'hotel-{i}', c, balcon=0.9)) for i, c in enumerate([(0.93, 0.88, 0.76), (0.92, 0.74, 0.6), (0.9, 0.8, 0.56), (0.88, 0.84, 0.8)])]
HOJAS = [material(f'hojas-{i}', color=c, rug=1.0) for i, c in enumerate([(0.16, 0.3, 0.1), (0.2, 0.36, 0.13), (0.25, 0.4, 0.15)])]
PALMA = [material(f'palma-{i}', color=c, rug=1.0) for i, c in enumerate([(0.2, 0.36, 0.12), (0.26, 0.42, 0.16)])]
TRONCO = material('tronco', color=(0.4, 0.31, 0.22))
COCHES = [material(f'coche-{i}', color=c, rug=0.35) for i, c in enumerate([(0.82, 0.82, 0.84), (0.12, 0.12, 0.13), (0.62, 0.1, 0.08), (0.1, 0.22, 0.5), (0.9, 0.86, 0.72), (0.9, 0.72, 0.1)])]
LUNA = material('coche-luna', color=(0.05, 0.07, 0.1), rug=0.2)
BARCAS = [material(f'barca-{i}', color=c, rug=0.6) for i, c in enumerate([(0.92, 0.92, 0.88), (0.12, 0.32, 0.62), (0.75, 0.16, 0.12), (0.1, 0.5, 0.46), (0.94, 0.8, 0.3)])]
MADERA = material('madera', color=(0.5, 0.36, 0.22), rug=0.9)
TOLDOS = [material(f'toldo-{i}', color=c, rug=0.9) for i, c in enumerate([(0.95, 0.94, 0.9), (0.78, 0.16, 0.14), (0.14, 0.4, 0.3), (0.95, 0.82, 0.3)])]
FAROLA = material('brillo-farola', color=(1.0, 0.9, 0.7), emite=1.5)
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.84, 0.9, 0.95)), (0.07, (0.74, 0.85, 0.96)), (0.25, (0.46, 0.69, 0.94)), (0.6, (0.24, 0.5, 0.88)), (1.0, (0.13, 0.36, 0.78))],
    (SOL[0], SOL[2]), 0.6, (0.25, 0.22, 0.15), ((1.0, 1.0, 1.0), (0.92, 0.94, 0.98)), cuanta_nube=0.14), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. LO QUE RODEA AL CAMPO
# ==================================================================================
config_suelo(-1560, 1700, -2640, 1400, (-130, 420), (-480, 120))
IZQ, BALA = -8.8, 9.4                    # el paseo de juego va de la calzada a la balaustrada
Z_CERCA, Z_FIN = 34.0, -384.0            # donde la costa tuerce hacia Santa Lucia
Z_MURO = -172.3                          # donde acaba la recta: de ahí sale el puente del castillo
MAR_Y = -3.0
ESCOLLERA = 16.5                         # hasta dónde llegan las rocas

# --- el paseo: basalto con cenefas de piedra clara ------------------------------------
# 15/12: la pista, pintada de una pieza (pista.py). Era una losa de 4 m repetida y
# de lejos, una franja lisa (Isidro: «trozos sin detalle, como plano»). Ahora el
# basolato de verdad: losas de lava de su tono, las cenefas de piedra clara pintadas
# en la misma textura, la sombra de las palmeras, arena que trae el viento del mar
# junto a la balaustrada, charcos y el rastro de los alienz.
from pista import pista_viva
PISTA, uv_p = pista_viva(
    'pista', IZQ, BALA, -175.0, Z_CERCA, kpx=21.0, losa=(1.2, 0.6),
    tonos=((0.95, 0.95, 0.97), (1.06, 1.05, 1.04), (0.86, 0.86, 0.88), (1.0, 0.98, 0.96), (1.12, 1.1, 1.08)),
    foto=('rock_tile_floor', 0x918d88), foto2=('concrete_floor_worn_001', 0x9a958e), junta_color=(0.34, 0.33, 0.32),
    cenefas=[(IZQ, IZQ + 0.6, (0.86, 0.82, 0.74), (0.6, 0.4)), (BALA - 0.6, BALA, (0.86, 0.82, 0.74), (0.6, 0.4))],
    bandas=[(float(z), 0.35, (0.86, 0.82, 0.74), (0.7, 0.35)) for z in np.arange(22.0, -175.0, -16.0)],
    copas=[(IZQ - 0.9, float(z), 2.6) for z in np.arange(28.0, -180.0, -13.0)],
    hojas=([(0.78, 0.72, 0.58), (0.7, 0.64, 0.5), (0.85, 0.8, 0.68)], [(BALA - 2.6, BALA - 0.6)]),
    charcos=[(5.2, -26.0, 1.2, 0.8), (-3.6, -71.0, 0.9, 1.4), (1.8, -118.0, 1.5, 0.9)],
    manchas=60, grietas=24, rastro=12, pisadas=14, semilla=6)
rect('S', PISTA, IZQ, BALA, -175.0, Z_CERCA, 0.0,
     uvs=[uv_p(IZQ, Z_CERCA), uv_p(BALA, Z_CERCA), uv_p(BALA, -175.0), uv_p(IZQ, -175.0)])
suelo('GN', BASALTO, IZQ, BALA, Z_FIN, -175, 0.0, 4.0)

# --- la balaustrada blanca, con sus farolas de hierro -------------------------------------
caja('E', BLANCO, BALA, BALA + 0.55, Z_MURO, 300.0, MAR_Y, 0.34, baldosa=3)                  # el murete
caja('E', BLANCO, BALA - 0.05, BALA + 0.6, Z_MURO, 300.0, 0.92, 1.08, baldosa=3)             # el pasamanos
for z in np.arange(33.0, Z_MURO, -1.1):                                                     # los balaustres
    cubo('EV', BLANCO, P(BALA + 0.27, z, 0.63), (0.2, 0.2, 0.6))
for z in np.arange(30.0, -175.0, -17.0):
    caja('EV', BLANCO, BALA - 0.12, BALA + 0.67, z - 0.4, z + 0.4, 0.0, 1.3, baldosa=3)      # el pilar
    barra('EV', HIERRO, P(BALA + 0.27, z, 1.3), P(BALA + 0.27, z, 5.6), 0.15)
    for dz in (-0.55, 0.55):
        barra('EV', HIERRO, P(BALA + 0.27, z, 5.2), P(BALA + 0.27, z + dz, 5.5), 0.08)
        cubo('EP', FAROLA, P(BALA + 0.27, z + dz, 5.35), (0.38, 0.38, 0.42))
for z in np.arange(24.0, -170.0, -17.0):                                                    # los bancos, del lado de la calzada
    caja('EV', PIEDRA, IZQ + 0.25, IZQ + 0.95, z - 1.2, z + 1.2, 0.0, 0.45, baldosa=3)

# --- la escollera: bloques de caliza echados hasta el agua, seis hiladas como en el de verdad -------
def penasco (grupo, x, z, y, tam, mat=None):
    roca(grupo, mat or (ROCA_MOJ if y < MAR_Y + 0.9 else ROCA), x, z, y + tam * 0.3, tam * 0.62, chato=random.uniform(0.62, 0.9), baldosa=3.0)
for fila in range(6):
    z = 78.0
    while z > Z_MURO + 2:
        tam = random.uniform(1.6, 2.7); penasco('EV', BALA + 1.6 + fila * 2.3 + random.uniform(-0.6, 0.6), z, -0.9 - fila * 0.52 + random.uniform(-0.3, 0.2), tam); z -= tam * random.uniform(0.85, 1.15)
rect('EP', MAR, BALA + 0.5, 1700, -900, 1400, MAR_Y, baldosa=26.0)

@vivo('flota')
def barca (grupo, x, z, giro, largo=4.6):
    """Un gozzo: casco de dos puntas, borda y bancada."""
    c, s = math.cos(giro), math.sin(giro)
    def g (dx, dz, y):
        return P(x + dx * c - dz * s, z + dx * s + dz * c, y)
    m = random.choice(BARCAS)
    a = largo / 2
    b = largo * 0.19
    borde = [(-a, 0), (-a * 0.6, b), (a * 0.5, b), (a, 0), (a * 0.5, -b), (-a * 0.6, -b)]
    for i in range(6):
        (x0, z0), (x1, z1) = borde[i], borde[(i + 1) % 6]
        cara(grupo, m, [g(x0 * 0.82, z0 * 0.7, MAR_Y - 0.1), g(x1 * 0.82, z1 * 0.7, MAR_Y - 0.1), g(x1, z1, MAR_Y + 0.55), g(x0, z0, MAR_Y + 0.55)])
    cara(grupo, MADERA, [g(px * 0.92, pz * 0.86, MAR_Y + 0.3) for px, pz in borde], hacia=ARRIBA)
    cara(grupo, m, [g(-0.15, -b * 0.9, MAR_Y + 0.5), g(0.25, -b * 0.9, MAR_Y + 0.5), g(0.25, b * 0.9, MAR_Y + 0.5), g(-0.15, b * 0.9, MAR_Y + 0.5)], hacia=ARRIBA)
for _ in range(16):                                                                           # barcas fondeadas cerca del paseo
    barca('EV', random.uniform(31, 52), random.uniform(-140, 20), random.uniform(0, 6.3))

# --- la calzada, las palmeras y las terrazas -------------------------------------------------
suelo('GN', CALZADA, -18.0, IZQ, Z_FIN, 120, 0.0, carriles=(-18.0, 4.6, 'z'))
for z in np.arange(Z_CERCA, -180.0, -6.0): caja('EV', PIEDRA, IZQ - 0.25, IZQ, z - 6.0, z, 0.0, 0.16, baldosa=3)                      # el bordillo
suelo('GN', ACERA, -21.5, -18.0, Z_FIN, 120, 0.06, 4.0)
for z in np.arange(28.0, -180.0, -13.0):
    palma_rica('EV', IZQ - 0.9 + random.uniform(-0.15, 0.15), z, 0.0, random.uniform(7.2, 9.4), random.uniform(0, 6.3), random.uniform(0.2, 0.7), hojas=19, largo=3.3)
for z in np.arange(30.0, -180.0, -6.3):
    if random.random() < 0.3:
        continue
    autos.auto('EV', -16.7, z, random.gauss(0, 0.03) + math.pi * (random.random() < 0.3), tipo=autos.tipo_de(-16.7, z))

def sombrilla (x, z):
    m = random.choice(TOLDOS)
    barra('EV', HIERRO, P(x, z, 0.06), P(x, z, 2.5), 0.07)
    cima = P(x, z, 2.75)
    borde = [P(x + 1.25 * math.cos(2 * math.pi * i / 8), z + 1.25 * math.sin(2 * math.pi * i / 8), 2.25) for i in range(8)]
    for i in range(8):
        cara('EV', m, [cima, borde[i], borde[(i + 1) % 8]], hacia=ARRIBA)
    cubo('EV', MADERA, P(x, z, 0.5), (0.8, 0.8, 0.06))
z = 26.0
while z > -176:
    if random.random() < 0.7:
        sombrilla(-19.9, z)
    z -= random.uniform(2.9, 4.2)

# --- los edificios de verdad, con su planta: los grandes hoteles de Via Partenope y Santa Lucia ------
CAMARAS = [(215, 300, 226, -400), (112, 190, 30, -300), (60, 112, 5, -120)]; CAM3 = [P(a, b, 60) for a, b, *_ in CAMARAS] + [P(0, 44, 24)]
seve = lambda x, z, m=17.0: any((lambda u, v: (u[0] * v[0] + u[1] * v[1]) > math.cos(math.radians(m)) * math.hypot(*u) * math.hypot(*v))((x - a, z - b), (c - a, d - b)) for a, b, c, d in CAMARAS)
def centro_de (p): return sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
# Cinco casas de colores: muro, cerco y postigo. De cada una, el bajo con su tienda, la planta noble,
# el piso corriente y el ático, dibujados en metros.
COLORES = [((0.90, 0.86, 0.77), (0.97, 0.95, 0.90), (0.33, 0.42, 0.36)), ((0.87, 0.67, 0.53), (0.95, 0.90, 0.82), (0.30, 0.38, 0.34)), ((0.90, 0.75, 0.46), (0.96, 0.92, 0.84), (0.36, 0.30, 0.24)),
           ((0.74, 0.40, 0.31), (0.92, 0.86, 0.76), (0.76, 0.74, 0.66)), ((0.82, 0.77, 0.70), (0.93, 0.91, 0.86), (0.42, 0.34, 0.28))]
PI = Pieles(1792, 1536, (0.8, 0.75, 0.66), k=60.0); VANO = 3.8
def pinta_vano (n, c, que):
    muro, cerco, post = (np.array(q, np.float32) for q in c); al = {'bajo': 5.0, 'noble': 4.6, 'piso': 3.9, 'atico': 3.6}[que]; v, X, Y = PI.celda(f'{que}{n}', VANO, al); rng = np.random.default_rng(n * 7 + len(que))
    h, w = X.shape; v[:] = muro; v *= (0.93 + 0.1 * vn_np(X * 1.3 + n * 9, Y * 0.8 + n * 5) + 0.05 * vn_np(X * 7, Y * 7))[..., None]; v[(Y > al - 0.28)] = cerco; v[(Y > al - 0.36) & (Y <= al - 0.28)] *= 0.72
    if que == 'bajo':
        v[:] = cerco * 0.93; v[(Y % 0.62 < 0.05)] *= 0.8; m = en_arco(X, Y, 0, 0.0, 2.9, 1.32); v[m] = (0.15, 0.16, 0.17); v[m & (Y < 2.9) & (np.abs(X) < 1.2)] = (0.26, 0.29, 0.30); v[m & ((np.abs(X) < 0.05) | (np.abs(Y - 2.8) < 0.06) | (np.abs(Y - 0.5) < 0.05))] = (0.52, 0.40, 0.26); v[en_arco(X, Y, 0, 0.0, 2.9, 1.5) & ~m] = cerco * 1.02; v[en_caja(X, Y, -1.45, 1.45, 2.5, 3.0)] = [(0.70, 0.16, 0.13), (0.92, 0.90, 0.84), (0.16, 0.36, 0.29), (0.85, 0.66, 0.28), (0.22, 0.32, 0.48)][n]; v[en_caja(X, Y, -1.45, 1.45, 2.42, 2.5)] *= 0.5; return
    y0, y1, m_ = {'noble': (0.25, 3.3, 0.68), 'piso': (0.25, 2.7, 0.62), 'atico': (0.9, 2.5, 0.56)}[que]
    v[en_caja(X, Y, -m_ - 0.22, m_ + 0.22, y0 - 0.1, y1 + 0.24)] = cerco; v[en_caja(X, Y, -m_ - 0.3, m_ + 0.3, y1 + 0.24, y1 + 0.42)] = cerco * 1.03; v[en_caja(X, Y, -m_ - 0.3, m_ + 0.3, y1 + 0.14, y1 + 0.24)] *= 0.62
    if que == 'noble': f = (Y > y1 + 0.42) & (Y < y1 + 0.95 - np.abs(X) * 0.5); v[f] = cerco
    v[en_caja(X, Y, -m_, m_, y0, y1)] = np.array((0.20, 0.25, 0.28)) * 1.1; v[en_caja(X, Y, -m_, m_, y0, y1) & ((np.abs(X) < 0.05) | (np.abs(Y - y0 - 1.9) < 0.04))] = (0.84, 0.82, 0.77)
    for s in (-1, 1):                                                                            # los postigos, abiertos a los lados
        if que != 'noble': q = en_caja(X * s, Y, m_ + 0.06, m_ + 0.62, y0, y1); v[q] = post; v[q & (Y % 0.16 < 0.05)] = post * 0.72
    if que != 'atico':                                                                           # el balcón: losa, barandilla y su sombra
        anc = 1.35 if que == 'noble' else 1.12; v[en_caja(X, Y, -anc, anc, -0.1, 0.22)] = cerco * 0.98; b = en_caja(X, Y, -anc, anc, 0.22, 1.15)
        if que == 'noble': v[b & ((X % 0.24 < 0.15) | (Y > 1.0))] = cerco * 0.99
        else: v[b & ((X % 0.17 < 0.055) | (Y > 1.07))] = (0.13, 0.15, 0.15)
    v[(Y < 0.1) & (np.abs(X) > 1.3)] *= 0.86
for n_, c_ in enumerate(COLORES):
    for que in ('bajo', 'noble', 'piso', 'atico'): pinta_vano(n_, c_, que)
VIDRIO = PI.celda('vidrio', VANO, 4.0, fondo=(0.30, 0.36, 0.38)); v_, X_, Y_ = VIDRIO; v_[(np.abs((X_ + 1.9) % 1.27) < 0.07) | (Y_ > 3.3) | (Y_ < 0.25)] = (0.90, 0.88, 0.84); v_[(Y_ > 2.3) & (Y_ < 2.36)] = (0.9, 0.88, 0.84); v_[(Y_ > 3.15) & (Y_ < 3.3)] *= 0.6
PIEL = material('pieles-napoles', PI.guardar('pieles-napoles'), rug=0.9)
AZOTEAS = [material(f'azotea-{i}', tex_azotea(c)) for i, c in enumerate([(0.66, 0.55, 0.46), (0.70, 0.66, 0.60), (0.60, 0.57, 0.54)])]
def plano_techo (grupo, mat, p, y, baldosa=9.0):
    t_ = [P(*q, y) for q in p]
    for tri in tessellate_polygon([t_]):
        q = [t_[i] for i in tri]
        if (q[1] - q[0]).cross(q[2] - q[0]).length > 0.05: cara(grupo, mat, q, hacia=ARRIBA, baldosa=baldosa)
def anillo (grupo, mat, p, y, vuela=0.55, alto=0.7):
    """La cornisa: sale del muro, da su canto y vuelve."""
    f = corrida(p, -vuela); n = len(p)
    for i in range(n):
        j = (i + 1) % n; l = math.hypot(f[j][0] - f[i][0], f[j][1] - f[i][1]) / 3; d = (lambda a, b, s: P((b[1] - a[1]) * s, -(b[0] - a[0]) * s) - P(0, 0))(p[i], p[j], signo_de(p))
        cara(grupo, mat, [P(*f[i], y), P(*f[j], y), P(*f[j], y + alto), P(*f[i], y + alto)], uvs=[(0, 0), (l, 0), (l, alto / 3), (0, alto / 3)], hacia=d); cara(grupo, mat, [P(*f[i], y + alto), P(*f[j], y + alto), P(*p[j], y + alto), P(*p[i], y + alto)], hacia=ARRIBA, baldosa=3.0)
n_ed = 0
for k, c in enumerate(DATOS['casas']):
    p = [tuple(q) for q in c['p']]; (x, z), a_ = centro_de(p), c['a']
    if (x < -95 and z > -262) or z > 72: continue                                                 # Monte Echia, detrás de los hoteles: no se ve desde ninguna parada
    isla = x > 100; bajo = 5.0 < x < 60 and z < -165; cerca = z > -182 and x > -95 and not bajo; g = 'E' if cerca else 'C' if z > -420 else 'T'
    n = 1 if bajo else min(c['n'] or 99, 3) if isla and a_ < 900 else 2 if isla else c['n'] or (6 if a_ > 420 else 5 if a_ > 160 else 3); n = max(n, 6) if cerca and a_ > 900 else n; col = (k * 3 + (1 if isla else 0)) % 5 if not (cerca and a_ > 1000) else [0, 2, 4, 1][n_ed % 4]
    niv = [('vidrio', 4.0)] if bajo else [(f'bajo{col}', 5.0 if not isla else 4.2)] + ([(f'noble{col}', 4.6)] if n > 4 else []) + [(f'piso{col}', 3.9)] * (n - (3 if n > 4 else 2)) + ([(f'atico{col}', 3.6)] if n > 1 else []); alto = sum(q[1] for q in niv)
    for a, b, f in lados_de(p):
        m = (P(*a, alto) + P(*b, alto)) / 2
        if all((q - m).dot(f) <= 0 for q in CAM3): continue                                        # a esa cara no la mira nadie
        if math.hypot(b[0] - a[0], b[1] - a[1]) < 1.3: cara(g, BLANCO, [P(*a, 0), P(*b, 0), P(*b, alto), P(*a, alto)], hacia=f, baldosa=3.0); continue
        fachada(g, PIEL, PI, a, b, niv, VANO, f)
        if cerca and f.x > 0.8 and math.hypot(b[0] - a[0], b[1] - a[1]) > 12:                      # el toldo de las terrazas, hacia el mar
            zs_ = sorted((a[1], b[1])); xm = (a[0] + b[0]) / 2
            for z0 in np.arange(zs_[0] + 1.5, zs_[1] - 7.0, 9.5): cara('EV', TOLDOS[int(abs(z0)) % 4], [P(xm + 0.05, z0, 3.5), P(xm + 0.05, z0 + 7.2, 3.5), P(xm + 2.4, z0 + 7.2, 2.7), P(xm + 2.4, z0, 2.7)], hacia=ARRIBA)
    if len(p) < 30: anillo('EV' if g == 'E' else 'T', BLANCO, p, alto, 0.3 if isla or bajo else 0.6, 0.5 if isla or bajo else 0.8)
    plano_techo(g, AZOTEAS[k % 3], p, alto + 0.05)
    if not bajo and a_ > 250:
        for _ in range(1 if isla else 3):                                                          # los casetones y las terrazas de la azotea
            q = random.choice(p); u = random.uniform(0.25, 0.7); xa, za = q[0] + (x - q[0]) * u, q[1] + (z - q[1]) * u
            if dentro_de(p, xa, za) and all(dentro_de(p, xa + dx, za + dz) for dx in (-3, 3) for dz in (-3, 3)): w_ = random.uniform(1.6, 2.8); caja('T' if g == 'T' else g, BLANCO, xa - w_, xa + w_, za - w_, za + w_, alto, alto + 2.9, techo=AZOTEAS[1], baldosa=3.0)
    n_ed += 1
print('CASAS', n_ed, round(time.time() - H.E.t0, 1), 's')

comprobar_paso(('E', 'EP', 'S', 'EV'))

# ==================================================================================
# 3. LA COSTA, EL CASTILLO Y LA BAHÍA
# ==================================================================================
ORILLA = [tuple(q) for q in DATOS['orilla']]; TIERRA = ORILLA + [(3100.0, -5900.0), (4900.0, -6300.0), (6500.0, -9000.0), (-6000.0, -9000.0), (-6000.0, 246.0)]
def plano_de (nombre, trozo):
    """El plano pintado, con el grano que le falta a un dibujo."""
    im = bpy.data.images.load(os.path.join(AQUI, 'datos', nombre)); im.colorspace_settings.name = 'Non-Color'; w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(h, w, 4)[::-1, :, :3].copy()
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); X, Z = trozo[0] + xx / w * trozo[2], trozo[1] + yy / h * trozo[3]
    t = foto('concrete_floor_worn_001', 256, None, 0.9); t = t / t.mean((0, 1)); px = (np.stack([Z, X]) / 60.0 * 256).astype(int) % 256; a *= 1 + (t[px[0], px[1]] - 1) * 0.4
    return a * (0.88 + 0.24 * vn_np(X / 30.0, Z / 30.0) * 0.6 + 0.24 * vn_np(X / 7.0, Z / 7.0) * 0.4)[..., None]
S_ = DATOS['plano']; CIUDAD = material('plano-napoles', guardar('napoles-plano', np.clip(plano_de('napoles-plano.webp', S_), 0, 1), 84), rug=1.0)
uv_ciu = lambda x, z: (min(0.9995, max(0.0005, (x - S_[0]) / S_[2])), min(0.9995, max(0.0005, 1 - (z - S_[1]) / S_[3])))
def que_suelo (x0, x1, z0, z1):
    if x0 >= -21.6 and x1 <= BALA + 0.6 and z0 >= Z_FIN - 0.1: return None
    return (CIUDAD, uv_ciu) if seve((x0 + x1) / 2, (z0 + z1) / 2, 21.0 if z0 < -500 else 34.0) else None
terreno_plano('G', TIERRA, pasos((-1560, -400, 58), (-400, -21.5, 21), (-21.5, BALA + 0.55, 31), (BALA + 0.55, 440, 21)), pasos((-2640, -900, 58), (-900, Z_FIN, 24), (Z_FIN, 72, 24)), que_suelo, y=-0.01)
for a, b in zip(ORILLA, ORILLA[1:]):                                                            # el canto del muelle, todo alrededor
    l = math.hypot(b[0] - a[0], b[1] - a[1]); m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    if l < 0.3 or m[1] > 60 or m[1] < -2400 or not seve(*m, 24.0) or (abs(a[0] - 10) < 1 and abs(b[0] - 10) < 1): continue
    f = P((b[1] - a[1]) / l, -(b[0] - a[0]) / l) - P(0, 0); f = -f if dentro_de(TIERRA, m[0] + (b[1] - a[1]) / l * 0.4, m[1] - (b[0] - a[0]) / l * 0.4) else f
    cara('C' if m[1] > -600 else 'T', MUELLE, [P(*a, MAR_Y - 1), P(*b, MAR_Y - 1), P(*b, 0.0), P(*a, 0.0)], uvs=[(0, 0), (l / 5, 0), (l / 5, 0.8), (0, 0.8)], hacia=f)
for x0, x1, z0, z1 in ((-4000, BALA + 0.5, -9200, -384), (BALA + 0.5, 4400, -9200, -900), (1700, 4400, -900, 1400)): rect('CP', MAR, x0, x1, z0, z1, MAR_Y, baldosa=26.0)
# Los ojos del puente del castillo, en su cara del mar.
for k in range(7):
    t = (k + 0.5) / 7; a = (46.0 + 90.0 * t, -163.9 + 14.0 * t); u = V((90.0, -14.0, 0)).normalized(); c0 = P(*a, MAR_Y) + V((0.02, -0.08, 0)) + V((0.15, -0.99, 0)) * 0.06
    cara('CP', NEGRO, [c0 + u * 3.6 * math.cos(w) + V((0, 0, 2.3 * math.sin(w))) for w in np.linspace(0, math.pi, 9)], hacia=V((0, -1, 0)))
for a, b in ((( 38.0, -166.0), (139.0, -151.0)), ((54.0, -184.5), (104.0, -178.5))):              # su pretil
    l = math.hypot(b[0] - a[0], b[1] - a[1]); bloque('T', BLANCO, M.Translation(P((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.0)) @ M.Rotation(math.atan2(-(b[1] - a[1]), b[0] - a[0]), 4, 'Z'), (l, 0.5, 1.0), baldosa=3.0)
for l in DATOS['rocas']:                                                                     # las escolleras de fuera
    l = [tuple(q) for q in l]; x0, x1, z0, z1 = caja_de(l)
    if z1 > 20 or not seve(*centro_de(l), 30.0): continue
    for _ in range(int(min(900, (x1 - x0) * (z1 - z0) / 7.0))):
        x, z = random.uniform(x0, x1), random.uniform(z0, z1)
        if dentro_de(l, x, z): penasco('T', x, z, MAR_Y - 0.6 + random.uniform(0, 1.6), random.uniform(2.2, 4.0))

# --- el Castel dell'Ovo: la roca, el talud, el recinto con su pretil y los cuerpos de arriba --------
def tex_castillo ():
    """36 × 30 m de muralla de toba: sillares dorados, remiendos, chorreras y las pocas ventanas que tiene."""
    n = 1024; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); X, Y = xx / n * 36.0, 30.0 - yy / n * 30.0; base = foto('castle_wall_varriation', 512, 0xb5986c, 0.9); a = np.tile(base, (2, 2, 1))[:n, :n].copy()
    fila = np.floor(Y / 0.55); a *= (0.90 + 0.2 * vn_np(np.floor((X + (fila % 2) * 0.5) / 1.05) * 3.7, fila * 2.9))[..., None]; a[(Y % 0.55 < 0.05)] *= 0.84; a[((X + (fila % 2) * 0.5) % 1.05 < 0.05)] *= 0.9
    a *= (0.78 + 0.44 * (vn_np(X / 7.2, Y / 6.0) * 0.6 + vn_np(X / 2.25, Y / 2.5) * 0.4))[..., None]; rem = np.clip((vn_np(X / 4.5 + 7, Y / 3.75 + 3) - 0.62) * 7, 0, 1)[..., None]; a = a * (1 - 0.45 * rem) + np.array((0.80, 0.72, 0.58)) * 0.45 * rem
    hum = np.clip(1 - (Y + 3.0 * vn_np(X / 3.0, 0 * X)) / 6.0, 0, 1)[..., None]; a = a * (1 - 0.5 * hum) + np.array((0.36, 0.34, 0.26)) * 0.5 * hum
    rng = random.Random(5)
    for y0, h_, w_, paso, p_ in ((12.6, 0.9, 0.35, 6.0, 0.6), (17.0, 1.9, 0.75, 6.0, 0.55), (21.8, 2.0, 0.8, 4.5, 0.7), (26.4, 1.6, 0.7, 6.0, 0.5)):
        for k in range(int(36 / paso)):
            if rng.random() > p_: continue
            cx = (k + 0.5) * paso + rng.uniform(-0.9, 0.9); ch = en_caja(X, Y, cx - w_ * 0.7, cx + w_ * 0.7, y0 - 5.5, y0); a[ch] *= (0.84 + 0.14 * np.clip((y0 - Y) / 5.5, 0, 1))[ch][..., None]
            a[en_caja(X, Y, cx - w_ - 0.28, cx + w_ + 0.28, y0 - 0.25, y0 + h_ + 0.3)] = (0.80, 0.71, 0.55); a[en_caja(X, Y, cx - w_, cx + w_, y0, y0 + h_)] = (0.11, 0.105, 0.10)
    a[(Y > 15.4) & (Y < 15.75)] *= 1.14; a[(Y > 15.2) & (Y <= 15.4)] *= 0.72; return guardar('castillo', np.clip(a, 0, 1), 86)
CASTILLO = material('castillo', tex_castillo(), rug=0.95)
def muralla (grupo, mat, A, ya, B, yb, u0=0.0, sube=0.0, grano=False):
    """Un cinturón cerrado de muro entre dos plantas iguales; la textura, por metros."""
    s, n, u = signo_de(A), len(A), u0
    for i in range(n):
        j = (i + 1) % n; l = math.hypot(B[j][0] - B[i][0], B[j][1] - B[i][1])
        if l < 0.05: continue
        u1, d = u + l / 36.0, P((B[j][1] - B[i][1]) * s, -(B[j][0] - B[i][0]) * s) - P(0, 0); q = [P(*A[i], ya[i] if grano else ya), P(*A[j], ya[j] if grano else ya), P(*B[j], yb), P(*B[i], yb)]
        cara(grupo, mat, q, uvs=[(u, (ya if not grano else 0) / 30 + sube), (u1, (ya if not grano else 0) / 30 + sube), (u1, yb / 30 + sube), (u, yb / 30 + sube)] if mat is CASTILLO else None, hacia=d, baldosa=None if mat is CASTILLO else 9.0); u = u1
def terraza (grupo, p, y, pretil=1.2, grueso=0.9, suelo_=None):
    """La azotea de un cuerpo: el suelo metido y el pretil con su grueso."""
    q = corrida(p, grueso); s, n = signo_de(p), len(p)
    for i in range(n):
        j = (i + 1) % n
        if math.hypot(p[j][0] - p[i][0], p[j][1] - p[i][1]) < 0.05: continue
        d = P(-(p[j][1] - p[i][1]) * s, (p[j][0] - p[i][0]) * s) - P(0, 0)
        cara('T', TUFO, [P(*p[i], y + pretil), P(*p[j], y + pretil), P(*q[j], y + pretil), P(*q[i], y + pretil)], hacia=ARRIBA, baldosa=4.0); cara('T', TUFO, [P(*q[i], y + 0.05), P(*q[j], y), P(*q[j], y + pretil), P(*q[i], y + pretil)], hacia=d, baldosa=4.0)
    plano_techo(grupo, suelo_ or TUFO_VIEJO, q, y, 6.0)
CAS = trocea([tuple(q) for q in DATOS['castillo']] + [tuple(DATOS['castillo'][0])], 14.0)[:-1]; T_C = 29.0
PIE, FALDA_ = corrida(CAS, -1.6), corrida(CAS, -4.4); FALDA_ = [(x + random.uniform(-1.0, 1.0), z + random.uniform(-1.0, 1.0)) for x, z in FALDA_]
muralla('C', ROCA_ISLA, FALDA_, MAR_Y - 1.0, PIE, 3.6); muralla('C', CASTILLO, PIE, 3.6, CAS, 12.0); muralla('C', CASTILLO, CAS, 12.0, CAS, T_C + 1.2); terraza('C', CAS, T_C)
for x, z in trocea(corrida(CAS, -6.0), 3.4):                                                    # las rocas del pie, donde da el mar
    if not dentro_de(TIERRA, x, z) or random.random() < 0.3: penasco('T', x + random.uniform(-2, 2), z + random.uniform(-2, 2), MAR_Y - 0.8 + random.uniform(0, 1.8), random.uniform(2.4, 5.0), ROCA_ISLA)
QC = local(238.0, -197.0, 0.67); qp = lambda a, b: (lambda v: (v.x, -v.y))(QC(a, b))
def cuerpo (a0, a1, b0, b1, y0, y1, u0=0.0, sube=0.0):
    p = [qp(a0, b0), qp(a1, b0), qp(a1, b1), qp(a0, b1)]; muralla('C', CASTILLO, p, y0, p, y1 + 1.0, u0, sube); terraza('C', p, y1, 1.0, 0.7); return p
cuerpo(-58, 16, -15, 15, T_C, 38.5, 0.1, -0.35); cuerpo(-80, -58, -12, 7, T_C, 42.5, 0.4, -0.35); cuerpo(20, 58, -11, 12, T_C, 34.5, 0.7, -0.35); cuerpo(-26, -8, -10, 8, 38.5, 46.0, 0.25, -0.65); cuerpo(60, 84, -8, 9, T_C, 32.0, 0.5, -0.35)
for k in range(0, len(CAS), 2):                                                                 # los contrafuertes, que son lo que le da el bulto
    a, b = CAS[k], CAS[(k + 1) % len(CAS)]; l = math.hypot(b[0] - a[0], b[1] - a[1]); s_ = signo_de(CAS)
    if l < 9: continue
    nx, nz = (b[1] - a[1]) / l * s_, -(b[0] - a[0]) / l * s_; m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); w_ = random.uniform(1.6, 2.6); ux, uz = (b[0] - a[0]) / l * w_, (b[1] - a[1]) / l * w_; h_ = random.uniform(17.0, 25.0); e = lambda q, d: (m[0] + ux * q + nx * d, m[1] + uz * q + nz * d)
    d_ = P(nx, nz) - P(0, 0); cara('C', CASTILLO, [P(*e(-1, 5.0), 0.0), P(*e(1, 5.0), 0.0), P(*e(1, 0.1), h_), P(*e(-1, 0.1), h_)], uvs=[(0.3, 0.05), (0.3 + w_ / 18, 0.05), (0.3 + w_ / 18, 0.4), (0.3, 0.4)], hacia=d_ + V((0, 0, 0.2)))
    for q in (-1, 1): cara('C', CASTILLO, [P(*e(q, 5.0), 0.0), P(*e(q, -0.5), 0.0), P(*e(q, 0.1), h_)], uvs=[(0.1, 0.05), (0.24, 0.05), (0.24, 0.4)], hacia=(P(ux, uz) - P(0, 0)) * q)
for a in np.arange(-56.0, 14.0, 8.0): cuerpo_ = QC(a, -13.2, 38.5); cubo('T', TUFO, cuerpo_ + V((0, 0, 0.8)), (1.4, 1.4, 1.6), 0.67)
barra('T', BLANCO, QC(-70, -3, 42.5), QC(-70, -3, 54.0), 0.2); bandera_ = [QC(-70, -3, 50.4), QC(-64.6, -3, 50.4), QC(-64.6, -3, 53.8), QC(-70, -3, 53.8)]
for k, c_ in enumerate(((0.02, 0.27, 0.07), (0.82, 0.82, 0.8), (0.62, 0.03, 0.03))): m_ = material(f'bandera-{k}', color=c_, rug=0.9); q = [bandera_[0].lerp(bandera_[1], k / 3), bandera_[0].lerp(bandera_[1], (k + 1) / 3), bandera_[3].lerp(bandera_[2], (k + 1) / 3), bandera_[3].lerp(bandera_[2], k / 3)]; cara('T', m_, q, hacia=V((0, -1, 0))); cara('T', m_, q, hacia=V((0, 1, 0)))

# --- la Fontana del Gigante: tres arcos de mármol donde el paseo tuerce -----------------------------
fx, fz = DATOS['sitios']['gigante']; arco_ = lambda c, r, y: [(c + r * math.cos(w), y + r * math.sin(w)) for w in np.linspace(0, math.pi, 9)]
extruido('T', BLANCO, M.Translation(P(fx, fz, 0.0)), [(-6.6, 0.0), (-5.6, 0.0)] + arco_(-4.3, 1.3, 4.4)[::-1] + [(-3.0, 0.0), (-1.9, 0.0)] + arco_(0.0, 1.9, 4.9)[::-1] + [(1.9, 0.0), (3.0, 0.0)] + arco_(4.3, 1.3, 4.4)[::-1] + [(5.6, 0.0), (6.6, 0.0), (6.6, 7.6), (2.4, 7.6), (2.4, 8.8), (0.0, 10.2), (-2.4, 8.8), (-2.4, 7.6), (-6.6, 7.6)], 2.2, baldosa=3.0)

# --- el puerto deportivo del Borgo, los barcos y las velas de la bahía -------------------------------
LONA = [material(f'lona-{i}', color=c, rug=0.8) for i, c in enumerate([(0.86, 0.86, 0.83), (0.04, 0.10, 0.28), (0.80, 0.78, 0.72)])]
@vivo('flota')
def velero (x, z, giro, largo=10.0, vela=False):
    """Un barco de recreo: casco blanco afilado, cabina, palo y, si navega, sus velas."""
    m4 = en(x, z, MAR_Y, giro); q = lambda a, b, c: m4 @ V((a, b, c)); w = largo * 0.15; r3 = m4.to_3x3(); pl = [(-w * 0.8, -largo / 2), (w * 0.8, -largo / 2), (w, 0.0), (w * 0.62, largo * 0.3), (0.0, largo / 2), (-w * 0.62, largo * 0.3), (-w, 0.0)]; m = random.choice(BARCAS[:1] * 4 + BARCAS[1:2] + LONA[:1])
    for a, b in zip(pl, pl[1:] + pl[:1]): cara('T', m, [q(a[0] * 0.7, a[1] * 0.94, -0.2), q(b[0] * 0.7, b[1] * 0.94, -0.2), q(*b, 1.1), q(*a, 1.1)], hacia=r3 @ V(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0)))
    cara('T', MADERA, [q(*a, 1.1) for a in pl], hacia=ARRIBA); cubo('T', BARCO_BLANCO, q(0, -largo * 0.02, 1.45), (w * 1.1, largo * 0.34, 0.7), giro)
    if largo > 7.5:
        barra('T', BARCO_BLANCO, q(0, largo * 0.08, 1.1), q(0, largo * 0.08, largo * 1.25), 0.14); barra('T', random.choice(LONA), q(0, largo * 0.06, 2.0), q(0, -largo * 0.4, 2.0), 0.34)
        if vela: cara('T', LONA[0], [q(0, largo * 0.05, 2.1), q(0.5, -largo * 0.4, 2.1), q(0, largo * 0.07, largo * 1.2)]); cara('T', LONA[2], [q(0, largo * 0.12, 1.9), q(0.4, largo * 0.46, 1.5), q(0, largo * 0.09, largo * 1.1)])
n_b = 0
for l in DATOS['espigones']:
    l = [tuple(q) for q in l]; (xa, za), (xb, zb) = l[0], l[-1]; lg = math.hypot(xb - xa, zb - za)
    if za > -140 or za < -420 or lg < 8: continue
    dx, dz = (xb - xa) / lg, (zb - za) / lg; bloque('T', MADERA, M.Translation(P((xa + xb) / 2, (za + zb) / 2, MAR_Y + 0.5)) @ M.Rotation(math.atan2(-dz, dx), 4, 'Z'), (lg, 2.0, 0.5), baldosa=3.0)
    for s in np.arange(3.0, lg - 1.0, 3.7):
        for lado in (-1, 1):
            if random.random() < 0.22: continue
            la = random.uniform(5.5, 11.5); velero(xa + dx * s - dz * lado * (la / 2 + 1.4), za + dz * s + dx * lado * (la / 2 + 1.4), math.atan2(dz * lado, -dx * lado), la); n_b += 1
for z in np.arange(-198.0, -302.0, -3.9): velero(45.0, z, -math.pi / 2, random.uniform(6.0, 9.5)); n_b += 1
for x in np.arange(112.0, 262.0, 4.2):
    if random.random() < 0.8: velero(x, -350.5, 0.0, random.uniform(7.0, 11.0)); n_b += 1
for x, z in ((96.0, -36.0), (150.0, 60.0), (176.0, -38.0), (280.0, -60.0), (330.0, 30.0), (262.0, 96.0), (120.0, 92.0), (372.0, -150.0), (196.0, 20.0)): velero(x, z, random.uniform(0, 6.3), random.uniform(8.0, 13.0), random.random() < 0.55)
for _ in range(26):                                                                          # las velas de la bahía
    x, z = random.uniform(-330.0, 900.0), random.uniform(-2100.0, -560.0)
    if not dentro_de(TIERRA, x, z): velero(x, z, random.uniform(0, 6.3), random.uniform(10.0, 15.0), True)
def tex_camarotes ():
    n = 128; a = lienzo(n, n * 2, (0.90, 0.90, 0.88)); yy, xx = np.mgrid[0:n, 0:n * 2]; a[(yy % 32 > 9) & (yy % 32 < 26) & (xx % 16 > 3)] = (0.24, 0.30, 0.36); a[(yy % 32 >= 20) & (yy % 32 < 26) & (xx % 16 > 3)] = (0.52, 0.60, 0.64); return guardar('camarotes', a, 84)
CAMAROTES = material('camarotes', tex_camarotes(), rug=0.6)
@vivo('flota')
def crucero (x, z, giro, L, casco):
    """Un barco de pasajeros: casco con la proa lanzada, las cubiertas de camarotes y la chimenea."""
    m4 = en(x, z, MAR_Y, giro); W = L * 0.062
    def piso_ (b0, b1, w, y0, y1, mat, punta=0.0, sale=0.0):
        pl = [(-w * 0.86, b0), (w * 0.86, b0), (w, b0 + 4), (w, b1 - punta), (w * 0.45, b1 - punta * 0.35), (0.0, b1), (-w * 0.45, b1 - punta * 0.35), (-w, b1 - punta), (-w, b0 + 4)] if punta else [(-w, b0), (w, b0), (w, b1), (-w, b1)]
        for a, b in zip(pl, pl[1:] + pl[:1]):
            l = math.hypot(b[0] - a[0], b[1] - a[1]) / 26; q = [m4 @ V((a[0], a[1], y0)), m4 @ V((b[0], b[1], y0)), m4 @ V((b[0], b[1] + (sale if b[1] > b1 - punta * 0.5 else 0), y1)), m4 @ V((a[0], a[1] + (sale if a[1] > b1 - punta * 0.5 else 0), y1))]
            cara('T', mat, q, uvs=[(0, 0), (l, 0), (l, (y1 - y0) / 12), (0, (y1 - y0) / 12)], hacia=m4.to_3x3() @ V((b[1] - a[1], -(b[0] - a[0]), 0)))
        cara('T', BARCO_BLANCO, [m4 @ V((a[0], a[1] + (sale if a[1] > b1 - punta * 0.5 else 0), y1)) for a in pl], hacia=ARRIBA)
    k = L / 200; piso_(-L / 2, L / 2 - 6 * k, W, -1.0, 9.0 * k, casco, L * 0.2, 6 * k); piso_(-L * 0.47, L * 0.30, W * 0.98, 9.0 * k, 21.0 * k, CAMAROTES, L * 0.06); piso_(-L * 0.44, L * 0.25, W * 0.9, 21.0 * k, 27.0 * k, CAMAROTES, L * 0.04); piso_(-L * 0.30, L * 0.2, W * 0.7, 27.0 * k, 30.0 * k, CAMAROTES)
    piso_(-L * 0.26, -L * 0.18, W * 0.34, 30.0 * k, 41.0 * k, CHIMENEA); cubo('T', NEGRO, m4 @ V((0, -L * 0.22, 41.6 * k)), (W * 0.7, L * 0.085, 1.6 * k), giro)
crucero(-70.0, -1360.0, 2.5, 260.0, BARCO_BLANCO); crucero(330.0, -860.0, -1.2, 96.0, CASCO_AZUL); crucero(620.0, -2300.0, 1.9, 180.0, CASCO_AZUL); crucero(-330.0, -2480.0, 0.4, 210.0, BARCO_BLANCO)
fa, fo, _ = DATOS['sitios']['faro']; torno('T', BLANCO, en(fa, fo, 0.0), [(4.2, 0.0), (3.2, 4.0), (2.4, 18.0), (3.4, 19.0), (1.8, 19.6), (1.8, 23.0), (0.0, 25.5)], lados=8, v_m=3.0, tapas=(False, False))
print('BARCOS', n_b, round(time.time() - H.E.t0, 1), 's')

# --- los barrios del este, al pie del volcán, y los árboles -----------------------------------------
for x, z, l, k, n in DATOS['lejos']:
    al = (n or random.choice((4, 5, 6, 8))) * 3.3 * k; caja('T', random.choice(FACHADAS), x - l / 2, x + l / 2, z - l / 2, z + l / 2, 0.0, al, techo=AZOTEAS[1], baldosa=12.0 * k)
for x, z in [tuple(q) for q in DATOS['arboles']] + [(random.uniform(-215, -190), random.uniform(-440, -425)) for _ in range(5)]: arbol('T', TRONCO, HOJAS, x, z, random.uniform(1.0, 1.4))
for z in np.arange(-188.0, -372.0, -15.0): palmera('T', TRONCO, PALMA, IZQ - 0.9, z, alto=random.uniform(7.5, 9.5))

# --- EL VESUBIO. De lejos, a la izquierda, la cresta rota del monte Somma (el volcán viejo); dentro
# de ella, más alto, el Gran Cono. Va donde cae de verdad, acercado de quince a cinco kilómetros y
# medio y encogido lo mismo, menos un cuarto: las postales de la bahía se hacen con teleobjetivo, y a
# ojo de móvil parecía más chico que en la memoria de nadie.
VX, VZ, KV = DATOS['sitios']['vesubio']; KV *= 1.25; OJO = (150.0, 80.0, 250.0); A0, A1 = math.radians(-35), math.radians(25); E0_, E1_ = math.radians(-3.0), math.radians(7.5)
def en_tierra (X, Z):
    d = np.zeros(X.shape, bool); p = TIERRA
    for (xi, zi), (xj, zj) in zip(p, p[1:] + p[:1]):
        if zi != zj: d ^= ((zi > Z) != (zj > Z)) & (X < (xj - xi) * (Z - zi) / (zj - zi) + xi)
    return d
def alturas (X, Z):
    dx, dz = (X - VX) / KV, (Z - VZ) / KV; r = np.hypot(dx, dz); th = np.arctan2(dz, -dx)                # th = 0 al norte (la izquierda)
    surco = 1 - np.abs(2 * vn_np(th * 9.0 + 40, r / 2600.0) - 1); fino = 1 - np.abs(2 * vn_np(th * 23.0 + 90, r / 1500.0) - 1); g = np.clip((r - 290) / 500, 0, 1)
    cono = np.interp(r, [0, 130, 205, 275, 600, 1050, 1600, 2400, 3600, 5200, 7200, 9500], [1120, 1140, 1245, 1262, 1030, 760, 560, 380, 215, 95, 28, 0]) - g * np.clip(1 - r / 6000, 0, 1) * (70 * surco + 40 * fino)
    cresta = 1100 + 60 * vn_np(th * 7.0 + 11, 0 * r) - 30; w = np.clip(1.25 - np.abs(th + 0.25) / 1.45, 0, 1) ** 0.6; s = r - 1950
    somma = np.where(s > 0, np.interp(s, [0, 200, 700, 1700, 3200, 5200, 7000], [1.0, 0.88, 0.66, 0.38, 0.17, 0.05, 0.0]), np.interp(-s, [0, 120, 420, 900], [1.0, 0.84, 0.66, 0.54])) * cresta * w - np.clip(s / 700, 0, 1) * np.clip(1 - s / 5500, 0, 1) * (90 * surco + 45 * fino) * w
    cono = cono + 75 * (vn_np(th * 2.3 + 21, 0 * r) - 0.5) * np.clip(1 - np.abs(r - 240) / 330, 0, 1)                     # el borde del cráter no está a nivel
    h = np.maximum(cono, somma) * KV + 4.0; R = np.hypot(X - OJO[0], Z - OJO[2]); az = np.arctan2(X - OJO[0], OJO[2] - Z)
    h = np.maximum(h, np.clip((R - 5900) / 350, 0, 1) * np.clip((-0.02 - az) / 0.12, 0, 1) * (110 + 150 * vn_np(az * 9.0 + 5, 0 * R) + 60 * vn_np(az * 31.0, 0 * R)))   # los Apeninos, al fondo
    return np.where(en_tierra(X, Z), h, -16.0)
def tex_vesubio (W=2048, Hh=512):
    az = np.linspace(A0, A1, W // 2); rs = np.geomspace(2300.0, 6700.0, 420); A_, R_ = np.meshgrid(az, rs, indexing='ij'); X, Z = OJO[0] + R_ * np.sin(A_), OJO[2] - R_ * np.cos(A_); h = alturas(X, Z)
    el = np.maximum.accumulate(np.arctan2(h - OJO[1], R_), axis=1); filas = E1_ + (E0_ - E1_) * (np.arange(Hh) + 0.5) / Hh; k = np.empty((Hh, W // 2), np.float32)
    for i in range(W // 2): k[:, i] = np.interp(filas, el[i] + np.arange(len(rs)) * 1e-9, np.arange(len(rs)))
    k = np.repeat(k, 2, axis=1); k[:, 1:-1:2] = (k[:, 1:-1:2] + k[:, 2::2]) / 2; ci = np.minimum(np.arange(W) // 2, W // 2 - 1); k0 = np.minimum(k.astype(int), len(rs) - 2); f_ = k - k0; saca = lambda m: m[ci[None, :], k0] * (1 - f_) + m[ci[None, :], k0 + 1] * f_
    X, Z, h, R_ = (saca(m) for m in (X, Z, h, R_)); hr = np.maximum(h, 0) / KV; lado = R_ * np.linspace(A0, A1, W)[None, :]; dx, dz = (X - VX) / KV, (Z - VZ) / KV; r = np.hypot(dx, dz); th = np.arctan2(dz, -dx); c = lambda *v: np.array(v, np.float32)
    n1, n2, n3 = vn_np(X / 170.0, Z / 170.0), vn_np(lado / 34.0, h / 22.0), vn_np(lado / 9.0, h / 7.0); mez = lambda a, b, t: a * (1 - t[..., None]) + b * t[..., None]; s_ = lambda a, b, v: np.clip((v - a) / (b - a), 0, 1)
    a = mez(np.broadcast_to(c(0.46, 0.46, 0.31), h.shape + (3,)), c(0.25, 0.30, 0.20), s_(140, 420, hr + 260 * (n1 - 0.5) + 120 * (n2 - 0.5))); a = mez(a, c(0.56, 0.50, 0.34), 0.55 * s_(0.62, 0.72, n2) * s_(520, 300, hr))
    veta = 0.5 * vn_np(th * 46.0 + 9, r / 900.0) + 0.3 * vn_np(th * 110.0, r / 500.0) + 0.2 * n3; cen = s_(600, 900, hr + 300 * (n2 - 0.5)) * s_(1900, 1500, r); a = mez(a, c(0.47, 0.395, 0.355), 0.92 * cen); a = mez(a, c(0.33, 0.31, 0.31), 0.7 * cen * s_(0.56, 0.72, veta))
    a = mez(a, c(0.40, 0.385, 0.375), 0.75 * s_(0.60, 0.70, vn_np(th * 7.0 + 3, r / 5200.0)) * s_(260, 420, hr) * s_(950, 700, hr) * s_(4200, 3000, r))         # las coladas viejas, ladera abajo
    a = mez(a, c(0.44, 0.40, 0.34), 0.6 * s_(820, 1040, hr + 260 * (n3 - 0.5)) * s_(1500, 1900, r)); a *= (0.74 + 0.52 * (0.55 * veta + 0.45 * n3))[..., None]
    rng = np.random.default_rng(4); cel = lambda fy, fx: np.repeat(np.repeat(rng.random((Hh // fy + 1, W // fx + 1)).astype(np.float32), fy, 0), fx, 1)[:Hh, :W]; d, t = cel(3, 5), cel(3, 5); dens = 0.86 * s_(230, 25, hr + 170 * (n1 - 0.5)) ** 1.5 * (hr > 0)       # los pueblos del pie, casa por casa
    casa = (d < dens); a = np.where(casa[..., None], np.where((t > 0.5)[..., None], c(0.84, 0.80, 0.73), np.where((t > 0.16)[..., None], c(0.79, 0.70, 0.61), c(0.66, 0.50, 0.42))) * (0.88 + 0.2 * cel(1, 2))[..., None], a); a = np.where((~casa & (dens > 0.25))[..., None], a * 0.82, a)
    lej = s_(5750, 5950, R_) * (r > 1900) * (X < VX); a = mez(a, c(0.46, 0.55, 0.64), 0.8 * lej); a = mez(a, c(0.66, 0.76, 0.87), 0.16 + 0.20 * s_(2500, 6500, R_)); return guardar('vesubio', np.clip(a, 0, 1), 88)
VESUBIO = material('vesubio', tex_vesubio(), rug=1.0)
def uv_ves (p):
    dx, dz, dy = p.x - OJO[0], -p.y - OJO[2], p.z - OJO[1]; return (min(0.999, max(0.001, (math.atan2(dx, -dz) - A0) / (A1 - A0))), min(0.999, max(0.001, (math.atan2(dy, math.hypot(dx, dz)) - E0_) / (E1_ - E0_))))
an_ = np.radians(np.arange(-34.0, 24.01, 0.42)); ra_ = np.array(pasos((2480, 3600, 140), (3600, 4600, 90), (4600, 5900, 52), (5900, 6500, 120)), float); RR, AA = np.meshgrid(ra_, an_, indexing='ij'); RX, RZ = OJO[0] + RR * np.sin(AA), OJO[2] - RR * np.cos(AA); RH = alturas(RX, RZ); n_m = 0
for i in range(RX.shape[0] - 1):
    for j in range(RX.shape[1] - 1):
        e = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
        if max(RH[q] for q in e) < 0: continue
        pts = [P(float(RX[q]), float(RZ[q]), float(RH[q])) for q in e]; cara('T', VESUBIO, pts, uvs=[uv_ves(p) for p in pts], hacia=ARRIBA).smooth = True; n_m += 1
print('VESUBIO', n_m, round(time.time() - H.E.t0, 1), 's')

def boveda (radio, na=64, ne=12):
    """La cúpula del cielo con la imagen en espejo a un lado y a otro del eje: el doble de fina delante, y sin costura.
    El eje del espejo va a 75 grados a la derecha: de frente salían las nubes repetidas a los dos lados."""
    p = lambda i, j: (lambda az, el: P(radio * math.cos(el) * math.sin(az), -60.0 - radio * math.cos(el) * math.cos(az), radio * math.sin(el)))(2 * math.pi * i / na + math.radians(75), math.radians(-5 + 95 * j / ne))
    u = lambda i: 0.0015 + 0.997 * abs(1 - (i / na) * 2); w = lambda j: max(0.0, (-5 + 95 * j / ne) / 90)
    for i in range(na):
        for j in range(ne): cara('CP', CIELO, [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)], uvs=[(u(i), w(j)), (u(i + 1), w(j)), (u(i + 1), w(j + 1)), (u(i), w(j + 1))])
boveda(9000.0)

# ==================================================================================
# 4. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'S': ('suelo-paseo', 'juego', None),
        'E': ('luzE', 'atlas', 'luzE'),
        'GN': ('luzG-cerca', 'planta', 'luzG'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'C': ('luzC', 'atlas', 'luzC'),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-napoles', ['S', 'E', 'GN', 'EV', 'EP']), ('lugar-napoles-ciudad', ['C', 'G', 'T', 'CP'])],
    sol_hacia=SOL, sol_color=(1.0, 0.91, 0.76), sol_fuerza=4.4, cielo_fuerza=0.55, cielo_altura=50, cielo_giro=150,
    escala=0.44, satura=0.85, no_alumbran=('CP',), suaves=('vesubio', 'hojas'), fundir=True)
