import * as THREE from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'
import { FIELD, carrilAbierto, estrecharCampo } from './config.js'
import { texturasDelSuelo } from './systems/texturas.js'
import { bake } from './assets.js'
import { BIOMAS, FLORA, HITOS, RESTOS, baseAlien } from './biomas.js'
import { torreAlien } from './entities/torre.js'
import { cargadorGLTF } from './gltf.js'
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js'
import { apagarEmision, brilla } from './systems/resplandor.js'
import { crearRelieve } from './relieve.js'
import { ESCENARIOS } from './escenarios.js'
import { REALCES, conRealce } from './realces.js'
import { medirSitio, sitioSinModelo, componer } from './systems/navegacion.js'

export const laneX = i => (i - (FIELD.lanes - 1) / 2) * FIELD.laneWidth
export const rowZ = r => FIELD.frontRowZ - r * FIELD.rowDepth
export const fieldWidth = FIELD.lanes * FIELD.laneWidth

export function laneFromX (x) {
  const i = Math.round(x / FIELD.laneWidth + (FIELD.lanes - 1) / 2)
  // Topado a los carriles ABIERTOS: arrastrando hacia la acera de un puente,
  // el soldado se queda en el ultimo carril bueno en vez de no poder soltarse.
  return Math.min(FIELD.ultimoCarril, Math.max(FIELD.primerCarril, i))
}

export function rowFromZ (z) {
  const r = Math.round((FIELD.frontRowZ - z) / FIELD.rowDepth)
  return Math.min(FIELD.rows - 1, Math.max(0, r))
}

// Pintura y desgaste del asfalto. Todo va tumbado en el suelo y en tonos
// apagados: tiene que dar textura sin robarle contraste a las unidades, que son
// lo único que el jugador necesita leer rápido.
function paintRoad (scene, pintables) {
  const rand = (a, b) => a + Math.random() * (b - a)
  const half = fieldWidth / 2

  const flat = (color, opacity) =>
    new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false })

  const patchMat = flat(0x5f5b57, 0.15)
  const crackMat = flat(0x3a3733, 0.26)
  const skidMat = flat(0x2b2825, 0.13)
  const stainMat = flat(0x4a1310, 0.2)
  const paintMat = pintables.raya

  const put = (mesh, x, z, rotZ = 0, y = 0.06) => {
    mesh.rotation.x = -Math.PI / 2
    mesh.rotation.z = rotZ
    mesh.position.set(x, y, z)
    mesh.renderOrder = 2
    scene.add(mesh)
    return mesh
  }

  // parches de reasfaltado
  for (let i = 0; i < 16; i++) {
    // Círculos irregulares en vez de rectángulos: un parche de alquitrán no
    // tiene esquinas, y en rectángulo se leía como un papel tirado.
    put(new THREE.Mesh(new THREE.CircleGeometry(rand(0.5, 1.5), 6), patchMat),
      rand(-half, half), rand(FIELD.spawnZ - 18, FIELD.baseZ + 3), rand(0, Math.PI))
  }
  // grietas: tiras finas y quebradas
  for (let i = 0; i < 16; i++) {
    const x = rand(-half, half)
    const z = rand(FIELD.spawnZ - 18, FIELD.baseZ + 3)
    const a = rand(0, Math.PI)
    put(new THREE.Mesh(new THREE.PlaneGeometry(rand(0.04, 0.09), rand(0.9, 3.4)), crackMat), x, z, a)
    if (Math.random() < 0.6) {
      put(new THREE.Mesh(new THREE.PlaneGeometry(rand(0.03, 0.07), rand(0.5, 1.6)), crackMat),
        x + Math.cos(a) * 0.6, z + Math.sin(a) * 0.6, a + rand(0.5, 1.2))
    }
  }
  // frenazos: pares de tiras paralelas
  for (let i = 0; i < 5; i++) {
    const x = rand(-half + 1, half - 1)
    const z = rand(FIELD.spawnZ - 14, FIELD.baseZ)
    const len = rand(3, 7)
    for (const dx of [-0.7, 0.7]) {
      put(new THREE.Mesh(new THREE.PlaneGeometry(0.24, len), skidMat), x + dx, z, rand(-0.05, 0.05))
    }
  }
  // manchas de sangre seca, más cerca de la base: cuenta que aquí ya se peleó
  for (let i = 0; i < 5; i++) {
    const s = rand(0.4, 1.0)
    const stain = put(new THREE.Mesh(new THREE.CircleGeometry(s, 9), stainMat),
      rand(-half, half), rand(FIELD.baseZ - 16, FIELD.baseZ + 3), rand(0, Math.PI), 0.016)
    stain.scale.set(1, rand(0.5, 1), 1)
    for (let k = 0; k < 3; k++) {
      put(new THREE.Mesh(new THREE.CircleGeometry(rand(0.1, 0.3), 7), stainMat),
        stain.position.x + rand(-s * 1.6, s * 1.6), stain.position.z + rand(-s * 1.6, s * 1.6), 0, 0.064)
    }
  }
  // tapas de alcantarilla
  const tapaMat = flat(0x4a4742, 0.55)
  const aroMat = flat(0x6a665f, 0.5)
  for (let i = 0; i < 4; i++) {
    const x = rand(-half + 0.6, half - 0.6)
    const z = rand(FIELD.spawnZ - 14, FIELD.baseZ)
    put(new THREE.Mesh(new THREE.CircleGeometry(0.42, 14), tapaMat), x, z)
    put(new THREE.Mesh(new THREE.RingGeometry(0.3, 0.36, 14), aroMat), x, z, 0, 0.062)
  }
  // flechas de dirección descoloridas, apuntando hacia la base
  for (let i = 0; i < 3; i++) {
    const x = laneX(1 + i * 1.5)
    const z = FIELD.spawnZ - 4 - i * 11
    put(new THREE.Mesh(new THREE.PlaneGeometry(0.3, 2.2), paintMat), x, z)
    put(new THREE.Mesh(new THREE.CircleGeometry(0.55, 3), paintMat), x, z + 1.4, -Math.PI / 2)
  }
  // Lo que solo tiene sentido sobre asfalto, para poder apagarlo en un parque.
  return [patchMat, crackMat, skidMat, stainMat, tapaMat, aroMat]
}

// Decorado del borde de la carretera. Nada de esto interviene en el juego: está
// para que el campo no parezca una hoja de cálculo. Todo queda fuera de los
// carriles para no competir con las unidades.
// Lo que hay que poder reteñir al cambiar de región. Se recogen los materiales
// al construir en vez de buscarlos después recorriendo la escena: son siempre
// los mismos cuatro y así el cambio de bioma es asignar colores, no una batida.
// Agranda un monumento sin meterlo en la calzada: crece y se reubica para que su
// borde más cercano quede junto a la barandilla, a media distancia. En el móvil
// se ve solo la parte de abajo, pero se reconoce mejor que entero en miniatura.
// La caja de un monumento sin su agua (mar, río, puerto): el agua ocupa mucho
// y no es lo que hay que encuadrar ni arrimar a la barandilla.
function cajaMonumento (h, caja = new THREE.Box3()) {
  caja.makeEmpty()
  h.updateMatrixWorld(true)
  h.traverse(o => { if (o.isMesh && !o.userData.sinFoco) caja.expandByObject(o) })
  if (caja.isEmpty()) caja.setFromObject(h)
  return caja
}

function agrandar (h) {
  const lado = h.userData.lados[0]
  const caja = cajaMonumento(h)
  const tam = caja.getSize(new THREE.Vector3())
  const factor = Math.min(1.8, 70 / Math.max(tam.z, 1), 60 / Math.max(tam.x, 1))
  if (factor > 1.02) h.scale.multiplyScalar(factor)
  cajaMonumento(h, caja)
  const cerca = lado > 0 ? caja.min.x : caja.max.x
  h.position.x += lado * 11.5 - cerca
  // El centro entre z = -50 y -75: más cerca se sale por abajo de la pantalla y
  // más lejos lo tapa el marcador.
  const cz = (caja.min.z + caja.max.z) / 2
  h.position.z += Math.max(-75, Math.min(-50, cz)) - cz
}

// Apunta lo que sobresale del decorado (a más de 3,5 de alto y fuera de la
// calzada), pieza a pieza y antes de fundir: las naves que cruzan el escenario
// lo consultan para volar por encima en vez de atravesar edificios.
const _cajaAlto = new THREE.Box3()
function medirAltos (raiz, lista) {
  raiz.updateMatrixWorld(true)
  raiz.traverse(o => {
    if (!o.isMesh) return
    _cajaAlto.setFromObject(o)
    if (_cajaAlto.max.y < 3.5) return
    if (_cajaAlto.max.x > -7 && _cajaAlto.min.x < 7) return
    lista.push({ minX: _cajaAlto.min.x, maxX: _cajaAlto.max.x, minZ: _cajaAlto.min.z, maxZ: _cajaAlto.max.z, maxY: _cajaAlto.max.y })
  })
}

// `aparte` recibe la nave estrellada y su surco: no se funden con el resto
// para poder esconderlos en las misiones con monumento.
function decorate (scene, pintables, aparte = scene) {
  const std = (color, rough = 0.85, metal = 0) =>
    new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal })

  const edge = fieldWidth / 2 + 2.2
  const rand = (a, b) => a + Math.random() * (b - a)

  // Sierra del fondo: da profundidad y tapa el corte del horizonte.
  //
  // El corredor central se deja libre a propósito. La carretera se va a un punto
  // de fuga en x=0, así que cualquier cerro que caiga ahí aparece plantado en
  // mitad de la pista como una pirámide y rompe la perspectiva.
  const ridge = new THREE.Group()
  const CLEAR = 30
  for (let i = 0; i < 26; i++) {
    const side = i % 2 ? 1 : -1
    const h = rand(5, 15)
    // Cerros de muchos lados y aplastados: colinas, no pirámides.
    const hill = new THREE.Mesh(new THREE.ConeGeometry(rand(11, 22), h, rand(6, 9) | 0), pintables.cerro)
    hill.position.set(side * rand(CLEAR, 120), h / 2 - 2.5, rand(-110, -76))
    hill.rotation.y = rand(0, Math.PI)
    hill.scale.z = rand(0.7, 1.3)
    ridge.add(hill)
  }
  // Banda de mesetas lejanas cruzando todo el horizonte, incluida la zona
  // central: cierra el fondo sin meterse en la carretera.
  for (let i = 0; i < 14; i++) {
    const w = rand(24, 46)
    const h = rand(2, 3.6)
    const mesa = new THREE.Mesh(new THREE.CylinderGeometry(w * 0.42, w * 0.5, h, 7), pintables.meseta)
    mesa.position.set(rand(-150, 150), h / 2 - 1.5, rand(-138, -118))
    mesa.rotation.y = rand(-0.2, 0.2)
    ridge.add(mesa)
  }
  scene.add(ridge)

  // --- el campamento de la base ----------------------------------------------
  //
  // Detrás de la línea roja no había nada: la base que defiendes era una raya
  // pintada en el suelo. Esto le pone su campamento —tiendas, sacos terreros,
  // un camión, la antena y los bidones—, pero a los lados y por fuera del
  // corredor: en el centro taparía la fila de delante, que es donde se juega.
  // Va en tonos apagados a propósito, porque es fondo y no tablero.
  const campo = new THREE.Group()
  const lona = std(0x5c6348, 0.95)
  const lonaOscura = std(0x474d38, 0.95)
  const saco = std(0x7d7358, 0.98)
  const chapa = std(0x4a5140, 0.7, 0.25)
  const acero = std(0x6e7472, 0.55, 0.5)

  for (const side of [-1, 1]) {
    const x0 = side * (fieldWidth / 2 + 1.1)

    // Dos tiendas de campaña: un prisma tumbado de seis caras hace la lona.
    for (let i = 0; i < 2; i++) {
      const tienda = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 1.5, 3.2, 3, 1, true), i ? lonaOscura : lona)
      tienda.rotation.set(0, 0, Math.PI / 2)
      tienda.rotation.y = Math.PI / 6
      tienda.position.set(x0 + side * (0.9 + i * 1.5), 0.75, -11 - i * 7)
      tienda.scale.set(1, 1, 0.78)
      campo.add(tienda)
    }

    // Muro de sacos terreros mirando al campo: dos hileras, la de arriba a media
    // traba, como se apilan de verdad.
    for (let fila = 0; fila < 2; fila++) {
      for (let i = 0; i < 7; i++) {
        const s = new THREE.Mesh(new THREE.CapsuleGeometry(0.22, 0.42, 3, 6), saco)
        s.rotation.z = Math.PI / 2
        s.position.set(x0 + side * (fila ? 0.31 : 0), 0.22 + fila * 0.4, -5.6 - i * 0.62)
        campo.add(s)
      }
    }

    // Bidones y cajas sueltos, que es lo que hace que un campamento parezca
    // usado y no una maqueta.
    for (let i = 0; i < 3; i++) {
      const caja = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.5, 0.7), chapa)
      caja.position.set(x0 + side * rand(0.4, 2.6), 0.25, rand(-20, -4))
      caja.rotation.y = rand(0, Math.PI)
      campo.add(caja)
    }
  }

  // El camión de intendencia, a un lado, y la antena de mando al otro.
  const camion = new THREE.Group()
  const caja = new THREE.Mesh(new THREE.BoxGeometry(2.1, 1.5, 4.4), lonaOscura)
  caja.position.y = 1.35
  camion.add(caja)
  const cabina = new THREE.Mesh(new THREE.BoxGeometry(2, 1.25, 1.7), chapa)
  cabina.position.set(0, 1.2, 2.9)
  camion.add(cabina)
  for (const [x, z] of [[-1, 2.6], [1, 2.6], [-1, -0.6], [1, -0.6], [-1, -1.9], [1, -1.9]]) {
    const rueda = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.55, 0.36, 10), std(0x22262a, 0.95))
    rueda.rotation.z = Math.PI / 2
    rueda.position.set(x * 1.05, 0.55, z)
    camion.add(rueda)
  }
  camion.position.set(-(fieldWidth / 2 + 1.7), 0, -17)
  camion.rotation.y = 0.12
  campo.add(camion)

  const antena = new THREE.Group()
  const mastil = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.1, 5.4, 6), acero)
  mastil.position.y = 2.7
  antena.add(mastil)
  const plato = new THREE.Mesh(new THREE.SphereGeometry(0.85, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2.4), chapa)
  plato.position.set(0, 4.6, 0.3)
  plato.rotation.x = -1.15
  antena.add(plato)
  for (let i = 0; i < 3; i++) {
    const viento = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 4.6, 4), acero)
    const a = i * Math.PI * 2 / 3
    viento.position.set(Math.cos(a) * 0.9, 2.2, Math.sin(a) * 0.9)
    viento.rotation.set(Math.sin(a) * 0.38, 0, -Math.cos(a) * 0.38)
    antena.add(viento)
  }
  antena.position.set(fieldWidth / 2 + 1.6, 0, -20)
  campo.add(antena)

  campo.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true } })
  scene.add(campo)

  // Cápsula alienígena estrellada, clavada de canto en la arena con el surco
  // que dejó al arar el suelo. Es el origen de todo: conviene que se vea.
  const wreckShip = new THREE.Group()
  const hull = new THREE.Mesh(new THREE.LatheGeometry([
    [0.001, -1.1], [2.4, -0.7], [5.2, 0], [2.8, 0.85], [0.001, 1.2]
  ].map(([x, y]) => new THREE.Vector2(x, y)), 16), std(0x5a6674, 0.42, 0.5))
  wreckShip.add(hull)
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1.7, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2),
    new THREE.MeshStandardMaterial({ color: 0x7dff9e, emissive: 0x2f7a45, emissiveIntensity: 1.2, roughness: 0.3 }))
  dome.position.y = 0.9
  wreckShip.add(dome)
  for (let i = 0; i < 5; i++) {                                  // grietas encendidas
    const a = rand(0, Math.PI * 2)
    const crack = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.1, rand(1.4, 3)),
      new THREE.MeshStandardMaterial({ color: 0x9dff6e, emissive: 0x9dff6e, emissiveIntensity: 2, roughness: 0.4 }))
    crack.position.set(Math.cos(a) * 3.4, rand(-0.3, 0.5), Math.sin(a) * 3.4)
    crack.rotation.y = a + rand(-0.6, 0.6)
    wreckShip.add(crack)
  }
  const shipSide = Math.random() < 0.5 ? -1 : 1
  // En vertical la pantalla es estrecha: más allá de x≈16 se sale del encuadre.
  wreckShip.position.set(shipSide * rand(12, 16), 1.6, rand(FIELD.spawnZ - 4, FIELD.spawnZ + 12))
  wreckShip.rotation.set(0.85, rand(0, 3), 0.4)
  wreckShip.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true } })
  // Con nombre, para que `vestir` la quite donde estorba a un monumento.
  aparte.add(wreckShip)

  // Surco de tierra levantada por detrás del impacto.
  for (let i = 0; i < 9; i++) {
    const t = i / 9
    const mound = new THREE.Mesh(new THREE.DodecahedronGeometry(rand(0.5, 1.5) * (1 - t * 0.5), 0), pintables.piedra)
    mound.position.set(
      wreckShip.position.x + Math.sign(shipSide) * (5 + i * 3.2),
      0.2,
      wreckShip.position.z - 8 - i * 3.4
    )
    mound.rotation.set(rand(0, 3), rand(0, 3), rand(0, 3))
    mound.castShadow = true
    aparte.add(mound)
  }

  // Matojos secos y piedras a los lados.
  const bushMat = pintables.matojo
  const rockMat = pintables.piedra
  for (let i = 0; i < 46; i++) {
    const side = Math.random() < 0.5 ? -1 : 1
    const z = rand(FIELD.spawnZ - 22, FIELD.baseZ + 6)
    if (Math.random() < 0.55) {
      const bush = new THREE.Mesh(new THREE.IcosahedronGeometry(rand(0.3, 0.75), 0), bushMat)
      bush.position.set(side * rand(edge, edge + 16), 0.2, z)
      bush.scale.y = 0.6
      bush.castShadow = true
      scene.add(bush)
    } else {
      const rock = new THREE.Mesh(new THREE.DodecahedronGeometry(rand(0.35, 1.1), 0), rockMat)
      rock.position.set(side * rand(edge, edge + 20), 0.1, z)
      rock.rotation.set(rand(0, 3), rand(0, 3), rand(0, 3))
      rock.castShadow = true
      scene.add(rock)
    }
  }

  // Chatarra: coches reventados y bidones. Cuentan de dónde vienen los zombis.
  const wreckBody = std(0x8c4b3d, 0.7, 0.25)
  const wreckDark = std(0x40342e, 0.8)
  for (let i = 0; i < 5; i++) {
    const side = i % 2 ? 1 : -1
    const car = new THREE.Group()
    const chassis = new THREE.Mesh(new THREE.BoxGeometry(2.1, 0.75, 4.2), wreckBody)
    chassis.position.y = 0.62
    car.add(chassis)
    const cabin = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.62, 1.9), wreckDark)
    cabin.position.set(0, 1.24, 0.2)
    car.add(cabin)
    const wheelGeo = new THREE.CylinderGeometry(0.36, 0.36, 0.28, 10)
    for (const [x, z] of [[-1, -1.4], [1, -1.4], [-1, 1.4], [1, 1.4]]) {
      const w = new THREE.Mesh(wheelGeo, wreckDark)
      w.position.set(x, 0.34, z)
      w.rotation.z = Math.PI / 2
      car.add(w)
    }
    car.position.set(side * rand(edge + 1.5, edge + 5), 0, rand(FIELD.spawnZ - 18, FIELD.baseZ - 4))
    car.rotation.y = rand(-0.9, 0.9)
    car.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true } })
    scene.add(car)
  }

  const barrelGeo = new THREE.CylinderGeometry(0.4, 0.4, 1.05, 12)
  const barrelMats = [std(0xc4622f, 0.6, 0.3), std(0x4f7a4a, 0.6, 0.3), std(0xb0a437, 0.6, 0.3)]
  for (let i = 0; i < 14; i++) {
    const side = Math.random() < 0.5 ? -1 : 1
    const barrel = new THREE.Mesh(barrelGeo, barrelMats[i % barrelMats.length])
    const lying = Math.random() < 0.35
    barrel.position.set(side * rand(edge, edge + 9), lying ? 0.4 : 0.53, rand(FIELD.spawnZ - 20, FIELD.baseZ + 4))
    if (lying) { barrel.rotation.z = Math.PI / 2; barrel.rotation.y = rand(0, 3) }
    barrel.castShadow = true
    barrel.receiveShadow = true
    scene.add(barrel)
  }

  // Conos, neumáticos y una señal: chatarra pequeña que llena el arcén.
  const coneMat = std(0xd8622a, 0.7)
  const coneBase = std(0x2c2c2e, 0.9)
  for (let i = 0; i < 5; i++) {
    const side = Math.random() < 0.5 ? -1 : 1
    const x = side * rand(fieldWidth / 2 + 0.9, fieldWidth / 2 + 2.6)
    const z = rand(FIELD.spawnZ - 16, FIELD.baseZ + 2)
    const cone = new THREE.Group()
    const body = new THREE.Mesh(new THREE.ConeGeometry(0.24, 0.62, 10), coneMat)
    body.position.y = 0.34
    cone.add(body)
    const base = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.06, 0.5), coneBase)
    base.position.y = 0.03
    cone.add(base)
    cone.position.set(x, 0, z)
    if (Math.random() < 0.4) { cone.rotation.z = rand(1.2, 1.8); cone.position.y = 0.24 }
    cone.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true } })
    scene.add(cone)
  }

  const tyreMat = std(0x22201f, 0.95)
  for (let i = 0; i < 9; i++) {
    const side = Math.random() < 0.5 ? -1 : 1
    const tyre = new THREE.Mesh(new THREE.TorusGeometry(0.34, 0.13, 8, 14), tyreMat)
    tyre.rotation.x = -Math.PI / 2
    tyre.position.set(side * rand(fieldWidth / 2 + 1, fieldWidth / 2 + 8), 0.13, rand(FIELD.spawnZ - 18, FIELD.baseZ + 3))
    tyre.castShadow = true
    scene.add(tyre)
  }

  // Materiales de la señal compartidos por las tres: así se pueden apagar de una
  // vez en los mapas sin carretera.
  const signPostMat = std(0x8d8f92, 0.5, 0.4)
  const signBoardMat = std(0xb9ac7e, 0.8)
  const signStripeMat = std(0x6d2a22, 0.8)
  for (let i = 0; i < 3; i++) {
    const side = i % 2 ? 1 : -1
    const sign = new THREE.Group()
    const post = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 2.4, 8), signPostMat)
    post.position.y = 1.2
    sign.add(post)
    const board = new THREE.Mesh(new THREE.BoxGeometry(1.15, 0.8, 0.06), signBoardMat)
    board.position.y = 2.1
    sign.add(board)
    const stripe = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.14, 0.03), signStripeMat)
    stripe.position.set(0, 2.1, -0.05)
    sign.add(stripe)
    sign.position.set(side * (fieldWidth / 2 + 2.1), 0, FIELD.baseZ - 9 - i * 13)
    sign.rotation.y = side * 0.25 + rand(-0.15, 0.15)
    sign.traverse(o => { if (o.isMesh) o.castShadow = true })
    scene.add(sign)
  }

  // Postes de luz caídos y en pie: dan altura al horizonte.
  const poleMat = std(0x6d6963, 0.7, 0.3)
  // Mobiliario de carretera, para que `vestir` lo apague donde no hay carretera:
  // conos, neumáticos y señales en una playa o en una plaza no pintan nada. Las
  // farolas van aparte porque en adoquín y losas sí tienen sentido.
  pintables.mobiliarioVia = [coneMat, coneBase, tyreMat, signPostMat, signBoardMat, signStripeMat]
  pintables.farolas = [poleMat]
  for (let i = 0; i < 8; i++) {
    const side = i % 2 ? 1 : -1
    const pole = new THREE.Group()
    const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.15, 6.4, 8), poleMat)
    mast.position.y = 3.2
    pole.add(mast)
    // El brazo terminaba en el aire, sin farola: no era un adorno flojo, era un
    // objeto sin acabar. Y es el más alto del escenario, así que se ve.
    const arm = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.14, 0.14), poleMat)
    arm.position.set(-side * 1.2, 6.3, 0)
    pole.add(arm)
    const head = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.14, 0.26), poleMat)
    head.position.set(-side * 2.2, 6.24, 0)
    head.rotation.z = -side * 0.12
    if (Math.random() < 0.34) head.rotation.x = rand(0.5, 1.1)   // alguna descolgada
    pole.add(head)
    // Repartidas donde de verdad entran en cuadro: con el reparto anterior tres
    // de las ocho caían detrás de la cámara.
    pole.position.set(side * (edge + 2.4), 0, FIELD.baseZ - 26 - i * 8)
    // Los derribados caen SIEMPRE hacia fuera: si caen hacia dentro cruzan los
    // carriles y estorban la lectura del campo.
    if (Math.random() < 0.3) pole.rotation.z = -side * 1.2
    pole.traverse(o => { if (o.isMesh) o.castShadow = true })
    scene.add(pole)
  }
}

