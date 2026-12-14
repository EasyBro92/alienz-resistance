# Guadalajara: la plaza, delante de la catedral, a media tarde (10/10/2026).
#   blender -b -P herramientas/blender/lugar_guadalajara.py              (entero)
#   blender -b -P herramientas/blender/lugar_guadalajara.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_guadalajara.py -- --reusar  (retocar la luz)
#
# Sitio, entrada y hora elegidos por mí (Isidro, 10/10: «elige tú y sigue sin
# parar»). Se conserva el sitio de la misión —la plaza frente a la catedral—,
# ahora en Blender. Guadalajara son las dos agujas de azulejo amarillo de su
# catedral; los alienz SALEN DE LA CATEDRAL («aquí reparan lo que les rompemos»);
# a MEDIA TARDE, con luz dorada.
#
# Cómo está puesto:
#   · LA CATEDRAL VA A SU TAMAÑO (11/12: 65 m hasta la punta de las agujas y
#     48 de fachada). Fue a 0,2 para que cupiera entera jugando, el 20/10 a 0,44
#     y en la auditoría del 11/12 a su tamaño (Isidro: «intenta que sea idéntico
#     a la realidad»): jugando se ve la portada, entera en la llegada. Crece desde
#     el pie de la portada (`K_CAT`). La puerta, en proporción a la de verdad
#     (5,4 × 9,8 m: a la escala vieja medía 12 de ancho).
#   · Los alienz nacen dentro y salen por la puerta (2,4 m) en abanico (`abanico`).
#   · La plaza de cantera con naranjos, bancos y farolas; a la izquierda el
#     quiosco de hierro de la Plaza de Armas; la base alien en un ruedo a la derecha.
#   · Solo en el vuelo: el Sagrario, el Palacio de Gobierno, el Teatro Degollado
#     y la ciudad.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import *

SOL = (-0.36, 0.5, 0.79)                 # media tarde: a la espalda y algo a la izquierda
iniciar('guadalajara', 3928, eje=(0.0, -80.0), encendidas=0.0, reflejo=(0.26, 0.2, 0.14))

ZF = -76.0                               # la cara de la catedral
MF = 2.6                                 # media portada (entre torres)
MT = 1.15                                # media torre
XT = MF + MT                             # el eje de cada torre
H_CUERPO, H_TORRE = 5.4, 7.6
PUERTA, H_PUERTA = 0.55, 2.0
Y_ATRIO = 0.0
BASE = (12.6, -44.0)

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -9.2, 9.2, -61.6, 12.4
PRADOS = ((-28.0, -44.0, 13.0, 14.0), (-27.0, 12.0, 13.5, 15.0), (28.0, -14.0, 14.0, 17.0), (27.0, 26.0, 13.0, 14.0), (-26.0, 52.0, 13.0, 15.0), (24.0, 66.0, 12.0, 16.0), (-22.0, 96.0, 12.0, 15.0), (26.0, 108.0, 13.0, 16.0),
          (-40.0, -240.0, 16.0, 22.0), (42.0, -236.0, 17.0, 24.0), (-38.0, 138.0, 14.0, 12.0))
prado, prado_np = manchon(PRADOS, 0.3)
def plaza (p, calles=True):
    """La plaza en planta: damero de cantera rosa y gris, cenefas, rosetones, arriates y las calles.
    La misma función pinta la pista y lo de alrededor, así no hay raya entre una y otro."""
    mx, mz = p.mx, p.mz
    fino = p.kx > 8
    p.a = p.losas(1.2, 1.2, ((0.84, 0.75, 0.66), (0.8, 0.64, 0.56), (0.72, 0.68, 0.63)), 0.035 if fino else 0.1, 0.3)
    gris = p.foto('rock_tile_floor', 0x8c8884, 0.6)
    onda = np.abs((mz + 54 + 6 + 0.9 * np.sin(mx / 1.9)) % 12.0 - 6.0)                                          # cenefas onduladas, no rayas
    p.pinta(np.clip((0.34 - onda) * 9, 0, 1) * 0.85 * (np.abs(mx) < 15), gris)
    p.pinta(np.clip((0.12 - np.abs(onda - 0.62)) * 12, 0, 1) * 0.8 * (np.abs(mx) < 15), (0.72, 0.36, 0.26))
    for cz in (-42.0, -18.0, 6.0, 42.0, 90.0):                                                                  # los rosetones de piedra de bola
        r, an = np.hypot(mx, mz - cz), np.arctan2(mz - cz, mx)
        p.pinta((2.9 - r) * 9, gris * 0.95)
        p.pinta(np.clip((2.6 - r) * 9, 0, 1) * (np.cos(an * 8 + r * 1.6) > 0.15), (0.83, 0.72, 0.58) * (0.8 + 0.3 * p.nb(0.4))[..., None])
        p.pinta((0.7 - r) * 9, (0.7, 0.34, 0.24)); p.pinta((0.34 - r) * 9, (0.86, 0.66, 0.2))
    f = prado_np(mx, mz)
    p.pinta((f + 0.1) * 12, np.array((0.74, 0.62, 0.47), np.float32) * (0.75 + 0.4 * p.nb(1.0))[..., None])
    p.pinta((f + 0.02) * 22, p.foto('brown_mud_dry', 0x8a6a4a, 0.5))
    p.pinta((f - 0.03) * 12, p.hierba(0x84a64e, 0x9a9a50))
    for d, w in ((mz + 30 + 8 * np.sin(mx / 8.0), 1.0), (mz - 18 + 7 * np.sin(mx / 9.0 + 1), 1.1), (np.abs(mx) - 28 - 5 * np.sin(mz / 10.0), 0.9)):
        p.senda(d, w, p.foto('gravel_stones', 0xd2ac84, 0.5), 0.9, np.clip(f * 20, 0, 1))
    flor = np.clip((0.05 - np.abs(f - 0.14)) * 40, 0, 1) * np.clip((p.nb(3.5) - 0.48) * 9, 0, 1)
    p.pinta(flor * (p.nb(0.35) > 0.45), (0.86, 0.24, 0.3)); p.pinta(flor * (p.nb(0.4) > 0.62), (0.95, 0.7, 0.2))
    p.a *= (0.86 + 0.24 * p.nb(15, 11))[..., None]
    if calles:
        p.calzada(mx - calle_i(mz), 6.0); p.calzada(mx - calle_d(mz), 6.0)
        p.calzada(mz - 134 - 5 * np.sin(mx / 40.0), 6.0, False); p.calzada(mz + 206 - 6 * np.sin(mx / 50.0), 5.0, False)
