import * as THREE from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { brilla, CAPA_BRILLO } from '../systems/resplandor.js'

// La torre alienígena del fondo, la que se revienta al ganar (01/01/2027).
//
// Isidro, dos veces: «siguen sin gustarme las torres que se destruyen». Eran
// cúpulas y antenas de piezas sueltas, y al caer solo se ladeaban y se apagaban.
// Ahora es una garra de cinco cuernos cerrada sobre un corazón de energía
// (`herramientas/blender/torre_alien.py`) y se rompe DE VERDAD: cada cuerno viene
// partido en tres trozos, que se van soltando mientras la tropa dispara, caen con
// su peso, ruedan por el nido y se quedan donde paren. Al final el corazón
// revienta y se lleva por delante lo que quedara en pie.
//
// Mientras se juega va todo fundido en seis llamadas de dibujado; los trozos
// sueltos solo salen a escena cuando empieza el asalto.

const N = 5
const ALTO_NUCLEO = 18.8
// Lo que levanta el nido del suelo según lo lejos que se esté de su centro (el
// mismo perfil del guion de Blender): por ahí ruedan los trozos al caer.
const PERFIL = [[0, 3.4], [3.6, 3.4], [4.5, 5], [5.9, 6], [8, 5.3], [11.6, 2.6], [15.2, 0.5], [17.2, 0]]
function altoDelNido (r) {
  for (let i = 1; i < PERFIL.length; i++) {
    const [r1, y1] = PERFIL[i]
    if (r > r1) continue
    const [r0, y0] = PERFIL[i - 1]
    return y0 + (y1 - y0) * (r - r0) / (r1 - r0)
  }
  return 0
}

const ARRIBA = new THREE.Vector3(0, 1, 0)

// El tono del caparazón cambia de un tramo a otro; la luz, no: el verde es lo que
// dice «alienígena» en todo el juego.
const TONOS = [0xffffff, 0xffd9ec, 0xe9ffd2]

const TAPA = new THREE.MeshBasicMaterial({
  color: 0x000000, side: THREE.DoubleSide, fog: false, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1
})

function materialNucleo () {
  return new THREE.ShaderMaterial({
    uniforms: { t: { value: 0 }, furia: { value: 0 }, vida: { value: 1 } },
    vertexShader: `
      uniform float t; uniform float furia;
      varying vec3 vN; varying vec3 vV; varying vec3 vP;
      void main () {
        vP = position;
        float o = sin(position.x * 1.7 + t * 2.1) * sin(position.y * 1.9 - t * 1.7) * sin(position.z * 1.6 + t * 1.3);
        vec3 p = position * (1.0 + o * (0.07 + furia * 0.16) + sin(t * (3.0 + furia * 9.0)) * 0.03);
        vec4 v = modelViewMatrix * vec4(p, 1.0);
        vN = normalize(normalMatrix * normal); vV = normalize(-v.xyz);
        gl_Position = projectionMatrix * v;
      }`,
    fragmentShader: `
      uniform float t; uniform float furia; uniform float vida;
      varying vec3 vN; varying vec3 vV; varying vec3 vP;
      float h (vec3 p) { return fract(sin(dot(p, vec3(17.1, 113.5, 71.7))) * 43758.5); }
      float n (vec3 p) {
        vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
        return mix(mix(mix(h(i), h(i + vec3(1,0,0)), f.x), mix(h(i + vec3(0,1,0)), h(i + vec3(1,1,0)), f.x), f.y),
                   mix(mix(h(i + vec3(0,0,1)), h(i + vec3(1,0,1)), f.x), mix(h(i + vec3(0,1,1)), h(i + vec3(1,1,1)), f.x), f.y), f.z);
      }
      void main () {
        vec3 p = vP * 0.55 + vec3(0.0, -t * 0.9, t * 0.35);
        float a = n(p) * 0.65 + n(p * 2.3) * 0.35;
        float vena = smoothstep(0.16, 0.0, abs(a - 0.5));
        float canto = pow(1.0 - max(dot(vN, vV), 0.0), 1.6);
        vec3 c = mix(vec3(0.01, 0.16, 0.07), vec3(0.06, 0.85, 0.34), a);
        c += vena * vec3(0.55, 1.0, 0.62) * 0.9 + canto * vec3(0.2, 1.0, 0.5);
        // Al encajar se va poniendo al rojo y luego al blanco.
        c = mix(c, c.g * vec3(1.9, 0.75, 0.22), clamp(furia * 0.85, 0.0, 1.0)) * (1.0 + furia * 0.9);
        gl_FragColor = vec4(c * vida, 1.0);
        #include <colorspace_fragment>
      }`
  })
}

