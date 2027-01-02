# París: el Campo de Marte al pie de la torre, hecho en Blender (04/10/2026).
#   blender -b -P herramientas/blender/lugar_paris.py              (entero)
#   blender -b -P herramientas/blender/lugar_paris.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_paris.py -- --reusar  (retocar la luz)
#
# Isidro: «me gusta el mapa de París, me gustaría reconstruir algunas zonas».
# Eligió rehacer los lados del campo, el suelo y el fondo con la ciudad, en
# Blender y de día como estaba; la torre, la de Meshy («detállala mejor sin
# rehacerla»), y que los alienz SALGAN DE DEBAJO DE LA TORRE, sin nave: es el
# túnel que cuenta la historia («debajo había un túnel que baja»).
#
# Lo que le gustaba se conserva: se mira por el eje del campo hacia la torre,
# cuyo arco enmarca el final del césped. Cómo es de verdad, apretado al encuadre
# del móvil:
#   · en el centro, el paseo de gravilla clara (donde se juega);
#   · a cada lado los céspedes con sus arquitos de hierro, el paseo lateral con
#     bancos y farolas, y la doble hilera de castaños;
#   · más allá, las avenidas de Suffren y La Bourdonnais con sus fachadas
#     haussmannianas (piedra crema, balcones corridos, mansarda de zinc);
#   · al fondo la torre: el modelo de Meshy se hornea con el sitio (le caen la
#     luz y las sombras en los vértices y conserva su textura), sobre cuatro
#     basamentos de piedra, y entre sus patas el TÚNEL: una zanja con rampa que
#     sube al campo, con la boca negra al fondo. Los alienz nacen dentro, tres
#     metros bajo el suelo, y suben por la rampa (`hueco` de `parisMarte`);
#   · solo en el vuelo: París, REHECHO el 02/01/2027 con su PLANO REAL
#     (datos/paris.mjs → paris.json, paris-plano.webp y paris-lejos.webp) a la escala de
#     la torre: el Sena entre sus muelles, Chaillot, la Escuela Militar, los Inválidos,
#     el Panteón, el Arco, Montmartre y las calles casa por casa.

import os, sys, math, random, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from plano_real import *
AQUI = os.path.dirname(os.path.abspath(__file__)); DATOS = json.load(open(os.path.join(AQUI, 'datos', 'paris.json'), encoding='utf8'))

SOL = (-0.60, 0.66, 0.45)               # de tarde, del suroeste, como allí: alumbra lo que miran las tres paradas del vuelo
iniciar('paris', 1889, eje=(0.0, -60.0), encendidas=0.0, reflejo=(0.05, 0.1, 0.18))

# Los números que comparten guion y juego (`parisMarte` en escenarios.js).
TZ, TH = -116.0, 64.0                   # la torre: centro y altura (con 64, las patas empiezan a 8,8 del eje)
HX = 7.6                                # el túnel, tan ancho como el paseo
HZ_FONDO, HZ_BORDE, HONDO = -124.0, -106.0, 3.0
BASE = (-13.0, -50.0)                   # la base alien, en una glorieta del césped izquierdo
PASEO = 7.6                             # el paseo de gravilla: ±7,6
CESPED_X = 13.0                         # el césped, de 7,6 a 13
ALLEE_X = 16.5                          # el paseo lateral, de 13 a 16,5
ARBOLES = (17.6, 21.4)                  # la doble hilera de castaños
Z_CERCA = 34.0
ZQ = -137.0                             # donde acaba la explanada de la torre y sigue el plano

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
def tex_rio ():
    """El Sena, verde grisáceo y de UN tono: con ondas dibujadas, repetido se ve a rayas."""
    n = 256; a = lienzo(n, n, (0.20, 0.33, 0.29)) * (0.9 + 0.2 * nube(n, n, 5, 5))[..., None]
    a *= (0.97 + 0.06 * H.E.rng.random((n, n)).astype(np.float32))[..., None]
    return guardar('sena', np.clip(a, 0, 1), 88)

def tex_losa ():
    a = lienzo(256, 256, (0.74, 0.71, 0.66)) + ruido(256, 256, 0.07)[..., None]
    for i in range(4):
        for j in range(4):
            a[i * 64:(i + 1) * 64, j * 64:(j + 1) * 64] *= 0.94 + 0.09 * random.random()
    a[::64] *= 0.8; a[:, ::64] *= 0.8
    return guardar('losa', a)

GRAVA = material('grava', de_polyhaven('sandy_gravel_02', 512, 0xcdbf9f), rug=1.0)
GRAVA_OSC = material('grava-osc', imagen_de(GRAVA), tinte=0xb3a688, rug=1.0)
CESPED = material('cesped', de_polyhaven('leafy_grass', 512, 0x6f8648), rug=1.0)
LOSA = material('losa', tex_losa(), rug=0.85)
SILLAR = material('sillar', de_polyhaven('sandstone_blocks_08', 512, 0xd8ccb4), rug=0.9)
SILLAR_OSCURO = material('sillar-oscuro', imagen_de(SILLAR), tinte=0x8d8577, rug=0.9)
HORMIGON = material('hormigon', de_polyhaven('concrete_floor_worn_001', 512, 0x8a857c), rug=0.9)
CALZADA = material('calzada', tex_calzada(), rug=0.95)
ACERA = material('acera', de_polyhaven('pavement_02', 512, 0xa59f95), rug=0.9)
SENA = material('sena', tex_rio(), rug=0.1)
ZINC = material('zinc', color=(0.36, 0.39, 0.43), rug=0.5)
AZOTEA = material('azotea', tex_azotea((0.5, 0.47, 0.44)))
F_HAUSS = [material(f'f-hauss-{i}', tex_crema(f'hauss-{i}', c, balcon=0.9)) for i, c in enumerate(
    [(0.88, 0.84, 0.74), (0.85, 0.81, 0.71), (0.9, 0.86, 0.77), (0.83, 0.79, 0.7)])]
HIERRO = material('hierro-verde', color=(0.12, 0.2, 0.15), rug=0.6)      # el verde de los bancos y arquitos de París
MADERA = material('madera-banco', color=(0.35, 0.27, 0.18), rug=0.8)
NEGRO = material('negro', color=(0.01, 0.012, 0.01))
LUZ_ALIEN = material('brillo-alien', color=(0.45, 1.0, 0.55), emite=4.0)
FAROLA = material('brillo-farola', color=(1.0, 0.86, 0.6), emite=1.5)
ORO = material('oro', color=(0.95, 0.72, 0.28), rug=0.3)
BLANCO, MARQUESINA = material('blanco', color=(0.90, 0.89, 0.85)), material('marquesina', color=(0.50, 0.60, 0.62))
F_ARCO = material('f-arco', de_polyhaven('sandstone_blocks_08', 256, 0xd9cfba), rug=0.9)
def tex_torre_oscura ():
    a = lienzo(128, 128, (0.27, 0.27, 0.28)); yy, xx = np.mgrid[0:128, 0:128]; a[yy % 8 < 3] = (0.38, 0.39, 0.41); a[xx % 16 < 2] *= 0.7; return guardar('torre-oscura', a, 84)
