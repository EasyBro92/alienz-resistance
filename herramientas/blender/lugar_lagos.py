# Lagos: sobre el puente atirantado de Lekki-Ikoyi, al atardecer (09/10/2026).
#   blender -b -P herramientas/blender/lugar_lagos.py              (entero)
#   blender -b -P herramientas/blender/lugar_lagos.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_lagos.py -- --reusar  (retocar la luz)
#
# Isidro dejó Nigeria en un solo mapa («la ciudad más famosa y más poblada») y
# pidió rehacerlo como los demás. El sitio lo dejó a mi elección («el que sea más
# bonito y reconocible»): el puente de Lekki-Ikoyi, que es la postal de Lagos. Los
# alienz EN NAVE como siempre, ATARDECER CON BRUMA, llegada larga.
#
# Cómo está puesto. Se juega ENCIMA del tablero, mirando al pilono:
#   · El pilono (una A de hormigón de la que sale un mástil, 62 m) va al fondo, a
#     z = -96, con las patas FUERA del tablero. Jugando solo caben trece metros de
#     alto: se ven sus patas y los tirantes subiendo en abanico; entero, con los
#     dos abanicos, lo enseña la llegada.
#   · A los lados, las aceras con su pretil y sus farolas, y los danfos amarillos
#     (los microbuses de Lagos) que se quedaron parados. Siete metros más abajo, la
#     laguna abierta con las canoas de los pescadores. (Hasta el 11/12 había
#     debajo un barrio de casas sobre pilotes, las de Makoko; pero Makoko está
#     junto al Third Mainland, a ocho kilómetros, y bajo este puente solo hay
#     agua: se quitó para que el sitio sea el de verdad.)
#   · La base alien, en un mirador redondo que sale del tablero a la derecha.
#   · EL SOL VA A LA ESPALDA, como en Gizeh: el pilono y las torres del fondo
#     quedan dorados y las sombras se van hacia delante.
#   · Solo en el vuelo: el puente entero de orilla a orilla, las torres de Ikoyi
#     y, a la espalda, Lekki.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import *

SOL = (-0.45, 0.34, 0.82)                # atardecer: bajo, a la espalda y algo a la izquierda
iniciar('lagos', 2710, eje=(0.0, -100.0), encendidas=0.0, reflejo=(0.34, 0.2, 0.1))

AGUA = -7.0
ACERA = 9.2                              # de aquí al pretil, la acera
PRETIL = 11.6
CANTO = 12.6                             # el canto del tablero, donde anclan los tirantes
ZP = -96.0                               # el pilono
Z_IKOYI, Z_LEKKI = -430.0, 310.0         # las dos orillas
BASE = (12.6, -44.0)
R_MIRADOR = 5.9

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -ACERA, ACERA, -61.6, 12.4
PW, PH_ = 1024, 3072
def asfalto (Hh, W, mx, mz, kx):
    """El asfalto del tablero: rodadas, pintura comida a trozos y juntas de dilatación. Lo usan la
    pista y el resto del puente, para que no se note dónde acaba una y empieza el otro."""
    nb = lambda dz, dx: nube(Hh, W, max(3, int((mz[-1, 0] - mz[0, 0]) / dz)), max(3, int(18.4 / dx)))
    a = desgaste(tejar(foto('asphalt_02', 512, 0x9c978f, 0.6), Hh, W), 0.28)
    a *= (0.86 + 0.26 * nb(5.0, 3.2))[..., None]
    roda = np.exp(-((np.abs((np.abs(mx) + 0.1) % 4.3 - 2.15) - 0.85) / 0.36) ** 2)
    a *= (1 - 0.14 * roda)[..., None]
    gasta = np.clip((nb(0.8, 0.7) - 0.2) * 1.8, 0.06, 0.92)
    def pinta (m, color):
        nonlocal a
        m = np.clip(m, 0, 1)[..., None]
        a = a * (1 - m) + np.array(color, np.float32) * m
    ondula = 0.03 * np.sin(mz / 3.1)
    for x in (-8.5, 8.5):
        pinta(np.clip((0.08 - np.abs(mx - x + ondula)) * kx, 0, 1) * gasta, (0.84, 0.83, 0.78))
    for x in (-0.2, 0.2):
        pinta(np.clip((0.065 - np.abs(mx - x + ondula)) * kx, 0, 1) * gasta, (0.86, 0.62, 0.12))
    for x in (-4.3, 4.3):
        pinta(np.clip((0.07 - np.abs(mx - x + ondula)) * kx, 0, 1) * ((mz + 960) % 8.0 < 3.0) * gasta, (0.84, 0.83, 0.78))
    d = np.abs((mz + 960 + 12) % 24.0 - 12)
    pinta(np.clip((0.2 - d) * 40, 0, 1) * 0.85, (0.17, 0.17, 0.18))                       # las juntas de dilatación
    pinta(np.clip((0.06 - np.abs(d - 0.06)) * 40, 0, 1) * ((mx + 40) % 0.28 < 0.15) * 0.8, (0.46, 0.44, 0.42))
    arena = np.clip((np.abs(mx) - 7.2 - 1.6 * nb(1.6, 1.2)) * 0.9, 0, 0.75)                # la arena que junta el bordillo
    pinta(arena, (0.6, 0.48, 0.33))
    return a
