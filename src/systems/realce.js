import * as THREE from 'three'
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js'

// El «realce» de un mapa hecho en Blender (01/01/2027, de prueba en Roma).
//
// Isidro, tras ver vídeos de gente que hace juegos: «hablan de ruido procedural,
// normal maps, roughness map, sombras suaves, cielo HDRI, luz volumétrica,
// etalonaje… me gustaría mejorar las texturas de todo, sin tener que rehacer todo».
//
// Los mapas llevan la luz HORNEADA: cada punto ya sabe cuánta le llega, y por eso van
// con el material más barato que hay, que no calcula nada. Ese material no entiende de
// relieve, ni de brillo, ni recoge sombras. Aquí se le añade todo eso al sombreador sin
// quitarle la luz horneada ni tocar el modelo:
//
//   · relieve: la luz horneada se reparte según hacia dónde mire cada punto de la
//     textura. Como el mapa de luz dice cuánta llega pero no de dónde, se deduce: lo muy
//     claro está al sol (y su dirección se sabe, la del horneado) y lo oscuro, a la sombra;
//   · brillo: el reflejo del sol y del cielo, según lo áspero que sea cada punto;
//   · sombras: las de la tropa y los alienz caen de verdad en el suelo, con el mismo mapa
//     de sombras que el juego ya dibujaba (y que en estos mapas no recogía nadie);
//   · grano: el suelo lleva detalle fino que se repite, encima de la imagen grande;
//   · desgaste: manchas grandes de ruido en los muros, para que no se vea la misma foto;
//   · color: una curva al final (etalonaje), metida en el paso que ya hacía el mapeo de
//     tonos: no cuesta una pasada más;
//   · cielo: un HDRI de Poly Haven para lo que reflejan armas, cascos y alienz;
//   · rayos de sol: unas láminas que se suman, en una sola llamada de dibujado.
//
// Solo se carga si el escenario lo pide (`realce` en escenarios.js): los demás mapas ni
// se enteran. Las imágenes las hace `herramientas/realce.mjs`. `poner(false)` deja el
// mapa EXACTAMENTE como el de siempre, para poder comparar en plena partida.

const VERT = /* glsl */`
  varying vec3 vMundo;
  varying vec3 vNormalMundo;
`
const FRAG = /* glsl */`
  varying vec3 vMundo;
  varying vec3 vNormalMundo;
  uniform float uRealce;
  uniform sampler2D uRelieve;  // solo lo que trae su propia imagen de relieve (Roma)
  uniform sampler2D uGrano;
  uniform vec4 uFinura;        // grano: metros del pequeño, del grande, cuánto tiñe, cuánto relieve
  uniform vec2 uTexel;         // lo que mide un píxel de la imagen
  uniform float uHondo;        // cuánto relieve sale de lo pintado
  uniform float uAspero;
  uniform vec3 uCompensa;
  uniform float uTiempo;
  uniform float uAzul;         // cuánto más azul que rojo es un charco
  uniform sampler2D uSombra;
  uniform mat4 uMatSombra;
  uniform vec4 uDatosSombra;   // ¿hay?, lado del mapa en píxeles, margen, fuerza
  uniform vec3 uSol;           // hacia el sol
  uniform vec3 uColorSol;
  uniform vec3 uColorCielo;
  uniform vec2 uUmbral;        // desde qué luz horneada se está a la sombra y al sol
  uniform vec2 uFuerza;        // relieve, brillo

  float azarRe (vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  float nubeRe (vec2 p) {
    vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(azarRe(i), azarRe(i + vec2(1.0, 0.0)), f.x), mix(azarRe(i + vec2(0.0, 1.0)), azarRe(i + vec2(1.0, 1.0)), f.x), f.y);
  }
  float altoDe (vec3 c) { return sqrt(dot(c, vec3(0.3, 0.59, 0.11))); }
  float hayLuz (vec2 uv, float z) { return step(z, dot(texture2D(uSombra, uv), vec4(255.0 / 256.0 / vec3(1.0, 256.0, 65536.0), 1.0 / 16777216.0))); }
  // La sombra con el borde suave: nueve puntos repartidos según dónde caiga el píxel.
  float luzDelSol (vec3 p) {
    vec4 c = uMatSombra * vec4(p, 1.0);
    vec3 s = c.xyz / c.w;
    if (s.x < 0.002 || s.x > 0.998 || s.y < 0.002 || s.y > 0.998 || s.z > 1.0) return 1.0;
    float z = s.z - uDatosSombra.z;
    float t = 1.0 / uDatosSombra.y;
    vec2 q = s.xy * uDatosSombra.y + 0.5;
    vec2 f = fract(q);
    vec2 b = (floor(q) - 0.5) * t;
    // Primero las cuatro esquinas: si coinciden —casi todo el suelo— ya está.
    float e0 = hayLuz(b + vec2(-t, -t), z); float e1 = hayLuz(b + vec2(t, -t), z);
    float e2 = hayLuz(b + vec2(-t, t), z); float e3 = hayLuz(b + vec2(t, t), z);
    float e = e0 + e1 + e2 + e3;
    if (e < 0.5 || e > 3.5) return e * 0.25;
    vec3 f0 = vec3(e0, hayLuz(b + vec2(0.0, -t), z), e1);
    vec3 f1 = vec3(hayLuz(b + vec2(-t, 0.0), z), hayLuz(b, z), hayLuz(b + vec2(t, 0.0), z));
    vec3 f2 = vec3(e2, hayLuz(b + vec2(0.0, t), z), e3);
    vec3 col = (f0 * (1.0 - f.y) + f1 + f2 * f.y) * 0.5;
    return (col.x * (1.0 - f.x) + col.y + col.z * f.x) * 0.5;
  }
`