calle_i, calle_d = lambda z: -54.0 + 3.0 * np.sin(z / 60.0), lambda z: 55.0 + 3.5 * np.sin(z / 70.0 + 1.0)
def tex_pista ():
    p = Plano(1024, 3072, PX0, PX1, PZ0, PZ1, 512)
    plaza(p, False)
    q = Huellas(p.a, PX0, PX1, PZ0, PZ1)
    gastar(q, ((4.2, -14.0, 1.4), (-4.6, -33.0, 1.5), (1.2, -52.0, 1.3)))
    for _ in range(4):                                                    # cempasúchil pisado
        x, z = random.uniform(-6.5, 6.5), random.uniform(PZ0, PZ1)
        for _ in range(60):
            q.tinta(random.gauss(x, 0.6), random.gauss(z, 1.0), random.uniform(0.05, 0.1), random.choice(((0.95, 0.55, 0.08), (0.95, 0.72, 0.12))), 0.85)
    return guardar('pista', np.clip(q.a, 0, 1), 88)

def tex_portada ():
    """La portada (5,2 × 5,4 m, entre las dos torres): la puerta de arco entre columnas
    pareadas, el relieve de encima, el reloj y el frontón."""
    W, Hh = 256, 256
    a = np.tile(foto('yellow_stone_wall', 128, 0xb9a488, 0.4), (2, 2, 1))
    fy = lambda y: int((1 - y / H_CUERPO) * Hh)
    fx = lambda x: int((x / (2 * MF) + 0.5) * W)
    yy, xx = np.mgrid[0:Hh, 0:W]
    arco = (((xx - W / 2) / (fx(PUERTA) - W / 2)) ** 2 + ((yy - fy(H_PUERTA - 1.0)) / (fy(H_PUERTA - 1.0) - fy(H_PUERTA + 0.3))) ** 2 < 1) & (yy <= fy(H_PUERTA - 1.0))
    a[arco] = (0.3, 0.24, 0.18)                                          # el tímpano del arco, en sombra (la puerta de verdad va debajo)
    for s in (-1, 1):
        for d in (1.5, 2.0):
            c = fx(s * d)
            a[fy(3.6):Hh, c - 6:c + 6] = np.clip(a[fy(3.6):Hh, c - 6:c + 6] * 1.14, 0, 1)
            a[fy(3.6):Hh, c + 6:c + 8] *= 0.66
    a[fy(3.8):fy(3.6)] = np.clip(a[fy(3.8):fy(3.6)] * 1.14, 0, 1); a[fy(3.6):fy(3.6) + 3] *= 0.66
    a[:6] = np.clip(a[:6] * 1.12, 0, 1); a[6:9] *= 0.66
    return guardar('portada-gdl', np.clip(a, 0, 1), 90)

def tex_torre ():
    """Una cara de torre (2,3 × 7,6 m): cantera, con la ventana alargada de cada cuerpo y sus cornisas."""
    W, Hh = 64, 256
    a = np.tile(foto('yellow_stone_wall', 64, 0xb9a488, 0.4), (4, 1, 1))
    yy, xx = np.mgrid[0:Hh, 0:W]
    for y0, y1 in ((150, 226), (56, 126)):
        v = ((np.abs(xx - 32) < 9) & (yy > y0 + 9) & (yy < y1)) | (((xx - 32) / 9.0) ** 2 + ((yy - y0 - 9) / 9.0) ** 2 < 1)
        a[v] = (0.14, 0.12, 0.12)
    for f in (136, 40, 0):
        a[f:f + 6] = np.clip(a[f:f + 6] * 1.14, 0, 1); a[f + 6:f + 9] *= 0.66
    return guardar('torre-gdl', np.clip(a, 0, 1), 90)

