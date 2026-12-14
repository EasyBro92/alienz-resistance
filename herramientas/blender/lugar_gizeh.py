# El Cairo: a los pies de la Esfinge, con la pirámide detrás (07/10/2026).
#   blender -b -P herramientas/blender/lugar_gizeh.py              (entero)
#   blender -b -P herramientas/blender/lugar_gizeh.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_gizeh.py -- --reusar  (retocar la luz)
#
# Isidro eligió para la misión de las pirámides (la del jefe): DELANTE DE LA
# ESFINGE, los alienz salen DE DEBAJO de ella («una puerta entre sus patas que
# baja a la sala de debajo de la meseta, la de la historia»), al ATARDECER y con
# llegada larga. Misma receta que los demás lugares de luz horneada.
#
# Cómo está puesto. Se mira a la cara de la Esfinge:
#   · La Esfinge va A SU TAMAÑO (11/12; antes a 0,6): 20 m hasta lo alto de la
#     cabeza y 73 de largo. Isidro: «hay mapas que no son muy fieles a la vida
#     real… intenta que sea idéntico a la realidad». Jugando se le ven las patas y
#     el pecho; entera, con la cara, en la llegada.
#   · Delante de sus patas se abre una rampa de ±7,6 que baja 4,6 m hasta una boca
#     a oscuras bajo las patas: por ahí suben los alienz y LA MADRE, que por entre
#     las patas (cuatro metros) no cabría. `hueco` y `entrada` en el juego.
#   · Las tres pirámides DONDE ESTÁN (11/12; antes Kefrén iba pegada detrás, a
#     70 m y a 0,6): medidas sobre el mapa desde la Esfinge, con el juego mirando
#     al oeste (x = norte, -z = oeste). Kefrén 670 m detrás y 90 a la derecha,
#     215 m de base y 136 de alto, con su remate liso; Keops 347 detrás y 433 a la
#     derecha (230 × 139); Micerino 916 detrás y 311 a la izquierda (102 × 61).
#     La calzada de Kefrén baja de su templo al de la Esfinge.
#   · EL SOL VA DONDE CONVIENE, no donde toca: la Esfinge mira al este y el sol
#     se pone por detrás de ella; al atardecer de verdad, su cara está a
#     contraluz. Aquí viene de la espalda de los soldados y algo a la izquierda:
#     la cara y la pirámide quedan doradas y las sombras se van hacia el fondo.
#   · A los lados, los sillares del templo de la Esfinge (bajos a la izquierda,
#     que con el sol tan bajo su sombra se comería dos carriles) y, a la derecha,
#     la base alien en un ruedo.
#   · Solo en el vuelo: las tres pirámides, las de las reinas, las mastabas, la
#     calzada, el desierto y, a la espalda, las casas de Gizeh hasta el pie mismo
#     de la meseta.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import *

SOL = (-0.45, 0.34, 0.82)                # atardecer: bajo (20°), a la espalda y algo a la izquierda
iniciar('gizeh', 2560, eje=(0.0, -100.0), encendidas=0.0, reflejo=(0.3, 0.2, 0.12))

ZANJA = 7.6                              # media anchura de la rampa
Z_BOCA, Z_PIE = -62.0, -78.0             # donde empieza a bajar y donde llega abajo (el frente de la Esfinge)
HONDO = 4.6
Z_PATAS, Z_PECHO, Z_GRUPA = -79.4, -87.0, -123.8
BASE = (12.6, -44.0)
# Desde la cabeza de la Esfinge (z ≈ -99), en metros del mapa (OpenStreetMap):
# x = hacia el norte, -z = hacia el oeste. Centro, media base y alto de hoy.
Z_CABEZA = -99.0
KEFREN = (90.0, Z_CABEZA - 670.0, 107.5, 136.0)
KEOPS = (433.0, Z_CABEZA - 347.0, 115.0, 138.5)
MICERINO = (-311.0, Z_CABEZA - 916.0, 51.0, 61.0)

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -9.2, 9.2, Z_BOCA, 12.0
def _fuera (x, z, n, ab, mx):
    """Cuántos metros fuera del foso de la Esfinge (negativo: dentro)."""
    return mx(ab(x) - 17.5, -163.0 - z) + 4.5 * (n(x / 8.0, z / 8.0) - 0.5) + 2.0 * (n(x / 3.0, z / 3.0) - 0.5)
