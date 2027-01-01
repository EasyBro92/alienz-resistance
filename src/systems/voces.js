// Las voces: los soldados dicen lo suyo al salir al campo, al tumbar a uno, al
// pedir ayuda y al subir de nivel, y por la radio hablan quien manda (oleadas, la
// base, el final) y quien trae el apoyo (Isidro, 11/10: «sonidos de los
// personajes que hablen en algún momento, que tengan frases recurrentes»).
//
// Es lo único del sonido que NO se hace por código: una frase no se sintetiza
// con osciladores. Las dice `herramientas/voces/montar.mjs` con las voces de
// Windows y aquí llegan en un archivo por hablante (`public/voces/`), con
// `src/voces.json` diciendo en qué byte empieza cada frase. Lo que sí se hace
// aquí es la RADIO —la banda estrecha, la saturación, el chasquido del pulsador
// y la paja de fondo—, que es además lo que le quita a la voz lo que tiene de
// lector de pantalla.
//
// Desde el 01/01/2027, MUY de tarde en tarde (Isidro: «que sea mucho más
// esporádico, que la gente tiene que jugar cientos de partidas, eso haría que
// canse»): entre comentario y comentario de la tropa pasan de uno a dos minutos
// (`DESCANSO`), sea quien sea y diga lo que diga. Solo se salta ese turno lo que
// manda la radio, y también ella calla casi siempre (las `prob` de main.js).
//
// Tres reglas para que no canse:
//   · habla UNO cada vez. Lo que manda más (el final, el jefe, la oleada) corta
//     a quien esté hablando; un comentario se calla si hay alguien al aparato;
//   · cada momento tiene su descanso (`hueco`): nadie celebra cada baja;
//   · nadie repite hasta gastar casi toda su lista, ni de una partida a otra
//     (`memoria-voces.js`), y lo del sueldo sale una de cada diez.
import INDICE from '../voces.json'
import { guionDe, senaDe } from '../personalidad.js'
import { escoger, esDeDinero } from './memoria-voces.js'

// Segundos entre dos comentarios de la tropa, y lo que tarda el primero.
const DESCANSO = [60, 120]
const PRIMERO = [12, 50]
const entre = ([a, b]) => a + Math.random() * (b - a)

// Lo que se decodifica nada más bajar el archivo. Lo demás (charlas, piques, la
// rata) se decodifica cuando se va a decir: a 16 kHz cada frase ocupa unos 130 KB
// de memoria y son cuarenta por soldado; suena una cada medio minuto.
const DE_CHARLA = new Set(['rataVe', 'rataSigue', 'solo', 'grande', 'pique', 'fauna', 'faunaRemate'])

// Cuánto suenan sobre la mezcla. Medido con `guion-voces.mjs`: con 0,8 una frase
// queda entre el fusil y la escopeta (pico a -8 dB); las monedas y los botones
// van unos diez decibelios por debajo.
const NIVEL = 0.8