def tex_aguja ():
    """El azulejo de las agujas: amarillo con espigas azules."""
    n = 64
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    m = ((xx + np.abs((yy % 16) - 8) * 1.4) % 16) < 5
    a = np.where(m[..., None], np.array((0.14, 0.26, 0.56), np.float32), np.array((0.9, 0.7, 0.14), np.float32))
    a *= (0.9 + 0.2 * nube(n, n, 4, 4))[..., None]
    return guardar('aguja-gdl', np.clip(a, 0, 1), 90)

PISTA = material('pista', tex_pista(), rug=0.9)
LOSA = material('losa', de_polyhaven('concrete_floor_worn_001', 512, 0xd2c0ac, 0.5), rug=0.9)
PORTADA = material('portada-gdl', tex_portada(), rug=0.9)
TORRE = material('torre-gdl', tex_torre(), rug=0.9)
AGUJA = material('aguja-gdl', tex_aguja(), rug=0.5)
CANTERA = material('cantera', de_polyhaven('yellow_stone_wall', 512, 0xb9a488, 0.4), rug=0.95)
CESPED = material('cesped', de_polyhaven('leafy_grass', 512, 0x86a458, 0.5), rug=1.0)
CALZADA = material('calzada', tex_calzada(), rug=0.95)
SOLAR = material('solar', de_polyhaven('pavement_02', 512, 0xb0a696, 0.6), rug=0.9)
AZOTEA = material('azotea', tex_azotea((0.6, 0.54, 0.46)))
# OJO: los colores lisos van en LINEAL.
PIEDRA = material('piedra', color=(0.44, 0.36, 0.26), rug=0.9)
ORO = material('oro', color=(0.7, 0.45, 0.1), rug=0.3)
HIERRO = material('hierro-verde', color=(0.03, 0.08, 0.06), rug=0.6)
NEGRO = material('negro', color=(0.008, 0.01, 0.01))
FAROL = material('farol', color=(0.9, 0.86, 0.72), rug=0.3)
NARANJA = material('naranja', color=(0.9, 0.36, 0.03), rug=0.6)
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
BRILLO_HONDO = material('brillo-hondo', color=(0.06, 0.42, 0.18), emite=1.0)
HOJAS = [material(f'hojas-{i}', color=c, rug=1.0) for i, c in enumerate([(0.04, 0.12, 0.04), (0.06, 0.15, 0.05)])]
TRONCO = material('tronco', color=(0.1, 0.07, 0.05))
MONTE_L = material('monte-lejos', color=(0.34, 0.34, 0.4), rug=1.0)
MONTE_V = material('monte-lejos-verde', color=(0.24, 0.3, 0.3), rug=1.0)
TEJA_G = material('teja-gdl', de_polyhaven('ceramic_roof_01', 512, 0xb0623f, 0.5), rug=1.0)
TORRES = [material('t-oficina-0', tex_oficina('gdl-of', (0.8, 0.74, 0.66), (0.2, 0.28, 0.34))), material('t-vidrio-0', tex_vidrio('gdl-0', (0.46, 0.54, 0.6)))]
FACHADAS = [material(f'f-gdl-{i}', tex_postigos(f'gdl-{i}', b, p)) for i, (b, p) in enumerate(
    [((0.86, 0.76, 0.6), (0.3, 0.2, 0.14)), ((0.8, 0.6, 0.46), (0.3, 0.26, 0.2)), ((0.9, 0.86, 0.76), (0.2, 0.3, 0.26)), ((0.84, 0.72, 0.5), (0.36, 0.2, 0.14))])]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.94, 0.86, 0.72)), (0.07, (0.84, 0.86, 0.86)), (0.25, (0.56, 0.72, 0.9)), (0.6, (0.32, 0.52, 0.86)), (1.0, (0.18, 0.38, 0.78))],
    (SOL[0], SOL[2]), 0.3, (0.5, 0.36, 0.16), ((1.0, 0.94, 0.82), (0.86, 0.86, 0.9)), cuanta_nube=0.2), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. LA PLAZA (14/12: arriates con loma, laureles, calesas y portales alrededor)
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-90, 90), (-200, 96))
NX, NZ0, NZ1 = 46.0, -74.0, 62.0
cerca_p = Plano(1024, 1512, -NX, NX, NZ0, NZ1); plaza(cerca_p)
LX_, LZ0, LZ1 = 120.0, -330.0, 178.0
lejos_p = Plano(1024, 1792, -LX_, LX_, LZ0, LZ1, 64); plaza(lejos_p)
CERCA_M = material('plaza-cerca', cerca_p.guardar('plaza-cerca'), rug=1.0)
LEJOS_M = material('plaza-lejos', lejos_p.guardar('plaza-lejos'), rug=1.0)
def alto (x, z):
    if abs(x) < 11 or abs(x) > 45 or not NZ0 + 1 < z < NZ1 - 1 or math.hypot(x - BASE[0], z - BASE[1]) < 6.2:
        return 0.0
    f = prado(x, z)
    return sm(0.0, 0.14, f) * 0.3 + sm(0.1, 0.5, f) * 1.3 * fbm(x / 10.0, z / 10.0)
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
for a, b, c, d in ((-NX, PX0, NZ0, NZ1), (PX1, NX, NZ0, NZ1), (PX0, PX1, NZ0, PZ0), (PX0, PX1, PZ1, NZ1)):
    suelo_grande('GN', CERCA_M, (a, b, c, d), cerca_p.zona, 1.9 if a != PX0 else 9.0, alto)
