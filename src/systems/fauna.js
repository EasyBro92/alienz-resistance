// El animal típico de cada país (01/01/2027).
//
// Isidro: «la gracia de la rata es solo para París, no quiero que salga cada rato; en
// algunos mapas puntuales cambia la rata por un animal típico de ese país… para que el
// soldado que la vea interactúe con ese animal». Siete, hechos en Blender
// (`herramientas/blender/animales.py`), cada uno en su sitio (`fauna` en campana.js).
//
// Pasa UNA vez por partida, y no en todas, en un rato sin alienz cerca: entra de fuera del
// cuadro entre la tropa y la línea, como la rata, se para delante de ellos, mira al que le
// habla, CONTESTA (su gesto y su voz) y sigue. Los grandes también: la cámara mira tan de
// arriba que ni el dromedario tapa a los de detrás, y por el costado del campo (se probó)
// en un móvil quedaban lejos y cortados por el borde.
import * as THREE from 'three'
import { cargadorGLTF } from '../gltf.js'
import { FIELD } from '../config.js'

// talla: cuánto se agranda (un gato a su tamaño son doce píxeles). ritmo: a cuántas veces su
// ciclo de Blender anda. gira: radianes por segundo. grande: le cuesta arrancar y frenar.
// vado: la de Agra cruza el canal del jardín metiendo las patas en el agua (medio ancho, hondo).
// eventos: en qué punto de su gesto (0 a 1) suena o escupe.
const FICHA = {
  gato: { talla: 1.85, ritmo: 2.1, gira: 3.4, eventos: [[0.16, 'voz']] },
  cabra: { talla: 1.15, ritmo: 1.7, gira: 2.6, eventos: [[0.2, 'voz'], [0.69, 'topa']] },
  panda: { talla: 1.15, ritmo: 1.7, gira: 1.9, eventos: [[0.2, 'voz']] },
  capibara: { talla: 1.3, ritmo: 2, gira: 2.2, eventos: [[0.4, 'voz']] },
  dromedario: { talla: 1, ritmo: 1.12, gira: 1.1, grande: true, eventos: [[0.3, 'voz'], [0.655, 'escupe']] },
  vaca: { talla: 1.05, ritmo: 1.2, gira: 1.1, grande: true, vado: [1, 0.2], eventos: [[0.3, 'voz']] },
  alce: { talla: 0.95, ritmo: 1.1, gira: 1.1, grande: true, eventos: [[0.24, 'voz']] }
}
const CUELLO = [['cuello', 0.3], ['nuca', 0.3], ['cabeza', 0.4]]
const rand = (a, b) => a + Math.random() * (b - a)
const ARRIBA = new THREE.Vector3(0, 1, 0)
const v1 = new THREE.Vector3()
const q1 = new THREE.Quaternion()
const q2 = new THREE.Quaternion()

// La mancha de sombra a los pies: en calidad baja no hay sombras de verdad y flotaría.
function mancha () {
  const c = document.createElement('canvas')
  c.width = c.height = 64
  const g = c.getContext('2d')
  const r = g.createRadialGradient(32, 32, 2, 32, 32, 31)
  r.addColorStop(0, 'rgba(0,0,0,.5)'); r.addColorStop(0.6, 'rgba(0,0,0,.26)'); r.addColorStop(1, 'rgba(0,0,0,0)')
  g.fillStyle = r
  g.fillRect(0, 0, 64, 64)
  const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false }))
  m.rotation.x = -Math.PI / 2
  m.position.y = 0.03
  m.renderOrder = 1
  return m
}

