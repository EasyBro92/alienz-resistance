// Filma la nave de desembarco en una oleada de verdad, para enseñar la animación
// en vídeo (Isidro, 22/12: «hazme pequeños vídeos de cómo quedan estas naves»).
//
//   NIVEL=0 CASCO=1 NOMBRE=platillo node herramientas/navegador/movil.mjs herramientas/navegador/guion-video-nave.mjs --ancho 412 --alto 860
//
// Para el bucle del juego y lo lleva a mano a 30 fotogramas por segundo exactos:
// así el vídeo va fluido aunque dibujar cada uno cueste lo que cueste. Deja en
// vistas/ dos tiras de fotogramas, v-<nombre>-juego-0000.jpg (la cámara de juego)
// y v-<nombre>-cerca-0000.jpg (a pie de campo, cuadrada), que luego monta
// `herramientas/navegador/montar-video.py` con Blender. `CASCO` es la oleada que
// elige el casco (1 a 4) y 5 la nodriza; `SEGUNDOS`, lo más que se filma.
import fs from 'node:fs'
import path from 'node:path'

export default async ({ evaluar, espera }) => {
  const nivel = Number(process.env.NIVEL ?? 0)
  const casco = Number(process.env.CASCO ?? 1)
  const nombre = process.env.NOMBRE ?? 'nave'
  const tope = Number(process.env.SEGUNDOS ?? 20) * 30
  await evaluar(`document.getElementById('bienvenida-luego')?.click(); __zr.desbloquearTodo(); __zr.start(${nivel})`)
  for (let i = 0; i < 80; i++) {
    await espera(250)
    if (await evaluar(`return !!__zr.world.baseActual?.() && __zr.world.escenarioListo()`)) break
  }
  await espera(1500)
  await evaluar(`
    const d = __zr.dropship, T = __zr.THREE, llegar = d.llegar
    d.llegar = () => llegar(${casco === 5 ? 1 : casco}, ${casco === 5})
    window.requestAnimationFrame = () => 0          // el bucle del juego se queda parado
    // Un ensayo sin filmar, para que los alienz de la primera oleada ya estén
    // bajados: la grabadora va más rápida que la red y salían con la nave ida.
    __zr.start(${nivel}); __zr.sinVuelo()
    for (let i = 0; i < 4200 && !__zr.zombies.length; i++) {
      __zr.simulate(1 / 60)
      if (i % 30 === 0) await new Promise(r => setTimeout(r, __zr.dropship.estado === 'abierta' ? 150 : 1))
    }
    // La partida, desde el principio: si el sitio tardó en cargar, la primera
    // oleada (y con ella la nave) ya había pasado.
    __zr.start(${nivel})
    __zr.sinVuelo()
    await new Promise(r => setTimeout(r, 200))
    __zr.world.soloLoVisible(false)                 // la cámara de cerca mira a otro lado
    d.ocultar()
    const lienzo = __zr.renderer.domElement
    const cerca = new T.PerspectiveCamera(70, lienzo.width / lienzo.height, 0.3, 900)
    const z = d.group.position.z
    cerca.position.set(6.4, 3.4, z + 24); cerca.lookAt(0, 5.2, z)
    const hoja = document.createElement('canvas'), h2 = hoja.getContext('2d', { willReadFrequently: true })
    const copia = (sx, sy, sw, sh, an, al) => {
      hoja.width = an; hoja.height = al
      h2.drawImage(lienzo, sx, sy, sw, sh, 0, 0, an, al)
      return hoja.toDataURL('image/jpeg', 0.9).split(',')[1]
    }
    const esporas = __zr.scene.children.filter(o => o.isPoints && o.material.isPointsMaterial)
    window.__paso = () => {
      __zr.simulate(1 / 60); __zr.simulate(1 / 60)
      __zr.render()
      const W = lienzo.width, H = lienzo.height
      const juego = copia(0, 0, W, H, 540, 1128)
      // Las esporas que flotan por el campo, pegadas a esta cámara, son pelotas.
      for (const p of esporas) p.visible = false
      __zr.renderer.render(__zr.scene, cerca)
      for (const p of esporas) p.visible = true
      return [juego, copia(0, (H - W) / 2, W, W, 640, 640)]
    }`)
  // Hasta que la oleada llama a la nave.
  const antes = await evaluar(`let i = 0; while (i < 3600 && __zr.dropship.estado !== 'bajando') { __zr.simulate(1 / 60); i++; if (i % 60 === 0) await new Promise(r => setTimeout(r, 5)) } return (i / 60).toFixed(1)`)
  console.log(nombre, 'la nave viene a los', antes, 's')
  const t0 = Date.now()
  let n = 0; let ultimo = ''
  while (n < tope) {
    // Las fotos vuelven con la respuesta y las escribe Node: mandarlas de una en
    // una al servidor tardaba más (120 ms) que dibujarlas.
    const [r, fotos] = await evaluar(`
      const fotos = []
      for (let k = 0; k < 15; k++) fotos.push(window.__paso())
      await new Promise(r => setTimeout(r, 1))
      return [__zr.dropship.estado + ' y ' + __zr.dropship.group.position.y.toFixed(1) + ' alienz ' + __zr.zombies.length, fotos]`)
    for (const [juego, cerca] of fotos) {
      const i = String(n++).padStart(4, '0')
      fs.writeFileSync(path.join('vistas', `v-${nombre}-juego-${i}.jpg`), Buffer.from(juego, 'base64'))
      fs.writeFileSync(path.join('vistas', `v-${nombre}-cerca-${i}.jpg`), Buffer.from(cerca, 'base64'))
    }
    if (r.split(' ')[0] !== ultimo) { ultimo = r.split(' ')[0]; console.log((n / 30).toFixed(1), r) }
    if (ultimo === 'oculta') break
  }
  console.log(nombre, n, 'fotogramas en', ((Date.now() - t0) / 1000).toFixed(0), 's')
}
