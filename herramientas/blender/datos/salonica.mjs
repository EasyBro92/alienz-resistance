// Salónica según su plano (OpenStreetMap, ODbL):
//   node herramientas/blender/datos/salonica.mjs <edificios.json> <lo demás.json> <cimas.json> <costa.json> [más.json…]
// Se mira por el paseo de Nikis al sureste (rumbo 131,5): -z es a lo largo de la costa y +x, mar
// adentro. La Torre Blanca cae en (-6, -86). TRUCO: la de verdad está sesenta metros tierra
// adentro, con una plaza por delante, y el campo necesita el paseo recto junto al agua; así que
// la ciudad se arrima 28 m al mar y 47 hacia el sureste (`tuerce`), y pasada la torre vuelve
// poco a poco a su sitio. Ninguna calle se dobla más de lo que se nota.
// Saca salonica.json (edificios que se ven en el vuelo, murallas, árboles, costa, cimas, sitios) y
// salonica-plano.webp, la ciudad vista desde arriba.
import fs from 'node:fs'
import sharp from 'sharp'
import { RAIZ, abre, formas, cierra, simple, area, junta, r1, dibuja } from './plano.mjs'
const G = 131.5 * Math.PI / 180, E = { hacia: [Math.sin(G), Math.cos(G)], centro: [0, 0], zp: -86 }, O = [22.94838, 40.62633]
const [A, B, C, D, ...MAS] = process.argv.slice(2).map(f => abre(f, O, E))
const sm = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t) }
const tuerce = ([x0, z]) => { const x = x0 - 6, s = sm(-330, -10, z); return [x + 28.4 * s * (1 - sm(-25, 25, x)), z - 47 * s * (1 - sm(-10, 60, x))] }
const linea = g => A.linea(g).map(tuerce), r2 = f => f.map(q => q.map(r1)), cen = p => [p.reduce((s, q) => s + q[0], 0) / p.length, p.reduce((s, q) => s + q[1], 0) / p.length]
const sale = { parques: [], casas: [], muros: [], arboles: [], cimas: [], sitios: {}, costa: [], arboleda: [], hierba: [], agua: [] }, calles = [], parques = [], paseos = []
const CAMARAS = [[104, -107, -6, -86], [150, -30, -30, 6], [66, 104, 0, -44], [-2, 43, 0, -40]]
const seVe = (x, z, g = 31) => CAMARAS.some(([a, b, c, d]) => { const u = [x - a, z - b], v = [c - a, d - b], l = Math.hypot(...u); return l < 2700 && (u[0] * v[0] + u[1] * v[1]) / l / Math.hypot(...v) > Math.cos(g * Math.PI / 180) })
const SITIOS = { 19790720: 'teatro', 19855083: 'real', 730026417: 'torre', 59717047: 'ote', 162198041: 'macba', 135678907: 'arco', 27406327: 'demetrio', 27715355: 'sofia', 424777161: 'jardin' }
const visto = new Set()
for (const e of [A, B, ...MAS].flatMap(q => q.elementos)) {
  const t = e.tags ?? {}; if (visto.has(e.type + e.id)) continue; visto.add(e.type + e.id)
  if (e.type === 'node') { if (t.natural === 'tree') sale.arboles.push(linea([e])[0].map(r1)); continue }
  const nombre = (t['name:en'] ?? '') + ' ' + (t.name ?? ''), fs_ = formas(e, linea)
  if (/Rotunda|Rotonda|Ροτόντα/.test(nombre) && t.building) SITIOS[e.id] = 'rotonda'
  if (SITIOS[e.id]) { sale.sitios[SITIOS[e.id]] = fs_.map(f => r2(simple(f, 0.3))); if (!/macba|jardin/.test(SITIOS[e.id])) continue }
  if (t['building:part'] && !t.building) continue
  for (const f of fs_) {
    if (f.length < 2) continue
    if (/city_?wall/.test((t.barrier ?? '') + (t.historic ?? ''))) { if (Math.hypot(f[0][0], f[0][1] + 86) > 90) sale.muros.push(r2(simple(f, 1))); continue }
    if (t.barrier) continue
    if (t.building) {
      const p = cierra(f, 1.1), a = area(p), [x, z] = cen(p); if (p.length < 3 || a < 40 || !seVe(x, z)) continue
      if (x > -46 && z > -38 && z < 64) continue                                         // la primera línea del campo la hace el guion
      if (Math.hypot(x + 6, z + 86) < 46) continue
      sale.casas.push({ p: r2(p), a: Math.round(a), n: +(t['building:levels'] ?? 0) || 0, h: parseFloat(t.height) || 0, ...(/church|chapel/.test(t.building) ? { r: 1 } : {}) })
    } else if (t.highway) calles.push({ p: r2(simple(f, 0.8)), w: /trunk|prim/.test(t.highway) ? 14 : /sec/.test(t.highway) ? 13 : /tert/.test(t.highway) ? 10 : /ped|liv/.test(t.highway) ? 6 : 7 })
    else if (/wood|scrub|heath/.test(t.natural ?? '') || t.landuse === 'forest') sale.arboleda.push(r2(cierra(f, 2)))
    else if (t.natural === 'water') sale.agua.push(r2(cierra(f, 1)))
    else if (t.natural === 'tree_row') { for (let i = 1; i < f.length; i++) { const l = Math.hypot(f[i][0] - f[i - 1][0], f[i][1] - f[i - 1][1]), n = Math.max(1, Math.round(l / 8)); for (let k = 0; k < n; k++) sale.arboles.push([r1(f[i - 1][0] + (f[i][0] - f[i - 1][0]) * k / n), r1(f[i - 1][1] + (f[i][1] - f[i - 1][1]) * k / n)]) } }
    else if (t.landuse === 'grass' || t.natural === 'grassland') sale.hierba.push(r2(cierra(f, 1)))
    else if (t.leisure) parques.push(r2(cierra(f, 2)))
  }
}
sale.parques = parques.filter(p => Math.hypot(...cen(p)) < 1500)
for (const e of C.elementos) { const [x, z] = linea([e])[0]; if (+e.tags.ele > 60) sale.cimas.push([Math.round(x), Math.round(z), +e.tags.ele, e.tags['name:en'] ?? e.tags.name ?? '']) }
// La costa del golfo, en un solo trazo: la de la ciudad y Kalamariá (donde entra el campo la pone el guion).
const costa = junta(D.elementos.filter(e => e.geometry).map(e => linea(e.geometry))).sort((a, b) => b.length - a.length)
sale.costa = costa.filter(c => c.length > 30).map(c => r2(simple(c, 4)))
// --- el plano pintado
const S = [-2500, -2500, 2640, 3300]; sale.plano = S
let az = 7; const rnd = () => (az = (az * 16807) % 2147483647) / 2147483647, de = l => l[Math.floor(rnd() * l.length)]
const d = (p, z = 1) => 'M' + p.map(q => q.join(' ')).join('L') + (z ? 'z' : ''), cap = (l, c, ex = '') => l.length ? `<path d="${l.map(p => d(p)).join('')}" fill="${c}" ${ex}/>` : ''
const dentro = (p, x, z) => { let i = false; for (let a = 0, b = p.length - 1; a < p.length; b = a++) if ((p[a][1] > z) !== (p[b][1] > z) && x < (p[b][0] - p[a][0]) * (z - p[a][1]) / (p[b][1] - p[a][1]) + p[a][0]) i = !i; return i }
const copas = (l, dens, tonos, r0, r1_) => l.map(p => { const xs = p.map(q => q[0]), zs = p.map(q => q[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), z0 = Math.min(...zs), z1 = Math.max(...zs), n = Math.min(6000, (x1 - x0) * (z1 - z0) / dens); let s = ''; for (let k = 0; k < n; k++) { const x = x0 + rnd() * (x1 - x0), z = z0 + rnd() * (z1 - z0); if (dentro(p, x, z)) s += `<circle cx="${r1(x)}" cy="${r1(z)}" r="${r1(r0 + rnd() * (r1_ - r0))}" fill="${de(tonos)}"/>` } return s }).join('')
const VERDE = ['#4f6238', '#42542f', '#5d7040', '#4a5c36', '#6b7c4b'], AZO = ['#d9d3c8', '#cbc4b7', '#e1dcd2', '#c2bbae', '#b8a99a', '#c08a68', '#b57b5c']
let v = `<rect x="${S[0]}" y="${S[1]}" width="${S[2]}" height="${S[3]}" fill="#b1aa9d"/>`
for (let k = 0; k < 4200; k++) v += `<circle cx="${r1(S[0] + rnd() * S[2])}" cy="${r1(S[1] + rnd() * S[3])}" r="${r1(2 + rnd() * 5)}" fill="${de(['#6f7b52', '#7d8660', '#8d8b70', '#bdb5a5'])}"/>`
v += cap(parques, '#93a06b') + cap(sale.hierba, '#8b9c61') + copas(parques, 110, VERDE, 2, 4.5)
for (const [c, ex] of [['#cdc6ba', 4], ['#7f7d7a', 0]]) for (const k of calles) v += `<path d="${d(k.p, 0)}" fill="none" stroke="${k.w === 6 ? '#cbbfab' : c}" stroke-width="${k.w + ex}" stroke-linejoin="round" stroke-linecap="round"/>`
v += cap(sale.arboleda, '#8a8f5d') + copas(sale.arboleda, 52, VERDE, 2, 5) + cap(sale.agua, '#3d6f86')
v += sale.casas.map(c => `<path d="${d(c.p)}" fill="${de(AZO)}"/>`).join('') + sale.arboles.map(([x, z]) => `<circle cx="${x}" cy="${z}" r="3" fill="${de(VERDE)}"/>`).join('')
await sharp(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${S.join(' ')}" width="2112" height="2640" preserveAspectRatio="none">${v}</svg>`), { limitInputPixels: false, unlimited: true }).removeAlpha().webp({ quality: 86 }).toFile(RAIZ + 'salonica-plano.webp')
fs.writeFileSync(RAIZ + 'salonica.json', JSON.stringify(sale))
console.log(Object.entries(sale).map(([k, q]) => k + ' ' + (q.length ?? Object.keys(q))).join(' · '), '· vértices', sale.casas.reduce((n, c) => n + c.p.length, 0))
for (const [k, q] of Object.entries(sale.sitios)) console.log(k, JSON.stringify(q).slice(0, 170))
console.log('costa', sale.costa.map(c => [c.length, c[0], c.at(-1)].join(' ')).join(' | ').slice(0, 600)); console.log('cimas', JSON.stringify(sale.cimas.filter(c => Math.hypot(c[0], c[1]) < 9000)).slice(0, 1200))
const capas = [...parques.map(p => [p, '#cdb']), ...calles.map(c => [c.p, 'none', `stroke="#bbb" stroke-width="${c.w}"`]), ...sale.casas.map(c => [c.p, '#b9a']), ...Object.values(sale.sitios).flat().map(p => [p, '#c52']), ...sale.muros.map(m => [m, 'none', 'stroke="#06c" stroke-width="5"']), ...sale.costa.map(m => [m, 'none', 'stroke="#08f" stroke-width="3"']), [[[-9.2, -62], [7.4, -62], [7.4, 8], [-9.2, 8]], 'none', 'stroke="#f00" stroke-width="1.5"']]
await dibuja('vistas/salonica-plano.png', [-360, -460, 520, 620], capas); await dibuja('vistas/salonica-lejos.png', [-3000, -6000, 8000, 7600], capas)
await sharp(RAIZ + 'salonica-plano.webp').resize(900).jpeg().toFile('vistas/salonica-ciudad.jpg')
