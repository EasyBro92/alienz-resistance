// Desde dónde se mira la torre alien en el asalto final, en cada sitio: [azimut,
// elevación] en grados, vistos desde la torre (azimut 0 = desde el campo, hacia la
// línea de los soldados; positivo = desde la derecha).
//
// Lo escribe `herramientas/navegador/guion-planos-asalto.mjs`, que lanza rayos por el
// sitio y escoge el ángulo desde el que se ve la torre entera y al que se llega sin
// atravesar nada. No se calcula en el móvil: son cientos de rayos contra toda la ciudad.
export const PLANOS_ASALTO = {
  agraTaj: [-40, 22],
  alejandriaQaitbay: [-48, 22],
  anchorageSeward: [-40, 22],
  atenasAcropolis: [-40, 22],
  bombayPuerta: [-40, 22],
  calcutaMemorial: [-40, 22],
  cdmxReforma: [-40, 22],
  chongqingHongya: [-40, 22],
  estadio: [14, 22],
  gizehEsfinge: [-40, 22],
  guadalajaraCatedral: [-40, 22],
  heraclionCnosos: [-40, 22],
  lagosPuente: [-40, 22],
  luxorEsfinges: [-48, 22],
  lyonSaona: [40, 22],
  manaosTeatro: [-40, 22],
  marsellaPuerto: [-40, 22],
  milanDuomo: [40, 22],
  monterreyMacroplaza: [-40, 22],
  moscuPlaza: [-40, 22],
  napolesLungomare: [14, 22],
  novosibirskObi: [-40, 22],
  nuevaYorkPortaaviones: [40, 22],
  nuevaYorkTimes: [-32, 22],
  parisMarte: [40, 22],
  pekinMuralla: [-40, 22],
  puertoPlataFortaleza: [-40, 22],
  puntaCanaBavaro: [40, 22],
  rioCorcovado: [-40, 22],
  romaColiseo: [40, 22],
  salonicaPaseo: [40, 22],
  santoDomingoAlcazar: [-40, 22],
  saoPauloInterlagos: [48, 17],
  seattlePike: [-40, 22],
  shanghaiYuyuan: [-40, 22],
  tarragonaMiracle: [40, 22],
  valenciaArtes: [40, 22],
  vladivostokPuente: [40, 22]
}
