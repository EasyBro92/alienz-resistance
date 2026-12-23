// La derrota y su taller (23/12): pierde una partida, comprueba que se mejora y se
// desbloquea desde ahí, que REINTENTAR vuelve al mismo tramo con lo comprado puesto
// y deja las fotos en vistas/derrota-*.jpg. Tarda medio minuto.
//
//   node herramientas/navegador/movil.mjs herramientas/navegador/guion-derrota.mjs
//   (NIVEL=4, BILLETES=200, TEMA=claro)
export default async ({ evaluar, foto, espera, recargar }) => {
  const nivel = Number(process.env.NIVEL ?? 4)
  const tema = process.env.TEMA ?? 'oscuro'
  const cola = (process.env.NOMBRE ?? tema) + '-'
  const mal = []
  const es = (que, bien) => { console.log(bien ? '  bien' : '  MAL ', que); if (!bien) mal.push(que) }
  // Los errores de la página se apuntan aquí; la ruleta del botín, sin girar.
  const preparar = () => evaluar(`
    window.__fallos ??= []
    addEventListener('error', e => window.__fallos.push(e.message))
    addEventListener('unhandledrejection', e => window.__fallos.push(String(e.reason)))
    const mm = window.matchMedia.bind(window)
    window.matchMedia = q => q.includes('reduced-motion') ? { matches: true, addEventListener () {} } : mm(q)
    document.getElementById('bienvenida-luego')?.click()`)
  await evaluar(`localStorage.setItem('alienz-tema-v1', '${tema}')`)
  await recargar()
  await preparar()
  await evaluar(`
    __zr.darBilletes(${process.env.BILLETES ?? 200})
    const c = await import('/src/systems/cartera.js')
    c.comprar('rifle'); c.sumarMonedas(340)`)
  await recargar()
  await preparar()
  await evaluar(`__zr.start(${nivel})`)
  await espera(1500)
  await evaluar(`__zr.sinVuelo?.(); __zr.economy.add?.(500)
    __zr.place('rifle', 1, 0); __zr.place('rifle', 2, 0); __zr.place('archer', 3, 0)`)
  await espera(1500)
  await evaluar(`__zr.perderYa()`)
  await espera(1800)
  await evaluar(`document.querySelector('.ruleta-recoger')?.click()`)
  await espera(700)
  await evaluar(`document.querySelector('.lluvia, .lluvia-billetes')?.click()`)
  await espera(2500)
  es('el botón está en la derrota', await evaluar(`return !!document.getElementById('ir-taller')`))
  console.log('  aviso:', await evaluar(`return document.getElementById('ir-taller-aviso').textContent`))
  console.log(await foto('derrota-' + cola + '1'))

  await evaluar(`document.getElementById('ir-taller').click()`)
  await espera(400)
  console.log(await foto('derrota-' + cola + '2'))
  const orden = await evaluar(`return [...document.querySelectorAll('#taller-lista [data-fila]')].map(f => f.dataset.fila)`)
  console.log('  filas:', orden.join(' '))
  es('el más usado, el primero', orden[0] === 'rifle')
  es('sin personajes de la caja', !orden.includes('jill') && !orden.includes('capitan'))
  const estado = () => evaluar(`return (await import('/src/systems/cartera.js')).cargarCartera()`)
  const antes = await estado()
  await evaluar(`document.getElementById('taller-canjear').click()`)
  const canje = await estado()
  es('cambia las monedas guardadas', canje.billetes === antes.billetes + Math.floor(antes.monedas / 100))
  await evaluar(`document.querySelector('[data-mejora="rifle:dano"]').click()`)
  const mejorado = await estado()
  es('mejora el daño y cobra', mejorado.mejoras.rifle?.dano === 1 && mejorado.billetes === canje.billetes - 18)
  await evaluar(`document.querySelector('[data-comprar="shotgun"]').click()`)
  const comprado = await estado()
  es('desbloquea y cobra', comprado.desbloqueadas.includes('shotgun') && comprado.billetes === mejorado.billetes - 120)
  es('el nuevo pasa a los tuyos', await evaluar(`return !!document.querySelector('[data-fila="shotgun"] [data-mejora]')`))
  es('el saldo se ve al día', await evaluar(`return document.getElementById('taller-billetes').textContent`) === String(comprado.billetes))
  // Lo que no se puede pagar no se cobra.
  await evaluar(`document.querySelector('.taller-mejora.no-llega')?.click()`)
  es('sin billetes no compra', (await estado()).billetes === comprado.billetes)
  await espera(900)
  console.log(await foto('derrota-' + cola + '3'))
  await evaluar(`document.getElementById('taller-capa').scrollTop = 1e5`)
  await espera(300)
  console.log(await foto('derrota-' + cola + '4'))
  // Nada se sale por los lados ni baja de 11 px.
  const mide = await evaluar(`
    const p = document.querySelector('.panel-taller').getBoundingClientRect()
    const fuera = [...document.querySelectorAll('#taller-capa *')].filter(e => { const r = e.getBoundingClientRect(); return r.width && !e.closest('.taller-pie') && (r.right > innerWidth + 0.5 || r.left < -0.5) }).length
    const pequenas = [...document.querySelectorAll('#taller-capa *')].filter(e => e.childNodes.length && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && parseFloat(getComputedStyle(e).fontSize) < 10.5).length
    const cortadas = [...document.querySelectorAll('.taller-mejora, .taller-nombre')].filter(e => e.scrollWidth > e.clientWidth + 1).length
    return { fuera, pequenas, cortadas }`)
  es('nada fuera, cortado ni diminuto ' + JSON.stringify(mide), !mide.fuera && !mide.pequenas && !mide.cortadas)
  // Volver con la flecha de arriba, y el aviso de la derrota al día.
  await evaluar(`document.getElementById('atras').click()`)
  es('la flecha vuelve a la derrota', await evaluar(`return document.getElementById('taller-capa').classList.contains('hidden') && !document.getElementById('overlay').classList.contains('hidden')`))
  console.log('  aviso:', await evaluar(`return document.getElementById('ir-taller-aviso').textContent`))
  const fallos = await evaluar(`return window.__fallos`)
  es('sin errores ' + fallos.join(' | '), !fallos.length)
  // Reintentar: el mismo tramo, con lo comprado en la armería y la mejora puesta.
  await evaluar(`document.getElementById('ir-taller').click(); setTimeout(() => document.getElementById('taller-reintentar').click(), 50)`)
  await espera(9000)
  const tras = await evaluar(`
    const c = await import('/src/systems/cartera.js')
    return { cartas: document.body.innerText.includes('Escopetero') || !!document.querySelector('[data-key="shotgun"]'), nivel: __zr.state?.().nivel, corre: __zr.state?.().running, factor: c.factorMejora('rifle', 'dano'), portada: !document.getElementById('overlay').classList.contains('hidden') }`)
  console.log('  tras reintentar:', JSON.stringify(tras))
  es('empieza otra vez con la mejora', !tras.portada && tras.factor === 1.25)
  console.log(mal.length ? `\n${mal.length} MAL` : '\nTODO BIEN')
}
