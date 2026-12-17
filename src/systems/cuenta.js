// Cuenta de Google y progreso en la nube (Firebase).
//
// Sin cuenta se juega igual: todo se guarda en el móvil como siempre. Al entrar
// con Google, la ficha del jugador (jugadores/{uid} en Firestore) se fusiona
// con lo que haya en este móvil y desde ahí cada guardado se sube solo. Las
// reglas de Firestore (firestore.rules) solo dejan a cada uno tocar su ficha.
//
// Firebase pesa: se carga en diferido y solo si hay sesión abierta o se pulsa
// «Entrar», así que quien no la usa no descarga nada.

import { VERSION_PROGRESO, leerProgresoLocal, subirProgreso, CLAVE_PROGRESO } from './progreso.js'

// La configuración web de Firebase es pública por diseño; la usa también el
// cooperativo para abrir la Realtime Database.
export const CONFIG = {
  apiKey: 'AIzaSyAwzbv3vb6Ju-ie3mgYPBp9C-V0QMw_ZKY',
  authDomain: 'alienz-resistance.firebaseapp.com',
  projectId: 'alienz-resistance',
  storageBucket: 'alienz-resistance.firebasestorage.app',
  messagingSenderId: '134292140642',
  appId: '1:134292140642:web:a204f937309a7c933a573b',
  // La base del cooperativo está en Bélgica: sin su dirección, el SDK la busca
  // en Estados Unidos y no la encuentra.
  databaseURL: 'https://alienz-resistance-default-rtdb.europe-west1.firebasedatabase.app'
}

const CLAVE_CARTERA = 'alienz-cartera-v1'
// El progreso se guarda por número de misión y la campaña ha cambiado de tramos
// tres veces. La clave de aquí estaba clavada en la v2, así que desde el 27/09 lo
// que se subía a la cuenta era un progreso viejo que el juego ya ni leía (las
// estrellas no llegaban a la nube). Ahora se usa SIEMPRE el de la versión de
// ahora (progreso.js), y en la ficha de la nube va en un campo con su número:
//   · el campo viejo (`progreso`, con los índices de la v2) no se toca, por si
//     queda algún móvil con el juego sin actualizar escribiendo en él;
//   · si la ficha solo trae el viejo, se sube de versión una vez y se funde.
const CAMPO_PROGRESO = 'progreso' + VERSION_PROGRESO
const progresoDeLaNube = nube => nube?.[CAMPO_PROGRESO] ?? subirProgreso(nube?.progreso, 2) ?? {}
// Marca de que en este móvil hubo sesión: solo entonces se carga Firebase al arrancar.
const CLAVE_SESION = 'alienz-cuenta-v1'
// Lo que había en la nube la última vez que este móvil y la cuenta se pusieron
// de acuerdo (billetes, monedas y cajas). Con eso la fusión suma lo ganado en
// cada lado en vez de quedarse entero con el guardado más reciente (auditoría
// 17/12: un móvil nuevo jugaba Tarragona, entraba con su cuenta y la cartera del
// móvil, más reciente, se comía los billetes de la nube).
const CLAVE_BASE = 'alienz-cuenta-base-v1'
const GASTABLES = [['billetes'], ['monedas'], ['cajas', 'militar'], ['cajas', 'alien']]
const coge = (c, ruta) => entero(ruta.reduce((o, k) => o?.[k], c))
const pon = (c, ruta, v) => { if (ruta.length === 1) c[ruta[0]] = v; else c[ruta[0]] = { ...(c[ruta[0]] ?? {}), [ruta[1]]: v } }
const baseDe = (uid, c) => Object.fromEntries([['uid', uid], ...GASTABLES.map(r => [r.join('.'), coge(c, r)])])

let fb = null
// La usa también el multijugador (marcadores y retos): una sola carga de
// Firebase para todo, y solo cuando de verdad hace falta.
export function cargarFirebase () {
  fb ??= Promise.all([
    import('firebase/app'), import('firebase/auth'), import('firebase/firestore')
  ]).then(([app, auth, fs]) => {
    // Si el cooperativo abrió Firebase primero, se reutiliza: una segunda
    // app por defecto hace saltar un error.
    const a = app.getApps()[0] ?? app.initializeApp(CONFIG)
    return { app: a, auth, fs, sesion: auth.getAuth(a), db: fs.getFirestore(a) }
  })
  return fb
}

