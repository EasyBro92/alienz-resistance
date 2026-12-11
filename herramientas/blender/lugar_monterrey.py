# Monterrey: la Macroplaza, con el Faro del Comercio, al amanecer (10/10/2026).
#   blender -b -P herramientas/blender/lugar_monterrey.py              (entero)
#   blender -b -P herramientas/blender/lugar_monterrey.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_monterrey.py -- --reusar  (retocar la luz)
#
# Sitio, entrada y hora elegidos por mí (Isidro, 10/10: «elige tú y sigue sin
# parar»). Se conserva el sitio de la misión —la Macroplaza y el Faro del
# Comercio—, ahora en Blender; los alienz EN NAVE; al AMANECER, con el Cerro de la
# Silla recortado contra el cielo en la llegada.
#
# Cómo está puesto. Se mira al sur, hacia el Faro:
#   · EL FARO VA A SU TAMAÑO (11/12: 70 m; antes a la mitad. Isidro: «intenta
#     que sea idéntico a la realidad»): una losa naranja de 7 × 2 m. Jugando
#     llena el centro del fondo hasta salirse por arriba; entero, con su láser
#     verde, en la llegada.
#   · A su izquierda, la catedral (también a su tamaño desde el 11/12); la
#     explanada de losas claras con franjas rojas, jardineras y palmeras; la base
#     alien en un ruedo a la derecha.
#   · Solo en el vuelo: la plaza entera, la ciudad y el Cerro de la Silla.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H

SOL = (0.5, 0.42, 0.76)                   # recién salido: bajo, a la espalda y a la derecha
iniciar('monterrey', 3827, eje=(0.0, -80.0), encendidas=0.0, reflejo=(0.3, 0.2, 0.16))

FARO = (3.0, -90.0)                      # el pie del Faro
FA, FG, FH = 3.5, 1.0, 70.0              # medio ancho, medio grueso y alto
BASE = (12.6, -44.0)

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -9.2, 9.2, -61.6, 12.4
PW, PH_ = 512, 2048
KX, KZ = PW / (PX1 - PX0), PH_ / (PZ1 - PZ0)
def a_px (x, z):
    return int(round((x - PX0) * KX)), int(round((z - PZ0) * KZ))

