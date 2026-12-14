# Shanghái: el estanque del Jardín Yuyuan y su casa de té, al anochecer (10/10/2026;
# rehecha con vida el 14/12).
#   blender -b -P herramientas/blender/lugar_shanghai.py              (entero)
#   blender -b -P herramientas/blender/lugar_shanghai.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_shanghai.py -- --reusar  (retocar la luz)
#
# Sitio, entrada y hora elegidos por mí (Isidro, 10/10: «elige tú y sigue sin
# parar»). Shanghái es su perfil de rascacielos, pero jugando solo caben trece
# metros de alto al fondo: una torre de 600 no se ve. Lo que sí cabe ENTERO, y es
# igual de Shanghái, es la casa de té del lago (Huxinting) del Yuyuan, con sus
# tejados de puntas levantadas y los farolillos rojos; los rascacielos de Pudong
# quedan detrás, encendidos, para la llegada. Los alienz EN NAVE; al ANOCHECER.
#
# 14/12 (Isidro: «los mapas me gustan más así, detallados»). El suelo de la ciudad
# pasaba por ENCIMA del agua y el estanque no se veía: ahora la orilla es una curva
# (`orilla`) y el suelo se hace alrededor. La terraza también tiene el borde a su
# aire (`borde`). Pudong está a su distancia (kilómetro y medio), con sus cuatro
# torres por su forma, y delante el Bund iluminado.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import *

H.HOJA_POR_CARA = True
SOL = (-0.4, 0.3, 0.86)                  # ya casi puesto: a la espalda y algo a la izquierda
iniciar('shanghai', 3221, eje=(0.0, -80.0), encendidas=0.24, reflejo=(0.2, 0.14, 0.2))

AGUA = -1.1
ZT = -76.0                               # el centro de la casa de té
BASE = (12.6, -44.0)
R_ISLA = 5.9
Z_E0, Z_E1 = -93.0, 27.0                 # el estanque, de fondo a espalda
LADO, Z_C0, Z_C1 = 62.0, -136.0, 62.0    # hasta donde llega el jardín pintado

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -9.2, 9.2, -61.6, 12.4
def _orilla (z, s, n):
    """A cuántos metros del eje está la orilla del estanque, a cada lado."""
    return 23.5 + 7.0 * (n(z / 13.0 + s * 5, 1.7) - 0.4) + 2.4 * (n(z / 4.0, s * 3.0) - 0.5)
def _borde (z, s, n):
    """Hasta dónde llega la terraza: recta nunca; con sus miradores."""
    k = n(z / 8.0 + s * 9, 6.3)
    return 9.5 + 3.2 * (np.clip((k - 0.45) * 3, 0, 1) if n is vn_np else max(0, min(1, (k - 0.45) * 3))) * (np.clip((z + 60) / 6, 0, 1) if n is vn_np else max(0, min(1, (z + 60) / 6)))
orilla = lambda z, s: _orilla(z, s, vn)
def borde (z, s):
    b = _borde(z, s, vn)
    return 9.5 + (b - 9.5) * (sm(5.4, 9.0, abs(z - BASE[1])) if s > 0 else 1)
Z_FAROLES = [float(z) for z in np.arange(7.0, -62.0, -7.6)]
MEDALLAS = (-5.0, -27.0, -49.0)
VERDES = ((-31, 8, 6, 12), (-32, -22, 6, 10), (-31, -58, 6, 13), (-28, -84, 8, 7), (31, 10, 6, 11), (32, -16, 6, 12), (31, -40, 6, 8), (32, -68, 6, 12), (-12, 40, 9, 5), (16, 42, 12, 6), (0, -99, 30, 4), (40, -100, 9, 7), (-42, -102, 9, 7))
verde, verde_np = manchon(VERDES, 0.35)
def jardin (p):
    """El jardín en planta: la terraza de granito con sus medallones de canto rodado, charcos que
    cogen la luz de los faroles, sendas, musgo y césped hasta la orilla."""
    mx, mz = p.mx, p.mz
    lado = np.where(mx > 0, 1.0, -1.0)
    cant = p.foto('cobblestone_floor_04', 0x77747c, 0.6) if 'cobblestone' else None
    p.a = a_manchas(cant, p.foto('pavement_02', 0x7a767e, 0.6), max(3, int(p.Hh / p.kz / 11)), max(3, int(p.W / p.kx / 11))) * (0.74 + 0.4 * p.nb(6))[..., None]
    ori = np.where(mx > 0, _orilla(mz, 1, vn_np), _orilla(mz, -1, vn_np))
    v = verde_np(mx, mz)
    p.pinta((v + 0.05) * 6, p.foto('brown_mud_dry', 0x5c5046, 0.5) * (0.8 + 0.35 * p.nb(3))[..., None]); p.pinta(np.clip((v - 0.04) * 6, 0, 1) * np.clip(p.nb(3) * 4 - 0.8, 0, 1), p.hierba(0x55703c, 0x6a7040))
    losa = p.losas(1.5, 0.9, ((0.5, 0.5, 0.54), (0.43, 0.43, 0.48), (0.57, 0.55, 0.57), (0.47, 0.45, 0.47)), 0.05, 0.3)
    p.senda(np.abs(mx) - ori - 2.6, 1.3, losa, 0.5, (mz < Z_E1) * (mz > Z_E0) * 1.0)                    # el paseo de la orilla
    p.senda(mz - 33 - 2 * np.sin(mx / 9), 1.6, losa, 0.5, (np.abs(mx) > 12) * 1.0); p.senda(mz + 103 - 2 * np.sin(mx / 8), 1.5, losa, 0.5)
    # la terraza
    b = np.where(mx > 0, _borde(mz, 1, vn_np), _borde(mz, -1, vn_np))
    ter = np.clip((b + 0.6 - np.abs(mx)) * 4, 0, 1) * (mz > -70) * (mz < 46)
    piso = p.losas(1.2, 0.8, ((0.62, 0.59, 0.58), (0.54, 0.52, 0.53), (0.7, 0.66, 0.63), (0.58, 0.53, 0.52), (0.5, 0.49, 0.51)), 0.035, 0.34)
    p.pinta(ter, piso * (0.8 + 0.32 * p.nb(5))[..., None])
    p.pinta(np.clip((0.26 - np.abs(np.abs(mx) - b + 1.5)) * 8, 0, 0.6) * ter, (0.24, 0.23, 0.27))
    for zc in MEDALLAS:                                                                                   # los medallones de canto rodado
        r, t = np.hypot(mx, mz - zc) + 0.02 * p.nb(0.5), np.arctan2(mz - zc, mx)
        grano = 0.7 + 0.5 * np.clip(p.nb(0.14) * 1.6 - 0.3, 0, 1)
        petalo = 1.15 + 0.5 * np.cos(8 * t)
        p.pinta(np.clip((3.0 - r) * 8, 0, 1), np.array((0.36, 0.35, 0.4), np.float32) * grano[..., None])
        p.pinta(np.clip((petalo + 0.75 - r) * 8, 0, 1) * 0.9, np.array((0.62, 0.58, 0.56), np.float32) * grano[..., None])
        p.pinta(np.clip((petalo - 0.05 - r) * 8, 0, 1) * 0.9, np.array((0.46, 0.25, 0.2), np.float32) * grano[..., None])
        for ra in (2.95, 2.45, 0.42):
            p.pinta(np.clip((0.07 - np.abs(r - ra)) * 22, 0, 0.9), (0.74, 0.7, 0.66))
    musgo = np.clip((p.nb(3.2) - 0.58) * 5, 0, 0.7) * np.clip((np.abs(mx) - 5.5) / 3, 0, 1) * ter
    p.pinta(musgo, (0.3, 0.36, 0.22))
    charco = np.clip((p.nb(4.0, 2.2) - 0.68) * 9, 0, 1) * ter                                             # los charcos, con el cielo dentro
    p.a *= (1 - 0.22 * np.clip((p.nb(6, 4) - 0.45) * 4, 0, 1) * ter)[..., None]
    p.pinta(charco * 0.5, np.stack([0.58 + 0.12 * p.nb(8), 0.49 + 0.1 * p.nb(8), 0.58 + 0.1 * p.nb(8)], -1))
    luz = np.zeros_like(p.a[..., 0])
    for z in Z_FAROLES:
        for s in (-1, 1):
            x = s * (borde(z, s) - 1.0)
            if s > 0 and abs(z - BASE[1]) < 5.5: continue
            luz += np.exp(-(((mx - x) / 2.3) ** 2 + ((mz - z) / 2.3) ** 2)) + 0.7 * charco * np.exp(-(((mx - x * 0.86) / 0.7) ** 2 + ((mz - z - 1.5) / 3.2) ** 2))
    luz += 0.9 * np.exp(-(((mz + 66) / 5.0) ** 2)) * np.exp(-((mx / 9.0) ** 4))                            # y la de la casa de té
    p.a += np.clip(luz, 0, 1.2)[..., None] * np.array((0.44, 0.2, 0.07), np.float32)
