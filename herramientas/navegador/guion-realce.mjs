// El «realce» de los mapas de la campaña: cada uno sin él y con él EN EL MISMO INSTANTE.
//
//   TRAMO=0-37 node herramientas/navegador/movil.mjs herramientas/navegador/guion-realce.mjs --ancho 412 --alto 860
//
// (`TRAMO=7` para uno solo; repartir en varios puertos para ir más deprisa.) Deja en
// vistas/realce/ antes-<n>.jpg y ahora-<n>.jpg, dice qué ha hecho con cada material, lo
// claro que es el suelo antes y después (0-255) y los fallos de los sombreadores.
// `MEDIR=1`: lo que tarda un fotograma. `TROPA=no`: sin nadie en el campo.
import fs from 'node:fs'
export default async ({ evaluar, espera, recargar }) => {
  const [a, b = a] = (process.env.TRAMO ?? '0-37').split('-').map(Number)
  fs.mkdirSync('vistas/realce', { recursive: true })
  const preparar = `window.__fallos = []; for (const k of ['error', 'warn']) { const c = console[k]; console[k] = (...x) => { __fallos.push(x.map(String).join(' ').slice(0, 700)); c(...x) } }`
  await evaluar(`__zr.desbloquearTodo()`); await recargar(); await espera(700); await evaluar(preparar)
  for (let n = a; n <= b; n++) {
    const r = await evaluar(`
      const z = __zr; const { renderer, scene, camera } = z; const duerme = ms => new Promise(r => setTimeout(r, ms))
      z.start(${n}); for (let i = 0; i < 160 && !z.world.escenarioListo(); i++) await duerme(150)
      await duerme(200); z.sinVuelo(); await duerme(120)
      if (${process.env.TROPA !== 'no'}) {
        z.economy.add(3000); ['rifle', 'sniper', 'shotgun'].forEach((k, i) => z.place(k, [1, 2, 3][i], 0))
        await duerme(2600)
        await Promise.all(['walker', 'runner', 'walker', 'walker'].map((k, i) => z.meter(k, 1 + i % 3).then(q => { q.mesh.position.z = -11 - i * 5 })))
        await duerme(700)
      }
      z.pausar(); await duerme(60)
      const R = z.world.realce(); if (!R) return { n: ${n}, sin: true, fallos: __fallos }
      const gl = renderer.getContext(); const W = gl.drawingBufferWidth; const H = gl.drawingBufferHeight
      const saca = si => { R.poner(si); R.paso(0); z.render(); z.render()
        const foto = renderer.domElement.toDataURL('image/jpeg', 0.9); z.render()
        const px = new Uint8Array(4); let s = 0; let q = 0
        for (let y = 0.1; y < 0.6; y += 0.04) for (let x = 0.3; x < 0.72; x += 0.04) { gl.readPixels(Math.floor(x * W), Math.floor(y * H), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); s += px[0] * 0.3 + px[1] * 0.59 + px[2] * 0.11; q++ }
        return [foto, Math.round(s / q)] }
      const [fa, sa] = saca(false); const [fb, sb] = saca(true)
      const sale = { n: ${n}, name: z.niveles[${n}].name, sueloAntes: sa, sueloAhora: sb, clases: R.clases(), fa, fb }
      if (${!!process.env.MEDIR}) { const p = new Uint8Array(4); const lee = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p); sale.ms = []
        for (const v of [false, true, false, true]) { R.poner(v); R.paso(0); for (let i = 0; i < 5; i++) z.render(); lee(); const t = performance.now(); for (let i = 0; i < 40; i++) { z.render(); lee() } sale.ms.push(+((performance.now() - t) / 40).toFixed(1)) } }
      sale.fallos = [...new Set(__fallos)]; __fallos.length = 0
      z.despausar?.(); return sale`)
    if (r.sin) { console.log(n, 'SIN REALCE', JSON.stringify(r.fallos)); continue }
    fs.writeFileSync(`vistas/realce/antes-${n}.jpg`, Buffer.from(r.fa.split(',')[1], 'base64'))
    fs.writeFileSync(`vistas/realce/ahora-${n}.jpg`, Buffer.from(r.fb.split(',')[1], 'base64'))
    console.log(n, r.name, `suelo ${r.sueloAntes} → ${r.sueloAhora}`, r.ms ? 'ms ' + r.ms.join(' ') : '', '·', r.clases.join(' '), r.fallos.length ? '\n  FALLOS ' + r.fallos.slice(0, 4).join('\n  ') : '')
  }
}
