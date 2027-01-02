# Salónica: el paseo de Nikis con la Torre Blanca al fondo (06/10/2026).
#   blender -b -P herramientas/blender/lugar_salonica.py              (entero)
#   blender -b -P herramientas/blender/lugar_salonica.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_salonica.py -- --reusar  (retocar la luz)
#
# Isidro eligió para Salónica «la más reconocible» (el paseo marítimo con la Torre
# Blanca), los alienz EN NAVE como siempre, DE DÍA y con llegada larga. Misma
# receta que los demás lugares de luz horneada (horneado.py).
#
# Cómo es de verdad: la avenida Nikis corre pegada al mar, del puerto (al
# noroeste) a la Torre Blanca (al sureste), sin barandilla: el paseo acaba en el
# agua. Del otro lado de la calzada, la pared de bloques de pisos con los cafés
# abajo. Aquí se juega en el PASEO mirando al sureste, hacia la torre:
#   · a la DERECHA el canto del muelle y el mar, con barcas amarradas y la goleta
#     de madera de los paseos por el golfo;
#   · a la IZQUIERDA la calzada de Nikis con sus coches (los taxis de Salónica son
#     azules con el techo blanco), la acera de las terrazas y los bloques;
#   · al FONDO, casi en el eje, la TORRE BLANCA en su jardín.
#   · LA TORRE VA A SU TAMAÑO (11/12: 34 m y 22,8 de diámetro; antes a 0,36).
#     Isidro: «hay mapas que no son muy fieles a la vida real… intenta que sea
#     idéntico a la realidad». Jugando se ve su pie y el arranque del cuerpo;
#     entera, con el adarve y el torreón, en la llegada. Algo a la izquierda del
#     eje: de verdad queda tierra adentro, con su explanada hasta el agua. La base
#     alien va a un lado, plantada en la bocacalle de la izquierda.
#   · Solo en el vuelo: la ciudad. REHECHA el 02/01/2027 con su PLANO REAL
#     (datos/salonica.mjs → salonica.json y salonica-plano.webp): cuatro mil casas,
#     el paseo nuevo con sus jardines y el Teatro Real, la costa que se curva hasta
#     Kalamariá, la Rotonda, la torre de la OTE, las murallas de la Ciudad Alta, los
#     pinares y el Jortiatis. `alturas` da los metros del suelo en cualquier punto.

import os, sys, math, random, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
import autos
from vida import vn, vn_np, mt, mata, pasos, follaje_suelto, cipres_rico
from plano_real import *
AQUI = os.path.dirname(os.path.abspath(__file__)); DATOS = json.load(open(os.path.join(AQUI, 'datos', 'salonica.json'), encoding='utf8'))

SOL = (0.62, 0.72, 0.5)                  # la tarde: del oeste, sobre el mar (a la derecha y algo a la espalda)
iniciar('salonica', 2310, eje=(0.0, -60.0), encendidas=0.0, reflejo=(0.07, 0.11, 0.2))

MUELLE = 8.6                             # el canto: de ahí a la derecha, el mar
MAR_Y = -1.7
BORD = -8.8                              # donde acaba el paseo y empieza el bordillo
CALLE0, CALLE1 = -9.2, -16.4             # la calzada de Nikis
FX = -19.6                               # la línea de fachadas
TORRE = (-6.0, -86.0)
ESC = 1.0                                # la torre, a su tamaño (era 0,36)
KT = ESC / 0.36                          # los detalles (almenas, adarve…) se escribieron a 0,36
BASE = (-12.8, -44.0)                    # la base alien, en la bocacalle
BOCA = (-55.0, -33.0)                    # esa bocacalle: de z a z. Por ella tuerce la avenida tierra adentro…
Z_FIN = BOCA[0]                          # …y de ahí en adelante, a la izquierda, ya es el jardín de la torre
Z_PUERTO = 520.0                         # hasta donde sigue el paseo a la espalda

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
def tex_mar ():
    """El golfo Termaico, azul algo verdoso y de UN tono: con degradado o con blancos, repetido se ve a lunares."""
    n = 256; a = lienzo(n, n, (0.13, 0.40, 0.55)) * (0.9 + 0.2 * nube(n, n, 5, 5))[..., None]
    a *= (0.97 + 0.06 * E.rng.random((n, n)).astype(np.float32))[..., None]
    return guardar('mar-salonica', np.clip(a, 0, 1), 86)

# --- la pista: el paseo de Nikis, entero en una textura ---------------------------------------
PX0, PX1, PZ0, PZ1 = BORD, MUELLE, -61.6, 12.4
PW, PH_ = 512, 2048
KX, KZ = PW / (PX1 - PX0), PH_ / (PZ1 - PZ0)             # píxeles por metro
def a_px (x, z):
    return int(round((x - PX0) * KX)), int(round((z - PZ0) * KZ))

