# Bombay: la explanada de la Puerta de la India, de día (09/10/2026).
#   blender -b -P herramientas/blender/lugar_bombay.py              (entero)
#   blender -b -P herramientas/blender/lugar_bombay.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_bombay.py -- --reusar  (retocar la luz)
#
# Isidro eligió para Bombay la PUERTA DE LA INDIA (el arco de frente al fondo, el
# hotel Taj Mahal Palace a un lado), los alienz DESEMBARCAN DEL MAR y cruzan por
# debajo del arco, DE DÍA y con llegada larga.
#
# REHECHA ENTERA el 02/01/2027 sobre el PLANO REAL (datos/bombay.mjs → bombay.json, de
# OpenStreetMap): la de antes tenía el hotel al lado contrario, una caja con arcos
# pintados y el tejado negro, y mar donde hay plaza. Se mira al mar, con el arco delante:
#   · LA PUERTA A SU TAMAÑO (26 m de alto; 43 de ancho, que eran 57): cuerpo central con
#     su arco apuntado (12 m de luz), dos alas y cuatro torrecillas. Crece desde el pie
#     de su cara (`K_PUERTA`).
#   · Está en la punta de la plaza: agua a los dos lados y detrás, por donde han varado dos
#     naves alienígenas; los alienz nacen en la grande y pasan el arco en abanico
#     (`abanico` en la misión). La base, en la fuente redonda de la derecha.
#   · A la espalda de los soldados, el jardín con la estatua de Shivaji a caballo y el
#     Yacht Club; a la derecha, el TAJ MAHAL PALACE mirando al agua, con su torre nueva, y
#     detrás Colaba, casa por casa; al fondo, las torres de Cuffe Parade.

import os, sys, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
import vida as V2
from vida import Plano, Huellas, vn, vn_np, mt, copudo, baniano, palma_rica, mata, parterre, farol, banco, maceta, puesto, sombrilla, cajas, sacos, calesa, moto, bandera_tela, guirnalda, tejar, torre, escombro
from plano_real import *
from plano_real import recorta
import autos
from vida import nave_boca
DATOS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'datos', 'bombay.json'), encoding='utf8'))

# La primera tarde: alto, de la derecha y algo a la espalda. (El oeste de verdad cae ahí.)
SOL = (0.45, 0.72, 0.5)
iniciar('bombay', 2816, eje=(0.0, -60.0), encendidas=0.0, reflejo=(0.07, 0.11, 0.2))

Z_MAR = -88.0                            # el canto del muelle, detrás del arco (el de verdad, diez metros más atrás)
K_PUERTA = 2.0                           # de la mitad a su tamaño
MAR_Y = -1.8
ZA0, ZA1 = -66.0, -74.0                  # la puerta: su cara y su espalda
BASE = (12.6, -44.0)
R_BAL = 5.9

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -9.2, 9.2, -61.6, 12.4
PW, PH_ = 512, 2048
KX, KZ = PW / (PX1 - PX0), PH_ / (PZ1 - PZ0)
def a_px (x, z):
    return int(round((x - PX0) * KX)), int(round((z - PZ0) * KZ))

