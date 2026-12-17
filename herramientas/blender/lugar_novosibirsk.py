# Novosibirsk: encima del Obi helado, en la noche azul de Siberia (10/10/2026).
#   blender -b -P herramientas/blender/lugar_novosibirsk.py              (entero)
#   blender -b -P herramientas/blender/lugar_novosibirsk.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_novosibirsk.py -- --reusar  (retocar la luz)
#
# Sitio, entrada y hora elegidos por mí (Isidro, 10/10: «elige tú y sigue sin
# parar»). El parte de la misión ya lo decía: «se curan en el hielo» y «debajo del
# hielo se ven formas quietas». Así que se juega SOBRE EL RÍO HELADO, los alienz
# SALEN DE DEBAJO DEL HIELO por un boquete, y es la NOCHE AZUL del invierno
# siberiano.
#
# Cómo está puesto. Se mira río arriba:
#   · el hielo, con sus grietas, la nieve barrida y, donde está limpio, las formas
#     oscuras de lo que espera debajo;
#   · al fondo, el boquete: una rampa de hielo roto de ±7,6 que baja 3,6 m al agua
#     negra (`hueco` y `entrada`), y detrás los bloques de hielo levantados y el
#     puente de Bugrinski, con su arco rojo, encendido;
#   · a los lados, casetas de pescar en el hielo, una barcaza atrapada a la
#     izquierda y la base alien en un ruedo a la derecha;
#   · solo en el vuelo: el arco entero, las dos orillas y la ciudad con la cúpula
#     de la Ópera.
#
# 11/12, A SU TAMAÑO (Isidro: «hay mapas que no son muy fieles a la vida real»):
# el Obi mide aquí unos 760 m de orilla a orilla (era 260) y el puente de
# Bugrinski es como el de verdad: UN arco rojo de 380 m de luz que sube 70 m
# sobre el tablero, a 16 m del hielo, con las péndolas cruzadas en red y SIN
# pilas debajo del arco (antes había dos en medio del campo: el arco salta el
# río entero). La Ópera, tierra adentro, a un par de kilómetros.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H

SOL = (-0.3, 0.6, 0.74)                  # la luna, a la espalda y algo a la izquierda
iniciar('novosibirsk', 3524, eje=(0.0, -80.0), encendidas=0.3, reflejo=(0.1, 0.16, 0.3))

ZANJA = 7.6
Z_BOCA, Z_PIE = -64.0, -78.0
HONDO = 3.6
BASE = (12.6, -44.0)
ZP = -104.0                              # el puente
Y_TABLERO = 16.0
ORILLA = 380.0                           # medio río: el Obi a su anchura

# 04/12 (lavado completo: «Novosibirsk es un campo de hielo casi vacío»). Lo de los
# lados se apunta aquí arriba porque la pista lo necesita antes de construirlo:
# cada caseta encendida y cada bidón ardiendo echan su luz pintada en el hielo
# (como las farolas de Chongqing; de noche la luz horneada no llega a tanto).
CASETAS_CERCA = [(-11.4, -8.0), (-13.5, -26.0), (-11.0, -50.0), (11.2, -14.0), (14.5, -24.0), (11.4, -62.0), (-15.0, -40.0)]
BIDONES = [(-8.6, -3.5), (8.7, -29.0), (-8.8, -46.0)]
# 04/12 tarde (Isidro: «no tiene buen contraste, tampoco entiendo qué sitio es»).
# Jugando en vertical solo se ven los lados del fondo (z de -40 a -64, |x| de 9 a
# 14): ahí va lo que dice RUSIA sin leer nada, la matrioska y la escultura de
# hielo con cúpula de cebolla (Novosibirsk monta cada invierno su ciudad de
# hielo). Y el hielo cruzado por la «ledóvaya pereprava», la carretera de hielo
# marcada con abetitos clavados en la nieve, como se hace allí; el Lada se hundió
# al salirse de ella.
MATRIOSKA = (11.2, -55.5)
ESCULTURA = (-12.4, -56.5)                # más abajo tapaba el marcador de monedas
Z_CAMINO = (-38.5, -33.0)

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -9.2, 9.2, Z_BOCA, 12.0
PW, PH_ = 512, 2048
KX, KZ = PW / (PX1 - PX0), PH_ / (PZ1 - PZ0)
def a_px (x, z):
    return int(round((x - PX0) * KX)), int(round((z - PZ0) * KZ))

def hielo (h, w, semilla_y=20, semilla_x=6):
    """Hielo de río: azul donde está limpio, nieve azulada donde la dejó el viento.
    (04/12: más oscuro y más azul. Con la nieve casi blanca, jugando parecía
    mediodía y no la noche que es.)"""
    # (04/12 tarde: «no tiene buen contraste». El hielo y la nieve eran dos azules
    # casi iguales y el campo, un gris plano. Ahora la nieve es clara y el hielo
    # barrido, oscuro, con el borde definido: se lee de un vistazo y los alienz,
    # oscuros, destacan sobre la nieve. La noche la siguen poniendo el azul y las
    # luces cálidas.)
    limpio = np.array((0.2, 0.31, 0.45), np.float32) * (0.85 + 0.25 * nube(h, w, semilla_y, semilla_x))[..., None]
    nieve = np.array((0.74, 0.8, 0.91), np.float32) * (0.93 + 0.09 * nube(h, w, semilla_y * 2, semilla_x * 2))[..., None]
    m = np.clip((nube(h, w, semilla_y + 6, semilla_x + 2) - 0.13) / 0.08, 0, 1)[..., None]     # 11/12: menos calvas (el Obi es blanco: el viento solo barre algún trozo)      # casi todo nieve, con calvas de hielo barrido de orilla neta (a medias era una piel de vaca)
    return limpio * (1 - m) + nieve * m, m[..., 0]

def grietas (a, cuantas, largo=(40, 220)):
    Hh, W = a.shape[:2]
    for _ in range(cuantas):
        c, f = random.uniform(0, W), random.uniform(0, Hh)
        ang = random.uniform(0, 6.28)
        for _ in range(random.randint(*largo)):
            ang += random.uniform(-0.25, 0.25)
            c += math.cos(ang); f += math.sin(ang)
            ci, fi = int(c), int(f)
            if 1 <= ci < W - 1 and 1 <= fi < Hh - 1:
                a[fi, ci] = (0.88, 0.94, 0.98)
                a[fi, ci + 1] *= 0.86

