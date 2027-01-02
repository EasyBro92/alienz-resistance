# Vehículos con forma de vehículo (23/12/2026).
#
# Isidro: «los coches y algunos objetos son muy básicos», y luego «en cada mapa mejora los
# efectos, el agua, los vehículos, los animales». Eran cajas. Aquí la carrocería sale de un
# perfil por estaciones a lo largo del coche (alto de capó, de cintura y de techo, y ancho
# de cada una), con pasos de rueda recortados, pilares, lunas en dos tonos (arriba reflejan
# el cielo), llantas de radios, faros, pilotos, parrilla, matrícula y retrovisores.
#
#   auto(grupo, x, z, giro, y, tipo, chapa, …)   ~330 caras; 'utilitario', 'berlina',
#                                                'todoterreno', 'furgoneta'
#   autobus(grupo, x, z, giro, y, …)             12 m
#   escuter(grupo, x, z, giro, y, …)
#   sencillo(grupo, x, z, giro, y, chapa)       70 caras, para los que no se ven de cerca
#   `quemado=True`: sin lunas, con la chapa oxidada y hundida.
#
# En local, el morro mira a +Y (`b`), `a` es a lo ancho y `c` lo alto. NO GASTAN el azar
# del guion: quien los llama elige color y tipo, y así un mapa ya hecho sale igual.

import math
from horneado import *
import horneado as H

def liso (nombre, color, rug=0.5, **k):
    return material(nombre, color=color, rug=rug, **k)
# En LINEAL. Como un aparcamiento de verdad: mucho blanco, gris y negro.
PINTURAS = [(0.72, 0.72, 0.70), (0.30, 0.31, 0.33), (0.035, 0.037, 0.042), (0.13, 0.14, 0.15), (0.62, 0.62, 0.61), (0.025, 0.06, 0.16),
            (0.33, 0.022, 0.018), (0.09, 0.13, 0.12), (0.46, 0.44, 0.39), (0.05, 0.14, 0.27)]
def pintura (i):
    i %= len(PINTURAS)
    return liso(f'auto-chapa-{i}', PINTURAS[i], 0.35)
_g = lambda: liso('auto-goma', (0.012, 0.012, 0.013), 0.95)
_n = lambda: liso('auto-negro', (0.022, 0.023, 0.025), 0.7)
_ll = lambda: liso('auto-llanta', (0.36, 0.37, 0.38), 0.4)
_l0 = lambda: liso('auto-luna', (0.018, 0.026, 0.032), 0.1)
_l1 = lambda: liso('auto-luna-alta', (0.075, 0.115, 0.15), 0.1)
_f = lambda: liso('auto-faro', (0.78, 0.80, 0.80), 0.2)
_p = lambda: liso('auto-piloto', (0.36, 0.012, 0.010), 0.3)
_m = lambda: liso('auto-matricula', (0.74, 0.74, 0.70), 0.6)
_q = lambda: liso('auto-calcinado', (0.028, 0.024, 0.021), 0.95)
_o = lambda: liso('auto-oxido', (0.16, 0.070, 0.032), 0.95)

# (largo/2, ancho/2, radio de rueda, eje delantero, eje trasero, suelo)
# perfil: [(b, alto de la chapa)] del morro a la cola, sin la cabina
# cabina: base y techo de luna delantera, techo y base de la trasera, alto de cintura y de techo
TIPOS = {
    'utilitario': dict(L=2.02, W=0.87, r=0.31, ejes=(1.27, -1.24), chapa=[(2.02, 0.56), (1.93, 0.70), (1.55, 0.83), (0.98, 0.93), (-1.72, 0.97), (-1.97, 0.90), (-2.02, 0.62)],
                       cab=(1.02, 0.34, -1.35, -1.82), techo=1.48, pilares=(-0.28, -1.12)),
    'berlina': dict(L=2.32, W=0.90, r=0.32, ejes=(1.42, -1.38), chapa=[(2.32, 0.54), (2.22, 0.67), (1.75, 0.81), (1.02, 0.90), (-1.55, 0.95), (-2.15, 0.93), (-2.32, 0.64)],
                    cab=(1.05, 0.28, -0.98, -1.68), techo=1.43, pilares=(-0.30, -1.10)),
    'todoterreno': dict(L=2.25, W=0.94, r=0.37, ejes=(1.38, -1.34), chapa=[(2.25, 0.66), (2.18, 0.88), (1.75, 1.00), (1.10, 1.06), (-1.95, 1.10), (-2.20, 1.04), (-2.25, 0.72)],
                        cab=(1.12, 0.52, -1.68, -2.05), techo=1.70, pilares=(-0.22, -1.25)),
    'furgoneta': dict(L=2.50, W=0.96, r=0.34, ejes=(1.66, -1.45), chapa=[(2.50, 0.62), (2.42, 0.90), (2.10, 1.06), (1.62, 1.18), (-2.44, 1.20), (-2.48, 1.10), (-2.50, 0.66)],
                      cab=(1.66, 0.98, -2.36, -2.46), techo=1.98, pilares=(0.05, None)),
}
def _interp (tabla, b):
    for (b0, c0), (b1, c1) in zip(tabla, tabla[1:]):
        if b1 <= b <= b0:
            return c1 + (c0 - c1) * (b - b1) / (b0 - b1 or 1)
    return tabla[0][1] if b > tabla[0][0] else tabla[-1][1]

