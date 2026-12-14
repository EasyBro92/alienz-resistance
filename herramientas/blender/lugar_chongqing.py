# Chongqing: el paseo del río al pie de Hongyadong, de noche (10/10/2026).
#   blender -b -P herramientas/blender/lugar_chongqing.py              (entero)
#   blender -b -P herramientas/blender/lugar_chongqing.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_chongqing.py -- --reusar  (retocar la luz)
#
# Sitio, entrada y hora elegidos por mí (Isidro, 10/10: «elige tú y sigue sin
# parar»). Chongqing es Hongyadong: once pisos de casas sobre pilotes colgadas del
# acantilado, encendidas en oro. Los alienz EN NAVE (es la misión grande de
# China); DE NOCHE, que es cuando el sitio es el sitio.
#
# Cómo está puesto. Se juega en el paseo del Jialing, mirando al acantilado:
#   · HONGYADONG LLENA EL FONDO, a su tamaño (55 m y más de 200 de largo): jugando
#     se ven sus tres primeros pisos de aleros encendidos, de lado a lado, y en la
#     llegada entero, con las torres de la ciudad encima.
#   · A la izquierda, el pretil y el río, negro, con los reflejos; a la derecha,
#     los puestos con sus farolillos y sus rótulos, y la base alien en un ruedo.
#   · Solo en el vuelo: el puente de Qiansimen encendido y la ciudad en el risco.
#   · LA LUZ: casi no hay (una luna azulada). Lo que brilla va sin luz, y la
#     claridad que echa Hongyadong sobre el paseo va PINTADA en el suelo.

import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import *
import vida as VD

H.HOJA_POR_CARA = True

SOL = (-0.3, 0.75, 0.6)                  # la luna: alta, a la espalda y algo a la izquierda
iniciar('chongqing', 3322, eje=(0.0, -80.0), encendidas=0.2, reflejo=(0.2, 0.14, 0.1))

RIO_Y = -8.0
PRETIL = 9.5                             # a la izquierda, el río
ZH = -92.0                               # la cara del primer piso de Hongyadong
PISOS, ALTO_P, REMETE = 11, 5.0, 2.4
BASE = (12.6, -44.0)

# ==================================================================================
# 1. TEXTURAS Y MATERIALES
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -9.2, 9.2, -61.6, 12.4
Z_FAROLAS = [float(z) for z in np.arange(6.0, -62.0, -13.0)]
Z_PUESTOS = (2.0, -6.0, -14.5, -23.0, -58.0, -66.0, -74.0)
def _pretil (z, n):
    """Hasta dónde llega el paseo sobre el río: con sus miradores, nunca recto."""
    k = (n(z / 9.0, 4.4) - 0.46) * 3.2
    return 9.5 + 3.4 * (np.clip(k, 0, 1) if n is vn_np else max(0.0, min(1.0, k)))
pretil = lambda z: _pretil(z, vn)
GRECA = np.array([[1, 1, 1, 1, 1, 1, 1, 0], [1, 0, 0, 0, 0, 0, 1, 0], [1, 0, 1, 1, 1, 0, 1, 0], [1, 0, 1, 0, 0, 0, 1, 0], [1, 0, 1, 1, 1, 1, 1, 0], [1, 0, 0, 0, 0, 0, 0, 0], [1, 1, 1, 1, 1, 1, 1, 1], [0, 0, 0, 0, 0, 0, 0, 0]], np.float32)
def paseo (p):
    """El paseo del Jialing en planta, mojado y de noche: losas de granito, las bandas de arenisca roja
    con su greca cada doce metros, el oro de Hongyadong estirado en reflejos, las farolas, los charcos;
    a la derecha la calle, con su asfalto brillante."""
    mx, mz = p.mx, p.mz
    tonos = ((0.5, 0.5, 0.54), (0.42, 0.43, 0.48), (0.57, 0.56, 0.58), (0.47, 0.45, 0.48), (0.37, 0.38, 0.45))
    p.a = p.losas(0.9, 0.9, tonos, 0.03, 0.34) * (0.78 + 0.36 * p.nb(5))[..., None]
    banda = np.abs(((mz + 6.0) % 12.0) - 6.0)
    roja = np.array((0.56, 0.3, 0.22), np.float32) * (0.75 + 0.4 * p.nb(0.7))[..., None]
    p.pinta((0.62 - banda) * 12 * (mx < 15.4), roja)
    g = GRECA[(((mz * 8.0) % 8).astype(int)), ((mx * 8.0) % 8).astype(int)]
    p.pinta(g * (banda < 0.5) * (mx < 15.4) * 0.5 * np.clip(p.nb(2) * 2 - 0.2, 0, 1), (0.2, 0.1, 0.09))
    p.pinta((0.16 - np.abs(np.abs(mx) - 8.3)) * 14 * 0.7, (0.2, 0.2, 0.24))
    p.pinta((mx - 15.4) * 4 * (18.4 - mx > 0), p.foto('brown_mud_dry', 0x4a4038, 0.5)); p.pinta((mx - 15.6) * 4 * (18.2 - mx > 0) * np.clip(p.nb(2.5) * 4 - 1, 0, 1), p.hierba(0x40603a, 0x4c5a34))
    p.calzada(mx - 25.0 - 0.6 * np.sin(mz / 30.0), 5.2)
    for zc in (-34.0, 22.0): p.pinta((np.abs(mz - zc) < 2.0) * (np.abs(mx - 25) < 5.0) * ((mx % 1.2) < 0.6) * 0.8, (0.8, 0.79, 0.74))          # pasos de peatones
    mojado = np.clip((p.nb(6, 4) - 0.36) * 4, 0, 1)
    p.a *= (1 - 0.26 * mojado)[..., None]
    charco = np.clip((p.nb(4.2, 2.4) - 0.66) * 9, 0, 1)
    p.pinta(charco * 0.6, np.array((0.2, 0.19, 0.3), np.float32))
    cerca_h = np.exp(-np.clip(mz - ZH, 0, 999) / 40.0)
    rayas_ = np.clip((p.nb(14.0, 0.45) - 0.5) * 3.4, 0, 1) * np.clip((p.nb(5.0, 1.6) - 0.3) * 2.4, 0, 1)
    oro = 0.5 * np.exp(-np.clip(mz - ZH, 0, 999) / 24.0) + (0.16 + 1.15 * cerca_h) * rayas_ * (0.35 + 0.65 * mojado) + 0.5 * charco * cerca_h
    p.a += oro[..., None] * np.array((0.6, 0.35, 0.1), np.float32)
    blanca = np.zeros_like(mx, np.float32); rojo = blanca.copy()
    for z in list(Z_FAROLAS) + [19.0, 32.0, 45.0]:
        for x in (-7.9, 8.3):
            if x > 0 and abs(z - BASE[1]) < 8: continue
            blanca += 0.8 * np.exp(-(((mx - x) / 2.5) ** 2 + ((mz - z) / 2.5) ** 2)) + (0.4 * mojado + 0.6 * charco) * np.exp(-(((mx - x) / 0.5) ** 2 + ((mz - z - 3.0) / 4.0) ** 2))
    for z in Z_PUESTOS: rojo += np.exp(-(((mx - 10.2) / 2.0) ** 2 + ((mz - z) / 3.2) ** 2))
    p.a += np.clip(blanca, 0, 1.3)[..., None] * np.array((0.42, 0.37, 0.28), np.float32) + np.clip(rojo, 0, 1)[..., None] * np.array((0.46, 0.12, 0.05), np.float32)
    for c, k in (((0.5, 0.06, 0.1), 22.6), ((0.5, 0.46, 0.36), 27.4)):                # las luces de los coches, corridas en el asfalto
        p.a += (np.exp(-((mx - k) / 0.5) ** 2) * np.clip((p.nb(16, 2) - 0.4) * 3, 0, 1) * 0.6)[..., None] * np.array(c, np.float32)
