import * as THREE from 'three'
import { brilla, apagarEmision } from './systems/resplandor.js'
import { cargadorGLTF, enDecimales } from './gltf.js'
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js'
import { crearCuerpo, crearManosDePiezas } from './entities/cuerpo.js'
import { avancePorCiclo, amplificar } from './entities/zancada.js'
import { ATAQUES, DESCARGA, PASOS, empuje, golpe as golpeDe } from './entities/gestos.js'
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { clone as clonarConHuesos } from 'three/examples/jsm/utils/SkeletonUtils.js'
// Solo el simplificador: el paquete entero metía el codificador y el decodificador
// (ya viene de gltf.js) en el trozo común, 80 KB y cuatro wasm al arrancar.
import { MeshoptSimplifier } from 'meshoptimizer/simplifier'
import { seg as lados, CON_OCLUSION, CON_ADORNOS } from './systems/detalle.js'

// ---------------------------------------------------------------------------
// PUNTO DE CAMBIO DE MODELOS
//
// Mientras no haya modelos 3D, cada unidad se construye aquí con piezas
// articuladas que el juego anima. Cuando tengas un .glb, ponlo en public/models/
// y decláralo aquí. Ver public/models/LEEME.md.
// ---------------------------------------------------------------------------
// El cuerpo de cada soldado: un .glb con esqueleto y su propia cara.
//
// Historia corta (lo largo está en CLAUDE.md): primero fueron figuras de piezas;
// luego cuatro cuerpos de Meshy repartidos entre las nueve unidades, con chico y
// chica y una cabeza de Blender encima; el 17/10/2026 Isidro pidió que todos
// tuvieran «la calidad de Sherry» y se rehicieron en Meshy uno a uno, con cara
// realista. Eligió UN cuerpo por soldado, sin chico y chica (con los dos no
// llegaban los créditos para los de la caja), así que cada clave es un solo
// archivo y nadie se cambia de sexo en la tienda.
//
// El color de la unidad va en el chaleco y el casco, no en un brazalete: a la
// distancia a la que se juega, un brazalete no existe, y el tablero se lee por
// el color de cada pieza. La clave que no esté aquí sigue con su figura de piezas.
export const MODELS = {
  rifle: 'models/soldado-fusilero.glb',
  shotgun: 'models/soldado-escopetero.glb',
  sniper: 'models/soldado-tiradora.glb',
  flamer: 'models/soldado-ignifugo.glb',
  archer: 'models/soldado-arquero.glb',
  mortar: 'models/soldado-mortero.glb',
  gunner: 'models/soldado-ametrallador.glb',
  misil: 'models/soldado-misilera.glb',
  capitan: 'models/soldado-capitan.glb',
  // Los de la caja alienígena, con su nombre nuevo (las claves, las de antes).
  jill: 'models/soldado-valeria.glb',
  claire: 'models/soldado-carla.glb',
  ada: 'models/soldado-duke.glb',
  rebecca: 'models/soldado-rita.glb',
  sheva: 'models/soldado-shani.glb',
  // Sherry vuelve a ser la de Hunyuan3D (18/10, a petición de Isidro). El cuerpo
  // de Meshy del 17/10 («Sara») se borró el 19/10; el original sigue en
  // herramientas/revisar/meshy-soldados/.
  sherry: 'models/cuerpo-sherry-f.glb',
  // La ballestera (15/10): hecha por Isidro en Hunyuan3D, aligerada con
  // cuerpo_de_fuera.py, con los ojos repintados y el esqueleto de Meshy.
  ballestera: 'models/soldado-ballestera.glb'
}

// Chico o chica, y SIEMPRE el mismo.
//
// Antes se sorteaba en cada soldado que se construía: la carta de la tienda
// enseñaba un hombre, se pasaba la página y al volver era una mujer (Isidro,
// 05/10: «una cara que no cambie cada rato, porque a veces es un chico o a
// veces una chica; que al tocar la foto en la tienda se cambie»). Ahora cada
// unidad tiene el suyo, el jugador lo cambia tocando la figura en la tienda y
// se guarda en el aparato. Por eso las dos casillas de cada fila de `MODELS`
// son siempre [chica, chico]: el Mortero y la Misilera sorteaban entre dos
// hombres y no tenían chica que enseñar.
const CLAVE_SEXO = 'alienz-sexo-v1'
// Desde el 17/10 cada uno es quien es (un cuerpo por soldado): lo que diga aquí
// manda, aunque el aparato guarde otra cosa de cuando se podía cambiar. Sirve
// para la voz. Duke (`ada`) es chico.
const SEXO_DE_SERIE = { archer: 1, rifle: 1, shotgun: 1, sniper: 0, flamer: 1, gunner: 1, misil: 0, mortar: 1, capitan: 1, ada: 1 }
function sexosGuardados () {
  try { return JSON.parse(localStorage.getItem(CLAVE_SEXO)) ?? {} } catch { return {} }
}
// 0 = chica, 1 = chico.
export function sexoDe (key) {
  if (!dosSexos(key)) return SEXO_DE_SERIE[key] ?? 0
  const v = sexosGuardados()[key]
  return v === 0 || v === 1 ? v : (SEXO_DE_SERIE[key] ?? 1)
}
// Si la unidad tiene las dos versiones. Las de la caja alienígena, no: son quien son.
export const dosSexos = key => Array.isArray(MODELS[key])
export function cambiarSexo (key) {
  if (!dosSexos(key)) return null
  const todos = sexosGuardados()
  todos[key] = sexoDe(key) ? 0 : 1
  try { localStorage.setItem(CLAVE_SEXO, JSON.stringify(todos)) } catch { /* sin almacén no se guarda: sale el de serie */ }
  return todos[key]
}

const loader = cargadorGLTF()
const cache = new Map()

// El .glb entero, no solo la escena: los modelos con esqueleto traen las
// animaciones aparte y se pierden si uno se queda con `gltf.scene`.
async function cargarGLTF (url) {
  // Se apaga la luz propia al cargar, UNA vez: las copias de cada figura
  // comparten los materiales del original, así que basta con tocar este.
  if (!cache.has(url)) cache.set(url, loader.loadAsync(url).then(g => { apagarEmision(g.scene); return g }))
  return cache.get(url)
}

// Bajar de fondo, uno detrás de otro, los cuerpos de quien puede salir en esta
// partida (18/10/2026). Desde que los retratos vienen hechos ya no se baja
// ningún soldado al arrancar, así que el primero de cada tipo tardaba en salir
// lo que tardara su modelo (dos megas) en bajar. Uno cada vez, para no quitarle
// la red al mapa, que es lo que hace falta antes.
export async function precargarSoldados (claves) {
  for (const k of claves) {
    const url = Array.isArray(MODELS[k]) ? MODELS[k][sexoDe(k)] : MODELS[k]
    if (url) await cargarGLTF(url).catch(() => null)
  }
}

async function loadModel (url) {
  const gltf = await cargarGLTF(url)
  // `clone(true)` de three NO sirve para mallas con esqueleto: copia los huesos
  // pero deja a la malla clonada apuntando al esqueleto del ORIGINAL, así que
  // todas las copias se mueven a la vez. `SkeletonUtils` rehace el vínculo.
  const copia = clonarConHuesos(gltf.scene)
  copia.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true } })
  return copia
}

// Un mando a distancia para un hueso.
//
// El bucle de `soldier.js` posa brazos y piernas en CADA fotograma: el encare,
// el retroceso del disparo, la respiración, el reparto del peso de una pierna a
// otra, los gestos. Todo eso es lo que hace que un soldado parezca vivo, y está
// escrito contra la figura de piezas: escribe ángulos absolutos en `rotation.x`
// de un miembro que arranca sin girar.
//
// A un hueso de verdad no se le puede escribir así. Viene con su orientación de
// reposo, que es un giro cualquiera en los tres ejes, y meterle un `rotation.x`
// absoluto lo arranca de sitio: el brazo sale del hombro mirando a otra parte.
//
// Así que el bucle escribe en un mando —un objeto suelto que empieza a cero— y
// al final del fotograma lo que haya escrito se aplica al hueso COMO DESVÍO
// sobre su reposo. El juego sigue sin saber que hay huesos, y el soldado de
// Meshy recupera todo lo que hacía el de piezas.
// Bajar los brazos de la pose A.
//
// La figura se pide en pose A —brazos abiertos como una letra A— porque es lo
// que el montador de esqueletos necesita para reconocer dónde acaba el torso y
// empieza el brazo. Pero el bucle del juego posa desde una figura con los
// brazos CAÍDOS, y sus ángulos son pequeños: medio radián arriba o abajo del
// costado. Sumados sobre una pose A, los soldados se quedaban en cruz, con las
// manos en alto y el fusil apuntando al cielo.
//
// Así que al reposo del hueso se le encadena esta corrección, y a partir de ahí
// el juego escribe como si la figura tuviera los brazos donde siempre.
const _aux = new THREE.Quaternion()
const _eje = new THREE.Vector3(0, 0, 1)
function bajarBrazo (signo) {
  // 0,95 está medido probando: por debajo quedan en cruz y por encima se pasan
  // de largo y VUELVEN a subir por el otro lado. No es un número redondo porque
  // el reposo del que parte no es redondo.
  return _aux.clone().setFromAxisAngle(_eje, signo * 0.95)
}

// Cuánto del giro escrito llega al hueso.
//
// El bucle está calibrado contra la figura de piezas, donde un miembro es un
// pivote corto con una caja colgando y un radián de hombro se lee como un gesto.
// En un esqueleto de verdad, ese mismo radián son cincuenta y siete grados de
// brazo entero y el soldado manotea: quieto y sin nadie a tiro, el hombro
// izquierdo se iba de -0,54 a +1,0 en medio segundo, que son los gestos de
// reposo —estirarse, mirar atrás— gritando.
//
// No se tocan los gestos: se atenúa al entregar. Así el bucle sigue siendo uno
// solo para las dos clases de figura y cada una recibe lo que le sienta bien.
// El brazo es el que más baja porque es el que más se ve; las piernas aguantan
// más porque el ciclo de andar necesita zancada para leerse.
const GANANCIA = { hombro: 0.42, codo: 0.55, pierna: 0.7, cabeza: 0.45, mano: 0.4 }

function mandoDeHueso (hueso, huesoLower, ajuste = null, gan = 1, ganLower = 1) {
  const nudo = new THREE.Object3D()
  const lower = new THREE.Object3D()
  nudo.add(lower)
  nudo.userData.lower = lower
  nudo.userData.restBend = 0
  if (hueso) {
    nudo.userData.hueso = hueso
    const reposo = hueso.quaternion.clone()
    if (ajuste) reposo.multiply(ajuste)
    nudo.userData.reposo = reposo
    nudo.userData.ganancia = gan
  }
  if (huesoLower) {
    lower.userData.hueso = huesoLower
    lower.userData.reposo = huesoLower.quaternion.clone()
    lower.userData.ganancia = ganLower
  }
  return nudo
}

// Envolver un modelo con esqueleto en la forma que el juego espera.
// Cuelga `pieza` de un hueso anulando su escala y su giro de reposo: dentro se
// construye en unidades de mundo, con +Y arriba y el soldado mirando a -Z (la
// espalda queda en +Z), y a partir de ahí sigue al hueso.
function colgarDeHueso (hueso, pieza) {
  hueso.updateWorldMatrix(true, false)
  const p = new THREE.Vector3()
  const q = new THREE.Quaternion()
  const e = new THREE.Vector3()
  hueso.matrixWorld.decompose(p, q, e)
  const grupo = new THREE.Group()
  grupo.quaternion.copy(q).invert()
  grupo.scale.setScalar(1 / e.x)
  grupo.add(pieza)
  hueso.add(grupo)
  return grupo
}

// --- las cabezas de Blender (05/10 – 17/10) -----------------------------------------
// Hasta el 17/10 a los soldados se les quitaba la cabeza del cuerpo y se les
// colgaba una hecha en Blender (`herramientas/blender/cabezas.py`). Desde que
// todos se rehicieron en Meshy con su propia cara realista no la lleva nadie, y
// el 19/10 (Isidro: «limpiar y dejarlo ordenado») se quitó el código y los
// modelos `cabeza-*.glb`. Están en el historial de git si alguna vez vuelven.


// La versión LIGERA de un cuerpo, para la partida.
//
// 17/10/2026: los soldados rehechos en Meshy traen 13.000 triángulos (menos, y
// la cara se rompe de cerca: el «bigote» de la ballestera en la tienda). Medido
// con `guion-tropa.mjs`: quince en el campo suben el dibujo de 86.000 a 362.000
// triángulos, porque cada uno se dibuja dos veces (la figura y su sombra). En la
// partida una figura mide unos 60 píxeles y con 6.000 se ve igual, así que al
// cargarla se escogen los triángulos que cuentan (meshoptimizer, lo mismo que
// `simplificar.mjs`) y se guarda una geometría que COMPARTE los vértices, la
// textura y los pesos con la entera: solo cambia la lista de triángulos. La
// tienda, las fotos y los retratos siguen con la entera.
const TRIANGULOS_LIGERO = 6000
const ligeras = new WeakMap()
async function cuerpoLigero (geo) {
  if (ligeras.has(geo)) return ligeras.get(geo)
  const promesa = (async () => {
    if (!geo.index || geo.index.count / 3 <= TRIANGULOS_LIGERO) return geo
    await MeshoptSimplifier.ready
    const pos = geo.attributes.position
    const posiciones = new Float32Array(pos.count * 3)
    for (let i = 0; i < pos.count; i++) { posiciones[i * 3] = pos.getX(i); posiciones[i * 3 + 1] = pos.getY(i); posiciones[i * 3 + 2] = pos.getZ(i) }
    // Las costuras de la textura parten los vértices; sin `Permissive` no se
    // juntan nunca y de 13.000 no se baja (los de Meshy tienen cientos de
    // islas). Con él sí, pero entonces hay que darle también la UV: si no,
    // junta vértices de dos islas y la textura se emborrona a manchas.
    const uv = geo.attributes.uv
    const uvs = new Float32Array(pos.count * 2)
    for (let i = 0; i < pos.count; i++) { uvs[i * 2] = uv.getX(i); uvs[i * 2 + 1] = uv.getY(i) }
    const [menos] = MeshoptSimplifier.simplifyWithAttributes(Uint32Array.from(geo.index.array), posiciones, 3, uvs, 2, [6, 6], null, TRIANGULOS_LIGERO * 3, 0.08, ['Permissive'])
    const ligera = new THREE.BufferGeometry()
    for (const [nombre, atributo] of Object.entries(geo.attributes)) ligera.setAttribute(nombre, atributo)
    ligera.setIndex(new THREE.BufferAttribute(pos.count > 65535 ? menos : Uint16Array.from(menos), 1))
    ligera.boundingBox = geo.boundingBox
    ligera.boundingSphere = geo.boundingSphere
    return ligera
  })()
  ligeras.set(geo, promesa)
  return promesa
}

async function armarPersona (key, spec, urls, ligero = false) {
  const url = Array.isArray(urls) ? urls[sexoDe(key)] : urls
  const gltf = await cargarGLTF(url)
  const cuerpo = await loadModel(url)
  if (ligero) {
    const pieles = []
    cuerpo.traverse(o => { if (o.isSkinnedMesh) pieles.push(o) })
    for (const p of pieles) p.geometry = await cuerpoLigero(p.geometry)
  }
  // Un modelo de fuera que viene posado y con el arma en la mano (`estatua`: la
  // prueba de Sherry). No se puede repartir entre los huesos, así que se dibuja
  // tal cual, quieto, en vez de la malla del esqueleto: pegado a un hueso
  // salía girado de lado en cuanto el soldado se ponía a apuntar. La malla está
  // en el espacio del modelo en reposo, que es el de la raíz.
  let quieta = null
  if (spec.estatua) {
    let piel = null
    cuerpo.traverse(o => { if (!piel && o.isSkinnedMesh) piel = o })
    if (piel) {
      quieta = new THREE.Mesh(piel.geometry, piel.material)
      quieta.name = 'estatua'
      quieta.castShadow = true
      quieta.receiveShadow = true
      cuerpo.add(quieta)
      piel.visible = false
    }
  }

  const g = new THREE.Group()
  const figure = new THREE.Group()
  g.add(figure)
  figure.add(cuerpo)
  // Al apuntar, `cuerpo.js` pone la figura de medio lado (la postura de tiro) y
  // el esqueleto lo compensa; una estatua no tiene con qué, y se quedaba
  // mirando a un costado. Deshace ese giro justo antes de dibujarse.
  if (quieta) {
    quieta.onBeforeRender = () => {
      quieta.rotation.y = -figure.rotation.y
      quieta.updateMatrixWorld()
    }
  }

  // Meshy monta el esqueleto con la cara hacia +Z; el juego mira hacia -Z, que
  // es de donde bajan los huéspedes. Media vuelta o el soldado dispara a su
  // propia base.
  cuerpo.rotation.y = Math.PI

  // A la altura del juego. La figura procedural mide 1,7 y todo está medido
  // contra eso: los carriles, la cámara, la barra de vida.
  // Se mide por los HUESOS, no por la caja envolvente.
  //
  // `Box3.setFromObject` no sirve con una malla de esqueleto: coge la caja de la
  // geometría, que está en pose de reposo y en las unidades del montador, y la
  // multiplica por la matriz del nodo. El resultado no tiene que ver con lo que
  // se ve. Midiendo así, la figura entraba en el tablero midiendo 140 y tapaba
  // la pantalla entera.
  //
  // Los huesos sí llevan su transformación de verdad, y el esqueleto trae uno
  // llamado `head_end` justo en la coronilla y otro en la punta del pie. La
  // distancia entre esos dos ES la altura del personaje.
  const hueso = nombre => { let h = null; cuerpo.traverse(o => { if (!h && o.name === nombre) h = o }); return h }
  cuerpo.updateWorldMatrix(true, true)

  const arriba = hueso('head_end') ?? hueso('Head')
  const abajo = hueso('LeftToeBase') ?? hueso('LeftFoot')
  let alto = 0
  const pa = new THREE.Vector3(); const pb = new THREE.Vector3()
  if (arriba && abajo) {
    arriba.getWorldPosition(pa)
    abajo.getWorldPosition(pb)
    alto = pa.y - pb.y
  }
  if (alto > 0.01) {
    // El hueso de la coronilla no llega al alto del casco: se compensa un poco o
    // los soldados salen medio palmo bajos respecto a los procedurales.
    cuerpo.scale.multiplyScalar(1.7 / (alto * 1.06))
    cuerpo.updateWorldMatrix(true, true)
    abajo.getWorldPosition(pb)
    cuerpo.position.y -= pb.y              // los pies al suelo, no al centro
    cuerpo.updateWorldMatrix(true, true)
  }

  // --- el arma, colgada de la mano -------------------------------------------
  // Las figuras salen sin arma a propósito: el juego ya construye cada arma
  // pieza a pieza, con su cañón que se calienta y su puerto de casquillos, y así
  // el mismo cuerpo sirve para las siete unidades.
  let mano = null
  cuerpo.traverse(o => { if (!mano && o.name === 'RightHand') mano = o })
  // El lanzallamas de Blender tiene que haber llegado antes de montar el arma.
  if (key === 'flamer') await lanzallamasListo
  // Las de la caja alienígena llevan el arma de otra unidad (`arma` en config.js):
  // de ahí salen el modelo y, más abajo, cómo la agarra el cuerpo.
  const claveArma = spec.arma ?? key
  const arma = buildWeapon(claveArma, spec)
  // El arma ya no cuelga de la mano: va en la figura y la coloca `cuerpo.js`
  // cada fotograma, y son las manos las que van a ella. Colgada de la mano
  // apuntaba adonde cayera el brazo, no adonde miraba el soldado.
  figure.add(arma)
  arma.position.set(0.2, 1.26, -0.42)
  // Un modelo que ya trae su arma fundida (la prueba de Sherry): la del juego
  // sigue ahí —de ella salen la bala y el fogonazo— pero no se dibuja.
  if (spec.sinArma) arma.traverse(o => { if (o.isMesh) o.visible = false })

  // (El Arquero ya no se viste por código: desde el 10/10 su cuerpo de Meshy trae
  // la capucha, la esclavina, el cuero y el carcaj de la lámina de Isidro.)
  // Al del lanzallamas, la mochila de bombonas colgada del pecho: es lo que más
  // se ve, porque la cámara mira a los soldados por la espalda.
  if (key === 'flamer' && lanzallamas) {
    const pecho = hueso('Spine') ?? hueso('Spine01')
    if (pecho) {
      const mochila = copiaConGeometria(lanzallamas.bombonas)
      mochila.position.set(0, -0.1, 0.07)
      colgarDeHueso(pecho, mochila)
    }
  }

  g.add(contactShadow(0.85))

  // Los nombres son los del montador de esqueletos, que usa la convención de
  // siempre: hombro y antebrazo, muslo y tibia.
  g.userData.limbs = {
    // Los signos están medidos sobre el esqueleto, no deducidos: el brazo se
    // extiende por su +Y local y gira sobre Z, y el rig no es simétrico —al
    // izquierdo lo baja el giro positivo y al derecho el negativo—. Con los
    // signos cambiados los soldados salían en cruz, apuntando al cielo.
    armL: mandoDeHueso(hueso('LeftArm'), hueso('LeftForeArm'), bajarBrazo(1), GANANCIA.hombro, GANANCIA.codo),
    armR: mandoDeHueso(hueso('RightArm'), hueso('RightForeArm'), bajarBrazo(-1), GANANCIA.hombro, GANANCIA.codo),
    legL: mandoDeHueso(hueso('LeftUpLeg'), hueso('LeftLeg'), null, GANANCIA.pierna, GANANCIA.pierna),
    legR: mandoDeHueso(hueso('RightUpLeg'), hueso('RightLeg'), null, GANANCIA.pierna, GANANCIA.pierna)
  }
  g.userData.head = mandoDeHueso(hueso('Head'), null, null, GANANCIA.cabeza)
  // El arma cuelga del hueso de la mano, así que es la mano la que la mueve.
  //
  // Aquí estaba lo de "corren con el arma levantada y disparan sin moverse":
  // el bucle escribe en `weapon` el retroceso de cada disparo y la bajada del
  // arma al andar —`rotation.x = 0.06 + relax * 0.75`, que es el cañón cayendo
  // al suelo cuando no hay a quién apuntar—, y ese mando no iba a ninguna parte.
  // Enganchado a la mano, el arma vuelve a caer al cruzar el descampado y a dar
  // la patada al disparar.
  g.userData.weapon = mandoDeHueso(hueso('RightHand'), null, null, GANANCIA.mano)
  // El reposo del que parte el bucle. Para la figura de piezas son ángulos
  // absolutos; aquí son DESVÍOS sobre la pose del esqueleto, así que los
  // números son otros, pero el papel es el mismo: la postura a la que vuelve
  // el soldado cuando no está haciendo nada.
  //
  // Los codos no van a cero. Con los brazos estirados el fusil queda colgando
  // de una mano a la altura de la cadera; lo que sujeta un arma al pecho es el
  // codo doblado, y de ahí sale además el sitio por donde el bucle mete el
  // retroceso y la recarga.
  g.userData.rest = {
    arm: { armL: 0.1, armR: 0 }, leg: { legL: 0, legR: 0 },
    armBend: { armL: 0.85, armR: 1.05 }, legBend: { legL: 0, legR: 0 },
    armRoll: { armL: 0, armR: 0 },
    // El arma la lleva la mano: no hay posición que fijar, solo giro.
    weaponRest: new THREE.Vector3(0, 0, 0), headY: 1.66
  }
  // Estos SÍ son los de verdad: se leen por matriz de mundo al disparar, así que
  // siguen a la mano sin que nadie los mueva a mano.
  const fogonazo = montarFogonazo(arma)
  arma.add(fogonazo)
  g.userData.flash = fogonazo
  g.userData.canon = arma.userData.canon ?? null
  g.userData.puerto = arma.userData.puerto ?? null
  if (g.userData.canon) brilla(g.userData.canon)

  g.userData.figure = figure
  g.userData.stance = 0
  g.userData.headYaw = 0
  g.userData.build = 1
  g.userData.animado = true
  g.userData.clips = gltf.animations ?? []
  // Ciclo de andar del modelo + arma al hombro por cinemática inversa. Si al
  // esqueleto le faltara algún hueso, `null` y sigue el sistema de mandos.
  g.userData.cuerpo = mano ? crearCuerpo({ figure, cuerpo, arma, key: claveArma, clips: g.userData.clips }) : null
  return g
}

// --- utilidades -------------------------------------------------------------

const matCache = new Map()
// Metalicidad 0 por defecto: tela, piel, cuero, lino, trapos, hueso y carne no
// son metales. Con 0.05 de fondo, todo lo orgánico cogía un reflejo que no le
// toca y se ensuciaba el color.
function mat (color, rough = 0.5, metal = 0) {
  const key = `${color}-${rough}-${metal}`
  if (!matCache.has(key)) {
    matCache.set(key, new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal }))
  }
  return matCache.get(key)
}

// Material que emite luz propia. Lo que brilla en los huéspedes es la espora,
// no un reflejo: sin emisión se vería como pintura verde y no como algo vivo.
function glow (color, intensity = 1.4) {
  const key = `glow-${color}-${intensity}`
  if (!matCache.has(key)) {
    matCache.set(key, new THREE.MeshStandardMaterial({
      color, emissive: color, emissiveIntensity: intensity, roughness: 0.35, metalness: 0
    }))
  }
  return matCache.get(key)
}

const geoCache = new Map()
function geo (key, make) {
  if (!geoCache.has(key)) geoCache.set(key, make())
  return geoCache.get(key)
}

// Todas las primitivas pasan sus divisiones por `lados()`, que las recorta según
// el detalle elegido. Se recorta AQUÍ y no en cada figura porque así ninguna
// pieza nueva se olvida de hacerlo, y porque el número recortado entra en la
// clave de caché.
const box = (w, h, d, r = 0.02, s = 2) => {
  const v = lados(s, 1)
  return geo(`rb${w},${h},${d},${r},${v}`, () => new RoundedBoxGeometry(w, h, d, v, Math.min(r, w / 2.05, h / 2.05, d / 2.05)))
}

const cap = (r, len, cs = 5, rs = 12) => {
  // La cápsula gasta anillos x radios: recortar los dos multiplica el ahorro.
  const a = lados(cs, 2); const b = lados(rs, 5)
  return geo(`c${r},${len},${a},${b}`, () => new THREE.CapsuleGeometry(r, len, a, b))
}
const ball = (r, w = 14, h = 10) => {
  const a = lados(w, 5); const b = lados(h, 4)
  return geo(`s${r},${a},${b}`, () => new THREE.SphereGeometry(r, a, b))
}
const tube = (rt, rb, h, s = 10) => {
  const v = lados(s, 5)
  return geo(`y${rt},${rb},${h},${v}`, () => new THREE.CylinderGeometry(rt, rb, h, v))
}
// Perfil girado: sirve para torsos, cascos y cualquier volumen orgánico que no
// se pueda sacar de una cápsula.
//
// El orden de los puntos decide hacia dónde miran las caras. Un perfil escrito
// de arriba abajo sale con las normales hacia dentro y la pieza se vuelve
// invisible desde fuera — así se perdieron los cascos, que estaban ahí pero
// renderizados del revés. Se normaliza aquí para que dé igual cómo se escriba.
const lathe = (key, pts, s = 16) => {
  const v = lados(s, 6)
  return geo(`l${key},${v}`, () => {
    const ordered = pts[0][1] > pts[pts.length - 1][1] ? [...pts].reverse() : pts
    return new THREE.LatheGeometry(ordered.map(([x, y]) => new THREE.Vector2(x, y)), v)
  })
}

const shade = (hex, f) => new THREE.Color(hex).multiplyScalar(f).getHex()
const jitterColor = (hex, amount) => {
  const c = new THREE.Color(hex)
  c.offsetHSL((Math.random() - 0.5) * amount, (Math.random() - 0.5) * amount, (Math.random() - 0.5) * amount * 0.6)
  return c.getHex()
}

// Materiales gemelos que leen el color por vértice. No se puede activar
// `vertexColors` en el material compartido: lo usan también mallas sueltas sin
// ese atributo, y una malla con vertexColors y sin colores se dibuja en negro.
const conAO = new Map()
function materialAO (base) {
  if (!conAO.has(base)) {
    const m = base.clone()
    m.vertexColors = true
    conAO.set(base, m)
  }
  return conAO.get(base)
}

// Oclusión cocida en los vértices.
//
// La luz del sol y el mapa de sombras resuelven la sombra que una figura
// proyecta sobre el suelo, pero no la que se hace a sí misma: el hueco bajo el
// casco, la axila, la juntura de la coraza, el sitio donde la mochila se apoya
// en la espalda. Sin eso todo queda igual de iluminado y las figuras se leen
// como plástico moldeado de una pieza.
//
// El truco es que estas figuras están hechas de primitivas que SE SOLAPAN: allí
// donde dos piezas se meten una dentro de otra hay, por definición, un rincón.
// Así que en vez de trazar rayos —que a la carga costaría segundos— se mide,
// para cada vértice, dentro de cuántas otras piezas cae. Cuantas más, más
// oscuro. Sale gratis en marcha: es un atributo más de la geometría.
const AO_FUERZA = 0.55       // cuánto llega a oscurecer un rincón cerrado
const AO_MARGEN = 0.035      // holgura: los vértices justo fuera también cuentan

function cocerAO (geos, esferas) {
  for (const { g, i: propia, esfera } of geos) {
    // Si la geometría ya trae color propio —el degradado de la sombra de
    // contacto, por ejemplo— se respeta: pisarlo la volvería un disco opaco.
    if (g.attributes.color) continue

    // Solo las piezas que de verdad tocan a esta. Sin este filtro cada vértice
    // se comparaba con las noventa piezas del soldado: cinco millones y medio de
    // distancias por figura, decenas de milésimas cada vez que se coloca una.
    // Una pieza que ni siquiera roza la esfera de esta no puede ocluirla.
    const cerca = []
    for (let e = 0; e < esferas.length; e++) {
      if (e === propia) continue
      const o = esferas[e]
      const dx = o.x - esfera.x, dy = o.y - esfera.y, dz = o.z - esfera.z
      const alcance = o.r + AO_MARGEN + esfera.r / 0.72   // el radio real, sin encoger
      if (dx * dx + dy * dy + dz * dz < alcance * alcance) cerca.push(o)
    }
    const pos = g.attributes.position
    // Si la pieza ya trae color por vértice —el suyo, metido por `bake` para
    // poder fundirla con las demás— la oclusión lo MULTIPLICA en vez de pisarlo.
    const previo = g.getAttribute('color')
    const col = new Float32Array(pos.count * 3)
    if (!cerca.length) {
      if (previo) col.set(previo.array)
      else col.fill(1)
      g.setAttribute('color', new THREE.BufferAttribute(col, 3))
      continue
    }
    for (let v = 0; v < pos.count; v++) {
      const x = pos.getX(v), y = pos.getY(v), z = pos.getZ(v)
      let dentro = 0
      for (let e = 0; e < cerca.length; e++) {
        const s = cerca[e]
        const dx = x - s.x, dy = y - s.y, dz = z - s.z
        const r = s.r + AO_MARGEN
        const d2 = dx * dx + dy * dy + dz * dz
        if (d2 >= r * r) continue
        // Suave: en el centro de la otra pieza ocluye del todo, en el borde nada.
        dentro += 1 - Math.sqrt(d2) / r
      }
      // Se satura enseguida: a partir de dos o tres solapes el rincón ya está
      // igual de cerrado y seguir oscureciendo lo pone negro.
      const k = 1 - AO_FUERZA * (1 - Math.exp(-dentro * 1.6))
      col[v * 3] = k * (previo ? previo.getX(v) : 1)
      col[v * 3 + 1] = k * (previo ? previo.getY(v) : 1)
      col[v * 3 + 2] = k * (previo ? previo.getZ(v) : 1)
    }
    g.setAttribute('color', new THREE.BufferAttribute(col, 3))
  }
}

