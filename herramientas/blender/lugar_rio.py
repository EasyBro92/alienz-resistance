# Río de Janeiro: lo alto del Corcovado, ante el Cristo (10/10/2026, rehecho el mismo día).
#   blender -b -P herramientas/blender/lugar_rio.py              (entero)
#   blender -b -P herramientas/blender/lugar_rio.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_rio.py -- --reusar  (retocar la luz)
#
# Sitio, entrada y hora elegidos por mí (Isidro, 10/10: «elige tú y sigue sin
# parar»): ARRIBA, en el mirador, con la estatua de frente; los alienz EN NAVE;
# por la MAÑANA. La primera versión llevaba el Cristo a un tercio de su tamaño,
# hecho de cilindros, y a Isidro no le valió: «se ve muy pequeño y poco
# detallado, haz más realista la pista también, las naves lo atraviesan, añade
# elementos típicos del lugar». Preguntado: EN BLENDER (no con Meshy) y «baja un
# poco la cámara para que quepa, pero hazlo grande».
#
# Cómo está puesto ahora:
#   · LA CÁMARA DE ESTE MAPA VA MÁS BAJA (`picado: 18` en el escenario; lo normal
#     son 25). Con eso al fondo caben 27 m de alto en vez de 13, y se ve cielo;
#   · EL CRISTO VA A SU TAMAÑO (11/12: 38 m con el pedestal y 28 de mano a mano;
#     antes a 0,69. Isidro: «intenta que sea idéntico a la realidad») y es un
#     modelo de MESHY (herramientas/blender/modelos/cristo.glb). Está en su
#     plazoleta, tres metros por debajo del mirador, al final de una escalinata;
#     jugando se le ve hasta los brazos, entero en la llegada;
#   · la terraza: losas de granito de foto, cada una de su tono, con la cenefa
#     de olas de piedra portuguesa de las aceras de Río a los lados;
#   · lo típico: el tren rojo del Corcovado en su apeadero, la bandera, el
#     carrito de cocos, guacamayos en la balaustrada, ipês amarillos y palmeras;
#   · detrás, y esto se ve JUGANDO: LA VISTA DE VERDAD (02/01/2027). Era una
#     cuadrícula inventada con unos morros como gominolas; ahora sale del plano
#     (datos/rio.mjs → rio.json, rio-plano.webp y rio-mascara.png, de
#     OpenStreetMap): se mira al suroeste, con la Laguna a la izquierda, Ipanema
#     y Leblon al fondo, el Jockey, y los Dois Irmãos a la derecha. El relieve
#     (`alturas`) sale de sus 150 picos con su altura: domos donde el plano dice
#     roca y lomas donde dice selva. Todo a la mitad respecto al pie de la
#     estatua, que desde arriba se ve igual y cabe en el alcance de la cámara.

import os, sys, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy, bmesh
from horneado import *
import horneado as H
from vida import vn, vn_np, tejar, follaje_suelto
from plano_real import terreno_plano, dentro_de, tessellate_polygon
AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = json.load(open(os.path.join(AQUI, 'datos', 'rio.json'), encoding='utf8'))

SOL = (0.42, 0.62, 0.66)                 # media mañana: a la espalda y a la derecha
iniciar('rio', 4433, eje=(0.0, -80.0), encendidas=0.0, reflejo=(0.1, 0.14, 0.2))

BORDE = 9.6                              # la balaustrada de la terraza
Z_FIN = -70.0                            # donde acaba la terraza y baja la escalinata
ZC = -100.0                              # el Cristo
Y_PLAZA = -3.0                           # su plazoleta
ESCALA = 0.687                           # la estatua, respecto a la de verdad (30 m de figura, 8 de pedestal)
ALTO_PED = 8.0 * ESCALA
ABAJO = -352.0                           # el nivel del mar: los 705 m del Corcovado, a la mitad como todo lo de abajo
BASE = (12.6, -44.0)
R_MIR = 5.9
CAM = (0.0, 10.67, 23.83)                # la cámara de juego de este mapa (18° de picado)

def polar (grados, d):
    """Un punto del suelo a `d` metros de la cámara de juego y a tantos grados del eje
    (la pantalla del móvil abarca ±11,6°): así se coloca el fondo por lo que se VE."""
    a = math.radians(grados)
    return d * math.sin(a), CAM[2] - d * math.cos(a)

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -9.2, 9.2, Z_FIN, 12.4
PW, PH_ = 768, 3072
KX, KZ = PW / (PX1 - PX0), PH_ / (PZ1 - PZ0)
def a_px (x, z):
    return int(round((x - PX0) * KX)), int(round((z - PZ0) * KZ))