fuera_foso = lambda x, z: _fuera(x, z, vn, abs, max)
def meseta (p):
    """La meseta en planta: arena con sus ondas, la roca pelada que asoma, el foso de la Esfinge, el
    enlosado de su templo comido por la arena, las rodadas y la carretera que sube a las pirámides."""
    mx, mz = p.mx, p.mz
    cerca = p.kx > 5
    # El tono va en METROS del mundo (no con `nube`, que reparte a cada textura lo suyo): así la de cerca y
    # la de lejos casan en la costura.
    nm = lambda d, o=0.0: vn_np(mx / d + o, mz / d + o)
    m_ = np.clip((0.6 * nm(17.0) + 0.4 * nm(6.0, 9.0) - 0.42) * 3.2, 0, 1)[..., None]
    p.a = (p.foto('sand_01', 0xe6bf86, 0.4) * (1 - m_) + p.foto('sandy_gravel_02', 0xcfa574, 0.4) * m_) * (0.74 + 0.28 * nm(31.0, 3.0) + 0.16 * nm(9.0, 5.0))[..., None]
    orla = np.clip((62.0 - np.maximum(np.abs(mx), (-mz - 130))) / 16.0, 0, 1) if cerca else 0
    if cerca:
        for giro in (0.35, 0.6):
            o = np.sin((mx * math.cos(giro) + mz * math.sin(giro)) * 5.4 + 16.0 * p.nb(7))
            p.a *= (1 + 0.06 * o * np.clip((p.nb(12) - 0.4) * 4, 0, 1) * orla)[..., None]
    caliza = p.foto('rock_face_03', 0xc4a473, 0.6) * (0.72 + 0.42 * p.nb(3))[..., None]
    d = _fuera(mx, mz, vn_np, np.abs, np.maximum)
    if cerca:
        estr = 0.86 + 0.2 * np.sin(d * 5.0 + 2.0 * p.nb(5))
        pared = np.clip((d + 1.2) * 1.5, 0, 1) * np.clip((6.0 + 5 * (p.nb(5) - 0.5) - d) * 0.5, 0, 1) * np.clip((-63.0 - mz) * 0.3, 0, 1)
        p.pinta(pared, caliza * estr[..., None])
        p.pinta(np.clip((p.nb(6) - 0.5) * 5, 0, 0.85) * (d < 0) * (mz < -66), caliza * 0.92)               # el suelo del foso, en la roca
    p.pinta(np.clip((0.7 * nm(26.0, 21.0) + 0.3 * nm(6.0, 2.0) - 0.62) * 7, 0, 0.7), caliza)
    piso = p.losas(1.9, 1.25, ((0.84, 0.72, 0.52), (0.77, 0.64, 0.46), (0.7, 0.6, 0.46), (0.82, 0.74, 0.6)), 0.06 if cerca else 0.2, 0.36)
    ancho = 8.7 + 2.0 * (p.nb(5) - 0.5) - 10.0 * np.clip(p.nb(6, 3.4) - 0.64, 0, 1) * np.clip(np.abs(mx) / 5.0, 0.1, 1)
    p.pinta(np.clip((ancho - np.abs(mx)) * 3, 0, 1) * np.clip((mz + 80) * 1.0, 0, 1) * np.clip((30 + 8 * (p.nb(5) - 0.5) - mz) * 0.6, 0, 1), piso)
    p.pinta(np.clip((p.nb(5.5, 3.4) + 0.4 * np.clip((np.abs(mx) - 4.5) / 4.0, 0, 1) - 0.66) * 4, 0, 0.95) * (np.abs(mx) < 13) * (mz > -80), p.foto('sand_01', 0xe8c88e, 0.45) * (0.86 + 0.22 * p.nb(3))[..., None])
    pista_ = p.foto('dirt_floor', 0xc79c64, 0.5) * (0.85 + 0.25 * p.nb(6))[..., None]
    for dd, w in ((mx - 40 - 9 * np.sin(mz / 24.0), 1.9), (mx + 46 - 8 * np.sin(mz / 31.0 + 1), 1.6), (mz - 40 - 7 * np.sin(mx / 20.0), 2.2)):
        p.senda(dd, w, pista_, 1.0, np.clip((np.abs(mx) - 14) * 0.5, 0, 1))
    if not cerca:                                                                                          # la carretera de las pirámides y los caminos de los camellos
        for dd, w, t in ((mx - 190 - 60 * np.sin(mz / 130.0), 5.0, p.foto('asphalt_02', 0x9a8c7c, 0.5)), (mz + 560 - 50 * np.sin(mx / 120.0), 5.0, p.foto('asphalt_02', 0x9a8c7c, 0.5)), (mx + 120 - 70 * np.sin(mz / 170.0), 2.4, pista_), (mz + 330 + 0.35 * mx - 30 * np.sin(mx / 60.0), 2.0, pista_)):
            p.senda(dd, w, t, 2.0)
def tex_pista ():
    p = Plano(1024, 3072, PX0, PX1, PZ0, PZ1, 512)
    meseta(p)
    q = Huellas(p.a, PX0, PX1, PZ0, PZ1)
    gastar(q, ((4.6, -15.0, 1.4), (-4.8, -33.0, 1.5), (1.8, -52.0, 1.3)), hojas=((0.88, 0.74, 0.5), (0.6, 0.44, 0.26), (0.5, 0.4, 0.28)), hierba=False)
    q.pisadas(40, -8, 8)
    q.rodadas(lambda z: -2.4 + 1.7 * np.sin(z / 13.0), k=0.5)
    for k in range(12):                                                   # las raíces negras que salen de la rampa
        x, z = -6.6 + k * 1.2 + random.uniform(-0.4, 0.4), PZ0
        ang, n = math.pi / 2 + random.uniform(-0.6, 0.6), int(random.uniform(60, 190))
        for i in range(n):
            ang += random.uniform(-0.16, 0.16) + 0.02 * (math.pi / 2 - ang)
            x += 0.05 * math.cos(ang); z += 0.05 * math.sin(ang)
            q.tinta(x, z, 0.05 + 0.15 * (1 - i / n) ** 0.7, (0.05, 0.07, 0.05), 0.9)
            if i % 5 == 0: q.tinta(x, z, 0.04, (0.12, 0.42, 0.22), 0.8)
    return guardar('pista', np.clip(q.a, 0, 1), 88)
