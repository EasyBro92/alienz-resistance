// La torre alien: cómo se ve jugando y cómo se derrumba en el asalto final.
//
//   $env:NIVELES = "0,9"; node herramientas/navegador/movil.mjs herramientas/navegador/guion-torre.mjs --ancho 412 --alto 860
//
// Deja `vistas/torre/<nivel>-<momento>.jpg`. `SOLO=si` hace solo la foto de jugando
// (para repasar muchos mapas). Dice cuántos trozos han caído y cuánto tarda el fotograma.
import { mkdirSync, copyFileSync, unlinkSync } from 'node:fs'
export default async ({ evaluar, foto, espera }) => {
  const niveles = (process.env.NIVELES ?? '0').split(',').map(Number)
  mkdirSync('vistas/torre', { recursive: true })
  await evaluar(`document.getElementById('bienvenida-luego')?.click()`)
  await evaluar(`__zr.desbloquearTodo()`)
  const sacar = async n => { await foto('torre-' + n); copyFileSync(`vistas/torre-${n}.jpg`, `vistas/torre/${n}.jpg`); unlinkSync(`vistas/torre-${n}.jpg`) }
  for (const n of niveles) {
    await evaluar(`__zr.start(${n})`)
    for (let i = 0; i < 80; i++) { if (await evaluar(`return (__zr.world.escenarioListo?.() ?? true) && !!__zr.world.baseActual()?.userData.listo`)) break; await espera(400) }
    await espera(600)
    await evaluar(`__zr.sinVuelo(); __zr.despausar(); __zr.economy.add(9000)`)
    await espera(900)
    await sacar(`${n}-jugando`)
    if (process.env.SOLO) { console.log(n, 'foto'); continue }
    await evaluar(`'rifle,sniper,shotgun,gunner,mortar,rifle,archer'.split(',').forEach((k, i) => __zr.place(k, i % 5, Math.floor(i / 5)))`)
    await espera(2200)
    await evaluar(`for (const z of __zr.zombies) z.dead = true; __zr.zombies.length = 0; __zr.asaltarYa()`)
    const hasta = async (fase, t) => { for (let i = 0; i < 400; i++) { const a = await evaluar(`const a = __zr.asalto(); return a ? a.fase + ' ' + a.t : 'nada 0'`); const [f, s] = a.split(' '); if (f === 'nada' || (f === fase && +s >= t) || (fase === 'fuego' && f === 'fin')) return a; await espera(60) } }
    for (const [fase, t, nombre] of [['fuego', 0.4, 'a-entera'], ['fuego', 3.9, 'b-medio'], ['fuego', 7, 'c-casi'], ['fin', 0.12, 'd-revienta'], ['fin', 0.9, 'e-cae'], ['fin', 2.3, 'f-ruina']]) {
      const a = await hasta(fase, t)
      await sacar(`${n}-${nombre}`)
      console.log(n, nombre, a)
    }
  }
}
