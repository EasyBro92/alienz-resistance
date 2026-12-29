import * as THREE from 'three'

// Cómo cae un cuerpo (29/12/2026).
//
// Isidro: «al morir también se entierran en el suelo por momentos». Eran dos
// cosas. La figura se tumbaba TIESA, girando sobre los pies como una tabla, y al
// quedar horizontal medio cuerpo —la mitad de su grueso— estaba bajo el suelo;
// y al segundo se hundía entera a propósito, para quitarse de en medio.
//
// Ahora el cuerpo se desploma: se le doblan las rodillas, acelera como lo que
// cae de verdad (antes frenaba), da un rebote, los brazos llegan tarde, y en cada
// fotograma se mide lo más bajo de su MALLA y se apoya justo ahí. No se hunde
// nunca. Al final los alienz se deshacen en su charco y los soldados se
// desvanecen, que tampoco es hundirse.
//
// Vale para cualquier esqueleto de Meshy (alienz y soldados traen los mismos
// nombres de hueso). LA MADRE trae el suyo (`userData.alCaer`), y lo que no tiene
// huesos (Sherry, las figuras de piezas) cae entero pero igual de apoyado.

const ARRIBA = new THREE.Vector3(0, 1, 0)
const _q = new THREE.Quaternion()
const _qp = new THREE.Quaternion()
const _qi = new THREE.Quaternion()
const _v = new THREE.Vector3()
const _s = new THREE.Vector3()
const _m = new THREE.Matrix4()
const suave = x => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t) }

// La postura en que queda cada caída, en giros sobre los ejes de la FIGURA y
// partiendo del cuerpo estirado: [muslo, rodilla] de cada pierna, cuánto se le
// van los brazos [adelante] y hacia dónde le queda la cabeza.
//   hacia: 1 = de bruces (hacia donde miraba), -1 = de espaldas, 0 = de lado
const POSTURAS = {
  espalda: { hacia: -1, piernas: [[0.55, -0.95], [0.12, -0.2]], brazos: [0.35, -0.15], cabeza: 0.5, tronco: 0.12 },
  bruces: { hacia: 1, piernas: [[0.3, -0.5], [-0.05, -0.12]], brazos: [1.5, 0.2], cabeza: 0.7, tronco: -0.1 },
  lado: { hacia: 0, piernas: [[0.75, -1.1], [0.35, -0.6]], brazos: [0.9, 0.5], cabeza: 0.2, tronco: -0.25 }
}

// Lo que cambia de un alien a otro. `dura`: lo que tarda en tocar el suelo;
// `resbala`: lo que se arrastra (hacia donde cae) y `atras`, lo que sale despedido; `cede`: lo que se le doblan
// las rodillas antes de caer; `aguanta`: lo que se tambalea primero.
const CAIDAS = {
  walker: { formas: ['espalda', 'lado', 'espalda'], dura: 0.55, resbala: 0.25, cede: 0.6 },
  runner: { formas: ['bruces'], dura: 0.38, resbala: 1.4, cede: 0.35 },
  armored: { formas: ['bruces', 'lado'], dura: 0.75, resbala: 0.05, cede: 1, aguanta: 0.2 },
  spitter: { formas: ['lado'], dura: 0.6, resbala: 0.1, cede: 0.7 },
  tank: { formas: ['espalda'], dura: 0.85, resbala: 0.1, cede: 0.5, aguanta: 0.45 },
  leaper: { formas: ['lado'], dura: 0.6, resbala: 0.3, atras: 1.3, cede: 0.2, vuela: 1.1 },
  healer: { formas: ['lado'], dura: 0.7, resbala: 0.05, cede: 0.9, gira: 2.6 },
  burrower: { formas: ['bruces', 'lado'], dura: 0.6, resbala: 0.15, cede: 0.8 },
  soldado: { formas: ['espalda', 'lado', 'espalda'], dura: 0.55, resbala: 0.3, cede: 0.7 }
}

