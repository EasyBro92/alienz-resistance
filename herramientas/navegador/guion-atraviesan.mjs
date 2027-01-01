// ¿Alguien atraviesa algo? Suelta huéspedes de verdad por todos los carriles de
// cada mapa y mira, paso a paso, si su cuerpo cruza algún triángulo del sitio
// (Isidro, 01/01/2027: «nada de traspasar piedras o algo así»).
//
//   $env:TRAMO = '0-12'; node herramientas/navegador/movil.mjs herramientas/navegador/guion-atraviesan.mjs --puerto 9451
//   (los 38, en tres a la vez: 0-12, 13-25 y 26-37, con un puerto cada uno)
//
// Por mapa: cuántos salieron, cuántos pasos cruzaron algo y DÓNDE (x, z y el
// alto de lo que cruzan), agrupado por manchas. `FORMAS=walker,tank` cambia
// quién sale; `TRAMO=7` mide uno solo.
export default async ({ evaluar, espera, recargar }) => {
  const [a, b = a] = (process.env.TRAMO ?? '0-37').split('-').map(Number)
  const formas = (process.env.FORMAS ?? 'walker,armored').split(',')
  await evaluar(`__zr.desbloquearTodo()`); await recargar(); await espera(800)
  for (let n = a; n <= b; n++) {
    console.log(await evaluar(`
      const z = __zr; const { THREE, scene } = z; const duerme = ms => new Promise(r => setTimeout(r, ms))
      z.start(${n}); for (let i = 0; i < 150 && !z.world.escenarioListo(); i++) await duerme(150)
      await duerme(200); z.sinVuelo(); z.pausar()
      const { FIELD } = z
      // Los triángulos del sitio (juego y ciudad) que caen en el corredor y por
      // encima del tobillo, en una lista plana y por tramos de un metro.
      const T = []; const cubo = new Map(); const v = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()]
      const sitio = z.world.sitio?.(); sitio?.updateMatrixWorld(true)
      z.world.soloLoVisible(false)
      sitio?.traverse(o => {
        if (!o.isMesh || !o.geometry?.attributes.position || o.isSkinnedMesh) return
        if (o.material?.transparent || /^(cielo|brillo-haz|rompiente|rayo)/.test(o.material?.name ?? '')) return
        const p = o.geometry.attributes.position; const ix = o.geometry.index; const N = ix ? ix.count : p.count
        for (let t = 0; t < N; t += 3) {
          for (let q = 0; q < 3; q++) v[q].fromBufferAttribute(p, ix ? ix.getX(t + q) : t + q).applyMatrix4(o.matrixWorld)
          const x0 = Math.min(v[0].x, v[1].x, v[2].x), x1 = Math.max(v[0].x, v[1].x, v[2].x)
          if (x1 < -7.5 || x0 > 7.5) continue
          const z0 = Math.max(-136, Math.min(v[0].z, v[1].z, v[2].z)), z1 = Math.min(6, Math.max(v[0].z, v[1].z, v[2].z)); if (z0 > z1) continue
          const id = T.push([v[0].clone(), v[1].clone(), v[2].clone(), o.material?.name ?? '']) - 1
          for (let k = Math.floor(z0); k <= Math.floor(z1); k++) { if (!cubo.has(k)) cubo.set(k, []); cubo.get(k).push(id) }
        }
      })
      const rayo = new THREE.Ray(); const o = new THREE.Vector3(), d = new THREE.Vector3(), h = new THREE.Vector3()
      const cruza = (ax, ay, az, bx, by, bz) => {
        o.set(ax, ay, az); d.set(bx - ax, by - ay, bz - az); const L = d.length(); if (L < 1e-4) return null; d.divideScalar(L); rayo.set(o, d)
        for (const k of new Set([Math.floor(az), Math.floor(bz)])) for (const id of cubo.get(k) ?? []) {
          const t = T[id]; if (rayo.intersectTriangle(t[0], t[1], t[2], false, h) && h.distanceTo(o) <= L) return t[3]
        }
        return null
      }
      // Tres por carril, con medio segundo entre tandas.
      const formas = ${JSON.stringify(formas)}; const mios = new Map(); let salen = 0
      const golpes = new Map(); let pasos = 0, malos = 0
      for (let t = 0; t < 46 * 30; t++) {
        if (t % 40 === 0 && t < 120) for (let l = FIELD.primerCarril ?? 0; l <= (FIELD.ultimoCarril ?? FIELD.lanes - 1); l++) { z.meter(formas[(t / 40 + l) % formas.length], l); salen++ }
        if (t % 40 === 0) await duerme(15)
        for (const s of z.zombies) { s.hp = s.maxHp }
        z.despausar(); z.simulate(1 / 30); z.pausar()
        for (const s of [...z.zombies]) {
          const p = s.mesh.position
          if (p.z > 1) { scene.remove(s.mesh); z.zombies.splice(z.zombies.indexOf(s), 1); mios.delete(s); continue }
          const e = mios.get(s); if (!e) { mios.set(s, { x: p.x, y: p.y, z: p.z }); continue }
          if (Math.hypot(p.x - e.x, p.z - e.z) < 0.12) continue
          pasos++
          // De hombro a hombro y de la espinilla al pecho.
          let mal = null; const r = 0.42 * (s.spec.scale ?? 1)
          for (const al of [0.28, 0.6, 1.2]) for (const c of [0, -r, r]) mal = mal ?? cruza(e.x + c, e.y + al, e.z, p.x + c, p.y + al, p.z)
          if (mal) { malos++; const g = Math.round(p.x / 1.2) * 1.2; const gz = Math.round(p.z / 2) * 2; const clave = mal + ' (' + g.toFixed(1) + ', ' + gz + ')'; golpes.set(clave, (golpes.get(clave) ?? 0) + 1) }
          e.x = p.x; e.y = p.y; e.z = p.z
        }
        if (!z.state().running) break
        if (t > 200 && !z.zombies.length) break
      }
      const lista = [...golpes].sort((q, w) => w[1] - q[1])
      return ${n} + ' ' + (z.niveles[${n}].ciudad ?? z.niveles[${n}].nombre ?? '') + ' · tri ' + T.length + ' · salen ' + salen + ' · pasos ' + pasos + ' · cruzan ' + malos + (lista.length ? '\\n     ' + lista.slice(0, 12).map(l => l[0] + '×' + l[1]).join('  ') : '')`))
  }
}
