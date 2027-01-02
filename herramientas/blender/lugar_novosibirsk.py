# Novosibirsk: encima del puente de Bugrinski, hecho en Blender (10/10/2026; el puente, 02/01/2027).
#   blender -b -P herramientas/blender/lugar_novosibirsk.py              (entero)
#   blender -b -P herramientas/blender/lugar_novosibirsk.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_novosibirsk.py -- --reusar  (retocar la luz)
#
# Del 10/10 al 02/01 se jugó ABAJO, en el río helado. Isidro: «el combate era mejor en el puente», y
# al puente vuelve, con la ciudad de verdad (datos/novosibirsk.mjs → novosibirsk.json y -mascara.webp).
# Se mira a la orilla izquierda (rumbo 237) al AMANECER de enero: el sol sale a la izquierda y por
# detrás, y enfrente, sobre los bloques, el cielo se queda rosa por arriba y azul por abajo.
#   · el tablero nevado, de ±9,8 (el de verdad es más ancho: así se le ven los bordes jugando), a 18 m
#     sobre el hielo: cinco carriles, la barrera, la acera con su cordón de nieve, el pretil y las farolas;
#   · el arco rojo salta el canal de z = -52 a -432: dos costillas de 70 m que nacen a los dos lados
#     del campo y se inclinan hasta tocarse arriba, con sus crucetas y su red de péndolas;
#   · los alienz SUBEN DEL RÍO: un tronco de resina sale del hielo roto y revienta el tablero (rampa de
#     ±7,6 entre z = -64 y -78, 3,6 m de hondo; `hueco` y `entrada` de la misión, los de siempre);
#   · la base, en un nido colgado por fuera del pretil izquierdo;
#   · abajo, el Obi helado pintado en METROS (`nieve_np`: no hay baldosa que se repita), el pueblo de
#     los pescadores, la feria del hielo con la cruz de la Epifanía, las islas con su bosque de
#     escarcha y las dos orillas casa por casa. Todo eso se hace a ras de cero y se baja de golpe.

import os, sys, math, random, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
import autos
from vida import Plano, Huellas, vn, vn_np, fbm, coche_vivo, sacos, tejar, a_manchas, abeto_rico, fleco, mt_nave
from plano_real import a_las_lineas, terreno_plano, lados_de, rotulo
from mathutils.geometry import tessellate_polygon
AQUI = os.path.dirname(os.path.abspath(__file__)); DATOS = json.load(open(os.path.join(AQUI, 'datos', 'novosibirsk.json'), encoding='utf8'))

SOL = (-0.80, 0.36, 0.48)                 # sale a la izquierda y por detrás, como allí en enero
H.HOJA_POR_CARA = True; H.HOJA_CONTRASTE = 0.4
iniciar('novosibirsk', 1893, eje=(0.0, -60.0), encendidas=0.3, reflejo=(0.05, 0.08, 0.14))
ARRIBA = V((0, 0, 1))
M9 = 9.8                                  # medio tablero
ZANJA, Z_BOCA, Z_PIE, HONDO = 7.6, -64.0, -78.0, 3.6
Z_TUNEL = Z_PIE - 12.0
BASE = (-12.6, -44.0)
Y_HIELO = -18.0
Z_A0, Z_A1 = -52.0, -432.0                # los pies del arco
CAMARAS = [(-372, 262, 10, -262), (-230, 235, 4, -235), (-40, 128, 2, -150), (5, 78, 0, -64), (-3, 43, 0, -40)]   # las paradas del vuelo (NOVOSIBIRSK_PLANOS)
def seve (x, z, m=16.0): return any((lambda u, v: (u[0] * v[0] + u[1] * v[1]) > math.cos(math.radians(m)) * math.hypot(*u) * math.hypot(*v))((x - a, z - b), (c - a, d - b)) for a, b, c, d in CAMARAS)
CAM3 = [P(a, b, 62) for a, b, *_ in CAMARAS]
cerca_de = lambda x, z: min(math.hypot(x - a, z - b) for a, b, *_ in CAMARAS[:3])
bidones = [(-8.75, -8.0), (8.75, -37.0), (-8.8, -60.0)]
FAROLAS = [(1, 4.0), (1, -28.0), (1, -60.0), (-1, -12.0), (-1, 20.0), (-1, -76.0)]      # a la izquierda falta la de -44: ahí está el nido

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -M9, M9, Z_BOCA, 20.0
FINO = 2 if '--rapido' in sys.argv else 1              # de prueba, las texturas a la mitad: pintarlas son dos minutos
PW, PH_ = 1024 // FINO, 4096 // FINO
def calzada_nevada (W, alto, z0, z1):
    """La calzada del puente bajo la nieve pisada (la receta de Vladivostok, con cinco carriles y
    aceras): costra con grano, rodadas que serpentean y a ratos desaparecen, el asfalto mojado al
    fondo de cada una, calvas de hielo, la raya asomando. En las dos puntas las rodadas van rectas."""
    p = Plano(W, alto, PX0, PX1, z0, z1); X, Z = p.mx, p.mz
    suelta = np.clip(np.minimum(Z - z0, z1 - Z) / 6.0, 0, 1); suelta = suelta * suelta * (3 - 2 * suelta)
    gris = lambda n, l: (lambda g: ((g - g.mean()) / (g.std() + 1e-4)))(foto(n, l).mean(axis=2))[..., None]
    g = a_manchas(tejar(gris('snow_02', 128), alto, W), tejar(gris('sand_01', 96), alto, W), 18, 5)
    p.a = np.array((0.84, 0.865, 0.905), np.float32) * (1 + 0.05 * np.clip(g, -2.5, 2.5)) * (0.91 + 0.15 * vn_np(X / 3.1, Z / 4.3) * suelta + 0.075 * (1 - suelta))[..., None]
    asf = tejar(foto('asphalt_02', 128, 0x8b8c92, 0.8), alto, W) * (0.9 + 0.2 * vn_np(X / 1.7 + 8, Z / 2.3))[..., None]
    sucia = np.array((0.665, 0.665, 0.675), np.float32) * (1 + 0.09 * np.clip(g, -2, 2))
    helado = np.clip((vn_np(X / 2.6 + 31, Z / 5.5) - 0.62) * 5, 0, 1) * suelta * (np.abs(X) < 7.4)
    p.pinta(helado * 0.55, np.array((0.60, 0.70, 0.81), np.float32) * (1 + 0.03 * g))
    for k, (x, fuerza) in enumerate(((-4.9, 0.8), (-2.45, 0.95), (0.0, 1.0), (2.45, 0.85), (4.9, 0.9), (-3.7, 0.35), (1.2, 0.4), (3.6, 0.35))):
        va = x + 0.6 * (vn_np(Z / 15.0 + 13 * k, Z * 0 + 3.7 * k) - 0.5) * 2 * suelta
        hay = np.clip((vn_np(Z / 6.5 + 7 * k, Z * 0 + k) - 0.30) * 3.2, 0, 1) * suelta + 0.7 * (1 - suelta)
        for lado in (-0.74, 0.74):
            d = np.abs(X - va - lado + 0.05 * (vn_np(X * 3, Z * 1.4 + lado) - 0.5))
            p.pinta(np.clip((0.34 - d) / 0.12, 0, 1) * hay * fuerza * 0.75, sucia)
            p.pinta(np.clip((0.15 - d + 0.07 * (vn_np(X * 2.2 + 5, Z * 0.9) - 0.5)) / 0.05, 0, 1) * np.clip(hay * 1.5 - 0.5, 0, 1) * fuerza * 0.5, asf)
            taco = np.sign(np.sin((Z + d * 0.9) * 2 * np.pi / 0.24))                       # el dibujo del neumático
            p.a *= (1 - 0.06 * (0.5 + 0.5 * taco) * np.clip((0.17 - d) / 0.03, 0, 1) * hay * fuerza)[..., None]
            p.a *= (1 + 0.09 * np.clip(1 - np.abs(d - 0.36) / 0.06, 0, 1) * hay * fuerza)[..., None]     # el cordón
    for x in (-3.65, 3.65, 0.0):                                                           # las rayas, donde asoman
        raya = np.abs(X - x) < 0.07 if x else np.abs(np.abs(X) - 0.14) < 0.06
        p.pinta(raya * ((((Z - z0) % 8.0) < 4.0) | (x == 0)) * np.clip((vn_np(X * 2 + 3, Z * 1.1) - 0.47) * 4, 0, 1) * 0.75, (0.94, 0.94, 0.95) if x else (0.80, 0.68, 0.36))
    p.a *= (1 - 0.13 * np.clip((np.abs(X) - 6.7) / 0.8, 0, 1) * (np.abs(X) < 7.6))[..., None]   # al pie de la barrera
    acera = np.clip((np.abs(X) - 7.9) * 8, 0, 1)
    p.pinta(acera, np.array((0.80, 0.83, 0.88), np.float32) * (1 + 0.06 * np.clip(g, -2.5, 2.5)) * (0.88 + 0.2 * vn_np(X / 1.1 + 4, Z / 1.9))[..., None])
    return p
def tex_pista ():
    p = calzada_nevada(PW, PH_, PZ0, PZ1); a, X, Z = p.a, p.mx, p.mz
    for k in range(15):                                                                     # las grietas grandes que salen del boquete: el tablero se abre
        l = [(-7.4 + k * 1.05, PZ0)]; an = random.uniform(-0.5, 0.5)
        for _ in range(random.randint(5, 16)): an += random.uniform(-0.5, 0.5); an *= 0.9; l.append((l[-1][0] + math.sin(an) * 0.9, l[-1][1] + math.cos(an) * 0.9))
        d = a_las_lineas(X, Z, [l], 1.0) + 0.05 * (vn_np(X * 3, Z * 3) - 0.5); w = 0.10 * np.clip(1 - (Z - PZ0) / 16, 0.15, 1)
        p.pinta(np.clip((w + 0.1 - d) * 14, 0, 1) * 0.5, (0.50, 0.53, 0.58)); p.pinta(np.clip((w - d) * 24, 0, 1), (0.10, 0.12, 0.15))
    d = np.clip(1 - (Z - PZ0) / 3.4 + 1.1 * (vn_np(X / 1.3, Z / 1.3) - 0.5), 0, 1)          # junto al boquete la nieve se ha caído y se ve el hormigón
    p.pinta(d * 1.6, tejar(foto('cracked_concrete_wall', 160, 0x8d9096, 0.8), PH_, PW))
    for s, z in FAROLAS:                                                                     # aún encendidas: su charco de luz cálida
        k = np.clip(1 - np.hypot(X - s * 6.6, (Z - z) * 0.8) / 5.4, 0, 1) ** 1.6; p.pinta(k * 0.30, (1.0, 0.86, 0.66))
    for x, z in bidones:
        k = np.clip(1 - np.hypot(X - x, Z - z) / 4.0, 0, 1) ** 1.7; p.pinta(k * 0.55, (1.0, 0.68, 0.40))
    q = Huellas(p.a, PX0, PX1, PZ0, PZ1)
    for s in (-1, 1):                                                                       # la senda de la acera, pisada por cientos
        for _ in range(5): x0 = s * random.uniform(8.3, 9.0); q.pisadas(5, min(x0 - 0.3, x0 + 0.3), max(x0 - 0.3, x0 + 0.3), (0.1, 0.2))
    q.pisadas(20, -7.0, 7.0, (0.12, 0.2))
    for x, z, r_ in ((3.9, -12.0, 1.5), (-4.6, -31.0, 1.7), (1.2, -50.0, 1.4), (-1.4, 7.0, 1.1)): q.quemado(x, z, r_)
    for _ in range(20): q.tinta(random.uniform(-6.6, 6.6), random.uniform(PZ0 + 2, PZ1 - 2), random.uniform(0.12, 0.34), (0.16, 0.42, 0.2), 0.6)
    q.motas(2600, [(0.95, 0.97, 1.0), (0.9, 0.94, 1.0), (0.45, 0.45, 0.47)], -7.3, 7.3)
    q.rastro(12, -6.2, 6.2, (6.0, 22.0))
    return guardar('pista', np.clip(p.a, 0, 1), 88)
