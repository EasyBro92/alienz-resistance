// Nápoles según su plano (OpenStreetMap, ODbL):
//   node herramientas/blender/datos/napoles.mjs <costa.json> <calles.json> <verde.json> <edificios.json…>
// Se mira por Via Partenope al este (rumbo 92,24, la recta exacta del paseo): -z es a lo largo del
// mar y +x, mar adentro. El muro del paseo cae en x = 9,95. Dos trucos: (1) el paseo del juego es
// 6,65 m más ancho que el de verdad, así que la ciudad se aparta eso hacia tierra (`tuerce`); (2) lo
// que está a más de dos kilómetros y medio se acerca hacia el campo sin cambiar de rumbo (`acerca`):
// el Vesubio, de quince kilómetros a cinco y medio. Quien lo levante lo encoge lo mismo y se ve igual.
// Saca napoles.json y napoles-plano.webp, la ciudad vista desde arriba.
import fs from 'node:fs'
import sharp from 'sharp'
import { RAIZ, abre, formas, cierra, simple, area, junta, r1, dibuja } from './plano.mjs'
const G = 92.24 * Math.PI / 180, E = { hacia: [Math.sin(G), Math.cos(G)], centro: [0, 0], zp: -144 }, O = [14.2475, 40.8300]
const [D, F, H, ...CASAS] = process.argv.slice(2).map(f => abre(f, O, E))
const sm = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t) }
const tuerce = ([x, z]) => [x - 14.85 - 6.65 * (1 - sm(0, 12, x)), z]
const CERCA = 2500, factor = ([x, z]) => { const r = Math.hypot(x, z); return r < CERCA ? 1 : (CERCA + (r - CERCA) * 0.25) / r }, acerca = p => { const k = factor(p); return [p[0] * k, p[1] * k] }
const linea = g => D.linea(g).map(tuerce), r2 = f => f.map(q => q.map(r1)), cen = p => [p.reduce((s, q) => s + q[0], 0) / p.length, p.reduce((s, q) => s + q[1], 0) / p.length]
const CAMARAS = [[222, 330, 226, -400], [112, 190, 20, -300], [60, 112, 5, -120]]
const seVe = (x, z, g = 17) => CAMARAS.some(([a, b, c, d]) => { const u = [x - a, z - b], v = [c - a, d - b], l = Math.hypot(...u); return (u[0] * v[0] + u[1] * v[1]) / l / Math.hypot(...v) > Math.cos(g * Math.PI / 180) })
const sale = { casas: [], lejos: [], castillo: [], orilla: [], islas: [], rocas: [], espigones: [], arboles: [], parques: [], sitios: {} }, calles = [], visto = new Set()
for (const e of CASAS.flatMap(q => q.elementos)) {
  const t = e.tags ?? {}; if (visto.has(e.type + e.id) || !t.building) continue; visto.add(e.type + e.id)
  for (const f of formas(e, linea)) {
    if (f.length < 4) continue
    if (e.id === 338168783) { sale.castillo = r2(cierra(f, 0.5)); continue }
    const p = cierra(f, 0.9), a = area(p), [x, z] = cen(p), d = Math.hypot(x, z); if (p.length < 3 || a < 36 || z > 75) continue
    const n = +(t['building:levels'] ?? 0) || 0, h = parseFloat(t.height) || 0
    if (d > CERCA) { if (a > 300 && seVe(...acerca([x, z]), 20)) { const k = factor([x, z]), [X, Z] = acerca([x, z]); sale.lejos.push([r1(X), r1(Z), r1(Math.sqrt(a) * k), r1(k), n]) } continue }
    if (seVe(x, z, d < 420 ? 30 : 17)) sale.casas.push({ p: r2(p), a: Math.round(a), n, h, ...(/church|chapel/.test(t.building) ? { r: 1 } : {}) })
  }
}
// --- la costa: del paseo hasta Torre del Greco, en un solo trazo; los muelles sueltos, aparte
const trozos = junta(D.elementos.filter(e => e.tags?.natural === 'coastline').map(e => linea(e.geometry))).sort((a, b) => b.length - a.length)
let c = trozos[0]; const i0 = c.findIndex(([x, z], i) => z < 120 && z > 50 && x > 0 && x < 12 && i > 0); c = c.slice(i0 - 6)
sale.orilla = [...simple(c.filter(q => Math.hypot(...q) < 900), 0.6), ...simple(c.filter(q => Math.hypot(...q) >= 900).map(acerca), 3)].map(q => q.map(r1))
for (const t of trozos.slice(1)) if (cen(t)[1] < 200) sale.islas.push(r2(cierra(t, 1).map(acerca)))
for (const e of D.elementos) if (e.geometry && e.tags?.man_made) { const l = linea(e.geometry); if (l[0][1] > 130 || Math.hypot(...l[0]) > CERCA) continue; (e.tags.man_made === 'pier' ? sale.espigones : sale.rocas).push(r2(simple(l, 0.8))) }
for (const e of F.elementos) if (e.geometry) calles.push({ p: r2(simple(linea(e.geometry), 0.8)), w: /trunk|prim/.test(e.tags.highway) ? 13 : /sec/.test(e.tags.highway) ? 12 : /tert/.test(e.tags.highway) ? 9 : /ped|liv/.test(e.tags.highway) ? 6 : 7 })
for (const e of H.elementos) { if (e.type === 'node') { const p = linea([e])[0]; if (seVe(...p) && p[1] < 60) sale.arboles.push(p.map(r1)) } else for (const f of formas(e, linea)) if (f.length > 3 && (e.tags.leisure || e.tags.natural === 'wood')) sale.parques.push(r2(cierra(f, 2))) }
const pun = (lon, lat) => tuerce(D.linea([{ lon, lat }])[0]), en = (n, lon, lat) => { const p = pun(lon, lat); sale.sitios[n] = [...acerca(p).map(Math.round), +factor(p).toFixed(4)] }
en('vesubio', 14.4262, 40.8214); en('nasone', 14.4363, 40.8365); en('faro', 14.26717, 40.84935); sale.sitios.faro = [...tuerce([-397, -2205]).map(Math.round), 1]; sale.sitios.gigante = tuerce([23, -363]).map(r1)
// --- el plano pintado
const S = [-1560, -2640, 2010, 2760]; sale.plano = S
let az = 11; const rnd = () => (az = (az * 16807) % 2147483647) / 2147483647, de = l => l[Math.floor(rnd() * l.length)]
const d = (p, z = 1) => 'M' + p.map(q => q.map(r1).join(' ')).join('L') + (z ? 'z' : ''), cap = (l, q) => l.length ? `<path d="${l.map(p => d(p)).join('')}" fill="${q}"/>` : ''
const VERDE = ['#4c6136', '#40542e', '#5a7040', '#67794a'], AZO = ['#cfc3b2', '#bfae9a', '#d8cebf', '#b8a48d', '#c9b299', '#b98f74', '#c79f83']
let v = `<rect x="${S[0]}" y="${S[1]}" width="${S[2]}" height="${S[3]}" fill="#a9a196"/>`
for (let k = 0; k < 2600; k++) v += `<circle cx="${r1(S[0] + rnd() * S[2])}" cy="${r1(S[1] + rnd() * S[3])}" r="${r1(2 + rnd() * 6)}" fill="${de(['#9c9489', '#b4ab9e', '#a39a8b', '#918a80', '#8c8d72'])}"/>`
v += cap(sale.parques, '#869660')
for (const [q, ex] of [['#c4bbad', 4.4], ['#77757a', 0]]) for (const k of calles) v += `<path d="${d(k.p, 0)}" fill="none" stroke="${k.w === 6 ? '#b9ae9f' : q}" stroke-width="${k.w + ex}" stroke-linejoin="round" stroke-linecap="round"/>`
for (const k of calles) if (k.w > 8) v += `<path d="${d(k.p, 0)}" fill="none" stroke="#d9d6cf" stroke-width="0.35" stroke-dasharray="4 5"/>`
v += sale.casas.map(q => `<path d="${d(q.p)}" fill="${de(AZO)}"/>`).join('') + sale.arboles.map(([x, z]) => `<circle cx="${x}" cy="${z}" r="2.6" fill="${de(VERDE)}"/>`).join('')
await sharp(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${S.join(' ')}" width="2010" height="2760" preserveAspectRatio="none">${v}</svg>`), { limitInputPixels: false, unlimited: true }).removeAlpha().webp({ quality: 86 }).toFile(RAIZ + 'napoles-plano.webp')
fs.writeFileSync(RAIZ + 'napoles.json', JSON.stringify(sale))
console.log(Object.entries(sale).map(([k, q]) => k + ' ' + (q.length ?? Object.keys(q))).join(' · '), '· vértices', sale.casas.reduce((n, q) => n + q.p.length, 0))
console.log(JSON.stringify(sale.sitios)); console.log('castillo', JSON.stringify(sale.castillo)); console.log('orilla', sale.orilla.length, sale.orilla.slice(0, 14).join(' '), '…', sale.orilla.at(-1).join(','))
console.log('primera línea', sale.casas.filter(q => q.p.some(([x, z]) => x > -30 && x < -10 && z < 80 && z > -420)).map(q => [q.n, q.h, q.a, r2([cen(q.p)]).join(), 'x', Math.max(...q.p.map(w => w[0]))].join(' ')).join(' | '))
console.log('isla', sale.casas.filter(q => cen(q.p)[0] > 100).map(q => [q.a, r2([cen(q.p)]).join()].join(' ')).join(' | '))
await dibuja('vistas/napoles-plano.png', [-300, -560, 720, 660], [[sale.orilla, 'none', 'stroke="#06c" stroke-width="2"'], ...calles.map(k => [k.p, 'none', `stroke="#bbb" stroke-width="${k.w}"`]), ...sale.casas.map(q => [q.p, '#b9a']), [sale.castillo, '#c83'], ...sale.rocas.map(q => [q, '#8a8']), ...sale.espigones.map(q => [q, 'none', 'stroke="#a60" stroke-width="2"'])])
await dibuja('vistas/napoles-lejos.png', [-3600, -6400, 7200, 6800], [[sale.orilla, 'none', 'stroke="#06c" stroke-width="12"'], ...sale.islas.map(q => [q, 'none', 'stroke="#0aa" stroke-width="12"']), ...sale.casas.map(q => [q.p, '#b9a']), ...sale.lejos.map(([x, z, l]) => [[[x - l, z - l], [x + l, z - l], [x + l, z + l], [x - l, z + l]], '#c52'])])