def tex_pista ():
    """Losas claras a matajunta con cenefas de granito, el carril bici, el canto
    del muelle con sus argollas y lo que deja el uso: manchas, tapas de registro,
    juntas rotas y alguna quemadura de la guerra."""
    tejar = lambda t: np.tile(t, (PH_ // t.shape[0] + 1, PW // t.shape[1] + 1, 1))[:PH_, :PW].copy()
    clara = tejar(foto('concrete_floor_worn_001', 256, 0xcfc9bc, 0.5))
    otra = tejar(foto('pavement_02', 256, 0xc6bfb1, 0.45))
    m = np.clip((nube(PH_, PW, 30, 8) - 0.45) / 0.2, 0, 1)[..., None]
    a = clara * (1 - m) + otra * m
    # Losas de 1,2 × 0,6: la junta, y cada losa de su tono.
    lz, lx = 0.6 * KZ, 1.2 * KX
    fila, f = 0, 0.0
    while f < PH_:
        f0, f1 = int(f), int(min(PH_, f + lz))
        c = -(fila % 2) * lx / 2
        while c < PW:
            c0, c1 = int(max(0, c)), int(min(PW, c + lx))
            if c1 > c0:
                a[f0:f1, c0:c1] *= random.uniform(0.94, 1.05)
                a[f0:f1, c0:c0 + 1] *= 0.76
            c += lx
        a[f0:f0 + 1] *= 0.76
        fila += 1; f += lz
    a *= (0.95 + 0.1 * nube(PH_, PW, 16, 4))[..., None]
    # Las cenefas de granito, de lado a lado, cada 9,6 m.
    gran = tejar(foto('rock_tile_floor', 128, 0x8e8b87, 0.6))
    for z in np.arange(-57.6, 12.0, 9.6):
        (_, f0), (_, f1) = a_px(0, z - 0.25), a_px(0, z + 0.25)
        f0, f1 = max(0, f0), min(PH_, f1)
        a[f0:f1] = gran[f0:f1]
        a[f0:f0 + 1] *= 0.7; a[f1 - 1:f1] *= 0.7
    # El carril bici, pegado a la calzada: almagre con sus rayas.
    (c0, _), (c1, _) = a_px(-8.15, 0), a_px(-6.75, 0)
    rojo = np.array((0.67, 0.34, 0.26), np.float32)
    a[:, c0:c1] = a[:, c0:c1] * 0.3 + rojo * 0.7 * (0.88 + 0.24 * nube(PH_, c1 - c0, 70, 2))[..., None]
    for c in (c0, c1 - 2):
        a[:, c:c + 2] = (0.9, 0.9, 0.86)
    cm = (c0 + c1) // 2
    for f in range(0, PH_, int(3.0 * KZ)):
        a[f:f + int(1.2 * KZ), cm:cm + 1] = (0.88, 0.88, 0.84)
    def aro (c, f, r, color, grosor=1.0):
        y0, y1, x0, x1 = max(0, int(f - r - 3)), min(PH_, int(f + r + 4)), max(0, int(c - r - 3)), min(PW, int(c + r + 4))
        yy, xx = np.mgrid[y0:y1, x0:x1]
        a[y0:y1, x0:x1][np.abs(np.hypot(xx - c, yy - f) - r) < grosor] = color
    def linea (c0_, f0_, c1_, f1_, color):
        for t in np.linspace(0, 1, int(max(abs(c1_ - c0_), abs(f1_ - f0_))) * 2 + 2):
            ci, fi = int(round(c0_ + (c1_ - c0_) * t)), int(round(f0_ + (f1_ - f0_) * t))
            if 0 <= ci < PW and 0 <= fi < PH_:
                a[fi, ci] = color
    BL = (0.9, 0.9, 0.86)
    for z in np.arange(-52.0, 10.0, 14.0):                           # la bicicleta pintada
        c, f = a_px(-7.45, z)
        aro(c, f - 8, 5.5, BL); aro(c, f + 8, 5.5, BL)
        linea(c, f - 8, c + 1, f + 1, BL); linea(c + 1, f + 1, c, f + 8, BL); linea(c + 1, f + 1, c - 5, f - 1, BL); linea(c - 5, f - 1, c, f - 8, BL)
        linea(c - 4, f + 8, c + 4, f + 8, BL)
    # El canto del muelle: sillares de granito claro, y la canaleta por dentro.
    (c0, _) = a_px(7.75, 0)
    cop = tejar(foto('rock_tile_floor', 128, 0xa5a199, 0.5))
    a[:, c0:] = cop[:, c0:]
    a[:, c0:c0 + 2] *= 0.6
    for f in range(0, PH_, int(1.5 * KZ)):
        a[f:f + 1, c0:] *= 0.62
    (cd, _) = a_px(7.4, 0)
    a[:, cd:cd + 4] *= 0.5
    a[::4, cd:cd + 4] *= 1.6
    # Manchas de trabajo en una ventana pequeña: multiplicar por una mancha redonda y suave.
    def mancha (x, z, r, k, forma=1.0):
        c, f = a_px(x, z)
        rc, rf = int(r * KX * forma) + 2, int(r * KZ) + 2
        y0, y1, x0, x1 = max(0, f - rf), min(PH_, f + rf), max(0, c - rc), min(PW, c + rc)
        if y1 <= y0 or x1 <= x0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.hypot((xx - c) / (r * KX * forma), (yy - f) / (r * KZ))
        a[y0:y1, x0:x1] *= (1 - (1 - k) * np.clip(1 - d, 0, 1) ** 1.5)[..., None]
    # Lo mojado junto al canto, donde salpica.
    for z in np.arange(PZ0, PZ1, 2.2):
        mancha(7.6 + random.uniform(-0.5, 0.3), z + random.uniform(-1, 1), random.uniform(0.7, 1.5), random.uniform(0.82, 0.92), 0.8)
    for _ in range(26):                                              # aceite, óxido, lo que cae
        mancha(random.uniform(-6.3, 7.0), random.uniform(PZ0 + 1, PZ1 - 1), random.uniform(0.25, 0.9), random.uniform(0.72, 0.9), random.uniform(0.6, 1.6))
    # Las argollas de amarre del canto, con su chorrera de óxido.
    for z in np.arange(-56.0, 12.0, 9.5):
        c, f = a_px(8.2, z)
        aro(c, f, 4.5, (0.16, 0.13, 0.11), 1.3)
        mancha(8.2, z, 0.5, 0.78)
    # Tapas de registro de fundición.
    for x, z in ((5.4, -12.0), (-4.6, -30.5), (3.3, -49.0), (-1.8, 6.5)):
        c, f = a_px(x, z)
        yy, xx = np.mgrid[max(0, f - 14):min(PH_, f + 14), max(0, c - 14):min(PW, c + 14)]
        d = np.hypot((xx - c) / (0.3 * KX), (yy - f) / (0.3 * KZ))
        zona = a[max(0, f - 14):min(PH_, f + 14), max(0, c - 14):min(PW, c + 14)]
        zona[d < 1] = np.array((0.42, 0.41, 0.4), np.float32) * (0.88 + 0.24 * ((xx + yy) % 4 < 2))[d < 1][..., None]
        zona[np.abs(d - 1) < 0.16] = (0.26, 0.25, 0.25)
    # La guerra: tres quemaduras, con su ceniza y sus cascotes.
    for x, z, r in ((5.6, -23.0, 1.5), (-5.0, -40.5, 1.2), (3.6, -57.0, 1.7)):
        mancha(x, z, r * 1.5, 0.84, 1.1)
        mancha(x, z, r, 0.5, 1.0)
        mancha(x + 0.2, z - 0.1, r * 0.5, 0.6, 1.2)
        for _ in range(40):
            ang, d = random.uniform(0, 6.28), r * random.uniform(0.3, 1.7)
            c, f = a_px(x + d * math.cos(ang), z + d * math.sin(ang))
            if 1 < c < PW - 2 and 1 < f < PH_ - 2:
                a[f:f + 2, c:c + 2] = random.choice(((0.1, 0.1, 0.1), (0.62, 0.6, 0.56)))
    # Juntas rotas: grietas finas que van torciendo.
    for _ in range(46):
        c, f = random.uniform(0, PW), random.uniform(0, PH_)
        ang = random.uniform(0, 6.28)
        for _ in range(random.randint(20, 90)):
            ang += random.uniform(-0.4, 0.4)
            c += math.cos(ang); f += math.sin(ang)
            ci, fi = int(c), int(f)
            if 1 <= ci < PW - 1 and 1 <= fi < PH_ - 1:
                a[fi, ci] *= 0.62
    # Chicles y cagadas de gaviota.
    for _ in range(900):
        c, f = random.randrange(1, PW - 2), random.randrange(1, PH_ - 2)
        a[f:f + 2, c:c + 1] *= 0.7
    for _ in range(160):
        c, f = random.randrange(1, PW - 2), random.randrange(1, PH_ - 2)
        a[f:f + random.choice((1, 2)), c:c + random.choice((1, 2))] = (0.9, 0.9, 0.88)
    return guardar('pista', np.clip(a, 0, 1), 88)

def tex_losas ():
    """Las mismas losas en baldosa que repite (2,4 × 2,4 m), para el paseo fuera de la pista."""
    n = 256
    a = foto('concrete_floor_worn_001', n, 0xcfc9bc, 0.5) * 0.5 + foto('pavement_02', n, 0xc6bfb1, 0.45) * 0.5
    for i in range(4):
        f0 = i * 64
        desp = (i % 2) * 64
        for k in range(2):
            c0 = (desp + k * 128) % n
            ancho = min(128, n - c0)
            a[f0:f0 + 64, c0:c0 + ancho] *= random.uniform(0.95, 1.04)
            a[f0:f0 + 64, c0:c0 + 2] *= 0.76
        a[f0:f0 + 2] *= 0.76
    return guardar('losas', np.clip(a, 0, 1), 86)

def tex_torre ():
    """La piel de la Torre Blanca, que da la vuelta entera: mampostería clara con
    restos del enlucido que le dio el nombre, las ventanas subiendo en espiral
    (por dentro lleva una rampa), los mechinales y la puerta. u = 0,75 mira al
    campo."""
    W, Hh = 1024, 512
    piedra = np.tile(foto('old_stone_wall', 128, 0xcbc2ae, 0.55), (4, 8, 1))
    cal = np.tile(foto('plastered_stone_wall', 128, 0xdcd5c6, 0.3), (4, 8, 1))
    m = np.clip((nube(Hh, W, 7, 12) - 0.48) / 0.22, 0, 1)[..., None]
    a = piedra * (1 - m * 0.75) + cal * m * 0.75
    yy = np.linspace(0, 1, Hh, dtype=np.float32)[:, None, None]      # 0 arriba, 1 abajo
    a *= 1 - 0.2 * np.clip((yy - 0.78) / 0.22, 0, 1)                 # la humedad del pie
    a *= (0.93 + 0.12 * nube(2, W, 1, 90)[0])[None, :, None]         # chorreras
    fila = lambda h: int((1 - h) * Hh)                               # h: altura de 0 (pie) a 1 (arriba)
    for h in np.arange(0.12, 0.92, 0.115):                           # mechinales: hileras de agujeros de andamio
        f = fila(h)
        for c in range(random.randrange(0, 40), W, 46):
            a[f:f + 4, c:c + 4] *= 0.35
    def hueco (u, h0, h1, ancho, arco=False):
        c = int(u * W) % W
        f0, f1 = fila(h1), fila(h0)
        for dc in range(-ancho // 2 - 3, ancho // 2 + 4):
            cc = (c + dc) % W
            dentro = abs(dc) <= ancho // 2
            for f in range(f0 - 3, f1):
                if f < 0 or f >= Hh:
                    continue
                arriba = f - f0
                if arco and arriba < ancho // 2:                     # medio punto
                    fuera_arco = (dc / (ancho / 2)) ** 2 + ((ancho / 2 - arriba) / (ancho / 2)) ** 2 > 1
                    if fuera_arco:
                        continue
                if dentro and arriba >= 0:
                    a[f, cc] = np.array((0.1, 0.09, 0.08)) * (1 + 0.5 * (f1 - f) / max(1, f1 - f0))
                else:
                    a[f, cc] = np.clip(a[f, cc] * 1.14, 0, 1)        # el recerco de sillar
        a[f1:f1 + 3, [(c + dc) % W for dc in range(-ancho // 2 - 3, ancho // 2 + 4)]] *= 0.7
    for nivel, h in enumerate((0.28, 0.41, 0.54, 0.67, 0.8)):
        for k in range(5):
            hueco(0.75 + k / 5 + nivel * 0.07, h, h + 0.055, 14, arco=True)
    hueco(0.75, 0.0, 0.17, 38, arco=True)                            # la puerta
    f = fila(0.9)
    a[f:f + 5] = np.clip(a[f:f + 5] * 1.12, 0, 1); a[f + 5:f + 8] *= 0.66   # el cordón de arriba
    return guardar('torre', np.clip(a, 0, 1), 90)

def tex_matacan ():
    """El adarve volado: ménsulas con su arquillo entre cada dos, y encima el pretil."""
    a = foto('old_stone_wall', 128, 0xd3cab7, 0.5)[:64, :64].copy()
    yy, xx = np.mgrid[0:64, 0:64]
    arco = (((xx - 32) / 20.0) ** 2 + ((yy - 44) / 16.0) ** 2 < 1) & (yy <= 44) | ((np.abs(xx - 32) < 20) & (yy > 44))
    a[arco] *= 0.36
    a[30:, :6] *= 1.1; a[30:, 58:] *= 1.1
    a[24:28] *= 0.62; a[20:24] = np.clip(a[20:24] * 1.14, 0, 1)
    return guardar('matacan', np.clip(a, 0, 1), 88)

def tex_tiendas ():
    """Los bajos de Nikis: cuatro locales por baldosa (12 × 4 m), con su rótulo y su cristalera."""
    a = lienzo(128, 512, (0.78, 0.76, 0.72)) + ruido(128, 512, 0.04)[..., None]
    rotulos = [(0.12, 0.3, 0.5), (0.65, 0.12, 0.1), (0.1, 0.36, 0.26), (0.85, 0.6, 0.1), (0.2, 0.2, 0.22), (0.5, 0.2, 0.4)]
    for k in range(4):
        x0 = k * 128
        a[30:128, x0 + 8:x0 + 120] = np.array((0.09, 0.11, 0.13)) + np.linspace(0.14, 0.0, 98, dtype=np.float32)[:, None, None] * np.array((0.5, 0.7, 0.9))
        a[30:128, x0 + 62:x0 + 66] = (0.3, 0.3, 0.31)
        a[8:28, x0 + 6:x0 + 122] = random.choice(rotulos)
        for c in range(x0 + 16, x0 + 110, random.randint(9, 14)):       # las letras del rótulo, a bulto
            a[13:23, c:c + random.randint(4, 7)] = (0.93, 0.92, 0.88)
        a[118:128, x0:x0 + 128] *= 0.8
    return guardar('tiendas', np.clip(a, 0, 1), 86)

def tex_arcada ():
    """Los soportales de la plaza de Aristóteles: cuatro arcos por baldosa (12 × 6 m)."""
    a = lienzo(256, 512, (0.9, 0.84, 0.7)) + ruido(256, 512, 0.04)[..., None]
    yy, xx = np.mgrid[0:256, 0:512]
    for k in range(4):
        cx = k * 128 + 64
        arco = (((xx - cx) / 44.0) ** 2 + ((yy - 110) / 60.0) ** 2 < 1) & (yy <= 110) | ((np.abs(xx - cx) < 44) & (yy > 110))
        a[arco] = (np.linspace(0.34, 0.12, 256, dtype=np.float32)[:, None, None] * np.array((1.0, 0.9, 0.8)) * np.ones((1, 512, 1), np.float32))[arco]
        a[30:256, cx + 58:cx + 70] *= 0.93
    a[14:22] *= 0.7; a[:14] = np.clip(a[:14] * 1.06, 0, 1)
    return guardar('arcada', np.clip(a, 0, 1), 86)

def tex_bandera ():
    a = lienzo(180, 270, (0.93, 0.94, 0.96))
    azul = np.array((0.05, 0.28, 0.6), np.float32)
    for k in range(0, 9, 2):
        a[k * 20:(k + 1) * 20] = azul
    a[:100, :100] = azul
    a[40:60, :100] = (0.93, 0.94, 0.96); a[:100, 40:60] = (0.93, 0.94, 0.96)
    return guardar('bandera', a, 90)

PISTA = material('pista', tex_pista(), rug=0.9)
LOSAS = material('losas', tex_losas(), rug=0.9)
GRANITO = material('granito', de_polyhaven('rock_tile_floor', 512, 0x9a968f, 0.6), rug=0.85)
ADOQUIN = material('adoquin', de_polyhaven('cobblestone_floor_04', 512, 0xb0a99c, 0.6), rug=0.9)
TORRE_M = material('torre', tex_torre(), rug=0.95)
MATACAN = material('matacan', tex_matacan(), rug=0.95)
PIEDRA_T = material('piedra-torre', de_polyhaven('old_stone_wall', 512, 0xcfc6b2, 0.55), rug=0.95)
SILLAR = material('sillar', de_polyhaven('sandstone_blocks_08', 512, 0xb9b1a0, 0.6), rug=0.9)
CALZADA = material('calzada', tex_calzada(), rug=0.95)
ACERA = material('acera', de_polyhaven('pavement_02', 512, 0xb4ada2, 0.6), rug=0.9)
CESPED = material('cesped', de_polyhaven('leafy_grass', 512, 0x6f8a48, 0.6), rug=1.0)
MAR = material('mar', tex_mar(), rug=0.1)
AZOTEA = material('azotea', tex_azotea((0.62, 0.6, 0.57)))
TEJA = material('teja', de_polyhaven('ceramic_roof_01', 512, 0xb0603c, contraste=0.9), rug=0.9)
LADRILLO = material('ladrillo', de_polyhaven('red_brick', 512, 0xb58264, 0.7), rug=0.95)
MURALLA = material('muralla', de_polyhaven('castle_wall_varriation', 512, 0xb5a488, 0.8), rug=0.95)
TIENDAS = material('tiendas', tex_tiendas())
ARCADA = material('arcada', tex_arcada())
BANDERA = material('bandera', tex_bandera(), rug=0.9)
# OJO: los colores lisos van en LINEAL (0,2 lineal ya es un gris medio).
HIERRO = material('hierro', color=(0.03, 0.035, 0.035), rug=0.5)
FUNDICION = material('fundicion', color=(0.045, 0.06, 0.05), rug=0.6)                        # el verde oscuro de farolas y bancos
BLANCO = material('blanco', color=(0.8, 0.8, 0.77), rug=0.6)
HORMIGON = material('hormigon', color=(0.42, 0.41, 0.38), rug=0.9)
MADERA = material('madera', color=(0.2, 0.12, 0.06), rug=0.9)
MADERA_CLARA = material('madera-clara', color=(0.42, 0.28, 0.14), rug=0.9)
NARANJA = material('naranja', color=(0.85, 0.2, 0.02), rug=0.6)
NEGRO = material('negro', color=(0.01, 0.01, 0.012))
VIDRIO = material('vidrio', color=(0.02, 0.03, 0.04), rug=0.2)
GOMA = material('goma', color=(0.012, 0.012, 0.014), rug=0.9)
CARBON = material('carbon', color=(0.012, 0.011, 0.01), rug=0.95)
OXIDO = material('oxido', color=(0.1, 0.04, 0.02), rug=0.95)
BRASA = material('brillo-brasa', color=(1.0, 0.42, 0.08), emite=3.0)
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
CHAPAS = [material(f'chapa-{i}', color=c, rug=0.35) for i, c in enumerate([(0.75, 0.75, 0.74), (0.02, 0.02, 0.022), (0.3, 0.32, 0.35), (0.35, 0.03, 0.03), (0.03, 0.07, 0.25), (0.6, 0.58, 0.5)])]
TAXI = material('taxi', color=(0.02, 0.1, 0.42), rug=0.35)
BUS = material('bus', color=(0.03, 0.16, 0.45), rug=0.4)
BUS_BLANCO = material('bus-blanco', color=(0.8, 0.8, 0.78), rug=0.4)
PILOTO = material('piloto', color=(0.5, 0.02, 0.02), rug=0.4)
FARO = material('faro', color=(0.85, 0.82, 0.7), rug=0.3)
TOLDOS = [material(f'toldo-{i}', color=c, rug=0.9) for i, c in enumerate([(0.82, 0.8, 0.74), (0.75, 0.25, 0.04), (0.03, 0.2, 0.1), (0.05, 0.13, 0.36), (0.3, 0.03, 0.04), (0.8, 0.62, 0.2)])]
HOJAS = [material(f'hojas-{i}', color=c, rug=1.0) for i, c in enumerate([(0.10, 0.18, 0.05), (0.14, 0.23, 0.07), (0.18, 0.26, 0.09)])]
PINOS = [material(f'pino-{i}', color=c, rug=1.0) for i, c in enumerate([(0.075, 0.13, 0.045), (0.10, 0.155, 0.055)])]
CIPRES = material('cipres', color=(0.025, 0.05, 0.03), rug=1.0)
TRONCO = material('tronco', color=(0.1, 0.07, 0.05))
BARCAS = [material(f'barca-{i}', color=c, rug=0.6) for i, c in enumerate([(0.82, 0.82, 0.76), (0.03, 0.12, 0.4), (0.5, 0.05, 0.04), (0.02, 0.25, 0.22), (0.85, 0.62, 0.12)])]
CASCO_NEGRO = material('casco-negro', color=(0.02, 0.02, 0.022), rug=0.6)
CASCO_ROJO = material('casco-rojo', color=(0.3, 0.03, 0.025), rug=0.6)
OCRE = material('ocre', color=(0.7, 0.42, 0.06), rug=0.6)
VELA = material('vela', color=(0.75, 0.7, 0.58), rug=0.9)
CABO = material('cabo', color=(0.3, 0.26, 0.2), rug=0.9)
ACERO = material('acero', color=(0.6, 0.62, 0.65), rug=0.3)
BRONCE = material('bronce', color=(0.05, 0.08, 0.07), rug=0.5)
# Los bloques de Nikis: blancos, cremas y grises claros, todo balcones con toldo.
def tex_balcones (nombre, base, toldo):
    """Cuatro pisos de una polikatikía: balcones corridos, puertas en sombra y toldos."""
    n = 512; a = lienzo(n, n, base) * (0.9 + 0.2 * nube(n, n, 4, 4))[..., None]; rng = random.Random(nombre)
    for f in range(4):
        y = f * 128; a[y:y + 8] *= 1.08; a[y + 8:y + 92] *= 0.74                                # el techo del balcón y su sombra
        for c in range(4):
            x = c * 128; a[y + 26:y + 92, x + 20:x + 62] = np.array((0.26, 0.28, 0.30)) * rng.uniform(0.8, 1.4); a[y + 26:y + 92, x + 74:x + 112] = np.array(rng.choice(((0.44, 0.38, 0.30), (0.34, 0.40, 0.42), (0.55, 0.53, 0.49)))) * 0.9
            a[y + 10:y + 92, x:x + 5] = np.array(base) * 0.84
            if rng.random() < 0.42: a[y + 10:y + rng.randint(36, 60), x + 6:x + 124] = np.array(rng.choice(toldo)) * rng.uniform(0.85, 1.05)
        a[y + 88:y + 122] = np.array(base) * (1.05 if f % 2 else 0.97); a[y + 88:y + 91] *= 1.1; a[y + 122:y + 128] *= 0.55
    return guardar(nombre, np.clip(a, 0, 1), 84)
TOLDO_B = [(0.74, 0.66, 0.48), (0.74, 0.70, 0.60), (0.40, 0.50, 0.43), (0.66, 0.47, 0.36), (0.44, 0.53, 0.62)]
PISOS = [material(f'f-nikis-{i}', tex_balcones(f'nikis-{i}', c, TOLDO_B)) for i, c in enumerate(
    [(0.90, 0.88, 0.83), (0.86, 0.80, 0.69), (0.82, 0.81, 0.78), (0.88, 0.83, 0.74), (0.78, 0.72, 0.64)])]
AZOTEAS = [material(f'azotea-{i}', tex_azotea(c)) for i, c in enumerate([(0.74, 0.72, 0.67), (0.64, 0.60, 0.54), (0.80, 0.78, 0.74)])]
CASAS = [material(f'f-alta-{i}', tex_postigos(f'alta-{i}', b, p)) for i, (b, p) in enumerate(
    [((0.9, 0.82, 0.62), (0.34, 0.26, 0.2)), ((0.85, 0.66, 0.55), (0.3, 0.36, 0.4)), ((0.93, 0.9, 0.84), (0.25, 0.36, 0.5)), ((0.8, 0.74, 0.6), (0.4, 0.2, 0.16))])]
F_PLAZA = material('f-plaza', tex_crema('plaza', (0.92, 0.85, 0.68), balcon=0.3))
def tex_teatro ():
    """Doce metros de fachada de teatro: placas de mármol, pilastras cada cuatro y el vestíbulo de vidrio abajo."""
    n = 384; yy, xx = np.mgrid[0:n, 0:n]; a = lienzo(n, n, (0.86, 0.83, 0.77)) * (0.92 + 0.14 * nube(n, n, 6, 6))[..., None]; a[(yy % 48 < 2) | (xx % 64 < 2)] *= 0.86
    a[(yy > 236) & (yy < 368) & (xx % 128 > 22)] = (0.16, 0.20, 0.23); a[(yy > 236) & (yy < 368) & (xx % 128 > 22) & (xx % 53 < 3)] = (0.55, 0.54, 0.5); a[(xx % 128 < 22)] *= 1.07; a[(xx % 128 >= 22) & (xx % 128 < 26)] *= 0.72; return guardar('teatro', np.clip(a, 0, 1), 84)
F_TEATRO = material('f-teatro', tex_teatro())
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.86, 0.9, 0.93)), (0.07, (0.76, 0.85, 0.95)), (0.25, (0.48, 0.7, 0.94)), (0.6, (0.26, 0.5, 0.88)), (1.0, (0.14, 0.36, 0.78))],
    (SOL[0], SOL[2]), 0.47, (0.3, 0.25, 0.15), ((1.0, 1.0, 1.0), (0.92, 0.94, 0.98)), cuanta_nube=0.16), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. EL PASEO, EL MUELLE Y EL MAR
# ==================================================================================
config_suelo(-720, 480, -900, 520, (-76, 62), (-200, 90))
def tilo (grupo, x, z, y=0.0, tam=1.0, cerca=True):
    """Un árbol de paseo con la copa en masas y puntas de rama que le rompen la bola."""
    H._es_hoja(HOJAS, 0.5); alto = random.uniform(3.0, 4.0) * tam; barra(grupo, TRONCO, P(x, z, y - 0.3), P(x + random.uniform(-0.3, 0.3), z, y + alto), 0.38 * tam)
    for k in range(4 if cerca else 2):
        a = random.uniform(0, 6.28); d = (0.0 if k == 0 else random.uniform(1.0, 1.7)) * tam; q = (x + d * math.cos(a), z + d * math.sin(a), y + alto + random.uniform(0.9, 2.3) * tam, random.uniform(1.7, 2.4) * tam, random.uniform(1.4, 1.9) * tam)
        follaje_suelto(grupo, random.choice(HOJAS), *q, fino=2, n=16, largo=0.55) if cerca else copa(grupo, random.choice(HOJAS), *q, sub=1, baila=0.2)
def farola_lejos (x, z): barra('T', FUNDICION, P(x, z, 0.0), P(x, z, 6.5), 0.16); copa('T', BLANCO, x, z, 6.7, 0.3, 0.3, sub=1, baila=0.0)
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
suelo('GN', LOSAS, BORD, MUELLE, PZ1, Z_PUERTO, 0.0, 2.4)                          # el paseo, a la espalda
suelo('GN', LOSAS, BORD, MUELLE, -74.0, PZ0, 0.0, 2.4)                             # y hasta el jardín de la torre

def orilla (z):
    """Por dónde va el canto del muelle: recto, con la panza donde está la torre."""
    if -104.0 < z < -68.0:
        return MUELLE + 9.5 * math.sin(math.pi * (-68.0 - z) / 36.0) ** 0.8
    return MUELLE
PANZA = [(orilla(z), z) for z in np.linspace(-68.0, -104.0, 21)]
# El muro del muelle, hasta debajo del agua.
for z0, z1, g in ((PZ1 + 22, -68.0, 'E'), (Z_PUERTO, PZ1 + 22, 'C'), (-104.0, -118.0, 'C')):
    cara(g, SILLAR, [P(MUELLE, z0, MAR_Y - 1.5), P(MUELLE, z1, MAR_Y - 1.5), P(MUELLE, z1, 0.0), P(MUELLE, z0, 0.0)], hacia=V((1, 0, 0)), baldosa=3.0)
franja('E', SILLAR, PANZA, 0.0, PANZA, MAR_Y - 1.5, V((1, 0, 0)), u_baldosa=3.0, v0=1.0, v1=0.0, cerrada=False)
rect('EP', MAR, MUELLE - 0.4, 9000.0, -9000.0, 9000.0, MAR_Y, baldosa=26.0)

# --- lo que hay en el canto: norays, farolas, salvavidas ---------------------------------------
def noray (x, z):
    torno('EV', HIERRO, en(x, z), [(0.2, 0.0), (0.15, 0.1), (0.14, 0.42), (0.24, 0.5), (0.22, 0.6), (0.0, 0.66)], lados=8, tapas=(False, False))

def farola_paseo (x, z, alto=5.2):
    """La farola de fundición del paseo: fuste con su basa, dos brazos y dos globos."""
    torno('EV', FUNDICION, en(x, z), [(0.2, 0.0), (0.16, 0.5), (0.08, 0.7), (0.065, alto)], lados=6, tapas=(False, False))
    for s in (-1, 1):
        barra('EV', FUNDICION, P(x, z, alto - 0.5), P(x, z + s * 0.7, alto - 0.15), 0.06)
        copa('EV', BLANCO, x, z + s * 0.7, alto + 0.08, 0.2, 0.24, sub=1, baila=0.0)
    copa('EV', FUNDICION, x, z, alto + 0.1, 0.1, 0.16, sub=1, baila=0.0)

def banco (x, z, mira=1):
    """Banco de listones: `mira` = 1 mirando al mar (+x), -1 a la ciudad."""
    for dz in (-0.75, 0.75):
        cubo('EV', FUNDICION, P(x, z + dz, 0.22), (0.5, 0.07, 0.44))
        cubo('EV', FUNDICION, P(x - mira * 0.24, z + dz, 0.62), (0.07, 0.07, 0.5))
    cubo('EV', MADERA_CLARA, P(x, z, 0.46), (0.48, 1.8, 0.06))
    cubo('EV', MADERA_CLARA, P(x - mira * 0.25, z, 0.76), (0.06, 1.8, 0.3))

for z in np.arange(8.0, -70.0, -9.5):
    noray(8.05, z + 2.4)
for z in np.arange(4.0, -70.0, -19.0):
    farola_paseo(7.72, z)
for z in (-8.5, -46.5):                                                            # los salvavidas
    barra('EV', FUNDICION, P(7.9, z, 0.0), P(7.9, z, 1.35), 0.07)
    cubo('EV', BLANCO, P(7.9, z, 1.1), (0.14, 0.62, 0.62))
    cubo('EV', NARANJA, P(7.93, z, 1.1), (0.12, 0.5, 0.5))
# Del lado de la calzada: el bordillo, los bancos mirando al mar, las papeleras y las farolas altas.
rect('P', GRANITO, CALLE0, BORD, PZ0, PZ1, 0.0, 1.6)
suelo('GN', GRANITO, CALLE0, BORD, PZ1, Z_PUERTO, 0.0, 1.6)
for z in np.arange(1.0, -60.0, -15.0):
    if abs(z - BASE[1]) < 8:
        continue
    banco(-8.25, z, 1)
    cubo('EV', FUNDICION, P(-8.3, z - 2.2, 0.42), (0.38, 0.38, 0.84))            # la papelera
for z in np.arange(9.0, Z_FIN, -22.0):
    if abs(z - BASE[1]) < 9:
        continue
    barra('EV', HORMIGON, P(CALLE0 + 0.15, z, 0.0), P(CALLE0 + 0.15, z, 8.2), 0.18)
    barra('EV', HORMIGON, P(CALLE0 + 0.15, z, 8.1), P(CALLE0 - 1.6, z, 8.4), 0.1)
    cubo('EV', BLANCO, P(CALLE0 - 1.7, z, 8.32), (0.7, 0.3, 0.14))

# --- las barcas amarradas y la goleta de los paseos ----------------------------------------------
@vivo('flota')
def barca (grupo, x, z, giro, largo=4.6):
    """Una barca de pesca: casco de dos puntas, borda y bancada."""
    c, s = math.cos(giro), math.sin(giro)
    g = lambda dx, dz, y: P(x + dx * c - dz * s, z + dx * s + dz * c, y)
    m = random.choice(BARCAS)
    a_, b = largo / 2, largo * 0.19
    borde = [(-a_, 0), (-a_ * 0.6, b), (a_ * 0.5, b), (a_, 0), (a_ * 0.5, -b), (-a_ * 0.6, -b)]
    centro = g(0, 0, MAR_Y)
    for i in range(6):
        (x0, z0), (x1, z1) = borde[i], borde[(i + 1) % 6]
        q = [g(x0 * 0.82, z0 * 0.7, MAR_Y - 0.1), g(x1 * 0.82, z1 * 0.7, MAR_Y - 0.1), g(x1, z1, MAR_Y + 0.55), g(x0, z0, MAR_Y + 0.55)]
        cara(grupo, m, q, hacia=H._girado((q[0] + q[2]) / 2 - centro))
    cara(grupo, MADERA_CLARA, [g(px * 0.92, pz * 0.86, MAR_Y + 0.3) for px, pz in borde], hacia=ARRIBA)
    cara(grupo, m, [g(-0.15, -b * 0.9, MAR_Y + 0.5), g(0.25, -b * 0.9, MAR_Y + 0.5), g(0.25, b * 0.9, MAR_Y + 0.5), g(-0.15, b * 0.9, MAR_Y + 0.5)], hacia=ARRIBA)
    return g
for z in (-17.0, -29.0, -40.5):
    g = barca('EV', 10.1 + random.uniform(0, 0.4), z, math.pi / 2 + random.uniform(-0.08, 0.08))
    barra('EV', CABO, g(1.6, 0.4, MAR_Y + 0.5), P(8.2, z - 1.2, 0.3), 0.04)

@vivo('flota')
def goleta (grupo, x, z_popa, largo=16.0, manga=4.6):
    """El barco de madera de los paseos por el golfo, amarrado de costado: casco
    negro con su franja ocre, dos palos con las velas aferradas y el bauprés."""
    g = lambda f, s, y: P(x + s, z_popa - f * largo, y)              # f: de popa (0) a proa (1); s: hacia +x
    semi = lambda f: manga / 2 * (0.72 + 0.28 * min(1.0, f / 0.18)) * (1 - max(0.0, (f - 0.6) / 0.4) ** 2.2)
    borda = lambda f: MAR_Y + 1.5 + 1.7 * (f - 0.45) ** 2
    est = [0.0, 0.08, 0.2, 0.36, 0.52, 0.66, 0.78, 0.88, 0.95, 1.0]
    capas = [(CASCO_ROJO, 0.3, lambda f: MAR_Y - 0.45, 0.93, lambda f: MAR_Y + 0.18),
             (CASCO_NEGRO, 0.93, lambda f: MAR_Y + 0.18, 1.0, lambda f: borda(f) - 0.5),
             (OCRE, 1.0, lambda f: borda(f) - 0.5, 1.0, lambda f: borda(f) - 0.32),
             (CASCO_NEGRO, 1.0, lambda f: borda(f) - 0.32, 1.02, lambda f: borda(f) + 0.4)]
    for a_, b in zip(est, est[1:]):
        for s in (-1, 1):
            for mat, k0, y0, k1, y1 in capas:
                cara(grupo, mat, [g(a_, s * semi(a_) * k0, y0(a_)), g(b, s * semi(b) * k0, y0(b)), g(b, s * semi(b) * k1, y1(b)), g(a_, s * semi(a_) * k1, y1(a_))], hacia=V((s, 0, 0)))
        cara(grupo, MADERA_CLARA, [g(a_, -semi(a_), borda(a_)), g(b, -semi(b), borda(b)), g(b, semi(b), borda(b)), g(a_, semi(a_), borda(a_))], hacia=ARRIBA)
    cara(grupo, CASCO_NEGRO, [g(0, -semi(0) * 0.3, MAR_Y - 0.45), g(0, -semi(0), MAR_Y + 0.18), g(0, -semi(0), borda(0) + 0.4), g(0, semi(0), borda(0) + 0.4), g(0, semi(0), MAR_Y + 0.18), g(0, semi(0) * 0.3, MAR_Y - 0.45)],
         hacia=V((0, -1, 0)))                                        # el espejo de popa
    yd = borda(0.2)
    caja(grupo, MADERA, x - manga * 0.3, x + manga * 0.3, z_popa - 0.3 * largo, z_popa - 0.07 * largo, yd, yd + 1.25, techo=MADERA_CLARA, baldosa=4)   # la caseta
    for f, alto in ((0.4, 11.5), (0.7, 9.6)):                         # los dos palos, con sus vergas y la vela aferrada
        pie, tope = g(f, 0, borda(f)), g(f, 0, borda(f) + alto)
        barra(grupo, MADERA, pie, tope, 0.24)
        for k, medio in ((0.5, 3.4), (0.82, 2.4)):
            y = borda(f) + alto * k
            barra(grupo, MADERA, g(f, -medio, y), g(f, medio, y), 0.13)
            barra(grupo, VELA, g(f, -medio * 0.92, y - 0.24), g(f, medio * 0.92, y - 0.24), 0.34)
        barra(grupo, CABO, tope, g(max(0.0, f - 0.36), 0, borda(f) + 0.4), 0.04)
        barra(grupo, CABO, tope, g(min(1.0, f + 0.3), 0, borda(1.0) + 0.5), 0.04)
        for s in (-1, 1):
            barra(grupo, CABO, g(f, 0, borda(f) + alto * 0.8), g(f - 0.03, s * semi(f), borda(f) + 0.4), 0.035)
    barra(grupo, MADERA, g(0.95, 0, borda(1.0) + 0.3), g(1.27, 0, borda(1.0) + 1.5), 0.18)    # el bauprés
    barra(grupo, CABO, g(0.7, 0, borda(0.7) + 9.6), g(1.27, 0, borda(1.0) + 1.5), 0.04)
    barra(grupo, MADERA, g(0.0, 0, borda(0) + 0.4), g(-0.03, 0, borda(0) + 2.6), 0.07)         # el asta de popa
    for dz, d in ((0.0, 1), (0.02, -1)):
        cara(grupo, BANDERA, [g(-0.03, 0.05 + dz, borda(0) + 1.7), g(-0.03, 1.35 + dz, borda(0) + 1.75), g(-0.03, 1.35 + dz, borda(0) + 2.6), g(-0.03, 0.05 + dz, borda(0) + 2.6)],
             uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=V((0, -d, 0)))
    for f in (0.15, 0.85):                                             # las amarras
        barra(grupo, CABO, g(f, -semi(f), borda(f) + 0.3), P(8.1, z_popa - f * largo + (1.5 if f < 0.5 else -1.5), 0.45), 0.05)
goleta('EV', 11.5, -49.5)

# ==================================================================================
# 3. LA CALZADA DE NIKIS, LAS TERRAZAS Y LOS BLOQUES
# ==================================================================================
suelo('GN', CALZADA, CALLE1, CALLE0, Z_FIN, Z_PUERTO, 0.0, carriles=(CALLE1, 3.6, 'z'))
suelo('GN', ACERA, FX, CALLE1, BOCA[1], Z_PUERTO, 0.0, 3.0)
suelo('GN', CALZADA, FX, CALLE1, BOCA[0], BOCA[1], 0.0, carriles=(BOCA[0], 4.5, 'x'))    # la boca de la calle
suelo('GN', CALZADA, -70.0, FX, BOCA[0] + 3.0, BOCA[1] - 3.0, 0.0, carriles=(BOCA[0] + 3.0, 4.0, 'x'))
for z0, z1 in ((BOCA[0], BOCA[0] + 3.0), (BOCA[1] - 3.0, BOCA[1])): suelo('GN', ACERA, -70.0, FX, z0, z1, 0.0, 3.0)
# El bordillo de la acera de los cafés.
viga('E', GRANITO, CALLE1 - 0.3, CALLE1, BOCA[1], 60.0, 0.0, 0.14, u_m=1.6)
# La base alien cayó en el cruce: un disco de resina negra con su borde encendido.
disco_base = [(BASE[0] + 5.3 * math.cos(2 * math.pi * i / 28), BASE[1] + 5.3 * math.sin(2 * math.pi * i / 28)) for i in range(28)]
cara('P', RESINA, [P(x, z, 0.06) for x, z in disco_base], hacia=ARRIBA, baldosa=2.0)
for i in range(28):
    (ax, az), (bx, bz) = disco_base[i], disco_base[(i + 1) % 28]
    k = 0.955
    cara('EP', VERDE, [P(ax, az, 0.07), P(bx, bz, 0.07), P(BASE[0] + (bx - BASE[0]) * k, BASE[1] + (bz - BASE[1]) * k, 0.07), P(BASE[0] + (ax - BASE[0]) * k, BASE[1] + (az - BASE[1]) * k, 0.07)], hacia=ARRIBA)
for i in range(7):                                                               # las raíces que va echando por el asfalto
    a_ = 2 * math.pi * i / 7 + 0.3
    d = random.uniform(6.6, 8.6)
    x1, z1 = BASE[0] + d * math.cos(a_), BASE[1] + d * math.sin(a_)
    if x1 < BORD - 0.3:
        barra('EV', RESINA, P(BASE[0] + 5.0 * math.cos(a_), BASE[1] + 5.0 * math.sin(a_), 0.1), P(x1, z1, 0.03), 0.34)

def coche (x, z, chapa=None, techo=None, grupo='EV'):
    """Un utilitario a lo largo de z: carrocería, lunas, techo, ruedas, faros y pilotos."""
    chapa = chapa or random.choice(CHAPAS)
    largo, ancho = random.uniform(3.8, 4.4), 1.75
    if autos.de_cerca(x, z):                                  # el morro mira a -z
        autos.auto(grupo, x, z, 0.0, tipo='berlina' if techo else autos.tipo_de(x, z), chapa=chapa, taxi=OCRE if techo else None)
        return
    z0, z1 = z - largo / 2, z + largo / 2
    caja(grupo, chapa, x - ancho / 2, x + ancho / 2, z0, z1, 0.3, 0.85, baldosa=4)
    caja(grupo, VIDRIO, x - ancho / 2 + 0.08, x + ancho / 2 - 0.08, z0 + largo * 0.3, z1 - largo * 0.22, 0.85, 1.3, baldosa=4)
    caja(grupo, techo or chapa, x - ancho / 2 + 0.1, x + ancho / 2 - 0.1, z0 + largo * 0.33, z1 - largo * 0.25, 1.3, 1.38, baldosa=4)
    for zr in (z0 + 0.75, z1 - 0.75):
        for s in (-1, 1):
            cubo(grupo, GOMA, P(x + s * (ancho / 2 - 0.08), zr, 0.32), (0.26, 0.64, 0.64))
    for s in (-1, 1):
        cubo(grupo, FARO, P(x + s * 0.6, z0 + 0.02, 0.68), (0.32, 0.06, 0.12))
        cubo(grupo, PILOTO, P(x + s * 0.65, z1 - 0.02, 0.7), (0.26, 0.06, 0.14))
    if techo is not None:                                                         # el taxi lleva su piloto en el techo
        cubo(grupo, OCRE, P(x, z, 1.46), (0.5, 0.2, 0.14))

def autobus (x, z):
    if autos.de_cerca(x, z - 6.0):
        autos.autobus('EV', x, z - 6.0, chapa=BUS_BLANCO, franja=BUS)
        return
    caja('EV', BUS, x - 1.25, x + 1.25, z - 12.0, z, 0.35, 1.5, baldosa=4)
    caja('EV', BUS_BLANCO, x - 1.25, x + 1.25, z - 12.0, z, 1.5, 3.2, baldosa=4)
    caja('EV', VIDRIO, x - 1.27, x + 1.27, z - 11.6, z - 0.4, 1.7, 2.7, baldosa=4)
    for zr in (z - 2.2, z - 9.4):
        for s in (-1, 1):
            cubo('EV', GOMA, P(x + s * 1.12, zr, 0.45), (0.3, 0.95, 0.95))

def coche_quemado (x, z):
    """La guerra: lo que queda de un coche, en la llanta y con rescoldos dentro."""
    autos.auto('EV', x, z, 0.0, tipo='berlina', quemado=True)
    cubo('EP', BRASA, P(x, z + 0.1, 0.99), (1.3, 1.6, 0.05))

# Tramos de calzada que se quedan libres: la base alien y el coche quemado.
LIBRE_CALLE = [(BOCA[0] - 2.0, BOCA[1] + 2.0), (-33.0, -23.0)]
ocupada = lambda a_, b: any(c < b and a_ < d for c, d in LIBRE_CALLE)
cerca, lejos_ = CALLE0 - 1.85, CALLE1 + 1.75
z = 26.0
while z > Z_FIN + 3:                                                              # la fila de aparcados, junto a la acera
    if not ocupada(z - 5.0, z) and random.random() < 0.82:
        taxi = random.random() < 0.2
        coche(lejos_ + 0.15, z - 2.4, TAXI if taxi else None, BLANCO if taxi else None)
    z -= 5.2
z = 20.0
while z > Z_FIN + 6:                                                              # y los que se quedaron parados en el carril
    if ocupada(z - 13.0, z):
        z -= 3.0
        continue
    if random.random() < 0.22:
        autobus(cerca, z)
        z -= 12.0 + random.uniform(5, 10)
    else:
        coche(cerca + random.uniform(-0.2, 0.2), z - 2.2)
        z -= 4.4 + random.uniform(4, 15)
coche_quemado(cerca + 0.3, -28.0)
for capa, r in ((0.5, 3.0), (0.62, 2.1), (0.74, 1.2)):                            # su quemadura en el asfalto
    cara('EP', material(f'hollin-{r}', color=(0.012, 0.011, 0.01), alfa=1 - capa), [P(cerca + 0.3 + r * math.cos(a_), -28.0 + r * 1.3 * math.sin(a_), 0.03 + r * 0.004) for a_ in np.linspace(0, 2 * math.pi, 14, endpoint=False)], hacia=ARRIBA)

# --- las terrazas de los cafés ----------------------------------------------------------------
def mesa (x, z):
    cubo('EV', HIERRO, P(x, z, 0.74), (0.7, 0.7, 0.04))
    barra('EV', HIERRO, P(x, z, 0), P(x, z, 0.74), 0.06)
    for s in (-1, 1):
        cubo('EV', MADERA_CLARA, P(x, z + s * 0.62, 0.45), (0.42, 0.42, 0.05))
        cubo('EV', MADERA_CLARA, P(x, z + s * 0.84, 0.72), (0.42, 0.05, 0.5))

def sombrilla (x, z, mat):
    centro = P(x, z, 2.5)
    barra('EV', HIERRO, P(x, z, 0), centro, 0.07)
    for i in range(4):                                                             # cuadrada, como las de las terrazas de Nikis
        a0, a1 = math.pi / 4 + math.pi / 2 * i, math.pi / 4 + math.pi / 2 * (i + 1)
        cara('EV', mat, [centro, centro + V((1.9 * math.cos(a0), 1.9 * math.sin(a0), -0.45)), centro + V((1.9 * math.cos(a1), 1.9 * math.sin(a1), -0.45))], hacia=ARRIBA)

z = 24.0
while z > Z_FIN + 2:
    if BOCA[0] - 1 < z < BOCA[1] + 1:
        z -= 3.0
        continue
    lona = random.choice(TOLDOS)
    for k in range(random.randint(2, 4)):
        zz = z - k * 2.9
        if zz < Z_FIN + 2 or BOCA[0] - 1 < zz < BOCA[1] + 1:
            break
        mesa(-18.0, zz)
        sombrilla(-18.0, zz, lona)
    z -= random.uniform(12.0, 15.0)
for z in np.arange(18.0, Z_FIN, -14.0):                                           # los árboles de la acera
    if BOCA[0] - 3 < z < BOCA[1] + 3:
        continue
    tilo('EV', CALLE1 - 0.9, z, 0.0, random.uniform(0.95, 1.2))

# --- los bloques de pisos de Nikis --------------------------------------------------------------
def edificio (grupo, x0, x1, z0, z1, plantas, fach, toldo=True, tiendas=TIENDAS):
    """Un bloque: los bajos comerciales, los pisos con sus balcones, la cornisa y el ático remetido."""
    alto = 4.0 + plantas * 3.0
    viga(grupo, tiendas, x0, x1, z0, z1, 0.0, 4.0, u_m=12.0, tapas=False)
    caja(grupo, fach, x0, x1, z0, z1, 4.0, alto, techo=AZOTEA)
    viga(grupo, HORMIGON if grupo != 'T' else BLANCO, x0 - 0.35, x1 + 0.35, z0 - 0.35, z1 + 0.35, alto, alto + 0.5, u_m=3.0, techo=AZOTEA)
    if (x1 - x0) > 12 and (z1 - z0) > 12:
        caja(grupo, fach, x0 + 3, x1 - 3, z0 + 3, z1 - 3, alto + 0.5, alto + 3.5, techo=AZOTEA)
    if toldo:                                                                      # el toldo corrido de los bajos, hacia el mar
        m = random.choice(TOLDOS)
        cara('EV' if grupo == 'E' else 'T', m, [P(x1, z0 + 0.6, 3.5), P(x1, z1 - 0.6, 3.5), P(x1 + 2.3, z1 - 0.6, 2.75), P(x1 + 2.3, z0 + 0.6, 2.75)], hacia=ARRIBA)

# Acaban en la bocacalle: de ahí a la torre, jardín. Con la torre a 0,36 de su
# tamaño, un bloque de pisos a veinte metros de ella la dejaba en maqueta.
z = 62.0
n_ed = 0
while z > BOCA[1] + 1:
    z0 = z - random.choice([24.0, 27.0, 30.0, 36.0])
    if z0 < BOCA[1] + 10:
        z0 = BOCA[1]
    edificio('E', FX - 18.0, FX, z0, z, random.choice([6, 7, 7]), random.choice(PISOS))
    n_ed += 1
    z = z0 - 0.4

comprobar_paso(('E', 'EP', 'P', 'EV'), z_lejos=-61.0)

# ==================================================================================
# 4. LA TORRE BLANCA Y SU JARDÍN
# ==================================================================================
TX, TZ = TORRE
R0, R1 = 11.4 * ESC, 11.0 * ESC                                                  # el cuerpo: algo más ancho abajo
H_C = 26.5 * ESC                                                                  # hasta el adarve
torno('P', PIEDRA_T, en(TX, TZ), [(R0 + 0.55 * KT, 0.0), (R0 + 0.55 * KT, 0.22 * KT), (R0 + 0.2 * KT, 0.3 * KT)], lados=24, u_rep=10, v_m=2.4, tapas=(False, False))    # el zócalo
torno('P', TORRE_M, en(TX, TZ, 0.0), [(R0 * 1.03, 0.0), (R0, H_C * 0.12), (R1, H_C - 0.9 * KT)], lados=28, u_rep=1.0, v_m=H_C, tapas=(False, False))
torno('P', MATACAN, en(TX, TZ, H_C - 0.9 * KT), [(R1, 0.0), (R1 + 0.4 * KT, 0.45 * KT), (R1 + 0.4 * KT, 1.3 * KT)], lados=28, u_rep=28, v_m=1.3 * KT, tapas=(False, False))   # el adarve volado y su pretil
cara('P', PIEDRA_T, [P(TX + (R1 + 0.4 * KT) * math.cos(2 * math.pi * i / 28), TZ + (R1 + 0.4 * KT) * math.sin(2 * math.pi * i / 28), H_C + 0.4 * KT) for i in range(28)], hacia=ARRIBA, baldosa=2.0)
def almenas (r, y, n, tam):
    for i in range(n):
        a_ = 2 * math.pi * (i + 0.5) / n
        bloque('EV', PIEDRA_T, en(TX + r * math.cos(a_), TZ + r * math.sin(a_), y, -a_ + math.pi / 2), tuple(t * KT for t in tam), baldosa=1.2, mella=0.02)
almenas(R1 + 0.25 * KT, H_C + 0.4 * KT, 22, (0.62, 0.3, 0.42))
RT = 6.0 * ESC                                                                    # el torreón de arriba
H_T = 6.4 * ESC
torno('P', PIEDRA_T, en(TX, TZ, H_C + 0.4 * KT), [(RT, 0.0), (RT * 0.98, H_T - 0.35 * KT), (RT + 0.2 * KT, H_T - 0.15 * KT), (RT + 0.2 * KT, H_T + 0.22 * KT)], lados=18, u_rep=7, v_m=2.2, tapas=(False, True))
almenas(RT + 0.08 * KT, H_C + (0.4 + 0.22) * KT + H_T, 12, (0.44, 0.24, 0.32))
for k in range(5):                                                                # las ventanas del torreón
    a_ = 2 * math.pi * k / 5 + math.pi * 1.5
    c, s = math.cos(a_), math.sin(a_)
    px, pz = TX + (RT + 0.01) * c, TZ - (RT + 0.01) * s
    w_, y1_, y2_ = 0.16 * KT, H_C + 1.1 * KT, H_C + 1.7 * KT
    cara('EP', NEGRO, [P(px + w_ * s, pz + w_ * c, y1_), P(px - w_ * s, pz - w_ * c, y1_), P(px - w_ * s, pz - w_ * c, y2_), P(px + w_ * s, pz + w_ * c, y2_)],
         hacia=V((c, s, 0)))
Y_TOPE = H_C + (0.4 + 0.22) * KT + H_T
barra('EV', BLANCO, P(TX, TZ, Y_TOPE), P(TX, TZ, Y_TOPE + 6.0), 0.12)                # el asta y la bandera
for dz, d in ((0.0, 1), (0.02, -1)):
    cara('EV', BANDERA, [P(TX + 0.08, TZ + dz, Y_TOPE + 3.6), P(TX + 3.4, TZ + dz + 0.3, Y_TOPE + 3.5), P(TX + 3.4, TZ + dz + 0.3, Y_TOPE + 5.7), P(TX + 0.08, TZ + dz, Y_TOPE + 5.8)],
         uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=V((0, -d, 0)))
print('TORRE', round(Y_TOPE, 2), 'm de alto')

# --- el jardín: la plazuela de adoquín, el césped, los caminos y la arboleda ---------------------
suelo('GN', CESPED, -70.0, MUELLE, -140.0, -74.0, 0.0, 6.0)
cara('GN', LOSAS, [P(x, z, 0.0) for x, z in PANZA], hacia=ARRIBA, baldosa=2.4)                 # la panza del muelle, a la derecha de la torre
suelo('GN', CESPED, -70.0, CALLE0, -74.0, Z_FIN, 0.0, 6.0)                              # el jardín llega hasta la bocacalle
suelo('GN', LOSAS, CALLE0, BORD, -74.0, PZ0, 0.0, 2.4)
R_PLAZA = R0 + 8.4                                                               # la explanada de alrededor
plazuela = [(TX + R_PLAZA * math.cos(2 * math.pi * i / 32), TZ + R_PLAZA * math.sin(2 * math.pi * i / 32)) for i in range(32)]
cara('GN', ADOQUIN, [P(x, z, 0.06) for x, z in plazuela], hacia=ARRIBA, baldosa=3.0)
# Los caminos van con un material PROPIO, creado ahora: en el mapa de luz del suelo
# gana la última capa, pero el orden es el de los MATERIALES, no el de las
# llamadas. Con el material de las losas del paseo (creado antes que el césped),
# el césped de debajo se horneaba después y el camino salía negro.
# La avenida no muere en la bocacalle: rodea la torre tierra adentro, como la de verdad (Basilio Jorge).
CALZADA_J = material('calzada-jardin', imagen_de(CALZADA), rug=0.95)
AVENIDA = [(-12.8, -55.0), (-15.5, -59.0), (-20.5, -64.0), (-27.0, -70.5), (-32.5, -78.0), (-35.0, -87.0), (-34.4, -98.0), (-31.6, -110.0), (-28.6, -124.0), (-26.0, -140.0)]
v_ = 0.0
for k, ((ax, az), (bx, bz)) in enumerate(zip(AVENIDA, AVENIDA[1:])):
    n_ = lambda i: (lambda a, b: (-(b[1] - a[1]) / math.hypot(b[0] - a[0], b[1] - a[1]), (b[0] - a[0]) / math.hypot(b[0] - a[0], b[1] - a[1])))(AVENIDA[max(0, i - 1)], AVENIDA[min(len(AVENIDA) - 1, i + 1)])
    (nx, nz), (mx, mz) = n_(k), n_(k + 1); v2_ = v_ + math.hypot(bx - ax, bz - az) / 12
    cara('GN', CALZADA_J, [P(ax - nx * 3.6, az - nz * 3.6, 0.05), P(ax + nx * 3.6, az + nz * 3.6, 0.05), P(bx + mx * 3.6, bz + mz * 3.6, 0.05), P(bx - mx * 3.6, bz - mz * 3.6, 0.05)], uvs=[(0, v_), (2, v_), (2, v2_), (0, v2_)], hacia=ARRIBA); v_ = v2_
CAMINO = material('camino', imagen_de(LOSAS), rug=0.9)
rect('GN', CAMINO, TX + R0 + 1.0, MUELLE, -140.0, TZ - R0 - 1.0, 0.06, 2.4)                             # el paseo sigue junto al mar
rect('GN', CAMINO, -60.0, TX - R_PLAZA + 0.5, TZ - 2.2, TZ + 2.2, 0.06, 2.4)                    # y un camino hacia la ciudad
for i in range(10):                                                                # bancos alrededor de la plazuela
    a_ = 2 * math.pi * i / 10 + 0.31
    x, z = TX + (R_PLAZA - 1.2) * math.cos(a_), TZ + (R_PLAZA - 1.2) * math.sin(a_)
    if abs(x) < 8.2 and z > TZ:                                                     # ninguno en el camino de los alienz
        continue
    cubo('EV', MADERA_CLARA, P(x, z, 0.46), (0.5, 1.8, 0.07), giro=math.pi - a_)
    cubo('EV', FUNDICION, P(x, z, 0.22), (0.44, 1.5, 0.44), giro=math.pi - a_)
for i in range(6):                                                                 # y cuatro farolas
    a_ = 2 * math.pi * i / 6 + 0.9
    x, z = TX + (R_PLAZA - 0.5) * math.cos(a_), TZ + (R_PLAZA - 0.5) * math.sin(a_)
    if abs(x) < 8.4 and z > TZ:
        continue
    farola_paseo(x, z, 4.4)

def en_jardin (x, z):
    """Dónde cabe un árbol: fuera de la plazuela, de los caminos y de lo que se pisa."""
    if min(math.hypot(x - a, z - b) for a, b in trocea(AVENIDA, 3.0)) < 6.5: return False
    # Del lado del mar, ninguno: desde el agua (el primer plano del vuelo) tapaban la torre.
    if math.hypot(x - TX, z - TZ) < R_PLAZA + 2.5 or (x > 3.0 and z > -99.0) or x > MUELLE - 2.0:
        return False
    if -5.0 < x < MUELLE and z < -96.0:                                             # el paseo de la orilla
        return False
    if abs(z - TZ) < 4.0 and x < TX:                                                # el camino
        return False
    return x > -68.0 and z < (Z_FIN - 3.0 if x < CALLE0 - 2.0 else -76.5)
arboles = 0
while arboles < 140:
    x, z = random.uniform(-68.0, 18.0), random.uniform(-139.0, Z_FIN - 3.0)
    if not en_jardin(x, z):
        continue
    # Detrás de la torre, pinos: el fondo oscuro contra el que se recorta.
    if abs(x - TX) < 22 and z < TZ - 10 and random.random() < 0.7:
        pino('EV', TRONCO, PINOS, x, z, random.uniform(1.1, 1.45))
    elif random.random() < 0.25:
        cipres('EV', CIPRES, x, z, random.uniform(0.75, 0.95))
    else:
        tilo('EV', x, z, 0.0, random.uniform(0.95, 1.3))
    arboles += 1

# ==================================================================================
# 5. LO QUE SOLO SE VE EN EL VUELO: la ciudad, con su plano de verdad
# ==================================================================================
CAMARAS = [(104, -107, -6, -86), (150, -30, -30, 6), (66, 104, 0, -44), (-2, 43, 0, -40)]
seve = lambda x, z, m=34.0: any((lambda u, v: (u[0] * v[0] + u[1] * v[1]) > math.cos(math.radians(m)) * math.hypot(*u) * math.hypot(*v))((x - a, z - b), (c - a, d - b)) for a, b, c, d in CAMARAS)
liso = lambda v, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((v - a) / (b - a), 0, 1))
# --- la costa: el canto del juego, la punta del paseo nuevo y, de ahí, la de verdad hasta Kalamariá
c_ = [tuple(q) for q in DATOS['costa'][0]]; cerca_de = lambda x, z: min(range(len(c_)), key=lambda i: math.hypot(c_[i][0] - x, c_[i][1] - z)); i0, i1 = cerca_de(128, -640), cerca_de(4900, -2600)
tramo = c_[i0:i1 + 1] if i0 < i1 else c_[i1:i0 + 1][::-1]; BAHIA = [(124.0, -640.0)]
for x, z in tramo:
    if x > BAHIA[-1][0] + 28 and z < BAHIA[-1][1] + 60: BAHIA.append((x, min(z, BAHIA[-1][1] - 1)))
COSTA = [(MUELLE, 1900.0), (MUELLE, -118.0), (117.0, -176.0), (117.0, -480.0)] + BAHIA
xo_, zo_ = [q[0] for q in COSTA[::-1]], [q[1] for q in COSTA[::-1]]; xb_, zb_ = [q[0] for q in BAHIA], [q[1] for q in BAHIA]
def orilla_x (z): return np.interp(z, zo_, xo_)
def orilla_z (x): return np.interp(x, xb_, zb_)
# --- el relieve: el llano junto al mar, la cuesta a la Ciudad Alta y los montes. Los de más de tres
# kilómetros y pico se acercan y se encogen lo mismo: se ven igual.
CIMAS = [(x * k, z * k, h * k, k * max(1000.0, 3.3 * h)) for x, z, h, k in ((x, z, h, max(0.40, min(1.0, 3300.0 / math.hypot(x, z)))) for x, z, h, _ in DATOS['cimas'] if h > 120 and math.hypot(x, z) < 24000 and (x < 0 or z < -3000))]
def alturas (X, Z):
    X, Z = np.asarray(X, float), np.asarray(Z, float); d = a_la_linea(X, Z, COSTA)
    h = np.interp(d, [0, 110, 250, 500, 800, 1100, 1400, 1700, 2000, 2600, 4200], [0, 0, 1.2, 6, 15, 32, 58, 88, 112, 140, 165]) * (1 - 0.5 * liso(-Z, 250, 1300)) * (1 - 0.25 * liso(Z, 500, 1100)) + 7.0 * (vn_np(X / 130.0, Z / 130.0) - 0.5) * liso(d, 400, 900)
    t_ = 1 - np.abs(2 * vn_np(X / 420.0, Z / 420.0) - 1); t2 = 1 - np.abs(2 * vn_np(X / 170.0, Z / 170.0) - 1)
    for cx, cz, a, r in CIMAS: g = np.clip(1 - np.hypot(X - cx, Z - cz) / r, 0, 1); h = np.maximum(h, a * (g * g * (3 - 2 * g)) ** 0.8 * (0.80 + 0.2 * t_ + 0.08 * t2))
    return h
def alto_en (x, z): return float(alturas(np.array([float(x)]), np.array([float(z)]))[0])

def plano_de (nombre, trozo):
    """El plano pintado, con el grano que le falta a un dibujo."""
    im = bpy.data.images.load(os.path.join(AQUI, 'datos', nombre)); im.colorspace_settings.name = 'Non-Color'; w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(h, w, 4)[::-1, :, :3].copy()
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); X, Z = trozo[0] + xx / w * trozo[2], trozo[1] + yy / h * trozo[3]
    t = foto('sparse_grass', 256, None, 0.9); t = t / t.mean((0, 1)); px = (np.stack([Z, X]) / 90.0 * 256).astype(int) % 256; a *= 1 + (t[px[0], px[1]] - 1) * 0.35
    return a * (0.86 + 0.28 * vn_np(X / 38.0, Z / 38.0) * 0.6 + 0.28 * vn_np(X / 9.0, Z / 9.0) * 0.4)[..., None]