class _Pieza:
    """Echa caras en coordenadas del vehículo, siempre mirando hacia fuera."""
    def __init__ (s, grupo, m4):
        s.g, s.m, s.r = grupo, m4, m4.to_3x3()
        s.redonda = True
    def cara (s, mat, pts, hacia=None):
        c = V((sum(p[0] for p in pts), sum(p[1] for p in pts), sum(p[2] for p in pts))) / len(pts)
        d = V(hacia) if hacia else V((c.x, 0, c.z - 0.6))
        f = cara(s.g, mat, [s.m @ V(p) for p in pts], hacia=_sin_giro(s.r @ d))
        f.smooth = s.redonda
        return f
    def placa (s, mat, b, a0, a1, c0, c1, delante):
        d = 0.012 if delante else -0.012
        s.cara(mat, [(a0, b + d, c0), (a1, b + d, c0), (a1, b + d, c1), (a0, b + d, c1)], (0, 1 if delante else -1, 0))
    def rueda (s, a, b, r, ancho=0.21, quemada=False):
        lado = 1 if a > 0 else -1
        m = s.m @ M.Translation(V((a, b, r))) @ M.Rotation(math.pi / 2 * lado, 4, 'Y')
        goma, llanta = (_q(), _o()) if quemada else (_g(), _ll())
        torno(s.g, goma, m, [(r * 0.62, -ancho / 2), (r * 0.95, -ancho / 2), (r, -ancho * 0.3), (r, ancho * 0.3), (r * 0.95, ancho / 2), (r * 0.66, ancho / 2)], lados=16, tapas=(False, False))
        torno(s.g, _n(), m, [(r * 0.68, ancho * 0.18), (0.01, ancho * 0.18)], lados=12, tapas=(False, False))
        aro = lambda k, q, t: s.m @ (V((a + lado * (ancho / 2 * t), b + r * q * math.cos(k), r + r * q * math.sin(k))))
        d = _sin_giro(s.r @ V((lado, 0, 0)))
        for i in range(5):                                      # los radios
            k = 2 * math.pi * i / 5 + 0.3
            cara(s.g, llanta, [aro(k - 0.5, 0.17, 0.8), aro(k + 0.5, 0.17, 0.8), aro(k + 0.17, 0.66, 0.95), aro(k - 0.17, 0.66, 0.95)], hacia=d)
        cara(s.g, llanta, [aro(2 * math.pi * i / 10 + 0.1, 0.2, 0.86) for i in range(10)], hacia=d)

# Lo que jugando se ve a menos de veinte metros del eje merece las trescientas caras.
de_cerca = lambda x, z: abs(x) < 20 and -75 < z < 24
def tipo_de (x, z):
    return ('utilitario', 'berlina', 'utilitario', 'todoterreno', 'furgoneta', 'berlina', 'utilitario')[int(abs(x * 7 + z * 3)) % 7]
def _sin_giro (d):
    """`cara` gira lo que recibe si el mapa está dado la vuelta; lo nuestro ya viene girado por `en`."""
    return H._girado(d)