OSCURO_V = material('f-torre-oscura', tex_torre_oscura(), rug=0.5)
PIZARRA = material('pizarra', color=(0.24, 0.27, 0.31), rug=0.6)
VIDRIO = material('vidrio', color=(0.1, 0.13, 0.16), rug=0.2)
OSCURO = material('torre-oscura', color=(0.13, 0.13, 0.15), rug=0.5)
HOJAS = [material(f'hojas-{i}', color=c, rug=1.0) for i, c in enumerate([(0.15, 0.25, 0.08), (0.19, 0.30, 0.10), (0.23, 0.33, 0.12)])]
TRONCO = material('tronco', color=(0.33, 0.27, 0.21))
COCHES = [material(f'coche-{i}', color=c, rug=0.35) for i, c in enumerate([(0.8, 0.81, 0.83), (0.12, 0.12, 0.13), (0.55, 0.1, 0.08), (0.12, 0.2, 0.45)])]
LUNA = material('coche-luna', color=(0.05, 0.07, 0.1), rug=0.2)
BANDERA = [material(f'bandera-{i}', color=c, rug=0.9) for i, c in enumerate([(0.0, 0.14, 0.58), (0.95, 0.95, 0.95), (0.86, 0.1, 0.15)])]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.82, 0.88, 0.94)), (0.07, (0.74, 0.84, 0.95)), (0.25, (0.48, 0.69, 0.93)), (0.6, (0.26, 0.5, 0.86)), (1.0, (0.15, 0.36, 0.75))],
    (SOL[0], SOL[2]), 0.62, (0.25, 0.22, 0.15), ((1.0, 1.0, 1.0), (0.92, 0.94, 0.98)), cuanta_nube=0.25), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. LO QUE RODEA AL CAMPO (se ve toda la partida)
# ==================================================================================
config_suelo(-118, 118, -306, 114, (-28, 28), (-138, 40))

# El suelo de debajo de todo lo cercano (lo que asoma entre los árboles y bajo
# el arco de la torre): primero la base, encima lo demás (trampa 2 de horneado.py).
# (con el hueco del túnel abierto: tapado por esta capa, la zanja no se veía)
for a, b, c, d in ((-27, 27, HZ_BORDE, 66), (-16.5, 16.5, ZQ, HZ_FONDO), (-16.5, -HX, HZ_FONDO, HZ_BORDE), (HX, 16.5, HZ_FONDO, HZ_BORDE)): suelo('GN', ACERA, a, b, c, d, -0.06, 6.0)

# --- el paseo de gravilla, cortado por el túnel ------------------------------------------
# 17/12: la pista, pintada de una pieza (pista.py). Era la foto de la gravilla repetida
# cada 5 m y de lejos se veía como una franja lisa, la peor de todos los mapas (Isidro:
# «trozos sin detalle, como plano»). Ahora: dos gravillas mezcladas a manchas, el
# bordillo de piedra contra el césped, las dos bandas pisadas por donde anda la gente,
# el rastrillado, las piedrecillas y hojas de los castaños, charcos, quemaduras de la
# guerra y el rastro de los alienz desde el túnel.
from pista import pista_viva
import vida as VI
def gravilla_viva (a, X, Z):
    # Las bandas pisadas: más oscuras y lisas, serpenteando un poco.
    for c in (-2.6, 2.4):
        eje = c + 0.7 * (VI.vn_np(Z / 9.0, np.full_like(Z, c)) - 0.5)
        ancho = 1.1 + 0.5 * VI.vn_np(Z / 5.0, np.full_like(Z, c + 3))
        m = np.clip(1.4 - np.abs(X - eje) / ancho, 0, 1) ** 1.5
        a = a * (1 - 0.18 * m)[..., None] + np.array((0.05, 0.045, 0.04), np.float32) * (0.18 * m)[..., None]
    # El rastrillado a lo largo, que se pierde donde se pisa.
    raya = np.sin((X + 0.06 * np.sin(Z * 0.7)) * (2 * np.pi / 0.11))
    a *= (1 + 0.04 * raya * VI.vn_np(X * 0.8, Z / 6.0))[..., None]
    # La gravilla suelta se acumula contra el bordillo: más clara.
    borde = np.clip(1 - (PASEO - np.abs(X)) / 0.9, 0, 1)
    a *= (1 + 0.08 * borde)[..., None]
    return a
PISTA, uv_p = pista_viva(
    'pista', -PASEO, PASEO, HZ_BORDE, Z_CERCA, kpx=26.0, losa=None,
    foto=('sandy_gravel_02', 0xcdbf9f), foto2=('gravel_stones', 0xbfb193),
    cenefas=[(-PASEO, -PASEO + 0.22, (0.62, 0.6, 0.57), (0.22, 1.0)), (PASEO - 0.22, PASEO, (0.62, 0.6, 0.57), (0.22, 1.0))],
    extra=gravilla_viva,
    hojas=([(0.55, 0.42, 0.2), (0.48, 0.33, 0.16), (0.5, 0.49, 0.46), (0.36, 0.35, 0.33), (0.62, 0.6, 0.55)], [(-PASEO + 0.2, PASEO - 0.2)]),
    charcos=[(-4.6, -18.0, 1.3, 0.8), (3.8, -47.0, 0.9, 1.4), (-1.2, -79.0, 1.5, 0.9), (5.4, 8.0, 0.8, 0.6)],
    quemados=[(1.8, -33.0, 1.0), (-5.0, -64.0, 1.2), (4.2, -92.0, 0.9)],
    manchas=35, grietas=0, rastro=14, pisadas=40, semilla=7)
rect('S', PISTA, -PASEO, PASEO, HZ_BORDE, Z_CERCA, 0.0,
     uvs=[uv_p(-PASEO, Z_CERCA), uv_p(PASEO, Z_CERCA), uv_p(PASEO, HZ_BORDE), uv_p(-PASEO, HZ_BORDE)])
rect('S', LOSA, -PASEO, PASEO, ZQ, HZ_FONDO, 0.0, baldosa=4.0)                 # pasado el túnel, la explanada de la torre
suelo('GN', GRAVA, -PASEO, PASEO, Z_CERCA, 66, 0.0, 5.0)                        # a la espalda, hasta la École Militaire

# --- céspedes, paseos laterales, castaños --------------------------------------------------
Z_TORRE = -98.0                                                                  # donde acaba el césped y empieza la explanada
for s in (-1, 1):
    a, b = sorted((s * PASEO, s * CESPED_X))
    suelo('GN', CESPED, a, b, Z_TORRE, 66, 0.0, 6.0)
    a, b = sorted((s * CESPED_X, s * ALLEE_X))
    suelo('GN', GRAVA_OSC, a, b, Z_TORRE, 66, 0.0, 5.0)
    a, b = sorted((s * ALLEE_X, s * 27.0))
    suelo('GN', GRAVA, a, b, Z_TORRE, 66, 0.0, 5.0)                             # bajo los castaños
# La explanada de la torre (pavimento), sin pisar el túnel.
suelo('GN', LOSA, -16.5, -HX, HZ_FONDO, Z_TORRE, 0.0, 4.0)
suelo('GN', LOSA, HX, 16.5, HZ_FONDO, Z_TORRE, 0.0, 4.0)
suelo('GN', LOSA, -16.5, -PASEO, ZQ, HZ_FONDO, 0.0, 4.0)                       # (el centro es del paseo: S)
suelo('GN', LOSA, PASEO, 16.5, ZQ, HZ_FONDO, 0.0, 4.0)

def lejos_de_base (x, z, r=6.5):
    return math.hypot(x - BASE[0], z - BASE[1]) > r