// Junta las piezas quietas en una malla por material: sin esto cada soldado
// serían casi cien llamadas de dibujo y el móvil se arrastraría.
export function bake (parts, quiereAO = true) {
  // En detalle bajo no se cuece la oclusión: son unos seis milisegundos por
  // figura y un color por vértice en toda la malla. Se nota al colocar soldados,
  // que es justo el momento en que el móvil viejo se traba.
  const ao = quiereAO && CON_OCLUSION
  parts.updateMatrixWorld(true)
  const byMat = new Map()
  const todas = []
  const esferas = []
  parts.traverse(o => {
    if (!o.isMesh) return
    let g = o.geometry.clone()
    if (g.index) g = g.toNonIndexed()
    enDecimales(g).applyMatrix4(o.matrixWorld)
    g.deleteAttribute('uv')
    if (ao) {
      g.computeBoundingSphere()
      const b = g.boundingSphere
      // Se encoge un poco: con la esfera entera, dos piezas que solo se rozan
      // ya se oscurecían la una a la otra por completo.
      const esfera = { x: b.center.x, y: b.center.y, z: b.center.z, r: b.radius * 0.72 }
      esferas.push(esfera)
      todas.push({ g, i: esferas.length - 1, esfera })
    }
    const clave = acabado(o.material)
    // El color de la pieza, a sus vértices. A partir de aquí la malla se lleva
    // su color puesto y puede fundirse con cualquiera que tenga el mismo
    // acabado. (La oclusión, si se cuece, lo multiplica encima.)
    if (typeof clave === 'string') {
      const n = g.getAttribute('position').count
      const col = new Float32Array(n * 3)
      const c = o.material.color
      for (let v = 0; v < n; v++) { col[v * 3] = c.r; col[v * 3 + 1] = c.g; col[v * 3 + 2] = c.b }
      g.setAttribute('color', new THREE.BufferAttribute(col, 3))
    }
    if (!byMat.has(clave)) byMat.set(clave, { material: o.material, lista: [], origen: new Set() })
    const grupo = byMat.get(clave)
    grupo.lista.push(g)
    grupo.origen.add(o.material)
  })

  // El coste va con vértices × piezas. En un soldado son unos ocho mil por
  // noventa: setecientas mil cuentas, unas pocas milésimas UNA vez, al construir.
  if (ao) cocerAO(todas, esferas)

  const out = new THREE.Group()
  for (const [clave, { material, lista: list, origen }] of byMat) {
    // Fundido = gemelo blanco con color por vértice. Suelto = su material de
    // siempre, con el gemelo de oclusión si se ha cocido.
    const suyo = typeof clave === 'string' ? materialFundido(material) : (ao ? materialAO(material) : material)
    const mesh = new THREE.Mesh(list.length > 1 ? mergeGeometries(list, false) : list[0], suyo)
    // Lo plano y transparente (marcas del asfalto) no debe proyectar sombra.
    mesh.castShadow = !material.transparent
    // Las marcas transparentes van encima del asfalto, nunca al revés.
    mesh.renderOrder = material.transparent ? 2 : 0
    mesh.receiveShadow = true
    // De qué material salió: es la única forma de volver a encontrar una pieza
    // concreta —el cañón, por ejemplo— después de haber fundido noventa en cinco.
    // Geometría propia de esta figura, no una de la caché compartida: se puede
    // soltar sin dejar sin cuerpo a las demás.
    mesh.userData.fundida = true
    mesh.userData.baseMat = material
    // Con la fusión, un dibujo puede venir de varios materiales: hay que poder
    // encontrar la pieza por cualquiera de ellos.
    mesh.userData.baseMats = origen
    out.add(mesh)
  }
  return out
}

// Un soldado sale de `bake` con veinticinco materiales, o sea veinticinco
// llamadas de dibujado por figura; con el tablero lleno eran mil trescientas.
// Pero muchos de esos veinticinco son el mismo caqui con medio tono de
// diferencia: correa, funda, cantimplora, cinchas. A setenta píxeles de alto esa
// diferencia no existe, así que en detalle bajo se agrupan por color redondeado
// y las cuatro piezas acaban en un solo dibujo.
//
// No entran en la fusión: lo transparente (se ordena aparte), lo que emite luz
// (lo lee el resplandor) y lo que esté marcado `solo` — el cañón, que se calienta
// cambiando SU material y teñiría de rojo a todo lo que estuviera fundido con él.
// Con qué otras piezas se puede fundir esta.
//
// Antes se agrupaba por COLOR parecido, y solo en detalle bajo: juntar dos
// tonos distintos en un dibujo significaba perder uno de los dos. Ahora el
// color de cada pieza se guarda en sus vértices, así que el color ya no manda
// —se conserva exacto— y solo hay que separar por lo que el material sigue
// decidiendo: brillo, metal, a qué cara mira y si va suave o facetado.
//
// Esto es lo que baja de verdad el gasto: un soldado eran once dibujos y pasa a
// dos o tres, y con la línea llena el juego bajó de 688 llamadas de dibujado a
// poco más de doscientas. Lo que ahoga a un móvil no son los triángulos, son
// las llamadas.
//
// Se quedan fuera, como antes: lo transparente (tiene su orden de pintado), lo
// que brilla (el resplandor lo busca por el material), lo que lleva textura y lo
// marcado `solo` —el cañón, que se calienta y tiene que poder encenderse él
// sin arrastrar a media figura—.
function acabado (m) {
  if (m.transparent || m.userData?.solo || m.map || m.alphaMap || m.emissiveMap) return m
  if (m.emissive && (m.emissive.r || m.emissive.g || m.emissive.b)) return m
  return `a${Math.round(m.roughness * 4)},${Math.round(m.metalness * 4)},${m.side},${m.flatShading ? 1 : 0}`
}

// El gemelo blanco que lee el color de los vértices. Blanco porque el color de
// verdad viaja ahora en la malla, y el sombreador multiplica uno por otro.
const fundidos = new Map()
function materialFundido (base) {
  if (!fundidos.has(base)) {
    const m = base.clone()
    m.color = new THREE.Color(0xffffff)
    m.vertexColors = true
    fundidos.set(base, m)
  }
  return fundidos.get(base)
}

// Detalle que solo se aprecia de cerca. Se monta igual que `piece`, pero en
// detalle bajo no se monta: son piezas de dos centímetros —una vértebra, una
// vena, un jirón— que a la distancia de juego son un píxel, y cada una cuesta
// vértices y una entrada más en la fusión de materiales.
function adorno (...args) {
  return CON_ADORNOS ? piece(...args) : null
}

function piece (parent, geometry, material, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) {
  const m = new THREE.Mesh(geometry, material)
  m.position.set(x, y, z)
  m.rotation.set(rx, ry, rz)
  parent.add(m)
  return m
}

// Sombra de contacto con borde difuminado. Un disco de opacidad plana se
// recorta contra el asfalto y se lee como una pegatina; el degradado por
// vértice la funde con el suelo sin costar nada.
const CONTACT_MAT = new THREE.MeshBasicMaterial({
  color: 0x2a1e12, transparent: true, opacity: 1, depthWrite: false, vertexColors: true
})
const contactGeo = (() => {
  const g = new THREE.CircleGeometry(0.5, 20)
  const p = g.attributes.position
  // Cuatro componentes, no tres: la alfa por vértice solo se activa con RGBA.
  const col = new Float32Array(p.count * 4)
  for (let i = 0; i < p.count; i++) {
    // El círculo se construye en el plano XY, antes de tumbarlo: el radio sale
    // de X e Y, no de X y Z.
    const r = Math.hypot(p.getX(i), p.getY(i)) / 0.5
    col[i * 4] = col[i * 4 + 1] = col[i * 4 + 2] = 1
    col[i * 4 + 3] = 0.46 * Math.pow(1 - r, 1.6)
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 4))
  return g
})()
function contactShadow (radius = 1) {
  const m = new THREE.Mesh(contactGeo, CONTACT_MAT)
  m.rotation.x = -Math.PI / 2
  m.position.y = 0.02
  m.scale.setScalar(radius)
  // Orden 3, por encima de las marcas del asfalto (orden 2): con orden 1 una
  // mancha de sangre podía dibujarse ENCIMA de la sombra de un soldado.
  m.renderOrder = 3
  return m
}

// Extremidad de dos tramos. El tramo bajo es más fino que el alto, y hay una
// bola en cada articulación: es lo que hace que un brazo doblado no se vea
// como dos palos pegados.
// `extraUpper` / `extraLower` reciben el grupo ANTES de fundirlo. Todo lo que se
// colgaba a mano después (rodilleras, garras, brazales, tiras de sandalia) era
// una llamada de dibujo suelta por pieza: ocho por huésped, que con la horda en
// pantalla son más de doscientas que no tenían por qué existir.
function limb ({ length, thickness, material, joint, end, endMat, bend = 0, endOffset = 0, lowerMat, extraUpper, extraLower, tobillo = false, extraPie }) {
  const half = length / 2

  // Cada tramo se funde en sus propias mallas: solo giran dos pivotes, así que
  // dentro de cada tramo las piezas son rígidas entre sí.
  const upperParts = new THREE.Group()
  piece(upperParts, ball(thickness * 1.35, 12, 10), joint ?? material)
  piece(upperParts, cap(thickness, half * 0.66, 5, 12), material, 0, -half / 2, 0)
  if (extraUpper) extraUpper(upperParts, half, thickness)

  const lowerParts = new THREE.Group()
  piece(lowerParts, ball(thickness * 1.05, 10, 8), joint ?? material)
  piece(lowerParts, cap(thickness * 0.8, half * 0.66, 5, 12), lowerMat ?? material, 0, -half / 2, 0)
  piece(lowerParts, ball(thickness * 0.72, 10, 8), lowerMat ?? material, 0, -half * 0.92, 0)
  if (end && !tobillo) piece(lowerParts, end, endMat ?? material, 0, -half - thickness * 0.1, endOffset)
  if (extraLower) extraLower(lowerParts, half, thickness)

  const pivot = new THREE.Group()
  pivot.add(bake(upperParts))
  const lower = new THREE.Group()
  lower.position.y = -half
  lower.rotation.x = bend
  lower.add(bake(lowerParts))
  pivot.add(lower)

  // El pie, con su propio pivote. Sin tobillo la bota va soldada a la
  // pantorrilla, y al andar se clava de punta o de talón: medido en marcha, se
  // hundía hasta 12 cm bajo el suelo aunque la pierna estuviera bien puesta.
  // Con un pivote propio la suela se queda plana, que es lo que hace un pie.
  if (tobillo) {
    const pieParts = new THREE.Group()
    if (end) piece(pieParts, end, endMat ?? material, 0, -thickness * 0.1, endOffset)
    if (extraPie) extraPie(pieParts, half, thickness)
    const pie = new THREE.Group()
    pie.position.y = -half
    pie.add(bake(pieParts))
    lower.add(pie)
    pivot.userData.pie = pie
  }

  pivot.userData.lower = lower
  pivot.userData.restBend = bend
  return pivot
}

// ---------------------------------------------------------------------------
// armas: cada una montada pieza a pieza, con las partes que tiene de verdad
// (cajón, guardamanos, cargador, empuñadura, culata, óptica). Es lo que hace
// que se lea como un arma y no como un palo negro.
// ---------------------------------------------------------------------------
function buildWeapon (key) {
  const w = new THREE.Group()
  // El cañón lleva material PROPIO de cada arma, no el compartido: se pone al
  // rojo con el fuego sostenido, y con un material compartido se habrían puesto
  // al rojo todos los cañones del tablero a la vez.
  const canonMat = new THREE.MeshStandardMaterial({
    color: 0x141619, roughness: 0.3, metalness: 0.6, emissive: 0x000000
  })
  // Fuera de la fusión de tonos: al calentarse cambia su emisivo, y fundido con
  // el resto del arma pondría al rojo la culata y el cargador con él.
  canonMat.userData.solo = true
  const steel = mat(0x24272c, 0.30, 0.75)
  const black = mat(0x141619, 0.3, 0.6)
  const polymer = mat(0x2f3a33, 0.72, 0.05)
  const wood = mat(0x4a3324, 0.72)
  const glass = mat(0x7fd8ff, 0.08, 0.3)
  const sling = mat(0x33302a, 0.95)

  const grip = (z, tilt = 0.38) => {
    piece(w, box(0.055, 0.2, 0.09, 0.02), polymer, 0, -0.15, z, tilt)
    piece(w, box(0.06, 0.045, 0.05, 0.015), black, 0, -0.055, z - 0.05)   // guardamonte
  }

  if (key === 'archer') {
    // Arco largo recurvado de madera oscura, como el de la arquera de la
    // referencia: casi tan alto como media figura, las palas que vuelven hacia
    // la cuerda y las puntas que se abren hacia delante, la empuñadura forrada
    // de cuero y la flecha montada con sus plumas. El carcaj va en la cadera.
    const madera = mat(0x4a2e1c, 0.7)
    const forro = mat(0x2e1f14, 0.9)
    const LARGO = 0.64
    const zArco = t => -0.13 + 0.17 * t * t - 0.1 * Math.max(0, Math.abs(t) - 0.78) / 0.22
    const puntos = []
    for (let i = 0; i <= 16; i++) {
      const t = -1 + (i / 16) * 2
      puntos.push([LARGO * t, zArco(t)])
    }
    for (let i = 0; i < 16; i++) {
      const [ya, za] = puntos[i]
      const [yb, zb] = puntos[i + 1]
      const largo = Math.hypot(yb - ya, zb - za)
      const t = Math.abs(-1 + ((i + 0.5) / 16) * 2)
      // Más grueso cerca de la empuñadura, afilado en las puntas.
      piece(w, cap(0.024 - t * 0.012, largo, 3, 6), madera, 0, (ya + yb) / 2, (za + zb) / 2, Math.atan2(zb - za, yb - ya))
    }
    piece(w, tube(0.03, 0.03, 0.17, 8), forro, 0, 0, -0.13)                            // empuñadura
    piece(w, box(0.02, 0.04, 0.03, 0.008), mat(0x8a6a48, 0.8), 0.028, 0.1, -0.13)      // reposaflechas
    // La cuerda, tensada hasta la mejilla: dos tramos desde las puntas al culatín.
    const cuerda = mat(0xd8cfae, 0.9)
    const culatin = [0, 0.3]
    for (const extremo of [puntos[0], puntos[16]]) {
      const largo = Math.hypot(culatin[0] - extremo[0], culatin[1] - extremo[1])
      piece(w, cap(0.006, largo, 3, 5), cuerda, 0, (extremo[0] + culatin[0]) / 2, (extremo[1] + culatin[1]) / 2,
        Math.atan2(culatin[1] - extremo[1], culatin[0] - extremo[0]))
    }
    // La flecha montada: asta, punta de hierro y plumas rojas junto al culatín.
    piece(w, tube(0.009, 0.009, 0.78, 5), mat(0x8a6a48, 0.8), 0, 0.005, -0.08, Math.PI / 2)
    piece(w, cap(0.018, 0.05, 3, 5), mat(0x3a3f45, 0.4, 0.6), 0, 0.005, -0.49, Math.PI / 2)
    for (const lado of [-1, 1]) {
      piece(w, box(0.004, 0.035, 0.09, 0.002), mat(0xb8563f, 0.85), lado * 0.012, 0.012, 0.24)
    }
    piece(w, box(0.004, 0.035, 0.09, 0.002), mat(0xe8e2d4, 0.85), 0, 0.03, 0.24)
  } else if (key === 'gunner') {
    // Ametralladora con bípode, cinta de munición y culata de asa.
    piece(w, box(0.085, 0.13, 0.62, 0.02), steel, 0, 0, -0.06)
    piece(w, tube(0.026, 0.03, 0.62, 10), canonMat, 0, 0.01, -0.66, Math.PI / 2)
    for (let i = 0; i < 7; i++) piece(w, tube(0.042, 0.042, 0.02, 8), canonMat, 0, 0.01, -0.5 - i * 0.06, Math.PI / 2)  // camisa refrigerada
    piece(w, tube(0.05, 0.05, 0.08, 10), canonMat, 0, 0.01, -0.96, Math.PI / 2)
    piece(w, box(0.09, 0.16, 0.2, 0.03), steel, 0, -0.12, -0.06)                     // caja de cinta
    for (let i = 0; i < 6; i++) {                                                     // cinta colgando
      piece(w, box(0.05, 0.03, 0.03, 0.008), mat(0xc9a63c, 0.4, 0.7), -0.05, -0.2 - i * 0.035, -0.02 + i * 0.012)
    }
    piece(w, box(0.06, 0.05, 0.22, 0.02), black, 0, 0.09, 0.02)                       // asa de transporte
    for (const side of [-1, 1]) {
      piece(w, cap(0.013, 0.3, 3, 6), black, side * 0.09, -0.22, -0.52, 0, 0, side * 0.5)  // bípode
    }
    grip(0.2, 0.42)
    piece(w, box(0.07, 0.15, 0.3, 0.03), polymer, 0, -0.02, 0.34)
  } else if (key === 'flamer' && lanzallamas) {
    // La lanza hecha en Blender (herramientas/blender/armas.py): protector
    // térmico, boquilla, encendedor y manguera. Las bombonas van a la espalda.
    w.add(copiaConGeometria(lanzallamas.lanza))
  } else if (key === 'flamer') {
    // Si el modelo no ha llegado, la lanza de piezas de siempre.
    // Solo la lanza. Las bombonas viven en la ESPALDA del soldado, no aquí: en
    // el grupo del arma se hundían y se volcaban con ella cada vez que bajaba
    // el arma, y el objeto más grande del modelo se bamboleaba en el aire.
    piece(w, tube(0.035, 0.035, 0.66, 10), steel, 0, 0, -0.28, Math.PI / 2)
    piece(w, tube(0.055, 0.045, 0.14, 10), black, 0, 0, -0.62, Math.PI / 2)          // boquilla
    piece(w, tube(0.016, 0.016, 0.1, 6), mat(0xffb03a, 0.2), 0.05, 0.045, -0.6, Math.PI / 2)  // piloto
    piece(w, box(0.055, 0.11, 0.2, 0.02), steel, 0, -0.06, 0.04)
    grip(0.1, 0.4)
    piece(w, box(0.05, 0.09, 0.12, 0.02), polymer, 0, -0.04, 0.26)
  } else if (key === 'misil') {
    // Lanzamisiles de hombro: un tubo largo con la ojiva asomando por la boca,
    // la empuñadura delantera, el visor de codo y la tobera trasera. Lo que lo
    // hace legible de lejos es la ojiva, que va en el color de la unidad.
    piece(w, tube(0.085, 0.085, 0.92, 12), steel, 0, 0.02, -0.18, Math.PI / 2)        // tubo
    piece(w, tube(0.1, 0.1, 0.07, 12), black, 0, 0.02, -0.62, Math.PI / 2)            // boca
    // Tobera trasera, acampanada: por ahí sale el fogonazo.
    piece(w, tube(0.075, 0.115, 0.16, 12), black, 0, 0.02, 0.34, Math.PI / 2)
    // La ojiva, en punta (18/10): era una cápsula redondeada y rosa que asomaba por
    // la boca y se leía como cualquier cosa menos un misil. Cono con su banda amarilla.
    piece(w, tube(0.008, 0.062, 0.27, 12), mat(0xd94a6a, 0.45, 0.25), 0, 0.02, -0.75, -Math.PI / 2)  // ojiva
    piece(w, tube(0.064, 0.064, 0.03, 12), mat(0xd9b43a, 0.5, 0.3), 0, 0.02, -0.63, Math.PI / 2)     // banda
    piece(w, box(0.045, 0.14, 0.06, 0.015), black, 0, -0.1, -0.02)                    // empuñadura delantera
    piece(w, box(0.05, 0.12, 0.07, 0.015), black, 0, -0.09, 0.2)                      // empuñadura y gatillo
    piece(w, box(0.03, 0.1, 0.12, 0.012), steel, 0.075, 0.1, 0.02)                    // visor de codo
    piece(w, ball(0.022, 8, 6), glass, 0.075, 0.13, -0.03)
    piece(w, box(0.12, 0.03, 0.2, 0.01), mat(0x4a4f44, 0.9), 0, 0.09, 0.16)           // almohadilla del hombro
    for (const z of [-0.36, 0.08]) piece(w, tube(0.09, 0.09, 0.02, 12), black, 0, 0.02, z, Math.PI / 2)  // abrazaderas
  } else if (key === 'mortar') {
    // Mortero de trípode: tubo inclinado al cielo y bombas en el suelo.
    piece(w, tube(0.075, 0.09, 0.78, 12), steel, 0, 0.14, -0.06, -0.95)
    piece(w, tube(0.09, 0.09, 0.06, 12), canonMat, 0.02, 0.44, -0.32, -0.95)             // boca
    piece(w, box(0.3, 0.05, 0.3, 0.02), black, -0.02, -0.2, 0.14)                     // placa base
    for (const side of [-1, 1]) {
      piece(w, cap(0.016, 0.42, 3, 6), steel, side * 0.14, -0.02, 0.06, 0.4, 0, side * 0.45)
    }
    piece(w, box(0.05, 0.09, 0.05, 0.015), mat(0xb8a13c, 0.5, 0.3), 0.13, 0.06, 0.06)  // alza
    for (let i = 0; i < 3; i++) {                                                       // bombas de reserva
      piece(w, cap(0.045, 0.1, 5, 8), mat(0x3a3f45, 0.5, 0.4), -0.2 + i * 0.09, -0.2, 0.3)
      piece(w, tube(0.045, 0.01, 0.08, 6), mat(0x2a2e33, 0.6), -0.2 + i * 0.09, -0.32, 0.3)
    }
  } else if (key === 'sniper') {
    piece(w, box(0.07, 0.09, 0.56, 0.02), steel, 0, 0, -0.02)             // cajón
    piece(w, tube(0.021, 0.024, 0.78, 10), canonMat, 0, 0.005, -0.66, Math.PI / 2)  // cañón
    piece(w, tube(0.036, 0.036, 0.1, 10), canonMat, 0, 0.005, -1.03, Math.PI / 2)   // freno de boca
    for (let i = 0; i < 3; i++) piece(w, tube(0.038, 0.038, 0.012, 10), steel, 0, 0.005, -0.99 + i * 0.03, Math.PI / 2)
    piece(w, tube(0.045, 0.045, 0.34, 12), black, 0, 0.115, -0.1, Math.PI / 2)   // visor
    piece(w, tube(0.055, 0.055, 0.06, 12), black, 0, 0.115, -0.29, Math.PI / 2)  // parasol
    piece(w, ball(0.043, 12, 8), glass, 0, 0.115, -0.31)
    piece(w, tube(0.028, 0.028, 0.05, 8), steel, 0, 0.155, -0.06, 0, 0, Math.PI / 2)  // torreta
    for (const z of [-0.02, 0.14]) piece(w, box(0.05, 0.05, 0.03, 0.01), steel, 0, 0.07, z)  // monturas
    piece(w, cap(0.012, 0.06, 3, 6), steel, 0.06, 0.02, 0.1, 0, 0, -0.9)  // cerrojo
    piece(w, ball(0.022, 8, 6), steel, 0.1, -0.01, 0.1)
    grip(0.16, 0.3)
    piece(w, box(0.06, 0.14, 0.34, 0.03), wood, 0, -0.02, 0.42)           // culata
    piece(w, box(0.07, 0.06, 0.2, 0.025), wood, 0, 0.07, 0.38)            // carrillera
    piece(w, box(0.075, 0.11, 0.05, 0.02), sling, 0, -0.02, 0.6)          // cantonera
    for (const side of [-1, 1]) {                                          // bípode
      piece(w, cap(0.011, 0.26, 3, 6), black, side * 0.075, -0.19, -0.52, 0, 0, side * 0.42)
    }
  } else if (key === 'shotgun') {
    piece(w, box(0.075, 0.1, 0.34, 0.025), steel, 0, 0, 0)                // cajón
    piece(w, tube(0.028, 0.028, 0.52, 10), canonMat, 0, 0.025, -0.42, Math.PI / 2)  // cañón
    piece(w, tube(0.024, 0.024, 0.42, 10), steel, 0, -0.035, -0.37, Math.PI / 2) // tubo cargador
    piece(w, box(0.062, 0.07, 0.16, 0.03), wood, 0, -0.035, -0.3)         // corredera
    for (let i = 0; i < 4; i++) piece(w, box(0.066, 0.012, 0.014, 0.005), black, 0, -0.035, -0.36 + i * 0.04)
    piece(w, ball(0.014, 8, 6), steel, 0, 0.052, -0.66)                   // punto de mira
    piece(w, box(0.06, 0.05, 0.09, 0.02), black, 0, -0.02, 0.13)          // cartuchos
    for (let i = 0; i < 3; i++) piece(w, tube(0.016, 0.016, 0.05, 8), mat(0x9c2f24, 0.5), 0.045, -0.02 + i * 0.035, 0.14, 0, 0, Math.PI / 2)
    grip(0.11, 0.42)
    piece(w, box(0.06, 0.12, 0.26, 0.03), wood, 0, -0.04, 0.32)           // culata
    piece(w, box(0.07, 0.1, 0.04, 0.02), sling, 0, -0.05, 0.46)
  } else if (key === 'pistola') {
    // --- Las armas de la caja alienígena (06/10). Isidro: «corrige las armas,
    // alguno pone ballesta pero es solo un arco». Cada una lleva la suya. ---
    // Jill: pistola de servicio, corredera de acero y cachas de madera.
    piece(w, box(0.034, 0.038, 0.215, 0.008), steel, 0, 0.03, -0.005)            // corredera
    for (let i = 0; i < 5; i++) piece(w, box(0.036, 0.026, 0.006, 0.002), black, 0, 0.032, 0.055 + i * 0.011)  // estrías
    // La boca del cañón NO va con el material que se pone al rojo: disparando
    // cinco veces por segundo se quedaba naranja, como una pistola de juguete.
    piece(w, tube(0.011, 0.011, 0.024, 8), black, 0, 0.03, -0.118, Math.PI / 2)
    piece(w, box(0.03, 0.026, 0.165, 0.006), black, 0, 0.002, -0.022)             // armazón
    piece(w, box(0.022, 0.04, 0.055, 0.01), black, 0, -0.03, 0.0)                 // guardamonte
    piece(w, box(0.036, 0.11, 0.052, 0.014), wood, 0, -0.058, 0.072, 0.24)        // cachas
    piece(w, box(0.03, 0.014, 0.056, 0.004), black, 0, -0.116, 0.086, 0.24)       // base del cargador
    piece(w, ball(0.007, 8, 6), mat(0xc9ccd2, 0.3, 0.8), 0.019, -0.045, 0.07)     // medallón
    piece(w, box(0.006, 0.009, 0.008, 0.002), black, 0, 0.053, -0.1)              // punto de mira
    piece(w, box(0.022, 0.009, 0.01, 0.002), black, 0, 0.053, 0.088)              // alza
    piece(w, box(0.008, 0.018, 0.014, 0.003), steel, 0, 0.04, 0.108, -0.3)        // martillo
  } else if (key === 'revolver') {
    // Duke (17/10, el que sustituye a Ada): Isidro quiso «un tipo fuerte de
    // película de zombis»; elegido, un grandullón con revólver. Magnum de cañón
    // largo: el tambor gordo es lo que lo distingue de la pistola de Valeria.
    piece(w, tube(0.012, 0.012, 0.2, 10), canonMat, 0, 0.03, -0.13, Math.PI / 2)  // cañón
    piece(w, box(0.016, 0.014, 0.2, 0.004), steel, 0, 0.044, -0.13)               // costilla
    piece(w, tube(0.026, 0.026, 0.055, 12), steel, 0, 0.022, 0.0, Math.PI / 2)     // tambor
    for (let i = 0; i < 6; i++) {
      const a = i * Math.PI / 3
      piece(w, box(0.004, 0.006, 0.05, 0.001), black, Math.cos(a) * 0.026, 0.022 + Math.sin(a) * 0.026, 0.0)
    }
    piece(w, box(0.028, 0.05, 0.075, 0.01), steel, 0, 0.012, 0.045)              // armazón
    piece(w, box(0.022, 0.035, 0.04, 0.008), black, 0, -0.022, 0.025)             // guardamonte
    piece(w, box(0.034, 0.11, 0.05, 0.014), wood, 0, -0.056, 0.085, 0.3)          // cachas
    piece(w, box(0.008, 0.02, 0.016, 0.003), steel, 0, 0.044, 0.08, -0.4)         // martillo
    piece(w, box(0.006, 0.012, 0.01, 0.002), black, 0, 0.055, -0.225)             // punto de mira
  } else if (key === 'subfusil') {
    // Rebecca: subfusil corto de culata plegable, con la cinta verde de sanidad.
    piece(w, box(0.05, 0.08, 0.3, 0.016), black, 0, 0, -0.03)                     // cajón
    piece(w, box(0.048, 0.06, 0.13, 0.016), polymer, 0, -0.004, -0.15)            // guardamanos
    piece(w, tube(0.014, 0.014, 0.1, 8), canonMat, 0, 0.012, -0.25, Math.PI / 2)
    piece(w, tube(0.02, 0.02, 0.035, 8), canonMat, 0, 0.012, -0.3, Math.PI / 2)
    piece(w, box(0.03, 0.095, 0.036, 0.01), black, 0, -0.08, -0.16)               // empuñadura delantera
    piece(w, box(0.032, 0.19, 0.05, 0.012), steel, 0, -0.125, -0.035, 0.16)       // cargador
    piece(w, box(0.03, 0.03, 0.02, 0.006), black, 0, 0.055, -0.19)                // punto de mira
    piece(w, box(0.036, 0.03, 0.03, 0.006), black, 0, 0.055, 0.08)                // alza
    piece(w, box(0.054, 0.026, 0.05, 0.004), mat(0x3fa060, 0.6), 0, 0.012, 0.03)  // cinta de sanidad
    grip(0.1, 0.36)
    for (const lado of [-1, 1]) piece(w, box(0.01, 0.012, 0.22, 0.004), steel, lado * 0.022, 0.022, 0.23)  // culata plegable
    piece(w, box(0.054, 0.1, 0.022, 0.008), sling, 0, -0.005, 0.345)
  } else if (key === 'lanzagranadas') {
    // Claire: lanzagranadas de un tiro, tubo ancho que bascula, madera y alza de hoja.
    piece(w, tube(0.05, 0.05, 0.38, 14), canonMat, 0, 0.022, -0.3, Math.PI / 2)   // tubo
    piece(w, tube(0.057, 0.057, 0.035, 14), steel, 0, 0.022, -0.48, Math.PI / 2)  // brocal
    piece(w, tube(0.054, 0.054, 0.02, 14), steel, 0, 0.022, -0.13, Math.PI / 2)
    piece(w, box(0.072, 0.105, 0.17, 0.022), steel, 0, 0, -0.035)                 // báscula
    piece(w, box(0.066, 0.05, 0.2, 0.02), wood, 0, -0.045, -0.27)                 // guardamanos
    piece(w, box(0.018, 0.075, 0.012, 0.004), black, 0, 0.11, -0.2)               // alza de hoja
    piece(w, ball(0.012, 8, 6), black, 0, 0.082, -0.47)
    piece(w, cap(0.012, 0.05, 3, 6), steel, 0.045, 0.04, 0.02, 0, 0, -0.9)        // palanca
    grip(0.07, 0.36)
    piece(w, box(0.058, 0.12, 0.3, 0.03), wood, 0, -0.035, 0.27)                  // culata
    piece(w, box(0.066, 0.13, 0.035, 0.014), sling, 0, -0.035, 0.435)             // cantonera de goma
    // Las granadas de repuesto, en su canana sobre la culata.
    piece(w, box(0.062, 0.05, 0.2, 0.01), sling, 0, -0.03, 0.25)
    for (let i = 0; i < 3; i++) piece(w, tube(0.021, 0.021, 0.055, 10), mat(0xb8862b, 0.4, 0.5), 0.04, -0.03, 0.19 + i * 0.058)
  } else if (key === 'ballesta') {
    // Ada: una ballesta de verdad, no un arco. Caja de fusil, las palas
    // atravesadas en la punta, la cuerda montada, el virote en su canal y visor.
    const fibra = mat(0x17181c, 0.5, 0.2)
    const rojo = mat(0xb3202a, 0.5, 0.1)
    piece(w, box(0.044, 0.06, 0.6, 0.016), fibra, 0, 0, -0.08)                    // caja
    piece(w, box(0.022, 0.012, 0.44, 0.004), steel, 0, 0.036, -0.15)              // canal
    piece(w, box(0.07, 0.05, 0.06, 0.012), steel, 0, 0.012, -0.37)                // cabezal
    for (const lado of [-1, 1]) {
      // Cada pala, en tres tramos que se van echando atrás.
      const pts = [[0.03, -0.375], [0.12, -0.368], [0.22, -0.33], [0.3, -0.262]]
      for (let i = 0; i < 3; i++) {
        const [xa, za] = pts[i]; const [xb, zb] = pts[i + 1]
        const dx = (xb - xa) * lado; const dz = zb - za
        piece(w, cap(0.016 - i * 0.003, Math.hypot(dx, dz), 3, 6), i === 2 ? rojo : fibra,
          lado * (xa + xb) / 2, 0.016, (za + zb) / 2, 0, Math.atan2(dz, -dx), Math.PI / 2)
      }
      // La cuerda, de la punta de la pala a la nuez (montada, lista).
      const tx = 0.3 * lado; const tz = -0.262
      piece(w, cap(0.0045, Math.hypot(tx, 0.02 - tz), 3, 5), mat(0xd8cfae, 0.9), tx / 2, 0.036, (tz + 0.02) / 2, 0, Math.atan2(0.02 - tz, tx), Math.PI / 2)
      piece(w, ball(0.014, 8, 6), steel, tx, 0.016, tz)                           // polea
    }
    piece(w, box(0.03, 0.024, 0.03, 0.006), steel, 0, 0.046, 0.02)                // nuez
    // El virote: asta, punta y plumas rojas.
    piece(w, tube(0.007, 0.007, 0.36, 6), mat(0x2a2c31, 0.5, 0.4), 0, 0.05, -0.2, Math.PI / 2)
    piece(w, cap(0.013, 0.04, 3, 6), mat(0xc9ccd2, 0.3, 0.8), 0, 0.05, -0.4, Math.PI / 2)
    for (const lado of [-1, 1]) piece(w, box(0.003, 0.022, 0.06, 0.001), rojo, lado * 0.01, 0.058, -0.05)
    piece(w, box(0.05, 0.012, 0.07, 0.004), steel, 0, -0.03, -0.42)               // estribo
    piece(w, tube(0.023, 0.023, 0.2, 10), black, 0, 0.1, 0.05, Math.PI / 2)       // visor
    piece(w, tube(0.029, 0.029, 0.04, 10), black, 0, 0.1, -0.06, Math.PI / 2)
    piece(w, ball(0.021, 10, 6), glass, 0, 0.1, -0.075)
    for (const z of [0.0, 0.1]) piece(w, box(0.02, 0.04, 0.02, 0.005), steel, 0, 0.068, z)
    grip(0.12, 0.34)
    piece(w, box(0.044, 0.1, 0.16, 0.022), fibra, 0, -0.02, 0.28)                 // culata
    piece(w, box(0.05, 0.11, 0.025, 0.01), sling, 0, -0.02, 0.365)
  } else if (key === 'dragunov') {
    // Sheva: fusil de tiradora semiautomático, madera clara, culata calada y visor.
    const madera = mat(0x8a5a32, 0.65)
    piece(w, box(0.058, 0.085, 0.4, 0.02), steel, 0, 0, -0.02)                    // cajón
    piece(w, box(0.056, 0.062, 0.3, 0.022), madera, 0, -0.004, -0.37)             // guardamanos
    for (let i = 0; i < 4; i++) piece(w, box(0.06, 0.012, 0.03, 0.004), black, 0, 0.012, -0.28 - i * 0.055)
    piece(w, tube(0.016, 0.018, 0.5, 10), canonMat, 0, 0.012, -0.76, Math.PI / 2)  // cañón
    piece(w, tube(0.025, 0.025, 0.09, 10), canonMat, 0, 0.012, -1.02, Math.PI / 2) // apagallamas
    piece(w, box(0.012, 0.06, 0.02, 0.004), black, 0, 0.045, -0.95)               // punto de mira
    piece(w, box(0.046, 0.15, 0.09, 0.016), black, 0, -0.11, -0.06, 0.12)         // cargador
    piece(w, tube(0.032, 0.032, 0.3, 12), black, 0, 0.115, -0.02, Math.PI / 2)    // visor
    piece(w, tube(0.04, 0.04, 0.05, 12), black, 0, 0.115, -0.19, Math.PI / 2)
    piece(w, tube(0.037, 0.03, 0.05, 12), sling, 0, 0.115, 0.15, Math.PI / 2)     // ocular de goma
    piece(w, ball(0.03, 10, 6), glass, 0, 0.115, -0.21)
    for (const z of [-0.08, 0.06]) piece(w, box(0.03, 0.045, 0.03, 0.008), steel, 0, 0.065, z)
    grip(0.17, 0.3)
    // La culata calada: dos largueros y la cantonera, con el hueco en medio.
    piece(w, box(0.048, 0.045, 0.3, 0.02), madera, 0, 0.012, 0.34)
    piece(w, box(0.044, 0.04, 0.27, 0.018), madera, 0, -0.085, 0.37, -0.14)
    piece(w, box(0.052, 0.15, 0.035, 0.014), sling, 0, -0.04, 0.5)
    piece(w, box(0.05, 0.035, 0.12, 0.014), madera, 0, 0.05, 0.36)                // carrillera
  } else {
    piece(w, box(0.062, 0.1, 0.4, 0.02), steel, 0, 0, 0)                  // cajón
    piece(w, box(0.055, 0.055, 0.28, 0.02), black, 0, 0.055, -0.06)       // riel superior
    for (let i = 0; i < 6; i++) piece(w, box(0.058, 0.012, 0.016, 0.004), steel, 0, 0.082, -0.16 + i * 0.05)
    piece(w, box(0.058, 0.07, 0.3, 0.025), polymer, 0, 0, -0.36)          // guardamanos
    for (let i = 0; i < 4; i++) {                                          // ranuras de ventilación
      piece(w, box(0.062, 0.016, 0.05, 0.005), black, 0, 0.01, -0.28 - i * 0.06)
    }
    piece(w, tube(0.017, 0.019, 0.34, 8), canonMat, 0, 0.005, -0.66, Math.PI / 2)  // cañón
    piece(w, tube(0.028, 0.028, 0.07, 8), canonMat, 0, 0.005, -0.83, Math.PI / 2)  // apagallamas
    piece(w, box(0.05, 0.28, 0.09, 0.02), black, 0, -0.19, -0.09, 0.22)   // cargador curvo
    piece(w, box(0.052, 0.06, 0.085, 0.02), steel, 0, -0.06, -0.09)       // pozo
    piece(w, box(0.045, 0.06, 0.05, 0.015), black, 0, 0.08, 0.12)         // alza plegable
    piece(w, cap(0.012, 0.045, 3, 6), steel, 0.045, 0.05, 0.14, 0, 0, Math.PI / 2)  // manija
    grip(0.13, 0.4)
    piece(w, box(0.05, 0.075, 0.22, 0.025), polymer, 0, 0.005, 0.28)      // tubo de culata
    piece(w, box(0.062, 0.13, 0.12, 0.03), polymer, 0, -0.01, 0.36)       // culata regulable
    piece(w, box(0.07, 0.09, 0.035, 0.015), sling, 0, -0.01, 0.44)
  }

  const g = bake(w)
  g.userData.muzzleZ = {
    sniper: -1.1, shotgun: -0.7, archer: -0.7, gunner: -1.02, flamer: -0.72, mortar: -0.4,
    pistola: -0.14, revolver: -0.24, subfusil: -0.33, lanzagranadas: -0.5, ballesta: -0.43, dragunov: -1.08
  }[key] ?? -0.88
  // La malla del cañón, para poder calentarla. `bake` clona el material al
  // activarle el color por vértice, así que se busca por el original.
  g.userData.canon = g.children.find(c => c.userData.baseMats.has(canonMat)) ?? null

  // Puerto de expulsión: por aquí salen los casquillos. Antes salían por la boca
  // del cañón, que es por donde sale la bala, no la vaina.
  const puerto = new THREE.Object3D()
  puerto.position.set(0.05, 0.03, -0.02)
  g.add(puerto)
  g.userData.puerto = puerto
  return g
}

