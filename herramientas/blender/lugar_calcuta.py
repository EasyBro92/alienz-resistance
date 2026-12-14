# Calcuta: los jardines del Victoria Memorial, una tarde de monzón (09/10/2026).
#   blender -b -P herramientas/blender/lugar_calcuta.py              (entero)
#   blender -b -P herramientas/blender/lugar_calcuta.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_calcuta.py -- --reusar  (retocar la luz)
#
# Isidro eligió para Calcuta el VICTORIA MEMORIAL de frente al fondo, los alienz
# EN NAVE como siempre (es la misión de LA MADRE del delta), por la TARDE con
# cielo de monzón y con llegada larga.
#
# Cómo está puesto. Se mira al palacio por el paseo del jardín:
#   · EL PALACIO VA A SU TAMAÑO (11/12: 56 m hasta el Ángel). Fue a 0,23 para que
#     cupiera entero jugando, el 20/10 a 0,46, y en la auditoría del 11/12 a su
#     tamaño (Isidro: «intenta que sea idéntico a la realidad»): jugando se ve
#     el pie de las alas y el pabellón, entero en la llegada. Crece desde el
#     canto delantero del zócalo (`K_MEM`); el jardín deja libres 70 m a cada
#     lado. La nave se posa delante.
#   · El paseo es de gravilla rojiza con charcos (acaba de llover), entre bordillos
#     de mármol; a los lados, césped, un estanque a la izquierda, palmeras y la
#     estatua de bronce en su pedestal. La base alien, en un ruedo a la derecha.
#   · Solo en el vuelo: el Maidan, la catedral de San Pablo, la avenida con los
#     taxis amarillos y la ciudad.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import *

SOL = (-0.35, 0.6, 0.72)                 # un claro entre nubes: a la espalda y algo a la izquierda
iniciar('calcuta', 3018, eje=(0.0, -80.0), encendidas=0.0, reflejo=(0.16, 0.18, 0.2))

ZF = -80.0                               # la cara del palacio
FONDO = 11.0                             # su fondo
ZC = ZF - FONDO / 2
Y_Z = 0.5                                # el zócalo
BASE = (12.6, -44.0)

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -9.2, 9.2, -61.6, 12.4
PW, PH_ = 1024, 3072
CIELO_AGUA = np.array((0.66, 0.69, 0.72), np.float32)
def ruido_m (mx, mz):
    """`nube` con las manchas en METROS, para que el paseo salga igual de cerca que de lejos."""
    h, w = mx.shape
    return lambda dz, dx: nube(h, w, max(3, int((mz[-1, 0] - mz[0, 0]) / dz)), max(3, int((mx[0, -1] - mx[0, 0]) / dx)))
def paseo (Hh, W, kx, mx, mz):
    """El paseo: gravilla rojiza apisonada entre bordillos de mármol comidos por el musgo; fuera, césped mojado."""
    nb = ruido_m(mx, mz)
    a = desgaste(tejar(foto('gravel_stones', 512, 0xcfa684, 0.4), Hh, W), 0.3)
    barro = tejar(foto('brown_mud_dry', 512, 0x9a6f50, 0.5), Hh, W)
    m = np.clip((nb(4.3, 3.7) - 0.42) * 2.6, 0, 0.85)[..., None]
    a = a * (1 - m) + barro * m
    tu = 0.35 * (nb(1.45, 1.5) - 0.5)
    hierba = tejar(foto('leafy_grass', 256, 0x7fa055, 0.7), Hh, W) * (0.75 + 0.4 * nb(1.9, 1.3))[..., None]
    t = np.clip((np.abs(mx) + tu * 1.6 - 7.35) * 2.2, 0, 1)[..., None] * np.clip(nb(0.3, 0.24) * 1.7 - 0.1, 0, 1)[..., None]
    a = a * (1 - t) + hierba * t
    marmol = tejar(foto('marble_01', 256, 0xdcd8d0, 0.3), Hh, W) * (0.62 + 0.42 * nb(1.0, 0.46))[..., None]
    b = np.clip((0.19 - np.abs(np.abs(mx) - 7.95)) * 30, 0, 1) * (((mz + 900) % 1.5) > 0.05) * (nb(1.7, 6.0) < 0.82)
    a = a * (1 - b[..., None]) + marmol * b[..., None]
    f = np.clip((np.abs(mx) - 8.16) * 12, 0, 1)[..., None]
    return a * (1 - f) + hierba * f
def charcos (a, mx, mz, Hh, W, corte=0.66):
    """El agua de la lluvia en lo hondo: borde oscuro mojado, y dentro el cielo con su reflejo y las gotas."""
    nb = ruido_m(mx, mz)
    ch = 0.75 * nb(3.7, 2.3) + 0.25 * nb(1.1, 0.7) - 0.3 * np.clip(1 - np.minimum(np.abs(mz - PZ0), np.abs(mz - PZ1)) / 2.0, 0, 1)
    den = np.abs(mx) < 7.6
    mojado = np.clip((ch - corte + 0.13) / 0.11, 0, 1) * den
    c = (np.clip((ch - corte) / 0.018, 0, 1) * den)[..., None]
    a = a * (1 - 0.42 * mojado)[..., None]
    agua = CIELO_AGUA * (0.62 + 0.5 * nb(1.0, 3.7))[..., None] + 0.12 * np.clip(nb(0.2, 3.0) - 0.5, 0, 1)[..., None]
    return a * (1 - 0.86 * c) + agua * 0.86 * c
