// El «realce» de un mapa hecho en Blender: más nitidez, relieve y brillo para sus
// texturas SIN volver a hornearlo ni tocar su .glb.
//
//   node herramientas/realce.mjs comunes     lo que comparten TODOS los mapas
//   node herramientas/realce.mjs roma        lo propio de un mapa
//
// «comunes» son siete granos (arena, tierra, piedra, asfalto, nieve, hierba y muro) y
// los cielos de cada hora: con eso y el relieve que realce.js saca de la propia imagen
// de cada mapa, los 38 van mejorados sin bajar casi nada más.
//
// Los mapas llevan una sola foto de color por material, de 256 px: de cerca se ven
// borrosos y planos. De cada una salen aquí dos imágenes para `public/models/realce/`:
//   <lugar>-<material>.webp     el mismo color, al doble de tamaño: se amplía y se le
//                               devuelve el detalle fino de la foto de Poly Haven de la
//                               que salió (lo que se perdió al encogerla);
//   <lugar>-<material>-r.webp   el relieve: rojo y verde, hacia dónde mira cada punto
//                               (como un mapa de normales); azul, lo áspero que es.
// Además, un grano de suelo que se repite cada par de metros (`arena`, `arena-r`) y el
// cielo de Poly Haven encogido, para que armas y cascos reflejen algo de verdad.
// Las aplica `src/systems/realce.js`.
import fs from 'node:fs'
import path from 'node:path'
import sharp from 'sharp'

const PH = 'herramientas/paquetes/polyhaven'
const SALIDA = 'public/models/realce'

// `foto`: la de Poly Haven de la que salió. `veces`: cuántas caben a lo ancho y a lo
// alto de la imagen. `hondo`: cuánto relieve sale de lo PINTADO (juntas, arcos,
// estrías: lo oscuro está más hondo); `grano`, cuánto del relieve de la foto.
const LUGARES = {
  roma: {
    modelo: 'lugar-roma', cielo: 'colosseum',
    materiales: {
      podio: { foto: 'sandstone_blocks_08', hondo: 2.2, grano: 1.1 },
      cavea: { foto: 'red_brick', hondo: 1.4, grano: 1 },
      arcos: { foto: 'sandstone_blocks_08', hondo: 2.2, grano: 1.1 },
      atico: { foto: 'sandstone_blocks_08', veces: [2, 1], hondo: 2.2, grano: 1.1 },
      ladrillo: { foto: 'castle_wall_varriation', hondo: 0.5, grano: 1.2 },
      'ladrillo-hipogeo': { foto: 'red_brick', hondo: 0.5, grano: 1.2 },
      'travertino-sillar': { foto: 'sandstone_blocks_08', hondo: 0.8, grano: 1.4 },
      'marmol-roto': { foto: 'cracked_concrete_wall', hondo: 1, grano: 1.3, aspero: 0.7 },
      arcada: { foto: 'red_brick', hondo: 1.4, grano: 1 },
      fuste: { foto: 'cracked_concrete_wall', hondo: 2.4, grano: 0.8, aspero: 0.7 },
      // La pista es UNA imagen para quince metros: su detalle lo pone el grano.
      pista: { hondo: 1.6, igual: true },
      'tierra-pista': { foto: 'dirt_floor', hondo: 0.6, grano: 1 }
    }
  }
}

// Las dos fotos de cada grano: se funden a manchas, para que no se note la cuadrícula.
// `hondo` y `vivo`: cuánto relieve y cuánto contraste, medidos (desviación típica).
const GRANOS = {
  arena: { fotos: ['coast_sand_01', 'sand_01'], hondo: 0.2, vivo: 0.11 },
  tierra: { fotos: ['dirt_floor', 'sandy_gravel_02'], hondo: 0.21, vivo: 0.16 },
  piedra: { fotos: ['cracked_concrete_wall', 'cracked_concrete_wall'], hondo: 0.17, vivo: 0.12 },
  asfalto: { fotos: ['asphalt_02', 'asphalt_02'], hondo: 0.22, vivo: 0.17 },
  nieve: { fotos: ['snow_02', 'snow_02'], hondo: 0.2, vivo: 0.07 },
  hierba: { fotos: ['leafy_grass', 'sparse_grass'], hondo: 0.25, vivo: 0.22 },
  muro: { fotos: ['plastered_stone_wall', 'cracked_concrete_wall'], hondo: 0.17, vivo: 0.11 }
}
const CIELOS = { dia: 'kloofendal_48d_partly_cloudy_puresky', ocaso: 'venice_sunset', noche: 'shanghai_bund', nieve: 'snowy_field' }

