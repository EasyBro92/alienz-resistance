# Luxor: la avenida de las esfinges, con la gran puerta del templo al fondo (07/10/2026).
#   blender -b -P herramientas/blender/lugar_luxor.py              (entero)
#   blender -b -P herramientas/blender/lugar_luxor.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_luxor.py -- --reusar  (retocar la luz)
#
# Isidro eligió para Luxor la AVENIDA DE LAS ESFINGES con la gran puerta de Karnak
# al fondo, los alienz SALEN DEL TEMPLO, a MEDIODÍA con sol duro y llegada larga.
# Misma receta que los demás lugares de luz horneada (horneado.py).
#
# Cómo está puesto. Se mira al este, hacia el templo, con el sol casi en lo alto:
#   · a los LADOS, las dos filas de esfinges con cabeza de carnero (las de Karnak),
#     cada una en su pedestal y mirando a la calzada, y detrás las palmeras;
#   · al FONDO, el PRIMER PILONO DE KARNAK COMO ES (11/12): 113 m de ancho, 15 de
#     grueso y 31 de alto, de sillares de arenisca SIN LABRAR —nunca se acabó: ni
#     relieves, ni gola, ni dintel—, con el paso abierto entre las dos torres.
#     Antes era un pilono de 12 m con relieves pintados, dos colosos y un
#     obelisco: eso es la entrada del templo de LUXOR, a tres kilómetros, y aquí
#     no había ninguna de las tres cosas. Isidro: «hay mapas que no son muy fieles
#     a la vida real… intenta que sea idéntico a la realidad».
#   · Los alienz nacen dentro, en el primer patio, y salen por el paso (7,6 m) en
#     abanico (`entrada.abanico` en la misión).
#   · La base alien, a la derecha, en un claro de la fila de esfinges.
#   · Solo en el vuelo: Karnak entero detrás del pilono —el patio, la sala de las
#     columnas gigantes, los obeliscos, el lago sagrado, la muralla de adobe—, el
#     palmeral, el Nilo y, al otro lado, la montaña tebana.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import *

SOL = (-0.25, 0.86, 0.45)                # mediodía: casi en lo alto, algo a la espalda
iniciar('luxor', 1350, eje=(0.0, -65.0), encendidas=0.0, reflejo=(0.2, 0.18, 0.12))

CALZADA = 8.4                            # media anchura de la calzada de losas
Z_P = -62.0                              # la cara del pilono
FONDO_P = 15.0                           # su grosor
ALTO_P = 31.0                            # lo que mide hoy (se pensó para 43)
VANO = 3.8                               # el paso: media anchura (abierto hasta arriba)
X_TORRE0, X_TORRE1 = VANO, 56.5          # cada torre, de dentro afuera
BASE = (12.6, -44.0)
RIO_Z = 430.0                            # la orilla del Nilo, a la espalda

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -CALZADA, CALZADA, Z_P, 12.0
VERDES = ((-30.0, -8.0, 12.0, 17.0), (-27.0, -42.0, 11.0, 11.0), (32.0, -12.0, 13.0, 16.0), (36.0, -50.0, 11.0, 10.0), (-34.0, 34.0, 14.0, 18.0), (30.0, 40.0, 13.0, 17.0), (-60.0, 90.0, 26.0, 30.0), (58.0, 110.0, 28.0, 34.0), (-40.0, 170.0, 22.0, 26.0), (44.0, 190.0, 24.0, 22.0),
          (-130.0, 40.0, 46.0, 40.0), (150.0, 30.0, 50.0, 44.0), (-150.0, 150.0, 60.0, 46.0), (170.0, 160.0, 64.0, 44.0), (110.0, -220.0, 22.0, 60.0))
verde, verde_np = manchon(VERDES, 0.3)
def dromos (p):
    """La avenida de las procesiones en planta: losas de arenisca que la arena se come por los bordes,
    dunas, tierra de limo bajo el palmeral, rodadas y el suelo del templo."""
    mx, mz = p.mx, p.mz
    p.a = a_manchas(p.foto('sand_01', 0xdebd84, 0.5), p.foto('sandy_gravel_02', 0xc9a878, 0.55), max(3, int(p.Hh / p.kz / 14)), max(3, int(p.W / p.kx / 14))) * (0.78 + 0.4 * p.nb(7))[..., None]
    if p.kx > 8:
        for giro in (0.5, 0.75):                                                             # las ondas que peina el viento
            o = np.sin((mx * math.cos(giro) + mz * math.sin(giro)) * 6.0 + 15.0 * p.nb(6))
            p.a *= (1 + 0.05 * o * np.clip((p.nb(11) - 0.4) * 4, 0, 1))[..., None]
    v = verde_np(mx, mz)
    p.pinta((v + 0.1) * 5, p.foto('brown_mud_dry', 0x8e6c48, 0.5) * (0.8 + 0.35 * p.nb(3))[..., None]); p.pinta(np.clip((v - 0.02) * 6, 0, 1) * np.clip(p.nb(4) * 3 - 0.8, 0, 1), p.hierba(0x7f983e, 0xa89a50))
    piso = p.losas(1.5, 0.95, ((0.86, 0.75, 0.56), (0.8, 0.68, 0.49), (0.74, 0.64, 0.49), (0.84, 0.76, 0.62)), 0.05 if p.kx > 8 else 0.12, 0.36)
    ancho = 8.0 + 1.6 * (p.nb(5) - 0.5) - 9.0 * np.clip(p.nb(6, 3.2) - 0.66, 0, 1) * np.clip(np.abs(mx) / 5.0, 0, 1)
    templo = (np.abs(mx) < 50 + 3 * (p.nb(6) - 0.5)) * (mz < Z_P - 14) * (mz > -345)
    p.pinta(np.clip((ancho - np.abs(mx)) * 3, 0, 1) * (mz > Z_P - 16) * (mz < 226), piso)
    p.pinta(templo * np.clip((p.nb(9) - 0.34) * 5, 0, 0.9), piso * 0.96)
    roja = np.array((0.66, 0.42, 0.3), np.float32) * (0.75 + 0.45 * p.nb(0.4))[..., None]                 # las dos hiladas de granito de Asuán
    p.pinta(np.clip((0.3 - np.abs(np.abs(mx) - 6.9 - 0.1 * np.sin(mz / 2.2))) * 12, 0, 1) * np.clip(p.nb(1.5) * 2.4 - 0.5, 0, 0.85) * (mz > Z_P) * (mz < 60), roja)
    borde = np.clip((np.abs(mx) - 5.0) / 4.0, 0, 1)
    p.pinta(np.clip((p.nb(5.0, 3.0) + 0.45 * borde - 0.66) * 4, 0, 0.95) * (np.abs(mx) < 14) * (mz > Z_P - 14), p.foto('sand_01', 0xe2c48e, 0.45) * (0.86 + 0.22 * p.nb(3))[..., None])
    for d, w in ((mz - 76 - 9 * np.sin(mx / 30.0), 2.6), (np.abs(mx) - 66 - 8 * np.sin(mz / 22.0), 1.8), (mz + 20 + 0.5 * np.abs(mx) - 12 * np.sin(mx / 17.0), 0.8)):
        p.senda(d, w, p.foto('dirt_floor', 0xc49c68, 0.5), 1.0, (np.abs(mx) > 15) * 1.0)