def tex_pista ():
    q = Huellas(np.zeros((PH_, PW, 3), np.float32), PX0, PX1, PZ0, PZ1)
    mx, mz = q.malla()
    a = paseo(PH_, PW, q.kx, mx, mz)
    q.a = a
    q.rodadas(lambda z: -4.2 + 0.9 * np.sin(z / 11.0)); q.rodadas(lambda z: 2.6 + 1.2 * np.sin(z / 14.0 + 2.0)); q.pisadas(420, -6.5, 6.5)
    q.a = charcos(q.a, mx, mz, PH_, PW)
    for _ in range(40):                                                                  # los círculos de las gotas, en cualquier sitio mojado
        x, z = random.uniform(-7, 7), random.uniform(PZ0, PZ1)
        t = q.trozo(x, z, 0.5)
        if t:
            d = np.hypot(t[1], t[2])
            q.a[t[0]] += (0.07 * np.clip(1 - np.abs(d % 0.14 - 0.07) / 0.03, 0, 1) * (d < 0.42))[..., None]
    for x, z, r_ in ((-4.2, -13.0, 1.4), (4.8, -31.0, 1.5), (-1.0, -50.0, 1.3)):
        q.quemado(x, z, r_)
    q.rastro(9, -6, 6)
    q.motas(1300, ((0.86, 0.8, 0.72), (0.5, 0.36, 0.26), (0.34, 0.26, 0.2)))
    q.motas(700, ((0.36, 0.42, 0.14), (0.62, 0.5, 0.14), (0.4, 0.26, 0.12)), 4.5, 9.2); q.motas(700, ((0.36, 0.42, 0.14), (0.62, 0.5, 0.14), (0.4, 0.26, 0.12)), -9.2, -4.5)
    for _ in range(5):                                                                   # caléndulas de una ofrenda que se llevó el agua
        x, z = random.uniform(-6.5, 6.5), random.uniform(PZ0, PZ1)
        for _ in range(60):
            q.tinta(random.gauss(x, 0.5), random.gauss(z, 0.9), random.uniform(0.05, 0.1), random.choice(((0.95, 0.55, 0.08), (0.95, 0.72, 0.12))), 0.9)
    return guardar('pista', np.clip(q.a, 0, 1), 88)

def arco_px (a, cx, y_pie, y_arr, medio, color):
    """Un arco de medio punto, en píxeles (y hacia abajo)."""
    Hh, W = a.shape[:2]
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    m = ((np.abs(xx - cx) < medio) & (yy <= y_pie) & (yy >= y_arr)) | ((((xx - cx) / medio) ** 2 + ((yy - y_arr) / medio) ** 2 < 1) & (yy <= y_arr))
    a[m] = color
    return m

def escurre (a):
    """Los churretes del monzón en el mármol: grises, a chorros, más bajo las cornisas."""
    h, w = a.shape[:2]
    m = np.clip((nube(h, w, 3, 46) * 0.6 + nube(h, w, 8, 90) * 0.4 - 0.4) * 2.2, 0, 1)[..., None] * 0.34
    return a * (1 - m * np.array((0.7, 0.75, 0.9), np.float32)) * np.array((0.97, 0.94, 0.88), np.float32)
def tex_ala ():
    """Un tramo de ala (6 × 4,2 m): arriba la galería de columnas, abajo los arcos del basamento."""
    W, Hh = 256, 192
    a = np.tile(foto('marble_01', 64, 0xeeeae2, 0.25), (3, 4, 1))
    a *= (0.95 + 0.08 * nube(Hh, W, 4, 6))[..., None]
    for k in range(4):
        cx = k * 64 + 32
        a[30:100, cx - 22:cx + 22] = np.array((0.34, 0.33, 0.34))                 # el hueco de la galería, en sombra
        a[30:100, cx - 26:cx - 21] = (0.93, 0.92, 0.88); a[30:100, cx + 21:cx + 26] = (0.93, 0.92, 0.88)   # las columnas
        a[26:31, cx - 28:cx + 28] = (0.96, 0.95, 0.91)
        a[92:100, cx - 20:cx + 20] = (0.84, 0.82, 0.78)                           # la balaustrada
        arco_px(a, cx, 186, 140, 15, (0.4, 0.38, 0.38))
        arco_px(a, cx, 186, 144, 10, (0.2, 0.19, 0.2))
    a[100:108] = np.clip(a[100:108] * 1.05, 0, 1); a[108:112] *= 0.74             # la cornisa intermedia
    a[:10] = np.clip(a[:10] * 1.05, 0, 1); a[10:16] *= 0.72; a[16:22] = np.clip(a[16:22] * 1.04, 0, 1)   # el entablamento
    a[186:] *= 0.9
    a = escurre(a)
    return guardar('ala-memorial', np.clip(a, 0, 1), 90)

