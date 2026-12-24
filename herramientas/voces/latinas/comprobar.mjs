// Las voces de acento latino que llevaba el juego hasta el cambio a español de
// España. Isidro, 24/12/2026: «guarda las anteriores voces porque servirán para las
// versiones latinas». Aquí está todo: los audios, el índice de cortes (`indice.json`,
// lo mismo que `src/voces.json`), el texto de cada frase y con qué voz se hizo.
// PARA PONERLAS: copiar `audios/` a `public/voces/` e `indice.json` a `src/voces.json`.
//   node herramientas/voces/latinas/comprobar.mjs   → que no falte nada
import fs from 'node:fs'
import { reparto } from './frases.mjs'
const aqui = new URL('.', import.meta.url)
const indice = JSON.parse(fs.readFileSync(new URL('indice.json', aqui)))
const textos = reparto()
let n = 0; let mal = 0
for (const [quien, { a, f }] of Object.entries(indice)) {
  const archivo = new URL('audios/' + a, aqui)
  const peso = fs.existsSync(archivo) ? fs.statSync(archivo).size : 0
  for (const [momento, cortes] of Object.entries(f)) {
    const dichas = textos[quien]?.frases[momento]?.length
    if (dichas !== cortes.length) { mal++; console.log('No cuadra:', quien, momento, cortes.length, 'audios y', dichas, 'textos') }
    for (const [desde, largo] of cortes) { n++; if (desde + largo > peso) { mal++; console.log('Audio cortado:', quien, momento) } }
  }
}
console.log(`${Object.keys(indice).length} hablantes, ${n} frases, ${mal} fallos`)
