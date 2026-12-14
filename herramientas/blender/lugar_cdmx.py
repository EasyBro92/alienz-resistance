# Ciudad de México: el Paseo de la Reforma, con el Ángel, en primavera (10/10/2026).
#   blender -b -P herramientas/blender/lugar_cdmx.py              (entero)
#   blender -b -P herramientas/blender/lugar_cdmx.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_cdmx.py -- --reusar  (retocar la luz)
#
# Sitio, entrada y hora elegidos por mí (Isidro, 10/10: «elige tú y sigue sin
# parar»). Se conserva el sitio de la misión —Reforma y la glorieta del Ángel—,
# ahora en Blender; LA MADRE y los suyos, EN NAVE; DE DÍA, con las jacarandas en
# flor, que es cuando la ciudad se pone morada.
#
# Cómo está puesto. Se mira avenida arriba:
#   · EL ÁNGEL VA A SU TAMAÑO (11/12: 45 m, la columna entera con su Victoria
#     dorada), en su glorieta, al fondo y en el eje. Fue a 0,28, el 20/10 a 0,56
#     y en la auditoría del 11/12 a su tamaño (Isidro: «intenta que sea idéntico
#     a la realidad»): la columna, la escalinata y los bronces crecen desde el
#     centro de la glorieta (`K_ANG`); la Victoria, aparte. La glorieta, más
#     grande y seis metros más atrás para que su bordillo no pise el paso;
#   · la calzada de Reforma, con su camellón; a los lados, las jacarandas, las
#     bancas de piedra, las farolas y las estatuas de los próceres;
#   · la base alien, en un ruedo a la derecha;
#   · solo en el vuelo: las torres de Reforma (lejos) y el bosque de Chapultepec.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import *

SOL = (-0.4, 0.74, 0.54)                 # mediodía de primavera: alto, algo a la izquierda y a la espalda
iniciar('cdmx', 4029, eje=(0.0, -80.0), encendidas=0.0, reflejo=(0.1, 0.12, 0.18))

ZA = -90.0                               # el Ángel
R_GLORIETA = 20.0
BASE = (12.6, -44.0)

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -9.2, 9.2, -61.6, 12.4
PW, PH_ = 1024, 3072
def tex_pista ():
    """La calzada de Reforma: asfalto con sus rayas gastadas, la ciclovía verde, parches, grietas
    selladas y lo morado de las jacarandas, en corros y arrastrado por el viento."""
    q = Huellas(np.zeros((PH_, PW, 3), np.float32), PX0, PX1, PZ0, PZ1)
    mx, mz = q.malla()
    a = desgaste(tejar(foto('asphalt_02', 512, 0x96938f, 0.6), PH_, PW), 0.26)
    roda = np.exp(-((np.abs((mx + 9.0) % 3.6 - 1.8) - 0.8) / 0.36) ** 2)
    a *= (1 - 0.12 * roda)[..., None]
    gasta = np.clip((nube(PH_, PW, 90, 26) - 0.18) * 1.7, 0.1, 0.95)
    def pinta (m, color):
        nonlocal a
        m = np.clip(m, 0, 1)[..., None]
        a = a * (1 - m) + np.array(color, np.float32) * m
    pinta(np.clip((np.abs(mx) - 7.9) * 30, 0, 1) * (0.5 + 0.3 * gasta), (0.16, 0.42, 0.26))
    for x in (-5.4, -1.8, 1.8, 5.4):
        pinta(np.clip((0.075 - np.abs(mx - x)) * q.kx, 0, 1) * ((mz % 8.0) < 3.0) * gasta, (0.86, 0.86, 0.82))
    for x in (-7.8, 7.8):
        pinta(np.clip((0.08 - np.abs(mx - x)) * q.kx, 0, 1) * gasta, (0.86, 0.86, 0.82))
    for x in (-8.5, 8.5):                                                                # la bicicleta pintada en la ciclovía
        for z in (-48.0, -28.0, -8.0):
            for dz in (-0.5, 0.5):
                pinta(np.clip((0.05 - np.abs(np.hypot(mx - x, mz - z - dz) - 0.3)) * q.kx, 0, 1) * 0.85, (0.9, 0.9, 0.86))
            pinta(np.clip((0.04 - np.abs(mx - x - 0.25 * (np.abs(mz - z) - 0.5))) * q.kx, 0, 1) * (np.abs(mz - z) < 0.5) * 0.85, (0.9, 0.9, 0.86))
    q.a = a
    for x, z, w, h in ((-3.6, -10.0, 2.4, 4.0), (3.8, -25.0, 2.2, 3.4), (-0.4, -44.0, 2.8, 3.0), (5.6, -56.0, 2.2, 4.0)):
        t, u, v = q.trozo(x, z, 4.5)
        m = (np.clip((w / 2 - np.abs(u)) * 14, 0, 1) * np.clip((h / 2 - np.abs(v)) * 14, 0, 1))[..., None]
        a[t] *= 1 - 0.18 * m
    for _ in range(24):
        q.grieta(random.uniform(-7, 7), random.uniform(PZ0, PZ1), random.choice((1.57, 0.2, 3.0)) + random.uniform(-0.6, 0.6), random.uniform(1.5, 6.0), 0.42, 0.03)
    for x, z, r_ in ((-4.2, -14.0, 1.4), (4.6, -33.0, 1.5), (-1.2, -52.0, 1.3)):
        q.quemado(x, z, r_)
    for x, z in ((2.2, -18.0), (-6.4, -38.0)):                                            # dos tapas de registro
        q.tinta(x, z, 0.5, (0.22, 0.22, 0.23), 0.95); q.tinta(x, z, 0.34, (0.34, 0.33, 0.32), 0.6)
    q.rastro(10, -6, 6)
    lila = ((0.58, 0.36, 0.76), (0.5, 0.28, 0.68), (0.68, 0.48, 0.84))
    q.motas(2600, lila, 5.4, 9.2); q.motas(2600, lila, -9.2, -5.4); q.motas(900, lila)
    for _ in range(9):                                                                   # montones que junta el aire
        x, z = random.choice((-1, 1)) * random.uniform(4.5, 8.4), random.uniform(PZ0, PZ1)
        for _ in range(170):
            q.tinta(random.gauss(x, 0.5), random.gauss(z, 1.3), random.uniform(0.04, 0.09), random.choice(lila), 0.85)
    return guardar('pista', np.clip(q.a, 0, 1), 88)