def nieve_viva (a, m):
    """17/12 (auditoría: «la pista de Novosibirsk es lisa»): de cerca la nieve era
    un blanco sin nada. Grano de foto (arena de Poly Haven pasada a gris: la
    costra de nieve tiene el mismo grano), las ondas que talla el viento
    (sastrugi: cresta clara, sombra azul), el labio de nieve donde el viento barre
    el hielo, el hielo con burbujas y vetas de nieve arrastrada, y lo que pasa
    por encima (el rastro verde de los alienz desde el boquete y botas).
    No gasta el azar del guion: todo lo que se sortea después sale igual y vale
    con `--reusar`."""
    import pista
    VI = pista.V
    azar, azar_np = random.getstate(), H.E.rng.bit_generator.state
    random.seed(2317)
    H.E.rng = np.random.default_rng(2317)
    try:
        yy, xx = np.mgrid[0:PH_, 0:PW].astype(np.float32)
        X, Z = PX0 + (xx + 0.5) / KX, PZ0 + (yy + 0.5) / KZ
        nv = m[..., None]                                                 # 1 nieve, 0 hielo barrido
        # El grano: dos fotos a dos tamaños, a manchas, solo la luz (el color lo pone la nieve).
        def gris (nombre, lado):
            g = H.foto(nombre, lado).mean(axis=2)
            return ((g - g.mean()) / (g.std() + 1e-4))[..., None]
        g = VI.a_manchas(VI.tejar(gris('sand_01', 96), PH_, PW), VI.tejar(gris('coast_sand_01', 160), PH_, PW), 22, 6)
        a *= (1 + 0.075 * np.clip(g, -2.5, 2.5) * (0.5 + 0.5 * nv))
        # Sastrugi: ondas de través, torcidas, solo en la nieve y a rodales.
        tuerce = 1.6 * VI.vn_np(X / 7.0, Z / 7.0) + 0.5 * VI.vn_np(X / 2.2 + 9, Z / 2.2)
        fase = (X * math.cos(0.42) + Z * math.sin(0.42)) * (2 * np.pi / 0.85) + tuerce * 2 * np.pi
        rodal = np.clip((VI.vn_np(X / 5.0 + 3, Z / 5.0) - 0.35) * 3.2, 0, 1)
        luz = np.cos(fase) * np.clip(np.sin(fase) * 1.4 + 0.4, 0, 1)        # cara al sol, clara; detrás, azul
        a *= 1 + (0.09 * luz * rodal * m)[..., None]
        a += (np.clip(-np.cos(fase), 0, 1) ** 3 * rodal * m * 0.05)[..., None] * np.array((-0.6, -0.3, 0.2), np.float32)
        # El labio: donde la nieve se acaba contra el hielo barrido, un cordón claro
        # del lado del viento y su sombra del otro.
        tras = np.roll(m, 5, axis=0) * 0.5 + np.roll(m, 4, axis=1) * 0.5
        labio = np.clip(m - tras, 0, 1)
        a += (labio * 0.22)[..., None] * np.array((0.9, 0.95, 1.0), np.float32)
        a *= (1 - 0.25 * np.clip(tras - m, 0, 1))[..., None]
        # El hielo: burbujas blancas presas y vetas de nieve que arrastra el viento.
        hielo_ = 1 - m
        # Más claro que antes: el suelo oscuro se come a los alienz (Isidro, 17/12:
        # «los personajes no quedan bien resaltados cuando el fondo es oscuro»).
        a += (hielo_ * 0.3)[..., None] * (np.array((0.42, 0.55, 0.7), np.float32) - a)
        veta = np.clip(np.sin((X * math.cos(0.42) + Z * math.sin(0.42) + 0.4 * VI.vn_np(X, Z)) * (2 * np.pi / 0.37)) * 3 - 2.2, 0, 1)
        veta *= np.clip((VI.vn_np(X / 1.5, Z / 1.5 + 4) - 0.45) * 4, 0, 1)
        a[:] = a + (hielo_ * veta * 0.45)[..., None] * (np.array((0.78, 0.85, 0.95), np.float32) - a)
        q = VI.Huellas(a, PX0, PX1, PZ0, PZ1)
        for _ in range(900):
            c, f_ = random.randrange(2, PW - 3), random.randrange(2, PH_ - 3)
            if m[f_, c] < 0.3:
                a[f_, c] = a[f_, c] * 0.4 + 0.6 * np.array((0.85, 0.92, 1.0), np.float32)
        q.motas(2600, [(0.95, 0.97, 1.0), (0.88, 0.93, 1.0), (0.6, 0.68, 0.8)])
        q.pisadas(14, PX0 + 1, PX1 - 1, (0.1, 0.2))
        q.rastro(12, -6.0, 6.0, (6.0, 22.0))
    finally:
        random.setstate(azar)
        H.E.rng = np.random.default_rng()
        H.E.rng.bit_generator.state = azar_np

