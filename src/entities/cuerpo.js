import * as THREE from 'three'
import { avancePorCiclo, amplificar } from './zancada.js'

// El cuerpo de las figuras de Meshy.
//
// Antes se movían sumando giros sueltos a cada hueso sobre la pose A del
// montador: el arma apuntaba adonde caía la mano y las piernas iban como
// tijeras. Ahora se anima por capas, todo por código (sin animaciones de pago):
//   1. Postura de base: de pie, agachado, rodilla en tierra o cuerpo a tierra.
//      Se mezclan con suavidad, así que se ve arrodillarse y tumbarse.
//   2. Piernas: el ciclo de andar que trae el modelo al correr; a gatas, un
//      ciclo propio; y en cualquier postura los pies vuelven al suelo por
//      cinemática inversa, que es lo que permite agacharse sin hundirse.
//   3. El arma se coloca en la figura según el estilo de cada uno (al hombro,
//      desde la cadera, a la cintura) y las manos van a ella.
//
// Posturas decididas con Isidro:
//   - tirador: de rodilla mientras espera, cuerpo a tierra al empezar a
//     disparar y de pie para moverse (se levanta, anda y vuelve a su postura;
//     antes iba a gatas y a Isidro le parecía que se arrastraba) y en el asalto;
//   - fusilero: de pie, al hombro; escopetero: desde la cadera;
//   - lanzallamas: de pie, bien plantado y echado hacia delante;
//   - para moverse (03/10): de pie siempre, andando a la casilla de al lado y
//     corriendo si es lejos o si entran desde atrás. Agachados se les doblaban
//     las piernas.
//
// Se escribe en huesos por espacio de mundo, sin suponer hacia dónde apuntan
// sus ejes locales: el montador de Meshy no es simétrico y adivinar signos fue
// justo lo que dejó a los soldados en cruz la primera vez.

// Dónde se agarra cada arma, en el sistema del arma (cañón hacia -Z): la mano
// en la empuñadura, la de apoyo, la distancia a la culata y la escala.
//
// Medido sobre el esqueleto: estas figuras tienen el brazo cortísimo, 0,48 de
// hombro a muñeca para 1,7 de alto. Con el arma a su tamaño, la mano de apoyo
// no llega al guardamanos desde ninguna postura, así que en estas figuras el
// arma va a tamaño de carabina y la mano de apoyo agarra el brocal del cargador.
const AGARRES = {
  rifle: { mano: [0, -0.11, 0.15], apoyo: [0, -0.12, -0.09], culata: 0.45, escala: 0.65 },
  shotgun: { mano: [0, -0.11, 0.13], apoyo: [0, -0.07, -0.05], culata: 0.47, escala: 0.65 },
  sniper: { mano: [0, -0.11, 0.18], apoyo: [0, -0.08, 0.05], culata: 0.62, escala: 0.6 },
  flamer: { mano: [0, -0.11, 0.12], apoyo: [0, -0.05, -0.1], culata: 0.3, escala: 0.7 },
  // El arco va justo al revés que un fusil, y aquí `mano` es la DERECHA y
  // `apoyo` la IZQUIERDA. En el arco la derecha tira de la cuerda hasta la
  // mejilla (el culatín, en z = +0,26 del arma) y la izquierda es la que
  // sujeta, con el brazo estirado, la empuñadura (z = -0,13). Puestos al revés
  // el arquero abrazaba el arco contra el pecho. Los dos números salen de la
  // geometría del arco en `buildWeapon`.
  archer: { mano: [0, 0.03, 0.26], apoyo: [0, 0, -0.13], culata: 0.3, escala: 0.78 },
  // La ametralladora es larga y pesada: se lleva más baja y con la mano de
  // apoyo bien adelante, en el bípode.
  gunner: { mano: [0, -0.11, 0.16], apoyo: [0, -0.1, -0.16], culata: 0.5, escala: 0.62 },
  // El mortero se sujeta por el tubo con las dos manos, cerca del cuerpo.
  mortar: { mano: [0, -0.1, 0.12], apoyo: [0, -0.02, -0.14], culata: 0.36, escala: 0.6 },
  // El lanzamisiles va al hombro: la mano de apoyo delante, en el asa.
  misil: { mano: [0, -0.1, 0.14], apoyo: [0, -0.06, -0.18], culata: 0.42, escala: 0.62 },
  capitan: { mano: [0, -0.11, 0.15], apoyo: [0, -0.12, -0.09], culata: 0.45, escala: 0.65 },
  // --- Las armas de la caja alienígena (06/10). Los puntos salen de la
  // geometría de cada una en `buildWeapon`. ---
  // La pistola no tiene culata: `culata` es lo que se adelanta del hombro, o
  // sea, los brazos casi estirados. Las dos manos van a la empuñadura.
  pistola: { mano: [0, -0.055, 0.072], apoyo: [-0.014, -0.078, 0.062], culata: 0.33, escala: 1.2 },
  revolver: { mano: [0, -0.055, 0.085], apoyo: [-0.014, -0.078, 0.075], culata: 0.33, escala: 1.2 },
  subfusil: { mano: [0, -0.11, 0.1], apoyo: [0, -0.1, -0.16], culata: 0.345, escala: 0.76 },
  lanzagranadas: { mano: [0, -0.11, 0.07], apoyo: [0, -0.075, -0.17], culata: 0.44, escala: 0.68 },
  ballesta: { mano: [0, -0.11, 0.12], apoyo: [0, -0.045, -0.1], culata: 0.365, escala: 0.74 },
  dragunov: { mano: [0, -0.11, 0.17], apoyo: [0, -0.05, -0.1], culata: 0.5, escala: 0.6 }
}
// Cómo dispara cada uno: dónde va la culata respecto al hombro, cuánto se echa
// hacia delante el tronco y cuánto abre las piernas.
const ESTILOS = {
  rifle: { culata: [-0.09, 0.11, -0.05], inclina: 0.06, abre: 0 },
  sniper: { culata: [-0.09, 0.11, -0.05], inclina: 0.06, abre: 0 },
  shotgun: { culata: [-0.1, -0.3, -0.06], inclina: 0.12, abre: 0.1 },
  flamer: { culata: [-0.12, -0.34, -0.05], inclina: 0.24, abre: 0.2 },
  // El arquero tira con el culatín en la mejilla: más alto que un fusil y con
  // los pies un poco abiertos, como se tira de verdad.
  // (0,12 y no 0,2: su cuerpo de Meshy del 10/10 trae el hombro siete centímetros más
  // arriba que el del Tirador que llevaba, y la flecha le pasaba por encima de la capucha.)
  archer: { culata: [-0.07, 0.12, 0], inclina: 0.03, abre: 0.08 },
  gunner: { culata: [-0.11, -0.16, -0.06], inclina: 0.18, abre: 0.16 },
  mortar: { culata: [-0.1, -0.2, -0.04], inclina: 0.14, abre: 0.12 },
  misil: { culata: [-0.13, 0.14, -0.05], inclina: 0.1, abre: 0.12 },
  capitan: { culata: [-0.09, 0.11, -0.05], inclina: 0.06, abre: 0 },
  // La pistola se saca al centro y a la altura de la barbilla, con los pies
  // abiertos: es la postura que la distingue de todos los demás.
  pistola: { culata: [-0.13, 0.04, -0.02], inclina: 0.05, abre: 0.12 },
  revolver: { culata: [-0.13, 0.04, -0.02], inclina: 0.06, abre: 0.14 },
  subfusil: { culata: [-0.09, 0.09, -0.05], inclina: 0.08, abre: 0.04 },
  lanzagranadas: { culata: [-0.09, 0.1, -0.05], inclina: 0.0, abre: 0.12 },
  ballesta: { culata: [-0.09, 0.11, -0.05], inclina: 0.05, abre: 0.05 },
  dragunov: { culata: [-0.09, 0.11, -0.05], inclina: 0.07, abre: 0.06 }
}
const CARGADOR = new THREE.Vector3(0, -0.28, -0.09)
const ARRIBA = new THREE.Vector3(0, 1, 0)
const CERO = new THREE.Vector3()
const EJE_Z = new THREE.Vector3(0, 0, 1)
const IDENTIDAD = new THREE.Quaternion()