def tex_pista ():
    p = Plano(1024, 3072, PX0, PX1, PZ0, PZ1, 512)
    dromos(p)
    q = Huellas(p.a, PX0, PX1, PZ0, PZ1)
    gastar(q, ((4.8, -17.0, 1.4), (-4.6, -36.0, 1.5), (2.4, -54.0, 1.2)), hojas=((0.88, 0.78, 0.58), (0.6, 0.46, 0.28), (0.5, 0.42, 0.3)), hierba=False)
    q.pisadas(34, -7.5, 7.5)
    q.rodadas(lambda z: 2.4 + 1.6 * np.sin(z / 14.0), k=0.5)
    return guardar('pista', np.clip(q.a, 0, 1), 88)
def tex_vega ():
    """Los campos de la ribera: bancales de trébol, caña y trigo con sus acequias."""
    p = Plano(2048, 512, -1500.0, 1500.0, 200.0, 1500.0, 64)
    a = p.losas(95, 46, ((0.36, 0.5, 0.18), (0.5, 0.58, 0.24), (0.66, 0.62, 0.32), (0.3, 0.42, 0.17), (0.5, 0.47, 0.25)), 3.0, 0.3)
    p.a = a * (0.8 + 0.35 * p.nb(60, 40))[..., None]
    p.pinta(np.clip((p.nb(50, 60) - 0.6) * 6, 0, 0.8), (0.2, 0.31, 0.13))
    return p.guardar('vega', 86)

def glifos (a, c0, f0, c1, f1, paso=13, tono=0.5):
    """Rellena un paño de jeroglíficos a bulto: marcas pequeñas en columna."""
    for f in range(f0 + 4, f1 - 8, paso):
        for c in range(c0 + 4, c1 - 8, paso):
            t = random.randrange(6)
            if t == 0:
                a[f:f + 8, c:c + 2] *= tono; a[f:f + 2, c:c + 7] *= tono
            elif t == 1:
                a[f + 2:f + 7, c:c + 7] *= tono; a[f + 3:f + 6, c + 1:c + 6] /= max(tono, 0.01) * 1.02
            elif t == 2:
                a[f + 3:f + 5, c:c + 9] *= tono; a[f:f + 3, c + 6:c + 9] *= tono
            elif t == 3:
                for k in range(0, 8, 2):
                    a[f + (k % 4):f + (k % 4) + 2, c + k:c + k + 2] *= tono
            elif t == 4:
                a[f:f + 9, c + 3:c + 5] *= tono; a[f + 6:f + 9, c:c + 8] *= tono
            else:
                a[f + 1:f + 7, c + 1:c + 6] *= tono