def tex_central ():
    """El pabellón central (9 × 6 m): el gran arco de la entrada entre dos pares de columnas, y el frontón."""
    W, Hh = 384, 256
    a = np.tile(foto('marble_01', 64, 0xf0ece4, 0.25), (4, 6, 1))
    a *= (0.95 + 0.08 * nube(Hh, W, 4, 6))[..., None]
    arco_px(a, W / 2, Hh, 120, 62, (0.5, 0.48, 0.47))
    arco_px(a, W / 2, Hh, 124, 52, (0.2, 0.19, 0.2))
    a[150:Hh, W // 2 - 2:W // 2 + 2] = (0.34, 0.32, 0.32)
    for s in (-1, 1):
        for d in (92, 122):
            c = W // 2 + s * d
            a[52:Hh, c - 9:c + 9] = np.clip(a[52:Hh, c - 9:c + 9] * 1.06, 0, 1)
            a[52:Hh, c - 10:c - 8] *= 0.72; a[52:Hh, c + 8:c + 10] *= 0.72
            a[46:54, c - 13:c + 13] = (0.96, 0.95, 0.91)
        a[60:Hh, W // 2 + s * 107 - 5:W // 2 + s * 107 + 5] *= 0.7                 # la sombra entre cada par
        for y in (90, 170):                                                       # ventanas de los costados
            arco_px(a, W // 2 + s * 165, y + 40, y, 12, (0.24, 0.23, 0.25))
    a[34:46] = np.clip(a[34:46] * 1.05, 0, 1); a[28:34] *= 0.72; a[:28] = np.clip(a[:28] * 1.03, 0, 1)
    a = escurre(a)
    return guardar('central-memorial', np.clip(a, 0, 1), 90)

def tex_tambor ():
    """El tambor de la cúpula: ventanas de arco entre pilastras."""
    a = foto('marble_01', 64, 0xeeeae2, 0.25).copy()
    arco_px(a, 32, 56, 26, 11, (0.26, 0.25, 0.27))
    a[:6] = np.clip(a[:6] * 1.06, 0, 1); a[6:9] *= 0.72; a[58:] *= 0.86
    a[:, :4] = np.clip(a[:, :4] * 1.06, 0, 1); a[:, 60:] = np.clip(a[:, 60:] * 1.06, 0, 1)
    return guardar('tambor-memorial', np.clip(a, 0, 1), 90)

PISTA = material('pista', tex_pista(), rug=0.9)
ALA = material('ala-memorial', tex_ala(), rug=0.6)
CENTRAL = material('central-memorial', tex_central(), rug=0.6)
TAMBOR = material('tambor-memorial', tex_tambor(), rug=0.6)
MARMOL = material('marmol', de_polyhaven('marble_01', 512, 0xeeeae2, 0.25), rug=0.5)
GRAVA = material('grava', de_polyhaven('gravel_stones', 512, 0xcba88a, 0.4), rug=1.0)
CESPED = material('cesped', de_polyhaven('leafy_grass', 512, 0x7fa055, 0.5), rug=1.0)
CALZADA = material('calzada', tex_calzada(), rug=0.95)
SOLAR = material('solar', de_polyhaven('pavement_02', 512, 0xa59c8c, 0.6), rug=0.9)
AZOTEA = material('azotea', tex_azotea((0.56, 0.54, 0.5)))
# OJO: los colores lisos van en LINEAL.
BLANCO = material('marmol-liso', color=(0.78, 0.76, 0.72), rug=0.5)
BRONCE = material('bronce', color=(0.04, 0.07, 0.05), rug=0.5)
NEGRO_B = material('bronce-negro', color=(0.02, 0.022, 0.022), rug=0.4)
PIZARRA = material('pizarra', color=(0.2, 0.22, 0.24), rug=0.7)
ESTANQUE = material('estanque', color=(0.34, 0.4, 0.4), rug=0.1)                    # el cielo gris en el agua (va sin luz)
FUNDICION = material('fundicion', color=(0.03, 0.035, 0.03), rug=0.6)
FAROL = material('farol', color=(0.9, 0.86, 0.72), rug=0.3)
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
ACERO = material('acero', color=(0.2, 0.22, 0.24), rug=0.6)
TAXI = material('taxi', color=(0.85, 0.6, 0.02), rug=0.4)
VIDRIO = material('vidrio', color=(0.03, 0.04, 0.05), rug=0.2)
PIEDRA_G = material('piedra-gris', color=(0.5, 0.48, 0.44), rug=0.9)
HOJAS = [material(f'hojas-{i}', color=c, rug=1.0) for i, c in enumerate([(0.04, 0.12, 0.04), (0.06, 0.15, 0.05), (0.09, 0.18, 0.06)])]
PALMA = [material(f'palma-{i}', color=c, rug=1.0) for i, c in enumerate([(0.05, 0.14, 0.04), (0.08, 0.17, 0.05)])]
TRONCO = material('tronco', color=(0.09, 0.07, 0.05))
MONTE_L = material('monte-lejos', color=(0.3, 0.36, 0.36), rug=1.0)
FACHADAS = [material(f'f-calcuta-{i}', tex_postigos(f'calcuta-{i}', b, p)) for i, (b, p) in enumerate(
    [((0.82, 0.74, 0.56), (0.2, 0.36, 0.26)), ((0.74, 0.6, 0.5), (0.3, 0.26, 0.2)), ((0.86, 0.84, 0.76), (0.22, 0.36, 0.3)), ((0.7, 0.66, 0.6), (0.4, 0.2, 0.16))])] + \
    [material(f'f-pisos-{i}', tex_crema(f'calcuta-p{i}', c, balcon=0.7)) for i, c in enumerate([(0.84, 0.8, 0.72), (0.76, 0.78, 0.76)])]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.82, 0.82, 0.8)), (0.08, (0.74, 0.76, 0.78)), (0.3, (0.56, 0.6, 0.66)), (0.6, (0.42, 0.47, 0.56)), (1.0, (0.32, 0.38, 0.5))],
    (SOL[0], SOL[2]), 0.42, (0.4, 0.34, 0.24), ((0.96, 0.94, 0.9), (0.44, 0.46, 0.5)), cuanta_nube=0.62), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. EL JARDÍN (rehecho el 14/12: con sus lagos, sus lomas y sus banianos)
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-90, 90), (-200, 96))
JX, JZ0, JZ1 = 210.0, -420.0, 190.0                                                # (hondo por detrás: con la ciudad pegada, el palacio parecía una maqueta)
NX, NZ0, NZ1 = 42.0, -115.0, 68.0                                                  # lo de cerca, con su textura fina
AGUA_Y = -0.3
LAGOS = ((-23.5, -33.0, 12.0, 27.0), (27.0, -14.0, 12.0, 21.0), (-30.0, 30.0, 11.0, 17.0), (24.0, 44.0, 13.0, 12.0))
def lago (x, z):
    """De 0 (fuera) a 1 (bien dentro) de alguno de los lagos, de orilla desigual."""
    f = max(1 - math.hypot((x - a) / b, (z - c) / d) for a, c, b, d in LAGOS)
    return f + 0.24 * (vn(x / 6.0, z / 6.0) - 0.5) + 0.1 * (vn(x / 2.2, z / 2.2) - 0.5)
def alto (x, z):
    libre_ = sm(8.4, 12.0, abs(x)) * sm(-66.0, -60.0, z) * sm(5.6, 8.0, math.hypot(x - BASE[0], z - BASE[1]))
    loma = libre_ * (1.1 * (fbm(x / 11.0, z / 11.0) - 0.3)) if abs(x) < 130 else 0.3
    f = lago(x, z)
    return loma * (1 - sm(-0.12, 0.04, f)) - 1.1 * sm(-0.02, 0.2, f)
