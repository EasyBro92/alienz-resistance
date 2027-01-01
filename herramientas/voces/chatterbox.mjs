// Las voces de ahora: Chatterbox (licencia MIT, afinado con castellano de España),
// que ACTÚA la frase en vez de leerla (Isidro, 24/12/2026: «las voces parecen
// leídas, quiero que sean naturales, sacadas de situaciones de combate»; el 25/12:
// «grábalas todas las que hagan falta»).
//
//   node herramientas/voces/chatterbox.mjs bases    hace la voz base de cada uno
//   node herramientas/voces/chatterbox.mjs guion    deja en _voces-ia/guion.json lo que falta por grabar
//   node herramientas/voces/chatterbox.mjs repasar  lo que medir-juego.py da por malo pasa a otra
//                                                  toma; tras cuatro, se queda la menos mala
//
// Va en `Apps de claude/_voces-ia/` (4 GB, fuera del juego y de git): graba.py lo
// dice todo solo con el procesador, unos 15 s por frase.
//
// LA VOZ BASE. Imita la voz que se le da en diez segundos de muestra. Aquí esa
// muestra la dice Piper (o es la de ejemplo de Chatterbox) y se remuestrea para que
// sea otra persona. Cada uno lleva dos, con la misma voz: una tranquila y otra
// agitada. Lo fuerte que sale un grito depende más de lo agitada que esté la muestra
// que del mando de emoción.
import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { reparto, VOCES_PIPER, comoSuena } from './frases.mjs'
import { EJECUTABLE, modeloDe, entornoPiper } from './bajar-piper.mjs'

const aqui = path.dirname(fileURLToPath(import.meta.url))
export const TALLER = path.resolve(aqui, '../../../_voces-ia')
export const TOMAS = path.join(TALLER, 'juego')
const SEMILLAS = path.join(aqui, 'tomas.json')      // frase → qué toma vale, si no es la primera
export const elegida = fs.existsSync(SEMILLAS) ? JSON.parse(fs.readFileSync(SEMILLAS)) : {}

// [voz de partida, tamaño (menos de 1: más grave y corpulento), prisa, cuánto se altera]
export const BASES = {
  ada: ['dave', 0.76, 1.02, 0.6], capitan: ['dave', 0.86, 1.12, 1], rifle: ['dave', 1, 1.1, 1], apoyo: ['dave', 1.11, 1.12, 0.9],
  shotgun: ['sharM', 0.86, 1.14, 1.1], mortar: ['sharM', 0.98, 1, 0.9], flamer: ['sharM', 1.1, 1.12, 1.1],
  mando: ['carlfm', 0.84, 1.12, 1], archer: ['carlfm', 0.97, 1.06, 0.95], gunner: ['carlfm', 1.1, 1.14, 1.2],
  ballestera: ['sharF', 0.84, 1, 0.55], jill: ['sharF', 0.98, 1.12, 0.85], misil: ['sharF', 1.08, 1.16, 1.2], claire: ['sharF', 1.18, 1.12, 1.1],
  sheva: ['sharF', 0.92, 0.96, 0.6], sniper: ['f1', 0.96, 1, 0.6], rebecca: ['f1', 1.13, 1.06, 0.95]
}
// Cuánta emoción lleva cada momento, antes de lo que se altere cada cual.
const EMOCION = {
  sale: 0.95, baja: 1.15, herido: 1.35, mejora: 0.8, rataVe: 0.85, rataSigue: 0.75, solo: 0.6, grande: 1.1, pique: 0.75, fauna: 0.85, faunaRemate: 0.75,
  inicio: 0.9, oleada: 1.2, ultima: 1.2, jefe: 1.3, nuevo: 0.9, base: 1.35, apurada: 1.4, caido: 1.2, asalto: 1.35, victoria: 1.2, derrota: 1.1
}
export const claveDe = quien => quien === 'ada-m' ? 'ada' : quien

