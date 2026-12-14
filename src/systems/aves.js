import * as THREE from 'three'

// Los pájaros (14/12; Isidro: «los pájaros atraviesan objetos, dale vida a todo con
// sentido, de forma natural, sin que el rendimiento empeore mucho»).
//
// Antes cada pájaro eran dos triángulos batiendo, en línea recta y a una altura al azar:
// se metían por dentro de los edificios, y por eso casi todos los mapas los tenían
// apagados. Ahora MIRAN por dónde van: el mundo da una rejilla con lo más alto de cada
// casilla (`world.alturasDelCielo`) y, antes de salir, la bandada prueba varias rutas
// curvas, se queda con la más baja de las que pasan por encima de todo y sube antes de
// llegar a lo que tiene delante. Si ninguna cabe en el encuadre, no salen.
//
// Todos van en una sola malla repetida (`InstancedMesh`): una llamada de dibujo en vez
// de dos por pájaro. El batir de alas lo hace la tarjeta con un número por pájaro.

const MARGEN = 2.6            // metros por encima de lo más alto
const TECHO = 17              // más arriba se salen del encuadre, con la cámara tan picada
const MAX = 12

function cuerpoDeAve () {
  // Mira a +z. `ala`: 0 en el cuerpo; en las alas, cuánto se aparta, con su signo.
  const pos = []; const col = []; const ala = []
  const punto = (p, c) => { pos.push(p[0], p[1], p[2]); col.push(c, c, c); ala.push(Math.abs(p[0]) > 0.09 ? p[0] : 0) }
  const tri = (a, b, c, ca, cb = ca, cc = ca) => { punto(a, ca); punto(b, cb); punto(c, cc) }
  const pico = [0, 0.02, 0.62]; const cola = [0, 0.03, -0.42]
  const arriba = [0, 0.11, 0.12]; const abajo = [0, -0.1, 0.1]
  for (const s of [-1, 1]) {
    const flanco = [s * 0.09, 0, 0.12]
    tri(pico, arriba, flanco, 0.95, 1, 0.9); tri(arriba, cola, flanco, 1, 0.9, 0.9)
    tri(pico, flanco, abajo, 0.7, 0.75, 0.55); tri(flanco, cola, abajo, 0.75, 0.6, 0.55)
    // El ala, en dos tramos: el brazo y la mano, que acaba en punta y hacia atrás.
    const a = [s * 0.08, 0.04, 0.26]; const b = [s * 0.08, 0.03, -0.1]
    const c = [s * 0.62, 0.05, 0.34]; const d = [s * 0.6, 0.04, 0.02]
    const e = [s * 1.28, 0.02, 0.02]
    tri(a, c, b, 0.92); tri(c, d, b, 0.92, 0.8, 0.8)
    tri(c, e, d, 0.85, 0.3, 0.7)
  }
  tri([0, 0.03, -0.3], [-0.16, 0.03, -0.62], [0.16, 0.03, -0.62], 0.85)      // la cola, en abanico
  const g = new THREE.BufferGeometry()
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3))
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3))
  g.setAttribute('ala', new THREE.Float32BufferAttribute(ala, 1))
  return g
}

