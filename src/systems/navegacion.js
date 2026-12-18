// --- por dónde se puede andar ---------------------------------------------------
//
// Isidro, 18/12: «los personajes, cuando acaban la partida, van caminando de forma
// extraña hacia la torre; a veces traspasan objetos o pasan por encima del agua
// sin ningún sentido… la pelota y los objetos que se mueven por el mapa traspasan
// otros objetos y los personajes no interactúan con ellos… deberían ser mucho
// más naturales y más inteligentes; no siempre tienen que ponerse en la última
// fila».
//
// La causa era la misma en todo: nadie sabía qué había en el sitio. El asalto
// mandaba a cada soldado en línea recta a un punto calculado con una cuenta
// (`base.x * 0,55 + …`), que en Valencia o en Marsella caía en el agua, y la
// pelota y los bichos rodaban por una franja fija del costado, hubiera allí un
// banco, una farola o un estanque.
//
// Aquí se mide UNA vez, al llegar el modelo del sitio, una rejilla de medio
// metro con tres cosas por casilla: la altura del suelo pisable, la del agua y
// si hay algo que estorba (bajo: se tropieza; alto: además tapa la vista). Con
// eso se buscan caminos (A*), se mira si se ve la torre desde un sitio y se
// escogen tramos libres para lo que rueda. Todo lo que se pregunta va en metros
// del mundo.

const X0 = -36
const Z0 = -140
const PASO = 0.5
const NX = 144                     // de -36 a 36
const NZ = 316                     // de -140 a 18
const N = NX * NZ
const NADA = -99

// Lo que cuenta como suelo, como estorbo y como alto. Un bordillo (0,15) o la
// acera (0,2) se pisan; un banco (0,45) ya no; a partir de metro y medio, además,
// no se ve a través.
const SUELO_MAX = 0.45
const SUELO_MIN = -8
// Lo que queda más hondo que esto es un foso (el hipogeo de Roma, la laguna bajo
// un puente): se mide, para saber que el agua está debajo, pero no se pisa.
const HONDO = -0.6
const ESTORBA_HASTA = 2.0
const ALTO = 1.4

export const celda = (x, z) => {
  const i = Math.floor((x - X0) / PASO)
  const j = Math.floor((z - Z0) / PASO)
  return i < 0 || j < 0 || i >= NX || j >= NZ ? -1 : j * NX + i
}
const cx = k => X0 + ((k % NX) + 0.5) * PASO
const cz = k => Z0 + (Math.floor(k / NX) + 0.5) * PASO

// --- medir el modelo -------------------------------------------------------------