# La glorieta de la base alien: pavimento redondo con un seto bajo alrededor.
disco = [(BASE[0] + 4.9 * math.cos(2 * math.pi * i / 28), BASE[1] + 4.9 * math.sin(2 * math.pi * i / 28)) for i in range(28)]
cara('S', LOSA, [P(x, z, 0.03) for x, z in disco], hacia=ARRIBA, baldosa=4.0)

# Los arquitos de hierro que bordean los céspedes (los de todo París).
def arquitos (x, z0, z1):
    z = z0
    while z > z1:
        if lejos_de_base(x, z, 5.6):
            a, b = P(x, z, 0.0), P(x, z - 1.0, 0.0)
            c = P(x, z - 0.5, 0.38)
            barra('EV', HIERRO, a, c, 0.035)
            barra('EV', HIERRO, c, b, 0.035)
        z -= 1.0
for s in (-1, 1):
    arquitos(s * (PASEO + 0.25), Z_CERCA, Z_TORRE)
    arquitos(s * (CESPED_X - 0.25), Z_CERCA, Z_TORRE)

def castano (grupo, x, z, tam, cerca=True):
    """Un castaño de Indias: la copa en masas, con puntas de rama que le rompen la bola. Más bajos que
    los de antes: desde el aire, los de siete metros eran más altos que las casas de la avenida."""
    H._es_hoja(HOJAS, 0.5); alto = random.uniform(2.6, 3.3) * tam; barra(grupo, TRONCO, P(x, z, -0.2), P(x + random.uniform(-0.2, 0.2), z, alto), 0.42 * tam)
    for k in range(4 if cerca else 2):
        a = random.uniform(0, 6.28); d = (0.0 if k == 0 else random.uniform(0.9, 1.5)) * tam; q = (x + d * math.cos(a), z + d * math.sin(a), alto + random.uniform(0.9, 2.4) * tam, random.uniform(1.7, 2.3) * tam, random.uniform(1.4, 1.9) * tam)
        VI.follaje_suelto(grupo, random.choice(HOJAS), *q, fino=2, n=14, largo=0.5) if cerca else copa(grupo, random.choice(HOJAS), *q, sub=1, baila=0.2)
# Bancos de listones y farolas parisinas en el paseo lateral.
def banco (x, z, mira):
    caja('EV', MADERA, x - 0.25, x + 0.25, z - 1.0, z + 1.0, 0.42, 0.48, baldosa=2)
    caja('EV', MADERA, x + mira * 0.28 - 0.04, x + mira * 0.28 + 0.04, z - 1.0, z + 1.0, 0.5, 0.95, baldosa=2)
    for dz in (-0.85, 0.85):
        caja('EV', HIERRO, x - 0.25, x + 0.3, z + dz - 0.05, z + dz + 0.05, 0.0, 0.48, baldosa=2)
def farola (x, z):
    barra('EV', HIERRO, P(x, z, 0), P(x, z, 4.0), 0.16)
    caja('EV', HIERRO, x - 0.22, x + 0.22, z - 0.22, z + 0.22, 0.0, 0.7, baldosa=2)           # el pie moldurado
    cubo('EP', FAROLA, P(x, z, 4.3), (0.42, 0.42, 0.55))
    cubo('EV', HIERRO, P(x, z, 4.65), (0.55, 0.55, 0.12))
for s in (-1, 1):
    for z in np.arange(26.0, Z_TORRE, -12.0):
        if lejos_de_base(s * (ALLEE_X - 0.6), z):
            banco(s * (ALLEE_X - 0.6), z, s)
    for z in np.arange(20.0, Z_TORRE, -16.0):
        if lejos_de_base(s * (CESPED_X + 0.5), z):
            farola(s * (CESPED_X + 0.5), z)
    for x in ARBOLES + (25.2,):
        for z in np.arange(30.0, Z_TORRE + 2, -5.4):
            if lejos_de_base(s * x, z, 7.0): castano('EV', s * x + random.uniform(-0.2, 0.2), z + random.uniform(-0.3, 0.3), random.uniform(0.62, 0.78), cerca=x < 25)
        for z in np.arange(Z_CERCA + 4, 64, 5.0): castano('T', s * x, z, random.uniform(0.6, 0.7), cerca=False)

# --- la torre: el modelo de Meshy, sus basamentos de piedra y el túnel -------------------
TORRE = importar(os.path.join(H.MODELOS, 'monumento-eiffel.glb'), 'TV', TH, 0.0, TZ)
for sx in (-1, 1):
    for sz in (-1, 1):
        x0, x1 = sorted((sx * 8.3, sx * 14.3))
        z0, z1 = sorted((TZ + sz * 8.3, TZ + sz * 14.3))
        caja('E', SILLAR, x0, x1, z0, z1, 0.0, 1.7, techo=SILLAR, baldosa=3)       # el basamento de cada pata
        caja('E', SILLAR_OSCURO, x0 - 0.2, x1 + 0.2, z0 - 0.2, z1 + 0.2, 0.0, 0.35, baldosa=3)
# La antena y la bandera de la cima.
barra('EV', OSCURO, P(0, TZ, TH - 0.5), P(0, TZ, TH + 5.0), 0.25)
for i, mat in enumerate(BANDERA):
    cara('EV', mat, [P(0.15 + i * 0.7, TZ, TH + 3.6), P(0.85 + i * 0.7, TZ, TH + 3.6), P(0.85 + i * 0.7, TZ, TH + 4.9), P(0.15 + i * 0.7, TZ, TH + 4.9)], hacia=V((0, 1, 0)))
    cara('EV', mat, [P(0.15 + i * 0.7, TZ, TH + 3.6), P(0.85 + i * 0.7, TZ, TH + 3.6), P(0.85 + i * 0.7, TZ, TH + 4.9), P(0.15 + i * 0.7, TZ, TH + 4.9)], hacia=V((0, -1, 0)))

# El túnel: la rampa sube del fondo (y = -3) al borde del campo; muros de hormigón
# roto a los lados y la boca negra al fondo, por donde salen.
# Con luz por vértice (EV) y en tramos, que la luz baje en degradado hacia el
# fondo: en el atlas salía negra entera.
TRAMOS = 9
yr = lambda z: -HONDO * (HZ_BORDE - z) / (HZ_BORDE - HZ_FONDO)
zs = [HZ_FONDO + (HZ_BORDE - HZ_FONDO) * i / TRAMOS for i in range(TRAMOS + 1)]
xs = [-HX + 2 * HX * j / 6 for j in range(7)]
for za, zb in zip(zs, zs[1:]):
    for xa, xb in zip(xs, xs[1:]):
        cara('EV', HORMIGON, [P(xa, za, yr(za)), P(xb, za, yr(za)), P(xb, zb, yr(zb)), P(xa, zb, yr(zb))], hacia=ARRIBA, baldosa=3)
    for s in (-1, 1):
        cara('EV', HORMIGON, [P(s * HX, za, yr(za)), P(s * HX, zb, yr(zb)), P(s * HX, zb, 0.0), P(s * HX, za, 0.0)], hacia=V((-s, 0, 0)), baldosa=3)
for xa, xb in zip(xs, xs[1:]):
    cara('EV', HORMIGON, [P(xa, HZ_FONDO, -HONDO), P(xb, HZ_FONDO, -HONDO), P(xb, HZ_FONDO, 0.0), P(xa, HZ_FONDO, 0.0)], hacia=V((0, -1, 0)), baldosa=3)