def tex_jardin (nombre, W, Hh, x0, x1, z0, z1, n):
    """El jardín en planta: hierba de dos verdes, orillas de barro, las sendas de gravilla que culebrean y los macizos."""
    mx, mz = np.meshgrid(x0 + (np.arange(W) + 0.5) / W * (x1 - x0), z0 + (np.arange(Hh) + 0.5) / Hh * (z1 - z0))
    cy, cx = (z1 - z0) / 8.0, (x1 - x0) / 8.0
    a = a_manchas(tejar(foto('leafy_grass', n, 0x86a854, 0.8), Hh, W), tejar(foto('sparse_grass', n, 0x8f9450, 0.8), Hh, W), int(cy), int(cx))
    a = a * (0.74 + 0.46 * nube(Hh, W, int(cy * 1.7), int(cx * 1.7)))[..., None]
    grava = tejar(foto('gravel_stones', n, 0xcfa684, 0.5), Hh, W) * (0.8 + 0.3 * nube(Hh, W, int(cy * 2), int(cx * 2)))[..., None]
    barro = tejar(foto('brown_mud_dry', n, 0x7d6044, 0.5), Hh, W)
    def pinta (m, t):
        nonlocal a
        m = np.clip(m, 0, 1)[..., None]
        a = a * (1 - m) + t * m
    f = np.max([1 - np.hypot((mx - p) / r, (mz - c) / d) for p, c, r, d in LAGOS], axis=0) + 0.24 * (vn_np(mx / 6.0, mz / 6.0) - 0.5) + 0.1 * (vn_np(mx / 2.2, mz / 2.2) - 0.5)
    tb = 0.8 * (nube(Hh, W, int(cy * 4), int(cx * 4)) - 0.5)
    for d, w in ((np.abs(np.abs(mx) - 46 - 9 * np.sin(mz / 24.0)), 2.2), (np.abs(mz + 2 + 10 * np.sin(mx / 15.0) + 0.1 * np.abs(mx)), 1.5), (np.abs(mz - 58 - 7 * np.sin(mx / 19.0)), 2.0), (np.abs(np.abs(mx) - 84 - 12 * np.sin(mz / 33.0 + 1)), 2.4), (np.abs(mz + 150 + 14 * np.sin(mx / 27.0)), 2.2)):
        pinta((w - d + tb) * 2 * (f < -0.1), grava)
    pinta((6.5 - np.abs(mz + 72.5) + tb) * 1.5 * (np.abs(mx) < 100), grava)             # la explanada de delante del palacio
    pinta((f + 0.09 + 0.1 * tb) * 14, barro * 0.8)
    lisa = paseo(Hh, W, W / (x1 - x0), mx, mz)
    pinta((np.abs(mx) < 9.0) * 1.0, charcos(lisa, mx, mz, Hh, W, 0.68))
    return guardar(nombre, np.clip(a, 0, 1), 86)
CERCA_M = material('jardin-cerca', tex_jardin('jardin-cerca', 1024, 2240, -NX, NX, NZ0, NZ1, 128), rug=1.0)
LEJOS_M = material('jardin-lejos', tex_jardin('jardin-lejos', 1024, 1488, -JX, JX, JZ0, JZ1, 64), rug=1.0)
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
xs = [-42.0] + [-42.0 + 2.05 * i for i in range(1, 16)] + [PX0, PX1] + [42.0 - 2.05 * i for i in range(15, 0, -1)] + [42.0]
zs = [NZ0, -100.0, -86.0, -78.0] + [float(z) for z in np.arange(-75.0, -62.0, 3.0)] + [PZ0] + [PZ0 + 74.0 * i / 37 for i in range(1, 37)] + [PZ1] + [float(z) for z in np.arange(14.6, 67.0, 2.4)] + [NZ1]
uv_c = lambda x, z: ((x + NX) / (2 * NX), 1 - (z - NZ0) / (NZ1 - NZ0))
for z0, z1 in zip(zs, zs[1:]):
    for x0, x1 in zip(xs, xs[1:]):
        if x0 == PX0 and z0 >= PZ0 and z1 <= PZ1:
            continue
        e = [(x0, z1), (x1, z1), (x1, z0), (x0, z0)]
        borde = lambda x, z: 0.0 if abs(abs(x) - NX) < 0.1 or z in (NZ0, NZ1) else alto(x, z)
        cara('GN', CERCA_M, [P(p, q, borde(p, q)) for p, q in e], uvs=[uv_c(p, q) for p, q in e], hacia=ARRIBA)
suave('GN', CERCA_M)
for x0 in np.arange(-JX, JX - 1, 42.0):                                              # (la cuadrícula de lejos casa con la de cerca)
    for z0 in np.arange(JZ0, JZ1 - 1, 61.0):
        if abs(x0 + 21) < NX and NZ0 < z0 + 30 < NZ1:
            continue
        e = [(x0, z0 + 61), (x0 + 42, z0 + 61), (x0 + 42, z0), (x0, z0)]
        cara('GN', LEJOS_M, [P(p, q) for p, q in e], uvs=[((p + JX) / (2 * JX), 1 - (q - JZ0) / (JZ1 - JZ0)) for p, q in e], hacia=ARRIBA)
for s in (-1, 1):
    rect('EP', ESTANQUE, min(s * 10.5, s * 41.0), max(s * 10.5, s * 41.0), -62.0, 60.0, AGUA_Y, 22.0)
LOTO = material('mata-flor-loto', color=(0.8, 0.3, 0.42), rug=0.8)
en_orilla = []
for _ in range(2600):
    x, z = random.uniform(-41, 41), random.uniform(-62, 58)
    f = lago(x, z)
    if abs(x) > 10.4 and 0.02 < f < 0.3 and len(en_orilla) < 95 and alto(x, z) < AGUA_Y - 0.05:
        en_orilla.append((x, z)); hojas_agua('EV' if abs(x) < 20 and z < 8 else 'T', x, z, AGUA_Y + 0.03, 1.4, LOTO, 6)
    elif abs(x) > 10.0 and -0.09 < f < 0.0 and random.random() < 0.55:
        g = 'EV' if abs(x) < 20 and z < 8 else 'T'
        random.choice((lambda: barron(g, x, z, alto(x, z), random.uniform(0.6, 1.3), 10), lambda: roca(g, PIEDRA_G, x, z, alto(x, z), random.uniform(0.2, 0.5)), lambda: mata(g, x, z, alto(x, z), random.uniform(0.3, 0.6), None, 1)))()
def farola (x, z, alto_=4.6):
    farol('EV', x, z, 0.0, alto_, 1 if abs(x) > 9 else 2, FAROL)
for z in np.arange(6.0, -62.0, -17.0):
    for s in (-1, 1):
        if s > 0 and abs(z - BASE[1]) < 9.0:
            continue
        farola(s * 8.7, float(z))
