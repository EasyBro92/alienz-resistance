# Levantar una ciudad desde su PLANO REAL (datos/<ciudad>.json, sacado de OpenStreetMap
# por datos/<ciudad>.mjs). Nació en lugar_lyon.py, que conserva lo suyo; aquí está lo que
# vale para cualquiera (02/01/2027, al rehacer Bombay):
#   · `recorta` y `terreno_plano`: la tierra firme, recortada por la costa de verdad;
#   · `muros`, `cubierta`: un edificio con su planta, sus vanos y su tejado;
#   · `local`, `cajon`, `pano`, `dos_aguas`: un monumento en sus propios ejes, a la
#     orientación que tiene en el plano.
import math, random
import numpy as np
from mathutils import Vector as V, Matrix as M
from mathutils.geometry import tessellate_polygon
from horneado import *
import horneado as H

def dentro_de (p, x, z):
    d, j = False, len(p) - 1
    for i in range(len(p)):
        (xi, zi), (xj, zj) = p[i], p[j]
        if (zi > z) != (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi) + xi: d = not d
        j = i
    return d
caja_de = lambda p: (min(q[0] for q in p), max(q[0] for q in p), min(q[1] for q in p), max(q[1] for q in p))
def trocea (p, paso):
    out = [p[0]]
    for a, b in zip(p, p[1:]):
        k = max(1, math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / paso))
        out += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(1, k + 1)]
    return out
def signo_de (p):
    return 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) > 0 else -1
def corrida (p, t):
    """La planta metida (t > 0) o sacada (t < 0) `t` metros, arista a arista."""
    s = signo_de(p); n = len(p); out = []
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        l1, l2 = math.hypot(b[0] - a[0], b[1] - a[1]) or 1, math.hypot(c[0] - b[0], c[1] - b[1]) or 1
        n1 = (-(b[1] - a[1]) / l1 * s, (b[0] - a[0]) / l1 * s); n2 = (-(c[1] - b[1]) / l2 * s, (c[0] - b[0]) / l2 * s)
        mx, mz = n1[0] + n2[0], n1[1] + n2[1]; m = max(0.35, (mx * mx + mz * mz) / 2)
        out.append((b[0] + mx / m * t, b[1] + mz / m * t))
    return out
def muros (grupo, mat, p, y0, y1, liso=None, vano=3.0, planta=3.0, vueltas=4, v0=0.0, alto_v=None, piso=None):
    s = signo_de(p); u = random.randint(0, 3) / 4
    for a, b in zip(p, p[1:] + p[:1]):
        l = math.hypot(b[0] - a[0], b[1] - a[1])
        if l < 0.05: continue
        d = V(((b[1] - a[1]) * s, (b[0] - a[0]) * s, 0))
        # `piso`: el muro arranca del terreno (enterrado, la luz por vértice sale negra).
        q = [P(*a, piso(*a) if piso else y0), P(*b, piso(*b) if piso else y0), P(*b, y1), P(*a, y1)]
        if liso and l < 2.2: cara(grupo, liso, q, hacia=d); continue
        n = max(1, round(l / vano)) / vueltas
        v = alto_v if alto_v else (y1 - y0) / planta / 4
        if isinstance(mat, list):                          # un bloque son varias casas: cada una, su color
            trozos = max(1, round(l / 12)); k0 = random.randrange(len(mat))
            for i in range(trozos):
                f0, f1 = i / trozos, (i + 1) / trozos; m_ = max(1, round(l / trozos / vano)) / vueltas
                e0, e1 = [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f) for f in (f0, f1)]
                cara(grupo, mat[(k0 + i * 3) % len(mat)], [P(*e0, y0), P(*e1, y0), P(*e1, y1), P(*e0, y1)], uvs=[(u, v0), (u + m_, v0), (u + m_, v0 + v), (u, v0 + v)], hacia=d)
            continue
        cara(grupo, mat, q, uvs=[(u, v0), (u + n, v0), (u + n, v0 + v), (u, v0 + v)], hacia=d)