// Cuánto baja la cadera agachado y de rodilla, y cuánto se inclina tumbado.
const BAJADA_AGACHADO = 0.2
const BAJADA_RODILLA = 0.46
// Cuánto se sube la cadera al andar para estirar la pierna de apoyo (ver paso 3).
const ESTIRA_ANDANDO = 0.06
// Algo menos de horizontal: apoyado en los codos, como tira un francotirador. Del
// todo plano la cabeza y el pecho se hundían en el suelo.
const TUMBADO = 1.35
// Segundos que el tirador sigue tumbado tras perder el objetivo: sin esto se
// levantaba y se tumbaba entre disparo y disparo.
const MEMORIA_TUMBADO = 4

// Temporales compartidos: esto corre por soldado y por fotograma.
const _a = new THREE.Vector3()
const _b = new THREE.Vector3()
const _c = new THREE.Vector3()
const _d = new THREE.Vector3()
const _e = new THREE.Vector3()
const _f = new THREE.Vector3()
const _p = new THREE.Vector3()
const _u = new THREE.Vector3()
const _v = new THREE.Vector3()
const _eje = new THREE.Vector3()
const _q = new THREE.Quaternion()
const _qw = new THREE.Quaternion()
const _qp = new THREE.Quaternion()
const _m = new THREE.Matrix4()

// Cambia la orientación de un hueso EN MUNDO y la devuelve a su espacio local.
function girarEnMundo (hueso, giro) {
  hueso.getWorldQuaternion(_qw).premultiply(giro)
  hueso.parent.getWorldQuaternion(_qp).invert()
  hueso.quaternion.copy(_qp.multiply(_qw))
  hueso.updateMatrixWorld(true)
}

// Gira el hueso para que la dirección desde→hacia pase a ser desde→destino.
function orientar (hueso, desde, hacia, destino) {
  _u.subVectors(hacia, desde)
  _v.subVectors(destino, desde)
  if (_u.lengthSq() < 1e-10 || _v.lengthSq() < 1e-10) return
  _q.setFromUnitVectors(_u.normalize(), _v.normalize())
  girarEnMundo(hueso, _q)
}

// Cinemática inversa de dos huesos: lleva la punta a `objetivo` doblando la
// articulación del medio hacia `polo`. Las longitudes se leen de la pose.
function dosHuesos (brazo, antebrazo, mano, objetivo, polo) {
  brazo.getWorldPosition(_a)
  antebrazo.getWorldPosition(_b)
  mano.getWorldPosition(_c)
  const l1 = _a.distanceTo(_b)
  const l2 = _b.distanceTo(_c)
  _d.subVectors(objetivo, _a)
  let dist = _d.length()
  if (dist < 1e-4) return
  const alcance = (l1 + l2) * 0.999
  dist = Math.min(dist, alcance)
  _d.normalize()
  const x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
  const h = Math.sqrt(Math.max(0, l1 * l1 - x * x))
  _p.subVectors(polo, _a)
  _p.addScaledVector(_d, -_p.dot(_d))
  if (_p.lengthSq() > 1e-8) _p.normalize()
  _e.copy(_a).addScaledVector(_d, x).addScaledVector(_p, h)
  _f.copy(_a).addScaledVector(_d, dist)
  orientar(brazo, _a, _b, _e)
  antebrazo.getWorldPosition(_b)
  mano.getWorldPosition(_c)
  orientar(antebrazo, _b, _c, _f)
}

// Inclina un hueso alrededor del eje lateral de la figura. Positivo = delante.
function inclinar (hueso, figure, angulo) {
  _eje.set(1, 0, 0).transformDirection(figure.matrixWorld)
  _q.setFromAxisAngle(_eje, -angulo)
  girarEnMundo(hueso, _q)
}

