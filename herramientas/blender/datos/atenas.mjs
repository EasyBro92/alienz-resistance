// La Acrópolis y Atenas según su plano (OpenStreetMap, ODbL):
//   node herramientas/blender/datos/atenas.mjs <edificios.json> <lo demás.json> <cimas.json> [foto.jpg]
// Se mira a la fachada oeste del Partenón, en su propio eje (77° este): -z es hacia el este y +x
// hacia el sur. El canto del estilóbato queda en z = -62, como estaba. Alturas: el suelo del
// campo, y = 0, es la roca delante del templo (154 m sobre el mar).
// Saca atenas-ladera.webp (lo mismo, de cerca y al doble de fino), atenas.json (edificios que se ven desde el vuelo, murallas, cimas, árboles, sitios) y
// atenas-plano.webp: la ciudad y las laderas vistas desde arriba.
import fs from 'node:fs'
import sharp from 'sharp'
import { RAIZ, abre, formas, cierra, simple, area, r1, dibuja } from './plano.mjs'
const ESTE = { hacia: [70.7, 16.3], centro: [0, 0], zp: -62 }, O = [23.72621455, 37.97143005]
const [A, B, C] = process.argv.slice(2, 5).map(f => abre(f, O, ESTE))
const r2 = f => f.map(q => q.map(r1)), linea = A.linea, cen = p => [p.reduce((s, q) => s + q[0], 0) / p.length, p.reduce((s, q) => s + q[1], 0) / p.length]
const sale = { casas: [], muros: [], arboles: [], cimas: [], sitios: {}, arboleda: [], roca: [], hierba: [] }, calles = [], parques = []
// Desde dónde se mira en el vuelo: lo que no cae en ninguna de estas cuñas no se levanta.
const CAMARAS = [[340, 430, -5, -85], [175, 262, 0, -88], [22, 132, 0, -62], [-2, 43, 0, -40]]
const seVe = (x, z) => CAMARAS.some(([a, b, c, d]) => { const u = [x - a, z - b], v = [c - a, d - b], l = Math.hypot(...u); return l < 2600 && (u[0] * v[0] + u[1] * v[1]) / l / Math.hypot(...v) > Math.cos(31 * Math.PI / 180) })
const SITIOS = { 910010406: 'partenon', 910010334: 'erecteion', 910010374: 'beule', 426887028: 'agripa', 10973697: 'dioniso', 144928419: 'eumenes', 144928421: 'pericles', 144928412: 'zeus', 144928413: 'roma', 144928418: 'arreforion', 144928414: 'pandion', 442128059: 'filopapo', 975219800: 'atalo', 63765671: 'olimpieo', 12352554: 'nike', 12352555: 'propileos', 13249184: 'herodes', 9919585: 'zapio', 151574664: 'x' }
const visto = new Set()
for (const e of [...A.elementos, ...B.elementos]) {
  const t = e.tags ?? {}; if (visto.has(e.type + e.id)) continue; visto.add(e.type + e.id)
  if (e.type === 'node') { if (t.natural === 'tree') sale.arboles.push(linea([e])[0].map(r1)); continue }
  const fs_ = formas(e, linea)
  if (SITIOS[e.id]) { sale.sitios[SITIOS[e.id]] = fs_.map(f => r2(simple(f, 0.3))); if (e.id !== 975219800) continue }
  if (t['building:part'] && !t.building) continue
  for (const f of fs_) {
    if (f.length < 2) continue
    if (/wall/.test(t.barrier ?? '')) { sale.muros.push({ p: r2(simple(f, 0.8)), q: t.barrier, n: t['name:en'] ?? t.name }); continue }
    if (t.building) {
      const p = cierra(f, 1.1), a = area(p), [x, z] = cen(p); if (p.length < 3 || a < 45 || !seVe(x, z) || Math.hypot(x + 4, z + 62) < 90) continue
      sale.casas.push({ p: r2(p), a: Math.round(a), n: +(t['building:levels'] ?? 0) || 0, h: parseFloat(t.height) || 0, r: t.building === 'church' ? 1 : 0 })
    } else if (t.highway) calles.push({ p: r2(simple(f, 0.8)), w: /prim|sec/.test(t.highway) ? 15 : /tert/.test(t.highway) ? 11 : /ped|liv/.test(t.highway) ? 6 : 7.5 })
    else if (/wood|scrub/.test(t.natural ?? '') || t.landuse === 'forest') sale.arboleda.push(r2(cierra(f, 2)))
    else if (/bare_rock|cliff|stone/.test(t.natural ?? '')) { if (t.natural !== 'cliff') sale.roca.push(r2(cierra(f, 1))) }
    else if (t.landuse === 'grass' || t.natural === 'grassland') sale.hierba.push(r2(cierra(f, 1)))
    else if (t.leisure) parques.push(r2(cierra(f, 2)))
  }
}
for (const e of C.elementos) { const [x, z] = linea([e])[0]; if (+e.tags.ele > 90) sale.cimas.push([Math.round(x), Math.round(z), +e.tags.ele, e.tags['name:en'] ?? e.tags.name ?? '']) }
// --- el plano pintado
const S = [-1900, -2500, 2800, 3200]; sale.plano = S
let az = 7; const rnd = () => (az = (az * 16807) % 2147483647) / 2147483647, de = l => l[Math.floor(rnd() * l.length)]
const d = (p, z = 1) => 'M' + p.map(q => q.join(' ')).join('L') + (z ? 'z' : ''), cap = (l, c, ex = '') => l.length ? `<path d="${l.map(p => d(p)).join('')}" fill="${c}" ${ex}/>` : ''
const copas = (l, dens, tonos, r0, r1_) => l.map(p => { const xs = p.map(q => q[0]), zs = p.map(q => q[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), z0 = Math.min(...zs), z1 = Math.max(...zs), n = Math.min(5000, (x1 - x0) * (z1 - z0) / dens); let s = ''; for (let k = 0; k < n; k++) { const x = x0 + rnd() * (x1 - x0), z = z0 + rnd() * (z1 - z0); let i = false; for (let a = 0, b = p.length - 1; a < p.length; b = a++) if ((p[a][1] > z) !== (p[b][1] > z) && x < (p[b][0] - p[a][0]) * (z - p[a][1]) / (p[b][1] - p[a][1]) + p[a][0]) i = !i; if (i) { const r = r0 + rnd() * (r1_ - r0); s += `<circle cx="${r1(x - r * 0.5)}" cy="${r1(z + r * 0.35)}" r="${r1(r)}" fill="#2b2a20" fill-opacity=".35"/><circle cx="${r1(x)}" cy="${r1(z)}" r="${r1(r)}" fill="${de(tonos)}"/>` } } return s }).join('')
const PINO = ['#4c5836', '#3f4c2d', '#58633d', '#465232', '#66704a'], TEJ = ['#dcd6ca', '#cfc8ba', '#e4dfd5', '#c6bfb2', '#d5cdbd', '#b9b2a6', '#c9a98f', '#b9785a']
let v = `<rect x="${S[0]}" y="${S[1]}" width="${S[2]}" height="${S[3]}" fill="#a89f8f"/>`
for (let k = 0; k < 2600; k++) v += `<circle cx="${r1(S[0] + rnd() * S[2])}" cy="${r1(S[1] + rnd() * S[3])}" r="${r1(2 + rnd() * 5)}" fill="${de(['#6d7350', '#7c7f5c', '#8b8768', '#b3a78f'])}"/>`
v += cap(parques, '#a29a74') + cap(sale.hierba, '#aaa078') + copas(parques, 90, PINO, 2, 4.5)
for (const [c, ex] of [['#c4bcae', 3.4], ['#85817b', 0]]) for (const k of calles) v += `<path d="${d(k.p, 0)}" fill="none" stroke="${c}" stroke-width="${k.w + ex}" stroke-linejoin="round" stroke-linecap="round"/>`
v += cap(sale.arboleda, '#9c9069') + cap(sale.roca, '#c9bfae') + copas(sale.arboleda, 52, PINO, 2, 5)
v += sale.casas.map(c => `<path d="${d(c.p)}" fill="${de(TEJ)}"/>`).join('')
const L = [-420, -480, 840, 960]; sale.ladera = L
const pinta = (q, w, h, a) => sharp(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${q.join(' ')}" width="${w}" height="${h}" preserveAspectRatio="none">${v}</svg>`), { limitInputPixels: false, unlimited: true }).removeAlpha().webp({ quality: 86 }).toFile(RAIZ + a)
await pinta(S, 2240, 2560, 'atenas-plano.webp'); await pinta(L, 1680, 1920, 'atenas-ladera.webp')
fs.writeFileSync(RAIZ + 'atenas.json', JSON.stringify(sale))
console.log(Object.entries(sale).map(([k, q]) => k + ' ' + (q.length ?? Object.keys(q))).join(' · '), '· vértices', sale.casas.reduce((n, c) => n + c.p.length, 0))
for (const [k, q] of Object.entries(sale.sitios)) console.log(k, JSON.stringify(q).slice(0, k === 'propileos' || k === 'herodes' ? 900 : 260))
console.log(JSON.stringify(sale.cimas.filter(c => c[2] > 250 || Math.hypot(c[0], c[1]) < 2500)))
await dibuja(process.argv[5] ?? 'vistas/atenas-plano.png', [-230, -330, 560, 560], [...sale.arboleda.map(p => [p, '#cdb']), ...sale.roca.map(p => [p, '#ddc']), ...calles.map(c => [c.p, 'none', `stroke="#bbb" stroke-width="${c.w}"`]), ...sale.casas.map(c => [c.p, '#b9a']), ...Object.values(sale.sitios).flat().map(p => [p, '#c52']), ...sale.muros.map(m => [m.p, 'none', 'stroke="#06c" stroke-width="1.6"']), [[[-9.2, -62], [9.2, -62], [9.2, 12], [-9.2, 12], [-9.2, -62]], 'none', 'stroke="red"']], sale.arboles.map(p => [...p, 2, '#282']))
await sharp(RAIZ + 'atenas-plano.webp').resize(900).jpeg().toFile('vistas/atenas-ciudad.jpg')
