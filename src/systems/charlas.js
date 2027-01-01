// Las charlas: lo que se dicen los soldados, en voz alta (23/12/2026).
//
// Isidro: «cuando salga la rata, que algún personaje lo mencione; haz que tengan
// algo de personalidad». Qué dice cada uno está en `src/personalidad.js`; aquí se
// decide CUÁNDO y quién, y se pinta. Reglas para que no estorbe:
//   · como mucho UNA charla por partida, y en más de la mitad, ninguna (01/01/2027:
//     salían cada veinte segundos y cansaban); cada pique se guarda y no vuelve
//     hasta que han salido casi todos los demás;
//   · las charlas a solas y los piques solo salen en calma: nadie cuenta un
//     chiste con un alien a cinco metros;
//   · no recoge toques: por debajo se sigue pudiendo cobrar y arrastrar.
// Desde el 28/12 solo se OYEN: Isidro no quiere «diálogos de texto». El bocadillo
// encima del que habla sigue existiendo, apagado, y se enciende en Ajustes («Texto de
// los diálogos»). Apagado, lo que no puede sonar (sin sonido, sin grabar) no se dice.
import * as THREE from 'three'
import { DIALOGOS, HABLAN, fraseDe, saludaA, saludoDe, remata } from '../personalidad.js'
import { escoger, esDeDinero } from './memoria-voces.js'

// Clave nueva a propósito: la de antes encendía y apagaba las charlas enteras, y un
// «sí» guardado entonces dejaría el texto puesto.
const CLAVE = 'alienz-charlas-texto-v1'
export function charlasGuardado () { try { return localStorage.getItem(CLAVE) === 'si' } catch { return false } }
export function guardarCharlas (si) { try { localStorage.setItem(CLAVE, si ? 'si' : 'no') } catch { /* modo privado */ } }

const CERCA = 13                // con un alien a menos de esto de la tropa, no hay charla
const punto = new THREE.Vector3()