def tex_pista ():
    """El hielo donde se juega: grietas blancas, nieve barrida y, bajo el hielo
    limpio, las siluetas oscuras de lo que espera la primavera."""
    a, m = hielo(PH_, PW)
    yy, xx = np.mgrid[0:PH_, 0:PW].astype(np.float32)
    for _ in range(18):                                                  # las formas de debajo: bultos alargados, verdosos (04/12: menos y más tenues; sobre el hielo azul oscuro eran manchas de camuflaje)
        x, z = random.uniform(-8.0, 8.0), random.uniform(PZ0 + 2, PZ1 - 2)
        c, f = a_px(x, z)
        giro = random.uniform(0, 3.14)
        dx, dy = (xx - c) * math.cos(giro) + (yy - f) * math.sin(giro), -(xx - c) * math.sin(giro) + (yy - f) * math.cos(giro)
        d = np.hypot(dx / (random.uniform(0.9, 1.5) * KX), dy / (random.uniform(0.35, 0.55) * KZ))
        forma = np.clip(1 - d, 0, 1) ** 0.9 * (1 - 0.7 * m) * 0.24
        a = a * (1 - forma[..., None]) + np.array((0.03, 0.1, 0.08), np.float32) * forma[..., None]
    grietas(a, 70)
    def mancha (x, z, r_, k, forma=1.0):
        c, f_ = a_px(x, z)
        rc, rf = int(r_ * KX * forma) + 2, int(r_ * KZ) + 2
        y0, y1, x0, x1 = max(0, f_ - rf), min(PH_, f_ + rf), max(0, c - rc), min(PW, c + rc)
        if y1 <= y0 or x1 <= x0:
            return
        my, mx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.hypot((mx - c) / (r_ * KX * forma), (my - f_) / (r_ * KZ))
        a[y0:y1, x0:x1] *= (1 - (1 - k) * np.clip(1 - d, 0, 1) ** 1.5)[..., None]
    for x, z, r_ in ((4.4, -14.0, 1.5), (-4.8, -33.0, 1.6), (1.6, -52.0, 1.4)):       # la guerra: hielo quemado
        mancha(x, z, r_ * 1.5, 0.7, 1.1)
        mancha(x, z, r_, 0.4)
    for k in range(13):                                                  # las grietas grandes que salen del boquete
        x, z = -7.0 + k * 1.16, PZ0
        ang = math.pi / 2 + random.uniform(-0.6, 0.6)
        for i in range(int(random.uniform(4.0, 16.0) * KZ)):
            ang += random.uniform(-0.1, 0.1)
            x += math.cos(ang) / KX; z += math.sin(ang) / KZ
            c, f_ = a_px(x, z)
            if 3 < c < PW - 4 and 0 <= f_ < PH_ - 1:
                a[f_, c - 1:c + 2] = (0.05, 0.12, 0.14)
                a[f_, c + 2] = (0.9, 0.95, 1.0)
    # Las rodadas de las motos de nieve: dos surcos paralelos que cruzan la pista
    # haciendo eses, de una caseta a otra. Es lo que dice que aquí vivía gente.
    for x_a, z_a, x_b, z_b in ((-9.2, -6.0, 9.2, -20.0), (9.2, -30.0, -9.2, -44.0), (-9.2, -52.0, 6.0, PZ1 - 70.0), (-9.2, 6.0, 9.2, 2.0)):
        pasos = 900
        for i in range(pasos):
            t = i / pasos
            x = x_a + (x_b - x_a) * t + 1.2 * math.sin(t * math.pi * 2.2)
            z = z_a + (z_b - z_a) * t
            dx, dz = (x_b - x_a) + 1.2 * 2.2 * math.pi * math.cos(t * math.pi * 2.2), (z_b - z_a)
            n = math.hypot(dx, dz) or 1.0
            for lado in (-0.28, 0.28):                               # las dos orugas, a medio metro
                c, f_ = a_px(x - dz / n * lado, z + dx / n * lado)
                if 1 <= c < PW - 3 and 1 <= f_ < PH_ - 1:
                    a[f_, c - 1:c + 3] *= 0.84                       # el surco, algo más oscuro
                    a[f_ - 1, c - 1:c + 3] = a[f_ - 1, c - 1:c + 3] * 0.6 + 0.4 * np.array((0.7, 0.78, 0.9), np.float32)
    # La carretera de hielo: una franja barrida de lado a lado, el hielo oscuro
    # pulido por las ruedas, los cordones de nieve que deja la pala a cada lado y
    # las rodadas claras de escarcha.
    _, f0 = a_px(0, Z_CAMINO[0]); _, f1 = a_px(0, Z_CAMINO[1])
    franja = np.array((0.16, 0.25, 0.37), np.float32) * (0.9 + 0.2 * nube(f1 - f0, PW, 4, 40))[..., None]
    a[f0:f1] = franja
    for borde in (f0, f1):
        a[max(0, borde - 9):borde + 3] = np.array((0.86, 0.9, 0.97), np.float32) * (0.95 + 0.05 * nube(12 + min(0, borde - 9), PW, 2, 60))[..., None]
    for dz in (1.3, 1.9, 3.6, 4.2):                                      # dos coches de ancho, dos ruedas cada uno
        _, ff = a_px(0, Z_CAMINO[0] + dz)
        a[ff:ff + 5] = a[ff:ff + 5] * 0.55 + 0.45 * np.array((0.6, 0.68, 0.8), np.float32)
    # Jugando en vertical, cerca de la cámara solo cabe la pista: lo que cuente el
    # sitio tiene que ir pintado en ella (plano, para que los alienz pasen por
    # encima). Vetas del viento a lo largo del río y grano de la costra de nieve…
    a *= (0.95 + 0.1 * nube(PH_, PW, 10, 70))[..., None]
    a *= (0.97 + 0.06 * np.random.default_rng(7).random((PH_, PW), dtype=np.float32))[..., None]
    # …agujeros de pesca de otros días, ya helados: el disco de hielo nuevo, más
    # oscuro, con el reborde de nieve y las esquirlas de picarlo alrededor…
    for _ in range(16):
        x, z = random.uniform(-8.6, 8.6), random.uniform(PZ0 + 6, PZ1 - 1)
        r_ = random.uniform(0.24, 0.34)
        c, f_ = a_px(x, z)
        rc, rf = int(r_ * 2.6 * KX), int(r_ * 2.6 * KZ)
        y0, y1, x0, x1 = max(0, f_ - rf), min(PH_, f_ + rf), max(0, c - rc), min(PW, c + rc)
        my, mx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.hypot((mx - c) / KX, (my - f_) / KZ) / r_
        trozo = a[y0:y1, x0:x1]
        dentro = (d < 1)[..., None]
        trozo[:] = np.where(dentro, np.array((0.1, 0.2, 0.3), np.float32) * (0.8 + 0.4 * d)[..., None], trozo)
        borde = ((d >= 1) & (d < 1.35))[..., None]
        trozo[:] = np.where(borde, trozo * 0.3 + 0.7 * np.array((0.82, 0.88, 0.95), np.float32), trozo)
        for _ in range(14):
            t, rr = random.uniform(0, 6.28), r_ * random.uniform(1.5, 2.4)
            cc, ff = a_px(x + rr * math.cos(t), z + rr * math.sin(t))
            if 0 <= cc < PW - 2 and 0 <= ff < PH_ - 2:
                a[ff:ff + 2, cc:cc + 2] = (0.84, 0.9, 0.96)
    # …y pisadas de botas que cruzan de una caseta a otra.
    for x_a, z_a, x_b, z_b in ((-9.2, -9.0, 9.2, -15.0), (9.2, -24.0, -9.2, -27.0), (-9.2, -50.0, 3.0, -58.0)):
        largo = math.hypot(x_b - x_a, z_b - z_a)
        ux, uz = (x_b - x_a) / largo, (z_b - z_a) / largo
        for k in range(int(largo / 0.38)):
            lado = 0.13 if k % 2 else -0.13
            x, z = x_a + ux * k * 0.38 - uz * lado, z_a + uz * k * 0.38 + ux * lado
            c, f_ = a_px(x, z)
            if 3 <= c < PW - 4 and 6 <= f_ < PH_ - 7:
                a[f_ - 4:f_ + 4, c - 2:c + 3] *= 0.8
    nieve_viva(a, m)
    # La luz que echan las ventanas de las casetas y los bidones ardiendo, pintada:
    # de noche es lo único cálido del río, y sin ella el campo era un plano azul.
    yy, xx = np.mgrid[0:PH_, 0:PW].astype(np.float32)
    def resplandor (x, z, radio, color, fuerza):
        c, f_ = a_px(x, z)
        d = np.hypot((xx - c) / (radio * KX), (yy - f_) / (radio * KZ))
        k = (np.clip(1 - d, 0, 1) ** 2 * fuerza)[..., None]
        a[:] = a + k * (np.array(color, np.float32) - a * 0.5)
    for x, z in CASETAS_CERCA:
        if abs(x) < 14.0 and PZ0 < z < PZ1:
            resplandor(math.copysign(PX1, x), z + 0.2, 5.0, (1.0, 0.66, 0.34), 0.7)
    for x, z in BIDONES:
        resplandor(x, z, 3.8, (1.0, 0.5, 0.2), 0.9)
    resplandor(PX1, MATRIOSKA[1], 4.0, (1.0, 0.8, 0.55), 0.5)             # el foco de la matrioska
    resplandor(PX0, ESCULTURA[1] + 1.0, 4.5, (0.3, 0.75, 1.0), 0.6)      # la escultura, azul
    return guardar('pista', np.clip(a, 0, 1), 88)

def tex_hielo ():
    a, m = hielo(512, 512, 8, 8)
    # 17/12: lejos, las calvas de hielo oscuro marcaban una cuadrícula (se veía que
    # la baldosa se repite cada 24 m). A medio camino de la nieve se leen como
    # hielo y no dibujan la repetición.
    a += ((1 - m) * 0.45)[..., None] * (np.array((0.6, 0.68, 0.82), np.float32) - a)
    grietas(a, 30, (60, 300))
    return guardar('hielo-obi', np.clip(a, 0, 1), 88)