def tex_relieve ():
    """La cara de una torre del pilono: el rey machacando a los enemigos ante el
    dios, en relieve hundido y con lo que queda de la pintura, entre columnas de
    jeroglíficos. u = 0 es el lado de la puerta."""
    n = 1024
    base = np.tile(foto('sandstone_blocks_08', 256, 0xdcc698, 0.45), (4, 4, 1))
    base *= (0.92 + 0.14 * nube(n, n, 7, 7))[..., None]
    a, elipse, poligono, trazo = lienzo_dibujo(n, n, base)
    SOMBRA = (0.52, 0.42, 0.28)
    def con_sombra (dibuja, color):
        dibuja(SOMBRA, 3); dibuja(color, 0)
    def figura (x, y, h, m, piel, tocado, que):
        Y = lambda f: y - f * h
        def cuerpo (color, d):
            poligono([(x + d + 0.02 * h * m, Y(0.5) + d), (x + d + 0.08 * h * m, Y(0.5) + d), (x + d + 0.2 * h * m, Y(0) + d), (x + d + 0.1 * h * m, Y(0) + d)], color)     # la pierna que avanza
            poligono([(x + d - 0.06 * h * m, Y(0.5) + d), (x + d + 0.0 * h * m, Y(0.5) + d), (x + d - 0.1 * h * m, Y(0) + d), (x + d - 0.18 * h * m, Y(0) + d)], color)    # y la de atrás
            poligono([(x + d - 0.13 * h, Y(0.82) + d), (x + d + 0.13 * h, Y(0.82) + d), (x + d + 0.07 * h, Y(0.6) + d), (x + d - 0.07 * h, Y(0.6) + d)], color)             # el torso, de frente
            elipse(x + d + 0.02 * h * m, Y(0.885) + d, 0.05 * h, 0.055 * h, color)
            trazo([(x + d + 0.11 * h * m, Y(0.8) + d), (x + d + 0.24 * h * m, Y(0.7) + d), (x + d + 0.34 * h * m, Y(0.72) + d)], color, 0.018 * h)                         # el brazo tendido
            if que == 'maza':
                trazo([(x + d - 0.11 * h * m, Y(0.8) + d), (x + d - 0.22 * h * m, Y(0.92) + d), (x + d - 0.14 * h * m, Y(1.04) + d)], color, 0.018 * h)                    # el brazo en alto
        con_sombra(cuerpo, piel)
        def faldellin (color, d):
            der, izq = (0.15, 0.1) if m > 0 else (0.1, 0.15)                 # el pico del faldellín, hacia donde mira
            poligono([(x + d - 0.08 * h, Y(0.62) + d), (x + d + 0.08 * h, Y(0.62) + d), (x + d + der * h, Y(0.44 if m > 0 else 0.46) + d), (x + d - izq * h, Y(0.46 if m > 0 else 0.44) + d)], color)
        con_sombra(faldellin, (0.9, 0.86, 0.74))
        if tocado == 'corona':                                           # la corona azul del rey
            poligono([(x - 0.06 * h, Y(0.93)), (x + 0.07 * h * m + 0.0, Y(0.92)), (x + 0.05 * h * m, Y(1.0)), (x - 0.07 * h * m, Y(1.01))], (0.3, 0.42, 0.6))
        else:                                                            # las dos plumas altas de Amón
            for k in (-0.025, 0.02):
                poligono([(x + (k - 0.02) * h, Y(0.93)), (x + (k + 0.02) * h, Y(0.93)), (x + (k + 0.02) * h, Y(1.16)), (x + (k - 0.02) * h, Y(1.16))], (0.82, 0.62, 0.26))
        if que == 'maza':
            trazo([(x - 0.14 * h * m, Y(1.04)), (x + 0.02 * h * m, Y(1.14))], (0.42, 0.3, 0.18), 0.012 * h)
            elipse(x + 0.03 * h * m, Y(1.145), 0.028 * h, 0.022 * h, (0.86, 0.82, 0.7))
        else:
            trazo([(x + 0.34 * h * m, Y(0.72)), (x + 0.42 * h * m, Y(0.82)), (x + 0.5 * h * m, Y(0.8))], (0.82, 0.62, 0.26), 0.012 * h)   # la espada curva que le tiende
    # El dios, a la izquierda (junto a la puerta), y el rey frente a él.
    figura(190, 800, 470, 1, (0.3, 0.44, 0.62), 'plumas', 'espada')
    figura(640, 800, 500, -1, (0.66, 0.32, 0.18), 'corona', 'maza')
    for k in range(7):                                                   # el racimo de enemigos, cogidos del pelo
        ex, ey = 420 + (k % 4) * 34 + (k // 4) * 16, 800 - (k // 4) * 26
        elipse(ex + 3, ey - 70 + 3, 15, 34, SOMBRA); elipse(ex, ey - 70, 15, 34, (0.74, 0.5, 0.26) if k % 2 else (0.42, 0.26, 0.16))
        elipse(ex, ey - 118, 11, 12, (0.74, 0.5, 0.26) if k % 2 else (0.42, 0.26, 0.16))
        trazo([(ex - 6, ey - 96), (ex - 22, ey - 132)], (0.52, 0.34, 0.2), 3.0)
    trazo([(476, 800 - 0.72 * 500), (470, 668)], (0.2, 0.16, 0.12), 3.0)
    # Los paños de jeroglíficos: columnas a los lados y un friso arriba.
    for c0 in (40, 78, 838, 876, 914, 952):
        a[150:830, c0:c0 + 2] *= 0.6
        glifos(a, c0 + 2, 150, c0 + 36, 830)
    a[150:830, 990:992] *= 0.6
    for f0 in (60, 100):
        a[f0:f0 + 2, 30:994] *= 0.6
        glifos(a, 30, f0, 994, f0 + 40, paso=14)
    a[140:142, 30:994] *= 0.6
    for cx in (330, 760):                                                # los cartuchos, sobre las figuras
        elipse(cx, 230, 30, 62, (0.56, 0.44, 0.28)); elipse(cx, 230, 25, 57, (0.86, 0.76, 0.52))
        glifos(a, cx - 18, 180, cx + 18, 284, paso=12)
    a[836:842, :] *= 0.62                                                # el suelo de la escena
    a[842:] *= 0.94                                                      # y el zócalo liso
    a *= (0.9 + 0.16 * nube(n, n, 5, 5))[..., None]
    return guardar('relieve', np.clip(a, 0, 1), 90)

def tex_gola ():
    """La gola: la cornisa egipcia de hojas de palma, a rayas de colores."""
    a = lienzo(64, 64, (0.86, 0.76, 0.54))
    for k, color in enumerate(((0.3, 0.44, 0.6), (0.86, 0.76, 0.54), (0.66, 0.3, 0.2), (0.86, 0.76, 0.54), (0.4, 0.52, 0.36), (0.86, 0.76, 0.54), (0.66, 0.3, 0.2), (0.86, 0.76, 0.54))):
        a[4:52, k * 8:k * 8 + 7] = color
    a[52:58] = (0.56, 0.44, 0.28); a[58:] = (0.82, 0.72, 0.5)
    a *= (0.88 + 0.2 * nube(64, 64, 4, 4))[..., None]
    return guardar('gola', np.clip(a, 0, 1), 88)

def tex_disco ():
    """El disco solar alado del dintel: el disco rojo con sus dos cobras y las alas tendidas."""
    W, Hh = 512, 128
    base = np.tile(foto('sandstone_blocks_08', 128, 0xdcc698, 0.3), (1, 4, 1))
    a, elipse, poligono, trazo = lienzo_dibujo(Hh, W, base)
    for m in (-1, 1):
        for fila, (color, y0, largo) in enumerate((((0.3, 0.44, 0.6), 40, 232), ((0.4, 0.54, 0.38), 60, 200), ((0.68, 0.32, 0.2), 78, 150))):
            poligono([(256 + m * 26, y0), (256 + m * largo, y0 + 4), (256 + m * (largo - 16), y0 + 20), (256 + m * 26, y0 + 20)], color)
            for cx in range(40, largo, 12):
                a[y0:y0 + 20, 256 + m * cx:256 + m * cx + 2] *= 0.6
        elipse(256 + m * 34, 74, 7, 22, (0.82, 0.62, 0.26))             # las cobras
    elipse(256, 64, 34, 34, (0.5, 0.36, 0.2)); elipse(256, 64, 30, 30, (0.74, 0.26, 0.14))
    a[:10] *= 0.8; a[118:] *= 0.8
    a *= (0.9 + 0.16 * nube(Hh, W, 3, 9))[..., None]
    return guardar('disco-alado', np.clip(a, 0, 1), 90)

def tex_glifos (nombre, tono, ancho=128, alto=512, columnas=2):
    """Un paño de jeroglíficos en columnas: para las jambas (arenisca) y el obelisco (granito)."""
    a = np.tile(foto('marble_01' if nombre == 'obelisco' else 'sandstone_blocks_08', 128, tono, 0.3), (alto // 128, max(1, ancho // 128), 1))[:alto, :ancho].copy()
    if nombre == 'obelisco':
        a += (E.rng.random((alto, ancho, 1)).astype(np.float32) - 0.5) * 0.08    # el grano del granito
    paso = ancho // (columnas + 1)
    for k in range(columnas):
        c0 = paso // 2 + k * paso + (paso - 30) // 2 if columnas > 1 else ancho // 2 - 17
        a[:, c0:c0 + 2] *= 0.6; a[:, c0 + 32:c0 + 34] *= 0.6
        glifos(a, c0 + 2, 0, c0 + 32, alto, paso=13, tono=0.55)
    return guardar(nombre, np.clip(a, 0, 1), 88)

PISTA = material('pista', tex_pista(), rug=1.0)
ARENISCA = material('arenisca', de_polyhaven('sandstone_blocks_08', 512, 0xdcc698, 0.45), rug=0.95)
ARENISCA_O = material('arenisca-oscura', de_polyhaven('sandstone_blocks_08', 512, 0xc7af84, 0.5), rug=0.95)
RELIEVE = material('relieve', tex_relieve(), rug=0.95)
GOLA = material('gola', tex_gola(), rug=0.9)
DISCO = material('disco-alado', tex_disco(), rug=0.9)
JAMBA = material('jamba', tex_glifos('jamba', 0xdcc698), rug=0.95)
OBELISCO = material('obelisco', tex_glifos('obelisco', 0xb98c78, columnas=1), rug=0.6)
LOSA = material('losa', de_polyhaven('rock_ground', 512, 0xd8c298, 0.45), rug=1.0)
ARENA = material('arena', de_polyhaven('sand_01', 512, 0xe3c994, 0.35), rug=1.0)
ADOBE = material('adobe', de_polyhaven('brown_mud_dry', 512, 0x9c7c58, 0.5), rug=1.0)
CAMPO = material('campo', de_polyhaven('leafy_grass', 512, 0x7c9258, 0.4), rug=1.0)
AZOTEA = material('azotea', tex_azotea((0.78, 0.7, 0.56)))
# OJO: los colores lisos van en LINEAL.
PIEDRA_LISA = material('piedra-lisa', color=(0.6, 0.46, 0.27), rug=0.95)            # la arenisca de las esfinges, sin dibujo
PIEDRAS_E = [PIEDRA_LISA] + [material(f'piedra-lisa-{i}', color=c, rug=0.95) for i, c in enumerate([(0.5, 0.37, 0.21), (0.66, 0.52, 0.33), (0.45, 0.34, 0.22)])]
GRANITO = material('granito-gris', color=(0.24, 0.21, 0.2), rug=0.6)
ORO = material('oro', color=(0.8, 0.52, 0.1), rug=0.3)
MASTIL = material('mastil', color=(0.24, 0.13, 0.06), rug=0.8)
GALLARDETES = [material(f'gallardete-{i}', color=c, rug=0.9) for i, c in enumerate([(0.55, 0.05, 0.04), (0.8, 0.78, 0.7), (0.05, 0.16, 0.42), (0.06, 0.3, 0.14)])]
NEGRO = material('negro', color=(0.008, 0.01, 0.01))
SILLARES = material('sillares', tex_silleria('sillares', 0xd6bb88, chorros=0.1, oscuro=(0.6, 0.5, 0.36)), rug=0.95)
VEGA = material('vega', tex_vega(), rug=1.0)
MONTE_T = material('monte-tebas', color=(0.5, 0.33, 0.22), rug=1.0)
SOMBRA = material('surco', color=(0.2, 0.135, 0.07))                                  # el fondo de los surcos (sin luz)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
BRILLO_HONDO = material('brillo-hondo', color=(0.06, 0.42, 0.18), emite=1.0)
PALMA = [material(f'palma-{i}', color=c, rug=1.0) for i, c in enumerate([(0.08, 0.17, 0.05), (0.11, 0.2, 0.06)])]
TRONCO = material('tronco', color=(0.16, 0.11, 0.07))
# Lo que va sin luz (grupo 'plano') lleva el color en la BASE: con emisión, y sin
# llamarse `brillo-…`, el juego se queda con la base, que es negra, y el Nilo salía negro.
RIO = material('rio', color=(0.14, 0.34, 0.38), rug=0.2)
LAGO = material('lago', color=(0.1, 0.28, 0.32), rug=0.2)
BLANCO = material('blanco', color=(0.8, 0.79, 0.74), rug=0.7)
VELA = material('vela', color=(0.82, 0.78, 0.66), rug=0.9)
MADERA = material('madera', color=(0.2, 0.12, 0.06), rug=0.9)
MONTE_L = material('monte-lejos', color=(0.62, 0.42, 0.3), rug=1.0)                  # la montaña tebana: caliza rosada, pelada
DESIERTO = material('desierto', color=(0.66, 0.5, 0.3), rug=1.0)
FACHADAS = [material(f'f-luxor-{i}', tex_postigos(f'luxor-{i}', b, p)) for i, (b, p) in enumerate(
    [((0.9, 0.82, 0.64), (0.3, 0.42, 0.5)), ((0.86, 0.74, 0.56), (0.42, 0.3, 0.22)), ((0.93, 0.9, 0.82), (0.3, 0.44, 0.36))])]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.9, 0.88, 0.82)), (0.05, (0.74, 0.83, 0.93)), (0.22, (0.36, 0.6, 0.92)), (0.6, (0.15, 0.4, 0.85)), (1.0, (0.07, 0.26, 0.7))],
    (SOL[0], SOL[2]), 0.66, (0.3, 0.26, 0.16), ((1.0, 1.0, 1.0), (0.94, 0.95, 0.98)), cuanta_nube=0.5), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. LA CALZADA, LAS ESFINGES Y EL PALMERAL (14/12: dunas, limo y lo que hay de verdad)
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-76, 76), (-200, 96))
cerca_p = Plano(1280, 1408, -60.0, 60.0, Z_P - 16, 62.0); dromos(cerca_p)
lejos_p = Plano(1280, 1408, -320.0, 320.0, -480.0, 232.0, 64); dromos(lejos_p)
CERCA_M = material('dromos-cerca', cerca_p.guardar('dromos-cerca'), rug=1.0)
LEJOS_M = material('dromos-lejos', lejos_p.guardar('dromos-lejos'), rug=1.0)
def alto (x, z):
    if abs(x) < 8.7: return 0.0
    k = sm(8.7, 15.0, abs(x)) * sm(5.6, 9.0, math.hypot(x - BASE[0], z - BASE[1]))
    if z < Z_P - 14: return 0.5 * fbm(x / 20, z / 20) * sm(54, 70, abs(x))
    k *= 1 - sm(40, 55, abs(z - 5) - 25)
    d = 1.7 * (fbm(x / 12.0, z / 12.0) - 0.28) + 1.3 * sm(4.0, 0.0, z - Z_P) * vn(x / 6.0, 3.0) * sm(9, 13, abs(x))
    return max(-0.2, d * k)
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
xs = pasos((-60.0, -20.0, 2.6), (-20.0, -CALZADA, 1.5), (-CALZADA, CALZADA, 5.6), (CALZADA, 20.0, 1.5), (20.0, 60.0, 2.6))
malla_suelo('GN', CERCA_M, xs, pasos((Z_P - 16, PZ1, 2.3), (PZ1, 62.0, 3.0)), cerca_p.zona, alto, lambda x, z: (abs(x) < CALZADA and PZ0 < z < PZ1) or (VANO < abs(x) < X_TORRE1 - 2 and Z_P - 13 < z < Z_P - 2))
lejos_h = lambda x, z: 0.0 if abs(x) < 10 or (abs(x) < 61 and -80 < z < 63) else 2.4 * (fbm(x / 34.0, z / 34.0) - 0.25) * sm(60, 90, abs(x)) * sm(232, 190, z) * (0.15 if z < -70 else 1)
malla_suelo('GN', LEJOS_M, pasos((-320.0, -60.0, 13.0), (-60.0, 60.0, 15.0), (60.0, 320.0, 13.0)), pasos((-480.0, Z_P - 16, 18.0), (Z_P - 16, 62.0, 14.0), (62.0, 232.0, 12.0)), lejos_p.zona, lejos_h, lambda x, z: abs(x) < 60 and Z_P - 16 < z < 62)
suave('GN', CERCA_M); suave('GN', LEJOS_M)