export function createWorld (canvas) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' })
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFSoftShadowMap
  renderer.outputColorSpace = THREE.SRGBColorSpace
  // Neutral levanta los medios más que ACES y no lava los colores de identidad,
  // que es lo único que manda aquí: el jugador tiene que distinguir siete tipos.
  renderer.toneMapping = THREE.NeutralToneMapping
  renderer.toneMappingExposure = 1.05

  const scene = new THREE.Scene()
  scene.background = new THREE.Color(0x7cb6e0)
  scene.fog = new THREE.Fog(0xc2d6dd, 62, 152)

  // --- el cielo --------------------------------------------------------------
  //
  // Antes era un color liso, y el horizonte se leía como una raya: la niebla
  // acababa en un tono y el cielo empezaba en otro. Ahora es una cúpula con
  // degradado, del color de la niebla abajo al del cielo arriba, así que la
  // tierra se funde con el aire como pasa de verdad y el cielo gana hondura.
  //
  // Va sin niebla (la cúpula ES el fondo) y sigue a la cámara: si se quedara
  // quieta, en el vuelo de presentación se le vería el borde.
  const cielos = {
    cenit: { value: new THREE.Color(0x4f8fc8) },
    horizonte: { value: new THREE.Color(0xc2d6dd) }
  }
  const cupula = new THREE.Mesh(
    new THREE.SphereGeometry(185, 24, 12),
    new THREE.ShaderMaterial({
      uniforms: cielos,
      side: THREE.BackSide,
      depthWrite: false,
      fog: false,
      vertexShader: `
        varying vec3 vDir;
        void main () {
          vDir = normalize(position);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }`,
      fragmentShader: `
        uniform vec3 cenit;
        uniform vec3 horizonte;
        varying vec3 vDir;
        void main () {
          // Casi todo el cambio ocurre cerca del horizonte, que es lo que se ve
          // desde la cámara del juego: arriba del todo casi no se mira.
          float h = pow(clamp(vDir.y + 0.02, 0.0, 1.0), 0.5);
          gl_FragColor = vec4(mix(horizonte, cenit, h), 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`
    })
  )
  cupula.renderOrder = -10
  cupula.frustumCulled = false
  cupula.onBeforeRender = (r, s, cam) => { cupula.position.copy(cam.position) }
  scene.add(cupula)

  // --- la ciudad al fondo ------------------------------------------------------
  //
  // Una fila de edificios en el horizonte, detrás de los cerros, casi comida por
  // la niebla. No se ve ningún detalle y no hace falta: basta el perfil para que
  // se sepa que ahí detrás hay una ciudad que estás defendiendo, que es la
  // profundidad que le faltaba al fondo. Solo sale en las regiones con ciudad;
  // en la taiga o en el desierto un perfil de rascacielos no pinta nada.
  const perfil = new THREE.Group()
  const matPerfil = new THREE.MeshLambertMaterial({ color: 0x7d8a92 })
  const geoBloque = new THREE.BoxGeometry(1, 1, 1)
  // Las cuarenta y seis torres van en UNA malla. Eran cuarenta y seis llamadas
  // de dibujado para quinientos triángulos: lo que ahoga a un móvil no son los
  // triángulos, son las llamadas, y esto es un perfil quieto en el horizonte
  // que no se toca nunca.
  const trozos = []
  const meterBloque = (sx, sy, sz, x, y, z) => {
    const g = geoBloque.clone()
    g.scale(sx, sy, sz)
    g.translate(x, y, z)
    trozos.push(g)
  }
  for (let i = 0; i < 46; i++) {
    const ancho = 3 + Math.random() * 6
    // Más altos hacia el centro, como el centro de una ciudad de verdad.
    const x = (Math.random() - 0.5) * 150
    const alto = (6 + Math.random() * 12) * (1.25 - Math.min(1, Math.abs(x) / 75) * 0.6)
    const z = -104 - Math.random() * 12
    meterBloque(ancho, alto, 4 + Math.random() * 4, x, alto / 2 - 1, z)
    // Alguna antena en lo alto de los más altos: rompe la fila de cajas.
    if (alto > 16 && Math.random() < 0.5) {
      const altoAntena = 4 + Math.random() * 3
      meterBloque(0.3, altoAntena, 0.3, x, alto - 1 + altoAntena / 2, z)
    }
  }
  perfil.add(new THREE.Mesh(mergeGeometries(trozos, false), matPerfil))
  perfil.visible = false
  scene.add(perfil)
  const CON_CIUDAD = new Set(['ciudad', 'costa', 'mediterraneo', 'egeo', 'parque', 'caribe', 'monzon'])

  // El plano cercano NO es 0,1. La precisión del búfer de profundidad es
  // (z² / cercano) / 2^bits, así que con 0,1 a cien unidades solo se distinguen
  // 0,006 de separación: el suelo del lugar (0,005 sobre la calzada) y las rayas
  // de carril parpadeaban en blanco al mover la cámara — lo que Isidro llamaba
  // «flashes blancos entre las texturas». Con 0,6 baja a 0,001 y a z = -150
  // (donde estaba peor) de 0,018 a 0,003. Nada se acerca tanto a la cámara:
  // hasta en el vuelo que roza el techo del estadio hay metros de sobra.
  const camera = new THREE.PerspectiveCamera(48, 1, 0.6, 200)
  const camTarget = new THREE.Vector3(0, 0, -9)

  // Sol de mediodía: sombras marcadas y limpias, como en la referencia.
  const sun = new THREE.DirectionalLight(0xfff2d8, 2.6)
  sun.position.set(-11, 36, 13)
  sun.castShadow = true
  // Caja de sombra apretada al campo real: cinco carriles de 2,4 dan un borde
  // exterior en x=±6, así que ±22 estaba desperdiciando la mitad del mapa. En
  // profundidad se queda en -46 porque los huéspedes aparecen en -44: con menos,
  // su sombra aparecería de golpe unos metros después de salir, y eso se ve.
  sun.shadow.mapSize.set(2048, 2048)
  sun.shadow.camera.left = -16
  sun.shadow.camera.right = 16
  sun.shadow.camera.top = 10
  sun.shadow.camera.bottom = -46
  sun.shadow.camera.near = 16
  sun.shadow.camera.far = 80
  // normalBias, no solo bias: todo cuerpo del juego son cápsulas y esferas, y
  // sobre superficie curva un sesgo negativo a secas despega la sombra del pie.
  sun.shadow.bias = -0.0001
  sun.shadow.normalBias = 0.022
  scene.add(sun, sun.target)
  sun.target.position.copy(camTarget)

  const cielo = new THREE.HemisphereLight(0xbcdcff, 0xd6a86f, 0.6)
  scene.add(cielo)

  // Contraluz desde el fondo del carril. El sol está en z=+13 y la cámara en
  // z=+14.6: la misma banda, así que la única cara que vemos estaba iluminada
  // de plano y casco, hombros y mochila se fundían en una mancha del color del
  // uniforme. Un filo frío desde atrás dibuja el contorno, que es justo lo que
  // hay que leer. Sin sombras: cuesta por fragmento, cero mallas.
  const rim = new THREE.DirectionalLight(0xcfe4ff, 0.7)
  rim.position.set(9, 13, -34)
  scene.add(rim, rim.target)
  rim.target.position.copy(camTarget)

  // Entorno de iluminación. Un metal sin nada que reflejar se ve gris muerto:
  // esto le da algo que reflejar y es lo que hace que las monedas brillen como
  // monedas y las armas parezcan acero en vez de plástico oscuro.
  const pmrem = new THREE.PMREMGenerator(renderer)
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture
  scene.environmentIntensity = 0.32
  pmrem.dispose()

  // --- suelo -----------------------------------------------------------------
  // Grano, veta y relieve dibujados por código al arrancar. El suelo ocupa la
  // mitad de la pantalla: mientras fue un plano de color liso, ninguna otra
  // mejora visual iba a notarse por encima de eso.
  const piel = texturasDelSuelo()

  // El arenal llega mucho más lejos que la niebla. Con 220 su borde caía a 172
  // de la cámara y aún se leía como un escalón contra el cielo.
  // El arenal ya no es un solo cuadro liso: lleva una rejilla con el paso
  // GRADUADO —fina donde se juega y basta hacia el fondo— para poder moldearle
  // el relieve. Uniforme no valía: para que se lea un montículo de 10 de radio
  // hace falta un paso de 3, y a paso 3 en 480 × 480 salen 51.000 triángulos
  // para dibujar arena que además está detrás de la niebla. Graduada son 11.000
  // y el detalle se concentra donde se mira.
  function ejeGraduado (min, max, finoMin, finoMax, paso, factor) {
    const c = []
    for (let v = finoMin; v <= finoMax + 1e-6; v += paso) c.push(v)
    let p = paso; let v = finoMin
    while (v > min) { p *= factor; v = Math.max(v - p, min); c.unshift(v) }
    p = paso; v = finoMax
    while (v < max) { p *= factor; v = Math.min(v + p, max); c.push(v) }
    return c
  }
  const ejeX = ejeGraduado(-240, 240, -60, 60, 3, 1.35)
  const ejeZ = ejeGraduado(-380, 100, -210, 40, 3, 1.35)
  const geoArenal = (() => {
    const g = new THREE.BufferGeometry()
    const pos = []; const uv = []; const idx = []
    for (const z of ejeZ) {
      for (const x of ejeX) {
        pos.push(x, 0, z)
        // Las mismas coordenadas de textura que tenía el plano de antes, para
        // que la repetición de 24 siga cayendo cada 20 unidades.
        uv.push((x + 240) / 480, (z + 380) / 480)
      }
    }
    const ancho = ejeX.length
    for (let j = 0; j < ejeZ.length - 1; j++) {
      for (let i = 0; i < ancho - 1; i++) {
        const a = j * ancho + i
        idx.push(a, a + ancho, a + 1, a + 1, a + ancho, a + ancho + 1)
      }
    }
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3))
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2))
    g.setIndex(idx)
    g.computeVertexNormals()
    return g
  })()

  const sand = new THREE.Mesh(
    geoArenal,
    new THREE.MeshStandardMaterial({
      color: 0xf0cd8b, roughness: 0.95,
      map: piel.arena.map,
      normalMap: piel.arena.normalMap,
      normalScale: new THREE.Vector2(0.8, 0.8)
    })
  )
  // Una repetición cada 20 unidades. A 120 el grano y las ondas de viento
  // caían por debajo del píxel y el arenal volvía a ser un amarillo liso: no
  // sirve de nada un relieve que no se puede ver.
  piel.arena.map.repeat.set(24, 24)
  piel.arena.normalMap.repeat.set(24, 24)
  // La rejilla ya viene tumbada y en coordenadas del mundo: ni giro ni traslado.
  sand.receiveShadow = true
  scene.add(sand)

  // El relieve del tramo que se esté jugando. Lo monta `poblar`, que es quien
  // sabe qué lados ocupa el monumento; mientras no haya ninguno, todo plano.
  let relieve = null
  const alturaSuelo = (x, z) => (relieve ? relieve.alto(x, z) : 0)

  // Moldear el arenal: subir cada vértice a su altura y rehacer las normales,
  // que sin eso el terreno sube y baja pero la luz lo sigue tratando como un
  // plano y no se ve ni una loma.
  function moldearArenal () {
    const pos = sand.geometry.attributes.position
    for (let i = 0; i < pos.count; i++) {
      pos.setY(i, alturaSuelo(pos.getX(i), pos.getZ(i)))
    }
    pos.needsUpdate = true
    sand.geometry.computeVertexNormals()
    sand.geometry.computeBoundingSphere()
  }

  // La carretera no debe acabarse a la vista. La niebla cierra del todo a 152
  // de la cámara, que está en z≈22: cualquier borde por delante de z≈-129 se ve
  // como un corte. Con 260 el final cae en z=-250 y para entonces ya es niebla.
  const roadLength = 260
  const road = new THREE.Mesh(
    new THREE.PlaneGeometry(fieldWidth + 1.6, roadLength),
    new THREE.MeshStandardMaterial({
      color: 0x83807a, roughness: 0.9,
      map: piel.asfalto.map,
      normalMap: piel.asfalto.normalMap,
      normalScale: new THREE.Vector2(1.1, 1.1)
    })
  )
  // La repetición sigue la forma de la calzada: cuadrada, no estirada. Con un
  // solo número el árido salía como churros a lo largo de la carretera.
  piel.asfalto.map.repeat.set(7, roadLength / (fieldWidth + 1.6) * 7)
  piel.asfalto.normalMap.repeat.set(7, roadLength / (fieldWidth + 1.6) * 7)
  road.rotation.x = -Math.PI / 2
  road.position.set(0, 0.01, FIELD.baseZ - roadLength / 2 + 6)
  // La lámina con los detalles de la región (piedras, charcos, hojas, hielo…),
  // un pelo por encima del campo. Sin escribir en el buffer de profundidad: lo
  // que se coloque encima —soldados, cascotes, charcos de icor— la tapa igual.
  const detalleSuelo = new THREE.Mesh(
    road.geometry,
    new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, opacity: 0.85 })
  )
  detalleSuelo.rotation.x = -Math.PI / 2
  detalleSuelo.position.set(0, 0.06, road.position.z)
  detalleSuelo.renderOrder = 1
  detalleSuelo.visible = false
  scene.add(detalleSuelo)
  road.receiveShadow = true
  scene.add(road)

  // Césped para las misiones de parque. Siega en damero de cuadros de unas 3,4
  // unidades: no coinciden con los carriles de 2,4, así que no los delatan.
  const cesped = (() => {
    const c = document.createElement('canvas')
    c.width = c.height = 256
    const x = c.getContext('2d')
    for (let i = 0; i < 2; i++) {
      for (let j = 0; j < 2; j++) {
        x.fillStyle = (i + j) % 2 ? '#c9d9b0' : '#b3c796'
        x.fillRect(i * 128, j * 128, 128, 128)
      }
    }
    // La hierba: miles de trazos cortos de verdes distintos.
    for (let k = 0; k < 9000; k++) {
      const v = 150 + Math.random() * 90
      x.fillStyle = `rgba(${(v * 0.55) | 0},${v | 0},${(v * 0.45) | 0},0.35)`
      x.fillRect(Math.random() * 256, Math.random() * 256, 1, 2 + Math.random() * 3)
    }
    const t = new THREE.CanvasTexture(c)
    t.wrapS = t.wrapT = THREE.RepeatWrapping
    t.colorSpace = THREE.SRGBColorSpace
    t.anisotropy = 4
    return t
  })()
  cesped.repeat.set(2, 38)
  const pielCarretera = { map: road.material.map, normalMap: road.material.normalMap }
  const pielArena = { map: sand.material.map, normalMap: sand.material.normalMap }

  // --- suelos y terrenos -----------------------------------------------------------
  // Antes todo era asfalto rodeado de arena, y todos los sitios parecían el mismo
  // desierto. Ahora hay dos cosas distintas:
  //   - el TERRENO de alrededor, que es de la región (`terreno` en el bioma):
  //     hierba, tierra, nieve, roca volcánica, losas de ciudad o arena;
  //   - el SUELO que se pisa, que es de la misión (`suelo` en la campaña):
  //     carretera, parque, adoquín, losas, arena, playa, tierra o nieve.
  // Las texturas se pintan en lienzo la primera vez que hacen falta. Van en tonos
  // claros para que el color del bioma, o el `tonoSuelo` de la misión, las tiña.
  const texturasSuelo = new Map()
  const lienzo = (clave, pintar, rx, ry) => {
    if (texturasSuelo.has(clave)) return texturasSuelo.get(clave)
    const c = document.createElement('canvas')
    c.width = c.height = 256
    pintar(c.getContext('2d'), 256)
    const t = new THREE.CanvasTexture(c)
    t.wrapS = t.wrapT = THREE.RepeatWrapping
    t.colorSpace = THREE.SRGBColorSpace
    t.anisotropy = 4
    t.repeat.set(rx, ry)
    texturasSuelo.set(clave, t)
    return t
  }
  // La textura de los detalles de región: fondo transparente y encima lo que
  // pida el bioma. Va en su propia lámina sobre el campo (`detalleSuelo`), así
  // que sirve igual sobre asfalto, adoquín, nieve o arena.
  const LADO_DETALLE = 7
  function texturaDetalle (clave, extra) {
    return lienzo(`detalle:${clave}`, (x, n) => {
      for (const [tipo, color, cuantas] of extra) EXTRAS[tipo]?.(x, n, color, cuantas)
    }, (fieldWidth + 1.6) / LADO_DETALLE, roadLength / LADO_DETALLE)
  }
  const mancha = (x, n, color, cuantas, rMin, rMax) => {
    for (let k = 0; k < cuantas; k++) {
      x.fillStyle = color(Math.random())
      x.beginPath()
      x.arc(Math.random() * n, Math.random() * n, rMin + Math.random() * (rMax - rMin), 0, Math.PI * 2)
      x.fill()
    }
  }
  // --- lo que hace distinto el suelo de cada país ---------------------------
  //
  // La baldosa base dice de qué es el suelo (tierra, losas, nieve…); esto dice
  // DÓNDE está. Se pinta encima de la misma baldosa, así que dos misiones con la
  // misma tierra no se parecen: la de Egipto tiene arena amontonada y piedras,
  // la de la India charcos, y la de Vladivostok hielo y pisadas. Cada bioma pide
  // los suyos en `sueloExtra`.
  const rgba = (c, a) => `rgba(${(c >> 16) & 255},${(c >> 8) & 255},${c & 255},${a})`
  const EXTRAS = {
    // Grietas ramificadas, como las del barro seco o el asfalto viejo.
    grietas (x, n, color, cuantas) {
      x.lineCap = 'round'
      for (let k = 0; k < cuantas; k++) {
        let px = Math.random() * n
        let py = Math.random() * n
        let ang = Math.random() * Math.PI * 2
        x.strokeStyle = rgba(color, 0.18 + Math.random() * 0.22)
        x.lineWidth = 0.7 + Math.random()
        x.beginPath()
        x.moveTo(px, py)
        const tramos = 3 + Math.floor(Math.random() * 4)
        for (let i = 0; i < tramos; i++) {
          ang += (Math.random() - 0.5) * 1.1
          px += Math.cos(ang) * (4 + Math.random() * 9)
          py += Math.sin(ang) * (4 + Math.random() * 9)
          x.lineTo(px, py)
        }
        x.stroke()
      }
    },
    // Charcos: mancha oscura con un reflejo claro arriba.
    charcos (x, n, color, cuantas) {
      for (let k = 0; k < cuantas; k++) {
        const cx = Math.random() * n
        const cy = Math.random() * n
        const r = 5 + Math.random() * 13
        x.fillStyle = rgba(color, 0.3)
        x.beginPath()
        x.ellipse(cx, cy, r, r * (0.5 + Math.random() * 0.3), Math.random() * 3, 0, Math.PI * 2)
        x.fill()
        x.fillStyle = 'rgba(255,255,255,0.14)'
        x.beginPath()
        x.ellipse(cx - r * 0.2, cy - r * 0.25, r * 0.45, r * 0.16, 0.3, 0, Math.PI * 2)
        x.fill()
      }
    },
    // Hojarasca: hojitas sueltas, cada una girada a su aire.
    hojas (x, n, color, cuantas) {
      for (let k = 0; k < cuantas; k++) {
        x.save()
        x.translate(Math.random() * n, Math.random() * n)
        x.rotate(Math.random() * Math.PI)
        x.fillStyle = rgba(color, 0.3 + Math.random() * 0.4)
        x.beginPath()
        x.ellipse(0, 0, 2.5 + Math.random() * 3.5, 1 + Math.random() * 1.4, 0, 0, Math.PI * 2)
        x.fill()
        x.restore()
      }
    },
    // Placas de hielo: claras, con el borde marcado.
    hielo (x, n, color, cuantas) {
      for (let k = 0; k < cuantas; k++) {
        const cx = Math.random() * n
        const cy = Math.random() * n
        const r = 8 + Math.random() * 18
        x.beginPath()
        for (let i = 0; i < 7; i++) {
          const a = (i / 7) * Math.PI * 2
          const rr = r * (0.7 + Math.random() * 0.5)
          x.lineTo(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr * 0.7)
        }
        x.closePath()
        x.fillStyle = rgba(color, 0.22)
        x.fill()
        x.strokeStyle = 'rgba(255,255,255,0.35)'
        x.lineWidth = 1
        x.stroke()
      }
    },
    // Ceniza y carbonilla: motas finas y algún manchón apagado.
    ceniza (x, n, color, cuantas) {
      mancha(x, n, a => rgba(color, a * 0.16), Math.round(cuantas / 6), 8, 26)
      for (let k = 0; k < cuantas; k++) {
        x.fillStyle = rgba(color, 0.25 + Math.random() * 0.45)
        x.fillRect(Math.random() * n, Math.random() * n, 1, 1 + Math.random())
      }
    },
    // Piedras sueltas, con su sombrita para que se despeguen del suelo.
    piedras (x, n, color, cuantas) {
      for (let k = 0; k < cuantas; k++) {
        const cx = Math.random() * n
        const cy = Math.random() * n
        const r = 1.2 + Math.random() * 2.6
        x.fillStyle = 'rgba(0,0,0,0.16)'
        x.beginPath()
        x.ellipse(cx + 0.8, cy + 0.8, r, r * 0.8, 0, 0, Math.PI * 2)
        x.fill()
        x.fillStyle = rgba(color, 0.55 + Math.random() * 0.35)
        x.beginPath()
        x.ellipse(cx, cy, r, r * 0.8, Math.random() * 3, 0, Math.PI * 2)
        x.fill()
      }
    },
    // Musgo en las juntas y en los rincones húmedos.
    musgo (x, n, color, cuantas) {
      for (let k = 0; k < cuantas; k++) {
        const cx = Math.random() * n
        const cy = Math.random() * n
        x.fillStyle = rgba(color, 0.1 + Math.random() * 0.2)
        x.beginPath()
        x.ellipse(cx, cy, 3 + Math.random() * 9, 2 + Math.random() * 5, Math.random() * 3, 0, Math.PI * 2)
        x.fill()
      }
    },
    // Roderas: las rodadas que dejan los camiones a lo largo del tramo.
    roderas (x, n, color, cuantas) {
      for (let k = 0; k < cuantas; k++) {
        const px = Math.random() * n
        x.fillStyle = rgba(color, 0.12)
        x.fillRect(px, 0, 5 + Math.random() * 7, n)
        x.fillStyle = rgba(color, 0.08)
        x.fillRect(px - 9, 0, 4, n)
      }
    },
    // Pisadas: rastros de huellas que se pierden.
    huellas (x, n, color, cuantas) {
      for (let k = 0; k < cuantas; k++) {
        let px = Math.random() * n
        let py = Math.random() * n
        const ang = Math.random() * Math.PI * 2
        const pasos = 4 + Math.floor(Math.random() * 5)
        for (let i = 0; i < pasos; i++) {
          x.save()
          x.translate(px + (i % 2 ? 3 : -3) * Math.cos(ang + 1.57), py + (i % 2 ? 3 : -3) * Math.sin(ang + 1.57))
          x.rotate(ang)
          x.fillStyle = rgba(color, 0.16)
          x.beginPath()
          x.ellipse(0, 0, 1.6, 3.2, 0, 0, Math.PI * 2)
          x.fill()
          x.restore()
          px += Math.cos(ang) * 7
          py += Math.sin(ang) * 7
        }
      }
    },
    // Arena que el viento amontona sobre el suelo duro.
    arenaSuelta (x, n, color, cuantas) {
      for (let k = 0; k < cuantas; k++) {
        const cx = Math.random() * n
        const cy = Math.random() * n
        x.fillStyle = rgba(color, 0.12 + Math.random() * 0.2)
        x.beginPath()
        x.ellipse(cx, cy, 10 + Math.random() * 26, 3 + Math.random() * 7, Math.random() * 0.6 - 0.3, 0, Math.PI * 2)
        x.fill()
      }
    }
  }

  const PINTORES = {
    hierba (x, n) {
      x.fillStyle = '#dfe8d2'
      x.fillRect(0, 0, n, n)
      mancha(x, n, a => `rgba(90,110,60,${a * 0.08})`, 600, 6, 24)
      for (let k = 0; k < 9000; k++) {
        const v = 150 + Math.random() * 100
        x.fillStyle = `rgba(${(v * 0.75) | 0},${v | 0},${(v * 0.6) | 0},0.45)`
        x.fillRect(Math.random() * n, Math.random() * n, 1, 2 + Math.random() * 4)
      }
    },
    tierra (x, n) {
      x.fillStyle = '#e8ddcb'
      x.fillRect(0, 0, n, n)
      mancha(x, n, a => `rgba(120,90,60,${a * 0.1})`, 500, 4, 22)
      for (let k = 0; k < 1400; k++) {
        const v = 120 + Math.random() * 110
        x.fillStyle = `rgb(${v | 0},${(v * 0.9) | 0},${(v * 0.8) | 0})`
        x.fillRect(Math.random() * n, Math.random() * n, 1 + Math.random() * 2.5, 1 + Math.random() * 2)
      }
    },
    nieve (x, n) {
      x.fillStyle = '#ffffff'
      x.fillRect(0, 0, n, n)
      mancha(x, n, a => `rgba(150,175,200,${a * 0.09})`, 400, 6, 30)
      for (let k = 0; k < 900; k++) {
        x.fillStyle = `rgba(120,150,180,${0.1 + Math.random() * 0.15})`
        x.fillRect(Math.random() * n, Math.random() * n, 1, 1)
      }
    },
    roca (x, n) {
      x.fillStyle = '#c9c4be'
      x.fillRect(0, 0, n, n)
      mancha(x, n, () => {
        const v = 60 + Math.random() * 150
        return `rgb(${v | 0},${(v * 0.96) | 0},${(v * 0.92) | 0})`
      }, 2600, 0.8, 3.5)
    },
    // Sampietrini: filas de cantos cuadrados corridas media pieza, la junta
    // oscura y cada piedra de su tono. Dieciséis filas pares: empalma sin corte.
    adoquin (x, n) {
      x.fillStyle = '#5f5a52'
      x.fillRect(0, 0, n, n)
      const p = 16
      for (let f = 0; f < n / p; f++) {
        const desfase = f % 2 ? p / 2 : 0
        for (let c = -1; c <= n / p; c++) {
          const v = 125 + Math.random() * 60
          x.fillStyle = `rgb(${v | 0},${(v * 0.95) | 0},${(v * 0.88) | 0})`
          const px = c * p + desfase + 1.2
          const py = f * p + 1.2
          x.beginPath()
          if (x.roundRect) x.roundRect(px, py, p - 2.4, p - 2.4, 3)
          else x.rect(px, py, p - 2.4, p - 2.4)
          x.fill()
          x.fillStyle = 'rgba(255,255,255,0.08)'
          x.fillRect(px + 2, py + 2, p - 8, 3)
        }
      }
    },
    // Losas a matajunta, claras y con motas.
    losas (x, n) {
      x.fillStyle = '#9a9388'
      x.fillRect(0, 0, n, n)
      const p = 64
      for (let f = 0; f < 4; f++) {
        const desfase = f % 2 ? p / 2 : 0
        for (let c = -1; c < 5; c++) {
          const v = 200 + Math.random() * 35
          x.fillStyle = `rgb(${v | 0},${(v * 0.97) | 0},${(v * 0.92) | 0})`
          x.fillRect(c * p + desfase + 1.5, f * p + 1.5, p - 3, p - 3)
        }
      }
      for (let k = 0; k < 2500; k++) {
        x.fillStyle = `rgba(90,85,78,${Math.random() * 0.18})`
        x.fillRect(Math.random() * n, Math.random() * n, 1, 1)
      }
    },
    // Arena fina y clara, con las ondas suaves del viento.
    arena (x, n) {
      x.fillStyle = '#f3e7c9'
      x.fillRect(0, 0, n, n)
      for (let k = 0; k < 7000; k++) {
        const v = 200 + Math.random() * 55
        x.fillStyle = `rgba(${v | 0},${(v * 0.92) | 0},${(v * 0.78) | 0},0.5)`
        x.fillRect(Math.random() * n, Math.random() * n, 1, 1)
      }
      x.strokeStyle = 'rgba(180,150,110,0.12)'
      x.lineWidth = 2
      for (let y = 8; y < n; y += 22) {
        x.beginPath()
        for (let px = 0; px <= n; px += 16) x.lineTo(px, y + Math.sin((px / n) * Math.PI * 4 + y) * 3)
        x.stroke()
      }
    }
  }
  // Unidades de mundo que ocupa cada baldosa de textura. Ninguna es 2,4, el
  // ancho del carril: si coincidiera, las juntas dibujarían los carriles.
  const LADO_CAMPO = { adoquin: 2.1, losas: 3.3, arena: 6, playa: 6, tierra: 5, nieve: 6 }
  const PINTOR_CAMPO = { playa: 'arena' }
  const COLOR_CAMPO = { parque: 0x8fb46a, arena: 0xf2dca8, playa: 0xffffff }
  function texturaCampo (suelo) {
    if (suelo === 'parque') return cesped
    const lado = LADO_CAMPO[suelo]
    if (!lado) return null
    const pintor = PINTOR_CAMPO[suelo] ?? suelo
    return lienzo('campo:' + pintor, PINTORES[pintor], (fieldWidth + 1.6) / lado, roadLength / lado)
  }
  function texturaTerreno (tipo) {
    const lado = { hierba: 9, tierra: 10, nieve: 12, roca: 8, losas: 6 }[tipo] ?? 10
    return lienzo('terreno:' + tipo, PINTORES[tipo], 480 / lado, 480 / lado)
  }

  // Los materiales que cambian con la región. Se crean aquí y se le pasan a
  // `decorate`, que los usa en vez de inventarse los suyos: así reteñir un
  // bioma entero es asignar cuatro colores, sin recorrer la escena buscando
  // mallas ni reconstruir nada. Funciona porque `bake` va sin oclusión y no
  // clona los materiales — con oclusión los clonaría y esto no valdría.
  const pintables = {
    cerro: new THREE.MeshStandardMaterial({ color: 0xb99a72, roughness: 1 }),
    meseta: new THREE.MeshStandardMaterial({ color: 0xc7ab86, roughness: 1 }),
    matojo: new THREE.MeshStandardMaterial({ color: 0x9c8a52, roughness: 1 }),
    piedra: new THREE.MeshStandardMaterial({ color: 0xa39079, roughness: 1 }),
    // La calzada: lo que se pisa es la mitad de la pantalla, y era idéntica en
    // Tarragona y en Manaos. La raya va como material básico transparente,
    // igual que el resto de marcas del asfalto, para que se funda con ellas.
    raya: new THREE.MeshBasicMaterial({ color: 0xe8dcc0, transparent: true, opacity: 0.3, depthWrite: false }),
    bordillo: new THREE.MeshStandardMaterial({ color: 0xbdb6a8, roughness: 0.85 }),
    bordilloOscuro: new THREE.MeshStandardMaterial({ color: 0x8d8578, roughness: 0.9 })
  }

  // A partir de aquí, todo lo que no se mueve se construye dentro de `decor` y
  // se funde al final en un puñado de mallas.
  const decor = new THREE.Group()

  // --- bordillo ----------------------------------------------------------------
  // La calzada terminaba en un corte a ras de arena, como una alfombra puesta
  // encima. Un bordillo de diez centímetros con su cara vista es lo que hace que
  // la carretera esté metida en el terreno y no apoyada sobre él.
  const bordilloMat = pintables.bordillo
  const bordilloOscuro = pintables.bordilloOscuro
  for (const side of [-1, 1]) {
    // A trozos, con junta: una viga de 260 metros de largo no es un bordillo.
    for (let z = FIELD.baseZ + 6; z > -132; z -= 3.1) {
      const alto = 0.22 + (Math.random() - 0.5) * 0.04
      const b = new THREE.Mesh(new THREE.BoxGeometry(0.5, alto, 2.9), Math.random() < 0.18 ? bordilloOscuro : bordilloMat)
      b.position.set(side * (fieldWidth / 2 + 1.05), alto / 2 - 0.03, z)
      b.rotation.y = (Math.random() - 0.5) * 0.02
      b.castShadow = true
      decor.add(b)
    }
  }

  // --- baches ------------------------------------------------------------------
  // Hundidos de verdad: un cono invertido metido en el asfalto. Con una mancha
  // plana el jugador ve una pegatina; con volumen, la sombra del sol le entra
  // dentro y se lee como un agujero.
  const bacheMat = new THREE.MeshStandardMaterial({ color: 0x4f4b46, roughness: 1 })
  for (let i = 0; i < 14; i++) {
    const r = 0.35 + Math.random() * 0.55
    const bache = new THREE.Mesh(new THREE.ConeGeometry(r, 0.28, 7 + (Math.random() * 3 | 0)), bacheMat)
    bache.position.set(
      (Math.random() - 0.5) * (fieldWidth + 1),
      -0.13,
      FIELD.spawnZ + Math.random() * 46
    )
    bache.rotation.y = Math.random() * Math.PI
    bache.scale.z = 0.7 + Math.random() * 0.7
    decor.add(bache)
  }

  // Líneas de carril discontinuas: separan los 5 carriles y, al pasar por
  // debajo de los zombis, dan sensación de avance.
  const lineMat = new THREE.MeshBasicMaterial({ color: 0xf0e6cf, transparent: true, opacity: 0.42 })
  const dashGeo = new THREE.PlaneGeometry(0.1, 1.5)
  for (let i = 1; i < FIELD.lanes; i++) {
    const x = laneX(i) - FIELD.laneWidth / 2
    // Las rayas se apagaban en z=-70, a un tercio de niebla: se veía dónde
    // terminaba la carretera aunque el asfalto siguiera. Ahora llegan hasta
    // donde la niebla ya es opaca.
    for (let z = FIELD.baseZ + 4; z > -150; z -= 2.9) {
      const dash = new THREE.Mesh(dashGeo, lineMat)
      dash.rotation.x = -Math.PI / 2
      // A 0,09 y no a 0,02: a z = -150 la profundidad no distingue 0,01.
      dash.position.set(x, 0.09, z)
      decor.add(dash)
    }
  }

  // Arcén: línea continua y grava a los lados. Enmarca el campo de juego.
  const grava = new THREE.MeshStandardMaterial({ color: 0xa8a196, roughness: 1 })
  for (const side of [-1, 1]) {
    const edgeLine = new THREE.Mesh(new THREE.PlaneGeometry(0.16, roadLength), lineMat)
    edgeLine.rotation.x = -Math.PI / 2
    edgeLine.position.set(side * (fieldWidth / 2 + 0.42), 0.08, road.position.z)
    decor.add(edgeLine)

    const gravel = new THREE.Mesh(
      new THREE.PlaneGeometry(1.5, roadLength),
      grava
    )
    gravel.rotation.x = -Math.PI / 2
    gravel.position.set(side * (fieldWidth / 2 + 1.5), 0.04, road.position.z)
    decor.add(gravel)
  }

  // Línea de la base: es la que decide la partida, está cerquísima de la cámara
  // y era lo único del suelo sin ningún trabajo — un rectángulo rojo liso.
  // Banda de chevrones, con la franja oscura en marrón y nunca en negro puro,
  // que en pantalla de móvil vibra.
  const W = fieldWidth + 1.6
  const N = 22
  const hazardA = new THREE.MeshBasicMaterial({ color: 0xff5a4d })
  const hazardB = new THREE.MeshBasicMaterial({ color: 0x2b2119 })
  // Los veintidós chevrones se juntan en dos mallas, una por color, y los dos
  // raíles en una: son veinticuatro llamadas de dibujado para cuarenta y ocho
  // triángulos, y están pintados en el suelo, quietos, delante de la cámara.
  const chevronGeo = new THREE.PlaneGeometry(W / N * 0.95, 0.5)
  const chevrones = [[], []]
  for (let i = 0; i < N; i++) {
    const g = chevronGeo.clone()
    g.rotateZ(0.5)                           // inclinado: chevrón, no damero
    g.rotateX(-Math.PI / 2)
    g.translate(-W / 2 + (i + 0.5) * W / N, 0.03, FIELD.baseZ)
    chevrones[i % 2].push(g)
  }
  const lineaBase = [
    new THREE.Mesh(mergeGeometries(chevrones[0], false), hazardB),
    new THREE.Mesh(mergeGeometries(chevrones[1], false), hazardA)
  ]
  const railMat = new THREE.MeshStandardMaterial({ color: 0x8d8f92, roughness: 0.5, metalness: 0.4 })
  const railes = [-0.3, 0.3].map(dz => {
    const g = new THREE.BoxGeometry(W, 0.06, 0.08)
    g.translate(0, 0.03, FIELD.baseZ + dz)
    return g
  })
  lineaBase.push(new THREE.Mesh(mergeGeometries(railes, false), railMat))
  for (const m of lineaBase) scene.add(m)
  // En un circuito la línea de la base es la META (Isidro, 18/12: «en los mapas
  // que son circuitos, en vez de la línea que siempre pones, usa la línea de
  // meta»): dos filas de cuadros de medio metro, blanco y casi negro (el negro
  // puro vibra en el móvil, como la franja de los chevrones). Dos mallas, una por
  // color; la enseña el escenario que trae `lineaMeta`.
  const blancoMeta = new THREE.MeshBasicMaterial({ color: 0xeeeeea })
  const negroMeta = new THREE.MeshBasicMaterial({ color: 0x1c1c1e })
  const cuadros = [[], []]
  const lado = 0.5
  const columnas = Math.ceil(W / lado)
  for (let f = 0; f < 2; f++) {
    for (let c = 0; c < columnas; c++) {
      const g = new THREE.PlaneGeometry(lado, lado)
      g.rotateX(-Math.PI / 2)
      g.translate(-columnas * lado / 2 + (c + 0.5) * lado, 0.03, FIELD.baseZ + (f - 0.5) * lado)
      cuadros[(c + f) % 2].push(g)
    }
  }
  const lineaMeta = [
    new THREE.Mesh(mergeGeometries(cuadros[0], false), blancoMeta),
    new THREE.Mesh(mergeGeometries(cuadros[1], false), negroMeta)
  ]
  for (const m of lineaMeta) { m.visible = false; scene.add(m) }

  // Vallas laterales.
  const postGeo = new THREE.BoxGeometry(0.16, 0.9, 0.16)
  const postMat = new THREE.MeshStandardMaterial({ color: 0x8a6a4a, roughness: 0.8 })
  for (let z = FIELD.baseZ + 4; z > -130; z -= 3.2) {
    for (const side of [-1, 1]) {
      const post = new THREE.Mesh(postGeo, postMat)
      post.position.set(side * (fieldWidth / 2 + 1.1), 0.45, z)
      // Los postes de la valla no proyectan: son decenas y sus sombras largas
      // cruzaban la carretera y la llenaban de rayas.
      post.castShadow = false
      decor.add(post)
      if (z < FIELD.baseZ - 2) {
        const wire = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.04, 3.2), postMat)
        wire.position.set(side * (fieldWidth / 2 + 1.1), 0.72, z - 1.6)
        decor.add(wire)
      }
    }
  }

  // Todo el decorado se funde en un puñado de mallas. Suelto eran más de mil
  // piezas y el fotograma se iba a 22 ms: un móvil no lo aguanta.
  // Fundida con el resto perdía el nombre y `vestir` no la encontraba.
  const estrellada = new THREE.Group()
  estrellada.name = 'nave-estrellada'
  decorate(decor, pintables, estrellada)
  scene.add(estrellada)
  const marcasAsfalto = paintRoad(decor, pintables)
  // Todo lo que es de carretera y desaparece en un parque. `bake` agrupa por
  // material, así que apagar el material apaga su parte de la malla fundida.
  const soloCarretera = [...marcasAsfalto, bacheMat, lineMat, grava, postMat, pintables.raya, pintables.bordillo, pintables.bordilloOscuro]
  // Sin oclusión: son piezas sueltas repartidas por el descampado, no hay
  // rincones entre ellas, y cocerla costaría media carga a cambio de nada.
  const obstaculosFijos = []
  medirAltos(decor, obstaculosFijos)
  // Guardado, no solo anadido: dentro de un escenario cerrado hay que poder
  // esconderlo entero. En el puente, los camiones y los sacos de la cuneta
  // quedaban flotando sobre el mar.
  // Los materiales que se usan como INTERRUPTOR (apagar el material apaga su
  // parte del decorado) tienen que quedarse cada uno en su malla: si la fusión
  // los mete en un grupo con otro representante, apagarlos no apaga nada. Esto
  // es lo que dejaba los cerros puestos en la playa de Punta Cana.
  for (const m of [...soloCarretera, ...(pintables.mobiliarioVia ?? []), ...(pintables.farolas ?? []), pintables.cerro, pintables.meseta, pintables.matojo]) {
    if (m) m.userData.solo = true
  }
  const decoradoFijo = bake(decor, false)
  scene.add(decoradoFijo)

  // --- rejilla de colocación --------------------------------------------------
  const slots = new THREE.Group()
  const slotGeo = new THREE.PlaneGeometry(FIELD.laneWidth * 0.86, FIELD.rowDepth * 0.8)
  for (let lane = 0; lane < FIELD.lanes; lane++) {
    for (let row = 0; row < FIELD.rows; row++) {
      const cell = new THREE.Mesh(slotGeo, new THREE.MeshBasicMaterial({
        color: 0xffffff, transparent: true, opacity: 0, depthWrite: false, visible: false
      }))
      cell.rotation.x = -Math.PI / 2
      cell.position.set(laneX(lane), 0.04, rowZ(row))
      cell.userData = { lane, row }
      slots.add(cell)
    }
  }
  scene.add(slots)

  function setSlotsVisible (on) {
    for (const c of slots.children) {
      // En un tramo estrecho los carriles cerrados no ofrecen casilla: si se
      // enseñan, el jugador apunta ahí y el toque no hace nada.
      const abierto = carrilAbierto(c.userData.lane)
      c.visible = abierto
      // Sin dibujar cuando no tocan: con opacidad 0 three las dibujaba igual,
      // veinte llamadas en cada fotograma (auditoría 17/12). Va por el MATERIAL
      // porque `c.visible` es «carril abierto» para `casillaCercana` y compañía.
      c.material.visible = on && abierto
      c.material.opacity = on && abierto ? 0.16 : 0
      c.material.color.setHex(0xffffff)
    }
  }

  // La casilla que hay debajo del dedo mientras se arrastra. Sin esto, con la
  // rejilla entera al 16% no hay forma de saber dónde se va a soltar: todas las
  // casillas se ven igual y el jugador suelta a ciegas.
  function resaltarSlot (lane, row, libre = true) {
    for (const c of slots.children) {
      const suya = c.userData.lane === lane && c.userData.row === row
      const suCarril = c.userData.lane === lane
      // El carril entero se enciende un punto más que el resto: al soltar a un
      // soldado, lo que importa no es solo la casilla, es por dónde le van a
      // venir. Con la rejilla plana no se leía el carril que estabas eligiendo.
      c.material.visible = c.visible
      c.material.opacity = suya ? (libre ? 0.5 : 0.34) : suCarril ? 0.26 : 0.12
      c.material.color.setHex(suya ? (libre ? 0x8dffb8 : 0xff7a6a) : suCarril ? 0xd6ffe6 : 0xffffff)
    }
  }

  // Encaja el campo en pantalla sea cual sea la forma del móvil.
  // Quien necesite enterarse de los cambios de tamaño se apunta aquí: el
  // compositor del resplandor tiene sus propios destinos de render y se queda a
  // media resolución si nadie se lo dice.
  const oyentesTam = []

  // La base alien medía 0,36 a 130 de la cámara. Manteniendo esa proporción, su
  // tamaño en pantalla no depende de dónde se plante ni del móvil que sea.
  const BASE_Z = -62
  const escalaDeLaBase = (x, z) => 0.36 / 130 * 1.25 *
    Math.hypot(camera.position.x - x, camera.position.y, camera.position.z - z)

  function resize () {
    const w = canvas.clientWidth
    const h = canvas.clientHeight
    // Si el lienzo mide cero — pestaña en segundo plano, contenedor todavía sin
    // medir — el aspecto sale 0/0 y toda la cadena se vuelve NaN: la cámara
    // queda con posición inválida y ya no se recupera sola. Mejor no tocar nada
    // y esperar al siguiente aviso de tamaño.
    if (!w || !h) return
    renderer.setSize(w, h, false)
    camera.aspect = w / h
    const vFov = THREE.MathUtils.degToRad(camera.fov)
    const hFov = 2 * Math.atan(Math.tan(vFov / 2) * camera.aspect)
    const needed = (fieldWidth + 2.2) / 2 / Math.tan(hFov / 2)
    const dist = Math.max(needed, 26)
    // 30° dejaba una franja de cielo del 3%: no cabía nada volando. A 25° entra
    // cielo suficiente para que los pájaros y las nubes se vean de verdad.
    // Un sitio puede pedir la cámara más BAJA (`picado` en el escenario, en grados):
    // con 25° el borde de arriba de la pantalla queda bajo el horizonte y al fondo
    // solo caben trece metros de alto. Isidro, en Río: «baja un poco la cámara para
    // que quepa [el Cristo], pero hazlo grande». La cámara gira alrededor del mismo
    // punto del campo, así que la línea de la base no se mueve de su sitio.
    const pitch = THREE.MathUtils.degToRad(escenarioVisto?.userData.picado ?? 25)
    camera.position.set(0, camTarget.y + Math.sin(pitch) * dist, camTarget.z + Math.cos(pitch) * dist)
    camera.lookAt(camTarget)
    camera.updateProjectionMatrix()
    for (const fn of oyentesTam) fn(w, h)
    // Al girar el móvil o cambiar la ventana, lo que asoma es otro trozo.
    if (jugandoYa) soloLoVisible(escenarioVisto, true)
  }

  // --- vestir la región ------------------------------------------------------
  //
  // Los doce destinos se jugaban en el mismo secarral ocre: daba igual que el
  // parte dijera Lagos o Vladivostok. Esto le pone a cada uno su tierra, su
  // cielo, su luz, su vegetación y, donde toca, su hito al fondo.
  //
  // Se RETIÑE y se enseña o esconde; no se reconstruye nada. Rehacer el mundo al
  // empezar cada nivel costaría la misma pausa que costaba generar las texturas,
  // y ya sabemos lo que se nota eso en un móvil viejo.
  const bosques = new Map()
  // La torre alien del fondo (`src/entities/torre.js`): una sola, que cambia de
  // tono y de lado en cada tramo. Se carga al vestir el primero.
  let torre = null
  let baseVisible = null
  let sinModelo = null
  let pisableHecho = null
  let bosqueVisible = null
  let bioma = null

  function poblar (clave, b, hitosMision = [], suelo = 'carretera', dentroDeLugar = null) {
    const g = new THREE.Group()
    const borde = fieldWidth / 2 + 3.4
    // Los hitos de la misión se construyen ANTES que la vegetación, para saber
    // qué lados de la carretera ocupan.
    const deMision = []
    const ocupado = { '-1': false, '1': false }
    // Lados donde no va nada suelto: el del mar en una playa.
    const despejado = {}
    for (const [tipo, ...args] of hitosMision ?? []) {
      if (!HITOS[tipo]) continue
      const h = HITOS[tipo](...args)
      for (const l of h.userData.lados ?? []) ocupado[l] = true
      for (const l of h.userData.despejar ?? []) despejado[l] = true
      deMision.push(h)
    }

    // El relieve, ya sabiendo qué lados ocupa el monumento: donde hay
    // monumento no se mete terreno, que ya trae el suyo. La semilla es la clave
    // del tramo, así que cada sitio tiene SIEMPRE el mismo terreno y las
    // piedras no bailan al reintentar la misión.
    //
    // Se guarda CON su decorado, no en una variable suelta: el decorado se
    // cachea por bioma y solo se construye una vez, así que un relieve global
    // se quedaba pegado al del último tramo construido y el arenal no se
    // correspondía con el sitio que estabas jugando.
    const relieveTramo = crearRelieve(clave, {
      borde,
      desdeZ: FIELD.spawnZ - 40,
      hastaZ: FIELD.baseZ + 10,
      ocupado
    })
    // Dentro de un lugar no se suelta nada por el campo: los arboles, las
    // farolas y lo tirado por el suelo los pone el lugar, colocados donde tienen
    // sentido. Sueltos salian palmeras creciendo dentro de una fachada.
    for (const [tipo, tono, cuantos] of dentroDeLugar ? [] : (b.flora ?? [])) {
      const hacer = FLORA[tipo]
      if (!hacer) continue
      for (let i = 0; i < cuantos; i++) {
        const pieza = hacer(tono)
        // A los lados de la carretera y nunca encima: el corredor central es por
        // donde se juega, y un árbol ahí tapa media partida.
        const lado = Math.random() < 0.5 ? -1 : 1
        if (despejado[lado]) continue
        // En el lado de un hito de ciudad, los árboles se quedan en la acera,
        // entre la calzada y los edificios: sueltos por el campo acababan
        // saliendo de dentro de un estanque o de una fachada.
        pieza.position.set(
          lado * (borde + Math.random() * (ocupado[lado] ? 2.5 : 26)),
          0,
          FIELD.spawnZ - 24 + Math.random() * (FIELD.baseZ - FIELD.spawnZ + 30)
        )
        pieza.rotation.y = Math.random() * Math.PI * 2
        pieza.traverse(o => { if (o.isMesh) o.castShadow = true })
        g.add(pieza)
      }
    }
    // Los restos van más pegados a la calzada que los árboles: lo que se quedó
    // tirado se quedó tirado EN la carretera o al borde, no en mitad del campo.
    // Coches y contenedores abandonados en la arena o en el césped no pintan nada.
    const sinRestos = dentroDeLugar || suelo === 'playa' || suelo === 'parque'
    for (const [tipo, tono, cuantos] of sinRestos ? [] : (b.restos ?? [])) {
      const hacer = RESTOS[tipo]
      if (!hacer) continue
      for (let i = 0; i < cuantos; i++) {
        const pieza = hacer(tono)
        const lado = i % 2 ? 1 : -1
        pieza.position.x += lado * (borde + Math.random() * 7)
        pieza.position.z += FIELD.spawnZ - 18 + Math.random() * (FIELD.baseZ - FIELD.spawnZ + 14)
        pieza.rotation.y += Math.random() * Math.PI * 2
        pieza.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true } })
        g.add(pieza)
      }
    }

    // Árboles y restos, a la altura que les toque. Se colocan a y = 0 y hasta
    // aquí el suelo era plano, así que valía; ahora hay que subirlos o se
    // quedan enterrados en una loma o flotando sobre una hondonada.
    // Va antes del monumento a propósito: el monumento trae su propia
    // explanada y en su lado no se ha puesto relieve.
    for (const pieza of g.children) {
      pieza.position.y += relieveTramo.alto(pieza.position.x, pieza.position.z)
    }

    // El hito de REGION (el que comparten las tres misiones de un pais) no
    // entra en un lugar: cada sitio trae el suyo propio.
    if (b.hito && !dentroDeLugar) {
      const [tipo, ...args] = b.hito
      if (HITOS[tipo]) g.add(HITOS[tipo](...args))
    }
    // Los que llevan modelo de Meshy van aparte: llegan tarde y no se pueden
    // fundir con lo demás.
    // En las ciudades con avenida los huecos entre edificios ya están medidos
    // para el monumento; agrandarlo lo metería dentro de las fachadas.
    const conAvenida = deMision.some(h => (h.userData.lados?.length ?? 0) === 2)
    for (const h of deMision) {
      if (dentroDeLugar || conAvenida || h.userData.acompaña || h.userData.aparte || (h.userData.lados?.length ?? 0) !== 1) continue
      agrandar(h)
    }
    // Dentro de un lugar el monumento se pone a CERRAR EL EJE, que es como se ve
    // en cualquier foto del sitio: el Coliseo al final de la Via dei Fori, la
    // Puerta de la India al fondo del Rajpath, el Empire State cerrando la
    // Quinta Avenida. Centrado y detras de donde aparecen los bichos (z = -52),
    // asi que no estorba el pasillo. El segundo y el tercero, a los lados y mas
    // atras, que son acompañamiento.
    if (dentroDeLugar) {
      // Dónde va la cara delantera del monumento. -56 salvo que el sitio pida
      // otra cosa: hay monumentos tan anchos que en -56 tapan la base alien
      // entera (la roca de Aso, el Parthenón, San Basilio), y en esos se echa
      // atrás lo justo. Medido con `herramientas/navegador/donde-la-base.js`.
      const frente = dentroDeLugar.frenteMonumento ?? -56
      let n = 0
      for (const h of deMision) {
        let caja = cajaMonumento(h)
        if (caja.isEmpty()) continue
        let t = caja.getSize(new THREE.Vector3())
        // DOS cajas, y hacen falta las dos. `cajaMonumento` deja fuera lo
        // marcado `sinFoco` —el agua, las pirámides, las montañas, los
        // rascacielos de relleno—, que es lo que hay que mirar para saber cómo
        // de grande se ve LA COSA que da nombre al sitio. Pero para COLOCARLO
        // hay que contar con todo: en Gizeh la caja del foco es la Esfinge, y
        // centrando por ella las pirámides se iban a x = 70 y z = -209, o sea
        // detrás de la niebla y fuera de la pantalla. Se veía una explanada de
        // arena vacía.
        const todo = new THREE.Box3().setFromObject(h)
        let tt = todo.getSize(new THREE.Vector3())
        // El principal se agranda hasta llenar el final de la calle. Estaban
        // hechos para mirarlos de lado a once metros, y puestos al fondo del eje
        // se quedaban en un juguete. Los topes salen del encuadre del móvil
        // vertical: más de 46 de ancho no cabe, y por encima de unos 40 de alto
        // a esa distancia ya lo tapa el marcador.
        //
        // Los de Meshy no se tocan: su caja de verdad llega con el modelo, y
        // agrandar el respaldo de código dejaría una Estatua de la Libertad de
        // cien metros en cuanto cargara la buena.
        if (n === 0 && !h.userData.aparte) {
          // Se agranda hasta llenar el final de la calle, pero sin que el
          // conjunto entero se salga: más de 100 de ancho no cabe en la cuña
          // que se ve en un móvil vertical y más de 84 de fondo se lo come la
          // niebla, que cierra del todo a z ≈ -130.
          // Los topes salen del encuadre del móvil vertical con el monumento en
          // su sitio de siempre (cara delantera en z = -56, o sea a 78 de la
          // cámara): más de 46 de ancho no cabe y por encima de 40 de alto lo
          // tapa el marcador.
          //
          // Si el sitio pide echarlo más atrás para que se vea la base alien
          // (`frenteMonumento`), los topes suben en la misma proporción que la
          // distancia: así en pantalla ocupa lo mismo aunque esté más lejos.
          // Probado a echarlos todos atrás y NO vale: Isidro lo vio al primer
          // mapa —«estaba mucho mejor antes»— y medido perdían un 28 % de lo que
          // se ve de ellos, porque a lo ancho ya se salían del cuadro y lo único
          // que pasaba es que se alejaban. Solo se echa atrás donde hace falta.
          const lejos = (22.3 + Math.abs(frente)) / 78.3
          const f = Math.min(2.4,
            46 * lejos / Math.max(t.x, 1), 40 * lejos / Math.max(t.y, 1),
            100 * lejos / Math.max(tt.x, 1), 84 / Math.max(tt.z, 1))
          if (f < 0.98 || f > 1.05) {
            h.scale.multiplyScalar(f)
            caja = cajaMonumento(h)
            t = caja.getSize(new THREE.Vector3())
            todo.setFromObject(h)
            tt = todo.getSize(new THREE.Vector3())
          }
        }
        const c = todo.getCenter(new THREE.Vector3())
        // Su cara de delante, justo detrás de donde aparecen los bichos.
        const destino = n === 0
          ? new THREE.Vector3(0, 0, frente - tt.z / 2)
          : new THREE.Vector3((n % 2 ? 1 : -1) * (30 + Math.min(40, tt.x) / 2), 0, -100)
        h.position.x += destino.x - c.x
        h.position.z += destino.z - c.z
        n++
      }
    }
    const aparte = deMision.filter(h => h.userData.aparte)
    for (const h of deMision) if (!h.userData.aparte) g.add(h)
    // El monumento principal, para el vuelo de presentación: el primero que no
    // sea acompañamiento (la avenida, los microbuses, un cerro).
    // Sin monumento no hay vuelo: enfocar una playa entera o una avenida ponía la
    // cámara a cientos de metros.
    const principal = deMision.find(h => !h.userData.acompaña) ?? null
    let foco = null
    if (principal) foco = cajaMonumento(principal)
    // Se funden en un puñado de mallas, igual que el resto del decorado: veinte
    // árboles sueltos son veinte llamadas de dibujo por nada.
    const obstaculos = []
    medirAltos(g, obstaculos)
    for (const h of aparte) medirAltos(h, obstaculos)
    const fundido = bake(g, false)
    // El respaldo de código de los monumentos de Meshy también se funde: la
    // Eiffel de celosía son cientos de barras, y sin fundir serían cientos de
    // llamadas de dibujo si el modelo no llegara.
    for (const h of aparte) {
      const respaldo = h.children[0]
      if (respaldo) {
        const sitio = h.position.clone()
        h.position.set(0, 0, 0)
        h.updateMatrixWorld(true)
        const cocido = bake(respaldo, false)
        h.position.copy(sitio)
        h.remove(respaldo)
        h.add(cocido)
      }
      fundido.add(h)
    }
    fundido.userData.foco = foco
    // Desde dónde lo mira el vuelo. Si el monumento no pide un ángulo propio, uno
    // aéreo: por encima de la carretera, por delante y en diagonal, como una foto
    // de dron. Los de Meshy siguen con el vuelo de siempre: su caja cambia cuando
    // llega el modelo.
    let vista = principal?.userData.vista ?? null
    // Un lugar hecho a mano puede traer su propio plano de llegada y su caja
    // (Milán: empieza mirando al Duomo). Manda sobre todo lo demás.
    if (dentroDeLugar?.vista) {
      vista = dentroDeLugar.vista
      if (dentroDeLugar.foco) {
        foco = new THREE.Box3(new THREE.Vector3(...dentroDeLugar.foco[0]), new THREE.Vector3(...dentroDeLugar.foco[1]))
        fundido.userData.foco = foco
      }
    }

    // EL PLANO DE LLEGADA DENTRO DE UN LUGAR.
    //
    // Isidro: «ya no hay movimientos de cámara». Y tenía razón en lo que veía,
    // aunque el plano seguía ahí: el de siempre pone la cámara AL LADO del
    // monumento, y eso valía cuando a los lados de la carretera no había nada.
    // Ahora hay una ciudad, así que la cámara arrancaba metida entre los
    // tejados y lo que se veía era la pared de atrás de un edificio. Un plano
    // que empieza contra una pared no parece un plano.
    //
    // Dentro de un lugar se vuela por EL EJE DE LA CALLE, que es lo único
    // despejado: desde arriba y por detrás de la base, mirando al fondo, y
    // bajando hasta el sitio de juego. Se ve la calle entera, los edificios de
    // los dos lados pasando y el monumento al fondo.
    if (dentroDeLugar && !vista) {
      // Un poco de lado, distinto en cada sitio, para que cuarenta y un tramos
      // no abran con el mismo plano clavado.
      let h = 0
      for (let i = 0; i < clave.length; i++) h = (h * 31 + clave.charCodeAt(i)) | 0
      // El desvío se queda corto a propósito: con ±14 la cámara arrancaba
      // dentro de la fila de fachadas, que empieza en x = 12,5.
      const desvio = ((h % 13) - 6) * 0.9
      const zMira = foco ? foco.getCenter(new THREE.Vector3()).z : -80
      vista = { desde: [desvio, dentroDeLugar.altoVuelo ?? 46, 40], mira: [desvio * 0.3, 9, zMira] }
      // Sin monumento no hay `foco`, y sin `foco` el vuelo ni empieza. Los
      // tramos que no llevan monumento —Valencia, el enlace de Bombay, la
      // Quinta Avenida, Times Square— se quedaban sin plano por eso. El sitio
      // ya es el monumento: se le da una caja al final de la calle.
      if (!foco || foco.isEmpty()) {
        foco = new THREE.Box3(new THREE.Vector3(-20, 0, -96), new THREE.Vector3(20, 22, -60))
        // Y hay que volver a colgarla: `userData.foco` se asignó unas líneas más
        // arriba, cuando todavía era nula.
        fundido.userData.foco = foco
      }
    }
    if (!vista && foco && !principal.userData.aparte) {
      const c = foco.getCenter(new THREE.Vector3())
      const t = foco.getSize(new THREE.Vector3())
      const lado = Math.sign(c.x) || 1
      // Con el ancho topado: un conjunto de cien metros ponía la cámara tan lejos
      // que la niebla se lo comía entero.
      const ancho = Math.min(80, Math.max(t.x, t.z))
      // Los muy altos (rascacielos, torres) se miran desde más atrás y más
      // arriba, o la cámara se quedaba a media altura del fuste.
      const altoExtra = Math.max(0, t.y - 30)
      vista = {
        desde: [c.x - lado * (ancho * 0.5 + 10 + altoExtra * 0.2), Math.min(64, Math.max(conAvenida ? 40 : 26, t.y * 1.1 + 16)), c.z + ancho * 0.85 + 20 + altoExtra * 0.6],
        mira: [c.x, t.y * 0.3, c.z]
      }
    }
    fundido.userData.vista = vista
    // El relieve viaja con el decorado fundido, que es lo que se cachea y lo
    // que devuelve esta funcion; en el grupo suelto se perdia al fundir.
    fundido.userData.relieve = relieveTramo
    fundido.userData.obstaculos = obstaculos
    // Si el principal es de Meshy su caja se mide al pedirla: el modelo llega
    // después y no ocupa lo mismo que el respaldo (el Coliseo de verdad es casi
    // el doble de ancho que el de código).
    fundido.userData.vivo = principal?.userData.aparte ? principal : null
    fundido.visible = false
    scene.add(fundido)
    bosques.set(clave, fundido)
    return fundido
  }

  // `hitosMision` son los monumentos de una ciudad concreta. Forman parte de la
  // llave del bosque: Valencia y Tarragona comparten bioma pero no paisaje.
  // `suelo`: 'parque' quita la carretera (París, el Campo de Marte).
  // La hora del día de cada región. No es adorno: el sol bajo alarga las
  // sombras por la calzada y cambia por completo la cara de un nivel, así que
  // doce destinos seguidos dejan de parecer el mismo mediodía con otra pintura.
  // El sol se mueve y cambia de fuerza; el contraluz sube donde el sol baja,
  // para que las siluetas se sigan leyendo.
  const HORAS = {
    dia: { pos: [-11, 36, 13], sol: 2.6, rim: 0.7, ambiente: 0.6, ancho: 16 },
    alto: { pos: [-4, 44, 6], sol: 3.0, rim: 0.5, ambiente: 0.75, ancho: 16 },
    // Con el sol bajo, la sombra de un soldado se va cuatro metros de lado: si
    // la caja de sombra no se ensancha con él, se corta en seco a media calzada.
    tarde: { pos: [-26, 15, 16], sol: 2.4, rim: 0.9, ambiente: 0.55, ancho: 26 },
    ocaso: { pos: [-32, 9, 12], sol: 2.0, rim: 1.15, ambiente: 0.5, ancho: 32 },
    manana: { pos: [22, 18, 14], sol: 2.3, rim: 0.85, ambiente: 0.6, ancho: 24 },
    // Las arenas del duelo: de noche, y la "luz del sol" hace de foco de estadio,
    // alto y a un lado, para que el campo se vea claro y lo de alrededor no.
    noche: { pos: [16, 34, 18], sol: 1.75, rim: 0.3, ambiente: 0.3, ancho: 20 }
  }

  // --- arenas del 1 contra 1 -----------------------------------------------------
  //
  // Hechas en Blender (herramientas/blender/) con piezas del propio juego. Se
  // cargan la primera vez que hacen falta y luego solo se enseñan o esconden.
  // Por nombre, el juego encuentra lo que tiene que moverse: el público
  // (publico_0…2, cada grupo con su ritmo) y los platillos (platillo_0…).
  const cargadorArenas = cargadorGLTF().setDRACOLoader(
    new DRACOLoader().setDecoderPath(`${import.meta.env.BASE_URL}draco/`).setDecoderConfig({ type: 'wasm' })
  )
  const arenas = new Map()
  let arenaPedida = null
  let arenaVista = null
  let vitoreo = 0
  // --- tramos que se juegan DENTRO de algo -----------------------------------
  // Un escenario no es un monumento más: se traga todo lo de alrededor —el
  // arenal, la vegetación, los cerros— y decide cuántos carriles quedan
  // abiertos. Se construye una vez y se guarda, como las arenas.
  const escenariosHechos = new Map()
  let escenarioVisto = null

  // --- modelos con la luz horneada (Madrid, 02/10) ----------------------------
  //
  // El guion de Blender calcula la luz del atardecer con Cycles y la guarda: en
  // mapas de luz (segundo juego de UV) o en el color de los vértices. Aquí esos
  // materiales pasan a ser `MeshBasicMaterial`, que no calcula luz ninguna: es
  // lo más barato que hay y se ve como el render. Lo dice el NOMBRE de la malla:
  //   luzE, luzC, luzG  → textura × mapa de luz (lugar-…-luzE.webp, etc.)
  //   vertT             → textura × color de vértice
  //   plano…            → sin luz; lo que se llama brillo-* además resplandece
  //   suelo…            → material normal del juego: recibe las sombras
  const cargadorLuz = new THREE.TextureLoader()
  const mapasDeLuz = new Map()
  function mapaDeLuz (ruta) {
    if (!mapasDeLuz.has(ruta)) {
      mapasDeLuz.set(ruta, cargadorLuz.loadAsync(ruta).then(t => {
        t.flipY = false                      // como las texturas de un .glb
        t.colorSpace = THREE.SRGBColorSpace
        t.channel = 1                        // el segundo juego de UV
        return t
      }))
    }
    return mapasDeLuz.get(ruta)
  }
  // --- lo que se MUEVE en un modelo de Blender (10/10) -------------------------
  // Isidro: «los árboles no tienen animación… el agua no se mueve». Todo esto va
  // en el sombreador, con un solo reloj: no cuesta llamadas ni geometría nueva.
  //   · el AGUA (materiales `agua-*`): dos mares de fondo que se cruzan y un
  //     rizado encima; las crestas cogen la luz del cielo (`agua.claro` en el
  //     escenario) y hacia el horizonte se vuelve una lámina de ese color;
  //   · lo que se MECE (banderas, copas de árbol): en las mallas `vert`, el alfa
  //     del color de cada vértice dice cuánto (lo pone `mecer` en horneado.py:
  //     1 = quieto). Los mapas de antes llevan todos 1 y no se mueven.
  // Hasta el 14/12 el reloj se paraba en calidad baja («se ve igual, pero quieto»), y
  // como el ajuste automático baja solo, en muchos móviles no se movía NADA (Isidro:
  // «el agua es como una foto, los árboles tampoco»). Son unas sumas por punto: se
  // mueve siempre, y `quietud` solo quita ya los adornos de más.
  const reloj = { value: 0 }
  let relojQuieto = false
  function hacerAgua (m, cfg = {}) {
    const claro = new THREE.Color(cfg.claro ?? 0xbfd8e8)
    const filo = cfg.filo ?? 0.22                 // cuánto blanquean las crestas pequeñas
    const olas = cfg.olas ?? 1                    // 1, mar abierto; un estanque, menos
    m.onBeforeCompile = sh => {
      sh.uniforms.uT = reloj
      sh.uniforms.uClaro = { value: claro }
      // De frente y a media altura: el reguero de luz cae hacia quien mira.
      sh.uniforms.uSolAgua = { value: new THREE.Vector3(...(cfg.sol ?? [0.25, 0.5, -0.83])).normalize() }
      sh.uniforms.uFilo = { value: filo }
      sh.uniforms.uOlas = { value: olas }
      sh.uniforms.uUvMetro = { value: cfg.uvMetro ?? 0 }
      sh.uniforms.uCorre = { value: cfg.corre ?? 0 }
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vMundo;')
        .replace('#include <project_vertex>', '#include <project_vertex>\nvMundo = (modelMatrix * vec4(transformed, 1.0)).xyz;')
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
varying vec3 vMundo; uniform float uT, uFilo, uOlas, uUvMetro, uCorre; uniform vec3 uClaro, uSolAgua;
float azarAgua (vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float olaAgua (vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(azarAgua(i), azarAgua(i + vec2(1.0, 0.0)), f.x), mix(azarAgua(i + vec2(0.0, 1.0)), azarAgua(i + vec2(1.0, 1.0)), f.x), f.y); }`)
        .replace('#include <map_fragment>', `
{
  vec2 p = vMundo.xz;
  float lejos = smoothstep(150.0, 3200.0, distance(cameraPosition, vMundo));
  // Cuánta agua tapa un píxel. A ras de agua y lejos son decenas de metros: una
  // ola más pequeña que eso no se dibuja, que si no los píxeles bailan a puntos.
  float tapa = max(length(dFdx(p)), length(dFdy(p)));
  // Las olas son cuatro trenes que avanzan, cada uno con su rumbo, su largo y su paso
  // (las largas, más deprisa, como en el mar). El ruido les tuerce la cresta y hace que
  // en unos sitios haya más y en otros menos: si no, parece un tejado de uralita.
  float mar = olaAgua(p * 0.028 + vec2(uT * 0.02, uT * 0.035)) - 0.5;
  float tuerce = olaAgua(p * 0.11 + vec2(-uT * 0.05, uT * 0.07)) - 0.5;
  vec2 q = p + vec2(mar * 9.0 + tuerce * 2.4, tuerce * 3.0 - mar * 5.0);
  float f1 = dot(q, vec2(0.17, 0.52)) - uT * 1.5, f2 = dot(q, vec2(-0.42, 0.86)) - uT * 2.1;
  float f3 = dot(q, vec2(0.9, 1.55)) - uT * 2.9, f4 = dot(q, vec2(-1.3, 2.7)) - uT * 3.9;
  float v1 = 1.0 - smoothstep(2.5, 7.0, tapa), v2 = 1.0 - smoothstep(1.4, 4.0, tapa);
  float v3 = 1.0 - smoothstep(0.6, 1.9, tapa), v4 = 1.0 - smoothstep(0.35, 1.1, tapa);
  float viento = 0.55 + 0.9 * (mar + 0.5);
  // La pendiente del agua hacia la cámara: es la que la aclara y la oscurece.
  float cuesta = (cos(f1) * 0.34 * v1 + cos(f2) * 0.3 * v2 + cos(f3) * 0.26 * v3 * viento + cos(f4) * 0.2 * v4 * viento) * uOlas;
  #ifdef USE_MAP
    // El dibujo del agua se menea con ellas en vez de estar pintado en el fondo; y si la
    // textura se repite (uCorre), además se la lleva la corriente.
    vec2 menea = (vec2(sin(f2) * 0.5 + sin(f3) * 0.25, sin(f1) * 0.55 + sin(f3) * 0.2) * 0.55 * uOlas * v2 + vec2(0.22, 0.4) * uT * uCorre) * uUvMetro;
    diffuseColor *= texture2D(map, vMapUv + menea);
  #endif
  diffuseColor.rgb *= 1.0 + cuesta * 0.3 + mar * 0.22 * (1.0 - smoothstep(6.0, 22.0, tapa));
  // La cresta coge la luz del cielo: un brillo corto que nace, corre y se apaga.
  float cresta = smoothstep(0.42, 0.8, cuesta + tuerce * 0.35);
  diffuseColor.rgb = mix(diffuseColor.rgb, uClaro, min(1.0, cresta * (uFilo + 0.1)) + lejos * 0.5 * (1.0 - cresta));
  // El cielo en el agua (23/12): la cara de la ola que mira de refilón lo refleja y la que
  // mira de frente deja ver el fondo. Y el centelleo del sol, a chispas que nacen y se
  // apagan con el rizo menudo; de lejos se junta en un reguero.
  vec3 ojoA = normalize(cameraPosition - vMundo);
  float rizo = (olaAgua(p * 2.3 + vec2(uT * 0.9, -uT * 0.6)) - 0.5) * v4;
  float rizo2 = (olaAgua(p * 3.1 + vec2(-uT * 0.7, uT * 1.1) + 17.0) - 0.5) * v4;
  vec2 cae = vec2(0.17, 0.52) * cos(f1) * 0.10 * v1 + vec2(-0.42, 0.86) * cos(f2) * 0.09 * v2
    + vec2(0.5, 0.86) * cos(f3) * 0.10 * v3 * viento + vec2(-0.43, 0.9) * cos(f4) * 0.08 * v4 * viento + vec2(rizo, rizo2) * 0.34;
  vec3 nAgua = normalize(vec3(-cae.x * uOlas, 1.0, -cae.y * uOlas));
  float refl = pow(1.0 - clamp(dot(nAgua, ojoA), 0.0, 1.0), 3.0);
  diffuseColor.rgb = mix(diffuseColor.rgb, uClaro, refl * 0.5 * (1.0 - lejos));
  float chispa = pow(max(dot(reflect(-ojoA, nAgua), uSolAgua), 0.0), 70.0) * smoothstep(0.35, 0.75, olaAgua(p * 1.7 + vec2(uT * 1.3, uT * 0.4)));
  diffuseColor.rgb += uClaro * chispa * 0.9 * (1.0 - lejos);
}`)
    }
    m.customProgramCacheKey = () => 'agua'
  }
  // La ROMPIENTE (14/12, Tarragona): una tira pegada a la orilla (material `rompiente`)
  // donde las olas rompen y suben por la arena. Sin textura: la u son los metros de
  // través (0 = 2,6 m arena arriba, 1 = 16 m mar adentro) y la v, decenas de metros a lo
  // largo. Dos crestas que se acercan, la espuma que dejan en encaje y la lámina que
  // sube y baja; nada a la vez a lo largo de la playa, que si no parece una persiana.
  // Lo que necesita el agua de su malla: cuánto mide un metro en su textura y si la
  // textura se repite (entonces puede correr; si es un dibujo único —un reflejo
  // pintado, la sombra de un puente— solo se menea).
  function medirAgua (o, cfg = {}) {
    const p = o.geometry.attributes.position; const uv = o.geometry.attributes.uv
    const m = o.material
    // El agua encerrada, mansa.
    const olas = cfg.olas ?? (/^(estanque|piscina|laguna|ensenada|agua-(canal|lago|estanque|pozo|charc|fuente))/.test(m.name) ? 0.55 : 1)
    if (!uv || !m.map) return { ...cfg, olas }
    const idx = o.geometry.index
    const k = new THREE.Vector3().setFromMatrixScale(o.matrixWorld)
    let metros = 0; let vueltas = 0; let lo = Infinity; let hi = -Infinity
    const n = Math.min(idx ? idx.count : p.count, 3000)
    for (let i = 0; i + 2 < n; i += 3) {
      const a = idx ? idx.getX(i) : i; const b = idx ? idx.getX(i + 1) : i + 1
      metros += Math.hypot((p.getX(a) - p.getX(b)) * k.x, (p.getY(a) - p.getY(b)) * k.y, (p.getZ(a) - p.getZ(b)) * k.z)
      vueltas += Math.hypot(uv.getX(a) - uv.getX(b), uv.getY(a) - uv.getY(b))
      for (const v of [uv.getX(a), uv.getY(a), uv.getX(b), uv.getY(b)]) { lo = Math.min(lo, v); hi = Math.max(hi, v) }
    }
    return { ...cfg, olas, uvMetro: metros > 0 ? vueltas / metros : 0, corre: cfg.corre ?? (hi - lo > 2.5 && m.map.wrapS === THREE.RepeatWrapping ? 1 : 0) }
  }
  function hacerRompiente (m, o) {
    // Dónde empieza y acaba la tira, para que la espuma se vaya apagando en las puntas en
    // vez de acabar en un corte recto.
    const uv = o.geometry.attributes.uv
    const puntas = new THREE.Vector2(Infinity, -Infinity)
    for (let i = 0; i < uv.count; i++) { puntas.x = Math.min(puntas.x, uv.getY(i) * 10); puntas.y = Math.max(puntas.y, uv.getY(i) * 10) }
    m.transparent = true
    m.depthWrite = false
    m.polygonOffset = true
    m.polygonOffsetFactor = -2
    m.polygonOffsetUnits = -2
    m.onBeforeCompile = sh => {
      sh.uniforms.uPuntas = { value: puntas }
      sh.uniforms.uT = reloj
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec2 vRomp;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvRomp = vec2(uv.x * 18.6 - 2.6, uv.y * 10.0);')
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
varying vec2 vRomp; uniform float uT; uniform vec2 uPuntas;
float azarR (vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float ruidoR (vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(azarR(i), azarR(i + vec2(1.0, 0.0)), f.x), mix(azarR(i + vec2(0.0, 1.0)), azarR(i + vec2(1.0, 1.0)), f.x), f.y); }
// Encaje: los hilos de espuma que quedan entre burbuja y burbuja.
float encajeR (vec2 p) { float a = abs(ruidoR(p) - 0.5), b = abs(ruidoR(p * 2.1 + 7.3) - 0.5);
  return 1.0 - smoothstep(0.03, 0.15, min(a, b * 1.5)); }`)
        .replace('#include <map_fragment>', `#include <map_fragment>
{
  float d = vRomp.x, s = vRomp.y;                       // metros mar adentro, metros a lo largo
  float tuerce = ruidoR(vec2(s * 0.11, 3.0)) * 2.0 + ruidoR(vec2(s * 0.37, 9.0)) * 0.7;
  float espuma = 0.0;
  // Las crestas: nacen lejos, sin espuma, y se deshacen al llegar.
  for (int i = 0; i < 2; i++) {
    float f = fract(uT * 0.085 + float(i) * 0.5 + ruidoR(vec2(s * 0.045, float(i) * 5.0)) * 0.5);
    float cresta = mix(13.5, -0.4, f) + (tuerce - 1.3) * (0.4 + 0.9 * (1.0 - f));
    float tras = d - cresta;
    float viva = smoothstep(0.12, 0.5, f) * smoothstep(0.28, 0.55, ruidoR(vec2(s * 0.09 + float(i) * 31.0, floor(uT * 0.085 + float(i) * 0.5))) + f * 0.35);
    float labio = smoothstep(-0.35, 0.0, tras) * (1.0 - smoothstep(0.1, 0.5 + 0.9 * f, tras));
    float cola = smoothstep(0.0, 0.4, tras) * (1.0 - smoothstep(0.6, 4.2, tras));
    espuma = max(espuma, viva * max(labio * (0.75 + 0.25 * ruidoR(vec2(d * 5.0, s * 5.0))), cola * 0.75 * encajeR(vec2(d * 1.1 - uT * 0.12, s * 0.8))));
  }
  // La lámina que sube por la arena: deprisa al subir y despacio al volver.
  float g = fract(uT * 0.13 + ruidoR(vec2(s * 0.06, 21.0)) * 0.8);
  float sube = g < 0.35 ? smoothstep(0.0, 0.35, g) : 1.0 - smoothstep(0.35, 1.0, g);
  float borde = mix(0.5, -1.9, sube) + (ruidoR(vec2(s * 0.5, 2.0)) - 0.5) * 1.1 + (ruidoR(vec2(s * 1.7, 5.0)) - 0.5) * 0.35;
  float dentro = smoothstep(0.0, 0.12, d - borde) * (1.0 - smoothstep(1.4, 3.6, d));
  float filo = smoothstep(-0.04, 0.05, d - borde) * (1.0 - smoothstep(0.1, 0.34, d - borde));
  float rastro = dentro * encajeR(vec2(d * 1.6 + sube * 1.4, s * 1.1)) * 0.6;
  espuma = max(espuma, max(filo * 0.9, rastro));
  float agua = dentro * 0.3;
  vec3 tinte = mix(vec3(0.42, 0.62, 0.6), vec3(0.97, 0.985, 0.98), clamp(espuma * 1.5, 0.0, 1.0));
  float a = max(espuma, agua) * (1.0 - smoothstep(12.5, 15.5, d)) * smoothstep(-2.6, -2.4, d);
  a *= smoothstep(0.0, 9.0, min(s - uPuntas.x, uPuntas.y - s) + (ruidoR(vec2(s * 0.6, d * 0.6)) - 0.5) * 4.0);
  if (a < 0.01) discard;
  diffuseColor = vec4(tinte, a);
}`)
    }
    m.customProgramCacheKey = () => 'rompiente'
  }
  function hacerMecer (m) {
    m.onBeforeCompile = sh => {
      sh.uniforms.uT = reloj
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nuniform float uT;')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
#ifdef USE_COLOR_ALPHA
  float mece = 1.0 - color.a;
  if (mece > 0.004) {
    // La racha: cruza el sitio de lado a lado, más fuerte unos segundos y casi nada
    // otros, así que los árboles se mueven uno tras otro y no todos a la vez.
    float paso = uT * 0.9 - position.x * 0.07 - position.z * 0.05;
    float racha = 0.55 + 0.3 * sin(paso * 0.8) + 0.25 * sin(paso * 0.37 + 1.3);
    // Lo que es planta (0,3 a 0,65) se va de lado cuanto más alto está, y vuelve; encima,
    // las ramas tiemblan cada una por su cuenta.
    float planta = smoothstep(0.27, 0.33, mece) * (1.0 - smoothstep(0.62, 0.68, mece));
    float alza = clamp(position.y * 0.13, 0.1, 1.15) * mece * planta;
    float va = sin(uT * 1.35 - position.x * 0.16 - position.z * 0.11);
    transformed.x += alza * (0.28 + 0.42 * va) * racha;
    transformed.z += alza * 0.22 * cos(uT * 1.1 - position.x * 0.12) * racha;
    vec3 tiembla = vec3(sin(uT * 3.1 + position.z * 1.3 + position.y * 0.9), sin(uT * 3.7 + position.x * 1.5 + position.z * 1.1), sin(uT * 2.8 + position.x * 1.2 - position.y));
    transformed += tiembla * vec3(0.16, 0.2, 0.12) * alza * (0.4 + 0.6 * racha);
    // Los barcos (flota en horneado.py, justo 0,09) suben, bajan y cabecean enteros: la
    // fase cambia tan despacio de un punto a otro que el casco no se dobla.
    if (mece > 0.075 && mece < 0.105) {
      float mar = uT * 1.25 + position.x * 0.09 + position.z * 0.07;
      float ladea = 0.045 * sin(uT * 0.95 + position.x * 0.03 + position.z * 0.04);
      transformed.y += 0.13 * sin(mar) + 0.05 * sin(mar * 1.7 + 1.0);
      transformed.x += position.y * ladea;
      transformed.z += position.y * ladea * 0.6;
      mece = 0.0;
    }
    // Lo que cuelga de un cable (farolillos, guirnaldas, papel picado) se balancea de lado,
    // entero; a ras de suelo no, que está apoyado. Los hielos, bajo cero, derivan despacio.
    if (mece > 0.105 && mece < 0.14) {
      float hielo = step(position.y, 0.0);
      float va2 = uT * mix(1.9, 0.45, hielo) + position.x * 0.33 + position.z * 0.41;
      float tanto = mix(smoothstep(0.6, 2.2, position.y) * 0.13 * (0.4 + racha), 0.22, hielo);
      transformed.x += sin(va2) * tanto;
      transformed.z += cos(va2 * 0.8 + 1.0) * tanto * 0.8;
      mece = 0.0;
    }
    // Las lonas (toldos, sombrillas, velas recogidas) están tensas: se hinchan y se aflojan.
    if (mece > 0.14 && mece < 0.27) {
      float hincha = sin(uT * 2.6 - position.x * 1.1 - position.z * 0.9) + 0.5 * sin(uT * 4.3 + position.x * 2.3 - position.z * 1.7);
      transformed.y += hincha * 0.05 * (0.3 + racha);
      transformed.x += hincha * 0.03 * (0.3 + racha);
      mece = 0.0;
    }
    // Las banderas: de 0,7 junto al palo a 1 en la punta. La onda sale del palo y crece, y
    // con la racha floja caen un poco.
    float punta = clamp((mece - 0.7) / 0.3, 0.0, 1.0);
    if (punta > 0.0) {
      float f = uT * 5.2 - punta * 7.5 + position.x * 0.2 + position.z * 0.2;
      float ala = punta * (0.45 + 0.65 * racha);
      transformed.z += sin(f) * ala * 0.3;
      transformed.x += cos(f * 0.9) * ala * 0.2;
      transformed.y += sin(f * 0.8 + 1.0) * ala * 0.1 - punta * punta * 0.35 * (1.0 - clamp(racha, 0.0, 1.0));
    }
  }
#endif`)
    }
    m.customProgramCacheKey = () => 'mece'
  }
  // Cómo se llama el agua en los modelos: `agua-*` en los nuevos, y en los de antes
  // cada uno la suya (se miró mapa a mapa: mar, rio, sena, estanque, caribe…). Ojo
  // con `marmol`, que también empieza por «mar». Un sitio con el agua HELADA lo
  // dice con `agua: false` en el escenario (el Moscova de Moscú).
  const ES_AGUA = /^(agua|mar($|-)|rio|laguna|lago|sena|estanque|ensenada|caribe|atlantico|bahia|piscina)/
  function conMovimiento (raiz, datos) {
    raiz.updateMatrixWorld(true)
    raiz.traverse(o => {
      if (!o.isMesh) return
      const m = o.material
      if (!m || m.userData.conMovimiento) return
      if (m.name.startsWith('rompiente')) {
        m.userData.conMovimiento = true
        hacerRompiente(m, o)
      } else if (datos.agua !== false && ES_AGUA.test(m.name)) {
        m.userData.conMovimiento = true
        hacerAgua(m, medirAgua(o, datos.agua))
      } else if (m.vertexColors && o.geometry.attributes.color?.itemSize === 4) {
        m.userData.conMovimiento = true
        hacerMecer(m)
      }
    })
  }
  // --- lo que mide un modelo de Blender, para lo que vuela -------------------------
  // El mundo no sabía lo alto que es un sitio hecho en Blender (su modelo llega
  // después de vestir la misión), y la nodriza y los exploradores lo atravesaban
  // (Isidro, en Río: «las naves lo atraviesan»). Al llegar el modelo se apunta, en
  // una rejilla de cuatro metros, lo más alto que hay en cada casilla: cada
  // triángulo marca TODAS las casillas que pisa su caja (con solo los vértices, un
  // muro largo dejaba el medio a cero). Lo consulta `alturaEn`.
  function rejillaDeAlturas (piezas) {
    const R = { x0: -120, z0: -160, paso: 4, nx: 60, nz: 41, h: new Float32Array(60 * 41) }
    const a = new THREE.Vector3(); const b = new THREE.Vector3(); const c = new THREE.Vector3()
    // Y aparte, el pasillo por donde vienen y se van las naves, de metro en metro:
    // con casillas de cuatro y la caja entera de cada triángulo, un cable tirante o
    // un rayo láser en diagonal tapaban la calle de arriba abajo y la nave no
    // encontraba por dónde pasar. Aquí se apuntan los puntos de verdad de cada
    // triángulo, y solo hasta `techo`: por encima no vuela.
    const P = R.pasillo = { x0: -9, z0: -134, paso: 1, nx: 18, nz: 94, techo: 24, h: new Float32Array(18 * 94) }
    const alPasillo = () => {
      if (Math.min(a.x, b.x, c.x) > 9 || Math.max(a.x, b.x, c.x) < -9 || Math.min(a.z, b.z, c.z) > -40 || Math.max(a.z, b.z, c.z) < -134) return
      if (Math.min(a.y, b.y, c.y) > P.techo) return
      const n = Math.min(200, Math.max(1, Math.ceil(Math.max(a.distanceTo(b), b.distanceTo(c), c.distanceTo(a)) / 0.8)))
      for (let s = 0; s <= n; s++) {
        for (let u = 0; u <= n - s; u++) {
          const p = s / n; const q = u / n; const r = 1 - p - q
          const y = a.y * p + b.y * q + c.y * r
          if (y > P.techo || y < 1) continue
          const i = Math.floor(a.x * p + b.x * q + c.x * r - P.x0); const j = Math.floor(a.z * p + b.z * q + c.z * r - P.z0)
          if (i >= 0 && j >= 0 && i < P.nx && j < P.nz && y > P.h[j * P.nx + i]) P.h[j * P.nx + i] = y
        }
      }
    }
    for (const raiz of piezas) {
      raiz.updateMatrixWorld(true)
      raiz.traverse(o => {
        if (!o.isMesh || !o.geometry?.attributes.position) return
        const m = o.material
        if (m?.transparent || /^(cielo|brillo-haz)/.test(m?.name ?? '') || ES_AGUA.test(m?.name ?? '')) return
        const p = o.geometry.attributes.position
        const idx = o.geometry.index
        const n = idx ? idx.count : p.count
        for (let i = 0; i < n; i += 3) {
          a.fromBufferAttribute(p, idx ? idx.getX(i) : i).applyMatrix4(o.matrixWorld)
          b.fromBufferAttribute(p, idx ? idx.getX(i + 1) : i + 1).applyMatrix4(o.matrixWorld)
          c.fromBufferAttribute(p, idx ? idx.getX(i + 2) : i + 2).applyMatrix4(o.matrixWorld)
          const alto = Math.max(a.y, b.y, c.y)
          if (alto < 1.5) continue
          alPasillo()
          const i0 = Math.max(0, Math.floor((Math.min(a.x, b.x, c.x) - R.x0) / R.paso)); const i1 = Math.min(R.nx - 1, Math.floor((Math.max(a.x, b.x, c.x) - R.x0) / R.paso))
          const j0 = Math.max(0, Math.floor((Math.min(a.z, b.z, c.z) - R.z0) / R.paso)); const j1 = Math.min(R.nz - 1, Math.floor((Math.max(a.z, b.z, c.z) - R.z0) / R.paso))
          for (let j = j0; j <= j1; j++) for (let k = i0; k <= i1; k++) if (alto > R.h[j * R.nx + k]) R.h[j * R.nx + k] = alto
        }
      })
    }
    return R
  }
  // --- solo lo que se ve desde el sitio de juego --------------------------------
  //
  // Isidro (15/12): «al empezar la partida el fondo se pone blanco o verde, parece
  // como si desaparece parte del mapa». En calidad baja —la que el ajuste
  // automático pone solo en un móvil justo— la ciudad se apagaba al acabar el
  // vuelo para no pagarla, y detrás quedaba el cielo liso: Pekín se quedaba sin
  // montañas. Apagarla no era la cuenta buena: jugando la cámara está CLAVADA en
  // su sitio, así que de una ciudad de 200.000 triángulos solo asoman unos
  // pocos. Se escogen una vez los triángulos que caen en el cuadro (con margen
  // para el temblor de la cámara y lo que mece el viento) y durante la partida
  // cada malla se dibuja solo con esos: los vértices son los mismos, cambia la
  // lista. En el vuelo vuelve la lista entera.
  const MARGEN_VISTA = 1.1
  function listaVisible (o, pv) {
    const geo = o.geometry
    const p = geo.attributes.position
    const m = new THREE.Matrix4().multiplyMatrices(pv, o.matrixWorld).elements
    // Por cada vértice, de qué lados del cuadro se sale (un bit por lado).
    const fuera = new Uint8Array(p.count)
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i); const y = p.getY(i); const z = p.getZ(i)
      const cx = m[0] * x + m[4] * y + m[8] * z + m[12]
      const cy = m[1] * x + m[5] * y + m[9] * z + m[13]
      const w = m[3] * x + m[7] * y + m[11] * z + m[15]
      const tope = w * MARGEN_VISTA + 1.5
      fuera[i] = (cx > tope ? 1 : 0) | (cx < -tope ? 2 : 0) | (cy > tope ? 4 : 0) | (cy < -tope ? 8 : 0) | (w < -1.5 ? 16 : 0)
    }
    const idx = geo.index
    const n = idx ? idx.count : p.count
    const lista = p.count > 65535 ? new Uint32Array(n) : new Uint16Array(n)
    let k = 0
    for (let i = 0; i < n; i += 3) {
      const a = idx ? idx.getX(i) : i; const b = idx ? idx.getX(i + 1) : i + 1; const c = idx ? idx.getX(i + 2) : i + 2
      if (fuera[a] & fuera[b] & fuera[c]) continue
      lista[k++] = a; lista[k++] = b; lista[k++] = c
    }
    const corta = new THREE.BufferGeometry()
    for (const [nombre, at] of Object.entries(geo.attributes)) corta.setAttribute(nombre, at)
    corta.setIndex(new THREE.BufferAttribute(lista.slice(0, k), 1))
    corta.userData = geo.userData
    if (!geo.boundingSphere) geo.computeBoundingSphere()
    corta.boundingBox = geo.boundingBox
    // La que no asoma nada, fuera del cuadro: así ni se llama a dibujarla.
    corta.boundingSphere = k ? geo.boundingSphere : new THREE.Sphere(new THREE.Vector3(0, 1e7, 0), 0)
    return corta
  }
  // `jugando`: cada malla del sitio, con solo lo que se ve. La cámara tiene que
  // estar ya en su sitio de juego. Se vuelve a escoger si cambia el tamaño.
  let jugandoYa = false
  function soloLoVisible (sitio, jugando) {
    jugandoYa = jugando
    if (!sitio?.userData.modelo || !sitio.userData.listo) return
    if (jugando) {
      camera.updateMatrixWorld()
      const pv = new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
      const clave = [camera.aspect.toFixed(3), ...camera.position.toArray().map(n => n.toFixed(1))].join()
      const rehacer = sitio.userData.vistaHecha !== clave
      sitio.userData.vistaHecha = clave
      const moviles = new Set((sitio.userData.moviles ?? []).map(mv => mv.malla))
      sitio.updateMatrixWorld(true)
      sitio.traverse(o => {
        if (!o.isMesh || o.isInstancedMesh || o.isSkinnedMesh || moviles.has(o.name) || o === asc.malla || /ascensor/.test(o.name)) return
        const entera = o.userData.entera ??= o.geometry
        if (rehacer) { o.geometry = entera; o.userData.corta?.dispose(); o.userData.corta = null }
        o.geometry = o.userData.corta ??= listaVisible(o, pv)
      })
    } else sitio.traverse(o => { if (o.userData.entera) o.geometry = o.userData.entera })
  }

  // --- el ascensor del hangar (el portaaviones de Nueva York) --------------------
  // Los alienz nacen en el hangar, bajo la cubierta, donde no se ven; pasan a la
  // plataforma cuando está ABAJO, suben con ella y salen a la cubierta cuando
  // está ARRIBA. La plataforma es una malla del modelo (`vert-ascensor`) y la
  // geometría la da la misión (`entrada.ascensor` → FIELD.ascensor).
  const asc = { y: 0, estado: 'arriba', t: 0, espera: 0, malla: null }
  const suave = k => k * k * (3 - 2 * k)

  // Solo resplandece lo de DENTRO del estadio: el halo se dibuja sin tapar con
  // lo demás, y un farol de la calle brillaría a través de los edificios.
  const RESPLANDECE = /^brillo-(focos|video|cinta)/
  function conLuzHorneada (raiz, prefijo) {
    const esperas = []
    const hechos = new Map()
    raiz.traverse(o => {
      if (!o.isMesh) return
      o.castShadow = false
      const nombre = /^(luz[A-Z]|vert|plano|suelo)/.exec(o.name)?.[1] ?? /^(luz[A-Z]|vert|plano|suelo)/.exec(o.parent?.name ?? '')?.[1]
      const viejo = o.material
      if (nombre === 'suelo') {
        apagarEmision(o)
        o.receiveShadow = true
        return
      }
      o.receiveShadow = false
      const clave = nombre + '|' + viejo.uuid
      if (!hechos.has(clave)) {
        const brillo = /^brillo/.test(viejo.name)
        const m = new THREE.MeshBasicMaterial({
          name: viejo.name,
          map: brillo ? (viejo.emissiveMap ?? viejo.map) : viejo.map,
          color: brillo && !viejo.emissiveMap && !viejo.map ? viejo.emissive : viejo.color,
          transparent: viejo.transparent,
          opacity: viejo.opacity,
          depthWrite: !viejo.transparent,
          side: viejo.side,
          // (Fuera de `vert`, un color con alfa es que ahí hay algo que se mueve.)
          vertexColors: nombre === 'vert' || o.geometry.attributes.color?.itemSize === 4,
          // La cúpula del cielo no se va con la bruma, ni tapa nada.
          fog: !/^cielo/.test(viejo.name)
        })
        if (nombre?.startsWith('luz')) {
          // El mapa guarda la mitad de la luz (para que quepa lo más brillante)
          // y el sombreador de three la divide entre π: se deshacen las dos cosas.
          // La piel de acero, un tercio más: es lo que más luz devuelve.
          m.lightMapIntensity = Math.PI * 2 * (viejo.name === 'piel' ? 1.35 : 1)
          esperas.push(mapaDeLuz(`${prefijo}-${nombre}.webp`).then(t => {
            // Filtro anisótropo: el suelo se mira muy de canto y sin él la pista
            // se emborronaba a pocos metros (auditoría de mapas, 17/12).
            t.anisotropy = ANISO()
            m.lightMap = t
            m.needsUpdate = true
          }))
        }
        if (m.map) m.map.anisotropy = ANISO()
        hechos.set(clave, m)
      }
      o.material = hechos.get(clave)
      if (RESPLANDECE.test(viejo.name)) brilla(o)
    })
    return Promise.all(esperas)
  }
  // Si el escenario se come el horizonte. Lo miran el bosque, los cerros y el
  // mobiliario de la carretera al final de `vestir`.
  let escenarioTapa = false
  // Hasta 8, lo que dé la tarjeta (en un móvil suele ser 16).
  const ANISO = () => Math.min(8, renderer.capabilities.getMaxAnisotropy())
  function ponerEscenario (nombre, fondo = null) {
    for (const [n, g] of escenariosHechos) g.visible = n === nombre
    if (nombre && !escenariosHechos.has(nombre) && ESCENARIOS[nombre]) {
      const crudo = ESCENARIOS[nombre]()
      // Fundido: el estadio son casi cuatro mil piezas entre peldanos y butacas,
      // y como grupo suelto eso es una llamada de dibujo por butaca. Fundido se
      // queda en una por material. Nada de esto se mueve, asi que no se pierde.
      const g = bake(crudo, false)
      g.userData = crudo.userData
      // El nombre también: `bake` devuelve un grupo nuevo, y sin esto no hay forma
      // de saber desde fuera qué sitio se está viendo.
      g.name = crudo.name
      // Lo de `extra` se funde APARTE y cuelga en su propio grupo: es la ciudad
      // de alrededor del estadio, que solo se enciende durante el vuelo de
      // llegada. Fundida junto con el estadio no habría forma de apagarla —
      // `bake` junta por material y mezclaría ladrillo con hormigón.
      if (crudo.userData.extra) {
        const ciudad = bake(crudo.userData.extra, false)
        ciudad.name = 'ciudad'
        ciudad.visible = false
        g.add(ciudad)
        g.userData.ciudad = ciudad
      }
      // El estadio pide no proyectar sombra (`sinSombra`): es un cajón cerrado de
      // 36 de alto y el sol del juego va bajo, así que su techo dejaba TODO el
      // graderío a oscuras. Lo que tiene que proyectar sombra son los soldados y
      // los bichos, no el decorado.
      const sombra = !crudo.userData.sinSombra
      g.traverse(o => { if (o.isMesh) { o.receiveShadow = true; o.castShadow = sombra } })
      scene.add(g)
      escenariosHechos.set(nombre, g)
      // Copos que caen (`nieva`: Vladivostok, 19/10).
      if (crudo.userData.nieva) {
        const n = nevada()
        g.add(n)
        g.userData.nevada = n
      }
      // Lluvia (`llueve`: Seattle, 02/01/2027).
      if (crudo.userData.llueve) g.add(lluvia())
      // Columnas de humo de lo que sigue ardiendo (Marsella, tras la guerra).
      if (crudo.userData.humos) {
        const h = humareda(crudo.userData.humos, crudo.userData.colorHumo)
        g.add(h)
        g.userData.humo = h
      }
      // Un banco de niebla donde nacen los alienz (`banco`: Vladivostok, Interlagos).
      if (crudo.userData.banco) g.add(bancoNiebla(crudo.userData.banco, fondo?.niebla ?? 0xdddddd))
      // Los lugares hechos en Blender traen su decorado en un .glb. Se carga una
      // vez y se cuelga dentro del grupo: llega un momento después, como las
      // arenas del duelo, y hasta entonces se ve la plaza vacía.
      if (crudo.userData.modelo) {
        const ruta = n => `${import.meta.env.BASE_URL}models/${n}`
        const esperas = []
        const montar = gltf => {
          if (crudo.userData.luz) {
            esperas.push(conLuzHorneada(gltf.scene, ruta(crudo.userData.luz)))
          } else {
            gltf.scene.traverse(o => {
              if (!o.isMesh) return
              // Solo brilla lo que se llama brillo-*: los escaparates de la
              // galería, los faroles y el oro de las agujas.
              if (!/^(foco|brillo)/.test(o.material?.name ?? '')) apagarEmision(o)
              o.receiveShadow = /suelo/.test(o.name)
              o.castShadow = false
            })
          }
          // El agua coge el color del cielo de la misión (el de su bruma) si el
          // escenario no dice otro.
          conMovimiento(gltf.scene, { agua: crudo.userData.agua ?? (fondo?.niebla != null ? { claro: fondo.niebla } : undefined) })
          return gltf.scene
        }
        // Nada se cuelga según llega: el modelo del sitio aparecía antes que sus
        // mapas de luz y que la ciudad, y la primera vez que se abría un mapa se
        // veía montarse a trozos durante medio segundo (Isidro: «se ve como va
        // cargando todo primero»). Se guarda todo aquí y entra a la vez.
        const piezas = []
        const cargas = [cargadorArenas.loadAsync(ruta(crudo.userData.modelo) + '.glb').then(gltf => { piezas.push(montar(gltf)) })]
        // El barrio de alrededor (Madrid): otro modelo, que solo se enciende
        // durante el vuelo de llegada. Si el vuelo lo pidió antes de que
        // llegara, se enciende al llegar.
        if (crudo.userData.modeloCiudad) {
          cargas.push(cargadorArenas.loadAsync(ruta(crudo.userData.modeloCiudad) + '.glb').then(gltf => {
            const ciudad = montar(gltf)
            ciudad.name = 'ciudad'
            piezas.push(ciudad)
            g.userData.ciudad = ciudad
          }))
        }
        // `listo` lo mira el vuelo de llegada para no arrancar con el mundo vacío,
        // y main.js para tapar la pantalla mientras tanto.
        g.userData.listo = false
        Promise.all(cargas).then(() => Promise.all(esperas))
          .then(async () => {
            for (const p of piezas) g.add(p)
            g.userData.alturas = rejillaDeAlturas(piezas)
            // Por dónde se anda (suelo, agua y estorbos), para el asalto final
            // y para lo que rueda por el sitio: ver `navegacion.js`.
            g.userData.medidaPisable = medirSitio(piezas, n => ES_AGUA.test(n))
            // Antes de enseñarlo, las texturas subidas a la tarjeta y los
            // sombreadores compilados: si no, el primer fotograma que los dibuja
            // se atasca y aún se ve cómo entran. La ciudad también, encendida
            // un momento solo para esto.
            const ciudad = g.userData.ciudad
            if (ciudad?.isObject3D) ciudad.visible = true
            // El relieve, el grano, el brillo y las sombras (`realces.js`). En calidad
            // baja no se monta: el móvil justo ni lo baja ni compila su sombreador.
            if (REALCES[nombre] && conRealce() && renderer.shadowMap.enabled) {
              const { crearRealce } = await import('./systems/realce.js')
              g.userData.realce = await crearRealce({ cfg: REALCES[nombre], raiz: g, renderer, scene, sun, baseUrl: import.meta.env.BASE_URL, anisotropia: ANISO() })
              if (g === escenarioVisto) g.userData.realce.poner(true)
            }
            g.traverse(o => {
              for (const m of [o.material ?? []].flat()) {
                for (const t of [m.map, m.lightMap, m.emissiveMap]) if (t) renderer.initTexture(t)
              }
            })
            if (renderer.compileAsync) await renderer.compileAsync(g, camera, scene)
            if (ciudad?.isObject3D) ciudad.visible = !!g.userData.ciudadPedida
          })
          .catch(e => console.warn('Sin modelo del lugar:', e))
          .then(() => {
            g.userData.listo = true
            // Quien se salta el vuelo antes de que llegue el sitio ya está jugando.
            if (jugandoYa && g === escenarioVisto) soloLoVisible(g, true)
          })
      }
    }
    escenarioVisto?.userData.realce?.poner(false)
    escenarioVisto = nombre ? escenariosHechos.get(nombre) ?? null : null
    // Al cambiar de escenario la ciudad se apaga siempre: solo la enciende el
    // vuelo de llegada, y solo en la historia.
    for (const [, e] of escenariosHechos) {
      e.userData.ciudadPedida = false
      if (e.userData.ciudad?.isObject3D) e.userData.ciudad.visible = false
    }
    // El campo se estrecha a lo que pida el escenario, y vuelve a los cinco
    // carriles en cuanto se sale de él.
    estrecharCampo(escenarioVisto?.userData.carriles ?? FIELD.lanes)
    // Las casillas de los carriles cerrados, fuera desde el primer momento y no
    // solo cuando se arrastra: si no, el dedo apunta ahi y el toque no hace nada.
    for (const c of slots.children) c.visible = carrilAbierto(c.userData.lane)
    // Lo de alrededor sobra: el puente va por encima del mar y un arenal a la
    // altura de la calzada lo convertiría otra vez en una carretera.
    escenarioTapa = !!escenarioVisto?.userData.tapaElMundo
    sand.visible = !escenarioTapa
    decoradoFijo.visible = !escenarioTapa
    // Hasta dónde dibuja la cámara jugando. 200 vale donde la niebla cierra antes
    // (z ≈ -130), pero un sitio que abre su niebla más lejos tiene que dibujar
    // hasta ahí, o lo de más allá de 200 se corta de golpe a medio velar y deja
    // ver el cielo liso (Isidro, en Marsella: «se ven de fondo espacios en
    // blanco»). La cúpula del cielo no escribe profundidad, así que no estorba.
    camera.far = escenarioVisto?.userData.lejos ?? 200
    // Y la cámara a su sitio, por si este escenario la pide con otro picado.
    resize()
  }

  // --- la escalera de la grada -----------------------------------------------
  //
  // Isidro: «en la arena no quiero que vengan naves, que los enemigos vengan
  // del fondo y ya, he visto que hay una escalera, quiero que vayan bajando por
  // la escalera».
  //
  // La escalera es el graderío (en el Cráter, la ladera). No se copian aquí los
  // números de los scripts de Blender —serían tres juegos de números que se
  // desincronizan en cuanto se retoque una arena—: se MIDE la malla ya cargada
  // tirando rayos hacia abajo, una sola vez, y queda una tablita de alturas.
  // Medido: 3.744 triángulos y unos 0,12 ms por rayo, así que la tabla entera
  // sale por menos de una décima de segundo al cargar la arena.
  const GRADA = {
    x0: -9, x1: 9, pasoX: 1.5,      // solo el ancho por donde se baja al campo
    z0: -88, z1: -56, pasoZ: 0.8
  }
  const rayo = new THREE.Raycaster()
  const abajo = new THREE.Vector3(0, -1, 0)
  const desde = new THREE.Vector3()

  function medirGrada (g) {
    const suelos = []
    g.traverse(o => { if (o.isMesh && /graderio|ladera/.test(o.name)) suelos.push(o) })
    if (!suelos.length) return null
    const nx = Math.round((GRADA.x1 - GRADA.x0) / GRADA.pasoX) + 1
    const nz = Math.round((GRADA.z1 - GRADA.z0) / GRADA.pasoZ) + 1
    const datos = new Float32Array(nx * nz)
    let cima = null
    let alto = null
    for (let j = 0; j < nz; j++) {
      const z = GRADA.z0 + j * GRADA.pasoZ
      for (let i = 0; i < nx; i++) {
        const x = GRADA.x0 + i * GRADA.pasoX
        // Desde bien arriba: el graderío del Coliseo sube a 11,6.
        rayo.set(desde.set(x, 60, z), abajo)
        const tocado = rayo.intersectObjects(suelos, true)
        const y = tocado.length ? tocado[0].point.y : 0
        datos[j * nx + i] = y
        // La cima es el punto MÁS ALTO del centro, no el primero que aparece:
        // el Coliseo es una escalera que sube hasta el último escalón, pero el
        // Cráter es un borde que sube y vuelve a bajar por fuera, y naciendo en
        // lo primero que se toca saldrían en la falda de fuera, de espaldas al
        // campo. Con empate (el escalón de arriba es plano) se queda el de más
        // atrás, que deja sitio para nacer.
        if (Math.abs(x) < 1.6 && y > (alto ?? 0) + 0.2) { alto = y; cima = z }
      }
    }
    return { nx, nz, datos, cima }
  }

  // Altura del graderío bajo un punto, con interpolación: los escalones se
  // siguen notando (miden 1,9 de huella y la tabla va a 0,8) pero la figura no
  // pega botes de un fotograma.
  function alturaGrada (x, z) {
    const p = arenaVista?.userData?.grada
    if (!p) return 0
    const fx = (x - GRADA.x0) / GRADA.pasoX
    const fz = (z - GRADA.z0) / GRADA.pasoZ
    if (fx < 0 || fz < 0 || fx > p.nx - 1 || fz > p.nz - 1) return 0
    const i = Math.floor(fx); const j = Math.floor(fz)
    const i2 = Math.min(i + 1, p.nx - 1); const j2 = Math.min(j + 1, p.nz - 1)
    const tx = fx - i; const tz = fz - j
    const a = p.datos[j * p.nx + i] * (1 - tx) + p.datos[j * p.nx + i2] * tx
    const b = p.datos[j2 * p.nx + i] * (1 - tx) + p.datos[j2 * p.nx + i2] * tx
    return a * (1 - tz) + b * tz
  }

  // El escalón de arriba de la arena que se esté jugando, o nada si no hay.
  const cimaGrada = () => arenaVista?.userData?.grada?.cima ?? null

  function ponerArena (nombre) {
    arenaPedida = nombre
    for (const [n, a] of arenas) if (a.grupo) a.grupo.visible = n === nombre
    arenaVista = nombre ? arenas.get(nombre)?.grupo ?? null : null
    if (!nombre || arenas.has(nombre)) return
    const a = { grupo: null }
    arenas.set(nombre, a)
    cargadorArenas.loadAsync(`${import.meta.env.BASE_URL}models/${nombre}.glb`).then(gltf => {
      const g = gltf.scene
      // Los paneles de los focos SÍ brillan; lo demás, como el resto de modelos.
      g.traverse(o => {
        if (!o.isMesh) return
        // Lo que se llama foco_… o brillo… (o su material) conserva su luz.
        if (!/^(foco_|brillo)/.test(o.name) && !/^(foco|brillo)/.test(o.material?.name ?? '')) apagarEmision(o)
        o.receiveShadow = /graderio|palco|ladera|pedestal/.test(o.name)
        o.castShadow = false
      })
      g.userData.publico = [0, 1, 2].map(i => g.getObjectByName(`publico_${i}`)).filter(Boolean)
      // El grupo está donde estaba su primer alien, no en el suelo: se guarda su
      // altura para mecerlo SUMANDO a ella.
      for (const p of g.userData.publico) p.userData.y0 = p.position.y
      g.add(destellos(g.userData.publico))
      g.userData.platillos = [0, 1].map(i => g.getObjectByName(`platillo_${i}`)).filter(Boolean)
        .map(o => ({ o, r: Math.hypot(o.position.x, o.position.z + 60), y: o.position.y, a: Math.atan2(o.position.z + 60, o.position.x) }))
      g.userData.grada = medirGrada(g)
      scene.add(g)
      a.grupo = g
      g.visible = arenaPedida === nombre
      if (g.visible) arenaVista = g
    }).catch(e => console.warn('Sin arena:', e))
  }

  // Flashes de cámara por la grada: puntos sobre las cabezas del público que se
  // encienden un instante cada uno a su ritmo. De noche es lo que dice "aquí
  // hay un estadio lleno", y cuesta una sola llamada de dibujo.
  let matDestellos = null
  function destellos (publico) {
    const pos = []
    const fase = []
    const v = new THREE.Vector3()
    // Cada grupo llega como varias mallas, una por material (tipo de alien).
    const mallas = []
    for (const g of publico) g.traverse(o => { if (o.isMesh) mallas.push(o) })
    for (const p of mallas) {
      p.updateMatrixWorld(true)
      const at = p.geometry.attributes.position
      // Vértices al azar de la mitad de arriba de cada figura: las cabezas y
      // las manos, más o menos, que es de donde sale un flash.
      for (let i = 0; i < 40; i++) {
        v.fromBufferAttribute(at, Math.floor(Math.random() * at.count)).applyMatrix4(p.matrixWorld)
        pos.push(v.x, v.y + 0.6, v.z)
        fase.push(Math.random() * 100, 0.4 + Math.random() * 1.4)
      }
    }
    const geo = new THREE.BufferGeometry()
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3))
    geo.setAttribute('fase', new THREE.Float32BufferAttribute(fase, 2))
    matDestellos = new THREE.ShaderMaterial({
      uniforms: { t: { value: 0 } },
      vertexShader: `
        attribute vec2 fase;
        uniform float t;
        varying float vLuz;
        void main () {
          float s = fract(t * fase.y * 0.23 + fase.x);
          vLuz = pow(max(0.0, 1.0 - s * 14.0), 2.0);
          vec4 mv = modelViewMatrix * vec4(position, 1.0);
          gl_PointSize = 26.0 * vLuz * (60.0 / -mv.z);
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: `
        varying float vLuz;
        void main () {
          float d = length(gl_PointCoord - 0.5);
          float a = smoothstep(0.5, 0.0, d) * vLuz;
          gl_FragColor = vec4(1.0, 0.97, 0.9, a);
        }`,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      fog: false
    })
    const puntos = new THREE.Points(geo, matDestellos)
    puntos.frustumCulled = false
    return puntos
  }

  // El público: cada grupo se mece a su ritmo, y cuando pasa algo gordo
  // (vitorear) saltan todos un rato.
  // --- el humo de lo que arde -------------------------------------------------
  //
  // Isidro, de Marsella: «añade pequeños detalles como si hubiera habido una
  // guerra en esta zona, un poco de humo…». Cada columna es una fila de bocanadas
  // que suben, engordan, se las lleva el viento y se apagan; TODAS las columnas
  // van en un solo `Points` con su sombreador (tamaño y transparencia por punto),
  // así que el humo entero es una llamada de dibujo. Lleva la niebla del juego,
  // o las columnas del fondo saldrían recortadas contra el cielo.
  // `humos`: [[x, z, ancho, alto, y0?], …] en coordenadas del juego.
  const POR_COLUMNA = 22
  let texHumo = null
  // `color`: el del humo, por escenario (`colorHumo`). El de siempre es el negro
  // de lo que arde; el de las estufas de Novosibirsk es gris claro.
  // --- un banco de niebla -----------------------------------------------------------
  // En Vladivostok y en Interlagos Isidro eligió que los alienz salieran de la
  // niebla, y para eso la niebla de la partida se cerraba a 175 m: al acabar el
  // vuelo el fondo entero se volvía blanco, o naranja, de golpe (15/12: «el fondo se
  // pone blanco o verde, parece como si desaparece parte del mapa»). Ahora la
  // partida tiene la niebla abierta de los demás mapas y la niebla es un BANCO al
  // fondo del campo: unas cuantas láminas de bruma, una detrás de otra, que se
  // espesan hacia donde nacen. Los alienz salen de ella y el resto se ve.
  // `banco`: { z: [cerca, lejos], ancho, alto, capas, alfa }.
  function bancoNiebla (b, color) {
    const g = new THREE.Group()
    g.name = 'banco-niebla'
    const capas = b.capas ?? 7
    const mat = new THREE.ShaderMaterial({
      uniforms: { color: { value: new THREE.Color(color) }, t: reloj, alfa: { value: b.alfa ?? 0.34 } },
      vertexShader: `
        varying vec2 vUv;
        varying vec3 vMundo;
        void main () {
          vUv = uv;
          vec4 m = modelMatrix * vec4(position, 1.0);
          vMundo = m.xyz;
          gl_Position = projectionMatrix * viewMatrix * m;
        }`,
      fragmentShader: `
        uniform vec3 color;
        uniform float t;
        uniform float alfa;
        varying vec2 vUv;
        varying vec3 vMundo;
        float h (vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float ruido (vec2 p) {
          vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
          return mix(mix(h(i), h(i + vec2(1.0, 0.0)), f.x), mix(h(i + vec2(0.0, 1.0)), h(i + vec2(1.0, 1.0)), f.x), f.y);
        }
        void main () {
          // Bocanadas que van de lado y se deshacen; espesa abajo y se abre arriba.
          vec2 p = vec2(vMundo.x * 0.09 + t * 0.05, vMundo.y * 0.16 + vMundo.z * 0.07);
          float n = ruido(p) * 0.6 + ruido(p * 2.3 - vec2(t * 0.07, 0.0)) * 0.4;
          float lados = smoothstep(0.0, 0.22, vUv.x) * smoothstep(1.0, 0.78, vUv.x);
          float arriba = pow(1.0 - vUv.y, 1.4);
          float a = alfa * lados * arriba * (0.45 + 0.9 * n);
          gl_FragColor = vec4(color * (0.94 + 0.12 * n), a);
        }`,
      transparent: true,
      depthWrite: false,
      fog: false
    })
    for (let i = 0; i < capas; i++) {
      const k = i / Math.max(1, capas - 1)
      const z = b.z[0] + (b.z[1] - b.z[0]) * k
      // Las de más al fondo, más anchas y más altas: tapan más de lo que hay detrás.
      const lam = new THREE.Mesh(new THREE.PlaneGeometry(b.ancho * (1 + 0.5 * k) * 2, b.alto * (1 + 0.6 * k)), mat)
      lam.position.set(0, b.alto * (1 + 0.6 * k) / 2 - 0.5, z)
      lam.raycast = () => {}
      lam.renderOrder = 2
      g.add(lam)
    }
    return g
  }

  function humareda (humos, color = 0x2c2926) {
    if (!texHumo) {
      const lienzo = document.createElement('canvas')
      lienzo.width = lienzo.height = 64
      const c = lienzo.getContext('2d')
      // Una bola blanda con grumos: tres manchas radiales que se pisan.
      for (const [x, y, r, a] of [[32, 32, 30, 0.85], [24, 28, 18, 0.5], [40, 36, 16, 0.45]]) {
        const gr = c.createRadialGradient(x, y, 0, x, y, r)
        gr.addColorStop(0, `rgba(255,255,255,${a})`)
        gr.addColorStop(1, 'rgba(255,255,255,0)')
        c.fillStyle = gr
        c.fillRect(0, 0, 64, 64)
      }
      texHumo = new THREE.CanvasTexture(lienzo)
    }
    const n = humos.length * POR_COLUMNA
    const geo = new THREE.BufferGeometry()
    const pos = new Float32Array(n * 3)
    const tam = new Float32Array(n)
    const alfa = new Float32Array(n)
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3))
    geo.setAttribute('aTam', new THREE.BufferAttribute(tam, 1))
    geo.setAttribute('aAlfa', new THREE.BufferAttribute(alfa, 1))
    const mat = new THREE.ShaderMaterial({
      uniforms: THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {
        mapa: { value: texHumo }, color: { value: new THREE.Color(color) }, escala: { value: 400 }
      }]),
      vertexShader: `
        attribute float aTam;
        attribute float aAlfa;
        uniform float escala;
        varying float vAlfa;
        varying float vAlto;
        #include <fog_pars_vertex>
        void main () {
          vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
          gl_PointSize = min(aTam * escala / -mvPosition.z, 512.0);
          gl_Position = projectionMatrix * mvPosition;
          vAlfa = aAlfa;
          vAlto = position.y;
          #include <fog_vertex>
        }`,
      fragmentShader: `
        uniform sampler2D mapa;
        uniform vec3 color;
        varying float vAlfa;
        varying float vAlto;
        #include <fog_pars_fragment>
        void main () {
          float a = texture2D(mapa, gl_PointCoord).a * vAlfa;
          if (a < 0.01) discard;
          // Negro donde arde y gris según sube y se abre (23/12): entero negro, de
          // lejos parecía un trozo de mapa sin hacer.
          vec3 c = mix(color, vec3(0.24, 0.235, 0.23), smoothstep(1.0, 16.0, vAlto));
          gl_FragColor = vec4(c * (0.75 + 0.6 * (1.0 - gl_PointCoord.y)), a * mix(0.85, 0.5, smoothstep(2.0, 14.0, vAlto)));
          #include <fog_fragment>
        }`,
      transparent: true,
      depthWrite: false,
      fog: true
    })
    const humo = new THREE.Points(geo, mat)
    humo.frustumCulled = false
    // Que no lo vean los rayos (el avión de los apoyos, el vuelo): el humo no
    // es un obstáculo.
    humo.raycast = () => {}
    const fases = Float32Array.from({ length: n }, (_, i) => (i % POR_COLUMNA) / POR_COLUMNA + Math.random() * 0.04)
    const giro = Float32Array.from({ length: n }, () => Math.random() * 6.3)
    const tamaño = new THREE.Vector2()
    humo.userData.animar = dt => {
      renderer.getDrawingBufferSize(tamaño)
      mat.uniforms.escala.value = tamaño.y * 0.5 * camera.projectionMatrix.elements[5]
      humos.forEach(([x, z, ancho, alto, y0 = 0], c) => {
        for (let k = 0; k < POR_COLUMNA; k++) {
          const i = c * POR_COLUMNA + k
          fases[i] = (fases[i] + dt * 0.055 * (14 / alto) ** 0.5) % 1
          const v = fases[i]
          // Sube frenando y el viento (hacia +x) la tumba cuanto más arriba.
          pos[i * 3] = x + Math.sin(v * 5 + giro[i]) * ancho * 0.25 + v * v * alto * 0.16
          pos[i * 3 + 1] = y0 + 0.3 + v * alto
          pos[i * 3 + 2] = z + Math.cos(v * 4 + giro[i]) * ancho * 0.2
          tam[i] = ancho * (0.9 + v * 3.2)
          alfa[i] = Math.min(1, v * 14) * (1 - v) ** 0.6
        }
      })
      geo.attributes.position.needsUpdate = true
      geo.attributes.aTam.needsUpdate = true
      geo.attributes.aAlfa.needsUpdate = true
    }
    humo.userData.animar(0)
    return humo
  }

  // --- la lluvia ---------------------------------------------------------------------
  // Hilos de agua que caen algo ladeados y, en el suelo, las salpicaduras. Todo lo mueve
  // el sombreador con el reloj común: dos llamadas y nada que calcular por fotograma.
  function lluvia () {
    const g = new THREE.Group()
    g.name = 'lluvia'
    const N = 1100
    const pos = new Float32Array(N * 6)
    const dato = new Float32Array(N * 6)   // punta (0 arriba, 1 abajo), velocidad y fase
    for (let i = 0; i < N; i++) {
      const x = (Math.random() * 2 - 1) * 30
      const z = -96 + Math.random() * 132
      const v = 15 + Math.random() * 7
      const fase = Math.random() * 26
      for (let p = 0; p < 2; p++) {
        pos.set([x, 0, z], i * 6 + p * 3)
        dato.set([p, v, fase], i * 6 + p * 3)
      }
    }
    const geo = new THREE.BufferGeometry()
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3))
    geo.setAttribute('dato', new THREE.BufferAttribute(dato, 3))
    const hilos = new THREE.LineSegments(geo, new THREE.ShaderMaterial({
      uniforms: { t: reloj },
      vertexShader: `
        attribute vec3 dato;
        uniform float t;
        varying float vA;
        void main () {
          float y = mod(dato.z - t * dato.y, 26.0) + dato.x * 0.85;
          vec3 p = vec3(position.x - y * 0.09, y, position.z);
          // De lejos, más tenues; al llegar al suelo se apagan.
          vec4 mv = modelViewMatrix * vec4(p, 1.0);
          vA = (0.42 - 0.24 * smoothstep(20.0, 110.0, -mv.z)) * mix(0.25, 1.0, dato.x) * smoothstep(0.0, 1.0, y);
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: `
        varying float vA;
        void main () { gl_FragColor = vec4(0.84, 0.89, 0.95, vA); }`,
      transparent: true,
      depthWrite: false,
      fog: false
    }))
    const M = 260
    const sitio = new Float32Array(M * 3)
    for (let i = 0; i < M; i++) sitio.set([Math.random(), Math.random(), Math.random()], i * 3)
    const geoS = new THREE.BufferGeometry()
    geoS.setAttribute('position', new THREE.BufferAttribute(sitio, 3))
    const gotas = new THREE.Points(geoS, new THREE.ShaderMaterial({
      uniforms: { t: reloj, alto: { value: 900 } },
      vertexShader: `
        uniform float t;
        uniform float alto;
        varying float vT;
        void main () {
          // Cada una vive medio segundo y renace en otro sitio.
          float c = t * 2.0 + position.z * 7.0;
          vT = fract(c);
          float n = floor(c);
          vec2 q = fract(position.xy + vec2(n * 0.618, n * 0.755));
          vec4 mv = modelViewMatrix * vec4((q.x - 0.5) * 30.0, 0.04, -68.0 + q.y * 80.0, 1.0);
          gl_Position = projectionMatrix * mv;
          gl_PointSize = (0.14 + 0.5 * vT) * alto / -mv.z;
        }`,
      fragmentShader: `
        varying float vT;
        void main () {
          // Un aro tumbado, que se abre y se va.
          vec2 p = (gl_PointCoord - 0.5) * vec2(2.0, 4.2);
          float d = length(p);
          float a = smoothstep(0.28, 0.0, abs(d - 0.72)) * (1.0 - vT) * 0.55;
          if (a < 0.02) discard;
          gl_FragColor = vec4(0.86, 0.91, 0.96, a);
        }`,
      transparent: true,
      depthWrite: false,
      fog: false
    }))
    gotas.onBeforeRender = r_ => { gotas.material.uniforms.alto.value = r_.domElement.height }
    for (const o of [hilos, gotas]) {
      o.frustumCulled = false
      o.renderOrder = 5
      o.raycast = () => {}   // ni el avión ni el dedo tropiezan con la lluvia
      g.add(o)
    }
    return g
  }

  // La nevada (19/10/2026, Vladivostok: Isidro eligió «invierno con nieve»).
  // Mil copos en una caja alrededor del campo que caen despacio, se mecen con el
  // viento y, al llegar al suelo, vuelven a salir por arriba. Un solo `Points`:
  // una llamada de dibujado.
  function nevada () {
    const N = 1400
    const CAJA = { x: 34, y0: 0, y1: 26, z0: -90, z1: 34 }
    const pos = new Float32Array(N * 3)
    const vel = new Float32Array(N)
    const fase = new Float32Array(N)
    for (let i = 0; i < N; i++) {
      pos[i * 3] = (Math.random() * 2 - 1) * CAJA.x
      pos[i * 3 + 1] = CAJA.y0 + Math.random() * (CAJA.y1 - CAJA.y0)
      pos[i * 3 + 2] = CAJA.z0 + Math.random() * (CAJA.z1 - CAJA.z0)
      vel[i] = 1.2 + Math.random() * 1.4
      fase[i] = Math.random() * 6.28
    }
    const geo = new THREE.BufferGeometry()
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3))
    // El copo: un punto blanco de bordes suaves pintado en un lienzo pequeño.
    const lienzo = document.createElement('canvas')
    lienzo.width = lienzo.height = 32
    const c = lienzo.getContext('2d')
    const grad = c.createRadialGradient(16, 16, 0, 16, 16, 16)
    grad.addColorStop(0, 'rgba(255,255,255,1)')
    grad.addColorStop(0.45, 'rgba(255,255,255,0.75)')
    grad.addColorStop(1, 'rgba(255,255,255,0)')
    c.fillStyle = grad
    c.fillRect(0, 0, 32, 32)
    const mat = new THREE.PointsMaterial({ size: 0.3, map: new THREE.CanvasTexture(lienzo), transparent: true, depthWrite: false, opacity: 0.9 })
    const copos = new THREE.Points(geo, mat)
    copos.frustumCulled = false
    copos.renderOrder = 5
    copos.userData.animar = dt => {
      const t = reloj.value
      for (let i = 0; i < N; i++) {
        let y = pos[i * 3 + 1] - vel[i] * dt
        if (y < CAJA.y0) y += CAJA.y1 - CAJA.y0
        pos[i * 3 + 1] = y
        // El viento, de lado: cada copo con su vaivén.
        pos[i * 3] += (0.6 + Math.sin(t * 0.7 + fase[i]) * 0.5) * dt
        if (pos[i * 3] > CAJA.x) pos[i * 3] -= 2 * CAJA.x
      }
      geo.attributes.position.needsUpdate = true
    }
    return copos
  }

  function animarArena (dt) {
    escenarioVisto?.userData.humo?.userData.animar(Math.min(dt, 0.1))
    escenarioVisto?.userData.nevada?.userData.animar(Math.min(dt, 0.1))
    escenarioVisto?.userData.realce?.paso(Math.min(dt, 0.1))
    reloj.value += Math.min(dt, 0.1)
    const sitio = escenarioVisto
    if (sitio && sitio.userData.listo !== false) {
      // Lo que va y viene por su cuenta (`moviles` en el escenario: una malla del
      // modelo, hasta dónde se aparta de su sitio y cuánto tarda en ir y volver).
      for (const mv of sitio.userData.moviles ?? []) {
        mv.o ??= sitio.getObjectByName(mv.malla)
        if (!mv.o) continue
        const k = Math.sin(reloj.value * 2 * Math.PI / mv.dura + (mv.fase ?? 0))
        mv.o.position.set(mv.eje[0] * k, mv.eje[1] * k, mv.eje[2] * k)
      }
      // En calidad baja, fuera lo que solo adorna (las mallas `…-extra`).
      if (sitio.userData.sinExtras !== relojQuieto) {
        sitio.userData.sinExtras = relojQuieto
        sitio.traverse(o => { if (/-extra/.test(o.name)) o.visible = !relojQuieto })
      }
    }
    const g = arenaVista
    if (!g) return
    const t = performance.now() / 1000
    vitoreo = Math.max(0, vitoreo - dt * 0.6)
    // Con el público animado, más flashes.
    if (matDestellos) matDestellos.uniforms.t.value = t * (1 + vitoreo * 2)
    g.userData.publico.forEach((p, i) => {
      const salto = Math.abs(Math.sin(t * (2.2 + i * 0.7) + i * 2.1))
      p.position.y = p.userData.y0 + salto * (0.08 + vitoreo * 0.55)
    })
    g.userData.platillos.forEach((p, i) => {
      const a = p.a + t * (0.12 + i * 0.05) * (i % 2 ? -1 : 1)
      p.o.position.set(Math.cos(a) * p.r, p.y + Math.sin(t * 0.8 + i) * 0.8, -60 + Math.sin(a) * p.r)
      p.o.rotation.y = t * 0.6
    })
  }

  // `fondo` lo trae la misión (campo `fondo` en `campana.js`) y manda sobre lo
  // que decide la región:
  //   · `ciudad: false` quita el perfil de rascacielos del horizonte,
  //   · `cerros: false` quita los montículos y las mesetas,
  //   · `terreno: 'arena'` cambia lo que hay a los lados de la calzada.
  //
  // Isidro: «hay edificios o montañas en algunas zonas de playa, o edificios al
  // fondo sin sentido». Y los había, porque todo eso se decidía por REGIÓN: el
  // mismo interruptor valía para Punta Cana y para Nueva York por ser las dos
  // «costa». Ahora la región pone el valor por defecto y cada sitio corrige el
  // suyo.
  function vestir (clave, hitosMision = [], suelo = 'carretera', tonoSuelo = null, escenario = null, fondo = null) {
    const b = BIOMAS[clave]
    const llave = clave + '|' + (hitosMision ?? []).map(h => h.join(':')).join(',') + '|' + suelo + '|' + tonoSuelo + '|' + escenario +
      '|' + (fondo ? JSON.stringify(fondo) : '')
    if (!b || llave === bioma) return
    bioma = llave
    ponerEscenario(escenario, fondo)
    // La nave estrellada tapaba justo el sitio de los monumentos.
    const estrellada = scene.getObjectByName('nave-estrellada')
    // Y tampoco dentro de un escenario: en el puente aparecia flotando sobre el mar.
    if (estrellada) estrellada.visible = !(hitosMision?.length) && !b.arena && !escenarioTapa
    // En una arena, el recinto cierra el horizonte: fuera cerros y mesetas.
    ponerArena(b.arena ?? null)
    // Los cerros y las mesetas, salvo donde el sitio es llano de verdad.
    //
    // OJO: esto se escribía en `pintables.cerro`, que es un MATERIAL, y a un
    // material no se le puede decir `visible`: la línea no hacía nada y los
    // cerros salían hasta en la playa de Punta Cana. Se apaga el grupo que los
    // contiene, que es `ridge`.
    const conCerros = (fondo?.cerros ?? true) && !b.arena && !escenarioTapa
    pintables.cerro.visible = conCerros
    pintables.meseta.visible = conCerros
    // Al fondo, la base que venimos a limpiar. El modelo sale del nombre de la
    // misión: cada sitio tiene la suya y no cambia al repetir.
    let semilla = 7
    for (const c of llave) semilla = (semilla * 31 + c.charCodeAt(0)) >>> 0
    const variante = semilla % 3
    if (!torre) {
      torre = torreAlien({
        cargar: () => cargadorArenas.loadAsync(`${import.meta.env.BASE_URL}models/torre-alien.glb`),
        respaldo: () => baseAlien(variante)
      })
      scene.add(torre)
    }
    torre.userData.vestir(variante)
    torre.visible = true
    baseVisible = torre
    // Dónde se planta. Ya no al fondo del todo: ahí estaba TAPADA.
    //
    // Isidro, 27/09/2026: «gran parte de las veces la torre que se destruye al
    // final de la partida queda oculta por algún edificio». Medido con
    // `herramientas/navegador/donde-la-base.js`, que prueba cuarenta sitios por
    // mapa contando píxeles: estaba en z = -108 y cada lugar se cierra en z = -95,
    // así que quedaba DETRÁS del decorado. De los 41 mapas, 22 la tapaban del
    // todo y solo uno la dejaba ver entera.
    //
    // El sitio bueno es z = -62 en casi todos: por delante del cierre, por detrás
    // de donde aparecen los bichos, y lo bastante abajo en la pantalla para no
    // meterse debajo del marcador de oleada. Cada lugar puede correrla a un lado
    // (`baseX`) para esquivar su monumento, y cambiar la z si le hace falta.
    baseVisible.position.z = escenarioVisto?.userData.baseZ ?? BASE_Z
    baseVisible.position.x = escenarioVisto?.userData.baseX ?? 0
    // Y su tamaño sale de la distancia, no de un número fijo: así se ve igual de
    // grande en cualquier pantalla, esté la cámara donde esté. El 1,25 es lo que
    // pidió Isidro al acercarla: «un punto más grande, no el doble».
    baseVisible.scale.setScalar(escalaDeLaBase(baseVisible.position.x, baseVisible.position.z))

    sand.material.color.setHex(b.tierra)
    road.material.color.setHex(b.asfalto)
    // Parque: fuera el asfalto y todo lo que solo existe sobre asfalto —rayas de
    // carril, baches, bordillos, vallas—; la calzada y el arenal pasan a césped.
    // Los carriles siguen estando, pero ya no se ven.
    const campo = texturaCampo(suelo)
    for (const m of soloCarretera) m.visible = !campo
    for (const m of pintables.mobiliarioVia ?? []) m.visible = !campo && !escenarioTapa
    // Dentro de un lugar las farolas las pone el lugar, con la forma que le
    // toque (fernandina en Marsella, recta en Salonica). Las del mundo se
    // apagan o saldrian dos juegos de farolas en la misma acera.
    const conFarolas = (!campo || suelo === 'adoquin' || suelo === 'losas') && !escenarioTapa
    for (const m of pintables.farolas ?? []) m.visible = conFarolas
    // Los detalles de la región, encima de lo que sea el suelo.
    const extra = b.sueloExtra
    detalleSuelo.visible = !!extra?.length
    if (extra?.length) detalleSuelo.material.map = texturaDetalle(clave, extra)
    // Un lugar que trae su propio suelo (el de Milán, hecho en Blender, con su
    // lastra y sus líneas blancas) no quiere la calzada del juego por encima.
    const sinCalzada = !!escenarioVisto?.userData.sinCalzada
    road.visible = !sinCalzada
    const meta = !!escenarioVisto?.userData.lineaMeta
    for (const m of lineaBase) m.visible = !meta
    for (const m of lineaMeta) m.visible = meta
    if (sinCalzada) detalleSuelo.visible = false
    road.material.map = campo ?? pielCarretera.map
    road.material.normalMap = campo ? null : pielCarretera.normalMap
    if (campo) road.material.color.setHex(tonoSuelo ?? COLOR_CAMPO[suelo] ?? 0xffffff)
    // El terreno de alrededor es de la región: arena solo en desierto y playa.
    const terreno = fondo?.terreno ?? b.terreno ?? 'arena'
    const tierraTex = terreno === 'arena' ? null : texturaTerreno(terreno)
    sand.material.map = tierraTex ?? pielArena.map
    sand.material.normalMap = tierraTex ? null : pielArena.normalMap
    road.material.needsUpdate = true
    sand.material.needsUpdate = true
    // Los matojos secos del borde, fuera de la playa: no crecen en la arena del mar.
    pintables.matojo.visible = suelo !== 'playa'
    pintables.raya.color.setHex(b.raya)
    pintables.bordillo.color.setHex(b.bordillo)
    // El bordillo salpicado va un escalón más oscuro que el suyo, no a un gris
    // fijo: con un color fijo, sobre el hielo quedaban manchas pardas.
    pintables.bordilloOscuro.color.setHex(b.bordillo).multiplyScalar(0.74)
    pintables.cerro.color.setHex(b.cerro)
    pintables.meseta.color.setHex(b.meseta)
    // El matojo y la piedra tiran del tono de la tierra: puestos a un color
    // fijo, en la nieve quedaban dos manchas marrones flotando en blanco.
    pintables.matojo.color.setHex(b.cerro)
    pintables.piedra.color.setHex(b.meseta)

    scene.background.setHex(fondo?.cielo ?? b.cielo)
    scene.fog.color.setHex(fondo?.niebla ?? b.niebla)
    scene.fog.near = fondo?.nieblaCerca ?? 62
    scene.fog.far = fondo?.nieblaLejos ?? 152
    // Arriba, el cielo de la región un punto más hondo; abajo, su niebla, para
    // que el horizonte no tenga costura. Una misión a otra hora que su región
    // trae los dos tonos en `fondo.cupula` ([cénit, horizonte]): en Atenas, tras
    // un vuelo entero con el cielo naranja, el horizonte de la partida salía del
    // azul claro de mediodía de Grecia. Las demás no lo traen y siguen igual.
    if (fondo?.cupula) {
      cielos.cenit.value.setHex(fondo.cupula[0])
      cielos.horizonte.value.setHex(fondo.cupula[1])
    } else {
      cielos.cenit.value.setHex(b.cielo).multiplyScalar(0.78)
      cielos.horizonte.value.setHex(b.niebla)
    }
    // El perfil de la ciudad, en el tono de los cerros de la región y un punto
    // más frío: lejos, todo tira a azul.
    perfil.visible = (fondo?.ciudad ?? CON_CIUDAD.has(clave)) && !escenarioTapa
    matPerfil.color.setHex(b.cerro).lerp(new THREE.Color(b.niebla), 0.35).multiplyScalar(0.8)
    // `fondo.sol`: el color del sol sobre soldados y alienz, que no llevan la
    // luz horneada del sitio. En un atardecer, con el sol blanco de su región
    // parecían recortados y pegados encima.
    sun.color.setHex(fondo?.sol ?? b.sol)
    cielo.color.setHex(fondo?.cielo ?? b.cielo)
    cielo.groundColor.setHex(fondo?.ambiente ?? b.ambiente)

    const hora = HORAS[fondo?.hora ?? b.hora] ?? HORAS.dia
    sun.position.set(...hora.pos)
    sun.intensity = hora.sol
    rim.intensity = hora.rim
    cielo.intensity = hora.ambiente
    sun.shadow.camera.left = -hora.ancho
    sun.shadow.camera.right = hora.ancho
    sun.shadow.camera.updateProjectionMatrix()
    // Volver a un mapa que ya estaba hecho: su realce, encima de la luz recién puesta.
    escenarioVisto?.userData.realce?.poner(true)

    for (const [k, g] of bosques) g.visible = k === llave
    // `conHitos` lo traen los lugares de `ciudades.js`: se tragan el decorado
    // de carretera igual que el puente, pero dejan el monumento de la ciudad,
    // que es lo que cierra el eje de la calle.
    const dentroDeLugar = escenarioVisto?.userData.conHitos ? escenarioVisto.userData : null
    const mio = bosques.get(llave) ?? poblar(llave, b, hitosMision, suelo, dentroDeLugar)
    // En un escenario cerrado, el decorado de carretera no pinta nada.
    mio.visible = !escenarioTapa || !!dentroDeLugar
    bosqueVisible = mio
    // El arenal se moldea al relieve del tramo que toca. Aquí y no en `poblar`,
    // que solo se ejecuta la primera vez que se ve cada bioma.
    relieve = mio.userData.relieve ?? null
    moldearArenal()
  }

  return {
    // `sun` sale fuera porque el ajuste de calidad cambia el tamaño de su mapa
    // de sombras, y ese mapa es lo más caro que hay en la escena.
    // `road` sale para el Escarbador: sus cascotes usan el material del suelo.
    renderer, scene, camera, sun, resize, slots, setSlotsVisible, resaltarSlot, vestir, road,
    animarArena,
    // La altura del terreno en un punto. Dentro del pasillo de juego es cero
    // siempre: la calzada no se toca.
    alturaSuelo,
    // La escalera de la arena: a qué altura está el graderío bajo un punto y
    // en qué z queda su escalón más alto (donde nacen los alienz del duelo).
    alturaGrada,
    cimaGrada,
    // La ciudad de alrededor del estadio: encendida durante el plano de llegada
    // y apagada el resto del tiempo (jugando estás dentro y no se ve ni una
    // ventana). Devuelve si había ciudad que encender.
    // Jugando, cada malla del sitio con solo los triángulos que entran en el cuadro.
    soloLoVisible: jugando => soloLoVisible(escenarioVisto, jugando),
    verCiudad (encendida) {
      const e = escenarioVisto
      if (!e || !(e.userData.ciudad || e.userData.modeloCiudad)) return false
      e.userData.ciudadPedida = encendida
      if (e.userData.ciudad?.isObject3D) e.userData.ciudad.visible = encendida
      return true
    },
    // Si el avión de los apoyos puede hacer esta pasada sin atravesar nada
    // (Isidro, 02/10: «no debe chocar en ningún mapa con los objetos, estadios,
    // etc.; solo se ve en mapas abiertos»). Se lanzan rayos a lo largo del
    // recorrido, por las dos puntas de las alas, contra todo lo macizo que se
    // está viendo: el sitio, el decorado, la arena y la base alien. Un sitio
    // cerrado por arriba lo dice con `sinAvion` y ni se mira.
    pasoDeAvion (puntos, ala = 3.2) {
      if (escenarioVisto?.userData.sinAvion) return false
      const macizo = []
      const visto = o => { for (let p = o; p; p = p.parent) if (!p.visible) return false; return true }
      for (const raiz of [escenarioVisto, bosqueVisible, arenaVista, baseVisible]) {
        raiz?.traverse?.(o => {
          if (o.isMesh && !o.material.transparent && !/^cielo/.test(o.material.name ?? '') && visto(o)) macizo.push(o)
        })
      }
      if (!macizo.length) return true
      const origen = new THREE.Vector3()
      const dir = new THREE.Vector3()
      for (let i = 1; i < puntos.length; i++) {
        for (const lado of [-1, 1]) {
          origen.copy(puntos[i - 1]); origen.x += lado * ala
          dir.copy(puntos[i]).sub(puntos[i - 1])
          const largo = dir.length()
          rayo.set(origen, dir.normalize())
          rayo.far = largo
          const toca = rayo.intersectObjects(macizo, false).length > 0
          rayo.far = Infinity
          if (toca) return false
        }
      }
      return true
    },
    // Si el modelo del sitio (y sus mapas de luz) ya han llegado.
    // El realce del mapa: lo que hay (o nulo), para encenderlo y
    // apagarlo en plena partida y comparar con el de siempre.
    realce: () => escenarioVisto?.userData.realce ?? null,
    escenarioListo: () => escenarioVisto?.userData.listo !== false,
    // La altura del suelo dentro del `hueco` de un escenario (el túnel de París):
    // negativa, de `-hondo` al fondo a cero en el borde de la rampa. Cero fuera.
    alturaHueco (x, z) {
      const a = FIELD.ascensor
      if (a && Math.abs(x) <= a.x + 0.6) {
        if (z < a.zFondo) return -a.hondo
        if (z < a.zBorde) return asc.y
      }
      const h = escenarioVisto?.userData.hueco
      if (!h || Math.abs(x) > h.x || z > h.zBorde) return 0
      if (z <= h.zFondo) return -h.hondo
      // Una escalinata (`peldanos`) va medio escalón por encima de la rampa: así
      // los pies quedan entre la arista y la huella, ni hundidos ni flotando.
      const medio = h.peldanos ? Math.abs(h.hondo) / h.peldanos / 2 : 0
      return -h.hondo * (h.zBorde - z) / (h.zBorde - h.zFondo) + medio
    },
    // El ascensor del hangar, cada fotograma: decide cuándo sube y cuándo baja
    // según quién espera abajo y quién va encima. Devuelve 'sube', 'arriba' o
    // 'baja' en el fotograma en que cambia, para el sonido.
    ascensor (dt, huespedes) {
      const c = FIELD.ascensor
      if (!c) return null
      let encima = 0; let abajo = 0
      for (const z of huespedes) {
        if (z.dead) continue
        if (z.zona === 1) encima++
        else if (!z.zona) abajo++
      }
      let suceso = null
      asc.t += dt
      if (asc.estado === 'arriba') {
        asc.y = 0
        // Baja a por más en cuanto se queda vacía y hay alguien esperando.
        if (!encima && abajo && asc.t > 0.4) { asc.estado = 'bajando'; asc.t = 0; suceso = 'baja' }
      } else if (asc.estado === 'bajando') {
        const k = Math.min(1, asc.t / (c.baja ?? 1.8))
        asc.y = -c.hondo * suave(k)
        if (k >= 1) { asc.estado = 'abajo'; asc.t = 0; asc.espera = 0 }
      } else if (asc.estado === 'abajo') {
        asc.y = -c.hondo
        asc.espera = encima ? asc.espera + dt : 0
        // Sube cuando va llena, cuando lleva un rato esperando o cuando ya no viene nadie más.
        if (encima && (encima >= (c.cabe ?? 7) || asc.espera > (c.espera ?? 1.8) || (!abajo && asc.espera > 0.6))) {
          asc.estado = 'subiendo'; asc.t = 0; suceso = 'sube'
        }
      } else {
        const k = Math.min(1, asc.t / (c.sube ?? 2.6))
        asc.y = -c.hondo * (1 - suave(k))
        if (k >= 1) { asc.estado = 'arriba'; asc.t = 0; asc.y = 0; suceso = 'arriba' }
      }
      asc.malla ??= escenarioVisto?.getObjectByName('vert-ascensor') ?? null
      if (asc.malla) asc.malla.position.y = asc.y
      return suceso
    },
    // Que nadie cruce una raya del ascensor cuando no toca: del hangar a la
    // plataforma solo con ella abajo, y de la plataforma a la cubierta solo con
    // ella arriba. Va DESPUÉS de todo lo que mueve a los huéspedes (su paso y los
    // empujones entre ellos), por zonas: 0 el hangar, 1 la plataforma, 2 la cubierta.
    sujetarAlAscensor (z) {
      const c = FIELD.ascensor
      const p = z.mesh.position
      z.zona ??= p.z < c.zFondo ? 0 : p.z < c.zBorde ? 1 : 2
      if (z.zona === 0 && p.z >= c.zFondo) { if (asc.estado === 'abajo') z.zona = 1; else p.z = c.zFondo - 0.01 }
      if (z.zona === 1) {
        if (p.z < c.zFondo) p.z = c.zFondo
        if (p.z >= c.zBorde) { if (asc.estado === 'arriba') z.zona = 2; else p.z = c.zBorde - 0.01 }
      }
      if (z.zona === 2 && p.z < c.zBorde) p.z = c.zBorde
    },
    reiniciarAscensor () {
      Object.assign(asc, { y: 0, estado: 'arriba', t: 0, espera: 0, malla: null })
      const m = escenarioVisto?.getObjectByName('vert-ascensor')
      if (m) m.position.y = 0
    },
    // El modelo del sitio, para las herramientas de medida.
    sitio: () => escenarioVisto,
    estadoAscensor: () => ({ estado: asc.estado, y: asc.y }),
    // En calidad baja, fuera los adornos de más (las mallas `…-extra`).
    quietud (si) { relojQuieto = !!si },
    vitorear: (fuerza = 1) => { vitoreo = Math.min(1, vitoreo + fuerza) },
    // La base del fondo de esta misión: el asalto final la hace reventar.
    baseActual: () => baseVisible,
    // La rejilla de por dónde se anda en esta misión (ver `navegacion.js`), con
    // la base alien marcada como estorbo. Nula mientras el sitio no ha llegado.
    // Se compone una vez por sitio y base; medir el modelo se hizo al cargarlo.
    pisable () {
      const de = escenarioVisto?.userData
      if (de && de.listo === false) return null
      const M = de?.medidaPisable ?? (sinModelo ??= sitioSinModelo())
      // Lo pregunta cada soldado en cada paso: si ni el sitio ni la base han
      // cambiado, la de antes (la base tiembla en el asalto: su sitio no cuenta).
      const conBase = !!baseVisible?.visible
      if (pisableHecho?.M === M && pisableHecho.base === baseVisible && pisableHecho.conBase === conBase) return pisableHecho.G
      const discos = []
      if (baseVisible?.visible) {
        const c = new THREE.Box3()
        baseVisible.updateMatrixWorld(true)
        baseVisible.traverse(o => { if (o.isMesh && !o.material.transparent) c.expandByObject(o) })
        if (!c.isEmpty()) {
          const r = Math.min(6, Math.max(1.5, Math.max(c.max.x - c.min.x, c.max.z - c.min.z) / 2))
          discos.push({ x: (c.min.x + c.max.x) / 2, z: (c.min.z + c.max.z) / 2, r })
        }
      }
      // Sin modelo, lo que el mundo sabe en cajas (vallas, árboles, monumentos).
      const cajas = M.conModelo ? [] : [...obstaculosFijos, ...(bosqueVisible?.userData.obstaculos ?? [])]
      const G = componer(M, { cajas, discos, pasillo: fieldWidth / 2 })
      G.base = discos[0] ?? null
      pisableHecho = { M, base: baseVisible, conBase, G }
      return G
    },
    // La caja del monumento de esta misión, para el vuelo de presentación.
    // Lo más alto del decorado entre dos profundidades (colinas, edificios,
    // monumentos y la base del fondo), para que lo que vuela pase por encima.
    alturaEn (zMin, zMax, xMin = -Infinity, xMax = Infinity) {
      let h = 0
      for (const lista of [obstaculosFijos, bosqueVisible?.userData.obstaculos ?? []]) {
        for (const o of lista) {
          if (o.maxZ >= zMin && o.minZ <= zMax && o.maxX >= xMin && o.minX <= xMax) h = Math.max(h, o.maxY)
        }
      }
      // Lo que mide el modelo del sitio, si es de Blender (ver `rejillaDeAlturas`).
      const R = escenarioVisto?.userData.alturas
      if (R) {
        const i0 = Math.max(0, Math.floor((xMin - R.x0) / R.paso)); const i1 = Math.min(R.nx - 1, Math.floor((xMax - R.x0) / R.paso))
        const j0 = Math.max(0, Math.floor((zMin - R.z0) / R.paso)); const j1 = Math.min(R.nz - 1, Math.floor((zMax - R.z0) / R.paso))
        for (let j = j0; j <= j1; j++) for (let k = i0; k <= i1; k++) h = Math.max(h, R.h[j * R.nx + k])
      }
      if (baseVisible?.visible) {
        // Sin el haz de luz: es transparente y sube setenta unidades, y con él en
        // la cuenta todo lo que volaba acababa por encima del encuadre.
        const c = new THREE.Box3()
        baseVisible.updateMatrixWorld(true)
        baseVisible.traverse(o => { if (o.isMesh && !o.material.transparent) c.expandByObject(o) })
        if (!c.isEmpty() && c.max.z >= zMin && c.min.z <= zMax && c.max.x >= xMin && c.min.x <= xMax) h = Math.max(h, c.max.y)
      }
      return h
    },
    // Lo mismo para las aves, entero y de una vez: lo más alto de cada casilla con el
    // decorado y la base alien incluidos. Nulo mientras el sitio no ha llegado.
    // Con `pasillo`, la rejilla fina de por donde pasan las naves.
    alturasDelCielo (pasillo = false) {
      const de = escenarioVisto?.userData
      if (!de || de.listo === false || !de.alturas) return null
      const base = pasillo ? de.alturas.pasillo : de.alturas
      const R = { ...base, h: base.h.slice() }
      const marca = (x0, x1, z0, z1, y) => {
        for (let j = Math.max(0, Math.floor((z0 - R.z0) / R.paso)); j <= Math.min(R.nz - 1, Math.floor((z1 - R.z0) / R.paso)); j++) {
          for (let i = Math.max(0, Math.floor((x0 - R.x0) / R.paso)); i <= Math.min(R.nx - 1, Math.floor((x1 - R.x0) / R.paso)); i++) R.h[j * R.nx + i] = Math.max(R.h[j * R.nx + i], y)
        }
      }
      for (const o of bosqueVisible?.userData.obstaculos ?? []) marca(o.minX, o.maxX, o.minZ, o.maxZ, o.maxY)
      if (baseVisible?.visible) {
        const c = new THREE.Box3()
        baseVisible.updateMatrixWorld(true)
        baseVisible.traverse(o => { if (o.isMesh && !o.material.transparent) c.expandByObject(o) })
        if (!c.isEmpty()) marca(c.min.x, c.max.x, c.min.z, c.max.z, c.max.y)
      }
      return R
    },
    focoMonumento: () => {
      const vivo = bosqueVisible?.userData.vivo
      if (vivo) {
        vivo.updateMatrixWorld(true)
        return new THREE.Box3().setFromObject(vivo)
      }
      return bosqueVisible?.userData.foco ?? null
    },
    vistaMonumento: () => bosqueVisible?.userData.vista ?? null,
    onResize (fn) { oyentesTam.push(fn) }
  }
}
