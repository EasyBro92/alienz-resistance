# Marsella: el Vieux-Port, hecho en Blender (03/10/2026).
#   blender -b -P herramientas/blender/lugar_marsella.py              (entero)
#   blender -b -P herramientas/blender/lugar_marsella.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_marsella.py -- --reusar  (retocar la luz)
#
# Isidro eligió: se juega EN EL MUELLE, los alienz DESEMBARCAN DEL MAR y por la
# MAÑANA con sol. Con la misma receta que Madrid y Valencia (horneado.py).
#
# Cómo es de verdad: el puerto viejo es un rectángulo de agua de unos 900 × 300 m
# abierto al oeste, lleno de veleros amarrados a pantalanes. Aquí se juega en el
# Quai du Port (el muelle norte), mirando hacia la bocana (oeste):
#   · a la IZQUIERDA el agua del puerto con los barcos amarrados de popa al muelle;
#   · a la DERECHA el paseo con terrazas y las fachadas de Pouillon, de piedra clara
#     con soportales, y el Hôtel de Ville;
#   · al FONDO, una dársena donde han varado tres barcazas alienígenas con la rampa
#     echada sobre el muelle: de ahí bajan;
#   · más allá (solo en el vuelo): el fuerte Saint-Jean y el MuCEM en la bocana, la
#     catedral de La Major, el fuerte Saint-Nicolas enfrente, el muelle de Rive
#     Neuve al otro lado del agua y, en lo alto de su colina, Notre-Dame de la
#     Garde con la Bonne Mère dorada. A la espalda, el Quai des Belges con la
#     Ombrière, la marquesina de espejo.
#
# DADO LA VUELTA (03/10). Isidro, después de verlo: «quiero invertir de dónde
# vienen los aliens por el lado que vienen los soldados, lo mismo para los
# soldados; la antena tiene que quedar a un lado, pero bien integrada en el mar,
# junto a alguna barca, sin que se traspasen». Así que el guion sigue escrito
# como arriba (x = la derecha mirando a la bocana, z hacia el este), pero todo
# gira media vuelta alrededor de z = VUELTA (`dar_la_vuelta`): en el juego se
# mira al ESTE, al fondo del puerto, con la bocana y el mar a la espalda de los
# soldados; el agua queda a la DERECHA y las fachadas a la IZQUIERDA. Las
# barcazas han varado en la esquina del Quai des Belges, al fondo, y la antena
# va en una barcaza alienígena amarrada de popa al muelle entre los barcos.
# Cuentas: juego (x, z) = guion (-x, 2·VUELTA - z).
#
# Jugando, en un móvil en vertical, solo cabe hasta x ≈ 12 a mitad del campo y 20
# al fondo, y nada alto a lo lejos: Notre-Dame no se ve desde el muelle (está
# demasiado lejos y demasiado arriba para el encuadre); la enseña el vuelo.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
import vida, autos, mathutils

SOL = (-0.45, 0.52, 0.75)               # mañana: del este y algo del sur (en el guion, sin girar)
VUELTA = -50.0
dar_la_vuelta(VUELTA)
SOL_JUEGO = (-SOL[0], SOL[1], -SOL[2])  # el mismo sol visto desde el juego: de frente y por la derecha
iniciar('marsella', 1599, eje=(-60.0, -150.0), encendidas=0.0, reflejo=(0.05, 0.1, 0.18))

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
def tex_postigos (nombre, base, postigo, plantas_bajo=False):
    """Fachada marsellesa: piedra clara, ventanas altas con contraventanas de
    color, algunas cerradas, y balcones de hierro."""
    a = lienzo(512, 512, base) + ruido(512, 512, 0.05)[..., None]
    for f in range(4):
        for c in range(4):
            x0, y0 = c * 128, f * 128
            cris = np.array((0.08, 0.1, 0.13)) * (0.8 + 0.5 * random.random())
            v = a[y0 + 16:y0 + 104, x0 + 40:x0 + 88]
            v[:] = (0.86, 0.84, 0.8)                                  # el marco
            grad = np.linspace(1.6, 0.8, 80, dtype=np.float32)[:, None, None]
            v[4:-4, 4:-4] = np.clip(cris * grad + np.array(H.E.reflejo) * (grad - 0.8), 0, 1)
            cerrada = random.random()
            pc = np.array(postigo) * (0.85 + 0.3 * random.random())
            if cerrada < 0.3:                                       # cerrada del todo
                v[2:-2, 2:-2] = pc
                for k in range(8, 84, 6):
                    v[k:k + 1, 2:-2] *= 0.7                          # las lamas
            else:
                for lado in (0, 1):                                  # abiertas, a los lados
                    x = x0 + (16 if lado == 0 else 90)
                    a[y0 + 16:y0 + 104, x:x + 22] = pc
                    for k in range(y0 + 20, y0 + 100, 6):
                        a[k:k + 1, x:x + 22] *= 0.72
            if random.random() < 0.45:                              # balcón de hierro
                a[y0 + 98:y0 + 101, x0 + 30:x0 + 98] = (0.1, 0.1, 0.11)
                for k in range(x0 + 30, x0 + 98, 5):
                    a[y0 + 80:y0 + 101, k:k + 1] = (0.1, 0.1, 0.11)
                a[y0 + 101:y0 + 106, x0 + 26:x0 + 102] = np.array(base) * 0.75
            a[y0 + 104:y0 + 108, x0 + 36:x0 + 92] = np.array(base) * 0.8   # el alféizar
        a[f * 128 + 124:f * 128 + 128] = np.array(base) * 0.85        # la imposta
    return guardar(nombre, a)

def tex_tiendas ():
    """El fondo de los soportales de Pouillon: escaparates con su rótulo y la
    puerta, cuatro tiendas por baldosa, cada una de un color."""
    a = lienzo(256, 512, (0.74, 0.69, 0.6)) + ruido(256, 512, 0.04)[..., None]
    for c in range(4):
        x0 = c * 128
        rot = np.array(random.choice([(0.55, 0.12, 0.1), (0.12, 0.25, 0.4), (0.15, 0.3, 0.2), (0.2, 0.18, 0.16), (0.6, 0.45, 0.15)]))
        a[30:62, x0 + 8:x0 + 120] = rot                                         # el rótulo
        a[36:56, x0 + 20:x0 + 108] = rot * 1.6                                  # las letras, a bulto
        a[70:246, x0 + 8:x0 + 120] = (0.2, 0.19, 0.18)                          # el marco
        vid = np.linspace(0.75, 0.35, 168, dtype=np.float32)[:, None, None] * np.array((0.55, 0.5, 0.4))
        a[74:242, x0 + 12:x0 + 82] = vid                                        # el escaparate con luz
        a[74:242, x0 + 88:x0 + 116] = (0.1, 0.09, 0.08)                         # la puerta
    a[246:] = (0.52, 0.5, 0.46)
    return guardar('tiendas', a)

def tex_soportal ():
    """Los soportales de la planta baja: arcos oscuros con escaparates."""
    a = lienzo(256, 512, (0.78, 0.72, 0.6)) + ruido(256, 512, 0.04)[..., None]
    yy, xx = np.mgrid[0:256, 0:512]
    for c in range(4):
        cx = c * 128 + 64
        dentro = ((np.abs(xx - cx) < 46) & (yy > 70)) | (((xx - cx) ** 2 + (yy - 70) ** 2) < 46 ** 2)
        a[dentro] = (0.13, 0.12, 0.11)
        a[(np.abs(xx - cx) < 34) & (yy > 120) & (yy < 236)] = (0.62, 0.5, 0.36)   # el escaparate con luz
    a[236:] = (0.6, 0.56, 0.5)
    return guardar('soportal', a)

def tex_agua ():
    Hh = W = 256
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    u, v = xx / W, yy / Hh
    onda = np.zeros((Hh, W), np.float32)
    for fx, fy, f in ((4, 1, 0.0), (7, 3, 1.3), (11, 2, 2.1)):
        onda += np.sin(2 * np.pi * (u * fx + v * fy) + f + 1.2 * np.sin(2 * np.pi * (u * fy * 2 - v * fx)))
    brillo = np.clip(onda / 3, -1, 1)
    a = np.stack([0.07 + 0.05 * brillo, 0.3 + 0.08 * brillo, 0.38 + 0.1 * brillo], axis=-1)
    a += (np.clip(brillo - 0.75, 0, 1) * 1.6)[..., None] * np.array((0.6, 0.7, 0.75))
    return guardar('agua', a, 88)

def tex_losa ():
    """La piedra clara del muelle, en losas grandes."""
    a = lienzo(256, 256, (0.72, 0.68, 0.61)) + ruido(256, 256, 0.09)[..., None]
    for i in range(4):
        for j in range(4):                        # losas de dos tamaños, a matajunta
            x0 = j * 64 + (32 if i % 2 else 0)
            for x in (x0, x0 + 64):
                a[i * 64:(i + 1) * 64, x % 256:(x % 256) + 64] *= 0.94 + 0.08 * random.random()
    a[::64] *= 0.8; a[1::64] *= 0.9
    for i in range(4):
        a[i * 64:(i + 1) * 64, (i % 2) * 32::64] *= 0.82
    for _ in range(40):                           # manchas y desgaste
        x, y = random.randint(0, 240), random.randint(0, 240)
        a[y:y + random.randint(4, 14), x:x + random.randint(4, 14)] *= 0.9
    return guardar('losa', a)

def tex_rayado (nombre, a_col, b_col, franja=16):
    """Piedra a franjas (La Major, Notre-Dame): verde de Florencia y blanca de Calissanne."""
    a = lienzo(256, 256, a_col) + ruido(256, 256, 0.04)[..., None]
    for y in range(0, 256, franja * 2):
        a[y:y + franja] = np.array(b_col) + ruido(franja, 256, 0.04)[..., None]
    return guardar(nombre, a)

def tex_celosia ():
    """La piel del MuCEM: celosía de hormigón oscuro con huecos de formas de ramas."""
    a = lienzo(256, 256, (0.28, 0.25, 0.22))
    rng = H.E.rng
    for _ in range(140):
        x, y = rng.integers(0, 256, 2)
        r = rng.integers(4, 11)
        yy, xx = np.ogrid[-r:r, -r:r]
        m = (xx ** 2 + (yy * 1.6) ** 2) < r * r
        ys, xs = (np.arange(-r, r) + y) % 256, (np.arange(-r, r) + x) % 256
        sub = a[np.ix_(ys, xs)]
        sub[m] = (0.08, 0.08, 0.09)
        a[np.ix_(ys, xs)] = sub
    return guardar('celosia', a)

