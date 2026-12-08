// La cartera: lo que se queda de una partida a otra.
//
// Dentro de una partida se juega con monedas, y esas se pierden al acabar. La
// cartera guarda lo que dura: los BILLETES, que salen jugando —uno por cada 30
// monedas cobradas y lo que toque en el cofre— y se gastan en la tienda; las
// MONEDAS GUARDADAS, que da el cofre y sobran de cada partida, y se cambian en
// la tienda cuando el jugador quiera, 100 por billete; lo
// que se ha desbloqueado; y las mejoras de arma de cada soldado.
//
// Todo pasa por aquí para sumar billetes. Es a propósito: si algún día se venden
// billetes con dinero real, esa compra entra por `sumarBilletes` como cualquier
// otra y no hay que tocar ni la tienda ni el juego.
//
// Como el progreso, vive en el almacén del navegador y se sanea al leer: es
// texto que cualquiera puede editar, y un `billetes: -5` o un JSON roto no deben
// romper la tienda.

import { INICIALES, SOLDIERS, DEFENSES, STRIKES } from '../config.js'

const CLAVE = 'alienz-cartera-v1'

export const MONEDAS_POR_BILLETE = 30
// Las monedas GUARDADAS valen menos: hacen falta 100 para un billete. Si valieran
// lo mismo que las de partida, dejar monedas sin gastar rendiría tanto como jugar.
export const MONEDAS_POR_DOLAR = 100

// Unidades que no se compran con dinero: salen del cofre. No tienen precio a
// propósito, para que no haya forma de pagarlas.
export const PREMIOS_UNIDAD = ['capitan', 'jill', 'claire', 'ada', 'rebecca', 'sheva', 'sherry', 'ballestera']

// Desbloquea una unidad de premio. Devuelve false si ya la tenía, que es lo que
// el cofre necesita saber para no repetir el premio más raro del juego.
export function desbloquearPremio (clave) {
  if (!PREMIOS_UNIDAD.includes(clave)) return false
  const c = cargarCartera()
  if (c.desbloqueadas.includes(clave)) return false
  c.desbloqueadas.push(clave)
  guardar(c)
  return true
}

// Precio en billetes para desbloquear cada cosa. El arquero no está: viene de
// serie.
//
// Medidos contra el premio de la primera victoria de cada tramo (`premioDeTramo`
// en main.js: 80 + 20 por tramo desde el 04/12, y la mitad otra vez con tres estrellas): el
// fusilero sale con la primera victoria y el mortero hacia la mitad de la
// campaña. Lo que se quiere es que siempre haya algo a tiro de dos o tres
// partidas más.
export const PRECIOS = {
  rifle: 45,
  shotgun: 120,
  sniper: 220,
  flamer: 320,
  gunner: 450,
  misil: 520,
  mortar: 600,
  sandbags: 30,
  spikes: 90,
  mines: 180,
  erizos: 120,
  torreta: 500,
  grenade: 40,
  airstrike: 280,
  napalm: 350,
  artilleria: 300,
  dron: 350,
  misilGuiado: 450,
  campoMinas: 250,
  botiquin: 200,
  collector: 150
}

// Mejoras de arma: permanentes, por soldado, tres niveles cada una. Desde el
// 04/12 son LA llave de la campaña (Isidro: «la única forma de poder pasar los
// niveles es mejorando los personajes, hasta que ya no valga con eso y haya que
// buscar alguna estrategia»): con todo al máximo un soldado pega un 75 % más y
// dispara un 36 % más rápido, casi 2,4 veces lo de serie. Antes era un 45 % y un
// 30 %, y la campaña estaba medida sin mejoras: mejorar no hacía falta nunca.
export const MEJORAS = {
  dano: { nombre: 'Daño', paso: 0.25 },
  cadencia: { nombre: 'Cadencia', paso: 0.12 },
  // Para las defensas (27/09): con todo, aguantan un 75 % más.
  vida: { nombre: 'Vida', paso: 0.25 },
  // Para el apoyo: un 12 % menos de espera por nivel (30 s → 19 s con todo).
  recarga: { nombre: 'Recarga', paso: -0.12 }
}

// Qué se le puede mejorar a cada cosa. A los soldados, daño y cadencia, como
// siempre. A las defensas, la vida todas, y el daño las que hacen daño: la
// alambrada (sus púas), la carga (el reventón) y la torreta (sus balas).
// Isidro, 27/09: «sí, tres niveles».
export function pistasMejora (clave) {
  if (SOLDIERS[clave]) return ['dano', 'cadencia']
  // Al apoyo, más efecto (daño, o curación en el botiquín) y menos recarga.
  if (STRIKES[clave]) return ['dano', 'recarga']
  const d = DEFENSES[clave]
  if (!d) return []
  return d.thorns || d.revienta || d.dispara ? ['vida', 'dano'] : ['vida']
}
export const NIVEL_MAX = 3

// El precio de cada nivel sale del precio del soldado: mejorar un mortero cuesta
// lo que cuesta un mortero. El arquero, que es gratis, cuenta como 30.
// (04/12: más baratas, de 3,3 a 2,6 veces el precio por las tres; ahora hacen
// falta para avanzar y hay que poder pagarlas con lo que da la campaña.)
const ESCALERA = [0.4, 0.8, 1.4]
// Las unidades de premio no tienen precio, pero mejorarlas no puede salir por
// lo que cuesta mejorar al arquero: se les pone un precio implícito alto.
const baseMejora = clave => PRECIOS[clave] ?? (PREMIOS_UNIDAD.includes(clave) ? 500 : 30)

const entero = v => {
  const n = Number(v)
  return Number.isFinite(n) ? Math.max(0, Math.floor(n)) : 0
}

