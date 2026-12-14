# Valencia: la Ciudad de las Artes y las Ciencias, hecha en Blender (02/10/2026).
#   blender -b -P herramientas/blender/lugar_valencia.py              (entero)
#   blender -b -P herramientas/blender/lugar_valencia.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_valencia.py -- --reusar  (retocar la luz)
#
# Isidro: «te falta Valencia; antes estaba más o menos bien, con la Ciudad de las
# Ciencias y las Artes; rehazlo con Blender igual que Madrid». Eligió: se juega en
# el PASEO ENTRE ESTANQUES, los alienz llegan ANDANDO desde el fondo (salen del
# Palau), DE DÍA con sol y cinemática LARGA como la de Madrid.
#
# Cómo es de verdad: el conjunto ocupa el viejo cauce del Turia, hundido unos
# metros respecto a la ciudad. Mirando río arriba (noroeste), que es hacia donde
# mira el juego:
#   · al fondo, el Palau de les Arts: el casco blanco con sus dos cáscaras y la
#     pluma por encima;
#   · delante, el puente de Monteolivete cruzando el cauce;
#   · el Hemisfèric, el ojo, metido en su estanque (aquí, a la izquierda);
#   · el Museu de les Ciències, el esqueleto blanco de costillas, a la derecha y a
#     lo largo;
#   · l'Umbracle, la hilera de arcos con palmeras, a la izquierda del todo;
#   · a la espalda, el puente de l'Assut de l'Or (el del mástil), el Àgora azul y
#     l'Oceanogràfic.
#
# Jugando, en un móvil en vertical, solo cabe hasta x ≈ 12 a mitad del campo y 20
# al fondo: se ve el paseo, el agua turquesa a los dos lados, el pie de las
# costillas del Museo, la punta del Hemisfèric y, al fondo, el puente y la puerta
# del Palau por donde salen. Lo demás lo enseña el vuelo de llegada.
#
# Dos modelos: `lugar-valencia.glb` (lo que rodea al campo: se ve toda la partida)
# y `lugar-valencia-ciudad.glb` (el resto: solo en el vuelo). La luz, horneada
# (ver horneado.py).

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import *

SOL = (-0.55, 0.78, 0.36)               # hacia el sol: alto, a la izquierda y algo a la espalda
iniciar('valencia', 1998, eje=(0.0, -60.0), encendidas=0.0, reflejo=(0.05, 0.1, 0.18))

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
def tex_blanco ():
    """El trencadís: blanco roto en teselas irregulares."""
    Hh = W = 256
    a = lienzo(Hh, W, (0.93, 0.93, 0.91)) + ruido(Hh, W, 0.03)[..., None]
    yy, xx = np.mgrid[0:Hh, 0:W]
    for paso, fuerza in ((16, 0.07), (37, 0.04)):
        dx = (H.E.rng.random(W) * 6).astype(int)
        dy = (H.E.rng.random(Hh) * 6).astype(int)
        a[((yy + dx[xx]) % paso) == 0] *= 1 - fuerza
        a[((xx + dy[yy]) % paso) == 0] *= 1 - fuerza
    return guardar('blanco', a)

def tex_losa ():
    a = lienzo(256, 256, (0.8, 0.79, 0.76)) + ruido(256, 256, 0.05)[..., None]
    for i in range(2):                                           # cada losa, con su tono
        for j in range(2):
            a[i * 128:(i + 1) * 128, j * 128:(j + 1) * 128] *= 0.95 + 0.1 * random.random()
    for k in range(0, 256, 128):
        a[k:k + 2] *= 0.82; a[:, k:k + 2] *= 0.82
    for k in range(64, 256, 128):                                # la junta fina de en medio
        a[k:k + 1] *= 0.93; a[:, k:k + 1] *= 0.93
    return guardar('losa', a)

def tex_agua ():
    Hh = W = 256
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    u, v = xx / W, yy / Hh
    onda = np.zeros((Hh, W), np.float32)
    for fx, fy, f in ((3, 2, 0.0), (5, 7, 1.3), (8, 3, 2.1)):
        onda += np.abs(np.sin(2 * np.pi * (u * fx + v * fy) + f + 1.5 * np.sin(2 * np.pi * (u * fy - v * fx))))
    reflejo = np.clip(1 - onda / 1.5, 0, 1) ** 3                   # las líneas de luz del fondo
    hondo = ruido(Hh, W, 0.08)
    a = np.stack([0.08 + hondo * 0.3 + 0.55 * reflejo, 0.5 + hondo + 0.42 * reflejo, 0.58 + hondo + 0.36 * reflejo], axis=-1)
    return guardar('agua', a, 88)

BLANCO = material('blanco', tex_blanco(), rug=0.5)
BLANCO_SUCIO = material('blanco-sombra', imagen_de(BLANCO), tinte=0xd9dade, rug=0.6)
LOSA = material('losa', tex_losa(), rug=0.85)
LOSA_GRIS = material('losa-gris', imagen_de(LOSA), tinte=0xb4b8bd, rug=0.85)
AGUA = material('agua', tex_agua(), rug=0.1)
VIDRIO_MUSEO = material('vidrio-museo', tex_vidrio('vidrio-museo', (0.16, 0.27, 0.36), montante=(0.86, 0.87, 0.88)), rug=0.2)
COSTILLAS = material('costillas', tex_nervios('costillas', (0.92, 0.92, 0.9), (0.12, 0.2, 0.28), paso=32, ancho=20, forjado=False), rug=0.4)
TERRAZAS = material('terrazas', tex_oficina('terrazas', (0.92, 0.92, 0.9), (0.12, 0.17, 0.24)))
AZUL = material('agora', tex_nervios('agora', (0.08, 0.2, 0.55), (0.88, 0.9, 0.94), paso=64, ancho=6, forjado=False), rug=0.4)
NEGRO = material('negro', color=(0.012, 0.014, 0.02))
AZULEJO = material('trencadis-azul', imagen_de(BLANCO), tinte=0x7fb6d4, rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
BRASA = material('brillo-brasa', color=(1.0, 0.3, 0.05), emite=2.5)
PIEL = material('ninot', color=(0.72, 0.42, 0.28), rug=0.6)
PELO_F = material('ninot-pelo', color=(0.06, 0.03, 0.015), rug=0.6)
HORMIGON = material('hormigon', de_polyhaven('concrete_floor_worn_001', 512, 0xb9b6ae))
CALZADA = material('calzada', tex_calzada(), rug=0.95)
ACERA = material('acera', de_polyhaven('pavement_02', 512, 0xa9a49a), rug=0.9)
PARQUE = material('parque', de_polyhaven('leafy_grass', 512, 0x56773a), rug=1.0)
AZOTEA = material('azotea', tex_azotea((0.5, 0.42, 0.36)))
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.80, 0.88, 0.95)), (0.07, (0.72, 0.84, 0.95)), (0.25, (0.45, 0.68, 0.93)), (0.6, (0.24, 0.48, 0.86)), (1.0, (0.14, 0.34, 0.74))],
    (SOL[0], SOL[2]), 0.55, (0.25, 0.22, 0.15), ((1.0, 1.0, 1.0), (0.93, 0.95, 0.98)), cuanta_nube=0.2), emite=1.0)