function materialRayo () {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    uniforms: { t: { value: 0 }, fuerza: { value: 1 } },
    vertexShader: `
      varying vec2 vU; varying float vC;
      void main () { vU = uv; vec4 v = modelViewMatrix * vec4(position, 1.0);
        vC = abs(dot(normalize(normalMatrix * normal), normalize(-v.xyz))); gl_Position = projectionMatrix * v; }`,
    fragmentShader: `
      uniform float t; uniform float fuerza; varying vec2 vU; varying float vC;
      void main () {
        float onda = 0.75 + 0.25 * sin(vU.y * 60.0 - t * 9.0);
        float a = pow(vC, 2.2) * (1.0 - vU.y) * (1.0 - vU.y) * onda * 0.34 * fuerza;
        gl_FragColor = vec4(vec3(0.36, 1.0, 0.62) * a, a);
      }`
  })
}

let sombraTex = null
function texturaSombra () {
  if (sombraTex) return sombraTex
  const c = document.createElement('canvas')
  c.width = c.height = 128
  const x = c.getContext('2d')
  const g = x.createRadialGradient(64, 64, 20, 64, 64, 64)
  g.addColorStop(0, 'rgba(8,12,10,.85)')
  g.addColorStop(0.72, 'rgba(8,12,10,.55)')
  g.addColorStop(1, 'rgba(8,12,10,0)')
  x.fillStyle = g
  x.fillRect(0, 0, 128, 128)
  return (sombraTex = new THREE.CanvasTexture(c))
}

let destelloTex = null
function texturaDestello () {
  if (destelloTex) return destelloTex
  const c = document.createElement('canvas')
  c.width = c.height = 128
  const x = c.getContext('2d')
  const g = x.createRadialGradient(64, 64, 0, 64, 64, 64)
  g.addColorStop(0, 'rgba(255,255,255,1)')
  g.addColorStop(0.25, 'rgba(255,255,255,.7)')
  g.addColorStop(0.6, 'rgba(255,255,255,.18)')
  g.addColorStop(1, 'rgba(255,255,255,0)')
  x.fillStyle = g
  x.fillRect(0, 0, 128, 128)
  return (destelloTex = new THREE.CanvasTexture(c))
}