suave('GN', CERCA_M)
for a, b, c, d in ((-LX_, -NX, LZ0, LZ1), (NX, LX_, LZ0, LZ1), (-NX, NX, LZ0, NZ0), (-NX, NX, NZ1, LZ1)):
    suelo_grande('GN', LEJOS_M, (a, b, c, d), lejos_p.zona, 40.0)
QX, QZ = -19.0, -24.0
cabe = lambda x, z: math.hypot(x - BASE[0], z - BASE[1]) > 7.4 and math.hypot(x - QX, z - QZ) > 6.5 and abs(x) > 10.2 and not (abs(x) < 34 and -190 < z < -70)
for z in np.arange(4.0, -62.0, -17.6):
    for s in (-1, 1):
        if s > 0 and abs(z - BASE[1]) < 9.0:
            continue
        farol('EV', s * 9.3, float(z), 0.0, 4.8, 2, FAROL)
        banco('EV', s * 10.0, float(z) - 4.4, 0.0 if s > 0 else math.pi)
for s in (-1, 1):                                                                    # los naranjos, cada uno a lo suyo
    z = 9.0
    while z > -66.0:
        x = s * random.uniform(10.8, 13.4)
        if cabe(x, z):
            naranjo('EV', x, z, alto(x, z) - 0.05, random.uniform(0.85, 1.25))
        z -= random.uniform(4.6, 9.5)
LAUREL = [material(f'laurel-{i}', color=c, rug=1.0) for i, c in enumerate([(0.05, 0.13, 0.035), (0.075, 0.165, 0.045), (0.1, 0.19, 0.05)])]
bosquete(105, (-44, 44, -300, 170), lambda x, z: cabe(x, z) and abs(x) > 14 and prado(x, z) > 0.1, lambda x, z, c: copudo('EV' if c else 'T', x, z, alto(x, z), random.uniform(0.95, 1.5), 2 if c else 1, LAUREL), 0.36)
matorral(760, (-42, 42, -70, 60), cabe, alto, prado)
for _ in range(34):
    x, z = random.choice((-1, 1)) * random.uniform(14, 40), random.uniform(-62, 40)
    if prado(x, z) > 0.1 and cabe(x, z): agave('EV' if abs(x) < 18 else 'T', x, z, alto(x, z), random.uniform(0.6, 1.1))
calesa('EV', -11.2, -13.8, 0.5); calesa('EV', 11.4, -22.4, 2.8, 0.0, mt('v-tela-1')); calesa('T', -46.0, -30.0, 0.1); calesa('T', -46.4, -24.0, 0.05, 0.0, mt('v-tela-4'))
puesto('EV', 11.0, -32.4, math.pi, 0.0, mt('v-tela-3')); puesto('EV', -11.2, -52.0, 0.0, 0.0, mt('v-tela-0')); cajas('EV', -10.4, -48.6, 0.0, 4)
mesa('EV', 11.2, -8.8, 0.0, 3); mesa('EV', -11.0, -39.5, 0.0, 3, None, True); sombrilla('EV', 11.2, -8.8, 0.0, TELA(), (0.1, 0.05), mt('v-blanco'))
sacos('EV', -8.8, 2.0, 1.5); sacos('EV', 8.8, 1.4, 1.6); sacos('EV', -9.6, -33.0, 0.5)
escombro('EV', [CANTERA, PIEDRA], 10.8, -56.5, 1.6, 10); escombro('EV', [CANTERA, PIEDRA], -10.6, -62.0, 1.4, 9); coche_vivo('EV', 11.8, -64.5, -0.6, 0.0, quemado=True)
guirnalda('EV', P(-9.3, -13.6, 4.4), P(-14.8, -24.0, 5.0), 0.9, 12); guirnalda('EV', P(-9.3, -31.2, 4.4), P(-14.8, -24.0, 5.0), 0.9, 12)
# El quiosco de la Plaza de Armas, a la izquierda: hierro verde de París, con su tejadillo.
torno('P', CANTERA, en(QX, QZ), [(4.4, -0.5), (4.4, 1.0), (4.0, 1.0)], lados=8, u_rep=8, v_m=1.5, tapas=(False, True))
for i in range(8):
    a_ = 2 * math.pi * i / 8 + math.pi / 8
    a2 = a_ + 2 * math.pi / 8
    p_ = lambda a, y, r=3.6: P(QX + r * math.cos(a), QZ + r * math.sin(a), y)
    torno('EV', HIERRO, en(QX + 3.6 * math.cos(a_), QZ + 3.6 * math.sin(a_), 1.0), [(0.16, 0), (0.1, 0.4), (0.07, 0.6), (0.07, 2.6), (0.2, 3.2)], lados=6, tapas=(False, False))
    for y in (1.2, 1.9, 3.7):
        barra('EV', HIERRO, p_(a_, y), p_(a2, y), 0.07)
    for k in range(1, 7):
        t = k / 7
        mez = lambda y: p_(a_, y).lerp(p_(a2, y), t)
        barra('EV', HIERRO, mez(1.2), mez(1.9), 0.035); barra('EV', HIERRO, mez(3.7), mez(4.15 - 0.25 * abs(2 * t - 1)), 0.035)