// ---------------------------------------------------------------------------
// soldados
//
// Proporciones humanas: unas cinco cabezas de alto, hombros marcados, cintura
// más estrecha que el pecho y piernas largas. La versión anterior era una
// cápsula con una bola encima — tres cabezas y media, es decir, un muñeco.
// ---------------------------------------------------------------------------
const TORSO_PROFILE = [
  [0.001, 0.00], [0.155, 0.015], [0.175, 0.06], [0.165, 0.14],
  [0.145, 0.22], [0.155, 0.31], [0.185, 0.40], [0.205, 0.48],
  [0.20, 0.55], [0.16, 0.615], [0.10, 0.655], [0.001, 0.665]
]

function placeholderSoldier (key, spec) {
  const g = new THREE.Group()
  // El cuerpo va dentro de un grupo ladeado. Un tirador no se planta de frente:
  // se pone de perfil. Y de paso resuelve un problema de cámara — mirando desde
  // atrás, un soldado cuadrado al frente esconde el arma detrás del torso, y el
  // arma es justo lo que se quiere ver.
  const figure = new THREE.Group()
  g.add(figure)
  const statics = new THREE.Group()

  // El color de la unidad NO viste al soldado entero.
  //
  // Antes sí: el chaleco era ese color oscurecido, el pantalón era su acento
  // —que es el mismo tono aún más oscuro— y las mangas otra vez el color. Desde
  // la cámara, un escopetero era un tubo naranja de los hombros a las botas. Lo
  // que hace que un uniforme parezca un uniforme no es el color: es que las
  // prendas se distingan unas de otras.
  //
  // Así que la identidad se queda donde de verdad manda —torso, hombreras y
  // disco del casco, que es lo que ocupa más píxeles desde 25° de picado— y el
  // resto se viste de faena, igual para todos. Los siete se siguen
  // distinguiendo de un vistazo, y ahora además parecen vestidos.
  const cloth = mat(spec.color, 0.78)
  const clothDark = mat(shade(spec.color, 0.7), 0.78)
  // Ropa de campaña: caqui sucio, común a toda la tropa.
  const faena = mat(0x7b7460, 0.86)
  const faenaOsc = mat(0x585341, 0.88)
  const trousers = faena
  const gear = mat(0x6a6250, 0.62, 0.10)
  const gearDark = mat(0x444034, 0.68)
  const webbing = mat(0x514a3a, 0.95)
  const skin = mat(jitterColor(0xc98d63, 0.12), 0.78)
  const steel = mat(0x24272c, 0.32, 0.7)
  const glove = mat(0x231f1a, 0.85)

  // El arquero no es un soldado moderno pintado de verde: es de otra época y
  // tiene que vestir de otra época. Todo su equipo se construye aparte.
  const ancient = key === 'archer'
  // La Misilera va de faena informal: chaleco militar encima de una camiseta,
  // pantalón corto y los brazos y las piernas al aire. Es lo que la distingue
  // de un vistazo en el tablero, que es para lo que sirve la silueta.
  const informal = key === 'misil'
  const heavy = key === 'shotgun' || key === 'gunner' || key === 'flamer'
  const lean = key === 'sniper' || ancient || informal
  const HIP = 0.88
  const SHOULDER = 1.49
  const shoulderX = heavy ? 0.27 : lean ? 0.225 : 0.245
  // Ancho del yugo. Va aparte de `shoulderX`, que es el pivote de los brazos y
  // no se toca: esto es solo volumen de hombros.
  const SH = heavy ? 0.29 : lean ? 0.245 : 0.27

  const leather = mat(0x5e3d24, 0.88)
  const leatherDark = mat(0x3a2515, 0.9)
  const bronze = mat(0xb8873a, 0.48, 0.95)
  // La arquera va de cuero de arriba abajo, en tres marrones distintos: chaleco,
  // pantalón y botas. Con uno solo la figura se leía como un bloque.
  const chaleco = mat(0x6b4529, 0.82)
  const calzas = mat(0x4e3524, 0.9)
  const pelo = mat(0x5a3620, 0.85)

  // --- torso ------------------------------------------------------------------
  // De mujer: cintura más estrecha y cadera algo más ancha que la del soldado.
  const torso = piece(statics, lathe('torso', TORSO_PROFILE, 18), ancient ? chaleco : cloth, 0, 0.86, 0)
  torso.scale.set(heavy ? 1.15 : ancient ? 0.88 : lean ? 0.94 : 1, 1, heavy ? 0.95 : ancient ? 0.78 : 0.85)

  if (ancient) {
    // La arquera de la referencia: chaleco de cuero ceñido sin mangas, con los
    // cordones y las hebillas del frente, el cinturón ancho con la bolsa, los
    // faldones del abrigo cayendo hasta el muslo, el carcaj de flechas en la
    // cadera con su correa cruzada, y la melena castaña por la espalda.
    const vest = piece(statics, lathe('chaleco', [
      [0.001, 0.0], [0.17, 0.02], [0.2, 0.12], [0.19, 0.24], [0.2, 0.36], [0.17, 0.46], [0.12, 0.52], [0.001, 0.53]
    ], 16), chaleco, 0, 0.9, 0)
    vest.scale.z = 0.8
    // Cordones cruzados y la fila de hebillas del frente.
    for (let i = 0; i < 5; i++) {
      const y = 1.02 + i * 0.075
      piece(statics, box(0.1, 0.012, 0.012, 0.004), leatherDark, 0, y, -0.165, 0, 0, 0.5)
      piece(statics, box(0.1, 0.012, 0.012, 0.004), leatherDark, 0, y, -0.165, 0, 0, -0.5)
      piece(statics, box(0.035, 0.022, 0.012, 0.005), bronze, 0.075, y + 0.03, -0.16)
    }
    // Costuras de los paneles del chaleco.
    for (const side of [-1, 1]) piece(statics, box(0.012, 0.4, 0.012, 0.004), leatherDark, side * 0.11, 1.15, -0.155)
    // Cinturón ancho con hebilla, bolsa y la correa del carcaj.
    piece(statics, tube(0.172, 0.18, 0.08, 16), leatherDark, 0, 0.93, 0)
    piece(statics, box(0.08, 0.07, 0.025, 0.01), bronze, 0, 0.93, -0.18)
    piece(statics, box(0.09, 0.11, 0.06, 0.02), leather, 0.17, 0.88, -0.06)
    piece(statics, box(0.07, 0.04, 0.065, 0.01), leatherDark, 0.17, 0.93, -0.06)
    piece(statics, box(0.045, 0.55, 0.02, 0.01), leatherDark, 0, 1.18, -0.02, 0, 0, 0.62)
    // Los faldones: tiras de cuero que caen del cinturón por los lados y detrás,
    // abiertos por delante como el abrigo de la referencia.
    for (let i = 0; i < 7; i++) {
      const a = Math.PI * 0.25 + (i / 6) * Math.PI * 1.5
      const largo = 0.26 + (i % 2) * 0.06
      piece(statics, box(0.1, largo, 0.02, 0.01), i % 2 ? leather : chaleco,
        Math.sin(a) * 0.19, 0.9 - largo / 2, Math.cos(a) * 0.16, Math.cos(a) * 0.18, a, 0)
    }
    // El carcaj en la cadera izquierda, inclinado hacia atrás, con flechas.
    // En su propio grupo, casi vertical y con la boca hacia atrás: con cada
    // pieza girada por separado sobresalía en horizontal de la cadera.
    const carcaj = new THREE.Group()
    carcaj.position.set(-0.21, 0.86, 0.1)
    carcaj.rotation.set(0.45, 0, 0.18)
    statics.add(carcaj)
    piece(carcaj, tube(0.055, 0.065, 0.42, 10), leatherDark, 0, 0, 0)
    piece(carcaj, tube(0.07, 0.07, 0.04, 10), leather, 0, 0.2, 0)
    piece(carcaj, tube(0.068, 0.068, 0.03, 10), leather, 0, -0.12, 0)
    for (let i = 0; i < 6; i++) {
      const dx = ((i % 3) - 1) * 0.028
      const dz = ((i % 2) - 0.5) * 0.04
      piece(carcaj, tube(0.007, 0.007, 0.2, 4), mat(0x8a6a48, 0.85), dx, 0.3, dz)
      piece(carcaj, box(0.01, 0.06, 0.035, 0.004), mat(i % 2 ? 0xb8563f : 0xe8e2d4, 0.9), dx, 0.38, dz)
    }
    // La melena por la espalda, hasta media espalda, abriéndose un poco.
    piece(statics, lathe('melena', [
      [0.001, 0.0], [0.09, 0.04], [0.13, 0.18], [0.12, 0.34], [0.09, 0.44], [0.001, 0.46]
    ], 10), pelo, 0, 1.12, 0.14).scale.set(1.2, 1, 0.45)
    // Hombros al aire, con la piel.
    for (const side of [-1, 1]) piece(statics, ball(0.075, 12, 10), skin, side * shoulderX, SHOULDER, 0)

    // Capa con capucha, verde bosque.
    //
    // Vestida solo de cuero, la figura era una mancha parda de la cabeza a las
    // botas: al lado de un fusilero azul o de un tirador verde, parecía sin
    // acabar. La capa arregla las dos cosas a la vez — mete un color que no es
    // marrón y le cambia la silueta, que es lo que se reconoce de lejos.
    const capaTela = mat(0x3f5a37, 0.92)
    const capaOsc = mat(0x2c3f27, 0.94)
    const capa = piece(statics, new THREE.CylinderGeometry(0.21, 0.29, 0.56, 14, 1, true, Math.PI * 0.52, Math.PI * 0.96), capaTela, 0, 1.22, 0.02)
    capa.scale.z = 0.8
    // Capucha caída sobre la espalda, y el broche que la sujeta por delante.
    piece(statics, new THREE.SphereGeometry(0.21, 14, 10, 0, Math.PI * 2, 0, 1.15), capaTela, 0, 1.52, 0.14)
      .scale.set(1, 0.95, 0.8)
    piece(statics, tube(0.03, 0.03, 0.03, 8), bronze, 0, 1.47, -0.15)
    // Dobladillo y los pliegues de la espalda: sin ellos la capa es un cono liso.
    piece(statics, new THREE.CylinderGeometry(0.285, 0.295, 0.045, 14, 1, true, Math.PI * 0.52, Math.PI * 0.96), capaOsc, 0, 0.95, 0.02).scale.z = 0.8
    for (let i = 0; i < 5; i++) {
      const a = Math.PI * 0.58 + (i / 4) * Math.PI * 0.84
      piece(statics, box(0.025, 0.5, 0.02, 0.008), capaOsc, Math.sin(a) * 0.25, 1.22, Math.cos(a) * 0.2)
    }
    // Brazaletes de cuero: el arquero se protege el antebrazo de la cuerda.
    for (const side of [-1, 1]) piece(statics, tube(0.062, 0.068, 0.13, 10), leatherDark, side * 0.235, 1.13, -0.02)
  } else {
    // chaleco portaplacas con placa frontal y trasera. El de la Misilera es
    // mas corto: por debajo asoma la camiseta y por eso se lee como informal.
    piece(statics, box(0.38, informal ? 0.3 : 0.42, 0.24, 0.05), informal ? mat(0x4b5340, 0.9) : clothDark, 0, informal ? 1.3 : 1.24, 0)
    piece(statics, box(0.31, 0.3, 0.03, 0.01), gearDark, 0, 1.26, -0.13)
    piece(statics, box(0.33, 0.32, 0.03, 0.01), gearDark, 0, 1.26, 0.12)
    for (const side of [-1, 1]) {
      // La Misilera no lleva hombreras: van los hombros al aire.
      if (!informal) piece(statics, box(0.075, 0.26, 0.20, 0.03), webbing, side * (SH - 0.03), 1.30, 0, 0, 0, side * 0.1)
      piece(statics, box(0.09, 0.11, 0.07, 0.02), gear, side * 0.11, 1.14, -0.14)                  // cargadores
    }

    // Yugo de hombros. Los deltoides eran dos bolas colgadas de `figure` DESPUÉS
    // del fundido, o sea dos llamadas de dibujo sueltas por soldado. Aquí van
    // dentro, y de paso ensanchan la parte alta: desde 25° de picado el trapecio
    // se ve casi de plano y es lo que más define la silueta.
    piece(statics, box(SH * 2 + 0.06, 0.15, 0.27, 0.07), informal ? skin : clothDark, 0, 1.455, 0.01)
    for (const side of [-1, 1]) {
      piece(statics, cap(0.088, 0.10, 5, 10), informal ? skin : cloth, side * SH, 1.45, 0, 0, 0, Math.PI / 2)
      if (!informal) piece(statics, box(0.15, 0.10, 0.26, 0.05), webbing, side * (SH - 0.01), 1.50, 0.01, 0, 0, side * 0.24)
    }
    piece(statics, box(0.1, 0.1, 0.06, 0.02), gear, 0, 1.14, -0.14)
    // Cuello alto: entre el casco y el chaleco asomaba la piel desnuda, y desde
    // atrás era una mancha clara justo en el centro de la figura.
    piece(statics, tube(0.072, 0.078, 0.13, 10), faenaOsc, 0, 1.52, 0.01)
    // Botiquín colgado del costado de la mochila: en el pecho no lo veía nadie.
    piece(statics, box(0.07, 0.09, 0.05, 0.02), mat(0x6b2b22, 0.7), -0.185, 1.14, 0.235)

    if (key === 'gunner') {
      // Cinta de munición cruzando el hombro IZQUIERDO, por la espalda. Estaba
      // en el pecho con un comentario que decía "se le reconoce de espaldas":
      // la cámara mira desde atrás, así que era presupuesto gastado en la cara.
      for (let i = 0; i < 7; i++) {
        piece(statics, box(0.05, 0.035, 0.035, 0.008), mat(0xc9a63c, 0.4, 0.7),
          -0.19 + i * 0.031, 1.44 - i * 0.028, 0.135)
      }
      // Caja de munición en la cadera, con su cinta saliendo hacia el arma: es
      // lo que separa a un ametrallador de un fusilero con un arma más larga.
      const cajon = mat(0x3f4a3a, 0.6, 0.25)
      piece(statics, box(0.17, 0.15, 0.11, 0.02), cajon, 0.19, 0.99, -0.02)
      piece(statics, box(0.15, 0.03, 0.03, 0.01), gearDark, 0.19, 1.07, -0.02)
      for (let i = 0; i < 5; i++) {
        piece(statics, box(0.045, 0.03, 0.03, 0.006), mat(0xc9a63c, 0.4, 0.7),
          0.19 - i * 0.012, 1.09 + i * 0.03, -0.06 - i * 0.012, 0.3)
      }
      // Hombrera reforzada del lado que aguanta el arma.
      piece(statics, box(0.2, 0.09, 0.24, 0.04), mat(0x2f3630, 0.45, 0.35), -SH, 1.53, 0.01)
    }
    if (key === 'mortar') {
      // El tubo de repuesto y dos granadas a la espalda: el mortero se lleva a
      // cuestas, y así se le reconoce sin verle el arma.
      const tuboMat = mat(0x3a4038, 0.4, 0.5)
      piece(statics, tube(0.05, 0.055, 0.62, 10), tuboMat, -0.05, 1.28, 0.3, 0.35, 0, 0.45)
      piece(statics, box(0.14, 0.05, 0.14, 0.02), gearDark, -0.19, 1.0, 0.33, 0.35, 0, 0.45)
      for (const side of [-1, 1]) {
        const obus = new THREE.Group()
        obus.position.set(side * 0.17, 1.12, 0.29)
        obus.rotation.set(0.25, 0, side * 0.12)
        statics.add(obus)
        piece(obus, cap(0.045, 0.14, 5, 8), mat(0x556048, 0.55, 0.3), 0, 0, 0)
        piece(obus, tube(0.001, 0.045, 0.07, 8), mat(0x3a3f45, 0.4, 0.6), 0, 0.13, 0)
        for (let i = 0; i < 4; i++) {
          const a = (i / 4) * Math.PI * 2
          piece(obus, box(0.012, 0.05, 0.03, 0.004), mat(0x6b7256, 0.7), Math.cos(a) * 0.04, -0.1, Math.sin(a) * 0.04, 0, a, 0)
        }
      }
    }
    if (key === 'flamer') {
      // Delantal ignífugo (ya fundido, no cuesta) y la esclavina sobre los
      // hombros, que es la parte que sí se ve: capa clara sobre rojo profundo.
      piece(statics, box(0.36, 0.44, 0.05, 0.02), mat(0x8a7a5c, 0.95), 0, 1.06, -0.15)
      piece(statics, box(0.46, 0.26, 0.05, 0.03), mat(0x8a7a5c, 0.95), 0, 1.36, 0.15, -0.35)
      piece(statics, box(0.46, 0.04, 0.05, 0.015), leatherDark, 0, 1.22, 0.19)
    }
    if (key === 'capitan') {
      // Galones en las dos hombreras y la banda cruzada: el mando se lleva
      // encima, y desde atrás las hombreras son lo que más se ve.
      const oro = mat(0xd8b04a, 0.35, 0.8)
      for (const side of [-1, 1]) {
        for (let i = 0; i < 3; i++) {
          piece(statics, box(0.1, 0.016, 0.02, 0.005), oro, side * (SH - 0.02), 1.53, -0.06 + i * 0.05)
        }
      }
      piece(statics, box(0.06, 0.5, 0.02, 0.008), mat(0x6b1f1f, 0.9), 0, 1.2, -0.17, 0, 0, 0.55)
      // Las medallas, en el pecho, sobre la banda.
      for (let i = 0; i < 3; i++) {
        piece(statics, box(0.035, 0.05, 0.012, 0.004), oro, -0.1 + i * 0.05, 1.3, -0.185)
      }
    }

    // cinturón, cartucheras y pistolera
    piece(statics, tube(0.175, 0.175, 0.07, 16), webbing, 0, 0.96, 0)
    for (const [x, z] of [[-0.13, -0.1], [0.13, -0.1], [-0.15, 0.08], [0.15, 0.07]]) {
      piece(statics, box(0.09, 0.11, 0.07, 0.02), gear, x, 0.93, z)
    }
    piece(statics, box(0.08, 0.16, 0.06, 0.02), gearDark, 0.17, 0.82, 0.02)   // pistolera en el muslo
    piece(statics, box(0.055, 0.06, 0.03, 0.01), webbing, 0.17, 0.7, 0.02)

    // --- la mochila, que es donde de verdad hay que gastar la identidad ------
    // Desde 25° de picado la espalda ocupa más píxeles que la cara, el arma y
    // las piernas juntas, y hasta ahora era idéntica en seis de los siete tipos.
    if (key !== 'flamer') {
      piece(statics, box(0.30, 0.30, 0.15, 0.05), gear, 0, 1.24, 0.20)
      piece(statics, box(0.26, 0.05, 0.04, 0.015), gearDark, 0, 1.32, 0.28)
      piece(statics, box(0.26, 0.05, 0.04, 0.015), gearDark, 0, 1.16, 0.28)
    }
    // Asa de arrastre: asoma por encima del techo de la mochila, así que se ve.
    piece(statics, box(0.14, 0.045, 0.09, 0.022), gearDark, 0, 1.455, 0.115, -0.5)

    if (key === 'rifle') {
      piece(statics, cap(0.055, 0.24, 5, 10), clothDark, 0, 1.42, 0.22, 0, 0, Math.PI / 2)
      piece(statics, box(0.09, 0.15, 0.05, 0.02), gearDark, 0.09, 1.34, 0.28)          // radio
      piece(statics, cap(0.008, 0.34, 3, 6), steel, 0.09, 1.62, 0.27, 0.2)             // antena: silueta pura
    } else if (key === 'shotgun') {
      // Perfil rechoncho con la rueda de cartuchos roja.
      piece(statics, box(0.40, 0.20, 0.17, 0.05), gear, 0, 1.12, 0.21)
      piece(statics, tube(0.13, 0.13, 0.10, 12), gearDark, 0, 1.34, 0.24, Math.PI / 2)
      for (let i = 0; i < 5; i++) {
        const a = (i / 5) * Math.PI * 2
        piece(statics, tube(0.03, 0.03, 0.06, 6), mat(0x9c2f24, 0.5),
          Math.cos(a) * 0.085, 1.34 + Math.sin(a) * 0.085, 0.26, Math.PI / 2)
      }
    } else if (key === 'sniper') {
      piece(statics, cap(0.055, 0.52, 4, 8), clothDark, 0, 1.26, 0.25, 0, 0, 0.95)     // manta enrollada
      piece(statics, box(0.09, 0.09, 0.62, 0.03), gearDark, -0.02, 1.20, 0.27, 0.35)   // funda del rifle
      for (let i = 0; i < 6; i++) {
        adorno(statics, box(0.035, 0.17, 0.02, 0.008), mat(shade(spec.accent, 1.2), 0.97),
          -0.11 + i * 0.044, 1.05, 0.28, 0.2)                                          // tiras de camuflaje
      }
    } else if (key === 'gunner') {
      for (const [x, y] of [[-0.05, 1.14], [0.11, 1.30]]) {
        piece(statics, box(0.17, 0.13, 0.13, 0.02), gearDark, x, y, 0.23)
        piece(statics, box(0.175, 0.03, 0.135, 0.01), mat(0xc9a63c, 0.4, 0.7), x, y, 0.235)
      }
    } else if (key === 'mortar') {
      // Tres bombas de pie: el único tipo que se reconoce por el contorno de
      // arriba, porque rompen la línea de hombros.
      for (const x of [-0.09, 0, 0.09]) {
        piece(statics, cap(0.05, 0.13, 5, 8), mat(0x3a3f45, 0.5, 0.4), x, 1.44, 0.24)
        piece(statics, tube(0.05, 0.012, 0.07, 6), mat(0x3a3f45, 0.5, 0.4), x, 1.30, 0.24)
      }
    } else if (key === 'flamer') {
      // Los depósitos SON su mochila. Antes colgaban del grupo del arma, que se
      // hunde y se vuelca en reposo: el objeto más grande del modelo flotaba
      // detrás de la espalda y se bamboleaba.
      const tank = mat(0xb8452f, 0.45, 0.30)
      const tankDark = mat(0x8a3423, 0.5, 0.3)
      for (const side of [-1, 1]) {
        piece(statics, tube(0.085, 0.085, 0.40, 12), tank, side * 0.105, 1.22, 0.25)
        piece(statics, ball(0.085, 10, 8), tank, side * 0.105, 1.42, 0.25)
        piece(statics, ball(0.085, 10, 8), tankDark, side * 0.105, 1.02, 0.25)
      }
      piece(statics, box(0.32, 0.05, 0.05, 0.015), gearDark, 0, 1.34, 0.31)            // fleje
      // La manguera sale del hombro y se queda ahí: si intentara alcanzar el
      // arma, que se hunde 28 cm al bajarla, se leería fatal.
      for (let i = 0; i < 4; i++) {
        const t = i / 3
        piece(statics, cap(0.018, 0.09, 3, 6), mat(0x141619, 0.3, 0.6),
          0.105 - t * 0.03, 1.46 - t * 0.02, 0.24 - t * 0.16, -0.9 + t * 0.6)
      }
    }
  }

  // --- cabeza -----------------------------------------------------------------
  const headParts = new THREE.Group()
  piece(headParts, lathe('skull', [
    [0.001, -0.16], [0.075, -0.155], [0.115, -0.1], [0.14, -0.02],
    [0.15, 0.06], [0.135, 0.12], [0.09, 0.16], [0.001, 0.17]
  ], 16), skin, 0, 0, 0).scale.set(1.15, 1.25, 1.25)
  piece(headParts, box(0.115, 0.075, 0.09, 0.03), skin, 0, -0.11, -0.09)   // mandíbula
  piece(headParts, ball(0.028, 8, 6), skin, 0, -0.045, -0.185)             // nariz
  for (const side of [-1, 1]) piece(headParts, ball(0.032, 8, 6), skin, side * 0.16, -0.03, 0.01)
  piece(headParts, cap(0.06, 0.06, 6, 10), skin, 0, -0.21, 0.01)           // cuello

  // --- que no sean clones ------------------------------------------------------
  // Con el tablero lleno hay hasta veinte figuras a la vez, y de un mismo tipo
  // salían todas idénticas: una fila de fusileros se leía como una fila de
  // copias. Estos añadidos se sortean por soldado y se funden en la cabeza, así
  // que no cuestan ni una llamada de dibujo más.
  const sorteo = Math.random()

  if (key === 'capitan') {
    // El Capitán no lleva casco: boina ladeada con su chapa. Es el premio más
    // raro del juego, así que tiene que reconocerse de un vistazo en el tablero
    // sin leer ninguna etiqueta.
    const boina = mat(0x2f3a2a, 0.9)
    piece(headParts, new THREE.SphereGeometry(0.2, 14, 10, 0, Math.PI * 2, 0, 1.25), boina, 0, 0.055, 0.01)
      .scale.set(1.08, 0.72, 1.1)
    piece(headParts, tube(0.185, 0.19, 0.035, 14), boina, 0, -0.01, 0.01)
    // El vuelo de la boina, caído hacia un lado.
    piece(headParts, ball(0.085, 10, 8), boina, -0.17, 0.05, 0.02).scale.set(1, 0.5, 1)
    piece(headParts, box(0.055, 0.06, 0.012, 0.006), mat(0xd8b04a, 0.35, 0.8), 0.11, 0.06, -0.14)
    // Barba corta y ceño: la cara del que lleva años en esto.
    piece(headParts, box(0.13, 0.055, 0.075, 0.02), mat(0x3f3a34, 0.9), 0, -0.125, -0.095)
    for (const side of [-1, 1]) {
      piece(headParts, box(0.045, 0.012, 0.012, 0.004), mat(0x2e2a24, 0.85), side * 0.055, 0.035, -0.178)
      piece(headParts, ball(0.015, 6, 5), mat(0x2a1d14, 0.4), side * 0.052, 0.005, -0.176)
    }
  } else if (informal) {
    // Sin casco: gorra ladeada y coleta alta. La coleta es lo que la distingue
    // desde atras, que es como mas se ve a un soldado en este juego.
    const gorra = mat(0x5d6340, 0.9)
    const crin = mat(0x3a2418, 0.85)
    piece(headParts, new THREE.SphereGeometry(0.195, 14, 10, 0, Math.PI * 2, 0, 1.2), gorra, 0, 0.045, 0.01)
      .scale.set(1.05, 0.8, 1.05)
    piece(headParts, box(0.2, 0.03, 0.14, 0.012), gorra, 0, -0.01, -0.15)   // visera
    // La coleta: arranca de la nuca y cae por la espalda.
    piece(headParts, ball(0.075, 10, 8), crin, 0, 0.02, 0.17)
    const cola = piece(headParts, cap(0.055, 0.26, 6, 10), crin, 0, -0.1, 0.22)
    cola.rotation.x = -0.45
    piece(headParts, tube(0.062, 0.062, 0.03, 8), mat(0x22242a, 0.8), 0, 0.01, 0.19)
  } else if (ancient) {
    // Sin casco: la melena castaña con raya al medio, los mechones que caen a
    // los lados de la cara y la trenza fina, las cejas oscuras y los labios.
    // El pelo es un casquete abierto por delante: cubre la coronilla, la nuca y
    // los lados, y deja la cara al aire. Envolviendo la cabeza entera la tapaba.
    piece(headParts, new THREE.SphereGeometry(0.2, 16, 10, Math.PI / 2 - 2.1, 4.2, 0, 2.3), pelo, 0, 0.03, 0.02).scale.set(1.1, 1.12, 1.2)
    piece(headParts, new THREE.SphereGeometry(0.205, 16, 6, 0, Math.PI * 2, 0, 0.85), pelo, 0, 0.035, 0.0).scale.set(1.1, 1.1, 1.18)
    piece(headParts, box(0.012, 0.02, 0.2, 0.004), mat(0x3f2616, 0.85), 0, 0.225, -0.02)        // raya
    for (const side of [-1, 1]) {
      piece(headParts, box(0.05, 0.28, 0.06, 0.02), pelo, side * 0.155, -0.12, -0.08, 0.1, 0, side * 0.08)   // mechones
      piece(headParts, box(0.045, 0.012, 0.012, 0.004), mat(0x3a2414, 0.8), side * 0.055, 0.04, -0.183)     // cejas
      piece(headParts, ball(0.016, 6, 5), mat(0x2a1d14, 0.4), side * 0.052, 0.0, -0.18)                    // ojos
    }
    piece(headParts, box(0.05, 0.014, 0.012, 0.005), mat(0xa85a4a, 0.6), 0, -0.1, -0.175)           // labios
    for (let i = 0; i < 5; i++) {
      piece(headParts, ball(0.028 - i * 0.002, 6, 5), mat(0x4a2c18, 0.85), 0.12, -0.12 - i * 0.05, 0.1)   // trenza
    }
  } else if (lean) {
    piece(headParts, lathe('hood', [
      [0.001, 0.245], [0.15, 0.2], [0.22, 0.06], [0.235, -0.07], [0.22, -0.19], [0.16, -0.235], [0.001, -0.245]
    ], 14), clothDark, 0, 0.02, 0.01)
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2
      // Una de cada cuatro tiras trepa a la coronilla: rompe la cúpula lisa, que
      // es la superficie que la cámara ve más de plano. Cero piezas nuevas.
      const alto = i % 4 === 0
      adorno(headParts, box(0.035, 0.19, 0.025, 0.01), mat(shade(spec.accent, 1.2), 0.97),
        Math.cos(a) * 0.18, alto ? 0.14 : -0.2 - (i % 3) * 0.05, Math.sin(a) * 0.18, 0.24, a, 0)
    }
  } else if (heavy) {
    piece(headParts, lathe('helmF', [
      [0.001, 0.235], [0.115, 0.215], [0.185, 0.11], [0.215, -0.02], [0.215, -0.14], [0.175, -0.19], [0.001, -0.195]
    ], 16), mat(0x3c4038, 0.30, 0.20), 0, 0.02, 0)
    piece(headParts, box(0.24, 0.1, 0.06, 0.02), mat(0x14181e, 0.12, 0.75), 0, -0.02, -0.15)   // visor
    // La placa superior ya era una marca de coronilla, pero estaba apagada al
    // 52%: a pleno color, sobre un casco oscuro, identifica la unidad desde arriba.
    piece(headParts, box(0.28, 0.05, 0.19, 0.02), mat(spec.color, 0.4, 0.3), 0, 0.155, 0.01)
    piece(headParts, box(0.06, 0.05, 0.05, 0.015), gearDark, 0.17, 0.02, -0.06)               // linterna
  } else {
    // Casco apagado y disco de tipo encima: lo que se ve de plano lleva el color.
    piece(headParts, lathe('helm', [
      [0.001, 0.23], [0.105, 0.21], [0.175, 0.12], [0.205, 0.0], [0.215, -0.06], [0.001, -0.065]
    ], 16), mat(0x4b4f42, 0.34, 0.16), 0, 0.02, 0)

    // Funda de tela sobre el casco, a uno de cada tres. Cambia la silueta de la
    // coronilla, que es lo que la cámara ve más de plano.
    if (sorteo < 0.34) {
      piece(headParts, lathe('funda', [
        [0.001, 0.245], [0.112, 0.222], [0.184, 0.126], [0.216, 0.0], [0.226, -0.07], [0.001, -0.075]
      ], 14), faenaOsc, 0, 0.02, 0)
      for (let i = 0; i < 5; i++) {                                        // jirones de camuflaje
        const a = (i / 5) * Math.PI * 2 + 0.4
        adorno(headParts, box(0.03, 0.1, 0.02, 0.008), faena,
          Math.cos(a) * 0.17, 0.05, Math.sin(a) * 0.17, 0.3, a, 0)
      }
    }
    piece(headParts, tube(0.115, 0.125, 0.014, 12), cloth, 0, 0.212, 0.015)       // disco de tipo
    piece(headParts, box(0.22, 0.10, 0.07, 0.025), gearDark, 0, -0.075, 0.145)    // cubrenuca
    piece(headParts, box(0.17, 0.03, 0.05, 0.012), gearDark, 0, 0.105, 0.115)     // cinta trasera
    piece(headParts, box(0.16, 0.03, 0.05, 0.01), gearDark, 0, -0.03, -0.16)      // cinta del casco
    // `cloth` en vez de `clothDark` a propósito: así el disco no añade un
    // material nuevo al fundido de la cabeza y sale gratis en llamadas de dibujo.
    piece(headParts, box(0.06, 0.07, 0.04, 0.015), cloth, 0.15, 0.05, 0.08)       // parche lateral
    piece(headParts, box(0.055, 0.05, 0.04, 0.01), steel, 0, 0.09, -0.14)         // soporte de gafas
    piece(headParts, box(0.2, 0.05, 0.05, 0.015), mat(0x14181e, 0.2, 0.6), 0, -0.02, -0.145)
    piece(headParts, box(0.04, 0.05, 0.05, 0.015), gearDark, -0.14, -0.06, 0.02)  // auricular
  }

  // Pañuelo tapando la boca: a poco más de un tercio de la tropa, y a ninguno de
  // época. Es el detalle que más cambia la cara desde cerca por menos piezas.
  if (!ancient && sorteo > 0.55) {
    piece(headParts, lathe('pañuelo', [
      [0.001, 0.02], [0.14, -0.02], [0.17, -0.09], [0.15, -0.17], [0.001, -0.2]
    ], 12), sorteo > 0.8 ? faenaOsc : mat(shade(spec.accent, 1.25), 0.95), 0, -0.02, 0.01)
  }
  // Gafas subidas a la frente, a otro tercio. Nunca junto con la funda del casco:
  // dos añadidos a la vez en una cabeza de veinte píxeles se convierten en una masa.
  if (!ancient && sorteo > 0.34 && sorteo < 0.55) {
    piece(headParts, tube(0.16, 0.165, 0.05, 12), gearDark, 0, 0.115, 0, Math.PI / 2)
    piece(headParts, box(0.17, 0.06, 0.03, 0.01), mat(0x2a3a44, 0.15, 0.5), 0, 0.125, -0.15)
  }

  const head = bake(headParts)
  head.position.set(0, 1.66, 0)
  figure.add(head)

  const body = bake(statics)
  figure.add(body)

  // --- extremidades -----------------------------------------------------------
  // Postura de tirador: cuerpo ligeramente ladeado, pierna de apoyo atrás,
  // brazo de disparo cerrado sobre la empuñadura y brazo de apoyo cruzado bajo
  // el guardamanos. Los dos brazos hacen cosas distintas, como en la realidad.
  const limbs = {}
  const jit = () => (Math.random() - 0.5) * 0.1
  // Ojo con el signo: girar en +X lleva el miembro hacia delante. El codo se
  // cierra hacia delante (positivo) y la rodilla hacia atrás (negativo). Con el
  // codo en negativo, las manos acababan a la espalda y el arma sin sujetar.
  const armPose = { armL: 0.46 + jit(), armR: 0.3 + jit() }
  const armBend = { armL: 1.26, armR: 1.58 }
  const armRoll = { armL: 0.34, armR: -0.26 }
  const legPose = { legL: 0.26 + jit(), legR: -0.2 + jit() }
  const legBend = { legL: -0.3, legR: -0.16 }

  // La arquera va con los brazos al aire y los brazaletes largos de cuero; las
  // piernas, con calzas de cuero y botas altas con la vuelta caída.
  const armMat = ancient || informal ? skin : faena
  const legMat = ancient ? calzas : informal ? mat(0x6f7348, 0.9) : trousers

  for (const [name, side] of [['armL', -1], ['armR', 1]]) {
    const arm = limb({
      length: 0.62, thickness: ancient ? 0.052 : 0.062, material: armMat, lowerMat: armMat,
      bend: armBend[name],   // sin material propio de articulación: una malla menos por tramo
      end: box(0.07, 0.085, 0.095, 0.03), endMat: ancient ? leatherDark : glove, endOffset: -0.03,
      // Todo esto se funde dentro del tramo en vez de colgarse suelto después.
      extraUpper: ancient || informal
        ? null
        : up => {
            // Brazalete estrecho, no una hombrera: el deltoides que cuelga del
            // yugo YA va del color de la unidad, y al añadir aquí un anillo
            // ancho los dos se sumaban y el hombro quedaba como un flotador.
            piece(up, tube(0.072, 0.076, 0.055, 10), cloth, 0, -0.17, 0)
            piece(up, box(0.1, 0.09, 0.11, 0.03), faenaOsc, 0, -0.29, 0)
          },
      extraLower: ancient
        ? lo => {
            // Brazalete largo, de la muñeca casi al codo, con sus correas.
            piece(lo, tube(0.066, 0.058, 0.24, 10), leatherDark, 0, -0.2, 0)
            for (const y of [-0.12, -0.2, -0.28]) piece(lo, tube(0.069, 0.069, 0.015, 10), leather, 0, y, 0)
          }
        : lo => piece(lo, tube(0.07, 0.072, 0.07, 8), faenaOsc, 0, -0.31, 0)   // puño
    })
    arm.position.set(side * shoulderX, SHOULDER, 0)
    arm.rotation.set(armPose[name], 0, armRoll[name])
    figure.add(arm)
    limbs[name] = arm
  }
  for (const [name, side] of [['legL', -1], ['legR', 1]]) {
    const boot = mat(0x201c17, 0.85)
    const leg = limb({
      // Con el pantalón corto, la pantorrilla va al aire: el muslo lleva el
      // color de la prenda y de la rodilla abajo es piel.
      length: 0.9, thickness: 0.085, material: legMat, lowerMat: informal ? skin : legMat,
      bend: legBend[name],
      extraUpper: ancient ? null : up => {
        // Bolsillo de muslo: el pantalón de faena tiene uno enorme y es lo que
        // más lo separa de una pernera lisa.
        piece(up, box(0.075, 0.15, 0.11, 0.03), faenaOsc, side * 0.075, -0.2, -0.01)
        piece(up, box(0.075, 0.03, 0.11, 0.012), webbing, side * 0.075, -0.13, -0.01)
      },
      end: box(0.11, 0.075, 0.26, 0.03), endMat: ancient ? leatherDark : boot, endOffset: -0.06,
      // La suela va en el pie, que gira en el tobillo; la caña y la rodillera
      // se quedan en la pantorrilla, que es donde están de verdad.
      tobillo: true,
      extraPie: p => piece(p, box(ancient ? 0.115 : 0.115, 0.05, ancient ? 0.27 : 0.28, 0.02),
        ancient ? mat(0x2a1a0f, 0.9) : boot, 0, -0.028, -0.055),
      extraLower: ancient
        ? lo => {
            // Bota alta hasta la rodilla, con la vuelta caída arriba y dos
            // correas con hebilla en la caña.
            piece(lo, tube(0.092, 0.085, 0.36, 10), leatherDark, 0, -0.26, 0)
            piece(lo, tube(0.108, 0.098, 0.08, 10), leather, 0, -0.07, 0)
            for (const y of [-0.2, -0.32]) {
              piece(lo, tube(0.095, 0.095, 0.02, 10), mat(0x2a1a0f, 0.9), 0, y, 0)
              piece(lo, box(0.025, 0.025, 0.01, 0.005), bronze, 0.09, y, -0.02)
            }
          }
        : lo => {
            piece(lo, box(0.11, 0.1, 0.06, 0.03), gearDark, 0, -0.02, -0.06)     // rodillera
            // Polaina sobre la caña: parte la pierna en tres tramos y es lo que
            // impide que se lea como un tubo de un solo color.
            piece(lo, tube(0.09, 0.094, 0.13, 10), faenaOsc, 0, -0.25, 0)
            // La caña es lo único que evita que el tobillo se lea como un
            // ladrillo; el resto del detalle de la bota mide cuatro píxeles.
            piece(lo, cap(0.078, 0.09, 5, 10), boot, 0, -0.34, 0)
          }
    })
    leg.position.set(side * 0.115, HIP, 0)
    leg.rotation.x = legPose[name]
    figure.add(leg)
    limbs[name] = leg
  }


  // --- arma en las manos ------------------------------------------------------
  const weapon = new THREE.Group()
  const built = buildWeapon(key)
  weapon.add(built)
  // El arma queda fuera del grupo ladeado: el cuerpo va de perfil pero el cañón
  // sigue apuntando recto por el carril, que es hacia donde dispara.
  const weaponRest = new THREE.Vector3(0.2, 1.26, -0.42)
  weapon.position.copy(weaponRest)
  weapon.rotation.set(0.05, 0, 0)
  g.add(weapon)

  const flash = montarFogonazo(built)
  weapon.add(flash)

  g.add(contactShadow(heavy ? 0.95 : 0.85))
  g.userData.limbs = limbs
  g.userData.head = head
  g.userData.weapon = weapon
  g.userData.flash = flash
  // El cañón que se pone al rojo y el puerto por donde salta la vaina. Se
  // guardan resueltos: buscarlos en cada disparo sería recorrer el arma entera.
  g.userData.canon = built.userData.canon
  g.userData.puerto = built.userData.puerto
  // Empieza negro, así que `marcarBrillo` no lo ve venir: hay que apuntarlo a
  // mano para que el rojo del acero resplandezca cuando llegue.
  if (built.userData.canon) brilla(built.userData.canon)
  g.userData.rest = { arm: armPose, leg: legPose, armBend, legBend, armRoll, weaponRest, headY: 1.66 }
  g.userData.build = 0.96 + Math.random() * 0.1
  g.scale.setScalar(g.userData.build)

  // Postura de perfil, con la cabeza girada de vuelta hacia el objetivo.
  // Ladeo hacia el otro lado: así la mano de disparo va atrás y afuera y la de
  // apoyo delante, que es como se sujeta un fusil — y deja el arma a la vista.
  g.userData.figure = figure
  g.userData.stance = -0.46 + (Math.random() - 0.5) * 0.12
  figure.rotation.y = g.userData.stance
  g.userData.headYaw = -g.userData.stance * 0.75 + (Math.random() - 0.5) * 0.14
  head.rotation.y = g.userData.headYaw
  // Las manos van al arma cada fotograma (ver `cuerpo.js`).
  g.userData.manos = crearManosDePiezas({ figure, limbs, weapon, key, rest: g.userData.rest })
  return g
}

