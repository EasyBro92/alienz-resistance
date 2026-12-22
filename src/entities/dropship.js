import * as THREE from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { cargadorGLTF } from '../gltf.js'
import { FIELD } from '../config.js'
import { brilla, apagarEmision, CAPA_BRILLO } from '../systems/resplandor.js'

// Nave de desembarco. Antes cada oleada aparecía de la nada al fondo de la
// carretera: los huéspedes se materializaban en el asfalto y no había ninguna
// razón visible para que llegaran justo ahí. Ahora llega una nave volando desde
// el fondo, frena, se posa, abre la proa, baja la rampa y salen de dentro.
//
// La nave es ANCHA a propósito, tanto como la carretera. Con una nave estrecha
// habría que sacar a los huéspedes por el centro y luego repartirlos a sus
// carriles, y eso obliga a inventarles un camino en diagonal que no encaja con
// nada del juego. Así cada uno aparece ya en su carril, al pie de la rampa.
//
// Hay un casco distinto por ronda. Lo que cambia es SOLO el casco: la bodega,
// la rampa y las patas son las mismas piezas para todos, porque la punta de la
// rampa es la que decide dónde aparecen los huéspedes y no puede moverse de una
// oleada a otra. Los cascos se construyen todos al arrancar y se enciende uno;
// crearlos y destruirlos en cada oleada daría un tirón justo al aterrizar.

const easeOut = t => 1 - Math.pow(1 - t, 3)
// Un vaivén más tendido que easeInOut: para los giros, que con aquel daban media
// vuelta de un latigazo.
const suave = t => 0.5 - 0.5 * Math.cos(Math.PI * t)
const easeInOut = t => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2

// Tiempo total desde que se avisa hasta que la compuerta queda abierta. El
// director de oleadas se apoya en este número para llamar con antelación.
export const LLEGADA = 3.4
const T_BAJADA = 2.4
const T_RAMPA = 1.0
const T_SUBIDA = 3.4
// Cuántos metros por detrás de su sitio empieza a llegar, y cuánto se aleja al
// irse. Desde la cámara de juego solo se ven unos trece metros de aire a
// CUALQUIER distancia (medido: el borde de arriba cae a 12-13 m de alto de la
// base hasta noventa metros más allá), así que entrando por arriba y desde atrás
// asoma por el borde ya en movimiento, y al irse sale por arriba sin esfumarse.
const ACERCA = 26
const ALEJA = 70
// Lo mínimo que la compuerta se queda abierta desde que termina de abrirse.
const ESPERA = 3
// Desde dónde baja. Parece poco, y lo es a propósito: la cámara va inclinada
// 25° y el borde superior del encuadre queda justo por debajo del horizonte, así
// que al fondo de la carretera solo hay unos trece metros de aire visibles. Con
// una entrada desde 44 la nave pasaba nueve décimas partes de la bajada tapada
// por el marcador y aparecía de golpe a un palmo del suelo.
const ALTURA = 13

const metal = (color, rough = 0.38, mtl = 0.7) =>
  new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: mtl })
const brillo = color =>
  new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 2.2, roughness: 0.3 })

// Un casco por ronda. `luz` es el color de las balizas y también el de la
// bodega y los listones de la rampa, así que cada nave llega con su propio
// color de luz y se distinguen de un vistazo aunque estén lejos y con niebla.
const FLOTA = [
  { nombre: 'platillo', casco: 0x5a6572, oscuro: 0x2a323b, luz: 0x6fe39a, cristal: 0x123024 },
  { nombre: 'cuña', casco: 0xa89678, oscuro: 0x4a4034, luz: 0xffb03a, cristal: 0x3a2410 },
  { nombre: 'lóbulos', casco: 0x6b5a86, oscuro: 0x2e2542, luz: 0xc07ad8, cristal: 0x2a1038 },
  { nombre: 'anillo', casco: 0x4d6d78, oscuro: 0x21343c, luz: 0x7fd8ff, cristal: 0x0d2a38 },
  { nombre: 'nodriza', casco: 0x7a4038, oscuro: 0x33191a, luz: 0xff5a4d, cristal: 0x3a0f12 }
]

// Cada constructor devuelve el grupo del casco y va apuntando sus balizas en
// `balizas`. Todos dejan libre la franja de delante (z > 3.6) y por debajo de
// y = 1.2, que es por donde asoman la bodega y la rampa.
const CASCOS = [

  // 0 · Platillo. El de siempre: prisma de ocho lados achatado con cúpula.
  (M, balizas) => {
    const g = new THREE.Group()
    const casco = new THREE.Mesh(new THREE.CylinderGeometry(5.4, 6.7, 1.6, 8), M.casco)
    casco.scale.z = 0.8
    casco.position.y = 3.3
    casco.castShadow = true
    g.add(casco)

    const panza = new THREE.Mesh(new THREE.CylinderGeometry(6.7, 3.4, 1.5, 8), M.oscuro)
    panza.scale.z = 0.8
    panza.position.y = 1.85
    g.add(panza)

    const cresta = new THREE.Mesh(new THREE.CylinderGeometry(3.6, 5.2, 1.1, 8), M.casco)
    cresta.scale.z = 0.8
    cresta.position.y = 4.6
    g.add(cresta)

    const puente = new THREE.Mesh(
      new THREE.SphereGeometry(2.2, 18, 10, 0, Math.PI * 2, 0, Math.PI / 2), M.cristal)
    puente.scale.set(1, 0.62, 0.8)
    puente.position.set(0, 5.1, 0.6)
    g.add(puente)

    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2 + Math.PI / 8
      baliza(g, balizas, M, Math.cos(a) * 6.3, 2.7, Math.sin(a) * 6.3 * 0.8, i * 0.8)
    }
    return g
  },

  // 1 · Cuña. Un prisma de tres lados con la punta hacia atrás: desde la cámara
  // se ve el lado ancho, y la nave parece una plancha que viene de frente.
  (M, balizas) => {
    const g = new THREE.Group()
    const R = 7.6
    const cuerpo = new THREE.Mesh(new THREE.CylinderGeometry(R, R * 0.86, 2, 3), M.casco)
    cuerpo.rotation.y = Math.PI          // la punta, atrás; el canto ancho, delante
    cuerpo.position.y = 4.3
    cuerpo.castShadow = true
    g.add(cuerpo)

    const quilla = new THREE.Mesh(new THREE.CylinderGeometry(R * 0.78, R * 0.42, 1.6, 3), M.oscuro)
    quilla.rotation.y = Math.PI
    quilla.position.y = 3
    g.add(quilla)

    // Aleta dorsal: le da un perfil que no es solo una loncha.
    const aleta = new THREE.Mesh(new THREE.BoxGeometry(0.7, 2.3, 5.4), M.casco)
    aleta.position.set(0, 6.1, -2.2)
    aleta.rotation.x = -0.18
    g.add(aleta)

    // Dos toberas al fondo, que es lo que se ve cuando ya se está yendo.
    for (const sx of [-3.4, 3.4]) {
      const tobera = new THREE.Mesh(new THREE.CylinderGeometry(1.05, 1.25, 2.2, 12), M.oscuro)
      tobera.rotation.x = Math.PI / 2
      tobera.position.set(sx, 4.3, -4.6)
      g.add(tobera)
      const fuego = new THREE.Mesh(new THREE.CircleGeometry(0.95, 12), M.luz)
      fuego.position.set(sx, 4.3, -5.72)
      fuego.rotation.y = Math.PI
      g.add(fuego)
    }

    for (let i = 0; i < 5; i++) {
      baliza(g, balizas, M, -5.2 + i * 2.6, 3.4, 3.5, i * 1.1)
    }
    return g
  },

  // 2 · Lóbulos. Tres cápsulas fundidas en fila, la del centro más alta. Es la
  // silueta más orgánica de la flota: parece crecida, no fabricada.
  (M, balizas) => {
    const g = new THREE.Group()
    const espina = new THREE.Mesh(new THREE.BoxGeometry(11.4, 1.1, 3.4), M.oscuro)
    espina.position.y = 2.9
    g.add(espina)

    const lobulos = [[-4.6, 2.9, 2.7], [0, 3.6, 3.7], [4.6, 2.9, 2.7]]
    for (const [lx, ly, r] of lobulos) {
      const pod = new THREE.Mesh(new THREE.SphereGeometry(r, 16, 12), M.casco)
      pod.scale.set(1, 0.62, 0.78)
      pod.position.set(lx, ly, 0)
      pod.castShadow = true
      g.add(pod)
      // Franja de ojos por debajo de cada cápsula.
      for (let i = 0; i < 3; i++) {
        baliza(g, balizas, M, lx - 0.9 + i * 0.9, ly - r * 0.5, r * 0.7, lx * 0.3 + i * 0.7)
      }
    }

    const ojo = new THREE.Mesh(new THREE.SphereGeometry(1.5, 16, 10, 0, Math.PI * 2, 0, Math.PI / 2), M.cristal)
    ojo.scale.set(1, 0.7, 0.8)
    ojo.position.set(0, 5.5, 0.8)
    g.add(ojo)
    return g
  },

  // 3 · Anillo. Un toro que gira despacio alrededor de un núcleo. El giro está
  // en el propio casco, no en el grupo: así sigue girando ya posada.
  (M, balizas) => {
    const g = new THREE.Group()
    const anillo = new THREE.Mesh(new THREE.TorusGeometry(5.9, 1.05, 10, 22), M.casco)
    anillo.rotation.x = -Math.PI / 2
    anillo.scale.z = 0.8
    anillo.position.set(0, 3.9, -1.2)
    anillo.castShadow = true
    g.add(anillo)
    g.userData.gira = anillo         // lo hace rodar update()

    const nucleo = new THREE.Mesh(new THREE.SphereGeometry(2.9, 18, 12), M.oscuro)
    nucleo.scale.set(1, 0.72, 0.85)
    nucleo.position.set(0, 4, -1.2)
    g.add(nucleo)

    const corona = new THREE.Mesh(new THREE.SphereGeometry(1.7, 16, 10, 0, Math.PI * 2, 0, Math.PI / 2), M.cristal)
    corona.scale.set(1, 0.8, 0.85)
    corona.position.set(0, 5.1, -1)
    g.add(corona)

    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2
      baliza(g, balizas, M, Math.cos(a) * 4.1, 4, -1.2 + Math.sin(a) * 4.1 * 0.8, i * 1.05)
    }
    return g
  },

  // 4 · Nodriza. Solo baja en la oleada del jefe: más grande que las demás,
  // con una corona de púas y el doble de balizas.
  (M, balizas) => {
    const g = new THREE.Group()
    const plato = new THREE.Mesh(new THREE.CylinderGeometry(6.2, 7.6, 1.4, 12), M.casco)
    plato.scale.z = 0.82
    plato.position.y = 2.9
    plato.castShadow = true
    g.add(plato)

    const segundo = new THREE.Mesh(new THREE.CylinderGeometry(4.6, 6.4, 1.5, 12), M.oscuro)
    segundo.scale.z = 0.82
    segundo.position.y = 4.1
    g.add(segundo)

    const torre = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 3.4, 1.6, 12), M.casco)
    torre.scale.z = 0.85
    torre.position.y = 5.4
    g.add(torre)

    const nido = new THREE.Mesh(new THREE.SphereGeometry(1.9, 18, 12, 0, Math.PI * 2, 0, Math.PI / 2), M.cristal)
    nido.scale.set(1, 0.85, 0.85)
    nido.position.y = 6.1
    g.add(nido)

    // Púas hacia fuera, inclinadas: la única de la flota que se lee agresiva.
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2
      const pua = new THREE.Mesh(new THREE.ConeGeometry(0.42, 2.6, 6), M.oscuro)
      pua.position.set(Math.cos(a) * 7, 2.6, Math.sin(a) * 7 * 0.82)
      pua.rotation.z = -Math.cos(a) * 1.1
      pua.rotation.x = Math.sin(a) * 1.1
      g.add(pua)
      baliza(g, balizas, M, Math.cos(a) * 6.1, 3.6, Math.sin(a) * 6.1 * 0.82, i * 0.55)
    }
    return g
  }
]