// Una sesión para jugar en red SIN cuenta: anónima, no guarda progreso y no
// cuenta como «haber entrado». La usa el duelo para quien juega sin Google.
export async function asegurarSesion () {
  const { auth, sesion } = await cargarFirebase()
  if (sesion.currentUser) return sesion.currentUser
  const u = (await auth.signInAnonymously(sesion)).user
  apuntarInvitado(u).catch(() => {})
  return u
}

// De los invitados no se guarda NADA que los identifique: ni nombre, ni correo,
// ni progreso. Solo una casilla con la fecha, para poder contar cuánta gente
// juega sin registrarse. Sin esto, la lista del administrador enseña cuatro
// cuentas y parece que no juega nadie.
async function apuntarInvitado (u) {
  if (!u?.isAnonymous) return
  const [{ app }, rtdb] = await Promise.all([cargarFirebase(), import('firebase/database')])
  await rtdb.update(rtdb.ref(rtdb.getDatabase(app), `invitados/${u.uid}`), {
    alta: rtdb.serverTimestamp(),
    ultima: rtdb.serverTimestamp()
  })
}

// El correo del Mando: el aviso y el regalo que el administrador manda desde la
// lista de usuarios. Se recoge al entrar, se aplica y se borra del servidor, que
// no es un buzón: es una nota que se entrega una vez.
//
// Devuelve el texto que hay que enseñar y los billetes regalados, o nada.
export async function recogerCorreo (usuario) {
  if (!usuario) return null
  const [{ app }, rtdb] = await Promise.all([cargarFirebase(), import('firebase/database')])
  const db = rtdb.getDatabase(app)
  const trozos = []
  let regalados = 0
  try {
    const aviso = (await rtdb.get(rtdb.ref(db, `avisos/${usuario.uid}`))).val()
    if (aviso?.t) {
      trozos.push(String(aviso.t).slice(0, 140))
      await rtdb.remove(rtdb.ref(db, `avisos/${usuario.uid}`))
    }
  } catch (e) { console.warn('Sin avisos:', e) }
  try {
    // Se recoge con una transacción que lo BORRA a la vez: leer y luego borrar
    // dejaba que dos móviles abiertos con la misma cuenta cobraran los dos el
    // mismo regalo (auditoría 17/12). Solo quien lo borra se lo queda.
    let regalo = null
    const hecho = await rtdb.runTransaction(rtdb.ref(db, `regalos/${usuario.uid}`), actual => {
      // Siempre se devuelve «borrado»: si la caché local aún no lo tiene, el
      // servidor lo rechaza y la función vuelve a correr con el regalo de verdad
      // (abortar con un vacío local lo dejaría sin recoger).
      regalo = actual
      return null
    })
    const billetes = hecho.committed ? Math.max(0, Math.min(5000, Math.round(Number(regalo?.billetes) || 0))) : 0
    if (billetes) {
      const { sumarBilletes } = await import('./cartera.js')
      sumarBilletes(billetes)
      regalados = billetes
      trozos.push(`El Líder Supremo te ha enviado ${billetes} billetes.`)
    }
  } catch (e) { console.warn('Sin regalos:', e) }
  return trozos.length ? { texto: trozos.join(' '), billetes: regalados } : null
}

const leer = clave => {
  try { return JSON.parse(localStorage.getItem(clave) || 'null') } catch { return null }
}
const escribir = (clave, v) => {
  try { localStorage.setItem(clave, JSON.stringify(v)) } catch { /* modo privado */ }
}
const entero = v => (Number.isFinite(Number(v)) ? Math.max(0, Math.floor(Number(v))) : 0)