// Lo caro: recorre los triángulos del sitio una vez. Se guarda en el escenario.
export function medirSitio (piezas, esAgua) {
  const M = {
    suelo: new Float32Array(N).fill(NADA),
    agua: new Float32Array(N).fill(NADA),
    muro: new Uint8Array(N),
    conModelo: true
  }
  const a = { x: 0, y: 0, z: 0 }; const b = { x: 0, y: 0, z: 0 }; const c = { x: 0, y: 0, z: 0 }
  const lee = (p, i, e, o) => {
    const x = p.getX(i); const y = p.getY(i); const z = p.getZ(i)
    o.x = e[0] * x + e[4] * y + e[8] * z + e[12]
    o.y = e[1] * x + e[5] * y + e[9] * z + e[13]
    o.z = e[2] * x + e[6] * y + e[10] * z + e[14]
  }
  for (const raiz of piezas) {
    raiz.updateMatrixWorld(true)
    raiz.traverse(o => {
      if (!o.isMesh || !o.geometry?.attributes.position) return
      const nombre = o.material?.name ?? ''
      if (/^(cielo|brillo-haz|rompiente)/.test(nombre)) return
      const agua = esAgua(nombre)
      // Lo transparente que no es agua (cristales finos, bruma, humo) no se pisa
      // ni estorba de forma fiable: fuera.
      if (o.material?.transparent && !agua) return
      const p = o.geometry.attributes.position
      const idx = o.geometry.index
      const n = idx ? idx.count : p.count
      const e = o.matrixWorld.elements
      for (let t = 0; t < n; t += 3) {
        lee(p, idx ? idx.getX(t) : t, e, a)
        lee(p, idx ? idx.getX(t + 1) : t + 1, e, b)
        lee(p, idx ? idx.getX(t + 2) : t + 2, e, c)
        // Fuera de la rejilla, nada.
        if (Math.max(a.x, b.x, c.x) < X0 - 1 || Math.min(a.x, b.x, c.x) > X0 + NX * PASO + 1) continue
        if (Math.max(a.z, b.z, c.z) < Z0 - 1 || Math.min(a.z, b.z, c.z) > Z0 + NZ * PASO + 1) continue
        const minY = Math.min(a.y, b.y, c.y); const maxY = Math.max(a.y, b.y, c.y)
        if (agua) {
          if (maxY > SUELO_MIN) pintar(a, b, c, 0.05, k => { if (maxY > M.agua[k]) M.agua[k] = maxY })
          continue
        }
        // Cuánto mira hacia arriba: 1 en un suelo, 0 en una pared.
        const ux = b.x - a.x; const uy = b.y - a.y; const uz = b.z - a.z
        const vx = c.x - a.x; const vy = c.y - a.y; const vz = c.z - a.z
        const nx = uy * vz - uz * vy; const ny = uz * vx - ux * vz; const nz = ux * vy - uy * vx
        const largo = Math.hypot(nx, ny, nz)
        if (largo < 1e-9) continue
        const plano = Math.abs(ny) / largo > 0.8
        if (plano && maxY <= SUELO_MAX) {
          if (minY >= SUELO_MIN) pintar(a, b, c, 0.26, k => { if (maxY > M.suelo[k]) M.suelo[k] = maxY })
        } else if (minY < ESTORBA_HASTA && maxY > SUELO_MAX) {
          const tipo = maxY > ALTO ? 2 : 1
          pintar(a, b, c, 0.3, k => { if (tipo > M.muro[k]) M.muro[k] = tipo })
        }
      }
    })
  }
  return M
}

// Sin modelo (los tramos de piezas que queden, las pruebas): todo es suelo y solo
// estorban las cajas de lo que el mundo ya conoce.
export function sitioSinModelo () {
  return { suelo: new Float32Array(N).fill(0), agua: new Float32Array(N).fill(NADA), muro: new Uint8Array(N), conModelo: false }
}

// Pinta las casillas cuyo centro cae dentro del triángulo (en planta) o a menos
// de `radio` de él: así una pared, que en planta es una raya, marca su franja.
function pintar (a, b, c, radio, fn) {
  const i0 = Math.max(0, Math.floor((Math.min(a.x, b.x, c.x) - radio - X0) / PASO))
  const i1 = Math.min(NX - 1, Math.floor((Math.max(a.x, b.x, c.x) + radio - X0) / PASO))
  const j0 = Math.max(0, Math.floor((Math.min(a.z, b.z, c.z) - radio - Z0) / PASO))
  const j1 = Math.min(NZ - 1, Math.floor((Math.max(a.z, b.z, c.z) + radio - Z0) / PASO))
  if (i0 > i1 || j0 > j1) return
  const area = (b.x - a.x) * (c.z - a.z) - (b.z - a.z) * (c.x - a.x)
  const r2 = radio * radio
  for (let j = j0; j <= j1; j++) {
    const pz = Z0 + (j + 0.5) * PASO
    for (let i = i0; i <= i1; i++) {
      const px = X0 + (i + 0.5) * PASO
      if (Math.abs(area) > 1e-9) {
        const s = Math.sign(area)
        const w0 = ((b.x - px) * (c.z - pz) - (b.z - pz) * (c.x - px)) * s
        const w1 = ((c.x - px) * (a.z - pz) - (c.z - pz) * (a.x - px)) * s
        const w2 = ((a.x - px) * (b.z - pz) - (a.z - pz) * (b.x - px)) * s
        if (w0 >= 0 && w1 >= 0 && w2 >= 0) { fn(j * NX + i); continue }
      }
      if (radio > 0 && Math.min(d2seg(px, pz, a, b), d2seg(px, pz, b, c), d2seg(px, pz, c, a)) <= r2) fn(j * NX + i)
    }
  }
}
function d2seg (px, pz, a, b) {
  const dx = b.x - a.x; const dz = b.z - a.z
  const l = dx * dx + dz * dz
  let t = l > 0 ? ((px - a.x) * dx + (pz - a.z) * dz) / l : 0
  t = t < 0 ? 0 : t > 1 ? 1 : t
  const ex = a.x + dx * t - px; const ez = a.z + dz * t - pz
  return ex * ex + ez * ez
}

