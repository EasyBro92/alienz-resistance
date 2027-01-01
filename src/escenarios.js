// Tramos que se juegan DENTRO de algo.
//
// La queja de Isidro era que los mapas se sienten repetitivos: «en Vladivostok,
// en vez de jugar al lado del puente, sería mejor jugar en el propio puente».
// Tenía razón — el puente de Zolotói estaba ahí al lado, de adorno, mientras la
// partida pasaba en una carretera igual que las otras treinta y ocho.
//
// Un escenario no es un monumento más: sustituye TODO lo de alrededor. Se traga
// el arenal, la vegetación, las vallas y los cerros, y decide cuántos carriles
// quedan abiertos. En el puente se pelea en la calzada y las dos aceras quedan
// cerradas tras la barrera, así que el campo pasa de cinco carriles a tres.
//
// Desde el 20/10/2026 TODOS están hechos en Blender: aquí queda su ficha (qué
// modelo, cuántos carriles, dónde va la base, su hueco…).

import * as THREE from 'three'
import { LUGARES } from './ciudades.js'

// --- el puente de Zolotói -------------------------------------------------
//
// Hecho en Blender el 19/10/2026 (herramientas/blender/lugar_vladivostok.py):
// era uno de los tres tramos que seguían hechos de piezas aquí. Isidro eligió
// seguir jugando ENCIMA del puente, con los alienz llegando a pie desde el otro
// lado y saliendo de la niebla (`entrada` en la misión), en un día de invierno
// con nieve y con llegada larga. Las medidas que comparte con el guion: la
// calzada con las barreras en x = ±4,05 (tres carriles: los de fuera quedan
// enterrados en nieve), el pretil en ±7,6, las patas del pilono cercano en
// z = -26 pasando por fuera del tablero (x = ±9,7 a su altura), la bahía helada
// 40 m más abajo y la base alien en un nido de resina colgado por fuera del
// pretil izquierdo.
function vladivostokPuente () {
  const g = new THREE.Group()
  g.name = 'lugar:vladivostokPuente'
  Object.assign(g.userData, {
    modelo: 'lugar-vladivostok',
    modeloCiudad: 'lugar-vladivostok-ciudad',
    luz: 'lugar-vladivostok',
    carriles: 3,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 470,
    // La ventisca de donde salen: un banco al final del tablero (`bancoNiebla`).
    banco: { z: [-74, -130], ancho: 9, alto: 8, capas: 8, alfa: 0.3 },
    // Nieva (`nevada` en world.js): solo aquí, que es invierno de verdad.
    nieva: true,
    baseX: -12.6,
    baseZ: -44
  })
  return g
}

// --- el estadio --------------------------------------------------------------
//
// El Santiago Bernabéu nuevo y su barrio, hechos en Blender
// (herramientas/blender/lugar_madrid.py, 02/10/2026). Isidro: «rehazlo para que
// se vea ultra realista… tal como está me gusta, pero es muy, muy básico».
// Antes eran anillos de colores lisos montados aquí; ahora son dos modelos con
// texturas y con la LUZ DEL ATARDECER HORNEADA (mapas de luz y color de
// vértices): `lugar-madrid.glb` es el estadio, donde se juega, y
// `lugar-madrid-ciudad.glb` el barrio, que solo se enseña en el vuelo de llegada.
//
// Los números que comparten el guion y el juego: el césped va de x = ±12 y de
// z = 10 a -62, la línea de gol que defiendes cae en `FIELD.baseZ`, el hueco
// del techo va de x = ±24 y de z = 10 a -62, y la cubierta llega a y = 40,6
// (las vigas de la retráctil). Con ellos está trazado el vuelo (main.js).
function estadio () {
  const g = new THREE.Group()
  g.name = 'estadio'
  Object.assign(g.userData, {
    modelo: 'lugar-madrid',
    modeloCiudad: 'lugar-madrid-ciudad',
    // El prefijo de los mapas de luz: lugar-madrid-luzE.webp, -luzC y -luzG.
    luz: 'lugar-madrid',
    carriles: 5,
    // Bajo techo: el avión de los apoyos no se ve (las bombas caen igual).
    sinAvion: true,
    tapaElMundo: true,
    sinSombra: true,
    // El césped es el del modelo, con sus franjas de siega y sus rayas.
    sinCalzada: true
  })
  return g
}

// --- Interlagos -------------------------------------------------------------
//
// Hecho en Blender el 20/10/2026 (herramientas/blender/lugar_interlagos.py): era
// el último tramo que seguía hecho de piezas aquí. Isidro eligió el circuito
// como antes, pero de verdad: la recta de meta al atardecer, los alienz andando
// por la pista desde el fondo y llegada larga. El muro de boxes (x = 4,65 a 5,15)
// cierra el carril de la derecha, así que el campo es de CUATRO carriles y
// asimétrico, como antes (`carriles: 4` cierra el último). El pórtico del
// semáforo cruza a 14 m: por debajo pasa la línea de visión hasta la antena de
// la base, que va en la escapatoria de la izquierda.
function saoPauloInterlagos () {
  const g = new THREE.Group()
  g.name = 'lugar:saoPauloInterlagos'
  Object.assign(g.userData, {
    modelo: 'lugar-interlagos',
    modeloCiudad: 'lugar-interlagos-ciudad',
    luz: 'lugar-interlagos',
    carriles: 4,
    lineaMeta: true,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 470,
    // La calima de donde salen: un banco sobre la pista, al fondo.
    banco: { z: [-84, -135], ancho: 10, alto: 7, capas: 8, alfa: 0.22 },
    baseX: -14,
    baseZ: -44
  })
  return g
}

