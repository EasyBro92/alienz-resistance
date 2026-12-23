// La rata de los mapas de ciudad.
//
// Isidro, 23/12/2026: «en Marsella creo que pasa una rata, hazla mucho más
// realista, con animación en su movimiento… y que algún personaje la mencione».
// Lo de «creo» lo dice todo: era una bola marrón con un palo, pasaba por la
// cuneta del fondo y no se distinguía. Ahora es un modelo con esqueleto
// (`herramientas/blender/rata.py`) con cuatro movimientos —galopa, anda, olfatea
// y se alza sobre las patas de atrás— que se mezclan según lo que haga, y tiene
// dos recorridos:
//
//   · el CRUCE: pasa de lado a lado por la franja que queda entre los soldados y
//     la línea de la base, que es lo que mejor se ve y donde no se confunde con
//     un enemigo; a mitad de camino se para, se alza y los mira. Ahí avisa a quien
//     escuche (`alPararse`) para que alguien lo comente;
//   · la CUNETA: por un tramo libre del costado, como los demás bichos.
//
// Se mueve como una rata y no como un coche: arranca y frena deprisa, gira el
// cuerpo hacia donde va antes de ir, hace eses, y si se le acerca un alien sale
// disparada.
import * as THREE from 'three'
import { cargadorGLTF } from '../gltf.js'

// A qué velocidad (m/s) pisa cada ciclo sin que los pies patinen, medido en el
// guion de Blender: lo que barre un pie apoyado entre lo que dura el apoyo.
const PASO_CORRER = 0.87
const PASO_ANDAR = 0.18
// Jugando se la ve desde lejos: algo más grande que el modelo.
const TALLA = 1.4
const rand = (a, b) => a + Math.random() * (b - a)

