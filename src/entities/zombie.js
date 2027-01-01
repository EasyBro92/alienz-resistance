import { buildZombieMesh } from '../assets.js'
import { laneX } from '../world.js'
import { createHealthBar } from './healthbar.js'
import { FIELD, CORAZA } from '../config.js'

let nextId = 1

// A qué distancia se planta a pegar. LA MADRE, más lejos (29/12): con la cuenta de
// los demás se metía encima del soldado, que quedaba debajo de su barriga; sus
// patas de delante llegan de sobra.
// El Saltador y el Encostrado abultan mucho por delante: con lo de los demás, el
// soldado se les metía dentro al dar el culatazo.
export const alcanceDe = spec => (spec.rangedAttack ?? (spec.boss ? 2.9 : spec.salta || spec.armor ? 1.25 : (spec.scale ?? 1) > 1.15 ? 1.1 : 0.95)) + (spec.scale ?? 1) * 0.35

// Lo que dura el respingo del golpe. Más largo se convierte en un baile y tapa
// el ciclo de andar; más corto no llega a verse en un móvil.
const GOLPE_DURA = 0.18

export async function createZombie (key, spec, lane, waveScale = 1) {
  const mesh = await buildZombieMesh(key, spec)
  const jitter = (Math.random() - 0.5) * FIELD.laneWidth * 0.3
  // Su sitio final: el carril que le toca. Pero NO es donde aparece.
  const xCarril = laneX(lane) + jitter

  // Se sale por el centro de la rampa, porque es una nave y no un muelle de
  // carga: la plancha mide 7,2 y la carretera 12, así que salir ya en el carril
  // dejaba a los de los extremos apareciendo en el aire, al lado de la rampa.
  //
  // El abanico es pequeño —un poco a cada lado según el carril de destino— y
  // sirve para dos cosas: que no salgan los cinco pisándose por el mismo punto,
  // y que cada uno empiece a tirar hacia su lado desde el primer paso, así que
  // el reparto de después ya viene encarrilado en vez de ser un cruce de todos
  // con todos.
  // Bajando por la grada no hay rampa que respetar: el escalón es ancho, así
  // que cada uno aparece ya en la vertical de su carril y baja en fila. Se ve
  // bajar a la horda repartida por la escalera en vez de en un hilo por el
  // centro.
  // Y si la misión los saca por una puerta ESTRECHA (la fortaleza de Alejandría,
  // el pilono de Karnak), vienen en abanico cerrado hasta cruzarla
  // (`entrada.abanico` en la misión: cuánto se separan y hasta qué z) y se abren
  // a su carril después, igual que al pisar el suelo desde la nave.
  const centro = (FIELD.lanes - 1) / 2
  const xSalida = FIELD.abanico ? (lane - centro) * FIELD.abanico.ancho + jitter * 0.3
    : FIELD.porElFondo ? xCarril : (lane - centro) * 0.62 + jitter * 0.5
  mesh.position.set(xSalida, 0, FIELD.entradaZ - Math.random() * (FIELD.entradaAncho ?? 6))
  mesh.rotation.y = Math.PI // mirando hacia la base

  // El Escarbador baja de la nave como los demás; al pisar suelo firme cava,
  // viaja hundido y sale detrás de la línea (ver `cavar` en el bucle de main.js).

  const maxHp = Math.round(spec.hp * waveScale)
  // Ancho y altura NOMINALES, sin multiplicar por la escala del bicho: la barra
  // cuelga de la figura y ya hereda su escala. Al multiplicar aquí también, la
  // del Coloso salía elevada al cuadrado y le quedaba flotando a diez metros
  // sobre la cabeza.
  const bar = createHealthBar(spec.boss ? 2.2 : 1.5, spec.boss ? 1.85 : 2.55)
  mesh.add(bar.group)

  return {
    id: nextId++,
    kind: 'zombie',
    key,
    spec,
    lane,
    mesh,
    bar,
    hp: maxHp,
    maxHp,
    dead: false,
    target: null,
    attackCd: 0,
    // Daño encajado desde el último cartel, y cuánto falta para el siguiente.
    // Un ametrallador dispara once veces por segundo: un número por disparo era
    // una nevada ilegible. Se acumula y sale una cifra sola cada poco.
    dañoAcumulado: 0,
    golpe: 0,
    golpeFuerza: 0,
    golpeNuevo: false,
    tDaño: 0,
    // Lastre: lo que le frena y cuánto le queda. La flecha del arquero se clava
    // y el ametrallador suprime; los dos escriben aquí y gana el más fuerte,
    // que si no, dos fuentes flojas se multiplicaban y lo dejaban parado.
    lastre: 1,
    // Altura del suelo bajo los pies. La pone el bucle: cero en el asfalto, la
    // plancha de la rampa mientras están saliendo de la nave.
    suelo: 0,
    // A dónde tiene que acabar yendo, y si todavía le queda camino lateral.
    // Se reparten al PISAR el asfalto, no en la rampa: abrirse en la plancha
    // les haría salirse de ella por el costado.
    xCarril,
    repartiendo: true,
    tLastre: 0,

    // Saltador: cuánto le falta para poder volver a saltar, y el salto en curso.
    saltoCd: 1.5,
    salto: null,
    // Injertadora: reloj de su propio injerto.
    tInjerto: Math.random() * 1.2,
    // Escarbador: en qué punto va ('llegar', 'cavando', 'tunel', 'saliendo'),
    // si está bajo tierra y el suelo roto que va dejando (`rastro`).
    // `meta`: lo que anda tras bajar de la nave antes de cavar (antes cavaba a
    // un paso de la rampa y parecía que escarbaba en la plancha). `hasta`: dónde
    // sale, siempre detrás de la primera fila pero no siempre en el mismo sitio.
    cavar: spec.escarba
      ? { estado: 'llegar', t: 0, andado: 0, ultimoZ: 0, tocable: false, meta: 3 + Math.random() * 6, hasta: -8.2 + Math.random() * 9.6 }
      : null,
    bajoTierra: false,
    rastro: null,
    walkPhase: Math.random() * Math.PI * 2,
    // La pelea (main.js): si está pegando, si hace cola sin sitio para pegar
    // (`parado`, cualquiera de las dos), hacia dónde se encara y el tumbo que le
    // da un culatazo.
    peleando: false,
    esperando: false,
    parado: false,
    encara: null,
    tumbo: 0,
    tumboF: 0,

    get z () { return this.mesh.position.z },

    // Cuánto (0-1) puede moverse YA hacia un lado: lo que se haya girado hacia él.
    // Primero vuelve el cuerpo y luego va; al revés, los primeros pasos eran de
    // costado (01/01/2027). Apunta además hacia dónde quiere ir, que es lo que gira.
    deLado (dx) {
      if (Math.abs(dx) < 1e-5) return 1
      this.quiereX = Math.sign(dx) * this.velocidad * 0.5
      const g = (this.giroRuina ?? 0) * Math.sign(dx)
      return Math.max(0.12, Math.min(1, g / 0.3))
    },

    // Velocidad real de este fotograma, con el lastre aplicado. Bajo tierra va
    // más rápido: es lo que hace que el Escarbador sorprenda de verdad y no dé
    // tiempo a recolocar media línea antes de que asome.
    get velocidad () {
      const base = this.spec.speed * (this.bajoTierra ? (this.spec.escarba.prisa ?? 1) : 1)
      return base * (this.tLastre > 0 ? this.lastre : 1) * this.prisaDeEntrada * FIELD.ritmo
    },

    // La prisa de la entrada: donde nacen sin que se les vea, vienen deprisa y
    // van frenando hasta su paso antes de salir a la vista. Nació para Milán y
    // llegó a llevarla media campaña, pero A LA VISTA se leía mal (Isidro, 10/10:
    // «vienen corriendo pero luego se ralentizan»): ahora solo la lleva el
    // portaaviones, donde corren bajo la cubierta y nadie los ve. Los demás mapas
    // de entrada lejana van siempre a un mismo paso, algo más vivo (`FIELD.ritmo`).
    get prisaDeEntrada () {
      const p = FIELD.prisa
      const z = this.mesh.position.z
      if (!p || z >= p.hasta) return 1
      const t = Math.min(1, (p.hasta - z) / (p.hasta - p.desde))
      return 1 + (p.por - 1) * t
    },

    // Mientras está bajo tierra o en el aire nadie le dispara ni le bloquea el
    // paso: si no, un Saltador recibía el mordisco a mitad de vuelo y un
    // Escarbador moría sin haber salido, que es justo lo contrario de lo suyo.
    // El Escarbador tampoco mientras baja de la rampa y cava: antes ya salía
    // hundido, y dejarle tocable ahí cambiaría lo que aguanta.
    // Andando por el suelo, antes de cavar, sí se le puede disparar; al salir,
    // no hasta que ha salido del todo: le mataban a medio asomar, sin llegar a
    // verse qué era.
    // Los brincos con que avanza el Saltador (`libre`) no cuentan: son su forma
    // de andar, y en el aire se le dispara igual. Solo le hace intocable el
    // salto de verdad, el que pasa por encima de una barrera o de la ruina.
    // Ni mientras está BAJO LA CUBIERTA, en el hangar o subiendo en el ascensor
    // (el portaaviones): dispararle ahí sería disparar a través del suelo.
    get intocable () {
      return this.bajoTierra || (!!this.salto && !this.salto.libre) || (!!this.cavar && !this.cavar.tocable) ||
        (!!FIELD.ascensor && this.mesh.position.z < FIELD.ascensor.zBorde && this.suelo < -0.4)
    },

    curar (n) {
      if (this.hp >= this.maxHp) return 0
      const antes = this.hp
      this.hp = Math.min(this.maxHp, this.hp + n)
      this.bar.set(this.hp / this.maxHp)
      return this.hp - antes
    },

    frenar (factor, dura) {
      if (factor < this.lastre || this.tLastre <= 0) this.lastre = factor
      this.tLastre = Math.max(this.tLastre, dura)
    },

    // La coraza de resina (ver `CORAZA` en config.js): la pone `acorazar` al
    // nacer; mientras le quede, las balas pasan a medias y solo lo que revienta
    // o quema (`rompe`) la va gastando.
    coraza: 0,
    corazaMax: 0,
    corazaRota: false,

    hurt (amount, pierce = 0, rompe = false) {
      if (this.coraza > 0) {
        // Lo que le quita a la coraza este golpe, y lo que sobra si la rompe
        // (devuelto a daño normal: la proporción inversa).
        const k = rompe ? CORAZA.revienta : CORAZA.balas
        const gasta = Math.min(this.coraza, amount * k)
        this.coraza -= gasta
        amount -= gasta / k
        if (this.coraza <= 0.0001) { this.coraza = 0; this.corazaRota = true }
        this.bar.coraza(this.coraza / this.corazaMax)
        if (amount <= 0) {
          this.golpe = GOLPE_DURA
          this.golpeFuerza = 0.3
          this.golpeNuevo = true
          return 0
        }
      }
      // El blindaje reduce el daño salvo que el arma perfore.
      const armor = (this.spec.armor ?? 0) * (1 - pierce)
      const real = amount * (1 - armor)
      this.hp -= real
      this.dañoAcumulado += real
      this.bar.set(this.hp / this.maxHp)
      // Acusa el golpe: se sacude y retrocede un instante. Sin esto, dispararle
      // a un huésped no se distinguía de no dispararle hasta que caía muerto.
      // La fuerza va con lo que le has quitado de su vida, no con el daño en
      // bruto: al Coloso un fusilazo lo despeina, al Portador lo dobla.
      this.golpe = GOLPE_DURA
      this.golpeFuerza = Math.min(1, 0.25 + (real / this.maxHp) * 3)
      this.golpeNuevo = true
      if (this.hp <= 0) this.dead = true
      return real
    },

    update (dt, camera, walking = true) {
      // Bajo tierra no hay barra que enseñar: no se le ve, no se le puede tocar.
      this.bar.group.visible = this.bar.group.visible && !this.bajoTierra
      this.bar.face(camera, dt)

      // El respingo del golpe. La figura se echa atrás y se dobla, y vuelve a su
      // sitio sola: va sobre la figura y no sobre el grupo, que es quien lleva
      // el avance por el carril.
      if (this.golpe > 0) {
        this.golpe = Math.max(0, this.golpe - dt)
        const k = this.golpe / GOLPE_DURA
        const f = this.mesh.userData.figura
        const doblez = Math.sin(k * Math.PI) * 0.16 * this.golpeFuerza
        if (f) {
          f.position.z = -k * 0.2 * this.golpeFuerza
          f.rotation.x = doblez
        } else {
          this.mesh.rotation.x = doblez
        }
        if (this.golpe === 0) {
          if (f) { f.position.z = 0; f.rotation.x = 0 } else this.mesh.rotation.x = 0
        }
      }

      if (this.tLastre > 0) {
        this.tLastre -= dt
        if (this.tLastre <= 0) this.lastre = 1
      }

      // Ciclo de andares: las piernas van a contrafase y el cuerpo sube en cada
      // paso. Es lo que separa "figura deslizándose" de "cosa que camina".
      // Con esqueleto, los grandes dan pasos más largos y lentos: al mismo ritmo
      // que un huésped pequeño, el Coloso trotaba como un juguete de cuerda.
      const rig = this.mesh.userData.esqueleto
      // El paso va con lo que de verdad anda (también lo que se abre de lado al
      // bajar de la nave o lo que le empujan), no solo con su avance: si no, al
      // repartirse a su carril los pies iban más despacio que el cuerpo y patinaba.
      // Quien hace cola no anda: sin esto corría en el sitio contra la espalda
      // del de delante.
      const marcha = this.esperando ? Math.min(this.vReal ?? 0, this.velocidad)
        : Math.max(this.velocidad, Math.min(this.vReal ?? 0, this.velocidad * 2))
      if (walking) this.walkPhase += dt * marcha * (rig ? 2.6 / (this.spec.scale ?? 1) : 3.4)
      else this.walkPhase += dt * 5   // al atacar, zarpazos rápidos

      const swing = Math.sin(this.walkPhase)
      // Los modelos de Meshy se animan solos con su esqueleto automático (ver
      // `alienDeMeshy` en assets.js): solo necesitan saber esto.
      this.mesh.userData.andando = walking
      this.mesh.userData.fasePaso = this.walkPhase
      this.mesh.userData.esperando = this.esperando && walking
      this.tumbo = Math.max(0, this.tumbo - dt * 2.4)
      // Sube en una décima y vuelve despacio: de golpe, la figura daba un salto.
      const ido = this.tumbo / (this.tumboF || 1)
      this.mesh.userData.tumbo = this.tumboF * (ido > 0.75 ? (1 - ido) / 0.25 : ido / 0.75)
      const limbs = this.mesh.userData.limbs
      if (limbs) {
        const lag = Math.sin(this.walkPhase - 0.7)   // la rodilla va con retraso
        if (walking) {
          limbs.legL.rotation.x = swing * 0.6
          limbs.legR.rotation.x = -swing * 0.6
          // Rodillas: solo se dobla la pierna que va hacia atrás, como al andar.
          limbs.legL.userData.lower.rotation.x = limbs.legL.userData.restBend - Math.max(0, -lag) * 0.7
          limbs.legR.userData.lower.rotation.x = limbs.legR.userData.restBend - Math.max(0, lag) * 0.7
          limbs.armL.rotation.x = 1.32 + swing * 0.1
          limbs.armR.rotation.x = 1.2 - swing * 0.1
          limbs.armL.userData.lower.rotation.x = limbs.armL.userData.restBend + swing * 0.12
          limbs.armR.userData.lower.rotation.x = limbs.armR.userData.restBend - swing * 0.12
        } else {
          // atacando: los brazos suben y bajan a dentelladas, cerrando el codo
          const a = Math.abs(swing)
          const b = Math.abs(Math.sin(this.walkPhase + 0.6))
          limbs.armL.rotation.x = 1.9 - a * 0.75
          limbs.armR.rotation.x = 1.9 - b * 0.75
          limbs.armL.userData.lower.rotation.x = -0.2 - a * 0.6
          limbs.armR.userData.lower.rotation.x = -0.2 - b * 0.6
        }
      }

      const lean = this.mesh.userData.lean
      if (lean) lean.rotation.z = swing * 0.07

      // --- reparto a los carriles -------------------------------------------
      // En cuanto tocan la carretera se van abriendo hacia su carril. Se mueve
      // por PASOS y no fijando la x: el sistema de estorbo entre huéspedes
      // también escribe ahí, y sobrescribirla de golpe deshacía sus empujones y
      // volvían a meterse unos dentro de otros.
      // Con puerta estrecha (`FIELD.abanico`), no antes de haberla cruzado.
      if (this.repartiendo && !this.suelo && !(FIELD.abanico && this.mesh.position.z < FIELD.abanico.hasta)) {
        const dx = this.xCarril - this.mesh.position.x
        // Se abre a la mitad de lo que avanza: el desvío queda en diagonal
        // suave, no en un giro de noventa grados nada más pisar el suelo.
        const paso = this.velocidad * 0.5 * dt * this.deLado(dx)
        if (Math.abs(dx) <= paso) {
          this.mesh.position.x = this.xCarril
          this.repartiendo = false
        } else {
          this.mesh.position.x += Math.sign(dx) * paso
        }
      }

      // --- rodear la ruina ---------------------------------------------------
      // En el Coliseo hay columnas caídas en medio del campo (Isidro: «pon alguna
      // ruina en medio y que los alienz la esquiven»). Al acercarse se abren
      // hacia el lado que les pilla más cerca y vuelven a su carril al pasarla.
      // Se suma la DIFERENCIA con el fotograma anterior, no se fija la x: así
      // convive con el reparto de arriba y con los empujones entre ellos.
      // El Saltador no la rodea: la salta (lo lleva el bucle de main.js).
      //
      // Lo mismo vale para las COLUMNAS del Partenón (`columnas` en la misión de
      // Atenas, 06/10): los alienz salen del templo y cada carril pasa por su
      // hueco. Esas las esquivan todos, también el Saltador, que una columna de
      // siete metros no se salta. Si hay varios estorbos manda el que más aparta
      // (no se suman: dos columnas en fila apartarían el doble).
      const ruina = FIELD.ruina
      const columnas = FIELD.columnas
      if ((ruina || columnas) && !this.bajoTierra) {
        let desvio = 0
        const apartar = (o) => {
          const lejos = Math.abs(this.mesh.position.z - o.z)
          const dx = this.xCarril - o.x
          const falta = Math.max(0, o.radio - Math.abs(dx))
          // Empieza a abrirse con tiempo (tres radios y medio antes) y ya va del
          // todo abierto al llegar a su altura: una curva larga, no un quiebro.
          const t = Math.max(0, Math.min(1, (o.radio * 3.5 - lejos) / (o.radio * 2.5)))
          const d = (dx >= 0 ? 1 : -1) * falta * t * t * (3 - 2 * t)
          if (Math.abs(d) > Math.abs(desvio)) desvio = d
        }
        if (ruina && !this.spec.salta) apartar(ruina)
        if (columnas) for (const c of columnas) apartar(c)
        // Lo que no quepa aún (está girando) se queda a deber para el siguiente.
        const debe = desvio - (this.desvioRuina ?? 0)
        const lado = debe * this.deLado(debe)
        this.mesh.position.x += lado
        this.desvioRuina = (this.desvioRuina ?? 0) + lado
      }

      // --- mirar hacia donde va ----------------------------------------------
      // Primero fue solo al rodear la ruina de Roma (Isidro: «lo hacen como si
      // solo chocaran, quiero que se giren»). 20/12, otra vez: «justo al salir de
      // las naves se desplazan lateralmente sin mover bien los pies». Al bajar de
      // la rampa se abren a su carril de lado y seguían mirando al frente. Ahora
      // vale para todo lo que los mueve (el reparto, la ruina, las columnas, los
      // empujones entre ellos): el rumbo sale de cuánto se movió de verdad desde
      // el fotograma anterior, se alcanza poco a poco y al girar se inclina un
      // punto, como quien toma una curva andando. Un salto de sitio (el Saltador,
      // el túnel del Escarbador) no cuenta.
      const pos = this.mesh.position
      if (this.xAntes !== undefined && dt > 0) {
        const vx = (pos.x - this.xAntes) / dt
        const vz = (pos.z - this.zAntes) / dt
        const salto = Math.hypot(vx, vz) > this.velocidad * 6 + 4
        // Suavizada (un cuarto de segundo): los empujones entre ellos mueven unos
        // centímetros de un fotograma a otro y, sin esto, en plena horda cada uno
        // cabeceaba a izquierda y derecha.
        if (!salto) {
          const k = Math.min(1, dt * 6)
          this.vxS = (this.vxS ?? 0) + (vx - (this.vxS ?? 0)) * k
          this.vzS = (this.vzS ?? vz) + (vz - (this.vzS ?? vz)) * k
        }
        const v = Math.hypot(this.vxS ?? 0, this.vzS ?? 0)
        this.vReal = v
        let rumbo = 0
        // De lado se vuelve casi del todo (75°): al rodear a uno que pelea iba de
        // costado mirando al frente. Despacio, menos: un roce no es cambiar de rumbo.
        if (walking && !salto && !this.bajoTierra && v > 0.15) {
          rumbo = Math.max(-1.3, Math.min(1.3, Math.atan2(this.quiereX || this.vxS, Math.max(0.12, this.vzS)))) * Math.min(1, v / 0.5)
        }
        this.quiereX = 0
        if (!walking && this.encara != null) rumbo = Math.max(-1, Math.min(1, this.encara))
        this.giroRuina = (this.giroRuina ?? 0) + (rumbo - (this.giroRuina ?? 0)) * Math.min(1, dt * 8)
        if (Math.abs(this.giroRuina) > 0.002 || this.girado) {
          this.girado = Math.abs(this.giroRuina) > 0.002
          this.mesh.rotation.y = Math.PI + this.giroRuina
          this.ladeo = -this.giroRuina * 0.22
        }
      }
      this.xAntes = pos.x
      this.zAntes = pos.z

      // Con esqueleto, el balanceo y el bote los pone la cadera (ver `alienDeMeshy`).
      this.mesh.rotation.z = (rig ? 0 : swing * 0.05) + (this.ladeo ?? 0)
      // `suelo` es la altura del terreno bajo los pies, y lo pone el bucle desde
      // fuera. Vale cero en todo el asfalto y sube en la plancha de la rampa:
      // sin esto, los que acaban de salir aparecían a ras de carretera, o sea
      // ATRAVESANDO la rampa desde abajo en vez de bajando por ella.
      this.mesh.position.y = (this.suelo ?? 0) + (rig ? 0 : Math.abs(swing) * 0.09)
    }
  }
}

export { nextId }