def tex_pista ():
    p = Plano(1024, 3072, PX0, PX1, PZ0, PZ1, 256)
    paseo(p)
    q = Huellas(p.a, PX0, PX1, PZ0, PZ1)
    gastar(q, ((4.4, -15.0, 1.4), (-4.6, -36.0, 1.5), (1.4, -54.0, 1.2)), hojas=((0.6, 0.08, 0.05), (0.7, 0.14, 0.06), (0.5, 0.4, 0.2)), hierba=False)
    q.pisadas(20, -7.5, 7.5)
    return guardar('pista', np.clip(q.a, 0, 1), 88)

def tex_piso (nombre, k_=1.0, muro=(0.16, 0.05, 0.025)):
    """Cuatro vanos (12 × 3,5 m) de Hongyadong: pilares de madera, celosías encendidas en oro, alguna
    ventana de otro color o a oscuras, la barandilla de aspas y la gente a contraluz."""
    W, Hh = 512, 160
    a = lienzo(Hh, W, muro) * (0.75 + 0.5 * nube(Hh, W, 5, 14))[..., None]
    yy, xx = np.mgrid[0:Hh, 0:W]
    for k in range(4):
        x0 = k * 128
        v = random.random()
        oro = np.array((1.0, 0.64, 0.2) if v < 0.62 else (1.0, 0.8, 0.45) if v < 0.8 else (1.0, 0.36, 0.12) if v < 0.92 else (0.2, 0.12, 0.1), np.float32) * random.uniform(0.75, 1.1)
        tipo = random.random()
        d = (xx >= x0 + 12) & (xx < x0 + 120) & (yy >= 26) & (yy < 116)
        u, w = (xx - x0 - 66) / 54.0, (yy - 66) / 50.0
        a[d] = (oro * (0.6 + 0.55 * np.exp(-(u * u + w * w)))[..., None])[d]
        paso_ = 18 if tipo < 0.5 else 27
        reja = d & ((((xx - x0 - 12) % paso_) < 3) | ((((yy - 26) % (12 if tipo < 0.5 else 44)) < 3))) if tipo < 0.8 else d & (((xx - x0 - 12) % 54) < 4)
        a[reja] = (0.2, 0.06, 0.025)
        for _ in range(random.randint(0, 3)):                                        # la gente, asomada
            c = x0 + random.randint(20, 108); a[82:118, c - 5:c + 5] = (0.06, 0.025, 0.02); a[72:83, c - 4:c + 4] = (0.06, 0.025, 0.02)
        a[:, x0:x0 + 11] = np.array((0.42, 0.09, 0.04)) * np.clip(1.2 - np.abs(np.arange(11) - 4) / 9, 0.4, 1.2)[None, :, None]
    a[114:119] = (0.5, 0.18, 0.07); a[146:152] = (0.4, 0.13, 0.05)
    asp = (yy >= 119) & (yy < 146); a[asp] *= 0.5; a[asp & ((((xx + yy) % 20) < 3) | (((xx - yy) % 20) < 3))] = (0.5, 0.2, 0.08)
    a[152:] = (0.08, 0.03, 0.02); a[:9] = (1.0, 0.74, 0.3); a[9:20] = (0.44, 0.11, 0.05)
    return guardar(nombre, np.clip(a * k_, 0, 1), 90)

def tex_bloque (nombre, muro):
    """Doce metros por doce de un bloque de viviendas: ventanas, unas con luz y otras no, aparatos de aire,
    ropa tendida y churretes."""
    n = 512
    a = lienzo(n, n, muro) * (0.7 + 0.5 * nube(n, n, 4, 16))[..., None]
    for f in range(4):
        for c in range(4):
            y, x = f * 128 + 30, c * 128 + 22
            v = random.random()
            luz = np.array((1.0, 0.8, 0.5) if v < 0.28 else (0.85, 0.9, 1.0) if v < 0.4 else (0.9, 0.5, 0.35) if v < 0.46 else (0.06, 0.07, 0.12)) * random.uniform(0.6, 1.0)
            a[y:y + 62, x:x + 72] = luz * (0.75 + 0.4 * nube(62, 72, 2, 3))[..., None]
            a[y:y + 62, x + 34:x + 37] = (0.1, 0.1, 0.12); a[y - 3:y, x - 3:x + 75] = (0.1, 0.1, 0.12)
            a[y + 62:y + 68, x - 6:x + 78] = np.array(muro) * 1.6
            if random.random() < 0.5: a[y + 70:y + 92, x + 44:x + 76] = (0.36, 0.36, 0.4); a[y + 74:y + 88, x + 48:x + 62] = (0.14, 0.14, 0.17)
            if random.random() < 0.25:
                for t in range(4): a[y + 66:y + 66 + random.randint(12, 24), x + t * 17:x + t * 17 + 12] = np.array(random.choice(((0.4, 0.1, 0.1), (0.12, 0.2, 0.4), (0.4, 0.4, 0.42), (0.36, 0.3, 0.12))))
        a[f * 128:f * 128 + 5] *= 0.6
    return guardar(nombre, np.clip(a, 0, 1), 86)

def tex_rio_cerca ():
    """El Jialing delante de Hongyadong: negro azulado, y el oro de la fachada estirado hacia la cámara."""
    p = Plano(1024, 1536, -170.0, -8.0, ZH - 4, 150.0)
    mx, mz = p.mx, p.mz
    onda = 0.5 + 0.5 * np.sin(mz * 2.4 + 5.0 * p.nb(7, 14))
    p.a = np.array((0.03, 0.045, 0.085), np.float32) * (0.8 + 0.7 * p.nb(24, 40))[..., None] + onda[..., None] * np.array((0.018, 0.02, 0.04), np.float32)
    d = np.clip(mz - ZH, 0, 999)
    col = np.clip((p.nb(90, 1.6) - 0.36) * 2.2, 0, 1) * np.clip((p.nb(90, 9.0) - 0.2) * 1.8, 0, 1)
    k = np.exp(-d / 62.0) * col * np.clip(0.35 + 1.1 * (p.nb(1.4, 5.0) - 0.28), 0, 1) * np.clip((mx + 120) / 60.0, 0.12, 1)
    p.a += k[..., None] * np.array((1.1, 0.66, 0.2), np.float32)
    for _ in range(60):                                                              # y los neones de las torres
        x, z, l = random.uniform(-165, -12), random.uniform(ZH, 120), random.uniform(5, 18)
        p.a += (np.exp(-((mx - x) / 0.5) ** 2) * np.exp(-((mz - z) / l) ** 2) * np.clip(p.nb(1.3, 4.0) * 1.8 - 0.4, 0, 1) * 0.4)[..., None] * np.array(random.choice(((0.8, 0.2, 0.5), (0.2, 0.5, 0.9), (0.9, 0.6, 0.2), (0.6, 0.3, 0.9))), np.float32)
    return p, p.guardar('rio-hongya', 88)