def tex_monton ():
    yy, xx = np.mgrid[0:512, 0:512].astype(np.float32) * (2 * np.pi / 512); b = foto('snow_02', 512, 0xe3e7ef, 1.1)
    return guardar('nieve-monton', np.clip(b * (1 + 0.035 * np.sin(3 * xx + 1.4 * np.sin(2 * yy)) + 0.03 * np.sin(5 * yy + 2 * np.sin(xx)))[..., None], 0, 1), 86)

CV, SV = math.cos(0.42), math.sin(0.42)                               # hacia dónde sopla el viento
def nieve_np (X, Z, fino=True):
    """(color, m): m = 1 nieve, 0 hielo barrido. `fino`: con las ondas menudas, para lo de cerca."""
    U, V_ = X * CV + Z * SV, -X * SV + Z * CV
    raro = vn_np(U / 170.0 + 3, V_ / 90.0)                            # hay rodales donde el viento barre más
    n = 0.52 * vn_np(U / 38.0, V_ / 13.0 + 5) + 0.3 * vn_np(U / 14.0 + 7, V_ / 5.0) + 0.18 * vn_np(U / 5.0, V_ / 2.1 + 3)
    m = np.clip((n - 0.29 - 0.13 * raro) / 0.07, 0, 1)
    alto = lambda u, v: 0.62 * vn_np(u / 17.0, v / 6.0) + (0.38 * vn_np(u / 4.6 + 9, v / 1.7) if fino else 0.0)
    d = np.clip((alto(U + 0.6, V_ + 0.45) - alto(U - 0.6, V_ - 0.45)) * (1.0 if fino else 2.2), -0.24, 0.24)      # los ventisqueros, por su cuesta
    nieve = np.array((0.80, 0.86, 0.945), np.float32) * ((0.95 + 0.07 * vn_np(X / 60.0, Z / 60.0 + 7)) * (1 + 0.62 * d))[..., None]
    hielo_ = np.array((0.50, 0.63, 0.765), np.float32) * (0.86 + 0.28 * vn_np(U / 9.0, V_ / 3.5 + 2))[..., None]
    if fino:
        raja = np.clip(1 - np.abs(vn_np(X / 8.0 + 31, Z / 8.0) - 0.5) * 46, 0, 1) + 0.5 * np.clip(1 - np.abs(vn_np(X / 2.7 + 4, Z / 2.7) - 0.5) * 22, 0, 1)
        hielo_ = hielo_ + (np.clip(raja, 0, 1) * 0.4)[..., None] * (np.array((0.88, 0.94, 1.0), np.float32) - hielo_)
    return hielo_ * (1 - m[..., None]) + nieve * m[..., None], m
def curva_de (puntos, n=14):
    """Una línea suave por unos puntos."""
    from vida import Linea
    out = []
    for i in range(len(puntos) - 1):
        a, b, c, d = puntos[max(0, i - 1)], puntos[i], puntos[i + 1], puntos[min(len(puntos) - 1, i + 2)]
        for k in range(n):
            s = k / n; out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * s + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * s * s + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * s ** 3) for j in (0, 1)))
    return out + [puntos[-1]]
# Las líneas del río se pensaron mirando río abajo: `rio` las pone donde caen mirando a lo largo del puente.
rio = lambda l: [(-138.0 - z, x - 242.0) for x, z in l]
RODADAS = [rio(curva_de(p)) for p in (
    [(-300, 60), (-180, 130), (-70, 110), (-30, 60), (-22, 24), (-15, 2), (-13, -18)], [(-120, 420), (-60, 330), (-10, 250), (26, 150), (18, 60), (15, 10), (13, -10)],
    [(300, 90), (170, 150), (60, 210), (-10, 250)], [(90, 620), (60, 480), (74, 360), (40, 250), (26, 150)], [(-90, 700), (-110, 560), (-120, 420)], [(-150, -560), (-60, -380), (-34, -250), (-26, -120), (-19, -60), (-13, -18)],
    [(210, -700), (120, -420), (60, -260), (30, -130), (17, -70), (14, -26)])] + [curva_de(p) for p in ([(-330, 96), (-250, 40), (-170, 34), (-96, -10), (-40, -84), (-6, -130), (60, -190)], [(-290, 90), (-214, -30), (-190, -120), (-214, -260), (-260, -430)], [(-96, -10), (-120, -120), (-90, -240), (-130, -400)])]
RESALTOS = [rio(curva_de(p, 10)) for p in (                                # los torosy: el hielo que se montó al empujarse
    [(-310, 250), (-190, 285), (-110, 262), (-20, 300), (70, 286), (160, 330), (320, 318)], [(-250, -230), (-120, -208), (-30, -236), (60, -214), (190, -250), (330, -232)], [(-320, 520), (-150, 560), (10, 540), (190, 600), (330, 590)], [(44, -128), (58, -60), (52, 20), (74, 90)])]
ROJOS = [(-196.0, -62.0, 12.5, 26.0)]                                 # la pista de hockey: x, z, medio ancho, medio largo
JORDAN = (-112.0, 22.0)
FERIA = (-96.0, 2.0)
CAMPAMENTO = random.Random(88); TIENDAS = []                          # el campamento de los pescadores, decidido antes porque su luz va pintada en el hielo
while len(TIENDAS) < 96:
    x_, z_ = CAMPAMENTO.uniform(-330, -22), CAMPAMENTO.uniform(-330, 78)
    if vn(x_ / 46.0 + 5, z_ / 46.0) < 0.47 or abs(x_ + 196) < 19 and abs(z_ + 62) < 33 or math.hypot(x_ + 112, z_ - 22) < 15 or math.hypot(x_ + 96, z_ - 2) < 14 or any(math.hypot(x_ - q[0], z_ - q[1]) < 6.5 for q in TIENDAS): continue
    TIENDAS.append((x_, z_, CAMPAMENTO.uniform(0, 3.14), CAMPAMENTO.choice((0, 0, 1, 1, 2, 3, 4)), CAMPAMENTO.random() < 0.42))
def encima (p, fino=True):
    """Lo que la gente y el río dejan pintado en la nieve: la carretera, las rodadas de las motos,
    los resaltos del hielo, la luz de las ventanas. `p`: un Plano ya con la nieve puesta."""
    X, Z = p.mx, p.mz
    for l in RESALTOS:
        d = a_las_lineas(X, Z, [l], 7.0); t = 2.2 * (vn_np(X / 3.0, Z / 3.0) - 0.5) + 3.0 * (vn_np(X / 11.0, Z / 11.0 + 3) - 0.5)
        p.pinta(np.clip(2.6 - np.abs(d + t), 0, 1) * 0.55, (0.52, 0.64, 0.79)); p.pinta(np.clip(1.3 - np.abs(d + t - 1.0), 0, 1) * 0.8, (0.9, 0.95, 1.0))
    for l in RODADAS:
        d = a_las_lineas(X, Z, [l], 3.0) + 0.1 * (vn_np(X / 2.0, Z / 2.0) - 0.5)
        if fino: p.a *= (1 - 0.2 * np.clip(1.6 - np.abs(np.abs(d) - 0.34) * 9, 0, 1))[..., None]
        p.a *= (1 - 0.07 * np.clip(1.7 - np.abs(d), 0, 1))[..., None]
    for x, z, mx_, mz_ in ROJOS:                                                                    # la pista de hockey
        dx, dz = np.abs(X - x), np.abs(Z - z); q = np.maximum(dx - mx_, dz - mz_)
        if q.min() > 3: continue
        p.pinta(np.clip(1.4 - np.abs(q - 1.0), 0, 1), (0.9, 0.94, 1.0)); dentro = np.clip(-q * 3, 0, 1); p.pinta(dentro, np.array((0.66, 0.77, 0.88), np.float32) * (0.93 + 0.1 * vn_np(X / 5.0, Z / 1.5))[..., None])
        raya = lambda d_, w_, c: p.pinta(np.clip((w_ - d_) * 5, 0, 1) * dentro * 0.8, c)
        raya(dz, 0.3, (0.75, 0.16, 0.14)); raya(np.abs(dz - 8.5), 0.3, (0.16, 0.28, 0.62)); raya(np.abs(dz - 22.5), 0.18, (0.75, 0.16, 0.14)); raya(np.abs(np.hypot(X - x, Z - z) - 4.0), 0.2, (0.16, 0.28, 0.62))
    for x, z, _, _, luz in TIENDAS:                                                                 # lo pisado alrededor de cada tienda y su luz
        k = np.clip(1 - np.hypot(X - x, Z - z) / (5.0 if luz else 3.2), 0, 1) ** 1.6
        if k.max() > 0: p.pinta(k * (0.5 if luz else 0.28), (1.0, 0.82, 0.58) if luz else (0.64, 0.73, 0.85))
    return p
def mascara ():
    im = bpy.data.images.load(os.path.join(AQUI, 'datos', 'novosibirsk-mascara.webp')); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1, :, :3]
MASC = mascara(); MX0, MZ0, MW, MH = DATOS['plano']
def borrosa (a, n=3, veces=3):
    for _ in range(veces): a = sum(np.roll(a, k, 0) for k in range(-n, n + 1)) / (2 * n + 1); a = sum(np.roll(a, k, 1) for k in range(-n, n + 1)) / (2 * n + 1)
    return a
MASC_B = borrosa(MASC[..., 0].copy())
def mira (M_, X, Z):
    """Una capa de la máscara en esos metros, entre píxel y píxel."""
    h, w = M_.shape[:2]; x, z = np.clip((X - MX0) / MW * w - 0.5, 0, w - 1.001), np.clip((Z - MZ0) / MH * h - 0.5, 0, h - 1.001); i, j = z.astype(int), x.astype(int); a, b = z - i, x - j
    return M_[i, j] * (1 - a) * (1 - b) + M_[i + 1, j] * a * (1 - b) + M_[i, j + 1] * (1 - a) * b + M_[i + 1, j + 1] * a * b