def cubierta (grupo, mat, p, y, area, alero=0.45, pend=0.52, tapa=None, bajo=None):
    per = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(p, p[1:] + p[:1]))
    t = min(6.5, 0.9 * area / per)
    # En una planta con patios el alero de dentro se cruza consigo mismo y sale un tejado
    # negro: se mete menos hasta que cada lado siga mirando hacia donde miraba.
    def vale (q):
        return all((q[(i + 1) % len(p)][0] - q[i][0]) * (p[(i + 1) % len(p)][0] - p[i][0]) + (q[(i + 1) % len(p)][1] - q[i][1]) * (p[(i + 1) % len(p)][1] - p[i][1]) > 0 for i in range(len(p)))
    while t > 0.4 and not vale(corrida(p, t)): t *= 0.75
    fuera, arriba = corrida(p, -alero), corrida(p, t)
    for i in range(len(p)):
        j = (i + 1) % len(p)
        ca = y - 0.12 if alero > 0.3 else y
        q = [P(*fuera[i], ca), P(*fuera[j], ca), P(*arriba[j], y + t * pend), P(*arriba[i], y + t * pend)]
        l = math.hypot(p[j][0] - p[i][0], p[j][1] - p[i][1]) / 4
        cara(grupo, mat, q, uvs=[(0, 0), (l, 0), (l, t / 4), (0, t / 4)], hacia=ARRIBA)
        if alero > 0.3 and bajo:
            cara(grupo, bajo, [P(*p[i], y - 0.3), P(*p[j], y - 0.3), P(*fuera[j], y - 0.12), P(*fuera[i], y - 0.12)], hacia=ABAJO)
    techo = [P(*q, y + t * pend) for q in arriba]
    if len(techo) > 6:                                   # con entrantes, a triángulos: de una pieza sale negro
        for tri in tessellate_polygon([techo]):
            q = [techo[i] for i in tri]
            if (q[1] - q[0]).cross(q[2] - q[0]).length > 0.02: cara(grupo, tapa or mat, q, hacia=ARRIBA, baldosa=5.0)
    else: cara(grupo, tapa or mat, techo, hacia=ARRIBA, baldosa=5.0)
    return t * pend
def local (cx, cz, giro, y=0.0):
    c, s = math.cos(giro), math.sin(giro)
    return lambda a, b, h=0.0: P(cx + a * c + b * s, cz - a * s + b * c, y + h)
def cajon (grupo, mat, q, a0, a1, b0, b1, h0, h1, techo=None, vano=4.0, v=None, tapa=True):
    e = [(a0, b1), (a1, b1), (a1, b0), (a0, b0)]; c = q((a0 + a1) / 2, (b0 + b1) / 2, (h0 + h1) / 2)
    for (a, b), (d, f) in zip(e, e[1:] + e[:1]):
        l = math.hypot(d - a, f - b); pts = [q(a, b, h0), q(d, f, h0), q(d, f, h1), q(a, b, h1)]
        n = max(1, round(l / vano)) / 2
        cara(grupo, mat, pts, uvs=[(0, 0), (n, 0), (n, v or 1), (0, v or 1)], hacia=(pts[0] + pts[2]) / 2 - c)
    if tapa: cara(grupo, techo or mat, [q(*k, h1) for k in e], hacia=ARRIBA, baldosa=5.0)
def dos_aguas (grupo, mat, q, a0, a1, b0, b1, h, sube, muro=None):
    """Cumbrera a lo largo de b."""
    m = (a0 + a1) / 2
    for a, d in ((a0, -1), (a1, 1)):
        cara(grupo, mat, [q(a, b0, h), q(a, b1, h), q(m, b1, h + sube), q(m, b0, h + sube)], hacia=ARRIBA, baldosa=5.0)
    for b in (b0, b1):
        c = q(m, (b0 + b1) / 2, h)
        pts = [q(a0, b, h), q(a1, b, h), q(m, b, h + sube)]
        cara(grupo, muro or mat, pts, hacia=pts[2] - c, baldosa=8.0)

