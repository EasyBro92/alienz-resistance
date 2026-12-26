// Quién habla en el juego, con qué voz y qué dice.
//
// LAS FRASES DE LOS SOLDADOS están en `src/personalidad.js` (`guionDe`): son las
// mismas que salen escritas en el bocadillo. Aquí solo va la voz de cada uno y lo
// que se oye por la radio (el Estado Mayor y Halcón). Para cambiar una frase se
// toca allí y se pasa `node herramientas/voces/montar.mjs`: rehace lo cambiado.
//
// TODOS SON DE ESPAÑA (Isidro, 24/12/2026: «prefiero que todos los personajes
// sigan teniendo sus voces… hazlas en español de España»): ninguna voz de México y
// todos hablan de «vosotros». Un cuerpo por soldado, así que una voz por soldado.
import { HABLAN, guionDe } from '../../src/personalidad.js'

// Las voces de Piper (`bajar-piper.mjs`): dos hombres y una mujer de España.
// `windows` es la que la sustituye con `montar.mjs --windows`.
export const VOCES_PIPER = {
  dave: { modelo: 'es_ES-davefx-medium', windows: 'pablo' },
  carlfm: { modelo: 'es_ES-carlfm-medium', windows: 'pablo' },
  sharM: { modelo: 'es_ES-sharvard-medium', hablante: 0, windows: 'pablo' },
  sharF: { modelo: 'es_ES-sharvard-medium', hablante: 1, windows: 'helena' }
}

// La voz de cada uno: [voz, tono %, ritmo %]. Con tres voces, lo que distingue a
// quien comparte la suya es el tono (más grave: más corpulento) y el ritmo.
const VOZ = {
  archer: ['sharM', -3, 6], rifle: ['dave', 0, 12], shotgun: ['dave', -14, 10], sniper: ['sharF', -8, 2],
  flamer: ['sharM', 7, 14], gunner: ['dave', 6, 20], misil: ['sharF', 8, 18], mortar: ['sharM', 3, -2],
  capitan: ['dave', -8, 6], ada: ['sharM', -18, -4], jill: ['sharF', -4, 14], claire: ['sharF', 13, 14],
  rebecca: ['sharF', 4, 8], sheva: ['sharF', -11, -2], ballestera: ['sharF', -15, 0]
}

// La radio: quien manda (oleadas, la base, el final) y quien trae el apoyo.
const RADIO = {
  mando: {
    voz: ['sharM', -12, 14],
    inicio: ['Buenos días. Hoy tampoco hay descanso.', 'Que no pase ni uno. Ni medio.', 'Soldados, a ganarse el sueldo.', 'Café, uniforme y a por los bichos. Por ese orden.', 'Atentos, que esto empieza.'],
    oleada: ['¡Más bichos! ¡Qué sorpresa!', 'Vienen más. Y no traen flores.', '¡Ahí vienen, y siguen igual de feos!', '¡Nueva oleada! ¿No se cansan nunca?', '¡Contacto al frente! ¡A repartir!', '¡Otra tanda! ¿Pero cuántos hay, por Dios?', '¡Arriba, que vienen!', '¡Más clientes! ¡Atendedlos bien!'],
    ultima: ['¡La última! ¡Luego invito yo!', '¡Última oleada! ¡Aguantad, leches!', '¡Esta es la última, os lo juro!'],
    jefe: ['¡La madre que los parió! Literalmente.', '¡La Madre! ¡Y viene enfadada!', '¡Ojo, que viene la jefa y no está de buenas!'],
    grande: ['¡Ese no cabe por la puerta!', '¡Coloso a la vista! ¡Qué bestia!', '¡Madre mía, qué armario!'],
    nuevo: ['¿Y eso qué demonios es?', 'Bicho nuevo. Y más feo que el anterior.', '¡Apuntad eso, que no lo había visto en mi vida!'],
    base: ['¡Que se nos cuelan en casa!', '¡Han roto la línea! ¿Estáis dormidos?', '¡Que alguien cierre la puerta, leches!'],
    apurada: ['¡La base no aguanta más!', '¡Un golpe más y nos vamos al paro!', '¡Esto se cae! ¡Haced algo!'],
    // Estas dos, serias: aquí no hay broma.
    caido: ['¡Soldado caído!', '¡Hemos perdido a uno!', '¡Baja en la línea!'],
    asalto: ['¡Ahora nos toca a nosotros!', '¡A por la base! ¡Sin piedad!', '¡A por ellos, que se acabó lo que se daba!'],
    victoria: ['¡Victoria! Las cañas las pago yo.', '¡Zona asegurada! Sois unos bestias.', '¡Ganamos! Y sin despeinarnos. Bueno, un poco.'],
    derrota: ['¡Nos desbordan! ¡Retirada!', 'Hemos perdido la posición.']
  },
  apoyo: {
    voz: ['dave', -4, 22],
    grenade: ['¡Granada va! ¡Agachaos!', '¡Ahí va el pepino!'],
    airstrike: ['Aquí Halcón. Traigo regalitos.', 'Aquí Halcón. Bombas fuera, y de nada.', 'Halcón entrando. Agachad la cabeza.'],
    napalm: ['Aquí Halcón. Hoy toca barbacoa.', 'Napalm en camino. ¡Quitaos de ahí!'],
    artilleria: ['Tapaos los oídos.', 'Artillería, ¡fuego! Que tiemble todo.'],
    dron: ['El dron ya ha elegido a su favorito.', 'Dron en el aire. Sonríe, feo.'],
    misilGuiado: ['Pájaro en el aire.', 'Misil lanzado. Despedíos.'],
    campoMinas: ['Minas puestas. Ojo dónde pisáis.', 'Sembrando minas. Sorpresa, sorpresa.'],
    botiquin: ['Ahí va el botiquín. De nada.', '¡Sanitario en camino! Aguantad.']
  }
}

// Lo que no se lee como se escribe: la voz lee en castellano y «Duke» lo diría
// tal cual. Solo cambia lo que se le manda a la voz, no lo que se ve escrito.
export const comoSuena = texto => texto.replace(/Duke/g, 'Diuk').replace(/Robin Hood/g, 'Robin Jud').replace(/…/g, '...').replace(/\bSHH?\b/gi, 'Chis')

// Todo junto: { hablante: { voz: [nombre, tono %, ritmo %], frases: { momento: [textos] } } }.
export function reparto () {
  const todos = {}
  // Duke lleva la clave de Ada; en el índice va como `ada-m` (ver voces.js).
  // Lo que no tiene ni una letra (su «…») no se graba: es un silencio.
  for (const clave of HABLAN) {
    const frases = {}
    for (const [m, l] of Object.entries(guionDe(clave))) frases[m] = l.filter(t => /\p{L}/u.test(t))
    todos[clave === 'ada' ? 'ada-m' : clave] = { voz: VOZ[clave], frases }
  }
  for (const [clave, { voz, ...frases }] of Object.entries(RADIO)) todos[clave] = { voz, frases }
  return todos
}
