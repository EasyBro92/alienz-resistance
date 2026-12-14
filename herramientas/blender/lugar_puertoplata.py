# Puerto Plata: el Malecón, al pie de la fortaleza de San Felipe, al atardecer (10/10/2026).
#   blender -b -P herramientas/blender/lugar_puertoplata.py              (entero)
#   blender -b -P herramientas/blender/lugar_puertoplata.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_puertoplata.py -- --reusar  (retocar la luz)
#
# Sitio, entrada y hora elegidos por mí (Isidro, 10/10: «elige tú y sigue sin
# parar»). Se conserva el sitio de la misión —el Malecón y la fortaleza de San
# Felipe— y lo que cuenta: «el muelle nuevo está aquí, al pie de la vieja
# fortaleza». Es la misión de LA MADRE del Caribe: ella y los suyos SUBEN DEL MAR
# por una rampa, al pie de la muralla. Al ATARDECER.
#
# Cómo está puesto. Se mira a la fortaleza por el paseo:
#   · LA FORTALEZA VA A SU TAMAÑO (9 m: cabe entera): la cortina de sillares con
#     su talud, las garitas redondas en las esquinas, las troneras con cañones y
#     la torre del homenaje detrás;
#   · delante, la rampa de ±7,6 que baja 3,6 m hasta la poterna del agua, a
#     oscuras (`hueco` y `entrada`, como en Gizeh);
#   · a la izquierda, el pretil del Malecón y el Atlántico; a la derecha, las
#     palmeras y el césped del parque; la base alien, en un ruedo;
#   · solo en el vuelo: la punta entera con el faro de hierro, la bahía, el
#     pueblo de casas de madera de colores y la loma Isabel de Torres con su Cristo.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import *

SOL = (-0.45, 0.34, 0.82)                # atardecer: bajo, a la espalda y a la izquierda (sobre el mar)
iniciar('puertoplata', 4332, eje=(0.0, -80.0), encendidas=0.0, reflejo=(0.3, 0.2, 0.12))

ZANJA = 7.6
Z_BOCA, Z_PIE = -62.0, -78.0
HONDO = 3.6
ZF = -80.0                               # la cortina de la fortaleza
MF, HF, FONDO_F = 20.0, 6.4, 34.0                       # medio ancho y alto de la cortina
PRETIL = -9.5
MAR_Y = -2.6
BASE = (12.6, -44.0)

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -9.2, 9.2, Z_BOCA, 12.0
# La costa, toda en una función: cuántos metros tierra adentro está (x, z). El Malecón es recto donde
# se juega y detrás se va curvando con la bahía; la fortaleza, en su punta de roca; al este sigue la costa.
def costa (z):
    k = np.clip(np.asarray(z, float) - 14.0, 0.0, 116.0)
    return PRETIL - 0.0035 * k * k - 0.81 * np.clip(np.asarray(z, float) - 130.0, 0.0, None)
def tierra_np (x, z):
    ruido_ = 7.0 * (vn_np(x / 9.0, z / 9.0) - 0.5) + 3.0 * (vn_np(x / 3.4, z / 3.4) - 0.5)
    muro = np.where(z > Z_PIE, x - costa(z), -99.0)
    punta = (1 - np.hypot((x - 4.0) / 37.0, (z + 98.0) / 34.0)) * 34.0 + ruido_
    norte = -108.0 + 7.0 * np.sin(x / 19.0) + 3.0 * np.sin(x / 7.0) - 0.55 * np.clip(x - 120.0, 0.0, None)
    este = np.minimum(z - norte, (x - 13.0) * 1.2) + ruido_
    return np.maximum(np.maximum(muro, punta), este)
tierra = lambda x, z: float(tierra_np(np.array([float(x)]), np.array([float(z)]))[0])
avenida = lambda z: costa(z) + 68.0 + 4.0 * np.sin(np.asarray(z, float) / 37.0)
def malecon (p):
    """El Malecón en planta: adoquín claro con sus franjas rojas gastadas, la arena que trae el viento,
    el parque con sus senderos, la avenida y la orilla de roca."""
    mx, mz = p.mx, p.mz
    f = tierra_np(mx, mz)
    o = mx - costa(mz)
    p.a = p.hierba(0x86a24a, 0xa29a56)
    arena = p.foto('sand_01', 0xd8bc8c, 0.5) * (0.85 + 0.25 * p.nb(3))[..., None]
    for d, w in ((o - 30 - 6 * np.sin(mz / 13.0), 1.3), (mz + 22 - 9 * np.sin(mx / 9.0), 1.2), (mz - 30 + 8 * np.sin(mx / 11.0), 1.3), (o - 46 - 5 * np.sin(mz / 17.0 + 2), 1.2)):
        p.senda(d, w, arena, 1.0, np.clip((o - 22) * 2, 0, 1))
    p.pinta(np.clip((p.nb(7) - 0.62) * 5, 0, 0.8), arena)
    claro = p.losas(0.5, 0.36, ((0.86, 0.79, 0.67), (0.8, 0.73, 0.62), (0.74, 0.68, 0.59)), 0.035 if p.kx > 8 else 0.1, 0.3)
    rojo = np.array((0.68, 0.42, 0.32), np.float32) * (0.75 + 0.4 * p.nb(0.5))[..., None]
    bajo = np.clip((20.6 - o + 0.9 * (p.nb(1.2) - 0.5)) * 4, 0, 1) * (mz > -84)
    p.pinta(bajo, claro)
    gasta = np.clip(p.nb(2.2) * 2.4 - 0.4, 0.1, 0.9)
    fr = np.clip((0.42 - np.abs((mz + 62 + 3.6 + 0.4 * np.sin(mx / 2.4)) % 7.2 - 3.6)) * 10, 0, 1)
    fr = np.maximum(fr, np.clip((0.36 - np.abs(o - 1.5)) * 10, 0, 1)); fr = np.maximum(fr, np.clip((0.36 - np.abs(o - 17.7)) * 10, 0, 1))
    p.pinta(fr * gasta * bajo, rojo)
    p.pinta(np.clip((p.nb(4.5, 2.6) - 0.6) * 4, 0, 0.6) * bajo, arena)
    p.calzada((mx - avenida(mz)) * 0.86, 6.4)
    roca_ = p.foto('rock_face_03', 0x82766a, 0.6) * (0.75 + 0.4 * p.nb(2))[..., None]
    p.pinta(np.clip((5.5 - f + 3 * (p.nb(3) - 0.5)) * 0.8, 0, 1) * (np.abs(f - o) > 0.01), roca_)
