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
      z.voces.callar(); if (!z.voces.soldado(k, 'sale', { tropa: null })) malas.push(k + ' sale')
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
  // Tres piques, y los tres empiezan con el mando al aparato: tienen que esperar y OÍRSE.
  // De serie, sin bocadillo; con TEXTO=si, encendido como en Ajustes.
  const texto = process.env.TEXTO === 'si'
  if (texto) await evaluar(`localStorage.setItem('alienz-charlas-texto-v1', 'si')`)
  let mal = 0; let conBocadillo = 0; let miradas = 0
  for (let n = 0; n < 3; n++) {
    await evaluar(`__zr.voces.callar(); __zr.charlas.limpiar(); __zr.voces.mando('oleada'); for (let i = 0; i < 9 && !(__zr.charlas.estado().cola > 1); i++) __zr.charlas.charlar()`)
    const visto = []
    for (let i = 0; i < 60; i++) {
      const e = await evaluar(`return { d: __zr.charlas.estado().dice, c: __zr.charlas.estado().cola, h: __zr.voces.estado().hablando, u: __zr.voces.estado().dichas.at(-1), b: document.querySelector('.bocadillo').classList.contains('show') }`)
      miradas++; if (e.b) conBocadillo++
      if (e.d) { const x = visto.find(q => q.d === e.d.frase) ?? visto[visto.push({ d: e.d.frase, quien: e.d.quien }) - 1]; if (e.h && e.u.quien.replace('-m', '') === e.d.quien) x.oida = e.u.dura }
      if (!e.d && !e.c && visto.length) break
      await espera(150)
    }
    mal += visto.filter(v => !v.oida).length + (visto.length ? 0 : 1)
    console.log(JSON.stringify(visto))
  }
  console.log('sin oírse:', mal, '· bocadillo a la vista:', conBocadillo, 'de', miradas, texto ? '(encendido)' : '(tiene que ser 0)')
  // Sin sonido y sin texto no se dice nada; con texto, se lee.
  await evaluar(`__zr.charlas.limpiar(); __zr.voces.callar(); __zr.voces.setVolumen(0); __zr.charlas.charlar()`)
  let mudo = false
  for (let i = 0; i < 10; i++) { mudo ||= await evaluar(`return !!__zr.charlas.estado().dice`); await espera(150) }
  console.log('sin volumen dice algo:', mudo)
}