def alto_suelo (x, z):
    """La orilla sube cuatro metros; las islas, algo menos. El hielo, a cero."""
    q = float(mira(MASC_B, np.array([x], np.float32), np.array([z], np.float32))[0]); q = min(1.0, max(0.0, (q - 0.42) / 0.5)); return 4.2 * q * q * (3 - 2 * q)
def pinta_zona (nombre, W, Hh, zona, fino=True, cal=86):
    """El suelo de una zona: el río de arriba y, donde la máscara dice tierra, la orilla nevada."""
    p = Plano(W, Hh, *zona); X, Z = p.mx, p.mz; p.a, m = nieve_np(X, Z, fino); encima(p, fino)
    tx, tz = X + 9.0 * (vn_np(X / 24.0, Z / 24.0) - 0.5) + 3.0 * (vn_np(X / 6.0 + 5, Z / 6.0) - 0.5), Z + 9.0 * (vn_np(X / 24.0 + 9, Z / 24.0) - 0.5) + 3.0 * (vn_np(X / 6.0, Z / 6.0 + 8) - 0.5)
    tierra = np.clip((mira(MASC[..., 0], tx, tz) - 0.4) * 5, 0, 1)
    if tierra.max() > 0:
        manto = np.array((0.84, 0.885, 0.95), np.float32) * (0.88 + 0.2 * vn_np(X / 21.0, Z / 21.0 + 2) + (0.06 * vn_np(X / 4.0, Z / 4.0) if fino else 0))[..., None]
        p.pinta(np.clip(1 - np.abs(mira(MASC[..., 0], tx, tz) - 0.42) * 3.4, 0, 1) * 0.5, (0.5, 0.6, 0.76)); p.pinta(tierra, manto)
        verde = np.clip((mira(MASC[..., 1], tx, tz) - 0.35) * 4, 0, 1) * tierra; roto = vn_np(X / 5.0 + 3, Z / 5.0); p.pinta(verde * np.clip((roto - 0.22) * 3, 0, 0.8), (0.40, 0.47, 0.56))
        p.pinta(np.clip((mira(MASC[..., 2], X, Z) - 0.3) * 3, 0, 1) * tierra * 0.85, np.array((0.66, 0.65, 0.70), np.float32) * (0.8 + 0.4 * vn_np(X / 12.0, Z / 12.0))[..., None])   # las calles, con la luz de sus farolas
    return p, m
