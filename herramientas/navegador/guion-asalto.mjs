// El asalto final en varios mapas: dónde acaba cada soldado y si en algún
// momento pisa lo que no se pisa (agua, un banco, una pared).
//
//   $env:NIVELES = "1,36"; node herramientas/navegador/movil.mjs herramientas/navegador/guion-asalto.mjs
//
// Por mapa: cuánto tardó en medirse el sitio, los soldados que se movieron, los
// fotogramas en los que alguno estaba en una casilla que no se pisa, a qué
// distancia de la torre acabó cada uno y si desde ahí la ve. `FOTO=1` deja
// `vistas/asalto-<n>.jpg` cuando ya están en su sitio.
export default async ({ evaluar, foto, espera }) => {
  const niveles = (process.env.NIVELES ?? '1').split(',').map(Number)
  await evaluar(`document.getElementById('bienvenida-luego')?.click()`)
  await evaluar(`__zr.desbloquearTodo()`)
  const res = []
  for (const n of niveles) {
    await evaluar(`__zr.start(${n})`); await espera(1200); await evaluar(`__zr.start(${n})`)
    for (let i = 0; i < 80; i++) { if (await evaluar(`return __zr.world.escenarioListo?.() ?? true`)) break; await espera(500) }
    await espera(800)
    await evaluar(`__zr.sinVuelo(); __zr.despausar(); __zr.economy.add(9000)`)
    const tropa = (process.env.SOLDADOS ?? 'rifle,sniper,shotgun,gunner,flamer,mortar,rifle,archer').split(',')
    await evaluar(`${JSON.stringify(tropa)}.forEach((k, i) => __zr.place(k, i % 5, Math.floor(i / 5)))`)
    await espera(2500)
    const r = await evaluar(`
      const nav = await import('/src/systems/navegacion.js')
      const t0 = performance.now(); const G = __zr.world.pisable(); const tp = performance.now() - t0
      if (!G) return JSON.stringify({ error: 'sin rejilla' })
      for (const z of __zr.zombies) z.dead = true
      __zr.zombies.length = 0
      __zr.asaltarYa()
      const malos = new Set(); let fot = 0
      const s0 = __zr.soldiers.filter(s => !s.spec.fija).map(s => [s.px, s.pz])
      for (let f = 0; f < 60 * 18; f++) {
        await new Promise(r => setTimeout(r, 16))
        fot++
        for (const s of __zr.soldiers) if (!s.spec.fija && !nav.sePisa(G, s.px, s.pz, 1) && Math.abs(s.px) > 6.2) malos.add(s.key + '@' + s.px.toFixed(1) + ',' + s.pz.toFixed(1))
        if (__zr.soldiers.filter(s => !s.spec.fija).every(s => !s.andando) && f > 30) break
      }
      const T = G.base
      const fin = __zr.soldiers.filter(s => !s.spec.fija).map((s, i) => ({ k: s.key, d: +Math.hypot(s.px - T.x, s.pz - T.z).toFixed(1), x: +s.px.toFixed(1), z: +s.pz.toFixed(1), anda: +Math.hypot(s.px - s0[i][0], s.pz - s0[i][1]).toFixed(1), ve: nav.seVe(G, s.px, s.pz, T.x, T.z, T.r + 1) }))
      return JSON.stringify({ medir: +tp.toFixed(0), base: [+T.x.toFixed(1), +T.z.toFixed(1), +T.r.toFixed(1)], fotogramas: fot, pisanMal: [...malos].slice(0, 6), fin })
    `)
    console.log(n, r)
    if (process.env.FOTO) console.log(await foto('asalto-' + n))
    res.push(r)
  }
}