PISTA = material('pista', tex_pista(), rug=0.95)
ASFALTO = material('asfalto', de_polyhaven('asphalt_02', 512, 0x8e8c8a, 0.6), rug=0.95)
BANQUETA = material('banqueta', de_polyhaven('pavement_02', 512, 0xb8b0a2, 0.5), rug=0.9)
CANTERA = material('cantera', de_polyhaven('yellow_stone_wall', 512, 0xc4b8a0, 0.4), rug=0.95)
MARMOL = material('marmol', de_polyhaven('marble_01', 512, 0xe2dccf, 0.3), rug=0.6)
CESPED = material('cesped', de_polyhaven('leafy_grass', 512, 0x7fa256, 0.5), rug=1.0)
SOLAR = material('solar', de_polyhaven('pavement_02', 512, 0xa59c8c, 0.6), rug=0.9)
AZOTEA = material('azotea', tex_azotea((0.5, 0.5, 0.5)))
# OJO: los colores lisos van en LINEAL.
ORO = material('oro', color=(0.86, 0.56, 0.1), rug=0.25)
BRONCE = material('bronce', color=(0.05, 0.08, 0.06), rug=0.5)
BORDILLO = material('bordillo', color=(0.42, 0.4, 0.37), rug=0.9)
PIEDRA = material('piedra', color=(0.5, 0.46, 0.38), rug=0.9)
FUNDICION = material('fundicion', color=(0.03, 0.035, 0.03), rug=0.6)
FAROL = material('farol', color=(0.9, 0.86, 0.72), rug=0.3)
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
JACARANDA = [material(f'jacaranda-{i}', color=c, rug=1.0) for i, c in enumerate([(0.4, 0.22, 0.66), (0.5, 0.3, 0.74), (0.34, 0.17, 0.56), (0.58, 0.38, 0.8)])]
HOJAS = [material(f'hojas-{i}', color=c, rug=1.0) for i, c in enumerate([(0.05, 0.13, 0.04), (0.07, 0.16, 0.05)])]
TRONCO = material('tronco', color=(0.08, 0.06, 0.05))
CHAPAS = [material(f'chapa-{i}', color=c, rug=0.35) for i, c in enumerate([(0.7, 0.7, 0.7), (0.02, 0.02, 0.022), (0.5, 0.05, 0.3), (0.3, 0.03, 0.03), (0.6, 0.6, 0.55)])]   # el rosa es el de los taxis
VIDRIO = material('vidrio', color=(0.03, 0.04, 0.05), rug=0.2)
MONTE_L = material('monte-lejos', color=(0.4, 0.42, 0.5), rug=1.0)
FACHADAS = [material(f'f-cdmx-{i}', tex_crema(f'cdmx-{i}', c, balcon=0.3)) for i, c in enumerate([(0.82, 0.78, 0.7), (0.76, 0.74, 0.72), (0.84, 0.74, 0.6)])]
TORRES = [material('t-vidrio-0', tex_vidrio('cdmx-0', (0.26, 0.36, 0.44))), material('t-vidrio-1', tex_vidrio('cdmx-1', (0.2, 0.3, 0.34))), material('t-oficina-0', tex_oficina('cdmx-of', (0.6, 0.58, 0.54), (0.16, 0.22, 0.28)))]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.86, 0.86, 0.84)), (0.07, (0.76, 0.82, 0.9)), (0.25, (0.5, 0.68, 0.9)), (0.6, (0.28, 0.5, 0.86)), (1.0, (0.16, 0.36, 0.78))],
    (SOL[0], SOL[2]), 0.5, (0.3, 0.25, 0.15), ((1.0, 1.0, 1.0), (0.92, 0.94, 0.98)), cuanta_nube=0.2), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. LA AVENIDA (rehecha el 14/12: camellones con jardín, laterales con tráfico, torres)