function leer () {
  try {
    const txt = localStorage.getItem(CLAVE)
    return txt ? JSON.parse(txt) : null
  } catch {
    return null
  }
}

function guardar (c) {
  try {
    // La hora del guardado decide qué billetes valen al fusionar con la nube.
    localStorage.setItem(CLAVE, JSON.stringify({ ...c, actualizado: Date.now() }))
    dispatchEvent(new Event('alienz-guardado'))
  } catch {
    // Sin almacén (modo privado, lleno): se juega igual, solo que no se guarda.
  }
}

export function cargarCartera () {
  const crudo = leer() ?? {}
  const validas = new Set([...INICIALES, ...Object.keys(PRECIOS), ...PREMIOS_UNIDAD])

  const desbloqueadas = new Set(INICIALES)
  if (Array.isArray(crudo.desbloqueadas)) {
    for (const k of crudo.desbloqueadas) if (validas.has(k)) desbloqueadas.add(k)
  }

  const mejoras = {}
  if (crudo.mejoras && typeof crudo.mejoras === 'object') {
    for (const [k, m] of Object.entries(crudo.mejoras)) {
      if (!validas.has(k) || !m || typeof m !== 'object') continue
      mejoras[k] = {
        dano: Math.min(NIVEL_MAX, entero(m.dano)),
        cadencia: Math.min(NIVEL_MAX, entero(m.cadencia)),
        vida: Math.min(NIVEL_MAX, entero(m.vida)),
        recarga: Math.min(NIVEL_MAX, entero(m.recarga))
      }
    }
  }

  return {
    billetes: entero(crudo.billetes),
    monedas: entero(crudo.monedas),
    desbloqueadas: [...desbloqueadas],
    mejoras,
    // Las cajas del botín (30/09): se guardan aquí hasta que se abren en la
    // tienda. `sinCaja` cuenta las victorias seguidas sin caja: es el seguro.
    cajas: { militar: entero(crudo.cajas?.militar), alien: entero(crudo.cajas?.alien) },
    sinCaja: entero(crudo.sinCaja)
  }
}

export function sumarCaja (tipo, n = 1) {
  const c = cargarCartera()
  if (!(tipo in c.cajas)) return 0
  c.cajas[tipo] += entero(n)
  c.sinCaja = 0
  guardar(c)
  return c.cajas[tipo]
}

// Gasta una caja para abrirla. Falso si no hay.
export function gastarCaja (tipo) {
  const c = cargarCartera()
  if (!c.cajas[tipo]) return false
  c.cajas[tipo]--
  guardar(c)
  return true
}

// Una victoria más sin caja; devuelve cuántas van.
export function victoriaSinCaja () {
  const c = cargarCartera()
  c.sinCaja++
  guardar(c)
  return c.sinCaja
}

export function sumarBilletes (n) {
  const c = cargarCartera()
  c.billetes += entero(n)
  guardar(c)
  return c.billetes
}

export function sumarMonedas (n) {
  const c = cargarCartera()
  c.monedas += entero(n)
  guardar(c)
  return c.monedas
}

// Cambia todas las monedas guardadas que se puedan por billetes. Las que sobran
// —menos de 100— se quedan para la próxima.
export function canjear () {
  const c = cargarCartera()
  const billetes = Math.floor(c.monedas / MONEDAS_POR_DOLAR)
  if (!billetes) return { billetes: 0, monedas: 0 }
  c.monedas -= billetes * MONEDAS_POR_DOLAR
  c.billetes += billetes
  guardar(c)
  return { billetes, monedas: billetes * MONEDAS_POR_DOLAR }
}

export function comprar (clave) {
  const precio = PRECIOS[clave]
  const c = cargarCartera()
  if (precio == null || c.desbloqueadas.includes(clave) || c.billetes < precio) return false
  c.billetes -= precio
  c.desbloqueadas.push(clave)
  guardar(c)
  return true
}

// En el duelo nadie lleva mejoras: gana quien juega mejor, no quien más ha
// jugado. Mientras está puesto, todo soldado sale de nivel cero.
let sinMejoras = false
export function ponerSinMejoras (v) { sinMejoras = !!v }

export function nivelMejora (clave, tipo) {
  if (sinMejoras) return 0
  return cargarCartera().mejoras[clave]?.[tipo] ?? 0
}

// null si ya está al máximo.
export function precioMejora (clave, tipo) {
  const nivel = nivelMejora(clave, tipo)
  return nivel >= NIVEL_MAX ? null : Math.round(baseMejora(clave) * ESCALERA[nivel])
}

export function comprarMejora (clave, tipo) {
  if (!MEJORAS[tipo] || !pistasMejora(clave).includes(tipo)) return false
  const c = cargarCartera()
  if (!c.desbloqueadas.includes(clave)) return false
  const nivel = c.mejoras[clave]?.[tipo] ?? 0
  if (nivel >= NIVEL_MAX) return false
  const precio = Math.round(baseMejora(clave) * ESCALERA[nivel])
  if (c.billetes < precio) return false
  c.billetes -= precio
  c.mejoras[clave] = {
    dano: c.mejoras[clave]?.dano ?? 0,
    cadencia: c.mejoras[clave]?.cadencia ?? 0,
    vida: c.mejoras[clave]?.vida ?? 0,
    recarga: c.mejoras[clave]?.recarga ?? 0,
    [tipo]: nivel + 1
  }
  guardar(c)
  return true
}

// Por cuánto se multiplica el daño o la cadencia de un soldado. 1 si no tiene
// mejoras o si no es un soldado.
export function factorMejora (clave, tipo) {
  const m = MEJORAS[tipo]
  if (!m) return 1
  return 1 + nivelMejora(clave, tipo) * m.paso
}