LOSA = material('losa', tex_losa(), rug=0.85)
LOSA_GRIS = material('losa-gris', imagen_de(LOSA), tinte=0xa9a59e, rug=0.85)
GRANITO = material('granito', de_polyhaven('cobblestone_floor_04', 512, 0x8d8a85), rug=0.8)
SILLAR = material('sillar', de_polyhaven('sandstone_blocks_08', 512, 0xcdb48c), rug=0.9)
SILLAR_OSCURO = material('sillar-oscuro', imagen_de(SILLAR), tinte=0xb39a7a, rug=0.9)
ROCA = material('roca', de_polyhaven('rock_face_03', 512, 0xb9b1a3), rug=0.95)
MONTE = material('monte', de_polyhaven('sparse_grass', 512, 0x7c7f5f), rug=1.0)
AGUA = material('agua', tex_agua(), rug=0.1)
CALZADA = material('calzada', tex_calzada(), rug=0.95)
ACERA = material('acera', de_polyhaven('pavement_02', 512, 0xa49d92), rug=0.9)
TEJA = material('teja', de_polyhaven('ceramic_roof_01', 512, 0xa8583a, contraste=0.9), rug=0.9)
AZOTEA = material('azotea', tex_azotea((0.52, 0.47, 0.42)))
SOPORTAL = material('soportal', tex_soportal())
TIENDAS = material('tiendas', tex_tiendas())
TECHO_SOPORTAL = material('techo-soportal', color=(0.55, 0.52, 0.47), rug=0.9)
PINTURA = material('pintura-calle', color=(0.86, 0.86, 0.83), rug=0.8)
CHAPAS = [material(f'chapa-coche-{i}', color=c, rug=0.35) for i, c in enumerate([(0.85, 0.85, 0.84), (0.1, 0.1, 0.11), (0.55, 0.57, 0.6), (0.5, 0.08, 0.07), (0.12, 0.2, 0.42), (0.85, 0.85, 0.84)])]
BUS = material('bus-rtm', color=(0.9, 0.9, 0.88), rug=0.4)
BUS_FRANJA = material('bus-franja', color=(0.1, 0.35, 0.62), rug=0.4)
# Lo de la guerra (Isidro: «pequeños detalles como si hubiera habido una guerra
# en esta zona: un poco de humo, alguna cosa rota»).
CARBON = material('carbon', color=(0.06, 0.055, 0.05), rug=0.95)
OXIDO = material('oxido', color=(0.2, 0.1, 0.055), rug=0.95)
HOLLIN = material('hollin', color=(0.07, 0.06, 0.05), alfa=0.42)   # a capas: más oscuro hacia el centro
MANCHA = material('mancha-aceite', color=(0.03, 0.05, 0.06))
BRASA = material('brillo-brasa', color=(1.0, 0.42, 0.08), emite=3.0)
SACO = material('saco', color=(0.55, 0.49, 0.36), rug=1.0)
F_POUILLON = material('f-pouillon', tex_postigos('pouillon', (0.83, 0.77, 0.65), (0.42, 0.36, 0.3)))
F_PISOS = [material(f'f-pisos-{i}', tex_postigos(f'pisos-{i}', b, p)) for i, (b, p) in enumerate([
    ((0.86, 0.74, 0.55), (0.3, 0.45, 0.38)), ((0.9, 0.84, 0.72), (0.35, 0.47, 0.6)),
    ((0.8, 0.62, 0.44), (0.55, 0.32, 0.22)), ((0.88, 0.8, 0.66), (0.62, 0.62, 0.58))])]
F_AYUNTAMIENTO = material('f-ayuntamiento', tex_crema('ayuntamiento', (0.85, 0.8, 0.7), balcon=0.2))
RAYADO = material('rayado', tex_rayado('rayado', (0.87, 0.84, 0.76), (0.3, 0.38, 0.3)), rug=0.7)
CELOSIA = material('celosia', tex_celosia(), rug=0.9)
VIDRIO = material('vidrio', color=(0.1, 0.13, 0.16), rug=0.2)
ORO = material('oro', color=(0.95, 0.72, 0.28), rug=0.3)
ESPEJO = material('espejo', color=(0.82, 0.84, 0.86), rug=0.15)
MADERA = material('madera', color=(0.42, 0.32, 0.22), rug=0.8)
METAL = material('metal', color=(0.2, 0.21, 0.22), rug=0.5)
MASTIL = material('mastil', color=(0.82, 0.83, 0.85), rug=0.4)
CASCOS = [material(f'casco-{i}', color=c, rug=0.4) for i, c in enumerate([(0.93, 0.93, 0.92), (0.93, 0.93, 0.92), (0.9, 0.9, 0.88), (0.1, 0.17, 0.32), (0.6, 0.12, 0.1), (0.2, 0.32, 0.4)])]
CUBIERTA = material('cubierta-barco', color=(0.6, 0.48, 0.34), rug=0.7)
FONDOS = [material(f'fondo-barco-{i}', color=c, rug=0.6) for i, c in enumerate([(0.42, 0.09, 0.08), (0.08, 0.11, 0.2), (0.07, 0.07, 0.08)])]
VERDUGO = material('verduguillo', color=(0.22, 0.2, 0.19), rug=0.5)
TECA_OSCURA = material('teca-oscura', color=(0.42, 0.33, 0.24), rug=0.8)
DEFENSA = material('defensa', color=(0.14, 0.24, 0.52), rug=0.5)
CABO = material('cabo', color=(0.78, 0.72, 0.6), rug=0.9)
# 20/12 (Isidro: «de fondo hay como cascadas extrañas»): la jarcia de los
# veleros era blanca como el mástil, y jugando, con la punta del mástil fuera del
# cuadro, eran rayas blancas bajando en diagonal sobre el agua. El cable de verdad
# es de acero oscuro y casi no se ve.
JARCIA = material('jarcia', color=(0.045, 0.045, 0.05), rug=0.5)
NEGRO_BARCO = material('negro-barco', color=(0.08, 0.08, 0.09), rug=0.4)
LONA = [material(f'lona-{i}', color=c, rug=0.9) for i, c in enumerate([(0.9, 0.9, 0.86), (0.75, 0.2, 0.15), (0.2, 0.4, 0.55), (0.9, 0.8, 0.3)])]
CHAPA_ALIEN = material('chapa-alien', color=(0.13, 0.15, 0.14), rug=0.5)
CHAPA_ALIEN_2 = material('chapa-alien-2', color=(0.2, 0.23, 0.21), rug=0.5)
LUZ_ALIEN = material('brillo-alien', color=(0.45, 1.0, 0.55), emite=4.0)
NEGRO = material('negro', color=(0.02, 0.025, 0.02))
FAROLA = material('brillo-farola', color=(1.0, 0.86, 0.6), emite=1.5)
HOJAS = [material(f'hojas-{i}', color=c, rug=1.0) for i, c in enumerate([(0.17, 0.3, 0.11), (0.22, 0.34, 0.13), (0.27, 0.38, 0.15)])]
TRONCO = material('tronco', color=(0.35, 0.29, 0.22))
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.82, 0.88, 0.94)), (0.07, (0.74, 0.84, 0.95)), (0.25, (0.48, 0.69, 0.93)), (0.6, (0.26, 0.5, 0.86)), (1.0, (0.15, 0.36, 0.75))],
    (SOL[0], SOL[2]), 0.35, (0.28, 0.24, 0.16), ((1.0, 1.0, 1.0), (0.92, 0.94, 0.98)), cuanta_nube=0.25), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. LO QUE RODEA AL CAMPO (se ve toda la partida)
# ==================================================================================
# Grupos: S el muelle (luz del juego) · E lo cercano con mapa de luz · EV lo fino
# cercano (barcos, farolas, bolardos) · EP lo que no lleva luz (el agua, la
# bodega negra). Y para el vuelo: C, G, T y CP.
config_suelo(-1600, 1600, -1700, 1300, (-360, 260), (-560, 260))
# Como es el Quai du Port de verdad, del agua a las casas: el muelle ancho de
# losas claras (donde se juega), el bordillo, la calzada de dos carriles con su
# tráfico, la acera con las terrazas y los soportales de Pouillon, de pilares
# cuadrados, con las tiendas al fondo.
ORILLA = -8.4                            # el canto del agua
CALLE0, CALLE1 = 9.4, 16.4               # la calzada: dos carriles de 3,5
FX = 19.5                                # la línea de los pilares de los soportales
HONDO = 3.2                              # lo que se mete el soportal hasta las tiendas
DERECHA = FX - 2.0
# El muelle: Z_FONDO es donde acaba por el lado de las barcazas (en el juego,
# z = -124, el fondo) y Z_ATRAS donde deja de verse jugando (a la espalda de la
# cámara); más allá sigue, solo para el vuelo, hasta el fuerte Saint-Jean.
Z_FONDO, Z_ATRAS, Z_BOCANA = 24.0, -140.0, -400.0
AGUA_Y = -1.6

# --- el muelle: losas claras, cenefa de granito y el canto de piedra -------------------
# 15/12: el muelle donde se juega, pintado de una pieza (pista.py). Era la losa de
# 4 m repetida y de lejos se veía la repetición (Isidro: «trozos sin detalle, como
# plano»). Ahora: caliza clara a matajunta, cada losa de su tono, las argollas y el
# verdín junto al canto, manchas de gasoil, charcos y grietas. En coordenadas del
# GUION (luego se da la vuelta): los alienz vienen de Z_FONDO, así que el rastro
# va aparte (`rastro=0`).
from pista import pista_viva
PISTA, uv_p = pista_viva(
    'pista', ORILLA + 1.0, 9.0, Z_ATRAS, Z_FONDO, kpx=21.0, losa=(1.3, 0.65),
    tonos=((1.0, 0.98, 0.95), (1.05, 1.0, 0.92), (0.92, 0.9, 0.87), (0.97, 0.94, 0.9), (1.08, 1.05, 1.0)),
    foto=('concrete_floor_worn_001', 0xb4afa6), foto2=('pavement_02', 0xb2ab9f), junta_color=(0.42, 0.39, 0.34),
    hojas=([(0.3, 0.36, 0.22), (0.36, 0.4, 0.26), (0.26, 0.3, 0.2)], [(ORILLA + 1.0, ORILLA + 1.5)]),
    charcos=[(-2.6, -12.0, 1.3, 0.8), (3.8, -58.0, 0.9, 1.5), (-4.4, -96.0, 1.4, 0.9)],
    manchas=70, grietas=26, rastro=0, pisadas=16, semilla=3)
rect('S', PISTA, ORILLA + 1.0, 9.0, Z_ATRAS, Z_FONDO, 0.0,
     uvs=[uv_p(ORILLA + 1.0, Z_FONDO), uv_p(9.0, Z_FONDO), uv_p(9.0, Z_ATRAS), uv_p(ORILLA + 1.0, Z_ATRAS)])
