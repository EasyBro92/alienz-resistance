// Lo común de pasar un plano de OpenStreetMap (© OpenStreetMap contributors, ODbL) a metros
// del juego. Nació en bombay.mjs (02/01/2027). `abre` lee la descarga y devuelve los ejes:
//   origen [lon, lat] · hacia: el rumbo de -z en metros (este, norte) · centro: el punto del
//   plano (metros desde el origen) que cae en (0, zp) del juego.
import fs from 'node:fs'
import sharp from 'sharp'
export const RAIZ = decodeURIComponent(new URL('.', import.meta.url).pathname).replace(/^\/(\w:)/, '$1')
export const r1 = v => Math.round(v * 10) / 10
export function simple (p, tol) {
  if (p.length < 4) return p
  let k = 0, m = 0; const [a, b] = [p[0], p.at(-1)]
  for (let i = 1; i < p.length - 1; i++) {
    const l = Math.hypot(b[0] - a[0], b[1] - a[1])
    const d = l < 1e-6 ? Math.hypot(p[i][0] - a[0], p[i][1] - a[1]) : Math.abs((b[0] - a[0]) * (a[1] - p[i][1]) - (a[0] - p[i][0]) * (b[1] - a[1])) / l
    if (d > m) { m = d; k = i }
  }
  return m < tol ? [a, b] : [...simple(p.slice(0, k + 1), tol).slice(0, -1), ...simple(p.slice(k), tol)]
}
export const cierra = (p, tol) => { const h = p.length >> 1; const s = [...simple(p.slice(0, h + 1), tol).slice(0, -1), ...simple(p.slice(h), tol)]; if (Math.hypot(s[0][0] - s.at(-1)[0], s[0][1] - s.at(-1)[1]) < 0.3) s.pop(); return s.map(q => q.map(r1)) }
export const area = p => Math.abs(p.reduce((s, a, i) => { const b = p[(i + 1) % p.length]; return s + a[0] * b[1] - b[0] * a[1] }, 0)) / 2
export function junta (t) {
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

export function abre (archivo, origen, { hacia, centro = [0, 0], zp = 0 }) {
  const KX = 111320 * Math.cos(origen[1] * Math.PI / 180), KY = 111000
  const l = Math.hypot(...hacia), D = hacia.map(v => v / l), R = [D[1], -D[0]]
  const juego = p => { const a = p[0] - centro[0], b = p[1] - centro[1]; return [a * R[0] + b * R[1], zp - (a * D[0] + b * D[1])] }
  const crudo = g => g.map(q => [(q.lon - origen[0]) * KX, (q.lat - origen[1]) * KY])
  return { elementos: JSON.parse(fs.readFileSync(archivo, 'utf8')).elements, crudo, juego, linea: g => crudo(g).map(juego) }
}
/** Las formas cerradas de un elemento (una vía o una relación), en metros del juego. */
export const formas = (e, linea) => e.type === 'relation' ? junta(e.members.filter(m => m.role !== 'inner' && m.geometry).map(m => linea(m.geometry))) : e.geometry ? [linea(e.geometry)] : []
/** La foto del plano, para mirar las medidas: capas de [puntos, relleno, extra]. */
export async function dibuja (archivo, [X0, Z0, W, H], capas, circulos = []) {
  const V = ([p, c, ex = '']) => `<path d="M${p.map(q => q.join(' ')).join('L')}" fill="${c}" ${ex}/>`
  let g = ''; const paso = W > 500 ? 100 : 20
  for (let x = Math.ceil(X0 / paso) * paso; x < X0 + W; x += paso) g += `<path d="M${x} ${Z0}V${Z0 + H}" stroke="#0003" stroke-width="${W / 2500}"/><text x="${x}" y="${Z0 + W / 60}" font-size="${W / 70}">${x}</text>`
  for (let z = Math.ceil(Z0 / paso) * paso; z < Z0 + H; z += paso) g += `<path d="M${X0} ${z}H${X0 + W}" stroke="#0003" stroke-width="${W / 2500}"/><text x="${X0}" y="${z}" font-size="${W / 70}">${z}</text>`
  await sharp(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${X0} ${Z0} ${W} ${H}" width="1000" height="${1000 * H / W}"><rect x="${X0}" y="${Z0}" width="${W}" height="${H}" fill="#eee"/>${capas.map(V).join('')}${circulos.map(([x, z, r, c]) => `<circle cx="${x}" cy="${z}" r="${r}" fill="${c}"/>`).join('')}${g}</svg>`)).png().toFile(archivo)
}