def tex_pista ():
    """La explanada: losas de basalto gris a matajunta, con cenefas de piedra clara
    en cuadrícula, y lo que deja medio millón de pies al día."""
    tejar = lambda t: np.tile(t, (PH_ // t.shape[0] + 1, PW // t.shape[1] + 1, 1))[:PH_, :PW].copy()
    a = tejar(foto('stone_pavers', 256, 0xb8afa2, 0.5))
    clara = tejar(foto('pavement_02', 256, 0xcdbf9f, 0.45))
    lz, lx = 0.8 * KZ, 0.8 * KX
    f, fila = 0.0, 0
    while f < PH_:
        f0, f1 = int(f), int(min(PH_, f + lz))
        c = -(fila % 2) * lx / 2
        while c < PW:
            c0, c1 = int(max(0, c)), int(min(PW, c + lx))
            if c1 > c0:
                a[f0:f1, c0:c1] *= random.uniform(0.92, 1.06)
                a[f0:f1, c0:c0 + 1] *= 0.7
            c += lx
        a[f0:f0 + 1] *= 0.7
        fila += 1; f += lz
    for z in np.arange(-56.0, 12.0, 8.0):                                # las cenefas, de lado a lado…
        (_, f0), (_, f1) = a_px(0, z - 0.3), a_px(0, z + 0.3)
        a[max(0, f0):f1] = clara[max(0, f0):f1]
    for x in (-8.0, -4.0, 0.0, 4.0, 8.0):                                # …y a lo largo
        (c0, _), (c1, _) = a_px(x - 0.3, 0), a_px(x + 0.3, 0)
        a[:, c0:c1] = clara[:, c0:c1]
    a *= (0.92 + 0.14 * nube(PH_, PW, 16, 4))[..., None]
    def mancha (x, z, r_, k, forma=1.0):
        c, f_ = a_px(x, z)
        rc, rf = int(r_ * KX * forma) + 2, int(r_ * KZ) + 2
        y0, y1, x0, x1 = max(0, f_ - rf), min(PH_, f_ + rf), max(0, c - rc), min(PW, c + rc)
        if y1 <= y0 or x1 <= x0:
            return
        my, mx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.hypot((mx - c) / (r_ * KX * forma), (my - f_) / (r_ * KZ))
        a[y0:y1, x0:x1] *= (1 - (1 - k) * np.clip(1 - d, 0, 1) ** 1.5)[..., None]
    for _ in range(40):
        mancha(random.uniform(-9, 9), random.uniform(PZ0, PZ1), random.uniform(0.3, 1.2), random.uniform(0.78, 0.92), random.uniform(0.6, 1.5))
    for x, z, r_ in ((4.8, -16.0, 1.5), (-5.0, -35.0, 1.6), (2.0, -53.0, 1.4)):    # la guerra
        mancha(x, z, r_ * 1.5, 0.82, 1.1)
        mancha(x, z, r_, 0.45)
        for _ in range(46):
            ang, d = random.uniform(0, 6.28), r_ * random.uniform(0.3, 1.8)
            c, f = a_px(x + d * math.cos(ang), z + d * math.sin(ang))
            if 1 < c < PW - 2 and 1 < f < PH_ - 2:
                a[f:f + 2, c:c + 2] = random.choice(((0.08, 0.08, 0.08), (0.7, 0.66, 0.58)))
    for k in range(9):                                                   # el rastro verdoso de lo que sube del mar
        x, z = -2.6 + k * 0.65 + random.uniform(-0.3, 0.3), PZ0
        largo = int(random.uniform(4.0, 14.0) * KZ)                       # regueros mojados y anchos, que se secan (eran rayitas de cinco píxeles: algas)
        for i in range(largo):
            x += random.uniform(-0.02, 0.02); z += 1 / KZ
            c, f = a_px(x, z)
            if 12 < c < PW - 13 and 0 <= f < PH_:
                g = (np.exp(-(np.arange(-12, 13) / 6.0) ** 2) * 0.34 * (1 - i / largo) ** 0.7)[:, None].astype(np.float32)
                a[f, c - 12:c + 13] = a[f, c - 12:c + 13] * (1 - g) + np.array((0.1, 0.17, 0.11), np.float32) * g
    for _ in range(700):
        c, f = random.randrange(1, PW - 2), random.randrange(1, PH_ - 2)
        a[f:f + 2, c:c + 1] *= 0.72
    return guardar('pista', np.clip(a, 0, 1), 88)

def tex_basalto ():
    """La piedra de la puerta: basalto amarillo de Kharodi en hiladas, con sus aguas."""
    n = 256
    a = foto('yellow_stone_wall', n, 0xd2b077, 0.5)
    for f in range(0, n, 32):
        c = -random.randint(0, 50)
        while c < n:
            ancho = random.randint(40, 80)
            c0, c1 = max(0, c), min(n, c + ancho)
            a[f:f + 32, c0:c1] *= random.uniform(0.92, 1.06)
            a[f:f + 32, c0:c0 + 1] *= 0.72
            c += ancho
        a[f:f + 1] *= 0.72
    a *= (0.9 + 0.16 * nube(n, n, 5, 5))[..., None]
    a *= (0.92 + 0.12 * nube(2, n, 1, 30)[0])[None, :, None]             # chorreras del monzón
    return guardar('basalto', np.clip(a, 0, 1), 88)

def tex_celosia ():
    """Un paño de jali: la celosía de piedra calada, con su marco."""
    n = 128
    a = foto('yellow_stone_wall', n, 0xd8b880, 0.4)
    yy, xx = np.mgrid[0:n, 0:n]
    hueco = (((xx + yy) % 16 < 9) & ((xx - yy) % 16 < 9)) & (xx > 12) & (xx < n - 12) & (yy > 12) & (yy < n - 12)
    a[hueco] *= 0.22
    a[8:12, 8:n - 8] *= 0.6; a[n - 12:n - 8, 8:n - 8] *= 0.6; a[8:n - 8, 8:12] *= 0.6; a[8:n - 8, n - 12:n - 8] *= 0.6
    return guardar('celosia', np.clip(a, 0, 1), 88)

def tex_mar ():
    Hh = W = 256
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    u, v = xx / W, yy / Hh
    onda = np.zeros((Hh, W), np.float32)
    for fx, fy, f in ((5, 2, 0.0), (9, 3, 1.3), (14, 5, 2.1)):
        onda += np.sin(2 * np.pi * (u * fx + v * fy) + f + 0.9 * np.sin(2 * np.pi * (u * 2 + v * 4)))
    b = np.clip(onda / 3, -1, 1)
    a = np.stack([0.36 + 0.025 * b, 0.47 + 0.03 * b, 0.5 + 0.03 * b], axis=-1)       # el mar Arábigo en la bahía: verde gris, turbio
    a += (np.clip(b - 0.76, 0, 1) * 1.4)[..., None] * np.array((0.6, 0.55, 0.45))
    return guardar('mar-bombay', a, 88)

def tex_taj ():
    """La fachada del hotel, cuatro vanos por cuatro plantas: basalto gris, arcos de dovelas blancas y grises,
    ventanas de medio punto y de arco escarzano, balcones de piedra calada y de hierro."""
    n, B = 1024, 256
    a = lienzo(n, n, (0.6, 0.55, 0.49)) + ruido(n, n, 0.05)[..., None]
    for f in range(0, n, 16):                                            # las hiladas del sillarejo
        a[f:f + 1] *= 0.84
        for c in range((f // 16 % 2) * 20, n, 40): a[f:f + 16, c:c + 1] *= 0.86
    a *= (0.86 + 0.24 * nube(n, n, 6, 6))[..., None]
    yy, xx = np.mgrid[0:B, 0:B].astype(np.float32)
    blanco = np.array((0.87, 0.84, 0.77), np.float32)
    for f in range(4):
        for k in range(4):
            v = a[f * B:(f + 1) * B, k * B:(k + 1) * B]
            u, y = xx - B / 2, yy
            tipo = (f + 1) % 4
            medio, arr, alfe = ((62, 104, 206), (50, 78, 208), (70, 96, 210), (46, 84, 204))[tipo]    # medio hueco, arranque del arco, alféizar
            alto_ = medio * (1.0 if tipo != 1 else 0.55)
            r = np.hypot(u / medio, np.minimum(0, y - arr) / alto_)
            hueco = (np.abs(u) < medio) & (y < alfe) & (r < 1)
            ro = np.hypot(u / (medio + 17), np.minimum(0, y - arr) / (alto_ + 17))
            marco = (np.abs(u) < medio + 17) & (y < alfe) & (ro < 1) & ~hueco
            gajo = (np.floor(np.arctan2(-(y - arr), u) / math.pi * 11) % 2 == 0) | (y > arr)
            v[marco & gajo] = blanco * 0.98
            v[marco & ~gajo] *= 0.82
            v[hueco] = np.array((0.055, 0.065, 0.08), np.float32) + 0.1 * np.clip(1 - (y[hueco] - 40) / 200, 0, 1)[..., None] * np.array((0.7, 0.9, 1.1), np.float32)
            for m_ in ((-medio / 3, medio / 3) if medio > 55 else (0,)):
                v[hueco & (np.abs(u - m_) < 3.5)] = blanco * 0.86       # los parteluces
            v[hueco & (np.abs(y - arr) < 3.5)] = blanco * 0.86
            cort = random.random()
            if cort < 0.5: v[hueco & (u < -medio * 0.45)] = np.array((0.62, 0.55, 0.42), np.float32)
            if tipo in (0, 2):                                            # el balcón de piedra, con su sombra
                v[(y > 186) & (y < 226) & (np.abs(u) < medio + 34)] = blanco * 0.92
                cal = (y > 192) & (y < 220) & (np.abs(u) < medio + 30) & ((u.astype(int) % 12) < 6)
                v[cal] = blanco * 0.42
                v[(y >= 226) & (y < 240)] *= 0.62
            else:
                h = (y > 176) & (y < 210) & (np.abs(u) < medio + 8)
                v[h & (((u.astype(int) % 9) < 2) | (y < 180))] = (0.07, 0.08, 0.08)
            v[y > 244] = blanco * 0.95
            v[(y > 240) & (y <= 244)] *= 0.55
    return guardar('taj-hotel', np.clip(a, 0, 1), 88)

def tex_taj_torre ():
    """La torre de 1973: hormigón claro con un balcón de arco por habitación."""
    n, B = 512, 128
    a = lienzo(n, n, (0.82, 0.78, 0.7)) + ruido(n, n, 0.04)[..., None]
    a *= (0.88 + 0.18 * nube(n, n, 5, 9))[..., None]
    yy, xx = np.mgrid[0:B, 0:B].astype(np.float32)
    for f in range(4):
        for k in range(4):
            v = a[f * B:(f + 1) * B, k * B:(k + 1) * B]
            u, y = xx - B / 2, yy
            hueco = (np.abs(u) < 46) & (y < 104) & (np.hypot(u / 46, np.minimum(0, y - 44) / 34) < 1)
            v[hueco] = np.array((0.1, 0.11, 0.13), np.float32) + 0.12 * np.clip(1 - y[hueco] / 90, 0, 1)[..., None]
            v[hueco & (np.abs(u - 8) < 30) & (y > 42)] = np.array((0.16, 0.2, 0.25), np.float32) * random.uniform(0.7, 1.5)
            v[(y > 84) & (y < 108) & (np.abs(u) < 52)] = (0.86, 0.82, 0.74)
            v[(y > 88) & (y < 104) & (np.abs(u) < 48) & ((u.astype(int) % 10) < 4)] = (0.5, 0.46, 0.4)
            v[(y >= 108) & (y < 118)] *= 0.68
    return guardar('taj-torre', np.clip(a, 0, 1), 86)

def cenefas (p, fuerza=1.0):
    """La cuadrícula de piedra clara de la pista, que sigue por toda la plaza."""
    clara = p.foto('pavement_02', 0xcdbf9f, 0.45)
    g = np.maximum(0.3 - np.abs((p.mx + 2.0) % 4.0 - 2.0), 0.3 - np.abs((p.mz + 4.0) % 8.0 - 4.0))
    p.pinta(g * 14 * fuerza, clara)
def verdes (p):
    """Los jardines de verdad, con sus sendas de tierra y su bordillo."""
    qs = [[tuple(v) for v in q] for q in DATOS['hierba']]
    d = a_las_lineas(p.mx, p.mz, [q + q[:1] for q in qs], 4.0)
    dentro = np.zeros(d.shape, bool)
    for q in qs: dentro |= dentro_np(p.mx, p.mz, q)
    d = np.where(dentro, d, -d)
    p.pinta((d + 0.35) * 5, (0.66, 0.62, 0.54))
    p.pinta((d - 0.05) * 5, p.hierba(0x6f9244, 0x93965a))
def tex_plaza ():
    """La plaza entera y el arranque del jardín, en metros."""
    p = Plano(1632, 2584, -48.0, 48.0, -90.0, 62.0, 256)
    p.a = p.foto('stone_pavers', 0xb8afa2, 0.5)
    f, c = np.floor(p.mz / 0.8), np.floor(p.mx / 0.8 + (np.floor(p.mz / 0.8) % 2) * 0.5)
    p.a *= (0.93 + 0.12 * ((np.sin(f * 12.9898 + c * 78.233) * 43758.5453) % 1.0))[..., None]
    p.a *= (1 - 0.26 * ((p.mz % 0.8 < 0.06) | ((p.mx + (f % 2) * 0.4) % 0.8 < 0.06)))[..., None]
    cenefas(p)
    d = np.hypot(p.mx + 2.0, p.mz - 49.0)                                 # el corro de la estatua, en dos piedras
    verdes(p)
    tierra = p.foto('dirt_floor', 0xa88f6c, 0.8)
    for l in ([(-31, 22), (-2, 49), (30, 62)], [(31, 23), (-2, 49), (-30, 62)], [(-2, 24), (-2, 49)]):
        p.senda(a_la_linea(p.mx, p.mz, l), 1.5, tierra, 1.2, (p.mz > 27) * 1.0)
    p.pinta((6.5 - d) * 4, p.foto('pavement_02', 0xc3b596, 0.5)); p.pinta((0.25 - np.abs(d - 6.3)) * 8, (0.45, 0.3, 0.22)); p.pinta((0.25 - np.abs(d - 4.4)) * 8, (0.45, 0.3, 0.22))
    p.a *= (0.84 + 0.26 * p.nb(7))[..., None] * (0.93 + 0.12 * p.nb(1.6))[..., None]
    q = Huellas(p.a, -48.0, 48.0, -90.0, 62.0)
    for _ in range(90): q.mancha(random.uniform(-46, 46), random.uniform(-88, 24), random.uniform(0.4, 1.6), random.uniform(0.74, 0.92), random.uniform(0.6, 1.5))
    for x, z, r_ in ((-14.5, -20.0, 1.7), (15.5, -14.0, 1.9), (-21.0, -47.0, 2.2), (24.0, -30.0, 2.0)): q.quemado(x, z, r_)
    q.motas(3500, ((0.5, 0.36, 0.16), (0.36, 0.4, 0.16), (0.62, 0.5, 0.2), (0.8, 0.45, 0.1)), -47.0, 47.0)
    return p.guardar('plaza', 86)
def tex_barrio ():
    """Las calles, los jardines y los patios de alrededor, según el plano."""
    p = Plano(2048, 1664, -240.0, 300.0, -170.0, 269.0, 64)
    p.a = p.foto('pavement_02', 0xa39a8a, 0.6) * (0.8 + 0.3 * p.nb(16))[..., None]
    dentro = (np.abs(p.mx) < 60) & (p.mz < 24)
    p.pinta(np.clip((60 - np.abs(p.mx)) / 8, 0, 1) * np.clip((24 - p.mz) / 3, 0, 1), p.foto('stone_pavers', 0xb0a799, 0.5))
    verdes(p)
    anchas, estrechas = [], []
    for c in DATOS['calles']:
        q = [tuple(v) for v in c['p']]
        if not any(p.zona[0] - 30 < x < p.zona[1] + 30 and p.zona[2] - 30 < z < p.zona[3] + 30 for x, z in q): continue
        (anchas if c['w'] > 7 else estrechas).append(q)
    for cuales, medio, raya in ((estrechas, 3.4, False), (anchas, 5.2, True)): p.calzada(a_las_lineas(p.mx, p.mz, cuales), medio, raya)
    return p.guardar('barrio-plano', 86)

PISTA = material('pista', tex_pista(), rug=0.9)
PLAZA = material('plaza-losas', tex_plaza(), rug=0.9)
BARRIO = material('barrio', tex_barrio(), rug=0.95)
BASALTO = material('basalto', tex_basalto(), rug=0.95)
CELOSIA = material('celosia', tex_celosia(), rug=0.95)
SILLAR = material('sillar', de_polyhaven('sandstone_blocks_08', 512, 0xb7a482, 0.6), rug=0.9)
SOLAR = material('solar', de_polyhaven('pavement_02', 512, 0xa59c8c, 0.6), rug=0.9)
MAR = material('mar', tex_mar(), rug=0.1)
TAJ = material('taj-hotel', tex_taj(), rug=0.9)
TAJ_T = material('taj-torre', tex_taj_torre(), rug=0.9)
TEJA_T = material('teja-taj', de_polyhaven('ceramic_roof_01', 256, 0x9c4f3a, 0.7), rug=0.9)
TEJA_C = material('teja-colaba', de_polyhaven('ceramic_roof_01', 256, 0x8a5d48, 0.7), rug=0.95)
AZOTEA = material('azotea', tex_azotea((0.6, 0.56, 0.5)))
# OJO: los colores lisos van en LINEAL.
PIEDRA = material('piedra-puerta', color=(0.62, 0.44, 0.2), rug=1.0)
SOMBRA = material('sombra-arco', color=(0.1, 0.07, 0.04), rug=1.0)
ROJO_C = material('cupula-roja', color=(0.4, 0.12, 0.08), rug=0.7)
BRONCE = material('bronce', color=(0.09, 0.07, 0.045), rug=0.6)
BLANCO = material('blanco', color=(0.8, 0.78, 0.7), rug=0.7)
FUNDICION = material('fundicion', color=(0.03, 0.035, 0.03), rug=0.6)
FAROL = material('farol', color=(0.9, 0.86, 0.7), rug=0.3)
MADERA = material('madera', color=(0.2, 0.12, 0.06), rug=0.9)
CABO = material('cabo', color=(0.3, 0.26, 0.2), rug=0.9)
VIDRIO = material('vidrio', color=(0.03, 0.04, 0.05), rug=0.2)
NEGRO = material('negro', color=(0.01, 0.01, 0.012))
ALIEN = material('casco-alien', color=(0.025, 0.035, 0.03), rug=0.5)
ALIEN_2 = material('cubierta-alien', color=(0.05, 0.065, 0.055), rug=0.6)
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
CASCOS = [material(f'casco-{i}', color=c, rug=0.6) for i, c in enumerate([(0.8, 0.8, 0.74), (0.04, 0.16, 0.42), (0.5, 0.06, 0.04), (0.03, 0.3, 0.24), (0.85, 0.6, 0.1)])]
TOLDO = [material(f'toldo-{i}', color=c, rug=0.9) for i, c in enumerate([(0.05, 0.2, 0.5), (0.6, 0.1, 0.06), (0.8, 0.76, 0.66)])]
GULMOHAR = [material(f'gulmohar-{i}', color=c, rug=1.0) for i, c in enumerate([(0.5, 0.09, 0.025), (0.62, 0.16, 0.03), (0.12, 0.17, 0.05)])]
MANGO = [material(f'mango-{i}', color=c, rug=1.0) for i, c in enumerate([(0.045, 0.12, 0.035), (0.065, 0.15, 0.04), (0.1, 0.18, 0.05)])]
H._es_hoja(GULMOHAR, 0.45); H._es_hoja(MANGO, 0.45)
HIERBA = material('hierba-arriate', de_polyhaven('leafy_grass', 256, 0x7d9850, 0.7), rug=1.0)
MONTE_L = material('monte-lejos', color=(0.22, 0.3, 0.3), rug=1.0)
FACHADAS = [material(f'f-colaba-{i}', tex_postigos(f'colaba-{i}', b, p)) for i, (b, p) in enumerate(
    [((0.86, 0.78, 0.6), (0.3, 0.36, 0.3)), ((0.8, 0.7, 0.6), (0.36, 0.26, 0.2)), ((0.9, 0.88, 0.8), (0.24, 0.34, 0.44)), ((0.76, 0.6, 0.48), (0.3, 0.3, 0.3))])] + \
    [material(f'f-pisos-{i}', tex_crema(f'bombay-{i}', c, balcon=0.8)) for i, c in enumerate([(0.9, 0.86, 0.78), (0.82, 0.84, 0.82), (0.88, 0.76, 0.6)])]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.88, 0.9, 0.9)), (0.07, (0.8, 0.86, 0.92)), (0.25, (0.54, 0.72, 0.92)), (0.6, (0.3, 0.52, 0.86)), (1.0, (0.16, 0.38, 0.78))],
    (SOL[0], SOL[2]), 0.5, (0.3, 0.25, 0.15), ((1.0, 1.0, 1.0), (0.92, 0.94, 0.98)), cuanta_nube=0.24), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. LA EXPLANADA, EL MUELLE Y EL MAR