def pano (grupo, mat, q, a0, a1, b0, b1, h0, h1, vano=3.6, planta=4.6, v0=0.0, techo=None, n=4, caras='fdti'):
    """Un cuerpo de fachada en los ejes de `q`, con su textura por VANOS enteros a lo ancho y por
    metros a lo alto (`n` vanos y `n` plantas por textura). `caras`: frente, derecha, trasera, izquierda."""
    e = {'f': ((a0, b0), (a1, b0)), 'd': ((a1, b0), (a1, b1)), 't': ((a1, b1), (a0, b1)), 'i': ((a0, b1), (a0, b0))}
    c = q((a0 + a1) / 2, (b0 + b1) / 2, (h0 + h1) / 2)
    for k in caras:
        (a, b), (d, f) = e[k]
        w = max(1, round(math.hypot(d - a, f - b) / vano)) / n
        pts = [q(a, b, h0), q(d, f, h0), q(d, f, h1), q(a, b, h1)]
        cara(grupo, mat, pts, uvs=[(0, v0), (w, v0), (w, v0 + (h1 - h0) / planta / n), (0, v0 + (h1 - h0) / planta / n)], hacia=(pts[0] + pts[2]) / 2 - c)
    cara(grupo, techo or mat, [q(a0, b0, h1), q(a1, b0, h1), q(a1, b1, h1), q(a0, b1, h1)], hacia=ARRIBA, baldosa=5.0)
def recorta (p, x0, x1, z0, z1):
    """Un polígono recortado por un rectángulo."""
    for eje, lim, s in ((0, x0, 1), (0, x1, -1), (1, z0, 1), (1, z1, -1)):
        out = []
        for a, b in zip(p, p[1:] + p[:1]):
            fa, fb = s * (a[eje] - lim), s * (b[eje] - lim)
            if fa >= 0: out.append(a)
            if (fa > 0) != (fb > 0) and abs(fa - fb) > 1e-9:
                t = fa / (fa - fb); out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        p = [q for i, q in enumerate(out) if math.hypot(q[0] - out[i - 1][0], q[1] - out[i - 1][1]) > 0.02]
        if len(p) < 3: return []
    return p
def terreno_plano (grupo, tierra, xs, zs, mat_de, y=0.0):
    """La tierra firme (`tierra`: su contorno) en cuadros; `mat_de(x0, x1, z0, z1)` da (material, uv) o
    nada si ahí no va suelo. `uv`: función de (x, z). Los cortes del mapa de luz van solos."""
    xs, zs = sorted(set(list(xs) + (H.S.cortes_x or []))), sorted(set(list(zs) + (H.S.cortes_z or [])))
    for x0, x1 in zip(xs, xs[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            que = mat_de(x0, x1, z0, z1)
            p = recorta(tierra, x0, x1, z0, z1) if que else []
            if not p: continue
            mat, uv = que
            tris = [range(4)] if len(p) == 4 and abs((x1 - x0) * (z1 - z0) - abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))) / 2) < 0.01 else tessellate_polygon([[V((a, b, 0)) for a, b in p]])
            for t in tris:
                e = [p[i] for i in t]
                if len(e) == 3 and abs((e[1][0] - e[0][0]) * (e[2][1] - e[0][1]) - (e[2][0] - e[0][0]) * (e[1][1] - e[0][1])) < 0.002: continue
                cara(grupo, mat, [P(a, b, y(a, b) if callable(y) else y) for a, b in e], uvs=[uv(a, b) for a, b in e], hacia=ARRIBA)
def a_la_linea (X, Z, p):
    """La distancia de cada punto (matrices) a una línea quebrada."""
    d = np.full(X.shape, 1e9, np.float32)
    for (ax, az), (bx, bz) in zip(p, p[1:]):
        l2 = max(1e-6, (bx - ax) ** 2 + (bz - az) ** 2)
        t = np.clip(((X - ax) * (bx - ax) + (Z - az) * (bz - az)) / l2, 0, 1)
        d = np.minimum(d, np.hypot(X - ax - (bx - ax) * t, Z - az - (bz - az) * t))
    return d
def dentro_np (X, Z, p):
    """Cuáles de esos puntos (matrices, de una rejilla regular) caen dentro del polígono."""
    d = np.zeros(X.shape, bool)
    c = caja_de(p); v = slice(*np.searchsorted(Z[:, 0], c[2:])), slice(*np.searchsorted(X[0], c[:2]))   # solo su ventana
    if v[0].start >= v[0].stop or v[1].start >= v[1].stop: return d
    x, z, e = X[v], Z[v], d[v]
    for (xi, zi), (xj, zj) in zip(p, p[1:] + p[:1]):
        if zi != zj: e ^= ((zi > z) != (zj > z)) & (x < (xj - xi) * (z - zi) / (zj - zi) + xi)
    return d
