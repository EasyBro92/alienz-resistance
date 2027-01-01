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
  uniform sampler2D uRelieve;
  uniform sampler2D uGrano;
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

// Va después de sumar la luz horneada y antes de la niebla.
const CUERPO = /* glsl */`
  #ifdef USE_LIGHTMAP
  if (uRealce > 0.5) {
    vec3 N = normalize(vNormalMundo) * (gl_FrontFacing ? 1.0 : -1.0);
    vec3 V = normalize(cameraPosition - vMundo);
    vec3 t3 = texture2D(uRelieve, vMapUv).xyz;
    vec2 pend = (t3.xy * 2.0 - 1.0) * uFuerza.x;
    float aspero = t3.z;
    vec3 tono = vec3(1.0);

    // Los ejes de la textura en el mundo, por lo que cambia de un píxel al de al lado.
    vec3 px = dFdx(vMundo); vec3 py = dFdy(vMundo);
    vec2 tx = dFdx(vMapUv); vec2 ty = dFdy(vMapUv);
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
      vec3 g1 = texture2D(uGrano, vMundo.xz / 2.3).xyz;
      vec3 g2 = texture2D(uGrano, vec2(vMundo.x * 0.8 - vMundo.z * 0.6, vMundo.x * 0.6 + vMundo.z * 0.8) / 6.1).xyz;
      // El grande dice dónde se nota el pequeño (a rodales: parejo se veía la repetición),
      // y en lo oscuro —las trampillas de madera— no hay tierra que valga.
      float tierra = smoothstep(0.1, 0.24, dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11)));
      float rodal = tierra * mix(0.35, 1.0, smoothstep(0.36, 0.62, g2.z));
      n.xz += ((vec2(g1.x, -g1.y) * 2.0 - vec2(1.0, -1.0)) * rodal + (g2.xy * 2.0 - 1.0) * 0.5 * tierra) * uFuerza.x;
      tono *= mix(1.0, g1.z * 2.0, rodal) * mix(1.0, g2.z * 2.0, 0.5 * tierra);
    #else
      // Los muros: manchas grandes y churretes que bajan, y el pie más sucio.
      vec2 m = abs(N.y) > 0.6 ? vMundo.xz : vec2(vMundo.x + vMundo.z, vMundo.y);
      float mancha = nubeRe(m * vec2(0.55, 0.4)) * 0.6 + nubeRe(m * vec2(2.3, 0.55) + 17.0) * 0.4;
      tono *= mix(vec3(0.74, 0.72, 0.7), vec3(1.1, 1.08, 1.05), smoothstep(0.2, 0.75, mancha));
      aspero = clamp(aspero + (mancha - 0.5) * 0.2, 0.08, 1.0);
    #endif
    n = normalize(n);

    // Cuánto de la luz de este punto es sol directo.
    vec3 luzH = lightMapTexel.rgb * lightMapIntensity * RECIPROCAL_PI;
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

    reflectedLight.indirectDiffuse = luz * diffuseColor.rgb * tono;

    // El brillo: el sol reflejado (lo pulido, un punto fuerte; lo áspero, nada) y el
    // cielo, que se ve más cuanto más de canto se mira.
    float a = max(aspero * aspero, 0.02);
    float p = 2.0 / (a * a) - 2.0;
    vec3 H = normalize(uSol + V);
    float punto = (p + 8.0) * 0.04 * pow(max(dot(n, H), 0.0), max(p, 0.001)) * 0.05 * d1 * sol * s;
    #ifdef CON_GRANO
      float canto = 0.0;      // la tierra seca no refleja el cielo: salían rayitas blancas
    #else
      float canto = pow(1.0 - max(dot(n, V), 0.0), 5.0) * (1.0 - aspero * 0.9) * 0.6;
    #endif
    reflectedLight.indirectDiffuse += (uColorSol * min(punto, 1.5) + uColorCielo * canto * min(claro * 2.0, 1.0)) * uFuerza.y;
  }
  #endif
`