rect('S', GRANITO, ORILLA, ORILLA + 1.0, Z_ATRAS, Z_FONDO, 0.0, baldosa=3.0)    # la cenefa del canto
rect('S', GRANITO, 9.0, CALLE0, Z_ATRAS, Z_FONDO, 0.0, baldosa=3.0)            # el bordillo
uv_calle = lambda x0, x1, z0, z1: [((x - CALLE0) / 3.5, zz / 12) for x, zz in ((x0, z1), (x1, z1), (x1, z0), (x0, z0))]
rect('S', CALZADA, CALLE0, CALLE1, Z_ATRAS, Z_FONDO, 0.0, uvs=uv_calle(CALLE0, CALLE1, Z_ATRAS, Z_FONDO))
rect('S', LOSA_GRIS, CALLE1, FX + HONDO, Z_ATRAS, Z_FONDO, 0.0, baldosa=4.0)    # la acera y el suelo del soportal
# 20/12 (Isidro: «la zona donde empieza la partida se ve claramente delimitada»):
# el muelle seguía hacia la bocana con otra losa, gris y en baldosas de 4 m, y
# desde la llegada se veía la raya donde empezaba lo pintado. Sigue con la misma
# piedra (la textura del muelle, repetida a lo largo).
rect('S', PISTA, ORILLA + 1.0, 9.0, Z_BOCANA, Z_ATRAS, 0.0,
     uvs=[uv_p(ORILLA + 1.0, Z_ATRAS), uv_p(9.0, Z_ATRAS), uv_p(9.0, Z_BOCANA), uv_p(ORILLA + 1.0, Z_BOCANA)])
suelo('GN', GRANITO, ORILLA, ORILLA + 1.0, Z_BOCANA, Z_ATRAS, 0.0, 3.0)
suelo('GN', LOSA_GRIS, 9.0, 60, Z_BOCANA, Z_ATRAS, 0.0, 4.0)
suelo('GN', LOSA_GRIS, 9.0, 60, Z_FONDO, 75, 0.0, 4.0)                          # junto a la dársena
suelo('GN', LOSA, -175, 60, 75, 122, 0.0, 4.0)                                  # la explanada del Quai des Belges
# La calzada sigue por detrás de la cámara hacia la bocana y, por el fondo, junto a
# la dársena hasta el Quai des Belges, donde tuerce delante de sus casas.
suelo('GN', CALZADA, CALLE0, CALLE1, Z_BOCANA, Z_ATRAS, 0.02, carriles=(CALLE0, 3.5, 'z'))
suelo('GN', CALZADA, CALLE0, CALLE1, Z_FONDO, 108, 0.02, carriles=(CALLE0, 3.5, 'z'))
suelo('GN', CALZADA, -175, CALLE1, 108, 119, 0.02, carriles=(108, 5.5, 'x'))
# El fondo del juego: el suelo de la ciudad que asoma detrás del Quai des Belges.
suelo('GN', ACERA, -175, 200, 119, 400, -0.01, 6.0)

# El muro del muelle, del agua al canto, y los de la dársena del fondo.
def muro (grupo, x, z0, z1):
    cara(grupo, SILLAR_OSCURO, [P(x, z0, AGUA_Y), P(x, z1, AGUA_Y), P(x, z1, 0), P(x, z0, 0)], hacia=V((-1, 0, 0)), baldosa=3)
muro('E', ORILLA, Z_ATRAS, Z_FONDO)
muro('C', ORILLA, Z_BOCANA, Z_ATRAS)
muro('E', 9.0, Z_FONDO, 75)
cara('E', SILLAR_OSCURO, [P(ORILLA, Z_FONDO, AGUA_Y), P(9.0, Z_FONDO, AGUA_Y), P(9.0, Z_FONDO, 0), P(ORILLA, Z_FONDO, 0)], hacia=V((0, -1, 0)), baldosa=3)
cara('E', SILLAR_OSCURO, [P(-175, 75, AGUA_Y), P(9.0, 75, AGUA_Y), P(9.0, 75, 0), P(-175, 75, 0)], hacia=V((0, 1, 0)), baldosa=3)

# --- el agua: todo el puerto y la dársena del fondo ---------------------------------
rect('EP', AGUA, -175, ORILLA, -470, 75, AGUA_Y, baldosa=18.0)
rect('EP', AGUA, ORILLA, 9.0, Z_FONDO, 75, AGUA_Y, baldosa=18.0)

# --- la nave alienígena, varada en la dársena con la boca abierta -------------------
# 20/12 (Isidro: «sigo sin ver de dónde salen los alienz, hay como tres estructuras
# extrañas»). Eran tres barcazas de cajas grises (costados de 3,6 m y una torre a
# popa) que desde la cámara parecían búnkeres; y las dos del muelle se tocaban
# justo en el eje, que es por donde nacen los alienz (a ±1,5 m del centro): salían
# de la junta entre las dos. Ahora es UNA nave en el centro de la dársena, de
# casco orgánico (un caparazón de quitina con su cresta, costillas que brillan y
# la popa en punta) y la BOCA abierta hacia los soldados: dientes en el borde, el
# interior verde y el suelo encendido, y la rampa echada sobre el muelle. Los
# alienz nacen dentro y se les ve salir por la boca. La otra, más pequeña, llega
# por el agua a la derecha. Sin azar: no mueve nada de lo que se sortea después.
# La quitina, con la roca de Poly Haven teñida de violeta casi negro: lisa salía
# azul marino, de dibujo animado. Dentro, oscuro y con anillos de luz que dan
# fondo: con el suelo verde claro de la primera prueba la boca era una mancha
# verde lisa y los alienz, verdes también, no se distinguían contra ella.
QUITINA = material('quitina', de_polyhaven('rock_face_03', 512, 0x2b2430, contraste=1.0), rug=0.35)
BOCA_DENTRO = material('boca-dentro', color=(0.008, 0.045, 0.018))
BOCA_SUELO = material('brillo-boca', color=(0.04, 0.2, 0.07), emite=1.2)
DIENTE = material('diente', color=(0.55, 0.5, 0.38), rug=0.6)

def nave_boca (cx, z0, largo, ancho, alto, n_t=16, n_a=18, rampa=True):
    """La boca en z0 (sobre el canto del muelle), el casco hacia el fondo (+z)."""
    yb = AGUA_Y - 0.5
    def seccion (t, k=1.0):
        w = ancho / 2 * max(0.0, math.sin(math.pi * (0.25 + 0.75 * t))) ** 0.6
        ht = alto * (0.95 + 0.3 * math.sin(math.pi * t)) * (1 - t ** 4)
        pts = []
        for j in range(n_a + 1):
            a = math.pi * j / n_a
            c, s_ = math.cos(a), math.sin(a)
            x = w * math.copysign(abs(c) ** 0.7, c)
            y = ht * s_ ** 0.8 + 0.55 * ht / alto * math.exp(-(c / 0.16) ** 2)   # la cresta
            pts.append((cx + x * k, yb + y * k))
        return pts, w, ht
    secs = [(z0 + largo * i / n_t,) + seccion(i / n_t) for i in range(n_t + 1)]
    dentro = [(z0 + largo * i / n_t,) + seccion(i / n_t, 0.97) for i in range(n_t + 1)]
    ay, zc = yb + 0.3 * alto, z0 + largo * 0.45
    def lado (grupo, mat, tabla, signo):
        for i in range(n_t):
            za, pa, _, _ = tabla[i]
            zb, pb, _, _ = tabla[i + 1]
            for j in range(n_a):
                q = [(pa[j], za), (pa[j + 1], za), (pb[j + 1], zb), (pb[j], zb)]
                gx = sum(x for (x, _), _ in q) / 4; gy = sum(y for (_, y), _ in q) / 4; gz = sum(z for _, z in q) / 4
                d = (gx - cx, gy - ay, (gz - zc) * 0.6)
                pts = [P(x, z, y) for (x, y), z in q]
                if (pts[0] - pts[1]).length < 1e-4 and (pts[2] - pts[3]).length < 1e-4:
                    continue
                cara(grupo, mat, pts, hacia=V((signo * d[0], -signo * d[2], signo * d[1])), baldosa=3)
    lado('EV', QUITINA, secs, 1)
    lado('EP', BOCA_DENTRO, dentro, -1)
    # el frente por debajo de la cubierta, cerrado (la boca empieza en el suelo)
    w0 = secs[0][2]
    cara('EV', QUITINA, [P(cx - w0, z0, yb), P(cx + w0, z0, yb), P(cx + w0, z0, 0.0), P(cx - w0, z0, 0.0)], hacia=V((0, 1, 0)), baldosa=3)
    # el suelo de dentro, encendido, hasta donde el caparazón aún es alto
    def ancho_suelo (w, ht):
        s_ = min(1.0, (-yb / ht) ** (1 / 0.8))
        return w * math.sqrt(max(0.0, 1 - s_ * s_)) ** 0.7 * 0.94
    for i in range(int(n_t * 0.85)):
        za, _, wa, ha = secs[i]
        zb, _, wb, hb = secs[i + 1]
        a, b = ancho_suelo(wa, ha), ancho_suelo(wb, hb)
        cara('EP', BOCA_SUELO, [P(cx - a, za, 0.02), P(cx + a, za, 0.02), P(cx + b, zb, 0.02), P(cx - b, zb, 0.02)], hacia=ARRIBA)
    # el borde de la boca, que brilla, y sus dientes apuntando hacia dentro
    borde = [(x, y) for x, y in secs[0][1] if y > 0.1]
    for (xa, ya), (xb, yb_) in zip(borde, borde[1:]):
        barra('EP', LUZ_ALIEN, P(xa, z0 - 0.05, ya), P(xb, z0 - 0.05, yb_), 0.14)
    my = sum(y for _, y in borde) / len(borde) * 0.6
    for k in range(1, len(borde) - 1, 1):
        x, y = borde[k]
        dx, dy = cx - x, my - y
        dl = math.hypot(dx, dy) or 1
        punta = P(x + dx / dl * 0.75, z0 - 0.45, y + dy / dl * 0.75)
        tx, ty = -dy / dl * 0.22, dx / dl * 0.22
        b1, b2, b3 = P(x + tx, z0 - 0.1, y + ty), P(x - tx, z0 - 0.1, y - ty), P(x, z0 + 0.35, y)
        for tri in ((b1, b2, punta), (b2, b3, punta), (b3, b1, punta)):
            cara('EV', DIENTE, list(tri))
    # las costillas que brillan por fuera
    for i in range(2, n_t - 2, 3):
        z, pts, w, ht = secs[i]
        sube = [(x + (x - cx) / max(w, 0.1) * 0.06, y + 0.06) for x, y in pts if y > AGUA_Y + 0.1]
        for (xa, ya), (xb, yb_) in zip(sube, sube[1:]):
            barra('EP', LUZ_ALIEN, P(xa, z, ya), P(xb, z, yb_), 0.07)
    # y los anillos de dentro, cada vez más hondos: es lo que hace que la boca
    # parezca un túnel y no una pared verde
    for i in range(2, int(n_t * 0.85), 2):
        z, pts, w, ht = dentro[i]
        anillo = [(x - (x - cx) / max(w, 0.1) * 0.06, y - 0.04) for x, y in pts if y > 0.05]
        for (xa, ya), (xb, yb_) in zip(anillo, anillo[1:]):
            barra('EP', LUZ_ALIEN, P(xa, z, ya), P(xb, z, yb_), 0.06)
    # tres bultos encendidos en la cresta
    for t in (0.3, 0.5, 0.7):
        z, pts, w, ht = secs[round(t * n_t)]
        top = max(y for _, y in pts)
        elipsoide('EP', LUZ_ALIEN, M.Translation(P(cx, z, top + 0.1)), (0.45, 0.45, 0.3))
    # la rampa, echada sobre el canto del muelle, con sus dos líneas de luz
    if not rampa:
        return
    rx = w0 - 0.8
    cara('EV', CHAPA_ALIEN_2, [P(cx - rx, z0, 0.0), P(cx + rx, z0, 0.0), P(cx + rx, z0 - 4.2, 0.06), P(cx - rx, z0 - 4.2, 0.06)], hacia=ARRIBA, baldosa=3)
    cara('EV', CHAPA_ALIEN, [P(cx - rx, z0 - 4.2, 0.06), P(cx + rx, z0 - 4.2, 0.06), P(cx + rx, z0 - 4.2, -0.3), P(cx - rx, z0 - 4.2, -0.3)], hacia=V((0, 1, 0)), baldosa=3)
    for lx in (cx - rx + 0.25, cx + rx - 0.25):
        caja('EP', LUZ_ALIEN, lx - 0.07, lx + 0.07, z0 - 4.1, z0, 0.04, 0.12)

