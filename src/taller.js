// El taller: la tienda en pequeño que se abre desde la derrota.
//
// Isidro, 23/12: «al acabar una partida que se ha perdido, que te dé la opción
// directa para mejorar personajes, y que salga una versión más simple de la
// tienda para mejorar los personajes que tienes o desbloquear otros». La tienda
// entera son cinco pestañas y una baraja de figuras en 3D que se pasan de una en
// una: para gastar cuatro billetes entre dos intentos sobra casi todo. Aquí solo
// hay una lista: arriba los tuyos, con sus dos mejoras a un toque, y debajo los
// que se pueden desbloquear. Ni defensas, ni apoyo, ni cajas: para eso, «Toda la
// tienda».
//
// Se abre ENCIMA de la derrota sin recargar (la tienda sí recarga, porque sus
// figuras en 3D se sumarían a la escena de la partida; esto son fotos). Lo que se
// compra vale para el siguiente intento porque REINTENTAR recarga: la armería se
// monta al arrancar con lo desbloqueado.

import { SOLDIERS } from './config.js'
import { ROL, billete, hex, saltoMejora } from './tienda.js'
import {
  cargarCartera, PRECIOS, MEJORAS, NIVEL_MAX, MONEDAS_POR_DOLAR,
  comprar, comprarMejora, canjear, pistasMejora, precioMejora
} from './systems/cartera.js'

// Todo lo que se puede pagar aquí, con su precio: las mejoras de los que ya son
// tuyos y los que se pueden desbloquear. Los de la caja alienígena que faltan no
// salen: no se compran, y aquí solo harían bulto.
function ofertas (c) {
  const lista = []
  for (const clave of Object.keys(SOLDIERS)) {
    if (c.desbloqueadas.includes(clave)) {
      for (const tipo of pistasMejora(clave)) {
        const precio = precioMejora(clave, tipo)
        if (precio != null) lista.push(precio)
      }
    } else if (PRECIOS[clave] != null) lista.push(PRECIOS[clave])
  }
  return lista
}

// Lo que dice el botón de la derrota debajo de su nombre: cuántas cosas se
// pueden pagar ya o, si ninguna, cuánto falta para la más barata.
export function avisoTaller () {
  const c = cargarCartera()
  const precios = ofertas(c)
  if (!precios.length) return 'Todos al máximo'
  const n = precios.filter(p => p <= c.billetes).length
  if (n) return `${n} ${n === 1 ? 'mejora' : 'mejoras'} a tu alcance · ${c.billetes} billetes`
  const falta = Math.min(...precios) - c.billetes
  return `Te ${falta === 1 ? 'falta 1 billete' : `faltan ${falta} billetes`} para la próxima`
}