// Chispas y cascotes de la torre, cada cosa en una sola llamada. Las bolas de color
// de `effects.burst` valen para la horda, de lejos; con la cámara al lado de la
// torre eran confeti naranja.
function metralla (g) {
  const CH = 260
  const pos = new Float32Array(CH * 3).fill(0)
  const dato = new Float32Array(CH * 2)
  const geo = new THREE.BufferGeometry()
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3))
  geo.setAttribute('dato', new THREE.BufferAttribute(dato, 2))
  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { escala: { value: 1 } },
    vertexShader: `
      attribute vec2 dato; varying float vV; varying float vT; uniform float escala;
      void main () { vV = dato.x; vT = dato.y; vec4 v = modelViewMatrix * vec4(position, 1.0);
        gl_PointSize = vV > 0.0 ? (0.5 + vV) * escala / -v.z : 0.0; gl_Position = projectionMatrix * v; }`,
    fragmentShader: `
      varying float vV; varying float vT;
      void main () {
        if (vV <= 0.0) discard;
        float d = length(gl_PointCoord - 0.5) * 2.0; float a = smoothstep(1.0, 0.0, d);
        vec3 calor = mix(vec3(1.0, 0.22, 0.03), vec3(1.0, 0.82, 0.45), vV);
        vec3 c = mix(calor, mix(vec3(0.05, 0.6, 0.25), vec3(0.6, 1.0, 0.75), vV), vT);
        gl_FragColor = vec4(c * a * a * (0.6 + vV), a);
      }`
  })
  // Sin resplandor: ya suman luz, y con él eran manchas blancas.
  const nube = new THREE.Points(geo, mat)
  nube.frustumCulled = false
  const ESC = 70
  const piedra = new THREE.TetrahedronGeometry(1, 0)
  piedra.scale(1, 0.45, 0.7)
  const trozosI = new THREE.InstancedMesh(piedra, new THREE.MeshStandardMaterial({ color: 0x3c5560, roughness: 0.7, flatShading: true, fog: false }), ESC)
  trozosI.frustumCulled = false
  trozosI.visible = nube.visible = false
  g.add(nube, trozosI)
  const ch = Array.from({ length: CH }, () => ({ v: new THREE.Vector3(), vida: 0, dura: 1 }))
  const es = Array.from({ length: ESC }, () => ({ p: new THREE.Vector3(), v: new THREE.Vector3(), e: new THREE.Euler(), w: new THREE.Vector3(), t: 0, tam: 0 }))
  let iCh = 0
  let iEs = 0
  const M = new THREE.Matrix4()
  const Q = new THREE.Quaternion()
  const S = new THREE.Vector3()
  const al = k => (Math.random() - 0.5) * 2 * k
  return {
    // En las medidas de la torre, no en metros.
    suelta (p, chispas, cascotes, fuerza, verde = 0) {
      nube.visible = trozosI.visible = true
      for (let n = 0; n < chispas; n++) {
        const c = ch[iCh]
        c.v.set(al(1), al(1) + 0.35, al(1)).normalize().multiplyScalar(fuerza * (0.4 + Math.random()))
        c.vida = c.dura = 0.35 + Math.random() * 0.75
        pos.set([p.x, p.y, p.z], iCh * 3)
        dato[iCh * 2 + 1] = Math.random() < verde ? 1 : 0
        iCh = (iCh + 1) % CH
      }
      for (let n = 0; n < cascotes; n++) {
        const c = es[iEs]
        c.p.copy(p)
        c.v.set(al(1), Math.random() * 0.9, al(1)).multiplyScalar(fuerza * 0.6)
        c.w.set(al(9), al(9), al(9))
        c.tam = 0.35 + Math.random() ** 2 * 1.1
        c.t = 2.2 + Math.random()
        iEs = (iEs + 1) % ESC
      }
    },
    paso (dt) {
      if (!nube.visible) return
      // Tres o cuatro centímetros de chispa a la distancia que sea.
      mat.uniforms.escala.value = window.innerHeight * Math.min(2, window.devicePixelRatio || 1) * 0.16
      for (let n = 0; n < CH; n++) {
        const c = ch[n]
        if (c.vida <= 0) { dato[n * 2] = 0; continue }
        c.vida -= dt
        c.v.y -= 26 * dt
        c.v.multiplyScalar(Math.exp(-dt * 1.3))
        pos[n * 3] += c.v.x * dt; pos[n * 3 + 1] = Math.max(0.2, pos[n * 3 + 1] + c.v.y * dt); pos[n * 3 + 2] += c.v.z * dt
        dato[n * 2] = Math.max(0, c.vida / c.dura)
      }
      geo.attributes.position.needsUpdate = geo.attributes.dato.needsUpdate = true
      for (let n = 0; n < ESC; n++) {
        const c = es[n]
        if (c.t > 0) {
          c.t -= dt
          c.v.y -= 30 * dt
          c.p.addScaledVector(c.v, dt)
          const y = altoDelNido(Math.hypot(c.p.x, c.p.z)) + c.tam * 0.3
          if (c.p.y < y) { c.p.y = y; c.v.y *= -0.3; c.v.x *= 0.5; c.v.z *= 0.5; c.w.multiplyScalar(0.4) }
          c.e.x += c.w.x * dt; c.e.y += c.w.y * dt; c.e.z += c.w.z * dt
        }
        M.compose(c.p, Q.setFromEuler(c.e), S.setScalar(c.tam * Math.min(1, Math.max(0, c.t) * 3)))
        trozosI.setMatrixAt(n, M)
      }
      trozosI.instanceMatrix.needsUpdate = true
    },
    limpia () {
      for (const c of ch) c.vida = 0
      for (const c of es) c.t = c.tam = 0
      dato.fill(0)
      nube.visible = trozosI.visible = false
    }
  }
}