// Hacia dónde mira cada punto (`n`), cuánto tiñe el grano (`tono`) y lo áspero que es.
// Lo comparten los materiales con la luz horneada y los suelos que alumbra el juego.
const RELIEVE = /* glsl */`
    vec3 N = normalize(vNormalMundo) * (gl_FrontFacing ? 1.0 : -1.0);
    vec3 V = normalize(cameraPosition - vMundo);
    vec3 tono = vec3(1.0);
    float aspero = uAspero;
    float charco = 0.0;
    vec2 tx = dFdx(vMapUv); vec2 ty = dFdy(vMapUv);
    #ifdef CON_RELIEVE
      vec3 t3 = texture2D(uRelieve, vMapUv).xyz;
      vec2 pend = (t3.xy * 2.0 - 1.0) * uFuerza.x;
      aspero = t3.z;
    #else
      // De la propia imagen: lo que sube o baja hasta el punto de al lado. De lejos el
      // punto de al lado está más lejos, y el relieve se va apagando solo.
      vec2 huella = (abs(tx) + abs(ty)) * 0.7;
      vec2 paso = max(uTexel, huella);
      float h0 = altoDe(sampledDiffuseColor.rgb);
      float hx = altoDe(texture2D(map, vMapUv + vec2(paso.x, 0.0)).rgb);
      float hy = altoDe(texture2D(map, vMapUv + vec2(0.0, paso.y)).rgb);
      vec2 pend = vec2(h0 - hx, hy - h0) * uHondo * clamp(uTexel * 5.0 / paso, 0.0, 1.0);
      pend *= uFuerza.x * inversesqrt(1.0 + dot(pend, pend));
    #endif

    // Los ejes de la textura en el mundo, por lo que cambia de un píxel al de al lado.
    vec3 px = dFdx(vMundo); vec3 py = dFdy(vMundo);
    vec3 a1 = cross(py, N); vec3 a2 = cross(N, px);
    vec3 T = a1 * tx.x + a2 * ty.x;
    vec3 B = -(a1 * tx.y + a2 * ty.y);      // en estos modelos la v de la imagen va hacia abajo
    float esc = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-12));
    #ifdef CARA_ATRAS
      esc = -esc;
    #endif
    vec3 n = N + (T * pend.x + B * pend.y) * esc;

    #ifdef CON_GRANO
      // El suelo: dos tamaños del mismo grano, girado uno, para que no se vea la cuadrícula.
      vec3 g1 = texture2D(uGrano, vMundo.xz / uFinura.x).xyz;
      vec3 g2 = texture2D(uGrano, vec2(vMundo.x * 0.8 - vMundo.z * 0.6, vMundo.x * 0.6 + vMundo.z * 0.8) / uFinura.y).xyz;
      // El grande dice dónde se nota el pequeño (a rodales: parejo se veía la repetición),
      // y en lo oscuro —las trampillas de madera, la boca de un túnel— no hay tierra que valga.
      float tierra = smoothstep(0.02, 0.09 + 0.1 * uFinura.z, dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11)));
      float rodal = tierra * mix(0.35, 1.0, smoothstep(0.36, 0.62, g2.z));
      n.xz += ((vec2(g1.x, -g1.y) * 2.0 - vec2(1.0, -1.0)) * rodal + (g2.xy * 2.0 - 1.0) * 0.5 * tierra) * uFuerza.x * uFinura.w;
      tono *= mix(1.0, g1.z * 2.0, rodal * uFinura.z) * mix(1.0, g2.z * 2.0, 0.5 * tierra * uFinura.z);
      aspero += (g1.z - 0.5) * 0.3;
      #ifdef CON_CHARCOS
        // El agua que va PINTADA en la pista (el canal del Taj, los charcos de Calcuta):
        // lo que tira a azul entre tierra o piedra roja. Ahí no hay grano que valga: se
        // riza un poco y refleja el cielo.
        charco = smoothstep(0.0, 0.05, sampledDiffuseColor.b - sampledDiffuseColor.r * uAzul);
        vec2 r1 = vec2(nubeRe(vMundo.xz * 2.1 + uTiempo * vec2(0.5, 0.3)), nubeRe(vMundo.zx * 2.4 - uTiempo * vec2(0.35, 0.5))) - 0.5;
        n = mix(n, N + vec3(r1.x, 0.0, r1.y) * 0.16, charco);
        tono = mix(tono, vec3(1.0), charco);
        aspero = mix(aspero, 0.16, charco);
      #endif
    #else
      // Los muros: manchas grandes y churretes que bajan, y el pie más sucio.
      bool llano = abs(N.y) > 0.6;
      vec2 m = llano ? vMundo.xz : vec2(vMundo.x + vMundo.z, vMundo.y);
      float mancha = nubeRe(m * vec2(0.55, 0.4)) * 0.6 + nubeRe(m * vec2(2.3, 0.55) + 17.0) * 0.4;
      tono *= mix(vec3(0.74, 0.72, 0.7), vec3(1.1, 1.08, 1.05), smoothstep(0.2, 0.75, mancha));
      aspero = clamp(aspero + (mancha - 0.5) * 0.2, 0.08, 1.0);
      #ifdef CON_MURO
        vec2 q = llano ? vMundo.xz : vec2(abs(N.x) > abs(N.z) ? vMundo.z : vMundo.x, vMundo.y);
        vec3 g1 = texture2D(uGrano, q / uFinura.x).xyz;
        vec2 gp = (g1.xy * 2.0 - 1.0) * uFuerza.x * uFinura.w;
        n += llano ? vec3(gp.x, 0.0, -gp.y) : (abs(N.x) > abs(N.z) ? vec3(0.0, gp.y, gp.x) : vec3(gp.x, gp.y, 0.0));
        tono *= mix(1.0, g1.z * 2.0, uFinura.z);
      #endif
    #endif
    n = normalize(n);
`

