# Punta Cana: la playa de Bávaro, a media mañana. REHECHA el 14/12/2026.
#   blender -b -P herramientas/blender/lugar_puntacana.py              (entero)
#   blender -b -P herramientas/blender/lugar_puntacana.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_puntacana.py -- --reusar  (retocar la luz)
#
# La del 10/10 era una tira de arena recta con una fila de palmeras iguales: «muy
# básico, muy recto, sin vida». Isidro, al ver Tarragona: «los mapas me gustan más así,
# detallados; haz lo mismo en otros». Se conserva el sitio y lo que cuenta la misión: la
# playa, el muelle que nadie construyó y los alienz que salen del mar.
#
# Cómo está puesto. Todo sigue UNA línea curva (`L`, el borde del palmeral): la playa
# baja recta hacia la punta y allí DOBLA A LA DERECHA, así que de frente queda el mar, y
# en él el muelle alien. De izquierda a derecha, jugando:
#   · el Caribe con sus olas y el muelle redondo de tablas, tomado por la base alien;
#   · la arena, con su raya de sargazo, huellas, kayaks, la red de vóley y un catamarán;
#   · el palmeral que se echa sobre la playa, las palapas, las hamacas y el bar de cana.
# Solo en el vuelo: el palmeral hasta los hoteles bajos, las piscinas y la barrera de coral.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import *

SOL = (0.5, 0.72, 0.5)                   # media mañana: alto, de la derecha y la espalda; las palmeras echan su sombra en la arena
iniciar('puntacana', 4131, eje=(0.0, -80.0), encendidas=0.0, reflejo=(0.1, 0.2, 0.26))

MAR_Y = -0.3
BASE = (-12.6, -44.0)                    # sobre el muelle redondo de tablas, en el agua
MUELLE, Z_MUELLE, Z_FIN = 4.0, -64.0, -152.0
L = Linea([(150, 900), (95, 560), (52, 320), (22, 160), (11.5, 80), (9.8, 30), (10.8, 0), (10.0, -24), (11.4, -44), (14.2, -60), (24, -74), (48, -85), (92, -97), (170, -128), (300, -190), (520, -330), (900, -640)])
def ancho (s):
    """De la orilla al palmeral, con sus lenguas y sus senos."""
    w = 17.2 + 0.45 * math.sin(s / 5.1) + 0.3 * math.sin(s / 2.6 + 1.0) + 0.3 * math.sin(s / 13.0 + 2.0)
    return w + 12.0 * sm(20, 170, -s) + 9.0 * sm(120, 260, s) - 2.5 * sm(58, 74, s) * (1 - sm(90, 130, s)) + 1.6 * math.sin(s / 23.0) * (sm(80, 120, s) + sm(20, 60, -s))
PL = Playa(L, ancho, MAR_Y, duna=(0.15, 0.7), paso=(-72, 6))

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -11.0, 11.0, -70.0, 12.0
PW, PH_ = 1024, 3072
_ori = sorted((L.C(s, -ancho(s))[::-1] for s in np.arange(-20.0, 66.0, 0.5)))

def tex_pista ():
    """La arena de coral, casi blanca: la mojada, la raya de sargazo que deja la marea,
    hojas de palma caídas, pisadas, rodadas del quad y lo que la gente dejó."""
    a = arena_base(PH_, PW, 0xf0e3c8, 0xe8d8b8, (0.34, 0.5))
    q = Huellas(a, PX0, PX1, PZ0, PZ1)
    mx, mz = q.malla()
    zs = PZ0 + (np.arange(PH_) + 0.5) / q.kz
    b = mx - np.interp(zs, [p[0] for p in _ori], [p[1] for p in _ori]).astype(np.float32)[:, None]
    tuerce = (nube(PH_, PW, 40, 4) - 0.5) * 1.3
    mojar(a, b, tuerce, alga=(0.34, 0.22, 0.08))
    # El sargazo: montones pardos, que en Bávaro los hay de verdad.
    mont = np.exp(-((b - 4.0 - tuerce) / 0.5) ** 2) * np.clip((nube(PH_, PW, 60, 9) - 0.55) * 5, 0, 1) * (0.5 + 0.5 * nube(PH_, PW, 700, 240))
    a = q.a = a * (1 - 0.62 * mont[..., None]) + np.array((0.3, 0.19, 0.08), np.float32) * 0.62 * mont[..., None]
    q.pisadas(120, -5.0, 9.4, (0.08, 0.2))
    q.rodadas(lambda z: 5.0 + 1.5 * np.sin(z / 15.0 + 0.4) + 0.5 * np.sin(z / 5.5), 0.15, 1.2)
    # Las sombras de las palmeras de verdad se hornean; esto son sus hojas caídas, secas.
    for x, z, an in ((7.0, -7.0, 0.5), (4.8, -27.0, -0.9), (7.6, -38.0, 1.9), (2.0, -55.0, 0.3), (-2.8, -20.0, 2.4)):
        ca, sa = math.cos(an), math.sin(an)
        for i in range(34):
            t = i / 34 * 2.6 - 1.3
            ancho_h = 0.5 * math.sin(math.pi * min(1, (i + 3) / 34)) * random.uniform(0.8, 1.1)
            for lado in (-1, 1):
                for k in range(5):
                    u, v = lado * ancho_h * k / 5, t - 0.3 * k / 5
                    q.tinta(x + u * ca - v * sa, z + u * sa + v * ca, 0.05, (0.5, 0.36, 0.2) if i % 3 else (0.38, 0.27, 0.15), 0.75)
    q.alfombra(6.4, -16.0, 0.95, 1.9, 0.35, rayas((0.86, 0.3, 0.26), (0.95, 0.9, 0.82)))
    q.alfombra(3.6, -46.0, 0.95, 1.9, -0.5, rayas((0.1, 0.5, 0.6), (0.94, 0.92, 0.85)))
    q.alfombra(-3.2, -11.0, 0.95, 1.9, 0.9, rayas((0.95, 0.7, 0.2), (0.9, 0.36, 0.3), 0.4))
    # El campo de vóley: la cinta azul medio tapada.
    for x0, z0, x1, z1 in ((-1.6, -29.0, 6.0, -29.6), (-1.3, -38.4, 6.2, -39.0), (-1.6, -29.0, -1.3, -38.4), (6.0, -29.6, 6.2, -39.0)):
        n = int(math.hypot(x1 - x0, z1 - z0) / 0.06)
        for i in range(n):
            if vn(i / 9.0, x0 + z1) > 0.36:
                q.tinta(x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n + 0.05 * math.sin(i / 11), 0.05, (0.16, 0.42, 0.7), 0.8)
    for x, z, r_ in ((2.4, -13.5, 1.2), (-3.2, -44.0, 1.5), (3.6, -58.0, 1.4)):
        q.quemado(x, z, r_)
    q.rastro(11, -4.0, 4.0, (9.0, 24.0))
    q.motas(1700, ((0.98, 0.95, 0.9), (0.94, 0.76, 0.7), (0.74, 0.66, 0.56), (0.55, 0.42, 0.28), (0.96, 0.88, 0.8)))
    # Hacia las puntas se queda en la arena del resto de la playa, sin raya.
    lisa = tejar(foto('sand_01', 512, 0xf0e3c8, 0.34), PH_, PW)
    lisa *= (1 - 0.13 * np.clip((5.2 + tuerce * 1.4 - b) / 2.4, 0, 1) - 0.27 * np.clip((3.0 + tuerce - b) / 1.1, 0, 1))[..., None]
    t = np.clip(np.maximum((PZ0 + 12 - mz) / 8, (mz - (PZ1 - 7)) / 6) + (nube(PH_, PW, 60, 16) - 0.5) * 0.7, 0, 1)[..., None]
    return guardar('pista', np.clip((a * (1 - t) + lisa * t) * 1.02, 0, 1), 88)

