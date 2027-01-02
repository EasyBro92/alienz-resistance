// La vista de verdad desde el Corcovado (OpenStreetMap, ODbL), con sus 150 picos y su altura:
//   node herramientas/blender/datos/rio.mjs <naturaleza.json> <calles.json> <edificios.json> [foto.jpg]
// El Cristo está en (0, -100) y se mira al rumbo 208, al suroeste: la Laguna y Leblon a la izquierda y los
// Dois Irmãos a la derecha. TODO va a la mitad de su tamaño respecto al pie de la estatua (el mar, a 352 m y
// no a 705): desde arriba se ve exactamente igual y cabe en el alcance de la cámara.
import fs from 'node:fs'
import sharp from 'sharp'
import { RAIZ, abre, formas, cierra, simple, junta, area, r1 } from './plano.mjs'
const K = 0.5, RUMBO = 208 * Math.PI / 180, CRISTO = [-43.2105, -22.9519]
const lee = f => abre(f, CRISTO, { hacia: [Math.sin(RUMBO), Math.cos(RUMBO)], centro: [0, 0], zp: 0 })
const chico = f => f.map(q => [q[0] * K, q[1] * K - 100])
const r2 = f => f.map(q => q.map(r1)), ang = q => Math.atan2(q[0], -(q[1] + 100)) * 180 / Math.PI, dist = q => Math.hypot(q[0], q[1] + 100)
const sale = { k: K, picos: [], laguna: [], playas: [], bosque: [], roca: [], parques: [], calles: [], casas: [] }
const A = lee(process.argv[2]); const costa = []
const la = g => chico(A.linea(g))
for (const e of A.elementos) {
  const t = e.tags ?? {}
  if (e.type === 'node') { const h = parseFloat(t.ele); if (h > 20) { const q = la([e])[0]; sale.picos.push([...q.map(r1), Math.round(h * K), t.name ?? '']) } continue }
  const lineas = e.type === 'relation' ? junta(e.members.filter(m => m.role !== 'inner' && m.geometry).map(m => la(m.geometry))) : e.geometry ? [la(e.geometry)] : []
  for (const f of lineas) {
    if (t.natural === 'coastline') { costa.push(f); continue }
    const p = cierra(f, 3); if (p.length < 3) continue
    const s = area(p), q = { p: r2(p) }
    if (t.natural === 'water') { if (s > 1500) sale.laguna.push(q.p) }
    else if (t.natural === 'beach') { if (s > 400) sale.playas.push(q.p) }
    else if (t.natural === 'bare_rock') { if (s > 300) sale.roca.push(q.p) }
    else if (t.natural === 'wood' || t.natural === 'scrub' || t.landuse === 'forest') { if (s > 1500) sale.bosque.push(q.p) }
    else if (s > 900 && s < 3e5) sale.parques.push({ p: q.p, n: t.name ?? '', q: t.leisure })
  }
}
sale.costa = junta(costa).map(f => simple(f, 2.5)).map(f => ({ p: r2(f), c: Math.hypot(f[0][0] - f.at(-1)[0], f[0][1] - f.at(-1)[1]) < 1 ? 1 : 0 })).filter(f => f.p.length > 2).sort((a, b) => b.p.length - a.p.length)
const B = lee(process.argv[3])
for (const e of B.elementos) if (e.geometry) { const f = chico(B.linea(e.geometry)); if (f.some(q => Math.abs(ang(q)) < 48)) sale.calles.push({ p: r2(simple(f, 1)), w: /motor|trunk|prim/.test(e.tags.highway) ? 9 : /sec|tert/.test(e.tags.highway) ? 6.5 : 4 }) }
// Los edificios: el rectángulo que mejor los envuelve, y su altura (la de verdad, casi siempre).
const C = lee(process.argv[4]); let sin = 0
for (const e of C.elementos) {
  const f = chico(C.linea(e.geometry)).slice(0, -1); if (f.length < 3) continue
  const c = f.reduce((s, q) => [s[0] + q[0] / f.length, s[1] + q[1] / f.length], [0, 0]); if (Math.abs(ang(c)) > 46) continue
  let mejor = null
  for (let i = 0; i < f.length; i++) {
    const a = f[i], b = f[(i + 1) % f.length], g = Math.atan2(b[1] - a[1], b[0] - a[0]), co = Math.cos(g), se = Math.sin(g), u = f.map(q => q[0] * co + q[1] * se), v = f.map(q => -q[0] * se + q[1] * co)
    const w = Math.max(...u) - Math.min(...u), d = Math.max(...v) - Math.min(...v), mu = (Math.max(...u) + Math.min(...u)) / 2, mv = (Math.max(...v) + Math.min(...v)) / 2
    if (!mejor || w * d < mejor[0]) mejor = [w * d, mu * co - mv * se, mu * se + mv * co, w, d, g]
  }
  const lleno = area(f) / mejor[0], h = parseFloat(e.tags.height) || (+e.tags['building:levels'] || 0) * 3.1; if (!h) sin++
  const k = Math.sqrt(Math.min(1, lleno)); if (mejor[0] < 12) continue
  sale.casas.push([r1(mejor[1]), r1(mejor[2]), r1(mejor[3] * k), r1(mejor[4] * k), Math.round(mejor[5] * 100) / 100, r1((h || 9) * K)])
}
// ---- DOS IMÁGENES hechas aquí, que dibujar miles de polígonos en SVG son dos segundos:
// rio-mascara.png, para las alturas (rojo: monte · verde: roca · azul: agua), y rio-plano.webp,
// la zona sur vista desde arriba: manzanas, calles, tejados con su sombra, parques, árboles y playas.
const M = [-4000, -6500, 8000, 8000], S = [-1500, -3300, 2800, 3000]
const d = (p, z = 1) => 'M' + p.map(q => q.join(' ')).join('L') + (z ? 'z' : ''), cap = (l, c, ex = '') => l.length ? `<path d="${l.map(p => d(p)).join('')}" fill="${c}" ${ex}/>` : ''
const largas = sale.costa.filter(c => !c.c), islas = sale.costa.filter(c => c.c).map(c => c.p), o = largas[0].p
const mar = [...o, [-9000, o.at(-1)[1]], [-9000, -9000], [o[0][0], -9000]]
const svg = async (v, w, h, cuerpo, sale_) => { const s = sharp(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${v.join(' ')}" width="${w}" height="${h}" preserveAspectRatio="none">${cuerpo}</svg>`), { limitInputPixels: false, unlimited: true }).removeAlpha(); await (/webp$/.test(sale_) ? s.webp({ quality: 88 }) : s.png({ compressionLevel: 9 })).toFile(sale_) }
const mezcla = 'style="mix-blend-mode:lighten"'
await svg(M, 1024, 1024, `<rect x="${M[0]}" y="${M[1]}" width="${M[2]}" height="${M[3]}" fill="#000"/>` + cap(sale.bosque, '#f00') + cap(sale.roca, '#ff0') + cap(sale.laguna, '#00f') + cap([mar], '#00f') + cap(islas, '#f00'), RAIZ + 'rio-mascara.png')
let az = 7; const rnd = () => (az = (az * 16807) % 2147483647) / 2147483647, de = l => l[Math.floor(rnd() * l.length)]
const TEJ = ['#cfc8bb', '#c2bdb4', '#b9b1a4', '#d8d2c6', '#a9a49c', '#b5674a', '#a85a40', '#c07a58', '#bcb7ae', '#9fa3a3'], caja4 = (c, dx = 0, dz = 0) => { const co = Math.cos(c[4]), se = Math.sin(c[4]); return [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => [r1(c[0] + dx + a * c[2] / 2 * co - b * c[3] / 2 * se), r1(c[1] + dz + a * c[2] / 2 * se + b * c[3] / 2 * co)]) }
let v = `<rect x="${S[0]}" y="${S[1]}" width="${S[2]}" height="${S[3]}" fill="#5f7443"/>`
for (const k of sale.calles) v += `<path d="${d(k.p, 0)}" fill="none" stroke="#8f8b80" stroke-width="46" stroke-linejoin="round" stroke-linecap="round"/>`
for (let k = 0; k < 5200; k++) v += `<circle cx="${r1(S[0] + rnd() * S[2])}" cy="${r1(S[1] + rnd() * S[3])}" r="${r1(2 + rnd() * 4)}" fill="${de(['#55703a', '#48642f', '#637a45', '#7d8763'])}"/>`
v += cap(sale.parques.map(p => p.p), '#7fa04e') + cap(sale.parques.filter(p => /track/.test(p.q)).map(p => p.p), '#b98e62')
for (const p of sale.parques) { const xs = p.p.map(q => q[0]), zs = p.p.map(q => q[1]), n = Math.min(260, area(p.p) / 160); for (let k = 0; k < n; k++) v += `<circle cx="${r1(Math.min(...xs) + rnd() * (Math.max(...xs) - Math.min(...xs)))}" cy="${r1(Math.min(...zs) + rnd() * (Math.max(...zs) - Math.min(...zs)))}" r="${r1(2 + rnd() * 3)}" fill="${de(['#3f6a2c', '#4d7a34', '#5b8a3c'])}"/>` }
for (const [c, ex] of [['#b8b3a8', 3.2], ['#6c6b69', 0]]) for (const k of sale.calles) v += `<path d="${d(k.p, 0)}" fill="none" stroke="${c}" stroke-width="${k.w + ex}" stroke-linejoin="round" stroke-linecap="round"/>`
v += cap(sale.casas.map(c => caja4(c, c[5] * 0.5, -c[5] * 0.7)), '#3a3d3c', 'fill-opacity=".5"')
for (const c of sale.casas) v += `<path d="${d(caja4(c))}" fill="${de(c[5] > 7 ? TEJ.slice(0, 5) : TEJ)}"/>`
v += cap(sale.bosque, '#3c5a2a') + cap(sale.roca, '#8a8175') + cap(sale.playas, '#efe0b8')
for (const k of sale.calles.filter(c => c.w > 8)) v += `<path d="${d(k.p, 0)}" fill="none" stroke="#77756f" stroke-width="${k.w * 0.7}"/>`
v += `<path d="${d(o, 0)}" fill="none" stroke="#f4ead0" stroke-width="7"/>` + cap(sale.laguna, '#4d8a92')
await svg(S, 2048, 2194, v, RAIZ + 'rio-plano.webp')
sale.zonas = { mascara: M, plano: S }; sale.mar = r2(mar); sale.islas = islas; sale.orilla = o
// Al guion solo le hacen falta las casas que levantan: las bajas ya van pintadas.
const todas = sale.casas.length; sale.casas = sale.casas.filter(c => c[5] > 6.5 && Math.abs(ang(c)) < 40)
for (const k of ['bosque', 'roca', 'parques', 'calles', 'costa', 'playas']) delete sale[k]
fs.writeFileSync(RAIZ + 'rio.json', JSON.stringify(sale)); console.log('casas', todas, '→', sale.casas.length)
console.log(Object.entries(sale).map(([k, v]) => k + ' ' + (v.length ?? v)).join(' · '))
if (process.argv[5]) await sharp(RAIZ + 'rio-plano.webp').resize(1000).jpeg().toFile(process.argv[5])
