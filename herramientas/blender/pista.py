# La pista pintada de un mapa viejo, de una pieza: losas de verdad, desgaste y lo
# que deja la guerra.
#
# Isidro (15/12): «en algunos mapas hay trozos de carrera o del propio mapa sin
# detalle, como plano». Los mapas de octubre (Lyon, Nápoles, Marsella, París)
# tenían la pista con UNA foto de 4 m repetida: de lejos se ve la repetición y de
# cerca no hay nada. Esto pinta la pista entera en metros, como las de los mapas
# «con vida» (vida.py), pero sin tocar nada más del guion:
#
#   · NO gasta el azar del guion (`random` y `E.rng` vuelven a como estaban), así
#     que todo lo que se sortea después sale igual y `--reusar` sigue valiendo;
#   · importa vida.py sin quedarse con sus ajustes de hojas (los mapas viejos
#     conservan las suyas).
#
#   from pista import pista_viva
#   PISTA, uv = pista_viva('pista', x0, x1, z0, z1, …)     # en coordenadas de JUEGO
#   rect('S', PISTA, x0, x1, z0, z1, 0.0, uvs=uv(...))

import math, random
import numpy as np
import horneado as H
_hoja = (H.HOJA_POR_CARA, H.BALDOSA_HOJA)
import vida as V
H.HOJA_POR_CARA, H.BALDOSA_HOJA = _hoja