S_ = DATOS['plano']; PLANO_A = plano_de('salonica-plano.webp', S_)
CIUDAD = material('plano-salonica', guardar('salonica-plano', np.clip(PLANO_A, 0, 1), 84), rug=1.0)
uv_ciu = lambda x, z: (min(0.9995, max(0.0005, (x - S_[0]) / S_[2])), min(0.9995, max(0.0005, 1 - (z - S_[1]) / S_[3])))
def tex_ciudad_lejos ():
    h, w, _ = PLANO_A.shape; f, c = int((-820 - S_[1]) / S_[3] * h), int((-760 - S_[0]) / S_[2] * w); t = PLANO_A[f:f + 384, c:c + 384]; m = np.minimum(np.arange(384), 383 - np.arange(384)) / 60.0; m = np.clip(np.minimum(m[:, None], m[None, :]), 0, 1)[..., None]
    return guardar('ciudad-lejos', np.clip(t * m + np.roll(t, (192, 192), (0, 1)) * (1 - m), 0, 1), 82)
def tex_sierra ():
    n = 512; m = np.clip((nube(n, n, 9, 9) * 0.6 + nube(n, n, 34, 34) * 0.4 - 0.34) * 2.6, 0, 0.9)[..., None]; g = (0.78 + 0.44 * nube(n, n, 70, 70))[..., None]
    return guardar('sierra', np.clip((np.array((0.50, 0.49, 0.36)) * (1 - m) + np.array((0.25, 0.33, 0.20)) * m) * g, 0, 1), 82)
