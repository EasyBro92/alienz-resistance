// ¿Se chocan los pájaros con algo? ¿Y se ven?
//
//   $env:NIVELES = '0,5,12'; node herramientas/navegador/movil.mjs herramientas/navegador/guion-aves.mjs
//
// En cada mapa hace volar a las aves del sitio diez minutos de golpe (sin dibujar) y
// lanza un rayo por cada tramo que recorre cada una contra el decorado y la base alien.
// `choques` tiene que ser 0; `seVen` es qué parte del tiempo hay alguna en la pantalla.

export default async ({ evaluar, espera }) => {
  await evaluar(`document.getElementById('bienvenida-luego')?.click()`)
  await evaluar(`__zr.desbloquearTodo()`)
  const todos = await evaluar(`return __zr.niveles.length`)
  const niveles = process.env.NIVELES ? process.env.NIVELES.split(',').map(Number) : [...Array(todos).keys()]
  for (const n of niveles) {
    await evaluar(`__zr.start(${n})`)
    await espera(1200)
    for (let i = 0; i < 80; i++) {
      if (await evaluar(`return __zr.world.escenarioListo?.() ?? true`)) break
      await espera(400)
    }
    await espera(600)
    await evaluar(`__zr.sinVuelo(); __zr.despausar()`)
    await espera(1500)
    console.log(n, await evaluar(`
      const aves = __zr.avesDePrueba
      aves.vestir(__zr.estiloDeAves(${n}), __zr.world.alturasDelCielo)
      __zr.pausar()
      const R = new __zr.THREE.Raycaster()
      const solidos = []
      __zr.scene.traverseVisible(o => { if (o.isMesh && !o.isInstancedMesh && !o.isSkinnedMesh && !/ambiente/.test(o.name) && !o.material.transparent && !/^(cielo|brillo-haz)/.test(o.material.name ?? '') && o.geometry.attributes.position.count > 50) solidos.push(o) })
      let antes = null, choques = 0, seVen = 0, pasos = 0, con = 0, bajo = 99, alto = 0, donde = []
      const cam = __zr.camera; cam.updateMatrixWorld()
      const v = new __zr.THREE.Vector3(), d = new __zr.THREE.Vector3()
      for (let t = 0; t < 600; t += 0.1) {
        aves.update(0.1)
        pasos++
        if (pasos % 3) continue
        const ahora = aves.estado().sitios
        let alguna = false
        ahora.forEach((p, i) => {
          v.fromArray(p); bajo = Math.min(bajo, p[1]); alto = Math.max(alto, p[1])
          const q = v.clone().project(cam)
          if (q.z < 1 && Math.abs(q.x) < 1 && Math.abs(q.y) < 0.95) alguna = true
          if (antes && antes.length === ahora.length && t < 200) {
            d.fromArray(antes[i]); const l = d.distanceTo(v)
            if (l > 0.01 && l < 8) {
              R.set(d, v.clone().sub(d).normalize()); R.far = l
              const x = R.intersectObjects(solidos, false)[0]
              if (x) { choques++; if (donde.length < 3) donde.push([x.object.name + '/' + x.object.material.name, ...p]) }
            }
          }
        })
        if (ahora.length) con++
        if (alguna) seVen++
        antes = ahora
      }
      const e = aves.estado()
      return JSON.stringify({ lugar: __zr.niveles[${n}].name, choques, seVen: +(seVen / pasos * 3).toFixed(2), vuelan: +(con / pasos * 3).toFixed(2), ronda: e.ronda, bajo, alto, donde })
    `))
  }
}
