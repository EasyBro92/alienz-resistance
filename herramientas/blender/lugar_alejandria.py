# Alejandría: la explanada de la fortaleza de Qaitbay, con ella de frente al fondo (07/10/2026).
#   blender -b -P herramientas/blender/lugar_alejandria.py              (entero)
#   blender -b -P herramientas/blender/lugar_alejandria.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_alejandria.py -- --reusar  (retocar la luz)
#
# Isidro, tras Grecia («Atenas ha quedado espectacular»): «sigue con Egipto». Para
# Alejandría eligió la FORTALEZA DE QAITBAY (la que se levantó con las piedras del
# Faro, en la punta del puerto), los alienz SALEN DE LA FORTALEZA, DE DÍA y con
# llegada larga. Misma receta que los demás lugares de luz horneada (horneado.py).
#
# Cómo está puesto. Se llega a la fortaleza por un espigón largo; se juega en él,
# mirando hacia ella (al noreste), con el sol de media mañana a la espalda:
#   · al FONDO, el muro de fuera con su puerta entre dos cubos y, asomando por
#     encima, la torre del homenaje con sus cuatro torreones: lo que hace de
#     Qaitbay Qaitbay. La torre va a 0,7 de su tamaño (12 m: lo que cabe jugando).
#   · Los alienz nacen DENTRO de la torre, cruzan el patio y salen por la puerta
#     del muro, que es ESTRECHA: vienen en abanico cerrado hasta cruzarla y se
#     abren a sus carriles después (`entrada.abanico` en la misión).
#   · a la IZQUIERDA, el mar abierto rompiendo en la escollera; a la DERECHA, el
#     puerto del Este con sus barcas de pesca y una faluca, y la base alien en un
#     baluarte redondo del espigón.
#   · Solo en el vuelo: el puerto entero en su bahía redonda, la Corniche con su
#     pared de casas, la mezquita de Abu al-Abbas, la Biblioteca al otro lado, y
#     fondeado fuera el barco de Creta de la historia.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import *

SOL = (0.42, 0.76, 0.5)                  # media mañana: del sureste, a la espalda y algo a la derecha
iniciar('alejandria', 1477, eje=(0.0, -88.0), encendidas=0.0, reflejo=(0.07, 0.11, 0.2))

PASEO = 9.4                              # media anchura del espigón (el pretil va de ahí a 10)
MAR_Y = -2.2
Z_MURO = -67.0                           # la cara del muro de fuera, la de la puerta
GROSOR = 2.2
PUERTA = 2.6                             # media anchura de la puerta
ALTO_MURO = 5.4
Z_TORRE = -88.0                          # la cara de la torre del homenaje
TORRE_X, TORRE_F, TORRE_H = 10.5, 21.0, 10.9
ISLA = 37.0                              # media anchura del recinto
Z_FONDO = -127.0
BASE = (12.6, -44.0)
BAHIA, RADIO = (650.0, -40.0), 640.0     # el puerto del Este: una bahía casi redonda a la derecha del espigón

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
# --- la planta: el espigón, la isla de roca y la bahía (14/12) ----------------------------------
PX0, PX1, PZ0, PZ1 = -PASEO, PASEO, -62.0, 12.0
# Una sola cuenta dice dónde hay tierra: el espigón es recto donde se juega y detrás se abre y se curva
# hacia la ciudad; la fortaleza va en una isla de roca de borde desigual, y al fondo la bahía redonda.
izq = lambda z: -10.0 - 0.0016 * np.clip(np.asarray(z, float) - 14.0, 0, None) ** 2
der = lambda z: 10.0 + 0.0027 * np.clip(np.asarray(z, float) - 14.0, 0, None) ** 2
def tierra_np (x, z):
    r_ = 7.0 * (vn_np(x / 9.0, z / 9.0) - 0.5) + 3.0 * (vn_np(x / 3.4, z / 3.4) - 0.5)
    muelle = np.where(z > PZ0, np.minimum(x - izq(z), der(z) - x), np.where(z > -72, 10.0 - np.abs(x) + r_ * 0.6, -99.0))
    isla = (1 - (np.abs(x / 49.0) ** 4 + np.abs((z + 97.0) / 39.0) ** 4) ** 0.25) * 42.0 + r_
    costa = np.where(z > 50.0, np.minimum(np.hypot(x - BAHIA[0], z - BAHIA[1]) - RADIO, x - izq(z)), -99.0)
    return np.maximum(np.maximum(muelle, isla), costa)
tierra = lambda x, z: float(tierra_np(np.array([float(x)]), np.array([float(z)]))[0])
CESPEDES = ((-24.0, -80.0, 10.0, 8.0), (25.0, -82.0, 9.0, 9.0), (-27.0, -103.0, 8.0, 13.0), (28.0, -107.0, 8.0, 12.0), (0.0, 66.0, 5.0, 12.0), (-8.0, 104.0, 8.0, 14.0), (22.0, 112.0, 9.0, 13.0))
cesped, cesped_np = manchon(CESPEDES, 0.3)
def explanada (p):
    """El enlosado de caliza del espigón, gastado y con la arena que mete el viento, la rosa de los
    vientos, la tierra y los céspedes del patio de armas y la roca de la orilla."""
    mx, mz = p.mx, p.mz
    f = tierra_np(mx, mz)
    arena = p.foto('sand_01', 0xdcc596, 0.45) * (0.84 + 0.26 * p.nb(3))[..., None]
    p.a = p.foto('sandy_gravel_02', 0xcdb88e, 0.5) * (0.78 + 0.4 * p.nb(5))[..., None]
    piso = p.losas(1.25, 0.8, ((0.87, 0.8, 0.66), (0.82, 0.74, 0.59), (0.78, 0.72, 0.62), (0.88, 0.83, 0.73)), 0.04 if p.kx > 8 else 0.1, 0.34)
    en_muelle = np.clip((0.0 + (mz + 66.5) * 3), 0, 1) * np.clip((10.4 - np.abs(mx)) * 4 + np.clip(mz - 14, 0, None) * 9, 0, 1)
    entra = np.clip((7.0 + 1.2 * (p.nb(2) - 0.5) - np.abs(mx)) * 3, 0, 1) * (mz > -96) * (mz < -60)
    p.pinta(np.maximum(en_muelle, entra), piso)
    granito = np.array((0.64, 0.46, 0.4), np.float32) * (0.72 + 0.5 * p.nb(0.35))[..., None]
    basalto = np.array((0.37, 0.36, 0.37), np.float32) * (0.75 + 0.45 * p.nb(0.35))[..., None]
    g = np.clip(p.nb(1.6) * 2.4 - 0.35, 0.12, 0.92)
    for d, w, t in ((np.abs(mx) - 7.9 - 0.12 * np.sin(mz / 2.6), 0.34, granito), (np.abs(mx) - 7.3 - 0.12 * np.sin(mz / 2.6), 0.07, basalto), ((mz + 62 + 8.5) % 17.0 - 8.5 + 0.2 * np.sin(mx / 2.0), 0.36, granito)):
        p.pinta(np.clip((w - np.abs(d)) * 12, 0, 1) * g * (mz > -66) * (mz < 30), t)
    # La rosa de los vientos, de basalto y mármol, comida por los pasos.
    dx, dz = mx, mz + 26.0
    r, ang = np.hypot(dx, dz), np.arctan2(dz, dx)
    p.pinta((np.clip((0.17 - np.abs(r - 3.3)) * 14, 0, 1) + np.clip((0.06 - np.abs(r - 2.9)) * 14, 0, 1)) * g, basalto)
    for puntas, largo, ancho, giro in ((4, 2.75, 0.5, 0.0), (4, 1.9, 0.42, math.pi / 4)):
        t = ((ang - giro + math.pi / puntas) % (2 * math.pi / puntas)) - math.pi / puntas
        dentro = np.clip((ancho * (1 - r * np.cos(t) / largo) - np.abs(np.sin(t)) * r) * 14, 0, 1) * (np.cos(t) > 0) * (r < largo)
        p.pinta(dentro * (t < 0) * np.clip(g + 0.2, 0, 0.95), basalto); p.pinta(dentro * (t >= 0) * np.clip(g + 0.2, 0, 0.95), (0.93, 0.9, 0.83))
    c = cesped_np(mx, mz)
    p.pinta((c + 0.04) * 14, p.foto('brown_mud_dry', 0xa07c54, 0.5)); p.pinta((c - 0.03) * 10, p.hierba(0x8aa24a, 0xb0a45c))
    lado_ = np.clip((np.abs(mx) - 6.5) / 4.0, 0, 1) * (mz < 14)
    p.pinta(np.clip((p.nb(4.5, 3.0) + 0.42 * lado_ - 0.62) * 4, 0, 0.9) * (1 - np.clip(c * 10, 0, 1)), arena)
    p.calzada(mx - (izq(mz) + der(mz)) / 2 - 4.0 * np.sin(mz / 26.0) - 400.0 * (mz < 84), 5.2)
    roca_ = p.foto('rock_face_03', 0xb8a98c, 0.6) * (0.72 + 0.44 * p.nb(2))[..., None]
    orilla_ = np.where(mz > PZ0, 99.0, f)
    p.pinta(np.clip((6.5 - orilla_ + 4 * (p.nb(3) - 0.5)) * 0.7, 0, 1), roca_)
    p.pinta(np.clip((1.6 - orilla_ + 2 * (p.nb(2) - 0.5)) * 0.9, 0, 0.75), roca_ * np.array((0.5, 0.52, 0.42), np.float32))