// Va después de sumar la luz horneada y antes de la niebla.
const CUERPO = /* glsl */`
  if (uRealce > 0.5) {
    ${RELIEVE}
    // La luz que le tocó a este punto en el horneado: de su mapa de luz o, en lo que la
    // lleva en los vértices, de su color.
    #if defined( USE_LIGHTMAP )
      vec3 luzH = lightMapTexel.rgb * lightMapIntensity * RECIPROCAL_PI;
      vec3 base = diffuseColor.rgb;
    #elif defined( USE_COLOR ) || defined( USE_COLOR_ALPHA )
      vec3 luzH = vColor.rgb;
      vec3 base = diffuseColor.rgb / max(vColor.rgb, vec3(0.01));
    #else
      vec3 luzH = vec3(0.8);
      vec3 base = diffuseColor.rgb / 0.8;
    #endif
    // Cuánto de ella es sol directo.
    float claro = dot(luzH, vec3(0.3, 0.59, 0.11));
    float sol = smoothstep(uUmbral.x, uUmbral.y, claro);
    // La del cielo viene de arriba y, a la sombra, también rebota del lado del sol.
    vec3 deDonde = normalize(vec3(uSol.x * 0.5, 0.8, 0.45));
    float d0 = max(dot(N, uSol), 0.0); float d1 = max(dot(n, uSol), 0.0);
    float c0 = 0.62 + 0.38 * dot(N, deDonde); float c1 = 0.62 + 0.38 * dot(n, deDonde);
    float directo = 2.6 * sol;
    float reparto = clamp((c1 + directo * d1) / (c0 + directo * d0), 0.25, 1.9);
    vec3 luz = luzH * reparto;

    // La sombra de los que andan por aquí: quita el sol y deja la del cielo, más fría.
    float s = 1.0;
    #ifdef CON_SOMBRA
      if (uDatosSombra.x > 0.5) {
        s = luzDelSol(vMundo + N * 0.03);
        vec3 sinSol = vec3(0.36, 0.38, 0.44);
        luz *= mix(vec3(1.0), mix(sinSol, vec3(0.72), 1.0 - sol), (1.0 - s) * uDatosSombra.w);
      }
    #endif

    reflectedLight.indirectDiffuse = luz * base * tono;

    // El brillo: el sol reflejado (lo pulido, un punto fuerte; lo áspero, nada) y el
    // cielo, que se ve más cuanto más de canto se mira.
    float a = max(aspero * aspero, 0.02);
    float p = 2.0 / (a * a) - 2.0;
    vec3 H = normalize(uSol + V);
    float punto = (p + 8.0) * 0.04 * pow(max(dot(n, H), 0.0), max(p, 0.001)) * 0.05 * d1 * sol * s;
    #ifdef CON_GRANO
      // La tierra seca no refleja el cielo (salían rayitas blancas); un charco, sí.
      float canto = charco * (0.1 + 0.9 * pow(1.0 - max(dot(n, V), 0.0), 4.0)) * 0.9;
    #else
      float canto = pow(1.0 - max(dot(n, V), 0.0), 5.0) * (1.0 - aspero * 0.9) * 0.6;
    #endif
    reflectedLight.indirectDiffuse += (uColorSol * min(punto, 1.5) + uColorCielo * canto * min(claro * 2.0, 1.0)) * uFuerza.y;
  }
`