HOJAS = [material(f'hojas-{i}', color=c, rug=1.0) for i, c in enumerate([(0.14, 0.3, 0.09), (0.18, 0.36, 0.1), (0.24, 0.4, 0.13)])]
PALMA = [material(f'palma-{i}', color=c, rug=1.0) for i, c in enumerate([(0.2, 0.38, 0.12), (0.26, 0.42, 0.14)])]
TRONCO = material('tronco', color=(0.32, 0.25, 0.18))
COCHES = [material(f'coche-{i}', color=c, rug=0.35) for i, c in enumerate([(0.8, 0.81, 0.83), (0.12, 0.12, 0.13), (0.55, 0.1, 0.08), (0.12, 0.2, 0.45), (0.85, 0.83, 0.77)])]
LUNA = material('coche-luna', color=(0.05, 0.07, 0.1), rug=0.2)
F_PISOS = ([material(f'f-crema-{i}', tex_crema(f'crema-{i}', c, 0.75)) for i, c in enumerate([(0.86, 0.8, 0.68), (0.9, 0.88, 0.84), (0.8, 0.7, 0.58)])]
           + [material(f'f-ladrillo-{i}', tex_ladrillo(f'ladrillo-{i}', c)) for i, c in enumerate([(0.62, 0.38, 0.27), (0.72, 0.52, 0.38)])])
F_TORRE = [material('f-oficina-0', tex_oficina('oficina-0', (0.9, 0.89, 0.86), (0.12, 0.18, 0.26))),
           material('f-vidrio-0', tex_vidrio('vidrio-0', (0.14, 0.24, 0.34)), rug=0.2),
           material('f-vidrio-1', tex_vidrio('vidrio-1', (0.2, 0.3, 0.34)), rug=0.2)]
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. LO QUE RODEA AL CAMPO (se ve toda la partida)
# ==================================================================================
# Grupos: S el paseo (luz del juego) · E los edificios y el agua · GN el césped del
# cauce · EP lo que no lleva luz. Y para el vuelo: C, G, T y CP.
config_suelo(-1400, 1400, -1500, 1300, (-330, 330), (-420, 340))
PASEO, BORDE = 8.8, 9.3                 # medio ancho del paseo y canto del estanque
Z_CERCA, Z_PUERTA = 34.0, -124.0

# --- el paseo (rehecho el 14/12: losas de verdad, gastadas, con sus restos) ------------
PX, PZ0_, PZ1_ = PASEO, -64.0, 12.0
def losado (Hh, W, kx, mx, mz):
    """El paseo: losa clara grande a matajunta, la cenefa gris de los cantos y una banda cada catorce metros."""
    a, d, n = losas(Hh, W, kx, Hh / (mz[-1, 0] - mz[0, 0]), 1.6, 0.8, (0.8, 0.76, 0.68), 0.03, 0.2)
    a = desgaste(a, 0.26)
    fina = tejar(foto('concrete_floor_worn_001', 512, 0xd8d0c0, 0.8), Hh, W)
    a = a * 0.55 + a * fina * 0.62
    gris = np.clip((np.abs(mx) - 7.55) * 20, 0, 1)
    gris = np.maximum(gris, np.clip((0.42 - np.abs((mz + 700.0) % 14.0 - 7.0)) * 14, 0, 1))[..., None]
    return a * (1 - 0.42 * gris * np.array((1.0, 0.92, 0.84), np.float32))
def tex_pista ():
    Hh, W = 3072, 1024
    q = Huellas(np.zeros((Hh, W, 3), np.float32), -PX, PX, PZ0_, PZ1_)
    mx, mz = q.malla()
    a = losado(Hh, W, q.kx, mx, mz)
    lisa = a.copy()
    q.a = a
    # Lo que salpica el estanque: el canto siempre mojado, con su verdín, y charcos que entran.
    moja = np.clip((np.abs(mx) - 6.9 + 2.6 * (nube(Hh, W, 26, 7) - 0.45)) / 0.5, 0, 1)
    a *= (1 - moja[..., None] * np.array((0.34, 0.26, 0.2), np.float32))
    for x, z, r_, f in ((-5.4, -17.0, 1.2, 0.8), (5.0, -35.0, 1.4, 0.7), (-4.4, -52.0, 1.1, 1.2), (3.0, -8.0, 0.8, 1.0)):
        q.tinta(x, z, r_, (0.42, 0.52, 0.58), 0.7, f); q.tinta(x + 0.15, z, r_ * 0.65, (0.62, 0.76, 0.86), 0.5, f)
    for _ in range(13):
        q.grieta(random.uniform(-7, 7), random.uniform(PZ0_, PZ1_), random.random() * 6.28, random.uniform(1.0, 4.0), 0.4, 0.03)
    for x, z, r_ in ((4.6, -22.0, 1.5), (-3.4, -41.0, 1.4), (2.0, -57.0, 1.1), (-6.0, -4.0, 0.9)):
        q.quemado(x, z, r_)
    q.pisadas(160, -6, 6); q.rastro(9, -6, 6)
    q.rodadas(lambda z: -2.0 + 3.0 * np.sin(z / 15.0), k=0.6, taco=False)
    # Es tierra de mascletàs: el papel rojo de los petardos, en corros y llevado por el viento.
    rojo = ((0.66, 0.1, 0.08), (0.74, 0.16, 0.1), (0.5, 0.07, 0.07), (0.8, 0.62, 0.4))
    q.motas(900, rojo)
    for x, z in ((4.6, -22.0), (-6.0, -4.0), (6.4, -48.0)):
        for _ in range(260):
            q.tinta(random.gauss(x, 1.4), random.gauss(z, 1.6), random.uniform(0.03, 0.07), random.choice(rojo), 0.9)
    q.motas(500, ((0.3, 0.4, 0.14), (0.5, 0.46, 0.16), (0.34, 0.26, 0.12)), 5.0, 8.6); q.motas(500, ((0.3, 0.4, 0.14), (0.5, 0.46, 0.16), (0.34, 0.26, 0.12)), -8.6, -5.0)
    return guardar('pista', np.clip(fundir_puntas(q.a, lisa, mz, PZ0_, PZ1_), 0, 1), 88)
def tex_paseo ():
    Hh, W = 768, 512
    q = Huellas(np.zeros((Hh, W, 3), np.float32), -PX, PX, 0.0, 28.0)
    mx, mz = q.malla()
    return guardar('paseo', np.clip(losado(Hh, W, q.kx, mx, mz), 0, 1), 86)
