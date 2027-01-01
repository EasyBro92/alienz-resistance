// Escoge desde dónde se mira la torre alien en el asalto final de cada mapa.
//
//   $env:TRAMO = "0-12"; node herramientas/navegador/movil.mjs herramientas/navegador/guion-planos-asalto.mjs --ancho 412 --alto 860
//   (en tres o cuatro tandas a la vez, cada una con su --puerto; y al final)
//   $env:JUNTAR = "1"; node herramientas/navegador/movil.mjs herramientas/navegador/guion-planos-asalto.mjs
//
// Por cada ángulo lanza rayos contra el sitio: del ojo a la torre (corazón, punta,
// costados y pie), de la cámara de juego hasta el ojo (que no se atraviese nada por el
// camino) y alrededor del ojo (que no quede metido en un árbol). Gana el que ve la torre
// entera desde más cerca del campo. Deja `vistas/torre/planos-<tramo>.json` y, al juntar,
// escribe `src/planos-asalto.js`. Con `FOTO=1`, además, una foto de cada uno.
import { mkdirSync, writeFileSync, readFileSync, readdirSync } from 'node:fs'
export default async ({ evaluar, foto, espera }) => {
  mkdirSync('vistas/torre', { recursive: true })
  if (process.env.JUNTAR) {
    const todo = {}
    for (const f of readdirSync('vistas/torre')) if (/^planos-.*json$/.test(f)) Object.assign(todo, JSON.parse(readFileSync('vistas/torre/' + f, 'utf8')))
    const t = readFileSync('src/planos-asalto.js', 'utf8')
    const cuerpo = Object.keys(todo).sort().map(k => `  ${k}: [${todo[k].az}, ${todo[k].el}]`).join(',\n')
    writeFileSync('src/planos-asalto.js', t.slice(0, t.indexOf('export const')) + `export const PLANOS_ASALTO = {\n${cuerpo}\n}\n`)
    console.log(Object.keys(todo).length, 'sitios')
    return
  }
  const [a, b] = process.env.TRAMO.split('-').map(Number)
  await evaluar(`document.getElementById('bienvenida-luego')?.click()`)
  await evaluar(`__zr.desbloquearTodo()`)
  const res = {}
  for (let n = a; n <= b; n++) {
    await evaluar(`__zr.start(${n})`)
    for (let i = 0; i < 80; i++) { if (await evaluar(`return (__zr.world.escenarioListo?.() ?? true) && !!__zr.world.baseActual()?.userData.listo`)) break; await espera(300) }
    await espera(300)
    const r = JSON.parse(await evaluar(`
      __zr.sinVuelo()
      const T = __zr.THREE, cam = __zr.camera, w = __zr.world, base = w.baseActual()
      w.soloLoVisible(false); base.updateMatrixWorld(true)
      const piezas = []
      const ve = o => { for (let p = o; p; p = p.parent) if (!p.visible) return false; return true }
      w.sitio().updateMatrixWorld(true)
      w.sitio().traverse(o => { if (o.isMesh && !o.material.transparent && !/^(cielo|plano-cielo)/.test(o.material.name ?? '') && ve(o)) piezas.push(o) })
      const ray = new T.Raycaster(); const d = new T.Vector3()
      const libre = (p, q, menos = 0) => { d.copy(q).sub(p); const L = d.length(); ray.set(p, d.normalize()); ray.far = Math.max(0.1, L - menos); return !ray.intersectObjects(piezas, false).length }
      const E = base.scale.x, B = base.position
      const blancos = [[0, 18.8, 0, 3], [0, 31, 0, 2], [-12, 14, 0, 1], [12, 14, 0, 1], [0, 3, 14, 2], [-9, 2, 11, 1], [9, 2, 11, 1]].map(([x, y, z, peso]) => [new T.Vector3(B.x + x * E, B.y + y * E, B.z + z * E), peso])
      const lado = B.x > 4 ? -1 : 1
      let mejor = null; const t0 = performance.now(); const ini = cam.position.clone()
      const pref = Math.abs(B.x) < 4 ? 14 : 40
      for (const el of [22, 28, 35, 17]) for (const az0 of [40, 32, 48, 24, 56, 14, 4, -8, 64, -20, -36]) {
        if (performance.now() - t0 > 20000) break
        const az = az0 * lado; const c = __zr.planoDeAsalto([az, el])
        let p = 0
        if (c.pos.y < 2.2) continue
        for (const [q, peso] of blancos) if (libre(c.pos, q, 0.6)) p += peso
        for (const s of [-3.5, 0, 3.5]) { const r = az * Math.PI / 180; if (libre(c.pos, new T.Vector3(B.x + Math.sin(r) * 9 + Math.cos(r) * s, 1.3, B.z + Math.cos(r) * 9 - Math.sin(r) * s), 0.5)) p += 0.8 }
        const coste = Math.abs(az0 - pref) * 0.03 + Math.abs(el - 22) * 0.06
        if (mejor && p - coste <= mejor.nota) continue
        // El camino, por el centro y un poco a los lados, arriba y abajo.
        let paso = true
        for (const [x, y] of [[0, 0], [1.1, 0], [-1.1, 0], [0, 0.8], [0, -0.9]]) if (!libre(ini.clone().add(new T.Vector3(x, y, 0)), c.pos.clone().add(new T.Vector3(x, y, 0)))) { paso = false; break }
        for (const v of [[1.6, 0, 0], [-1.6, 0, 0], [0, 1.6, 0], [0, -1.6, 0], [0, 0, -2.4]]) if (paso && !libre(c.pos, c.pos.clone().add(new T.Vector3(...v)))) paso = false
        if (!paso) p -= 20
        if (!mejor || p - coste > mejor.nota) mejor = { nota: +(p - coste).toFixed(2), az, el, ve: paso ? p : p + 20, paso }
      }
      return JSON.stringify({ sitio: __zr.nivel?.().escenario ?? w.sitio().name, ...mejor, x: B.x, z: B.z, ms: Math.round(performance.now() - t0) })
    `))
    console.log(n, JSON.stringify(r))
    res[r.sitio] = { az: r.az, el: r.el }
    if (process.env.FOTO) {
      await evaluar(`for (const z of __zr.zombies) { z.dead = true; z.mesh.visible = false } document.body.classList.add('en-asalto'); document.querySelectorAll('#app > *:not(canvas)').forEach(o => { o.style.visibility = 'hidden' }); const c = __zr.planoDeAsalto([${r.az}, ${r.el}]); __zr.camera.position.copy(c.pos); __zr.camera.quaternion.copy(c.rot)`)
      await espera(700)
      await foto('torre-plano-' + n)
    }
  }
  writeFileSync(`vistas/torre/planos-${process.env.TRAMO}.json`, JSON.stringify(res))
}
