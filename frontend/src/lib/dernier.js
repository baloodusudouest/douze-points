// 1.7.0 : le calcul de l'animation du dernier vote du public (télé et téléphones), sans rien d'autre : JS pur,
// testé par `node --test` (tests/test_dernier_js.py le lance). Choix du propriétaire (19/11/2026) : la carte du dernier pays
// monte l'échelle des places très vite, ralentit pour les 5 dernières places (de la 6e à la 2e), s'arrête 2 secondes
// à « + 1 point pour gagner », puis monte d'un coup jusqu'à son total s'il dépasse le premier.

export const RYTHME = { rapide: 1200, lent: 800, pause: 2000, final: 600, minimum: 60 }

// La place d'un total parmi les autres : à égalité, le dernier pays reste sous l'autre (capture 170 / 170 en 02).
export function place(total, autres) {
  return 1 + autres.filter((t) => t >= total).length
}

// De 0 (devant le dernier pays) à 1 (dépassé), d'après le total affiché, avec ses décimales. 1.86 (capture du propriétaire, 89 partout) : à
// égalité, l'autre reste devant ; la place se prend entre ce total et le point d'après (avant : dès l'égalité, pendant « encore 1 point »).
export function depasse(points, total) { const x = Math.min(1, Math.max(0, points - total)); return x * x * (3 - 2 * x) }

// Les points qui manquent pour passer devant le premier (0 : déjà devant).
export function pourGagner(total, tete) {
  return total > tete ? 0 : tete - total + 1
}

// Le plan de la montée : une suite d'étapes { total, place, duree, pause } jouées l'une après l'autre.
// depart : total avant le pas ; arrivee : total après ; autres : totaux des autres chansons (qui ne bougent pas à ce pas).
export function plan(depart, arrivee, autres, r = RYTHME) {
  const tete = autres.length ? Math.max(...autres) : -Infinity
  const res = { depart, arrivee, tete, gagne: arrivee > tete, egalite: arrivee === tete,
                deja: depart > tete, etapes: [] }
  if (arrivee <= depart) return res
  if (res.deja) {                                  // déjà premier avant ce pas : il compte, sans monter
    res.etapes.push({ total: arrivee, place: 1, duree: r.final, pause: 0 })
    return res
  }
  // Les totaux où il change de place : un point au-dessus de chaque autre total dépassé, sous le premier.
  const paliers = [...new Set(autres)].filter((t) => t < tete && t + 1 > depart && t + 1 <= arrivee)
    .map((t) => t + 1).sort((a, b) => a - b)
  const cibles = paliers.map((t) => ({ total: t, egal: false }))
  if (arrivee > tete) {
    if (tete >= depart && tete > (paliers.at(-1) ?? -Infinity)) cibles.push({ total: tete, egal: true })   // « + 1 point »
    cibles.push({ total: arrivee, egal: false, final: true })
  } else if (!cibles.length || cibles.at(-1).total !== arrivee) {
    cibles.push({ total: arrivee, egal: arrivee === tete })
  }
  const vite = cibles.filter((c) => !c.final && place(c.total, autres) > 6).length
  for (const c of cibles) {
    const p = c.final ? 1 : place(c.total, autres)
    let duree
    if (c.final) duree = r.final
    else if (p > 6) duree = Math.max(r.minimum, Math.round(r.rapide / Math.max(1, vite)))
    else duree = r.lent
    res.etapes.push({ total: c.total, place: p, duree, pause: c.egal && arrivee > tete ? r.pause : 0 })
  }
  return res
}

// Le premier des autres : le plus haut total ; à égalité, celui que `ordre` place le plus haut (classement du serveur
// à la télé, ordre de passage sur les téléphones).
export function premier(totaux, dernier, ordre) {
  let meilleur = null
  for (const id of ordre) {
    if (id === dernier) continue
    if (meilleur === null || totaux[id] > totaux[meilleur]) meilleur = id
  }
  return meilleur
}

// ---- 1.8.0 : les pays en lice (choix du propriétaire du 20/11/2026)

// Les colonnes de l'échelle : une seule tant que chaque place garde au moins `seuil` pixels de haut, sinon deux
// (moitié haute à gauche, moitié basse à droite).
export function colonnes(nb, hauteur, seuil) {
  if (nb <= 1 || !(hauteur > 0)) return 1
  return hauteur / nb >= seuil ? 1 : 2
}

// Où se trouve une place : { col: 0 ou 1, rang: 1… dans sa colonne, lignes: nombre de lignes de SA colonne }
// (nombre impair de pays : la colonne de droite a une place de moins, et ses numéros sont plus espacés).
export function caseDe(placeN, nb, cols = 1) {
  const lignes = cols === 2 ? Math.ceil(nb / 2) : nb
  const p = Math.max(1, Math.min(nb, placeN))
  return p <= lignes ? { col: 0, rang: p, lignes } : { col: 1, rang: p - lignes, lignes: nb - lignes }
}

// La place de chacun des autres pays pendant la montée : ils sont rangés une fois pour toutes (`rangs`, du premier
// au dernier) ; ceux qui sont à la place du dernier pays ou au-dessous descendent d'une place.
export function placesAutres(rangs, placeDernier) {
  return Object.fromEntries(rangs.map((id, i) => [id, i + 1 >= placeDernier ? i + 2 : i + 1]))
}

// L'avance du vainqueur quand le dernier pays dépasse le premier (« + 3 points ») ; 0 sinon.
export function avance(arrivee, tete) {
  return arrivee > tete ? arrivee - tete : 0
}

// La durée de l'entrée des drapeaux : 120 ms par pays, 2,5 s au plus (le dernier pays entre après).
export function dureeEntree(nb, pasMs = 120, plafond = 2500) {
  return Math.min(plafond, Math.max(0, nb) * pasMs)
}

// ---- 1.41 : la remontée dure toujours le même temps (choix du propriétaire du 23/12/2026) : la victoire tombe sur la musique du
// dévoilement, quels que soient les votes. La pause à « + 1 point » prend le quart du temps (`part`), le dernier bond une
// seconde environ, les autres étapes se partagent le reste à proportion. La somme fait `ms` tout juste.
export function caler(lePlan, ms, part = 0.26) {
  const e = lePlan.etapes
  if (!(ms > 0) || !e.length) return lePlan
  const enPause = e.some((x) => x.pause > 0)
  const pause = enPause ? Math.round(ms * part) : 0
  const bond = e.length > 1 && enPause ? Math.min(1200, Math.round(ms * 0.12)) : 0
  const autres = bond ? e.slice(0, -1) : e
  const somme = autres.reduce((t, x) => t + x.duree, 0) || 1
  let fait = 0
  const etapes = e.map((x, i) => {
    const duree = bond && i === e.length - 1 ? bond : Math.floor(((ms - pause - bond) * x.duree) / somme)
    const nouvelle = { ...x, duree, pause: x.pause > 0 ? pause : 0 }
    fait += nouvelle.duree + nouvelle.pause
    return nouvelle
  })
  etapes[0] = { ...etapes[0], duree: etapes[0].duree + ms - fait }        // les arrondis
  return { ...lePlan, etapes }
}

export function dureePlan(lePlan) {
  return lePlan.etapes.reduce((t, e) => t + e.duree + e.pause, 0)
}

// 1.9.0 : les notes d'un exemple au pas de la soirée (1, 0,5 ou 0,25), pour le mode d'emploi sur la télé
export function notesExemple(cran) {
  const brutes = [12.5, 14, 16.25, 17.5, 15.5]
  return brutes.map((n) => Math.round(n / cran) * cran)
}