def tex_pista ():
    """La terraza: losas de granito gris, cada una de su tono, a hiladas; un
    bordillo claro y, a cada lado, la cenefa de olas de piedra portuguesa (la
    calçada de las aceras de Río). Encima, lo que deja el tiempo: verdín junto a
    los bordes, charcos, grietas, rejillas y tres quemaduras."""
    tejar = lambda t: np.tile(t, (PH_ // t.shape[0] + 1, PW // t.shape[1] + 1, 1))[:PH_, :PW].copy()
    mezcla = nube(PH_, PW, 30, 8)[..., None]
    a = tejar(foto('concrete_floor_worn_001', 384, 0xb0aca2, 0.75)) * mezcla + tejar(foto('marble_01', 320, 0x9d9c99, 0.5)) * (1 - mezcla)
    yy, xx = np.mgrid[0:PH_, 0:PW].astype(np.float32)
    xs, zs = PX0 + xx / KX, PZ0 + yy / KZ
    X_LOSA = 7.25
    cA, cB = a_px(-X_LOSA, 0)[0], a_px(X_LOSA, 0)[0]
    z, alto_fila = PZ0, 0.86
    while z < PZ1:
        f0, f1 = int((z - PZ0) * KZ), int(min(PH_, (z + alto_fila - PZ0) * KZ))
        x = -X_LOSA - random.uniform(0.0, 1.0)
        while x < X_LOSA:
            largo = random.uniform(0.9, 1.9)
            c0, c1 = max(cA, a_px(x, 0)[0]), min(cB, a_px(x + largo, 0)[0])
            if c1 > c0 + 3:
                tono = random.uniform(0.9, 1.07) * (0.82 if random.random() < 0.06 else 1.0)       # alguna, repuesta con otra piedra
                a[f0:f1, c0:c1] *= tono * np.array((1 + random.uniform(-0.025, 0.025), 1.0, 1 + random.uniform(-0.03, 0.03)), np.float32)
                a[f0:f1, c0:c0 + 2] *= 0.52                                                      # la junta y su canto de luz
                a[f0:f1, c0 + 2:c0 + 3] *= 1.12
            x += largo
        a[f0:f0 + 2, cA:cB] *= 0.52
        a[f0 + 2:f0 + 3, cA:cB] *= 1.1
        z += alto_fila
    grano = E.rng.random((PH_, PW)).astype(np.float32)
    for s in (-1, 1):
        d = s * xs - X_LOSA
        bordillo = (d >= 0) & (d < 0.25)
        a[bordillo] = (np.array((0.74, 0.73, 0.7), np.float32) * (0.9 + 0.16 * grano[bordillo][..., None]))
        a[bordillo & ((zs * (1 / 1.2)) % 1 < 0.03)] *= 0.55
        banda = d >= 0.25
        # Las olas de Copacabana: franjas negras y blancas que serpentean a lo largo.
        negro = np.floor((d - 0.25 - 0.2 * np.sin(zs * 2 * math.pi / 3.4)) / 0.44) % 2 == 0
        tesela = np.where(((xs * 7) % 1 < 0.16) | ((zs * 7) % 1 < 0.16), 0.78, 1.0) * (0.86 + 0.24 * grano)
        a[banda & negro] = np.array((0.2, 0.2, 0.21), np.float32) * tesela[banda & negro][..., None] * 1.15
        a[banda & ~negro] = np.array((0.8, 0.78, 0.72), np.float32) * tesela[banda & ~negro][..., None]
    # El tiempo: suciedad a manchas grandes, el centro más pisado y verdín junto a los bordes.
    a *= (0.86 + 0.22 * nube(PH_, PW, 24, 6))[..., None]
    a *= (1 + 0.05 * np.exp(-(xs / 4.0) ** 2))[..., None]
    verdin = np.clip((np.abs(xs) - 5.2) / 2.0, 0, 1) * np.clip((nube(PH_, PW, 44, 11) - 0.42) * 4, 0, 1) * 0.42
    a = a * (1 - verdin[..., None]) + np.array((0.3, 0.36, 0.22), np.float32) * verdin[..., None]
    def mancha (x, z, r_, k, forma=1.0, hacia=None):
        c, f_ = a_px(x, z)
        rc, rf = int(r_ * KX * forma) + 2, int(r_ * KZ) + 2
        y0, y1, x0, x1 = max(0, f_ - rf), min(PH_, f_ + rf), max(0, c - rc), min(PW, c + rc)
        if y1 <= y0 or x1 <= x0:
            return
        my, mx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.hypot((mx - c) / (r_ * KX * forma), (my - f_) / (r_ * KZ))
        m = ((1 - k) * np.clip(1 - d, 0, 1) ** 1.5)[..., None]
        a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * (1 - m) + (0 if hacia is None else np.array(hacia, np.float32) * m)
    for _ in range(46):
        mancha(random.uniform(-7, 7), random.uniform(PZ0, PZ1), random.uniform(0.3, 1.1), random.uniform(0.8, 0.93), random.uniform(0.6, 1.6))
    for x, z, r_ in ((-4.4, -9.0, 1.2), (3.2, -27.0, 1.5), (-2.4, -47.0, 1.0), (5.4, 3.0, 0.9)):   # charcos: oscuros, con el cielo dentro
        mancha(x, z, r_ * 1.25, 0.72, 1.4)
        mancha(x, z, r_, 0.55, 1.4, hacia=(0.46, 0.58, 0.7))
    for x, z, r_ in ((-3.6, -16.0, 1.5), (4.4, -36.0, 1.6), (-0.8, -55.0, 1.4)):                   # quemaduras
        mancha(x, z, r_ * 1.6, 0.78, 1.1)
        mancha(x, z, r_, 0.38)
    for _ in range(26):                                                                         # grietas
        x, z, rumbo = random.uniform(-7, 7), random.uniform(PZ0 + 1, PZ1 - 1), random.uniform(0, 6.28)
        for _ in range(random.randint(30, 110)):
            c, f_ = a_px(x, z)
            if 2 < c < PW - 2 and 2 < f_ < PH_ - 2:
                a[f_ - 1:f_ + 1, c - 1:c + 1] *= 0.55
            rumbo += random.uniform(-0.5, 0.5)
            x += 0.025 * math.cos(rumbo); z += 0.025 * math.sin(rumbo)
    for x, z in ((-6.6, -4.0), (6.6, -22.0), (-6.6, -40.0), (6.6, -58.0)):                          # rejillas de desagüe
        (c0, f0), (c1, f1) = a_px(x - 0.3, z - 0.2), a_px(x + 0.3, z + 0.2)
        a[f0:f1, c0:c1] = (0.07, 0.07, 0.07)
        a[f0:f1, c0:c1:4] = (0.3, 0.3, 0.3)
    return guardar('pista', np.clip(a, 0, 1), 86)

def tex_esteatita ():
    """La piel del Cristo: teselas de esteatita, gris verdoso muy claro, con las aguas de la lluvia."""
    n = 256
    a = lienzo(n, n, (0.78, 0.8, 0.74)) * (0.88 + 0.16 * nube(n, n, 6, 6))[..., None]
    a *= (0.93 + 0.1 * E.rng.random((n, n)).astype(np.float32))[..., None]
    a *= (0.86 + 0.16 * nube(2, n, 1, 24)[0])[None, :, None]                # chorreras verticales
    return guardar('esteatita', np.clip(a, 0, 1), 88)

def tex_bandera ():
    a, elipse, poligono, trazo = lienzo_dibujo(180, 256, (0.0, 0.42, 0.18))
    poligono([(128, 16), (236, 90), (128, 164), (20, 90)], (0.98, 0.82, 0.05))
    elipse(128, 90, 42, 42, (0.04, 0.14, 0.5))
    trazo([(88, 82), (108, 80), (128, 84), (148, 92), (168, 104)], (0.95, 0.95, 0.95), 3.5)
    return guardar('bandera', a, 88)

def tex_tren ():
    """El costado del tren del Corcovado: rojo, con la franja de ventanas."""
    a, elipse, poligono, trazo = lienzo_dibujo(64, 256, (0.7, 0.07, 0.06))
    a[38:] = (0.5, 0.05, 0.05)
    a[58:] = (0.08, 0.08, 0.08)
    a[10:13] = (0.9, 0.86, 0.72)
    for c in range(8, 250, 30):
        a[15:34, c:c + 22] = (0.1, 0.14, 0.17)
        a[15:19, c:c + 22] = (0.36, 0.46, 0.52)
    return guardar('tren', a, 88)

def lee_imagen (nombre):
    """Una imagen de datos/, en filas de arriba abajo y de 0 a 1."""
    im = bpy.data.images.load(os.path.join(AQUI, 'datos', nombre)); im.colorspace_settings.name = 'Non-Color'; w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[::-1, :, :3].copy()
TESELA = 150.0
def bosque (n=1024):
    """La selva vista desde arriba, que repite: cada copa con su verde, su luz y su sombra, y algún ipê en flor."""
    rng = np.random.default_rng(2027); hoja, ramas = H._manchas_fft(rng, n, 0.5), H._manchas_fft(rng, n, 1.05)
    a = np.full((n, n, 3), 0.1, np.float32) * np.array((0.9, 1.25, 0.6), np.float32); k, px = 2600, n / TESELA
    VER = [(0.25, 0.37, 0.14), (0.19, 0.31, 0.12), (0.31, 0.42, 0.17), (0.16, 0.27, 0.12), (0.36, 0.44, 0.2), (0.22, 0.35, 0.18)]
    for x, y, r, q in zip(rng.random(k) * n, rng.random(k) * n, (1.5 + 2.4 * rng.random(k) ** 1.6) * px, rng.random((k, 3))):
        R = int(r * 1.3) + 1; vv, uu = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32); ang = np.arctan2(vv, uu)
        caja_ = np.ix_((np.arange(-R, R + 1) + int(y)) % n, (np.arange(-R, R + 1) + int(x)) % n); d = np.hypot(uu, vv) / (r * (0.72 + 0.5 * ramas[caja_] + 0.05 * np.sin(ang * 3 + q[0] * 9)))
        c = np.array((0.78, 0.62, 0.16) if q[2] > 0.988 else VER[int(q[0] * 997) % len(VER)], np.float32)
        luz = np.clip(1.0 + 0.34 * (uu * 0.45 + vv * 0.7) / r, 0.58, 1.26) * (0.5 + 0.5 * hoja[caja_] + 0.5 * ramas[caja_]) * (1 - 0.34 * np.clip(d, 0, 1) ** 4); m = np.clip((1 - d) * 5, 0, 1)[..., None]
        a[caja_] = a[caja_] * (1 - m) + c * luz[..., None] * m
    return np.clip(a, 0, 1)
BOSQUE_A = bosque()
X0_, Z0_, AN_, FO_ = DATOS['zonas']['plano']
def tex_zona_sur ():
    """El plano pintado, con lo que le falta a un dibujo: grano, manchas, la selva copa a copa y la bruma de lejos."""
    a = lee_imagen('rio-plano.webp'); Hh, W = a.shape[:2]; yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32); X, Z = X0_ + xx / W * AN_, Z0_ + yy / Hh * FO_
    a *= (0.8 + 0.28 * vn_np(X / 46.0, Z / 46.0) + 0.14 * vn_np(X / 7.0, Z / 7.0) + 0.1 * np.random.default_rng(3).random((Hh, W)))[..., None]
    k = 8; b = BOSQUE_A.reshape(1024 // k, k, 1024 // k, k, 3).mean((1, 3)); n = b.shape[0]; copas = b[((Z / TESELA) % 1 * n).astype(int) % n, ((X / TESELA) % 1 * n).astype(int) % n] * (0.8 + 0.4 * vn_np(X / 90.0, Z / 90.0))[..., None]
    verde = np.clip((a[..., 1] - np.maximum(a[..., 0], a[..., 2])) * 14 - 0.1, 0, 1) * (a[..., 1] < 0.46); a = a * (1 - verde[..., None]) + copas * verde[..., None]
    prado = np.clip((a[..., 1] - np.maximum(a[..., 0], a[..., 2])) * 9 - 0.3, 0, 1)[..., None] * (1 - verde[..., None]); a = a * (1 - prado) + np.array((0.37, 0.45, 0.24), np.float32) * (a.mean(2, keepdims=True) / 0.42) * prado
    return guardar('zona-sur', np.clip(a * 0.96, 0, 1), 84)
def tex_orla ():
    """La orilla de lejos: arena mojada, la rompiente y el agua verde que se va al azul."""
    n = 128; yy, xx = np.mgrid[0:n, 0:512].astype(np.float32); v = 1 - yy / n; a = np.zeros((n, 512, 3), np.float32); par = [(0.0, (0.90, 0.83, 0.66)), (0.12, (0.72, 0.66, 0.52)), (0.2, (0.50, 0.74, 0.72)), (0.5, (0.24, 0.56, 0.64)), (1.0, (0.13, 0.40, 0.60))]
    for k in range(3): a[..., k] = np.interp(v, [p[0] for p in par], [p[1][k] for p in par])
    for c, g in ((0.17, 0.05), (0.33, 0.03), (0.47, 0.018)):
        e = np.clip(1 - np.abs(v - c - 0.05 * (vn_np(xx / 30.0 + c * 90, v * 0) - 0.5) * 2) / g, 0, 1) * np.clip(vn_np(xx / 11.0, v * 9 + c * 50) * 2.2 - 0.5, 0, 1); a = a * (1 - e[..., None]) + np.array((0.96, 0.97, 0.96)) * e[..., None]
    return guardar('orla', np.clip(a, 0, 1), 88)
def tex_laguna (): return guardar('laguna', np.clip(lienzo(64, 64, (0.17, 0.42, 0.47)), 0, 1), 84)
def tex_mar ():
    n = 256
    a = lienzo(n, n, (0.09, 0.35, 0.57)) * (0.9 + 0.2 * nube(n, n, 5, 5))[..., None]
    a *= (0.97 + 0.06 * E.rng.random((n, n)).astype(np.float32))[..., None]
    return guardar('mar', np.clip(a, 0, 1), 86)

PISTA = material('pista', tex_pista(), rug=0.9)
GRANITO = material('granito', de_polyhaven('rock_tile_floor', 512, 0xb8b4ac, 0.5), rug=0.9)
ESTEATITA = material('esteatita', tex_esteatita(), rug=0.7)
ROCA = material('roca', de_polyhaven('rock_face_03', 512, 0x74706a, 0.6), rug=1.0)
BANDERA = material('bandera', tex_bandera(), rug=0.9)
TREN = material('tren', tex_tren(), rug=0.5)
ZONA_SUR = material('zona-sur', tex_zona_sur(), rug=1.0)
ORLA = material('orla-playa', tex_orla(), rug=0.5)
BOSQUE = material('bosque-rio', guardar('bosque-rio', BOSQUE_A, 84), rug=1.0)
PENON = material('penon', de_polyhaven('rock_face_03', 512, 0x8d8478, 0.55), rug=1.0)
MAR = material('mar', tex_mar(), rug=0.2)
# OJO: los colores lisos van en LINEAL.
PIEDRA_C = material('esteatita-lisa', color=(0.5, 0.52, 0.46), rug=0.7)
NEGRO = material('negro', color=(0.01, 0.01, 0.012))
HIERRO = material('hierro', color=(0.03, 0.035, 0.03), rug=0.6)
FAROL = material('farol', color=(0.9, 0.86, 0.72), rug=0.3)
BRONCE = material('bronce', color=(0.08, 0.07, 0.04), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
SELVA = [material(f'selva-{i}', color=c, rug=1.0) for i, c in enumerate([(0.055, 0.14, 0.035), (0.085, 0.185, 0.045), (0.13, 0.235, 0.055), (0.18, 0.26, 0.075)])]
IPE = material('ipe', color=(0.85, 0.6, 0.03), rug=1.0)                              # el ipê amarillo, en flor
TRONCO = material('tronco', color=(0.07, 0.05, 0.04))
MADERA = material('madera', color=(0.16, 0.1, 0.05), rug=0.9)
COCO = material('coco', color=(0.1, 0.3, 0.05), rug=0.7)
AMARILLO = material('amarillo', color=(0.9, 0.62, 0.02), rug=0.8)
VERDE_B = material('verde-bandera', color=(0.0, 0.3, 0.08), rug=0.8)
TECHO_T = material('techo-tren', color=(0.6, 0.58, 0.52), rug=0.6)
HORMIGON = material('hormigon', color=(0.42, 0.41, 0.39), rug=1.0)
PLUMA = {k: material(f'pluma-{k}', color=c, rug=0.8) for k, c in
         dict(rojo=(0.75, 0.03, 0.02), azul=(0.02, 0.16, 0.7), oro=(0.95, 0.6, 0.02), negro=(0.02, 0.02, 0.02), blanco=(0.9, 0.9, 0.86)).items()}
MONTE_S = material('monte-selva', color=(0.05, 0.14, 0.06), rug=1.0)
MONTE_R = material('monte-roca', color=(0.3, 0.28, 0.26), rug=1.0)
MONTE_L = material('monte-lejos', color=(0.22, 0.32, 0.4), rug=1.0)
LAGUNA = material('laguna', tex_laguna(), rug=0.1)
CIUDAD = [material(f'ciudad-{i}', tex_crema(f'rio-{i}', c, balcon=b), rug=0.9) for i, (c, b) in enumerate([((0.90, 0.88, 0.83), 0.5), ((0.80, 0.77, 0.72), 0.7), ((0.86, 0.78, 0.68), 0.4)])] + [material('ciudad-of', tex_oficina('rio-of', (0.78, 0.76, 0.72), (0.3, 0.38, 0.44)))]
AZOTEA_L = material('azotea-lisa', color=(0.56, 0.53, 0.48), rug=1.0)
FAVELA = [material(f'favela-{i}', color=c, rug=0.9) for i, c in enumerate([(0.6, 0.3, 0.2), (0.7, 0.55, 0.3), (0.3, 0.45, 0.6), (0.65, 0.62, 0.55), (0.5, 0.25, 0.3), (0.3, 0.5, 0.35)])]
ALA = [material(f'ala-{i}', color=c, rug=0.8) for i, c in enumerate([(0.9, 0.2, 0.05), (0.95, 0.8, 0.05)])]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.82, 0.9, 0.96)), (0.07, (0.66, 0.84, 0.98)), (0.25, (0.4, 0.68, 0.96)), (0.6, (0.2, 0.48, 0.9)), (1.0, (0.1, 0.34, 0.8))],
    (SOL[0], SOL[2]), 0.42, (0.3, 0.26, 0.16), ((1.0, 1.0, 1.0), (0.92, 0.94, 0.98)), cuanta_nube=0.16), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. LA TERRAZA