// ---------------------------------------------------------------------------
// zombis: mismo esqueleto humano, pero demacrado, torcido y roto. Cada ejemplar
// se genera con sus propias heridas, su tono de piel y sus taras.
// ---------------------------------------------------------------------------
const RIB_PROFILE = [
  [0.001, 0.00], [0.14, 0.02], [0.155, 0.09], [0.135, 0.17],
  [0.11, 0.25], [0.135, 0.34], [0.165, 0.43], [0.17, 0.51],
  [0.15, 0.575], [0.1, 0.62], [0.001, 0.635]
]

function placeholderZombie (spec) {
  const g = new THREE.Group()
  const statics = new THREE.Group()
  const rnd = Math.random

  const skinHex = jitterColor(spec.color, 0.16)
  const flesh = mat(skinHex, 0.88)
  const fleshDark = mat(shade(skinHex, 0.78), 0.9)
  const rot = mat(jitterColor(spec.accent, 0.14), 0.92)
  const rags = mat(shade(spec.accent, 0.48), 0.99)
  const ragsAlt = mat(shade(spec.accent, 0.62), 0.99)
  const bone = mat(0xd9cdb0, 0.62)
  const gore = mat(0x6b1a14, 0.45)
  const dark = mat(0x120c07, 0.4)

  // Por escala, no por nombre: comparar contra el nombre se rompe en cuanto se
  // renombra una unidad, y eso ya pasó al cambiar "Tanque" por "Coloso".
  const bulky = spec.boss || (spec.scale ?? 1) >= 1.5
  const HIP = 0.84
  const SHOULDER = 1.42
  const shoulderX = bulky ? 0.28 : 0.2

  // Tronco colgando de un pivote inclinado: la joroba es la firma de la silueta.
  const lean = new THREE.Group()
  lean.rotation.x = -0.3 - rnd() * 0.14
  lean.rotation.z = (rnd() - 0.5) * 0.1
  lean.position.y = HIP
  g.add(lean)
  const trunk = new THREE.Group()

  const torso = piece(trunk, lathe('ribcage', RIB_PROFILE, 16), flesh, 0, 0, 0)
  torso.scale.set(bulky ? 1.5 : 1, 1, bulky ? 1.35 : 0.86)

  if (bulky) {
    piece(trunk, ball(0.26, 14, 12), flesh, 0, 0.24, -0.16).scale.set(1.3, 1, 1)   // barrigón
    for (let i = 0; i < 4; i++) {
      piece(trunk, box(0.52, 0.07, 0.34, 0.03), mat(0xcfc7b4, 0.8), 0, 0.14 + i * 0.08, -0.06, 0, 0, (rnd() - 0.5) * 0.2)
    }
  }

  // camisa reventada: cuello, media manga y jirones sueltos por el bajo
  piece(trunk, lathe('shirt', [
    [0.001, 0.3], [0.15, 0.31], [0.175, 0.42], [0.185, 0.5], [0.16, 0.57], [0.1, 0.61], [0.001, 0.62]
  ], 14), rags, 0, 0, 0).scale.set(bulky ? 1.5 : 1.06, 1, bulky ? 1.35 : 0.92)
  for (let i = 0; i < 9; i++) {
    const a = (i / 9) * Math.PI * 2
    const r = (bulky ? 0.26 : 0.17)
    adorno(trunk, box(0.06, 0.14 + rnd() * 0.12, 0.02, 0.008), i % 2 ? rags : ragsAlt,
      Math.cos(a) * r, 0.24 - rnd() * 0.1, Math.sin(a) * r * 0.9, rnd() * 0.4, a, (rnd() - 0.5) * 0.5)
  }

  // costillar y clavículas al aire por el costado abierto
  for (let i = 0; i < 4; i++) {
    adorno(trunk, cap(0.019, 0.2, 3, 8), bone, 0.05, 0.3 + i * 0.075, -0.12, 0, 0, Math.PI / 2 + 0.14)
  }
  piece(trunk, ball(0.09, 10, 8), gore, -0.1, 0.36, -0.14).scale.set(1, 1.3, 0.6)   // herida abierta
  for (const side of [-1, 1]) {
    piece(trunk, cap(0.016, 0.13, 3, 6), bone, side * 0.09, 0.55, -0.09, 0, 0, Math.PI / 2 + side * 0.35)
  }
  // vértebras marcadas en la espalda
  for (let i = 0; i < 6; i++) adorno(trunk, ball(0.026, 8, 6), fleshDark, 0, 0.24 + i * 0.065, 0.13)

  // --- lo que no es humano ----------------------------------------------------
  // Cristales de espora saliendo de la espalda y el hombro. Son lo primero que
  // se ve de lejos y lo que dice, sin texto, que esto no es un cadáver normal.
  const spore = glow(0x7dff9e, 1.7)
  const sporeDim = glow(0x39d17a, 0.9)
  const crests = bulky ? 7 : 4
  for (let i = 0; i < crests; i++) {
    const t = i / crests
    const h = 0.1 + rnd() * (bulky ? 0.26 : 0.16)
    piece(trunk, tube(0.001, 0.035 + rnd() * 0.02, h, 5), i % 2 ? spore : sporeDim,
      (rnd() - 0.5) * 0.14, 0.26 + t * 0.34, 0.12 + rnd() * 0.05,
      -0.5 - rnd() * 0.5, rnd() * 3, (rnd() - 0.5) * 0.6)
  }
  for (const side of [-1, 1]) {
    piece(trunk, tube(0.001, 0.03, 0.16 + rnd() * 0.1, 5), spore,
      side * 0.16, 0.5, 0.02, -0.3, 0, side * 0.9)
  }

  // Venas de espora recorriendo el pecho: la cosa respirando bajo la piel.
  for (let i = 0; i < 5; i++) {
    adorno(trunk, cap(0.012, 0.07 + rnd() * 0.09, 3, 5), sporeDim,
      (rnd() - 0.5) * 0.24, 0.24 + rnd() * 0.3, -0.13, rnd() * 0.5, 0, (rnd() - 0.5) * 1.4)
  }

  // Tentáculos cortos colgando de las costillas abiertas.
  for (let i = 0; i < 3; i++) {
    const a = -0.5 + i * 0.5
    piece(trunk, cap(0.022, 0.14, 4, 7), fleshDark,
      Math.sin(a) * 0.13, 0.18 - i * 0.03, -0.16, 0.5 + rnd() * 0.4, 0, a)
    piece(trunk, ball(0.026, 8, 6), sporeDim, Math.sin(a) * 0.16, 0.05 - i * 0.03, -0.19)
  }

  // --- cabeza -----------------------------------------------------------------
  const headParts = new THREE.Group()
  piece(headParts, lathe('zskull', [
    [0.001, -0.17], [0.07, -0.16], [0.11, -0.1], [0.135, -0.01],
    [0.145, 0.07], [0.125, 0.13], [0.08, 0.165], [0.001, 0.175]
  ], 14), flesh, 0, 0, 0).scale.set(1.1, 1.2, 1.2)

  // Cuencas hundidas con el ojo encendido por dentro: la espora mira desde
  // detrás de la cara del huésped.
  for (const side of [-1, 1]) {
    piece(headParts, ball(0.055, 10, 8), dark, side * 0.075, -0.005, -0.115)
    piece(headParts, ball(0.032, 8, 6), glow(0xa8ff6e, 1.6), side * 0.078, -0.01, -0.14)
    piece(headParts, box(0.07, 0.022, 0.03, 0.008), fleshDark, side * 0.078, 0.05, -0.13, 0, 0, side * 0.3)  // ceja
    // Ojo secundario: el par de más es lo que rompe la cara humana.
    piece(headParts, ball(0.02, 8, 6), glow(0x7dff9e, 1.3), side * 0.115, -0.075, -0.115)
  }
  piece(headParts, ball(0.023, 8, 6), glow(0xa8ff6e, 1.5), 0, 0.075, -0.115)   // tercer ojo
  piece(headParts, ball(0.022, 8, 6), fleshDark, 0, -0.06, -0.16)          // nariz rota
  // mandíbula descolgada con dentadura
  const jaw = new THREE.Group()
  jaw.position.set(0, -0.11, -0.03)
  jaw.rotation.x = 0.5 + rnd() * 0.25
  headParts.add(jaw)
  piece(jaw, box(0.12, 0.06, 0.11, 0.025), fleshDark, 0, -0.03, -0.04)
  for (let i = 0; i < 5; i++) piece(jaw, box(0.016, 0.026, 0.014, 0.004), bone, -0.04 + i * 0.02, 0.005, -0.085)
  for (let i = 0; i < 5; i++) piece(headParts, box(0.016, 0.026, 0.014, 0.004), bone, -0.04 + i * 0.02, -0.095, -0.115)
  piece(headParts, cap(0.05, 0.05, 6, 10), flesh, 0, -0.22, 0.01)          // cuello
  piece(headParts, cap(0.013, 0.1, 3, 6), bone, 0.04, -0.21, 0.03, 0.3)    // vértebra asomando

  // pelo a mechones y un desgarro en el cuero cabelludo
  for (let i = 0; i < 7; i++) {
    piece(headParts, box(0.04, 0.09 + rnd() * 0.06, 0.03, 0.01), rot,
      (rnd() - 0.5) * 0.2, 0.13 + rnd() * 0.05, (rnd() - 0.5) * 0.22, rnd() * 0.6, 0, (rnd() - 0.5) * 0.9)
  }
  piece(headParts, ball(0.05, 8, 6), gore, 0.07, 0.09, 0.06).scale.set(1, 0.5, 1)

  // Mandíbulas laterales: la boca del huésped se abrió en dos para dejar salir
  // lo que hay dentro. Con esto ya no hay forma de confundirlo con un humano.
  for (const side of [-1, 1]) {
    piece(headParts, cap(0.022, 0.07, 4, 6), fleshDark, side * 0.11, -0.1, -0.11, 0.5, 0, side * 0.75)
    piece(headParts, cap(0.013, 0.05, 3, 5), bone, side * 0.145, -0.145, -0.13, 0.7, 0, side * 0.9)
  }
  // Espinas de espora coronando el cráneo.
  for (let i = 0; i < 3; i++) {
    piece(headParts, tube(0.001, 0.02, 0.09 + rnd() * 0.06, 5), glow(0x7dff9e, 1.5),
      (rnd() - 0.5) * 0.13, 0.19, 0.02 + (rnd() - 0.5) * 0.1, -0.35 - rnd() * 0.4, 0, (rnd() - 0.5) * 0.7)
  }

  if (spec.armor) {
    piece(trunk, box(0.44, 0.4, 0.3, 0.05), mat(0x59626d, 0.55, 0.6), 0, 0.4, -0.02)
    piece(trunk, box(0.5, 0.06, 0.32, 0.02), mat(0x3d454e, 0.55, 0.58), 0, 0.62, -0.02)
    for (const side of [-1, 1]) piece(trunk, box(0.13, 0.14, 0.2, 0.05), mat(0x4f5862, 0.55, 0.55), side * 0.24, 0.58, 0)
    piece(headParts, lathe('zhelm', [
      [0.001, 0.235], [0.105, 0.21], [0.17, 0.105], [0.2, -0.01], [0.2, -0.08], [0.001, -0.085]
    ], 14), mat(0x49525c, 0.55, 0.58), 0, 0.02, 0)
    piece(headParts, box(0.2, 0.05, 0.05, 0.015), mat(0x2b3138, 0.5, 0.7), 0, -0.01, -0.14)
  }

  if (spec.rangedAttack) {
    // buche y garganta hinchados: se ve venir el escupitajo
    piece(trunk, ball(0.19, 14, 10), mat(shade(skinHex, 1.35), 0.25), 0, 0.42, -0.16).scale.set(1.1, 0.85, 0.8)
    piece(headParts, ball(0.075, 10, 8), mat(shade(skinHex, 1.4), 0.25), 0, -0.19, -0.07)
    for (let i = 0; i < 5; i++) {
      piece(trunk, ball(0.04, 8, 6), mat(0xc8f04e, 0.15), (rnd() - 0.5) * 0.3, 0.34 + rnd() * 0.2, -0.28)
    }
  }

  // --- los cuatro con maneras -------------------------------------------------
  // Una mecánica que no se ve venir no es una mecánica, es una trampa. Cada uno
  // lleva encima la señal de lo que va a hacer, y a tamaño suficiente para
  // leerse desde el fondo de la carretera.

  // Saltador: piernas de saltamontes y un fuelle de espora en la espalda que es
  // de donde sale el impulso.
  if (spec.salta) {
    piece(trunk, ball(0.2, 12, 10), glow(0x7dffe4, 1.2), 0, 0.34, 0.16).scale.set(1.1, 0.9, 0.7)
    for (const side of [-1, 1]) {
      piece(trunk, cap(0.03, 0.3, 4, 6), sporeDim, side * 0.13, 0.2, 0.16, 0.6, 0, side * 0.2)
    }
  }

  // Revientaesporas: una bolsa enorme y tirante, con las venas a punto de
  // reventar. Si el jugador ve eso y aun así apiña la tropa, es cosa suya.
  if (spec.revienta) {
    const bolsa = piece(trunk, ball(0.34, 14, 12), mat(shade(skinHex, 1.25), 0.45), 0, 0.42, 0.06)
    bolsa.scale.set(1.15, 1.05, 1.2)
    for (let i = 0; i < 10; i++) {
      const a = (i / 10) * Math.PI * 2
      piece(trunk, cap(0.02, 0.26, 3, 5), glow(0xffd24a, 1.4),
        Math.cos(a) * 0.3, 0.42 + Math.sin(a) * 0.24, 0.16, 0, 0, a + Math.PI / 2)
    }
    piece(trunk, ball(0.13, 10, 8), glow(0xffb03a, 1.9), 0, 0.42, 0.34)
  }

  // Injertadora: brazos de tentáculo que llegan a los de al lado, y un halo
  // verde que se ve desde lejos. Es la que hay que matar primero.
  if (spec.injerta) {
    for (let i = 0; i < 5; i++) {
      const a = (i / 5) * Math.PI * 2
      piece(trunk, cap(0.026, 0.44, 4, 7), glow(0x9dffb8, 1.5),
        Math.cos(a) * 0.2, 0.5 + rnd() * 0.1, Math.sin(a) * 0.16,
        -0.8 - rnd() * 0.4, a, (rnd() - 0.5) * 0.7)
      piece(trunk, ball(0.045, 8, 6), glow(0xd8ffe4, 2.2), Math.cos(a) * 0.34, 0.74, Math.sin(a) * 0.26)
    }
    piece(headParts, lathe('corona', [
      [0.001, 0.3], [0.13, 0.24], [0.19, 0.1], [0.19, 0.04], [0.001, 0.02]
    ], 12), glow(0xffa8d4, 1.1), 0, 0.06, 0)
  }

  // Escarbador: manos de pala y cabeza acorazada de topo. Se lee "esto excava"
  // antes de que excave nada.
  if (spec.escarba) {
    for (const side of [-1, 1]) {
      piece(trunk, box(0.2, 0.06, 0.3, 0.02), mat(0x6b5638, 0.9), side * 0.26, 0.12, -0.1, 0, side * 0.3, 0)
    }
    piece(headParts, lathe('morro', [
      [0.001, 0.02], [0.1, -0.02], [0.13, -0.12], [0.08, -0.22], [0.001, -0.26]
    ], 12), mat(shade(skinHex, 0.7), 0.75), 0, -0.04, -0.12)
    for (let i = 0; i < 4; i++) {
      piece(headParts, tube(0.001, 0.022, 0.11, 5), bone,
        -0.06 + i * 0.04, -0.14, -0.22, Math.PI / 2 + 0.3, 0, 0)
    }
  }

  const head = bake(headParts)
  head.position.set((rnd() - 0.5) * 0.04, 0.78, -0.05)
  head.rotation.set(rnd() * 0.2, (rnd() - 0.5) * 0.5, (rnd() - 0.5) * 0.4)
  trunk.add(head)
  lean.add(bake(trunk))

  // --- extremidades -----------------------------------------------------------
  const limbs = {}
  const barefoot = rnd() < 0.4
  const boneArm = rnd() < 0.3      // a uno de cada tres se le ve el hueso del antebrazo

  for (const [name, side] of [['armL', -1], ['armR', 1]]) {
    const exposed = boneArm && side < 0
    const arm = limb({
      length: 0.76, thickness: 0.058, material: flesh,
      lowerMat: exposed ? bone : flesh,
      bend: -0.28 - rnd() * 0.5,
      end: box(0.07, 0.06, 0.11, 0.025), endMat: rot, endOffset: -0.04,
      // Garras y hombro fundidos dentro del tramo. Sueltos eran cuatro llamadas
      // de dibujo por brazo, ocho por huésped: con la horda en pantalla, más de
      // doscientas que no tenían por qué existir.
      extraUpper: up => piece(up, ball(0.075, 10, 8), flesh, 0, 0, 0),
      extraLower: lo => {
        for (let i = 0; i < 3; i++) {
          piece(lo, cap(0.014, 0.05, 3, 6), rot, -0.025 + i * 0.025, -0.44, -0.1, 0.7)
        }
      }
    })
    arm.position.set(side * shoulderX, SHOULDER, 0)
    arm.rotation.set(1.24 - side * 0.14 + (rnd() - 0.5) * 0.34, 0, (rnd() - 0.5) * 0.32)
    g.add(arm)
    limbs[name] = arm
    arm.userData.restBend = arm.userData.lower.rotation.x
  }
  for (const [name, side] of [['legL', -1], ['legR', 1]]) {
    const leg = limb({
      length: 0.86, thickness: 0.078, material: rags, lowerMat: rnd() < 0.5 ? flesh : rags,
      bend: -0.14 - rnd() * 0.24,
      end: box(0.1, 0.07, 0.24, 0.03), endMat: barefoot && side < 0 ? flesh : rot, endOffset: -0.05
    })
    leg.position.set(side * 0.11, HIP, 0)
    leg.rotation.z = (rnd() - 0.5) * 0.14
    g.add(leg)
    limbs[name] = leg
    leg.userData.restBend = leg.userData.lower.rotation.x
  }

  g.add(contactShadow(spec.boss ? 1.5 : 0.95))
  g.userData.limbs = limbs
  g.userData.lean = lean
  // Sin `head`: en los huéspedes la cabeza se funde dentro del tronco, así que
  // exponerla haría creer que se puede animar por separado. No se puede.
  g.scale.setScalar((spec.scale ?? 1) * (0.92 + rnd() * 0.16))
  return g
}