SIERRA, CIUDAD_L = material('sierra', tex_sierra(), rug=1.0), material('ciudad-lejos', tex_ciudad_lejos(), rug=1.0)

def malla_de (grupo, xs, zs, vale, mat=None, uv=None, baldosa=None, baja=0.0):
    """Una malla de suelo que acaba en la orilla: los vértices que caen al agua se llevan al canto."""
    XX, ZZ = np.meshgrid(np.array(xs, float), np.array(zs, float)); PX = np.minimum(XX, orilla_x(ZZ)) if zs[0] > -1000 else XX; HH = alturas(PX, ZZ) - baja
    for i in range(len(zs) - 1):
        for j in range(len(xs) - 1):
            if not vale((xs[j] + xs[j + 1]) / 2, (zs[i] + zs[i + 1]) / 2): continue
            e = [(i + 1, j), (i + 1, j + 1), (i, j + 1), (i, j)]; pts = [P(float(PX[q]), float(ZZ[q]), float(HH[q])) for q in e]; m_ = mat or (SIERRA if max(HH[q] for q in e) > 128 or zs[i] < -4200 else CIUDAD_L)
            for t in ((0, 1, 2), (0, 2, 3)):
                q = [pts[k] for k in t]
                if (q[1] - q[0]).cross(q[2] - q[0]).length > 0.05: cara(grupo, m_, q, uvs=[uv(p.x, -p.y) for p in q] if uv else None, hacia=ARRIBA, baldosa=baldosa or (480.0 if m_ is CIUDAD_L else 620.0))
