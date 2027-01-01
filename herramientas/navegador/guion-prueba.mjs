// Los mapas de prueba de punta a punta: desde Ajustes, comparar, acabar sin que cuente, y
// que el mapa de la campaña siga siendo el de siempre.
//   node herramientas/navegador/movil.mjs herramientas/navegador/guion-prueba.mjs
export default async ({ evaluar, foto, espera }) => {
  let mal = 0
  const di = (que, bien, mas = '') => { if (!bien) mal++; console.log(bien ? 'bien' : 'MAL ', que, mas) }
  const hasta = async (c, n = 60) => { for (let i = 0; i < n; i++) { try { if (await evaluar('return !!(' + c + ')')) return true } catch {} await espera(300) } return false }
  const guardado = `JSON.stringify(Object.entries(localStorage).filter(([k]) => /progreso|cartera/.test(k)).sort())`
  await evaluar(`document.getElementById('bienvenida-luego')?.click()`)
  const antes = await evaluar(`return ${guardado}`)
  await evaluar(`document.getElementById('ajustes-capa').classList.remove('hidden'); const b = document.querySelector('[data-mapa-prueba=roma]'); b.scrollIntoView({ block: 'center' })`)
  await espera(300); await foto('prueba-ajustes')
  const caja = await evaluar(`const r = document.querySelector('[data-mapa-prueba=roma]').getBoundingClientRect(); return r.width > 60 && r.height >= 36 && r.right <= innerWidth`)
  di('el botón se ve y cabe en Ajustes', caja)
  await evaluar(`setTimeout(() => document.querySelector('[data-mapa-prueba=roma]').click(), 50)`)
  await espera(1500)
  di('abre el mapa de prueba', await hasta(`window.__zr && __zr.world.escenarioListo() && __zr.world.realce()?.puesto`))
  di('el botón de comparar se ve', await evaluar(`return !document.getElementById('compara').hidden`))
  await evaluar(`__zr.sinVuelo()`); await espera(600)
  const estado = `const r = __zr.world.realce(); return JSON.stringify({ p: r?.puesto ?? null, u: r?.comunes.uRealce.value, t: __zr.renderer.toneMapping, sol: __zr.world.sun.position.toArray().map(Math.round), i: __zr.world.sun.intensity })`
  const si = await evaluar(estado)
  await evaluar(`document.getElementById('compara').click()`); await espera(300)
  const no = await evaluar(estado); const letra = await evaluar(`return document.querySelector('#compara b').textContent`)
  di('un toque enseña el de siempre', si !== no && letra === 'EL DE SIEMPRE', si + ' → ' + no)
  await evaluar(`document.getElementById('compara').click()`); await espera(300)
  di('otro toque vuelve al mejorado', await evaluar(estado) === si)
  await evaluar(`__zr.ponerCalidad('baja')`); await espera(500)
  di('en calidad baja se apaga solo', await evaluar(`return __zr.world.realce().comunes.uRealce.value === 0`))
  await evaluar(`__zr.ponerCalidad('alta')`); await espera(500)
  di('y en alta vuelve', await evaluar(`return __zr.world.realce().comunes.uRealce.value === 1 && __zr.world.realce().comunes.uDatosSombra.value.x === 1`))
  await evaluar(`__zr.ganarYa()`)
  di('al acabar sale su pantalla', await hasta(`/MAPA DE PRUEBA/.test(document.getElementById('overlay').textContent)`, 20))
  await espera(400); await foto('prueba-final')
  di('no ha guardado estrellas ni billetes', await evaluar(`return ${guardado}`) === antes)
  // La campaña: mismo tramo, el escenario de siempre.
  await evaluar(`__zr.start(7)`)
  await hasta(`__zr.world.escenarioListo()`); await espera(500)
  const c = JSON.parse(await evaluar(estado))
  di('la Roma de la campaña no lleva nada de esto', c.p === null && c.t === 7 && String(c.sol) === '-11,36,13' && c.i === 2.6, JSON.stringify(c))
  di('y sin el botón', await evaluar(`return document.getElementById('compara').hidden`))
  console.log(mal ? `HAY ${mal} FALLOS` : 'TODO BIEN')
}