boca = [(-6.4, -HONDO), (6.4, -HONDO), (6.4, -1.4), (5.2, -0.55), (2.5, -0.25), (-2.5, -0.25), (-5.2, -0.55), (-6.4, -1.4)]
cara('EP', NEGRO, [P(x, HZ_FONDO + 0.02, y) for x, y in boca], hacia=V((0, -1, 0)))
caja('EP', LUZ_ALIEN, -6.6, 6.6, HZ_FONDO + 0.02, HZ_FONDO + 0.12, -0.22, -0.12)             # el resplandor de dentro
# El borde roto: losas levantadas y cascotes a los lados de la zanja.
for _ in range(46):
    s = random.choice((-1, 1))
    x = s * random.uniform(HX + 0.3, HX + 4.5)
    z = random.uniform(HZ_FONDO - 2, HZ_BORDE + 1)
    t = random.uniform(0.3, 1.1)
    cubo('EV', random.choice((LOSA, HORMIGON, SILLAR_OSCURO)), P(x, z, t * 0.25), (t, t * random.uniform(0.6, 1.4), t * 0.45), giro=random.random() * 3)
for _ in range(14):                                                               # y alguna caída dentro
    x = random.uniform(-HX + 0.6, HX - 0.6)
    z = random.uniform(HZ_FONDO + 1, HZ_BORDE - 3)
    y = -HONDO * (HZ_BORDE - z) / (HZ_BORDE - HZ_FONDO)
    t = random.uniform(0.25, 0.6)
    cubo('EV', HORMIGON, P(x, z, y + t * 0.2), (t, t, t * 0.4), giro=random.random() * 3)

comprobar_paso(('E', 'EP', 'S', 'EV'))

# ==================================================================================
# 3. LO QUE SOLO SE VE EN EL VUELO: París, con su plano de verdad
# ==================================================================================
# 02/01/2027. Eran mil setecientas cajas azuladas en cuadrícula, el Sena recto y dos franjas negras
# (dos calzadas en el mismo plano se tapan la luz). La torre mide 64 m y no 305, para que su arco
# quepa en el encuadre, así que TODA la ciudad va a esa misma escala, `K`, alrededor de su pie:
# desde el aire se ve la proporción de verdad y desde el campo la tapan los castaños.
K = 0.21
X, Z = lambda x: x * K, lambda z: TZ + z * K
def geo (lat, lon):
    """Un sitio de verdad, en metros del juego (los mismos ejes que datos/paris.mjs)."""
    e, n = (lon - 2.29448) * 111320 * math.cos(math.radians(48.85837)) - 1.4, (lat - 48.85837) * 111000 + 12.1; g = math.radians(314.25); return X(e * math.cos(g) - n * math.sin(g)), Z(-(e * math.sin(g) + n * math.cos(g)))
CAMARAS = [(-40, -350, 0, -116), (-120, -170, 0, -100), (-70, 52, 0, -100), (-16, 70, 0, -80), (-100, -60, 0, -108)]
def seve (x, z, m=16.0): return any((lambda u, v: (u[0] * v[0] + u[1] * v[1]) > math.cos(math.radians(m)) * math.hypot(*u) * math.hypot(*v))((x - a, z - b), (c - a, d - b)) for a, b, c, d in CAMARAS)
liso = lambda v, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((v - a) / (b - a), 0, 1))
MONTM, VALER = geo(48.8867, 2.3431), geo(48.8733, 2.2133); CIMAS = [(*MONTM, 19.0, 190.0), (*VALER, 26.0, 330.0), (MONTM[0] + 420, MONTM[1] + 260, 15.0, 260.0), (-700.0, -1900.0, 30.0, 900.0), (900.0, 2200.0, 22.0, 1100.0), (300.0, -2300.0, 34.0, 1200.0)]
def alturas (x, z):
    """El relieve: la loma de Chaillot y Passy al otro lado del río, Montmartre y el monte Valérien."""
    x, z = np.asarray(x, float), np.asarray(z, float); h = 5.6 * liso(-(z - TZ) / K - 0.16 * np.abs(x) / K, 350, 560)
    for cx, cz, a, r in CIMAS: g = np.clip(1 - np.hypot(x - cx, z - cz) / r, 0, 1); h = np.maximum(h, a * g * g * (3 - 2 * g))
    return h
alto_en = lambda x, z: float(alturas(x, z))

def plano_de (nombre, S_):
    im = bpy.data.images.load(os.path.join(AQUI, 'datos', nombre)); im.colorspace_settings.name = 'Non-Color'; w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(h, w, 4)[::-1, :, :3].copy()
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); x, z = S_[0] + xx / w * S_[2], S_[1] + yy / h * S_[3]
    t = foto('sparse_grass', 256, None, 0.9); t = t / t.mean((0, 1)); px = (np.stack([z, x]) / 70.0 * 256).astype(int) % 256; a *= 1 + (t[px[0], px[1]] - 1) * 0.3
    a *= np.array((1.06, 1.0, 0.9)); return np.clip(a * (0.92 + 0.3 * VI.vn_np(x / 46.0, z / 46.0) * 0.5 + 0.2 * VI.vn_np(x / 10.0, z / 10.0) * 0.5)[..., None], 0, 1)
C_, L_ = DATOS['cerca'], DATOS['lejos']; LEJOS_A = plano_de('paris-lejos.webp', L_)
uv_de = lambda S_: (lambda x, z: (min(0.9995, max(0.0005, (x / K - S_[0]) / S_[2])), min(0.9995, max(0.0005, 1 - ((z - TZ) / K - S_[1]) / S_[3]))))
PLANO_C, PLANO_L, uv_c, uv_l = material('plano-cerca', guardar('paris-plano', plano_de('paris-plano.webp', C_), 86), rug=1.0), material('plano-lejos', guardar('paris-lejos', LEJOS_A, 82), rug=1.0), uv_de(C_), uv_de(L_)
def tex_ciudad_lejos ():
    h, w, _ = LEJOS_A.shape; f, c = int((700 - L_[1]) / L_[3] * h), int((-450 - L_[0]) / L_[2] * w); t = LEJOS_A[f:f + 320, c:c + 320]; m = np.minimum(np.arange(320), 319 - np.arange(320)) / 50.0; m = np.clip(np.minimum(m[:, None], m[None, :]), 0, 1)[..., None]
    return guardar('ciudad-lejos', np.clip(t * m + np.roll(t, (160, 160), (0, 1)) * (1 - m), 0, 1), 82)
CIUDAD_L = material('ciudad-lejos', tex_ciudad_lejos(), rug=1.0)

