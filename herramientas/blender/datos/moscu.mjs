// La Plaza Roja según su plano (OpenStreetMap, ODbL):
//   node herramientas/blender/datos/moscu.mjs <descarga.json> ["x0 z0 ancho alto"]
// Se mira a lo largo de la plaza, hacia San Basilio: el rumbo es el de la muralla entre la
// torre del Senado y la Spásskaya. El Kremlin queda a la derecha y los GUM a la izquierda.
import fs from 'node:fs'
import { RAIZ, abre, formas, cierra, simple, area, r1, dibuja } from './plano.mjs'
const ORIGEN = [37.6215, 55.7530], BASILIO = [97.9, -57.0], CORRE = 0
const { elementos, linea, juego } = abre(process.argv[2], ORIGEN, { hacia: [0.726, -0.688], centro: BASILIO, zp: -112 })
const sale = { edificios: [], muralla: [], agua: [], hierba: [], arboles: [], calles: [], torres: [] }
const NOMBRES = { 'GUM department store': 'gum', 'Historical Museum': 'museo', 'Saviour Tower': 'spasskaya', 'Senate Tower': 'senado', "Vladimir Lenin's Mausoleum": 'mausoleo', 'Place of Execution': 'lobnoye', 'Grand Kremlin Palace': 'palacio', 'Ivan the Great Bell Tower': 'ivan', "Saint Basil's Cathedral": 'basilio' }
for (const e of elementos) {
  const t = e.tags ?? {}
  if (e.type === 'node') { sale.arboles.push(linea([e])[0].map(r1)); continue }
  if (t['building:part']) continue
  for (const f of formas(e, linea)) {
    if (t.barrier === 'city_wall') sale.muralla.push(simple(f, 0.8).map(q => q.map(r1)))
    else if (t.natural === 'water') { const p = cierra(f, 1.5); if (area(p) > 300) sale.agua.push(p) }
    else if (t.building) {
      const p = cierra(f, 0.8); if (p.length < 3 || area(p) < 40) continue
      sale.edificios.push({ p, n: +(t['building:levels'] ?? 0) || 0, h: +t.height || 0, a: Math.round(area(p)), c: t.building, ...(NOMBRES[t['name:en']] ? { q: NOMBRES[t['name:en']] } : t['name:en'] ? { m: t['name:en'] } : {}) })
    } else if (t.leisure || t.landuse) { const p = cierra(f, 1.2); if (area(p) > 60) sale.hierba.push(p) }
    else if (t.highway && t.highway !== 'pedestrian') sale.calles.push({ p: simple(f, 0.8).map(q => q.map(r1)), w: /prim|sec/.test(t.highway) ? 9 : 6 })
  }
}
fs.writeFileSync(RAIZ + 'moscu.json', JSON.stringify(sale))
console.log(Object.entries(sale).map(([k, v]) => k + ' ' + v.length).join(' · '))
for (const e of sale.edificios) if (e.q) { const x = e.p.map(p => p[0]), z = e.p.map(p => p[1]); console.log(e.q, 'n', e.n, 'h', e.h, 'x', Math.min(...x), Math.max(...x), 'z', Math.min(...z), Math.max(...z)) }
for (const [n, x, y] of [['central', 97.9, -57.2], ['norte', 92.2, -45.1], ['sur', 104.5, -69.7], ['este', 110.8, -50.8], ['oeste', 84.9, -64.3], ['d1', 93.9, -67.8], ['d2', 109.1, -60], ['d3', 102.2, -46.8], ['d4', 87.1, -54.6], ['campanario', 125, -60.7], ['capilla', 109.1, -43.1]]) console.log(n, juego([x, y]).map(r1).join(', '))
await dibuja('vistas/moscu-plano.png', (process.argv[3] ?? '-200 -250 460 460').split(' ').map(Number), [
  ...sale.agua.map(p => [p, '#9cf']), ...sale.hierba.map(p => [p, '#bd9']), ...sale.calles.map(c => [c.p, 'none', `stroke="#aaa" stroke-width="${c.w}"`]),
  ...sale.edificios.map(e => [e.p, e.q ? '#c52' : '#b9a']), ...sale.muralla.map(p => [p, 'none', 'stroke="#700" stroke-width="3"']), [[[-9.2, -62], [9.2, -62], [9.2, 12], [-9.2, 12], [-9.2, -62]], 'none', 'stroke="red"'],
  [[[-7.6, -62], [7.6, -62], [7.6, -78], [-7.6, -78], [-7.6, -62]], 'none', 'stroke="#060"']], [...sale.arboles.map(p => [...p, 2, '#282']), [12.6, -44, 5, '#0a08']])
