// Las voces dichas por ElevenLabs (Isidro, 04/12: «usa las voces pero créalas
// con ElevenLabs»). Piper sonaba a lector de pantalla por mucha radio que se le
// pusiera; ElevenLabs actúa la frase, que es lo que piden unas frases gamberras.
//
//   node herramientas/voces/eleven.mjs saldo
//       lo que queda en la cuenta (cada letra dicha gasta un crédito; las 251
//       frases son unas 6.600 letras)
//   node herramientas/voces/eleven.mjs buscar [--genero male|female] [--acento mexican] [--texto "voz grave"]
//       voces en castellano de la biblioteca, con su id y la muestra para oírla
//   node herramientas/voces/eleven.mjs mias
//       las voces que ya hay en la cuenta (las de la biblioteca hay que añadirlas
//       antes de usarlas: `añadir <id_publico> <id_voz> <nombre>`)
//
// Quién habla con qué voz está en `VOCES_ELEVEN` de frases.mjs; lo dice
// `montar.mjs --eleven`, que deja los .wav en `crudo/` como los de Piper.
//
// LA CLAVE: `ELEVENLABS_API_KEY` en el entorno (en la nube, un secreto del
// entorno) o en `.env.local` de la raíz, que no va a git. Nunca en el código.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const aqui = path.dirname(fileURLToPath(import.meta.url))
const raiz = path.resolve(aqui, '../..')
const API = 'https://api.elevenlabs.io'

// El modelo: multilingüe v2 habla castellano con su acento y es el más estable;
// `--modelo eleven_v3` actúa más (gritos, risas) pero a veces se inventa cosas.
export const MODELO = (() => {
  const i = process.argv.indexOf('--modelo')
  return i > 0 ? process.argv[i + 1] : 'eleven_multilingual_v2'
})()

// Lo que llega es PCM a 24 kHz; `montar.mjs` lo baja a 16 kHz como los de Piper.
const HZ = 24000

export function clave () {
  if (process.env.ELEVENLABS_API_KEY) return process.env.ELEVENLABS_API_KEY.trim()
  try {
    const linea = fs.readFileSync(path.join(raiz, '.env.local'), 'utf8').split(/\r?\n/).find(l => /^\s*ELEVENLABS_API_KEY\s*=/.test(l))
    if (linea) return linea.split('=').slice(1).join('=').trim().replace(/^["']|["']$/g, '')
  } catch { /* sin archivo */ }
  throw new Error('Falta la clave: ELEVENLABS_API_KEY en el entorno o en .env.local')
}

async function pedir (ruta, opciones = {}) {
  const r = await fetch(API + ruta, { ...opciones, headers: { 'xi-api-key': clave(), 'content-type': 'application/json', ...opciones.headers } })
  if (!r.ok) throw new Error(`ElevenLabs ${r.status} en ${ruta}: ${(await r.text()).slice(0, 300)}`)
  return r
}

// PCM de 16 bits → .wav, para que `leerWav` lo trate como cualquier otro.
function aWav (pcm, hz) {
  const c = Buffer.alloc(44)
  c.write('RIFF', 0); c.writeUInt32LE(36 + pcm.length, 4); c.write('WAVE', 8)
  c.write('fmt ', 12); c.writeUInt32LE(16, 16); c.writeUInt16LE(1, 20); c.writeUInt16LE(1, 22)
  c.writeUInt32LE(hz, 24); c.writeUInt32LE(hz * 2, 28); c.writeUInt16LE(2, 32); c.writeUInt16LE(16, 34)
  c.write('data', 36); c.writeUInt32LE(pcm.length, 40)
  return Buffer.concat([c, pcm])
}

// Una frase → un .wav. `voz` es la ficha de VOCES_ELEVEN: id y cómo la actúa.
// Con reintentos: si se piden muchas seguidas la API contesta 429 un rato.
export async function decir (texto, voz, salida) {
  const cuerpo = {
    text: texto,
    model_id: MODELO,
    voice_settings: {
      stability: voz.estabilidad ?? 0.4, // más bajo: más teatral y menos parejo
      similarity_boost: voz.parecido ?? 0.8,
      style: voz.estilo ?? 0.35, // cuánto exagera
      use_speaker_boost: true,
      speed: voz.velocidad ?? 1.05 // frases de radio: algo deprisa
    }
  }
  for (let intento = 0; ; intento++) {
    try {
      const r = await pedir(`/v1/text-to-speech/${voz.id}?output_format=pcm_${HZ}`, { method: 'POST', body: JSON.stringify(cuerpo) })
      fs.writeFileSync(salida, aWav(Buffer.from(await r.arrayBuffer()), HZ))
      return
    } catch (e) {
      if (intento >= 4 || !/ 429 | 5\d\d /.test(e.message)) throw e
      await new Promise(resolve => setTimeout(resolve, 2000 * 2 ** intento))
    }
  }
}

// --- desde la línea de órdenes ------------------------------------------------------
const opcion = n => { const i = process.argv.indexOf(n); return i > 0 ? process.argv[i + 1] : null }

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const orden = process.argv[2]
  if (orden === 'saldo') {
    const s = await (await pedir('/v1/user/subscription')).json()
    console.log(`${s.tier}: ${s.character_count} de ${s.character_limit} letras gastadas este mes`)
  } else if (orden === 'buscar') {
    const q = new URLSearchParams({ language: 'es', page_size: '30', sort: 'trending' })
    if (opcion('--genero')) q.set('gender', opcion('--genero'))
    if (opcion('--acento')) q.set('accent', opcion('--acento'))
    if (opcion('--texto')) q.set('search', opcion('--texto'))
    const { voices } = await (await pedir('/v1/shared-voices?' + q)).json()
    for (const v of voices) console.log([v.public_owner_id, v.voice_id, v.name, v.gender, v.age, v.accent, v.use_case, (v.description ?? '').slice(0, 80), v.preview_url].join(' | '))
  } else if (orden === 'mias') {
    const { voices } = await (await pedir('/v1/voices')).json()
    for (const v of voices) console.log([v.voice_id, v.name, v.category, JSON.stringify(v.labels)].join(' | '))
  } else if (orden === 'añadir' || orden === 'anadir') {
    const [, , , publico, id, nombre] = process.argv
    const r = await (await pedir(`/v1/voices/add/${publico}/${id}`, { method: 'POST', body: JSON.stringify({ new_name: nombre }) })).json()
    console.log('añadida:', r.voice_id)
  } else if (orden === 'probar') {
    // node eleven.mjs probar <id_voz> "texto": deja vistas/eleven-prueba.wav
    const salida = path.join(raiz, 'vistas/eleven-prueba.wav')
    fs.mkdirSync(path.dirname(salida), { recursive: true })
    await decir(process.argv[4], { id: process.argv[3] }, salida)
    console.log('en', salida)
  } else {
    console.log('órdenes: saldo · buscar · mias · añadir · probar')
  }
}