def T (x, y, z):
    return M.Translation(V((x, y, z)))

def criosfinge (grupo, x, z, giro, fina=True, rota=False, y0=0.0):
    """Una esfinge de Karnak: cuerpo de león echado y cabeza de carnero, con el rey
    pequeño entre las patas, sobre su pedestal. `giro`: hacia dónde mira (0 = +x)."""
    m = en(x, z, y0, giro + random.gauss(0, 0.02), (random.gauss(0, 0.012), random.gauss(0, 0.012)))
    bloque(grupo, ARENISCA, m, (2.7, 1.15, 0.72), baldosa=1.6, mella=0.06)
    bloque(grupo, ARENISCA_O, m @ T(0, 0, 0.72), (2.9, 1.3, 0.12), baldosa=1.6, mella=0.04)
    y = 0.84; piel = random.choice(PIEDRAS_E)
    e = lambda a, b, c, r, sub=1: elipsoide(grupo, piel, m @ T(a, b, c), r, sub if fina else 1)
    e(-0.2, 0, y + 0.38, (1.02, 0.4, 0.42), 2)                                       # el lomo
    if rota:                                                                         # sin cabeza: se la llevaron hace siglos
        bloque(grupo, piel, m @ T(0.55, 0, y + 0.1), (0.6, 0.62, random.uniform(0.5, 0.8)), mella=0.1)
        roca(grupo, ARENISCA_O, x + random.uniform(-0.4, 0.4), z + 1.0, y0 + 0.1, 0.34, 0.8)
        return
    e(0.55, 0, y + 0.52, (0.42, 0.4, 0.56), 2)                                       # el pecho
    e(0.84, 0, y + 1.16, (0.36, 0.3, 0.36), 2)                                       # la cabeza
    if not fina:
        return
    for s in (-1, 1):
        e(-0.75, s * 0.3, y + 0.34, (0.42, 0.24, 0.4))                               # las ancas
        bloque(grupo, piel, m @ T(1.0, s * 0.3, y), (0.9, 0.22, 0.2), mella=0.04)    # las patas de delante
        torno(grupo, piel, m @ T(0.74, s * 0.36, y + 1.08) @ mathutils.Euler((math.pi / 2, 0, 0)).to_matrix().to_4x4(),
              [(0.33, -0.07), (0.33, 0.07)], lados=10)                               # los cuernos, enroscados
    e(1.14, 0, y + 1.0, (0.22, 0.16, 0.17))                                          # el hocico
    bloque(grupo, piel, m @ T(1.16, 0, y), (0.24, 0.24, 0.62), mella=0.03)           # el rey, a su amparo
    e(1.16, 0, y + 0.72, (0.11, 0.11, 0.12))

