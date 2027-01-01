// El realce al cambiar de mapa sin recargar (Roma → Milán → Roma), al quitarlo desde
// Ajustes y en calidad baja: cada mapa tiene que quedar con SU sol, su curva y su cielo.
//   node herramientas/navegador/movil.mjs herramientas/navegador/guion-realce-vuelta.mjs
export default async ({ evaluar, recargar, espera }) => {
  let mal = 0
  const di = (que, bien, mas = '') => { if (!bien) mal++; console.log(bien ? 'bien' : 'MAL ', que, mas) }
  const estado = `const r = __zr.world.realce(); const s = __zr.world.sun; return { hay: !!r, p: r?.puesto ?? null, u: r?.comunes.uRealce.value ?? null, t: __zr.renderer.toneMapping, sol: s.position.toArray().map(v => +v.toFixed(1)).join(), i: +s.intensity.toFixed(2), caja: +s.shadow.camera.top.toFixed(1), ent: !!__zr.scene.environment }`
  const ir = async n => { await evaluar(`__zr.start(${n})`); for (let i = 0; i < 100; i++) { if (await evaluar(`return __zr.world.escenarioListo()`)) break; await espera(200) } await evaluar(`__zr.sinVuelo()`); await espera(400); return evaluar(estado) }
  await evaluar(`__zr.desbloquearTodo()`); await recargar(); await espera(700)
  await evaluar(`window.__f = []; for (const k of ['error']) { const c = console[k]; console[k] = (...x) => { __f.push(x.map(String).join(' ').slice(0, 300)); c(...x) } }`)
  const roma = await ir(7); di('Roma lo lleva', roma.p && roma.u === 1 && roma.ent, JSON.stringify(roma))
  const milan = await ir(8); di('Milán, con el suyo', milan.p && milan.sol !== roma.sol && milan.t !== roma.t, JSON.stringify(milan))
  const otra = await ir(7); di('de vuelta en Roma, igual que la primera vez', JSON.stringify(otra) === JSON.stringify(roma), JSON.stringify(otra))
  await evaluar(`[...document.querySelectorAll('#realce-ops button')].at(-1)?.click()`); let e = await evaluar(estado)
  if (e.p !== false) { await evaluar(`document.querySelector('[data-abre=ajustes], #ir-ajustes, #ajustes')?.click()`); await espera(300); await evaluar(`[...document.querySelectorAll('#realce-ops button')].at(-1)?.click()`); e = await evaluar(estado) }
  di('se quita desde Ajustes', e.p === false && e.t === 7 && e.sol === '-11,36,13', JSON.stringify(e))
  const sin = await ir(0); di('y el mapa siguiente va sin él', !sin.hay, JSON.stringify(sin))
  await evaluar(`localStorage.setItem('alienz-realce-v1', 'si'); localStorage.setItem('alienz-calidad-v1', 'baja')`); await recargar(); await espera(700)
  const baja = await ir(4); di('en calidad baja no se monta', !baja.hay, JSON.stringify(baja))
  await evaluar(`localStorage.removeItem('alienz-calidad-v1')`)
  const f = await evaluar(`return window.__f ?? []`); di('sin errores', !f.length, f.join(' | '))
  console.log(mal ? mal + ' FALLOS' : 'TODO BIEN')
}