// --- la rejilla lista para preguntar ---------------------------------------------

// `cajas`: estorbos que el mundo conoce como cajas ({minX, maxX, minZ, maxZ,
// maxY}); `discos`: lo que se marca redondo (la base alien). `pasillo`: la mitad
// del ancho de los carriles, que siempre se pisa aunque el modelo no traiga suelo
// (en los tramos con calzada del juego, el suelo es la calzada).
export function componer (M, { cajas = [], discos = [], pasillo = 6 } = {}) {
  const muro = M.muro.slice()
  for (const o of cajas) {
    if (o.maxY < SUELO_MAX) continue
    const tipo = o.maxY > ALTO ? 2 : 1
    pintar({ x: o.minX, z: o.minZ }, { x: o.maxX, z: o.minZ }, { x: o.maxX, z: o.maxZ }, 0.2, k => { muro[k] = Math.max(muro[k], tipo) })
    pintar({ x: o.minX, z: o.minZ }, { x: o.maxX, z: o.maxZ }, { x: o.minX, z: o.maxZ }, 0.2, k => { muro[k] = Math.max(muro[k], tipo) })
  }
  for (const d of discos) {
    for (let k = 0; k < N; k++) if (Math.hypot(cx(k) - d.x, cz(k) - d.z) <= d.r) muro[k] = 2
  }
  const libre = new Uint8Array(N)
  for (let k = 0; k < N; k++) {
    if (muro[k]) continue
    const s = M.suelo[k]
    let pisa = s >= HONDO && s >= M.agua[k] + 0.2
    if (!pisa && Math.abs(cx(k)) <= pasillo && cz(k) > -132 && cz(k) < 10) pisa = M.agua[k] < -0.3
    libre[k] = pisa ? 1 : 0
  }
  // Holgura: a cuántas casillas queda lo que no se pisa (hasta 4). Con ella el
  // camino se aparta de las paredes y la pelota no roza las farolas.
  const holgura = new Uint8Array(N)
  const cola = new Int32Array(N)
  let ini = 0; let fin = 0
  for (let k = 0; k < N; k++) {
    if (!libre[k]) { holgura[k] = 0; cola[fin++] = k } else holgura[k] = 255
  }
  while (ini < fin) {
    const k = cola[ini++]
    const h = holgura[k]
    if (h >= 4) continue
    const i = k % NX
    for (const v of [k - 1, k + 1, k - NX, k + NX]) {
      if (v < 0 || v >= N) continue
      if ((v === k - 1 && i === 0) || (v === k + 1 && i === NX - 1)) continue
      if (holgura[v] > h + 1) { holgura[v] = h + 1; cola[fin++] = v }
    }
  }
  return { M, muro, libre, holgura }
}

const holguraEn = (G, x, z) => { const k = celda(x, z); return k < 0 ? 0 : G.holgura[k] }
export const sePisa = (G, x, z, hol = 1) => holguraEn(G, x, z) >= hol
export const alturaSuelo = (G, x, z) => {
  const k = celda(x, z)
  if (k < 0) return 0
  const s = G.M.suelo[k]
  return s > SUELO_MIN ? Math.min(s, SUELO_MAX) : 0
}

// ¿Se va de a a b en línea recta sin pisar nada que no se pise? Cada cuarto de metro.
export function rectaLibre (G, ax, az, bx, bz, hol = 1) {
  const d = Math.hypot(bx - ax, bz - az)
  const pasos = Math.max(1, Math.ceil(d / 0.25))
  for (let s = 0; s <= pasos; s++) {
    const t = s / pasos
    if (holguraEn(G, ax + (bx - ax) * t, az + (bz - az) * t) < hol) return false
  }
  return true
}