def tex_cara_piramide (nombre, forro=0.0):
    """Una cara entera de pirámide (u: el ancho, v: la cuesta): hiladas de cada tono, comidas y con
    derrumbes; arriba, si lo conserva, el forro liso con su borde roto."""
    n = 1024
    y = np.linspace(1, 0, n, dtype=np.float32)[:, None] * np.ones((1, n), np.float32)                        # 1 arriba
    fila = np.floor(y * 130 + 1.2 * nube(n, n, 3, 5))
    tono = (np.sin(fila * 12.9898) * 43758.5453) % 1.0
    a = tejar(foto('sandstone_blocks_08', 128, 0xe0ac74, 0.45), n, n) * (0.7 + 0.36 * tono)[..., None] * (0.72 + 0.5 * nube(n, n, 26, 34))[..., None] * (0.8 + 0.36 * nube(n, n, 6, 7))[..., None]
    a *= (1 - 0.34 * ((y * 130) % 1.0 < 0.22))[..., None]
    ch = np.clip((nube(n, n, 4, 26) - 0.55) * 4, 0, 0.6)[..., None]                                         # los regueros de escombro
    a = a * (1 - ch) + np.array((0.86, 0.7, 0.47), np.float32) * ch * (0.8 + 0.3 * nube(n, n, 60, 60))[..., None]
    hoyo = np.clip((nube(n, n, 90, 80) - 0.72) * 3, 0, 0.3)[..., None]
    a *= 1 - hoyo
    if forro:
        m = np.clip((y - (1 - forro) - 0.07 * (nube(n, n, 7, 16) - 0.5) - 0.03 * (nube(n, n, 30, 60) - 0.5)) * 90, 0, 1)[..., None]
        liso = np.array((0.9, 0.78, 0.6), np.float32) * (0.8 + 0.3 * nube(n, n, 9, 22))[..., None]
        a = a * (1 - m) + liso * m
    return guardar(nombre, np.clip(a, 0, 1), 88)
def tex_estratos ():
    """La roca viva de la Esfinge: caliza en capas, las duras salientes y claras y
    las blandas comidas por el viento. La imagen va de la base (abajo) al lomo."""
    n = 256
    a = foto('rock_face_03', n, 0xd2b684, 0.5)
    f = 0
    while f < n:
        alto = random.randint(7, 22)
        dura = random.random() < 0.5
        a[f:f + alto] *= (1.08 if dura else 0.82) * (0.94 + 0.12 * nube(min(alto, n - f), n, 1, 9))[..., None]
        a[min(n - 1, f + alto - 1)] *= 0.62                              # la sombra bajo cada capa
        f += alto
    a *= (0.9 + 0.16 * nube(n, n, 6, 6))[..., None]
    return guardar('estratos', np.clip(a, 0, 1), 86)

def tex_nemes ():
    """El tocado: las rayas del nemes, que en la piedra son surcos."""
    a = foto('rock_face_03', 128, 0xd4b886, 0.4)
    for f in range(0, 128, 13):
        a[f:f + 4] *= 0.74
        a[f + 4:f + 6] = np.clip(a[f + 4:f + 6] * 1.08, 0, 1)
    return guardar('nemes', np.clip(a, 0, 1), 86)

def tex_piramide ():
    """Las hiladas de una pirámide: bloques de medio metro, cada uno de su ancho,
    con la sombra del escalón y la arena que se queda en cada repisa."""
    n = 256
    a = foto('rock_ground', n, 0xd9bc82, 0.45)
    for f in range(0, n, 32):
        c = -random.randint(0, 40)
        while c < n:
            ancho = random.randint(34, 70)
            c0, c1 = max(0, c), min(n, c + ancho)
            a[f:f + 32, c0:c1] *= random.uniform(0.88, 1.06)
            a[f + 3:f + 32, c0:c0 + 2] *= 0.6
            c += ancho
        a[f:f + 3] = np.clip(a[f:f + 3] * 1.14, 0, 1)                    # la repisa, con su arena
        a[f + 27:f + 32] *= 0.6                                          # y la sombra del escalón de encima
    a *= (0.9 + 0.16 * nube(n, n, 5, 5))[..., None]
    return guardar('piramide', np.clip(a, 0, 1), 86)

def tex_estela ():
    """La estela del Sueño: granito rojo, con su escena arriba y las líneas de texto."""
    a = np.tile(foto('marble_01', 128, 0xa87060, 0.4), (2, 1, 1))
    a += (E.rng.random((256, 128, 1)).astype(np.float32) - 0.5) * 0.08
    for f in range(96, 250, 9):
        for c in range(10, 118, 7):
            if random.random() < 0.8:
                a[f:f + 5, c:c + random.randint(2, 5)] *= 0.55
    for cx in (40, 88):                                                  # las dos esfinges de la escena, espalda con espalda
        a[52:70, cx - 16:cx + 16] *= 0.6; a[40:54, cx - 6:cx + 4] *= 0.6
    a[84:88, 6:122] *= 0.5
    return guardar('estela', np.clip(a, 0, 1), 88)

