# Anchorage: la carretera de Seward, junto a la ensenada de Turnagain. REHECHA el 14/12/2026.
#   blender -b -P herramientas/blender/lugar_anchorage.py              (entero)
#   blender -b -P herramientas/blender/lugar_anchorage.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_anchorage.py -- --reusar  (retocar la luz)
#
# La del 10/10 era una carretera a regla entre dos tiras de grava. Isidro (14/12): «los
# mapas me gustan más así, detallados; haz lo mismo en otros mapas». Mismo sitio y misma
# hora (el SOL DE MEDIANOCHE); los alienz, EN NAVE. Ahora todo sigue UNA línea curva, la
# de la carretera (`L`), que de verdad va doblando cada cabo entre el agua y el monte:
#   · la calzada, agrietada por la helada, con rancheras y una autocaravana abandonadas;
#   · a la izquierda, el quitamiedos abollado, la escollera, el barro de la marea, los
#     hielos a la deriva y las belugas (el mirador de allí se llama Beluga Point);
#   · a la derecha, la vía con el tren del Alaska Railroad, el corte de roca, los abetos a
#     bosquetes, las manchas moradas de epilobio, una cascada y un alce;
#   · al fondo, y alrededor en la llegada, las montañas nevadas cayendo al agua.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import *

SOL = (-0.5, 0.27, 0.82)                 # el sol de medianoche: muy bajo, a la espalda y a la izquierda (sobre el agua)
iniciar('anchorage', 3626, eje=(0.0, -80.0), encendidas=0.0, reflejo=(0.3, 0.22, 0.14))

AGUA = -3.2
VIA, LADERA = 12.8, 17.0                 # el eje de la vía y donde empieza a subir el monte
BASE = (12.6, -44.0)
L = Linea([(-150, 620), (-70, 430), (-14, 290), (6, 180), (3, 90), (0, 30), (0, -10), (0, -56), (5, -96), (22, -142), (34, -196), (24, -262), (-14, -330), (-44, -410), (-30, -510), (30, -610), (110, -760), (160, -1000)])
def orilla (s):
    """Del eje de la carretera al agua, con sus cabos."""
    return 15.6 + 2.4 * vn(s / 9.0, 2.0) + 0.8 * math.sin(s / 3.1) + 26.0 * sm(70, 130, s) * max(0, math.sin(s / 61.0 + 1.2)) + 18.0 * sm(50, 120, -s) * max(0, math.sin(s / 54.0))
def perfil (x, z, s, o):
    """La altura del suelo a `o` metros del eje."""
    if o < -9.4:                                                                        # la escollera, hasta el barro y el agua
        k = min(1.6, (-o - 9.4) / max(1.0, orilla(s) - 9.4))
        return AGUA * k ** 0.85 + (0.7 * vn(x / 1.7, z / 1.7) - 0.35) * min(1, k * 2)
    if o < 9.2:
        return 0.0 if abs(o) < 7.6 else 0.10 * vn(x / 1.2, z / 1.4) - 0.06
    if o < LADERA:
        return (0.24 * sm(10.0, 10.9, o) * (1 - sm(14.7, 15.6, o)) - 0.35 * sm(15.4, 16.3, o) * (1 - sm(16.3, 17.0, o)) + 0.14 * vn(x / 1.3, z / 1.5))
    d = o - LADERA
    corte = (1.6 + 3.2 * vn(s / 11.0, 6.0)) * sm(0, 1.8, d)                             # el corte de roca al pie
    return corte + d * (0.34 + 0.34 * vn(s / 31.0, 9.0)) + 4.0 * (fbm(x / 17.0, z / 17.0) - 0.45) * sm(1, 9, d) + 9.0 * (vn(x / 46.0, z / 46.0) - 0.4) * sm(12, 40, d)
class Ensenada (Playa):
    def alto (self, x, z, b, a, s):
        return perfil(x, z, s, -a)