// ¿Se ve el punto b desde a? Solo tapa lo ALTO; cerca del blanco (`hasta`
// metros) no se mira, que ahí está la propia torre.
export function seVe (G, ax, az, bx, bz, hasta = 0) {
  const d = Math.hypot(bx - ax, bz - az)
  const pasos = Math.max(1, Math.ceil(d / 0.4))
  for (let s = 1; s < pasos; s++) {
    const t = s / pasos
    if (d * (1 - t) < hasta) break
    const k = celda(ax + (bx - ax) * t, az + (bz - az) * t)
    if (k >= 0 && G.muro[k] === 2) return false
  }
  return true
}

// La casilla pisable más cercana (en espiral, hasta `radio` metros).
export function cercaPisable (G, x, z, hol = 1, radio = 4) {
  if (sePisa(G, x, z, hol)) return { x, z }
  for (let r = PASO; r <= radio; r += PASO) {
    for (let a = 0; a < 16; a++) {
      const px = x + Math.cos(a / 16 * Math.PI * 2) * r
      const pz = z + Math.sin(a / 16 * Math.PI * 2) * r
      if (sePisa(G, px, pz, hol)) return { x: px, z: pz }
    }
  }
  return null
}

// --- caminos -------------------------------------------------------------------

// Lo que cuesta pisar una casilla según lo cerca que tenga una pared: el camino
// va por el medio de los pasos, no rozando las esquinas.
const RECARGO = [Infinity, 3.2, 1.5, 1.1, 1, 1]
const VECINOS = [[1, 0, 1], [-1, 0, 1], [0, 1, 1], [0, -1, 1], [1, 1, Math.SQRT2], [1, -1, Math.SQRT2], [-1, 1, Math.SQRT2], [-1, -1, Math.SQRT2]]

class Monton {
  constructor () { this.k = []; this.v = [] }
  get size () { return this.k.length }
  push (k, v) {
    const K = this.k; const V = this.v
    let i = K.length
    K.push(k); V.push(v)
    while (i > 0) {
      const p = (i - 1) >> 1
      if (V[p] <= v) break
      K[i] = K[p]; V[i] = V[p]; i = p
    }
    K[i] = k; V[i] = v
  }
  pop () {
    const K = this.k; const V = this.v
    const top = K[0]
    const k = K.pop(); const v = V.pop()
    if (K.length) {
      let i = 0
      for (;;) {
        const l = 2 * i + 1; const r = l + 1
        let m = i; let mv = v
        if (l < K.length && V[l] < mv) { m = l; mv = V[l] }
        if (r < K.length && V[r] < mv) { m = r; mv = V[r] }
        if (m === i) break
        K[i] = K[m]; V[i] = V[m]; i = m
      }
      K[i] = k; V[i] = v
    }
    return top
  }
}

// Distancias andando desde un punto a todo lo que se alcanza (Dijkstra). Sirve
// para saber de un golpe qué sitios alrededor de la torre se pueden alcanzar.
export function distancias (G, x, z, tope = 120) {
  const D = new Float32Array(N).fill(Infinity)
  const ini = cercaPisable(G, x, z)
  if (!ini) return D
  const k0 = celda(ini.x, ini.z)
  D[k0] = 0
  const h = new Monton()
  h.push(k0, 0)
  while (h.size) {
    const k = h.pop()
    const d = D[k]
    if (d > tope) break
    const i = k % NX; const j = (k / NX) | 0
    for (const [di, dj, l] of VECINOS) {
      const ii = i + di; const jj = j + dj
      if (ii < 0 || jj < 0 || ii >= NX || jj >= NZ) continue
      const v = jj * NX + ii
      const hv = G.holgura[v]
      if (!hv) continue
      // En diagonal, sin cortar esquinas.
      if (di && dj && (!G.holgura[j * NX + ii] || !G.holgura[jj * NX + i])) continue
      const nd = d + l * PASO * RECARGO[Math.min(5, hv)]
      if (nd < D[v]) { D[v] = nd; h.push(v, nd) }
    }
  }
  return D
}
export const distanciaEn = (D, x, z) => { const k = celda(x, z); return k < 0 ? Infinity : D[k] }