# --- el suelo: las dos orillas, con el Sena metro y medio más abajo entre sus muelles de piedra -------
SUR, NORTE = [(X(x), Z(z)) for x, z in DATOS['orillas'][0]], [(X(x), Z(z)) for x, z in DATOS['orillas'][1]]
if sum(q[1] for q in SUR) / len(SUR) < sum(q[1] for q in NORTE) / len(NORTE): SUR, NORTE = NORTE, SUR
x0_, x1_, z0_, z1_ = X(L_[0]), X(L_[0] + L_[2]), Z(L_[1]), Z(L_[1] + L_[3]); AGUA_Y = -1.5
TIERRAS = [SUR + [(SUR[-1][0], z1_), (x0_, z1_)], NORTE + [(x1_, z1_), (x1_, z0_), (x0_, z0_)]]
GX0, GX1, GZ0, GZ1 = X(C_[0]), X(C_[0] + C_[2]), Z(C_[1]), 112.0
en_gn = lambda x, z: (abs(x) < 27 and z > Z_TORRE) or (abs(x) < 16.5 and z > ZQ)
def mat_cerca (a, b, c, d): x, z = (a + b) / 2, (c + d) / 2; return None if en_gn(x, z) else (PLANO_C, uv_c)
def mat_lejos (a, b, c, d): x, z = (a + b) / 2, (c + d) / 2; return None if (GX0 < x < GX1 and GZ0 < z < GZ1) or not seve(x, z, 30) else (PLANO_L, uv_l)
ys_ = lambda a, b: alto_en(a, b) - 0.02
xs_c = VI.pasos((GX0, -27, 9.1), (-27, -16.5, 10.5), (-16.5, 16.5, 11), (16.5, 27, 10.5), (27, GX1, 9.1)); zs_c = VI.pasos((GZ0, -160, 9), (-160, ZQ, 9.5), (ZQ, Z_TORRE, 10.6), (Z_TORRE, GZ1, 15))
for t_ in TIERRAS:
    terreno_plano('G', t_, xs_c, zs_c, mat_cerca, ys_)
    terreno_plano('T', t_, VI.pasos((x0_, GX0, 26), (GX0, GX1, 26), (GX1, x1_, 28)), VI.pasos((z0_, GZ0, 26), (GZ0, GZ1, 26), (GZ1, z1_, 28)), mat_lejos, ys_)
xs_ = ys2 = VI.pasos((-3000, x0_, 150), (x0_, x1_, 70), (x1_, 3000, 150)); zs_ = VI.pasos((-3000, z0_, 150), (z0_, z1_, 70), (z1_, 3000, 150)); XX, ZZ = np.meshgrid(np.array(xs_), np.array(zs_)); HH = alturas(XX, ZZ) - 0.3
for i in range(len(zs_) - 1):
    for j in range(len(xs_) - 1):
        x, z = (xs_[j] + xs_[j + 1]) / 2, (zs_[i] + zs_[i + 1]) / 2
        if (x0_ < x < x1_ and z0_ < z < z1_) or not seve(x, z, 30): continue
        cara('T', CIUDAD_L, [P(float(XX[q]), float(ZZ[q]), float(HH[q])) for q in ((i + 1, j), (i + 1, j + 1), (i, j + 1), (i, j))], hacia=ARRIBA, baldosa=165.0)
rio_ = SUR + NORTE[::-1]
for tri in tessellate_polygon([[V((a, b, 0)) for a, b in rio_]]):
    x = sum(rio_[i][0] for i in tri) / 3; cara('EP' if abs(x) < 130 else 'CP', SENA, [P(*rio_[i], AGUA_Y) for i in tri], hacia=ARRIBA, baldosa=9.0)
for o, s in ((SUR, -1), (NORTE, 1)):                                                     # los muelles de piedra y su pretil
    o = [q for q in trocea(o, 12.0)]
    for a, b in zip(o, o[1:]):
        l = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; f = V((-(b[1] - a[1]) / l * s, -(b[0] - a[0]) / l * s, 0)); c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if not seve(*c, 30): continue
        g = 'C' if GX0 < c[0] < GX1 and GZ0 < c[1] < GZ1 else 'T'; ya, yb = alto_en(*a), alto_en(*b)
        cara(g, SILLAR, [P(*a, AGUA_Y - 0.3), P(*b, AGUA_Y - 0.3), P(*b, yb + 0.22), P(*a, ya + 0.22)], hacia=f, baldosa=2.5); cara(g, SILLAR, [P(*a, ya - 0.1), P(*b, yb - 0.1), P(*b, yb + 0.22), P(*a, ya + 0.22)], hacia=-f, baldosa=2.5)
zs_ = [min(o, key=lambda q: abs(q[0]))[1] for o in (SUR, NORTE)]; DATOS['puentes'].append({'p': [[0, (zs_[0] - TZ) / K + 6], [0, (zs_[1] - TZ) / K - 6]], 'w': 35, 'n': 'Iéna'})
for q in DATOS['puentes']:                                                               # los puentes, con sus pilas
    p = [(X(a), Z(b)) for a, b in q['p']]; w = max(1.5, q['w'] * K / 2)
    for a, b in zip(p, p[1:]):
        l = math.hypot(b[0] - a[0], b[1] - a[1])
        if l < 0.5: continue
        nx, nz = -(b[1] - a[1]) / l * w, (b[0] - a[0]) / l * w; e = [(a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz), (b[0] - nx, b[1] - nz), (a[0] - nx, a[1] - nz)]
        prisma('C' if abs(p[0][0]) < 110 else 'T', SILLAR, e, -0.55, 0.12, techo=ACERA, baldosa=2.5)
        for s in (1, -1):
            k_ = [(a[0] + nx * s * m, a[1] + nz * s * m) for m in (0.94, 1.0)] + [(b[0] + nx * s * m, b[1] + nz * s * m) for m in (1.0, 0.94)]; prisma('T', SILLAR, k_, 0.1, 0.36, techo=SILLAR, baldosa=2.5)
        for i in range(1, max(2, round(l / 6.5))):
            t = i / max(2, round(l / 6.5)); c = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t); ux, uz = (b[0] - a[0]) / l * 0.45, (b[1] - a[1]) / l * 0.45
            prisma('T', SILLAR, [(c[0] + nx * 1.06 + ux, c[1] + nz * 1.06 + uz), (c[0] + nx * 1.06 - ux, c[1] + nz * 1.06 - uz), (c[0] - nx * 1.06 - ux, c[1] - nz * 1.06 - uz), (c[0] - nx * 1.06 + ux, c[1] - nz * 1.06 + uz)], AGUA_Y - 0.3, -0.5, techo=SILLAR, baldosa=2.5)
def barcaza (x, z, giro, l):
    c, s = math.cos(giro), math.sin(giro); g = lambda a, b: (x + a * c - b * s, z + a * s + b * c)
    prisma('T', BLANCO, [g(-l / 2, -0.55), g(l * 0.38, -0.55), g(l / 2, 0), g(l * 0.38, 0.55), g(-l / 2, 0.55)], AGUA_Y - 0.1, AGUA_Y + 0.35, techo=MADERA); prisma('T', VIDRIO, [g(-l * 0.4, -0.42), g(l * 0.3, -0.42), g(l * 0.3, 0.42), g(-l * 0.4, 0.42)], AGUA_Y + 0.35, AGUA_Y + 0.72, techo=BLANCO)
for t, l in ((-62.0, 7.5), (-24.0, 9.0), (38.0, 8.0), (84.0, 7.0)):                     # los bateaux-mouches
    m = marca(); a = min(SUR, key=lambda q: abs(q[0] - t)); b = min(NORTE, key=lambda q: abs(q[0] - t)); f = random.uniform(0.3, 0.7); barcaza(t, a[1] + (b[1] - a[1]) * f, random.uniform(-0.1, 0.1), l); marcar_movida(m, 'flota')
caras_t = lambda: sum(len(b[0].faces) for (g, _), b in H.lotes.items() if g == 'T')
print('SUELO', caras_t(), round(time.time() - H.E.t0, 1), 's')