const HUESOS = {
  tronco: ['Spine01', 'Spine'],
  cabeza: ['Head'],
  muslos: ['LeftUpLeg', 'RightUpLeg'],
  rodillas: ['LeftLeg', 'RightLeg'],
  brazos: ['LeftArm', 'RightArm'],
  codos: ['LeftForeArm', 'RightForeArm'],
  manos: ['LeftHand', 'RightHand'],
  pies: ['LeftFoot', 'RightFoot']
}

// El giro de cada hueso con el cuerpo estirado, sacado de las matrices de enlace
// (es la postura en que se montó la malla: de pie y con los brazos abiertos).
function giroDeReposo (piel) {
  const { bones, boneInverses } = piel.skeleton
  const mundo = new Map()
  bones.forEach((b, i) => {
    _m.copy(boneInverses[i]).invert()
    const q = new THREE.Quaternion()
    _m.decompose(_v, q, _s)
    mundo.set(b, q)
  })
  const reposo = new Map()
  for (const [b, q] of mundo) {
    const p = mundo.get(b.parent)
    if (p) reposo.set(b, p.clone().invert().multiply(q))
  }
  return reposo
}

// `pegado`: cayó peleando con alguien delante. Hacia delante no hay sitio.
export function crearCaida (raiz, { clave = 'soldado', suelo = 0, pegado = false } = {}) {
  const def = CAIDAS[clave] ?? CAIDAS.walker
  const talla = raiz.scale.x
  const lado = Math.random() < 0.5 ? -1 : 1
  let forma = def.formas[Math.floor(Math.random() * def.formas.length)]
  // (De lado y no de espaldas: a casi todos les sale una cola o una joroba por
  // detrás, y tumbados sobre ella se quedaban en el aire.)
  if (pegado && forma === 'bruces') forma = 'lado'
  const postura = POSTURAS[forma]

  // La figura deja de animarse sola: desde aquí manda la caída.
  const mallas = []
  let piel = null
  raiz.traverse(o => {
    if (!o.isMesh) return
    if (o.isSkinnedMesh) { o.onBeforeRender = () => {}; if (!piel && !o.userData.coraza) piel = o }
    // La mancha de sombra de los pies giraba con el cuerpo y quedaba de pie,
    // clavada en el suelo como un plato.
    if (o.material?.isMeshBasicMaterial && o.material.transparent) { o.visible = false; return }
    if (!o.userData.coraza) mallas.push(o)
  })
  const dentro = o => { for (let p = o; p && p !== raiz; p = p.parent) if (!p.visible) return false; return true }
  // ¿Es del tronco (con cabeza y cola) o de un brazo o una pierna? Lo dice el hueso
  // que más manda en el vértice.
  const delTronco = (o, i) => {
    if (!o.isSkinnedMesh || !o.geometry.attributes.skinIndex) return true
    const { skinIndex, skinWeight } = o.geometry.attributes
    let mejor = 0
    for (let j = 1; j < 4; j++) if (skinWeight.getComponent(i, j) > skinWeight.getComponent(i, mejor)) mejor = j
    for (let b = o.skeleton.bones[skinIndex.getComponent(i, mejor)]; b?.isBone; b = b.parent) if (/Arm$|UpLeg$/.test(b.name)) return false
    return true
  }
  // Con qué se mide lo más bajo: unos doscientos vértices repartidos por la malla
  // (a LA MADRE más: las puntas de sus patas son cuatro vértices).
  // Sin los adornos, si se ve la piel: el taladro o la jeringa no aguantan al
  // cuerpo. (Sherry es una estatua: su piel está escondida y se mide la malla quieta.)
  const conPiel = !raiz.userData.alCaer && mallas.some(o => o.isSkinnedMesh && dentro(o))
  const visibles = mallas.filter(o => dentro(o) && (!conPiel || o.isSkinnedMesh))
  const total = visibles.reduce((n, o) => n + o.geometry.attributes.position.count, 0)
  const muestras = []
  for (const o of visibles) {
    const n = o.geometry.attributes.position.count
    const paso = Math.max(1, Math.floor(n / Math.max(6, (clave === 'boss' ? 900 : 220) * n / total)))
    for (let i = 0; i < n; i += paso) muestras.push([o, i, delTronco(o, i)])
  }
  // Lo más bajo de todo el cuerpo o, con `soloTronco`, sin contar brazos ni piernas.
  const loMasBajo = soloTronco => {
    let min = Infinity
    raiz.updateMatrixWorld(true)
    for (const o of visibles) o.isSkinnedMesh && o.skeleton.update()
    for (const [o, i, tronco] of muestras) {
      if (soloTronco && !tronco) continue
      const y = o.getVertexPosition(i, _v).applyMatrix4(o.matrixWorld).y
      if (y < min) min = y
    }
    return min
  }

  const h = {}
  const huesos = []
  if (piel && !raiz.userData.alCaer) {
    const reposo = giroDeReposo(piel)
    const busca = n => { let r = null; raiz.traverse(o => { if (!r && o.isBone && o.name === n) r = o }); return r }
    for (const [k, nombres] of Object.entries(HUESOS)) h[k] = k === 'tronco' || k === 'cabeza' ? nombres.map(busca).find(Boolean) : nombres.map(busca)
    // La cadera también se endereza: el Saltador corre con ella echada adelante y,
    // al volcarlo de lado, el cuerpo entero quedaba apuntando al cielo.
    raiz.updateMatrixWorld(true)
    const cadera = piel.skeleton.bones[0]
    if (cadera.name === 'Hips') {
      _m.copy(piel.skeleton.boneInverses[0]).invert().decompose(_v, _q, _s)
      reposo.set(cadera, cadera.parent.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(piel.getWorldQuaternion(_qp)).multiply(_q))
    }
    piel.skeleton.bones.forEach(b => { if (reposo.has(b)) huesos.push({ b, de: b.quaternion.clone(), a: reposo.get(b) }) })
  }

  const gesto = raiz.userData.gesto
  const gesto0 = gesto?.quaternion.clone()
  const q0 = raiz.quaternion.clone()
  const pos0 = raiz.position.clone()
  // Hacia dónde mira la figura (los modelos miran a -Z) y hacia dónde cae.
  const frente = new THREE.Vector3(0, 0, -1).applyQuaternion(q0).setY(0).normalize()
  const costado = new THREE.Vector3().crossVectors(frente, ARRIBA)
  const hacia = postura.hacia ? frente.clone().multiplyScalar(postura.hacia).addScaledVector(costado, lado * 0.25).normalize()
    : costado.clone().multiplyScalar(lado).addScaledVector(frente, -0.08).normalize()
  const eje = new THREE.Vector3().crossVectors(ARRIBA, hacia).normalize()
  const ejes = { x: new THREE.Vector3(), z: new THREE.Vector3(), y: new THREE.Vector3() }
  const gira = (b, e, ang) => {
    if (!b || !ang) return
    b.parent.getWorldQuaternion(_qp)
    _q.setFromAxisAngle(ejes[e], ang)
    b.quaternion.premultiply(_qi.copy(_qp).invert().multiply(_q).multiply(_qp))
  }

  // Los miembros se vencen por su peso. Con la postura a secas, un brazo o una
  // pierna que quedaba debajo hacía de puntal y el cuerpo «tendido» se sostenía a
  // medio metro del suelo. Gira `b` para que `punta` quede a la altura `alto`.
  const vence = (b, punta, alto, cuanto) => {
    if (!b || !punta) return
    b.getWorldPosition(_s)
    punta.getWorldPosition(_v).sub(_s)
    const largo = _v.length()
    if (largo < 1e-4) return
    const dy = Math.max(-largo * 0.98, Math.min(largo * 0.98, alto - _s.y))
    const llano = Math.hypot(_v.x, _v.z) || 1e-4
    const k = Math.sqrt(largo * largo - dy * dy) / llano
    const destino = new THREE.Vector3(_v.x * k, dy, _v.z * k).normalize()
    b.parent.getWorldQuaternion(_qp)
    _q.setFromUnitVectors(_v.normalize(), destino).slerp(_qi.identity(), 1 - cuanto)
    b.quaternion.premultiply(_qi.copy(_qp).invert().multiply(_q).multiply(_qp))
    b.updateMatrixWorld(true)
  }

  const aguanta = def.aguanta ?? 0
  const dura = def.dura * (0.9 + Math.random() * 0.2)
  const acaba = aguanta + dura
  let quieto = false
  let sonado = false

  return {
    acaba,
    // Coloca el cuerpo en el segundo `t` desde que cayó. Devuelve true una vez:
    // en el fotograma en que da contra el suelo.
    poner (t) {
      if (quieto) return false
      const k = Math.min(1, Math.max(0, (t - aguanta) / dura))
      const tras = Math.max(0, t - acaba)
      if (raiz.userData.alCaer) {
        raiz.userData.alCaer(k, t)
      } else {
        // Acelera hasta dar en el suelo, y ahí un rebote que se apaga.
        const rebote = tras > 0 ? Math.abs(Math.sin(tras * 13)) * Math.exp(-tras * 7) * 0.09 : 0
        const caido = (k * k * (0.35 + 0.65 * k)) - rebote
        const tambaleo = aguanta && k === 0 ? Math.sin(t * 13) * 0.09 : 0
        raiz.quaternion.copy(q0)
        if (def.gira) raiz.quaternion.premultiply(_q.setFromAxisAngle(ARRIBA, lado * def.gira * suave(t / (acaba * 0.9))))
        if (tambaleo) raiz.quaternion.premultiply(_q.setFromAxisAngle(frente, tambaleo))
        raiz.quaternion.premultiply(_q.setFromAxisAngle(eje, caido * Math.PI / 2))
        const va = suave(t / (acaba + 0.35))
        const arrastra = def.resbala * talla * va * (def.vuela ? 1 : k)
        const atras = (def.atras ?? 0) * talla * va
        raiz.position.x = pos0.x + hacia.x * arrastra - frente.x * atras
        raiz.position.z = pos0.z + hacia.z * arrastra - frente.z * atras

        if (huesos.length) {
          // De como estaba a como queda: el cuerpo se suelta.
          const suelta = suave(t / (acaba * 0.8))
          for (const o of huesos) o.b.quaternion.copy(o.de).slerp(o.a, suelta)
          // Y lo que se inclinaba al andar o al pegar (el grupo de los gestos).
          if (gesto) { gesto.quaternion.copy(gesto0).slerp(_q.identity(), suelta); gesto.position.multiplyScalar(0.9) }
          raiz.updateMatrixWorld(true)
          ejes.y.copy(ARRIBA).applyQuaternion(raiz.quaternion)
          ejes.z.set(0, 0, -1).applyQuaternion(raiz.quaternion)
          ejes.x.crossVectors(ejes.z, ejes.y)
          // Ceden las rodillas: es lo que separa desplomarse de volcar.
          const cede = Math.sin(Math.min(1, k * 1.15) * Math.PI) * def.cede + (aguanta ? suave(t / aguanta) * (1 - k) * 0.35 : 0)
          const queda = suave(k)
          for (const i of [0, 1]) {
            const [muslo, rodilla] = postura.piernas[lado > 0 ? i : 1 - i]
            gira(h.muslos[i], 'x', muslo * queda + cede * 0.75)
            gira(h.rodillas[i], 'x', rodilla * queda - cede * 1.5)
          }
          gira(h.tronco, 'x', postura.tronco * queda - cede * 0.35)
          gira(h.cabeza, 'x', -postura.hacia * 0.5 * Math.sin(k * Math.PI) + 0.1)
          gira(h.cabeza, 'y', lado * postura.cabeza * queda)
          // Los brazos se quedan atrás mientras cae y llegan al suelo los últimos.
          const tarde = suave((t - aguanta) / (dura * 1.35))
          const alAire = Math.sin(Math.min(1, k) * Math.PI) * (postura.hacia < 0 ? 1.2 : 0.5)
          for (const i of [0, 1]) {
            gira(h.brazos[i], 'x', postura.brazos[lado > 0 ? i : 1 - i] * tarde + alAire)
            gira(h.codos[i], 'x', 0.45 * tarde)
          }
          const cuanto = suave((k - 0.4) / 0.6)
          if (cuanto > 0) {
            const alto = loMasBajo(true) + 0.07 * talla
            for (const i of [0, 1]) {
              vence(h.muslos[i], h.pies[i], alto, cuanto)
              vence(h.brazos[i], h.codos[i], alto, cuanto)
              vence(h.codos[i], h.manos[i], alto, cuanto)
            }
          }
        }
      }
      raiz.userData.colocarAdornos?.(t)
      // Y al suelo: apoyado en lo más bajo de su malla, ni hundido ni en el aire.
      const apoyado = raiz.position.y + suelo - loMasBajo() - 0.015 * talla
      const vuelo = def.vuela && k < 1 ? Math.sin(k * Math.PI) * def.vuela : 0
      // Quien muere en el aire (el Saltador, a medio brinco) baja cayendo.
      const cayendo = pos0.y - 5 * t * t
      raiz.position.y = Math.max(apoyado + vuelo, pos0.y > suelo + 0.3 ? cayendo : -Infinity)
      raiz.updateMatrixWorld(true)
      if (tras > 0.6 && raiz.position.y <= apoyado + 0.01) quieto = true
      if (k >= 1 && !sonado) { sonado = true; return true }
      return false
    }
  }
}