// ---------------------------------------------------------------------------
// Huéspedes rediseñados: híbridos alien. Sustituye a `placeholderZombie`.
//
// El diseño que pidió Isidro (su lámina de "huéspedes confirmados") ya no son
// cadáveres con esporas: son criaturas. Cuerpo de quitina casi negra con el
// color de cada forma solo en los acentos, cráneo alargado con un ojo grande
// encendido, pinchos por la espalda, hombreras con púas, pústulas luminosas y
// garras largas. Cada forma lleva además la señal de lo que hace, grande, para
// leerse desde el fondo de la carretera.
//
// Por dentro sigue el mismo contrato que la figura anterior, que es lo que anima
// `zombie.js`: `userData.limbs` con brazos y piernas de dos tramos (`lower` y
// `restBend`) y `userData.lean`, el tronco inclinado que se balancea.
// ---------------------------------------------------------------------------
// Colores de cuerpo sacados de la lámina de referencia: pieles oscuras y
// apagadas —oliva, marrón, carbón, morado—, y el brillo solo en ojos, vetas y
// pústulas. Con el color de la unidad a medio tono salían planos, de plástico.
const CUERPO_ALIEN = {
  walker: 0x3b3a22, runner: 0x3a4220, armored: 0x2a2c2f, spitter: 0x3b2446, tank: 0x4a2f2a,
  leaper: 0x1f3645, bloater: 0x4b4822, healer: 0x42233b, burrower: 0x9c6e44, boss: 0x3a2232
}
const LUZ_ALIEN = { spitter: 0xd46bff, healer: 0xff5ad0, leaper: 0x5fd8ff, bloater: 0xd8ff4a }
// [cuántos pinchos grandes en abanico, largo, grosor]
const PINCHOS_ALIEN = {
  walker: [5, 0.72, 0.075], runner: [5, 0.85, 0.06], armored: [3, 0.42, 0.1], spitter: [3, 0.5, 0.06],
  tank: [4, 0.5, 0.1], leaper: [6, 0.5, 0.05], bloater: [0, 0, 0], healer: [3, 0.46, 0.05],
  burrower: [4, 0.52, 0.08], boss: [0, 0, 0]
}

function placeholderAlien (key, spec) {
  const g = new THREE.Group()
  const rnd = Math.random
  const boss = !!spec.boss
  const gordo = key === 'tank' || key === 'bloater' || boss
  const acorazado = key === 'armored'
  const bulky = gordo || acorazado
  const flaco = key === 'runner' || key === 'leaper'

  // --- materiales -------------------------------------------------------------
  const base = jitterColor(CUERPO_ALIEN[key] ?? shade(spec.color, 0.35), 0.05)
  const piel = mat(base, 0.6)                          // piel correosa
  const pielOsc = mat(shade(base, 0.62), 0.64)
  const placa = mat(shade(base, 0.5), 0.3, 0.3)       // quitina brillante
  const placaCanto = mat(shade(base, 1.45), 0.36, 0.25)
  const negro = mat(0x0b0c0a, 0.3, 0.3)
  const garra = mat(0x231f1a, 0.3, 0.3)
  const diente = mat(0xd8cfb4, 0.45)
  const colorLuz = LUZ_ALIEN[key] ?? 0x9dff3a
  // Brillos contenidos: con más intensidad el tono se quemaba a blanco y el ojo
  // verde de la referencia salía como una bombilla.
  const luz = glow(colorLuz, 1.05)
  const luzTenue = glow(colorLuz, 0.6)
  const ojoLuz = glow(key === 'spitter' || key === 'healer' ? colorLuz : 0x7dff1f, 1.15)
  // Concha de quitina: media esfera aplastada que se pega a la forma del cuerpo.
  // Con cajas, las placas parecían barras de una máquina.
  const concha = (padre, x, y, z, ancho, alto, fondo, rx = 0, ry = 0, rz = 0, material = placa) => {
    const c = piece(padre, new THREE.SphereGeometry(1, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2), material, x, y, z, rx, ry, rz)
    c.scale.set(ancho, fondo, alto)
    return c
  }

  // Pincho curvo: tres conos encadenados que se van doblando, con la base de
  // quitina, la punta oscura y una chispa de luz en el extremo.
  const pincho = (padre, x, y, z, largo, grosor, rx, ry, rz, curva = 0.3, chispa = true) => {
    const p = new THREE.Group()
    p.position.set(x, y, z)
    p.rotation.set(rx, ry, rz)
    padre.add(p)
    let nodo = p
    const tramos = 3
    for (let i = 0; i < tramos; i++) {
      const l = largo / tramos
      const r0 = grosor * (1 - i / tramos)
      const r1 = Math.max(0.002, grosor * (1 - (i + 1) / tramos))
      piece(nodo, tube(r1, r0, l * 1.1, 6), i === 0 ? placa : garra, 0, l / 2, 0)
      if (i === 0) piece(nodo, tube(r1 * 0.5, r0 * 0.55, l * 0.8, 5), placaCanto, 0, l * 0.5, r0 * 0.45)
      const sig = new THREE.Group()
      sig.position.y = l
      sig.rotation.x = curva
      nodo.add(sig)
      nodo = sig
    }
    if (chispa) piece(nodo, ball(Math.max(0.006, grosor * 0.09), 6, 5), luzTenue, 0, 0, 0)
    return p
  }
  // Veta brillante: las grietas de luz que recorren el cuerpo.
  const veta = (padre, x, y, z, largo, rx = 0, ry = 0, rz = 0) =>
    adorno(padre, box(0.014, largo, 0.014, 0.005), luzTenue, x, y, z, rx, ry, rz)
  // Pústula: bulto oscuro con el centro encendido.
  const pustula = (padre, x, y, z, r, material = luz) => {
    piece(padre, ball(r * 1.3, 10, 8), pielOsc, x, y, z)
    piece(padre, ball(r, 10, 8), material, x * 1.04, y, z * 1.04)
  }

  const HIP = boss ? 0.8 : flaco ? 0.88 : 0.84
  const SHOULDER = bulky ? 1.46 : 1.38
  const shoulderX = gordo ? 0.34 : acorazado ? 0.32 : flaco ? 0.2 : 0.24

  // El tronco, encorvado hacia delante: la joroba de criatura.
  const lean = new THREE.Group()
  lean.rotation.x = key === 'runner' ? -0.85 : key === 'leaper' ? -0.72 : gordo ? -0.28 : acorazado ? -0.44 : -0.62
  lean.rotation.z = (rnd() - 0.5) * 0.08
  lean.position.y = HIP
  g.add(lean)
  const trunk = new THREE.Group()
  const ancho = gordo ? 1.55 : acorazado ? 1.4 : flaco ? 0.85 : 1.05

  // --- tronco -----------------------------------------------------------------
  piece(trunk, lathe('al3-torso', [
    [0.001, 0.0], [0.12, 0.02], [0.14, 0.1], [0.12, 0.2], [0.15, 0.32], [0.2, 0.44], [0.21, 0.53], [0.17, 0.6], [0.001, 0.64]
  ], 16), piel, 0, 0, 0).scale.set(ancho, 1, ancho * 0.82)
  // Pectorales y abdomen marcados en placas.
  for (const side of [-1, 1]) piece(trunk, ball(0.1, 10, 8), pielOsc, side * 0.08 * ancho, 0.44, -0.11 * ancho).scale.set(1.2, 0.8, 0.55)
  for (let i = 0; i < 4; i++) {
    concha(trunk, 0, 0.14 + i * 0.065, -0.115 * ancho, 0.09 * ancho, 0.04, 0.03, -Math.PI / 2 + 0.25, 0, 0, pielOsc)
  }
  // Placas angulosas del lomo, solapadas como las de un escarabajo.
  for (let i = 0; i < 6; i++) {
    const w = 0.13 * ancho * (1 - Math.abs(i - 2.5) * 0.1)
    concha(trunk, 0, 0.12 + i * 0.085, 0.115, w, 0.075, 0.05, Math.PI / 2 - 0.5)
  }
  // Hombros de quitina, angulosos, con el canto claro.
  for (const side of [-1, 1]) {
    const k = bulky ? 1.35 : 1
    concha(trunk, side * shoulderX * 0.95, 0.57, 0.02, 0.12 * k, 0.14 * k, 0.07 * k, 0, 0, side * 0.45)
  }
  // Vetas de luz por el pecho y los costados.
  for (let i = 0; i < 6; i++) {
    const side = i % 2 ? 1 : -1
    veta(trunk, side * (0.06 + rnd() * 0.08) * ancho, 0.16 + rnd() * 0.36, -0.13 * ancho, 0.08 + rnd() * 0.12, 0.2, 0, side * (0.3 + rnd() * 0.6))
  }

  // Los pinchos grandes en abanico desde los hombros y la parte alta del lomo:
  // es lo que hace la silueta de la referencia.
  const [nP, largoP, gruesoP] = PINCHOS_ALIEN[key] ?? [4, 0.5, 0.06]
  for (let i = 0; i < nP; i++) {
    const t = nP === 1 ? 0.5 : i / (nP - 1)
    const abre = (t - 0.5) * (flaco ? 1.4 : 1.9)
    const largo = largoP * (1 - Math.abs(t - 0.5) * 0.55) * (0.9 + rnd() * 0.2)
    pincho(trunk, abre * 0.14 * ancho, 0.5 + (1 - Math.abs(t - 0.5)) * 0.08, 0.14, largo, gruesoP,
      key === 'runner' ? 1.25 : 0.85, 0, abre, key === 'runner' ? 0.18 : 0.3)
  }
  // Pinchos menores a lo largo de la columna.
  if (nP) {
    for (let i = 0; i < 4; i++) pincho(trunk, 0, 0.14 + i * 0.09, 0.2, 0.14 + i * 0.03, gruesoP * 0.45, 1.2, 0, 0, 0.2, false)
  }
  // Pústulas.
  const nPus = bulky ? 6 : 3
  for (let i = 0; i < nPus; i++) {
    const a = -1.2 + rnd() * 2.4
    pustula(trunk, Math.sin(a) * 0.19 * ancho, 0.14 + rnd() * 0.36, Math.cos(a) * 0.14 * ancho * (rnd() < 0.5 ? 1 : -1), 0.025 + rnd() * 0.025)
  }

  // --- cabeza -----------------------------------------------------------------
  const headParts = new THREE.Group()
  piece(headParts, lathe('al3-craneo', [
    [0.001, -0.13], [0.075, -0.12], [0.115, -0.06], [0.13, 0.03], [0.115, 0.1], [0.075, 0.15], [0.001, 0.16]
  ], 14), piel, 0, 0, 0.04).scale.set(0.95, 1, 1.6)
  // Arco de la frente y placas de las mejillas.
  piece(headParts, box(0.2, 0.05, 0.08, 0.02), placa, 0, 0.075, -0.12, -0.3)
  // Mejillas de quitina: conchas pegadas al cráneo (con una caja, de cerca
  // parecía una pantalla).
  for (const side of [-1, 1]) concha(headParts, side * 0.1, -0.03, -0.06, 0.05, 0.075, 0.03, 0, side * (Math.PI / 2 - 0.3), 0, pielOsc)
  // El ojo grande, abultado y encendido, en su cerco de quitina, y un ojillo.
  const ojoX = 0.045
  piece(headParts, new THREE.TorusGeometry(0.078, 0.022, 6, 16), placa, ojoX, 0.01, -0.145, 0, 0.25, 0)
  piece(headParts, ball(0.072, 14, 10), ojoLuz, ojoX, 0.01, -0.16).scale.set(1, 1, 0.8)
  piece(headParts, box(0.012, 0.07, 0.01, 0.004), negro, ojoX + 0.005, 0.01, -0.217)       // pupila rasgada
  piece(headParts, ball(0.024, 8, 6), ojoLuz, -0.07, -0.02, -0.13)
  // Fauces abiertas con colmillos y mandíbulas en gancho.
  piece(headParts, box(0.12, 0.06, 0.06, 0.02), negro, 0, -0.1, -0.12)
  for (let i = 0; i < 5; i++) {
    const x = -0.045 + i * 0.0225
    piece(headParts, tube(0.001, 0.012, 0.055, 4), diente, x, -0.07, -0.15, Math.PI, 0, 0)
    piece(headParts, tube(0.001, 0.011, 0.045, 4), diente, x + 0.011, -0.13, -0.145)
  }
  for (const side of [-1, 1]) pincho(headParts, side * 0.08, -0.12, -0.1, 0.14, 0.02, 2.4, 0, side * 0.5, 0.35, false)
  // Pinchos de la nuca.
  for (let i = 0; i < 3; i++) pincho(headParts, (i - 1) * 0.05, 0.1, 0.12, 0.16 + (i === 1 ? 0.06 : 0), 0.025, 1.3, 0, (i - 1) * 0.4, 0.25, false)
  piece(headParts, cap(0.045, 0.08, 5, 8), pielOsc, 0, -0.2, 0.03)                    // cuello

  // --- la señal de cada forma --------------------------------------------------
  if (acorazado) {
    // Caparazón negro de placas, orbes verdes en los hombros y casco de quitina.
    piece(trunk, box(0.5, 0.44, 0.34, 0.07), placa, 0, 0.36, 0.02)
    for (let i = 0; i < 3; i++) piece(trunk, box(0.52, 0.02, 0.36, 0.008), placaCanto, 0, 0.2 + i * 0.13, 0.02)
    for (const side of [-1, 1]) {
      piece(trunk, box(0.26, 0.22, 0.3, 0.07), placa, side * 0.3, 0.56, 0.02, 0, 0, side * 0.3)
      piece(trunk, new THREE.TorusGeometry(0.1, 0.03, 6, 16), negro, side * 0.36, 0.64, -0.08, 0.3, 0, 0)
      piece(trunk, ball(0.1, 12, 10), luz, side * 0.36, 0.64, -0.09)
    }
    piece(headParts, lathe('al3-casco', [
      [0.001, 0.22], [0.11, 0.2], [0.17, 0.1], [0.18, -0.02], [0.16, -0.08], [0.001, -0.09]
    ], 12), placa, 0, 0.02, 0.05).scale.set(1, 1, 1.35)
  }
  if (key === 'spitter') {
    // Saco de huevos en la espalda, con los huevos encendidos, y patas de araña.
    piece(trunk, ball(0.27, 14, 12), pielOsc, 0, 0.44, 0.24).scale.set(1.1, 0.95, 0.9)
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2
      piece(trunk, ball(0.065, 10, 8), luz, Math.cos(a) * 0.17, 0.44 + Math.sin(a) * 0.15, 0.4).scale.set(1, 1.2, 1)
    }
    piece(trunk, ball(0.08, 10, 8), luz, 0, 0.44, 0.47)
    for (let i = 0; i < 4; i++) {
      const side = i % 2 ? 1 : -1
      pincho(trunk, side * 0.18, 0.6, 0.3, 0.55, 0.03, 0.9, 0, side * (1 + i * 0.15), -0.5, false)
    }
  }
  if (key === 'tank') {
    // Barriga enorme con pústulas verdes grandes y tubos por la espalda.
    piece(trunk, ball(0.36, 16, 12), piel, 0, 0.2, -0.16).scale.set(1.3, 1.05, 1.05)
    for (let i = 0; i < 7; i++) {
      const a = -1 + (i / 6) * 2
      pustula(trunk, Math.sin(a) * 0.32, 0.1 + (i % 3) * 0.12, -0.46 + Math.abs(a) * 0.14, 0.06 + rnd() * 0.03)
    }
    for (let i = 0; i < 3; i++) {
      const tubo = piece(trunk, new THREE.TorusGeometry(0.2, 0.035, 6, 14, Math.PI), placa, -0.16 + i * 0.16, 0.6, 0.22)
      tubo.rotation.set(0, Math.PI / 2, 0)
    }
  }
  if (key === 'leaper') {
    // La vaina azul encendida, con costillas oscuras por encima.
    piece(trunk, ball(0.23, 14, 12), luz, 0, 0.44, 0.24).scale.set(1.2, 0.95, 0.85)
    for (let i = 0; i < 5; i++) {
      const c = piece(trunk, new THREE.TorusGeometry(0.24, 0.02, 5, 16, Math.PI), placa, 0, 0.44, 0.24)
      c.rotation.set(0, (i / 5) * Math.PI, Math.PI / 2)
      c.scale.set(1.15, 0.95, 0.85)
    }
  }
  if (key === 'bloater') {
    // El saco de esporas gigante, con manchas encendidas y púas.
    piece(trunk, ball(0.42, 16, 14), piel, 0, 0.38, 0.1).scale.set(1.15, 1.05, 1.15)
    for (let i = 0; i < 16; i++) {
      const a = rnd() * Math.PI * 2
      const b = rnd() * Math.PI - Math.PI / 2
      const x = Math.cos(a) * Math.cos(b) * 0.46
      const y = 0.38 + Math.sin(b) * 0.42
      const z = 0.1 + Math.sin(a) * Math.cos(b) * 0.48
      if (i % 2) pincho(trunk, x, y, z, 0.16, 0.035, b + Math.PI / 2, a, 0, 0.2, false)
      else pustula(trunk, x, y, z, 0.045)
    }
  }
  if (key === 'healer') {
    // Vainas encendidas en la cabeza y la espalda (la aguja va en el brazo).
    for (let i = 0; i < 3; i++) {
      piece(headParts, ball(0.05 + i * 0.012, 10, 8), luz, (i - 1) * 0.07, 0.15 + (i === 1 ? 0.05 : 0), 0.1).scale.set(1, 1.35, 1)
    }
    piece(trunk, ball(0.13, 12, 10), luz, 0.1, 0.5, 0.2).scale.set(1, 1.3, 0.9)
  }
  if (key === 'burrower') {
    // Dos cuernos grandes hacia delante y placa de excavar en la frente.
    for (const side of [-1, 1]) pincho(headParts, side * 0.08, 0.1, -0.06, 0.26, 0.04, -0.6, 0, side * 0.35, -0.35, false)
    piece(headParts, box(0.2, 0.08, 0.1, 0.03), placa, 0, 0.09, -0.12)
  }

  const head = bake(headParts)
  head.position.set(0, boss ? 0.5 : 0.74, bulky ? -0.08 : -0.1)
  head.rotation.set(0.55 + rnd() * 0.1, (rnd() - 0.5) * 0.3, (rnd() - 0.5) * 0.15)
  trunk.add(head)
  lean.add(bake(trunk))

  // --- LA MADRE: una araña ------------------------------------------------------
  if (boss) {
    const cuerpo = new THREE.Group()
    piece(cuerpo, ball(0.58, 18, 14), piel, 0, 0.9, 0.72).scale.set(1.05, 0.85, 1.2)
    for (let i = 0; i < 12; i++) {
      const a = rnd() * Math.PI * 2
      pustula(cuerpo, Math.cos(a) * 0.52, 0.9 + Math.sin(a) * 0.36, 0.95 + Math.sin(a) * 0.3, 0.06 + rnd() * 0.05, i % 3 ? luzTenue : luz)
    }
    for (let i = 0; i < 6; i++) {
      piece(cuerpo, box(0.7 - i * 0.05, 0.06, 0.18, 0.03), placa, 0, 1.3 - i * 0.04, 0.3 + i * 0.17, 0.3)
    }
    for (let i = 0; i < 10; i++) {
      pincho(cuerpo, (rnd() - 0.5) * 0.7, 1.3, 0.35 + i * 0.1, 0.35 + rnd() * 0.2, 0.05, 0.6, 0, (rnd() - 0.5) * 0.9, 0.3)
    }
    g.add(bake(cuerpo))
    const patas = new THREE.Group()
    g.add(patas)
    const pataGrupos = []
    for (let i = 0; i < 6; i++) {
      const side = i % 2 ? 1 : -1
      const fila = Math.floor(i / 2)
      const raiz = new THREE.Group()
      raiz.position.set(side * 0.3, 0.95, 0.1 + fila * 0.34)
      raiz.rotation.set(0, side * (fila - 1) * 0.55, side * 2.25)
      const tramo1 = new THREE.Group()
      piece(tramo1, tube(0.05, 0.085, 0.75, 8), placa, 0, -0.375, 0)
      pincho(tramo1, 0, -0.4, 0.06, 0.16, 0.03, -0.6, 0, 0, 0.2, false)
      piece(tramo1, ball(0.07, 10, 8), luz, 0, -0.76, 0)
      raiz.add(bake(tramo1))
      const rodilla = new THREE.Group()
      rodilla.position.y = -0.75
      rodilla.rotation.z = -side * 1.7
      const tramo2 = new THREE.Group()
      piece(tramo2, tube(0.02, 0.055, 1.45, 8), placa, 0, -0.72, 0)
      piece(tramo2, tube(0.002, 0.03, 0.22, 5), garra, 0, -1.5, 0, Math.PI, 0, 0)
      rodilla.add(bake(tramo2))
      raiz.add(rodilla)
      patas.add(raiz)
      pataGrupos.push({ raiz, side, fase: i * 1.1, base: raiz.rotation.z })
    }
    let ultimo = 0
    const ancla = patas.children[0]?.children[0]?.children[0]
    if (ancla) {
      ancla.onBeforeRender = () => {
        const t = performance.now() / 1000
        if (t === ultimo) return
        ultimo = t
        for (const p of pataGrupos) {
          p.raiz.rotation.z = p.base + Math.sin(t * 4 + p.fase) * 0.12 * p.side
          p.raiz.rotation.x = Math.sin(t * 4 + p.fase + 1) * 0.15
        }
      }
    }
  }

  // --- extremidades -----------------------------------------------------------
  const limbs = {}
  for (const [name, side] of [['armL', -1], ['armR', 1]]) {
    const aguja = key === 'healer' && side > 0
    const taladro = key === 'burrower' && side > 0
    const arm = limb({
      length: boss ? 0.95 : flaco ? 0.92 : 0.84,
      thickness: bulky ? 0.075 : flaco ? 0.045 : 0.055,
      material: piel, lowerMat: piel,
      bend: -0.6 - rnd() * 0.25,
      // Músculo continuo por encima de cada tramo: tapa las bolas de las
      // articulaciones, que eran lo que daba el aire de muñeco.
      extraUpper: (up, half, grueso) => {
        piece(up, tube(grueso * 1.4, grueso * 0.95, half * 1.02, 10), piel, 0, -half / 2, 0)
        concha(up, 0, -half * 0.3, grueso * 0.55, grueso * 1.3, half * 0.3, grueso * 0.7, Math.PI / 2, 0, 0)
        veta(up, 0, -half * 0.55, -grueso * 1.1, half * 0.5)
      },
      extraLower: (lo, half, grueso) => {
        piece(lo, tube(grueso * 1.1, grueso * 0.65, half * 1.02, 10), piel, 0, -half / 2, 0)
        concha(lo, 0, -half * 0.42, grueso * 0.45, grueso * 1.05, half * 0.38, grueso * 0.6, Math.PI / 2, 0, 0)
        // Hoja del antebrazo, hacia atrás desde el codo.
        pincho(lo, 0, -half * 0.18, grueso * 0.9, bulky ? 0.2 : 0.16, 0.03, -2.3, 0, 0, -0.2, false)
        if (aguja) {
          piece(lo, tube(0.006, 0.045, 0.4, 8), glow(0xff5ad0, 2), 0, -half - 0.2, -0.02)
          piece(lo, ball(0.055, 10, 8), glow(0xff8ae0, 1.7), 0, -half + 0.02, -0.02)
          return
        }
        if (taladro) {
          piece(lo, tube(0.005, 0.075, 0.36, 10), mat(0x8d8f92, 0.35, 0.7), 0, -half - 0.18, -0.02)
          for (let i = 0; i < 4; i++) piece(lo, tube(0.08 - i * 0.016, 0.08 - i * 0.016, 0.014, 10), garra, 0, -half - 0.04 - i * 0.07, -0.02)
          return
        }
        // La mano: palma y cuatro dedos largos con la garra pegada a la punta.
        const mano = new THREE.Group()
        mano.position.set(0, -half - grueso * 0.2, -0.01)
        mano.rotation.x = 0.35
        lo.add(mano)
        piece(mano, box(0.085, 0.07, 0.1, 0.025), pielOsc, 0, -0.02, 0)
        for (let i = 0; i < 4; i++) {
          const dedo = new THREE.Group()
          dedo.position.set(-0.03 + i * 0.02, -0.05, -0.03)
          dedo.rotation.set(0.3, 0, (i - 1.5) * 0.14)
          mano.add(dedo)
          piece(dedo, cap(0.011, 0.09, 3, 5), pielOsc, 0, -0.055, 0)
          piece(dedo, tube(0.001, 0.012, 0.08, 5), garra, 0, -0.14, 0, Math.PI, 0, 0)
        }
      }
    })
    arm.position.set(side * shoulderX, SHOULDER, 0)
    arm.rotation.set(1.24 - side * 0.14 + (rnd() - 0.5) * 0.3, 0, side * 0.14)
    g.add(arm)
    limbs[name] = arm
    arm.userData.restBend = arm.userData.lower.rotation.x
  }
  for (const [name, side] of [['legL', -1], ['legR', 1]]) {
    const leg = limb({
      length: boss ? 0.7 : flaco ? 0.92 : 0.86,
      thickness: bulky ? 0.1 : flaco ? 0.06 : 0.075,
      material: piel, lowerMat: piel,
      bend: -0.4 - rnd() * 0.15,
      extraUpper: (up, half, grueso) => {
        piece(up, tube(grueso * 1.45, grueso * 0.95, half * 1.02, 10), piel, 0, -half / 2, 0)
        concha(up, 0, -half * 0.45, -grueso * 0.6, grueso * 1.35, half * 0.36, grueso * 0.7, -Math.PI / 2, 0, 0)
      },
      extraLower: (lo, half, grueso) => {
        piece(lo, tube(grueso * 1.05, grueso * 0.6, half * 1.02, 10), piel, 0, -half / 2, 0)
        concha(lo, 0, -half * 0.35, -grueso * 0.5, grueso * 1.0, half * 0.32, grueso * 0.55, -Math.PI / 2, 0, 0)
        // Espolón de la rodilla, hacia delante.
        pincho(lo, 0, -0.02, -grueso * 0.8, 0.14, 0.03, -2.2, 0, 0, -0.3, false)
        // Pie con tres dedos en garra.
        const pie = new THREE.Group()
        pie.position.set(0, -half - grueso * 0.1, -0.02)
        lo.add(pie)
        piece(pie, box(0.12, 0.06, 0.16, 0.03), pielOsc, 0, -0.01, -0.04)
        for (let i = 0; i < 3; i++) {
          const dedo = new THREE.Group()
          dedo.position.set(-0.04 + i * 0.04, -0.02, -0.11)
          dedo.rotation.set(-1.4, (i - 1) * 0.3, 0)
          pie.add(dedo)
          piece(dedo, tube(0.001, 0.016, 0.09, 5), garra, 0, 0.045, 0)
        }
      }
    })
    leg.position.set(side * (bulky ? 0.17 : 0.12), HIP, 0)
    leg.rotation.z = side * 0.12
    g.add(leg)
    limbs[name] = leg
    leg.userData.restBend = leg.userData.lower.rotation.x
  }

  g.add(contactShadow(boss ? 1.6 : bulky ? 1.1 : 0.9))
  g.userData.limbs = limbs
  g.userData.lean = lean
  g.scale.setScalar((spec.scale ?? 1) * (0.94 + rnd() * 0.12))
  return g
}