def a_las_lineas (X, Z, lineas, hasta=12.0):
    """La distancia a la más cercana de MUCHAS líneas, exacta hasta `hasta` metros y lejos de ahí
    un número grande: cada tramo solo mira su ventana (X y Z, de una rejilla regular: con las 385
    calles de Bombay, de dos minutos a dos segundos)."""
    d = np.full(X.shape, 99.0, np.float32)
    xs, zs = X[0], Z[:, 0]
    def ventana (x0, x1, z0, z1):
        return slice(*np.searchsorted(zs, (z0 - hasta, z1 + hasta))), slice(*np.searchsorted(xs, (x0 - hasta, x1 + hasta)))
    for p in lineas:
        for a, b in zip(p, p[1:]):
            v = ventana(min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]))
            if v[0].start < v[0].stop and v[1].start < v[1].stop: d[v] = np.minimum(d[v], a_la_linea(X[v], Z[v], (a, b)))
    return d

# ------------------------------------------------------------------------------
# PIELES: todas las fachadas de un sitio en UNA imagen, cada vano en su celda y dibujado en
# metros (nació en San Basilio; aquí, con el reparto automático, desde Seattle, 02/01/2027).
#   PI = Pieles(1536, 1536, fondo); v, X, Y = PI.celda('arco', 4.6, 4.8)  → se pinta sobre v
#   MAT = material('pieles', PI.guardar('pieles'))
#   fachada('C', MAT, PI, a, b, [('bajo', 4.2), ('arco', 4.8)], 4.6, fuera)
# ------------------------------------------------------------------------------
class Pieles:
    def __init__ (self, W, Hh, fondo=(0.5, 0.5, 0.5), k=72.0):
        self.W, self.Hh, self.k, self.cel, self.ancho = W, Hh, k, {}, {}
        self.a = np.zeros((Hh, W, 3), np.float32); self.a[:] = fondo
        self.x = self.y = self.fila = 0
    def celda (self, n, an, al, k=None, fondo=None):
        """Un vano de `an` × `al` metros: devuelve (trozo de imagen, X centrada, Y desde abajo)."""
        k = k or self.k; w, h = int(round(an * k)), int(round(al * k))
        if self.x + w > self.W: self.x, self.y, self.fila = 0, self.y + self.fila + 2, 0
        if self.y + h > self.Hh: raise SystemExit(f'Pieles: no cabe {n} ({self.y + h} de {self.Hh})')
        x, y = self.x, self.y; self.x += w + 2; self.fila = max(self.fila, h)
        self.cel[n] = ((x + 1) / self.W, 1 - (y + h - 1) / self.Hh, (x + w - 1) / self.W, 1 - (y + 1) / self.Hh); self.ancho[n] = an
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); v = self.a[y:y + h, x:x + w]
        if fondo is not None: v[:] = fondo if not isinstance(fondo, np.ndarray) else np.tile(fondo, (h // fondo.shape[0] + 1, w // fondo.shape[1] + 1, 1))[:h, :w]
        return v, (xx + 0.5) / w * an - an / 2, al - (yy + 0.5) / h * al
    def uvs (self, n, f0=0.0, f1=1.0, h0=0.0, h1=1.0):
        u0, v0, u1, v1 = self.cel[n]; U, W = (lambda f: u0 + (u1 - u0) * f), (lambda f: v0 + (v1 - v0) * f)
        return [(U(f0), W(h0)), (U(f1), W(h0)), (U(f1), W(h1)), (U(f0), W(h1))]
    def guardar (self, nombre, calidad=88):
        return guardar(nombre, np.clip(self.a, 0, 1), calidad)
def en_arco (X, Y, cx, y0, arr, m):
    """Dentro de un vano de arco de medio punto: de y0 al arranque `arr`, de medio ancho m."""
    return (np.abs(X - cx) < m) & (Y > y0) & ((Y < arr) | (np.hypot(X - cx, Y - arr) < m))
def en_caja (X, Y, x0, x1, y0, y1): return (X > x0) & (X < x1) & (Y > y0) & (Y < y1)
def de_frente (a, b, fuera):
    """(a, b) puestos de izquierda a derecha para quien mira la fachada, o los letreros salen del revés."""
    q = P(*b) - P(*a); return (a, b) if q.dot((-fuera).cross(V((0, 0, 1)))) > 0 else (b, a)
def fachada (grupo, mat, pi, a, b, niveles, ancho, fuera, y0=0.0, salta=()):
    """Un lienzo entre (x, z) a y b: por cada nivel (celda, alto) una fila de vanos enteros. Si la
    celda es una lista, se van turnando. `salta`: vanos del primer nivel que no se ponen."""
    a, b = de_frente(a, b, fuera); l = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, round(l / ancho)); y = y0
    for k, (cel, alto) in enumerate(niveles):
        for i in range(n):
            if k == 0 and i in salta: continue
            p, q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (i / n, (i + 1) / n)]
            cara(grupo, mat, [P(*p, y), P(*q, y), P(*q, y + alto), P(*p, y + alto)], uvs=pi.uvs(cel if isinstance(cel, str) else cel[i % len(cel)]), hacia=fuera)
        y += alto
    return y