def tex_rio ():
    """El Jialing de noche: negro, con los oros y los neones estirados."""
    Hh = W = 256
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    b = np.sin(yy / 4.0 + 2.0 * np.sin(xx / 19.0)) * 0.5 + 0.5
    a = np.stack([0.02 + 0.03 * b, 0.025 + 0.03 * b, 0.05 + 0.05 * b], axis=-1)
    for _ in range(16):
        c, f = random.randrange(8, W - 8), random.randrange(0, Hh - 80)
        largo = random.randint(20, 50)
        a[f:f + largo, c:c + 2] += 0.6 * np.array(random.choice(((0.8, 0.5, 0.14), (0.8, 0.5, 0.14), (0.7, 0.14, 0.3), (0.14, 0.4, 0.8))), np.float32) * np.linspace(1, 0, largo, dtype=np.float32)[:, None, None]
    return guardar('rio-jialing', np.clip(a, 0, 1), 88)

def tex_rotulos ():
    """Los rótulos de los puestos: neón de colores con sus letras a bulto. Sin luz."""
    a = lienzo(64, 256, (0.03, 0.02, 0.03))
    for k in range(4):
        x0 = k * 64
        color = np.array(random.choice(((1.0, 0.16, 0.12), (1.0, 0.7, 0.14), (0.2, 0.7, 1.0), (1.0, 0.25, 0.7))), np.float32)
        a[8:56, x0 + 4:x0 + 60] = color * 0.24
        for c in range(x0 + 9, x0 + 54, 12):
            a[16:48, c:c + 8] = color
            a[random.randint(20, 40):, c + 2:c + 6][:6] = color * 0.24
        a[8:10, x0 + 4:x0 + 60] = color; a[54:56, x0 + 4:x0 + 60] = color
    return guardar('rotulos', np.clip(a, 0, 1), 90)

PISTA = material('pista', tex_pista(), rug=0.6)
LOSA = material('losa', de_polyhaven('pavement_02', 512, 0x34343e, 0.5), rug=0.8)
PIEDRA_T = material('sillar-oscuro', de_polyhaven('rock_tile_floor', 512, 0x5e5c64, 0.5), rug=0.9)
ROCA = material('risco', de_polyhaven('rock_face_03', 512, 0x4a4650, 0.6), rug=1.0)
TEJA = material('teja-china', tex_teja_china('teja-cq', (0.27, 0.25, 0.29)), rug=0.8)
paseo_p = Plano(1024, 2560, -14.0, 60.0, ZH, 140.0, 128); paseo(paseo_p)
PASEO = material('paseo', paseo_p.guardar('paseo'), rug=0.8)
rio_p, _t = tex_rio_cerca()
RIO_C = material('rio-cerca', _t, rug=0.1)
PISOS_M = [(material(f'piso-hongya-{i}', tex_piso(f'piso-hongya-{i}', 1.0, m), rug=0.8, emite=0.8), material(f'piso-hongya-{i}-lado', tex_piso(f'piso-hongya-{i}-lado', 0.66, m), rug=0.8)) for i, m in enumerate(((0.16, 0.05, 0.025), (0.22, 0.09, 0.04), (0.1, 0.05, 0.05)))]
BLOQUES = [material(f'bloque-cq-{i}', tex_bloque(f'bloque-cq-{i}', m), rug=0.9) for i, m in enumerate(((0.16, 0.15, 0.2), (0.2, 0.15, 0.16), (0.12, 0.13, 0.2)))]
NOCHE = [material(f'torre-noche-{i}', tex_noche(f'cq-noche-{i}', b, l, p_, v_), emite=1.0) for i, (b, l, p_, v_) in enumerate([
    ((0.12, 0.1, 0.2), (1.0, 0.76, 0.46), 0.2, 0.0), ((0.08, 0.11, 0.24), (0.6, 0.82, 1.0), 0.16, 0.6), ((0.16, 0.12, 0.2), (1.0, 0.68, 0.38), 0.32, 0.0), ((0.11, 0.08, 0.18), (0.95, 0.5, 0.7), 0.12, 0.5), ((0.13, 0.12, 0.22), (0.8, 0.85, 1.0), 0.34, 0.0), ((0.15, 0.1, 0.13), (1.0, 0.7, 0.3), 0.16, 0.8)])]
CAB = material('caballete', color=(0.05, 0.045, 0.055), rug=0.8)
MADERA_R = material('madera-roja', color=(0.2, 0.05, 0.025), rug=0.9)
MUSGO = material('musgo-risco', color=(0.03, 0.065, 0.035), rug=1.0)
CLARO = material('claro', color=(0.4, 0.4, 0.44), rug=0.7)
CASCADA = material('brillo-cascada', color=(0.3, 0.55, 0.75), emite=0.8)
TREN = material('brillo-tren', color=(0.85, 0.95, 1.0), emite=1.4)
ROTULOS = material('rotulos', tex_rotulos(), rug=0.8)
RIO = material('rio', tex_rio(), rug=0.1)
AZOTEA = material('azotea', tex_azotea((0.14, 0.14, 0.18)))
# OJO: los colores lisos van en LINEAL.
MADERA = material('madera-oscura', color=(0.05, 0.025, 0.02), rug=0.9)
HIERRO = material('hierro', color=(0.03, 0.03, 0.04), rug=0.5)
PIEDRA = material('piedra-gris', color=(0.16, 0.16, 0.2), rug=0.9)
LONA = [material(f'lona-{i}', color=c, rug=0.9) for i, c in enumerate([(0.3, 0.04, 0.03), (0.05, 0.1, 0.24), (0.3, 0.2, 0.04)])]
FAROL = material('brillo-farol', color=(1.0, 0.2, 0.06), emite=2.6)
ORO_L = material('brillo-oro', color=(1.0, 0.7, 0.25), emite=2.4)
BLANCA = material('brillo-farola', color=(1.0, 0.95, 0.85), emite=2.6)
NEON = [material(f'brillo-neon-{i}', color=c, emite=1.6) for i, c in enumerate([(0.9, 0.2, 0.7), (0.2, 0.6, 1.0), (1.0, 0.75, 0.3), (0.5, 0.3, 1.0)])]
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5)
VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2)
HOJAS = [material(f'hojas-{i}', color=c, rug=1.0) for i, c in enumerate([(0.04, 0.09, 0.045), (0.055, 0.12, 0.05), (0.07, 0.12, 0.05)])]
TRONCO = material('tronco', color=(0.04, 0.03, 0.03))
MONTE_L = material('monte-lejos', color=(0.04, 0.04, 0.08), rug=1.0)
TORRES = [material('t-noche-0', tex_vidrio('cq-0', (0.06, 0.09, 0.18))), material('t-noche-1', tex_vidrio('cq-1', (0.09, 0.08, 0.16))),
          material('t-noche-2', tex_oficina('cq-of-0', (0.16, 0.16, 0.22), (0.05, 0.08, 0.14))), material('t-noche-3', tex_vidrio('cq-2', (0.12, 0.08, 0.12)))]