PISTA = material('pista', tex_pista(), rug=0.5)
HIELO = material('hielo-obi', tex_hielo(), rug=0.5)
NIEVE = material('nieve', guardar('nieve-sib', np.clip(lienzo(128, 128, (0.86, 0.9, 0.95)) * (0.94 + 0.08 * nube(128, 128, 5, 5))[..., None], 0, 1), 88), rug=1.0)
OXIDO_T = material('casco-oxido', de_polyhaven('rusty_metal_02', 256, 0x8a5a44, 0.6), rug=0.9)
HORMIGON = material('hormigon', de_polyhaven('cracked_concrete_wall', 512, 0x9aa0a8, 0.5), rug=0.95)
AZOTEA = material('azotea', tex_azotea((0.74, 0.8, 0.88)))
# OJO: los colores lisos van en LINEAL.
HIELO_B = material('hielo-bloque', color=(0.4, 0.6, 0.74), rug=0.3)
BLANCO = material('nieve-lisa', color=(0.74, 0.8, 0.88), rug=1.0)
ROJO_P = material('brillo-arco', color=(0.9, 0.1, 0.06), emite=1.4)                  # el arco, iluminado de rojo
LUZ_P = material('brillo-puente', color=(1.0, 0.86, 0.6), emite=2.2)
NEGRO = material('negro', color=(0.004, 0.008, 0.012))
AGUA_N = material('agua-negra', color=(0.01, 0.02, 0.03), rug=0.1)
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
BRILLO_HONDO = material('brillo-hondo', color=(0.06, 0.42, 0.18), emite=1.0)
AURORA = [material(f'brillo-aurora-{i}', color=c, emite=1.0, alfa=0.5) for i, c in enumerate([(0.16, 0.9, 0.5), (0.2, 0.7, 0.8), (0.5, 0.3, 0.8)])]
def tex_tablas (nombre, pintura):
    """Tablas de caseta pintadas: hiladas horizontales con la junta oscura, la
    pintura gastada que deja ver la madera gris y churretes de óxido de los clavos.
    (Antes eran cajas de un color liso y, jugando, parecían de juguete.)"""
    h, w = 256, 256
    madera = np.array((0.36, 0.3, 0.24), np.float32) * (0.85 + 0.25 * nube(h, w, 30, 3))[..., None]
    capa = np.array(pintura, np.float32) * (0.9 + 0.15 * nube(h, w, 12, 12))[..., None]
    gastado = np.clip((nube(h, w, 18, 10) - 0.62) / 0.12, 0, 1)[..., None]
    a = capa * (1 - gastado) + madera * gastado
    for f in range(0, h, 32):                                            # las juntas, una tabla cada 32 px
        a[f:f + 3] *= 0.35
        a[f + 3:f + 5] *= 1.12
        for c in (40, 168):                                              # los clavos y su churrete
            a[f + 8:f + 11, c:c + 3] *= 0.3
            a[f + 11:f + 30, c:c + 2] = a[f + 11:f + 30, c:c + 2] * 0.7 + 0.3 * np.array((0.32, 0.14, 0.06), np.float32)
    return guardar(nombre, np.clip(a, 0, 1), 85)

CASETAS = [material(f'caseta-{i}', tex_tablas(f'tablas-{i}', c), rug=0.9)
           for i, c in enumerate([(0.55, 0.12, 0.08), (0.12, 0.3, 0.55), (0.62, 0.5, 0.12), (0.14, 0.4, 0.22)])]
PUERTA = material('puerta-caseta', color=(0.07, 0.05, 0.04), rug=0.9)
LONA = material('lona-tienda', color=(0.6, 0.2, 0.04), rug=0.9)
CHAPA = [material(f'chapa-{i}', color=c, rug=0.5) for i, c in enumerate([(0.5, 0.04, 0.03), (0.02, 0.06, 0.2), (0.25, 0.25, 0.27)])]
CRISTAL = material('cristal-oscuro', color=(0.02, 0.03, 0.05), rug=0.2)
BRASA = material('brillo-brasa', color=(1.0, 0.42, 0.08), emite=3.0)
VENTANA = material('brillo-ventana', color=(1.0, 0.7, 0.3), emite=2.0)
HIERRO = material('hierro', color=(0.03, 0.03, 0.04), rug=0.5)
MAT_ROJO = material('brillo-matrioska-roja', color=(0.8, 0.06, 0.04), emite=0.45)
MAT_ORO = material('brillo-matrioska-oro', color=(1.0, 0.72, 0.12), emite=0.45)
MAT_CARA = material('brillo-matrioska-cara', color=(1.0, 0.84, 0.7), emite=0.5)
MAT_VERDE = material('brillo-matrioska-verde', color=(0.1, 0.5, 0.15), emite=0.4)
HIELO_LUZ = material('brillo-hielo-escultura', color=(0.35, 0.78, 1.0), emite=1.3)
HIELO_LILA = material('brillo-hielo-cupula', color=(0.62, 0.45, 1.0), emite=1.4)
BANDERA = [material(f'brillo-bandera-{i}', color=c, emite=0.5) for i, c in enumerate([(0.95, 0.95, 0.95), (0.02, 0.2, 0.7), (0.85, 0.05, 0.05)])]
ABETO = [material(f'abeto-{i}', color=c, rug=1.0) for i, c in enumerate([(0.02, 0.06, 0.05), (0.03, 0.08, 0.06)])]
TRONCO = material('tronco', color=(0.05, 0.04, 0.04))
ORO = material('brillo-oro', color=(1.0, 0.8, 0.5), emite=1.2)
PLATA = material('plata-cupula', color=(0.46, 0.5, 0.58), rug=0.4)
MONTE_L = material('monte-lejos', color=(0.1, 0.14, 0.24), rug=1.0)
TORRES = [material('t-noche-0', tex_vidrio('nv-0', (0.06, 0.09, 0.18))), material('t-noche-1', tex_oficina('nv-of-0', (0.2, 0.22, 0.28), (0.05, 0.08, 0.14))),
          material('t-noche-2', tex_oficina('nv-of-1', (0.26, 0.24, 0.26), (0.06, 0.08, 0.12)))]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.36, 0.44, 0.66)), (0.08, (0.2, 0.3, 0.56)), (0.3, (0.07, 0.12, 0.34)), (1.0, (0.02, 0.03, 0.14))],
    (SOL[0], SOL[2]), 0.5, (0.1, 0.12, 0.2), ((0.34, 0.4, 0.56), (0.12, 0.16, 0.3)), cuanta_nube=0.14), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. EL HIELO, EL BOQUETE Y LO QUE SALE DE ÉL
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-90, 90), (-300, 96))
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
suelo('GP', HIELO, -ORILLA, PX0, -1500.0, 1500.0, 0.0, 24.0)
suelo('GP', HIELO, PX1, ORILLA, -1500.0, 1500.0, 0.0, 24.0)
suelo('GP', HIELO, PX0, PX1, PZ1, 1500.0, 0.0, 24.0)
suelo('GP', HIELO, PX0, -ZANJA, Z_PIE, Z_BOCA, 0.0, 24.0)
suelo('GP', HIELO, ZANJA, PX1, Z_PIE, Z_BOCA, 0.0, 24.0)
suelo('GP', HIELO, PX0, PX1, -1500.0, Z_PIE, 0.0, 24.0)
Z_TUNEL = Z_PIE - 12.0
cara('P', HIELO, [P(-ZANJA, Z_BOCA, 0.0), P(ZANJA, Z_BOCA, 0.0), P(ZANJA, Z_PIE, -HONDO), P(-ZANJA, Z_PIE, -HONDO)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=ARRIBA)   # la losa de hielo vencida
cara('EP', AGUA_N, [P(-ZANJA, Z_PIE, -HONDO + 0.05), P(ZANJA, Z_PIE, -HONDO + 0.05), P(ZANJA, Z_TUNEL, -HONDO + 0.05), P(-ZANJA, Z_TUNEL, -HONDO + 0.05)], hacia=ARRIBA)
for s in (-1, 1):                                                                    # el canto del hielo roto, con su grosor azul
    cara('P', HIELO, [P(s * ZANJA, Z_BOCA, 0.0), P(s * ZANJA, Z_PIE, -HONDO), P(s * ZANJA, Z_TUNEL, -HONDO), P(s * ZANJA, Z_TUNEL, 0.0)], hacia=V((-s, 0, 0)), baldosa=6.0)
cara('EP', NEGRO, [P(-ZANJA, Z_TUNEL + 0.05, -HONDO), P(ZANJA, Z_TUNEL + 0.05, -HONDO), P(ZANJA, Z_TUNEL + 0.05, 0.0), P(-ZANJA, Z_TUNEL + 0.05, 0.0)], hacia=V((0, -1, 0)))
for x, y, r in ((-4.6, 1.0, 0.5), (-1.8, 2.2, 0.38), (1.2, 1.2, 0.6), (4.2, 2.4, 0.42), (0.2, 0.6, 0.3), (6.2, 0.9, 0.36)):
    cara('EP', BRILLO_HONDO if r > 0.4 else VERDE, [P(x + r * math.cos(a_), Z_TUNEL + 0.08, -HONDO + y + r * 0.8 * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 9, endpoint=False)], hacia=V((0, -1, 0)))
def bloques_hielo (x0, x1, z0, z1, cuantos, alto=(0.8, 2.6), grupo='P'):
    """Hielo levantado y amontonado: losas gruesas, cada una a su aire."""
    for _ in range(cuantos):
        t = random.uniform(*alto)
        bloque(grupo, HIELO, en(random.uniform(x0, x1), random.uniform(z0, z1), -0.2, random.uniform(0, 3.1), (random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5))),
               (random.uniform(1.4, 3.2), random.uniform(1.0, 2.2), t), baldosa=5.0, mella=0.12)
