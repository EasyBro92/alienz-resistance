# Atenas: arriba, en la Acrópolis, con el Partenón al fondo (06/10/2026).
#   blender -b -P herramientas/blender/lugar_atenas.py              (entero)
#   blender -b -P herramientas/blender/lugar_atenas.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_atenas.py -- --reusar  (retocar la luz)
#
# Isidro: «ahora me quiero centrar en los mapas que no hemos tocado». Para Atenas
# eligió: se juega ARRIBA («hay muchas columnas en una zona alta»: la Acrópolis),
# los alienz SALEN DEL PARTENÓN, al ATARDECER y con llegada larga. Misma receta
# que los demás lugares de luz horneada (horneado.py).
#
# Cómo está puesto. Se mira al ESTE, con el sol poniéndose a la espalda: la
# fachada oeste del Partenón —las ocho columnas y el frontón— queda de frente y
# dorada, al fondo del campo.
#   · EL PARTENÓN VA A SU TAMAÑO (11/12: 31 m de frente y 14 de alto con el
#     frontón; de eje a eje de columna, 4,3 m). Fue a 0,7 para que cupiera entero
#     jugando, frontón incluido; en la auditoría del 11/12 Isidro pidió que cada
#     mapa sea «idéntico a la realidad»: jugando se ven la columnata y los
#     escalones, y entero en la llegada, como el resto de monumentos. Se
#     construye con las medidas de antes y `crecer` lo lleva a K_PARTENON desde
#     el canto del estilóbato (la cara no se mueve). Los alienz pasan por los
#     tres huecos del centro (x = 0 y ±4,3); los carriles de ±2,4 se apartan.
#   · Los alienz nacen DENTRO, sobre un pozo de resina verde donde estuvo la
#     estatua, cruzan el pórtico y la columnata y bajan los tres escalones
#     (`entrada`, `columnas` y `hueco` en el juego, con estos mismos números).
#   · A la DERECHA, la base alien sobre un círculo de mármol.
#
# REHECHA el 02/01/2027 con su PLANO REAL (datos/atenas.mjs → atenas.json y dos imágenes): el
# contorno de las murallas, los Propileos, Atenea Niké, el Erecteion (las Cariátides estaban a
# medio campo; ahora, a su sitio, al norte del templo), el Odeón de Herodes Ático, la estoa de
# Eumenes, el teatro de Dioniso, cinco mil casas de la ciudad, el Licabeto, el Himeto y el
# Pentélico donde están. El vuelo sale de Filopapo, que es de donde se hace la postal.
#   · `alturas` es el suelo de fuera de la muralla y `meseta` el de arriba, en metros desde el
#     del campo; `rejilla` hace una malla que acaba justo en la muralla, por dentro o por fuera.

import os, sys, math, random, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import vn, vn_np, mt, mata, pino_rico, cipres_rico, pasos, follaje_suelto
from plano_real import *
AQUI = os.path.dirname(os.path.abspath(__file__)); DATOS = json.load(open(os.path.join(AQUI, 'datos', 'atenas.json'), encoding='utf8'))

SOL = (0.36, 0.38, 0.9)                  # atardecer: bajo, a la espalda de los soldados y algo a su derecha
CENTRO = (-4.0, -62.0)                   # el centro de la meseta
ABAJO_Y = -72.0                          # la ciudad, setenta metros más abajo
iniciar('atenas', 1687, eje=CENTRO, encendidas=0.3, reflejo=(0.32, 0.18, 0.1))

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PENTELICO = 0xe9dfc9                     # el mármol del Pentélico: blanco tirando a miel

def tex_fuste ():
    """El fuste dórico: mármol con sus veinte estrías y las juntas de los tambores."""
    a = foto('cracked_concrete_wall', 256, PENTELICO, 0.55)
    u = np.linspace(0, 1, 256, endpoint=False, dtype=np.float32)[None, :, None]
    a *= 0.78 + 0.22 * np.abs(np.cos(np.pi * 20 * u)) ** 0.6
    for y in (84, 170):
        a[y:y + 2] *= 0.62
    a *= (0.92 + 0.16 * nube(256, 256, 5, 3))[..., None]
    return guardar('fuste', np.clip(a, 0, 1), 88)

def tex_friso ():
    """Un tramo del friso: el triglifo (tres barras) y la metopa, con su relieve gastado."""
    a = foto('marble_01', 256, PENTELICO, 0.4)[:128].copy()
    a[:, :96] *= 1.04
    for x0 in (26, 58):                                             # los dos canales del triglifo
        a[16:, x0:x0 + 10] *= np.array((0.5, 0.48, 0.46), np.float32)
        a[16:, x0 + 10:x0 + 12] *= 1.12
    a[16:, 0:5] *= 0.62; a[16:, 91:96] *= 0.62
    a[16:, 96:] *= 0.9                                              # la metopa, un dedo hundida
    a[16:20, 96:] *= 0.7
    bulto = nube(112, 160, 3, 4)
    a[16:, 96:] *= (0.86 + 0.3 * bulto)[..., None]                  # lo que queda de las figuras
    a[:12] *= 1.1; a[12:16] *= 0.6                                  # la tenia
    return guardar('friso', np.clip(a, 0, 1), 88)

def tex_roca (nombre, lado=512):
    """La roca de la meseta: caliza gris clara, pulida a trozos, con tierra en las hoyas."""
    roca = foto('rock_ground', lado, 0xc6bca8, 0.8)
    lisa = foto('cracked_concrete_wall', lado, 0xd6cdba, 0.6)
    tierra = foto('dry_ground_rocks', lado, 0xc6b494, 0.45)
    m1 = np.clip((nube(lado, lado, 7, 7) - 0.42) / 0.2, 0, 1)[..., None]
    m2 = np.clip((nube(lado, lado, 5, 5) - 0.7) / 0.12, 0, 1)[..., None] * 0.7
    a = roca * (1 - m1) + lisa * m1
    return guardar(nombre, np.clip(a * (1 - m2) + tierra * m2, 0, 1))

# --- la pista: una sola textura para la roca donde se juega ---------------------------------
PX0, PX1, PZ0, PZ1 = -9.2, 9.2, -60.9, 13.0
PW, PH_ = 512, 2048
def a_px (x, z):
    return int((x - PX0) / (PX1 - PX0) * PW), int((z - PZ0) / (PZ1 - PZ0) * PH_)