cerca_gn = lambda x, z: (-70 < x < MUELLE and -140 < z < -33) or (FX < x < MUELLE and z > -33)
malla_de('G', pasos((-720, -70, 26), (-70, FX, 17), (FX, MUELLE, 14), (MUELLE, 46, 12.5), (46, 117, 14.2), (117, 480, 52)), pasos((-900, -480, 28), (-480, -176, 22), (-176, -140, 12), (-140, -118, 11), (-118, -55, 21), (-55, -33, 22), (-33, 62, 24), (62, 520, 28)), lambda x, z: not cerca_gn(x, z), CIUDAD, uv_ciu, baja=0.02)
malla_de('T', pasos((-2500, -720, 46), (-720, 140, 48)), pasos((-2500, -900, 46), (-900, 520, 48), (520, 800, 46)), lambda x, z: not (x > -720 and -900 < z < 520) and seve(x, z, 38), CIUDAD, uv_ciu, baja=0.2)
malla_de('T', pasos((-7000, -2500, 150), (-2500, 140, 120)), pasos((-7000, -2500, 150), (-2500, 800, 120), (800, 2600, 150)), lambda x, z: not (x > -2500 and -2500 < z < 800) and seve(x, z, 36))
ra_ = [0, 60, 150, 280, 450, 700, 1000, 1400, 1900, 2500, 3200, 4000, 4900]; xs_ = pasos((140, 480, 57), (480, 4900, 130)); z0_ = np.minimum(orilla_z(np.array(xs_)), np.where(np.array(xs_) < 481, -900.0, 0.0)); XX = np.repeat(np.array(xs_)[None], len(ra_), 0); ZZ = z0_[None] - np.array(ra_)[:, None]; HH = alturas(XX, ZZ)
for i in range(len(ra_) - 1):
    for j in range(len(xs_) - 1):
        e = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
        if seve(XX[e[0]], ZZ[e[0]], 40): cara('T', SIERRA if max(HH[q] for q in e) > 128 else CIUDAD_L, [P(float(XX[q]), float(ZZ[q]), float(HH[q])) for q in e], hacia=ARRIBA, baldosa=480.0)