// El camino de a a b (A*), ya alisado: solo los puntos donde hay que girar.
// Nulo si no se llega.
export function buscarRuta (G, ax, az, bx, bz) {
  const ini = cercaPisable(G, ax, az)
  const fin = cercaPisable(G, bx, bz)
  if (!ini || !fin) return null
  const k0 = celda(ini.x, ini.z); const k1 = celda(fin.x, fin.z)
  const g = new Float32Array(N).fill(Infinity)
  const de = new Int32Array(N).fill(-1)
  const fx = cx(k1); const fz = cz(k1)
  const h = new Monton()
  g[k0] = 0
  h.push(k0, Math.hypot(cx(k0) - fx, cz(k0) - fz))
  let llegado = false
  let vueltas = 0
  while (h.size && vueltas++ < N) {
    const k = h.pop()
    if (k === k1) { llegado = true; break }
    const i = k % NX; const j = (k / NX) | 0
    for (const [di, dj, l] of VECINOS) {
      const ii = i + di; const jj = j + dj
      if (ii < 0 || jj < 0 || ii >= NX || jj >= NZ) continue
      const v = jj * NX + ii
      const hv = G.holgura[v]
      if (!hv) continue
      if (di && dj && (!G.holgura[j * NX + ii] || !G.holgura[jj * NX + i])) continue
      const ng = g[k] + l * PASO * RECARGO[Math.min(5, hv)]
      if (ng < g[v]) {
        g[v] = ng; de[v] = k
        h.push(v, ng + Math.hypot(cx(v) - fx, cz(v) - fz))
      }
    }
  }
  if (!llegado) return null
  const celdas = []
  for (let k = k1; k !== -1; k = de[k]) celdas.push(k)
  celdas.reverse()
  // Alisar: desde cada punto, el más lejano del camino al que se va en línea
  // recta con holgura (dos casillas: el cuerpo no roza). Si no hay ninguno, el
  // siguiente, que es lo que el A* ya dio por bueno.
  const pts = celdas.map(k => ({ x: cx(k), z: cz(k) }))
  pts[0] = { x: ax, z: az }
  pts[pts.length - 1] = { x: fin.x, z: fin.z }
  const ruta = []
  let i = 0
  while (i < pts.length - 1) {
    let mejor = i + 1
    for (let j = pts.length - 1; j > i + 1; j--) {
      if (rectaLibre(G, pts[i].x, pts[i].z, pts[j].x, pts[j].z, 2)) { mejor = j; break }
    }
    ruta.push(pts[mejor])
    i = mejor
  }
  return ruta
}

// El tramo más largo que se recorre en línea recta a lo largo de z por una x
// dada, entre zA y zB, con `hol` casillas de holgura. Para lo que rueda.
export function tramoLibre (G, x, zA, zB, hol = 2) {
  let mejor = null; let desde = null
  for (let z = zA; z <= zB + 1e-6; z += 0.25) {
    if (sePisa(G, x, z, hol)) { if (desde === null) desde = z } else if (desde !== null) {
      if (!mejor || z - desde > mejor[1] - mejor[0]) mejor = [desde, z - 0.25]
      desde = null
    }
  }
  if (desde !== null && (!mejor || zB - desde > mejor[1] - mejor[0])) mejor = [desde, zB]
  return mejor
}

