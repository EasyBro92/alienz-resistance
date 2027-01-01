// ¿Pisan, o se los lleva el viento? (01/01/2027)
//
//   node herramientas/navegador/movil.mjs herramientas/navegador/guion-patina.mjs
//
// Isidro: «no me gusta que se muevan de lado sin mover las piernas hacia ese lado,
// porque a veces es como si se los llevara el viento». Mide, andando de verdad:
//   de lado   % del tiempo que se mueve a más de 35° de hacia donde mira
//   patina    lo que resbala el pie que pisa, en tanto por uno de lo que avanza
//             el cuerpo (0 = clavado en el suelo; 1 = se desliza con él)
// y, con la tropa quieta, cuántos centímetros se le mueven los pies sin dar un paso.
// `FORMAS=walker,tank` y `TROPA=rifle,archer` eligen; `NIVEL=7`, el mapa.
export default async ({ evaluar, espera, recargar }) => {
  const nivel = Number(process.env.NIVEL ?? 0)
  const formas = (process.env.FORMAS ?? 'walker,runner,armored,spitter,tank,leaper,bloater,healer').split(',').filter(Boolean)
  const tropa = (process.env.TROPA ?? 'rifle,archer,shotgun,misil,gunner').split(',').filter(Boolean)
  await evaluar(`__zr.desbloquearTodo()`); await recargar(); await espera(800)
  await evaluar(`
    const z = __zr; const duerme = ms => new Promise(r => setTimeout(r, ms))
    z.start(${nivel}); for (let i = 0; i < 80 && !z.world.escenarioListo(); i++) await duerme(250)
    await duerme(600); z.sinVuelo(); z.pausar()
    const V = z.THREE.Vector3
    window.__un = async (n = 1) => { for (let i = 0; i < n; i++) { z.despausar(); z.simulate(1 / 60); z.pausar() } }
    window.__fuera = () => { for (const o of [...z.zombies]) z.scene.remove(o.mesh); z.zombies.length = 0 }
    // Los pies, por el nombre del hueso (el de Meshy o el hecho por código).
    window.__pies = raiz => {
      const pies = []
      raiz.traverse(o => { if (o.isBone && /^((Left|Right)(Foot|ToeBase)|tobillo[ID])$/.test(o.name)) pies.push(o) })
      // La punta mejor que el tobillo: al despegar el talón, lo que pisa es ella.
      const puntas = pies.filter(b => /Toe/.test(b.name))
      return puntas.length === 2 ? puntas : pies
    }
    // Sigue a uno y va sumando lo que resbala el pie que está más bajo.
    window.__mide = (o, pies) => {
      const a = { n: 0, lado: 0, costado: 0, cuerpo: 0, pie: 0, pasos: [], antes: null, x: 0, z: 0 }
      return {
        paso (mira) {
          o.updateMatrixWorld(true)
          const p = pies.map(b => b.getWorldPosition(new V()))
          const x = o.position.x; const zz = o.position.z
          if (a.antes) {
            const vx = x - a.x; const vz = zz - a.z; const v = Math.hypot(vx, vz)
            if (v > 0.004 && v < 0.3) {
              a.n++
              let d = Math.atan2(vx, vz) - mira; d = Math.atan2(Math.sin(d), Math.cos(d))
              if (Math.abs(d) > 0.61) a.lado++
              a.costado += Math.abs(Math.sin(d)) * v
              if (p.length === 2) {
                const i = p[0].y < p[1].y ? 0 : 1
                // Solo cuenta si TOCA: corriendo hay un momento con los dos en el aire.
                // (con signo: + lo arrastra el cuerpo, - patina hacia atrás)
                if (i === a.cual) a.pasos.push([p[i].y, v, ((p[i].x - a.antes[i].x) * vx + (p[i].z - a.antes[i].z) * vz) / v, Math.hypot(p[i].x - a.antes[i].x, p[i].z - a.antes[i].z)])
                a.cual = i
              }
            }
          }
          a.antes = p; a.x = x; a.z = zz
        },
        dice: () => {
          const ys = a.pasos.map(p => p[0]).sort((m, n) => m - n); const suelo = ys[Math.floor(ys.length * 0.03)]
          const t = a.pasos.filter(p => p[0] < suelo + 0.045 * o.scale.y); let sig = 0
          for (const p of t) { a.cuerpo += p[1]; a.pie += p[3]; sig += p[2] }
          a.signo = a.cuerpo ? sig / a.cuerpo : 0; a.toca = t.length / Math.max(1, a.n)
          return 'de lado ' + (100 * a.lado / Math.max(1, a.n)).toFixed(0) + ' % ' + (a.costado / Math.max(1, a.n) * 6000).toFixed(0) + ' cm/s · patina ' + (a.cuerpo ? (a.pie / a.cuerpo).toFixed(2) + ' (' + a.signo.toFixed(2) + ', toca ' + (a.toca * 100).toFixed(0) + ' %)' : 'sin pies') + ' (' + a.n + ')'
        }
      }
    }
  `)
  for (const f of formas) {
    console.log(f.padEnd(9), await evaluar(`
      __fuera(); const z = __zr; const u = []
      for (const c of [0, 2]) { const b = await z.meter('${f}', c); b.hp = b.maxHp = 1e9; if (b.cavar) b.cavar = null; u.push([b, __mide(b.mesh, __pies(b.mesh))]) }
      const r = []
      for (let i = 0; i < 300; i++) {
        for (const [b] of u) { b.saltoCd = 99; const m = b.mesh; m.traverse(o => { if (o.isSkinnedMesh && o.onBeforeRender) o.onBeforeRender() }) }
        await __un(); if (i % 30 === 0) await new Promise(r => setTimeout(r, 0))
        for (const [b, m] of u) if (b.mesh.parent && !b.salto && b.z < -4) m.paso(b.mesh.rotation.y - Math.PI)
      }
      return u.map(([, m]) => m.dice()).join(' | ')
    `))
  }
  // La horda, que es donde se empujan.
  console.log('horda    ', await evaluar(`
    __fuera(); const z = __zr; const u = []
    for (let i = 0; i < 14; i++) { const b = await z.meter(['walker', 'runner', 'walker', 'armored'][i % 4], i % 5); b.hp = b.maxHp = 1e9; b.mesh.position.z -= (i % 7) * 0.9; u.push([b, __mide(b.mesh, [])]) }
    for (let i = 0; i < 480; i++) { await __un(); for (const [b, m] of u) if (b.z < -4) m.paso(b.mesh.rotation.y - Math.PI) }
    return u.map(([, m]) => m.dice().split(' · ')[0].replace('de lado ', '')).join(' ')
  `))
  for (const k of tropa) {
    console.log(k.padEnd(9), await evaluar(`
      __fuera(); const z = __zr; const V = z.THREE.Vector3
      for (const s of z.soldiers) s.dead = true
      await __un(200); __fuera()
      z.economy.add(5000); await z.place('${k}', 0, 0)
      for (let i = 0; i < 60 && !z.soldiers.some(s => s.key === '${k}' && !s.dead); i++) await new Promise(r => setTimeout(r, 50))
      const s = z.soldiers.filter(s => s.key === '${k}' && !s.dead).at(-1)
      if (!s) return 'no sale'
      for (let i = 0; i < 400 && s.andando; i++) { __fuera(); await __un() }
      for (let i = 0; i < 60; i++) { __fuera(); await __un() }
      const pies = __pies(s.mesh)
      // Quieto, diez segundos: cuánto se pasean los pies.
      const x = pies.map(() => [9, -9])
      for (let i = 0; i < 600; i++) { __fuera(); await __un(); s.mesh.updateMatrixWorld(true); pies.forEach((b, j) => { const p = b.getWorldPosition(new V()).x; x[j][0] = Math.min(x[j][0], p); x[j][1] = Math.max(x[j][1], p) }) }
      // De un lado a otro del campo y vuelta.
      const m = __mide(s.mesh, pies)
      for (const [c, f] of [[4, 0], [4, 2], [1, 1]]) { s.moveTo(c, f); for (let i = 0; i < 500 && s.andando; i++) { __fuera(); await __un(); m.paso(s.mesh.rotation.y + Math.PI) } }
      return 'quieto, los pies se pasean ' + x.map(([a, b]) => ((b - a) * 100).toFixed(0)).join(' y ') + ' cm · andando ' + m.dice()
    `))
  }
}
