import * as THREE from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { FIELD } from '../config.js'
import { fieldWidth } from '../world.js'
import { crearAves } from './aves.js'
import { tramoLibre, sePisa, alturaSuelo } from './navegacion.js'
import { crearRata } from './rata.js'

// Vida del escenario. Nada de esto toca la partida: son cosas que pasan por su
// cuenta para que el sitio no parezca una maqueta parada. Todo va por encima o
// por fuera de los carriles, para no competir con lo que el jugador tiene que
// leer.
export function createAmbient (scene) {
  const rand = (a, b) => a + Math.random() * (b - a)
  const half = fieldWidth / 2

  // --- nubes ------------------------------------------------------------------
  const cloudMat = new THREE.MeshStandardMaterial({
    color: 0xffffff, roughness: 1, transparent: true, opacity: 0.85
  })
  const puffGeo = new THREE.IcosahedronGeometry(1, 1)
  const clouds = []
  for (let i = 0; i < 7; i++) {
    const cloud = new THREE.Group()
    const n = 3 + (Math.random() * 3 | 0)
    // Los bollos de una nube no se mueven entre sí —la que se desplaza es la
    // nube entera— así que van en una sola malla. Eran veintinueve llamadas de
    // dibujado repartidas en siete nubes.
    const bollos = []
    for (let k = 0; k < n; k++) {
      const g = puffGeo.clone()
      g.scale(rand(4.5, 8.5), rand(1.8, 3), rand(3, 5))
      g.translate(rand(-6, 6), rand(-1, 1), rand(-3, 3))
      bollos.push(g)
    }
    cloud.add(new THREE.Mesh(mergeGeometries(bollos, false), cloudMat))
    // La cámara está muy picada: por encima de y≈24 a esta distancia ya no entra
    // en el encuadre. Todo el ambiente aéreo vuela bajo para que se vea.
    // Dentro del alcance de la niebla (152): más lejos se las traga entera.
    cloud.position.set(rand(-140, 140), rand(8, 13), rand(-142, -96))
    scene.add(cloud)
    clouds.push({ group: cloud, speed: rand(0.35, 0.9) })
  }

  // --- pájaros ----------------------------------------------------------------
  // Cómo vuelan (por encima de lo que haya en cada sitio) está en `aves.js`.
  const aves = crearAves(scene)
  const estorbos = []
  // Hay sitios sin pájaros: en Milán la bandada y los buitres se metían por
  // dentro del Duomo y de la Galleria (Isidro: «quita los pájaros porque se
  // chocan contra el edificio»).
  let sinPajaros = false
  // Y sin nubes: vuelan bajas (y = 8 a 13, entre z = -96 y -142) para que se vean
  // con la cámara tan picada, y en Milán eso es DENTRO de la Galleria: se veía
  // una bola blanca cruzando la bóveda y atravesando el Duomo en la llegada.
  let sinNubes = false
  // Las aves de cada sitio (`aves` en la misión): de qué color son y cuánto más
  // alto vuelan (donde la cámara va más baja se ve más cielo). Isidro: «muchos
  // mapas tienen los mismos pájaros». En una bahía, gaviotas: claras y altas.
  // Qué vuela en cada región. `cuantas` pasan en bandada y cómo van (`uve`,
  // `fila` o `nube`), y cuántas se quedan dando vueltas sobre el campo.
  const AVES = {
    // gaviotas
    costa: { color: 0xe8e6e0, planea: 0.4, cuantas: 6, formacion: 'nube', circulan: 2, talla: 0.75 },
    mediterraneo: { color: 0xe8e6e0, planea: 0.4, cuantas: 5, formacion: 'nube', circulan: 1, talla: 0.7 },
    egeo: { color: 0xe8e6e0, planea: 0.4, cuantas: 4, formacion: 'fila', circulan: 2, talla: 0.7 },
    caribe: { color: 0x4a4038, planea: 0.4, cuantas: 5, formacion: 'fila', circulan: 1, talla: 0.95 },      // pelícanos, en fila
    // buitres y rapaces
    desierto: { color: 0x2b2b30, planea: 1.1, cuantas: 3, formacion: 'fila', circulan: 3, talla: 1 },
    sabana: { color: 0x2b2b30, planea: 1.1, cuantas: 4, formacion: 'uve', circulan: 3, talla: 1 },
    altiplano: { color: 0x3a2f28, planea: 1.1, cuantas: 3, formacion: 'fila', circulan: 2, talla: 1.05 },
    karstico: { color: 0xf0efe8, cuantas: 7, formacion: 'uve', circulan: 0, talla: 0.8 },      // garcetas
    monzon: { color: 0xf0efe8, cuantas: 6, formacion: 'fila', circulan: 1, talla: 0.8 },
    selva: { color: 0xc8402a, planea: -1.2, cuantas: 8, formacion: 'nube', circulan: 0, talla: 0.6, aleteo: 1.6 },   // guacamayos
    taiga: { color: 0x18181c, cuantas: 4, formacion: 'nube', circulan: 1, talla: 0.7 },       // cuervos
    artico: { color: 0xdfe3e8, cuantas: 9, formacion: 'uve', circulan: 0, talla: 0.85 },       // gansos
    ciudad: { color: 0x7a7d86, planea: -1.2, cuantas: 9, formacion: 'nube', circulan: 0, talla: 0.5, aleteo: 1.5 },   // palomas
    parque: { color: 0x7a7d86, planea: -1.2, cuantas: 7, formacion: 'nube', circulan: 0, talla: 0.5, aleteo: 1.5 },
    volcanico: { color: 0x2b2b30, cuantas: 0, formacion: 'uve', circulan: 0, talla: 1 }
  }
  // De noche, murciélagos: pequeños, oscuros y de aleteo nervioso.
  const DE_NOCHE = { color: 0x14141a, planea: -3, cuantas: 8, formacion: 'nube', circulan: 0, talla: 0.38, aleteo: 2.4 }
  function estiloDeAves (destino) {
    const de = destino.fondo?.hora === 'noche' ? DE_NOCHE : (AVES[destino.bioma] ?? AVES.sabana)
    return { ...de, ...(destino.aves ?? {}) }
  }

  // --- lo que arrastra el viento -----------------------------------------------
  // Antes era una rodadora en todos los mapas, también en la nieve o en París.
  // Ahora cada sitio tiene lo suyo: rodadoras solo en el desierto, una pelota en
  // la playa, hojas de periódico en la ciudad, bolas de nieve en la nieve y hojas
  // secas en parques, bosques y costa. En la zona volcánica, nada.
  const VIENTO = {
    rodadora: () => new THREE.Mesh(
      new THREE.IcosahedronGeometry(0.55, 1),
      new THREE.MeshStandardMaterial({ color: 0xa28f4e, roughness: 1, wireframe: true })
    ),
    pelota: () => {
      const g = new THREE.Group()
      const colores = [0xe8402f, 0xf2f2ee, 0x2f7fd8, 0xf2c230]
      for (let k = 0; k < 4; k++) {
        g.add(new THREE.Mesh(
          new THREE.SphereGeometry(0.42, 12, 10, (k / 4) * Math.PI * 2, Math.PI / 2),
          new THREE.MeshStandardMaterial({ color: colores[k], roughness: 0.5 })
        ))
      }
      return g
    },
    hojas: () => {
      const g = new THREE.Group()
      const tonos = [0xc9772e, 0xd9a13a, 0x9a4f2a, 0x7a8f3a]
      for (let k = 0; k < 7; k++) {
        const hoja = new THREE.Mesh(
          new THREE.PlaneGeometry(0.22, 0.14),
          new THREE.MeshStandardMaterial({ color: tonos[k % 4], roughness: 0.9, side: THREE.DoubleSide })
        )
        hoja.position.set(rand(-0.6, 0.6), rand(-0.3, 0.5), rand(-0.6, 0.6))
        hoja.rotation.set(rand(0, 3), rand(0, 3), rand(0, 3))
        g.add(hoja)
      }
      return g
    },
    periodico: () => {
      const g = new THREE.Group()
      g.add(new THREE.Mesh(
        new THREE.PlaneGeometry(0.7, 0.5),
        new THREE.MeshStandardMaterial({ color: 0xe8e4da, roughness: 0.95, side: THREE.DoubleSide })
      ))
      const tinta = new THREE.MeshBasicMaterial({ color: 0x6a6a66, side: THREE.DoubleSide })
      for (let k = 0; k < 4; k++) {
        const linea = new THREE.Mesh(new THREE.PlaneGeometry(0.55, 0.03), tinta)
        linea.position.set(0, -0.15 + k * 0.1, 0.002)
        g.add(linea)
      }
      return g
    },
    bolaNieve: () => new THREE.Mesh(
      new THREE.IcosahedronGeometry(0.4, 2),
      new THREE.MeshStandardMaterial({ color: 0xf4f8fb, roughness: 0.9 })
    )
  }
  // Cómo va cada cosa: cuánto bota, cuánto pesa, a qué altura rueda, cuánto gira.
  const VUELO = {
    rodadora: { bote: [2.5, 4.5], gravedad: 16, suelo: 0.5, giro: [4, 8], velocidad: [5, 9], sombra: true },
    pelota: { bote: [4, 6], gravedad: 14, suelo: 0.42, giro: [2, 4], velocidad: [3, 6], sombra: true },
    hojas: { bote: [0.8, 1.6], gravedad: 3, suelo: 0.4, giro: [1, 3], velocidad: [4, 7], sombra: false },
    periodico: { bote: [1.2, 2.2], gravedad: 5, suelo: 0.3, giro: [3, 6], velocidad: [4, 8], sombra: false },
    bolaNieve: { bote: [0, 0.4], gravedad: 16, suelo: 0.4, giro: [3, 6], velocidad: [3, 5], sombra: true }
  }
  // Cuánto se espera entre una cosa y la siguiente. Estaba en 6-22 s con tres a
  // la vez, y con eso siempre había algo rodando: dejaba de ser un detalle y
  // pasaba a ser parte del decorado. Isidro lo pidió «muy de tarde en tarde»,
  // que es cuando se nota que el sitio está vivo sin que llame la atención.
  const ESPERA_VIENTO = [26, 78]
  const cacheViento = new Map()
  let tipoViento = 'rodadora'
  const weeds = []
  for (let i = 0; i < 2; i++) weeds.push({ mesh: null, timer: rand(8, 40), active: false, vz: 0, vy: 0, spin: 0 })
  function mallaViento (tipo, i) {
    const clave = tipo + i
    if (!cacheViento.has(clave)) {
      const m = VIENTO[tipo]()
      m.name = 'ambiente-viento'
      m.visible = false
      m.traverse(o => { if (o.isMesh) o.castShadow = VUELO[tipo].sombra })
      scene.add(m)
      cacheViento.set(clave, m)
    }
    return cacheViento.get(clave)
  }

  // --- por dónde ruedan y corren (18/12) ---------------------------------------
  // Isidro: «la pelota y los objetos que se mueven por el mapa traspasan otros
  // objetos; los personajes no interactúan con ellos, ni siquiera chocan». Iban
  // por una franja fija del costado, hubiera lo que hubiera. Ahora se mira en la
  // rejilla del sitio (`world.pisable`, ver navegacion.js) un tramo recto y libre
  // de al menos `minimo` metros, y solo ahí se sueltan; si los empujan, rebotan
  // contra lo que no se pisa; y entran y salen creciendo y menguando, que donde
  // acaba su tramo hay algo y desaparecer de golpe se notaba.
  let pisableDe = null
  let cuerposDe = null
  function elegirTramo (desde, hasta, hol, minimo) {
    if (!pisableDe) return { G: null, x: (Math.random() < 0.5 ? -1 : 1) * rand(desde, hasta), z0: FIELD.spawnZ - 14, z1: FIELD.baseZ + 10 }
    const G = pisableDe()
    if (!G) return null                       // el sitio aún no ha llegado
    let mejor = null
    for (let k = 0; k < 18; k++) {
      const x = (Math.random() < 0.5 ? -1 : 1) * rand(desde, hasta)
      const t = tramoLibre(G, x, FIELD.spawnZ - 14, FIELD.baseZ + 10, hol)
      if (t && t[1] - t[0] >= minimo && (!mejor || t[1] - t[0] > mejor.z1 - mejor.z0)) mejor = { G, x, z0: t[0], z1: t[1] }
    }
    return mejor
  }
  // Lo que se mueve por el campo (soldados, defensas y alienz) empuja lo que
  // rueda y asusta a los bichos. Llama a `fn(x, z)` con cada uno hasta que diga que sí.
  // Con `soloAlienz`, los tuyos no cuentan (la rata que les pasa por los pies).
  function algunCuerpo (fn, soloAlienz = false) {
    if (!cuerposDe) return false
    for (const lista of soloAlienz ? cuerposDe().slice(1) : cuerposDe()) {
      for (const o of lista) {
        if (o.dead || !o.mesh) continue
        if (fn(o.mesh.position.x, o.mesh.position.z)) return true
      }
    }
    return false
  }
  // Cuánto sale despedido cada cosa de una patada.
  const PATADA = { rodadora: 4.5, pelota: 6, hojas: 3, periodico: 3.5, bolaNieve: 3 }

  function launchWeed (w, i) {
    if (!VIENTO[tipoViento]) return
    // Ya no cruza los carriles. Isidro: «la bola de nieve rueda de un lado para
    // otro y a veces se hace repetitivo» — y encima cruzando el campo se
    // confunde con algo del juego. Va POR EL COSTADO, a lo largo de la calle y
    // siempre fuera del pasillo donde se juega, y solo por un tramo libre.
    const tramo = elegirTramo(half + 1.6, half + 10, 2, 10)
    if (!tramo) { w.timer = rand(8, 16); return }
    const v = VUELO[tipoViento]
    w.mesh = mallaViento(tipoViento, i)
    const dir = Math.random() < 0.5 ? 1 : -1
    w.G = tramo.G
    w.z0 = tramo.z0
    w.z1 = tramo.z1
    w.mesh.position.set(tramo.x, v.suelo + 0.05, dir > 0 ? tramo.z0 + 0.3 : tramo.z1 - 0.3)
    w.mesh.visible = true
    w.active = true
    w.viento = dir * rand(...v.velocidad)
    w.vz = w.viento
    w.vx = 0
    w.vy = 0
    w.spin = rand(...v.giro)
    w.talla = rand(0.7, 1.3)
    w.entra = 0
    w.sale = -1
    w.vida = 0
    w.golpe = 0
    w.mesh.scale.setScalar(0.01)
  }

  // --- polvo en el viento -----------------------------------------------------
  // Una sola malla de puntos: mil partículas costarían lo mismo que una.
  const dustCount = 90
  const dustPos = new Float32Array(dustCount * 3)
  const dustVel = []
  for (let i = 0; i < dustCount; i++) {
    dustPos[i * 3] = rand(-40, 40)
    dustPos[i * 3 + 1] = rand(0.2, 7)
    dustPos[i * 3 + 2] = rand(FIELD.spawnZ - 10, FIELD.baseZ + 6)
    dustVel.push(rand(3, 7))
  }
  const dustGeo = new THREE.BufferGeometry()
  dustGeo.setAttribute('position', new THREE.BufferAttribute(dustPos, 3))
  const dust = new THREE.Points(dustGeo, new THREE.PointsMaterial({
    color: 0xe8d5a8, size: 0.16, transparent: true, opacity: 0.5, depthWrite: false
  }))
  scene.add(dust)

  // --- trapos y humo ----------------------------------------------------------
  // Jirones de tela atados a los postes: se mueven con el viento y son lo único
  // del decorado del borde que no está clavado.
  const ragMat = new THREE.MeshStandardMaterial({ color: 0x8a4a3a, roughness: 0.95, side: THREE.DoubleSide })
  const rags = []
  for (let i = 0; i < 10; i++) {
    const side = i % 2 ? 1 : -1
    const rag = new THREE.Mesh(new THREE.PlaneGeometry(0.7, 0.42, 4, 2), ragMat)
    rag.position.set(side * (half + 1.1), rand(0.75, 1.1), FIELD.baseZ - 3 - i * 4.4)
    rag.castShadow = true
    scene.add(rag)
    rags.push({ mesh: rag, phase: Math.random() * 6 })
  }

  // Columna de humo de un coche que sigue ardiendo al borde de la carretera.
  const smokeMat = new THREE.MeshBasicMaterial({ color: 0x6e6a66, transparent: true, opacity: 0.4, depthWrite: false })
  const smokeGeo = new THREE.SphereGeometry(0.45, 6, 5)
  const stack = []
  const stackX = (Math.random() < 0.5 ? -1 : 1) * (half + 4.5)
  const stackZ = rand(FIELD.spawnZ + 8, FIELD.baseZ - 8)
  for (let i = 0; i < 9; i++) {
    const p = new THREE.Mesh(smokeGeo, smokeMat.clone())
    p.position.set(stackX, 0, stackZ)
    scene.add(p)
    stack.push({ mesh: p, t: i / 9 })
  }

  // ===========================================================================
  // presencia alienígena
  // ===========================================================================
  const glow = (color, intensity = 2) => new THREE.MeshStandardMaterial({
    color, emissive: color, emissiveIntensity: intensity, roughness: 0.3, metalness: 0.1
  })
  const hullMat = new THREE.MeshStandardMaterial({ color: 0x2b3540, roughness: 0.32, metalness: 0.8 })
  const hullDark = new THREE.MeshStandardMaterial({ color: 0x161c23, roughness: 0.4, metalness: 0.7 })
  const lampMat = glow(0x8dffb4, 2.6)
  const beamMat = new THREE.MeshBasicMaterial({
    color: 0x8dffb4, transparent: true, opacity: 0.12, depthWrite: false, side: THREE.DoubleSide
  })

  // Platillo: casco lenticular, cúpula y un anillo de luces que rota. La forma
  // se reconoce en silueta aunque esté lejos y pequeño.
  function makeSaucer (radius, withBeam) {
    const g = new THREE.Group()
    const hull = new THREE.Mesh(new THREE.LatheGeometry([
      new THREE.Vector2(0.001, -0.18), new THREE.Vector2(0.42, -0.1),
      new THREE.Vector2(1, 0), new THREE.Vector2(0.5, 0.13),
      new THREE.Vector2(0.001, 0.16)
    ].map(v => new THREE.Vector2(v.x * radius, v.y * radius)), 18), hullMat)
    g.add(hull)
    const dome = new THREE.Mesh(new THREE.SphereGeometry(radius * 0.34, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), glow(0x6fe0ff, 1.1))
    dome.position.y = radius * 0.14
    g.add(dome)
    const belly = new THREE.Mesh(new THREE.SphereGeometry(radius * 0.3, 12, 8), hullDark)
    belly.position.y = -radius * 0.16
    belly.scale.y = 0.5
    g.add(belly)

    const lamps = []
    const n = 8
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2
      const l = new THREE.Mesh(new THREE.SphereGeometry(radius * 0.075, 8, 6), lampMat)
      l.position.set(Math.cos(a) * radius * 0.82, -radius * 0.055, Math.sin(a) * radius * 0.82)
      g.add(l)
      lamps.push(l)
    }

    let beam = null
    if (withBeam) {
      // Haz que baja hasta el suelo. Va abierto hacia abajo y semitransparente.
      beam = new THREE.Mesh(new THREE.ConeGeometry(radius * 1.5, 26, 14, 1, true), beamMat)
      beam.position.y = -13
      beam.visible = false
      g.add(beam)
    }
    g.userData = { lamps, beam, spin: 0 }
    return g
  }

  // Nave nodriza al fondo: enorme, lentísima, siempre ahí. Es la que sembró
  // todo esto y conviene que se vea desde la primera partida.
  const mother = makeSaucer(12, false)
  // A y=26 quedaba por encima del encuadre: la franja de cielo visible a esta
  // distancia se acaba sobre y≈14. Vale para todo lo que vuela.
  // A z=-150 caía fuera del alcance de la niebla (152) y desaparecía del todo.
  // Rasante sobre el horizonte: más arriba queda tapada por el marcador, que
  // ocupa justo la franja de cielo que hay.
  mother.position.set(-60, 6, -100)
  mother.rotation.z = 0.07
  scene.add(mother)

  // Por dónde vuelan las naves de paso en esta misión. Lo decide `vestir` con la
  // altura del decorado: antes cruzaban siempre a la misma altura y atravesaban
  // los edificios y los monumentos.
  let vueloExplorador = { z: -70, y: 4.2 }
  let alturaNodriza = 6
  let zNodriza = -100
  // Misiones sin ninguna nave: las que traen su propia entrada (Milán, por el
  // arco de la Galleria). Isidro: «que no vengan en naves». Y los exploradores
  // cruzaban justo por dentro de la galería.
  let sinNaves = false
  // Y lo que cada misión quita o cambia de sitio (`naves` en campana.js): en Río
  // la nodriza patrullaba por dentro del Cristo, los exploradores salían de detrás
  // atravesándolo y las cápsulas «caían» en el vacío (Isidro: «las naves lo
  // atraviesan… revisa el vuelo de las naves pequeñitas»). El mundo no sabe lo
  // que mide un modelo de Blender (llega después), así que lo dice la misión.
  let sinNodriza = false
  let sinCapsulas = false
  let ladoExplorador = null      // [x mínima, x máxima]: por un costado, no por el eje

  // Exploradores que cruzan el cielo de vez en cuando, con el haz encendido.
  const scouts = []
  for (let i = 0; i < 3; i++) {
    const s = makeSaucer([1.5, 2.2, 1.1][i], true)
    s.visible = false
    scene.add(s)
    scouts.push({ ship: s, active: false, speed: 0, dir: 1 })
  }
  // Cada misión tiene SU forma de pasar (Isidro, 10/10: «muchos mapas tienen las
  // mismas animaciones de las naves que pasan»): un explorador suelto, una pareja
  // en fila, un enjambre de tres pequeños y rápidos, o una patrulla grande y lenta.
  // Sale del nombre de la misión, así que cada sitio es siempre igual a sí mismo.
  let estiloNaves = 'explorador'
  let tNaves = rand(6, 20)
  // Por dónde caben: el carril (cuánto se apartan del eje), por qué lados y a qué
  // altura. Lo decide `vestir` con lo que mide el sitio; si no caben, no pasan.
  let carril = [1.5, 4]
  let ladosLibres = [-1, 1]

  // A lo largo de la carretera, desde el fondo hacia la cámara. Cruzando de lado
  // a lado atravesaban edificios, colinas y monumentos; por encima del campo no
  // hay nada contra lo que chocar, y así además se ven enteros.
  function launchScout (sc, cfg = {}) {
    sc.dir = cfg.dir ?? ladosLibres[Math.floor(Math.random() * ladosLibres.length)]
    const x = Math.min(carril[1], Math.max(carril[0], cfg.x ?? rand(carril[0], carril[1])))
    sc.ship.position.set(sc.dir * x, vueloExplorador.y + (cfg.dy ?? rand(-0.4, 0.4)), -150 - (cfg.atras ?? 0))
    sc.ship.scale.setScalar(cfg.escala ?? 1)
    sc.ship.visible = true
    sc.active = true
    sc.speed = cfg.velocidad ?? rand(14, 22)
    if (sc.ship.userData.beam) sc.ship.userData.beam.visible = false
  }
  // Una pasada, según el estilo del sitio. Devuelve cuánto esperar hasta la siguiente.
  function lanzarNaves () {
    const dir = ladosLibres[Math.floor(Math.random() * ladosLibres.length)]
    const x = rand(carril[0], carril[1])
    if (estiloNaves === 'pareja') {
      const velocidad = rand(13, 18)
      launchScout(scouts[0], { dir, x, velocidad })
      launchScout(scouts[2], { dir, x: x + 1.4, velocidad, atras: 7, dy: 0.5 })
      return rand(14, 30)
    }
    if (estiloNaves === 'enjambre') {
      const velocidad = rand(24, 30)
      launchScout(scouts[2], { dir, x, velocidad, escala: 0.7 })
      launchScout(scouts[0], { dir, x: x - 1.2, velocidad, atras: 5, dy: 0.4, escala: 0.5 })
      launchScout(scouts[1], { dir, x: x + 1.2, velocidad, atras: 5, dy: -0.3, escala: 0.34 })
      return rand(10, 22)
    }
    if (estiloNaves === 'patrulla') {
      launchScout(scouts[1], { dir, x, velocidad: rand(7, 9.5), escala: 1.15 })
      return rand(24, 40)
    }
    launchScout(scouts[Math.random() < 0.5 ? 0 : 1], { dir, x })
    return rand(8, 22)
  }

  // Cápsulas de siembra: caen del cielo con estela verde y revientan en el
  // horizonte. Cuentan que la infección sigue llegando, no solo caminando.
  const podMat = glow(0x9dff6e, 3)
  const pods = []
  for (let i = 0; i < 2; i++) {
    const core = new THREE.Mesh(new THREE.SphereGeometry(0.5, 8, 6), podMat)
    const tail = new THREE.Mesh(new THREE.ConeGeometry(0.42, 5, 8, 1, true), beamMat)
    tail.rotation.x = Math.PI
    tail.position.y = 2.5
    const g2 = new THREE.Group()
    g2.add(core, tail)
    g2.visible = false
    scene.add(g2)
    pods.push({ mesh: g2, timer: rand(5, 25), active: false, v: new THREE.Vector3(), flash: 0 })
  }
  const flashLight = new THREE.PointLight(0x9dff6e, 0, 90)
  scene.add(flashLight)

  function launchPod (p) {
    const x = rand(-90, 90)
    p.mesh.position.set(x, rand(38, 52), rand(-150, -105))
    p.mesh.visible = true
    p.active = true
    p.v.set(rand(-6, 6), -rand(20, 30), rand(-4, 4))
  }

  // Esporas flotando: motas verdes que suben despacio. Es el polvo del sitio,
  // pero vivo.
  const sporeCount = 70
  const sporePos = new Float32Array(sporeCount * 3)
  const sporeRise = []
  for (let i = 0; i < sporeCount; i++) {
    sporePos[i * 3] = rand(-26, 26)
    sporePos[i * 3 + 1] = rand(0, 9)
    sporePos[i * 3 + 2] = rand(FIELD.spawnZ, FIELD.baseZ + 4)
    sporeRise.push(rand(0.35, 1.1))
  }
  const sporeGeo = new THREE.BufferGeometry()
  sporeGeo.setAttribute('position', new THREE.BufferAttribute(sporePos, 3))
  const spores = new THREE.Points(sporeGeo, new THREE.PointsMaterial({
    color: 0x8dffb4, size: 0.22, transparent: true, opacity: 0.75, depthWrite: false
  }))
  scene.add(spores)

  let clock = 0

  // --- bichos de tierra --------------------------------------------------------
  // Arriba ya había pájaros y buitres, pero a ras de suelo no se movía nada
  // vivo. Uno solo cada vez, por la cuneta y nunca por los carriles: un bicho
  // cruzando el campo se confunde con un enemigo pequeño, y eso sí estorba.
  //
  // Todos van a base de carreras cortas con parones, que es como se mueve un
  // animal pequeño de verdad; a velocidad constante parecen un juguete tirado
  // con una cuerda.
  const BICHOS = {
    lagartija: () => {
      const piel = new THREE.MeshStandardMaterial({ color: 0x6f7a44, roughness: 0.85 })
      const g = new THREE.Group()
      const cuerpo = new THREE.Mesh(new THREE.CapsuleGeometry(0.05, 0.18, 3, 7), piel)
      cuerpo.rotation.x = Math.PI / 2
      g.add(cuerpo)
      const cola = new THREE.Mesh(new THREE.ConeGeometry(0.045, 0.28, 5), piel)
      cola.rotation.x = -Math.PI / 2
      cola.position.z = 0.22
      g.add(cola)
      // La cabeza. Nada de `Object.assign` con `position`: en three.js esa
      // propiedad no admite que se le asigne otro vector y reventaba al salir
      // la primera lagartija, o sea en cualquier tramo de arena.
      const cabeza = new THREE.Mesh(new THREE.SphereGeometry(0.055, 7, 5), piel)
      cabeza.position.set(0, 0.01, -0.15)
      g.add(cabeza)
      return g
    },
    cangrejo: () => {
      const caparazon = new THREE.MeshStandardMaterial({ color: 0xc2593a, roughness: 0.6 })
      const g = new THREE.Group()
      const cuerpo = new THREE.Mesh(new THREE.SphereGeometry(0.11, 9, 6), caparazon)
      cuerpo.scale.set(1.35, 0.6, 1)
      g.add(cuerpo)
      for (const lado of [-1, 1]) {
        const pinza = new THREE.Mesh(new THREE.SphereGeometry(0.05, 6, 5), caparazon)
        pinza.position.set(lado * 0.17, 0, -0.07)
        g.add(pinza)
      }
      return g
    },
    liebre: () => {
      const pelo = new THREE.MeshStandardMaterial({ color: 0x8d7a5c, roughness: 0.95 })
      const g = new THREE.Group()
      const cuerpo = new THREE.Mesh(new THREE.SphereGeometry(0.14, 8, 6), pelo)
      cuerpo.scale.set(0.8, 0.9, 1.35)
      g.add(cuerpo)
      for (const lado of [-1, 1]) {
        const oreja = new THREE.Mesh(new THREE.CapsuleGeometry(0.02, 0.13, 2, 5), pelo)
        oreja.position.set(lado * 0.04, 0.16, -0.1)
        oreja.rotation.x = -0.25
        g.add(oreja)
      }
      return g
    }
  }
  // Cuánto corre, cuánto para y cuánto bota al correr.
  const TROTE = {
    lagartija: { veloz: [3.2, 5], carrera: [0.35, 0.8], parada: [0.6, 2.2], bote: 0 },
    cangrejo: { veloz: [1.2, 2], carrera: [0.5, 1.4], parada: [0.8, 2.5], bote: 0 },
    liebre: { veloz: [4, 6.5], carrera: [0.5, 1.2], parada: [1, 3], bote: 0.1 }
  }
  let tipoBicho = 'lagartija'
  const cacheBichos = new Map()
  const bicho = { mesh: null, timer: rand(14, 50), active: false, vz: 0, fase: 'para', t: 0, base: 0 }
  // La rata va aparte: tiene modelo, animaciones y su manera de moverse (rata.js).
  const rata = crearRata(scene, { algunCuerpo, sePisa, alturaSuelo })
  let cruces = 0
  function soltarRata () {
    if (!rata.lista) { bicho.timer = 2; return }
    const G = pisableDe?.()
    // El cruce, delante de la tropa: la primera vez siempre, y luego una de cada
    // dos. Sin nadie en el campo se espera, que es a quien le hace gracia.
    if (cruces === 0 || Math.random() < 0.5) {
      const hayTropa = cuerposDe?.()[0]?.some(s => !s.dead && !s.spec?.fija)
      if (!hayTropa) { bicho.timer = 1.5; return }
      if (rata.cruzar(G, (FIELD.frontRowZ + FIELD.baseZ) / 2 + 0.1, half + 0.4)) { cruces++; return }
    }
    const tramo = elegirTramo(half + 1.2, half + 9, 1, 8)
    if (!tramo || !rata.porElCostado(tramo)) bicho.timer = rand(10, 20)
  }

  function soltarBicho () {
    if (tipoBicho === 'rata') return soltarRata()
    if (!BICHOS[tipoBicho]) return
    if (!cacheBichos.has(tipoBicho)) {
      const m = BICHOS[tipoBicho]()
      m.name = 'ambiente-bicho'
      m.visible = false
      m.traverse(o => { if (o.isMesh) o.castShadow = true })
      scene.add(m)
      cacheBichos.set(tipoBicho, m)
    }
    // Por un tramo libre del costado (ver `elegirTramo`): un bicho que corre
    // atravesando un banco o por encima de un estanque deja de ser un bicho.
    const tramo = elegirTramo(half + 1.2, half + 9, 1, 8)
    if (!tramo) { bicho.timer = rand(10, 20); return }
    bicho.mesh = cacheBichos.get(tipoBicho)
    const dir = Math.random() < 0.5 ? 1 : -1
    bicho.G = tramo.G
    bicho.z0 = tramo.z0
    bicho.z1 = tramo.z1
    bicho.base = 0.1
    bicho.mesh.position.set(tramo.x, bicho.base, dir > 0 ? tramo.z0 + 0.2 : tramo.z1 - 0.2)
    bicho.mesh.rotation.y = dir > 0 ? Math.PI : 0      // tienen la cabeza hacia -z
    bicho.mesh.scale.setScalar(1)
    bicho.vida = 0
    bicho.susto = 0
    bicho.mesh.visible = true
    bicho.active = true
    bicho.dir = dir
    bicho.fase = 'corre'
    bicho.t = rand(...TROTE[tipoBicho].carrera)
    bicho.vz = dir * rand(...TROTE[tipoBicho].veloz)
  }

  function moverBicho (dt) {
    if (rata.activa) {
      if (!rata.mover(dt)) bicho.timer = rand(30, 75)
      return
    }
    if (!bicho.active) {
      bicho.timer -= dt
      if (bicho.timer <= 0) { bicho.timer = rand(38, 95); soltarBicho() }
      return
    }
    const t = TROTE[tipoBicho] ?? TROTE.lagartija
    const p = bicho.mesh.position
    bicho.vida += dt
    bicho.susto -= dt
    // Si alguien se le acerca, sale corriendo hacia el otro lado, más deprisa.
    if (bicho.susto <= 0) {
      algunCuerpo((x, z) => {
        if (Math.hypot(p.x - x, p.z - z) > 2.6) return false
        bicho.dir = p.z >= z ? 1 : -1
        bicho.fase = 'corre'
        bicho.t = rand(0.7, 1.1)
        bicho.vz = bicho.dir * t.veloz[1] * 1.3
        bicho.susto = 1.2
        return true
      })
    }
    bicho.t -= dt
    if (bicho.t <= 0) {
      if (bicho.fase === 'corre') { bicho.fase = 'para'; bicho.t = rand(...t.parada) } else {
        bicho.fase = 'corre'
        bicho.t = rand(...t.carrera)
        bicho.vz = bicho.dir * rand(...t.veloz)
      }
    }
    const piso = bicho.G ? alturaSuelo(bicho.G, p.x, p.z) : 0
    if (bicho.fase === 'corre') {
      const nz = p.z + bicho.vz * dt
      // Lo que no se pisa le corta el paso: da media vuelta.
      if (bicho.G && !sePisa(bicho.G, p.x, nz, 1)) { bicho.dir = -bicho.dir; bicho.vz = -bicho.vz } else p.z = nz
      // Brinquito al correr, para los que botan.
      p.y = bicho.base + piso + Math.abs(Math.sin(performance.now() * 0.02)) * t.bote
    } else {
      p.y = bicho.base + piso
    }
    bicho.mesh.rotation.y = bicho.vz >= 0 ? Math.PI : 0
    // Al final de su tramo se escabulle (se encoge, como metiéndose en un hueco).
    const alFinal = bicho.vz > 0 ? p.z > bicho.z1 - 0.4 : p.z < bicho.z0 + 0.4
    if (alFinal || bicho.vida > 40) bicho.mesh.scale.multiplyScalar(Math.max(0, 1 - dt * 5))
    if (bicho.mesh.scale.x < 0.08 || p.z < FIELD.spawnZ - 16 || p.z > FIELD.baseZ + 12) {
      bicho.active = false
      bicho.mesh.visible = false
      bicho.timer = rand(38, 95)
    }
  }

  return {
    // Al empezar cada misión: qué arrastra el viento y por dónde vuelan las naves
    // de paso. `alturaEn(zMin, zMax)` la da el mundo.
    vestir (destino = {}, alturaEn = null, alturas = null, pisable = null) {
      pisableDe = pisable
      const { bioma, suelo, hitos = [] } = destino
      // Los trapos van atados a los postes de la valla, y la valla solo existe en
      // los tramos de carretera. Isidro (02/10) preguntó qué eran esos cuadraditos
      // granates: en el estadio o en una plaza se quedaban flotando en el aire.
      const conValla = (suelo ?? 'carretera') === 'carretera' && !destino.arena
      for (const r of rags) r.mesh.visible = conValla
      sinNaves = !!destino.entrada
      sinNodriza = destino.naves?.nodriza === false
      sinCapsulas = destino.naves?.capsulas === false
      ladoExplorador = destino.naves?.exploradores ?? null
      const semilla = [...((destino.name ?? '') + (destino.lugar ?? ''))].reduce((a, ch) => (a * 31 + ch.charCodeAt(0)) >>> 0, 7)
      estiloNaves = destino.naves?.estilo ?? ['explorador', 'pareja', 'enjambre', 'patrulla'][semilla % 4]
      if (sinCapsulas) for (const p of pods) { p.active = false; p.mesh.visible = false }
      if (sinNodriza) mother.visible = false
      sinPajaros = !!destino.sinPajaros
      // Las aves, lejos de por donde baja y sube la nave que trae a los alienz (cae a plomo
      // sobre su sitio): esa columna no se sobrevuela a ninguna altura.
      aves.vestir(sinPajaros ? null : estiloDeAves(destino), () => {
        const R = alturas?.()
        if (R && !sinNaves) {
          for (let j = 0; j < R.nz; j++) {
            for (let i = 0; i < R.nx; i++) {
              const x = R.x0 + (i + 0.5) * R.paso; const z = R.z0 + (j + 0.5) * R.paso
              if (Math.abs(x) < 9 && z > FIELD.entradaZ - 19 && z < FIELD.entradaZ + 1) R.h[j * R.nx + i] = 99
            }
          }
        }
        return R
      })
      sinNubes = !!destino.sinNubes
      for (const c of clouds) c.group.visible = !sinNubes
      if (sinNaves) {
        mother.visible = false
        for (const sc of scouts) { sc.active = false; sc.ship.visible = false }
      }
      const conAvenida = hitos.some(h => h[0] === 'castellana')
      let tipo = 'hojas'
      if (suelo === 'playa') tipo = 'pelota'
      else if (conAvenida || bioma === 'ciudad' || suelo === 'losas' || suelo === 'adoquin') tipo = 'periodico'
      else if (bioma === 'desierto' || bioma === 'altiplano' || suelo === 'arena') tipo = 'rodadora'
      else if (bioma === 'taiga' || bioma === 'artico' || suelo === 'nieve') tipo = 'bolaNieve'
      else if (bioma === 'volcanico') tipo = null
      // Al entrar en un mapa se recoge lo que iba rodando, aunque sea lo mismo:
      // seguía en el mapa nuevo con el suelo del anterior y atravesaba lo que
      // hubiera (18/12).
      {
        tipoViento = tipo
        for (const w of weeds) {
          if (w.mesh) w.mesh.visible = false
          w.mesh = null
          w.active = false
          w.timer = rand(10, 45)
        }
      }

      // El bicho de tierra de cada sitio. En la zona volcánica no vive nada.
      let animal = 'liebre'
      if (suelo === 'playa') animal = 'cangrejo'
      else if (conAvenida || bioma === 'ciudad' || suelo === 'losas' || suelo === 'adoquin') animal = 'rata'
      else if (bioma === 'desierto' || bioma === 'altiplano' || suelo === 'arena') animal = 'lagartija'
      else if (bioma === 'volcanico' || bioma === 'artico') animal = null
      {
        tipoBicho = animal
        if (bicho.mesh) bicho.mesh.visible = false
        bicho.mesh = null
        bicho.active = false
        rata.recoger()
        cruces = 0
        if (animal === 'rata') rata.preparar()
        // Donde es del lugar (Marsella), la primera pasa pronto.
        bicho.timer = destino.rata ? rand(6, 12) : rand(15, 60)
      }
      if (alturaEn) {
        // El carril con el decorado más bajo, y por encima de él. En una ciudad
        // de rascacielos eso las saca del encuadre: mejor que verlas atravesar
        // una fachada.
        // Exploradores: por encima del campo, que nunca tiene decorado, y lo
        // bastante altos para no rozar la nave que aterriza.
        // Dónde caben. Se mira el eje (por encima del campo) y los dos costados;
        // el techo es lo más alto que aún se ve con la cámara del juego (`naves.techo`
        // en la misión donde va más baja). Si la misión pide carril (`exploradores`),
        // ese; si no, el eje y, si por ahí hay algo alto, un costado. El costado de
        // la base alien nunca: su torre mide lo que un explorador vuela.
        const techo = destino.naves?.techo ?? 12.5
        const libre = (x0, x1) => Math.max(8.5, alturaEn(-150, -6, x0, x1) + 2)
        const eje = libre(-6.5, 6.5)
        const costados = [-1, 1].map(s => [s, libre(Math.min(s * 6.5, s * 13), Math.max(s * 6.5, s * 13))]).filter(([, y]) => y <= techo)
        if (ladoExplorador) {
          // La misión sabe por dónde caben (en Río pasan por DEBAJO de los brazos
          // del Cristo, y eso una altura por casilla no lo ve): se le hace caso, y
          // dice también por qué costados (`lados`: el de la base alien, no).
          carril = ladoExplorador
          ladosLibres = destino.naves?.lados ?? [-1, 1]
          vueloExplorador = { z: -70, y: 8.5 }
        } else if (eje <= techo) {
          carril = [1.5, 4]; ladosLibres = [-1, 1]
          vueloExplorador = { z: -70, y: eje }
        } else if (costados.length) {
          carril = ladoExplorador ?? [8.8, 10.4]; ladosLibres = costados.map(c => c[0])
          vueloExplorador = { z: -70, y: Math.max(...costados.map(c => c[1])) }
        } else {
          ladosLibres = []
        }
        // Nodriza: patrulla detrás entre x -40 y 40 (con sus doce de radio,
        // -52 a 52), en la franja de profundidad con el decorado más bajo. Si ni
        // así queda bajo el marcador, ese mapa se queda sin nodriza antes que
        // verla atravesar una colina.
        let mejor = null
        for (const z of [-96, -104, -112, -120]) {
          const h = alturaEn(z - 12, z + 12, -52, 52)
          if (!mejor || h < mejor.h) mejor = { z, h }
        }
        zNodriza = mejor.z
        alturaNodriza = Math.max(6, mejor.h + 3)
        mother.visible = alturaNodriza <= 11 && !sinNaves && !sinNodriza
        if (mother.position.x < -40 || mother.position.x > 40) mother.position.x = -40
        for (const sc of scouts) {
          sc.active = false
          sc.ship.visible = false
        }
        tNaves = rand(6, 20)
      }
    },
    // Para las comprobaciones: cómo ha quedado lo que vuela en esta misión.
    asustarAves: aves.asustar,
    naves: scouts.map(s => s.ship),
    aves,
    estiloDeAves,
    estado: () => ({ estilo: estiloNaves, carril, lados: ladosLibres, y: +vueloExplorador.y.toFixed(1), nodriza: mother.visible, sinNaves, aves: aves.estado() }),
    // Quién hay en el campo, para que lo que rueda y los bichos reaccionen: una
    // función que da las listas (soldados y defensas, alienz).
    cuerpos (fn) { cuerposDe = fn },
    // Para las comprobaciones: soltar ya lo que rueda y el bicho, y dónde van.
    soltarYa () { weeds.forEach(w => { if (!w.active) w.timer = 0 }); if (!bicho.active && !rata.activa) bicho.timer = 0 },
    // Alguien ha visto a la rata: se para a mitad del cruce y avisa.
    alVerRata: fn => rata.alPararse(fn),
    rata,
    rodando: () => [...weeds.filter(w => w.active).map(w => ({ que: tipoViento, x: w.mesh.position.x, y: w.mesh.position.y, z: w.mesh.position.z })),
      ...(rata.activa ? [{ que: 'rata', cruce: rata.estado().cruce, x: rata.posicion.x, y: rata.posicion.y, z: rata.posicion.z }] : []),
      ...(bicho.active ? [{ que: tipoBicho, x: bicho.mesh.position.x, y: bicho.mesh.position.y, z: bicho.mesh.position.z }] : [])],
    update (dt) {
      clock += dt

      // --- naves ---------------------------------------------------------------
      const blink = (ship, rate) => {
        const u = ship.userData
        u.spin += dt * rate
        for (let i = 0; i < u.lamps.length; i++) {
          const on = Math.sin(u.spin * 3 + i * 0.8) > 0.2
          u.lamps[i].scale.setScalar(on ? 1.25 : 0.55)
        }
        ship.rotation.y += dt * 0.25
      }

      blink(mother, 0.35)
      mother.position.x += dt * 0.55
      mother.position.y = alturaNodriza + Math.sin(clock * 0.25) * 0.5
      mother.position.z = zNodriza
      if (mother.position.x > 40) mother.position.x = -40

      if (scouts.every(sc => !sc.active)) {
        tNaves -= dt
        if (tNaves <= 0 && !sinNaves && ladosLibres.length) tNaves = lanzarNaves()
      }
      for (const sc of scouts) {
        if (!sc.active) continue
        blink(sc.ship, 1.2)
        sc.ship.position.z += sc.speed * dt
        sc.ship.position.y += Math.sin(clock * 1.6 + sc.speed) * 0.012
        sc.ship.rotation.x = sc.speed * 0.006
        sc.ship.rotation.z = Math.sin(clock * 0.9 + sc.speed) * 0.08
        // Al acercarse sube y sale por arriba de la pantalla. Antes se apagaba de
        // golpe en z = -6, que cae justo a media pantalla: se veía cortada.
        if (sc.ship.position.z > -40) sc.ship.position.y += dt * 4
        if (sc.ship.position.z > 26) {
          sc.active = false
          sc.ship.visible = false
        }
      }

      // --- cápsulas de siembra --------------------------------------------------
      for (const p of pods) {
        if (!p.active) {
          p.timer -= dt
          if (p.timer <= 0 && !sinCapsulas) launchPod(p)
          continue
        }
        p.mesh.position.addScaledVector(p.v, dt)
        p.mesh.rotation.z += dt * 3
        if (p.mesh.position.y <= 0) {
          // Impacto: fogonazo verde que ilumina el fondo un instante.
          p.active = false
          p.mesh.visible = false
          p.timer = rand(14, 40)
          flashLight.position.copy(p.mesh.position).setY(3)
          flashLight.intensity = 500
        }
      }
      if (flashLight.intensity > 0) flashLight.intensity = Math.max(0, flashLight.intensity - dt * 2600)

      // --- esporas flotando -----------------------------------------------------
      const sp = sporeGeo.attributes.position.array
      for (let i = 0; i < sporeCount; i++) {
        sp[i * 3 + 1] += sporeRise[i] * dt
        sp[i * 3] += Math.sin(clock * 0.6 + i) * 0.25 * dt
        if (sp[i * 3 + 1] > 10) {
          sp[i * 3 + 1] = 0
          sp[i * 3] = rand(-26, 26)
          sp[i * 3 + 2] = rand(FIELD.spawnZ, FIELD.baseZ + 4)
        }
      }
      sporeGeo.attributes.position.needsUpdate = true

      // nubes
      for (const c of clouds) {
        c.group.position.x += c.speed * dt
        if (c.group.position.x > 150) c.group.position.x = -150
      }

      // A los exploradores y a la nodriza, que se mueven, los esquivan sobre la marcha.
      estorbos.length = 0
      for (const sc of scouts) if (sc.active) estorbos.push({ p: sc.ship.position, vx: 0, vz: sc.speed, r: 1.6 * sc.ship.scale.x })
      if (mother.visible) estorbos.push({ p: mother.position, vx: 0.55, vz: 0, r: 12, alto: 3 })
      aves.update(dt, estorbos)

      // lo que arrastra el viento
      weeds.forEach((w, i) => {
        if (!w.active) {
          w.timer -= dt
          if (w.timer <= 0) {
            w.timer = rand(ESPERA_VIENTO[0], ESPERA_VIENTO[1])
            launchWeed(w, i)
          }
          return
        }
        const v = VUELO[tipoViento] ?? VUELO.rodadora
        const p = w.mesh.position
        w.vida += dt
        w.golpe -= dt
        // Si alguien pasa por encima, sale despedido hacia el otro lado y bota.
        if (w.golpe <= 0) {
          algunCuerpo((x, z) => {
            const dx = p.x - x; const dz = p.z - z
            const d = Math.hypot(dx, dz)
            if (d > 0.9 || d < 1e-3) return false
            const f = PATADA[tipoViento] ?? 4
            w.vx = dx / d * f
            w.vz = dz / d * f
            w.vy = Math.max(w.vy, f * 0.55)
            w.golpe = 0.5
            return true
          })
        }
        // El viento lo vuelve a llevar poco a poco a su rumbo.
        w.vz += (w.viento - w.vz) * Math.min(1, dt * 0.7)
        w.vx -= w.vx * Math.min(1, dt * 1.1)
        w.vy -= v.gravedad * dt
        // Avanza rebotando en lo que no se pisa (un banco, una farola, el agua).
        // Por el aire, a más de metro y medio, pasa por encima.
        const nx = p.x + w.vx * dt
        const nz = p.z + w.vz * dt
        if (w.G && p.y < 1.5) {
          if (sePisa(w.G, nx, p.z, 1)) p.x = nx; else w.vx = -w.vx * 0.5
          if (sePisa(w.G, p.x, nz, 1)) p.z = nz; else { w.vz = -w.vz * 0.5; w.viento = -w.viento }
        } else { p.x = nx; p.z = nz }
        const piso = w.G ? alturaSuelo(w.G, p.x, p.z) : 0
        p.y += w.vy * dt
        if (p.y < v.suelo + piso) { p.y = v.suelo + piso; w.vy = rand(...v.bote) * (w.golpe > 0 ? 1.4 : 1) }
        // Rueda sobre su avance (girando sobre Z parecía que patinaba de lado), y
        // tanto más cuanto más corre.
        const corre = Math.hypot(w.vx, w.vz) / Math.max(1, Math.abs(w.viento))
        w.mesh.rotation.x -= Math.sign(w.vz || 1) * w.spin * corre * dt
        w.mesh.rotation.y += w.spin * 0.25 * dt
        // Crece al salir y mengua al llegar al final de su tramo libre.
        w.entra = Math.min(1, w.entra + dt / 0.35)
        const alFinal = w.viento > 0 ? p.z > w.z1 - 0.8 : p.z < w.z0 + 0.8
        if (w.sale < 0 && (alFinal || w.vida > 30)) w.sale = 0
        if (w.sale >= 0) w.sale += dt
        w.mesh.scale.setScalar(Math.max(0.01, w.talla * w.entra * (w.sale >= 0 ? 1 - w.sale / 0.5 : 1)))
        if (w.sale >= 0.5 || p.z < FIELD.spawnZ - 18 || p.z > FIELD.baseZ + 14) {
          w.active = false
          w.mesh.visible = false
          w.timer = rand(ESPERA_VIENTO[0], ESPERA_VIENTO[1])
        }
      })

      moverBicho(dt)

      // polvo arrastrado
      const arr = dustGeo.attributes.position.array
      for (let i = 0; i < dustCount; i++) {
        arr[i * 3] += dustVel[i] * dt
        arr[i * 3 + 1] += Math.sin(performance.now() * 0.001 + i) * 0.2 * dt
        if (arr[i * 3] > 42) {
          arr[i * 3] = -42
          arr[i * 3 + 1] = rand(0.2, 7)
          arr[i * 3 + 2] = rand(FIELD.spawnZ - 10, FIELD.baseZ + 6)
        }
      }
      dustGeo.attributes.position.needsUpdate = true

      // trapos ondeando
      for (const r of rags) {
        r.phase += dt * 3.4
        r.mesh.rotation.y = Math.sin(r.phase) * 0.5
        r.mesh.rotation.z = Math.sin(r.phase * 1.7) * 0.25
      }

      // columna de humo: cada bola sube, se hincha y se desvanece en bucle
      for (const p of stack) {
        p.t += dt * 0.22
        if (p.t > 1) p.t -= 1
        p.mesh.position.y = 0.6 + p.t * 9
        p.mesh.position.x = stackX + Math.sin(p.t * 3) * 1.4 + p.t * 2.5
        p.mesh.scale.setScalar(0.5 + p.t * 2.4)
        p.mesh.material.opacity = 0.42 * (1 - p.t)
      }
    }
  }
}
