// Los animales pequeños de tierra y las palomas (23/12; Isidro: «en cada mapa mejora los
// efectos, el agua, los vehículos, los animales»). Eran tres o cuatro bolas sin patas que
// se deslizaban. Ahora tienen cuerpo de una pieza, patas que pisan y su manera de andar:
// la lagartija serpentea, el cangrejo va de lado levantando las pinzas y la liebre salta
// recogiendo y estirando las patas. Miran a -z.
import * as THREE from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'

const V3 = (x, y, z) => new THREE.Vector3(x, y, z)
const PIEL = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85 })

function tintar (g, arriba, abajo = arriba) {
  // Lomo de un color y panza de otro, según mire cada vértice.
  const n = g.attributes.normal; const c = new Float32Array(n.count * 3)
  const a = new THREE.Color(arriba); const b = new THREE.Color(abajo); const m = new THREE.Color()
  for (let i = 0; i < n.count; i++) m.lerpColors(b, a, THREE.MathUtils.smoothstep(n.getY(i), -0.5, 0.35)).toArray(c, i * 3)
  g.setAttribute('color', new THREE.BufferAttribute(c, 3))
  g.deleteAttribute('uv')
  return g.index ? g.toNonIndexed() : g
}
const bola = (x, y, z, rx, ry, rz, arriba, abajo, giro = 0) => {
  const g = new THREE.SphereGeometry(1, 12, 8)
  g.scale(rx, ry, rz); g.rotateX(giro); g.translate(x, y, z)
  return tintar(g, arriba, abajo)
}
// Un cuerpo de revolución tendido a lo largo de z: [z, radio, alto del centro].
function huso (perfil, ancho, arriba, abajo) {
  const g = new THREE.CylinderGeometry(1, 1, 1, 10, perfil.length - 1, true)
  const p = g.attributes.position
  for (let i = 0; i < p.count; i++) {
    const k = Math.min(perfil.length - 1, Math.floor(i / 11)); const [z, r, y] = perfil[k]
    const an = (i % 11) / 10 * Math.PI * 2
    p.setXYZ(i, Math.cos(an) * r * ancho, y + Math.sin(an) * r, z)
  }
  g.index.array.reverse()
  g.computeVertexNormals()
  // Que miren hacia fuera, gire como gire el cilindro.
  const n = g.attributes.normal; const [, , y0] = perfil[1]
  let fuera = 0
  for (let i = 11; i < 22; i++) fuera += n.getX(i) * p.getX(i) + n.getY(i) * (p.getY(i) - y0)
  if (fuera < 0) { g.index.array.reverse(); g.computeVertexNormals() }
  return tintar(g, arriba, abajo)
}
function pieza (lista) {
  const m = new THREE.Mesh(mergeGeometries(lista), PIEL)
  m.castShadow = true
  return m
}
// Una pata de tramos: del origen hacia los puntos que se den.
function pata (puntos, radio, color) {
  const trozos = []
  for (let i = 1; i < puntos.length; i++) {
    const a = puntos[i - 1]; const b = puntos[i]; const d = b.clone().sub(a); const l = d.length()
    const g = new THREE.CylinderGeometry(radio * (1 - 0.25 * i), radio * (1.15 - 0.2 * i), l, 6)
    g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(V3(0, 1, 0), d.divideScalar(l)))
    g.translate((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2)
    trozos.push(tintar(g, color))
  }
  return pieza(trozos)
}
const OJO = 0x0c0a08