canto = trocea([(MUELLE, -118.0), (117.0, -176.0), (117.0, -480.0)] + [q for q in BAHIA if q[0] < 1900], 60.0)
franja('C', SILLAR, canto, 0.0, canto, MAR_Y - 1.5, V((1, 0, 0)), u_baldosa=3.0, v0=1.0, v1=0.0, cerrada=False)
print('SUELO', round(time.time() - H.E.t0, 1), 's')

# --- el paseo nuevo: los jardines, el Teatro Real, Alejandro y los Paraguas -----------------------
def centro_de (p): return sum(q[0] for q in p) / len(p), sum(q[1] for q in p) / len(p)
REAL = [tuple(q) for q in DATOS['sitios']['real'][0]][:-1]; NACIONAL = [tuple(q) for q in DATOS['sitios']['teatro'][0]][:-1]
prisma('C', F_TEATRO, REAL, -1.0, 16.0, techo=AZOTEA); prisma('C', F_TEATRO, NACIONAL, -1.0, 13.0, techo=AZOTEA); x_, z_ = centro_de(REAL); caja('C', F_TEATRO, x_ - 14, x_ + 12, z_ - 9, z_ + 11, 15.0, 25.0, techo=AZOTEA)
for z in np.linspace(-256.0, -224.0, 9): barra('T', BLANCO, P(75.5, z, 0.0), P(75.5, z, 12.0), 0.9)
caja('C', F_TEATRO, 71.0, 76.5, -258.0, -222.0, 12.0, 14.0, techo=AZOTEA, baldosa=6)
AX, AZ = 92.0, -380.0
caja('C', HORMIGON, AX - 3.0, AX + 3.0, AZ - 4.5, AZ + 4.5, 0.0, 4.2, baldosa=3); cubo('T', BRONCE, P(AX, AZ, 6.0), (1.5, 4.6, 1.9))
for dz in (-1.7, 1.6):
    for s in (-1, 1): barra('T', BRONCE, P(AX + s * 0.5, AZ + dz, 4.2), P(AX + s * 0.5, AZ + dz * 1.15, 5.4), 0.34)