def tex_pista ():
    p = Plano(1024, 3072, PX0, PX1, PZ0, PZ1, 512)
    explanada(p)
    q = Huellas(p.a, PX0, PX1, PZ0, PZ1)
    gastar(q, ((5.2, -14.0, 1.4), (-4.8, -41.0, 1.5), (3.0, -55.0, 1.2)), hojas=((0.86, 0.8, 0.66), (0.6, 0.5, 0.34), (0.5, 0.48, 0.42)), hierba=False)
    q.pisadas(24, -7, 7)
    q.rodadas(lambda z: -2.6 + 1.5 * np.sin(z / 13.0), k=0.4)
    return guardar('pista', np.clip(q.a, 0, 1), 88)

MX0, MX1, MZ0, MZ1 = -420.0, 420.0, -480.0, 360.0
def tex_mar_planta ():
    """El Mediterráneo en planta: turquesa sobre la losa de caliza, praderas oscuras y la espuma en la roca."""
    p = Plano(1280, 1280, MX0, MX1, MZ0, MZ1, 64)
    f = tierra_np(p.mx, p.mz)
    h = np.clip(-f / 110.0 + 0.6 * (p.nb(60, 90) - 0.5), 0, 1)[..., None]
    p.a = np.array((0.4, 0.72, 0.7), np.float32) * (1 - h) ** 2 + np.array((0.1, 0.4, 0.56), np.float32) * (1 - (1 - h) ** 2)
    p.pinta(np.clip((p.nb(14, 20) - 0.55) * 5, 0, 0.6) * np.clip(1 + f / 100.0, 0, 1), (0.1, 0.36, 0.42))
    p.pinta(np.clip((p.nb(5, 22) - 0.6) * 3, 0, 0.3), (0.34, 0.62, 0.72))
    mar_abierto = np.clip(0.35 + np.clip((10.0 - p.mx) / 12.0, 0, 1) + (p.mz < -70) * 0.7, 0, 1)                   # en el puerto no rompe
    for d, w, k in ((1.6, 2.4, 0.95), (9.0, 1.2, 0.7), (20.0, 1.3, 0.5)):
        onda = np.abs(-f - d - 7.0 * (p.nb(26) - 0.5) * (d > 3))
        p.pinta(np.clip((w - onda) * 1.2, 0, 1) * np.clip((p.nb(3.5) - 0.36) * 5, 0, 1) * k * mar_abierto, (0.97, 0.98, 0.97))
    borde = np.clip(np.minimum(np.minimum(p.mx - MX0, MX1 - p.mx), np.minimum(p.mz - MZ0, MZ1 - p.mz)) / 60.0, 0, 1)
    p.pinta(1 - borde, (0.1, 0.4, 0.56))
    return p.guardar('mar-planta', 88)