def tex_pista ():
    p = Plano(1024, 3072, PX0, PX1, PZ0, PZ1, 256)
    jardin(p)
    q = Huellas(p.a, PX0, PX1, PZ0, PZ1)
    gastar(q, ((4.0, -15.0, 1.4), (-4.6, -36.0, 1.5), (1.6, -55.0, 1.2)), hojas=((0.75, 0.2, 0.1), (0.8, 0.45, 0.15), (0.72, 0.5, 0.5)), hierba=False)
    q.pisadas(22, -7.5, 7.5)
    return guardar('pista', np.clip(q.a, 0, 1), 88)
def tex_estanque ():
    """El agua al anochecer: verde casi negro, el malva del cielo, lo que se refleja (farolillos, la casa
    de té, los pabellones), el fondo claro junto a la orilla y las carpas."""
    p = Plano(1024, 1536, -36.0, 36.0, Z_E0 - 8.0, Z_E1 + 5.0)
    mx, mz = p.mx, p.mz
    ori = np.where(mx > 0, _orilla(mz, 1, vn_np), _orilla(mz, -1, vn_np))
    hondo = np.clip(np.minimum((ori - np.abs(mx)) / 5.0, (np.abs(mx) - 9.0) / 3.0), 0, 1)[..., None]
    p.a = np.array((0.16, 0.21, 0.17), np.float32) * (1 - hondo) + np.array((0.075, 0.11, 0.14), np.float32) * hondo
    cielo = np.clip(p.nb(26, 12) * 1.3 - 0.25, 0, 1) * (0.75 + 0.25 * np.sin(mz * 4.2 + 3 * p.nb(5)))
    p.a += cielo[..., None] * np.array((0.24, 0.16, 0.25), np.float32)
    rompe = 0.45 + 0.55 * (np.sin(mz * 7.0 + 5.0 * p.nb(2.5)) > -0.2)
    def brillo (x, z, w, l, c, k):
        p.a += (np.exp(-((mx - x) / w) ** 2) * np.clip((mz - z) / 0.6, 0, 1) * np.exp(-np.clip(mz - z, 0, 99) / l) * k * rompe)[..., None] * np.array(c, np.float32)
    for z in Z_FAROLES:
        for s in (-1, 1): brillo(s * (borde(z, s) + 0.9), z - 1.5, 0.34, 3.4, (0.9, 0.3, 0.08), 0.8)
    for _ in range(44):
        s, z = random.choice((-1, 1)), random.uniform(Z_E0, Z_E1)
        brillo(s * (orilla(z, s) - random.uniform(0.8, 5)), z, random.uniform(0.2, 0.7), random.uniform(2, 5), random.choice(((0.85, 0.5, 0.16), (0.8, 0.22, 0.08), (0.5, 0.3, 0.14))), random.uniform(0.3, 0.7))
    for x in np.arange(-8.0, 8.1, 1.6): brillo(float(x) * 1.25, -69.0, 0.6, 5.0, (0.95, 0.6, 0.2), 0.5)
    for _ in range(70):                                                                                    # las carpas
        s, z, g = random.choice((-1, 1)), random.uniform(-88, 24), random.random() * 3.14
        x = s * random.uniform(11.5, 20)
        u, w = (mx - x) * math.cos(g) + (mz - z) * math.sin(g), -(mx - x) * math.sin(g) + (mz - z) * math.cos(g)
        p.pinta(np.clip((1 - (u / 0.5) ** 2 - (w / 0.15) ** 2) * 3, 0, 0.8), random.choice(((0.85, 0.3, 0.08), (0.8, 0.72, 0.62), (0.8, 0.42, 0.1))))
    return p, p.guardar('estanque-yuyuan', 88)
def tex_madera_te (nombre, oscura=1.0):
    """Un vano de la casa de té (4 × 3,6 m): postes de madera roja, la celosía con la luz de dentro,
    el dintel pintado y el peto de abajo."""
    n = 256
    a = lienzo(n, n, (0.2, 0.055, 0.04)) * (0.8 + 0.4 * nube(n, n, 24, 5))[..., None]
    yy, xx = np.mgrid[0:n, 0:n]
    for k in range(3):                                                               # tres hojas de celosía
        x0, x1 = 26 + k * 70, 26 + k * 70 + 62
        d = (xx >= x0) & (xx < x1) & (yy > 66) & (yy < 190)
        u, v = (xx - (x0 + x1) / 2), (yy - 128)
        luz = np.array((1.0, 0.7, 0.32), np.float32) * (0.62 + 0.5 * np.exp(-((u / 40) ** 2 + (v / 60) ** 2)) + 0.16 * (nube(n, n, 5, 5) - 0.5))[..., None]
        a[d] = luz[d]
        reja = d & ((((xx - x0) % 15) < 3) | ((yy % 15) < 3) | (np.abs(np.hypot(u, v) - 22) < 2) | (np.abs(np.abs(u) + np.abs(v) - 30) < 2))
        a[reja] = (0.16, 0.045, 0.03)
        d2 = (xx >= x0 + 4) & (xx < x1 - 4) & (yy > 202) & (yy < 240); a[d2] *= 1.7
    a[:26] = (0.09, 0.2, 0.2); a[26:32] = (0.7, 0.5, 0.16); a[0:3] = (0.7, 0.5, 0.16)
    for k in range(8):
        c = 16 + k * 32; a[7:21, c - 9:c + 9] = random.choice(((0.1, 0.26, 0.5), (0.6, 0.14, 0.08), (0.12, 0.4, 0.26))); a[11:17, c - 4:c + 4] = (0.85, 0.65, 0.25)
    for c in (0, n - 20):
        a[26:, c:c + 20] = np.array((0.46, 0.08, 0.05)) * np.clip(1.25 - np.abs(np.arange(20) - 8) / 14, 0.4, 1.2)[None, :, None]
    return guardar(nombre, np.clip(a * oscura, 0, 1), 90)
