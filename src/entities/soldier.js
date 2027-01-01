import * as THREE from 'three'
import { buildSoldierMesh, buildDefensaMesh, vestirMejoras } from '../assets.js'
import { laneX, rowZ } from '../world.js'
import { createHealthBar } from './healthbar.js'
import { factorMejora, nivelMejora } from '../systems/cartera.js'
import { sePisa } from '../systems/navegacion.js'
import { maneraDe } from '../personalidad.js'

// Uno solo para todos los soldados: esto se usa seis veces por figura y por
// fotograma, y crear un cuaternión cada vez es basura que recoger cuarenta
// veces por segundo.
const _giro = new THREE.Quaternion()
const _euler = new THREE.Euler()

let nextId = 1

// Repertorio de gestos de espera. Cada uno recibe `k` (0 → 1 → 0, una campana)
// y desplaza la pose base; nada de esto sustituye la animación de fondo, se
// suma encima, así que la respiración y el balanceo siguen por debajo.
const GESTURES = {
  // Se separa el arma del cuerpo y la mira: ¿cuánto me queda?
  revisarArma: {
    dur: 1.5,
    apply (k, limbs, ud) {
      if (ud.weapon) {
        ud.weapon.position.y += k * 0.16
        ud.weapon.position.z += k * 0.1
        ud.weapon.rotation.z += k * 0.6
      }
      limbs.armL.rotation.x += k * 0.5
      limbs.armR.rotation.x += k * 0.35
      if (ud.head) ud.head.rotation.x += k * 0.45
    }
  },
  // Mano a la cabeza para recolocarse el casco.
  ajustarCasco: {
    dur: 1.3,
    apply (k, limbs, ud) {
      limbs.armL.rotation.x += k * 1.5
      limbs.armL.userData.lower.rotation.x += k * 0.9
      limbs.armL.rotation.z -= k * 0.5
      if (ud.head) ud.head.rotation.z += k * 0.15
    }
  },
  // Mira atrás por encima del hombro. El más efectivo de todos: parece que
  // está pendiente de algo que el jugador no ve.
  mirarAtras: {
    dur: 1.8,
    apply (k, limbs, ud) {
      if (ud.head) {
        ud.head.rotation.y += k * 1.5
        ud.head.rotation.x -= k * 0.12
      }
      if (ud.figure) ud.figure.rotation.y += k * 0.28
    }
  },
  // Estira el cuello y los hombros: lleva horas de pie.
  estirar: {
    dur: 1.6,
    apply (k, limbs, ud) {
      if (ud.head) ud.head.rotation.x -= k * 0.35
      limbs.armL.rotation.x -= k * 0.3
      limbs.armR.rotation.x -= k * 0.22
      limbs.legL.userData.lower.rotation.x -= k * 0.12
    }
  },
  // Dos golpecitos al cargador para asentarlo.
  golpearCargador: {
    dur: 1.1,
    apply (k, limbs, ud) {
      const tap = Math.abs(Math.sin(k * Math.PI * 2.5)) * k
      limbs.armL.rotation.x += tap * 0.55
      limbs.armL.userData.lower.rotation.x -= tap * 0.4
      if (ud.weapon) ud.weapon.position.y -= tap * 0.03
    }
  },
  // Cambia el peso de pie con un paso corto.
  reacomodarse: {
    dur: 1.4,
    apply (k, limbs, ud) {
      limbs.legR.rotation.x += k * 0.3
      limbs.legR.userData.lower.rotation.x -= k * 0.45
      if (ud.figure) ud.figure.rotation.y -= k * 0.12
    }
  }
}
const GESTURE_KEYS = Object.keys(GESTURES)

// A qué velocidad se reubica un soldado, en unidades por segundo. Un carril
// mide 2,4 y una fila 3,2: a este paso un traslado a la casilla de al lado sale
// por menos de un segundo, y el peor caso —de esquina a esquina— por algo más de
// tres, que es lo que debe costar mover una pieza sin que deje de compensar.
const PASO = 3.2
// Cómo cruza el campo. Al principio era corriendo si viene de atrás o va lejos,
// agachado a la casilla de al lado y el tirador a gatas; Isidro (03/10): «siguen
// caminando como si se les doblaran las piernas, corren y caminan poco natural,
// y el francotirador se mueve arrastrándose en vez de levantarse». Medido: el
// ciclo de andar de las nueve figuras de Meshy avanza 1,34-1,55 m/s tal cual, y
// se les pedía 2,4 agachados (con la cadera bajada y los pies forzados al suelo
// encima del ciclo: las rodillas dobladas) y 5,4 corriendo (el ciclo a ×3, topado
// en ×2,6: los pies patinaban). Ahora, de pie siempre: ANDAR a la de al lado a
// 1,9 (el ciclo a ×1,3, un paso vivo) y CORRER lejos a 3,4, con zancada y tronco
// de carrera (cuerpo.js) para que el ciclo vaya a ×1,9 sin patinar. El trote es
// el del asalto final.
const VELOCIDAD_PASO = { correr: 1.06, trote: 0.94, andar: 0.6, agachado: 0.75, gatear: 0.42 }

// --- el paso de las figuras de piezas ---------------------------------------
// Aquí estaba lo de "las piernas se deforman al caminar", y no era la geometría
// —las piezas son rígidas— sino aritmética que no cuadraba:
//
//   el cuerpo avanzaba 1,22 por paso, y la pierna, con la cadera a 0,88 y un
//   alcance de 0,95, no llega más que a ±0,35 por delante y por detrás.
//
// El pie no podía seguir al cuerpo de ninguna manera, así que arrastraba: medido
// en marcha, ningún pie se apoyaba nunca, se hundían 9 cm bajo el suelo y
// flotaban 21 cm por encima. Eso es lo que se ve como piernas rotas.
//
// La salida no es alargar la pierna sino dejar de pedirle que toque el suelo
// todo el rato: una persona que corre pasa parte del ciclo con los dos pies en
// el aire, y es ese vuelo el que da la zancada larga. `APOYO` es la parte del
// ciclo que cada pie pasa pisando; por debajo de 0,5 hay vuelo.
const APOYO = { correr: 0.34, trote: 0.36, andar: 0.58, agachado: 0.56, gatear: 0.62 }
// Lo que el pie recorre hacia atrás mientras pisa. Lo manda la pierna, no el
// gusto: más de esto y el tramo se queda corto y habría que estirarlo.
const RECORRIDO_PIE = { correr: 0.62, trote: 0.58, andar: 0.5, agachado: 0.4, gatear: 0.26 }
// Cuánto levanta la bota al volver hacia delante.
const ALTURA_PIE = { correr: 0.17, trote: 0.14, andar: 0.1, agachado: 0.07, gatear: 0.05 }