for s in (-1, 1):                                                                    # el hielo roto a los lados del boquete y detrás
    bloques_hielo(min(s * (ZANJA + 0.8), s * (ZANJA + 4.5)), max(s * (ZANJA + 0.8), s * (ZANJA + 4.5)), Z_TUNEL, Z_BOCA - 1.0, 9)
bloques_hielo(-11.0, 11.0, Z_TUNEL - 5.0, Z_TUNEL - 0.6, 14, (1.2, 3.4))
for k in range(8):                                                                   # las raíces que suben por la losa
    x = -6.2 + k * 1.76 + random.uniform(-0.4, 0.4)
    z1 = random.uniform(Z_PIE + 3, Z_BOCA - 1.0)
    alto_en = lambda z: -HONDO * min(1.0, (Z_BOCA - z) / (Z_BOCA - Z_PIE))
    barra('EV', RESINA, P(x, Z_PIE - 0.2, -HONDO + 0.1), P(x + random.uniform(-0.8, 0.8), z1, alto_en(z1) + 0.05), random.uniform(0.2, 0.4))

# ==================================================================================
# 3. LO QUE HAY EN EL HIELO
# ==================================================================================
def caseta (x, z, grupo='EV'):
    """Una caseta de pescar: tablas pintadas, tejado a dos aguas cargado de nieve,
    la puerta y la ventana encendida mirando al campo, la estufa con su tubo y, a
    la puerta, el agujero en el hielo con su taburete, su cubo y la caña."""
    m = random.choice(CASETAS)
    hacia = -1 if x > 0 else 1                                           # el lado que mira al campo
    an, fo, al = random.uniform(1.9, 2.3), random.uniform(2.2, 2.7), random.uniform(1.9, 2.2)
    caja(grupo, m, x - an / 2, x + an / 2, z - fo / 2, z + fo / 2, 0.0, al, baldosa=2.0)
    tejado(grupo, BLANCO, x - an / 2 - 0.2, x + an / 2 + 0.2, z - fo / 2 - 0.25, z + fo / 2 + 0.25, al, 0.75, piñon=m)
    tubo_x = x - hacia * an * 0.25
    barra(grupo, HIERRO, P(tubo_x, z - fo * 0.2, al + 0.2), P(tubo_x, z - fo * 0.2, al + 1.35), 0.14)
    cubo(grupo, HIERRO, P(tubo_x, z - fo * 0.2, al + 1.4), (0.26, 0.26, 0.08))
    cara_x = x + hacia * (an / 2 + 0.03)
    luz = 'EP' if grupo == 'EV' else 'CP'
    if grupo != 'EV':                                                    # las de lejos: la ventana y basta
        cubo(luz, VENTANA, P(cara_x, z + 0.3, 1.3), (0.06, 0.6, 0.5))
        return
    cubo(grupo, PUERTA, P(cara_x, z - fo * 0.22, 0.85), (0.08, 0.7, 1.7))
    cubo(luz, VENTANA, P(cara_x, z + fo * 0.22, 1.3), (0.06, 0.55, 0.45))
    for dz in (-0.3, 0.3):                                               # el marco de la ventana
        cubo(grupo, PUERTA, P(cara_x, z + fo * 0.22 + dz, 1.3), (0.1, 0.06, 0.55))
    elipsoide(grupo, BLANCO, en(x - hacia * (an / 2 + 0.2), z + random.uniform(-0.6, 0.6), 0.0), (0.6, 1.3, 0.55))   # nieve contra la pared de atrás
    # El agujero de pescar: agua negra con su reborde de hielo picado.
    hx, hz = x + hacia * (an / 2 + 1.1), z + fo * 0.1
    cara(luz, AGUA_N, [P(hx + 0.32 * math.cos(t), hz + 0.32 * math.sin(t), 0.03) for t in np.linspace(0, 2 * math.pi, 10, endpoint=False)], hacia=ARRIBA)
    for t in np.linspace(0, 2 * math.pi, 7, endpoint=False):
        cubo(grupo, HIELO_B, P(hx + 0.45 * math.cos(t), hz + 0.45 * math.sin(t), 0.05), (0.18, 0.14, 0.1), t)
    cubo(grupo, PUERTA, P(hx - hacia * 0.1, hz + 0.75, 0.22), (0.35, 0.35, 0.05))                     # el taburete
    for sx in (-0.12, 0.12):
        barra(grupo, HIERRO, P(hx - hacia * 0.1 + sx, hz + 0.75, 0.0), P(hx - hacia * 0.1 + sx, hz + 0.75, 0.2), 0.04)
    torno(grupo, random.choice(CHAPA), en(hx + hacia * 0.5, hz + 0.55), [(0.13, 0.0), (0.16, 0.3)], lados=8, tapas=(True, False))   # el cubo
    barra(grupo, HIERRO, P(hx, hz - 0.1, 0.1), P(hx + hacia * 0.5, hz - 0.5, 0.75), 0.03)           # la caña, clavada