def tex_pista ():
    """La explanada: losas grandes de cantera clara, con franjas de piedra roja
    cada diez metros, tapas, manchas y lo que dejó la guerra.
    (04/12, lavado: era una cuadrícula de cuadros iguales con rayas rojas lisas,
    «textura cutre». Ahora cada losa es de su tono —de la cantera rosada a la
    crema—, con su veta, la arista gastada y alguna rota; las franjas rojas son de
    baldosín de barro a espiga con su cenefa de cantera oscura; hay un rosetón de
    piedras en el medio, rejillas, la sombra larga de las palmeras del amanecer y,
    hacia el fondo, el reflejo naranja del Faro.)"""
    tejar = lambda t: np.tile(t, (PH_ // t.shape[0] + 1, PW // t.shape[1] + 1, 1))[:PH_, :PW].copy()
    a = tejar(foto('concrete_floor_worn_001', 256, 0xd8ccb8, 0.55)) * 0.5 + tejar(foto('yellow_stone_wall', 256, 0xd2c0a2, 0.6)) * 0.5
    yy, xx = np.mgrid[0:PH_, 0:PW].astype(np.float32)
    X, Z = PX0 + (xx + 0.5) / KX, PZ0 + (yy + 0.5) / KZ
    tonos = [np.array(c, np.float32) for c in ((1.0, 0.97, 0.93), (1.04, 0.94, 0.88), (0.96, 0.95, 0.92), (1.05, 0.97, 0.9), (0.93, 0.9, 0.86), (1.02, 0.92, 0.88))]
    junta = np.array((0.5, 0.45, 0.4), np.float32)
    l = 1.6
    f = 0.0
    while f < PH_:
        f0, f1 = int(f), int(min(PH_, f + l * KZ))
        c = -(int(f / (l * KZ)) % 2) * l * KX / 2                          # a matajunta
        while c < PW:
            c0, c1 = int(max(0, c)), int(min(PW, c + l * KX))
            if c1 > c0:
                losa = a[f0:f1, c0:c1]
                losa *= tonos[random.randrange(len(tonos))] * random.uniform(0.92, 1.06)
                hh, ww = losa.shape[:2]
                veta = random.uniform(0, 6.28)
                vy, vx = np.mgrid[0:hh, 0:ww].astype(np.float32)
                losa *= (1 + 0.05 * np.sin((vx * math.cos(veta) + vy * math.sin(veta)) / 3.0 + random.uniform(0, 6)))[..., None]
                if random.random() < 0.06:                                  # una rota
                    for t in range(max(hh, ww)):
                        y_, x_ = int(t * hh / max(hh, ww)), int(ww - 1 - t * ww / max(hh, ww))
                        if 0 <= y_ < hh and 1 <= x_ < ww:
                            losa[y_, x_ - 1:x_ + 1] *= 0.5
                losa[:, :1] = losa[:, :1] * 0.4 + junta * 0.6
                losa[:1] = losa[:1] * 0.4 + junta * 0.6
                losa[1:3, 1:] *= 1.06; losa[:, 1:3] *= 1.04                 # la arista gastada
            c += l * KX
        f += l * KZ
    # Las franjas rojas: baldosín de barro a espiga (20 × 10 cm) con cenefa de cantera oscura.
    barro = np.array((0.62, 0.3, 0.2), np.float32)
    cantera_o = np.array((0.5, 0.42, 0.34), np.float32)
    U, Vv = (X + 50.0) / 0.12, (Z + 200.0) / 0.12
    cx, cy = np.floor(U).astype(np.int64), np.floor(Vv).astype(np.int64)
    d = cx - cy
    m = np.floor_divide(d + 2, 4)
    pieza = ((m * 7919 + np.where(d - 4 * m == 1, cy + 2 * m, cx - 2 * m) * 104729 + (d - 4 * m < 0) * 999) % 97).astype(np.float32) / 97
    espiga = barro[None, None, :] * (0.82 + 0.3 * pieza)[..., None]
    bandas = np.zeros((PH_, PW), bool)
    for z in np.arange(-56.0, 12.0, 9.6):
        bandas |= np.abs(Z - z) < 0.55
    for x in (-6.4, 6.4):
        bandas |= np.abs(X - x) < 0.3
    a[bandas] = a[bandas] * 0.25 + espiga[bandas] * 0.75
    borde = np.zeros((PH_, PW), bool)
    for z in np.arange(-56.0, 12.0, 9.6):
        borde |= (np.abs(Z - z) >= 0.55) & (np.abs(Z - z) < 0.68)
    for x in (-6.4, 6.4):
        borde |= (np.abs(X - x) >= 0.3) & (np.abs(X - x) < 0.4)
    a[borde & ~bandas] = cantera_o * (0.9 + 0.2 * np.random.default_rng(5).random((int((borde & ~bandas).sum()), 1), dtype=np.float32))
    # El rosetón del medio: una estrella de ocho puntas de piedra roja y gris en un círculo.
    rx, rz = 0.0, -27.0
    rr, ang = np.hypot(X - rx, Z - rz), np.arctan2(Z - rz, X - rx)
    estrella = rr < 2.2 * (0.55 + 0.45 * np.abs(np.cos(4 * ang)) ** 3)
    a[(rr < 2.6) & (rr > 2.4)] = cantera_o
    a[estrella & (rr < 2.3)] = np.where((((ang + math.pi) / (math.pi / 8)).astype(int) % 2 == 0)[estrella & (rr < 2.3)][:, None], barro, np.array((0.42, 0.4, 0.38), np.float32))
    a[rr < 0.5] = np.array((0.75, 0.62, 0.3), np.float32)
    # Rejillas.
    for z in (-6.0, -38.0):
        for s_ in (-1, 1):
            rej = (np.abs(X - s_ * 8.4) < 0.4) & (np.abs(Z - z) < 0.22)
            a[rej] = np.where(((X[rej] * 18).astype(int) % 2 == 0)[:, None], 0.08, 0.28)
    a *= (0.9 + 0.16 * nube(PH_, PW, 16, 4))[..., None]
    # La luz del amanecer: cálida, y hacia el fondo el reflejo naranja del Faro.
    fondo = np.clip((-20.0 - Z) / 40.0, 0, 1) * np.clip(1 - np.abs(X - FARO[0]) / 7.0, 0, 1)
    a += (fondo * 0.12)[..., None] * np.array((1.0, 0.45, 0.15), np.float32)
    # La sombra larga de las palmeras de la derecha (el sol está bajo, detrás y a la derecha).
    for z in np.arange(10.0, -62.0, -12.0):
        zc = float(z) + 4.0
        if abs(zc - BASE[1]) <= 9.0:
            continue
        for k in range(7):
            t = k / 6
            sx, sz = 10.6 - t * 7.5, zc - t * 6.0
            hoja = np.hypot((X - sx) / 1.1, (Z - sz) / 0.5) < 1
            a[hoja] *= 0.84
        tronco = (np.abs((X - 10.6) * 6.0 / 7.5 - (Z - zc)) < 0.15 * 1.6) & (X < 10.6) & (X > 4.0)
        a[tronco] *= 0.88
    def mancha (x, z, r_, k, forma=1.0):
        c, f_ = a_px(x, z)
        rc, rf = int(r_ * KX * forma) + 2, int(r_ * KZ) + 2
        y0, y1, x0, x1 = max(0, f_ - rf), min(PH_, f_ + rf), max(0, c - rc), min(PW, c + rc)
        if y1 <= y0 or x1 <= x0:
            return
        my, mx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d_ = np.hypot((mx - c) / (r_ * KX * forma), (my - f_) / (r_ * KZ))
        a[y0:y1, x0:x1] *= (1 - (1 - k) * np.clip(1 - d_, 0, 1) ** 1.5)[..., None]
    for _ in range(30):
        mancha(random.uniform(-9, 9), random.uniform(PZ0, PZ1), random.uniform(0.3, 1.0), random.uniform(0.86, 0.94), random.uniform(0.6, 1.5))
    for x, z, r_ in ((-4.2, -14.0, 1.5), (4.6, -33.0, 1.6), (-1.2, -52.0, 1.4)):
        mancha(x, z, r_ * 1.5, 0.8, 1.1)
        mancha(x, z, r_, 0.4)
        for _ in range(46):
            ang_, d_ = random.uniform(0, 6.28), r_ * random.uniform(0.3, 1.8)
            c, f = a_px(x + d_ * math.cos(ang_), z + d_ * math.sin(ang_))
            if 1 < c < PW - 2 and 1 < f < PH_ - 2:
                a[f:f + 2, c:c + 2] = random.choice(((0.1, 0.1, 0.1), (0.74, 0.7, 0.62)))
    return guardar('pista', np.clip(a, 0, 1), 88)

def tex_faro ():
    """El hormigón del Faro: naranja, con las marcas del encofrado y las chorreras."""
    n = 256
    a = foto('cracked_concrete_wall', n, 0xd8623a, 0.4).copy()
    a[::32] *= 0.86
    a[:, ::64] *= 0.9
    a *= (0.9 + 0.14 * nube(n, n, 3, 12))[..., None]
    return guardar('faro', np.clip(a, 0, 1), 88)

def tex_catedral ():
    """La fachada de la catedral: cantera amarilla, barroca, con su portada, las columnas y el óculo."""
    W, Hh = 256, 256
    a = np.tile(foto('yellow_stone_wall', 128, 0xd9c08c, 0.4), (2, 2, 1))
    yy, xx = np.mgrid[0:Hh, 0:W]
    puerta = (((xx - 128) / 26.0) ** 2 + ((yy - 190) / 26.0) ** 2 < 1) & (yy <= 190) | ((np.abs(xx - 128) < 26) & (yy > 190))
    a[puerta] = (0.14, 0.1, 0.07)
    for c in (84, 100, 156, 172):
        a[120:Hh, c - 5:c + 5] = np.clip(a[120:Hh, c - 5:c + 5] * 1.12, 0, 1)
        a[120:Hh, c + 5:c + 7] *= 0.7
    a[112:120] = np.clip(a[112:120] * 1.12, 0, 1); a[120:124] *= 0.7
    d = np.hypot(xx - 128, yy - 76)
    a[d < 16] = (0.16, 0.14, 0.16); a[(d >= 16) & (d < 20)] = np.clip(a[(d >= 16) & (d < 20)] * 1.14, 0, 1)
    for c in (40, 216):
        v = (np.abs(xx - c) < 9) & (yy > 60) & (yy < 110)
        a[v] = (0.16, 0.14, 0.16)
    a[:8] = np.clip(a[:8] * 1.1, 0, 1); a[8:12] *= 0.7
    return guardar('catedral-mty', np.clip(a, 0, 1), 88)

PISTA = material('pista', tex_pista(), rug=0.9)
LOSA = material('losa', de_polyhaven('concrete_floor_worn_001', 512, 0xd6ccba, 0.5), rug=0.9)
FARO_M = material('faro', tex_faro(), rug=0.9)
CATEDRAL = material('catedral-mty', tex_catedral(), rug=0.9)
CANTERA = material('cantera', de_polyhaven('yellow_stone_wall', 512, 0xd9c08c, 0.4), rug=0.95)
CESPED = material('cesped', de_polyhaven('leafy_grass', 512, 0x86a458, 0.5), rug=1.0)
CALZADA = material('calzada', tex_calzada(), rug=0.95)
SOLAR = material('solar', de_polyhaven('pavement_02', 512, 0xb0a696, 0.6), rug=0.9)
AZOTEA = material('azotea', tex_azotea((0.62, 0.58, 0.52)))
# OJO: los colores lisos van en LINEAL.
LASER = material('brillo-laser', color=(0.2, 1.0, 0.3), emite=2.4)
BRONCE = material('bronce', color=(0.05, 0.08, 0.06), rug=0.5)
PIEDRA = material('piedra', color=(0.5, 0.42, 0.3), rug=0.9)
AGUA_F = material('agua-fuente', color=(0.36, 0.5, 0.56), rug=0.1)
FUNDICION = material('fundicion', color=(0.03, 0.035, 0.03), rug=0.6)
FAROL = material('farol', color=(0.9, 0.86, 0.72), rug=0.3)
ORO = material('oro', color=(0.7, 0.45, 0.1), rug=0.3)
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
HOJAS = [material(f'hojas-{i}', color=c, rug=1.0) for i, c in enumerate([(0.06, 0.14, 0.04), (0.08, 0.17, 0.05), (0.11, 0.2, 0.06)])]
PALMA = [material(f'palma-{i}', color=c, rug=1.0) for i, c in enumerate([(0.06, 0.15, 0.04), (0.09, 0.18, 0.05)])]
TRONCO = material('tronco', color=(0.1, 0.07, 0.05))
SILLA = material('monte-silla', color=(0.2, 0.22, 0.26), rug=1.0)                    # el cerro, a contraluz
MONTE_L = material('monte-lejos', color=(0.36, 0.34, 0.4), rug=1.0)
FACHADAS = [material(f'f-mty-{i}', tex_crema(f'mty-{i}', c, balcon=0.2)) for i, c in enumerate([(0.86, 0.8, 0.68), (0.8, 0.76, 0.7), (0.84, 0.7, 0.56)])]
TORRES = [material('t-vidrio-0', tex_vidrio('mty-0', (0.26, 0.34, 0.42))), material('t-oficina-0', tex_oficina('mty-of', (0.6, 0.56, 0.5), (0.16, 0.22, 0.28)))]
CIELO = material('cielo', tex_cielo(
    [(0.0, (1.0, 0.78, 0.56)), (0.07, (0.98, 0.72, 0.6)), (0.22, (0.78, 0.68, 0.76)), (0.55, (0.46, 0.58, 0.84)), (1.0, (0.24, 0.4, 0.76))],
    (SOL[0], SOL[2]), 0.08, (0.9, 0.5, 0.2), ((1.0, 0.8, 0.62), (0.8, 0.7, 0.76)), cuanta_nube=0.14), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. LA EXPLANADA
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-90, 90), (-200, 96))
MX, MZ0, MZ1 = 46.0, -150.0, 330.0                                                  # la Macroplaza: larga y estrecha
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
suelo('GN', LOSA, -MX, PX0, MZ0, MZ1, 0.0, 3.2)
suelo('GN', LOSA, PX1, MX, MZ0, MZ1, 0.0, 3.2)
suelo('GN', LOSA, PX0, PX1, PZ1, MZ1, 0.0, 3.2)
suelo('GN', LOSA, PX0, PX1, MZ0, PZ0, 0.0, 3.2)
JARDIN = material('jardin', imagen_de(CESPED), rug=1.0)                              # encima de las losas: material propio
def jardinera (x0, x1, z0, z1, grupo='P'):
    """Un cuadro de césped con su bordillo de cantera."""
    rect('GN', JARDIN, x0, x1, z0, z1, 0.07, 6.0)
    for a0, a1, c0, c1 in ((x0 - 0.3, x1 + 0.3, z0 - 0.3, z0), (x0 - 0.3, x1 + 0.3, z1, z1 + 0.3), (x0 - 0.3, x0, z0, z1), (x1, x1 + 0.3, z0, z1)):
        viga(grupo, CANTERA, a0, a1, c0, c1, 0.0, 0.4, u_m=2.0, techo=CANTERA)
for s in (-1, 1):
    for z in (-58.0, -30.0, -2.0):
        if s > 0 and abs(z + 12.0 - BASE[1]) < 14.0:
            continue
        x0, x1 = (12.0, 26.0) if s > 0 else (-26.0, -12.0)
        jardinera(x0, x1, z, z + 20.0)
        for _ in range(4):
            arbol('EV', TRONCO, HOJAS, random.uniform(x0 + 2, x1 - 2), random.uniform(z + 2, z + 18.0), random.uniform(0.9, 1.3))
def farola (x, z, alto=5.2):
    torno('EV', FUNDICION, en(x, z), [(0.24, 0.0), (0.18, 0.5), (0.08, 0.8), (0.06, alto)], lados=6, tapas=(False, False))
    copa('EV', FAROL, x, z, alto + 0.24, 0.26, 0.3, sub=1, baila=0.0)
for z in np.arange(6.0, -62.0, -17.0):
    farola(-9.0, float(z))
    if abs(z - BASE[1]) > 9.0:
        farola(9.0, float(z))
for z in np.arange(10.0, -62.0, -12.0):                                               # las palmeras de la explanada
    palmera('EV', TRONCO, PALMA, -10.6, float(z) + 4.0, alto=random.uniform(6.5, 8.0))
    if abs(z + 4.0 - BASE[1]) > 9.0:
        palmera('EV', TRONCO, PALMA, 10.6, float(z) + 4.0, alto=random.uniform(6.5, 8.0))
# 04/12, lavado: lo que se ve a los lados jugando (z -40 a -64, |x| de 9 a 14)
# eran dos palmeras y una farola. Ahora, lo que dice «México» sin leer nada:
# tiras de papel picado de colores colgadas de poste a poste (a lo ANCHO, para
# que se vean de frente), un carrito de elotes con su olla, otro de paletas y la
# bandera en su asta.
PAPEL = [material(f'brillo-papel-{i}', color=c, emite=0.55) for i, c in enumerate([(1.0, 0.2, 0.55), (1.0, 0.55, 0.05), (0.1, 0.75, 0.3), (0.15, 0.45, 1.0), (1.0, 0.85, 0.1), (0.6, 0.2, 0.9)])]
CUERDA = material('cuerda', color=(0.1, 0.08, 0.06), rug=0.9)
MADERA = material('madera-carrito', color=(0.32, 0.18, 0.08), rug=0.9)
LATA = material('lata', color=(0.55, 0.56, 0.58), rug=0.5)
BLANCO_C = material('blanco-carrito', color=(0.82, 0.82, 0.8), rug=0.6)
ELOTE = material('brillo-elote', color=(1.0, 0.78, 0.2), emite=0.5)
SOMBRILLA = [material(f'brillo-sombrilla-{i}', color=c, emite=0.45) for i, c in enumerate([(0.9, 0.15, 0.1), (0.1, 0.5, 0.9)])]
BANDERA_MX = [material(f'brillo-mx-{i}', color=c, emite=0.5) for i, c in enumerate([(0.0, 0.42, 0.22), (0.95, 0.95, 0.92), (0.8, 0.07, 0.12)])]
def papel_picado (x0, x1, z, y0=4.6, cae=0.5):
    barra('EV', CUERDA, P(x0, z, y0), P((x0 + x1) / 2, z, y0 - cae), 0.025)
    barra('EV', CUERDA, P((x0 + x1) / 2, z, y0 - cae), P(x1, z, y0), 0.025)
    n = max(3, int(abs(x1 - x0) / 0.5))
    for i in range(1, n):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 - cae * 4 * t * (1 - t)
        cara('EP', PAPEL[(i + int(z)) % len(PAPEL)], [P(x - 0.2, z, y - 0.55), P(x + 0.2, z, y - 0.55), P(x + 0.2, z, y - 0.02), P(x - 0.2, z, y - 0.02)], hacia=V((0, -1, 0)))
for s_, zs in ((-1, (-41.0, -47.0, -53.0, -59.0)), (1, (-52.0, -57.5, -63.0))):
    for z in zs:
        for x in (s_ * 9.4, s_ * 14.2):
            barra('EV', FUNDICION, P(x, z, 0.0), P(x, z, 4.8), 0.07)
        papel_picado(s_ * 9.4, s_ * 14.2, z)
def carrito (x, z, elotes):
    caja('EV', MADERA if elotes else BLANCO_C, x - 0.5, x + 0.5, z - 0.8, z + 0.8, 0.45, 1.15, baldosa=1.0)
    for dz in (-0.7, 0.7):
        torno('EV', FUNDICION, en(x + 0.55, z + dz, 0.32) @ M.Rotation(math.pi / 2, 4, 'Y'), [(0.32, -0.04), (0.32, 0.04)], lados=10)
    if elotes:
        torno('EV', LATA, en(x, z - 0.3, 1.15), [(0.3, 0.0), (0.3, 0.45)], lados=12, tapas=(False, True))
        for k in range(6):
            barra('EP', ELOTE, P(x - 0.25 + 0.1 * k, z + 0.35, 1.15), P(x - 0.25 + 0.1 * k, z + 0.45, 1.45), 0.07)
    else:
        for k in range(5):
            cubo('EP', PAPEL[k], P(x - 0.3 + 0.15 * k, z + 0.5, 1.2), (0.08, 0.05, 0.16))
    barra('EV', FUNDICION, P(x, z, 1.15), P(x, z, 2.4), 0.04)
    torno('EP', SOMBRILLA[0 if elotes else 1], en(x, z, 2.4), [(1.1, 0.0), (0.0, 0.45)], lados=8, tapas=(False, False))
carrito(11.3, -54.8, True)
carrito(-11.6, -50.0, False)
barra('EV', FUNDICION, P(12.8, -61.0, 0.0), P(12.8, -61.0, 7.0), 0.1)                    # la bandera, a la derecha
for k, mat in enumerate(BANDERA_MX):
    cubo('EP', mat, P(12.8 - 0.4 - 0.5 * k - 0.25, -61.0, 6.4), (0.5, 0.03, 1.0))
cubo('EP', ORO, P(12.8 - 1.15, -61.0 + 0.02, 6.4), (0.22, 0.03, 0.22))                     # el escudo, en pequeño
# El ruedo de la base alien.
torno('P', CANTERA, en(BASE[0], BASE[1]), [(5.2, -0.1), (5.2, 0.34), (4.8, 0.34), (4.8, 0.05)], lados=28, u_rep=10, v_m=1.5, tapas=(False, False))
RUEDO = material('ruedo', imagen_de(LOSA), rug=0.9)
cara('P', RUEDO, [P(BASE[0] + 4.8 * math.cos(2 * math.pi * i / 28), BASE[1] + 4.8 * math.sin(2 * math.pi * i / 28), 0.05) for i in range(28)], hacia=ARRIBA, baldosa=3.0)
for i in range(28):
    a0, a1 = 2 * math.pi * i / 28, 2 * math.pi * (i + 1) / 28
    cara('EP', VERDE, [P(BASE[0] + r * math.cos(a_), BASE[1] + r * math.sin(a_), 0.08) for r, a_ in ((4.5, a0), (4.5, a1), (4.3, a1), (4.3, a0))], hacia=ARRIBA)

# ==================================================================================
# 3. EL FARO DEL COMERCIO Y LA CATEDRAL
# ==================================================================================
fx, fz = FARO
viga('P', CANTERA, fx - FA - 2.4, fx + FA + 2.4, fz - 3.0, fz + 3.0, 0.0, 0.5, u_m=2.0, techo=CANTERA)   # su peana
viga('P', FARO_M, fx - FA, fx + FA, fz - FG, fz + FG, 0.5, FH, u_m=4.0, v_rep=16.0, techo=FARO_M)
viga('P', FARO_M, fx - FA, fx - FA + 1.4, fz + FG, fz + FG + 2.4, 0.5, 18.0, u_m=4.0, v_rep=4.0, techo=FARO_M)  # el contrafuerte del pie
cubo('EP', LASER, P(fx, fz, FH + 0.3), (1.0, 0.5, 0.5))                                                    # el cañón del láser
barra('CP', LASER, P(fx, fz, FH + 0.3), P(fx - 900.0, fz + 500.0, FH + 160.0), 0.9)                         # y su rayo, que barre la ciudad
print('FARO', FH, 'm')
# La catedral, a la izquierda: el cuerpo con su portada y la torre.
CX1, CZ = -14.0, -84.0
m_cat = marca()                                                                       # 11/12: a su tamaño, el doble que antes, desde su esquina de delante
CX0 = -34.0
cara('E', CATEDRAL, [P(CX0, CZ, 0.0), P(CX1, CZ, 0.0), P(CX1, CZ, 14.0), P(CX0, CZ, 14.0)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=V((0, -1, 0)))
caja('E', CANTERA, CX0, CX1, CZ - 34.0, CZ - 0.05, 0.0, 14.0, techo=AZOTEA, baldosa=4.0)
viga('E', CANTERA, CX0 - 5.0, CX0 + 1.0, CZ - 6.0, CZ + 0.4, 0.0, 26.0, u_m=4.0, v_rep=4.0, techo=CANTERA)       # la torre del campanario
torno('EV', PIEDRA, en(CX0 - 2.0, CZ - 2.8, 26.0), [(2.6, 0.0), (2.6, 3.0), (2.0, 4.6), (0.8, 6.0), (0.0, 6.6)], lados=8, tapas=(False, False))
barra('EV', ORO, P(CX0 - 2.0, CZ - 2.8, 32.6), P(CX0 - 2.0, CZ - 2.8, 34.6), 0.14)
torno('EV', PIEDRA, en((CX0 + CX1) / 2, CZ - 22.0, 14.0), [(5.0, 0.0), (5.0, 2.0), (4.4, 4.4), (2.6, 6.2), (0.0, 7.0)], lados=12, tapas=(False, False))   # la cúpula del crucero
crecer(m_cat, (CX1, CZ), 1.6)
# La fuente de la Vida, a la derecha: el vaso y el grupo de bronce.
QX, QZ = 26.0, -84.0
torno('P', CANTERA, en(QX, QZ), [(9.0, 0.0), (9.0, 0.7), (8.4, 0.7), (8.4, 0.3)], lados=24, u_rep=10, v_m=1.5, tapas=(False, False))
cara('EP', AGUA_F, [P(QX + 8.4 * math.cos(2 * math.pi * i / 24), QZ + 8.4 * math.sin(2 * math.pi * i / 24), 0.4) for i in range(24)], hacia=ARRIBA)
bloque('EV', PIEDRA, en(QX, QZ, 0.0), (3.0, 3.0, 2.0), mella=0.1)
elipsoide('EV', BRONCE, en(QX, QZ, 3.4), (0.7, 0.6, 1.5))                             # Neptuno
barra('EV', BRONCE, P(QX + 0.5, QZ, 3.6), P(QX + 1.1, QZ, 5.8), 0.08)                  # y su tridente
for k in range(4):
    a_ = math.pi / 2 * k + 0.6
    elipsoide('EV', BRONCE, en(QX + 2.4 * math.cos(a_), QZ + 2.4 * math.sin(a_), 2.0, -a_), (0.5, 1.1, 0.7))   # los caballos

comprobar_paso(('E', 'EP', 'P', 'EV', 'GN'))

# ==================================================================================
# 4. LO QUE SOLO SE VE EN EL VUELO: LA CIUDAD Y EL CERRO DE LA SILLA
# ==================================================================================
for s in (-1, 1):                                                                    # las avenidas que flanquean la plaza
    x0, x1 = min(s * MX, s * (MX + 16.0)), max(s * MX, s * (MX + 16.0))
    suelo('G', CALZADA, x0, x1, -1500.0, 1500.0, 0.0, carriles=(x0, 4.0, 'z'))
    suelo('G', SOLAR, min(s * (MX + 16.0), s * 1500.0), max(s * (MX + 16.0), s * 1500.0), -1500.0, 1500.0, 0.0, 8.0)
suelo('G', SOLAR, -MX, MX, -1500.0, MZ0, 0.0, 8.0)
suelo('G', SOLAR, -MX, MX, MZ1, 1500.0, 0.0, 8.0)
n_ed = 0
for gx in np.arange(-1250.0, 1250.0, 42.0):
    for gz in np.arange(-900.0, 1250.0, 42.0):
        cx, cz = gx + 21 + random.uniform(-5, 5), gz + 21 + random.uniform(-5, 5)
        if (abs(cx) < MX + 34.0 and MZ0 - 20.0 < cz < MZ1 + 20.0) or random.random() < 0.2:
            continue
        a = random.uniform(11.0, 15.0)
        # Con el sol tan bajo, lo que queda a la espalda y a la derecha (de donde viene) da sombras de cien
        # metros: las torres, solo por delante; de ese lado, casas bajas.
        del_sol = cz > -150.0 and cx > -60.0
        if cz < -200.0 and abs(cx) < 420.0 and cx > -40.0 and random.random() < 0.3:
            caja('T', random.choice(TORRES), cx - a, cx + a, cz - a, cz + a, 0.0, random.uniform(50.0, 150.0), techo=AZOTEA, baldosa=17.0)
        else:
            caja('T', random.choice(FACHADAS), cx - a, cx + a, cz - a, cz + a, 0.0, random.choice([6, 9, 12]) if del_sol else random.choice([9, 12, 15, 21, 27]), techo=AZOTEA)
        n_ed += 1
print('EDIFICIOS', n_ed)
# El Cerro de la Silla: los dos picos y la silla entre ellos, al sureste (detrás del Faro, a la izquierda).
SX, SZ = -500.0, -1700.0
monte('T', SILLA, SX - 330.0, SZ, 420.0, 560.0, y0=0.0, seg=16, anillos=6, pico=1.25)       # el pico norte, el más alto y afilado
monte('T', SILLA, SX + 300.0, SZ + 40.0, 400.0, 500.0, y0=0.0, seg=16, anillos=6, pico=1.2)  # el pico sur
monte('T', SILLA, SX - 20.0, SZ + 20.0, 520.0, 330.0, y0=0.0, seg=16, anillos=5, pico=0.8)   # la silla
monte('T', SILLA, SX + 80.0, SZ + 200.0, 900.0, 170.0, y0=0.0, seg=18, anillos=4, pico=0.7)  # las faldas
for cx, cz, radio, alto in ((1500.0, -1700.0, 900.0, 300.0), (-1900.0, -600.0, 900.0, 260.0), (1900.0, 600.0, 900.0, 320.0), (600.0, 2200.0, 1100.0, 280.0)):   # la Sierra Madre, alrededor
    monte('T', MONTE_L, cx, cz, radio, alto, y0=0.0, seg=18, anillos=5, pico=0.9)

cupula('CP', CIELO, 3300.0, 0.0, -80.0)

# ==================================================================================
# 5. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'P': ('luzS-pista', 'atlas', 'luzS'),
        'E': ('luzE', 'atlas', 'luzE'),
        'GN': ('luzG-cerca', 'planta', 'luzG'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-monterrey', ['P', 'E', 'GN', 'EV', 'EP']), ('lugar-monterrey-ciudad', ['G', 'T', 'CP'])],
    # Amanecer: como el de Cnosos (sol dorado y fuerte, cielo flojo).
    sol_hacia=SOL, sol_color=(1.0, 0.7, 0.46), sol_fuerza=6.5, sol_ancho=4.0, cielo_fuerza=0.18, cielo_altura=8, cielo_giro=160,
    escala=0.8, satura=1.0, no_alumbran=('CP',), suaves=('monte-silla', 'monte-lejos'), fundir=True)