const _cajaPierna = new THREE.Box3()
const _inversa = new THREE.Matrix4()

// El largo real de los tramos de una pierna, medido una vez y guardado: muslo
// (cadera→rodilla), pierna (rodilla→tobillo) y lo que baja la suela por debajo
// del tobillo con el pie plano.
function largosDe (mando) {
  if (mando.userData.largos) return mando.userData.largos
  const abajo = mando.userData.lower
  const pie = mando.userData.pie
  let suela = 0
  if (pie) {
    // En el espacio del propio pie, para que no se cuelen ni el giro de la
    // figura ni el del soldado: una caja del mundo devuelta a local sale
    // hinchada, y ahí se iba media medida.
    pie.updateMatrixWorld(true)
    _inversa.copy(pie.matrixWorld).invert()
    pie.traverse(o => {
      if (!o.isMesh) return
      o.geometry.computeBoundingBox()
      _cajaPierna.copy(o.geometry.boundingBox).applyMatrix4(_inversa.clone().multiply(o.matrixWorld))
      suela = Math.max(suela, -_cajaPierna.min.y)
    })
  }
  mando.userData.largos = {
    muslo: -abajo.position.y,
    pierna: pie ? -pie.position.y : -abajo.position.y,
    suela
  }
  return mando.userData.largos
}

// Cinemática inversa de dos tramos: deja la SUELA a `z` por delante de la cadera
// (negativo es hacia delante, que es donde mira la figura) y `caida` por debajo,
// y deja el pie plano descontándole todo lo que han girado muslo y rodilla.
// Los signos están medidos sobre la figura, no deducidos: el giro positivo del
// muslo lleva el pie hacia -Z, y el negativo de la rodilla manda la pantorrilla
// hacia atrás, que es el único lado por el que una rodilla dobla.
function ponerPie (mando, z, caida, nivelar) {
  const { muslo, pierna, suela } = largosDe(mando)
  // Se apunta al TOBILLO: el pie va plano, así que la suela cae siempre la
  // misma distancia por debajo de él.
  const alTobillo = caida - suela
  // Nunca del todo estirada: con la pierna recta la fórmula se queda sin
  // solución y la rodilla pega un tirón al cruzar el punto.
  const d = Math.min(Math.hypot(z, alTobillo), muslo + pierna - 0.008)
  const beta = Math.atan2(-z, Math.max(alTobillo, 1e-4))
  const cadera = Math.acos(Math.min(1, Math.max(-1, (d * d + muslo * muslo - pierna * pierna) / (2 * d * muslo))))
  const rodilla = Math.acos(Math.min(1, Math.max(-1, (muslo * muslo + pierna * pierna - d * d) / (2 * muslo * pierna))))
  const giroMuslo = beta + cadera
  const giroRodilla = -(Math.PI - rodilla)
  mando.rotation.x = giroMuslo
  mando.userData.lower.rotation.x = giroRodilla
  // El pie deshace todo lo que han girado sus padres, así que queda horizontal
  // pase lo que pase por encima.
  if (mando.userData.pie) mando.userData.pie.rotation.x = -(giroMuslo + giroRodilla + nivelar)
}

// Dónde va un pie en un momento del ciclo. Mientras pisa retrocede EXACTAMENTE
// lo que avanza el cuerpo, así que se queda clavado en el suelo y no arrastra;
// el resto del ciclo vuelve hacia delante levantando la bota.
function pisada (fase, apoyo, recorrido, altura) {
  const w = (fase % 1 + 1) % 1
  if (w < apoyo) return { z: -recorrido / 2 + (w / apoyo) * recorrido, alto: 0 }
  const v = (w - apoyo) / (1 - apoyo)
  return { z: recorrido / 2 - v * recorrido, alto: Math.sin(v * Math.PI) * altura }
}

// --- no atravesarse al andar ---------------------------------------------------
// Isidro (03/10): «que los soldados no se traspasen entre ellos, que se muevan
// pero se pasen por el lado y luego se coloquen en sus casillas». Quien anda
// mira a los demás (`vecinos`, que pone main.js con la lista de la partida): si
// tiene a alguien DELANTE en su camino, se abre por su derecha lo justo para
// rodearlo, y si aun así se arrima demasiado, el empujón lo separa. Los quietos
// no se apartan: son ellos los que están en su casilla. La regla de la derecha
// es la de siempre entre peatones: dos que se cruzan se abren hacia lados
// opuestos y no se bloquean.
let vecinos = () => []
export function ponerVecinos (fn) { vecinos = fn }

// Y a los alienz (10/10). Isidro: «cuando saco a un soldado, si el enemigo está
// dentro de su espacio para salir chocan de forma extraña y el alienz retrocede;
// deberían luchar justo donde se encuentran». Pasaba porque el soldado, andando
// a su casilla, no veía a nadie: seguía de frente, y el alien, que lo tomaba por
// su barrera, iba quedando clavado «a distancia de mordisco» de alguien que no
// paraba de avanzar, o sea, empujado hacia atrás. Ahora quien va de camino y se
// topa con un alien se PLANTA ahí (`trabado`): deja de andar, levanta el arma y
// pelea donde está; cuando el alien cae, sigue a su casilla.
let enemigos = () => []
export function ponerEnemigos (fn) { enemigos = fn }
function alienEncima (yo) {
  for (const b of enemigos()) {
    if (b.dead || b.intocable) continue
    const p = b.mesh.position
    if (Math.abs(p.x - yo.px) > 1.15) continue
    // Delante (hacia -z) y a distancia de mordisco, o ya encima.
    const hueco = yo.pz - p.z
    if (hueco > -0.6 && hueco < 1.45 + (b.spec.scale ?? 1) * 0.35) return true
  }
  return false
}
const RADIO_CUERPO = 0.95                // de centro a centro, lo mínimo entre dos
// La rejilla de por dónde se anda en el sitio (`world.pisable`), para el asalto.
let sueloDe = () => null
export function ponerSuelo (fn) { sueloDe = fn }
const MIRA_DELANTE = 2.2                 // hasta dónde mira si hay alguien en el camino
const _rumboEsquiva = { x: 0, z: 0 }
function rumboConEsquiva (yo, dx, dz, falta) {
  let ux = dx / falta
  let uz = dz / falta
  let lado = 0
  let empujeX = 0
  let empujeZ = 0
  for (const o of vecinos()) {
    if (o === yo || o.dead) continue
    const ox = o.px - yo.px
    const oz = o.pz - yo.pz
    const d = Math.hypot(ox, oz)
    if (d < 1e-4 || d > MIRA_DELANTE + RADIO_CUERPO) continue
    // Si el otro está justo en mi destino, ya me pararé antes: no se esquiva.
    if (Math.hypot(o.px - yo.destX, o.pz - yo.destZ) < 0.3) continue
    const delante = ox * ux + oz * uz                         // a lo largo de mi camino
    const costado = ox * -uz + oz * ux                        // positivo: a mi izquierda
    if (delante > 0 && delante < Math.min(MIRA_DELANTE, falta) && Math.abs(costado) < RADIO_CUERPO) {
      // Delante y en mi carril: me abro hacia el lado contrario a donde está
      // (si lo tengo a la izquierda, a la derecha), y si está justo enfrente, a
      // la derecha. Más fuerte cuanto más cerca. `lado` positivo es derecha.
      const fuerza = (1 - delante / MIRA_DELANTE) * (1 - Math.abs(costado) / RADIO_CUERPO)
      lado += (costado < -0.05 ? -1 : 1) * (0.6 + fuerza * 1.6)
    }
    if (d < RADIO_CUERPO) {
      const k = (RADIO_CUERPO - d) / RADIO_CUERPO * 2.5
      empujeX -= ox / d * k
      empujeZ -= oz / d * k
    }
  }
  // La derecha de mi rumbo es (-uz, ux) girada: (uz, -ux).
  let rx = ux + uz * lado + empujeX
  let rz = uz - ux * lado + empujeZ
  const l = Math.hypot(rx, rz) || 1
  _rumboEsquiva.x = rx / l
  _rumboEsquiva.z = rz / l
  return _rumboEsquiva
}

