// La manera de ser de cada soldado: cómo está de pie cuando no pasa nada, qué
// dice y con quién se pica (Isidro, 23/12/2026: «haz que tengan algo de
// personalidad los personajes», y que alguno mencione a la rata de Marsella).
//
// Lo que dicen SUENA con la voz de cada uno (`src/systems/charlas.js`). Escrito en
// un bocadillo solo sale si se enciende en Ajustes, que de serie viene apagado
// (Isidro, 28/12). Una frase nueva sin grabar, por tanto, no se dice.
//
// Las frases son de Isidro: el tono es el que eligió («con humor y gamberras»)
// y se tocan aquí mismo.
//
// Quién es cada uno:
//   Arquero, el de toda la vida, presume de no gastar balas · Fusilero, el
//   currante que se queja del sueldo · Escopetero, cachas y sin camiseta ·
//   Tiradora, fría y sarcástica · Lanzallamas, pirómano y cocinillas ·
//   Ametrallador, fiestero y medio sordo · Misilera, explosiva e impaciente ·
//   Mortero, despistado y corto de vista · Capitán Cuervo, un creído · Valeria,
//   eficaz y con prisa · Carla, alegre y granadera · Duke, cuatro palabras al
//   día · Rita, médica con guasa · Shani, la calma · Ballestera, no se ríe nunca.

import { escoger, esDeDinero } from './systems/memoria-voces.js'

// --- cómo está de pie -------------------------------------------------------------
// Lo usa soldier.js cuando no apunta ni anda. `mira`: cada cuántos segundos cambia
// de sitio la vista [min, max]; `barre`: cuánto gira la cabeza (1 = lo normal);
// `peso`: cuánto se balancea de una pierna a otra; `tronco`: echado adelante (+) o
// sacando pecho (-); `cabeza`: barbilla abajo (+) o arriba (-); `ladea`: cuánto
// tuerce la cabeza al mirar; `compas`: [cabezadas por segundo, cuánto], para quien
// lleva música por dentro.
const NORMAL = { mira: [0.8, 3], barre: 1, peso: 1, tronco: 0, cabeza: 0, ladea: 0, compas: null }
export const MANERAS = {
  archer: { mira: [1.4, 3.6], barre: 1.2 },
  rifle: { tronco: 0.09, cabeza: 0.12, peso: 1.7, ladea: 0.05 },                     // hombros caídos: otro día más
  shotgun: { tronco: -0.12, cabeza: -0.08, peso: 1.9, compas: [0.8, 0.05] },         // saca pecho y se balancea
  sniper: { mira: [2.6, 6], barre: 0.45, peso: 0.35 },
  flamer: { mira: [0.6, 1.8], peso: 1.6, ladea: 0.12, compas: [1.1, 0.05] },
  gunner: { compas: [2.1, 0.16], peso: 1.8, barre: 0.6 },                            // va oyendo música
  misil: { mira: [0.3, 0.9], barre: 1.3, peso: 2.4, tronco: 0.06 },                  // no se está quieta
  mortar: { mira: [0.5, 1.6], barre: 1.8, ladea: 0.28, cabeza: 0.05 },               // no sabe ni dónde está
  capitan: { tronco: -0.14, cabeza: -0.16, mira: [1.8, 4.5], peso: 0.7 },            // barbilla arriba
  jill: { mira: [0.4, 1.1], barre: 1.25, peso: 0.7, tronco: 0.03 },
  claire: { mira: [0.6, 1.7], ladea: 0.2, peso: 2, compas: [1.3, 0.05] },
  ada: { mira: [3.5, 7], barre: 0.35, peso: 0.3, tronco: -0.06, cabeza: 0.06 },
  rebecca: { mira: [0.7, 2], ladea: 0.15, barre: 1.3 },
  sheva: { mira: [2.4, 5], barre: 0.8, peso: 0.5 },
  ballestera: { mira: [2.8, 6], barre: 0.4, peso: 0.25, cabeza: 0.07 }
}
export const maneraDe = clave => ({ ...NORMAL, ...MANERAS[clave] })