export function crearTaller ({ audio, voces, retratos, usados, alCambiar, alTienda }) {
  const capa = document.getElementById('taller-capa')
  const elBilletes = document.getElementById('taller-billetes')
  const elCanjear = document.getElementById('taller-canjear')
  const elLista = document.getElementById('taller-lista')
  const elReintentar = document.getElementById('taller-reintentar')
  let alReintentar = null

  const cara = (clave, s) => {
    const foto = retratos().get(clave)
    return `<span class="taller-cara">${foto
      ? `<img src="${foto}" alt="">`
      : `<svg aria-hidden="true"><use href="#i-${clave}"></use></svg>`}</span>`
  }

  // El botón entero es la mejora: qué sube, de cuánto a cuánto y lo que cuesta.
  function botonMejora (clave, s, tipo, c) {
    const nivel = c.mejoras[clave]?.[tipo] ?? 0
    const precio = precioMejora(clave, tipo)
    const pips = Array.from({ length: NIVEL_MAX }, (_, i) => `<i class="${i < nivel ? 'on' : ''}"></i>`).join('')
    const nombre = MEJORAS[tipo].nombre
    const cabeza = `<span class="taller-que">${nombre}<span class="pips">${pips}</span></span>`
    if (precio == null) {
      return `<span class="taller-mejora al-maximo">${cabeza}<span class="taller-cuenta">${saltoMejora(s, tipo, nivel)}<b class="mejora-max">Máximo</b></span></span>`
    }
    const llega = c.billetes >= precio
    return `
      <button type="button" class="taller-mejora${llega ? '' : ' no-llega'}" data-mejora="${clave}:${tipo}"
              aria-label="Mejorar ${nombre.toLowerCase()} de ${s.name}: ${precio} billetes${llega ? '' : ', no te llega'}">
        ${cabeza}
        <span class="taller-cuenta">${saltoMejora(s, tipo, nivel)}<b class="taller-precio">${billete}${precio}</b></span>
      </button>`
  }

  function filaTuya (clave, s, c) {
    const n = usados().get(clave)
    return `
      <li class="taller-fila" data-fila="${clave}" style="--u-tint:${hex(s.color)}">
        ${cara(clave, s)}
        <div class="taller-cuerpo">
          <p class="taller-nombre"><b>${s.name}</b><small>${n ? `${n} en esta partida` : ROL[clave] ?? ''}</small></p>
          <div class="taller-mejoras">${pistasMejora(clave).map(t => botonMejora(clave, s, t, c)).join('')}</div>
        </div>
      </li>`
  }

  function filaNueva (clave, s, c) {
    const precio = PRECIOS[clave]
    const falta = precio - c.billetes
    return `
      <li class="taller-fila taller-nueva${falta > 0 ? ' no-llega' : ''}" data-fila="${clave}" style="--u-tint:${hex(s.color)}">
        ${cara(clave, s)}
        <p class="taller-nombre"><b>${s.name}</b><small>${falta > 0 ? `Te faltan ${falta}` : ROL[clave] ?? ''}</small></p>
        <button type="button" class="articulo-comprar" data-comprar="${clave}" ${falta > 0 ? 'disabled' : ''}
                aria-label="Desbloquear ${s.name}: ${precio} billetes">${billete}${precio}</button>
      </li>`
  }

  function pintar () {
    const c = cargarCartera()
    elBilletes.textContent = c.billetes
    const cambiables = Math.floor(c.monedas / MONEDAS_POR_DOLAR)
    elCanjear.hidden = !cambiables
    elCanjear.textContent = `Cambiar ${cambiables * MONEDAS_POR_DOLAR} monedas por ${cambiables} billete${cambiables === 1 ? '' : 's'}`

    const todos = Object.entries(SOLDIERS)
    // Primero los que se acaban de usar, que son los que se quiere mejorar; el
    // resto, en el orden de siempre (`sort` no baraja a los que empatan).
    const mios = todos.filter(([k]) => c.desbloqueadas.includes(k))
      .sort(([a], [b]) => (usados().get(b) ?? 0) - (usados().get(a) ?? 0))
    const nuevos = todos.filter(([k]) => !c.desbloqueadas.includes(k) && PRECIOS[k] != null)
      .sort(([a], [b]) => PRECIOS[a] - PRECIOS[b])
    elLista.innerHTML = `
      <h3 class="taller-tit">Tus personajes</h3>
      <ul class="taller-filas">${mios.map(([k, s]) => filaTuya(k, s, c)).join('')}</ul>
      ${nuevos.length ? `<h3 class="taller-tit">Desbloquear</h3><ul class="taller-filas">${nuevos.map(([k, s]) => filaNueva(k, s, c)).join('')}</ul>` : ''}`
    alCambiar?.()
  }

  // Un destello en la fila de lo que se acaba de comprar: la lista se repinta
  // entera y sin esto no se ve qué ha cambiado.
  function destacar (clave, traer) {
    const fila = elLista.querySelector(`[data-fila="${clave}"]`)
    if (!fila) return
    if (traer) fila.scrollIntoView({ block: 'center', behavior: 'smooth' })
    fila.classList.add('recien')
  }

  elLista.addEventListener('click', e => {
    const mejora = e.target.closest('[data-mejora]')
    if (mejora) {
      const [clave, tipo] = mejora.dataset.mejora.split(':')
      if (!comprarMejora(clave, tipo)) return audio?.denied?.()
      audio?.ficha?.()
      pintar()
      return destacar(clave, false)
    }
    const compra = e.target.closest('[data-comprar]')
    if (!compra) return
    const clave = compra.dataset.comprar
    if (!comprar(clave)) return audio?.denied?.()
    // Lo mismo que en la tienda: la caja que cobra, el arpegio y su frase.
    audio?.cobro?.()
    setTimeout(() => audio?.desbloqueo?.(), 380)
    setTimeout(() => voces?.presentar(clave), 1300)
    pintar()
    // Ha subido a «Tus personajes»: se le acompaña hasta allí.
    destacar(clave, true)
  })

  elCanjear.addEventListener('click', () => {
    const { billetes } = canjear()
    if (!billetes) return
    audio?.canje?.(billetes)
    pintar()
  })

  elReintentar.addEventListener('click', () => alReintentar?.())
  document.getElementById('taller-tienda').addEventListener('click', () => alTienda?.())
  document.getElementById('taller-volver').addEventListener('click', () => {
    capa.classList.add('hidden')
    alCambiar?.()
  })

  return {
    abrir (reintentar) {
      alReintentar = reintentar
      pintar()
      capa.classList.remove('hidden')
      capa.scrollTop = 0
    }
  }
}