# --- las casas: seis pisos de piedra crema, la mansarda de zinc con sus buhardas y las chimeneas ------
def tex_casa (nombre, base, tienda):
    """Un edificio haussmanniano de abajo arriba: la tienda, el entresuelo, cuatro pisos y la cornisa."""
    w, h = 384, 576; rng = random.Random(nombre); a = lienzo(h, w, base) * (0.92 + 0.14 * nube(h, w, 5, 7))[..., None]; yy, xx = np.mgrid[0:h, 0:w]; a[(yy % 16 < 1)] *= 0.93
    for c in range(4):
        x = c * 96
        for f in range(5):
            y = 20 + f * 92; hv = 62; a[y:y + hv, x + 30:x + 66] = np.array((0.20, 0.23, 0.27)) * rng.uniform(0.85, 1.5); a[y:y + hv, x + 47:x + 49] = (0.62, 0.6, 0.55); a[y + 22:y + 24, x + 30:x + 66] = (0.62, 0.6, 0.55)
            a[y - 6:y, x + 24:x + 72] = np.array(base) * 1.1; a[y:y + 4, x + 30:x + 66] *= 0.5; a[y:y + hv, x + 22:x + 29] = np.array(base) * 0.9
            if rng.random() < 0.25: a[y + 3:y + hv, x + 31:x + 47] = (0.72, 0.69, 0.62)
            if f not in (0, 3): a[y + hv - 20:y + hv, x + 27:x + 69] = a[y + hv - 20:y + hv, x + 27:x + 69] * 0.45 + 0.02
        a[486:568, x + 8:x + 88] = np.array(tienda[c % len(tienda)]) * 0.8; a[506:566, x + 16:x + 80] = np.array((0.16, 0.17, 0.18)) * rng.uniform(0.8, 1.9)
        if rng.random() < 0.6: a[496:516, x + 6:x + 90] = np.array(tienda[(c + 1) % len(tienda)]) * 1.1
    for f in (0, 3):                                                                    # los dos balcones corridos
        y = 20 + f * 92 + 42; a[y:y + 20] = a[y:y + 20] * 0.42 + 0.02; a[y + 20:y + 27] = np.array(base) * 1.08; a[y + 27:y + 33] *= 0.68
    a[:9] = np.array(base) * 1.12; a[9:15] *= 0.66; a[474:480] = np.array(base) * 1.06; a[480:484] *= 0.6
    return guardar(nombre, np.clip(a, 0, 1), 84)
TIENDAS = [(0.42, 0.14, 0.12), (0.14, 0.24, 0.20), (0.18, 0.22, 0.34), (0.56, 0.50, 0.38), (0.26, 0.2, 0.16)]
CASAS = [material(f'f-casa-{i}', tex_casa(f'casa-{i}', c, TIENDAS[i:] + TIENDAS[:i])) for i, c in enumerate([(0.86, 0.80, 0.67), (0.82, 0.76, 0.64), (0.89, 0.84, 0.73), (0.78, 0.72, 0.62), (0.84, 0.75, 0.60)])]
def tex_mansarda (nombre, base):
    w, h = 384, 128; a = lienzo(h, w, base) * (0.86 + 0.24 * nube(h, w, 4, 8))[..., None]; yy, xx = np.mgrid[0:h, 0:w]; a[(xx % 16 < 1)] *= 0.86; a[yy % 22 < 1] *= 0.9
    for c in range(4): x = c * 96 + 34; a[30:104, x - 6:x + 36] = (0.80, 0.77, 0.69); a[40:102, x:x + 30] = (0.17, 0.2, 0.24); a[24:32, x - 9:x + 39] = np.array(base) * 1.25
    a[112:] *= 1.1; return guardar(nombre, np.clip(a, 0, 1), 84)
MANSARDAS = [material(f'mansarda-{i}', tex_mansarda(f'mansarda-{i}', c)) for i, c in enumerate([(0.50, 0.51, 0.52), (0.43, 0.45, 0.48), (0.56, 0.56, 0.55)])]
def tex_zinc (nombre, base, cada):
    """Los tejados de París desde arriba: chapas de zinc con sus juntas y filas de chimeneas de barro."""
    n = 256; rng = random.Random(nombre); a = lienzo(n, n, base) * (0.84 + 0.3 * nube(n, n, 6, 6))[..., None]; yy, xx = np.mgrid[0:n, 0:n]; a[xx % 12 < 1] *= 0.84; a[yy % 64 < 1] *= 0.8
    for _ in range(cada):
        x, y, l = rng.randrange(n - 20), rng.randrange(n - 80), rng.randrange(36, 78); a[y + 4:y + l + 6, x + 8:x + 20] *= 0.6; a[y:y + l, x:x + 11] = (0.70, 0.62, 0.52)
        for k in range(3, l - 5, 9): a[y + k:y + k + 5, x + 3:x + 8] = (0.66, 0.34, 0.20)
    for _ in range(4): x, y = rng.randrange(n - 20), rng.randrange(n - 14); a[y:y + 11, x:x + 15] = (0.30, 0.36, 0.42)
    return guardar(nombre, np.clip(a, 0, 1), 84)
ZINCS = [material(f'zinc-{i}', tex_zinc(f'zinc-{i}', c, k)) for i, (c, k) in enumerate([((0.64, 0.65, 0.65), 5), ((0.56, 0.57, 0.58), 6), ((0.72, 0.71, 0.69), 4), ((0.66, 0.60, 0.52), 4)])]
CHIMENEA = material('chimenea', color=(0.64, 0.50, 0.38))
def tex_palacio ():
    """Una ala de palacio: zócalo, ventanales altos entre pilastras, un piso de ventanas bajas y la cornisa."""
    n = 192; b = np.array((0.87, 0.81, 0.69)); a = lienzo(n, n, tuple(b)) * (0.93 + 0.12 * nube(n, n, 5, 5))[..., None]; yy, xx = np.mgrid[0:n, 0:n]; q = xx % 48; a[yy % 12 < 1] *= 0.95
    for y0, y1, m in ((26, 48, 9), (68, 158, 12)): v = (yy > y0) & (yy < y1) & (np.abs(q - 24) < m); a[v] = (0.36, 0.38, 0.38); a[v & ((np.abs(q - 24) < 1) | ((yy - y0) % 22 < 2))] = (0.66, 0.63, 0.56); a[(yy >= y1) & (yy < y1 + 4) & (np.abs(q - 24) < m + 3)] = b * 1.06
    a[(q < 5) & (yy > 56) & (yy < 166)] *= 1.07; a[(q >= 5) & (q < 8) & (yy > 56) & (yy < 166)] *= 0.84; a[:8] = b * 1.1; a[8:14] *= 0.7; a[52:57] = b * 1.06; a[57:61] *= 0.78; a[170:] *= 0.9
    return guardar('palacio', np.clip(a, 0, 1), 84)