// Los suelos que alumbra el juego y no el horneado (Lyon, Marsella, París, Nápoles y el
// césped de Madrid): ahí basta con torcer la normal antes de que three eche la luz. Con
// el sol cambiado de sitio el suelo llano recibiría otra cantidad: `uCompensa` lo iguala.
const CUERPO_ESTANDAR = /* glsl */`
  if (uRealce > 0.5) {
    ${RELIEVE}
    normal = normalize((viewMatrix * vec4(n, 0.0)).xyz);
    diffuseColor.rgb *= tono * uCompensa;
    roughnessFactor = clamp(aspero, 0.3, 1.0);
    metalnessFactor = 0.0;
  }
`

// El etalonaje. Se trabaja sobre la raíz de cada color, que es casi como lo ve el ojo.
// Tres curvas, y las tres se escriben de una vez al cargar este archivo: three solo deja
// una «a medida» (Custom), así que las otras dos ocupan el sitio de dos mapeos de tonos
// que el juego no usa. Cambiar de mapa es cambiar de una a otra, sin rehacer textos.
//   normal  sombras frías, luces cálidas y un punto más de contraste;
//   clara   para los suelos oscuros (Isidro: «los personajes no quedan bien resaltados
//           cuando el suelo es oscuro»): abre las sombras antes de dar contraste;
//   noche   abre menos y no enfría: el color lo ponen las luces del sitio.
const CURVAS = {
  normal: { funcion: 'Custom', tono: THREE.CustomToneMapping, abre: 1, contraste: 0.3, viveza: 1.1, sombras: [-0.012, -0.002, 0.014], luces: [0.016, 0.006, -0.014] },
  clara: { funcion: 'Reinhard', tono: THREE.ReinhardToneMapping, abre: 0.84, contraste: 0.3, viveza: 1.1, sombras: [-0.008, 0, 0.012], luces: [0.014, 0.006, -0.012] },
  noche: { funcion: 'Cineon', tono: THREE.CineonToneMapping, abre: 0.9, contraste: 0.28, viveza: 1.12, sombras: [-0.006, -0.002, 0.012], luces: [0.01, 0.003, -0.008] }
}
const v3 = v => 'vec3(' + v.map(x => x.toFixed(4)).join(', ') + ')'
const curva = c => /* glsl */`vec3 ${c.funcion}ToneMapping( vec3 color ) {
  vec3 s = sqrt(clamp(NeutralToneMapping(color), 0.0, 1.0));
  s = pow(s, vec3(${c.abre.toFixed(3)}));
  s = mix(s, s * s * (3.0 - 2.0 * s), ${c.contraste.toFixed(3)});
  float l = dot(s, vec3(0.3, 0.59, 0.11));
  s = mix(vec3(l), s, ${c.viveza.toFixed(3)});
  s += mix(${v3(c.sombras)}, ${v3(c.luces)}, smoothstep(0.15, 0.8, l)) * (1.0 - abs(2.0 * l - 1.0) * 0.5);
  s = clamp(s, 0.0, 1.0);
  return s * s;
}`
{
  // Fuera las tres de fábrica y las nuevas al final, donde ya existe la neutra.
  let trozo = THREE.ShaderChunk.tonemapping_pars_fragment
  for (const c of Object.values(CURVAS)) {
    const de = trozo.indexOf(`vec3 ${c.funcion}ToneMapping( vec3 color ) {`)
    let i = trozo.indexOf('{', de); let hondo = 0
    do { if (trozo[i] === '{') hondo++; else if (trozo[i] === '}') hondo--; i++ } while (hondo > 0)
    trozo = trozo.slice(0, de) + trozo.slice(i)
  }
  THREE.ShaderChunk.tonemapping_pars_fragment = trozo + '\n' + Object.values(CURVAS).map(curva).join('\n') + '\n'
}