def tex_pista ():
    tejar = lambda t: np.tile(t, (PH_ // t.shape[0], PW // t.shape[1], 1))
    roca = tejar(foto('rock_ground', 128, 0xc6bca8, 0.8))
    lisa = tejar(foto('cracked_concrete_wall', 128, 0xd8cfbc, 0.6))
    tierra = tejar(foto('dry_ground_rocks', 128, 0xc8b696, 0.45))
    # La roca viva, pulida por donde pasa la gente, con tierra en las hoyas.
    m1 = np.clip((nube(PH_, PW, 40, 10) - 0.4) / 0.22, 0, 1)[..., None]
    m2 = np.clip((nube(PH_, PW, 26, 7) - 0.7) / 0.12, 0, 1)[..., None] * 0.7
    a = roca * (1 - m1) + lisa * m1
    a = a * (1 - m2) + tierra * m2
    a *= (0.95 + 0.1 * nube(PH_, PW, 18, 5))[..., None]
    xs = np.linspace(-1, 1, PW, dtype=np.float32)[None, :, None]
    a *= 1 + 0.1 * np.exp(-(xs / 0.45) ** 2)                        # el centro, más pisado y más claro
    # Las grietas de la caliza: rayas finas que van torciendo.
    for _ in range(90):
        c, f = random.uniform(0, PW), random.uniform(0, PH_)
        ang = random.uniform(0, 6.28)
        for _ in range(random.randint(30, 140)):
            ang += random.uniform(-0.35, 0.35)
            c += math.cos(ang); f += math.sin(ang)
            ci, fi = int(c), int(f)
            if 1 <= ci < PW - 1 and 1 <= fi < PH_ - 1:
                a[fi, ci] *= 0.6
                a[fi + 1, ci + 1] *= 1.08
    # Los rebajes tallados en la roca para las estelas y los pedestales que ya no están.
    for _ in range(26):
        x = random.choice((-1, 1)) * random.uniform(5.2, 8.6)
        z = random.uniform(PZ0 + 3, PZ1 - 3)
        (c0, f0), (c1, f1) = a_px(x - random.uniform(0.3, 0.8), z - random.uniform(0.3, 0.7)), a_px(x + random.uniform(0.3, 0.8), z + random.uniform(0.3, 0.7))
        a[f0:f1, c0:c1] *= 0.86
        a[f0:f0 + 2, c0:c1] *= 0.6; a[f0:f1, c0:c0 + 2] *= 0.6
        a[f1 - 1:f1, c0:c1] *= 1.12
    # Esquirlas de mármol: un punto claro con su sombra al lado.
    for _ in range(1100):
        c, f = random.randrange(2, PW - 4), random.randrange(2, PH_ - 4)
        s = random.choice((1, 1, 2))
        a[f + 1:f + 1 + s, c + 1:c + 2 + s] *= 0.68
        a[f:f + s, c:c + 1 + s] = a[f:f + s, c:c + 1 + s] * 0.35 + np.array((0.86, 0.83, 0.76), np.float32) * random.uniform(0.6, 0.75)
    # Por los bordes, del tono de la roca de alrededor: si no, se ve el rectángulo.
    orilla = np.clip((np.abs(xs[..., 0]) * 9.2 - 6.4 - 1.6 * nube(PH_, PW, 30, 5)) / 1.8, 0, 1)[..., None]; a *= 1 - orilla * 0.07 * np.array((0.9, 1.0, 1.15), np.float32)
    return guardar('pista', np.clip(a, 0, 1), 88)

def tex_bandera ():
    a = lienzo(180, 270, (0.93, 0.94, 0.96))
    azul = np.array((0.05, 0.28, 0.6), np.float32)
    for k in range(0, 9, 2):
        a[k * 20:(k + 1) * 20] = azul
    a[:100, :100] = azul
    a[40:60, :100] = (0.93, 0.94, 0.96); a[:100, 40:60] = (0.93, 0.94, 0.96)
    return guardar('bandera', a, 90)

PISTA = material('pista', tex_pista(), rug=1.0)
ROCA = material('roca', tex_roca('roca'), rug=1.0)
MESA = (-104.0, -244.0, 164.0, 306.0)
FUSTE = material('fuste', tex_fuste(), rug=0.7)
FRISO = material('friso', tex_friso(), rug=0.7)
MARMOL = material('marmol', guardar('marmol', foto('marble_01', 256, PENTELICO, 0.5)), rug=0.7)
MARMOL_V = material('marmol-viejo', guardar('marmol-viejo', foto('marble_01', 256, 0xd6ccb6, 0.6) * (0.86 + 0.28 * nube(256, 256, 5, 5))[..., None]), rug=0.8)
MARMOL_L = material('marmol-liso', guardar('marmol-liso', foto('cracked_concrete_wall', 256, 0xe3d9c4, 0.5)), rug=0.7)
def tex_muralla (n=1024):
    """Veintiocho metros de muralla: paños de distinta mano, chorreras, y mármoles viejos metidos entre los sillares."""
    a = np.tile(foto('yellow_stone_wall', 256, 0xb9a98c, 0.75), (2, 4, 1)); b = np.tile(foto('castle_wall_varriation', 256, 0xa99c86, 0.8), (2, 4, 1)); m = np.clip((nube(512, n, 3, 5) - 0.45) * 7, 0, 1)[..., None]; a = a * (1 - m) + b * m
    a *= (0.78 + 0.4 * nube(512, n, 3, 6))[..., None]; a *= (0.93 + 0.13 * nube(2, n, 1, 26)[0])[None, :, None]
    for _ in range(70): y, x = random.randrange(0, 31) * 16, random.randrange(0, 60) * 16; a[y + 1:y + 15, x + 1:x + random.choice((18, 26, 34))] *= random.choice((1.28, 1.2, 0.74))
    return guardar('muralla', np.clip(a, 0, 1), 84)
MURALLA = material('muralla', tex_muralla(), rug=0.95)
PENA = material('pena', de_polyhaven('rock_face_03', 512, 0xa39a8b, 0.9), rug=1.0)
TIERRA = material('tierra', de_polyhaven('dry_ground_rocks', 512, 0xb39d78, 0.7), rug=1.0)
BANDERA = material('bandera', tex_bandera(), rug=0.9)
RESINA = material('resina', color=(0.05, 0.07, 0.05), rug=0.5)
NEGRO = material('negro', color=(0.03, 0.03, 0.035))
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
HIERRO = material('hierro', color=(0.2, 0.2, 0.21), rug=0.6)
# OJO: los colores lisos van en LINEAL (0,34 lineal es un gris claro, no un verde
# oscuro): los primeros olivos salieron de color menta por darlos como si fueran sRGB.
OLIVOS = [material(f'olivo-{i}', color=c, rug=1.0) for i, c in enumerate([(0.12, 0.155, 0.085), (0.15, 0.18, 0.09), (0.095, 0.13, 0.07)])]
CIPRES = material('cipres', color=(0.025, 0.05, 0.03), rug=1.0)
TRONCO = material('tronco', color=(0.09, 0.065, 0.045))
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. EL PARTENÓN
# ==================================================================================
K_PARTENON = 1.43                        # de 0,7 a su tamaño (11/12)
m_partenon = marca()
PASO = 3.0                               # de eje a eje de columna (luego, ×K_PARTENON)
XS8 = [-10.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5]
XS6 = XS8[1:-1]
ZT = -62.0                               # el canto del estilóbato, hacia el campo
YS = 1.15                                # su altura: tres escalones de 0,38
ZC = ZT - 0.95                           # el eje de la columnata de delante
NF = 17                                  # columnas por costado
ZF = ZC - (NF - 1) * PASO                # el eje de la de atrás
ZP = ZC - 3.2                            # el pórtico: la segunda fila
R_COL, H_COL = 0.665, 7.3
Y_CAP = YS + H_COL                       # donde apoya el arquitrabe
H_ARQ, H_FRI, H_COR = 0.95, 0.95, 0.42
Y_FRI = Y_CAP + H_ARQ
Y_COR = Y_FRI + H_FRI
Y_ENT = Y_COR + H_COR                    # lo alto del entablamento
H_FRONTON = 2.65
MX = 11.35                               # media anchura del estilóbato
ZB = ZF - 0.95                           # su canto de atrás

def dorica (grupo, x, z, alto=H_COL, r=R_COL, y=YS, lados=14, rota=False):
    """Una columna dórica: sin basa, el fuste estriado que se estrecha, el equino y el ábaco.
    `rota`: solo el arranque, con el corte mellado."""
    k = r / 0.665
    giro = random.uniform(0, 0.3)
    if rota:
        torno(grupo, FUSTE, en(x, z, y, giro), [(r, 0.0), (r * (1 - 0.2 * alto / H_COL), alto)], lados=lados, tapas=(False, True), roto=0.12)
        return
    hs = alto - 0.5 * k
    torno(grupo, FUSTE, en(x, z, y, giro), [(r, 0.0), (r * 0.985, hs * 0.3), (r * 0.92, hs * 0.65), (r * 0.8, hs)], lados=lados, tapas=(False, False))
    torno(grupo, MARMOL_L, en(x, z, y + hs, giro), [(r * 0.8, 0.0), (r * 0.84, 0.05 * k), (r * 1.2, 0.2 * k), (r * 1.27, 0.26 * k)], lados=lados, tapas=(False, False), v_m=1.0)
    bloque(grupo, MARMOL_L, en(x, z, y + hs + 0.26 * k), (2.62 * r, 2.62 * r, 0.24 * k), mella=0.01)

def entablamento (grupo, x0, x1, z0, z1):
    """Arquitrabe, friso de triglifos y cornisa volada sobre un tramo de columnata."""
    viga(grupo, MARMOL, x0, x1, z0, z1, Y_CAP, Y_FRI, u_m=2.4)
    viga(grupo, FRISO, x0, x1, z0, z1, Y_FRI, Y_COR, u_m=PASO / 2, tapas=False)
    viga(grupo, MARMOL_L, x0 - 0.3, x1 + 0.3, z0 - 0.3, z1 + 0.3, Y_COR, Y_ENT, u_m=2.0)

def marco (grupo, mat, ext, inte, y, baldosa=2.4):
    """El suelo entre dos rectángulos, uno dentro de otro: la huella de un escalón."""
    (a0, a1, c0, c1), (b0, b1, d0, d1) = ext, inte
    rect(grupo, mat, a0, a1, d1, c1, y, baldosa)                    # delante
    rect(grupo, mat, a0, a1, c0, d0, y, baldosa)                    # detrás
    rect(grupo, mat, a0, b0, d0, d1, y, baldosa)                    # un costado
    rect(grupo, mat, b1, a1, d0, d1, y, baldosa)                    # y el otro

# --- los tres escalones y el suelo del templo -------------------------------------------------
# De cada escalón solo se hace lo que se ve: la contrahuella y la huella que asoma.
contorno = lambda k: (-MX - 0.55 * k, MX + 0.55 * k, ZB - 0.55 * k, ZT + 0.55 * k)
for k in (2, 1, 0):
    x0, x1, z0, z1 = contorno(k)
    y1 = YS - 0.3833 * k
    viga('P', MARMOL, x0, x1, z0, z1, y1 - 0.3833, y1, u_m=2.4, v_rep=0.16, tapas=False)
    if k:
        marco('P', MARMOL, (x0, x1, z0, z1), contorno(k - 1), y1)
# El suelo de arriba, en dos trozos: lo de delante va con la pista (más detalle de luz).
rect('P', MARMOL, -MX, MX, ZP - 3.0, ZT, YS, 2.4)
rect('E', MARMOL_V, -MX, MX, ZB, ZP - 3.0, YS, 2.4)

# --- la columnata de fuera ------------------------------------------------------------------
for x in XS8:
    dorica('P', x, ZC)
    dorica('E', x, ZF)
# El costado norte (la izquierda) está entero; el sur (la derecha) lo abrió la
# explosión de 1687 y sigue con el hueco en medio.
ROTO_SUR = range(6, 11)
for i in range(1, NF - 1):
    z = ZC - i * PASO
    cerca = 'P' if i <= 2 else 'E'
    dorica(cerca, -10.5, z)
    if i in ROTO_SUR:
        if i in (6, 10):
            dorica('E', 10.5, z, alto=random.uniform(1.4, 3.2), rota=True)
    else:
        dorica(cerca, 10.5, z)
entablamento('P', -MX + 0.1, MX - 0.1, ZC - 0.72, ZC + 0.72)                      # el frente
entablamento('E', -MX + 0.1, MX - 0.1, ZF - 0.72, ZF + 0.72)                      # el testero
entablamento('E', -10.5 - 0.72, -10.5 + 0.72, ZF + 0.72, ZC - 0.72)               # el costado norte
entablamento('E', 10.5 - 0.72, 10.5 + 0.72, ZC - 5 * PASO - 1.0, ZC - 0.72)       # el sur, a trozos
entablamento('E', 10.5 - 0.72, 10.5 + 0.72, ZF + 0.72, ZC - 11 * PASO + 1.0)

# --- el frontón: el triángulo entero, con el tímpano roto en medio ----------------------------
def frontón (grupo, z_cara, hacia_z, roto=True):
    alto_en = lambda x: Y_ENT + H_FRONTON * (1 - abs(x) / 11.0)
    zt = z_cara - 0.4 * hacia_z                                                  # el tímpano, remetido
    n = V((0, -hacia_z, 0))
    trozos = [[(-11.0, Y_ENT), (-1.4, Y_ENT), (-1.4, Y_ENT + 0.8), (-2.4, Y_ENT + 0.8), (-2.4, Y_ENT + 1.5), (-3.3, Y_ENT + 1.5), (-3.3, alto_en(-3.3))],
              [(11.0, Y_ENT), (2.2, Y_ENT), (2.2, Y_ENT + 1.1), (3.0, Y_ENT + 1.1), (3.0, alto_en(3.0))],
              [(-1.4, Y_ENT), (2.2, Y_ENT), (2.2, Y_ENT + 0.45), (-1.4, Y_ENT + 0.45)]] if roto else \
             [[(-11.0, Y_ENT), (-6.0, Y_ENT), (-6.0, alto_en(-6.0))], [(11.0, Y_ENT), (7.0, Y_ENT), (7.0, alto_en(7.0))]]
    for t in trozos:
        cara(grupo, MARMOL_V, [P(x, zt, y) for x, y in t], uvs=[(x / 2.4, y / 2.4) for x, y in t], hacia=n)
    if not roto:
        return
    # Las dos cornisas inclinadas: lo que dibuja el triángulo contra el cielo.
    z0, z1 = z_cara - 1.5 * hacia_z, z_cara + 0.3 * hacia_z
    for s in (-1, 1):
        a, b = (s * 11.65, Y_ENT), (0.0, Y_ENT + H_FRONTON + 0.12)
        g = 0.45
        largo = math.hypot(b[0] - a[0], b[1] - a[1])
        uv = [(0, 0), (largo / 2.0, 0), (largo / 2.0, 0.25), (0, 0.25)]
        for z, d in ((z1, hacia_z), (z0, -hacia_z)):                                # las dos caras
            cara(grupo, MARMOL_L, [P(a[0], z, a[1]), P(b[0], z, b[1]), P(b[0], z, b[1] + g), P(a[0], z, a[1] + g)], uvs=uv, hacia=V((0, -d, 0)))
        cara(grupo, MARMOL_L, [P(a[0], z0, a[1] + g), P(b[0], z0, b[1] + g), P(b[0], z1, b[1] + g), P(a[0], z1, a[1] + g)], uvs=uv, hacia=V((s * 0.25, 0, 1)))   # el lomo
        cara(grupo, MARMOL_L, [P(a[0], z0, a[1]), P(b[0], z0, b[1]), P(b[0], z1, b[1]), P(a[0], z1, a[1])], uvs=uv, hacia=V((-s * 0.25, 0, -1)))              # por debajo
        cara(grupo, MARMOL_L, [P(a[0], z0, a[1]), P(a[0], z1, a[1]), P(a[0], z1, a[1] + g), P(a[0], z0, a[1] + g)], hacia=V((s, 0, 0)), baldosa=2.0)           # el alero
frontón('P', ZC + 0.72, 1)
frontón('E', ZF - 0.72, -1, roto=False)                                          # del de atrás solo quedan las esquinas

# --- por dentro: los dos pórticos, los muros de la cella y el pozo -----------------------------
for x in XS6:
    dorica('P', x, ZP, alto=6.8, r=0.6)
    dorica('E', x, ZF + 3.2, alto=6.8, r=0.6)
viga('P', MARMOL, -8.3, 8.3, ZP - 0.6, ZP + 0.6, YS + 6.8, YS + 7.7, u_m=2.4)        # la viga del pórtico
viga('E', MARMOL, -8.3, 8.3, ZF + 2.6, ZF + 3.8, YS + 6.8, YS + 7.7, u_m=2.4)
Z_CELLA0, Z_CELLA1 = ZF + 6.4, ZP - 3.2                                           # de atrás a delante
def alto_muro (lado, z):
    """Lo que queda de cada muro: el norte casi entero; el sur, caído en medio."""
    t = (z - Z_CELLA0) / (Z_CELLA1 - Z_CELLA0)
    if lado < 0:
        return 7.5 - 1.2 * abs(math.sin(z * 0.37)) - 2.5 * sm(0.3, 0.5, t) * sm(0.75, 0.55, t)
    return 7.5 - 5.6 * sm(0.18, 0.36, t) * sm(0.86, 0.66, t) - 0.9 * abs(math.sin(z * 0.53))
for lado in (-1, 1):
    z = Z_CELLA0
    while z < Z_CELLA1 - 0.2:
        tramo = min(Z_CELLA1 - z, random.uniform(2.4, 3.6))
        h = alto_muro(lado, z + tramo / 2)
        caja('P' if z + tramo > ZP - 9 else 'E', MARMOL_V, lado * 7.45, lado * 8.35, z, z + tramo, YS, YS + h, baldosa=2.4)
        z += tramo
    # Lo que queda del muro de la puerta: dos machones. Lo demás se cayó hace siglos
    # (aquí, para que quepan los cinco carriles).
    caja('P', MARMOL_V, lado * 6.95, lado * 8.35, Z_CELLA1 - 0.9, Z_CELLA1, YS, YS + 7.5, baldosa=2.4)
caja('E', MARMOL_V, -8.35, 8.35, Z_CELLA0 - 0.9, Z_CELLA0, YS, YS + 7.2, baldosa=2.4)   # el muro del fondo
cara('EP', NEGRO, [P(-1.7, Z_CELLA0 + 0.02, YS), P(1.7, Z_CELLA0 + 0.02, YS), P(1.7, Z_CELLA0 + 0.02, YS + 5.4), P(-1.7, Z_CELLA0 + 0.02, YS + 5.4)], hacia=V((0, -1, 0)))
# El pozo: donde estuvo la Atenea de oro y marfil, una boca de resina con luz verde.
POZO = (0.0, -88.0)
torno('E', RESINA, en(POZO[0], POZO[1], YS), [(5.0, 0.0), (4.7, 0.55), (3.9, 0.8), (3.5, 0.35), (3.4, 0.02)], lados=22, tapas=(False, False))
cara('EP', VERDE, [P(POZO[0] + 3.4 * math.cos(a), POZO[1] + 3.4 * math.sin(a), YS + 0.05) for a in np.linspace(0, 2 * math.pi, 22, endpoint=False)], hacia=ARRIBA)
for i in range(9):                                                               # las raíces que salen de él
    a = random.uniform(0, 6.28)
    d = random.uniform(5.5, 9.0)
    x1, z1 = POZO[0] + d * math.cos(a), POZO[1] + d * math.sin(a)
    if abs(x1) < 7.0:
        barra('E', RESINA, P(POZO[0] + 4.6 * math.cos(a), POZO[1] + 4.6 * math.sin(a), YS + 0.25), P(x1, z1, YS + 0.05), 0.4)
for lado in (-1, 1):                                                             # y su resplandor al pie de los muros
    cara('EP', VERDE, [P(lado * 7.4, Z_CELLA1 - 1.0, YS + 0.25), P(lado * 7.4, Z_CELLA1 - 14, YS + 0.25), P(lado * 7.4, Z_CELLA1 - 14, YS + 0.5), P(lado * 7.4, Z_CELLA1 - 1.0, YS + 0.5)], hacia=V((-lado, 0, 0)))

crecer(m_partenon, (0.0, ZT), K_PARTENON)                                       # todo el templo, desde el canto del estilóbato
print('PARTENON', round(2 * MX * K_PARTENON, 1), 'm de frente,', round((ZT - ZB) * K_PARTENON, 1), 'de largo; el pozo en z =', round(ZT + (POZO[1] - ZT) * K_PARTENON, 1))

# ==================================================================================
# 3. LA PISTA Y LO QUE LA ACOMPAÑA
# ==================================================================================
config_suelo(-420, 420, -480, 480, (-104, 60), (-244, 84))
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

def olivo (grupo, x, z, tam=1.0, y=0.0):
    """Tronco corto y retorcido que se abre en dos, y la copa en varias masas plateadas."""
    a = random.uniform(0, 6.28)
    cruz = P(x + 0.18 * tam * math.cos(a), z + 0.18 * tam * math.sin(a), y + 1.3 * tam)
    barra(grupo, TRONCO, P(x, z, y - 0.3), cruz, 0.42 * tam)
    for k in range(5):
        b = a + 2 * math.pi * k / 5 + random.uniform(-0.3, 0.3)
        d = random.uniform(0.7, 1.25) * tam * (k > 0)
        px, pz, py = x + d * math.cos(b), z + d * math.sin(b), y + random.uniform(2.2, 2.9) * tam + (0.5 * tam if k == 0 else 0)
        if k in (1, 3):
            barra(grupo, TRONCO, cruz, P(px, pz, py - 0.3 * tam), 0.2 * tam)
        copa(grupo, OLIVOS[k % 3], px, pz, py, random.uniform(1.0, 1.35) * tam, random.uniform(0.75, 0.95) * tam)

# --- la base alien, a la derecha, sobre el pedestal redondo de la Atenea de bronce -------------
BASE = (13.2, -47.0)
circulo = [(BASE[0] + 5.3 * math.cos(2 * math.pi * i / 28), BASE[1] + 5.3 * math.sin(2 * math.pi * i / 28)) for i in range(28)]
cara('P', MARMOL, [P(x, z, 0.03) for x, z in circulo], hacia=ARRIBA, baldosa=2.4)
prisma('P', MARMOL_L, [(BASE[0] + 5.6 * math.cos(2 * math.pi * i / 28), BASE[1] + 5.6 * math.sin(2 * math.pi * i / 28)) for i in range(28)], -0.2, 0.02, baldosa=2.0)

# --- la bandera, a la derecha y cerca: la del mirador --------------------------------------------
FX, FZ = 10.4, -15.0
barra('EV', HIERRO, P(FX, FZ, 0.0), P(FX, FZ, 7.6), 0.12)
bloque('P', MARMOL_V, en(FX, FZ), (1.1, 1.1, 0.5))
for dz, d in ((0.0, 1), (0.02, -1)):
    cara('EV', BANDERA, [P(FX + 0.06, FZ + dz, 5.9), P(FX + 2.6, FZ + dz + 0.25, 5.8), P(FX + 2.6, FZ + dz + 0.25, 7.45), P(FX + 0.06, FZ + dz, 7.5)],
         uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=V((0, -d, 0)))

# --- las piezas sueltas: tambores, capiteles y sillares numerados, como los tienen hoy ----------
def tambor (grupo, x, z, r=0.6, largo=1.0, de_pie=True):
    if de_pie:
        torno(grupo, FUSTE, en(x, z, 0.0, random.uniform(0, 3)), [(r, 0.0), (r * 0.98, largo)], lados=14, roto=0.05)
    else:
        torno(grupo, FUSTE, en(x, z, r, random.uniform(0, 3), (math.pi / 2, 0.0)), [(r, -largo / 2), (r * 0.97, largo / 2)], lados=14, roto=0.05)
for i, z in enumerate(np.arange(-56.0, 9.0, 3.9)):
    for lado in (-1, 1):
        x = lado * random.uniform(8.4, 9.4)
        if (lado > 0 and abs(z - BASE[1]) < 6.5) or (lado > 0 and abs(z - FZ) < 1.6): continue
        tipo = (i * 2 + (lado > 0) * 3) % 6
        if tipo == 0: tambor('P', x, z, random.uniform(0.5, 0.62), random.uniform(0.7, 1.2))
        elif tipo == 1: tambor('P', x, z, 0.5, random.uniform(1.0, 1.5), de_pie=False)
        elif tipo == 2:
            bloque('P', MARMOL_V, en(x, z, 0.0, random.uniform(-0.3, 0.3)), (0.95, 1.25, 0.5))
            bloque('P', MARMOL_L, en(x + lado * 0.1, z + 0.1, 0.5, random.uniform(-0.5, 0.5)), (0.7, 0.9, 0.42))
        elif tipo == 3:
            torno('P', MARMOL_L, en(x, z, 0.0, random.uniform(0, 3)), [(0.5, 0.0), (0.52, 0.04), (0.74, 0.16), (0.78, 0.22)], lados=14, tapas=(True, False), v_m=1.0)
            bloque('P', MARMOL_L, en(x, z, 0.22), (1.6, 1.6, 0.2))                 # un capitel, del revés no: de pie
        elif tipo == 4: bloque('P', MARMOL_V, en(x, z, 0.0, random.uniform(-0.4, 0.4)), (1.0, 0.75, 0.62))
        else: mata('EV', x, z, 0.0, random.uniform(0.3, 0.5), [mt('mata-2'), mt('mata-1')])
# A la izquierda, un trozo de lo que guardan los restauradores: una cornisa con su gotera y dos tambores apilados.
for k, (x, z, g) in enumerate(((-11.4, -34.5, 0.1), (-11.9, -38.2, -0.15), (-12.6, -26.0, 0.3))):
    bloque('P', MARMOL_L, en(x, z, 0.0, g), (1.5, 2.3, 0.55)); bloque('P', MARMOL_V, en(x + 0.1, z, 0.55, g), (1.2, 2.0, 0.5)); bloque('P', MARMOL_L, en(x + 0.25, z + 0.05, 1.05, g + 0.05), (1.5, 1.9, 0.22))
for x, z, h in ((-11.0, -44.5, 1.1), (-12.6, -46.2, 0.9), (-10.9, -20.2, 1.0)):
    tambor('P', x, z, 0.78, h)
torno('P', FUSTE, en(-11.0, -44.5, 1.1, 0.6), [(0.77, 0.0), (0.75, 0.95)], lados=14, roto=0.05)
# Esquirlas por la pista: se pisan. Van con la luz en los vértices: en el mapa de luz
# cada una es menos de un píxel y salían como confeti negro.
for _ in range(46):
    bloque('EV', MARMOL_L, en(random.uniform(-7.2, 7.2), random.uniform(-58, 8), 0.0, random.uniform(0, 3), (random.uniform(-0.2, 0.2), random.uniform(-0.2, 0.2))),
           (random.uniform(0.12, 0.26), random.uniform(0.1, 0.22), random.uniform(0.06, 0.14)), mella=0.2)
comprobar_paso(('E', 'EP', 'P', 'EV'), salvo=('marmol-liso',), z_lejos=-60.0)     # el escalón de abajo, ya crecido, acaba en -60,4

# ==================================================================================
# 4. LA ROCA, con las alturas de verdad (y = 0 son 154 m sobre el mar)
# ==================================================================================
# El contorno de las murallas, del plano. TRUCO: la del suroeste va treinta metros más afuera que la
# de verdad, que pasa en diagonal por donde se juega (el campo mira al Partenón de frente, y ahí
# delante solo hay cincuenta metros de roca).
MURO = [(-85, 34), (-88, 8), (-92, -10), (-95, -26), (-101, -30), (-96, -58), (-94, -96), (-82, -104), (-82, -124), (-79, -142), (-64, -149), (-49, -164), (-44, -186), (-25, -199), (-17, -218), (-5, -227),
        (57, -241), (56, -200), (49, -130), (43, -81), (40, -66), (34, -30), (28, -2), (19, 22), (-4, 33), (-23, 38), (-32, 55), (-42, 52), (-42, 34), (-64, 34), (-65, 46), (-78, 54)]
MURO_ = [tuple(q) for a, b in zip(MURO, MURO[1:] + MURO[:1]) for q in trocea([a, b], 9.0)[:-1]]
def dentro_pts (X, Z, p):
    d = np.zeros(np.shape(X), bool)
    for (xi, zi), (xj, zj) in zip(p, p[1:] + p[:1]):
        if zi != zj: d ^= ((zi > Z) != (zj > Z)) & (X < (xj - xi) * (Z - zi) / (zj - zi) + xi)
    return d
liso = lambda v, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((v - a) / (b - a), 0, 1))
def al_muro (x, z):
    """El punto de la muralla más cercano."""
    m = (1e9, 0, 0)
    for (ax, az), (bx, bz) in zip(MURO_, MURO_[1:] + MURO_[:1]):
        t = max(0.0, min(1.0, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / max(1e-9, (bx - ax) ** 2 + (bz - az) ** 2))); px, pz = ax + (bx - ax) * t, az + (bz - az) * t
        m = min(m, (math.hypot(x - px, z - pz), px, pz))
    return m
# Los cerros: [x, z, altura, radio]. El Licabeto, con su segunda loma; Filopapo, de donde sale la cámara.
RADIO = {'Lykavitos': 400, 'Philopappos Hill': 300, 'Areopagus': 105, 'Λόφος Πνύκας': 260, 'Λόφος Στρέφη': 170, 'Αρδηττός': 230}
CERROS = [(x, z, h - 154.0 + (11 if n == 'Areopagus' else 0), RADIO[n]) for x, z, h, n in DATOS['cimas'] if n in RADIO] + [(-960.0, -2110.0, 62.0, 380), (-700.0, -1580.0, 20.0, 260)]
def llano (X, Z): return np.clip(-66.0 - 0.010 * Z + 0.025 * np.minimum(X, 0), -100.0, -40.0)
OD_C, OD_F, OD_Y = (42.7, 98.0), (-0.34, 0.941), -47.0                               # el Odeón: su centro, su fachada y su suelo
DI_C, DI_Y = (146.0, -165.0), -60.0                                                  # la orquesta del teatro de Dioniso
def alturas (X, Z):
    """Metros del suelo de fuera de la muralla: la falda de la roca, los cerros y el llano de la ciudad."""
    X, Z = np.asarray(X, float), np.asarray(Z, float); d = a_la_linea(X, Z, MURO + MURO[:1]); base = llano(X, Z)
    h = base + (-21.0 - base) * np.exp(-d / 58.0) + 6.0 * (vn_np(X / 46.0, Z / 46.0) - 0.5) * liso(d, 4, 70) + 2.0 * (vn_np(X / 15.0, Z / 15.0) - 0.5) * liso(d, 4, 30)
    for cx, cz, a, r in CERROS:
        t = np.hypot(X + 40 * (vn_np(X / 110.0, Z / 110.0) - 0.5) - cx, Z + 40 * (vn_np(X / 110.0 + 7, Z / 110.0) - 0.5) - cz) / r; g = np.clip(1 - t, 0, 1)
        c = base + (a - base) * (0.5 * g ** 1.15 + 0.5 * (0.5 - 0.5 * np.cos(math.pi * g))) * (1 + 0.16 * (vn_np(X / 60.0, Z / 60.0) - 0.5) * liso(t, 0.05, 0.3)); k = 4.0; h = np.maximum(h, c) + np.where(t < 1, k * np.log1p(np.exp(-np.abs(h - c) / k)) * g * 0.5, 0)
    u, v = X - OD_C[0], Z - OD_C[1]; r = np.hypot(u, v); frente = u * 0.941 + v * 0.34                       # frente > 0: hacia la escena
    obj = np.where(frente > -6, OD_Y - 0.4, OD_Y - 0.5 + np.clip((r - 11) * 0.55, 0, 16)); h = h + (obj - h) * liso(58 - r, 0, 14)
    r = np.hypot(X - DI_C[0], Z - DI_C[1]); al = np.where(X < DI_C[0] + 8, DI_Y - 0.5 + np.clip((r - 12) * 0.34, 0, 30), DI_Y - 0.5); return h + (al - h) * liso(82 - r, 0, 18)
def alto_en (x, z): return float(alturas(np.array([float(x)]), np.array([float(z)]))[0])
def meseta (X, Z):
    """La roca de arriba: llana donde se juega y delante del templo, y bajando ocho metros hacia los Propileos y dos hacia el norte."""
    X, Z = np.asarray(X, float), np.asarray(Z, float); q = liso(-X, 15, 36)
    return -0.05 - q * (8.6 * liso(Z, -42, 14) + 2.2 * liso(-X, 40, 90) * liso(-Z, 20, 70)) + q * 0.9 * (vn_np(X / 12.0, Z / 12.0) - 0.5) - 1.4 * liso(Z, 15, 30) * (1 - q)
def meseta_en (x, z): return float(meseta(np.array([float(x)]), np.array([float(z)]))[0])

def tex_ladera (nombre, trozo, lado=1.0):
    """El plano pintado con lo que le falta a un dibujo: grano de tierra seca, hierba agostada y manchas."""
    im = bpy.data.images.load(os.path.join(AQUI, 'datos', nombre)); im.colorspace_settings.name = 'Non-Color'; w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(h, w, 4)[::-1, :, :3].copy()
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); X, Z = trozo[0] + xx / w * trozo[2], trozo[1] + yy / h * trozo[3]
    for f_, m_, q in (('dry_ground_rocks', 9.0, 0.55), ('sparse_grass', 23.0, 0.45)):
        t = foto(f_, 256, None, 0.9); t = t / t.mean((0, 1)); px = (np.stack([Z, X]) / m_ * 256 * lado).astype(int) % 256; a *= 1 + (t[px[0], px[1]] - 1) * q
    a *= (0.82 + 0.36 * vn_np(X / 38.0, Z / 38.0) * 0.6 + 0.36 * vn_np(X / 9.0, Z / 9.0) * 0.4)[..., None]
    a *= np.array((1.05, 1.0, 0.87), np.float32)                                              # tierra de verano: tostada, no malva
    return guardar(nombre.split('.')[0], np.clip(a, 0, 1), 84)