PISTA = material('pista', tex_pista(), rug=1.0)
ARENA = material('arena', de_polyhaven('sand_01', 512, 0xead09a, 0.32), rug=1.0)
ESTRATOS = material('estratos', tex_estratos(), rug=1.0)
NEMES = material('nemes', tex_nemes(), rug=1.0)
SILLAR = material('sillar', de_polyhaven('sandstone_blocks_08', 512, 0xe0b482, 0.45), rug=0.95)             # los bloques con que la calzaron
CALIZA = material('caliza', de_polyhaven('rock_face_03', 512, 0xd6ae7c, 0.5), rug=1.0)
PIRAMIDE = material('piramide', tex_cara_piramide('cara-piramide'), rug=1.0)
PIRAMIDE_F = material('piramide-forro', tex_cara_piramide('cara-kefren', 0.23), rug=1.0)
MONTE_M = material('monte-medio', color=(0.5, 0.33, 0.19), rug=1.0)
ESTELA = material('estela', tex_estela(), rug=0.6)
RAMPA = material('rampa', de_polyhaven('rock_ground', 512, 0xc6aa78, 0.5), rug=1.0)
SOLAR = material('solar', de_polyhaven('sandy_gravel_02', 512, 0xc9a877, 0.4), rug=1.0)
AZOTEA = material('azotea', tex_azotea((0.62, 0.52, 0.42)))
# OJO: los colores lisos van en LINEAL.
PIEDRA = material('piedra-esfinge', color=(0.58, 0.42, 0.22), rug=1.0)                                     # la caliza, sin dibujo
REMATE = material('remate', color=(0.74, 0.6, 0.4), rug=0.8)                                               # el forro liso que le queda a Kefrén arriba
GRANITO_ROJO = material('granito-rojo', color=(0.34, 0.15, 0.1), rug=0.6)
RASGO = material('rasgo', color=(0.12, 0.08, 0.045), rug=1.0)                                              # ojos, boca y la nariz que le falta
NEGRO = material('negro', color=(0.008, 0.01, 0.01))
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
BRILLO_HONDO = material('brillo-hondo', color=(0.06, 0.42, 0.18), emite=1.0)
MONTE_L = material('monte-lejos', color=(0.6, 0.42, 0.26), rug=1.0)                                        # las dunas
DESIERTO = material('desierto', color=(0.62, 0.44, 0.24), rug=1.0)
BLANCO = material('blanco', color=(0.8, 0.76, 0.66), rug=0.7)
PALMA = [material(f'palma-{i}', color=c, rug=1.0) for i, c in enumerate([(0.08, 0.17, 0.05), (0.11, 0.2, 0.06)])]
TRONCO = material('tronco', color=(0.16, 0.11, 0.07))
# Gizeh: ladrillo visto y hormigón, que casi ninguna casa está terminada.
FACHADAS = [material(f'f-gizeh-{i}', tex_postigos(f'gizeh-{i}', b, p)) for i, (b, p) in enumerate(
    [((0.66, 0.42, 0.3), (0.3, 0.3, 0.3)), ((0.7, 0.62, 0.52), (0.36, 0.3, 0.24)), ((0.6, 0.4, 0.3), (0.5, 0.46, 0.4)), ((0.8, 0.72, 0.58), (0.3, 0.4, 0.44))])]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.98, 0.72, 0.5)), (0.05, (0.96, 0.68, 0.52)), (0.16, (0.8, 0.6, 0.62)), (0.4, (0.44, 0.48, 0.74)), (1.0, (0.16, 0.24, 0.54))],
    (SOL[0], SOL[2]), 0.1, (0.9, 0.42, 0.08), ((1.0, 0.7, 0.46), (0.72, 0.6, 0.7)), cuanta_nube=0.1), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. EL PATIO, LA RAMPA Y LA BOCA DE DEBAJO DE LA ESFINGE
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-90, 90), (-300, 96))
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
cerca_p = Plano(1280, 2432, -64.0, 64.0, -196.0, 62.0); meseta(cerca_p)
lejos_p = Plano(1536, 1536, -620.0, 620.0, -1140.0, 62.0, 64); meseta(lejos_p)
CERCA_M = material('meseta-cerca', cerca_p.guardar('meseta-cerca'), rug=1.0)
LEJOS_M = material('meseta-lejos', lejos_p.guardar('meseta-lejos'), rug=1.0)
def alto (x, z):
    if abs(x) < 9.3 and z > -165: return 0.0
    d = fuera_foso(x, z)
    borde = sm(0.0, 2.6, d) * sm(-61.0, -70.0, z)
    duna = 2.0 * (fbm(x / 15.0, z / 15.0) - 0.3) * sm(10.0, 19.0, abs(x)) * sm(5.8, 10.0, math.hypot(x - BASE[0], z - BASE[1])) * (1 if z > -62 else sm(1.0, 12.0, d))
    plano_ = sm(-188.0, -160.0, z) * sm(64.0, 46.0, abs(x)) * sm(62.0, 48.0, z)                       # al borde, a ras de la de lejos
    roca_ = borde * (4.9 + 1.6 * (vn(x / 7.0, z / 7.0) - 0.5)) * sm(64.0, 30.0, abs(x))
    return max(-0.25, duna * plano_) + roca_ * sm(-194.0, -172.0, z)
xs = pasos((-64.0, -22.0, 2.6), (-22.0, -14.0, 1.3), (-14.0, PX0, 1.6)) + [-ZANJA] + pasos((-ZANJA, ZANJA, 3.8))[1:] + pasos((PX1, 14.0, 1.6), (14.0, 22.0, 1.3), (22.0, 64.0, 2.6))
malla_suelo('GP', CERCA_M, xs, pasos((-196.0, Z_PIE, 2.8), (Z_PIE, Z_BOCA, 2.0), (Z_BOCA, PZ1, 2.5), (PZ1, 62.0, 3.6)), cerca_p.zona, alto, lambda x, z: (PX0 < x < PX1 and Z_BOCA < z < PZ1) or (abs(x) < ZANJA and Z_PIE < z < Z_BOCA))
lejos_h = lambda x, z: 0.0 if abs(x) < 66 and z > -198 else 7.0 * max(0.0, fbm(x / 110.0, z / 110.0) - 0.3) * sm(64, 130, max(abs(x), -z - 110)) * sm(62, 20, z)
malla_suelo('GP', LEJOS_M, pasos((-620.0, -64.0, 24.0), (-64.0, 64.0, 32.0), (64.0, 620.0, 24.0)), pasos((-1140.0, -196.0, 25.0), (-196.0, 62.0, 18.0)), lejos_p.zona, lejos_h, lambda x, z: abs(x) < 64 and z > -196)
suave('GP', CERCA_M); suave('GP', LEJOS_M)
for x0, x1, z0, z1 in ((-1500.0, -620.0, -1500.0, 62.0), (620.0, 1500.0, -1500.0, 62.0), (-620.0, 620.0, -1500.0, -1140.0)):
    suelo('GP', ARENA, x0, x1, z0, z1, 0.0, 9.0)

Z_TUNEL = Z_PIE - 14.0                                                              # hasta donde llega lo oscuro
cara('P', RAMPA, [P(-ZANJA, Z_BOCA, 0.0), P(ZANJA, Z_BOCA, 0.0), P(ZANJA, Z_PIE, -HONDO), P(-ZANJA, Z_PIE, -HONDO)],
     uvs=[(0, 0), (4, 0), (4, 4.4), (0, 4.4)], hacia=ARRIBA)