# ==================================================================================
config_suelo(-1500, 1800, -1500, 1800, (-90, 210), (-110, 190), pesos=(0.12, 0.76, 0.12))
# La tierra firme, con su costa de verdad: la del puerto y, detrás, la de Back Bay. El canto
# de la punta se adelanta hasta `Z_MAR`, que es donde encallan las barcazas.
COSTA = [tuple(q) for q in DATOS['costa'][0]]
i0, i1 = [min(range(len(COSTA)), key=lambda i: math.hypot(COSTA[i][0] - x, COSTA[i][1] + 88)) for x in (31.0, -31.0)]
COSTA[min(i0, i1):max(i0, i1) + 1] = [(31.0, Z_MAR), (-31.0, Z_MAR)] if i0 < i1 else [(-31.0, Z_MAR), (31.0, Z_MAR)]
TIERRA = COSTA + [tuple(q) for q in DATOS['costa'][1]]
en_tierra = lambda x, z: dentro_de(TIERRA, x, z)
print('TIERRA', len(TIERRA), 'plaza firme:', en_tierra(0, 0), en_tierra(-20, -60), 'mar:', not en_tierra(-45, -75), not en_tierra(0, -120))
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
uv_plaza = lambda x, z: (min(0.9995, max(0.0005, (x + 48.0) / 96.0)), min(0.9995, max(0.0005, 1 - (z + 90.0) / 152.0)))
uv_barrio = lambda x, z: (min(0.9995, max(0.0005, (x + 240.0) / 540.0)), min(0.9995, max(0.0005, 1 - (z + 170.0) / 439.0)))
terreno_plano('GN', TIERRA, (-48.0, PX0, PX1, 48.0), (-90.0, PZ0, PZ1, 62.0),
              lambda x0, x1, z0, z1: (PLAZA, uv_plaza) if x0 >= -48 and x1 <= 48 and z0 >= -90 and z1 <= 62 and not (x0 >= PX0 - 0.01 and x1 <= PX1 + 0.01 and z0 >= PZ0 - 0.01 and z1 <= PZ1 + 0.01) else None)