PISTA = material('pista', tex_pista(), rug=0.9)
PASEO_M = material('paseo', tex_paseo(), rug=0.9)
rect('P', PISTA, -PX, PX, PZ0_, PZ1_, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
for z0, z1 in ((Z_PUERTA, -94.0), (-94.0, PZ0_), (PZ1_, Z_CERCA)):
    rect('P', PASEO_M, -PX, PX, z0, z1, 0.0, uvs=[(0, (PZ1_ - z1) / 28), (1, (PZ1_ - z1) / 28), (1, (PZ1_ - z0) / 28), (0, (PZ1_ - z0) / 28)])
# Isidro (02/10): «ponla un poco más dentro del agua, aquí no queda bien
# ajustada»: el aro de la base (radio 3,9) se salía de la plataforma y pisaba el
# canto y una farola. Ahora va más adentro y más al fondo —donde la pantalla del
# móvil es más ancha y sigue viéndose—, con la plataforma a su medida y sin
# canto, banco ni farola en ese tramo.
BASE, R_BASE = (-12.6, -44.0), 4.9
FALLA, MUELLE = (12.9, -51.0), (-12.6, -27.5)
def redondel (x, z, r, mat, n=24):
    disco = [(x + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    cara('P', mat, [P(a, b, 0.02) for a, b in disco], hacia=ARRIBA, baldosa=4.0)
    for i in range(n):                   # el canto de la plataforma
        (ax, az), (bx, bz) = disco[i], disco[(i + 1) % n]
        if min(abs(ax), abs(bx)) > BORDE:
            cara('E', BLANCO, [P(ax, az, -0.3), P(bx, bz, -0.3), P(bx, bz, 0.02), P(ax, az, 0.02)], hacia=V((ax + bx - 2 * x, -(az + bz - 2 * z), 0)), baldosa=4)
redondel(*BASE, R_BASE, LOSA); redondel(*FALLA, 3.5, LOSA)
for i in range(24):
    a0, a1 = 2 * math.pi * i / 24, 2 * math.pi * (i + 1) / 24
    cara('EP', VERDE, [P(BASE[0] + r * math.cos(a_), BASE[1] + r * math.sin(a_), 0.05) for r, a_ in ((4.5, a0), (4.5, a1), (4.3, a1), (4.3, a0))], hacia=ARRIBA)

# --- los estanques --------------------------------------------------------------
POZA_X, POZA_Z = 58.0, -104.0
def tex_estanque ():
    """El agua entera de un lado: el fondo de gresite, las líneas de luz, más claro en los cantos y el blanco de los edificios estirado."""
    W, Hh = 640, 1664
    mx, mz = np.meshgrid(BORDE + np.arange(W) / W * (POZA_X - BORDE), POZA_Z + np.arange(Hh) / Hh * (26 - POZA_Z))
    onda = np.zeros((Hh, W), np.float32)
    tx, tz = mx + 1.6 * np.sin(mz / 3.1) + 2.0 * nube(Hh, W, 40, 16), mz + 1.5 * np.sin(mx / 2.7) + 2.0 * nube(Hh, W, 44, 18)
    for fx, fz, f in ((0.9, 0.5, 0.0), (-0.5, 1.1, 1.3), (1.3, -0.8, 2.1)):
        onda += np.abs(np.sin(tx * fx + tz * fz + f))
    luz = np.clip(1 - onda / 1.25, 0, 1) ** 2 * (0.4 + 0.9 * nube(Hh, W, 14, 6))
    hondo = np.clip(np.minimum(np.minimum(mx - BORDE, POZA_X - mx), np.minimum(mz - POZA_Z, 26 - mz)) / 5.0, 0, 1)[..., None]
    a = np.array((0.36, 0.72, 0.72), np.float32) * (1 - hondo) + np.array((0.1, 0.5, 0.6), np.float32) * hondo
    a = a * (0.82 + 0.36 * nube(Hh, W, 22, 9))[..., None]
    a *= (1 - 0.07 * ((mx % 2.0 < 0.1) | (mz % 2.0 < 0.1)))[..., None]
    a += luz[..., None] * np.array((0.4, 0.42, 0.36), np.float32)
    refl = np.clip((nube(Hh, W, 420, 5) - 0.55) * 5, 0, 1) * np.clip((nube(Hh, W, 9, 4) - 0.5) * 4, 0, 1)
    a = a * (1 - 0.4 * refl[..., None]) + 0.4 * refl[..., None] * np.array((0.86, 0.93, 0.95), np.float32)
    return guardar('agua-estanque', np.clip(a, 0, 1), 86)
AGUA_E = material('agua-estanque', tex_estanque(), rug=0.1)
for lado in (-1, 1):
    for z0, z1 in ((POZA_Z, -64.0), (-64.0, -20.0), (-20.0, 26.0)):
        v0, v1 = 1 - (z1 - POZA_Z) / (26 - POZA_Z), 1 - (z0 - POZA_Z) / (26 - POZA_Z)
        q = [((lado * BORDE, z1), (0, v0)), ((lado * POZA_X, z1), (1, v0)), ((lado * POZA_X, z0), (1, v1)), ((lado * BORDE, z0), (0, v1))]
        cara('E', AGUA_E, [P(*p, -0.25) for p, _ in q], uvs=[u for _, u in q], hacia=ARRIBA)
    # el canto blanco, por dentro (junto al paseo) y por fuera
    huecos = [(BASE[1], 3.0)] if lado < 0 else [(FALLA[1], 1.6)]        # el canto se abre donde una plataforma se une al paseo
    fin = Z_CERCA
    for zc, h in huecos:
        caja('E', BLANCO, min(lado * PASEO, lado * BORDE), max(lado * PASEO, lado * BORDE), zc + h, fin, -0.3, 0.3, baldosa=4)
        fin = zc - h
    caja('E', BLANCO, min(lado * PASEO, lado * BORDE), max(lado * PASEO, lado * BORDE), POZA_Z, fin, -0.3, 0.3, baldosa=4)
    caja('E', BLANCO, lado * POZA_X, lado * (POZA_X + 1.2), POZA_Z - 1.2, 27.2, -0.3, 0.25, baldosa=4)
    caja('E', BLANCO, lado * BORDE, lado * POZA_X, 26, 27.2, -0.3, 0.25, baldosa=4)
    caja('E', BLANCO, lado * BORDE, lado * POZA_X, POZA_Z - 1.2, POZA_Z, -0.3, 0.25, baldosa=4)
# --- el cauce del Turia: jardín de verdad, con sendas que culebrean, campos y charcas ----
CX0, CX1, CZ0, CZ1 = -92.0, 92.0, -1000.0, 560.0
def tex_cauce ():
    W, Hh = 1024, 4096
    mx, mz = np.meshgrid(CX0 + np.arange(W) / W * (CX1 - CX0), CZ0 + np.arange(Hh) / Hh * (CZ1 - CZ0))
    a = a_manchas(tejar(foto('leafy_grass', 256, 0x6d8a3c, 0.8), Hh, W), tejar(foto('sparse_grass', 256, 0x93924e, 0.8), Hh, W), 70, 12)
    a = a * (0.78 + 0.44 * nube(Hh, W, 110, 16))[..., None]
    albero, blanca = np.array((0.78, 0.62, 0.4), np.float32), np.array((0.82, 0.79, 0.72), np.float32)
    def pinta (m, color):
        nonlocal a
        m = np.clip(m, 0, 1)[..., None]
        a = a * (1 - m) + color * (0.9 + 0.2 * nube(Hh, W, 300, 60))[..., None] * m
    jardin = (mz < -232) | (mz > 62)
    for c, w in ((34 * np.sin(mz / 61.0) + 18 * np.sin(mz / 23.0), 2.4), (-46 * np.sin(mz / 83.0 + 1.0), 1.8), (62 + 14 * np.sin(mz / 40.0), 2.2), (-64 + 12 * np.sin(mz / 47.0 + 2), 2.2)):
        pinta((w - np.abs(mx - c)) * 2.5 * jardin, albero)
    for z in list(range(-960, -240, 92)) + [240, 330, 430]:                              # las sendas que cruzan, en diagonal
        pinta((1.7 - np.abs(mz - z - 0.35 * mx - 8 * np.sin(mx / 19.0 + z))) * 2 * jardin, albero)
    for cx, cz, r in ((-30, -300, 15), (28, -430, 17), (-20, -620, 18), (30, -800, 16)):  # glorietas y charcas
        d = np.hypot(mx - cx, (mz - cz) * 0.9) + 2.4 * np.sin(np.arctan2(mz - cz, mx - cx) * 3 + cz)
        pinta((r + 3 - d) * 2, albero); pinta((r - d) * 2, np.array((0.2, 0.44, 0.46), np.float32))
    for cx, cz, w, h in ((30, -360, 22, 36), (-34, -480, 22, 36), (32, -700, 22, 36)):    # campos de fútbol con sus rayas
        dx, dz = np.abs(mx - cx) / w, np.abs(mz - cz) / h
        den = (np.maximum(dx, dz) < 1)
        pinta(den * 1.0, np.array((0.3, 0.5, 0.2), np.float32) if cz != -480 else np.array((0.6, 0.3, 0.2), np.float32))
        raya = den & ((np.abs(dx - 0.95) < 0.02) | (np.abs(dz - 0.97) < 0.012) | (np.abs(mz - cz) < 0.4) | (np.abs(np.hypot(mx - cx, mz - cz) - 6) < 0.3))
        pinta(raya * 0.8, np.array((0.95, 0.95, 0.9), np.float32))
    # Junto a los estanques, el enlosado blanco de la Ciudad de las Artes.
    cerca_ = (mz > -232) & (mz < 62)
    pinta(((np.abs(mx) > 58.5) & (np.abs(mx) < 67)) * cerca_ * 1.0, blanca); pinta(((mz > 26) & (mz < 36)) * 1.0, blanca); pinta(((mz > 100) & (mz < 205)) * np.clip((74 - np.abs(mx + 6 * np.sin(mz / 12.0))) * 0.8, 0, 1), blanca)
    pinta((np.abs(mx) < BORDE) * ((mz < Z_PUERTA) & (mz > -232)) * 1.0, blanca)
    pinta((1.6 - np.abs(mx - 5 * np.sin(mz / 9.0) * np.clip(1 - np.abs(mx) / 200, 0, 1) - np.sign(mx) * 78)) * 2 * cerca_, albero)
    return guardar('cauce', np.clip(a, 0, 1), 84)
CAUCE = material('cauce', tex_cauce(), rug=1.0)
RECT_C = (CX0, CX1, CZ0, CZ1)
suelo_grande('GN', CAUCE, (-92, 92, -420, 60), RECT_C, 46.0, -0.32)

# --- lo que hay en el canto y en el agua ---------------------------------------------
for k, z in enumerate(np.arange(21.0, -118.0, -7.0)):
    for lado in (-1, 1):
        zc, r = (BASE[1], 6.4) if lado < 0 else (FALLA[1], 4.6)
        z2 = float(z) + random.uniform(-0.7, 0.7)
        if abs(z2 - zc) < r:
            continue
        if k % 2 == (lado < 0):                                                           # el banco ondulado de trencadís, o el macetón con su naranjo
            m4 = en(lado * 8.24, z2, 0.0, random.uniform(-0.02, 0.02))
            for i in range(6):
                t0, t1 = -2.2 + 4.4 * i / 6, -2.2 + 4.4 * (i + 1) / 6
                o0, o1 = 0.13 * math.sin(t0 * 1.7), 0.13 * math.sin(t1 * 1.7)
                for (a0, b0, c0), (a1, b1, c1), n_ in (((-0.42, 0, 0.0), (-0.46, 0, 0.46), (-1, 0, 0)), ((0.42, 0, 0.0), (0.46, 0, 0.46), (1, 0, 0)), ((-0.46, 0, 0.46), (0.46, 0, 0.46), (0, 0, 1))):
                    cara('P', BLANCO if i % 3 else AZULEJO, [m4 @ V((a0 + o0, t0, c0)), m4 @ V((a1 + o0, t0, c1)), m4 @ V((a1 + o1, t1, c1)), m4 @ V((a0 + o1, t1, c0))], hacia=V(n_), baldosa=2.0)
        else:
            torno('P', BLANCO, en(lado * 8.25, z2), [(0.4, 0), (0.6, 0.3), (0.66, 0.6), (0.56, 0.62), (0.5, 0.5)], lados=12, u_rep=3, tapas=(False, True))
            naranjo('EV', lado * 8.75, z2, 0.5, random.uniform(0.66, 0.8), 12, 2 if z > -70 else 1)
        if k % 2 == 0:
            barra('EV', BLANCO, P(lado * 9.05, z2 - 3.4, 0.3), P(lado * 9.05, z2 - 3.4, 5.2), 0.16)
            barra('EV', BLANCO, P(lado * 9.05, z2 - 3.4, 5.2), P(lado * 8.2, z2 - 3.4, 5.5), 0.14)
def piragua (x, z, giro, mat, vuelco=0.0):
    m4 = en(x, z, -0.2, giro, (0.0, vuelco))
    q = lambda a, b, c: m4 @ V((a, b, c))
    sec = [(0.0, -1.7, 0.34), (0.2, -1.2, 0.26), (0.36, 0, 0.22), (0.2, 1.2, 0.26), (0.0, 1.7, 0.34)]
    for (w0, b0, h0), (w1, b1, h1) in zip(sec, sec[1:]):
        for s in (-1, 1):
            cara('EV', mat, [q(s * w0, b0, h0), q(s * w1, b1, h1), q(0, b1, -0.1), q(0, b0, -0.1)], hacia=m4.to_3x3() @ V((s, 0, -0.5)))
            cara('EV', mat, [q(s * w0, b0, h0), q(s * w1, b1, h1), q(0, b1, h1 + 0.05), q(0, b0, h0 + 0.05)], hacia=ARRIBA)
    cubo('EV', mt('v-hueco'), q(0, 0, 0.27), (0.36, 0.7, 0.06), giro)
for x, z, g, c in ((-10.6, -33.0, 0.3, 5), (-11.8, -34.6, 0.9, 3), (-11.0, -54.0, -0.5, 4), (10.8, -38.0, 0.4, 3), (12.2, -60.0, 1.2, 1), (10.7, -20.0, -0.2, 5), (11.6, -71.0, 0.7, 4), (-10.8, -14.0, 0.4, 1)):
    piragua(x, z, g, mt(f'v-tela-{c}'), random.uniform(-0.1, 0.1))
for x, z, r, c in ((-12.0, -31.0, 1.0, 0), (12.0, -32.0, 1.1, 4), (13.6, -43.0, 1.1, 5), (-11.5, -58.0, 0.9, 3), (17.0, -20.0, 1.1, 0), (-20.0, -24.0, 1.1, 5), (22.0, -60.0, 1.1, 3)):   # las bolas flotantes del estanque
    for i in range(8):
        a0, a1 = i / 8 * 6.283, (i + 1) / 8 * 6.283
        for j in range(4):
            f0, f1 = -0.45 + j * 0.5, min(1.5708, -0.45 + (j + 1) * 0.5)
            p = lambda a_, f_: P(x + r * math.cos(f_) * math.cos(a_), z + r * math.cos(f_) * math.sin(a_), r * 0.2 + r * math.sin(f_))
            q = [p(a0, f0), p(a1, f0), p(a1, f1)] + ([p(a0, f1)] if f1 < 1.57 else [])
            cara('EV', mt(f'v-tela-{c}') if i % 2 else mt('v-blanco'), q, hacia=V((math.cos((a0 + a1) / 2), -math.sin((a0 + a1) / 2), f0 + 0.3)))
coche_vivo('EV', 12.4, -27.0, 1.0, -0.75, mt('v-blanco'), None, vuelco=(0.28, 0.1))          # un taxi de Valencia, en el agua
escombro('EV', [HORMIGON], 10.8, -13.0, 1.4, 12, -0.3)
# LA FALLA: alguien la plantó antes de la invasión y quedó a medio quemar.
FX, FZ = FALLA
CARBON = material('carbon', color=(0.012, 0.01, 0.01), rug=1.0)
for k, (w, h0, h1, c) in enumerate(((3.0, 0.0, 0.7, 1), (2.4, 0.7, 1.2, 3), (1.7, 1.2, 1.6, 4))):
    for i in range(8):
        a0, a1 = i / 8 * 6.283 + 0.39, (i + 1) / 8 * 6.283 + 0.39
        q = [P(FX + w * math.cos(a_), FZ + w * math.sin(a_), h) for a_, h in ((a0, h0), (a1, h0), (a1, h1), (a0, h1))]
        cara('EV', CARBON if (i + k) % 8 in (6, 7) else (mt(f'v-tela-{c}') if i % 2 else mt('v-blanco')), q, hacia=V((math.cos((a0 + a1) / 2), -math.sin((a0 + a1) / 2), 0)))
    torno('EV', mt('v-oro') if k else mt('v-blanco'), en(FX, FZ, h1 - 0.1), [(w * 1.04, 0), (w * 1.04, 0.1), (0, 0.11)], lados=8, tapas=(False, False))
torno('EV', mt('v-tela-5'), en(FX, FZ, 1.6), [(1.5, 0), (1.35, 0.6), (0.95, 1.5), (0.42, 2.1)], lados=14, tapas=(False, False))       # la falda de la fallera
torno('EV', mt('v-oro'), en(FX, FZ, 1.75), [(1.52, 0), (1.42, 0.35)], lados=14, tapas=(False, False))
m4 = en(FX, FZ, 1.75, -0.35)
q = lambda a, b, c: m4 @ V((a, b, c))
cara('EV', mt('v-blanco'), [q(-0.55, -1.5, 0.15), q(0.55, -1.5, 0.15), q(0.3, -0.62, 1.8), q(-0.3, -0.62, 1.8)], hacia=m4.to_3x3() @ V((0, -1, 0.4)))     # el delantal
elipsoide('EV', mt('v-tela-5'), m4 @ M.Translation(V((0, 0, 2.5))), (0.52, 0.42, 0.75), 2)
elipsoide('EV', PIEL, m4 @ M.Translation(V((0, 0, 3.75))), (0.5, 0.48, 0.6), 2)
elipsoide('EV', PELO_F, m4 @ M.Translation(V((0, 0.14, 3.92))), (0.55, 0.5, 0.56), 2)
for a_, b_, c_, r in ((-0.58, 0.02, 3.8, 0.24), (0.58, 0.02, 3.8, 0.24), (0, 0.6, 4.0, 0.34)):                                    # los tres moños
    elipsoide('EV', PELO_F, m4 @ M.Translation(V((a_, b_, c_))), (r, r, r), 2)
    elipsoide('EV', mt('v-oro'), m4 @ M.Translation(V((a_ * 1.1, b_ - 0.12, c_ + 0.06))), (r * 0.6, r * 0.5, r * 0.3), 1)
cara('EV', mt('v-oro'), [q(-0.5, 0.25, 4.3), q(0.5, 0.25, 4.3), q(0.42, 0.28, 4.95), q(0, 0.3, 5.15), q(-0.42, 0.28, 4.95)], hacia=m4.to_3x3() @ V((0, -1, 0)))       # la peineta
for s in (-0.19, 0.19):
    elipsoide('EV', mt('v-hueco'), m4 @ M.Translation(V((s, -0.46, 3.82))), (0.07, 0.04, 0.1), 1)
elipsoide('EV', mt('v-tela-0'), m4 @ M.Translation(V((0, -0.46, 3.5))), (0.15, 0.04, 0.05), 1)
barra('EV', mt('v-tela-5'), q(-0.45, 0, 2.9), q(-1.15, -0.3, 2.4), 0.3); barra('EV', PIEL, q(-1.15, -0.3, 2.4), q(-1.0, -0.9, 2.9), 0.2)
barra('EV', CARBON, q(0.45, 0, 2.9), q(1.0, 0.2, 2.5), 0.24)                                                                   # el brazo que ardió
for a_, c, h in ((2.5, 2, 1.7), (3.6, 1, 1.5), (1.7, 3, 1.4)):                                                                  # los ninots de abajo
    x, z = FX + 2.35 * math.cos(a_), FZ + 2.35 * math.sin(a_)
    torno('EV', mt(f'v-tela-{c}'), en(x, z, 0.7), [(0.36, 0), (0.28, h * 0.6)], lados=7)
    elipsoide('EV', PIEL if c != 2 else mt('mata-0'), en(x, z, 0.7 + h * 0.8), (0.27, 0.27, 0.32), 2)
    for s in (-0.1, 0.1):
        elipsoide('EV', mt('v-hueco'), en(x + s, z + 0.24, 0.74 + h * 0.8), (0.05, 0.04, 0.07), 1)
for _ in range(16):
    x, z = FX + random.uniform(-3, 2.8), FZ + random.uniform(-2.8, 2.8)
    if abs(x) > 9.6:
        barra('EV', CARBON, P(x, z, 0.05), P(x + random.uniform(-0.8, 0.8), z + random.uniform(-0.8, 0.8), random.uniform(0.1, 0.5)), 0.12)
for _ in range(9):
    an = random.uniform(-1.2, 0.6)
    cubo('EP', BRASA, P(FX + 1.9 * math.cos(an), FZ + 1.9 * math.sin(an), 1.25 + random.uniform(0, 0.3)), (0.2, 0.2, 0.08), an)
sacos('EV', -8.6, 2.4, 1.5); sacos('EV', 8.6, 1.8, 1.6)

# --- el Museu de les Ciències: el esqueleto de costillas, a la derecha ---------------
M0, M1 = 0.0, -100.0                    # de dónde a dónde, a lo largo
DX = -5.0                               # pegado al paseo: jugando se ve el pie de las costillas
# 20/10/2026: Isidro, «en Valencia los edificios se ven algo más pequeños de lo
# que deberían». El Museu crece un 45 % hacia fuera y hacia arriba desde su pie
# (`mu`): el pie de las costillas, que es lo que se ve jugando, no se mueve.
KM = 1.45
def mu (x, y):
    """Un punto del corte del Museu (x sin DX, y), crecido desde el pie."""
    return (21.0 + DX + (x - 21.0) * KM, y * KM)
PIE, HOMBRO, CUMBRE, ESPALDA, PIE_T = mu(21.0, 0.0), mu(16.5, 15.0), mu(31.0, 19.5), mu(47.0, 9.0), mu(50.0, 0.0)
def lado_museo (a, b, mat, hacia, baldosa_u=12.0, v=1.0):
    franja('E', mat, [(a[0], M0), (a[0], M1)], a[1], [(b[0], M0), (b[0], M1)], b[1], hacia, u_baldosa=baldosa_u, v0=0, v1=v, cerrada=False)
lado_museo(PIE, HOMBRO, VIDRIO_MUSEO, V((-1, 0, 0.2)), 12.0, 1.3)        # la fachada del paseo, inclinada hacia fuera
lado_museo(HOMBRO, CUMBRE, BLANCO, ARRIBA, 6.0, 3)
lado_museo(CUMBRE, ESPALDA, VIDRIO_MUSEO, V((0.5, 0, 1)), 12.0, 1.6)     # la gran cristalera del norte
lado_museo(ESPALDA, PIE_T, VIDRIO_MUSEO, V((1, 0, 0)), 12.0, 0.8)
for z, s in ((M0, 1), (M1, -1)):                                          # los dos testeros
    cara('E', VIDRIO_MUSEO, [P(x, z, y) for x, y in (PIE, HOMBRO, CUMBRE, ESPALDA, PIE_T)], hacia=V((0, -s, 0)), baldosa=12.0)
MODULO = 4.0
for k in range(int((M0 - M1) / MODULO) + 1):
    z = M0 - k * MODULO
    # la costilla inclinada de la fachada, con su jabalcón, y la del lado norte
    # (lo fino lleva la luz en los vértices: en el atlas cada barra sería un píxel)
    barra('EV', BLANCO, P(mu(23.0, -0.3)[0], z, -0.3), P(mu(15.6, 16.0)[0], z, mu(15.6, 16.0)[1]), 0.95 * KM)
    barra('EV', BLANCO, P(mu(19.4, 7.8)[0], z, mu(19.4, 7.8)[1]), P(mu(23.5, 17.3)[0], z, mu(23.5, 17.3)[1]), 0.6 * KM)
    barra('EV', BLANCO, P(mu(52.0, -0.3)[0], z, -0.3), P(mu(47.4, 9.8)[0], z, mu(47.4, 9.8)[1]), 0.8 * KM)
    # la espina del tejado: una aleta blanca que sigue la cubierta
    for (a, b) in (((15.6, 16.0), (31.0, 21.6)), ((31.0, 21.6), (47.6, 10.0))):
        barra('EV', BLANCO, P(mu(*a)[0], z, mu(*a)[1]), P(mu(*b)[0], z, mu(*b)[1]), 0.55 * KM)
# las galerías: dos líneas blancas a lo largo de la fachada
for (x, y) in (mu(19.2, 5.2), mu(17.8, 10.4)):
    caja('E', BLANCO, x - 1.3, x + 0.4, M1, M0, y - 0.22, y + 0.22, baldosa=4)
# --- l'Hemisfèric: el ojo, a la izquierda ------------------------------------------
# Un 30 % más grande (20/10): su canto de dentro sigue en x = -12, lejos del
# paseo y de la base; crece hacia fuera y a lo largo (sin llegar al puente).
HC, HA, HB, HH = (-12.0 - 13.0 * 1.3, -70.0), 25.0 * 1.3, 13.0 * 1.3, 12.5 * 1.3
def casco (centro, a, b, alto, nt, nf, exp_w=0.75, exp_h=0.6, t0=-1.0, t1=1.0, punta=1.0):
    """Filas de puntos de un casco alargado según z: fila = sección, de un lado a otro."""
    filas = []
    for i in range(nt + 1):
        t = t0 + (t1 - t0) * i / nt
        w = b * max(0.0, 1 - t * t) ** exp_w
        hh = alto * max(0.0, 1 - t * t) ** exp_h
        fila = []
        for j in range(nf + 1):
            f = math.pi * j / nf
            fila.append(P(centro[0] + w * math.cos(f), centro[1] + a * t, hh * math.sin(f) ** punta))
        filas.append(fila)
    return filas
def trozo (filas, j0, j1):
    return [f[j0:j1 + 1] for f in filas]
def hacia_fuera_de (centro):
    c = P(centro[0], centro[1])
    return lambda p: V((p.x - c.x, (p.y - c.y) * 0.15, p.z + 0.5))
ojo = casco(HC, HA, HB, HH, 18, 12)
malla('E', COSTILLAS, trozo(ojo, 0, 4), hacia_fuera_de(HC), u_rep=1, v_rep=2.5, girar=True)   # el párpado de cristal, a un lado
malla('E', BLANCO, trozo(ojo, 4, 8), hacia_fuera_de(HC), u_rep=2, v_rep=8)                      # la cáscara blanca de arriba
malla('E', COSTILLAS, trozo(ojo, 8, 12), hacia_fuera_de(HC), u_rep=1, v_rep=2.5, girar=True)
# el canto de la cáscara: dos arcos blancos gruesos de punta a punta
for j in (4, 8):
    for a, b in zip([f[j] for f in ojo], [f[j] for f in ojo][1:]):
        barra('EV', BLANCO, a, b, 0.9)

# --- el puente de Monteolivete, cruzando el cauce delante del Palau -----------------
PZ0, PZ1, PY = -114.0, -106.0, 6.4
caja('E', HORMIGON, -92, 92, PZ0, PZ1, PY, PY + 1.1, techo=CALZADA, baldosa=6, tapa_abajo=True)
for x in (-76, -44, -13, 13, 44, 76):
    caja('E', BLANCO, x - 1.1, x + 1.1, PZ0 + 1.5, PZ1 - 1.5, -0.3, PY, baldosa=4)
for z in (PZ0, PZ1):
    caja('E', BLANCO, -92, 92, z - 0.15, z + 0.15, PY + 1.1, PY + 1.9, baldosa=4)

# --- el Palau de les Arts, al fondo: de su puerta salen ------------------------------
KP = 1.4                                 # un 40 % más grande (20/10); la puerta, igual
PL = 90.0 * KP                           # largo
def palau (s, f):
    """s: de la proa (0) a la popa (1); f: de un lado (0) al otro (π)."""
    w = 24.0 * KP * math.sin(math.pi * (0.12 + 0.88 * s)) ** 0.7 if s < 1 else 0.0
    hh = 34.0 * KP * math.sin(math.pi * (0.15 + 0.85 * s)) ** 0.8 if s < 1 else 0.0
    return P(w * math.cos(f), Z_PUERTA - PL * s, hh * math.sin(f) ** 0.9)
NS, NF = 16, 14
hull = [[palau(i / NS, math.pi * j / NF) for j in range(NF + 1)] for i in range(NS + 1)]
PC = (0.0, Z_PUERTA - PL / 2)
malla('E', TERRAZAS, hull, hacia_fuera_de(PC), u_rep=1.2, v_rep=7, girar=True)      # el núcleo: terrazas y cristal
cara('E', TERRAZAS, hull[0], hacia=V((0, -1, 0)), baldosa=12.0)                     # la proa
# Las dos cáscaras blancas, separadas del núcleo: son lo que se reconoce.
def cascara (lado):
    filas = []
    for i in range(NS + 1):
        s = 0.02 + 0.96 * i / NS
        fila = []
        for j in range(7):
            f = math.radians(4 + 60 * j / 6 * (0.55 + 0.45 * math.sin(math.pi * s)))
            p = palau(s, f if lado > 0 else math.pi - f)
            fila.append(V((p.x * 1.1 + lado * 1.6, p.y, p.z * 1.06 + 0.4)))
        filas.append(fila)
    return filas
for lado in (-1, 1):
    malla('E', BLANCO, cascara(lado), V((lado, 0, 0.3)), u_rep=3, v_rep=14)
# La puerta: un hueco negro. Los alienz nacen detrás y salen por él.
cara('EP', NEGRO, [P(-7, Z_PUERTA + 0.08, -0.2), P(7, Z_PUERTA + 0.08, -0.2), P(7, Z_PUERTA + 0.08, 4.8), P(-7, Z_PUERTA + 0.08, 4.8)])
for lado in (-1, 1):
    caja('E', BLANCO, lado * 7, lado * 8.4, Z_PUERTA, Z_PUERTA + 1.2, -0.3, 5.8, baldosa=4)
caja('E', BLANCO, -11.5, 11.5, Z_PUERTA - 0.5, Z_PUERTA + 2.6, 4.8, 5.8, baldosa=4)                  # la visera de la puerta
# La pluma: la lámina que vuela por encima, de la popa a la proa.
izq, der, izq_b, der_b = [], [], [], []
for i in range(21):
    s = -0.06 + 1.12 * i / 20
    z = Z_PUERTA - PL * s
    y = 7 + 34.5 * KP * math.sin(math.pi * min(1.0, max(0.0, (s + 0.06) / 1.2 + 0.1))) ** 0.75 if s < 1.0 else max(0.0, 12 * (1.06 - s) / 0.06)
    ancho = (1.2 + 5.5 * min(1.0, max(0.0, s + 0.06))) * KP
    izq.append(P(-ancho, z, y)); der.append(P(ancho, z, y))
    izq_b.append(P(-ancho * 0.8, z, y - 1.4)); der_b.append(P(ancho * 0.8, z, y - 1.4))
malla('E', BLANCO, [izq, der], ARRIBA, u_rep=10, v_rep=1)
malla('E', BLANCO_SUCIO, [izq_b, der_b], ABAJO, u_rep=10, v_rep=1)
malla('E', BLANCO, [izq, izq_b], V((-1, 0, 0)), u_rep=10, v_rep=0.3)
malla('E', BLANCO, [der, der_b], V((1, 0, 0)), u_rep=10, v_rep=0.3)

comprobar_paso(('E', 'EP', 'P', 'EV'))

# ==================================================================================
# 3. LO QUE SOLO SE VE EN EL VUELO
# ==================================================================================
ORILLA, ALTO_ORILLA = 92.0, 5.0        # el cauce va hundido: la ciudad queda cinco metros más arriba

# --- l'Umbracle: la hilera de arcos con el jardín de palmeras -----------------------
UX0, UX1, UZ0, UZ1 = -88.0, -70.0, 14.0, -100.0
caja('C', BLANCO, UX0, UX1, UZ1, UZ0, -0.3, 3.2, techo=PARQUE, baldosa=4)
for k in range(int((UZ0 - UZ1) / 4.2) + 1):
    z = UZ0 - k * 4.2
    pts = [P(UX0 + 1 + (UX1 - UX0 - 2) * i / 8, z, 3.2 + 10.5 * math.sin(math.pi * i / 8) ** 0.85) for i in range(9)]
    for a, b in zip(pts, pts[1:]):
        barra('T', BLANCO, a, b, 0.38 if k % 3 == 0 else 0.22)
for z in np.arange(UZ0 - 4, UZ1, -9.0):
    palma_rica('T', (UX0 + UX1) / 2 + random.uniform(-4, 4), z, 3.2, random.uniform(5, 8), random.random() * 6.28, random.uniform(0.2, 1.0), hojas=10)

# --- el puente de l'Assut de l'Or: el mástil y su abanico de cables -----------------
AZ0, AZ1, AY = 80.0, 92.0, 8.0
caja('C', HORMIGON, -ORILLA, ORILLA, AZ0, AZ1, AY, AY + 1.5, techo=CALZADA, baldosa=6, tapa_abajo=True)
for x in (-70, 62, 84):
    caja('C', BLANCO, x - 1.5, x + 1.5, AZ0 + 2, AZ1 - 2, -0.3, AY, baldosa=4)
MASTIL = [(18.0, AY + 1.5), (26.0, 24.0), (34.0, 38.0), (41.0, 50.0), (48.0, 60.0)]
for (a, b), g in zip(zip(MASTIL, MASTIL[1:]), (3.6, 3.0, 2.4, 1.8)):
    barra('T', BLANCO, P(a[0], 86, a[1]), P(b[0], 86, b[1]), g)
def en_mastil (f):
    i = min(len(MASTIL) - 2, int(f * (len(MASTIL) - 1)))
    t = f * (len(MASTIL) - 1) - i
    return MASTIL[i][0] + (MASTIL[i + 1][0] - MASTIL[i][0]) * t, MASTIL[i][1] + (MASTIL[i + 1][1] - MASTIL[i][1]) * t
for k in range(14):                      # el abanico: del mástil al tablero, hacia la izquierda
    mx, my = en_mastil(0.4 + 0.6 * k / 13)
    for z in (82.0, 90.0):
        barra('T', BLANCO, P(mx, 86, my), P(6 - 76 * k / 13, z, AY + 1.5), 0.13)
for k in range(4):                       # los tirantes de atrás
    mx, my = en_mastil(0.7 + 0.3 * k / 3)
    barra('T', BLANCO, P(mx, 86, my), P(88 + k * 3, 86, AY + 1.5), 0.2)

# --- l'Àgora: la almendra azul ------------------------------------------------------
AG = (-34.0, 150.0)
agora = casco(AG, 24.0, 14.0, 32.0, 14, 12, exp_w=0.8, exp_h=0.45, punta=0.7)
malla('C', AZUL, agora, hacia_fuera_de(AG), u_rep=1, v_rep=5)
cara('C', BLANCO, [P(AG[0] + 16 * math.cos(2 * math.pi * i / 16), AG[1] + 27 * math.sin(2 * math.pi * i / 16), -0.2) for i in range(16)], hacia=ARRIBA, baldosa=4)

# --- el cauce y sus muros -----------------------------------------------------------
suelo_grande('G', CAUCE, (-ORILLA, ORILLA, CZ0, -420), RECT_C, 46.0, -0.32)
suelo_grande('G', CAUCE, (-ORILLA, ORILLA, 60, CZ1), RECT_C, 46.0, -0.32)
suelo('G', PARQUE, -ORILLA, ORILLA, -1500, CZ0, -0.32, 6.0); suelo('G', PARQUE, -ORILLA, ORILLA, CZ1, 1300, -0.32, 6.0)
for lado in (-1, 1):
    for z in np.arange(-1500, 1300, 40.0):                         # el muro del cauce, a tramos (luz en vértices)
        cara('T', HORMIGON, [P(lado * ORILLA, z, -0.32), P(lado * ORILLA, z + 40, -0.32), P(lado * ORILLA, z + 40, ALTO_ORILLA), P(lado * ORILLA, z, ALTO_ORILLA)],
             hacia=V((-lado, 0, 0)), baldosa=6)

# --- l'Oceanogràfic: las cubiertas en nenúfar y sus estanques -------------------------
for (ox, oz, r) in ((30, 250, 15), (-22, 300, 12), (48, 330, 10)):
    suelo('G', AGUA, ox - r * 1.9, ox + r * 1.9, oz - r * 1.9, oz + r * 1.9, -0.25, 14.0)
    lobulos = 8
    filas = []
    for i in range(7):                   # del centro al borde
        d = i / 6
        fila = []
        for j in range(lobulos * 4 + 1):
            a = 2 * math.pi * j / (lobulos * 4)
            onda = 0.5 + 0.5 * math.cos(a * lobulos)
            fila.append(P(ox + r * d * math.cos(a), oz + r * d * math.sin(a), 1.0 + r * 0.55 * (d ** 2) * onda + r * 0.12 * (1 - d)))
        filas.append(fila)
    malla('C', BLANCO, filas, ARRIBA, u_rep=8, v_rep=2)

# --- la ciudad, arriba, a los dos lados ------------------------------------------------
for lado in (-1, 1):
    suelo('G', ACERA, lado * ORILLA, lado * 1400, -1500, 1300, ALTO_ORILLA, 6.0)
    suelo('G', CALZADA, lado * 97, lado * 115, -1500, 1300, ALTO_ORILLA + 0.06, carriles=(lado * 97 if lado > 0 else -115, 4.5, 'z'))
PASO = 70.0
calles_x = [float(x) for x in np.arange(-1375.0, 1376.0, PASO) if abs(x) > 150]
calles_z = [float(z) for z in np.arange(-1460.0, 1280.0, PASO)]
for x in calles_x:
    suelo('G', CALZADA, x - 6, x + 6, -1500, 1300, ALTO_ORILLA + 0.06, carriles=(x - 6, 6.0, 'z'))
for z in calles_z:
    for a, b in ((-1400, -115), (115, 1400)):
        suelo('G', CALZADA, a, b, z - 6, z + 6, ALTO_ORILLA + 0.065, carriles=(z - 6, 6.0, 'x'))
    if z in (calles_z[len(calles_z) // 2 + 5], calles_z[len(calles_z) // 2 - 9]):   # dos puentes más, lejos
        caja('T', HORMIGON, -ORILLA, ORILLA, z - 6, z + 6, ALTO_ORILLA - 1, ALTO_ORILLA + 0.3, techo=CALZADA, baldosa=6)

def cerca (x, z):
    return math.hypot(x, z + 40) < 380
n_ed = 0
bordes_x = sorted(calles_x + [-115.0, 115.0])
for i in range(len(bordes_x) - 1):
    if bordes_x[i] == -115.0 and bordes_x[i + 1] == 115.0:
        continue
    for j in range(len(calles_z) - 1):
        ax, bx = bordes_x[i] + 10, bordes_x[i + 1] - 10
        az, bz = calles_z[j] + 10, calles_z[j + 1] - 10
        if bx - ax < 15 or bx - ax > 130:
            continue
        cx, cz = (ax + bx) / 2, (az + bz) / 2
        dist = math.hypot(cx, cz + 40)
        if dist > 1250 and random.random() < 0.4:
            continue
        junto = cerca(cx, cz)
        ribera = abs(cx) < 260                   # la primera línea, la de las torres nuevas
        partes = random.choice([2, 2, 3]) if junto else 1
        a_lo_largo = random.random() < 0.5
        for k in range(partes):
            if a_lo_largo:
                x0, x1 = ax, bx; z0 = az + (bz - az) * k / partes; z1 = az + (bz - az) * (k + 1) / partes
            else:
                z0, z1 = az, bz; x0 = ax + (bx - ax) * k / partes; x1 = ax + (bx - ax) * (k + 1) / partes
            x1 = x0 + max(9, round((x1 - x0) / 3) * 3); z1 = z0 + max(9, round((z1 - z0) / 3) * 3)
            if ribera and random.random() < 0.45:
                plantas = random.randint(13, 22); fach = random.choice(F_TORRE + F_PISOS[:2])
                if a_lo_largo: x0, x1 = x0 + (x1 - x0) * 0.2, x1 - (x1 - x0) * 0.2
                else: z0, z1 = z0 + (z1 - z0) * 0.2, z1 - (z1 - z0) * 0.2
                x1 = x0 + max(9, round((x1 - x0) / 3) * 3); z1 = z0 + max(9, round((z1 - z0) / 3) * 3)
            else:
                plantas = random.randint(6, 11); fach = random.choice(F_PISOS)
            alto = ALTO_ORILLA + plantas * 3.0
            g = 'C' if junto else 'T'
            caja(g, fach, x0, x1, z0, z1, ALTO_ORILLA, alto, techo=AZOTEA)
            if junto:
                cx2, cz2 = random.uniform(x0 + 2, x1 - 7), random.uniform(z0 + 2, z1 - 7)
                caja(g, HORMIGON, cx2, cx2 + random.uniform(3, 5), cz2, cz2 + random.uniform(3, 5), alto, alto + 2.6, baldosa=6)
            n_ed += 1
print('EDIFICIOS', n_ed)

# --- palmeras, árboles y coches -----------------------------------------------------
n = 0
for lado in (-1, 1):
    for z in np.arange(-225, 60, 7.0):           # las hileras de palmeras junto a los estanques
        if random.random() < 0.86:
            palma_rica('T', lado * 63.2 + random.uniform(-1.6, 1.6), z + random.uniform(-2, 2), -0.3, random.uniform(6, 11), random.random() * 6.28, random.uniform(0.2, 1.3), hojas=10 if abs(z) < 110 else 7); n += 1
    for z in np.arange(-900, 900, 9.0):          # y la arboleda de la ribera, arriba
        if random.random() < 0.85:
            arbol('T', TRONCO, HOJAS, lado * (ORILLA + 2.2), z, random.uniform(0.9, 1.3), fino=abs(z + 40) < 260, y=ALTO_ORILLA); n += 1
for _ in range(90):                               # el jardín que se sobrevuela al llegar: palmeras, pinos y macizos de flores
    x, z = random.uniform(-90, 90), random.choice((random.uniform(38, 77), random.uniform(38, 77), random.uniform(95, 128)))
    if abs(x) < 11 or (z > 95 and -58 < x < -8):
        continue
    que = random.random()
    if que < 0.35: palma_rica('T', x, z, -0.3, random.uniform(5, 10), random.random() * 6.28, random.uniform(0.2, 1.3), hojas=11)
    elif que < 0.6: copudo('T', x, z, -0.3, random.uniform(0.7, 1.1), 1)
    else:
        for _ in range(4): mata('T', x + random.uniform(-2.5, 2.5), z + random.uniform(-2.5, 2.5), -0.3, random.uniform(0.6, 1.3), [uno('mata-flor', 4)] if que > 0.8 else None, 1)
    n += 1
for _ in range(170):                              # bosquetes de pinos y naranjos, que no son una cuadrícula
    x, z = random.uniform(-88, 88), random.choice((random.uniform(-460, -235), random.uniform(62, 330)))
    if vn(x / 17.0, z / 17.0) > 0.5 and not (100 < z < 205 and abs(x) < 74) and abs(x + 34) + abs(z - 150) > 60:
        (pino_rico if random.random() < 0.4 else copudo)('T', x, z, -0.3, random.uniform(0.7, 1.3), 1); n += 1
for _ in range(520):                              # el jardín del Turia, cauce arriba y cauce abajo
    x = random.uniform(-86, 86)
    z = random.choice([random.uniform(-1300, -232), random.uniform(360, 1200)])
    if abs(x) < 12 and z > -420:
        continue
    arbol('T', TRONCO, HOJAS, x, z, random.uniform(0.9, 1.6)); n += 1
for _ in range(60):
    x = random.choice([-1, 1]) * random.uniform(68, 88); z = random.uniform(-225, 55)
    if UX0 - 3 < x < UX1 + 3:
        continue
    copudo('T', x, z, -0.3, random.uniform(0.7, 1.2), 1); n += 1
print('ARBOLES', n)
for _ in range(150):
    lado = random.choice([-1, 1])
    coche('T', COCHES, LUNA, lado * random.choice([101.5, 106, 110.5]), random.uniform(-700, 700), random.gauss(0, 0.1), y=ALTO_ORILLA + 0.06)
for _ in range(22):
    coche('T', COCHES, LUNA, random.uniform(-90, 90), random.choice([83, 89]), math.pi / 2 + random.gauss(0, 0.08), y=AY + 1.5)
    coche('T', COCHES, LUNA, random.uniform(-90, 90), random.choice([-112, -108]), math.pi / 2 + random.gauss(0, 0.08), y=PY + 1.1) if random.random() < 0.4 else None

# El Turia no va a regla: pasado el Palau dobla hacia un lado y hacia la mar hacia el otro, y la ciudad con él.
def curva (z):
    if z < -262:
        return 90.0 * (1 - math.cos((-z - 262) / 240.0))
    return -60.0 * (1 - math.cos((z - 205) / 240.0)) if z > 205 else 0.0
doblar(curva, ('G',), [float(z) for z in list(range(-1460, -262, 42)) + list(range(205, 1290, 42))])
cupula('CP', CIELO, 3000.0, 0.0, -40.0)

# ==================================================================================
# 4. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'P': ('luzA', 'atlas', 'luzA'),
        'E': ('luzE', 'atlas', 'luzE'),
        'GN': ('luzG-cerca', 'planta', 'luzG'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'C': ('luzC', 'atlas', 'luzC'),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-valencia', ['P', 'E', 'GN', 'EV', 'EP']), ('lugar-valencia-ciudad', ['C', 'G', 'T', 'CP'])],
    sol_hacia=SOL, sol_color=(1.0, 0.89, 0.72), sol_fuerza=7.2, cielo_fuerza=0.15, cielo_altura=50, cielo_giro=-120,
    escala=0.52, satura=0.8, no_alumbran=('CP',), fundir=True)