def tex_pista ():
    q = Huellas(np.zeros((PH_, PW, 3), np.float32), PX0, PX1, PZ0, PZ1)
    mx, mz = q.malla()
    q.a = a = asfalto(PH_, PW, mx, mz, q.kx)
    for x, z, w, h in ((-5.6, -9.0, 2.6, 4.4), (3.2, -22.0, 2.2, 3.0), (-1.8, -35.0, 2.6, 4.0), (6.0, -47.0, 2.2, 5.0)):      # parches
        t, u, v = q.trozo(x, z, 4.5)
        m = (np.clip((w / 2 - np.abs(u + 0.12 * np.sin(v * 3))) * 14, 0, 1) * np.clip((h / 2 - np.abs(v + 0.1 * np.sin(u * 4))) * 14, 0, 1))[..., None]
        a[t] *= 1 - 0.2 * m
    for _ in range(26):
        q.grieta(random.uniform(-8, 8), random.uniform(PZ0, PZ1), random.choice((1.57, 0.2, 3.0)) + random.uniform(-0.7, 0.7), random.uniform(1.5, 6.5), 0.4, 0.03)
    q.rodadas(lambda z: -2.2 + 1.5 * np.sin(z / 10.0), k=0.6, taco=False); q.rodadas(lambda z: 4.6 - 1.4 * np.sin(z / 13.0 + 1), k=0.6, taco=False)
    for _ in range(26):
        q.mancha(random.uniform(-8, 8), random.uniform(PZ0 + 1, PZ1 - 1), random.uniform(0.25, 0.8), random.uniform(0.66, 0.88), random.uniform(0.6, 1.2))
    for x, z, r_ in ((-4.4, -14.0, 1.5), (5.2, -33.0, 1.6), (-1.6, -52.0, 1.4)):
        q.quemado(x, z, r_)
    q.rastro(10, -6, 6)
    q.motas(900, ((0.8, 0.8, 0.8), (0.3, 0.5, 0.7), (0.75, 0.3, 0.2)), 6.6, 9.1); q.motas(900, ((0.8, 0.8, 0.8), (0.3, 0.5, 0.7), (0.8, 0.6, 0.2)), -9.1, -6.6)   # bolsitas de agua y papeles
    q.motas(900, ((0.6, 0.5, 0.36), (0.3, 0.29, 0.27)))
    return guardar('pista', np.clip(q.a, 0, 1), 88)
def tex_tramo ():
    W, Hh = 512, 1024
    mx, mz = np.meshgrid(PX0 + (np.arange(W) + 0.5) / W * 18.4, (np.arange(Hh) + 0.5) / Hh * 48.0)
    return guardar('tramo', np.clip(asfalto(Hh, W, mx.astype(np.float32), mz.astype(np.float32), W / 18.4), 0, 1), 86)

# La laguna, en planta: honda y verdosa en medio, parda donde hay bajos, con el cielo del ocaso
# a manchas largas. Los islotes de mangle van donde dice ISLOTES.
LX, LZ0, LZ1 = 700.0, -520.0, 420.0
ISLOTES = ((-62.0, -58.0, 22.0, 40.0), (58.0, -112.0, 17.0, 30.0), (-120.0, -190.0, 34.0, 26.0), (96.0, 10.0, 26.0, 20.0), (170.0, -240.0, 46.0, 22.0), (-210.0, 40.0, 50.0, 30.0))
def tex_laguna ():
    Hh, W = 1024, 1024
    mx, mz = np.meshgrid(-LX + (np.arange(W) + 0.5) / W * 2 * LX, LZ0 + (np.arange(Hh) + 0.5) / Hh * (LZ1 - LZ0))
    bajo = np.zeros((Hh, W), np.float32)
    for x, z, rx, rz in ISLOTES:
        d = np.hypot((mx - x) / (rx * 2.3), (mz - z) / (rz * 2.3)) + 0.5 * (nube(Hh, W, 30, 40) - 0.5)
        bajo = np.maximum(bajo, np.clip(1.25 - d, 0, 1))
    orilla = np.maximum(np.clip(1 - (mz + 430) / 70, 0, 1), np.clip(1 - (310 - mz) / 70, 0, 1))
    bajo = np.clip(np.maximum(bajo, orilla) + 0.5 * np.clip(nube(Hh, W, 9, 12) - 0.62, 0, 1), 0, 1)[..., None]
    a = np.array((0.2, 0.31, 0.34), np.float32) * (1 - bajo) + np.array((0.47, 0.43, 0.3), np.float32) * bajo
    rosa = np.clip((nube(Hh, W, 70, 14) * 0.4 + nube(Hh, W, 230, 46) * 0.6 - 0.46) * 2.2, 0, 0.3)[..., None]
    a = a * (1 - rosa) + np.array((0.72, 0.5, 0.42), np.float32) * rosa
    return guardar('laguna', np.clip(a, 0, 1), 88)

