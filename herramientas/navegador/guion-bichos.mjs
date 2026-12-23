// Los animales pequeños de cerca, corriendo y parados, y el corro de palomas.
//   $env:NIVEL = 5; node herramientas/navegador/movil.mjs herramientas/navegador/guion-bichos.mjs
// Deja vistas/bicho-<animal>-<momento>.jpg y dice por dónde anda el corro y si se espanta.
export default async ({ evaluar, espera }) => {
  const n = Number(process.env.NIVEL ?? 5)
  await evaluar(`__zr.desbloquearTodo(); __zr.start(${n})`); await espera(1500)
  await evaluar(`__zr.start(${n})`)
  for (let i = 0; i < 60; i++) { if (await evaluar(`return __zr.world.escenarioListo?.() ?? true`)) break; await espera(400) }
  await evaluar(`__zr.sinVuelo(); __zr.despausar()`)
  await espera(500)
  const foto = (nombre, desde, hacia) => evaluar(`
    const C = __zr.camera, cerca = C.near, p = C.position.clone(), q = C.quaternion.clone()
    C.near = 0.03; C.updateProjectionMatrix(); C.position.set(${desde}); C.lookAt(${hacia}); C.updateMatrixWorld()
    __zr.renderer.render(__zr.scene, C)
    const datos = __zr.renderer.domElement.toDataURL('image/jpeg', 0.9)
    C.position.copy(p); C.quaternion.copy(q); C.near = cerca; C.updateProjectionMatrix()
    return await (await fetch('/__foto', { method: 'POST', body: JSON.stringify({ nombre: '${nombre}.jpg', datos }) })).text()`)
  for (const k of ['lagartija', 'cangrejo', 'liebre']) {
    await evaluar(`const { HECHURAS } = await import('/src/systems/bichos.js'); window.__b?.removeFromParent(); const b = window.__b = HECHURAS.${k}(); b.position.set(0, 0.02, 0); __zr.scene.add(b); for (let i = 0; i < 25; i++) b.userData.mover(0.016, 3)`)
    const d = k === 'liebre' ? 1 : 0.62
    await foto(`bicho-${k}-0`, [d, d * 0.7, -d * 0.6], [0, 0.12, 0])
    await evaluar(`for (let i = 0; i < 7; i++) __b.userData.mover(0.016, 3)`)
    await foto(`bicho-${k}-1`, [d, d * 0.35, -d * 0.35], [0, 0.12, 0])
    await evaluar(`for (let i = 0; i < 40; i++) __b.userData.mover(0.016, 0)`)
    await foto(`bicho-${k}-2`, [d * 0.8, d * 0.5, -d * 0.9], [0, 0.12, 0])
  }
  await evaluar(`__b.removeFromParent()`)
  let e
  for (let i = 0; i < 60; i++) { e = await evaluar(`for (let k = 0; k < 5; k++) __zr.ambientePaso(0.1); return __zr.corroDePrueba.estado()`); if (e.fase === 'suelo') break; await espera(40) }
  await evaluar(`for (let i = 0; i < 20; i++) __zr.ambientePaso(0.03)`)
  e = await evaluar(`return __zr.corroDePrueba.estado()`)
  console.log(e.fase, JSON.stringify(e.donde))
  if (e.fase !== 'suelo') return
  const [x, y, z] = e.donde[0]; const s = Math.sign(x) || 1
  await foto('bicho-corro-0', [x - s * 2, y + 1.1, z + 2], [x, y + 0.1, z])
  await evaluar(`__zr.corroDePrueba.espantar(${x - s}, ${z + 1}); for (let i = 0; i < 24; i++) __zr.ambientePaso(0.03)`)
  await foto('bicho-corro-1', [x - s * 3, y + 1.3, z + 4], [x, y + 1.6, z - 1])
  console.log(await evaluar(`for (let i = 0; i < 400; i++) __zr.ambientePaso(0.03); return __zr.corroDePrueba.estado().fase`))
}