barra('T', BRONCE, P(AX, AZ - 2.0, 6.6), P(AX, AZ - 3.3, 8.3), 0.9); cubo('T', BRONCE, P(AX, AZ + 0.2, 7.9), (1.1, 1.0, 2.2))
for k in range(8): z = AZ + 14.0 + k * 2.6; barra('T', BRONCE, P(AX - 2.0, z, 0.0), P(AX + 0.6, z - 0.8, 11.0), 0.14); torno('T', BRONCE, en(AX + 2.4, z, 1.0, 0.0, (0.0, math.pi / 2)), [(0.95, -0.06), (0.95, 0.06)], lados=10)
PZ_ = -860.0; PX_ = float(orilla_x(PZ_)) - 9.0                                                     # los Paraguas de Zongolópulos
for k in range(22):
    x, z = PX_ + random.uniform(-4.5, 4.5), PZ_ + random.uniform(-9, 9); cima = P(x + random.uniform(-0.8, 0.8), z + random.uniform(-0.8, 0.8), random.uniform(7.0, 13.0)); barra('T', ACERO, P(x, z, 0.0), cima, 0.1)
    torno('T', ACERO, M.Translation(cima) @ mathutils.Euler((random.uniform(-0.4, 0.4), random.uniform(-0.4, 0.4), 0)).to_matrix().to_4x4(), [(1.7, -0.5), (1.1, -0.1), (0.0, 0.2)], lados=8, tapas=(False, False))
for z in np.arange(-196.0, -620.0, -24.0): farola_lejos(float(orilla_x(z)) - 3.0, z)

def mercante (x, z, largo, color):
    """Un barco de carga fondeado, a lo largo de z: casco, cubierta, contenedores y el puente a popa."""
    caja('T', color, x - largo * 0.075, x + largo * 0.075, z - largo / 2, z + largo / 2, MAR_Y - 1, 5.0, techo=HORMIGON, baldosa=8); caja('T', BLANCO, x - largo * 0.06, x + largo * 0.06, z + largo * 0.32, z + largo * 0.44, 5.0, 17.0, techo=BLANCO, baldosa=8)
    for k in range(5): caja('T', random.choice(CHAPAS + TOLDOS), x - largo * 0.06, x + largo * 0.06, z - largo * 0.42 + k * largo * 0.14, z - largo * 0.42 + (k + 0.9) * largo * 0.14, 5.0, random.choice([8.0, 10.5, 13.0]), baldosa=8)
for x, z, l, c in ((620.0, -260.0, 150.0, CASCO_NEGRO), (980.0, 140.0, 170.0, CASCO_ROJO), (1500.0, -620.0, 160.0, CASCO_NEGRO)): m = marca(); mercante(x, z, l, c); marcar_movida(m, 'flota')
for _ in range(30):                                                                 # velas por el golfo
    x, z = random.uniform(150.0, 1100.0), random.uniform(-760.0, 380.0)
    if z < float(orilla_z(x)) + 90: continue
    m = marca(); g = barca('T', x, z, random.uniform(0, 6.28), largo=random.uniform(7, 11)); barra('T', BLANCO, g(0.3, 0, MAR_Y + 0.5), g(0.3, 0, MAR_Y + 11.0), 0.14)
    cara('T', BLANCO, [g(0.2, 0, MAR_Y + 1.6), g(-3.6, 0, MAR_Y + 1.6), g(0.2, 0, MAR_Y + 10.6)]); cara('T', BLANCO, [g(0.5, 0, MAR_Y + 1.4), g(3.4, 0, MAR_Y + 1.2), g(0.4, 0, MAR_Y + 9.6)]); marcar_movida(m, 'flota')