def tex_homenaje ():
    """La cara de la torre del homenaje: sillería clara, tres pisos de ventanas
    de medio punto, el cuerpo saliente de la entrada con su arco y las ménsulas
    del adarve arriba."""
    W, Hh = 1024, 512
    a = np.tile(foto('sandstone_blocks_08', 128, 0xe3d8b8, 0.5), (4, 8, 1))
    a *= (0.92 + 0.14 * nube(Hh, W, 6, 12))[..., None]
    ch = np.clip((nube(Hh, W, 3, 60) - 0.5) * 2.4, 0, 0.5)[..., None]
    a = a * (1 - ch) + a * np.array((0.56, 0.5, 0.4), np.float32) * ch
    yy = np.linspace(0, 1, Hh, dtype=np.float32)[:, None, None]
    a *= 1 - 0.14 * np.clip((yy - 0.8) / 0.2, 0, 1)                  # el salitre del pie
    fila = lambda h: int((1 - h) * Hh)
    def hueco (cx, h0, h1, ancho, arco=True):
        f0, f1 = fila(h1), fila(h0)
        for dc in range(-ancho // 2 - 3, ancho // 2 + 4):
            cc = cx + dc
            if cc < 0 or cc >= W:
                continue
            for f in range(max(0, f0 - 3), min(Hh, f1)):
                arriba = f - f0
                if arco and arriba < ancho // 2 and (dc / (ancho / 2)) ** 2 + ((ancho / 2 - arriba) / (ancho / 2)) ** 2 > 1:
                    continue
                if abs(dc) <= ancho // 2 and arriba >= 0:
                    a[f, cc] = np.array((0.1, 0.09, 0.08)) * (1 + 0.5 * (f1 - f) / max(1, f1 - f0))
                else:
                    a[f, cc] = np.clip(a[f, cc] * 1.12, 0, 1)
    # El cuerpo de la entrada, en el centro: un paño algo más claro con su gran arco.
    a[fila(0.72):, 372:652] = np.clip(a[fila(0.72):, 372:652] * 1.06, 0, 1)
    a[fila(0.72):fila(0.72) + 4, 372:652] *= 0.6
    a[fila(0.72):, 372:376] *= 0.62; a[fila(0.72):, 648:652] *= 0.62
    hueco(512, 0.0, 0.36, 214)
    for h in (0.46, 0.66):
        for cx in range(90, W, 140):
            if abs(cx - 512) < 150 and h < 0.6:
                continue
            hueco(cx, h, h + 0.1, 22)
    for cx in (442, 512, 582):
        hueco(cx, 0.44, 0.56, 20)
    f = fila(0.9)                                                    # las ménsulas del adarve
    a[f:f + 5] = np.clip(a[f:f + 5] * 1.1, 0, 1)
    for c in range(0, W, 26):
        a[fila(0.975):f, c:c + 13] *= 0.52
    a[fila(0.975) - 3:fila(0.975)] *= 0.62
    return guardar('homenaje', np.clip(a, 0, 1), 90)

def tex_bandera ():
    """La bandera de Egipto: roja, blanca y negra, con el águila dorada en medio."""
    a = lienzo(180, 270, (0.93, 0.93, 0.91))
    a[:60] = (0.78, 0.1, 0.12); a[120:] = (0.06, 0.06, 0.07)
    yy, xx = np.mgrid[0:180, 0:270]
    a[((xx - 135) / 13.0) ** 2 + ((yy - 90) / 20.0) ** 2 < 1] = (0.78, 0.62, 0.2)
    a[(np.abs(xx - 135) < 24) & (np.abs(yy - 84) < 5)] = (0.78, 0.62, 0.2)
    return guardar('bandera-egipto', a, 90)

PISTA = material('pista', tex_pista(), rug=0.95)
LADO_LOSAS = 4.0
LOSAS = material('losas', de_polyhaven('pavement_02', 512, 0xd2c19c, 0.5), rug=0.95)
SILLERIA = material('silleria', tex_silleria('silleria', 0xe0cfa4, chorros=0.14), rug=0.9)      # la caliza clara de la fortaleza
SILLERIA_O = material('silleria-oscura', de_polyhaven('sandstone_blocks_08', 512, 0xc9bb98, 0.55), rug=0.9)
MAMPUESTO = material('mampuesto', de_polyhaven('yellow_stone_wall', 512, 0xd6c8a2, 0.55), rug=0.95)
HOMENAJE = material('homenaje', tex_homenaje(), rug=0.9)
PATIO = material('patio', de_polyhaven('sandy_gravel_02', 512, 0xd4c19a, 0.4), rug=1.0)
ROCA = material('roca', de_polyhaven('rock_face_03', 512, 0x9a948a, 0.7), rug=0.95)
HORMIGON_T = material('hormigon-mar', de_polyhaven('concrete_floor_worn_001', 512, 0xaaa69c, 0.6), rug=0.95)
SOLAR = material('solar', de_polyhaven('pavement_02', 512, 0xb5ab98, 0.5), rug=0.9)
CALZADA = material('calzada', tex_calzada(), rug=0.95)
ARENA = material('arena', de_polyhaven('sand_01', 512, 0xdcc79c, 0.35), rug=1.0)
AZOTEA = material('azotea', tex_azotea((0.72, 0.68, 0.6)))
BANDERA = material('bandera', tex_bandera(), rug=0.9)
GRANITO = material('granito-rosa', de_polyhaven('rock_tile_floor', 256, 0xa8806c, 0.6), rug=0.9)
# OJO: los colores lisos van en LINEAL.
HIERRO = material('hierro', color=(0.02, 0.022, 0.025), rug=0.5)
FUNDICION = material('fundicion', color=(0.03, 0.035, 0.035), rug=0.6)
MADERA = material('madera', color=(0.16, 0.09, 0.045), rug=0.9)
MADERA_CLARA = material('madera-clara', color=(0.42, 0.28, 0.14), rug=0.9)
BLANCO = material('blanco', color=(0.8, 0.79, 0.74), rug=0.7)
VELA = material('vela', color=(0.8, 0.76, 0.64), rug=0.9)
CABO = material('cabo', color=(0.3, 0.26, 0.2), rug=0.9)
RED = material('red', color=(0.25, 0.08, 0.05), rug=1.0)
NEGRO = material('negro', color=(0.008, 0.01, 0.01))
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
BRILLO_HONDO = material('brillo-hondo', color=(0.06, 0.42, 0.18), emite=1.0)
ESPUMA = material('espuma', color=(0.86, 0.9, 0.9), rug=0.6)
BARCAS = [material(f'barca-{i}', color=c, rug=0.6) for i, c in enumerate([(0.03, 0.2, 0.5), (0.02, 0.3, 0.22), (0.75, 0.55, 0.06), (0.8, 0.8, 0.74), (0.5, 0.06, 0.04), (0.05, 0.4, 0.5)])]
PALMA = [material(f'palma-{i}', color=c, rug=1.0) for i, c in enumerate([(0.08, 0.17, 0.05), (0.11, 0.2, 0.06)])]
TRONCO = material('tronco', color=(0.14, 0.1, 0.07))
CASCO_NEGRO = material('casco-negro', color=(0.02, 0.02, 0.022), rug=0.6)
CASCO_ROJO = material('casco-rojo', color=(0.3, 0.03, 0.025), rug=0.6)
CONTENEDORES = [material(f'contenedor-{i}', color=c, rug=0.6) for i, c in enumerate([(0.5, 0.08, 0.05), (0.04, 0.16, 0.4), (0.6, 0.4, 0.05), (0.05, 0.3, 0.2), (0.5, 0.5, 0.48)])]
ALUMINIO = material('aluminio', color=(0.6, 0.64, 0.68), rug=0.3)
LLANO = material('llano', color=(0.5, 0.44, 0.34), rug=1.0)
# Alejandría: beige, crema y blanco gastado por el salitre.
FACHADAS = [material(f'f-alejandria-{i}', tex_crema(f'alejandria-{i}', c, balcon=0.8)) for i, c in enumerate(
    [(0.9, 0.84, 0.7), (0.86, 0.8, 0.66), (0.93, 0.9, 0.82), (0.84, 0.76, 0.6)])] + \
    [material(f'f-alejandria-p{i}', tex_postigos(f'alejandria-p{i}', b, p)) for i, (b, p) in enumerate(
        [((0.9, 0.82, 0.64), (0.3, 0.4, 0.34)), ((0.88, 0.84, 0.76), (0.36, 0.3, 0.24))])]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.86, 0.9, 0.93)), (0.07, (0.76, 0.85, 0.95)), (0.25, (0.46, 0.69, 0.94)), (0.6, (0.24, 0.5, 0.88)), (1.0, (0.13, 0.36, 0.78))],
    (SOL[0], SOL[2]), 0.54, (0.28, 0.24, 0.15), ((1.0, 1.0, 1.0), (0.92, 0.94, 0.98)), cuanta_nube=0.15), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. EL ESPIGÓN, LA ISLA Y EL MAR (14/12: en planta, con su roca y su curva)
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-70, 70), (-190, 96))
cerca_p = Plano(1280, 2304, -56.0, 56.0, -142.0, 60.0); explanada(cerca_p)
lejos_p = Plano(1024, 1024, -130.0, 130.0, 40.0, 300.0, 64); explanada(lejos_p)
CERCA_M = material('espigon-cerca', cerca_p.guardar('espigon-cerca'), rug=1.0)
LEJOS_M = material('espigon-lejos', lejos_p.guardar('espigon-lejos'), rug=1.0)
def alto (x, z):
    if z >= PZ0:
        return 0.0 if z < 52 else sm(0, 0.2, cesped(x, z)) * 0.5
    f = tierra(x, z)
    dentro_m = abs(x) < ISLA - 2 and Z_FONDO < z < Z_MURO
    if dentro_m:
        return sm(0, 0.2, cesped(x, z)) * (0.3 + 0.8 * fbm(x / 7.0, z / 7.0)) * sm(8, 11, abs(x))
    if abs(x) < 9.5 and z > Z_MURO - 3: return 0.0
    cerca_muro = sm(0, 3.5, max(abs(x) - ISLA - 3, Z_FONDO - 3 - z, (z - Z_MURO - 0.5) if abs(x) > 9.5 else 0))
    return cerca_muro * (-3.9 * (1 - sm(-3.0, 8.0, f)) + 1.5 * (vn(x / 2.8, z / 2.8) - 0.5) * sm(-4, 0, f) * (1 - sm(5, 11, f)))
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
for x0, x1, z0, z1 in ((-10.0, PX0, PZ0, PZ1), (PX1, 10.0, PZ0, PZ1)):
    malla_suelo('GN', CERCA_M, [x0, x1], pasos((z0, z1, 12.0)), cerca_p.zona, lambda x, z: 0.0)
