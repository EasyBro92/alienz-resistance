# Manaos: el Largo de São Sebastião, ante el Teatro Amazonas, con la tormenta encima.
#   blender -b -P herramientas/blender/lugar_manaos.py              (entero)
#   blender -b -P herramientas/blender/lugar_manaos.py -- --rapido  (un minuto)
#   blender -b -P herramientas/blender/lugar_manaos.py -- --reusar  (retocar la luz)
#
# Sitio, entrada y hora elegidos por mí (Isidro, 10/10/2026: «elige tú y sigue sin parar»). Es
# la ÚLTIMA misión: las dos MADRES y los suyos llegan EN NAVE.
#
# REHECHA ENTERA el 02/01/2027 sobre el PLANO REAL (datos/manaos.mjs → manaos.json, de
# OpenStreetMap) y una docena de fotos. El teatro de antes era una caja rosa con dos filas de
# ventanas pintadas, en medio de un mar de rayas negras donde no se distinguía a nadie. El de verdad:
#   · está SUBIDO a una terraza de casi cinco metros, de mampostería roja con balaustrada, con la
#     escalinata doble que se abre como unos brazos y las dos rampas por donde subían los coches;
#   · el pórtico es una LOGIA de tres pisos —arcos abajo, dos de columnas pareadas— con un frontón
#     en curva lleno de figuras, y detrás el cuerpo rosa de 62 m con sus ventanas en arco;
#   · la cúpula va sobre la sala, no sobre la entrada, con los azulejos de la bandera.
# Se mira girado 8 grados respecto a la fachada: así el monumento de la Apertura de los Puertos, que
# está en el eje, cae a la izquierda del campo. La plaza es su mosaico de olas (el encuentro de las
# aguas del Negro y el Solimões), en piedra clara y gris gastada y no en blanco y negro, para que se
# vea a la tropa encima. Solo en el vuelo: la iglesia de São Sebastião con su única torre, las casas
# de colores, el Palacio de Justicia, la ciudad entre árboles, el río Negro y la selva de enfrente.

import os, sys, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from horneado import *
import horneado as H
from vida import Plano, Huellas, gastar, vn, vn_np, mt, sacos, cajas, bidon, escombro, sombrilla, mesa, banco, cordillera, tex_mar_vivo, copudo, palma_rica
from plano_real import *
import autos
H.EMPAQUE = 'estantes'
DATOS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'datos', 'manaos.json'), encoding='utf8'))

SOL = (-0.5, 0.46, 0.78)                 # el último sol entra por debajo de la tormenta: a la espalda y a la izquierda
iniciar('manaos', 4534, eje=(0.0, -80.0), encendidas=0.16, reflejo=(0.32, 0.24, 0.18))

# Los ejes del teatro: `a` a lo largo de la fachada (derecha), `b` hacia la plaza, desde el centro del pórtico.
GT, TX, TZ, Y_T = -0.1475, -1.2, -82.0, 4.6
T0, T = local(TX, TZ, GT), local(TX, TZ, GT, Y_T)
def ab (x, z):
    c, s = math.cos(GT), math.sin(GT); return (x - TX) * c - (z - TZ) * s, (x - TX) * s + (z - TZ) * c
def xz (a, b):
    c, s = math.cos(GT), math.sin(GT); return TX + a * c + b * s, TZ - a * s + b * c
def et (a, b, h=0.0, g=0.0, q=None): return M.Translation((q or T)(a, b, h)) @ M.Rotation(GT + g, 4, 'Z')
dir_t = lambda a, b: (T(a, b) - T(0, 0)).normalized()
BASE = (-12.6, -47.0)                    # a la izquierda: a la derecha baja la rampa de los coches
MON = (-14.4, -19.0)
TA0, TA1, TB0, TB1 = -26.5, 27.5, -78.0, 7.6      # la terraza

# ==================================================================================
# 1. EL SUELO
# ==================================================================================
PX0, PX1, PZ0, PZ1 = -9.2, 9.2, -62.0, 12.4
LX0, LX1, LZ0, LZ1 = -90.0, 90.0, -100.0, 62.0
CALLES = [[tuple(q) for q in c['p']] for c in DATOS['calles']]
COCHES_ = [[tuple(q) for q in c['p']] for c in DATOS['calles'] if c['w'] > 6 and not all(-40 < q[0] < 40 and -165 < q[1] < -44 for q in c['p'])]
def azar (f, c): return (np.sin(f * 12.9898 + c * 78.233) * 43758.5453) % 1.0
def plaza (p):
    """El mosaico de olas, la calle de adoquín y la explanada del teatro, en metros del mundo."""
    X, Z = p.mx, p.mz; fino = p.kx > 20; c, s = math.cos(GT), math.sin(GT)
    U, W = (X - TX) * c - (Z - TZ) * s, (X - TX) * s + (Z - TZ) * c
    N = lambda t, o=0.0: vn_np(X / t + o, Z / t + o * 1.7)
    def piedrecilla (claro, oscuro, m):
        """La piedra portuguesa: dados de ocho centímetros, cada uno a su aire."""
        g = 0.086; fx, fz = X / g + 0.5 * N(0.11), Z / g + 0.5 * N(0.13, 3.0); i, j = np.floor(fx), np.floor(fz)
        col = np.where(m[..., None], np.array(oscuro, np.float32), np.array(claro, np.float32))
        if fino:
            col = col * (0.84 + 0.3 * azar(i, j))[..., None]
            col = col * (1 - 0.26 * ((fx - i < 0.13) | (fz - j < 0.13)))[..., None]
        return col
    CLARA, GRIS = (0.87, 0.82, 0.735), (0.565, 0.53, 0.505)
    # las olas: un metro y pico cada banda, a lo ancho de la plaza
    ola = np.sin(W * 2 * math.pi / 3.3 + 1.05 * np.sin(U * 2 * math.pi / 6.6)) > 0.06
    mos = piedrecilla(CLARA, GRIS, ola)
    gasta = np.clip(N(9.0, 2.0) * 1.3 + N(2.6, 6.0) * 0.5 - 0.62, 0, 0.5); mos = mos * (1 - gasta[..., None]) + np.array((0.77, 0.735, 0.68), np.float32) * (0.9 + 0.2 * N(0.3))[..., None] * gasta[..., None]
    lisa = piedrecilla(CLARA, GRIS, np.zeros(X.shape, bool)) * (0.9 + 0.12 * N(3.0))[..., None]
    # el adoquín, a hiladas
    b_, h_ = 0.24, 0.15; fila = np.floor(W / h_); u = U / b_ + (fila % 2) * 0.5; co = np.floor(u); t = azar(fila, co)[..., None] if fino else 0.5
    ado = np.array((0.66, 0.62, 0.57), np.float32) * (1 - t) + np.array((0.80, 0.76, 0.70), np.float32) * t
    if fino: ado = ado * (1 - 0.36 * np.clip(1.2 - np.minimum(np.minimum(W / h_ % 1, 1 - W / h_ % 1) * h_ * p.kz, np.minimum(u % 1, 1 - u % 1) * b_ * p.kx), 0, 1))[..., None]
    ado = ado * (0.84 + 0.26 * N(4.0, 4.0))[..., None]
    losa = p.foto('stone_pavers', 0xcfc4b2, 0.6) * (0.88 + 0.2 * N(4.0, 6.0))[..., None]
    p.a = losa.astype(np.float32); GR = np.array((0.80, 0.77, 0.71), np.float32); NE = np.array((0.36, 0.34, 0.33), np.float32)
    dentro = np.minimum(np.minimum(31.0 - U, W - 38.6), np.minimum(U + 66.0, 97.0 - W))       # la plaza, metros hacia dentro
    p.pinta(dentro * p.kx * 0.6, lisa); p.pinta((dentro - 1.5) * p.kx, NE if not fino else piedrecilla(CLARA, GRIS, np.ones(X.shape, bool))); p.pinta((dentro - 1.9) * p.kx, mos)
    p.pinta((0.2 - np.abs(dentro - 0.1)) * p.kx, GR)
    for d in (np.minimum(W - 30.6, 38.2 - W), np.minimum(U - 33.0, 43.0 - U), np.minimum(W - 97.4, 104.6 - W)):      # las calles que la rodean
        p.pinta((d + 0.3) * p.kx * 0.8, GR); p.pinta(d * p.kx, NE); p.pinta((d - 0.08) * p.kx, ado)
    if not fino:
        d = 4.0 - a_las_lineas(X, Z, COCHES_, 14.0); p.pinta((d + 2.6) * 0.8 * (np.maximum(np.abs(U), np.abs(W - 40)) > 66), (0.74, 0.71, 0.66)); p.pinta(d * 1.4 * (dentro < -4), p.foto('asphalt_02', 0xa09d98, 0.5))
    # la explanada: dos fajas de gris que llevan a la escalinata, y su rueda de piedra
    exp = (W < 30.2) & (W > -6) & (np.abs(U) < 20); p.pinta(exp * 1.0, lisa); r_ = np.hypot(U, W - 21.0)
    rueda = ((np.abs(r_ - 6.4) < 0.22) | (np.abs(r_ - 4.9) < 0.1) | ((r_ < 4.4) & (np.sin(np.arctan2(U, W - 21.0) * 8) * 2.2 + 2.2 > r_)) | (np.abs(np.abs(U) - 7.2) < 0.16)) & exp
    p.pinta(rueda * 0.9, piedrecilla(CLARA, GRIS, np.ones(X.shape, bool)))
    # lo que se ha andado, y lo que ha llovido otras tardes
    p.a = p.a * (0.88 + 0.2 * N(6.0, 9.0))[..., None] * (0.94 + 0.1 * N(1.1, 5.0))[..., None]
    p.pinta(np.clip(N(5.2, 12.0) * 1.2 + N(1.4, 3.0) * 0.4 - 1.02, 0, 1) * 2.2 * 0.24, (0.42, 0.44, 0.36))       # el verdín de aquí
def tex_pista ():
    p = Plano(1024, 4096, PX0, PX1, PZ0, PZ1, 160); plaza(p); q = Huellas(p.a, PX0, PX1, PZ0, PZ1)
    gastar(q, ((-4.0, -15.0, 1.5), (4.7, -35.0, 1.6), (-1.6, -54.0, 1.4), (5.4, -7.0, 1.1)), manchas=18, grietas=16, rastro=10, hojas=((0.34, 0.44, 0.16), (0.55, 0.42, 0.16), (0.24, 0.34, 0.14)), hierba=False)
    p.a = q.a; return p.guardar('pista', 88)
def tex_plaza ():
    p = Plano(2048, 1843, LX0, LX1, LZ0, LZ1, 64); plaza(p); return p.guardar('plaza-plano', 86)
BX0, BX1, BZ0, BZ1 = -900.0, 900.0, -1480.0, 420.0
def tex_barrio ():
    """Las calles, los patios y los árboles de alrededor, según el plano."""
    p = Plano(1940, 2048, BX0, BX1, BZ0, BZ1, 64)
    p.a = p.foto('concrete_floor_worn_001', 0xa39a8b, 0.4) * (0.82 + 0.3 * p.nb(24))[..., None]
    p.pinta((p.nb(60) * 0.6 + p.nb(18) * 0.5 - 0.52) * 6, p.foto('leafy_grass', 0x4c6a34, 0.8) * (0.7 + 0.5 * p.nb(9))[..., None])
    p.pinta((p.nb(40) - 0.66) * 6 * 0.6, (0.66, 0.5, 0.38))
    d = a_las_lineas(p.mx, p.mz, COCHES_, 14.0); p.pinta((6.6 - d) * 0.9, (0.66, 0.63, 0.58)); p.pinta((4.4 - d) * 1.1, (0.46, 0.45, 0.45))
    p.a *= (0.88 + 0.2 * p.nb(7))[..., None]; return p.guardar('barrio-plano', 84)