// El final de un alien: se deshace en su propio charco. La figura se mete en un
// grupo derecho a ras de suelo y es el GRUPO el que se aplasta; aplastando la
// figura, ya tumbada, se estiraba de lado.
export function crearDerretido (raiz, escena, suelo) {
  const c = new THREE.Box3().setFromObject(raiz).getCenter(new THREE.Vector3())
  const g = new THREE.Group()
  g.position.set(c.x, suelo + 0.02, c.z)
  escena.add(g)
  g.updateMatrixWorld(true)
  g.attach(raiz)
  raiz.traverse(o => { if (o.isMesh) o.castShadow = false })
  return {
    objeto: g,
    poner (k) {
      const e = k * k * (3 - 2 * k)
      const ancho = 1 + 0.16 * e - 0.5 * Math.max(0, (k - 0.7) / 0.3) ** 2
      g.scale.set(ancho, Math.max(0.015, 1 - e), ancho)
    }
  }
}

// El de un soldado: se desvanece punto a punto. Con `alphaHash` y no con
// transparencia, que dejaba ver el cuerpo por dentro.
export function crearDesvanecido (objetos) {
  const mios = new Map()
  for (const raiz of objetos) {
    raiz.traverse(o => {
      if (!o.isMesh || !o.visible || Array.isArray(o.material)) return
      if (!mios.has(o.material)) {
        const m = o.material.clone()
        m.alphaHash = true
        mios.set(o.material, m)
      }
      o.material = mios.get(o.material)
      o.castShadow = false
    })
  }
  return {
    poner (k) { for (const m of mios.values()) m.opacity = 1 - k },
    soltar () { for (const m of mios.values()) m.dispose() }
  }
}

