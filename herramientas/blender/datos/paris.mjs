// París según su plano (OpenStreetMap, ODbL):
//   node herramientas/blender/datos/paris.mjs <calles.json> <parques y agua.json> <árboles.json> <edificios.json> [más edificios…]
// Se mira por el eje del Campo de Marte hacia el Trocadero (rumbo 314,25, el de las patas de la
// torre): -z es al noroeste y el centro de la torre cae en (0, 0). Va todo en METROS DE VERDAD; el
// guion lo lleva a la escala de su torre (64 m en vez de 305: 0,21) y la planta en z = -116.
// Saca paris.json (edificios que se ven en el vuelo, árboles, sitios) y dos planos vistos desde
// arriba: paris-plano.webp (lo cercano) y paris-lejos.webp.
import fs from 'node:fs'
import sharp from 'sharp'
import { RAIZ, abre, formas, cierra, simple, area, r1, dibuja } from './plano.mjs'
const G = 314.25 * Math.PI / 180, E = { hacia: [Math.sin(G), Math.cos(G)], centro: [1.4, -12.1], zp: 0 }, O = [2.29448, 48.85837]
const [C, V, A, ...B] = process.argv.slice(2).map(f => abre(f, O, E)), linea = C.linea, K = 0.21, TZ = -116
const r2 = f => f.map(q => q.map(r1)), cen = p => [p.reduce((s, q) => s + q[0], 0) / p.length, p.reduce((s, q) => s + q[1], 0) / p.length]
// las cámaras del vuelo, en metros de juego (PARIS_PLANOS de main.js) pasadas a metros de verdad
const CAMARAS = [[-40, -350, 0, -116], [-120, -170, 0, -100], [-70, 52, 0, -100], [-16, 70, 0, -80], [-100, -60, 0, -108]].map(([a, b, c, d]) => [a / K, (b - TZ) / K, c / K, (d - TZ) / K])
const seVe = (x, z, g = 17) => CAMARAS.some(([a, b, c, d]) => { const u = [x - a, z - b], v = [c - a, d - b]; return (u[0] * v[0] + u[1] * v[1]) / Math.hypot(...u) / Math.hypot(...v) > Math.cos(g * Math.PI / 180) })
const SITIOS = { 16406633: 'montparnasse', 64955027: 'sanluis', 112452790: 'dome', 449077939: 'trinidad', 79219351: 'tokyo', 1463538: 'invalidos', 1083195: 'militar', 6826569: 'chaillot' }, NOMBRES = [[/Grand Palais/i, 'grandpalais'], [/Arc de Triomphe/i, 'arco']]
const sale = { casas: [], arboles: [], sitios: {}, puentes: [], orillas: [] }, calles = [], parques = [], hierba = [], agua = [], paseos = [], visto = new Set()
for (const e of B.flatMap(q => q.elementos)) {
  const t = e.tags ?? {}; if (visto.has(e.type + e.id) || !t.building) continue; visto.add(e.type + e.id); if (e.id === 5013364 || /Centre émetteur|Tour Eiffel$/.test(t.name ?? '')) continue
  for (const f of formas(e, linea)) {
    const d = Math.hypot(...cen(f)), p = cierra(f, d < 800 ? 2 : d < 1500 ? 3.8 : 6.5), a = area(p), [x, z] = cen(p); if (p.length < 3) continue
    const s = SITIOS[e.id] ?? NOMBRES.find(([re]) => re.test(t.name ?? ''))?.[1]; if (s) { (sale.sitios[s] ??= []).push(r2(p)); continue }
    if (a < (d < 900 ? 45 : d < 1500 ? 90 : 150) || !seVe(x, z)) continue
    if (Math.abs(x) < 105 && z > 40 && z < 760) continue                                   // el jardín es del campo
    sale.casas.push({ p: r2(p), a: Math.round(a), n: +(t['building:levels'] ?? 0) || 0, h: parseFloat(t.height) || 0 })
  }
}
for (const e of C.elementos) if (e.geometry) calles.push({ p: r2(simple(linea(e.geometry), 0.8)), w: { trunk: 20, primary: 18, secondary: 15, tertiary: 12, pedestrian: 6, living_street: 6 }[e.tags.highway] ?? 8 })
for (const e of V.elementos) { const t = e.tags ?? {}; for (const f of formas(e, linea)) { if (f.length < 4) continue; const p = r2(cierra(f, 1)); if (p.length < 3) continue; (t.natural === 'water' ? agua : t.landuse === 'grass' ? hierba : t.leisure ? parques : paseos).push(p) } }
for (const e of A.elementos) { if (e.type === 'node') { const q = linea([e])[0].map(r1); sale.arboles.push(q) } else { const f = linea(e.geometry); for (let i = 1; i < f.length; i++) { const l = Math.hypot(f[i][0] - f[i - 1][0], f[i][1] - f[i - 1][1]), n = Math.max(1, Math.round(l / 9)); for (let k = 0; k < n; k++) sale.arboles.push([r1(f[i - 1][0] + (f[i][0] - f[i - 1][0]) * k / n), r1(f[i - 1][1] + (f[i][1] - f[i - 1][1]) * k / n)]) } } }
// --- las dos orillas del Sena, de oeste a sureste, y los puentes
const dentro = (p, x, z) => { let i = false; for (let a = 0, b = p.length - 1; a < p.length; b = a++) if ((p[a][1] > z) !== (p[b][1] > z) && x < (p[b][0] - p[a][0]) * (z - p[a][1]) / (p[b][1] - p[a][1]) + p[a][0]) i = !i; return i }
const R = [-1700, 2300, -2100, 2100], sena = agua.reduce((m, p) => area(p) > area(m) ? p : m)
let rec = sena; for (const [e, s, v] of [[0, 1, R[0]], [0, -1, R[1]], [1, 1, R[2]], [1, -1, R[3]]]) { const o = []; rec.forEach((b, i) => { const a = rec.at(i - 1), da = (a[e] - v) * s, db = (b[e] - v) * s, c = () => { const t = da / (da - db); return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t] }; if (da >= 0 !== db >= 0) o.push(c()); if (db >= 0) o.push(b) }); rec = o }
const borde = q => Math.abs(q[0] - R[0]) < 0.5 || Math.abs(q[0] - R[1]) < 0.5 || Math.abs(q[1] - R[2]) < 0.5 || Math.abs(q[1] - R[3]) < 0.5
{ const n = rec.length, i0 = rec.findIndex((q, i) => borde(q) && borde(rec.at(i - 1))); let t = [], l = []; for (let k = 0; k < n; k++) { const q = rec[(i0 + k) % n]; if (k && borde(q) && borde(rec[(i0 + k - 1) % n])) { l.push(t); t = [] } t.push(q) } l.push(t); sale.orillas = l.filter(c => c.length > 4).map(c => r2(simple(c[0][0] > c.at(-1)[0] ? c.reverse() : c, 1.2))) }
for (const e of C.elementos) if (e.geometry && e.tags.bridge) { const f = linea(e.geometry); if (f.some(q => dentro(sena, ...q)) || dentro(sena, (f[0][0] + f.at(-1)[0]) / 2, (f[0][1] + f.at(-1)[1]) / 2)) sale.puentes.push({ p: r2(simple(f, 1)), w: +(parseFloat(e.tags.width) || { primary: 24, secondary: 22, tertiary: 18, pedestrian: 10 }[e.tags.highway] || 14), n: e.tags.name ?? '' }) }
// --- los planos pintados
let az = 7; const rnd = () => (az = (az * 16807) % 2147483647) / 2147483647, de = l => l[Math.floor(rnd() * l.length)]
const d = (p, z = 1) => 'M' + p.map(q => q.join(' ')).join('L') + (z ? 'z' : ''), cap = (l, c, ex = '') => l.length ? `<path d="${l.map(p => d(p)).join('')}" fill="${c}" ${ex}/>` : ''
const VERDE = ['#4f6b38', '#42592d', '#5d7840', '#4a6034', '#6b824b'], ZINC = ['#9aa3ac', '#8b949e', '#a9b0b6', '#7f8993', '#b3b3ae', '#a59a8e', '#b0826a']
const copas = l => l.map(([x, z]) => `<circle cx="${r1(x + 1.5)}" cy="${r1(z + 1)}" r="5" fill="#2c3a22" opacity=".45"/><circle cx="${x}" cy="${z}" r="${r1(3.6 + rnd() * 1.8)}" fill="${de(VERDE)}"/>`).join('')
const bosque = l => l.map(p => { const xs = p.map(q => q[0]), zs = p.map(q => q[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), z0 = Math.min(...zs), z1 = Math.max(...zs); let s = ''; const dentro = (x, z) => { let i = false; for (let a = 0, b = p.length - 1; a < p.length; b = a++) if ((p[a][1] > z) !== (p[b][1] > z) && x < (p[b][0] - p[a][0]) * (z - p[a][1]) / (p[b][1] - p[a][1]) + p[a][0]) i = !i; return i }; for (let k = 0; k < Math.min(1800, (x1 - x0) * (z1 - z0) / 160); k++) { const x = x0 + rnd() * (x1 - x0), z = z0 + rnd() * (z1 - z0); if (dentro(x, z)) s += `<circle cx="${r1(x)}" cy="${r1(z)}" r="${r1(3 + rnd() * 3)}" fill="${de(VERDE)}"/>` } return s }).join('')
const todas = B.flatMap(q => q.elementos).filter(e => e.tags?.building && e.id !== 5013364).flatMap(e => formas(e, linea)).map(f => r2(simple(f, 1.5))).filter(p => p.length > 3)
async function pinta (nombre, S, w, h, fino) {
  let v = `<rect x="${S[0]}" y="${S[1]}" width="${S[2]}" height="${S[3]}" fill="#b5aea0"/>`
  const n = fino ? 5000 : 9000; for (let k = 0; k < n; k++) v += `<circle cx="${r1(S[0] + rnd() * S[2])}" cy="${r1(S[1] + rnd() * S[3])}" r="${r1((fino ? 2 : 6) + rnd() * (fino ? 5 : 14))}" fill="${de(['#8d9468', '#a39c8c', '#bdb5a5', '#9a958a'])}"/>`
  v += cap(parques, '#a5a67c') + (fino ? '' : bosque(parques)) + cap(hierba, '#86a14f', 'stroke="#6f8a42" stroke-width="1"') + cap(paseos, '#d2c6a8')
  for (const [c, ex] of [['#cfc8ba', 7], ['#85837f', 0]]) for (const k of calles) v += `<path d="${d(k.p, 0)}" fill="none" stroke="${k.w === 6 ? '#cdc1a6' : c}" stroke-width="${k.w + (k.w === 6 ? 0 : ex)}" stroke-linejoin="round" stroke-linecap="round"/>`
  if (fino) for (const k of calles) if (k.w > 10) v += `<path d="${d(k.p, 0)}" fill="none" stroke="#dcd9d2" stroke-width=".8" stroke-dasharray="6 7"/>`
  v += todas.map(p => `<path d="${d(p)}" fill="${de(ZINC)}" stroke="#6b6f74" stroke-width=".8"/>`).join('') + cap(agua, '#4f7a78') + copas(sale.arboles)
  await sharp(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${S.join(' ')}" width="${w}" height="${h}" preserveAspectRatio="none">${v}</svg>`), { limitInputPixels: false, unlimited: true }).removeAlpha().webp({ quality: 86 }).toFile(RAIZ + nombre)
}
sale.cerca = [-560, -900, 1120, 2000]; sale.lejos = [-1700, -2100, 4000, 4200]
await pinta('paris-plano.webp', sale.cerca, 1470, 2624, true); await pinta('paris-lejos.webp', sale.lejos, 1536, 1612, false)
sale.arboles = sale.arboles.filter(([x, z]) => seVe(x, z, 15) && !(Math.abs(x) < 118 && z > 60 && z < 720)); sale.agua = agua.filter(p => area(p) > 20000).map(p => r2(simple(p, 2)))
fs.writeFileSync(RAIZ + 'paris.json', JSON.stringify(sale))
console.log(Object.entries(sale).map(([k, q]) => k + ' ' + (q.length ?? Object.entries(q).map(([a, b]) => a + b.length))).join(' · '), '· vértices', sale.casas.reduce((n, c) => n + c.p.length, 0))
for (const [k, q] of Object.entries(sale.sitios)) console.log(k, q.map(p => [cen(p).map(Math.round), Math.round(area(p)), p.length].join(' ')).slice(0, 5).join(' | '))
console.log('agua', sale.agua.map(p => [Math.round(area(p)), p.length, ...p[0]].join(' ')).join(' | ').slice(0, 300))
console.log('orillas', sale.orillas.map(o => [o.length, o[0], o.at(-1)].join(' ')).join(' | '), '\npuentes', sale.puentes.map(p => [p.n, p.w, p.p[0], p.p.at(-1)].join(' ')).join(' | '))
await sharp(RAIZ + 'paris-plano.webp').resize(620).jpeg().toFile('vistas/paris-cerca.jpg'); await sharp(RAIZ + 'paris-lejos.webp').resize(1000).jpeg().toFile('vistas/paris-lejos.jpg')