# ==================================================================================
# 2. LAS FACHADAS, todas en una imagen
# ==================================================================================
PI = Pieles(2048, 2048, k=72.0)
RO, RO2, BL, BL2, OS = (0.84, 0.55, 0.51), (0.74, 0.44, 0.41), (0.95, 0.91, 0.84), (0.80, 0.74, 0.66), (0.13, 0.10, 0.10)
def tex_pieles ():
    RF = random.Random(5)
    def sucio (v, X, Y, al, k=1.0):
        """Chorros bajo las cornisas, humedad al pie y el muro a manchas: aquí llueve todos los días."""
        o = RF.uniform(0, 90); n = vn_np(X / 1.3 + o, Y / 1.7 + o) * 0.6 + vn_np(X / 0.35 + o, Y / 0.5) * 0.4
        ch = np.clip(vn_np(X / 0.16 + o, Y / 3.0) * 1.5 - 0.75, 0, 1) * np.clip(1 - np.abs((Y % 6.4) - 5.6) / 2.6, 0, 1)
        v *= np.clip(0.9 + 0.18 * n - 0.26 * k * ch - 0.12 * k * np.clip(1 - Y / 0.8, 0, 1), 0, 1.1)[..., None]
    def moldura (v, X, Y, y0, y1, c=BL):
        v[(Y > y0) & (Y < y1)] = c; v[(Y > y0 - 0.1) & (Y <= y0)] *= 0.62; v[(Y > y1 - 0.06) & (Y < y1)] = np.array(c) * 1.05
    def ventana (v, X, Y, cx, y0, w, h, arco=True, luz=False, fronton=False, hoja=(0.36, 0.24, 0.2)):
        """Hueco con su marco blanco: cristales a cuarterones, y dintel en arco o recto."""
        arr = y0 + h - w / 2 if arco else y0 + h
        f = (lambda m, d=0.0: en_arco(X, Y, cx, y0 - d, arr, m)) if arco else (lambda m, d=0.0: en_caja(X, Y, cx - m, cx + m, y0 - d, arr + (m - w / 2)))
        v[f(w / 2 + 0.22, 0.16)] = BL; v[f(w / 2 + 0.04)] = BL2
        v[en_caja(X, Y, cx - w / 2 - 0.34, cx + w / 2 + 0.34, y0 - 0.3, y0 - 0.1)] = BL; v[en_caja(X, Y, cx - w / 2 - 0.34, cx + w / 2 + 0.34, y0 - 0.4, y0 - 0.3)] = np.array(RO) * 0.7
        d = f(w / 2); t = np.clip((Y - y0) / h, 0, 1)[..., None]
        v[d] = ((np.array((1.0, 0.72, 0.36)) * (0.6 + 0.35 * t)) if luz else (np.array((0.10, 0.11, 0.13)) * (1 - t) + np.array((0.40, 0.33, 0.33)) * t))[d] if not isinstance(luz, tuple) else luz
        g = d & ((np.abs(X - cx) < 0.05) | (np.abs(np.abs(X - cx) - w / 2 + 0.05) < 0.05) | (((Y - y0) % 0.72) < 0.055)); v[g] = hoja
        v[d & (Y > arr) & (Y < arr + 0.1)] = hoja
        if arco: v[en_caja(X, Y, cx - 0.16, cx + 0.16, y0 + h, y0 + h + 0.42)] = BL            # la clave
        if fronton:
            y = y0 + h + 0.42; k = (np.abs(X - cx) < w / 2 + 0.5) & (Y > y) & (Y < y + 0.5 - np.abs(X - cx) * 0.36); v[k] = BL; v[(np.abs(X - cx) < w / 2 + 0.3) & (Y > y + 0.1) & (Y < y + 0.36 - np.abs(X - cx) * 0.36)] = RO2
    def pilastra (v, X, Y, cx, y0, y1, m=0.3):
        v[en_caja(X, Y, cx - m, cx + m, y0, y1)] = BL; v[en_caja(X, Y, cx - m * 0.5, cx + m * 0.5, y0 + 0.5, y1 - 0.7)] = np.array(BL) * 0.93
        v[en_caja(X, Y, cx - m * 1.3, cx + m * 1.3, y1 - 0.42, y1)] = BL; v[en_caja(X, Y, cx - m * 1.15, cx + m * 1.15, y1 - 0.5, y1 - 0.42)] = BL2; v[en_caja(X, Y, cx - m * 1.25, cx + m * 1.25, y0, y0 + 0.36)] = BL
        v[en_caja(X, Y, cx + m, cx + m + 0.09, y0, y1)] *= 0.7
    def pisos (v, X, Y):
        """Las tres cornisas que dan la vuelta al teatro, el zócalo y el friso."""
        v[:] = RO; v[Y < 5.2] = np.array(RO) * 0.97
        for k in range(8): v[(np.abs(Y - 0.9 - k * 0.56) < 0.025) & (Y < 5.0)] = np.array(RO) * 0.82     # el almohadillado de la planta baja
        v[Y < 0.9] = BL2; moldura(v, X, Y, 5.1, 5.6); moldura(v, X, Y, 11.6, 11.9); v[(Y > 11.9) & (Y < 12.7)] = np.array(RO) * 0.94; moldura(v, X, Y, 12.7, 13.0); moldura(v, X, Y, 16.9, 17.6)
        v[(Y > 16.5) & (Y < 16.8) & ((X % 0.44) < 0.2)] = BL                                        # los dentellones
    v, X, Y = PI.celda('ala', 6.6, 17.6, k=46); pisos(v, X, Y)
    for cx in (-2.9, 2.9): pilastra(v, X, Y, cx, 0.9, 5.1, 0.34); pilastra(v, X, Y, cx, 5.6, 11.6, 0.32); pilastra(v, X, Y, cx, 13.0, 16.9, 0.28)
    ventana(v, X, Y, 0, 1.3, 1.5, 3.1); ventana(v, X, Y, 0, 6.5, 1.5, 3.7, luz=True, fronton=True); v[en_caja(X, Y, -0.9, 0.9, 12.05, 12.55)] = BL; v[en_caja(X, Y, -0.8, 0.8, 12.13, 12.47)] = RO2; ventana(v, X, Y, 0, 13.7, 2.3, 2.1); sucio(v, X, Y, 17.6)
    for n, luz in (('lado', False), ('lado2', True)):
        v, X, Y = PI.celda(n, 4.4, 17.6, k=46); pisos(v, X, Y); pilastra(v, X, Y, -2.06, 5.6, 11.6, 0.26); pilastra(v, X, Y, 2.06, 5.6, 11.6, 0.26)
        ventana(v, X, Y, 0, 1.3, 1.4, 3.0); ventana(v, X, Y, 0, 6.5, 1.4, 3.6, luz=luz, fronton=True); ventana(v, X, Y, 0, 13.6, 1.9, 1.9); v[en_caja(X, Y, -1.5, 1.5, 12.08, 12.52)] = BL; v[en_caja(X, Y, -1.4, 1.4, 12.16, 12.44)] = RO2; sucio(v, X, Y, 17.6)
    for n, puerta in (('arco', False), ('arco2', True)):                                         # los arcos de la entrada, con el vestíbulo encendido
        v, X, Y = PI.celda(n, 3.54, 5.2); v[:] = BL
        for k in range(10): v[np.abs(Y - 0.5 - k * 0.5) < 0.02] = np.array(BL) * 0.78
        a = en_arco(X, Y, 0, 0.0, 3.3, 1.2); m = en_arco(X, Y, 0, 0.0, 3.3, 1.42); v[m] = RO; v[m & (np.abs(np.hypot(X, Y - 3.3) - 1.4) < 0.03) & (Y > 3.3)] = RO2; t = np.clip(Y / 4.4, 0, 1)[..., None]
        v[a] = (np.array((0.56, 0.36, 0.2)) * (1 - t) + np.array((0.2, 0.12, 0.1)) * t)[a]; v[a & (Y < 0.5)] = (0.42, 0.3, 0.2)
        b = en_arco(X, Y, 0.05, 0.3, 2.7, 0.8); v[b] = BL2; b = en_arco(X, Y, 0.05, 0.3, 2.7, 0.66); v[b] = (1.0, 0.76, 0.42) if puerta else (0.34, 0.2, 0.13); v[b & ((np.abs(X - 0.05) < 0.05) | ((Y % 0.7) < 0.06))] = (0.3, 0.18, 0.12)
        v[a & ((X < -0.98) | (Y > 3.9))] *= 0.55; v[en_caja(X, Y, -0.22, 0.22, 4.4, 4.95)] = BL; v[en_caja(X, Y, -0.22, 0.22, 4.36, 4.42)] *= 0.7; sucio(v, X, Y, 5.2, 0.6)
    for n, al, w, h, cxs in (('logia1', 6.2, 1.5, 4.0, (0,)), ('logia2', 4.4, 1.3, 2.7, (0,))):    # los fondos de la logia, ya en sombra
        v, X, Y = PI.celda(n, 3.54, al); v[:] = np.array(RO) * 0.9; pilastra(v, X, Y, -1.77, 0.0, al - 0.1, 0.26); pilastra(v, X, Y, 1.77, 0.0, al - 0.1, 0.26); ventana(v, X, Y, 0, 0.12, w, h, luz=True, fronton=al > 5)
        v *= (1.0 - 0.34 * np.clip((Y - al * 0.45) / (al * 0.55), 0, 1))[..., None]; sucio(v, X, Y, al, 0.3)
    v, X, Y = PI.celda('friso', 3.54, 1.2); v[:] = BL; v[en_caja(X, Y, -1.35, 1.35, 0.3, 0.78)] = RO; v[(np.hypot(X / 1.6, Y - 0.54) < 0.14)] = BL; v[(Y > 0.92) & (Y < 1.06) & ((X % 0.3) < 0.15)] = BL2; v[Y < 0.08] = BL2; sucio(v, X, Y, 1.2, 0.3)
    # el frontón en curva: las figuras de estuco alrededor del escudo, entre guirnaldas
    v, X, Y = PI.celda('fronton', 17.8, 4.2, k=46); v[:] = np.array(RO) * 0.96; rel = np.zeros(X.shape, np.float32)
    def bulto (cx, cy, rx, ry, g=0.0):
        nonlocal rel
        c, s = math.cos(g), math.sin(g); dx, dy = X - cx, Y - cy; d = 1 - ((dx * c + dy * s) / rx) ** 2 - ((-dx * s + dy * c) / ry) ** 2; rel = np.maximum(rel, np.sqrt(np.clip(d, 0, 1)) * min(rx, ry))
    bulto(0, 1.9, 0.75, 1.1); bulto(0, 3.15, 0.5, 0.3)
    for s in (-1, 1):
        for cx, cy, rx, ry, g in ((1.5, 1.5, 0.34, 0.95, 0.35), (1.15, 2.6, 0.24, 0.26, 0), (2.4, 0.9, 0.95, 0.3, -0.2), (3.0, 1.55, 0.3, 0.75, 0.5), (2.72, 2.35, 0.2, 0.23, 0), (4.1, 0.75, 0.9, 0.26, -0.15), (4.7, 1.1, 0.26, 0.5, 0.8), (4.5, 1.72, 0.17, 0.19, 0), (5.7, 0.62, 0.8, 0.2, -0.1), (6.9, 0.5, 0.45, 0.14, -0.1), (2.0, 2.1, 0.7, 0.12, 0.5), (3.6, 1.35, 0.6, 0.1, 0.3)): bulto(s * cx, cy, rx, ry, s * g)
    gy, gx = np.gradient(rel); lz = np.clip(0.86 + (gx * -1.0 + -gy * 1.0) * 3.2, 0.5, 1.12)[..., None]; v[rel > 0.02] = (np.array(BL) * lz)[rel > 0.02]; v[en_caja(X, Y, -0.34, 0.34, 1.3, 2.4)] = (0.2, 0.42, 0.3); v[np.hypot(X, Y - 1.85) < 0.2] = (0.2, 0.3, 0.6)
    v[Y < 0.16] = BL; sucio(v, X, Y, 4.2, 0.3)
    # la mampostería roja de la terraza, con su junta clara
    for n, pu in (('terraza', False), ('puerta-t', True)):
        v, X, Y = PI.celda(n, 4.5, 4.6, k=64); v[:] = (0.70, 0.60, 0.52)
        pts = [(RF.uniform(-2.3, 2.3), RF.uniform(-0.1, 4.6)) for _ in range(190)]; d1 = np.full(X.shape, 9.0, np.float32); d2 = d1.copy(); cual = np.zeros(X.shape, np.int32)
        for i, (px, py) in enumerate(pts):
            d = np.hypot((X - px + 2.25) % 4.5 - 2.25, (Y - py) * 1.25); m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); cual = np.where(m, i, cual); d1 = np.where(m, d, d1)
        tono = np.array([RF.choice(((0.60, 0.34, 0.28), (0.52, 0.29, 0.25), (0.68, 0.41, 0.32), (0.48, 0.31, 0.28), (0.63, 0.45, 0.37))) for _ in pts], np.float32) * np.array([[RF.uniform(0.86, 1.14)] for _ in pts], np.float32)
        m = (d2 - d1) > 0.045; v[m] = (tono[cual] * (0.84 + 0.3 * vn_np(X / 0.12, Y / 0.12))[..., None])[m]; moldura(v, X, Y, 4.3, 4.6); v[Y < 0.35] = BL2
        if pu:
            a = en_arco(X, Y, 0, 0.0, 2.3, 1.05); v[en_arco(X, Y, 0, 0.0, 2.3, 1.32)] = BL; v[a] = (0.1, 0.08, 0.08); v[a & (((X + 9) % 0.24) < 0.05)] = (0.26, 0.24, 0.24); v[a & (np.abs(Y - 2.3) < 0.05)] = (0.26, 0.24, 0.24)
        sucio(v, X, Y, 4.6, 1.2)
    v, X, Y = PI.celda('baranda', 4.5, 1.15); v[:] = (0.44, 0.26, 0.24); n_ = 15; u = (X + 2.25) / 4.5 * n_ % 1 - 0.5; gr = 0.15 + 0.2 * np.exp(-((Y - 0.42) / 0.16) ** 2) + 0.06 * (np.abs(Y - 0.78) < 0.05)
    b = np.abs(u) < gr; v[b] = (np.array(BL) * (1.0 - 0.5 * np.clip(np.abs(u - 0.06) / 0.4, 0, 1))[..., None])[b]; v[Y < 0.18] = BL; v[Y > 0.95] = BL; v[(Y > 0.9) & (Y < 0.95)] = BL2
    v, X, Y = PI.celda('atico', 3.5, 3.0); v[:] = RO; moldura(v, X, Y, 2.6, 3.0); v[np.hypot(X, Y - 1.35) < 0.78] = BL; v[np.hypot(X, Y - 1.35) < 0.58] = OS; v[(np.hypot(X, Y - 1.35) < 0.58) & ((np.abs(X) < 0.04) | (np.abs(Y - 1.35) < 0.04))] = BL2; v[Y < 0.2] = BL2; sucio(v, X, Y, 3.0)
    # LAS CASAS del Largo: una planta o dos, puertas altas en arco y su antepecho con adornos
    COL = [((0.93, 0.76, 0.42), (0.30, 0.42, 0.34)), ((0.60, 0.78, 0.82), (0.93, 0.92, 0.88)), ((0.87, 0.55, 0.44), (0.30, 0.22, 0.18)), ((0.72, 0.80, 0.62), (0.26, 0.38, 0.32)), ((0.94, 0.90, 0.80), (0.24, 0.36, 0.52)), ((0.80, 0.62, 0.72), (0.42, 0.26, 0.22))]
    for i, (c, po) in enumerate(COL):
        c = np.array(c, np.float32)
        for n, al in ((f'bajo{i}', 4.6), (f'alto{i}', 4.2)):
            v, X, Y = PI.celda(n, 3.3, al, k=42); v[:] = c; w = 1.25; y0 = 0.12 if al > 4.5 else 0.75; h = 3.4 if al > 4.5 else 2.7; arco = i % 2 == 0; arr = y0 + h - w / 2 if arco else y0 + h
            f = (lambda m: en_arco(X, Y, 0, y0, arr, m)) if arco else (lambda m: en_caja(X, Y, -m, m, y0, arr + m - w / 2))
            v[f(w / 2 + 0.2)] = BL; v[f(w / 2)] = po; d = f(w / 2 - 0.1); v[d & ((Y * 11 % 1) < 0.35)] = np.array(po) * 0.72; v[f(w / 2) & (np.abs(X) < 0.04)] = np.array(po) * 0.5
            b = f(w / 2 - 0.1) & (Y > arr - 0.15); v[b] = (0.98, 0.74, 0.4) if i % 3 == 0 else (0.2, 0.2, 0.22); v[b & (np.abs((X * 3.2) % 1 - 0.5) < 0.08)] = BL
            for s in (-1, 1): v[en_caja(X, Y, s * 1.65 - 0.16, s * 1.65 + 0.16, 0, al)] = BL
            if al > 4.5: v[Y < 0.6] = np.where((np.abs(X) > w / 2 + 0.2)[..., None], c * 0.62, v)[Y < 0.6]
            else:
                v[en_caja(X, Y, -1.1, 1.1, 0.0, 0.12)] = BL; z = en_caja(X, Y, -1.05, 1.05, 0.12, 1.0); v[z & (((X * 8) % 1 < 0.2) | (Y > 0.94))] = (0.16, 0.16, 0.17)       # el balcón de hierro
            moldura(v, X, Y, al - 0.34, al); sucio(v, X, Y, al, 1.0)
    for i in (0, 1):
        v, X, Y = PI.celda(f'peto{i}', 3.3, 1.1, k=42); v[:] = (0.9, 0.84, 0.74); v[Y > 0.94] = BL; v[Y < 0.12] = BL2
        if i: v[((np.abs((X * 2.2) % 1 - 0.5) > 0.24)) & (Y > 0.2) & (Y < 0.86)] = (0.45, 0.38, 0.34)
        else: v[np.hypot(X / 1.7, Y - 0.52) < 0.26] = BL2
        sucio(v, X, Y, 1.1)
    # la iglesia: piedra amarillenta, rosetón y puertas
    v, X, Y = PI.celda('ig-frente', 11.4, 15.0, k=26); am = np.array((0.86, 0.74, 0.55), np.float32); v[:] = am
    for cx in (-5.3, -2.6, 2.6, 5.3): v[en_caja(X, Y, cx - 0.35, cx + 0.35, 0, 14.2)] = (0.95, 0.9, 0.8)
    for cx, w, h, y0 in ((0, 2.2, 5.0, 0), (-3.95, 1.3, 3.4, 0), (3.95, 1.3, 3.4, 0), (-3.95, 1.1, 3.0, 7.4), (3.95, 1.1, 3.0, 7.4)): v[en_arco(X, Y, cx, y0, y0 + h - w / 2, w / 2 + 0.3)] = (0.95, 0.9, 0.8); v[en_arco(X, Y, cx, y0, y0 + h - w / 2, w / 2)] = (0.24, 0.16, 0.12)
    d = np.hypot(X, Y - 9.4); v[d < 1.7] = (0.95, 0.9, 0.8); v[d < 1.35] = (0.2, 0.25, 0.4); v[(d < 1.35) & (np.abs(np.sin(np.arctan2(Y - 9.4, X) * 4)) < 0.14)] = (0.9, 0.84, 0.7); moldura(v, X, Y, 6.3, 6.8); moldura(v, X, Y, 14.2, 15.0); sucio(v, X, Y, 15.0)
    v, X, Y = PI.celda('ig-lado', 4.6, 12.0, k=26); v[:] = am; v[en_caja(X, Y, -2.3, -1.8, 0, 12)] = (0.95, 0.9, 0.8); v[en_arco(X, Y, 0.2, 4.5, 8.2, 0.95)] = (0.95, 0.9, 0.8); v[en_arco(X, Y, 0.2, 4.7, 8.2, 0.7)] = (0.2, 0.24, 0.34); moldura(v, X, Y, 11.2, 12.0); sucio(v, X, Y, 12.0)
    v, X, Y = PI.celda('ig-torre', 5.0, 7.0, k=30); v[:] = am
    for s in (-1, 1): v[en_caja(X, Y, s * 2.2 - 0.35, s * 2.2 + 0.35, 0, 7)] = (0.95, 0.9, 0.8)
    v[en_arco(X, Y, 0, 1.0, 4.4, 1.15)] = (0.95, 0.9, 0.8); v[en_arco(X, Y, 0, 1.2, 4.4, 0.85)] = (0.12, 0.1, 0.1); moldura(v, X, Y, 6.3, 7.0); sucio(v, X, Y, 7.0)
    # el Palacio de Justicia, amarillo y blanco
    v, X, Y = PI.celda('justicia', 4.0, 12.0, k=26); v[:] = (0.93, 0.78, 0.46); moldura(v, X, Y, 5.2, 5.7); moldura(v, X, Y, 11.2, 12.0)
    for y0, h in ((0.9, 3.4), (6.6, 3.6)): v[en_arco(X, Y, 0, y0, y0 + h - 0.7, 0.95)] = BL; v[en_arco(X, Y, 0, y0, y0 + h - 0.7, 0.7)] = (0.2, 0.2, 0.22)
    for s in (-1, 1): v[en_caja(X, Y, s * 2.0 - 0.22, s * 2.0 + 0.22, 0, 11.2)] = BL
    sucio(v, X, Y, 12.0)
    v, X, Y = PI.celda('ladrillo-e', 2.0, 1.0); v[:] = (0.9, 0.86, 0.78)
    return PI.guardar('pieles', 90)
