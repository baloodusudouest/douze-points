// 1.51 (demande du propriétaire du 26/12/2026) : un monde par édition. Les cœurs qui grossissent et rétrécissent sont l'identité de
// « Cœurs », et d'elle seule (coeurs.js) ; chaque édition a son dessin et son mouvement à elle, sans leur grille ni leurs vagues :
//   - 2027 Burgas, « houle » : de larges lames qui déferlent de deux coins, roses et vertes ;
//   - 2026 Vienne, « trainees » : des feuillets empilés qui changent de couleur, une architecture d'or, une feuille blanche ;
//   - 2025 Bâle, « trame » : des nappes de soie aux bords défaits en trame ;
//   - 2024 Malmö, « colonnes » : une aurore boréale, en rideaux de lumière qui glissent d'une colonne à l'autre ;
//   - 2023 Liverpool, « barres » : une onde sonore qui parcourt l'écran ;
//   - 2022 Turin, « voiles » : un jardin à l'italienne vu du ciel, autour d'un soleil ;
//   - 2021 Rotterdam, « lignes » : un éclat par pays, dans la direction de sa capitale, et un ruban plié ;
//   - 2020 Rotterdam, « eventail » : un éventail aux couleurs des drapeaux, qui s'ouvre et se referme ;
//   - 2019 Tel Aviv, « facettes » : des triangles de métal qui tournent, des néons ;
//   - 2018 Lisbonne, « filaments » : le fond de la mer, des filaments qui ondulent dans le courant (1.68) ;
//   - 2017 Kyiv, « perles » : des colliers de perles brodées qui se balancent et roulent ;
//   - 2016 Stockholm, « graines » (1.52) : des graines de lumière qui se rassemblent en globe ;
//   - 2015 Vienne, « ponts » (1.52) : des rubans de boules arc-en-ciel qui se tordent ;
//   - 2014 Copenhague, « prisme » (1.52) : une pierre taillée qui tourne, ses facettes et ses éclats ;
//   - 2013 Malmö, « papillons » (1.53) : des papillons aux ailes toutes différentes dans un nuage qui tourne ;
//   - 2012 Bakou, « flammes » (1.53) : des langues de feu en pétales, des braises ;
//   - 2011 Düsseldorf, « battements » (1.53) : un cœur tracé en pose longue, qui bat ;
//   - 2010 Oslo, « spheres » (1.53) : de grosses perles et une foule de billes.
//   - « photo » (1.59) : les photos du lieu (`decor.scene`), sous une mise en scène en volume (lib/spectacles) ; mondes/photo.js.
// Ce qui reste commun : ce que l'écran raconte (`ch.sujet`), la place des textes (`ch.trous`) et les temps. Les sujets :
//   { type: 'calme', couleur, propre } ; { type: 'drapeau', image, teinte, dose, force, fete } ; { type: 'rebours', t } ;
//   { type: 'podium', k, images } ; { type: 'mosaique', cases } ; { type: 'douze', feu, s }.
// `ch.prec` et `ch.part` : l'écran d'avant et l'avancée du passage ; chaque monde a sa façon de passer de l'un à l'autre.
// Tout ne dépend que de `ch.h` (l'heure) : le film de l'hymne tourné image par image est celui du direct. Dessins originaux.
import { E, enNatif } from './habillage.js'
import { peintreCoeurs } from './coeurs.js'
import { houle } from './mondes/burgas.js'
import { trainees } from './mondes/vienne.js'
import { colonnes } from './mondes/malmo.js'
import { trame } from './mondes/bale.js'
import { barres } from './mondes/liverpool.js'
import { voiles } from './mondes/turin.js'
import { lignes } from './mondes/rotterdam21.js'
import { eventail } from './mondes/rotterdam20.js'
import { facettes } from './mondes/telaviv.js'
import { filaments } from './mondes/lisbonne.js'
import { perles } from './mondes/kyiv.js'
import { prisme } from './mondes/copenhague.js'
import { ponts } from './mondes/vienne15.js'
import { graines } from './mondes/stockholm.js'
import { papillons } from './mondes/malmo13.js'
import { flammes } from './mondes/bakou.js'
import { battements } from './mondes/dusseldorf.js'
import { spheres } from './mondes/oslo.js'
import { photos } from './mondes/photo.js'