// --- la rata -----------------------------------------------------------------------
// `ve`: quien la ve primero. `sigue`: lo que añade otro.
const RATA = {
  archer: { ve: ['¡Menuda rata! En mi pueblo a eso le ponen correa.', 'A la rata no le gasto flecha. Me cae mejor que vosotros.'], sigue: ['A esa la conozco. Es del barrio.'] },
  rifle: { ve: ['Mira la rata. Ni ficha ni paga autónomos.', '¡Una rata! Y seguro que cobra más que yo.'], sigue: ['Pues a mí me ha mirado mal.', '¿Y a ella sí le dan vacaciones?'] },
  shotgun: { ve: ['¡Vaya rata! Esa hace más pierna que vosotros.', '¿Rata? Yo veo proteína con patas.'], sigue: ['Dejádmela una semana y la pongo fuerte.'] },
  sniper: { ve: ['Rata a las seis. Huele mejor que el Escopetero.', 'Mirad: una que sí sabe cuándo correr.'], sigue: ['Concentraos. Los feos son los otros.'] },
  flamer: { ve: ['¡Una rata! Con romerito y unas patatas…', 'Que nadie la espante, que no hay segundo plato.'], sigue: ['Vuelta y vuelta, y listo.', 'Yo la haría a baja temperatura.'] },
  gunner: { ve: ['¡Eh, la rata va a su rollo! ¡Me cae bien!', '¡Que alguien le ponga música a esa rata!'], sigue: ['¿QUÉ? ¿Qué lata?', '¡Otra, otra, otra!'] },
  misil: { ve: ['¡Rata! Tengo un misil para eso. ¿No? Jo.', 'Decidme que puedo. ¡Decidme que puedo!'], sigue: ['Un misil pequeñito. ¡Solo uno!'] },
  mortar: { ve: ['¡Uy, qué perrito más majo!', '¿Eso es un gato? Pues qué gato más feo.'], sigue: ['¿Qué rata? ¿Dónde?', 'Ah, ¿no era mi zapatilla?'] },
  capitan: { ve: ['Hasta las ratas vienen a verme. Normal.', '¡Soldado rata, vuelva a la formación!'], sigue: ['No me asusta. Me he subido aquí por las vistas.'] },
  jill: { ve: ['Una rata. Y aun así, más puntual que vosotros.', 'Rata. Sin babas verdes. Aprobada.'], sigue: ['¿Seguimos o le hacemos una foto?'] },
  claire: { ve: ['¡Ay, una ratita! ¿Nos la quedamos?', '¡Corre, bonita, que aquí revienta todo!'], sigue: ['¡Se va a llamar Croqueta!'] },
  ada: { ve: ['Rata. Pasa, amiga.', 'Las he visto más grandes. En mi cocina.'], sigue: ['Trabaja más que vosotros.', 'Hm.'] },
  rebecca: { ve: ['¡Que nadie la toque, que no me quedan vacunas!', 'Esa rata está más sana que todos vosotros.'], sigue: ['Lavaos las manos. Todos.'] },
  sheva: { ve: ['Tranquilos. Es una rata. Una rata enorme.', 'Dejadla. Ella vive aquí; nosotros, no.'], sigue: ['Ya ha pasado. Respirad.'] },
  ballestera: { ve: ['Rata. Ignoradla.', 'No me ha hecho gracia. Bueno. Un poco.'], sigue: ['Ya está. Cada uno a lo suyo.'] }
}

// --- el animal del país (01/01/2027) --------------------------------------------------
// Isidro: «en algunos mapas cambia la rata por un animal típico de ese país y graba unas
// diez frases muy graciosas para que el soldado que la vea interactúe con ese animal».
// Uno le dice algo, el animal CONTESTA (su gesto y su voz, en fauna.js) y otro remata. En
// cada sitio lo ve siempre alguien de los de toda la vida, el Arquero o el Fusilero.
const FAUNA = {
  gato: { archer: ['¡Un gato! En plena invasión, y el que le molesta soy yo.'], rifle: ['Ese gato nos mira como si los bichos fuéramos nosotros.'] },
  cabra: { shotgun: ['¡Una cabra! ¡Con esos cuernos, a primera línea!'], archer: ['Esa cabra tiene más barba que yo. Y le queda mejor.'] },
  dromedario: { rifle: ['Tranquilo, guapo, que somos los buenos.'], sniper: ['Un camello. Por fin alguien con más paciencia que yo.'] },
  vaca: { mortar: ['Buenas, señora. ¿Es usted la última?'], archer: ['Aquí la vaca es sagrada. Nosotros, por lo visto, no.'] },
  panda: { shotgun: ['¿Solo come caña y está así de fuerte? ¡Quiero su dieta!'], rifle: ['Ojeras, sueño y todo el día comiendo. Es mi animal interior.'] },
  capibara: { archer: ['Se acaba el mundo y él, tan tranquilo. De mayor quiero ser eso.'], mortar: ['¡Madre mía, cómo ha crecido el hámster!'] },
  alce: { gunner: ['¡Eh, tú! ¡El del perchero en la cabeza! ¡Que no nos dejas ver!'], rifle: ['Que nadie se mueva. A lo mejor piensa que somos árboles.'] }
}
// Valen para cualquiera: se dicen justo después de que conteste.
const REMATE = {
  sniper: ['Es lo más sensato que he oído en todo el día.'],
  mortar: ['Pues tiene razón.'],
  flamer: ['¡A mí que no me mire, que yo no he dicho nada de barbacoa!'],
  gunner: ['¿Qué ha dicho? ¡Que no oigo nada!']
}
export const saludaA = (clave, animal) => FAUNA[animal]?.[clave]?.length > 0
export function saludoDe (clave, animal) {
  const lista = FAUNA[animal]?.[clave]
  return lista?.length ? lista[escoger('t:' + clave + '|' + animal, lista.length)] : null
}
export const remata = clave => !!REMATE[clave]