export function lineasIA () {
  const l = []
  for (const [quien, { frases }] of Object.entries(reparto())) {
    const k = claveDe(quien); const [voz, tam, prisa, nervio] = BASES[k]
    for (const [momento, lista] of Object.entries(frases)) {
      lista.forEach((texto, i) => {
        // En mayúsculas deletrea; y no sabe qué hacer con unos puntos suspensivos delante.
        const dicho = comoSuena(texto).replace(/\p{Lu}{2,}/gu, p => p[0] + p.slice(1).toLowerCase()).replace(/^\.\.\.\s*/, '')
        const grita = dicho.includes('!')
        const emocion = +((EMOCION[momento] ?? 1) * nervio * (grita ? 1.1 : 0.75)).toFixed(2)
        const id = quien + '-' + crypto.createHash('sha1').update([voz, tam, prisa, emocion, grita, dicho].join('|')).digest('hex').slice(0, 10)
        l.push({ id, quien, momento, i, original: texto, ref: `refs/juego/${k}-${grita ? 'grito' : 'calma'}.wav`, texto: dicho, emocion, cfg: grita ? 0.32 : 0.4, temp: grita ? 0.85 : 0.8, semillas: [elegida[id] ?? 1] })
      })
    }
  }
  return l
}
export const tomaDe = l => path.join(TOMAS, `${l.id}-${elegida[l.id] ?? 1}.wav`)

const MUESTRA = {
  grito: '¡Cuidado, cuidado, que vienen! ¡Todos a cubierto, vamos, vamos! ¡Disparad ya! ¡No los dejéis pasar! ¡A la izquierda, he dicho a la izquierda! ¡Aguantad!',
  calma: 'Vale, tranquilos. Ya ha pasado. Yo creo que por aquí no viene nadie más, pero no os fiéis. ¿Alguien tiene agua? Venga, descansamos un momento y seguimos.'
}
if (process.argv[2] === 'bases') {
  const crudas = path.join(TALLER, 'refs/crudas'); fs.mkdirSync(crudas, { recursive: true })
  for (const n of ['dave', 'sharM', 'carlfm', 'sharF']) {
    const v = VOCES_PIPER[n]
    const entrada = Object.entries(MUESTRA).map(([c, text]) => JSON.stringify({ text, ...(v.hablante != null ? { speaker_id: v.hablante } : {}), output_file: path.join(crudas, `${n}-${c}.wav`) })).join('\n') + '\n'
    const r = spawnSync(EJECUTABLE, ['--model', modeloDe(v.modelo), '--json-input', '--noise_scale', '0.9', '--noise_w', '1', '--quiet'], { env: entornoPiper(), input: Buffer.from(entrada, 'utf8') })
    if (r.status !== 0) throw new Error(`Piper falla con ${n}: ${r.stderr}`)
  }
  fs.writeFileSync(path.join(TALLER, 'bases.json'), JSON.stringify(BASES))
  const r = spawnSync(path.join(TALLER, 'entorno/Scripts/python.exe'), ['-I', path.join(TALLER, 'refs-juego.py')], { cwd: TALLER, encoding: 'utf8' })
  console.log(r.stdout, r.status ? r.stderr : '')
} else if (process.argv[2] === 'repasar') {
  // medidas.json: [{ id, s, falta }], con `falta` a 0 si la toma está bien.
  const memoria = path.join(TALLER, 'intentos.json')
  const van = fs.existsSync(memoria) ? JSON.parse(fs.readFileSync(memoria)) : {}
  for (const m of JSON.parse(fs.readFileSync(path.join(TALLER, 'medidas.json')))) (van[m.id] ??= {})[m.s] = m.falta
  let otra = 0; let rendidas = 0
  for (const [id, notas] of Object.entries(van)) {
    const [mejor, nota] = Object.entries(notas).sort((a, b) => a[1] - b[1])[0]
    let s = +mejor
    if (nota > 0) { if (Object.keys(notas).length < 4) { s = Math.max(...Object.keys(notas).map(Number)) + 1; otra++ } else rendidas++ }
    if (s === 1) delete elegida[id]; else elegida[id] = s
  }
  const vivas = new Set(lineasIA().map(l => l.id))
  fs.writeFileSync(memoria, JSON.stringify(van))
  fs.writeFileSync(SEMILLAS, JSON.stringify(Object.fromEntries(Object.entries(elegida).filter(([id]) => vivas.has(id)).sort())) + '\n')
  console.log(otra, 'a repetir ·', rendidas, 'se quedan con la menos mala')
} else if (process.argv[2] === 'guion') {
  fs.writeFileSync(path.join(TALLER, 'guion-todo.json'), JSON.stringify(lineasIA()))
  let l = lineasIA().filter(f => !fs.existsSync(tomaDe(f)))
  if (process.argv[3] === 'piloto') {
    const vistas = new Set()
    l = l.filter(f => { const c = f.ref; if (vistas.has(c) || f.texto.length < 24) return false; vistas.add(c); return true })
  }
  fs.writeFileSync(path.join(TALLER, 'guion.json'), JSON.stringify(l))
  console.log(l.length, 'frases por grabar')
}