const DECORS = { houle, trainees, colonnes, trame, barres, voiles, lignes, eventail, facettes, filaments, perles, graines, ponts, prisme, papillons, flammes, battements, spheres, photo: photos }
/** Le peintre de l'habillage qui sert. */
export function creerPeintre(toile) {
  const faire = DECORS[E.decor.nom]
  if (!faire) return peintreCoeurs(toile)
  const peindre = enNatif(() => faire(toile))
  return E.natif ? (ch) => enNatif(() => peindre(ch)) : peindre                            // un style : le monde, dans d'autres couleurs
}
/** La remontée du dernier pays, propre à une édition ('' : le drapeau qui grandit). */
const REMONTEES = { houle: 'houle', trainees: 'courbe', trame: 'cadres', colonnes: 'colonne', barres: 'onde', voiles: 'spirale', lignes: 'pistes', eventail: 'eventail', facettes: 'pyramide', filaments: 'meduses', perles: 'collier', graines: 'pissenlit', ponts: 'pont', prisme: 'diamant', papillons: 'vol', flammes: 'brasier', battements: 'battement', spheres: 'bulles', photo: 'colonne' }
export const remontee = () => REMONTEES[E.decor.nom] ?? ''
/** Ce qui entoure la photo d'un invité (Medaillon.svelte), ou ''. */
export const ornement = () => ({ trainees: 'courbe', perles: 'collier', voiles: 'spirale' })[E.decor.nom] ?? ''
/** Ce qui compte les points dans le tableau, en une tuile SVG de 100 × 100 ('' : le motif). */
const TUILES = {
  photo: "<path d='M4 18H96V82H4Z'/>",
  houle: "<path d='M0 62Q25 18 50 62T100 62V92Q75 48 50 92T0 92Z'/>",
  trainees: "<path d='M0 12H100M0 37H94M0 63H100M0 88H97' stroke='#000' stroke-width='14'/>", colonnes: "<path d='M0 0H100.5V100H0Z'/>",
  trame: "<path d='M18 4H32V18H46V32H32V46H18V32H4V18H18ZM68 4H82V18H96V32H82V46H68V32H54V18H68ZM18 54H32V68H46V82H32V96H18V82H4V68H18ZM68 54H82V68H96V82H82V96H68V82H54V68H68Z'/>",
  barres: "<path d='M6 34H18V66H6ZM31 6H43V94H31ZM56 22H68V78H56ZM81 40H93V60H81Z'/>", voiles: "<path d='M0 50Q25 -28 50 50T100 50M0 50Q25 128 50 50T100 50M0 50Q25 4 50 50T100 50' fill='none' stroke='#000' stroke-width='9'/>",
  lignes: "<path d='M0 8H100.5V40H0ZM0 60H100.5V92H0Z'/>", eventail: "<path d='M30 0H92L70 100H8Z'/>", facettes: "<path d='M2 98L50 4L98 98Z'/>",
  filaments: "<circle cx='50' cy='38' r='34'/><path d='M30 66V98M50 70V98M70 66V98' stroke='#000' stroke-width='8'/>", perles: "<circle cx='50' cy='50' r='47'/>",
  graines: "<path d='M50 6V94M6 50H94M19 19L81 81M81 19L19 81' stroke='#000' stroke-width='13' stroke-linecap='round'/><circle cx='50' cy='50' r='24'/>",
  ponts: "<circle cx='26' cy='26' r='21'/><circle cx='74' cy='26' r='21'/><circle cx='26' cy='74' r='21'/><circle cx='74' cy='74' r='21'/>", prisme: "<path d='M26 6H74L98 36L50 97L2 36Z'/>",
  papillons: "<path d='M50 30C62 12 80 2 93 3C100 8 98 34 84 47C94 58 88 84 72 97C60 92 54 78 50 68C46 78 40 92 28 97C12 84 6 58 16 47C2 34 0 8 7 3C20 2 38 12 50 30Z'/>",
  flammes: "<path d='M54 1C60 20 90 36 93 62C95 85 74 99 50 99C26 99 5 85 7 62C9 46 20 38 24 22C32 30 36 34 40 36C48 26 50 14 54 1Z'/>",
  battements: "<path d='M0 56H22L34 14L52 92L66 40L74 56H100' fill='none' stroke='#000' stroke-width='13' stroke-linejoin='round'/>", spheres: "<circle cx='34' cy='40' r='33'/><circle cx='80' cy='72' r='19'/><circle cx='78' cy='20' r='12'/>" }
export const tuilePoints = () => TUILES[E.decor.nom] ?? ''