def tex_bazar (nombre, muro, oscura=1.0, enc=0.8):
    """Dos vanos (8 m) de un pabellón del bazar: tapia encalada o madera, ventanas con celosía, unas
    encendidas y otras no, el rótulo dorado y los postes."""
    n, W = 224, 512
    a = lienzo(n, W, muro) * (0.78 + 0.34 * nube(n, W, 6, 12))[..., None]
    for k in range(2):
        x0 = k * 256
        for j in range(3):
            c0 = x0 + 32 + j * 68
            on = random.random() < enc
            luz = np.array((1.0, 0.68, 0.3)) * random.uniform(0.6, 1.05) if on else np.array((0.12, 0.12, 0.2))
            a[70:176, c0:c0 + 56] = luz
            for t in range(0, 56, 14): a[70:176, c0 + t:c0 + t + 3] = (0.15, 0.045, 0.03)
            for t in range(70, 176, 17): a[t:t + 3, c0:c0 + 56] = (0.15, 0.045, 0.03)
            a[66:70, c0 - 3:c0 + 59] = (0.2, 0.06, 0.04); a[176:181, c0 - 3:c0 + 59] = (0.3, 0.1, 0.06)
        a[:, x0:x0 + 20] = np.array((0.44, 0.07, 0.05)) * np.clip(1.25 - np.abs(np.arange(20) - 8) / 14, 0.4, 1.2)[None, :, None]
        if random.random() < 0.7:                                                    # el rótulo: trazos dorados sobre negro
            a[28:58, x0 + 78:x0 + 190] = (0.06, 0.03, 0.03)
            for t in range(4):
                for _ in range(5):
                    u, v = x0 + 86 + t * 26 + random.randint(0, 12), 32 + random.randint(0, 16)
                    if random.random() < 0.5: a[v:v + 3, u:u + 9] = (0.95, 0.72, 0.25)
                    else: a[v:v + 9, u:u + 3] = (0.95, 0.72, 0.25)
    a[:22] = (0.1, 0.2, 0.2); a[22:27] = (0.66, 0.46, 0.15)
    for k in range(16): a[6:17, k * 32 + 6:k * 32 + 26] = random.choice(((0.1, 0.24, 0.46), (0.55, 0.13, 0.08), (0.12, 0.36, 0.24)))
    a[n - 30:] *= 0.55
    return guardar(nombre, np.clip(a * oscura, 0, 1), 88)
def tex_noche (nombre, base, luz, p_luz=0.2, vertical=0.0):
    """La fachada de un rascacielos de noche, vista de lejos: plantas, ventanas sueltas y franjas de luz."""
    n = 256
    a = lienzo(n, n, base) * (0.7 + 0.6 * nube(n, n, 5, 4))[..., None]
    for f in range(32):
        enc = p_luz * random.uniform(0.2, 2.0)
        for c in range(32):
            if random.random() < enc: a[f * 8 + 2:f * 8 + 6, c * 8 + 1:c * 8 + 7] = np.array(luz) * random.uniform(0.45, 1.0)
    if vertical:
        for c in range(0, n, 64): a[:, c:c + 3] = np.array(luz) * vertical + a[:, c:c + 3] * 0.4
    return guardar(nombre, np.clip(a, 0, 1), 86)
def tex_perla ():
    """La piel de las bolas de la Perla de Oriente: rombos de acero y miles de luces magenta."""
    n = 256
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    a = lienzo(n, n, (0.34, 0.1, 0.36)) * (0.7 + 0.5 * (1 - yy / n))[..., None]
    red = np.minimum(np.abs(((xx + yy) % 32) - 16), np.abs(((xx - yy) % 32) - 16))
    a += np.clip(1 - red / 3.0, 0, 1)[..., None] * np.array((0.6, 0.22, 0.5), np.float32) * 0.6
    pto = np.exp(-((((xx % 32) - 16) / 4.5) ** 2 + (((yy % 32) - 16) / 4.5) ** 2))
    a += pto[..., None] * np.array((1.0, 0.5, 0.85), np.float32)
    return guardar('perla', np.clip(a, 0, 1), 88)

PISTA = material('pista', tex_pista(), rug=0.7)
cerca_p = Plano(1280, 2048, -LADO, LADO, Z_C0, Z_C1, 128); jardin(cerca_p)
JARDIN = material('jardin', cerca_p.guardar('jardin-yuyuan'), rug=0.9)
agua_p, _t = tex_estanque()
ESTANQUE = material('estanque', _t, rug=0.1)
GRANITO = material('granito', de_polyhaven('stone_pavers', 512, 0x8e8c90, 0.5), rug=0.8)
PIEDRA_T = material('piedra-clara', de_polyhaven('rock_tile_floor', 512, 0xa6a2a4, 0.5), rug=0.85)
TEJA = material('teja-china', tex_teja_china('teja-china', (0.36, 0.35, 0.42)), rug=0.8)
CELOSIA = [material('madera-te', tex_madera_te('madera-te'), rug=0.8), material('madera-te-lado', tex_madera_te('madera-te-lado', 0.72), rug=0.8)]
BAZAR = [[material(f'bazar-{i}', tex_bazar(f'bazar-{i}', m, 1.0, e), rug=0.9), material(f'bazar-{i}-lado', tex_bazar(f'bazar-{i}-lado', m, 0.62, e * 0.7), rug=0.9)]
         for i, (m, e) in enumerate((((0.5, 0.45, 0.5), 0.8), ((0.26, 0.09, 0.07), 0.9), ((0.42, 0.36, 0.4), 0.6)))]
ROCA = material('roca-taihu', de_polyhaven('rock_face_03', 256, 0x9a96a0, 0.6), rug=1.0)
SOLAR = material('solar', de_polyhaven('pavement_02', 512, 0x6e6a72, 0.6), rug=0.9)
AZOTEA = material('azotea', tex_azotea((0.3, 0.3, 0.34)))
# OJO: los colores lisos van en LINEAL.
ROJO = material('bermellon', color=(0.36, 0.04, 0.03), rug=0.7)
CAB = material('caballete', color=(0.07, 0.065, 0.085), rug=0.8)
MADERA = material('madera-oscura', color=(0.06, 0.03, 0.025), rug=0.9)
ORO = material('oro', color=(0.7, 0.45, 0.1), rug=0.3)
PIEDRA = material('piedra-gris', color=(0.36, 0.35, 0.38), rug=0.9)
CAL = material('cal', color=(0.5, 0.47, 0.5), rug=0.95)
FAROL = material('brillo-farol', color=(1.0, 0.2, 0.06), emite=2.6)
FILO = material('brillo-filo', color=(1.0, 0.66, 0.2), emite=1.8)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
SAUCE = [material(f'sauce-{i}', color=c, rug=1.0) for i, c in enumerate([(0.07, 0.15, 0.06), (0.1, 0.19, 0.07), (0.13, 0.2, 0.09)])]
ARCE = [material(f'hoja-arce-{i}', color=c, rug=1.0) for i, c in enumerate([(0.34, 0.05, 0.03), (0.42, 0.1, 0.03), (0.28, 0.04, 0.05)])]
PINO = [material(f'hoja-pino-{i}', color=c, rug=1.0) for i, c in enumerate([(0.05, 0.12, 0.06), (0.07, 0.15, 0.07)])]
LOTO = material('loto', color=(0.75, 0.3, 0.42), rug=0.8)
NEON = [material(f'brillo-neon-{i}', color=c, emite=1.3) for i, c in enumerate([(0.75, 0.2, 0.6), (0.2, 0.5, 0.95), (0.95, 0.7, 0.3), (0.5, 0.3, 0.95)])]
PERLA = material('perla', tex_perla(), emite=1.0)
NOCHE = [material(f'torre-noche-{i}', tex_noche(f'torre-noche-{i}', b, l, p_, v_), emite=1.0) for i, (b, l, p_, v_) in enumerate([
    ((0.2, 0.17, 0.33), (1.0, 0.78, 0.5), 0.16, 0.0), ((0.16, 0.18, 0.36), (0.7, 0.85, 1.0), 0.14, 0.5), ((0.26, 0.2, 0.34), (1.0, 0.72, 0.42), 0.26, 0.0), ((0.17, 0.15, 0.3), (0.9, 0.6, 0.85), 0.12, 0.4), ((0.24, 0.2, 0.36), (0.75, 0.82, 1.0), 0.3, 0.0)])]