// El arma se le va de las manos: cae a su lado, da en el suelo y queda tumbada.
export function crearArmaSuelta (arma, escena, suelo) {
  escena.attach(arma)
  const y0 = arma.position.y
  const q0 = arma.quaternion.clone()
  // Tumbada: el cañón (‑Z del arma) horizontal y girada sobre un costado.
  const d = new THREE.Vector3(0, 0, -1).applyQuaternion(q0).setY(0)
  if (d.lengthSq() < 0.01) d.set(1, 0, 0)
  const tumbada = new THREE.Quaternion().setFromAxisAngle(ARRIBA, Math.atan2(-d.x, -d.z) + (Math.random() - 0.5) * 1.6)
    .multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), Math.PI / 2))
  const va = new THREE.Vector3((Math.random() - 0.5) * 0.9, 0, -0.3 + Math.random() * 0.5)
  const x0 = arma.position.x
  const z0 = arma.position.z
  const alto = suelo + 0.05
  const cae = Math.sqrt(Math.max(0.05, y0 - alto) / 4.9)
  return {
    objeto: arma,
    poner (t) {
      const k = Math.min(1, t / cae)
      const tras = Math.max(0, t - cae)
      arma.position.set(x0 + va.x * k, tras > 0 ? alto + Math.abs(Math.sin(tras * 12)) * 0.07 * Math.exp(-tras * 8) : y0 - 4.9 * t * t, z0 + va.z * k)
      arma.quaternion.copy(q0).slerp(tumbada, suave(k))
    }
  }
}