// --- a solas, cuando no pasa nada ----------------------------------------------------
const A_SOLAS = {
  archer: ['Una flecha se recoge y se usa otra vez. Una bala, no. Pensadlo.', 'Mi abuelo cazaba con este arco. Bichos más guapos, eso sí.', 'Qué silencio. Me gusta. No durará.', 'Si alguien pisa una flecha, que la recoja.', 'A mí la pólvora me da alergia.'],
  rifle: ['Yo había bajado a por el pan, y mira.', '¿Esto cotiza?', 'Si me muero hoy, ¿me pagan el mes entero?', 'Mi cuñado decía que esto era un trabajo tranquilo.', '¿Alguien sabe si esto cuenta para la jubilación?'],
  shotgun: ['Hoy tocaba pecho. Y bicho.', '¿Frío? El frío es para la gente con camiseta.', 'Veinte flexiones mientras vienen. ¿Quién se apunta?', 'Este bíceps se llama Paco. Y este, también.', '¿Tú cuánto levantas? Es por hablar de algo.'],
  sniper: ['Hablad más bajo. Oigo vuestras neuronas.', 'Llevo la cuenta. Vais todos por detrás.', 'Viento del este. No es que os importe.', 'El tercero por la izquierda cojea. Me lo pido.', 'Os queda fatal ese casco. A todos.'],
  flamer: ['Tengo una receta de tentáculo que os morís.', '¿Alguien ha traído pan? Siempre se olvida el pan.', 'Qué bien huele el gas por la mañana.', 'A fuego lento sabe mejor. Pero no tengo paciencia.', 'Mi madre decía que no jugara con fuego. Hola, mamá.'],
  gunner: ['¡Tengo una canción pegada! ¡Tatatatatá!', '¿Habéis dicho algo? ¿No? ¡VALE!', '¡Después de esto, verbena!', '¿Quién canta? ¿Nadie? Pues canto yo.', 'Me pitan los oídos. O es un pájaro. ¡Hola, pájaro!'],
  misil: ['¿Vienen ya? ¿Y ahora? ¿Y ahora?', 'Me aburro. Y cuando me aburro, apunto.', '¿Y si disparo uno por si acaso?', 'Llevo un minuto sin explotar nada. Un minuto.', '¿Ese coche es de alguien? Es por saber.'],
  mortar: ['¿Hacia dónde era? Ah, sí. Por ahí.', 'He dejado algo en el fuego… En fin, ya da igual.', '¿Alguien ha visto mis gafas? Ah. Las llevo.', 'Yo venía a por el pan. No, ese era el Fusilero.', 'Todo lo que sube baja. Lo malo es dónde.'],
  capitan: ['Cuando hagan la película, que me haga alguien guapo.', 'Si os ponéis nerviosos, miradme a mí.', '¿Qué tal el pelo? No contestéis. Perfecto.', 'Tengo un discurso preparado. Dura dos horas.', 'Si preguntan, el plan era mío.'],
  jill: ['Tres minutos. Voy con retraso.', '¿Falta mucho? Tengo otra invasión a las seis.', 'Recargada. Aburrida. Lista.', 'Si se dan prisa, hoy ceno en casa.', 'Podríamos ir nosotros a por ellos. Digo yo.'],
  claire: ['¡Me he traído granadas para todos!', 'Le he puesto nombre a cada una. Esta es Maripili.', '¡Me encanta cuando hacen bum!', 'Esta granada hace ruidito. ¿Eso es normal?', 'Cuando acabemos, ¿hacemos una merienda?'],
  ada: ['…', 'Mucho hablar.', 'Tengo hambre.', 'Una vez hablé diez minutos. No me gustó.', 'Prefiero a los bichos. No preguntan.'],
  rebecca: ['¿Todos bebéis agua? Bebed agua.', 'Tiritas me quedan dos. Repartíos las heridas.', 'Quien se haga el valiente, que pida cita.', 'El Escopetero dice que no le duele nada. Miente.', '¿Quién ha cogido el alcohol? ¡El de curar, digo!'],
  sheva: ['Respirad hondo. Hoy llegamos todos a cenar.', 'Se está bien aquí. Si no fuera por los bichos.', 'Los oigo antes de verlos. Aún falta.', 'Contad hasta diez. Funciona. Casi siempre.', 'Qué bonito se ve todo desde detrás de una mira.'],
  ballestera: ['No me miréis.', 'Contadme un chiste. No. Mejor no.', 'Silencio. Así se les oye llegar.', 'Una vez me reí. En dos mil doce.', 'Estoy contenta. Se me nota en nada.']
}

