# Piezas para que un mapa tenga VIDA y no salga a regla (14/12/2026).
#
# Nacieron en lugar_tarragona.py (Isidro: «muy básico, muy recto, sin vida; la
# vegetación y el entorno parece totalmente recto») y, como le gustó («los mapas me
# gustan más así, detallados»), pasan aquí para los demás. Se usan encima de
# horneado.py:
#
#     from horneado import *
#     import horneado as H
#     from vida import *          # después de horneado
#
#   · `vn`, `fbm`: ruido suave por metros, para alturas, anchos y corros;
#   · `Linea`: una línea curva (la costa, una calle, un río) con `C(s, o)`, metros a
#     lo largo y metros hacia el lado, y `cinta`, una tira que la sigue;
#   · `palma_rica`, `pino_rico`, `copudo`, `mata`, `barron`, `agave`, `roca`, `fleco`;
#   · `Playa`: arena con relieve, mar que se aclara hacia la orilla y la rompiente que
#     anima el juego (`hacerRompiente` en world.js);
#   · `Huellas`: lo que se pinta en una textura de suelo: pisadas, rodadas, manchas;
#   · cosas de la calle: `farol`, `banco`, `maceta`, `cajas`, `bidon`, `puesto`…
#
# Los materiales se crean la primera vez que se usan (`mt`), así un mapa solo carga lo
# que pone. OJO: los colores lisos van en LINEAL.

import math, random
import numpy as np
import bmesh
from horneado import *
import horneado as H
import autos

H.HOJA_POR_CARA = True
H.BALDOSA_HOJA = 3.4

# ==================================================================================
# 0. RUIDO Y LÍNEAS
# ==================================================================================
_tabla = np.random.default_rng(77).random((256, 256))
def vn (x, z):
    """Ruido de valores, de 0 a 1. Azar propio: no gasta `random`."""
    ix, iz = math.floor(x), math.floor(z)
    fx, fz = x - ix, z - iz
    fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    q = lambda a, b: float(_tabla[a & 255, b & 255])
    return (q(ix, iz) * (1 - fx) + q(ix + 1, iz) * fx) * (1 - fz) + (q(ix, iz + 1) * (1 - fx) + q(ix + 1, iz + 1) * fx) * fz
def fbm (x, z, k=3):
    v, a, t = 0.0, 0.5, 0.0
    for i in range(k):
        v += a * vn(x + 17.3 * i, z - 9.1 * i); t += a
        x, z, a = x * 2.03, z * 2.03, a * 0.5
    return v / t
def vn_np (x, z):
    """Lo mismo que `vn`, para matrices enteras (texturas)."""
    ix, iz = np.floor(x).astype(np.int64), np.floor(z).astype(np.int64)
    fx, fz = x - ix, z - iz
    fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    q = lambda a, b: _tabla[a & 255, b & 255]
    return ((q(ix, iz) * (1 - fx) + q(ix + 1, iz) * fx) * (1 - fz) + (q(ix, iz + 1) * (1 - fx) + q(ix + 1, iz + 1) * fx) * fz).astype(np.float32)

class Linea:
    """Una curva suave por puntos (x, z). `s` = 0 en el punto de z = 0 (o el más cercano) y
    crece hacia el último punto; `o` positivo queda a la DERECHA según se avanza."""
    def __init__ (self, puntos):
        g = [np.array(p, float) for p in puntos]
        g = [2 * g[0] - g[1]] + g + [2 * g[-1] - g[-2]]
        pts = []
        for i in range(1, len(g) - 2):
            a, b, c, d = g[i - 1:i + 3]
            for t in np.linspace(0, 1, 40, endpoint=False):
                pts.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
        pts.append(g[-2])
        self.p = np.array(pts)
        acc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(self.p, axis=0).T))])
        self.s = acc - acc[int(np.argmin(np.abs(self.p[:, 1])))]
        self.s0, self.s1 = float(self.s[0]), float(self.s[-1])
    def C (self, s, o=0.0):
        # Cuanto más lejos de la línea, más suave la dirección, o las filas se cruzan.
        L, p = self.s, self.p
        x, z = np.interp(s, L, p[:, 0]), np.interp(s, L, p[:, 1])
        e = 1.5 + min(110.0, max(0.0, abs(o) - 8.0) * 0.8)
        a, b = max(self.s0, s - e), min(self.s1, s + e)
        tx, tz = np.interp(b, L, p[:, 0]) - np.interp(a, L, p[:, 0]), np.interp(b, L, p[:, 1]) - np.interp(a, L, p[:, 1])
        n = math.hypot(tx, tz) or 1.0
        return float(x - tz / n * o), float(z + tx / n * o)
    def rumbo (self, s):
        (ax, az), (bx, bz) = self.C(s - 1), self.C(s + 1)
        return math.atan2(-(bz - az), bx - ax) - math.pi / 2
    def so (self, x, z):
        """Al revés: a qué `s` y `o` está un punto."""
        ab = np.diff(self.p, axis=0)
        ap = np.array((x, z)) - self.p[:-1]
        t = np.clip((ap * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-9), 0, 1)
        d = ap - ab * t[:, None]
        k = int(np.argmin((d * d).sum(1)))
        dist = math.hypot(*d[k])
        lado = -1 if (ab[k][0] * ap[k][1] - ab[k][1] * ap[k][0]) < 0 else 1
        return float(self.s[k] + (self.s[k + 1] - self.s[k]) * t[k]), dist * lado
    def hacia (self, s, lado=-1):
        """La dirección de través en el punto s (lado -1: hacia `o` negativo)."""
        (ax, az), (bx, bz) = self.C(s, 0), self.C(s, lado)
        return V((bx - ax, -(bz - az), 0))
    def en (self, s, o, y=0.0, giro=0.0):
        x, z = self.C(s, o)
        return en(x, z, y, self.rumbo(s) + giro)
    def cinta (self, grupo, mat, ss, o0, y0, o1, y1, uv=None, hacia=ARRIBA, baldosa=2.5):
        """Una tira entre dos líneas; `o` e `y` pueden ser funciones de s.
        uv: (u en la primera, u en la segunda, metros por vuelta a lo largo)."""
        f = lambda q, s: q(s) if callable(q) else q
        antes = None
        for s in ss:
            s = float(s)
            fila = [P(*self.C(s, f(o0, s)), f(y0, s)), P(*self.C(s, f(o1, s)), f(y1, s))]
            if antes:
                uvs = None
                if uv:
                    ua, ub, vm = uv
                    uvs = [(ua, antes[1] / vm), (ub, antes[1] / vm), (ub, s / vm), (ua, s / vm)]
                cara(grupo, mat, [antes[0][0], antes[0][1], fila[1], fila[0]], uvs=uvs, hacia=hacia(s) if callable(hacia) else hacia, baldosa=None if uv else baldosa)
            antes = (fila, s)

def suave (grupo, mat):
    """Luz redonda en vez de a facetas (arena, laderas)."""
    for f in lote(grupo, mat)[0].faces:
        f.smooth = True

# ==================================================================================
# 1. MATERIALES, A MEDIDA QUE HACEN FALTA
# ==================================================================================
_LISOS = {
    'tronco': (0.17, 0.11, 0.07), 'tronco-palmera': (0.27, 0.19, 0.12), 'palmaseca': (0.32, 0.21, 0.1),
    'palma-0': (0.07, 0.17, 0.04), 'palma-1': (0.1, 0.2, 0.05), 'palma-2': (0.14, 0.22, 0.07),
    'pino-0': (0.05, 0.13, 0.035), 'pino-1': (0.08, 0.17, 0.045), 'pino-2': (0.11, 0.19, 0.06),
    'arbol-0': (0.07, 0.16, 0.035), 'arbol-1': (0.11, 0.2, 0.045), 'arbol-2': (0.15, 0.23, 0.06),
    'mata-0': (0.09, 0.17, 0.04), 'mata-1': (0.17, 0.21, 0.07), 'mata-2': (0.13, 0.19, 0.08), 'mata-3': (0.06, 0.13, 0.04),
    'mata-flor-0': (0.55, 0.05, 0.25), 'mata-flor-1': (0.68, 0.2, 0.28), 'mata-flor-2': (0.75, 0.42, 0.05), 'mata-flor-3': (0.78, 0.74, 0.68),
    'agave': (0.16, 0.26, 0.2), 'v-hierro': (0.06, 0.065, 0.07), 'v-blanco': (0.82, 0.81, 0.77), 'v-madera': (0.22, 0.13, 0.07),
    'v-oro': (0.8, 0.45, 0.08), 'v-hueco': (0.03, 0.025, 0.02), 'v-quemado': (0.018, 0.016, 0.015), 'v-barro': (0.42, 0.16, 0.08), 'v-gris': (0.34, 0.34, 0.34),
    'v-tela-0': (0.74, 0.22, 0.04), 'v-tela-1': (0.03, 0.24, 0.42), 'v-tela-2': (0.78, 0.72, 0.56), 'v-tela-3': (0.72, 0.5, 0.06), 'v-tela-4': (0.06, 0.36, 0.3), 'v-tela-5': (0.5, 0.05, 0.05),
}
def mt (nombre):
    """El material liso de ese nombre, creado la primera vez que se pide."""
    if nombre not in H.mats:
        if nombre == 'barron':
            mecer(material('barron', color=(0.36, 0.36, 0.15), rug=1.0), 0.28)
        else:
            material(nombre, color=_LISOS[nombre], rug=1.0)
    return H.mats[nombre]
def uno (raiz, n):
    return mt(f'{raiz}-{random.randrange(n)}')
TELA = lambda: uno('v-tela', 6)

# ==================================================================================
# 2. PLANTAS Y PIEDRAS
# ==================================================================================
_bola = []
def roca (grupo, mat, x, z, y, r, chato=0.7, baldosa=2.4):
    """Un bloque de piedra: una bola de veinte caras, rota a golpes."""
    if not _bola:
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        bm.verts.ensure_lookup_table()
        _bola.extend(([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])); bm.free()
    g = M.Rotation(random.uniform(0, 6.28), 3, 'Z')
    e = V((random.uniform(0.8, 1.25), random.uniform(0.75, 1.1), chato * random.uniform(0.8, 1.15))) * r
    c = P(x, z, y)
    vs = []
    for v in _bola[0]:
        k = random.uniform(0.82, 1.14)
        vs.append(c + g @ V((v.x * e.x * k, v.y * e.y * k, v.z * e.z * k)))
    for f in _bola[1]:
        pts = [vs[i] for i in f]
        cara(grupo, mat, pts, hacia=sum(pts, V((0, 0, 0))) / 3 - c, baldosa=baldosa)

def fleco (grupo, mat, x, z, y, rx, ry, n, largo=0.42):
    """Puntas de rama que asoman de una copa: rompen el contorno de bola."""
    c = P(x, z, y)
    for _ in range(n):
        a1, a2 = random.random() * 6.283, math.asin(random.uniform(-0.35, 1.0))
        d = V((math.cos(a1) * math.cos(a2), math.sin(a1) * math.cos(a2), math.sin(a2)))
        p = c + V((d.x * rx, d.y * rx, d.z * ry)) * 0.93
        l = V((-d.y, d.x, 0)); l = (l.normalized() if l.length > 0.01 else V((1, 0, 0))) * largo * random.uniform(0.35, 0.6)
        u = (d + V((random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5), 0.25))).normalized() * largo * random.uniform(0.7, 1.3)
        cara(grupo, mat, [p - l, p + l, p + u + l * 0.3, p + u - l * 0.3], hacia=d + V((0, 0, 0.6)))