export function crearVoces (audio, { sexoDe = () => 1 } = {}) {
  let ctx = null
  let salida = null
  let ruido = null
  let volumen = 1
  // Un contexto aparte a 16 kHz, solo para decodificar. `decodeAudioData` deja
  // el sonido a la frecuencia de SU contexto: con el de la partida (48 kHz) cada
  // frase ocuparía el triple de memoria para sonar igual, que la voz ya viene a 16.
  let taller = null
  const paquetes = new Map()        // hablante → { frases, promesa }
  const dinero = new Map()          // hablante → las frases suyas que hablan del sueldo
  let turno = 0                     // hasta cuándo no comenta nadie de la tropa
  const ultimo = {}                 // momento → cuándo sonó por última vez
  let hablando = null               // { hasta, prioridad, corte }
  let enCola = null
  const dichas = []                 // las últimas, para las pruebas

  function enchufar () {
    if (ctx) return true
    try {
      const e = audio.enchufe()
      ctx = e.ctx
      ruido = e.ruido
      salida = ctx.createGain()
      salida.gain.value = NIVEL * volumen
      salida.connect(e.master)
      try {
        const Taller = window.OfflineAudioContext || window.webkitOfflineAudioContext
        taller = new Taller(1, 1, 16000)
      } catch { taller = null }
      return true
    } catch { return false }
  }

  // Quién es en el reparto: las cinco de la caja y la radio, por su nombre; los
  // soldados de la tienda, con la voz de chica o de chico que lleven puesta.
  // Duke va con la clave de Ada, pero es un hombre: su voz es `ada-m`.
  const hablante = clave => (INDICE[clave] && clave !== 'ada' ? clave : `${clave}-${sexoDe(clave) ? 'm' : 'f'}`)

  const decodificar = bytes => new Promise((resolve, reject) => {
    const c = taller ?? ctx
    // Las dos formas: la de promesa y la antigua de Safari, con funciones.
    const p = c.decodeAudioData(bytes, resolve, reject)
    p?.then?.(resolve, reject)
  })

  // El MP3 deja unas centésimas de silencio delante: se salta, que la frase
  // tiene que caer cuando pasa lo que cuenta.
  function medir (buf) {
    const d = buf.getChannelData(0)
    let a = 0
    while (a < d.length && Math.abs(d[a]) < 0.02) a++
    let b = d.length - 1
    while (b > a && Math.abs(d[b]) < 0.02) b--
    const desde = Math.max(0, a / buf.sampleRate - 0.01)
    return { buf, desde, dura: Math.max(0.1, (b - a) / buf.sampleRate + 0.05) }
  }

  function cargar (quien) {
    const ficha = INDICE[quien]
    if (!ficha) return Promise.resolve(null)
    let p = paquetes.get(quien)
    if (p) return p.promesa
    p = { frases: null }
    paquetes.set(quien, p)
    p.promesa = (async () => {
      const todo = await (await fetch('voces/' + ficha.a)).arrayBuffer()
      const frases = {}
      for (const [momento, lista] of Object.entries(ficha.f)) {
        frases[momento] = []
        for (const [desde, largo] of lista) {
          const bytes = todo.slice(desde, desde + largo)
          frases[momento].push(DE_CHARLA.has(momento) ? { bytes } : medir(await decodificar(bytes)))
        }
      }
      p.frases = frases
      return frases
    })().catch(() => { paquetes.delete(quien); return null })   // sin red: se queda callado y lo reintenta otra vez
    return p.promesa
  }

  // La saturación de la radio: una curva que redondea los picos.
  const curvas = new Map()
  function curva (empuje) {
    if (!curvas.has(empuje)) {
      const c = new Float32Array(257)
      for (let i = 0; i < 257; i++) c[i] = Math.tanh((i / 128 - 1) * empuje) / Math.tanh(empuje)
      curvas.set(empuje, c)
    }
    return curvas.get(empuje)
  }

  // Un chasquido del pulsador: ruido cortísimo que se apaga.
  function chasquido (t, fuerza, destino) {
    const src = ctx.createBufferSource()
    src.buffer = ruido
    const f = ctx.createBiquadFilter()
    f.type = 'bandpass'; f.frequency.value = 1800; f.Q.value = 0.7
    const g = ctx.createGain()
    g.gain.setValueAtTime(fuerza, t)
    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.05)
    src.connect(f).connect(g).connect(destino)
    src.start(t, Math.random() * 1.5, 0.07)
  }

  // `radio` dice cuánta: 1 la de quien habla desde lejos (el mando, el piloto),
  // con su paja de fondo y sus dos chasquidos; 0,5 la del casco de un soldado
  // que está ahí mismo, más abierta, sin paja y colocada en su lado del campo.
  function sonar (frase, { x = 0, radio = 1 }) {
    const lejos = radio > 0.75
    const t = ctx.currentTime + 0.03
    const entra = t + (lejos ? 0.05 : 0.02)
    const fin = entra + frase.dura

    const corte = ctx.createGain()
    let destino = salida
    if (ctx.createStereoPanner) {
      const pan = ctx.createStereoPanner()
      pan.pan.value = lejos ? 0 : Math.max(-0.6, Math.min(0.6, x))
      pan.connect(salida)
      destino = pan
    }
    corte.connect(destino)

    const src = ctx.createBufferSource()
    src.buffer = frase.buf
    // Ninguna vez suena idéntica a la anterior.
    src.playbackRate.value = 0.975 + Math.random() * 0.05
    const alto = ctx.createBiquadFilter()
    alto.type = 'highpass'; alto.frequency.value = lejos ? 430 : 260
    const bajo = ctx.createBiquadFilter()
    bajo.type = 'lowpass'; bajo.frequency.value = lejos ? 2900 : 3700
    const sat = ctx.createWaveShaper()
    sat.curve = curva(lejos ? 2.6 : 1.5)
    const nivel = ctx.createGain()
    nivel.gain.value = lejos ? 0.8 : 0.95
    src.connect(alto).connect(bajo).connect(sat).connect(nivel).connect(corte)
    src.start(entra, frase.desde)

    chasquido(t, lejos ? 0.22 : 0.1, corte)
    if (lejos) {
      chasquido(fin, 0.2, corte)
      const paja = ctx.createBufferSource()
      paja.buffer = ruido
      const f = ctx.createBiquadFilter()
      f.type = 'bandpass'; f.frequency.value = 2200; f.Q.value = 0.5
      const g = ctx.createGain()
      g.gain.value = 0.02
      paja.connect(f).connect(g).connect(corte)
      // En bucle: el trozo de ruido dura dos segundos y hay frases más largas.
      paja.loop = true
      paja.start(t, Math.random())
      paja.stop(fin + 0.04)
    }
    return { hasta: fin + 0.25, corte, src }
  }

  function callar () {
    if (!hablando) return
    const t = ctx.currentTime
    hablando.corte.gain.setTargetAtTime(0, t, 0.025)
    try { hablando.src.stop(t + 0.15) } catch { /* ya había acabado */ }
    hablando = null
  }

  // Las frases de `quien` que van de dinero, por «momento|número». Se buscan por el
  // texto, que es como las guarda el índice.
  function deDinero (quien, clave) {
    if (!dinero.has(quien)) {
      const s = new Set()
      if (clave) {
        for (const textos of Object.values(guionDe(clave))) {
          for (const t of textos) if (esDeDinero(t) && INDICE[quien].t?.[senaDe(t)]) s.add(INDICE[quien].t[senaDe(t)].join('|'))
        }
      }
      // La radio no lleva textos en el índice: «a ganarse el sueldo» es la tercera
      // de `inicio` y «nos vamos al paro», la segunda de `apurada`.
      if (quien === 'mando') { s.add('inicio|2'); s.add('apurada|1') }
      dinero.set(quien, s)
    }
    return dinero.get(quien)
  }

  // Alguien dice algo. Devuelve si ha llegado a sonar.
  //   prioridad  3 manda (corta a los demás y, si hay otro 3 hablando, espera su turno),
  //              2 un soldado que sale o pide ayuda, 1 un comentario
  //   hueco      segundos mínimos desde la última vez que sonó este mismo momento
  //   prob       de cada cuántas veces lo dice
  //   cola       si hay alguien hablando, espera a que acabe en vez de callarse
  //              (un sitio solo: el aviso de una forma nueva llega justo cuando
  //              se está cantando la oleada, y si no, no sonaría nunca)
  //   tropa      la clave del soldado que comenta: espera su turno (`DESCANSO`)
  function decir (quien, momento, { x = 0, prioridad = 1, hueco = 0, prob = 1, radio = 1, cola = false, tropa = null } = {}) {
    const ficha = INDICE[quien]
    if (!ficha?.f[momento] || audio.muted || volumen <= 0) return false
    if (prob < 1 && Math.random() > prob) return false
    if (!enchufar() || ctx.state !== 'running') return false
    const t = ctx.currentTime
    if (t - (ultimo[momento] ?? -99) < hueco) return false
    if (tropa && t < turno) return false
    const p = paquetes.get(quien)
    if (!p?.frases) { cargar(quien); return false }      // aún bajando: esta vez se queda callado
    if (hablando && t < hablando.hasta) {
      if (prioridad < 3 || hablando.prioridad >= 3) {
        // Dos avisos del mando seguidos: el segundo espera a que acabe el primero.
        if ((prioridad >= 3 || cola) && !enCola) {
          enCola = setTimeout(() => { enCola = null; decir(quien, momento, { x, prioridad, hueco, radio }) }, (hablando.hasta - t) * 1000 + 60)
        }
        return false
      }
      callar()
    }
    const lista = p.frases[momento]
    const caras = deDinero(quien, tropa)
    const i = escoger(quien + '|' + momento, lista.length, n => caras.has(momento + '|' + n))
    hablando = { ...sonar(lista[i], { x, radio }), prioridad }
    ultimo[momento] = t
    if (tropa) turno = t + entre(DESCANSO)
    dichas.push({ t: +t.toFixed(2), quien, momento, i, dura: +lista[i].dura.toFixed(2) })
    if (dichas.length > 80) dichas.shift()
    audio.agachar(lista[i].dura + 0.15)
    return true
  }

  // Una frase concreta, la misma que sale escrita en el bocadillo. Devuelve los
  // segundos que dura, o 0 si no está grabada, no hay sonido o ya habla alguien
  // (entonces se queda solo escrita).
  async function frase (clave, texto, { x = 0 } = {}) {
    const quien = hablante(clave)
    const donde = INDICE[quien]?.t?.[senaDe(texto)]
    if (!donde || audio.muted || volumen <= 0 || !enchufar() || ctx.state !== 'running') return 0
    const [momento, i] = donde
    const ocupado = () => hablando && ctx.currentTime < hablando.hasta
    if (ocupado()) return 0
    const f = (await cargar(quien))?.[momento]?.[i]
    if (!f) return 0
    // `decodeAudioData` se queda con los bytes que le dan: se le da una copia.
    let lista
    try { lista = f.buf ? f : medir(await decodificar(f.bytes.slice(0))) } catch { return 0 }
    if (ocupado()) return 0                       // mientras se preparaba, habló otro
    hablando = { ...sonar(lista, { x, radio: 0.5 }), prioridad: 1 }
    turno = ctx.currentTime + entre(DESCANSO)
    dichas.push({ t: +ctx.currentTime.toFixed(2), quien, momento, i, dura: +lista.dura.toFixed(2) })
    if (dichas.length > 80) dichas.shift()
    audio.agachar(lista.dura + 0.15)
    return lista.dura
  }

  return {
    decir,
    frase,
    // Quien no puede hablar en alto: sin voz grabada o con el sonido quitado.
    mudo: clave => !INDICE[hablante(clave)] || audio.muted || volumen <= 0,
    // Un soldado, por su clave de unidad (`rifle`, `jill`…): con su voz y por la
    // radio de su casco.
    soldado: (clave, momento, opciones = {}) => decir(hablante(clave), momento, { radio: 0.5, tropa: clave, ...opciones }),
    // Si a la tropa le toca callar todavía (lo miran las charlas antes de empezar).
    descansan: () => !!ctx && ctx.currentTime < turno,
    // Empieza una partida: el primer comentario tampoco llega enseguida.
    empezar () { turno = (ctx?.currentTime ?? 0) + entre(PRIMERO) },
    // Lo mismo fuera de una partida (la tienda), donde su archivo aún no ha
    // bajado: lo trae y entonces habla.
    async presentar (clave, momento = 'sale') {
      if (!enchufar()) return false
      await cargar(hablante(clave))
      return decir(hablante(clave), momento, { radio: 0.5, prioridad: 3 })
    },
    // Quien manda y quien trae el apoyo: por la radio de verdad.
    mando: (momento, opciones = {}) => decir('mando', momento, { prioridad: 3, ...opciones }),
    apoyo: (momento, opciones = {}) => decir('apoyo', momento, { prioridad: 2, ...opciones }),
    // Bajar ya los archivos de quien puede hablar en esta partida, de uno en uno
    // (son 40 KB cada uno): así la primera frase de cada cual no se pierde.
    async precargar (claves) {
      if (!enchufar()) return
      for (const c of ['mando', 'apoyo', ...claves]) await cargar(INDICE[c] ? c : hablante(c))
    },
    callar,
    setVolumen (v) {
      volumen = Math.max(0, Math.min(1, v))
      if (salida) salida.gain.value = NIVEL * volumen
    },
    // Para las pruebas: qué hay cargado y si alguien habla.
    estado: () => ({
      cargados: [...paquetes].filter(([, p]) => p.frases).map(([q]) => q),
      hablando: !!hablando && ctx.currentTime < hablando.hasta,
      dichas: [...dichas],
      taller: taller?.sampleRate ?? null
    })
  }
}
