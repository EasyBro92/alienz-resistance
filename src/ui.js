import { SOLDIERS, DEFENSES, STRIKES, UPGRADES } from './config.js'
import { upgradeCost, NIVEL_MAXIMO } from './entities/soldier.js'
import { cartasAbiertas } from './systems/progreso.js'

// Matrícula de cada ficha. Es decorado de ficción — parte de leerse como el
// inventario de un puesto de contención y no como una lista de la compra.
const SERIAL = {
  archer: 'A-01', rifle: 'R-02', shotgun: 'S-03', sniper: 'T-04',
  flamer: 'F-05', gunner: 'M-06', misil: 'K-07', mortar: 'X-08',
  // Las de la caja alienígena: E de «exclusivas».
  jill: 'E-01', claire: 'E-02', ada: 'E-03', rebecca: 'E-04', sheva: 'E-05', sherry: 'E-06', ballestera: 'E-07',
  sandbags: 'B-01', spikes: 'B-02', mines: 'B-03', erizos: 'B-04', torreta: 'B-05',
  grenade: 'G-01', airstrike: 'G-02', napalm: 'G-03', artilleria: 'G-04', dron: 'G-05',
  misilGuiado: 'G-06', campoMinas: 'G-07', botiquin: 'M-01', collector: 'C-00'
}

// La chapa manda un nombre corto porque el largo no entra en 76 px y se cortaba
// con puntos suspensivos: AMETRALLAD… y SACOS TERR… hay que descifrarlos. El
// nombre completo sigue vivo en la franja de estado y en la etiqueta hablada.
const CORTO = {
  flamer: 'Fuego', gunner: 'Metralla', misil: 'Misiles', sandbags: 'Sacos', airstrike: 'Aéreo',
  mines: 'Carga', erizos: 'Erizos', torreta: 'Torreta',
  artilleria: 'Obuses', dron: 'Dron', misilGuiado: 'Misil', campoMinas: 'Minas', botiquin: 'Botiquín'
}

// Los apoyos no tienen figura en el tablero, así que toman el color de su propio
// efecto: el naranja de la explosión, el azul del cristal de la óptica y el oro
// exacto de la moneda.
export const TINTE_APOYO = {
  grenade: 0xffb03a, airstrike: 0x7fd8ff, collector: 0xffcf45, napalm: 0xff6a2a,
  artilleria: 0xc9a66b, dron: 0xb6e35a, misilGuiado: 0xff5a4d, campoMinas: 0xd1a526, botiquin: 0x7dffae
}

const GRUPO = { soldier: 'Tropa', defense: 'Barreras', strike: 'Apoyo', upgrade: 'Mejoras' }
const PISTA = {
  soldier: 'toca un carril',
  defense: 'toca un carril',
  strike: 'toca dónde debe caer',
  upgrade: 'toca otra vez para confirmar'
}

const hex = n => '#' + n.toString(16).padStart(6, '0')
const rgba = (n, a) => `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`

// Catálogo de la armería: todo lo comprable en un único sitio, para que añadir
// cosas nuevas sea una línea aquí y nada más.
//
// Solo entra lo que el jugador tenga abierto. Lo cerrado no se pinta en gris:
// se queda fuera del carril. Una fila de cartas apagadas que no puedes usar
// ocupa el sitio de las que sí, y en una barra de móvil el sitio es todo.
export function buildCatalog (abiertas = cartasAbiertas()) {
  const items = []
  const meter = (obj, type) => {
    for (const [key, spec] of Object.entries(obj)) {
      if (!abiertas.has(key)) continue
      items.push({ key, type, spec, cost: spec.cost })
    }
  }
  meter(SOLDIERS, 'soldier')
  meter(DEFENSES, 'defense')
  meter(STRIKES, 'strike')
  meter(UPGRADES, 'upgrade')
  return items
}

// Lo que devuelve retirar a un soldado: la mitad de lo invertido (compra y mejoras).
export const devolucion = s => Math.floor((s.invertido ?? s.spec.cost ?? 0) * 0.5)

