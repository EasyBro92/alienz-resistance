// La guía de la primera partida (Isidro, 03/10, de una tanda de mejoras: «guía
// primera partida»). Cuatro avisos cortos que salen cuando hacen falta, no
// todos de golpe: se enseña el primero pendiente cuya situación ya se da, y se
// quita en cuanto el jugador lo hace (o lo cierra con la ×). Lo hecho se guarda
// en `alienz-guia-v1`, así que cada aviso sale una vez en la vida.
//
// main.js le da una función `estado()` con lo que hace falta mirar y avisa con
// `hecho(clave)` cuando el jugador hace la cosa; `mirar()` va en cada fotograma.

const CLAVE = 'alienz-guia-v1'

// Los iconos de cada aviso (trazo, como los de los botones del marcador).
const ICONOS = {
  carta: '<rect x="5" y="3" width="14" height="18" rx="2.5"/><path d="M12 9v6M9 12h6"/>',
  monedas: '<circle cx="12" cy="12" r="8"/><path d="M12 8v8M9.5 10.2c0-1 1-1.7 2.5-1.7s2.5.7 2.5 1.6c0 2.3-5 1.3-5 3.7 0 .9 1 1.7 2.5 1.7s2.5-.7 2.5-1.7"/>',
  mover: '<path d="M12 3v18M3 12h18M12 3l-3 3M12 3l3 3M12 21l-3-3M12 21l3-3M3 12l3-3M3 12l3 3M21 12l-3-3M21 12l-3 3"/>',
  apoyo: '<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/>',
  coraza: '<path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/><path d="M9 12l2 2 4-4"/>'
}

const PASOS = [
  { clave: 'carta', texto: 'Toca una carta de abajo: el soldado se coloca solo en su sitio.',
    cuando: e => e.soldados === 0 },
  { clave: 'monedas', texto: 'Toca las monedas del suelo para cobrarlas: con ellas pones más tropa.',
    cuando: e => e.monedas > 0 && !e.recolector },
  { clave: 'mover', texto: 'Para mover a un soldado, arrástralo con el dedo, o tócalo y luego toca dónde ir.',
    cuando: (e, hecho) => hecho.has('carta') && e.soldados >= 2 },
  { clave: 'apoyo', texto: 'Las cartas de apoyo (avión, napalm…) se eligen y luego se toca dónde caen.',
    cuando: e => e.apoyoListo },
  // Desde Rusia (11/12): los grandes con coraza de resina. Se da por aprendido
  // al romper la primera.
  { clave: 'coraza', texto: 'Los de coraza verde aguantan las balas: rómpela con apoyo, Mortero, Misilera o fuego.',
    cuando: e => e.coraza }
]

export function crearGuia (estado) {
  let hecho
  try { hecho = new Set(JSON.parse(localStorage.getItem(CLAVE) || '[]')) } catch { hecho = new Set() }
  const guardar = () => { try { localStorage.setItem(CLAVE, JSON.stringify([...hecho])) } catch { /* modo privado */ } }

  const el = document.createElement('div')
  el.className = 'guia'
  el.innerHTML = '<span class="guia-icono" aria-hidden="true"></span><span class="guia-texto"></span><button class="guia-cerrar" aria-label="Cerrar el aviso">×</button>'
  document.getElementById('app').appendChild(el)
  const texto = el.querySelector('.guia-texto')
  const icono = el.querySelector('.guia-icono')
  let visto = null          // el paso que se está enseñando
  let desde = 0             // cuándo empezó la partida: no se avisa nada nada más entrar

  // Se quita tocando cualquier parte de la tira, no solo la ×.
  el.addEventListener('click', e => {
    e.stopPropagation()
    if (visto) api.hecho(visto)
  })

  function enseñar (paso) {
    visto = paso?.clave ?? null
    if (paso) {
      texto.textContent = paso.texto
      icono.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICONOS[paso.clave] ?? ''}</svg>`
      el.dataset.paso = paso.clave
      // Justo encima de la fila de cartas, que no mide lo mismo en todos los
      // móviles (ni con la barra de abajo del iPhone).
      const fila = document.querySelector('.armory-rail')?.getBoundingClientRect()
      if (fila?.height) el.style.bottom = `${Math.round(innerHeight - fila.top + 10)}px`
    }
    el.classList.toggle('show', !!paso)
  }

  const api = {
    hecho (clave) {
      if (hecho.has(clave)) return
      hecho.add(clave)
      guardar()
      if (visto === clave) enseñar(null)
    },
    mirar () {
      if (hecho.size >= PASOS.length) { if (visto) enseñar(null); return }
      const e = estado()
      if (!e.jugando) { desde = 0; if (visto) enseñar(null); return }
      const ahora = performance.now()
      if (!desde) desde = ahora
      if (ahora - desde < 1500) return
      const paso = PASOS.find(p => !hecho.has(p.clave) && p.cuando(e, hecho))
      if ((paso?.clave ?? null) !== visto) enseñar(paso)
    }
  }
  return api
}