// --- cuando se le acerca uno grande ----------------------------------------------------
const GRANDE = {
  archer: ['Para ese voy a necesitar un tronco.'],
  rifle: ['¡Ese vale por cuatro! ¡Que me lo paguen por cuatro!'],
  shotgun: ['¡Por fin uno de mi talla!'],
  sniper: ['Cuanto más grande, más difícil fallar.'],
  flamer: ['¡Ese da para toda la boda!'],
  gunner: ['¡Ese necesita un bis!'],
  misil: ['¡Ese es mío! ¡MÍO!'],
  mortar: ['¡Uy, a ese hasta yo lo veo!'],
  capitan: ['Tranquilos. Seguro que me tiene miedo.'],
  jill: ['Más grande no es más listo.'],
  claire: ['¡Qué gordito! ¡Toma, una granada!'],
  ada: ['Por fin. Uno serio.'],
  rebecca: ['A ese no lo levanto yo en camilla.'],
  sheva: ['Con calma. Cae igual que los demás.'],
  ballestera: ['Dos flechas.']
}

// --- picarse entre ellos ------------------------------------------------------------------
// Solo salen si los dos están en el campo. Dos o tres réplicas, no más.
export const DIALOGOS = [
  [['rifle', 'Capitán, ¿y lo de las horas extra?'], ['capitan', 'Te pago con mi presencia.']],
  [['rifle', '¿Tú no tienes frío sin camiseta?'], ['shotgun', '¿Tú no te cansas de quejarte?']],
  [['archer', '¿No puedes disparar más bajito?'], ['gunner', '¿QUÉ? ¡NO TE OIGO!']],
  [['sniper', 'Mortero, eso era un árbol.'], ['mortar', 'Pues ha caído de maravilla.']],
  [['flamer', '¿Cómo te gusta la carne?'], ['shotgun', 'En el brazo.']],
  [['misil', '¡Mi bum es más gordo que el tuyo!'], ['mortar', '¿Qué bum? ¿Ha habido un bum?']],
  [['rebecca', 'Esa herida hay que mirarla.'], ['shotgun', 'No es una herida. Es un bíceps.']],
  [['claire', '¡Duke, sonríe un poquito!'], ['ada', 'Estoy sonriendo.']],
  [['jill', '¿Falta mucho? Tengo prisa.'], ['rifle', 'A la cola. Yo a las ocho me piro.']],
  [['sheva', 'Respira hondo.'], ['gunner', '¡YA ESTOY RESPIRANDO!']],
  [['capitan', 'Va un tentáculo y le dice a otro…'], ['ballestera', 'No tiene gracia.'], ['capitan', '¡Si aún no he acabado!']],
  [['archer', 'Con arco, eso es de valientes.'], ['sniper', 'Con mira, eso es de listos.']],
  [['flamer', 'Doctora, me he quemado un poco.'], ['rebecca', '¿Tú? No me lo creo.']],
  [['capitan', '¿Habéis visto qué tiro?'], ['sniper', 'Ese lo he tumbado yo.']],
  [['jill', 'Menos granadas y más puntería.'], ['claire', '¡Pero si para eso son las granadas!']],
  [['ada', 'Buen arco.'], ['archer', 'Leches. Ha hablado.']],
  [['mortar', '¿Los nuestros son los verdes?'], ['rifle', 'Los verdes, no, Mortero. LOS VERDES, NO.']],
  [['misil', '¿Puedo ya?'], ['sheva', 'Todavía no.'], ['misil', '¿Y ahora?']],
  [['gunner', '¡Luego, verbena en mi casa!'], ['ada', 'Llevo hielo.']],
  [['claire', '¿Quieres ponerle nombre a esta granada?'], ['ballestera', 'Granada.']],
  [['rebecca', '¿Quién se ha comido mis vendas?'], ['flamer', '…Parecían pasta.']],
  [['shotgun', '¿Echamos un pulso?'], ['ada', 'No quiero hacerte daño.']],
  [['rifle', '¿Y si nos vamos y ya está?'], ['capitan', 'Muy gracioso. ¿Puedo ir yo?']],
  [['sniper', 'Alguien respira muy fuerte.'], ['mortar', 'Perdón. Soy yo. Creo.']],
  [['rifle', '¿Tú cobras más que yo?'], ['ballestera', 'Yo no me quejo.'], ['rifle', '¡Eso es que sí!']],
  [['shotgun', 'Toca, toca. Puro acero.'], ['jill', 'No tengo tiempo.']],
  [['claire', '¿Hacemos una carrera de explosiones?'], ['misil', '¡Pensaba que nunca lo dirías!']],
  [['mortar', '¿Quién ha apagado la luz?'], ['rebecca', 'Tienes el casco puesto del revés.']],
  [['capitan', '¿Quién es el más guapo del pelotón?'], ['sniper', 'La rata.']],
  [['flamer', 'He hecho croquetas.'], ['ada', '…Dame.']],
  [['gunner', '¡ME GUSTA TU ARCO!'], ['archer', '¡Que estoy a tu lado, leches!']],
  [['sheva', '¿Has dormido bien?'], ['jill', 'Dormir es perder el tiempo.']],
  [['ballestera', 'Shh.'], ['gunner', '¡PERDÓN!'], ['ballestera', 'Shh.']],
  [['shotgun', 'Mírame a los ojos.'], ['sniper', 'Desde aquí te veo la caries.']]
]