export function createUI ({ onSelect, onUpgrade, onRetirar, onDeselect, onArrastreCarta }) {
  const el = {
    coins: document.getElementById('coins'),
    coinValue: document.getElementById('coin-value'),
    waveLabel: document.getElementById('wave-label'),
    baseFill: document.getElementById('base-fill'),
    banner: document.getElementById('banner'),
    rotulo: document.getElementById('rotulo'),
    armory: document.getElementById('armory'),
    armed: document.getElementById('armed'),
    armedName: document.getElementById('armed-name'),
    armedHint: document.getElementById('armed-hint'),
    armedBlurb: document.getElementById('armed-blurb'),
    inspector: document.getElementById('inspector'),
    inspectorTitle: document.getElementById('inspector-title'),
    actUpgrade: document.getElementById('act-upgrade'),
    actMove: document.getElementById('act-move'),
    actClose: document.getElementById('act-close'),
    overlay: document.getElementById('overlay'),
    mute: document.getElementById('mute')
  }

  // --- arrastrar desde la tienda ----------------------------------------------
  // Tocar la carta coloca sola donde más falta hace, y para el noventa por
  // ciento de las compras eso es lo que quieres. Pero cuando SÍ sabes dónde lo
  // quieres, tener que colocarlo y arrastrarlo después son dos gestos para una
  // intención. Ahora la carta se puede llevar directamente a su casilla.
  //
  // Es el mismo umbral que separa un toque de un arrastre sobre un soldado ya
  // puesto: por debajo, el temblor de un pulgar convertiría en arrastre cada
  // compra y no se podría comprar tocando.
  const UMBRAL_CARTA = 12
  let gesto = null
  // El `pointerup` que termina un arrastre va seguido de un `click` sobre la
  // carta. Sin esta marca, soltar en una casilla colocaba uno ahí Y otro donde
  // la colocación automática quisiera.
  let veniaDeArrastre = false

  const fantasma = document.createElement('div')
  fantasma.className = 'fantasma'
  fantasma.hidden = true
  document.body.appendChild(fantasma)

  function moverFantasma (e) {
    // Con `left`/`top` y no con `transform`: el transform lo usa el CSS para
    // subir la etiqueta por encima del dedo, y escribirlo aquí lo borraría.
    fantasma.style.left = e.clientX + 'px'
    fantasma.style.top = e.clientY + 'px'
  }

  window.addEventListener('pointermove', e => {
    if (!gesto) return
    if (!gesto.activo) {
      if (Math.hypot(e.clientX - gesto.x0, e.clientY - gesto.y0) < UMBRAL_CARTA) return
      gesto.activo = true
      selected = null
      refreshSelection()
      fantasma.textContent = CORTO[gesto.item.key] ?? gesto.item.spec.name
      fantasma.style.setProperty('--u-tint', hex(gesto.item.spec.color ?? TINTE_APOYO[gesto.item.key] ?? 0x8fbf5a))
      fantasma.hidden = false
      onArrastreCarta?.(gesto.item, 'inicio', e)
    }
    moverFantasma(e)
    onArrastreCarta?.(gesto.item, 'mueve', e)
  })

  function acabarGesto (e, cancelado) {
    if (!gesto) return
    const g = gesto
    gesto = null
    fantasma.hidden = true
    if (!g.activo) return             // fue un toque: lo resuelve el `click`
    veniaDeArrastre = true
    // El `click` llega justo después, en esta misma tanda; se limpia en cuanto
    // el navegador vuelve a respirar.
    setTimeout(() => { veniaDeArrastre = false }, 0)
    onArrastreCarta?.(g.item, cancelado ? 'cancela' : 'suelta', e)
  }

  window.addEventListener('pointerup', e => acabarGesto(e, false))
  window.addEventListener('pointercancel', e => acabarGesto(e, true))

  // Se montan TODAS las cartas y se esconden las cerradas: así el duelo, que
  // abre el arsenal entero, no tiene que reconstruir la barra.
  const catalog = buildCatalog({ has: () => true })
  const cards = new Map()
  let selected = null
  let inspected = null

  let purse = 0
  let prevType = null

  catalog.forEach((item, i) => {
    // Separador etiquetado al cambiar de familia. El catálogo ya sale ordenado
    // por tipo, así que basta con mirar cuándo cambia.
    // Solo ENTRE grupos: uno delante del primero se comería el borde izquierdo,
    // donde además la máscara del carril lo corta.
    if (prevType !== null && item.type !== prevType) {
      const sep = document.createElement('span')
      sep.className = 'armory-sep'
      sep.dataset.label = GRUPO[item.type] ?? ''
      el.armory.appendChild(sep)
    }
    prevType = item.type

    const card = document.createElement('button')
    card.type = 'button'
    card.className = 'card'

    // El color de la carta es el color REAL de la figura que compra. Así el
    // jugador aprende una sola vez que azul es el Fusilero y ya lee el tablero
    // de un vistazo; antes eran dos vocabularios distintos, el emoji y el muñeco.
    const tinte = item.spec.color ?? TINTE_APOYO[item.key] ?? 0x8fbf5a
    const tinta = item.spec.accent ?? tinte
    card.style.setProperty('--u-tint', hex(tinte))
    card.style.setProperty('--u-ink', hex(tinta))
    card.style.setProperty('--u-glow', rgba(tinte, 0.42))
    card.style.setProperty('--i', i)
    card.dataset.kind = item.type
    card.dataset.key = item.key
    card.dataset.label = item.spec.name
    card.setAttribute('aria-pressed', 'false')

    // El retrato (la figura real, fotografiada del modelo) se inyecta luego con
    // setPortrait: hasta que llega, el icono del arma hace de reserva.
    card.innerHTML = `
      <span class="card-rail"></span>
      <span class="card-serial">${SERIAL[item.key] ?? '--'}</span>
      <span class="card-art">
        <img class="card-face" alt="" hidden>
        <svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><use href="#i-${item.key}"/></svg>
      </span>
      <span class="card-name">${CORTO[item.key] ?? item.spec.name}</span>
      <span class="card-cost"><i class="coin-dot xs"></i>${item.cost}</span>
      <span class="card-meter"></span>`

    // Solo tropa y barreras se pueden arrastrar: un ataque aéreo se dirige
    // tocando el sitio, y una mejora no va a ninguna casilla.
    if (item.type === 'soldier' || item.type === 'defense') {
      card.addEventListener('pointerdown', e => {
        if (purse < item.cost) return
        if (e.pointerType === 'mouse' && e.button !== 0) return
        gesto = { item, x0: e.clientX, y0: e.clientY, activo: false }
      })
    }

    card.addEventListener('click', () => {
      if (veniaDeArrastre) return
      // Recargando no se elige: el mismo rechazo que sin monedas.
      if (card.classList.contains('recargando')) {
        card.classList.remove('nope')
        void card.offsetWidth
        card.classList.add('nope')
        return
      }
      // Sin biomasa no se selecciona: antes se podía elegir, tocar el carril y
      // solo entonces oír el rechazo, lejos de donde se había pulsado.
      if (purse < item.cost) {
        card.classList.remove('nope')
        void card.offsetWidth
        card.classList.add('nope')
        return
      }
      selected = selected?.key === item.key ? null : item
      refreshSelection()
      // El navegador rechaza vibrar si aún no ha habido un toque real, y cada
      // rechazo es un error en consola: en una sesión de pruebas automáticas se
      // acumulaban cientos y tapaban los errores que sí importan.
      if (document.documentElement.dataset.vibracion !== 'no') {
        try { navigator.vibrate?.(selected ? 9 : 4) } catch {}
      }
      onSelect(selected)
    })

    el.armory.appendChild(card)
    cards.set(item.key, card)
  })

  function filtrarCartas (abiertas) {
    for (const [key, card] of cards) card.hidden = !abiertas.has(key)
    // Un separador solo si su grupo tiene algo a la vista y hay algo antes.
    let antes = false
    for (const n of el.armory.children) {
      if (n.classList.contains('armory-sep')) {
        let sig = n.nextElementSibling
        let hay = false
        while (sig && !sig.classList.contains('armory-sep')) { if (!sig.hidden) hay = true; sig = sig.nextElementSibling }
        n.hidden = !(hay && antes)
      } else if (!n.hidden) antes = true
    }
  }
  filtrarCartas(cartasAbiertas())

  function refreshSelection () {
    for (const [key, card] of cards) {
      const on = selected?.key === key
      card.classList.toggle('selected', on)
      card.setAttribute('aria-pressed', on ? 'true' : 'false')
    }
    // La franja de estado se pinta con el color de lo que llevas en la mano, y
    // por fin muestra el texto de la ficha: `card.title` no se ve jamás en un móvil.
    el.armed.hidden = !selected
    if (selected) {
      const tinte = selected.spec.color ?? TINTE_APOYO[selected.key] ?? 0x8fbf5a
      el.armed.style.setProperty('--u-tint', hex(tinte))
      el.armedName.textContent = selected.spec.name.toUpperCase()
      el.armedHint.textContent = PISTA[selected.type] ?? ''
      el.armedBlurb.textContent = selected.spec.blurb ?? ''
    }
  }

  el.actClose.addEventListener('click', () => api.closeInspector())
  el.actUpgrade.addEventListener('click', () => inspected && onUpgrade(inspected))
  // Retirar (03/10, Isidro eligió «retirar soldado»): devuelve la mitad de lo
  // invertido en él. Pide un segundo toque —el botón cambia a «¿Seguro?» dos
  // segundos y medio— porque un soldado bueno perdido por un roce no se recupera.
  // «Mover» ya no hace falta aquí: se arrastra, o se toca el suelo con la ficha
  // abierta.
  let confirmando = null
  el.actMove.addEventListener('click', () => {
    if (!inspected) return
    if (confirmando !== inspected) {
      confirmando = inspected
      el.actMove.textContent = `¿Seguro? +${devolucion(inspected)}`
      el.actMove.classList.add('confirmar')
      setTimeout(() => { if (confirmando) { confirmando = null; if (inspected) api.refreshInspector(inspected, purse) } }, 2500)
      return
    }
    confirmando = null
    const s = inspected
    api.closeInspector()
    onRetirar(s)
  })

  const api = {
    el,
    catalog,

    // La recarga de un apoyo sobre su carta: un velo que se va retirando y los
    // segundos que faltan. Si estaba elegido, se suelta: ya no se puede usar.
    setRecarga (clave, resto, total) {
      const card = cards.get(clave)
      if (!card) return
      const activa = resto > 0.05
      card.classList.toggle('recargando', activa)
      card.style.setProperty('--recarga', activa ? (resto / total).toFixed(3) : '0')
      card.dataset.recarga = activa ? String(Math.ceil(resto)) : ''
      if (activa && selected?.key === clave) {
        selected = null
        refreshSelection()
        onDeselect?.()
      }
    },

    setCoins (value) {
      purse = value
      el.coinValue.textContent = value
      el.coins.classList.remove('flash')
      void el.coins.offsetWidth
      el.coins.classList.add('flash')
      for (const item of catalog) {
        const card = cards.get(item.key)
        if (!card) continue
        const corto = value < item.cost
        card.dataset.state = corto ? 'broke' : 'ready'
        card.setAttribute('aria-disabled', corto ? 'true' : 'false')
        card.setAttribute('aria-label',
          `${item.spec.name}, ${item.cost} de biomasa, ${corto ? 'sin biomasa suficiente' : 'disponible'}`)
        // Cuánto falta, no solo "no puedes": una barrita que se llena deja ver
        // qué carta está a punto de desbloquearse sin hacer restas mentales.
        card.style.setProperty('--afford', Math.min(1, value / item.cost).toFixed(3))
      }
      if (inspected) api.refreshInspector(inspected, value)
    },

    // Cuando llega el retrato, el arma se encoge a una insignia en la esquina:
    // sigue diciendo el rol, pero manda la figura.
    setPortraits (retratos) {
      for (const [clave, url] of retratos) {
        const card = cards.get(clave)
        if (!card) continue
        const img = card.querySelector('.card-face')
        img.src = url
        img.hidden = false
        img.alt = card.dataset.label
        card.classList.add('has-face')
      }
    },

    setWave (text) { el.waveLabel.textContent = text },

    setBase (ratio) {
      el.baseFill.style.width = `${Math.max(0, ratio) * 100}%`
      el.baseFill.style.background = ratio > 0.5
        ? 'linear-gradient(90deg,#4ad07a,#8ee87f)'
        : ratio > 0.25
          ? 'linear-gradient(90deg,#e0a83c,#f3cf62)'
          : 'linear-gradient(90deg,#c53a2c,#e8523f)'
    },

    banner (text) {
      el.banner.textContent = text
      el.banner.classList.remove('show')
      void el.banner.offsetWidth
      el.banner.classList.add('show')
    },

    // El pie de foto de la llegada: ciudad y sitio. Dura lo que dure el vuelo.
    rotulo (ciudad, sitio, segundos = 5) {
      if (!el.rotulo) return
      el.rotulo.firstElementChild.textContent = ciudad ?? ''
      el.rotulo.lastElementChild.textContent = sitio ?? ''
      el.rotulo.style.setProperty('--rotulo', segundos.toFixed(1) + 's')
      el.rotulo.classList.remove('show')
      void el.rotulo.offsetWidth
      el.rotulo.classList.add('show')
    },

    clearSelection () { selected = null; refreshSelection() },
    get selected () { return selected },

    filtrarCartas,

    removeCard (key) {
      cards.get(key)?.remove()
      cards.delete(key)
      const i = catalog.findIndex(c => c.key === key)
      if (i >= 0) catalog.splice(i, 1)
    },

    openInspector (soldier, coins) {
      inspected = soldier
      el.inspector.classList.remove('hidden')
      api.refreshInspector(soldier, coins)
    },

    refreshInspector (soldier, coins) {
      if (soldier.dead) return api.closeInspector()
      const cost = upgradeCost(soldier)
      el.inspectorTitle.textContent = `${soldier.spec.name} · nivel ${soldier.level}`
      const tope = soldier.level >= NIVEL_MAXIMO
      el.actUpgrade.textContent = tope ? 'Nivel máximo' : `Mejorar ${cost}`
      el.actUpgrade.disabled = tope || coins < cost
      if (confirmando !== soldier) {
        el.actMove.textContent = `Retirar +${devolucion(soldier)}`
        el.actMove.classList.remove('confirmar')
      }
    },

    closeInspector (keepTarget = false) {
      confirmando = null
      el.inspector.classList.add('hidden')
      if (!keepTarget) { inspected = null; onDeselect?.() }
    },

    get inspected () { return inspected },

    showOverlay (html) {
      el.overlay.innerHTML = `<div class="panel panel-fin">${html}</div>`
      el.overlay.classList.remove('hidden')
    },

    hideOverlay () { el.overlay.classList.add('hidden') }
  }

  // El alto de la barra lo dicta el contenido de la ficha, y los retratos la
  // hicieron 18 px más alta de golpe. La franja de estado y el inspector se
  // cuelgan de --armory-h, así que si se adivina el número se descuadran en
  // silencio a la siguiente. Se mide, y se vuelve a medir cuando cambie.
  //
  // Se mide el <nav>, NO el carril: el carril añade el margen inferior seguro
  // del móvil, y los dos que la consumen ya lo suman por su cuenta. Medir el
  // carril lo contaría dos veces.
  const medirArmeria = () => {
    const h = el.armory.offsetHeight
    if (h) document.documentElement.style.setProperty('--armory-h', `${h}px`)
  }
  new ResizeObserver(medirArmeria).observe(el.armory)
  medirArmeria()

  return api
}