# ==================================================================================
# De dentro a fuera, como Reforma: los carriles centrales (hasta 9,2), el camellón arbolado
# (9,2 a 16), la lateral (16 a 23,5), la banqueta (hasta 31) y, pegadas, las torres.
config_suelo(-1500, 1500, -1500, 1500, (-90, 90), (-200, 96))
CAM0, CAM1, LAT1, BANQ1 = 9.2, 16.0, 23.5, 31.0
AX0, AX1, AZ0, AZ1 = -64.0, 64.0, -360.0, 150.0
def tex_avenida ():
    """La avenida entera en planta: asfaltos, camellones de tierra y césped, la rotonda y las banquetas."""
    W, Hh = 1024, 4096
    q = Huellas(np.zeros((Hh, W, 3), np.float32), AX0, AX1, AZ0, AZ1)
    mx, mz = q.malla()
    ax = np.abs(mx)
    asf = tejar(foto('asphalt_02', 256, 0x8e8c8a, 0.6), Hh, W) * (0.8 + 0.36 * nube(Hh, W, 90, 22))[..., None]
    losa = ajedrez_suelo(Hh, W, q.kx, q.kz, [(0.68, 0.62, 0.56), (0.58, 0.5, 0.46), (0.5, 0.48, 0.46)], 0.1, 1.5, 1.5, 0.3)
    verde = a_manchas(tejar(foto('leafy_grass', 128, 0x7fa256, 0.7), Hh, W), tejar(foto('dry_ground_rocks', 128, 0x9a7f5c, 0.6), Hh, W), 120, 30)
    borde = 0.9 * (nube(Hh, W, 130, 30) - 0.5)
    a = losa
    def pon_ (m, t):
        nonlocal a
        m = np.clip(m, 0, 1)[..., None]
        a = a * (1 - m) + t * m
    d = np.hypot(mx, mz - ZA)
    transversal = np.abs(mz + 0.18 * mx - 44.0) < 6.5                                     # una calle que cruza, a la espalda
    pon_((ax < CAM0) * 1.0, asf); pon_(((ax > CAM1) & (ax < LAT1)) * 1.0, asf)
    pon_(((ax > CAM0 + 0.9 + borde) & (ax < CAM1 - 0.9 + borde)) * 1.0, verde)
    pon_((R_GLORIETA + 13.0 - d) * 2, asf); pon_(transversal * 1.0, asf)
    blanca = np.array((0.86, 0.86, 0.82), np.float32)
    gasta = np.clip(nube(Hh, W, 400, 90) * 1.5, 0.25, 0.95)
    fuera = (d > R_GLORIETA + 13.0) & ~transversal
    for x in (-5.4, -1.8, 1.8, 5.4, -19.7, 19.7):
        pon_((np.abs(mx - x) < 0.09) * ((mz % 8.0) < 3.0) * fuera * gasta, blanca)
    for x in (-7.8, 7.8):
        pon_((np.abs(mx - x) < 0.1) * fuera * gasta, blanca)
    pon_(((ax > 7.9) & (ax < CAM0)) * fuera * 0.55, np.array((0.16, 0.42, 0.26), np.float32))
    ang = np.arctan2(mz - ZA, mx)
    pon_((np.abs(d - R_GLORIETA - 6.0) < 0.1) * ((ang * 14 % 1.0) < 0.5) * gasta, blanca)
    for z in (35.5, 52.5, ZA + 36.0, ZA - 36.0):                                           # los pasos de cebra
        pon_((np.abs(mz + (0.18 * mx if z > 0 else 0) - z) < 1.6) * ((mx % 1.2) < 0.6) * ((ax < CAM0) | ((ax > CAM1) & (ax < LAT1))) * gasta, blanca)
    cae = E.rng.random((Hh, W)) < 0.16 * np.clip(1 - np.abs(ax - 13.0) / 9.0, 0, 1) * np.clip((nube(Hh, W, 150, 34) - 0.35) * 3, 0, 1)
    a[cae] = np.array((0.58, 0.36, 0.76), np.float32)                                    # lo morado que sueltan las jacarandas
    q.a = a
    for _ in range(30):
        q.mancha(random.uniform(-23, 23), random.uniform(AZ0, AZ1), random.uniform(0.8, 2.6), random.uniform(0.6, 0.85), random.uniform(0.5, 1.2))
    return guardar('avenida', np.clip(q.a, 0, 1), 84)
AVENIDA = material('avenida', tex_avenida(), rug=0.95)
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
uv_a = lambda x, z: ((x - AX0) / (AX1 - AX0), 1 - (z - AZ0) / (AZ1 - AZ0))
def abombado (x, z):                                                                     # el camellón, con la tierra algo subida y desigual
    o = abs(x)
    return 0.16 + 0.3 * vn(x / 2.5, z / 4.0) * sm(0, 1.4, min(o - CAM0, CAM1 - o)) if CAM0 < o < CAM1 and en_camellon(z) else 0.0