LADERA, CIUDAD = material('ladera', tex_ladera('atenas-ladera.webp', DATOS['ladera']), rug=1.0), material('plano-atenas', tex_ladera('atenas-plano.webp', DATOS['plano'], 0.4), rug=1.0)
def uv_de (q): return lambda x, z: (min(0.9995, max(0.0005, (x - q[0]) / q[2])), min(0.9995, max(0.0005, 1 - (z - q[1]) / q[3])))
uv_lad, uv_ciu = uv_de(DATOS['ladera']), uv_de(DATOS['plano'])

# La meseta: una malla de cinco metros recortada por la muralla (lo que se sale, a su borde).
def rejilla (grupo, mat, xs, zs, dentro, alto, uv=None, baldosa=None, hueco=None):
    """Una malla de suelo que acaba en la muralla: `dentro` dice por qué lado. Los vértices del otro lado se llevan al canto."""
    XX, ZZ = np.meshgrid(np.array(xs, float), np.array(zs, float)); IN = dentro_pts(XX, ZZ, MURO_) == dentro; PX, PZ = XX.copy(), ZZ.copy()
    for i, j in np.argwhere(~IN):
        if any(IN[a, b] for a in range(max(0, i - 1), min(IN.shape[0], i + 2)) for b in range(max(0, j - 1), min(IN.shape[1], j + 2))): _, PX[i, j], PZ[i, j] = al_muro(XX[i, j], ZZ[i, j])
    HH = alto(PX, PZ)
    for i in range(len(zs) - 1):
        for j in range(len(xs) - 1):
            e = [(i + 1, j), (i + 1, j + 1), (i, j + 1), (i, j)]
            if not any(IN[q] for q in e) or (hueco and hueco(float(XX[i, j]) + 1, float(ZZ[i, j]) + 1)): continue
            pts = [P(float(PX[q]), float(PZ[q]), float(HH[q])) for q in e]
            if (pts[1] - pts[0]).cross(pts[2] - pts[0]).length + (pts[2] - pts[0]).cross(pts[3] - pts[0]).length < 0.05: continue
            for t in ((0, 1, 2), (0, 2, 3)):
                q = [pts[k] for k in t]
                if (q[1] - q[0]).cross(q[2] - q[0]).length > 0.02: cara(grupo, mat, q, uvs=[uv(p.x, -p.y) for p in q] if uv else None, hacia=ARRIBA, baldosa=baldosa)