export async function createSoldier (key, spec, lane, row) {
  // En la partida, la versión ligera del cuerpo (ver `cuerpoLigero` en assets.js).
  const mesh = spec.fija ? await buildDefensaMesh(key, spec) : await buildSoldierMesh(key, spec, { ligero: true })
  mesh.position.set(laneX(lane), 0, rowZ(row))

  // Figuras con esqueleto: el ciclo de andar viene dentro del archivo y lo
  // reproduce un mezclador. Las procedurales no tienen ninguno y siguen
  // animándose pieza a pieza, como siempre.
  //
  // El paso se reproduce SIEMPRE, pero con peso: a cero cuando el soldado está
  // plantado en su casilla y a uno cuando cruza el descampado. Encenderlo y
  // apagarlo daba un tirón en la pierna cada vez que se le mandaba mover,
  // porque la animación arrancaba de su primer fotograma en vez de seguir
  // donde estaba.
  // Los huesos que el bucle mueve a través de sus mandos. Se recogen una vez:
  // buscarlos cada fotograma sería recorrer el esqueleto entero cuarenta veces
  // por segundo.
  const mandos = []
  if (mesh.userData.animado && !mesh.userData.cuerpo) {
    const ud = mesh.userData
    for (const m of [...Object.values(ud.limbs), ud.head, ud.weapon]) {
      if (m?.userData.hueso) mandos.push(m)
      if (m?.userData.lower?.userData.hueso) mandos.push(m.userData.lower)
    }
  }

  // Las mejoras de la tienda, leídas UNA vez al crear la figura. Se multiplican
  // en cada disparo, y leer la cartera del almacén cuarenta veces por segundo
  // sería absurdo: lo que se compra entre partidas no cambia a mitad de una.
  const mejoraDano = factorMejora(key, 'dano')
  const mejoraCadencia = factorMejora(key, 'cadencia')
  // La vida solo se mejora en las defensas; en un soldado vale siempre 1.
  const mejoraVida = factorMejora(key, 'vida')
  // Y lo que se le ve puesto: casco, hombreras y bocacha según lo mejorado.
  // Las de la caja alienígena van de paisano (`sinGalones`): el petate y las
  // hombreras de veterano les taparían la espalda, que es lo que se les ve.
  if (!spec.fija && !spec.sinGalones) vestirMejoras(mesh, nivelMejora(key, 'dano') + nivelMejora(key, 'cadencia'))

  const bar = createHealthBar(1.4, spec.fija ? 1.6 : 2.45)
  mesh.add(bar.group)

  return {
    id: nextId++,
    kind: 'soldier',
    key,
    spec,
    lane,
    row,
    mesh,
    bar,
    hp: Math.round(spec.hp * mejoraVida),
    maxHp: Math.round(spec.hp * mejoraVida),
    level: 1,
    cooldown: Math.random() * 0.4,
    dead: false,
    recoil: 0,
    flashTime: 0,
    idle: Math.random() * 12,
    phase: Math.random() * Math.PI * 2,
    sizeBoost: 1,
    aim: 0,                            // 0 relajado, 1 encarado — se interpola
    hasTarget: false,
    targetPos: null,                   // hacia dónde mira; lo pone el bucle
    aimYaw: 0,                         // giro actual, se persigue al deseado
    shotsLeft: spec.magazine ?? 8,
    reloading: 0,                      // segundos que quedan de recarga
    scanTarget: 0,
    scanHold: 0,
    // Su manera de estar (personalidad.js) y lo que hace al hablar: cuánto le
    // queda y a dónde se vuelve ({x, z}, puede moverse: la rata, el otro).
    manera: maneraDe(key),
    ladeo: 0,
    hablaT: 0,
    atiende: null,
    // Barbilla, ladeo y tronco de este fotograma: los suyos de siempre, más las
    // cabezadas de quien habla (y mira al suelo si lo que atiende está ahí abajo).
    gestoPropio () {
      const m = this.manera
      const [hz, cuanto] = m.compas ?? [0, 0]
      const habla = Math.min(1, this.hablaT * 3)
      const suelo = this.atiende && this.atiende.y === undefined ? 0.3 : 0
      return {
        cabecea: m.cabeza + suelo + Math.sin(this.idle * hz * Math.PI * 2) * cuanto + habla * (Math.sin(this.idle * 8.3) * 0.07 + Math.sin(this.idle * 5.1) * 0.05),
        ladea: this.ladeo + habla * Math.sin(this.idle * 3.7) * 0.07,
        tronco: m.tronco + Math.sin(this.idle * hz * Math.PI * 2) * cuanto * 0.25 + habla * Math.sin(this.idle * 4.3) * 0.03
      }
    },
    hablar (dura, mira) { this.hablaT = dura; this.atiende = mira },
    // Gestos sueltos: lo que de verdad quita el aire de autómata no es que se
    // mueva, es que haga cosas distintas cada rato y sin ritmo fijo.
    gesture: null,
    gestureT: 0,
    gestureCd: 2 + Math.random() * 7,
    flinch: 0,                         // encogimiento al recibir un mordisco
    flinchLado: 0,
    golpea: null,                      // el culatazo o la patada en curso (`lucha` en main.js)
    spawnT: 1,                         // aterriza al colocarlo, no aparece de golpe

    // Ancla real de la figura en el suelo. Casi siempre es la casilla, pero
    // durante un traslado va por el camino, así que TODO lo que antes leía
    // laneX(lane)/rowZ(row) lee ahora esto: si no, el soldado andaba visualmente
    // pero disparaba y era mordido desde su casilla de destino.
    px: laneX(lane),
    pz: rowZ(row),
    andando: false,
    // Entrar en el tablero y recolocarse son el mismo andar, pero no el mismo
    // paso: quien llega de la retaguardia viene al trote, y quien ya está en el
    // frente se mueve andando. Sin esto, comprar un mortero para la última fila
    // costaba cinco segundos de figura cruzando el asfalto sin disparar.
    entrando: false,
    modoPaso: 'correr',
    marcha: 0,
    // En el asalto final todos van de pie, también el tirador.
    enAsalto: false,
    destX: laneX(lane),
    destZ: rowZ(row),
    // Cada uno con su zancada: fase de salida y ritmo propios. Todos al mismo
    // compás y desde el mismo pie se leían como copias moviéndose a la vez.
    pasoFase: Math.random() * Math.PI * 2,
    ritmo: 0.9 + Math.random() * 0.2,
    // Segundos que tarda en arrancar cuando se le manda andar (el asalto).
    espera: 0,

    // Asentamiento del fusilero: cuánta cadencia extra lleva acumulada y sobre
    // quién. Lo gestiona el bucle de combate, que es el que sabe a quién apunta.
    asiento: 0,
    mismoObjetivo: null,

    // Calor del cañón. Sube con cada disparo y baja solo. Los incrementos están
    // puestos para que solo el fuego SOSTENIDO llegue a verse: un fusilero a
    // tres disparos por segundo apenas pasa de tibio, mientras que el
    // ametrallador a once se pone al rojo en unos segundos, que es justo la
    // diferencia entre las dos armas y ahora se ve sin leer ninguna ficha.
    calor: 0,

    // Andando no dispara, salvo que se haya topado con un alien por el camino.
    trabado: false,
    get canShoot () { return (!spec.fija || !!spec.dispara) && (!this.andando || this.trabado) },
    // Cada mejora sube daño y cadencia: pagar por uno bueno compite de verdad
    // con pagar por uno más.
    get damage () { return spec.damage * (1 + 0.55 * (this.level - 1)) * mejoraDano },
    // `animo` lo pone el Capitán desde fuera: su presencia en el carril acelera
    // a los de al lado. Se guarda como número y no como bandera para que dos
    // capitanes no se multipliquen entre sí sin control.
    animo: 1,
    // Lo que devuelven la alambrada (por mordisco) y la carga (al reventar),
    // con su mejora de daño de la tienda.
    get espinas () { return (spec.thorns ?? 0) * mejoraDano },
    get reventon () { return (spec.revienta?.daño ?? 0) * mejoraDano },
    get fireRate () { return spec.fireRate * (1 + 0.18 * (this.level - 1)) * mejoraCadencia * this.animo },

    // Reubicar ya no es teletransportar: el soldado se va andando. La casilla se
    // le asigna en el acto —para que nadie más la ocupe mientras cruza— pero su
    // posición real tarda lo que tarde en llegar.
    moveTo (newLane, newRow, entrando = false) {
      const celdas = Math.abs(newLane - this.lane) + Math.abs(newRow - this.row)
      this.modoPaso = entrando || celdas > 1 ? 'correr' : 'andar'
      // El tirador está de rodilla o tumbado: primero se levanta (medio segundo
      // en el sitio) y luego anda como los demás; al llegar vuelve a su postura.
      if ((this.spec.arma ?? this.key) === 'sniper' && !entrando && !this.andando) this.espera = Math.max(this.espera, 0.55)
      this.lane = newLane
      this.row = newRow
      this.destX = laneX(newLane)
      this.destZ = rowZ(newRow)
      this.ruta = null
      if (!this.andando) this.marcha = 0
      this.andando = true
      this.entrando = entrando
      this.gesture = null
      this.asiento = 0
      this.mismoObjetivo = null
      this.golpea = null
    },

    upgrade () {
      if (this.level >= NIVEL_MAXIMO) return
      this.level++
      // 24/11: ya no deja la vida llena. Mejorar unos sacos a punto de caer los
      // dejaba nuevos, y salía más a cuenta que comprar otros. Ahora suma solo
      // la vida que gana el nivel.
      const antes = this.maxHp
      this.maxHp = Math.round(this.spec.hp * mejoraVida * (1 + 0.35 * (this.level - 1)))
      this.hp = Math.min(this.maxHp, this.hp + (this.maxHp - antes))
      // La escala real la aplica update() cada fotograma junto con la respiración.
      this.sizeBoost = 1 + 0.06 * (this.level - 1)
      this.bar.set(this.hp / this.maxHp)
    },

    // `lado`: de qué costado le viene (positivo, su derecha).
    hurt (amount, lado = 0) {
      this.flinchLado = Math.max(-1, Math.min(1, lado))
      this.hp -= amount
      this.bar.set(this.hp / this.maxHp)
      // El respingo va con lo que pega: un zarpazo de Portador lo encoge, el puño
      // del Coloso lo echa un palmo atrás.
      this.flinch = Math.min(1.5, 0.75 + amount / 60)
      this.gesture = null     // un mordisco corta cualquier gesto a medias
      if (this.hp <= 0) this.dead = true
    },

    update (dt, camera) {
      this.bar.face(camera, dt)
      this.idle += dt

      // Los mandos se ponen a cero al empezar el fotograma. El bucle escribe
      // sumando sobre lo que haya —`rotation.x += ...` en media docena de
      // sitios—, así que sin limpiar se acumularía hasta darle la vuelta al
      // brazo en tres segundos.
      for (const m of mandos) m.rotation.set(0, 0, 0)

      const ud = this.mesh.userData
      const limbs = ud.limbs
      const rest = ud.rest

      // --- traslado ---------------------------------------------------------
      // Avanza en línea recta hacia la casilla nueva. Mientras anda no apunta a
      // nadie: bajar el arma para cruzar el descampado es parte del precio de
      // mover una pieza en mitad de una oleada.
      let rumbo = null
      this.trabado = this.andando && this.espera <= 0 && !this.enAsalto && alienEncima(this)
      if (this.trabado) {
        // Se queda donde está y pelea: ni avanza ni baja el arma.
      } else if (this.andando && this.espera > 0) {
        this.espera -= dt
        this.hasTarget = false
        this.targetPos = null
      } else if (this.andando) {
        const dx = this.destX - this.px
        const dz = this.destZ - this.pz
        const falta = Math.hypot(dx, dz)
        // Primero se gira y luego anda: arrancaba en el acto y los primeros pasos iban
        // de lado o de espaldas. `marcha` (0-1) es lo encarado que va ya; un giro
        // grande lo para, uno pequeño solo lo frena.
        const quiere = Math.atan2(-dx, -dz)
        const torcido = Math.cos(quiere - this.aimYaw)
        const gira = Math.max(0, Math.min(1, (torcido - 0.3) / 0.55))
        this.marcha += (gira - this.marcha) * Math.min(1, dt * (gira < this.marcha ? 16 : 9))
        const vel = PASO * (VELOCIDAD_PASO[this.modoPaso] ?? (this.entrando ? 2 : 1)) * this.ritmo * this.marcha *
          // Y los últimos pasos, frenando: no se clava en seco.
          (this.ruta?.length ? 1 : Math.max(0.4, Math.min(1, falta / 0.6)))
        const avance = vel * dt
        rumbo = quiere
        if ((falta <= avance || falta < 1e-4) && this.ruta?.length) {
          // Un punto de paso del camino (el asalto los da para rodear lo que
          // estorba): se sigue hacia el siguiente sin pararse.
          this.px = this.destX
          this.pz = this.destZ
          const sig = this.ruta.shift()
          this.destX = sig.x
          this.destZ = sig.z
        } else if (falta <= avance || falta < 1e-4) {
          this.px = this.destX
          this.pz = this.destZ
          this.andando = false
          this.entrando = false
          this.marcha = 0
          rumbo = null
        } else {
          // Cerca del final ya no se esquiva: es su casilla y nadie la ocupa.
          let r = falta > 0.6 || this.ruta?.length ? rumboConEsquiva(this, dx, dz, falta) : { x: dx / falta, z: dz / falta }
          // Siguiendo un camino (el asalto), esquivar a un compañero no puede
          // meterle en el agua ni contra un banco: si el paso de lado cae en lo
          // que no se pisa, sigue recto por su camino, que sí se pisa.
          // Y si ni así (el empujón ya le apartó de la línea), se desliza por el
          // borde: solo el avance a lo ancho o solo a lo largo, el que se pise.
          const G = this.ruta ? sueloDe() : null
          if (G && !sePisa(G, this.px + r.x * avance, this.pz + r.z * avance, 1)) {
            r = { x: dx / falta, z: dz / falta }
            if (!sePisa(G, this.px + r.x * avance, this.pz + r.z * avance, 1)) {
              if (sePisa(G, this.px, this.pz + r.z * avance, 1)) r = { x: 0, z: Math.sign(r.z) }
              else if (sePisa(G, this.px + r.x * avance, this.pz, 1)) r = { x: Math.sign(r.x), z: 0 }
            }
          }
          this.px += r.x * avance
          this.pz += r.z * avance
          // El ciclo sale de la zancada, no al revés. Un ciclo entero avanza
          // `recorrido / apoyo`: el pie solo cubre su parte pisando y el vuelo
          // cubre el resto. Así la zancada casa con la velocidad sola, a
          // cualquier paso, y el pie nunca tiene que arrastrarse para llegar.
          const apoyo = APOYO[this.modoPaso] ?? 0.4
          const recorrido = RECORRIDO_PIE[this.modoPaso] ?? 0.58
          this.pasoFase += dt * vel * 2 * Math.PI * apoyo / recorrido
          rumbo = Math.atan2(-r.x, -r.z)                // mira hacia donde va, también al esquivar
        }
        this.hasTarget = false
        this.targetPos = null
      }

      // Recarga: se para de disparar y se hace el gesto completo.
      if (this.reloading > 0) this.reloading = Math.max(0, this.reloading - dt)

      // Encararse cuesta un momento, y bajar el arma otro: `aim` viaja entre las
      // dos posturas en vez de saltar. Es lo que hace que se vea reaccionar.
      const want = this.hasTarget ? 1 : 0
      this.aim += Math.max(-dt * 2.6, Math.min(dt * 4.5, want - this.aim))

      if (limbs && rest) {
        // Nada late al mismo compás: la respiración, el balanceo del peso y el
        // cabeceo van a frecuencias distintas y desfasadas. Si todo comparte
        // ritmo, el conjunto se lee como un mecanismo.
        const t = this.idle
        const a = this.aim
        const relax = 1 - a
        // Relajado respira hondo y se mueve más; encarado se queda firme.
        const breath = Math.sin(t * (1.1 + a * 0.5) + this.phase) * (0.6 + relax * 0.8)
        this.hablaT = Math.max(0, this.hablaT - dt)
        if (this.hablaT <= 0) this.atiende = null
        const shift = Math.sin(t * 0.62 + this.phase * 1.7)
        const drift = Math.sin(t * 0.41 + this.phase * 0.6)

        // Vigilancia: la cabeza no barre en seno, va a saltos y se queda mirando
        // un rato. El movimiento continuo es justo lo que delata a una máquina.
        this.scanHold -= dt
        if (this.scanHold <= 0) {
          const [min, max] = this.manera.mira
          this.scanHold = min + Math.random() * (max - min)
          this.scanTarget = (Math.random() - 0.5) * (relax > 0.5 ? 1.1 : 0.35) * this.manera.barre
          this.ladeo = (Math.random() - 0.5) * 2 * this.manera.ladea
        }

        const k = this.sizeBoost
        // Escala SIEMPRE uniforme. Aquí estaba el "se derriten": la respiración
        // estiraba la figura más en alto que en ancho, y una escala desigual
        // sobre huesos girados cizalla la malla —al girarse, al disparar, al
        // andar—. En las de Meshy la respiración ya la hace la columna.
        const respiro = ud.cuerpo ? 1 : 1 + breath * 0.02
        this.mesh.scale.setScalar(k * (ud.build ?? 1) * respiro)
        // El peso se desplaza de verdad: el cuerpo se va de lado, no solo se inclina.
        // Con esqueleto se va la CADERA y los pies se quedan (`peso`, en cuerpo.js):
        // moviendo la figura entera patinaba hasta quince centímetros a cada lado
        // (Isidro, 01/01/2027: «es como si se los llevara el viento para un lado»).
        const peso = shift * (0.018 + relax * 0.022 * this.manera.peso)
        this.peso = peso
        this.mesh.position.x = this.px
        this.mesh.rotation.z = ud.cuerpo ? 0 : peso * 0.6

        // Encarar al objetivo. Antes el soldado miraba siempre al frente y la
        // trazadora salía igual hacia el lado correcto: se veía disparar de
        // costado, o por la espalda, sin girarse.
        //
        // Con rotación cero la figura mira hacia -Z, así que el giro que lleva
        // ese eje hasta el objetivo es atan2(-dx, -dz).
        if (rumbo !== null) {
          this.wantYaw = rumbo                  // andando se mira hacia donde se va
        } else if (this.targetPos) {
          const dx = this.targetPos.x - this.mesh.position.x
          const dz = this.targetPos.z - this.pz
          this.wantYaw = Math.atan2(-dx, -dz)
        } else {
          // En reposo mira al frente. La Guerra civil pone `yawReposo` a media
          // vuelta en el bando de arriba, que tiene el frente hacia +Z.
          this.wantYaw = this.yawReposo ?? 0
          // Se vuelve hacia quien le habla o hacia lo que ha visto.
          if (this.atiende) this.wantYaw = Math.atan2(-(this.atiende.x - this.mesh.position.x), -(this.atiende.z - this.pz))
        }
        // Giro por el camino corto: sin normalizar la diferencia, pasar de +179°
        // a -179° daría una vuelta entera al soldado.
        let d = this.wantYaw - this.aimYaw
        while (d > Math.PI) d -= Math.PI * 2
        while (d < -Math.PI) d += Math.PI * 2
        // Con tope: media vuelta cuesta medio segundo, no un parpadeo.
        this.aimYaw += Math.max(-7.5 * dt, Math.min(7.5 * dt, d * Math.min(1, dt * (rumbo !== null ? 11 : 7))))
        this.mesh.rotation.y = this.aimYaw + drift * 0.09 * (0.3 + relax)

        // Encarado: arma arriba y brazos cerrados. Relajado: arma colgando y
        // brazos caídos. Todo el tramo intermedio se interpola.
        const drop = relax * 0.62
        limbs.armL.rotation.x = rest.arm.armL - drop + breath * 0.06
        limbs.armR.rotation.x = rest.arm.armR - drop * 0.85 + breath * 0.05
        limbs.armL.userData.lower.rotation.x = rest.armBend.armL - relax * 0.55 - breath * 0.07
        limbs.armR.userData.lower.rotation.x = rest.armBend.armR - relax * 0.7 - breath * 0.06

        // El peso pasa de una pierna a otra: las rodillas se turnan, y en reposo
        // el balanceo es mucho más amplio.
        const knee = 0.12 + relax * 0.2
        limbs.legL.userData.lower.rotation.x = rest.legBend.legL + Math.max(0, shift) * knee
        limbs.legR.userData.lower.rotation.x = rest.legBend.legR + Math.max(0, -shift) * knee
        limbs.legL.rotation.x = rest.leg.legL + shift * 0.05
        limbs.legR.rotation.x = rest.leg.legR - shift * 0.05
        // Quieto también pisa plano: con la pierna en descanso la bota quedaba
        // ladeada 0,5 y se metía 7 cm en el suelo. El pie deshace lo que han
        // girado muslo y rodilla, igual que andando.
        for (const n of ['legL', 'legR']) {
          const pie = limbs[n].userData.pie
          if (pie) pie.rotation.x = -(limbs[n].rotation.x + limbs[n].userData.lower.rotation.x)
        }

        if (ud.figure) ud.figure.rotation.y = ud.stance * (0.35 + a * 0.65)

        if (ud.head) {
          ud.head.rotation.y += (ud.headYaw + this.scanTarget - ud.head.rotation.y) * Math.min(1, dt * 4)
          ud.head.rotation.x = breath * 0.06 + relax * 0.05
          ud.head.position.y = rest.headY + breath * 0.012
        }
        if (ud.weapon) {
          // En reposo el arma cuelga apuntando al suelo; al encarar sube.
          ud.weapon.position.set(
            rest.weaponRest.x - relax * 0.02,
            rest.weaponRest.y + breath * 0.02 - relax * 0.28,
            rest.weaponRest.z + relax * 0.1
          )
          ud.weapon.rotation.x = 0.06 + breath * 0.03 + relax * 0.75
          ud.weapon.rotation.z = relax * 0.2
        }

        // Gesto de recarga: baja el arma, la mano de apoyo va al cargador y sube.
        if (this.reloading > 0 && ud.weapon) {
          const total = this.spec.reloadTime ?? 1.1
          const p = 1 - this.reloading / total          // 0 → 1
          const swing = Math.sin(p * Math.PI)           // sube y baja
          ud.weapon.rotation.x += swing * 0.55
          ud.weapon.rotation.z += swing * 0.5
          ud.weapon.position.y -= swing * 0.16
          limbs.armL.rotation.x -= swing * 0.85
          limbs.armL.userData.lower.rotation.x += swing * 0.9
          limbs.armR.rotation.x -= swing * 0.2
          if (ud.head) ud.head.rotation.x += swing * 0.3
        }
      }

      // --- zancada del traslado ---------------------------------------------
      // Se pinta ENCIMA de la pose de reposo, no en lugar de ella: la
      // respiración y el balanceo siguen por debajo, y al llegar el andar se
      // apaga solo sin ningún salto de postura.
      if (ud.figure && !ud.cuerpo) {
        ud.figure.rotation.x = 0
        ud.figure.position.y = 0
      }
      if (rumbo !== null && limbs && rest) {
        const p = Math.sin(this.pasoFase)
        if (ud.cuerpo) {
          // Las de Meshy llevan su propio ciclo con captura de movimiento y lo
          // reparte `cuerpo.js`: aquí solo se les insinúa la zancada encima.
          const amplitud = this.entrando ? 0.72 : 0.5
          const doblez = this.entrando ? 1.5 : 1.05
          limbs.legL.rotation.x = p * amplitud
          limbs.legR.rotation.x = -p * amplitud
          limbs.legL.userData.lower.rotation.x = -0.12 - Math.max(0, Math.sin(this.pasoFase + 1.4)) * doblez
          limbs.legR.userData.lower.rotation.x = -0.12 - Math.max(0, Math.sin(this.pasoFase + 1.4 + Math.PI)) * doblez
        } else {
          // Las figuras de piezas se mueven al revés que antes: ya no se les
          // dice cuánto doblar, se les dice DÓNDE va el pie y la rodilla sale
          // de ahí. Es lo que hace que la suela se quede clavada en el suelo
          // mientras el cuerpo le pasa por encima.
          const apoyo = APOYO[this.modoPaso] ?? 0.4
          const recorrido = RECORRIDO_PIE[this.modoPaso] ?? 0.58
          const altura = ALTURA_PIE[this.modoPaso] ?? 0.14
          const u = this.pasoFase / (Math.PI * 2)
          const pieL = pisada(u, apoyo, recorrido, altura)
          const pieR = pisada(u + 0.5, apoyo, recorrido, altura)
          // Agachado va más bajo, y el cuerpo se eleva un poco cuando los dos
          // pies están en el aire: ahí no hay nada que lo sostenga.
          const agachado = this.modoPaso === 'agachado'
          const inclina = agachado ? 0.24 : this.entrando ? 0.2 : 0.08
          ud.figure.position.y = agachado ? -0.14 : 0
          ud.figure.rotation.x = inclina
          this.mesh.position.y = Math.min(pieL.alto, pieR.alto) * 0.5
          // La figura va echada hacia delante, así que el suelo, visto desde
          // ella, está en cuesta. Sin deshacer esa inclinación la zancada era
          // correcta y aun así las suelas salían 13 cm arriba y abajo: el pie
          // se planta en el mundo, no en la figura.
          const cos = Math.cos(inclina); const sen = Math.sin(inclina)
          const meshY = this.mesh.position.y; const figY = ud.figure.position.y
          const plantar = (mando, pie) => {
            const dy = (pie.alto - meshY) - (figY + mando.position.y * cos)
            ponerPie(mando, -sen * dy + cos * pie.z, -(cos * dy + sen * pie.z), inclina)
          }
          plantar(limbs.legL, pieL)
          plantar(limbs.legR, pieR)
        }
        // Los brazos van a contrafase de las piernas, con el arma recogida.
        limbs.armL.rotation.x = rest.arm.armL - 0.5 - p * 0.32
        limbs.armR.rotation.x = rest.arm.armR - 0.5 + p * 0.32
        limbs.armL.userData.lower.rotation.x = rest.armBend.armL - 0.4
        limbs.armR.userData.lower.rotation.x = rest.armBend.armR - 0.5
        // De frente al camino: la postura ladeada es para disparar.
        if (ud.figure) ud.figure.rotation.y = 0
        if (ud.head) ud.head.rotation.y = 0
        this.mesh.rotation.z = p * 0.05
      }

      // --- gestos sueltos --------------------------------------------------
      // Solo cuando no hay nada delante: si está encarado, no se pone a
      // ajustarse el casco. Cada gesto dura poco y no se repite a ritmo fijo.
      if (limbs && rest) {
        if (this.gesture) {
          this.gestureT += dt
          const g = GESTURES[this.gesture]
          const k = this.gestureT / g.dur
          if (k >= 1) {
            this.gesture = null
            this.gestureCd = 3 + Math.random() * 9
          } else {
            g.apply(Math.sin(k * Math.PI), limbs, ud, rest)
          }
        } else if (this.aim < 0.25 && this.reloading <= 0) {
          this.gestureCd -= dt
          if (this.gestureCd <= 0) {
            this.gesture = GESTURE_KEYS[Math.floor(Math.random() * GESTURE_KEYS.length)]
            this.gestureT = 0
          }
        }
      }

      // Cuánto retrocede la figura este fotograma. Se acumula aquí y se aplica
      // al final sobre SU eje, no sobre el del mundo: ahora que el soldado gira
      // para encarar, empujarlo siempre hacia +Z lo movía de lado.
      let backOff = 0

      // --- encogimiento al recibir daño -------------------------------------
      if (this.flinch > 0) {
        this.flinch = Math.max(0, this.flinch - dt * 4)
        const f = this.flinch * this.flinch
        backOff += f * 0.14
        // Las de Meshy lo acusan con el cuerpo (cuerpo.js: da un paso atrás y se le
        // tuerce el tronco); volcada entera se quedaba de puntillas.
        this.mesh.rotation.x = ud.cuerpo ? 0 : f * 0.18
        if (ud.head) ud.head.rotation.x += f * 0.3
        if (limbs) {
          limbs.armL.rotation.x -= f * 0.4
          limbs.armR.rotation.x -= f * 0.3
        }
      } else {
        this.mesh.rotation.x = 0
      }

      // Las defensas no pasan por el bloque del cuerpo, que es el que pone la
      // escala en cada fotograma, y el rebote de abajo MULTIPLICA la escala: sin
      // ponerla aquí se iban encogiendo mientras caían y se quedaban del tamaño
      // que dieran los fotogramas por segundo (0,59 en un portátil a 60; más
      // grandes en un móvil que fuera a 30).
      if (spec.fija) this.mesh.scale.setScalar(this.sizeBoost)

      // --- la torreta ---------------------------------------------------------
      // No tiene cuerpo: gira el cabezal hacia el blanco, algo más deprisa que
      // un soldado (es una máquina), y sin blanco barre despacio a un lado y a
      // otro, que es lo que dice que está encendida. La base no se mueve.
      if (ud.cabezal) {
        let quiere = Math.sin(this.idle * 0.6 + this.phase) * 0.45
        if (this.targetPos) {
          quiere = Math.atan2(-(this.targetPos.x - this.px), -(this.targetPos.z - this.pz))
        }
        let d = quiere - (this.giroCabezal ?? 0)
        while (d > Math.PI) d -= Math.PI * 2
        while (d < -Math.PI) d += Math.PI * 2
        this.giroCabezal = (this.giroCabezal ?? 0) + d * Math.min(1, dt * (this.targetPos ? 9 : 2))
        ud.cabezal.rotation.y = this.giroCabezal
        this.mesh.position.x = this.px
      }

      // --- aterrizaje al colocarlo ------------------------------------------
      if (this.spawnT > 0) {
        this.spawnT = Math.max(0, this.spawnT - dt * 2.6)
        const s = this.spawnT
        this.mesh.position.y = s * s * 2.2
        // Rebote al tocar el suelo: se aplasta y se recupera.
        // Sin aplastar en alto: el mismo motivo que la respiración. El golpe de
        // llegada se nota igual con un encogimiento uniforme y pequeño.
        this.mesh.scale.multiplyScalar(1 - Math.sin(s * Math.PI) * 0.06)
      } else if (!(this.andando && !ud.cuerpo)) {
        // Andando, la altura del cuerpo la fija la zancada: la pone el bloque
        // del paso a partir de dónde están los pies, y machacarla aquí con un
        // seno era justo lo que hundía la suela bajo el suelo.
        // Las de Meshy suben y bajan con la cadera de su propio ciclo.
        this.mesh.position.y = 0
      }

      if (this.recoil > 0) {
        this.recoil = Math.max(0, this.recoil - dt * 9)
        const r = this.recoil
        // Curva del culatazo: golpe seco hacia atrás y arriba, y vuelta lenta.
        const kick = r * r
        backOff += kick * 0.1
        if (limbs && rest) {
          limbs.armL.rotation.x -= kick * 0.22
          limbs.armR.rotation.x -= kick * 0.26
          limbs.armR.userData.lower.rotation.x -= kick * 0.18
          if (ud.head) ud.head.rotation.x -= kick * 0.16
          if (ud.weapon) {
            // El cañón trepa: el arma retrocede y levanta la boca.
            ud.weapon.position.z += kick * 0.09
            ud.weapon.position.y += kick * 0.02
            ud.weapon.rotation.x += kick * 0.26
          }
        }
      }

      // Retroceso a lo largo de su propia mirada.
      // Con esqueleto lo encaja el cuerpo y los pies se quedan plantados.
      this.mesh.position.x += ud.cuerpo ? 0 : Math.sin(this.aimYaw) * backOff
      this.mesh.position.z = this.pz + (ud.cuerpo ? 0 : Math.cos(this.aimYaw) * backOff)

      // El acero se enfría solo, y despacio: si bajara rápido el cañón
      // parpadearía entre disparo y disparo en vez de mantener el rojo.
      if (this.calor > 0) {
        this.calor = Math.max(0, this.calor - dt * 0.3)
        const canon = ud.canon
        if (canon) {
          // Del negro al naranja pasando por el rojo oscuro, como el acero de
          // verdad: primero rojo apagado, y solo al final asoma el amarillo.
          const k = this.calor
          canon.material.emissive.setRGB(k * 0.95, k * k * 0.35, k * k * k * 0.08)
          canon.material.emissiveIntensity = k * 2.2
        }
      }

      const flash = this.mesh.userData.flash
      if (flash) {
        this.flashTime = Math.max(0, this.flashTime - dt)
        flash.visible = this.flashTime > 0
        if (flash.visible) flash.scale.set(1 + Math.random() * 0.5, 1 + Math.random() * 0.5, 1.8)
      }

      // Figuras de Meshy: el cuerpo entero se anima en `cuerpo.js`, con la figura
      // ya colocada y girada. Los mandos de arriba siguen escribiéndose, pero en
      // estas figuras no llegan a ningún hueso.
      if (ud.cuerpo) {
        this.mesh.updateMatrixWorld(true)
        ud.cuerpo.actualizar(dt, {
          // Mientras espera para arrancar no anda en el sitio: solo se pone de pie
          // (`forzarPie`), que es lo que le da tiempo al tirador a levantarse.
          andando: this.andando && this.espera <= 0 && !this.trabado && this.marcha > 0.12,
          velocidad: this.andando && this.espera <= 0 && !this.trabado ? PASO * (VELOCIDAD_PASO[this.modoPaso] ?? 1) * this.ritmo * this.marcha : 0,
          peso: this.peso,
          atras: backOff,
          yaw: this.mesh.rotation.y,
          modo: this.modoPaso,
          // Con uno encima, el Tirador se levanta: tumbado no se pelea.
          forzarPie: this.enAsalto || this.andando || !!this.golpea ||
            (!!this.targetPos && Math.hypot(this.targetPos.x - this.px, this.targetPos.z - this.pz) < 2.6),
          golpe: this.golpea ? { tipo: this.golpea.tipo, avance: this.golpea.avance, k: Math.min(1, this.golpea.t / 0.62) } : null,
          encogidoLado: this.flinchLado,
          apuntar: this.aim,
          objetivo: this.targetPos,
          retroceso: this.recoil,
          recarga: this.reloading > 0 ? 1 - this.reloading / (this.spec.reloadTime ?? 1.1) : 0,
          encogido: this.flinch,
          mirar: this.atiende ? 0 : this.scanTarget,
          ...this.gestoPropio(),
          t: this.idle
        })
      }

      // Figuras de piezas: las manos al arma, sobre todo lo escrito arriba.
      if (ud.manos) {
        this.mesh.updateMatrixWorld(true)
        const total = this.spec.reloadTime ?? 1.1
        ud.manos.actualizar(this.reloading > 0 ? Math.sin((1 - this.reloading / total) * Math.PI) : 0)
      }

      // Y ahora, al hueso. Lo último del fotograma, cuando ya está escrito todo:
      // el encare, el paso, el retroceso del disparo y el gesto que toque.
      //
      // Se compone POR LA DERECHA —reposo × desvío— y no al revés. El desvío
      // está en el sistema del propio hueso: doblar el codo es girar sobre el
      // eje X DEL BRAZO, no sobre el X del mundo. Multiplicando al otro lado,
      // el codo se doblaría hacia donde mire el personaje y los brazos salían
      // disparados en cuanto el soldado giraba a encarar un carril de al lado.
      for (const m of mandos) {
        const h = m.userData.hueso
        const k = m.userData.ganancia ?? 1
        _euler.set(m.rotation.x * k, m.rotation.y * k, m.rotation.z * k)
        h.quaternion.copy(m.userData.reposo).multiply(_giro.setFromEuler(_euler))
      }
    },

    get busy () { return this.reloading > 0 },

    // Cuánto sube el cañón por disparo. Inverso a la cadencia: lo que quema el
    // acero es el ritmo, no el disparo suelto.
    get subidaDeCalor () {
      const c = this.spec.fireRate
      return c >= 8 ? 0.055 : c >= 5 ? 0.075 : 0.1
    },

    onFire () {
      // La ametralladora vibra en vez de dar culatazos sueltos; el arco no da
      // culatazo ninguno.
      if (!this.spec.silent) this.calor = Math.min(1, this.calor + this.subidaDeCalor)
      this.recoil = this.spec.shake ? 0.45 : this.spec.projectile === 'arrow' ? 0.3 : 1
      this.flashTime = this.spec.silent ? 0 : 0.05
      if (--this.shotsLeft <= 0) {
        this.shotsLeft = this.spec.magazine ?? 8
        this.reloading = this.spec.reloadTime ?? 1.1
      }
    }
  }
}