def tex_pista ():
    p = Plano(1024, 3072, PX0, PX1, PZ0, PZ1, 512)
    malecon(p)
    q = Huellas(p.a, PX0, PX1, PZ0, PZ1)
    gastar(q, ((-4.4, -15.0, 1.4), (4.8, -34.0, 1.6), (-2.0, -51.0, 1.3)), rastro=6, hojas=((0.6, 0.44, 0.2), (0.78, 0.7, 0.54), (0.36, 0.4, 0.16)), hierba=False)
    q.rodadas(lambda z: 3.0 + 1.6 * np.sin(z / 12.0), k=0.5)
    for k in range(13):                                                   # las raíces negras que suben de la rampa
        x, z = -6.6 + k * 1.1 + random.uniform(-0.4, 0.4), PZ0
        ang = math.pi / 2 + random.uniform(-0.6, 0.6)
        largo = random.uniform(3.0, 10.0); n = int(largo / 0.05)
        for i in range(n):
            ang += random.uniform(-0.16, 0.16) + 0.02 * (math.pi / 2 - ang)
            x += 0.05 * math.cos(ang); z += 0.05 * math.sin(ang)
            q.tinta(x, z, 0.05 + 0.16 * (1 - i / n) ** 0.7, (0.05, 0.07, 0.05), 0.9)
            if i % 5 == 0: q.tinta(x, z, 0.04, (0.12, 0.42, 0.22), 0.8)
    return guardar('pista', np.clip(q.a, 0, 1), 88)

def tex_muralla ():
    """La piedra de coral de la fortaleza, con sus churretes de humedad y de salitre."""
    n = 512
    a = tejar(foto('castle_wall_varriation', 256, 0xcdb08a, 0.5), n, n)
    a *= (0.74 + 0.4 * nube(n, n, 5, 7))[..., None]
    chorro = np.clip((nube(n, n, 3, 40) - 0.5) * 2.4, 0, 0.55)[..., None]
    a = a * (1 - chorro) + a * np.array((0.5, 0.5, 0.44), np.float32) * chorro
    return guardar('muralla-pp', np.clip(a, 0, 1), 88)

MX0, MX1, MZ0, MZ1 = -420.0, 420.0, -460.0, 380.0
def tex_atlantico ():
    """El Atlántico al atardecer, en planta: turquesa sobre el arrecife, la espuma que rompe en la
    roca y, mar adentro, acero con calles de oro. Va sin luz."""
    p = Plano(1280, 1280, MX0, MX1, MZ0, MZ1, 64)
    f = tierra_np(p.mx, p.mz)
    h = np.clip(-f / 120.0 + 0.5 * (p.nb(60, 90) - 0.5), 0, 1)[..., None]
    p.a = np.array((0.36, 0.58, 0.56), np.float32) * (1 - h) ** 2 + np.array((0.22, 0.36, 0.46), np.float32) * (1 - (1 - h) ** 2)
    arrecife = np.clip((p.nb(16, 22) - 0.56) * 5, 0, 0.6) * np.clip(1 + f / 90.0, 0, 1)
    p.pinta(arrecife, (0.2, 0.33, 0.32))
    oro = np.clip((p.nb(9, 46) * 0.6 + p.nb(3.5, 15) * 0.4 - 0.5) * 3, 0, 0.42) * np.clip(-f / 40.0, 0.1, 1)
    p.pinta(oro, (0.86, 0.6, 0.42))
    for d, w, k in ((2.0, 2.6, 0.95), (11.0, 1.3, 0.75), (24.0, 1.4, 0.6)):              # la espuma: en la roca y dos rompientes sobre el arrecife
        onda = np.abs(-f - d - 7.0 * (p.nb(26) - 0.5) * (d > 3))
        p.pinta(np.clip((w - onda) * 1.2, 0, 1) * np.clip((p.nb(3.5) - 0.36) * 5, 0, 1) * k, (0.96, 0.9, 0.84))
    return p.guardar('atlantico', 88)