# ==================================================================================
Z_ATRAS = 60.0                                                                      # de aquí hacia atrás, las escaleras
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
rect('P', GRANITO, PX0, PX1, PZ1, Z_ATRAS, 0.0, 3.0)
for s in (-1, 1):
    rect('P', GRANITO, min(s * 9.2, s * (BORDE + 0.4)), max(s * 9.2, s * (BORDE + 0.4)), Z_FIN, Z_ATRAS, 0.0, 3.0)
def balaustrada (s, z0, z1):
    viga('P', GRANITO, min(s * BORDE, s * (BORDE + 0.36)), max(s * BORDE, s * (BORDE + 0.36)), z0, z1, 0.0, 0.3, u_m=2.0, techo=GRANITO)
    viga('P', GRANITO, min(s * BORDE, s * (BORDE + 0.36)), max(s * BORDE, s * (BORDE + 0.36)), z0, z1, 0.9, 1.06, u_m=2.0, techo=GRANITO)
    z = z0 + 0.3
    while z < z1:
        barra('EV', PIEDRA_C, P(s * (BORDE + 0.18), z, 0.3), P(s * (BORDE + 0.18), z, 0.9), 0.16)
        z += 0.6
balaustrada(-1, Z_FIN, Z_ATRAS)
balaustrada(1, Z_FIN, BASE[1] - R_MIR + 0.8)
balaustrada(1, BASE[1] + R_MIR - 0.8, Z_ATRAS)
def farola (x, z, alto=4.4):
    torno('EV', HIERRO, en(x, z), [(0.22, 0.0), (0.16, 0.5), (0.07, 0.8), (0.06, alto)], lados=6, tapas=(False, False))
    copa('EV', FAROL, x, z, alto + 0.24, 0.24, 0.3, sub=1, baila=0.0)