export function crearCharlas ({ camara, soldados, alienz, voces }) {
  const el = document.createElement('div')
  el.className = 'bocadillo'
  el.setAttribute('aria-hidden', 'true')
  el.innerHTML = '<b></b><span></span>'
  document.getElementById('app').appendChild(el)
  const [nombre, texto] = el.children

  let ahora = null               // { s, resto }
  let cola = []                  // lo que falta por decir: { s, frase, espera, mira }
  let calma = Infinity           // segundos hasta la charla de esta partida, si la hay
  let reloj = 0
  const ultimo = {}              // momento → cuándo

  const vivo = s => s && !s.dead && soldados().includes(s)
  const puede = s => vivo(s) && !s.spec.fija && HABLAN.includes(s.key)
  const azar = l => l[Math.floor(Math.random() * l.length)]

  // `voz`: que además lo diga en alto (las charlas; lo del combate llega aquí solo
  // cuando no hay voz que ponerle).
  function decir (s, frase, mira = null, voz = false) {
    if (!frase || !vivo(s)) return false
    const escrito = charlasGuardado()
    if (!escrito && (!voz || voces.mudo(s.key))) return false
    nombre.textContent = s.spec.name.replace('Capitán ', '')
    nombre.style.color = `color-mix(in srgb, #${s.spec.color.toString(16).padStart(6, '0')} 62%, #101418)`
    texto.textContent = frase
    const dura = 1.5 + frase.length * 0.048
    ahora = { s, resto: dura, ancho: el.offsetWidth, alto: el.offsetHeight }
    if (escrito) {
      s.hablar?.(dura, mira)
      colocar()
      el.classList.add('show')
    }
    if (voz) {
      const esta = ahora
      voces.frase(s.key, frase, { x: s.mesh.position.x / 7 }).then(seg => {
        if (ahora !== esta) return
        if (escrito) {
          // El que contesta espera a que este acabe de hablar.
          if (seg) esta.resto = Math.max(esta.resto, seg + 0.35)
        } else if (seg) {
          // Sin texto, el gesto empieza cuando empieza la voz y dura lo que ella.
          s.hablar?.(seg, mira)
          esta.resto = seg + 0.35
        } else quitar()              // no ha podido sonar: que no se quede hablando mudo
      })
    }
    return true
  }
  function quitar () {
    ahora = null
    el.classList.remove('show')
  }
  function colocar () {
    const p = ahora.s.mesh.position
    punto.set(p.x, p.y + 2.05, p.z).project(camara)
    const W = innerWidth; const H = innerHeight
    const x = (punto.x + 1) / 2 * W; const y = (1 - punto.y) / 2 * H
    const izq = Math.max(6, Math.min(W - ahora.ancho - 6, x - ahora.ancho / 2))
    el.style.transform = `translate(${izq.toFixed(1)}px, ${Math.max(150, y - ahora.alto - 7).toFixed(1)}px)`
    el.style.setProperty('--pico', `${Math.max(12, Math.min(ahora.ancho - 12, x - izq)).toFixed(1)}px`)
  }

  const peligro = () => alienz().some(z => !z.dead && z.mesh && z.mesh.position.z > -CERCA)

  // Un pique entre dos que estén en el campo, o uno que habla solo.
  function charlar () {
    const hay = soldados().filter(puede)
    if (!hay.length) return
    if (hay.length > 1 && Math.random() < 0.7) {
      // Los que se pueden dar con quien hay. La memoria va por pique, no por orden.
      const caben = DIALOGOS.filter(d => d.every(([k]) => hay.some(s => s.key === k)))
      if (caben.length) {
        const d = caben[escoger('pique:' + caben.map(c => DIALOGOS.indexOf(c)).join(','), caben.length, i => caben[i].some(([, f]) => esDeDinero(f)))]
        const quien = {}
        for (const [k] of d) quien[k] ??= azar(hay.filter(s => s.key === k))
        cola = d.map(([k, frase], n) => {
          const otro = Object.values(quien).find(s => s !== quien[k])
          return { s: quien[k], frase, espera: n ? 0.35 : 0, mira: otro?.mesh.position }
        })
        return
      }
    }
    const s = azar(hay)
    cola = [{ s, frase: fraseDe(s.key, 'solo'), espera: 0 }]
  }

  return {
    // La rata se ha parado a mirarlos: la ve el que tiene más cerca, se vuelve
    // hacia ella y lo dice; al poco, otro añade lo suyo.
    rata (donde) {
      const hay = soldados().filter(puede)
        .sort((a, b) => Math.hypot(a.mesh.position.x - donde.x, a.mesh.position.z - donde.z) - Math.hypot(b.mesh.position.x - donde.x, b.mesh.position.z - donde.z))
      if (!hay.length) return
      quitar()
      cola = [{ s: hay[0], frase: fraseDe(hay[0].key, 'rataVe'), espera: 0.25, mira: donde }]
      const otro = hay.find(s => s.key !== hay[0].key)
      if (otro) cola.push({ s: otro, frase: fraseDe(otro.key, 'rataSigue'), espera: 0.4, mira: donde })
      calma = Infinity             // con esto, por esta partida ya han hablado bastante
    },
    // El animal del país se ha parado: le habla el más cercano de los que tienen algo que
    // decirle, el animal contesta (fauna.js) y otro remata. Si nadie tiene nada que
    // decirle, lo miran y él hace lo suyo igual.
    fauna (v) {
      const lejos = s => Math.hypot(s.mesh.position.x - v.x, s.mesh.position.z - v.z)
      const hay = soldados().filter(puede).sort((a, b) => lejos(a) - lejos(b))
      const donde = { x: v.x, z: v.z, ...(v.y ? { y: v.y } : {}) }
      const s = hay.find(t => saludaA(t.key, v.que)) ?? hay[0]
      if (!s) { v.contesta(); return }
      quitar()
      v.mira(s.mesh.position)
      for (const t of hay) if (t !== s) t.hablar?.(0.01, donde)
      const frase = saludoDe(s.key, v.que)
      cola = [...(frase ? [{ s, frase, espera: 0.7, mira: donde }] : []), { hace: () => v.contesta(s), espera: frase ? 0.15 : 1.4 }]
      const otro = azar(hay.filter(t => t.key !== s.key && remata(t.key)))
      if (frase && otro) cola.push({ s: otro, frase: fraseDe(otro.key, 'faunaRemate'), espera: 3.4, mira: donde })
      calma = Infinity
    },
    // Lo del combate (sale, baja, herido, mejora), para quien no tiene voz grabada.
    momento (s, momento, { prob = 1, hueco = 0 } = {}) {
      if (!puede(s) || ahora || Math.random() > prob || reloj - (ultimo[momento] ?? -99) < hueco) return false
      if (!decir(s, fraseDe(s.key, momento))) return false
      ultimo[momento] = reloj
      return true
    },
    // Uno grande se acerca y quien lo tiene delante lo comenta.
    grande (z) {
      if (ahora || cola.length || voces.estado().hablando || voces.descansan() || Math.random() > 0.35) return
      const hay = soldados().filter(puede)
      const s = hay.sort((a, b) => Math.abs(a.mesh.position.x - z.mesh.position.x) - Math.abs(b.mesh.position.x - z.mesh.position.x))[0]
      if (s && decir(s, fraseDe(s.key, 'grande'), null, true)) ultimo.grande = reloj
    },
    // `dt` en segundos de reloj, no de partida: a doble velocidad se lee igual.
    update (dt) {
      reloj += dt
      if (ahora) {
        ahora.resto -= dt
        if (ahora.resto <= 0 || !vivo(ahora.s)) quitar(); else colocar()
        return
      }
      if (cola.length) {
        cola[0].espera -= dt
        if (cola[0].espera <= 0) {
          // Si alguien habla por la radio, espera a que acabe: Isidro lo quiere
          // OÍDO, no solo escrito (25/12). A los seis segundos ya no viene a cuento.
          if (cola[0].hace) { cola.shift().hace(); return }
          if (!voces.mudo(cola[0].s.key) && voces.estado().hablando) {
            if (cola[0].espera < -6) cola = []
            return
          }
          const t = cola.shift()
          // Si el que iba a contestar ya no está, se acaba la conversación.
          if (!decir(t.s, t.frase, t.mira, true)) cola = []
        }
        return
      }
      const gordo = alienz().find(z => !z.dead && (z.spec.scale ?? 1) >= 1.5 && z.mesh.position.z > -20 && !z.comentado)
      if (gordo) { gordo.comentado = true; if (!voces.estado().hablando) this.grande(gordo); return }
      calma -= dt
      if (calma > 0) return
      if (peligro() || voces.estado().hablando || voces.descansan()) { calma = 4; return }
      calma = Infinity
      charlar()
    },
    // Empieza otra partida: en dos de cada cinco habrá una charla, y no al principio.
    limpiar () { quitar(); cola = []; calma = Math.random() < 0.4 ? 50 + Math.random() * 90 : Infinity },
    // Para las pruebas.
    charlar,
    estado: () => ({ dice: ahora ? { quien: ahora.s.key, frase: texto.textContent } : null, cola: cola.length, calma: +calma.toFixed(1) })
  }
}