// Los cascos modelados, uno por nave de la flota y en el mismo orden.
//
// Solo el CASCO. La bodega, la rampa y las patas siguen siendo las piezas de
// siempre, y no por pereza: la punta de la rampa es la que decide en qué punto
// del asfalto aparece cada huésped, y no puede moverse de una oleada a otra.
// Una malla de un archivo tampoco se abre, y aquí hay una compuerta que abrir.
const CASCOS_3D = [
  'models/nave-platillo.glb',
  'models/nave-cuna.glb',
  'models/nave-lobulos.glb',
  'models/nave-anillo.glb',
  'models/nave-nodriza.glb'
]

// Dónde tiene que caber el casco para no tapar lo que importa.
//
// La nave es ancha como la carretera a propósito, y por debajo de y = 1.2 y por
// delante de z = 3.6 va la bodega con su compuerta. Un casco que invada esa
// franja tapa el hueco por donde salen los huéspedes, que es literalmente lo
// único que la nave tiene que hacer. Se mide la pieza que venga y se encaja.
// El casco, más ancho que la bodega que cuelga de él pero sin pasarse: con la
// bodega otra vez en 8,4, doce y medio ya la deja sobresaliendo por los dos
// lados —que es lo que hace que la bodega parezca colgada DE la nave y no
// atornillada delante— y la nave vuelve a tener el tamaño que tenía.
const ANCHO = 12.5
// La panza del casco, y va a propósito por DEBAJO del dintel de la bodega: el
// casco se come el metro de arriba del marco y la bodega deja de leerse como una
// caja apoyada delante para leerse como un hueco abierto EN la nave. Colocado
// por encima, quedaban separados y parecía un garaje con un platillo encima.
const SUELO = 2.6
// Y el morro sobresale por delante de la boca de la bodega (z = 4,8), así que
// la nave hace de visera sobre su propia compuerta.
const FRENTE = 5.6

function encajarCasco (raiz) {
  // Los cascos de Meshy traen luz propia de fábrica y se veían fluorescentes.
  apagarEmision(raiz)
  raiz.updateWorldMatrix(true, true)
  const caja = new THREE.Box3().setFromObject(raiz)
  const tam = caja.getSize(new THREE.Vector3())
  if (tam.x < 0.01) return null

  // A lo ancho de la carretera, no a lo largo. Meshy no garantiza hacia dónde
  // mira el modelo: la cuña y los lóbulos salían con el lado largo en
  // profundidad y la nave llegaba de costado. Se gira un cuarto de vuelta y se
  // vuelve a medir.
  if (tam.z > tam.x * 1.15) {
    raiz.rotation.y += Math.PI / 2
    raiz.updateWorldMatrix(true, true)
    caja.setFromObject(raiz)
    caja.getSize(tam)
  }

  raiz.scale.multiplyScalar(ANCHO / tam.x)
  raiz.updateWorldMatrix(true, true)
  caja.setFromObject(raiz)

  // Apoyada por abajo en el techo de la bodega y retirada por delante: lo que
  // sobresalga hacia atrás da igual, ahí no hay nada.
  raiz.position.y += SUELO - caja.min.y
  raiz.position.z += FRENTE - caja.max.z
  raiz.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true } })
  return raiz
}

// El resplandor dibuja solo lo que emite luz, SIN nada que lo tape: el suelo
// encendido de la bodega se colaba por las compuertas cerradas (la panza volaba
// verde, como una pecera) y la base alien, por la nave entera cuando le queda
// delante (Nápoles, Madrid). Cada pieza maciza de la nave lleva una copia negra que
// solo existe en esa pasada: no se ve, pero tapa.
const TAPA = new THREE.MeshBasicMaterial({
  color: 0x000000, side: THREE.DoubleSide, fog: false, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1
})
function tapaElBrillo (malla) {
  const t = new THREE.Mesh(malla.geometry, TAPA)
  t.layers.set(CAPA_BRILLO)
  malla.add(t)
}

// Las balizas no vienen en el archivo, y son la mitad de la lectura: es lo que
// dice desde lejos de qué nave se trata y lo que late mientras baja. Se ponen
// en corona alrededor del casco ya encajado, con su color de flota.
//
// Cuelgan de la `envoltura`, no del casco: el modelo viene de Meshy y se escala
// unas seis veces, y colgadas de él se escalaban con él. Hasta el 22/12 eran ocho
// bolas de tres metros flotando a treinta de alto, fuera del cuadro: en el juego
// no se habían visto nunca (salieron al filmar la nave de cerca).
function balizasEnCorona (casco, envoltura, lista, M, cuantas = 10) {
  casco.updateWorldMatrix(true, true)
  const caja = new THREE.Box3().setFromObject(casco)
  const cx = (caja.min.x + caja.max.x) / 2
  const cz = (caja.min.z + caja.max.z) / 2
  const y = caja.min.y + (caja.max.y - caja.min.y) * 0.34
  for (let i = 0; i < cuantas; i++) {
    const a = ((i + 0.5) / cuantas) * Math.PI * 2
    // Un rayo desde fuera hacia el centro: se posan en la chapa, que los cascos
    // no son redondos (una corona a ojo las dejaba en el aire en la cuña).
    const dir = new THREE.Vector3(-Math.cos(a), 0, -Math.sin(a))
    const toca = new THREE.Raycaster(new THREE.Vector3(cx, y, cz).addScaledVector(dir, -20), dir, 0, 20)
      .intersectObject(casco, true)[0]
    if (!toca) continue
    const p = toca.point
    // Detrás de la góndola no, que no se verían.
    if (Math.abs(p.x) < 5 && p.z > 1.5) continue
    const b = baliza(envoltura, lista, M, p.x, p.y, p.z, i * 0.7)
    b.scale.setScalar(0.75)
  }
}