PISTA = material('pista', tex_pista(), rug=0.9)
PASEO = material('paseo', de_polyhaven('pavement_02', 512, 0xd8c8ac, 0.5), rug=0.9)
MURALLA = material('muralla-pp', tex_muralla(), rug=0.95)
SILLAR = material('sillar', de_polyhaven('sandstone_blocks_08', 512, 0xc8ac80, 0.5), rug=0.95)
ROCA = material('roca', de_polyhaven('rock_face_03', 512, 0x6e6860, 0.6), rug=1.0)
RAMPA = material('rampa', de_polyhaven('rock_ground', 512, 0x9a8a6c, 0.5), rug=1.0)
CESPED = material('cesped', de_polyhaven('leafy_grass', 512, 0x86a050, 0.5), rug=1.0)
ATLANTICO = material('atlantico', tex_atlantico(), rug=0.1)
MAR_L = material('atlantico-lejos', color=(0.1, 0.15, 0.2), rug=0.1)
CALZADA = material('calzada', tex_calzada(), rug=0.95)
SOLAR = material('solar', de_polyhaven('dirt_floor', 512, 0x7c8458, 0.7), rug=1.0)
TEJADO = material('tejado-zinc', de_polyhaven('rusty_metal_02', 256, 0xa46a52, 0.5), rug=0.8)
TEJADO_V = material('tejado-verde', de_polyhaven('rusty_metal_02', 256, 0x5e7a6a, 0.5), rug=0.8)
CASITAS_T = [material(f'f-pp-{i}', tex_postigos(f'pp-{i}', b, p_)) for i, (b, p_) in enumerate([((0.86, 0.5, 0.42), (0.95, 0.92, 0.86)), ((0.42, 0.7, 0.74), (0.96, 0.94, 0.88)), ((0.93, 0.8, 0.45), (0.3, 0.5, 0.4)), ((0.62, 0.78, 0.5), (0.95, 0.93, 0.85)), ((0.93, 0.7, 0.74), (0.94, 0.92, 0.9)), ((0.93, 0.9, 0.82), (0.3, 0.46, 0.6))])]
AMARILLO = material('faro-amarillo', color=(0.8, 0.5, 0.12), rug=0.7)
VIDRIO_C = material('vidrio-coche', color=(0.03, 0.04, 0.05), rug=0.3)
# OJO: los colores lisos van en LINEAL.
PIEDRA_S = material('piedra-sillar', de_polyhaven('sandstone_blocks_08', 512, 0xbfa582, 0.5), rug=1.0)
PIEDRA = material('piedra', color=(0.5, 0.38, 0.2), rug=1.0)
HIERRO = material('hierro', color=(0.03, 0.03, 0.035), rug=0.5)
BLANCO = material('blanco', color=(0.8, 0.78, 0.7), rug=0.7)
NEGRO = material('negro', color=(0.008, 0.01, 0.01))
FAROL = material('farol', color=(0.9, 0.86, 0.72), rug=0.3)
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
BRILLO_HONDO = material('brillo-hondo', color=(0.06, 0.42, 0.18), emite=1.0)
ESPUMA = material('espuma', color=(0.86, 0.84, 0.8), rug=0.6)
CASITAS = [material(f'casita-{i}', color=c, rug=0.9) for i, c in enumerate([(0.7, 0.2, 0.16), (0.1, 0.4, 0.5), (0.8, 0.6, 0.14), (0.3, 0.5, 0.2), (0.8, 0.5, 0.56), (0.76, 0.74, 0.66)])]
PALMA = [material(f'palma-{i}', color=c, rug=1.0) for i, c in enumerate([(0.06, 0.16, 0.04), (0.09, 0.2, 0.05)])]
TRONCO = material('tronco', color=(0.2, 0.15, 0.1))
LOMA = material('monte-loma', color=(0.1, 0.17, 0.085), rug=1.0)
LOMA_R = material('monte-loma-alta', color=(0.16, 0.2, 0.13), rug=1.0)
MONTE_L = material('monte-lejos', color=(0.3, 0.3, 0.36), rug=1.0)
CIELO = material('cielo', tex_cielo(
    [(0.0, (1.0, 0.72, 0.44)), (0.05, (0.98, 0.66, 0.48)), (0.16, (0.84, 0.6, 0.6)), (0.4, (0.46, 0.5, 0.76)), (1.0, (0.16, 0.26, 0.58))],
    (SOL[0], SOL[2]), 0.1, (0.9, 0.42, 0.08), ((1.0, 0.7, 0.46), (0.74, 0.6, 0.7)), cuanta_nube=0.24), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. EL PASEO, EL PRETIL, EL MAR Y LA RAMPA (14/12: la costa se curva y el parque tiene lomas)
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-90, 90), (-300, 96))
cerca_p = Plano(1152, 2240, -46.0, 46.0, -118.0, 62.0); malecon(cerca_p)
lejos_p = Plano(1024, 1408, -300.0, 180.0, -240.0, 420.0, 64); malecon(lejos_p)
CERCA_M = material('malecon-cerca', cerca_p.guardar('malecon-cerca'), rug=1.0)
LEJOS_M = material('malecon-lejos', lejos_p.guardar('malecon-lejos'), rug=1.0)
def alto (x, z):
    o = x - float(costa(z))
    h = 0.0
    if o > 22.0 or z < Z_PIE - 1:
        lib = sm(22.0, 30.0, o) * sm(6.0, 10.0, math.hypot(x - BASE[0], z - BASE[1])) * sm(8.5, 14.0, abs(x - float(avenida(z)))) if z > -96 else 0.6
        h = 1.9 * lib * (fbm(x / 13.0, z / 13.0) - 0.3)
    if z > Z_PIE and o < 24.0:
        return h
    f = tierra(x, z)
    return h * sm(2, 9, f) - 4.6 * (1 - sm(-3.0, 6.5, f)) + 0.9 * (vn(x / 2.6, z / 2.6) - 0.5) * sm(-4, 0, f) * (1 - sm(5, 10, f))
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
xs = [PRETIL, PX0, -ZANJA] + pasos((-ZANJA, ZANJA, 3.8))[1:] + [PX1, 11.0] + pasos((11.0, 46.0, 2.1))[1:]
zs = pasos((Z_PIE, Z_BOCA, 2.3), (Z_BOCA, PZ1, 2.4), (PZ1, 46.0, 2.6))
hueco_ = lambda x, z: (PX0 < x < PX1 and Z_BOCA < z < PZ1) or (abs(x) < ZANJA and z < Z_BOCA)
malla_suelo('GP', CERCA_M, [x - PRETIL for x in xs], zs, cerca_p.zona, alto, lambda x, z: hueco_(x + PRETIL, z), lambda z: float(costa(z)))
malla_suelo('GP', CERCA_M, pasos((-46.0, 46.0, 2.3)), pasos((-118.0, Z_PIE, 2.1)), cerca_p.zona, lambda x, z: alto(x, min(z, Z_PIE - 0.01)) if x > 13.0 or z < Z_PIE else (0.0 if x >= PRETIL else -4.6), lambda x, z: tierra(x, z) < -9 or (abs(x) < MF - 1 and ZF - FONDO_F + 1 < z < ZF - 1) or (abs(x) < ZANJA + 2 and z > -90))
malla_suelo('GP', LEJOS_M, pasos((0.0, 62.0, 10.0), (62.0, 190.0, 14.0)), pasos((46.0, 420.0, 11.0)), lejos_p.zona, lambda x, z: alto(x, z) * (1 - sm(40, 47, 47 - (z - 46) * 4)), lambda x, z: False, lambda z: float(costa(z)))
malla_suelo('GP', LEJOS_M, pasos((46.0, 180.0, 6.0)), pasos((-162.0, 46.0, 4.6)), lejos_p.zona, lambda x, z: alto(x, z) * sm(46.0, 50.0, x) if tierra(x, z) > 7 else alto(x, z), lambda x, z: tierra(x, z) < -14)
suave('GP', CERCA_M); suave('GP', LEJOS_M)
rect('EP', ATLANTICO, MX0, MX1, MZ0, MZ1, MAR_Y, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
for x0, x1, z0, z1 in ((-3200, MX0, -3200, 3200), (MX1, 3200, -3200, -600), (MX0, MX1, -3200, MZ0), (MX0, MX1, MZ1, 3200)):
    rect('CP', MAR_L, x0, x1, z0, z1, MAR_Y, baldosa=60.0)
zz = pasos((Z_PIE, 14.0, 4.0), (14.0, 130.0, 5.0), (130.0, 400.0, 20.0))               # el muro del Malecón y su pretil, que siguen la curva
for a, b in zip(zz, zz[1:]):
    ca, cb = float(costa(a)), float(costa(b))
    g = 'P' if b < 20 else 'T'
    cara(g, SILLAR, [P(cb, b, MAR_Y - 1.0), P(ca, a, MAR_Y - 1.0), P(ca, a, 0.0), P(cb, b, 0.0)], hacia=V((-1, 0, 0)), baldosa=3.0)
    if random.random() < 0.08 and b < 12:                                              # algún tramo que se llevó la guerra
        escombro('EV', [PIEDRA, SILLAR], ca + 0.7, (a + b) / 2, 1.2, 8); continue
    m4 = en((ca + cb) / 2 + 0.2, (a + b) / 2, 0.0, math.atan2(ca - cb, b - a))
    largo = math.hypot(ca - cb, b - a)
    bloque(g, SILLAR, m4, (0.4, largo - 0.7, 0.8), baldosa=2.0, mella=0.02)
    bloque('EV' if g == 'P' else 'T', PIEDRA, en(cb + 0.2, b, 0.0, math.atan2(ca - cb, b - a)), (0.56, 0.56, 1.1), mella=0.02)
for _ in range(330):                                                                  # la escollera y las rocas de la punta, en montones
    z = random.uniform(-128.0, 60.0)
    if z > Z_PIE:
        x = float(costa(z)) - abs(random.gauss(0.6, 1.5)) - 0.3
    else:
        x = random.uniform(-44.0, 44.0)
        if not -5.0 < tierra(x, z) < 3.5 or (x > -9 and z > ZF - 4): continue
    r = random.choice((0.5, 0.8, 1.2, 1.2, 1.9))
    if vn(x / 5.0, z / 6.0) < 0.34 and r > 1: continue
    roca('EV' if -70 < z < 10 else 'T', ROCA, x, z, MAR_Y + 0.15 * r if z > Z_PIE else max(MAR_Y, alto(x, z)), r, 0.75, 3.0)
# La rampa que baja al agua, y la poterna a oscuras al pie de la muralla.
Z_TUNEL = Z_PIE - 10.0
cara('P', RAMPA, [P(-ZANJA, Z_BOCA, 0.0), P(ZANJA, Z_BOCA, 0.0), P(ZANJA, Z_PIE, -HONDO), P(-ZANJA, Z_PIE, -HONDO)], uvs=[(0, 0), (4, 0), (4, 4.4), (0, 4.4)], hacia=ARRIBA)
cara('P', RAMPA, [P(-ZANJA, Z_PIE, -HONDO), P(ZANJA, Z_PIE, -HONDO), P(ZANJA, Z_TUNEL, -HONDO), P(-ZANJA, Z_TUNEL, -HONDO)], uvs=[(0, 4.4), (4, 4.4), (4, 8), (0, 8)], hacia=ARRIBA)
for s in (-1, 1):
    cara('P', SILLAR, [P(s * ZANJA, Z_BOCA, 0.0), P(s * ZANJA, Z_PIE, -HONDO), P(s * ZANJA, Z_PIE, 0.0)], hacia=V((-s, 0, 0)), baldosa=3.0)
    viga('P', SILLAR, min(s * ZANJA, s * (ZANJA + 0.6)), max(s * ZANJA, s * (ZANJA + 0.6)), Z_PIE, Z_BOCA - 0.2, 0.0, 0.6, u_m=3.0, techo=SILLAR)
cara('EP', NEGRO, [P(-ZANJA, Z_PIE - 0.05, -HONDO), P(ZANJA, Z_PIE - 0.05, -HONDO), P(ZANJA, Z_PIE - 0.05, 0.0), P(-ZANJA, Z_PIE - 0.05, 0.0)], hacia=V((0, -1, 0)))
for _ in range(46):
    x, y, r = random.uniform(-7.3, 7.3), random.triangular(0.1, HONDO, 0.4), random.uniform(0.05, 0.2)
    cara('EP', VERDE if r < 0.13 else BRILLO_HONDO, [P(x + r * math.cos(a_), Z_PIE - 0.02, -HONDO + y + r * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 8, endpoint=False)], hacia=V((0, -1, 0)))
for k in range(9):
    x = -6.4 + k * 1.6 + random.uniform(-0.4, 0.4)
    z1 = random.uniform(Z_PIE + 3, Z_BOCA - 1.0)
    alto_en = lambda z: -HONDO * min(1.0, (Z_BOCA - z) / (Z_BOCA - Z_PIE))
    barra('EV', RESINA, P(x, Z_PIE - 0.2, -HONDO + 0.1), P(x + random.uniform(-0.8, 0.8), z1, alto_en(z1) + 0.05), random.uniform(0.2, 0.42))

# ==================================================================================
# 3. LA FORTALEZA DE SAN FELIPE
# ==================================================================================
def cortina (grupo, x0, z0, x1, z1, hacia, y0=0.0, y1=HF, talud=1.2):
    """Un lienzo de muralla con talud: más ancho abajo que arriba."""
    n = hacia.normalized()
    cara(grupo, MURALLA, [P(x0 + n.x * talud, z0 - n.y * talud, y0), P(x1 + n.x * talud, z1 - n.y * talud, y0), P(x1, z1, y1), P(x0, z0, y1)], hacia=hacia + V((0, 0, 0.3)), baldosa=4.0)
cortina('P', -MF, ZF, MF, ZF, V((0, -1, 0)))                                           # la cortina de delante (el talud tapa la boca por arriba)
cortina('P', MF, ZF, MF, ZF - FONDO_F, V((1, 0, 0)))
cortina('P', -MF, ZF - FONDO_F, -MF, ZF, V((-1, 0, 0)))
cortina('T', MF, ZF - FONDO_F, -MF, ZF - FONDO_F, V((0, 1, 0)))
cara('P', PASEO, [P(-MF, ZF, HF), P(MF, ZF, HF), P(MF, ZF - FONDO_F, HF), P(-MF, ZF - FONDO_F, HF)], hacia=ARRIBA, baldosa=3.0)   # el adarve
for x in np.arange(-MF + 1.5, MF, 3.0):                                               # los merlones, y un cañón en cada tronera de delante
    bloque('P', MURALLA, en(float(x), ZF - 0.5, HF), (1.7, 1.0, 1.0), baldosa=3.0, mella=0.03)
    if abs(x) > 3.0 and int(x) % 2 == 0:
        barra('EV', HIERRO, P(float(x) + 1.5, ZF - 1.4, HF + 0.5), P(float(x) + 1.5, ZF + 0.5, HF + 0.6), 0.26)
def garita (x, z):
    """La garita de la esquina: un cubo redondo volado, con su cupulín."""
    torno('P', MURALLA, en(x, z, HF - 1.6), [(0.5, 0.0), (1.1, 1.2), (1.1, 3.4), (1.25, 3.5)], lados=10, u_rep=3, v_m=3.0, tapas=(False, False))
    torno('EV', PIEDRA, en(x, z, HF + 1.9), [(1.25, 0.0), (0.8, 0.6), (0.0, 1.0)], lados=10, tapas=(False, False))
    cara('EP', NEGRO, [P(x - 0.2, z + 1.12, HF + 0.4), P(x + 0.2, z + 1.12, HF + 0.4), P(x + 0.2, z + 1.12, HF + 1.3), P(x - 0.2, z + 1.12, HF + 1.3)], hacia=V((0, -1, 0)))
for s in (-1, 1):
    garita(s * (MF + 0.4), ZF + 0.4)
    garita(s * (MF + 0.4), ZF - FONDO_F - 0.4)
# 14/12: el cordón de piedra, los sillares de las esquinas, lo que trepa y las matas del adarve.
for x0, x1, z0, z1 in ((-MF - 0.5, MF + 0.5, ZF - 0.2, ZF + 0.45), (MF - 0.2, MF + 0.45, ZF - FONDO_F, ZF), (-MF - 0.45, -MF + 0.2, ZF - FONDO_F, ZF)):
    viga('P', PIEDRA_S, x0, x1, z0, z1, HF - 0.55, HF - 0.25, u_m=2.0, techo=PIEDRA_S)
viga('P', PIEDRA_S, -ZANJA - 0.9, ZANJA + 0.9, ZF + 0.3, ZF + 1.9, 0.0, 0.7, u_m=2.0, techo=PIEDRA_S)                  # el dintel de la poterna
for s in (-1, 1):
    for k in range(9):
        bloque('P', PIEDRA_S, en(s * (MF + 0.55 - 0.12 * k), ZF + 0.55 - 0.12 * k, 0.65 * k), (1.5 if k % 2 else 0.9, 0.9 if k % 2 else 1.5, 0.62), baldosa=2.0, mella=0.06)
    for _ in range(16):
        x, h = s * random.uniform(9.0, MF - 0.5), random.uniform(1.0, HF)
        follaje_suelto('EV', uno('mata', 4), x, ZF + 0.2 + 1.2 * (1 - h / HF), h, random.uniform(0.3, 0.8), random.uniform(0.3, 0.8), 1, 6, 0.3)
for _ in range(60):
    barron('EV' if random.random() < 0.5 else 'T', random.uniform(-MF + 1, MF - 1), ZF - random.uniform(0.9, 2.4) if random.random() < 0.5 else ZF - random.uniform(3, FONDO_F - 2), HF, random.uniform(0.3, 0.7), 7)
for x in (-12.0, 9.0, 14.5):
    bloque('T', PIEDRA_S, en(x, ZF - random.uniform(10, 28), HF, random.random()), (4.0, 3.0, 2.4), baldosa=2.0, mella=0.1)
# La torre del homenaje, dentro, con su asta.
viga('P', MURALLA, -6.0, 6.0, ZF - 22.0, ZF - 10.0, HF, HF + 2.6, u_m=4.0, techo=PASEO)
torno('P', MURALLA, en(0.0, ZF - 16.0, HF + 2.6), [(3.0, 0.0), (3.0, 2.0), (3.3, 2.1), (3.3, 2.7)], lados=14, u_rep=5, v_m=3.0, tapas=(False, True))
barra('EV', BLANCO, P(0.0, ZF - 16.0, HF + 5.3), P(0.0, ZF - 16.0, HF + 11.0), 0.1)
AZUL_D, ROJO_D = material('brillo-do-azul', color=(0.0, 0.08, 0.35), emite=0.5), material('brillo-do-rojo', color=(0.75, 0.04, 0.06), emite=0.5)
for i in range(6):                                                                    # la bandera dominicana, ondeando
    for j in range(2):
        pb = lambda a, b: P(0.1 + a * 0.62, ZF - 16.0 + 0.25 * math.sin(a * 1.2), HF + 9.0 + b - 0.04 * a * a)
        mat = AZUL_D if (i < 3) == (j == 1) else ROJO_D
        for s in (-1, 1):
            cara('EP', mat, [pb(i, j), pb(i + 1, j), pb(i + 1, j + 1), pb(i, j + 1)], hacia=V((0, s, 0)))
BLANCO_B = material('brillo-do-blanco', color=(0.9, 0.9, 0.88), emite=0.5)
for s in (-1, 1):
    cara('EP', BLANCO_B, [P(0.1, ZF - 16.0 + 0.03 * s, HF + 9.85), P(3.8, ZF - 16.0 + 0.25 * math.sin(7.2) + 0.03 * s, HF + 8.5), P(3.8, ZF - 16.0 + 0.25 * math.sin(7.2) + 0.03 * s, HF + 8.8), P(0.1, ZF - 16.0 + 0.03 * s, HF + 10.15)], hacia=V((0, -s, 0)))
print('FORTALEZA', HF + 1.0, 'm la cortina;', HF + 5.3, 'la torre')

# ==================================================================================
# 4. EL PARQUE, EL PASEO Y LA BASE ALIEN
# ==================================================================================
cabe = lambda x, z: math.hypot(x - BASE[0], z - BASE[1]) > 7.0 and abs(x - float(avenida(z))) > 10.5 and math.hypot(x - 40, z + 40) > 5.5 and tierra(x, z) > 5.0 and not (abs(x) < MF + 3 and ZF - FONDO_F - 3 < z < Z_BOCA)
for z in np.arange(6.0, -60.0, -16.0):
    for x in (-8.9, 9.9):
        if x < 0 or abs(z - BASE[1]) > 9.0:
            farol('EV', x, float(z) - (4 if x < 0 else 0), 0.0, 5.0, 1 if x < 0 else 2, FAROL)
z = 12.0
while z > -62.0:                                                                    # los cocoteros del paseo, vencidos por el alisio
    x = random.uniform(10.6, 13.2)
    if cabe(x, z):
        palma_rica('EV', x, z, alto(x, z) - 0.1, random.uniform(6.5, 11.0), math.pi + random.gauss(0, 0.5), random.uniform(0.8, 2.6), hojas=13, cocos=3)
    z -= random.uniform(4.5, 9.0)
def planta_parque (x, z, c):
    g, q = 'EV' if c else 'T', random.random()
    if q < 0.6: palma_rica(g, x, z, alto(x, z) - 0.1, random.uniform(7.0, 12.5), math.pi + random.gauss(0, 0.7), random.uniform(0.6, 2.8), hojas=11 if c else 8, cocos=2)
    else: copudo(g, x, z, alto(x, z), random.uniform(0.9, 1.5), 2 if c else 1)
en_parque = lambda x, z: x - float(costa(z)) > 25 and cabe(x, z)
bosquete(72, (13, 50, -100, 60), en_parque, planta_parque, 0.4, 9.0)
bosquete(44, (-120, 90, 60, 260), en_parque, planta_parque, 0.42, 12.0)
bosquete(40, (72, 180, -150, 60), en_parque, planta_parque, 0.42, 12.0)
matorral(620, (11.5, 44, -100, 40), cabe, alto)
for _ in range(90):                                                                 # la uva de playa y las hierbas entre las rocas de la punta
    x, z = random.uniform(-40, 44), random.uniform(-128, -76)
    if 3.0 < tierra(x, z) < 12 and not (abs(x) < MF + 2 and ZF - FONDO_F - 2 < z < ZF + 2) and abs(x) > ZANJA + 2:
        random.choice((lambda: mata('T', x, z, alto(x, z), random.uniform(0.4, 1.0), None, 1), lambda: barron('T', x, z, alto(x, z), random.uniform(0.6, 1.2), 10), lambda: agave('T', x, z, alto(x, z), random.uniform(0.6, 1.1))))()
for s, z in ((-1, -12.0), (-1, -32.0), (1, -22.0), (1, 2.5)):
    banco('EV', s * 8.9 if s < 0 else 10.4, z, math.pi if s < 0 else 0.0)
puesto('EV', 11.6, -14.5, math.pi, 0.0, mt('v-tela-4')); puesto('EV', 11.4, -30.0, math.pi, 0.0, mt('v-tela-0')); cajas('EV', 10.2, -33.4, 0.0, 4)
mesa('EV', 11.0, -8.0, 0.0, 3); sombrilla('EV', 11.0, -8.0, 0.0, TELA(), (0.15, 0.1), mt('v-blanco')); mesa('EV', 10.6, -56.0, 0.0, 3, None, True)
moto('EV', 10.0, -19.0, 0.6); moto('EV', 10.2, -19.9, 0.5); moto('EV', -8.7, -24.0, 0.9, 0.0, None, True); moto('EV', 10.2, -61.0, 2.2, 0.0, None, True)
coche_vivo('EV', 12.0, -24.6, 0.5, 0.0, mt('v-tela-3')); coche_vivo('EV', 11.6, -68.0, -0.5, 0.0, quemado=True)
sacos('EV', -8.5, 2.2, 1.5, 0.0, 3); sacos('EV', 8.9, 1.2, 1.6); bidon('EV', -8.6, -44.0); bidon('EV', -8.7, -45.1, 0.0, None, True); cajas('EV', -8.7, -52.0, 0.0, 3)
@vivo('flota')
def yola (grupo, x, z, giro, y=MAR_Y, largo=5.6, mat=None):
    """La yola de pescar: casco de colores con su banda blanca y las bancadas."""
    m4 = en(x, z, y, giro); q = lambda a, b, c: m4 @ V((a, b, c)); mat = mat or TELA(); n = 9
    sec = [(-largo / 2 + largo * i / n, 0.85 * min(1.0, 0.75 + i / n) * (1 - (i / n) ** 4) ** 0.6 + 0.02, 0.62 + 0.5 * (i / n) ** 3) for i in range(n + 1)]
    for (b0, w0, h0), (b1, w1, h1) in zip(sec, sec[1:]):
        for s in (-1, 1):
            cara(grupo, mat, [q(s * w0 * 0.55, b0, -0.15), q(s * w1 * 0.55, b1, -0.15), q(s * w1, b1, h1 - 0.16), q(s * w0, b0, h0 - 0.16)], hacia=m4.to_3x3() @ V((s, 0, -0.2)))
            cara(grupo, mt('v-blanco'), [q(s * w0, b0, h0 - 0.16), q(s * w1, b1, h1 - 0.16), q(s * w1, b1, h1), q(s * w0, b0, h0)], hacia=m4.to_3x3() @ V((s, 0, 0)))
            cara(grupo, mt('v-madera'), [q(s * w0, b0, h0), q(s * w1, b1, h1), q(0, b1, 0.08), q(0, b0, 0.08)], hacia=ARRIBA)
    cara(grupo, mat, [q(-0.65, -largo / 2, -0.1), q(0.65, -largo / 2, -0.1), q(0.64, -largo / 2, 0.62), q(-0.64, -largo / 2, 0.62)], hacia=m4.to_3x3() @ V((0, -1, 0)))
    for k in (0.25, 0.5, 0.7):
        cubo(grupo, mt('v-madera'), q(0, largo * (k - 0.5), 0.5), (1.4, 0.28, 0.05), giro)
for x, z, g in ((-16.5, -20.0, 0.4), (-18.5, -38.0, -0.5), (-24.0, -8.0, 1.0), (-15.8, -54.0, 0.2)):
    yola('EV' if x > -20 else 'T', x, z, g)
for _ in range(26):
    x, z = random.uniform(-260, 60), random.uniform(-330, 120)
    if tierra(x, z) < -18: yola('T', x, z, random.random() * 6.28, MAR_Y, random.uniform(5.5, 8.5))
torno('P', SILLAR, en(BASE[0], BASE[1]), [(5.2, -0.1), (5.2, 0.34), (4.8, 0.34), (4.8, 0.05)], lados=28, u_rep=10, v_m=1.5, tapas=(False, False))
RUEDO = material('ruedo', imagen_de(PASEO), rug=0.9)
cara('P', RUEDO, [P(BASE[0] + 4.8 * math.cos(2 * math.pi * i / 28), BASE[1] + 4.8 * math.sin(2 * math.pi * i / 28), 0.05) for i in range(28)], hacia=ARRIBA, baldosa=3.0)
for i in range(28):
    a0, a1 = 2 * math.pi * i / 28, 2 * math.pi * (i + 1) / 28
    cara('EP', VERDE, [P(BASE[0] + r * math.cos(a_), BASE[1] + r * math.sin(a_), 0.08) for r, a_ in ((4.5, a0), (4.5, a1), (4.3, a1), (4.3, a0))], hacia=ARRIBA)

comprobar_paso(('E', 'EP', 'P', 'EV', 'GP'), z_lejos=-61.5)

# ==================================================================================
# 5. LO QUE SOLO SE VE EN EL VUELO: LA PUNTA, EL FARO, EL PUEBLO Y LA LOMA
# ==================================================================================
# El faro de hierro de 1879: las columnas, los aros, la escalera y la linterna de ocho lados.
LX, LZ = 40.0, -40.0
yf = alto(LX, LZ)
torno('T', SILLAR, en(LX, LZ, yf - 0.8), [(4.6, 0.0), (4.6, 1.2), (4.2, 1.5)], lados=8, tapas=(False, True))
radio_f = lambda y: 3.1 - 1.9 * (y / 19.0)
for k in range(8):
    a0, a1 = math.pi / 4 * k, math.pi / 4 * (k + 1)
    pf = lambda a, y: P(LX + radio_f(y) * math.cos(a), LZ + radio_f(y) * math.sin(a), yf + 0.6 + y)
    barra('T', AMARILLO, pf(a0, 0), pf(a0, 19.0), 0.26)
    for y in (4.75, 9.5, 14.25, 19.0):
        barra('T', AMARILLO, pf(a0, y), pf(a1, y), 0.16)
        if k % 2: barra('T', AMARILLO, pf(a0, y - 4.75), pf(a1, y), 0.07); barra('T', AMARILLO, pf(a1, y - 4.75), pf(a0, y), 0.07)
torno('T', AMARILLO, en(LX, LZ, yf + 0.6), [(0.6, 0.0), (0.6, 19.0)], lados=8, tapas=(False, False))
torno('T', BLANCO, en(LX, LZ, yf + 19.6), [(2.2, 0.0), (2.2, 0.3), (1.2, 0.3), (1.2, 2.6), (1.5, 2.7), (1.0, 3.5), (0.3, 4.0), (0.0, 4.9)], lados=8, tapas=(True, False))
for x0, x1, z0, z1 in ((180, 1500, -1100, 1500), (-300, 180, 420, 1500)):
    n = 12
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        nor = lambda x: max(z0, -100.0 - 0.55 * max(0.0, x - 120.0)) if x0 >= 180 else z0
        cara('G', SOLAR, [P(a, z1, -0.02), P(b, z1, -0.02), P(b, nor(b), -0.02), P(a, nor(a), -0.02)], hacia=ARRIBA, baldosa=10.0)
for k in range(60):
    z = random.uniform(-90, 300); x = float(avenida(z))
    coche('T', [mt('v-blanco'), mt('v-gris'), mt('v-tela-1'), mt('v-tela-5'), mt('v-tela-3')], VIDRIO_C, x + random.choice((-4.6, -1.6, 1.6, 4.6)), z, math.atan2(float(avenida(z - 1) - avenida(z + 1)), 2.0) + random.gauss(0, 0.08), 0.03)
suelo_ok = lambda x, z: tierra(x, z) > 12 and x - float(avenida(z)) > 15
n_ed = barrio('T', CASITAS_T, (80, 420, -330, 330), PASEO, (TEJADO, TEJADO_V), 0.94, 0.08, 7.5, (10, 16), (9, 13), (3.6, 4.0, 4.0, 7.0, 7.4), 0.22, 0.3, suelo_ok, planta=3.6)
n_ed += barrio('T', CASITAS_T, (420, 1000, -600, 500), PASEO, (TEJADO, TEJADO_V), 0.9, 0.2, 16.0, (20, 32), (16, 24), (4.0, 7.0), 0.3, 0.2, lambda x, z: z > -80 - 0.55 * (x - 120))
print('CASAS', n_ed)
# La loma Isabel de Torres, detrás del pueblo, con su Cristo y las nubes bajas; y la cordillera.
cordillera('T', (LOMA, LOMA_R), [(-1500, 30), (-1100, 120), (-800, 210), (-560, 250), (-330, 400), (-160, 500), (-20, 540), (90, 520), (260, 430), (430, 330), (700, 250), (1000, 150), (1500, 40)], 1500.0, -330.0, 760.0, nx=190, nz=22, giro=-1.35, corte=0.8, espolon=0.55)
barra('T', BLANCO, P(1500.0, -330.0, 536.0), P(1500.0, -330.0, 572.0), 8.0); barra('T', BLANCO, P(1500.0, -352.0, 562.0), P(1500.0, -308.0, 562.0), 5.0)
pico = [(-2200, 60)]
while pico[-1][0] < 2200:
    pico.append((pico[-1][0] + random.uniform(120, 300), random.uniform(120, 220) if len(pico) % 2 else random.uniform(220, 380)))
cordillera('T', (MONTE_L,), pico, 2500.0, 300.0, 700.0, nx=110, nz=6, giro=-1.45, espolon=0.6)

cupula('CP', CIELO, 3300.0, 0.0, -80.0)

# ==================================================================================
# 6. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'P': ('luzS-pista', 'atlas', 'luzS'),
        'GP': ('luzG-paseo', 'planta', 'luzG'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-puertoplata', ['P', 'GP', 'EV', 'EP']), ('lugar-puertoplata-ciudad', ['G', 'T', 'CP'])],
    # Atardecer, como en Gizeh: sol muy naranja y fuerte, cielo flojo.
    sol_hacia=SOL, sol_color=(1.0, 0.56, 0.24), sol_fuerza=7.5, sol_ancho=4.0, cielo_fuerza=0.3, cielo_altura=6, cielo_giro=200,
    escala=0.72, satura=1.0, no_alumbran=('CP',), suaves=('monte-lejos', 'malecon-cerca', 'malecon-lejos'), fundir=True)
