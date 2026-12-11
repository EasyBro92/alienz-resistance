// Comprimir los modelos 3D al construir la versión publicada (11/12/2026).
//
// Los soldados de Meshy pesan unos 3 MB cada uno y el 96 % es la malla: 49.000
// vértices guardados con números de 32 bits (posición, normal, tangente, UV y
// pesos del esqueleto). Las texturas ya iban ligeras. Los mapas de Blender ya
// salen comprimidos con Draco; los soldados, los alienz, las naves y los
// monumentos no, y entre todos eran 54 de los 145 MB.
//
// Aquí se comprimen con meshopt (EXT_meshopt_compression): los números se
// guardan en 16 bits o menos, que a la escala de un soldado son décimas de
// milímetro, y luego se empaquetan. Three.js los abre con su `MeshoptDecoder`
// (ver `src/gltf.js`), que es rapidísimo incluso en un móvil viejo.
//
// Por qué SOLO en `dist/` y no en `public/models/`: varias herramientas
// (`adelgazar.mjs`, `arreglar-glb.mjs`, `cuerpos/montar.mjs`…) leen el .glb a
// mano y no sabrían abrir uno comprimido. Así los originales siguen igual y lo
// que baja el móvil es la versión ligera. Un modelo que ya venga con Draco o
// meshopt se deja tal cual.
//
// Lo llama `vite.config.js` al acabar `npm run build`. También a mano:
//   node herramientas/comprimir-modelos.mjs dist/models

import fs from 'node:fs'
import path from 'node:path'
import { pathToFileURL } from 'node:url'
import { NodeIO, Logger } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { resample, meshopt } from '@gltf-transform/functions'
import { MeshoptEncoder } from 'meshoptimizer'
import draco3d from 'draco3dgltf'

export async function comprimirModelos (carpeta) {
  if (!fs.existsSync(carpeta)) return
  await MeshoptEncoder.ready
  // Sin el parte de cada limpieza interna: cien líneas que no dicen nada.
  const io = new NodeIO().setLogger(new Logger(Logger.Verbosity.WARN))
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule(), 'meshopt.encoder': MeshoptEncoder })
  let antes = 0, despues = 0, cuantos = 0
  for (const nombre of fs.readdirSync(carpeta).filter(f => f.endsWith('.glb'))) {
    const archivo = path.join(carpeta, nombre)
    const doc = await io.read(archivo)
    const usadas = doc.getRoot().listExtensionsUsed().map(e => e.extensionName)
    if (usadas.some(e => /draco|meshopt/.test(e))) continue
    const tam = fs.statSync(archivo).size
    // `resample` quita fotogramas de animación que repiten lo mismo (sin
    // cambiar el movimiento). No se usa `prune` ni `weld`: el juego busca
    // huesos vacíos por su nombre (`head_end`, `LeftToeBase`) para medir la
    // altura del soldado, y `prune` los quitaría por no llevar nada colgado.
    await doc.transform(resample(), meshopt({ encoder: MeshoptEncoder, level: 'medium' }))
    const datos = await io.writeBinary(doc)
    fs.writeFileSync(archivo, datos)
    antes += tam; despues += datos.byteLength; cuantos++
  }
  console.log(`modelos comprimidos: ${cuantos}, de ${(antes / 1e6).toFixed(1)} a ${(despues / 1e6).toFixed(1)} MB`)
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  await comprimirModelos(process.argv[2] ?? 'dist/models')
}