function baliza (padre, lista, M, x, y, z, fase) {
  const b = new THREE.Mesh(new THREE.SphereGeometry(0.24, 8, 6), M.luz.clone())
  b.position.set(x, y, z)
  b.userData.fase = fase
  brilla(b)
  padre.add(b)
  lista.push(b)
  return b
}

// Un punto de la proa: media superelipsoide (la parte de delante, z >= 0) con
// los exponentes por debajo de uno, que la hacen más «caja redondeada» que
// huevo: así tapa las esquinas del marco sin dejar de ser un morro. `phi` va de
// abajo (-pi/2) a arriba y `th` del centro (0) al costado (±pi/2).
function puntoProa (a, b, c, phi, th) {
  const sp = (v, e) => Math.sign(v) * Math.pow(Math.abs(v), e)
  const cp = Math.max(0, Math.cos(phi))
  const y = b * sp(Math.sin(phi), 0.4)
  return [
    anchoProa(a, y / b) * sp(cp, 0.5) * sp(Math.sin(th), 0.55),
    y,
    c * sp(cp, 0.5) * sp(Math.cos(th), 0.55)
  ]
}

// El ancho de la góndola según la altura (h de -1 abajo a 1 arriba): estrecha
// en la quilla y abierta arriba, donde se junta con el casco. Igual de ancha
// arriba que abajo era una caja (o un bidón) colgada del platillo; así parece
// que la panza de la nave baja hasta formarla. `a` es el ancho a media altura.
function anchoProa (a, h) {
  const k = Math.pow(Math.min(1, Math.max(0, (h + 1) / 2)), 1.4)
  return a * (0.86 + 0.36 * k)
}

// La sección de la góndola (la misma curva que el canto de la proa): `u` da la
// vuelta entera, de la derecha (0) hacia arriba.
function seccionProa (a, b, u) {
  const sp = (v, e) => Math.sign(v) * Math.pow(Math.abs(v), e)
  const h = sp(Math.sin(u), 0.4)
  return [anchoProa(a, h) * sp(Math.cos(u), 0.5), b * h]
}

// El tubo de la góndola, de z0 a z1, abierto por las dos puntas.
function tuboProa (a, b, z0, z1, nu = 40) {
  const pos = []
  const idx = []
  const uv = []
  for (let i = 0; i <= nu; i++) {
    const [x, y] = seccionProa(a, b, (i / nu) * Math.PI * 2)
    pos.push(x, y, z0, x, y, z1)
    uv.push((i / nu) * 6, z0 / 2.4, (i / nu) * 6, z1 / 2.4)
  }
  for (let i = 0; i < nu; i++) {
    const p = i * 2
    idx.push(p, p + 2, p + 1, p + 1, p + 2, p + 3)
  }
  return acabar(pos, idx, uv, b)
}

// Cierra una pieza de la góndola: normales, UV y la sombra de abajo en el color
// de cada vértice (de 0,5 en la quilla a 1 arriba, por la altura `y` sobre el
// centro de la sección, que va de -b a b).
function acabar (pos, idx, uv, b) {
  const g = new THREE.BufferGeometry()
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3))
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2))
  const col = []
  for (let i = 1; i < pos.length; i += 3) {
    const k = Math.min(1, Math.max(0, (pos[i] / b + 1) / 2))
    const s = 0.5 + 0.5 * k * k * (3 - 2 * k)
    col.push(s, s, s)
  }
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3))
  g.setIndex(idx)
  g.computeVertexNormals()
  return g
}

// Un cordón que rodea la sección: las juntas de la góndola.
function aroProa (a, b, r) {
  const puntos = []
  for (let i = 0; i < 40; i++) {
    const [x, y] = seccionProa(a, b, (i / 40) * Math.PI * 2)
    puntos.push(new THREE.Vector3(x, y, 0))
  }
  return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(puntos, true), 60, r, 5, true)
}

// Un trozo de la superelipsoide entre dos ángulos `th` (0 = delante, pi =
// detrás): la cola de la góndola es la mitad de atrás.
function cascaProa (a, b, c, th0, th1, nu = 16, nv = 18) {
  const pos = []
  const idx = []
  const uv = []
  for (let j = 0; j <= nv; j++) {
    const phi = -Math.PI / 2 + Math.PI * j / nv
    for (let i = 0; i <= nu; i++) {
      pos.push(...puntoProa(a, b, c, phi, th0 + (th1 - th0) * (i / nu)))
      uv.push((i / nu) * 3, (j / nv) * 1.5)
    }
  }
  for (let j = 0; j < nv; j++) {
    for (let i = 0; i < nu; i++) {
      const p = j * (nu + 1) + i
      const q = p + nu + 1
      idx.push(p, p + 1, q, p + 1, q + 1, q)
    }
  }
  return acabar(pos, idx, uv, b)
}

// Una de las dos mitades de la proa, con el canto de fuera sobre el eje de su
// bisagra (x = 0 de la pieza): así basta girarla en y para abrirla.
function petalo (a, b, c, lado, nu = 10, nv = 18) {
  const pos = []
  const idx = []
  const uv = []
  for (let j = 0; j <= nv; j++) {
    const phi = -Math.PI / 2 + Math.PI * j / nv
    for (let i = 0; i <= nu; i++) {
      const [x, y, z] = puntoProa(a, b, c, phi, lado * (Math.PI / 2) * (i / nu))
      pos.push(x - lado * a, y, z)
      uv.push((i / nu) * 1.5, (j / nv) * 1.5)
    }
  }
  for (let j = 0; j < nv; j++) {
    for (let i = 0; i < nu; i++) {
      const p = j * (nu + 1) + i
      const q = p + nu + 1
      if (lado > 0) idx.push(p, p + 1, q, p + 1, q + 1, q)
      else idx.push(p, q, p + 1, p + 1, q, q + 1)
    }
  }
  return acabar(pos, idx, uv, b)
}

// Chapas de casco, en gris claro (el tono lo pone el color del material, el de
// cada nave): placas a matajunta de tonos algo distintos, juntas oscuras,
// remaches y alguna rejilla. Sin azar: sale igual cada vez.
function texturaChapas () {
  const c = document.createElement('canvas')
  c.width = c.height = 256
  const x = c.getContext('2d')
  x.fillStyle = '#c9cdd2'
  x.fillRect(0, 0, 256, 256)
  const ruido = (i, j) => { const s = Math.sin(i * 12.9898 + j * 78.233) * 43758.5453; return s - Math.floor(s) }
  for (let j = 0; j < 4; j++) {
    const desfase = (j % 2) * 48
    for (let i = -1; i < 3; i++) {
      const tono = 188 + Math.round((ruido(i, j) - 0.5) * 34)
      x.fillStyle = `rgb(${tono},${tono + 3},${tono + 7})`
      x.fillRect(i * 96 + desfase + 2, j * 64 + 2, 92, 60)
    }
  }
  x.fillStyle = '#4a4f56'
  for (let j = 0; j <= 4; j++) x.fillRect(0, j * 64 - 1, 256, 3)
  for (let j = 0; j < 4; j++) {
    const desfase = (j % 2) * 48
    for (let i = -1; i < 4; i++) x.fillRect(i * 96 + desfase - 1, j * 64, 3, 64)
  }
  x.fillStyle = 'rgba(60,64,70,0.8)'
  for (let j = 0; j < 4; j++) {
    for (let k = 0; k < 16; k++) {
      x.beginPath(); x.arc(k * 16 + 8, j * 64 + 7, 1.6, 0, Math.PI * 2); x.fill()
    }
  }
  // Dos rejillas: lo que hace que se lea como máquina y no como cerámica.
  for (const [gx, gy] of [[30, 150], [170, 30]]) {
    x.fillStyle = '#5d636b'
    x.fillRect(gx, gy, 44, 22)
    x.fillStyle = '#2c3036'
    for (let k = 0; k < 6; k++) x.fillRect(gx + 4 + k * 7, gy + 4, 3, 14)
  }
  const t = new THREE.CanvasTexture(c)
  t.wrapS = t.wrapT = THREE.RepeatWrapping
  t.colorSpace = THREE.SRGBColorSpace
  t.anisotropy = 4
  return t
}

// El chorro de una tobera: un cono abierto con la punta arriba (en la boca) y
// la base un metro más abajo, que se apaga hacia abajo con el alfa de cada
// vértice. Con un cono de un solo color se veía un embudo de cristal macizo.
function conoDegradado () {
  const g = new THREE.CylinderGeometry(0.5, 1.3, 1, 16, 4, true)
  g.translate(0, -0.5, 0)
  const n = g.attributes.position.count
  const col = new Float32Array(n * 4)
  for (let i = 0; i < n; i++) {
    const y = g.attributes.position.getY(i)    // 0 en la boca, -1 abajo
    col.set([1, 1, 1, Math.pow(1 + y, 1.6)], i * 4)
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 4))
  return g
}