// `cargar()` devuelve la promesa del .glb; `respaldo()`, la base de piezas de
// siempre, por si el modelo no llega (sin conexión la primera vez).
export function torreAlien ({ cargar, respaldo }) {
  const g = new THREE.Group()
  const entera = new THREE.Group()
  const suelta = new THREE.Group()
  suelta.visible = false
  g.add(entera, suelta)

  // El bulto: lo que miden el camino de la tropa, las naves y los pájaros. Está
  // desde el principio aunque el modelo tarde, y no se dibuja nunca.
  const bulto = new THREE.Mesh(new THREE.LatheGeometry(
    [[17, 0], [14.6, 6], [14.8, 12], [13.4, 19], [10, 26], [3, 33], [0, 33.6]].map(([x, y]) => new THREE.Vector2(x, y)), 10),
  TAPA)
  bulto.name = 'bulto'
  bulto.visible = false
  g.add(bulto)

  const sombra = new THREE.Mesh(new THREE.PlaneGeometry(52, 52), new THREE.MeshBasicMaterial({
    map: texturaSombra(), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2
  }))
  sombra.rotation.x = -Math.PI / 2
  sombra.position.y = 0.16
  g.add(sombra)

  const mNucleo = materialNucleo()
  const nucleo = brilla(new THREE.Mesh(new THREE.IcosahedronGeometry(3.3, 4), mNucleo))
  nucleo.position.y = ALTO_NUCLEO
  const mRayo = materialRayo()
  const rayo = new THREE.Mesh(new THREE.CylinderGeometry(1.3, 2.6, 90, 16, 1, true), mRayo)
  rayo.position.y = ALTO_NUCLEO + 45
  const luz = new THREE.MeshBasicMaterial({ color: 0x4dffa0, fog: false })
  g.add(nucleo, rayo)

  // Lo que queda del corazón al reventar: un aro por el suelo y una bola de luz.
  const mOnda = new THREE.MeshBasicMaterial({ color: 0x9dffc8, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false })
  const onda = new THREE.Mesh(new THREE.RingGeometry(0.82, 1, 48), mOnda)
  onda.rotation.x = -Math.PI / 2
  onda.position.y = 1.2
  const mBola = new THREE.SpriteMaterial({ map: texturaDestello(), color: 0xd8ffe6, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })
  const bola = new THREE.Sprite(mBola)
  bola.position.y = ALTO_NUCLEO
  onda.visible = bola.visible = false
  g.add(onda, bola)

  const astillas = metralla(g)

  const d = g.userData
  let piel = null
  let pielV = null
  let trozos = []
  let tendones = null
  let vainas = null
  let variante = 0
  let pendiente = []
  let estado = 'viva'
  let trasFin = 0
  let respaldoG = null
  d.altoNucleo = ALTO_NUCLEO

  cargar().then(gltf => {
    const m = {}
    gltf.scene.updateMatrixWorld(true)
    gltf.scene.traverse(o => { if (o.isMesh) m[o.name] = o })
    piel = m.pie.material
    pielV = m.vainas.material
    for (const x of [piel, pielV]) { x.metalness = 0; x.envMapIntensity = 0.8 }
    piel.roughness = 0.5
    // Sin las coordenadas de textura donde no hacen falta: para fundirlas, todas
    // tienen que traer lo mismo.
    const puesta = o => {
      const geo = o.geometry.clone().applyMatrix4(o.matrixWorld)
      if (/^brillo/.test(o.name)) { geo.deleteAttribute('uv'); geo.deleteAttribute('normal') }
      return geo
    }
    const junta = (lista, mat, tapa) => {
      const malla = new THREE.Mesh(mergeGeometries(lista.map(puesta)), mat)
      if (tapa) {
        const t = new THREE.Mesh(malla.geometry, TAPA)
        t.layers.set(CAPA_BRILLO)
        malla.add(t)
      }
      return malla
    }
    const deGarra = Object.values(m).filter(o => /^garra/.test(o.name))
    const venas = Object.values(m).filter(o => /^brillo-vena/.test(o.name))
    entera.add(junta([m.pie, m.tendones, ...deGarra], piel, true), junta([m.vainas], pielV),
      brilla(junta([...venas, m['brillo-pozo']], luz)))

    // Las piezas sueltas, para el asalto.
    const limpia = (o, mat, tapa) => {
      const x = new THREE.Mesh(o.geometry, mat)
      o.matrixWorld.decompose(x.position, x.quaternion, x.scale)
      if (tapa) { const t = new THREE.Mesh(o.geometry, TAPA); t.layers.set(CAPA_BRILLO); x.add(t) }
      return x
    }
    suelta.add(limpia(m.pie, piel, true))
    tendones = limpia(m.tendones, piel)
    vainas = limpia(m.vainas, pielV)
    const pozo = brilla(limpia(m['brillo-pozo'], luz))
    suelta.add(tendones, vainas, pozo)
    for (let i = 0; i < N; i++) {
      for (let j = 0; j < 3; j++) {
        const o = limpia(m[`garra${i}_${j}`], piel, true)
        const v = brilla(new THREE.Mesh(m[`brillo-vena${i}_${j}`].geometry, luz))
        o.add(v)
        // Para el choque basta con unos cuantos vértices repartidos.
        const p = o.geometry.attributes.position
        const puntos = []
        for (let k = 0; k < p.count; k += Math.max(1, Math.floor(p.count / 40))) puntos.push(new THREE.Vector3().fromBufferAttribute(p, k))
        const caja = new THREE.Box3().setFromPoints(puntos)
        const largo = caja.getSize(new THREE.Vector3()).length()
        suelta.add(o)
        trozos.push({ i, j, o, v, puntos, inercia: largo * largo / 11, casa: o.position.clone(), giroCasa: o.quaternion.clone(), libre: false, vel: new THREE.Vector3(), giro: new THREE.Vector3(), quieto: 0 })
      }
    }
    vestir(variante)
    d.listo = true
    for (const fn of pendiente) fn()
    pendiente = []
  }).catch(e => {
    console.warn('Sin el modelo de la torre, va la de piezas:', e.message)
    respaldoG = respaldo()
    respaldoG.scale.setScalar(1)
    respaldoG.position.set(0, 0, 0)
    g.add(respaldoG)
    nucleo.visible = rayo.visible = false
  })

  function vestir (n) {
    variante = n % TONOS.length
    // Vista desde otro lado en cada tramo: con cinco cuernos torcidos, cambia.
    entera.rotation.y = suelta.rotation.y = [0.1, 0.75, 1.35][variante]
    if (piel) { piel.color.setHex(TONOS[variante]); piel.emissive?.setHex(0) }
  }

  // Se anima sola al dibujarse: así el bucle del juego no tiene que saber de ella.
  nucleo.onBeforeRender = () => {
    const t = performance.now() / 1000
    mNucleo.uniforms.t.value = mRayo.uniforms.t.value = t
    const f = mNucleo.uniforms.furia.value
    // Late; cuando va cayendo, parpadea como un fluorescente que se muere.
    const late = 0.82 + Math.sin(t * (2.6 + f * 6)) * 0.18
    const falla = f > 0.25 && Math.sin(t * 37) * Math.sin(t * 23.7) > 0.75 - f * 0.5 ? 0.35 : 1
    luz.color.setRGB(0.3 + f * 0.9, 1, 0.62 - f * 0.4).multiplyScalar(late * falla)
    mRayo.uniforms.fuerza.value = late * falla * (1 - f * 0.5)
  }

  // --- el derrumbe -------------------------------------------------------------
  const r = new THREE.Vector3()
  const normal = new THREE.Vector3()
  const vp = new THREE.Vector3()
  const tmp = new THREE.Vector3()
  const par = new THREE.Vector3()
  const q = new THREE.Quaternion()

  function soltar (c, fuerza) {
    if (c.libre) return null
    c.libre = true
    c.quieto = 0
    c.v.visible = false
    // Hacia dentro o de lado, sin salir volando: la torre se cae, no explota.
    const a = Math.atan2(c.o.position.z, c.o.position.x) + (Math.random() - 0.5) * 1.4
    const k = fuerza * (0.6 + Math.random() * 0.8)
    c.vel.set(Math.cos(a) * k, fuerza * 0.25, Math.sin(a) * k)
    c.giro.set((Math.random() - 0.5) * 1.6, (Math.random() - 0.5) * 0.8, (Math.random() - 0.5) * 1.6).multiplyScalar(0.5 + fuerza * 0.05)
    astillas.suelta(tmp.copy(c.o.position).applyAxisAngle(ARRIBA, suelta.rotation.y), 26, 9, 15, 0.3)
    return suelta.localToWorld(c.o.position.clone())
  }

  // Un sólido que cae: gravedad, y en el punto más hundido, un empujón hacia fuera
  // del suelo que además lo hace girar. Con eso ruedan, se vencen y se tumban
  // solos, sin escribirle a cada uno cómo.
  function caer (c, dt, golpes) {
    if (c.quieto > 0.5) return
    c.vel.y -= 30 * dt
    c.o.position.addScaledVector(c.vel, dt)
    const w = c.giro.length()
    if (w > 1e-4) c.o.quaternion.premultiply(q.setFromAxisAngle(tmp.copy(c.giro).divideScalar(w), w * dt))
    let hondo = 0
    let peor = null
    for (const p of c.puntos) {
      tmp.copy(p).applyQuaternion(c.o.quaternion).add(c.o.position)
      const h = tmp.y - altoDelNido(Math.hypot(tmp.x, tmp.z))
      if (h < hondo) { hondo = h; peor = p }
    }
    if (!peor) { c.quieto = 0; return }
    r.copy(peor).applyQuaternion(c.o.quaternion)
    tmp.copy(r).add(c.o.position)
    const dist = Math.hypot(tmp.x, tmp.z) || 1
    const pend = (altoDelNido(dist - 0.3) - altoDelNido(dist + 0.3)) / 0.6
    normal.set(tmp.x / dist * pend, 1, tmp.z / dist * pend).normalize()
    c.o.position.addScaledVector(normal, -hondo * 0.7)
    vp.copy(c.giro).cross(r).add(c.vel)
    const entra = vp.dot(normal)
    if (entra < 0) {
      par.copy(r).cross(normal)
      const j = -entra * (entra < -6 ? 1.22 : 1) / (1 + par.lengthSq() / c.inercia)
      c.vel.addScaledVector(normal, j)
      c.giro.addScaledVector(par, j / c.inercia)
      if (entra < -9) golpes.push({ fuerza: Math.min(1, -entra / 30), donde: suelta.localToWorld(tmp.clone()) })
    }
    const roza = Math.exp(-dt * 3.4)
    c.vel.x *= roza
    c.vel.z *= roza
    c.giro.multiplyScalar(Math.exp(-dt * 2.6))
    // Que no acabe flotando más allá de su plataforma (en muchos mapas, el agua).
    const lejos = Math.hypot(c.o.position.x, c.o.position.z)
    if (lejos > 14) { c.vel.x -= c.o.position.x / lejos * (lejos - 14) * dt * 14; c.vel.z -= c.o.position.z / lejos * (lejos - 14) * dt * 14 }
    c.quieto = c.vel.lengthSq() < 1.2 && c.giro.lengthSq() < 0.05 ? c.quieto + dt : 0
  }

  // Empieza el asalto: fuera la fundida y a escena los trozos.
  function romper () {
    if (estado !== 'viva' || !d.listo) return
    estado = 'rota'
    entera.visible = false
    suelta.visible = true
  }

  // Cuándo cae cada trozo durante el tiroteo (de 0 a 1). Primero las puntas,
  // salteadas; luego algún tramo del medio. Los pies aguantan hasta el final.
  const ORDEN = [[0.16, 1, 2], [0.32, 3, 2], [0.46, 0, 2], [0.58, 3, 1], [0.68, 4, 2], [0.78, 1, 1], [0.88, 2, 2]]
  // `k` es lo que lleva encajado. Devuelve dónde se ha roto algo, para que el
  // juego ponga allí el humo y el ruido.
  d.dano = k => {
    if (!d.listo || estado === 'caida') return []
    romper()
    mNucleo.uniforms.furia.value = k * k
    const roto = []
    for (const [cuando, i, j] of ORDEN) {
      if (k < cuando) continue
      for (const c of trozos) {
        if (c.i !== i || c.j < j || c.libre) continue
        const p = soltar(c, 2.5)
        if (p) roto.push(p)
      }
    }
    return roto
  }

  // El corazón revienta y todo lo que quedaba en pie se viene abajo.
  d.arruinar = () => {
    if (estado === 'caida') return
    if (!d.listo) { estado = 'caida'; respaldoG?.userData.arruinar?.(); return }
    romper()
    estado = 'caida'
    d.arruinada = true
    trasFin = 0
    nucleo.visible = rayo.visible = false
    astillas.suelta(nucleo.position, 150, 34, 38, 0.45)
    onda.visible = bola.visible = true
    tendones.visible = vainas.visible = false
    for (const c of trozos) {
      if (c.libre) { c.quieto = 0; c.vel.y += 4 + Math.random() * 5; c.giro.set(Math.random() - 0.5, 0, Math.random() - 0.5).multiplyScalar(2.4) } else soltar(c, c.j === 0 ? 3 : 7 + Math.random() * 5)
    }
  }

  // Un balazo en un sitio del mundo: chispas y alguna esquirla.
  d.impacto = p => { if (d.listo) astillas.suelta(g.worldToLocal(tmp.copy(p)), 5, Math.random() < 0.4 ? 1 : 0, 11, 0.25) }

  // Un paso del derrumbe. Devuelve los golpes contra el suelo.
  d.paso = dt => {
    const golpes = []
    astillas.paso(dt)
    if (estado === 'viva' || !d.listo) return golpes
    // En pasos cortos: a 30 por segundo los trozos grandes se clavaban.
    const n = Math.max(1, Math.ceil(dt / 0.012))
    for (let s = 0; s < n; s++) for (const c of trozos) if (c.libre) caer(c, dt / n, golpes)
    if (estado === 'caida') {
      trasFin += dt
      const a = Math.min(1, trasFin / 0.9)
      onda.scale.setScalar(4 + (1 - (1 - a) ** 2) * 44)
      mOnda.opacity = (1 - a) * 0.8
      const b = Math.min(1, trasFin / 0.5)
      bola.scale.setScalar(26 + b * 44)
      mBola.opacity = (1 - b) ** 1.5
      onda.visible = a < 1
      bola.visible = b < 1
      // Se apaga y se chamusca, pero no a negro puro: se recortaría como un agujero.
      const t = Math.min(1, trasFin / 1.2)
      piel.color.setHex(TONOS[variante]).multiplyScalar(1 - 0.58 * t)
      luz.color.setRGB(1, 0.32, 0.08).multiplyScalar(Math.max(0.12, 1 - trasFin * 0.5))
    }
    return golpes
  }

  // Como nueva, para la partida siguiente.
  d.rehacer = () => {
    if (estado === 'viva') return
    estado = 'viva'
    d.arruinada = false
    entera.visible = nucleo.visible = rayo.visible = true
    suelta.visible = onda.visible = bola.visible = false
    mNucleo.uniforms.furia.value = 0
    astillas.limpia()
    if (tendones) tendones.visible = vainas.visible = true
    for (const c of trozos) {
      c.libre = false
      c.quieto = 0
      c.v.visible = true
      c.o.position.copy(c.casa)
      c.o.quaternion.copy(c.giroCasa)
    }
    vestir(variante)
  }
  d.vestir = n => { d.rehacer(); if (d.listo) vestir(n); else { variante = n; pendiente.push(() => vestir(n)) } }
  return g
}