for x, z in CASETAS_CERCA:
    caseta(x, z)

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

def coche_helado (x, z, giro):
    """Un Lada que se atrevió a cruzar por el hielo: medio hundido, morro abajo,
    con la nieve en el techo y la carcasa de las ruedas asomando."""
    chapa = CHAPA[2]
    m4 = en(x, z, -0.25, giro, (0.08, -0.06))
    bloque('EV', chapa, m4 @ M.Translation(V((0, 0, 0.5))), (1.65, 4.1, 0.7), baldosa=2.0, mella=0.04)
    bloque('EV', chapa, m4 @ M.Translation(V((0, -0.3, 1.1))), (1.45, 2.0, 0.55), baldosa=2.0, mella=0.04)
    bloque('EV', CRISTAL, m4 @ M.Translation(V((0, -0.3, 1.12))), (1.48, 1.6, 0.42), baldosa=2.0, mella=0.0)
    elipsoide('EV', BLANCO, m4 @ M.Translation(V((0, -0.3, 1.4))), (0.7, 0.95, 0.12))
    elipsoide('EV', BLANCO, m4 @ M.Translation(V((0, 1.5, 0.9))), (0.75, 0.55, 0.12))
    for sx, sz in ((-0.85, 1.3), (0.85, 1.3), (-0.85, -1.3), (0.85, -1.3)):
        torno('EV', HIERRO, m4 @ M.Translation(V((sx, sz, 0.3))) @ M.Rotation(math.pi / 2, 4, 'Y'), [(0.3, -0.1), (0.3, 0.1)], lados=10)
    for t in np.linspace(0, 2 * math.pi, 9, endpoint=False):           # el hielo roto alrededor
        cubo('EV', HIELO_B, P(x + 2.3 * math.cos(t) * 0.6, z + 2.5 * math.sin(t), 0.05), (0.5, 0.35, 0.12), t)

def bidon (x, z):
    """Un bidón de los de calentarse, ardiendo: chapa oxidada y las brasas arriba.
    El humo lo pone el juego (`humos` en escenarios.js)."""
    torno('EV', OXIDO_T, en(x, z), [(0.3, 0.0), (0.3, 0.9), (0.28, 0.92)], lados=12, tapas=(False, False))
    cara('EP', BRASA, [P(x + 0.27 * math.cos(t), z + 0.27 * math.sin(t), 0.86) for t in np.linspace(0, 2 * math.pi, 10, endpoint=False)], hacia=ARRIBA)
    for t in (0.6, 2.4, 4.1):                                            # leña y palés al lado
        barra('EV', PUERTA, P(x + 0.65 * math.cos(t), z + 0.65 * math.sin(t), 0.06), P(x + 1.1 * math.cos(t + 0.3), z + 1.1 * math.sin(t + 0.3), 0.08), 0.1)
for x, z in BIDONES:
    bidon(x, z)
moto_nieve(-9.3, -17.0, 0.4)
moto_nieve(-10.1, -20.0, -0.2)
moto_nieve(9.4, -36.0, 2.6)
moto_nieve(9.0, -5.0, 3.4)
coche_helado(-10.2, -33.5, 0.25)
# La tienda de campaña de los que bajaron a pescar sin caseta, con su trineo.
tejado('EV', LONA, -10.6, -8.6, -57.5, -54.5, 0.0, 1.5, piñon=LONA)
cubo('EP', VENTANA, P(-8.58, -56.0, 0.45), (0.04, 0.5, 0.5))
for xx_, zz_ in ((9.0, -10.0), (-8.6, -27.5)):                           # trineos de carga con sus cajas
    for sx in (-0.35, 0.35):
        barra('EV', HIERRO, P(xx_ + sx, zz_ - 1.0, 0.05), P(xx_ + sx, zz_ + 1.0, 0.05), 0.06)
    cubo('EV', PUERTA, P(xx_, zz_, 0.18), (0.85, 2.0, 0.08))
    cubo('EV', random.choice(CHAPA), P(xx_, zz_ - 0.4, 0.45), (0.6, 0.7, 0.5))
    cubo('EV', HIERRO, P(xx_ + 0.05, zz_ + 0.45, 0.4), (0.5, 0.6, 0.4), 0.2)
for _ in range(60):
    x, z = random.uniform(-120.0, 120.0), random.uniform(-90.0, 400.0)
    if abs(x) > 24.0:
        caseta(x, z, 'T')
# La barcaza atrapada en el hielo, a la izquierda.
BX, BZ0, BZ1 = -22.0, -64.0, -22.0
prisma('P', OXIDO_T, [(BX - 4.0, BZ1), (BX + 4.0, BZ1), (BX + 4.4, BZ0 + 8.0), (BX, BZ0), (BX - 4.4, BZ0 + 8.0)], -0.6, 2.6, techo=NIEVE, baldosa=4.0)
caja('P', OXIDO_T, BX - 2.6, BX + 2.6, BZ1 - 8.0, BZ1 - 1.0, 2.6, 5.4, techo=NIEVE, baldosa=4.0)
barra('EV', HIERRO, P(BX, BZ1 - 4.5, 5.4), P(BX, BZ1 - 4.5, 8.4), 0.14)
cubo('EP', VENTANA, P(BX + 2.62, BZ1 - 4.5, 4.4), (0.06, 3.0, 0.7))
# El ruedo de la base alien: un cerco de bloques de hielo.
for i in range(18):
    a_ = 2 * math.pi * i / 18
    if abs(math.pi - a_) < 0.9:                                                      # abierto hacia el campo
        continue
    bloque('P', HIELO, en(BASE[0] + 5.3 * math.cos(a_), BASE[1] + 5.3 * math.sin(a_), -0.1, -a_ + random.uniform(-0.2, 0.2)), (0.9, 1.6, random.uniform(0.6, 1.3)), baldosa=5.0, mella=0.1)
for i in range(28):
    a0, a1 = 2 * math.pi * i / 28, 2 * math.pi * (i + 1) / 28
    cara('EP', VERDE, [P(BASE[0] + r * math.cos(a_), BASE[1] + r * math.sin(a_), 0.04) for r, a_ in ((4.5, a0), (4.5, a1), (4.3, a1), (4.3, a0))], hacia=ARRIBA)
