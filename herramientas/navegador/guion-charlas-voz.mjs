// Que TODOS los personajes hablan y que las charlas suenan además de leerse.
//   node herramientas/navegador/movil.mjs herramientas/navegador/guion-charlas-voz.mjs
// Por cada uno: cuántas de sus frases están grabadas, y que dicen de verdad una del
// combate y una de charla. Luego, un pique entero con su voz.
export default async ({ evaluar, espera }) => {
  await evaluar(`__zr.desbloquearTodo(); __zr.start(3)`); await espera(1500)
  await evaluar(`__zr.start(3)`); await espera(1200)
  console.log(await evaluar(`
    const z = __zr; const esp = ms => new Promise(r => setTimeout(r, ms))
    z.sinVuelo(); z.pausar(); const { ctx } = z.audio.enchufe(); await ctx.resume()
    const p = await import('/src/personalidad.js'); const malas = []; const sin = []
    await z.voces.precargar(p.HABLAN)
    for (const k of p.HABLAN) {
      const g = p.guionDe(k)
      z.voces.callar(); if (!z.voces.soldado(k, 'sale')) malas.push(k + ' sale')
      z.voces.callar()
      const s = await z.voces.frase(k, g.rataVe[0]); if (!(s > 0.4)) malas.push(k + ' rata ' + s)
      z.voces.callar(); await esp(60)
    }
    const v = (await import('/src/voces.json')).default
    let hay = 0
    for (const k of p.HABLAN) for (const f of Object.values(p.guionDe(k)).flat()) v[k === 'ada' ? 'ada-m' : k].t[p.senaDe(f)] ? hay++ : sin.push(k + ': ' + f)
    return 'personajes ' + p.HABLAN.length + ' · no hablan: ' + (malas.join(', ') || 'ninguno') + ' · frases con voz ' + hay + ' · sin voz: ' + (sin.join(' | ') || 'ninguna')
  `))
  await evaluar(`__zr.despausar(); __zr.economy.add(4000); __zr.place('rifle', 1, 0); __zr.place('capitan', 3, 0)`)
  await espera(3500)
  await evaluar(`__zr.voces.callar(); __zr.charlas.limpiar(); for (let i = 0; i < 9 && !(__zr.charlas.estado().cola > 1); i++) __zr.charlas.charlar()`)
  const visto = []
  for (let i = 0; i < 40; i++) {
    const e = await evaluar(`return { d: __zr.charlas.estado().dice?.frase, h: __zr.voces.estado().hablando, u: __zr.voces.estado().dichas.at(-1) }`)
    if (e.d) { const x = visto.find(q => q.d === e.d) ?? visto[visto.push({ d: e.d, suena: 0 }) - 1]; if (e.h) { x.suena++; x.u = e.u.quien + ' ' + e.u.momento + ' ' + e.u.dura } }
    await espera(200)
  }
  console.log(JSON.stringify(visto))
}
