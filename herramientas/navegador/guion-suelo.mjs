// Lo oscuro que es el suelo donde se juega, mapa a mapa.
//
//   $env:NIVELES = '0,5,23'; node herramientas/navegador/movil.mjs herramientas/navegador/guion-suelo.mjs
//
// Isidro (17/12): «en algunos mapas el suelo es negro, una carretera con asfalto, y
// los personajes no quedan bien resaltados». Los alienz son oscuros (verde negro):
// sobre un suelo oscuro se pierden. Con la cámara de juego, sin vuelo y sin
// nadie en el campo, mide la luz media (0-255, sRGB, con pesos de luminancia) de
// la franja donde andan: del 40 al 75 % del alto y del 20 al 80 % del ancho.
// Escribe una línea por mapa y, al final, la lista de más oscuro a más claro.

export default async ({ evaluar, espera }) => {
  const niveles = (process.env.NIVELES ?? Array.from({ length: 38 }, (_, i) => i).join(',')).split(',').map(Number)
  await evaluar(`document.getElementById('bienvenida-luego')?.click()`)
  await evaluar(`__zr.desbloquearTodo()`)
  const res = []
  for (const n of niveles) {
    await evaluar(`__zr.start(${n})`)
    await espera(1500)
    await evaluar(`__zr.start(${n})`)
    for (let i = 0; i < 60; i++) {
      if (await evaluar(`return __zr.world.escenarioListo?.() ?? true`)) break
      await espera(500)
    }
    await espera(1500)
    await evaluar(`__zr.sinVuelo()`)
    await espera(1200)
    const luz = await evaluar(`
      __zr.render()
      const c = __zr.renderer.domElement
      const t = document.createElement('canvas'); t.width = 160; t.height = Math.round(160 * c.height / c.width)
      const g = t.getContext('2d'); g.drawImage(c, 0, 0, t.width, t.height)
      const y0 = Math.round(t.height * 0.4), y1 = Math.round(t.height * 0.75), x0 = 32, x1 = 128
      const d = g.getImageData(x0, y0, x1 - x0, y1 - y0).data
      let s = 0, s2 = 0, k = 0
      for (let i = 0; i < d.length; i += 4) { const l = 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]; s += l; s2 += l * l; k++ }
      const m = s / k
      return JSON.stringify({ media: Math.round(m), varia: Math.round(Math.sqrt(s2 / k - m * m)) })
    `)
    const { media, varia } = JSON.parse(luz)
    const nombre = await evaluar(`return __zr.niveles?.[${n}]?.escenario ?? __zr.niveles?.[${n}]?.nombre ?? ''`)
    console.log(n, nombre, 'luz', media, 'contraste', varia)
    res.push({ n, nombre, media, varia })
  }
  console.log('--- de más oscuro a más claro ---')
  for (const r of res.sort((a, b) => a.media - b.media)) console.log(r.media, r.n, r.nombre)
}
