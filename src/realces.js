// El «realce» de cada mapa: lo que necesita `src/systems/realce.js` para darle relieve,
// grano, brillo, sombras y color sin volver a hornearlo (01/01/2027).
//
//   sol     hacia el sol, el MISMO con el que se horneó (`SOL` en su lugar_*.py);
//   suelo   de qué es la pista: arena, tierra, piedra, asfalto, nieve o hierba;
//   hora    dia, manana, ocaso, noche o nublado: color del sol y del cielo;
//   curva   normal, clara (suelos oscuros) o noche;
//   charcos agua pintada en la pista (lo que pasa de tantas veces su rojo en
//           azul), que se riza y refleja;
//   compensa  el color de los suelos que alumbra el juego y no el horneado: el cielo de
//           los reflejos los volvía fríos (París, Marsella, Lyon, Madrid, Nápoles);
//   corte   a partir de qué luz horneada se está al sol (medido en sus mapas de luz).
//
// Un mapa nuevo solo necesita su línea aquí: qué es suelo y qué es muro lo mira solo.
export const REALCES = {
  // España
  tarragonaMiracle: { sol: [-0.62, 0.5, 0.6], suelo: 'arena', corte: 0.45 },
  valenciaArtes: { sol: [-0.55, 0.78, 0.36], suelo: 'piedra', corte: 0.45 },
  estadio: { sol: [-0.93, 0.3, 0.3], suelo: 'hierba', hora: 'ocaso', corte: 0.35, solFijo: true, compensa: [1.08, 0.98, 0.72] },
  // Francia
  marsellaPuerto: { sol: [0.45, 0.52, -0.75], solTropa: [0.45, 0.62, 0.2], suelo: 'piedra', corte: 0.39, compensa: [0.99, 0.94, 0.86] },
  lyonSaona: { sol: [-0.5, 0.62, 0.6], suelo: 'asfalto', corte: 0.46, compensa: [1.02, 1, 0.94] },
  parisMarte: { sol: [-0.6, 0.66, 0.45], suelo: 'tierra', corte: 0.42, compensa: [0.96, 0.88, 0.74] },
  // Italia
  napolesLungomare: { sol: [0.55, 0.66, 0.52], suelo: 'piedra', curva: 'clara', corte: 0.34, compensa: [1, 0.97, 0.91] },
  // Roma, la primera: además del relieve general, trae hechos aparte el color más nítido
  // y el relieve de sus piedras (`node herramientas/realce.mjs roma`).
  romaColiseo: {
    lugar: 'roma',
    sol: [0.55, 0.72, -0.25],
    solTropa: [0.55, 0.72, 0.16],
    suelo: 'tierra',
    cielo: 'roma-cielo',
    colorSol: [1, 0.9, 0.72],
    tonoSol: [1, 0.92, 0.78],
    fuerzaSol: 3.3,
    boveda: 1.15,
    ambiente: 1,
    umbral: [0.2, 0.62],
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
  },
  milanDuomo: { sol: [-0.8, 0.3, 0.52], suelo: 'piedra', hora: 'ocaso', curva: 'clara', corte: 0.42 },
  // Grecia
  atenasAcropolis: { sol: [0.36, 0.38, 0.9], suelo: 'tierra', hora: 'ocaso', corte: 0.39 },
  salonicaPaseo: { sol: [0.62, 0.72, 0.5], suelo: 'piedra', corte: 0.51 },
  heraclionCnosos: { sol: [0.78, 0.47, 0.41], suelo: 'piedra', hora: 'manana', corte: 0.48 },
  // Egipto
  alejandriaQaitbay: { sol: [0.42, 0.76, 0.5], suelo: 'piedra', corte: 0.57 },
  luxorEsfinges: { sol: [-0.25, 0.86, 0.45], suelo: 'arena', corte: 0.54 },
  gizehEsfinge: { sol: [-0.45, 0.34, 0.82], suelo: 'arena', hora: 'ocaso', corte: 0.48 },
  // Nigeria
  lagosPuente: { sol: [-0.45, 0.34, 0.82], suelo: 'asfalto', hora: 'ocaso', curva: 'clara', corte: 0.36 },
  // India
  bombayPuerta: { sol: [0.45, 0.72, 0.5], suelo: 'piedra', corte: 0.49 },
  agraTaj: { sol: [0.18, 0.32, 0.9], suelo: 'piedra', hora: 'manana', corte: 0.46, charcos: 1.02 },
  calcutaMemorial: { sol: [-0.35, 0.6, 0.72], suelo: 'tierra', hora: 'nublado', corte: 0.46, charcos: 0.8 },
  // China
  shanghaiYuyuan: { sol: [-0.4, 0.3, 0.86], suelo: 'piedra', hora: 'ocaso', curva: 'clara', corte: 0.46 },
  pekinMuralla: { sol: [0.3, 0.7, 0.65], suelo: 'piedra', corte: 0.43 },
  chongqingHongya: { sol: [-0.3, 0.75, 0.6], suelo: 'piedra', hora: 'noche', curva: 'clara', corte: 0.64 },
  // Rusia
  vladivostokPuente: { sol: [-0.4, 0.42, 0.8], suelo: 'nieve', hora: 'nublado', curva: 'clara', corte: 0.56 },
  novosibirskObi: { sol: [-0.8, 0.36, 0.48], suelo: 'nieve', hora: 'manana', curva: 'clara', corte: 0.56 },
  moscuPlaza: { sol: [-0.4, 0.34, 0.85], suelo: 'nieve', hora: 'nublado', curva: 'clara', corte: 0.49 },
  // Estados Unidos
  anchorageSeward: { sol: [-0.5, 0.27, 0.82], suelo: 'asfalto', hora: 'ocaso', curva: 'clara', corte: 0.45 },
  seattlePike: { sol: [-0.3, 0.6, 0.74], suelo: 'piedra', hora: 'nublado', curva: 'clara', corte: 0.39, charcos: 1.04 },
  nuevaYorkTimes: { sol: [-0.3, 0.75, 0.6], suelo: 'asfalto', hora: 'noche', curva: 'noche', corte: 0.39 },
  nuevaYorkPortaaviones: { sol: [-0.76, 0.33, 0.55], suelo: 'asfalto', hora: 'ocaso', curva: 'clara', corte: 0.48 },
  // México
  monterreyMacroplaza: { sol: [0.5, 0.42, 0.76], suelo: 'piedra', hora: 'manana', corte: 0.45 },
  guadalajaraCatedral: { sol: [-0.36, 0.5, 0.79], suelo: 'piedra', corte: 0.45 },
  cdmxReforma: { sol: [-0.4, 0.74, 0.54], suelo: 'asfalto', corte: 0.48 },
  // República Dominicana
  puntaCanaBavaro: { sol: [0.5, 0.72, 0.5], suelo: 'arena', corte: 0.57 },
  santoDomingoAlcazar: { sol: [-0.3, 0.75, 0.6], suelo: 'piedra', hora: 'noche', curva: 'clara', corte: 0.73 },
  puertoPlataFortaleza: { sol: [-0.45, 0.34, 0.82], suelo: 'piedra', hora: 'ocaso', corte: 0.39 },
  // Brasil
  rioCorcovado: { sol: [0.42, 0.62, 0.66], suelo: 'piedra', corte: 0.46 },
  saoPauloInterlagos: { sol: [-0.15, 0.3, 0.94], suelo: 'asfalto', hora: 'ocaso', curva: 'clara', corte: 0.31 },
  manaosTeatro: { sol: [-0.5, 0.46, 0.78], suelo: 'piedra', hora: 'ocaso', curva: 'clara', corte: 0.35 }
}

// Se puede quitar en Ajustes («Mapas con relieve»), por si a algún móvil le pesa.
export const LLAVE_REALCE = 'alienz-realce-v1'
export const conRealce = () => { try { return localStorage.getItem(LLAVE_REALCE) !== 'no' } catch { return true } }
