// Comprime un .glb con meshopt (gltfpack) para que baje antes, sin tocar lo que
// se ve.
//
// 04/12/2026, Isidro: «hazlo más ligero para que cargue más rápido, sin perder
// calidad». Los soldados de Meshy iban ENTEROS (31.000 triángulos, unos 3 MB,
// casi todo geometría: 49.000 vértices × 68 bytes en coma flotante) porque
// reducirles triángulos con `simplificar.mjs` abría manchas en la cara y la ropa
// (18/10). Esto no quita ni un triángulo: guarda los MISMOS vértices con menos
// bits (normales a 12, pesos a 8) y los comprime con el códec de meshopt, que
// el juego descomprime al cargar (`setMeshoptDecoder` en cada GLTFLoader).
// Posición y UV siguen en coma flotante (`-vpf -vtf`), y comprimidas pesan lo
// mismo: la UV cuantizada dejaba la piel de los alienz a manchas, y la posición
// cuantizada le pone una escala al nodo, con lo que la estatua de Sherry (que
// copia la geometría a otra malla) desaparecía. Comprobado con la carta de la
// tienda y con `guion-gestos.mjs`: no se aprecia diferencia. Valeria: 3,7 MB →
// 1,0 MB (con el gzip de GitHub Pages, 1,85 → 0,93 por la red).
//
// Lo que se conserva a propósito:
//   -kn  los nodos con nombre (los huesos: el juego los busca por nombre)
//   -km  los materiales con nombre (el juego busca `brillo-*`, `agua-*`…)
//   -ke  los extras
//   -af 0  las animaciones sin remuestrear; giros a 16 bits y traslaciones a 24
//
//   node herramientas/comprimir-glb.mjs <entrada.glb> [salida.glb]
//
// Sin salida, sustituye el archivo. Un .glb que ya lleva meshopt se deja como
// está (comprimir dos veces solo pierde precisión).

import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'

const [entrada, salida = entrada] = process.argv.slice(2)
if (!entrada) { console.error('Uso: node herramientas/comprimir-glb.mjs <entrada.glb> [salida.glb]'); process.exit(1) }

const datos = fs.readFileSync(entrada)
const json = JSON.parse(datos.subarray(20, 20 + datos.readUInt32LE(12)).toString())
if ((json.extensionsUsed ?? []).includes('EXT_meshopt_compression')) {
  console.log(`${path.basename(entrada)}: ya va comprimido, no se toca`)
  process.exit(0)
}
if ((json.extensionsUsed ?? []).includes('KHR_draco_mesh_compression')) {
  console.log(`${path.basename(entrada)}: lleva Draco (los lugares y las arenas), no se toca`)
  process.exit(0)
}

const require = createRequire(import.meta.url)
const gltfpack = require.resolve('gltfpack/cli.js')
const tmp = salida + '.tmp.glb'
execFileSync(process.execPath, [gltfpack, '-i', entrada, '-o', tmp, '-cc', '-kn', '-km', '-ke',
  '-vpf', '-vtf', '-vn', '12', '-af', '0', '-ar', '16', '-at', '24'], { stdio: ['ignore', 'ignore', 'inherit'] })
const antes = datos.length
const despues = fs.statSync(tmp).size
fs.renameSync(tmp, salida)
console.log(`${path.basename(entrada)}: ${(antes / 1048576).toFixed(2)} MB → ${(despues / 1048576).toFixed(2)} MB`)
