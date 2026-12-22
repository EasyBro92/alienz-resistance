// La nave de desembarco, fotograma a fotograma: cómo llega, se posa, abre la
// proa, baja la rampa, cierra y se va. Sirve para revisar la animación sin jugar:
// la partida se pausa y la nave se lleva a mano, con pasos de 1/60 s, así que
// las fotos salen siempre en el mismo instante de la secuencia.
//
//   $env:NIVEL = 6; node herramientas/navegador/movil.mjs herramientas/navegador/guion-nave.mjs
//
// `MOMENTOS` (segundos desde que se la llama, separados por comas) dice cuándo
// se hace foto; la nave se despide (`partir`) nada más abrirse, así que se va a
// los 3,4 + 3 s de espera. Deja en vistas/ nave-juego-<i>.jpg (la cámara de
// juego) y nave-lado-<i>.jpg (desde un costado, para ver la silueta), y escribe
// en la consola el estado, la altura, la z y el cabeceo de cada momento.
// `OLEADA` elige el casco (1 a 4 van rotando) y `JEFE=1` trae la nodriza.
export default async ({ evaluar, espera }) => {
  const n = Number(process.env.NIVEL ?? 6)
  const momentos = (process.env.MOMENTOS ?? '0.3,0.9,1.5,2.0,2.4,2.6,2.85,3.1,3.4,6.9,7.3,7.8,8.6,9.4,10.4')
    .split(',').map(Number)
  await evaluar(`document.getElementById('bienvenida-luego')?.click()`)
  await evaluar(`__zr.desbloquearTodo(); __zr.start(${n})`)
  await espera(1500)
  await evaluar(`__zr.start(${n})`)
  for (let i = 0; i < 60; i++) {
    if (await evaluar(`return __zr.world.escenarioListo?.() ?? true`)) break
    await espera(500)
  }
  await evaluar(`__zr.sinVuelo(); __zr.despausar()`)
  await espera(600)
  await evaluar(`__zr.pausar(); __zr.dropship.ocultar(); __zr.dropship.llegar(${Number(process.env.OLEADA ?? 1)}, ${process.env.JEFE === '1'}); window.__tNave = 0`)
  for (let i = 0; i < momentos.length; i++) {
    const r = await evaluar(`
      const d = __zr.dropship, g = d.group, T = __zr.THREE
      while (window.__tNave < ${momentos[i]} - 1e-6) {
        d.update(1 / 60); window.__tNave += 1 / 60
        if (d.estado === 'abierta') d.partir()
      }
      const guardar = async (cam, nombre) => {
        // La del juego, con su resplandor (dos veces: el halo se rehace uno de cada
        // dos dibujados). Sin él no se vio que la luz de la bodega se colaba por
        // las compuertas cerradas.
        if (cam === __zr.camera) { __zr.render(); __zr.render() } else __zr.renderer.render(__zr.scene, cam)
        const datos = __zr.renderer.domElement.toDataURL('image/jpeg', 0.85)
        await fetch('/__foto', { method: 'POST', body: JSON.stringify({ nombre, datos }) })
      }
      await guardar(__zr.camera, 'nave-juego-${i}.jpg')
      const lado = new T.PerspectiveCamera(40, 412 / 860, 0.5, 900)
      lado.position.set(34, 6, g.position.z + 8)
      lado.lookAt(0, Math.max(3, g.position.y + 3), g.position.z + 4)
      await guardar(lado, 'nave-lado-${i}.jpg')
      return [${momentos[i]}, d.estado, g.position.y.toFixed(2), (g.position.z).toFixed(1), g.rotation.x.toFixed(2), g.rotation.y.toFixed(2)].join(' ')`)
    console.log(i, r)
  }
}