// Fusión de dos fichas. Lo que solo crece (misiones, estrellas, desbloqueos,
// mejoras) se queda con lo mejor de cada lado; lo que se gasta (billetes y
// monedas) va con el guardado más reciente, o se regalaría dinero al fusionar.
export function fusionar (a, b) {
  const ca = a?.cartera ?? {}
  const cb = b?.cartera ?? {}
  const reciente = entero(cb.actualizado) > entero(ca.actualizado) ? cb : ca
  const mejoras = {}
  for (const k of new Set([...Object.keys(ca.mejoras ?? {}), ...Object.keys(cb.mejoras ?? {})])) {
    const x = ca.mejoras?.[k] ?? {}
    const y = cb.mejoras?.[k] ?? {}
    mejoras[k] = {
      dano: Math.max(entero(x.dano), entero(y.dano)),
      cadencia: Math.max(entero(x.cadencia), entero(y.cadencia)),
      vida: Math.max(entero(x.vida), entero(y.vida)),
      recarga: Math.max(entero(x.recarga), entero(y.recarga))
    }
  }
  const pa = a?.progreso ?? {}
  const pb = b?.progreso ?? {}
  const rangos = { ...(pa.rangos ?? {}) }
  for (const [i, v] of Object.entries(pb.rangos ?? {})) rangos[i] = Math.max(entero(rangos[i]), entero(v))
  return {
    cartera: {
      billetes: entero(reciente.billetes),
      monedas: entero(reciente.monedas),
      desbloqueadas: [...new Set([...(ca.desbloqueadas ?? []), ...(cb.desbloqueadas ?? [])])],
      mejoras,
      // Las cajas se gastan como los billetes: vale el guardado más reciente.
      cajas: { militar: entero(reciente.cajas?.militar), alien: entero(reciente.cajas?.alien) },
      sinCaja: entero(reciente.sinCaja),
      actualizado: Math.max(entero(ca.actualizado), entero(cb.actualizado))
    },
    progreso: { superados: Math.max(entero(pa.superados), entero(pb.superados)), rangos }
  }
}

const fichaLocal = () => ({ cartera: leer(CLAVE_CARTERA) ?? {}, progreso: leerProgresoLocal() ?? {} })
// Lo que se sube: la cartera y el progreso en SU campo. Se escribe fundiendo
// (`merge`), para no borrar el campo viejo.
const paraSubir = f => ({ cartera: f.cartera, [CAMPO_PROGRESO]: f.progreso })

// Si en este móvil hubo sesión (antes de que Firebase confirme que sigue abierta).
export const haySesionGuardada = () => !!leer(CLAVE_SESION)