const lugar = process.argv[2]
const comunes = lugar === 'comunes'
const cfg = comunes ? { materiales: {} } : LUGARES[lugar]
if (!cfg) { console.error('Uso: node herramientas/realce.mjs <comunes|' + Object.keys(LUGARES).join('|') + '>'); process.exit(1) }
fs.mkdirSync(SALIDA, { recursive: true })

// --- imágenes como matrices ---------------------------------------------------
async function leer (origen, w, h) {
  let s = sharp(origen).removeAlpha().toColourspace('srgb')
  if (w) s = s.resize(w, h, { fit: 'fill', kernel: 'cubic' })
  const { data, info } = await s.raw().toBuffer({ resolveWithObject: true })
  return { w: info.width, h: info.height, n: info.channels, d: Float32Array.from(data, v => v / 255) }
}
const repetir = (im, vx, vy) => {
  const o = { w: im.w * vx, h: im.h * vy, n: im.n, d: new Float32Array(im.w * vx * im.h * vy * im.n) }
  for (let y = 0; y < o.h; y++) for (let x = 0; x < o.w; x++) for (let c = 0; c < im.n; c++) o.d[(y * o.w + x) * im.n + c] = im.d[((y % im.h) * im.w + (x % im.w)) * im.n + c]
  return o
}
const guardar = (im, ruta, calidad) => sharp(Buffer.from(Uint8Array.from(im.d, v => Math.max(0, Math.min(255, Math.round(v * 255))))), { raw: { width: im.w, height: im.h, channels: im.n } })
  .webp({ quality: calidad, smartSubsample: true, effort: 6 }).toFile(ruta)
const luz = im => { const o = new Float32Array(im.w * im.h); for (let i = 0; i < o.length; i++) o[i] = im.n < 3 ? im.d[i * im.n] : im.d[i * im.n] * 0.3 + im.d[i * im.n + 1] * 0.59 + im.d[i * im.n + 2] * 0.11; return o }
// Emborronar en caja, dando la vuelta por los bordes (las texturas se repiten).
function suave (a, w, h, r) {
  const b = new Float32Array(a.length); const o = new Float32Array(a.length); const k = 1 / (2 * r + 1)
  for (let y = 0; y < h; y++) { let s = 0; for (let x = -r; x <= r; x++) s += a[y * w + ((x + w) % w)]; for (let x = 0; x < w; x++) { b[y * w + x] = s * k; s += a[y * w + ((x + r + 1) % w)] - a[y * w + ((x - r + w) % w)] } }
  for (let x = 0; x < w; x++) { let s = 0; for (let y = -r; y <= r; y++) s += b[((y + h) % h) * w + x]; for (let y = 0; y < h; y++) { o[y * w + x] = s * k; s += b[((y + r + 1) % h) * w + x] - b[((y - r + h) % h) * w + x] } }
  return o
}
// De alturas a «hacia dónde mira cada punto» (verde hacia arriba de la imagen).
function pendientes (alto, w, h, k) {
  const gx = new Float32Array(w * h); const gy = new Float32Array(w * h)
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      gx[y * w + x] = (alto[y * w + (x + w - 1) % w] - alto[y * w + (x + 1) % w]) * k
      gy[y * w + x] = (alto[((y + 1) % h) * w + x] - alto[((y + h - 1) % h) * w + x]) * k
    }
  }
  return [gx, gy]
}
const deFoto = (nombre, que, lado) => leer(path.join(PH, 'texturas', nombre, `${nombre}_${que}_1k.jpg`), lado, lado)

// --- el modelo: sus imágenes, por el nombre del material --------------------------
const glb = comunes ? null : fs.readFileSync(`public/models/${cfg.modelo}.glb`)
const largo = glb?.readUInt32LE(12)
const j = glb && JSON.parse(glb.subarray(20, 20 + largo))
function imagenDe (material) {
  const t = j.materials.find(m => m.name === material)?.pbrMetallicRoughness?.baseColorTexture
  if (!t) throw new Error('sin imagen: ' + material)
  const v = j.bufferViews[j.images[j.textures[t.index].source].bufferView]
  const i = 28 + largo + (v.byteOffset ?? 0)
  return glb.subarray(i, i + v.byteLength)
}