// Lo tuerce hacia un hombro (eje de delante atrás).
function ladear (hueso, figure, angulo) {
  _eje.set(0, 0, 1).transformDirection(figure.matrixWorld)
  _q.setFromAxisAngle(_eje, angulo)
  girarEnMundo(hueso, _q)
}

// Gira un hueso alrededor del eje vertical de la figura.
function girarVertical (hueso, figure, angulo) {
  _eje.set(0, 1, 0).transformDirection(figure.matrixWorld)
  _q.setFromAxisAngle(_eje, angulo)
  girarEnMundo(hueso, _q)
}

// Orienta un hueso para que su "delante" mire hacia `deseado`, solo en parte.
function mirarHacia (hueso, adelanteLocal, deseado, cuanto) {
  hueso.getWorldQuaternion(_qw)
  _u.copy(adelanteLocal).applyQuaternion(_qw)
  _q.setFromUnitVectors(_u.normalize(), deseado)
  _q.slerp(IDENTIDAD, 1 - cuanto)
  girarEnMundo(hueso, _q)
}

// --- figuras de piezas ------------------------------------------------------------
// Arquero, ametrallador, mortero (y cualquier soldado cuyo modelo no cargue) no
// tienen esqueleto, pero sí brazos de dos tramos: aquí se llevan las manos al
// arma que mueve el bucle de siempre.
const AGARRES_PIEZAS = {
  rifle: { mano: [0, -0.11, 0.13], apoyo: [0, -0.03, -0.36] },
  shotgun: { mano: [0, -0.11, 0.11], apoyo: [0, -0.05, -0.3] },
  sniper: { mano: [0, -0.11, 0.16], apoyo: [0, -0.04, -0.3] },
  // La ametralladora es más larga que el brazo: se dispara desde la cadera
  // cogida del asa de transporte, que es como se lleva de verdad.
  gunner: { mano: [0, -0.11, 0.2], apoyo: [0, 0.09, 0.02] },
  flamer: { mano: [0, -0.11, 0.1], apoyo: [0, -0.03, -0.34] },
  archer: { mano: [0, 0.02, 0.1], apoyo: [0, 0, -0.1] },
  mortar: { mano: [0.04, 0.2, -0.16], apoyo: [-0.05, 0.1, 0.05] }
}
const CARGADOR_PIEZAS = new THREE.Vector3(0, -0.19, -0.09)
const POLO_R = new THREE.Vector3(0.3, -0.45, 0.3)
const POLO_L = new THREE.Vector3(-0.25, -0.5, -0.1)

export function crearManosDePiezas ({ figure, limbs, weapon, key, rest }) {
  if (!limbs?.armL?.userData.lower || !limbs?.armR?.userData.lower || !weapon) return null
  const agarre = AGARRES_PIEZAS[key] ?? AGARRES_PIEZAS.rifle
  const puntoMano = new THREE.Vector3(...agarre.mano)
  const puntoApoyo = new THREE.Vector3(...agarre.apoyo)
  const puntas = {}
  for (const n of ['armL', 'armR']) {
    const p = new THREE.Object3D()
    p.position.set(0, -0.316, -0.03)
    limbs[n].userData.lower.add(p)
    puntas[n] = p
  }
  const objR = new THREE.Vector3()
  const objL = new THREE.Vector3()
  const poloR = new THREE.Vector3()
  const poloL = new THREE.Vector3()
  return {
    actualizar (recarga = 0) {
      for (const n of ['armL', 'armR']) {
        const brazo = limbs[n]
        brazo.rotation.set(brazo.rotation.x, 0, rest?.armRoll?.[n] ?? 0)
        brazo.userData.lower.rotation.set(brazo.userData.lower.rotation.x, 0, 0)
      }
      figure.updateMatrixWorld(true)
      const objetivos = () => {
        weapon.updateMatrixWorld(true)
        weapon.localToWorld(objR.copy(puntoMano))
        weapon.localToWorld(objL.copy(puntoApoyo).lerp(CARGADOR_PIEZAS, recarga))
      }
      objetivos()
      // Si un agarre queda fuera del alcance, el arma se acerca a ese hombro lo
      // que falte. Mejor un arma algo más recogida que una mano en el aire.
      for (let pasada = 0; pasada < 2; pasada++) {
        for (const [n, obj] of [['armR', objR], ['armL', objL]]) {
          const brazo = limbs[n]
          brazo.getWorldPosition(_a)
          brazo.userData.lower.getWorldPosition(_b)
          puntas[n].getWorldPosition(_c)
          const falta = _a.distanceTo(obj) - (_a.distanceTo(_b) + _b.distanceTo(_c)) * 0.97
          if (falta <= 0) continue
          _d.subVectors(_a, obj).normalize().multiplyScalar(falta)
          weapon.getWorldPosition(_e).add(_d)
          weapon.parent.worldToLocal(_e)
          weapon.position.copy(_e)
          objetivos()
        }
      }
      figure.localToWorld(poloR.copy(limbs.armR.position).add(POLO_R))
      figure.localToWorld(poloL.copy(limbs.armL.position).add(POLO_L))
      dosHuesos(limbs.armR, limbs.armR.userData.lower, puntas.armR, objR, poloR)
      dosHuesos(limbs.armL, limbs.armL.userData.lower, puntas.armL, objL, poloL)
    }
  }
}