def suelo_de (nombre, W, Hh, zona, fino=True, cal=86): return material(nombre, pinta_zona(nombre, W, Hh, zona, fino)[0].guardar(nombre, cal), rug=0.6)
RX0, RX1, RZ0, RZ1 = -470.0, 350.0, -640.0, 420.0
PISTA = material('pista', tex_pista(), rug=0.6)
TABLERO = material('tablero', guardar('tablero', np.clip(calzada_nevada(512, 1024, 0.0, 40.0).a, 0, 1), 86), rug=0.7)
MONTON = material('nieve-monton', tex_monton(), rug=1.0)
RIO = suelo_de('nieve-rio', 2048 // FINO, 2560 // FINO, (RX0, RX1, RZ0, RZ1))
LEJOS = suelo_de('nieve-lejos', 1280 // FINO, 1600 // FINO, (MX0, MX0 + MW, MZ0, MZ0 + MH), fino=False)
print('SUELOS', round(time.time() - H.E.t0, 1), 's')
HORMIGON = material('hormigon', de_polyhaven('concrete_floor_worn_001', 512, 0xd8d6d0, 0.5), rug=0.9)
HORMIGON_V = material('hormigon-viejo', de_polyhaven('cracked_concrete_wall', 512, 0x9c9a94, 0.6), rug=0.95)
OXIDO_T = material('casco-oxido', de_polyhaven('rusty_metal_02', 256, 0x8a5a44, 0.6), rug=0.9)
NIEVE = material('nieve', guardar('nieve-sib', np.clip(lienzo(128, 128, (0.9, 0.92, 0.95)) * (0.94 + 0.08 * nube(128, 128, 5, 5))[..., None], 0, 1), 88), rug=1.0)
# OJO: los colores lisos van en LINEAL. Y los que no lleven luz (grupos EP y CP), sin `emite`: el juego lee
# su color base, y emitiendo queda en negro; solo los `brillo-*` emiten.
HIELO_B = material('hielo-bloque', color=(0.4, 0.6, 0.74), rug=0.3)
BLANCO = material('nieve-lisa', color=(0.78, 0.81, 0.87), rug=1.0)
NEGRO = material('negro', color=(0.004, 0.008, 0.012))
AGUA_N = material('agua-negra', color=(0.01, 0.02, 0.03), rug=0.1)
RESINA = material('resina', color=(0.02, 0.035, 0.022), rug=0.45)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
BRILLO_HONDO = material('brillo-hondo', color=(0.06, 0.42, 0.18), emite=1.0)
ACERO = material('acero', color=(0.30, 0.33, 0.37), rug=0.5)
CHAPA = [material(f'chapa-{i}', color=c, rug=0.5) for i, c in enumerate([(0.42, 0.05, 0.035), (0.05, 0.12, 0.30), (0.45, 0.45, 0.44), (0.28, 0.30, 0.10), (0.16, 0.18, 0.20)])]
CRISTAL = material('cristal-oscuro', color=(0.03, 0.04, 0.06), rug=0.2)
PUERTA = material('puerta-caseta', color=(0.07, 0.05, 0.04), rug=0.9)
HIERRO = material('hierro', color=(0.05, 0.05, 0.06), rug=0.5)
BRASA = material('brillo-brasa', color=(1.0, 0.42, 0.08), emite=3.0)
VENTANA = material('brillo-ventana', color=(1.0, 0.7, 0.3), emite=2.0)
FAROLA = material('brillo-farola', color=(1.0, 0.82, 0.55), emite=1.8)
AZUL_V = material('azul-cartel', color=(0.0, 0.06, 0.36)); BLANCO_V = material('blanco-cartel', color=(0.86, 0.88, 0.92))
MAT_ROJO = material('brillo-matrioska-roja', color=(0.8, 0.06, 0.04), emite=0.45)
MAT_ORO = material('brillo-matrioska-oro', color=(1.0, 0.72, 0.12), emite=0.45)
MAT_CARA = material('brillo-matrioska-cara', color=(1.0, 0.84, 0.7), emite=0.5)
MAT_VERDE = material('brillo-matrioska-verde', color=(0.1, 0.5, 0.15), emite=0.4)
HIELO_LUZ = material('brillo-hielo-escultura', color=(0.35, 0.78, 1.0), emite=1.3)
HIELO_LILA = material('brillo-hielo-cupula', color=(0.62, 0.45, 1.0), emite=1.4)
BANDERA = [material(f'bandera-rusa-{i}', color=c, rug=0.9) for i, c in enumerate([(0.82, 0.83, 0.86), (0.02, 0.12, 0.48), (0.62, 0.03, 0.03)])]
ARCO = [material('arco-claro', color=(0.90, 0.13, 0.06)), material('arco-medio', color=(0.62, 0.05, 0.03)), material('arco-sombra', color=(0.32, 0.022, 0.03))]
CRUCETA = material('cruceta', color=(0.66, 0.60, 0.62)); PENDOLA = material('pendola', color=(0.60, 0.53, 0.57))
CANTO = [material('canto-tablero', color=(0.52, 0.48, 0.52)), material('canto-luz', color=(0.86, 0.13, 0.07)), material('panza', color=(0.20, 0.22, 0.32)), material('calzada-puente', color=(0.60, 0.645, 0.76))]
NYLON = [(material(f'nylon-{i}', color=c, rug=0.7), material(f'nylon-luz-{i}', color=tuple(min(1.0, v * 1.4 + 0.1) for v in c))) for i, c in enumerate([(0.80, 0.24, 0.03), (0.05, 0.22, 0.52), (0.10, 0.34, 0.14), (0.62, 0.08, 0.06), (0.60, 0.50, 0.08)])]
ESCARCHA = [material(f'arbol-escarcha-{i}', color=c, rug=1.0) for i, c in enumerate([(0.66, 0.69, 0.76), (0.78, 0.79, 0.84), (0.54, 0.58, 0.67)])]
PINAR = [material(f'pino-obi-{i}', color=c, rug=1.0) for i, c in enumerate([(0.09, 0.16, 0.14), (0.12, 0.19, 0.16)])]
CORTEZA = material('corteza-abedul', color=(0.42, 0.40, 0.40)); PINO_C = material('pino-cerca', color=(0.13, 0.20, 0.17))
TRONCO = material('tronco', color=(0.09, 0.07, 0.065))
TEJADO_N = material('tejado-nieve', color=(0.70, 0.69, 0.80))
LLANURA = material('llanura', color=(0.60, 0.56, 0.70))
def tex_panel (nombre, pared, encendidas, franja=None):
    """Un bloque soviético de paneles, de noche: ocho plantas por ocho ventanas, las juntas de los
    paneles, nieve en los alféizares y las ventanas encendidas, cada una de su luz."""
    a = lienzo(256, 256, pared) * (0.9 + 0.16 * nube(256, 256, 6, 9))[..., None]; az = random.Random(nombre)
    for i in range(8):
        a[i * 32:i * 32 + 2] *= 0.72; a[:, i * 32:i * 32 + 2] *= 0.8
        if franja is not None and i % 3 == 1: a[:, i * 32 + 2:i * 32 + 32] = a[:, i * 32 + 2:i * 32 + 32] * 0.35 + np.array(franja, np.float32) * 0.65
    for j in range(8):
        for i in range(8):
            y, x = j * 32 + 8, i * 32 + 8
            c = az.choice(((1.0, 0.80, 0.48), (1.0, 0.70, 0.36), (0.96, 0.88, 0.70), (0.78, 0.88, 1.0))) if az.random() < encendidas else tuple(v * 0.34 for v in pared)
            a[y:y + 16, x:x + 16] = c; a[y:y + 16, x + 7:x + 9] *= 0.62; a[y + 16:y + 18, x - 1:x + 17] = (0.62, 0.70, 0.84)
    return guardar(nombre, np.clip(a, 0, 1), 84)
PANELES = [[material(f'panel-{i}-{k}', tex_panel(f'panel-{i}-{k}', tuple(v * q for v, q in zip(c, qs)), 0.2, None if f_ is None else tuple(v * q for v, q in zip(f_, qs))), emite=1.0) for k, qs in enumerate(((1.08, 1.0, 0.95), (0.62, 0.66, 0.80)))]
           for i, (c, f_) in enumerate((((0.76, 0.74, 0.74), None), ((0.79, 0.70, 0.66), (0.74, 0.55, 0.47)), ((0.66, 0.70, 0.76), (0.42, 0.54, 0.74)), ((0.80, 0.74, 0.64), None)))]
CIELO = material('cielo', tex_cielo(                                                        # enfrente del sol que sale: la sombra de la Tierra, la banda rosa y el azul limpio
    [(0.0, (0.66, 0.67, 0.80)), (0.03, (0.76, 0.69, 0.80)), (0.075, (0.95, 0.75, 0.76)), (0.15, (0.93, 0.83, 0.84)), (0.27, (0.74, 0.81, 0.91)), (0.55, (0.47, 0.63, 0.86)), (1.0, (0.28, 0.45, 0.75))],
    (1.0, 0.0), 0.02, (0.05, 0.03, 0.0), ((0.98, 0.86, 0.84), (0.72, 0.74, 0.86)), cuanta_nube=0.16), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. EL TABLERO Y EL BOQUETE
# ==================================================================================
config_suelo(MX0, MX0 + MW, MZ0, MZ0 + MH, (-300, 60), (-420, 120))
def sube_tab (z):
    """El tablero va llano sobre el río y baja con la orilla."""
    t = min(1.0, max(0.0, (-600.0 - z) / 320.0)); return -13.4 * t * t * (3 - 2 * t)
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
for z0, z1 in [(z, min(z + 40.0, 180.0)) for z in np.arange(PZ1, 180.0, 40.0)] + [(z - 40.0, z) for z in np.arange(Z_TUNEL, -240.0, -40.0)] + [(-280.0, -250.0)]:
    rect('P', TABLERO, -M9, M9, float(z0), float(z1), 0.0, uvs=[(0, 0), (1, 0), (1, (z1 - z0) / 40.0), (0, (z1 - z0) / 40.0)])
for s in (-1, 1):                                                                    # lo que queda de tablero a los lados del boquete
    rect('P', TABLERO, min(s * ZANJA, s * M9), max(s * ZANJA, s * M9), Z_TUNEL, Z_BOCA, 0.0, baldosa=3.0)
    cara('P', HORMIGON_V, [P(s * ZANJA, Z_BOCA, 0.0), P(s * ZANJA, Z_TUNEL, 0.0), P(s * ZANJA, Z_TUNEL, -1.3), P(s * ZANJA, Z_BOCA, -1.3)], hacia=V((-s, 0, 0)), baldosa=3.0)
    cara('P', RESINA, [P(s * ZANJA, Z_BOCA, -1.3), P(s * ZANJA, Z_TUNEL, -1.3), P(s * ZANJA, Z_TUNEL, -HONDO), P(s * ZANJA, Z_PIE, -HONDO)], hacia=V((-s, 0, 0)))
cara('P', HORMIGON_V, [P(-ZANJA, Z_BOCA, 0.0), P(ZANJA, Z_BOCA, 0.0), P(ZANJA, Z_PIE, -HONDO), P(-ZANJA, Z_PIE, -HONDO)], uvs=[(0, 0), (3, 0), (3, 3), (0, 3)], hacia=ARRIBA)   # la losa vencida
cara('EP', mt_nave('brillo-boca'), [P(-ZANJA, Z_PIE, -HONDO + 0.05), P(ZANJA, Z_PIE, -HONDO + 0.05), P(ZANJA, Z_TUNEL, -HONDO + 0.05), P(-ZANJA, Z_TUNEL, -HONDO + 0.05)], hacia=ARRIBA)
cara('EP', NEGRO, [P(-ZANJA, Z_TUNEL + 0.05, -HONDO), P(ZANJA, Z_TUNEL + 0.05, -HONDO), P(ZANJA, Z_TUNEL + 0.05, 0.0), P(-ZANJA, Z_TUNEL + 0.05, 0.0)], hacia=V((0, -1, 0)))
for x, y, r in ((-4.6, 1.0, 0.5), (-1.8, 2.2, 0.38), (1.2, 1.2, 0.6), (4.2, 2.4, 0.42), (0.2, 0.6, 0.3), (6.2, 0.9, 0.36)):
    cara('EP', BRILLO_HONDO if r > 0.4 else VERDE, [P(x + r * math.cos(a_), Z_TUNEL + 0.08, -HONDO + y + r * 0.8 * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 9, endpoint=False)], hacia=V((0, -1, 0)))
alto_en = lambda z: -HONDO * min(1.0, max(0.0, (Z_BOCA - z) / (Z_BOCA - Z_PIE)))
for k in range(9):                                                                   # las raíces que suben por la losa
    x = -6.6 + k * 1.64 + random.uniform(-0.4, 0.4); z1 = random.uniform(Z_PIE + 3, Z_BOCA - 1.0)
    barra('EV', RESINA, P(x, Z_PIE - 0.2, -HONDO + 0.1), P(x + random.uniform(-0.8, 0.8), z1, alto_en(z1) + 0.05), random.uniform(0.2, 0.4))
QUITINA = mt_nave('quitina'); LUZ_N = mt_nave('brillo-nave')
# La gola: la resina que asoma por el borde roto. Atrás sube en una cresta; a los lados, baja.
def cordon (puntos, grueso):
    """Un labio de resina por unos puntos (x, z, y): un tubo desigual, con sus bultos."""
    aros = []
    for i, (x, z, y) in enumerate(puntos):
        a, b = puntos[max(0, i - 1)], puntos[min(len(puntos) - 1, i + 1)]; d = (P(b[0], b[1], b[2]) - P(a[0], a[1], a[2])).normalized(); l = d.cross(ARRIBA).normalized(); u = l.cross(d)
        g = grueso * (0.6 + 0.8 * vn(i * 0.55 + 3, grueso * 7)) * (0.35 if i in (0, len(puntos) - 1) else 1.0)
        aros.append([P(x, z, y) + l * (g * math.cos(t)) + u * (g * 0.9 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 8, endpoint=False)])
    for i, (p0, p1) in enumerate(zip(aros, aros[1:])):
        c = P(*puntos[i])
        for k in range(8): j = (k + 1) % 8; q = [p0[k], p0[j], p1[j], p1[k]]; cara('EV', QUITINA, q, hacia=sum(q, V((0, 0, 0))) / 4 - c, baldosa=3.0).smooth = True
borde_x = lambda t: 8.3 * math.copysign(min(1.0, abs(t)) ** 0.5, t)
cordon([(-8.5, Z_BOCA - 1.0, 0.1)] + [(-8.6 + 0.5 * vn(k, 2), Z_BOCA - 3.0 - k * 2.3, 0.35 + 0.9 * k / 10) for k in range(10)] + [(-7.4 + k * 1.48, Z_TUNEL - 1.0 - 0.9 * math.sin(k / 10 * math.pi), 1.5 + 1.3 * math.sin(k / 10 * math.pi)) for k in range(11)]
       + [(8.6 - 0.5 * vn(k, 5), Z_TUNEL + 1.9 + k * 2.3, 1.25 - 0.9 * k / 10) for k in range(10)] + [(8.5, Z_BOCA - 1.0, 0.1)], 1.0)
for k, x in enumerate((-6.9, -4.4, -2.0, 0.7, 3.2, 5.6, 7.6)):                        # los colmillos de la cresta, hacia delante
    h = 2.6 + 1.6 * vn(k, 9); b = P(x, Z_TUNEL - 1.4, 1.8); punta = P(x * 0.9, Z_TUNEL + 1.6, 2.2 + h)
    aro = [b + V((0.62 * math.cos(t), 0.62 * math.sin(t), 0)) for t in np.linspace(0, 2 * math.pi, 6, endpoint=False)]
    for p0, p1 in zip(aro, aro[1:] + aro[:1]): cara('EV', QUITINA, [p0, p1, punta], hacia=(p0 + p1) / 2 - b, baldosa=3.0)
for s in (-1, 1):
    for _ in range(12):                                                              # el hormigón roto del borde y sus hierros
        x, z = s * random.uniform(8.0, 9.5), random.uniform(Z_TUNEL - 2, Z_BOCA + 1.0)
        bloque('EV', HORMIGON_V, en(x, z, -0.1, random.uniform(0, 3), (random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5))), (random.uniform(0.5, 1.3), random.uniform(0.4, 0.9), random.uniform(0.25, 0.6)), baldosa=2.0, mella=0.1)
for k in range(16):
    x = -7.4 + k * 0.98; barra('EV', OXIDO_T, P(x, Z_BOCA - 0.1, -0.2), P(x + random.uniform(-0.3, 0.3), Z_BOCA - random.uniform(0.7, 1.6), -0.1 - random.uniform(0, 0.25)), 0.045)
# El tronco: sube desde el hielo roto hasta la panza del tablero, estriado y retorcido.
def tronco ():
    filas, n = [], 30
    for y, rx, rz, cx, cz in ((-1.5, 9.3, 14.6, 0, -77), (-3.9, 9.0, 14.2, 0, -77), (-6.0, 7.2, 10.6, -0.4, -77.5), (-8.5, 5.6, 7.4, -1.0, -78.5), (-11.0, 5.0, 6.0, -1.5, -79.5), (-13.5, 5.6, 6.4, -1.9, -80.5), (-15.5, 7.4, 8.4, -2.2, -81.0), (-17.0, 10.6, 11.8, -2.4, -81.4), (-18.3, 15.0, 16.0, -2.5, -81.5)):
        filas.append([P(cx + rx * k_ * math.cos(a), cz + rz * k_ * math.sin(a), y) for i in range(n) for a in (2 * math.pi * i / n,) for k_ in (1 + 0.16 * math.sin(6 * a + y * 0.33) + 0.12 * (vn(i * 0.8, y * 0.5 + 9) - 0.5),)])
    for f0, f1 in zip(filas, filas[1:]):
        c = sum(f0, V((0, 0, 0))) / n
        for i in range(n): j = (i + 1) % n; q = [f0[i], f0[j], f1[j], f1[i]]; cara('EV', QUITINA, q, hacia=(lambda d: V((d.x, d.y, 0)))(sum(q, V((0, 0, 0))) / 4 - c), baldosa=4.0).smooth = True
    for i in range(1, n, 5):                                                         # las venas encendidas
        for f0, f1 in zip(filas[1:-1], filas[2:]): barra('EP', LUZ_N, f0[i] + (f0[i] - P(-1.2, -79, f0[i].z)) * 0.02, f1[i] + (f1[i] - P(-1.2, -79, f1[i].z)) * 0.02, 0.28)
tronco()

# --- la barrera, la acera, el pretil y las farolas
NIDO = lambda s, z: s < 0 and -50.2 < z < -37.8
LADA = lambda s, z: s > 0 and -25.0 < z < -17.5
for s in (-1, 1):
    for z in np.arange(-64.0, 24.0, 2.0):
        z = float(z); zm = z + 1.0
        if not (NIDO(s, zm) or LADA(s, zm)):
            caja('P', HORMIGON, s * 7.78 - 0.24, s * 7.78 + 0.24, z, z + 1.96, 0.0, 0.42, baldosa=4.0); caja('P', HORMIGON, s * 7.78 - 0.13, s * 7.78 + 0.13, z, z + 1.96, 0.42, 0.86, techo=NIEVE, baldosa=4.0)
        if not (NIDO(s, zm) or LADA(s, zm)):
            for zz in (z, z + 1.0): barra('EV', ACERO, P(s * 9.62, zz, 0.0), P(s * 9.62, zz, 1.2), 0.06 if zz > z else 0.1)
            for y in (0.2, 1.2): barra('EV', ACERO, P(s * 9.62, z, y), P(s * 9.62, z + 2.0, y), 0.09 if y > 1 else 0.06)
            elipsoide('EV', BLANCO, en(s * 9.62, zm, 1.26), (0.07, 1.0, 0.05))
    for z in np.arange(24.0, 180.0, 12.0): barra('EV', ACERO, P(s * 9.62, float(z), 1.2), P(s * 9.62, float(z) + 12, 1.2), 0.12); caja('EV', HORMIGON, s * 7.78 - 0.24, s * 7.78 + 0.24, float(z), float(z) + 12, 0.0, 0.8, techo=NIEVE)
    for z in np.arange(Z_TUNEL - 12, -256.0, -12.0): barra('EV', ACERO, P(s * 9.62, float(z), 1.2), P(s * 9.62, float(z) + 12, 1.2), 0.12); caja('EV', HORMIGON, s * 7.78 - 0.24, s * 7.78 + 0.24, float(z), float(z) + 12, 0.0, 0.8, techo=NIEVE)
def monton (s):
    """El cordón de nieve que dejó el quitanieves entre la barrera y la acera: uno, corrido, desigual."""
    alto = lambda u, z: 0.03 + math.sin(math.pi * min(1.0, 0.1 + 0.95 * u)) ** 0.8 * (0.28 + 0.5 * fbm(z / 4.5 + 40 * s, u * 1.3)) * (0.0 if NIDO(s, z) or LADA(s, z) else 1.0) * min(1.0, max(0.1, (z + 63.0) / 6.0))
    zs, us = [float(z) for z in np.arange(-63.5, 24.0, 0.9)], [0.0, 0.16, 0.36, 0.58, 0.8, 1.0]; red = [[P(s * (7.98 + 0.82 * u), z, alto(u, z)) for u in us] for z in zs]
    for f0, f1 in zip(red, red[1:]):
        for k in range(5): cara('EV', MONTON, [f0[k], f0[k + 1], f1[k + 1], f1[k]], hacia=ARRIBA, baldosa=3.2).smooth = True
for s in (-1, 1): monton(s)
def farola (s, z, g='EV'):
    x = s * 9.35; barra(g, ACERO, P(x, z, 0.0), P(x, z, 9.4), 0.17); barra(g, ACERO, P(x, z, 9.4), P(x - s * 2.3, z, 10.0), 0.11)
    bloque(g, ACERO, en(x - s * 2.5, z, 9.9), (0.9, 0.34, 0.16), mella=0.0); cubo('EP' if g == 'EV' else 'CP', FAROLA, P(x - s * 2.5, z, 9.86), (0.76, 0.26, 0.07)); elipsoide(g, BLANCO, en(x - s * 2.5, z, 10.07), (0.42, 0.18, 0.06))
for s, z in FAROLAS: farola(s, z)
for z in range(36, 180, 32): farola(1, z); farola(-1, z + 16)
for z in range(-108, -600, -32): farola(1, z, 'T'); farola(-1, z - 16, 'T')
def bandera (s, z):
    """La bandera de la farola: cuelga de un palo corto, hacia la acera."""
    x = s * 9.35; barra('EV', ACERO, P(x, z, 4.6), P(x - s * 1.5, z + 0.1, 5.5), 0.05)
    for i, m_ in enumerate(BANDERA):
        q = lambda a, b: P(x - s * (0.25 + 1.2 * a), z + 0.1 * a, 4.72 + 0.74 * a - 0.34 * b); cara('EV', m_, [q(0, i), q(1, i), q(1, i + 1), q(0, i + 1)], hacia=P(0, 1) - P(0, 0))
for s, z in ((1, -60.0), (-1, -12.0), (1, 4.0)): bandera(s, z)
m4 = en(8.72, -32.5, 2.1); cubo('EP', AZUL_V, P(8.72, -32.55, 2.75), (2.3, 0.06, 1.15))                      # «р. Обь»: el cartel de cada río de Rusia, con su puente
for a_, b_ in ((2.3, 1.15),):
    for y0, y1 in ((2.19, 2.24), (3.26, 3.31)): cubo('EP', BLANCO_V, P(8.72, -32.5, (y0 + y1) / 2), (a_ - 0.1, 0.03, 0.05))
    for d_ in (-1.1, 1.1): cubo('EP', BLANCO_V, P(8.72 + d_, -32.5, 2.75), (0.05, 0.03, 1.1))
rotulo('EP', BLANCO_V, 'р. Обь', en(8.72, -32.5, 2.5), 0.5, grueso=0.02)
for d_ in (-0.8, 0.8): barra('EV', ACERO, P(8.72 + d_, -32.6, 0.0), P(8.72 + d_, -32.6, 3.3), 0.08)
elipsoide('EV', BLANCO, en(8.72, -32.55, 3.35), (1.15, 0.1, 0.07))
def bidon (x, z):
    """Un bidón de los de calentarse, ardiendo. El humo lo pone el juego (`humos` en escenarios.js)."""
    torno('EV', OXIDO_T, en(x, z), [(0.3, 0.0), (0.3, 0.9), (0.28, 0.92)], lados=12, tapas=(False, False))
    cara('EP', BRASA, [P(x + 0.27 * math.cos(t), z + 0.27 * math.sin(t), 0.86) for t in np.linspace(0, 2 * math.pi, 10, endpoint=False)], hacia=ARRIBA)
for x, z in bidones: bidon(x, z)
# El Lada que quiso dar la vuelta: se llevó la barrera y el pretil y se quedó con el morro en el aire.
coche_vivo('EV', 10.1, -21.0, -1.25, -0.05, CHAPA[2], CRISTAL, vuelco=(0.0, 0.0)); elipsoide('EV', BLANCO, en(10.05, -21.0, 1.36, -1.25), (0.72, 0.95, 0.13))
for x, z, g_ in ((8.6, -24.6, 0.9), (8.4, -18.0, -0.7), (10.3, -24.3, 1.2)): bloque('EV', HORMIGON, en(x, z, 0.0, g_, (0.1, 0.25)), (0.45, 1.5, 0.7), baldosa=2.0, mella=0.06)
for z, a_ in ((-25.0, 0.9), (-17.6, -0.8)): barra('EV', ACERO, P(9.62, z, 1.2), P(10.6, z + a_, 0.5), 0.08)
sacos('EV', -8.75, -1.0, math.pi / 2, n=5, filas=3); sacos('EV', 8.8, 9.5, math.pi / 2, n=5, filas=3)
comprobar_paso(('P', 'EV', 'EP'), z_lejos=-63.5)
# --- más allá del boquete: la caravana que no llegó a cruzar
autos.autobus('T', -3.4, -103.0, 0.34, chapa=CHAPA[3], franja=BANDERA[0], largo=9.5); elipsoide('T', BLANCO, en(-3.4, -103.0, 3.02, 0.34), (1.1, 4.3, 0.26), sub=2)
for i in range(26):
    z = -98.0 - i * 9.3 + random.uniform(-2, 2); x = random.choice((-4.9, -2.4, 2.4, 4.9)) + random.uniform(-0.6, 0.6)
    if x < 0 and -112 < z < -96: continue
    gi = random.gauss(0, 0.35) + (math.pi if x > 0 else 0); coche_vivo('T', x, z, gi, 0.0, random.choice(CHAPA), CRISTAL, furgon=i % 5 == 2, quemado=i in (1, 9)); elipsoide('T', BLANCO, en(x, z, 1.92 if i % 5 == 2 else 1.36, gi), (0.7, 1.1 if i % 5 == 2 else 0.85, 0.13))
print('TABLERO', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 3. EL NIDO: LA BASE ALIEN, COLGADA POR FUERA DEL PRETIL
# ==================================================================================
bx, bz = BASE
plato = lambda a: 5.1 * (1 + 0.1 * math.sin(3 * a + 1) + 0.08 * (vn(math.cos(a) * 2 + 7, math.sin(a) * 2) - 0.5))
for i in range(36):
    a0, a1 = 2 * math.pi * i / 36, 2 * math.pi * (i + 1) / 36
    cara('P', RESINA, [P(bx, bz, 0.05), P(bx + plato(a0) * math.cos(a0), bz + plato(a0) * math.sin(a0), 0.03), P(bx + plato(a1) * math.cos(a1), bz + plato(a1) * math.sin(a1), 0.03)], hacia=ARRIBA, baldosa=3.0)
    cara('EP', VERDE, [P(bx + r * math.cos(a_), bz + r * math.sin(a_), 0.07) for r, a_ in ((4.5, a0), (4.5, a1), (4.32, a1), (4.32, a0))], hacia=ARRIBA)
colgado = [[P(bx + r * k_ * math.cos(a), bz + r * k_ * math.sin(a), y) for i in range(20) for a in (2 * math.pi * i / 20,) for k_ in (1 + 0.1 * math.sin(3 * a + 1 + y * 0.3) + 0.12 * (vn(i * 0.9, y) - 0.5),)] for y, r in ((-0.02, 5.1), (-1.0, 5.3), (-2.8, 4.7), (-5.2, 3.2), (-8.0, 1.9), (-11.0, 1.1), (-14.0, 0.2))]
for f0, f1 in zip(colgado, colgado[1:]):
    for i in range(20): j = (i + 1) % 20; q = [f0[i], f0[j], f1[j], f1[i]]; cara('EV', QUITINA, q, hacia=sum(q, V((0, 0, 0))) / 4 - P(bx, bz, f0[0].z), baldosa=3.0).smooth = True
for k in range(9):                                                                   # los zarcillos que se agarran al pretil y a la panza
    z = bz - 6.4 + k * 1.6; barra('EV', RESINA, P(bx + 3.6, bz + (z - bz) * 0.6, -0.5), P(-9.6, z, random.uniform(0.1, 1.1) if k in (0, 8) else -0.4), random.uniform(0.2, 0.36)); barra('EV', RESINA, P(bx + 3.9, bz + (z - bz) * 0.6, -2.2), P(-M9, z, -1.6), random.uniform(0.22, 0.4))
for _ in range(14): a_ = random.uniform(0, 6.28); y = -random.uniform(1.0, 8.0); r = float(np.interp(-y, [0, 1, 2.8, 5.2, 8, 11], [5.1, 5.3, 4.7, 3.2, 1.9, 1.1])); elipsoide('EP', BRILLO_HONDO if random.random() < 0.4 else VERDE, en(bx + r * math.cos(a_), bz + r * math.sin(a_), y), (0.32, 0.32, 0.32))

# ==================================================================================
# 4. EL PUENTE DE BUGRINSKI
# ==================================================================================
LUZ_ARCO, FLECHA, ZC = 190.0, 70.0, (Z_A0 + Z_A1) / 2
arco_y = lambda u: 1.6 + FLECHA * (1 - (u / LUZ_ARCO) ** 2)
abre_ = lambda u: 1.7 + (M9 + 1.6) * (abs(u) / LUZ_ARCO) ** 1.55                      # las dos costillas se inclinan una hacia otra y se tocan arriba
def viga (g, mats3, p0, p1, an, al):
    """Un tramo de cajón: la cara de arriba clara, la de fuera media y la de abajo en sombra (va sin luz horneada)."""
    d = (p1 - p0).normalized(); lado = d.cross(V((0, 0, 1))).normalized(); arr = lado.cross(d).normalized()
    e = [[p + lado * (u * an) + arr * (v * al) for u, v in ((-1, 1), (1, 1), (1, -1), (-1, -1))] for p in (p0, p1)]; c = (p0 + p1) / 2
    for i, m_ in enumerate((mats3[0], mats3[1], mats3[2], mats3[1])): j = (i + 1) % 4; q = [e[0][i], e[0][j], e[1][j], e[1][i]]; cara(g, m_, q, hacia=sum(q, V((0, 0, 0))) / 4 - c)
us = [float(v) for v in np.linspace(-LUZ_ARCO, LUZ_ARCO, 41)]
for a, b in zip(us, us[1:]):
    for s in (-1, 1): viga('CP', ARCO, P(s * abre_(a), ZC + a, arco_y(a)), P(s * abre_(b), ZC + b, arco_y(b)), 1.25, 1.9)
for i, u in enumerate(us):                                                           # las crucetas de arriba, en aspa
    if 0 < i < 40 and i % 3 == 2 and arco_y(u) > 20:
        u1 = us[min(40, i + 3)]; barra('CP', CRUCETA, P(-abre_(u), ZC + u, arco_y(u)), P(abre_(u), ZC + u, arco_y(u)), 1.1)
        if arco_y(u1) > 15 and abre_(u) > 2.4:
            for s in (-1, 1): barra('CP', CRUCETA, P(s * abre_(u), ZC + u, arco_y(u)), P(-s * abre_(u1), ZC + u1, arco_y(u1)), 0.7)
for u in us[2:-2]:                                                                   # la red de péndolas
    for s in (-1, 1):
        for d_ in (-19.0, 19.0):
            if abs(u + d_) < LUZ_ARCO - 4: barra('CP', PENDOLA, P(s * abre_(u), ZC + u, arco_y(u) - 1.4), P(s * (M9 + 0.1), ZC + u + d_, 0.4), 0.3)
for z in np.arange(-920.0, 200.0, 40.0):                                             # el canto del tablero, la panza y, lejos, la calzada
    z = float(z); z1 = z + 40.0; y0, y1 = sube_tab(z), sube_tab(z1)
    for s in (-1, 1):
        for h0, h1, m_ in ((-2.6, -0.5, CANTO[2]), (-0.5, 0.0, CANTO[0]), (0.0, 0.34, CANTO[1])): cara('CP', m_, [P(s * (M9 + 0.06), z, y0 + h0), P(s * (M9 + 0.06), z1, y1 + h0), P(s * (M9 + 0.06), z1, y1 + h1), P(s * (M9 + 0.06), z, y0 + h1)], hacia=V((s, 0, 0)))
        if z < -256: barra('CP', CANTO[0], P(s * 9.7, z, y0 + 1.2), P(s * 9.7, z1, y1 + 1.2), 0.2)
    if z != -80.0: zf = -96.0 if z == -120.0 else z1; cara('CP', CANTO[2], [P(-M9, z, y0 - 2.6), P(M9, z, y0 - 2.6), P(M9, zf, y1 - 2.6), P(-M9, zf, y1 - 2.6)], hacia=-ARRIBA)
    if z1 <= -250: cara('CP', CANTO[3], [P(-M9, z, y0), P(M9, z, y0), P(M9, z1, y1), P(-M9, z1, y1)], hacia=ARRIBA)
def bajar (desde, dy):
    """Todo lo hecho desde esa marca, `dy` metros más abajo (el río entero se hace a ras de cero)."""
    for clave, (bm, _, _) in H.lotes.items():
        bm.verts.ensure_lookup_table()
        for v in bm.verts[desde.get(clave, 0):]: v.co.z += dy
m_rio = marca()
for pz in [Z_A0, Z_A1] + [Z_A0 + 72.0 * k for k in (1, 2, 3)] + [Z_A1 - 72.0 * k for k in range(1, 5)]:   # las pilas: dos patas en uve sobre su tajamar
    arco = pz in (Z_A0, Z_A1); gordo = 2.4 if arco else 1.6; y0 = alto_suelo(0.0, pz); y1 = -Y_HIELO + sube_tab(pz) - 2.4
    for s in (-1, 1):
        barra('T', HORMIGON, P(s * 4.4, pz, y0 + 1.0), P(s * 8.0, pz, y1), gordo * 1.5)
        if arco: barra('CP', ARCO[1], P(s * (abre_(LUZ_ARCO) + 0.0), pz, -Y_HIELO + 2.4), P(s * 8.4, pz, y1 - 2.0), 2.6)
    caja('T', HORMIGON, -8.6, 8.6, pz - gordo * 1.6, pz + gordo * 1.6, y0 - 1.0, y0 + 2.2, techo=BLANCO, baldosa=6.0)
print('PUENTE', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 5. EL RÍO, LAS ORILLAS Y LA CIUDAD, SEGÚN EL PLANO (a ras de cero; al final se baja todo)
# ==================================================================================
en_zona = lambda x0, x1, z0, z1: (lambda x, z: ((x - x0) / (x1 - x0), 1 - (z - z0) / (z1 - z0)))
UV_R, UV_L = en_zona(RX0, RX1, RZ0, RZ1), en_zona(MX0, MX0 + MW, MZ0, MZ0 + MH)
def pasos_ (*q): return [v for a, b, p in q for v in np.linspace(a, b, max(1, round((b - a) / p)), endpoint=False)]
XS = pasos_((MX0, RX0, 70), (RX0, RX1, 24), (RX1, MX0 + MW, 70)) + [MX0 + MW]; ZS = pasos_((MZ0, -1700, 90), (-1700, RZ0, 48), (RZ0, RZ1, 24), (RZ1, MZ0 + MH, 60)) + [MZ0 + MH]
def suelo_lejos (x0, x1, z0, z1):
    xm, zm = (x0 + x1) / 2, (z0 + z1) / 2
    if not any(seve(a, b, 19.0) for a in (x0, xm, x1) for b in (z0, zm, z1)): return None
    return (RIO, UV_R) if RX0 < xm < RX1 and RZ0 < zm < RZ1 else (LEJOS, UV_L)
terreno_plano('G', [(MX0, MZ0), (MX0 + MW, MZ0), (MX0 + MW, MZ0 + MH), (MX0, MZ0 + MH)], XS, ZS, suelo_lejos, y=lambda x, z: alto_suelo(x, z))
for l in RESALTOS:                                                                   # los torosy: losas de hielo montadas unas sobre otras
    for (xa, za), (xb, zb) in zip(l, l[1:]):
        for _ in range(3):
            s_ = random.random(); x, z = xa + (xb - xa) * s_ + random.uniform(-1.2, 1.2), za + (zb - za) * s_ + random.uniform(-1.6, 1.6)
            if not seve(x, z) or random.random() < 0.25: continue
            bloque('T', random.choice((HIELO_B, BLANCO, BLANCO)), en(x, z, -0.25, random.uniform(0, 3.1), (random.uniform(-0.6, 0.6), random.uniform(-0.6, 0.6))), (random.uniform(1.0, 2.8), random.uniform(0.8, 1.8), random.uniform(0.35, 1.3)), baldosa=5.0, mella=0.2)
for i in range(46):                                                                  # el hielo que levantó el tronco al salir: losas de canto alrededor, agua negra entre ellas
    a_ = random.uniform(0, 6.28); r = random.uniform(13.5, 24.0); x, z = -2.5 + r * math.cos(a_), -81.5 + r * 1.05 * math.sin(a_); t_ = max(0.35, 2.4 - (r - 13.5) * 0.17)
    bloque('T', HIELO_B if r < 18 else BLANCO, en(x, z, -0.3, -a_ + random.uniform(-0.4, 0.4), (random.uniform(-0.3, 0.3), -0.75 * t_ / 2.4)), (random.uniform(2.2, 4.6), random.uniform(2.0, 4.0), random.uniform(0.5, 0.9)), baldosa=5.0, mella=0.16)
cara('CP', AGUA_N, [P(-2.5 + (18.5 + 3.0 * math.sin(3 * t + 1)) * math.cos(t), -81.5 + (18.5 + 3.0 * math.sin(3 * t + 1)) * math.sin(t), 0.05) for t in np.linspace(0, 2 * math.pi, 26, endpoint=False)], hacia=ARRIBA)
def tienda_cubo (x, z, giro, color, luz, g='T'):
    """La tienda de los pescadores del Obi: un cubo de nailon tirante con cada cara abombada hacia
    fuera por sus varillas, la puerta y, al lado, el cajón, la barrena y el agujero."""
    nailon, dentro = NYLON[color]; gl = 'CP' if luz else g; m_ = dentro if luz else nailon; a, h = random.uniform(0.95, 1.25), random.uniform(1.85, 2.15); m4 = en(x, z, 0.0, giro); q = lambda u, v, y: m4 @ V((u, v, y))
    for k in range(4):
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[k]; e = lambda u, v, y: q(c * u - s * v, s * u + c * v, y); cen_ = e(a + 0.34, 0.0, h * 0.52); esq = [e(a, -a, 0.0), e(a, a, 0.0), e(a * 0.94, a * 0.94, h), e(a * 0.94, -a * 0.94, h)]
        for p0, p1 in zip(esq, esq[1:] + esq[:1]): cara(gl, m_, [p0, p1, cen_], hacia=cen_ - q(0, 0, h * 0.5))
    ce = q(0, 0, h + 0.3); te = [q(u * a * 0.94, v * a * 0.94, h) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for p0, p1 in zip(te, te[1:] + te[:1]): cara(g, BLANCO, [p0, p1, ce], hacia=ARRIBA)
    cara(g, PUERTA, [q(a + 0.16, -0.36, 0.02), q(a + 0.16, 0.36, 0.02), q(a + 0.3, 0.26, h * 0.66), q(a + 0.3, -0.26, h * 0.66)], hacia=q(3, 0, 0) - q(0, 0, 0))
    cubo(g, random.choice(CHAPA), q(a + 1.3, 0.9, 0.2), (0.6, 0.4, 0.4), giro); barra(g, HIERRO, q(a + 1.5, -0.7, 0.0), q(a + 1.5, -0.7, 1.15), 0.06)
for x, z, giro, color, luz in TIENDAS:
    if seve(x, z): tienda_cubo(x, z, giro, color, luz)
for i, (x, z, *_ ) in enumerate(TIENDAS[:60]):                                       # los coches, con la nieve encima, junto a las tiendas
    x, z = x + random.choice((-5.0, 5.0)), z + random.uniform(-3, 3)
    if i % 2 or not seve(x, z) or any(math.hypot(x - q[0], z - q[1]) < 3.6 for q in TIENDAS) or abs(x + 196) < 16 and abs(z + 62) < 30: continue
    gi = random.uniform(0, 6.28); fu = random.random() < 0.45; coche_vivo('T', x, z, gi, 0.0, random.choice(CHAPA), CRISTAL, furgon=fu); elipsoide('T', BLANCO, en(x, z, 1.92 if fu else 1.36, gi), (0.75, 1.3 if fu else 0.9, 0.14))
def moto_nieve (x, z, giro, grupo='EV'):
    """Una moto de nieve abandonada: el capó de color, el asiento, el parabrisas,
    los dos esquís delante y la oruga detrás."""
    m4 = en(x, z, 0.0, giro)
    def p (dx, dz, y):                                                   # un punto de la moto, girado con ella
        return m4 @ V((dx, dz, y))
    chapa = random.choice(CHAPA)
    elipsoide(grupo, chapa, en(x, z, 0.45, giro) @ M.Translation(V((0, 0.55, 0))), (0.42, 0.75, 0.3))
    bloque(grupo, PUERTA, en(x, z, 0.5, giro) @ M.Translation(V((0, -0.35, 0))), (0.45, 1.0, 0.22), baldosa=1.0, mella=0.02)
    bloque(grupo, HIERRO, en(x, z, 0.08, giro) @ M.Translation(V((0, -0.35, 0))), (0.42, 1.3, 0.3), baldosa=1.0, mella=0.02)
    barra(grupo, CRISTAL, p(-0.3, 0.1, 0.72), p(0.3, 0.1, 0.72), 0.04)
    cara(grupo, CRISTAL, [p(-0.3, 0.12, 0.7), p(0.3, 0.12, 0.7), p(0.25, 0.0, 1.05), p(-0.25, 0.0, 1.05)])
    for sx in (-0.35, 0.35):
        barra(grupo, HIERRO, p(sx, 1.4, 0.02), p(sx, 0.4, 0.02), 0.08)
        barra(grupo, HIERRO, p(sx, 1.4, 0.02), p(sx, 1.55, 0.14), 0.08)
    barra(grupo, HIERRO, p(-0.3, -0.05, 0.85), p(0.3, -0.05, 0.85), 0.05)                       # el manillar
for l in RODADAS[-3:]:
    for k in range(6, len(l) - 4, 13): moto_nieve(l[k][0], l[k][1], math.atan2(l[k + 1][0] - l[k][0], -(l[k + 1][1] - l[k][1])), 'T')
for x, z, mx_, mz_ in ROJOS:                                                         # la pista de hockey: porterías, bancos de nieve y cuatro focos
    for s in (-1, 1):
        zz = z + s * 22.5; f_ = ((x - 1.1, zz, 0.0), (x - 1.1, zz, 1.3), (x + 1.1, zz, 1.3), (x + 1.1, zz, 0.0))
        for p0, p1 in zip(f_, f_[1:]): barra('T', MAT_ROJO, P(*p0), P(*p1), 0.12)
        for d_ in (-1.1, 1.1): barra('T', MAT_ROJO, P(x + d_, zz, 1.3), P(x + d_, zz + s * 0.9, 0.0), 0.07)
        cara('T', BLANCO, [P(x - 1.1, zz, 1.3), P(x + 1.1, zz, 1.3), P(x + 1.1, zz + s * 0.9, 0.05), P(x - 1.1, zz + s * 0.9, 0.05)], hacia=P(0, s, 0.5) - P(0, 0, 0))
        for d_ in (-1, 1): px, pz = x + d_ * (mx_ + 1.6), z + s * 15.0; barra('T', HIERRO, P(px, pz, 0.0), P(px, pz, 7.0), 0.16); cubo('CP', FAROLA, P(px - d_ * 0.3, pz, 7.0), (0.9, 0.5, 0.4))
    for k in range(60):
        t_ = k / 60 * 2 * math.pi; px, pz = x + max(-1, min(1, 1.5 * math.cos(t_))) * (mx_ + 1.1), z + max(-1, min(1, 1.5 * math.sin(t_))) * (mz_ + 1.1); elipsoide('T', BLANCO, en(px, pz, 0.0, random.uniform(0, 3)), (1.3, 1.1, random.uniform(0.35, 0.6)))
JX, JZ = JORDAN                                                                      # la Iordán: la cruz abierta en el hielo para el baño de la Epifanía, y la cruz de hielo
for a_, b_ in (((-0.9, 3.0), (-3.6, 3.6)), ((-2.9, 2.9), (-1.9, -0.1))):
    cara('CP', AGUA_N, [P(JX + a_[0], JZ + b_[0], 0.06), P(JX - a_[0] if a_[0] == -0.9 else JX + a_[1], JZ + b_[0], 0.06), P(JX - a_[0] if a_[0] == -0.9 else JX + a_[1], JZ + b_[1], 0.06), P(JX + a_[0], JZ + b_[1], 0.06)], hacia=ARRIBA)
for x0, x1, z0, z1 in ((-1.3, -0.9, -4, -1.9), (0.9, 1.3, -4, -1.9), (-1.3, -0.9, -0.1, 4), (0.9, 1.3, -0.1, 4), (-3.3, -2.9, -2.3, 0.3), (2.9, 3.3, -2.3, 0.3), (-1.3, 1.3, -4, -3.6), (-1.3, 1.3, 3.6, 4), (-3.3, -0.9, -2.3, -1.9), (0.9, 3.3, -2.3, -1.9), (-3.3, -0.9, -0.1, 0.3), (0.9, 3.3, -0.1, 0.3)): caja('T', HIELO_B, JX + x0, JX + x1, JZ + z0, JZ + z1, 0.0, 0.34)
caja('T', HIELO_B, JX - 1.3, JX + 1.3, JZ - 7.4, JZ - 5.6, 0.0, 0.9)
for (x0, y0), (x1, y1), g_ in (((0, 0.9), (0, 5.4), 0.62), ((-1.5, 4.0), (1.5, 4.0), 0.5), ((-0.75, 4.75), (0.75, 4.75), 0.4), ((-0.8, 2.3), (0.8, 1.7), 0.4)): barra('CP', HIELO_LUZ, P(JX + x0, JZ - 6.5, y0), P(JX + x1, JZ - 6.5, y1), g_)
# La feria del hielo: la iglesia de hielo encendida, la matrioska y sus puestos.
MATRIOSKA = (FERIA[0] + 7.0, FERIA[1] - 3.0); ESCULTURA = (FERIA[0] - 4.0, FERIA[1] - 4.0)
def matrioska (x, z, alto=3.3):
    """La matrioska gigante de la feria del hielo: cuerpo rojo, delantal dorado
    con flores, pañuelo rojo y la cara mirando hacia la cámara y el campo."""
    k = alto / 3.3
    hx, hz = -math.copysign(0.45, x), 0.9                                   # hacia el campo y hacia la cámara
    n = math.hypot(hx, hz); hx, hz = hx / n, hz / n
    elipsoide('CP', MAT_ROJO, en(x, z, 1.25 * k), (1.05 * k, 1.05 * k, 1.3 * k), sub=2)
    elipsoide('CP', MAT_ORO, en(x + hx * 0.45 * k, z + hz * 0.45 * k, 1.0 * k), (0.75 * k, 0.75 * k, 0.95 * k), sub=2)
    for fx, fy, mat in ((0.0, 1.15, MAT_ROJO), (-0.28, 0.8, MAT_ROJO), (0.28, 0.8, MAT_ROJO), (0.0, 0.55, MAT_VERDE)):   # las flores del delantal
        px, pz = x + hx * 1.15 * k - hz * fx * k, z + hz * 1.15 * k + hx * fx * k
        elipsoide('CP', mat, en(px, pz, fy * k), (0.17 * k, 0.17 * k, 0.17 * k))
    yc = 2.75 * k                                                         # la cabeza, con el pañuelo
    elipsoide('CP', MAT_ROJO, en(x, z, yc), (0.66 * k, 0.66 * k, 0.66 * k), sub=2)
    elipsoide('CP', MAT_CARA, en(x + hx * 0.36 * k, z + hz * 0.36 * k, yc - 0.03 * k), (0.42 * k, 0.42 * k, 0.45 * k), sub=2)
    for lado in (-1, 1):
        ox, oz = -hz * lado * 0.15 * k, hx * lado * 0.15 * k
        elipsoide('CP', NEGRO, en(x + hx * 0.76 * k + ox, z + hz * 0.76 * k + oz, yc + 0.06 * k), (0.05 * k, 0.05 * k, 0.06 * k))           # los ojos
        elipsoide('CP', MAT_ROJO, en(x + hx * 0.72 * k + ox * 1.5, z + hz * 0.72 * k + oz * 1.5, yc - 0.14 * k), (0.08 * k, 0.08 * k, 0.07 * k))   # los coloretes
    elipsoide('CP', MAT_ROJO, en(x + hx * 0.78 * k, z + hz * 0.78 * k, yc - 0.24 * k), (0.07 * k, 0.05 * k, 0.03 * k))               # la boca
    cubo('T', PUERTA, P(x, z, 0.06), (2.6 * k, 2.6 * k, 0.12))          # la peana de tablas
m_f = marca(); matrioska(*MATRIOSKA, 3.3); crecer(m_f, MATRIOSKA, 1.9)
def escultura_hielo (x, z):
    """Una torre de iglesia rusa tallada en hielo y encendida por dentro: la peana,
    el cuerpo con sus ventanas, el tambor y la cúpula de cebolla."""
    bloque('T', HIELO_LUZ, en(x, z, 0.0, 0.3), (2.6, 2.6, 0.6), baldosa=3.0, mella=0.06)
    torno('CP', HIELO_LUZ, en(x, z, 0.6), [(0.95, 0.0), (0.95, 1.9), (0.75, 2.05), (0.7, 2.6)], lados=8)
    for t in np.linspace(0, 2 * math.pi, 4, endpoint=False):           # las ventanas, oscuras
        cubo('T', CRISTAL, P(x + 0.96 * math.cos(t + 0.39), z + 0.96 * math.sin(t + 0.39), 1.6), (0.18, 0.18, 0.7), t + 0.39)
    torno('CP', HIELO_LILA, en(x, z, 3.2), [(0.72, 0.0), (0.95, 0.35), (0.92, 0.75), (0.6, 1.15), (0.28, 1.5), (0.06, 1.85), (0.0, 1.95)], lados=12)
    barra('CP', HIELO_LUZ, P(x, z, 5.1), P(x, z, 5.9), 0.08)
    barra('CP', HIELO_LUZ, P(x - 0.25, z, 5.6), P(x + 0.25, z, 5.6), 0.07)
    for dx, dz in ((-1.9, 0.6), (0.4, 1.9)):                              # dos torrecillas más bajas
        torno('CP', HIELO_LUZ, en(x + dx, z + dz, 0.0), [(0.45, 0.0), (0.45, 1.3)], lados=6)
        torno('CP', HIELO_LILA, en(x + dx, z + dz, 1.3), [(0.38, 0.0), (0.48, 0.2), (0.3, 0.6), (0.0, 0.95)], lados=8)
m_f = marca(); escultura_hielo(*ESCULTURA); crecer(m_f, ESCULTURA, 2.1)
for k in range(9): a_ = k * 0.7; x, z = FERIA[0] + 13.0 * math.cos(a_), FERIA[1] + 11.0 * math.sin(a_); caja('T', random.choice(CHAPA[:2]), x - 1.3, x + 1.3, z - 1.0, z + 1.0, 0.0, 2.1); tejado('T', BLANCO, x - 1.6, x + 1.6, z - 1.3, z + 1.3, 2.1, 0.8, piñon=CHAPA[2]); cubo('CP', VENTANA, P(x, z + 1.03, 1.3), (1.7, 0.06, 0.7))
BX, BZ0, BZ1 = -52.0, -178.0, -124.0                                                 # la barcaza que atrapó el hielo, con la proa al puente
prisma('T', OXIDO_T, [(BX - 4.6, BZ1), (BX + 4.6, BZ1), (BX + 5.0, BZ0 + 9.0), (BX, BZ0), (BX - 5.0, BZ0 + 9.0)], -0.6, 3.0, techo=BLANCO, baldosa=4.0); caja('T', CHAPA[2], BX - 3.0, BX + 3.0, BZ1 - 10.0, BZ1 - 1.5, 3.0, 6.4, techo=BLANCO, baldosa=4.0); cubo('CP', VENTANA, P(BX, BZ1 - 1.44, 5.2), (4.4, 0.06, 0.8)); barra('T', HIERRO, P(BX, BZ1 - 5.0, 6.4), P(BX, BZ1 - 5.0, 10.4), 0.2)
k_de = lambda d: 1.0 if d < 900 else min(1.0, 1.6 * d / (900 + (d - 900) / 0.45))        # lo acercado, algo más bajo
n_ed = 0
for c in DATOS['casas']:
    p = [tuple(q) for q in c['p']]; x, z = sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
    if not seve(x, z, 15.0) or abs(x) < 16 and z > -940: continue
    n = c['n'] or (random.choice((5, 9, 9)) if c['a'] > 300 else random.choice((2, 3, 5))); h = (min(c['h'], 80.0) or 3.0 * n + 1.5) * k_de(math.hypot(x, z)); y = alto_suelo(x, z); par = random.choice(PANELES); n_ed += 1; u0 = random.randrange(8) / 8
    for a, b, f in lados_de(p):
        m = (P(*a, y + h) + P(*b, y + h)) / 2; l = math.hypot(b[0] - a[0], b[1] - a[1])
        if all((k - m).dot(f) <= 0 for k in CAM3): continue
        w = max(1, round(l / 3.3)) / 8; cara('CP', par[0 if f.x * SOL[0] - f.y * SOL[2] > 0.1 else 1], [P(*a, y - 0.5), P(*b, y - 0.5), P(*b, y + h), P(*a, y + h)], uvs=[(u0, 0), (u0 + w, 0), (u0 + w, n / 8), (u0, n / 8)], hacia=f)
    for tri in tessellate_polygon([[P(*q) for q in p]]):
        e = [P(*p[i], y + h) for i in tri]
        if (e[1] - e[0]).cross(e[2] - e[0]).length > 0.01: cara('CP', TEJADO_N, e, hacia=ARRIBA)
print('CASAS', n_ed)
for x, z, h in DATOS['chimeneas']:
    if seve(x, z): torno('CP', CANTO[0], en(x, z, 3.0), [(3.4, 0.0), (2.1, h * 0.9)], lados=8, tapas=(False, True)); print('CHIMENEA', round(x), round(z), round(3 + h * 0.9))
def pino_nevado (x, z, y, h):
    """Un pino de la Roshcha visto de lejos: dos faldas oscuras con la nieve encima."""
    g0, r_, m_ = random.random() * 6, h * random.uniform(0.2, 0.27), random.choice(PINAR)
    for (ra, ya, yb), k in (((r_, 0.1, 0.72), 0), ((r_ * 0.66, 0.45, 1.0), 1)):
        c = P(x, z, y + h * yb)
        for i in range(5):
            a0, a1 = g0 + k + i * 1.2566, g0 + k + (i + 1) * 1.2566; p0, p1 = P(x + ra * math.cos(a0), z + ra * math.sin(a0), y + h * ya), P(x + ra * math.cos(a1), z + ra * math.sin(a1), y + h * ya); cara('T', BLANCO if random.random() < 0.42 else m_, [p0, p1, c], hacia=(p0 + p1) / 2 - P(x, z, y + h * ya) + V((0, 0, 0.3)))
def escarchado (x, z, y, h):
    """Un álamo del río cuajado de escarcha: el vapor del Obi se hiela en las ramas."""
    g0, r_, m_ = random.random() * 6, h * random.uniform(0.3, 0.42), random.choice(ESCARCHA); c = P(x, z, y + h); aro = lambda q, yy: [P(x + r_ * q * random.uniform(0.8, 1.2) * math.cos(g0 + i * 1.2566), z + r_ * q * random.uniform(0.8, 1.2) * math.sin(g0 + i * 1.2566), y + h * yy) for i in range(5)]; a_, b_ = aro(0.5, 0.12), aro(1.0, 0.55)
    for i in range(5):
        j = (i + 1) % 5; d = (b_[i] + b_[j]) / 2 - P(x, z, y + h * 0.55); cara('T', m_, [a_[i], a_[j], b_[j], b_[i]], hacia=d); cara('T', m_, [b_[i], b_[j], c], hacia=d + V((0, 0, 1)))
    barra('T', TRONCO, P(x, z, y - 0.3), P(x, z, y + h * 0.3), 0.3)
n_ar = n_f = 0
def abedul_helado (x, z, y, h, ramas=None):
    """Un abedul cuajado de escarcha, visto de cerca: el tronco claro, tres o cuatro ramas que suben
    y cada una con su nube de ramitas blancas, más alta que ancha y deshilachada."""
    m_ = random.choice(ESCARCHA); g0 = random.random() * 6.28; cruz = P(x + random.uniform(-0.4, 0.4), z + random.uniform(-0.4, 0.4), y + h * 0.34); barra('T', CORTEZA, P(x, z, y - 0.3), cruz, 0.034 * h)
    for k in range(ramas or random.choice((3, 4))):
        a = g0 + k * 1.9; d = h * (0.03 if k == 0 else random.uniform(0.11, 0.19)); px, pz, py = x + d * math.cos(a), z + d * math.sin(a), y + h * (0.74 if k == 0 else random.uniform(0.47, 0.64)); ry = h * ((0.27 if ramas is None else 0.34) if k == 0 else random.uniform(0.17, 0.24) if ramas is None else random.uniform(0.24, 0.3)); rx = ry * random.uniform(0.46, 0.6)
        barra('T', CORTEZA, cruz, P(px, pz, py), 0.016 * h); copa('T', m_, px, pz, py, rx, ry, sub=1, baila=0.2); fleco('T', m_, px, pz, py, rx, ry, 9 if ramas is None else 7, 0.115 * h)
abeto_helado = lambda x, z, y, h: abeto_rico('T', x, z, y, h / 8.2, [PINO_C], BLANCO, lados=8, capas=5)
def planta_arbol (x, z, isla):
    global n_ar, n_f
    d, y = cerca_de(x, z), alto_suelo(x, z) - 0.2; n_ar += 1; h = random.uniform(7.0, 13.0) * (1.0 if math.hypot(x, z) < 900 else 0.75)
    if d < 330:                                                                        # cerca: los cien primeros con todas sus ramas; los demás, con dos
        if random.random() < 0.24: n_ar -= 1; return
        n_f += 1; pino_ = random.random() < 0.24
        if pino_: abeto_helado(x, z, y, h * 1.2)
        else: abedul_helado(x, z, y, h * 1.15, None if n_f < 100 else 2)
    else: (escarchado if isla or random.random() < 0.35 else pino_nevado)(x, z, y, h)
for x, z, isla in sorted(DATOS['arboles'], key=lambda q: cerca_de(q[0], q[1])):
    if abs(x) > 15 and seve(x, z, 15.0) and cerca_de(x, z) > 26: planta_arbol(x, z, isla)
for _ in range(12000):                                                                # los de las orillas, que el plano no cuenta: más espesos junto al agua
    x, z = random.uniform(-900, 700), random.uniform(-1500, 420); b_ = float(mira(MASC_B, np.array([x], np.float32), np.array([z], np.float32))[0])
    if b_ < 0.62 or n_ar > 2200 or vn(x / 40.0, z / 40.0) + (0.25 if b_ < 0.97 else 0.0) < 0.6 or abs(x) < 20 or not seve(x, z, 15.0) or cerca_de(x, z) < 26 or mira(MASC[..., 2], np.array([x], np.float32), np.array([z], np.float32))[0] > 0.2: continue
    planta_arbol(x, z, z > -300 or random.random() < 0.55)
for _ in range(9000):                                                                 # y las arboledas de la otra orilla, entre los barrios
    x, z = random.uniform(-900, 1100), random.uniform(-2300, -560)
    if n_ar > 3000 or vn(x / 90.0 + 7, z / 60.0) < 0.56 or abs(x) < 24 or not seve(x, z, 14.0) or mira(MASC_B, np.array([x], np.float32), np.array([z], np.float32))[0] < 0.8 or mira(MASC[..., 2], np.array([x], np.float32), np.array([z], np.float32))[0] > 0.2: continue
    n_ar += 1; (pino_nevado if random.random() < 0.6 else escarchado)(x, z, alto_suelo(x, z) - 0.2, random.uniform(8.0, 14.0))
print('ARBOLES', n_ar, n_f, round(time.time() - H.E.t0, 1), 's')
rect('CP', LLANURA, -4300.0, 4300.0, -4300.0, 2600.0, -2.5)                          # la llanura de Siberia, hasta el horizonte
bajar(m_rio, Y_HIELO)
def boveda (radio, na=64, ne=12):
    """La cúpula del cielo con la imagen en espejo a un lado y a otro del eje: el doble de fina delante, y sin costura.
    El eje del espejo va a 75 grados a la derecha, donde no mira ninguna parada."""
    p = lambda i, j: (lambda az, el: P(radio * math.cos(el) * math.sin(az), -60.0 - radio * math.cos(el) * math.cos(az), radio * math.sin(el)))(2 * math.pi * i / na + math.radians(75), math.radians(-3 + 93 * j / ne))
    u = lambda i: 0.0015 + 0.997 * abs(1 - (i / na) * 2); w = lambda j: max(0.0, (-3 + 93 * j / ne) / 90)
    for i in range(na):
        for j in range(ne): cara('CP', CIELO, [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)], uvs=[(u(i), w(j)), (u(i + 1), w(j)), (u(i + 1), w(j + 1)), (u(i), w(j + 1))])
boveda(4200.0)

# ==================================================================================
# 6. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'P': ('luzS-pista', 'atlas', 'luzS'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-novosibirsk', ['P', 'EV', 'EP']), ('lugar-novosibirsk-ciudad', ['G', 'T', 'CP'])],
    # Amanecer de enero a 30 bajo cero: el sol bajo, rosado, y el azul del cielo llenando las sombras.
    sol_hacia=SOL, sol_color=(1.0, 0.80, 0.66), sol_fuerza=3.4, sol_ancho=3.0, cielo_fuerza=0.42, cielo_altura=30, cielo_giro=150,
    escala=0.9, satura=0.85, no_alumbran=('CP',), suaves=('quitina', 'nieve-monton'), fundir=True)