BUND = material('bund', tex_noche('bund', (0.62, 0.42, 0.24), (1.0, 0.84, 0.5), 0.35, 0.9), emite=1.0)
RIO = material('rio', color=(0.2, 0.13, 0.28), rug=0.1)
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.98, 0.6, 0.46)), (0.05, (0.92, 0.54, 0.52)), (0.14, (0.68, 0.44, 0.62)), (0.36, (0.32, 0.29, 0.56)), (1.0, (0.07, 0.09, 0.26))],
    (SOL[0], SOL[2]), 0.04, (0.8, 0.3, 0.1), ((0.95, 0.52, 0.46), (0.5, 0.36, 0.54)), cuanta_nube=0.16), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. LA TERRAZA, EL ESTANQUE Y SUS ORILLAS
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-90, 90), (-200, 96))
Z_CASA = -67.0                                                                      # donde acaba la terraza
z0_, z1_ = agua_p.zona[2], agua_p.zona[3]
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
cara('EP', ESTANQUE, [P(-36, z1_, AGUA), P(36, z1_, AGUA), P(36, z0_, AGUA), P(-36, z0_, AGUA)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=ARRIBA)
za = cerca_p.zona
uv_j = lambda x, z: (min(0.9995, max(0.0005, (x - za[0]) / (za[1] - za[0]))), min(0.9995, max(0.0005, 1 - (z - za[2]) / (za[3] - za[2]))))
def tira (zs, xa, xb, n, alto=lambda x, z: 0.0):
    """Suelo del jardín entre dos líneas `xa(z)` y `xb(z)`, en n columnas."""
    for a, b in zip(zs, zs[1:]):
        for i in range(n):
            e = [(xa(z) + (xb(z) - xa(z)) * k / n, z) for k, z in ((i, b), (i + 1, b), (i + 1, a), (i, a))]
            cara('GN', JARDIN, [P(x, z, alto(x, z)) for x, z in e], uvs=[uv_j(x, z) for x, z in e], hacia=ARRIBA)
def muro_orilla (ps, fuera, mat=PIEDRA_T):
    """El canto de la orilla, hasta debajo del agua, por una línea de puntos (x, z)."""
    for (ax, az), (bx, bz) in zip(ps, ps[1:]):
        cara('EV', mat, [P(ax, az, AGUA - 0.5), P(bx, bz, AGUA - 0.5), P(bx, bz, 0.02), P(ax, az, 0.02)], hacia=V((fuera[0], -fuera[1], 0)), baldosa=2.0)
def monticulo (x, z):
    """Los bancales del jardín, suaves; a ras en el paseo y en las costuras."""
    s = 1 if x > 0 else -1
    k = sm(3.6, 8.0, abs(x) - orilla(z, s)) if Z_E0 < z < Z_E1 else sm(3, 8, min(abs(z - 33), abs(z + 103)))
    return 0.9 * k * max(0.0, fbm(x / 9.0, z / 9.0) - 0.25) * sm(LADO, LADO - 8, abs(x)) * sm(Z_C1, Z_C1 - 8, z) * sm(Z_C0, Z_C0 + 8, z) * sm(8, 14, abs(x))
zt = pasos((Z_CASA, PZ0, 1.8), (PZ0, PZ1, 1.8), (PZ1, Z_E1, 1.8))
for s in (-1, 1):
    tira(zt, lambda z: s * 9.2, lambda z: s * borde(z, s), 2)                        # la terraza, de borde desigual
    muro_orilla([(s * borde(z, s), z) for z in zt], (s, 0))
tira(pasos((Z_CASA, PZ0, 2.7)), lambda z: -9.2, lambda z: 9.2, 4); tira(pasos((PZ1, Z_E1, 2.4)), lambda z: -9.2, lambda z: 9.2, 4)
zo = pasos((Z_E0, Z_E1, 2.0))
for s in (-1, 1):                                                                   # las dos riberas
    tira(zo, lambda z: s * orilla(z, s), lambda z: s * (orilla(z, s) + 4.5), 2, monticulo)
    tira(zo, lambda z: s * (orilla(z, s) + 4.5), lambda z: s * LADO, 9, monticulo)
    muro_orilla([(s * orilla(z, s), z) for z in zo], (-s, 0))
for zf, zl in ((Z_E1, Z_C1), (Z_E0, Z_C0)):                                          # y las dos cabeceras
    tira(pasos((min(zf, zl), max(zf, zl), 3.5)), lambda z: -LADO, lambda z: LADO, 30, monticulo)
    muro_orilla([(x, zf) for x in np.arange(-33.0, 34.0, 3.0)], (0, 1 if zf < 0 else -1))
suave('GN', JARDIN)
for x0, x1, z0, z1 in ((-700, -LADO, -900, 500), (LADO, 700, -900, 500), (-LADO, LADO, -900, Z_C0), (-LADO, LADO, Z_C1, 500)):
    suelo('G', SOLAR, x0, x1, z0, z1, -0.02, 8.0)

en_isla = lambda z: abs(z - BASE[1]) < R_ISLA - 0.4
for s in (-1, 1):                                                                   # la barandilla, que sigue el borde
    zs = [z for z in np.arange(Z_E1, Z_CASA - 0.1, -2.35)]
    for a, b in zip(zs, zs[1:]):
        if s > 0 and (en_isla(a) or en_isla(b)): continue
        A, B = P(s * (borde(a, s) - 0.2), a, 0), P(s * (borde(b, s) - 0.2), b, 0)
        roto = random.random() < 0.07                                               # alguna, reventada
        bloque('EV', PIEDRA, M.Translation(A), (0.26, 0.26, 1.05), mella=0.01); cubo('EV', PIEDRA, A + V((0, 0, 1.14)), (0.2, 0.2, 0.22))
        if roto:
            escombro('EV', [PIEDRA_T], s * (borde(a, s) - 0.6), (a + b) / 2, 0.7, 5); continue
        barra('EV', PIEDRA, A + V((0, 0, 0.86)), B + V((0, 0, 0.86)), 0.16)
        n_ = V((-(B - A).y, (B - A).x, 0)).normalized() * 0.06
        for k in (-1, 1):
            cara('EV', PIEDRA, [A + n_ * k + V((0, 0, 0.14)), B + n_ * k + V((0, 0, 0.14)), B + n_ * k + V((0, 0, 0.66)), A + n_ * k + V((0, 0, 0.66))], hacia=n_ * k)
    for i, z in enumerate(Z_FAROLES):
        if s > 0 and en_isla(z): continue
        x = s * (borde(z, s) - 0.15)
        barra('EV', ROJO, P(x, z, 0.0), P(x, z, 4.3), 0.16); barra('EV', ROJO, P(x + s * 0.5, z, 4.1), P(x - s * 1.1, z, 4.28), 0.1); barra('EV', ROJO, P(x, z, 3.4), P(x - s * 0.7, z, 4.2), 0.07)
        farolillo('EV', 'EP', x - s * 0.95, z, 3.3, 0.36, FAROL)
        if i % 2 == 0: farolillo('EV', 'EP', x - s * 0.95, z, 2.4, 0.26, FAROL)
        if i % 2 == 1 and -60 < z:                                                   # las ristras, por encima del agua
            xo = s * (orilla(z - 2, s) + 0.8)
            barra('EV', ROJO, P(xo, z - 2, 0), P(xo, z - 2, 4.6), 0.14)
            ristra('EV', 'EP', P(x, z, 4.2), P(xo, z - 2, 4.5), 8, FAROL, 0.9)

# La isleta de la base alien, a la derecha, con sus pasaderas.
N_I = 28
circ = [(BASE[0] + (R_ISLA + 0.25 * math.sin(i * 1.7)) * math.cos(2 * math.pi * i / N_I), BASE[1] + (R_ISLA + 0.25 * math.sin(i * 1.7)) * math.sin(2 * math.pi * i / N_I)) for i in range(N_I)]
ISLA = material('isla', imagen_de(GRANITO), rug=0.8)
prisma('P', PIEDRA_T, circ, AGUA - 0.6, 0.05, techo=ISLA, baldosa=3.0)
for i in range(N_I):
    (ax, az), (bx, bz) = circ[i], circ[(i + 1) % N_I]
    if (ax + bx) / 2 > 10.0:
        if i % 3 < 2: roca('EV', ROCA, (ax + bx) / 2, (az + bz) / 2, -0.35, random.uniform(0.5, 0.9), 0.8)
    f = lambda x, z, k: P(BASE[0] + (x - BASE[0]) * k, BASE[1] + (z - BASE[1]) * k, 0.08)
    cara('EP', VERDE, [f(ax, az, 0.86), f(bx, bz, 0.86), f(bx, bz, 0.82), f(ax, az, 0.82)], hacia=ARRIBA)
for k in range(4):
    roca('EV', PIEDRA_T, 19.4 + k * 1.5, -45 + random.uniform(-0.6, 0.6), AGUA + 0.1, 0.62, 0.5)

# El puente de las nueve vueltas, a la izquierda: en zigzag de la orilla a la casa de té.
PUENTE = [(-orilla(-28.0, -1) - 1.0, -28.0), (-20.0, -29.0), (-21.4, -38.0), (-15.4, -39.6), (-14.4, -49.0), (-20.4, -50.6), (-21.2, -59.0), (-15.0, -61.0), (-14.2, -69.0), (-8.6, -71.0)]
for (ax, az), (bx, bz) in zip(PUENTE, PUENTE[1:]):
    A, B = P(ax, az, -0.04), P(bx, bz, -0.04); d = (B - A).normalized(); n_ = V((-d.y, d.x, 0)) * 1.15
    A2, B2 = A - d * 0.9, B + d * 0.9
    cara('EV', PIEDRA_T, [A2 - n_, B2 - n_, B2 + n_, A2 + n_], hacia=ARRIBA, baldosa=2.0)
    for k in (-1, 1):
        cara('EV', PIEDRA, [A2 + n_ * k, B2 + n_ * k, B2 + n_ * k - V((0, 0, 0.3)), A2 + n_ * k - V((0, 0, 0.3))], hacia=n_ * k)
        L = (B - A).length; m = max(2, round(L / 1.9)); p_ = None
        for i in range(m + 1):
            q = A + (B - A) * i / m + n_ * 0.92 * k
            barra('EV', PIEDRA, q - V((0, 0, 1.6 if i % 2 == 0 else 0)), q + V((0, 0, 0.85)), 0.17)
            if p_ is not None:
                for h in (0.36, 0.72): barra('EV', PIEDRA, p_ + V((0, 0, h)), q + V((0, 0, h)), 0.1)
            p_ = q

# Nenúfares, lotos y rocas en el agua; las orillas, con sus sauces, sus arces y su bambú.
en_agua = lambda x, z: borde(z, 1 if x > 0 else -1) + 1.2 < abs(x) < orilla(z, 1 if x > 0 else -1) - 0.8 and math.hypot(x - BASE[0], z - BASE[1]) > R_ISLA + 1.4
for _ in range(150):
    x, z = random.uniform(-28, 28), random.uniform(Z_E0 + 2, Z_E1 - 2)
    if en_agua(x, z) and vn(x / 6.0, z / 6.0) > 0.52: hojas_agua('EV', x, z, AGUA + 0.05, random.uniform(0.8, 1.6), LOTO, 5)
for x, z, t in ((17.0, -17.0, 1.9), (18.6, -18.6, 1.2), (-16.0, -7.0, 1.7), (-17.6, -8.4, 1.0), (19.0, -64.0, 2.2), (17.4, -66.0, 1.4), (14.5, 9.0, 1.2), (-15.4, 16.0, 1.5)):
    roca_taihu('EV', ROCA, x, z, AGUA - 0.4, t * 1.6); roca('EV', ROCA, x + 1.0, z + 0.5, AGUA - 0.1, t * 0.5, 0.7)
for s in (-1, 1):
    z = Z_E1 - 3.0
    while z > Z_E0 + 2:
        o = orilla(z, s); x = s * (o + random.uniform(0.7, 1.4)); t = random.random()
        g = 'EV' if z > -80 else 'T'
        if t < 0.34: sauce(g, x, z, 0.0, random.uniform(0.85, 1.15), SAUCE, 46)
        elif t < 0.5: copudo(g, x, z, 0.0, random.uniform(0.55, 0.75), 2, ARCE)
        elif t < 0.64: roca_taihu(g, ROCA, x, z, 0.0, random.uniform(1.6, 3.0))
        elif t < 0.8: bambu(g, x + s * 4, z, 0.0, 12, 1.2, 5.5)
        else: mata(g, x, z, 0.0, random.uniform(0.6, 1.0), PINO)
        for _ in range(3): barron(g, s * (o + random.uniform(0.2, 0.9)), z + random.uniform(-2, 2), 0.0, random.uniform(0.5, 0.9), 8)
        if random.random() < 0.6: roca(g, ROCA, s * (o + 0.1), z - 2.0, -0.2, random.uniform(0.4, 0.9), 0.7)
        z -= random.uniform(4.2, 7.5)
bosquete(40, (-58, 58, -130, 58), lambda x, z: verde(x, z) > 0.1 and abs(x) > 13, lambda x, z, c: pino_rico('EV' if c and abs(x) < 33 else 'T', x, z, monticulo(x, z), random.uniform(0.45, 0.7), 2, PINO) if random.random() < 0.5 else copudo('EV' if c and abs(x) < 33 else 'T', x, z, monticulo(x, z), random.uniform(0.5, 0.8), 2, random.choice((ARCE, None))), 0.3, 8.0)

# El muro del dragón: la tapia blanca que ondula, con su puerta de la luna.
def muro_dragon (p0, p1, n=14, puerta=None):
    (ax, az), (bx, bz) = p0, p1
    h = lambda t: 2.7 + 0.55 * math.sin(t * 15.0)
    d = V((bx - ax, -(bz - az), 0)).normalized(); n_ = V((-d.y, d.x, 0))
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        A, B = P(ax + (bx - ax) * t0, az + (bz - az) * t0), P(ax + (bx - ax) * t1, az + (bz - az) * t1)
        for k in (-1, 1):
            cara('EV', CAL, [A + n_ * 0.16 * k, B + n_ * 0.16 * k, B + n_ * 0.16 * k + V((0, 0, h(t1))), A + n_ * 0.16 * k + V((0, 0, h(t0)))], hacia=n_ * k)
            cara('EV', TEJA, [A + n_ * 0.5 * k + V((0, 0, h(t0) - 0.1)), B + n_ * 0.5 * k + V((0, 0, h(t1) - 0.1)), B + V((0, 0, h(t1) + 0.3)), A + V((0, 0, h(t0) + 0.3))], hacia=n_ * k + V((0, 0, 1)), baldosa=1.6)
        barra('EV', CAB, A + V((0, 0, h(t0) + 0.32)), B + V((0, 0, h(t1) + 0.32)), 0.18)
    if puerta:
        c = P(ax + (bx - ax) * puerta, az + (bz - az) * puerta, 1.15)
        for k in (-1, 1):
            cara('EV', mt('v-hueco'), [c + n_ * 0.18 * k + d * (1.05 * math.cos(a)) + V((0, 0, 1.05 * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)], hacia=n_ * k)
            for a in np.linspace(0, 2 * math.pi, 20, endpoint=False):
                f = lambda a, r: c + n_ * 0.2 * k + d * (r * math.cos(a)) + V((0, 0, r * math.sin(a)))
                cara('EV', PIEDRA, [f(a, 1.05), f(a + 0.315, 1.05), f(a + 0.315, 1.28), f(a, 1.28)], hacia=n_ * k)
muro_dragon((-31.0, 25.0), (-29.0, -2.0), 16, 0.5); muro_dragon((-27.0, -90.0), (-13.0, -96.5), 10, 0.5); muro_dragon((30.0, -72.0), (12.0, -96.5), 14, 0.4)

# Los puestos del mercado, lo que dejó la gente y la defensa.
for x, z, s in ((-27.0, -12.0, -1), (28.0, 4.0, 1), (29.0, -24.0, 1), (-28.5, -44.0, -1)):
    puesto('EV', s * (orilla(z, s) + 4.6), z, 0.0 if s < 0 else math.pi, monticulo(x, z))
for x, z in ((10.6, -9.5), (-10.4, -22.0), (10.2, 4.0)):
    if abs(x) < borde(z, 1 if x > 0 else -1) - 0.6: maceta('EV', x, z, 0.0, 0.5, 'mata')
sacos('EV', -8.5, 2.0, 1.5); sacos('EV', 8.5, 1.4, 1.6); bidon('EV', -8.7, -29.0); bidon('EV', 8.8, -56.0, 0.0, None, True); sacos('EV', -8.7, -44.0, 1.5)

miradores = [(s, float(z)) for s in (-1, 1) for z in np.arange(8.0, -56.0, -6.0) if borde(z, s) > 11.2 and not (s > 0 and abs(z - BASE[1]) < 10)]
print('MIRADORES', len(miradores))
for i, (s, z) in enumerate(miradores):                                              # en los miradores: té, cajas, macetas, sombrillas de papel
    x = s * (borde(z, s) - 1.5)
    if i % 3 == 0: mesa('EV', x, z, 0.0, 2); sombrilla('EV', x + s * 0.2, z, 0.0, mt('v-tela-5'), (0.06, 0.1), mt('v-tela-3'))
    elif i % 3 == 1: cajas('EV', x + s * 0.2, z, 0.0, 4); farolillo('EV', 'EP', x, z + 1.5, 0.1, 0.3, FAROL)
    else: banco('EV', x, z, math.pi / 2); maceta('EV', x, z + 1.7, 0.0, 0.55, 'flor')
farolillo('EV', 'EP', -8.2, -33.4, 0.1, 0.3, FAROL); farolillo('EV', 'EP', 8.1, -20.4, 0.1, 0.3, FAROL)
escombro('EV', [PIEDRA_T, PIEDRA], 8.8, -60.0, 1.2, 9); escombro('EV', [PIEDRA_T, PIEDRA], -8.8, -59.0, 1.2, 9)

# ==================================================================================
# 3. LA CASA DE TÉ Y EL BAZAR
# ==================================================================================
Y_T = 0.5
caja('P', PIEDRA_T, -8.9, 8.9, ZT - 6.6, ZT + 6.8, -0.15, Y_T, techo=PIEDRA_T, baldosa=3.0)
for x in np.arange(-8.0, 8.1, 3.2):
    for z in (ZT - 5.8, ZT, ZT + 6.2):
        barra('EV', PIEDRA, P(float(x), z, AGUA - 0.5), P(float(x), z, -0.1), 0.42)
for k in range(3):
    viga('P', PIEDRA_T, -2.6 - 0.35 * k, 2.6 + 0.35 * k, ZT + 6.8 + 0.5 * k, ZT + 7.3 + 0.5 * k, -0.1, 0.42 - 0.14 * k, u_m=2.0, techo=PIEDRA_T)
def cuerpo_te (x, z, mx, mz, y0, h, alto, vuelo, sube, cima, u_m=3.2, nu=10, nv=5):
    m = en(x, z, 0)
    paredes('EP', CELOSIA, m, mx, mz, y0, y0 + h, u_m)
    for a in np.linspace(-mx, mx, max(2, round(2 * mx / u_m) + 1)):                   # los postes, por delante
        barra('EV', ROJO, P(x + float(a), z + mz + 0.75, y0), P(x + float(a), z + mz + 0.75, y0 + h), 0.2)
    barra('EV', ROJO, P(x - mx, z + mz + 0.75, y0 + h - 0.35), P(x + mx, z + mz + 0.75, y0 + h - 0.35), 0.24)
    tejado_curvo('EV', TEJA, m @ M.Translation(V((0, 0, y0 + h))), mx, mz, alto, vuelo, sube, cima, CAB, FILO, 'EP', nu, nv, MADERA)
    return y0 + h + alto
# El cuerpo de en medio, de dos pisos y cumbrera; las dos alas, en pabellón puntiagudo.
for s in (-1, 1):
    y = cuerpo_te(s * 6.3, ZT + 0.6, 2.0, 2.2, Y_T, 2.9, 1.0, 1.1, 0.7, (1.35, 1.5), 2.0, 8, 2)
    y = cuerpo_te(s * 6.3, ZT + 0.6, 1.35, 1.5, y - 0.25, 1.9, 2.0, 1.2, 1.0, (0.07, 0.07), 1.4, 8, 5)
    torno('EV', ORO, en(s * 6.3, ZT + 0.6, y - 0.1), [(0.2, 0.0), (0.1, 0.2), (0.17, 0.36), (0.0, 0.8)], lados=8, tapas=(False, False))
cuerpo_te(0.0, ZT + 3.2, 3.0, 2.0, Y_T, 3.1, 1.3, 1.2, 0.9, (2.4, 0.5), 3.0, 10, 3)      # el porche
y = cuerpo_te(0.0, ZT - 1.0, 4.4, 3.8, Y_T, 3.6, 1.5, 1.6, 1.0, (3.3, 2.7), 2.9, 12, 3)
y = cuerpo_te(0.0, ZT - 1.0, 3.3, 2.7, y - 0.3, 2.3, 2.6, 1.8, 1.2, (2.0, 0.08), 2.2, 12, 5)
torno('EV', ORO, en(0.0, ZT - 1.0, y + 0.1), [(0.26, 0.0), (0.14, 0.3), (0.24, 0.5), (0.09, 0.8), (0.0, 1.1)], lados=8, tapas=(False, False))
print('CASA DE TÉ', round(y + 1.2, 2), 'm')
for x, yy in ((-8.6, 2.5), (-4.0, 2.6), (-1.5, 2.6), (1.5, 2.6), (4.0, 2.6), (8.6, 2.5)):
    farolillo('EV', 'EP', x, ZT + (6.5 if abs(x) < 5 else 4.4), Y_T + yy - 0.7, 0.32, FAROL)
for a, b in (((-8.7, 6.6), (-3.0, 6.6)), ((3.0, 6.6), (8.7, 6.6)), ((-8.7, 6.6), (-8.7, -6.4)), ((8.7, 6.6), (8.7, -6.4))):
    for h in (0.45, 0.85): barra('EV', ROJO, P(a[0], ZT + a[1], Y_T + h), P(b[0], ZT + b[1], Y_T + h), 0.1)
    L = math.hypot(a[0] - b[0], a[1] - b[1]); m_ = round(L / 1.1)
    for i in range(m_ + 1):
        x, z = a[0] + (b[0] - a[0]) * i / m_, ZT + a[1] + (b[1] - a[1]) * i / m_
        barra('EV', ROJO, P(x, z, Y_T), P(x, z, Y_T + 0.95), 0.12)

def pabellon (g, x, z, w, d, plantas, giro, cerca):
    casa_china(g, 'EP' if g == 'EV' else 'CP', x, z, w, d, plantas, giro, -0.1, random.choice(BAZAR), TEJA, CAB, FILO if cerca or random.random() < 0.6 else None, ROJO if cerca else None, nu=8 if cerca else 4, nv=4 if cerca else 2, bajo=MADERA if cerca else None, u_m=8.0)
for s in (-1, 1):                                                                   # los que cierran el jardín a los lados…
    z = 30.0
    while z > -92.0:
        w = random.uniform(11, 17); d = random.uniform(9, 12)
        x = s * (max(orilla(z - k, s) for k in (0, w / 2, w)) + 8.0 + d / 2 + random.uniform(0, 3))
        pabellon('EV', x, z - w / 2, w, d, random.choice((2, 2, 3)), s * math.pi / 2 + random.uniform(-0.12, 0.12), True)
        z -= w + random.uniform(2.5, 5.0)
x = -46.0
while x < 46.0:                                                                     # …y los del fondo, detrás de la casa de té
    w = random.uniform(12, 18)
    pabellon('EV', x + w / 2, -116.0 + random.uniform(-3, 3), w, 12.0, 3 if abs(x + w / 2) < 20 else random.choice((2, 3)), random.uniform(-0.1, 0.1), True)
    x += w + random.uniform(2.0, 5.0)

comprobar_paso(('E', 'EP', 'P', 'EV'), z_lejos=-62.0)

# ==================================================================================
# 4. LO QUE SOLO SE VE EN EL VUELO: LA CIUDAD VIEJA, EL BUND Y PUDONG ENCENDIDO
# ==================================================================================
n_b = 0
for gx in np.arange(-190.0, 190.0, 21.0):                                           # el resto del bazar
    for gz in np.arange(-290.0, 60.0, 22.0):
        x, z = float(gx) + random.uniform(-3, 3), float(gz) + random.uniform(-3, 3)
        if (abs(x) < 58.0 and z > -134.0) or random.random() < 0.16: continue
        if random.random() < 0.12: copudo('T', x, z, 0.0, random.uniform(1.0, 1.5), 1); continue
        pabellon('T', x, z, random.uniform(13, 18), random.uniform(11, 15), random.choice((1, 2, 2, 3)), random.choice((0, math.pi / 2)) + random.uniform(-0.15, 0.15), False); n_b += 1
print('BAZAR', n_b)
n_ed = barrio('CP', [BAZAR[0][1], BAZAR[1][1], BAZAR[2][1], NOCHE[2]], (-560, 560, -860, -300), AZOTEA, (TEJA,), 0.6, 0.1, 13.0, (24, 42), (18, 28), (7, 10, 10, 14, 24), 0.16, 0.0, trastos=False)
for _ in range(46):                                                                 # las torres sueltas de este lado del río
    x, z = random.choice((-1, 1)) * random.uniform(130, 620), random.uniform(-850, -420)
    k = random.uniform(0.6, 1.0); h = random.uniform(50, 130)
    torre('CP', random.choice(NOCHE), x, z, random.uniform(22, 34), random.uniform(20, 30), [(0, 1), (h * 0.8, 1), (h * 0.8, k), (h, k)], random.uniform(0, 1.5), 0.0, AZOTEA, random.choice((0, 0, 0.5)), 60.0)
x = -620.0
while x < 620.0:                                                                    # el Bund: la fila de bancos de piedra, iluminada
    w, h = random.uniform(34, 62), random.uniform(26, 48)
    torre('CP', BUND, x + w / 2, -905.0, w, 34.0, [(0, 1), (h * 0.8, 1), (h * 0.8, 0.8), (h, 0.8)], 0.0, 0.0, AZOTEA, 0.0, 40.0)
    if random.random() < 0.3: torre('CP', BUND, x + w / 2, -900.0, 10.0, 10.0, [(h, 1), (h + 18, 1), (h + 34, 0.05)], 0.0, 0.0, AZOTEA, 0.0, 30.0)
    x += w + random.uniform(4, 10)
for x0, x1, z0, z1 in ((-2600, 2600, -1280, -900),):                                  # el Huangpu
    rect('CP', RIO, x0, x1, z0, z1, 0.02, 60.0)
rect('CP', material('lejos-noche', color=(0.1, 0.07, 0.14), rug=1.0), -2600, 2600, -2600, -1280, 0.0)
for _ in range(90):                                                                 # lo que se refleja en el río
    x, l = random.gauss(60, 420), random.uniform(60, 200)
    cara('CP', random.choice(NEON), [P(x - 2, -1278, 0.1), P(x + 2, -1278, 0.1), P(x + 1, -1278 + l, 0.1), P(x - 1, -1278 + l, 0.1)], hacia=ARRIBA)
def pudong (x, z, w, h, mat=None, giro=0.0):
    f = random.choice(([(0, 1), (0.86, 1), (0.86, 0.7), (1, 0.7)], [(0, 1), (0.6, 0.96), (1, 0.78)], [(0, 1), (0.7, 1), (0.7, 0.85), (0.9, 0.85), (0.9, 0.5), (1, 0.5)], [(0, 1), (1, 1)]))
    torre('CP', mat or random.choice(NOCHE), x, z, w, w * random.uniform(0.7, 1), [(a * h, b) for a, b in f], giro, 0.0, AZOTEA, random.choice((0, 0.3, 0.8)), 70.0)
    if random.random() < 0.5: torre('CP', random.choice(NEON), x, z, w * f[-1][1] * 1.02, w * 0.8 * f[-1][1], [(h - 3, 1), (h, 1)], giro, 0.0, None, 0.0)
for _ in range(120):
    x = random.gauss(120, 420); z = random.uniform(-2100, -1330)
    if abs(x + 250) < 60 and z > -1500: continue
    k = math.exp(-((x - 160) / 360) ** 2)
    pudong(x, z, random.uniform(34, 58), random.uniform(60, 130) + k * random.uniform(40, 170), giro=random.uniform(0, 1.5))
# La Perla de Oriente (468 m): tres fustes, las patas, las dos bolas y la de arriba.
PX_, PZ_ = -250.0, -1400.0
for a_ in (0.5, 2.6, 4.7):
    dx, dz = math.cos(a_), math.sin(a_)
    barra('CP', NOCHE[1], P(PX_ + 9 * dx, PZ_ + 9 * dz, 0), P(PX_ + 9 * dx, PZ_ + 9 * dz, 285), 9.0); barra('CP', NEON[0], P(PX_ + 14 * dx, PZ_ + 14 * dz, 0), P(PX_ + 14 * dx, PZ_ + 14 * dz, 285), 1.6)
    barra('CP', NOCHE[3], P(PX_ + 62 * dx, PZ_ + 62 * dz, 0), P(PX_ + 14 * dx, PZ_ + 14 * dz, 92), 7.0)
bola = lambda yb, rb, n=12: torno('CP', PERLA, en(PX_, PZ_, yb), [(max(0.01, rb * math.sin(math.pi * i / n)), -rb * math.cos(math.pi * i / n)) for i in range(n + 1)], lados=22, u_rep=4, v_m=rb * 1.3, tapas=(False, False))
bola(93, 26); bola(263, 23); bola(342, 8, 8)
for k in range(5): bola(128 + k * 24, 6.5, 6)
torno('CP', NOCHE[3], en(PX_, PZ_), [(5.5, 285), (5.0, 335), (3.0, 350), (2.4, 400), (0.6, 468)], lados=10, tapas=(False, False))
torno('CP', NEON[0], en(PX_, PZ_), [(27.5, 90), (27.5, 95)], lados=22, tapas=(False, False)); torno('CP', NEON[0], en(PX_, PZ_), [(24.5, 260), (24.5, 265)], lados=22, tapas=(False, False))
# La Torre de Shanghái (632 m): redondeada, se afila y se retuerce ciento veinte grados.
def retorcida (x, z, r0, h, n=26, lados=18):
    aros = []
    for k in range(n + 1):
        t = k / n; r = r0 * (1 - 0.5 * t ** 1.1); g = t * 2.1
        aros.append([P(x, z, h * t) + V((math.cos(a), math.sin(a), 0)) * r * (1 + 0.13 * math.cos(3 * (a - g)) - (0.12 if abs(((a - g) % 6.283) - 0.4) < 0.2 else 0)) for a in [2 * math.pi * i / lados for i in range(lados)]])
    for k in range(n):
        for i in range(lados):
            j = (i + 1) % lados; q = [aros[k][i], aros[k][j], aros[k + 1][j], aros[k + 1][i]]
            cara('CP', NOCHE[1], q, uvs=[(i / 4, k / 3), ((i + 1) / 4, k / 3), ((i + 1) / 4, (k + 1) / 3), (i / 4, (k + 1) / 3)], hacia=(q[0] + q[2]) / 2 - P(x, z, h * (k + 0.5) / n))
    for i in range(lados): barra('CP', NEON[1], aros[-1][i], aros[-1][(i + 1) % lados], 4.0)
    for k in range(n): barra('CP', NEON[1], aros[k][int(k * 2.1 / n / 6.283 * lados + 14) % lados], aros[k + 1][int((k + 1) * 2.1 / n / 6.283 * lados + 14) % lados], 2.2)
retorcida(300.0, -1620.0, 46.0, 632.0)
# El «abrebotellas» (492 m): un prisma que se afila en cuña, con el hueco arriba.
def abrebotellas (x, z, w, h, g):
    m = en(x, z, 0, g)
    def cuad (y): t = y / h; a, b = w / 2, w / 2 * (1 - 0.86 * t); return [m @ V((-a, -b, y)), m @ V((a, -b, y)), m @ V((a, b, y)), m @ V((-a, b, y))]
    ys = [0, h * 0.3, h * 0.6, h * 0.86]
    for y0, y1 in zip(ys, ys[1:]):
        a, b = cuad(y0), cuad(y1)
        for i in range(4):
            j = (i + 1) % 4; cara('CP', NOCHE[4], [a[i], a[j], b[j], b[i]], uvs=[(0, y0 / 70), (0.9, y0 / 70), (0.9, y1 / 70), (0, y1 / 70)], hacia=(a[i] + a[j]) / 2 - m @ V((0, 0, y0)))
    for s in (-1, 1): barra('CP', NOCHE[4], m @ V((s * w * 0.42, 0, h * 0.85)), m @ V((s * w * 0.42, 0, h)), w * 0.17)
    barra('CP', NOCHE[4], m @ V((-w * 0.5, 0, h * 0.985)), m @ V((w * 0.5, 0, h * 0.985)), h * 0.03)
    for y_ in (0.862, 0.965): barra('CP', NEON[2], m @ V((-w * 0.34, 0, h * y_)), m @ V((w * 0.34, 0, h * y_)), 4.5)
abrebotellas(385.0, -1560.0, 60.0, 492.0, 0.5)
# La Jin Mao (421 m): una pagoda de acero, a escalones cada vez más juntos, y su aguja.
niv, y_, k_ = [(0.0, 1.0)], 0.0, 1.0
for paso_ in (110, 70, 52, 40, 30, 22, 16, 12, 9, 7): niv += [(y_ + paso_, k_), (y_ + paso_, k_ - 0.075)]; y_ += paso_; k_ -= 0.075
torre('CP', NOCHE[2], 215.0, -1530.0, 56.0, 56.0, niv, 0.4, 0.0, NEON[2], 0.25, 70.0)
torno('CP', NEON[2], en(215.0, -1530.0, y_), [(9.0, 0.0), (5.0, 16.0), (0.6, 54.0)], lados=8, tapas=(False, False))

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
    exportes=[('lugar-shanghai', ['P', 'GN', 'EV', 'EP']), ('lugar-shanghai-ciudad', ['G', 'T', 'CP'])],
    # Anochecer: el último sol, rojo y flojo, y el cielo malva mandando más que en los
    # mapas de atardecer. Lo que brilla (celosías, farolillos, torres) va sin luz.
    sol_hacia=SOL, sol_color=(1.0, 0.5, 0.34), sol_fuerza=5.0, sol_ancho=5.0, cielo_fuerza=0.55, cielo_altura=4, cielo_giro=200,
    escala=0.95, satura=0.9, no_alumbran=('CP',), suaves=(), fundir=True)