X_ESF = 9.9
i_ = 0
for z in np.arange(6.0, Z_P + 4.0, -3.4):
    for s in (-1, 1):
        i_ += 1
        if (s > 0 and abs(z - BASE[1]) < 6.4) or i_ % 11 == 5:
            continue                                                                # el claro de la base alien, y alguna que falta
        criosfinge('EV', s * X_ESF, float(z), math.pi if s > 0 else 0.0, rota=i_ % 7 == 3, y0=-0.04)
for z in np.arange(14.8, 226.0, 4.4):                                                # y las de más allá, que solo salen en el vuelo
    for s in (-1, 1):
        criosfinge('T', s * X_ESF, float(z), math.pi if s > 0 else 0.0, fina=False, rota=random.random() < 0.2)
cabe = lambda x, z: abs(x) > 12.4 and math.hypot(x - BASE[0], z - BASE[1]) > 7.0 and z > Z_P + 2.5
def planta (x, z, c):
    palma_rica('EV' if c and abs(x) < 20 else 'T', x, z, (alto if abs(x) < 60 and z < 62 else lejos_h)(x, z) - 0.1, random.uniform(6.5, 12.5), random.random() * 6.28, random.uniform(0.3, 2.0), hojas=12 if c else 8, cocos=3 if c else 0)
for x, z in ((-13.0, 5.0), (-13.6, -11.5), (-12.9, -19.0), (-14.6, -33.0), (-13.2, -50.0), (13.0, 1.5), (14.4, -9.0), (12.9, -21.0), (14.0, -32.0), (13.6, -57.5)):
    planta(x, z, True)
bosquete(62, (-56, 56, Z_P + 4, 60), lambda x, z: cabe(x, z) and verde(x, z) > 0.05, planta, 0.3, 8.0)
bosquete(84, (-230, 230, 62, 226), lambda x, z: cabe(x, z) and verde(x, z) > 0.02, planta, 0.3, 14.0)
bosquete(36, (-200, 220, -50, 62), lambda x, z: abs(x) > 62 and verde(x, z) > 0.02, planta, 0.3, 14.0)
matorral(420, (-50, 50, Z_P + 3, 50), cabe, alto, verde, secas=0.5)
for _ in range(170):                                                                 # la hierba de camello y las piedras del desierto
    x, z = random.choice((-1, 1)) * random.uniform(11.8, 50), random.uniform(Z_P + 3, 50)
    if not cabe(x, z): continue
    g = 'EV' if abs(x) < 18 and z < 8 else 'T'
    (barron(g, x, z, alto(x, z), random.uniform(0.4, 0.8), 9) if random.random() < 0.55 else roca(g, ARENISCA_O, x, z, alto(x, z), random.uniform(0.15, 0.6), 0.7))
for x0, z0, n in ((-19.5, -24.0, 9), (21.0, -30.0, 8), (-22.0, 14.0, 10), (20.0, 12.0, 9)):      # las filas de bloques con relieves, sobre sus bancadas
    for i in range(n):
        for k in range(1 if random.random() < 0.6 else 2):
            z = z0 - i * 1.7
            bloque('EV' if abs(x0) < 20 and z < 8 else 'T', random.choice((ARENISCA, ARENISCA_O, JAMBA)), en(x0 + random.gauss(0, 0.12), z, alto(x0, z) + 0.75 * k, random.gauss(0, 0.08)), (random.uniform(1.2, 2.0), random.uniform(1.0, 1.5), random.uniform(0.6, 0.8)), baldosa=1.6, mella=0.08)
for x0, x1, z0, z1 in ((-28.0, -16.0, -52.0, -50.6), (-28.0, -26.6, -50.0, -38.0), (17.0, 30.0, -58.0, -56.6), (-34.0, -18.0, 26.0, 27.4), (19.0, 20.4, 20.0, 34.0)):     # adobe de las casas de los sacerdotes
    ruina_muro('T', [ADOBE], x0, x1, z0, z1, 2.4, 1.5, (0.2, 1.1), 3.0, 0.14, -0.2)
andamio('EV', -13.0, Z_P + 1.6, 6.6, 8.0); andamio('T', 24.0, Z_P + 1.7, 8.0, 12.0)
camello('EV', -12.6, -26.5, alto(-12.6, -26.5), 0.7); camello('EV', 12.6, -14.6, alto(12.6, -14.6), 2.6, False); camello('T', -15.5, -29.0, alto(-15.5, -29.0), -0.6)
calesa('EV', -12.4, -5.6, 0.4, 0.1); puesto('EV', 12.6, -26.4, math.pi, alto(12.6, -26.4), mt('v-tela-1')); puesto('EV', -12.6, -42.6, 0.0, alto(-12.6, -42.6), mt('v-tela-4')); cajas('EV', -12.2, -46.4, alto(-12.2, -46.4), 4)
coche_vivo('EV', 13.0, -52.5, 0.7, 0.05, mt('v-tela-3')); coche_vivo('EV', -13.4, -57.0, -0.6, 0.05, quemado=True)
sacos('EV', -8.2, 2.0, 1.5); sacos('EV', 8.2, 1.3, 1.6); sacos('EV', -10.6, -38.6, 1.4); bidon('EV', 8.6, -35.0); bidon('EV', 8.7, -36.2, 0.0, None, True)
escombro('EV', [ARENISCA, ARENISCA_O], 8.9, -59.0, 1.6, 10); escombro('EV', [ARENISCA, ARENISCA_O], -9.2, -60.0, 1.7, 12)
# El claro de la base alien: un ruedo de losa con su bordillo.
torno('P', ARENISCA, en(BASE[0], BASE[1]), [(5.15, -0.1), (5.15, 0.42), (4.7, 0.42), (4.7, 0.04)], lados=28, u_rep=12, v_m=1.2, tapas=(False, False))
cara('P', LOSA, [P(BASE[0] + 4.7 * math.cos(2 * math.pi * i / 28), BASE[1] + 4.7 * math.sin(2 * math.pi * i / 28), 0.04) for i in range(28)], hacia=ARRIBA, baldosa=3.0)

