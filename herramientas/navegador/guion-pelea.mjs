// Las peleas y las muertes, a la vista y en números (29/12/2026).
//
//   $env:FORMAS = 'walker,tank'; node herramientas/navegador/movil.mjs herramientas/navegador/guion-pelea.mjs --ancho 412 --alto 860
//
// Deja en vistas/ una tira de fotos por forma: `pelea-<forma>.jpg` (seis momentos
// del choque con un soldado, de lado) y `muere-<forma>.jpg` (seis de su caída).
// `SOLDADO=rifle` cambia el soldado y `CAIDOS=rifle,archer` saca la caída de esos.
// Y mide:
//   temblor   cuántas veces por segundo cambia de sentido un alien de la cola que
//             espera turno (lo que se veía como «un glitch»)
//   hundido   lo más bajo que llega un cuerpo caído respecto al suelo, en metros
//   cadera    a qué altura le queda al final (más de 0,5: se ha quedado en el aire)
// `MEDIR=1` solo da los números de la cola, sin fotos.

export default async ({ evaluar, espera, recargar }) => {
  const lista = s => (s ? s.split(',') : [])
  const formas = lista(process.env.FORMAS ?? 'walker,runner,armored,spitter,tank,leaper,bloater,healer,burrower,boss')
  const caidos = lista(process.env.CAIDOS ?? '')
  const soldado = process.env.SOLDADO ?? 'rifle'
  await evaluar(`__zr.desbloquearTodo()`)
  await recargar()
  await espera(800)
  await evaluar(`
    const z = __zr
    const duerme = ms => new Promise(r => setTimeout(r, ms))
    z.start(0); await duerme(1200); z.start(0); await duerme(1000)
    z.sinVuelo(); z.pausar()
    const { THREE, renderer, scene } = z
    const cam = new THREE.PerspectiveCamera(32, 0.9, 0.1, 400)
    // Un paso de partida y su dibujado, a tiempo real: los gestos van con el reloj.
    window.__paso = async (dibuja = true) => {
      z.despausar(); z.simulate(1 / 30); z.pausar()
      if (dibuja) renderer.render(scene, cam)
      await duerme(30)
    }
    window.__limpia = async () => {
      for (const o of [...z.zombies]) { scene.remove(o.mesh) }
      z.zombies.length = 0
      for (const s of [...z.soldiers]) s.dead = true
      for (let i = 0; i < 150; i++) { z.despausar(); z.simulate(1 / 30); z.pausar() }
      for (const o of [...z.zombies]) { scene.remove(o.mesh) }
      z.zombies.length = 0
    }
    window.__tira = () => {
      const c = document.createElement('canvas'); c.width = 360 * 3; c.height = 400 * 2
      const g = c.getContext('2d'); let n = 0
      return {
        foto (x, zz, talla, alto = 0.8) {
          cam.position.set(x - 6.2 * talla, (1.2 + alto) * talla, zz + 1.6 * talla)
          cam.lookAt(x, alto * talla, zz); cam.updateMatrixWorld()
          const v = new THREE.Vector2(); renderer.getSize(v); const p = renderer.getPixelRatio()
          renderer.setPixelRatio(1); renderer.setSize(360, 400, false)
          renderer.render(scene, cam); renderer.render(scene, cam)
          g.drawImage(renderer.domElement, (n % 3) * 360, Math.floor(n / 3) * 400); n++
          renderer.setPixelRatio(p); renderer.setSize(v.x, v.y, false)
        },
        async guarda (nombre) {
          await fetch('/__foto', { method: 'POST', body: JSON.stringify({ nombre: nombre + '.jpg', datos: c.toDataURL('image/jpeg', 0.85) }) })
        }
      }
    }
    // Lo más bajo de la malla de un cuerpo, en el mundo (vértices de verdad, con sus huesos).
    window.__bajo = raiz => {
      let min = Infinity; const v = new THREE.Vector3()
      raiz.updateMatrixWorld(true)
      raiz.traverseVisible(o => {
        if (!o.isSkinnedMesh && o.name !== 'estatua') return
        const n = o.geometry.attributes.position.count
        for (let i = 0; i < n; i += Math.max(1, Math.floor(n / 500))) { o.getVertexPosition(i, v); o.localToWorld(v); if (v.y < min) min = v.y }
      })
      return min
    }
    window.__pon = async (clave, carril = 2, fila = 0) => {
      z.economy.add(5000)
      await z.place(clave, carril, fila)
      for (let i = 0; i < 40 && !z.soldiers.length; i++) await __paso(false)
      const s = z.soldiers.at(-1)
      s.px = s.destX; s.pz = s.destZ; s.andando = false
      s.hp = s.maxHp = 1e6
      return s
    }
  `)
  // La cola: ocho Portadores contra uno solo que no cae.
  console.log(await evaluar(`
    const z = __zr
    await __limpia()
    const s = await __pon('${soldado}')
    s.cooldown = 1e9
    const cola = []
    for (let i = 0; i < 8; i++) { const b = await z.meter('${process.env.COLA ?? 'walker'}', 2); b.mesh.position.set(b.xCarril, 0, s.pz - 5 - i * 1.3); b.suelo = 0; b.repartiendo = false; b.hp = b.maxHp = 1e6; cola.push(b) }
    for (let i = 0; i < 150; i++) { s.cooldown = 1e9; await __paso(false) }
    let giros = 0, camino = 0, pega = 0
    const antes = cola.map(b => ({ x: b.mesh.position.x, z: b.mesh.position.z, s: 0 }))
    for (let i = 0; i < 120; i++) {
      s.cooldown = 1e9; await __paso(false)
      cola.forEach((b, k) => {
        const a = antes[k]; const d = b.mesh.position.z - a.z
        camino += Math.hypot(d, b.mesh.position.x - a.x)
        if (Math.abs(d) > 0.004) { if (a.s && Math.sign(d) !== a.s) giros++; a.s = Math.sign(d) }
        a.x = b.mesh.position.x; a.z = b.mesh.position.z
        if (b.mesh.userData.andando === false) pega++
      })
    }
    return 'cola: temblor ' + (giros / 8 / 4).toFixed(2) + '/s · recorren ' + (camino / 8 / 4).toFixed(2) + ' m/s sin avanzar · pegando a la vez ' + (pega / 120).toFixed(1) +
      ' · sitios ' + cola.map(b => (b.mesh.position.x - s.px).toFixed(1) + ',' + (b.mesh.position.z - s.pz).toFixed(1)).join(' ')
  `))
  if (process.env.MEDIR) return
  for (const k of formas) {
    console.log(await evaluar(`
      const z = __zr
      await __limpia()
      const s = await __pon('${soldado}')
      const b = await z.meter('${k}', 2)
      const talla = Math.max(1, (b.spec.scale ?? 1) * 0.75)
      if (b.cavar) b.cavar = null
      b.mesh.position.set(s.px + 0.3, 0, s.pz - 3 - talla - (b.spec.rangedAttack ? 7 : 0)); b.suelo = 0; b.repartiendo = false
      b.hp = b.maxHp = 1e7; b.saltoCd = 99
      let i = 0
      while (b.mesh.userData.andando !== false && i++ < 150) await __paso()
      const t = __tira()
      const medio = () => (s.pz + b.mesh.position.z) / 2
      // Arriba, el golpe del alien (recogiendo, a punto, dando); abajo, el del
      // soldado (la culata recogiendo y dando, y la patada).
      const fase = () => b.mesh.userData.ataqueFase ?? 0
      for (const f of [0.6, 0.86, 0.97]) { let j = 0; while (!(fase() >= f && fase() < f + 0.14) && j++ < 90) await __paso(); t.foto(s.px, medio(), talla) }
      for (const [tipo, k] of [['culatazo', 0.24], ['culatazo', 0.47], ['patada', 0.47]]) {
        s.golpea = null; s.golpeCd = 0
        let j = 0
        while (!s.golpea && j++ < 60) await __paso()
        if (s.golpea) { s.golpea.tipo = tipo; while (s.golpea && s.golpea.t < k * 0.62) await __paso() }
        t.foto(s.px, medio(), talla)
        for (let n = 0; n < 14; n++) await __paso()
      }
      await t.guarda('pelea-${k}')
      const u = __tira()
      const { x, z: zz } = b.mesh.position
      b.hurt(1e9)
      let bajo = 9, cuando = 0, cadera = '-'
      for (let n = 0; n < 112; n++) {
        await __paso()
        if ([3, 9, 16, 28, 60, 104].includes(n)) u.foto(x, zz, talla * 1.05, 0.45)
        if (n === 70) cadera = (b.mesh.getObjectByName('Hips')?.getWorldPosition(new __zr.THREE.Vector3()).y / (b.spec.scale ?? 1))?.toFixed(2)
        if (n < 72 && b.mesh.parent) { const y = __bajo(b.mesh); if (y < bajo) { bajo = y; cuando = n / 30 } }
      }
      await u.guarda('muere-${k}')
      return '${k}: hundido ' + bajo.toFixed(2) + ' m a los ' + cuando.toFixed(1) + ' s · tendido, la cadera a ' + cadera
    `))
  }
  for (const k of caidos) {
    console.log(await evaluar(`
      const z = __zr
      await __limpia()
      const s = await __pon('${k}')
      await __paso(); await __paso()
      const u = __tira()
      const { x, z: zz } = s.mesh.position
      const mesh = s.mesh
      s.hurt(1e9)
      let bajo = 9
      for (let n = 0; n < 112; n++) {
        await __paso()
        if ([3, 9, 16, 28, 60, 104].includes(n)) u.foto(x, zz, 1, 0.45)
        if (n < 72 && mesh.parent) bajo = Math.min(bajo, __bajo(mesh))
      }
      await u.guarda('cae-${k}')
      return 'soldado ${k}: hundido ' + bajo.toFixed(2) + ' m'
    `))
  }
}