// Hasta el nivel 5: el precio crece ×1,8 por nivel, pero sin tope un soldado
// acababa en el nivel 9 con cinco veces el daño y el tablero se resolvía solo.
export const NIVEL_MAXIMO = 5
export function upgradeCost (soldier) {
  return Math.round(soldier.spec.cost * 0.75 * Math.pow(1.8, soldier.level - 1))
}

// La boca del cañón se lee del propio fogonazo, que cuelga del arma: así sigue
// siendo correcta aunque el arma se mueva con el retroceso o cambie de modelo.
// Por dónde salta la vaina. Antes los casquillos salían por la boca del cañón,
// que es por donde sale la bala: el arma escupía latón por delante en vez de
// tirarlo al suelo por el costado.
export function ejectorWorld (soldier, out = new THREE.Vector3()) {
  const node = soldier.mesh.userData.puerto
  if (!node) return muzzleWorld(soldier, out)
  node.updateWorldMatrix(true, false)
  return out.setFromMatrixPosition(node.matrixWorld)
}

export function muzzleWorld (soldier, out = new THREE.Vector3()) {
  const node = soldier.mesh.userData.flash
  if (!node) return out.copy(soldier.mesh.position).setY(1.2)
  node.updateWorldMatrix(true, false)
  return out.setFromMatrixPosition(node.matrixWorld)
}