cara('P', RAMPA, [P(-ZANJA, Z_PIE, -HONDO), P(ZANJA, Z_PIE, -HONDO), P(ZANJA, Z_TUNEL, -HONDO), P(-ZANJA, Z_TUNEL, -HONDO)],
     uvs=[(0, 4.4), (4, 4.4), (4, 8), (0, 8)], hacia=ARRIBA)
for s in (-1, 1):
    cara('P', SILLAR, [P(s * ZANJA, Z_BOCA, 0.0), P(s * ZANJA, Z_PIE, -HONDO), P(s * ZANJA, Z_PIE, 0.0)], hacia=V((-s, 0, 0)), baldosa=3.0)   # el muro de la rampa
    viga('P', SILLAR, min(s * ZANJA, s * (ZANJA + 0.7)), max(s * ZANJA, s * (ZANJA + 0.7)), Z_PIE, Z_BOCA - 0.2, 0.0, 0.6, u_m=3.0)        # y su pretil
    bloque('P', CALIZA, en(s * (ZANJA + 0.35), Z_BOCA + 0.3), (1.0, 1.0, 1.1), mella=0.05)
# El frente: la repisa de roca sobre la que apoyan las patas, y debajo la boca, a oscuras.
Y_BOCA = -0.6
viga('P', CALIZA, -ZANJA - 0.7, ZANJA + 0.7, Z_PIE - 1.6, Z_PIE, Y_BOCA, 0.0, u_m=3.0)
cara('EP', NEGRO, [P(-ZANJA, Z_PIE - 0.05, -HONDO), P(ZANJA, Z_PIE - 0.05, -HONDO), P(ZANJA, Z_PIE - 0.05, Y_BOCA), P(-ZANJA, Z_PIE - 0.05, Y_BOCA)], hacia=V((0, -1, 0)))
for _ in range(50):
    x, y, r = random.uniform(-7.3, 7.3), random.triangular(0.1, HONDO - 0.8, 0.5), random.uniform(0.05, 0.2)
    cara('EP', VERDE if r < 0.13 else BRILLO_HONDO, [P(x + r * math.cos(a_), Z_PIE - 0.02, -HONDO + y + r * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 8, endpoint=False)], hacia=V((0, -1, 0)))
for k in range(9):                                                                 # las raíces, rampa arriba
    x = -6.4 + k * 1.6 + random.uniform(-0.4, 0.4)
    z1 = random.uniform(Z_PIE + 3, Z_BOCA - 1.0)
    alto_en = lambda z: -HONDO * min(1.0, (Z_BOCA - z) / (Z_BOCA - Z_PIE))
    barra('EV', RESINA, P(x, Z_PIE - 0.2, -HONDO + 0.1), P(x + random.uniform(-0.8, 0.8), z1, alto_en(z1) + 0.05), random.uniform(0.2, 0.42))

# ==================================================================================
# 3. LA ESFINGE
# ==================================================================================
# De MESHY (10/10, 30 créditos; Isidro: «haz todas estas con Meshy»): la que se
# hacía aquí por piezas —el cuerpo por secciones, el nemes extruido, la cara una
# bola con los rasgos pegados— está en el historial de git. El modelo trae su
# zócalo de sillares; va en un grupo `vert` (su textura, y la luz en los vértices),
# con las patas donde estaban: en el borde de la rampa.
esfinge = importar(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'modelos', 'esfinge.glb'), 'SV', 20.0, 0.0, -100.0)
vs = np.array([v.co[:] for v in esfinge.data.vertices])
esfinge.data.transform(M.Translation((0, -Z_PATAS - float(vs[:, 1].min()), 0)))      # en Blender, hacia la cámara es -Y
print('ESFINGE: ancho', round(float(vs[:, 0].max() - vs[:, 0].min()), 1), 'largo', round(float(vs[:, 1].max() - vs[:, 1].min()), 1), len(esfinge.data.polygons), 'caras')
# El de Meshy es un león corto (34 m de largo para 20 de alto; la de verdad mide
# 73): se estira a lo largo POR TRAMOS, sin tocar la cabeza. Medido su perfil, las
# patas son el primer 15 % del largo, la cabeza y el pecho hasta el 50 % y el lomo
# el resto; de verdad, las patas salen 15 m, la cabeza ocupa unos 12 y el lomo 46.
vs = np.array([v.co[:] for v in esfinge.data.vertices])
y0_, L_ = float(vs[:, 1].min()), float(vs[:, 1].max() - vs[:, 1].min())
TRAMOS = ((0.0, 0.0), (0.15, 15.0), (0.5, 27.0), (1.0, 73.0))
for v in esfinge.data.vertices:
    t = (v.co.y - y0_) / L_
    for (ta, ma), (tb, mb) in zip(TRAMOS, TRAMOS[1:]):
        if t <= tb or tb == 1.0:
            v.co.y = y0_ + ma + (t - ta) / (tb - ta) * (mb - ma)
            break
vs = np.array([v.co[:] for v in esfinge.data.vertices])
Z_GRUPA = -float(vs[:, 1].max())                                                    # la grupa, ya a su tamaño
print('ESFINGE', 20.0, 'm; grupa a z =', round(Z_GRUPA, 1))