// Los treinta y ocho lugares de `ciudades.js` entran por aqui: para
// `world.ponerEscenario` son escenarios como el puente o el estadio, y no hay
// que tocar nada mas. Cada uno se construye la primera vez que se entra en su
// mision y se queda en cache.
// --- Milán, hecho en Blender --------------------------------------------------
//
// Isidro, 27/09/2026: «no me están gustando nada las distribuciones, los mapas
// ahora no son nada reconocibles. Recrea el mapa de Milán con el Duomo al lado
// derecho y que los enemigos vengan debajo del arco, que no vengan en naves...
// el mapa hazlo con Blender». Es el primero de los lugares que no sale de las
// piezas de `lugares.js` sino de un modelo: `herramientas/blender/lugar_milan.py`
// deja `public/models/lugar-milan.glb` y aquí solo se dice qué es cada cosa.
//
// El grupo va vacío: el modelo lo carga `world.ponerEscenario` al verlo en
// `modelo` y lo cuelga dentro cuando llega. Los números que hay aquí son los del
// guion de Blender, y si se retoca uno hay que retocar el otro:
//   · el arco de la Galleria, centrado en el eje, con la cara en z = -40; por él
//     salen los bichos (`entrada` en la misión de campana.js),
//   · el Duomo a la derecha, a lo largo del campo, con la fachada en x = 18
//     mirando a los carriles (centro en z = -12), como lo dibujó Isidro,
//   · los pórticos en la línea de la Galleria, a su izquierda (cara en z = -40).
function milanDuomo () {
  const g = new THREE.Group()
  g.name = 'lugar:milanDuomo'
  Object.assign(g.userData, {
    modelo: 'lugar-milan',
    // Desde el 17/10 con texturas y luz horneada (horneado.py), y la ciudad de
    // alrededor aparte, solo para la llegada. La distribución es la de siempre.
    modeloCiudad: 'lugar-milan-ciudad',
    luz: 'lugar-milan',
    // El humo de lo que arde: el tranvía, los coches y una ventana de los pórticos.
    humos: [[-13.4, -9, 2.2, 14], [12.6, -18, 1.6, 10], [-12.0, 9.4, 1.4, 9], [11.0, -33, 1.6, 11], [-11.2, -40, 2.4, 22, 24]],
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    // Se trata como un lugar (deja pasar los hitos, se vuela por su vista), pero
    // sin hitos: el Duomo ya viene en el modelo.
    conHitos: true,
    // La lastra con sus líneas blancas es el modelo: la calzada del juego, que va
    // por encima, la taparía.
    sinCalzada: true,
    // La torre a un lado, delante de los pórticos y fuera del paso de los bichos
    // (el pasillo acaba en x = 6,9 y el disco de la torre empieza en 7,6).
    // En (-10,5, -35,5): delante del ala izquierda de la Galleria (su cara está
    // en -40) y a la vista en el móvil, donde el borde del cuadro pasa por x ≈ 13.
    baseX: -10.5,
    baseZ: -35.5,
    altoVuelo: 40,
    // La llegada empieza mirando al Duomo —Isidro: «al principio de la partida
    // tiene que verse la cámara viendo al Duomo y luego se coloca en posición de
    // batalla»—, y DE FRENTE Y DE LEJOS, como en su foto: «queda más plano, o
    // sea un poco más alejado y más recto». Para que quepan sus 46 de ancho en
    // un móvil en vertical hay que irse a 120, y ahí la niebla del juego (que
    // cierra a 152) se lo comería: por eso el vuelo la abre (`niebla`) y la
    // devuelve a la suya mientras baja al campo. La cámara arranca en la plaza, a
    // la izquierda y a la altura del centro de la fachada, mirando a la derecha;
    // luego avanza, gira hacia el arco y se coloca en su sitio.
    vista: { desde: [-102, 13, -12], mira: [18, 26, -12], niebla: { cerca: 150, lejos: 330 } },
    foco: [[13, 0, -36], [82, 72, 12]]
  })
  return g
}

// Tarragona: la Platja del Miracle con el anfiteatro, hecha en Blender
// (herramientas/blender/lugar_tarragona.py; rehecha entera el 14/12). Se juega en la
// arena, con la curva de la bahía de verdad: el mar a la izquierda, con sus olas que
// rompen, y a la derecha el paseo de palmeras, la vía del tren y el anfiteatro a su
// tamaño. La base alien, agarrada a un espigón.
function tarragonaMiracle () {
  const g = new THREE.Group()
  g.name = 'lugar:tarragonaMiracle'
  Object.assign(g.userData, {
    modelo: 'lugar-tarragona',
    modeloCiudad: 'lugar-tarragona-ciudad',
    luz: 'lugar-tarragona',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 700,
    baseX: -12.6,
    baseZ: -44,
    agua: { claro: 0x9fd6dc, filo: 0.08 },
    humos: [[-170, -390, 9, 60, 2]]
  })
  return g
}

// Valencia: la Ciudad de las Artes y las Ciencias, hecha en Blender con la luz
// horneada como Madrid (herramientas/blender/lugar_valencia.py, 02/10). Se juega
// en el paseo entre los dos estanques: el Hemisfèric a la izquierda, las costillas
// del Museo a la derecha y, al fondo, el puente de Monteolivete y la puerta del
// Palau de les Arts, por donde salen los alienz andando (`entrada` en la misión).
// La base alien va en una plataforma metida en el estanque, a un lado, como en
// Milán: en el eje, los que vienen del fondo la atravesarían.
function valenciaArtes () {
  const g = new THREE.Group()
  g.name = 'lugar:valenciaArtes'
  Object.assign(g.userData, {
    modelo: 'lugar-valencia',
    modeloCiudad: 'lugar-valencia-ciudad',
    luz: 'lugar-valencia',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    // Dentro del estanque, en su plataforma (los mismos números que el guion).
    baseX: -12.6,
    baseZ: -44,
    lejos: 900,
    agua: { claro: 0xe6fbff, filo: 0.1 },
    humos: [[13.4, -50.5, 1.6, 14, 2.4]]      // la falla a medio quemar
  })
  return g
}