# ==================================================================================
# 3. EL PILONO: LAS DOS TORRES Y EL PASO
# ==================================================================================
Z_ATRAS = Z_P - FONDO_P
TALUD = 2.4                                                                         # lo que se mete cada cara de abajo arriba
ALTOS = {-1: 22.5, 1: ALTO_P}                                                       # la del norte se quedó (o cayó) mucho más baja
def torre_p (s):
    """Una torre del pilono: en talud, de sillares sin labrar; los surcos de los mástiles, las
    ventanas de las grapas, hiladas salidas o comidas y lo alto a medio poner."""
    AL = ALTOS[s]; tl = TALUD * AL / ALTO_P
    b = [(s * X_TORRE0, Z_P), (s * X_TORRE1, Z_P), (s * X_TORRE1, Z_ATRAS), (s * X_TORRE0, Z_ATRAS)]            # la base
    t = [(s * (X_TORRE0 + 0.5), Z_P - tl), (s * (X_TORRE1 - tl), Z_P - tl), (s * (X_TORRE1 - tl), Z_ATRAS + tl), (s * (X_TORRE0 + 0.5), Z_ATRAS + tl)]
    centro = P(s * (X_TORRE0 + X_TORRE1) / 2, (Z_P + Z_ATRAS) / 2, AL / 2)
    for i in range(4):
        j = (i + 1) % 4
        q = [P(b[i][0], b[i][1], 0.0), P(b[j][0], b[j][1], 0.0), P(t[j][0], t[j][1], AL), P(t[i][0], t[i][1], AL)]
        cara('P', SILLARES, q, hacia=(q[0] + q[2]) / 2 - centro, baldosa=10.0)
    cara('P', ARENISCA_O, [P(x, z, AL) for x, z in t], hacia=ARRIBA, baldosa=3.0)
    cz = lambda y: Z_P - TALUD * y / ALTO_P                                          # la cara, a la altura y
    for _ in range(190):                                                            # sillares salidos, y huecos de los que faltan
        x, y = s * random.uniform(X_TORRE0 + 1.4, X_TORRE1 - 3.5), round(random.uniform(0.3, AL - 1.5) / 1.02) * 1.02
        w = random.uniform(1.0, 2.8)
        if random.random() < 0.8:
            bloque('EV' if y < 13 and abs(x) < 24 else 'T', random.choice((SILLARES, ARENISCA_O, ARENISCA)), en(x, cz(y) - 0.3, y), (w, random.uniform(0.75, 1.05), 1.0), baldosa=5.0, mella=0.07)
        elif abs(x) > 9:
            cara('EP', SOMBRA, [P(x - w / 2, cz(y) + 0.03, y), P(x + w / 2, cz(y) + 0.03, y), P(x + w / 2, cz(y + 0.9) + 0.03, y + 0.9), P(x - w / 2, cz(y + 0.9) + 0.03, y + 0.9)], hacia=V((0, -1, 0.1)))
    for k in range(2, int(AL / 1.02), 3):                                           # hiladas enteras que sobresalen un dedo
        y = k * 1.02; x0 = X_TORRE0 + random.uniform(0.6, 8); x1 = min(X_TORRE1 - 4, x0 + random.uniform(10, 36))
        bloque('T' if y > 13 else 'EV', SILLARES, en(s * (x0 + x1) / 2, cz(y) - 0.42, y), (x1 - x0, 1.0, 0.98), baldosa=10.0, mella=0.04)
    for x in (12.5, 22.0, 35.0, 45.0):                                              # los surcos de los mástiles, con sus ventanas encima
        top = AL * 0.72
        cara('EP', SOMBRA, [P(s * (x - 0.8), cz(0) + 0.13, 0.0), P(s * (x + 0.8), cz(0) + 0.13, 0.0), P(s * (x + 0.8), cz(top) + 0.13, top), P(s * (x - 0.8), cz(top) + 0.13, top)], hacia=V((0, -1, TALUD / ALTO_P)))
        for y in (AL * 0.5, AL * 0.8):
            cara('EP', NEGRO, [P(s * x + a_, cz(y + c) + 0.2, y + c) for a_, c in ((-0.6, 0), (0.6, 0), (0.6, 1.7), (-0.6, 1.7))], hacia=V((0, -1, 0)))
    # Arriba, desigual: las hiladas de lo alto se quedaron a medio poner.
    for fila in range(3 if s < 0 else 2):
        x = X_TORRE0 + 1.5
        while x < X_TORRE1 - 5.0:
            largo = random.uniform(1.6, 4.5)
            if vn(x / 7.0, s * 5.0) > 0.36 + 0.17 * fila:
                for zz_ in (Z_P - tl - 1.2, Z_P - tl - 4.5):
                    bloque('T', SILLARES, en(s * (x + largo / 2), zz_ + random.gauss(0, 0.2), AL + fila * 1.0), (largo, random.uniform(2.2, 3.4), 1.02), baldosa=5.0, mella=0.06)
            x += largo
for s in (-1, 1):
    torre_p(s)
print('PILONO', ALTO_P, 'm')
for i in range(9):                                                                  # la rampa de adobe con que lo levantaron, que sigue detrás
    ruina_muro('T', [ADOBE], 20.0, 50.0, Z_ATRAS - 2.2 - i * 2.6, Z_ATRAS + 0.2 - i * 2.6, 13.0 - i * 1.4, 3.4, (0.72, 1.05), 4.0, 0.1)
# El paso entre las torres, abierto hasta arriba: el pilono nunca tuvo dintel.
rect('P', LOSA, -VANO, VANO, Z_ATRAS, Z_P, 0.03, 3.0)                                # el suelo del paso (un dedo sobre la arena del recinto)
# Al fondo del paso, una membrana de resina que tapa el patio: a oscuras, con lo que alumbra dentro.
techo_m = [(VANO + 0.4, 15.0), (2.6, 12.6), (1.5, 13.2), (0.4, 10.8), (-0.9, 12.0), (-2.2, 11.4), (-VANO - 0.4, 14.4)]
for zz_, h_ in ((Z_ATRAS + 0.9, -1), (Z_ATRAS + 0.85, 1)):
    cara('EP', NEGRO, [P(-VANO - 0.4, zz_, 0.0), P(VANO + 0.4, zz_, 0.0)] + [P(x, zz_, y) for x, y in techo_m], hacia=V((0, h_, 0)))
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
for _ in range(22):                                                                 # los cabos de resina, de torre a torre
    s, y = random.choice((-1, 1)), random.uniform(5.0, 19.0)
    z = random.uniform(Z_ATRAS + 1.2, Z_P - 3.0)
    a_, b_ = P(s * (VANO + 0.5), z, y), P(-s * (VANO + 0.5), z + random.uniform(-2, 2), y + random.uniform(-3, 2))
    m_ = (a_ + b_) / 2 - V((0, 0, random.uniform(0.6, 2.4)))
    g_ = random.uniform(0.08, 0.28)
    barra('EV', RESINA, a_, m_, g_); barra('EV', RESINA, m_, b_, g_)