# ==================================================================================
# 4. LOS TEMPLOS, EL FOSO Y LO QUE HAY ALREDEDOR (14/12)
# ==================================================================================
# El templo de la Esfinge: pilares y sillares gigantes de caliza, comidos por el viento, algunos con su
# forro de granito. A la IZQUIERDA, junto al paso, no pasan de metro y medio: el sol viene de ahí, bajo,
# y su sombra llegaría a los carriles.
MEGA = [CALIZA, SILLAR, CALIZA]
for s in (-1, 1):
    z = 9.0
    while z > -59.0:
        if not (s > 0 and abs(z - BASE[1]) < 7.0) and random.random() < 0.82:
            x = s * random.uniform(9.2, 10.6); al = random.uniform(0.5, 1.5) if s < 0 else random.uniform(0.8, 3.2)
            bloque('EV', GRANITO_ROJO if random.random() < 0.22 else random.choice(MEGA), en(x, z, -0.1, random.gauss(0, 0.12), (random.gauss(0, 0.03), random.gauss(0, 0.04))), (random.uniform(1.2, 1.8), random.uniform(1.3, 2.2), al), baldosa=2.4, mella=0.12)
            if random.random() < 0.4: roca('EV', CALIZA, x + s * random.uniform(0.6, 1.6), z + random.uniform(-1.5, 1.5), 0.0, random.uniform(0.25, 0.6), 0.8)
        z -= random.uniform(2.6, 5.4)
ruina_muro('EV', MEGA, 12.4, 14.4, -36.0, 9.0, 4.2, 2.6, (0.25, 1.1), 3.0, 0.12, -0.2)
ruina_muro('EV', MEGA, 12.6, 14.6, -62.0, -52.0, 4.4, 2.6, (0.3, 1.1), 3.0, 0.12, -0.2)
ruina_muro('EV', MEGA, -14.6, -12.6, -60.0, -30.0, 2.4, 2.8, (0.3, 1.1), 3.0, 0.12, -0.2)
ruina_muro('EV', MEGA, -14.8, -12.8, -18.0, 9.0, 2.2, 2.8, (0.2, 1.1), 3.0, 0.12, -0.2)
# El templo del valle, a la izquierda: los muros ciclópeos y la sala de pilares de granito rojo.
for a, b, c, d, h in ((-46, -43, -62, -22, 8.0), (-46, -19, -24, -21.4, 7.0), (-21, -18.4, -62, -44, 5.6), (-21, -18.4, -36, -22, 5.2), (-46, -19, -62, -59.4, 7.6), (-34, -32, -50, -34, 5.6)):
    for k, (y0_h, paso_, baja_) in enumerate(((0.0, 3.4, (0.96, 1.0)), (0.36, 2.5, (0.9, 1.04)), (0.7, 3.0, (0.1, 1.2)))):        # a hiladas, la de arriba comida
        ruina_muro('T' if a < -22 else 'EV', [CALIZA, SILLAR], a, b, c, d, h * 0.36, paso_, baja_, 4.0, 0.08, h * y0_h - 0.2)
for x in (-39.5, -36.6, -29.4, -26.4, -23.8):
    for z in (-55.0, -50.0, -45.0, -40.0, -35.0, -30.0):
        if random.random() < 0.85:
            cubo('T', GRANITO_ROJO, P(x, z, 2.1), (1.15, 1.15, 4.2 if random.random() < 0.8 else 2.4))
    if random.random() < 0.7: cubo('T', GRANITO_ROJO, P(x, -47.5, 4.7), (1.15, 6.2, 1.0))
# El ruedo de la base alien.
torno('P', SILLAR, en(BASE[0], BASE[1]), [(5.15, -0.1), (5.15, 0.45), (4.7, 0.45), (4.7, 0.04)], lados=28, u_rep=12, v_m=1.2, tapas=(False, False))
cara('P', RAMPA, [P(BASE[0] + 4.7 * math.cos(2 * math.pi * i / 28), BASE[1] + 4.7 * math.sin(2 * math.pi * i / 28), 0.04) for i in range(28)], hacia=ARRIBA, baldosa=3.0)
# El foso: rocas caídas, los bloques con que calzan a la Esfinge y los andamios de los restauradores.
for _ in range(240):
    x, z = random.uniform(-44, 44), random.uniform(-180, -62)
    if abs(x) < 11.5 or not -3.5 < fuera_foso(x, z) < 8: continue
    roca('EV' if z > -84 and abs(x) < 24 else 'T', CALIZA, x, z, alto(x, z) - 0.1, random.choice((0.3, 0.5, 0.8, 1.3)), 0.75, 3.0)