def en_camellon (z):
    return not (ZA - 34 < z < ZA + 34) and not (35.0 < z < 53.0)
zs = [AZ0] + [float(z) for z in np.arange(-330.0, -125.0, 12.0)] + [-124.0, -100.0, -78.0, PZ0] + [float(z) for z in np.arange(-56.0, 12.0, 4.0)] + [PZ1, 24.0, 35.0, 53.0, 70.0, 90.0, 110.0, 130.0, AZ1]
xs = [AX0, -BANQ1, -LAT1, -CAM1, -14.5, -12.5, -10.7, -CAM0, CAM0, 10.7, 12.5, 14.5, CAM1, LAT1, BANQ1, AX1]
for z0, z1 in zip(zs, zs[1:]):
    for x0, x1 in zip(xs, xs[1:]):
        if x0 == -CAM0 and z0 >= PZ0 and z1 <= PZ1:
            continue
        hondo = lambda x, z: (abombado(x, z) if (CAM0 < abs(x) < CAM1) else (0.16 if abs((x0 + x1) / 2) in () else 0.0))
        e = [(x0, z1), (x1, z1), (x1, z0), (x0, z0)]
        cara('GN', AVENIDA, [P(a, b, hondo(a, b)) for a, b in e], uvs=[uv_a(a, b) for a, b in e], hacia=ARRIBA)
def bordillo (x, z0, z1, n_):
    z = z0
    while z < z1 - 0.1:
        z2 = min(z1, z + 3.0)
        if random.random() > 0.05:                                                       # alguno arrancado
            viga('EV', BORDILLO, x - 0.17, x + 0.17, z + 0.03, z2 - 0.03, -0.1, 0.24, u_m=2.0, techo=BORDILLO)
        z = z2
for s in (-1, 1):
    for x in (CAM0 + 0.35, CAM1 - 0.1, LAT1 + 0.1):
        for z0, z1 in ((-66.0, 35.0), (53.0, 120.0)) if x < CAM1 - 0.2 else ((ZA + 36.0, 35.0), (53.0, 120.0)):
            if s > 0 and x < CAM1 - 0.2 and z0 < 0:
                bordillo(s * x, z0, BASE[1] - 5.6, s); bordillo(s * x, BASE[1] + 5.6, z1, s)
            else:
                bordillo(s * x, z0, z1, s)
def jacaranda (grupo, x, z, tam=1.0, y=0.2, fino=2):
    """La jacaranda en flor: tronco oscuro que se abre, y la copa morada, ancha y desigual."""
    copudo(grupo, x, z, y, tam, fino, JACARANDA, alto=3.0, ancho=1.15)
def procer (x, z, g='EV'):
    """La estatua de un prócer, en su pedestal de cantera."""
    torno('P' if g == 'EV' else 'T', CANTERA, en(x, z, 0.1, 0.78), [(1.1, 0), (0.95, 0.3), (0.8, 0.4), (0.78, 1.6), (0.95, 1.75)], lados=4, u_rep=4, tapas=(False, True))
    torno(g, BRONCE, en(x, z, 1.85), [(0.42, 0), (0.3, 0.9), (0.36, 1.3), (0.12, 1.5)], lados=8, tapas=(False, False))
    elipsoide(g, BRONCE, en(x, z, 3.55), (0.17, 0.18, 0.22), 2)
    barra(g, BRONCE, P(x + 0.3, z, 3.0), P(x + 0.75, z + 0.3, 2.7), 0.15); barra(g, BRONCE, P(x - 0.3, z, 3.0), P(x - 0.4, z + 0.3, 2.3), 0.15)
libre = lambda x, z, r=0.0: math.hypot(x - BASE[0], z - BASE[1]) > 6.4 + r
def flores (g, x, z, r, color):
    for _ in range(int(5 + 5 * r)):
        a, b = x + random.uniform(-r, r), z + random.uniform(-r, r) * 1.6
        if CAM0 + 0.7 < abs(a) < CAM1 - 0.5:
            mata(g, a, b, abombado(a, b) + 0.02, random.uniform(0.16, 0.34), [color], 1)