// Marsella: el Vieux-Port, hecho en Blender con la luz horneada
// (herramientas/blender/lugar_marsella.py, 03/10). Se juega en el Quai du Port
// mirando al fondo del puerto (el mapa se dio la vuelta: la bocana queda a la
// espalda de los soldados): los soportales a la izquierda, el agua y los barcos
// a la derecha y, al fondo, las barcazas alienígenas varadas en la dársena con
// la rampa sobre el muelle, de donde bajan (`entrada` en la misión). La base
// alien va encima de otra barcaza amarrada de popa al muelle, entre los barcos.
function marsellaPuerto () {
  const g = new THREE.Group()
  g.name = 'lugar:marsellaPuerto'
  Object.assign(g.userData, {
    modelo: 'lugar-marsella',
    modeloCiudad: 'lugar-marsella-ciudad',
    luz: 'lugar-marsella',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    // La niebla de la misión cierra a 460: jugando se dibuja hasta ahí, con el
    // fondo del puerto (el Quai des Belges y la ciudad de detrás) en el modelo
    // de juego.
    lejos: 470,
    // Lo que sigue ardiendo después del combate (lugar_marsella.py, «la
    // guerra»): el coche y el autobús calcinados, el velero quemado, el boquete
    // de una fachada y dos incendios de la ciudad, al fondo. [x, z, ancho, alto, y0]
    humos: [[-11.2, -30, 1.7, 14], [-14.6, -80, 3, 26], [12.6, -70, 2.8, 22],
      [-20.5, -15, 1.8, 12, 15], [17, -138, 4, 40, 3], [40, -280, 16, 80], [-70, -230, 12, 60]],
    // En la cubierta de su barcaza (BASE del guion, ya girada).
    baseX: 13,
    baseZ: -44
  })
  return g
}

// Lyon: el Pont Bonaparte, con el plano real de la ciudad (© OpenStreetMap
// contributors, ODbL; herramientas/blender/lugar_lyon.py, rehecho el 23/12). Se juega
// encima del puente mirando al oeste: el Saona a los lados, el Viejo Lyon, Saint-Jean y
// Fourvière arriba. La cámara va más baja (`picado`) para que quepa la colina.
function lyonSaona () {
  const g = new THREE.Group()
  g.name = 'lugar:lyonSaona'
  Object.assign(g.userData, {
    modelo: 'lugar-lyon',
    modeloCiudad: 'lugar-lyon-ciudad',
    luz: 'lugar-lyon',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    picado: 17,
    lejos: 3600,
    agua: { claro: 0x9fbdb4, filo: 0.08, olas: 0.7 },
    humos: [[9, -52, 1.4, 12], [-150, -260, 9, 50], [230, -330, 8, 46]],
    baseX: -12.6,
    baseZ: -44
  })
  return g
}

// París: el Campo de Marte al pie de la torre, hecho en Blender con la luz
// horneada (herramientas/blender/lugar_paris.py, 04/10). Se mira por el eje del
// campo hacia la torre de Meshy, horneada con el sitio. Los alienz salen de un
// túnel entre sus patas: nacen dentro, tres metros bajo el suelo, y suben por
// la rampa (`hueco`, que world.js convierte en altura bajo los pies). La base
// alien va en una glorieta del césped izquierdo.
function parisMarte () {
  const g = new THREE.Group()
  g.name = 'lugar:parisMarte'
  Object.assign(g.userData, {
    modelo: 'lugar-paris',
    modeloCiudad: 'lugar-paris-ciudad',
    luz: 'lugar-paris',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 470,
    // La zanja del túnel (los mismos números que el guion): de ancho ±x, con
    // el fondo a `hondo` bajo el suelo en zFondo y la rampa subiendo hasta zBorde.
    hueco: { x: 7.6, zFondo: -124, zBorde: -106, hondo: 3 },
    baseX: -13,
    baseZ: -50
  })
  return g
}

// Nápoles: el Lungomare con el Castel dell'Ovo y el Vesubio, hecho en Blender con
// la luz horneada (herramientas/blender/lugar_napoles.py, 06/10). Se juega en el
// paseo mirando al este: la balaustrada, la escollera y el mar a la derecha; la
// calzada con palmeras y los hoteles a la izquierda. Los alienz llegan en nave,
// como siempre, y la base alien va en su sitio de siempre, en el eje.
function napolesLungomare () {
  const g = new THREE.Group()
  g.name = 'lugar:napolesLungomare'
  Object.assign(g.userData, {
    modelo: 'lugar-napoles',
    modeloCiudad: 'lugar-napoles-ciudad',
    luz: 'lugar-napoles',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 470
  })
  return g
}

// Roma: dentro del Coliseo como está hoy, hecho en Blender con la luz horneada
// (herramientas/blender/lugar_roma.py, 06/10). Se juega sobre una tarima de
// madera que cruza la arena, con el hipogeo abierto a los lados; el muro de
// fuera sigue en pie a la izquierda y al fondo, y a la derecha está la mitad
// caída. Los alienz salen del túnel de la puerta del fondo (`entrada` en la
// misión) y la base alien va sobre un tambor de piedra, a la izquierda.
function romaColiseo () {
  const g = new THREE.Group()
  g.name = 'lugar:romaColiseo'
  Object.assign(g.userData, {
    modelo: 'lugar-roma',
    modeloCiudad: 'lugar-roma-ciudad',
    luz: 'lugar-roma',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    sinAvion: true,
    lejos: 470,
    baseX: -13.5,
    baseZ: -44
  })
  return g
}