// El fogonazo de la boca del cañón. Fuera de `placeholderSoldier` porque lo
// necesitan las dos clases de figura, y sin él el arma dispara a oscuras.
function montarFogonazo (arma) {
  const flash = new THREE.Mesh(
    lathe('flash', [[0.001, 0.14], [0.075, 0.02], [0.11, -0.04], [0.06, -0.1], [0.001, -0.16]], 10),
    new THREE.MeshBasicMaterial({ color: 0xffe9a0, transparent: true, opacity: 0.95 })
  )
  flash.rotation.x = -Math.PI / 2
  flash.position.z = arma.userData.muzzleZ
  flash.scale.set(1, 2.2, 1)
  flash.visible = false
  brilla(flash)
  return flash
}

export async function buildSoldierMesh (key, spec, { ligero = false } = {}) {
  if (MODELS[key]) {
    try {
      return await armarPersona(key, spec, MODELS[key], ligero)
    } catch (e) {
      // Un archivo que falta o que viene roto no puede tumbar la partida. La
      // figura procedural sigue ahí y hace exactamente lo mismo: se avisa por
      // consola y se juega igual, con el soldado de piezas.
      console.warn(`Sin modelo para ${key}, va la figura de piezas:`, e.message)
    }
  }
  return placeholderSoldier(key, spec)
}

// ---------------------------------------------------------------------------
// Huéspedes de Meshy.
//
// Con piezas por código no se llegaba al diseño de la lámina de referencia, así
// que cada forma tiene su modelo de Meshy con textura. Se generan uno a uno con
// el saldo que haya; la forma que aún no tenga modelo sigue con su figura de
// piezas (`placeholderAlien`), así que el juego funciona con cualquier mezcla.
//
// Los modelos no traen esqueleto —ponérselo cuesta créditos aparte—, así que la
// vida se la da el código: dan tumbos al andar (balanceo, cabeceo y un saltito
// por paso), cada uno a su ritmo y con su fase. `zombie.js` no se entera: no
// hay `limbs` ni `lean` que animar.
// ---------------------------------------------------------------------------
const ALIEN_MODELS = {
  walker: 'models/alien-portador.glb',
  runner: 'models/alien-corredor.glb',
  armored: 'models/alien-encostrado.glb',
  spitter: 'models/alien-sembrador.glb',
  tank: 'models/alien-coloso.glb',
  leaper: 'models/alien-saltador.glb',
  bloater: 'models/alien-revientaesporas.glb',
  healer: 'models/alien-injertadora.glb',
  // El Escarbador va con su figura de piezas hasta que haya modelo nuevo: el
  // de Meshy lleva la tierra fundida con los pies y agachado, y con esqueleto
  // por código quedaba hecho un amasijo (`models/alien-escarbador.glb`).
  boss: 'models/alien-madre.glb'
}
// Alto de un huésped a escala 1, el mismo que la figura de piezas.
const ALTO_HUESPED = 1.8

// --- esqueleto automático ------------------------------------------------------
// Los modelos de Meshy llegan sin huesos (ponérselos en Meshy cuesta créditos) y
// una malla rígida solo podía dar tumbos entera: parecían de piedra. Aquí se les
// monta un esqueleto por código, midiendo la propia malla: dónde quedan la
// cadera, los hombros, las rodillas y la cabeza según cómo se reparten los
// vértices, y a cada vértice se le reparte el peso entre uno o dos huesos con
// transición suave en las articulaciones. Luego se anda como antes: piernas que
// se cruzan, rodillas que se doblan, brazos que bracean y cabeza que cabecea.
// LA MADRE es una araña: sus ocho patas se siguen por la malla (`patasDeMadre`).
const suave = (e0, e1, x) => {
  const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0)))
  return t * t * (3 - 2 * t)
}
const percentil = (lista, p) => {
  if (!lista.length) return 0
  const o = [...lista].sort((a, b) => a - b)
  return o[Math.min(o.length - 1, Math.floor(p * o.length))]
}
const media = lista => lista.length ? lista.reduce((a, b) => a + b, 0) / lista.length : 0

const plantillasAlien = new Map()

// --- paleta brillante ------------------------------------------------------------
// Las texturas de Meshy salían casi negras en la carretera: tonos muy oscuros y
// mucho metal, que sin reflejos alrededor se ve negro. Se repinta la textura con
// la paleta de la hoja de diseño de Isidro: la luminosidad de cada píxel (el
// detalle de escamas y placas) elige tono en una rampa de coraza → piel, y lo
// que ya brillaba de color (pústulas, ojos, sacos) se conserva y se aviva.
const PALETA_ALIEN = {
  walker: { piel: 0x9ad650, coraza: 0x5a8236 },
  runner: { piel: 0xcde858, coraza: 0x7a9230 },
  armored: { piel: 0xb4c4d0, coraza: 0x6c7c8a },
  spitter: { piel: 0xcf8cf0, coraza: 0x8248b0 },
  tank: { piel: 0xe8766a, coraza: 0xa4463c },
  leaper: { piel: 0x66d8ea, coraza: 0x2e88aa },
  bloater: { piel: 0xf2d25a, coraza: 0xa8862a },
  healer: { piel: 0xec78b4, coraza: 0x9c4486 },
  burrower: { piel: 0xd0a070, coraza: 0x8a6440 },
  boss: { piel: 0xc888b4, coraza: 0x7a4470 }
}
function repintarTextura (mapa, paleta) {
  const img = mapa.image
  const w = img.width
  const h = img.height
  const lienzo = document.createElement('canvas')
  lienzo.width = w
  lienzo.height = h
  const ctx = lienzo.getContext('2d')
  ctx.drawImage(img, 0, 0)
  const datos = ctx.getImageData(0, 0, w, h)
  const d = datos.data
  // Se estira la luminosidad entre sus percentiles: en una textura casi negra
  // el detalle está todo apretado abajo.
  const lums = new Float32Array(w * h)
  for (let i = 0, p = 0; i < d.length; i += 4, p++) lums[p] = 0.3 * d[i] + 0.59 * d[i + 1] + 0.11 * d[i + 2]
  const orden = Float32Array.from(lums).sort()
  const bajo = orden[Math.floor(orden.length * 0.03)]
  const alto = Math.max(bajo + 1, orden[Math.floor(orden.length * 0.97)])
  // Y además se reparte por igual (ecualizado): en las texturas negras casi
  // enteras, estirar no basta y todo caía en la sombra de la rampa.
  const histo = new Float32Array(257)
  for (let p = 0; p < lums.length; p++) histo[Math.min(255, Math.round(lums[p])) + 1]++
  for (let i = 1; i < 257; i++) histo[i] += histo[i - 1]
  const acumulado = v => histo[Math.min(255, Math.round(v)) + 1] / lums.length
  const piel = new THREE.Color(paleta.piel)
  const coraza = new THREE.Color(paleta.coraza)
  // Rampa: sombra de coraza → coraza → piel → piel iluminada.
  const paradas = [
    [0, coraza.clone().multiplyScalar(0.9)],
    [0.22, coraza],
    [0.55, piel],
    [1, piel.clone().lerp(new THREE.Color(1, 1, 1), 0.45)]
  ]
  const tono = new THREE.Color()
  for (let i = 0, p = 0; i < d.length; i += 4, p++) {
    const r = d[i] / 255
    const g = d[i + 1] / 255
    const b = d[i + 2] / 255
    const max = Math.max(r, g, b)
    const sat = max > 0 ? (max - Math.min(r, g, b)) / max : 0
    const l = 0.65 * acumulado(lums[p]) + 0.35 * Math.min(1, Math.max(0, (lums[p] - bajo) / (alto - bajo)))
    let k = 1
    while (k < paradas.length - 1 && l > paradas[k][0]) k++
    const [p0, c0] = paradas[k - 1]
    const [p1, c1] = paradas[k]
    tono.copy(c0).lerp(c1, (l - p0) / (p1 - p0))
    // Lo que ya era color vivo (brillos) se queda, más luminoso.
    const vivo = suave(0.45, 0.75, sat) * suave(0.35, 0.6, max)
    const mezcla = 0.9 * (1 - vivo)
    d[i] = Math.min(255, 255 * lerp(Math.min(1, r * 1.7), tono.r, mezcla))
    d[i + 1] = Math.min(255, 255 * lerp(Math.min(1, g * 1.7), tono.g, mezcla))
    d[i + 2] = Math.min(255, 255 * lerp(Math.min(1, b * 1.7), tono.b, mezcla))
  }
  ctx.putImageData(datos, 0, 0)
  const nueva = new THREE.CanvasTexture(lienzo)
  nueva.flipY = mapa.flipY
  nueva.colorSpace = mapa.colorSpace
  nueva.wrapS = mapa.wrapS
  nueva.wrapT = mapa.wrapT
  nueva.channel = mapa.channel
  nueva.anisotropy = 4
  return nueva
}
function aclararMaterial (material, key) {
  const paleta = PALETA_ALIEN[key]
  const m = material.clone()
  if (paleta && m.map?.image) {
    try { m.map = repintarTextura(m.map, paleta) } catch (e) { console.warn('Sin repintar', key, e) }
  }
  // Sin metal: con él, y nada que reflejar, la piel se veía negra.
  m.metalness = 0
  m.metalnessMap = null
  m.roughness = Math.max(0.55, m.roughness ?? 1)
  // Un poco de luz propia con su misma textura: en la sombra de un edificio o
  // de lejos seguían apagándose.
  if (m.map) {
    m.emissiveMap = m.map
    m.emissive = new THREE.Color(1, 1, 1)
    m.emissiveIntensity = 0.2
  }
  m.needsUpdate = true
  return m
}

// Las patas de LA MADRE, buscadas en la propia malla (28/12/2026). Antes cada vértice
// iba a una de ocho porciones iguales alrededor del centro, y las patas no salen en
// porciones iguales: las delanteras caían justo en la raya entre dos y se rasgaban a
// lo largo, y con ellas se iba medio lomo (Isidro: «las patas han quedado separadas y
// fundidas entre sí»). Ahora se parte de cada PUNTA y se sube por la superficie, de
// vértice en vértice, hasta donde la pata deja de ser un tubo: ahí está la cadera. Lo
// que ninguna pata reclama es cuerpo, y va rígido.
function patasDeMadre (P, partes, H) {
  // La malla viene partida por las costuras de la textura: se juntan por el sitio.
  const ids = new Map()
  const W = []
  const suelda = P.map(p => {
    const c = p.map(x => Math.round(x * 1000)).join()
    if (!ids.has(c)) { ids.set(c, W.length); W.push(p) }
    return ids.get(c)
  })
  const vecinos = W.map(() => new Map())
  let base = 0
  for (const { geo } of partes) {
    const n = geo.index ? geo.index.count : geo.attributes.position.count
    for (let i = 0; i < n; i += 3) {
      const t = [0, 1, 2].map(k => suelda[base + (geo.index ? geo.index.getX(i + k) : i + k)])
      for (const a of t) for (const b of t) if (a !== b) vecinos[a].set(b, Math.hypot(W[a][0] - W[b][0], W[a][1] - W[b][1], W[a][2] - W[b][2]))
    }
    base += geo.attributes.position.count
  }
  // Las puntas: lejos del centro, lo que toca el suelo, un trozo por pata.
  const radio = p => Math.hypot(p[0], p[2])
  const rMax = percentil(W.map(radio), 0.99)
  const visto = new Set()
  const puntas = []
  for (let i = 0; i < W.length; i++) {
    if (visto.has(i) || radio(W[i]) < rMax * 0.66) continue
    const trozo = [i]
    visto.add(i)
    for (const a of trozo) for (const b of vecinos[a].keys()) if (!visto.has(b) && radio(W[b]) >= rMax * 0.66) { visto.add(b); trozo.push(b) }
    const punta = trozo.reduce((a, b) => W[b][1] < W[a][1] ? b : a)
    if (W[punta][1] < H * 0.12) puntas.push({ punta, n: trozo.length })
  }
  if (puntas.length < 8) throw new Error('LA MADRE no enseña ocho patas')
  // En orden alrededor del cuerpo: el paso alterna las de al lado.
  const vuelta = i => { const a = Math.atan2(W[i][2], W[i][0]); return a < 0 ? a + Math.PI * 2 : a }
  const elegidas = puntas.sort((a, b) => b.n - a.n).slice(0, 8).map(p => p.punta).sort((a, b) => vuelta(a) - vuelta(b))
  // Lo que hay de cada punta a cada vértice, andando por la malla. Cada vértice, de
  // la que tenga más cerca.
  const lejosW = new Float32Array(W.length).fill(Infinity)
  const duenoW = new Int8Array(W.length).fill(-1)
  const cola = [...elegidas]
  elegidas.forEach((v, s) => { lejosW[v] = 0; duenoW[v] = s })
  for (let c = 0; c < cola.length; c++) {
    const a = cola[c]
    for (const [b, d] of vecinos[a]) {
      if (lejosW[a] + d < lejosW[b] - 1e-6) { lejosW[b] = lejosW[a] + d; duenoW[b] = duenoW[a]; cola.push(b) }
    }
  }
  const patas = elegidas.map((punta, s) => {
    const mios = []
    for (let i = 0; i < W.length; i++) if (duenoW[i] === s) mios.push(i)
    // A rodajas desde la punta. La cadera, donde la rodaja se ensancha de golpe.
    const PASO = 0.07
    const rodajas = []
    for (const i of mios) (rodajas[Math.floor(lejosW[i] / PASO)] ??= []).push(W[i])
    const tubo = []
    for (let k = 0; k < rodajas.length; k++) {
      const r = rodajas[k]
      if (!r) continue
      const centro = [0, 1, 2].map(e => media(r.map(p => p[e])))
      const gordo = percentil(r.map(p => Math.hypot(p[0] - centro[0], p[1] - centro[1], p[2] - centro[2])), 0.8)
      // O donde llega al medio: por delante, la cabeza es tan fina como una pata.
      if (k > 6 && (gordo > 0.15 || Math.abs(centro[0]) < 0.16)) break
      tubo.push({ d: (k + 0.5) * PASO, centro, gordo })
    }
    const cadera = tubo[tubo.length - 1]
    const rodilla = tubo.slice(2, -2).reduce((a, b) => b.centro[1] > a.centro[1] ? b : a)
    const angulo = Math.atan2(W[punta][2] - cadera.centro[2], W[punta][0] - cadera.centro[0])
    return { cadera: cadera.centro, rodilla: rodilla.centro, dCadera: cadera.d, dRodilla: rodilla.d, angulo }
  })
  return {
    patas,
    dueno: suelda.map(w => duenoW[w] >= 0 && lejosW[w] < patas[duenoW[w]].dCadera ? duenoW[w] : -1),
    lejos: suelda.map(w => lejosW[w])
  }
}

async function prepararAlien (key) {
  const gltf = await cargarGLTF(ALIEN_MODELS[key])
  const raiz = gltf.scene.clone(true)
  // Meshy los entrega mirando a +Z; los huéspedes avanzan hacia -Z.
  raiz.rotation.y = Math.PI
  raiz.updateMatrixWorld(true)
  const caja = new THREE.Box3().setFromObject(raiz)
  const tam = caja.getSize(new THREE.Vector3())
  const esMadre = key === 'boss'
  // LA MADRE es baja y ancha: se escala por el ancho.
  const k = esMadre ? (ALTO_HUESPED * 1.1) / Math.max(tam.x, tam.z, 1e-3) : ALTO_HUESPED / Math.max(tam.y, 1e-3)
  const centro = caja.getCenter(new THREE.Vector3())
  const normaliza = new THREE.Matrix4().makeTranslation(-centro.x * k, -caja.min.y * k, -centro.z * k)
    .multiply(new THREE.Matrix4().makeScale(k, k, k))

  const partes = []
  raiz.traverse(o => {
    if (!o.isMesh) return
    const geo = o.geometry.clone()
    enDecimales(geo).applyMatrix4(new THREE.Matrix4().multiplyMatrices(normaliza, o.matrixWorld))
    partes.push({ geo, material: aclararMaterial(o.material, key) })
  })

  // Todos los vértices, para medir.
  const P = []
  for (const { geo } of partes) {
    const a = geo.attributes.position
    for (let i = 0; i < a.count; i++) P.push([a.getX(i), a.getY(i), a.getZ(i)])
  }
  let H = 0
  for (const p of P) H = Math.max(H, p[1])

  let huesos
  // Por vértice, sus influencias [[hueso, peso], ...]. `anota` suma, se queda
  // con las cuatro mayores y normaliza.
  const pesos = []
  const anota = inf => {
    const acc = new Map()
    for (const [b, w] of inf) if (w > 1e-4) acc.set(b, (acc.get(b) ?? 0) + w)
    const top = [...acc].sort((a, b) => b[1] - a[1]).slice(0, 4)
    const total = top.reduce((s, x) => s + x[1], 0) || 1
    pesos.push(top.map(([b, w]) => [b, w / total]))
  }
  // Reparto a lo largo de una cadena de huesos según una coordenada que crece
  // del primero al último. `juntas[k]` es donde se pasa de `cadena[k]` a
  // `cadena[k + 1]`, y el paso ocupa una franja ANCHA (`anchos[k]` a cada lado):
  // así la carne se dobla en curva y no parte en seco como la bisagra de un
  // muñeco, que es lo que los hacía parecer de juguete.
  const enCadena = (c, cadena, juntas, anchos, factor = 1) => {
    const t = juntas.map((j, k) => suave(j - anchos[k], j + anchos[k], c))
    return cadena.map((b, k) => [b, (k === 0 ? 1 : t[k - 1]) * (k < t.length ? 1 - t[k] : 1) * factor])
  }

  if (esMadre) {
    // Cuerpo en el centro y ocho patas, cada una con su cadera y su rodilla.
    huesos = [
      { nombre: 'raiz', padre: -1, pos: [0, 0, 0] },
      { nombre: 'cuerpo', padre: 0, pos: [0, H * 0.45, 0] }
    ]
    const { patas, dueno, lejos } = patasDeMadre(P, partes, H)
    patas.forEach((p, s) => huesos.push({ nombre: 'pata' + s, padre: 1, pos: p.cadera, angulo: p.angulo }))
    patas.forEach((p, s) => huesos.push({ nombre: 'rodilla' + s, padre: 2 + s, pos: p.rodilla, angulo: p.angulo }))
    P.forEach((_, i) => {
      const s = dueno[i]
      if (s < 0) { anota([[1, 1]]); return }
      // De la cadera a la punta, contando por la superficie de la pata.
      const { dCadera, dRodilla } = patas[s]
      anota(enCadena(dCadera - lejos[i], [1, 2 + s, 10 + s], [0.06, dCadera - dRodilla], [0.06, 0.07]))
    })
  } else {
    // Proporciones medidas en la propia malla.
    const banda = (y0, y1) => P.filter(p => p[1] >= y0 * H && p[1] < y1 * H)
    const torso = banda(0.55, 0.75)
    const torsoMedio = Math.min(0.2 * H, Math.max(0.07 * H, percentil(torso.map(p => Math.abs(p[0])), 0.5)))
    const yCadera = 0.46 * H
    const yLumbar = 0.58 * H
    const yPecho = 0.68 * H
    const yRodilla = 0.24 * H
    const yTobillo = 0.06 * H
    const yHombro = 0.74 * H
    const yCodo = 0.52 * H
    const yMano = 0.38 * H
    const yCuello = 0.8 * H
    const yCabeza = 0.86 * H
    const pies = banda(0, 0.3)
    const xPierna = s => {
      const lado = pies.filter(p => Math.sign(p[0]) === s).map(p => p[0])
      return lado.length ? media(lado) : s * 0.1 * H
    }
    const zDe = lista => lista.length ? media(lista.map(p => p[2])) : 0
    const xPI = xPierna(-1)
    const xPD = xPierna(1)
    const anchoPies = Math.max(Math.abs(xPI), Math.abs(xPD))
    const esBrazo = p => Math.abs(p[0]) > torsoMedio * 0.85 && p[1] > yRodilla && p[1] < yCuello &&
      !(p[1] < yCadera + 0.04 * H && Math.abs(p[0]) < anchoPies * 1.5)
    const brazo = s => P.filter(p => esBrazo(p) && Math.sign(p[0]) === s)
    const articulacion = (s, y, xPorDefecto) => {
      const b = brazo(s).filter(p => Math.abs(p[1] - y) < 0.08 * H)
      return b.length ? [media(b.map(p => p[0])), y, zDe(b)] : [xPorDefecto, y, 0]
    }
    const zHombro = s => zDe(brazo(s).filter(p => p[1] > yCodo))
    const zCabeza = zDe(P.filter(p => p[1] > yCuello))
    const zPierna = (s, y, d) => zDe(pies.filter(p => Math.sign(p[0]) === s && Math.abs(p[1] - y) < d))
    huesos = [
      { nombre: 'raiz', padre: -1, pos: [0, 0, 0] },                                   // 0
      { nombre: 'cadera', padre: 0, pos: [0, yCadera, 0] },                             // 1
      { nombre: 'lumbar', padre: 1, pos: [0, yLumbar, 0] },                             // 2
      { nombre: 'pecho', padre: 2, pos: [0, yPecho, 0] },                               // 3
      { nombre: 'cuello', padre: 3, pos: [0, yCuello, zCabeza * 0.5] },                 // 4
      { nombre: 'cabeza', padre: 4, pos: [0, yCabeza, zCabeza] },                       // 5
      { nombre: 'hombroI', padre: 3, pos: [-torsoMedio, yHombro, zHombro(-1)] },        // 6
      { nombre: 'codoI', padre: 6, pos: articulacion(-1, yCodo, -torsoMedio * 1.4) },   // 7
      { nombre: 'manoI', padre: 7, pos: articulacion(-1, yMano, -torsoMedio * 1.5) },   // 8
      { nombre: 'hombroD', padre: 3, pos: [torsoMedio, yHombro, zHombro(1)] },          // 9
      { nombre: 'codoD', padre: 9, pos: articulacion(1, yCodo, torsoMedio * 1.4) },     // 10
      { nombre: 'manoD', padre: 10, pos: articulacion(1, yMano, torsoMedio * 1.5) },    // 11
      { nombre: 'musloI', padre: 1, pos: [xPI, yCadera, zDe(pies.filter(p => p[0] < 0))] },  // 12
      { nombre: 'rodillaI', padre: 12, pos: [xPI, yRodilla, zPierna(-1, yRodilla, 0.06 * H)] }, // 13
      { nombre: 'tobilloI', padre: 13, pos: [xPI, yTobillo, zPierna(-1, yTobillo, 0.05 * H)] }, // 14
      { nombre: 'musloD', padre: 1, pos: [xPD, yCadera, zDe(pies.filter(p => p[0] > 0))] },  // 15
      { nombre: 'rodillaD', padre: 15, pos: [xPD, yRodilla, zPierna(1, yRodilla, 0.06 * H)] }, // 16
      { nombre: 'tobilloD', padre: 16, pos: [xPD, yTobillo, zPierna(1, yTobillo, 0.05 * H)] }  // 17
    ]
    // Tronco de abajo arriba; las púas o hombreras anchas no llegan a la cabeza.
    const tronco = (p, factor) => Math.abs(p[0]) < torsoMedio * 1.3
      ? enCadena(p[1], [1, 2, 3, 4, 5], [yLumbar, yPecho, yCuello, yCabeza], [0.06 * H, 0.06 * H, 0.04 * H, 0.04 * H], factor)
      : enCadena(p[1], [1, 2, 3], [yLumbar, yPecho], [0.06 * H, 0.06 * H], factor)
    // Grosor de cada pierna, medido en la espinilla. Lo que a la altura de las
    // piernas queda lejos de su eje (la barriga del Coloso, una cola, la tierra
    // del Escarbador) va con la cadera: si no, se doblaba con el paso.
    const ejeZ = (s, y) => {
      const [h, r, t] = s < 0 ? [huesos[12].pos, huesos[13].pos, huesos[14].pos] : [huesos[15].pos, huesos[16].pos, huesos[17].pos]
      return y > yRodilla ? lerp(r[2], h[2], (y - yRodilla) / (yCadera - yRodilla)) : lerp(t[2], r[2], (y - yTobillo) / (yRodilla - yTobillo))
    }
    const grosor = s => {
      const xP = s < 0 ? xPI : xPD
      const d = pies.filter(p => Math.sign(p[0]) === s && p[1] > 0.1 * H).map(p => Math.hypot(p[0] - xP, p[2] - ejeZ(s, p[1])))
      return Math.min(0.12 * H, Math.max(0.04 * H, percentil(d, 0.6)))
    }
    const grosorI = grosor(-1)
    const grosorD = grosor(1)
    const pierna = (p, lado, factor) => {
      const [m, r, t] = lado < 0 ? [12, 13, 14] : [15, 16, 17]
      const g = lado < 0 ? grosorI : grosorD
      const d = Math.hypot(p[0] - (lado < 0 ? xPI : xPD), p[2] - ejeZ(lado, Math.max(p[1], yTobillo)))
      const deLaPierna = 1 - suave(g * 1.3, g * 2.4, d)
      return [
        ...enCadena(-p[1], [1, m, r, t], [-yCadera, -yRodilla, -yTobillo], [0.07 * H, 0.06 * H, 0.03 * H], factor * deLaPierna),
        [1, factor * (1 - deLaPierna)]
      ]
    }
    for (const p of P) {
      const y = p[1]
      if (esBrazo(p)) {
        const [h, c, m] = p[0] < 0 ? [6, 7, 8] : [9, 10, 11]
        const alHombro = suave(torsoMedio * 0.85, torsoMedio * 1.5, Math.abs(p[0]))
        anota([
          ...tronco(p, 1 - alHombro),
          ...enCadena(-y, [h, c, m], [-yCodo, -yMano], [0.06 * H, 0.04 * H], alHombro)
        ])
      } else if (y < yCadera + 0.07 * H) {
        if (y < 0.08 * H && Math.abs(p[0]) > anchoPies * 1.9) {
          // Lo que queda a ras de suelo y más allá de los pies (la tierra del
          // Escarbador, una cola apoyada) no sigue a las piernas: se rasgaba.
          anota([[0, 1]])
          continue
        }
        // Entre las dos piernas se reparte según lo cerca que esté cada una:
        // con el vértice entero para una, la entrepierna se rasgaba al abrirse.
        const dcha = suave(xPI * 0.45, xPD * 0.45, p[0])
        anota([...pierna(p, -1, 1 - dcha), ...pierna(p, 1, dcha)])
      } else {
        anota(tronco(p, 1))
      }
    }
  }

  // Los pesos, a los atributos de cada parte.
  let v = 0
  for (const { geo } of partes) {
    const n = geo.attributes.position.count
    const idx = new Uint16Array(n * 4)
    const wts = new Float32Array(n * 4)
    for (let i = 0; i < n; i++, v++) {
      pesos[v].forEach(([b, w], j) => {
        idx[i * 4 + j] = b
        wts[i * 4 + j] = w
      })
    }
    geo.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(idx, 4))
    geo.setAttribute('skinWeight', new THREE.Float32BufferAttribute(wts, 4))
  }
  if (import.meta.env.DEV && esMadre) window.__madre = huesos.map(h => [h.nombre, h.pos.map(x => +x.toFixed(2)).join(' '), h.angulo?.toFixed(2)].join(' '))
  return { partes, huesos, esMadre, H }
}

