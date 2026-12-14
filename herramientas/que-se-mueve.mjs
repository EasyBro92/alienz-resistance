// ¿Qué se mueve en los mapas? Cuenta, en cada modelo de lugar, los puntos que llevan cada
// manera de moverse (el alfa del color, ver `movida` en herramientas/blender/horneado.py).
//
//   node herramientas/que-se-mueve.mjs [tarragona marsella …]

import fs from 'node:fs'
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import draco3d from 'draco3dgltf'

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() })
const pedidos = process.argv.slice(2)
const manera = a => a < 0.004 ? null : a < 0.075 ? 'leve' : a < 0.105 ? 'flota' : a < 0.14 ? 'cuelga' : a < 0.27 ? 'tela' : a < 0.68 ? 'planta' : 'bandera'
for (const f of fs.readdirSync('public/models').filter(f => /^lugar-.*\.glb$/.test(f))) {
  const nombre = f.slice(6, -4)
  if (pedidos.length && !pedidos.some(p => nombre === p || nombre === p + '-ciudad')) continue
  const cuenta = {}
  const doc = await io.read('public/models/' + f)
  for (const malla of doc.getRoot().listMeshes()) {
    for (const p of malla.listPrimitives()) {
      const c = p.getAttribute('COLOR_0')
      if (!c || c.getElementSize() < 4) continue
      const v = []
      for (let i = 0; i < c.getCount(); i++) { const k = manera(1 - c.getElement(i, v)[3]); if (k) cuenta[k] = (cuenta[k] ?? 0) + 1 }
    }
  }
  console.log(nombre.padEnd(24), Object.entries(cuenta).map(([k, n]) => `${k} ${n}`).join(' · ') || '—')
}
