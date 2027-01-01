// Lo que ya se ha dicho, guardado de una partida a otra.
//
// Isidro, 01/01/2027: «son muy repetitivas… hablan siempre del sueldo… algunas me
// gustan igualmente, no las borres, solo que no las digan tantas veces, que sea
// mucho más esporádico, que la gente tiene que jugar cientos de partidas». Antes
// solo se recordaba la última frase y se olvidaba al cerrar: de ocho, la misma
// volvía a los dos minutos. Ahora cada lista se gasta casi entera antes de
// repetir, aunque hayan pasado días, y las del dinero salen una de cada muchas.
const CLAVE = 'alienz-dichas-v1'
let dichas = {}
try { dichas = JSON.parse(localStorage.getItem(CLAVE)) ?? {} } catch { /* modo privado */ }
const guardar = () => { try { localStorage.setItem(CLAVE, JSON.stringify(dichas)) } catch { /* modo privado */ } }

// Lo del sueldo y el trabajo. Se sigue diciendo, pero de tarde en tarde.
const DINERO = /sueldo|cobr|pag[aoue]|factura|\bIVA\b|autónom|sindicato|jubil|cotiza|dietas|hora extra|horas extra|contrato|currar|libraba|vacaciones|accidente laboral|peligrosidad|pobre\b|al paro|a las ocho me piro|puente\./i
export const esDeDinero = texto => DINERO.test(texto)
const PESO_DINERO = 0.1

// Escoge una de `n` que no se haya dicho hace poco. `deDinero(i)` dice cuáles son
// de las que tienen que salir poco.
export function escoger (llave, n, deDinero = () => false) {
  if (n <= 1) return n - 1
  const viejas = Array.isArray(dichas[llave]) ? dichas[llave].filter(i => i < n) : []
  let libres = []
  for (let i = 0; i < n; i++) if (!viejas.includes(i)) libres.push(i)
  if (!libres.length) libres = [viejas[0]]
  const pesos = libres.map(i => deDinero(i) ? PESO_DINERO : 1)
  let r = Math.random() * pesos.reduce((a, b) => a + b, 0)
  let k = 0
  while (k < libres.length - 1 && (r -= pesos[k]) > 0) k++
  const i = libres[k]
  viejas.push(i)
  // Se recuerdan cuatro de cada cinco: la que vuelva nunca es de las últimas.
  while (viejas.length > Math.max(1, Math.floor(n * 0.8))) viejas.shift()
  dichas[llave] = viejas
  guardar()
  return i
}