def tex_cupula ():
    """Un gajo de la cúpula (1/12): 36.000 escamas de Alsacia en verde, amarillo, azul y oro."""
    W, Hh = 256, 704; yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32); u, v = (xx + 0.5) / W - 0.5, 1 - (yy + 0.5) / Hh
    fi = np.floor(v * 58); uu = (u + 0.5) * 16 + (fi % 2) * 0.5; co = np.floor(uu); cu, cv = ((co + 0.5 - (fi % 2) * 0.5) / 16) - 0.5, (fi + 0.5) / 58       # cada escama, un color entero
    VE, AM, AZ, OR = [np.array(c, np.float32) for c in ((0.16, 0.50, 0.27), (0.96, 0.78, 0.18), (0.10, 0.20, 0.46), (0.82, 0.62, 0.24))]
    a = np.zeros((Hh, W, 3), np.float32); a[:] = VE; ab_ = np.abs(cu)
    d = ab_ * 2.1 + np.abs(cv - 0.15) / 0.14; a[d < 1] = AM; a[d < 0.52] = AZ                     # los rombos de la bandera
    f = (cv > 0.3) & (cv < 0.42); a[f] = AZ; a[f & (np.abs(cv - 0.36 - 0.03 * np.sign(np.sin(cu * 12 * math.pi))) < 0.012)] = AM; a[(np.abs(cv - 0.3) < 0.01) | (np.abs(cv - 0.42) < 0.01)] = AM
    s = cv >= 0.43; pet = ab_ < 0.47 * np.clip(1 - (cv - 0.43) / 0.62, 0, 1) ** 0.8; a[s] = VE * 0.9; a[s & pet] = OR; a[s & (ab_ < 0.2 * np.clip(1 - (cv - 0.43) / 0.34, 0, 1))] = AZ; a[s & (np.abs(ab_ - 0.47 * np.clip(1 - (cv - 0.43) / 0.62, 0, 1) ** 0.8) < 0.035)] = AM
    fx, fy = uu - co - 0.5, v * 58 - fi; a *= (0.8 + 0.34 * azar(fi, co))[..., None]; a *= (1 - 0.42 * np.clip(1 - (fy + 0.35 - 1.2 * fx * fx) * 3.0, 0, 1))[..., None]
    return guardar('cupula-amazonas', np.clip(a * 1.02, 0, 1), 90)