PISTA = material('pista', tex_pista(), rug=0.95)
ASFALTO = material('asfalto', de_polyhaven('asphalt_02', 512, 0x97938c, 0.6), rug=0.95)
LOSA = material('losa', de_polyhaven('concrete_floor_worn_001', 512, 0xb9b3a6, 0.5), rug=0.9)
HORMIGON = material('hormigon', de_polyhaven('cracked_concrete_wall', 512, 0xc4bdb0, 0.5), rug=0.95)
SOLAR = material('solar', de_polyhaven('dirt_floor', 512, 0xa98f6c, 0.4), rug=1.0)
TABLA = material('tabla', de_polyhaven('plywood', 256, 0x9a7a52, 0.6), rug=1.0)
CHAPA_OX = material('chapa-ox', de_polyhaven('rusty_metal_02', 256, 0x9a6a48, 0.6), rug=0.9)
TRAMO = material('tramo', tex_tramo(), rug=0.95)
TRAMO_L = material('tramo-lejos', imagen_de(TRAMO), rug=0.95)
LAGUNA = material('agua-laguna', tex_laguna(), rug=0.1)
LAGUNA_LISA = material('agua-lejos', color=(0.1, 0.13, 0.14), rug=0.1)
ARENA_L = material('arena-laguna', de_polyhaven('brown_mud_dry', 512, 0xa98d66, 0.5), rug=1.0)
VERDIN = material('verdin', de_polyhaven('sparse_grass', 512, 0x7c8a48, 0.6), rug=1.0)
AZOTEA = material('azotea', tex_azotea((0.6, 0.56, 0.5)))
# OJO: los colores lisos van en LINEAL.
BLANCO_P = material('blanco-pilono', color=(0.74, 0.7, 0.62), rug=0.8)
CABLE = material('cable', color=(0.8, 0.78, 0.72), rug=0.5)
ACERO = material('acero', color=(0.34, 0.35, 0.36), rug=0.4)
FAROL = material('farol', color=(0.9, 0.84, 0.66), rug=0.3)
AMARILLO = material('amarillo', color=(0.9, 0.5, 0.02), rug=0.5)
NEGRO = material('negro', color=(0.012, 0.012, 0.014))
GOMA = material('goma', color=(0.012, 0.012, 0.014), rug=0.9)
VIDRIO = material('vidrio', color=(0.03, 0.04, 0.05), rug=0.2)
CARBON = material('carbon', color=(0.012, 0.011, 0.01), rug=0.95)
OXIDO = material('oxido', color=(0.1, 0.04, 0.02), rug=0.95)
BRASA = material('brillo-brasa', color=(1.0, 0.42, 0.08), emite=3.0)
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
MADERA = material('madera', color=(0.12, 0.08, 0.05), rug=0.95)
PINTADAS = [material(f'pintada-{i}', color=c, rug=0.9) for i, c in enumerate([(0.04, 0.2, 0.3), (0.3, 0.06, 0.04), (0.05, 0.22, 0.1), (0.5, 0.36, 0.08), (0.5, 0.5, 0.46)])]
CANOAS = [material(f'canoa-{i}', color=c, rug=0.8) for i, c in enumerate([(0.1, 0.06, 0.035), (0.04, 0.14, 0.26), (0.3, 0.05, 0.03), (0.4, 0.3, 0.06)])]
PALMA = [material(f'palma-{i}', color=c, rug=1.0) for i, c in enumerate([(0.05, 0.14, 0.04), (0.08, 0.17, 0.05)])]
HOJAS = [material(f'hojas-{i}', color=c, rug=1.0) for i, c in enumerate([(0.05, 0.12, 0.04), (0.07, 0.15, 0.05)])]
TRONCO = material('tronco', color=(0.12, 0.09, 0.06))
MONTE_L = material('monte-lejos', color=(0.3, 0.26, 0.24), rug=1.0)
TORRES = [material('t-vidrio-azul', tex_vidrio('lagos-azul', (0.48, 0.52, 0.58))), material('t-vidrio-verde', tex_vidrio('lagos-verde', (0.5, 0.55, 0.54))),
          material('t-vidrio-bronce', tex_vidrio('lagos-bronce', (0.62, 0.52, 0.42))),
          material('t-oficina-0', tex_oficina('lagos-of-0', (0.82, 0.78, 0.7), (0.16, 0.24, 0.3))), material('t-oficina-1', tex_oficina('lagos-of-1', (0.6, 0.56, 0.5), (0.14, 0.2, 0.24)))]
PISOS = [material(f'f-lagos-{i}', tex_crema(f'lagos-{i}', c, balcon=0.7)) for i, c in enumerate(
    [(0.9, 0.86, 0.76), (0.86, 0.78, 0.62), (0.8, 0.82, 0.8), (0.88, 0.7, 0.56), (0.74, 0.8, 0.7)])]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.98, 0.7, 0.46)), (0.06, (0.96, 0.66, 0.48)), (0.18, (0.82, 0.6, 0.58)), (0.42, (0.5, 0.5, 0.72)), (1.0, (0.2, 0.26, 0.54))],
    (SOL[0], SOL[2]), 0.1, (0.9, 0.42, 0.08), ((1.0, 0.68, 0.42), (0.74, 0.6, 0.68)), cuanta_nube=0.2), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. EL TABLERO: CALZADA, ACERAS, PRETILES, FAROLAS Y EL MIRADOR DE LA BASE
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-90, 90), (-300, 96))
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
for z0, z1 in ((Z_IKOYI, PZ0), (PZ1, Z_LEKKI)):
    f0, f1 = -z1 / 48.0, -z0 / 48.0
    rect('GN', TRAMO, PX0, PX1, z0, z1, 0.0, uvs=[(0, f0), (1, f0), (1, f1), (0, f1)])
for s in (-1, 1):
    x0, x1 = min(s * ACERA, s * CANTO), max(s * ACERA, s * CANTO)
    viga('P', LOSA, x0, x1, PZ0 - 14.0, PZ1 + 8.0, 0.0, 0.16, u_m=2.4, techo=LOSA)                 # la acera, con su bordillo
    suelo('GN', LOSA, x0, x1, Z_IKOYI, PZ0 - 14.0, 0.16, 2.4)
    suelo('GN', LOSA, x0, x1, PZ1 + 8.0, Z_LEKKI, 0.16, 2.4)

en_mirador = lambda z: abs(z - BASE[1]) < R_MIRADOR + 0.4
def pretil (grupo, s, z0, z1):
    """El pretil: murete de hormigón y dos tubos de acero encima."""
    x0, x1 = min(s * PRETIL, s * (PRETIL + 0.3)), max(s * PRETIL, s * (PRETIL + 0.3))
    viga(grupo, HORMIGON, x0, x1, z0, z1, 0.16, 0.86, u_m=2.4)
    for y in (1.05, 1.3):
        barra('EV' if grupo == 'P' else 'T', ACERO, P(s * (PRETIL + 0.15), z0, y), P(s * (PRETIL + 0.15), z1, y), 0.07)
    z = z0 + 1.0
    while z < z1:
        barra('EV' if grupo == 'P' else 'T', ACERO, P(s * (PRETIL + 0.15), z, 0.86), P(s * (PRETIL + 0.15), z, 1.3), 0.06)
        z += 2.4