export const HECHURAS = {
  lagartija () {
    const g = new THREE.Group(); const A = 0x7c8445; const B = 0xc9c08a
    const tronco = pieza([
      huso([[0.13, 0.026, 0.05], [0.06, 0.042, 0.052], [-0.03, 0.046, 0.054], [-0.1, 0.034, 0.057], [-0.13, 0.027, 0.06]], 1.25, A, B),
      ...[-1, 1].map(s => bola(s * 0.022, 0.056, 0, 0.006, 0.02, 0.13, 0x4d4a22, A))            // las dos rayas del lomo
    ])
    const cabeza = pieza([
      huso([[0.02, 0.027, 0.06], [-0.03, 0.036, 0.064], [-0.075, 0.026, 0.06], [-0.11, 0.006, 0.056]], 1.15, A, B),
      ...[-1, 1].map(s => bola(s * 0.033, 0.076, -0.035, 0.009, 0.009, 0.011, OJO))
    ])
    cabeza.position.z = -0.12
    const cola = [0, 1, 2, 3].map(i => {
      const r = [0.026, 0.02, 0.013, 0.007, 0.001]
      const m = pieza([huso([[-0.005, r[i], 0], [0.045, (r[i] + r[i + 1]) / 2, 0], [0.095, r[i + 1], 0]], 1.05, A, B)])
      return m
    })
    cola[0].position.set(0, 0.048, 0.12); tronco.add(cola[0])
    for (let i = 1; i < 4; i++) { cola[i].position.z = 0.085; cola[i - 1].add(cola[i]) }
    const patas = []
    for (const [s, z] of [[-1, -0.08], [1, -0.08], [-1, 0.09], [1, 0.09]]) {
      const m = pata([V3(0, 0, 0), V3(s * 0.055, 0.012, z < 0 ? -0.02 : 0.02), V3(s * 0.075, -0.046, z < 0 ? -0.045 : 0)], 0.011, A)
      m.position.set(s * 0.035, 0.05, z); tronco.add(m); patas.push(m)
    }
    g.add(tronco); tronco.add(cabeza)
    g.scale.setScalar(1.7)
    const caja = new THREE.Group(); caja.add(g)
    let f = 0
    caja.userData.mover = (dt, v) => {
      f += dt * (v ? 26 : 0)
      const o = Math.sin(f) * (v ? 1 : 0.3)
      tronco.rotation.y = o * 0.14; cabeza.rotation.y = -o * 0.2
      cabeza.rotation.x = v ? 0 : 0.18 + Math.max(0, Math.sin(performance.now() * 0.009)) * 0.16        // parada, cabecea
      cola.forEach((c, i) => { c.rotation.y = Math.sin(f - 0.8 - i * 0.7) * (v ? 0.34 : 0.12) })
      patas.forEach((p, i) => { const k = Math.sin(f + (i === 0 || i === 3 ? 0 : Math.PI)); p.rotation.y = v ? k * 0.6 : 0; p.position.y = 0.05 + (v ? Math.max(0, k) * 0.012 : 0) })
    }
    return caja
  },
  cangrejo () {
    const g = new THREE.Group(); const A = 0xb5482c; const B = 0xe0b08a
    const cuerpo = pieza([
      bola(0, 0.1, 0, 0.15, 0.06, 0.11, A, B), bola(0, 0.125, 0.01, 0.12, 0.045, 0.085, 0xa03c24, A),
      ...[-1, 1].flatMap(s => [bola(s * 0.045, 0.17, -0.095, 0.008, 0.028, 0.008, A), bola(s * 0.045, 0.2, -0.097, 0.015, 0.015, 0.015, OJO)])
    ])
    g.add(cuerpo)
    const patas = []
    for (const s of [-1, 1]) {
      for (let i = 0; i < 4; i++) {
        const z = -0.05 + i * 0.045; const ab = (i - 1.3) * 0.035
        const m = pata([V3(0, 0, 0), V3(s * 0.1, 0.055, ab), V3(s * 0.185, -0.085, ab * 2)], 0.016, i % 2 ? A : 0xc75a38)
        m.position.set(s * 0.11, 0.095, z); g.add(m); patas.push([m, s, i])
      }
    }
    const pinzas = [-1, 1].map(s => {
      const m = pieza([
        tintar(new THREE.CylinderGeometry(0.018, 0.022, 0.13, 6).rotateX(Math.PI / 2.3).translate(s * 0.02, 0.02, -0.06), A),
        bola(s * 0.02, 0.055, -0.15, 0.036, 0.034, 0.06, 0xc9502e, B),
        bola(s * 0.045, 0.07, -0.215, 0.013, 0.015, 0.045, 0xc9502e, 0xf2dcc4), bola(s * -0.005, 0.07, -0.21, 0.01, 0.012, 0.038, 0xc9502e, 0xf2dcc4)
      ])
      m.position.set(s * 0.12, 0.1, -0.06); g.add(m)
      return m
    })
    let f = 0
    const caja = new THREE.Group(); caja.add(g)
    g.rotation.y = Math.PI / 2                                         // anda de lado
    caja.userData.mover = (dt, v) => {
      f += dt * (v ? 17 : 1.5)
      for (const [m, s, i] of patas) { const k = Math.sin(f + i * 1.7 + (s > 0 ? Math.PI : 0)); m.rotation.z = v ? k * 0.22 : 0; m.rotation.y = v ? Math.cos(f + i * 1.7) * 0.18 : 0 }
      cuerpo.position.y = v ? Math.sin(f * 2) * 0.006 : 0
      pinzas.forEach((p, i) => { p.rotation.x = v ? 0.15 : 0.3 + Math.sin(f + i * 2) * 0.3 })          // parado, las levanta
    }
    return caja
  },
  liebre () {
    const g = new THREE.Group(); const A = 0x8f7750; const B = 0xd9cdb4
    const lomo = new THREE.Group(); g.add(lomo)
    const cuerpo = pieza([
      huso([[0.24, 0.02, 0.21], [0.2, 0.09, 0.21], [0.11, 0.125, 0.22], [0, 0.112, 0.225], [-0.11, 0.09, 0.225], [-0.17, 0.05, 0.25]], 0.86, A, B),
      bola(0, 0.25, 0.245, 0.035, 0.04, 0.035, 0x3a3027, 0xf4efe4)
    ])
    lomo.add(cuerpo)
    const cabeza = pieza([
      bola(0, 0.02, -0.03, 0.052, 0.058, 0.075, A, B), bola(0, 0, -0.09, 0.034, 0.034, 0.038, A, B), bola(0, 0.008, -0.127, 0.01, 0.008, 0.008, 0x3a2a24),
      ...[-1, 1].map(s => bola(s * 0.046, 0.035, -0.045, 0.011, 0.014, 0.014, OJO)),
      bola(0, -0.03, 0.03, 0.042, 0.06, 0.05, A, B, 0.6)
    ])
    cabeza.position.set(0, 0.31, -0.18); lomo.add(cabeza)
    const orejas = [-1, 1].map(s => {
      const m = pieza([bola(0, 0.09, 0, 0.02, 0.095, 0.01, A, A), bola(0, 0.165, 0, 0.014, 0.024, 0.011, 0x2b231c), bola(0, 0.085, -0.006, 0.012, 0.07, 0.008, 0xd9a08c)])
      m.position.set(s * 0.024, 0.06, 0.005); m.rotation.z = -s * 0.16; cabeza.add(m); return m
    })
    const tras = [-1, 1].map(s => {
      const m = pieza([bola(0, -0.03, 0, 0.04, 0.085, 0.08, A, A), tintar(new THREE.CapsuleGeometry(0.02, 0.15, 3, 7).rotateX(Math.PI / 2).translate(0, -0.165, -0.05), A, B),
        tintar(new THREE.CylinderGeometry(0.036, 0.018, 0.13, 7).rotateX(-0.25).translate(0, -0.11, 0.045), A)])
      m.position.set(s * 0.075, 0.19, 0.13); lomo.add(m); return m
    })
    const delante = [-1, 1].map(s => { const m = pata([V3(0, 0, 0), V3(0, -0.1, 0.015), V3(0, -0.2, -0.005)], 0.026, A); m.position.set(s * 0.045, 0.21, -0.12); lomo.add(m); return m })
    let f = 0
    const caja = new THREE.Group(); caja.add(g); g.scale.setScalar(1.15)
    caja.userData.mover = (dt, v) => {
      if (v) {
        f += dt * 13
        const s = Math.sin(f)                                          // estirada en el aire, recogida al caer
        lomo.position.y = Math.max(0, s) * 0.16; lomo.rotation.x = -Math.cos(f) * 0.16
        cuerpo.scale.z = 1 + s * 0.14
        tras.forEach((p, i) => { p.rotation.x = -0.2 - s * 1.05 + i * 0.08 }); delante.forEach((p, i) => { p.rotation.x = 0.1 + Math.sin(f + 0.5 + i * 0.25) * 0.95 })
        cabeza.rotation.x = Math.cos(f) * 0.12; orejas.forEach(o => { o.rotation.x = 0.95 + s * 0.15 })
      } else {
        const t = performance.now() * 0.001                            // sentada, mueve las orejas y olfatea
        lomo.position.y += (0 - lomo.position.y) * Math.min(1, dt * 12); lomo.rotation.x += (0.2 - lomo.rotation.x) * Math.min(1, dt * 7); cuerpo.scale.z = 0.94
        tras.forEach(p => { p.rotation.x = -0.2 }); delante.forEach(p => { p.rotation.x = -0.16 })
        cabeza.rotation.x = -0.12 + Math.sin(t * 13) * 0.02; cabeza.rotation.y = Math.sin(t * 0.9) * 0.4
        orejas.forEach((o, i) => { o.rotation.x = 0.08 + Math.max(0, Math.sin(t * 2.3 + i * 2)) * 0.3 })
      }
    }
    return caja
  }
}