def tex_tormenta ():
    """El cielo: una muralla de nubes de tormenta alumbrada de frente por el último sol, y la raya de luz debajo."""
    Hh, W = 768, 2048; yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32); e = 1 - yy / (Hh - 1); a = np.zeros((Hh, W, 3), np.float32)
    par = [(0.0, (1.0, 0.80, 0.55)), (0.035, (0.98, 0.73, 0.50)), (0.09, (0.80, 0.60, 0.53)), (0.2, (0.52, 0.48, 0.55)), (0.45, (0.34, 0.37, 0.48)), (1.0, (0.24, 0.28, 0.40))]
    for k in range(3): a[..., k] = np.interp(e, [p[0] for p in par], [p[1][k] for p in par])
    e2 = np.clip(e, 0.01, 1) ** 0.62
    def nb (fx, fy, o): return vn_np(xx / W * fx * 0.62 + o, e2 * fy * 1.25 + o * 1.3)
    def masa (o): return 0.5 * nb(16, 7, o) + 0.27 * nb(37, 17, o + 20) + 0.15 * nb(83, 38, o + 40) + 0.08 * nb(180, 84, o + 60)
    d = masa(3.0); e2_, e2 = e2, e2 + 0.02; arriba = masa(3.0); e2 = e2_
    cub = np.clip((d - 0.43 + 0.14 * np.clip((e - 0.10) * 4, 0, 1)) * 6, 0, 1) * np.clip((e - 0.05) * 18, 0, 1); luz = np.clip(0.5 + (d - arriba) * 7.5, 0, 1); baja = np.clip(1 - e * 2.6, 0, 1)
    os_ = np.array((0.27, 0.29, 0.38)) * (1 - baja[..., None]) + np.array((0.50, 0.40, 0.43)) * baja[..., None]; cl = np.array((0.62, 0.59, 0.66)) * (1 - baja[..., None]) + np.array((1.0, 0.80, 0.62)) * baja[..., None]
    nu = os_ * (1 - luz[..., None]) + cl * luz[..., None]; a = a * (1 - cub[..., None] * 0.94) + nu * cub[..., None] * 0.94
    llu = np.clip(vn_np(xx / W * 26 + 7, e * 0.6) * 2 - 1.15, 0, 1) * np.clip(1 - np.abs(e - 0.07) / 0.07, 0, 1); a = a * (1 - 0.34 * llu[..., None]) + np.array((0.44, 0.40, 0.46)) * 0.34 * llu[..., None]      # las cortinas de agua, sobre la selva
    return guardar('cielo', np.clip(a, 0, 1), 88)

tex_p = tex_pieles()
PISTA = material('pista', tex_pista(), rug=0.7); PLAZA = material('plaza-plano', tex_plaza(), rug=0.8); BARRIO = material('barrio-plano', tex_barrio(), rug=0.95)
PIEL = material('pieles', tex_p, rug=0.85); CUPULA = material('cupula-amazonas', tex_cupula(), rug=0.35)
ADOQUIN = material('adoquin', de_polyhaven('stone_pavers', 512, 0xb3a898, 0.6), rug=0.9); PIEDRA_M = material('piedra-monumento', de_polyhaven('concrete_floor_worn_001', 512, 0xbfa585, 0.5), rug=0.85); PIEDRA_C = material('piedra-clara', de_polyhaven('concrete_floor_worn_001', 512, 0xdccfba, 0.45), rug=0.9)
AZOTEA = material('azotea', de_polyhaven('gravel_stones', 256, 0xa89f93, 0.4), rug=0.95); CHAPA = material('chapa-tejado', de_polyhaven('rusty_metal_02', 256, 0xb0a49a, 0.35), rug=0.7)
TEJA = [material('teja-0', de_polyhaven('ceramic_roof_01', 256, 0xb9694a, 0.6), rug=0.9), material('teja-1', de_polyhaven('ceramic_roof_01', 256, 0x96553f, 0.6), rug=0.9)]
# OJO: los colores lisos van en LINEAL.
BLANCO = material('blanco', color=(0.72, 0.64, 0.53), rug=0.7); ROSA_L = material('rosa-liso', color=(0.62, 0.25, 0.21), rug=0.8); ORO = material('oro', color=(0.72, 0.46, 0.11), rug=0.35); HIERRO = material('hierro', color=(0.03, 0.045, 0.035), rug=0.6)
BRONCE = material('bronce', color=(0.075, 0.095, 0.07), rug=0.5); GRANITO = material('granito-mon', color=(0.50, 0.41, 0.30), rug=0.8); FAROL = material('brillo-farol', color=(1.0, 0.84, 0.58), emite=1.8)
RESINA = material('resina', color=(0.02, 0.03, 0.022), rug=0.5); VERDE = material('brillo-verde', color=(0.25, 1.0, 0.45), emite=2.2); LUNA = material('hondo', color=(0.05, 0.045, 0.045), rug=0.6); MADERA = material('madera', color=(0.26, 0.15, 0.08), rug=0.9)
OITI = [material(f'arbol-oiti-{i}', color=c, rug=1.0) for i, c in enumerate([(0.05, 0.13, 0.035), (0.075, 0.17, 0.045), (0.10, 0.20, 0.05)])]
SELVA = [material(f'selva-{i}', color=c, rug=1.0) for i, c in enumerate([(0.035, 0.11, 0.035), (0.05, 0.145, 0.045), (0.075, 0.17, 0.05)])]; TRONCO = material('tronco', color=(0.13, 0.09, 0.06))
RIO = material('rio-negro', tex_mar_vivo([(0.0, (0.27, 0.27, 0.33)), (1.0, (0.27, 0.27, 0.33))], prados=0.1), rug=0.12)
LEJOS = material('monte-selva', color=(0.055, 0.10, 0.06), rug=1.0); AZUL = material('kiosco-azul', color=(0.05, 0.22, 0.36), rug=0.6)
FACHADAS = [material(f'f-manaos-{i}', tex_postigos(f'manaos-{i}', b, p)) for i, (b, p) in enumerate([((0.90, 0.76, 0.50), (0.26, 0.36, 0.3)), ((0.70, 0.80, 0.82), (0.9, 0.9, 0.86)), ((0.88, 0.64, 0.54), (0.36, 0.25, 0.2)), ((0.90, 0.87, 0.79), (0.3, 0.38, 0.46))])]
TORRES = [material('t-blanca', tex_crema('ma-t', (0.86, 0.84, 0.79), balcon=0.5)), material('t-oficina', tex_oficina('ma-of', (0.78, 0.74, 0.68), (0.25, 0.3, 0.34))), material('t-roja', tex_crema('ma-r', (0.82, 0.6, 0.52), balcon=0.4))]
CIELO = material('cielo', tex_tormenta(), emite=1.0)
print('TEXTURAS', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 3. EL SUELO
# ==================================================================================
config_suelo(-1500, 1500, -1500, 1500, (-90, 90), (-200, 96))
uv_z = lambda x0, x1, z0, z1: lambda x, z: (min(0.9995, max(0.0005, (x - x0) / (x1 - x0))), min(0.9995, max(0.0005, 1 - (z - z0) / (z1 - z0))))
ORILLA = [tuple(q) for q in DATOS['orillas'][0]]
TIERRA = ORILLA + [(-3576.0, 3400.0), (3400.0, 3400.0), (3400.0, -3667.0)]
rect('P', PISTA, PX0, PX1, PZ0, PZ1, 0.0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
def de_plaza (x0, x1, z0, z1):
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    return None if not (LX0 < cx < LX1 and LZ0 < cz < LZ1) or (PX0 < cx < PX1 and PZ0 < cz < PZ1) else (PLAZA, uv_z(LX0, LX1, LZ0, LZ1))
terreno_plano('GP', [(-1500.0, -1500.0), (1500.0, -1500.0), (1500.0, 1500.0), (-1500.0, 1500.0)], (LX0, -40.0, PX0, PX1, 40.0, LX1), (LZ0, PZ0, -40.0, -14.0, PZ1, 40.0, LZ1), de_plaza)
def de_barrio (x0, x1, z0, z1):
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    if LX0 < cx < LX1 and LZ0 < cz < LZ1: return None
    return BARRIO, (uv_z(BX0, BX1, BZ0, BZ1) if BX0 < cx < BX1 and BZ0 < cz < BZ1 else lambda x, z: (x / 1800.0 + 0.5, z / 1900.0))
terreno_plano('G', TIERRA, (-1500.0, BX0, -500.0, -250.0, LX0, LX1, 250.0, 500.0, BX1, 1500.0), (-1500.0, BZ0, -1100.0, -800.0, -500.0, -250.0, LZ0, LZ1, 200.0, BZ1, 1500.0), de_barrio)
fuera = lambda x0, x1, z0, z1: None if -1500 <= x0 and x1 <= 1500 and -1500 <= z0 and z1 <= 1500 else (BARRIO, lambda x, z: (x / 1800.0 + 0.5, z / 1900.0))
terreno_plano('T', TIERRA, (-3200.0, -1500.0, 1500.0, 3200.0), (-3300.0, -1500.0, 1500.0, 3200.0), fuera)
AGUA_Y = -9.0
rect('CP', RIO, -3300.0, 3300.0, -3350.0, 1500.0, AGUA_Y, baldosa=120.0)
for a, b in zip(ORILLA, ORILLA[1:]):
    if a[1] < 900: cara('T', MADERA, [P(*a, AGUA_Y - 0.5), P(*b, AGUA_Y - 0.5), P(*b, 0.0), P(*a, 0.0)], hacia=P((b[1] - a[1]), -(b[0] - a[0])) - P(0, 0), baldosa=8.0)

# ==================================================================================
# 4. LA TERRAZA, LA ESCALINATA Y LAS RAMPAS
# ==================================================================================
def pretil (pts, grupo='P', ev='EV', poste=4.5, pie=None):
    """Una balaustrada por una línea de puntos (a, b, alto): el panel por las dos caras, su pasamanos y los pilares."""
    for (a0, b0, h0), (a1, b1, h1) in zip(pts, pts[1:]):
        l = math.hypot(a1 - a0, b1 - b0); n = max(1, round(l / poste)); d = V((a1 - a0, b1 - b0, 0)) / l
        for k in range(n):
            p, q = [(a0 + (a1 - a0) * t, b0 + (b1 - b0) * t, h0 + (h1 - h0) * t) for t in (k / n, (k + 1) / n)]
            for s in (1, -1):
                o = (-d.y * 0.09 * s, d.x * 0.09 * s); w = [T0(p[0] + o[0], p[1] + o[1], p[2]), T0(q[0] + o[0], q[1] + o[1], q[2])]
                f = dir_t(-d.y * s, d.x * s); e = w if (w[1] - w[0]).dot((-f).cross(V((0, 0, 1)))) > 0 else w[::-1]
                cara(grupo, PIEL, [e[0], e[1], e[1] + V((0, 0, 1.1)), e[0] + V((0, 0, 1.1))], uvs=PI.uvs('baranda', 0.0, max(0.12, min(1.0, l / n / poste))), hacia=f)
            m0, m1 = T0(p[0], p[1], p[2] + 1.15), T0(q[0], q[1], q[2] + 1.15); e_ = (m1 - m0).normalized() * 0.36; barra(ev, BLANCO, m0 + e_, m1 - e_, 0.26)
            if k or pie is None or pie: poste_de(ev, p)
        ult = (a1, b1, h1)
    poste_de(ev, ult)
def poste_de (ev, p):
    cubo(ev, ROSA_L, T0(p[0], p[1], p[2] + 0.55), (0.5, 0.5, 1.15), GT); cubo(ev, BLANCO, T0(p[0], p[1], p[2] + 1.26), (0.66, 0.66, 0.2), GT); cubo(ev, BLANCO, T0(p[0], p[1], p[2] + 0.12), (0.6, 0.6, 0.24), GT)
def paramento (grupo, a, b, ancho=4.5, h0=0.0, h1=Y_T, cel='terraza', fuera=None, y0=(0.0, 0.0)):
    """Un lienzo de la mampostería entre dos puntos (a, b) de los ejes del teatro; `y0`: su alto en cada punta (rampas)."""
    l = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, round(l / ancho))
    for k in range(n):
        p, q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (k / n, (k + 1) / n)]
        hp, hq = [h1 + (y0[0] + (y0[1] - y0[0]) * t if y0 != (0.0, 0.0) else 0.0) for t in (k / n, (k + 1) / n)]
        pa, pb = de_frente_t(p, q, fuera); ha, hb = (hp, hq) if pa == p else (hq, hp)
        u = PI.cel[cel]; f = min(1.0, l / n / ancho); V_ = lambda h: u[1] + (u[3] - u[1]) * min(1.0, h / 4.6); pts, uvs = [T0(*pa, 0), T0(*pb, 0), T0(*pb, hb), T0(*pa, ha)], [(u[0], u[1]), (u[0] + (u[2] - u[0]) * f, u[1]), (u[0] + (u[2] - u[0]) * f, V_(hb)), (u[0], V_(ha))]
        bien = [i for i in range(4) if not (i == 2 and hb < 0.02) and not (i == 3 and ha < 0.02)]
        if len(bien) > 2: cara(grupo, PIEL, [pts[i] for i in bien], uvs=[uvs[i] for i in bien], hacia=dir_t(*fuera))
