// Del plano real de Lyon (OpenStreetMap, © OpenStreetMap contributors, ODbL) a metros
// del juego: node herramientas/blender/datos/lyon.mjs <descarga.json>
// El eje es el Pont Bonaparte: se mira de la Presqu'île al Viejo Lyon, así que -z es
// hacia el oeste (algo al norte), y el puente va de z = 33 a z = -82.
import fs from 'node:fs'
import sharp from 'sharp'
const RAIZ = decodeURIComponent(new URL('.', import.meta.url).pathname).replace(/^\/(\w:)/, '$1')
const KX = 111320 * Math.cos(45.76 * Math.PI / 180), KY = 111200
const O = [4.827988, 45.759639], S = [4.829357, 45.759247]
let dx = (O[0] - S[0]) * KX, dy = (O[1] - S[1]) * KY
const L = Math.hypot(dx, dy); dx /= L; dy /= L
export const aJuego = (lat, lon) => { const x = (lon - O[0]) * KX, y = (lat - O[1]) * KY; return [x * dy * 1 + y * -dx, -82 - (x * dx + y * dy)] }
const r1 = v => Math.round(v * 10) / 10
function simple (p, tol) {
  if (p.length < 4) return p
  let k = 0, m = 0; const [a, b] = [p[0], p.at(-1)]
  for (let i = 1; i < p.length - 1; i++) {
    const l = Math.hypot(b[0] - a[0], b[1] - a[1])
    const d = l < 1e-6 ? Math.hypot(p[i][0] - a[0], p[i][1] - a[1]) : Math.abs((b[0] - a[0]) * (a[1] - p[i][1]) - (a[0] - p[i][0]) * (b[1] - a[1])) / l
    if (d > m) { m = d; k = i }
  }
  return m < tol ? [a, b] : [...simple(p.slice(0, k + 1), tol).slice(0, -1), ...simple(p.slice(k), tol)]
}
const linea = g => g.map(q => aJuego(q.lat, q.lon))
const cierra = (p, tol) => { const h = p.length >> 1; const s = [...simple(p.slice(0, h + 1), tol).slice(0, -1), ...simple(p.slice(h), tol)]; if (Math.hypot(s[0][0] - s.at(-1)[0], s[0][1] - s.at(-1)[1]) < 0.3) s.pop(); return s.map(q => q.map(r1)) }
const area = p => Math.abs(p.reduce((s, a, i) => { const b = p[(i + 1) % p.length]; return s + a[0] * b[1] - b[0] * a[1] }, 0)) / 2
// Los anillos de una relación: se juntan los trozos por las puntas.
function anillos (rel) {
  const t = rel.members.filter(m => m.role !== 'inner' && m.geometry).map(m => linea(m.geometry)); const out = []
  const cerca = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) < 0.05
  while (t.length) {
    let c = t.shift(); let sigue = true
    while (sigue && !cerca(c[0], c.at(-1))) {
      sigue = false
      for (let i = 0; i < t.length; i++) {
        if (cerca(t[i][0], c.at(-1))) c = [...c, ...t[i].slice(1)]
        else if (cerca(t[i].at(-1), c.at(-1))) c = [...c, ...t[i].reverse().slice(1)]
        else continue
        t.splice(i, 1); sigue = true; break
      }
    }
    out.push(c)
  }
  return out
}
const j = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'))
const sale = { largo: r1(L), edificios: [], agua: [], bosque: [], hierba: [], arboles: [], calles: [] }
for (const e of j.elements) {
  const t = e.tags ?? {}
  if (e.type === 'node') { if (t.natural === 'tree') sale.arboles.push(aJuego(e.lat, e.lon).map(r1)); continue }
  const formas = e.type === 'relation' ? anillos(e) : e.geometry ? [linea(e.geometry)] : []
  for (const f of formas) {
    if (t.building) {
      const p = cierra(f, 0.7); if (p.length < 3 || area(p) < 22) continue
      sale.edificios.push({ p, n: +(t['building:levels'] ?? 0) || 0, a: Math.round(area(p)), ...(/Saint-Jean, Prim|Cathédrale Saint-Jean$|Basilique|Tour métal|Palais de Justice Hist|Église Saint-Georges/.test((t.alt_name ?? '') + (t.name ?? '')) ? { q: t.name } : {}) })
    } else if (t.natural === 'water') sale.agua.push(f.map(q => q.map(r1)))
    else if (t.natural === 'wood' || t.landuse === 'forest' || t.leisure) sale.bosque.push(cierra(f, 1.5))
    else if (t.landuse === 'grass') sale.hierba.push(cierra(f, 1.5))
    else if (/primary|secondary|residential|unclassified/.test(t.highway ?? '')) sale.calles.push({ p: simple(f, 0.8).map(q => q.map(r1)), w: /prim|sec/.test(t.highway) ? 7 : 5 })
  }
}
fs.writeFileSync(RAIZ + 'lyon.json', JSON.stringify(sale))
console.log(Object.entries(sale).map(([k, v]) => k + ' ' + (v.length ?? v)).join(' · '), sale.edificios.filter(e => e.q).map(e => [e.q, e.a, e.p.length, e.p[0]]))
const eje = sale.edificios.filter(e => e.p.some(([x, z]) => Math.abs(x) < 14 && z < -60 && z > -330))
console.log('en el eje', eje.map(e => [e.n, e.a, 'x ' + Math.min(...e.p.map(q => q[0])) + '..' + Math.max(...e.p.map(q => q[0])), 'z ' + Math.max(...e.p.map(q => q[1])) + '..' + Math.min(...e.p.map(q => q[1]))].join(' ')))
const V = (p, c, ex = '') => `<path d="M${p.map(q => q.join(' ')).join('L')}Z" fill="${c}" ${ex}/>`
const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-400 -620 800 760" width="1000" height="950"><rect x="-400" y="-620" width="800" height="760" fill="#eee"/>${sale.bosque.map(p => V(p, '#9c9')).join('')}${sale.agua.map(p => V(p, '#79c')).join('')}${sale.calles.map(c => `<path d="M${c.p.map(q => q.join(' ')).join('L')}" fill="none" stroke="#999" stroke-width="${c.w}"/>`).join('')}${sale.edificios.map(e => V(e.p, e.q ? '#c33' : '#875', 'stroke="#fff" stroke-width=".5"')).join('')}<rect x="-6.9" y="-60" width="13.8" height="64" fill="none" stroke="red" stroke-width="1"/>${[-500, -400, -300, -200, -100, 0].map(z => `<text x="-395" y="${z}" font-size="14">${z}</text>`).join('')}</svg>`
await sharp(Buffer.from(svg)).png().toFile('vistas/lyon-plano.png')