export function crearCuenta ({ alCambiar }) {
  let usuario = null
  let subida = 0
  let arrancado = false

  async function subir () {
    if (!usuario) return
    const { fs, db } = await cargarFirebase()
    const ficha = fichaLocal()
    await fs.setDoc(fs.doc(db, 'jugadores', usuario.uid), { ...paraSubir(ficha), guardado: fs.serverTimestamp() }, { merge: true })
    // Subido: la nube y el móvil vuelven a estar de acuerdo.
    escribir(CLAVE_BASE, baseDe(usuario.uid, ficha.cartera))
    apuntarEnLista().catch(e => console.warn('Sin lista:', e))
  }

  // La fila de este jugador en la lista de usuarios que ve el administrador
  // (Realtime Database, `usuarios/{uid}`; solo la leen los de `admins`). Un
  // resumen y no la ficha entera: para saber quién juega y cuánto, basta.
  async function apuntarEnLista () {
    if (!usuario) return
    const [{ app }, rtdb, { aliasActual }] = await Promise.all([
      cargarFirebase(), import('firebase/database'), import('./marcadores.js')
    ])
    const f = fichaLocal()
    let estrellas = 0
    for (const v of Object.values(f.progreso.rangos ?? {})) estrellas += entero(v)
    const alta = Date.parse(usuario.metadata?.creationTime ?? '')
    await rtdb.update(rtdb.ref(rtdb.getDatabase(app), `usuarios/${usuario.uid}`), {
      alias: aliasActual(usuario),
      correo: usuario.email ?? '',
      alta: Number.isFinite(alta) ? alta : rtdb.serverTimestamp(),
      ultima: rtdb.serverTimestamp(),
      tramos: entero(f.progreso.superados),
      estrellas,
      billetes: entero(f.cartera.billetes)
    })
  }

  async function sincronizar (yaHabiaSesion) {
    const { fs, db } = await cargarFirebase()
    const ref = fs.doc(db, 'jugadores', usuario.uid)
    const nube = (await fs.getDoc(ref)).data() ?? null
    const local = fichaLocal()
    const junta = fusionar(local, nube && { cartera: nube.cartera, progreso: progresoDeLaNube(nube) })
    // Lo que se gasta, por diferencias: base + lo ganado aquí + lo ganado allí.
    //  · con base de esta cuenta en este móvil: local + nube − base;
    //  · sin base y sin sesión anterior en este móvil (móvil nuevo, primera vez):
    //    se suma lo de los dos lados, que no tienen nada en común;
    //  · con base de OTRA cuenta: lo de este móvil era de esa otra; vale la nube;
    //  · sin base pero con sesión de antes (móviles de antes de este arreglo): lo
    //    de siempre, el guardado más reciente, para no doblar nada.
    if (nube?.cartera) {
      const base = leer(CLAVE_BASE)
      const modo = base?.uid === usuario.uid ? 'tres' : base ? 'nube' : yaHabiaSesion ? null : 'suma'
      if (modo) {
        for (const r of GASTABLES) {
          const l = coge(local.cartera, r)
          const n = coge(nube.cartera, r)
          pon(junta.cartera, r, modo === 'tres' ? Math.max(0, l + n - entero(base[r.join('.')])) : modo === 'suma' ? l + n : n)
        }
      }
    }
    const cambia = JSON.stringify(junta) !== JSON.stringify(fusionar(local, null))
    escribir(CLAVE_CARTERA, junta.cartera)
    escribir(CLAVE_PROGRESO, junta.progreso)
    await fs.setDoc(ref, { ...paraSubir(junta), guardado: fs.serverTimestamp() }, { merge: true })
    escribir(CLAVE_BASE, baseDe(usuario.uid, junta.cartera))
    apuntarEnLista().catch(e => console.warn('Sin lista:', e))
    // Si la nube traía algo nuevo, los menús ya pintados están desfasados. En
    // plena partida no: se recargaba y se perdía; se deja para el menú.
    if (cambia) {
      if (globalThis.alienzEnPartida?.()) sessionStorage.setItem('alienz-recargar', '1')
      else location.reload()
    }
  }

  async function arrancar () {
    if (arrancado) return
    arrancado = true
    const { auth, sesion } = await cargarFirebase()
    // Vuelta de un inicio por redirección (móviles que bloquean la ventana).
    auth.getRedirectResult(sesion).catch(() => {})
    auth.onAuthStateChanged(sesion, async bruto => {
      // La sesión anónima del duelo no es una cuenta: ni sincroniza ni sale
      // como «conectado» en Ajustes.
      const u = bruto && !bruto.isAnonymous ? bruto : null
      usuario = u
      if (u) {
        const yaHabia = !!leer(CLAVE_SESION)
        escribir(CLAVE_SESION, true)
        try { await sincronizar(yaHabia) } catch (e) { console.warn('Sin sincronizar:', e) }
      }
      alCambiar(u)
    })
  }

  // Cada guardado del juego avisa; se sube agrupado para no escribir a cada moneda.
  addEventListener('alienz-guardado', () => {
    if (!usuario) return
    clearTimeout(subida)
    subida = setTimeout(() => subir().catch(e => console.warn('Sin subir:', e)), 2500)
  })

  if (leer(CLAVE_SESION)) arrancar()

  return {
    get usuario () { return usuario },
    async entrar () {
      const { auth, sesion } = await cargarFirebase()
      arrancar()
      const proveedor = new auth.GoogleAuthProvider()
      try {
        await auth.signInWithPopup(sesion, proveedor)
      } catch (e) {
        if (/popup-blocked|operation-not-supported/.test(e.code ?? '')) await auth.signInWithRedirect(sesion, proveedor)
        else throw e
      }
    },
    // Correo y contraseña (29/09). En iPhone la ventana de Google no vuelve:
    // sale de alienz-resistance.firebaseapp.com y Safari no le deja devolver la
    // sesión a easybro92.github.io. Esto va sin ventanas, así que funciona igual
    // en Safari, en Chrome y en la app instalada.
    async entrarConCorreo (correo, clave) {
      const { auth, sesion } = await cargarFirebase()
      arrancar()
      await auth.signInWithEmailAndPassword(sesion, correo.trim(), clave)
    },
    async crearConCorreo (correo, clave) {
      const { auth, sesion } = await cargarFirebase()
      arrancar()
      await auth.createUserWithEmailAndPassword(sesion, correo.trim(), clave)
    },
    async recordarClave (correo) {
      const { auth, sesion } = await cargarFirebase()
      sesion.languageCode = 'es'
      await auth.sendPasswordResetEmail(sesion, correo.trim())
    },
    async salir () {
      const { auth, sesion } = await cargarFirebase()
      try { localStorage.removeItem(CLAVE_SESION) } catch {}
      await auth.signOut(sesion)
    }
  }
}