def pista_viva (nombre, x0, x1, z0, z1, kpx=24.0, losa=(1.2, 0.6), trabada=True, tonos=((1.0, 1.0, 1.0),),
                foto=('concrete_floor_worn_001', 0xb8b0a4), foto2=None, junta=0.03, junta_color=(0.32, 0.3, 0.28),
                rotas=0.015, cenefas=(), bandas=(), extra=None, copas=(), hojas=None, charcos=(), quemados=(),
                manchas=30, grietas=22, rastro=10, pisadas=0, hierba=None, semilla=1, rug=0.85, calidad=86):
    """Devuelve (material, uv): `uv(x, z)` da la UV de un punto de JUEGO, para poner
    la pista con `rect(..., uvs=[uv(x0, z1), uv(x1, z1), uv(x1, z0), uv(x0, z0)])`
    o en un guion dado la vuelta (Marsella).

    losa: (ancho en x, largo en z) en metros; tonos: multiplicadores de color, cada
    losa coge uno; cenefas: [(xa, xb, color, (ancho, largo))] franjas a lo largo;
    bandas: [(z, medio, color, (ancho, largo))] franjas de través; extra(a, X, Z):
    lo propio del sitio, sobre la matriz; copas: [(x, z, r)] la sombra moteada de
    un árbol; hojas: (colores, [(xa, xb)]) hojas caídas; charcos: [(x, z, rx, rz)];
    quemados: [(x, z, r)]; hierba: [(xa, xb)] matas en las juntas."""
    azar, azar_np = random.getstate(), H.E.rng.bit_generator.state
    random.seed(semilla * 7919 + 13)
    H.E.rng = np.random.default_rng(semilla)
    try:
        W = int(min(1024, round((x1 - x0) * kpx / 64)) * 64)
        Hh = int(min(4096, round((z1 - z0) * kpx / 64)) * 64)
        kx, kz = W / (x1 - x0), Hh / (z1 - z0)
        yy, xx = np.mgrid[0:Hh, 0:W].astype(np.float32)
        X, Z = x0 + (xx + 0.5) / kx, z0 + (yy + 0.5) / kz
        base = V.tejar(H.foto(foto[0], 256, foto[1], 0.55), Hh, W)
        if foto2:
            base = V.a_manchas(base, V.tejar(H.foto(foto2[0], 256, foto2[1], 0.55), Hh, W), max(3, Hh // 160), max(3, W // 160))

        def piezas (ancho, largo, trab, sx=0.0, sz=0.0):
            """Losas en hiladas: (distancia a la junta, número de losa, u y v dentro de la losa)."""
            mx, mz = X - sx, Z - sz
            fila = np.floor(mz / largo)
            corre = ((fila % 2) * 0.5 + np.sin(fila * 7.7) * 0.16) * ancho if trab else 0.0
            col = np.floor((mx + corre) / ancho)
            n = np.sin((col * 1.31 + fila * 57.0) * 12.9898) * 43758.5
            n = n - np.floor(n)
            fx, fz = (mx + corre) - col * ancho, mz - fila * largo
            d = np.minimum(np.minimum(fx, ancho - fx), np.minimum(fz, largo - fz))
            return d, n, fx / ancho, fz / largo

        def enlosar (mascara, ancho, largo, trab, tono, color=None):
            nonlocal a
            d, n, u, v = piezas(ancho, largo, trab)
            t = np.zeros(X.shape + (3,), np.float32)
            for k, c in enumerate(tono):
                sel = (np.floor(n * len(tono)) == k)
                t[sel] = c
            if color is not None:
                # El color es el de la piedra de verdad: se divide por el medio de la
                # foto, que luego multiplica (una cenefa clara sobre basalto oscuro).
                t = t * np.asarray(color, np.float32) / np.maximum(1e-3, base.mean(axis=(0, 1)))
            ton = t * (0.88 + 0.24 * ((n * 31.7) % 1.0))[..., None]
            # La veta de cada losa, a su ángulo.
            ang = n * 6.28
            ton *= (1 + 0.045 * np.sin((u * np.cos(ang) * ancho + v * np.sin(ang) * largo) * 9 + n * 40))[..., None]
            # Alguna rota en diagonal.
            rota = ((n * 113.0) % 1.0 < rotas) & (np.abs(u - v) < 0.02 + 0.5 / (kx * ancho))
            ton[rota] *= 0.5
            # La arista gastada (más clara) y la junta.
            ton *= (1 + 0.07 * np.clip(1 - d / 0.06, 0, 1))[..., None]
            j = np.clip(d / junta, 0, 1)[..., None]
            m = mascara[..., None]
            a = np.where(m, (base * ton) * j + np.asarray(junta_color, np.float32) * (1 - j), a)

        a = base.copy()
        if losa:                                  # sin losa: gravilla o tierra, la foto tal cual
            enlosar(np.ones(X.shape, bool), losa[0], losa[1], trabada, tonos)
        for xa, xb, color, (an, la) in cenefas:
            enlosar((X >= min(xa, xb)) & (X < max(xa, xb)), an, la, False, ((1, 1, 1),), color)
        for zc, medio, color, (an, la) in bandas:
            enlosar(np.abs(Z - zc) < medio, an, la, False, ((1, 1, 1),), color)
        if extra:
            a = extra(a, X, Z)
        a = V.desgaste(a, 0.2)
        # La sombra moteada de las copas (los árboles no echan sombra en la partida).
        for cx, cz, r in copas:
            dd = np.hypot((X - cx) / r, (Z - cz) / (r * 0.8))
            hueco = V.nube(Hh, W, max(3, int((z1 - z0) / 0.9)), max(3, int((x1 - x0) / 0.9)))
            a *= (1 - 0.42 * np.clip(1.2 - dd, 0, 1) * (0.55 + 0.6 * hueco))[..., None]
        q = V.Huellas(a, x0, x1, z0, z1)
        for _ in range(manchas):
            q.mancha(random.uniform(x0 + 1, x1 - 1), random.uniform(z0, z1), random.uniform(0.3, 1.1), random.uniform(0.74, 0.92), random.uniform(0.6, 1.6))
        for _ in range(grietas):
            q.grieta(random.uniform(x0 + 1, x1 - 1), random.uniform(z0, z1), random.uniform(0, 6.28), random.uniform(1.2, 4.5), 0.45, 0.03)
        for cx, cz, r in quemados:
            q.quemado(cx, cz, r)
        if rastro:
            q.rastro(rastro, -5.5, 5.5)
        if pisadas:
            q.pisadas(pisadas, x0 + 1, x1 - 1, (0.05, 0.12))
        if hojas:
            colores, franjas = hojas
            for xa, xb in franjas:
                q.motas(int(1400 * (xb - xa) / 4), colores, xa, xb)
        if hierba:
            for xa, xb in hierba:
                for z in np.arange(z0, z1, 0.24):
                    if V.vn(xa + z / 3.0, 2.0) > 0.42:
                        q.tinta(random.uniform(xa, xb), float(z), random.uniform(0.1, 0.3), random.choice(((0.36, 0.44, 0.18), (0.46, 0.48, 0.22))), 0.75)
        a = q.a
        for cx, cz, rx, rz in charcos:
            dd = np.hypot((X - cx) / rx, (Z - cz) / rz) * (0.9 + 0.2 * V.nube(Hh, W, 30, 8))
            dentro = np.clip((1 - dd) * 6, 0, 1)[..., None]
            agua = a * 0.66 + np.array((0.07, 0.085, 0.1), np.float32)          # oscurece y coge el cielo
            agua += np.clip(1 - np.abs(dd - 0.55) * 7, 0, 1)[..., None] * 0.06          # el cielo, en el borde
            a = a * (1 - dentro) + agua * dentro
        img = H.guardar(nombre, np.clip(a, 0, 1), calidad)
    finally:
        random.setstate(azar)
        H.E.rng = np.random.default_rng()
        H.E.rng.bit_generator.state = azar_np
    mat = H.material(nombre, img, rug=rug)
    def uv (x, z):
        return ((x - x0) / (x1 - x0), (z1 - z) / (z1 - z0))
    return mat, uv