// --- qué es cada material --------------------------------------------------------------
// Lo que no se toca: lo que alumbra, el agua y las telas (llevan su propio sombreador),
// las plantas, los cristales y los letreros.
const FUERA = /^(brillo|foco|agua|mar($|-)|rio|sena$|atlantico|laguna|estanque|canal|cielo|negro|vidrio|cristal|ny-vidrio|sp-vidrio|hojas|selva|musgo|bandera|toldo|vela|rompiente|letrero|cartel|rotulo|tienda|numero|reloj|sombra|boca|pintura|mancha|surco|celosia|butacas|piel$|homenaje|fresco|espirales|cebolla|cana$|tren$|loco$|vagon$|tranvia|ferry)/
// De qué es un suelo, por cómo se llama. Lo demás, del que diga el mapa.
const NATURAL = new Set(['hierba', 'nieve', 'arena', 'tierra'])
const FAMILIAS = [
  [/^tabl(a|on)|cubierta-alien/, 'muro'], [/cesped|hierba|pasto|^campo/, 'hierba'], [/nieve|hielo/, 'nieve'], [/calzada|asfalto|avenida/, 'asfalto'],
  [/arena$|arena-|meseta/, 'arena'], [/tierra|camino|grava|ladera|cauce/, 'tierra'], [/losa|acera|granito|adoquin|mosaico|rampa|ruedo/, 'piedra']
]
// Metros que ocupa el grano (pequeño y grande), cuánto tiñe, cuánto relieve y lo áspero.
const GRANO = {
  arena: [2.1, 5.9, 0.85, 0.8, 0.95],
  tierra: [2.3, 6.1, 1, 1, 0.95],
  piedra: [1.9, 5.3, 0.6, 0.55, 0.72],
  asfalto: [1.9, 5.3, 0.75, 0.6, 0.8],
  nieve: [2.9, 7.7, 1, 0.9, 0.62],
  hierba: [2.2, 6.3, 0.9, 0.9, 0.95],
  muro: [2.3, 6.3, 0.7, 0.6, 0.86]
}

// Cómo es la luz de cada hora: el brillo del sol, el reflejo del cielo, y cuánto se sube
// lo que alumbra a la tropa (el sol, la bóveda y lo que reflejan armas y cascos).
const HORAS = {
  dia: { cielo: 'dia', colorSol: [1, 0.94, 0.82], colorCielo: [0.5, 0.64, 0.82], sol: 1.2, boveda: 1.6, ambiente: 0.9 },
  manana: { cielo: 'dia', colorSol: [1, 0.86, 0.66], colorCielo: [0.56, 0.64, 0.76], sol: 1.25, boveda: 1.6, ambiente: 0.9 },
  ocaso: { cielo: 'ocaso', colorSol: [1, 0.7, 0.42], colorCielo: [0.7, 0.55, 0.5], sol: 1.35, boveda: 1.6, ambiente: 1 },
  noche: { cielo: 'noche', colorSol: [0.62, 0.7, 0.95], colorCielo: [0.28, 0.32, 0.5], sol: 1.3, boveda: 1.8, ambiente: 1, sombra: 0.8 },
  nublado: { cielo: 'nieve', colorSol: [0.9, 0.93, 1], colorCielo: [0.6, 0.66, 0.72], sol: 1.15, boveda: 1.5, ambiente: 0.9, sombra: 0.65 }
}

// Lo que parte de cada material mira hacia arriba y va a ras de suelo: eso es un suelo.
// Por la forma y no por el nombre, que cada guion de Blender les pone el suyo.
function cuantoDeSuelo (mallas) {
  const p = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()]
  const u = new THREE.Vector3(); const v = new THREE.Vector3()
  let suelo = 0; let llano = 0; let todo = 0
  for (const o of mallas) {
    const pos = o.geometry.attributes.position; const ind = o.geometry.index
    const n = ind ? ind.count : pos.count
    const salto = Math.max(1, Math.floor(n / 3 / 3000)) * 3       // con tres mil triángulos sobra
    for (let i = 0; i + 2 < n; i += salto) {
      for (let k = 0; k < 3; k++) p[k].fromBufferAttribute(pos, ind ? ind.getX(i + k) : i + k).applyMatrix4(o.matrixWorld)
      u.subVectors(p[1], p[0]); v.subVectors(p[2], p[0]); u.cross(v)
      const area = u.length(); todo += area
      if (Math.abs(u.y) > area * 0.6) llano += area
      if (Math.abs(u.y) > area * 0.85 && (p[0].y + p[1].y + p[2].y) / 3 < 1.2) suelo += area
    }
  }
  return todo ? [suelo / todo, llano / todo] : [0, 0]
}

