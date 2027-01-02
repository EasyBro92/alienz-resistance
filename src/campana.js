// La campaña: trece países, tres misiones en cada uno (Nigeria, una sola: Lagos).
//
// No cayó una nave: llegó una flota, y llevaba años bajando a por gente sin que
// nadie atara los cabos. Lo que devolvían no eran personas: eran huéspedes,
// gente reescrita para tomar el planeta desde dentro. Donde había una ciudad
// montaron un campamento y siguieron trabajando.
//
// Los gobiernos están en búnkeres. Lo que sale arriba son equipos de limpieza
// como el tuyo, un país cada vez, y por eso la campaña se organiza por países:
// cada uno tiene su introducción, sus tres misiones y su desenlace, y la
// historia se cuenta entera a lo largo del viaje en vez de en una sola pantalla.
//
// --- cómo se arma la dificultad ---------------------------------------------
//
// Las seis tablas de oleadas son las de siempre, probadas. Lo que cambia de una
// misión a otra es `dureza` —cuánto aguanta de más el mismo huésped— y sube en
// línea recta de la primera a la última, así que la curva es monótona aunque se
// repitan tablas. Dentro de cada país la tercera misión es la dura, casi
// siempre con jefe: es el desenlace del país.

import { OLEADAS } from './oleadas.js'

// Coordenadas reales a posición en el mapa plano: x de 0 a 1 de -180 a 180 de
// longitud, y de 0 a 1 bajando de +90 a -90 de latitud.
const sitio = (lat, lon) => ({ x: (lon + 180) / 360, y: (90 - lat) / 180 })

// Qué dibujo le toca a cada misión: por TABLA DE OLEADAS, que informa. Dos
// misiones con el mismo dibujo se juegan igual.
const ESCENA = { avanzadilla: 1, formas: 2, madre: 3, contraflujo: 4, colmena: 5, todas: 6 }
const NOMBRE_TABLA = new Map(Object.entries(OLEADAS).map(([nombre, tabla]) => [tabla, nombre]))
export const escenaDe = destino => ESCENA[destino.tabla ?? NOMBRE_TABLA.get(destino.waves)] ?? 1

// --- quién sale en cada país (10/10) --------------------------------------------
//
// Isidro: «haz que vayan apareciendo tras los niveles». Antes las seis tablas de
// oleadas traían las diez formas desde el segundo tramo (en Valencia ya escupían,
// saltaban y reventaban). Ahora cada país estrena UNA: España solo tiene
// Portadores y Corredores, y de ahí en adelante entra una más por país, en el
// orden en que la traen las tablas que ese país usa. Desde Rusia salen todas.
// LA MADRE no cuenta: sale en las misiones de jefe, como siempre.
export const NUEVO_EN_PAIS = [null, 'armored', 'spitter', 'leaper', 'bloater', 'burrower', 'healer', 'tank']
export function elencoDe (paisIndice) {
  const hay = new Set(['walker', 'runner'])
  for (let i = 1; i <= paisIndice && i < NUEVO_EN_PAIS.length; i++) hay.add(NUEVO_EN_PAIS[i])
  return hay
}
// Lo que PESA cada forma al medir una oleada: cuánto cuesta pararla, no lo que
// suelta al morir. Salió de sus monedas (`coins` en ZOMBIES) y se corrigió
// midiendo: con el mismo peso total, los tramos de «colmena» (Encostrados e
// Injertadoras) se perdían siempre y los de «contraflujo» (Corredores) se ganaban
// sin un rasguño. El caparazón y la cura pesan más de lo que pagan; correr, menos.
const PESO = { walker: 14, runner: 13, armored: 54, spitter: 36, tank: 110, leaper: 20, bloater: 34, healer: 80, burrower: 34 }
// Quién hace de quién mientras un país no tiene una forma. Casi todo cae en el
// Portador: mandándolo al Encostrado, la «colmena» de Lyon eran 188 caparazones.
const SUPLENTES = {
  armored: ['walker'], spitter: ['walker'], leaper: ['runner'], bloater: ['walker'],
  burrower: ['leaper', 'runner'], healer: ['walker'], tank: ['armored', 'walker']
}
// Lo que puede salir en las tres primeras oleadas de CUALQUIER tramo, por lejos que
// esté: se empieza siempre con cien monedas, y abrir con cuatro Encostrados (la
// «colmena») o con un Coloso en la segunda era perder la base antes de plantar al
// tercer soldado. Lo pesado entra de la cuarta oleada en adelante.
const DE_ENTRADA = [['walker', 'runner'], ['walker', 'runner', 'leaper'], ['walker', 'runner', 'leaper', 'armored', 'spitter']]
// Cuántos del que se estrena, como mucho, en una oleada de presentación.
const TOPE_NUEVO = { tank: 1, healer: 2, bloater: 3 }

// --- la curva de la campaña (10/10) ----------------------------------------------
//
// Isidro: «se tiene que sentir gradualmente la dificultad a medida que vas pasando
// ciudades y países». No se sentía, y no podía: cada misión jugaba su tabla tal
// cual, así que Lyon (tramo 5) traía 9 oleadas y Bombay (tramo 17) 5, y de un tramo
// al siguiente la horda se doblaba o se quedaba en un tercio. Lo único que subía
// en línea recta era la vida de más por oleada (`dureza`).
//
// Ahora las tablas de oleadas.js son solo el CARÁCTER de la misión —qué formas
// vienen juntas y en qué orden— y de ellas se saca, para cada tramo, una tanda a
// su medida. La regla que manda es cómo crece el dinero del jugador: se empieza
// SIEMPRE con cien monedas, en Tarragona y en Manaos, y lo que se cobra de una
// oleada paga la defensa de la siguiente. Así que:
//   · la PRIMERA oleada pesa casi lo mismo en toda la campaña (`primera`: la
//     biomasa —suma de `PESO`— que aguantan cien monedas bien puestas). Con una
//     primera oleada a la medida del tramo 30, la base caía antes de plantar al
//     tercer soldado;
//   · cada oleada pesa `crece` veces la anterior. Es el número que hace la
//     partida apretada o un paseo: por debajo de lo que crece el dinero, la línea
//     se va sobrando; por encima, se ahoga;
//   · y hay más OLEADAS cuanto más lejos (`olas`): crecer más veces es lo que
//     hace largo y duro el final de la campaña.
// Aparte, lo que AGUANTA cada alien: `vida` multiplica la de su ficha en todo el
// tramo (es lo que obliga a ir abriendo armas mejores) y `dureza` le suma por
// cada oleada que pasa. Y `botin`, la parte de sus monedas que suelta al morir.
// Todo sube con el AVANCE (0 en el primer tramo, 1 en el último), sin escalones.
//
// En una oleada no salen más de `tope` alienz (un móvil no mueve trescientos):
// lo que pase de ahí se convierte en vida —y en botín— de los que sí salen
// (`vida` de la oleada, que aplica waves.js).
//
// Los números están MEDIDOS con el jugador automático (`herramientas/navegador/
// guion-equilibrio.mjs`), no puestos a ojo: ver «Equilibrio medido» en CLAUDE.md.
// En desarrollo se pueden probar otros sin tocar el archivo: el guion los deja en
// `localStorage['alienz-curva']` y recarga.
export const CURVA = {
  olas: [5, 10],
  primera: [90, 100],
  crece: [1.5, 1.5],
  // La vida va POR TRAMO desde el 04/12 (Isidro: «la única forma de poder pasar
  // los niveles es mejorando los personajes, hasta que ya no valga con eso»):
  // cada número está medido para que su tramo se gane con las mejoras de arma de
  // su etapa y se pierda con un nivel menos (España sin mejoras, Francia–Grecia
  // nivel 1, Egipto–China 2, Rusia–EEUU 3, y México–Brasil justo con todo). No
  // sube en línea recta porque cada sitio pesa distinto por su forma: carriles,
  // entrada, lo lejos que nacen. Tabla en «Equilibrio medido» de CLAUDE.md.
  // 10/12: todo un 20 % más (menos Marsella) al arreglar la puntería de los
  // soldados (`amenazaDe` en main.js), que los hizo bastante más eficaces.
  // 11/12: del tercer acto en adelante (tramo 22) un 8 % menos, porque desde
  // Rusia los grandes traen la coraza de resina (`CORAZA` en config.js), y un
  // 8 % más en Novosibirsk, Anchorage, Ciudad de México y Manaos, que el
  // jugador automático perdía con todo al máximo aun sin coraza.
  vida: [2, 2, 2, 4.21, 3.06, 3.91, 3.95, 2.93, 3.61, 3.14, 3.24, 3.64, 3.83,
    3.76, 3.22, 3.83, 4.06, 2.83, 3.18, 2.99, 3.9, 3.05, 4.59, 2.93, 4.08, 2.84,
    3.25, 2.27, 3.28, 3.55, 2.28, 2.4, 3.08, 2.13, 2.87, 2.28, 1.88, 2.19],
  dureza: [0.04, 0.22],
  botin: [0.75, 0.75],
  tope: 60,
  // Los que nacen lejos (ver más abajo): cuántos más y cuánto más rápidos, como mucho.
  lejosMas: 0.3,
  lejosRitmo: 0.25,
  ...(import.meta.env?.DEV && typeof localStorage !== 'undefined' ? JSON.parse(localStorage.getItem('alienz-curva') ?? '{}') : {})
}
// Entre dos valores, o a lo largo de una lista de varios repartidos por igual de
// 0 a 1 (la vida de 04/12 sube a tramos: ver CURVA).
const entre = (v, t) => {
  if (v.length === 2) return v[0] + (v[1] - v[0]) * t
  const p = Math.min(v.length - 1.000001, Math.max(0, t) * (v.length - 1))
  const i = Math.floor(p)
  return v[i] + (v[i + 1] - v[i]) * (p - i)
}