for _ in range(46):
    x, y, r = random.uniform(-3.5, 3.5), random.triangular(0.2, 11.0, 1.0), random.uniform(0.05, 0.2)
    cara('EP', VERDE if r < 0.13 else BRILLO_HONDO, [P(x + r * math.cos(a_), Z_ATRAS + 0.95, y + r * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 7, endpoint=False)], hacia=V((0, -1, 0)))

comprobar_paso(('E', 'EP', 'P', 'EV'), z_lejos=Z_P + 0.5)

# ==================================================================================
# 4. LO QUE SOLO SE VE EN EL VUELO: KARNAK, EL PALMERAL, EL NILO Y LA MONTAÑA TEBANA
# ==================================================================================
def columna_papiro (grupo, x, z, alto, r, abierta=False):
    """Una columna de papiro: el fuste hinchado abajo y el capitel, cerrado o abierto en campana."""
    cap = [(r * 0.9, alto * 0.8), (r * 1.7, alto * 0.97), (r * 1.7, alto)] if abierta else [(r * 0.95, alto * 0.8), (r * 1.1, alto * 0.88), (r * 0.8, alto)]
    torno(grupo, ARENISCA_O, en(x, z), [(r * 0.9, 0.0), (r * 1.08, alto * 0.12), (r * 0.9, alto * 0.78)] + cap, lados=8, u_rep=3, v_m=4.0, tapas=(False, True))

# El primer patio: las columnatas de los lados, la columna de Taharqa y el templete de Ramsés III.
for z in np.arange(Z_ATRAS - 3.0, -146.0, -5.2):
    for s in (-1, 1):
        columna_papiro('T', s * 44.0, float(z), 7.4, 1.0)
for s in (-1, 1):
    viga('T', ARENISCA, min(s * 43.0, s * 45.0), max(s * 43.0, s * 45.0), -148.0, Z_ATRAS - 1.0, 7.4, 8.5, u_m=3.0)
    ruina_muro('T', [ARENISCA, ARENISCA_O], min(s * 47.0, s * 51.0), max(s * 47.0, s * 51.0), -150.0, Z_ATRAS, 10.4, 5.0, (0.5, 1.0))
columna_papiro('T', -7.0, -108.0, 19.0, 1.5, abierta=True)
caja('T', ARENISCA, 30.0, 46.0, -128.0, -106.0, 0.0, 8.0, techo=ARENISCA_O, baldosa=3.0)
# El segundo pilono, medio caído, y detrás la sala hipóstila: el bosque de columnas.
for s in (-1, 1):
    ruina_muro('T', [SILLARES, ARENISCA], min(s * 5.0, s * 50.0), max(s * 5.0, s * 50.0), -160.0, -150.0, 17.0 if s > 0 else 13.0, 4.0, (0.4, 1.0))
for z in np.arange(-166.0, -214.0, -8.0):
    for s in (-1, 1):
        columna_papiro('T', s * 4.6, float(z), 21.0, 1.7, abierta=True)               # la nave central, de capiteles abiertos
        for x in np.arange(11.0, 50.0, 6.4):
            columna_papiro('T', s * float(x), float(z) + 1.5, 13.0, 1.25)
for s in (-1, 1):
    viga('T', ARENISCA, min(s * 3.6, s * 5.6), max(s * 3.6, s * 5.6), -214.0, -164.0, 21.0, 22.6, u_m=3.0)
    for x in np.arange(11.0, 50.0, 6.4):                                              # los arquitrabes, y alguna losa del techo que aguanta
        for z in np.arange(-166.0, -206.0, -8.0):
            if vn(x / 9.0 * s, z / 13.0) > 0.34: bloque('T', ARENISCA, en(s * float(x), float(z) - 2.5, 13.0), (1.9, 8.1, 1.4), baldosa=3.0, mella=0.06)
            if vn(x / 12.0 * s + 9, z / 14.0) > 0.66: bloque('T', ARENISCA_O, en(s * (float(x) + 3.2), float(z) - 2.5, 14.4), (6.8, 5.0, 0.7), baldosa=3.0, mella=0.06)
    ruina_muro('T', [ARENISCA, JAMBA], min(s * 51.0, s * 53.0), max(s * 51.0, s * 53.0), -216.0, -162.0, 13.5, 4.0, (0.5, 1.0))
# Los pilonos de dentro, los dos obeliscos y el santuario.
for z, alto_ in ((-226.0, 8.0), (-246.0, 6.5), (-268.0, 5.0)):
    for s in (-1, 1):
        ruina_muro('T', [SILLARES, ARENISCA_O], min(s * 4.0, s * 40.0), max(s * 4.0, s * 40.0), z - 6.0, z, alto_ * 1.5, 3.6, (0.3, 1.0))
for ox, oz, alto_ in ((7.0, -236.0, 17.0), (-8.5, -256.0, 23.0)):
    torno('T', OBELISCO, en(ox, oz, 0.0, math.pi / 4), [(1.5, 0.0), (1.0, alto_ - 1.8)], lados=4, u_rep=4, v_m=alto_, tapas=(False, False))
    torno('T', ORO, en(ox, oz, alto_ - 1.8, math.pi / 4), [(1.0, 0.0), (0.0, 1.8)], lados=4, tapas=(False, False))
for a_, b_, c_, d_ in ((-36, 36, -341, -338), (-36, -33, -338, -276), (33, 36, -338, -276), (-20, 20, -306, -303), (-12, -9, -303, -280), (9, 12, -303, -280)):
    ruina_muro('T', [ARENISCA, ARENISCA_O], a_, b_, c_, d_, 8.0, 4.0, (0.35, 1.0))
escombro('T', [ARENISCA, ARENISCA_O], 0.0, -320.0, 16.0, 60, 0.0, (0.6, 1.8)); escombro('T', [ARENISCA, ARENISCA_O], -24.0, -120.0, 12.0, 40, 0.0, (0.5, 1.6))
for z in np.arange(-336.0, -280.0, 7.0):
    for x in np.arange(-30.0, 31.0, 7.5):
        if random.random() < 0.5:
            columna_papiro('T', float(x), float(z), 9.5, 0.8)
