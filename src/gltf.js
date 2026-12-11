// Un solo sitio donde se crea el cargador de modelos (11/12/2026).
//
// La versión publicada lleva los soldados, alienz, naves y monumentos
// comprimidos con meshopt (`herramientas/comprimir-modelos.mjs`, al hacer
// `npm run build`): pesan un 60 % menos. Un cargador sin el descodificador no
// sabe abrirlos y el modelo no sale, así que TODOS los cargadores salen de aquí.
// En desarrollo los modelos van sin comprimir y el descodificador no estorba.
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'

export const cargadorGLTF = () => new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