CIELO = material('cielo', tex_cielo(
    [(0.0, (0.62, 0.36, 0.36)), (0.05, (0.46, 0.28, 0.38)), (0.16, (0.25, 0.18, 0.36)), (0.4, (0.1, 0.1, 0.25)), (1.0, (0.03, 0.04, 0.13))],
    (SOL[0], SOL[2]), 0.6, (0.1, 0.1, 0.16), ((0.3, 0.26, 0.36), (0.14, 0.12, 0.2)), cuanta_nube=0.3), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 2. EL PASEO, EL PRETIL, EL RÍO Y LA CALLE (14/12: rehecho con vida)
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-90, 90), (-200, 96))
Z_ATRAS = 140.0
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
zp = paseo_p.zona
zs_ = pasos((ZH, PZ0, 2.0), (PZ0, PZ1, 2.0), (PZ1, 62.0, 2.6), (62.0, Z_ATRAS, 8.0))
malla_suelo('GN', PASEO, [PX0, 0.0] + pasos((PX1, 20.0, 2.7), (20.0, zp[1], 7.0)), zs_, zp, lambda x, z: 0.0, lambda x, z: PX0 < x < PX1 and PZ0 < z < PZ1)
uv_p = lambda x, z: (min(0.9995, max(0.0005, (x - zp[0]) / (zp[1] - zp[0]))), min(0.9995, max(0.0005, 1 - (z - zp[2]) / (zp[3] - zp[2]))))
for a, b in zip(zs_, zs_[1:]):                                                       # el borde del río, con sus miradores
    e = [(-pretil(b), b), (PX0, b), (PX0, a), (-pretil(a), a)]
    cara('GN', PASEO, [P(x, z, 0.0) for x, z in e], uvs=[uv_p(x, z) for x, z in e], hacia=ARRIBA)
    cara('EV' if b < 64 else 'T', PIEDRA_T, [P(-pretil(a), a, RIO_Y - 1), P(-pretil(b), b, RIO_Y - 1), P(-pretil(b), b, 0.0), P(-pretil(a), a, 0.0)], hacia=V((-1, 0, 0)), baldosa=4.0)