// MAPA DE PRUEBA (01/01/2027): la misma Roma, con el mismo modelo y la misma luz, y
// encima el «realce» (relieve, brillo, sombras, grano, color y cielo: ver
// src/systems/realce.js). La de la campaña no cambia. Se juega desde Ajustes.
function romaPrueba () {
  const g = romaColiseo()
  g.name = 'lugar:romaPrueba'
  g.userData.realce = {
    lugar: 'roma',
    // El mismo sol con el que se horneó (SOL en lugar_roma.py).
    sol: [0.55, 0.72, -0.25],
    solTropa: [0.55, 0.72, 0.16],
    colorSol: [1, 0.9, 0.72],
    colorCielo: [0.5, 0.64, 0.82],
    tonoSol: [1, 0.92, 0.78],
    fuerzaSol: 3.3,
    ambiente: 1,
    cielo: 1.15,
    // La luz horneada a la que se está a la sombra y al sol.
    umbral: [0.2, 0.62],
    relieve: 1,
    brillo: 1,
    curva: { contraste: 0.3, viveza: 1.1, sombras: [-0.012, -0.002, 0.014], luces: [0.016, 0.006, -0.014] },
    // Rayos de sol entre los arcos: x, z (donde tocan el suelo), ancho y largo.
    rayos: [[-3, -14, 1.5, 30], [4.5, -24, 1.1, 30], [-5, -36, 1.9, 34], [5.5, -46, 1.3, 34], [-1, -52, 1.6, 34]],
    materiales: {
      podio: { textura: 'podio' },
      cavea: { textura: 'cavea' },
      arcos: { textura: 'arcos' },
      atico: { textura: 'atico' },
      ladrillo: { textura: 'ladrillo' },
      'ladrillo-oscuro': { textura: 'ladrillo' },
      'ladrillo-hipogeo': { textura: 'ladrillo-hipogeo' },
      'travertino-sillar': { textura: 'travertino-sillar' },
      'marmol-roto': { textura: 'marmol-roto' },
      arcada: { textura: 'arcada' },
      fuste: { textura: 'fuste' },
      pista: { textura: 'pista', mismoColor: true, suelo: true },
      'tierra-pista': { textura: 'tierra-pista', suelo: true }
    }
  }
  return g
}

// Atenas: arriba, en la Acrópolis, con el Partenón de frente al fondo del campo,
// al atardecer (herramientas/blender/lugar_atenas.py, 06/10). Isidro: «hay muchas
// columnas en una zona alta» y «salen del Partenón». Los alienz nacen dentro del
// templo, cruzan entre las columnas (`columnas` en la misión: las esquivan) y
// bajan sus tres escalones: el `hueco` va con el fondo NEGATIVO, o sea, hacia
// arriba; es el suelo del templo, 1,15 por encima de la roca, con su rampa.
// A la izquierda, las Cariátides; a la derecha, la base alien.
function atenasAcropolis () {
  const g = new THREE.Group()
  g.name = 'lugar:atenasAcropolis'
  Object.assign(g.userData, {
    modelo: 'lugar-atenas',
    modeloCiudad: 'lugar-atenas-ciudad',
    luz: 'lugar-atenas',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 470,
    hueco: { x: 7.6, zFondo: -62.0, zBorde: -60.1, hondo: -1.64 },   // 11/12: los escalones del Partenón a su tamaño
    baseX: 13.2,
    baseZ: -47
  })
  return g
}

// Salónica: el paseo de Nikis mirando a la Torre Blanca, de día
// (herramientas/blender/lugar_salonica.py, 06/10). El mar a la derecha, con las
// barcas y la goleta; la calzada, las terrazas y los bloques a la izquierda. Los
// alienz llegan en nave, como siempre, y la torre asoma por encima de ella: va
// casi en el eje porque arriba, en el centro, es donde el marcador deja un hueco.
// Por eso la base alien va a un lado, plantada en la bocacalle de la izquierda.
function salonicaPaseo () {
  const g = new THREE.Group()
  g.name = 'lugar:salonicaPaseo'
  Object.assign(g.userData, {
    modelo: 'lugar-salonica',
    modeloCiudad: 'lugar-salonica-ciudad',
    luz: 'lugar-salonica',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 470,
    baseX: -12.8,
    baseZ: -44,
    // El coche que sigue ardiendo en la calzada.
    humos: [[-10.75, -28, 1.6, 11, 1.0]]
  })
  return g
}