# --- la ciudad, casa por casa: bloques de balcones en el centro y casas con tejado en la Ciudad Alta
CAM3 = [P(a, b, 40) for a, b, *_ in CAMARAS]; n_ed = [0, 0]
cen = [centro_de(c['p']) for c in DATOS['casas']]; YC = alturas(np.array([c[0] for c in cen]), np.array([c[1] for c in cen]))
for c, (x, z), y in zip(DATOS['casas'], cen, YC):
    p = [tuple(q) for q in c['p']]; dist = min(math.hypot(x - a, z - b) for a, b, *_ in CAMARAS)
    if c['a'] < (0 if dist < 900 else 90 if dist < 1300 else 130 if dist < 1800 else 230) or (dist > 700 and not seve(x, z, 24.0)) or (x > -72 and -142 < z < -33): continue
    alta = x < -1180 and z > -140; n = c['n'] or ((3 if c['a'] < 400 else 4) if c.get('r') or c['a'] > 1300 else random.choice((2, 2, 3, 3)) if alta or c['a'] < 90 else random.choice((6, 7, 7, 8, 8)) if x > -900 else random.choice((4, 5, 6, 6))); alto = min(c['h'] or 3.05 * n + 1.2, 40.0)
    y0, y1 = float(y) - 4.0, float(y) + alto; mat = LADRILLO if c.get('r') else random.choice(CASAS if alta else PISOS); u0 = random.randrange(4) / 4; lado = 4 if mat is not LADRILLO else 2
    for a, b, f in lados_de(p):
        m = (P(*a, y1) + P(*b, y1)) / 2
        if all((k - m).dot(f) <= 0 for k in CAM3): continue                                      # a esa cara no la mira nadie
        l = math.hypot(b[0] - a[0], b[1] - a[1]); w = max(1, round(l / 3.3)) / lado; v1 = 1.0 if n > 3 else n / 4; v0 = v1 - (y1 - y0) / 12.4
        cara('T', mat, [P(*a, y0 + 2.5), P(*b, y0 + 2.5), P(*b, y1), P(*a, y1)], uvs=[(u0, v0), (u0 + w, v0), (u0 + w, v1), (u0, v1)], hacia=f)
    if (alta or c.get('r') or random.random() < 0.10) and len(p) < 9 and c['a'] < 900: cubierta('T', TEJA, p, y1, c['a'], alero=0.35, pend=0.42); n_ed[1] += 1; continue
    t_ = [P(*q, y1) for q in p]; az_ = random.choice(AZOTEAS); n_ed[0] += 1
    for tri in tessellate_polygon([t_]):
        q = [t_[i] for i in tri]
        if (q[1] - q[0]).cross(q[2] - q[0]).length > 0.05: cara('T', az_, q, hacia=ARRIBA, baldosa=9.0)
    if dist < 1000 and c['a'] > 110:                                                              # el ático remetido y la caja de la escalera
        s_ = random.uniform(2.0, 3.2); caja('T', az_, x - s_, x + s_, z - s_, z + s_, y1, y1 + 2.8, baldosa=9.0)
for _ in range(240):                                                                  # los barrios de la costa de enfrente, que el plano no trae
    x = random.uniform(1150.0, 2900.0); z = float(orilla_z(x)) - 40 - 900 * random.random() ** 1.5
    w, d, y, al = random.uniform(7, 12), random.uniform(7, 12), alto_en(x, z), random.choice((13, 16, 19, 22)); caja('T', random.choice(PISOS), x - w, x + w, z - d, z + d, y - 4, y + al, techo=random.choice(AZOTEAS), baldosa=12.8)
print('CIUDAD', n_ed, round(time.time() - H.E.t0, 1), 's')

# --- lo que se reconoce desde arriba: la torre de la OTE, la Rotonda, el arco, Santa Sofía y las murallas
ox, oz = centro_de(DATOS['sitios']['ote'][0]); oy = alto_en(ox, oz)
torno('T', HORMIGON, en(ox, oz, oy), [(7.0, 0.0), (5.0, 12.0), (4.2, 46.0), (10.5, 50.0), (11.0, 56.0), (6.0, 58.0), (3.0, 62.0), (2.4, 70.0), (0.5, 76.0)], lados=16, tapas=(False, False))
rx, rz = centro_de(DATOS['sitios']['rotonda'][0]); ry = alto_en(rx, rz)
torno('T', LADRILLO, en(rx, rz, ry - 2), [(15.0, 0.0), (15.0, 18.0), (13.0, 19.0), (12.4, 26.0)], lados=22, u_rep=12, v_m=6.0, tapas=(False, False)); torno('T', TEJA, en(rx, rz, ry + 24), [(13.2, 0.0), (0.0, 5.0)], lados=22, u_rep=10, v_m=6.0, tapas=(False, False))
torno('T', LADRILLO, en(rx - 20, rz + 8, ry - 2), [(1.9, 0.0), (1.5, 26.0), (2.2, 27.0), (1.2, 28.0), (1.2, 33.0), (0.0, 38.0)], lados=8, tapas=(False, False))
ax_, az__ = centro_de(DATOS['sitios']['arco'][0]); ay = alto_en(ax_, az__)
for dx in (-10.5, -3.6, 3.6, 10.5): caja('T', F_PLAZA, ax_ + dx - 2.2, ax_ + dx + 2.2, az__ - 2.8, az__ + 2.8, ay - 1, ay + 8.5)
caja('T', LADRILLO, ax_ - 12.7, ax_ + 12.7, az__ - 2.8, az__ + 2.8, ay + 8.5, ay + 12.5, baldosa=6)
p = [tuple(q) for q in DATOS['sitios']['sofia'][0]][:-1]; sx, sz = centro_de(p); sy = alto_en(sx, sz); prisma('T', LADRILLO, p, sy - 2, sy + 13.0, techo=TEJA, baldosa=6.0); torno('T', LADRILLO, en(sx, sz, sy + 13), [(7.5, 0.0), (7.5, 5.0)], lados=14, u_rep=8, v_m=6, tapas=(False, False)); torno('T', TEJA, en(sx, sz, sy + 18), [(8.0, 0.0), (6.0, 2.2), (0.0, 3.8)], lados=14, u_rep=6, v_m=6, tapas=(False, False))
for m_ in DATOS['muros']:
    l = trocea([tuple(q) for q in m_], 14.0)
    if sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(l, l[1:])) < 14: continue
    ys = alturas(np.array([q[0] for q in l]), np.array([q[1] for q in l]))
    for k, ((a, b), ya, yb) in enumerate(zip(zip(l, l[1:]), ys, ys[1:])):
        if not seve(*a): continue
        lg = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0; nx, nz = (b[1] - a[1]) / lg * 1.2, -(b[0] - a[0]) / lg * 1.2
        for s in (1, -1): cara('T', MURALLA, [P(a[0] + nx * s, a[1] + nz * s, ya - 3), P(b[0] + nx * s, b[1] + nz * s, yb - 3), P(b[0] + nx * s, b[1] + nz * s, yb + 8.5), P(a[0] + nx * s, a[1] + nz * s, ya + 8.5)], hacia=V((nx * s, -nz * s, 0)), baldosa=8)
        cara('T', MURALLA, [P(a[0] + nx, a[1] + nz, ya + 8.5), P(b[0] + nx, b[1] + nz, yb + 8.5), P(b[0] - nx, b[1] - nz, yb + 8.5), P(a[0] - nx, a[1] - nz, ya + 8.5)], hacia=ARRIBA, baldosa=8)
        if k % 4 == 0: caja('T', MURALLA, a[0] - 4.0, a[0] + 4.0, a[1] - 4.0, a[1] + 4.0, ya - 3, ya + 13.0, baldosa=8)

# --- los árboles de las calles, los parques y los pinares de Seij Su --------------------------------
sitios = [tuple(q) for q in DATOS['arboles']]; lejos_ = []
for lista, dens, donde in ((DATOS['parques'], 95.0, sitios), (DATOS['arboleda'], 190.0, lejos_)):
    for p in lista:
        p = [tuple(q) for q in p]; x0, x1, z0, z1 = caja_de(p)
        for _ in range(int(min(900, (x1 - x0) * (z1 - z0) / dens))):
            x, z = random.uniform(x0, x1), random.uniform(z0, z1)
            if dentro_de(p, x, z) and vn(x / 24.0, z / 24.0) > 0.34: donde.append((x, z))
for _ in range(150): sitios.append((random.uniform(4.0, 84.0), random.uniform(-474.0, -270.0)))
def libre (x, z): return seve(x, z, 24.0) and not cerca_gn(x, z) and x < float(orilla_x(z)) - 8 and not dentro_de(REAL, x, z) and not dentro_de(NACIONAL, x, z) and math.hypot(x - AX, z - AZ) > 14 and not (70 < x < 80 and -262 < z < -218)
buenos = [q for q in sitios if libre(*q)]; random.shuffle(buenos); buenos = buenos[:1000]; monte = [q for q in lejos_ if seve(*q, 22.0)]; random.shuffle(monte); monte = monte[:450]
YB = alturas(np.array([q[0] for q in buenos + monte]), np.array([q[1] for q in buenos + monte]))
for k, ((x, z), y) in enumerate(zip(buenos + monte, YB)):
    if k >= len(buenos): rr = random.uniform(4.0, 7.0); copa('T', random.choice(PINOS), x, z, float(y) + rr * 0.9, rr, rr * 0.9, sub=1, baila=0.2)
    elif random.random() < 0.72: tilo('T', x, z, float(y), random.uniform(0.95, 1.4), cerca=math.hypot(x - 20, z + 100) < 230)
    else: rr = random.uniform(2.4, 3.6); al = random.uniform(5.0, 8.0); barra('T', TRONCO, P(x, z, float(y) - 0.5), P(x + 0.4, z, float(y) + al), 0.4); copa('T', random.choice(PINOS), x, z, float(y) + al, rr, rr * 0.55, sub=1, baila=0.16); copa('T', random.choice(PINOS), x + 1.5, z + 0.8, float(y) + al - 0.7, rr * 0.7, rr * 0.4, sub=1, baila=0.16)
print('ARBOLES', len(buenos), len(monte), round(time.time() - H.E.t0, 1), 's')

def boveda (radio, na=64, ne=12):
    """La cúpula del cielo con la imagen en espejo a un lado y a otro del eje: el doble de fina delante, y sin costura."""
    p = lambda i, j: (lambda az, el: P(radio * math.cos(el) * math.sin(az), -60.0 - radio * math.cos(el) * math.cos(az), radio * math.sin(el)))(2 * math.pi * i / na, math.radians(-5 + 95 * j / ne))
    u = lambda i: 0.0015 + 0.997 * abs(1 - (i / na) * 2); w = lambda j: max(0.0, (-5 + 95 * j / ne) / 90)
    for i in range(na):
        for j in range(ne): cara('CP', CIELO, [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)], uvs=[(u(i), w(j)), (u(i + 1), w(j)), (u(i + 1), w(j + 1)), (u(i), w(j + 1))])
boveda(9300.0)

# ==================================================================================
# 6. HORNEAR Y EXPORTAR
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
    exportes=[('lugar-salonica', ['P', 'E', 'GN', 'EV', 'EP']), ('lugar-salonica-ciudad', ['C', 'G', 'T', 'CP'])],
    # El cielo de Blender pesa mucho: a 0,55 (lo de los otros mapas de día) la luz
    # que salía era AZUL hasta al sol (0,44 / 0,52 / 0,62 de media) y el paseo, de
    # un gris frío de día nublado. Sol fuerte y algo dorado, cielo muy flojo: la
    # luz al sol queda neutra tirando a cálida y la sombra, azulada.
    sol_hacia=SOL, sol_color=(1.0, 0.86, 0.66), sol_fuerza=7.5, cielo_fuerza=0.12, cielo_altura=42, cielo_giro=150,
    escala=0.62, satura=0.9, no_alumbran=('CP',), suaves=('sierra', 'plano-salonica', 'ciudad-lejos'), fundir=True)