for s in (-1, 1):
    for z0, z1 in ((PZ0 - 14.0, PZ1 + 8.0),):
        if s > 0:                                                                   # a la derecha se abre al mirador
            pretil('P', s, z0, BASE[1] - R_MIRADOR + 0.9)
            pretil('P', s, BASE[1] + R_MIRADOR - 0.9, z1)
        else:
            pretil('P', s, z0, z1)
    for z0, z1 in ((Z_IKOYI, PZ0 - 14.0), (PZ1 + 8.0, Z_LEKKI)):                    # lejos, de una pieza cada tramo
        zz = z0
        while zz < z1:
            caja('T', HORMIGON, min(s * PRETIL, s * (PRETIL + 0.3)), max(s * PRETIL, s * (PRETIL + 0.3)), zz, min(z1, zz + 40.0), 0.16, 1.1, baldosa=3.0)
            zz += 40.0

def farola (grupo, s, z):
    """La farola del puente: báculo curvo hacia la calzada."""
    x = s * (PRETIL - 0.35)
    barra(grupo, ACERO, P(x, z, 0.16), P(x, z, 8.6), 0.16)
    barra(grupo, ACERO, P(x, z, 8.5), P(x - s * 2.2, z, 9.2), 0.1)
    cubo(grupo, FAROL, P(x - s * 2.3, z, 9.12), (0.8, 0.32, 0.12))
for z in np.arange(Z_IKOYI + 20.0, Z_LEKKI, 26.0):
    for s in (-1, 1):
        if s > 0 and en_mirador(float(z)):
            continue
        farola('EV' if -80.0 < z < 24.0 else 'T', s, float(z))

# El mirador: un balcón redondo que sale del tablero, con la base alien encima.
N_M = 28
circ = [(BASE[0] + R_MIRADOR * math.cos(2 * math.pi * i / N_M), BASE[1] + R_MIRADOR * math.sin(2 * math.pi * i / N_M)) for i in range(N_M)]
MIRADOR = material('mirador', de_polyhaven('concrete_floor_worn_001', 512, 0xa9a397, 0.5), rug=0.9)   # material propio: va encima de la acera
prisma('P', HORMIGON, circ, -1.4, 0.2, techo=MIRADOR, baldosa=3.0)
for i in range(N_M):                                                               # su pretil, por fuera del tablero
    (ax, az), (bx, bz) = circ[i], circ[(i + 1) % N_M]
    if (ax + bx) / 2 < CANTO + 0.4:
        continue
    barra('EV', HORMIGON, P(ax, az, 0.5), P(bx, bz, 0.5), 0.26)
    barra('EV', ACERO, P(ax, az, 1.1), P(bx, bz, 1.1), 0.07)
    barra('EV', ACERO, P(ax, az, 0.2), P(ax, az, 1.1), 0.07)
for i in range(N_M):                                                               # el aro encendido de la base
    (ax, az), (bx, bz) = circ[i], circ[(i + 1) % N_M]
    k0, k1 = 0.84, 0.8
    f = lambda x, z, k: P(BASE[0] + (x - BASE[0]) * k, BASE[1] + (z - BASE[1]) * k, 0.22)
    cara('EP', VERDE, [f(ax, az, k0), f(bx, bz, k0), f(bx, bz, k1), f(ax, az, k1)], hacia=ARRIBA)
for i in range(5):                                                                 # y las raíces que echa por la acera
    a_ = math.pi * (0.62 + 0.19 * i)
    barra('EV', RESINA, P(BASE[0] + 4.6 * math.cos(a_), BASE[1] + 4.6 * math.sin(a_), 0.24),
          P(BASE[0] + random.uniform(4.9, 5.1) * math.cos(a_), BASE[1] + random.uniform(6.4, 7.4) * math.sin(a_), 0.2), 0.3)

# ==================================================================================
# 3. LO QUE SE QUEDÓ EN LAS ACERAS: DANFOS, KEKES, MOTOS, PUESTOS Y LA HIERBA QUE YA CRECE
# ==================================================================================
def danfo (x, z, giro=0.0, grupo='EV', quemado=False, vuelco=(0.0, 0.0), y=0.16):
    """El microbús amarillo de Lagos con sus dos rayas negras y la baca hasta arriba."""
    coche_vivo(grupo, x, z, giro, y, AMARILLO, VIDRIO, quemado, furgon=True, vuelco=vuelco)
    m4 = en(x, z, y, giro, vuelco); q = lambda a, b, c: m4 @ V((a, b, c)); r3 = m4.to_3x3()
    if quemado:
        cubo('EP', BRASA, q(0, 0, 1.0), (1.2, 2.4, 0.05), giro)
        return
    for s in (-1, 1):
        for c0, c1 in ((0.62, 0.7), (0.8, 0.88)):
            cara(grupo, NEGRO, [q(s * 0.965, -2.38, c0), q(s * 0.965, 2.3, c0), q(s * 0.965, 2.3, c1), q(s * 0.965, -2.38, c1)], hacia=r3 @ V((s, 0, 0)))
    for b in (-1.7, -0.9, -0.1, 0.6):
        if random.random() < 0.75:
            bloque(grupo, random.choice([TELA(), TABLA, TELA()]), m4 @ M.Translation(V((random.uniform(-0.25, 0.25), b, 2.08))) @ M.Rotation(random.uniform(-0.4, 0.4), 4, 'Z'), (random.uniform(0.6, 1.1), random.uniform(0.5, 0.85), random.uniform(0.25, 0.6)), mella=0.06)