def auto (grupo, x, z, giro=0.0, y=0.0, tipo='utilitario', chapa=None, quemado=False, taxi=None, vuelco=(0.0, 0.0)):
    t = TIPOS[tipo]; L, W, r = t['L'], t['W'], t['r']
    e = _Pieza(grupo, en(x, z, y, giro, vuelco))
    chapa = _q() if quemado else (chapa or pintura(int(abs(x * 7 + z * 3))))
    alta = _o() if quemado else chapa
    ancho = lambda b: W * (1 - 0.13 * (abs(b) / L) ** 7)        # las esquinas, redondeadas vistas desde arriba
    suelo = 0.20 if r < 0.35 else 0.27
    arco = r + 0.065
    def bajo (b):
        for ej in t['ejes']:
            if abs(b - ej) < arco:
                return max(suelo, r + math.sqrt(arco * arco - (b - ej) ** 2))
        return suelo
    # Estaciones: puntas, los dos arcos y las del perfil.
    bs = {L, -L, L * 0.985, -L * 0.985} | {b for b, _ in t['chapa']}
    for ej in t['ejes']:
        bs |= {ej + arco * math.cos(math.pi * k / 7) * 0.999 for k in range(8)} | {ej + arco + 0.004, ej - arco - 0.004}
    bs |= {0.5, 0.0, -0.45}
    bs = sorted((b for b in bs if abs(b) <= L), reverse=True)
    hunde = (lambda b: 0.10 * math.sin(b * 3.1) ** 2 if abs(b) < L * 0.9 else 0) if quemado else (lambda b: 0)
    filas = []
    for b in bs:
        c = _interp(t['chapa'], b) - hunde(b); w = ancho(b); lo = min(bajo(b), c - 0.05); md = max(lo + 0.02, c * 0.60)
        filas.append([(w * 0.975, b, lo), (w, b, md), (w * 0.985, b, c - 0.055), (w * 0.93, b, c - 0.008), (w * 0.5, b, c + 0.022), (0.0, b, c + 0.03)])
    for f0, f1 in zip(filas, filas[1:]):
        for k in range(5):
            for s in (1, -1):
                pts = [(p[0] * s, p[1], p[2]) for p in (f0[k], f1[k], f1[k + 1], f0[k + 1])]
                e.cara(chapa if k < 3 else alta, pts, (s, 0, 0.05) if k < 3 else (s * 0.05, 0, 1))
    for f, d in ((filas[0], 1), (filas[-1], -1)):               # morro y cola
        cont = [(p[0], p[1], p[2]) for p in f] + [(-p[0], p[1], p[2]) for p in f[-2::-1]]
        e.cara(chapa, cont, (0, d, 0))
    w = ancho(L); c0 = t['chapa'][0][1]; c9 = t['chapa'][-1][1]
    e.redonda = False
    # Los pasos de rueda por dentro, los bajos y el faldón.
    e.cara(_n(), [(-W * 0.9, L * 0.95, suelo + 0.02), (W * 0.9, L * 0.95, suelo + 0.02), (W * 0.9, -L * 0.95, suelo + 0.02), (-W * 0.9, -L * 0.95, suelo + 0.02)], (0, 0, -1))
    for ej in t['ejes']:
        for s in (1, -1):
            e.cara(_n(), [(s * W * 0.68, ej - arco, suelo), (s * W * 0.68, ej + arco, suelo), (s * W * 0.68, ej + arco, r + arco), (s * W * 0.68, ej - arco, r + arco)], (s, 0, 0))
            e.rueda(s * (W - 0.10), ej, r * (0.8 if quemado else 1), quemada=quemado)
    # Parachoques, parrilla, matrículas, faros y pilotos.
    e.placa(_n(), L, -w * 0.86, w * 0.86, 0.21, 0.36, True); e.placa(_n(), -L, -w * 0.86, w * 0.86, 0.23, 0.38, False)
    e.placa(_n(), L, -w * 0.42, w * 0.42, c0 - 0.15, c0 - 0.045, True)
    if not quemado:
        e.placa(_m(), L + 0.012, -0.24, 0.24, 0.38, 0.47, True); e.placa(_m(), -L - 0.012, -0.24, 0.24, 0.45, 0.54, False)
        b1, cf = t['chapa'][1]; bz, cz = t['chapa'][-2]
        for s in (1, -1):
            wf, wz = ancho(b1), ancho(bz)
            e.cara(_f(), [(s * w * 0.50, L + 0.008, c0 - 0.10), (s * w * 1.004, L + 0.008, c0 - 0.09), (s * w * 1.0, L + 0.004, c0 + 0.02), (s * w * 0.55, L + 0.006, c0 + 0.005)], (0, 1, 0.2))
            e.cara(_f(), [(s * (w * 1.01), L, c0 - 0.09), (s * (wf * 1.012), b1 - 0.16, c0 - 0.02), (s * (wf * 1.012), b1 - 0.16, c0 + 0.055), (s * (w * 1.01), L, c0 + 0.02)], (s, 0.2, 0))
            e.cara(_p(), [(s * w * 0.58, -L - 0.008, c9 - 0.10), (s * w * 1.004, -L - 0.008, c9 - 0.10), (s * w * 1.0, -L - 0.004, c9 + 0.03), (s * w * 0.62, -L - 0.006, c9 + 0.03)], (0, -1, 0.1))
            e.cara(_p(), [(s * w * 1.012, -L, c9 - 0.10), (s * wz * 1.012, bz + 0.10, c9 - 0.02), (s * wz * 1.012, bz + 0.10, c9 + 0.09), (s * w * 1.012, -L, c9 + 0.03)], (s, -0.2, 0))
    # La cabina.
    b0, b1, b2, b3 = t['cab']; ct = t['techo'] - (0.13 if quemado else 0)
    ch = lambda b: _interp(t['chapa'], b) - hunde(b) - 0.004
    wa, wt = W * 0.91, W * 0.735
    A, B, C, D = (wa, b0, ch(b0) + 0.01), (wt, b1, ct), (wt, b2, ct), (wa, b3, ch(b3) + 0.01)
    mez = lambda p, q, k: tuple(p[i] + (q[i] - p[i]) * k for i in range(3))
    esp = lambda p: (-p[0], p[1], p[2])
    mete = lambda p, k=0.008: (p[0] + (k if p[0] > 0 else -k), p[1], p[2])
    # techo, abombado
    tt = []
    for k in range(5):
        b = b1 + 0.02 + (b2 - b1 - 0.04) * k / 4; al = 0.035 * math.sin(math.pi * (k + 0.6) / 5.2) - (0.10 * math.sin(math.pi * k / 4) if quemado else 0)
        tt.append([(wt, b, ct), (wt * 0.6, b, ct + 0.02 + al), (0, b, ct + 0.026 + al), (-wt * 0.6, b, ct + 0.02 + al), (-wt, b, ct)])
    e.redonda = True
    for f0, f1 in zip(tt, tt[1:]):
        for k in range(4):
            e.cara(alta, [f0[k], f1[k], f1[k + 1], f0[k + 1]], (0, 0, 1))
    e.redonda = False
    if quemado:                                                 # solo los montantes, y dentro, a oscuras
        for s in (1, -1):
            f = (lambda p: p) if s > 0 else esp
            for p, q in ((A, B), (D, C), ((wa, t['pilares'][0], ch(t['pilares'][0])), (wt, t['pilares'][0] - 0.05, ct))):
                barra(e.g, _q(), e.m @ V(f(p)), e.m @ V(f(q)), 0.07)
        e.cara(_n(), [(wa * 0.95, b0, ch(b0) + 0.035), (-wa * 0.95, b0, ch(b0) + 0.035), (-wa * 0.95, b3, ch(b3) + 0.035), (wa * 0.95, b3, ch(b3) + 0.035)], (0, 0, 1))
        for b in (b1 - 0.25, b2 + 0.35):                        # los muelles de los asientos
            for s in (1, -1):
                e.cara(_o(), [(s * 0.2, b, ch(b)), (s * 0.62, b, ch(b)), (s * 0.60, b - 0.12, ct - 0.18), (s * 0.24, b - 0.12, ct - 0.18)], (0, 1, 0.1))
        return
    for (p, q, d) in ((A, B, 1), (D, C, -1)):                   # parabrisas y luneta, con su marco
        e.cara(chapa, [p, esp(p), esp(q), q], (0, d, 0.6))
        pl = lambda a, k: (a * (p[0] + (q[0] - p[0]) * k), p[1] + (q[1] - p[1]) * k + 0.010 * d, p[2] + (q[2] - p[2]) * k + 0.010)
        if tipo == 'furgoneta' and d < 0: continue
        for k0, k1, mat in ((0.05, 0.55, _l0()), (0.55, 0.95, _l1())):
            e.cara(mat, [pl(0.90, k0), pl(-0.90, k0), pl(-0.90, k1), pl(0.90, k1)], (0, d, 0.6))
    for s in (1, -1):                                           # los costados: chapa y, encima, las ventanillas
        f = (lambda p: p) if s > 0 else esp
        e.cara(chapa, [f(A), f(B), f(C), f(D)], (s, 0, 0.3))
        arr = lambda b, k: mez((wa, b, ch(b) + 0.01), (wt, b, ct), k)
        cortes = [None] + [b for b in t['pilares'] if b is not None] + [None]
        fin = t['pilares'][0] if tipo == 'furgoneta' else None
        for i in range(len(cortes) - 1):
            if fin is not None and i > 0: break
            for k0, k1, mat in ((0.07, 0.55, _l0()), (0.55, 0.90, _l1())):
                izq = lambda k: (mez(A, B, k)[1] - 0.11) if cortes[i] is None else cortes[i] - 0.035
                der = lambda k: (mez(D, C, k)[1] + 0.11) if cortes[i + 1] is None else cortes[i + 1] + 0.035
                if izq(k1) - der(k1) < 0.05: continue
                e.cara(mat, [f(mete(arr(izq(k0), k0))), f(mete(arr(der(k0), k0))), f(mete(arr(der(k1), k1))), f(mete(arr(izq(k1), k1)))], (s, 0, 0.3))
        # juntas de las puertas, tirador y retrovisor
        for b in (b0 - 0.10, t['pilares'][0], t['pilares'][1] or t['pilares'][0] - 1.15):
            if min(abs(b - ej) for ej in t['ejes']) < arco: b = t['ejes'][1] + arco + 0.03
            wb = ancho(b) + 0.004
            e.cara(_n(), [(s * wb * 0.985, b - 0.008, suelo + 0.08), (s * wb * 0.985, b + 0.008, suelo + 0.08), (s * wb, b + 0.008, ch(b) - 0.06), (s * wb, b - 0.008, ch(b) - 0.06)], (s, 0, 0))
        b = t['pilares'][0] + 0.13
        e.cara(_n(), [(s * (W + 0.012), b - 0.09, ch(b) - 0.17), (s * (W + 0.012), b + 0.09, ch(b) - 0.17), (s * (W + 0.012), b + 0.09, ch(b) - 0.14), (s * (W + 0.012), b - 0.09, ch(b) - 0.14)], (s, 0, 0))
        cubo(e.g, chapa, e.m @ V((s * (W + 0.085), b0 - 0.27, ch(b0) + 0.09)), (0.17, 0.09, 0.12), giro)
    if taxi:
        cubo(e.g, taxi, e.m @ V((0, (b1 + b2) / 2, ct + 0.12)), (0.42, 0.18, 0.14), giro)