zr = rio_p.zona
cara('EP', RIO_C, [P(zr[0], zr[3], RIO_Y), P(zr[1], zr[3], RIO_Y), P(zr[1], zr[2], RIO_Y), P(zr[0], zr[2], RIO_Y)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=ARRIBA)
rect('CP', RIO, -1500.0, zr[0], ZH - 4, 1500.0, RIO_Y, 40.0); rect('CP', RIO, zr[0], -8.0, zr[3], 1500.0, RIO_Y, 40.0)
zs_b = [float(z) for z in np.arange(60.0, ZH + 3.0, -2.4)]
for a, b in zip(zs_b, zs_b[1:]):                                                     # el pretil: pilares de piedra, barandal y paneles
    A, B = P(-pretil(a) + 0.2, a, 0), P(-pretil(b) + 0.2, b, 0)
    bloque('EV', PIEDRA, M.Translation(A), (0.28, 0.28, 1.1), mella=0.01); cubo('EV', PIEDRA, A + V((0, 0, 1.2)), (0.22, 0.22, 0.22))
    if random.random() < 0.06:
        escombro('EV', [PIEDRA_T], -pretil(a) + 0.8, (a + b) / 2, 0.6, 5); continue
    barra('EV', PIEDRA, A + V((0, 0, 0.92)), B + V((0, 0, 0.92)), 0.16)
    n_ = V((-(B - A).y, (B - A).x, 0)).normalized() * 0.06
    for k in (-1, 1): cara('EV', PIEDRA, [A + n_ * k + V((0, 0, 0.12)), B + n_ * k + V((0, 0, 0.12)), B + n_ * k + V((0, 0, 0.7)), A + n_ * k + V((0, 0, 0.7))], hacia=n_ * k)
def farola (x, z, s):
    """Farola de doble brazo, con su par de farolillos de fiesta."""
    g = 'EV' if z < 14 else 'T'; gl = 'EP' if g == 'EV' else 'CP'
    barra(g, HIERRO, P(x, z, 0.0), P(x, z, 6.4), 0.14); cubo(g, HIERRO, P(x, z, 0.25), (0.4, 0.4, 0.5))
    barra(g, HIERRO, P(x, z, 6.2), P(x + s * 1.4, z, 6.6), 0.09)
    cubo(gl, BLANCA, P(x + s * 1.5, z, 6.52), (0.7, 0.3, 0.08))
    VD.farolillo(g, gl, x + s * 0.5, z, 4.3, 0.3, FAROL); VD.farolillo(g, gl, x + s * 0.5, z, 3.5, 0.24, FAROL)
for z in Z_FAROLAS + [19.0, 32.0, 45.0]:
    farola(-9.3, z, 1)
for i, z in enumerate(np.arange(4.0, -60.0, -7.0)):                                  # en los miradores: bancos, macetas, prismáticos, cajas
    z = float(z); x = -pretil(z) + 1.2
    if x > -10.0: continue
    if i % 3 == 0: banco('EV', x, z, math.pi / 2); maceta('EV', x, z + 1.6, 0.0, 0.5, 'mata')
    elif i % 3 == 1: cajas('EV', x, z, 0.0, 4)
    else: barra('EV', HIERRO, P(x, z, 0), P(x, z, 1.2), 0.12); barra('EV', mt('v-tela-1'), P(x + 0.3, z, 1.25), P(x - 0.5, z, 1.4), 0.26)
# La franja de ficus, la calle con sus taxis amarillos y los bloques de enfrente, llenos de rótulos.
for i, z in enumerate(np.arange(58.0, -88.0, -9.5)):
    if abs(z - BASE[1]) < 5: continue
    g = 'EV' if z < 8 and i % 2 else 'T'
    copudo(g, 16.9 + random.uniform(-0.4, 0.4), float(z), 0.0, random.uniform(0.85, 1.15), 2, HOJAS); barron(g, 16.4, float(z) + 3, 0.0, 0.7, 8); mata(g, 17.1, float(z) - 4, 0.0, random.uniform(0.5, 0.8), HOJAS)
def trafico (g, x, z, giro, chapa=None, **kw):
    coche_vivo(g, x, z, giro, 0.0, chapa, **kw)
    if kw.get('quemado'): return
    m = en(x, z, 0, giro)
    for s in (-0.6, 0.6):
        for b, mat in ((-2.12, BLANCA), (2.12, FAROL)): cubo('CP' if g == 'T' else 'EP', mat, m @ V((s, b, 0.68)), (0.3, 0.3, 0.16), giro)
for k, z in enumerate((44.0, 30.0, 12.0, -3.0, -19.0, -31.0, -52.0, -70.0)):
    trafico('T', 22.6 if k % 2 else 27.4, z, random.gauss(0 if k % 2 else math.pi, 0.1), random.choice((mt('v-tela-3'), mt('v-tela-3'), mt('v-blanco'), mt('v-gris'))), quemado=k in (4,))
z = Z_ATRAS
while z > ZH + 4:
    w, h = random.uniform(13, 24), random.choice((12.0, 18.0, 24.0, 33.0)); x = 37.0 + random.uniform(0, 2.5)
    m = en(x + 8, z - w / 2, 0, math.pi / 2)
    mat = random.choice(BLOQUES)
    paredes('CP', (mat, mat), m, w / 2, 8.0, 3.6, h, 12.0, (0.3, h / 12.0)); paredes('CP', (PISOS_M[0][0], PISOS_M[0][1]), m, w / 2, 8.0, 0.0, 3.6, 12.0)
    cara('T', AZOTEA, [m @ V((a * w / 2, b * 8, h)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], hacia=ARRIBA, baldosa=8.0)
    for _ in range(4): cubo('T', mt('v-gris'), m @ V((random.uniform(-w / 2 + 2, w / 2 - 2), random.uniform(-6, 6), h + 0.8)), (random.uniform(1, 3), random.uniform(1, 2.4), 1.6))
    cara('CP', ROTULOS, [P(x - 0.3, z - 1, 3.7), P(x - 0.3, z - w + 1, 3.7), P(x - 0.3, z - w + 1, 5.3), P(x - 0.3, z - 1, 5.3)], uvs=[(0, 0), (w / 9, 0), (w / 9, 1), (0, 1)], hacia=V((-1, 0, 0)))
    for k in range(random.randint(1, 3)):                                            # los rótulos verticales, en voladizo
        zr_, y0, al = z - random.uniform(2, w - 2), random.uniform(5.5, 7), random.uniform(4, 8)
        for sg in (-1, 1): cara('CP', ROTULOS, [P(x - 0.2, zr_, y0), P(x - 1.8, zr_, y0), P(x - 1.8, zr_, y0 + al), P(x - 0.2, zr_, y0 + al)], uvs=[(0, 0.1), (0, 0.9), (al / 6, 0.9), (al / 6, 0.1)], hacia=V((0, sg, 0)))
    z -= w + random.choice((0.2, 0.2, 5.0))

# ==================================================================================
# 3. LOS PUESTOS DE LA DERECHA Y LA BASE ALIEN
# ==================================================================================
@vivo('cuelga')
def farolillo (x, z, y, r=0.3):
    torno('EP', FAROL, en(x, z, y), [(r * 0.45, 0.0), (r, r * 0.5), (r, r * 1.0), (r * 0.45, r * 1.5)], lados=8, tapas=(False, False))
def puesto (x, z, largo=5.0):
    """Un puesto de comida: cuatro palos, la lona, el mostrador, su rótulo de neón y una ristra de farolillos."""
    lona = random.choice(LONA)
    for dz in (-largo / 2, largo / 2):
        barra('EV', HIERRO, P(x - 1.3, z + dz, 0.0), P(x - 1.3, z + dz, 2.7), 0.08)
        barra('EV', HIERRO, P(x + 1.3, z + dz, 0.0), P(x + 1.3, z + dz, 2.4), 0.08)
    cara('EV', lona, [P(x - 1.6, z - largo / 2 - 0.2, 2.75), P(x - 1.6, z + largo / 2 + 0.2, 2.75), P(x + 1.6, z + largo / 2 + 0.2, 2.4), P(x + 1.6, z - largo / 2 - 0.2, 2.4)], hacia=ARRIBA)
    caja('EV', MADERA, x - 1.0, x - 0.3, z - largo / 2 + 0.3, z + largo / 2 - 0.3, 0.0, 1.0, baldosa=4.0)
    cara('EP', ROTULOS, [P(x - 1.62, z + largo / 2, 2.8), P(x - 1.62, z - largo / 2, 2.8), P(x - 1.62, z - largo / 2, 3.7), P(x - 1.62, z + largo / 2, 3.7)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=V((-1, 0, 0)))
    for dz in np.arange(-largo / 2 + 0.5, largo / 2, 1.0):
        farolillo(x - 1.6, z + float(dz), 2.2, 0.2)
for z in Z_PUESTOS:
    puesto(12.2 + random.uniform(-0.2, 0.3), z)
for z in Z_FAROLAS:
    if abs(z - BASE[1]) > 8.0:
        farola(10.4, z, -1)
# El ruedo de la base alien, entre los puestos.
torno('P', PIEDRA_T, en(BASE[0], BASE[1]), [(5.2, -0.1), (5.2, 0.3), (4.8, 0.3), (4.8, 0.05)], lados=28, u_rep=10, v_m=1.5, tapas=(False, False))
RUEDO = material('ruedo', imagen_de(LOSA), rug=0.8)
cara('P', RUEDO, [P(BASE[0] + 4.8 * math.cos(2 * math.pi * i / 28), BASE[1] + 4.8 * math.sin(2 * math.pi * i / 28), 0.05) for i in range(28)], hacia=ARRIBA, baldosa=3.0)
for i in range(28):
    a0, a1 = 2 * math.pi * i / 28, 2 * math.pi * (i + 1) / 28
    cara('EP', VERDE, [P(BASE[0] + r * math.cos(a_), BASE[1] + r * math.sin(a_), 0.07) for r, a_ in ((4.6, a0), (4.6, a1), (4.4, a1), (4.4, a0))], hacia=ARRIBA)
# 04/12, lavado: lo que se ve a los lados jugando (z -40 a -64, |x| de 9 a 14)
# estaba vacío. Ahora: ristras de farolillos rojos entre farolas, mesas de hotpot
# con sus taburetes de plástico y, al fondo a la derecha, la puerta china de la
# calle de los puestos, con su letrero encendido.
@vivo('cuelga')
def ristra (x, z0, z1, y0=4.3, cae=0.6):
    pasos = max(2, int(abs(z1 - z0) / 1.3))
    prev = None
    for i in range(pasos + 1):
        t = i / pasos
        y = y0 - cae * 4 * t * (1 - t)
        p = P(x, z0 + (z1 - z0) * t, y)
        if prev is not None:
            barra('EV', HIERRO, prev, p, 0.02)
        if 0 < i < pasos:
            farolillo(x, z0 + (z1 - z0) * t, y - 0.42, 0.19)
        prev = p
for a_, b_ in zip(Z_FAROLAS, Z_FAROLAS[1:]):
    ristra(-9.2, a_, b_)
    if abs(a_ - BASE[1]) > 8.0 and abs(b_ - BASE[1]) > 8.0:
        ristra(9.9, a_, b_)
LACA = material('brillo-laca', color=(0.72, 0.07, 0.04), emite=0.5)
TABURETES = [material('brillo-taburete-rojo', color=(0.62, 0.05, 0.04), emite=0.4), material('brillo-taburete-azul', color=(0.06, 0.16, 0.5), emite=0.4)]
CALDO = material('brillo-caldo', color=(1.0, 0.24, 0.04), emite=1.8)
def hotpot (x, z):
    """La mesa redonda del hotpot: la olla de caldo rojo encendida en medio y los taburetes de plástico."""
    torno('EV', MADERA, en(x, z), [(0.08, 0.0), (0.08, 0.72)], lados=6, tapas=(False, False))
    torno('EV', MADERA, en(x, z, 0.72), [(0.0, 0.0), (0.62, 0.0), (0.62, -0.06)], lados=12, tapas=(False, False))
    torno('EV', HIERRO, en(x, z, 0.72), [(0.22, 0.0), (0.27, 0.15)], lados=12, tapas=(False, False))
    torno('EP', CALDO, en(x, z, 0.85), [(0.0, 0.0), (0.25, 0.0)], lados=12, tapas=(False, False))
    for k in range(4):
        t = k * math.pi / 2 + 0.4
        cubo('EP', TABURETES[(k + int(x)) % 2], P(x + 0.95 * math.cos(t), z + 0.95 * math.sin(t), 0.22), (0.3, 0.3, 0.44))
hotpot(10.9, -52.2)
hotpot(13.5, -52.6)
def tex_letrero ():
    """El letrero de la puerta: azul oscuro con el marco y tres caracteres de oro."""
    a = lienzo(64, 192, (0.03, 0.05, 0.16))
    oro = np.array((1.0, 0.76, 0.3), np.float32)
    a[:3] = oro; a[-3:] = oro; a[:, :3] = oro; a[:, -3:] = oro
    for k in range(3):
        x0 = 20 + k * 56
        for _ in range(random.randint(2, 3)):                                     # trazos horizontales
            y = random.randint(14, 48); a[y:y + 4, x0 + random.randint(0, 8):x0 + random.randint(28, 40)] = oro
        for _ in range(random.randint(1, 2)):                                     # y verticales
            c = x0 + random.randint(4, 34); a[random.randint(10, 20):random.randint(42, 54), c:c + 4] = oro
        c = x0 + random.randint(2, 30); a[random.randint(30, 40):54, c:c + 3] = oro    # un trazo que cae
    return guardar('letrero', np.clip(a, 0, 1), 90)
LETRERO = material('letrero', tex_letrero(), rug=0.8)
ZG, XG0, XG1 = -62.6, 10.2, 14.4
CG = (XG0 + XG1) / 2
for x in (XG0 + 0.3, XG1 - 0.3):
    bloque('EV', PIEDRA, en(x, ZG, 0.0), (0.6, 0.6, 0.5), mella=0.01)
    torno('EP', LACA, en(x, ZG), [(0.2, 0.0), (0.2, 4.5)], lados=10, tapas=(False, False))
cubo('EP', LACA, P(CG, ZG, 3.7), (XG1 - XG0, 0.3, 0.28))
cubo('EP', LACA, P(CG, ZG, 4.6), (XG1 - XG0 + 0.7, 0.32, 0.26))
cara('EP', LETRERO, [P(CG - 1.15, ZG + 0.17, 3.86), P(CG + 1.15, ZG + 0.17, 3.86), P(CG + 1.15, ZG + 0.17, 4.46), P(CG - 1.15, ZG + 0.17, 4.46)], uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], hacia=V((0, -1, 0)))
for s_ in (1, -1):                                                                   # el tejadillo, a dos aguas, con las puntas levantadas
    a0, a1, am = P(XG0 - 0.5, ZG, 5.45), P(XG1 + 0.5, ZG, 5.45), P(CG, ZG, 5.45)
    b0, b1, bm = P(XG0 - 1.1, ZG + s_ * 1.0, 5.25), P(XG1 + 1.1, ZG + s_ * 1.0, 5.25), P(CG, ZG + s_ * 1.0, 4.85)
    for tri in ((a0, b0, bm), (a0, bm, am), (am, bm, b1), (am, b1, a1)):
        cara('P', TEJA, list(tri), hacia=V((0, -s_, 1.5)), baldosa=1.6)
    for p0, p1 in ((b0, bm), (bm, b1)):                                              # el filo encendido, en dos tramos
        cara('EP', ORO_L, [p0 + V((0, 0, -0.1)), p1 + V((0, 0, -0.1)), p1, p0], hacia=V((0, -s_, 0)))
for dx in (-1.05, 1.05):
    farolillo(CG + dx, ZG + 0.1, 2.75, 0.34)

# ==================================================================================
# 4. HONGYADONG: TRES GRADAS DE CASAS SOBRE PILOTES, COLGADAS DEL RISCO
# ==================================================================================
HX0, HX1 = -50.0, 150.0                                                              # de dónde a dónde llega
Y_ALTO = 50.0
def cara_risco (x, y):
    """Dónde está la roca, a cada altura: casi a plomo detrás de las casas, y tendida donde no las hay."""
    f = sm(HX0 - 4, HX0 - 40, x) if x < 0 else sm(HX1 + 4, HX1 + 40, x)
    return ZH - 5.0 - y * (0.5 + 0.5 * f) + (3 + 9 * f) * (fbm(x / 17.0, y / 12.0 + 3) - 0.5) + 2.2 * (vn(x / 4.0, y / 4.0) - 0.5)
ys_r = [RIO_Y - 2, -3, 2, 7, 12, 17, 22, 27, 32, 37, 42, 46, Y_ALTO]
xs_r = pasos((-460.0, -60.0, 10.0), (-60.0, 160.0, 5.5), (160.0, 460.0, 12.0))
for x0, x1 in zip(xs_r, xs_r[1:]):
    for y0, y1 in zip(ys_r, ys_r[1:]):
        q = [P(x0, cara_risco(x0, y0), y0), P(x1, cara_risco(x1, y0), y0), P(x1, cara_risco(x1, y1), y1), P(x0, cara_risco(x0, y1), y1)]
        for t in ((0, 1, 2), (0, 2, 3)): cara('T', ROCA, [q[i] for i in t], hacia=V((0, -1, 0.6)), baldosa=7.0)
for _ in range(120):                                                                 # la selva que cuelga del risco
    x = random.choice((random.uniform(-330, HX0 - 4), random.uniform(HX1 + 4, 330), random.uniform(HX0, HX1)))
    y = random.uniform(4, 47) if not HX0 < x < HX1 else random.choice((15.5, 32.0, 49.0)) + random.uniform(0, 2)
    copudo('T', x, cara_risco(x, y) + 0.8, y - 0.5, random.uniform(0.9, 1.7), 1, HOJAS)
n_c = 0
for grada, (y0, zf, pisos_) in enumerate(((0.0, ZH, (3, 4, 4)), (17.0, ZH - 8.5, (3, 3, 4)), (33.5, ZH - 17.0, (2, 3, 3)))):
    juego = grada == 0                                                               # la de abajo es la que se ve jugando
    g, gl = ('EV', 'EP') if juego else ('T', 'CP')
    x = HX0 + 5.0 * grada + random.uniform(0, 3)
    while x < HX1 - 14.0 * grada:
        w, pl, sale = random.uniform(9, 19), random.choice(pisos_), random.uniform(-1.2, 2.2)
        if juego and x < 24 and x + w > -10: sale = min(sale, 0.8)
        d = random.uniform(8, 10)
        cx = x + w / 2; cerca = juego and -32 < cx < 34
        fach = random.choice(PISOS_M)
        casa_china(g if cerca else 'T', gl if cerca else 'CP', cx, zf - d / 2 + sale, w, d, pl, random.gauss(0, 0.03), y0 - 0.1, fach, TEJA, CAB, ORO_L, MADERA_R if cerca else None, hp=3.4, nu=8 if cerca else 4, nv=4 if cerca else 2, bajo=MADERA if cerca else None, encoge=random.uniform(0.9, 0.98), u_m=12.0, alto=random.uniform(2.6, 4.2))
        n_c += 1
        if cerca:
            for xx in np.arange(x + 1.0, x + w - 0.5, 1.9):
                for k in range(min(pl, 2)): VD.farolillo('EV', 'EP', float(xx), zf + sale + 1.35 - 0.3 * k, 2.65 + 4.3 * k, 0.27, FAROL, 6)
        else:
            for xx in np.arange(x + 1.5, x + w - 1, 3.4): torno('CP', FAROL, en(float(xx), zf + sale + 1.4, y0 + 2.6), [(0.2, 0), (0.42, 0.25), (0.2, 0.6)], lados=5, tapas=(False, False))
        hueco_ = random.choice((0.3, 0.3, 0.3, 4.5))
        x += w + hueco_
    xx = HX0 - 2.0                                                                   # la terraza de cada grada, con su barandal encendido
    while grada and xx < HX1 + 2 - 12 * grada:
        l = random.uniform(8, 16); f = zf + random.uniform(1.6, 4.4)
        cubo('T', MADERA, P(xx + l / 2, f - 5, y0 - 0.35), (l, 10, 0.7)); cubo('CP', ORO_L, P(xx + l / 2, f + 0.02, y0 - 0.1), (l, 0.1, 0.16))
        for k in range(int(l / 2)): barra('T', MADERA_R, P(xx + k * 2, f - 0.1, y0), P(xx + k * 2, f - 0.1, y0 + 1.0), 0.14)
        barra('T', MADERA_R, P(xx, f - 0.1, y0 + 1), P(xx + l, f - 0.1, y0 + 1), 0.14)
        for k in range(int(l / 4)): barra('T', MADERA_R, P(xx + k * 4 + 1, f - 0.4, y0 - 0.7), P(xx + k * 4 + 1, f - 3.5, y0 - 6), 0.3)           # los pilotes, en tornapunta
        xx += l
print('HONGYADONG', n_c, 'casas')
# Los torreones que rompen la línea: tres pabellones altos en lo más alto.
for x, w, pl in ((-16.0, 11.0, 3), (30.0, 14.0, 4), (86.0, 12.0, 3)):
    casa_china('T', 'CP', x, ZH - 27.0, w, w * 0.85, pl, 0.0, 44.0, random.choice(PISOS_M), TEJA, CAB, ORO_L, None, hp=3.6, nu=4, nv=3, encoge=0.84, u_m=12.0)
# La cascada, entre las casas, con su luz azul.
for k in range(9):
    x = -41.0 + k * 0.7 + random.uniform(-0.2, 0.2); a, b = random.uniform(27, 33), random.uniform(14, 18)
    cara('CP', CASCADA, [P(x, cara_risco(x, b) + 3.0, b), P(x + 0.6, cara_risco(x, b) + 3.0, b), P(x + 0.5, cara_risco(x, a) + 2.4, a), P(x + 0.1, cara_risco(x, a) + 2.4, a)], hacia=V((0, -1, 0.3)))
viga('P', PIEDRA_T, -34.0, 36.0, ZH + 2.6, ZH + 3.1, 0.0, 0.5, u_m=3.0, techo=PIEDRA_T)
for x in np.arange(-30.0, 34.0, 8.0): maceta('EV', float(x), ZH + 4.0, 0.0, 0.7, 'mata')
sacos('EV', -8.6, 2.0, 1.5); sacos('EV', 8.4, 8.0, 1.6); sacos('EV', -8.6, -33.0, 1.5); bidon('EV', -8.8, -20.0); bidon('EV', -8.8, -48.0, 0.0, None, True)
trafico('EV', 11.6, -32.4, 0.5, quemado=True); escombro('EV', [PIEDRA_T, PIEDRA], 9.2, -60.0, 1.4, 10); escombro('EV', [PIEDRA_T, PIEDRA], -9.0, -60.5, 1.4, 10)
moto('EV', 10.4, 6.5, 0.4, 0.0); moto('EV', 11.2, 6.9, 0.5, 0.0); moto('EV', 10.2, -28.2, 1.2, 0.0, None, True)

comprobar_paso(('E', 'EP', 'P', 'EV', 'GN'))

# ==================================================================================
# 5. LO QUE SOLO SE VE EN EL VUELO: LA CIUDAD EN EL RISCO, EL PUENTE Y LA OTRA ORILLA
# ==================================================================================
suelo('G', LOSA, zp[1], 1500.0, ZH, 1500.0, 0.0, 6.0); suelo('G', LOSA, -8.0, zp[1], Z_ATRAS, 1500.0, 0.0, 6.0)
suelo('G', LOSA, -1500.0, 1500.0, -1500.0, ZH - 34.0, Y_ALTO - 0.5, 6.0)             # la meseta de arriba, donde está la ciudad
n_ed = 0
def rascacielos (x, z, w, h, y=0.0, g=None):
    global n_ed
    f = random.choice(([(0, 1), (0.88, 1), (0.88, 0.66), (1, 0.66)], [(0, 1), (0.55, 1), (0.55, 0.86), (0.85, 0.86), (0.85, 0.6), (1, 0.6)], [(0, 1), (0.7, 0.97), (1, 0.8)], [(0, 1), (1, 1)]))
    g = random.uniform(-0.5, 0.5) if g is None else g; red = random.choice((0, 0, 0.3, 0.7)); d = w * random.uniform(0.6, 1)
    torre('CP', random.choice(NOCHE), x, z, w, d, [(a * h, b) for a, b in f], g, y, AZOTEA, red, 60.0)
    t = random.random()
    if t < 0.4: torre('CP', random.choice(NEON), x, z, w * f[-1][1] * 1.03, d * f[-1][1] * 1.03, [(h - 2.5, 1), (h + 0.5, 1)], g, y, None, red)
    elif t < 0.6: barra('CP', random.choice(NEON), P(x, z, y + h), P(x, z, y + h + random.uniform(14, 34)), 1.3)
    n_ed += 1
for _ in range(230):
    x, z = random.uniform(-420, 620), -136 - abs(random.gauss(0, 330))
    if z < -1100: continue
    centro = math.exp(-((x - 60) / 190) ** 2 - ((z + 420) / 260) ** 2)
    rascacielos(x, z, random.uniform(20, 34), (random.uniform(22, 60) if z > -200 else random.uniform(50, 130)) + centro * random.uniform(30, 190), Y_ALTO - 0.5)
for _ in range(70):
    rascacielos(random.uniform(80, 560), random.uniform(ZH + 20, 300), random.uniform(18, 30), random.uniform(30, 130))
# Raffles City, la «vela» de Chaotianmen: ocho torres curvas y el puente de cristal tumbado encima.
for k in range(6):
    x = -260.0 + k * 46; h = 190 + 34 * math.sin(math.pi * (k + 0.5) / 6); m_ = []
    for j in range(9):
        t = j / 8; m_.append((h * t, x, -640.0 + 26 * math.sin(math.pi * t * 0.5) * (1 - t * 0.35), 15.0 * (1 - 0.25 * t)))
    for (y0, xa, za, ra), (y1, xb, zb, rb) in zip(m_, m_[1:]):
        for dx0, dz0, dx1, dz1, n_ in ((-1, 0.7, 1, 0.7, (0, -1, 0)), (1, 0.7, 1, -0.7, (1, 0, 0)), (-1, -0.7, -1, 0.7, (-1, 0, 0))):
            cara('CP', NOCHE[1], [P(xa + dx0 * ra, za + dz0 * ra, Y_ALTO + y0), P(xa + dx1 * ra, za + dz1 * ra, Y_ALTO + y0), P(xb + dx1 * rb, zb + dz1 * rb, Y_ALTO + y1), P(xb + dx0 * rb, zb + dz0 * rb, Y_ALTO + y1)], uvs=[(0, y0 / 60), (0.5, y0 / 60), (0.5, y1 / 60), (0, y1 / 60)], hacia=V(n_))
barra('CP', NEON[1], P(-255.0, -625.0, Y_ALTO + 206), P(-50.0, -625.0, Y_ALTO + 206), 15.0)
print('EDIFICIOS', n_ed)
# El puente de Qiansimen: sale del risco por encima del río, con su aguja y los tirantes encendidos; por
# debajo del tablero va el metro.
A_, B_ = V((-56.0, 108.0, 38.0)), V((-360.0, -150.0, 38.0))                          # en coordenadas de Blender (x, -z, y)
e_ = (B_ - A_).normalized(); n_ = V((-e_.y, e_.x, 0)); g_ = math.atan2(e_.y, e_.x); L_ = (B_ - A_).length
cubo('T', PIEDRA, (A_ + B_) / 2, (L_, 22.0, 2.4), g_); cubo('T', PIEDRA, (A_ + B_) / 2 - V((0, 0, 7)), (L_, 12.0, 1.4), g_)
for s in (-1, 1):
    barra('CP', ORO_L, A_ + n_ * 11.2 * s + V((0, 0, 1.4)), B_ + n_ * 11.2 * s + V((0, 0, 1.4)), 0.7); barra('CP', NEON[0], A_ + n_ * 6.2 * s - V((0, 0, 6)), B_ + n_ * 6.2 * s - V((0, 0, 6)), 0.5)
    for i in range(int(L_ / 9)):
        p0 = A_ + e_ * (i * 9) + n_ * 6 * s - V((0, 0, 6.5)); barra('T', HIERRO, p0, p0 + e_ * 9 + V((0, 0, 5.6)), 0.5)
T_ = A_ + e_ * 92.0
for s in (-1, 1):                                                                   # la aguja, en rombo
    for a, b, g0 in ((V((0, 0, -48)), n_ * 14 * s, 7.0), (n_ * 14 * s, n_ * 3.5 * s + V((0, 0, 70)), 5.5), (n_ * 3.5 * s + V((0, 0, 70)), V((0, 0, 108)), 4.5)): barra('T', CLARO, T_ + a, T_ + b, g0)
    for k in range(15):
        for q in (-1, 1): barra('CP', NEON[2], T_ + e_ * q * (16 + 9.5 * k) * (0.42 if q < 0 else 1) + n_ * 2 * s + V((0, 0, 1.6)), T_ + n_ * 2 * s + V((0, 0, 62 + 2.6 * k)), 0.42)
barra('CP', NEON[2], T_ + V((0, 0, 70)), T_ + V((0, 0, 110)), 1.6)
for k in range(6): cubo('T', CLARO, A_ + e_ * (34 + k * 17) - V((0, 0, 4.2)), (16.4, 3.0, 3.4), g_); cubo('CP', TREN, A_ + e_ * (34 + k * 17) - V((0, 0, 3.8)), (15.4, 3.1, 1.2), g_)
# Los barcos de paseo, hechos un farol.
@vivo('flota')
def crucero (x, z, giro, largo=34.0):
    m = en(x, z, RIO_Y, giro)
    for (w0, y0, l0), (w1, y1, l1) in (((3.4, 0.0, 0.9), (4.2, 2.2, 1.0)),):
        for s in (-1, 1):
            cara('T', CLARO, [m @ V((s * w0, -largo / 2 * l0, y0)), m @ V((s * w0, largo / 2 * 0.6, y0)), m @ V((s * w1, largo / 2 * 0.66, y1)), m @ V((s * w1, -largo / 2, y1))], hacia=m.to_3x3() @ V((s, 0, 0)))
            cara('T', CLARO, [m @ V((s * w0, largo / 2 * 0.6, y0)), m @ V((0, largo / 2 * 0.95, y0)), m @ V((0, largo / 2 * 1.08, y1)), m @ V((s * w1, largo / 2 * 0.66, y1))], hacia=m.to_3x3() @ V((s, 1, 0)))
        cara('T', MADERA, [m @ V(p) for p in ((-w1, -largo / 2, y1), (w1, -largo / 2, y1), (w1, largo / 3, y1), (0, largo / 2 * 1.08, y1), (-w1, largo / 3, y1))], hacia=ARRIBA)
    y = 2.2
    for k, f in enumerate((0.82, 0.64)):
        mm = m @ M.Translation(V((0, -largo * 0.06, y)))
        paredes('CP', PISOS_M[k], mm, 3.4 - 0.5 * k, largo / 2 * f, 0.0, 2.7, 12.0)
        tejado_curvo('T', TEJA, mm @ M.Translation(V((0, 0, 2.7))), 3.4 - 0.5 * k, largo / 2 * f, 0.5 if k == 0 else 2.2, 0.8, 0.5, (2.9, largo / 2 * 0.64) if k == 0 else (0.08, largo / 2 * 0.45), CAB, ORO_L, 'CP', 6, 2)
        y += 3.1
crucero(-34.0, 26.0, 0.12); crucero(-74.0, -46.0, 1.0, 40.0); crucero(-120.0, 60.0, -0.5)
# La otra orilla (Jiangbei), con su línea de luces.
suelo('G', LOSA, -1500.0, -560.0, ZH, 1500.0, 0.0, 6.0)
for _ in range(60): rascacielos(random.uniform(-900, -580), random.uniform(-700, 500), random.uniform(22, 36), random.uniform(60, 200))
cordillera('T', (MONTE_L, MONTE_L), [(-2600, 60), (-1900, 250), (-1300, 190), (-700, 300), (-200, 230), (400, 340), (1000, 240), (1700, 310), (2600, 90)], 0.0, -2300.0, 700.0, nx=90, nz=6)

cupula('CP', CIELO, 3300.0, 0.0, -80.0)

# ==================================================================================
# 6. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'P': ('luzS-pista', 'atlas', 'luzS'),
        'GN': ('luzG-cerca', 'planta', 'luzG'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-chongqing', ['P', 'GN', 'EV', 'EP']), ('lugar-chongqing-ciudad', ['G', 'T', 'CP'])],
    # Noche: una luna azulada y poco cielo. La escala va alta para que lo que no
    # brilla se distinga; la luz de Hongyadong sobre el paseo va pintada en el suelo.
    sol_hacia=SOL, sol_color=(0.7, 0.8, 1.0), sol_fuerza=2.4, sol_ancho=6.0, cielo_fuerza=0.12, cielo_altura=30, cielo_giro=150,
    escala=1.5, satura=0.8, no_alumbran=('CP',), suaves=('monte-lejos',), fundir=True)