// --- el asalto final -------------------------------------------------------------
//
// Dónde se planta cada soldado para tirar a la torre y por dónde llega. Antes
// iban todos en línea recta a tres filas fijas («no siempre tienen que ponerse
// en la última fila»); ahora:
//  · cada uno a la distancia que le pide su arma: la escopeta y el lanzallamas
//    se arriman, el fusil se queda a media distancia y el tirador, el mortero y
//    la misilera tiran desde lejos;
//  · repartidos en abanico alrededor de la torre, del lado por el que llegan, y
//    cada uno por su costado (el de la izquierda no cruza al de la derecha);
//  · solo donde se pisa (ni agua, ni bancos, ni farolas), desde donde se ve la
//    torre (nada alto en medio) y a donde se llega andando;
//  · y el camino rodea lo que haya.
// `tiradores`: [{ px, pz, alcance }]. `T`: { x, z, r } (la torre y su radio).
// Devuelve, por soldado, { x, z, ruta } o null si se queda donde está.
export function repartirAlrededor (G, tiradores, T) {
  const n = tiradores.length
  if (!n) return []
  // De dónde vienen: el centro de la tropa.
  let mx = 0; let mz = 0
  for (const s of tiradores) { mx += s.px; mz += s.pz }
  mx /= n; mz /= n
  const D = distancias(G, mx, mz, 140)
  const pref = Math.atan2(mx - T.x, mz - T.z)
  const dif = (a, b) => { let d = a - b; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return d }
  // Los sitios posibles: anillos alrededor de la torre, cada 5°, de su borde
  // más tres metros hasta veinte más allá.
  const sitios = []
  for (let r = T.r + 3; r <= T.r + 21; r += 1) {
    for (let a = -Math.PI; a < Math.PI; a += Math.PI / 36) {
      const x = T.x + Math.sin(a) * r; const z = T.z + Math.cos(a) * r
      if (!sePisa(G, x, z, 2)) continue
      const d = distanciaEn(D, x, z)
      if (!isFinite(d)) continue
      if (!seVe(G, x, z, T.x, T.z, T.r + 1)) continue
      sitios.push({ x, z, a, r, d })
    }
  }
  // Si desde ningún sitio se ve la torre (rodeada de cosas altas), se tira
  // igual desde donde se llegue: mejor eso que ir en línea recta como antes.
  if (!sitios.length) {
    for (let r = T.r + 3; r <= T.r + 21; r += 1) {
      for (let a = -Math.PI; a < Math.PI; a += Math.PI / 36) {
        const x = T.x + Math.sin(a) * r; const z = T.z + Math.cos(a) * r
        const d = sePisa(G, x, z, 2) ? distanciaEn(D, x, z) : Infinity
        if (isFinite(d)) sitios.push({ x, z, a, r, d })
      }
    }
  }
  if (!sitios.length) return tiradores.map(() => null)
  // Cada uno con su sitio en el abanico, en el mismo orden en que están ahora
  // vistos desde la torre: así nadie cruza por delante de otro.
  const orden = tiradores.map((s, i) => ({ s, i, a: dif(Math.atan2(s.px - T.x, s.pz - T.z), pref) })).sort((p, q) => p.a - q.a)
  const arco = Math.min(Math.PI * 0.8, n * 0.26)
  const elegidos = []
  const res = new Array(n).fill(null)
  orden.forEach(({ s, i }, k) => {
    const quiere = pref + (n > 1 ? (k / (n - 1) - 0.5) * arco : 0)
    const lejos = T.r + Math.min(17, Math.max(3.5, s.alcance * 0.42)) + (Math.random() - 0.5) * 2
    let mejor = null; let nota = Infinity
    for (const c of sitios) {
      if (elegidos.some(e => Math.hypot(e.x - c.x, e.z - c.z) < 1.7)) continue
      const v = Math.abs(dif(c.a, quiere)) * c.r + 1.2 * Math.abs(c.r - lejos) + 0.12 * c.d
      if (v < nota) { nota = v; mejor = c }
    }
    if (!mejor) return
    const ruta = buscarRuta(G, s.px, s.pz, mejor.x, mejor.z)
    if (!ruta?.length) return
    elegidos.push(mejor)
    const largo = ruta.reduce((l, p, j) => l + Math.hypot(p.x - (j ? ruta[j - 1].x : s.px), p.z - (j ? ruta[j - 1].z : s.pz)), 0)
    res[i] = { x: mejor.x, z: mejor.z, ruta, largo }
  })
  return res
}