torno('EV', HIERRO, en(QX, QZ, 4.2), [(4.5, -0.14), (4.5, 0.06), (3.2, 0.7), (1.6, 1.3), (1.2, 2.0), (0.9, 2.5), (0.0, 3.0)], lados=8, tapas=(True, False))
# El ruedo de la base alien.
torno('P', CANTERA, en(BASE[0], BASE[1]), [(5.2, -0.1), (5.2, 0.34), (4.8, 0.34), (4.8, 0.05)], lados=28, u_rep=10, v_m=1.5, tapas=(False, False))
RUEDO = material('ruedo', imagen_de(LOSA), rug=0.9)
cara('P', RUEDO, [P(BASE[0] + 4.8 * math.cos(2 * math.pi * i / 28), BASE[1] + 4.8 * math.sin(2 * math.pi * i / 28), 0.05) for i in range(28)], hacia=ARRIBA, baldosa=3.0)
for i in range(28):
    a0, a1 = 2 * math.pi * i / 28, 2 * math.pi * (i + 1) / 28
    cara('EP', VERDE, [P(BASE[0] + r * math.cos(a_), BASE[1] + r * math.sin(a_), 0.08) for r, a_ in ((4.5, a0), (4.5, a1), (4.3, a1), (4.3, a0))], hacia=ARRIBA)

# ==================================================================================
# 3. LA CATEDRAL
# ==================================================================================
def cara_tex (mat, a_, b, y0, y1, u0, u1, v0, v1, hacia):
    cara('P', mat, [P(a_[0], a_[1], y0), P(b[0], b[1], y0), P(b[0], b[1], y1), P(a_[0], a_[1], y1)], uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], hacia=hacia)
u_de = lambda x: (x + MF) / (2 * MF)
K_CAT = 4.9                                                                         # de 0,2 a su tamaño
m_catedral = marca()
# La portada, en tres trozos: la puerta queda abierta de verdad.
cara_tex(PORTADA, (-MF, ZF), (-PUERTA, ZF), 0.0, H_CUERPO, 0.0, u_de(-PUERTA), 0.0, 1.0, V((0, -1, 0)))
cara_tex(PORTADA, (PUERTA, ZF), (MF, ZF), 0.0, H_CUERPO, u_de(PUERTA), 1.0, 0.0, 1.0, V((0, -1, 0)))
cara_tex(PORTADA, (-PUERTA, ZF), (PUERTA, ZF), H_PUERTA, H_CUERPO, u_de(-PUERTA), u_de(PUERTA), H_PUERTA / H_CUERPO, 1.0, V((0, -1, 0)))
extruido('P', CANTERA, en(0.0, ZF - 0.15), [(-MF, H_CUERPO), (MF, H_CUERPO), (0.0, H_CUERPO + 1.3)], 0.3, baldosa=2.0)     # el frontón
RELOJ = material('reloj', color=(0.78, 0.74, 0.62), rug=0.6)
cara('EP', NEGRO, [P(0.36 * math.cos(a_), ZF + 0.02, H_CUERPO + 0.42 + 0.36 * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 16, endpoint=False)], hacia=V((0, -1, 0)))   # el reloj: el aro
cara('EP', RELOJ, [P(0.3 * math.cos(a_), ZF + 0.03, H_CUERPO + 0.42 + 0.3 * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 16, endpoint=False)], hacia=V((0, -1, 0)))   # y la esfera clara (negra entera, a su tamaño, era un boquete)
barra('EP', NEGRO, P(0.0, ZF + 0.04, H_CUERPO + 0.42), P(0.0, ZF + 0.04, H_CUERPO + 0.66), 0.025)
barra('EP', NEGRO, P(0.0, ZF + 0.04, H_CUERPO + 0.42), P(0.16, ZF + 0.04, H_CUERPO + 0.42), 0.025)
# Las dos torres: el fuste cuadrado y, encima, la aguja de azulejo sobre su tambor.
for s in (-1, 1):
    x = s * XT
    for (ax, az), (bx, bz), h in (((x - MT, ZF + 0.3), (x + MT, ZF + 0.3), V((0, -1, 0))), ((x + MT, ZF + 0.3), (x + MT, ZF - 2.0), V((1, 0, 0))),
                                  ((x + MT, ZF - 2.0), (x - MT, ZF - 2.0), V((0, 1, 0))), ((x - MT, ZF - 2.0), (x - MT, ZF + 0.3), V((-1, 0, 0)))):
        cara_tex(TORRE, (ax, az), (bx, bz), 0.0, H_TORRE, 0.0, 1.0, 0.0, 1.0, h)
    zt = ZF - 0.85
    viga('P', CANTERA, x - MT - 0.15, x + MT + 0.15, zt - MT - 0.15, zt + MT + 0.15, H_TORRE, H_TORRE + 0.25, u_m=2.0, techo=CANTERA)
    torno('P', CANTERA, en(x, zt, H_TORRE + 0.25), [(0.95, 0.0), (0.95, 0.9), (1.05, 1.0)], lados=8, u_rep=4, v_m=2.0, tapas=(False, False))
    torno('P', AGUJA, en(x, zt, H_TORRE + 1.25), [(1.0, 0.0), (0.16, 3.6), (0.0, 3.9)], lados=8, u_rep=8, v_m=1.0, tapas=(False, False))
    barra('EV', ORO, P(x, zt, H_TORRE + 5.1), P(x, zt, H_TORRE + 5.6), 0.06)
    for dx, dz in ((MT, MT), (MT, -MT), (-MT, MT), (-MT, -MT)):                       # los pináculos de las esquinas
        torno('EV', PIEDRA, en(x + dx, zt + dz, H_TORRE + 0.25), [(0.16, 0.0), (0.0, 0.9)], lados=4, tapas=(False, False))
