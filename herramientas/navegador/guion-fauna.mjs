// El animal típico de cada país: que salga, que se pare donde se le ve, que le hablen, que
// conteste y que se vaya sin pisar lo que no se pisa.
//   $env:NIVELES = '7,11'; node herramientas/navegador/movil.mjs herramientas/navegador/guion-fauna.mjs
// Niveles con animal: 7 gato, 11 cabra, 14 dromedario, 17 vaca, 21 panda, 25 alce, 37 capibara.
// Deja vistas/fauna/<animal>-<fase>.jpg. SOLDADOS cambia quién está en el campo.
import fs from 'node:fs'
export default async ({ evaluar, foto, espera }) => {
  fs.mkdirSync('vistas/fauna', { recursive: true })
  await evaluar(`document.getElementById('bienvenida-luego')?.click(); localStorage.setItem('alienz-charlas-texto-v1', '${process.env.TEXTO ?? 'si'}'); __zr.desbloquearTodo()`)
  const tropa = (process.env.SOLDADOS ?? 'rifle,archer,mortar,shotgun,sniper,gunner,flamer').split(',')
  for (const n of (process.env.NIVELES ?? '7').split(',').map(Number)) {
    await evaluar(`__zr.start(${n})`); await espera(1000)
    for (let i = 0; i < 80; i++) { if (await evaluar(`return (__zr.world.escenarioListo?.() ?? true) && __zr.ambienteDePrueba.fauna.lista`)) break; await espera(300) }
    await evaluar(`__zr.sinVuelo(); __zr.despausar(); __zr.economy.add(9000)`)
    await evaluar(`${JSON.stringify(tropa)}.forEach((k, i) => __zr.place(k, i % 5, i < 5 ? 0 : 2))`)
    await espera(2500)
    const dichas = []; const fases = {}; let mal = 0; let e
    for (let i = 0; i < 210; i++) {
      // Sin alienz: aquí se mira al animal, no la pelea.
      e = await evaluar(`__zr.zombies.forEach(z => { if (!z.dead) z.hurt?.(99999) }); const F = __zr.ambienteDePrueba.fauna; if (!F.activa && !window.__salio) { __zr.ambienteDePrueba.soltarYa() } else if (F.activa) window.__salio = true
        const r = F.estado(); const G = __zr.world.pisable(); return { r, dice: __zr.charlas.estado().dice, salio: !!window.__salio, v: (() => { const p = F.posicion.clone(); p.y += 0.5; p.project(__zr.camera); return [+p.x.toFixed(2), +p.y.toFixed(2)] })() }`)
      if (e.r.activa && !fases.ruta) { fases.ruta = e.r.ruta; await foto(`fauna/${e.r.quien}-0-entra`) }
      if (e.r.activa) {
        if (!fases[e.r.fase + e.r.i]) fases[e.r.fase + e.r.i] = { t: i, x: e.r.x, z: e.r.z, v: e.v, mirada: e.r.mirada }
        if (e.r.fase === 'para' && !fases.f1 && Math.abs(e.r.mirada) > 0.05) { fases.f1 = 1; await foto(`fauna/${e.r.quien}-1-para`) }
        if (e.r.fase === 'gracia') { fases.g = (fases.g ?? 0) + 1; if (fases.g === 9) await foto(`fauna/${e.r.quien}-2-gracia`) }
        if (e.r.fase === 'anda' && e.r.i > 2 && !fases.f3 && ++mal > 4) { fases.f3 = 1; await foto(`fauna/${e.r.quien}-3-sale`) }
      }
      if (e.dice && dichas.at(-1)?.frase !== e.dice.frase) dichas.push(e.dice)
      if (e.salio && !e.r.activa) break
      await espera(160)
    }
    await evaluar(`window.__salio = false`)
    console.log(n, JSON.stringify({ animal: e.r.quien, acabo: e.salio && !e.r.activa, prisa: e.r.prisa, fases, dichas }))
  }
}