export function crearFauna (scene, { algunCuerpo, sePisa, alturaSuelo, half }) {
  const raiz = new THREE.Group()
  raiz.name = 'ambiente-bicho'
  raiz.visible = false
  scene.add(raiz)
  const sombra = mancha()
  raiz.add(sombra)
  const hechos = new Map()       // nombre → { escena, mezcla, acciones, huesos, paso, largo, alto }
  let quien = null
  let a = null                   // el que toca en este mapa, si ya ha llegado
  let camara = null
  let alVer = null
  let alSonar = null
  const e = { activa: false, fase: 'anda', ruta: [], i: 0, para: -1, rumbo: 0, vel: 0, t: 0, G: null, mirada: 0, atiende: null, aQuien: null, hecho: 0, prisa: false, crece: 1, seAchica: false }

  // Se baja al entrar en su mapa. Si no llega, no hay animal.
  function preparar (nombre) {
    quien = nombre
    a = hechos.get(nombre) ?? null
    for (const [n, h] of hechos) h.escena.visible = n === nombre
    if (a || !FICHA[nombre]) return
    cargadorGLTF().load(`models/animal-${nombre}.glb`, gltf => {
      const esc = gltf.scene
      const huesos = {}
      let datos = {}
      esc.traverse(o => {
        if (o.userData?.paso) datos = o.userData
        if (o.isBone) huesos[o.name] = o
        if (!o.isMesh) return
        o.castShadow = true
        o.receiveShadow = true
        o.frustumCulled = false          // la caja es la de la postura de reposo
      })
      const mezcla = new THREE.AnimationMixer(esc)
      const acciones = {}
      for (const clip of gltf.animations) {
        const x = acciones[clip.name] = mezcla.clipAction(clip)
        if (clip.name === 'gracia') { x.setLoop(THREE.LoopOnce); x.clampWhenFinished = true } else x.play()
        x.setEffectiveWeight(0)
      }
      const h = { escena: esc, mezcla, acciones, huesos, previo: {}, paso: datos.paso ?? 0.5, largo: datos.largo ?? 1, alto: datos.alto ?? 1 }
      hechos.set(nombre, h)
      raiz.add(esc)
      esc.visible = quien === nombre
      if (quien === nombre) a = h
    }, undefined, () => {})
  }

  const piso = (x, z) => {
    const y = e.G ? alturaSuelo(e.G, x, z) : 0
    const [ancho, hondo] = FICHA[quien]?.vado ?? [0, 0]
    const baja = hondo * (1 - THREE.MathUtils.smoothstep(Math.abs(x), ancho * 0.9, ancho * 1.7))
    return (Number.isFinite(y) && y > -1 ? y : 0) - baja
  }

  // --- por dónde ---------------------------------------------------------------
  const enCuadro = (x, y, z) => v1.set(x, y, z).project(camara)
  // Desde qué distancia del eje queda fuera del cuadro, a esa profundidad.
  function fuera (lado, z) {
    for (let x = 2; x < 34; x += 0.5) if (Math.abs(enCuadro(lado * x, 0.6, z).x) > 1.03) return x
    return null
  }
  function camino (G) {
    const f = FICHA[quien]
    const z = (FIELD.frontRowZ + FIELD.baseZ) / 2 + 0.1
    const lado = Math.random() < 0.5 ? 1 : -1
    const medio = a.largo * f.talla / 2 + 0.2
    // En pantalla ancha el borde del cuadro puede caer dentro de una casa: entonces sale
    // de donde deja de pisarse, creciendo, como la rata de su agujero.
    const punta = l => {
      const x = fuera(l, z)
      for (let k = half + 0.4; x !== null && k < x; k += 0.5) if (!sePisa(G, l * k, z, 1)) return [l * k, true]
      return x === null ? [l * (half + 3), true] : [l * (x + medio), false]
    }
    const [x0, crece] = punta(-lado)
    const [x1, mengua] = punta(lado)
    const para = rand(-1.4, 1.4)
    const ruta = [{ x: x0, z: z + rand(-0.2, 0.3) }, { x: (x0 + para) / 2, z: z + rand(-0.35, 0.45) }, { x: para, z }, { x: (x1 + para) / 2, z: z + rand(-0.35, 0.45) }, { x: x1, z: z + rand(-0.2, 0.3) }]
    return { ruta, para: 2, crece, mengua }
  }
  // Falso si no está listo.
  function soltar (G) {
    if (!a || !camara || e.activa) return false
    camara.updateMatrixWorld()
    const c = camino(G)
    const [p, s] = c.ruta
    Object.assign(e, { activa: true, fase: 'anda', ruta: c.ruta, i: 1, para: c.para, vel: 0, t: 0, G, mirada: 0, atiende: null, aQuien: null, hecho: 0, prisa: false, crece: c.crece ? 0.02 : 1, seAchica: !!c.mengua, rumbo: Math.atan2(s.x - p.x, s.z - p.z) })
    raiz.position.set(p.x, piso(p.x, p.z), p.z)
    raiz.visible = true
    sombra.scale.set(a.largo * FICHA[quien].talla * 0.5, a.largo * FICHA[quien].talla * 1.05, 1)
    for (const [n, x] of Object.entries(a.acciones)) x.setEffectiveWeight(n === 'anda' ? 1 : 0)
    a.acciones.gracia.stop()
    return true
  }

  // Le han hablado (o nadie tiene nada que decirle): hace lo suyo.
  function contesta (aQuien = null) {
    if (!e.activa || e.fase !== 'para') return
    e.fase = 'gracia'
    e.t = 0
    e.hecho = 0
    e.aQuien = aQuien
    a.acciones.gracia.reset().setEffectiveWeight(0).play()
  }

  // Devuelve falso cuando se ha ido.
  function mover (dt) {
    if (!e.activa || !a) return false
    const f = FICHA[quien]
    const p = raiz.position
    e.t += dt
    const suyo = a.paso * f.talla * f.ritmo
    if (!e.prisa && algunCuerpo((x, z) => Math.hypot(p.x - x, p.z - z) < 3, true)) { e.prisa = true; if (e.fase !== 'anda') { e.fase = 'anda'; if (e.i === e.para) e.i++ } }
    let quiere = 0
    if (e.fase === 'anda') {
      const meta = e.ruta[e.i]
      const dx = meta.x - p.x
      const dz = meta.z - p.z
      const falta = Math.hypot(dx, dz)
      const seDetiene = e.i === e.para && !e.prisa
      if (falta < (seDetiene ? 0.14 : f.grande ? 1.1 : 0.45)) {
        if (seDetiene) {
          e.fase = 'para'
          e.t = 0
          alVer?.({ que: quien, x: p.x, z: p.z, y: f.grande ? p.y + a.alto * f.talla * 0.8 : undefined, mira: d => { e.atiende = d }, contesta })
        } else if (e.i < e.ruta.length - 1) e.i++
        else { recoger(); return false }
      }
      let giro = Math.atan2(dx, dz) - e.rumbo
      giro = Math.atan2(Math.sin(giro), Math.cos(giro))
      const tope = f.gira * (e.prisa ? 1.6 : 1) * dt * Math.min(1, 0.3 + e.vel / suyo)
      e.rumbo += THREE.MathUtils.clamp(giro, -tope, tope)
      quiere = suyo * (e.prisa ? 1.7 : 1) * (Math.abs(giro) > 0.8 ? 0.55 : 1)
      if (seDetiene) quiere *= Math.min(1, 0.22 + falta / (f.grande ? 1.1 : 0.6))
    } else if (e.fase === 'para') {
      if (e.t > 9) contesta()            // se ha cansado de esperar
    } else {
      const clip = a.acciones.gracia
      const k = clip.time / clip.getClip().duration
      while (e.hecho < f.eventos.length && k >= f.eventos[e.hecho][0]) {
        const que = f.eventos[e.hecho++][1]
        a.huesos.cabeza?.getWorldPosition(v1)
        alSonar?.(que, quien, { x: v1.x, y: v1.y, z: v1.z }, e.aQuien)
      }
      if (k > 0.985) { e.fase = 'anda'; e.i = e.para + 1; e.atiende = null }
    }
    e.vel += (quiere - e.vel) * Math.min(1, dt * (f.grande ? 3.2 : 6))
    p.x += Math.sin(e.rumbo) * e.vel * dt
    p.z += Math.cos(e.rumbo) * e.vel * dt
    p.y += (piso(p.x, p.z) - p.y) * Math.min(1, dt * 8)
    raiz.rotation.y = e.rumbo
    if (e.seAchica && e.i === e.ruta.length - 1 && Math.hypot(e.ruta[e.i].x - p.x, e.ruta[e.i].z - p.z) < 0.9) e.crece = Math.max(0.02, e.crece - dt * 2.4)
    else e.crece = Math.min(1, e.crece + dt * 2.4)
    a.escena.scale.setScalar(f.talla * e.crece)
    animar(dt, f)
    return true
  }

  function animar (dt, f) {
    const acc = a.acciones
    const anda = THREE.MathUtils.smoothstep(e.vel / (a.paso * f.talla * f.ritmo), 0.03, 0.3)
    const gracia = e.fase === 'gracia' ? 1 : 0
    const pesos = { anda: anda * (1 - gracia), quieto: (1 - anda) * (1 - gracia), gracia }
    const k = Math.min(1, dt * 7)
    for (const [n, x] of Object.entries(acc)) x.setEffectiveWeight(x.getEffectiveWeight() + (pesos[n] - x.getEffectiveWeight()) * k)
    acc.anda.setEffectiveTimeScale(Math.max(0.35, e.vel / f.talla / a.paso))
    // El giro del cuello se suma a lo que deje el ciclo: hay que quitarlo antes de que
    // vuelva a pasar, que el mezclador no reescribe lo que cree que no ha cambiado.
    for (const [n] of CUELLO) if (a.previo[n]) a.huesos[n].quaternion.copy(a.previo[n])
    a.mezcla.update(dt)
    let quiere = 0
    if (e.atiende && e.fase === 'para') {
      quiere = Math.atan2(e.atiende.x - raiz.position.x, e.atiende.z - raiz.position.z) - e.rumbo
      quiere = THREE.MathUtils.clamp(Math.atan2(Math.sin(quiere), Math.cos(quiere)), -1.15, 1.15)
    }
    e.mirada += (quiere - e.mirada) * Math.min(1, dt * 4)
    for (const [n, parte] of CUELLO) {
      const h = a.huesos[n]
      if (!h) continue
      ;(a.previo[n] ??= new THREE.Quaternion()).copy(h.quaternion)
      h.parent.getWorldQuaternion(q1)
      q2.setFromAxisAngle(ARRIBA, e.mirada * parte)
      h.quaternion.premultiply(q2.premultiply(q1.clone().invert()).multiply(q1))
      h.updateMatrixWorld()
    }
  }

  function recoger () {
    e.activa = false
    raiz.visible = false
  }

  return {
    preparar,
    get lista () { return !!a },
    get activa () { return e.activa },
    get posicion () { return raiz.position },
    soltar,
    mover,
    recoger,
    contesta,
    ponerCamara (c) { camara = c },
    alVerlo (fn) { alVer = fn },
    alSonar (fn) { alSonar = fn },
    estado: () => ({ quien, lista: !!a, activa: e.activa, fase: e.fase, i: e.i, vel: +e.vel.toFixed(2), x: +raiz.position.x.toFixed(2), y: +raiz.position.y.toFixed(2), z: +raiz.position.z.toFixed(2), rumbo: +e.rumbo.toFixed(2), mirada: +e.mirada.toFixed(2), prisa: e.prisa, ruta: e.ruta.map(r => [+r.x.toFixed(1), +r.z.toFixed(1)]) }),
    raiz
  }
}