TX0, TX1, TZ0, TZ1 = 0.0, 150.0, -190.0, 110.0
def tex_tierra ():
    """El suelo del palmeral, en planta: arena con hojarasca, hierba a corros y senderos."""
    W, Hh = 768, 1536
    arena, hoja = tejar(foto('sand_01', 128, 0xe6d6b4, 0.5), Hh, W), tejar(foto('sparse_grass', 128, 0x94805a, 0.8), Hh, W)
    verde = tejar(foto('leafy_grass', 128, 0x6f8f44, 0.8), Hh, W)
    n = lambda cy, cx: nube(Hh, W, cy, cx) * 0.6 + nube(Hh, W, cy * 3, cx * 3) * 0.4
    a = arena * (1 - 0.75 * np.clip((n(40, 20) - 0.45) * 4, 0, 1)[..., None]) + hoja * 0.75 * np.clip((n(40, 20) - 0.45) * 4, 0, 1)[..., None]
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    mx, mz = TX0 + xx / W * (TX1 - TX0), TZ0 + yy / Hh * (TZ1 - TZ0)
    m = (np.clip((n(26, 13) - 0.46 + np.clip((mx - 24) / 60, 0, 0.3)) * 5, 0, 1))[..., None]
    a = a * (1 - m) + verde * m
    for c, w in ((26.0, 1.3), (58.0, 1.8)):                                               # senderos de arena entre las palmeras
        d = np.abs(mx - c - 6 * np.sin(mz / 19.0 + c) - 2 * np.sin(mz / 7.0) - np.clip(-60 - mz, 0, 200) * 1.1)
        t = (np.clip((w - d) / 0.8, 0, 1) * 0.85)[..., None]
        a = a * (1 - t) + arena * t
    a *= (0.8 + 0.4 * n(14, 7))[..., None]
    return guardar('tierra', np.clip(a, 0, 1), 86)

def tex_cana (tono=(0.66, 0.55, 0.38)):
    """El techo de hoja de palma seca: hebras que bajan, en tandas que se montan. v baja del pico al alero."""
    n = 256
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    hebra = nube(n, n, 5, 128) * 0.6 + nube(n, n, 14, 90) * 0.4
    a = np.array(tono, np.float32) * (0.55 + 0.75 * hebra)[..., None]
    f = (yy / n * 5 + 0.12 * nube(n, n, 4, 30)) % 1.0
    a *= (0.72 + 0.34 * f)[..., None]
    a *= (0.9 + 0.2 * nube(n, n, 6, 6))[..., None]
    return guardar('cana', np.clip(a, 0, 1), 86)
def tex_tabla (nombre='tablas', tono=(0.62, 0.5, 0.36)):
    """Tablas a lo ancho, cada una de su tono y con sus clavos. 2,4 × 2,4 m."""
    n = 256
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    k = np.floor(yy / 16)
    t = np.sin(k * 12.9898) * 43758.5; t = t - np.floor(t)
    a = np.array(tono, np.float32) * ((0.7 + 0.45 * t) * (0.82 + 0.36 * nube(n, n, 90, 7)))[..., None]
    a[(yy % 16) < 1.6] *= 0.35
    return guardar(nombre, np.clip(a, 0, 1), 86)
H.LETRAS.update({
    'B': ['11110', '10001', '11110', '10001', '11110'], 'V': ['10001', '10001', '10001', '01010', '00100'], 'R': ['11110', '10001', '11110', '10010', '10001'],
    'O': ['01110', '10001', '10001', '10001', '01110'], 'P': ['11110', '10001', '11110', '10000', '10000'], 'Y': ['10001', '01010', '00100', '00100', '00100'],
})
def tex_letrero ():
    W, Hh = 256, 96
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    a = np.array((0.16, 0.56, 0.6), np.float32) * (0.75 + 0.4 * nube(Hh, W, 30, 8))[..., None]
    a[(yy % 32) < 2] *= 0.5
    blanco = (0.96, 0.94, 0.86)
    escribir(a, 'PLAYA', 68, 10, 4, blanco)
    escribir(a, 'BAVARO', 52, 46, 5, (1.0, 0.86, 0.3))
    return guardar('letrero', np.clip(a, 0, 1), 88)

PISTA = material('pista', tex_pista(), rug=1.0)
ARENA = material('arena', tex_playa_larga(0xf0e3c8, 0xe8d8b8, alga=(0.34, 0.22, 0.08)), rug=1.0)
TIERRA = material('tierra', tex_tierra(), rug=1.0)
SELVA = material('selva', de_polyhaven('leafy_grass', 256, 0x5f8038, 0.7), rug=1.0)
MAR = material('agua-caribe', tex_mar_vivo([(0.0, (0.82, 0.94, 0.86)), (0.02, (0.56, 0.9, 0.86)), (0.08, (0.26, 0.82, 0.83)), (0.3, (0.1, 0.68, 0.79)), (0.62, (0.06, 0.52, 0.74)), (0.8, (0.03, 0.34, 0.64)), (1.0, (0.02, 0.22, 0.52))], 0.26), rug=0.1)
CANA = material('cana', tex_cana(), rug=1.0)
TABLA = material('tabla', tex_tabla(), rug=0.95)
TABLA_V = material('tabla-vieja', tex_tabla('tablas-v', (0.52, 0.48, 0.42)), rug=0.95)
LETRERO = material('letrero', tex_letrero(), rug=0.9)
AZOTEA = material('azotea', tex_azotea((0.8, 0.76, 0.68)))
TEJA = material('teja', de_polyhaven('ceramic_roof_01', 256, 0xb06a48, 0.8), rug=1.0)
ALIEN = material('casco-alien', color=(0.025, 0.035, 0.03), rug=0.5)
def tex_resina ():
    n = 256
    v = H._manchas_fft(H.E.rng, n, 1.5)
    a = np.array((0.2, 0.25, 0.22), np.float32) * (0.55 + 0.8 * v)[..., None]
    vena = np.exp(-((H._manchas_fft(H.E.rng, n, 1.7) - 0.5) / 0.018) ** 2)[..., None]
    return guardar('resina-piel', np.clip(a * (1 - 0.6 * vena) + np.array((0.2, 0.62, 0.36), np.float32) * 0.6 * vena, 0, 1), 86)