def keke (x, z, giro=0.0, grupo='EV', vuelco=(0.0, 0.0), y=0.16):
    """El triciclo con motor: morro en punta, parabrisas y toldo negro."""
    m4 = en(x, z, y, giro, vuelco); q = lambda a, b, c: m4 @ V((a, b, c)); r3 = m4.to_3x3()
    for a, b in ((-0.55, -0.85), (0.55, -0.85), (0, 1.15)):
        torno(grupo, GOMA, m4 @ M.Translation(V((a, b, 0.24))) @ M.Rotation(math.pi / 2, 4, 'Y'), [(0.24, -0.07), (0.24, 0.07)], lados=9)
    base_ = [(-0.62, -1.2), (0.62, -1.2), (0.62, 0.4), (0.22, 1.35), (-0.22, 1.35), (-0.62, 0.4)]
    for i in range(6):
        (a0, b0), (a1, b1) = base_[i], base_[(i + 1) % 6]
        cara(grupo, AMARILLO, [q(a0, b0, 0.3), q(a1, b1, 0.3), q(a1, b1, 0.86), q(a0, b0, 0.86)], hacia=r3 @ V(((a0 + a1) / 2, (b0 + b1) / 2, 0)))
    cara(grupo, AMARILLO, [q(a, b, 0.86) for a, b in base_], hacia=r3 @ ARRIBA)
    cara(grupo, VIDRIO, [q(-0.55, 0.75, 0.86), q(0.55, 0.75, 0.86), q(0.5, 0.45, 1.6), q(-0.5, 0.45, 1.6)], hacia=r3 @ V((0, 1, 0.3)))
    cubo(grupo, NEGRO, q(0, -0.35, 1.66), (1.24, 1.75, 0.12), giro); cubo(grupo, NEGRO, q(0, -1.18, 1.25), (1.2, 0.06, 0.75), giro)
    for s in (-1, 1):
        barra(grupo, NEGRO, q(s * 0.58, -0.3, 0.86), q(s * 0.58, -0.3, 1.62), 0.06)
def okada (x, z, giro=0.0, grupo='EV', caida=False, y=0.16):
    m4 = en(x, z, y + (0.2 if caida else 0), giro, (0.0, 1.25 if caida else 0.12)); q = lambda a, b, c: m4 @ V((a, b, c))
    for b in (-0.62, 0.66):
        torno(grupo, GOMA, m4 @ M.Translation(V((0, b, 0.31))) @ M.Rotation(math.pi / 2, 4, 'Y'), [(0.31, -0.05), (0.31, 0.05)], lados=11)
    barra(grupo, NEGRO, q(0, -0.75, 0.8), q(0, 0.1, 0.78), 0.2); barra(grupo, random.choice(PINTADAS), q(0, 0.05, 0.75), q(0, 0.5, 0.84), 0.26)
    barra(grupo, NEGRO, q(0, 0.66, 0.31), q(0, 0.45, 1.05), 0.07); barra(grupo, NEGRO, q(-0.32, 0.42, 1.06), q(0.32, 0.42, 1.06), 0.05); barra(grupo, NEGRO, q(0, -0.3, 0.45), q(0, 0.3, 0.4), 0.28)
cerca_base = lambda z, r=3.4: abs(z - BASE[1]) < R_MIRADOR + r
for s, z, g in ((-1, 4.0, 0.05), (-1, -8.5, -0.14), (-1, -18.4, 0.1), (-1, -37.5, 0.16), (-1, -58.0, -0.08), (-1, -70.0, 0.1), (1, 1.5, 3.2), (1, -16.0, 3.0), (1, -30.5, 3.3), (1, -58.5, 3.15), (1, -67.0, 2.95)):
    danfo(s * 10.25, z, g)
danfo(-10.3, -31.0, 0.2, quemado=True)
for s, z, g in ((-1, -3.2, 0.5), (1, -8.0, 2.6), (-1, -49.0, -0.4), (1, -23.4, 3.6), (1, -54.4, 0.4), (-1, -64.5, 2.8)):
    keke(s * 10.2, z, g)
for s, z, g, c in ((1, -4.5, 0.5, False), (1, -5.4, 0.35, False), (-1, -13.2, 1.0, True), (-1, -24.6, -0.5, False), (1, -27.0, 0.9, True), (-1, -53.5, 0.6, False), (-1, -54.4, 0.4, False)):
    okada(s * 10.2, z, g, caida=c)
puesto('EV', -10.4, -26.6 + 4.8, 0.0, 0.16, mt('v-tela-0')); puesto('EV', 10.4, -11.8, math.pi, 0.16, mt('v-tela-4')); puesto('EV', -10.4, -44.6, 0.0, 0.16, mt('v-tela-3'))
for s, z in ((-1, -20.0), (1, -14.0), (-1, -42.0), (1, -20.6), (-1, 0.6)):
    sombrilla('EV', s * 10.5, z, 0.16, TELA(), (random.uniform(-0.2, 0.2), random.uniform(-0.2, 0.2)), mt('v-blanco'), 1.1, 2.2)
for s, z in ((1, -6.4), (-1, -14.6), (1, -33.6), (-1, -46.8), (1, -62.5), (-1, -27.2)):
    for k in range(3):
        bidon('EV', s * (9.75 + 0.62 * k), z + random.uniform(-0.3, 0.3), 0.16, random.choice(PINTADAS), tumbado=random.random() < 0.25)
    cajas('EV', s * 10.8, z + 1.2, 0.16, 4)
sacos('EV', -8.9, 2.0, 1.5); sacos('EV', 8.9, 1.2, 1.6); sacos('EV', -9.6, -33.8 - 1.2, 0.3)
for z in np.arange(8.0, -74.0, -0.9):                                                 # la hierba que sale en el bordillo y al pie del pretil, a corros
    for s in (-1, 1):
        if vn(s * 7 + z / 4.2, 3.0) > 0.52 and not (s > 0 and cerca_base(z, 0.2)):
            barron('EV', s * random.uniform(9.25, 9.4), float(z), 0.1, random.uniform(0.25, 0.5), 6)
        if vn(s * 11 + z / 5.0, 9.0) > 0.46 and not (s > 0 and cerca_base(z, 0.2)):
            g = random.random()
            if g < 0.5: barron('EV', s * 11.4, float(z), 0.16, random.uniform(0.4, 0.8), 8)
            elif g < 0.8: mata('EV', s * 11.35, float(z), 0.16, random.uniform(0.2, 0.42), None, 1)
            else: mata('EV', s * 11.9, float(z), 0.9, random.uniform(0.3, 0.5), [mt('mata-flor-0'), mt('mata-flor-0'), uno('mata', 3)], 1)     # la buganvilla, por encima del pretil

