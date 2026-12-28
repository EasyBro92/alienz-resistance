// Un solo sitio donde se crea el cargador de modelos (11/12/2026).
//
// La versión publicada lleva los soldados, alienz, naves y monumentos
// comprimidos con meshopt (`herramientas/comprimir-modelos.mjs`, al hacer
// `npm run build`): pesan un 60 % menos. Un cargador sin el descodificador no
// sabe abrirlos y el modelo no sale, así que TODOS los cargadores salen de aquí.
// En desarrollo los modelos van sin comprimir y el descodificador no estorba.
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'

export const cargadorGLTF = () => new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)

// Devuelve a decimales los atributos comprimidos. HAY QUE LLAMARLA antes de mover
// los vértices de un modelo (`applyMatrix4`, `translate`…): comprimidos van en
// enteros que solo llegan de -1 a 1, y lo que se sale DA LA VUELTA. A LA MADRE, que
// mide 1,4 de alto, se le iba por debajo del suelo todo lo que pasaba de un metro, y
// solo en la versión publicada (del 11/12 al 28/12/2026).
export function enDecimales (geo) {
  for (const [nombre, a] of Object.entries(geo.attributes)) {
    if (/^skin/.test(nombre) || (a.array instanceof Float32Array && !a.isInterleavedBufferAttribute)) continue
    const d = new Float32Array(a.count * a.itemSize)
    for (let i = 0; i < a.count; i++) for (let c = 0; c < a.itemSize; c++) d[i * a.itemSize + c] = a.getComponent(i, c)
    geo.setAttribute(nombre, new THREE.BufferAttribute(d, a.itemSize))
  }
  return geo
}