def sencillo (grupo, x, z, giro=0.0, y=0.0, chapa=None):
    e = _Pieza(grupo, en(x, z, y, giro)); q = lambda a, b, c: e.m @ V((a, b, c)); r3 = e.m.to_3x3()
    chapa = chapa or pintura(int(abs(x * 7 + z * 3)))
    L, W, h1, h2 = 2.1, 0.88, 0.82, 1.42
    perfil = [(-L, 0.28), (-L, h1 * 0.94), (-L * 0.9, h1 + 0.06), (L * 0.5, h1 + 0.03), (L * 0.95, h1 * 0.84), (L, 0.5), (L * 0.96, 0.28)]
    cab = [(-L * 0.82, h1 + 0.05), (-L * 0.58, h2), (L * 0.16, h2), (L * 0.48, h1 + 0.03)]
    wa = lambda c: W if c < 1.0 else W * 0.82
    for s in (-1, 1):
        cara(grupo, chapa, [q(s * W, b, c) for b, c in perfil], hacia=_sin_giro(r3 @ V((s, 0, 0))))
        cara(grupo, _l1(), [q(s * wa(c), b, c) for b, c in cab], hacia=_sin_giro(r3 @ V((s, 0, 0.3))))
        for b in (-L * 0.6, L * 0.62):
            torno(grupo, _g(), e.m @ M.Translation(V((s * (W - 0.12), b, 0.32))) @ M.Rotation(math.pi / 2, 4, 'Y'), [(0.32, -0.12), (0.32, 0.14)], lados=9)
    for (b0, c0), (b1, c1) in zip(perfil, perfil[1:]):
        cara(grupo, chapa, [q(-W, b0, c0), q(W, b0, c0), q(W, b1, c1), q(-W, b1, c1)], hacia=_sin_giro(r3 @ V((0, (1 if b0 > 0 else -1) * (2 if abs(b1 - b0) < 0.25 else 0.1), 1))))
    for i, ((b0, c0), (b1, c1)) in enumerate(zip(cab, cab[1:])):
        cara(grupo, chapa if i == 1 else _l1(), [q(-wa(c0), b0, c0), q(wa(c0), b0, c0), q(wa(c1), b1, c1), q(-wa(c1), b1, c1)], hacia=_sin_giro(r3 @ V((0, (-1, 0, 1)[i], 0.6))))