terreno_plano('G', TIERRA, (-1500, -240.0, -48.0, 48.0, 300.0, 1800), (-1500, -170.0, -90.0, 62.0, 269.0, 1800),
              lambda x0, x1, z0, z1: None if x0 >= -48 and x1 <= 48 and z0 >= -90 and z1 <= 62 else
              (BARRIO, uv_barrio) if x0 >= -240 and x1 <= 300 and z0 >= -170 and z1 <= 269 else (SOLAR, lambda x, z: (x / 9.0, -z / 9.0)))
rect('EP', MAR, -3200.0, 3200.0, -3200.0, 3200.0, MAR_Y, baldosa=90.0)
# Los muros del muelle y su pretil de piedra, por toda la costa que se ve; abierto donde han varado.
s_t = signo_de(TIERRA)
for (ax, az), (bx, bz) in zip(COSTA, COSTA[1:]):
    l = math.hypot(bx - ax, bz - az)
    if l < 0.1 or min(math.hypot(ax, az), math.hypot(bx, bz)) > 520: continue
    fuera = V(((bz - az) / l * s_t, (bx - ax) / l * s_t, 0))
    dx, dz = -(bz - az) / l * s_t * 0.5, (bx - ax) / l * s_t * 0.5               # hacia dentro
    n = max(1, round(l / 7.0))
    for k in range(n):
        p, q = [(ax + (bx - ax) * u / n, az + (bz - az) * u / n) for u in (k, k + 1)]
        mx, mz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        g = 'EV' if abs(mx) < 42 and mz < -30 else 'T'
        abierto = abs(mx) < 13.5 and mz < -80
        cara(g, SILLAR, [P(*p, MAR_Y + 0.02), P(*q, MAR_Y + 0.02), P(*q, 0.0 if abierto else 0.95), P(*p, 0.0 if abierto else 0.95)], hacia=fuera, baldosa=3.0)
        if abierto: continue
        cara(g, SILLAR, [P(*p, 0.95), P(*q, 0.95), P(q[0] + dx, q[1] + dz, 0.95), P(p[0] + dx, p[1] + dz, 0.95)], hacia=ARRIBA, baldosa=3.0)
        cara(g, SILLAR, [P(p[0] + dx, p[1] + dz, 0.03), P(q[0] + dx, q[1] + dz, 0.03), P(q[0] + dx, q[1] + dz, 0.95), P(p[0] + dx, p[1] + dz, 0.95)], hacia=-fuera, baldosa=3.0)
        if g == 'EV' and k % 2 == 0: bloque('EV', PIEDRA, en(p[0] + dx * 0.5, p[1] + dz * 0.5, 0.95, math.atan2(-(bz - az), bx - ax)), (0.55, 0.62, 0.35), mella=0.03)

# La fuente redonda de la plaza, reventada: ahí ha salido la torre alien.
N_B = 28
BALUARTE = material('baluarte', de_polyhaven('stone_pavers', 512, 0x8f897f, 0.5), rug=0.9)
circ = [(BASE[0] + R_BAL * math.cos(2 * math.pi * i / N_B), BASE[1] + R_BAL * math.sin(2 * math.pi * i / N_B)) for i in range(N_B)]
prisma('P', SILLAR, circ, 0.0, 0.06, techo=BALUARTE, baldosa=3.0)
for i in range(N_B):
    (ax, az), (bx, bz) = circ[i], circ[(i + 1) % N_B]
    if (ax + bx) / 2 > 9.3 and random.random() > 0.16:                                 # el brocal, a trozos
        bloque('P', SILLAR, en((ax + bx) / 2, (az + bz) / 2, 0.0, math.atan2(-(bz - az), bx - ax)), (1.38, 0.5, 0.62), baldosa=2.0, mella=0.04)
    f = lambda x, z, k: P(BASE[0] + (x - BASE[0]) * k, BASE[1] + (z - BASE[1]) * k, 0.08)
    cara('EP', VERDE, [f(ax, az, 0.86), f(bx, bz, 0.86), f(bx, bz, 0.82), f(ax, az, 0.82)], hacia=ARRIBA)
for _ in range(16):
    an = random.uniform(-1.4, 1.4); r = R_BAL + random.uniform(0.6, 2.6)
    bloque('EV', PIEDRA, en(BASE[0] + r * math.cos(an), BASE[1] + r * math.sin(an), 0.0, random.uniform(0, 3), (random.uniform(-0.3, 0.3), 0.0)), (random.uniform(0.25, 0.7), 0.4, random.uniform(0.15, 0.4)), mella=0.2)

# Lo que hay en la plaza: arriates con sus árboles, faroles, bancos, puestos, taxis y las victorias.
for x, z, rx, rz, que in ((-15.0, 3.0, 2.6, 4.0, 'g'), (-15.5, -12.5, 2.4, 3.6, 'm'), (-15.0, -33.0, 2.6, 4.2, 'b'), (-16.5, -52.0, 2.4, 3.6, 'g'), (15.5, 4.0, 2.5, 4.0, 'm'), (16.0, -24.5, 2.5, 3.8, 'g'), (17.5, -61.0, 2.3, 2.8, 'm'),
                         (-27.0, -24.0, 3.0, 5.0, 'm'), (-27.5, -2.0, 3.0, 5.0, 'b'), (28.0, -12.0, 3.0, 5.0, 'b'), (28.5, 8.0, 3.0, 4.6, 'g'), (-25.0, -66.0, 2.4, 3.0, 'p'), (25.0, -72.0, 2.4, 3.0, 'p'), (27.0, -46.0, 2.6, 3.4, 'p')):
    parterre('EV', PIEDRA, HIERBA, x, z, rx, rz, alto=0.42, flores=3, matas=3)
    if que == 'b': baniano('EV', x, z, 0.4, random.uniform(0.95, 1.15), 2 if abs(x) < 20 else 1, MANGO)
    elif que == 'p': palma_rica('EV', x, z, 0.4, random.uniform(7.0, 9.0), random.uniform(0, 6.28), 0.9, 15, 6, 3.2)
    else: copudo('EV', x, z, 0.4, random.uniform(1.15, 1.4), 2 if abs(x) < 20 else 1, GULMOHAR if que == 'g' else MANGO, ancho=1.25)
for z in (8.0, -6.0, -22.5, -42.0, -57.0):
    for s in (-1, 1):
        if s > 0 and abs(z - BASE[1]) < 9.0: continue
        farol('EV', s * 10.6, z, 0.0, 5.2, 4, FAROL, random.uniform(0, 1))
