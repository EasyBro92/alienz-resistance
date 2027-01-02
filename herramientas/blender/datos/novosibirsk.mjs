// Novosibirsk según su plano (OpenStreetMap, ODbL):
//   node herramientas/blender/datos/novosibirsk.mjs <orillas.json> <verde.json> <puentes y calles.json> <edificios.json…>
// Se juega ENCIMA del puente de Bugrinski (Isidro: «el combate era mejor en el puente»), mirando a la
// orilla izquierda (rumbo 237, por donde se pone el sol en invierno): el tablero es el eje z, el arco
// rojo salta el canal de z = -52 a -432, río arriba queda a la izquierda y río abajo a la derecha.
// TRUCO: desde 900 m, lo de más allá se acerca (`acerca`: 0,45 de lo que le queda) y se ve el doble
// de grande; así los barrios de la otra orilla se reconocen en un móvil.
// Saca novosibirsk.json (casas, árboles, puentes, chimeneas) y novosibirsk-mascara.webp
// (rojo = tierra firme, verde = bosque, azul = calles), con la que el guion pinta la nieve.
import fs from 'node:fs'
import sharp from 'sharp'
import { RAIZ, abre, formas, cierra, simple, area, junta, r1, dibuja } from './plano.mjs'
const G = 33.1 * Math.PI / 180, E = { hacia: [-Math.sin(G), Math.cos(G)], centro: [0, 0], zp: 0 }, O = [82.969, 54.9775]
const [ORI, VER, PUE, ...EDI] = process.argv.slice(2).map(f => abre(f, O, E))                 // las casas pueden traer también calles y bosques de más allá
const acerca = ([x0, z0]) => { const x = 17 - z0, z = x0 + 248, r = Math.hypot(x, z), k = r > 900 ? (900 + (r - 900) * 0.45) / r : 1; return [x * k, z * k] }
const linea = g => ORI.linea(g).map(acerca), r2 = f => f.map(q => q.map(r1)), cen = p => [p.reduce((s, q) => s + q[0], 0) / p.length, p.reduce((s, q) => s + q[1], 0) / p.length]
const S = [-1400, -2700, 2800, 3500]                                                       // lo que se pinta: x0, z0, ancho, alto
const sale = { plano: S, casas: [], arboles: [], puentes: [], chimeneas: [] }
const CAMARAS = [[-420, 330, 10, -262], [-230, 235, 4, -235], [-40, 128, 2, -150], [5, 78, 0, -64]]
const seVe = (x, z, g = 17) => CAMARAS.some(([a, b, c, d]) => { const u = [x - a, z - b], v = [c - a, d - b], l = Math.hypot(...u); return (u[0] * v[0] + u[1] * v[1]) / l / Math.hypot(...v) > Math.cos(g * Math.PI / 180) })
// --- el agua: la orilla viene recortada por la ventana de la descarga; por trozos seguidos
const trozos = (m, rol) => { let c = []; const out = []; for (const q of [...m.geometry, null]) { if (q) c.push(q); else { if (c.length > 1 && (m.role === 'inner') === rol) out.push(linea(c)); c = [] } } return out }
const rio = [], islas = []
for (const e of ORI.elementos) {
  const fuera = junta(e.members.filter(m => m.geometry).flatMap(m => trozos(m, false))).filter(f => f.length > 20)
  rio.push(...fuera); islas.push(...junta(e.members.filter(m => m.geometry).flatMap(m => trozos(m, true))))
}
// --- lo verde
const bosque = [], lagos = [], playas = []
for (const e of [VER, ...EDI].flatMap(q => q.elementos)) {
  const t = e.tags ?? {}; if (e.type !== 'way' || !e.geometry) continue
  for (const f of formas(e, linea)) {
    if (t.natural === 'wood' || t.landuse === 'forest') bosque.push(f); else if (t.natural === 'water') lagos.push(f); else if (t.natural === 'beach') playas.push(f)
  }
}
// --- calles, puentes, chimeneas
const calles = []
for (const e of [PUE, ...EDI].flatMap(q => q.elementos)) {
  const t = e.tags ?? {}
  if (t.man_made === 'chimney') { const q = linea([e.geometry?.[0] ?? e])[0]; sale.chimeneas.push([...q.map(r1), parseFloat(t.height) || 60]); continue }
  if (!e.geometry) continue
  const f = linea(e.geometry)
  if (/opera|оперы/i.test((t['name:en'] ?? '') + (t.name ?? '')) && t.amenity === 'theatre') continue
  else if (t.railway) sale.puentes.push({ n: 'metro', p: r2(simple(f, 1)) })
  else if (t.highway) { calles.push({ p: f, w: /trunk|prim/.test(t.highway) ? 22 : 14 }); if (t.bridge && /trunk|prim/.test(t.highway) && f.length > 1 && Math.hypot(f[0][0] - f.at(-1)[0], f[0][1] - f.at(-1)[1]) > 150) sale.puentes.push({ n: 'calle', p: r2(simple(f, 1)) }) }
}
// --- las casas
const visto = new Set()
for (const e of EDI.flatMap(q => q.elementos)) {
  const t = e.tags ?? {}; if (visto.has(e.id) || !t.building) continue; visto.add(e.id)
  for (const f of formas(e, linea)) {
    const [x, z] = cen(f), d = Math.hypot(x, z), p = cierra(f, d < 700 ? 1.2 : d < 1400 ? 2 : 3.2), a = area(p)
    if (p.length < 3 || a < (d < 800 ? 60 : d < 1500 ? 90 : 130) || !seVe(x, z)) continue
    sale.casas.push({ p: r2(p), a: Math.round(a), n: +(t['building:levels'] ?? 0) || 0, h: parseFloat(t.height) || 0 })
  }
}
// --- árboles sembrados en los bosques y en las islas (que en invierno son un matorral de álamos)
let az = 7; const rnd = () => (az = (az * 16807) % 2147483647) / 2147483647
const dentro = (p, x, z) => { let i = false; for (let a = 0, b = p.length - 1; a < p.length; b = a++) if ((p[a][1] > z) !== (p[b][1] > z) && x < (p[b][0] - p[a][0]) * (z - p[a][1]) / (p[b][1] - p[a][1]) + p[a][0]) i = !i; return i }
for (const p of bosque) {
  const xs = p.map(q => q[0]), zs = p.map(q => q[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), z0 = Math.min(...zs), z1 = Math.max(...zs), [cx, cz] = cen(p), d = Math.hypot(cx, cz)
  const n = Math.min(4000, (x1 - x0) * (z1 - z0) / (d < 700 ? 42 : d < 1400 ? 80 : 190)), enIsla = islas.some(i => dentro(i, cx, cz)) ? 1 : 0
  for (let i = 0; i < n; i++) { const x = x0 + rnd() * (x1 - x0), z = z0 + rnd() * (z1 - z0); if (dentro(p, x, z) && seVe(x, z, 15)) sale.arboles.push([r1(x), r1(z), enIsla]) }
}
// --- la máscara
const d = (p, z = 1) => 'M' + p.map(q => q.map(r1).join(' ')).join('L') + (z ? 'z' : ''), cap = (l, c, ex = '') => l.length ? `<path d="${l.map(p => d(p)).join('')}" fill="${c}" ${ex}/>` : ''
let v = `<rect x="${S[0]}" y="${S[1]}" width="${S[2]}" height="${S[3]}" fill="#f00"/>` + cap(rio, '#000') + cap(islas, '#f00') + cap(lagos, '#000')
v += `<g style="mix-blend-mode:screen">${cap(bosque, '#0f0')}${calles.map(k => `<path d="${d(k.p, 0)}" fill="none" stroke="#00f" stroke-width="${k.w}" stroke-linejoin="round"/>`).join('')}</g>`
const W = 1500, H = Math.round(W * S[3] / S[2])
await sharp(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${S.join(' ')}" width="${W}" height="${H}" preserveAspectRatio="none">${v}</svg>`), { limitInputPixels: false, unlimited: true }).removeAlpha().blur(0.8).webp({ quality: 92 }).toFile(RAIZ + 'novosibirsk-mascara.webp')
fs.writeFileSync(RAIZ + 'novosibirsk.json', JSON.stringify(sale))
console.log(Object.entries(sale).map(([k, q]) => k + ' ' + (q?.length ?? q)).join(' · '), '· vértices', sale.casas.reduce((n, c) => n + c.p.length, 0)); console.log('puentes', JSON.stringify(sale.puentes).slice(0, 700)); console.log('chimeneas', JSON.stringify(sale.chimeneas))
await sharp(RAIZ + 'novosibirsk-mascara.webp').resize(700).jpeg().toFile('vistas/novo-mascara.jpg')
await dibuja('vistas/novo-juego.png', [-1100, -2600, 2000, 3300], [...rio.map(p => [p, '#9cf']), ...islas.map(p => [p, '#dda']), ...bosque.map(p => [p, '#6b6']), ...calles.map(k => [k.p, 'none', 'stroke="#777" stroke-width="8"']), ...sale.casas.map(c => [c.p, '#a54']), ...sale.puentes.map(k => [k.p, 'none', 'stroke="#00f" stroke-width="9"']), [[[-17, -432], [17, -432], [17, -52], [-17, -52]], '#f00'], [[[-9, -64], [9, -64], [9, 12], [-9, 12]], '#ff0']], [])