# La nave, detrás, y su cúpula de azulejo.
LARGO = 16.0
caja('P', CANTERA, -MF - 2 * MT + 0.1, MF + 2 * MT - 0.1, ZF - LARGO, ZF - 2.0, 0.0, H_CUERPO - 0.6, techo=PIEDRA, baldosa=2.4)
torno('P', CANTERA, en(0.0, ZF - LARGO + 3.4, H_CUERPO - 0.6), [(1.7, 0.0), (1.7, 0.9)], lados=10, u_rep=5, v_m=2.0, tapas=(False, False))
torno('P', AGUJA, en(0.0, ZF - LARGO + 3.4, H_CUERPO + 0.3), [(1.8, 0.0), (1.6, 0.8), (1.0, 1.5), (0.3, 1.9), (0.0, 2.0)], lados=12, u_rep=12, v_m=1.0, tapas=(False, False))
# Por dentro: a oscuras. (El paño del fondo va DELANTE de la caja de la nave, que si no se veía clara por la puerta.)
cara('EP', NEGRO, [P(-PUERTA, ZF - 1.9, 0.0), P(PUERTA, ZF - 1.9, 0.0), P(PUERTA, ZF - 1.9, H_PUERTA), P(-PUERTA, ZF - 1.9, H_PUERTA)], hacia=V((0, -1, 0)))
for s in (-1, 1):
    cara('EP', NEGRO, [P(s * PUERTA, ZF, 0.0), P(s * PUERTA, ZF - 5.0, 0.0), P(s * PUERTA, ZF - 5.0, H_PUERTA), P(s * PUERTA, ZF, H_PUERTA)], hacia=V((-s, 0, 0)))
cara('EP', NEGRO, [P(-PUERTA, ZF - 5.0, 0.0), P(PUERTA, ZF - 5.0, 0.0), P(PUERTA, ZF - 5.0, H_PUERTA), P(-PUERTA, ZF - 5.0, H_PUERTA)], hacia=V((0, -1, 0)))
cara('EP', NEGRO, [P(-PUERTA, ZF, H_PUERTA), P(PUERTA, ZF, H_PUERTA), P(PUERTA, ZF - 5.0, H_PUERTA), P(-PUERTA, ZF - 5.0, H_PUERTA)], hacia=V((0, 0, -1)))
cara('EP', NEGRO, [P(-PUERTA, ZF, 0.01), P(PUERTA, ZF, 0.01), P(PUERTA, ZF - 5.0, 0.01), P(-PUERTA, ZF - 5.0, 0.01)], hacia=ARRIBA)
for _ in range(26):
    x, y = random.uniform(-PUERTA * 0.95, PUERTA * 0.95), random.triangular(0.02, H_PUERTA, 0.1)
    r = random.uniform(0.012, 0.045)
    cara('EP', VERDE, [P(x + r * math.cos(a_), ZF - 1.86, y + r * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 7, endpoint=False)], hacia=V((0, -1, 0)))
# 14/12: el relieve de la portada. Columnas pareadas, cornisas, hornacinas con su santo, las puertas de los lados,
# contrafuertes de la nave y las ventanas (a la escala pequeña: crece luego con todo).
def col (x, y0, y1, r, z=0.14):
    torno('EV', PIEDRA, en(x, ZF + z, y0), [(r * 1.4, 0), (r * 1.4, 0.06), (r, 0.1), (r * 0.86, y1 - y0 - 0.14), (r * 1.4, y1 - y0 - 0.04), (r * 1.4, y1 - y0)], lados=10, tapas=(False, False))