export function crearAves (scene) {
  const rand = (a, b) => a + Math.random() * (b - a)
  const geo = cuerpoDeAve()
  const bate = new THREE.InstancedBufferAttribute(new Float32Array(MAX * 2), 2)
  bate.setUsage(THREE.DynamicDrawUsage)
  geo.setAttribute('bate', bate)
  const mat = new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide })
  mat.onBeforeCompile = sh => {
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float ala; attribute vec2 bate;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
{
  // x: cuánto sube el brazo; y: cuánto la mano, que va siempre un poco por detrás.
  float l = abs(ala), mano = max(0.0, l - 0.6);
  transformed.y += min(l, 0.6) * bate.x + mano * bate.y;
  transformed.x -= sign(ala) * (min(l, 0.6) * bate.x * bate.x + mano * bate.y * bate.y) * 0.4;
}`)
  }
  mat.customProgramCacheKey = () => 'aves'
  const malla = new THREE.InstancedMesh(geo, mat, MAX)
  malla.name = 'ambiente-aves'
  malla.frustumCulled = false
  malla.castShadow = malla.receiveShadow = false
  malla.count = 0
  scene.add(malla)

  const aves = Array.from({ length: MAX }, () => ({
    fase: rand(0, 6.28), fuerza: 1, ciclo: rand(0, 6), ritmo: rand(0.85, 1.15),
    p: new THREE.Vector3(), antes: new THREE.Vector3(), rumbo: 0, ladeo: 0, talla: 1, esquiva: 0
  }))
  let estilo = null
  let dameAlturas = null
  let R = null                 // la rejilla del sitio; se pide la primera vez que hace falta
  let ruta = null
  let espera = rand(4, 9)
  let bandada = []             // índices de las que pasan
  let ronda = []               // las que se quedan dando vueltas: { i, cx, cz, rx, rz, y, a, v }
  let susto = 0
  let estorbos = []             // lo que se mueve por el aire: { p, vx, vz, r, alto }
  let t = 0

  // Lo más alto en un cuadrado de `r` metros alrededor de (x, z).
  function alto (x, z, r) {
    if (!R) return 0
    const i0 = Math.max(0, Math.floor((x - r - R.x0) / R.paso)); const i1 = Math.min(R.nx - 1, Math.floor((x + r - R.x0) / R.paso))
    const j0 = Math.max(0, Math.floor((z - r - R.z0) / R.paso)); const j1 = Math.min(R.nz - 1, Math.floor((z + r - R.z0) / R.paso))
    let h = 0
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) h = Math.max(h, R.h[j * R.nx + i])
    return h
  }

  const N = 40
  function nuevaRuta () {
    let mejor = null
    for (let k = 0; k < 14; k++) {
      const s = Math.random() < 0.5 ? 1 : -1
      const z0 = rand(-105, -30); const z1 = rand(-105, -30); const comba = rand(-16, 16)
      const pts = []
      for (let i = 0; i <= N; i++) {
        const u = i / N
        pts.push({ x: s * (-105 + 210 * u), z: z0 + (z1 - z0) * u + comba * Math.sin(u * Math.PI), y: 0 })
      }
      // Lo que pide el suelo en cada punto, mirando algo más que el ancho de la bandada.
      const pide = pts.map(p => Math.max(6.5, alto(p.x, p.z, 8) + MARGEN))
      // Y la altura de verdad: sube con tiempo (como mucho 0,3 por metro) y baja igual.
      const paso = 210 / N * 0.3
      for (let i = 1; i <= N; i++) pide[i] = Math.max(pide[i], pide[i - 1] - paso)
      for (let i = N - 1; i >= 0; i--) pide[i] = Math.max(pide[i], pide[i + 1] - paso)
      let techo = 0
      for (let i = 0; i <= N; i++) {
        pts[i].y = pide[i] + (estilo.sube ?? 0)
        if (Math.abs(pts[i].x) < 40) techo = Math.max(techo, pide[i])
      }
      if (!mejor || techo < mejor.techo) mejor = { pts, techo }
    }
    return mejor.techo <= TECHO ? mejor : null
  }
  // Dónde está la ruta a `m` metros de la salida (en x van a la par: 210 m en total).
  function enRuta (m, sal) {
    const u = THREE.MathUtils.clamp(m / 210, 0, 0.9999) * N
    const i = Math.floor(u); const f = u - i; const g = f * f * (3 - 2 * f)
    const a = ruta.pts[i]; const b = ruta.pts[i + 1]
    return sal.set(a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * g, a.z + (b.z - a.z) * g)
  }

  function ponerRonda () {
    ronda = []
    for (let k = 0; k < (estilo.circulan ?? 0); k++) {
      let mejor = null
      for (let n = 0; n < 40; n++) {
        const r = rand(5, 16); const o = { cx: rand(-14, 14), cz: rand(-88, -30), rx: r, rz: r * rand(0.6, 0.9) }
        let h = 0
        for (let a = 0; a < 6.28; a += 0.4) h = Math.max(h, alto(o.cx + Math.cos(a) * o.rx, o.cz + Math.sin(a) * o.rz, 4))
        if (!mejor || h < mejor.h) mejor = { ...o, h }
      }
      const y = Math.max(7.5, mejor.h + MARGEN) + k * 1.6
      if (y > TECHO) continue
      const i = MAX - 1 - k
      ronda.push({ i, ...mejor, y, a: rand(0, 6.28), v: (Math.random() < 0.5 ? -1 : 1) * rand(5, 7.5) })
      aves[i].talla = estilo.talla * rand(1.1, 1.35)
      aves[i].nueva = true
    }
  }

  const m4 = new THREE.Matrix4(); const q = new THREE.Quaternion(); const e = new THREE.Euler(0, 0, 0, 'YXZ'); const esc = new THREE.Vector3(); const tmp = new THREE.Vector3()
  const NADA = new THREE.Matrix4().makeScale(0, 0, 0)

  // Coloca un ave: la inclina según sube y gira, y bate o planea según lo que hace.
  function colocar (i, dt) {
    const b = aves[i]
    // Lo que vuela y no está en la rejilla (exploradores, nodriza): mira por dónde irá en
    // el segundo y medio que viene y, si se van a cruzar, sube por encima con tiempo.
    let quita = 0
    for (const o of estorbos) {
      const hueco = o.r + 2.5
      for (let s = 0; s <= 1.8; s += 0.3) {
        if (Math.abs(b.p.x - o.p.x - o.vx * s) < hueco && Math.abs(b.p.z - o.p.z - o.vz * s) < hueco + 3) {
          const arriba = o.p.y + (o.alto ?? o.r) + 1.6 - b.p.y
          if (arriba > 0 && arriba < 9) quita = Math.max(quita, arriba)
          break
        }
      }
    }
    b.esquiva += (quita - b.esquiva) * Math.min(1, dt * (quita > b.esquiva ? 2.6 : 0.7))
    b.p.y += b.esquiva
    if (b.nueva) { b.antes.copy(b.p); b.nueva = false }
    tmp.copy(b.p).sub(b.antes)
    b.antes.copy(b.p)
    const plano = Math.hypot(tmp.x, tmp.z)
    const sube = dt > 0 ? tmp.y / dt : 0
    if (plano > 1e-4) {
      const r = Math.atan2(tmp.x, tmp.z)
      let giro = r - b.rumbo
      giro = Math.atan2(Math.sin(giro), Math.cos(giro))
      b.rumbo += giro * Math.min(1, dt * 6)
      b.ladeo += (THREE.MathUtils.clamp(-giro * 5, -0.7, 0.7) - b.ladeo) * Math.min(1, dt * 3)
    }
    // Aletean a rachas y planean entre medias; subiendo o asustadas, sin parar.
    b.ciclo += dt * b.ritmo
    const quiere = sube > 0.5 || susto > 0 ? 1 : (Math.sin(b.ciclo * 0.9) + Math.sin(b.ciclo * 0.37 + i) > (estilo.planea ?? 0.1) ? 0.9 : 0.06)
    b.fuerza += (quiere - b.fuerza) * Math.min(1, dt * 2.5)
    b.fase += dt * (6.5 * (estilo.aleteo ?? 1) * b.ritmo + (susto > 0 ? 5 : 0)) * (0.4 + 0.6 * b.fuerza)
    bate.array[i * 2] = 0.12 + Math.sin(b.fase) * 0.75 * b.fuerza
    bate.array[i * 2 + 1] = 0.02 + Math.sin(b.fase - 0.9) * 1.0 * b.fuerza
    e.set(THREE.MathUtils.clamp(-Math.atan2(sube, 9), -0.5, 0.5), b.rumbo, b.ladeo)
    m4.compose(b.p, q.setFromEuler(e), esc.setScalar(b.talla))
    malla.setMatrixAt(i, m4)
  }

  return {
    malla,
    vestir (que, alturas) {
      estilo = que
      dameAlturas = alturas
      R = null
      ruta = null
      ronda = []
      espera = rand(3, 8)
      malla.count = que ? MAX : 0
      if (que) mat.color.setHex(que.color)
      for (let i = 0; i < MAX; i++) malla.setMatrixAt(i, NADA)
      malla.instanceMatrix.needsUpdate = true
    },
    // Una explosión: las que rondan aletean con ganas y se abren unos segundos.
    asustar () { susto = 3.5 },
    estado: () => ({ conMapa: !!R, ruta: ruta ? +ruta.techo.toFixed(1) : null, ronda: ronda.length, sitios: aves.map((b, i) => (ruta && bandada.some(k => k.i === i)) || ronda.some(r => r.i === i) ? [b.p.x, b.p.y, b.p.z].map(v => +v.toFixed(1)) : null).filter(Boolean) }),
    update (dt, moviles = []) {
      estorbos = moviles
      if (!estilo) return
      dt = Math.min(dt, 0.1)
      t += dt
      susto = Math.max(0, susto - dt)
      if (!R) {
        R = dameAlturas?.()            // nulo mientras el sitio no ha llegado
        if (!R) return
        ponerRonda()
      }
      if (!ruta) {
        espera -= dt
        if (espera <= 0 && estilo.cuantas) {
          espera = rand(9, 24)
          ruta = nuevaRuta()
          if (ruta) {
            ruta.m = 0
            ruta.v = rand(9, 12.5)
            bandada = []
            const n = Math.min(estilo.cuantas, MAX - ronda.length)
            for (let i = 0; i < n; i++) {
              const rango = Math.ceil(i / 2); const lado = i % 2 ? 1 : -1
              const sitio = estilo.formacion === 'fila' ? [lado * rango * 0.4, i * 2.4] : estilo.formacion === 'nube' ? [Math.sin(i * 2.4) * 4.5, 5 + Math.sin(i * 0.9 + 1) * 5.5] : [lado * rango * 1.7, rango * 1.9]
              bandada.push({ i, lado: sitio[0], atras: sitio[1], alto: rand(0, 1.2) })
              aves[i].talla = estilo.talla * rand(0.85, 1.15)
              aves[i].nueva = true
            }
          }
        }
      } else {
        ruta.m += ruta.v * dt
        for (const b of bandada) {
          const a = aves[b.i]
          enRuta(ruta.m - b.atras, a.p)
          // Cada una a su aire: se juntan y se separan un poco, sin bajar de la ruta.
          a.p.z += b.lado + Math.sin(t * 0.5 + b.i * 1.9) * 0.7
          a.p.y += b.alto + 0.5 + Math.sin(t * 0.8 + b.i * 2.3) * 0.45
          colocar(b.i, dt)
        }
        if (ruta.m > 235) {
          for (const b of bandada) malla.setMatrixAt(b.i, NADA)
          ruta = null
        }
      }
      for (const r of ronda) {
        const b = aves[r.i]
        r.a += r.v * (susto > 0 ? 1.7 : 1) / r.rx * dt
        // Nunca por fuera del círculo que se miró: se encoge, no se ensancha.
        const k = 0.86 + 0.14 * Math.sin(t * 0.21 + r.i)
        b.p.set(r.cx + Math.cos(r.a) * r.rx * k, r.y + 0.6 + Math.sin(t * 0.33 + r.i * 2) * 0.6 + Math.min(1, susto) * 1.5 * (susto / 3.5), r.cz + Math.sin(r.a) * r.rz * k)
        colocar(r.i, dt)
      }
      malla.instanceMatrix.needsUpdate = true
      bate.needsUpdate = true
    }
  }
}