def de_frente_t (a, b, f):
    q = T0(*b) - T0(*a); return (a, b) if q.dot((-dir_t(*f)).cross(V((0, 0, 1)))) > 0 else (b, a)
RA0, RA1, RB = 20.5, 27.5, 33.0                                                      # la rampa de la derecha, que baja hacia la plaza
# el frente, los costados y el fondo de la terraza
for a0, a1 in ((TA0, -2.8), (2.8, RA0)): paramento('P', (a0, TB1), (a1, TB1), fuera=(0, 1)); pretil([(a0, TB1, Y_T), (a1, TB1, Y_T)])
paramento('C', (TA0, TB0), (TA0, TB1), fuera=(-1, 0)); paramento('C', (TA1, TB0), (TA1, TB1), fuera=(1, 0)); paramento('C', (TA0, TB0), (TA1, TB0), fuera=(0, -1))
pretil([(TA0, TB1, Y_T), (TA0, -26.0, Y_T)], 'C', 'T'); pretil([(TA1, TB1, Y_T), (TA1, TB0, Y_T)], 'C', 'T')
piso = lambda g, a0, a1, b0, b1: cara(g, ADOQUIN, [T(a0, b0), T(a1, b0), T(a1, b1), T(a0, b1)], hacia=ARRIBA, baldosa=3.0)
piso('P', TA0, TA1, -6.3, TB1); piso('C', TA0, -14.8, TB0, -6.3); piso('C', 16.2, TA1, TB0, -6.3); piso('C', -14.8, 16.2, TB0, -69.0)
def rampa (a0, a1, b0, b1, g, ev):
    """De b0 (arriba) a b1 (en la calle), con su muro y su balaustrada a los dos lados."""
    cara(g, ADOQUIN, [T0(a0, b0, Y_T), T0(a1, b0, Y_T), T0(a1, b1, 0.02), T0(a0, b1, 0.02)], hacia=ARRIBA, baldosa=3.0)
    for a, f in ((a0, (-1, 0)), (a1, (1, 0))): paramento(g, (a, b0), (a, b1), fuera=f, y0=(0.0, -Y_T + 0.001)); pretil([(a, b0, Y_T), (a, b1, 0.0)], g, ev)
rampa(RA0, RA1, TB1, RB, 'P', 'EV'); rampa(-33.5, TA0 - 0.2, -26.0, 9.0, 'C', 'T')
# LA ESCALINATA doble: dos brazos que salen de la calle, se abren y suben al rellano del centro.
LB, LA, NE_ = 13.2, 2.8, 18
bez = lambda p, c, q, t: ((1 - t) ** 2 * p[0] + 2 * t * (1 - t) * c[0] + t * t * q[0], (1 - t) ** 2 * p[1] + 2 * t * (1 - t) * c[1] + t * t * q[1])
paramento('P', (-LA, LB), (LA, LB), ancho=5.6, cel='puerta-t', fuera=(0, 1)); piso('P', -LA, LA, TB1, LB); pretil([(-LA, LB, Y_T), (LA, LB, Y_T)])
for s in (-1, 1):
    dentro_ = [bez((s * 10.4, 15.4), (s * 6.4, 13.2), (s * LA, LB), i / NE_) for i in range(NE_ + 1)]; fuera_ = [bez((s * 15.2, 12.6), (s * 12.2, 7.9), (s * LA, TB1), i / NE_) for i in range(NE_ + 1)]
    for i in range(NE_):
        h0, h1 = Y_T * i / NE_, Y_T * (i + 1) / NE_; a, b, c, d = dentro_[i], fuera_[i], fuera_[i + 1], dentro_[i + 1]
        cara('P', PIEDRA_C, [T0(*a, h0), T0(*b, h0), T0(*b, h1), T0(*a, h1)], hacia=T0(a[0] - d[0], a[1] - d[1]) - T0(0, 0), baldosa=2.0); cara('P', PIEDRA_C, [T0(*a, h1), T0(*b, h1), T0(*c, h1), T0(*d, h1)], hacia=ARRIBA, baldosa=2.0)
        for p, q, f in ((a, d, (0.0, 1.0)), (b, c, (s * 1.0, 0.25))):
            u = PI.cel['terraza']; x0, x1 = (i % 4) / 4, (i % 4 + 1) / 4; w = [(p, x0), (q, x1)]; w = w if de_frente_t(p, q, f)[0] == p else w[::-1]; U_ = lambda t: u[0] + (u[2] - u[0]) * t; V_ = lambda h: u[1] + (u[3] - u[1]) * h / 4.6
            cara('P', PIEL, [T0(*w[0][0], 0), T0(*w[1][0], 0), T0(*w[1][0], h1), T0(*w[0][0], h1)], uvs=[(U_(w[0][1]), u[1]), (U_(w[1][1]), u[1]), (U_(w[1][1]), V_(h1)), (U_(w[0][1]), V_(h1))], hacia=dir_t(*f))
    for L in (dentro_, fuera_[:13]): pretil([(*L[i], Y_T * i / NE_ + 0.12) for i in range(0, len(L), 3)], poste=3.2)