function oleadasDe (tabla, paisIndice, avance) {
  const hay = elencoDe(paisIndice)
  const nuevo = NUEVO_EN_PAIS[paisIndice] ?? null
  const jefe = tabla.at(-1).boss ? tabla.at(-1) : null
  const fuente = jefe ? tabla.slice(0, -1) : tabla
  const traeAlNuevo = fuente.some(o => o.spawns.some(s => s.type === nuevo))
  const N = Math.round(entre(CURVA.olas, avance))
  const primera = entre(CURVA.primera, avance)
  const crece = entre(CURVA.crece, avance)
  return Array.from({ length: N }, (_, k) => {
    const deJefe = jefe && k === N - 1
    // Qué oleada de la tabla le presta el reparto: la que cae a esa altura del tramo.
    const cuantas = jefe ? N - 1 : N
    const o = deJefe ? jefe : fuente[Math.round((cuantas > 1 ? k / (cuantas - 1) : 0) * (fuente.length - 1))]
    // Lo que el país aún no tiene, o lo que es demasiado para abrir, por su suplente.
    const vale = k < DE_ENTRADA.length ? new Set(DE_ENTRADA[k].filter(t => hay.has(t))) : hay
    let salen = o.spawns.filter(s => s.type !== 'boss').map(s => {
      if (vale.has(s.type)) return { ...s, dura: s.count * s.every }
      return { ...s, type: SUPLENTES[s.type].find(t => vale.has(t)) ?? 'walker', dura: s.count * s.every }
    })
    // Al que se estrena, si la tabla no lo trae, se le presenta de la segunda
    // oleada en adelante (el Coloso, de la mitad en adelante).
    const meta = primera * crece ** k
    let presentado = null
    if (nuevo && !traeAlNuevo && k >= (nuevo === 'tank' ? Math.ceil(N / 2) : 1)) {
      const cuantos = Math.max(1, Math.min(TOPE_NUEVO[nuevo] ?? 4, Math.round(meta * 0.2 / PESO[nuevo])))
      presentado = { type: nuevo, count: cuantos, every: 4 }
    }
    // Y a su medida: tantos de cada uno como haga falta para sumar la biomasa que
    // le toca a esta oleada, guardando las proporciones de la tabla.
    const queda = meta - (presentado ? presentado.count * PESO[nuevo] : 0)
    const trae = salen.reduce((n, s) => n + s.count * PESO[s.type], 0)
    let veces = Math.max(0, queda) / trae
    // Sin pasar del tope de cabezas: lo que sobre va a la vida de los que salen.
    const cabezas = salen.reduce((n, s) => n + s.count * veces, 0) + (presentado?.count ?? 0)
    const vida = Math.max(1, cabezas / CURVA.tope)
    veces /= vida
    salen = salen.map(s => ({ ...s, justo: s.count * veces, count: Math.round(s.count * veces) }))
    if (!salen.some(s => s.count > 0)) salen.sort((a, b) => b.justo - a.justo)[0].count = 1
    const spawns = salen.filter(s => s.count > 0).map(({ dura, justo, ...s }) => ({
      ...s,
      // Salen en lo mismo que tardaba ese grupo en la tabla: si son más, más seguidos.
      every: +Math.min(6, Math.max(0.35, dura / s.count)).toFixed(2)
    }))
    if (presentado) spawns.push(presentado)
    if (deJefe) spawns.unshift(...o.spawns.filter(s => s.type === 'boss'))
    return { gap: o.gap, ...(deJefe ? { boss: true } : {}), ...(vida > 1.001 ? { vida: +vida.toFixed(2) } : {}), spawns }
  })
}

// --- los que nacen lejos (10/10) -------------------------------------------------
//
// Isidro: «los que vienen de lejos vienen corriendo pero luego se ralentizan; haz
// que las oleadas sean un poco más grandes si vienen de muy lejos», y al
// preguntarle: «corren siempre igual, a velocidad normal, pero un 25 % más
// rápidos», solo donde nacen lejos. Así que la carrera con frenazo desaparece
// (ver `prisaDeEntrada` en zombie.js) y cada misión con `entrada` lleva un
// `ritmo` fijo y unas oleadas más largas, las dos cosas según lo LEJOS que nazcan:
// nada a -60 y el tope (un 25 % más rápidos, un 30 % más alienz) de -125 en
// adelante, que son Valencia, Marsella, Lyon, París y Milán. Graduado y no a
// todo o nada: en Luxor nacen a nueve metros de donde se posaría la nave.
const lejania = z => Math.min(1, Math.max(0, (-z - 60) / 65))
function engordar (tabla, veces) {
  return tabla.map(o => ({
    ...o,
    spawns: o.spawns.map(s => s.type === 'boss' ? s : { ...s, count: Math.max(1, Math.round(s.count * veces)) })
  }))
}

// --- los trece países ---------------------------------------------------------
//
// `etq` desplaza el nombre del país en el mapa: en Europa cuatro países caen a
// un palmo y centrados encima se pisaban.
//
// `estrellas` es el peaje para ENTRAR en el país, y está calibrado:
//
//   · con tres estrellas por misión se llevan 9 por país. El peaje es 6 por
//     país, así que quien lo haga perfecto no se atasca nunca;
//   · con dos de media se llevan 6 por país: justo el peaje. Pasa, pero sin
//     margen;
//   · por debajo de eso toca volver a un país ya limpiado y mejorar una nota,
//     que es justo para lo que sirve poder volver atrás.
//
// Cada misión puede llevar su propio `bioma`. Hace falta porque algunos biomas
// traen un hito dentro —el volcán, las pirámides— y Roma no puede tener el
// Vesubio detrás ni Alejandría las pirámides de Gizeh.