for x, z in ((-13.0, -71.0), (13.6, -69.0), (12.6, -92.0), (-13.4, -108.0)):
    for k in range(7):
        bloque('EV' if z > -80 else 'T', SILLAR, en(x + (k % 3) * 1.3 - 1.2, z + (k // 3) * 1.1, 0.5 * (k // 5), random.gauss(0, 0.1)), (1.1, 0.8, 0.5), baldosa=1.6, mella=0.07)
andamio('T', -11.6, -118.0, 12.0, 8.0, math.pi / 2); andamio('EV', 11.8, -84.0, 5.0, 5.0, 0.3)
cabe = lambda x, z: abs(x) > 11.4 and math.hypot(x - BASE[0], z - BASE[1]) > 7.0 and not (-47 < x < -17 and -64 < z < -20) and not (fuera_foso(x, z) < 3 and z < -64)
for _ in range(330):                                                                 # piedras y hierba seca, en corros
    x, z = random.uniform(-58, 58), random.uniform(-175, 46)
    if not cabe(x, z) or vn(x / 9.0, z / 9.0) < 0.42: continue
    g = 'EV' if abs(x) < 19 and -62 < z < 8 else 'T'
    (barron(g, x, z, alto(x, z), random.uniform(0.35, 0.7), 8) if random.random() < 0.45 else roca(g, CALIZA, x, z, alto(x, z), random.uniform(0.15, 0.7), 0.7))
for x, z, g, e_ in ((-11.6, -22.6, 0.7, True), (-12.4, -25.6, -0.4, True), (11.4, -18.0, 2.5, False), (30.0, -20.0, 1.2, False), (34.0, -24.0, 1.4, False), (27.0, 10.0, 2.0, True)):
    camello('EV' if abs(x) < 18 else 'T', x, z, alto(x, z), g, e_)
for x, z in ((190, -330), (205, -345), (-110, -260), (-96, -268), (60, -330), (72, -322), (84, -330)):
    camello('T', x, z, lejos_h(x, z), random.random() * 6.28, False)
puesto('EV', 11.0, -10.4, math.pi, 0.0, mt('v-tela-0')); puesto('EV', -11.4, -8.0, 0.0, 0.0, mt('v-tela-4')); cajas('EV', -10.8, -11.4, 0.0, 4)
mesa('EV', 10.8, -3.6, 0.0, 3); sombrilla('EV', 10.8, -3.6, 0.0, TELA(), (0.15, 0.1), mt('v-blanco'))
coche_vivo('EV', 12.0, -27.6, 0.6, 0.0, mt('v-blanco')); coche_vivo('EV', -11.8, -55.5, -0.5, 0.0, quemado=True); calesa('EV', -11.8, -35.0, 0.3, 0.0)
sacos('EV', -8.5, 2.2, 1.5); sacos('EV', 8.5, 1.3, 1.6); bidon('EV', 8.8, -32.0); bidon('EV', -8.8, -41.0, 0.0, None, True); cajas('EV', -8.9, -45.0, 0.0, 3)
escombro('EV', [CALIZA, SILLAR], 9.2, -59.6, 1.7, 12); escombro('EV', [CALIZA, SILLAR], -9.4, -60.4, 1.8, 12)
for x, z, t_ in ((-13.6, -2.0, 0.9), (13.8, -22.0, 1.0)):
    palma_rica('EV', x, z, alto(x, z) - 0.1, 8.0 * t_, 0.4, 1.2, hojas=13, cocos=3)

comprobar_paso(('E', 'EP', 'P', 'EV'), z_lejos=-61.5)

# ==================================================================================
# 5. LAS PIRÁMIDES
# ==================================================================================
def piramide (grupo, cx, cz, medio, alto_, mat=None, remate=False, n=26):
    """Una pirámide con el canto roto y las caras comidas: cada cara es una rejilla que se sale y se mete."""
    mat = mat or (PIRAMIDE_F if remate else PIRAMIDE)
    f0 = random.uniform(0, 99)
    def punto (lado, i, j):                                                          # i: 0..n a lo ancho; j: 0..n cuesta arriba
        v = j / n; u = (2 * i / n - 1) * (1 - v) * medio
        canto = abs(2 * i / n - 1) > 0.999
        r_ = medio * 0.02 * (1 - v * 0.6) * (0 if j in (0, n) else 1) * ((0.35 if remate and v > 0.78 else 1))
        hunde = r_ * (vn(f0 + lado * 7 + i * 0.9, j * 0.9) * 1.5 + (vn(f0 + j * 1.3, 5.0) if canto else 0))
        w = (1 - v) * medio - (hunde if not canto else 0)
        if canto: u *= 1 - hunde / max(1.0, (1 - v) * medio); w = abs(u) if j < n else 0
        x, z = [(u, w), (w, -u), (-u, -w), (-w, u)][lado]
        return P(cx + x, cz + z, v * alto_ - (1.0 if j == 0 else 0.0))
    for lado in range(4):
        h = [V((0, -1, 0.6)), V((1, 0, 0.6)), V((0, 1, 0.6)), V((-1, 0, 0.6))][lado]
        for j in range(n):
            for i in range(n):
                q = [punto(lado, i, j), punto(lado, i + 1, j), punto(lado, i + 1, j + 1), punto(lado, i, j + 1)]
                w0, w1 = 1 - j / n, 1 - (j + 1) / n
                uv = [(0.5 + (i / n - 0.5) * w0, j / n), (0.5 + ((i + 1) / n - 0.5) * w0, j / n), (0.5 + ((i + 1) / n - 0.5) * w1, (j + 1) / n), (0.5 + (i / n - 0.5) * w1, (j + 1) / n)]
                if j == n - 1: q, uv = q[:3], uv[:3]
                cara(grupo, mat, q, uvs=uv, hacia=h)
# Las tres van en el modelo de juego: con la niebla abierta se ven jugando detrás
# de la Esfinge, como desde su templo.
piramide('EV', *KEFREN, remate=True)
piramide('EV', *KEOPS, n=20)
piramide('EV', *MICERINO, n=14)
print('KEFRÉN: el pie a z =', KEFREN[1] + KEFREN[2])
for k in range(3):                                                                   # las de las reinas: al este de Keops y al sur de Micerino
    piramide('T', KEOPS[0] - 60.0 - k * 30.0, KEOPS[1] + 150.0, 12.0, 14.0, n=8)
    piramide('T', MICERINO[0] - 85.0, MICERINO[1] - 40.0 + k * 40.0, 9.0, 10.0, n=8)
for (cx_, cz_, m_, _) in (KEFREN, KEOPS, MICERINO):                                  # el escombro al pie
    for _ in range(46):
        a_ = random.uniform(-1.2, 1.2) * m_; roca('T', CALIZA, cx_ + a_, cz_ + m_ + abs(random.gauss(0, 7)), 0.0, random.uniform(0.8, 3.0), 0.8, 4.0)
# La calzada de Kefrén: de su templo (al pie de su cara este) al templo del valle,
# a la izquierda de la Esfinge. Un terraplén de caliza, roto a trechos.
ax_, az_ = -30.0, -66.0
bx_, bz_ = KEFREN[0], KEFREN[1] + KEFREN[2] + 40.0
for a, b, c, d, h in ((-32, 32, -3, 0, 9.0), (-32, -29, -42, -3, 8.0), (29, 32, -42, -3, 8.0), (-32, 32, -42, -39, 7.0), (-12, 12, -24, -21, 6.0)):
    ruina_muro('T', [CALIZA, SILLAR], bx_ + a, bx_ + b, bz_ + c, bz_ + d, h, 4.0, (0.3, 1.0), 4.0, 0.12)
n_c = 110
for i in range(n_c):
    t = (i + 0.5) / n_c
    x0, z0 = ax_ + (bx_ - ax_) * t, az_ + (bz_ - az_) * t
    if vn(i * 0.3, 8.0) < 0.28: continue
    bloque('T', random.choice((CALIZA, SILLAR)), en(x0 + random.gauss(0, 0.2), z0, (alto(x0, z0) if abs(x0) < 64 and z0 > -196 else lejos_h(x0, z0)) - 0.8, math.atan2(bx_ - ax_, az_ - bz_) * -1), (random.uniform(4.5, 6.5), 4.6, random.uniform(1.6, 2.5)), baldosa=4.0, mella=0.1)
# Las mastabas: las tumbas de los nobles, en hileras, al este y al oeste de Keops.
for x in list(np.arange(KEOPS[0] - 140.0, KEOPS[0] - 60.0, 16.0)) + list(np.arange(KEOPS[0] + 20.0, KEOPS[0] + 160.0, 16.0)):
    for z in np.arange(KEOPS[1] - 330.0, KEOPS[1] - 140.0, 12.0) if x > KEOPS[0] else np.arange(KEOPS[1] + 130.0, KEOPS[1] + 230.0, 12.0):
        if random.random() < 0.8:
            bloque('T', random.choice((CALIZA, SILLAR)), en(float(x) + 5.5 + random.gauss(0, 0.5), float(z) + 3.5, 0.0, random.gauss(0, 0.03)), (random.uniform(9, 12), random.uniform(6, 8), random.uniform(1.4, 3.8)), baldosa=4.0, mella=0.06)

# ==================================================================================
# 6. EL DESIERTO Y, A LA ESPALDA, GIZEH
# ==================================================================================
def dunas (hasta):
    pico = [(-2600, 10)]
    while pico[-1][0] < 2600: pico.append((pico[-1][0] + random.uniform(160, 420), random.uniform(18, 50) if len(pico) % 2 else random.uniform(60, hasta)))
    return pico
cordillera('T', (MONTE_L, MONTE_M), dunas(130), 0.0, -2100.0, 800.0, nx=130, nz=9, corte=0.62, espolon=0.4)
cordillera('T', (MONTE_L, MONTE_M), dunas(110), -2000.0, -500.0, 700.0, nx=90, nz=7, giro=1.45, corte=0.62, espolon=0.4)
cordillera('T', (MONTE_L, MONTE_M), dunas(110), 2000.0, -500.0, 700.0, nx=90, nz=7, giro=-1.45, corte=0.62, espolon=0.4)
for x0, x1, z0, z1 in ((-3200.0, -1500.0, -3200.0, 3200.0), (1500.0, 3200.0, -3200.0, 3200.0), (-1500.0, 1500.0, -3200.0, -1500.0), (-1500.0, 1500.0, 1500.0, 3200.0)):
    rect('CP', DESIERTO, x0, x1, z0, z1, -0.3, 200.0)
# El pueblo llega hasta el pie mismo de la meseta: casas de ladrillo a medio hacer.
suelo('G', SOLAR, -1500.0, 1500.0, 60.0, 1500.0, 0.0, 8.0)
n_ed = 0
for gx in np.arange(-1250.0, 1250.0, 34.0):
    for gz in np.arange(108.0, 1300.0, 34.0):
        if random.random() < 0.12:
            continue
        cx, cz = gx + 17 + random.uniform(-4, 4), gz + 17 + random.uniform(-4, 4)
        ax, az = random.choice((9.0, 10.5, 12.0, 13.5)), random.choice((9.0, 10.5, 12.0, 13.5))
        cerca = min(1.0, (cz - 60.0) / 500.0)
        alto = random.choice([10, 13, 16]) + (random.choice([0, 6, 12]) if cerca > 0.3 else 0)
        caja('T', random.choice(FACHADAS), cx - ax, cx + ax, cz - az, cz + az, 0.0, alto, techo=AZOTEA)
        n_ed += 1
print('EDIFICIOS', n_ed)
for _ in range(60):
    x, z = random.uniform(-600.0, 600.0), random.uniform(62.0, 72.0)
    palmera('T', TRONCO, PALMA, x, z, alto=random.uniform(7.0, 10.0))
for x, z in ((-180.0, 150.0), (240.0, 260.0), (-420.0, 420.0), (60.0, 520.0)):          # y sus alminares
    torno('T', BLANCO, en(x, z), [(2.2, 0.0), (1.8, 22.0), (2.6, 23.0), (2.6, 24.0), (1.4, 24.3), (1.3, 32.0), (0.0, 37.0)], lados=8, tapas=(False, False))

cupula('CP', CIELO, 3300.0, 0.0, -100.0)

# ==================================================================================
# 7. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'P': ('luzS-pista', 'atlas', 'luzS'),
        'E': ('luzE', 'atlas', 'luzE'),
        'GP': ('luzG-meseta', 'planta', 'luzG'),
        'EV': ('vert-cerca', 'vert', None),
        'SV': ('vert-esfinge', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'C': ('luzC', 'atlas', 'luzC'),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-gizeh', ['P', 'E', 'GP', 'EV', 'SV', 'EP']), ('lugar-gizeh-ciudad', ['C', 'G', 'T', 'CP'])],
    # Atardecer, como en Atenas: está en el COLOR del sol. Muy naranja y fuerte, cielo flojo.
    sol_hacia=SOL, sol_color=(1.0, 0.56, 0.24), sol_fuerza=7.5, sol_ancho=4.0, cielo_fuerza=0.3, cielo_altura=6, cielo_giro=200,
    # La escala va más alta que en Atenas: con el sol a 20° al suelo le llega un tercio
    # de la luz, y la arena, que es más subida de color que la roca, salía apagada.
    escala=0.72, satura=1.0, no_alumbran=('CP',), suaves=('monte-lejos', 'monte-medio'), fundir=True)
