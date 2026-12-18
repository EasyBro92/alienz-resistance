// Lo que rueda por el sitio (pelota, papeles, hojas, bolas de nieve) y el bicho:
// que no pisen nada que no se pisa y que reaccionen a quien pasa.
//
//   $env:NIVELES = "1,7"; node herramientas/navegador/movil.mjs herramientas/navegador/guion-rueda.mjs
//
// Por mapa, suelta lo que rueda veinte veces seguidas y lo lleva con pasos de
// 1/60 s: cuántas veces salió, en cuántos pasos estuvo en una casilla que no
// se pisa (a menos de metro y medio de alto) y, poniendo un soldado de prueba
// encima, si se apartó.
export default async ({ evaluar, espera }) => {
  const niveles = (process.env.NIVELES ?? '1').split(',').map(Number)
  await evaluar(`document.getElementById('bienvenida-luego')?.click()`)
  await evaluar(`__zr.desbloquearTodo()`)
  for (const n of niveles) {
    await evaluar(`__zr.start(${n})`); await espera(1200); await evaluar(`__zr.start(${n})`)
    for (let i = 0; i < 80; i++) { if (await evaluar(`return __zr.world.escenarioListo?.() ?? true`)) break; await espera(500) }
    await espera(600)
    console.log(n, await evaluar(`
      const nav = await import('/src/systems/navegacion.js')
      __zr.sinVuelo(); __zr.pausar?.()
      const A = __zr.ambienteDePrueba
      const G = __zr.world.pisable()
      let salidas = 0; let pasos = 0; let mal = 0; let patadas = 0; const donde = []
      const visto = new Set()
      for (let vuelta = 0; vuelta < 20; vuelta++) {
        A.soltarYa()
        for (let f = 0; f < 60 * 14; f++) {
          A.update(1 / 60)
          for (const r of A.rodando()) {
            const llave = vuelta + r.que
            if (!visto.has(llave)) { visto.add(llave); salidas++ }
            pasos++
            if (r.y < 1.5 && !nav.sePisa(G, r.x, r.z, 1)) { mal++; if (donde.length < 4) donde.push(r.que + '@' + r.x.toFixed(1) + ',' + r.z.toFixed(1)) }
          }
        }
      }
      // Una patada: un cuerpo de prueba justo al lado de lo primero que ruede.
      A.soltarYa()
      for (let f = 0; f < 120; f++) A.update(1 / 60)
      const r0 = A.rodando()[0]
      if (r0) {
        const falso = [{ dead: false, mesh: { position: { x: r0.x + 0.3, z: r0.z } } }]
        A.cuerpos(() => [falso])
        A.update(1 / 60)
        for (let f = 0; f < 30; f++) A.update(1 / 60)
        const r1 = A.rodando().find(r => r.que === r0.que)
        if (r1 && r1.x < r0.x - 0.15) patadas++
        A.cuerpos(() => [__zr.soldiers, __zr.zombies])
      }
      return JSON.stringify({ salidas, pasos, mal, donde, patada: r0 ? (patadas ? 'se aparta' : 'NO se aparta') : 'nada a mano' })
    `))
  }
}