cabe = lambda x, z, r=0.0: math.hypot(x - BASE[0], z - BASE[1]) > 6.6 + r and lago(x, z) < -0.1 and math.hypot(x + 11.2, z + 30.0) > 2.4 + r
for s in (-1, 1):                                                                   # las palmeras del paseo, que ya no son soldados en fila
    z = 11.0
    while z > -66.0:
        x = s * random.uniform(10.2, 12.4)
        if cabe(x, z):
            palma_rica('EV', x, z, alto(x, z) - 0.1, random.uniform(6.5, 11.5), random.random() * 6.28, random.uniform(0.3, 1.7), hojas=13, cocos=3)
        z -= random.uniform(5.0, 10.0)
for x, z, tam in ((17.2, -33.5, 0.95), (19.5, -56.0, 1.15), (-15.6, -62.5, 1.0), (-13.8, 1.0, 0.85), (32.0, -44.0, 1.3), (-34.0, -66.0, 1.2), (16.0, 14.0, 1.0)):
    baniano('EV' if abs(x) < 20 and z < 8 else 'T', x, z, alto(x, z), tam, 2 if abs(x) < 20 else 1)
CALENDULA = material('mata-flor-calendula', color=(0.82, 0.28, 0.01), rug=1.0)
for _ in range(330):
    x, z = random.choice((-1, 1)) * random.uniform(9.9, 24), random.uniform(-65, 14)
    if vn(x / 4.5 + 3, z / 4.5) < 0.48 or not cabe(x, z):
        continue
    g, que = 'EV' if abs(x) < 17 else 'T', random.random()
    if que < 0.4: mata(g, x, z, alto(x, z), random.uniform(0.3, 0.8), None, 1)
    elif que < 0.6: barron(g, x, z, alto(x, z), random.uniform(0.4, 0.8), 9)
    else:
        col = random.choice((CALENDULA, mt('mata-flor-0'), mt('mata-flor-1')))
        for _ in range(3): mata(g, x + random.uniform(-0.6, 0.6), z + random.uniform(-0.6, 0.6), alto(x, z), random.uniform(0.18, 0.36), [col], 1)
n = 0
while n < 240:
    x, z = random.uniform(-JX + 4, JX - 4), random.uniform(JZ0 + 6, JZ1 - 4)
    if (abs(x) < 64.0 and -140 < z < -62.0) or abs(x) < 13.0 or (abs(x) < NX and (lago(x, z) > -0.12 or (abs(x) < 20 and z < 14))) or vn(x / 21.0, z / 21.0) < 0.42:
        n += 0.1; continue
    que = random.random()
    if que < 0.12: baniano('T', x, z, 0, random.uniform(1.0, 1.5), 1)
    elif que < 0.3: palma_rica('T', x, z, 0, random.uniform(7, 13), random.random() * 6.28, random.uniform(0.3, 1.6), hojas=8)
    else: copudo('T', x, z, 0, random.uniform(0.9, 1.7), 1)
    n += 1
# La gente se fue corriendo y dejó esto: el puesto de té, un taxi, un triciclo, paraguas… y las vacas, que no se van.
puesto('EV', 11.6, -25.5, -0.2, alto(11.6, -25.5), mt('v-tela-0')); cajas('EV', 10.4, -28.4, 0.0, 3); mesa('EV', 10.9, -21.8, 0.0, 3)
TAXI_V = TAXI
coche_vivo('EV', -11.0, -12.5, 0.55, 0.05, TAXI_V, VIDRIO); coche_vivo('EV', 10.8, -60.0, -0.5, 0.0, quemado=True)
vaca('EV', -10.4, -50.0, 0.05, 1.9); vaca('EV', 10.8, -9.0, 0.1, 2.4, echada=True); vaca('EV', -12.6, -54.0, alto(-12.6, -54.0), 0.4, mt('v-madera')); vaca('T', 14.0, 20.0, alto(14, 20), 1.0)
for x, z, c in ((9.6, -15.0, 1), (-9.9, -38.5, 5)):                                   # un paraguas abierto, boca arriba
    m4 = en(x, z, 0.55, random.random() * 6, (0.5, 0.3))
    for i in range(8):
        a0, a1 = i * 0.785, (i + 1) * 0.785
        for sg in (1, -1):
            cara('EV', mt(f'v-tela-{c}'), [m4 @ V((0, 0, -0.3)), m4 @ V((0.75 * math.cos(a0), 0.75 * math.sin(a0), 0)), m4 @ V((0.75 * math.cos(a1), 0.75 * math.sin(a1), 0))], hacia=ARRIBA * sg)
def triciclo (x, z, giro):
    m4 = en(x, z, 0.0, giro); q = lambda a, b, c: m4 @ V((a, b, c))
    for a, b in ((-0.5, -0.7), (0.5, -0.7), (0, 1.1)):
        torno('EV', mt('v-hueco'), m4 @ M.Translation(V((a, b, 0.38))) @ M.Rotation(math.pi / 2, 4, 'Y'), [(0.38, -0.03), (0.38, 0.03)], lados=12)
    cubo('EV', mt('v-tela-5'), q(0, -0.7, 0.8), (0.9, 0.7, 0.16), giro); cubo('EV', mt('v-tela-5'), q(0, -1.05, 1.15), (0.9, 0.1, 0.6), giro)
    for k in range(5):
        a0, a1 = 0.3 + k * 0.42, 0.3 + (k + 1) * 0.42
        cara('EV', mt('v-tela-4'), [q(s, -1.1 + 1.0 * (1 - math.cos(a_)) * 0.6, 1.2 + 0.85 * math.sin(a_)) for s, a_ in ((-0.5, a0), (0.5, a0), (0.5, a1), (-0.5, a1))], hacia=ARRIBA)
    for p, r in (((0, 1.1, 0.4), (0, 0.9, 1.15)), ((0, 0.9, 1.0), (0, 0.1, 0.9)), ((0, 0.1, 0.95), (0, -0.5, 0.5)), ((-0.3, 0.85, 1.2), (0.3, 0.85, 1.2))):
        barra('EV', mt('v-hierro'), q(*p), q(*r), 0.06)