PIEDRA_P = material('palacio', tex_palacio())
CAM3 = [P(a, b, 30) for a, b, *_ in CAMARAS]; n_ed = 0
def bloque (p, y, alto, mat, mans, tapa, chim=0, g='T', sube=4.6 * K, mete=2.2 * K, u_m=12.4 * K):
    """Un edificio con mansarda: solo las caras que alguna cámara del vuelo puede ver."""
    global n_ed; n_ed += 1; y1 = y + alto; u0 = random.randrange(4) / 4; ar = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))) / 2; per = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(p, p[1:] + p[:1])); t = min(mete, 0.5 * ar / per); q_ = corrida(p, t)
    if any((q_[(i + 1) % len(p)][0] - q_[i][0]) * (p[(i + 1) % len(p)][0] - p[i][0]) + (q_[(i + 1) % len(p)][1] - q_[i][1]) * (p[(i + 1) % len(p)][1] - p[i][1]) <= 0 for i in range(len(p))): q_, t = p, 0.0
    for i, (a, b, f) in enumerate(lados_de(p)):
        m = (P(*a, y1) + P(*b, y1)) / 2
        if all((k - m).dot(f) <= 0 for k in CAM3): continue
        w = max(1, round(math.hypot(b[0] - a[0], b[1] - a[1]) / (u_m / 4))) / 4; cara(g, mat, [P(*a, y), P(*b, y), P(*b, y1), P(*a, y1)], uvs=[(u0, 0), (u0 + w, 0), (u0 + w, 1), (u0, 1)], hacia=f)
        if sube:
            j = p.index(a); k2 = p.index(b); cara(g, mans, [P(*a, y1), P(*b, y1), P(*q_[k2], y1 + sube), P(*q_[j], y1 + sube)], uvs=[(u0, 0), (u0 + w, 0), (u0 + w, 1), (u0, 1)], hacia=f + V((0, 0, 0.5)))
    t_ = [P(*q, y1 + sube) for q in q_]
    for tri in tessellate_polygon([t_]):
        e = [t_[i] for i in tri]
        if (e[1] - e[0]).cross(e[2] - e[0]).length > 0.01: cara(g, tapa, e, hacia=ARRIBA, baldosa=34.0 * K)
    for _ in range(chim):
        i = random.randrange(len(p)); a, b = q_[i], q_[(i + 1) % len(p)]; f = random.uniform(0.15, 0.85); x, z = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f; d = random.choice((0.28, 0.14)); caja(g, CHIMENEA, x - d, x + d, z - 0.42 + d, z + 0.42 - d, y1 + sube - 0.2, y1 + sube + random.uniform(0.35, 0.6))
cen = [(X(sum(q[0] for q in c['p']) / len(c['p'])), Z(sum(q[1] for q in c['p']) / len(c['p']))) for c in DATOS['casas']]; YC = alturas(np.array([c[0] for c in cen]), np.array([c[1] for c in cen]))
for c, (x, z), y in zip(DATOS['casas'], cen, YC):
    dist = min(math.hypot(x - a, z - b) for a, b, *_ in CAMARAS)
    if c['a'] < (60 if dist < 200 else 170 if dist < 300 else 290 if dist < 500 else 420) or not seve(x, z, 14.5) or abs(x) < 29 and -98 < z < 60: continue
    n = c['n'] or (random.choice((6, 6, 7)) if c['a'] > 130 else random.choice((4, 5))); alto = (min(c['h'], 60.0) or 3.05 * n + 1.0) * K; bajo = n < 4
    bloque([(X(a), Z(b)) for a, b in c['p']], float(y) - 0.1, alto, random.choice(CASAS), random.choice(MANSARDAS), random.choice(ZINCS), chim=0 if bajo or dist > 190 else 2, sube=0.0 if bajo or n > 9 or dist > 300 else 4.6 * K)   # de lejos la mansarda no se distingue, y son veinte mil caras
print('CASAS', n_ed, caras_t(), round(time.time() - H.E.t0, 1), 's')
for _ in range(1100):                                                                    # y lo que sigue hasta el horizonte
    a, b, c, d = random.choice(CAMARAS[:3]); g = math.atan2(d - b, c - a) + random.uniform(-0.28, 0.28); r = random.uniform(430.0, 1250.0); x, z = a + r * math.cos(g), b + r * math.sin(g)
    if x0_ < x < x1_ and z0_ < z < z1_ and abs(alto_en(x, z)) < 6 and min(math.hypot(x - q[0], z - q[1]) for q in cen[::9]) < 26: continue
    if min(math.hypot(x - q[0], z - q[1]) for q in rio_[::3]) < 34: continue
    w, l, t = random.uniform(3.5, 8), random.uniform(3.5, 8), random.uniform(0, 3.14); y = alto_en(x, z); q = [(x + u * math.cos(t) - v * math.sin(t), z + u * math.sin(t) + v * math.cos(t)) for u, v in ((-w, -l), (w, -l), (w, l), (-w, l))]; bloque(q, y - 0.3, random.uniform(3.6, 5.2), random.choice(CASAS), random.choice(MANSARDAS), random.choice(ZINCS), sube=0.0)

# --- los monumentos que se reconocen -----------------------------------------------------------------
def solar_de (n, i=0): return [(X(a), Z(b)) for a, b in DATOS['sitios'][n][i]]
def medio (p): return sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
def palacio (p, y, alto, techo=None, sube=1.1, g='C', mat=None): bloque(p, y, alto, mat or PIEDRA_P, PIZARRA, techo or PIZARRA, g=g, sube=sube, mete=1.0, u_m=2.6)
def cupula_en (x, z, y, r, tambor, alto, mat, aguja=0.0, lados=18):
    torno('T', PIEDRA_P, en(x, z, y), [(r, 0.0), (r, tambor)], lados=lados, u_rep=6, v_m=tambor, tapas=(False, False)); torno('T', mat, en(x, z, y + tambor), [(r * 1.04, 0.0)] + [(r * math.cos(t), alto * math.sin(t)) for t in (0.3, 0.6, 0.9, 1.2, 1.42)] + [(0.0, alto)], lados=lados, tapas=(False, False))
    if aguja: barra('T', mat, P(x, z, y + tambor + alto - 0.1), P(x, z, y + tambor + alto + aguja), 0.22)