export const PAISES = [
  {
    nombre: 'España',
    etq: [-6, 2, 'end'],
    bioma: 'mediterraneo',
    mapa: sitio(40.2, -2.5),
    intro: [
      'El primer campamento que se localizó desde el búnker de Madrid estaba a doce kilómetros de Tarragona. Nadie lo había visto montar.',
      'La orden es simple: limpiar la costa, subir hacia el centro y dejar el país en condiciones de que la gente vuelva a salir.'
    ],
    cierre: 'España queda limpia. La primera trampilla de búnker se abre en Madrid, y sale gente que llevaba dos años sin ver el cielo. Con ella sale el Estado Mayor: desde hoy, las órdenes llegan de ellos.',
    misiones: [
      {
        // Isidro, 14/10: «reduce la cantidad de alienz en los tres primeros niveles:
        // un 40 % en Tarragona y un 15 % en Madrid; Valencia déjalo así».
        // 20/12, otra vez: «en Tarragona llegan demasiados alienz para ser el
        // inicio del juego, redúcelos un 25 %»: 0,6 × 0,75.
        menos: 0.45,
        name: 'Tarragona', llegada: 'tarragona', lugar: 'Playa del Miracle · bajo el anfiteatro', mapa: sitio(41.12, 1.25),
        // La playa al pie del anfiteatro romano, hecha en Blender
        // (herramientas/blender/lugar_tarragona.py): una mañana clara sobre el mar.
        fondo: { hora: 'dia', cielo: 0x8cc6ee, niebla: 0xd6e8ec, nieblaCerca: 160, nieblaLejos: 680 },
        sinNubes: true,                          // pasaban por dentro del anfiteatro
        escenario: 'tarragonaMiracle', suelo: 'playa', tonoSuelo: 0xe4d5b2, hitos: [],
        resumen: 'El primer contacto. Vienen de frente y poco más.',
        parte: ['Doce kilómetros de asfalto entre su campamento y lo que queda de la ciudad. La orden es de una línea: que no pasen.',
          'Los primeros llegan sin método. Caminan hacia el ruido porque es lo único que les dejaron saber hacer.'],
        cierre: 'Ninguno pasó. Uno llevaba todavía la tarjeta de empleado de una fábrica de Reus.',
        waves: OLEADAS.avanzadilla
      },
      {
        // 20/12, Isidro: «en Valencia redúcelos un 10 %».
        menos: 0.9,
        name: 'Valencia', llegada: 'valencia', lugar: 'Ciudad de las Artes · entre las láminas de agua', mapa: sitio(39.47, -0.38), bioma: 'costa',
        // La Ciudad de las Artes y las Ciencias hecha en Blender
        // (herramientas/blender/lugar_valencia.py): hormigón blanco y agua turquesa.
        escenario: 'valenciaArtes', suelo: 'losas', tonoSuelo: 0xe8e5dc, hitos: [],
        // Salen por la puerta del Palau de les Arts (z = -124) y vienen andando
        // por el paseo, sin nave: nacen detrás de la puerta y hasta pasar el puente
        // vienen a cuatro veces su paso, como en Milán.
        // La puerta del Palau es estrecha: salen en abanico cerrado y se abren
        // al pasar el puente (sin eso atravesaban las jambas; auditoría 17/12).
        entrada: { z: -127, fondo: 6, abanico: { ancho: 0.7, hasta: -110 } },
        // De día y con el aire limpio: la bruma del juego lavaba el Palau.
        fondo: { hora: 'dia', cielo: 0x8fc0ee, niebla: 0xcfe2f0, nieblaCerca: 140, nieblaLejos: 460 },
        sinNubes: true,
        resumen: 'Ya no vienen todos iguales: algunos corren.',
        parte: ['El puerto era una de sus zonas de descarga. Aquí llegaban los camiones con la gente que desaparecía.',
          'Algunos corren, y no por prisa: los han hecho así. El experimento va más avanzado de lo que creíamos.'],
        cierre: 'En los muelles había contenedores con literas dentro. Vacías.',
        waves: OLEADAS.formas
      },
      {
        menos: 0.85,
        name: 'Madrid', llegada: 'estadio', lugar: 'Santiago Bernabéu · sobre el césped', mapa: sitio(40.42, -3.70),
        // Se juega DENTRO del estadio, sobre el cesped y con las gradas
        // cerrando los cuatro lados. Es el campo mas ancho del juego: los cinco
        // carriles enteros.
        bioma: 'ciudad', suelo: 'parque', tonoSuelo: 0x3f7a3a, escenario: 'estadio',
        // Al atardecer (Isidro, 02/10): el cielo y la bruma, del color de la luz
        // que lleva horneada el modelo.
        // La bruma, lejos: dentro del estadio no hay aire que lave las gradas.
        fondo: { cielo: 0xeaa56f, niebla: 0xeeae78, nieblaCerca: 130, nieblaLejos: 380 },
        // Ni pájaros ni nubes del juego: cruzaban por dentro del estadio y por
        // delante de la cámara en el vuelo de llegada.
        sinPajaros: true, sinNubes: true,
        resumen: 'Llegan deprisa. Hay que aguantar hasta que abran el búnker.',
        parte: ['El búnker del gobierno está debajo. Para abrir la trampilla hay que dejar la superficie limpia durante una hora entera.',
          'Todo lo que tienen en la zona viene hacia aquí, y viene deprisa.'],
        cierre: 'La trampilla se abre. El presidente del Gobierno sube el primero y no dice nada durante un rato largo. El Estado Mayor no sube: prefiere mandar desde abajo.',
        waves: OLEADAS.contraflujo
      }
    ]
  },
  {
    nombre: 'Francia',
    etq: [-4, -6, 'end'],
    bioma: 'costa',
    mapa: sitio(46.6, 2.4),
    intro: [
      'Francia no tuvo tiempo de esconder a nadie. Las naves bajaron sobre Marsella de noche y por la mañana la costa entera era suya.',
      'El búnker de París sigue emitiendo. Cada seis horas, la misma frase: seguimos aquí.'
    ],
    cierre: 'El búnker de París cambia la frase por primera vez. El Estado Mayor nos pide que no lo comentemos por radio.',
    misiones: [
      {
        name: 'Marsella', llegada: 'marsella', lugar: 'Vieux Port · muelle de los pescadores', mapa: sitio(43.30, 5.37),
        // El Vieux-Port hecho en Blender (herramientas/blender/lugar_marsella.py):
        // el muelle norte mirando al fondo del puerto, con la bocana a la
        // espalda: los barcos a la derecha y los soportales a la izquierda, por
        // la mañana.
        escenario: 'marsellaPuerto', suelo: 'losas', tonoSuelo: 0xc9c2b2, hitos: [],
        // Desembarcan: nacen dentro de las barcazas varadas en la dársena del
        // fondo, junto al Quai des Belges, y bajan por la rampa al muelle (z = -124), deprisa hasta -74.
        entrada: { z: -130, fondo: 7, abanico: { ancho: 1.3, hasta: -121 } },
        fondo: { hora: 'dia', cielo: 0x8fc0ee, niebla: 0xd3e2ee, nieblaCerca: 140, nieblaLejos: 460 },
        sinNubes: true,
        resumen: 'Los primeros con caparazón: las balas les rebotan.',
        parte: ['El campamento del puerto lleva más tiempo montado, y se nota: los huéspedes ya no vienen todos iguales.',
          'No están improvisando. Están probando qué funciona contra nosotros.'],
        cierre: 'Una forma nueva, hecha para parar nuestras balas. Esto no es una plaga: es un taller con turnos.',
        waves: OLEADAS.formas
      },
      {
        name: 'Lyon', llegada: 'lyon', lugar: 'Pont Bonaparte · bajo Fourvière', mapa: sitio(45.76, 4.84),
        // El puente y la ciudad con su plano de verdad (herramientas/blender/lugar_lyon.py).
        escenario: 'lyonSaona', suelo: 'adoquin', tonoSuelo: 0xb4aea4, hitos: [],
        // Bajan de Fourvière por el conducto de resina y salen por su boca, en la
        // avenida (z = -126, 17 de ancho): nacen dentro.
        entrada: { z: -133, fondo: 6, abanico: { ancho: 1.7, hasta: -108 } },
        fondo: { hora: 'dia', cielo: 0x8fc0ee, niebla: 0xd3e2ee, nieblaCerca: 420, nieblaLejos: 2600 },
        sinNubes: true,
        resumen: 'Vienen acorazados, y en fila.',
        parte: ['Encontramos la primera sala de experimentos entera. Camillas, correas, y un olor que no se va de la ropa.',
          'Los que salen de aquí vienen con la coraza puesta. Hace falta con qué atravesarla.'],
        cierre: 'En la sala había una lista de nombres. Halcón, nuestro piloto, encontró en ella el de su hermano.',
        waves: OLEADAS.colmena
      },
      {
        name: 'París', llegada: 'paris', lugar: 'Campo de Marte · al pie de la torre', mapa: sitio(48.86, 2.35), bioma: 'parque',
        // El Campo de Marte hecho en Blender (herramientas/blender/lugar_paris.py):
        // el paseo de gravilla entre los céspedes, los castaños y la torre al
        // fondo, de día. La torre va dentro del modelo.
        rata: true,                                  // la única ciudad con rata (ambient.js)
        escenario: 'parisMarte', palomas: true, suelo: 'tierra', tonoSuelo: 0xc4b79c, hitos: [],
        // Salen del túnel de debajo de la torre: nacen dentro de la boca, bajo
        // el suelo, y suben por la rampa (el `hueco` de parisMarte).
        entrada: { z: -127, fondo: 3 },
        fondo: { hora: 'dia', cielo: 0x8fc0ee, niebla: 0xd3e2ee, nieblaCerca: 260, nieblaLejos: 1900 },
        sinNubes: true,
        resumen: 'El primer jefe. Le llaman LA MADRE.',
        parte: ['Todo lo que hemos visto en Francia salió de algo que vive debajo de la ciudad.',
          'Detrás de la horda viene algo que nadie ha visto entero. La llaman LA MADRE porque nadie supo llamarla de otra forma.'],
        cierre: 'La MADRE cayó. Debajo había un túnel que baja. Esto no era el nido: era una puerta.',
        waves: OLEADAS.madre
      }
    ]
  },
  {
    nombre: 'Italia',
    etq: [2, -6, 'start'],
    bioma: 'volcanico',
    mapa: sitio(42.5, 12.6),
    intro: [
      'Aquí bajaron pronto y bajaron muchos. Nápoles se vació en cuatro días y nadie de fuera vio cómo.',
      'Los túneles de París siguen hacia el sur. Todo apunta a que se juntan en algún punto bajo los Apeninos.'
    ],
    cierre: 'Bajo Milán, el túnel sigue. Hacia el este. Hacia el mar.',
    misiones: [
      {
        name: 'Nápoles', llegada: 'napoles', lugar: 'Lungomare · Castel dell\'Ovo', mapa: sitio(40.85, 14.26), bioma: 'mediterraneo',
        // El paseo marítimo hecho en Blender (herramientas/blender/lugar_napoles.py):
        // el Castel dell'Ovo en su islote y el Vesubio al otro lado de la bahía, de
        // día. Los alienz llegan en nave, como siempre.
        escenario: 'napolesLungomare', suelo: 'losas', tonoSuelo: 0x9a958e, hitos: [],
        fondo: { hora: 'dia', cielo: 0x8fc0ee, niebla: 0xd3e2ee, nieblaCerca: 200, nieblaLejos: 1200 },
        sinNubes: true,
        resumen: 'Todo llega deprisa. Lo que dispara lento no llega a tiempo.',
        parte: ['La ciudad se vació en cuatro días. En el anillo todo llega deprisa.',
          'Lo que dispara lento no llega a tiempo.'],
        cierre: 'Ya no bajan hacia la ciudad: bajan hacia NOSOTROS. Saben que venimos.',
        waves: OLEADAS.contraflujo
      },
      {
        name: 'Roma', llegada: 'roma', lugar: 'Dentro del Coliseo', mapa: sitio(41.90, 12.50), bioma: 'mediterraneo',
        // El Coliseo por dentro, como está hoy, hecho en Blender
        // (herramientas/blender/lugar_roma.py): la tarima sobre el hipogeo, de día.
        fauna: 'gato',                               // su animal (systems/fauna.js)
        escenario: 'romaColiseo', suelo: 'losas', tonoSuelo: 0x86705a, hitos: [],
        // Las columnas caídas del medio (las mismas del guion de Blender): los
        // alienz las rodean.
        ruina: { x: 0, z: -32, radio: 4.4 },
        // Salen del túnel de la puerta del fondo: nacen dentro, a oscuras, y
        // vienen deprisa hasta la boca (z = -63,5).
        entrada: { z: -86, fondo: 6 },
        fondo: { hora: 'dia', cielo: 0x8fc0ee, niebla: 0xd3e2ee, nieblaCerca: 140, nieblaLejos: 460 },
        sinNubes: true,
        resumen: 'Escupen desde lejos y el caparazón devuelve las balas.',
        parte: ['Han instalado algo dentro del Coliseo. Desde el aire, Halcón ve la luz verde saliendo por los arcos.',
          'Los guardias de la arena vienen acorazados y en fila.'],
        cierre: 'En la arena no había nadie. Solo filas de capullos vacíos, abiertos desde dentro.',
        waves: OLEADAS.colmena
      },
      {
        name: 'Milán', lugar: 'Piazza del Duomo', mapa: sitio(45.46, 9.19), bioma: 'mediterraneo',
        // La plaza hecha en Blender (herramientas/blender/lugar_milan.py): el arco de
        // la Galleria al fondo, el Duomo a la derecha a lo largo del campo y los
        // pórticos en la línea de la Galleria.
        // Sin monumento aparte: el Duomo viene en el modelo.
        escenario: 'milanDuomo', suelo: 'losas', tonoSuelo: 0x8e8983, hitos: [],
        // Salen de la galería, por debajo del arco: nacen al fondo de ella, entre
        // z = -120 y -130, donde la niebla ya los tapa (en el eje cierra del todo
        // a -140), y la cara del arco está en -40. Hasta -105 vienen a cuatro
        // veces su paso y van frenando hasta el suyo a -68, antes de verse bien.
        // Sin nave.
        entrada: { z: -120, fondo: 10 },
        // Sin pájaros ni nubes: la bandada, los buitres y las nubes, que vuelan
        // bajas, cruzaban por dentro del Duomo y de la Galleria.
        sinPajaros: true, sinNubes: true,
        // Al anochecer, como en las fotos de la plaza: el cielo azul arriba, rosa
        // en el horizonte, y los escaparates de la galería encendidos.
        // Desde el 17/10, «un poco más apocalíptico»: el mismo atardecer, pero bajo
        // el humo, más pardo, y con el sol naranja sobre soldados y alienz.
        fondo: { hora: 'ocaso', cielo: 0x6e6a7c, niebla: 0xb8927c, cupula: [0x34384c, 0xc8865c], sol: 0xffb07a },
        resumen: 'Formas nuevas. Aquí prueban cosas.',
        parte: ['Milán era su laboratorio de diseño. Lo que funcionaba aquí lo copiaban en el resto de Europa.',
          'Aquí probaban lo nuevo: espera formas que todavía no has visto.'],
        cierre: 'Quemamos los planos. El Estado Mayor pregunta por radio por qué no se los guardamos.',
        // Isidro, después de jugarla: «el nivel es muy fácil, haz las hordas más
        // largas, pero solo en este mapa». La misma tabla con cada horda de 1,75
        // veces más bichos y saliendo algo más seguidos.
        waves: OLEADAS.formas
      }
    ]
  },
  {
    nombre: 'Grecia',
    etq: [6, 7, 'start'],
    bioma: 'egeo',
    mapa: sitio(39.0, 22.0),
    intro: [
      'El túnel sale al mar en el Pireo. Grecia fue su puerto de salida hacia África.',
      'Por aquí pasaron barcos enteros de gente dormida. Los registros de la capitanía siguen en la oficina, con las fechas.'
    ],
    cierre: 'Los registros acaban en una fecha: la del último barco. Iba a Alejandría.',
    misiones: [
      {
        name: 'Atenas', llegada: 'atenas', lugar: 'Acrópolis · frente al Partenón', mapa: sitio(37.94, 23.65),
        // Arriba, en la roca, hecho en Blender (herramientas/blender/lugar_atenas.py):
        // el Partenón de frente al fondo, las Cariátides a la izquierda, al atardecer.
        escenario: 'atenasAcropolis', suelo: 'losas', tonoSuelo: 0xb39c82, hitos: [],
        // Salen del Partenón: nacen dentro, sobre el pozo, y vienen deprisa hasta
        // el pórtico. Las columnas del centro (las mismas del guion de Blender,
        // las dos filas) las esquivan. 11/12: el Partenón a su tamaño; los ejes
        // a 4,3 m, y los alienz pasan por los huecos de x = 0 y ±4,3.
        entrada: { z: -94, fondo: 6 },
        columnas: [-6.435, -2.145, 2.145, 6.435].flatMap(x => [{ x, z: -63.36, radio: 1.8 }, { x, z: -67.93, radio: 1.8 }]),
        // `cupula`: el cielo de la partida, del mismo atardecer que el del vuelo;
        // `sol`: la luz naranja sobre soldados y alienz.
        fondo: { hora: 'ocaso', cielo: 0xd9a898, niebla: 0xdcae9e, nieblaCerca: 300, nieblaLejos: 4000, cupula: [0x6f7fb4, 0xe8a894], sol: 0xffc890 },
        sinNubes: true,
        resumen: 'Saltan por encima de las barreras, y el caparazón devuelve las balas.',
        parte: ['El templo está lleno. No de cuerpos: de estructura.',
          'Ya no fabrican en serie: cada forma sale con su oficio aprendido.'],
        cierre: 'Encontramos la primera cámara de cría intacta. Tibia, y con sitio para muchas más de las que hemos matado.',
        waves: OLEADAS.colmena
      },
      {
        name: 'Salónica', llegada: 'salonica', lugar: 'Paseo de Nikis · la Torre Blanca', mapa: sitio(40.64, 22.94),
        // El paseo marítimo hecho en Blender (herramientas/blender/lugar_salonica.py):
        // el mar a la derecha, los bloques de Nikis a la izquierda y la Torre Blanca
        // al fondo, de día. Los alienz llegan en nave, como siempre.
        escenario: 'salonicaPaseo', suelo: 'losas', tonoSuelo: 0xbcb6a9, hitos: [],
        fondo: { hora: 'dia', cielo: 0x8fc0ee, niebla: 0xd3e2ee, nieblaCerca: 140, nieblaLejos: 460 },
        sinNubes: true,
        resumen: 'Todo llega deprisa por la costa.',
        parte: ['El puerto del norte sirvió de apoyo. Cuando Atenas cayó, todo lo que quedaba vino hacia aquí.',
          'Llegan en columna por la carretera de la costa.'],
        cierre: 'La columna se acabó. Detrás no venía nadie más, por primera vez.',
        waves: OLEADAS.contraflujo
      },
      {
        name: 'Heraclión', llegada: 'cnosos', lugar: 'Palacio de Cnosos · el patio central', mapa: sitio(35.34, 25.14),
        // El palacio hecho en Blender (herramientas/blender/lugar_cnosos.py): el patio
        // central por la mañana temprano, con la boca del laberinto al fondo.
        fauna: 'cabra',                               // su animal (systems/fauna.js)
        escenario: 'heraclionCnosos', suelo: 'losas', tonoSuelo: 0xb9a888, hitos: [],
        // Salen del laberinto: nacen dentro de la puerta, a oscuras, y suben la rampa
        // deprisa hasta el patio. LA MADRE también, por el centro.
        entrada: { z: -86, fondo: 6 },
        // `cupula` y `sol`: el cielo y la luz de primera hora, como en el vuelo.
        fondo: { hora: 'manana', cielo: 0xa9c6e6, niebla: 0xecd9c4, nieblaCerca: 150, nieblaLejos: 470, cupula: [0x86aede, 0xf6d8b6], sol: 0xffe3c0 },
        sinNubes: true,
        resumen: 'La base de la isla, y lo que la guarda.',
        parte: ['El nido de Creta está debajo del palacio. Si cae, cortamos el puente con África.',
          'Lo guarda algo grande. Lo hemos oído moverse ahí abajo.'],
        cierre: 'La base cae. El último barco que salió del Pireo sigue en el radar, parado frente a Egipto.',
        waves: OLEADAS.madre
      }
    ]
  },
  {
    nombre: 'Egipto',
    etq: [6, 2, 'start'],
    bioma: 'desierto',
    mapa: sitio(26.8, 30.8),
    intro: ['De Egipto salió todo lo que llegó al Mediterráneo. Los satélites llevan meses contando naves que se posan en la meseta de Gizeh.',
          'El barco del Pireo sigue parado frente a Alejandría. Nadie ha subido a mirar qué lleva.'],
    cierre: 'Bajo la meseta hay una sala más grande que las pirámides. En las paredes, un mapa del mundo con puntos encendidos. Y siete firmas que alguien intentó raspar.',
    misiones: [
      {
        name: 'Alejandría', llegada: 'alejandria', lugar: 'Fortaleza de Qaitbay · el espigón', mapa: sitio(31.20, 29.92), bioma: 'costa',
        // La fortaleza del puerto hecha en Blender (herramientas/blender/lugar_alejandria.py),
        // de día: el espigón, con el mar abierto a un lado y las barcas al otro.
        escenario: 'alejandriaQaitbay', suelo: 'losas', tonoSuelo: 0xcdbb96, hitos: [],
        // Salen de la fortaleza: nacen dentro de la torre, cruzan el patio deprisa y
        // pasan la puerta del muro en abanico cerrado (es estrecha); se abren después.
        entrada: { z: -89, fondo: 4, abanico: { ancho: 0.7, hasta: -65.4 } },
        fondo: { hora: 'dia', cielo: 0x8fc0ee, niebla: 0xd3e2ee, nieblaCerca: 140, nieblaLejos: 460 },
        sinNubes: true,
        resumen: 'Subimos al barco. De frente y en masa.',
        parte: ['El barco del Pireo lleva a bordo lo mismo que los contenedores de Valencia: gente dormida en literas.',
          'Los de la fortaleza salen todos a la vez para que no lleguemos.'],
        cierre: 'Había mil cuatrocientas personas en la bodega. Trescientas seguían vivas. Halcón las miró una por una: su hermano no estaba.',
        waves: OLEADAS.avanzadilla
      },
      {
        name: 'Luxor', llegada: 'luxor', lugar: 'Karnak · avenida de las esfinges', mapa: sitio(25.69, 32.64),
        // La avenida hecha en Blender (herramientas/blender/lugar_luxor.py): las dos
        // filas de esfinges y el pilono del templo al fondo, a mediodía.
        escenario: 'luxorEsfinges', suelo: 'arena', tonoSuelo: 0xd9c08f, hitos: [],
        // Salen del templo: nacen en el primer patio y cruzan el paso del pilono
        // (7,6 m) en abanico; desde el 11/12 el pilono es el de Karnak, a su tamaño.
        entrada: { z: -82, fondo: 6, abanico: { ancho: 1.2, hasta: -60 } },
        fondo: { hora: 'alto', cielo: 0x7fb6e6, niebla: 0xe9dcc0, nieblaCerca: 160, nieblaLejos: 560 },
        sinNubes: true,
        resumen: 'El valle está lleno de formas nuevas.',
        parte: ['El valle del Nilo es donde crían las formas del desierto. Aguantan el calor mejor que nosotros.',
          'Espera algo que no has visto en Europa.'],
        cierre: 'Las formas de aquí no se parecían a las de Europa. Se están adaptando a cada sitio.',
        waves: OLEADAS.formas
      },
      {
        name: 'El Cairo', llegada: 'gizeh', lugar: 'Gizeh · a los pies de la Esfinge', mapa: sitio(29.98, 31.13),
        // La Esfinge y la pirámide hechas en Blender (herramientas/blender/lugar_gizeh.py),
        // al atardecer, que es cuando la piedra tiene ese color.
        // `cupula` y `sol`: el cielo y la luz de esa hora, como en el vuelo.
        fondo: { hora: 'ocaso', cielo: 0xe9a367, niebla: 0xe4bb93, nieblaCerca: 260, nieblaLejos: 1500, cupula: [0x7d7fb0, 0xf2a878], sol: 0xffc890 },
        fauna: 'dromedario',                               // su animal (systems/fauna.js)
        escenario: 'gizehEsfinge', suelo: 'arena', tonoSuelo: 0xd8bf92, hitos: [],
        // Salen de debajo de la Esfinge: nacen en la sala de abajo, a oscuras, y suben
        // la rampa deprisa hasta el patio. LA MADRE también, por el centro.
        entrada: { z: -81, fondo: 6 },
        sinNubes: true,
        resumen: 'El campamento de la meseta, y lo que lo dirige.',
        parte: ['De aquí salió todo lo que pisó Europa. Las naves se posan en la meseta a la vista de las pirámides.',
          'Lo dirige una MADRE más grande que la de París. El Estado Mayor insiste en una cosa: la sala de abajo, intacta.'],
        cierre: 'La MADRE cayó. En el mapa de la sala hay un punto que brilla más que los otros: el Amazonas. El Estado Mayor pide fotos de las firmas antes que el parte de heridos.',
        waves: OLEADAS.madre
      }
    ]
  },
  {
    nombre: 'Nigeria',
    etq: [0, 10, 'middle'],
    bioma: 'sabana',
    mapa: sitio(9.5, 8.0),
    intro: ['El mapa de Gizeh tiene un punto encendido en Lagos. Es uno de los grandes: de ahí sale lo que baja por toda África.',
          'El puente de Lekki-Ikoyi es lo único que une lo que queda de la ciudad con el continente.'],
    // Nigeria se queda en un solo tramo (Isidro, 09/10: «solo deja el mapa de la ciudad más famosa y más poblada»).
    // Abuja y Kano salieron de la campaña; el cierre conserva el hilo que llevaba a la India.
    cierre: 'Por el puente salieron cuatro mil personas mientras la compañía contaba oleadas. El punto de Lagos se apaga en el mapa, y los que quedaban se fueron hacia el este.',
    misiones: [
      {
        name: 'Lagos', llegada: 'lagos', lugar: 'Puente de Lekki-Ikoyi · sobre la laguna', mapa: sitio(6.45, 3.39),
        // El puente atirantado hecho en Blender (herramientas/blender/lugar_lagos.py),
        // al atardecer con bruma. Los alienz llegan en nave, como siempre.
        // `cupula` y `sol`: el cielo y la luz de esa hora, como en el vuelo.
        fondo: { hora: 'ocaso', cielo: 0xe8a468, niebla: 0xe6b78c, nieblaCerca: 110, nieblaLejos: 430, cupula: [0x7d7fb0, 0xf2a878], sol: 0xffc890 },
        escenario: 'lagosPuente', suelo: 'losas', tonoSuelo: 0x5c5c60, hitos: [],
        sinNubes: true,
        resumen: 'Llegan deprisa. Hay que aguantar el puente.',
        parte: ['Si cae el puente, aquí no vuelve a entrar nadie.',
          'El Estado Mayor dice que aguantemos hasta que evacúen. No dice cuánto. Y algunos ya no vienen por arriba: cavan.'],
        cierre: 'El puente sigue en pie. La primera columna de evacuados ya ha cruzado.',
        waves: OLEADAS.contraflujo
      }
    ]
  },
  {
    nombre: 'India',
    etq: [0, 10, 'middle'],
    bioma: 'monzon',
    mapa: sitio(21.5, 78.5),
    intro: [
      'Hacia el este: en el mapa de Gizeh, la India tiene tres puntos encendidos. Nunca habíamos visto tantos en un solo país.',
      'Aquí no hubo evacuación. Hubo millones de personas y los campamentos en medio.'
    ],
    cierre: 'Los tres puntos de la India se apagan. Queda uno en China, más grande que todos los que hemos visto.',
    misiones: [
      {
        name: 'Bombay', llegada: 'bombay', lugar: 'Puerta de la India · el muelle', mapa: sitio(19.08, 72.88),
        // La explanada hecha en Blender (herramientas/blender/lugar_bombay.py), de día.
        // Desembarcan detrás del arco y lo cruzan en abanico cerrado (6 m de luz); se
        // abren al salir a la explanada.
        fondo: { hora: 'dia', cielo: 0x8fc0ee, niebla: 0xdbe3e4, nieblaCerca: 140, nieblaLejos: 460 },
        escenario: 'bombayPuerta', suelo: 'losas', tonoSuelo: 0x9c958a, hitos: [],
        // 11/12: la Puerta a su tamaño (arco de 12 m) y el muelle detrás, más atrás.
        entrada: { z: -96, fondo: 5, abanico: { ancho: 1.5, hasta: -64.5 } },
        sinNubes: true,
        resumen: 'Otra vez de frente, pero nada de esto es como en Tarragona.',
        parte: ['Catorce millones de personas y un campamento en medio.',
          'Vuelven a venir de frente, en masa. La diferencia es cuántos son y lo que aguanta cada uno.'],
        cierre: 'La cuenta del día pasa de mil. El búnker deja de pedirnos el número.',
        waves: OLEADAS.avanzadilla
      },
      {
        // Era Delhi (el Rajpath). Isidro eligió el Taj Mahal, que está en Agra.
        name: 'Agra', llegada: 'agra', lugar: 'Taj Mahal · el jardín', mapa: sitio(27.17, 78.04),
        // Hecho en Blender (herramientas/blender/lugar_agra.py), al amanecer con bruma
        // rosada. Desde el 11/12 el Taj va a su tamaño: salen por el gran arco (13 m),
        // cruzan el zócalo y se abren al bajar la escalinata.
        fondo: { hora: 'manana', cielo: 0xe7b9a8, niebla: 0xeecbc0, nieblaCerca: 200, nieblaLejos: 900, cupula: [0x8fa0d8, 0xf3c0b0], sol: 0xffd9c4 },
        fauna: 'vaca',                               // su animal (systems/fauna.js)
        escenario: 'agraTaj', suelo: 'losas', tonoSuelo: 0xc08468, hitos: [],
        entrada: { z: -114, fondo: 3, abanico: { ancho: 1.0, hasta: -86 } },
        sinNubes: true,
        resumen: 'Se curan, se blindan, y son muchos.',
        parte: ['El campamento está montado dentro del Taj Mahal. El jardín es la única entrada.',
          'Los que guardan el mausoleo se cosen entre ellos.'],
        cierre: 'El jardín es nuestro. Dentro del mausoleo, por primera vez en dos años, no se oye nada.',
        waves: OLEADAS.colmena
      },
      {
        name: 'Calcuta', llegada: 'calcuta', lugar: 'Victoria Memorial · el jardín', mapa: sitio(22.57, 88.36),
        // Hecho en Blender (herramientas/blender/lugar_calcuta.py): una tarde de monzón,
        // con el cielo gris y los charcos. Los alienz llegan en nave.
        fondo: { hora: 'dia', cielo: 0xa9b4bd, niebla: 0xc6cdd0, nieblaCerca: 180, nieblaLejos: 600, cupula: [0x6f7b88, 0xc9ced0], sol: 0xfff0dc },
        escenario: 'calcutaMemorial', suelo: 'losas', tonoSuelo: 0xcba88a, hitos: [],
        sinNubes: true,
        resumen: 'La MADRE del delta.',
        parte: ['El delta del Ganges es donde bajaron las primeras naves de Asia.',
          'Lo que dirige esto lleva aquí más tiempo que nadie.'],
        cierre: 'La MADRE del delta era más vieja que las otras. Tenía cicatrices de bala de un calibre que no usa nadie de la compañía.',
        waves: OLEADAS.madre
      }
    ]
  },
  {
    nombre: 'China',
    etq: [6, 2, 'start'],
    bioma: 'karstico',
    mapa: sitio(33.0, 106.0),
    intro: ['El campamento más grande del mapa está en Chongqing. No es el que más brilla, pero es el que más produce.',
          'No fabrican soldados para tomar la ciudad: la ciudad ya es suya. Fabrican para exportar.'],
    cierre: 'Chongqing se apaga. Las naves siguen llegando igual. No las estábamos frenando: las estábamos entreteniendo.',
    misiones: [
      {
        name: 'Shanghái', llegada: 'shanghai', lugar: 'Jardín Yuyuan · la casa de té del lago', mapa: sitio(31.23, 121.47), bioma: 'monzon',
        // Hecho en Blender (herramientas/blender/lugar_shanghai.py): el estanque del
        // Yuyuan al anochecer, con los farolillos encendidos y Pudong detrás.
        fondo: { hora: 'ocaso', cielo: 0x8a6f9e, niebla: 0x9a82a8, nieblaCerca: 130, nieblaLejos: 450, cupula: [0x2b2f66, 0xd98a8c], sol: 0xffc0a6 },
        escenario: 'shanghaiYuyuan', suelo: 'losas', tonoSuelo: 0x8e8c90, hitos: [],
        sinNubes: true,
        resumen: 'Formas nuevas en la costa.',
        parte: ['El puerto de Shanghái recibía lo que salía de Chongqing río abajo.',
          'Aquí llegan las formas terminadas. Espera cosas que no has visto.'],
        cierre: 'Río arriba se ve la luz de Chongqing desde aquí. De noche ilumina las nubes.',
        waves: OLEADAS.formas
      },
      {
        name: 'Pekín', llegada: 'pekin', lugar: 'Gran Muralla · Badaling', mapa: sitio(40.36, 116.02), bioma: 'mediterraneo',
        // La muralla hecha en Blender (herramientas/blender/lugar_pekin.py), de día, en
        // otoño. Salen de la torre: la puerta mide 3 m, así que la cruzan en abanico.
        fondo: { hora: 'dia', cielo: 0x86b8ee, niebla: 0xcfdcea, nieblaCerca: 160, nieblaLejos: 520 },
        escenario: 'pekinMuralla', suelo: 'losas', tonoSuelo: 0xb2aa9c, hitos: [],
        entrada: { z: -77, fondo: 3, abanico: { ancho: 0.55, hasta: -66 } },
        sinNubes: true,
        resumen: 'Llegan deprisa por la muralla.',
        parte: ['El búnker de Pekín es el más grande del mundo. Su entrada de emergencia está en la montaña, al pie de la Gran Muralla.',
          'Todo lo que hay en la zona viene por el camino de ronda, de torre en torre, y viene deprisa.'],
        cierre: 'La trampilla se abre y salen once mil personas. Los soldados de la puerta llevan balas del mismo calibre que las cicatrices de Calcuta. Nadie nos explica por qué.',
        waves: OLEADAS.contraflujo
      },
      {
        name: 'Chongqing', llegada: 'chongqing', lugar: 'Hongyadong · el paseo del Jialing', mapa: sitio(29.56, 106.55),
        // Hecho en Blender (herramientas/blender/lugar_chongqing.py): de noche, que es
        // cuando Hongyadong se enciende. Los alienz llegan en nave.
        fondo: { hora: 'noche', cielo: 0x141228, niebla: 0x2a2036, nieblaCerca: 130, nieblaLejos: 460, ambiente: 0x2c2630, cupula: [0x060818, 0x3a2440], sol: 0xffd0a0 },
        fauna: 'panda',                               // su animal (systems/fauna.js)
        escenario: 'chongqingHongya', suelo: 'losas', tonoSuelo: 0x55545c, hitos: [],
        sinNubes: true,
        resumen: 'El campamento más grande del mundo.',
        parte: ['Todas las formas a la vez, desde las torres del río.',
          'El Estado Mayor ordena marcar la cría y retirarse. Si cae, cae la mitad de lo que tienen en Asia.'],
        cierre: 'Reventamos la cría, contra la orden. La luz de las nubes se apaga, y por primera vez se ven las estrellas sobre la ciudad.',
        waves: OLEADAS.todas
      }
    ]
  },
  {
    nombre: 'Rusia',
    bioma: 'taiga',
    mapa: sitio(58.0, 95.0),
    intro: ['Lo que escapó de Chongqing se fue al norte, al frío, donde nadie iba a seguirles.',
          'El frío no les hace nada. A nosotros sí. Y desde Chongqing, el Estado Mayor ya no nos manda munición de sobra.'],
    cierre: 'En Moscú encontramos sus señales. No iban hacia arriba: iban hacia el otro lado del estrecho. Hacia América.',
    misiones: [
      {
        name: 'Vladivostok', llegada: 'vladivostok', lugar: 'Puente de Zolotói · vano este', mapa: sitio(43.12, 131.89), suelo: 'nieve', tonoSuelo: 0xdfe3ea, hitos: [],
        // Hecho en Blender el 19/10 (herramientas/blender/lugar_vladivostok.py).
        // Isidro eligió: encima del puente, día de invierno con nieve, los alienz
        // a pie desde el otro lado saliendo de la niebla y llegada larga. La
        // niebla cierra pronto (ventisca): a z = -120, donde nacen, ya no se ve.
        fondo: { hora: 'dia', cielo: 0xc9cfd6, niebla: 0xd9dde2, nieblaCerca: 70, nieblaLejos: 175, cupula: [0x8f9aab, 0xe6e7e8], sol: 0xfff0e0 },
        // Aquí no se juega AL LADO del puente: se juega encima. El escenario se
        // come el paisaje y cierra los carriles de fuera, así que el campo queda
        // en tres carriles en vez de cinco.
        escenario: 'vladivostokPuente',
        entrada: { z: -120, fondo: 10 },
        sinNubes: true,
        resumen: 'Deprisa, y a cuarenta bajo cero.',
        parte: ['Llegan deprisa por el puente. Con la mitad de tu cuerpo dormido de frío.',
          'En el puente no hay dónde esconderse: o los paras en el vano, o no los paras.'],
        cierre: 'Aguantamos el vano. Tres de los nuestros no bajaron del puente.',
        waves: OLEADAS.contraflujo
      },
      {
        name: 'Novosibirsk', llegada: 'novosibirsk', lugar: 'Siberia · sobre el río Obi helado', mapa: sitio(55.03, 82.92),
        // Hecho en Blender (herramientas/blender/lugar_novosibirsk.py): encima del puente
        // de Bugrinski, al amanecer. Suben del río helado por un tronco de resina que
        // revienta el tablero. (Hasta el 02/01/2027 se jugó abajo, en el hielo, y de noche;
        // Isidro: «el combate era mejor en el puente».)
        fondo: { hora: 'dia', cielo: 0xb7c3e0, niebla: 0xc9bdd2, nieblaCerca: 220, nieblaLejos: 2200, cupula: [0x7397d2, 0xf0cdc8], sol: 0xffdcc2 },
        escenario: 'novosibirskObi', suelo: 'nieve', tonoSuelo: 0xcfdcea, hitos: [],
        entrada: { z: -81, fondo: 5 },
        sinNubes: true,
        resumen: 'Se curan en el hielo.',
        parte: ['El centro de Siberia. Aquí se refugiaron los que huyeron de China.',
          'Las que remiendan a las demás van detrás, donde no llegan las balas.'],
        cierre: 'El río está helado. Debajo del hielo se ven formas quietas, esperando la primavera.',
        waves: OLEADAS.colmena
      },
      {
        name: 'Moscú', llegada: 'moscu', lugar: 'Plaza Roja · San Basilio', mapa: sitio(55.76, 37.62),
        // Hecho en Blender (herramientas/blender/lugar_moscu.py): la plaza nevada, de
        // día, con el sol bajo. Salen de debajo de la catedral: nacen abajo, a oscuras,
        // y suben la rampa. LA MADRE también.
        fondo: { hora: 'dia', cielo: 0xb9cfe6, niebla: 0xdfe6ee, nieblaCerca: 140, nieblaLejos: 460, cupula: [0x7fa4d8, 0xf0dccb], sol: 0xffe6c8 },
        escenario: 'moscuPlaza', suelo: 'nieve', tonoSuelo: 0xdfe3ea, hitos: [],
        entrada: { z: -81, fondo: 6 },
        sinNubes: true,
        resumen: 'La MADRE del norte.',
        parte: ['La señal que emiten sale de debajo del Kremlin.',
          'Lo que la emite es una MADRE, y es la primera que no sale a pelear: espera.'],
        cierre: 'Cayó sin levantarse. La señal que emitía era una respuesta, y quien le hablaba desde América usaba un código del Estado Mayor.',
        waves: OLEADAS.madre
      }
    ]
  },
  {
    nombre: 'Estados Unidos',
    bioma: 'artico',
    mapa: sitio(45.0, -110.0),
    intro: [
      'La señal de Moscú respondía a algo en Alaska. El búnker del Ártico lleva cuatro meses sin contestar.',
      'Venimos a ver por qué, con la munición contada y sin extracción hasta que esto acabe.'
    ],
    cierre: 'Nueva York queda limpia. En la antena del portaaviones estaba el emisor que hablaba con Moscú. Apuntaba al sur. Desde hoy, la compañía deja de contestar al Estado Mayor.',
    misiones: [
      {
        name: 'Anchorage', llegada: 'anchorage', lugar: 'Seward Highway · ensenada de Turnagain', mapa: sitio(61.22, -149.90),
        // Hecho en Blender (herramientas/blender/lugar_anchorage.py): la carretera entre
        // el agua y la montaña, con el sol de medianoche. Los alienz llegan en nave.
        fondo: { hora: 'ocaso', cielo: 0xe6b27a, niebla: 0xe2c4a4, nieblaCerca: 160, nieblaLejos: 520, cupula: [0x6f86c0, 0xf6c088], sol: 0xffd09a },
        fauna: 'alce',                               // su animal (systems/fauna.js)
        escenario: 'anchorageSeward', suelo: 'losas', tonoSuelo: 0x8a8782, hitos: [],
        sinNubes: true,
        resumen: 'Se curan, se blindan, y no viene nadie a relevarte.',
        parte: ['El búnker del Ártico está debajo de la ensenada.',
          'Llevan caparazón, y detrás, quien se lo remienda.'],
        cierre: 'El búnker estaba vacío. Solo camas ordenadas con un nombre en cada una: el Estado Mayor sabía a quién iban a llevarse. En una pone el del hermano de Halcón.',
        waves: OLEADAS.colmena
      },
      {
        name: 'Seattle', llegada: 'seattle', lugar: 'Pike Place Market · la calle del mercado', mapa: sitio(47.61, -122.33), bioma: 'monzon',
        // Hecho en Blender (herramientas/blender/lugar_seattle.py): tarde de lluvia.
        // Suben del puerto por dentro del mercado y salen por la boca de la galería (6 m),
        // en abanico cerrado; se abren en la calle.
        fondo: { hora: 'dia', cielo: 0x8d98a4, niebla: 0xaab3ba, nieblaCerca: 110, nieblaLejos: 410, cupula: [0x5c6672, 0xb4bcc2], sol: 0xe6eef6 },
        escenario: 'seattlePike', suelo: 'losas', tonoSuelo: 0x6e443c, hitos: [],
        entrada: { z: -76, fondo: 3, abanico: { ancho: 0.9, hasta: -64.5 } },
        sinNubes: true,
        resumen: 'Formas nuevas bajo la lluvia.',
        parte: ['Llueve desde que llegamos. Las formas de aquí salen del agua del puerto.',
          'El agua los esconde hasta que pisan la calle: se les ve tarde.'],
        cierre: 'Salían del agua del puerto. Ya no les hace falta una nave para llegar.',
        waves: OLEADAS.formas
      },
      // (El tramo de la Quinta Avenida, frente al Empire State, salió de la campaña el
      // 10/10: Isidro, al ver el portaaviones, «elimina el del Empire State». Nueva
      // York queda en dos: Times Square y el portaaviones. Ver progreso.js, v5.)
      {
        name: 'Manhattan', llegada: 'timessquare', lugar: 'Times Square · de noche', mapa: sitio(40.758, -73.985), bioma: 'costa',
        // Hecho en Blender el 20/10 (herramientas/blender/lugar_timessquare.py).
        // De noche, que es cuando Times Square es Times Square: las pantallas dan
        // casi toda la luz (van horneadas). Los alienz suben del metro por la
        // calle hundida del fondo, sin nave.
        fondo: { hora: 'noche', cielo: 0x0b0a18, niebla: 0x1d1628, nieblaCerca: 120, nieblaLejos: 520, ambiente: 0x2a2232, cupula: [0x03040c, 0x3a2234], sol: 0xa8b4ff },
        escenario: 'nuevaYorkTimes', suelo: 'losas', tonoSuelo: 0x2a2a2e, hitos: [],
        entrada: { z: -81, fondo: 6 },
        sinNubes: true,
        resumen: 'De noche, con las pantallas encendidas.',
        parte: ['El emisor está en algún sitio de la isla. Entramos de noche por la plaza: las pantallas siguen dando las noticias de hace cuatro meses, a nadie.',
          'Con esa luz se les ve venir tarde: salen de la sombra ya encima.'],
        cierre: 'Las pantallas se apagaron una por una al cortar el cable. Debajo estaba el acceso al túnel que va a la bahía.',
        waves: OLEADAS.colmena
      },
      {
        name: 'Bahía de Nueva York', llegada: 'portaaviones', lugar: 'Cubierta del portaaviones · ante la Estatua', mapa: sitio(40.689, -74.045), bioma: 'costa',
        // Hecho en Blender (herramientas/blender/lugar_portaaviones.py, 10/10; antes
        // era la Isla de la Libertad): la cubierta de un portaaviones fondeado ante
        // la Estatua, con Manhattan y sus puentes al fondo, al atardecer. La niebla,
        // muy abierta: todo eso se ve jugando.
        fondo: { hora: 'ocaso', cielo: 0xe9a367, niebla: 0xe8b48e, nieblaCerca: 900, nieblaLejos: 15000, cupula: [0x5c66a8, 0xf4a86c], sol: 0xffc890 },
        escenario: 'nuevaYorkPortaaviones', suelo: 'losas', tonoSuelo: 0x45484c, hitos: [],
        sinNubes: true, aves: { color: 0xe8e6e0, sube: 5 },
        // Sin nave: nacen en el hangar, bajo la cubierta, y suben por el ascensor de
        // los aviones (la plataforma del fondo del pasillo, de z = -64 a -52). En el
        // hangar vienen deprisa, que ahí no se les ve.
        entrada: { z: -68, fondo: 6, prisa: { desde: -76, hasta: -52, por: 3 }, ascensor: { x: 7.6, zFondo: -64, zBorde: -52, hondo: 6.5, cabe: 12, espera: 1.4, sube: 2.3, baja: 1.5 } },
        resumen: 'Todas las formas y dos MADRES.',
        parte: ['El portaaviones lleva semanas fondeado frente a la Estatua, sin una luz. Lo que guarda en el hangar ya no son aviones.',
          'Suben por el ascensor de la cubierta: todas las formas a la vez, y al final vienen dos.'],
        cierre: 'Las dos cayeron sobre la cubierta. Por la radio del barco entra la voz del Estado Mayor: «Retiraos y no toquéis la antena». La tocamos.',
        waves: OLEADAS.todas
      }
    ]
  },
  {
    nombre: 'México',
    etq: [0, 10, 'middle'],
    bioma: 'altiplano',
    mapa: sitio(23.0, -102.0),
    intro: [
      'La voz de Nueva York venía de México. El altiplano es su última gran base antes del Amazonas.',
      'El Paseo de la Reforma baja recto hasta el centro de la capital, y la han convertido en su avenida.'
    ],
    cierre: 'México queda limpio. El mensaje de la última MADRE no iba para nosotros: iba para los siete que firmaron en Gizeh.',
    misiones: [
      {
        name: 'Monterrey', llegada: 'monterrey', lugar: 'Macroplaza · el Faro del Comercio', mapa: sitio(25.69, -100.32),
        // Hecho en Blender (herramientas/blender/lugar_monterrey.py): al amanecer, con el
        // Cerro de la Silla en la llegada. Los alienz llegan en nave.
        fondo: { hora: 'manana', cielo: 0xe8b796, niebla: 0xecccb4, nieblaCerca: 150, nieblaLejos: 480, cupula: [0x86a0dc, 0xf6c8a0], sol: 0xffdcb8 },
        escenario: 'monterreyMacroplaza', suelo: 'losas', tonoSuelo: 0xd6ccba, hitos: [],
        sinNubes: true,
        resumen: 'Llegan deprisa desde la frontera.',
        parte: ['Lo que huyó de Estados Unidos entró por aquí.',
          'Llegan deprisa por la carretera del norte.'],
        cierre: 'La frontera queda cerrada. Lo que quedaba al otro lado ya no puede bajar.',
        waves: OLEADAS.contraflujo
      },
      {
        name: 'Guadalajara', llegada: 'guadalajara', lugar: 'Plaza de Armas · frente a la catedral', mapa: sitio(20.66, -103.35),
        // Hecho en Blender (herramientas/blender/lugar_guadalajara.py): a media tarde.
        // Salen de la catedral: la puerta mide 2,4 m, así que la cruzan en abanico.
        fondo: { hora: 'dia', cielo: 0x9cc0e6, niebla: 0xe2dccb, nieblaCerca: 140, nieblaLejos: 460, cupula: [0x6f9cd8, 0xf0dcb8], sol: 0xffe4b8 },
        escenario: 'guadalajaraCatedral', suelo: 'losas', tonoSuelo: 0xd2c0ac, hitos: [],
        entrada: { z: -79, fondo: 2.5, abanico: { ancho: 0.36, hasta: -66 } },
        sinNubes: true,
        resumen: 'Se curan y se blindan.',
        parte: ['La ciudad es su taller: aquí reparan lo que les rompemos.',
          'Aquí todos llevan los puntos recién dados.'],
        cierre: 'Quemamos las salas de reparación. El Estado Mayor había ordenado lo contrario. Desde hoy, las órdenes las da Halcón.',
        waves: OLEADAS.colmena
      },
      {
        name: 'Ciudad de México', llegada: 'cdmx', lugar: 'Paseo de la Reforma · glorieta del Ángel', mapa: sitio(19.43, -99.13),
        // Hecho en Blender (herramientas/blender/lugar_cdmx.py): de día, en primavera, con
        // las jacarandas en flor. LA MADRE y los suyos llegan en nave.
        fondo: { hora: 'dia', cielo: 0x8fbdee, niebla: 0xd6dde6, nieblaCerca: 180, nieblaLejos: 520 },
        escenario: 'cdmxReforma', suelo: 'losas', tonoSuelo: 0x8e8c8a, hitos: [],
        sinNubes: true,
        resumen: 'La MADRE del altiplano.',
        parte: ['Veinte kilómetros de campamento a lo largo de la calzada.',
          'Al fondo espera otra MADRE, y esta no se esconde: viene a por nosotros.'],
        cierre: 'Cayó. Antes mandó un mensaje hacia el sur. Lo hemos traducido a medias: «Vamos a cobrar lo que falta».',
        waves: OLEADAS.madre
      }
    ]
  },
  {
    nombre: 'República Dominicana',
    etq: [0, 10, 'middle'],
    bioma: 'caribe',
    mapa: sitio(18.8, -70.2),
    intro: [
      'Lo que mandó la MADRE de México no fue directo al Amazonas: hizo escala en el Caribe.',
      'Las playas de la isla se vaciaron en una semana. Desde el búnker de Santo Domingo llegan fotos de hamacas vacías y de un muelle nuevo que nadie construyó.'
    ],
    cierre: 'La isla queda limpia. Desde el búnker de Santo Domingo nos llega por fin la verdad, sin código: el Estado Mayor lo sabía todo desde el primer día.',
    misiones: [
      {
        name: 'Punta Cana', llegada: 'puntacana', lugar: 'Playa Bávaro · el muelle nuevo', mapa: sitio(18.58, -68.40),
        // Hecho en Blender (herramientas/blender/lugar_puntacana.py): a mediodía. Nacen en
        // el muelle alien del fondo (8 m de ancho) y bajan a la arena en abanico.
        fondo: { hora: 'dia', cielo: 0x6fc0f2, niebla: 0xd0ecf2, nieblaCerca: 170, nieblaLejos: 520 },
        escenario: 'puntaCanaBavaro', suelo: 'arena', tonoSuelo: 0xf2e6cc, hitos: [],
        entrada: { z: -86, fondo: 8, abanico: { ancho: 1.4, hasta: -63 } },
        sinNubes: true,
        resumen: 'Salen del mar y cruzan la arena.',
        parte: ['La playa de Bávaro era su muelle: las naves se posan junto al agua y la siembra sale andando por la arena.',
          'Aquí no hay carretera. Solo arena, palmeras y ellos.'],
        cierre: 'La arena queda limpia. Las hamacas siguen colgadas, esperando a alguien.',
        waves: OLEADAS.formas
      },
      {
        name: 'Santo Domingo', llegada: 'santodomingo', lugar: 'Plaza de España · Alcázar de Colón', mapa: sitio(18.47, -69.89),
        // Hecho en Blender (herramientas/blender/lugar_santodomingo.py): de noche, con el
        // Alcázar iluminado y la cruz de luz del Faro en el cielo. Llegan en nave.
        fondo: { hora: 'noche', cielo: 0x121428, niebla: 0x241f30, nieblaCerca: 130, nieblaLejos: 460, ambiente: 0x2c2830, cupula: [0x050818, 0x2a2440], sol: 0xffd0a0 },
        escenario: 'santoDomingoAlcazar', suelo: 'losas', tonoSuelo: 0x3a3630, hitos: [],
        sinNubes: true,
        resumen: 'Se curan entre ellos.',
        parte: ['La ciudad vieja es su enfermería del Caribe. Por la plaza del Alcázar bajan los que ya han cosido.',
          'Al fondo, el Faro a Colón proyecta su cruz de luz: la usan para guiar las naves que cruzan desde México.'],
        cierre: 'Apagamos el Faro. El cielo de la isla vuelve a estar a oscuras, y lo que venía del norte ya no sabe dónde posarse.',
        waves: OLEADAS.colmena
      },
      {
        name: 'Puerto Plata', llegada: 'puertoplata', lugar: 'Malecón · fortaleza de San Felipe', mapa: sitio(19.79, -70.69),
        // Hecho en Blender (herramientas/blender/lugar_puertoplata.py): al atardecer.
        // Suben del mar por la rampa del pie de la muralla. LA MADRE también.
        fondo: { hora: 'ocaso', cielo: 0xe9a367, niebla: 0xe4b98f, nieblaCerca: 150, nieblaLejos: 480, cupula: [0x7d7fb0, 0xf2a878], sol: 0xffc890 },
        escenario: 'puertoPlataFortaleza', suelo: 'losas', tonoSuelo: 0xd8c8ac, hitos: [],
        entrada: { z: -81, fondo: 5 },
        sinNubes: true,
        resumen: 'La MADRE del Caribe.',
        parte: ['El muelle nuevo está aquí, al pie de la vieja fortaleza. De aquí sale todo lo que cruza hacia el sur.',
          'Sobre la arena espera otra MADRE.'],
        cierre: 'El muelle arde. Lo último que zarpó iba camino del Amazonas, y nosotros vamos detrás.',
        waves: OLEADAS.madre
      }
    ]
  },
  {
    nombre: 'Brasil',
    etq: [6, 2, 'start'],
    bioma: 'selva',
    mapa: sitio(-10.0, -52.0),
    intro: [
      'El punto más brillante del mapa de Gizeh está en el Amazonas. Aquí es donde bajaron primero, hace años, cuando todavía nadie miraba.',
      'De aquí salieron los camiones que se llevaban gente sin que constara en ninguna parte. Aquí empezó todo, y aquí se acaba.'
    ],
    cierre: 'La última sala se apaga. Halcón entrega a la prensa todo lo que hemos encontrado, y los búnkeres abren uno a uno. El del Estado Mayor, no.',
    misiones: [
      {
        name: 'Río de Janeiro', llegada: 'rio', lugar: 'Corcovado · a los pies del Cristo', mapa: sitio(-22.95, -43.21), bioma: 'costa',
        // Hecho en Blender (herramientas/blender/lugar_rio.py): el mirador del Corcovado,
        // por la mañana, con la ciudad y la bahía abajo. Los alienz llegan en nave.
        // La niebla, muy abierta: la bahía y las sierras del fondo están a kilómetros
        // y se ven jugando.
        fondo: { hora: 'dia', cielo: 0x7cbcf2, niebla: 0xcfe2f0, nieblaCerca: 600, nieblaLejos: 13000, cupula: [0x2f6fd0, 0xbfe0f6] },
        escenario: 'rioCorcovado', suelo: 'losas', tonoSuelo: 0xb8b4ac, hitos: [],
        sinNubes: true,
        // Sin nodriza ni cápsulas (cruzaban la estatua y caían en el vacío), y los
        // exploradores por los costados, bajo los brazos del Cristo.
        naves: { nodriza: false, capsulas: false, exploradores: [8.8, 10.4], lados: [-1], techo: 18 },
        // Con la cámara más baja de este mapa se ve más cielo: la nave entra desde más arriba.
        alturaNave: 24,
        resumen: 'La puerta del continente, y formas que no hemos visto.',
        parte: ['Entramos por la costa. Lo que guarda la entrada al continente se ha subido al mirador, a los pies del Cristo.',
          'Aquí tienen lo mejor que han hecho: cada forma, en su versión más dura.'],
        cierre: 'Las formas de aquí eran perfectas. Esto era el final del experimento, no el principio.',
        waves: OLEADAS.formas
      },
      {
        // Interlagos, hecho en Blender el 20/10 (herramientas/blender/lugar_interlagos.py):
        // la recta de meta al atardecer. El muro de boxes se mete por la derecha,
        // así que aquí el campo baja a cuatro carriles, y de forma asimétrica.
        // Los alienz vienen andando por la pista desde el fondo, saliendo de la
        // calima de la ciudad (la niebla cierra al empezar: `sinFondo` en la llegada).
        name: 'São Paulo', llegada: 'interlagos', lugar: 'Interlagos · recta de meta', mapa: sitio(-23.70, -46.70), escenario: 'saoPauloInterlagos', bioma: 'monzon',
        fondo: { hora: 'ocaso', cielo: 0xe6a47c, niebla: 0xd9a888, nieblaCerca: 80, nieblaLejos: 185, cupula: [0x4a5c9a, 0xf2a876], sol: 0xffc28a },
        suelo: 'losas', tonoSuelo: 0x3c3c3e, hitos: [],
        entrada: { z: -120, fondo: 10 },
        sinNubes: true,
        resumen: 'Se curan, y son todos.',
        parte: ['La ciudad más grande del sur es su último hospital.',
          'Todo lo que les queda protege el camino hacia el Amazonas.'],
        cierre: 'El camino al norte queda abierto. Río arriba, el Amazonas.',
        waves: OLEADAS.colmena
      },
      {
        name: 'Manaos', llegada: 'manaos', lugar: 'Plaza São Sebastião · frente al Teatro Amazonas', mapa: sitio(-3.12, -60.02),
        // Hecho en Blender (herramientas/blender/lugar_manaos.py): al atardecer, con el
        // último sol entrando por debajo de una tormenta. Llegan en nave.
        fondo: { hora: 'ocaso', cielo: 0x8a7a80, niebla: 0xc79a80, nieblaCerca: 260, nieblaLejos: 3000, cupula: [0x3d4766, 0xfbbb80], sol: 0xffc690 },
        fauna: 'capibara',                               // su animal (systems/fauna.js)
        escenario: 'manaosTeatro', suelo: 'losas', tonoSuelo: 0x8a8880, hitos: [],
        sinNubes: true,
        resumen: 'Todo a la vez, y al final no viene una MADRE: vienen dos.',
        parte: ['No queda nadie detrás de nosotros y no hay otro sitio al que ir.',
          'Bajarán todas las formas a la vez. Y al final, las dos últimas MADRES.'],
        cierre: 'Las dos MADRES caen. En las cámaras del Amazonas hay miles de dormidos, y entre ellos Halcón encuentra a su hermano. Respira.',
        waves: OLEADAS.todas
      }
    ]
  }
]