def banda (mat, zona, zs, n):                                                      # el espigón que se abre: entre sus dos orillas
    for a, b in zip(zs, zs[1:]):
        uv = lambda x, z: (min(0.9995, max(0.0005, (x - zona[0]) / (zona[1] - zona[0]))), min(0.9995, max(0.0005, 1 - (z - zona[2]) / (zona[3] - zona[2]))))
        for i in range(n):
            x = lambda t, z: float(izq(z)) + (float(der(z)) - float(izq(z))) * t / n
            e = [(x(i, b), b), (x(i + 1, b), b), (x(i + 1, a), a), (x(i, a), a)]
            cara('GN', mat, [P(p_, q_, alto(p_, q_)) for p_, q_ in e], uvs=[uv(p_, q_) for p_, q_ in e], hacia=ARRIBA)
banda(CERCA_M, cerca_p.zona, pasos((PZ1, 60.0, 8.0)), 6)
banda(LEJOS_M, lejos_p.zona, pasos((60.0, 240.0, 8.0)), 10)
malla_suelo('GN', CERCA_M, pasos((-56.0, -10.0, 2.1), (-10.0, 10.0, 4.0), (10.0, 56.0, 2.1)), pasos((-142.0, Z_MURO, 2.1), (Z_MURO, PZ0, 1.7)), cerca_p.zona, alto, lambda x, z: tierra(x, z) < -9)
suave('GN', CERCA_M); suave('GN', LEJOS_M)
MAR_P = material('mar-planta', tex_mar_planta(), rug=0.1)
MAR_L = material('mar-lejos', color=(0.0103, 0.133, 0.274), rug=0.1)
rect('EP', MAR_P, MX0, MX1, MZ0, MZ1, MAR_Y, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
for x0, x1, z0, z1 in ((-3200, MX0, -3200, 3200), (MX1, 3200, -3200, 3200), (MX0, MX1, -3200, MZ0), (MX0, MX1, MZ1, 3200)):
    rect('CP', MAR_L, x0, x1, z0, z1, MAR_Y, baldosa=60.0)
for lado, s in ((izq, -1), (der, 1)):                                                # los muros del espigón y su pretil, a tramos
    zz = pasos((PZ0 + 2, 14.0, 4.0), (14.0, 130.0, 5.0))
    for a, b in zip([PZ0 - 5] + zz, zz):
        ca, cb = float(lado(a)), float(lado(b)); g = 'E' if b < 20 else 'T'
        cara(g, MAMPUESTO, [P(cb, b, MAR_Y - 1.5), P(ca, a, MAR_Y - 1.5), P(ca, a, 0.0), P(cb, b, 0.0)], hacia=V((s, 0, 0)), baldosa=4.0)
    for a, b in zip(zz, zz[1:]):
        ca, cb = float(lado(a)), float(lado(b)); g = 'P' if b < 20 else 'T'
        if s > 0 and b > BASE[1] - 4.6 and a < BASE[1] + 4.6:
            continue
        if b < 12 and (round(a) in (-28, -44) and s < 0 or round(a) == -4 and s > 0):           # donde pegó un obús
            escombro('EV', [SILLERIA, SILLERIA_O], s * 9.3, (a + b) / 2, 1.5, 12); continue
        gi, la = math.atan2(ca - cb, b - a), math.hypot(ca - cb, b - a)
        m4 = en((ca + cb) / 2 - s * 0.3, (a + b) / 2, 0.0, gi)
        bloque(g, SILLERIA, m4, (0.6, la + 0.02, 0.82), baldosa=6.0, mella=0.02)
        bloque(g, SILLERIA_O, m4 @ M.Translation(V((0, 0, 0.82))), (0.78, la - 0.05, 0.17), baldosa=2.0, mella=0.05)

# --- el baluarte redondo de la derecha, donde se plantó la base alien -----------------------------
baluarte = [(BASE[0] + 5.15 * math.cos(2 * math.pi * i / 28), BASE[1] + 5.15 * math.sin(2 * math.pi * i / 28)) for i in range(28)]
# Su suelo va con la pista (grupo 'P'): en el mapa de luz del suelo se pisaría con las tiras del espigón.
cara('P', LOSAS, [P(x, z, 0.05) for x, z in baluarte], hacia=ARRIBA, baldosa=LADO_LOSAS)
fuera = [baluarte[i % 28] for i in range(19, 38)]                                    # el arco que da al agua, seguido
franja('P', MAMPUESTO, fuera, 0.0, fuera, MAR_Y - 1.5, V((1, 0, 0)), u_baldosa=4.0, v0=1.0, v1=0.0, cerrada=False)
torno('P', SILLERIA, en(BASE[0], BASE[1]), [(5.15, 0.0), (5.15, 0.62), (4.7, 0.62), (4.7, 0.03)], lados=28, u_rep=12, v_m=1.2, tapas=(False, False))

def canon (x, z, giro):
    """Un cañón de hierro en su cureña de madera, apuntando hacia `giro` (0 = +x)."""
    c, s = math.cos(giro), math.sin(giro)
    Y0 = 0.42                                                                        # la explanada de piedra: la caña pasa por encima del pretil
    eje = lambda d, lado, y: P(x + d * c - lado * s, z - d * s - lado * c, y + Y0)
    bloque('P', SILLERIA_O, en(x - 0.1 * c, z), (2.3, 1.5, Y0), mella=0.02)
    for lado in (-0.36, 0.36):                                                       # las gualderas
        cara('P', MADERA, [eje(-1.0, lado, 0.2), eje(0.7, lado, 0.2), eje(0.7, lado, 0.75), eje(-1.0, lado, 0.5)])
        cara('P', MADERA, [eje(-1.0, lado * 0.72, 0.2), eje(0.7, lado * 0.72, 0.2), eje(0.7, lado * 0.72, 0.75), eje(-1.0, lado * 0.72, 0.5)])
        cara('P', MADERA, [eje(-1.0, lado, 0.5), eje(0.7, lado, 0.75), eje(0.7, lado * 0.72, 0.75), eje(-1.0, lado * 0.72, 0.5)], hacia=ARRIBA)
        for d in (-0.62, 0.42):
            torno('P', MADERA, M.Translation(eje(d, lado * 1.22, 0.24)) @ mathutils.Euler((math.pi / 2, 0, giro)).to_matrix().to_4x4(), [(0.24, -0.06), (0.24, 0.06)], lados=10)
    torno('P', HIERRO, M.Translation(eje(-1.05, 0, 0.82)) @ mathutils.Euler((0, math.pi / 2 - 0.06, -giro)).to_matrix().to_4x4(),
          [(0.0, -0.12), (0.2, 0.0), (0.24, 0.12), (0.22, 0.5), (0.19, 1.6), (0.21, 2.25), (0.17, 2.3), (0.11, 2.3)], lados=10, tapas=(False, False))

def balas (x, z):
    """Una pila de balas de cañón."""
    for dx, dz, y in ((-0.2, -0.2, 0.18), (0.2, -0.2, 0.18), (-0.2, 0.2, 0.18), (0.2, 0.2, 0.18), (0.0, 0.0, 0.46)):
        copa('EV', HIERRO, x + dx, z + dz, y, 0.2, 0.2, sub=1, baila=0.0)

# Las troneras del pretil, con su cañón asomado al agua.
for s, z in ((1, -12.0), (1, -27.0), (-1, -9.0), (-1, -35.0), (-1, -52.0), (1, -57.0)):
    canon(s * 8.85, z, 0.0 if s > 0 else math.pi)
    balas(s * 8.5, z + 1.7)
for z in np.arange(3.0, -60.0, -17.5):
    for s in (-1, 1):
        if s > 0 and abs(z - BASE[1]) < 6.5:
            continue
        farol('EV', s * 9.0, z - 4.0, 0.0, 4.8, 2 if s < 0 else 1)
# Lo que hay en el espigón de verdad: las calesas, los carros de maíz asado y altramuces, los pescadores.
calesa('EV', -8.9, -17.6, 0.2); puesto('EV', 8.9, -20.6, math.pi, 0.0, mt('v-tela-0')); puesto('EV', -9.0, -24.0, 0.0, 0.0, mt('v-tela-3'))
mesa('EV', 8.8, -7.0, 0.0, 2); sombrilla('EV', 8.8, -7.0, 0.0, TELA(), (0.15, 0.1), mt('v-blanco')); mesa('EV', -8.9, -57.0, 0.0, 2, None, True)
banco('EV', -8.9, -2.6, math.pi); banco('EV', -9.0, -47.0, math.pi)
for x, z in ((8.6, -31.5), (8.9, -33.0), (-8.8, -39.6)):                             # redes amontonadas, con sus corchos
    elipsoide('EV', RED, en(x, z, 0.1, random.random() * 3), (0.75, 0.6, 0.36), 2)
    for _ in range(7):
        a_ = random.random() * 6.28
        elipsoide('EV', mt('v-tela-1'), en(x + 0.6 * math.cos(a_), z + 0.5 * math.sin(a_), 0.34), (0.08, 0.08, 0.08), 1)
cajas('EV', 8.9, -35.2, 0.0, 4, MADERA_CLARA); bidon('EV', -8.8, -41.6); bidon('EV', -8.9, -42.7, 0.0, None, True)
sacos('EV', -8.5, 2.0, 1.5); sacos('EV', 8.5, 1.2, 1.6); sacos('EV', 8.7, -51.0, 0.4)
for x, z in ((-11.8, -63.2), (12.4, -62.6)):
    coche_vivo('EV', x, z, random.uniform(-0.7, 0.7), 0.0, quemado=True) if x > 0 else calesa('EV', x, z, 2.6, 0.0, mt('v-tela-1'))

# --- la escollera del mar abierto, en montones, con los cubos de hormigón de la Corniche; y la roca de la isla
for _ in range(620):
    z = random.uniform(-140.0, 70.0)
    if z > PZ0:
        x = float(izq(z)) - abs(random.gauss(1.4, 2.0)) - 0.4; y = -0.4 - 0.36 * abs(x - float(izq(z)))
        if y < MAR_Y: continue
    else:
        x = random.uniform(-55.0, 55.0); y = alto(x, z)
        if not -4.5 < tierra(x, z) < 4.0 or (abs(x) < 11 and z > -70): continue
    r = random.choice((0.5, 0.8, 1.2, 1.2, 1.8))
    if vn(x / 5.0, z / 6.0) < 0.32 and r > 1: continue
    g = 'EV' if -66 < z < 8 and abs(x) < 22 else 'T'
    if z > PZ0 and random.random() < 0.45:
        bloque(g, HORMIGON_T, en(x, z, max(MAR_Y - 0.4, y - 0.5), random.random() * 3, (random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6))), (r * 1.2, r * 1.3, r * 1.1), baldosa=6.0, mella=0.12)
    else:
        roca(g, ROCA, x, z, max(MAR_Y + 0.1 * r, y), r, 0.75, 3.0)
