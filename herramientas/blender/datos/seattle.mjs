// Pike Place Market según su plano (OpenStreetMap, ODbL):
//   node herramientas/blender/datos/seattle.mjs <descarga.json> ["x0 z0 ancho alto"]
// Se mira por Pike Street abajo, de la Primera Avenida al mercado: el rumbo es el de la calle y
// el (0, -73) es el reloj del PUBLIC MARKET. A la espalda, el centro; detrás, la bahía.
import fs from 'node:fs'
import { RAIZ, abre, formas, cierra, simple, junta, area, r1, dibuja } from './plano.mjs'
const RELOJ = [-122.3406591, 47.6085383]
const { elementos, linea } = abre(process.argv[2], RELOJ, { hacia: [-0.848, -0.530], centro: [0, 0], zp: -73 })
const sale = { edificios: [], costa: [], muelles: [], calles: [], arboles: [], sitios: {} }
const NOMBRES = { 'Corner Market': 'esquina', 'Sanitary Public Market': 'sanitary', 'Triangle Building': 'triangulo', MarketFront: 'frente', 'Pike Place Market Parking': 'parking', 'Space Needle': 'aguja', 'Market Heritage Center': 'herencia', 'Inn at the Market Building': 'inn' }
const r2 = f => f.map(q => q.map(r1))
for (const e of elementos) {
  const t = e.tags ?? {}
  if (e.type === 'node') {
    const p = linea([e])[0].map(r1)
    if (t.natural === 'tree') sale.arboles.push(p); else if (t.name) sale.sitios[t.name] = p
    continue
  }
  for (const f of formas(e, linea)) {
    if (t.natural === 'coastline') sale.costa.push(f)
    else if (t.man_made === 'pier') { const p = cierra(f, 0.8); if (area(p) > 80) sale.muelles.push(p) }
    else if (t.building || t['building:part']) {
      const p = cierra(f, 0.6); if (p.length < 3 || area(p) < 30) continue
      const n = +(t['building:levels'] ?? 0) || 0, h = parseFloat(t.height) || 0
      sale.edificios.push({ p, n, h, a: Math.round(area(p)), c: t.building ?? 'parte', ...(t['building:part'] ? { parte: 1, min: parseFloat(t.min_height) || 0 } : {}), ...(NOMBRES[t.name] ? { q: NOMBRES[t.name] } : t.name ? { m: t.name } : {}) })
    } else if (t.highway && !/footway/.test(t.highway)) sale.calles.push({ p: r2(simple(f, 0.6)), w: /prim|sec/.test(t.highway) ? 12 : 6, ...(t.name ? { n: t.name } : {}) })
  }
}
// La tierra firme: la orilla más larga, de lado a lado, cerrada por detrás de la ciudad.
sale.costa = junta(sale.costa).map(f => r2(simple(f, 1.0))).sort((a, b) => b.length - a.length)
const orilla = sale.costa[0][0][0] < sale.costa[0].at(-1)[0] ? sale.costa[0] : sale.costa[0].toReversed()
console.log('orilla de', orilla[0], 'a', orilla.at(-1), orilla.length, 'puntos; otras', sale.costa.slice(1, 5).map(c => c.length + ':' + c[0] + '→' + c.at(-1)).join(' | '))
const dentro = orilla.filter(q => q[0] > -1500 && q[0] < 1500 && q[1] > -1500)
sale.tierra = [...dentro, [1500, dentro.at(-1)[1]], [1500, 1500], [-1500, 1500], [-1500, dentro[0][1]]]
delete sale.costa
fs.writeFileSync(RAIZ + 'seattle.json', JSON.stringify(sale))
console.log(Object.entries(sale).map(([k, v]) => k + ' ' + (v.length ?? Object.keys(v).length)).join(' · ')); console.log(JSON.stringify(sale.sitios))
await dibuja(process.argv[4] ?? 'vistas/seattle-plano.png', (process.argv[3] ?? '-110 -170 220 220').split(' ').map(Number), [
  ...sale.muelles.map(p => [p, '#dcb']), ...sale.calles.map(c => [c.p, 'none', `stroke="#aaa" stroke-width="${c.w}"`]),
  ...sale.edificios.map(e => [e.p, e.parte ? '#8ac8' : e.q ? '#c52' : '#b9a', 'stroke="#0006" stroke-width=".3"']), [sale.tierra, 'none', 'stroke="#06c" stroke-width="3"'],
  [[[-9.2, -62], [9.2, -62], [9.2, 12], [-9.2, 12], [-9.2, -62]], 'none', 'stroke="red"']],
[...sale.arboles.map(p => [...p, 1.5, '#282']), ...Object.values(sale.sitios).map(p => [...p, 1.2, '#f0f']), [12.6, -44, 5, '#0a08']])