CEMPA = [mt('mata-flor-0'), mt('mata-flor-2'), material('mata-flor-cempasuchil', color=(0.8, 0.22, 0.01), rug=1.0)]
for s in (-1, 1):
    z = 11.0
    while z > -70.0:                                                                     # cada cosa a su distancia, ninguna en fila
        x = s * random.uniform(12.2, 14.4)
        if libre(x, z, 2.0):
            jacaranda('EV', x, z, random.uniform(0.85, 1.2), fino=2 if z > -46 else 1)
        z -= random.uniform(7.0, 11.5)
    for _ in range(26):
        x, z = s * random.uniform(10.2, 15.4), random.uniform(-64, 11)
        if libre(x, z):
            random.choice((lambda: flores('EV', x, z, random.uniform(0.6, 1.3), random.choice(CEMPA)), lambda: agave('EV', x, z, abombado(x, z), random.uniform(0.5, 0.9)), lambda: mata('EV', x, z, abombado(x, z), random.uniform(0.35, 0.7), None, 1)))()
    for z in np.arange(8.0, -66.0, -12.5):
        z = float(z) + random.uniform(-1.5, 1.5)
        if libre(s * 10.4, z):
            banco('EV', s * 10.3, z, -s * math.pi / 2, 0.16, FUNDICION)
        if libre(s * 9.9, z - 5):
            farol('EV', s * 9.9, z - 5.0, 0.16, 5.2, 2, FAROL)
    for z in (-11.0, -33.0, -59.0):
        if libre(s * 11.4, z):
            procer(s * 11.4, z)
    for z in np.arange(60.0, 146.0, 10.0):
        jacaranda('T', s * random.uniform(12, 14), float(z) + random.uniform(-3, 3), random.uniform(0.9, 1.3), fino=1)
    for z in np.arange(ZA - 40.0, AZ0, -9.5):
        jacaranda('T', s * random.uniform(11.5, 14), float(z) + random.uniform(-3, 3), random.uniform(0.9, 1.3), fino=1)
    for z in np.arange(140.0, AZ0, -9.0):                                                # y otra hilera en la banqueta
        if not (ZA - 34 < z < ZA + 30) and not (35 < z < 53):
            if random.random() < 0.8:
                (jacaranda if random.random() < 0.6 else copudo)('T', s * (LAT1 + random.uniform(1.4, 2.6)), float(z) + random.uniform(-2, 2), random.uniform(0.8, 1.25), 0.0, 1)
# Los puestos del camellón: tacos a la derecha, flores a la izquierda, y el organillero que dejó el organillo.
puesto('EV', 11.9, -26.0, -0.25, 0.2, mt('v-tela-5')); cajas('EV', 10.6, -29.0, 0.2, 4); sombrilla('EV', 11.6, -19.0, 0.2, mt('v-tela-3'), otra=mt('v-blanco')); mesa('EV', 11.2, -17.4, 0.2, 3)
puesto('EV', -11.9, -44.5, 0.2, 0.2, mt('v-tela-4')); flores('EV', -10.9, -47.4, 1.1, CEMPA[2]); flores('EV', -11.4, -40.8, 1.0, CEMPA[0])
guirnalda('EV', P(-9.9, -30.0, 4.6), P(-9.9, -42.6, 4.6), 0.8, 12); guirnalda('EV', P(-9.9, -42.6, 4.6), P(-9.9, -55.0, 4.6), 0.8, 12)
bandera_tela('EV', en(-10.4, -62.5, 0.1, 0.5), 8.0, [(0.0, 0.2, 0.08), (0.85, 0.85, 0.82), (0.55, 0.02, 0.03)], vertical=True, ancho=2.6, nombre='v-bandera-mx')
# El tráfico, parado donde lo pilló: taxis rosas y vochos verdes, un pesero y el Metrobús.
ACERO_M = material('acero', color=(0.4, 0.4, 0.42), rug=0.4)
ROSA, VOCHO = material('chapa-rosa', color=(0.62, 0.04, 0.26), rug=0.4), material('chapa-vocho', color=(0.02, 0.28, 0.1), rug=0.4)
def vocho (g, x, z, giro, y=0.0):
    m4 = en(x, z, y, giro)
    elipsoide(g, VOCHO, m4 @ M.Translation(V((0, 0, 0.62))), (0.78, 2.0, 0.42), 2)
    elipsoide(g, mt('v-blanco'), m4 @ M.Translation(V((0, -0.1, 1.02))), (0.62, 1.05, 0.5), 2)
    elipsoide(g, VIDRIO, m4 @ M.Translation(V((0, -0.1, 1.04))), (0.64, 1.0, 0.36), 2)
    for s in (-1, 1):
        for b in (-1.25, 1.25):
            torno(g, mt('v-hueco'), m4 @ M.Translation(V((s * 0.72, b, 0.34))) @ M.Rotation(math.pi / 2, 4, 'Y'), [(0.34, -0.1), (0.34, 0.1)], lados=9)
            elipsoide(g, VOCHO, m4 @ M.Translation(V((s * 0.7, b, 0.5))), (0.2, 0.52, 0.34), 1)
def autobus (g, x, z, giro, mat, largo=11.0):
    m4 = en(x, z, 0.0, giro); q = lambda a, b, c: m4 @ V((a, b, c))
    cubo(g, mat, q(0, 0, 1.75), (2.5, largo, 2.6), giro); cubo(g, VIDRIO, q(0, 0, 2.2), (2.56, largo - 0.8, 0.95), giro); cubo(g, VIDRIO, q(0, 0, 2.1), (2.2, largo + 0.06, 1.2), giro)
    cubo(g, mt('v-blanco'), q(0, 0, 3.1), (2.3, largo - 0.6, 0.14), giro)
    for b in (-largo * 0.33, largo * 0.33):
        for s in (-1, 1):
            torno(g, mt('v-hueco'), m4 @ M.Translation(V((s * 1.15, b, 0.5))) @ M.Rotation(math.pi / 2, 4, 'Y'), [(0.5, -0.14), (0.5, 0.14)], lados=10)
