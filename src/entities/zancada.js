// Cuánto avanza de verdad un ciclo de andar o de correr (01/01/2027).
//
// Isidro: «a veces es como si se los llevara el viento». Los ciclos de Meshy andan
// en el sitio, y para que el pie no patine hay que saber cuánto suelo cubre cada
// uno. Antes se calculaba con lo que separa los pies partido por medio ciclo, que
// vale andando pero no corriendo (ahí el pie pisa un tercio del ciclo y el cuerpo
// vuela el resto): la carrera de la tropa iba una vez y media más deprisa que el
// suelo, y los alienz, con el ritmo puesto a ojo, a la mitad.
//
// Aquí se mide como es: la velocidad a la que se va hacia atrás el pie MIENTRAS
// PISA (la punta cerca de su punto más bajo), por lo que dura el ciclo.
import * as THREE from 'three'

const _v = new THREE.Vector3()
const _giro = new THREE.Quaternion()

// `pies`: los huesos de la punta (o del tobillo) de cada pierna. `poner(u)`: deja la
// pose en la fracción `u` del ciclo con las matrices al día. `marcha`: hacia dónde
// anda la figura, en el mundo. Devuelve metros del mundo por ciclo (0 si no se ve).
export function avancePorCiclo (pies, poner, marcha, N = 40) {
  const pos = []
  for (let i = 0; i < N; i++) {
    poner(i / N)
    pos.push(pies.map(b => { b.getWorldPosition(_v); return [_v.y, _v.dot(marcha)] }))
  }
  let suma = 0
  let cuantos = 0
  for (let j = 0; j < pies.length; j++) {
    const ys = pos.map(p => p[j][0])
    const bajo = Math.min(...ys)
    const pisa = bajo + (Math.max(...ys) - bajo) * 0.18
    const atras = []
    for (let i = 0; i < N; i++) {
      const a = pos[i][j]; const b = pos[(i + 1) % N][j]
      if (a[0] < pisa && b[0] < pisa) atras.push((a[1] - b[1]) * N)
    }
    if (!atras.length) continue
    atras.sort((x, y) => x - y)
    suma += atras[atras.length >> 1]
    cuantos++
  }
  return cuantos ? suma / cuantos : 0
}

// Abre o cierra lo que gira un hueso respecto a su reposo: una zancada más larga.
export function amplificar (hueso, reposo, k) {
  _giro.copy(reposo).invert().multiply(hueso.quaternion)
  if (_giro.w < 0) _giro.set(-_giro.x, -_giro.y, -_giro.z, -_giro.w)
  const s = Math.sqrt(1 - Math.min(1, _giro.w * _giro.w))
  if (s < 1e-4) return
  const ang = 2 * Math.acos(Math.min(1, _giro.w)) * k
  _v.set(_giro.x / s, _giro.y / s, _giro.z / s)
  hueso.quaternion.copy(reposo).multiply(_giro.setFromAxisAngle(_v, ang))
}