def tex_meseta (W=1024, Hh=1920):
    """La roca de arriba entera: caliza pulida y viva a manchas, tierra con hierba seca en las hoyas y los paseos de hormigón claro por donde va la gente."""
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32); X, Z = MESA[0] + xx / W * MESA[2], MESA[1] + yy / Hh * MESA[3]; q = lambda n_, c, k, m: foto(n_, 256, c, k)[(Z / m * 256).astype(int) % 256, (X / m * 256).astype(int) % 256]
    m1 = np.clip((vn_np(X / 8.5, Z / 8.5) * 0.65 + vn_np(X / 3.1, Z / 3.1) * 0.35 - 0.42) / 0.2, 0, 1)[..., None]; m2 = np.clip((vn_np(X / 17.0 + 40, Z / 17.0) * 0.6 + vn_np(X / 5.0, Z / 5.0 + 9) * 0.4 - 0.6) / 0.1, 0, 1)[..., None] * 0.8
    a = q('rock_ground', 0xc0b6a3, 0.8, 7.3) * (1 - m1) + q('cracked_concrete_wall', 0xcfc6b4, 0.6, 9.1) * m1; a = a * (1 - m2) + (q('dry_ground_rocks', 0xb3a180, 0.5, 6.1) * 0.5 + q('sparse_grass', 0xa59a70, 0.6, 5.3) * 0.5) * m2
    d = a_la_linea(X, Z, [(-52, 6), (-44, -14), (-30, -34), (-24, -62), (-26, -128), (-14, -150), (-6, -200)]); d = np.minimum(d, a_la_linea(X, Z, [(-30, -34), (-50, -66), (-52, -118)])); p = np.clip((2.6 - d) * 2.0, 0, 1)[..., None]
    a = a * (1 - p) + np.array((0.74, 0.71, 0.66)) * (0.92 + 0.14 * vn_np(X / 2.0, Z / 2.0))[..., None] * p; a *= (1 - 0.3 * np.clip(1 - np.abs(d - 2.75) * 3.5, 0, 1))[..., None]; a *= (0.84 + 0.3 * vn_np(X / 34.0, Z / 34.0))[..., None]
    im = imagen_de(PISTA); w_, h_ = im.size; b = np.empty(w_ * h_ * 4, np.float32); im.pixels.foreach_get(b); b = b.reshape(h_, w_, 4)[..., :3]; tono = np.concatenate([b[:, :w_ // 12].reshape(-1, 3), b[:, -w_ // 12:].reshape(-1, 3)]).mean(0)
    k = np.exp(-np.hypot(np.maximum(0, np.abs(X) - 9.2), np.maximum(0, np.maximum(Z - 9.0, -62.0 - Z))) / 7.0)[..., None]; cerca_ = k[..., 0] > 0.5; a = a * (1 - k) + a / a[cerca_].mean(0) * tono * k
    return guardar('meseta', np.clip(a, 0, 1), 82)
MESETA_T = material('roca-meseta', tex_meseta(), rug=1.0)
rejilla('GP', MESETA_T, pasos((-105, -15, 6), (-15, 15, 7.5), (15, 60, 6)), pasos((-245, 13, 6), (13, 58, 5)), True, meseta, uv=uv_de(MESA))
# La muralla: sillares ocres sobre la peña, y la peña que se abre hasta la falda.
NM = len(MURO_); YM = [meseta_en(*q) for q in MURO_]; PIE_M = [-11.5 - 5.0 * vn(x / 30.0, z / 30.0) for x, z in MURO_]; gx_ = corrida(MURO_, 0.9)
franja('C', MURALLA, MURO_, [y + 1.0 for y in YM], MURO_, PIE_M, 'fuera', u_baldosa=28.0, v0=0.0, v1=0.98)
for x, z in ((57.5, -228), (57.0, -213), (56.6, -203), (56.2, -192), (55.2, -181), (54.0, -168), (52.4, -155), (50.8, -142), (49.0, -128), (46.4, -108)):  # los contrafuertes del lado sur
    s_ = 2.1; y_ = meseta_en(x - 3, z); prisma('C', MURALLA, [(x - 1.5, z + s_), (x + 2.6, z + s_), (x + 2.6, z - s_), (x - 1.5, z - s_)], -17.0, y_ - 1.5, techo=MURALLA, baldosa=28.0)
franja('E', MURALLA, gx_, [y - 0.1 for y in YM], gx_, [y + 1.0 for y in YM], 'dentro', u_baldosa=7.0, v0=1.55, v1=1.7)
franja('E', MURALLA, gx_, [y + 1.0 for y in YM], MURO_, [y + 1.0 for y in YM], ARRIBA, u_baldosa=7.0, v0=0.0, v1=0.12)
filas_, ys_ = [MURO_], [PIE_M]
for saca, baja in ((2.0, 0.3), (3.4, 0.72), (6.5, 1.25)):
    f_ = [(x + 2.6 * (vn(x / 9.0, z / 9.0 + baja * 5) - 0.5), z + 2.6 * (vn(x / 9.0 + 4, z / 9.0 + baja * 5) - 0.5)) for x, z in corrida(MURO_, -saca)]; filas_.append(f_)
    ys_.append([p + (alto_en(*q) - 1.5 - p) * min(1.0, baja) + (1.6 * (vn(q[0] / 7.0, q[1] / 7.0) - 0.5) if baja < 1 else -1.5) for p, q in zip(PIE_M, f_)])
for k in range(3): franja('C', PENA, filas_[k], ys_[k], filas_[k + 1], ys_[k + 1], 'fuera', u_baldosa=15.0, v0=0.45 * k, v1=0.45 * (k + 1))
print('ROCA', round(time.time() - H.E.t0, 1), 's')

# --- los Propileos, en su sitio: a la espalda y a la izquierda, ocho metros más abajo ------------
YP = -8.6
def jonica (x, z, y, alto, r): torno('E', FUSTE, en(x, z, y), [(r * 1.25, 0.0), (r * 1.25, 0.2), (r, 0.35), (r * 0.86, alto - 0.5), (r * 1.3, alto - 0.3), (r * 1.3, alto)], lados=10, tapas=(False, True))
caja('E', MARMOL_V, -63.0, -41.0, 8.0, 33.0, YP - 6, YP, techo=MARMOL_V, baldosa=2.4)
for z, h in ((9.3, 8.5), (31.2, 8.8)):
    for x in (-61.3, -57.7, -54.0, -49.6, -45.9, -42.4): dorica('E', x, z, alto=h, r=0.75, y=YP, lados=12)
    viga('E', MARMOL, -62.3, -41.4, z - 0.8, z + 0.8, YP + h, YP + h + 1.1, u_m=2.4); viga('E', FRISO, -62.3, -41.4, z - 0.8, z + 0.8, YP + h + 1.1, YP + h + 2.2, u_m=PASO / 2, tapas=False); viga('E', MARMOL_L, -62.7, -41.0, z - 1.2, z + 1.2, YP + h + 2.2, YP + h + 2.6, u_m=2.0)
for x in (-62.6, -41.3): caja('E', MARMOL_V, x - 0.5, x + 0.5, 10.4, 30.0, YP, YP + 9.2, baldosa=2.4)
caja('E', MARMOL_V, -62.0, -41.8, 16.2, 17.2, YP + 7.0, YP + 9.4, baldosa=2.4)            # el muro de las cinco puertas
for x in (-61.0, -56.2, -47.6, -42.8): caja('E', MARMOL_V, x - 1.1, x + 1.1, 16.2, 17.2, YP, YP + 7.0, baldosa=2.4)
for x in (-54.9, -49.0):
    for z in (21.0, 24.4, 27.8): jonica(x, z, YP, 9.0, 0.5)
caja('E', MARMOL_V, -79.6, -64.3, 27.2, 39.3, YP - 8, YP + 6.6, techo=MARMOL_V, baldosa=2.4)   # la Pinacoteca
caja('E', MARMOL_V, -39.8, -33.4, 27.6, 37.2, YP - 1, YP + 5.6, techo=MARMOL_V, baldosa=2.4)   # el ala sur
for z in (29.0, 32.0, 35.0):
    dorica('E', -63.6, z + 3.0, alto=5.6, r=0.45, y=YP, lados=10)
NGR = 15                                                                           # la escalinata, hasta la puerta Beulé
for k in range(NGR):
    z0, y = 33.0 + 2.4 * k, YP - 0.9 - 1.15 * k
    viga('E', MARMOL_V, -62.0, -42.5, z0, z0 + 2.45, y - 1.6, y, u_m=3.0)
for x in (-63.0, -41.6): cara('E', MURALLA, [P(x, 33.0, YP), P(x, 70.0, YP - 17), P(x, 70.0, YP - 30), P(x, 33.0, YP - 16)], hacia=V((x + 52, 0, 0)), baldosa=7.0); caja('E', MURALLA, x - 0.7, x + 0.7, 33.0, 34.0, YP - 12, YP + 0.4, baldosa=7.0)
for x0, x1, h in ((-65.0, -56.5, 7.5), (-56.5, -49.5, 6.0), (-49.5, -41.8, 7.5)): caja('E', MURALLA, x0, x1, 70.0, 75.6 if h > 7 else 71.6, -42.0, YP - 17 + h, techo=MARMOL_V, baldosa=7.0)
cara('EP', NEGRO, [P(-54.2, 71.63, YP - 17), P(-51.8, 71.63, YP - 17), P(-51.8, 71.63, YP - 13.2), P(-54.2, 71.63, YP - 13.2)], hacia=V((0, -1, 0)))
caja('E', MARMOL_V, -67.2, -62.2, 44.0, 49.4, -36.0, YP - 3.5, techo=MARMOL_L, baldosa=2.0)     # el pedestal de Agripa
# Atenea Niké, en la punta de su bastión.
q = local(-36.8, 48.8, -0.25); YN = meseta_en(-36.8, 48.8)
cajon('E', MARMOL, q, -2.9, 2.9, -4.4, 4.4, YN - 0.5, YN + 0.7); cajon('E', MARMOL_V, q, -2.1, 2.1, -2.3, 2.3, YN + 0.7, YN + 4.7); cajon('E', MARMOL_L, q, -2.9, 2.9, -4.4, 4.4, YN + 4.7, YN + 6.0)
for b in (-4.0, 4.0):
    for a in (-2.4, -0.8, 0.8, 2.4): p = q(a, b); torno('E', FUSTE, en(p.x, -p.y, YN + 0.7), [(0.3, 0.0), (0.26, 3.7), (0.38, 4.0)], lados=8, tapas=(False, True))

# --- el Erecteion, en su sitio: al norte del Partenón, con las Cariátides mirándolo --------------
q = local(-66.6, -101.5, -0.14); YE = meseta_en(-66, -98)
cajon('E', MARMOL_V, q, -5.8, 5.8, -11.5, 11.0, YE - 2, YE + 7.4, techo=MARMOL_V); cajon('E', MARMOL, q, -6.1, 6.1, -11.9, 11.4, YE + 7.4, YE + 8.6, techo=MARMOL_V)
for a in np.linspace(-5.0, 5.0, 6): p = q(a, -13.4); jonica(p.x, -p.y, YE, 7.2, 0.36)
cajon('E', MARMOL, q, -5.9, 5.9, -14.0, -11.5, YE + 7.2, YE + 8.5)
for a, b in [(-9.4, 4.2), (-9.4, 7.2), (-9.4, 10.2), (-9.4, 13.2), (-6.6, 13.2), (-6.6, 4.2)]: p = q(a, b); jonica(p.x, -p.y, YE - 2.2, 8.0, 0.42)
cajon('E', MARMOL, q, -10.1, -5.8, 3.4, 14.0, YE + 5.8, YE + 7.2); dos_aguas('E', MARMOL_V, q, -10.1, -5.8, 3.4, 14.0, YE + 7.2, 1.3)
cajon('E', MARMOL_L, q, 5.8, 9.6, 4.6, 10.6, YE - 1, YE + 1.8)                                # la tribuna
DONCELLA = [(0.25, 0.0), (0.21, 0.22), (0.2, 0.5), (0.255, 0.78), (0.2, 1.0), (0.245, 1.2), (0.265, 1.33), (0.1, 1.42), (0.135, 1.52), (0.125, 1.62), (0.21, 1.65), (0.25, 1.74)]
for a, b in [(9.1, 5.2), (9.1, 6.8), (9.1, 8.4), (9.1, 10.0), (7.6, 5.2), (7.6, 10.0)]:
    p = q(a, b); torno('E', MARMOL_L, en(p.x, -p.y, YE + 1.8, random.uniform(0, 3)), [(r * 1.35, y * 1.32) for r, y in DONCELLA], lados=10, tapas=(False, True), v_m=1.74)
cajon('E', MARMOL_L, q, 5.8, 9.9, 4.3, 10.9, YE + 4.1, YE + 5.0)
p = q(-4.0, 16.5); olivo('E' if False else 'EV', p.x, -p.y, 1.5, meseta_en(p.x, -p.y))         # el olivo de Atenea, a su puerta
for a, b in ((-42, -84), (-42, -112), (-30, -84), (-30, -112)):                               # los cimientos del templo viejo
    caja('E', MURALLA, a - 5.5, a + 5.5, b - 0.7, b + 0.7, -0.4, 0.55, techo=MARMOL_V, baldosa=4.0)
for x in (-48, -36, -24.6): caja('E', MURALLA, x - 0.7, x + 0.7, -112, -84, -0.4, 0.5, techo=MARMOL_V, baldosa=4.0)
# El templete redondo de Roma y Augusto, tras el Partenón, y el mirador con su bandera.
torno('E', MARMOL_V, en(0.2, -160.5, -0.1), [(4.3, 0.0), (4.3, 0.6)], lados=20)
MIR = (-8.0, -217.0)
prisma('E', MURALLA, [(MIR[0] + 6 * math.cos(2 * math.pi * i / 14), MIR[1] + 6 * math.sin(2 * math.pi * i / 14)) for i in range(14)], -1.0, 2.0, techo=MARMOL_V, baldosa=4.0)
barra('EV', HIERRO, P(MIR[0], MIR[1], 2.0), P(MIR[0], MIR[1], 15.0), 0.2)
for dz, d in ((0.0, 1), (0.03, -1)):
    cara('EV', BANDERA, [P(MIR[0] + 0.1, MIR[1] + dz, 11.0), P(MIR[0] + 5.8, MIR[1] + dz + 0.5, 10.8), P(MIR[0] + 5.8, MIR[1] + dz + 0.5, 14.6), P(MIR[0] + 0.1, MIR[1] + dz, 14.8)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=V((0, -d, 0)))
# Sillares en hileras por la meseta, como los tienen ordenados los restauradores.
for _ in range(170):
    x, z = random.uniform(-88, 44), random.uniform(-215, 20)
    if (abs(x) < 13 and z > -62) or (abs(x) < 20 and -139 < z < -60) or (-88 < x < -50 and -120 < z < -80) or (-52 < x < -20 and -116 < z < -80) or math.hypot(x - BASE[0], z - BASE[1]) < 7 or (x < -38 and z > 2): continue
    d, *_ = al_muro(x, z)
    if d < 8 or not dentro_de(MURO, x, z): continue
    y = meseta_en(x, z) - 0.1
    for k in range(random.randint(2, 6)): bloque('E', random.choice((MARMOL_V, MARMOL_L)), en(x + k * 1.3 - 3, z, y, random.uniform(-0.1, 0.1)), (1.05, random.uniform(0.7, 1.4), random.uniform(0.4, 0.8)))
caja('E', MARMOL_V, 24.0, 41.0, -226.0, -170.0, -1.0, 2.2, techo=ROCA, baldosa=3.0)            # el museo viejo, hundido en la roca

# ==================================================================================
# 5. LO QUE SOLO SE VE EN EL VUELO
# ==================================================================================
# --- las laderas y la ciudad, con su plano pintado encima ---------------------------------------
rejilla('G', LADERA, pasos((-420, -110, 15.5), (-110, 66, 8), (66, 420, 14.75)), pasos((-480, -250, 16.4), (-250, 84, 8), (84, 480, 14.7)), False, alturas, uv=uv_lad)
def lejos_rejilla (xs, zs, hueco):
    XX, ZZ = np.meshgrid(np.array(xs, float), np.array(zs, float)); HH = alturas(XX, ZZ)
    for i in range(len(zs) - 1):
        for j in range(len(xs) - 1):
            if hueco((xs[j] + xs[j + 1]) / 2, (zs[i] + zs[i + 1]) / 2): continue
            pts = [P(xs[b], zs[a], float(HH[a, b])) for a, b in ((i + 1, j), (i + 1, j + 1), (i, j + 1), (i, j))]; cara('T', CIUDAD, pts, uvs=[uv_ciu(p.x, -p.y) for p in pts], hacia=ARRIBA)
seve = lambda x, z, m=34.0: any((lambda u, v: (u[0] * v[0] + u[1] * v[1]) > math.cos(math.radians(m)) * math.hypot(*u) * math.hypot(*v))((x - a, z - b), (c - a, d - b)) for a, b, c, d in CAMARAS)
CAMARAS = [(340, 430, -5, -85), (175, 262, 0, -88), (22, 132, 0, -62), (-2, 43, 0, -40)]
lejos_rejilla(pasos((-1900, -420, 46), (-420, 420, 60), (420, 900, 60)), pasos((-2500, -480, 46), (-480, 480, 60), (480, 700, 55)), lambda x, z: (abs(x) < 420 and abs(z) < 480) or not (seve(x, z, 52.0) or math.hypot(x, z) < 900))

# --- el Odeón de Herodes Ático: la gradería en la falda y el muro de tres pisos de arcos ----------
pn = np.array((0.941, 0.34)); pf = np.array(OD_F)
def od (a, b): return (OD_C[0] + pf[0] * a + pn[0] * b, OD_C[1] + pf[1] * a + pn[1] * b)          # a: a lo largo de la escena; b: hacia ella
aro_od = lambda r: [od(r * math.cos(t), -r * math.sin(t)) for t in np.linspace(-0.12, math.pi + 0.12, 33)]
for j in range(13):
    r0, r1, y = 10.5 + 2.15 * j, 10.5 + 2.15 * (j + 1), OD_Y + 1.15 * j; A_, B_ = aro_od(r0), aro_od(r1)
    for (a, b), (c, d) in zip(zip(A_, A_[1:]), zip(B_, B_[1:])):
        cara('C', MARMOL_L, [P(*a, y), P(*b, y), P(*b, y + 1.15), P(*a, y + 1.15)], hacia=P(*OD_C) - P(*a), baldosa=2.4); cara('C', MARMOL_V, [P(*a, y + 1.15), P(*b, y + 1.15), P(*d, y + 1.15), P(*c, y + 1.15)], hacia=ARRIBA, baldosa=3.0)
B_ = aro_od(38.5)
for a, b in zip(B_, B_[1:]): cara('C', MURALLA, [P(*a, OD_Y - 6), P(*b, OD_Y - 6), P(*b, OD_Y + 17.6), P(*a, OD_Y + 17.6)], hacia=P(*a) - P(*OD_C), baldosa=7.0); cara('C', MURALLA, [P(*a, OD_Y + 14.9), P(*b, OD_Y + 14.9), P(*b, OD_Y + 17.6), P(*a, OD_Y + 17.6)], hacia=P(*OD_C) - P(*a), baldosa=7.0)
cara('C', MARMOL_V, [P(*od(r * math.cos(t), -r * math.sin(t)), OD_Y) for r in (10.5,) for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)], hacia=ARRIBA, baldosa=2.4)
PI_ = Pieles(1024, 1024, (0.62, 0.52, 0.40), k=46.0)
def sillar (n, an, al, pinta):
    t = foto('castle_wall_varriation', 256, 0xb99f78, 0.8); v, X, Y = PI_.celda(n, an, al, fondo=t); pinta(v, X, Y); return v
def arco_ (m, y0, arr, hondo=0.16):
    def f (v, X, Y):
        o = en_arco(X, Y, 0, y0, arr, m + 0.35); v[o] *= 1.14; o = en_arco(X, Y, 0, y0, arr, m); v[o] = np.array((hondo, hondo * 0.86, hondo * 0.7)) * (0.7 + 0.5 * (Y[o] - y0) / (arr + m - y0))[..., None]
        v[Y > Y.max() - 0.35] *= 1.15; v[(Y > Y.max() - 0.6) & (Y < Y.max() - 0.35)] *= 0.72
    return f
sillar('bajo', 6.0, 9.0, arco_(1.5, 0.0, 5.2)); sillar('medio', 6.0, 8.0, arco_(1.75, 1.0, 4.6)); sillar('alto', 6.0, 9.0, arco_(1.45, 1.0, 5.2)); sillar('liso', 6.0, 4.0, lambda v, X, Y: None); sillar('eumenes', 4.0, 6.5, arco_(1.55, 0.2, 3.9, 0.3))
ODEON = material('odeon', PI_.guardar('odeon'), rug=0.95)
NIV = [1, 2, 2, 3, 3, 3, 2, 3, 3, 3, 3, 2, 2, 1]; AL = [9.0, 17.0, 26.0]; LA = len(NIV) * 6.0
for k, n in enumerate(NIV):
    a0, a1 = -LA / 2 + 6 * k, -LA / 2 + 6 * (k + 1); fila = [('bajo', 9.0), ('medio', 8.0), ('alto', 9.0)][:n]
    for b, s in ((16.6, 1), (13.8, -1)): fachada('C', ODEON, PI_, od(a0, b), od(a1, b), fila, 6.0, V((pn[0] * s, -pn[1] * s, 0)), y0=OD_Y - 1.0)
    y = OD_Y - 1 + AL[n - 1]; cara('C', MURALLA, [P(*od(a0, 13.8), y), P(*od(a1, 13.8), y), P(*od(a1, 16.6), y), P(*od(a0, 16.6), y)], hacia=ARRIBA, baldosa=7.0)
    for a, m in ((a0, NIV[k - 1] if k else 0), (a1, NIV[k + 1] if k < len(NIV) - 1 else 0)):
        if m < n: y0 = OD_Y - 1 + (AL[m - 1] if m else -5); cara('C', MURALLA, [P(*od(a, 13.8), y0), P(*od(a, 16.6), y0), P(*od(a, 16.6), y), P(*od(a, 13.8), y)], hacia=P(*od(a + (1 if a == a1 else -1), 15)) - P(*od(a, 15)), baldosa=7.0)
# La estoa de Eumenes: el muro de arcos ciegos que sujeta la falda, del Odeón al teatro.
ea, eb = (64.0, 36.0), (112.0, -98.0); fu = V((0.941, -0.34, 0)); ye = min(alto_en(64 + 48 * t + 5, 36 - 134 * t) for t in np.linspace(0, 1, 9)) - 1.0
fachada('C', ODEON, PI_, ea, eb, [('eumenes', 7.5)], 4.0, fu, y0=ye + 1.0); en_ = lambda p, d: (p[0] - 0.941 * d, p[1] - 0.34 * d)
cara('C', MURALLA, [P(*ea, ye + 8.5), P(*eb, ye + 8.5), P(*en_(eb, 2.6), ye + 8.5), P(*en_(ea, 2.6), ye + 8.5)], hacia=ARRIBA, baldosa=7.0)
cara('C', MURALLA, [P(*en_(ea, 2.6), ye - 6), P(*en_(eb, 2.6), ye - 6), P(*en_(eb, 2.6), ye + 8.5), P(*en_(ea, 2.6), ye + 8.5)], hacia=-fu, baldosa=7.0)
for t in np.linspace(0.02, 0.98, 30): p = (ea[0] + 48 * t + 7.5, ea[1] - 134 * t + 2.7); bloque('T', MARMOL_V, en(*p, alto_en(*p) - 0.3, 0.35), (1.0, 1.0, random.uniform(0.6, 1.3)))
# El teatro de Dioniso: las primeras filas, de mármol; las de arriba, ya tierra.
aro_di = lambda r, a=1.62: [(DI_C[0] - r * math.cos(t), DI_C[1] + r * math.sin(t)) for t in np.linspace(-a, a, 27)]
for j in range(17):
    r0 = 12.0 + 2.2 * j; y = DI_Y + 0.75 * j + 0.2; A_, B_ = aro_di(r0), aro_di(r0 + 2.2); mat = MARMOL_V if j < 9 or j % 3 == 0 else TIERRA
    for i, ((a, b), (c, d)) in enumerate(zip(zip(A_, A_[1:]), zip(B_, B_[1:]))):
        if j > 8 and vn(i * 0.5, j * 0.5) < 0.42: continue
        cara('C', mat, [P(*a, y - 0.9), P(*b, y - 0.9), P(*b, y), P(*a, y)], hacia=P(*DI_C) - P(*a), baldosa=2.4); cara('C', mat, [P(*a, y), P(*b, y), P(*d, y), P(*c, y)], hacia=ARRIBA, baldosa=3.0)
cara('C', MARMOL_V, [P(DI_C[0] + 11.5 * math.cos(t), DI_C[1] + 11.5 * math.sin(t), DI_Y + 0.15) for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)], hacia=ARRIBA, baldosa=2.4)
for z in range(-190, -140, 7): caja('C', MARMOL_V, 160.0, 163.0, z, z + random.uniform(3, 6), DI_Y - 1, DI_Y + random.uniform(0.8, 2.6), baldosa=2.4)
# El Olimpieo: quince columnas de las ciento cuatro, en el llano de detrás.
for i, (x, z) in enumerate([(360 + 5.6 * a + 1.3 * b, -560 - 1.3 * a - 5.6 * b) for a in range(4) for b in range(4)][:13] + [(348, -622), (344, -638)]):
    y = alto_en(x, z); torno('T', FUSTE, en(x, z, y - 1), [(1.1, 0.0), (1.0, 9.0), (0.9, 16.0), (1.5, 18.0)], lados=8, tapas=(False, True))
print('MONUMENTOS', round(time.time() - H.E.t0, 1), 's')

# --- la ciudad, casa por casa -------------------------------------------------------------------
def tex_balcones (nombre, base, toldo):
    """Cuatro pisos de una polikatikía ateniense: balcones corridos, puertas en sombra y toldos."""
    n = 512; a = lienzo(n, n, base) * (0.9 + 0.2 * nube(n, n, 4, 4))[..., None]; rng = random.Random(nombre)
    for f in range(4):
        y = f * 128; a[y:y + 8] *= 1.08; a[y + 8:y + 92] *= 0.74                                # el techo del balcón y su sombra
        for c in range(4):
            x = c * 128; a[y + 26:y + 92, x + 20:x + 62] = np.array((0.24, 0.25, 0.26)) * rng.uniform(0.85, 1.4); a[y + 26:y + 92, x + 74:x + 112] = np.array(rng.choice(((0.42, 0.36, 0.28), (0.3, 0.36, 0.34), (0.5, 0.48, 0.44)))) * 0.85
            a[y + 10:y + 92, x:x + 5] = np.array(base) * 0.8
            if rng.random() < 0.42: a[y + 10:y + rng.randint(36, 60), x + 6:x + 124] = np.array(rng.choice(toldo)) * rng.uniform(0.85, 1.05)
        a[y + 88:y + 122] = np.array(base) * (1.05 if f % 2 else 0.97); a[y + 88:y + 91] *= 1.1; a[y + 122:y + 128] *= 0.55
    return guardar(nombre, np.clip(a, 0, 1), 84)
TOLDO = [(0.66, 0.54, 0.36), (0.66, 0.60, 0.48), (0.42, 0.48, 0.38), (0.56, 0.40, 0.30), (0.42, 0.46, 0.50)]
FACH = [material(f'f-balcon-{i}', tex_balcones(f'f-balcon-{i}', b, TOLDO)) for i, b in enumerate([(0.80, 0.76, 0.69), (0.74, 0.67, 0.57), (0.84, 0.81, 0.76), (0.70, 0.66, 0.61)])]
PLAKA = [material(f'f-plaka-{i}', tex_postigos(f'plaka-{i}', b, p)) for i, (b, p) in enumerate([((0.90, 0.80, 0.62), (0.40, 0.30, 0.22)), ((0.92, 0.88, 0.80), (0.25, 0.40, 0.42)), ((0.85, 0.66, 0.52), (0.30, 0.34, 0.28))])]
TEJA = material('teja-plaka', de_polyhaven('ceramic_roof_01', 512, 0xb87c5c, 0.7), rug=0.95)
AZOTEAS = [material(f'azotea-{i}', tex_azotea(c)) for i, c in enumerate([(0.70, 0.67, 0.61), (0.61, 0.57, 0.50), (0.75, 0.73, 0.69)])]
CAM3 = [P(a, b, 40) for a, b, *_ in CAMARAS]; n_ed = [0, 0]
cen = [(sum(q[0] for q in c['p']) / len(c['p']), sum(q[1] for q in c['p']) / len(c['p'])) for c in DATOS['casas']]; YC = alturas(np.array([c[0] for c in cen]), np.array([c[1] for c in cen]))
DM = a_la_linea(np.array([c[0] for c in cen]), np.array([c[1] for c in cen]), MURO + MURO[:1])
for c, (x, z), y, dm in zip(DATOS['casas'], cen, YC, DM):
    p = [tuple(q) for q in c['p']]; dist = min(math.hypot(x - a, z - b) for a, b, *_ in CAMARAS)
    if (dist > 900 and c['a'] < 110) or (dist > 1500 and c['a'] < 230) or dentro_de(MURO, x, z) or math.hypot(x - OD_C[0], z - OD_C[1]) < 62 or math.hypot(x - DI_C[0], z - DI_C[1]) < 84: continue
    plaka = dm < 330 and x < 40; n = c['n'] or (random.choice((2, 2, 3)) if plaka else random.choice((4, 5, 6, 6, 7)) if c['a'] > 130 else random.choice((2, 3, 4, 5))); alto = c['h'] or 3.1 * n + 0.8; alto = min(alto, 34.0)
    y0, y1 = float(y) - 5.0, float(y) + alto; mat = random.choice(PLAKA if plaka else FACH); u0 = random.randrange(4) / 4
    for a, b, f in lados_de(p):
        m = (P(*a, y1) + P(*b, y1)) / 2
        if all((k - m).dot(f) <= 0 for k in CAM3): continue                                      # a esa cara no la mira nadie
        l = math.hypot(b[0] - a[0], b[1] - a[1]); w = max(1, round(l / 3.3)) / 4; v1 = 1.0 if n > 3 else n / 4; v0 = v1 - (y1 - y0) / 12.4
        cara('T', mat, [P(*a, y0 + 3.5), P(*b, y0 + 3.5), P(*b, y1), P(*a, y1)], uvs=[(u0, v0), (u0 + w, v0), (u0 + w, v1), (u0, v1)], hacia=f)
    if plaka and len(p) < 8 and c['a'] < 420 and random.random() < 0.8: cubierta('T', TEJA, p, y1, c['a'], alero=0.3, pend=0.42); n_ed[1] += 1
    else:
        t_ = [P(*q, y1) for q in p]; az_ = random.choice(AZOTEAS)
        for tri in tessellate_polygon([t_]):
            q = [t_[i] for i in tri]
            if (q[1] - q[0]).cross(q[2] - q[0]).length > 0.05: cara('T', az_, q, hacia=ARRIBA, baldosa=9.0)
        if dist < 1100 and c['a'] > 120:                                                          # la caja de la escalera y los depósitos
            s_ = random.uniform(2.0, 3.0); caja('T', az_, x - s_, x + s_, z - s_, z + s_, y1, y1 + 2.7, baldosa=9.0)
        n_ed[0] += 1
print('CIUDAD', n_ed, round(time.time() - H.E.t0, 1), 's')

# --- los árboles: pinos, olivos y cipreses, en los bosques que tiene el plano ----------------------
V_PINO, V_OLIVO = [material(f'pino-g{i}', color=c, rug=1.0) for i, c in enumerate([(0.11, 0.16, 0.055), (0.15, 0.19, 0.07), (0.19, 0.22, 0.085)])], [material(f'olivo-g{i}', color=c, rug=1.0) for i, c in enumerate([(0.2, 0.235, 0.135), (0.26, 0.28, 0.175)])]
for m_ in V_PINO + V_OLIVO + [CIPRES]: H._es_hoja(m_, 0.5)
def planta (x, z, y, tam=1.0, cerca=False):
    r = random.random(); s = 2 if cerca else 1
    if r < 0.55:
        al = random.uniform(5.0, 8.0) * tam; barra('T', mt('tronco'), P(x, z, y - 1), P(x + random.uniform(-0.8, 0.8), z + random.uniform(-0.8, 0.8), y + al), 0.4 * tam)
        for k in range(3 if cerca else 2): a = random.random() * 6.28; d = 1.5 * tam * (k > 0); rr = random.uniform(2.4, 3.8) * tam; copa('T', random.choice(V_PINO), x + d * math.cos(a), z + d * math.sin(a), y + al + random.uniform(-0.4, 0.8) * tam, rr, rr * random.uniform(0.42, 0.6), sub=s, baila=0.16)
    elif r < 0.84: rr = random.uniform(1.7, 2.7) * tam; copa('T', random.choice(V_OLIVO), x, z, y + rr * 0.9, rr, rr * 0.85, sub=s, baila=0.18)
    else: cipres_rico('T', x, z, y - 0.3, random.uniform(7, 12) * tam, random.uniform(0.8, 1.2) * tam, [CIPRES], fino=cerca)
def delante (x, z, grados=12.5, hasta=190.0):
    """En la cuña de la primera imagen, cerca: un pino ahí tapa la Acrópolis."""
    a, b, c, d = CAMARAS[0]; u, v = (x - a, z - b), (c - a, d - b); l = math.hypot(*u); return l < hasta and (l < 14 or (u[0] * v[0] + u[1] * v[1]) / l / math.hypot(*v) > math.cos(math.radians(grados)))
sitios = [tuple(q) for q in DATOS['arboles']]
for p in DATOS['arboleda']:
    p = [tuple(q) for q in p]; x0, x1, z0, z1 = caja_de(p)
    for _ in range(int(min(2600, (x1 - x0) * (z1 - z0) / (62 if abs((x0 + x1) / 2) < 330 and -330 < (z0 + z1) / 2 < 200 else 190)))):
        x, z = random.uniform(x0, x1), random.uniform(z0, z1)
        if dentro_de(p, x, z) and vn(x / 24.0, z / 24.0) > 0.3: sitios.append((x, z))
buenos = [(x, z) for x, z in sitios if seve(x, z, 24.0) and not dentro_de(MURO, x, z) and al_muro(x, z)[0] > 7 and not delante(x, z) and math.hypot(x - OD_C[0], z - OD_C[1]) > 50 and (math.hypot(x - DI_C[0], z - DI_C[1]) > 62) and not (abs((x - 64) * 0.941 + (z - 36) * 0.34) < 12 and -100 < z < 40)]
random.shuffle(buenos); buenos.sort(key=lambda q: math.hypot(*q) > 520); buenos = buenos[:1500]; YB = alturas(np.array([q[0] for q in buenos]), np.array([q[1] for q in buenos]))
for (x, z), y in zip(buenos, YB):
    lj = math.hypot(x, z) > 620
    if random.random() < 0.36 and not lj: rr = random.uniform(0.9, 1.9); copa('T', random.choice(V_OLIVO), x, z, float(y) + rr * 0.35, rr * 1.25, rr * 0.8, sub=1, baila=0.2); continue
    planta(x, z, float(y), 1.5 if lj else 1.0, cerca=min(math.hypot(x - a, z - b) for a, b, *_ in CAMARAS[:2]) < 150)
a, b, c, d = CAMARAS[0]; rumbo0 = math.atan2(c - a, -(d - b))                                    # dos pinos que enmarcan la postal
for g, l, tam in ((-12.0, 46.0, 1.25), (-15.0, 58.0, 1.5), (12.5, 52.0, 1.1), (14.5, 40.0, 0.9)):
    x, z = a + l * math.sin(rumbo0 + math.radians(g)), b - l * math.cos(rumbo0 + math.radians(g)); pino_rico('T', x, z, alto_en(x, z), tam)
for _ in range(95):
    g, l = math.radians(random.uniform(-16, 16)), 15.0 + 62.0 * random.random() ** 1.35; x, z = a + l * math.sin(rumbo0 + g), b - l * math.cos(rumbo0 + g); y = alto_en(x, z)
    tope = 14.0 - 4.5 - l * math.tan(math.radians(6.5)) - y; rr = min(random.uniform(1.3, 2.6), tope * 0.55)                # que no suba de seis grados bajo el horizonte
    if rr > 0.6: follaje_suelto('T', random.choice(V_OLIVO + V_PINO[:1]), x, z, y + rr * 0.55, rr * 1.15, rr * 0.85, fino=2, n=22, largo=0.5)
for _ in range(60):
    g, l = math.radians(random.uniform(-15, 15)), random.uniform(30, 80); x, z = a + l * math.sin(rumbo0 + g), b - l * math.cos(rumbo0 + g); mata('T', x, z, alto_en(x, z), random.uniform(0.4, 1.0), [mt('mata-2'), mt('mata-1')], 1)
# San Jorge, arriba del Licabeto.
x, z, h_, _ = CERROS[0]; y = alto_en(x, z) - 1; CAL = mt('v-blanco'); caja('T', CAL, x - 8, x + 8, z - 5, z + 5, y - 3, y + 7); torno('T', CAL, en(x, z, y + 7), [(3.4, 0.0), (3.1, 2.2), (1.7, 3.6), (0.0, 4.2)], lados=10, tapas=(False, False)); caja('T', CAL, x + 11, x + 14, z - 2, z + 2, y - 3, y + 15)
print('ARBOLES', len(buenos), round(time.time() - H.E.t0, 1), 's')

# --- el Himeto, el Pentélico y la ciudad que ya no se distingue -------------------------------------
# Van a 0,42 de su distancia y de su tamaño: se ven igual, y el cielo puede quedarse cerca.
MONTES = [(x * K_, z * K_, 30 + (h - 184.0) * K_, K_ * max(1500.0, 3.4 * (h - 90))) for x, z, h, K_ in ((x, z, h, max(0.42, 3300.0 / math.hypot(x, z))) for x, z, h, _ in DATOS['cimas'] + [(-8250, -17700, 1109, ''), (-6300, -17000, 820, ''), (-10400, -18400, 760, ''), (5200, -8600, 930, ''), (3600, -5200, 720, '')] if math.hypot(x, z) > 4200)]
def sierras (X, Z):
    h = np.full(X.shape, -60.0); t_ = 1 - np.abs(2 * vn_np(X / 420.0, Z / 420.0) - 1); t2 = 1 - np.abs(2 * vn_np(X / 150.0, Z / 150.0) - 1)
    for cx, cz, a, r in MONTES: g = np.clip(1 - np.hypot(X - cx, Z - cz) / r, 0, 1); h = np.maximum(h, -60 + (a + 60) * (g * g * (3 - 2 * g)) ** 0.8 * (0.78 + 0.2 * t_ + 0.1 * t2))
    return h
def tex_sierra ():
    n = 512; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); m = np.clip((nube(n, n, 9, 9) * 0.6 + nube(n, n, 34, 34) * 0.4 - 0.3) * 1.9, 0, 0.8)[..., None]; g = (0.8 + 0.4 * nube(n, n, 60, 60))[..., None]
    return guardar('sierra', np.clip((np.array((0.56, 0.49, 0.42)) * (1 - m) + np.array((0.36, 0.37, 0.28)) * m) * g, 0, 1), 82)
def tex_ciudad_lejos ():
    im = bpy.data.images.load(os.path.join(AQUI, 'datos', 'atenas-plano.webp')); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(h, w, 4)[::-1, :, :3]
    u = lambda x, z: (int((z - DATOS['plano'][1]) / DATOS['plano'][3] * h), int((x - DATOS['plano'][0]) / DATOS['plano'][2] * w)); (f, c) = u(-820, -1180); t = a[f:f + 384, c:c + 384].copy(); m = np.minimum(np.arange(384), 383 - np.arange(384)) / 60.0; m = np.clip(np.minimum(m[:, None], m[None, :]), 0, 1)[..., None]
    return guardar('ciudad-lejos', np.clip(t * m + np.roll(t, (192, 192), (0, 1)) * (1 - m), 0, 1), 82)
SIERRA, CIUDAD_L = material('sierra', tex_sierra(), rug=1.0), material('ciudad-lejos', tex_ciudad_lejos(), rug=1.0)
an_ = np.radians(np.concatenate([np.arange(-78, 52, 1.35), [52.0]])); ra_ = np.concatenate([np.arange(1500, 2900, 200.0), np.arange(2900, 8900, 150.0)]); RR, AA = np.meshgrid(ra_, an_, indexing='ij'); SX, SZ = RR * np.sin(AA), -RR * np.cos(AA); SH = sierras(SX, SZ)
for i in range(len(ra_) - 1):
    for j in range(len(an_) - 1):
        e = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; pts = [P(float(SX[q]), float(SZ[q]), float(SH[q]) - (6 if RR[q] < 2700 else 0)) for q in e]
        cara('T', SIERRA if max(SH[q] for q in e) > -50 else CIUDAD_L, pts, hacia=ARRIBA, baldosa=480.0)

# --- el cielo de enfrente cuando el sol se pone a la espalda: la banda rosa sobre el azul -----------
def tex_cielo_este (W=2048, Hh=768):
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32); e = 1 - yy / (Hh - 1); u = xx / W; a = np.zeros((Hh, W, 3), np.float32)            # u = 0: al oeste · 1: al este, de frente
    par = [(0.0, (0.70, 0.66, 0.74)), (0.03, (0.80, 0.69, 0.72)), (0.08, (0.88, 0.71, 0.69)), (0.14, (0.80, 0.68, 0.72)), (0.22, (0.60, 0.61, 0.76)), (0.34, (0.42, 0.53, 0.76)), (0.6, (0.28, 0.43, 0.70)), (1.0, (0.18, 0.31, 0.58))]
    for k in range(3): a[..., k] = np.interp(e, [q[0] for q in par], [q[1][k] for q in par])
    o = np.clip(0.55 - u, 0, 1)[..., None] * np.exp(-e * 5)[..., None]; a += np.array((0.35, 0.08, -0.16)) * o * 1.3
    X, Y = u * 46, e * 30; t = vn_np(X * 0.35 + 3, Y * 1.4) * 0.5 + vn_np(X * 0.9, Y * 3.1) * 0.3 + vn_np(X * 2.4, Y * 6.0) * 0.2; banda = np.exp(-((e - 0.19) / 0.07) ** 2) * 0.9 + np.exp(-((e - 0.36) / 0.10) ** 2) * 0.7
    n = np.clip((t - 0.56) * 5.5, 0, 1) * np.clip(banda, 0, 1); luz = np.clip(0.5 + (t - vn_np(X * 0.35 + 3, Y * 1.4 + 0.35)) * 1.6, 0, 1)[..., None]
    col = np.array((0.99, 0.74, 0.60)) * luz + np.array((0.66, 0.54, 0.64)) * (1 - luz); a = a * (1 - n[..., None] * 0.8) + col * n[..., None] * 0.8
    return guardar('cielo', np.clip(a, 0, 1), 90)
