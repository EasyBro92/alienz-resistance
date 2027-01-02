// El Largo de São Sebastião y el Teatro Amazonas según su plano (OpenStreetMap, ODbL):
//   node herramientas/blender/datos/manaos.mjs <descarga.json> ["x0 z0 ancho alto"] [foto.png]
// Se mira a la fachada del teatro (da al este, a la plaza), girado 8,3° hacia el norte: así el
// monumento de la Apertura de los Puertos, que está en el eje, cae a la izquierda del campo y se
// ve también el costado del teatro. El pórtico queda en (-1,2, -82): corrido un poco, para que los escalones del monumento no pisen el campo.
import fs from 'node:fs'
import { RAIZ, abre, formas, cierra, simple, junta, area, r1, dibuja } from './plano.mjs'
const TEATRO = [-60.0234, -3.1302]
const { elementos, linea } = abre(process.argv[2], TEATRO, { hacia: [-0.9895, -0.1444], centro: [33.73, -8.46], zp: -82 })
const sale = { edificios: [], agua: [], calles: [], arboles: [], sitios: {} }
const NOMBRES = { 'Teatro Amazonas': 'teatro', 'San Sebastian cathedral': 'iglesia', 'Sebastião': 'monumento', 'Palácio da Justiça': 'justicia', 'Hotel Manaos': 'hotel' }
const r2 = f => f.map(q => q.map(r1)), CERCA = q => Math.abs(q[0]) < 3600 && Math.abs(q[1] + 82) < 3600
let orillas = []
for (const e of elementos) {
  const t = e.tags ?? {}
  if (e.type === 'node') {
    const p = linea([e])[0].map(r1)
    if (t.natural === 'tree') sale.arboles.push(p); else if (t.name) sale.sitios[t.name] = p
    continue
  }
  if (e.id === 9845896) {                                   // el río Negro: solo los trozos de orilla de aquí
    for (const m of e.members) if (m.geometry) {
      let c = []
      for (const q of linea(m.geometry.filter(Boolean))) { if (CERCA(q)) c.push(q); else if (c.length) { orillas.push(c); c = [] } }
      if (c.length > 1) orillas.push(c)
    }
    continue
  }
  if (e.type === 'relation' && !t.building) continue
  for (const f of formas(e, linea)) {
    if (t.natural === 'water') { const p = cierra(f, 3); if (area(p) > 4000) sale.agua.push(r2(p)) }
    else if (t.building || t['building:part'] || t.historic) {
      const p = cierra(f, 0.6); if (p.length < 3 || area(p) < 30) continue
      sale.edificios.push({ p: r2(p), n: +(t['building:levels'] ?? 0) || 0, h: parseFloat(t.height) || 0, a: Math.round(area(p)), ...(NOMBRES[t.name] ? { q: NOMBRES[t.name] } : t.name ? { m: t.name } : {}) })
    } else if (t.leisure) { if (area(f) > 300) (sale.parques ??= []).push({ p: r2(cierra(f, 1)), n: t.name }) }
    else if (t.highway) sale.calles.push({ p: r2(simple(f, 0.6)), w: /prim|sec|tert/.test(t.highway) ? 10 : /foot|steps/.test(t.highway) ? 4 : 7, ...(t.name ? { n: t.name } : {}) })
  }
}
orillas = junta(orillas).map(f => r2(simple(f, 12))).filter(f => f.length > 1).sort((a, b) => b.length - a.length)
console.log('orillas', orillas.length, orillas.slice(0, 8).map(f => f.length + ': ' + f[0] + ' → ' + f.at(-1)).join(' | '))
sale.orillas = orillas.slice(0, 8)
fs.writeFileSync(RAIZ + 'manaos.json', JSON.stringify(sale))
console.log(Object.entries(sale).map(([k, v]) => k + ' ' + (v.length ?? Object.keys(v).length)).join(' · '))
for (const e of sale.edificios) if (e.q) console.log(e.q, JSON.stringify(e.p))
await dibuja(process.argv[4] ?? 'vistas/manaos-plano.png', (process.argv[3] ?? '-110 -170 220 220').split(' ').map(Number), [
  ...(sale.parques ?? []).map(p => [p.p, '#cdb']), ...sale.agua.map(p => [p, '#9bd']), ...sale.orillas.map(p => [p, 'none', 'stroke="#06c" stroke-width="12"']), ...sale.calles.map(c => [c.p, 'none', `stroke="#aaa" stroke-width="${c.w}"`]),
  ...sale.edificios.map(e => [e.p, e.q ? '#c52' : '#b9a', 'stroke="#0006" stroke-width=".3"']),
  [[[-9.2, -62], [9.2, -62], [9.2, 12], [-9.2, 12], [-9.2, -62]], 'none', 'stroke="red"']],
[...sale.arboles.map(p => [...p, 1.8, '#282']), [12.6, -44, 5, '#0a08']])