export async function crearRealce ({ cfg, raiz, renderer, scene, sun, baseUrl, anisotropia }) {
  const carpeta = `${baseUrl}models/realce/`
  const cargador = new THREE.TextureLoader()
  const bajadas = new Map()
  const textura = (nombre, color) => {
    if (bajadas.has(nombre)) return bajadas.get(nombre)
    const promesa = cargador.loadAsync(carpeta + nombre + '.webp').then(t => {
      t.flipY = false                         // como las texturas de un .glb
      t.wrapS = t.wrapT = THREE.RepeatWrapping
      // El color, con todo el filtro; el relieve y el grano, con menos: de canto casi no
      // se nota y cada muestra de más se paga en media pantalla.
      t.anisotropy = color ? anisotropia : Math.min(anisotropia, 2)
      if (color) t.colorSpace = THREE.SRGBColorSpace
      return t
    })
    bajadas.set(nombre, promesa)
    return promesa
  }
  const hora = HORAS[cfg.hora ?? 'dia']
  const haciaElSol = new THREE.Vector3(...cfg.sol).normalize()
  // El de la tropa, siempre algo hacia la cámara: si el del horneado viene del fondo, los
  // soldados daban la espalda a la sombra y salían como siluetas.
  const solTropa = new THREE.Vector3(...(cfg.solTropa ?? [cfg.sol[0], cfg.sol[1], Math.max(cfg.sol[2], 0.16)])).normalize()
  const corte = cfg.corte ?? 0.45
  const comunes = {
    uRealce: { value: 1 },
    uSombra: { value: null },
    uMatSombra: { value: sun.shadow.matrix },
    uDatosSombra: { value: new THREE.Vector4(0, 2048, 0.0012, cfg.sombra ?? hora.sombra ?? 1) },
    uSol: { value: haciaElSol },
    uColorSol: { value: new THREE.Color(...(cfg.colorSol ?? hora.colorSol)) },
    uColorCielo: { value: new THREE.Color(...(cfg.colorCielo ?? hora.colorCielo)) },
    // La luz horneada a la que se está a la sombra y al sol.
    uUmbral: { value: new THREE.Vector2(...(cfg.umbral ?? [corte * 0.5, corte * 1.45])) },
    uFuerza: { value: new THREE.Vector2(cfg.relieve ?? 1, cfg.brillo ?? 1) },
    uCompensa: { value: new THREE.Vector3(...(cfg.compensa ?? [1, 1, 1])) },
    uTiempo: { value: 0 },
    uAzul: { value: cfg.charcos ?? 1 }
  }

  // --- los materiales -----------------------------------------------------------
  const hechos = []
  const esperas = []
  const grupos = new Map()
  raiz.updateWorldMatrix(true, true)
  const mirar = o => {
    if (o.name === 'ciudad') return           // lo lejano no llega a enseñar el detalle
    const m = o.material
    if (o.isMesh && m?.map && !m.transparent && !FUERA.test(m.name) && !Object.hasOwn(m, 'onBeforeCompile') && (m.isMeshBasicMaterial || m.isMeshStandardMaterial)) {
      if (!grupos.has(m)) grupos.set(m, [])
      grupos.get(m).push(o)
    }
    for (const h of o.children) mirar(h)
  }
  mirar(raiz)
  for (const [m, mallas] of grupos) {
    const dice = cfg.materiales?.[m.name] ?? {}
    const pieza = /^Material_/.test(m.name)   // los monumentos de Meshy: solo su relieve
    const porNombre = /^pista/.test(m.name) ? cfg.suelo : FAMILIAS.find(([re]) => re.test(m.name))?.[1]
    const [raso, llano] = pieza ? [0, 0] : cuantoDeSuelo(mallas)
    // Un monte o una duna también son suelo, aunque suban: su grano va visto desde arriba.
    const suelo = dice.suelo ?? (raso > 0.7 || (llano > 0.6 && NATURAL.has(porNombre)))
    const familia = suelo ? (dice.grano ?? porNombre ?? cfg.suelo) : 'muro'
    const [chico, grande, tine, relieve, aspero] = GRANO[familia]
    const im = m.map.image
    const propio = {
      uRelieve: { value: null },
      uGrano: { value: null },
      uFinura: { value: new THREE.Vector4(chico, grande, tine, relieve) },
      uTexel: { value: new THREE.Vector2(1 / (im?.width ?? 512), 1 / (im?.height ?? 512)) },
      uHondo: { value: dice.hondo ?? (pieza ? 2.2 : suelo ? 4.5 : 3.6) },
      uAspero: { value: dice.aspero ?? (pieza ? 0.8 : aspero) }
    }
    const ficha = { m, antes: m.map, ahora: m.map, clase: pieza ? 'pieza' : suelo ? 'suelo-' + familia : 'muro' }
    hechos.push(ficha)
    if (!pieza) esperas.push(textura('grano-' + familia).then(t => { propio.uGrano.value = t }))
    m.defines = { ...m.defines }
    if (dice.textura) {
      // Roma trae su relieve y su color más nítido hechos aparte.
      m.defines.CON_RELIEVE = ''
      esperas.push(textura(`${cfg.lugar}-${dice.textura}-r`).then(t => { propio.uRelieve.value = t }))
      if (!dice.mismoColor) esperas.push(textura(`${cfg.lugar}-${dice.textura}`, true).then(t => { ficha.ahora = t }))
    }
    if (suelo) { m.defines.CON_GRANO = ''; m.defines.CON_SOMBRA = ''; if (cfg.charcos && /^pista/.test(m.name)) m.defines.CON_CHARCOS = '' } else if (!pieza) m.defines.CON_MURO = ''
    const estandar = m.isMeshStandardMaterial
    m.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, comunes, propio)
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\n' + VERT)
        .replace('#include <project_vertex>', `#include <project_vertex>
          vMundo = (modelMatrix * vec4(transformed, 1.0)).xyz;
          vNormalMundo = mat3(modelMatrix) * normal;`)
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\n' + FRAG)
      sh.fragmentShader = estandar
        ? sh.fragmentShader.replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + CUERPO_ESTANDAR)
        : sh.fragmentShader.replace('vec3 outgoingLight = reflectedLight.indirectDiffuse;', CUERPO + '\n  vec3 outgoingLight = reflectedLight.indirectDiffuse;')
    }
    m.customProgramCacheKey = () => 'realce'      // lo que cambia entre ellos va en `defines`
    m.needsUpdate = true
  }

  // --- el cielo de verdad, para los reflejos ---------------------------------------
  let reflejos = null
  esperas.push(new HDRLoader().loadAsync(`${carpeta}${cfg.cielo ?? 'cielo-' + hora.cielo}.hdr`).then(t => {
    t.mapping = THREE.EquirectangularReflectionMapping
    const pmrem = new THREE.PMREMGenerator(renderer)
    reflejos = pmrem.fromEquirectangular(t).texture
    pmrem.dispose(); t.dispose()
  }))
  await Promise.all(esperas)

  // --- los rayos de sol ------------------------------------------------------------
  const tiempo = comunes.uTiempo
  const rayos = cfg.rayos ? hacerRayos(cfg.rayos, haciaElSol, tiempo) : null
  if (rayos) raiz.add(rayos)

  // El sol del juego, donde estaba el del horneado: antes la tropa recibía la luz por un
  // lado y las columnas echaban la sombra hacia el otro. La caja de las sombras se
  // ajusta al campo visto desde ahí.
  const sol = { pos: new THREE.Vector3(), caja: [0, 0, 0, 0, 0, 0] }
  {
    sol.pos.copy(sun.target.position).addScaledVector(solTropa, 48)
    const ojo = new THREE.Matrix4().lookAt(sol.pos, sun.target.position, new THREE.Vector3(0, 1, 0))
    const alReves = ojo.clone().setPosition(sol.pos).invert()
    const c = new THREE.Box3()
    for (const x of [-8.5, 8.5]) for (const y of [0, 3]) for (const z of [7, -54]) c.expandByPoint(new THREE.Vector3(x, y, z).applyMatrix4(alReves))
    sol.caja = [c.min.x, c.max.x, c.max.y, c.min.y, Math.max(1, -c.max.z - 6), -c.min.z + 3]
  }
  const cajaDe = k => [k.left, k.right, k.top, k.bottom, k.near, k.far]
  const ponerCaja = d => {
    const k = sun.shadow.camera;
    [k.left, k.right, k.top, k.bottom, k.near, k.far] = d
    k.updateProjectionMatrix()
  }
  const boveda = scene.children.find(o => o.isHemisphereLight)
  const tono = CURVAS[cfg.curva ?? 'normal'].tono
  let deSiempre = null

  const realce = {
    puesto: false,
    poner (si) {
      if (realce.puesto === si) return
      realce.puesto = si
      comunes.uRealce.value = si ? 1 : 0
      for (const f of hechos) f.m.map = si ? f.ahora : f.antes
      if (rayos) rayos.visible = si
      if (si) {
        // Lo que había se apunta al ponerlo, no al crearlo: cada misión deja el sol a su
        // manera al vestirse, y al quitar el realce tiene que quedar el suyo.
        deSiempre = { pos: sun.position.clone(), fuerza: sun.intensity, color: sun.color.clone(), caja: cajaDe(sun.shadow.camera), boveda: boveda?.intensity, entorno: scene.environment, entornoFuerza: scene.environmentIntensity, tono: renderer.toneMapping }
        if (!cfg.solFijo) { sun.position.copy(sol.pos); ponerCaja(sol.caja) }
        sun.intensity = cfg.fuerzaSol ?? deSiempre.fuerza * hora.sol
        if (cfg.tonoSol) sun.color.setRGB(...cfg.tonoSol)
        if (boveda) boveda.intensity = cfg.boveda ?? deSiempre.boveda * hora.boveda
        scene.environment = reflejos
        scene.environmentIntensity = cfg.ambiente ?? hora.ambiente
        renderer.toneMapping = tono
      } else if (deSiempre) {
        sun.position.copy(deSiempre.pos); sun.intensity = deSiempre.fuerza; sun.color.copy(deSiempre.color); ponerCaja(deSiempre.caja)
        if (boveda) boveda.intensity = deSiempre.boveda
        scene.environment = deSiempre.entorno
        scene.environmentIntensity = deSiempre.entornoFuerza
        renderer.toneMapping = deSiempre.tono
      }
    },
    // Cada fotograma: el mapa de sombras es otro si cambia la calidad (y en baja no hay).
    paso (dt) {
      tiempo.value += dt
      // En calidad baja, fuera: un móvil justo se queda con el mapa de siempre (solo
      // conserva el color y el cielo, que no cuestan).
      const conFuerza = realce.puesto && renderer.shadowMap.enabled
      comunes.uRealce.value = conFuerza ? 1 : 0
      if (rayos) rayos.visible = conFuerza
      const mapa = renderer.shadowMap.enabled && sun.castShadow ? sun.shadow.map : null
      comunes.uSombra.value = mapa?.texture ?? null
      comunes.uDatosSombra.value.x = mapa ? 1 : 0
      comunes.uDatosSombra.value.y = mapa?.width ?? 2048
    },
    // Qué se ha hecho con cada material (lo miran las pruebas).
    clases: () => hechos.map(f => f.m.name + ':' + f.clase),
    comunes,
    rayos
  }
  return realce
}

