import * as THREE from 'three'
import { brilla } from './resplandor.js'
import { humoBlando } from '../humo-blando.js'

// Efectos puramente visuales: trazadoras, salpicaduras y números flotantes.
// Nada de esto afecta a la lógica; el daño ya se aplicó al disparar.
export function createEffects (scene, camera) {
  const tracers = []
  const bursts = []
  const texts = []

  // Cuántas partículas de las pedidas se dibujan de verdad. El ajuste de
  // calidad lo baja en los niveles flojos: una explosión de treinta y cuatro
  // chispas y una de quince se leen igual, y la diferencia se nota justo cuando
  // más cosas se mueven a la vez.
  let densidad = 1

  const tracerGeo = new THREE.CylinderGeometry(0.035, 0.035, 1, 5)
  const tracerMat = new THREE.MeshBasicMaterial({ color: 0xfff0a8 })
  const burstGeo = new THREE.SphereGeometry(0.3, 8, 6)

  function tracer (from, to) {
    const mesh = brilla(new THREE.Mesh(tracerGeo, tracerMat))
    const dir = new THREE.Vector3().subVectors(to, from)
    const len = dir.length()
    mesh.scale.y = len
    mesh.position.copy(from).addScaledVector(dir, 0.5)
    mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize())
    scene.add(mesh)
    tracers.push({ mesh, life: 0.06 })
  }

  function burst (position, color = 0x8fbf4a, count = 6, power = 1) {
    // Nunca menos de dos: una explosión de una sola chispa no se lee como
    // una explosión, se lee como un fallo de dibujado.
    count = Math.max(2, Math.round(count * densidad))
    const mat = new THREE.MeshBasicMaterial({ color, transparent: true })
    for (let i = 0; i < count; i++) {
      const m = new THREE.Mesh(burstGeo, mat)
      m.position.copy(position)
      m.position.y += 0.9
      scene.add(m)
      bursts.push({
        mesh: m,
        life: 0.45,
        v: new THREE.Vector3((Math.random() - 0.5) * 6, Math.random() * 5 + 1, (Math.random() - 0.5) * 6).multiplyScalar(power)
      })
    }
  }

  function floatText (position, label, color = '#ffd24a', size = 64) {
    const canvas = document.createElement('canvas')
    canvas.width = 256; canvas.height = 128
    const ctx = canvas.getContext('2d')
    ctx.font = `900 ${size}px system-ui, sans-serif`
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.lineWidth = 10
    ctx.strokeStyle = '#1a1208'
    ctx.strokeText(label, 128, 64)
    ctx.fillStyle = color
    ctx.fillText(label, 128, 64)
    const sprite = new THREE.Sprite(new THREE.SpriteMaterial({
      map: new THREE.CanvasTexture(canvas), transparent: true, depthTest: false
    }))
    sprite.scale.set(3, 1.5, 1)
    sprite.position.copy(position)
    sprite.position.y += 1.6
    sprite.renderOrder = 20
    scene.add(sprite)
    texts.push({ sprite, life: 1.0 })
  }

  // --- casquillos, humo y proyectiles con vuelo propio ------------------------
  // Un disparo sin cáscara saltando ni humo se lee como un destello y ya. Estos
  // detalles son los que hacen que parezca que el arma funciona.
  const debris = []
  const shellGeo = new THREE.CylinderGeometry(0.035, 0.035, 0.09, 6)
  const shellMat = new THREE.MeshStandardMaterial({ color: 0xd9a441, roughness: 0.25, metalness: 0.9 })
  const smokeGeo = new THREE.SphereGeometry(0.12, 6, 5)
  const bocanada = new THREE.SphereGeometry(0.16, 10, 7)
  const arrowShaft = new THREE.CylinderGeometry(0.02, 0.02, 0.7, 5)
  const arrowMat = new THREE.MeshStandardMaterial({ color: 0x6a4a2c, roughness: 0.8 })

  function shell (position) {
    const m = new THREE.Mesh(shellGeo, shellMat)
    m.position.copy(position)
    m.castShadow = true
    scene.add(m)
    debris.push({
      mesh: m, life: 1.5, bounce: true,
      v: new THREE.Vector3(1.4 + Math.random(), 2.2 + Math.random(), 0.5 + Math.random() * 0.6),
      spin: new THREE.Vector3(Math.random() * 14, Math.random() * 10, Math.random() * 14)
    })
  }

  function smoke (position, count = 3, color = 0xbfbfbf) {
    const mat = humoBlando(color, 0.6)
    for (let i = 0; i < count; i++) {
      const m = new THREE.Mesh(bocanada, mat)
      m.position.copy(position)
      scene.add(m)
      debris.push({
        // `propio`: su material es de esta bocanada y se suelta al acabar.
        mesh: m, life: 0.5 + Math.random() * 0.3, grow: 3.5, fade: true, propio: true,
        v: new THREE.Vector3((Math.random() - 0.5) * 0.8, 0.7 + Math.random() * 0.6, -1.2 - Math.random())
      })
    }
  }

  // El escupitajo del Sembrador: una bola que sube y cae en arco y revienta al
  // llegar. `dura` es lo que tarda: quien la lanza la suelta ANTES de que caiga
  // el daño, para que las dos cosas lleguen a la vez.
  const baba = new THREE.SphereGeometry(0.14, 8, 6)
  const babas = new Map()
  function escupir (from, to, dura = 0.3, color = 0xb86fe0) {
    if (!babas.has(color)) babas.set(color, new THREE.MeshBasicMaterial({ color }))
    const m = new THREE.Mesh(baba, babas.get(color))
    m.position.copy(from)
    scene.add(m)
    debris.push({
      mesh: m, life: dura,
      arc: { from: from.clone(), to: to.clone(), t: 0, total: dura, height: 0.5 + from.distanceTo(to) * 0.12 },
      onDone: p => burst(p, color, 7, 0.9)
    })
  }

  // La flecha vuela de verdad: se ve salir y llegar, que es la gracia del arquero.
  function arrow (from, to) {
    const m = new THREE.Mesh(arrowShaft, arrowMat)
    const dir = new THREE.Vector3().subVectors(to, from)
    const dist = dir.length()
    m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.clone().normalize())
    m.position.copy(from)
    m.castShadow = true
    scene.add(m)
    debris.push({ mesh: m, life: Math.min(0.55, dist / 42), fly: dir.multiplyScalar(1 / Math.max(0.05, Math.min(0.55, dist / 42))) })
  }

  // El chorro del lanzallamas. Con el fuego de verdad (`api.fuego`, que pone
  // main.js) es una lámina animada tendida a lo largo del disparo; sin él
  // —la Guerra civil— quedan las bolas naranjas de antes.
  function flame (from, dirZ = -1, reach = 7, id = 0) {
    if (api.fuego) {
      api.fuego.chorro(id, from, dirZ, reach)
      if (Math.random() < 0.3) smoke(from.clone().setZ(from.z + dirZ * reach * 0.85), 1, 0x2e2a26)
      return
    }
    const mat = new THREE.MeshBasicMaterial({ color: 0xff8c1a, transparent: true, opacity: 0.85, depthWrite: false })
    for (let i = 0; i < 7; i++) {
      const m = brilla(new THREE.Mesh(smokeGeo, mat))
      m.position.copy(from)
      scene.add(m)
      debris.push({
        mesh: m, life: 0.22 + Math.random() * 0.16, grow: 9, fade: true,
        v: new THREE.Vector3((Math.random() - 0.5) * 3.4, (Math.random() - 0.4) * 1.6, dirZ * reach * (0.7 + Math.random() * 0.6))
      })
    }
    smoke(from, 1, 0x5a5148)
  }

  // Granada de mortero: sube, cae y revienta donde toca.
  function mortar (from, to, onImpact) {
    const m = new THREE.Mesh(smokeGeo, new THREE.MeshStandardMaterial({ color: 0x3a3f45, roughness: 0.5, metalness: 0.4 }))
    m.position.copy(from)
    m.castShadow = true
    scene.add(m)
    const flight = 0.85
    debris.push({
      mesh: m, life: flight, arc: { from: from.clone(), to: to.clone(), t: 0, total: flight, height: 5.5 }, onDone: onImpact
    })
  }

  // El misil de la Misilera. Va recto y rápido, no en arco como el mortero, y
  // deja estela de humo: es lo que hace que se lea como un misil y no como una
  // piedra. Rasante, a la altura del pecho del alien.
  // Pieza y material compartidos: antes se hacían nuevos en cada disparo y no se
  // soltaban nunca (auditoría 17/12).
  const misilGeo = new THREE.CylinderGeometry(0.055, 0.085, 0.42, 6)
  const misilMat = new THREE.MeshStandardMaterial({ color: 0xd8d2cc, roughness: 0.5, metalness: 0.3 })
  function misil (from, to, onImpact) {
    const m = new THREE.Mesh(misilGeo, misilMat)
    m.position.copy(from)
    // Tumbado a lo largo de su camino.
    m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), to.clone().sub(from).normalize())
    m.castShadow = true
    scene.add(m)
    const vuelo = Math.max(0.16, from.distanceTo(to) / 46)
    debris.push({
      mesh: m, life: vuelo,
      arc: { from: from.clone(), to: to.clone(), t: 0, total: vuelo, height: 0.35 },
      humea: 0,
      onDone: onImpact
    })
  }

  function update (dt) {
    for (let i = debris.length - 1; i >= 0; i--) {
      const d = debris[i]
      d.life -= dt
      if (d.arc) {
        d.arc.t += dt
        const k = Math.min(1, d.arc.t / d.arc.total)
        d.mesh.position.lerpVectors(d.arc.from, d.arc.to, k)
        d.mesh.position.y += Math.sin(k * Math.PI) * d.arc.height
        // Va soltando humo por detrás: sin estela, un misil rápido es un
        // destello que no se ve.
        if (d.humea != null) {
          d.humea -= dt
          if (d.humea <= 0) { d.humea = 0.03; smoke(d.mesh.position, 1, 0xbfbfbf) }
        }
      } else if (d.fly) {
        d.mesh.position.addScaledVector(d.fly, dt)
      } else if (d.v) {
        if (!d.grow) d.v.y -= 11 * dt
        d.mesh.position.addScaledVector(d.v, dt)
        if (d.bounce && d.mesh.position.y < 0.05) { d.mesh.position.y = 0.05; d.v.y = Math.abs(d.v.y) * 0.35; d.v.multiplyScalar(0.6) }
        if (d.spin) d.mesh.rotation.set(d.mesh.rotation.x + d.spin.x * dt, d.mesh.rotation.y + d.spin.y * dt, d.mesh.rotation.z + d.spin.z * dt)
      }
      if (d.grow) d.mesh.scale.setScalar(1 + (1 - Math.max(0, d.life)) * d.grow)
      if (d.fade) d.mesh.material.opacity = Math.max(0, d.life * 1.6)
      if (d.life <= 0) {
        if (d.onDone) d.onDone(d.mesh.position.clone())
        scene.remove(d.mesh)
        if (d.propio) d.mesh.material.dispose()
        debris.splice(i, 1)
      }
    }
    for (let i = tracers.length - 1; i >= 0; i--) {
      const t = tracers[i]
      t.life -= dt
      if (t.life <= 0) { scene.remove(t.mesh); tracers.splice(i, 1) }
    }
    for (let i = bursts.length - 1; i >= 0; i--) {
      const b = bursts[i]
      b.life -= dt
      b.v.y -= 14 * dt
      b.mesh.position.addScaledVector(b.v, dt)
      b.mesh.scale.setScalar(Math.max(0.05, b.life * 2))
      // El material es de la explosión entera; soltarlo dos veces no hace nada.
      if (b.life <= 0) { scene.remove(b.mesh); b.mesh.material.dispose(); bursts.splice(i, 1) }
    }
    for (let i = texts.length - 1; i >= 0; i--) {
      const t = texts[i]
      t.life -= dt
      t.sprite.position.y += dt * 1.6
      t.sprite.material.opacity = Math.min(1, t.life * 1.8)
      // Cada número lleva su lienzo y su textura: sin soltarlos, la memoria
      // gráfica subía con cada golpe de la partida.
      if (t.life <= 0) {
        scene.remove(t.sprite)
        t.sprite.material.map.dispose()
        t.sprite.material.dispose()
        texts.splice(i, 1)
      }
    }
  }

  const api = {
    fuego: null,
    tracer, burst, floatText, shell, smoke, arrow, escupir, flame, mortar, misil, update,
    setDensidad (v) { densidad = v }
  }
  return api
}
