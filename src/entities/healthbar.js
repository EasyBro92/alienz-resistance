import * as THREE from 'three'

// UNA malla por barra (auditoría 17/12): marco, fondo, relleno y coraza eran
// cuatro mallas con cuatro materiales, o sea cuatro llamadas de dibujado por
// unidad tocada; con treinta en el campo eran un centenar. Ahora es un plano
// que cubre las cuatro piezas y el sombreador pinta cada una en su sitio, con
// las mismas medidas de antes (marco 1,1 × 0,32; barra 1 × 0,2; coraza 1 × 0,12
// a 0,26 por encima).
const GEO = new THREE.PlaneGeometry(1.1, 0.48).translate(0, 0.08, 0)
const VERT = `
varying vec2 vPos;
void main () {
  vPos = position.xy;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`
const FRAG = `
uniform float ratio;
uniform float costra;
uniform vec3 relleno;
uniform vec3 fondo;
uniform vec3 marco;
uniform vec3 capa;
varying vec2 vPos;
void main () {
  vec4 c;
  if (abs(vPos.x) < 0.5 && abs(vPos.y) < 0.1) {
    c = vec4(vPos.x < ratio - 0.5 ? relleno : fondo, 1.0);
  } else if (costra > 0.0 && vPos.y > 0.2 && vPos.y < 0.32 && vPos.x > -0.5 && vPos.x < costra - 0.5) {
    c = vec4(capa, 1.0);
  } else if (abs(vPos.x) < 0.55 && abs(vPos.y) < 0.16) {
    c = vec4(marco, 0.85);
  } else {
    discard;
  }
  gl_FragColor = c;
  #include <colorspace_fragment>
}`

// Distancia a la que la barra se ve a su tamaño nominal. Más cerca se encoge y
// más lejos se agranda, de forma que en pantalla mide SIEMPRE lo mismo.
const REFERENCIA = 34

// Barra de vida que siempre mira a cámara. Solo aparece cuando la unidad está
// tocada, para no llenar la pantalla de interfaz.
//
// El tamaño se compensa con la distancia. Antes era una barra de 1,4 × 0,14
// unidades del mundo, y un huésped recién salido está a más de cuarenta de la
// cámara: la barra medía ahí unos ocho píxeles de ancho por uno de alto y no
// había forma de verla. La compensación tiene tope por arriba y por abajo, para
// que ni el fondo de la carretera se llene de barras enormes ni la de un
// Coloso a un palmo de la base tape media pantalla.
export function createHealthBar (width = 1, y = 2) {
  const group = new THREE.Group()

  // Marco oscuro por detrás: sobre la arena clara, una barra verde sin borde se
  // desvanecía; el rojo del final se confundía con las manchas del asfalto.
  // La coraza de resina (11/12) es la tira verde pálida ENCIMA de la barra, que
  // se gasta con las explosiones. Mientras la tenga, la barra se ve siempre,
  // aunque no le hayan tocado: así se sabe de lejos a quién hay que reventar.
  const u = {
    ratio: { value: 1 },
    costra: { value: 0 },
    relleno: { value: new THREE.Color(0x5fd97a) },
    fondo: { value: new THREE.Color(0x3a2c2c) },
    marco: { value: new THREE.Color(0x0d1117) },
    capa: { value: new THREE.Color(0xb8ffd0) }
  }
  const barra = new THREE.Mesh(GEO, new THREE.ShaderMaterial({
    uniforms: u, vertexShader: VERT, fragmentShader: FRAG,
    depthTest: false, depthWrite: false, transparent: true
  }))
  barra.renderOrder = 11
  group.add(barra)
  group.position.y = y
  group.visible = false

  // El golpe: al recibir daño la barra da un respingo y vuelve. Es lo que hace
  // que se vea que ha PASADO algo, y no solo que hay menos verde que antes.
  let golpe = 0
  let ratio = 1
  let costra = 0

  return {
    group,

    set (r) {
      const v = Math.max(0, Math.min(1, r))
      if (v < ratio - 0.0001) golpe = 1
      ratio = v
      group.visible = v < 0.999 || costra > 0
      u.ratio.value = v
      u.relleno.value.setHex(v > 0.55 ? 0x5fd97a : v > 0.25 ? 0xf0c445 : 0xe8523f)
    },

    coraza (r) {
      const v = Math.max(0, Math.min(1, r))
      if (v < costra - 0.0001) golpe = 1
      costra = v
      u.costra.value = v
      group.visible = ratio < 0.999 || v > 0
    },

    face (camera, dt = 0) {
      if (!group.visible) return

      // Mirar a cámara es una orientación de MUNDO, y `quaternion` es local. La
      // barra cuelga de la figura, y la de un huésped va girada 180° para mirar
      // a la base: al copiar ahí la rotación de la cámara, la barra acababa
      // apuntando justo al lado contrario. Un plano de una cara no se ve por
      // detrás, así que las barras de los huéspedes no se habían visto nunca.
      // Se descuenta la rotación del padre para que la de mundo salga exacta.
      // La matriz del padre se pone al día UNA vez y de ella salen giro, escala
      // y sitio (antes eran tres recorridos de la cadena de padres por barra).
      const padreObj = group.parent
      if (padreObj) {
        padreObj.updateWorldMatrix(true, false)
        padreObj.matrixWorld.decompose(_p, _q, _e)
        group.quaternion.copy(_q.invert()).multiply(camera.quaternion)
      } else {
        group.quaternion.copy(camera.quaternion)
        _e.set(1, 1, 1)
      }

      golpe = Math.max(0, golpe - dt * 4)
      const punch = 1 + golpe * golpe * 0.45

      // Escala igual a la distancia: en perspectiva el tamaño aparente va con
      // 1/d, así que multiplicar por d lo deja clavado en pantalla.
      _v.copy(group.position)
      if (padreObj) _v.applyMatrix4(padreObj.matrixWorld)
      const d = camera.position.distanceTo(_v)
      const k = Math.min(1.9, Math.max(0.55, d / REFERENCIA))

      // La barra cuelga de la figura, así que hereda su escala: la del Coloso
      // es 3,4 veces la de un Portador y la de los soldados respira con ellos.
      // Se descuenta para que el tamaño en pantalla sea el mismo para todos.
      const padre = _e.x || 1
      const s = width * k * punch / padre
      group.scale.set(s, s, 1)
    }
  }
}

const _v = new THREE.Vector3()
const _e = new THREE.Vector3()
const _q = new THREE.Quaternion()
const _p = new THREE.Vector3()
