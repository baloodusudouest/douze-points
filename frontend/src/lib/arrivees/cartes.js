// 1.69.1, sorti de ReglagesHabillage.svelte en 1.82 : les arrivées d'un invité qu'on peut choisir pour un habillage.
export const DECOR = { cle: 'decor', nom: "L'arrivée de l'habillage", aide: "Sa mise en scène à lui (l'arche du Lot-et-Garonne, la gare de Malmö…)." }
export const CARTES = [
  { cle: 'coffre', nom: 'Le Coffre', aide: "Les anneaux d'une porte de coffre tournent et se verrouillent un à un sur son visage. 12 secondes." },
  { cle: 'coulee', nom: 'La Coulée', aide: "Une rivière de métal, un moule qui se fend, et sa photo dans une plaque d'or ou d'argent. 13 secondes." },
  { cle: 'alterne', nom: 'Le Coffre et La Coulée', aide: "Une arrivée sur deux." },
  { cle: 'photo', nom: 'Sachet : découpée dans la photo', aide: 'La photo remplit la carte ; une lumière y découpe un cœur, qui rejoint les autres.' },
  { cle: 'collection', nom: 'Sachet : carte de collection', aide: "La photo est dans un cœur prédécoupé, sur une carte aux couleurs de l'invité ; il bat, puis saute." },
  { cle: 'coeur', nom: 'Sachet : le cœur seul', aide: 'Un grand cœur sort du sachet, le prénom dessous.' },
  { cle: 'metal', nom: 'Sachet : argent et or', aide: "L'ancienne carte : or pour le jury, argent pour le public. Elle vole en entier." },
]