for s in (-1, 1):
    for x in (0.92, 1.2):
        col(s * x, 0.12, 2.5, 0.085)
    viga('P', CANTERA, min(s * 0.78, s * 1.36), max(s * 0.78, s * 1.36), ZF, ZF + 0.28, 0.0, 0.12, u_m=1.0, techo=CANTERA)
    for x in (2.36,):
        col(s * x, 0.0, 3.5, 0.1)
    cara('EP', NEGRO, [P(s * 1.82 + a, ZF + 0.02, b) for a, b in ((-0.2, 0), (0.2, 0), (0.2, 1.15), (0.1, 1.32), (-0.1, 1.32), (-0.2, 1.15))], hacia=V((0, -1, 0)))       # la puerta del lado
    for a, b, c, d in ((-0.3, 0, -0.22, 1.4), (0.22, 0, 0.3, 1.4), (-0.3, 1.4, 0.3, 1.5)):
        viga('P', CANTERA, s * 1.82 + a, s * 1.82 + c, ZF, ZF + 0.08, b, d, u_m=1.0, techo=CANTERA)
    cara('EP', NEGRO, [P(s * 1.82 + 0.16 * math.cos(a_), ZF + 0.02, 2.45 + 0.24 * math.sin(a_)) for a_ in np.linspace(0, 6.283, 12, endpoint=False)], hacia=V((0, -1, 0)))
    elipsoide('EV', PIEDRA, en(s * 1.06, ZF + 0.16, 2.98), (0.08, 0.08, 0.22), 2); elipsoide('EV', PIEDRA, en(s * 1.06, ZF + 0.16, 3.24), (0.05, 0.05, 0.06), 2)                # los santos
    for k in range(5):
        z = ZF - 3.2 - k * 2.5
        x = s * (MF + 2 * MT - 0.1)
        viga('P', CANTERA, min(x, x + s * 0.3), max(x, x + s * 0.3), z - 0.2, z + 0.2, 0.0, H_CUERPO - 0.9, u_m=2.0, techo=CANTERA)
    xt = s * XT
    for y in (2.35, 4.9, 7.5):                                                          # las cornisas de las torres
        viga('P', CANTERA, xt - MT - 0.12, xt + MT + 0.12, ZF - 2.1, ZF + 0.42, y, y + 0.12, u_m=2.0, techo=CANTERA)
    for dx in (-1, 1):
        col(xt + dx * (MT - 0.14), 0.0, 7.5, 0.1, 0.32)
viga('P', CANTERA, -MF, MF, ZF, ZF + 0.3, 3.55, 3.72, u_m=2.0, techo=CANTERA); viga('P', CANTERA, -1.45, 1.45, ZF, ZF + 0.34, 2.5, 2.64, u_m=2.0, techo=CANTERA)
# El relieve de la Asunción: el marco, la Virgen en su nube y los ángeles.
for a, b, c, d in ((-0.95, 3.82, 0.95, 3.9), (-0.95, 5.0, 0.95, 5.08), (-0.95, 3.9, -0.85, 5.0), (0.85, 3.9, 0.95, 5.0)):
    viga('P', CANTERA, a, c, ZF, ZF + 0.12, b, d, u_m=1.0, techo=CANTERA)
for x, y, rx, ry in ((0, 4.45, 0.13, 0.3), (0, 4.82, 0.075, 0.085), (-0.24, 4.1, 0.2, 0.1), (0.24, 4.1, 0.2, 0.1), (0, 4.05, 0.24, 0.1), (-0.52, 4.42, 0.09, 0.15), (-0.52, 4.62, 0.055, 0.055), (0.52, 4.42, 0.09, 0.15), (0.52, 4.62, 0.055, 0.055), (-0.64, 4.5, 0.12, 0.07), (0.64, 4.5, 0.12, 0.07)):
    elipsoide('EV', PIEDRA, en(x, ZF + 0.03, y), (rx, 0.09, ry), 2)
extruido('P', CANTERA, en(0.0, ZF + 0.1), [(-0.85, 2.64), (0.85, 2.64), (0.55, 2.95), (0.0, 3.12), (-0.55, 2.95)], 0.16, baldosa=1.0)
crecer(m_catedral, (0.0, ZF), K_CAT)
for k in range(5):                                                                   # las raíces de resina, DESPUÉS de crecer (crecidas eran vigas de 30 m)
    x = -2.4 + k * 1.2
    barra('EV', RESINA, P(x, ZF - 0.6, 0.05), P(x * 1.6 + random.uniform(-0.3, 0.3), ZF + random.uniform(3.0, 7.0), 0.04), 0.2)
# La reja del atrio, a los lados de la entrada (desde las torres ya crecidas).
REJA_X0 = (XT + MT) * K_CAT + 0.6
for s in (-1, 1):
    for x in np.arange(REJA_X0, REJA_X0 + 7.0, 1.0):
        barra('EV', HIERRO, P(s * float(x), ZF + 2.4, 0.0), P(s * float(x), ZF + 2.4, 1.3), 0.06)
    barra('EV', HIERRO, P(s * REJA_X0, ZF + 2.4, 1.2), P(s * (REJA_X0 + 7.0), ZF + 2.4, 1.2), 0.07)
print('CATEDRAL', round((H_TORRE + 5.6) * K_CAT, 1), 'm; puerta de', round(2 * PUERTA * K_CAT, 1))

comprobar_paso(('E', 'EP', 'P', 'EV', 'GN'), z_lejos=-66.0)

# ==================================================================================
# 4. LO QUE SOLO SE VE EN EL VUELO (a la escala de la catedral, y la ciudad)
# ==================================================================================
m_sagrario = marca()                                                                     # a la escala de la catedral (20/10)
caja('T', CANTERA, MF + 2 * MT + 0.4, 12.0, ZF - 10.0, ZF - 1.0, 0.0, 4.4, techo=PIEDRA, baldosa=2.4)
torno('T', AGUJA, en(8.4, ZF - 5.6, 4.4), [(2.0, 0.0), (2.0, 0.8), (1.5, 1.8), (0.5, 2.5), (0.0, 2.7)], lados=12, u_rep=12, v_m=1.0, tapas=(False, False))
crecer(m_sagrario, (0.0, ZF), K_CAT)
for z0, z1 in ((-58.0, -8.0), (0.0, 52.0), (62.0, 118.0)):                                             # los portales, a los dos lados
    portales('T', CANTERA, random.choice(FACHADAS), -66.0, z0, z1, 1, techo=AZOTEA)
    portales('T', CANTERA, random.choice(FACHADAS), 68.0, z0, z1, -1, techo=AZOTEA)