PIEL = material('cubierta-alien', tex_resina(), rug=0.6)
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
ESPUMA = material('arrecife', color=(0.86, 0.95, 0.94), rug=0.6)
MONTE_L = material('monte-lejos', color=(0.22, 0.36, 0.3), rug=1.0)
HOTELES = [material(f'f-hotel-{i}', tex_crema(f'hotel-{i}', c, balcon=0.95)) for i, c in enumerate([(0.94, 0.9, 0.8), (0.94, 0.8, 0.62), (0.84, 0.91, 0.9)])]
PISCINA = material('agua-piscina', color=(0.16, 0.62, 0.78), rug=0.1)
FIBRA = [material(f'fibra-{i}', color=c, rug=0.6) for i, c in enumerate([(0.85, 0.85, 0.8), (0.03, 0.34, 0.62), (0.82, 0.28, 0.03), (0.8, 0.6, 0.04), (0.7, 0.05, 0.1)])]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.82, 0.93, 0.96)), (0.07, (0.64, 0.87, 0.98)), (0.25, (0.38, 0.72, 0.98)), (0.6, (0.17, 0.52, 0.94)), (1.0, (0.08, 0.36, 0.85))],
    (SOL[0], SOL[2]), 0.6, (0.3, 0.26, 0.18), ((1.0, 1.0, 1.0), (0.94, 0.96, 1.0)), cuanta_nube=0.24), emite=1.0)
for i, c in enumerate([(0.11, 0.25, 0.045), (0.17, 0.31, 0.06), (0.25, 0.34, 0.08)]):           # el verde del cocotero, más claro y amarillo
    material(f'palma-{i}', color=c, rug=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. LA ARENA, EL PALMERAL Y EL MAR
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-60, 90), (-170, 60))
CERCA0, CERCA1 = -11.5, 60.0
PL.arena('GN', PISTA, np.linspace(CERCA0, CERCA1, 92), rect=(PX0, PX1, PZ0, PZ1))
PL.arena('GN', ARENA, list(np.linspace(CERCA1, 110, 26)) + list(np.arange(116, L.s1 - 2, 9.0)))
PL.arena('GN', ARENA, list(np.arange(L.s0 + 2, -26, 9.0)) + list(np.linspace(-25, CERCA0, 6)))

def tierra (x, z, s, o):
    """El suelo del palmeral: arranca a la altura de la duna y ondula hacia dentro."""
    borde = PL.duna[0] + PL.duna[1] * fbm(s / 4.0, 3.3)
    dentro = 0.5 + 1.1 * fbm(x / 16.0, z / 16.0) + 0.25 * vn(x / 3.1, z / 3.4)
    k = sm(0, 7, o)
    return borde * (1 - k) + dentro * k
uv_t = lambda x, z: (min(0.999, max(0.001, (x - TX0) / (TX1 - TX0))), min(0.999, max(0.001, 1 - (z - TZ0) / (TZ1 - TZ0))))
antes = None
for s in list(np.arange(-60, 130, 1.6)):                                                # la franja pegada a la arena, que la sigue
    fila = []
    for o in (0.0, 1.0, 2.2, 3.8, 6.0, 9.0, 13.0):
        x, z = L.C(float(s), o)
        fila.append((P(x, z, tierra(x, z, float(s), o)), uv_t(x, z)))
    if antes:
        for i in range(len(fila) - 1):
            q = [antes[i], antes[i + 1], fila[i + 1], fila[i]]
            cara('GN', TIERRA, [p for p, _ in q], uvs=[u for _, u in q], hacia=ARRIBA)
    antes = fila
def rejilla (grupo, mat, xs, zs, uv, baja):
    """El resto, en cuadrícula; por debajo de la franja y hundida del lado del mar."""
    t = []
    for z in zs:
        fila = []
        for x in xs:
            s, o = L.so(x, z)
            y = tierra(x, z, s, max(0.0, o)) - baja(s) * (1 - sm(9.5, 13, o)) - (min(4.0, -o * 0.6) if o < 0 else 0)
            fila.append((P(x, z, y), o, uv(x, z) if uv else None))
        t.append(fila)
    for j in range(len(zs) - 1):
        for i in range(len(xs) - 1):
            q = [t[j][i], t[j][i + 1], t[j + 1][i + 1], t[j + 1][i]]
            if max(k for _, k, _ in q) < 0:
                continue
            cara(grupo, mat, [p for p, _, _ in q], uvs=[u for _, _, u in q] if uv else None, hacia=ARRIBA, baldosa=None if uv else 9.0)
# En su propio mapa de luz: por debajo de la franja, en el mismo, ganaba la tapada y salía todo negro.
rejilla('G2', TIERRA, np.arange(TX0, TX1 + 1, 5.0), np.arange(TZ0, TZ1 + 1, 5.0), uv_t, lambda s: 0.45)
for x0, x1, z0, z1, p in ((-20, 1500, -1500, TZ0, 55.0), (-20, 1500, TZ1, 1500, 55.0), (TX1, 1500, TZ0, TZ1, 50.0)):
    rejilla('G2', SELVA, np.linspace(x0, x1, int((x1 - x0) / p) + 1), np.linspace(z0, z1, int((z1 - z0) / p) + 1), None, lambda s: 0.5)
suave('GN', TIERRA); suave('G2', TIERRA); suave('G2', SELVA)

xs = [-1500, -950, -600, -420, -330, -260, -200, -150, -110, -80, -58, -42, -30, -22, -16, -11, -7, -3, 1, 5, 9, 14, 20, 28, 38, 52, 70, 95, 130, 180, 250, 350, 500, 800, 1200, 1500]
zs = [-1500, -1000, -700, -500, -380, -300, -240, -190, -155, -130, -112, -99, -89, -81, -75, -70, -65, -58, -48, -36, -24, -12, 0, 14, 32, 55, 85, 125, 180, 260, 380, 560, 900, 1500]
PL.mar('EP', MAR, xs, zs, 420.0)
rect('CP', material('mar-hondo', color=(0.012, 0.13, 0.36), rug=0.1), -3200.0, 3200.0, -3200.0, 3200.0, MAR_Y - 0.5, 400.0)
PL.rompiente('RO', list(np.arange(L.s0 + 4, -14, 7.0)) + list(np.arange(-12, 100, 1.6)) + list(np.arange(104, L.s1 - 4, 7.0)))

# ==================================================================================
# 3. COSAS DE LA PLAYA
# ==================================================================================
def alto (x, z):
    s, o = L.so(x, z)
    return tierra(x, z, s, o) if o > 0 else PL.en(x, z)
def techo_cana (x, z, y, r, h, lados=12, grupo='P'):
    """Un techo de cana: cono algo hundido, con la falda despeinada."""
    m4 = en(x, z, y, random.random() * 6.28, (random.uniform(-0.03, 0.03), random.uniform(-0.03, 0.03)))
    torno(grupo, CANA, m4, [(r, 0.0), (r * 0.62, h * 0.42), (r * 0.3, h * 0.74), (0.06, h)], lados=lados, u_rep=max(2, round(r * 1.6)), v_m=h * 1.4, tapas=(False, False))
    torno(grupo, CANA, m4, [(r * 0.96, 0.02), (0.1, h * 0.9)][::-1], lados=lados, u_rep=3, v_m=2.0, tapas=(False, False))      # por dentro
    for i in range(int(r * 15)):
        a0 = 2 * math.pi * i / int(r * 15)
        q = lambda rr, an, hh: m4 @ V((rr * math.cos(an), rr * math.sin(an), hh))
        cara('EV', mt('palmaseca'), [q(r * 0.95, a0, 0.1), q(r * 0.95, a0 + 1.1 / (r * 7), 0.1), q(r * 1.05, a0 + 0.5 / (r * 7), -random.uniform(0.16, 0.36))], hacia=m4.to_3x3() @ V((math.cos(a0), math.sin(a0), 0.2)))