for x, z, g in ((-11.4, -2.0, 0.0), (-11.4, -18.0, 0.1), (-11.6, -38.0, 0.0), (12.0, -6.0, math.pi), (12.2, -18.5, math.pi)): banco('EV', x, z, g)
for x, z, g in ((-13.2, -25.5, 0.3), (-20.5, -40.5, 0.9), (14.2, -11.5, 3.3), (21.0, -3.0, 2.6), (-21.0, -12.0, 0.2)): puesto('EV', x, z, g)          # chai, fruta y souvenirs
for x, z in ((-13.6, -44.5), (13.4, -30.5)): sombrilla('EV', x, z, 0.0, None, (random.uniform(-0.1, 0.1), 0.05))
AMARILLO = material('taxi-amarillo', color=(0.72, 0.42, 0.02), rug=0.5)
NEGRO_T = material('taxi-negro', color=(0.018, 0.018, 0.02), rug=0.4)
def taxi (g, x, z, giro, **k):
    """El kaali-peeli: negro, con el techo amarillo."""
    autos.auto(g, x, z, giro, 0.0, 'berlina', NEGRO_T, **k)
    if not k.get('vuelco') and not k.get('quemado'): bloque(g, AMARILLO, en(x, z, 1.44, giro), (1.28, 1.7, 0.07), mella=0.06)
for x, z, g, k in ((-20.5, 6.0, 0.25, {}), (20.5, -33.5, -0.5, {}), (-22.0, -33.5, 2.9, {}), (22.5, 15.0, 0.1, {}), (-19.8, -60.0, 1.1, {'quemado': True}), (21.0, -52.5, 0.7, {'vuelco': (0.0, 1.35)})): taxi('EV', x, z, g, **k)
calesa('EV', -12.8, -59.0, 0.7); calesa('EV', 21.5, -19.0, -0.4)
for x, z, g in ((-12.6, 10.5, 0.4), (-19.0, -26.5, 1.4), (13.6, 11.5, 2.0)): autos.escuter('EV', x, z, g)
sacos('EV', -11.6, 6.6, 0.15); sacos('EV', 11.8, 1.5, -0.1); cajas('EV', -13.0, -16.8, 0.0, 5); cajas('EV', 13.0, -58.0, 0.0, 4)
for x, z, r in ((-14.5, -20.0, 2.0), (24.0, -30.0, 2.2)): escombro('EV', [PIEDRA, SOMBRA], x, z, r, 12)
for a, b in (((-10.6, 8.0), (-10.6, -6.0)), ((-10.6, -22.5), (-10.6, -42.0)), ((10.6, 8.0), (10.6, -6.0))):
    guirnalda('EV', P(*a, 4.9), P(*b, 4.9), 0.9, 12, colores=[mt('v-tela-0'), mt('v-tela-3'), mt('v-tela-5'), mt('v-tela-4')])   # banderines de fiesta

# ==================================================================================
# 3. LA PUERTA DE LA INDIA
# ==================================================================================
ZC = (ZA0 + ZA1) / 2
m_puerta = marca()
def arco_apuntado (medio, y_arranque, y_clave, n=7):
    """Medio arco apuntado, de derecha a izquierda (antihorario visto de frente)."""
    der = [(medio * math.cos(t) ** 0.8, y_arranque + (y_clave - y_arranque) * math.sin(t) ** 0.9) for t in np.linspace(0, math.pi / 2, n)]
    return der + [(-x, y) for x, y in reversed(der[:-1])]
# El cuerpo central: de una pieza, con el hueco del arco.
MC, HC = 6.5, 10.2
contorno = [(-MC, 0.0), (-3.0, 0.0), (-3.0, 5.0)] + [(x, y) for x, y in reversed(arco_apuntado(3.0, 5.0, 8.3))][1:-1] + [(3.0, 5.0), (3.0, 0.0), (MC, 0.0), (MC, HC), (-MC, HC)]
extruido('P', BASALTO, en(0.0, ZC), contorno, ZA0 - ZA1, baldosa=3.2)
viga('P', BASALTO, -MC - 0.3, MC + 0.3, ZA1 - 0.3, ZA0 + 0.3, HC, HC + 0.3, u_m=3.2)              # la cornisa volada
viga('P', BASALTO, -MC, MC, ZA1, ZA0, HC + 0.3, HC + 1.0, u_m=3.2, techo=PIEDRA)                  # y el antepecho
viga('P', BASALTO, -4.6, 4.6, ZA1 + 1.4, ZA0 - 1.4, HC + 1.0, HC + 1.9, u_m=3.2, techo=PIEDRA)    # el tambor de la cúpula, que apenas asoma
for s in (-1, 1):
    for zc in (ZA0 + 0.02, ZA1 - 0.02):                                                           # los paños de celosía de los machones
        d = 1 if zc > ZC else -1
        cara('P', CELOSIA, [P(s * 4.25 - 0.75, zc, 5.4), P(s * 4.25 + 0.75, zc, 5.4), P(s * 4.25 + 0.75, zc, 8.2), P(s * 4.25 - 0.75, zc, 8.2)], uvs=[(0, 0), (1, 0), (1, 1.5), (0, 1.5)], hacia=V((0, -d, 0)))
        cara('P', CELOSIA, [P(s * 4.25 - 0.75, zc, 1.2), P(s * 4.25 + 0.75, zc, 1.2), P(s * 4.25 + 0.75, zc, 4.0), P(s * 4.25 - 0.75, zc, 4.0)], uvs=[(0, 0), (1, 0), (1, 1.5), (0, 1.5)], hacia=V((0, -d, 0)))
    viga('P', BASALTO, s * 3.0 - 0.25, s * 3.0 + 0.25, ZA1 - 0.2, ZA0 + 0.2, 4.7, 5.0, u_m=3.2)   # la imposta del arco
    # Las cuatro torrecillas: fuste de ocho lados en cada esquina, con su templete y su cupulín.
    for zt in (ZA0, ZA1):
        torno('P', BASALTO, en(s * MC, zt), [(1.05, 0.0), (1.0, HC + 0.6), (1.25, HC + 0.9), (1.25, HC + 1.1), (0.8, HC + 1.15), (0.8, HC + 2.0), (1.0, HC + 2.1), (0.9, HC + 2.3), (0.5, HC + 2.75), (0.0, HC + 2.95)],
              lados=8, u_rep=3, v_m=3.2, tapas=(False, False))
        barra('EV', PIEDRA, P(s * MC, zt, HC + 2.9), P(s * MC, zt, HC + 3.5), 0.1)
    # Las alas: más bajas, cada una con su arco y su celosía encima.
    MA, HA = 1.75, 7.2
    xa = s * (MC + MA)
    ala = [(-MA, 0.0), (-1.05, 0.0), (-1.05, 3.2)] + [(x, y) for x, y in reversed(arco_apuntado(1.05, 3.2, 4.8, 5))][1:-1] + [(1.05, 3.2), (1.05, 0.0), (MA, 0.0), (MA, HA), (-MA, HA)]
    extruido('P', BASALTO, en(xa, ZC), ala, ZA0 - ZA1 - 2.0, baldosa=3.2)
    viga('P', BASALTO, xa - MA - 0.2, xa + MA + 0.2, ZA1 + 0.8, ZA0 - 0.8, HA, HA + 0.6, u_m=3.2, techo=PIEDRA)
    for zc, d in ((ZA0 - 0.98, 1), (ZA1 + 0.98, -1)):
        cara('P', CELOSIA, [P(xa - 1.15, zc, 5.4), P(xa + 1.15, zc, 5.4), P(xa + 1.15, zc, 6.8), P(xa - 1.15, zc, 6.8)], uvs=[(0, 0), (1.5, 0), (1.5, 1), (0, 1)], hacia=V((0, -d, 0)))
    torno('P', BASALTO, en(s * (MC + 2 * MA), ZC), [(0.8, 0.0), (0.76, HA + 0.6), (0.95, HA + 0.8), (0.6, HA + 1.5), (0.0, HA + 1.9)], lados=8, u_rep=3, v_m=3.2, tapas=(False, False))