triciclo(-9.7, -20.5, 0.7)
sacos('EV', -8.8, 2.0, 1.5); sacos('EV', 8.8, 1.4, 1.6)
# El ruedo de la base alien.
torno('P', MARMOL, en(BASE[0], BASE[1]), [(5.2, -0.1), (5.2, 0.3), (4.8, 0.3), (4.8, 0.05)], lados=28, u_rep=10, v_m=1.5, tapas=(False, False))
RUEDO = material('ruedo', imagen_de(GRAVA), rug=1.0)
cara('P', RUEDO, [P(BASE[0] + 4.8 * math.cos(2 * math.pi * i / 28), BASE[1] + 4.8 * math.sin(2 * math.pi * i / 28), 0.05) for i in range(28)], hacia=ARRIBA, baldosa=3.0)
for i in range(28):
    a0, a1 = 2 * math.pi * i / 28, 2 * math.pi * (i + 1) / 28
    cara('EP', VERDE, [P(BASE[0] + r * math.cos(a_), BASE[1] + r * math.sin(a_), 0.1) for r, a_ in ((4.5, a0), (4.5, a1), (4.3, a1), (4.3, a0))], hacia=ARRIBA)
# La estatua de bronce, sentada en su trono, y los dos leones del paseo.
EXS, EZS = -11.2, -30.0
viga('P', MARMOL, EXS - 1.3, EXS + 1.3, EZS - 1.3, EZS + 1.3, -0.4, 0.5, u_m=2.0, techo=MARMOL)
viga('P', MARMOL, EXS - 0.95, EXS + 0.95, EZS - 0.95, EZS + 0.95, 0.5, 2.4, u_m=2.0, techo=MARMOL)
bloque('EV', BRONCE, en(EXS, EZS - 0.2, 2.4), (1.2, 1.0, 1.5), mella=0.0)             # el trono
torno('EV', BRONCE, en(EXS, EZS + 0.35, 2.4), [(0.75, 0), (0.62, 0.5), (0.36, 1.1), (0.3, 1.55), (0.12, 1.65)], lados=12, tapas=(False, False))   # el manto
elipsoide('EV', BRONCE, en(EXS, EZS + 0.35, 4.2), (0.2, 0.22, 0.26), 3)
torno('EV', BRONCE, en(EXS, EZS + 0.35, 4.4), [(0.18, 0.0), (0.22, 0.16), (0.0, 0.2)], lados=8, tapas=(False, False))
for s in (-1, 1):
    x, z = s * 10.4, -66.0
    viga('P', MARMOL, x - 0.7, x + 0.7, z - 1.4, z + 1.4, 0.0, 1.0, u_m=2.0, techo=MARMOL)
    elipsoide('EV', BLANCO, en(x, z - 0.2, 1.42), (0.42, 1.0, 0.44), 2); elipsoide('EV', BLANCO, en(x, z + 0.75, 1.9), (0.4, 0.4, 0.44), 2); elipsoide('EV', BLANCO, en(x, z + 1.1, 1.82), (0.2, 0.24, 0.2), 2)
    for dx in (-0.25, 0.25):
        barra('EV', BLANCO, P(x + dx, z + 0.4, 1.15), P(x + dx, z + 1.25, 1.1), 0.2)

# ==================================================================================
# 3. EL VICTORIA MEMORIAL
# ==================================================================================
MC, HCn = 4.5, 6.0                                                                  # medio pabellón central y su alto
MA, HA = 12.0, 4.2                                                                  # hasta donde llegan las alas, y su alto
Y0 = Y_Z
K_MEM = 4.09                                                                        # de 0,23 a su tamaño
m_memorial = marca()
viga('P', MARMOL, -MA - 2.2, MA + 2.2, ZF - FONDO - 1.0, ZF + 1.6, 0.0, Y_Z, u_m=2.0, techo=MARMOL)       # el zócalo
for k in range(3):                                                                  # la escalinata de la entrada
    viga('P', MARMOL, -MC + 0.4, MC - 0.4, ZF + 1.6, ZF + 2.2 + k * 0.5, 0.0, Y_Z * (3 - k) / 4, u_m=2.0, techo=MARMOL)
def cara_tex (mat, a_, b, y0, y1, u1, hacia, v1=1.0):
    cara('P', mat, [P(a_[0], a_[1], y0), P(b[0], b[1], y0), P(b[0], b[1], y1), P(a_[0], a_[1], y1)], uvs=[(0, 0), (u1, 0), (u1, v1), (0, v1)], hacia=hacia)
# El pabellón central, adelantado, con su frontón.
zc0 = ZF + 0.9
cara_tex(CENTRAL, (-MC, zc0), (MC, zc0), Y0, Y0 + HCn, 1.0, V((0, -1, 0)))
cara_tex(CENTRAL, (MC, ZF - FONDO - 0.6), (-MC, ZF - FONDO - 0.6), Y0, Y0 + HCn, 1.0, V((0, 1, 0)))
for s in (-1, 1):
    p0, p1 = (s * MC, zc0), (s * MC, ZF - FONDO - 0.6)
    if s < 0:
        p0, p1 = p1, p0
    cara_tex(ALA, p0, p1, Y0 + HA, Y0 + HCn, 2.0, V((s, 0, 0)), v1=0.45)