export function crearRata (scene, { algunCuerpo, sePisa, alturaSuelo }) {
  const raiz = new THREE.Group()
  raiz.name = 'ambiente-bicho'
  raiz.visible = false
  scene.add(raiz)
  let mezcla = null
  const acciones = {}
  let pidiendo = false

  // Se baja la primera vez que un mapa la necesita. Si no llega, no hay rata.
  function preparar () {
    if (pidiendo) return
    pidiendo = true
    cargadorGLTF().load('models/rata.glb', gltf => {
      gltf.scene.traverse(o => {
        if (!o.isMesh) return
        o.castShadow = true
        // La caja se calcula con la postura de reposo y al galopar se sale de ella.
        o.frustumCulled = false
      })
      raiz.add(gltf.scene)
      mezcla = new THREE.AnimationMixer(gltf.scene)
      for (const clip of gltf.animations) {
        const a = mezcla.clipAction(clip)
        a.play()
        a.setEffectiveWeight(0)
        acciones[clip.name] = a
      }
    }, undefined, () => { pidiendo = false })
  }

  const r = { activa: false, ruta: [], i: 0, rumbo: 0, vel: 0, quiere: 0, gesto: 'corre', t: 0, vida: 0, susto: 0, G: null, cruce: false, parada: false, talla: 0, yendose: false }
  let avisar = null

  function empezar (ruta, G, cruce) {
    if (!mezcla) return false
    Object.assign(r, { activa: true, ruta, i: 1, vel: 0, vida: 0, susto: 0, G, cruce, parada: false, talla: 0.01, yendose: false, gesto: 'corre', t: rand(0.8, 1.6) })
    r.rumbo = Math.atan2(ruta[1].x - ruta[0].x, ruta[1].z - ruta[0].z)
    r.quiere = rand(2.2, 2.9)
    raiz.position.set(ruta[0].x, piso(ruta[0].x, ruta[0].z), ruta[0].z)
    raiz.rotation.y = r.rumbo
    raiz.scale.setScalar(0.01)
    raiz.visible = true
    return true
  }
  const piso = (x, z) => {
    const y = r.G ? alturaSuelo(r.G, x, z) : 0
    return Number.isFinite(y) && y > -1 ? y : 0
  }

  // De lado a lado por delante de la línea. Con un par de quiebros: una recta de
  // regla es lo que hace un juguete de cuerda.
  function cruzar (G, z, ancho) {
    const lado = Math.random() < 0.5 ? 1 : -1
    const medio = rand(-0.9, 0.9)
    const pasos = [
      [-lado * ancho, z + rand(-0.3, 0.3)], [-lado * ancho * 0.45, z + rand(-0.5, 0.5)],
      [medio, z + rand(-0.2, 0.2)], [lado * ancho * 0.5, z + rand(-0.6, 0.6)], [lado * ancho, z + rand(-0.3, 0.3)]
    ]
    const ruta = pasos.map(([x, zz], i) => ({ x, z: zz, para: i === 2 }))
    return empezar(ruta, G, true)
  }
  // Por la cuneta, a lo largo: haciendo eses donde quepan.
  function porElCostado (tramo) {
    const dir = Math.random() < 0.5 ? 1 : -1
    const ruta = []
    const largo = tramo.z1 - tramo.z0 - 0.6
    const n = Math.max(2, Math.round(largo / 1.8))
    for (let i = 0; i <= n; i++) {
      const z = (dir > 0 ? tramo.z0 + 0.3 : tramo.z1 - 0.3) + dir * largo * i / n
      const x = tramo.x + (i && i < n ? rand(-0.45, 0.45) : 0)
      ruta.push({ x: sePisa(tramo.G, x, z, 1) ? x : tramo.x, z })
    }
    return empezar(ruta, tramo.G, false)
  }

  function ponerGesto (nombre, dura) {
    if (r.gesto === nombre) return
    r.gesto = nombre
    r.t = dura
    if (nombre === 'olfatea' || nombre === 'alza') acciones[nombre]?.reset().play()
  }

  // Devuelve falso cuando ha terminado (se ha escabullido).
  function mover (dt) {
    if (!r.activa) return false
    const p = raiz.position
    r.vida += dt
    r.susto -= dt
    r.t -= dt
    // Un alien cerca (o quien sea, si va por la cuneta): a correr. En el cruce los
    // soldados no la espantan, que pasa por sus pies.
    if (r.susto <= 0 && algunCuerpo((x, z) => Math.hypot(p.x - x, p.z - z) < 2.4, r.cruce)) {
      r.susto = 1.4
      r.quiere = 3.6
      ponerGesto('corre', 1.4)
    }
    if (r.t <= 0) {
      if (r.gesto === 'corre') {
        // En el cruce solo se para donde toca; por la cuneta, a carreras cortas.
        if (r.cruce) { r.t = 1; r.quiere = rand(2.2, 2.9) } else if (Math.random() < 0.6) { ponerGesto('olfatea', rand(0.7, 1.9)); r.quiere = 0 } else { ponerGesto('anda', rand(0.8, 1.6)); r.quiere = rand(0.35, 0.55) }
      } else {
        ponerGesto('corre', rand(0.5, 1.3))
        r.quiere = rand(2.2, 3.2)
      }
    }
    const meta = r.ruta[r.i]
    const dx = meta.x - p.x
    const dz = meta.z - p.z
    const falta = Math.hypot(dx, dz)
    if (falta < 0.22 + r.vel * 0.05) {
      if (meta.para && !r.parada && r.susto <= 0) {
        r.parada = true
        r.quiere = 0
        ponerGesto('alza', 3)
        avisar?.({ x: p.x, z: p.z })
      }
      if (r.i < r.ruta.length - 1) r.i++
      else r.yendose = true
    }
    // El rumbo se gira, no salta; parada, solo se vuelve un poco.
    if (r.quiere > 0) {
      let giro = Math.atan2(dx, dz) - r.rumbo
      giro = Math.atan2(Math.sin(giro), Math.cos(giro))
      r.rumbo += THREE.MathUtils.clamp(giro, -dt * 7, dt * 7)
      // Mientras se da la vuelta no corre: iría de lado.
      r.vel += ((Math.abs(giro) > 0.9 ? 0.4 : r.quiere) - r.vel) * Math.min(1, dt * 7)
    } else r.vel += (0 - r.vel) * Math.min(1, dt * 11)
    const nx = p.x + Math.sin(r.rumbo) * r.vel * dt
    const nz = p.z + Math.cos(r.rumbo) * r.vel * dt
    // Lo que no se pisa le corta el paso: salta al punto siguiente de su camino.
    if (r.G && !r.cruce && !sePisa(r.G, nx, nz, 1)) {
      r.vel = 0
      if (r.i < r.ruta.length - 1) r.i++; else r.yendose = true
    } else { p.x = nx; p.z = nz }
    p.y += (piso(p.x, p.z) - p.y) * Math.min(1, dt * 12)
    raiz.rotation.y = r.rumbo
    if (r.vida > 40) r.yendose = true
    // Sale de un hueco y se mete en otro.
    r.talla = r.yendose ? Math.max(0, r.talla - dt * 5) : Math.min(1, r.talla + dt * 5)
    raiz.scale.setScalar(Math.max(0.01, r.talla * TALLA))
    animar(dt)
    if (r.yendose && r.talla <= 0.02) { recoger(); return false }
    return true
  }

  // Cuánto pesa cada movimiento: por la velocidad que lleva, no por la que quiere.
  function animar (dt) {
    const corre = THREE.MathUtils.smoothstep(r.vel, 0.7, 1.5)
    const anda = THREE.MathUtils.smoothstep(r.vel, 0.05, 0.25) * (1 - corre)
    const quieta = 1 - corre - anda
    const pesos = { corre, anda, alza: r.gesto === 'alza' ? quieta : 0, olfatea: r.gesto === 'alza' ? 0 : quieta }
    const k = Math.min(1, dt * 14)
    for (const [n, a] of Object.entries(acciones)) a.setEffectiveWeight(a.getEffectiveWeight() + (pesos[n] - a.getEffectiveWeight()) * k)
    acciones.corre?.setEffectiveTimeScale(Math.min(3.4, Math.max(1.2, r.vel / TALLA / PASO_CORRER)))
    acciones.anda?.setEffectiveTimeScale(Math.min(3, Math.max(0.6, r.vel / TALLA / PASO_ANDAR)))
    mezcla.update(dt)
  }

  function recoger () {
    r.activa = false
    raiz.visible = false
  }

  return {
    preparar,
    get lista () { return !!mezcla },
    get activa () { return r.activa },
    get posicion () { return raiz.position },
    cruzar,
    porElCostado,
    mover,
    recoger,
    alPararse (fn) { avisar = fn },
    // Para las pruebas.
    estado: () => ({ activa: r.activa, cruce: r.cruce, gesto: r.gesto, vel: +r.vel.toFixed(2), x: +raiz.position.x.toFixed(2), z: +raiz.position.z.toFixed(2), rumbo: +r.rumbo.toFixed(2), pesos: Object.fromEntries(Object.entries(acciones).map(([n, a]) => [n, +a.getEffectiveWeight().toFixed(2)])) })
  }
}