def catalejo (x, z, s):
    barra('EV', HIERRO, P(x, z, 0.0), P(x, z, 1.3), 0.12)
    barra('EV', BRONCE, P(x - s * 0.1, z, 1.4), P(x + s * 0.5, z, 1.56), 0.2)
for z in np.arange(4.0, -66.0, -16.0):
    farola(-9.0, float(z))
    catalejo(-9.1, float(z) - 6.0, -1)
    if abs(z - BASE[1]) > 9.0:
        farola(9.0, float(z))
# El mirador redondo de la base alien, volado sobre el vacío.
N_M = 28
circ = [(BASE[0] + R_MIR * math.cos(2 * math.pi * i / N_M), BASE[1] + R_MIR * math.sin(2 * math.pi * i / N_M)) for i in range(N_M)]
MIRADOR = material('mirador', imagen_de(GRANITO), rug=0.9)
prisma('P', ROCA, circ, -44.0, 0.05, techo=MIRADOR, baldosa=4.0)
for i in range(N_M):
    (ax, az), (bx, bz) = circ[i], circ[(i + 1) % N_M]
    if (ax + bx) / 2 > BORDE + 0.6:
        barra('EV', PIEDRA_C, P(ax, az, 0.98), P(bx, bz, 0.98), 0.2)
        barra('EV', PIEDRA_C, P(ax, az, 0.05), P(ax, az, 0.98), 0.16)
    f = lambda x, z, k: P(BASE[0] + (x - BASE[0]) * k, BASE[1] + (z - BASE[1]) * k, 0.08)
    cara('EP', VERDE, [f(ax, az, 0.86), f(bx, bz, 0.86), f(bx, bz, 0.82), f(ax, az, 0.82)], hacia=ARRIBA)