cara('P', MARMOL, [P(-MC, zc0, Y0 + HCn), P(MC, zc0, Y0 + HCn), P(MC, ZF - FONDO - 0.6, Y0 + HCn), P(-MC, ZF - FONDO - 0.6, Y0 + HCn)], hacia=ARRIBA, baldosa=3.0)
extruido('P', MARMOL, en(0.0, zc0 - 0.2), [(-MC - 0.2, Y0 + HCn), (MC + 0.2, Y0 + HCn), (0.0, Y0 + HCn + 1.2)], 0.5, baldosa=3.0)    # el frontón
# Las dos alas, con su galería, y las torres de las esquinas.
for s in (-1, 1):
    x0, x1 = (MC, MA) if s > 0 else (-MA, -MC)
    cara_tex(ALA, (x0, ZF), (x1, ZF), Y0, Y0 + HA, (MA - MC) / 6.0, V((0, -1, 0)))
    cara_tex(ALA, (x1, ZF - FONDO), (x0, ZF - FONDO), Y0, Y0 + HA, (MA - MC) / 6.0, V((0, 1, 0)))
    cara('P', MARMOL, [P(x0, ZF, Y0 + HA), P(x1, ZF, Y0 + HA), P(x1, ZF - FONDO, Y0 + HA), P(x0, ZF - FONDO, Y0 + HA)], hacia=ARRIBA, baldosa=3.0)
    viga('P', MARMOL, x0, x1, ZF - 0.25, ZF + 0.25, Y0 + HA, Y0 + HA + 0.35, u_m=2.0, techo=MARMOL)      # la balaustrada de arriba
    xe = s * (MA + 1.0)                                                             # el lado, con su ala corta
    pa, pb = (xe + s * 1.2, ZF), (xe + s * 1.2, ZF - FONDO)
    if s < 0:
        pa, pb = pb, pa
    cara_tex(ALA, pa, pb, Y0, Y0 + HA, FONDO / 6.0, V((s, 0, 0)))
    for zt in (ZF + 0.3, ZF - FONDO - 0.3):                                         # las torres: cuerpo cuadrado, templete y cupulín
        viga('P', CENTRAL, xe - 1.3, xe + 1.3, zt - 1.3, zt + 1.3, Y0, Y0 + 5.4, u_m=7.0, techo=MARMOL)
        viga('P', MARMOL, xe - 1.5, xe + 1.5, zt - 1.5, zt + 1.5, Y0 + 5.4, Y0 + 5.7, u_m=2.0, techo=MARMOL)
        torno('P', TAMBOR, en(xe, zt, Y0 + 5.7), [(0.95, 0.0), (0.95, 1.0)], lados=8, u_rep=8, v_m=1.0, tapas=(False, False))
        torno('EV', BLANCO, en(xe, zt, Y0 + 6.7), [(1.08, 0.0), (1.08, 0.12), (0.9, 0.16), (0.82, 0.6), (0.5, 0.95), (0.0, 1.12)], lados=12, tapas=(True, False))
        barra('EV', BLANCO, P(xe, zt, Y0 + 7.8), P(xe, zt, Y0 + 8.3), 0.07)
# La cúpula: el tambor con sus ventanas, el casquete y la linterna con el Ángel de la Victoria.
YT = Y0 + HCn
viga('P', MARMOL, -3.0, 3.0, ZC - 3.0, ZC + 3.0, YT, YT + 0.5, u_m=2.0, techo=MARMOL)
torno('P', TAMBOR, en(0.0, ZC, YT + 0.5), [(2.25, 0.0), (2.25, 1.7)], lados=16, u_rep=16, v_m=1.7, tapas=(False, False))
torno('P', MARMOL, en(0.0, ZC, YT + 2.2), [(2.45, 0.0), (2.45, 0.16), (2.25, 0.2), (2.2, 0.8), (1.9, 1.6), (1.35, 2.25), (0.7, 2.62), (0.5, 2.7)], lados=22, u_rep=6, v_m=3.0, tapas=(True, False))
torno('EV', BLANCO, en(0.0, ZC, YT + 4.9), [(0.5, 0.0), (0.5, 0.5), (0.62, 0.55), (0.3, 0.9), (0.0, 1.0)], lados=8, tapas=(True, False))
# El Ángel: bronce negro, con la trompeta y las alas abiertas.
YA = YT + 5.9
elipsoide('EV', NEGRO_B, en(0.0, ZC, YA + 0.16), (0.2, 0.2, 0.16))                    # el globo
elipsoide('EV', NEGRO_B, en(0.0, ZC, YA + 0.72), (0.14, 0.14, 0.42))                  # el cuerpo
elipsoide('EV', NEGRO_B, en(0.0, ZC, YA + 1.2), (0.09, 0.09, 0.1))
for s in (-1, 1):
    cara('EV', NEGRO_B, [P(s * 0.08, ZC - 0.06, YA + 0.75), P(s * 0.62, ZC - 0.12, YA + 1.1), P(s * 0.5, ZC - 0.12, YA + 0.5)], hacia=V((0, -1, 0)))
    cara('EV', NEGRO_B, [P(s * 0.08, ZC - 0.07, YA + 0.75), P(s * 0.5, ZC - 0.13, YA + 0.5), P(s * 0.62, ZC - 0.13, YA + 1.1)], hacia=V((0, 1, 0)))
barra('EV', NEGRO_B, P(0.06, ZC + 0.08, YA + 1.12), P(0.3, ZC + 0.5, YA + 1.3), 0.04)
for sx in (-1, 1):                                                                  # los cuatro cupulines que la rodean
    for sz in (-1, 1):
        x, z = sx * 3.5, ZC + sz * 3.6
        torno('P', TAMBOR, en(x, z, YT), [(0.72, 0.0), (0.72, 0.9)], lados=8, u_rep=8, v_m=0.9, tapas=(False, False))
        torno('EV', BLANCO, en(x, z, YT + 0.9), [(0.84, 0.0), (0.84, 0.1), (0.7, 0.14), (0.62, 0.5), (0.36, 0.8), (0.0, 0.94)], lados=10, tapas=(True, False))
crecer(m_memorial, (0.0, ZF + 1.6), K_MEM)
# Las columnas, de bulto: los dos pares de la entrada y las de las galerías de las alas.
def columna (x, z, y0, y1, r):
    torno('EV', BLANCO, en(x, z, y0), [(r * 1.35, 0), (r * 1.35, 0.3), (r, 0.5), (r * 0.86, y1 - y0 - 0.9), (r * 1.3, y1 - y0 - 0.5), (r * 1.4, y1 - y0)], lados=12, tapas=(False, False))
for s in (-1, 1):
    for x in (8.8, 11.7):
        columna(s * x, -80.7, 2.0, 21.6, 0.85)
    viga('P', MARMOL, min(s * 7.4, s * 13.1), max(s * 7.4, s * 13.1), -81.4, -79.6, 21.6, 22.6, u_m=2.0, techo=MARMOL)
    for k in range(6):
        columna(s * (18.9 + 5.9 * k), -84.4, 10.1, 16.4, 0.5)
    viga('P', MARMOL, min(s * 18.4, s * 49.0), max(s * 18.4, s * 49.0), -85.0, -83.8, 9.5, 10.1, u_m=2.0, techo=MARMOL)
    for k in range(40):
        barra('EV', BLANCO, P(s * (18.8 + 0.76 * k), -84.0, 10.1), P(s * (18.8 + 0.76 * k), -84.0, 11.1), 0.16)
    barra('EV', BLANCO, P(s * 18.4, -84.0, 11.2), P(s * 49.0, -84.0, 11.2), 0.24)
print('MEMORIAL', round((YA + 1.3) * K_MEM, 2), 'm de alto;', 2 * (MA + 2.3) * K_MEM, 'de ancho')