def autobus (grupo, x, z, giro=0.0, y=0.0, chapa=None, franja=None, quemado=False, largo=12.0, vuelco=(0.0, 0.0)):
    e = _Pieza(grupo, en(x, z, y, giro, vuelco)); e.redonda = False
    chapa = _q() if quemado else (chapa or pintura(0)); franja = _o() if quemado else (franja or pintura(5))
    L, W, h = largo / 2, 1.27, 3.05
    # Sección con el techo y los bajos redondeados, corrida de punta a punta.
    sec = [(W * 0.96, 0.32), (W, 0.45), (W, 1.02), (W, 1.22), (W * 0.985, 2.62), (W * 0.95, h - 0.16), (W * 0.82, h - 0.03), (0.0, h + 0.04)]
    pt = lambda k, b, f=1.0: (sec[k][0] * f, b, sec[k][1])
    est = [(L, 0.955), (L - 0.10, 1.0), (-L + 0.10, 1.0), (-L, 0.955)]
    for (b0, f0), (b1, f1) in zip(est, est[1:]):
        for k in range(len(sec) - 1):
            for s in (1, -1):
                q = [pt(k, b0, f0), pt(k, b1, f1), pt(k + 1, b1, f1), pt(k + 1, b0, f0)]
                mat = franja if k == 2 or (quemado and k > 4) else chapa
                e.cara(mat, [(p[0] * s, p[1], p[2]) for p in q], (s, 0, 0) if k < 5 else (0.2 * s, 0, 1))
    for b, d in ((L, 1), (-L, -1)):
        c = [pt(k, b, 0.955) for k in range(len(sec))]
        e.cara(chapa, c + [(-p[0], p[1], p[2]) for p in c[-2::-1]], (0, d, 0))
        w = W * 0.955
        if quemado: e.placa(_n(), b, -w * 0.9, w * 0.9, 1.25, 2.65, d > 0); continue
        e.placa(_l0(), b, -w * 0.93, w * 0.93, 1.18, 2.0, d > 0); e.placa(_l1(), b, -w * 0.93, w * 0.93, 2.0, 2.55, d > 0)
        e.placa(_n(), b, -w * 0.75, w * 0.75, 2.64, 2.86, d > 0)
        if d > 0: e.placa(liso('auto-rotulo', (0.9, 0.42, 0.04)), b + 0.012, -w * 0.55, w * 0.55, 2.69, 2.81, True)
        e.placa(_n(), b, -w * 0.9, w * 0.9, 0.36, 0.52, d > 0); e.placa(_m(), b + 0.012 * d, -0.26, 0.26, 0.60, 0.71, d > 0)
        for s in (1, -1): e.placa(_f() if d > 0 else _p(), b, min(s * 0.70, s * 1.10), max(s * 0.70, s * 1.10), 0.66, 0.86, d > 0)
    ejes = (L - 2.7, -L + 3.2)
    n = max(4, round((largo - 1.0) / 1.45)); paso = (largo - 0.9) / n
    for s in (1, -1):
        for i in range(n):
            b0 = L - 0.45 - paso * i - 0.05; b1 = b0 - paso + 0.10
            puerta = s < 0 and i in (0, n // 2)
            lo = 0.45 if puerta else 1.30
            pa = lambda b, c, k=0.010: (s * (W - max(0, c - 1.22) * 0.0135 + k), b, c)
            if quemado:
                e.cara(_n(), [pa(b0, lo), pa(b1, lo), pa(b1, 2.5), pa(b0, 2.5)], (s, 0, 0)); continue
            e.cara(_l0(), [pa(b0, lo), pa(b1, lo), pa(b1, 1.95), pa(b0, 1.95)], (s, 0, 0))
            e.cara(_l1(), [pa(b0, 1.95), pa(b1, 1.95), pa(b1, 2.5), pa(b0, 2.5)], (s, 0, 0))
            if puerta:
                bm = (b0 + b1) / 2; e.cara(chapa, [pa(bm - 0.03, lo, 0.02), pa(bm + 0.03, lo, 0.02), pa(bm + 0.03, 2.5, 0.02), pa(bm - 0.03, 2.5, 0.02)], (s, 0, 0))
        for ej in ejes:
            arco = [(s * (W + 0.014), ej + 0.64 * math.cos(math.pi * k / 8), 0.40 + 0.64 * math.sin(math.pi * k / 8)) for k in range(9)]
            e.cara(_n(), arco, (s, 0, 0))
            e.rueda(s * (W - 0.10), ej, 0.48, 0.28, quemado)
        if not quemado: cubo(grupo, _n(), e.m @ V((s * (W + 0.16), L + 0.12, 2.2)), (0.16, 0.10, 0.42), giro)
    cubo(grupo, chapa, e.m @ V((0, -L * 0.25, h + 0.13)), (1.5, 2.6, 0.22), giro)

def escuter (grupo, x, z, giro=0.0, y=0.0, chapa=None, caida=False):
    m4 = en(x, z, y + (0.22 if caida else 0), giro, (0.0, 1.3 if caida else 0.16)); q = lambda a, b, c: m4 @ V((a, b, c))
    chapa = chapa or pintura(int(abs(x * 5 + z * 11))); n = _n()
    for b in (-0.58, 0.64):
        mr = m4 @ M.Translation(V((0, b, 0.24))) @ M.Rotation(math.pi / 2, 4, 'Y')
        torno(grupo, _g(), mr, [(0.15, -0.055), (0.225, -0.05), (0.24, 0), (0.225, 0.05), (0.15, 0.055)], lados=14, tapas=(False, False))
        torno(grupo, _ll(), mr, [(0.155, -0.035), (0.155, 0.035)], lados=9)
    # La carrocería: anillos por el eje, del guardabarros trasero al escudo.
    def casco (mat, est, lados=10):
        filas = [[q(w * math.cos(2 * math.pi * k / lados), b, c + h * math.sin(2 * math.pi * k / lados)) for k in range(lados)] for b, c, w, h in est]
        for f0, f1 in zip(filas, filas[1:]):
            cen = sum(f0, V((0, 0, 0))) / lados
            for k in range(lados):
                k2 = (k + 1) % lados
                cara(grupo, mat, [f0[k], f0[k2], f1[k2], f1[k]], hacia=_sin_giro((f0[k] + f0[k2]) / 2 - cen)).smooth = True
        for f, s in ((filas[0], -1), (filas[-1], 1)):
            cara(grupo, mat, f, hacia=_sin_giro(m4.to_3x3() @ V((0, s, 0))))
    casco(chapa, [(-0.86, 0.66, 0.05, 0.04), (-0.74, 0.60, 0.13, 0.12), (-0.42, 0.52, 0.17, 0.17), (-0.12, 0.42, 0.14, 0.14), (0.02, 0.32, 0.13, 0.06)])
    casco(chapa, [(-0.02, 0.29, 0.15, 0.035), (0.36, 0.29, 0.15, 0.035)], 8)                       # la plataforma
    casco(n, [(-0.72, 0.755, 0.10, 0.035), (-0.50, 0.77, 0.15, 0.05), (-0.18, 0.745, 0.14, 0.05), (0.00, 0.72, 0.08, 0.035)])     # el asiento
    esc = [(0.30, 0.30, 0.17), (0.40, 0.55, 0.19), (0.44, 0.80, 0.17), (0.40, 0.98, 0.10)]           # el escudo
    for (b0, c0, w0), (b1, c1, w1) in zip(esc, esc[1:]):
        for s, bb in ((1, 0.05), (-1, 0.0)):
            for a0, a1 in ((-1, 0), (0, 1)):
                cur = lambda a, b: b + (0.07 if a == 0 else 0) + bb
                cara(grupo, chapa if s > 0 else n, [q(a0 * w0, cur(a0, b0), c0), q(a1 * w0, cur(a1, b0), c0), q(a1 * w1, cur(a1, b1), c1), q(a0 * w1, cur(a0, b1), c1)], hacia=_sin_giro(m4.to_3x3() @ V((0, s, 0.1))))
    casco(chapa, [(0.44, 0.44, 0.05, 0.03), (0.62, 0.50, 0.075, 0.03), (0.84, 0.40, 0.06, 0.025)], 8)  # guardabarros
    barra(grupo, _ll(), q(0.07, 0.64, 0.24), q(0.05, 0.46, 0.55), 0.045); barra(grupo, _ll(), q(-0.07, 0.64, 0.24), q(-0.05, 0.46, 0.55), 0.045)
    barra(grupo, n, q(-0.33, 0.34, 1.02), q(0.33, 0.34, 1.02), 0.045)
    casco(chapa, [(0.28, 1.00, 0.08, 0.06), (0.44, 1.00, 0.09, 0.08), (0.52, 0.99, 0.06, 0.06)], 8)
    for s in (1, -1):
        barra(grupo, n, q(s * 0.22, 0.36, 1.02), q(s * 0.28, 0.38, 1.22), 0.02); cubo(grupo, n, q(s * 0.29, 0.38, 1.25), (0.12, 0.03, 0.08), giro)
    cubo(grupo, _f(), q(0, 0.535, 0.99), (0.09, 0.03, 0.08), giro); cubo(grupo, _p(), q(0, -0.87, 0.66), (0.10, 0.03, 0.05), giro)
    barra(grupo, _ll(), q(0.17, -0.25, 0.26), q(0.18, -0.80, 0.34), 0.075)

if __name__ == '__main__':
    # Una muestra para mirarlos: `blender -b -P herramientas/blender/autos.py` → vistas/autos.png
    iniciar('autos', 5)
    x = -5.4
    for i, t in enumerate(TIPOS):
        auto('V', x, 0, 0.5, tipo=t, chapa=pintura((0, 5, 7, 4)[i])); x += 3.4
    auto('V', -4.6, -6, 2.4, tipo='utilitario', chapa=pintura(6), taxi=_m()); auto('V', -0.6, -6, 2.5, tipo='berlina', quemado=True)
    escuter('V', 5.6, 3.4, 0.9, chapa=pintura(6)); escuter('V', 3.8, 3.6, 0.9, chapa=pintura(9), caida=True)
    autobus('V', 6.5, -8, 0.9)
    rect('V', liso('piso', (0.32, 0.31, 0.29)), -40, 40, -40, 40, 0)
    for (g, n), (bm, _, mat) in lotes.items():
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
        me = bpy.data.meshes.new(n); bm.to_mesh(me); me.materials.append(mat); bpy.context.collection.objects.link(bpy.data.objects.new(n, me)); print(n, len(me.polygons))
    esc = bpy.context.scene; w = bpy.data.worlds.new('w'); esc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.68, 0.9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.7
    s = bpy.data.lights.new('s', 'SUN'); s.energy = 3.5; o = bpy.data.objects.new('s', s); o.rotation_euler = (0.7, 0.5, 0.3); bpy.context.collection.objects.link(o)
    c = bpy.data.cameras.new('c'); c.lens = 42; o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(o); esc.camera = o
    o.location = (1.5, -15, 6.5); o.rotation_euler = (V((0.8, 1.5, 0.3)) - o.location).to_track_quat('-Z', 'Y').to_euler()
    esc.render.engine = 'CYCLES'; esc.cycles.samples = 12; esc.cycles.use_denoising = False; esc.render.resolution_x, esc.render.resolution_y = 1500, 850
    esc.render.filepath = os.path.join(RAIZ, 'vistas', 'autos.png'); bpy.ops.render.render(write_still=True)