// Heraclión: el patio central del palacio de Cnosos, por la mañana temprano
// (herramientas/blender/lugar_cnosos.py, 06/10). Isidro: «lo más famoso» y «salen
// del laberinto». Al fondo, la rampa que baja a los sótanos del palacio y, encima
// de su puerta, la galería de las columnas rojas con el fresco del toro. Los
// alienz nacen dentro, a oscuras, y suben la rampa: `hueco` es esa rampa (3,6 de
// hondo al pie) y `entrada`, en la misión, dónde nacen. A los lados, tinajas y
// columnas; a la derecha, la base alien dentro de una kulura.
function heraclionCnosos () {
  const g = new THREE.Group()
  g.name = 'lugar:heraclionCnosos'
  Object.assign(g.userData, {
    modelo: 'lugar-cnosos',
    modeloCiudad: 'lugar-cnosos-ciudad',
    luz: 'lugar-cnosos',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 470,
    hueco: { x: 7.6, zFondo: -80.0, zBorde: -62.0, hondo: 3.6 },
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Alejandría: la explanada de la fortaleza de Qaitbay, de día
// (herramientas/blender/lugar_alejandria.py, 07/10). Isidro eligió la fortaleza y
// que los alienz SALGAN DE ELLA: nacen dentro de la torre del homenaje, cruzan el
// patio y salen por la puerta del muro, que es estrecha (`entrada.abanico` en la
// misión). El mar abierto a la izquierda, el puerto con sus barcas a la derecha,
// y la base alien en un baluarte redondo del espigón.
function alejandriaQaitbay () {
  const g = new THREE.Group()
  g.name = 'lugar:alejandriaQaitbay'
  Object.assign(g.userData, {
    modelo: 'lugar-alejandria',
    modeloCiudad: 'lugar-alejandria-ciudad',
    luz: 'lugar-alejandria',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 900,
    agua: { claro: 0xd8f0ee, filo: 0.1 },
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Luxor: la avenida de las esfinges de Karnak, a mediodía
// (herramientas/blender/lugar_luxor.py, 07/10). Las dos filas de esfinges con
// cabeza de carnero a los lados y, al fondo, el pilono con su puerta, los dos
// colosos y el obelisco. Los alienz SALEN DEL TEMPLO por esa puerta, que es
// estrecha: vienen en abanico cerrado y se abren al pasar los colosos
// (`entrada.abanico` en la misión). La base alien, en un claro de la fila derecha.
function luxorEsfinges () {
  const g = new THREE.Group()
  g.name = 'lugar:luxorEsfinges'
  Object.assign(g.userData, {
    modelo: 'lugar-luxor',
    modeloCiudad: 'lugar-luxor-ciudad',
    luz: 'lugar-luxor',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 900,
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// El Cairo: a los pies de la Esfinge, al atardecer
// (herramientas/blender/lugar_gizeh.py, 07/10). La Esfinge de frente al fondo y,
// desde el 11/12, A SU TAMAÑO y con las tres pirámides donde están de verdad
// (Kefrén a 670 m detrás): por eso `lejos` y la niebla de la misión llegan a
// kilómetro y medio. Los alienz, y LA MADRE, salen DE DEBAJO de ella: una
// rampa que baja 4,6 m hasta una boca a oscuras bajo las patas (`hueco`, como en
// Cnosos y en París; `entrada` en la misión dice dónde nacen).
function gizehEsfinge () {
  const g = new THREE.Group()
  g.name = 'lugar:gizehEsfinge'
  Object.assign(g.userData, {
    modelo: 'lugar-gizeh',
    modeloCiudad: 'lugar-gizeh-ciudad',
    luz: 'lugar-gizeh',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 1500,
    hueco: { x: 7.6, zFondo: -78.0, zBorde: -62.0, hondo: 4.6 },
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Lagos: encima del puente atirantado de Lekki-Ikoyi, al atardecer
// (herramientas/blender/lugar_lagos.py, 09/10). Isidro dejó Nigeria en este solo
// mapa y el sitio a mi elección («el que sea más bonito y reconocible»). El
// pilono al fondo con sus tirantes, los danfos amarillos en las aceras, la laguna
// con las casas sobre pilotes a los lados, y la base alien en un mirador redondo
// que sale del tablero a la derecha. Los alienz llegan en nave.
function lagosPuente () {
  const g = new THREE.Group()
  g.name = 'lugar:lagosPuente'
  Object.assign(g.userData, {
    modelo: 'lugar-lagos',
    modeloCiudad: 'lugar-lagos-ciudad',
    luz: 'lugar-lagos',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 900,
    baseX: 12.6,
    baseZ: -44,
    agua: { claro: 0xe8b088, filo: 0.1 },
    // El danfo que sigue ardiendo en la acera de la izquierda.
    humos: [[-10.35, -31, 1.6, 11, 1.4]]
  })
  return g
}

// Bombay: la explanada de la Puerta de la India, de día
// (herramientas/blender/lugar_bombay.py, 09/10). El arco de frente al fondo, a la
// mitad de su tamaño; detrás, las barcazas alienígenas varadas contra el muelle:
// los alienz nacen en ellas y cruzan por debajo del arco (`entrada` con
// `abanico`, en la misión). El mar a la derecha, con la base alien en un
// baluarte redondo del muelle.
function bombayPuerta () {
  const g = new THREE.Group()
  g.name = 'lugar:bombayPuerta'
  Object.assign(g.userData, {
    modelo: 'lugar-bombay',
    modeloCiudad: 'lugar-bombay-ciudad',
    luz: 'lugar-bombay',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 470,
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Agra: los jardines del Taj Mahal, al amanecer
// (herramientas/blender/lugar_agra.py, 09/10). El mausoleo entero al fondo, a su tamaño desde el 11/12 (antes a 0,17
// de su tamaño), sobre su zócalo de mármol: los alienz nacen dentro, salen por la
// puerta del gran arco y bajan la escalinata. `hueco` con `hondo` negativo es
// ese suelo levantado (6,7 m) con su rampa, como en el Partenón.
function agraTaj () {
  const g = new THREE.Group()
  g.name = 'lugar:agraTaj'
  Object.assign(g.userData, {
    modelo: 'lugar-agra',
    modeloCiudad: 'lugar-agra-ciudad',
    luz: 'lugar-agra',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 900,
    // 11/12: el zócalo a su altura (6,7 m) con una escalinata de 22 m.
    // `peldanos`: son 30 escalones y la rampa recta les pasa por la arista de
    // abajo; sin esto los alienz bajaban hundidos en el mármol (auditoría 17/12).
    hueco: { x: 7.6, zFondo: -88.0, zBorde: -66.0, hondo: -6.7, peldanos: 30 },
    baseX: 12.6,
    baseZ: -44,
  })
  return g
}

// Calcuta: el paseo del jardín del Victoria Memorial, una tarde de monzón
// (herramientas/blender/lugar_calcuta.py, 09/10). El palacio entero al fondo, a
// 0,23 de su tamaño; la nave se posa delante y la cúpula con el Ángel asoma por
// encima. Estanque a la izquierda y la base alien en un ruedo a la derecha.
function calcutaMemorial () {
  const g = new THREE.Group()
  g.name = 'lugar:calcutaMemorial'
  Object.assign(g.userData, {
    modelo: 'lugar-calcuta',
    modeloCiudad: 'lugar-calcuta-ciudad',
    luz: 'lugar-calcuta',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 620,
    baseX: 12.6,
    baseZ: -44,
    agua: { claro: 0xc8d0d2, filo: 0.12 }
  })
  return g
}

// Pekín: encima de la Gran Muralla, en Badaling, un día de otoño
// (herramientas/blender/lugar_pekin.py, 10/10; sitio, entrada y hora elegidos por
// mí: Isidro pidió seguir sin preguntar). Se juega en el camino de ronda; al
// fondo, la torre: los alienz nacen dentro y salen por su puerta (`entrada` con
// `abanico`, en la misión). La base alien, en un cubo redondo de la muralla.
function pekinMuralla () {
  const g = new THREE.Group()
  g.name = 'lugar:pekinMuralla'
  Object.assign(g.userData, {
    modelo: 'lugar-pekin',
    modeloCiudad: 'lugar-pekin-ciudad',
    luz: 'lugar-pekin',
    // 11/12: tres carriles, el adarve casi como el de verdad (antes 18 m).
    carriles: 3,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 470,
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Shanghái: la terraza del estanque del Jardín Yuyuan, al anochecer
// (herramientas/blender/lugar_shanghai.py, 10/10; elegido por mí). Al fondo, la
// casa de té con sus tres tejados y las celosías encendidas; farolillos rojos en
// las barandillas, el puente en zigzag a la izquierda y la base alien en una
// isleta del estanque a la derecha. Pudong, encendido, solo en la llegada.
function shanghaiYuyuan () {
  const g = new THREE.Group()
  g.name = 'lugar:shanghaiYuyuan'
  Object.assign(g.userData, {
    modelo: 'lugar-shanghai',
    modeloCiudad: 'lugar-shanghai-ciudad',
    luz: 'lugar-shanghai',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 1900,
    agua: { claro: 0xe89a6a, filo: 0.06 },
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Chongqing: el paseo del río al pie de Hongyadong, de noche
// (herramientas/blender/lugar_chongqing.py, 10/10; elegido por mí). Las casas
// sobre pilotes llenan el fondo, encendidas en oro; el río a la izquierda, los
// puestos con sus farolillos a la derecha y la base alien en un ruedo entre ellos.
function chongqingHongya () {
  const g = new THREE.Group()
  g.name = 'lugar:chongqingHongya'
  Object.assign(g.userData, {
    modelo: 'lugar-chongqing',
    modeloCiudad: 'lugar-chongqing-ciudad',
    luz: 'lugar-chongqing',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 1700,
    agua: { claro: 0xe8a860, filo: 0.05 },
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Moscú: la Plaza Roja nevada, un día de invierno
// (herramientas/blender/lugar_moscu.py, 10/10; elegido por mí). San Basilio
// entero al fondo, a 0,27 de su tamaño; delante, la rampa que baja a lo que hay
// debajo: por ahí suben los alienz y LA MADRE (`hueco`, como en Gizeh). A la
// derecha, la muralla del Kremlin, el mausoleo y la base alien en un ruedo.
function moscuPlaza () {
  const g = new THREE.Group()
  g.name = 'lugar:moscuPlaza'
  Object.assign(g.userData, {
    modelo: 'lugar-moscu',
    modeloCiudad: 'lugar-moscu-ciudad',
    luz: 'lugar-moscu',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 470,
    // El Moscova está helado: que no se mueva.
    agua: false,
    hueco: { x: 7.6, zFondo: -78.0, zBorde: -62.0, hondo: 4.6 },
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Nueva York – Times Square, de noche (herramientas/blender/lugar_timessquare.py,
// 20/10/2026; antes era una avenida de piezas en ciudades.js). Isidro eligió:
// en medio de la plaza, de noche con las pantallas encendidas, los alienz SALEN
// DEL METRO y llegada larga. Al fondo de la calle, la calzada hundida en la
// estación: una rampa que baja 4,6 m a las vías (`hueco`, como en Moscú); por
// ahí suben. Detrás, el One Times Square con la bola. La base alien, en la plaza
// peatonal de la derecha.
function nuevaYorkTimes () {
  const g = new THREE.Group()
  g.name = 'lugar:nuevaYorkTimes'
  Object.assign(g.userData, {
    modelo: 'lugar-timessquare',
    modeloCiudad: 'lugar-timessquare-ciudad',
    luz: 'lugar-timessquare',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 470,
    hueco: { x: 7.6, zFondo: -78.0, zBorde: -62.0, hondo: 4.6 },
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Novosibirsk: encima del Obi helado, en la noche azul del invierno
// (herramientas/blender/lugar_novosibirsk.py, 10/10; elegido por mí, siguiendo el
// parte de la misión: «se curan en el hielo»). Al fondo, el boquete: una losa de
// hielo vencida que baja 3,6 m al agua (`hueco`); por ahí suben los alienz.
// Detrás, el puente de Bugrinski encendido. La base alien, en un cerco de hielo.
function novosibirskObi () {
  const g = new THREE.Group()
  g.name = 'lugar:novosibirskObi'
  Object.assign(g.userData, {
    modelo: 'lugar-novosibirsk',
    modeloCiudad: 'lugar-novosibirsk-ciudad',
    luz: 'lugar-novosibirsk',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 1400,
    hueco: { x: 7.6, zFondo: -78.0, zBorde: -64.0, hondo: 3.6 },
    baseX: 12.6,
    baseZ: -44,
    // 04/12, lavado: nieva como en Vladivostok, y sale humo de las estufas de las
    // casetas de pescar y de los bidones ardiendo ([x, z, ancho, alto, y0]; las
    // mismas posiciones que `CASETAS_CERCA` y `BIDONES` del guion).
    nieva: true,
    colorHumo: 0xaab4c4,
    humos: [[-10.9, -8.5, 0.6, 5, 3.3], [-13.0, -26.5, 0.6, 5, 3.3], [10.7, -14.5, 0.6, 5, 3.3], [-10.5, -50.5, 0.6, 5, 3.3],
      [-8.6, -3.5, 1.0, 7, 0.9], [8.7, -29.0, 1.0, 7, 0.9], [-8.8, -46.0, 1.0, 7, 0.9]]
  })
  return g
}

// Anchorage: la carretera de Seward junto a la ensenada, con el sol de medianoche
// (herramientas/blender/lugar_anchorage.py, 10/10; elegido por mí). El agua con
// los hielos a la izquierda; a la derecha los tótems, el tren del Alaska Railroad
// parado en la vía y la ladera de abetos; las montañas nevadas alrededor. La base
// alien, en un paso de tablones sobre la vía.
function anchorageSeward () {
  const g = new THREE.Group()
  g.name = 'lugar:anchorageSeward'
  Object.assign(g.userData, {
    modelo: 'lugar-anchorage',
    modeloCiudad: 'lugar-anchorage-ciudad',
    luz: 'lugar-anchorage',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 700,
    baseX: 12.6,
    baseZ: -44,
    agua: { claro: 0xe8c8a4, filo: 0.1 }
  })
  return g
}

// Seattle: la calle de Pike Place Market, una tarde de lluvia
// (herramientas/blender/lugar_seattle.py, 10/10; elegido por mí). Al fondo, el
// mercado con su galería encendida y el rótulo rojo con el reloj en el tejado;
// los alienz suben del puerto y salen por la boca de la galería (`entrada` con
// `abanico`, en la misión). Ladrillo mojado, toldos, neones y la base alien en
// un ruedo de la acera.
function seattlePike () {
  const g = new THREE.Group()
  g.name = 'lugar:seattlePike'
  Object.assign(g.userData, {
    modelo: 'lugar-seattle',
    modeloCiudad: 'lugar-seattle-ciudad',
    luz: 'lugar-seattle',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 470,
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Monterrey: la Macroplaza al amanecer
// (herramientas/blender/lugar_monterrey.py, 10/10; elegido por mí). El Faro del
// Comercio al fondo, a la mitad de su tamaño (una losa naranja que se sale por
// arriba de la pantalla), la catedral a su izquierda y la fuente a su derecha;
// explanada de losas con jardineras y palmeras. Los alienz, en nave.
function monterreyMacroplaza () {
  const g = new THREE.Group()
  g.name = 'lugar:monterreyMacroplaza'
  Object.assign(g.userData, {
    modelo: 'lugar-monterrey',
    modeloCiudad: 'lugar-monterrey-ciudad',
    luz: 'lugar-monterrey',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 900,
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Guadalajara: la plaza, delante de la catedral, a media tarde
// (herramientas/blender/lugar_guadalajara.py, 10/10; elegido por mí). La catedral
// entera al fondo, a 0,2 de su tamaño, con sus dos agujas de azulejo; los alienz
// nacen dentro y salen por la puerta (`entrada` con `abanico`). Naranjos,
// bancos, el quiosco de hierro a la izquierda y la base alien en un ruedo.
function guadalajaraCatedral () {
  const g = new THREE.Group()
  g.name = 'lugar:guadalajaraCatedral'
  Object.assign(g.userData, {
    modelo: 'lugar-guadalajara',
    modeloCiudad: 'lugar-guadalajara-ciudad',
    luz: 'lugar-guadalajara',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 900,
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Ciudad de México: el Paseo de la Reforma con las jacarandas en flor
// (herramientas/blender/lugar_cdmx.py, 10/10; elegido por mí). Al fondo, en su
// glorieta, el Ángel de la Independencia entero, a 0,28 de su tamaño; a los
// lados, jacarandas, bancas y las estatuas de los próceres. LA MADRE, en nave.
function cdmxReforma () {
  const g = new THREE.Group()
  g.name = 'lugar:cdmxReforma'
  Object.assign(g.userData, {
    modelo: 'lugar-cdmx',
    modeloCiudad: 'lugar-cdmx-ciudad',
    luz: 'lugar-cdmx',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 900,
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Punta Cana: la playa de Bávaro, a mediodía
// (herramientas/blender/lugar_puntacana.py, 10/10; elegido por mí). Se juega en
// la arena, con el mar turquesa pegado a la izquierda; palmeras, hamacas y
// sombrillas de cana a la derecha. Al fondo, el muelle alien que entra del mar:
// los alienz nacen en él y bajan a la arena (`entrada` con `abanico`).
function puntaCanaBavaro () {
  const g = new THREE.Group()
  g.name = 'lugar:puntaCanaBavaro'
  Object.assign(g.userData, {
    modelo: 'lugar-puntacana',
    modeloCiudad: 'lugar-puntacana-ciudad',
    luz: 'lugar-puntacana',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 700,
    baseX: -12.6,
    baseZ: -44,
    agua: { claro: 0xbdeee6, filo: 0.1 }
  })
  return g
}

// Santo Domingo: la Plaza de España ante el Alcázar de Colón, de noche
// (herramientas/blender/lugar_santodomingo.py, 10/10; elegido por mí). El Alcázar
// al fondo, a 0,8 de su tamaño, iluminado; faroles coloniales, la estatua de
// Ovando, la muralla con sus cañones y la base alien en un ruedo. El Faro a Colón
// y su cruz de luz, en la llegada. Los alienz, en nave.
function santoDomingoAlcazar () {
  const g = new THREE.Group()
  g.name = 'lugar:santoDomingoAlcazar'
  Object.assign(g.userData, {
    modelo: 'lugar-santodomingo',
    modeloCiudad: 'lugar-santodomingo-ciudad',
    luz: 'lugar-santodomingo',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 470,
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Puerto Plata: el Malecón al pie de la fortaleza de San Felipe, al atardecer
// (herramientas/blender/lugar_puertoplata.py, 10/10; elegido por mí). La
// fortaleza al fondo, a su tamaño; delante, la rampa que baja 3,6 m al agua, a
// la poterna: por ahí suben del mar LA MADRE y los suyos (`hueco`, como en
// Gizeh). El Atlántico a la izquierda, tras el pretil; palmeras a la derecha.
function puertoPlataFortaleza () {
  const g = new THREE.Group()
  g.name = 'lugar:puertoPlataFortaleza'
  Object.assign(g.userData, {
    modelo: 'lugar-puertoplata',
    modeloCiudad: 'lugar-puertoplata-ciudad',
    luz: 'lugar-puertoplata',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 900,
    agua: { claro: 0xf0b88c, filo: 0.12 },
    hueco: { x: 7.6, zFondo: -78.0, zBorde: -62.0, hondo: 3.6 },
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Río de Janeiro: lo alto del Corcovado, ante el Cristo, por la mañana
// (herramientas/blender/lugar_rio.py, 10/10; elegido por mí: antes era
// Copacabana). Isidro, de la primera versión: «el Cristo se ve muy pequeño y
// poco detallado… baja un poco la cámara para que quepa, pero hazlo grande».
// Por eso este mapa lleva `picado: 18` (lo normal son 25): al fondo caben 27 m
// en vez de 13 y se ve cielo. El Cristo, esculpido y a 0,69 de su tamaño, en su
// plazoleta al final de la escalinata; detrás, la zona sur, el Pan de Azúcar y
// la bahía, que aquí se ven también jugando (`lejos` y la niebla, muy abiertos).
function rioCorcovado () {
  const g = new THREE.Group()
  g.name = 'lugar:rioCorcovado'
  Object.assign(g.userData, {
    modelo: 'lugar-rio',
    modeloCiudad: 'lugar-rio-ciudad',
    luz: 'lugar-rio',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    picado: 18,
    lejos: 7600,
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Manaos: la plaza de São Sebastião ante el Teatro Amazonas, con tormenta
// (herramientas/blender/lugar_manaos.py, 10/10; elegido por mí). La última
// misión. El teatro entero al fondo, a 0,3 de su tamaño, con su cúpula de
// azulejos; la plaza de olas blancas y negras, el monumento a la izquierda y la
// base alien en un ruedo. Las dos MADRES y los suyos, en nave.
function manaosTeatro () {
  const g = new THREE.Group()
  g.name = 'lugar:manaosTeatro'
  Object.assign(g.userData, {
    modelo: 'lugar-manaos',
    modeloCiudad: 'lugar-manaos-ciudad',
    luz: 'lugar-manaos',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    lejos: 470,
    baseX: 12.6,
    baseZ: -44
  })
  return g
}

// Nueva York: la cubierta de un portaaviones fondeado en la bahía, al atardecer
// (herramientas/blender/lugar_portaaviones.py, 10/10). Isidro: «una batalla en un
// portaaviones en el mar de Nueva York, que se vea la Estatua de la Libertad
// cerca y de fondo Nueva York con un skyline totalmente reconocible, con sus
// puentes». Sustituye al tramo de la Isla de la Libertad. Es el primer mapa con
// TODO el fondo en el modelo de juego (no desaparece al empezar la batalla), con
// el agua moviéndose (`agua`), las banderas ondeando y un ferry que cruza
// (`moviles`). La cámara, más baja (`picado: 16`): se ve cielo. Los alienz
// suben por el ascensor del hangar (`entrada.ascensor` en la misión).
function nuevaYorkPortaaviones () {
  const g = new THREE.Group()
  g.name = 'lugar:nuevaYorkPortaaviones'
  Object.assign(g.userData, {
    modelo: 'lugar-portaaviones',
    luz: 'lugar-portaaviones',
    carriles: 5,
    tapaElMundo: true,
    sinSombra: true,
    sinCalzada: true,
    picado: 16,
    lejos: 8200,
    baseX: -12.6,
    baseZ: -44,
    agua: { claro: 0xf0b48c },
    moviles: [{ malla: 'vert-ferry', eje: [330, 0, 0], dura: 160 }]
  })
  return g
}

export const ESCENARIOS = { nuevaYorkPortaaviones, nuevaYorkTimes, vladivostokPuente, estadio, saoPauloInterlagos, milanDuomo, tarragonaMiracle, valenciaArtes, marsellaPuerto, lyonSaona, parisMarte, napolesLungomare, romaColiseo, romaPrueba, atenasAcropolis, salonicaPaseo, heraclionCnosos, alejandriaQaitbay, luxorEsfinges, gizehEsfinge, lagosPuente, bombayPuerta, agraTaj, calcutaMemorial, pekinMuralla, shanghaiYuyuan, chongqingHongya, moscuPlaza, novosibirskObi, anchorageSeward, seattlePike, monterreyMacroplaza, guadalajaraCatedral, cdmxReforma, puntaCanaBavaro, santoDomingoAlcazar, puertoPlataFortaleza, rioCorcovado, manaosTeatro, ...LUGARES }