vocho('EV', -9.5, -21.5, 0.3, 0.08); barra('EV', ACERO_M, P(-10.4, -62.5, 0), P(-10.4, -62.5, 8.2), 0.1); coche_vivo('EV', 10.0, -56.5, 0.5, 0.15, ROSA, VIDRIO); coche_vivo('EV', -10.8, -6.5, 1.2, 0.15, quemado=True)
for s in (-1, 1):
    for z in np.arange(140.0, AZ0, -8.2):
        if random.random() < 0.6 and not (ZA - 36 < z < ZA + 36) and not (34 < z < 54):
            x, g, zz = s * random.choice((17.8, 21.6)), 'T', float(z) + random.uniform(-1.5, 1.5)
            que = random.random()
            if que < 0.25: vocho(g, x, zz, random.gauss(0, 0.1))
            elif que < 0.36: autobus(g, s * 17.9, zz, random.gauss(0, 0.04), random.choice((VOCHO, mt('v-tela-5'))), 8.0)
            elif g == 'T': coche('T', [ROSA, ROSA, *CHAPAS], VIDRIO, x, zz, random.gauss(0, 0.1))
            else: coche_vivo(g, x, zz, random.gauss(0, 0.12), 0.0, random.choice((ROSA, ROSA, *CHAPAS)), VIDRIO)
for k in range(26):                                                                      # y en la rotonda y los centrales de más allá
    an = random.random() * 6.28
    if abs(math.cos(an)) > 0.42:
        r = R_GLORIETA + random.choice((3.5, 8.5)); coche_vivo('T', r * math.cos(an), ZA + r * math.sin(an), an + random.gauss(0, 0.15), 0.0, random.choice((ROSA, *CHAPAS)), VIDRIO)
for z in list(np.arange(60.0, 140.0, 9.0)) + list(np.arange(ZA - 42.0, AZ0, -10.0)):
    if random.random() < 0.55:
        coche('T', [ROSA, *CHAPAS], VIDRIO, random.choice((-7.0, -3.6, 0, 3.6, 7.0)), float(z), random.gauss(0, 0.12))
autobus('T', 5.5, ZA - 62.0, 0.1, mt('v-tela-5'), 17.0); autobus('T', -19.0, 45.0, 1.35, mt('v-tela-5'), 17.0)
sacos('EV', -8.9, 2.2, 1.5); sacos('EV', 8.9, 1.6, 1.6); escombro('EV', [CANTERA], 10.8, -4.0, 1.5, 10, 0.2)
# El ruedo de la base alien, que se comió un trozo de camellón.
torno('P', CANTERA, en(BASE[0], BASE[1]), [(5.2, -0.1), (5.2, 0.4), (4.8, 0.4)], lados=28, u_rep=10, v_m=1.5, tapas=(False, True))
for i in range(28):
    a0, a1 = 2 * math.pi * i / 28, 2 * math.pi * (i + 1) / 28
    cara('EP', VERDE, [P(BASE[0] + r * math.cos(a_), BASE[1] + r * math.sin(a_), 0.43) for r, a_ in ((4.6, a0), (4.6, a1), (4.4, a1), (4.4, a0))], hacia=ARRIBA)

# ==================================================================================
# 3. LA GLORIETA Y EL ÁNGEL
# ==================================================================================
N_G = 32
anillo = lambda r, y: [P(r * math.cos(2 * math.pi * i / N_G), ZA + r * math.sin(2 * math.pi * i / N_G), y) for i in range(N_G)]
JARDIN = material('jardin', imagen_de(CESPED), rug=1.0)
torno('P', CANTERA, en(0.0, ZA), [(R_GLORIETA, 0.0), (R_GLORIETA, 0.4), (R_GLORIETA - 0.5, 0.4)], lados=N_G, u_rep=16, v_m=1.5, tapas=(False, False))
cara('P', JARDIN, anillo(R_GLORIETA - 0.5, 0.4), hacia=ARRIBA, baldosa=6.0)
for i in range(120):                                                                     # los macizos, en anillos de color, y los setos
    an = 2 * math.pi * i / 120
    mata('EV', 18.3 * math.cos(an), ZA + 18.3 * math.sin(an), 0.4, random.uniform(0.35, 0.5), [CEMPA[2] if i % 20 < 10 else CEMPA[0]], 1)
    if i % 2:
        mata('EV', 17.4 * math.cos(an), ZA + 17.4 * math.sin(an), 0.4, random.uniform(0.4, 0.6), None, 1)
K_ANG = 2.97                                                                        # de 0,28 a su tamaño (con la columna esbelta)
m_angel = marca()
# La escalinata y el basamento, con sus cuatro grupos de bronce.
for k, (r, y) in enumerate(((5.6, 0.7), (5.0, 1.0), (4.4, 1.3), (3.8, 1.6))):
    torno('P', MARMOL, en(0.0, ZA), [(r, y - 0.3), (r, y)], lados=24, u_rep=12, v_m=1.0, tapas=(False, True))