export function crearCuerpo ({ figure, cuerpo, arma, key, clips = [] }) {
  const hueso = nombre => {
    let h = null
    cuerpo.traverse(o => { if (!h && o.name === nombre) h = o })
    return h
  }
  const b = {
    cadera: hueso('Hips'),
    columna: hueso('Spine01'),
    cabeza: hueso('Head'),
    brazoR: hueso('RightArm'),
    antebrazoR: hueso('RightForeArm'),
    manoR: hueso('RightHand'),
    brazoL: hueso('LeftArm'),
    antebrazoL: hueso('LeftForeArm'),
    manoL: hueso('LeftHand'),
    musloL: hueso('LeftUpLeg'),
    rodillaL: hueso('LeftLeg'),
    pieL: hueso('LeftFoot'),
    musloR: hueso('RightUpLeg'),
    rodillaR: hueso('RightLeg'),
    pieR: hueso('RightFoot')
  }
  if (!b.brazoR || !b.antebrazoR || !b.manoR || !b.brazoL || !b.antebrazoL || !b.manoL) return null
  const conPiernas = !!(b.musloL && b.rodillaL && b.pieL && b.musloR && b.rodillaR && b.pieR)

  const agarre = AGARRES[key] ?? AGARRES.rifle
  const estilo = ESTILOS[key] ?? ESTILOS.rifle
  const puntoMano = new THREE.Vector3(...agarre.mano)
  const puntoApoyo = new THREE.Vector3(...agarre.apoyo)
  const culataEstilo = new THREE.Vector3(...estilo.culata)
  // Tumbado todos llevan el arma al hombro, sea cual sea su estilo de pie.
  const culataHombro = new THREE.Vector3(...ESTILOS.rifle.culata)
  arma.scale.setScalar(agarre.escala)
  const esTirador = key === 'sniper'

  cuerpo.updateMatrixWorld(true)
  const reposo = new Map()
  cuerpo.traverse(o => { if (o.isBone) reposo.set(o, { q: o.quaternion.clone(), p: o.position.clone() }) })
  // Los huesos que se giran cada fotograma. Vuelven a su reposo al empezar cada
  // uno: la inclinación del tronco y la mirada giran SOBRE lo que tenga el hueso.
  const tocados = [b.columna, b.cabeza, b.brazoR, b.antebrazoR, b.manoR, b.brazoL, b.antebrazoL, b.manoL, b.musloL, b.rodillaL, b.pieL, b.musloR, b.rodillaR, b.pieR]
    .filter(h => h && reposo.has(h))
  const basePos = cuerpo.position.clone()
  const baseRot = cuerpo.rotation.clone()

  // Medidas de la pose de reposo, en el espacio de la figura: la altura de la
  // cadera (sobre la que se tumba) y dónde pisa cada pie.
  const alturaCadera = b.cadera ? figure.worldToLocal(b.cadera.getWorldPosition(new THREE.Vector3())).y : 0.85
  const pieL0 = conPiernas ? figure.worldToLocal(b.pieL.getWorldPosition(new THREE.Vector3())) : new THREE.Vector3()
  const pieR0 = conPiernas ? figure.worldToLocal(b.pieR.getWorldPosition(new THREE.Vector3())) : new THREE.Vector3()

  const adelanteCabeza = new THREE.Vector3(0, 0, -1)
  if (b.cabeza) adelanteCabeza.applyQuaternion(b.cabeza.getWorldQuaternion(new THREE.Quaternion()).invert())

  // --- ciclo de andar ------------------------------------------------------------
  const clip = clips.find(c => /walk/i.test(c.name)) ?? clips[0] ?? null
  const mixer = clip ? new THREE.AnimationMixer(cuerpo) : null
  const accion = clip ? mixer.clipAction(clip) : null
  // El ciclo de CORRER, en los cuerpos que lo traen (los de Meshy del 10/10: el
  // Arquero y el Lanzallamas; se lo une `herramientas/unir-animacion.mjs`). Los
  // demás siguen corriendo con el de andar estirado por código, más abajo.
  const clipCorrer = clip ? clips.find(c => /run/i.test(c.name)) ?? null : null
  const accionCorrer = clipCorrer ? mixer.clipAction(clipCorrer) : null
  // A qué velocidad avanza el ciclo tal cual, medido sobre el propio pie: con eso
  // el ritmo sale de la velocidad de verdad y los pies no patinan.
  const medirPaso = (a, c, defecto) => {
    const puntas = [hueso('LeftToeBase') ?? b.pieL, hueso('RightToeBase') ?? b.pieR]
    if (!puntas[0] || !puntas[1]) return defecto
    a.play()
    a.setEffectiveWeight(1)
    const marcha = new THREE.Vector3(0, 0, -1).transformDirection(figure.matrixWorld)
    const avance = Math.abs(avancePorCiclo(puntas, u => {
      a.time = u * c.duration
      mixer.update(0)
      cuerpo.updateMatrixWorld(true)
    }, marcha))
    a.setEffectiveWeight(0)
    return avance > 0.2 ? avance / c.duration : defecto
  }
  let pasoNatural = 1.2
  let pasoCorrer = 3.2
  if (accion) {
    pasoNatural = medirPaso(accion, clip, 1.2)
    if (accionCorrer) pasoCorrer = medirPaso(accionCorrer, clipCorrer, 3.2)
    mixer.setTime(0)
    // Cada figura empieza su ciclo en un punto distinto: todas desde el primer
    // fotograma daban un pelotón que pisaba con el mismo pie a la vez.
    accion.time = Math.random() * clip.duration
    if (accionCorrer) accionCorrer.time = Math.random() * clipCorrer.duration
    for (const [o, r] of reposo) {
      o.quaternion.copy(r.q)
      o.position.copy(r.p)
    }
    cuerpo.updateMatrixWorld(true)
  }

  // Quieto, los pies se quedan donde están (01/01/2027): el cuerpo se balancea y gira
  // por encima, y cuando ya va torcido da un pasito con cada pie para ponerse a
  // derechas. Antes giraba y se mecía la figura entera, pies incluidos, y parecía que
  // se la llevaba el viento. Hacia dónde mira cada pie (izquierdo, derecho) y el paso
  // que está dando.
  const miraPie = [null, null]
  let girando = null                    // { i, t, de }
  const altoPaso = [0, 0]
  const corto = d => Math.atan2(Math.sin(d), Math.cos(d))
  function pasitos (dt, yaw, anda) {
    altoPaso[0] = altoPaso[1] = 0
    if (yaw === undefined || anda || miraPie[0] === null) {
      miraPie[0] = miraPie[1] = yaw ?? null
      girando = null
      return
    }
    if (!girando) {
      const d = miraPie.map(m => Math.abs(corto(yaw - m)))
      const i = d[0] > d[1] ? 0 : 1
      // El segundo pie sigue al primero aunque le falte poco: nadie se queda con los
      // pies cruzados.
      if (d[i] > 0.4 || (d[i] > 0.14 && d[1 - i] < 0.06)) girando = { i, t: 0, de: miraPie[i] }
      else return
    }
    girando.t = Math.min(1, girando.t + dt / 0.2)
    const k = girando.t * girando.t * (3 - 2 * girando.t)
    miraPie[girando.i] = girando.de + corto(yaw - girando.de) * k
    altoPaso[girando.i] = Math.sin(girando.t * Math.PI) * 0.075
    if (girando.t >= 1) girando = null
  }

  // Mezclas de postura, de 0 a 1.
  let andar = 0
  let agache = 0
  let rodilla = 0
  let tumbado = 0
  let gateo = 0
  let faseGateo = 0
  let memoriaTumbado = 0

  const ultimaDir = new THREE.Vector3(0, -0.05, -1).normalize()
  const culata = new THREE.Vector3()
  const dir = new THREE.Vector3()
  const hombro = new THREE.Vector3()
  const hombroL = new THREE.Vector3()
  const c1 = new THREE.Vector3()
  const d1 = new THREE.Vector3()
  const c2 = new THREE.Vector3()
  const d2 = new THREE.Vector3()
  const c3 = new THREE.Vector3()
  const blanco = new THREE.Vector3()
  const objR = new THREE.Vector3()
  const objL = new THREE.Vector3()
  const poloR = new THREE.Vector3()
  const poloL = new THREE.Vector3()
  const deseo = new THREE.Vector3()
  const dirMundo = new THREE.Vector3()
  const pieActual = new THREE.Vector3()
  const pisaL = new THREE.Vector3()
  const pisaR = new THREE.Vector3()
  const sitioPie = new THREE.Vector3()
  const poloPie = new THREE.Vector3()
  const mundoPie = new THREE.Vector3()
  const mundoPolo = new THREE.Vector3()

  // El culatazo y la patada (29/12), en el espacio de la figura (mira a -Z). El
  // gesto pega al 45 %, que es cuando `lucha` (main.js) hace que el alien lo acuse.
  const CULATA_ATRAS = new THREE.Vector3(0.12, 0.02, 0.12)
  const CULATA_DA = new THREE.Vector3(-0.16, -0.14, -0.56)
  const DIR_ATRAS = new THREE.Vector3(-0.55, 0.45, -0.7).normalize()
  const DIR_DA = new THREE.Vector3(-0.5, 0.42, 0.55).normalize()
  const c4 = new THREE.Vector3()
  const d4 = new THREE.Vector3()
  const rampa = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t) }

  const acercar = (v, obj, vel, dt) => v + THREE.MathUtils.clamp(obj - v, -dt * vel, dt * vel)

  return {
    arma,                                  // para soltarla al caer (caida.js)
    // A qué velocidad (m/s) anda el ciclo del modelo tal cual: para elegir los
    // pasos sin que los pies patinen.
    get pasoNatural () { return pasoNatural },
    // e: { andando, velocidad, modo ('correr' | 'andar' | 'agachado' | 'gatear'),
    //      apuntar (0-1), objetivo (mundo o null), retroceso, recarga,
    //      encogido, mirar, t, forzarPie }
    actualizar (dt, e) {
      // --- 1. postura ---------------------------------------------------------------
      const moviendose = !!e.andando
      const modo = moviendose ? (e.modo ?? 'correr') : null
      if (e.objetivo) memoriaTumbado = MEMORIA_TUMBADO
      else memoriaTumbado = Math.max(0, memoriaTumbado - dt)
      let quiereAgache = 0
      let quiereRodilla = 0
      let quiereTumbado = 0
      if (moviendose) {
        if (modo === 'agachado') quiereAgache = 1
        if (modo === 'gatear') quiereTumbado = 1
      } else if (esTirador && !e.forzarPie) {
        if (memoriaTumbado > 0) quiereTumbado = 1
        else quiereRodilla = 1
      }
      agache = acercar(agache, quiereAgache, 4, dt)
      rodilla = acercar(rodilla, quiereRodilla, 2.5, dt)
      tumbado = acercar(tumbado, quiereTumbado, 1.6, dt)
      gateo = acercar(gateo, modo === 'gatear' ? 1 : 0, 3, dt)
      andar += ((moviendose && modo !== 'gatear' ? 1 : 0) - andar) * Math.min(1, dt * 7)
      const deRodilla = rodilla * (1 - tumbado)
      const agachado = agache * (1 - tumbado)
      // Cuánto de carrera lleva el paso: lo dice el MODO, no la velocidad. Con
      // la velocidad, a 3,4 m/s salía un 0,1 y la carrera era un andar
      // acelerado (Isidro: «corren y caminan poco natural»).
      const carrera = modo === 'correr' ? 1 : modo === 'trote' ? 0.6 : 0

      // Aquí estaba el escopetero doblado por la mitad: quieto, sin ciclo de
      // andar que sobrescribiera la columna, la inclinación se sumaba fotograma
      // a fotograma hasta plegarlo. Todo a reposo antes de posar.
      for (const h of tocados) h.quaternion.copy(reposo.get(h).q)

      // --- 2. ciclo de andar (no tumbado) --------------------------------------
      if (accion) {
        const peso = andar * (1 - tumbado)
        // Corriendo, zancada más larga (el muslo abre un 30 % más) y el ciclo
        // a la velocidad que cuadra con ella: velocidad / (paso natural ×
        // zancada). Así el pie pisa y no patina.
        // Con ciclo de correr propio no hay nada que estirar: se cruza del de
        // andar al de correr según el modo, cada uno a su ritmo.
        const amplitud = accionCorrer ? 1 : 1 + carrera * 0.3
        accion.setEffectiveWeight(accionCorrer ? peso * (1 - carrera) : peso)
        accionCorrer?.setEffectiveWeight(peso * carrera)
        if (peso > 0.01) {
          accion.timeScale = THREE.MathUtils.clamp(Math.max(e.velocidad, 0.8) / (pasoNatural * amplitud), 0.5, 2.4)
          if (accionCorrer) accionCorrer.timeScale = THREE.MathUtils.clamp(Math.max(e.velocidad, 0.8) / pasoCorrer, 0.5, 2)
          mixer.update(dt)
          if (amplitud > 1.01) {
            for (const h of [b.musloL, b.musloR]) if (h) amplificar(h, reposo.get(h).q, 1 + (amplitud - 1) * peso)
          }
        } else {
          mixer.update(0)
        }
      }

      // Pelear cuerpo a cuerpo: `carga` es recogerse y `da`, el golpe.
      const kGolpe = e.golpe?.k ?? 0
      const carga = e.golpe ? rampa(0, 0.24, kGolpe) * (1 - rampa(0.28, 0.44, kGolpe)) : 0
      const da = e.golpe ? rampa(0.28, 0.44, kGolpe) * (1 - rampa(0.56, 1, kGolpe)) : 0
      const culatazo = e.golpe?.tipo === 'culatazo' ? 1 : 0
      const patada = e.golpe && !culatazo ? 1 : 0
      const enGolpe = e.golpe ? rampa(0, 0.16, kGolpe) * (1 - rampa(0.7, 1, kGolpe)) : 0
      const acusa = e.encogido * e.encogido * (1 - enGolpe * 0.7) * (1 - tumbado)

      // --- 3. el cuerpo entero: bajar la cadera y tumbarse ---------------------
      // Tumbarse es girar la figura hacia delante sobre los pies y correrla para
      // que la cadera quede en su casilla y no a medio metro por delante.
      const apunta = e.apuntar * (1 - andar)
      const angulo = TUMBADO * tumbado
      cuerpo.position.copy(basePos)
      cuerpo.rotation.copy(baseRot)
      cuerpo.position.y -= BAJADA_AGACHADO * agachado + BAJADA_RODILLA * deRodilla
      cuerpo.rotation.x = -angulo
      cuerpo.position.z += alturaCadera * Math.sin(angulo)
      cuerpo.position.y += 0.22 * tumbado
      // Se echa encima con el culatazo; con la patada, menos; y si le pegan, atrás.
      cuerpo.position.z += -da * (culatazo ? 0.46 : 0.26) * (e.golpe?.avance ?? 1) + carga * 0.08 + acusa * 0.12
      cuerpo.position.y -= da * culatazo * 0.05 + acusa * 0.04
      // El peso de una pierna a otra y el culatazo del arma: se mueve la cadera, no
      // los pies, que los planta el paso 5.
      const quieto = 1 - andar
      cuerpo.position.x += (e.peso ?? 0) * quieto
      cuerpo.position.z += (e.atras ?? 0) * quieto
      cuerpo.rotation.z = -(e.peso ?? 0) * 0.35 * quieto
      if (gateo > 0.01) {
        faseGateo += dt * 5
        cuerpo.rotation.z = Math.sin(faseGateo) * 0.08 * gateo
      }
      figure.rotation.y = -0.38 * apunta * (1 - tumbado) * (1 - enGolpe)
      // Hacia dónde mira la figura en el mundo, con la postura de tiro incluida.
      const yaw = e.yaw === undefined ? undefined : e.yaw + figure.rotation.y
      pasitos(dt, yaw, moviendose || tumbado > 0.3)
      figure.updateMatrixWorld(true)
      // El ciclo de andar de Meshy va con las rodillas dobladas: medido, la
      // pierna que pisa a 150° de mediana (130° en lo peor) y la cadera 8 cm
      // más baja que de pie (Isidro: «caminan como si se les doblaran las
      // piernas»). Al andar de verdad la de apoyo va casi recta. Se apuntan dónde
      // pone los pies el ciclo, se sube la cadera y luego (paso 5) cada pierna
      // vuelve a llevar el pie a ese mismo sitio: la rodilla se estira y el pie
      // no se mueve del suelo.
      // (Con ciclo de correr propio, corriendo no: correr ES pisar con la rodilla doblada.)
      const levanta = conPiernas ? ESTIRA_ANDANDO * andar * (1 - tumbado) * (1 - agachado) * (1 - deRodilla) * (accionCorrer ? 1 - carrera : 1) : 0
      if (levanta > 0.001) {
        figure.worldToLocal(b.pieL.getWorldPosition(pisaL))
        figure.worldToLocal(b.pieR.getWorldPosition(pisaR))
        cuerpo.position.y += levanta
        figure.updateMatrixWorld(true)
      }

      // --- 4. tronco -----------------------------------------------------------------
      if (b.columna) {
        const respira = Math.sin(e.t * 1.3) * 0.015
        // Andando, casi recto (0,05); corriendo, echado hacia delante (0,27).
        // (El ciclo de correr de Meshy ya trae el cuerpo echado hacia delante: no se le suma nada.)
        const inclina = andar * (0.05 + carrera * (accionCorrer ? 0 : 0.22)) + agachado * 0.25 + apunta * estilo.inclina + deRodilla * 0.05 + (e.tronco ?? 0) * (1 - apunta) * (1 - andar)
        inclinar(b.columna, figure, (inclina + respira - e.encogido * 0.3 - acusa * 0.12 + culatazo * (da * 0.3 - carga * 0.08) - patada * da * 0.3) * (1 - tumbado * 0.8))
        const tuerce = culatazo * (da * 0.6 - carga * 0.55) + acusa * 0.35 * ((e.encogidoLado ?? 0) >= 0 ? 1 : -1)
        if (Math.abs(tuerce) > 0.005) girarVertical(b.columna, figure, tuerce)
      }

      // --- 5. piernas ---------------------------------------------------------------
      if (conPiernas && tumbado < 0.6) {
        const abre = estilo.abre * apunta
        // Peleando los pies se plantan a cada fotograma: el cuerpo se va encima o
        // atrás y ellos no resbalan. Al dar, el izquierdo pisa delante; al
        // encajar, el derecho da un paso atrás.
        const planta = (enGolpe + Math.min(1, acusa)) * (1 - andar)
        if (agachado + deRodilla + abre + planta + quieto > 0.01) {
          for (const [lado, muslo, rod, pie, pie0] of [[-1, b.musloL, b.rodillaL, b.pieL, pieL0], [1, b.musloR, b.rodillaR, b.pieR, pieR0]]) {
            // Donde pisa ahora el pie (lo que haya dejado el ciclo de andar),
            // devuelto al suelo lo que haya bajado la cadera.
            figure.worldToLocal(pie.getWorldPosition(pieActual))
            if (quieto > 0.01) {
              // Su sitio de siempre, girado hacia donde mira ese pie.
              const i = lado < 0 ? 0 : 1
              const g = miraPie[i] === null || yaw === undefined ? 0 : corto(miraPie[i] - yaw)
              const c = Math.cos(g); const s = Math.sin(g)
              pieActual.x += (pie0.x * c + pie0.z * s - pieActual.x) * quieto
              pieActual.z += (pie0.z * c - pie0.x * s - pieActual.z) * quieto
              pieActual.y += altoPaso[i] * quieto
            }
            sitioPie.set(pieActual.x, Math.max(pieActual.y + BAJADA_AGACHADO * agachado + BAJADA_RODILLA * deRodilla, pie0.y), pieActual.z)
            // Plantado: pies separados y el izquierdo adelantado.
            sitioPie.x += lado * abre
            if (lado < 0) sitioPie.z -= abre
            if (planta > 0.01) {
              if (lado < 0) sitioPie.z -= da * culatazo * 0.46 * (e.golpe?.avance ?? 1)
              else sitioPie.z += acusa * 0.22 + da * culatazo * 0.12
              // La patada, con la derecha y de frente: recoge la rodilla y estira.
              if (lado > 0 && patada) sitioPie.lerp(_u.set(pie0.x - 0.06, pie0.y + 0.42 * carga + 0.62 * da, -0.12 * carga - 0.86 * da), Math.min(1, carga + da))
            }
            // De rodilla: el derecho atrás con la rodilla en el suelo y el
            // izquierdo delante con la rodilla arriba.
            if (deRodilla > 0) {
              if (lado > 0) sitioPie.lerp(_u.set(pie0.x, pie0.y + 0.04, 0.42), deRodilla)
              else sitioPie.lerp(_u.set(pie0.x - 0.02, pie0.y, -0.4), deRodilla)
            }
            if (lado > 0 && deRodilla > 0.3) poloPie.set(pie0.x, -0.3, -1)
            else poloPie.set(pie0.x + lado * 0.1, 0.9, -1.2)
            figure.localToWorld(mundoPie.copy(sitioPie))
            figure.localToWorld(mundoPolo.copy(poloPie))
            dosHuesos(muslo, rod, pie, mundoPie, mundoPolo)
          }
        } else if (levanta > 0.001) {
          // Andando: cada pie a donde lo ponía el ciclo antes de subir la cadera.
          for (const [lado, muslo, rod, pie, pie0, pisa] of [[-1, b.musloL, b.rodillaL, b.pieL, pieL0, pisaL], [1, b.musloR, b.rodillaR, b.pieR, pieR0, pisaR]]) {
            // Corriendo, el pie que va por el aire sube más y se va atrás (el
            // talón hacia el glúteo): es lo que separa correr de andar deprisa.
            // Solo hay ciclo de andar en los modelos (Meshy da el de correr al
            // montar el esqueleto, pero rehacerlo cuesta créditos).
            if (carrera > 0 && !accionCorrer) {
              const enAire = Math.max(0, pisa.y - pie0.y)
              pisa.y += enAire * 1.3 * carrera
              pisa.z += enAire * 1.1 * carrera
            }
            poloPie.set(pie0.x + lado * 0.1, 0.9, -1.2)
            figure.localToWorld(mundoPie.copy(pisa))
            figure.localToWorld(mundoPolo.copy(poloPie))
            dosHuesos(muslo, rod, pie, mundoPie, mundoPolo)
          }
        }
      }
      // A gatas: las piernas se abren y encogen por turnos, como una rana.
      if (conPiernas && gateo > 0.01) {
        const s = Math.sin(faseGateo)
        girarVertical(b.musloL, figure, Math.max(0, s) * 0.7 * gateo)
        girarVertical(b.rodillaL, figure, -Math.max(0, s) * 1.1 * gateo)
        girarVertical(b.musloR, figure, -Math.max(0, -s) * 0.7 * gateo)
        girarVertical(b.rodillaR, figure, Math.max(0, -s) * 1.1 * gateo)
      }

      // --- 6. el arma -------------------------------------------------------------------
      figure.worldToLocal(b.brazoR.getWorldPosition(hombro))
      figure.worldToLocal(b.brazoL.getWorldPosition(hombroL))
      // En reposo: baja y cruzada por delante.
      c1.set(-0.08, -0.15, -0.1).add(hombro)
      d1.set(-0.35, -0.52, -0.78).normalize()
      // Corriendo: cruzada sobre el pecho.
      c2.set(-0.08, -0.14, -0.1).add(hombro)
      d2.set(-0.55, -0.4, -0.72).normalize()
      c1.lerp(c2, andar)
      d1.lerp(d2, andar).normalize()
      // Disparando: según el estilo; tumbado, al hombro.
      c3.copy(culataEstilo).lerp(culataHombro, tumbado).add(hombro)
      if (e.objetivo) {
        blanco.copy(e.objetivo)
        if (blanco.y < 0.6) blanco.y += 1 - tumbado * 0.7
        figure.worldToLocal(blanco)
        ultimaDir.subVectors(blanco, c3).normalize()
        ultimaDir.y = THREE.MathUtils.clamp(ultimaDir.y, -0.3, 0.2)
        ultimaDir.normalize()
      }
      // Tumbado el arma va siempre lista; de pie y de rodilla se baja sin blanco.
      const lista = Math.max(apunta, tumbado)
      culata.copy(c1).lerp(c3, lista)
      dir.copy(d1).lerp(ultimaDir, lista).normalize()

      if (enGolpe > 0.001) {
        // El culatazo: el arma se recoge al costado y sale la culata por delante.
        // En la patada solo se la pega al pecho.
        if (culatazo) {
          c4.copy(CULATA_ATRAS).lerp(CULATA_DA, da).add(hombro)
          d4.copy(DIR_ATRAS).lerp(DIR_DA, da).normalize()
        } else {
          c4.set(-0.06, -0.1, -0.06).add(hombro)
          d4.set(-0.6, 0.25, -0.75).normalize()
        }
        culata.lerp(c4, enGolpe)
        dir.lerp(d4, enGolpe).normalize()
      }
      // Encajar un golpe levanta el arma cruzada, como quien se cubre.
      if (acusa > 0.01) dir.lerp(d4.set(-0.65, 0.45, -0.6).normalize(), Math.min(0.6, acusa * 0.6)).normalize()

      const golpe = e.retroceso * e.retroceso * (1 - enGolpe)
      culata.addScaledVector(dir, -golpe * 0.07)
      dir.y += golpe * 0.14
      dir.normalize()
      culata.y += Math.sin(e.t * 1.3) * 0.006 * (1 - lista * 0.6)
      const recarga = Math.sin(e.recarga * Math.PI) * (1 - enGolpe)
      if (recarga > 0) {
        dir.y -= recarga * 0.5
        dir.normalize()
        culata.y -= recarga * 0.06
      }
      culata.z += e.encogido * 0.06
      // A gatas el arma va arrastrada con la mano derecha, que avanza y retrocede.
      if (gateo > 0.01) culata.z -= Math.sin(faseGateo + Math.PI) * 0.12 * gateo

      _m.lookAt(CERO, dir, ARRIBA)
      arma.quaternion.setFromRotationMatrix(_m)
      if (recarga > 0) arma.quaternion.multiply(_q.setFromAxisAngle(EJE_Z, recarga * 0.6))
      arma.position.copy(culata).addScaledVector(dir, agarre.culata * agarre.escala)
      arma.updateMatrixWorld(true)

      // --- 7. manos ------------------------------------------------------------------
      b.manoR.quaternion.copy(reposo.get(b.manoR).q)
      b.manoL.quaternion.copy(reposo.get(b.manoL).q)
      arma.localToWorld(objR.copy(puntoMano))
      arma.localToWorld(objL.copy(puntoApoyo).lerp(CARGADOR, recarga))
      // Si un agarre queda fuera del alcance del brazo, el arma se acerca a ese
      // hombro lo que falte, una pasada por mano. Con estos brazos tan cortos, desde
      // la cadera la mano de apoyo se quedaba a diez centímetros del arma.
      for (let pasada = 0; pasada < 2; pasada++) {
        for (const [brazo, antebrazo, manoHueso, obj] of [[b.brazoR, b.antebrazoR, b.manoR, objR], [b.brazoL, b.antebrazoL, b.manoL, objL]]) {
          brazo.getWorldPosition(_a)
          antebrazo.getWorldPosition(_b)
          manoHueso.getWorldPosition(_c)
          const falta = _a.distanceTo(obj) - (_a.distanceTo(_b) + _b.distanceTo(_c)) * 0.97
          if (falta <= 0) continue
          _d.subVectors(_a, obj).normalize()
          arma.getWorldPosition(_e).addScaledVector(_d, falta)
          figure.worldToLocal(_e)
          arma.position.copy(_e)
          arma.updateMatrixWorld(true)
          arma.localToWorld(objR.copy(puntoMano))
          arma.localToWorld(objL.copy(puntoApoyo).lerp(CARGADOR, recarga))
        }
      }
      // A gatas la izquierda no sujeta el arma: se apoya en el suelo por delante,
      // a su alcance (antes la ponía medio metro por delante y no llegaba).
      if (gateo > 0.5) figure.localToWorld(objL.set(hombroL.x - 0.05, 0.06, hombroL.z - 0.15 - Math.sin(faseGateo) * 0.12))
      figure.localToWorld(poloR.set(0.4, -0.55, 0.35).add(hombro))
      figure.localToWorld(poloL.set(-0.25, -0.75, 0.05).add(hombroL))
      dosHuesos(b.brazoR, b.antebrazoR, b.manoR, objR, poloR)
      dosHuesos(b.brazoL, b.antebrazoL, b.manoL, objL, poloL)

      // --- 8. cabeza -----------------------------------------------------------------
      if (b.cabeza) {
        deseo.set(0, 0, -1).transformDirection(figure.matrixWorld)
        deseo.applyAxisAngle(ARRIBA, (e.mirar ?? 0) * (1 - lista) * (1 - andar) * 0.8)
        dirMundo.copy(dir).transformDirection(figure.matrixWorld)
        // Peleando mira a quien pega, no a donde apunte el cañón (que es el cielo).
        deseo.lerp(dirMundo, lista * 0.9 * (1 - Math.max(enGolpe, Math.min(1, acusa)))).normalize()
        // Tumbado, la cabeza se levanta para mirar al frente y no al suelo.
        mirarHacia(b.cabeza, adelanteCabeza, deseo, 0.8 + tumbado * 0.15)
        // Lo de cada uno (personalidad.js), solo cuando no está apuntando.
        const suyo = 1 - lista
        if (suyo > 0.02) {
          if (e.cabecea) inclinar(b.cabeza, figure, e.cabecea * suyo)
          if (e.ladea) ladear(b.cabeza, figure, e.ladea * suyo)
        }
      }
    }
  }
}