// El etalonaje. Se trabaja sobre la raíz de cada color, que es casi como lo ve el ojo.
const curva = c => /* glsl */`vec3 CustomToneMapping( vec3 color ) {
  vec3 s = sqrt(clamp(NeutralToneMapping(color), 0.0, 1.0));
  s = mix(s, s * s * (3.0 - 2.0 * s), ${c.contraste.toFixed(3)});
  float l = dot(s, vec3(0.3, 0.59, 0.11));
  s = mix(vec3(l), s, ${c.viveza.toFixed(3)});
  s += mix(vec3(${c.sombras.join(', ')}), vec3(${c.luces.join(', ')}), smoothstep(0.15, 0.8, l)) * (1.0 - abs(2.0 * l - 1.0) * 0.5);
  s = clamp(s, 0.0, 1.0);
  return s * s;
}`

export async function crearRealce ({ cfg, raiz, renderer, scene, sun, baseUrl, anisotropia }) {
  const carpeta = `${baseUrl}models/realce/${cfg.lugar}-`
  const cargador = new THREE.TextureLoader()
  const textura = (nombre, color) => cargador.loadAsync(carpeta + nombre + '.webp').then(t => {
    t.flipY = false                         // como las texturas de un .glb
    t.wrapS = t.wrapT = THREE.RepeatWrapping
    // El color, con todo el filtro; el relieve y el grano, con menos: de canto casi no
    // se nota y cada muestra de más se paga en media pantalla.
    t.anisotropy = color ? anisotropia : Math.min(anisotropia, 2)
    if (color) t.colorSpace = THREE.SRGBColorSpace
    return t
  })
  const haciaElSol = new THREE.Vector3(...cfg.sol).normalize()
  // El de la tropa, un poco más hacia la cámara: con el del horneado, que viene del
  // fondo, los soldados daban la espalda a la sombra y salían como siluetas.
  const solTropa = new THREE.Vector3(...(cfg.solTropa ?? cfg.sol)).normalize()
  const comunes = {
    uRealce: { value: 1 },
    uGrano: { value: null },
    uSombra: { value: null },
    uMatSombra: { value: sun.shadow.matrix },
    uDatosSombra: { value: new THREE.Vector4(0, 2048, 0.0012, 1) },
    uSol: { value: haciaElSol },
    uColorSol: { value: new THREE.Color(...cfg.colorSol) },
    uColorCielo: { value: new THREE.Color(...cfg.colorCielo) },
    uUmbral: { value: new THREE.Vector2(...cfg.umbral) },
    uFuerza: { value: new THREE.Vector2(cfg.relieve, cfg.brillo) }
  }

  // --- los materiales -----------------------------------------------------------
  const hechos = []
  const esperas = [textura('grano').then(t => { comunes.uGrano.value = t })]
  const vistos = new Set()
  raiz.traverse(o => {
    const m = o.material
    if (!o.isMesh || !m?.lightMap || vistos.has(m)) return
    vistos.add(m)
    const dice = cfg.materiales[m.name]
    if (!dice) return
    const propio = { uRelieve: { value: null } }
    const ficha = { m, antes: m.map, ahora: m.map }
    hechos.push(ficha)
    esperas.push(textura(dice.textura + '-r').then(t => { propio.uRelieve.value = t }))
    if (!dice.mismoColor) esperas.push(textura(dice.textura, true).then(t => { ficha.ahora = t }))
    m.defines = { ...m.defines }
    if (dice.suelo) { m.defines.CON_GRANO = ''; m.defines.CON_SOMBRA = '' }
    m.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, comunes, propio)
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\n' + VERT)
        .replace('#include <project_vertex>', `#include <project_vertex>
          vMundo = (modelMatrix * vec4(transformed, 1.0)).xyz;
          vNormalMundo = mat3(modelMatrix) * normal;`)
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', '#include <common>\n' + FRAG)
        .replace('vec3 outgoingLight = reflectedLight.indirectDiffuse;', CUERPO + '\n  vec3 outgoingLight = reflectedLight.indirectDiffuse;')
    }
    m.customProgramCacheKey = () => 'realce' + (dice.suelo ? '-suelo' : '')
    m.needsUpdate = true
  })

  // --- el cielo de verdad, para los reflejos ---------------------------------------
  const ambiente = { antes: scene.environment, antesFuerza: scene.environmentIntensity, ahora: null }
  esperas.push(new HDRLoader().loadAsync(carpeta + 'cielo.hdr').then(t => {
    t.mapping = THREE.EquirectangularReflectionMapping
    const pmrem = new THREE.PMREMGenerator(renderer)
    ambiente.ahora = pmrem.fromEquirectangular(t).texture
    pmrem.dispose(); t.dispose()
  }))
  await Promise.all(esperas)

  // --- los rayos de sol ------------------------------------------------------------
  const tiempo = { value: 0 }
  const rayos = cfg.rayos ? hacerRayos(cfg.rayos, haciaElSol, tiempo) : null
  if (rayos) raiz.add(rayos)

  // El sol del juego, donde estaba el del horneado: antes la tropa recibía la luz por un
  // lado y las columnas echaban la sombra hacia el otro. La caja de las sombras se
  // ajusta al campo visto desde ahí.
  const sol = { pos: new THREE.Vector3(), caja: [0, 0, 0, 0, 0, 0] }
  const caja = [sun.shadow.camera.left, sun.shadow.camera.right, sun.shadow.camera.top, sun.shadow.camera.bottom, sun.shadow.camera.near, sun.shadow.camera.far]
  const deSiempre = { pos: sun.position.clone(), caja, fuerza: sun.intensity, color: sun.color.clone() }
  {
    sol.pos.copy(sun.target.position).addScaledVector(solTropa, 48)
    const ojo = new THREE.Matrix4().lookAt(sol.pos, sun.target.position, new THREE.Vector3(0, 1, 0))
    const alReves = ojo.clone().setPosition(sol.pos).invert()
    const c = new THREE.Box3()
    for (const x of [-8.5, 8.5]) for (const y of [0, 3]) for (const z of [7, -54]) c.expandByPoint(new THREE.Vector3(x, y, z).applyMatrix4(alReves))
    sol.caja = [c.min.x, c.max.x, c.max.y, c.min.y, Math.max(1, -c.max.z - 6), -c.min.z + 3]
  }
  const ponerSol = (d, fuerza, color) => {
    sun.position.copy(d.pos)
    sun.intensity = fuerza; sun.color.copy(color)
    const k = sun.shadow.camera;
    [k.left, k.right, k.top, k.bottom, k.near, k.far] = d.caja
    k.updateProjectionMatrix()
  }

  THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment
    .replace(/vec3 CustomToneMapping\( vec3 color \) \{[\s\S]*$/, curva(cfg.curva) + '\n')
  const tonosAntes = renderer.toneMapping
  const cielo = scene.children.find(o => o.isHemisphereLight)
  const fuerzaCielo = cielo?.intensity

  const realce = {
    puesto: null,
    poner (si) {
      if (realce.puesto === si) return
      realce.puesto = si
      comunes.uRealce.value = si ? 1 : 0
      for (const f of hechos) f.m.map = si ? f.ahora : f.antes
      scene.environment = si ? ambiente.ahora : ambiente.antes
      scene.environmentIntensity = si ? cfg.ambiente : ambiente.antesFuerza
      ponerSol(si ? sol : deSiempre, si ? cfg.fuerzaSol : deSiempre.fuerza, si ? new THREE.Color(...cfg.tonoSol) : deSiempre.color)
      if (cielo) cielo.intensity = si ? cfg.cielo : fuerzaCielo
      renderer.toneMapping = si ? THREE.CustomToneMapping : tonosAntes
      if (rayos) rayos.visible = si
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