comprobar_paso(('E', 'EP', 'P', 'EV'))

# ==================================================================================
# 4. EL PILONO Y LOS TIRANTES
# ==================================================================================
Y_NUDO, Y_TOPE = 38.0, 62.0
for s in (-1, 1):
    barra('EV', BLANCO_P, P(s * 14.2, ZP, AGUA - 1.0), P(s * 0.8, ZP, Y_NUDO + 1.0), 2.5)             # las dos patas de la A
barra('EV', BLANCO_P, P(0.0, ZP, Y_NUDO - 3.0), P(0.0, ZP, Y_TOPE), 2.2)                              # el mástil
barra('EV', BLANCO_P, P(-12.9, ZP, -1.6), P(12.9, ZP, -1.6), 2.0)                                     # la riostra, bajo el tablero
barra('EV', ACERO, P(0.0, ZP, Y_TOPE), P(0.0, ZP, Y_TOPE + 5.0), 0.3)
cubo('EP', BRASA, P(0.0, ZP, Y_TOPE + 5.2), (0.5, 0.5, 0.5))                                          # la baliza
N_T = 14
for k in range(N_T):
    y = Y_NUDO + 2.0 + (Y_TOPE - Y_NUDO - 3.0) * k / (N_T - 1)
    for s in (-1, 1):
        for lado, grupo in ((1, 'EV'), (-1, 'T')):                                                    # hacia la cámara y hacia Ikoyi
            barra(grupo, CABLE, P(s * (CANTO - 0.2), ZP + lado * (15.0 + 13.0 * k), 0.3), P(s * 0.6, ZP, y), 0.15)
for s in (-1, 1):                                                                                     # el canto donde anclan
    viga('P', HORMIGON, min(s * (PRETIL + 0.3), s * CANTO), max(s * (PRETIL + 0.3), s * CANTO), PZ0 - 14.0, BASE[1] - R_MIRADOR if s > 0 else PZ1 + 8.0, -0.2, 0.4, u_m=2.4)
    if s > 0:
        viga('P', HORMIGON, PRETIL + 0.3, CANTO, BASE[1] + R_MIRADOR, PZ1 + 8.0, -0.2, 0.4, u_m=2.4)
print('PILONO', Y_TOPE, 'm; tirantes', N_T * 4)

# Debajo: la viga cajón y las pilas, a tramos (solo se ven en el vuelo).
z = Z_IKOYI
while z < Z_LEKKI:
    z1 = min(Z_LEKKI, z + 40.0)
    caja('T', HORMIGON, -CANTO, CANTO, z, z1, -2.2, -0.04, baldosa=6.0)
    if abs(z - ZP) > 150.0:                                                                           # el vano del pilono cuelga de los tirantes
        caja('T', HORMIGON, -5.0, 5.0, z + 18.0, z + 21.0, AGUA - 1.0, -2.2, baldosa=6.0)
    z = z1