nave_boca(0.3, Z_FONDO + 1.6, 21.0, 13.0, 6.8)
nave_boca(-17.0, Z_FONDO + 6.0, 15.0, 8.0, 4.6, rampa=False)                                # otra llegando, en el agua

# --- la barcaza de la antena, amarrada de popa al muelle entre los barcos ----------------
# La base alien se planta encima (baseX/baseZ de `marsellaPuerto`, ya girados).
# En el juego mide 0,059 × su distancia a la cámara de radio: unos 4,1 aquí, así
# que la cubierta mide 10 × 10 y la base queda a medio metro del canto y a más
# de uno de la borda; los dos barcos de al lado, a algo más de un metro.
BASE = (-13.0, -56.0)                    # en el juego (13, -44)
BX0, BX1 = ORILLA - 0.2, ORILLA - 10.2
BZ0, BZ1 = BASE[1] - 5.0, BASE[1] + 5.0
caja('E', CHAPA_ALIEN, BX1, BX0, BZ0, BZ1, AGUA_Y - 0.4, 0.0, techo=CHAPA_ALIEN_2, baldosa=4)   # el casco, la cubierta a ras del muelle
for (a0, a1, c0, c1) in ((BX1, BX1 + 0.3, BZ0, BZ1), (BX1, BX0, BZ0, BZ0 + 0.3), (BX1, BX0, BZ1 - 0.3, BZ1)):
    caja('E', CHAPA_ALIEN, a0, a1, c0, c1, 0.0, 0.35, baldosa=4)                                   # la borda, abierta hacia el muelle
caja('EP', LUZ_ALIEN, BX1 - 0.05, BX0, BZ0 - 0.05, BZ1 + 0.05, -0.75, -0.6)                       # la línea que brilla sobre el agua
for (x, z) in ((BX0 - 0.6, BZ0 + 0.8), (BX0 - 0.6, BZ1 - 0.8)):
    cubo('EV', METAL, P(x, z, 0.2), (0.3, 0.3, 0.4))                                               # las bitas de las amarras
    barra('EV', METAL, P(x, z, 0.3), P(ORILLA + 0.3, z, 0.3), 0.05)                                # la amarra al bolardo

# --- los soportales y las fachadas del Quai du Port --------------------------------
def bloque_pouillon (z0, z1, plantas=7, fondo=16.0, fach=None):
    """Un bloque de Pouillon: la planta baja abierta en soportal (pilares
    cuadrados cada cuatro metros, techo y las tiendas al fondo) y encima la
    fachada de piedra que vuela sobre él."""
    z0, z1 = max(z0, z1), min(z0, z1)
    caja('E', TIENDAS, FX + HONDO, FX + fondo, z1, z0, 0.0, 4.5, baldosa=8)          # las tiendas
    alto = 4.5 + plantas * 3.0
    caja('E', fach or F_POUILLON, FX - 0.3, FX + fondo, z1, z0, 4.5, alto, techo=AZOTEA, tapa_abajo=True)
    cara('E', TECHO_SOPORTAL, [P(FX - 0.3, z0, 4.49), P(FX + HONDO, z0, 4.49), P(FX + HONDO, z1, 4.49), P(FX - 0.3, z1, 4.49)], hacia=ABAJO)
    n = max(2, round((z0 - z1) / 4.0))
    for i in range(n + 1):                                                            # los pilares
        zp = z1 + 0.35 + (z0 - z1 - 0.7) * i / n
        caja('E', SILLAR, FX - 0.3, FX + 0.4, zp - 0.35, zp + 0.35, 0.0, 4.5, baldosa=4)
    caja('E', SILLAR, FX - 0.45, FX + 0.5, z1, z0, 4.5, 5.0, baldosa=4)                       # la imposta del soportal
    tejado('E', TEJA, FX - 0.3, FX + fondo, z1, z0, alto, 2.6)
z = 120.0                                 # desde la esquina del Quai des Belges
for largo in (44.0, 14.0, 46.0, 40.0, 50.0, 44.0):
    if largo == 14.0:                     # el Hôtel de Ville: bajo, de piedra, con su frontón
        caja('E', F_AYUNTAMIENTO, FX - 1.5, FX + 14, z - largo, z, 0.0, 13.0, techo=AZOTEA)
        tejado('E', TEJA, FX - 1.5, FX + 14, z - largo, z, 13.0, 3.0)
    else:
        bloque_pouillon(z, z - largo, plantas=random.choice([6, 7, 8]))
    z -= largo + 10.0                     # una calle que sube al Panier
    suelo('GN', CALZADA, CALLE1, FX + 40, z, z + 10, 0.02, carriles=(z, 5.0, 'x'))
    if Z_ATRAS < z < Z_FONDO:             # el paso de cebra en la boca de la calle
        for k in range(6):                # las bandas, a lo largo de la calzada
            xx = CALLE0 + 0.25 + k * 1.15
            rect('EP', PINTURA, xx, xx + 0.6, z + 3.0, z + 7.0, 0.03)

# --- el fondo: las fachadas del Quai des Belges, que cierran el puerto -------------------
# En el juego quedan al final del agua, a unos 200 de la cámara: lo que cierra
# la vista. Casas de cinco a siete plantas con tejado de teja; el hueco de la
# Canebière se deja abierto.
def casa (x0, x1, z0, z1, plantas, grupo='T'):
    alto = plantas * 3.0
    caja(grupo, random.choice(F_PISOS), x0, x1, z0, z1, 0.0, alto, techo=AZOTEA)
    tejado(grupo, TEJA, x0, x1, z0, z1, alto, random.uniform(1.8, 3.2))
x = -130.0
while x < FX:
    ancho = random.uniform(11.0, 17.0)
    if not (x + ancho < -40 or x >= -22):  # la Canebière
        x = -22.0
        continue
    casa(x, min(x + ancho, FX) - 0.6, 122.0, 150.0, random.choice([5, 6, 6, 7]), 'E')
    x += ancho
suelo('GN', CALZADA, -40, -22, 122, 300, 0.04, carriles=(-40, 4.5, 'z'))       # la Canebière

# --- terrazas, farolas, bolardos y árboles del paseo ----------------------------------
def sin_azar (f, *a, **k):
    """Hace la pieza con su propio azar y deja el del guion como estaba."""
    e = random.getstate(); random.seed(int(abs(a[0]) * 977 + abs(a[1]) * 131) if a else 7)
    try:
        return f(*a, **k)
    finally:
        random.setstate(e)