viga('P', MARMOL, -2.0, 2.0, ZA - 2.0, ZA + 2.0, 1.6, 4.0, u_m=2.0, techo=MARMOL)
viga('P', MARMOL, -2.3, 2.3, ZA - 2.3, ZA + 2.3, 4.0, 4.3, u_m=2.0, techo=MARMOL)
for dx, dz in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
    elipsoide('EV', BRONCE, en(dx * 2.5, ZA + dz * 2.5, 2.2), (0.5, 0.5, 0.8), 3)         # las figuras sentadas de las esquinas
    elipsoide('EV', BRONCE, en(dx * 2.5, ZA + dz * 2.5, 3.1), (0.2, 0.2, 0.22), 2)
elipsoide('EV', BRONCE, en(0.0, ZA + 2.6, 2.3), (0.5, 0.9, 0.5), 3)                       # el león, al frente
elipsoide('EV', BRONCE, en(0.0, ZA + 3.25, 2.75), (0.4, 0.4, 0.42), 3); elipsoide('EV', BRONCE, en(0.0, ZA + 3.6, 2.62), (0.2, 0.24, 0.2), 2)     # su melena y su hocico
for dx in (-0.28, 0.28):
    barra('EV', BRONCE, P(dx, ZA + 3.0, 1.9), P(dx, ZA + 3.9, 1.72), 0.22)
# La columna, su capitel y la Victoria alada, dorada.
# (11/12: la columna, más alta y más fina, como la de verdad: a su tamaño la de antes era un tocón.)
torno('P', MARMOL, en(0.0, ZA, 4.3), [(0.62, 0.0), (0.54, 0.3), (0.47, 7.6), (0.68, 7.8), (0.8, 8.2), (0.8, 8.4)], lados=14, u_rep=4, v_m=2.0, tapas=(False, True))
crecer(m_angel, (0.0, ZA), K_ANG)
YV = 12.7 * K_ANG
# La Victoria es de MESHY (10/10, 30 créditos; Isidro: «haz todas estas con Meshy»):
# la de antes eran tres bolas doradas con dos alas planas (está en el historial).
victoria = importar(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'modelos', 'victoria.glb'), 'VV', 2.45 * K_ANG, 0.0, ZA)
victoria.data.transform(M.Translation((0, 0, YV)))
print('ÁNGEL', YV + 2.45 * K_ANG, 'm')

comprobar_paso(('E', 'EP', 'P', 'EV', 'GN'), z_lejos=-61.0)

# ==================================================================================
# 4. LAS TORRES DE REFORMA, LA CIUDAD, CHAPULTEPEC Y LOS VOLCANES
# ==================================================================================
for s in (-1, 1):
    suelo('G', SOLAR, min(s * AX1, s * 1500.0), max(s * AX1, s * 1500.0), -1500.0, 1500.0, 0.0, 8.0)
suelo('G', SOLAR, -AX1, AX1, AZ1, 1500.0, 0.0, 8.0)
suelo('G', SOLAR, -AX1, AX1, -1500.0, AZ0, 0.0, 8.0)
LARGA = material('larga', imagen_de(ASFALTO), rug=0.95)
suelo('G', LARGA, -LAT1, LAT1, -820.0, AZ0, 0.05, 6.0)
# Las que todo el mundo reconoce, cada una con su forma. El sol viene de la izquierda: de ese lado, más bajas.
torre('T', TORRES[0], 58, -122, 40, 30, [(0, 1.0), (150, 1.0), (150, 0.8), (205, 0.8), (205, 0.55), (222, 0.5)], 0.06, 0, AZOTEA, 0.35)            # la Torre Mayor
torre('T', TORRES[1], 62, -62, 34, 34, [(0, 1.0), (120, 0.94), (190, 0.7), (190, 0.4), (205, 0.1)], 0.1, 0, AZOTEA)
torre('T', TORRES[2], 56, -14, 32, 30, [(0, 1.0), (24, 1.0), (24, 0.82), (96, 0.82), (96, 0.6), (112, 0.6)], 0.0, 0, AZOTEA)
torre('T', TORRES[0], 60, 30, 34, 26, [(0, 1.0), (70, 1.0), (70, 0.7), (84, 0.7)], 0.05, 0, AZOTEA, 0.5)
torre('T', TORRES[1], -60, -132, 36, 34, [(0, 1.0), (70, 1.0), (160, 0.82), (160, 0.5), (176, 0.45)], -0.08, 0, AZOTEA)
torre('T', TORRES[2], -56, -84, 28, 34, [(0, 1.0), (15, 1.0), (15, 0.85), (63, 0.85)], 0.0, 0, AZOTEA)
torre('T', TORRES[0], -57, -42, 30, 28, [(0, 1.0), (48, 1.0), (48, 0.7), (57, 0.7)], 0.04, 0, AZOTEA, 0.4)
torre('T', FACHADAS[0], -54, -4, 26, 36, [(0, 1.0), (30, 1.0), (30, 0.8), (36, 0.8)], 0.0, 0, AZOTEA, vuelta=12.0)
torre('T', TORRES[1], -62, 34, 34, 24, [(0, 1.0), (60, 0.9)], 0.0, 0, AZOTEA)
for z in np.arange(-176.0, -760.0, -44.0):                                               # y siguen a los dos lados, avenida arriba
    for s in (-1, 1):
        h = random.choice((45, 60, 75, 96, 120, 150, 180)) * (0.8 if s < 0 else 1)
        k = random.random()
        torre('T', random.choice(TORRES + TORRES + FACHADAS), s * random.uniform(52, 66), float(z) + random.uniform(-6, 6), random.uniform(24, 38), random.uniform(24, 36),
              [(0, 1.0), (h * 0.7, 1.0), (h * 0.7, 0.75), (h, 0.75)] if k < 0.4 else ([(0, 1.0), (h, 0.75)] if k < 0.6 else [(0, 1.0), (h, 1.0), (h, 0.5), (h + 8, 0.5)]), random.uniform(-0.15, 0.15), 0, AZOTEA, 0.45 if k > 0.75 else 0.0)