// --- la lista plana de misiones ---------------------------------------------
//
// El juego —empezar una partida, guardar el progreso, la pantalla de victoria—
// habla en índices de misión, del 0 en adelante, y no tiene por qué saber de países.
// Se aplana aquí, y cada misión se lleva lo que necesita de su país.

const TOTAL = PAISES.reduce((n, p) => n + p.misiones.length, 0)

export const DESTINOS = []
PAISES.forEach((pais, ip) => {
  pais.primera = DESTINOS.length
  pais.misiones.forEach((m, im) => {
    const i = DESTINOS.length
    const tabla = NOMBRE_TABLA.get(m.waves)
    const avance = i / (TOTAL - 1)
    const lejos = m.entrada && !m.entrada.ascensor ? lejania(m.entrada.z) : 0
    let waves = oleadasDe(m.waves, ip, avance)
    if (lejos > 0) waves = engordar(waves, 1 + CURVA.lejosMas * lejos)
    // Menos alienz en un tramo concreto (`menos`: la parte que se queda).
    if (m.menos) waves = engordar(waves, m.menos)
    DESTINOS.push({
      ...m,
      waves,
      tabla,
      ritmo: +(1 + CURVA.lejosRitmo * lejos).toFixed(3),
      pais: pais.nombre,
      paisIndice: ip,
      misionIndice: im,
      bioma: m.bioma ?? pais.bioma,
      // El peaje es del PAÍS: se paga al entrar, con la primera misión. Las
      // demás del mismo país ya exigen haber superado la anterior.
      // Dos estrellas por misión ya pasada: seis por país mientras todos tenían tres,
      // y lo justo ahora que Nigeria tiene una sola.
      estrellas: pais.primera * 2,
      // Lo que aguantan de más: en todo el tramo (`vida`) y por cada oleada que
      // pasa (`dureza`). Las dos salen de la curva de la campaña.
      vida: +entre(CURVA.vida, avance).toFixed(3),
      botin: +entre(CURVA.botin, avance).toFixed(3),
      dureza: +entre(CURVA.dureza, avance).toFixed(3)
    })
  })
  pais.ultima = DESTINOS.length - 1
})

export const paisDe = indice => PAISES[DESTINOS[indice]?.paisIndice ?? 0]