print('TERRAZA', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 5. EL TEATRO AMAZONAS
# ==================================================================================
MP, BP = 8.85, -6.4                                                                  # medio pórtico y el plano de la fachada
CA0, CA1, CB1 = -15.4, 16.6, -69.0                                                   # el cuerpo
def banda (grupo, a0, a1, b0, b1, h0, h1, mat=None, tapa=True): cajon(grupo, mat or BLANCO, T, a0, a1, b0, b1, h0, h1, tapa=tapa); cara(grupo, mat or BLANCO, [T(a0, b0, h0), T(a1, b0, h0), T(a1, b1, h0), T(a0, b1, h0)], hacia=ABAJO)
frente = dir_t(0, 1); alas = ((CA0, -MP), (MP, CA1))
for a0, a1 in alas: fachada('P', PIEL, PI, xz(a0, BP), xz(a1, BP), [('ala', 17.6)], 6.6, frente, y0=Y_T)
# la planta baja del pórtico: cinco arcos de frente y dos por costado
ARCOS = ['arco', 'arco2', 'arco2', 'arco2', 'arco']
fachada('P', PIEL, PI, xz(-MP, 0), xz(MP, 0), [(ARCOS, 5.2)], 3.54, frente, y0=Y_T)
for s in (-1, 1): fachada('P', PIEL, PI, xz(s * MP, 0), xz(s * MP, BP), [('arco', 5.2)], 3.2, dir_t(s, 0), y0=Y_T)
def planta_logia (h0, h1, cel, alto_c, r):
    """Un piso de la logia: el suelo con su cornisa, el fondo en sombra, las columnas pareadas y la baranda."""
    banda('EV', -MP - 0.35, MP + 0.35, BP + 0.02, 0.35, h0 - 0.42, h0)
    fachada('P', PIEL, PI, xz(-MP, BP + 0.05), xz(MP, BP + 0.05), [(cel, h1 - h0)], 3.54, frente, y0=Y_T + h0)
    for i in range(6):
        a = -MP + i * 2 * MP / 5; esquina = i in (0, 5); a = a - math.copysign(0.45, a) if esquina else a
        if esquina: banda('EV', a - 0.45, a + 0.45, -0.9, 0.0, h0, h1, tapa=False)
        for d in ((-0.45, 0.45) if not esquina else (-math.copysign(1.0, a),)):
            m4 = et(a + d, -0.45, h0); torno('EV', BLANCO, m4, [(r * 1.5, 0.0), (r * 1.5, 0.9), (r * 1.7, 0.95), (r * 1.25, 1.08), (r, 1.2), (r * 0.86, h1 - h0 - 0.75), (r * 1.1, h1 - h0 - 0.66), (r * 1.55, h1 - h0 - 0.12)], lados=8, tapas=(False, False)); cubo('EV', BLANCO, m4 @ V((0, 0, h1 - h0 - 0.06)), (r * 3.3, r * 3.3, 0.14), GT)
    for s in (-1, 1):
        for b in (-3.3, -5.9): m4 = et(s * (MP - 0.45), b, h0); torno('EV', BLANCO, m4, [(r * 1.5, 0.0), (r * 1.5, 0.95), (r, 1.2), (r * 0.86, h1 - h0 - 0.75), (r * 1.55, h1 - h0 - 0.1)], lados=8, tapas=(False, False))
    for i in range(5):
        a0 = -MP + i * 2 * MP / 5 + (0.9 if i else 1.4); a1 = -MP + (i + 1) * 2 * MP / 5 - (0.9 if i < 4 else 1.4); w = [T(a0, -0.2, h0), T(a1, -0.2, h0)]
        cara('P', PIEL, [w[0], w[1], w[1] + V((0, 0, 0.95)), w[0] + V((0, 0, 0.95))], uvs=PI.uvs('baranda', 0.0, 0.45), hacia=frente); barra('EV', BLANCO, w[0] + V((0, 0, 0.98)), w[1] + V((0, 0, 0.98)), 0.2)
    cara('EV', BLANCO, [T(-MP, BP, h1), T(MP, BP, h1), T(MP, 0, h1), T(-MP, 0, h1)], hacia=ABAJO)
planta_logia(5.6, 11.8, 'logia1', 6.2, 0.33); planta_logia(13.0, 17.3, 'logia2', 4.3, 0.27)
for h, al in ((11.8, 1.2), (17.3, 1.1)):                                             # los entablamentos
    fachada('P', PIEL, PI, xz(-MP, 0.02), xz(MP, 0.02), [('friso', al)], 3.54, frente, y0=Y_T + h)
    for s in (-1, 1): fachada('P', PIEL, PI, xz(s * MP, 0.02), xz(s * MP, BP), [('friso', al)], 3.2, dir_t(s, 0), y0=Y_T + h)
# EL FRONTÓN en curva, con sus figuras, y la bóveda de detrás.
HF, FL, NF = 18.4, 4.3, 16; RF_ = (MP ** 2 + FL ** 2) / (2 * FL); arco_f = lambda a: HF + math.sqrt(max(0.0, RF_ ** 2 - a * a)) - (RF_ - FL)
banda('EV', -MP - 0.45, MP + 0.45, BP, 0.5, HF - 0.1, HF + 0.3); A_ = [-MP + 2 * MP * i / NF for i in range(NF + 1)]; u = PI.cel['fronton']
for a0, a1 in zip(A_, A_[1:]):
    h0, h1 = arco_f(a0), arco_f(a1); uu = lambda a, h: (u[0] + (u[2] - u[0]) * (a + MP) / (2 * MP), u[1] + (u[3] - u[1]) * min(1.0, (h - HF) / 4.2))
    pts = [(a0, HF), (a1, HF), (a1, h1), (a0, h0)]; pts = [p for i, p in enumerate(pts) if i < 2 or p[1] > HF + 0.03]
    cara('P', PIEL, [T(a, 0.0, h) for a, h in pts], uvs=[uu(*p) for p in pts], hacia=frente); cara('C', CHAPA, [T(a0, 0.3, h0 + 0.2), T(a1, 0.3, h1 + 0.2), T(a1, -16.0, h1 + 0.2), T(a0, -16.0, h0 + 0.2)], hacia=ARRIBA, baldosa=4.0)
    for d, g in ((0.28, 0.5), (0.5, 0.26)): barra('EV', BLANCO, T(a0, d, h0 + 0.1 + d * 0.3), T(a1, d, h1 + 0.1 + d * 0.3), g)
torno('EV', BLANCO, et(0, 0.1, HF + FL), [(0.5, 0.0), (0.42, 0.5), (0.7, 0.8), (0.3, 1.5), (0.0, 1.9)], lados=8, tapas=(False, False))
# El cuerpo: los dos costados y la trasera, con sus cornisas de bulto.
for a, s in ((CA0, -1), (CA1, 1)): fachada('C', PIEL, PI, xz(a, BP), xz(a, CB1), [(['lado', 'lado2', 'lado'], 17.6)], 4.4, dir_t(s, 0), y0=Y_T)
fachada('C', PIEL, PI, xz(CA0, CB1), xz(CA1, CB1), [('lado', 17.6)], 4.4, dir_t(0, -1), y0=Y_T)
for h, al, v_ in ((5.1, 0.5, 0.35), (11.55, 0.4, 0.3), (16.9, 0.75, 0.7)):
    for a0, a1 in alas: banda('EV', min(a0, a1) - (v_ if a0 < 0 else 0), max(a0, a1) + (v_ if a0 > 0 else 0), BP + 0.02, BP + v_, h, h + al)
    for a, s in ((CA0, -1), (CA1, 1)): a0, a1 = sorted((a, a + s * v_)); banda('T', a0, a1, CB1, BP, h, h + al)
for a in (CA0 + 0.45, -MP - 0.5, MP + 0.5, CA1 - 0.45): banda('EV', a - 0.45, a + 0.45, BP, BP + 0.22, 0.0, 16.9, tapa=False)
for a0, a1, b0, b1 in ((CA0, CA1, CB1, BP),):                                       # la azotea con su antepecho
    cara('C', AZOTEA, [T(a0, b0, 17.7), T(a1, b0, 17.7), T(a1, b1, 17.7), T(a0, b1, 17.7)], hacia=ARRIBA, baldosa=5.0)
for x0, x1 in ((CA0 - 0.12, -MP - 0.75), (MP + 0.75, CA1 + 0.12)): banda('EV', x0, x1, BP - 0.3, BP + 0.1, 17.66, 18.7)
for a in (CA0 + 0.15, CA1 - 0.15): banda('T', a - 0.2, a + 0.2, CB1, BP - 0.34, 17.72, 18.7)
for a0, a1 in alas: [cubo('EV', BLANCO, T(a0 + (a1 - a0) * t, BP - 0.1, 19.35), (0.6, 0.6, 1.26), GT) for t in (0.14, 0.86)]
for s, a in ((-1, CA0), (1, CA1)):                                                   # los cuerpos bajos de los costados, con su terraza
    a1 = a + s * 3.8; x0, x1 = sorted((a, a1)); fachada('C', PIEL, PI, xz(a1, -20.0), xz(a1, -46.0), [('arco', 5.2)], 3.6, dir_t(s, 0), y0=Y_T)
    for b, f in ((-20.0, 1), (-46.0, -1)): fachada('C', PIEL, PI, xz(a, b), xz(a1, b), [('arco', 5.2)], 3.8, dir_t(0, f), y0=Y_T)
    banda('T', *((x0 - 0.5, x1 - 0.03) if s < 0 else (x0 + 0.03, x1 + 0.5)), -46.5, -19.5, 5.15, 5.5, tapa=False); cara('C', ADOQUIN, [T(x0 - (0.5 if s < 0 else 0), -46.5, 5.5), T(x1 + (0.5 if s > 0 else 0), -46.5, 5.5), T(x1 + (0.5 if s > 0 else 0), -19.5, 5.5), T(x0 - (0.5 if s < 0 else 0), -19.5, 5.5)], hacia=ARRIBA, baldosa=3.0); l = [(a1, -20.0), (a1, -46.0)]
    for b in np.arange(-20.0, -46.1, -5.2): cubo('T', BLANCO, T(a1, float(b), 6.1), (0.5, 0.5, 1.2), GT)
    fachada('C', PIEL, PI, xz(a1, -20.0), xz(a1, -46.0), [('baranda', 1.0)], 4.5, dir_t(s, 0), y0=Y_T + 5.5)
# Sobre la sala: el cuerpo del tambor, el tambor y LA CÚPULA. Detrás, la caja del escenario.
DA, DB, HD = 0.6, -31.0, 21.4
def cuerpo (a0, a1, b0, b1, h0, h1, techo=AZOTEA, menos=()):
    for (p, q, f) in (((a0, b1), (a1, b1), (0, 1)), ((a1, b1), (a1, b0), (1, 0)), ((a1, b0), (a0, b0), (0, -1)), ((a0, b0), (a0, b1), (-1, 0))): fachada('C', PIEL, PI, xz(*p), xz(*q), [('atico', h1 - h0)], 3.5, dir_t(*f), y0=Y_T + h0)
    cara('C', techo, [T(a0, b0, h1), T(a1, b0, h1), T(a1, b1, h1), T(a0, b1, h1)], hacia=ARRIBA, baldosa=5.0)
cuerpo(DA - 11.5, DA + 11.5, DB - 12.5, DB + 12.5, 17.7, HD); cuerpo(CA0 + 3, CA1 - 3, -67.0, -46.0, 17.7, 23.0)
dos_aguas('C', CHAPA, lambda a, b, h=0.0: T(a, b, h), CA0 + 2.4, CA1 - 2.4, -67.6, -45.4, 23.0, 3.4, muro=AZOTEA)
torno('T', BLANCO, et(DA, DB, HD), [(9.9, 0.0), (9.9, 0.5), (9.5, 0.6)], lados=32, tapas=(False, False)); torno('T', ROSA_L, et(DA, DB, HD + 0.6), [(9.45, 0.0), (9.45, 1.5)], lados=32, tapas=(False, False)); torno('T', BLANCO, et(DA, DB, HD + 2.1), [(9.5, 0.0), (10.0, 0.2), (10.0, 0.6), (9.2, 0.8)], lados=32, tapas=(False, False))
for k in range(24): an = 2 * math.pi * k / 24; cubo('T', BLANCO, et(DA, DB, HD + 1.35) @ V((9.5 * math.cos(an), 9.5 * math.sin(an), 0)), (0.34, 0.34, 1.5), GT + an)
NG, NA = 48, 14; RC, AC = 9.15, 9.4; C_ = et(DA, DB, HD + 2.9); filas = []
for i in range(NA + 1):
    t = math.radians(84) * i / NA; r, h = RC * math.cos(t), AC * math.sin(t); filas.append([C_ @ V((r * math.cos(2 * math.pi * j / NG), r * math.sin(2 * math.pi * j / NG), h)) for j in range(NG)])
c0 = C_ @ V((0, 0, 0)); malla('T', CUPULA, filas, lambda p: p - c0, u_rep=12 * (NG - 1) / NG, v_rep=1.0, cerrada_u=True)
torno('T', ORO, et(DA, DB, HD + 2.9 + AC * 0.985), [(1.3, 0.0), (1.3, 0.35), (0.95, 0.5), (0.85, 1.9), (1.15, 2.05), (0.8, 2.7), (0.3, 3.3), (0.2, 4.2), (0.0, 5.4)], lados=12, tapas=(False, False))
for s in (-1, 1):                                                                    # las banderas del rellano: la de Brasil y la de Amazonas
    q = lambda a, h: T0(s * 5.2 + a, TB1 + 1.2, Y_T + h); barra('EV', BLANCO, q(0, 0), q(0, 9.0), 0.13)
print('TEATRO', round(Y_T + HD + 2.9 + AC + 5.4, 1), 'm de alto', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 6. LA PLAZA
# ==================================================================================
# EL MONUMENTO a la Apertura de los Puertos: gradas redondas, el pedestal con las cuatro proas —una por
# continente—, el fuste con sus columnas y, arriba, la mujer con la antorcha y el Comercio a sus pies.
MX_, MZ_ = MON; qm = local(MX_, MZ_, GT); em = lambda a, b, h, g=0.0, v=(0.0, 0.0): M.Translation(qm(a, b, h)) @ M.Rotation(GT + g, 4, 'Z') @ M.Rotation(v[0], 4, 'X') @ M.Rotation(v[1], 4, 'Y')
for k, r in enumerate((4.7, 4.2, 3.7, 3.2)): torno('EV', GRANITO if k % 2 else BLANCO, em(0, 0, k * 0.24), [(r, 0.0), (r, 0.24)], lados=28, tapas=(False, True))
def dado (m, h0, h1, mat=None): cajon('P', mat or PIEDRA_M, qm, -m, m, -m, m, h0, h1)
dado(2.1, 0.96, 1.3); dado(1.85, 1.3, 3.0); dado(2.05, 3.0, 3.25, PIEDRA_C); dado(1.45, 3.25, 5.0); dado(1.65, 5.0, 5.22, PIEDRA_C); dado(0.95, 5.22, 8.6); dado(1.5, 8.6, 8.85, PIEDRA_C); dado(1.62, 8.85, 9.05, PIEDRA_C); dado(1.0, 9.05, 10.0); dado(1.2, 10.0, 10.2, PIEDRA_C)
for sa in (-1, 1):
    for sb in (-1, 1): torno('EV', BLANCO, em(sa * 1.25, sb * 1.25, 5.22), [(0.3, 0.0), (0.3, 0.25), (0.21, 0.35), (0.18, 2.9), (0.32, 3.38)], lados=8, tapas=(False, False))
for k in range(4):
    g = math.pi / 2 * k; ca, sa = math.cos(g), math.sin(g); w = lambda a, b: (a * ca + b * sa, -a * sa + b * ca)
    for a0, b0, h, r in ((0, 2.5, 1.9, (0.62, 1.15, 0.5)), (0, 3.3, 2.25, (0.3, 0.75, 0.34)), (0, 2.3, 2.5, (0.34, 0.34, 0.6)), (0, 2.35, 3.2, (0.17, 0.17, 0.2))): elipsoide('EV', BRONCE, em(*w(a0, b0), h, g), r, 2)
    cajon('EV', BRONCE, lambda a, b, h=0.0, w=w: qm(*w(a, b), h), -0.55, 0.55, 1.4, 1.52, 3.6, 4.6); barra('EV', BRONCE, qm(*w(-0.5, 1.3), 6.6), qm(*w(0.5, 1.3), 6.6), 0.16)
torno('EV', BRONCE, em(0.1, 0, 10.2), [(0.62, 0.0), (0.5, 0.5), (0.3, 1.35), (0.36, 1.75), (0.16, 2.1)], lados=10, tapas=(False, True)); elipsoide('EV', BRONCE, em(0.1, 0, 12.5), (0.2, 0.22, 0.25), 2)
barra('EV', BRONCE, qm(0.3, 0, 12.0), qm(0.72, 0.1, 12.9), 0.16); torno('EV', BRONCE, em(0.72, 0.1, 12.9), [(0.07, 0.0), (0.16, 0.35), (0.0, 0.75)], lados=7, tapas=(False, False)); barra('EV', BRONCE, qm(-0.12, 0, 12.0), qm(-0.55, 0.25, 11.4), 0.15)
for a, b, h, r in ((-0.62, 0.3, 10.65, (0.34, 0.42, 0.4)), (-0.68, 0.34, 11.2, (0.26, 0.22, 0.36)), (-0.7, 0.36, 11.66, (0.16, 0.17, 0.19)), (-0.45, 0.75, 10.5, (0.16, 0.42, 0.16)), (-0.85, 0.7, 10.5, (0.15, 0.4, 0.15)), (0.55, -0.2, 10.5, (0.3, 0.5, 0.25))): elipsoide('EV', BRONCE, em(a, b, h), r, 2)
def farola (x, z, grupo='EV', gl='EP'):
    """La farola de hierro de la plaza: basa, fuste torneado y cinco globos."""
    torno(grupo, HIERRO, en(x, z), [(0.34, 0.0), (0.3, 0.3), (0.2, 0.5), (0.18, 0.9), (0.11, 1.1), (0.08, 3.6), (0.12, 3.7), (0.06, 4.0), (0.06, 4.6)], lados=8, tapas=(False, False)); elipsoide(gl, FAROL, en(x, z, 4.82), (0.25, 0.25, 0.28), 2)
    for k in range(4):
        an = math.pi / 2 * k + 0.5; c, s = math.cos(an), math.sin(an); barra(grupo, HIERRO, P(x, z, 3.75), P(x + 0.6 * c, z + 0.6 * s, 3.9), 0.06); barra(grupo, HIERRO, P(x + 0.6 * c, z + 0.6 * s, 3.9), P(x + 0.6 * c, z + 0.6 * s, 4.1), 0.05); elipsoide(gl, FAROL, en(x + 0.6 * c, z + 0.6 * s, 4.28), (0.2, 0.2, 0.22), 2)
for x, z in ((9.5, 4.0), (-9.5, 3.0), (-9.3, -31.5), (9.9, -14.5), (10.2, -40.0), (10.6, -56.5), (-10.4, -61.0)): farola(x, z)
for x, z in ((-26.0, -12.0), (-38.0, -30.0), (-30.0, 3.0), (-52.0, -8.0), (24.0, -12.0), (26.0, 8.0)): farola(x, z, 'T', 'CP')
# EL KIOSCO DEL TACACÁ, azul y redondo, con sus mesas: el de la plaza.
KX, KZ_ = 13.3, -26.0; m_k = en(KX, KZ_)
torno('EV', AZUL, m_k, [(1.7, 0.0), (1.7, 1.05), (1.85, 1.1), (1.85, 1.2)], lados=12, tapas=(False, True)); torno('EV', BLANCO, m_k, [(1.72, 0.82), (1.72, 0.95)], lados=12, tapas=(False, False)); torno('EV', MADERA, m_k, [(1.1, 1.2), (1.1, 2.5)], lados=12, tapas=(False, False))
for k in range(6): an = math.pi / 3 * k + 0.3; barra('EV', BLANCO, P(KX + 1.6 * math.cos(an), KZ_ + 1.6 * math.sin(an), 1.2), P(KX + 1.6 * math.cos(an), KZ_ + 1.6 * math.sin(an), 2.5), 0.1)
torno('EV', AZUL, m_k, [(2.3, 2.5), (2.35, 2.85), (1.5, 3.5), (0.5, 3.95), (0.3, 4.3), (0.0, 4.9)], lados=12, tapas=(True, False)); rotulo('EP', FAROL, 'TACACÁ', en(KX - 1.0, KZ_ + 2.06, 2.52, -0.42), 0.34, ancho=1.9, grueso=0.04)
for k in range(5): torno('EV', MADERA, en(KX - 0.9 + k * 0.45, KZ_ + 1.45 - 0.1 * (k - 2) ** 2, 1.2), [(0.1, 0.0), (0.16, 0.12), (0.14, 0.14)], lados=7, tapas=(False, True))
LONA = [material('tela-blanca', color=(0.80, 0.76, 0.66), rug=0.9), material('tela-azul', color=(0.06, 0.26, 0.42), rug=0.9), material('tela-amarilla', color=(0.80, 0.50, 0.06), rug=0.9)]
for x, z, c, t in ((11.6, -21.8, (0, 0), 0), (14.6, -19.9, (0, 0), 2), (11.9, -33.6, (1.35, 0.4), 1)): sombrilla('EV', x, z, 0.5 if c[0] > 1 else 0.0, LONA[t], c, LONA[0] if t else LONA[1], r=1.5, alto=2.5); mesa('EV', x, z, 0.0, 3, BLANCO, caida=c[0] > 1)
# Los árboles de la plaza, donde están (los que caen en el campo, a su orilla).
for x, z in [tuple(a) for a in DATOS['arboles']]:
    if not (-95 < x < 60 and -70 < z < 30): continue
    if abs(x) < 11.4: x = math.copysign(11.6, x if abs(x) > 3 else 1)
    if math.hypot(x - BASE[0], z - BASE[1]) < 7.0 or math.hypot(x - MX_, z - MZ_) < 6.8 or math.hypot(x - KX, z - KZ_) < 4.2: continue
    if 15.0 < x < 24 and z < -40: continue
    copudo('EV' if abs(x) < 22 else 'T', x, z, 0.0, 0.84 if abs(x) < 22 else 1.05, 2 if abs(x) < 30 else 1, OITI, alto=3.2)
for a, b in ((-12.4, 10.9), (13.2, 10.6), (-19.5, 11.0), (18.2, 11.4)): x, z = xz(a, b); palma_rica('EV', x, z, 0.0, 8.5 + (a % 3) * 0.6, 0.5 * a, 0.35, 13)                       # al pie de la terraza
for x, z, g in ((-10.3, -9.6, 0.0), (-10.3, -5.4, 0.0), (10.4, -8.2, math.pi), (10.4, -3.4, math.pi), (-10.6, -34.6, 0.3)): banco('EV', x, z, g, 0.0, MADERA)
# Lo que ha dejado la guerra: coches, sacos, el carrito de los helados y un tuk-tuk volcado.
TAXI = material('chapa-taxi', color=(0.78, 0.74, 0.66), rug=0.35); AMAR = material('chapa-amar', color=(0.78, 0.46, 0.03), rug=0.4)
autos.auto('EV', -24.0, -51.0, 1.72, 0.0, 'utilitario', chapa=TAXI); autos.auto('EV', 12.6, -49.6, 1.3, 0.0, 'berlina', quemado=True); autos.auto('EV', -33.0, -54.2, 1.72, 0.0, 'todoterreno', chapa=AZUL); autos.auto('EV', 24.5, -64.0, 0.15, 2.2, 'furgoneta', chapa=BLANCO)
for a, b, g in ((-20.0, 3.4, 0.0), (-16.6, 3.0, 0.1), (13.0, 3.6, 0.05)): x, z = xz(a, b); autos.auto('EV', x, z, GT + g, Y_T, 'utilitario', chapa=TAXI if a > 0 else AMAR)
q = local(-10.9, -14.2, 0.5); cajon('EV', BLANCO, q, -0.6, 0.6, -0.4, 0.4, 0.4, 1.2); cajon('EV', AMAR, q, -0.62, 0.62, -0.42, 0.42, 0.95, 1.08, tapa=False); sombrilla('EV', -10.9, -14.2, 0.3, LONA[2], (0, 0), LONA[0], r=0.9, alto=2.0)
for s in (-1, 1): torno('EV', HIERRO, M.Translation(q(0, s * 0.45, 0.3)) @ M.Rotation(0.5, 4, 'Z') @ M.Rotation(math.pi / 2, 4, 'X'), [(0.3, -0.03), (0.3, 0.03)], lados=10)
for x, z, g, n in ((-9.4, 1.0, 0.12, 4), (9.8, 1.2, -0.2, 4), (10.3, -45.6, 0.9, 3)): sacos('EV', x, z, g, 0.0, n, 3)
for x, z, n in ((14.8, -29.4, 4), (10.8, -52.6, 3), (-10.8, -56.4, 4)): cajas('EV', x, z, 0.0, n, MADERA)
bidon('EV', 11.2, -55.0); escombro('EV', [PIEDRA_C, PIEDRA_C], 11.8, -61.2, 1.5, 12); escombro('EV', [PIEDRA_C, PIEDRA_C], -11.0, -37.6, 0.9, 7)
# El ruedo de la base alien, y lo que echa por el suelo.
torno('EV', PIEDRA_C, en(BASE[0], BASE[1]), [(5.2, -0.1), (5.2, 0.3), (4.8, 0.3), (4.8, 0.05)], lados=28, u_rep=10, v_m=1.5, tapas=(False, False))
for i in range(28):
    a0, a1 = [2 * math.pi * (i + d) / 28 for d in (0, 1)]; cara('EP', VERDE, [P(BASE[0] + r * math.cos(a_), BASE[1] + r * math.sin(a_), 0.08) for r, a_ in ((4.5, a0), (4.5, a1), (4.3, a1), (4.3, a0))], hacia=ARRIBA)
RNG = random.Random(9)
for k in range(11):
    an = k * 0.571; x, z = BASE[0] + 5.2 * math.cos(an), BASE[1] + 5.2 * math.sin(an); n = RNG.randint(4, 9)
    for j in range(n):
        an += RNG.uniform(-0.5, 0.5); x2, z2 = x + 0.8 * math.cos(an), z + 0.8 * math.sin(an)
        if abs(x2) < 7.6 or math.hypot(x2 - BASE[0], z2 - BASE[1]) < 5.0: break
        barra('EV', RESINA, P(x, z, 0.03), P(x2, z2, 0.03), 0.28 * (1 - j / (n + 1))); x, z = x2, z2
comprobar_paso(('EP', 'P', 'EV', 'GP'))
print('PLAZA', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 7. LA CIUDAD, EL RÍO Y LA SELVA
# ==================================================================================
n_ed = [0, 0]
def tapa (grupo, mat, p, y, baldosa=6.0):
    for t in tessellate_polygon([[P(*q) for q in p]]):
        pts = [P(*p[i], y) for i in t]
        if (pts[1] - pts[0]).cross(pts[2] - pts[0]).length > 0.05: cara(grupo, mat, pts, hacia=ARRIBA, baldosa=baldosa)
for e in DATOS['edificios']:
    p = [tuple(q) for q in e['p']]; p = p[:-1] if p[0] == p[-1] else p
    if len(p) < 3 or e.get('q') in ('teatro', 'monumento', 'iglesia'): continue
    x0, x1, z0, z1 = caja_de(p); cx, cz = (x0 + x1) / 2, (z0 + z1) / 2; d = math.hypot(cx, cz + 50.0); an = math.degrees(math.atan2(cx, 90.0 - cz))
    if cz > 20 or not -44 < an < 44 or e['a'] < (45 if d < 260 else 90 if d < 600 else 170): continue
    if e.get('q') == 'justicia':
        for a, b, f in lados_de(p): fachada('C', PIEL, PI, a, b, [('justicia', 12.0)], 4.0, f)
        cubierta('C', TEJA[0], p, 12.0, e['a'], alero=0.5, pend=0.4); continue
    if d < 190:                                                                       # las del Largo: de colores, con su antepecho
        i = n_ed[0] % 6; n_ed[0] += 1; dos = e['a'] > 210 or random.random() < 0.4; niv = [(f'bajo{i}', 4.6)] + ([(f'alto{i}', 4.2)] if dos else []) + [(f'peto{i % 2}', 1.1)]; y1 = 4.6 + 4.2 * dos
        for a, b, f in lados_de(p): fachada('C', PIEL, PI, a, b, niv, 3.3, f)
        q = corrida(p, 0.35)
        if all(dentro_de(p, *k) for k in q) and len(p) < 7: cubierta('C', TEJA[i % 2], q, y1 - 0.1, e['a'], alero=0.0, pend=0.34)
        else: tapa('C', CHAPA, p, y1 + 0.3)
        continue
    alta = d > 470 and e['a'] > 260 and random.random() < 0.07; h = (e.get('n') or 0) * 3.2 or (random.uniform(30, 62) if alta else random.choice((4.4, 4.4, 7.4, 7.4, 10.4))); n_ed[1] += 1
    muros('C' if d < 230 else 'T', random.choice(TORRES) if h > 24 else random.choice(FACHADAS), p, 0.0, h, vano=3.3, planta=3.2)
    if h < 12 and len(p) < 6 and random.random() < 0.72: cubierta('T', random.choice((*TEJA, CHAPA)), p, h, e['a'], alero=0.5, pend=0.36)
    else: tapa('T', AZOTEA, p, h)
print('EDIFICIOS', n_ed)
# La iglesia de SÃO SEBASTIÃO: nave, frente con rosetón y la única torre (la otra se fue al fondo del mar, dicen).
GI = GT + math.pi / 2 + 0.02; qi = local(39.9, -22.5, GI)                             # a: a lo ancho del frente · b: hacia la plaza
de_i = lambda a, b: (qi(a, b) - qi(0, 0)).normalized(); xi = lambda a, b: (qi(a, b).x, -qi(a, b).y)
FI = -1 if qi(0, 1).x > qi(0, 0).x else 1
fachada('C', PIEL, PI, xi(-5.8, 0), xi(5.8, 0), [('ig-frente', 15.0)], 11.6, de_i(0, FI))
for s in (-1, 1): fachada('C', PIEL, PI, xi(s * 5.8, 0), xi(s * 5.8, -FI * 33.0), [('ig-lado', 12.0)], 4.6, de_i(s, 0))
b0, b1 = sorted((0.0, -FI * 33.0)); dos_aguas('C', TEJA[0], qi, -6.2, 6.2, b0, b1, 12.0, 4.2, muro=PIEDRA_C)
cara('T', BLANCO, [qi(-6.0, FI * 0.1, 15.0), qi(6.0, FI * 0.1, 15.0), qi(0.0, FI * 0.1, 18.6)], hacia=de_i(0, FI)); cara('T', BLANCO, [qi(-6.0, -FI * 0.3, 15.0), qi(6.0, -FI * 0.3, 15.0), qi(0.0, -FI * 0.3, 18.6)], hacia=de_i(0, -FI))
for (p, q_, f) in (((-8.6, 0.6), (-3.6, 0.6), (0, 1)), ((-3.6, 0.6), (-3.6, -4.4), (1, 0)), ((-3.6, -4.4), (-8.6, -4.4), (0, -1)), ((-8.6, -4.4), (-8.6, 0.6), (-1, 0))): fachada('C', PIEL, PI, xi(p[0], p[1] * FI), xi(q_[0], q_[1] * FI), [('ig-torre', 7.0)] * 3, 5.0, de_i(f[0], f[1] * FI))
torno('T', GRANITO, M.Translation(qi(-6.1, -1.9 * FI, 21.0)) @ M.Rotation(GI + math.pi / 4, 4, 'Z'), [(3.5, 0.0), (1.9, 2.6), (1.5, 3.4), (0.0, 15.0)], lados=4, tapas=(False, False)); barra('T', HIERRO, qi(-6.1, -1.9 * FI, 35.5), qi(-6.1, -1.9 * FI, 38.0), 0.16); barra('T', HIERRO, qi(-6.7, -1.9 * FI, 37.2), qi(-5.5, -1.9 * FI, 37.2), 0.16)
# Árboles por los patios y las calles; palmeras imperiales; más allá, la selva entre las casas.
for _ in range(620):
    x, z = random.uniform(-420, 420), random.uniform(-900, 0); d = math.hypot(x, z + 50)
    if d < 75 or abs(math.degrees(math.atan2(x, 90 - z))) > 40 or (-32 < ab(x, z)[0] < 34 and -84 < ab(x, z)[1] < 60): continue
    if vn(x / 60.0, z / 60.0) < 0.42: continue
    if d < 230: copudo('T', x, z, 0.0, random.uniform(0.9, 1.4), 1, SELVA)
    else: copa('T', random.choice(SELVA), x, z, random.uniform(4.0, 7.0), random.uniform(4.0, 7.5), random.uniform(3.4, 5.5), sub=1)
for x in (-60.0, -47.0, -34.0, 44.0, 57.0): palmera('T', TRONCO, SELVA, x, -168.0 + x * 0.14, alto=13.0)
for k, (x, z) in enumerate(((-63.0, -74.0), (-61.0, -88.0), (-58.0, -108.0), (-54.0, -130.0), (41.0, -72.0), (44.0, -96.0), (47.0, -118.0))): autos.sencillo('T', x, z, 0.16)
@vivo('flota')
def gaiola (x, z, g, L=13.0):
    """El barco de línea del Amazonas: casco bajo, dos cubiertas blancas abiertas y la gente en hamacas."""
    q = local(x, z, g, AGUA_Y); casco = [(-L, 0.0), (-L * 0.82, 2.6), (L * 0.9, 2.9), (L, 2.4), (L, -2.4), (L * 0.9, -2.9), (-L * 0.82, -2.6)]
    for a, b in zip(casco, casco[1:] + casco[:1]): cara('T', AZUL, [q(*a, -0.4), q(*b, -0.4), q(*b, 1.5), q(*a, 1.5)], hacia=q((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) - q(0, 0))
    for h in (1.5, 4.1, 6.7): cajon('T', BLANCO, q, -L * 0.84, L * 0.97, -2.9, 2.9, h, h + 0.25)
    for h in (1.75, 4.35): cajon('T', LUNA, q, -L * 0.5, L * 0.9, -2.0, 2.0, h, h + 2.3, tapa=False); cajon('T', BLANCO, q, -L * 0.74, -L * 0.5, -2.2, 2.2, h, h + 2.4); cajon('T', BLANCO, q, -L * 0.8, L * 0.95, 2.8, 2.9, h, h + 0.9); cajon('T', BLANCO, q, -L * 0.8, L * 0.95, -2.9, -2.8, h, h + 0.9)
RB_ = random.Random(4)
for k in range(13): x = -640.0 + k * 58.0; z = float(np.interp(x, [-906, -680, -473, -356, -142, 42, 94], [-459, -613, -980, -910, -1065, -1071, -1273])) - 46.0 - RB_.uniform(0, 120); gaiola(x, z, RB_.uniform(-0.5, 0.5) + (math.pi if k % 3 else 0), RB_.uniform(11, 20))
# La otra orilla: la selva, una raya baja hasta donde alcanza la vista, y las islas.
RM = random.Random(8); filo = lambda a, b, n, h0, h1: [(a + (b - a) * i / (n - 1), 0.0 if i in (0, n - 1) else RM.uniform(h0, h1)) for i in range(n)]
cordillera('T', [LEJOS, LEJOS], filo(-3000, 3000, 200, 27, 34), 0.0, -3120.0, 90.0, AGUA_Y - 1.0, nx=220, nz=3, giro=0.0, espolon=0.2)
cordillera('T', [LEJOS, LEJOS], filo(-700, 700, 60, 17, 24), -1250.0, -2300.0, 80.0, AGUA_Y - 1.0, nx=60, nz=3, giro=0.22, espolon=0.2)
def boveda (radio, na=64, ne=12):
    """La cúpula del cielo con la imagen en espejo a un lado y a otro del eje: el doble de fina delante, y sin costura."""
    p = lambda i, j: (lambda az, el: P(radio * math.cos(el) * math.sin(az), -80.0 - radio * math.cos(el) * math.cos(az), radio * math.sin(el)))(2 * math.pi * i / na, math.radians(-4 + 94 * j / ne))
    u = lambda i: 1 - abs(1 - ((i / na + 0.25) % 1.0) * 2); w = lambda j: max(0.0, (-4 + 94 * j / ne) / 90)
    for i in range(na):
        for j in range(ne): cara('CP', CIELO, [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)], uvs=[(u(i), w(j)), (u(i + 1), w(j)), (u(i + 1), w(j + 1)), (u(i), w(j + 1))])
boveda(3300.0)
print('CIUDAD', round(time.time() - H.E.t0, 1), 's')

# ==================================================================================
# 8. HORNEAR Y EXPORTAR
# ==================================================================================
terminar(
    grupos={
        'P': ('luzS-pista', 'atlas', 'luzS'),
        'GP': ('luzG-plaza', 'planta', 'luzG'),
        'EV': ('vert-cerca', 'vert', None),
        'EP': ('planoE', 'plano', None),
        'C': ('luzC', 'atlas', 'luzC'),
        'G': ('luzG', 'planta', 'luzG'),
        'T': ('vertT', 'vert', None),
        'CP': ('planoC', 'plano', None),
    },
    exportes=[('lugar-manaos', ['P', 'GP', 'EV', 'EP']), ('lugar-manaos-ciudad', ['C', 'G', 'T', 'CP'])],
    # El último sol por debajo de la tormenta: dorado y largo, y un cielo gris que alumbra bastante.
    sol_hacia=SOL, sol_color=(1.0, 0.76, 0.5), sol_fuerza=5.0, sol_ancho=4.0, cielo_fuerza=0.24, cielo_altura=22, cielo_giro=200,
    escala=0.95, satura=1.0, no_alumbran=('CP',), suaves=('monte-selva', 'cupula-amazonas', 'bronce', 'brillo-farol', 'oro'), fundir=True)