def tumbona (x, z, giro, tela):
    y = alto(x, z)
    m4 = en(x, z, y, giro)
    q = lambda a, b, c: m4 @ V((a, b, c))
    for sx in (-0.3, 0.3):
        barra('EV', mt('v-madera'), q(sx, -0.95, 0.3), q(sx, 0.95, 0.3), 0.06)
        for sy in (-0.8, 0.7):
            barra('EV', mt('v-madera'), q(sx, sy, 0.0), q(sx, sy, 0.3), 0.06)
    cara('EV', tela, [q(-0.32, -0.95, 0.35), q(0.32, -0.95, 0.35), q(0.32, 0.35, 0.35), q(-0.32, 0.35, 0.35)], hacia=ARRIBA)
    cara('EV', tela, [q(-0.32, 0.35, 0.35), q(0.32, 0.35, 0.35), q(0.32, 0.95, 0.85), q(-0.32, 0.95, 0.85)], hacia=ARRIBA)
def palapa (x, z, sillas=True):
    y = alto(x, z)
    barra('EV', mt('tronco-palmera'), P(x, z, y - 0.2), P(x + random.uniform(-0.1, 0.1), z, y + 2.7), 0.16)
    techo_cana(x, z, y + 1.95, random.uniform(1.6, 1.9), 1.15)
    torno('EV', mt('v-madera'), en(x, z, y + 0.7), [(0.4, 0), (0.4, 0.05)], lados=8, tapas=(True, True))
    if sillas:
        tela = random.choice((mt('v-tela-2'), mt('v-tela-1'), mt('v-tela-0'), mt('v-tela-4')))
        tumbona(x - 1.0, z + 0.9, 1.5 + random.uniform(-0.3, 0.3), tela); tumbona(x - 0.9, z - 1.1, 1.5 + random.uniform(-0.3, 0.3), tela)