PL = Ensenada(L, orilla, AGUA)
def alto (x, z):
    return perfil(x, z, *L.so(x, z))

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -9.6, 9.6, -64.0, 12.0
PW, PH_ = 1024, 3072
def asfalto (Hh, W, kx, mx, mz, azar, largo=None):
    """La calzada: gravilla a la vista, la doble raya amarilla gastada, las del arcén y la grava que la come por los bordes."""
    a = tejar(foto('asphalt_02', 512, 0x85827c, 0.7), Hh, W)
    a = desgaste(a, 0.24)
    roda = np.exp(-((np.abs(np.abs(mx) - 3.6) - 0.85) / 0.42) ** 2)                     # la rodera, más oscura y pulida
    a *= (1 - 0.14 * roda)[..., None]
    gasta = np.clip((nube(Hh, W, max(6, Hh // 50), max(4, W // 40)) - 0.2) * 1.7, 0.12, 0.95)
    for x, an, color in ((-0.2, 0.06, (0.86, 0.62, 0.12)), (0.2, 0.06, (0.86, 0.62, 0.12)), (-6.8, 0.07, (0.86, 0.86, 0.82)), (6.8, 0.07, (0.86, 0.86, 0.82))):
        t = (np.clip((an - np.abs(mx - x)) * kx, 0, 1) * gasta)[..., None]
        a = a * (1 - t) + np.array(color, np.float32) * t
    grava = tejar(foto('gravel_stones', 512, 0xa0978a, 0.8), Hh, W)
    borde = np.clip((np.abs(mx) - 7.3 - 1.1 * (nube(Hh, W, max(8, Hh // 30), 12) - 0.5)) / 0.35, 0, 1)[..., None]
    return a * (1 - borde) + grava * borde
def tex_pista ():
    base = np.zeros((PH_, PW, 3), np.float32)
    q = Huellas(base, PX0, PX1, PZ0, PZ1)
    mx, mz = q.malla()
    a = asfalto(PH_, PW, q.kx, mx, mz, True)
    lisa = a.copy()
    q.a = a
    for x, z, w, h in ((-3.4, -9.0, 2.6, 4.2), (4.2, -24.0, 2.2, 3.0), (-5.0, -39.0, 2.4, 5.0), (2.6, -50.0, 3.0, 2.6)):      # parches, cada uno de su negro
        t = q.trozo(x, z, 4.5)
        r, u, v = t
        m = (np.clip((w / 2 - np.abs(u)) * 14, 0, 1) * np.clip((h / 2 - np.abs(v)) * 14, 0, 1))[..., None]
        a[r] = a[r] * (1 - 0.2 * m)
        borde = (np.clip(1 - np.abs(np.abs(u) - w / 2) / 0.05, 0, 1) * (np.abs(v) < h / 2) + np.clip(1 - np.abs(np.abs(v) - h / 2) / 0.05, 0, 1) * (np.abs(u) < w / 2))
        a[r] *= (1 - 0.45 * np.clip(borde, 0, 1))[..., None]
    for _ in range(26):                                                                # la helada: grietas de lado a lado y a lo largo, selladas con brea
        q.grieta(random.uniform(-7, 7), random.uniform(PZ0, PZ1), random.choice((1.57, -1.57, 0.2, 3.0)) + random.uniform(-0.5, 0.5), random.uniform(1.5, 7.0), random.uniform(0.3, 0.6), random.uniform(0.025, 0.045))
    for x, z, s_ in ((3.6, -4.0, 0.1), (3.8, -30.0, -0.12)):                             # frenazos
        for dx in (0.0, 1.5):
            for i in range(150):
                t = i / 150
                q.mancha(x - dx + s_ * 9 * t * t, z - 9 * t, 0.14, 0.82 + 0.12 * (1 - t))
    # Escarcha en la sombra de los bordes, agua de deshielo y la arenilla que echan en invierno.
    esc = np.clip((nube(PH_, PW, 30, 8) + 0.34 * np.clip((np.abs(mx) - 3.6) / 5.0, 0, 1) - 0.7) / 0.16, 0, 1) * (0.5 + 0.5 * nube(PH_, PW, 500, 130))
    a = q.a = a * (1 - 0.55 * esc[..., None]) + np.array((0.9, 0.92, 0.96), np.float32) * 0.55 * esc[..., None]
    for x, z, r_, f in ((-5.6, -19.0, 1.1, 1.0), (5.4, -44.0, 1.3, 0.8), (-2.2, -58.0, 0.8, 1.4), (5.9, 2.0, 0.9, 0.8)):
        q.tinta(x, z, r_, (0.5, 0.46, 0.46), 0.75, f); q.tinta(x + 0.1, z + 0.1, r_ * 0.7, (0.72, 0.6, 0.5), 0.5, f)
    for x, z, r_ in ((-4.2, -14.0, 1.4), (4.6, -34.0, 1.5), (-1.2, -52.0, 1.3)):
        q.quemado(x, z, r_)
    q.rastro(10, -6, 6)
    q.motas(2200, ((0.62, 0.58, 0.52), (0.36, 0.34, 0.32), (0.74, 0.7, 0.64), (0.5, 0.36, 0.2)))
    q.motas(260, ((0.46, 0.34, 0.16), (0.3, 0.34, 0.16)), 5.0, 9.4)                       # agujas y hojas
    t = np.clip(np.maximum((PZ0 + 9 - mz) / 8, (mz - (PZ1 - 7)) / 6) + (nube(PH_, PW, 60, 16) - 0.5) * 0.7, 0, 1)[..., None]
    return guardar('pista', np.clip(a * (1 - t) + lisa * t, 0, 1), 88)
def tex_calzada_larga ():
    """El resto de la carretera: u de lado a lado, v doce metros."""
    Hh, W = 512, 1024
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    a = asfalto(Hh, W, W / (PX1 - PX0), PX0 + xx / W * (PX1 - PX0), yy / Hh * 12.0, False)
    b = np.clip(np.minimum(np.arange(Hh), np.arange(Hh)[::-1]) / 60, 0, 1)[:, None, None]
    return guardar('calzada', np.clip(a * b + np.roll(a, Hh // 2, axis=0) * (1 - b), 0, 1), 86)

TX0, TX1, TZ0, TZ1 = -60.0, 190.0, -330.0, 120.0
def tex_tierra ():
    """El suelo en planta: la roca pizarrosa de la escollera y del corte, el barro gris de la marea,
    el balasto, y en la ladera hierba, musgo y las manchas moradas del epilobio."""
    W, Hh = 1024, 1792
    mx, mz = np.meshgrid(TX0 + np.arange(W) / W * (TX1 - TX0), TZ0 + np.arange(Hh) / Hh * (TZ1 - TZ0))
    zs = np.linspace(L.s0, L.s1, 2400)
    pl = np.array([L.C(s, 0) for s in zs])
    orden = np.argsort(pl[:, 1])
    eje = np.interp(mz[:, 0], pl[orden, 1], pl[orden, 0])[:, None]
    pend = np.gradient(eje[:, 0], mz[:, 0])[:, None]
    o = (mx - eje) / np.sqrt(1 + pend ** 2)                                              # metros al eje, de través
    roca = tejar(foto('rock_face_03', 256, 0x77736e, 1.0), Hh, W)
    barro = tejar(foto('brown_mud_dry', 256, 0x8b8378, 0.5), Hh, W)
    hierba = a_manchas(tejar(foto('leafy_grass', 128, 0x66753a, 0.9), Hh, W), tejar(foto('sparse_grass', 128, 0x8a8650, 0.9), Hh, W), 60, 34)
    grava = tejar(foto('gravel_stones', 128, 0x746c64, 0.9), Hh, W)
    n = lambda cy, cx: nube(Hh, W, cy, cx) * 0.6 + nube(Hh, W, cy * 3, cx * 3) * 0.4
    tb = (n(70, 40) - 0.5)
    m = np.clip((o - 16.6 - tb * 3) / 1.2, 0, 1)[..., None]
    a = grava * (1 - m) + roca * m
    m = np.clip((o - 19.8 - n(40, 22) * 7) / 1.6, 0, 1) * np.clip((0.72 - n(46, 26)) * 8, 0, 1)   # la roca asoma a trozos
    a = a * (1 - m[..., None]) + hierba * m[..., None]
    flor = np.clip((n(34, 20) - 0.6) * 9, 0, 1) * np.clip((nube(Hh, W, 600, 340) - 0.42) * 5, 0, 1) * np.clip((o - 19) / 3, 0, 1) * np.clip((80 - o) / 30, 0, 1)
    a = a * (1 - 0.8 * flor[..., None]) + np.array((0.66, 0.26, 0.5), np.float32) * 0.8 * flor[..., None]
    m = np.clip((-o - 9.2 - tb) / 0.8, 0, 1)[..., None]
    a = a * (1 - m) + roca * 0.92 * m
    m = np.clip((-o - 13.6 - tb * 4) / 1.4, 0, 1)[..., None]
    a = a * (1 - m) + barro * (0.86 + 0.2 * n(120, 60))[..., None] * m
    for lado in (VIA,):                                                                   # la caja de la vía, manchada de óxido
        d = np.abs(o - lado)
        a *= (1 - 0.22 * np.clip(1 - d / 1.4, 0, 1))[..., None]
    a *= (0.82 + 0.36 * n(20, 12))[..., None]
    return guardar('tierra', np.clip(a, 0, 1), 86)
def tex_vagon (nombre, base, raya):
    """El costado de un coche del Alaska Railroad: azul, la franja amarilla, las ventanas y la mugre del camino."""
    Hh, W = 128, 512
    a = lienzo(Hh, W, base) * (0.85 + 0.3 * nube(Hh, W, 5, 12))[..., None]
    a[66:84] = raya; a[86:88] = raya
    for c in range(40, 470, 38):
        a[22:52, c:c + 28] = np.array((0.1, 0.13, 0.16)) + np.linspace(0.34, 0.0, 30, dtype=np.float32)[:, None, None] * np.array((1.0, 0.7, 0.4))
        a[20:22, c - 2:c + 30] *= 0.6
    for c in (14, 486):
        a[18:116, c:c + 16] *= 0.6; a[24:50, c + 3:c + 13] = (0.14, 0.16, 0.2)
    a[0:3] *= 1.3; a[118:] *= 0.4
    yy = np.arange(Hh)[:, None] / Hh
    mugre = (np.clip(yy * 1.6 - 0.9 + 0.6 * nube(Hh, W, 8, 60), 0, 0.6))[..., None]
    a = a * (1 - mugre) + np.array((0.4, 0.34, 0.28), np.float32) * mugre
    return guardar(nombre, np.clip(a, 0, 1), 88)
H.LETRAS.update({
    'B': ['11110', '10001', '11110', '10001', '11110'], 'G': ['01111', '10000', '10011', '10001', '01111'], 'U': ['10001', '10001', '10001', '10001', '01110'],
    'P': ['11110', '10001', '11110', '10000', '10000'], 'O': ['01110', '10001', '10001', '10001', '01110'], 'T': ['11111', '00100', '00100', '00100', '00100'],
    'S': ['01111', '10000', '01110', '00001', '11110'], 'W': ['10001', '10001', '10101', '11011', '10001'], 'R': ['11110', '10001', '11110', '10010', '10001'],
    'D': ['11110', '10001', '10001', '10001', '11110'], 'K': ['10010', '10100', '11000', '10100', '10010'], 'C': ['01111', '10000', '10000', '10000', '01111'], 'H': ['10001', '10001', '11111', '10001', '10001'],
})
def tex_cartel (nombre, fondo, letra, lineas, W=256, Hh=128):
    a = lienzo(Hh, W, fondo) * (0.88 + 0.2 * nube(Hh, W, 6, 9))[..., None]
    for k in (4, Hh - 7):
        a[k:k + 3, 4:W - 4] = letra
    for k in (4, W - 7):
        a[4:Hh - 4, k:k + 3] = letra
    for texto, y, px in lineas:
        escribir(a, texto, (W - (len(texto) * 6 - 1) * px) // 2, y, px, letra)
    return guardar(nombre, np.clip(a, 0, 1), 90)

PISTA = material('pista', tex_pista(), rug=0.95)
CALZADA = material('calzada', tex_calzada_larga(), rug=0.95)
TIERRA = material('tierra', tex_tierra(), rug=1.0)
GRAVA = material('grava', de_polyhaven('sparse_grass', 512, 0x6a6e4e, 0.5), rug=1.0)
PENA = material('pena', de_polyhaven('rock_face_03', 512, 0x75716c, 0.9), rug=1.0)
MAR = material('agua-ensenada', tex_mar_vivo([(0.0, (0.5, 0.46, 0.42)), (0.03, (0.44, 0.43, 0.42)), (0.14, (0.35, 0.39, 0.42)), (0.5, (0.25, 0.32, 0.39)), (1.0, (0.18, 0.26, 0.35))], 0.18), rug=0.1)
VAGON = material('vagon', tex_vagon('vagon', (0.06, 0.16, 0.42), (0.92, 0.68, 0.1)), rug=0.5)
LOCO = material('loco', tex_vagon('loco', (0.9, 0.66, 0.1), (0.06, 0.14, 0.38)), rug=0.5)
CARTEL_V = material('cartel-verde', tex_cartel('cartel-verde', (0.04, 0.34, 0.18), (0.92, 0.94, 0.9), (('ALASKA', 26, 6), ('SEWARD', 74, 6))), rug=0.6)
CARTEL_M = material('cartel-marron', tex_cartel('cartel-marron', (0.4, 0.26, 0.14), (0.94, 0.9, 0.74), (('BELUGA', 26, 6), ('POINT', 74, 6))), rug=0.8)
# OJO: los colores lisos van en LINEAL.
ACERO = material('acero', color=(0.32, 0.33, 0.35), rug=0.4)
AZUL_T = material('azul-tren', color=(0.02, 0.07, 0.26), rug=0.5)
AMARILLO = material('amarillo', color=(0.8, 0.45, 0.03), rug=0.5)
TRAVIESA = material('traviesa', color=(0.1, 0.065, 0.045), rug=0.9)
VIDRIO = material('vidrio', color=(0.03, 0.04, 0.05), rug=0.2)
HIELO = material('hielo', color=(0.72, 0.8, 0.88), rug=0.5)
HIELO_A = material('hielo-azul', color=(0.3, 0.52, 0.66), rug=0.4)
BELUGA = material('beluga', color=(0.82, 0.85, 0.88), rug=0.4)
PELO = material('alce', color=(0.1, 0.055, 0.03), rug=1.0)
CUERNA = material('cuerna', color=(0.5, 0.38, 0.24), rug=0.9)
CASCADA = material('cascada', color=(0.82, 0.88, 0.94), rug=0.6)
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
ABETO = [material(f'abeto-{i}', color=c, rug=1.0) for i, c in enumerate([(0.025, 0.085, 0.045), (0.04, 0.11, 0.05), (0.06, 0.13, 0.05)])]
EPILOBIO = material('mata-flor-9', color=(0.5, 0.07, 0.3), rug=1.0)
ALISO = [material(f'arbol-{i}', color=c, rug=1.0) for i, c in enumerate([(0.1, 0.17, 0.035), (0.16, 0.2, 0.04), (0.26, 0.22, 0.04)])]
NIEVE_M = material('monte-nieve', color=(0.78, 0.76, 0.8), rug=1.0)                   # las cumbres, rosadas por el sol
ROCA_M = material('monte-roca', color=(0.2, 0.2, 0.26), rug=1.0)
FALDA_M = material('monte-falda', color=(0.07, 0.11, 0.07), rug=1.0)
CIELO = material('cielo', tex_cielo(
    [(0.0, (1.0, 0.8, 0.5)), (0.06, (0.98, 0.72, 0.5)), (0.2, (0.8, 0.68, 0.66)), (0.5, (0.46, 0.56, 0.78)), (1.0, (0.2, 0.32, 0.62))],
    (SOL[0], SOL[2]), 0.07, (0.9, 0.5, 0.14), ((1.0, 0.74, 0.5), (0.74, 0.64, 0.7)), cuanta_nube=0.3), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. LA CARRETERA, LA ORILLA Y LA LADERA
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-60, 90), (-200, 60))
rect('GN', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
uv_t = lambda x, z: (min(0.999, max(0.001, (x - TX0) / (TX1 - TX0))), min(0.999, max(0.001, 1 - (z - TZ0) / (TZ1 - TZ0))))
AN = PX1
for tramo in (list(np.arange(64.0, 400, 5.0)), list(np.arange(-12.0, -420, -5.0))[::-1]):
    L.cinta('GN', CALZADA, tramo, -AN, 0.0, AN, 0.0, uv=(0.0, 1.0, 12.0))
def franjas (os_, ss):
    antes = None
    for s in ss:
        s = float(s)
        fila = []
        for o in os_:
            x, z = L.C(s, o)
            if abs(o) == AN:
                x = math.copysign(AN, o) if -12 < s < 64 else x
            fila.append((P(x, z, 0.0 if abs(o) == AN else perfil(x, z, s, o)), uv_t(x, z)))
        if antes:
            for i in range(len(fila) - 1):
                q = [antes[i], antes[i + 1], fila[i + 1], fila[i]]
                cara('GN', TIERRA, [p for p, _ in q], uvs=[u for _, u in q], hacia=ARRIBA)
        antes = fila
ss = list(np.arange(-110, -20, 5.0)) + list(np.arange(-18, 130, 1.7)) + list(np.arange(132, 330, 5.0))
franjas([AN, 10.4, 11.0, 14.8, 15.6, 16.4, 17.2, 18.0, 19.2, 21.0, 23.5, 27, 32, 38, 46, 56, 70, 88, 112, 145], ss)
franjas([-AN, -10.2, -11.0, -12.0, -13.2, -14.6, -16.2, -18.2, -21.0, -25.0, -32.0, -42.0][::-1], ss)
suave('GN', TIERRA)
rect('CP', material('fondo-ensenada', color=(0.03, 0.055, 0.1), rug=0.1), -3200.0, 3200.0, -3200.0, 3200.0, AGUA - 0.5, 400.0)
xs = [-1500, -1000, -650, -430, -300, -210, -150, -110, -82, -62, -48, -38, -31, -26, -22, -18.5, -15, -11, -4, 8, 22, 40, 70, 120, 200]
zs = [-1500, -1150, -900, -720, -600, -500, -420, -350, -300, -255, -215, -182, -155, -132, -112, -96, -82, -70, -58, -46, -34, -22, -10, 4, 20, 40, 64, 92, 130, 180, 240, 310, 400, 520, 700, 1000, 1500]
PL.mar('EP', MAR, xs, zs, 260.0)
PL.rompiente('RO', list(np.arange(-100, -14, 4.0)) + list(np.arange(-12, 100, 1.8)) + list(np.arange(104, 300, 5.0)))

# --- la escollera, el barro y los hielos ------------------------------------------------
for _ in range(230):
    s = random.uniform(-26, 120); o = -random.uniform(10.2, 17.5)
    x, z = L.C(s, o)
    r = random.choice((0.35, 0.5, 0.7, 1.0, 1.35)) * random.uniform(0.8, 1.2)
    if x + r > -9.9 and -64 < z < 8:
        continue
    roca('EV', PENA, x, z, perfil(x, z, s, o) + r * 0.1, r, 0.75, 3.0)
hielos = marca()
for _ in range(46):                                                                     # hielos: placas de borde roto, con el canto azul, y algún témpano
    s = random.uniform(-40, 210); o = -(orilla(s) + random.uniform(2.5, 10 + 60 * random.random() ** 2))
    x, z = L.C(s, o)
    r, n, g0 = random.uniform(0.7, 3.2), random.randint(6, 9), random.random() * 6.28
    g = 'EV' if s < 110 and o > -50 else 'T'
    p = [(x + r * q * math.cos(g0 + 2 * math.pi * i / n), z + r * q * 0.8 * math.sin(g0 + 2 * math.pi * i / n)) for i, q in enumerate(random.uniform(0.65, 1.0) for _ in range(n))]
    h = random.uniform(0.15, 0.4)
    cara(g, HIELO, [P(a, b, AGUA + h) for a, b in p], hacia=ARRIBA)
    for i in range(n):
        (a, b), (c, d) = p[i], p[(i + 1) % n]
        cara(g, HIELO_A, [P(a, b, AGUA - 0.1), P(c, d, AGUA - 0.1), P(c, d, AGUA + h), P(a, b, AGUA + h)], hacia=V(((a + c) / 2 - x, -((b + d) / 2 - z), 0)))
    if random.random() < 0.4:
        roca(g, HIELO, x, z, AGUA + h + 0.2, r * 0.45, 0.9)
for _ in range(240):
    s = random.uniform(-400, 480); x, z = L.C(s, -(orilla(s) + 40 + 400 * random.random()))
    r, n, g0 = random.uniform(1.0, 5.5), random.randint(5, 8), random.random() * 6.28
    cara('T', HIELO, [P(x + r * random.uniform(0.6, 1.0) * math.cos(g0 + 2 * math.pi * i / n), z + r * random.uniform(0.6, 1.0) * math.sin(g0 + 2 * math.pi * i / n), AGUA + 0.14) for i in range(n)], hacia=ARRIBA)
marcar_movida(hielos, 'cuelga')                                                         # van y vienen con la marea: subiendo y bajando se hundirían
def beluga (x, z, giro, tam=1.0):
    m4 = en(x, z, AGUA - 0.12, giro, (0.22, 0))
    elipsoide('EV', BELUGA, m4, (0.62 * tam, 2.1 * tam, 0.55 * tam), 2)
    elipsoide('EV', BELUGA, m4 @ M.Translation(V((0, 1.75 * tam, 0.1 * tam))), (0.42 * tam, 0.5 * tam, 0.4 * tam), 2)
for x, z, g in ((-21.5, -33.0, 0.4), (-24.0, -37.5, 0.6), (-20.5, -56.0, 0.2), (-27.0, -60.0, 0.5), (-23.0, -14.0, 0.5), (-44.0, -40.0, 1.0)):
    beluga(x, z, g, random.uniform(0.8, 1.15))

# --- el quitamiedos, abollado y con un hueco por donde se salió alguien -----------------
hueco = lambda s: 24.5 < s < 30.5
antes = None
for s in np.arange(-26, 118, 1.9):
    s = float(s)
    if hueco(s):
        antes = None
        continue
    golpe = 0.35 * max(0, vn(s / 2.6, 11.0) - 0.62) * 3 + (0.5 if 22.0 < s < 24.5 or 30.5 < s < 33 else 0)
    x, z = L.C(s, -9.05 - golpe)
    barra('EV', mt('v-madera'), P(x - 0.1, z, -0.3), P(x - 0.1 - golpe * 0.3, z, 0.78), 0.17)
    f = [P(x + 0.07, z, 0.36), P(x + 0.13, z, 0.5), P(x + 0.05, z, 0.56), P(x + 0.13, z, 0.64), P(x + 0.07, z, 0.8)]
    if antes:
        for i in range(4):
            for sg in (1, -1):
                cara('EV', ACERO if vn(s / 3, 5) < 0.66 else mt('v-barro'), [antes[i], f[i], f[i + 1], antes[i + 1]], hacia=V((sg, 0, 0)))
    antes = f
for s in list(np.arange(2, 110, 14.0)):                                                 # los palos de la nieve, rojos, uno por uno torcidos
    x, z = L.C(s + random.uniform(-2, 2), -8.7)
    barra('EV', mt('v-tela-5'), P(x, z, 0), P(x + random.uniform(-0.2, 0.05), z, 1.7), 0.07)

# ==================================================================================
# 3. LA VÍA, EL TREN Y LO QUE HAY EN EL ARCÉN
# ==================================================================================
for dx in (-0.72, 0.72):
    pr = None
    for s in list(np.arange(-40, 130, 4.0)) + list(np.arange(134, 330, 9.0)):
        p = P(*L.C(float(s), VIA + dx), 0.42)
        if pr:
            barra('EV' if s < 130 else 'T', ACERO, pr, p, 0.12)
        pr = p
s = -24.0
while s < 112:
    x, z = L.C(s, VIA)
    if math.hypot(x - BASE[0], z - BASE[1]) > 5.0:
        cubo('EV', TRAVIESA, P(x, z, 0.3), (2.5 + random.uniform(-0.1, 0.15), 0.26, 0.16), L.rumbo(s) + random.uniform(-0.04, 0.04))
    s += 0.82
def vagon (s0, largo, loco=False, vuelco=0.0, fuera=0.0):
    sc = s0 + largo / 2
    m4 = L.en(sc, VIA + fuera, 0.42, 0.0, ) @ M.Rotation(vuelco, 4, 'Y')
    g = L.rumbo(sc)
    q = lambda a, b, c: m4 @ V((a, b, c))
    r3 = m4.to_3x3()
    H2, W = largo / 2, 1.5
    mat = LOCO if loco else VAGON
    sec = [(W, 0.75), (W, 3.3), (W * 0.82, 3.85), (0, 4.05), (-W * 0.82, 3.85), (-W, 3.3), (-W, 0.75)]
    for sg in (-1, 1):
        cara('P', mat, [q(sg * W, -H2, 0.75), q(sg * W, H2, 0.75), q(sg * W, H2, 3.3), q(sg * W, -H2, 3.3)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=r3 @ V((sg, 0, 0)))
        cara('EV', AZUL_T if not loco else AMARILLO, [q(a, sg * H2, c) for a, c in sec], hacia=r3 @ V((0, sg, 0)))
    for (a0, c0), (a1, c1) in zip(sec[1:5], sec[2:6]):
        cara('EV', ACERO if not loco else AZUL_T, [q(a0, -H2, c0), q(a0, H2, c0), q(a1, H2, c1), q(a1, -H2, c1)], hacia=r3 @ V((a0 + a1, 0, 3)))
    for b in (-H2 + 2.4, H2 - 2.4):
        cubo('EV', mt('v-hueco'), q(0, b, 0.45), (2.2, 3.0, 0.5), g)
        for b2 in (-0.9, 0.9):
            for sg in (-1, 1):
                torno('EV', mt('v-gris'), m4 @ M.Translation(V((sg * 1.02, b + b2, 0.3))) @ M.Rotation(math.pi / 2, 4, 'Y'), [(0.42, -0.07), (0.42, 0.07)], lados=9)
    if loco:                                                                              # el morro, hacia la cámara
        cubo('EV', VIDRIO, q(0, -H2 - 0.03, 3.0), (2.3, 0.08, 0.6), g)
        cubo('EV', AZUL_T, q(0, -H2 - 0.5, 1.5), (2.1, 1.0, 1.5), g)
        cubo('EV', AMARILLO, q(0, -H2 - 0.9, 0.5), (2.9, 0.5, 0.7), g)
        for sg in (-1, 1):
            elipsoide('EP', mt('v-blanco'), M.Translation(q(sg * 0.5, -H2 - 1.04, 1.9)), (0.17, 0.08, 0.17))
    else:
        for b in np.arange(-H2 + 3, H2 - 2, 4.5):
            cubo('EV', mt('v-gris'), q(0, b, 4.15), (1.1, 1.7, 0.3), g)
vagon(55.5, 17.0, True)
for s0 in (73.6, 94.6, 115.6, 136.6, 157.6):
    vagon(s0, 20.0)
def alce (x, z, giro, y):
    m4 = en(x, z, y, giro)
    q = lambda a, b, c: m4 @ V((a, b, c))
    elipsoide('EV', PELO, m4 @ M.Translation(V((0, 0, 1.75))), (0.42, 1.15, 0.52), 2)
    elipsoide('EV', PELO, m4 @ M.Translation(V((0, 0.8, 2.05))), (0.36, 0.55, 0.5), 2)
    barra('EV', PELO, q(0, 1.1, 2.1), q(0, 1.75, 2.35), 0.42)
    elipsoide('EV', PELO, m4 @ M.Translation(V((0, 2.15, 2.2))) @ M.Rotation(-0.45, 4, 'X'), (0.18, 0.52, 0.2), 2)
    elipsoide('EV', PELO, m4 @ M.Translation(V((0, 1.95, 1.85))), (0.06, 0.1, 0.2))
    for sx in (-0.24, 0.24):
        for b, pa in ((0.85, 0.12), (-0.85, -0.14)):
            barra('EV', PELO, q(sx, b, 1.5), q(sx, b + pa, 0.75), 0.2); barra('EV', CUERNA, q(sx, b + pa, 0.75), q(sx, b, 0.0), 0.11)
        sg = 1 if sx > 0 else -1
        barra('EV', CUERNA, q(sg * 0.1, 1.95, 2.45), q(sg * 0.45, 1.9, 2.65), 0.08)
        cont = [(0.4, 2.55), (1.15, 2.6), (1.35, 3.05), (1.1, 2.95), (1.1, 3.3), (0.88, 3.05), (0.8, 3.3), (0.66, 3.0), (0.5, 3.1)]
        for nn in (1, -1):
            cara('EV', CUERNA, [q(sg * a, 1.9, c) for a, c in cont], hacia=m4.to_3x3() @ V((0, nn, 0)))
XA, ZA = L.C(38.0, 23.5)
alce(XA, ZA, 1.9, alto(XA, ZA) - 0.05)
# El mirador de Beluga Point y el cartel de la carretera.
def panel (s, o, mat, an, al, pie, giro, tejadillo=False):
    x, z = L.C(s, o); y = alto(x, z)
    m4 = en(x, z, y, giro)
    q = lambda a, b, c: m4 @ V((a, b, c))
    for sx in (-an * 0.42, an * 0.42):
        barra('EV', mt('v-madera') if tejadillo else ACERO, q(sx, 0.08, -0.4), q(sx, 0.08, pie + al + (0.4 if tejadillo else 0)), 0.14)
    cara('P', mat, [q(-an / 2, 0, pie), q(an / 2, 0, pie), q(an / 2, 0, pie + al), q(-an / 2, 0, pie + al)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=m4.to_3x3() @ V((0, -1, 0)))
    cubo('EV', ACERO if not tejadillo else mt('v-madera'), q(0, 0.05, pie + al / 2), (an, 0.05, al), giro)
    if tejadillo:
        for sg in (-1, 1):
            cara('EV', mt('v-madera'), [q(-an * 0.62, 0.05, pie + al + 0.75), q(an * 0.62, 0.05, pie + al + 0.75), q(an * 0.62, 0.05 + sg * 0.65, pie + al + 0.35), q(-an * 0.62, 0.05 + sg * 0.65, pie + al + 0.35)], hacia=V((0, 0, 1)))
panel(35.0, 9.9, CARTEL_M, 2.1, 1.05, 1.0, 0.35, True)
panel(54.5, 10.0, CARTEL_V, 2.6, 1.3, 1.9, 0.2)
banco('EV', 9.9, -31.0, 0.2); torno('EV', mt('v-tela-4'), en(9.9, -28.6), [(0.3, 0), (0.33, 0.8), (0.26, 0.95)], lados=9, tapas=(False, True))
# Los que se quedaron: una autocaravana, dos rancheras y lo que llevaban.
def autocaravana (x, z, giro, y=0.0):
    m4 = en(x, z, y, giro); q = lambda a, b, c: m4 @ V((a, b, c)); r3 = m4.to_3x3()
    b0, b1, W = -3.4, 1.9, 1.15
    cubo('EV', mt('v-blanco'), q(0, (b0 + b1) / 2, 1.75), (2 * W, b1 - b0, 2.3), giro)
    cubo('EV', mt('v-blanco'), q(0, 2.5, 2.55), (2 * W, 1.5, 0.75), giro)                   # la cama sobre la cabina
    cubo('EV', mt('v-blanco'), q(0, 2.75, 1.0), (1.9, 1.9, 1.0), giro)
    cubo('EV', VIDRIO, q(0, 2.6, 1.75), (1.86, 1.1, 0.75), giro)
    for sg in (-1, 1):
        for c, al, mat in ((1.25, 0.22, mt('v-tela-0')), (1.0, 0.1, mt('v-tela-3'))):
            cubo('EV', mat, q(sg * W, (b0 + b1) / 2, c), (0.04, b1 - b0, al), giro)
        for b in (-2.3, -0.4):
            cubo('EV', VIDRIO, q(sg * W, b, 2.1), (0.05, 1.1, 0.6), giro)
        for b in (-2.2, 2.8):
            torno('EV', mt('v-hueco'), m4 @ M.Translation(V((sg * 1.0, b, 0.4))) @ M.Rotation(math.pi / 2, 4, 'Y'), [(0.4, -0.12), (0.4, 0.12)], lados=10)
    cubo('EV', mt('v-gris'), q(0, -1.0, 2.98), (0.9, 0.9, 0.2), giro)
    for k in range(6):
        barra('EV', ACERO, q(W - 0.25, b0 - 0.06, 0.9 + 0.35 * k), q(W - 0.75, b0 - 0.06, 0.9 + 0.35 * k), 0.04)
x, z = L.C(72, 6.6); autocaravana(x, z, 0.5)
x, z = L.C(27.6, -12.6); coche_vivo('EV', x, z, 1.25, perfil(x, z, 27.6, -12.6) + 0.5, mt('v-tela-5'), VIDRIO, vuelco=(-0.55, 0.0))      # el que se salió
coche_vivo('EV', 9.3, -19.2, 0.12, 0.0, mt('v-tela-1'), VIDRIO)
x, z = L.C(79, -5.6); coche_vivo('EV', x, z, 0.4, 0.0, quemado=True)
x, z = L.C(90, 4.2); coche_vivo('EV', x, z, -0.2, 0.0, mt('v-tela-2'), VIDRIO, furgon=True)
cajas('EV', 10.1, -22.6, 0.05, 4); bidon('EV', 9.7, -24.4, 0.0, mt('v-tela-5'), True); bidon('EV', 10.3, -25.0, 0.0, mt('v-tela-1'))
sacos('EV', -8.7, 1.5, 0.3); sacos('EV', 8.9, 2.2, -0.35)
# El ruedo de la base alien: un paso a nivel de tablones, sobre la vía.
TABLONES = material('tablones', de_polyhaven('plywood', 256, 0x7a5a3c, 0.9), rug=0.95)
torno('P', TABLONES, en(BASE[0], BASE[1]), [(5.1, -0.1), (5.1, 0.5), (4.85, 0.54)], lados=28, u_rep=10, v_m=1.5, tapas=(False, True))
for i in range(28):
    a0, a1 = 2 * math.pi * i / 28, 2 * math.pi * (i + 1) / 28
    cara('EP', VERDE, [P(BASE[0] + r * math.cos(a_), BASE[1] + r * math.sin(a_), 0.57) for r, a_ in ((4.6, a0), (4.6, a1), (4.4, a1), (4.4, a0))], hacia=ARRIBA)
for i in range(9):
    an = random.uniform(-1.5, 1.5)
    x, z = BASE[0] + 4.9 * math.cos(an), BASE[1] + 4.9 * math.sin(an)
    pr = P(x, z, 0.6)
    for k in range(4):
        x += 0.7 * math.cos(an) + random.uniform(-0.3, 0.3); z += 0.7 * math.sin(an) + random.uniform(-0.3, 0.3)
        p = P(x, z, max(alto(x, z) + 0.05, 0.5 - 0.2 * k))
        barra('EV', RESINA, pr, p, 0.34 - 0.07 * k); pr = p

# ==================================================================================
# 4. LA LADERA: ROCA, CASCADA, ABETOS Y FLORES
# ==================================================================================
for _ in range(120):
    s = random.uniform(-25, 125); o = LADERA + random.choice((0.0, 0.6, 1.4, 4.0, 9.0, 16.0)) + random.uniform(-0.5, 1.5)
    x, z = L.C(s, o)
    r = random.uniform(0.4, 1.5)
    roca('EV', PENA, x, z, alto(x, z) + r * 0.1, r, 0.8, 3.0)
SC = 62.0                                                                               # la cascada, que de verdad las hay a pie de carretera
for k in range(5):
    pr = None
    d0 = random.uniform(-1.0, 1.0)
    for o in np.arange(46, 15.5, -2.0):
        x, z = L.C(SC + d0 + 1.3 * math.sin(o / 5.0) + 0.3 * math.sin(o * 1.7 + k), float(o)); y = alto(x, z) + 0.35
        w = 0.22 + 0.25 * vn(o, k)
        f = [P(x, z - w, y), P(x, z + w, y)]
        if pr:
            cara('EV', CASCADA, [pr[0], pr[1], f[1], f[0]], hacia=ARRIBA + V((-1, 0, 0)))
        pr = f
def cabe (x, z, s, r=0.0):
    return abs(s - SC - 1.3 * math.sin(L.so(x, z)[1] / 5.0)) > 2.6 + r and math.hypot(x - XA, z - ZA) > 3.6 + r and math.hypot(x - BASE[0], z - BASE[1]) > 7.5
n = 0
while n < 150:
    s = random.uniform(-30, 128); o = LADERA + 2.2 + 50 * random.random() ** 1.5
    x, z = L.C(s, o)
    if vn(x / 7.5 + 2, z / 7.5) < 0.44 or not cabe(x, z, s, 0.6):
        n += 0.2; continue
    tam = random.uniform(0.55, 1.35) * (0.75 if o < 22 else 1)
    if random.random() < 0.82:
        abeto_rico('EV', x, z, alto(x, z) - 0.2, tam, ABETO, lados=9 if o < 34 else 7)
    else:
        copudo('EV', x, z, alto(x, z) - 0.2, tam * 0.7, 2 if o < 26 else 1, ALISO)
    n += 1
for _ in range(300):
    s = random.uniform(-22, 118); o = random.choice((random.uniform(9.9, 10.8), random.uniform(15.4, 19), random.uniform(17, 34), random.uniform(17, 34)))
    x, z = L.C(s, o)
    if vn(x / 4.0 + 7, z / 4.0) < 0.46 or not cabe(x, z, s):
        continue
    y, que = alto(x, z), random.random()
    if que < 0.42:                                                                        # epilobio: espigas moradas
        for _ in range(random.randint(4, 8)):
            a, b, h = x + random.uniform(-0.6, 0.6), z + random.uniform(-0.6, 0.6), random.uniform(0.7, 1.4)
            barra('EV', mt('mata-2'), P(a, b, y - 0.1), P(a + 0.05, b, y + h * 0.6), 0.05)
            d = random.random() * 3.1
            for g in (d, d + 1.57):
                u = V((math.cos(g), math.sin(g), 0)) * 0.13
                c = P(a + 0.05, b, y)
                for sg in (1, -1):
                    cara('EV', EPILOBIO, [c + u + V((0, 0, h * 0.5)), c - u + V((0, 0, h * 0.5)), c + V((0.03, 0, h * 1.15))], hacia=V((-u.y, u.x, 0.02)) * sg)
    elif que < 0.7:
        barron('EV', x, z, y, random.uniform(0.5, 0.9), 9)
    else:
        mata('EV', x, z, y, random.uniform(0.4, 0.9), None, 1)

comprobar_paso(('EP', 'P', 'EV', 'GN', 'RO'))

# ==================================================================================
# 5. LAS MONTAÑAS (lo que se ve al fondo y en la llegada)
# ==================================================================================
n = 0
while n < 620:
    s = random.uniform(-260, 420); o = LADERA + 4 + 130 * random.random() ** 1.2
    if -30 < s < 128 and o < 60:
        continue
    x, z = L.C(s, o)
    if vn(x / 19.0 + 2, z / 19.0) < 0.4:
        n += 0.2; continue
    s2, o2 = L.so(x, z)
    if o2 > LADERA + 2:
        abeto_rico('T', x, z, perfil(x, z, s2, o2) - 0.3, random.uniform(0.8, 1.6), ABETO, lados=5, capas=4)
    n += 1
def montana (cx, cz, radio, alto_, y0=0.0):
    """Una montaña de Alaska: la falda de bosque, la roca y la cumbre nevada, una dentro de otra."""
    monte('T', FALDA_M, cx, cz, radio, alto_ * 0.42, y0=y0, seg=16, anillos=4, pico=0.8)
    monte('T', ROCA_M, cx, cz, radio * 0.95, alto_ * 0.7, y0=y0, seg=14, anillos=5, pico=1.25)
    monte('T', NIEVE_M, cx, cz, radio * 0.8, alto_ * 0.86, y0=y0 + alto_ * 0.14, seg=14, anillos=6, pico=1.55)
for cx, cz, radio, alto_ in ((400.0, -240.0, 270.0, 250.0), (360.0, 80.0, 240.0, 210.0), (470.0, -640.0, 330.0, 330.0), (420.0, 420.0, 300.0, 260.0), (420.0, -1060.0, 360.0, 300.0),
                             (-900.0, -500.0, 420.0, 360.0), (-1100.0, 200.0, 460.0, 320.0), (-700.0, -1200.0, 520.0, 420.0), (-1300.0, -1100.0, 500.0, 380.0), (-800.0, 900.0, 480.0, 300.0),
                             (-260.0, -1700.0, 600.0, 460.0), (900.0, -1300.0, 560.0, 400.0)):
    montana(cx, cz, radio, alto_, y0=AGUA if cx < 0 else 0.0)
LEJOS = 140.0                                                                            # el llano de detrás de la ladera, bajo los montes
for x0, x1, z0, z1 in ((LEJOS, 1500, -1500, 1500), (30, LEJOS, 250, 1500), (90, LEJOS, -1500, -300)):
    suelo('G2', GRAVA, x0, x1, z0, z1, -1.0, 9.0)
cupula('CP', CIELO, 3300.0, 0.0, -80.0)

# ==================================================================================
# 6. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'GN': ('luzG-suelo', 'planta', 'luzG'),
        'G2': ('luzH-llano', 'planta', 'luzH'),
        'P': ('luzA', 'atlas', 'luzA'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'RO': ('planoR', 'plano', None),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-anchorage', ['GN', 'P', 'EV', 'EP', 'RO']), ('lugar-anchorage-ciudad', ['G2', 'T', 'CP'])],
    # El sol de medianoche: rasante y dorado, como un atardecer que no acaba.
    sol_hacia=SOL, sol_color=(1.0, 0.7, 0.42), sol_fuerza=7.2, sol_ancho=2.4, cielo_fuerza=0.26, cielo_altura=6, cielo_giro=200,
    escala=0.86, satura=0.95, no_alumbran=('CP', 'RO'), suaves=('monte-nieve', 'monte-roca', 'monte-falda', 'beluga', 'alce'), fundir=True)