let total = 0
const pesa = f => { const b = fs.statSync(f).size; total += b; return Math.round(b / 1024) + ' KB' }
for (const [nombre, m] of Object.entries(cfg.materiales)) {
  const crudo = imagenDe(nombre)
  const meta = await sharp(crudo).metadata()
  const [vx, vy] = m.veces ?? [1, 1]
  const base = `${SALIDA}/${lugar}-${nombre}`
  const w = m.igual ? meta.width : Math.max(512, 512 * vx); const h = m.igual ? meta.height : 512 * vy
  const color = await leer(crudo, w, h)
  let fino = null
  if (m.foto) {
    // El detalle que se perdió: la foto a este tamaño menos la misma foto encogida a
    // lo que llevaba el mapa y vuelta a ampliar. Se suma según lo claro que esté ahí
    // lo pintado, para que la boca de un arco siga siendo un hueco negro.
    const lado = w / vx
    fino = repetir(await deFoto(m.foto, 'diff', lado), vx, vy)
    const chica = await sharp(path.join(PH, 'texturas', m.foto, `${m.foto}_diff_1k.jpg`)).removeAlpha().resize(Math.round(meta.width / vx), Math.round(meta.height / vy)).png().toBuffer()
    const basta = repetir(await leer(chica, lado, lado), vx, vy)
    for (let i = 0; i < w * h; i++) {
      const claro = Math.min(1, (color.d[i * 3] * 0.3 + color.d[i * 3 + 1] * 0.59 + color.d[i * 3 + 2] * 0.11) / 0.35)
      const d = (fino.d[i * 3] - basta.d[i * 3] + fino.d[i * 3 + 1] - basta.d[i * 3 + 1] + fino.d[i * 3 + 2] - basta.d[i * 3 + 2]) / 3
      for (let c = 0; c < 3; c++) color.d[i * 3 + c] += d * 1.25 * claro
    }
    await guardar(color, base + '.webp', 82)
  }
  // El relieve de lo pintado: lo claro sube, lo oscuro baja, quitando las manchas grandes.
  const l = luz(color)
  const grande = suave(suave(l, w, h, Math.round(w / 20)), w, h, Math.round(w / 20))
  const alto = suave(Float32Array.from(l, (v, i) => v - grande[i]), w, h, 1)
  const [gx, gy] = pendientes(alto, w, h, m.hondo * 2.2)
  const nor = m.foto ? repetir(await deFoto(m.foto, 'nor_gl', w / vx), vx, vy) : null
  const rug = m.foto ? repetir(await deFoto(m.foto, 'rough', w / vx), vx, vy) : null
  const r = { w, h, n: 3, d: new Float32Array(w * h * 3) }
  for (let i = 0; i < w * h; i++) {
    const claro = Math.min(1, l[i] / 0.25)
    let x = gx[i]; let y = gy[i]
    if (nor) { x += (nor.d[i * 3] * 2 - 1) * m.grano * claro; y += (nor.d[i * 3 + 1] * 2 - 1) * m.grano * claro }
    const k = 1 / Math.hypot(x, y, 1)
    r.d[i * 3] = x * k * 0.5 + 0.5; r.d[i * 3 + 1] = y * k * 0.5 + 0.5
    r.d[i * 3 + 2] = Math.min(1, (rug ? rug.d[i * rug.n] : 0.9) * (m.aspero ?? 1) * claro + (1 - claro))
  }
  await guardar(r, base + '-r.webp', 88)
  console.log(nombre.padEnd(18), `${meta.width}×${meta.height} → ${w}×${h}`, fino ? pesa(base + '.webp') : '(mismo color)', pesa(base + '-r.webp'))
}