for x, z, giro in ((11.9, -16.0, 0.1), (12.0, -27.0, -0.1), (12.0, -33.6, 0.2), (16.0, -22.0, 1.1), (19.5, -33.0, 0.4), (21.0, -50.0, 2.4), (12.0, -5.0, 0.0), (24.0, -14.0, 1.9)):
    barca_viva('EV' if x < 18 else 'T', x, z, giro, MAR_Y, random.uniform(4.6, 6.4), random.choice(BARCAS), random.choice(BARCAS))
faluca_viva('EV', 14.6, -56.0, 0.5, MAR_Y, 7.0)
for _ in range(34):
    x, z = random.uniform(20, 330), random.uniform(-230, 60)
    if tierra(x, z) < -12:
        (faluca_viva if random.random() < 0.35 else barca_viva)('T', x, z, random.random() * 6.28, MAR_Y, random.uniform(6, 10))

# ==================================================================================
# 3. LA FORTALEZA: EL MURO DE FUERA, LA PUERTA Y LA TORRE DEL HOMENAJE
# ==================================================================================
# El recinto, sobre su roca: el suelo ya viene de la planta. Palmeras y matas por el patio y la orilla.
def planta_patio (x, z, c):
    palma_rica('T', x, z, alto(x, z) - 0.1, random.uniform(6.0, 10.5), random.random() * 6.28, random.uniform(0.3, 1.8), hojas=11, cocos=2)
bosquete(30, (-ISLA + 4, ISLA - 4, Z_FONDO + 5, Z_MURO - 5), lambda x, z: abs(x) > 21.5 and cesped(x, z) > 0.05, planta_patio, 0.2)
bosquete(26, (-30, 60, 58, 170), lambda x, z: cesped(x, z) > 0.05 and tierra(x, z) > 4, planta_patio, 0.2)
for x, z in ((-13.4, -63.9), (13.9, -64.2), (-17.0, -64.4)):
    palma_rica('EV', x, z, -0.1, random.uniform(6.5, 8.5), math.pi + random.gauss(0, 0.5), random.uniform(0.6, 1.8), hojas=13, cocos=3)
matorral(260, (-ISLA + 3, ISLA - 3, Z_FONDO + 4, Z_MURO - 4), lambda x, z: cesped(x, z) > 0.03, alto, cesped)
for _ in range(150):                                                                 # la barrilla y la hierba seca entre las rocas
    x, z = random.uniform(-54, 54), random.uniform(-138, -62)
    if 3.0 < tierra(x, z) < 10 and not (abs(x) < ISLA + 1 and Z_FONDO - 1 < z < Z_MURO + 1) and abs(x) > 11:
        (barron if random.random() < 0.6 else mata)('T', x, z, alto(x, z), random.uniform(0.4, 0.9))