# ==================================================================================
# 5. LA LAGUNA: LOS ISLOTES DE MANGLE, EL JACINTO DE AGUA Y LAS CANOAS
# ==================================================================================
rect('EP', LAGUNA, -LX, LX, LZ0, LZ1, AGUA, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
for x0, x1, z0, z1 in ((-3200, -LX, -3200, 3200), (LX, 3200, -3200, 3200), (-LX, LX, -3200, LZ0), (-LX, LX, LZ1, 3200)):
    rect('CP', LAGUNA_LISA, x0, x1, z0, z1, AGUA, baldosa=64.0)
def islote (grupo, cx, cz, rx, rz):
    """Un bajo de barro con su corona de hierba: anillos desiguales, sin una línea recta."""
    n = 26
    aro = lambda k, y: [P(cx + rx * k * (1 + 0.5 * (vn(cx + 3 * math.cos(i * 6.283 / n), cz + 3 * math.sin(i * 6.283 / n)) - 0.5)) * math.cos(i * 6.283 / n), cz + rz * k * (1 + 0.5 * (vn(cx + 3 * math.cos(i * 6.283 / n), cz + 3 * math.sin(i * 6.283 / n)) - 0.5)) * math.sin(i * 6.283 / n), AGUA + y + 0.2 * random.random() * (y > 0)) for i in range(n)]
    aros = [aro(1.08, -0.3), aro(0.92, 0.1), aro(0.74, 0.45), aro(0.4, 0.8)]
    for j, mat in enumerate((ARENA_L, ARENA_L, VERDIN)):
        for i in range(n):
            cara(grupo, mat, [aros[j][i], aros[j][(i + 1) % n], aros[j + 1][(i + 1) % n], aros[j + 1][i]], hacia=ARRIBA, baldosa=5.0)
    cara(grupo, VERDIN, aros[3], hacia=ARRIBA, baldosa=5.0)
def mangle (grupo, x, z, y, tam=1.0, fino=1):
    """El mangle: copa baja y ancha, subida en un enredo de raíces arqueadas."""
    copudo(grupo, x, z, y + 1.0 * tam, tam, fino, HOJAS, alto=1.5, ancho=1.2)
    for k in range(7):
        an, d = k * 0.9 + random.random() * 0.4, random.uniform(0.7, 1.7) * tam
        c, s = math.cos(an), math.sin(an)
        m_ = P(x + d * 0.6 * c, z + d * 0.6 * s, y + 1.1 * tam)
        barra(grupo, MADERA, P(x, z, y + 1.9 * tam), m_, 0.11 * tam); barra(grupo, MADERA, m_, P(x + d * c, z + d * s, y - 0.5), 0.09 * tam)
for i, (x, z, rx, rz) in enumerate(ISLOTES):
    islote('T', x, z, rx, rz)
    n = int(rx * rz / (26 if i < 2 else 44))
    for _ in range(n):
        an, d = random.random() * 6.28, math.sqrt(random.random())
        px, pz, f = x + rx * d * 0.95 * math.cos(an), z + rz * d * 0.95 * math.sin(an), d
        y = AGUA + (0.7 if f < 0.4 else 0.3 if f < 0.75 else -0.1)
        que = random.random()
        if f > 0.6 or que < 0.45: mangle('T', px, pz, y, random.uniform(0.8, 1.5))
        elif que < 0.75: palma_rica('T', px, pz, y, random.uniform(6, 11), random.random() * 6.28, random.uniform(0.5, 2.2), hojas=9, cocos=2)
        else: barron('T', px, pz, y, random.uniform(0.8, 1.4), 12)
    for _ in range(int(n * 0.45)):
        an = random.random() * 6.28
        barron('T', x + rx * 1.0 * math.cos(an), z + rz * 1.0 * math.sin(an), AGUA - 0.1, random.uniform(0.9, 1.6), 9)
LILA = material('mata-flor-jacinto', color=(0.42, 0.24, 0.62), rug=0.9)
for _ in range(70):                                                                   # el jacinto de agua, a la deriva en manchas
    x, z = random.choice((-1, 1)) * random.uniform(16.0, 130.0), random.uniform(-230.0, 60.0)
    if vn(x / 26.0, z / 26.0) < 0.45 or (x > 0 and x < 24 and abs(z - BASE[1]) < 9):
        continue
    hojas_agua('T', x, z, AGUA + 0.05, random.uniform(2.0, 4.6), LILA, 13)
@vivo('flota')
def canoa (grupo, x, z, giro, largo=5.2, vela=False):
    c, s = math.cos(giro), math.sin(giro)
    g = lambda dx, dz, y: P(x + dx * c - dz * s, z + dx * s + dz * c, y)
    m = random.choice(CANOAS)
    n, b = 9, largo * 0.095
    sec = [(-largo / 2 + largo * i / n, b * math.sin(math.pi * (0.06 + 0.88 * i / n)) ** 0.7, 0.4 + 0.5 * abs(2 * i / n - 1) ** 2.4) for i in range(n + 1)]
    for (x0, b0, h0), (x1, b1, h1) in zip(sec, sec[1:]):
        for lado in (-1, 1):
            cara(grupo, m, [g(x0, lado * b0 * 0.5, AGUA - 0.1), g(x1, lado * b1 * 0.5, AGUA - 0.1), g(x1, lado * b1, AGUA + h1), g(x0, lado * b0, AGUA + h0)], hacia=g(0, lado, 0) - g(0, 0, 0))
            cara(grupo, MADERA, [g(x0, lado * b0, AGUA + h0), g(x1, lado * b1, AGUA + h1), g(x1, 0, AGUA + 0.1), g(x0, 0, AGUA + 0.1)], hacia=ARRIBA)
    for k in (0.3, 0.52, 0.72):
        barra(grupo, TABLA, g(largo * (k - 0.5), -b, AGUA + 0.42), g(largo * (k - 0.5), b, AGUA + 0.42), 0.14)
    if vela:                                                                           # la vela cuadrada de retales, la de los que sacan arena
        barra(grupo, MADERA, g(0.3, 0, AGUA), g(0.3, 0, AGUA + 5.4), 0.1)
        for i in range(3):
            for j in range(3):
                p = lambda a, h: g(0.35 + 0.5 * math.sin(math.pi * (h / 3)), (a - 1.5) * 1.15, AGUA + 1.3 + h * 1.3)
                mat = random.choice((mt('v-blanco'), mt('v-blanco'), TELA(), CHAPA_OX))
                for lado in (-1, 1):
                    cara(grupo, mat, [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)], hacia=(g(1, 0, 0) - g(0, 0, 0)) * lado)
libre_i = lambda x, z: all(math.hypot((x - a) / (c + 6), (z - b) / (d + 6)) > 1.25 for a, b, c, d in ISLOTES)
n_canoas = 0
for s in (-1, 1):
    for z in np.arange(-82.0, 8.0, 9.0):
        x = s * random.uniform(16.0, 34.0)
        if random.random() < 0.7 and not (s > 0 and abs(z - BASE[1]) < 10.0 and x < 24.0) and libre_i(x, z):
            canoa('EV' if abs(x) < 24 else 'T', x, float(z) + random.uniform(-3, 3), random.uniform(0, 6.28), random.uniform(5.0, 7.5)); n_canoas += 1
for _ in range(95):
    x, z = random.uniform(-330.0, 330.0), random.uniform(-390.0, 240.0)
    if abs(x) > 34.0 and libre_i(x, z):
        canoa('T', x, z, random.uniform(0, 6.28), random.uniform(6.0, 10.0), random.random() < 0.4); n_canoas += 1
def gabarra (x, z, giro):
    """La gabarra que lleva la arena sacada del fondo, con su montón y la caseta a popa."""
    m4 = en(x, z, AGUA, giro)
    cubo('T', OXIDO, m4 @ V((0, 0, 0.7)), (9, 30, 2.2), giro); cubo('T', PINTADAS[0], m4 @ V((0, -12, 3.6)), (6, 4, 3.8), giro); cubo('T', mt('v-blanco'), m4 @ V((0, -12, 6.2)), (5, 3.4, 1.6), giro)
    for b, r in ((-5, 4.0), (1, 4.3), (7, 3.9)):
        torno('T', ARENA_L, m4 @ M.Translation(V((0, b, 1.8))), [(r, 0), (r * 0.6, 1.3), (0.1, 2.4)], lados=11, tapas=(False, False))
gabarra(-92.0, -128.0, 0.7); gabarra(120.0, -70.0, 2.4); gabarra(150.0, -330.0, 1.3)
print('CANOAS', n_canoas)