// El tono medio de un casco de Meshy, sacado de su textura: así la góndola es
// de la misma «chapa» que la nave que la lleva y no una pieza de otro color. Se
// mide una vez por casco (se guarda en el propio casco); `null` si no trae
// textura o aún no está lista, y entonces vale el color de la flota.
const lienzoTono = typeof document !== 'undefined' ? document.createElement('canvas') : null
function tonoDe (casco) {
  if (casco.userData.tono !== undefined) return casco.userData.tono
  let img = null
  casco.traverse(o => { if (!img && o.isMesh && o.material?.map?.image) img = o.material.map.image })
  if (!img || !lienzoTono || !(img.width > 0)) return null
  lienzoTono.width = lienzoTono.height = 16
  const x = lienzoTono.getContext('2d', { willReadFrequently: true })
  try {
    x.drawImage(img, 0, 0, 16, 16)
    const d = x.getImageData(0, 0, 16, 16).data
    let r = 0, g = 0, b = 0, n = 0
    for (let i = 0; i < d.length; i += 4) {
      if (d[i + 3] < 128) continue
      r += d[i]; g += d[i + 1]; b += d[i + 2]; n++
    }
    if (!n) return (casco.userData.tono = null)
    // Un poco más claro que la media: la textura ya trae sus sombras pintadas y
    // la góndola las pone por su cuenta.
    const c = new THREE.Color().setRGB(r / n / 255 * 1.15, g / n / 255 * 1.15, b / n / 255 * 1.15, THREE.SRGBColorSpace)
    return (casco.userData.tono = c)
  } catch (e) {
    return (casco.userData.tono = null)
  }
}

// Un aro difuminado en un lienzo: el polvo que levanta el chorro (de `dentro` a
// `fuera` del radio es lo opaco) o, con los dos a cero, una mancha de luz.
function texturaAro ([r, g, b], dentro, fuera) {
  const c = document.createElement('canvas')
  c.width = c.height = 128
  const x = c.getContext('2d')
  const gr = x.createRadialGradient(64, 64, 0, 64, 64, 64)
  const col = a => `rgba(${r},${g},${b},${a})`
  if (fuera > 0) {
    gr.addColorStop(0, col(0))
    gr.addColorStop(dentro, col(0.05))
    gr.addColorStop(fuera, col(0.85))
    gr.addColorStop(1, col(0))
  } else {
    gr.addColorStop(0, col(1))
    gr.addColorStop(0.5, col(0.45))
    gr.addColorStop(1, col(0))
  }
  x.fillStyle = gr
  x.fillRect(0, 0, 128, 128)
  const t = new THREE.CanvasTexture(c)
  t.colorSpace = THREE.SRGBColorSpace
  return t
}

