// Las voces con ElevenLabs (Isidro, 04/12/2026: «sobre todo las voces, quiero que
// las hagas con ElevenLabs»). Piper sonaba a lector; esto suena a persona.
//
// Hace falta su clave en `.env.local`, en una línea `ELEVENLABS_API_KEY=…` (nunca
// en el chat ni en git). Sin clave, `montar.mjs` sigue con Piper como siempre.
//
// Cuánto gasta: todas las frases juntas son unas 6.700 letras y el plan gratis da
// 10.000 al mes. Cada frase se pide UNA vez: el .wav se queda en `crudo/` con la
// huella de voz + texto, y montar otra vez no vuelve a pedir nada que ya esté.
//
// El plan gratis pide nombrar a ElevenLabs (va en Créditos) y no deja vender lo
// que se hace con él: el juego es gratis, así que vale.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
const API = 'https://api.elevenlabs.io/v1'
// El modelo. Con multilingual_v2 Isidro dijo «me gustan, pero parece que las
// estén leyendo, las quiero más naturales» (04/12): v3 actúa, no lee.
export const MODELO = 'eleven_v3'

export function claveElevenLabs () {
  const ruta = path.join(raiz, '.env.local')
  if (!fs.existsSync(ruta)) return null
  const linea = fs.readFileSync(ruta, 'utf8').split(/\r?\n/).find(l => /^\s*ELEVENLABS_API_KEY\s*=/.test(l))
  const clave = linea?.split('=').slice(1).join('=').trim().replace(/^["']|["']$/g, '')
  return clave || null
}

async function pedir (clave, ruta, opciones = {}) {
  for (let intento = 0; ; intento++) {
    const r = await fetch(API + ruta, { ...opciones, headers: { 'xi-api-key': clave, ...(opciones.headers || {}) } })
    // Demasiadas a la vez: el plan gratis deja dos. Esperar y repetir.
    if (r.status === 429 && intento < 6) { await new Promise(ok => setTimeout(ok, 1500 * (intento + 1))); continue }
    if (!r.ok) {
      const texto = (await r.text()).slice(0, 300)
      const porque = r.status === 401
        ? 'la clave no vale (¿copiada entera?)'
        : /quota|credits|limit/i.test(texto) ? 'se acabaron las letras del mes' : `error ${r.status}`
      throw new Error(`ElevenLabs: ${porque} · ${texto}`)
    }
    return r
  }
}

// Las voces que tiene su cuenta: las de serie y las que haya añadido él. Primero
// las que digan que hablan castellano (si añade alguna de España de la
// biblioteca, se usa antes que las de serie, que son inglesas hablando español).
export async function vocesElevenLabs (clave) {
  const r = await pedir(clave, '/voices')
  // El plan gratis solo deja usar por la API las voces de serie («premade»): las
  // de la biblioteca dan 402 (lo probé el 04/12 con José, de España). Con un plan
  // de pago, `ELEVENLABS_DE_PAGO=1` en .env.local las deja entrar.
  const dePago = /^\s*ELEVENLABS_DE_PAGO\s*=\s*1/m.test(fs.readFileSync(path.join(raiz, '.env.local'), 'utf8'))
  const voices = (await r.json()).voices.filter(v => dePago || v.category === 'premade')
  const hablaEspanol = v => /spanish|español|castil|mexic|latin/i.test(JSON.stringify(v.labels || {}) + ' ' + (v.name || '') + ' ' + (v.description || ''))
  const genero = v => (v.labels?.gender || '').toLowerCase()
  const orden = (a, b) => (hablaEspanol(b) - hablaEspanol(a)) || a.name.localeCompare(b.name)
  return {
    chica: voices.filter(v => genero(v) === 'female').sort(orden),
    chico: voices.filter(v => genero(v) === 'male').sort(orden)
  }
}

// A cada hablante su voz, sin repetir hasta que no queden. Si hay que repetir,
// la segunda vez va un poco más aguda o más grave para que no sea la misma
// persona (lo mismo que se hacía con Piper, pero mucho más suave).
export function repartirVoces (hablantes, voces) {
  const usadas = { chica: 0, chico: 0 }
  const res = {}
  for (const { quien, chica } of hablantes) {
    const lista = voces[chica ? 'chica' : 'chico']
    if (!lista.length) throw new Error(`ElevenLabs: la cuenta no tiene voces de ${chica ? 'mujer' : 'hombre'}`)
    const n = usadas[chica ? 'chica' : 'chico']++
    const vuelta = Math.floor(n / lista.length)
    res[quien] = { voz: lista[n % lista.length], tono: [0, 6, -6, 10, -10][vuelta % 5] }
  }
  return res
}

// Una frase a un .wav de 16 kHz (lo que espera el resto de `montar.mjs`).
// `ritmo` es el mismo % de antes; ElevenLabs deja de 0,7 a 1,2.
export async function decirElevenLabs (clave, vozId, texto, ritmo, salida) {
  const velocidad = Math.min(1.15, Math.max(0.9, 1 + ritmo / 200))
  const r = await pedir(clave, `/text-to-speech/${vozId}?output_format=pcm_16000`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'audio/pcm' },
    body: JSON.stringify({
      text: texto,
      model_id: MODELO,
      // v3 solo entiende tres estabilidades: 0 «creativa», 0,5 «natural», 1 «robusta».
      // Con «natural» Isidro: «siguen siendo como si fueran falsas, les falta energía,
      // como si estuvieran en el campo de batalla». Creativa: la que más actúa. El ritmo, en v3,
      // lo pone él según lo que dice; `speed` no lo usa.
      voice_settings: MODELO === 'eleven_v3' ? { stability: 0 } : { stability: 0.38, similarity_boost: 0.8, style: 0.35, use_speaker_boost: true, speed: velocidad }
    })
  })
  const pcm = Buffer.from(await r.arrayBuffer())
  const cabeza = Buffer.alloc(44)
  cabeza.write('RIFF', 0); cabeza.writeUInt32LE(36 + pcm.length, 4); cabeza.write('WAVE', 8)
  cabeza.write('fmt ', 12); cabeza.writeUInt32LE(16, 16); cabeza.writeUInt16LE(1, 20); cabeza.writeUInt16LE(1, 22)
  cabeza.writeUInt32LE(16000, 24); cabeza.writeUInt32LE(32000, 28); cabeza.writeUInt16LE(2, 32); cabeza.writeUInt16LE(16, 34)
  cabeza.write('data', 36); cabeza.writeUInt32LE(pcm.length, 40)
  fs.writeFileSync(salida, Buffer.concat([cabeza, pcm]))
}

// Cómo se dice cada frase: v3 entiende acotaciones entre corchetes (en inglés,
// que es como mejor las coge) y no las pronuncia. Cuentan como letras, así que
// una palabra y basta. Duke y la Ballestera van a su aire: secos, nunca gritando.
const COMO = {
  sale: '[shouting]', baja: '[excited]', herido: '[panicked]', mejora: '[excited]',
  inicio: '[commanding]', oleada: '[shouting]', ultima: '[shouting]', jefe: '[panicked]', grande: '[shouting]',
  nuevo: '[surprised]', base: '[panicked]', apurada: '[panicked]', caido: '[urgent]', asalto: '[shouting]',
  victoria: '[cheering]', derrota: '[urgent]'
}
export function actuar (quien, momento, texto) {
  if (quien === 'ada-m' || quien === 'ballestera') return texto       // Duke y la Ballestera no gritan nunca
  if (quien === 'apoyo') return '[shouting] ' + texto
  return (COMO[momento] ? COMO[momento] + ' ' : '') + texto
}
