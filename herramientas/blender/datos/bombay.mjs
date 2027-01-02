// Del plano real de la Puerta de la India (OpenStreetMap, © OpenStreetMap contributors,
// ODbL) a metros del juego: node herramientas/blender/datos/bombay.mjs <descarga.json>
// El eje es el del arco: se mira de la plaza al mar, así que -z es mar adentro (al
// sureste) y +x es hacia el hotel Taj (al suroeste). El centro del arco, en (0, -74).
import fs from 'node:fs'
import sharp from 'sharp'
const RAIZ = decodeURIComponent(new URL('.', import.meta.url).pathname).replace(/^\/(\w:)/, '$1')
const KX = 111320 * Math.cos(18.922 * Math.PI / 180), KY = 110700, O = [72.83463, 18.92198], ZP = -74
const j = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'))
const crudo = g => g.map(q => [(q.lon - O[0]) * KX, (q.lat - O[1]) * KY])
// El arco: su centro y su eje largo salen de su propia planta.
const arco = crudo(j.elements.find(e => /^Gateway of India - /.test(e.tags?.name ?? '')).geometry).slice(0, -1)
const C = [0, 1].map(k => (Math.min(...arco.map(p => p[k])) + Math.max(...arco.map(p => p[k]))) / 2)
let mejor = null
for (let g = 0; g < 180; g += 0.5) { const a = g * Math.PI / 180; const l = arco.map(p => p[0] * Math.cos(a) + p[1] * Math.sin(a)); const w = Math.max(...l) - Math.min(...l); if (!mejor || w < mejor.w) mejor = { w, a } }
let D = [Math.cos(mejor.a), Math.sin(mejor.a)]; if (D[1] > 0) D = [-D[0], -D[1]]                    // al mar
const R = [D[1], -D[0]]
const juego = p => { const a = p[0] - C[0], b = p[1] - C[1]; return [a * R[0] + b * R[1], ZP - (a * D[0] + b * D[1])] }
const largo = arco.map(juego).map(p => p[0]); console.log('arco: fondo', mejor.w.toFixed(1), 'ancho', (Math.max(...largo) - Math.min(...largo)).toFixed(1), 'eje', D.map(v => v.toFixed(3)))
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
const linea = g => crudo(g).map(juego)
const cierra = (p, tol) => { const h = p.length >> 1; const s = [...simple(p.slice(0, h + 1), tol).slice(0, -1), ...simple(p.slice(h), tol)]; if (Math.hypot(s[0][0] - s.at(-1)[0], s[0][1] - s.at(-1)[1]) < 0.3) s.pop(); return s.map(q => q.map(r1)) }
const area = p => Math.abs(p.reduce((s, a, i) => { const b = p[(i + 1) % p.length]; return s + a[0] * b[1] - b[0] * a[1] }, 0)) / 2
function junta (t) {
  const cerca = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) < 0.05, out = []
  while (t.length) {
    let c = t.shift(), sigue = true
    while (sigue && !cerca(c[0], c.at(-1))) {
      sigue = false
      for (let i = 0; i < t.length; i++) {
        if (cerca(t[i][0], c.at(-1))) c = [...c, ...t[i].slice(1)]
        else if (cerca(t[i].at(-1), c[0])) c = [...t[i], ...c.slice(1)]
        else continue
        t.splice(i, 1); sigue = true; break
      }
    }
    out.push(c)
  }
  return out
}
const sale = { edificios: [], costa: [], hierba: [], arboles: [], calles: [] }
const costas = []
for (const e of j.elements) {
  const t = e.tags ?? {}
  if (e.type === 'node') { if (t.natural === 'tree') sale.arboles.push(linea([e])[0].map(r1)); continue }
  const formas = e.type === 'relation' ? junta(e.members.filter(m => m.role !== 'inner' && m.geometry).map(m => linea(m.geometry))) : e.geometry ? [linea(e.geometry)] : []
  for (const f of formas) {
    if (t.natural === 'coastline') costas.push(f)
    else if (t.building) {
      const p = cierra(f, 0.8); if (p.length < 3 || area(p) < 30 || /Gateway/.test(t.name ?? '')) continue
      sale.edificios.push({ p, n: +(t['building:levels'] ?? 0) || Math.round((+t.height || 0) / 3.4), a: Math.round(area(p)), ...(/Taj|Yacht|Atomic/.test(t.name ?? '') ? { q: t.name } : {}) })
    } else if (/park|garden|pitch/.test(t.leisure ?? '') || t.landuse === 'grass') sale.hierba.push(cierra(f, 1))
    else if (t.highway) sale.calles.push({ p: simple(f, 0.8).map(q => q.map(r1)), w: /prim|sec|tert/.test(t.highway) ? 9 : 6, ...(t.name ? { n: t.name } : {}) })
  }
}
sale.costa = junta(costas).map(c => simple(c, 1.2).map(q => q.map(r1))).sort((a, b) => b.length - a.length)
fs.writeFileSync(RAIZ + 'bombay.json', JSON.stringify(sale))
console.log(Object.entries(sale).map(([k, v]) => k + ' ' + v.length).join(' · '), sale.costa.map(c => [c.length, c[0], c.at(-1)]))
for (const e of sale.edificios) if (e.q) console.log(e.q, e.n, e.a, JSON.stringify(e.p))
console.log('arboles', JSON.stringify(sale.arboles.slice(0, 60)))
const V = (p, c, ex = '') => `<path d="M${p.map(q => q.join(' ')).join('L')}" fill="${c}" ${ex}/>`
const [X0, Z0, W, H] = (process.argv[3] ?? '-420 -420 900 900').split(' ').map(Number)
await sharp(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${X0} ${Z0} ${W} ${H}" width="1000" height="${1000 * H / W}"><rect x="${X0}" y="${Z0}" width="${W}" height="${H}" fill="#eee"/>${sale.hierba.map(p => V(p, '#9c8')).join('')}${sale.calles.map(c => V(c.p, 'none', `stroke="#999" stroke-width="${c.w}"`)).join('')}${sale.edificios.map(e => V(e.p, e.q ? '#c52' : '#b9a')).join('')}${sale.costa.map(p => V(p, 'none', 'stroke="#06c" stroke-width="2"')).join('')}${sale.arboles.map(p => `<circle cx="${p[0]}" cy="${p[1]}" r="2.5" fill="#282"/>`).join('')}<rect x="-9.2" y="-61.6" width="18.4" height="74" fill="none" stroke="red"/><path d="${V(arco.map(juego).map(q => q.map(r1)), '').match(/d="([^"]+)/)[1]}" fill="#850"/><circle cx="12.6" cy="-44" r="5.9" fill="none" stroke="#0a0"/></svg>`)).png().toFile('vistas/bombay-plano.png')
