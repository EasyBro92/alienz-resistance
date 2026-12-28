// La rata y las charlas: que cruce, que se pare, que alguien lo diga y que no se
// salga nada de la pantalla.
//   $env:NIVEL = 3; node herramientas/navegador/movil.mjs herramientas/navegador/guion-rata.mjs
// Deja vistas/rata-juego-<n>.jpg: corriendo, alzada con el bocadillo y la réplica.
export default async ({ evaluar, foto, espera }) => {
  const n = Number(process.env.NIVEL ?? 3)
  await evaluar(`document.getElementById('bienvenida-luego')?.click()`)
  if (process.env.TEXTO !== 'no') await evaluar(`localStorage.setItem('alienz-charlas-texto-v1', 'si')`)   // de serie viene apagado
  await evaluar(`__zr.desbloquearTodo(); __zr.start(${n})`); await espera(1200)
  await evaluar(`__zr.start(${n})`)
  for (let i = 0; i < 60; i++) { if (await evaluar(`return __zr.world.escenarioListo?.() ?? true`)) break; await espera(400) }
  await evaluar(`__zr.sinVuelo(); __zr.despausar(); __zr.economy.add(4000)`)
  const tropa = (process.env.SOLDADOS ?? 'rifle,mortar,shotgun,sniper,flamer').split(',')
  await evaluar(`${JSON.stringify(tropa)}.forEach((k, i) => __zr.place(k, i % 5, 0))`)
  await espera(3500)
  await evaluar(`__zr.ambienteDePrueba.soltarYa()`)
  const dichas = []; const gestos = new Set(); let fotos = 0
  for (let i = 0; i < 60; i++) {
    const e = await evaluar(`const r = __zr.ambienteDePrueba.rata.estado(); const b = document.querySelector('.bocadillo').getBoundingClientRect(); return { r, c: __zr.charlas.estado(), caja: [b.left, b.top, b.right, b.bottom].map(Math.round), w: innerWidth }`)
    if (e.r.activa) gestos.add(e.r.gesto)
    if (e.c.dice && dichas.at(-1)?.frase !== e.c.dice.frase) { dichas.push({ ...e.c.dice, caja: e.caja, cabe: e.caja[0] >= 0 && e.caja[2] <= e.w }); await espera(350); await foto(`rata-juego-${++fotos}`) }
    if (!fotos && e.r.activa && Math.abs(e.r.x) < 2.8) { await foto('rata-juego-0') }
    if (dichas.length >= 2 && !e.r.activa) break
    await espera(200)
  }
  console.log(JSON.stringify({ gestos: [...gestos], dichas }, null, 1))
  await evaluar(`__zr.charlas.limpiar(); __zr.charlas.charlar()`)
  await espera(400)
  console.log('charla', JSON.stringify(await evaluar(`return __zr.charlas.estado()`)))
}