def follaje_suelto (grupo, mat, x, z, y, rx, ry, fino=2, n=12, largo=0.42, baila=0.13):
    copa(grupo, mat, x, z, y, rx, ry, sub=fino, baila=baila)
    fleco(grupo, mat, x, z, y, rx, ry, n if fino > 1 else max(3, n // 3), largo)

def palma_rica (grupo, x, z, y, alto, hacia=0.0, curva=0.8, hojas=15, cocos=0, largo=2.9):
    """Una palmera: el tronco que se ensancha en el pie y se tuerce, la falda de hojas secas
    y la corona de hojas con sus flecos. Con `cocos`, un cocotero."""
    dx, dz = math.cos(hacia) * curva, math.sin(hacia) * curva
    pts = [P(x + dx * t ** 1.7, z + dz * t ** 1.7, y + alto * t) for t in (0, 0.12, 0.4, 0.7, 1.0)]
    for a_, b, g0 in zip(pts, pts[1:], (0.62, 0.44, 0.38, 0.34) if not cocos else (0.5, 0.34, 0.28, 0.24)):
        barra(grupo, mt('tronco-palmera'), a_, b, g0)
    cima = pts[-1]
    g0 = random.random() * 6.28
    def hoja (an, largo, sube, cae, ancho, mat, n=7 if hojas > 10 else 5):
        d = V((math.cos(an), math.sin(an), 0)); lado = V((-d.y, d.x, 0))
        p = [cima + d * largo * t + V((0, 0, sube * math.sin(math.pi * min(1, t * 1.15)) - cae * t * t)) for t in (i / n for i in range(n + 1))]
        for i in range(n):
            w = ancho * math.sin(math.pi * (0.16 + 0.78 * (i + 0.6) / n))
            for q in (-1, 1):
                punta = p[i + 1] + lado * q * w + d * 0.12 * largo - V((0, 0, 0.34 * w))
                cara(grupo, mat, [p[i], p[i + 1], punta], hacia=ARRIBA)
    for i in range(hojas):
        hoja(g0 + i * 2.4, largo * random.uniform(0.86, 1.14), random.choice((0.9, 0.5, 0.15)), random.uniform(1.0, 1.9) * largo / 2.9, 0.62, uno('palma', 3))
    for i in range(5 if not cocos else 2):
        hoja(g0 + i * 1.3, 1.3, -0.1, 1.9, 0.4, mt('palmaseca'), 2)
    for k in range(cocos):
        elipsoide(grupo, mt('v-madera'), M.Translation(cima + V((0.27 * math.cos(k * 1.7), 0.27 * math.sin(k * 1.7), -0.28))), (0.17, 0.17, 0.2))

def pino_rico (grupo, x, z, y, tam=1.0, fino=2, mats_=None):
    """El pino piñonero: tronco torcido, brazos y la copa en nubes achatadas."""
    alto = random.uniform(5.2, 7.6) * tam
    an, cae = random.random() * 6.28, random.uniform(0.3, 1.6) * tam
    codo = P(x + math.cos(an) * cae * 0.35, z + math.sin(an) * cae * 0.35, y + alto * 0.5)
    cx, cz = x + math.cos(an) * cae, z + math.sin(an) * cae
    barra(grupo, mt('tronco'), P(x, z, y - 0.6), codo, 0.42 * tam)
    barra(grupo, mt('tronco'), codo, P(cx, cz, y + alto), 0.32 * tam)
    for k in range(random.randint(4, 6)):
        a2, d = random.random() * 6.28, (0.4 if k == 0 else random.uniform(1.2, 2.6)) * tam
        px, pz, py = cx + d * math.cos(a2), cz + d * math.sin(a2), y + alto + random.uniform(-0.5, 0.9) * tam
        if k and fino > 1:
            barra(grupo, mt('tronco'), codo.lerp(P(cx, cz, y + alto), 0.5), P(px, pz, py), 0.16 * tam)
        r = random.uniform(1.5, 2.5) * tam
        follaje_suelto(grupo, random.choice(mats_) if mats_ else uno('pino', 3), px, pz, py + 0.3 * tam, r, r * random.uniform(0.36, 0.5), fino, 16, 0.5 * tam, 0.12)

def copudo (grupo, x, z, y, tam=1.0, fino=2, mats_=None, alto=None, ancho=1.0):
    """Árbol de hoja ancha (plátano, ficus, mango, castaño): tronco con sus brazos y una copa
    de seis a ocho masas desiguales. `mats_`: los verdes (o el morado de una jacaranda)."""
    alto = (alto or random.uniform(2.8, 4.2)) * tam
    an = random.random() * 6.28
    cruz = P(x + math.cos(an) * 0.3 * tam, z + math.sin(an) * 0.3 * tam, y + alto)
    barra(grupo, mt('tronco'), P(x, z, y - 0.3), cruz, 0.46 * tam)
    n = random.randint(6, 8) if fino > 1 else 4
    for k in range(n):
        a2, d = k * 2.4 + random.uniform(-0.4, 0.4), (0.2 if k == 0 else random.uniform(0.9, 2.1)) * tam * ancho
        px, pz, py = x + d * math.cos(a2), z + d * math.sin(a2), y + alto + (random.uniform(1.9, 2.7) if k == 0 else random.uniform(0.7, 2.2)) * tam
        if k and fino > 1:
            barra(grupo, mt('tronco'), cruz, P(px, pz, py - 0.4 * tam), 0.17 * tam)
        r = random.uniform(1.1, 1.75) * tam
        follaje_suelto(grupo, random.choice(mats_) if mats_ else uno('arbol', 3), px, pz, py, r * math.sqrt(ancho), r * random.uniform(0.7, 0.95), fino, 12, 0.42 * tam, 0.14)

def cipres_rico (grupo, x, z, y, alto, r, mats_, fino=True):
    """Un ciprés: la columna de ramas apretadas, con sus bultos y las puntas hacia arriba (el de
    `cipres`, un cono de seis caras, de cerca parecía un lápiz)."""
    mat = random.choice(mats_); lados, aros = (9, 8) if fino else (6, 4)
    barra(grupo, mt('tronco'), P(x, z, y - 0.2), P(x, z, y + alto * 0.16), 0.16)
    g0 = random.random() * 6.28; filas = []
    for k in range(aros + 1):
        t = k / aros; rr = r * min(1.0, 0.5 + 2.4 * t) * (1 - t ** 1.7) ** 0.75
        filas.append([P(x + rr * q * math.cos(a), z + rr * q * math.sin(a), y + alto * (0.07 + 0.93 * t) + (random.uniform(-0.03, 0.03) * alto if 0 < k < aros else 0))
                      for i in range(lados) for a, q in [(g0 + k * 0.35 + 2 * math.pi * i / lados, random.uniform(0.8, 1.2))]])
    for k in range(aros):
        eje = P(x, z, y + alto * (k + 0.3) / aros)
        for i in range(lados):
            j = (i + 1) % lados
            pts = [filas[k][i], filas[k][j], filas[k + 1][j], filas[k + 1][i]] if k < aros - 1 else [filas[k][i], filas[k][j], P(x, z, y + alto)]
            cara(grupo, mat, pts, hacia=sum(pts, V((0, 0, 0))) / len(pts) - eje)
    for _ in range(26 if fino else 0):                                                 # las puntas, que rompen la silueta
        t = random.uniform(0.06, 0.92); a = random.random() * 6.28; rr = r * min(1.0, 0.5 + 2.4 * t) * (1 - t ** 1.7) ** 0.75 * 0.96
        d = V((math.cos(a), -math.sin(a), 0)); l = V((-d.y, d.x, 0)) * 0.1; p = P(x + rr * math.cos(a), z + rr * math.sin(a), y + alto * (0.07 + 0.93 * t))
        cara(grupo, mat, [p - l, p + l, p + d * 0.13 + V((0, 0, random.uniform(0.3, 0.55)))], hacia=d)
def arbusto (grupo, x, z, y, r, mats_):
    """Una mata recortada en bola, como las de un jardín cuidado."""
    follaje_suelto(grupo, random.choice(mats_), x, z, y + r * 0.72, r, r * 0.95, 2, 10, 0.16, 0.06)

def abeto_rico (grupo, x, z, y, tam=1.0, mats_=None, nieve=None, lados=9, capas=5):
    """Un abeto de verdad: faldas de ramas con los bordes en punta, cada una algo girada."""
    alto = random.uniform(6.5, 10.0) * tam
    barra(grupo, mt('tronco'), P(x, z, y - 0.4), P(x, z, y + alto * 0.5), 0.3 * tam)
    mat = random.choice(mats_) if mats_ else uno('pino', 3)
    for k in range(capas):
        t = k / capas
        r = (1.9 * (1 - t) ** 0.85 + 0.25) * tam * random.uniform(0.88, 1.12)
        yb, yt = y + alto * (0.14 + 0.76 * t), y + alto * (0.14 + 0.76 * t + 0.34)
        g0, cim = random.random() * 6.28, P(x, z, min(yt, y + alto))
        for i in range(lados):
            a0, am, a1 = [g0 + 2 * math.pi * (i + q) / lados for q in (0, 0.5, 1)]
            p0, p1 = P(x + r * 0.62 * math.cos(a0), z + r * 0.62 * math.sin(a0), yb + 0.25 * tam), P(x + r * 0.62 * math.cos(a1), z + r * 0.62 * math.sin(a1), yb + 0.25 * tam)
            rr2 = r * random.uniform(0.85, 1.15)
            pm = P(x + rr2 * math.cos(am), z + rr2 * math.sin(am), yb - random.uniform(0.05, 0.3) * tam)
            fuera = pm - P(x, z, yb)
            con = nieve if nieve and random.random() < 0.45 else mat
            cara(grupo, con, [p0, pm, cim], hacia=fuera + V((0, 0, 1)))
            cara(grupo, con, [pm, p1, cim], hacia=fuera + V((0, 0, 1)))

def mata (grupo, x, z, y, r, mats_=None, fino=2):
    mat = random.choice(mats_) if mats_ else uno('mata', 4)
    for k in range(random.randint(2, 3)):
        r2 = r * random.uniform(0.55, 1.0)
        follaje_suelto(grupo, mat, x + random.uniform(-0.7, 0.7) * r, z + random.uniform(-0.7, 0.7) * r, y + r2 * 0.35, r2, r2 * random.uniform(0.55, 0.85), fino, 12, 0.3 + 0.2 * r, 0.15)
def enredadera (grupo, x, z, y0, y1, ancho, mats_, n=6, a_lo_largo=(0, 1)):
    """Lo que cuelga de un muro: bollos con sus flecos. `a_lo_largo`: hacia dónde corre el muro (dx, dz)."""
    mat = random.choice(mats_)
    for _ in range(n):
        k = random.uniform(-0.5, 0.5) * ancho
        follaje_suelto(grupo, mat, x + a_lo_largo[0] * k, z + a_lo_largo[1] * k, random.uniform(y0, y1), random.uniform(0.35, 0.8), random.uniform(0.3, 0.65), 1, 36, 0.34, 0.2)
def barron (grupo, x, z, y, r=0.5, n=9, mat=None):
    """Un manojo de hierba: hojas finas que se vencen."""
    mat = mat or mt('barron')
    for i in range(n):
        an = random.random() * 6.28
        d = V((math.cos(an), math.sin(an), 0)); l = V((-d.y, d.x, 0)) * 0.035
        p0 = P(x, z, y - 0.05) + d * 0.12 * r
        h = random.uniform(0.5, 1.0) * r * 1.3
        p1, p2 = p0 + d * 0.22 * r + V((0, 0, h * 0.7)), p0 + d * 0.7 * r + V((0, 0, h * 0.95))
        cara(grupo, mat, [p0 - l, p0 + l, p1 + l, p1 - l], hacia=ARRIBA)
        cara(grupo, mat, [p1 - l, p1 + l, p2], hacia=ARRIBA)
def agave (grupo, x, z, y, r=0.8, mat=None, n=11):
    mat = mat or mt('agave')
    for i in range(n):
        an = i * 2.4; sube = random.uniform(0.35, 1.0)
        d = V((math.cos(an), math.sin(an), 0)); l = V((-d.y, d.x, 0)) * 0.13 * r
        p0 = P(x, z, y); p1 = p0 + d * 0.5 * r + V((0, 0, 0.55 * r * sube)); p2 = p0 + d * r + V((0, 0, 1.0 * r * sube))
        cara(grupo, mat, [p0 - l, p0 + l, p1 + l * 1.1, p1 - l * 1.1], hacia=ARRIBA)
        cara(grupo, mat, [p1 - l * 1.1, p1 + l * 1.1, p2], hacia=ARRIBA)

# ==================================================================================
# 3. PINTAR SUELOS
# ==================================================================================
class Huellas:
    """Pincel sobre la textura de un suelo que se ve desde arriba: `a` es la matriz
    (alto × ancho × 3), y los metros van de (x0, z0) a (x1, z1)."""
    def __init__ (self, a, x0, x1, z0, z1):
        self.a = a
        self.h, self.w = a.shape[:2]
        self.x0, self.x1, self.z0, self.z1 = x0, x1, z0, z1
        self.kx, self.kz = self.w / (x1 - x0), self.h / (z1 - z0)
    def malla (self):
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        return self.x0 + xx / self.kx, self.z0 + yy / self.kz
    def px (self, x, z):
        return int(round((x - self.x0) * self.kx)), int(round((z - self.z0) * self.kz))
    def trozo (self, x, z, r):
        """La ventana de la textura alrededor de un punto: (rebanadas, u, v) en metros."""
        c, f = self.px(x, z)
        rc, rf = int(r * self.kx) + 2, int(r * self.kz) + 2
        y0, y1, x0, x1 = max(0, f - rf), min(self.h, f + rf), max(0, c - rc), min(self.w, c + rc)
        if y1 - y0 < 3 or x1 - x0 < 3:
            return None
        my, mx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        return (slice(y0, y1), slice(x0, x1)), (mx - c) / self.kx, (my - f) / self.kz
    def sello (self, x, z, w, h, ang, k, borde=0.07):
        """Una huella: hondo oscuro y, al otro lado del sol, el labio claro."""
        t = self.trozo(x, z, max(w, h) * 1.4)
        if not t:
            return
        r, u, v = t
        uu, vv = u * math.cos(ang) + v * math.sin(ang), -u * math.sin(ang) + v * math.cos(ang)
        hondo = np.clip(1.3 - (uu / w) ** 2 - (vv / h) ** 2, 0, 1)
        labio = np.clip(1.5 - ((uu - 0.03) / w) ** 2 - ((vv + 0.03) / h) ** 2, 0, 1) * (1 - hondo)
        self.a[r] *= (1 - k * hondo + borde * labio)[..., None]
    def pisadas (self, n, x0, x1, fuerza=(0.1, 0.24)):
        """Gente que paseaba, en curva."""
        for _ in range(n):
            x, z = random.uniform(x0, x1), random.uniform(self.z0, self.z1)
            ang, gira = random.choice((0, math.pi, random.uniform(0, 6.28))) + random.uniform(-0.4, 0.4), random.uniform(-0.06, 0.06)
            hondo = random.uniform(*fuerza)
            for k in range(random.randint(8, 34)):
                lado = 0.12 if k % 2 else -0.12
                self.sello(x + lado * math.cos(ang), z + lado * math.sin(ang), 0.055, 0.14, ang, hondo)
                x += 0.62 * math.sin(ang); z -= 0.62 * math.cos(ang); ang += gira
    def rodadas (self, centro, ancho=0.17, entre=1.55, k=1.0, taco=True):
        """Las marcas de unas ruedas; `centro(mz)` da la x de la rueda izquierda (matriz de z)."""
        mx, mz = self.malla()
        trozos = np.clip((nube(self.h, self.w, 13, 2) - 0.3) * 4, 0, 1)
        for dx in (0.0, entre):
            d = np.abs(mx - (centro(mz) + dx))
            t = 0.5 + 0.5 * np.sign(np.sin((mz + d * 0.9) * 2 * np.pi / 0.3)) if taco else 0.6
            self.a *= (1 - k * np.clip((ancho - d) / 0.04, 0, 1) * trozos * (0.07 + 0.12 * t))[..., None]
            self.a *= (1 + k * 0.07 * np.clip(1 - np.abs(d - ancho - 0.05) / 0.05, 0, 1) * trozos)[..., None]
    def mancha (self, x, z, r_, k, forma=1.0):
        """Oscurece (k < 1) una mancha de borde roto."""
        t = self.trozo(x, z, r_ * 1.5 * max(1, forma))
        if not t:
            return
        r, u, v = t
        an = np.arctan2(v, u)
        d = np.hypot(u / (r_ * forma), v / r_) * (1 + 0.16 * np.sin(an * 5 + x) + 0.1 * np.sin(an * 11 + z))
        self.a[r] *= (1 - (1 - k) * np.clip(1 - d, 0, 1) ** 1.2)[..., None]
    def quemado (self, x, z, r_):
        self.mancha(x, z, r_ * 1.7, 0.78); self.mancha(x, z, r_, 0.36)
    def tinta (self, x, z, r_, color, fuerza, forma=1.0):
        """Un charco de color de borde roto (hojas, musgo, agua, luz de una farola)."""
        t = self.trozo(x, z, r_ * 1.5 * max(1, forma))
        if not t:
            return
        r, u, v = t
        an = np.arctan2(v, u)
        d = np.hypot(u / (r_ * forma), v / r_) * (1 + 0.14 * np.sin(an * 4 + x * 3) + 0.1 * np.sin(an * 9 + z))
        m = (np.clip((1 - d) * 3, 0, 1) * fuerza)[..., None]
        self.a[r] = self.a[r] * (1 - m) + np.array(color, np.float32) * m
    def grieta (self, x, z, ang, largo, k=0.45, ancho=0.03):
        """Una grieta que serpentea y se ramifica."""
        while largo > 0:
            t = self.trozo(x, z, 0.16)
            if t:
                r, u, v = t
                self.a[r] *= (1 - (1 - k) * np.clip(1.4 - np.hypot(u, v) / ancho, 0, 1))[..., None]
            x += 0.05 * math.sin(ang); z -= 0.05 * math.cos(ang)
            ang += random.uniform(-0.32, 0.32); largo -= 0.05
            if random.random() < 0.012 and largo > 0.6:
                self.grieta(x, z, ang + random.choice((-0.9, 0.9)), largo * 0.45, k * 1.1, ancho * 0.8)
    def rastro (self, n, x0, x1, largo=(5.0, 17.0)):
        """Las venas verdes que dejan los alienz, desde el fondo."""
        for k in range(n):
            x, z = random.uniform(x0, x1), self.z0
            for i in range(int(random.uniform(*largo) * self.kz)):
                x += random.uniform(-0.022, 0.022); z += 1 / self.kz
                c, f = self.px(x, z)
                g = 1 + int(3 * vn(z * 2, x))
                if 5 < c < self.w - 6 and 0 <= f < self.h:
                    self.a[f, c - g:c + g + 1] = self.a[f, c - g:c + g + 1] * 0.62 + np.array((0.05, 0.16, 0.08), np.float32) * 0.38
    def motas (self, n, colores, x0=None, x1=None):
        """Piedrecillas, conchas, hojas, papelitos: un píxel o dos con su sombra."""
        c0, c1 = (2, self.w - 3) if x0 is None else (max(2, self.px(x0, 0)[0]), min(self.w - 3, self.px(x1, 0)[0]))
        for _ in range(n):
            c, f = random.randrange(c0, c1), random.randrange(2, self.h - 3)
            self.a[f + 1, c:c + 2] *= 0.8
            self.a[f, c:c + random.choice((1, 1, 2))] = random.choice(colores)
    def alfombra (self, x, z, w, h, ang, pinta, tapado=0.5):
        """Algo plano con dibujo (toalla, tabla, cartón): `pinta(u, v)` da el color; `tapado`,
        cuánto se lo come el suelo."""
        t = self.trozo(x, z, max(w, h) * 1.3)
        if not t:
            return
        r, u, v = t
        uu, vv = u * math.cos(ang) + v * math.sin(ang), -u * math.sin(ang) + v * math.cos(ang)
        uu = uu + 0.05 * np.sin(vv * 5); vv = vv + 0.04 * np.sin(uu * 8)
        dentro = (np.abs(uu) < w / 2) & (np.abs(vv) < h / 2)
        tapa = np.clip((vn_np(u * 2.4 + x, v * 2.4 + z) * 0.7 + vn_np(u * 9 + x, v * 9 + z) * 0.3 - (1 - tapado * 0.62)) * 8, 0, 1)
        m = (dentro * (1 - tapa))[..., None]
        self.a[r] = self.a[r] * (1 - m) + pinta(uu, vv) * m
def rayas (c1, c2, paso=0.22):
    return lambda u, v: np.where((np.floor((v + 4) / paso) % 2 == 0)[..., None], np.array(c1, np.float32), np.array(c2, np.float32)) * (0.85 + 0.15 * np.sin(u * 8 + v * 3))[..., None]
def tejar (t, h, w):
    """Una textura pequeña repetida hasta llenar h × w."""
    return np.tile(t, (h // t.shape[0] + 1, w // t.shape[1] + 1, 1))[:h, :w].copy()
def a_manchas (t1, t2, cy, cx, corte=0.42, dura=3.2):
    """Dos suelos mezclados a manchas (matrices del mismo tamaño)."""
    m = np.clip((nube(t1.shape[0], t1.shape[1], cy, cx) - corte) * dura, 0, 1)[..., None]
    return t1 * (1 - m) + t2 * m
def desgaste (a, fuerte=0.2):
    """Que no haya dos metros iguales: nubes grandes, medianas y el grano."""
    h, w = a.shape[:2]
    a *= (1 - fuerte / 2 + fuerte * nube(h, w, max(2, h // 280), max(2, w // 340)))[..., None]
    a *= (1 - fuerte / 4 + fuerte / 2 * nube(h, w, max(4, h // 34), max(4, w // 42)))[..., None]
    a *= (0.97 + 0.06 * H.E.rng.random((h, w)).astype(np.float32))[..., None]
    return a
def losas (h, w, kx, kz, ancho, largo, tono, junta=0.035, varia=0.16, trabada=True):
    """Losas en hiladas a matajunta, cada una con su tono: (color, distancia a la junta, número de losa)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    mx, mz = xx / kx, yy / kz
    fila = np.floor(mz / largo)
    corre = (fila % 2) * 0.5 * ancho if trabada else 0.0
    corre = corre + (np.sin(fila * 7.7) * 0.18 * ancho if trabada else 0.0)
    col = np.floor((mx + corre) / ancho)
    n = np.sin((col + fila * 57.0) * 12.9898) * 43758.5; n = n - np.floor(n)
    fx, fz = (mx + corre) - col * ancho, mz - fila * largo
    d = np.minimum(np.minimum(fx, ancho - fx), np.minimum(fz, largo - fz))
    a = np.array(tono, np.float32) * (1 - varia / 2 + varia * n)[..., None]
    a = a * (0.45 + 0.55 * np.clip(d / junta, 0, 1))[..., None]
    return a, d, n

# ==================================================================================
# 4. LA PLAYA
# ==================================================================================
class Playa:
    """La arena, el mar y las olas a lo largo de una `Linea` que es el borde de TIERRA de la
    arena (`o` positivo = tierra adentro); el mar queda en `o` negativo, a `ancho(s)` metros.
    El paso de los bichos (|x| < 7,4) solo puede bajar de cero."""
    FIJAS = [-4.0, -1.4, 0.0, 0.5, 1.0, 1.6, 2.3]
    def __init__ (self, linea, ancho, mar_y=-0.3, n=19, lejos=((66, 84), (9, 26)), paso=(-62, 6), duna=(0.2, 0.75)):
        self.L, self.ancho, self.mar_y, self.n, self.lejos, self.paso, self.duna = linea, ancho, mar_y, n, lejos, paso, duna
    def alto (self, x, z, b, a, s):
        if b <= 0:
            return self.mar_y + 0.35 * b
        y = self.mar_y * (1 - sm(0, 1.9, b))
        y -= 0.10 * fbm(x / 1.9, z / 2.3) * sm(1.0, 3.5, b) + 0.05 * vn(x / 0.75, z / 0.8) * sm(2.0, 4.0, b)
        lejos = sm(*self.lejos[0], s) + sm(*self.lejos[1], -s)
        y += lejos * (0.75 * fbm(x / 8.0, z / 10.0) - 0.2) * sm(1.5, 6.0, b)
        if a < 2.3:
            y += (self.duna[0] + self.duna[1] * fbm(s / 4.0, 3.3)) * (1 - max(0.0, a) / 2.3) ** 1.4
        if abs(x) < 7.4 and self.paso[0] < z < self.paso[1]:
            y = min(y, 0.0)
        return y
    def en (self, x, z):
        s, o = self.L.so(x, z)
        return self.alto(x, z, self.ancho(s) + o, -o, s)
    def _b (self, i, w):
        F = self.FIJAS
        return F[i] if i < len(F) else 2.3 + (w - 2.3) * (i - len(F) + 1) / self.n
    def arena (self, grupo, mat, ss, rect=None, largo=110.0):
        """rect: (x0, x1, z0, z1) si la textura va en planta; si no, u de la orilla al borde y v cada `largo` metros."""
        antes = None
        for s in ss:
            s = float(s); w = self.ancho(s)
            fila = []
            for i in range(len(self.FIJAS) + self.n):
                b = self._b(i, w)
                x, z = self.L.C(s, b - w)
                uv = (min(0.999, max(0.001, (x - rect[0]) / (rect[1] - rect[0]))), min(0.999, max(0.001, 1 - (z - rect[2]) / (rect[3] - rect[2])))) if rect else (min(0.995, max(0.005, b / w)), s / largo)
                fila.append((P(x, z, self.alto(x, z, b, w - b, s)), uv))
            if antes:
                for i in range(len(fila) - 1):
                    q = [antes[i], antes[i + 1], fila[i + 1], fila[i]]
                    cara(grupo, mat, [p for p, _ in q], uvs=[u for _, u in q], hacia=ARRIBA)
            antes = fila
        suave(grupo, mat)
    def mar (self, grupo, mat, xs, zs, hondo=300.0):
        """Una rejilla; la u es lo lejos que queda la orilla (1 = `hondo` metros)."""
        def d (x, z):
            s, o = self.L.so(x, z)
            return max(0.0, -o - self.ancho(s))
        t = [[(x, z, d(x, z)) for x in xs] for z in zs]
        for j in range(len(zs) - 1):
            for i in range(len(xs) - 1):
                q = [t[j][i], t[j][i + 1], t[j + 1][i + 1], t[j + 1][i]]
                cara(grupo, mat, [P(x, z, self.mar_y) for x, z, _ in q], uvs=[(min(0.995, k / hondo + 0.002), z / 240.0) for x, z, k in q], hacia=ARRIBA)
    def rompiente (self, grupo, ss):
        """La tira que anima el juego. El grupo, en `no_alumbran`: si no, tapa el sol en el horneado."""
        mat = material('rompiente', color=(0.95, 0.98, 0.98), rug=0.5, alfa=0.98)
        bs = [2.6, 1.9, 1.2, 0.6, 0.0, -2.0, -5.0, -9.0, -16.0]
        antes = None
        for s in ss:
            s = float(s); w = self.ancho(s)
            fila = []
            for b in bs:
                x, z = self.L.C(s, b - w)
                fila.append((P(x, z, max(self.mar_y, self.alto(x, z, b, w - b, s)) + 0.07), ((2.6 - b) / 18.6, s / 10.0)))
            if antes:
                for i in range(len(bs) - 1):
                    q = [antes[i], antes[i + 1], fila[i + 1], fila[i]]
                    cara(grupo, mat, [p for p, _ in q], uvs=[u for _, u in q], hacia=ARRIBA)
            antes = fila

def tex_mar_vivo (paradas, prados=0.34, n=512):
    """El mar por lo lejos que queda la orilla (u), con sus manchas de algas."""
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    u = xx / n
    a = np.zeros((n, n, 3), np.float32)
    v = np.clip(u + (H._manchas_fft(H.E.rng, n, 1.5) - 0.5) * 0.14 * np.clip(u * 9, 0, 1), 0, 1)
    for (u0, c0), (u1, c1) in zip(paradas, paradas[1:]):
        m = (v >= u0) & (v <= u1)
        t = ((v - u0) / (u1 - u0))[..., None]
        a = np.where(m[..., None], np.array(c0, np.float32) * (1 - t) + np.array(c1, np.float32) * t, a)
    prado = np.clip((H._manchas_fft(H.E.rng, n, 1.25) - 0.6) * 5, 0, 1) * np.clip((u - 0.07) * 14, 0, 1) * np.clip((0.75 - u) * 4, 0, 1)
    a *= (1 - prados * prado)[..., None]
    return guardar('mar', np.clip(a, 0, 1), 88)

def arena_base (h, w, fino, grueso, contraste=(0.42, 0.6), lado=512):
    """Dos arenas a manchas, con sus nubes y su grano. `fino`, `grueso`: tonos 0xRRGGBB."""
    a = a_manchas(tejar(foto('sand_01', lado, fino, contraste[0]), h, w), tejar(foto('coast_sand_01', lado, grueso, contraste[1]), h, w), max(3, h // 118), max(2, w // 146))
    return desgaste(a)
def mojar (a, b, tuerce, alga=(0.3, 0.23, 0.13), conchas=True):
    """La marea sobre la arena: `b`, metros desde la orilla (matriz)."""
    h, w = a.shape[:2]
    moja = np.clip((3.0 + tuerce - b) / 1.1, 0, 1)
    humeda = np.clip((5.2 + tuerce * 1.4 - b) / 2.4, 0, 1)
    a *= (1 - 0.13 * humeda - 0.27 * moja)[..., None]
    a[:] = a * (1 - 0.16 * moja[..., None]) + np.array((0.5, 0.47, 0.4), np.float32) * 0.16 * moja[..., None]
    def raya (dist, ancho, fuerza, color, corte, celdas):
        t = np.exp(-((b - dist - tuerce * 0.9) / ancho) ** 2) * (nube(h, w, *celdas) > corte) * fuerza
        t = (t * (0.55 + 0.45 * H.E.rng.random((h, w)).astype(np.float32)))[..., None]
        a[:] = a * (1 - t) + np.array(color, np.float32) * t
    raya(3.5, 0.13, 0.7, alga, 0.5, (max(8, h // 7), max(8, w // 9)))
    raya(4.2, 0.28, 0.5, [c * 1.2 for c in alga], 0.66, (max(8, h // 6), max(8, w // 8)))
    if conchas:
        raya(2.8, 0.2, 0.4, (0.94, 0.9, 0.82), 0.72, (max(8, h // 5), max(8, w // 6)))
    return a
def tex_playa_larga (fino, grueso, nombre='arena', largo=110.0, alga=(0.3, 0.23, 0.13)):
    """El resto de la playa: u, de la orilla (0) al borde (1); v, `largo` metros (repite)."""
    W, Hh = 512, 2048
    b1 = np.clip(np.minimum(np.arange(Hh), np.arange(Hh)[::-1]) / 120, 0, 1).astype(np.float32)[:, None]
    cicl = lambda cy, cx: nube(Hh, W, cy, cx) * b1 + 0.5 * (1 - b1)                       # iguales en las dos puntas, que repite
    fina, gruesa = tejar(foto('sand_01', 128, fino, 0.4), Hh, W), tejar(foto('coast_sand_01', 128, grueso, 0.5), Hh, W)
    m = np.clip((cicl(24, 6) - 0.42) * 3.2, 0, 1)[..., None]
    a = fina * (1 - m) + gruesa * m
    a *= (0.88 + 0.24 * cicl(13, 3))[..., None]
    a *= (0.93 + 0.14 * cicl(80, 18))[..., None]
    yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
    b, s = xx / W * 20.0, yy / Hh * largo
    mojar(a, b, (cicl(30, 3) - 0.5) * 1.6, alga)
    for k, (c, w) in enumerate(((9.0, 0.5), (12.5, 0.8), (16.5, 0.6))):                    # los senderos pisados
        d = np.abs(b - c - 1.5 * np.sin(s * 2 * np.pi / largo * (k + 2) + k))
        a *= (1 - 0.1 * np.clip(1 - d / w, 0, 1) * (0.5 + nube(Hh, W, 240, 60)))[..., None]
    huella = np.clip((nube(Hh, W, 420, 90) - 0.62) * 5, 0, 1) * np.clip((b - 4.5) / 2, 0, 1) * np.clip((cicl(18, 5) - 0.35) * 3, 0, 1)
    a *= (1 - 0.2 * huella)[..., None]
    return guardar(nombre, np.clip(a * 1.05, 0, 1), 86)

# ==================================================================================
# 5. COSAS DE LA CALLE (todas en grupos `vert`)
# ==================================================================================
def farol (grupo, x, z, y=0.0, alto=4.2, brazos=2, luz=None, giro=0.0):
    mat = mt('v-hierro')
    barra(grupo, mat, P(x, z, y), P(x, z, y + 0.5), 0.26); barra(grupo, mat, P(x, z, y + 0.5), P(x, z, y + alto), 0.11)
    for k in range(brazos):
        an = giro + 2 * math.pi * k / max(1, brazos)
        x2, z2 = x + 0.5 * math.cos(an), z + 0.5 * math.sin(an)
        barra(grupo, mat, P(x, z, y + alto - 0.3), P(x2, z2, y + alto), 0.06)
        copa(grupo, luz or mt('v-blanco'), x2, z2, y + alto + 0.18, 0.22, 0.24, baila=0.0)
def banco (grupo, x, z, giro=0.0, y=0.0, mat=None):
    mat = mat or mt('v-madera')
    m4 = en(x, z, y, giro)
    for k in (-0.17, 0.0, 0.17):
        cubo(grupo, mat, m4 @ V((k, 0, 0.44)), (0.13, 1.7, 0.06), giro)
    for h in (0.62, 0.8):
        cubo(grupo, mat, m4 @ V((0.28, 0, h)), (0.05, 1.7, 0.12), giro)
    for sy in (-0.65, 0.65):
        cubo(grupo, mt('v-hierro'), m4 @ V((0.03, sy, 0.22)), (0.44, 0.07, 0.44), giro)
def maceta (grupo, x, z, y=0.0, r=0.4, planta='mata', mat=None):
    """Un tiesto de barro con su planta: 'mata', 'flor', 'palma', 'agave'."""
    torno(grupo, mat or mt('v-barro'), en(x, z, y), [(r * 0.66, 0), (r, r * 1.3), (r * 1.1, r * 1.35), (r * 1.1, r * 1.5), (r * 0.8, r * 1.45)], lados=9, tapas=(False, True))
    h = y + r * 1.4
    if planta == 'agave':
        agave(grupo, x, z, h, r * 2.0)
    elif planta == 'palma':
        for i in range(9):
            agave(grupo, x, z, h, r * 3.2, uno('palma', 3), 1) if i else agave(grupo, x, z, h, r * 3.4, uno('palma', 3), 9)
    else:
        mata(grupo, x, z, h, r * 1.2, [uno('mata-flor', 3)] if planta == 'flor' else None, 1)
        if planta == 'flor':
            mata(grupo, x, z, h - 0.1, r * 1.1, None, 1)
def bidon (grupo, x, z, y=0.0, mat=None, tumbado=False):
    m4 = en(x, z, y + (0.3 if tumbado else 0.0), random.random() * 6.28, (math.pi / 2, 0) if tumbado else (0, 0))
    torno(grupo, mat or TELA(), m4, [(0.3, 0), (0.3, 0.28), (0.32, 0.3), (0.3, 0.32), (0.3, 0.6), (0.32, 0.62), (0.3, 0.64), (0.3, 0.9)], lados=10)
def cajas (grupo, x, z, y=0.0, n=4, mat=None):
    """Un montón de cajas de madera, cada una a su aire."""
    mat = mat or mt('v-madera')
    h = 0.0
    for k in range(n):
        t = random.uniform(0.45, 0.7)
        if k and random.random() < 0.5:
            cubo(grupo, mat, P(x + random.uniform(-0.1, 0.1), z + random.uniform(-0.1, 0.1), y + h + t / 2), (t, t, t), random.random() * 6.28); h += t
        else:
            cubo(grupo, mat, P(x + random.uniform(-0.9, 0.9), z + random.uniform(-0.9, 0.9), y + t / 2), (t, t * 1.2, t), random.random() * 6.28); h = max(h, t)
def sacos (grupo, x, z, giro=0.0, y=0.0, n=4, filas=3, mat=None):
    """Una barricada baja de sacos de arena."""
    mat = mat or mt('v-tela-2')
    for f in range(filas):
        for k in range(n - f % 2):
            u = (k - (n - 1 - f % 2) / 2) * 0.62 + random.uniform(-0.04, 0.04)
            elipsoide(grupo, mat, en(x + u * math.cos(giro), z - u * math.sin(giro), y + 0.13 + f * 0.22, giro + random.uniform(-0.12, 0.12)), (0.36, 0.2, 0.14))
@vivo('tela', r'^(v-tela|v-blanco|toldo)')
def sombrilla (grupo, x, z, y=0.0, tela=None, caida=(0.0, 0.0), otra=None, r=1.25, alto=2.2):
    m4 = en(x, z, y, 0.0, caida)
    tela, otra = tela or TELA(), otra or mt('v-tela-2')
    barra(grupo, mt('v-blanco'), m4 @ V((0, 0, -0.1)), m4 @ V((0, 0, alto + 0.05)), 0.06)
    for i in range(8):
        a0, a1 = i / 8 * 6.283, (i + 1) / 8 * 6.283
        p = lambda r_, an, h: m4 @ V((r_ * math.cos(an), r_ * math.sin(an), h))
        cara(grupo, tela if i % 2 else otra, [p(0, 0, alto), p(r, a0, alto - 0.4), p(r * 0.94, (a0 + a1) / 2, alto - 0.53), p(r, a1, alto - 0.4)], hacia=m4.to_3x3() @ V((0, 0, 1)))
@vivo('tela', r'^v-tela')
def puesto (grupo, x, z, giro=0.0, y=0.0, tela=None, frutas=True):
    """Un puesto de mercado: mesa con género y su toldo a rayas, que se mece con el viento."""
    m4 = en(x, z, y, giro)
    q = lambda a, b, c: m4 @ V((a, b, c))
    tela, otra = tela or TELA(), mt('v-tela-2')
    for sx in (-0.75, 0.75):
        for sy in (-1.2, 1.2):
            barra(grupo, mt('v-madera'), q(sx, sy, 0), q(sx, sy, 2.1 if sx < 0 else 2.5), 0.08)
    cubo(grupo, mt('v-madera'), q(0, 0, 0.78), (1.3, 2.5, 0.08), giro)
    cara(grupo, random.choice((tela, otra)), [q(-0.66, -1.25, 0.8), q(-0.66, 1.25, 0.8), q(-0.68, 1.25, 0.1), q(-0.68, -1.25, 0.1)], hacia=m4.to_3x3() @ V((-1, 0, 0)))
    n = 7
    for i in range(n):
        a0, a1 = -1.4 + 2.8 * i / n, -1.4 + 2.8 * (i + 1) / n
        cara(grupo, tela if i % 2 else otra, [q(-1.15, a0, 1.95), q(-1.15, a1, 1.95), q(0.85, a1, 2.6), q(0.85, a0, 2.6)], hacia=ARRIBA)
        cara(grupo, tela if i % 2 else otra, [q(-1.15, a0, 1.95), q(-1.15, a1, 1.95), q(-1.16, (a0 + a1) / 2, 1.68)], hacia=m4.to_3x3() @ V((-1, 0, 0)))
    if frutas:
        for k in range(5):
            mat = TELA()
            b = -1.0 + k * 0.5
            cubo(grupo, mt('v-madera'), q(0, b, 0.88), (1.0, 0.42, 0.12), giro)
            for _ in range(5):
                elipsoide(grupo, mat, M.Translation(q(random.uniform(-0.4, 0.4), b + random.uniform(-0.14, 0.14), 0.98)), (0.11, 0.11, 0.1))
def mesa (grupo, x, z, y=0.0, sillas=2, tela=None, caida=False):
    """Una mesa de terraza con sus sillas (alguna, por el suelo)."""
    tela = tela or TELA()
    torno(grupo, mt('v-blanco'), en(x, z, y), [(0.24, 0), (0.05, 0.04), (0.05, 0.7), (0.42, 0.72), (0.42, 0.76)], lados=10, tapas=(False, True))
    g0 = random.random() * 6.28
    for k in range(sillas):
        an = g0 + 2 * math.pi * k / sillas + random.uniform(-0.3, 0.3)
        tumba = caida and k == 0
        m4 = en(x + 0.85 * math.cos(an), z + 0.85 * math.sin(an), y + (0.22 if tumba else 0), -an, (1.5, 0) if tumba else (0, 0))
        q = lambda a, b, c: m4 @ V((a, b, c))
        for sx in (-0.18, 0.18):
            for sy in (-0.18, 0.18):
                barra(grupo, mt('v-hierro'), q(sx, sy, 0), q(sx, sy, 0.45 if sx < 0 else 0.88), 0.035)
        cara(grupo, tela, [q(-0.2, -0.2, 0.46), q(0.2, -0.2, 0.46), q(0.2, 0.2, 0.46), q(-0.2, 0.2, 0.46)], hacia=m4.to_3x3() @ V((0, 0, 1)))
        cara(grupo, tela, [q(0.2, -0.2, 0.6), q(0.2, 0.2, 0.6), q(0.22, 0.2, 0.9), q(0.22, -0.2, 0.9)], hacia=m4.to_3x3() @ V((-1, 0, 0)))
        cara(grupo, tela, [q(0.22, -0.2, 0.6), q(0.22, 0.2, 0.6), q(0.24, 0.2, 0.9), q(0.24, -0.2, 0.9)], hacia=m4.to_3x3() @ V((1, 0, 0)))
def coche_vivo (grupo, x, z, giro, y=0.0, chapa=None, luna=None, quemado=False, taxi=None, furgon=False, vuelco=(0.0, 0.0)):
    """Un coche con capó, cabina que se estrecha, ruedas y faros (unas 60 caras)."""
    m4 = en(x, z, y, giro, vuelco)
    q = lambda a, b, c: m4 @ V((a, b, c))
    r3 = m4.to_3x3()
    chapa = mt('v-quemado') if quemado else (chapa or TELA())
    if grupo == 'EV' and autos.de_cerca(x, z):                # los que se ven jugando, con todo
        autos.auto(grupo, x, z, giro, y, 'furgoneta' if furgon else autos.tipo_de(x, z), chapa, quemado, taxi, vuelco)
        return
    luna = mt('v-hueco') if quemado else (luna or mt('v-hierro'))
    L, W, h1, h2 = (2.4, 0.95, 1.05, 2.05) if furgon else (2.1, 0.88, 0.78, 1.36)
    cab = [(-L * 0.72, h1), (-L * 0.56 if not furgon else -L * 0.95, h2), (L * 0.22 if not furgon else L * 0.5, h2), (L * 0.52 if not furgon else L * 0.72, h1)]
    perfil = [(-L, 0.28), (-L, h1 * 0.94), (-L * 0.9, h1), (L * 0.6, h1), (L * 0.95, h1 * 0.84), (L, 0.5), (L * 0.96, 0.28)]
    for lado in (-1, 1):
        cara(grupo, chapa, [q(lado * W, b, c) for b, c in perfil], hacia=r3 @ V((lado, 0, 0)))
        cara(grupo, luna, [q(lado * (W if c == h1 else W * 0.82), b, c) for b, c in cab], hacia=r3 @ V((lado, 0, 0.3)))
        for b in (-L * 0.62, L * 0.62):
            torno(grupo, mt('v-hueco'), m4 @ M.Translation(V((lado * (W - 0.12), b, 0.32))) @ M.Rotation(math.pi / 2, 4, 'Y'), [(0.32, -0.12), (0.32, 0.14)], lados=10)
            torno(grupo, mt('v-gris'), m4 @ M.Translation(V((lado * (W + 0.03), b, 0.32))) @ M.Rotation(math.pi / 2, 4, 'Y'), [(0.17, -0.02), (0.17, 0.02)], lados=7)
    for (b0, c0), (b1, c1) in zip(perfil, perfil[1:]):
        n = V((0, -(c1 - c0), b1 - b0)) if b1 >= b0 else V((0, 1, 0.2))
        cara(grupo, chapa, [q(-W, b0, c0), q(W, b0, c0), q(W, b1, c1), q(-W, b1, c1)], hacia=r3 @ (V((0, 0, 1)) + V((0, 1 if b0 > 0 else -1, 0)) * (2 if abs(b1 - b0) < 0.2 else 0.1)))
    wa = lambda c: W if c == h1 else W * 0.82
    for i, ((b0, c0), (b1, c1)) in enumerate(zip(cab, cab[1:])):
        cara(grupo, chapa if i == 1 else luna, [q(-wa(c0), b0, c0), q(wa(c0), b0, c0), q(wa(c1), b1, c1), q(-wa(c1), b1, c1)], hacia=r3 @ V((0, (-1, 0, 1)[i], 0.6)))
    if not quemado:
        for lado in (-1, 1):
            cubo(grupo, mt('v-blanco'), q(lado * W * 0.7, L * 0.985, 0.6), (0.28, 0.05, 0.15), giro)
            cubo(grupo, mt('v-tela-5'), q(lado * W * 0.75, -L * 1.0, 0.66), (0.24, 0.05, 0.14), giro)
    if taxi:
        cubo(grupo, taxi, q(0, -L * 0.15, h2 + 0.08), (0.5, 0.2, 0.15), giro)
def bandera_tela (grupo, m0, alto, franjas, vertical=False, ancho=1.8, caida=1.1, nombre='v-bandera'):
    """Una bandera a franjas (colores lineales) en la punta de un palo que ya existe, meciéndose.
    `m0`: matriz del pie del palo."""
    q = lambda a, b, c: m0 @ V((a, b, c))
    n = len(franjas)
    for i, c in enumerate(franjas):
        clave = f'{nombre}-{i}'
        mat = H.mats.get(clave) or material(clave, color=c, rug=0.9)
        for k in range(4):
            if vertical and not (i / n <= (k + 0.5) / 4 < (i + 1) / n):
                continue
            x0, x1 = ancho * k / 4, ancho * (k + 1) / 4
            y1, y0 = (alto, alto - caida) if vertical else (alto - caida * i / n, alto - caida * (i + 1) / n)
            o0, o1 = 0.1 * math.sin(k * 1.4), 0.1 * math.sin((k + 1) * 1.4)
            pts = [q(x0, o0, y0), q(x1, o1, y0), q(x1, o1, y1), q(x0, o0, y1)]
            cara(grupo, mat, pts, hacia=m0.to_3x3() @ V((0, -1, 0)))
            cara(grupo, mat, [p + m0.to_3x3() @ V((0, 0.02, 0)) for p in pts], hacia=m0.to_3x3() @ V((0, 1, 0)))
@vivo('cuelga')
def guirnalda (grupo, a, b, cae=0.8, n=9, cada=None, colores=None):
    """Un cable que cuelga de `a` a `b` (puntos de Blender) con banderines de colores."""
    pts = [a.lerp(b, i / n) - V((0, 0, cae * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
    for p, q in zip(pts, pts[1:]):
        barra(grupo, mt('v-hierro'), p, q, 0.03)
        d = (q - p) * 0.4
        m = (p + q) / 2
        mat = random.choice(colores) if colores else TELA()
        nrm = V((-d.y, d.x, 0)); nrm = nrm.normalized() if nrm.length > 1e-4 else V((1, 0, 0))
        for sg in (1, -1):
            cara(grupo, mat, [m - d, m + d, m - V((0, 0, 0.5))], hacia=nrm * sg)
def escombro (grupo, mats_, x, z, r, n=10, y=0.0, tam=(0.15, 0.5)):
    """Cascotes en corro, los gordos en medio."""
    for _ in range(n):
        an, d = random.random() * 6.28, r * random.random() ** 0.7
        t = random.uniform(*tam) * (1.25 - 0.6 * d / r)
        roca(grupo, random.choice(mats_), x + d * math.cos(an), z + d * math.sin(an), y + t * 0.2, t, 0.75, 1.4)

# ==================================================================================
# 6. BARRIOS, JARDINES Y PLAZAS
# ==================================================================================
def edificio (grupo, mat, x, z, w, d, h, giro=0.0, y=0.0, techo=None, teja=None, vano=3.0, planta=3.0, vuelta=12.0, trastos=True, muro=None):
    """Un edificio girado, de w (fachada) × d × h, con la fachada en vanos enteros. Arriba, azotea con su
    peto y sus trastos (`techo`) o tejado a cuatro aguas (`teja`). `vuelta`: metros que mide la textura."""
    m4 = en(x, z, y, giro)
    q = lambda a, b, c: m4 @ V((a, b, c))
    r3 = m4.to_3x3()
    W, D = w / 2, d / 2
    v = round(h / planta) * planta / vuelta
    for (x0, y0), (x1, y1), n in (((-W, -D), (W, -D), (0, -1)), ((W, -D), (W, D), (1, 0)), ((W, D), (-W, D), (0, 1)), ((-W, D), (-W, -D), (-1, 0))):
        l = math.hypot(x1 - x0, y1 - y0)
        u = max(1, round(l / vano)) * vano / vuelta
        cara(grupo, mat, [q(x0, y0, 0), q(x1, y1, 0), q(x1, y1, h), q(x0, y0, h)], uvs=[(0, 0), (u, 0), (u, v), (0, v)], hacia=r3 @ V((*n, 0)))
    if teja:
        R, t = 0.5, min(w, d) * random.uniform(0.2, 0.3)
        if w >= d:
            e = [q(-W + D * 0.8, 0, h + t), q(W - D * 0.8, 0, h + t)]
            faldas = ([0, 1, 'b', 'a'], [2, 3, 'a', 'b'], [1, 2, 'b'], [3, 0, 'a'])
        else:
            e = [q(0, -D + W * 0.8, h + t), q(0, D - W * 0.8, h + t)]
            faldas = ([0, 1, 'a'], [1, 2, 'b', 'a'], [2, 3, 'b'], [3, 0, 'a', 'b'])
        al = [q(-W - R, -D - R, h - 0.15), q(W + R, -D - R, h - 0.15), q(W + R, D + R, h - 0.15), q(-W - R, D + R, h - 0.15)]
        for f in faldas:
            cara(grupo, teja, [al[i] if isinstance(i, int) else e[0 if i == 'a' else 1] for i in f], hacia=ARRIBA, baldosa=3.0)
        return
    cara(grupo, techo, [q(-W, -D, h), q(W, -D, h), q(W, D, h), q(-W, D, h)], hacia=ARRIBA, baldosa=8.0)
    if trastos:
        for _ in range(random.randint(0, 3)):
            t = random.uniform(1.0, 2.6)
            cubo(grupo, techo, q(random.uniform(-0.6, 0.6) * W, random.uniform(-0.6, 0.6) * D, h + t * 0.4), (t * 1.3, t, t * 0.8), giro)

def barrio (grupo, fachadas, zona, techo=None, tejas=(), p_teja=0.5, giro=0.0, calle=7.0, frente=(8, 15), fondo=(9, 14), altos=(6, 9, 9, 12), hueco=0.1, arboles=0.25,
            donde=None, y=None, copas=None, **kw):
    """Manzanas de casas apretadas, cada una de su ancho, su alto y su color, con calles, patios y algún
    solar con árboles. `zona`: (x0, x1, z0, z1). `donde(x, z)`: si cabe algo ahí. `y(x, z)`: el suelo."""
    x0, x1, z0, z1 = zona
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    R = math.hypot(x1 - x0, z1 - z0) / 2
    c, s = math.cos(giro), math.sin(giro)
    n = 0
    b = -R
    while b < R:
        prof = random.uniform(*fondo)
        for lado in (0, 1):                                                              # dos filas de espaldas, y la calle
            a = -R + random.uniform(0, 8)
            while a < R:
                w = random.uniform(*frente)
                d = prof * random.uniform(0.82, 1.0)
                u, v = a + w / 2, b + (d / 2 if lado == 0 else prof * 2 + 1.5 - d / 2)
                x, z = cx + u * c + v * s, cz - u * s + v * c
                if x0 < x < x1 and z0 < z < z1 and (donde is None or donde(x, z)):
                    yy = y(x, z) if y else 0.0
                    if random.random() < hueco:
                        if random.random() < arboles * 3:
                            copudo(grupo, x, z, yy, random.uniform(0.9, 1.5), 1, copas)
                    else:
                        teja = random.choice(tejas) if tejas and random.random() < p_teja else None
                        edificio(grupo, random.choice(fachadas), x, z, w - 0.1, d, random.choice(altos), giro + random.uniform(-0.02, 0.02), yy - 0.3, techo or (tejas[0] if tejas else None), teja, **kw)
                        n += 1
                        if random.random() < arboles and lado == 1:
                            u2, v2 = u, b + prof * 2 + 1.5 + 1.6
                            xa, za = cx + u2 * c + v2 * s, cz - u2 * s + v2 * c
                            if donde is None or donde(xa, za):
                                copudo(grupo, xa, za, yy, random.uniform(0.6, 1.0), 1, copas)
                a += w + (random.uniform(3.5, 6) if random.random() < 0.13 else 0.1)
        b += prof * 2 + 1.5 + calle * random.uniform(0.85, 1.25)
    return n

def contorno (x, z, rx, rz, n=24, ruido_=0.08, giro=0.0, p=2.6):
    """El borde de un arriate: una elipse gorda, algo a su aire. Lista de (x, z)."""
    f = random.random() * 6.28
    out = []
    for i in range(n):
        an = 2 * math.pi * i / n
        ca, sa = math.cos(an), math.sin(an)
        k = (abs(ca) ** p + abs(sa) ** p) ** (-1 / p) * (1 + ruido_ * math.sin(3 * an + f) + ruido_ * 0.6 * math.sin(5 * an + 2 * f))
        a, b = rx * k * ca, rz * k * sa
        out.append((x + a * math.cos(giro) + b * math.sin(giro), z - a * math.sin(giro) + b * math.cos(giro)))
    return out
def parterre (grupo, piedra, hierba, x, z, rx, rz, giro=0.0, alto=0.4, flores=3, matas=3, y=0.0, n=24, banco_=False):
    """Un arriate con su bordillo de piedra, la tierra abombada con hierba, flores y matas."""
    pts = contorno(x, z, rx, rz, n, giro=giro)
    dentro = [(x + (a - x) * (1 - 0.32 / max(0.5, math.hypot(a - x, b - z))), z + (b - z) * (1 - 0.32 / max(0.5, math.hypot(a - x, b - z)))) for a, b in pts]
    for i in range(n):
        j = (i + 1) % n
        fuera = V(((pts[i][0] + pts[j][0]) / 2 - x, -((pts[i][1] + pts[j][1]) / 2 - z), 0))
        cara(grupo, piedra, [P(*pts[i], y - 0.1), P(*pts[j], y - 0.1), P(*pts[j], y + alto), P(*pts[i], y + alto)], hacia=fuera, baldosa=1.6)
        cara(grupo, piedra, [P(*pts[i], y + alto), P(*pts[j], y + alto), P(*dentro[j], y + alto), P(*dentro[i], y + alto)], hacia=ARRIBA, baldosa=1.6)
        m0, m1 = [(x + (a - x) * 0.55, z + (b - z) * 0.55) for a, b in (dentro[i], dentro[j])]
        h = y + alto + 0.16
        cara(grupo, hierba, [P(*dentro[i], y + alto - 0.06), P(*dentro[j], y + alto - 0.06), P(*m1, h), P(*m0, h)], hacia=ARRIBA, baldosa=2.5)
        cara(grupo, hierba, [P(*m0, h), P(*m1, h), P(x, z, h + 0.1)], hacia=ARRIBA, baldosa=2.5)
    for k in range(flores + matas):
        an, d = random.random() * 6.28, random.uniform(0.25, 0.8)
        a, b = x + rx * d * math.cos(an) * math.cos(giro) + rz * d * math.sin(an) * math.sin(giro), z - rx * d * math.cos(an) * math.sin(giro) + rz * d * math.sin(an) * math.cos(giro)
        if k < flores:
            col = uno('mata-flor', 4)
            for _ in range(3):
                mata(grupo, a + random.uniform(-0.5, 0.5), b + random.uniform(-0.5, 0.5), y + alto + 0.1, random.uniform(0.2, 0.36), [col], 1)
        else:
            mata(grupo, a, b, y + alto + 0.1, random.uniform(0.35, 0.65), None, 1)
def suelo_grande (grupo, mat, zona, rect_, paso=9.0, y=0.0, hueco=None):
    """El suelo de alrededor, con su textura en planta estirada a `rect_` (x0, x1, z0, z1). `hueco(x, z)`
    del centro del cuadro: no se pone ahí."""
    x0, x1, z0, z1 = zona
    xs, zs = np.linspace(x0, x1, max(2, round((x1 - x0) / paso) + 1)), np.linspace(z0, z1, max(2, round((z1 - z0) / paso) + 1))
    uv = lambda x, z: (min(0.9995, max(0.0005, (x - rect_[0]) / (rect_[1] - rect_[0]))), min(0.9995, max(0.0005, 1 - (z - rect_[2]) / (rect_[3] - rect_[2]))))
    h = y if callable(y) else (lambda x, z: y)
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            if hueco and hueco((a + b) / 2, (c + d) / 2):
                continue
            e = [(a, d), (b, d), (b, c), (a, c)]
            cara(grupo, mat, [P(p, q, h(p, q)) for p, q in e], uvs=[uv(p, q) for p, q in e], hacia=ARRIBA)
def ajedrez_suelo (Hh, W, kx, kz, tonos, junta=0.04, ancho=0.9, largo=0.6, mancha=0.24):
    """Losas para el suelo de alrededor, en planta: matriz ya gastada."""
    a, d, n = losas(Hh, W, kx, kz, ancho, largo, tonos[0], junta)
    for k, t in enumerate(tonos[1:]):
        m = ((n * 97) % 1.0 < 0.5 / (k + 1))[..., None]
        a = np.where(m, a * np.array(t, np.float32) / np.array(tonos[0], np.float32), a)
    return desgaste(a, mancha)
def fundir_puntas (a, lisa, mz, z0, z1, entra=8.0):
    """La pista, hacia sus dos puntas, se queda en la textura de alrededor: sin raya."""
    h, w = a.shape[:2]
    t = np.clip(np.maximum((z0 + entra + 1 - mz) / entra, (mz - (z1 - entra + 1)) / (entra - 2)) + (nube(h, w, 60, 16) - 0.5) * 0.7, 0, 1)[..., None]
    return a * (1 - t) + lisa * t
def doblar (f, de_suelo, cortes, menos=('CP',)):
    """Lo recto, curvado: corre en x todo lo ya hecho `f(z)` metros. Los suelos (`de_suelo`) son cuadros
    enormes y antes se parten por `cortes` (zetas), o no tendrían por dónde doblarse."""
    import bmesh
    for clave, (bm, _, _) in H.lotes.items():
        g = clave[0] if isinstance(clave, tuple) else clave
        if g in menos:
            continue
        if g in de_suelo:
            for z in cortes:
                bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), dist=0.001, plane_co=P(0, z, 0), plane_no=V((0, 1, 0)))
        for v in bm.verts:
            v.co.x += f(-v.co.y)
def naranjo (grupo, x, z, y=0.0, tam=1.0, frutas=14, fino=2):
    """Un naranjo de copa redonda, con sus naranjas."""
    barra(grupo, mt('tronco'), P(x, z, y - 0.1), P(x, z, y + 1.6 * tam), 0.16 * tam)
    for dx, dz, dy, r in ((0, 0, 2.2, 0.95), (0.35, 0.3, 2.45, 0.7), (-0.35, 0.1, 2.0, 0.7), (0.05, -0.4, 2.35, 0.7)):
        follaje_suelto(grupo, uno('arbol', 3), x + dx * tam, z + dz * tam, y + dy * tam, r * tam, r * 0.85 * tam, fino, 10, 0.2 * tam, 0.12)
    for _ in range(frutas):
        an, al = random.random() * 6.28, random.uniform(-0.5, 0.7)
        r = 1.0 * tam * math.cos(al)
        elipsoide(grupo, mt('v-tela-3'), en(x + r * math.cos(an), z + r * math.sin(an), y + 2.2 * tam + 0.75 * tam * math.sin(al)), (0.1, 0.1, 0.1), 1)
def torre (grupo, mat, x, z, w, d, niveles, giro=0.0, y=0.0, techo=None, redondo=0.0, vuelta=17.0, lados=4):
    """Un rascacielos de verdad, no una caja: `niveles` [(altura, escala)…] lo retranquea o lo afila y
    `redondo` (0…1) le come las esquinas. La fachada sube seguida de abajo arriba."""
    if redondo:
        n, p = 16, 2 + 6 * (1 - redondo)
        base = []
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            c, s = math.cos(a), math.sin(a)
            k = (abs(c) ** p + abs(s) ** p) ** (-1 / p)
            base.append((w / 2 * k * c, d / 2 * k * s))
    else:
        base = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    m4 = en(x, z, y, giro)
    r3 = m4.to_3x3()
    n = len(base)
    largo = [math.hypot(base[(i + 1) % n][0] - base[i][0], base[(i + 1) % n][1] - base[i][1]) for i in range(n)]
    acum = [sum(largo[:i]) for i in range(n + 1)]
    for (h0, k0), (h1, k1) in zip(niveles, niveles[1:]):
        for i in range(n):
            a, b = base[i], base[(i + 1) % n]
            q = [m4 @ V((a[0] * k0, a[1] * k0, h0)), m4 @ V((b[0] * k0, b[1] * k0, h0)), m4 @ V((b[0] * k1, b[1] * k1, h1)), m4 @ V((a[0] * k1, a[1] * k1, h1))]
            if h1 - h0 < 0.01:
                cara(grupo, techo or mat, q, hacia=ARRIBA, baldosa=8.0)
            else:
                cara(grupo, mat, q, uvs=[(acum[i] / vuelta, h0 / vuelta), (acum[i + 1] / vuelta, h0 / vuelta), (acum[i + 1] / vuelta, h1 / vuelta), (acum[i] / vuelta, h1 / vuelta)], hacia=r3 @ V((a[0] + b[0], a[1] + b[1], 0)))
    h, k = niveles[-1]
    cara(grupo, techo or mat, [m4 @ V((a * k, b * k, h)) for a, b in base], hacia=ARRIBA, baldosa=8.0)
def nevado (grupo, falda, roca_, nieve, cx, cz, radio, alto, y0=0.0):
    """Una montaña nevada: falda, roca y cumbre, una dentro de otra."""
    monte(grupo, falda, cx, cz, radio, alto * 0.42, y0=y0, seg=18, anillos=4, pico=0.8)
    monte(grupo, roca_, cx, cz, radio * 0.95, alto * 0.7, y0=y0, seg=16, anillos=5, pico=1.25)
    monte(grupo, nieve, cx, cz, radio * 0.8, alto * 0.86, y0=y0 + alto * 0.14, seg=16, anillos=6, pico=1.55)
def baniano (grupo, x, z, y=0.0, tam=1.0, fino=2, mats_=None):
    """El baniano: copa enorme y achatada, y raíces que bajan de las ramas hasta el suelo."""
    copudo(grupo, x, z, y, tam * 1.25, fino, mats_, alto=3.1, ancho=1.7)
    for k in range(9):
        an, d = k * 2.4 + random.uniform(-0.3, 0.3), random.uniform(0.35, 2.6) * tam
        a, b = x + d * math.cos(an), z + d * math.sin(an)
        barra(grupo, mt('tronco'), P(a, b, y - 0.2), P(a * 0.9 + x * 0.1, b * 0.9 + z * 0.1, y + 4.4 * tam), random.uniform(0.07, 0.24) * tam)
def vaca (grupo, x, z, y=0.0, giro=0.0, mat=None, echada=False):
    """Una vaca con su giba, de pie o echada."""
    mat = mat or mt('v-blanco')
    m4 = en(x, z, y - (0.62 if echada else 0.0), giro)
    q = lambda a, b, c: m4 @ V((a, b, c))
    elipsoide(grupo, mat, m4 @ M.Translation(V((0, 0, 1.05))), (0.36, 0.85, 0.42), 2)
    elipsoide(grupo, mat, m4 @ M.Translation(V((0, 0.5, 1.45))), (0.18, 0.26, 0.2), 2)
    barra(grupo, mat, q(0, 0.7, 1.2), q(0, 1.1, 1.5), 0.3)
    elipsoide(grupo, mat, m4 @ M.Translation(V((0, 1.3, 1.5))) @ M.Rotation(-0.5, 4, 'X'), (0.15, 0.32, 0.16), 2)
    for s in (-1, 1):
        barra(grupo, mt('v-hueco'), q(s * 0.1, 1.15, 1.62), q(s * 0.24, 1.1, 1.95), 0.06)
        cara(grupo, mat, [q(s * 0.13, 1.1, 1.58), q(s * 0.36, 1.05, 1.5), q(s * 0.3, 1.05, 1.4)], hacia=m4.to_3x3() @ V((0, 1, 0)))
        if not echada:
            for b in (-0.6, 0.55):
                barra(grupo, mat, q(s * 0.2, b, 0.9), q(s * 0.2, b, 0.0), 0.14)
def hojas_agua (grupo, x, z, y, r, flor=None, n=7):
    """Un corro de nenúfares o de loto, con alguna flor abierta."""
    for _ in range(n):
        a, b, r1, g = x + random.gauss(0, r * 0.5), z + random.gauss(0, r * 0.5), random.uniform(0.22, 0.5), random.random() * 6.28
        cara(grupo, uno('mata', 3), [P(a + r1 * math.cos(g + i * 0.95), b + r1 * math.sin(g + i * 0.95), y + 0.02 * random.random()) for i in range(7)] + [P(a, b, y)], hacia=ARRIBA)
        if flor and random.random() < 0.3:
            for i in range(6):
                an = i * 1.05
                cara(grupo, flor, [P(a, b, y + 0.06), P(a + 0.2 * math.cos(an - 0.4), b + 0.2 * math.sin(an - 0.4), y + 0.22), P(a + 0.26 * math.cos(an), b + 0.26 * math.sin(an), y + 0.32), P(a + 0.2 * math.cos(an + 0.4), b + 0.2 * math.sin(an + 0.4), y + 0.22)], hacia=ARRIBA)
class Plano:
    """Una textura en planta, pintada en METROS: céspedes, sendas y calles de borde desigual que
    luego se estiran sobre el suelo con `suelo_grande(grupo, mat, zona, p.zona, …)`."""
    def __init__ (self, W, Hh, x0, x1, z0, z1, n=128):
        self.W, self.Hh, self.zona, self.n = W, Hh, (x0, x1, z0, z1), n
        self.mx, self.mz = np.meshgrid(x0 + (np.arange(W) + 0.5) / W * (x1 - x0), z0 + (np.arange(Hh) + 0.5) / Hh * (z1 - z0))
        self.kx, self.kz = W / (x1 - x0), Hh / (z1 - z0)
        self.a = np.zeros((Hh, W, 3), np.float32)
    def nb (self, dz, dx=None):
        """Nubes con manchas de dz × dx metros."""
        x0, x1, z0, z1 = self.zona
        return nube(self.Hh, self.W, max(3, int((z1 - z0) / dz)), max(3, int((x1 - x0) / (dx or dz))))
    def foto (self, nombre, color, mezcla=0.5):
        return tejar(foto(nombre, self.n, color, mezcla), self.Hh, self.W)
    def losas (self, ancho, largo, tonos, junta=0.04, mancha=0.22):
        return ajedrez_suelo(self.Hh, self.W, self.kx, self.kz, tonos, junta, ancho, largo, mancha)
    def pinta (self, m, t):
        m = np.clip(m, 0, 1).astype(np.float32)[..., None]
        self.a = self.a * (1 - m) + np.asarray(t, np.float32) * m
    def hierba (self, c1=0x86a854, c2=0x8f9450):
        a = a_manchas(self.foto('leafy_grass', c1, 0.8), self.foto('sparse_grass', c2, 0.8), max(3, int(self.Hh / self.kz / 8)), max(3, int(self.W / self.kx / 8)))
        return a * (0.74 + 0.46 * self.nb(4.5))[..., None]
    def senda (self, d, ancho, t, tiembla=0.8, donde=1.0):
        """Todo lo que esté a menos de `ancho` metros de una línea (d: la distancia, matriz)."""
        self.pinta((ancho - np.abs(d) + tiembla * (self.nb(2.0) - 0.5)) * 2 * donde, t)
    def calzada (self, d, medio, raya=True, mojada=1.0):
        """Una calle de 2 × medio metros con su acera, sus rodadas y sus rayas comidas."""
        self.pinta((medio + 2.6 - np.abs(d)) * 2, self.foto('pavement_02', 0xb4aa9a, 0.5) * (0.85 + 0.25 * self.nb(3))[..., None])
        self.pinta((0.3 - np.abs(np.abs(d) - medio - 0.1)) * 4, (0.72, 0.69, 0.63))
        self.pinta((medio - np.abs(d)) * 3, self.foto('asphalt_02', 0x8c8986, 0.6) * mojada * (0.84 + 0.28 * self.nb(6, 3))[..., None])
        if raya:
            g = np.clip(self.nb(1.2) * 1.7 - 0.25, 0, 0.85)
            for o in np.arange(-medio + 3.4, medio - 2.0, 3.4):
                self.pinta((0.16 - np.abs(d - o)) * self.kx * ((self.mz % 9) < 4) * g, (0.84, 0.83, 0.78))
    def guardar (self, nombre, calidad=86):
        return guardar(nombre, np.clip(self.a, 0, 1), calidad)
def manchon (lista, ruido_=0.3):
    """`f(x, z)`, por números y por matrices: de 0 (borde) a 1 (dentro) de alguna de esas elipses
    (x, z, rx, rz), con la orilla a su aire. Vale para céspedes, estanques, islas…"""
    def num (x, z):
        return max(1 - math.hypot((x - a) / c, (z - b) / d) for a, b, c, d in lista) + ruido_ * (vn(x / 6.0, z / 6.0) - 0.5) + ruido_ * 0.4 * (vn(x / 2.2, z / 2.2) - 0.5)
    def mat (mx, mz):
        return np.max([1 - np.hypot((mx - a) / c, (mz - b) / d) for a, b, c, d in lista], axis=0) + ruido_ * (vn_np(mx / 6.0, mz / 6.0) - 0.5) + ruido_ * 0.4 * (vn_np(mx / 2.2, mz / 2.2) - 0.5)
    return num, mat
def cordillera (grupo, mats_, perfil, cx, cz, hondo, y0=0.0, nx=110, nz=11, giro=0.0, corte=0.45, espolon=0.5):
    """Una sierra por su SILUETA: `perfil` [(metros a lo largo, altura)…], con espolones y barrancos que
    bajan hacia la cámara (z positiva). `mats_`: (falda, roca[, nieve]), cambiando a `corte` de la altura."""
    us = np.linspace(perfil[0][0], perfil[-1][0], nx)
    H_ = np.interp(us, [p[0] for p in perfil], [p[1] for p in perfil])
    techo = float(H_.max())
    paso = (us[-1] - us[0]) / nx
    s0 = random.uniform(0, 500)
    c, s = math.cos(giro), math.sin(giro)
    def punto (i, j):
        u, v = us[i], j / nz
        r = abs(2 * vn(u / (paso * 7) + s0, v * 1.6 + s0) - 1) * 0.65 + abs(2 * vn(u / (paso * 2.6) + s0, v * 3.5) - 1) * 0.35     # 0 en la arista, 1 en el barranco
        h = (H_[i] + 0.05 * techo * (vn(u / (paso * 1.7), s0) - 0.5)) * (1 - v) ** 1.25 * (1 - espolon * r * math.sin(math.pi * min(1, v * 1.05)))
        z = v * hondo * (1.12 - 0.3 * r)
        return (cx + u * c + z * s, cz - u * s + z * c, max(0.0, h) - (2 if j == nz else 0))
    m = [[punto(i, j) for j in range(nz + 1)] for i in range(nx)]
    for i in range(nx - 1):
        for j in range(nz):
            q = [m[i][j], m[i + 1][j], m[i + 1][j + 1], m[i][j + 1]]
            f = sum(p[2] for p in q) / 4 / techo + 0.16 * (vn(us[i] / (paso * 3), j) - 0.5)
            k = 0 if f < corte else 1 if len(mats_) < 3 or f < corte + (1 - corte) * 0.45 else 2
            for t in ((0, 1, 2), (0, 2, 3)):
                cara(grupo, mats_[min(k, len(mats_) - 1)], [P(q[n][0], q[n][1], y0 + q[n][2]) for n in t], hacia=ARRIBA, baldosa=40.0)
def gastar (q, quemados=(), manchas=26, grietas=18, rastro=9, hojas=((0.62, 0.42, 0.14), (0.5, 0.28, 0.12), (0.42, 0.44, 0.16)), hierba=True):
    """Lo que el uso, el otoño y la guerra dejan en una pista (`q`: Huellas)."""
    z0, z1 = float(q.malla()[1][0, 0]), float(q.malla()[1][-1, 0])
    for _ in range(manchas):
        q.mancha(random.uniform(-8.5, 8.5), random.uniform(z0, z1), random.uniform(0.3, 1.0), random.uniform(0.74, 0.92), random.uniform(0.6, 1.5))
    for _ in range(grietas):
        q.grieta(random.uniform(-8, 8), random.uniform(z0, z1), random.uniform(0, 6.28), random.uniform(1.5, 5.0), 0.45, 0.035)
    for x, z, r_ in quemados:
        q.quemado(x, z, r_)
    q.rastro(rastro, -6, 6)
    if hojas:
        q.motas(900, hojas, 5.0, 9.2); q.motas(900, hojas, -9.2, -5.0)
    if hierba:
        for s_ in (-1, 1):
            for z in np.arange(z0, z1, 0.22):
                if vn(s_ * 5 + z / 3.0, 2.0) > 0.45:
                    q.tinta(s_ * random.uniform(8.3, 9.2), float(z), random.uniform(0.12, 0.34), random.choice(((0.36, 0.44, 0.18), (0.46, 0.48, 0.22))), 0.8)
    return np.clip(q.a, 0, 1)
def bosquete (n, zona, cabe, planta, corte=0.4, paso=10.0):
    """Siembra n plantas a bosquetes: `planta(x, z, cerca)` donde `cabe(x, z)` (cerca: lo que se ve jugando)."""
    k = intentos = 0
    while k < n and intentos < n * 60:
        intentos += 1
        x, z = random.uniform(*zona[:2]), random.uniform(*zona[2:])
        if vn(x / paso, z / paso) < corte or not cabe(x, z):
            continue
        planta(x, z, abs(x) < 22 and -70 < z < 10)
        k += 1
def matorral (n, zona, cabe, alto, f=None, flores=3, secas=0.25):
    """Las matas, las flores en corros y las hierbas de un prado (`f(x, z)`: lo dentro que se está)."""
    for _ in range(n):
        x, z = random.uniform(*zona[:2]), random.uniform(*zona[2:])
        d = f(x, z) if f else 0.15
        if not cabe(x, z) or d < 0.02 or d > 0.6:
            continue
        g, que = 'EV' if abs(x) < 17 and -70 < z < 8 else 'T', random.random()
        if d < 0.24 and vn(x / 4.0, z / 4.0 + 7) > 0.5:
            col = uno('mata-flor', flores)
            for _ in range(3): mata(g, x + random.uniform(-0.6, 0.6), z + random.uniform(-0.6, 0.6), alto(x, z), random.uniform(0.2, 0.42), [col], 1)
        elif que < secas: barron(g, x, z, alto(x, z), random.uniform(0.4, 0.8), 8)
        elif que < secas + 0.14: mata(g, x, z, alto(x, z), random.uniform(0.3, 0.6), None, 1)
def portales (grupo, piedra, fachada, x, z0, z1, hacia, vano=4.2, hondo=4.0, alto=4.6, pisos=8.0, fondo=14.0, techo=None, hueco=None):
    """Un edificio con soportales a lo largo de z: `x` es la línea de las columnas y `hacia` (±1) el lado al que dan."""
    n = max(2, round((z1 - z0) / vano)); v = (z1 - z0) / n
    s = hacia
    lado = lambda a, b: (min(a, b), max(a, b))
    xa, xb = lado(x - s * hondo, x - s * (hondo + fondo))
    caja(grupo, fachada, xa, xb, z0, z1, 0.0, alto + pisos, techo=techo or piedra)
    xa, xb = lado(x, x - s * hondo)
    caja(grupo, fachada, xa, xb, z0, z1, alto + 0.7, alto + pisos, techo=techo or piedra)
    xa, xb = lado(x + s * 0.3, x - s * 0.5)
    caja(grupo, piedra, xa, xb, z0, z1, alto, alto + 0.7, techo=piedra, baldosa=2.0)
    xa, xb = lado(x + s * 0.5, x - s * 0.3)
    caja(grupo, piedra, xa, xb, z0, z1, alto + pisos - 0.3, alto + pisos + 0.4, techo=piedra, baldosa=2.0)
    for i in range(n + 1):
        z = z0 + i * v
        torno(grupo, piedra, en(x, z), [(0.46, 0), (0.46, 0.4), (0.3, 0.5), (0.27, alto * 0.62), (0.46, alto * 0.7)], lados=8, tapas=(False, False))
        if i < n:                                                                          # el arco: dovelas rectas de una columna a la otra
            for k in range(6):
                a0, a1 = math.pi * k / 6, math.pi * (k + 1) / 6
                p = lambda a: (z + v / 2 - (v / 2 - 0.2) * math.cos(a), alto * 0.7 + (alto * 0.3) * math.sin(a))
                cara(grupo, piedra, [P(x + s * 0.2, p(a0)[0], p(a0)[1]), P(x + s * 0.2, p(a1)[0], p(a1)[1]), P(x + s * 0.2, p(a1)[0], alto + 0.05), P(x + s * 0.2, p(a0)[0], alto + 0.05)], hacia=V((s, 0, 0)), baldosa=2.0)
            cara(grupo, hueco or mt('v-hueco'), [P(x - s * (hondo - 0.05), z + 0.8, 0), P(x - s * (hondo - 0.05), z + v - 0.8, 0), P(x - s * (hondo - 0.05), z + v - 0.8, 3.0), P(x - s * (hondo - 0.05), z + 0.8, 3.0)], hacia=V((s, 0, 0)))
def calesa (grupo, x, z, giro=0.0, y=0.0, mat=None):
    """Un coche de caballos parado, con la capota echada y las varas en el suelo."""
    m4 = en(x, z, y, giro); q = lambda a, b, c: m4 @ V((a, b, c)); mat = mat or mt('v-tela-5')
    for b, r in ((-0.8, 0.62), (1.0, 0.48)):
        for s in (-1, 1):
            torno(grupo, mt('v-madera'), m4 @ M.Translation(V((s * 0.78, b, r))) @ M.Rotation(math.pi / 2, 4, 'Y'), [(r, -0.04), (r, 0.04), (r - 0.09, 0.04), (r - 0.09, -0.04), (r, -0.04)], lados=14, tapas=(False, False))
            for k in range(4):
                an = k * math.pi / 4
                barra(grupo, mt('v-madera'), q(s * 0.78, b - r * 0.95 * math.cos(an), r - r * 0.95 * math.sin(an)), q(s * 0.78, b + r * 0.95 * math.cos(an), r + r * 0.95 * math.sin(an)), 0.045)
    bloque(grupo, mat, m4 @ M.Translation(V((0, -0.2, 0.62))), (1.3, 2.0, 0.5), mella=0.08)
    cubo(grupo, mt('v-hueco'), q(0, -0.75, 1.22), (1.1, 0.5, 0.2), giro); cubo(grupo, mt('v-hueco'), q(0, 0.75, 1.3), (1.1, 0.4, 0.14), giro)
    for k in range(5):
        a0, a1 = 0.1 + k * 0.4, 0.1 + (k + 1) * 0.4
        p = lambda s, a: q(s * 0.68, -0.85 - 0.75 * math.cos(a) * 0.6, 1.3 + 1.05 * math.sin(a))
        cara(grupo, mt('v-hueco'), [p(-1, a0), p(1, a0), p(1, a1), p(-1, a1)], hacia=m4.to_3x3() @ V((0, -math.cos(a0), math.sin(a0) + 0.1)))
    for s in (-1, 1):
        barra(grupo, mt('v-madera'), q(s * 0.4, 1.1, 0.6), q(s * 0.35, 3.2, 0.08), 0.06)
def moto (grupo, x, z, giro=0.0, y=0.0, mat=None, caida=False):
    m4 = en(x, z, y + (0.2 if caida else 0), giro, (0.0, 1.25 if caida else 0.12)); q = lambda a, b, c: m4 @ V((a, b, c)); n = mt('v-hueco')
    for b in (-0.62, 0.66):
        torno(grupo, n, m4 @ M.Translation(V((0, b, 0.31))) @ M.Rotation(math.pi / 2, 4, 'Y'), [(0.31, -0.05), (0.31, 0.05)], lados=11)
    barra(grupo, n, q(0, -0.75, 0.8), q(0, 0.1, 0.78), 0.2); barra(grupo, mat or TELA(), q(0, 0.05, 0.75), q(0, 0.5, 0.84), 0.26)
    barra(grupo, n, q(0, 0.66, 0.31), q(0, 0.45, 1.05), 0.07); barra(grupo, n, q(-0.32, 0.42, 1.06), q(0.32, 0.42, 1.06), 0.05); barra(grupo, n, q(0, -0.3, 0.45), q(0, 0.3, 0.4), 0.28)
def malla_suelo (grupo, mat, xs, zs, zona, alto, hueco=None, corre=None):
    """Como `suelo_grande`, con las líneas que se le digan. `corre(z)`: cuánto se desplaza en x cada fila (costas curvas)."""
    c = corre or (lambda z: 0.0)
    uv = lambda x, z: (min(0.9995, max(0.0005, (x - zona[0]) / (zona[1] - zona[0]))), min(0.9995, max(0.0005, 1 - (z - zona[2]) / (zona[3] - zona[2]))))
    for z0, z1 in zip(zs, zs[1:]):
        for x0, x1 in zip(xs, xs[1:]):
            if hueco and hueco((x0 + x1) / 2, (z0 + z1) / 2):
                continue
            e = [(x0 + c(z1), z1), (x1 + c(z1), z1), (x1 + c(z0), z0), (x0 + c(z0), z0)]
            h = [alto(p, q) for p, q in e]
            if max(h) < -900:
                continue
            cara(grupo, mat, [P(p, q, a) for (p, q), a in zip(e, h)], uvs=[uv(p, q) for p, q in e], hacia=ARRIBA)
def pasos (*tramos):
    """Líneas de rejilla: pasos((a, b, paso), …), sin repetir las de los empalmes."""
    out = []
    for a, b, p in tramos:
        n = max(1, round(abs(b - a) / p))
        for i in range(n + 1):
            v = a + (b - a) * i / n
            if not out or abs(v - out[-1]) > 1e-6:
                out.append(float(v))
    return out
@vivo('flota')
def barca_viva (grupo, x, z, giro, y, largo=5.6, mat=None, banda=None):
    """Una barca de pesca: casco de color con su banda, las bancadas y la proa levantada."""
    m4 = en(x, z, y, giro); q = lambda a, b, c: m4 @ V((a, b, c)); mat = mat or TELA(); n = 9; banda = banda or mt('v-blanco')
    k_ = largo / 5.6
    sec = [(-largo / 2 + largo * i / n, 0.85 * k_ * min(1.0, 0.75 + i / n) * (1 - (i / n) ** 4) ** 0.6 + 0.02, k_ * (0.62 + 0.5 * (i / n) ** 3)) for i in range(n + 1)]
    r3 = m4.to_3x3()
    for (b0, w0, h0), (b1, w1, h1) in zip(sec, sec[1:]):
        for s in (-1, 1):
            cara(grupo, mat, [q(s * w0 * 0.55, b0, -0.15), q(s * w1 * 0.55, b1, -0.15), q(s * w1, b1, h1 - 0.16), q(s * w0, b0, h0 - 0.16)], hacia=r3 @ V((s, 0, -0.2)))
            cara(grupo, banda, [q(s * w0, b0, h0 - 0.16), q(s * w1, b1, h1 - 0.16), q(s * w1, b1, h1), q(s * w0, b0, h0)], hacia=r3 @ V((s, 0, 0)))
            cara(grupo, mt('v-madera'), [q(s * w0, b0, h0), q(s * w1, b1, h1), q(0, b1, 0.08), q(0, b0, 0.08)], hacia=ARRIBA)
    w = sec[0][1]
    cara(grupo, mat, [q(-w, -largo / 2, -0.1), q(w, -largo / 2, -0.1), q(w, -largo / 2, sec[0][2]), q(-w, -largo / 2, sec[0][2])], hacia=r3 @ V((0, -1, 0)))
    for k in (0.25, 0.5, 0.7):
        cubo(grupo, mt('v-madera'), q(0, largo * (k - 0.5), 0.5 * k_), (1.4 * k_, 0.28, 0.05), giro)
    return q
@vivo('flota')
def faluca_viva (grupo, x, z, giro, y, largo=9.0, vela=None, mat=None):
    """La faluca: casco blanco, palo corto y la gran vela latina, hinchada."""
    q = barca_viva(grupo, x, z, giro, y, largo, mat or mt('v-blanco'), mt('v-tela-1'))
    L = largo
    barra(grupo, mt('v-madera'), q(0, L * 0.14, 0.2), q(0, L * 0.14, L * 0.62), 0.16)
    a, b, c = V((0.12, L * 0.46, L * 0.16)), V((0.12, -L * 0.34, L * 1.18)), V((0.12, -L * 0.42, L * 0.2))
    barra(grupo, mt('v-madera'), q(*a), q(*b), 0.11)
    n = 6; panza = lambda u, v: L * 0.11 * math.sin(math.pi * min(1, u * 1.1)) * math.sin(math.pi * min(1, v + 0.12))
    def p (i, j):                                                     # i: a lo largo de la entena; j: de la entena al puño
        u, v = i / n, j / n
        r = a.lerp(b, u).lerp(c, v * (0.25 + 0.75 * u) if i else v * 0.25)
        return q(r.x + panza(u, v), r.y, r.z)
    for i in range(n):
        for j in range(n):
            for s in (-1, 1):
                cara(grupo, vela or mt('v-blanco'), [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)], hacia=en(0, 0, 0, giro).to_3x3() @ V((s, 0, 0)))
    return q
def almena (grupo, mat, x, z, y, giro=0.0, w=0.8, h=0.95, grueso=0.45):
    """Un merlón de punta redonda, como los de las fortalezas mamelucas."""
    k = w / 2
    extruido(grupo, mat, en(x, z, y, giro), [(-k, 0), (k, 0), (k, h * 0.55), (k * 0.62, h * 0.86), (0, h), (-k * 0.62, h * 0.86), (-k, h * 0.55)], grueso, baldosa=2.0)
def tex_silleria (nombre, color, n=1024, lado=256, foto_='sandstone_blocks_08', chorros=0.55, oscuro=(0.5, 0.46, 0.38)):
    """Sillería grande que no repite a la vista: manchas, churretes y sillares de otro tono."""
    a = tejar(foto(foto_, lado, color, 0.55), n, n)
    a *= (0.76 + 0.4 * nube(n, n, 5, 6))[..., None] * (0.9 + 0.2 * nube(n, n, 40, 40))[..., None]
    c = np.clip((nube(n, n, 3, 22) - 0.54) * 2.2, 0, chorros)[..., None]
    a = a * (1 - c) + a * np.array(oscuro, np.float32) * 1.15 * c
    return guardar(nombre, np.clip(a, 0, 1), 88)
def ruina_muro (grupo, mats_, x0, x1, z0, z1, h, paso=5.0, baja=(0.45, 1.08), baldosa=3.0, mella=0.05, y=0.0):
    """Un muro viejo: a tramos, cada uno de su alto y algo descuadrado (`mats_`: lista)."""
    en_x = abs(x1 - x0) >= abs(z1 - z0)
    n = max(1, round((abs(x1 - x0) if en_x else abs(z1 - z0)) / paso))
    f = random.uniform(0, 99)
    for i in range(n):
        t = (i + 0.5) / n
        k = baja[0] + (baja[1] - baja[0]) * min(1, max(0, 1.5 * vn(f + i * 0.45, f) - 0.2))
        cx, cz = (x0 + (x1 - x0) * t, (z0 + z1) / 2) if en_x else ((x0 + x1) / 2, z0 + (z1 - z0) * t)
        tam = (abs(x1 - x0) / n * 0.985, abs(z1 - z0), h * k) if en_x else (abs(x1 - x0), abs(z1 - z0) / n * 0.985, h * k)
        bloque(grupo, random.choice(mats_), en(cx + random.gauss(0, 0.05), cz + random.gauss(0, 0.05), y, random.gauss(0, 0.012)), tam, baldosa=baldosa, mella=mella)
def andamio (grupo, x, z, ancho, alto, giro=0.0, y=0.0, hondo=1.3):
    """Un andamio de obra con sus tablones."""
    m4 = en(x, z, y, giro); q = lambda a, b, c: m4 @ V((a, b, c)); nx, ny = max(1, round(ancho / 2.2)), max(1, round(alto / 2.0))
    for i in range(nx + 1):
        a = -ancho / 2 + ancho * i / nx
        for b in (-hondo / 2, hondo / 2):
            barra(grupo, mt('v-gris'), q(a, b, 0), q(a, b, alto + 0.8), 0.07)
    for j in range(1, ny + 1):
        h = alto * j / ny
        for b in (-hondo / 2, hondo / 2):
            barra(grupo, mt('v-gris'), q(-ancho / 2, b, h + 0.9), q(ancho / 2, b, h + 0.9), 0.05)
        cubo(grupo, mt('v-madera'), q(random.uniform(-0.3, 0.3), 0, h), (ancho * random.uniform(0.7, 1), hondo * 0.8, 0.06), giro)
        barra(grupo, mt('v-gris'), q(-ancho / 2, hondo / 2, h - alto / ny), q(ancho / 2, hondo / 2, h), 0.05)
_piel_cam = []
def PIEL_CAMELLO ():
    if not _piel_cam: _piel_cam.append(material('piel-camello', color=(0.5, 0.33, 0.16), rug=1.0))
    return _piel_cam[0]
def camello (grupo, x, z, y=0.0, giro=0.0, echado=True, mat=None, manta=None):
    """Un dromedario con su silla, echado o de pie (mira a +y de `en`)."""
    b_ = 0.0 if echado else 0.95
    mat = mat or PIEL_CAMELLO()
    m4 = en(x, z, y, giro); e = lambda a, b, c, r: elipsoide(grupo, mat, m4 @ M.Translation(V((a, b, c + b_))), r, 2); q = lambda a, b, c: m4 @ V((a, b, c + b_))
    e(0, 0, 0.62, (0.42, 0.95, 0.46)); e(0, -0.05, 1.1, (0.28, 0.42, 0.36)); e(0, 1.75, 1.72, (0.13, 0.3, 0.15)); e(0, 2.0, 1.66, (0.1, 0.16, 0.1))
    for a, b, g in (((0, 0.8, 0.7), (0, 1.35, 0.75), 0.3), ((0, 1.3, 0.72), (0, 1.6, 1.62), 0.22), ((0, -0.9, 0.7), (0, -1.15, 0.3), 0.07)):
        barra(grupo, mat, q(*a), q(*b), g)
    for s in (-1, 1):
        if echado:
            e(s * 0.36, 0.55, 0.14, (0.14, 0.5, 0.13)); e(s * 0.38, -0.55, 0.16, (0.18, 0.5, 0.16))
        else:
            for b in (0.6, -0.65): barra(grupo, mat, m4 @ V((s * 0.24, b, 0)), q(s * 0.24, b * 0.95, 0.5), 0.15)
        barra(grupo, mat, q(s * 0.08, 1.62, 1.85), q(s * 0.1, 1.6, 1.98), 0.05)
    elipsoide(grupo, manta or TELA(), m4 @ M.Translation(V((0, -0.05, 0.98 + b_))), (0.45, 0.5, 0.34), 2)

# ==================================================================================
# 8. ASIA (14/12): tejados de puntas, farolillos, sauces, bambú y rocas de Taihu
# ==================================================================================
def tejado_curvo (grupo, mat, m4, mx, mz, alto, vuelo, sube, cima=(0.5, 0.08), cab=None, luces=None, g_luz=None, nu=8, nv=4, bajo=None, u=2.4, punta=0.5):
    """Tejado chino a cuatro aguas: la pendiente en curva, las esquinas que se levantan y vuelan, sus
    caballetes y, si se le da (`luces`, `g_luz`), la tira de luz del alero. `mx`, `mz`: medio cuerpo;
    `cima`: media cumbrera en metros. `m4`: su centro, a la altura del alero (mira a +x, +y de Blender)."""
    ex, ez = mx + vuelo, mz + vuelo
    esq = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    r3 = m4.to_3x3()
    cuesta = math.hypot(alto, max(ex - cima[0], ez - cima[1]))
    def pt (i, a, v):
        (ax, ay), (bx, by) = esq[i], esq[(i + 1) % 4]
        cx, cy = ax + (bx - ax) * a, ay + (by - ay) * a
        s = abs(2 * a - 1)
        em = 1 + 0.09 * s ** 5 * (1 - v)                                             # la esquina vuela un poco más
        return m4 @ V((cx * (ex * em * (1 - v) + cima[0] * v), cy * (ez * em * (1 - v) + cima[1] * v), alto * (0.4 * v + 0.6 * v * v) + sube * s ** 3.4 * (1 - v) ** 1.7))
    for i in range(4):
        fuera = r3 @ V((0, -1, 1.1) if i == 0 else (1, 0, 1.1) if i == 1 else (0, 1, 1.1) if i == 2 else (-1, 0, 1.1))
        medio = (ex, ez)[i % 2]; medio_c = (cima[0], cima[1])[i % 2]
        for j in range(nv):
            for k in range(nu):
                a0, a1, v0, v1 = k / nu, (k + 1) / nu, j / nv, (j + 1) / nv
                q = [pt(i, a0, v0), pt(i, a1, v0), pt(i, a1, v1), pt(i, a0, v1)]
                w0, w1 = (medio * (1 - v0) + medio_c * v0) / u, (medio * (1 - v1) + medio_c * v1) / u
                uv = [((2 * a0 - 1) * w0, v0 * cuesta / u), ((2 * a1 - 1) * w0, v0 * cuesta / u), ((2 * a1 - 1) * w1, v1 * cuesta / u), ((2 * a0 - 1) * w1, v1 * cuesta / u)]
                for t in ((0, 1, 2), (0, 2, 3)):
                    if (q[t[0]] - q[t[1]]).length > 1e-4 and (q[t[1]] - q[t[2]]).length > 1e-4 and (q[t[0]] - q[t[2]]).length > 1e-4:
                        cara(grupo, mat, [q[n] for n in t], uvs=[uv[n] for n in t], hacia=fuera)
        for k in range(nu):
            p, q_ = pt(i, k / nu, 0), pt(i, (k + 1) / nu, 0)
            if luces and nu <= 4:                                                    # de lejos, una tira plana: dos triángulos y no doce
                cara(g_luz or grupo, luces, [p - V((0, 0, 0.22)), q_ - V((0, 0, 0.22)), q_, p], hacia=fuera)
            elif luces:
                barra(g_luz or grupo, luces, p - V((0, 0, 0.03)), q_ - V((0, 0, 0.03)), 0.09)
            if bajo:                                                                 # el vuelo, por debajo
                (ax, ay), (bx, by) = esq[i], esq[(i + 1) % 4]
                d = lambda a: m4 @ V(((ax + (bx - ax) * a) * mx, (ay + (by - ay) * a) * mz, 0.12))
                cara(grupo, bajo, [p - V((0, 0, 0.08)), q_ - V((0, 0, 0.08)), d((k + 1) / nu), d(k / nu)], hacia=V((0, 0, -1)))
        if cab and nu > 4:
            linea = [pt(i, 0, j / nv) + V((0, 0, 0.06)) for j in range(nv + 1)]
            d = (linea[0] - linea[1]); d.z = 0; d = d.normalized() if d.length > 1e-4 else V((0, 0, 0))
            linea = [linea[0] + d * punta + V((0, 0, punta * 1.1))] + linea
            for a, b in zip(linea, linea[1:]):
                barra(grupo, cab, a, b, 0.2)
    cara(grupo, mat, [m4 @ V((a * cima[0], b * cima[1], alto)) for a, b in esq], hacia=ARRIBA, baldosa=u)
    if cab and max(cima) > 0.5:
        e = V((1, 0, 0)) if cima[0] >= cima[1] else V((0, 1, 0)); L = max(cima)
        barra(grupo, cab, m4 @ (e * -L + V((0, 0, alto + 0.15))), m4 @ (e * L + V((0, 0, alto + 0.15))), 0.36)
        for s in (-1, 1):                                                            # los dragones de las puntas
            barra(grupo, cab, m4 @ (e * s * (L - 0.1) + V((0, 0, alto + 0.2))), m4 @ (e * s * (L + 0.35) + V((0, 0, alto + 0.95))), 0.26)
def paredes (grupo, mats_, m4, mx, mz, y0, y1, u_m=4.0, v=(0.0, 1.0)):
    """Las cuatro paredes de un cuerpo girado. `mats_`: (las que miran a lo largo de y, las de los lados)."""
    r3 = m4.to_3x3()
    for (ax, ay), (bx, by), h, mat in (((-mx, -mz), (mx, -mz), (0, -1, 0), mats_[0]), ((mx, -mz), (mx, mz), (1, 0, 0), mats_[1]), ((mx, mz), (-mx, mz), (0, 1, 0), mats_[0]), ((-mx, mz), (-mx, -mz), (-1, 0, 0), mats_[1])):
        n = max(1, round(math.hypot(bx - ax, by - ay) / u_m))
        cara(grupo, mat, [m4 @ V((ax, ay, y0)), m4 @ V((bx, by, y0)), m4 @ V((bx, by, y1)), m4 @ V((ax, ay, y1))], uvs=[(0, v[0]), (n, v[0]), (n, v[1]), (0, v[1])], hacia=r3 @ V(h))
def casa_china (grupo, g_luz, x, z, w, d, plantas, giro, y, fachadas, teja, cab, luces=None, columna=None, hp=3.6, nu=6, nv=3, bajo=None, encoge=0.8, alto=None, u_m=4.0):
    """Un pabellón de varios pisos: cada uno con su alero curvo y, arriba, el tejado de puntas."""
    m4 = en(x, z, y, giro); mx, mz = w / 2, d / 2; h = 0.0
    if columna:
        for a in np.linspace(-mx - 0.9, mx + 0.9, max(2, round(w / 3.6) + 1)):
            barra(grupo, columna, m4 @ V((float(a), -mz - 0.9, 0)), m4 @ V((float(a), -mz - 0.9, hp)), 0.3)
    for p in range(plantas):
        paredes(g_luz, fachadas, m4, mx, mz, h - 0.2, h + hp, u_m)
        h += hp
        if p < plantas - 1:
            nx_, nz_ = mx * encoge, mz * encoge
            tejado_curvo(grupo, teja, m4 @ M.Translation(V((0, 0, h))), mx, mz, 1.15, 1.5, 0.75, (nx_, nz_), cab, luces, g_luz, nu, 2, bajo)
            mx, mz = nx_, nz_; h += 0.9
        else:
            L = max(mx, mz) - min(mx, mz) * 0.55
            tejado_curvo(grupo, teja, m4 @ M.Translation(V((0, 0, h))), mx, mz, alto or min(mx, mz) * 0.85 + 0.6, 1.6, 1.0, (L, 0.08) if mx >= mz else (0.08, L), cab, luces, g_luz, nu, nv, bajo)
    return h
@vivo('cuelga')
def farolillo (grupo, g_luz, x, z, y, r=0.3, luz=None, lados=8):
    """El farolillo rojo encendido, con sus tapas doradas y su borla."""
    torno(g_luz, luz, en(x, z, y), [(r * 0.5, 0.0), (r, r * 0.45), (r, r * 1.0), (r * 0.5, r * 1.45)], lados=lados, tapas=(False, False))
    o = mt('v-oro')
    cubo(grupo, o, P(x, z, y - 0.03), (r * 0.9, r * 0.9, 0.07)); cubo(grupo, o, P(x, z, y + r * 1.48), (r * 0.9, r * 0.9, 0.07)); barra(grupo, mt('v-tela-5'), P(x, z, y - 0.04), P(x, z, y - r * 1.3), 0.06)
@vivo('cuelga')
def ristra (grupo, g_luz, a, b, n, luz, cae=1.0, r=0.22):
    """Farolillos colgados de un cable entre dos puntos de Blender."""
    pts = [a.lerp(b, i / n) - V((0, 0, cae * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        barra(grupo, mt('v-hierro'), p, q, 0.03)
        if i: torno(g_luz, luz, M.Translation(p - V((0, 0, r * 1.6))), [(r * 0.5, 0.0), (r, r * 0.5), (r, r * 0.95), (r * 0.5, r * 1.45)], lados=6, tapas=(False, False))
def sauce (grupo, x, z, y, tam=1.0, mats_=None, tiras=60):
    """Un sauce llorón: la copa y las ramas que cuelgan hasta casi el agua."""
    an = random.random() * 6.28; alto = random.uniform(3.4, 4.4) * tam
    c = P(x + 0.5 * math.cos(an), z + 0.5 * math.sin(an), y + alto)
    barra(grupo, mt('tronco'), P(x, z, y - 0.3), c, 0.5 * tam)
    centros = []
    for k in range(5):
        a, d = k * 2.4, (0 if k == 0 else 1.5) * tam
        px, pz, py = x + d * math.cos(a), z + d * math.sin(a), y + alto + random.uniform(0.8, 1.7) * tam
        barra(grupo, mt('tronco'), c, P(px, pz, py), 0.2 * tam)
        follaje_suelto(grupo, random.choice(mats_), px, pz, py, 1.45 * tam, 0.9 * tam, 2, 10, 0.5)
        centros.append((px, pz, py))
    for _ in range(tiras):
        px, pz, py = random.choice(centros); a = random.random() * 6.28; r = random.uniform(0.9, 1.6) * tam
        p0 = P(px + r * math.cos(a), pz + r * math.sin(a), py + 0.1); largo = random.uniform(1.6, 3.9) * tam
        f = V((math.cos(a), -math.sin(a), 0)); l = V((-f.y, f.x, 0)) * random.uniform(0.1, 0.22) * tam
        p1, p2 = p0 + f * 0.3 * tam - V((0, 0, largo * 0.45)), p0 + f * 0.22 * tam - V((0, 0, largo))
        mat = random.choice(mats_)
        for s in (1, -1):
            cara(grupo, mat, [p0 - l, p0 + l, p1 + l, p1 - l], hacia=f * s); cara(grupo, mat, [p1 - l, p1 + l, p2], hacia=f * s)
def bambu (grupo, x, z, y, n=14, r=1.4, alto=6.0, mats_=None):
    """Una mata de bambú: cañas que se abren y hojas en punta."""
    for _ in range(n):
        a, d = random.random() * 6.28, r * random.random() ** 0.6
        f = V((math.cos(a), math.sin(a), 0)); h = alto * random.uniform(0.6, 1.0)
        p0 = P(x, z, y) + f * d; p1 = p0 + f * 0.35 + V((0, 0, h * 0.6)); p2 = p0 + f * 1.3 + V((0, 0, h))
        mat = random.choice(mats_) if mats_ else uno('arbol', 3)
        barra(grupo, mat, p0, p1, 0.09); barra(grupo, mat, p1, p2, 0.06)
        for k in range(9):
            t = random.uniform(0.35, 1.0); b = random.random() * 6.28
            c = p0.lerp(p2, t) if t < 0.6 else p1.lerp(p2, (t - 0.6) / 0.4)
            g = V((math.cos(b), math.sin(b), -0.35)) * random.uniform(0.5, 0.9); l = V((-g.y, g.x, 0)).normalized() * 0.1
            cara(grupo, mat, [c, c + g * 0.5 + l, c + g, c + g * 0.5 - l], hacia=ARRIBA)
def roca_taihu (grupo, mat, x, z, y, alto=2.4):
    """La roca de los jardines chinos: torcida, en equilibrio y más ancha arriba."""
    h, px, pz = 0.0, x, z
    while h < alto:
        r = random.uniform(0.26, 0.44) * alto * (0.7 + 0.5 * h / alto)
        roca(grupo, mat, px, pz, y + h + r * 0.5, r, random.uniform(0.9, 1.4), 1.6)
        px += random.uniform(-0.3, 0.3) * r; pz += random.uniform(-0.3, 0.3) * r; h += r * 1.0
def tex_teja_china (nombre, color, oscuro=0.45, n=256):
    """Las canales de un tejado chino: los tubos que bajan y, atravesada, la junta de cada teja."""
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    onda = 0.5 + 0.5 * np.cos(2 * np.pi * xx / (n / 8))
    a = np.array(color, np.float32) * (oscuro + (1.2 - oscuro) * onda[..., None])
    a *= (0.82 + 0.3 * nube(n, n, 8, 8) + 0.16 * H.E.rng.random((8, 8)).astype(np.float32).repeat(n // 8, 0).repeat(n // 8, 1))[..., None]
    a[(yy % (n / 8)) < 3] *= 0.62
    return guardar(nombre, np.clip(a, 0, 1), 88)
def tex_noche (nombre, base, luz, p_luz=0.2, vertical=0.0):
    """La fachada de un rascacielos de noche, vista de lejos: plantas, ventanas sueltas y franjas de luz."""
    n = 256
    a = lienzo(n, n, base) * (0.7 + 0.6 * nube(n, n, 5, 4))[..., None]
    for f in range(32):
        enc = p_luz * random.uniform(0.2, 2.0)
        for c in range(32):
            if random.random() < enc: a[f * 8 + 2:f * 8 + 6, c * 8 + 1:c * 8 + 7] = np.array(luz) * random.uniform(0.45, 1.0)
    if vertical:
        for c in range(0, n, 64): a[:, c:c + 3] = np.array(luz) * vertical + a[:, c:c + 3] * 0.4
    return guardar(nombre, np.clip(a, 0, 1), 86)
_nave = {}
def mt_nave (que):
    """Los materiales de la nave varada, hechos la primera vez que alguien los pide."""
    if not _nave:
        _nave.update({
            'quitina': material('quitina', de_polyhaven('rock_face_03', 512, 0x2b2430, contraste=1.0), rug=0.35),
            'chapa-nave': material('chapa-nave', de_polyhaven('rusty_metal_02', 256, 0x3a3540, 0.7), rug=0.6),
            'boca-dentro': material('boca-dentro', color=(0.008, 0.045, 0.018)),
            'brillo-boca': material('brillo-boca', color=(0.04, 0.2, 0.07), emite=1.2),
            'brillo-nave': material('brillo-nave', color=(0.1, 1.0, 0.35), emite=2.0),
            'diente': material('diente', color=(0.55, 0.5, 0.38), rug=0.6)})
    return _nave[que]
def nave_boca (cx, z0, largo, ancho, alto, agua_y, n_t=16, n_a=18, rampa=True, s=-1, e="EV", ep="EP"):
    """La nave orgánica varada que traga y suelta alienz: la boca en z0 (sobre el canto del
    muelle), el casco hacia el fondo (`s`: -1, hacia -z). Nació en Marsella (20/12), que
    conserva la suya. `e`: grupo con luz; `ep`: el de lo que brilla. Sin azar."""
    QUITINA = mt_nave('quitina'); BOCA_DENTRO = mt_nave('boca-dentro'); BOCA_SUELO = mt_nave('brillo-boca'); DIENTE = mt_nave('diente')
    LUZ = mt_nave('brillo-nave'); CHAPA = mt_nave('chapa-nave')
    yb = agua_y - 0.5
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
    secs = [(z0 + s * largo * i / n_t,) + seccion(i / n_t) for i in range(n_t + 1)]
    dentro = [(z0 + s * largo * i / n_t,) + seccion(i / n_t, 0.97) for i in range(n_t + 1)]
    ay, zc = yb + 0.3 * alto, z0 + s * largo * 0.45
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
    lado(e, QUITINA, secs, 1)
    lado(ep, BOCA_DENTRO, dentro, -1)
    # el frente por debajo de la cubierta, cerrado (la boca empieza en el suelo)
    w0 = secs[0][2]
    cara(e, QUITINA, [P(cx - w0, z0, yb), P(cx + w0, z0, yb), P(cx + w0, z0, 0.0), P(cx - w0, z0, 0.0)], hacia=V((0, s, 0)), baldosa=3)
    # el suelo de dentro, encendido, hasta donde el caparazón aún es alto
    def ancho_suelo (w, ht):
        s_ = min(1.0, (-yb / ht) ** (1 / 0.8))
        return w * math.sqrt(max(0.0, 1 - s_ * s_)) ** 0.7 * 0.94
    for i in range(int(n_t * 0.85)):
        za, _, wa, ha = secs[i]
        zb, _, wb, hb = secs[i + 1]
        a, b = ancho_suelo(wa, ha), ancho_suelo(wb, hb)
        cara(ep, BOCA_SUELO, [P(cx - a, za, 0.02), P(cx + a, za, 0.02), P(cx + b, zb, 0.02), P(cx - b, zb, 0.02)], hacia=ARRIBA)
    # el borde de la boca, que brilla, y sus dientes apuntando hacia dentro
    borde = [(x, y) for x, y in secs[0][1] if y > 0.1]
    for (xa, ya), (xb, yb_) in zip(borde, borde[1:]):
        barra(ep, LUZ, P(xa, z0 - s * 0.05, ya), P(xb, z0 - s * 0.05, yb_), 0.14)
    my = sum(y for _, y in borde) / len(borde) * 0.6
    for k in range(1, len(borde) - 1, 1):
        x, y = borde[k]
        dx, dy = cx - x, my - y
        dl = math.hypot(dx, dy) or 1
        punta = P(x + dx / dl * 0.75, z0 - s * 0.45, y + dy / dl * 0.75)
        tx, ty = -dy / dl * 0.22, dx / dl * 0.22
        b1, b2, b3 = P(x + tx, z0 - s * 0.1, y + ty), P(x - tx, z0 - s * 0.1, y - ty), P(x, z0 + s * 0.35, y)
        for tri in ((b1, b2, punta), (b2, b3, punta), (b3, b1, punta)):
            cara(e, DIENTE, list(tri))
    # las costillas que brillan por fuera
    for i in range(2, n_t - 2, 3):
        z, pts, w, ht = secs[i]
        sube = [(x + (x - cx) / max(w, 0.1) * 0.06, y + 0.06) for x, y in pts if y > agua_y + 0.1]
        for (xa, ya), (xb, yb_) in zip(sube, sube[1:]):
            barra(ep, LUZ, P(xa, z, ya), P(xb, z, yb_), 0.07)
    # y los anillos de dentro, cada vez más hondos: es lo que hace que la boca
    # parezca un túnel y no una pared verde
    for i in range(2, int(n_t * 0.85), 2):
        z, pts, w, ht = dentro[i]
        anillo = [(x - (x - cx) / max(w, 0.1) * 0.06, y - 0.04) for x, y in pts if y > 0.05]
        for (xa, ya), (xb, yb_) in zip(anillo, anillo[1:]):
            barra(ep, LUZ, P(xa, z, ya), P(xb, z, yb_), 0.06)
    # tres bultos encendidos en la cresta
    for t in (0.3, 0.5, 0.7):
        z, pts, w, ht = secs[round(t * n_t)]
        top = max(y for _, y in pts)
        elipsoide(ep, LUZ, M.Translation(P(cx, z, top + 0.1)), (0.45, 0.45, 0.3))
    # la rampa, echada sobre el canto del muelle, con sus dos líneas de luz
    if not rampa:
        return
    rx = w0 - 0.8
    cara(e, CHAPA, [P(cx - rx, z0, 0.0), P(cx + rx, z0, 0.0), P(cx + rx, z0 - s * 4.2, 0.06), P(cx - rx, z0 - s * 4.2, 0.06)], hacia=ARRIBA, baldosa=3)
    cara(e, CHAPA, [P(cx - rx, z0 - s * 4.2, 0.06), P(cx + rx, z0 - s * 4.2, 0.06), P(cx + rx, z0 - s * 4.2, -0.3), P(cx - rx, z0 - s * 4.2, -0.3)], hacia=V((0, s, 0)), baldosa=3)
    for lx in (cx - rx + 0.25, cx + rx - 0.25):
        caja(ep, LUZ, lx - 0.07, lx + 0.07, min(z0, z0 - s * 4.1), max(z0, z0 - s * 4.1), 0.04, 0.12)