// Cómo anda cada uno (ángulos en radianes).
//   zancada   lo que abre la cadera        rodilla   lo que dobla la pierna que vuela
//   brazo     braceo                       alcance   brazos adelantados, de zombi
//   codo      codo recogido                inclina   se echa hacia delante
//   agachado  rodillas dobladas siempre    balanceo  la pelvis cae del lado de la pierna
//             que vuela y el peso pasa de un pie a otro
//   giro      la pelvis gira con cada zancada y el pecho al revés
//   bote      el golpe de cada pisada      cojera    una pierna arrastra
//   abre      brazos separados del cuerpo  rebota    brinca entre pasos
const ANDARES = {
  walker: { zancada: 0.42, rodilla: 0.9, brazo: 0.16, alcance: 0.6, codo: 0.35, inclina: 0.22, agachado: 0.08, balanceo: 0.12, giro: 0.16, bote: 0.03, cojera: 0.35, abre: 0.05 },
  runner: { zancada: 0.85, rodilla: 1.6, brazo: 0.95, alcance: -0.05, codo: 1.15, inclina: 0.5, agachado: 0.16, balanceo: 0.05, giro: 0.24, bote: 0.05, cojera: 0, abre: 0.08 },
  armored: { zancada: 0.4, rodilla: 0.75, brazo: 0.32, alcance: 0.12, codo: 0.45, inclina: 0.18, agachado: 0.14, balanceo: 0.14, giro: 0.1, bote: 0.05, cojera: 0, abre: 0.18 },
  spitter: { zancada: 0.45, rodilla: 1.0, brazo: 0.28, alcance: 0.35, codo: 0.85, inclina: 0.38, agachado: 0.1, balanceo: 0.08, giro: 0.12, bote: 0.03, cojera: 0.12, abre: 0.1 },
  tank: { zancada: 0.32, rodilla: 0.6, brazo: 0.12, alcance: 0.05, codo: 0.3, inclina: 0.1, agachado: 0.1, balanceo: 0.22, giro: 0.12, bote: 0.06, cojera: 0, abre: 0.22 },
  leaper: { zancada: 0.6, rodilla: 1.3, brazo: 0.5, alcance: 0.2, codo: 0.9, inclina: 0.35, agachado: 0.18, balanceo: 0.05, giro: 0.14, bote: 0.04, cojera: 0, abre: 0.1, rebota: 0.1 },
  bloater: { zancada: 0.3, rodilla: 0.55, brazo: 0.3, alcance: 0.15, codo: 0.4, inclina: 0.04, agachado: 0.1, balanceo: 0.26, giro: 0.06, bote: 0.04, cojera: 0, abre: 0.4 },
  healer: { zancada: 0.5, rodilla: 0.95, brazo: 0.24, alcance: 0.4, codo: 0.9, inclina: 0.3, agachado: 0.06, balanceo: 0.09, giro: 0.12, bote: 0.03, cojera: 0.15, abre: 0.08 },
  burrower: { zancada: 0.5, rodilla: 1.05, brazo: 0.55, alcance: 0.45, codo: 0.6, inclina: 0.42, agachado: 0.16, balanceo: 0.08, giro: 0.14, bote: 0.04, cojera: 0, abre: 0.12 }
}
const lerp = (a, b, t) => a + (b - a) * t

async function alienDeMeshy (key, spec) {
  if (!plantillasAlien.has(key)) plantillasAlien.set(key, prepararAlien(key))
  const { partes, huesos: plano, esMadre, H } = await plantillasAlien.get(key)

  // Huesos propios de este ejemplar, con las posiciones relativas al padre.
  const huesos = plano.map(h => {
    const b = new THREE.Bone()
    b.name = h.nombre
    return b
  })
  plano.forEach((h, i) => {
    const padre = h.padre >= 0 ? plano[h.padre].pos : [0, 0, 0]
    huesos[i].position.set(h.pos[0] - padre[0], h.pos[1] - padre[1], h.pos[2] - padre[2])
    if (h.padre >= 0) huesos[h.padre].add(huesos[i])
  })
  huesos[0].updateMatrixWorld(true)
  const esqueleto = new THREE.Skeleton(huesos)

  const g = new THREE.Group()
  // Para `zombie.js`: el cuerpo lo mueve el esqueleto, no hay que menearlo entero.
  g.userData.esqueleto = true
  const mallas = partes.map(({ geo, material }, i) => {
    const m = new THREE.SkinnedMesh(geo, material.clone())
    m.castShadow = true
    m.receiveShadow = true
    // La pose cambia cada fotograma: con la esfera de la pose de reposo se
    // recortaba al estirar una pata.
    m.frustumCulled = false
    if (i === 0) m.add(huesos[0])
    m.bind(esqueleto)
    g.add(m)
    return m
  })
  g.add(contactShadow(spec.boss ? 1.6 : (spec.scale ?? 1) >= 1.5 ? 1.1 : 0.9))

  const B = Object.fromEntries(huesos.map(b => [b.name, b]))
  const fase = Math.random() * 10
  const ritmo = Math.min(2, Math.max(0.5, spec.speed / 3.4)) * 5 / (spec.scale ?? 1)
  let ultimo = -1
  // Del andar al ataque se pasa poco a poco: el cambio en seco era de muñeco.
  let ataque = 0

  if (esMadre) {
    const base = B.cuerpo.position.y
    const zBase = B.cuerpo.position.z
    const eje = new THREE.Vector3()
    const qa = new THREE.Quaternion()
    const qb = new THREE.Quaternion()
    const arriba = new THREE.Vector3(0, 1, 0)
    mallas[0].onBeforeRender = () => {
      const t = performance.now() / 1000
      if (t === ultimo) return
      const dt = ultimo < 0 ? 0 : Math.min(0.1, t - ultimo)
      ultimo = t
      ataque = lerp(ataque, g.userData.andando === false ? 1 : 0, Math.min(1, dt * 5))
      const paso = g.userData.fasePaso ?? (t * ritmo + fase)
      const f = g.userData.ataqueFase ?? (((paso / (Math.PI * 2)) % 1) + 1) % 1
      const turno = g.userData.ataqueLado ?? 0
      const encima = empuje(f) * ataque
      for (let k = 0; k < 8; k++) {
        const a = plano[2 + k].angulo
        // Cuatro patas en el aire y cuatro en el suelo, con una onda que recorre
        // el costado: las arañas no mueven las patas a la vez.
        const q = paso + (k % 2 ? Math.PI : 0) + k * 0.35
        const alza = Math.max(0, Math.sin(q))
        const delante = Math.sin(a) < -0.2
        // Las dos de delante suben despacio y las clava al pegar, con el daño
        // (`ataqueFase`), una vez cada una más arriba; las demás la sostienen.
        const golpe = delante ? Math.max(0, golpeDe(f)) * (k % 2 === turno ? 1 : 0.55) : 0
        const lift = lerp(alza * 0.32, 0.12 + golpe * 0.85 - (delante ? empuje(f) * 0.1 : 0), ataque)
        const yaw = -Math.cos(q) * 0.28 * Math.cos(a) * (1 - ataque)
        eje.set(-Math.sin(a), 0, Math.cos(a))
        qa.setFromAxisAngle(arriba, yaw)
        qb.setFromAxisAngle(eje, lift)
        B['pata' + k].quaternion.copy(qa).multiply(qb)
        // La rodilla cierra lo que sube la pata: la punta vuelve a buscar el suelo.
        B['rodilla' + k].quaternion.setFromAxisAngle(eje, -lift * 0.9 + alza * 0.12 * (1 - ataque) - golpe * 0.3 * ataque)
      }
      const s = Math.sin(paso * 2)
      const anda = 1 - ataque
      B.cuerpo.position.y = base + s * 0.025 * anda - ataque * 0.04
      B.cuerpo.position.z = zBase - encima * 0.12
      B.cuerpo.rotation.set(Math.max(0, golpeDe(f)) * ataque * 0.16 - encima * 0.16 + Math.sin(paso) * 0.02 * anda, Math.sin(paso * 0.5) * 0.05 * anda, Math.sin(paso) * 0.035 * anda)
    }
    // Al morir (caida.js): las patas ceden y se encogen, como las de una araña, y
    // el cuerpo baja con ellas hasta dar con la barriga en el suelo.
    const de = {}
    g.userData.alCaer = (k, t) => {
      for (let i = 0; i < 8; i++) {
        const a = plano[2 + i].angulo
        const p = B['pata' + i]
        const r = B['rodilla' + i]
        de[i] ??= [p.quaternion.clone(), r.quaternion.clone()]
        const c = Math.min(1, Math.max(0, k * 1.5 - (i % 3) * 0.2))
        const e = c * c * (3 - 2 * c)
        const tiembla = Math.sin(t * 17 + i * 2) * 0.05 * (1 - k)
        eje.set(-Math.sin(a), 0, Math.cos(a))
        p.quaternion.copy(de[i][0]).slerp(qa.setFromAxisAngle(eje, 0.85 + (i % 3) * 0.12 + tiembla), e)
        r.quaternion.copy(de[i][1]).slerp(qb.setFromAxisAngle(eje, 0.1 - (i % 2) * 0.35 + tiembla), e)
      }
      B.cuerpo.rotation.set(0.24 * k, 0, Math.sin(t * 9) * 0.05 * (1 - k) + 0.16 * k * k)
    }
  } else {
    const A = ANDARES[key] ?? ANDARES.walker
    const reposo = Object.fromEntries(huesos.map(b => [b.name, b.position.clone()]))
    const yCadera = reposo.cadera.y
    const Lt = yCadera - (reposo.cadera.y + reposo.musloI.y + reposo.rodillaI.y)   // cadera → rodilla
    const Ls = yCadera - Lt                                                         // rodilla → suelo
    // Cada ejemplar con sus rasgos, para que la horda no sean clones.
    const rasgo = { brazoI: (Math.random() - 0.5) * 0.3, brazoD: (Math.random() - 0.5) * 0.3, ladeo: (Math.random() - 0.5) * 0.2 }
    const alcance = (th, kn) => Lt * Math.cos(th) + Ls * Math.cos(th + kn)
    // Pose en ángulos por hueso; la de andar y la de atacar se mezclan.
    const nueva = () => Object.fromEntries(huesos.map(b => [b.name, [0, 0, 0]]))
    const pA = nueva()
    const pB = nueva()

    // Signos (el huésped mira a -Z): x positivo adelanta muslo, hombro y codo;
    // x negativo dobla la rodilla y echa el tronco hacia delante.
    const andar = (P, paso, t) => {
      const s = Math.sin(paso)
      const c = Math.cos(paso)
      const pierna = (lado, p, amp) => {
        const th = Math.sin(p) * A.zancada * amp + A.agachado
        // La rodilla se dobla sobre todo mientras la pierna vuela hacia delante.
        // Dobla más justo al pasar bajo el cuerpo, para que el pie no arrastre;
        // mucho antes, con la pierna aún atrás, parecía arrodillarse.
        const vuelo = Math.max(0, Math.cos(p + 0.2))
        const kn = -(A.rodilla * 0.7 * amp * vuelo * vuelo + 0.05 + A.agachado * 1.6)
        // El pie busca quedar plano; al despegar empuja con la punta.
        const empuje = Math.max(0, -Math.sin(p)) * Math.max(0, Math.cos(p)) * 0.8 * amp
        P['muslo' + lado][0] = th
        P['rodilla' + lado][0] = kn
        P['tobillo' + lado][0] = -(th + kn) - empuje
        return alcance(th, kn)
      }
      const cojo = 1 - A.cojera
      const rI = pierna('I', paso, cojo)
      const rD = pierna('D', paso + Math.PI, 1)
      // La cadera, a la altura que deja apoyado el pie más bajo, con el golpe
      // de la pisada y, si brinca, el salto entre pasos.
      const pisada = Math.pow(Math.max(0, -Math.cos(paso * 2)), 3)
      P.cadera.pos = [
        A.balanceo * 0.3 * c,
        Math.max(rI, rD) - A.bote * pisada + (A.rebota ?? 0) * Math.max(0, Math.cos(paso * 2)) - A.cojera * 0.03 * Math.max(0, -s),
        0
      ]
      P.cadera[1] = -A.giro * s
      P.cadera[2] = A.balanceo * 0.5 * c + A.cojera * 0.08
      // El tronco se echa sobre el pie de apoyo y gira al revés que la pelvis.
      P.lumbar[0] = -A.inclina * 0.5 - pisada * 0.04
      P.lumbar[2] = -A.balanceo * 0.8 * c
      P.pecho[0] = -A.inclina * 0.5 + Math.sin(t * 1.7 + fase) * 0.02
      P.pecho[1] = A.giro * 1.4 * s
      // La cabeza mira al frente con algo de retraso y un ladeo propio.
      P.cuello[0] = A.inclina * 0.55 + Math.sin(paso * 2 - 0.7) * 0.05
      P.cuello[1] = -A.giro * 0.4 * s + Math.sin(t * 0.6 + fase) * 0.25
      P.cuello[2] = rasgo.ladeo + A.balanceo * 0.3 * c
      P.cabeza[0] = Math.sin(paso * 2 - 1.2) * 0.04
      // Brazos al contrario de las piernas y con retraso, colgando a plomo
      // aunque el pecho se incline; las manos caen flojas detrás.
      for (const [lado, sg, m] of [['I', -1, rasgo.brazoI], ['D', 1, rasgo.brazoD]]) {
        const bracea = Math.sin(paso - 0.35) * sg * A.brazo
        P['hombro' + lado][0] = A.inclina + A.alcance + bracea + m
        P['hombro' + lado][2] = sg * (0.06 + A.abre + Math.abs(s) * 0.04)
        P['codo' + lado][0] = A.codo + Math.max(0, bracea) * 0.6 + m * 0.5
        P['mano' + lado][0] = 0.15 + Math.sin(paso - 1.1) * sg * 0.25 + Math.sin(t * 7 + fase + sg) * 0.03
      }
    }

    // Zarpazo: carga el brazo arriba despacio, lo descarga de golpe y vuelve.
    const zarpazo = c => {
      if (c < 0.55) { const r = suave(0, 0.55, c); return [lerp(0.5, 1.8, r), lerp(0.7, 1.2, r), 0] }
      if (c < 0.7) { const r = suave(0.55, 0.7, c); return [lerp(1.8, -0.1, r), lerp(1.2, 0.25, r), Math.sin(r * Math.PI)] }
      const r = suave(0.7, 1, c)
      return [lerp(-0.1, 0.5, r), lerp(0.25, 0.7, r), 0]
    }
    const atacar = (P, paso, t) => {
      const ciclo = paso / (Math.PI * 2)
      const [hI, cI, iI] = zarpazo(((ciclo % 1) + 1) % 1)
      const [hD, cD, iD] = zarpazo((((ciclo + 0.5) % 1) + 1) % 1)
      const golpe = Math.max(iI, iD)
      // Piernas en guardia, una adelantada.
      const thI = 0.4 + A.agachado
      const knI = -0.6 - A.agachado * 2
      const thD = -0.2 + A.agachado
      const knD = -0.35 - A.agachado * 2
      P.musloI[0] = thI; P.rodillaI[0] = knI; P.tobilloI[0] = -(thI + knI)
      P.musloD[0] = thD; P.rodillaD[0] = knD; P.tobilloD[0] = -(thD + knD)
      P.cadera.pos = [0, Math.max(alcance(thI, knI), alcance(thD, knD)) - golpe * 0.04, -golpe * 0.06]
      P.cadera[1] = 0.15
      P.lumbar[0] = -0.2 - A.inclina * 0.5 - golpe * 0.25
      P.pecho[0] = -0.1 - golpe * 0.15
      P.pecho[1] = (iD - iI) * 0.45 + (hI - hD) * 0.08
      P.cuello[0] = 0.25 + A.inclina * 0.5 - golpe * 0.2
      P.cuello[1] = Math.sin(t * 3 + fase) * 0.1
      P.cabeza[0] = -golpe * 0.2
      P.hombroI[0] = hI; P.hombroI[2] = -0.25 - A.abre; P.codoI[0] = cI; P.manoI[0] = 0.3 - iI * 0.5
      P.hombroD[0] = hD; P.hombroD[2] = 0.25 + A.abre; P.codoD[0] = cD; P.manoD[0] = 0.3 - iD * 0.5
    }

    mallas[0].onBeforeRender = () => {
      const t = performance.now() / 1000
      if (t === ultimo) return
      const dt = ultimo < 0 ? 0 : Math.min(0.1, t - ultimo)
      ultimo = t
      // `zombie.js` dice si anda o ataca y lleva la fase, que avanza con la
      // velocidad real del huésped: las piernas van al ritmo al que se mueve por
      // la carretera. Fuera de la partida (retratos, cartas) va con la hora.
      ataque = lerp(ataque, g.userData.andando === false ? 1 : 0, dt ? Math.min(1, dt * 6) : 1)
      const paso = g.userData.fasePaso ?? (t * ritmo + fase)
      for (const b of huesos) { pA[b.name].fill(0); pB[b.name].fill(0) }
      if (ataque < 0.999) andar(pA, paso, t)
      if (ataque > 0.001) atacar(pB, paso, t)
      for (const b of huesos) {
        const a = pA[b.name]
        const z = pB[b.name]
        b.rotation.set(lerp(a[0], z[0], ataque), lerp(a[1], z[1], ataque), lerp(a[2], z[2], ataque))
      }
      const ca = pA.cadera.pos ?? [0, yCadera, 0]
      const cz = pB.cadera.pos ?? [0, yCadera, 0]
      B.cadera.position.set(
        reposo.cadera.x + lerp(ca[0], cz[0], ataque),
        lerp(ca[1], cz[1], ataque),
        reposo.cadera.z + lerp(ca[2], cz[2], ataque)
      )
    }
  }

  g.scale.setScalar((spec.scale ?? 1) * (0.94 + Math.random() * 0.12))
  return g
}

// --- huéspedes con esqueleto de Meshy --------------------------------------------
// Los que más salen llevan esqueleto de verdad puesto en Meshy
// (`herramientas/meshy-rig.mjs`) con su ciclo de andar o de correr hecho con
// captura de movimiento: el esqueleto por código no pasaba de muñeco. Cada uno
// trae un solo .glb (malla, huesos y ciclo). Ataque no trae: se hace por código
// encima del ciclo, girando tronco y brazos en ejes del mundo, que no dependen
// de cómo orientó Meshy cada hueso. `ciclos` es cuántos ciclos del clip van por
// cada vuelta de la fase de `zombie.js`, para que el ritmo no sea de muñeco de
// cuerda.
const ALIEN_ANIMADOS = {
  walker: { archivo: 'models/alien-portador-andar.glb', ciclos: 0.75 },
  // El Corredor y el Escarbador se rehicieron de pie en pose A: los primeros
  // (inclinado a la carrera y agachado sobre un montón de tierra) no admitían
  // esqueleto.
  runner: { archivo: 'models/alien-corredor-correr.glb', ciclos: 0.55 },
  // Meshy nunca le dibujó el taladro: va por código en la mano derecha.
  burrower: { archivo: 'models/alien-escarbador-andar.glb', ciclos: 0.75, adornos: ['taladro'] },
  // Meshy le dejó el saco de huevos casi invisible: se le pone por código.
  spitter: { archivo: 'models/alien-sembrador-andar.glb', ciclos: 0.75, adornos: ['saco'] },
  // Meshy no dibuja brazos-herramienta: la jeringa y los bultos, por código.
  // El Revientaesporas se rehizo de pie en pose A: el de antes, con esqueleto
  // por código, se deformaba al andar.
  bloater: { archivo: 'models/alien-revientaesporas-andar.glb', ciclos: 0.7 },
  healer: { archivo: 'models/alien-injertadora-andar.glb', ciclos: 0.75, adornos: ['jeringa', 'bultos'] },
  armored: { archivo: 'models/alien-encostrado-andar.glb', ciclos: 0.8 },
  // El Saltador se rehizo de pie en pose A: el primero, con patas largas y
  // púas, se estiraba en láminas al moverse.
  // Su carrera levanta tanto la pierna de atrás que atravesaba la cola, y de
  // frente las cruzaba: se le acorta la zancada.
  leaper: { archivo: 'models/alien-saltador-correr.glb', ciclos: 0.6, piernas: 0.6 },
  // Al Coloso le bastó con ponerle esqueleto al modelo que ya había.
  tank: { archivo: 'models/alien-coloso-andar.glb', ciclos: 0.85 }
}
const materialesAclarados = new Map()

// El saco de huevos del Sembrador: bolsa translúcida morada con huevos que
// brillan dentro. Va pegado a la espalda y sigue al pecho del esqueleto.
function sacoDeHuevos () {
  const saco = new THREE.Group()
  const piel = new THREE.MeshStandardMaterial({
    color: 0xb57ad8, emissive: 0x5a1f86, emissiveIntensity: 0.6,
    roughness: 0.25, transparent: true, opacity: 0.55, depthWrite: false
  })
  const bolsa = new THREE.Mesh(new THREE.SphereGeometry(0.3, 18, 14), piel)
  bolsa.scale.set(1, 1.15, 0.85)
  bolsa.castShadow = true
  saco.add(bolsa)
  const huevoGeo = new THREE.SphereGeometry(0.07, 10, 8)
  const huevoMat = new THREE.MeshStandardMaterial({ color: 0xe6a0ff, emissive: 0xd46bff, emissiveIntensity: 1.1, roughness: 0.4 })
  for (let i = 0; i < 9; i++) {
    const huevo = brilla(new THREE.Mesh(huevoGeo, huevoMat))
    const a = Math.random() * Math.PI * 2
    const d = 0.06 + Math.random() * 0.12
    huevo.position.set(Math.cos(a) * d, (Math.random() - 0.5) * 0.3, Math.sin(a) * d * 0.7)
    huevo.scale.set(1, 1.3, 1)
    saco.add(huevo)
  }
  return saco
}

// La jeringa de la Injertadora: cilindro de cristal con líquido rosa que
// brilla, émbolo y aguja. Crece a lo largo de +Y desde la mano.
function jeringa () {
  const j = new THREE.Group()
  const cristal = new THREE.MeshStandardMaterial({ color: 0xf2d8ea, roughness: 0.15, transparent: true, opacity: 0.45, depthWrite: false })
  const liquido = new THREE.MeshStandardMaterial({ color: 0xff7ad0, emissive: 0xff3ab8, emissiveIntensity: 1.2 })
  const acero = new THREE.MeshStandardMaterial({ color: 0xc9d0d6, roughness: 0.3, metalness: 0.8 })
  const pon = (geo, mat, y) => { const m = new THREE.Mesh(geo, mat); m.position.y = y; j.add(m); return m }
  pon(new THREE.CylinderGeometry(0.055, 0.055, 0.1, 10), acero, 0.02)             // abrazadera a la mano
  pon(new THREE.CylinderGeometry(0.07, 0.07, 0.34, 14), cristal, 0.24)            // cuerpo
  brilla(pon(new THREE.CylinderGeometry(0.052, 0.052, 0.26, 12), liquido, 0.26))  // líquido
  pon(new THREE.CylinderGeometry(0.03, 0.045, 0.06, 10), acero, 0.44)             // cono
  pon(new THREE.CylinderGeometry(0.007, 0.007, 0.42, 6), acero, 0.68)             // aguja
  return j
}

// Los bultos de la cabeza de la Injertadora: vainas rosas que brillan.
function bultosCabeza () {
  const b = new THREE.Group()
  const mat = new THREE.MeshStandardMaterial({ color: 0xff8ad8, emissive: 0xff4ac0, emissiveIntensity: 1.0, roughness: 0.35 })
  const geo = new THREE.SphereGeometry(0.06, 12, 10)
  for (const [x, y, z, s] of [[0, 0.06, 0.02, 1.3], [-0.09, 0.02, 0.05, 1], [0.09, 0.03, 0.04, 1.1], [-0.05, 0.08, 0.1, 0.8], [0.06, 0.07, 0.11, 0.9]]) {
    const m = brilla(new THREE.Mesh(geo, mat))
    m.position.set(x, y, z)
    m.scale.set(s, s * 1.25, s)
    b.add(m)
  }
  return b
}

// El taladro del Escarbador: cono estriado que gira, con su casquillo. Como la
// jeringa, crece a lo largo de +Y desde la mano; la broca va en un grupo aparte
// para poder girarla sola.
function taladro () {
  const t = new THREE.Group()
  // Poco metal: sin reflejos alrededor, el metal se ve negro (lo mismo que
  // pasaba con las texturas de Meshy).
  const acero = new THREE.MeshStandardMaterial({ color: 0xd6dde3, roughness: 0.35, metalness: 0.2 })
  const oscuro = new THREE.MeshStandardMaterial({ color: 0x8a939b, roughness: 0.6, metalness: 0.15 })
  // El casquillo es un guantelete que se traga el puño: antes era estrecho y
  // la mano lo atravesaba, así que no parecía que lo empuñase.
  const casquillo = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.12, 0.24, 14), oscuro)
  casquillo.position.y = 0.02
  t.add(casquillo)
  const broca = new THREE.Group()
  broca.position.y = 0.16
  const punta = new THREE.Mesh(new THREE.ConeGeometry(0.09, 0.5, 12), acero)
  punta.position.y = 0.25
  broca.add(punta)
  // Las estrías: tres aspas inclinadas que hacen que se le vea girar.
  for (let i = 0; i < 3; i++) {
    const aspa = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.44, 0.07), oscuro)
    aspa.position.set(Math.cos(i * 2.1) * 0.05, 0.24, Math.sin(i * 2.1) * 0.05)
    aspa.rotation.y = i * 2.1
    aspa.rotation.x = 0.25
    broca.add(aspa)
  }
  t.add(broca)
  t.userData.gira = broca
  return t
}

// Piezas que Meshy no supo dibujar y se ponen por código siguiendo a un hueso.
//   huesos: el primero que exista; desde: la pieza se orienta de ese hueso al
//   suyo (la jeringa sigue al antebrazo); desplaza: en unidades del huésped
//   (+Z es la espalda); late: respira despacio.
const ADORNOS = {
  saco: { crear: sacoDeHuevos, huesos: ['Spine02', 'Spine01', 'Spine'], desplaza: [0, 0.02, 0.26], late: true },
  jeringa: { crear: jeringa, huesos: ['RightHand'], desde: 'RightForeArm', desplaza: [0, 0, 0] },
  bultos: { crear: bultosCabeza, huesos: ['Head'], desplaza: [0, 0.1, 0.02], late: true },
  taladro: { crear: taladro, huesos: ['RightHand'], desde: 'RightForeArm', desplaza: [0, 0, 0], adelanta: 0.05, gira: true }
}

// Cuánto de lo que le falta para tocar al soldado lo pone echándose encima: los
// que ya embisten con el cuerpo entero, poco o nada; el que escupe, nada.
const ALCANZA = { runner: 0, armored: 0.4, bloater: 0.5, spitter: 0, burrower: 0.6 }
const alEncuentro = f => f > 0.68 ? suave(0.68, 0.98, f) : 1 - suave(0.04, 0.4, f)

// Gira el hueso `b` para que `punta` quede hacia `rumbo` (en el mundo), en la
// medida de `k`.
const rumbo = new THREE.Vector3()
const _pa = new THREE.Vector3()
const _pb = new THREE.Vector3()
const _qa = new THREE.Quaternion()
const _qb = new THREE.Quaternion()
const _qc = new THREE.Quaternion()
function apunta (b, punta, rumbo, k) {
  b.updateWorldMatrix(true, true)
  _pa.setFromMatrixPosition(b.matrixWorld)
  _pb.setFromMatrixPosition(punta.matrixWorld).sub(_pa).normalize()
  _qa.identity().slerp(_qb.setFromUnitVectors(_pb, rumbo), Math.min(1, k))
  b.parent.getWorldQuaternion(_qb)
  b.quaternion.premultiply(_qc.copy(_qb).invert().multiply(_qa).multiply(_qb))
}

// Cuántos ciclos da cada alien por vuelta de la fase de `zombie.js` y cuánto abre la
// zancada para que el pie que pisa no resbale (ver `zancada.js`). Andan deprisa
// para lo que mide un ciclo de ANDAR: solo con más pasos por segundo serían muñecos
// de cuerda, así que se abre algo el paso (con un 38 % más daban zancadas de
// vallista: 14 % como mucho) y el ritmo sube hasta `RITMO_MAX` ciclos por segundo,
// menos en los grandes. Lo que aún falte, una quinta parte en los más rápidos, no se
// ve. Se mide una vez por forma: todos sus ejemplares son el mismo modelo.
const ABRE_EL_PASO = 1.14
const RITMO_MAX = 1.7
const pasosDeAlien = new Map()
function pasoDeAlien (key, def, spec, { modelo, mixer, clip, puntas, patas, piernas, k }) {
  if (pasosDeAlien.has(key)) return pasosDeAlien.get(key)
  const corre = /correr/.test(def.archivo)
  const talla = spec.scale ?? 1
  const abre = corre || patas.length < 2 || talla > 1.5 ? 1 : ABRE_EL_PASO
  const avance = puntas.length === 2 ? avancePorCiclo(puntas, u => {
    mixer.setTime(u * clip.duration)
    for (const p of piernas) p.b.quaternion.slerp(p.reposo, 1 - def.piernas)
    if (abre > 1) for (const p of patas) amplificar(p.muslo, p.reposo[0], abre)
    modelo.updateMatrixWorld(true)
  }, new THREE.Vector3(0, 0, 1)) * k : 0
  mixer.setTime(0)
  modelo.updateMatrixWorld(true)
  // `zombie.js` suma 2,6 de fase por metro (a talla uno): lo que falta para que una
  // vuelta entera sean `avance` metros. Si no se ha podido medir, el de la tabla.
  const tope = corre ? Infinity : RITMO_MAX / Math.sqrt(talla) * Math.PI * 2 * talla / (2.6 * spec.speed)
  // (A los que corren, un cuarto más: en el aire no se mide y el pie llegaba tarde.)
  const ciclos = avance > 0.5 ? Math.min(tope, Math.PI * 2 * (corre ? 1.25 : 1) / (2.6 * avance)) : def.ciclos
  const r = { ciclos, abre, corre }
  pasosDeAlien.set(key, r)
  return r
}

