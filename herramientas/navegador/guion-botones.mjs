// Los botones de la pausa y de ganar o perder (31/12): comprueba que salir pide
// dos toques, que se arrepiente solo y que caben, y deja fotos en vistas/placas-*.
//
//   node herramientas/navegador/movil.mjs herramientas/navegador/guion-botones.mjs --ancho 412 --alto 860
//   (TEMA=claro, FIN=ganar)
export default async ({ evaluar, foto, espera, recargar }) => {
  const tema = process.env.TEMA ?? 'oscuro'
  const fin = process.env.FIN ?? 'perder'
  let mal = 0
  const es = (que, bien) => { console.log(bien ? '  bien' : '  MAL ', que); if (!bien) mal++ }
  const caben = donde => evaluar(`return [...document.querySelectorAll('${donde} button')].filter(b => b.offsetWidth).every(b => {
    const r = b.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && b.scrollWidth <= b.clientWidth + 1 })`)
  const salir = () => evaluar(`document.getElementById('pausa-salir').click()`)
  const rojo = () => evaluar(`return document.getElementById('pausa-salir').classList.contains('confirmar')`)
  await evaluar(`localStorage.setItem('alienz-tema-v1', '${tema}')`)
  await recargar()
  await evaluar(`window.__fallos = []; addEventListener('error', e => __fallos.push(e.message))
    const mm = matchMedia.bind(window)
    window.matchMedia = q => q.includes('reduced-motion') ? { matches: true, addEventListener () {} } : mm(q)
    document.getElementById('bienvenida-luego')?.click(); __zr.start(4)`)
  await espera(1500)
  await evaluar(`__zr.sinVuelo?.(); __zr.place('rifle', 1, 0)`)
  await espera(2500)
  await evaluar(`__zr.pausar()`)
  await espera(400)
  es('la pausa cabe', await caben('#pausa-capa'))
  console.log(await foto(`placas-${tema}-pausa`))
  await salir()
  await espera(100)
  es('el primer toque lo pone rojo', await rojo())
  es('en rojo también cabe', await caben('#pausa-capa'))
  console.log(await foto(`placas-${tema}-rojo`))
  await salir()
  es('un doble toque sin querer no sale', await evaluar(`return __zr.pausado()`))
  await espera(3200)
  es('a los tres segundos se arrepiente', !(await rojo()))
  await salir()
  await evaluar(`document.getElementById('pausa-seguir').click(); __zr.pausar()`)
  es('al volver a la pausa no sigue en rojo', !(await rojo()))
  await evaluar(`document.getElementById('pausa-reiniciar').hidden = true`)
  es('sin Reiniciar, Ajustes ocupa todo el ancho', await evaluar(`return document.getElementById('pausa-ajustes').offsetWidth === document.getElementById('pausa-salir').offsetWidth`))
  await evaluar(`__zr.despausar(); __zr.${fin}Ya()`)
  await espera(fin === 'ganar' ? 14000 : 1800)
  for (let i = 0; i < 20 && !(await evaluar(`return !!document.querySelector('.panel-fin')`)); i++) await espera(1000)
  await espera(1200)
  await evaluar(`document.querySelector('.ruleta-recoger')?.click()`)
  await espera(700)
  await evaluar(`document.querySelector('.lluvia, .lluvia-billetes')?.click()`)
  await espera(2800)
  es('el final cabe', await caben('.panel-fin'))
  await evaluar(`document.querySelector('.panel-fin .chip, .panel-fin .big-btn').scrollIntoView({ block: 'end' })`)
  console.log(await foto(`placas-${tema}-${fin}`))
  if (fin === 'perder') {
    // Y ahora de verdad: dos toques separados llevan al mapa (recarga).
    await recargar()
    await evaluar(`document.getElementById('bienvenida-luego')?.click(); __zr.start(4)`)
    await espera(1500)
    await evaluar(`__zr.sinVuelo?.()`)
    await espera(1500)
    await evaluar(`window.__antes = true; __zr.pausar()`)
    await salir()
    await espera(600)
    await salir().catch(() => {})
    await espera(4000)
    es('el segundo toque sale', await evaluar(`return !window.__antes`))
  } else es('sin errores', !(await evaluar(`return __fallos.length`)))
  console.log(mal ? `  ${mal} MAL` : '  TODO BIEN')
}