def lados_de (planta):
    """Cada arista de una planta con su dirección hacia fuera."""
    s = signo_de(planta)
    for a, b in zip(planta, planta[1:] + planta[:1]):
        if math.hypot(b[0] - a[0], b[1] - a[1]) > 0.05: yield a, b, (P((b[1] - a[1]) * s, -(b[0] - a[0]) * s) - P(0, 0)).normalized()
# ------------------------------------------------------------------------------
# LETRAS de verdad: un rótulo hecho con una letra del sistema, con su canto.
# ------------------------------------------------------------------------------
_fuentes = {}
def rotulo (grupo, mat, cadena, m4, alto, ancho=None, grueso=0.1, canto=None, g_canto=None, letra='arialbd.ttf', fino=2):
    """`cadena` centrada en el origen de m4 (x a la derecha, z hacia arriba, de cara a quien la lee, que
    está en -y), con `alto` metros de mayúscula. `canto`: el material del grosor. Devuelve el ancho."""
    if letra not in _fuentes: _fuentes[letra] = bpy.data.fonts.load('C:/Windows/Fonts/' + letra)
    cu = bpy.data.curves.new('rotulo', 'FONT'); cu.body = cadena; cu.font = _fuentes[letra]; cu.size = 1.0; cu.resolution_u = fino
    o = bpy.data.objects.new('rotulo', cu); bpy.context.collection.objects.link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    vs = [v.co.copy() for v in me.vertices]; x0, x1 = min(v.x for v in vs), max(v.x for v in vs); y0, y1 = min(v.y for v in vs), max(v.y for v in vs)
    ky = alto / (y1 - y0); kx = ancho / (x1 - x0) if ancho else ky
    q = lambda v, d: m4 @ V(((v.x - (x0 + x1) / 2) * kx, -d, (v.y - y0) * ky))
    frente = m4.to_3x3() @ V((0, -1, 0)); borde = {}; vistas = set()
    for p in me.polygons:
        i = list(p.vertices); clave = frozenset((round(vs[k].x, 4), round(vs[k].y, 4)) for k in i)
        if clave in vistas: continue
        vistas.add(clave); pts = [q(vs[k], grueso) for k in i]
        if len(pts) == 3 and (pts[1] - pts[0]).cross(pts[2] - pts[0]).length < 1e-7: continue
        cara(grupo, mat, pts, hacia=frente)
        for a, b in zip(i, i[1:] + i[:1]): borde.setdefault(frozenset((a, b)), []).append((a, b, p.center.copy()))
    if canto:
        for l in borde.values():
            if len(l) != 1: continue
            a, b, c = l[0]; m = (vs[a] + vs[b]) / 2 - c
            cara(g_canto or grupo, canto, [q(vs[a], grueso), q(vs[b], grueso), q(vs[b], 0.0), q(vs[a], 0.0)], hacia=m4.to_3x3() @ V((m.x, 0, m.y)))
    bpy.data.objects.remove(o); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me)
    return (x1 - x0) * kx