# El lago sagrado, al sur, y la muralla de adobe que lo rodea todo.
rect('CP', LAGO, 70.0, 190.0, -330.0, -248.0, 0.25, 30.0)
franja('T', ARENISCA_O, [(66.0, -334.0), (194.0, -334.0), (194.0, -244.0), (66.0, -244.0)], 0.3, [(70.0, -330.0), (190.0, -330.0), (190.0, -248.0), (70.0, -248.0)], 0.3, ARRIBA, u_baldosa=3.0)
MURO = [(-290.0, Z_ATRAS + 1.0), (-X_TORRE1 - 0.2, Z_ATRAS + 1.0), (X_TORRE1 + 0.2, Z_ATRAS + 1.0), (290.0, Z_ATRAS + 1.0), (290.0, -460.0), (-290.0, -460.0)]
# A TRAMOS, y sin que un lienzo se meta en el de la esquina: con la luz en los
# vértices, un muro de 580 m de una pieza cuyas esquinas quedan DENTRO del muro
# de al lado se hornea entero a oscuras (salía una raya negra detrás del templo).
for i in (0, 2, 3, 4, 5):
    (ax, az), (bx, bz) = MURO[i], MURO[(i + 1) % 6]
    n = max(1, int(round(math.hypot(bx - ax, bz - az) / 45.0)))
    for k in range(n):
        x0, z0, x1, z1 = ax + (bx - ax) * k / n, az + (bz - az) * k / n, ax + (bx - ax) * (k + 1) / n, az + (bz - az) * (k + 1) / n
        if abs(bx - ax) > abs(bz - az):
            x0, x1 = max(-286.6, min(x0, x1)), min(286.6, max(x0, x1))
            ruina_muro('T', [ADOBE], x0, x1, az - 6.0, az, 11.0, 7.5, (0.45, 1.05), 5.0, 0.12)
        else:
            ruina_muro('T', [ADOBE], ax - 5.0 if ax > 0 else ax, ax if ax > 0 else ax + 5.0, min(z0, z1), max(z0, z1), 11.0, 7.5, (0.45, 1.05), 5.0, 0.12)

# El palmeral, las casas de Karnak y los campos hasta el río.
for x0, x1, z0, z1 in ((-1500, -320, -1500, 232), (320, 1500, -1500, 232), (-320, 320, -1500, -480)):
    suelo('G', ARENA, x0, x1, z0, z1, 0.0, 10.0)
orilla_r = lambda x: RIO_Z + 16.0 * math.sin(x / 130.0) + 9.0 * math.sin(x / 47.0 + 1)                  # la ribera, que culebrea
uv_v = lambda x, z: (min(0.999, max(0.001, (x + 1500) / 3000)), min(0.999, max(0.001, 1 - (z - 200) / 1300)))
xv = pasos((-1500.0, 1500.0, 30.0))
for a, b in zip(xv, xv[1:]):
    for q in ([(a, orilla_r(a)), (b, orilla_r(b)), (b, 232.0), (a, 232.0)], [(a, 1500.0), (b, 1500.0), (b, orilla_r(b) + 520 + 20 * math.sin(b / 90)), (a, orilla_r(a) + 520 + 20 * math.sin(a / 90))]):
        cara('G', VEGA, [P(x, z, 0.0) for x, z in q], uvs=[uv_v(x, z) for x, z in q], hacia=ARRIBA)
for _ in range(330):                                                                 # el palmeral de la vega y las dos orillas
    x = random.gauss(0, 420); z = random.uniform(236.0, RIO_Z - 26.0) if random.random() < 0.6 else RIO_Z + 570 + random.random() * 200
    if abs(x) < 17.0 or vn(x / 40.0, z / 40.0) < 0.45:
        continue
    palmera('T', TRONCO, PALMA, x, z, alto=random.uniform(8.0, 13.0))
fa = FACHADAS + [ADOBE]
n_ed = barrio('T', fa, (-640, -335, -420, 215), AZOTEA, (), 0, 0.12, 7.0, (13, 21), (12, 17), (4, 4, 7, 7, 10), 0.28, 0.2)
n_ed += barrio('T', fa, (335, 640, -420, 215), AZOTEA, (), 0, -0.08, 7.0, (13, 21), (12, 17), (4, 4, 7, 7, 10), 0.28, 0.2)
n_ed += barrio('T', fa, (-460, 460, -800, -500), AZOTEA, (), 0, 0.06, 18.0, (16, 28), (14, 20), (4, 7, 10), 0.35, 0.1)
print('EDIFICIOS', n_ed)
# El Nilo, con sus falucas, la otra orilla y la montaña tebana con su cima en pirámide.
rect('CP', RIO, -3200.0, 3200.0, RIO_Z, RIO_Z + 520.0, -0.6, 200.0)
for _ in range(14):
    x, z = random.uniform(-900.0, 900.0), random.uniform(RIO_Z + 40.0, RIO_Z + 480.0)
    g = random.uniform(-0.3, 0.3)
    faluca_viva('T', x, z, math.pi / 2 + g, -0.6, 15.0)
for x0, x1, z0, z1, mat in ((-3200.0, 3200.0, 1500.0, 2300.0, DESIERTO), (-3200.0, -1500.0, -3200.0, 1500.0, DESIERTO), (1500.0, 3200.0, -3200.0, 1500.0, DESIERTO), (-1500.0, 1500.0, -3200.0, -1500.0, DESIERTO)):
    rect('CP', mat, x0, x1, z0, z1, -0.3, 200.0)
cordillera('T', (MONTE_T, MONTE_L), [(-2500, 60), (-2000, 210), (-1600, 160), (-1250, 260), (-900, 230), (-600, 320), (-350, 300), (-120, 350), (60, 430), (190, 540), (300, 455), (460, 340), (700, 360), (1000, 250), (1400, 290), (1900, 160), (2500, 50)], 60.0, 2750.0, 900.0, nx=170, nz=13, giro=math.pi, corte=0.42, espolon=0.65)        # la montaña tebana, con el-Qurn
for cx_, cz_, g_ in ((0.0, -2500.0, 0.0), (-2500.0, -300.0, 1.5), (2500.0, -300.0, -1.5)):                  # y el desierto de Arabia, al este
    pico = [(-2400, 30)]
    while pico[-1][0] < 2400: pico.append((pico[-1][0] + random.uniform(150, 380), random.uniform(70, 130) if len(pico) % 2 else random.uniform(130, 230)))
    cordillera('T', (MONTE_T, MONTE_L), pico, cx_, cz_, 700.0, nx=100, nz=7, giro=g_, corte=0.4, espolon=0.5)

cupula('CP', CIELO, 3300.0, 0.0, -60.0)

# ==================================================================================
# 5. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'P': ('luzS-pista', 'atlas', 'luzS'),
        'E': ('luzE', 'atlas', 'luzE'),
        'GN': ('luzG-cerca', 'planta', 'luzG'),
        'EV': ('vert-cerca', 'vert', None),
        'KV': ('vert-colosos', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'C': ('luzC', 'atlas', 'luzC'),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-luxor', ['P', 'E', 'GN', 'EV', 'KV', 'EP']), ('lugar-luxor-ciudad', ['C', 'G', 'T', 'CP'])],
    # Mediodía: el sol casi a plomo, blanco y fuerte; sombras cortas y duras.
    sol_hacia=SOL, sol_color=(1.0, 0.9, 0.72), sol_fuerza=7.0, sol_ancho=1.5, cielo_fuerza=0.09, cielo_altura=62, cielo_giro=150,
    escala=0.56, satura=0.85, no_alumbran=('CP',), suaves=(), fundir=True)