comprobar_paso(('E', 'EP', 'P', 'EV'))

# ==================================================================================
# 4. LO QUE SOLO SE VE EN EL VUELO: EL MAIDAN, EL HUGLI CON SU PUENTE, Y LA CIUDAD
# ==================================================================================
suelo('G', CESPED, -1500.0, -JX, -1500.0, 1500.0, 0.0, 12.0)                         # el Maidan, a la izquierda: prado hasta donde se ve
suelo('G', CESPED, -JX, JX, JZ1, 1500.0, 0.0, 12.0)
suelo('G', CALZADA, JX, JX + 16.0, -1500.0, 1500.0, 0.0, carriles=(JX, 4.0, 'z'))    # la avenida de la derecha
suelo('G', SOLAR, JX + 16.0, 1500.0, -1500.0, 1500.0, 0.0, 8.0)
suelo('G', SOLAR, -JX, JX, -1500.0, JZ0, 0.0, 8.0)
z = -400.0
while z < 500.0:                                                                    # los taxis amarillos
    for carril in range(3):
        if random.random() < 0.6:
            coche('T', [TAXI], VIDRIO, JX + 2.0 + carril * 4.0, z + random.uniform(-3, 3), random.gauss(0, 0.08))
    z += random.uniform(7.0, 16.0)
# La catedral de San Pablo: blanca, gótica, con su torre.
CX, CZ = 120.0, -330.0
caja('T', BLANCO, CX - 9.0, CX + 9.0, CZ - 36.0, CZ + 20.0, 0.0, 16.0, techo=PIZARRA)
tejado('T', PIZARRA, CX - 9.0, CX + 9.0, CZ - 36.0, CZ + 20.0, 16.0, 7.0)
caja('T', BLANCO, CX - 5.0, CX + 5.0, CZ - 6.0, CZ + 4.0, 0.0, 40.0, techo=PIZARRA)
torno('T', BLANCO, en(CX, CZ - 1.0, 40.0), [(4.0, 0.0), (2.4, 9.0), (0.0, 22.0)], lados=4, tapas=(False, False))
# El Hugli, al fondo, y el puente de Howrah con sus dos torres de acero.
RIO_L = Linea([(-1400, -980), (-700, -860), (-300, -790), (0, -760), (320, -790), (700, -880), (1400, -1000)])
RIO_M = material('rio-hugli', color=(0.4, 0.38, 0.33), rug=0.3)
RIO_L.cinta('CP', RIO_M, [float(s) for s in np.arange(RIO_L.s0, RIO_L.s1, 60.0)], -75.0, 0.5, 75.0, 0.5, baldosa=40.0)
HW_X, HW_Z = -70.0, -770.0
def acero (p0, p1, g=2.2):
    barra('T', ACERO, P(HW_X + p0[0], HW_Z + p0[1], p0[2]), P(HW_X + p1[0], HW_Z + p1[1], p1[2]), g)
perfil_h = lambda u: 10 + 74 * (1 - abs(abs(u) - 120) / 120) ** 1.3 if abs(u) < 240 else 10
for dz in (-11, 11):
    us = list(range(-240, 241, 20))
    for a, b in zip(us, us[1:]):
        acero((a, dz, 10), (b, dz, 10), 2.6); acero((a, dz, max(12, perfil_h(a))), (b, dz, max(12, perfil_h(b))), 2.6)
        acero((a, dz, 10), (b, dz, max(12, perfil_h(b))) if abs(a) > 120 else (b, dz, perfil_h(b)), 1.3); acero((b, dz, 10), (b, dz, max(12, perfil_h(b))), 1.3)
cubo('T', ACERO, P(HW_X, HW_Z, 8.5), (520, 24, 1.6))
for u in (-120, 120):
    cubo('T', PIEDRA_G, P(HW_X + u, HW_Z, 4), (16, 30, 9))
barrio('T', FACHADAS, (-JX - 90, JX + 10, -705, JZ0 - 8), AZOTEA, (), 0, 0.07, 8.0, (10, 17), (10, 15), (9, 12, 12, 15, 18), 0.12, 0.3, lambda x, z: not (abs(x - CX) < 45.0 and abs(z - CZ) < 60.0))
barrio('T', FACHADAS, (JX + 20, JX + 330, -560, 260), AZOTEA, (), 0, -0.05, 9.0, (11, 19), (11, 16), (12, 15, 18, 21, 30), 0.12, 0.25)
barrio('T', FACHADAS, (-620, 720, -1150, -900), AZOTEA, (), 0, 0.2, 14.0, (22, 38), (16, 24), (9, 12, 18, 24), 0.2, 0.0)
for _ in range(46):
    h = random.choice((36, 48, 60, 90)); torre('T', random.choice(FACHADAS[-2:]), random.uniform(JX + 120, 900), random.uniform(-1000, 500), random.uniform(18, 28), random.uniform(18, 28), [(0, 1), (h, 1)], random.random(), 0, AZOTEA, vuelta=12.0)
for _ in range(260):                                                                # los árboles sueltos del Maidan
    x, z = random.uniform(-900.0, -JX - 10.0), random.uniform(-1000.0, 900.0)
    if vn(x / 60.0, z / 60.0) > 0.45:
        copudo('T', x, z, 0, random.uniform(1.4, 2.6), 1)
for cx, cz, radio, alto_ in ((-1900.0, -1700.0, 1000.0, 30.0), (1700.0, -2000.0, 1100.0, 34.0)):
    monte('T', MONTE_L, cx, cz, radio, alto_, y0=0.0, seg=20, anillos=4, pico=0.7)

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
    exportes=[('lugar-calcuta', ['P', 'GN', 'EV', 'EP']), ('lugar-calcuta-ciudad', ['G', 'T', 'CP'])],
    # Monzón: un claro de sol blanco entre nubes y mucho cielo gris. El cielo de
    # Blender es azul, así que se le baja el color (`satura`) para que la sombra salga gris.
    sol_hacia=SOL, sol_color=(1.0, 0.9, 0.76), sol_fuerza=6.0, sol_ancho=8.0, cielo_fuerza=0.15, cielo_altura=40, cielo_giro=150,
    escala=0.62, satura=0.66, no_alumbran=('CP',), suaves=('monte-lejos', 'bronce'), fundir=True)
