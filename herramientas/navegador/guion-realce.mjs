// Un mapa de prueba, el de siempre y el mejorado EN EL MISMO INSTANTE.
//
//   node herramientas/navegador/movil.mjs herramientas/navegador/guion-realce.mjs --ancho 412 --alto 860
//
// `MAPA=roma`, `TROPA=rifle,sniper…`, `ESPERA=10` (segundos de horda), `VUELO=1` (dos planos
// de la llegada) y `MEDIR=1` (lo que tarda un fotograma con y sin realce). Deja en vistas/
// realce-<mapa>-{antes,ahora}.jpg.
export default async ({ evaluar, foto, espera }) => {
  const mapa = process.env.MAPA ?? 'roma'
  await evaluar(`window.__fallos = []; const ce = console.error; console.error = (...a) => { __fallos.push(a.map(String).join(' ').slice(0, 900)); ce(...a) }
    const cw = console.warn; console.warn = (...a) => { __fallos.push('aviso: ' + a.map(String).join(' ').slice(0, 300)); cw(...a) }
    document.getElementById('bienvenida-luego')?.click(); __zr.desbloquearTodo(); __zr.prueba('${mapa}')`)
  for (let i = 0; i < 80; i++) { if (await evaluar(`return __zr.world.escenarioListo() && !!__zr.world.realce()`)) break; await espera(400) }
  console.log('realce', await evaluar(`return String(__zr.world.realce()?.puesto)`))
  await espera(800)
  const disparar = (nombre, si) => evaluar(`__zr.world.realce().poner(${si}); __zr.world.realce().paso(0); __zr.render(); __zr.render()
      const datos = __zr.renderer.domElement.toDataURL('image/jpeg', 0.92)
      return await (await fetch('/__foto', { method: 'POST', body: JSON.stringify({ nombre: '${nombre}.jpg', datos }) })).text()`)
  if (process.env.VUELO) {
    for (const [i, k] of [[0, 0.3], [1, 0.75]]) {
      for (const si of [false, true]) console.log(await evaluar(`__zr.world.realce().poner(${si}); __zr.verEstadio(${k} * __zr.estadioPlanos.at(-1).k)
        const datos = __zr.renderer.domElement.toDataURL('image/jpeg', 0.9)
        return await (await fetch('/__foto', { method: 'POST', body: JSON.stringify({ nombre: 'realce-${mapa}-vuelo${i}-${si ? 'ahora' : 'antes'}.jpg', datos }) })).text()`))
    }
  }
  await evaluar(`__zr.sinVuelo(); __zr.despausar(); __zr.economy.add(4000)`)
  const tropa = (process.env.TROPA ?? 'rifle,sniper,gunner,mortar,shotgun').split(',')
  await evaluar(`${JSON.stringify(tropa)}.forEach((k, i) => __zr.place(k, i % 5, Math.floor(i / 5)))`)
  await espera(Number(process.env.ESPERA ?? 10) * 1000)
  await evaluar(`['walker', 'runner', 'walker', 'armored'].forEach((k, i) => __zr.meter(k, i).then(z => { z.mesh.position.z = -14 - i * 5 }))`)
  await espera(900)
  await evaluar(`__zr.pausar()`)
  await espera(300)
  console.log(await disparar(`realce-${mapa}-antes`, false), await disparar(`realce-${mapa}-ahora`, true))
  if (process.env.MEDIR) {
    console.log(await evaluar(`const gl = __zr.renderer.getContext(); const p = new Uint8Array(4); const sale = {}
      for (const v of [false, true, false, true]) { __zr.world.realce().poner(v); __zr.world.realce().paso(0)
        for (let i = 0; i < 6; i++) __zr.render(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p)
        const t = performance.now(); for (let i = 0; i < 60; i++) { __zr.render(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p) }
        ;(sale[v ? 'mejorado' : 'deSiempre'] ??= []).push(+((performance.now() - t) / 60).toFixed(2)) }
      // De qué sale lo que cuesta: se apaga una cosa cada vez.
      const R = __zr.world.realce(); const de = {}
      const medir = (n) => { for (let i = 0; i < 6; i++) __zr.render(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p); const t = performance.now(); for (let i = 0; i < 60; i++) { __zr.render(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p) } de[n] = +((performance.now() - t) / 60).toFixed(2) }
      R.poner(true); R.paso(0); medir('todo')
      R.comunes.uDatosSombra.value.x = 0; medir('sinSombra'); R.paso(0)
      R.rayos.visible = false; medir('sinRayos'); R.rayos.visible = true
      R.comunes.uRealce.value = 0; medir('sinMateriales'); R.comunes.uRealce.value = 1
      medir('todoOtraVez'); sale.de = de
      const d = gl.getExtension('WEBGL_debug_renderer_info')
      return JSON.stringify({ ...sale, llamadas: __zr.renderer.info.render.calls, tarjeta: gl.getParameter(d.UNMASKED_RENDERER_WEBGL) })`))
  }
  await evaluar(`__zr.world.realce().poner(true); __zr.despausar?.()`)
  await espera(300)
  console.log(await foto(`realce-${mapa}-pantalla`))
  console.log('fallos', await evaluar(`return JSON.stringify([...new Set(__fallos)].slice(0, 6), null, 1)`))
}