# Los canecillos de la cornisa, el resalte del arco y la cúpula baja, que apenas asoma.
for zc, d in ((ZA0, 1), (ZA1, -1)):
    for k in range(25):
        cubo('EV', PIEDRA, P(-MC + 0.4 + k * (2 * MC - 0.8) / 24, zc + 0.14 * d, HC - 0.16), (0.2, 0.34, 0.3))
    aro = arco_apuntado(3.0, 5.0, 8.3, 9); aro2 = arco_apuntado(3.42, 5.0, 8.85, 9)
    for (a, b), (e, g) in zip(zip(aro, aro2), zip(aro[1:], aro2[1:])):
        cara('EV', PIEDRA, [P(a[0], zc + 0.1 * d, a[1]), P(e[0], zc + 0.1 * d, e[1]), P(g[0], zc + 0.1 * d, g[1]), P(b[0], zc + 0.1 * d, b[1])], hacia=V((0, -d, 0)))
torno('P', BASALTO, en(0.0, ZC), [(3.5, HC + 1.9), (3.4, HC + 2.2), (2.6, HC + 2.7), (1.3, HC + 3.0), (0.0, HC + 3.15)], lados=18, u_rep=6, v_m=3.2, tapas=(False, False))
# La inscripción sobre el arco, a bulto, y el escalón de la puerta.
cara('EP', SOMBRA, [P(-2.6, ZA0 + 0.03, 8.8), P(2.6, ZA0 + 0.03, 8.8), P(2.6, ZA0 + 0.03, 9.5), P(-2.6, ZA0 + 0.03, 9.5)], hacia=V((0, -1, 0)))
crecer(m_puerta, (0.0, ZA0), K_PUERTA)
print('PUERTA', (HC + 2.95) * K_PUERTA, 'm; luz del arco', 6 * K_PUERTA, 'm; espalda en', ZA0 - (ZA0 - ZA1) * K_PUERTA)

# ==================================================================================
# 4. LAS NAVES VARADAS Y LAS LANCHAS
# ==================================================================================
# Una nave orgánica varada con la boca abierta hacia el arco (hasta el 02/01/2027 eran dos
# cajas negras): los alienz nacen dentro y salen por la boca. La otra, más pequeña, llega.
nave_boca(0.0, Z_MAR - 0.3, 25.0, 15.0, 7.6, MAR_Y)
nave_boca(-25.0, Z_MAR - 20.0, 17.0, 9.0, 5.0, MAR_Y, rampa=False)

@vivo('flota')
def lancha (grupo, x, z, giro, largo=11.0):
    """La lancha de Elefanta: casco de madera de dos puntas, toldo corrido y su banderita."""
    c, s = math.cos(giro), math.sin(giro)
    g = lambda dx, dz, y: P(x + dx * c - dz * s, z + dx * s + dz * c, y)
    m = random.choice(CASCOS)
    a_, b = largo / 2, largo * 0.17
    borde = [(-a_, 0), (-a_ * 0.6, b), (a_ * 0.5, b), (a_, 0), (a_ * 0.5, -b), (-a_ * 0.6, -b)]
    centro = g(0, 0, MAR_Y)
    for i in range(6):
        (x0, z0), (x1, z1) = borde[i], borde[(i + 1) % 6]
        q = [g(x0 * 0.82, z0 * 0.7, MAR_Y - 0.2), g(x1 * 0.82, z1 * 0.7, MAR_Y - 0.2), g(x1, z1, MAR_Y + 1.1), g(x0, z0, MAR_Y + 1.1)]
        cara(grupo, m, q, hacia=H._girado((q[0] + q[2]) / 2 - centro))
    cara(grupo, MADERA, [g(px * 0.94, pz * 0.9, MAR_Y + 0.8) for px, pz in borde], hacia=ARRIBA)
    t = random.choice(TOLDO)
    cara(grupo, t, [g(-a_ * 0.55, -b * 0.9, MAR_Y + 3.0), g(a_ * 0.5, -b * 0.9, MAR_Y + 3.0), g(a_ * 0.5, b * 0.9, MAR_Y + 3.0), g(-a_ * 0.55, b * 0.9, MAR_Y + 3.0)], hacia=ARRIBA)
    for px in (-a_ * 0.55, a_ * 0.5):
        for pz in (-b * 0.9, b * 0.9):
            barra(grupo, BLANCO, g(px, pz, MAR_Y + 1.1), g(px, pz, MAR_Y + 3.0), 0.08)
for x, z, g in ((-37.0, -62.0, 1.5), (-38.5, -76.0, 1.7), (-47.0, -45.0, 0.55), (-60.0, -37.0, 0.5), (37.5, -63.0, 1.62), (38.0, -79.0, 1.5), (52.0, -47.0, -0.45), (66.0, -41.0, -0.2)):
    lancha('EV' if abs(x) < 45 else 'T', x, z, g)
for _ in range(64):
    x, z = random.uniform(-420.0, 620.0), random.uniform(-700.0, -110.0)
    if abs(x) < 16 and z > -130: continue
    lancha('T', x, z, random.uniform(0, 6.28), random.uniform(8.0, 15.0))
def carguero (x, z, giro, largo):
    """Los mercantes fondeados en la bahía."""
    q = local(x, z, giro, MAR_Y); a = largo / 2; m = random.choice(CASCOS[1:4])
    for s in (-1, 1):
        cara('T', m, [q(-a, 0, 0), q(a * 0.82, s * a * 0.13, 0), q(a * 0.86, s * a * 0.14, 7), q(-a, s * a * 0.14, 7)], hacia=q(0, s, 0) - q(0, 0, 0))
        cara('T', m, [q(a * 0.82, s * a * 0.13, 0), q(a * 0.96, 0, 0), q(a * 1.06, 0, 8.5), q(a * 0.86, s * a * 0.14, 7)], hacia=q(0.6, s, 0) - q(0, 0, 0))
    cara('T', m, [q(-a, -a * 0.14, 0), q(-a, a * 0.14, 0), q(-a, a * 0.14, 7), q(-a, -a * 0.14, 7)], hacia=q(-1, 0, 0) - q(0, 0, 0))
    cara('T', MADERA, [q(-a, -a * 0.14, 6.6), q(a * 0.86, -a * 0.14, 6.6), q(a * 1.04, 0, 7.8), q(a * 0.86, a * 0.14, 6.6), q(-a, a * 0.14, 6.6)], hacia=ARRIBA)
    pano('T', BLANCO, q, -a * 0.94, -a * 0.7, -a * 0.12, a * 0.12, 6.6, 20, 4, 3)
    for k in range(5): pano('T', random.choice(CASCOS), q, -a * 0.6 + k * a * 0.28, -a * 0.6 + k * a * 0.28 + a * 0.25, -a * 0.12, a * 0.12, 6.6, 6.6 + random.choice((5, 7.5, 10)), 4, 3)
for x, z, g, l in ((-620, -900, 0.3, 150), (240, -1150, -0.2, 190), (900, -700, 0.15, 170), (-1100, -500, 0.5, 160)): carguero(x, z, g, l)

comprobar_paso(('E', 'EP', 'P', 'EV'), z_lejos=-64.5)