def matrioska (x, z, alto=3.3):
    """La matrioska gigante de la feria del hielo: cuerpo rojo, delantal dorado
    con flores, pañuelo rojo y la cara mirando hacia la cámara y el campo."""
    k = alto / 3.3
    hx, hz = -math.copysign(0.45, x), 0.9                                   # hacia el campo y hacia la cámara
    n = math.hypot(hx, hz); hx, hz = hx / n, hz / n
    elipsoide('EP', MAT_ROJO, en(x, z, 1.25 * k), (1.05 * k, 1.05 * k, 1.3 * k), sub=2)
    elipsoide('EP', MAT_ORO, en(x + hx * 0.45 * k, z + hz * 0.45 * k, 1.0 * k), (0.75 * k, 0.75 * k, 0.95 * k), sub=2)
    for fx, fy, mat in ((0.0, 1.15, MAT_ROJO), (-0.28, 0.8, MAT_ROJO), (0.28, 0.8, MAT_ROJO), (0.0, 0.55, MAT_VERDE)):   # las flores del delantal
        px, pz = x + hx * 1.15 * k - hz * fx * k, z + hz * 1.15 * k + hx * fx * k
        elipsoide('EP', mat, en(px, pz, fy * k), (0.17 * k, 0.17 * k, 0.17 * k))
    yc = 2.75 * k                                                         # la cabeza, con el pañuelo
    elipsoide('EP', MAT_ROJO, en(x, z, yc), (0.66 * k, 0.66 * k, 0.66 * k), sub=2)
    elipsoide('EP', MAT_CARA, en(x + hx * 0.36 * k, z + hz * 0.36 * k, yc - 0.03 * k), (0.42 * k, 0.42 * k, 0.45 * k), sub=2)
    for lado in (-1, 1):
        ox, oz = -hz * lado * 0.15 * k, hx * lado * 0.15 * k
        elipsoide('EP', NEGRO, en(x + hx * 0.76 * k + ox, z + hz * 0.76 * k + oz, yc + 0.06 * k), (0.05 * k, 0.05 * k, 0.06 * k))           # los ojos
        elipsoide('EP', MAT_ROJO, en(x + hx * 0.72 * k + ox * 1.5, z + hz * 0.72 * k + oz * 1.5, yc - 0.14 * k), (0.08 * k, 0.08 * k, 0.07 * k))   # los coloretes
    elipsoide('EP', MAT_ROJO, en(x + hx * 0.78 * k, z + hz * 0.78 * k, yc - 0.24 * k), (0.07 * k, 0.05 * k, 0.03 * k))               # la boca
    cubo('EV', PUERTA, P(x, z, 0.06), (2.6 * k, 2.6 * k, 0.12))          # la peana de tablas
matrioska(*MATRIOSKA)

def escultura_hielo (x, z):
    """Una torre de iglesia rusa tallada en hielo y encendida por dentro: la peana,
    el cuerpo con sus ventanas, el tambor y la cúpula de cebolla."""
    bloque('EV', HIELO_LUZ, en(x, z, 0.0, 0.3), (2.6, 2.6, 0.6), baldosa=3.0, mella=0.06)
    torno('EP', HIELO_LUZ, en(x, z, 0.6), [(0.95, 0.0), (0.95, 1.9), (0.75, 2.05), (0.7, 2.6)], lados=8)
    for t in np.linspace(0, 2 * math.pi, 4, endpoint=False):           # las ventanas, oscuras
        cubo('EV', CRISTAL, P(x + 0.96 * math.cos(t + 0.39), z + 0.96 * math.sin(t + 0.39), 1.6), (0.18, 0.18, 0.7), t + 0.39)
    torno('EP', HIELO_LILA, en(x, z, 3.2), [(0.72, 0.0), (0.95, 0.35), (0.92, 0.75), (0.6, 1.15), (0.28, 1.5), (0.06, 1.85), (0.0, 1.95)], lados=12)
    barra('EP', HIELO_LUZ, P(x, z, 5.1), P(x, z, 5.9), 0.08)
    barra('EP', HIELO_LUZ, P(x - 0.25, z, 5.6), P(x + 0.25, z, 5.6), 0.07)
    for dx, dz in ((-1.9, 0.6), (0.4, 1.9)):                              # dos torrecillas más bajas
        torno('EP', HIELO_LUZ, en(x + dx, z + dz, 0.0), [(0.45, 0.0), (0.45, 1.3)], lados=6)
        torno('EP', HIELO_LILA, en(x + dx, z + dz, 1.3), [(0.38, 0.0), (0.48, 0.2), (0.3, 0.6), (0.0, 0.95)], lados=8)
escultura_hielo(*ESCULTURA)

def bandera (x, z):
    """Bandera rusa en su mástil; la tela sale hacia fuera del campo."""
    barra('EV', HIERRO, P(x, z, 0.0), P(x, z, 4.2), 0.07)
    s = math.copysign(1, x)
    for i, mat in enumerate(BANDERA):
        cubo('EP', mat, P(x + s * 0.72, z, 3.95 - i * 0.29), (1.3, 0.04, 0.29))
bandera(-9.0, -47.6)
bandera(9.2, -58.6)

# Los abetitos que marcan la carretera de hielo, a los dos lados de la franja.
def abetito (x, z):
    torno('EV', random.choice(ABETO), en(x, z, 0.0, random.uniform(0, 6.3)), [(0.04, 0.0), (0.38, 0.25), (0.22, 0.6), (0.3, 0.62), (0.12, 1.0), (0.17, 1.02), (0.0, 1.35)], lados=7, tapas=(False, False))
for zc in Z_CAMINO:
    for x in list(np.arange(-15.0, -8.5, 1.6)) + list(np.arange(8.6, 15.0, 1.6)):
        if math.hypot(x + 10.2, zc + 33.5) < 3.0 or math.hypot(x - 9.4, zc + 36.0) < 1.5 or math.hypot(x - BASE[0], zc - BASE[1]) < 6.2:
            continue
        abetito(float(x) + random.uniform(-0.2, 0.2), zc + (0.4 if zc > -36 else -0.4))
for _ in range(16):                                                                  # ventisqueros
    s = random.choice((-1, 1))
    x, z = s * random.uniform(10.0, 19.0), random.uniform(-60.0, 8.0)
    if (s > 0 and math.hypot(x - BASE[0], z - BASE[1]) < 7.0) or (s < 0 and x < BX + 6.0 and BZ0 - 2 < z < BZ1 + 2):
        continue
    elipsoide('EV', BLANCO, en(x, z, 0.0), (random.uniform(1.0, 2.0), random.uniform(1.0, 2.4), random.uniform(0.3, 0.6)))

comprobar_paso(('E', 'EP', 'P', 'EV'), z_lejos=-63.5)

# ==================================================================================
# 4. EL PUENTE DE BUGRINSKI
# ==================================================================================
# El tablero cruza el río de lado a lado; jugando se ven sus pilas, el canto encendido y el arranque del arco.
z0, z1 = ZP - 9.0, ZP + 9.0
x = -ORILLA - 60.0
while x < ORILLA + 60.0:
    x1 = min(ORILLA + 60.0, x + 60.0)
    g = 'P' if -70.0 < x < 60.0 else 'T'
    caja(g, HORMIGON, x + 0.2, x1 - 0.2, z0, z1, Y_TABLERO, Y_TABLERO + 2.0, baldosa=6.0)
    cara('EP' if g == 'P' else 'CP', LUZ_P, [P(x, z1 + 0.05, Y_TABLERO + 1.5), P(x1, z1 + 0.05, Y_TABLERO + 1.5), P(x1, z1 + 0.05, Y_TABLERO + 1.8), P(x, z1 + 0.05, Y_TABLERO + 1.8)], hacia=V((0, -1, 0)))
    x = x1