# --- lo típico -------------------------------------------------------------------
# La bandera, en su mástil (por encima de los cuatro metros: debajo andan los alienz).
barra('EV', HIERRO, P(-9.3, -34.0, 0.0), P(-9.3, -34.0, 7.6), 0.14)
cara('EP', BANDERA, [P(-9.2, -34.0, 5.6), P(-6.5, -34.0, 5.6), P(-6.5, -34.0, 7.5), P(-9.2, -34.0, 7.5)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=V((0, -1, 0)))
cara('EP', BANDERA, [P(-9.2, -34.02, 5.6), P(-6.5, -34.02, 5.6), P(-6.5, -34.02, 7.5), P(-9.2, -34.02, 7.5)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=V((0, 1, 0)))
# El carrito de agua de coco, con su sombrilla.
def carrito (x, z, s):
    viga('EV', MADERA, x - 0.6, x + 0.6, z - 0.4, z + 0.4, 0.35, 1.0, tapas=True)
    for dx, dz in ((-0.5, 0.45), (0.5, 0.45)):
        torno('EV', HIERRO, en(x + dx, z + dz, 0.3, 0.0, (math.pi / 2, 0.0)), [(0.3, -0.04), (0.3, 0.04)], lados=10)
    for k in range(9):
        elipsoide('EV', COCO, en(x - 0.4 + 0.2 * (k % 5), z - 0.15 + 0.3 * (k // 5), 1.1 + 0.02 * (k % 2)), (0.13, 0.13, 0.15))
    x_s = x + s * 0.7                                                                 # la sombrilla, del lado de la balaustrada
    barra('EV', HIERRO, P(x_s, z, 0.0), P(x_s, z, 2.5), 0.06)
    for k in range(8):                                                               # la sombrilla, a gajos verdes y amarillos
        a0, a1 = 2 * math.pi * k / 8, 2 * math.pi * (k + 1) / 8
        cara('EV', AMARILLO if k % 2 else VERDE_B, [P(x_s, z, 2.7), P(x_s + 1.05 * math.cos(a0), z + 1.05 * math.sin(a0), 2.3), P(x_s + 1.05 * math.cos(a1), z + 1.05 * math.sin(a1), 2.3)], hacia=ARRIBA)
carrito(-8.3, -11.0, -1)
carrito(8.3, -24.0, 1)
# Guacamayos en la balaustrada: el rojo y el azul y amarillo.
def guacamayo (x, z, y, cuerpo, pecho, giro):
    c, s = math.cos(giro), math.sin(giro)
    elipsoide('EV', PLUMA[cuerpo], en(x, z, y + 0.3, giro, (0.5, 0.0)), (0.13, 0.15, 0.26))
    elipsoide('EV', PLUMA[pecho], en(x - s * 0.05, z + c * 0.05, y + 0.28, giro, (0.5, 0.0)), (0.1, 0.12, 0.2))
    elipsoide('EV', PLUMA[cuerpo], en(x - s * 0.08, z + c * 0.08, y + 0.58), (0.11, 0.11, 0.11))
    elipsoide('EV', PLUMA['blanco'], en(x - s * 0.16, z + c * 0.16, y + 0.57), (0.06, 0.06, 0.07))
    barra('EV', PLUMA['negro'], P(x - s * 0.17, z + c * 0.17, y + 0.56), P(x - s * 0.27, z + c * 0.27, y + 0.46), 0.07)
    barra('EV', PLUMA[cuerpo], P(x + s * 0.1, z - c * 0.1, y + 0.16), P(x + s * 0.3, z - c * 0.3, y - 0.42), 0.09)
for x, z, cu, pe, g in ((-9.78, -18.0, 'rojo', 'oro', 1.4), (-9.78, -19.0, 'azul', 'oro', 1.8), (9.78, -30.5, 'azul', 'oro', -1.5), (-9.78, -52.0, 'rojo', 'azul', 1.2), (9.78, -8.0, 'rojo', 'oro', -1.7)):
    guacamayo(x, z, 1.06, cu, pe, g)
# Bancos de piedra, pegados a la balaustrada.
for s, z in ((-1, -2.0), (1, -14.0), (-1, -26.0), (-1, -44.0), (1, -58.0)):
    viga('P', GRANITO, min(s * 8.3, s * 9.1), max(s * 8.3, s * 9.1), z - 1.1, z + 1.1, 0.42, 0.56, u_m=2.0, techo=GRANITO)
    for dz in (-0.8, 0.8):
        viga('P', GRANITO, min(s * 8.45, s * 8.95), max(s * 8.45, s * 8.95), z + dz - 0.12, z + dz + 0.12, 0.0, 0.42, u_m=2.0, tapas=False)
# El tren del Corcovado en su apeadero, a la izquierda y por debajo de la terraza.
X_TREN, Y_VIA = -12.9, -4.3
viga('FV', HORMIGON, -15.6, -9.96, -66.0, -14.0, Y_VIA - 0.6, Y_VIA, u_m=3.0)
for dx in (-0.6, 0.6):
    barra('FV', HIERRO, P(X_TREN + dx, -66.0, Y_VIA + 0.08), P(X_TREN + dx, -14.0, Y_VIA + 0.08), 0.12)
for z0 in (-62.0, -47.0):
    viga('EV', TREN, X_TREN - 1.3, X_TREN + 1.3, z0, z0 + 14.0, Y_VIA + 0.35, Y_VIA + 3.1, u_m=14.0, techo=TECHO_T)
    viga('EV', TECHO_T, X_TREN - 0.9, X_TREN + 0.9, z0 + 0.6, z0 + 13.4, Y_VIA + 3.1, Y_VIA + 3.32, tapas=True)
for z in np.arange(-30.0, -15.0, 4.0):                                               # la marquesina del andén
    barra('FV', HIERRO, P(-10.6, float(z), Y_VIA), P(-10.6, float(z), Y_VIA + 3.0), 0.12)
viga('FV', TECHO_T, -12.2, -10.1, -31.0, -16.0, Y_VIA + 3.0, Y_VIA + 3.15, tapas=True)

# ==================================================================================
# 3. LA ESCALINATA Y EL CRISTO REDENTOR
# ==================================================================================
# Del final de la terraza baja una escalinata a la plazoleta de la estatua.
N_ESC = 15
for k in range(N_ESC):
    y1 = -k * (-Y_PLAZA / N_ESC)
    viga('K', GRANITO, -7.0, 7.0, Z_FIN - 0.42 * (k + 1), Z_FIN - 0.42 * k, y1 + Y_PLAZA / N_ESC - 0.4, y1 + Y_PLAZA / N_ESC, u_m=2.0, techo=GRANITO)
for s in (-1, 1):                                                                    # el frente de la terraza, a los lados de la escalinata
    viga('P', GRANITO, min(s * 7.0, s * (BORDE + 0.36)), max(s * 7.0, s * (BORDE + 0.36)), Z_FIN - 0.36, Z_FIN, 0.0, 1.06, u_m=2.0, techo=GRANITO)
R_PLAZA = 14.0
plaza = [(-7.0, Z_FIN - 6.0), (7.0, Z_FIN - 6.0)] + [(R_PLAZA * math.sin(a), ZC + R_PLAZA * math.cos(a)) for a in np.linspace(0.5, 2 * math.pi - 0.5, 30)]
PLAZA = material('plaza', imagen_de(GRANITO), rug=0.9)
prisma('K', ROCA, plaza, -40.0, Y_PLAZA, techo=PLAZA, baldosa=4.0)
for i in range(2, len(plaza) - 1):                                                   # su barandilla
    (ax, az), (bx, bz) = plaza[i], plaza[i + 1]
    barra('EV', PIEDRA_C, P(ax, az, Y_PLAZA + 1.0), P(bx, bz, Y_PLAZA + 1.0), 0.2)
    barra('EV', PIEDRA_C, P(ax, az, Y_PLAZA), P(ax, az, Y_PLAZA + 1.0), 0.16)
# --- la estatua ---------------------------------------------------------------------
# De MESHY (10/10, 60 créditos; Isidro: «haz todas estas con Meshy»): la esculpida
# aquí por código —piezas fundidas con un remallado por vóxeles— había mejorado
# mucho, pero la cara y las manos seguían siendo sencillas (está en el historial
# de git). El modelo trae su pedestal; va en un grupo `vert`: conserva su textura
# y le cae la luz del sitio en los vértices.
ALTO_CRISTO = 38.0                                                                  # 30 de estatua y 8 de pedestal
cristo = importar(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'modelos', 'cristo.glb'), 'KV', ALTO_CRISTO, 0.0, ZC)
cristo.data.transform(M.Translation((0, 0, Y_PLAZA)))
vs = np.array([v.co[:] for v in cristo.data.vertices])
print('CRISTO', len(cristo.data.polygons), 'caras; de mano a mano', round(float(vs[:, 0].max() - vs[:, 0].min()), 1), '; fondo', round(float(vs[:, 1].min()), 1), round(float(vs[:, 1].max()), 1))

comprobar_paso(('E', 'EP', 'P', 'EV', 'K'))

# ==================================================================================
# 4. EL MONTE Y LO QUE SE VE DESDE ARRIBA (jugando también: va en el modelo de juego)
# ==================================================================================
# La roca que sostiene la terraza: paredes a pico y, debajo, el monte.
contorno = [(-(BORDE + 0.4), Z_ATRAS), (BORDE + 0.4, Z_ATRAS), (BORDE + 0.4, Z_FIN - 0.4), (-(BORDE + 0.4), Z_FIN - 0.4)]
prisma('FV', ROCA, contorno, -44.0, -0.02, baldosa=5.0)
prisma('FV', ROCA, [(-7.0, Z_FIN - 0.3), (7.0, Z_FIN - 0.3), (7.0, Z_FIN - 6.4), (-7.0, Z_FIN - 6.4)], -44.0, Y_PLAZA - 0.3, baldosa=5.0)
monte('FV', MONTE_R, 0.0, -10.0, 120.0, 190.0, y0=-216.0, seg=16, anillos=6, pico=1.0)
monte('FV', MONTE_R, 0.0, -98.0, 100.0, 186.0, y0=-216.0, seg=16, anillos=6, pico=1.0)
def fuera_de_todo (x, z, margen=1.5):
    if abs(x) < BORDE + margen and Z_FIN - margen < z < Z_ATRAS + margen:
        return False
    if math.hypot(x, z - ZC) < R_PLAZA + margen or (abs(x) < 7.0 + margen and ZC < z < Z_FIN):
        return False
    if math.hypot(x - BASE[0], z - BASE[1]) < R_MIR + margen:
        return False
    return not (-17.0 - margen < x < -9.0 and -68.0 - margen < z < -12.0 + margen)    # el apeadero
n_copas = 0
for _ in range(900):                                                                 # la selva, pegada a la roca
    x, z = random.uniform(-70, 70), random.uniform(-150, 90)
    r = random.uniform(2.6, 5.0)
    if not fuera_de_todo(x, z, r + 0.6):                                             # que ninguna copa asome por un suelo
        continue
    d = max(abs(x) - BORDE, 0.0) if Z_FIN < z < Z_ATRAS else math.hypot(max(abs(x) - BORDE, 0.0), min(abs(z - Z_FIN), abs(z - Z_ATRAS)))
    if z < Z_FIN:
        d = min(d, max(0.0, math.hypot(x, z - ZC) - R_PLAZA))
    if d > 46 or random.random() < d / 60:
        continue
    y = -4.5 - d * 0.75 - random.uniform(0, 3) + (Y_PLAZA if z < Z_FIN else 0.0)
    m_, ry_ = IPE if random.random() < 0.05 else random.choice(SELVA), r * random.uniform(0.6, 0.85)
    if d < 22: follaje_suelto('FV', m_, x, z, y, r, ry_, fino=2, n=26, largo=1.15)
    else: copa('FV', m_, x, z, y, r, ry_, sub=2)
    n_copas += 1
for x, z, alto, y in ((-12.4, -6.0, 9.0, -6.0), (-13.5, 4.0, 10.0, -7.0), (12.2, -12.0, 8.0, -6.5), (13.0, -64.0, 9.0, -7.0), (-12.0, -74.0, 9.0, -8.0), (12.6, 6.0, 9.5, -7.0), (-17.5, -40.0, 9.0, -9.0)):
    palmera('FV', TRONCO, SELVA[1:], x, z, alto=alto, y=y)
print('COPAS', n_copas)

# --- EL RELIEVE, de los picos y de la máscara (rojo: monte · verde: roca · azul: agua) ------------
MASC = lee_imagen('rio-mascara.png'); MX0, MZ0, MAN, MFO = DATOS['zonas']['mascara']; NG_ = 256; kk = MASC.shape[0] // NG_
TROZO = MASC.reshape(NG_, kk, NG_, kk, 3).mean((1, 3)); gx, gz = np.meshgrid(MX0 + (np.arange(NG_) + 0.5) / NG_ * MAN, MZ0 + (np.arange(NG_) + 0.5) / NG_ * MFO)
def mira (m, X, Z):
    """El valor de una rejilla (interpolado) en esos puntos."""
    u, v = np.clip((X - MX0) / MAN * NG_ - 0.5, 0, NG_ - 1.001), np.clip((Z - MZ0) / MFO * NG_ - 0.5, 0, NG_ - 1.001); i, j = v.astype(int), u.astype(int); a, b = v - i, u - j
    return m[i, j] * (1 - a) * (1 - b) + m[i, j + 1] * (1 - a) * b + m[i + 1, j] * a * (1 - b) + m[i + 1, j + 1] * a * b
def lejania (m):
    """A cuántos metros está cada celda de la más cercana que cumpla `m`."""
    q = np.pad(m, 1, mode="edge"); dentro = q[:-2, 1:-1] & q[2:, 1:-1] & q[1:-1, :-2] & q[1:-1, 2:]; b = m & ~dentro      # solo su borde, que son cuatro celdas
    f = np.stack([gx[b], gz[b]], 1).astype(np.float32); d = np.empty(gx.shape, np.float32)
    for i in range(NG_): d[i] = np.sqrt(np.min((gx[i][:, None] - f[:, 0]) ** 2 + (gz[i][:, None] - f[:, 1]) ** 2, axis=1))
    return np.where(m, 0.0, d)
D_LLANO, D_AGUA, ROCA_ = lejania(TROZO[..., 0] < 0.5), lejania(TROZO[..., 2] > 0.5), TROZO[..., 1]
liso = lambda v, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((v - a) / (b - a), 0, 1))
PICOS = []
for x, z, h, nombre in DATOS['picos']:
    if not (MX0 < x < MX0 + MAN and MZ0 < z < MZ0 + MFO): continue
    domo = float(np.max(mira(ROCA_, x + np.array((0, 50, -50, 0, 0.0)), z + np.array((0, 0, 0, 50, -50.0))))) > 0.3 or nombre in ('Pão de Açúcar', 'Irmão Maior', 'Irmão Menor', 'Pedra da Gávea')
    d = float(mira(D_LLANO, np.array(x), np.array(z))); PICOS.append((x, z, h, min(max(1.05 * d, 0.62 * h), 1.7 * h) if domo else min(max(1.3 * d, 1.0 * h), 2.5 * h), domo))
def alturas (X, Z):
    """Metros sobre el mar: el pico que mande en cada punto (domo de granito o loma de selva) y, entre medias, la falda."""
    dl, da = mira(D_LLANO, X, Z), mira(D_AGUA, X, Z); tx, tz = X + 34.0 * (vn_np(X / 70.0, Z / 70.0) - 0.5), Z + 34.0 * (vn_np(X / 70.0 + 9, Z / 70.0) - 0.5)
    h = 0.42 * np.minimum(dl, 330.0) * (0.55 + 0.9 * vn_np(X / 160.0, Z / 160.0))
    for x, z, a, r, domo in PICOS:
        t_ = np.hypot(tx - x, tz - z) / r; c = a * (np.clip(1 - t_ ** 2.3, 0, 1) ** 0.85 if domo else 0.5 + 0.5 * np.cos(math.pi * np.clip(t_, 0, 1)))
        k = 9.0; d_ = np.abs(h - c); h = np.maximum(h, c) + np.where(c > 1.0, k * np.log1p(np.exp(-d_ / k)) * np.clip(np.minimum(h, c) / 30.0, 0, 1), 0.0)
    h = h * (1 + 0.24 * (vn_np(X / 44.0, Z / 44.0) - 0.5) + 0.12 * (vn_np(X / 17.0, Z / 17.0) - 0.5))
    # Al pie del mirador baja a pico: por encima de eso solo están la peña y sus árboles.
    cerca_ = np.hypot(np.maximum(np.abs(X) - 15.0, 0), np.maximum(np.maximum(-Z - 116.0, Z - Z_ATRAS), 0)); h = np.minimum(h, -ABAJO - 34.0 - 0.85 * cerca_ + 7.0 * np.maximum(0, cerca_ - 170.0) + 10.0 * (vn_np(X / 20.0, Z / 20.0) - 0.5))
    return h * liso(da, 2.0, 40.0)
ang_ = np.radians(np.concatenate([np.arange(-118, -42, 4.0), np.arange(-42, 42, 0.62), np.arange(42, 119, 4.0)])); rad_ = [26.0]
while rad_[-1] < 6400.0: r_ = rad_[-1]; rad_.append(r_ + (max(9.0, 0.058 * r_) if r_ < 1000 else 46.0 if r_ < 3300 else 92.0))
# Los montes de lejos llevan UNA imagen pintada desde donde se miran (azimut por altura de la
# vista): la roca y la selva se reparten punto a punto, por la cuesta, y no cara a cara, que
# dejaba el borde en dientes de sierra. Como están a más de medio kilómetro, moverse unos
# metros por la terraza no la descoloca.
OJO = (4.0, 32.0, 0.0); AZ, E0_, E1_ = math.radians(44.0), math.radians(-34.0), math.radians(4.0)
def tex_montes (W=2048, Hh=1024):
    az = np.linspace(-AZ, AZ, W // 2); rs = np.geomspace(330.0, 6600.0, 460); A_, R_ = np.meshgrid(az, rs, indexing='ij')
    X, Z = OJO[0] + R_ * np.sin(A_), OJO[2] - R_ * np.cos(A_); h = alturas(X, Z); roc = mira(ROCA_, X, Z)
    dr = np.gradient(h, axis=1) / np.gradient(rs)[None, :]; da = np.gradient(h, axis=0) / (R_ * (az[1] - az[0])); ny = 1 / np.sqrt(1 + dr ** 2 + da ** 2)
    el = np.maximum.accumulate(np.arctan2(ABAJO + h - OJO[1], R_), axis=1); filas = E1_ + (E0_ - E1_) * (np.arange(Hh) + 0.5) / Hh; k = np.empty((Hh, W // 2), np.float32)
    for i in range(W // 2): k[:, i] = np.interp(filas, el[i] + np.arange(len(rs)) * 1e-9, np.arange(len(rs)))   # en qué punto del rayo toca el monte
    k = np.repeat(k, 2, axis=1); k[:, 1:-1:2] = (k[:, 1:-1:2] + k[:, 2::2]) / 2; ci = np.minimum(np.arange(W) // 2, W // 2 - 1); k0 = np.minimum(k.astype(int), len(rs) - 2); f_ = k - k0
    saca = lambda m: m[ci[None, :], k0] * (1 - f_) + m[ci[None, :], k0 + 1] * f_
    X, Z, h, ny, roc, R_ = (saca(m) for m in (X, Z, h, ny, roc, R_)); lado = R_ * np.linspace(-AZ, AZ, W)[None, :]
    grano = vn_np(X / 60.0, Z / 60.0) * 0.5 + vn_np(lado / 26.0, h / 48.0) * 0.32 + vn_np(lado / 9.0, h / 15.0) * 0.18
    roca_ = np.clip((roc * 0.5 + (1 - ny) * 1.25 + (grano - 0.5) * 1.0 - 0.56) * 7.0 + 0.5, 0, 1)
    n = BOSQUE_A.shape[0]; toma = lambda u, v: BOSQUE_A[(v * n).astype(int) % n, (u * n).astype(int) % n]; llano = np.clip((ny - 0.62) * 6, 0, 1)[..., None]
    selva = toma(X / TESELA, Z / TESELA) * llano + toma(lado / TESELA, -h / TESELA) * (1 - llano); selva = selva * (0.72 + 0.56 * vn_np(X / 120.0, Z / 120.0))[..., None] * 1.06
    veta = 0.5 * vn_np(lado / 7.0, h / 110.0) + 0.3 * vn_np(lado / 2.6, h / 60.0) + 0.2 * vn_np(lado / 30.0, h / 14.0)     # chorreras de agua en el granito
    piedra = np.array((0.60, 0.565, 0.52), np.float32) * (0.62 + 0.72 * veta)[..., None]; liquen = np.clip((vn_np(lado / 17.0, h / 40.0) - 0.62) * 5, 0, 1)[..., None]; piedra = piedra * (1 - 0.35 * liquen) + np.array((0.30, 0.33, 0.20), np.float32) * 0.35 * liquen
    orla_ = np.clip(1 - np.abs(roca_ - 0.35) * 3.2, 0, 1)[..., None]; a = selva * (1 - roca_[..., None]) + piedra * roca_[..., None]
    return guardar('montes', np.clip(a * (1 - 0.3 * orla_), 0, 1), 86)
MONTES = material('montes', tex_montes(), rug=1.0)
def uv_montes (p):
    dx, dz, dy = p.x - OJO[0], -p.y - OJO[2], p.z - OJO[1]; return (math.atan2(dx, -dz) + AZ) / (2 * AZ), (math.atan2(dy, math.hypot(dx, dz)) - E0_) / (E1_ - E0_)
RR, AA = np.meshgrid(np.array(rad_), ang_, indexing='ij'); RX, RZ = RR * np.sin(AA), ZC - RR * np.cos(AA); RH = alturas(RX, RZ); ROC = mira(ROCA_, RX, RZ); n_t = [0, 0, 0]
for i in range(RX.shape[0] - 1):
    for j in range(RX.shape[1] - 1):
        e = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; hs = [float(RH[c]) for c in e]
        if max(hs) < 5.0 or (RR[i, j] > 1500 and abs(math.degrees(AA[i, j])) > 50): continue
        pts = [P(float(RX[c]), float(RZ[c]), ABAJO + (h - 2.0 if h < 5.0 else h)) for c, h in zip(e, hs)]; nrm = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized(); cuesta = abs(nrm.z)
        roca_ = cuesta < 0.62 and (np.mean([ROC[c] for c in e]) > 0.25 or cuesta < 0.42) or np.mean([ROC[c] for c in e]) > 0.72
        if RR[i, j] > 520 and abs(math.degrees(AA[i, j])) < 41:
            q = [uv_montes(p) for p in pts]
            if all(0 < u < 1 and 0 < v < 1 for u, v in q): cara('FV', MONTES, pts, uvs=q, hacia=ARRIBA).smooth = True; n_t[2] += 1; continue
        u0, v0 = math.floor(pts[0].x / TESELA), math.floor(pts[0].y / TESELA); uvs = [(p.x / TESELA - u0, p.y / TESELA - v0) for p in pts]
        if roca_ or cuesta < 0.66:
            u_ = V((-nrm.y, nrm.x, 0)).normalized() if cuesta < 0.999 else V((1, 0, 0)); v_ = nrm.cross(u_); T_ = 95.0 if roca_ else TESELA; uvs = [((p - pts[0]).dot(u_) / T_ + (j * 0.37) % 1, (p - pts[0]).dot(v_) / T_ + (i * 0.61) % 1) for p in pts]
        cara('FV', PENON if roca_ else BOSQUE, pts, uvs=uvs, hacia=ARRIBA).smooth = True; n_t[int(roca_)] += 1
print('RELIEVE', n_t, round(time.time() - H.E.t0, 1), 's')
def alto_en (x, z): return float(alturas(np.array([[float(x)]]), np.array([[float(z)]]))[0, 0])
# --- EL LLANO, recortado por la costa; la laguna; la orla de las playas; y el mar ----------------
ORILLA = [tuple(q) for q in DATOS['orilla']]
TIERRA = ORILLA + [(-1651.0, 3000.0), (6100.0, 3000.0)]
def de_llano (x0, x1, z0, z1):
    if X0_ <= x0 and x1 <= X0_ + AN_ and Z0_ <= z0 and z1 <= Z0_ + FO_: return ZONA_SUR, lambda x, z: ((x - X0_) / AN_, 1 - (z - Z0_) / FO_)
    return BOSQUE, lambda x, z: (x / TESELA, -z / TESELA)
terreno_plano('FP', TIERRA, (-3000.0, X0_, -800.0, -100.0, 600.0, X0_ + AN_, 3000.0), (-5200.0, Z0_, -2300.0, -1300.0, Z0_ + FO_, 800.0), de_llano, y=ABAJO + 3.0)
for l in DATOS['laguna']:
    if len(l) < 40: continue
    for t_ in tessellate_polygon([[P(*q) for q in l]]): cara('FP', LAGUNA, [P(*l[i], ABAJO + 5.0) for i in t_], hacia=ARRIBA, baldosa=90.0)
s_ = 0.0; no = []
for i, (x, z) in enumerate(ORILLA):
    a, b = ORILLA[max(0, i - 1)], ORILLA[min(len(ORILLA) - 1, i + 1)]; l_ = max(1e-3, math.hypot(b[0] - a[0], b[1] - a[1])); no.append(((b[1] - a[1]) / l_, -(b[0] - a[0]) / l_))
m_ = (ORILLA[400][0] + no[400][0] * 6, ORILLA[400][1] + no[400][1] * 6); SG = -1.0 if dentro_de(TIERRA, *m_) else 1.0
for (a, na), (b, nb_) in zip(zip(ORILLA, no), zip(ORILLA[1:], no[1:])):
    if math.hypot(a[0], a[1] - ZC) > 3600 or a[1] > -300: continue
    l_ = math.hypot(b[0] - a[0], b[1] - a[1]) / 150.0; f = lambda q, n_, d: P(q[0] + n_[0] * d * SG, q[1] + n_[1] * d * SG, ABAJO + (4.0 if d < 0 else 1.6))
    cara('FP', ORLA, [f(a, na, -3.0), f(b, nb_, -3.0), f(b, nb_, 30.0), f(a, na, 30.0)], uvs=[(s_, 0.0), (s_ + l_, 0.0), (s_ + l_, 1.0), (s_, 1.0)], hacia=ARRIBA); s_ = (s_ + l_) % 64
rect('FP', MAR, -7600.0, 7600.0, -7600.0, 1500.0, ABAJO, 420.0)
# --- LA CIUDAD: los edificios de cuatro plantas para arriba, con su altura; los bajos van pintados ---
n_ed = 0; PIES = alturas(np.array([[c[0] for c in DATOS['casas']]]), np.array([[c[1] for c in DATOS['casas']]]))[0]
for (x, z, w, d, g, h), pie in zip(DATOS['casas'], PIES):
    y = ABAJO + 3.0 + max(0.0, float(pie) - 3.0); c, s = math.cos(g), math.sin(g); mat = CIUDAD[3] if h > 24 and w * d > 260 else random.choice(CIUDAD[:3]); n_ed += 1
    e = [(x + a * w / 2 * c - b * d / 2 * s, z + a * w / 2 * s + b * d / 2 * c) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; u0, v0 = random.randint(0, 3) / 4, random.randint(0, 3) / 4
    for (p, q, l_) in ((e[0], e[1], w), (e[1], e[2], d), (e[2], e[3], w), (e[3], e[0], d)):
        f = V(((p[0] + q[0]) / 2 - x, -((p[1] + q[1]) / 2 - z), 0))
        if f.dot(P(0, 0) - P(x, z)) < 0: continue                                       # las que dan la espalda no se ven nunca
        l_, k_ = max(1, round(l_ / 1.7)) / 4, max(1, round(h / 1.6)) / 4; cara('FV', mat, [P(*p, y - 4.0), P(*q, y - 4.0), P(*q, y + h), P(*p, y + h)], uvs=[(u0, v0), (u0 + l_, v0), (u0 + l_, v0 + k_), (u0, v0 + k_)], hacia=f)
    cara('FV', AZOTEA_L, [P(*q, y + h) for q in e], hacia=ARRIBA)
# Las favelas, trepando por las faldas de Rocinha y de Vidigal.
n_fav = 0
rumbo = lambda g, d: (d * math.sin(math.radians(g - 208.0)), ZC - d * math.cos(math.radians(g - 208.0)))
for (cx, cz), rx, rz, n_ in ((rumbo(221.5, 2400.0), 110.0, 130.0, 240), (rumbo(209.6, 2690.0), 120.0, 80.0, 170)):
    for _ in range(n_):
        a_, d_ = random.uniform(0, 6.283), math.sqrt(random.random()); x, z = cx + rx * d_ * math.cos(a_), cz + rz * d_ * math.sin(a_); t_ = random.uniform(4.0, 7.0)
        cubo('FV', random.choice(FAVELA), P(x, z, ABAJO + 2.0 + alto_en(x, z) + t_ * 0.3), (t_, t_ * random.uniform(0.8, 1.4), t_ * 0.9), random.uniform(0, 1.5)); n_fav += 1
print('EDIFICIOS', n_ed, 'FAVELA', n_fav, round(time.time() - H.E.t0, 1), 's')
# Las islas Cagarras, mar adentro, y los veleros de la laguna y de la playa.
for l in DATOS['islas']:
    x, z = np.mean([q[0] for q in l]), np.mean([q[1] for q in l]); r_ = max(20.0, 0.5 * max(max(q[0] for q in l) - min(q[0] for q in l), max(q[1] for q in l) - min(q[1] for q in l)))
    if math.hypot(x, z) < 6800 and z < -1500: monte('FV', MONTE_L, x, z, r_, r_ * 0.42, y0=ABAJO, seg=12, anillos=4, pico=0.7)
LAG = [tuple(q) for q in max(DATOS['laguna'], key=len)]
VELA = material('vela', color=(0.9, 0.9, 0.88), rug=0.8)
for _ in range(34):
    x, z = random.uniform(-900, 500), random.uniform(-3600, -500); en_l = dentro_de(LAG, x, z)
    if not (en_l and random.random() < 0.6 or z < -2100 - 0.6 * (x + 600)): continue
    if not en_l and float(mira(D_AGUA, np.array(x), np.array(z))) > 1: continue
    a_, h_ = random.uniform(0, 3), random.uniform(5, 9); q = lambda u_, v_: P(x + u_ * math.cos(a_), z + u_ * math.sin(a_), ABAJO + 5.5 + v_); cara('FV', VELA, [q(0, 0.6), q(h_ * 0.45, 0.8), q(0, h_)]); cara('FV', VELA, [q(-0.6, 0.6), q(-h_ * 0.3, 0.8), q(-0.4, h_ * 0.8)])
# Dos alas delta, planeando sobre la selva.
for (x, z, y, giro, mat) in ((-52.0, -150.0, -12.0, 0.5, ALA[0]), (70.0, -230.0, -30.0, -0.7, ALA[1])):
    c, s = math.cos(giro), math.sin(giro)
    pt = lambda a, b, h=0.0: P(x + a * c - b * s, z + a * s + b * c, y + h)
    cara('EP', mat, [pt(0, 3.0, 0.4), pt(-5.0, -2.0), pt(0, -0.6, 0.2)], hacia=ARRIBA)
    cara('EP', mat, [pt(0, 3.0, 0.4), pt(0, -0.6, 0.2), pt(5.0, -2.0)], hacia=ARRIBA)
    barra('EV', NEGRO, pt(0, 0.6, -1.2), pt(0, -1.2, -1.3), 0.4)

cupula('CP', CIELO, 7000.0, 0.0, -80.0)

# ==================================================================================
# 5. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'P': ('luzS-pista', 'atlas', 'luzS'),
        'K': ('luzK-plaza', 'atlas', 'luzK'),
        'KV': ('vert-cristo', 'vert', None),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'FV': ('vert-lejos', 'vert', None),
        'FP': ('planoF', 'plano', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-rio', ['P', 'K', 'KV', 'EV', 'EP', 'FV', 'FP']), ('lugar-rio-ciudad', ['CP'])],
    # De día, la receta de Salónica: sol fuerte y algo dorado, cielo muy flojo.
    sol_hacia=SOL, sol_color=(1.0, 0.9, 0.72), sol_fuerza=7.5, cielo_fuerza=0.12, cielo_altura=42, cielo_giro=150,
    escala=0.62, satura=0.9, no_alumbran=('CP', 'FP'), suaves=('monte-selva', 'monte-roca', 'monte-lejos', 'nube'), fundir=True)
