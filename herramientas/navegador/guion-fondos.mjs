// La vista de juego de cada mapa, para repasar los fondos uno a uno (04/12/2026,
// Isidro: «revisa mapa a mapa y mejora los fondos, los edificios de fondo»).
//
//   node herramientas/navegador/movil.mjs herramientas/navegador/guion-fondos.mjs
//   (NIVELES=0,5 para solo esos)
//
// Deja vistas/fondo-<n>.jpg: recién acabado el vuelo, sin soldados ni alienz,
// que es como se ve el fondo jugando. Y cuánto tardó el lugar en estar listo.
export default async ({ evaluar, foto, espera }) => {
  await evaluar(`document.getElementById('bienvenida-luego')?.click(); __zr.desbloquearTodo()`)
  const total = await evaluar(`return __zr.niveles?.length ?? 38`)
  const lista = process.env.NIVELES ? process.env.NIVELES.split(',').map(Number) : [...Array(total).keys()]
  for (const n of lista) {
    const t0 = Date.now()
    await evaluar(`__zr.start(${n})`)
    await espera(800)
    await evaluar(`__zr.start(${n})`)
    for (let i = 0; i < 80; i++) {
      if (await evaluar(`return __zr.world.escenarioListo?.() ?? true`)) break
      await espera(250)
    }
    const listo = ((Date.now() - t0) / 1000).toFixed(1)
    await evaluar(`__zr.sinVuelo(); __zr.despausar()`)
    await espera(1500)
    console.log(`mapa ${n}: listo en ${listo} s · ${await foto('fondo-' + String(n).padStart(2, '0'))}`)
  }
}