for px in (-310.0, -250.0, -190.0, 190.0, 250.0, 310.0):   # las pilas, en el hielo: las del arco en ±190 y las del viaducto
    g = 'T'
    caja(g, HORMIGON, px - 3.0, px + 3.0, ZP - 6.0, ZP + 6.0, -1.0, Y_TABLERO, baldosa=6.0)
    if g == 'P':
        bloques_hielo(px - 6.0, px + 6.0, ZP + 6.5, ZP + 10.0, 5, (0.8, 2.0))
# El arco rojo: entre -190 y 190, 70 m por encima del tablero.
LUZ_ARCO, FLECHA = 190.0, 70.0
arco_y = lambda x: Y_TABLERO + 2.0 + FLECHA * (1 - (x / LUZ_ARCO) ** 2)
xs = np.linspace(-LUZ_ARCO, LUZ_ARCO, 37)
for a, b in zip(xs, xs[1:]):
    for dz in (-7.0, 7.0):
        k = 1 - 0.75 * (1 - (((a + b) / 2) / LUZ_ARCO) ** 2)                         # los dos arcos se juntan arriba
        barra('CP' if abs((a + b) / 2) > 60.0 else 'EP', ROJO_P, P(float(a), ZP + dz * (1 - 0.75 * (1 - (a / LUZ_ARCO) ** 2)), arco_y(a)), P(float(b), ZP + dz * (1 - 0.75 * (1 - (b / LUZ_ARCO) ** 2)), arco_y(b)), 2.2)
for i, x in enumerate(xs[1:-1]):                                                     # las péndolas, cruzadas
    for dz in (-7.0, 7.0):
        barra('T', HIERRO, P(float(x), ZP + dz * (1 - 0.75 * (1 - (x / LUZ_ARCO) ** 2)), arco_y(x)), P(float(x) + (14.0 if i % 2 else -14.0), ZP + dz, Y_TABLERO + 2.0), 0.16)
print('PUENTE: tablero a', Y_TABLERO, 'm; arco hasta', Y_TABLERO + 2.0 + FLECHA)

# ==================================================================================
# 5. LAS ORILLAS, LA CIUDAD Y LA AURORA (solo en el vuelo)
# ==================================================================================
for s in (-1, 1):
    suelo('G', NIEVE, min(s * ORILLA, s * 1500.0), max(s * ORILLA, s * 1500.0), -1500.0, 1500.0, 2.0, 12.0)
    x = s * ORILLA
    for zz in np.arange(-1500.0, 1500.0, 60.0):                                      # el talud de la orilla
        caja('T', BLANCO, min(x, x + s * 4.0), max(x, x + s * 4.0), float(zz) + 0.3, float(zz) + 59.7, -0.5, 2.0, baldosa=8.0)
    for _ in range(170):
        pino('T', TRONCO, ABETO, s * random.uniform(ORILLA + 8.0, ORILLA + 90.0), random.uniform(-900.0, 900.0), random.uniform(1.6, 2.8), y=2.0)
OX, OZ = 1050.0, -520.0                                                              # la Ópera, tierra adentro
n_ed = 0
for gx in np.arange(ORILLA + 100.0, 1500.0, 50.0):                                   # la ciudad, en la orilla derecha
    for gz in np.arange(-1100.0, 1100.0, 44.0):
        if random.random() < 0.25:
            continue
        cx, cz = gx + 22 + random.uniform(-5, 5), gz + 22 + random.uniform(-5, 5)
        if math.hypot(cx - OX, cz - OZ) < 90.0:
            continue
        a = random.uniform(11.0, 16.0)
        caja('CP', random.choice(TORRES), cx - a, cx + a, cz - a, cz + a, 2.0, 2.0 + random.choice([30, 45, 54, 70, 85]), techo=AZOTEA, baldosa=17.0)
        n_ed += 1
for gx in np.arange(-1500.0, -ORILLA - 100.0, 50.0):                                 # y la izquierda, más baja
    for gz in np.arange(-1100.0, 1100.0, 44.0):
        if random.random() < 0.5:
            continue
        cx, cz = gx + 22, gz + 22
        a = random.uniform(11.0, 15.0)
        caja('CP', random.choice(TORRES), cx - a, cx + a, cz - a, cz + a, 2.0, 2.0 + random.choice([15, 18, 24]), techo=AZOTEA, baldosa=17.0)
        n_ed += 1
print('EDIFICIOS', n_ed)
# El Teatro de Ópera: el pórtico de columnas y la gran cúpula plateada, iluminada.
caja('T', BLANCO, OX - 50.0, OX + 50.0, OZ - 40.0, OZ + 40.0, 2.0, 24.0, techo=AZOTEA)
for k in range(12):
    barra('CP', ORO, P(OX - 51.0, OZ - 22.0 + k * 4.0, 2.0), P(OX - 51.0, OZ - 22.0 + k * 4.0, 22.0), 1.6)
caja('CP', ORO, OX - 50.4, OX - 50.0, OZ - 40.0, OZ + 40.0, 2.0, 24.0)             # la fachada, iluminada
torno('T', PLATA, en(OX, OZ, 24.0), [(34.0, 0.0), (34.0, 6.0), (31.0, 14.0), (23.0, 23.0), (11.0, 29.0), (0.0, 31.0)], lados=20, tapas=(False, False))
# (La aurora se probó con cortinas de caras y no valía: de lejos eran rectángulos, como edificios de cristal.)
for cx, cz, radio, alto in ((-1900.0, -1900.0, 900.0, 60.0), (1800.0, 2000.0, 900.0, 50.0)):
    monte('T', MONTE_L, cx, cz, radio, alto, y0=2.0, seg=16, anillos=4, pico=0.7)

cupula('CP', CIELO, 3300.0, 0.0, -80.0)

# ==================================================================================
# 6. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'P': ('luzS-pista', 'atlas', 'luzS'),
        'GP': ('luzG-hielo', 'planta', 'luzG'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-novosibirsk', ['P', 'GP', 'EV', 'EP']), ('lugar-novosibirsk-ciudad', ['G', 'T', 'CP'])],
    # Noche de luna sobre el hielo: luz azul, fría, y la nieve devolviéndola. Más
    # clara que la noche de Chongqing: aquí no hay farolas que pintar en el suelo.
    sol_hacia=SOL, sol_color=(0.72, 0.82, 1.0), sol_fuerza=3.2, sol_ancho=6.0, cielo_fuerza=0.2, cielo_altura=30, cielo_giro=150,
    escala=0.9, satura=0.9, no_alumbran=('CP',), suaves=('monte-lejos',), fundir=True)