// --- el grano del suelo: dos fotos fundidas, sin su color (solo más claro o más oscuro) ---
async function grano (salida, [a, b], hondo, vivo) {
  const L = 512
  const [ca, cb, na, nb] = await Promise.all([deFoto(a, 'diff', L), deFoto(b, 'diff', L), deFoto(a, 'nor_gl', L), deFoto(b, 'nor_gl', L)])
  const plano = im => { const l = luz(im); const g = suave(suave(l, L, L, 40), L, L, 40); return Float32Array.from(l, (v, i) => v / g[i]) }
  const pa = plano(ca); const pb = plano(cb)
  // Cuál manda en cada punto: manchas suaves que dan la vuelta por los bordes.
  let azar = 7; const rnd = () => ((azar = (azar * 16807) % 2147483647) / 2147483647)
  let m = Float32Array.from({ length: L * L }, rnd)
  for (let v = 0; v < 3; v++) m = suave(m, L, L, 34)
  const orden = [...m].sort((p, q) => p - q); const lo = orden[Math.floor(L * L * 0.4)]; const hi = orden[Math.floor(L * L * 0.6)]
  const o = { w: L, h: L, n: 3, d: new Float32Array(L * L * 3) }
  // Las fotos de tierra son muy parejas: a la distancia del juego no se notaba nada.
  // Se les sube el contraste y el relieve hasta una medida fija, venga la foto que venga.
  const medir = a => Math.sqrt(a.reduce((s, v) => s + v * v, 0) / a.length)
  const HONDO = hondo / medir(Float32Array.from({ length: L * L * 2 }, (_, i) => { const q = i >> 1; return ((i & 1 ? nb : na).d[q * 3] * 2 - 1) }))
  const VIVO = vivo / medir(Float32Array.from({ length: L * L * 2 }, (_, i) => (i & 1 ? pb : pa)[i >> 1] - 1))
  console.log(path.basename(salida) + ': relieve ×' + HONDO.toFixed(2), 'contraste ×' + VIVO.toFixed(2))
  for (let i = 0; i < L * L; i++) {
    const k = Math.max(0, Math.min(1, (m[i] - lo) / (hi - lo)))
    const x = (na.d[i * 3] * 2 - 1) * (1 - k) + (nb.d[i * 3] * 2 - 1) * k
    const y = (na.d[i * 3 + 1] * 2 - 1) * (1 - k) + (nb.d[i * 3 + 1] * 2 - 1) * k
    const lim = v => Math.max(0, Math.min(1, v * HONDO * 0.5 + 0.5))
    o.d[i * 3] = lim(x); o.d[i * 3 + 1] = lim(y)
    o.d[i * 3 + 2] = Math.max(0, Math.min(1, (1 + (pa[i] * (1 - k) + pb[i] * k - 1) * VIVO) * 0.5))
  }
  await guardar(o, salida, 88)
  console.log('  pesa', pesa(salida))
}
if (cfg.arena) await grano(`${SALIDA}/${lugar}-grano.webp`, cfg.arena, 0.21, 0.16)
if (comunes) for (const [n, g] of Object.entries(GRANOS)) await grano(`${SALIDA}/grano-${n}.webp`, g.fotos, g.hondo, g.vivo)

// --- el cielo: de 1024 a 128 de ancho, sin comprimir (solo sirve para reflejos) ---------
function encogerCielo (nombre, salida) {
  const b = fs.readFileSync(`${PH}/cielos/${nombre}_1k.hdr`)
  let p = 0; const linea = () => { const e = b.indexOf(10, p); const s = b.toString('latin1', p, e); p = e + 1; return s }
  while (linea() !== '');
  const [, H, , W] = linea().split(' ').map((v, i) => i % 2 ? +v : v)
  const px = new Uint8Array(W * H * 4)
  for (let y = 0; y < H; y++) {
    if (b[p] !== 2 || b[p + 1] !== 2) throw new Error('el .hdr no viene por líneas')
    p += 4
    for (let c = 0; c < 4; c++) for (let x = 0; x < W;) { let n = b[p++]; if (n > 128) { n -= 128; const v = b[p++]; while (n--) px[(y * W + x++) * 4 + c] = v } else while (n--) px[(y * W + x++) * 4 + c] = b[p++] }
  }
  const w = 128; const h = 64; const q = W / w; const cab = Buffer.from(`#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y ${h} +X ${w}\n`); const sal = Buffer.alloc(w * h * 4)
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const s = [0, 0, 0]
      for (let v = 0; v < q; v++) for (let u = 0; u < q; u++) { const i = ((y * q + v) * W + x * q + u) * 4; const f = px[i + 3] ? 2 ** (px[i + 3] - 136) : 0; for (let c = 0; c < 3; c++) s[c] += px[i + c] * f / q / q }
      // El sol, con tope: la luz del sol ya la pone el juego, y entero deslumbraba.
      const t = s.map(v => Math.min(v, 12)); const mx = Math.max(...t); const i = (y * w + x) * 4
      if (mx > 1e-32) { const e = Math.ceil(Math.log2(mx) + 1e-9); const f = 256 / 2 ** e; for (let c = 0; c < 3; c++) sal[i + c] = Math.min(255, t[c] * f); sal[i + 3] = e + 128 }
    }
  }
  fs.writeFileSync(salida, Buffer.concat([cab, sal]))
  console.log(path.basename(salida), `${W}×${H} → ${w}×${h}`, pesa(salida))
}
if (cfg.cielo) encogerCielo(cfg.cielo, `${SALIDA}/${lugar}-cielo.hdr`)
if (comunes) for (const [n, c] of Object.entries(CIELOS)) encogerCielo(c, `${SALIDA}/cielo-${n}.hdr`)
console.log('TOTAL', (total / 1048576).toFixed(2), 'MB')