caja('T', CANTERA, -32.0, 32.0, ZF - 260.0, ZF - 214.0, 0.0, 24.0, techo=AZOTEA, baldosa=2.4)            # el Teatro Degollado, detrás de la nave
for x in np.arange(-26.0, 26.1, 4.0):
    barra('T', PIEDRA, P(float(x), ZF - 211.0, 0.0), P(float(x), ZF - 211.0, 18.0), 1.6)
extruido('T', CANTERA, en(0.0, ZF - 211.5), [(-28.0, 18.0), (28.0, 18.0), (28.0, 19.6), (0.0, 26.0), (-28.0, 19.6)], 3.0, baldosa=4.0)
for x0, x1, z0, z1 in ((-1500, -LX_, -1500, 1500), (LX_, 1500, -1500, 1500), (-LX_, LX_, -1500, LZ0), (-LX_, LX_, LZ1, 1500)):
    suelo('G', SOLAR, x0, x1, z0, z1, 0.0, 8.0)
for k in range(52):
    z = random.uniform(-200, 150); v = random.choice((calle_i, calle_d))
    coche('T', [mt('v-blanco'), mt('v-gris'), mt('v-tela-1'), mt('v-tela-5'), mt('v-tela-3')], mt('v-hueco'), float(v(z)) + random.choice((-4.4, -1.4, 1.4, 4.4)), z, math.atan2(float(v(z - 1) - v(z + 1)), 2.0) + random.gauss(0, 0.08), 0.02)
fuera = lambda x, z: not (abs(x) < 74 and -345 < z < 190) or (74 > abs(x) > 66 and z < -70)
kw = dict(arboles=0.28)
n_ed = barrio('T', FACHADAS, (-330, -84, -330, 260), AZOTEA, (TEJA_G,), 0.4, 0.04, 8.0, (10, 18), (10, 15), (6, 8, 8, 11, 14), 0.14, 0.28, fuera)
n_ed += barrio('T', FACHADAS, (84, 330, -330, 260), AZOTEA, (TEJA_G,), 0.4, -0.05, 8.0, (10, 18), (10, 15), (6, 8, 8, 11, 14), 0.14, 0.28, fuera)
n_ed += barrio('T', FACHADAS, (-420, 420, -640, -350), AZOTEA, (TEJA_G,), 0.3, 0.08, 9.0, (13, 24), (12, 18), (8, 11, 14, 17), 0.16, 0.2)
n_ed += barrio('T', FACHADAS, (-900, 900, -1100, -650), AZOTEA, (), 0, 0.2, 18.0, (28, 46), (20, 30), (8, 11, 17), 0.3, 0.0)
print('EDIFICIOS', n_ed)
for x, z, w, h, red in ((-210, -420, 26, 70, 0.0), (190, -470, 28, 96, 0.6), (270, -380, 24, 58, 0.0), (-320, -520, 30, 110, 0.0), (90, -560, 26, 64, 1.0), (-110, -590, 28, 84, 0.0), (340, -600, 30, 124, 0.3)):
    torre('T', random.choice(TORRES), x, z, w, w * 0.8, random.choice(([(0, 1), (h, 1)], [(0, 1), (h * 0.7, 1), (h * 0.7, 0.75), (h, 0.75)])), random.uniform(-0.4, 0.4), 0.0, AZOTEA, red, 14.0)
def lomas (a):
    pico = [(-2400, 40)]
    while pico[-1][0] < 2400:
        pico.append((pico[-1][0] + random.uniform(120, 300), random.uniform(60, 130) if len(pico) % 2 else random.uniform(130, a)))
    return pico
cordillera('T', (MONTE_V, MONTE_L), lomas(260), 0.0, -2200.0, 600.0, nx=120, nz=7, corte=0.6, espolon=0.6)
cordillera('T', (MONTE_V, MONTE_L), lomas(220), -2300.0, 0.0, 600.0, nx=70, nz=6, giro=1.4, corte=0.6); cordillera('T', (MONTE_V, MONTE_L), lomas(220), 2300.0, 0.0, 600.0, nx=70, nz=6, giro=-1.4, corte=0.6)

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
    exportes=[('lugar-guadalajara', ['P', 'GN', 'EV', 'EP']), ('lugar-guadalajara-ciudad', ['G', 'T', 'CP'])],
    # Media tarde: el sol de día, pero más dorado y algo más bajo.
    sol_hacia=SOL, sol_color=(1.0, 0.8, 0.56), sol_fuerza=7.0, cielo_fuerza=0.13, cielo_altura=30, cielo_giro=160,
    escala=0.66, satura=0.9, no_alumbran=('CP',), suaves=('monte-lejos', 'monte-lejos-verde'), fundir=True)
