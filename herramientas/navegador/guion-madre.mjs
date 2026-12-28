// LA MADRE por arriba, de frente y de lado, andando en dos momentos del paso y
// atacando: que ninguna pata se rasgue ni arrastre a otra ni al lomo.
//   COMPRIMIDOS=si node herramientas/navegador/movil.mjs herramientas/navegador/guion-madre.mjs
// Con COMPRIMIDOS usa los modelos de dist/ (los que se publican; antes, `npm run
// build`): hay fallos que solo salen con ellos. Deja vistas/madre-<modo>.jpg y dice
// cuánto se estira la arista que más se estira (lo rasgado pasa de 0,3).
export default async ({ evaluar, espera }) => {
  const modo = process.env.COMPRIMIDOS === 'si' ? 'publicada' : 'suelta'
  if (modo === 'publicada') await evaluar(`const f = window.fetch; window.fetch = (r, o) => { const u = String(r.url ?? r); return /\\/models\\/[^/]+\\.glb/.test(u) && !u.includes('/dist/') ? f(u.replace('/models/', '/dist/models/'), o) : f(r, o) }`)
  await evaluar(`__zr.desbloquearTodo(); __zr.start(0)`); await espera(1500)
  console.log(modo, await evaluar(`
    const z = __zr; const e = ms => new Promise(r => setTimeout(r, ms)); z.start(0); await e(1500); z.sinVuelo(); z.despausar()
    const b = await z.meter('boss', 2); b.mesh.position.set(0, 0, -14); b.suelo = 0
    for (let i = 0; i < 6; i++) z.simulate(1 / 40)
    z.pausar()
    const { THREE, renderer, scene } = z; const u = b.mesh.userData; const cam = new THREE.PerspectiveCamera(32, 1, 0.1, 400)
    const luz = new THREE.DirectionalLight(0xffffff, 1.5); scene.add(luz)
    const L = document.createElement('canvas'); L.width = 1500; L.height = 1500; const g = L.getContext('2d')
    renderer.setPixelRatio(1); renderer.setSize(500, 500, false)
    let piel; b.mesh.traverse(o => { if (o.isSkinnedMesh && !o.userData.coraza) piel ??= o })
    const I = piel.geometry.index, A = new THREE.Vector3(), B = new THREE.Vector3(), po = piel.geometry.attributes.position
    const partes = []
    for (let f = 0; f < 3; f++) {
      u.andando = f < 2; u.fasePaso = [2.2, 3.8, 1.2][f]; u.ataqueFase = 0.9
      const vistas = [[0, 4, 15], [12, 5, 9], [0, 17, 0.5]]
      for (let v = 0; v < 3; v++) {
        const p = b.mesh.position; cam.position.set(p.x + vistas[v][0], vistas[v][1], p.z + vistas[v][2]); cam.lookAt(p.x, 1.4, p.z); cam.updateMatrixWorld()
        luz.position.copy(cam.position); luz.target = b.mesh
        for (let i = 0; i < (v ? 2 : 16); i++) { renderer.render(scene, cam); await e(40) }
        renderer.render(scene, cam); g.drawImage(renderer.domElement, v * 500, f * 500)
      }
      let peor = 0, malas = 0
      for (let i = 0; i < I.count; i++) {
        const a = I.getX(i), c = I.getX(i % 3 === 2 ? i - 2 : i + 1)
        const antes = A.fromBufferAttribute(po, a).distanceTo(B.fromBufferAttribute(po, c))
        const d = piel.applyBoneTransform(a, A.fromBufferAttribute(po, a)).distanceTo(piel.applyBoneTransform(c, B.fromBufferAttribute(po, c))) - antes
        if (d > 0.12) malas++
        peor = Math.max(peor, d)
      }
      partes.push('estirón ' + peor.toFixed(2) + ' (' + malas + ' aristas)')
    }
    await fetch('/__foto', { method: 'POST', body: JSON.stringify({ nombre: 'madre-${modo}.jpg', datos: L.toDataURL('image/jpeg', 0.88) }) })
    return partes.join(' · ') + '\\n' + (window.__madre ?? []).join('\\n')`))
}