// --- en el combate: para quien no tiene voz grabada o juega sin sonido ---------------------
const DEL_COMBATE = {
  archer: {
    sale: ['Flechas listas. Bichos, a temblar.', 'Ni pilas, ni balas, ni ruido. Como Dios manda.', 'Abierta la veda de bichos feos.', '¿Balas? Eso es de modernos.', 'Otro día en la oficina.', 'Vengo con lo puesto y veinte flechas.', 'Ya está aquí el del palo y la cuerda.', 'A ver, ¿a quién pincho primero?'],
    baja: ['¡Pincho de alien!', '¡Diana! ¿Quién da más?', '¡Toma palo, cabezón!', '¡Y sin gastar pólvora!', 'Uno menos. Apuntadlo.', '¡Brocheta!', '¡Y la flecha la quiero de vuelta!', '¡Eso, por feo!', '¡Ni con ruido ni con nada!', '¡Otro alfiletero!'],
    herido: ['¡Que yo soy de lejos, leches!', '¡Quitádmelos de encima, que me comen!', '¡Esto no salía en Robin Hood!', '¡Oye, que muerden!', '¡Un poquito de espacio, hombre!'],
    mejora: ['Robin Hood, a mi lado, un pringado.', 'Cuerda nueva. Esto ya es otra cosa.', 'Flechas nuevas. Huelen a bicho muerto.']
  },
  rifle: {
    sale: ['¡A currar, que hay bichos!', '¿Esto se paga como hora extra?', 'Fusilero listo. ¿Dónde están esos feos?', 'Yo había bajado a por el pan, y mira.', 'Venga, rapidito, que a las ocho me piro.', 'Vale, ya voy, ya voy.', 'Que conste que hoy libraba.', '¿Hay dietas, por lo menos?'],
    baja: ['¡A tu planeta, guapo!', '¡Chúpate esa!', '¡Que pase el siguiente pringado!', '¡Toma ya! ¿Lo habéis visto o qué?', 'Uno más y me cojo el puente.', '¡Hala, a cascarla!', '¡Ese va a la factura!', '¡Con IVA!', '¡Y sin cobrar plus de peligrosidad!', '¡Uno menos y sigo siendo pobre!'],
    herido: ['¡Que me muerden el culo!', '¡Joder, una ayudita!', '¡Esto no venía en el contrato!', '¡Esto es accidente laboral!', '¡Que llamo al sindicato!'],
    mejora: ['¡Ahora sí que la lío!', 'Muy bonito. ¿Y la subida de sueldo para cuándo?', 'Fusil nuevo, sueldo viejo.']
  },
  shotgun: {
    sale: ['¡Que se acerquen, que tengo hambre!', '¿Quién quiere perdigones en la cara?', 'Hoy toca pierna. Y bicho.', 'Mirad qué brazos. Ahora mirad qué escopeta.', '¿Camiseta? Para qué.', '¡Aquí llega el armario!', 'Calentamiento hecho. ¿Dónde están?', '¡Sujetadme la camiseta! Ah, que no llevo.'],
    baja: ['¡Trágate esa!', '¡Hecho papilla!', '¡Y con propina, feo!', '¡Esto cuenta como cardio!', '¡Venga, otra serie!', '¡A la lona!', '¡Ni para calentar!', '¡Una más, que no se diga!', '¡Te falta gimnasio, bicho!', '¡Eso va por mis abdominales!'],
    herido: ['¡De uno en uno, sin colarse!', '¡Aguanto, pero no soy de piedra!', '¡Eh, eh, que esto es músculo, no comida!', '¡Los pezones no, animal!', '¡Me vas a dejar marca, desgraciado!'],
    mejora: ['Más plomo. Casi lloro.', 'Batido de proteínas y cartuchos nuevos. Día perfecto.', 'Mirad esto. No, la escopeta no. Bueno, también.']
  },
  sniper: {
    sale: ['Silencio, que trabaja la artista.', 'A ese le veo hasta los empastes.', 'Tengo visual. Y madre mía, qué feos.', 'No me habléis, que estoy apuntando.', 'Elegid vosotros cuál. Me da igual, caen todos.', 'Vale. ¿Quién sobra?', 'Apartad la cabeza, gracias.', 'Ya he llegado. Podéis dejar de fallar.'],
    baja: ['Buenas noches, guapo.', 'Ni se ha enterado, el pobre.', 'Entre ceja y ceja.', 'Uy. Bueno, ese ya no.', '¿Alguien lleva la cuenta? Porque yo sí.', 'Hala, a dormir.', 'Y eso sin mirar. Casi.', 'Qué lástima. No.', 'Apuntadme otro.', 'Le he hecho un favor, con esa cara.'],
    herido: ['¡Esto de cerca es una guarrada!', '¡Me han pillado! ¡Qué mala educación!', '¡Que yo trabajo a doscientos metros, no a dos!', '¡Eh, que me babea la mira!', '¡Fuera, que me mueves el pulso!'],
    mejora: ['Ahora les cuento las pestañas.', 'Mira tú: otra mira.', 'Bien. Ya no tenéis excusa. Yo tampoco la necesitaba.']
  },
  flamer: {
    sale: ['¿Alguien ha pedido barbacoa?', '¡Hora de asar bichos!', '¡Hoy ceno alien a la brasa!', 'Traed el pan, que el fuego lo pongo yo.', '¿Tenéis frío? Ya no.', '¿Poco hecho o muy hecho?', '¡Encended, que me aburro!', '¡Marchando una de tentáculos!'],
    baja: ['¡Vuelta y vuelta!', '¡Bien churruscado!', '¡Huele a pollo quemado!', '¡Al punto, como a mí me gusta!', 'Uy, ese se me ha pasado un poco.', '¡Oído cocina!', '¡Crujiente por fuera!', '¡A la mesa!', '¡Le faltaba sal!', '¡Socarrat de alien!'],
    herido: ['¡Que el que quema soy yo!', '¡Atrás, bichos, que os hago chicharrones!', '¡Que alguien me apague! ¡Es broma, es broma!', '¡Las manos fuera de la cocina!', '¡Que no soy el menú!'],
    mejora: ['¡Más gasolina! ¡Qué feliz soy!', 'Ahora con fuego de dos sabores.', 'Fuego nuevo. Me voy a emocionar.']
  },
  gunner: {
    sale: ['¡A hacer ruido, que es gratis!', '¡Hoy llueve plomo!', '¡Vecinos, perdonad el escándalo!', '¡Subid el volumen!', '¿Una bala o mil? Mil. Siempre mil.', '¡Que empiece la fiesta!', '¿Cómo? ¿Que dispare? ¡Pues claro!', '¡Abrid paso, que vengo cargado!'],
    baja: ['¡Caen como moscas!', '¡Y aún me sobran balas!', '¡Colador de alien!', '¡Esto es un concierto y yo soy el batería!', '¡Otra, otra, otra!', '¡Temazo!', '¡Ese no llega al estribillo!', '¡Dale, dale, dale!', '¡Más agujeros que un queso!', '¿Le he dado? ¡Con tanto ruido, ni idea!'],
    herido: ['¡Que no doy abasto, leches!', '¡Se me suben a la chepa!', '¡Que se me calienta el cañón y la paciencia!', '¡Que me pisáis los cables!', '¡Atrás, que esto es zona vip!'],
    mejora: ['¡Más balas por segundo, más alegría!', '¡Esto ya no es un arma, es una fiesta!', '¡Ahora sí que no me oye nadie!']
  },
  misil: {
    sale: ['¡Apartad, que salpica!', '¡Correo urgente para los feos!', '¡Traigo fuegos artificiales!', '¿Uno pequeñito? No tengo pequeñitos.', 'Tapaos los oídos, que empiezo.', '¿Dónde aprieto? ¡Aquí, aquí!', '¡Dejadme a mí, dejadme a mí!', 'Hoy no me he traído nada flojito.'],
    baja: ['¡Bum! ¡Adiós, guapo!', '¡A volar, bonito!', '¡Quedó en trocitos!', '¡Y los de al lado también, de regalo!', '¡Qué gustito!', '¡Confeti!', '¿Habéis visto eso? ¿Lo habéis visto?', '¡Ahí queda eso!', '¡Otro, otro, quiero otro!', '¡Limpieza general!'],
    herido: ['¡Tan cerca no, que volamos todos!', '¡Esperad, que estoy recargando!', '¡Que esto no se dispara a un palmo, animales!', '¡Que os tiro el tubo a la cabeza!', '¡Quita, bicho, que me tapas la vista!'],
    mejora: ['Ahora el bum es más gordo.', 'Misiles nuevos. Que alguien me sujete.', '¡Es más grande! ¡Es más grande!']
  },
  mortar: {
    sale: ['¡Cuidado, que caen cosas!', 'A ojo... más o menos por ahí.', '¡Ojo al cielo, feos!', '¿Dónde había que tirar? Bah, da igual.', 'Mis gafas... ¿alguien ha visto mis gafas?', 'Ya estoy. ¿Qué día es hoy?', '¿Esto va para arriba? Vale, vale.', 'Buenas. ¿Es aquí lo de los bichos?'],
    baja: ['¡Y eso que tiraba a ojo!', '¡Les llovió encima!', '¡Tortilla de alien!', '¿Le he dado? ¡Le he dado!', 'Apuntaba al de al lado, pero bueno, vale.', '¡Uy! ¿He sido yo?', '¡Le he dado a algo!', '¡Bingo! ¿O era línea?', '¡Ese no era, pero me vale!', '¡Toma pedrada!'],
    herido: ['¡Que yo tiro de lejos, quita!', '¡Me rodean! ¡Qué pesados!', '¡No me empujes, que se me tuerce el tubo!', '¿Quién me toca? ¡Ay, madre!', '¡Señora, haga el favor!'],
    mejora: ['Más lejos y más gordo.', 'Tubo nuevo. Ahora fallo con más estilo.', 'Qué bonito. ¿Por dónde se coge?']
  },
  capitan: {
    sale: ['¡Tranquilos, ya ha llegado el jefe!', '¡Capitán Cuervo! Los autógrafos, luego.', '¡Conmigo, inútiles! Con cariño.', 'Que no cunda el pánico: estoy yo.', '¡Formad! Y sacadme por mi lado bueno.', 'Ya podéis respirar. He venido.', '¿Me habíais echado de menos? Lo sé.', 'Poned música, que entro yo.'],
    baja: ['¡Así se hace! Tomad nota.', '¡Aprended, novatos!', '¡Otro para mi colección!', '¿Lo habéis grabado? Ponedlo a cámara lenta.', 'Fácil. Como todo lo que hago.', '¡De nada!', '¡Y con esta cara!', '¡Eso se enseña, pero no se aprende!', '¡Qué bueno soy, madre mía!', '¡Para mis memorias!'],
    herido: ['¡Es solo un rasguño!', '¡No me duele, es que grito así!', '¡Al uniforme no, que es nuevo!', '¡La cara no! ¡La cara no!', '¡Que alguien me cubra! ¡A mí primero!'],
    mejora: ['Más medallas. Ya no me caben.', 'Lo sé, lo sé. Soy el mejor.', 'Imposible mejorarme. Y mira.']
  },
  jill: {
    sale: ['Apartad, que tengo prisa.', 'Yo me encargo. Como siempre.', 'Valeria al aparato. ¿A quién hay que reventar?', 'Diez minutos y me voy. Ni uno más.', '¿Esto es todo? Pensaba que era una invasión.', 'Venga, que he dejado el coche en doble fila.', 'Rapidito, que no tengo todo el día.', '¿Dónde? ¿Cuántos? Vale.'],
    baja: ['¿Eso era todo?', 'Demasiado fácil. Me aburro.', 'Siguiente.', 'Sin despeinarme.', 'Y ese, por mirarme mal.', 'Hecho.', 'El siguiente, por favor.', 'Dos segundos. Voy lenta.', 'Tachado de la lista.', 'Ale, circulando.'],
    herido: ['¡Vale, esto ya no tiene gracia!', '¡Quitadme a estos babosos!', '¡Me cago en la mar, qué babas!', '¡Me estás haciendo perder el tiempo!', '¡Quita, que llego tarde!'],
    mejora: ['Pistola a punto. Agarraos.', 'Más rápida todavía. Pobres.', 'Bien. Así acabo antes.']
  },
  claire: {
    sale: ['¿Quién quiere una granada?', 'Esto va a arder. Y me encanta.', '¡Carla, lista! ¡Corred, feos!', '¡Uy, qué ganas tenía!', 'Las granadas son como las pipas: no puedes tirar solo una.', '¡Hola, feos! ¡Os traigo una cosita!', '¡Hoy va a ser un día precioso!', '¡Una para ti, otra para ti!'],
    baja: ['¡Toma esa!', '¡Chamuscado!', '¡Y no vuelvas, baboso!', '¡Bum! Perdón. ¡Bum!', '¡Esa me ha quedado preciosa!', '¡Ay, qué bonito ha quedado!', '¡Pum, pum y pum!', '¡Repartido!', '¡Ese ha volado de maravilla!', '¡Gracias por venir!'],
    herido: ['¡Oye, de uno en uno!', '¡Ya, ya, qué intensos!', '¡Que me despeinas, bicho!', '¡Eso no se hace, malo!', '¡Que me aplastas las granadas!'],
    mejora: ['Granadas nuevas. Qué ilusión.', 'Ahora rebotan. Esto va a ser divertidísimo.', '¡Huelen a nuevas! ¡Mirad, mirad!']
  },
  ada: {
    sale: ['Duke. Con eso basta.', 'Seis balas. Sobran cuatro.', 'Vaya, vaya. Tenemos visita.', 'Mi revólver y yo. Lo demás sobra.', 'Al lío.', 'Ya.', 'Apartad.', 'Me habéis despertado.'],
    baja: ['Fuera de mi vista.', 'Ni he pestañeado.', 'Al suelo, feo.', 'Ese no vuelve.', 'Siguiente. Si se atreve.', 'Blandito.', 'Uno.', 'Eso ha sonado bien.', 'No me ha durado nada.', 'Feo y lento.'],
    herido: ['¿Eso era un golpe?', 'Me estás cabreando, bicho.', 'Una cicatriz más. Ya ni las cuento.', 'Cosquillas.', 'Ahora sí me he enfadado.'],
    mejora: ['Revólver más gordo. Como yo.', 'Ahora sí. Ahora sí.', 'Pesa más. Mejor.']
  },
  rebecca: {
    sale: ['¡Aguantad, que traigo vendas!', '¡Rita, médica! Aquí no se muere nadie sin mi permiso.', 'Botiquín listo. Y la metralleta también.', 'Pedid cita, que hoy voy a tope.', 'Hoy curo yo y disparo yo. Doble turno.', 'A ver, ¿quién se queja hoy?', '¡Buenos días, pacientes!', 'He dejado la consulta llena por vosotros.'],
    baja: ['¡Y sin receta!', '¡A ese no lo curo!', '¡Diagnóstico: bien muerto!', 'Alta voluntaria. Para siempre.', 'Tómate esto cada ocho horas. Ah, no, que ya no hace falta.', '¡Ese ya no necesita cita!', 'Hora de la muerte: ahora mismo.', '¡Vacunado!', 'Muy malo, muy malo. Bueno, muerto.', '¡Que pase el siguiente!'],
    herido: ['¿Hay un médico por aquí? Ah, que soy yo.', '¡Ahora la herida soy yo!', '¡Esto me lo cojo de baja!', '¡Que alguien me sople la herida!', '¡Muerde! ¡Y a saber dónde ha estado esa boca!'],
    mejora: ['Vendas nuevas. Qué lujo.', 'Más tiritas y más balas. Equilibrio.', 'Material nuevo. En la sanidad pública no me lo creen.']
  },
  sheva: {
    sale: ['A ver quién asoma la cabeza.', 'Shani, cubriendo el flanco.', 'Objetivo fijado. Pobrecito.', 'Respira... y no falles. Facilito.', 'Vosotros a lo vuestro, que yo vigilo.', 'Tranquilos. Hay balas para todos.', 'Buen sitio. Me lo quedo.', 'Sin prisa. Ya vienen ellos.'],
    baja: ['Ese ya no molesta.', 'Camino despejado. De nada.', 'Abatido. Siguiente.', 'Ni lo ha visto venir.', 'Lo siento. Bueno, no.', 'Con calma y buena letra.', 'Descansa.', 'Así, sin despeinarse.', 'Uno. Y sigo con el pulso igual.', 'Ya está. Ya pasó.'],
    herido: ['¡Los tengo encima! ¡Qué confianzas!', '¡Me alcanzan!', '¡Eh, que este sitio es mío, buscaos otro!', 'Vale. Esto ya me altera un poquito.', '¡Sin empujar, por favor!'],
    mejora: ['Fusil calibrado. Corred.', 'Más precisión. Como si hiciera falta.', 'Muy bien. Sin prisas, pero muy bien.']
  },
  ballestera: {
    sale: ['Sin sonrisas. Sin fallos.', 'Una flecha, un bicho.', 'No intentéis hacerme reír. No funciona.', 'Ballesta cargada.', 'Silencio. Así se les oye llegar.', 'He venido a trabajar.', 'Menos risas.', 'Diez virotes. Diez bichos.'],
    baja: ['Clavado.', 'A la pared.', 'Uno menos.', 'Ni un ruido.', 'Bonito. Para la colección.', 'Correcto.', 'Previsible.', 'Al montón.', 'No aplaudáis.', 'Quieto. Así.'],
    herido: ['Esto no me gusta nada.', '¡Atrás!', '¡Fuera de mi espacio!', 'Eso ha sido de mala educación.', 'Tócame otra vez y verás.'],
    mejora: ['Más tensión en la cuerda.', 'Mejor. Mucho mejor.', 'Aceptable.']
  }
}