// `alFase` avisa de cada tramo de la secuencia: bajando, posada, rampa,
// subiendo. Se pasa desde fuera en vez de que la nave llame al sonido ella
// misma, porque una entidad que solo sabe de geometría y de tiempos es la que se
// puede probar sin montar medio juego alrededor.
export function createDropship (alFase) {
  const group = new THREE.Group()
  group.visible = false

  // --- flota ---------------------------------------------------------------
  const balizas = []
  const cascos = FLOTA.map(p => {
    const M = {
      casco: metal(p.casco),
      oscuro: metal(p.oscuro, 0.5, 0.6),
      cristal: new THREE.MeshStandardMaterial({ color: p.cristal, roughness: 0.12, metalness: 0.2 }),
      luz: brillo(p.luz)
    }
    const propias = []
    const g = CASCOS[FLOTA.indexOf(p)](M, propias)
    g.visible = false
    group.add(g)
    balizas.push(...propias)
    return g
  })
  let casco = cascos[0]

  // --- cascos modelados, cuando lleguen ------------------------------------
  //
  // Se cargan DESPUES y sin bloquear. La partida arranca con los cascos de
  // cajas y cilindros de siempre y cada uno se releva en cuanto su archivo
  // termina de bajar: si la red va lenta, o si un archivo falta, se juega
  // exactamente igual con el casco procedural. Un adorno no puede impedir que
  // empiece una oleada.
  //
  // El relevo es por indice, asi que la nave que ya este en el aire no cambia
  // a media bajada: la siguiente llamada a vestir() elige de la lista nueva.
  const cargador = cargadorGLTF()
  // Cascos que terminaron de bajar con la nave en el aire: se ponen en la
  // siguiente llegada, no en mitad de la bajada.
  const pendientes = []
  CASCOS_3D.forEach((url, i) => {
    cargador.loadAsync(url).then(gltf => {
      const nuevo = encajarCasco(gltf.scene)
      if (!nuevo) return
      const envoltura = new THREE.Group()
      envoltura.add(nuevo)
      const mallas = []
      nuevo.traverse(o => { if (o.isMesh) mallas.push(o) })
      mallas.forEach(tapaElBrillo)
      balizasEnCorona(nuevo, envoltura, balizas, { luz: brillo(FLOTA[i].luz) })
      envoltura.visible = false
      group.add(envoltura)
      // El de cajas se queda en la escena pero apagado: si el modelado diera
      // problemas, volver es cambiar una linea.
      const viejo = cascos[i]
      // Si es el casco que lleva puesto la nave y está en el aire, NO se cambia
      // ahora. Cambiarlo en mitad de la bajada hacía que la nave cambiara de
      // forma o de orientación de golpe, y pasaba sobre todo en móviles lentos,
      // que es donde el modelo acaba de descargarse con la nave ya volando.
      if (casco === viejo && estado !== 'oculta') {
        pendientes[i] = envoltura
      } else {
        viejo.visible = false
        cascos[i] = envoltura
        if (casco === viejo) casco = envoltura
      }
    }).catch(e => console.warn('Casco sin modelo, va el de cajas:', url, e.message))
  })

  // --- piezas comunes ------------------------------------------------------
  // Grafito neutro: sirve con las cinco paletas y no hay que repintarlo.
  const GRIS = metal(0x555f6b, 0.42, 0.65)
  const GRIS_OSCURO = metal(0x272e36, 0.5, 0.6)
  // Estas dos SÍ se repintan en cada llegada, con el color de la nave que toca.
  const LUZ_RAMPA = brillo(0x6fe39a)
  // Emisión moderada: es una superficie grande y plana, y con la misma que un
  // cristal de espora del tamaño de un dedo resplandecía cien veces más área.
  const INTERIOR = new THREE.MeshStandardMaterial({
    color: 0x2bd47a, emissive: 0x2bd47a, emissiveIntensity: 0.45, roughness: 0.6, side: THREE.DoubleSide
  })

  // --- patas ---------------------------------------------------------------
  // Salen de la panza de CADA casco. Antes eran cuatro patas en sitios fijos, y
  // con los cascos de Meshy (platillo, lóbulos, anillo) quedaban fuera de la
  // nave, flotando sin estar enganchadas a nada. Al vestir la nave se busca con
  // un rayo, desde el suelo hacia arriba, dónde está su panza sobre cada pata; la
  // pata es telescópica: sale durante la bajada y se recoge al irse.
  const pataGeo = new THREE.BoxGeometry(0.42, 1, 0.42)
  const pieGeo = new THREE.CylinderGeometry(0.75, 0.9, 0.26, 8)
  const patas = []
  for (let i = 0; i < 4; i++) {
    const pata = new THREE.Mesh(pataGeo, GRIS_OSCURO)
    pata.castShadow = true
    group.add(pata)
    const pie = new THREE.Mesh(pieGeo, GRIS_OSCURO)
    group.add(pie)
    patas.push({ pata, pie, x: 0, z: 0, techo: SUELO })
  }
  // Dos toberas en la panza, a los lados (por fuera de la góndola, que desde la
  // cámara las tapaba); su altura se mide igual que la de las patas.
  const toberasEn = [{ x: -2.5, y: SUELO, z: 0 }, { x: 2.5, y: SUELO, z: 0 }]
  const rayoPata = new THREE.Raycaster()
  const _origenPata = new THREE.Vector3()
  const _arriba = new THREE.Vector3(0, 1, 0)

  function ajustarPatas () {
    group.updateMatrixWorld(true)
    const inversa = group.matrixWorld.clone().invert()
    const caja = new THREE.Box3().setFromObject(casco).applyMatrix4(inversa)
    const cx = (caja.min.x + caja.max.x) / 2
    // Por detrás de la bodega: delante está la rampa y no puede haber patas.
    const cz = Math.min((caja.min.z + caja.max.z) / 2, 1.5)
    const rx = (caja.max.x - caja.min.x) / 2
    const rz = (caja.max.z - caja.min.z) / 2
    ;[[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([sx, sz], i) => {
      const p = patas[i]
      let hecha = false
      // De fuera hacia dentro hasta dar con casco: un anillo o unos lóbulos
      // tienen huecos en la panza.
      for (const k of [0.62, 0.5, 0.38, 0.26, 0.14]) {
        const x = cx + sx * rx * k
        const z = cz + sz * rz * k * 0.7
        rayoPata.set(group.localToWorld(_origenPata.set(x, -5, z)), _arriba)
        const golpe = rayoPata.intersectObject(casco, true).find(h => h.object.isMesh)
        if (!golpe) continue
        const y = group.worldToLocal(golpe.point.clone()).y
        if (y < 0.8 || y > 6) continue
        p.x = x
        p.z = z
        p.techo = y
        hecha = true
        break
      }
      if (!hecha) {
        p.x = cx + sx * 2
        p.z = cz + sz * 1.5
        p.techo = SUELO
      }
    })
    toberasEn.forEach((tb, i) => {
      const sx = i ? 1 : -1
      tb.y = SUELO
      for (const k of [0.84, 0.74, 0.62, 0.5]) {
        const x = cx + sx * rx * k
        const z = cz - rz * 0.1
        rayoPata.set(group.localToWorld(_origenPata.set(x, -5, z)), _arriba)
        const golpe = rayoPata.intersectObject(casco, true).find(h => h.object.isMesh)
        if (!golpe) continue
        const y = group.worldToLocal(golpe.point.clone()).y
        if (y < 0.8 || y > 6) continue
        tb.x = x; tb.z = z; tb.y = y - 0.12
        return
      }
      tb.x = cx + sx * 2.5; tb.z = cz - 0.5
    })
  }

  // k = 0 recogidas contra la panza, k = 1 apoyadas en el suelo. Si la nave se
  // hunde sobre ellas al posarse (y < 0), se acortan lo mismo: el pie no se
  // mete en el asfalto, es el cuerpo el que baja.
  function desplegarPatas (k) {
    const hundida = Math.max(0, -group.position.y)
    for (const p of patas) {
      const largo = Math.max(0.05, (p.techo - hundida) * k)
      p.pata.scale.y = largo
      p.pata.position.set(p.x, p.techo - largo / 2, p.z)
      p.pie.position.set(p.x, p.techo - largo + 0.13, p.z)
      p.pie.visible = k > 0.6
    }
  }

  // --- bodega: una góndola bajo el morro --------------------------------------
  // La bodega sobresale del casco: metida dentro, la puerta quedaba por detrás
  // de la propia panza y no se veía nada. Antes era una caja de cuatro piezas
  // atornillada delante; desde el 21/12 es una GÓNDOLA, un tubo de sección
  // redondeada con la cola afinada que se mete bajo el casco, del color de la
  // nave: la misma bodega, pero con forma de algo que vuela. Por delante la
  // cierra un mamparo con el hueco justo para un huésped de 1,8, y delante del
  // mamparo, la rampa recogida y la proa (más abajo).
  //
  // La nave es estrecha y son los huéspedes los que se adaptan: salen por el
  // CENTRO de la rampa, como se sale de una nave, y se reparten a sus carriles al
  // pisar el asfalto.
  const A_PROA = 4.4
  const B_PROA = 1.75
  const C_PROA = 1.35
  const Y_PROA = 2.45
  const Z_PROA = 5.88
  const Z_COLA = 3.1
  // Casi sin metal: sin reflejos alrededor, el metal sale negro (la primera
  // góndola, con 0,35, era un bulto oscuro más llamativo que la nave entera).
  // Lisa y de un solo tono parecía una bañera colgada del platillo: lleva
  // chapas (`texturaChapas`) y se oscurece hacia abajo con el color de cada
  // vértice, como si la panza de la nave le diera sombra.
  const PIEL = new THREE.MeshStandardMaterial({
    color: 0x5a6572, map: texturaChapas(), vertexColors: true,
    roughness: 0.55, metalness: 0.08, side: THREE.DoubleSide
  })
  const gondola = new THREE.Mesh(tuboProa(A_PROA, B_PROA, Z_COLA, Z_PROA), PIEL)
  gondola.position.y = Y_PROA
  gondola.castShadow = true
  group.add(gondola)
  const cola = new THREE.Mesh(cascaProa(A_PROA, B_PROA, 1.2, Math.PI / 2, Math.PI * 1.5), PIEL)
  cola.position.set(0, Y_PROA, Z_COLA)
  cola.castShadow = true
  group.add(cola)
  tapaElBrillo(gondola)
  tapaElBrillo(cola)
  // Dos juntas oscuras alrededor: sin ellas el tubo era una pastilla de jabón.
  // Fundidas en una malla, como el resto de piezas sueltas de un mismo material
  // (luces, listones): cada malla es una llamada de dibujado más por nave.
  const juntas = new THREE.Mesh(mergeGeometries([3.9, 5.0].map(zj =>
    aroProa(A_PROA + 0.02, B_PROA + 0.02, 0.06).translate(0, 0, zj))), GRIS_OSCURO)
  juntas.position.y = Y_PROA
  group.add(juntas)
  // Una franja de luz por cada costado, del color de la nave, como las balizas
  // del casco: ata la góndola a la nave en vez de parecer una pieza aparte.
  const franjas = new THREE.Mesh(mergeGeometries([-1, 1].map(sx =>
    new THREE.BoxGeometry(0.12, 0.16, 2.3)
      .translate(sx * (anchoProa(A_PROA, 0.25 / B_PROA) - 0.02), Y_PROA + 0.25, 4.45))), LUZ_RAMPA)
  group.add(franjas)
  // El mamparo de delante, con el hueco de la puerta (7 × 2,15, del piso al
  // techo de la bodega).
  const silueta = new THREE.Shape()
  for (let i = 0; i <= 48; i++) {
    const [x, y] = seccionProa(A_PROA - 0.05, B_PROA - 0.05, (i / 48) * Math.PI * 2)
    i ? silueta.lineTo(x, y) : silueta.moveTo(x, y)
  }
  const hueco = new THREE.Path()
  hueco.moveTo(-3.5, 1.35 - Y_PROA); hueco.lineTo(-3.5, 3.5 - Y_PROA)
  hueco.lineTo(3.5, 3.5 - Y_PROA); hueco.lineTo(3.5, 1.35 - Y_PROA); hueco.lineTo(-3.5, 1.35 - Y_PROA)
  silueta.holes.push(hueco)
  const mamparo = new THREE.Mesh(new THREE.ShapeGeometry(silueta, 6), GRIS)
  mamparo.position.set(0, Y_PROA, 5.6)
  group.add(mamparo)
  tapaElBrillo(mamparo)

  for (const wx of [-3.5, 3.5]) {
    const pared = new THREE.Mesh(new THREE.PlaneGeometry(1.9, 2.15), GRIS_OSCURO)
    pared.position.set(wx, 2.42, 4.65)
    pared.rotation.y = wx < 0 ? Math.PI / 2 : -Math.PI / 2
    group.add(pared)
  }
  const techo = new THREE.Mesh(new THREE.PlaneGeometry(7, 1.9), GRIS_OSCURO)
  techo.position.set(0, 3.5, 4.65)
  techo.rotation.x = Math.PI / 2
  group.add(techo)
  // El SUELO de la bodega es lo que brilla, no el fondo: la cámara mira desde
  // arriba y por un hueco de dos metros de fondo lo que se ve es el piso.
  const piso = new THREE.Mesh(new THREE.PlaneGeometry(7, 1.9), INTERIOR)
  piso.position.set(0, 1.38, 4.65)
  piso.rotation.x = -Math.PI / 2
  group.add(piso)
  const fondo = new THREE.Mesh(new THREE.PlaneGeometry(7, 2.15), INTERIOR)
  fondo.position.set(0, 2.42, 3.7)
  group.add(fondo)

  // --- rampa en dos tramos -------------------------------------------------
  // Antes era una plancha de cinco metros que, cerrada, se quedaba DE PIE
  // delante de la nave: subía hasta 6,5 m, más alta que el hueco, y era la
  // «puerta pegada» que se veía siempre. Ahora es como la de un avión de carga:
  // un tramo de 2,7 que cerrado cabe en el marco y una UÑA de 2,2 doblada
  // encima, que al bajar se despliega por encima del canto como la hoja de un
  // libro y acaba en línea con el tramo. Juntos miden lo mismo que antes.
  const HB = 1.35               // la bisagra, a la altura del piso de la bodega
  const L1 = 2.7
  const L2 = 2.2
  const LARGO = L1 + L2
  const bisagra = new THREE.Group()
  bisagra.position.set(0, HB, 5.75)
  group.add(bisagra)

  const plancha = new THREE.Mesh(new THREE.BoxGeometry(7.2, 0.22, L1), GRIS)
  plancha.position.z = L1 / 2
  plancha.castShadow = true
  plancha.receiveShadow = true
  bisagra.add(plancha)
  tapaElBrillo(plancha)
  // El codo va a ras de la cara de arriba: estirada, la uña queda enrasada con
  // el tramo, y doblada descansa encima de él.
  const codo = new THREE.Group()
  codo.position.set(0, 0.11, L1)
  bisagra.add(codo)
  const una = new THREE.Mesh(new THREE.BoxGeometry(7.2, 0.18, L2), GRIS)
  una.position.set(0, -0.09, L2 / 2)
  una.castShadow = true
  una.receiveShadow = true
  codo.add(una)
  tapaElBrillo(una)
  bisagra.add(new THREE.Mesh(mergeGeometries([-3.3, 3.3].map(rx =>
    new THREE.BoxGeometry(0.3, 0.28, L1).translate(rx, 0.16, L1 / 2))), LUZ_RAMPA))
  codo.add(new THREE.Mesh(mergeGeometries([-3.3, 3.3].map(rx =>
    new THREE.BoxGeometry(0.3, 0.24, L2).translate(rx, 0.03, L2 / 2))), LUZ_RAMPA))

  // Cerrada: de pie, tapando el hueco. Abierta: inclinada justo lo necesario
  // para que la punta toque el asfalto desde la altura de la bisagra.
  const CERRADA = -Math.PI / 2
  const ABIERTA = Math.asin(HB / LARGO)

  // k = 0 recogida, k = 1 apoyada. El tramo baja de una vez; la uña empieza a
  // desdoblarse cuando el tramo ya ha salido del marco y acaba un poco antes de
  // que toque el suelo, así entra estirada y en línea. Medido: en ningún momento
  // la punta de la uña pasa por debajo del asfalto.
  function ponerRampa (k) {
    bisagra.rotation.x = CERRADA + (ABIERTA - CERRADA) * easeInOut(k)
    const ku = Math.min(1, Math.max(0, (k - 0.3) / 0.55))
    codo.rotation.x = -Math.PI * (1 - easeInOut(ku))
  }
  ponerRampa(0)

  // Con la proa cerrada lo de dentro no se ve: ni se dibuja.
  const bodega = [piso, fondo, techo, bisagra]
  function ponerBodega (proa) {
    for (const o of bodega) o.visible = proa > 0
  }

  // Punta de la rampa medida en el mundo: ahí es donde tienen que aparecer los
  // huéspedes, así que la nave se coloca a partir de ese número y no al revés.
  const alcance = bisagra.position.z + Math.cos(ABIERTA) * LARGO
  // La nave llega de lejos y se va lejos, pero siempre alrededor de este sitio.
  let zBase = FIELD.entradaZ - alcance
  // A partir de la punta de la rampa, y recolocable: en duelo y arena la nave
  // se posa en el horizonte y hay que moverla sin reconstruirla.
  const recolocar = () => { zBase = FIELD.entradaZ - alcance; group.position.setZ(zBase); ruta = null }

  // --- por dónde cabe -------------------------------------------------------
  // La primera versión venía siempre de 26 m atrás y se iba 70 al fondo, y en
  // Nápoles y Madrid cruzaba la base alien por el medio (medido: casi un segundo
  // dentro de ella al irse); en otros mapas detrás hay un monumento de treinta
  // metros. Ahora, la primera vez que viene en cada partida, mira la rejilla con lo
  // más alto del pasillo por el que vuela (`world.alturasDelCielo(true)`, que ya
  // cuenta la base) y escoge lo más lejos que quepa: desde dónde viene (`acerca`), a qué
  // altura se para antes de bajar en vertical (`espera`), a cuál sube antes de
  // darse la vuelta (`sale`) y cuánto se aleja (`aleja`). Donde no cabe nada, baja
  // y sube recta, como hacía antes.
  let cielo = null
  let ruta = null
  function mirarRuta () {
    const R = cielo?.()
    if (!R) return { acerca: 10, espera: 5, sale: 6, aleja: 10 }
    const alto = (x, z0, z1) => {
      let h = 0
      const i0 = Math.max(0, Math.floor((-x - R.x0) / R.paso)); const i1 = Math.min(R.nx - 1, Math.floor((x - R.x0) / R.paso))
      const j0 = Math.max(0, Math.floor((z0 - R.z0) / R.paso)); const j1 = Math.min(R.nz - 1, Math.floor((z1 - R.z0) / R.paso))
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) h = Math.max(h, R.h[j * R.nx + i])
      return h
    }
    // A qué altura tiene que ir la nave en z para no tocar nada: el casco va a 2,6
    // sobre su origen (y baja un metro por detrás al levantar el morro) y la
    // góndola, delante, a 0,7. De vuelta la góndola va detrás o de lado: cuenta
    // toda la nave a su altura. Y para dar la vuelta en su sitio (`sale`), lo que
    // barren las esquinas de la góndola: ocho metros y medio a la redonda.
    const pide = z => Math.max(alto(5.5, z - 6.5, z + 5) - 1.6, alto(4, z + 2, z + 7) - 0.2)
    const pideVuelta = z => alto(6, z - 7, z + 7) - 0.2
    const techo = altura
    const r = { acerca: 0, espera: 2.2, sale: Math.min(8, Math.max(3.2, alto(8.5, zBase - 8.5, zBase + 8.5) - 0.2)), aleja: 0 }
    for (const acerca of [ACERCA, 20, 14, 9, 5]) {
      let espera = 2.2
      for (let d = 0.5; d <= Math.min(8, acerca); d += 0.5) espera = Math.max(espera, pide(zBase - d))
      if (espera > techo * 0.6) continue
      let cabe = true
      for (let d = 0.5; d <= acerca && cabe; d += 0.5) cabe = espera + (techo - espera) * (d / acerca) >= pide(zBase - d)
      if (cabe) { r.acerca = acerca; r.espera = espera; break }
    }
    for (const aleja of [ALEJA, 45, 28, 16, 8]) {
      let cabe = true
      for (let d = 1; d <= aleja && cabe; d++) cabe = r.sale + (altura + 8 - r.sale) * (d / aleja) >= pideVuelta(zBase - d)
      if (cabe) { r.aleja = aleja; break }
    }
    return r
  }
  recolocar()

  // La anchura útil de la plancha, para que el huésped sepa por dónde puede
  // bajar sin salirse.
  const ANCHO_RAMPA = 7.2

  // Cuánto sube la plancha por cada metro que se retrocede desde su punta, y
  // hasta dónde llega: los huéspedes aparecen unos metros por detrás de la punta
  // —dentro de la nave— y así la pisan y bajan por ella.
  const RAMPA = {
    desde: FIELD.spawnZ,
    largo: Math.cos(ABIERTA) * LARGO,
    alto: HB
  }

  // --- proa: dos compuertas de concha ---------------------------------------
  // Isidro, 21/12: «tienen una puerta grande que no tiene sentido aerodinámico,
  // me gusta, pero no que siempre vengan con la puerta pegada». En vuelo la
  // bodega va TAPADA por un morro redondeado partido en dos por el medio, como
  // las compuertas traseras de un avión de carga (C-17, Il-76): cerrado es una
  // pieza lisa, con una costura de luz en medio. Al posarse, cada mitad gira
  // hacia fuera sobre su canto y deja ver la bodega encendida; solo entonces
  // baja la rampa. Abiertas quedan a los lados del hueco, más allá de x = 4,5,
  // por fuera de donde bajan los huéspedes (±1,5). Son de la misma piel que la
  // góndola: la primera prueba, en metal oscuro y más abombada, era un bulto
  // negro más grande que la bodega.
  const ABRE_PROA = 1.75
  const petalos = [1, -1].map(lado => {
    const eje = new THREE.Group()
    eje.position.set(lado * A_PROA, Y_PROA, Z_PROA)
    group.add(eje)
    const concha = new THREE.Mesh(petalo(A_PROA, B_PROA, C_PROA, lado), PIEL)
    concha.castShadow = true
    eje.add(concha)
    tapaElBrillo(concha)
    // La costura: un cordón de luz por el canto de dentro. Cerrada la proa, los
    // dos cordones van juntos y dibujan una raya en medio del morro.
    const puntos = []
    for (let j = 0; j <= 16; j++) {
      const phi = -Math.PI / 2 + Math.PI * j / 16
      const [x, y, z] = puntoProa(A_PROA, B_PROA, C_PROA, phi, 0)
      puntos.push(new THREE.Vector3(x - lado * A_PROA - lado * 0.05, y, z + 0.02))
    }
    const piezas = [new THREE.TubeGeometry(new THREE.CatmullRomCurve3(puntos), 24, 0.07, 5)]
    // Una fila de luces arriba, como las del borde del platillo.
    for (let k = 0; k < 3; k++) {
      const th = lado * (0.22 + k * 0.42)
      const [x, y, z] = puntoProa(A_PROA, B_PROA, C_PROA, 0.62, th)
      piezas.push(new THREE.BoxGeometry(0.62, 0.2, 0.12)
        .rotateY(Math.atan2(x, z) * 0.9)
        .translate(x - lado * A_PROA, y, z + 0.02))
    }
    // El tubo trae UV y normales como las cajas, pero no índices iguales: se
    // pasan todas a sin índice para poder fundirlas.
    eje.add(new THREE.Mesh(mergeGeometries(piezas.map(g => g.toNonIndexed())), LUZ_RAMPA))
    return { eje, lado }
  })
  function ponerProa (k) {
    for (const p of petalos) p.eje.rotation.y = p.lado * ABRE_PROA * easeInOut(k)
  }

  // --- toberas ---------------------------------------------------------------
  // Lo que sostiene a la nave en el aire. Sin ellas bajaba como colgada de un
  // hilo; con ellas se ve que FRENA: el chorro se alarga al echar el morro
  // arriba para parar y al posarse se queda en un rescoldo.
  const PENACHO = new THREE.MeshBasicMaterial({
    color: 0x6fe39a, vertexColors: true, transparent: true, opacity: 0.5,
    blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide
  })
  const penachoGeo = conoDegradado()
  const BOQUILLA = brillo(0x6fe39a)
  const toberas = [0, 1].map(() => {
    const g = new THREE.Group()
    const chorro = new THREE.Mesh(penachoGeo, PENACHO)
    chorro.renderOrder = 3
    g.add(chorro)
    const boca = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.7, 0.3, 14), GRIS_OSCURO)
    g.add(boca)
    const fuego = new THREE.Mesh(new THREE.CircleGeometry(0.5, 14), BOQUILLA)
    fuego.rotation.x = Math.PI / 2
    fuego.position.y = -0.16
    g.add(fuego)
    group.add(g)
    return { g, chorro }
  })
  let empuje = 0

  // --- polvo y luz en el suelo -----------------------------------------------
  // Polvo del aterrizaje: un anillo que se abre y se apaga.
  const polvo = new THREE.Mesh(
    new THREE.RingGeometry(1, 1.35, 24),
    new THREE.MeshBasicMaterial({ color: 0xe8d3a6, transparent: true, opacity: 0, depthWrite: false })
  )
  polvo.rotation.x = -Math.PI / 2
  polvo.position.y = 0.05
  group.add(polvo)
  let tPolvo = -1
  // El soplo de las toberas contra el suelo, que crece según baja. Va FUERA de
  // la nave (se cuelga de su mismo padre al primer fotograma): la nave cabecea,
  // y colgado de ella el polvo se inclinaba con el morro.
  const soplo = new THREE.Mesh(
    new THREE.PlaneGeometry(2, 2),
    new THREE.MeshBasicMaterial({
      map: texturaAro([232, 211, 166], 0.42, 0.72), transparent: true, opacity: 0, depthWrite: false
    })
  )
  soplo.rotation.x = -Math.PI / 2
  soplo.visible = false
  // La bodega alumbra el asfalto de delante al abrirse.
  const charco = new THREE.Mesh(
    new THREE.PlaneGeometry(9, 7),
    new THREE.MeshBasicMaterial({
      map: texturaAro([255, 255, 255], 0, 0), color: 0x6fe39a, transparent: true, opacity: 0,
      blending: THREE.AdditiveBlending, depthWrite: false
    })
  )
  charco.rotation.x = -Math.PI / 2
  charco.position.set(0, 0.04, 9.6)
  group.add(charco)

  // El cabeceo se lleva sobre el propio eje de la nave (guiñada, luego cabeceo):
  // al irse, ya girada hacia el fondo, «morro abajo» tiene que seguir siendo su
  // morro.
  group.rotation.order = 'YXZ'

  let estado = 'oculta'
  // Desde dónde entra en ESTA misión: trece, salvo donde la cámara va más baja y se
  // ve más cielo (Río), que desde trece aparecería de golpe en mitad de la pantalla.
  let altura = ALTURA
  // De dónde y con qué giro empieza la bajada. Normalmente desde atrás y arriba,
  // pero si la anterior sigue en pantalla se sigue desde donde esté (ver `llegar`).
  let alturaDesde = ALTURA
  let zDesde = -ACERCA
  let espera = 2.2           // a qué altura se para antes de bajar en vertical
  let giroDesde = 0
  let ladoSalida = 1
  // Por dónde van la proa y la rampa ahora mismo (0 cerradas), para poder
  // terminar de cerrarlas en el aire si la siguiente oleada pisa a esta.
  let kProa = 0
  let kRampa = 0
  let t = 0
  let despedida = false      // ya han salido todos: se irá en cuanto pueda

  function vestir (i) {
    casco.visible = false
    // Los cascos que llegaron con la nave en el aire se ponen ahora.
    if (pendientes[i]) {
      cascos[i].visible = false
      cascos[i] = pendientes[i]
      pendientes[i] = null
    }
    casco = cascos[i]
    casco.visible = true
    const luz = FLOTA[i].luz
    for (const m of [LUZ_RAMPA, INTERIOR, BOQUILLA]) { m.color.setHex(luz); m.emissive.setHex(luz) }
    PENACHO.color.setHex(luz)
    PIEL.color.setHex(FLOTA[i].casco)
    const medio = tonoDe(casco)
    if (medio) PIEL.color.lerp(medio, 0.5)
    charco.material.color.setHex(luz)
    ajustarPatas()
    desplegarPatas(1)
  }
  vestir(0)

  // Las toberas, colgadas de la panza del casco que toque (la miden las patas).
  function ponerToberas () {
    toberas.forEach((tb, i) => {
      const p = toberasEn[i]
      tb.g.position.set(p.x, p.y, p.z)
      tb.g.visible = empuje > 0.01
    })
  }

  function abrir (proa, rampa) {
    kProa = proa
    kRampa = rampa
    ponerProa(proa)
    ponerRampa(rampa)
    ponerBodega(proa)
    luces(proa)
    charco.material.opacity = 0.32 * rampa
  }

  function luces (kProa) {
    // Las luces de la bodega se encienden al abrir, con un parpadeo de tubo
    // que arranca: cerrada no se ve, y encendida en vuelo sería luz por nada.
    const parpadeo = kProa < 0.55 ? (Math.sin(t * 61) > -0.2 ? 1 : 0.25) : 1
    INTERIOR.emissiveIntensity = 0.45 * Math.min(1, kProa * 1.4) * parpadeo
  }

  return {
    group,
    recolocar,
    ponerAltura (n) { altura = n ?? ALTURA; ruta = null },
    // `f` devuelve la rejilla con lo más alto de cada sitio, o nada si aún no está.
    ponerCielo (f) { cielo = f; ruta = null },
    get ruta () { return ruta },
    // Media anchura por la que se puede bajar, con un margen para no pisar el
    // borde. La usan los huéspedes para saber cuánto pueden abrirse al salir.
    get medioAnchoRampa () { return ANCHO_RAMPA / 2 - 0.9 },

    // A qué altura está la plancha en un punto de la carretera. Cero fuera de
    // ella, así que se puede llamar siempre sin preguntar nada.
    alturaRampa (z) {
      if (estado !== 'rampa' && estado !== 'abierta') return 0
      const dentro = RAMPA.desde - z
      if (dentro <= 0 || dentro > RAMPA.largo) return 0
      return (dentro / RAMPA.largo) * RAMPA.alto
    },
    get estado () { return estado },
    get abierta () { return estado === 'abierta' },
    get nave () { return FLOTA[cascos.indexOf(casco)].nombre },

    // `n` es la oleada que viene (1 en adelante). Las oleadas normales van
    // rotando por la flota; la del jefe siempre trae la nodriza.
    llegar (n = 1, jefe = false) {
      if (estado === 'bajando' || estado === 'rampa' || estado === 'abierta') return
      ruta ??= mirarRuta()
      // Si la nave anterior todavía está en pantalla —cerrando o yéndose,
      // porque el director pisa una oleada con la siguiente— NO se la coloca de
      // golpe en el punto de partida: eso era el tirón que veía Isidro («las
      // naves a veces cuando bajan se colocan de frente de golpe»). Se sigue
      // desde donde esté, y el giro y la distancia se deshacen durante la bajada.
      const enPantalla = group.visible && estado !== 'oculta'
      // Y tampoco se le cambia el casco a la vista: sigue siendo la misma nave que
      // vuelve. Con el jefe sí, que tiene que venir en la nodriza.
      if (!enPantalla || jefe || group.position.y > 12) vestir(jefe ? FLOTA.length - 1 : (n - 1) % (FLOTA.length - 1))
      alturaDesde = enPantalla ? Math.max(0, group.position.y) : altura
      zDesde = enPantalla ? group.position.z - zBase : -ruta.acerca
      espera = zDesde > -0.5 && !enPantalla ? 2.2 : ruta.espera
      // Por el camino corto: un giro de 4 radianes es -2,28, no 4.
      giroDesde = enPantalla ? Math.atan2(Math.sin(group.rotation.y), Math.cos(group.rotation.y)) : 0
      estado = 'bajando'
      alFase?.('bajando')
      t = 0
      despedida = false
      group.visible = true
      group.position.set(group.position.x, alturaDesde, zBase + zDesde)
      group.rotation.set(0, giroDesde, 0)
      if (!enPantalla) { abrir(0, 0); desplegarPatas(0) }
    },

    // No cierra en el acto: solo anota que ya no queda nadie dentro. Las
    // primeras oleadas sueltan a sus cuatro huéspedes en cuatro segundos, y
    // cerrar ahí dejaba la compuerta abierta menos de lo que tarda en verse.
    partir () {
      if (estado === 'oculta' || estado === 'cerrando' || estado === 'subiendo') return
      despedida = true
    },

    // Corta la secuencia en seco: al reiniciar la partida no debe quedarse una
    // nave a medio bajar de la anterior.
    ocultar () {
      estado = 'oculta'
      t = 0
      despedida = false
      group.visible = false
      group.position.setZ(zBase)
      group.rotation.set(0, 0, 0)
      abrir(0, 0)
      empuje = 0
      polvo.material.opacity = 0
      tPolvo = -1
      soplo.visible = false
    },

    update (dt) {
      if (estado === 'oculta') return
      t += dt
      // El polvo del soplo cuelga del mismo padre que la nave, no de ella.
      if (soplo.parent !== group.parent && group.parent) group.parent.add(soplo)

      switch (estado) {
        case 'bajando': {
          // Tres tiempos, como baja de verdad algo que vuela:
          // 1) llega desde el fondo y desde arriba en diagonal, frenando, con el
          //    morro levantado para parar (el «flare» de un helicóptero);
          // 2) se queda un instante quieta encima de su sitio, nivelada: a dos
          //    metros o, si detrás tiene la base alien, por encima de ella;
          // 3) se posa despacio con las patas ya fuera.
          // Antes bajaba en vertical como un ascensor, ya con la puerta abierta.
          const s = Math.min(1, t / T_BAJADA)
          // Cuanto más alto se para, más rato le deja a la bajada. Altura y
          // distancia van con la misma cuenta: el camino es una recta, la que se
          // ha comprobado en `mirarRuta`.
          const F = 0.72 - Math.min(0.24, (espera - 2.2) * 0.055)
          const queda = 1 - easeOut(Math.min(1, s / F))
          if (s < F) group.position.y = espera + (alturaDesde - espera) * queda
          else group.position.y = espera * (1 - easeInOut((s - F) / (1 - F)))
          group.position.z = zBase + zDesde * queda
          if (kProa > 0 || kRampa > 0) abrir(Math.max(0, kProa - dt * 3), Math.max(0, kRampa - dt * 4))
          // Cabeceo: morro un poco abajo mientras avanza, arriba al frenar y
          // nivelada antes de tocar el suelo.
          const frena = Math.sin(Math.PI * Math.min(1, s / (F + 0.06))) ** 1.5
          // Si apenas avanza (baja recta), apenas cabecea.
          const avanza = Math.min(1, Math.abs(zDesde) / 14)
          group.rotation.x = -0.16 * frena * avanza
          // Un balanceo que se va calmando.
          const resto = Math.max(0, 1 - s)
          group.rotation.z = Math.sin(t * 3.1) * 0.045 * resto
          // Y el giro que traía de la oleada anterior se va soltando.
          group.rotation.y = giroDesde * (1 - suave(Math.min(1, s / F)))
          desplegarPatas(easeInOut(Math.min(1, Math.max(0, (s - 0.5) / 0.38))))
          // El chorro manda más al frenar y al sostenerse cerca del suelo.
          empuje = 0.55 + 0.35 * frena + 0.35 * Math.min(1, Math.max(0, (s - F + 0.1) / 0.2))
          if (t >= T_BAJADA) {
            estado = 'rampa'
            // Dos avisos en el mismo instante: el golpe de las patas y el
            // servo de la compuerta, que empieza a abrir acto seguido.
            alFase?.('posada')
            alFase?.('rampa')
            t = 0
            group.rotation.set(0, 0, 0)
            group.position.set(group.position.x, 0, zBase)
            tPolvo = 0
          }
          break
        }
        case 'rampa': {
          // Este tramo dura lo que duraba (T_RAMPA): el director de oleadas
          // avisa con `LLEGADA` de antelación y esa cuenta lo incluye.
          // Al tocar suelo la nave se hunde un palmo sobre las patas y rebota.
          group.position.y = -0.3 * Math.exp(-t * 5) * Math.sin(t * 13)
          abrir(Math.min(1, t / 0.45), Math.min(1, Math.max(0, (t - 0.15) / 0.8)))
          empuje = Math.max(0.08, 0.9 - t * 2.2)
          if (t >= T_RAMPA) {
            estado = 'abierta'; t = 0
            group.position.y = 0
            abrir(1, 1)
          }
          break
        }
        case 'abierta': {
          empuje = 0.08
          if (despedida && t >= ESPERA) { estado = 'cerrando'; t = 0 }
          break
        }
        case 'cerrando': {
          // Primero sube la rampa y, cuando ya ha pasado el marco, se cierra la
          // proa encima.
          abrir(1 - Math.min(1, Math.max(0, (t - 0.55) / 0.45)), 1 - Math.min(1, t / 0.7))
          empuje = 0.08 + 0.5 * Math.max(0, (t - 0.6) / 0.4)
          if (t >= T_RAMPA) {
            estado = 'subiendo'; alFase?.('subiendo'); t = 0
            ladoSalida = Math.random() < 0.5 ? -1 : 1
          }
          break
        }
        case 'subiendo': {
          // Despega en vertical, recoge las patas, da media vuelta mientras
          // sube y se aleja hacia el fondo acelerando con el morro abajo, hasta
          // salir por arriba del encuadre. Antes subía girando sobre sí misma
          // como una peonza.
          // Sube hasta librar lo que tenga alrededor ANTES de girar (la góndola
          // sobresale y al dar la vuelta barre por detrás) y no avanza hasta
          // estar arriba.
          const { sale, aleja } = (ruta ??= mirarRuta())
          const sube = suave(Math.min(1, t / 1.2))
          const gira = suave(Math.min(1, Math.max(0, (t - 0.65) / 1.65)))
          const vete = Math.min(1, Math.max(0, (t - 1.45) / (T_SUBIDA - 1.45)))
          const acelera = vete * vete
          group.position.y = sale * sube + (altura + 8 - sale) * acelera
          group.position.z = zBase - aleja * acelera
          group.rotation.y = Math.PI * gira * ladoSalida
          // Se inclina hacia dentro del giro y luego mete el morro para acelerar.
          group.rotation.z = 0.14 * Math.sin(Math.PI * gira) * ladoSalida
          group.rotation.x = 0.2 * Math.min(1, aleja / 28) * Math.sin(Math.PI * Math.min(1, Math.max(0, (t - 1.3) / 2.1)))
          desplegarPatas(1 - Math.min(1, Math.max(0, (t - 0.25) / 0.6)))
          empuje = Math.min(1.1, 0.58 + t * 1.7) - 0.4 * acelera
          if (t >= T_SUBIDA) {
            estado = 'oculta'; group.visible = false; soplo.visible = false
            group.rotation.set(0, 0, 0); group.position.setZ(zBase); empuje = 0
          }
          break
        }
      }

      if (casco.userData.gira) casco.userData.gira.rotation.z += dt * 0.6

      // Las toberas: largo y brillo según el empuje, con su temblor.
      ponerToberas()
      const ahora = t + performance.now() * 0.001
      toberas.forEach((tb, i) => {
        const tiembla = 1 + 0.08 * Math.sin(ahora * 38 + i * 2.1) + 0.05 * Math.sin(ahora * 23 + i)
        const ancho = 1 + 0.5 * empuje
        tb.chorro.scale.set(ancho, (0.8 + 4.4 * empuje) * tiembla, ancho)
      })
      PENACHO.opacity = Math.min(0.9, 0.2 + 0.6 * empuje)
      BOQUILLA.emissiveIntensity = 0.6 + 2.2 * empuje

      // El soplo contra el suelo: se nota a partir de ocho metros y crece al
      // acercarse.
      const alto = Math.max(0, group.position.y)
      const cerca = Math.max(0, 1 - alto / 8) * Math.min(1, empuje)
      soplo.visible = group.visible && cerca > 0.01
      if (soplo.visible) {
        soplo.position.set(group.position.x, 0.06, group.position.z + 1)
        soplo.scale.setScalar(5 + 5 * (1 - alto / 8) + 0.4 * Math.sin(ahora * 6))
        soplo.rotation.z = ahora * 0.8
        soplo.material.opacity = 0.6 * cerca
      }

      if (tPolvo >= 0) {
        tPolvo += dt
        const k = Math.min(1, tPolvo / 1.4)
        polvo.scale.setScalar(1 + k * 7)
        polvo.material.opacity = 0.5 * (1 - k)
        if (k >= 1) tPolvo = -1
      }

      // Las balizas laten desfasadas; con todas a la vez la nave parpadeaba
      // entera como un semáforo. Solo las del casco encendido.
      for (const b of balizas) {
        if (!b.parent.visible) continue
        b.material.emissiveIntensity = 1.2 + 1.6 * (0.5 + 0.5 * Math.sin(ahora * 3 + b.userData.fase))
      }
    }
  }
}
