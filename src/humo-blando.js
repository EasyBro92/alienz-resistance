// Una bocanada de humo de bordes blandos. Eran bolas de seis lados semitransparentes y
// se les veía el canto: el humo parecía un puñado de octógonos. La forma sigue siendo una
// esfera, pero se desvanece hacia el borde según la mire la cámara, sin textura ni girarla.
import * as THREE from 'three'

export function humoBlando (color, opacity) {
  const m = new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false })
  m.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vHaciaFuera;\nvarying vec3 vDesdeOjo;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvHaciaFuera = normalMatrix * normal;\nvDesdeOjo = mvPosition.xyz;')
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vHaciaFuera;\nvarying vec3 vDesdeOjo;')
      .replace('#include <opaque_fragment>', `
        float deFrente = max(0.0, dot(normalize(vHaciaFuera), -normalize(vDesdeOjo)));
        diffuseColor.a *= deFrente * deFrente * 1.3;
        #include <opaque_fragment>`)
  }
  m.customProgramCacheKey = () => 'humo-blando'
  return m
}