// Una frase de `clave` para ese momento, sin repetir hasta gastar casi todas.
const DE = { rataVe: k => RATA[k]?.ve, rataSigue: k => RATA[k]?.sigue, solo: k => A_SOLAS[k], grande: k => GRANDE[k], faunaRemate: k => REMATE[k] }
export function fraseDe (clave, momento) {
  const lista = DE[momento]?.(clave) ?? DEL_COMBATE[clave]?.[momento]
  if (!lista?.length) return null
  return lista[escoger('t:' + clave + '|' + momento, lista.length, i => esDeDinero(lista[i]))]
}
export const HABLAN = Object.keys(RATA)

// Todo lo que puede llegar a decir uno, por momentos. De aquí lo saca
// `herramientas/voces/frases.mjs` para grabarlo: una sola lista para lo escrito y
// para lo hablado, que con dos acababan diciendo cosas distintas.
export function guionDe (clave) {
  const pique = [...new Set(DIALOGOS.flatMap(d => d.filter(([k]) => k === clave).map(([, frase]) => frase)))]
  return { ...DEL_COMBATE[clave], rataVe: RATA[clave].ve, rataSigue: RATA[clave].sigue, solo: A_SOLAS[clave], grande: GRANDE[clave], pique, fauna: Object.values(FAUNA).flatMap(a => a[clave] ?? []), faunaRemate: REMATE[clave] ?? [] }
}

// El nombre corto de una frase en `src/voces.json`: así el juego encuentra su
// grabación por el TEXTO, y si alguien cambia una frase y no la graba, sale solo
// escrita en vez de sonar otra.
export function senaDe (texto) {
  let h = 5381
  for (let i = 0; i < texto.length; i++) h = (h * 33 ^ texto.charCodeAt(i)) >>> 0
  return h.toString(36)
}