# ==================================================================================
# 6. LAS ORILLAS: IKOYI AL FONDO Y LEKKI A LA ESPALDA
# ==================================================================================
for z0, z1 in ((-1500.0, Z_IKOYI), (Z_LEKKI, 1500.0)):                              # la tierra, sin pisar la calzada
    suelo('G', VERDIN, -1500.0, -CANTO, z0, z1, -0.4, 14.0)
    suelo('G', VERDIN, CANTO, 1500.0, z0, z1, -0.4, 14.0)
    f0, f1 = -z1 / 48.0, -z0 / 48.0
    rect('G', TRAMO_L, -CANTO, CANTO, z0, z1, 0.0, uvs=[(0, f0), (1, f0), (1, f1), (0, f1)])
    s, borde = (1, z1) if z1 < 0 else (-1, z0)
    for x0 in np.arange(-1500.0, 1500.0, 12.0):                                     # la orilla: escollera y barro, que entra y sale
        e = lambda x: 4.0 + 16.0 * vn(x / 30.0, borde) * min(1.0, max(0.0, (abs(x) - 14) / 30))
        x1 = float(x0) + 12.0
        cara('T', ARENA_L, [P(x0, borde, -0.4), P(x1, borde, -0.4), P(x1, borde + s * e(x1), AGUA - 0.3), P(x0, borde + s * e(x0), AGUA - 0.3)], hacia=ARRIBA, baldosa=6.0)
fuera_via = lambda x, z: abs(x) > 30.0
n_ed = barrio('T', PISOS, (-560, 560, -700, Z_IKOYI - 26), AZOTEA, (), 0, 0.12, 12.0, (16, 30), (13, 20), (9, 12, 15, 18, 24), 0.22, 0.4, fuera_via)
n_ed += barrio('T', PISOS, (-460, 460, Z_LEKKI + 24, 620), AZOTEA, (CHAPA_OX,), 0.4, -0.1, 10.0, (12, 22), (10, 16), (6, 6, 9, 12), 0.25, 0.4, fuera_via)
print('EDIFICIOS', n_ed)
for x, z, w, d, h, red in ((-58, -474, 30, 24, 96, 0.0), (52, -482, 26, 26, 118, 0.8), (-118, -500, 34, 26, 74, 0.0), (112, -468, 36, 22, 66, 0.5), (-190, -478, 28, 28, 104, 1.0), (176, -520, 30, 30, 132, 0.0), (250, -486, 40, 22, 58, 0.0), (-262, -530, 34, 34, 120, 0.4), (-92, -580, 30, 30, 150, 0.7), (72, -600, 34, 28, 108, 0.0), (330, -560, 30, 30, 90, 0.6), (-350, -500, 40, 24, 62, 0.0), (20 + 24, -700, 40, 40, 168, 0.5), (-170, -690, 36, 36, 134, 0.0), (190, -690, 34, 34, 116, 0.9), (430, -520, 40, 26, 80, 0.0), (-450, -560, 36, 30, 98, 0.3)):
    niv = random.choice(([(0, 1), (h, 1)], [(0, 1), (h * 0.72, 1), (h * 0.72, 0.74), (h, 0.74)], [(0, 1.14), (9, 1.14), (9, 1), (h * 0.86, 1), (h, 0.6)]))
    torre('T', random.choice(TORRES), x, z, w, d, niv, random.uniform(-0.3, 0.3), -0.4, AZOTEA, red, 15.0)
for _ in range(230):                                                                # el verde de las dos orillas: palmeras, ficus y mangle, a bosquetes
    x = random.uniform(-600.0, 600.0)
    if abs(x) < 18.0 or vn(x / 34.0, 5.0) < 0.36:
        continue
    z = random.uniform(Z_IKOYI - 24.0, Z_IKOYI + 2.0) if random.random() < 0.75 else random.uniform(Z_LEKKI - 2.0, Z_LEKKI + 22.0)
    que = random.random()
    if que < 0.45: palma_rica('T', x, z, -0.6, random.uniform(8.0, 15.0), random.random() * 6.28, random.uniform(0.5, 2.2), hojas=8)
    elif que < 0.85: copudo('T', x, z, -0.6, random.uniform(1.3, 2.4), 1)
    else: mangle('T', x, Z_IKOYI + 5 if z < 0 else Z_LEKKI - 5, AGUA + 1.5, random.uniform(1.6, 2.4))
for cx, cz, radio, alto in ((-1700.0, -1900.0, 900.0, 40.0), (1500.0, -2100.0, 1000.0, 46.0), (0.0, 2300.0, 1100.0, 40.0)):
    monte('T', MONTE_L, cx, cz, radio, alto, y0=AGUA, seg=20, anillos=4, pico=0.7)
# El puente de verdad no llega recto: pasada la laguna, se tuerce hacia Ikoyi, y al otro lado hacia Lekki.
doblar(lambda z: 0.0011 * min(240.0, max(0.0, -230.0 - z)) ** 2 + max(0.0, -470.0 - z) * 0.53 - 0.0011 * min(200.0, max(0.0, z - 190.0)) ** 2, ('G', 'GN', 'T'),
       [float(z) for z in np.arange(-720, -229, 18)] + [float(z) for z in np.arange(190, 520, 18)], menos=('CP', 'EP'))

cupula('CP', CIELO, 3300.0, 0.0, -100.0)

# ==================================================================================
# 7. HORNEAR Y EXPORTAR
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
    exportes=[('lugar-lagos', ['P', 'GN', 'EV', 'EP']), ('lugar-lagos-ciudad', ['G', 'T', 'CP'])],
    # Atardecer, como en Atenas y Gizeh: está en el COLOR del sol. Muy naranja y fuerte, cielo flojo.
    sol_hacia=SOL, sol_color=(1.0, 0.56, 0.24), sol_fuerza=7.5, sol_ancho=4.0, cielo_fuerza=0.3, cielo_altura=6, cielo_giro=200,
    escala=0.72, satura=1.0, no_alumbran=('CP',), suaves=('monte-lejos', 'arena-laguna', 'verdin'), fundir=True)