# ==================================================================================
# 5. EL TAJ MAHAL PALACE, EL JARDÍN Y COLABA
# ==================================================================================
def cupula_roja (grupo, x, z, y, r, lados=14, farolillo=True):
    """La cúpula de tejas rojas del hotel: tambor blanco, gajos, linterna y aguja."""
    m = en(x, z, y)
    torno(grupo, BLANCO, m, [(r * 1.1, 0.0), (r * 1.1, r * 0.12), (r * 1.0, r * 0.14), (r * 1.0, r * 0.42), (r * 1.12, r * 0.46), (r * 1.12, r * 0.54)], lados=lados, tapas=(False, False))
    perfil = [(r, r * 0.54), (r * 1.05, r * 0.8), (r * 1.02, r * 1.1), (r * 0.86, r * 1.42), (r * 0.58, r * 1.68), (r * 0.26, r * 1.84), (r * 0.2, r * 1.9)]
    torno(grupo, ROJO_C, m, perfil, lados=lados * 2, tapas=(False, False))
    for k in range(lados // 2 if r < 5 else lados):                                   # los nervios
        an = 2 * math.pi * k / (lados // 2 if r < 5 else lados)
        for (r0, h0), (r1, h1) in zip(perfil[:-1], perfil[1:-1]):
            barra(grupo, BLANCO, m @ V((r0 * 1.01 * math.cos(an), r0 * 1.01 * math.sin(an), h0)), m @ V((r1 * 1.01 * math.cos(an), r1 * 1.01 * math.sin(an), h1)), r * 0.05)
    torno(grupo, BLANCO, m, [(r * 0.24, r * 1.86), (r * 0.2, r * 1.92), (r * 0.2, r * 2.3), (r * 0.28, r * 2.34), (r * 0.16, r * 2.5), (0.0, r * 2.66)], lados=8, tapas=(False, False))
    barra(grupo, BLANCO, m @ V((0, 0, r * 2.6)), m @ V((0, 0, r * 3.1)), r * 0.05)
TAJ_P = next([tuple(q) for q in e['p']] for e in DATOS['edificios'] if e.get('q') == 'Taj Mahal Palace')
A0, A1 = TAJ_P[15], TAJ_P[16]                                                          # los dos cabos de la fachada al mar
LF, GF = math.hypot(A1[0] - A0[0], A1[1] - A0[1]), math.atan2(-(A1[1] - A0[1]), A1[0] - A0[0])
HT = local(*A0, GF)
HP = 28.0                                                                              # seis plantas de 4,6 y el antepecho
print('TAJ fachada', round(LF, 1), 'm, giro', round(math.degrees(GF)))
pano('C', TAJ, HT, 0.0, LF, 0.0, 25.0, 0.0, HP, caras='fdti')
pano('C', TAJ, HT, LF - 27.0, LF, 25.0, 75.0, 0.0, HP - 2, caras='dti')
def hilada (q, a0, a1, b0, h, sale=0.35, alto=0.4, mat=BLANCO, lados=True):
    """Una imposta blanca a lo largo del frente, con la vuelta por los costados."""
    cajon('T', mat, q, a0 - (sale if lados else 0), a1 + (sale if lados else 0), b0 - sale, b0 + 0.3, h, h + alto)
for k, h in enumerate((4.5, 9.1, 18.3, 27.4)): hilada(HT, 0.0, LF, 0.0, h, 0.3 if k < 3 else 0.8, 0.35 if k < 3 else 0.9)
# Los cuerpos que avanzan, con su hastial; los cuatro torreones redondos y el pabellón del centro.
MED = LF / 2
def saliente (a, w, hasta, sale=1.6, pico=5.0):
    pano('C', TAJ, HT, a - w / 2, a + w / 2, -sale, 3.0, 0.0, hasta, caras='fdi')
    for h in (4.5, 9.1, 18.3): hilada(HT, a - w / 2, a + w / 2, -sale, h, 0.3, 0.35)
    hilada(HT, a - w / 2, a + w / 2, -sale, hasta - 0.5, 0.6, 0.7)
    dos_aguas('T', TEJA_T, HT, a - w / 2 - 0.5, a + w / 2 + 0.5, -sale - 0.5, 14.0, hasta + 0.2, pico, BLANCO)
    cara('T', SOMBRA, [HT(a + x, -sale - 0.54, hasta + 1.6 + y) for x, y in [(0.9 * math.cos(u), 0.9 * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 11)[:-1]]], hacia=HT(0, -1, 0) - HT(0, 0, 0))
for a in (13.0, 30.0, LF - 30.0, LF - 13.0): saliente(a, 8.4, HP + 2.5)
saliente(MED - 11.5, 7.0, HP + 1.0); saliente(MED + 11.5, 7.0, HP + 1.0)
saliente(MED, 15.0, HP + 7.0, 3.0, 7.5)
for a in np.arange(5.5, LF - 4.0, 3.72):                                               # los balcones de hierro y piedra, uno por vano
    if any(abs(a - c) < w / 2 + 1.2 for c, w in ((13.0, 8.4), (30.0, 8.4), (LF - 30.0, 8.4), (LF - 13.0, 8.4), (MED, 15.0), (MED - 11.5, 7.0), (MED + 11.5, 7.0))): continue
    for h in (9.4, 18.6): cajon('T', BLANCO, HT, a - 1.35, a + 1.35, -1.2, 0.2, h, h + 1.05)
def torreon (a, b, r, h, cup):
    m = M.Translation(HT(a, b, 0.0))
    torno('C', TAJ, m, [(r, 0.05), (r, h)], lados=14, u_rep=max(1, round(2 * math.pi * r / 3.6)) / 4, v_m=18.4, tapas=(False, True))
    for k in (4.5, 9.1, 18.3, 27.4, h - 0.5): torno('T', BLANCO, m, [(r, k), (r + 0.4, k + 0.1), (r + 0.4, k + 0.5), (r, k + 0.6)], lados=14, tapas=(False, False))
    c = HT(a, b, 0); cupula_roja('T', c.x, -c.y, h, cup, 12)
torreon(1.2, 1.2, 4.3, HP + 7.0, 4.1); torreon(LF - 1.2, 1.2, 4.3, HP + 7.0, 4.1)
torreon(MED - 20.5, 3.0, 2.5, HP + 5.0, 2.4); torreon(MED + 20.5, 3.0, 2.5, HP + 5.0, 2.4); torreon(LF - 2.0, 73.0, 3.6, HP + 4.0, 3.5)
# El tejado: faldones de teja alrededor de la azotea, y la gran cúpula sobre su tambor ochavado.
ala = [(HT(a, b, 0).x, -HT(a, b, 0).y) for a, b in ((0, 0), (LF, 0), (LF, 75), (LF - 27, 75), (LF - 27, 25), (0, 25))]
cubierta('T', TEJA_T, ala, HP + 0.3, 4700, alero=0.9, pend=0.75, tapa=AZOTEA)
mc = HT(MED, 14.0, 0); CX_, CZ_ = mc.x, -mc.y
torno('C', TAJ, en(CX_, CZ_), [(10.4, HP), (10.4, HP + 13.8)], lados=8, u_rep=4.5, v_m=18.4, tapas=(False, True))
torno('T', BLANCO, en(CX_, CZ_), [(10.4, HP + 13.0), (11.3, HP + 13.3), (11.3, HP + 14.2), (10.0, HP + 14.3)], lados=8, tapas=(False, True))
for k in range(8):
    an = 2 * math.pi * k / 8
    cupula_roja('T', CX_ + 10.9 * math.cos(an), CZ_ - 10.9 * math.sin(an), HP + 9.0, 1.15, 8)
cupula_roja('T', CX_, CZ_, HP + 14.0, 9.3, 16)
# La torre nueva (1973), en el ala que da a la plaza, con su zócalo y su remate de arcos.
pano('C', TAJ, HT, -28.0, 24.0, 27.5, 60.0, 0.0, 13.8, caras='fdti', techo=AZOTEA)
pano('C', TAJ, HT, -30.5, -8.0, 5.0, 27.5, 0.0, 9.2, caras='fdi', techo=AZOTEA)
pano('C', TAJ_T, HT, -25.0, 21.0, 33.0, 52.0, 13.8, 82.0, 3.8, 3.4)
pano('T', BLANCO, HT, -26.6, 22.6, 31.4, 53.6, 79.0, 82.5); pano('T', BLANCO, HT, -14.0, 10.0, 36.0, 49.0, 82.5, 88.0)
for a in np.arange(-24.0, 21.0, 3.83):
    for b in (32.8, 52.2): cubo('T', BLANCO, HT(a, b, 47.0), (0.45, 0.7, 64.0), GF)
# La calle del hotel, con sus palmeras, sus taxis y sus puestos.
for k in range(17):
    a = -8.0 + k * 7.6; c = HT(a, -8.2 if k % 2 else -15.6, 0)
    palma_rica('T', c.x, -c.y, 0.0, random.uniform(7.5, 10.5), random.uniform(0, 6.28), 0.9, 11, 0, 2.9)
for k in range(13):
    c = HT(2.0 + k * 8.4 + random.uniform(-1, 1), -10.4, 0); autos.sencillo('T', c.x, -c.y, GF + math.pi / 2, 0.0, NEGRO_T if k % 3 else None)

# --- Shivaji a caballo, en medio del jardín ---
def jinete (x, z, giro):
    q = local(x, z, giro); m4 = lambda a, b, h: M.Translation(q(a, b, h)) @ M.Rotation(giro, 4, 'Z')
    for k, (w, h0, h1) in enumerate(((4.2, 0.0, 0.5), (3.6, 0.5, 1.0), (2.5, 1.0, 5.0), (2.9, 5.0, 5.5))): cajon('EV', PIEDRA if k != 2 else SOMBRA, q, -w * 0.8, w * 0.8, -w * 0.5, w * 0.5, h0, h1)
    b0 = 5.5
    elipsoide('EV', BRONCE, m4(0, 0, b0 + 2.3), (1.5, 0.58, 0.66), 2); elipsoide('EV', BRONCE, m4(-1.0, 0, b0 + 2.35), (0.72, 0.62, 0.74), 2); elipsoide('EV', BRONCE, m4(0.95, 0, b0 + 2.4), (0.66, 0.54, 0.74), 2)
    for a, c, w in ((q(1.2, 0, b0 + 2.6), q(1.95, 0, b0 + 3.8), 0.55), (q(1.85, 0, b0 + 3.85), q(2.6, 0, b0 + 3.35), 0.34), (q(-1.6, 0, b0 + 2.6), q(-2.2, 0, b0 + 1.3), 0.24)): barra('EV', BRONCE, a, c, w)
    for a, s, a2, h2 in ((1.1, 0.3, 1.5, 0.0), (-1.1, 0.3, -1.3, 0.0), (-0.9, -0.3, -0.8, 0.0)): barra('EV', BRONCE, q(a, s, b0 + 2.0), q((a + a2) / 2 - 0.12, s, b0 + 1.0), 0.3); barra('EV', BRONCE, q((a + a2) / 2 - 0.12, s, b0 + 1.0), q(a2, s, b0 + h2), 0.2)
    barra('EV', BRONCE, q(1.1, -0.3, b0 + 2.0), q(1.95, -0.3, b0 + 1.8), 0.28); barra('EV', BRONCE, q(1.95, -0.3, b0 + 1.8), q(1.75, -0.3, b0 + 1.0), 0.2)
    elipsoide('EV', BRONCE, m4(0.05, 0, b0 + 3.5), (0.36, 0.46, 0.75), 2); elipsoide('EV', BRONCE, m4(0.1, 0, b0 + 4.5), (0.25, 0.24, 0.3), 2); torno('EV', BRONCE, M.Translation(q(0.08, 0, b0 + 4.65)), [(0.34, 0), (0.3, 0.16), (0.0, 0.5)], lados=8)
    for s in (-1, 1): barra('EV', BRONCE, q(0.1, s * 0.5, b0 + 3.0), q(0.45, s * 0.66, b0 + 1.9), 0.3)
    barra('EV', BRONCE, q(0.1, -0.45, b0 + 3.9), q(0.9, -0.6, b0 + 3.7), 0.18); barra('EV', BRONCE, q(0.05, 0.45, b0 + 3.9), q(0.5, 0.75, b0 + 4.3), 0.18); barra('EV', BRONCE, q(0.45, 0.75, b0 + 4.2), q(1.5, 0.8, b0 + 5.6), 0.07)
jinete(-2.0, 49.0, math.pi / 2)
JARDIN = next([tuple(q) for q in h] for h in DATOS['hierba'] if dentro_de([tuple(q) for q in h], -2.0, 45.0))
n_a = 0
while n_a < 46:                                                                        # la arboleda del jardín, dejando libre el eje
    x, z = random.uniform(-32, 33), random.uniform(24, 90)
    if not dentro_de(JARDIN, x, z) or abs(x + 2) < 7.5 or (z < 40 and abs(x) < 16): continue
    n_a += 1; r = random.random(); g = 'T'
    if r < 0.2: palma_rica(g, x, z, 0.0, random.uniform(6.5, 9.5), random.uniform(0, 6.28), 0.8, 11, 0, 2.8)
    else: copudo(g, x, z, 0.0, random.uniform(0.95, 1.4), 1, GULMOHAR if r < 0.4 else MANGO, ancho=1.2)

# --- Colaba, casa por casa ---
n_ed = 0
for e in DATOS['edificios']:
    p = [tuple(q) for q in e['p']]
    if e.get('q') == 'Taj Mahal Palace': continue
    cx, cz = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
    if not en_tierra(cx, cz) or (abs(cx) < 30 and cz < 90): continue
    if -35 < HT(0, 0, 0).x - cx + 75 and dentro_de([(x, z) for x, z in TAJ_P], cx, cz): continue
    lejos = math.hypot(cx, cz)
    club = bool(e.get('q')) and 'Mews' not in e['q']
    n = e['n'] or (4 if club else 2 if e['a'] < 90 else random.choice((3, 4, 4, 5, 5, 6)))
    y1 = n * 3.7 + 0.6
    mat = random.choice(FACHADAS)
    muros('T', mat, p, 0.0, y1, vano=3.4, planta=3.7, piso=lambda x, z: 0.04)
    if club or (random.random() < 0.34 and e['a'] < 1500): cubierta('T', TEJA_T if club else TEJA_C, p, y1, e['a'], alero=0.5, pend=1.1 if club else 0.55, bajo=BLANCO)
    else:
        cubierta('T', AZOTEA, p, y1, e['a'], alero=0.0, pend=0.02, tapa=AZOTEA)
        if lejos < 420 and e['a'] > 120:                                                # el depósito negro y la caseta de la azotea
            i = random.randrange(len(p)); q = (cx * 0.5 + p[i][0] * 0.5, cz * 0.5 + p[i][1] * 0.5)
            if dentro_de(p, *q): torno('T', NEGRO, en(*q, y1), [(1.1, 0.0), (1.1, 1.8), (0.5, 2.3)], lados=8); cubo('T', BLANCO, P(q[0] + 3, q[1], y1 + 1.3), (3.0, 2.6, 2.6))
    n_ed += 1
# Lo que el plano no trae: el resto de la península y las torres de Cuffe Parade y Nariman Point.
n_t = 0
for _ in range(1500):
    x, z = random.uniform(-1400, 1700), random.uniform(-700, 1500)
    if not en_tierra(x, z) or (-1010 < x < 1010 and math.hypot(x, z) < 1050): continue
    w, d = random.uniform(12, 24), random.uniform(12, 24)
    p = [(x, z), (x + w, z), (x + w, z + d), (x, z + d)]; h = random.choice((14, 18, 22, 26))
    muros('T', random.choice(FACHADAS), p, 0.0, h, vano=3.4, planta=3.7, piso=lambda a, b: 0.04); cara('T', AZOTEA, [P(*q, h) for q in p], hacia=ARRIBA, baldosa=8.0); n_ed += 1
for zona, cuantas in (((520, 1050, 420, 1000), 26), ((-350, 350, 900, 1250), 16)):
    k = 0
    for _ in range(4000):
        x, z = random.uniform(*zona[:2]), random.uniform(*zona[2:])
        if k >= cuantas or not en_tierra(x, z): continue
        h = random.uniform(70, 150); k += 1; n_t += 1
        torre('T', random.choice(FACHADAS[4:]), x, z, random.uniform(18, 26), random.uniform(18, 26), [(h * 0.86, 1.0), (h * 0.14, 0.7)], random.uniform(0, 1.5), techo=AZOTEA, redondo=random.choice((0.0, 0.0, 0.5)))
print('EDIFICIOS', n_ed, 'TORRES', n_t)
for cx, cz, radio, alto in ((-1500.0, -2300.0, 900.0, 130.0), (-300.0, -2700.0, 1000.0, 100.0), (1300.0, -2600.0, 900.0, 80.0)):   # Elefanta y la otra orilla de la bahía
    monte('T', MONTE_L, cx, cz, radio, alto, y0=MAR_Y, seg=20, anillos=5, pico=0.7)

cupula('CP', CIELO, 3300.0, 0.0, -60.0)

# ==================================================================================
# 6. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'P': ('luzS-pista', 'atlas', 'luzS'),
        'GN': ('luzG-cerca', 'planta', 'luzG'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'C': ('luzC', 'atlas', 'luzC'),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-bombay', ['P', 'GN', 'EV', 'EP']), ('lugar-bombay-ciudad', ['C', 'G', 'T', 'CP'])],
    # De día, la receta de Salónica: sol fuerte y algo dorado, cielo muy flojo.
    sol_hacia=SOL, sol_color=(1.0, 0.88, 0.7), sol_fuerza=7.5, cielo_fuerza=0.26, cielo_altura=42, cielo_giro=150,
    escala=0.62, satura=0.9, no_alumbran=('CP',), suaves=('monte-lejos', 'cupula-roja'), fundir=True)