// Láminas a lo largo del sol que siempre dan la cara a la cámara, más densas donde
// cruzan polvo. Una sola malla: los cuatro puntos de cada una van con su sitio y su ancho.
function hacerRayos (lista, sol, t) {
  const pie = []; const lado = []; const azar = []; const indice = []
  lista.forEach(([x, z, ancho, largo], i) => {
    for (const [u, v] of [[-1, 0], [1, 0], [1, 1], [-1, 1]]) { pie.push(x, 0, z); lado.push(u, v, ancho, largo); azar.push(i * 7.3) }
    const b = i * 4; indice.push(b, b + 1, b + 2, b, b + 2, b + 3)
  })
  const g = new THREE.BufferGeometry()
  g.setAttribute('position', new THREE.Float32BufferAttribute(pie, 3))
  g.setAttribute('lado', new THREE.Float32BufferAttribute(lado, 4))
  g.setAttribute('azar', new THREE.Float32BufferAttribute(azar, 1))
  g.setIndex(indice)
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({
    name: 'rayos-de-sol',
    uniforms: { sol: { value: sol }, t, color: { value: new THREE.Color(1.0, 0.86, 0.62) }, fuerza: { value: 0.22 } },
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false,
    vertexShader: `
      attribute vec4 lado; attribute float azar;
      uniform vec3 sol;
      varying vec2 vL; varying float vA;
      void main () {
        vec3 p = position + sol * lado.y * lado.w;
        vec3 de = normalize(cross(sol, cameraPosition - p));
        p += de * lado.x * lado.z * (1.0 - 0.25 * lado.y);
        vL = lado.xy; vA = azar;
        gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
      }`,
    fragmentShader: `
      uniform vec3 color; uniform float t; uniform float fuerza;
      varying vec2 vL; varying float vA;
      float h (float n) { return fract(sin(n) * 43758.5453); }
      float r (float x) { float i = floor(x); float f = fract(x); f = f * f * (3.0 - 2.0 * f); return mix(h(i), h(i + 1.0), f); }
      void main () {
        float b = 1.0 - vL.x * vL.x; b *= b;
        float punta = smoothstep(0.0, 0.12, vL.y) * (1.0 - smoothstep(0.45, 1.0, vL.y));
        float hebras = 0.55 + 0.45 * r(vL.x * 5.0 + vA + t * 0.15);
        float polvo = 0.7 + 0.3 * r(vL.y * 9.0 - t * 0.25 + vA * 3.0);
        gl_FragColor = vec4(color * b * punta * hebras * polvo * fuerza, 1.0);
      }`
  }))
  m.frustumCulled = false
  m.renderOrder = 4
  m.raycast = () => {}
  return m
}