def arco_de_muro (grupo, mat, z, medio, y_arranque, y_tope, mira, n=10):
    """El paño de muro que queda sobre una puerta de medio punto, en la cara `z`."""
    pts = [(medio * math.cos(math.pi * i / n), y_arranque + medio * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        cara(grupo, mat, [P(x0, z, y0), P(x1, z, y1), P(x1, z, y_tope), P(x0, z, y_tope)], hacia=V((0, -mira, 0)),
             uvs=[(x0 / 3.0, y0 / 3.0), (x1 / 3.0, y1 / 3.0), (x1 / 3.0, y_tope / 3.0), (x0 / 3.0, y_tope / 3.0)])
    return pts

Z_DENTRO = Z_MURO - GROSOR
Y_ARR = 1.5                                                                          # donde arranca el arco de la puerta
for s in (-1, 1):
    caja('P', SILLERIA, min(s * PUERTA, s * ISLA), max(s * PUERTA, s * ISLA), Z_DENTRO, Z_MURO, -0.1, ALTO_MURO, baldosa=6.0)
arco = arco_de_muro('P', SILLERIA, Z_MURO, PUERTA, Y_ARR, ALTO_MURO, 1)
arco_de_muro('P', SILLERIA, Z_DENTRO, PUERTA, Y_ARR, ALTO_MURO, -1)
for (x0, y0), (x1, y1) in zip(arco, arco[1:]):                                       # la bóveda del paso
    cara('P', SILLERIA_O, [P(x0, Z_MURO, y0), P(x1, Z_MURO, y1), P(x1, Z_DENTRO, y1), P(x0, Z_DENTRO, y0)], hacia=V((-(x0 + x1), 0, -1)), baldosa=2.0)
rect('P', SILLERIA_O, -PUERTA, PUERTA, Z_DENTRO, Z_MURO, ALTO_MURO, 3.0)
# El adarve y sus almenas.
for x in np.arange(-ISLA + 0.5, ISLA, 1.5):
    if 3.2 < abs(x) < 7.6:
        continue                                                                     # ahí van los dos cubos
    almena('EV', SILLERIA, float(x), Z_MURO - 0.3, ALTO_MURO) if random.random() > 0.12 else None
# Los dos cubos de la puerta: medias torres redondas, algo más altas que el muro.
def cubo_de_muralla (x, z, r, alto, n_almenas=10, g_alm='EV'):
    torno('P', SILLERIA, en(x, z), [(r * 1.08, -0.1), (r, 1.0), (r, alto - 0.5), (r + 0.22, alto - 0.3), (r + 0.22, alto)], lados=18, u_rep=6, v_m=3.0, tapas=(False, False))
    cara('P', SILLERIA_O, [P(x + (r + 0.22) * math.cos(2 * math.pi * i / 18), z + (r + 0.22) * math.sin(2 * math.pi * i / 18), alto) for i in range(18)], hacia=ARRIBA, baldosa=2.0)
    for i in range(n_almenas):
        a_ = 2 * math.pi * (i + 0.5) / n_almenas
        almena(g_alm, SILLERIA, x + (r + 0.02) * math.cos(a_), z + (r + 0.02) * math.sin(a_), alto, -a_ + math.pi / 2, 0.66, 0.85, 0.36)
for s in (-1, 1):
    cubo_de_muralla(s * 5.4, Z_MURO - 0.9, 2.3, 6.3)
# La bandera, en el cubo de la derecha.
BX, BZ = 5.4, Z_MURO - 0.9
barra('EV', BLANCO, P(BX, BZ, 6.3), P(BX, BZ, 10.6), 0.1)
for dz, d in ((0.0, 1), (0.02, -1)):
    cara('EV', BANDERA, [P(BX + 0.06, BZ + dz, 8.9), P(BX + 2.5, BZ + dz + 0.25, 8.85), P(BX + 2.5, BZ + dz + 0.25, 10.45), P(BX + 0.06, BZ + dz, 10.5)],
         uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=V((0, -d, 0)))

# 14/12: el relieve del muro. Cordón, saeteras con su marco, contrafuertes, la ladronera sobre la puerta y lo que trepa.
for s in (-1, 1):
    viga('P', SILLERIA_O, min(s * 8.0, s * ISLA), max(s * 8.0, s * ISLA), Z_MURO - 0.1, Z_MURO + 0.14, ALTO_MURO - 0.42, ALTO_MURO - 0.16, u_m=3.0, techo=SILLERIA_O)
    for x in np.arange(10.2, ISLA - 3, 4.6):
        bloque('EV', SILLERIA_O, en(s * float(x), Z_MURO + 0.05, 1.7), (0.62, 0.2, 1.5), baldosa=2.0, mella=0.02)
        cara('EP', NEGRO, [P(s * float(x) + a, Z_MURO + 0.17, b) for a, b in ((-0.1, 1.9), (0.1, 1.9), (0.1, 2.95), (0, 3.05), (-0.1, 2.95))], hacia=V((0, -1, 0)))
        if random.random() < 0.6:
            torno('P', SILLERIA, en(s * (float(x) + 2.3), Z_MURO - 0.1), [(1.0, -0.4), (0.8, 2.4), (0.5, 3.6), (0.0, 3.9)], lados=10, u_rep=2, v_m=3.0, tapas=(False, False))
    for _ in range(9):
        x, h = s * random.uniform(9.0, ISLA - 3), random.uniform(1.0, ALTO_MURO - 0.4)
        follaje_suelto('EV', uno('mata', 4), x, Z_MURO + 0.15, h, random.uniform(0.2, 0.5), random.uniform(0.2, 0.5), 1, 5, 0.25)
bloque('P', SILLERIA, en(0.0, Z_MURO + 0.2, ALTO_MURO - 0.7), (2.6, 1.1, 1.5), baldosa=6.0, mella=0.03)
for x in (-1.0, 0.0, 1.0):
    bloque('P', SILLERIA_O, en(x, Z_MURO + 0.25, ALTO_MURO - 1.15), (0.3, 0.8, 0.46), baldosa=1.0, mella=0.04); almena('EV', SILLERIA, x * 0.95, Z_MURO + 0.5, ALTO_MURO + 0.8, 0.0, 0.7, 0.8, 0.35)
for i in range(11):                                                                  # las dovelas de la puerta, en dos tonos
    a_ = math.pi * (i + 0.5) / 11
    bloque('P', SILLERIA_O if i % 2 else GRANITO, en((PUERTA + 0.28) * math.cos(a_), Z_MURO + 0.06, Y_ARR + (PUERTA + 0.28) * math.sin(a_) - 0.36, 0.0, (0.0, math.pi / 2 - a_)), (0.8, 0.3, 0.62), baldosa=1.0, mella=0.03)
# --- la torre del homenaje -------------------------------------------------------------------------
ZT0, ZT1 = Z_TORRE - TORRE_F, Z_TORRE
m_torre = marca()
caras_torre = [((-TORRE_X, ZT1), (TORRE_X, ZT1), V((0, -1, 0))), ((TORRE_X, ZT1), (TORRE_X, ZT0), V((1, 0, 0))),
               ((TORRE_X, ZT0), (-TORRE_X, ZT0), V((0, 1, 0))), ((-TORRE_X, ZT0), (-TORRE_X, ZT1), V((-1, 0, 0)))]
for (ax, az), (bx, bz), n in caras_torre:
    cara('P', HOMENAJE, [P(ax, az, 0.0), P(bx, bz, 0.0), P(bx, bz, TORRE_H), P(ax, az, TORRE_H)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=n)
rect('P', SILLERIA_O, -TORRE_X, TORRE_X, ZT0, ZT1, TORRE_H, 3.0)
for x in np.arange(-TORRE_X + 3.2, TORRE_X - 3.0, 1.5):                               # las almenas de la terraza
    for z in (ZT1 - 0.25, ZT0 + 0.25):
        almena('EV' if z > -95 else 'T', SILLERIA, float(x), z, TORRE_H, 0.0, 0.8, 0.8)
for z in np.arange(ZT0 + 3.2, ZT1 - 3.0, 1.5):
    for x in (-TORRE_X + 0.25, TORRE_X - 0.25):
        almena('T', SILLERIA, x, float(z), TORRE_H, math.pi / 2, 0.8, 0.8)
for sx in (-1, 1):                                                                    # los cuatro torreones de las esquinas
    for z in (ZT1, ZT0):
        cubo_de_muralla(sx * TORRE_X, z, 2.3, TORRE_H + 0.7, 9, 'EV' if z > -95 else 'T')
print('TORRE DEL HOMENAJE', round(TORRE_H + 0.7 + 0.62, 2), 'm')
# Su puerta: el gran arco del cuerpo de la entrada, a oscuras, con lo que alumbra dentro.
MEDIO_T = 2.2
arco_t = [(MEDIO_T * math.cos(math.pi * i / 10), 1.9 + MEDIO_T * math.sin(math.pi * i / 10)) for i in range(11)]
cara('EP', NEGRO, [P(MEDIO_T, ZT1 + 0.04, 0.0)] + [P(x, ZT1 + 0.04, y) for x, y in arco_t] + [P(-MEDIO_T, ZT1 + 0.04, 0.0)], hacia=V((0, -1, 0)))
for x, y, r in ((-1.1, 1.0, 0.3), (0.6, 1.9, 0.36), (1.3, 0.8, 0.22), (-0.3, 2.9, 0.2), (0.1, 0.6, 0.18)):
    cara('EP', BRILLO_HONDO if r > 0.25 else VERDE, [P(x + r * math.cos(a_), ZT1 + 0.07, y + r * 0.85 * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 8, endpoint=False)], hacia=V((0, -1, 0)))

# 14/12: el cuerpo saliente de la entrada, con su arco, las ménsulas del adarve y los cordones.
zc = ZT1 + 1.1
for s in (-1, 1):
    caja('P', SILLERIA, min(s * MEDIO_T, s * 4.1), max(s * MEDIO_T, s * 4.1), ZT1, zc, 0.0, 7.9, techo=SILLERIA_O, baldosa=4.0)
arco_c = arco_de_muro('P', SILLERIA, zc, MEDIO_T, 1.9, 7.9, 1)
for (x0, y0), (x1, y1) in zip(arco_c, arco_c[1:]):
    cara('P', SILLERIA_O, [P(x0, zc, y0), P(x1, zc, y1), P(x1, ZT1, y1), P(x0, ZT1, y0)], hacia=V((-(x0 + x1), 0, -1)), baldosa=2.0)
rect('P', SILLERIA_O, -MEDIO_T, MEDIO_T, ZT1, zc, 7.9, 3.0)
for i in range(11):
    a_ = math.pi * (i + 0.5) / 11
    bloque('P', SILLERIA_O if i % 2 else GRANITO, en((MEDIO_T + 0.24) * math.cos(a_), zc + 0.05, 1.9 + (MEDIO_T + 0.24) * math.sin(a_) - 0.3, 0.0, (0.0, math.pi / 2 - a_)), (0.68, 0.26, 0.52), baldosa=1.0, mella=0.03)
for x in (-1.5, 0.0, 1.5):                                                            # las tres ventanas de encima
    cara('EP', NEGRO, [P(x + a, zc + 0.03, b) for a, b in ((-0.32, 5.2), (0.32, 5.2), (0.32, 6.1), (0.18, 6.36), (-0.18, 6.36), (-0.32, 6.1))], hacia=V((0, -1, 0)))
    for a in (-0.38, 0.38): bloque('EV', SILLERIA_O, en(x + a, zc + 0.04, 5.1), (0.12, 0.16, 1.2), mella=0.01)
viga('P', SILLERIA_O, -4.25, 4.25, ZT1, zc + 0.16, 7.7, 7.95, u_m=3.0, techo=SILLERIA_O); viga('P', SILLERIA_O, -4.2, 4.2, ZT1, zc + 0.1, 4.6, 4.75, u_m=3.0, techo=SILLERIA_O)
for x in np.arange(-TORRE_X + 2.8, TORRE_X - 2.5, 0.82):
    bloque('EV', SILLERIA_O, en(float(x), ZT1 + 0.16, TORRE_H - 0.75), (0.34, 0.4, 0.6), mella=0.05)
viga('P', SILLERIA, -TORRE_X, TORRE_X, ZT1, ZT1 + 0.42, TORRE_H - 0.18, TORRE_H + 0.04, u_m=3.0, techo=SILLERIA_O)
crecer(m_torre, (0.0, ZT1), 1.43)                                                     # a su tamaño: 30 m de lado y 17 de alto

# --- el resto del recinto: los muros de los costados y del fondo, con sus cubos --------------------
for s in (-1, 1):
    caja('E', SILLERIA, min(s * ISLA, s * (ISLA - GROSOR)), max(s * ISLA, s * (ISLA - GROSOR)), Z_FONDO, Z_DENTRO, -0.1, ALTO_MURO, baldosa=6.0)
    for z in np.arange(Z_FONDO + 1.0, Z_DENTRO, 1.5):
        almena('T', SILLERIA, s * (ISLA - 0.3), float(z), ALTO_MURO, math.pi / 2) if random.random() > 0.15 else None
    for z in (Z_MURO - 1.0, Z_FONDO + 1.0, (Z_MURO + Z_FONDO) / 2):
        torno('E', SILLERIA, en(s * ISLA, z), [(3.4, -0.1), (3.1, 1.0), (3.1, 6.0)], lados=16, u_rep=7, v_m=3.0, tapas=(False, True))
caja('E', SILLERIA, -ISLA, ISLA, Z_FONDO, Z_FONDO + GROSOR, -0.1, ALTO_MURO, baldosa=6.0)
comprobar_paso(('E', 'EP', 'P', 'EV'), z_lejos=-61.5)

# ==================================================================================
# 4. LO QUE SOLO SE VE EN EL VUELO: EL PUERTO, LA CORNICHE Y LA CIUDAD
# ==================================================================================
def orilla (a_, r=0.0):
    """Un punto de la orilla de la bahía (o `r` metros tierra adentro), a `a_` grados: 0 = este, 90 = sur."""
    g = math.radians(a_)
    return BAHIA[0] + (RADIO + r) * math.cos(g), BAHIA[1] + (RADIO + r) * math.sin(g)

def caja_girada (grupo, mat, cx, cz, ax, az, giro, y0, y1, techo=None):
    c, s = math.cos(giro), math.sin(giro)
    prisma(grupo, mat, [(cx + dx * c - dz * s, cz + dx * s + dz * c) for dx, dz in ((-ax, az), (ax, az), (ax, -az), (-ax, -az))], y0, y1, techo=techo)

# El espigón, hasta la tierra, y la tierra: el arco de la Corniche y lo de detrás.
ARCO = [float(a_) for a_ in np.arange(-58.0, 171.1, 3.0)]
franja('T', SOLAR, [orilla(a_) for a_ in ARCO], -0.06, [orilla(a_, 1100.0) for a_ in ARCO], -0.06, ARRIBA, u_baldosa=6.0, cerrada=False)
franja('T', CALZADA, [orilla(a_, 3.0) for a_ in ARCO], 0.08, [orilla(a_, 17.0) for a_ in ARCO], 0.08, ARRIBA, u_baldosa=6.0, cerrada=False)
for a0, a1 in zip(ARCO, ARCO[1:]):                                                     # el muro de la Corniche, mirando al agua
    (x0, z0), (x1, z1) = orilla(a0), orilla(a1)
    q = [P(x0, z0, MAR_Y - 1.5), P(x1, z1, MAR_Y - 1.5), P(x1, z1, 0.0), P(x0, z0, 0.0)]
    cara('T', MAMPUESTO, q, hacia=P(BAHIA[0], BAHIA[1]) - (q[0] + q[2]) / 2, baldosa=4.0)
# La pared de casas de la Corniche, mirando al agua.
n_ed = 0
a_ = -56.0
while a_ < 168.0:
    ancho = random.choice([24.0, 27.0, 30.0, 36.0])
    paso_a = math.degrees((ancho + 2.0) / (RADIO + 36.0))
    cx, cz = orilla(a_ + paso_a / 2, 36.0)
    caja_girada('T', random.choice(FACHADAS), cx, cz, ancho / 2, 9.0, math.radians(a_ + paso_a / 2) + math.pi / 2, 0.0, random.choice([19, 22, 25, 28, 31]), techo=AZOTEA)
    n_ed += 1
    a_ += paso_a
# Y la ciudad detrás, en anillos.
for r in np.arange(86.0, 900.0, 46.0):
    a_ = -64.0
    while a_ < 176.0:
        paso_a = math.degrees(46.0 / (RADIO + r))
        cx, cz = orilla(a_ + random.uniform(-0.1, 0.1), r + random.uniform(-4, 4))
        a_ += paso_a
        if (cx < 24.0 and cz < 210.0) or random.random() < 0.07 or math.hypot(cx + 60.0, cz - 280.0) < 78:
            continue
        ax, az = random.choice((12.0, 13.5, 15.0, 16.5, 18.0)), random.choice((12.0, 13.5, 15.0, 16.5, 18.0))
        caja_girada('T', random.choice(FACHADAS), cx, cz, ax, az, math.radians(a_) + math.pi / 2, 0.0, random.choice([13, 16, 16, 19, 22, 28]), techo=AZOTEA)
        n_ed += 1
n_ed += barrio('T', FACHADAS, (-230, 110, 130, 330), AZOTEA, (), 0, 0.15, 7.0, (10, 18), (10, 15), (9, 12, 12, 15, 18), 0.14, 0.3, lambda x, z: x > float(izq(z)) + 8 and abs(x - (float(izq(z)) + float(der(z))) / 2) > 14 and math.hypot(x - BAHIA[0], z - BAHIA[1]) > RADIO + 46 and math.hypot(x + 60, z - 280) > 55)
for k in range(14):
    g_, r_ = random.uniform(40, 168), random.uniform(120, 520); cx, cz = orilla(g_, r_)
    torre('T', random.choice(FACHADAS), cx, cz, random.uniform(18, 26), random.uniform(14, 20), [(0, 1), (random.uniform(40, 78), 1)], math.radians(g_) + math.pi / 2, 0.0, AZOTEA)
print('EDIFICIOS', n_ed)

# La mezquita de Abu al-Abbas al-Mursi: el cuerpo ochavado, sus cúpulas y el alminar.
MX_, MZ_ = -60.0, 280.0
prisma('C', SILLERIA, [(MX_ + 30 * math.cos(2 * math.pi * i / 8 + 0.39), MZ_ + 30 * math.sin(2 * math.pi * i / 8 + 0.39)) for i in range(8)], 0.0, 15.0, techo=SILLERIA_O, baldosa=6.0)
torno('T', SILLERIA, en(MX_, MZ_, 15.0), [(11.0, 0.0), (11.0, 4.0), (10.2, 6.5), (8.0, 9.5), (4.5, 11.8), (0.0, 13.0)], lados=18, u_rep=8, v_m=5.0, tapas=(False, False))
for k in range(4):
    g = math.pi / 4 + k * math.pi / 2
    torno('T', SILLERIA, en(MX_ + 19 * math.cos(g), MZ_ + 19 * math.sin(g), 15.0), [(5.5, 0.0), (5.5, 2.0), (4.0, 5.0), (0.0, 6.6)], lados=14, u_rep=5, v_m=4.0, tapas=(False, False))
torno('T', SILLERIA, en(MX_ + 36.0, MZ_ - 10.0), [(3.2, 0.0), (2.8, 16.0), (3.6, 17.0), (3.6, 18.0), (2.3, 18.2), (2.1, 30.0), (2.9, 31.0), (2.9, 32.0), (1.5, 32.3), (1.4, 39.0), (2.0, 40.0), (0.0, 45.0)], lados=10, u_rep=4, v_m=5.0, tapas=(False, False))

# La Biblioteca, al otro lado de la bahía: el gran disco inclinado hacia el mar.
bx_, bz_ = orilla(-24.0, 70.0)
torno('T', ALUMINIO, en(bx_, bz_, 0.0, math.radians(-24.0) + math.pi / 2, (0.26, 0.0)), [(52.0, -16.0), (52.0, 5.0)], lados=30, tapas=(False, True))
caja_girada('T', BLANCO, bx_ + 60.0, bz_ + 30.0, 22.0, 14.0, 0.3, 0.0, 18.0, techo=AZOTEA)

# Las barcas del puerto, el dique de la bocana y, fondeado fuera, el barco de Creta.
for _ in range(46):
    g, r = random.uniform(95, 250), random.uniform(120, 560)
    x, z = BAHIA[0] + r * math.cos(math.radians(g)), BAHIA[1] + r * math.sin(math.radians(g))
    if x < 26.0:
        continue
    (faluca_viva if random.random() < 0.3 else barca_viva)('T', x, z, random.uniform(0, 6.28), MAR_Y, random.uniform(6, 11))
for a0, a1 in ((218.0, 246.0), (268.0, 296.0)):                                          # los dos brazos del dique
    arco_d = [orilla(a_) for a_ in np.arange(a0, a1 + 0.1, 2.0)]
    franja('T', HORMIGON_T, [(x - 6 * math.cos(math.radians(a0)), z) for x, z in arco_d], 1.4, arco_d, 1.4, ARRIBA, u_baldosa=6.0, cerrada=False)
    franja('T', HORMIGON_T, arco_d, 1.4, arco_d, MAR_Y - 1, V((0, 1, 0)), u_baldosa=6.0, cerrada=False)
    franja('T', HORMIGON_T, [(x - 6 * math.cos(math.radians(a0)), z) for x, z in arco_d], 1.4, [(x - 6 * math.cos(math.radians(a0)), z) for x, z in arco_d], MAR_Y - 1, V((0, -1, 0)), u_baldosa=6.0, cerrada=False)
def mercante (x, z, largo):
    """El barco de Creta, de proa a la fortaleza (a lo largo de x): casco negro,
    contenedores en cubierta y el puente a popa. De costado y cerca, tapaba media
    fortaleza en el plano que la mira desde el puerto."""
    caja('T', CASCO_NEGRO, x - largo / 2, x + largo / 2, z - largo * 0.075, z + largo * 0.075, MAR_Y - 1, 6.0, techo=CASCO_ROJO, baldosa=8)
    caja('T', BLANCO, x - largo * 0.43, x - largo * 0.3, z - largo * 0.06, z + largo * 0.06, 6.0, 20.0, techo=BLANCO, baldosa=8)
    for k in range(6):
        caja('T', random.choice(CONTENEDORES), x - largo * 0.26 + k * largo * 0.12, x - largo * 0.26 + (k + 0.9) * largo * 0.12, z - largo * 0.06, z + largo * 0.06, 6.0, random.choice([9.0, 11.5, 11.5, 14.0]), baldosa=8)
mercante(-420.0, -130.0, 150.0)

for x0, x1, z0, z1 in ((-3200.0, 3200.0, 1500.0, 3200.0), (1500.0, 3200.0, -700.0, 1500.0)):
    rect('CP', LLANO, x0, x1, z0, z1, 0.3, 200.0)
cupula('CP', CIELO, 3300.0, 0.0, -60.0)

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
        'C': ('luzC', 'atlas', 'luzC'),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-alejandria', ['P', 'E', 'GN', 'EV', 'EP']), ('lugar-alejandria-ciudad', ['C', 'G', 'T', 'CP'])],
    # Luz de día con el sol mandando (ver Salónica): el cielo de Blender, a poco que se suba, lo tiñe todo de azul.
    sol_hacia=SOL, sol_color=(1.0, 0.9, 0.72), sol_fuerza=7.5, cielo_fuerza=0.12, cielo_altura=49, cielo_giro=150,
    escala=0.6, satura=0.78, no_alumbran=('CP',), fundir=True)                # la sombra, menos azul: media Corniche da la espalda al sol