CIELO = material('cielo', tex_cielo_este(), emite=1.0)
def boveda (radio, na=64, ne=12):
    """La cúpula del cielo con la imagen en espejo a un lado y a otro del eje: el doble de fina delante, y sin costura."""
    p = lambda i, j: (lambda az, el: P(radio * math.cos(el) * math.sin(az), -60.0 - radio * math.cos(el) * math.cos(az), radio * math.sin(el)))(2 * math.pi * i / na, math.radians(-5 + 95 * j / ne))
    u = lambda i: 0.0015 + 0.997 * abs(1 - (i / na) * 2); w = lambda j: max(0.0, (-5 + 95 * j / ne) / 90)
    for i in range(na):
        for j in range(ne): cara('CP', CIELO, [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)], uvs=[(u(i), w(j)), (u(i + 1), w(j)), (u(i + 1), w(j + 1)), (u(i), w(j + 1))])
boveda(9300.0)
print('SIERRAS', len(MONTES), round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 6. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'P': ('luzS-pista', 'atlas', 'luzS'),
        'E': ('luzE', 'atlas', 'luzE'),
        'GP': ('luzG-meseta', 'planta', 'luzG'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'C': ('luzC', 'atlas', 'luzC'),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-atenas', ['P', 'E', 'GP', 'EV', 'EP']), ('lugar-atenas-ciudad', ['C', 'G', 'T', 'CP'])],
    # El atardecer está en el COLOR del sol, no en su altura: muy naranja y fuerte, y el cielo flojo.
    sol_hacia=SOL, sol_color=(1.0, 0.60, 0.30), sol_fuerza=7.2, sol_ancho=4.0, cielo_fuerza=0.36, cielo_altura=6, cielo_giro=200,
    escala=0.6, satura=1.0, no_alumbran=('CP',), suaves=('sierra', 'plano-atenas', 'ladera', 'pena', 'ciudad-lejos'), fundir=True)
