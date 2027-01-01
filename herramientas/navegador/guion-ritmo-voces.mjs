// Cuánto hablan en una partida de verdad, a velocidad normal: cuenta lo que suena
// (Isidro, 01/01/2027: «que sea mucho más esporádico»).
//   $env:NIVEL = "3"; $env:SEGUNDOS = "80"; node herramientas/navegador/movil.mjs herramientas/navegador/guion-ritmo-voces.mjs
export default async ({ evaluar, espera }) => {
  const nivel = +(process.env.NIVEL ?? 3); const dura = +(process.env.SEGUNDOS ?? 80)
  await evaluar(`__zr.desbloquearTodo(); __zr.start(${nivel})`); await espera(1500)
  await evaluar(`__zr.start(${nivel})`); await espera(1000)
  await evaluar(`const { ctx } = __zr.audio.enchufe(); await ctx.resume(); __zr.sinVuelo(); __zr.despausar(); __zr.economy.add(4000)
    ;['rifle', 'archer', 'shotgun', 'capitan', 'gunner', 'sniper'].forEach((k, i) => setTimeout(() => __zr.place(k, i % 5, i > 4 ? 1 : 0), 2500 * i))`)
  await espera(dura * 1000)
  console.log(await evaluar(`const e = __zr.voces.estado(); const p = await import('/src/personalidad.js'); const v = (await import('/src/voces.json')).default
    const que = d => { if (!v[d.quien].t) return d.momento + ' ' + d.i; for (const f of Object.values(p.guionDe(d.quien.replace('-m', ''))).flat()) { const t = v[d.quien].t[p.senaDe(f)]; if (t && t[0] === d.momento && t[1] === d.i) return f } }
    return 'en ${dura} s: ' + e.dichas.length + ' frases\\n' + e.dichas.map(d => '  ' + d.t + ' ' + d.quien + ': ' + que(d)).join('\\n') + '\\noleada ' + __zr.state().wave + ' ' + JSON.stringify(__zr.charlas.estado())`))
}