MIMBRE = [material(f'mimbre-{i}', color=c, rug=0.8) for i, c in enumerate([(0.42, 0.24, 0.11), (0.05, 0.16, 0.2), (0.5, 0.42, 0.3)])]
def mesa (x, z):
    sin_azar(lambda x, z: vida.mesa('EV', x, z, sillas=3, tela=MIMBRE[int(abs(z) // 9) % 3]), x, z)
def parasol (x, z, tela, caida=(0.0, 0.0), y=0.0):
    """El de los cafés: cuadrado, de tres metros, con faldón y pie de fundición."""
    m4 = en(x, z, y, 0.0, caida); q = lambda a, b, c: m4 @ V((a, b, c)); r3 = m4.to_3x3()
    torno('EV', METAL, m4, [(0.32, 0.0), (0.3, 0.07), (0.05, 0.1), (0.035, 2.62), (0.02, 2.75)], lados=8)
    e = [(-1.5, -1.5), (1.5, -1.5), (1.5, 1.5), (-1.5, 1.5)]
    for (a0, b0), (a1, b1) in zip(e, e[1:] + e[:1]):
        am, bm = (a0 + a1) / 2, (b0 + b1) / 2
        d = V((am, bm, 0)).normalized()
        cara('EV', tela, [q(0, 0, 2.7), q(a0, b0, 2.28), q(am, bm, 2.24), q(a1, b1, 2.28)], hacia=H._girado(r3 @ V((0, 0, 1))))
        for (p0, p1) in (((a0, b0), (am, bm)), ((am, bm), (a1, b1))):
            h0, h1 = (2.28 if p == (a0, b0) or p == (a1, b1) else 2.24 for p in (p0, p1))
            cara('EV', tela, [q(*p0, h0), q(*p1, h1), q(p1[0], p1[1], h1 - 0.24), q(p0[0], p0[1], h0 - 0.24)], hacia=H._girado(r3 @ d))
        barra('EV', METAL, q(0, 0, 2.05), q(a0 * 0.62, b0 * 0.62, 2.44), 0.025)
for z in np.arange(19.0, Z_ATRAS, -9.0):
    # la terraza del café: mesas en la acera con su sombrilla y otras bajo el soportal
    for dz in (0.0, -2.2):
        mesa(17.3, z + dz)
        mesa(FX + 1.6, z + dz - 1.1)
    lona = random.choice(LONA[:3])
    if random.random() < 0.3:             # la guerra: sombrilla tumbada en el suelo
        c0, a = P(17.0, z - 1.4, 0.12), random.random() * 6.3
        parasol(17.0, z - 1.4, lona, (1.2, 0.5), 0.9)
        continue
    parasol(17.3, z - 1.1, lona)
# El tráfico parado del Quai du Port: coches en los dos carriles, un autobús y
# motos aparcadas junto al bordillo de la acera.
def coche_fino (x, z):
    """Un utilitario a lo largo de z: chasis, capó y maletero más bajos, la
    cabina de cristal con su techo, ruedas, faros y pilotos."""
    random.choice(CHAPAS); random.uniform(3.8, 4.4)
    n = int(abs(z) * 7.3)
    autos.auto('EV', x, z, 0.0 if x < (CALLE0 + CALLE1) / 2 else math.pi, tipo=('utilitario', 'utilitario', 'berlina', 'todoterreno', 'furgoneta', 'utilitario', 'berlina')[n % 7],
               chapa=autos.pintura((6, 9, 0, 5, 7, 2, 8, 6, 1, 9, 3)[n % 11]))

# Tramos de calzada que se quedan para la guerra (el coche y el autobús
# quemados, el cráter y la barricada): ahí no se para nadie.
LIBRE_CALLE = [(-114.0, -98.0), (-74.0, -66.0), (-40.0, -30.0), (-27.0, -13.0)]
ocupada = lambda a, b: any(c < b and a < d for c, d in LIBRE_CALLE)
z = 14.0
while z > Z_ATRAS:
    carril = random.choice((CALLE0 + 1.75, CALLE1 - 1.75))
    if ocupada(z - 12.5, z):
        z -= 2.0
        continue
    if random.random() < 0.12:
        autos.autobus('EV', carril, z - 6.0, 0.0 if carril < 12.9 else math.pi, chapa=BUS, franja=BUS_FRANJA)
        z -= 12.0 + random.uniform(4, 9)
    else:
        coche_fino(carril, z - 2.2)
        z -= 4.4 + random.uniform(2, 14)
for z in np.arange(17.0, Z_ATRAS, -11.0):
    for k in range(random.randint(1, 3)):                                              # las motos
        zm = z - k * 0.9
        if ocupada(zm - 1.0, zm + 1.0):
            continue
        random.choice(CHAPAS)
        autos.escuter('EV', CALLE1 - 0.7, zm, math.pi / 2 + 0.25, chapa=autos.pintura((6, 0, 9, 2, 3)[int(abs(zm) * 3) % 5]))
for z in np.arange(12.0, Z_ATRAS, -22.0):                                              # las farolas de la calle
    torno('EV', METAL, en(CALLE1 + 0.3, z), [(0.2, 0.0), (0.2, 0.5), (0.13, 0.7), (0.1, 1.2), (0.06, 7.3)], lados=8)
    cur = [P(CALLE1 + 0.3 - 1.7 * math.sin(k * math.pi / 10), z, 7.2 + 0.75 * (1 - math.cos(k * math.pi / 5)) / 2) for k in range(6)]
    for a, b in zip(cur, cur[1:]):
        barra('EV', METAL, a, b, 0.07)
    elipsoide('EV', METAL, M.Translation(P(CALLE1 - 1.6, z, 7.95)), (0.42, 0.17, 0.1))
    cubo('EP', FAROLA, P(CALLE1 - 1.6, z, 7.86), (0.55, 0.22, 0.05))
for z in np.arange(20.0, Z_ATRAS, -14.0):
    if abs(z - BASE[1]) < 9.5:           # ninguna delante de la antena
        continue
    # farola del canto: basa, fuste que adelgaza y un farol de cristal con su tapa
    m4 = en(ORILLA + 0.7, z)
    torno('EV', METAL, m4, [(0.24, 0.0), (0.24, 0.18), (0.15, 0.3), (0.13, 0.8), (0.16, 0.86), (0.075, 0.95), (0.05, 4.2), (0.14, 4.3)], lados=8)
    torno('EP', FAROLA, m4, [(0.13, 4.32), (0.2, 4.75)], lados=6)
    torno('EV', METAL, m4, [(0.27, 4.75), (0.2, 4.9), (0.05, 5.02), (0.03, 5.15)], lados=6)
for z in np.arange(20.0, Z_ATRAS, -5.0):
    if abs(z - BASE[1]) < 6.5:
        continue
    torno('EV', METAL, en(ORILLA + 0.3, z), [(0.24, 0.0), (0.2, 0.05), (0.15, 0.12), (0.13, 0.32), (0.22, 0.42), (0.21, 0.5), (0.1, 0.54)], lados=9)   # noray de fundición

# --- los barcos: veleros y lanchas amarrados de popa, entre pantalanes --------------------
@vivo('flota')
def barco_fino (grupo, xp, z, largo, rumbo=-1, quemado=False):
    """El barco de cerca, el que se ve jugando (Isidro: «¿podrías detallar más
    las barcas?»): casco en V con la borda que sube hacia la proa, fondo de
    color, verduguillo, cubierta de teca, bañera, cabina con ventanas,
    candeleros y guardamancebos, púlpito, defensas y amarras al muelle; el
    velero con jarcia (estay, backstay, obenques y cruceta) y la vela en su
    funda, y la lancha con parabrisas, toldo y motor. Unas 200 caras."""
    xb = xp + rumbo * largo
    ancho = largo * 0.34
    casco = random.choice(CASCOS)
    fondo = random.choice(FONDOS)
    velero = random.random() < 0.7
    if quemado:                           # la guerra: ardió amarrado y sigue humeando
        casco = fondo = CARBON
        velero = True
    X = lambda f: xp + (xb - xp) * f
    semi = lambda f: ancho / 2 * (0.9 + 0.1 * min(1.0, f / 0.2)) * (1 - max(0.0, (f - 0.55) / 0.45) ** 1.8)
    borda = lambda f: AGUA_Y + 0.85 + 0.4 * max(0.0, (f - 0.45) / 0.55) ** 2
    pt = lambda f, s, k, y: P(X(f), z + s * semi(f) * k, y)
    # El casco por tramos: obra viva (quilla → pantoque), obra muerta y verduguillo.
    est = [0.0, 0.12, 0.3, 0.5, 0.66, 0.8, 0.91, 1.0]
    capas = [(fondo, 0.15, AGUA_Y - 0.35, 0.9, lambda f: AGUA_Y + 0.08),
             (casco, 0.9, lambda f: AGUA_Y + 0.08, 1.0, lambda f: borda(f) - 0.12),
             (VERDUGO, 1.0, lambda f: borda(f) - 0.12, 1.03, borda)]
    for a, b in zip(est, est[1:]):
        for s in (-1, 1):
            for mat, k0, y0, k1, y1 in capas:
                ya0, yb0 = (y0(a), y0(b)) if callable(y0) else (y0, y0)
                ya1, yb1 = y1(a), y1(b)
                cara(grupo, mat, [pt(a, s, k0, ya0), pt(b, s, k0, yb0), pt(b, s, k1, yb1), pt(a, s, k1, ya1)], hacia=V((0, -s, 0)))
        cara(grupo, CUBIERTA, [pt(a, -1, 1.0, borda(a)), pt(b, -1, 1.0, borda(b)), pt(b, 1, 1.0, borda(b)), pt(a, 1, 1.0, borda(a))], hacia=ARRIBA)
    espejo = [pt(0, -1, 0.15, AGUA_Y - 0.35), pt(0, -1, 0.9, AGUA_Y + 0.08), pt(0, -1, 1.0, borda(0)),
              pt(0, 1, 1.0, borda(0)), pt(0, 1, 0.9, AGUA_Y + 0.08), pt(0, 1, 0.15, AGUA_Y - 0.35)]
    cara(grupo, casco, espejo, hacia=V((-rumbo, 0, 0)))                                   # el espejo de popa
    y0 = borda(0.3)
    # la bañera: suelo más oscuro y la brazola alrededor
    cara(grupo, TECA_OSCURA, [pt(0.04, -1, 0.72, y0 + 0.01), pt(0.3, -1, 0.72, y0 + 0.01), pt(0.3, 1, 0.72, y0 + 0.01), pt(0.04, 1, 0.72, y0 + 0.01)], hacia=ARRIBA)
    for s in (-1, 1):
        cubo(grupo, casco, P(X(0.17), z + s * semi(0.17) * 0.76, y0 + 0.13), (largo * 0.26, 0.07, 0.26))
    # la cabina: paredes que se estrechan hacia el techo, con la franja de ventanas
    alto = 0.9 if not velero else 0.55
    fa, fb = 0.3, 0.6 if velero else 0.62
    base = [(fa, -0.72), (fb, -0.6), (fb, 0.6), (fa, 0.72)]
    techo = [(fa + 0.02, -0.6), (fb - 0.04, -0.48), (fb - 0.04, 0.48), (fa + 0.02, 0.6)]
    yb_, yt_ = borda(fb) + 0.0, borda(fb) + alto
    centro = P(X((fa + fb) / 2), z, yb_)
    for i in range(4):
        (f0, k0), (f1, k1) = base[i], base[(i + 1) % 4]
        (g0, j0), (g1, j1) = techo[i], techo[(i + 1) % 4]
        q = [pt(f0, 1, k0, yb_), pt(f1, 1, k1, yb_), pt(g1, 1, j1, yt_), pt(g0, 1, j0, yt_)]
        cara(grupo, casco, q, hacia=H._girado((q[0] + q[2]) / 2 - centro))   # ya girada: que no gire dos veces
    # el techo, abombado, claro, con su escotilla y el pasamanos
    fr = [(techo[0][0] + (techo[1][0] - techo[0][0]) * k / 3, (0.6 - 0.12 * k / 3), 0.07 * math.sin(math.pi * (k + 0.7) / 4)) for k in range(4)]
    for (g0, j0, s0), (g1, j1, s1) in zip(fr, fr[1:]):
        for a0, a1 in ((-1, -0.45), (-0.45, 0.45), (0.45, 1)):
            h = lambda a_, s_: yt_ + (s_ if abs(a_) < 1 else 0)
            cara(grupo, CUBIERTA, [pt(g0, 1, j0 * a0, h(a0, s0)), pt(g1, 1, j1 * a0, h(a0, s1)), pt(g1, 1, j1 * a1, h(a1, s1)), pt(g0, 1, j0 * a1, h(a1, s0))], hacia=ARRIBA)
    cubo(grupo, VIDRIO, P(X((fa + fb) / 2 + 0.05), z, yt_ + 0.08), (0.55, 0.55, 0.05))
    if not quemado:                       # la rueda del timón y su pedestal, en la bañera
        torno(grupo, MASTIL, en(X(0.1), z, y0), [(0.09, 0), (0.05, 0.75)], lados=6)
        aro = [P(X(0.1) + 0.06, z + 0.36 * math.cos(math.pi * k / 5), y0 + 0.8 + 0.36 * math.sin(math.pi * k / 5)) for k in range(10)]
        for a, b in zip(aro, aro[1:] + aro[:1]):
            barra(grupo, MASTIL, a, b, 0.03)
    for s in (-1, 1):                                                                    # las ventanas
        k = 0.7 - 0.1 * (alto - 0.55)
        cara(grupo, VIDRIO, [pt(fa + 0.05, s, k + 0.03, yb_ + alto * 0.4), pt(fb - 0.08, s, k - 0.05, yb_ + alto * 0.4),
                             pt(fb - 0.08, s, k - 0.06, yb_ + alto * 0.75), pt(fa + 0.05, s, k + 0.02, yb_ + alto * 0.75)], hacia=V((0, -s, 0)))
    # candeleros y guardamancebos, el púlpito de proa y el balcón de popa
    yr = 0.6
    for s in (-1, 1):
        for f in (0.04, 0.3, 0.55, 0.8):
            barra(grupo, MASTIL, pt(f, s, 0.95, borda(f)), pt(f, s, 0.95, borda(f) + yr), 0.035)
        barra(grupo, MASTIL, pt(0.04, s, 0.95, borda(0.04) + yr), pt(0.8, s, 0.95, borda(0.8) + yr), 0.025)
        barra(grupo, MASTIL, pt(0.8, s, 0.95, borda(0.8) + yr), pt(0.98, s, 0.3, borda(0.98) + yr), 0.035)
    barra(grupo, MASTIL, pt(0.04, -1, 0.95, borda(0.04) + yr), pt(0.04, 1, 0.95, borda(0.04) + yr), 0.035)
    # las defensas colgadas por la borda y las amarras de popa al muelle
    for s in (-1, 1):
        for f in (0.32, 0.6):
            cubo(grupo, DEFENSA, P(X(f), z + s * (semi(f) + 0.13), AGUA_Y + 0.5), (0.22, 0.22, 0.55))
        barra(grupo, CABO, pt(0.02, s, 0.85, borda(0.02) + 0.05), P(ORILLA + 0.3, z + s * 1.1, 0.35), 0.04)
    if velero:
        mx, h0 = X(0.55), yt_
        top = h0 + largo * (0.45 if quemado else 1.25)   # al quemado se le partió el mástil
        barra(grupo, MASTIL, P(mx, z, h0 - alto), P(mx, z, top), 0.13)                    # el mástil
        barra(grupo, MASTIL, P(mx, z, h0 + 0.5), P(X(0.06), z, h0 + 0.35), 0.09)          # la botavara
        funda = CARBON if quemado else random.choice(LONA[:3])                            # la vela en su funda: un huso, con sus cinchas
        a, b = P(mx, z, h0 + 0.72), P(X(0.1), z, h0 + 0.55)
        m4 = M.Translation(a) @ (b - a).to_track_quat('Z', 'X').to_matrix().to_4x4()
        l = (b - a).length
        torno(grupo, funda, m4, [(0.13, 0.0), (0.21, l * 0.12), (0.19, l * 0.45), (0.13, l * 0.8), (0.05, l)], lados=8)
        for k in (0.2, 0.42, 0.64):
            torno(grupo, MASTIL, m4, [(0.215 - k * 0.09, l * k - 0.03), (0.215 - k * 0.09, l * k + 0.03)], lados=8, tapas=(False, False))
        if quemado:
            cubo('EP', BRASA, P(X(0.18), z, y0 + 0.08), (largo * 0.2, semi(0.18) * 1.2, 0.06))   # las brasas de la bañera
        barra(grupo, JARCIA, P(mx, z, top), pt(1.0, 0, 0, borda(1.0)), 0.016)             # el estay
        barra(grupo, JARCIA, P(mx, z, top), pt(0.0, 0, 0, borda(0.0)), 0.016)             # el backstay
        hc = h0 + largo * 0.65
        barra(grupo, MASTIL, P(mx, z - semi(0.55) * 0.9, hc), P(mx, z + semi(0.55) * 0.9, hc), 0.05)   # la cruceta
        for s in (-1, 1):                                                                 # los obenques
            barra(grupo, JARCIA, P(mx, z, top - 0.6), P(mx, z + s * semi(0.55) * 0.9, hc), 0.014)
            barra(grupo, JARCIA, P(mx, z + s * semi(0.55) * 0.9, hc), pt(0.55, s, 1.0, borda(0.55)), 0.014)
    else:
        # el parabrisas inclinado, el toldo sobre la bañera y el fueraborda
        cara(grupo, VIDRIO, [pt(fb, -1, 0.55, yt_), pt(fb, 1, 0.55, yt_), pt(fb - 0.08, 1, 0.5, yt_ + 0.45), pt(fb - 0.08, -1, 0.5, yt_ + 0.45)], hacia=V((rumbo, 0, 0.5)))
        cubo(grupo, random.choice(LONA[:3]), P(X(0.18), z, y0 + 1.75), (largo * 0.3, semi(0.18) * 1.7, 0.06))
        for s in (-1, 1):
            for f in (0.05, 0.31):
                barra(grupo, MASTIL, pt(f, s, 0.85, borda(f)), pt(f, s, 0.85, y0 + 1.72), 0.035)
        cubo(grupo, NEGRO_BARCO, P(X(-0.035), z, AGUA_Y + 0.75), (0.45, 0.55, 0.95))     # el motor
        cubo(grupo, CUBIERTA, P(X(-0.02), z, AGUA_Y + 0.2), (0.35, semi(0) * 1.6, 0.08))  # la plataforma de baño

@vivo('flota')
def barco (grupo, x_popa, z, largo, rumbo=-1, quemado=False):
    """Un barco amarrado: la popa en x_popa y la proa hacia `rumbo` (±x). Los de
    cerca, con detalle (`barco_fino`); los del vuelo, en cuatro caras."""
    if grupo == 'EV':
        return barco_fino(grupo, x_popa, z, largo, rumbo, quemado)
    ancho = largo * 0.32
    casco = random.choice(CASCOS)
    xp, xb = x_popa, x_popa + rumbo * largo
    def pt (f, lado, y):
        x = xp + (xb - xp) * f
        w = ancho / 2 * (1 - max(0.0, (f - 0.62) / 0.38) ** 1.6)
        return P(x, z + lado * w, y)
    perfil = [0.0, 0.3, 0.62, 0.82, 1.0]
    for a, b in zip(perfil, perfil[1:]):
        for lado in (-1, 1):
            cara(grupo, casco, [pt(a, lado, AGUA_Y - 0.2), pt(b, lado, AGUA_Y - 0.2), pt(b, lado, AGUA_Y + 1.0), pt(a, lado, AGUA_Y + 1.0)], hacia=V((0, -lado, 0)))
        cara(grupo, CUBIERTA, [pt(a, -1, AGUA_Y + 1.0), pt(b, -1, AGUA_Y + 1.0), pt(b, 1, AGUA_Y + 1.0), pt(a, 1, AGUA_Y + 1.0)], hacia=ARRIBA)
    cara(grupo, casco, [pt(0, -1, AGUA_Y - 0.2), pt(0, 1, AGUA_Y - 0.2), pt(0, 1, AGUA_Y + 1.0), pt(0, -1, AGUA_Y + 1.0)], hacia=V((-rumbo, 0, 0)))
    # la cabina
    cx = xp + (xb - xp) * 0.42
    cubo(grupo, casco, P(cx, z, AGUA_Y + 1.35), (largo * 0.28, ancho * 0.6, 0.7))
    if random.random() < 0.7:            # velero: mástil y botavara
        mx = xp + (xb - xp) * 0.55
        alto = largo * 1.35
        barra(grupo, MASTIL, P(mx, z, AGUA_Y + 1.0), P(mx, z, AGUA_Y + 1.0 + alto), 0.12)
        barra(grupo, MASTIL, P(mx, z, AGUA_Y + 2.4), P(xp + (xb - xp) * 0.12, z, AGUA_Y + 2.2), 0.09)
        if random.random() < 0.5:        # la vela recogida en su funda
            barra(grupo, random.choice(LONA), P(mx, z, AGUA_Y + 2.65), P(xp + (xb - xp) * 0.16, z, AGUA_Y + 2.45), 0.3)
    else:                                 # lancha: puente y toldo
        cubo(grupo, random.choice(LONA[:3]), P(cx, z, AGUA_Y + 2.1), (largo * 0.3, ancho * 0.7, 0.08))

def pantalan (grupo, x0, x1, z, grupo_barcos=None):
    """Una pasarela de madera hacia el agua con barcos a los dos lados."""
    caja(grupo, MADERA, min(x0, x1), max(x0, x1), z - 1.1, z + 1.1, AGUA_Y + 0.5, AGUA_Y + 0.9, baldosa=3)
    rumbo = -1 if x1 < x0 else 1
    paso = 3.4
    k = 0
    while True:
        xp = x0 + rumbo * (1.5 + k * paso)
        if (xp - x1) * rumbo > -2:
            break
        for lado in (-1, 1):
            if random.random() < 0.88:
                largo = random.uniform(7.0, 11.0)
                # amarrado de popa al pantalán, con la proa hacia fuera
                barco_lado(grupo_barcos or grupo, xp, z, lado, largo)
        k += 1

@vivo('flota')
def barco_lado (grupo, x, z_pantalan, lado, largo):
    """Barco amarrado de popa al pantalán: perpendicular a él (a lo largo de z)."""
    # Se construye girado: popa junto al pantalán, proa hacia ±z. Reutiliza
    # `barco` cambiando ejes con un truco: se dibuja en x y se rota 90° la lista.
    ancho = largo * 0.32
    casco = random.choice(CASCOS)
    zp, zb = z_pantalan + lado * 1.4, z_pantalan + lado * (1.4 + largo)
    def pt (f, s, y):
        zz = zp + (zb - zp) * f
        w = ancho / 2 * (1 - max(0.0, (f - 0.62) / 0.38) ** 1.6)
        return P(x + s * w, zz, y)
    perfil = [0.0, 0.3, 0.62, 0.82, 1.0]
    for a, b in zip(perfil, perfil[1:]):
        for s in (-1, 1):
            cara(grupo, casco, [pt(a, s, AGUA_Y - 0.2), pt(b, s, AGUA_Y - 0.2), pt(b, s, AGUA_Y + 1.0), pt(a, s, AGUA_Y + 1.0)], hacia=V((s, 0, 0)))
        cara(grupo, CUBIERTA, [pt(a, -1, AGUA_Y + 1.0), pt(b, -1, AGUA_Y + 1.0), pt(b, 1, AGUA_Y + 1.0), pt(a, 1, AGUA_Y + 1.0)], hacia=ARRIBA)
    cara(grupo, casco, [pt(0, -1, AGUA_Y - 0.2), pt(0, 1, AGUA_Y - 0.2), pt(0, 1, AGUA_Y + 1.0), pt(0, -1, AGUA_Y + 1.0)], hacia=V((0, lado, 0)))
    cz = zp + (zb - zp) * 0.42
    cubo(grupo, casco, P(x, cz, AGUA_Y + 1.35), (ancho * 0.6, largo * 0.28, 0.7))
    if random.random() < 0.7:
        mz = zp + (zb - zp) * 0.55
        alto = largo * 1.35
        barra(grupo, MASTIL, P(x, mz, AGUA_Y + 1.0), P(x, mz, AGUA_Y + 1.0 + alto), 0.12)
        barra(grupo, MASTIL, P(x, mz, AGUA_Y + 2.4), P(x, zp + (zb - zp) * 0.12, AGUA_Y + 2.2), 0.09)
        if random.random() < 0.5:
            barra(grupo, random.choice(LONA), P(x, mz, AGUA_Y + 2.65), P(x, zp + (zb - zp) * 0.16, AGUA_Y + 2.45), 0.3)
    else:
        cubo(grupo, random.choice(LONA[:3]), P(x, cz, AGUA_Y + 2.1), (ancho * 0.7, largo * 0.3, 0.08))

# Junto al muelle donde se juega, los barcos van amarrados de popa al canto,
# apuntando al agua: son lo que se ve a la izquierda toda la partida.
def hundido (xp, z, largo):
    """Un velero hundido en su amarre: la regala y el techo de la cabina a flor
    de agua, el mástil inclinado, la mancha de gasoil y tablas flotando."""
    xb = xp - largo
    cubo('EV', CARBON, P(xp - largo * 0.45, z, AGUA_Y - 0.25), (largo * 0.8, largo * 0.3, 0.4), giro=0.06)
    cubo('EV', random.choice(CASCOS), P(xp - largo * 0.42, z, AGUA_Y + 0.08), (largo * 0.3, largo * 0.18, 0.2), giro=0.06)
    barra('EV', MASTIL, P(xp - largo * 0.55, z, AGUA_Y), P(xp - largo * 0.55 - 3.5, z + 2.0, AGUA_Y + largo * 1.0), 0.12)
    barra('EV', CABO, P(xp - largo * 0.02, z, 0.3), P(xp + 1.0, z, 0.35), 0.04)               # la amarra, tensa
    mancha = [(xp - largo * 0.5 + (largo * 0.7 + random.uniform(-1, 1)) * math.cos(2 * math.pi * i / 12),
               z + (largo * 0.45 + random.uniform(-0.6, 0.6)) * math.sin(2 * math.pi * i / 12)) for i in range(12)]
    cara('EP', MANCHA, [P(x, zz, AGUA_Y + 0.02) for x, zz in mancha], hacia=ARRIBA)
    for _ in range(5):
        cubo('EV', MADERA, P(xp - random.uniform(1, largo + 3), z + random.uniform(-3, 3), AGUA_Y + 0.03),
             (random.uniform(0.6, 1.6), 0.2, 0.08), giro=random.random() * 3)
hundido_hecho = False
n_barcos = 0
# Cada barco ocupa su manga más las defensas y deja un palmo al siguiente: así
# no se meten unos en otros (a paso fijo, los grandes se montaban).
z = 20.0
while z > Z_BOCANA:
    largo = random.uniform(7.0, 11.5)
    medio = largo * 0.34 / 2 + 0.25
    c = z - medio
    if c + medio > BZ0 - 4.7 and c - medio < BZ1 + 4.7:   # la barcaza de la antena y sus dos barcos
        z = BZ0 - 4.7
        continue
    if random.random() < 0.85:
        g = 'EV' if c > Z_ATRAS else 'T'
        if -3.0 < c < 9.0 and not hundido_hecho:     # la guerra: uno hundido, solo asoma
            hundido(ORILLA - 1.2, c, largo)
            hundido_hecho = True
        else:
            barco(g, ORILLA - 1.2, c, largo, -1, quemado=-36.0 < c < -24.0)   # la popa en el canto, la proa al agua
        n_barcos += 1
    z = c - medio - 0.35
# Los dos barcos de al lado de la barcaza de la antena, a 1,2 de su casco.
for z in (BZ0 - 2.64, BZ1 + 2.64):
    barco('EV', ORILLA - 1.2, z, 9.0, -1)
# Y más allá, los pantalanes del resto del puerto (solo en el vuelo).
for z in np.arange(60.0, -440.0, -24.0):
    pantalan('T', -42.0, -88.0, z)
    pantalan('T', -175.0 + 1.0, -130.0, z - 12)
print('BARCOS cerca', n_barcos)

# --- la guerra: lo que dejó el combate en el muelle -----------------------------------
# Todo fuera del pasillo salvo las quemaduras, que son planas. Donde sale humo lo
# pone el juego (`humos` de `marsellaPuerto`, con estas mismas coordenadas giradas).
def cascote (mat, centro, tam, giro):
    """Un trozo de muro: ocho esquinas, ninguna en su sitio, volcado."""
    rr_ = random.Random(int(centro.x * 91 + centro.y * 53))
    m = M.Translation(centro) @ mathutils.Euler((rr_.uniform(-0.6, 0.6), rr_.uniform(-0.6, 0.6), giro)).to_matrix().to_4x4()
    e = [m @ V((sx * tam[0] * rr_.uniform(0.24, 0.55), sy * tam[1] * rr_.uniform(0.24, 0.55), sz * tam[2] * rr_.uniform(0.24, 0.55))) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    for q in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
        c = sum((e[k] for k in q), V((0, 0, 0))) / 4
        cara('EV', mat, [e[k] for k in q], hacia=H._girado(c - centro))

def escombros (cx, cz, r, n, y=0.0):
    for _ in range(n):
        a, d = random.random() * 6.3, r * math.sqrt(random.random())
        t = random.uniform(0.25, 0.9) * (1.1 - d / r * 0.5)
        cascote(random.choice((SILLAR, SILLAR_OSCURO, CARBON, LOSA_GRIS)),
             P(cx + d * math.cos(a), cz + d * math.sin(a), y + t * 0.3 + (r - d) / r * 0.35), (t, t * random.uniform(0.6, 1.5), t * 0.7), giro=random.random() * 3)

def quemadura (cx, cz, r, y=0.025, grupo='EP'):
    """La mancha de una explosión: tres capas de hollín semitransparente, cada
    una más pequeña, para que se oscurezca hacia el centro y se pierda en el borde."""
    for k, f in enumerate((1.0, 0.68, 0.38)):
        pts = [(cx + r * f * random.uniform(0.6, 1.15) * math.cos(2 * math.pi * i / 16), cz + r * f * random.uniform(0.6, 1.15) * math.sin(2 * math.pi * i / 16)) for i in range(16)]
        cara(grupo, HOLLIN, [P(x, z, y + k * 0.004) for x, z in pts], hacia=ARRIBA)

def coche_quemado (x, z, giro_z=0.0):
    """Calcinado: la chapa negra y oxidada sobre las llantas, sin cristales, con
    los montantes al aire y las brasas dentro."""
    autos.auto('EV', x, z, giro_z, tipo='berlina', quemado=True)
    for _ in range(5):                                                                        # rescoldos sueltos
        cubo('EP', BRASA, P(x + random.uniform(-0.5, 0.5), z + random.uniform(-0.9, 1.0), 0.73), (0.22, 0.3, 0.04), giro=random.random() * 3)
    quemadura(x, z, 3.2, 0.03, 'EP')

coche_quemado(CALLE0 + 1.75, -70.0, 0.25)                         # en el juego (-11, -30)
# el autobús calcinado, cruzado en la calzada
bx, bz = CALLE1 - 1.75, -20.0                                     # en el juego (-14,6, -80)
autos.autobus('EV', bx, bz, 0.18, quemado=True)
for _ in range(6):
    cubo('EP', BRASA, P(bx + random.uniform(-0.8, 0.8), bz + random.uniform(-4, 5), 1.0), (0.3, 0.4, 0.05), giro=random.random() * 3)
quemadura(bx, bz, 7.0, 0.03)
# el cráter de un obús en la calzada, con el asfalto levantado alrededor
quemadura(CALLE0 + 3.5, -35.0, 3.4, 0.035)
escombros(CALLE0 + 3.5, -35.0, 3.6, 22)
# escombros caídos de las fachadas, junto a los soportales
for (cz, r, n) in ((-60.0, 2.4, 16), (-8.0, 2.0, 12), (48.0, 2.6, 16), (-118.0, 1.8, 10)):
    escombros(FX - 1.2, cz, r, n)
# la barricada de sacos de los soldados, en la calzada junto a su línea
for fila in range(3):
    for zz in np.arange(-113.5, -99.0, 0.62):
        elipsoide('EV', SACO, M.Translation(P(CALLE0 + 0.5 + (fila % 2) * 0.05, zz + (fila % 2) * 0.31, 0.15 + fila * 0.27)) @ M.Rotation(random.uniform(-0.08, 0.08), 4, 'Z'), (0.5 * 0.56, 0.6 * 0.56, 0.17))
    for xx in np.arange(CALLE0 + 1.0, CALLE0 + 4.2, 0.62):
        elipsoide('EV', SACO, M.Translation(P(xx + (fila % 2) * 0.31, -113.8, 0.15 + fila * 0.27)) @ M.Rotation(random.uniform(-0.08, 0.08), 4, 'Z'), (0.6 * 0.56, 0.5 * 0.56, 0.17))
# quemaduras planas en el muelle, donde cayeron los primeros disparos
for (cx, cz, r) in ((-3.0, -80.0, 1.8), (4.0, -46.0, 2.3), (-1.0, -12.0, 1.6), (6.5, 6.0, 1.4)):
    quemadura(cx, cz, r)                                          # planas: los bichos pasan por encima
# boquetes en las fachadas con el hollín encima
for (cz, y) in ((-85.0, 12.0), (-42.0, 18.0), (2.0, 9.0), (36.0, 15.0), (-110.0, 15.0)):
    xf = FX - 0.34
    hueco = [(cz + 1.6 * random.uniform(0.6, 1.2) * math.cos(2 * math.pi * i / 10), y + 1.4 * random.uniform(0.6, 1.2) * math.sin(2 * math.pi * i / 10)) for i in range(10)]
    cara('EP', NEGRO, [P(xf, z_, y_) for z_, y_ in hueco], hacia=V((-1, 0, 0)))
    hollin = [(cz - 2.2, y - 0.6), (cz - 3.0, y + 2.5), (cz - 1.8, y + 5.0), (cz + 0.2, y + 5.8), (cz + 2.2, y + 4.6), (cz + 3.0, y + 2.0), (cz + 2.0, y - 0.8)]
    for k in range(2):                                        # dos capas: más negro junto al boquete
        cara('EP', HOLLIN, [P(xf + 0.01 - k * 0.005, cz + (z_ - cz) * (1 - k * 0.4), y + (y_ - y) * (1 - k * 0.4)) for z_, y_ in hollin], hacia=V((-1, 0, 0)))

comprobar_paso(('E', 'EP', 'S', 'EV'))

# ==================================================================================
# 3. LO QUE SOLO SE VE EN EL VUELO
# ==================================================================================
# --- el Quai des Belges y la Ombrière, a la espalda ---------------------------------
suelo('G', ACERA, -1600, 1600, 75, 1300, -0.03, 6.0)                     # tierra: al este del puerto
suelo('G', ACERA, 9.0, 1600, -560, 75, -0.03, 6.0)                       # al norte (el Panier, la Joliette)
suelo('G', ACERA, -1600, -175, -560, 75, -0.03, 6.0)                     # al sur (Rive Neuve y la colina)
# Pasada la bocana, el Mediterráneo: el puerto se abre al oeste.
rect('CP', AGUA, -1700, 1700, -1800, -560, AGUA_Y, baldosa=30.0)
rect('CP', AGUA, -175, 9.0, -560, -470, AGUA_Y, baldosa=30.0)
suelo('G', LOSA, -190, -175, -470, 75, 0.02, 4.0)                      # el muelle de Rive Neuve
suelo('G', CALZADA, -40, -22, 300, 1300, 0.04, carriles=(-40, 4.5, 'z'))   # la Canebière
caja('C', ESPEJO, -95, -50, 82, 106, 6.0, 6.4, tapa_abajo=True, baldosa=6)  # la Ombrière: espejo por debajo
for x in (-92, -72.5, -53):
    for z in (85, 103):
        barra('T', ESPEJO, P(x, z, 0), P(x, z, 6), 0.14)

# --- la bocana: el fuerte Saint-Jean, el MuCEM y La Major ----------------------------
caja('C', SILLAR, 9.0, 70, -470, -405, 0.0, 12.0, techo=SILLAR, baldosa=6)                  # el fuerte Saint-Jean
for (x, z, r, h) in ((22, -455, 7, 26), (58, -418, 5.5, 18)):
    prisma('C', SILLAR, [(x + r * math.cos(2 * math.pi * i / 12), z + r * math.sin(2 * math.pi * i / 12)) for i in range(12)], 0, h, techo=SILLAR)
caja('C', SILLAR_OSCURO, 18, 28, -462, -448, 26, 31, techo=SILLAR, baldosa=4)
caja('C', VIDRIO, 76, 106, -505, -475, 0.0, 9.0, techo=CELOSIA)                            # el MuCEM
caja('C', CELOSIA, 74.5, 107.5, -506.5, -473.5, 0.0, 9.6, techo=CELOSIA, baldosa=8)
barra('T', CELOSIA, P(74, -480, 9.0), P(62, -440, 11.5), 1.4)                            # la pasarela al fuerte
for (x0, x1, z0, z1, h) in ((110, 160, -400, -372, 22), (112, 158, -405, -395, 26)):      # La Major
    caja('C', RAYADO, x0, x1, z1, z0, 0, h, techo=RAYADO, baldosa=10)
filas = [[P(135 + 9 * math.cos(2 * math.pi * j / 16) * math.cos(math.pi / 2 * i / 6), -386 + 9 * math.sin(2 * math.pi * j / 16) * math.cos(math.pi / 2 * i / 6), 26 + 11 * math.sin(math.pi / 2 * i / 6)) for j in range(17)] for i in range(7)]
malla('C', RAYADO, filas, ARRIBA, u_rep=4, v_rep=2)
for x in (114, 156):
    caja('C', RAYADO, x - 4, x + 4, -376, -368, 0, 34, techo=RAYADO, baldosa=10)
    caja('C', TEJA, x - 2.5, x + 2.5, -374.5, -369.5, 34, 39)
caja('C', SILLAR, -250, -175, -470, -400, 0.0, 9.0, techo=SILLAR, baldosa=6)               # el fuerte Saint-Nicolas

# --- Notre-Dame de la Garde en su colina ----------------------------------------------
NC, NR, NY = (-330.0, -250.0), 150.0, 62.0
filas = []
for i in range(21):                       # del pie a la cima
    f = i / 20
    r = NR * (1 - f) + 16 * f
    fila = []
    for j in range(49):
        a = 2 * math.pi * j / 48
        rugo = 1 + 0.08 * math.sin(a * 5 + f * 3) + 0.03 * math.sin(a * 11)
        y = NY * (1 - (1 - f) ** 1.7)
        fila.append(P(NC[0] + r * rugo * math.cos(a), NC[1] + r * rugo * math.sin(a), y))
    filas.append(fila)
malla('T', MONTE, filas[:12], ARRIBA, u_rep=16, v_rep=4)
malla('T', ROCA, filas[11:], ARRIBA, u_rep=10, v_rep=3)
caja('C', SILLAR, NC[0] - 18, NC[0] + 18, NC[1] - 14, NC[1] + 14, NY - 6, NY + 1.0, techo=LOSA_GRIS, baldosa=4)   # el bastión
caja('C', RAYADO, NC[0] - 4, NC[0] + 4, NC[1] - 10, NC[1] + 12, NY + 1, NY + 15, techo=TEJA)    # la nave, a lo largo
filas = [[P(NC[0] + 4.5 * math.cos(2 * math.pi * j / 12) * math.cos(math.pi / 2 * i / 5), NC[1] + 2 + 4.5 * math.sin(2 * math.pi * j / 12) * math.cos(math.pi / 2 * i / 5), NY + 15 + 6 * math.sin(math.pi / 2 * i / 5)) for j in range(13)] for i in range(6)]
malla('C', RAYADO, filas, ARRIBA, u_rep=3, v_rep=1)
caja('C', RAYADO, NC[0] - 4, NC[0] + 4, NC[1] + 12, NC[1] + 20, NY + 1, NY + 33, techo=RAYADO)  # el campanario
prisma('C', RAYADO, [(NC[0] + 3 * math.cos(2 * math.pi * i / 8), NC[1] + 16 + 3 * math.sin(2 * math.pi * i / 8)) for i in range(8)], NY + 33, NY + 39, techo=ORO)
barra('T', ORO, P(NC[0], NC[1] + 16, NY + 39), P(NC[0], NC[1] + 16, NY + 49), 1.6)               # la Bonne Mère

# --- Rive Neuve y la ciudad: casas de piedra clara con tejado de teja ------------------------
for z in np.arange(70.0, -470.0, -14.0):                                 # la fachada de Rive Neuve, frente al agua
    if random.random() < 0.9:
        casa(-206, -192, z - 13, z - 0.5, random.choice([5, 6, 6, 7]), 'C')
PASO = 52.0
n_ed = 0
for x in np.arange(-1500.0, 1500.0, PASO):
    for z in np.arange(-1600.0, 1250.0, PASO):
        cx, cz = x + PASO / 2, z + PASO / 2
        if cz < -530:                                                    # el mar
            continue
        if -215 < cx < 75 and -480 < cz < 170:                          # el puerto y sus muelles
            continue
        if math.hypot(cx - NC[0], cz - NC[1]) < NR + 10:                  # la colina
            continue
        if 0 < cx < 180 and -530 < cz < -360:                           # fuertes, MuCEM y catedral
            continue
        if -45 < cx < -17 and cz > 110:                                  # la Canebière
            continue
        dist = math.hypot(cx + 60, cz + 150)
        if dist > 1400 or (dist > 900 and random.random() < 0.4):
            continue
        partes = 2 if dist < 450 else 1
        for k in range(partes):
            a0 = x + 6 + (PASO - 12) * k / partes
            a1 = x + 6 + (PASO - 12) * (k + 1) / partes
            # Lo que se ve jugando por detrás del Quai des Belges va en el modelo de
            # juego (EF): sin eso, al acabar el vuelo la ciudad se apagaba de golpe.
            fondo_juego = -170 < cx < 170 and 140 < cz < 400
            casa(a0, a1 - 1.0, z + 6, z + PASO - 6, random.choice([4, 5, 5, 6, 7]), 'EF' if fondo_juego else 'C' if dist < 340 else 'T')
            n_ed += 1
for x in np.arange(-1500.0, 1500.0, PASO):                                # las calles
    suelo('G', CALZADA, x - 6, x + 6, -560, 1300, 0.03, carriles=(x - 6, 6.0, 'z')) if not -215 < x < 75 else None
print('EDIFICIOS', n_ed)

# --- las colinas que cierran la ciudad (Marseilleveyre, l'Étoile) ------------------------
for (cx, cz, r, h) in ((-1250, -200, 520, 95), (-950, 950, 480, 80), (1250, 200, 520, 110), (1000, -380, 360, 70)):
    filas = []
    for i in range(7):
        fila = []
        for j in range(25):
            a = 2 * math.pi * j / 24
            rr_ = r * (1 - i / 6) * (1 + 0.15 * math.sin(a * 3 + cx))
            fila.append(P(cx + rr_ * math.cos(a), cz + rr_ * math.sin(a), h * (1 - (1 - i / 6) ** 1.8)))
        filas.append(fila)
    malla('T', MONTE, filas[:4], ARRIBA, u_rep=20, v_rep=4)
    malla('T', ROCA, filas[3:], ARRIBA, u_rep=16, v_rep=3)

# --- lo alto de la Canebière: la iglesia de los Reformados ----------------------------
# 20/12 (Isidro: «la ciudad no se ve totalmente reconstruida»): la Canebière, que
# arranca en el Quai des Belges, se perdía en un llano gris hasta la niebla. Arriba
# del todo, a un kilómetro del puerto, la cierra Saint-Vincent-de-Paul, «les
# Réformés»: neogótica, de piedra clara, con dos agujas. Sin azar (no mueve nada).
RX, RZ = -31.0, 1150.0
caja('C', SILLAR, RX - 13, RX + 13, RZ + 6, RZ + 62, 0.0, 22.0, techo=TEJA, baldosa=6)        # la nave
caja('C', SILLAR, RX - 9, RX + 9, RZ - 2, RZ + 6, 0.0, 26.0, techo=SILLAR, baldosa=6)          # la fachada
for dx in (-9.5, 9.5):
    caja('C', SILLAR, RX + dx - 4, RX + dx + 4, RZ - 4, RZ + 4, 0.0, 44.0, techo=SILLAR, baldosa=6)   # las torres
    for k, (r, y0, y1) in enumerate(((3.6, 44, 52), (2.6, 52, 60), (1.6, 60, 68), (0.6, 68, 74))):   # la aguja, a tramos
        prisma('C', SILLAR, [(RX + dx + r * math.cos(2 * math.pi * i / 8 + math.pi / 8), RZ + r * math.sin(2 * math.pi * i / 8 + math.pi / 8)) for i in range(8)], y0, y1, techo=SILLAR)

cupula('CP', CIELO, 3200.0, -60.0, -150.0)

# ==================================================================================
# 4. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'S': ('suelo-muelle', 'juego', None),
        'E': ('luzE', 'atlas', 'luzE'),
        'GN': ('luzG-cerca', 'planta', 'luzG'),
        'EV': ('vert-cerca', 'vert', None),
        'EF': ('vert-fondo', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'C': ('luzC', 'atlas', 'luzC'),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-marsella', ['S', 'E', 'GN', 'EV', 'EF', 'EP']), ('lugar-marsella-ciudad', ['C', 'G', 'T', 'CP'])],
    sol_hacia=SOL_JUEGO, sol_color=(1.0, 0.94, 0.84), sol_fuerza=3.6, cielo_fuerza=0.55, cielo_altura=32, cielo_giro=20,
    escala=0.42, satura=0.8, no_alumbran=('CP',), fundir=True, suaves=('saco',))