for i in range(len(DATOS['sitios']['chaillot'])): p = solar_de('chaillot', i); palacio(p, 1.0, alto_en(*medio(p)) + 19 * K - 1.0, techo=ZINCS[2], sube=0.0)
for s in (-1, 1): x, z = X(s * 34), Z(-566); caja('C', PIEDRA_P, x - 2.4, x + 2.4, z - 2.4, z + 2.4, 1.0, alto_en(0, z) + 24 * K, techo=ZINCS[2], baldosa=2.6)   # los dos pabellones
p = solar_de('militar'); palacio(p, 0.0, 15 * K); cupula_en(X(4), Z(912), 15 * K, 3.0, 2.0, 3.0, PIZARRA, 1.0)
p = solar_de('invalidos'); palacio(p, 0.0, 17 * K, sube=1.3); x, z = medio(solar_de('dome')); palacio(solar_de('dome'), 0.0, 27 * K, sube=0.0); cupula_en(x, z, 27 * K, 2.9, 5.4, 4.6, ORO, 5.2); palacio(solar_de('sanluis'), 0.0, 24 * K, sube=1.2)
p = solar_de('montparnasse'); bloque(p, 0.0, 210 * K, OSCURO_V, OSCURO, OSCURO, sube=0.0, u_m=9.0)
p = solar_de('arco'); x, z = medio(p); y = alto_en(x, z); g_ = math.atan2(p[1][1] - p[0][1], p[1][0] - p[0][0]); r_ = lambda a, b: (x + a * math.cos(g_) - b * math.sin(g_), z + a * math.sin(g_) + b * math.cos(g_))
for s in (-1, 1): prisma('T', F_ARCO, [r_(s * 1.6, -2.3), r_(s * 4.7, -2.3), r_(s * 4.7, 2.3), r_(s * 1.6, 2.3)], y, y + 6.2, techo=F_ARCO, baldosa=3)
prisma('T', F_ARCO, [r_(-4.8, -2.4), r_(4.8, -2.4), r_(4.8, 2.4), r_(-4.8, 2.4)], y + 6.2, y + 10.4, techo=F_ARCO, baldosa=3)
p = solar_de('grandpalais'); palacio(p, 0.0, 20 * K, techo=ZINCS[0], sube=0.0); x, z = medio(p); cupula_en(x, z, 20 * K, 6.0, 0.6, 4.4, MARQUESINA, 1.0)
p = solar_de('trinidad'); x, z = medio(p); palacio(p, 0.0, 15 * K, techo=ZINCS[2], sube=0.0)
for a, b, r in ((0, 0, 1.0), (-1.9, -1.9, 0.62), (1.9, -1.9, 0.62), (-1.9, 1.9, 0.62), (1.9, 1.9, 0.62)): torno('T', ORO, en(x + a, z + b, 15 * K), [(r * 0.7, 0.0), (r * 0.7, 1.4), (r * 1.15, 2.1), (r * 0.9, 3.0), (0.0, 4.4)], lados=10, tapas=(False, False))
palacio(solar_de('tokyo'), 0.0, 14 * K, techo=ZINCS[2], sube=0.0)
x, z = geo(48.8462, 2.3464); caja('T', PIEDRA_P, x - 8, x + 8, z - 11, z + 11, 0.0, 7.0, techo=ZINCS[0], baldosa=3); cupula_en(x, z, 7.0, 3.6, 5.0, 4.6, ZINCS[0], 1.4)      # el Panteón
x, z = MONTM; y = alto_en(x, z)                                                          # el Sacré-Cœur, en lo alto de Montmartre
caja('T', BLANCO, x - 4, x + 4, z - 8, z + 8, y - 1, y + 5.5, techo=BLANCO)
for a, b, r, t, h in ((0, 0, 2.1, 5.5, 5.0), (-3, -4, 1.0, 2.5, 2.6), (3, -4, 1.0, 2.5, 2.6), (-3, 4, 1.0, 2.5, 2.6), (3, 4, 1.0, 2.5, 2.6)): torno('T', BLANCO, en(x + a, z + b, y + 5.5), [(r, 0.0), (r, t), (r * 0.9, t + h * 0.4), (r * 0.5, t + h * 0.8), (0.0, t + h)], lados=10, tapas=(False, False))
x, z = geo(48.8920, 2.2380)                                                              # las torres de la Défense, al fondo del eje
for _ in range(34): a, b, w, h = x + random.gauss(0, 85), z + random.gauss(0, 60), random.uniform(3.5, 6.5), random.uniform(16, 44); caja('T', random.choice((OSCURO_V, ZINCS[0], ZINCS[2], MARQUESINA)), a - w, a + w, b - w * 0.7, b + w * 0.7, 0.0, h, techo=AZOTEA, baldosa=9.0)
print('MONUMENTOS', caras_t(), round(time.time() - H.E.t0, 1), 's')

# --- los árboles, en su sitio de verdad: hileras de las avenidas, el Campo de Marte y el Trocadero ----
def arbolito (x, z, y, r, h):
    """Un plátano visto de lejos: una cúpula de diez caras con la falda metida."""
    g0, m = random.random() * 6, random.choice(HOJAS); f = [(x + r * random.uniform(0.85, 1.15) * math.cos(g0 + i * 1.2566), z + r * random.uniform(0.85, 1.15) * math.sin(g0 + i * 1.2566)) for i in range(5)]; c = P(x + random.uniform(-0.1, 0.1), z, y + h)
    lejos = min(math.hypot(x - q[0], z - q[1]) for q in CAMARAS) > 330
    for a, b in zip(f, f[1:] + f[:1]):
        d = V(((a[0] + b[0]) / 2 - x, -((a[1] + b[1]) / 2 - z), 0)).normalized()
        if lejos: cara('T', m, [P(*a, y + h * 0.25), P(*b, y + h * 0.25), c], hacia=d + V((0, 0, 0.5))); continue
        cara('T', m, [P(*a, y + h * 0.55), P(*b, y + h * 0.55), c], hacia=d + V((0, 0, 0.8)))
        cara('T', m, [P(x + (a[0] - x) * 0.72, z + (a[1] - z) * 0.72, y + h * 0.16), P(x + (b[0] - x) * 0.72, z + (b[1] - z) * 0.72, y + h * 0.16), P(*b, y + h * 0.55), P(*a, y + h * 0.55)], hacia=d)
sitios = [(X(a), Z(b)) for a, b in DATOS['arboles']]; sitios = [q for q in sitios if not en_gn(*q) and seve(*q, 14.0) and not (abs(q[0]) < 15 and -150 < q[1] < -98)]; random.shuffle(sitios); sitios.sort(key=lambda q: min(math.hypot(q[0] - a, q[1] - b) for a, b, *_ in CAMARAS) > 260); sitios = sitios[:2500]
YB = alturas(np.array([q[0] for q in sitios]), np.array([q[1] for q in sitios]))
for (x, z), y in zip(sitios, YB):
    if min(math.hypot(x - a, z - b) for a, b, *_ in CAMARAS) < 92:                       # los que se ven de cerca, con su copa en dos masas
        r_, al = random.uniform(0.85, 1.15), random.uniform(1.5, 2.0); m_ = random.choice(HOJAS); copa('T', m_, x, z, float(y) + al, r_, r_ * 0.9, sub=1, baila=0.16); copa('T', m_, x + random.uniform(-0.5, 0.5), z + random.uniform(-0.5, 0.5), float(y) + al + r_ * 0.5, r_ * 0.7, r_ * 0.65, sub=1, baila=0.16); barra('T', TRONCO, P(x, z, float(y)), P(x, z, float(y) + al), 0.16)
    else: arbolito(x, z, float(y), random.uniform(0.75, 1.15), random.uniform(2.3, 3.4))
print('ARBOLES', len(sitios), caras_t(), round(time.time() - H.E.t0, 1), 's')

def boveda (radio, na=64, ne=12):
    """La cúpula del cielo con la imagen en espejo a un lado y a otro del eje: el doble de fina delante, y sin costura."""
    p = lambda i, j: (lambda az, el: P(radio * math.cos(el) * math.sin(az), -60.0 - radio * math.cos(el) * math.cos(az), radio * math.sin(el)))(2 * math.pi * i / na, math.radians(-5 + 95 * j / ne))
    u = lambda i: 0.0015 + 0.997 * abs(1 - (i / na) * 2); w = lambda j: max(0.0, (-5 + 95 * j / ne) / 90)
    for i in range(na):
        for j in range(ne): cara('CP', CIELO, [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)], uvs=[(u(i), w(j)), (u(i + 1), w(j)), (u(i + 1), w(j + 1)), (u(i), w(j + 1))])
boveda(3300.0)

# ==================================================================================
# 4. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'S': ('suelo-campo', 'juego', None),
        'E': ('luzE', 'atlas', 'luzE'),
        'GN': ('luzG-cerca', 'planta', 'luzG'),
        'EV': ('vert-cerca', 'vert', None),
        'TV': ('vert-torre', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'C': ('luzC', 'atlas', 'luzC'),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-paris', ['S', 'E', 'GN', 'EV', 'TV', 'EP']), ('lugar-paris-ciudad', ['C', 'G', 'T', 'CP'])],
    sol_hacia=SOL, sol_color=(1.0, 0.96, 0.88), sol_fuerza=4.2, cielo_fuerza=0.5, cielo_altura=45, cielo_giro=40,
    escala=0.45, satura=0.8, no_alumbran=('CP',), huecos=[(('G', 'C', 'T'), -HX, HX, HZ_FONDO, HZ_BORDE)], suaves=('ciudad-lejos', 'plano-lejos', 'oro', 'blanco'))