async function alienAnimado (key, spec) {
  const def = ALIEN_ANIMADOS[key]
  const gltf = await cargarGLTF(def.archivo)
  const clip = gltf.animations[0]
  if (!clip) throw new Error('sin animación')
  const modelo = clonarConHuesos(gltf.scene)
  let piel = null
  modelo.traverse(o => {
    if (!o.isMesh) return
    if (!materialesAclarados.has(o.material)) materialesAclarados.set(o.material, aclararMaterial(o.material, key))
    o.material = materialesAclarados.get(o.material)
    o.castShadow = true
    o.receiveShadow = true
    // La pose cambia cada fotograma: con la caja de reposo se recortaba.
    o.frustumCulled = false
    if (o.isSkinnedMesh && !piel) piel = o
  })
  if (!piel) throw new Error('sin malla con huesos')

  // Meshy los deja mirando a +Z; los huéspedes avanzan hacia -Z. Se escalan
  // a la altura de un huésped con los pies en el suelo.
  // Piernas en reposo (pose A, rectas) para poder acortar la zancada.
  const piernas = def.piernas == null ? [] : ['LeftUpLeg', 'LeftLeg', 'RightUpLeg', 'RightLeg']
    .map(n => modelo.getObjectByName(n)).filter(Boolean).map(b => ({ b, reposo: b.quaternion.clone() }))
  // Los brazos COLGANDO, para los ataques. Cada modelo trae los suyos a su manera
  // (pegados, en cruz, con el codo doblado) y su ciclo de andar los deja donde
  // sea: girarlos «hacia delante» desde ahí levantaba el brazo en unos y lo
  // retorcía en otros (al Revientaesporas se le iban las manos a la cara y la
  // Injertadora pinchaba al cielo). Así que al atacar se parte de una postura
  // conocida —el brazo recto hacia abajo— y sobre ella se escribe el gesto. Se
  // mide ahora, con el esqueleto todavía en su pose de reposo.
  modelo.updateMatrixWorld(true)
  const haciaAbajo = new THREE.Vector3(0, -1, 0)
  const colgando = ['Left', 'Right'].map(lado => {
    const brazo = modelo.getObjectByName(lado + 'Arm')
    const codo = modelo.getObjectByName(lado + 'ForeArm')
    if (!brazo || !codo) return null
    const a = brazo.getWorldPosition(new THREE.Vector3())
    const hacia = codo.getWorldPosition(new THREE.Vector3()).sub(a).normalize()
    const baja = new THREE.Quaternion().setFromUnitVectors(hacia, haciaAbajo)
    return {
      brazo: brazo.parent.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(baja.multiply(brazo.getWorldQuaternion(new THREE.Quaternion()))),
      codo: codo.quaternion.clone()
    }
  })
  // Las piernas enteras, también en reposo: al pelear se plantan (ver más abajo).
  const patas = ['Left', 'Right'].map(l => ['UpLeg', 'Leg', 'Foot'].map(n => modelo.getObjectByName(l + n)))
    .filter(p => p.every(Boolean)).map(p => ({ muslo: p[0], rodilla: p[1], pie: p[2], reposo: p.map(b => b.quaternion.clone()) }))
  const cajaReposo = new THREE.Box3().setFromObject(modelo)
  const altoPie = patas.length ? Math.min(...patas.map(p => p.pie.getWorldPosition(new THREE.Vector3()).y)) - cajaReposo.min.y : 0
  // Las puntas de los pies: andando, la más baja es la que se apoya en el suelo.
  const puntas = ['Left', 'Right'].map(l => modelo.getObjectByName(l + 'ToeBase') ?? modelo.getObjectByName(l + 'Foot')).filter(Boolean)
  const altoPunta = puntas.length ? Math.min(...puntas.map(b => b.getWorldPosition(new THREE.Vector3()).y)) - cajaReposo.min.y : 0
  const mixer = new THREE.AnimationMixer(modelo)
  const accion = mixer.clipAction(clip)
  accion.play()
  mixer.setTime(0)
  modelo.updateMatrixWorld(true)
  const caja = new THREE.Box3().setFromObject(modelo)
  const pivote = new THREE.Group()
  const k = ALTO_HUESPED / Math.max(caja.max.y - caja.min.y, 1e-3)
  const { ciclos, abre, corre } = pasoDeAlien(key, def, spec, { modelo, mixer, clip, puntas, patas, piernas, k })
  pivote.scale.setScalar(k)
  pivote.rotation.y = Math.PI
  modelo.position.y = -caja.min.y
  // Entre el pivote y el modelo, la figura ENTERA: es lo que mueven los gestos
  // (echarse encima, agacharse, ladearse al andar). Aparte del pivote, que es
  // el que sacuden los golpes (`figura`), para que no se pisen.
  const gesto = new THREE.Group()
  gesto.add(modelo)
  pivote.add(gesto)

  const g = new THREE.Group()
  g.userData.esqueleto = true
  // La figura, aparte del grupo: los golpes la sacuden a ella y no al grupo,
  // que es quien lleva la posición en el carril y la barra de vida.
  g.userData.figura = pivote
  g.add(pivote)
  g.add(contactShadow((spec.scale ?? 1) >= 1.5 ? 1.1 : 0.9))

  const hueso = n => modelo.getObjectByName(n)
  const tronco = hueso('Spine01') ?? hueso('Spine')
  const pecho = hueso('Spine02') ?? tronco
  const cabeza = hueso('Head')
  const brazos = [hueso('LeftArm'), hueso('RightArm')]
  const antebrazos = [hueso('LeftForeArm'), hueso('RightForeArm')]
  const adornos = (def.adornos ?? []).map(nombre => {
    const a = ADORNOS[nombre]
    const pieza = a.crear()
    g.add(pieza)
    return { ...a, pieza, hueso: a.huesos.map(hueso).find(Boolean), origen: a.desde ? hueso(a.desde) : null }
  }).filter(a => a.hueso)
  const enHueso = new THREE.Vector3()
  const enOrigen = new THREE.Vector3()
  const arribaY = new THREE.Vector3(0, 1, 0)
  // Al final de cada fotograma, ya con el zarpazo aplicado: si no, la jeringa
  // se quedaba atrás del brazo al golpear.
  const colocarAdornos = t => {
    if (!adornos.length) return
    g.updateMatrixWorld(true)
    for (const a of adornos) {
      a.hueso.getWorldPosition(enHueso)
      g.worldToLocal(enHueso)
      a.pieza.position.set(enHueso.x + a.desplaza[0], enHueso.y + a.desplaza[1], enHueso.z + a.desplaza[2])
      if (a.origen) {
        a.origen.getWorldPosition(enOrigen)
        g.worldToLocal(enOrigen)
        a.pieza.quaternion.setFromUnitVectors(arribaY, enOrigen.subVectors(enHueso, enOrigen).normalize())
        // Un poco hacia delante por el antebrazo, para que la mano quede dentro.
        if (a.adelanta) a.pieza.position.addScaledVector(enOrigen, a.adelanta)
      }
      if (a.late) a.pieza.scale.setScalar(1 + Math.sin(t * 3 + fase) * 0.05)
      // La broca gira siempre y se embala al cavar o al atacar, que es cuando
      // `zombie.js` deja de decir que anda.
      if (a.gira && a.pieza.userData.gira) a.pieza.userData.gira.rotation.y = t * (g.userData.andando === false ? 34 : 9)
    }
  }
  // Girar un hueso —o la figura entera— sobre un eje de la FIGURA en el mundo, sea
  // cual sea su orientación local: 'x' el lateral, 'y' el vertical y 'z' el de la
  // marcha. Signos sobre el lateral: positivo lleva hacia delante lo que cuelga
  // (un brazo) y hacia atrás lo que se levanta (el tronco se echa adelante con
  // negativo).
  const qMundo = new THREE.Quaternion()
  const qPadre = new THREE.Quaternion()
  const ejes = { x: new THREE.Vector3(), y: new THREE.Vector3(0, 1, 0), z: new THREE.Vector3() }
  const gira = (b, eje, ang) => {
    if (!b || !ang) return
    b.parent.getWorldQuaternion(qPadre)
    qMundo.setFromAxisAngle(ejes[eje], ang)
    b.quaternion.premultiply(qPadre.clone().invert().multiply(qMundo).multiply(qPadre))
  }
  // Mover la figura entera, en metros de un huésped de talla uno: hacia delante
  // (adonde anda) y hacia arriba. El Coloso da el paso a su medida.
  const talla = spec.scale ?? 1
  const tramo = new THREE.Vector3()
  const medida = new THREE.Vector3()
  const mueve = (adelante, arriba) => {
    pivote.getWorldQuaternion(qPadre).invert()
    const escala = pivote.getWorldScale(medida).x || 1
    tramo.copy(ejes.z).multiplyScalar(adelante * talla).addScaledVector(ejes.y, arriba * talla)
    gesto.position.add(tramo.applyQuaternion(qPadre).multiplyScalar(1 / escala))
  }
  const pose = { gira, mueve, tronco, pecho, cabeza, brazos, antebrazos, todo: gesto }
  const coreografia = ATAQUES[key] ?? ATAQUES.walker
  const andar = PASOS[key] ?? {}
  // Cada individuo anda a su manera: más o menos marcado, a su compás y algo torcido.
  const yo = { amp: 0.7 + Math.random() * 0.6, compas: Math.random() * 6.28, torcido: (Math.random() - 0.5) * 0.12, lado: Math.random() < 0.5 ? -1 : 1 }

  const fase = Math.random() * 10
  let ultimo = -1
  let ataque = 0
  let espera = 0
  const alcanza = ALCANZA[key] ?? 1
  // El Portador ya trae las patas dobladas de por sí: con la guardia entera peleaba en cuclillas.
  const guardia = key === 'walker' ? 0.45 : 1
  const pisa = new THREE.Vector3()
  g.userData.gesto = gesto
  g.userData.colocarAdornos = colocarAdornos     // al caer los sigue moviendo caida.js
  piel.onBeforeRender = () => {
    const t = performance.now() / 1000
    if (t === ultimo) return
    const dt = ultimo < 0 ? 0 : Math.min(0.1, t - ultimo)
    ultimo = t
    const atacando = g.userData.andando === false && !def.sinZarpazo
    ataque = lerp(ataque, atacando ? 1 : 0, dt ? Math.min(1, dt * 6) : 1)
    // Fuera de la partida (retratos, cartas) va con la hora.
    const paso = g.userData.fasePaso ?? (t * 5 + fase)
    espera = lerp(espera, g.userData.esperando ? 1 : 0, dt ? Math.min(1, dt * 5) : 1)
    const quieto = Math.max(ataque, espera)
    const vueltas = paso / (Math.PI * 2) * ciclos
    mixer.setTime(((vueltas % 1) + 1) % 1 * clip.duration)
    for (const p of piernas) p.b.quaternion.slerp(p.reposo, 1 - def.piernas)
    if (abre > 1.01) for (const p of patas) amplificar(p.muslo, p.reposo[0], abre)

    // Los gestos suman sobre cero: la figura entera vuelve a su sitio cada fotograma.
    gesto.position.set(0, 0, 0)
    gesto.quaternion.identity()
    ejes.x.set(1, 0, 0).applyQuaternion(g.getWorldQuaternion(qMundo))
    ejes.z.crossVectors(ejes.y, ejes.x)

    // --- su forma de andar, encima del ciclo de Meshy (ver `PASOS` en gestos.js) ---
    const anda = 1 - quieto
    if (anda > 0.01) {
      const zancada = vueltas * Math.PI * 2
      gira(gesto, 'x', -(andar.inclina ?? 0) * anda)
      gira(gesto, 'z', ((andar.balanceo ?? 0) * yo.amp * Math.sin(zancada) +
        (andar.cojera ?? 0) * 0.06 * Math.max(0, Math.sin(zancada)) * yo.lado) * anda)
      gira(gesto, 'y', yo.torcido * anda)
      // Con la zancada más abierta la cadera baja lo justo para que el pie que pisa
      // llegue al suelo (corriendo no: ahí hay un momento con los dos en el aire).
      if (!corre && puntas.length === 2) {
        gesto.updateMatrixWorld(true)
        const bajo = Math.min(puntas[0].getWorldPosition(pisa).y, puntas[1].getWorldPosition(pisa).y)
        const escala = pivote.getWorldScale(pisa).y
        g.getWorldPosition(pisa)
        mueve(0, Math.max(-0.22, Math.min(0.12, (pisa.y + altoPunta * escala - bajo) / talla)) * anda)
      }
      mueve(0, (andar.bote ?? 0) * yo.amp * Math.abs(Math.sin(zancada)) * anda)
      gira(cabeza, 'y', (andar.cabeza ?? 0) * Math.sin(t * 1.3 + yo.compas) * anda)
    }

    // --- plantado (29/12): peleando o haciendo cola -----------------------------
    // Antes el ciclo de andar se quedaba congelado donde le pillara: peleaban
    // medio arrodillados o con un pie en el aire. Ahora abre las piernas, una
    // delante y otra detrás con las rodillas flojas, y se apoya en el pie más bajo.
    const f = g.userData.ataqueFase ?? (((paso / (Math.PI * 2)) % 1) + 1) % 1
    const tumbo = g.userData.tumbo ?? 0
    if (quieto > 0.01 && patas.length) {
      const e = empuje(f) * ataque
      patas.forEach((p, i) => {
        p.muslo.quaternion.slerp(p.reposo[0], quieto)
        p.rodilla.quaternion.slerp(p.reposo[1], quieto)
        p.pie.quaternion.slerp(p.reposo[2], quieto)
        const delante = (i === 0) === (yo.lado > 0)
        const muslo = (delante ? 0.42 + e * 0.3 : -0.22 - e * 0.22 - tumbo * 0.4) * guardia
        const rodilla = (delante ? -0.6 - e * 0.1 : -0.42 + e * 0.2) * guardia
        gira(p.muslo, 'x', muslo * quieto)
        gira(p.rodilla, 'x', rodilla * quieto)
        gira(p.pie, 'x', -(muslo + rodilla) * quieto)
      })
      gesto.updateMatrixWorld(true)
      const bajo = Math.min(...patas.map(p => p.pie.getWorldPosition(pisa).y))
      const escala = pivote.getWorldScale(pisa).y
      g.getWorldPosition(pisa)
      mueve(0, (pisa.y + altoPie * escala - bajo) / talla * quieto)
    }
    // Esperando turno: se mece, amaga con los brazos y busca por dónde entrar.
    if (espera > 0.01) {
      const a = espera * (1 - ataque)
      const s = Math.sin(t * 2.3 * yo.amp + yo.compas)
      for (let i = 0; i < 2; i++) {
        if (!colgando[i]) continue
        brazos[i]?.quaternion.slerp(colgando[i].brazo, a)
        antebrazos[i]?.quaternion.slerp(colgando[i].codo, a)
        gira(brazos[i], 'x', (0.45 + Math.sin(t * 3.1 + yo.compas + i * 2.2) * 0.22) * a)
        gira(antebrazos[i], 'x', 0.9 * a)
      }
      gira(gesto, 'z', s * 0.06 * a)
      gira(tronco, 'x', -(0.2 + Math.sin(t * 1.7 + yo.compas) * 0.06) * a)
      gira(cabeza, 'y', Math.sin(t * 1.1 + yo.compas * 2) * 0.45 * a)
    }

    // --- su ataque (ver `ATAQUES` en gestos.js), al compás del mordisco de verdad ---
    // La fase la da el juego (`ataqueFase`: 0 recién pegado, 1 al pegar); sin
    // ella —una carta, un retrato— va con el paso.
    if (ataque > 0.01) {
      for (let i = 0; i < 2; i++) {
        if (!colgando[i]) continue
        brazos[i]?.quaternion.slerp(colgando[i].brazo, ataque)
        antebrazos[i]?.quaternion.slerp(colgando[i].codo, ataque)
      }
      const a = ataque * (1 - tumbo * 0.8)
      coreografia(pose, f, g.userData.ataqueLado ?? 0, a, t)
      const da = DESCARGA[key]?.(f, g.userData.ataqueLado ?? 0)
      if (da && da.k > 0.01) {
        rumbo.copy(ejes.z).addScaledVector(ejes.y, da.alto).normalize()
        for (const i of da.con) {
          if (!brazos[i] || !antebrazos[i]?.children[0]) continue
          apunta(brazos[i], antebrazos[i], rumbo, da.k * a)
          apunta(antebrazos[i], antebrazos[i].children[0], rumbo, da.k * a)
        }
      }
      // Y se echa encima lo que le falte para TOCAR al soldado: los zarpazos se
      // quedaban a medio metro y parecía que peleaban con el aire.
      const falta = Math.max(0, g.userData.falta ?? 0) * alcanza
      if (falta) mueve(falta / talla * alEncuentro(f) * a, 0)
    }
    // El culatazo de un soldado: la cabeza y el cuerpo se van atrás.
    if (tumbo > 0.01) {
      const k = tumbo * tumbo * (3 - 2 * tumbo)
      mueve(-0.3 * k, 0)
      gira(gesto, 'x', 0.3 * k)
      gira(tronco, 'x', 0.35 * k)
      gira(tronco, 'y', yo.lado * 0.4 * k)
      gira(cabeza, 'x', 0.5 * k)
      for (const b of brazos) gira(b, 'x', 0.7 * k)
    }
    colocarAdornos(t)
  }

  g.scale.setScalar((spec.scale ?? 1) * (0.94 + Math.random() * 0.12))
  return g
}

// La coraza de resina que se VE (11/12/2026; las cuentas, en `CORAZA` de
// config.js). Una segunda piel verde y translúcida, algo más gorda que el
// cuerpo, que sigue al mismo esqueleto: cada malla del alien tiene una gemela
// con la misma geometría (y, si es de esqueleto, los mismos huesos) inflada
// por su normal en el sombreador. Transparente, así que se dibuja después de
// lo opaco, cuando los huesos ya están puestos en ese fotograma. Una por
// geometría: lo que se infla va en unidades de cada modelo, que no son iguales.
const materialesCoraza = new Map()
function materialCoraza (geo) {
  if (materialesCoraza.has(geo)) return materialesCoraza.get(geo)
  if (!geo.boundingSphere) geo.computeBoundingSphere()
  const grosor = geo.boundingSphere.radius * 0.05
  const m = new THREE.MeshStandardMaterial({
    color: 0x8dffb0, emissive: 0x2fb862, emissiveIntensity: 0.8,
    roughness: 0.15, metalness: 0, transparent: true, opacity: 0.5, depthWrite: false
  })
  // Más opaca en el contorno que de frente (como un caramelo): de frente deja
  // ver al bicho y el borde dibuja la costra, que es lo que se lee de lejos.
  m.onBeforeCompile = sh => {
    sh.vertexShader = sh.vertexShader.replace('#include <begin_vertex>',
      `#include <begin_vertex>\n  transformed += normalize(objectNormal) * ${grosor.toFixed(5)};`)
    sh.fragmentShader = sh.fragmentShader.replace('#include <opaque_fragment>',
      `float borde = 1.0 - abs(dot(normalize(vNormal), normalize(vViewPosition)));
  diffuseColor.a = mix(diffuseColor.a, 0.95, borde * borde);
  #include <opaque_fragment>`)
  }
  m.customProgramCacheKey = () => 'coraza' + grosor.toFixed(5)
  materialesCoraza.set(geo, m)
  return m
}

// Le pone la coraza a la figura de un alien y devuelve con qué quitársela.
// `fuera` es lo que no hay que forrar (la barra de vida cuelga de la figura).
export function vestirCoraza (raiz, fuera) {
  const mallas = []
  raiz.traverse(o => {
    // Lo de material sin luz (la mancha de sombra a los pies) no se forra.
    if (!o.isMesh || o.userData.coraza || o.material?.isMeshBasicMaterial) return
    for (let p = o; p; p = p.parent) if (p === fuera) return
    mallas.push(o)
  })
  const pieles = []
  for (const o of mallas) {
    const piel = o.isSkinnedMesh ? new THREE.SkinnedMesh(o.geometry, materialCoraza(o.geometry)) : new THREE.Mesh(o.geometry, materialCoraza(o.geometry))
    if (o.isSkinnedMesh) piel.bind(o.skeleton, o.bindMatrix)
    piel.position.copy(o.position)
    piel.quaternion.copy(o.quaternion)
    piel.scale.copy(o.scale)
    piel.userData.coraza = true
    piel.castShadow = false
    piel.frustumCulled = false
    o.parent.add(piel)
    pieles.push(piel)
  }
  return () => { for (const p of pieles) p.removeFromParent() }
}

export async function buildZombieMesh (key, spec) {
  if (MODELS[key]) {
    const m = await loadModel(MODELS[key])
    m.scale.setScalar(spec.scale ?? 1)
    return m
  }
  if (ALIEN_ANIMADOS[key]) {
    try {
      return await alienAnimado(key, spec)
    } catch {
      // Sin su archivo con esqueleto: el modelo de siempre con esqueleto por código.
    }
  }
  if (ALIEN_MODELS[key]) {
    try {
      return await alienDeMeshy(key, spec)
    } catch {
      // Esta forma aún no tiene modelo: va con su figura de piezas.
    }
  }
  return placeholderAlien(key, spec)
}

// El equipo que se le ve puesto a un soldado mejorado.
//
// Pagar dos mejoras y que la figura siga siendo idéntica era el agujero: el
// dinero se iba en números que solo salen en la tienda. Ahora el veterano se
// reconoce en el campo — casco, hombreras y bocacha —, que es donde se mira.
//
// Las piezas cuelgan de los huesos, como los brazos-herramienta de los
// huéspedes: el hueso ya se mueve con la animación, así que la pieza va sola.
// Los tamaños se dan en unidades del mundo y se dividen por la escala del
// hueso, porque cada modelo viene con la suya.
export function vestirMejoras (mesh, nivel) {
  if (!nivel) return
  const acero = mat(0x6f7a74, 0.45, 0.55)
  const oliva = mat(0x4d5540, 0.8, 0.1)
  const oro = mat(0xd9a93a, 0.35, 0.7)
  const esc = new THREE.Vector3()

  const colgar = (hueso, pieza, [x, y, z]) => {
    if (!hueso) return
    hueso.getWorldScale(esc)
    const k = 1 / Math.max(1e-4, esc.x)
    pieza.scale.multiplyScalar(k)
    pieza.position.set(x * k, y * k, z * k)
    hueso.add(pieza)
  }

  // Todo va a la ESPALDA y a los hombros: la cámara del juego mira a los
  // soldados desde atrás, así que un detalle en el pecho no lo ve nadie.
  const espalda = mesh.getObjectByName('Spine02') ?? mesh.getObjectByName('Spine01')
  if (nivel >= 1 && espalda) {
    // Petate y manta enrollada: el primer galón se lleva a la espalda.
    const carga = new THREE.Group()
    const petate = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.22, 0.11), oliva)
    carga.add(petate)
    const manta = new THREE.Mesh(new THREE.CapsuleGeometry(0.045, 0.19, 3, 8), oliva)
    manta.rotation.z = Math.PI / 2
    manta.position.set(0, -0.13, 0.01)
    carga.add(manta)
    colgar(espalda, carga, [0, 0.06, 0.13])
  }

  if (nivel >= 3) {
    for (const lado of ['Left', 'Right']) {
      const hombro = mesh.getObjectByName(lado + 'Shoulder')
      const placa = new THREE.Mesh(new THREE.SphereGeometry(0.085, 10, 8, 0, Math.PI * 2, 0, Math.PI / 2.2), acero)
      placa.scale.set(1.05, 0.62, 1.15)
      colgar(hombro, placa, [0, 0.04, 0])
    }
  }

  // El último galón se ve de lejos: la antena de la radio, con su punta.
  if (nivel >= 5 && espalda) {
    const radio = new THREE.Group()
    const palo = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.012, 0.42, 5), acero)
    palo.position.y = 0.21
    palo.rotation.z = -0.22
    radio.add(palo)
    const punta = new THREE.Mesh(new THREE.SphereGeometry(0.022, 8, 6), oro)
    punta.position.set(0.09, 0.42, 0)
    radio.add(punta)
    colgar(espalda, radio, [-0.07, 0.1, 0.14])
  }
}

// Las defensas, hechas en Blender (`herramientas/blender/defensas.py`). Antes
// las tres eran `buildSandbagsMesh` —cinco cápsulas y un poste— con otro color,
// y la alambrada y la carga no se distinguían de los sacos. Isidro: «los sacos
// se ven poco realistas». Cada una trae su modelo; si no llega (sin red, o una
// defensa sin modelo), se usa el de siempre.
const MODELO_DEFENSA = {
  sandbags: 'defensa-sacos', spikes: 'defensa-alambrada', mines: 'defensa-carga',
  erizos: 'defensa-erizos', torreta: 'defensa-torreta'
}
let cargadorDefensas = null
const moldesDefensa = new Map()

function moldeDefensa (nombre) {
  if (!cargadorDefensas) {
    cargadorDefensas = cargadorGLTF().setDRACOLoader(
      new DRACOLoader().setDecoderPath(`${import.meta.env.BASE_URL}draco/`).setDecoderConfig({ type: 'wasm' }))
  }
  if (!moldesDefensa.has(nombre)) {
    moldesDefensa.set(nombre, cargadorDefensas.loadAsync(`${import.meta.env.BASE_URL}models/${nombre}.glb`).then(g => g.scene))
  }
  return moldesDefensa.get(nombre)
}

export async function buildDefensaMesh (key, spec) {
  const nombre = MODELO_DEFENSA[key]
  if (!nombre) return buildSandbagsMesh(spec)
  let molde
  try {
    molde = await moldeDefensa(nombre)
  } catch (e) {
    console.warn('Sin modelo de', key, e)
    return buildSandbagsMesh(spec)
  }
  const g = new THREE.Group()
  const copia = molde.clone(true)
  copia.traverse(o => {
    if (!o.isMesh) return
    // Geometría propia: la partida y las fotos de la armería sueltan la de cada
    // figura al quitarla, y compartida dejaría a las demás sin la suya.
    o.geometry = o.geometry.clone()
    o.castShadow = true
    o.receiveShadow = true
    // La luz de la carga parpadea: encendida un cuarto de segundo de cada uno.
    if (/^brillo/.test(o.material?.name ?? '')) {
      o.onBeforeRender = () => {
        o.material.emissiveIntensity = (performance.now() / 1000) % 1 < 0.25 ? 3.2 : 0.25
      }
    }
  })
  // La torreta: el cabezal gira hacia el blanco (lo mueve soldier.js) y de la
  // boca sale el fogonazo, como en los soldados.
  const cabezal = copia.getObjectByName('torreta-cabezal')
  const boca = copia.getObjectByName('torreta-boca')
  if (cabezal) g.userData.cabezal = cabezal
  if (boca) {
    const fogonazo = montarFogonazo({ userData: { muzzleZ: 0 } })
    boca.add(fogonazo)
    g.userData.flash = fogonazo
  }
  // A 0,8 de su tamaño de Blender cubre unas tres cuartas partes del carril,
  // como una barrera de verdad. (Los sacos de antes se quedaban en 0,59 de los
  // suyos, pero por accidente: el rebote al colocarlos los encogía fotograma a
  // fotograma. Ver `spec.fija` en soldier.js.)
  copia.scale.setScalar(0.8)
  g.add(copia)
  g.add(contactShadow(0.8))
  return g
}

export function buildSandbagsMesh (spec) {
  const parts = new THREE.Group()
  const a = mat(spec.color, 0.97)
  const b = mat(spec.accent, 0.97)
  let i = 0
  for (const [y, xs] of [[0.26, [-0.56, 0, 0.56]], [0.72, [-0.28, 0.28]]]) {
    for (const x of xs) {
      const s = piece(parts, cap(0.28, 0.48, 5, 12), i++ % 2 ? a : b, x, y, 0, 0, (Math.random() - 0.5) * 0.3, Math.PI / 2)
      s.scale.set(1, 1, 0.82)
    }
  }
  piece(parts, box(0.1, 1.05, 0.1, 0.03), mat(0x6b543a, 0.92), 0.7, 0.52, 0)
  for (let k = 0; k < 3; k++) {
    piece(parts, cap(0.016, 0.85, 3, 6), mat(0x8d8f92, 0.5, 0.4), 0.7, 0.32 + k * 0.26, 0, 0, 0, Math.PI / 2)
  }

  const g = bake(parts)
  g.add(contactShadow(1.2))
  return g
}

// --- el lanzallamas de Blender --------------------------------------------------------
// Isidro, 01/10: «el lanzallamas debería ser más realista como los demás».
// Se carga una vez al abrir el juego y se hornea (`bake` mete el color de cada
// material en los vértices: la lanza y la mochila acaban en una o dos llamadas
// de dibujo cada una). Si no llega, quedan las piezas de siempre.
let lanzallamas = null
const lanzallamasListo = moldeDefensa('arma-lanzallamas').then(escena => {
  const saca = (nombre, hornear) => {
    const o = escena.getObjectByName(nombre)
    if (!o) throw new Error('falta ' + nombre)
    const g = new THREE.Group()
    g.add(o.clone(true))
    return hornear ? bake(g, false) : g
  }
  // La lanza va SIN hornear: `buildWeapon` hornea el arma entera al final, y
  // horneada dos veces salía blanca (la segunda lee el material blanco de la
  // primera). La mochila no pasa por ahí: se hornea aquí.
  lanzallamas = { lanza: saca('lanza', false), bombonas: saca('bombonas', true) }
}).catch(e => console.warn('Sin lanzallamas de Blender:', e))

// Cada figura necesita su geometría: al quitarla, la partida la suelta, y
// compartida dejaría sin ella a las demás.
function copiaConGeometria (molde) {
  const c = molde.clone(true)
  c.traverse(o => { if (o.isMesh) { o.geometry = o.geometry.clone(); o.castShadow = true } })
  return c
}

// El cazabombardero del ataque aéreo y del napalm.
export function cargarAvion () {
  return moldeDefensa('avion-ataque').then(escena => escena.clone(true))
}