for x0, x1 in ((-520, -90), (92, 520)):
    barrio('T', FACHADAS + TORRES[2:], (x0, x1, -640, 220), AZOTEA, (), 0, 0.14, 11.0, (13, 24), (12, 18), (12, 15, 18, 24, 33), 0.14, 0.3)
for _ in range(120):
    an, d = random.uniform(0, 6.28), random.uniform(700, 1300)
    if math.sin(an) < -0.85:
        continue
    h = random.choice((24, 36, 60, 90)); torre('T', random.choice(TORRES + FACHADAS), d * math.cos(an), d * math.sin(an), random.uniform(24, 40), random.uniform(24, 40), [(0, 1.0), (h, 1.0)], random.random(), 0, AZOTEA)
# Chapultepec al final de la avenida: el bosque en su cerro y el castillo arriba.
CERRO = material('monte-cerro', color=(0.06, 0.12, 0.04), rug=1.0)
monte('T', CERRO, 10.0, -930.0, 210.0, 62.0, seg=22, anillos=6, pico=0.6)
for dx, w, h in ((0, 60, 16), (-38, 20, 12), (36, 24, 12)):
    edificio('T', FACHADAS[0], 10 + dx, -930, w, 22, h, 0, 52, CANTERA, None, trastos=False)
torno('T', FACHADAS[0], en(10, -930, 66), [(8, 0), (8, 12), (9, 13)], lados=12, u_rep=3, v_m=12.0, tapas=(False, True))
for _ in range(150):
    an, d = random.uniform(0, 6.28), 240 * math.sqrt(random.random())
    x, z = 10 + d * math.cos(an) * 1.5, -930 + d * math.sin(an)
    if abs(x - 10) > 60 or abs(z + 930) > 26:
        copudo('T', x, z, max(0, 60 * (1 - d / 215) ** 0.8) - 2 if d < 215 else 0.0, random.uniform(2.4, 3.8), 1)
doblar(lambda z: 55.0 * (1 - math.cos((-z - 380) / 210.0)) if z < -380 else 0.0, ('G',), [float(z) for z in range(-1460, -380, 40)])
NIEVE_M, ROCA_M = material('monte-nieve', color=(0.82, 0.84, 0.9), rug=1.0), material('monte-roca', color=(0.3, 0.3, 0.38), rug=1.0)
nevado('T', MONTE_L, ROCA_M, NIEVE_M, 620.0, -2500.0, 900.0, 620.0); nevado('T', MONTE_L, ROCA_M, NIEVE_M, -520.0, -2700.0, 1000.0, 520.0)     # el Popo y la Izta
for cx, cz, radio, alto in ((-1900.0, -1700.0, 1000.0, 260.0), (1900.0, -1500.0, 1000.0, 260.0), (-600.0, 2400.0, 1200.0, 240.0)):
    monte('T', MONTE_L, cx, cz, radio, alto, y0=0.0, seg=18, anillos=5, pico=0.9)

cupula('CP', CIELO, 3300.0, 0.0, -80.0)

# ==================================================================================
# 5. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'P': ('luzS-pista', 'atlas', 'luzS'),
        'GN': ('luzG-cerca', 'planta', 'luzG'),
        'EV': ('vert-cerca', 'vert', None),
        'VV': ('vert-victoria', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-cdmx', ['P', 'GN', 'EV', 'VV', 'EP']), ('lugar-cdmx-ciudad', ['G', 'T', 'CP'])],
    # De día, la receta de Salónica: sol fuerte y algo dorado, cielo muy flojo.
    sol_hacia=SOL, sol_color=(1.0, 0.88, 0.7), sol_fuerza=7.5, cielo_fuerza=0.12, cielo_altura=42, cielo_giro=150,
    escala=0.62, satura=0.9, no_alumbran=('CP',), suaves=('monte-lejos', 'monte-nieve', 'monte-roca', 'monte-cerro', 'bronce'), fundir=True)