// --- las palomas (gaviotas en el mar) ---------------------------------------------
// Un corro que picotea en un claro del costado. Andan a pasitos adelantando la cabeza, y
// si se les acerca alguien o revienta algo, echan a volar todas y se pierden por arriba.
// Dos llamadas: cuerpos y alas, repetidos.
const CUANTAS = 7
export function crearCorro (scene, { sePisa, alturaSuelo, algunCuerpo }) {
  const rand = (a, b) => a + Math.random() * (b - a)
  const cuerpoDe = (lomo, panza, cuello, pico) => mergeGeometries([
    huso([[0.2, 0.004, 0.13], [0.16, 0.022, 0.13], [0.07, 0.052, 0.135], [-0.02, 0.068, 0.145], [-0.09, 0.05, 0.17], [-0.12, 0.034, 0.21]], 0.9, lomo, panza),
    bola(0, 0.225, -0.125, 0.036, 0.036, 0.042, cuello, cuello), bola(0, 0.218, -0.175, 0.009, 0.008, 0.025, pico),
    ...[-1, 1].flatMap(s => [bola(s * 0.031, 0.234, -0.138, 0.007, 0.008, 0.008, 0xd8641c), tintar(new THREE.CylinderGeometry(0.007, 0.006, 0.09, 5).translate(s * 0.028, 0.045, 0), 0xc05a4a)])
  ])
  const TIPOS = {
    paloma: [cuerpoDe(0x7d838f, 0x9aa0aa, 0x4d5f66, 0x3a3634), 0x868c97, 1.15],
    gaviota: [cuerpoDe(0xc4cbd2, 0xffffff, 0xffffff, 0xe8a020), 0xb4bcc4, 1.5]
  }
  const ala = (() => {                                                  // las dos alas en una pieza; `lado` dice de qué lado va cada punto
    const pos = []; const lado = []
    for (const s of [-1, 1]) {
      const p = [[0.03, 0, -0.08], [0.03, 0, 0.09], [0.17, 0, -0.1], [0.16, 0, 0.07], [0.34, 0, 0.03]]
      for (const t of [[0, 2, 1], [2, 3, 1], [2, 4, 3]]) for (const i of t) { pos.push(p[i][0] * s, p[i][1], p[i][2]); lado.push(s) }
    }
    const g = new THREE.BufferGeometry()
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('lado', new THREE.Float32BufferAttribute(lado, 1))
    g.setAttribute('normal', new THREE.Float32BufferAttribute(pos.map((_, i) => i % 3 === 1 ? 1 : 0), 3))
    return g
  })()
  const bate = new THREE.InstancedBufferAttribute(new Float32Array(CUANTAS), 1); ala.setAttribute('bate', bate)
  const matAla = new THREE.MeshStandardMaterial({ roughness: 0.9, side: THREE.DoubleSide })
  matAla.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float lado; attribute float bate;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        // bate = -9: plegada sobre el lomo; si no, el ángulo del aleteo
        float l = abs(transformed.x);
        if (bate < -5.0) transformed = vec3(lado * (0.05 + l * 0.05), -l * 0.02, transformed.z * 0.55 + l * 0.42);
        else { float a = bate * (0.7 + l * 1.6); transformed.x = lado * l * cos(a); transformed.y += l * sin(a); }`)
  }
  matAla.customProgramCacheKey = () => 'ala-corro'
  const cuerpos = new THREE.InstancedMesh(TIPOS.paloma[0], PIEL, CUANTAS); const alas = new THREE.InstancedMesh(ala, matAla, CUANTAS)
  for (const m of [cuerpos, alas]) { m.name = 'ambiente-corro'; m.frustumCulled = false; m.count = 0; scene.add(m) }
  cuerpos.castShadow = true
  const uno = Array.from({ length: CUANTAS }, () => ({ p: V3(0, 0, 0), g: 0, meta: 0, t: 0, pica: 0, vuela: -1, v: V3(0, 0, 0), f: rand(0, 6), paso: 0 }))
  const corro = { fase: 'fuera', t: 3, G: null, talla: 1 }
  const M = new THREE.Matrix4(); const Q = new THREE.Quaternion(); const E = new THREE.Euler(0, 0, 0, 'YXZ'); const S = V3(1, 1, 1)
  const espantar = (x, z) => {
    if (corro.fase !== 'suelo') return
    corro.fase = 'vuelo'; corro.t = 0
    uno.forEach(a => { const d = Math.atan2(a.p.x - x, a.p.z - z) + rand(-0.5, 0.5); a.vuela = rand(0, 0.35); a.v.set(Math.sin(d) * rand(2.5, 4), rand(3.2, 4.6), -Math.abs(Math.cos(d)) * rand(2, 4) - 1.5) })
  }
  return {
    estado: () => ({ fase: corro.fase, donde: uno.map(a => a.p.toArray().map(n => +n.toFixed(1))) }),
    espantar,
    vestir (tipo) {
      corro.tipo = TIPOS[tipo] ? tipo : null; corro.fase = 'fuera'; corro.t = rand(1.5, 4); cuerpos.count = alas.count = 0
      if (!corro.tipo) return
      cuerpos.geometry = TIPOS[tipo][0]; matAla.color.set(TIPOS[tipo][1]); corro.talla = TIPOS[tipo][2]
    },
    mover (dt, elegirTramo) {
      if (!corro.tipo) return
      corro.t += corro.fase === 'fuera' ? -dt : dt
      if (corro.fase === 'fuera') {
        if (corro.t > 0) return
        const tramo = elegirTramo()
        if (!tramo) { corro.t = 6; return }
        corro.G = tramo.G; const z = rand(Math.max(tramo.z0, -26), Math.min(tramo.z1, 0))
        if (!(z > tramo.z0 && z < tramo.z1)) { corro.t = 6; return }
        let hay = 0
        uno.forEach(a => {
          for (let i = 0; i < 9; i++) { a.p.set(tramo.x + rand(-1.3, 1.3), 0, z + rand(-1.8, 1.8)); if (!corro.G || sePisa(corro.G, a.p.x, a.p.z, 1)) { hay++; break } }
          a.p.y = corro.G ? alturaSuelo(corro.G, a.p.x, a.p.z) : 0; a.g = a.meta = rand(0, 6.28); a.t = rand(0, 1.5); a.vuela = -1; a.crece = 0
        })
        if (hay < 4) { corro.t = 6; return }
        corro.fase = 'suelo'; cuerpos.count = alas.count = CUANTAS
      }
      if (corro.fase === 'suelo') {
        algunCuerpo((x, z) => {
          if (!uno.some(a => Math.hypot(a.p.x - x, a.p.z - z) < 2.3)) return false
          espantar(x, z); return true
        })
      }
      let lejos = 0
      uno.forEach((a, i) => {
        let cab = 0; let b = -9; let y = a.p.y
        a.crece = Math.min(1, a.crece + dt * 3)
        if (corro.fase === 'vuelo' && corro.t > a.vuela) {
          a.f += dt * 24; b = Math.sin(a.f) * 0.95 + 0.15
          a.v.y += (1.8 - a.v.y) * dt * 0.8; a.p.addScaledVector(a.v, dt); y = a.p.y
          a.g = Math.atan2(-a.v.x, -a.v.z); cab = 0.35
          if (a.p.y > 13) lejos++
        } else {
          a.t -= dt
          if (a.t <= 0) { a.paso = Math.random() < 0.45 ? rand(0.5, 1.3) : 0; a.t = a.paso || rand(0.7, 2.2); a.meta = a.g + rand(-1.4, 1.4) }
          a.g += (a.meta - a.g) * Math.min(1, dt * 6)
          if (a.paso) {
            const nx = a.p.x - Math.sin(a.g) * dt * 0.42; const nz = a.p.z - Math.cos(a.g) * dt * 0.42
            if (!corro.G || sePisa(corro.G, nx, nz, 1)) { a.p.x = nx; a.p.z = nz } else a.meta += 2
            a.f += dt * 15; cab = Math.sin(a.f) * 0.09
          } else { a.f += dt * 7; cab = -Math.max(0, Math.sin(a.f)) * 0.95 }       // picotea
        }
        E.set(cab, a.g, 0); Q.setFromEuler(E); S.setScalar(corro.talla * a.crece)
        M.compose(V3(a.p.x, y, a.p.z), Q, S); cuerpos.setMatrixAt(i, M)
        M.multiply(new THREE.Matrix4().makeTranslation(0, 0.175, 0)); alas.setMatrixAt(i, M); bate.array[i] = b
      })
      cuerpos.instanceMatrix.needsUpdate = alas.instanceMatrix.needsUpdate = bate.needsUpdate = true
      if (corro.fase === 'vuelo' && (lejos === CUANTAS || corro.t > 9)) { corro.fase = 'fuera'; corro.t = rand(25, 55); cuerpos.count = alas.count = 0 }
    }
  }
}