def hamaca (x0, z0, x1, z1):
    tela = TELA()
    n = 8
    y0, y1 = alto(x0, z0) + 1.5, alto(x1, z1) + 1.5
    d = V((x1 - x0, -(z1 - z0), 0)).normalized(); l = V((-d.y, d.x, 0))
    pts = [P(x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n, y0 + (y1 - y0) * i / n - 0.95 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for i, (a_, b) in enumerate(zip(pts, pts[1:])):
        w0, w1 = [0.5 * math.sin(math.pi * k / n) ** 0.6 + 0.02 for k in (i, i + 1)]
        for sg in (1, -1):
            h = V((0, 0, 0.01 * sg))
            cara('EV', tela if i % 2 else mt('v-tela-2'), [a_ - l * w0 + h, a_ + l * w0 + h, b + l * w1 + h, b - l * w1 + h], hacia=V((0, 0, sg)))
def kayak (x, z, giro, mat, y=None, vuelco=0.0):
    m4 = en(x, z, (PL.en(x, z) if y is None else y) + 0.16, giro, (0.0, vuelco))
    sec = []
    for t in np.linspace(-1, 1, 9):
        w = 0.36 * (1 - abs(t) ** 2.4) + 0.015; h = 0.12 + 0.12 * abs(t) ** 2
        sec.append([m4 @ V((w * math.cos(a_), 1.9 * t, h * (math.sin(a_) if math.sin(a_) < 0 else 0.5 * math.sin(a_)) + 0.16 * abs(t) ** 3)) for a_ in np.linspace(0, 2 * math.pi, 8, endpoint=False)])
    for a_, b in zip(sec, sec[1:]):
        for i in range(8):
            j = (i + 1) % 8
            pts = [a_[i], a_[j], b[j], b[i]]
            c = sum(a_, V((0, 0, 0))) / 8
            cara('EV', mat, pts, hacia=sum(pts, V((0, 0, 0))) / 4 - c)
    torno('EV', mt('v-hueco'), m4 @ M.Translation(V((0, 0.1, 0.07))), [(0.22, 0), (0.22, 0.03)], lados=8, tapas=(False, True))
@vivo('flota')
def yola (x, z, giro, mat, y):
    """La yola de los pescadores: casco de madera pintado, con su franja, bancos y motor."""
    m4 = en(x, z, y, giro, (random.uniform(-0.08, 0.08), 0))
    n = 8
    sec = []
    for i in range(n + 1):
        t = i / n
        w = 0.95 * (1 - max(0, t - 0.35) ** 2 * 2.2) if t < 1 else 0.04
        borda = 0.75 + 0.5 * t ** 2.5
        sec.append([(w, borda), (w * 0.96, borda - 0.22), (w * 0.72, 0.16 + 0.2 * t ** 3), (0.0, 0.0 + 0.3 * t ** 3)])
    yy = lambda i: -2.6 + 5.4 * i / n
    for i in range(n):
        for k, mm in enumerate((mt('v-tela-2'), mat, mat)):
            for sg in (-1, 1):
                a_, b, c, d = sec[i][k], sec[i + 1][k], sec[i + 1][k + 1], sec[i][k + 1]
                pts = [m4 @ V((sg * a_[0], yy(i), a_[1])), m4 @ V((sg * b[0], yy(i + 1), b[1])), m4 @ V((sg * c[0], yy(i + 1), c[1])), m4 @ V((sg * d[0], yy(i), d[1]))]
                cara('EV', mm, pts, hacia=m4.to_3x3() @ V((sg, 0, -0.4)))
                cara('EV', mt('v-tela-4'), [p - m4.to_3x3() @ V((sg * 0.05, 0, -0.03)) for p in pts], hacia=m4.to_3x3() @ V((-sg, 0, 0.6)))
    for b in (-1.5, 0.0, 1.2):
        cubo('EV', mt('v-madera'), m4 @ V((0, b, 0.55)), (1.5, 0.3, 0.06), giro)
    cubo('EV', mt('v-hierro'), m4 @ V((0, -2.75, 0.9)), (0.35, 0.4, 0.5), giro)
@vivo('flota')
def catamaran (x, z, giro, y, tela, otra):
    m4 = en(x, z, y, giro, (0.0, 0.05))
    q = lambda a, b, c: m4 @ V((a, b, c))
    for sx in (-1.1, 1.1):
        sec = [[q(sx + 0.24 * k * math.cos(a_), b, 0.3 + s_ + 0.28 * k * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 7, endpoint=False)] for b, k, s_ in ((-2.6, 0.5, 0.1), (-1.8, 1, 0), (0.5, 1, 0), (1.9, 0.8, 0.08), (2.8, 0.08, 0.3))]
        for a_, b in zip(sec, sec[1:]):
            for i in range(7):
                j = (i + 1) % 7; pts = [a_[i], a_[j], b[j], b[i]]
                cara('EV', FIBRA[0], pts, hacia=sum(pts, V((0, 0, 0))) / 4 - sum(a_ + b, V((0, 0, 0))) / 14)
    for b in (-1.6, 1.0):
        barra('EV', mt('v-gris'), q(-1.1, b, 0.6), q(1.1, b, 0.6), 0.1)
    for sg in (1, -1):
        cara('EV', mt('v-hierro'), [q(-1.0, -1.6, 0.6 + 0.01 * sg), q(1.0, -1.6, 0.6 + 0.01 * sg), q(1.0, 1.0, 0.6 + 0.01 * sg), q(-1.0, 1.0, 0.6 + 0.01 * sg)], hacia=V((0, 0, sg)))
    barra('EV', mt('v-gris'), q(0, 1.0, 0.6), q(0, 0.6, 8.0), 0.1)
    n = 9                                                                                # la vela a franjas, con su barriga
    for i in range(n):
        h0, h1 = 1.1 + 6.6 * i / n, 1.1 + 6.6 * (i + 1) / n
        fila = lambda h: [q(0.45 * math.sin(math.pi * k / 4) * (1 - (h - 1.1) / 9), 0.95 - 0.4 * h / 8 - (3.0 * (1 - ((h - 1.1) / 6.9) ** 1.5) + 0.12) * k / 4, h) for k in range(5)]
        f0, f1 = fila(h0), fila(h1)
        for k in range(4):
            for sg in (1, -1):
                cara('EV', (tela, otra, mt('v-tela-2'))[i % 3], [f0[k], f0[k + 1], f1[k + 1], f1[k]], hacia=m4.to_3x3() @ V((sg, 0, 0)))

# --- el palmeral que se echa sobre la arena -------------------------------------------
libre_de = [(13.6, -27.0, 4.6)]                                                         # el bar
def cabe (x, z, r):
    return all(math.hypot(x - a, z - b) > r + c for a, b, c in libre_de)
hacia_mar = lambda s: math.atan2(-L.hacia(s)[1], L.hacia(s)[0])
s = -36.0
while s < 118.0:
    o = random.choice((0.4, 0.9, 1.6, 3.2, 4.6)) if random.random() < 0.8 else -1.2
    x, z = L.C(s, o)
    if cabe(x, z, 0.4):
        larga = random.uniform(7.6, 10.2)
        palma_rica('EV', x, z, alto(x, z) - 0.15, larga, hacia_mar(s) + random.uniform(-0.6, 0.6), random.uniform(0.8, 2.7), hojas=14, cocos=random.choice((0, 3, 4, 5)), largo=random.uniform(2.6, 3.3))
        if random.random() < 0.25:                                                       # nacen de dos en dos
            palma_rica('EV', x + random.uniform(0.6, 1.1), z + random.uniform(-0.8, 0.8), alto(x, z) - 0.15, larga * 0.84, hacia_mar(s) + random.uniform(0.9, 2.2), random.uniform(1.0, 2.4), hojas=12, cocos=3)
        libre_de.append((x, z, 1.0))
    s += random.choice((2.6, 3.8, 5.4, 6.8, 8.0))
# Hamacas, palapas, flores y uva de playa, a corros.
for (x0, z0), (x1, z1) in (((12.6, -10.4), (13.0, -14.0)), ((12.4, -50.0), (13.6, -53.6))):
    for x, z in ((x0, z0), (x1, z1)):
        palma_rica('EV', x, z, alto(x, z) - 0.15, random.uniform(6.5, 8.0), random.uniform(0, 6.28), 0.6, hojas=13, cocos=4)
    hamaca(x0, z0, x1, z1)
for x, z in ((9.9, -4.0), (9.7, -17.6), (10.0, -36.5), (10.2, -43.4), (9.9, -56.5), (15.0, -67.5), (25.0, -79.0), (35.0, -84.0), (48.0, -90.0), (62.0, -93.0)):
    palapa(x, z)
for _ in range(330):
    s = random.uniform(-40, 125); o = random.uniform(0.3, 16.0)
    x, z = L.C(s, o)
    if vn(x / 5.5 + 3, z / 5.5) < 0.5 or not cabe(x, z, 0.5) or (z > 8 and o < 3):
        continue
    y, g = alto(x, z), 'EV' if -8 < s < 92 and o < 9 else 'T'
    que = random.random()
    if que < 0.45:
        mata(g, x, z, y, random.uniform(0.4, 1.0), None, 2 if g == 'EV' and o < 5 else 1)
    elif que < 0.62:
        mata(g, x, z, y, random.uniform(0.35, 0.7), [uno('mata-flor', 4)], 1)
    elif que < 0.8:
        agave(g, x, z, y, random.uniform(0.6, 1.1), uno('palma', 3))
    else:
        barron(g, x, z, y, 0.7, 9, uno('palma', 3))
for _ in range(70):                                                                      # la hierba que asoma en la duna
    s = random.uniform(-10, 100); x, z = L.C(s, random.uniform(-1.8, 0.6))
    if x > 7.6 or z < -66:
        barron('EV', x, z, PL.en(x, z), random.uniform(0.4, 0.8), 8)
for _ in range(34):                                                                      # cocos caídos
    s = random.uniform(-8, 90); x, z = L.C(s, random.uniform(-2.6, 3.0))
    if x > 7.5 or z < -66:
        elipsoide('EV', mt('v-madera') if random.random() < 0.6 else mt('arbol-2'), M.Translation(P(x, z, alto(x, z) + 0.1)), (0.17, 0.15, 0.19))

# --- el bar de cana -------------------------------------------------------------------
BX, BZ = 13.6, -27.0
by = alto(BX, BZ)
torno('P', TABLA, en(BX, BZ, by - 0.5), [(3.3, 0.0), (3.3, 0.6), (3.1, 0.62)], lados=14, u_rep=8, v_m=2.4, tapas=(False, True))
for i in range(7):
    an = 2 * math.pi * i / 7
    barra('EV', mt('tronco-palmera'), P(BX + 2.7 * math.cos(an), BZ + 2.7 * math.sin(an), by), P(BX + 2.5 * math.cos(an), BZ + 2.5 * math.sin(an), by + 3.0), 0.2)
techo_cana(BX, BZ, by + 2.6, 3.9, 2.5, 16); techo_cana(BX, BZ, by + 4.6, 1.5, 1.1, 10)
torno('P', TABLA_V, en(BX, BZ, by + 0.1), [(1.85, 0), (1.85, 1.0), (2.15, 1.02), (2.15, 1.1), (1.5, 1.1)], lados=14, u_rep=5, v_m=2.4, tapas=(False, False))
for k in range(12):                                                                      # botellas y piñas en la barra
    an = random.random() * 6.28
    x, z = BX + 1.85 * math.cos(an), BZ + 1.85 * math.sin(an)
    torno('EV', random.choice(FIBRA), en(x, z, by + 1.2), [(0.06, 0), (0.06, 0.2), (0.02, 0.28), (0.02, 0.36)], lados=6)
for an in (2.2, 2.8, 3.4, 4.0, 4.6):
    x, z = BX + 2.75 * math.cos(an), BZ + 2.75 * math.sin(an)
    torno('EV', FIBRA[int(an * 10) % 5], en(x, z, by + 0.1), [(0.18, 0), (0.06, 0.05), (0.06, 0.62), (0.2, 0.64), (0.2, 0.7)], lados=8, tapas=(False, True))
guirnalda('EV', P(BX - 2.6, BZ + 2.0, by + 2.7), P(9.9, -17.6, by + 3.4), 0.7, 8)
guirnalda('EV', P(BX - 2.6, BZ - 2.0, by + 2.7), P(10.2, -35.6, by + 3.2), 0.7, 8)
# El letrero de la playa y las tablas de surf clavadas.
yl = alto(9.6, -48.5)
for dx in (-1.1, 1.1):
    barra('EV', mt('v-madera'), P(9.6 + dx * 0.8, -48.5 - dx * 0.5, yl - 0.2), P(9.6 + dx * 0.8, -48.5 - dx * 0.5, yl + 2.1), 0.12)
m4 = en(9.6, -48.42, yl + 1.5, 0.55)
cara('EP', LETRERO, [m4 @ V(p) for p in ((-1.3, 0, -0.5), (1.3, 0, -0.5), (1.3, 0, 0.5), (-1.3, 0, 0.5))], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=m4.to_3x3() @ V((0, -1, 0)))
cubo('EV', mt('v-madera'), m4 @ V((0, 0.07, 0)), (2.7, 0.08, 1.1), 0.55)
for i, (x, z) in enumerate(((10.6, -21.2), (11.1, -20.6), (11.5, -19.9))):
    m4 = en(x, z, alto(x, z) - 0.2, 0.4, (0.1, 0.06 * i - 0.06))
    pts = [(0.28 * math.sin(math.pi * min(1, t * 1.08)) ** 0.7, 2.3 * t) for t in np.linspace(0, 0.925, 9)]
    cont = [(w, h) for w, h in pts] + [(0.0, 2.32)] + [(-w, h) for w, h in reversed(pts)]
    extruido('EV', FIBRA[i + 1], m4, cont, 0.07)
# La red de vóley.
for x in (-2.2, 6.8):
    barra('EV', mt('v-madera'), P(x, -34.0, -0.1), P(x, -34.0, 0.3), 0.1)                 # (los palos, partidos: por aquí pasan ellos)
for (x, z, g), m in zip(((8.6, -9.2, 0.3), (9.4, -9.7, 0.22), (10.2, -10.0, 0.36), (9.6, -60.5, 0.6), (10.6, -61.2, 0.45)), (FIBRA[2], FIBRA[3], FIBRA[1], FIBRA[4], FIBRA[3])):
    kayak(x, z, g, m)
yola(-9.6, -55.5, 0.35, FIBRA[1], -0.42)
yola(-10.6, -24.0, -0.35, FIBRA[4], -0.46)
catamaran(-8.8, -8.6, 0.25, -0.5, mt('v-tela-0'), mt('v-tela-3'))
catamaran(-15.5, -66.0, -0.5, -0.5, mt('v-tela-4'), mt('v-tela-3'))
vivo('flota')(kayak)(-13.4, -16.0, 0.9, FIBRA[3], -0.3)
for x, z, r in ((-9.4, -33.0, 0.5), (-10.4, -34.0, 0.8), (-8.9, -35.2, 0.35), (-16.5, -30.0, 0.9), (-13.0, -5.0, 0.6)):      # coral que asoma
    roca('EV', mt('v-gris') if r < 0.5 else mt('palmaseca'), x, z, -0.45, r, 0.6)

# --- el muelle redondo de tablas, con la base alien -------------------------------------
torno('P', TABLA, en(BASE[0], BASE[1], 0.0), [(5.1, 0.0), (5.1, 0.34), (4.9, 0.36)], lados=26, u_rep=10, v_m=2.4, tapas=(False, False))
for a0 in np.arange(-5.0, 5.0, 0.4):                                                     # la tarima, tabla a tabla
    w = math.sqrt(max(0, 25.0 - (a0 + 0.2) ** 2))
    if w > 0.5:
        cara('P', TABLA, [P(BASE[0] - w, BASE[1] + a0 + 0.37, 0.36), P(BASE[0] + w, BASE[1] + a0 + 0.37, 0.36), P(BASE[0] + w, BASE[1] + a0, 0.36), P(BASE[0] - w, BASE[1] + a0, 0.36)], hacia=ARRIBA, baldosa=2.4)
for i in range(11):
    an = 2 * math.pi * i / 11
    x, z = BASE[0] + 4.8 * math.cos(an), BASE[1] + 4.8 * math.sin(an)
    barra('EV', mt('v-madera'), P(x, z, -1.4), P(x, z, random.uniform(0.6, 1.3)), 0.26)
for i in range(30):
    a0, a1 = 2 * math.pi * i / 30, 2 * math.pi * (i + 1) / 30
    cara('EP', VERDE, [P(BASE[0] + r * math.cos(a_), BASE[1] + r * math.sin(a_), 0.39) for r, a_ in ((4.55, a0), (4.55, a1), (4.4, a1), (4.4, a0))], hacia=ARRIBA)
for i in range(9):                                                                       # la resina que lo está tomando
    an = random.uniform(1.1, 5.2)                                                        # del lado del mar: por el otro pasan ellos
    x, z = BASE[0] + 5.0 * math.cos(an), BASE[1] + 5.0 * math.sin(an)
    pts = [P(x, z, 0.5)]
    for k in range(4):
        x += math.cos(an) * 0.7 + random.uniform(-0.3, 0.3); z += math.sin(an) * 0.7 + random.uniform(-0.3, 0.3)
        pts.append(P(x, z, 0.5 - 0.3 * (k + 1)))
    for k, (a_, b) in enumerate(zip(pts, pts[1:])):
        barra('EV', RESINA, a_, b, 0.34 - 0.07 * k)
for k in range(5):                                                                       # la pasarela que llega a la arena, con tablas de menos
    x = -8.0 + k * 0.42
    if k != 2:
        cubo('EV', mt('v-madera'), P(x, -44.0 + random.uniform(-0.1, 0.1), 0.12 - 0.07 * k), (0.34, 1.7, 0.07), random.uniform(-0.08, 0.08))

# ==================================================================================
# 4. EL MUELLE QUE NADIE CONSTRUYÓ
# ==================================================================================
# Una lengua de resina que sube del mar: el canto, comido; las costillas, curvas y cada
# una a su aire; debajo, patas como raíces.
def canto (z, lado):
    return MUELLE + 0.5 * fbm(z / 3.0, lado * 7.0) + 2.2 * sm(-73, -62, z) ** 2 * (0.6 + 0.8 * fbm(z / 1.7, lado * 3.0))
pz = list(np.arange(-62.5, -100, -1.5)) + list(np.arange(-101, Z_FIN, -5.0))
antes = None
for z in pz:
    z = float(z)
    y = 0.0 if z < -66 else 0.0
    fila = [P(-canto(z, -1), z, -0.9), P(-canto(z, -1), z, -0.08), P(-canto(z, -1) * 0.8, z, 0.015), P(0, z, 0.02 - 0.0), P(canto(z, 1) * 0.8, z, 0.015), P(canto(z, 1), z, -0.08), P(canto(z, 1), z, -0.9)]
    if antes:
        for i in range(6):
            cara('P', PIEL, [antes[i], antes[i + 1], fila[i + 1], fila[i]], hacia=ARRIBA + V((-1 if i == 0 else 1 if i == 5 else 0, 0, 0)) * 3, baldosa=5.0)
    antes = fila
for lado in (-1, 1):
    z = -67.0
    while z > Z_FIN:
        g = 'EV' if z > -118 else 'T'
        a_, h = canto(z, lado), random.uniform(1.8, 3.6)
        pts = [P(lado * (a_ - 0.3), z, -1.2), P(lado * (a_ + 0.7), z - 0.2, 0.5), P(lado * (a_ + 0.95), z - 0.5, h * 0.6), P(lado * (a_ + 0.35), z - 0.9, h)]
        for k, (p, q) in enumerate(zip(pts, pts[1:])):
            barra(g, RESINA, p, q, (0.6, 0.42, 0.24)[k])
        if random.random() < 0.6:
            elipsoide('EP' if g == 'EV' else 'CP', VERDE, M.Translation(pts[-1]), (0.17, 0.17, 0.2))
        z -= random.uniform(2.6, 5.2)
for _ in range(13):                                                                      # vainas y raíces a los pies
    lado, z = random.choice((-1, 1)), random.uniform(-100, -66)
    r = random.uniform(0.4, 1.0)
    elipsoide('EV', ALIEN, en(lado * (canto(z, lado) + 0.9 + r), z, -0.2, random.random() * 6), (r, r * 0.9, r * 1.3), 2)
for lado in (-1, 1):
    for z0 in np.arange(-66.0, -98.0, -3.0):
        cara('EP', VERDE, [P(lado * (canto(z, lado) * 0.82 - o), z, 0.035) for z, o in ((z0, 0.0), (z0 - 3, 0.0), (z0 - 3, 0.12), (z0, 0.12))], hacia=ARRIBA)
for cx, g in ((-10.0, 0.14), (11.0, -0.1)):                                              # las naves varadas en la punta
    m4 = en(cx, Z_FIN + 8.0, 0.8, g)
    torno('T', ALIEN, m4 @ M.Diagonal(V((1, 1.9, 1, 1))), [(3.0, -2.0), (5.6, 0.2), (4.6, 2.0), (2.0, 3.4), (0.0, 3.8)], lados=14, tapas=(False, False))
    for k in range(10):
        an = 2 * math.pi * k / 10
        elipsoide('CP', VERDE, M.Translation(m4 @ V((5.5 * math.cos(an), 10.4 * math.sin(an), 0.6))), (0.3, 0.3, 0.3))

comprobar_paso(('EP', 'P', 'EV', 'GN', 'G2', 'RO'), z_lejos=-62.0)

# ==================================================================================
# 5. LO QUE SOLO SE VE EN EL VUELO: EL PALMERAL, LOS HOTELES Y EL ARRECIFE
# ==================================================================================
casas = []
def villa (x, z, giro):
    """Un bungaló de techo de cana."""
    y = alto(x, z)
    casas.append((x, z, 9.0))
    m4 = en(x, z, y, giro)
    q = lambda a, b, c: m4 @ V((a, b, c))
    W, D, h = random.uniform(4.0, 5.5), random.uniform(3.2, 4.2), 3.0
    mat = random.choice(HOTELES)
    for (x0, y0), (x1, y1), n in (((-W, -D), (W, -D), (0, -1)), ((W, -D), (W, D), (1, 0)), ((W, D), (-W, D), (0, 1)), ((-W, D), (-W, -D), (-1, 0))):
        largo = math.hypot(x1 - x0, y1 - y0)
        cara('T', mat, [q(x0, y0, -0.5), q(x1, y1, -0.5), q(x1, y1, h), q(x0, y0, h)], uvs=[(0, 0.02), (round(largo / 3) / 4, 0.02), (round(largo / 3) / 4, 0.27), (0, 0.27)], hacia=m4.to_3x3() @ V((*n, 0)))
    R, c, t = 1.2, W * 0.45, 3.4
    a_, b, cc, d, e0, e1 = q(-W - R, -D - R, h - 0.5), q(W + R, -D - R, h - 0.5), q(W + R, D + R, h - 0.5), q(-W - R, D + R, h - 0.5), q(-c, 0, h + t), q(c, 0, h + t)
    for pts in ([a_, b, e1, e0], [cc, d, e0, e1], [b, cc, e1], [d, a_, e0]):
        cara('T', CANA, pts, hacia=ARRIBA, baldosa=3.0)
def hotel (x, z, largo, plantas, giro):
    y = alto(x, z)
    casas.append((x, z, largo * 0.36)); casas.append((x + 0.3 * largo * math.sin(giro), z + 0.3 * largo * math.cos(giro), largo * 0.28)); casas.append((x - 0.3 * largo * math.sin(giro), z - 0.3 * largo * math.cos(giro), largo * 0.28))
    m4 = en(x, z, y, giro)
    q = lambda a, b, c: m4 @ V((a, b, c))
    mat, W = random.choice(HOTELES), 7.0
    n = max(2, round(largo / 24))
    for k in range(n):                                                                   # en cuerpos, cada uno algo más alto o más atrás
        b0, b1 = -largo / 2 + largo * k / n, -largo / 2 + largo * (k + 1) / n
        h, sal = 3.0 * (plantas + random.choice((-1, 0, 0, 1))), random.uniform(-2.5, 2.5)
        for (x0, y0), (x1, y1), nn in (((-W + sal, b0), (W + sal, b0), (0, -1)), ((W + sal, b0), (W + sal, b1), (1, 0)), ((W + sal, b1), (-W + sal, b1), (0, 1)), ((-W + sal, b1), (-W + sal, b0), (-1, 0))):
            l = math.hypot(x1 - x0, y1 - y0)
            cara('T', mat, [q(x0, y0, 0), q(x1, y1, 0), q(x1, y1, h), q(x0, y0, h)], uvs=[(0, 0), (round(l / 3) * 0.25, 0), (round(l / 3) * 0.25, h / 12), (0, h / 12)], hacia=m4.to_3x3() @ V((*nn, 0)))
        a_, b, cc, d = [q(sal + sx * (W + 0.8), bb, h - 0.1) for sx, bb in ((-1, b0 - 0.6), (1, b0 - 0.6), (1, b1 + 0.6), (-1, b1 + 0.6))]
        e0, e1 = q(sal, b0 + 4.0, h + 3.2), q(sal, b1 - 4.0, h + 3.2)
        for pts in ([a_, b, e0], [b, cc, e1, e0], [cc, d, e1], [d, a_, e0, e1]):
            cara('T', TEJA, pts, hacia=ARRIBA, baldosa=3.0)
def piscina (x, z, r):
    y = alto(x, z) + 0.35
    casas.append((x, z, r + 3))
    f = lambda k, an: (x + r * k * (1 + 0.28 * math.sin(2 * an + x) + 0.14 * math.sin(3 * an)) * math.cos(an), z + r * 0.8 * k * (1 + 0.28 * math.sin(2 * an + x) + 0.14 * math.sin(3 * an)) * math.sin(an))
    n = 22
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        cara('T', AZOTEA, [P(*f(1.28, a0), y), P(*f(1.28, a1), y), P(*f(1, a1), y), P(*f(1, a0), y)], hacia=ARRIBA, baldosa=4.0)
        cara('T', AZOTEA, [P(*f(1.28, a0), y), P(*f(1.28, a1), y), P(*f(1.3, a1), y - 1), P(*f(1.3, a0), y - 1)], hacia=ARRIBA, baldosa=4.0)
        cara('CP', PISCINA, [P(x, z, y - 0.08), P(*f(1, a0), y - 0.08), P(*f(1, a1), y - 0.08)], hacia=ARRIBA)
    for _ in range(7):
        an = random.random() * 6.28
        sombrilla('T', *f(1.2, an), y, r=1.6)
for s0 in (-330, -235, -150, -62, 24, 150, 235, 330, 430):                               # los hoteles, a su distancia y girados con la costa
    x, z = L.C(s0, random.uniform(64, 92))
    hotel(x, z, random.uniform(60, 92), random.choice((3, 3, 4, 5)), L.rumbo(s0) + random.uniform(-0.35, 0.35))
    piscina(*L.C(s0 + random.uniform(-10, 10), 42), random.uniform(8, 12))
for _ in range(60):
    s0 = random.uniform(-300, 420); o = random.uniform(22, 150)
    x, z = L.C(s0, o)
    if all(math.hypot(x - a, z - b) > c + 8 for a, b, c in casas):
        villa(x, z, L.rumbo(s0) + random.uniform(-0.8, 0.8))
def cocotero (x, z, y, alto_, cae):
    """El de lejos: sencillo."""
    an = random.random() * 6.28
    cima = P(x + math.cos(an) * cae, z + math.sin(an) * cae, y + alto_)
    medio = P(x + math.cos(an) * cae * 0.3, z + math.sin(an) * cae * 0.3, y + alto_ * 0.5)
    barra('T', mt('tronco-palmera'), P(x, z, y - 0.3), medio, 0.36); barra('T', mt('tronco-palmera'), medio, cima, 0.28)
    g0, mat = random.random() * 6.28, uno('palma', 3)
    for i in range(9):
        a_ = g0 + i * 2.4
        d = V((math.cos(a_), math.sin(a_), 0)); l = V((-d.y, d.x, 0))
        R, sube = random.uniform(2.8, 3.8), random.choice((1.0, 0.5, 0.1))
        p1, p2 = cima + d * R * 0.5 + V((0, 0, sube)), cima + d * R + V((0, 0, sube - 1.7))
        cara('T', mat, [cima, p1 + l * 0.5, p1 - l * 0.5], hacia=ARRIBA)
        cara('T', mat, [p1 - l * 0.5, p1 + l * 0.5, p2], hacia=ARRIBA)
n = 0
while n < 620:
    s0 = random.uniform(-480, 560); o = 4 + 300 * random.random() ** 1.7
    x, z = L.C(s0, o)
    if vn(x / 17.0 + 9, z / 17.0) < 0.4 + 0.12 * random.random() or not all(math.hypot(x - a, z - b) > c for a, b, c in casas) or (-12 < s0 < 118 and o < 8):
        n += 0.25
        continue
    if o < 45 and -30 < s0 < 150 and random.random() < 0.6:
        palma_rica('T', x, z, alto(x, z) - 0.2, random.uniform(7, 11), random.random() * 6.28, random.uniform(0.4, 2.4), hojas=10, largo=3.2)
    else:
        cocotero(x, z, alto(x, z), random.uniform(7.0, 12.0), random.uniform(0.3, 2.2))
    n += 1
for _ in range(420):                                                                     # la masa verde de abajo: matorral y árboles de hoja ancha
    s0 = random.uniform(-480, 560); o = 12 + 330 * random.random() ** 1.4
    x, z = L.C(s0, o)
    if vn(x / 22.0 + 3, z / 22.0) < 0.42 or not all(math.hypot(x - a, z - b) > c + 2 for a, b, c in casas):
        continue
    if random.random() < 0.45:
        copudo('T', x, z, alto(x, z), random.uniform(0.9, 1.6), 1, ancho=1.2)
    else:
        r = random.uniform(1.2, 3.2)
        copa('T', uno('arbol', 3), x, z, alto(x, z) + r * 0.3, r, r * 0.7)
for k in range(2):                                                                       # la rompiente del arrecife, a trozos
    for s0 in np.arange(-520, 560, 6.0):
        if vn(s0 / 33.0, k * 7.0) < 0.42:
            continue
        o = -ancho(0) - 330 - 34 * k - 26 * math.sin(s0 / 120.0) - 9 * vn(s0 / 14.0, 4.0)
        w0, w1 = 7 * vn(s0 / 9.0, k), 7 * vn((s0 + 6) / 9.0, k)
        cara('CP', ESPUMA, [P(*L.C(s0, o), MAR_Y + 0.12), P(*L.C(s0 + 6, o), MAR_Y + 0.12), P(*L.C(s0 + 6, o - w1), MAR_Y + 0.12), P(*L.C(s0, o - w0), MAR_Y + 0.12)], hacia=ARRIBA)
mar_ = marca()
for x, z, g in ((-60, -120, 0.4), (-95, 10, 1.2), (70, -190, 2.0), (-150, -230, 0.8)):   # veleros fuera
    m4 = en(x, z, MAR_Y, g)
    q = lambda a, b, c: m4 @ V((a, b, c))
    torno('T', FIBRA[0], m4 @ M.Diagonal(V((1, 3.2, 1, 1))), [(0.5, -0.4), (1.1, 0.5), (1.1, 0.7), (0.0, 0.75)], lados=10, tapas=(False, False))
    barra('T', mt('v-gris'), q(0, 0.4, 0.5), q(0, 0.4, 9.5), 0.12)
    for sg in (1, -1):
        cara('T', mt('v-tela-2'), [q(0, 0.2, 1.4), q(0.3, -3.2, 1.4), q(0, 0.35, 9.2)], hacia=m4.to_3x3() @ V((sg, 0, 0)))
        cara('T', mt('v-tela-0'), [q(0, 0.6, 1.2), q(0.2, 3.4, 1.0), q(0, 0.5, 8.0)], hacia=m4.to_3x3() @ V((sg, 0, 0)))
marcar_movida(mar_, 'flota')
for cx, cz, radio, alto_ in ((1900.0, -900.0, 1000.0, 110.0), (2100.0, 900.0, 1000.0, 130.0)):
    monte('T', MONTE_L, cx, cz, radio, alto_, y0=0.3, seg=18, anillos=4, pico=0.8)
cupula('CP', CIELO, 3300.0, 0.0, -80.0)

# ==================================================================================
# 6. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'GN': ('luzG-suelo', 'planta', 'luzG'),
        'G2': ('luzH-tierra', 'planta', 'luzH'),
        'P': ('luzA', 'atlas', 'luzA'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'RO': ('planoR', 'plano', None),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-puntacana', ['GN', 'G2', 'P', 'EV', 'EP', 'RO']), ('lugar-puntacana-ciudad', ['T', 'CP'])],
    sol_hacia=SOL, sol_color=(1.0, 0.92, 0.76), sol_fuerza=7.6, sol_ancho=1.6, cielo_fuerza=0.13, cielo_altura=55, cielo_giro=150,
    escala=0.64, satura=0.86, no_alumbran=('CP', 'RO'), suaves=('monte-lejos', 'casco-alien'), fundir=True)
