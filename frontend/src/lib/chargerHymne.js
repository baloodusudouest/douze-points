// 1.28 : tout ce que l'hymne d'ouverture doit avoir avant de commencer (direct et film) : le déroulé (écrans partagés
// entre les pays), les drapeaux en grand, le logo et la photo de l'apéro de la soirée, les portraits des invités et
// leurs photos « carte postale » (Immich, par le serveur), et le fichier de l'hymne.
import { api } from './api.js'
import { deroule } from './hymne.js'
import { srcDouze } from './douze.svelte.js'
import { chargerDrapeaux } from './drapeaux.js'
import { chargerPortraits } from './dessinPhotos.js'
import { creerSpectacle, images as imagesDuSpectacle } from './spectacles/index.js'
import { deOuverture } from './spectacles/donnees.js'
import { preparerPhotos } from './mondes/photo.js'
import '@fontsource/gloock/400.css'               // 1.28 : la police libre des textes, sans police déposée

/** La police des textes : celle déposée par l'hôte (Arsenica), sinon Gloock. Rend le nom de famille à utiliser. */
async function chargerPolice(donnees) {
  // 1.33.3 : Gloock se charge toujours, chiffres compris, AVANT le premier dessin (le glitch du générique : sans cela,
  // « 2014 » était d'abord dessiné en Georgia, plus étroit, puis en Gloock quand elle arrivait : le titre changeait de mise
  // en page en plein fondu, et le film figeait le défaut)
  try { await document.fonts.load('400 100px Gloock', '0123456789 ,.:;-’abcdefghijklmnopqrstuvwxyzÉéèêàçÀÉ') } catch { /* tant pis : Georgia */ }
  const v = donnees.hymne?.police
  if (v && typeof FontFace !== 'undefined') {
    try {
      // 1.28.2 : la version d'essai d'Arsenica (licence CC BY-NC, gratuite pour un usage privé) barre ses chiffres :
      // les chiffres viennent toujours de Gloock (la police déposée ne couvre que le reste)
      const f = new FontFace('Police hymne', `url(/api/polices/hymne?v=${v})`, { unicodeRange: 'U+0000-002F, U+003A-10FFFF' })
      document.fonts.add(await f.load())
      return 'Police hymne'
    } catch { /* fichier illisible : Gloock */ }
  }
  try { await document.fonts.load('400 100px Gloock') } catch { /* tant pis : Georgia */ }
  return 'Gloock'
}

function image(src, delai = 6000) {
  return new Promise((ok) => {
    if (!src) { ok(null); return }
    const img = new Image()
    const fin = (bon) => { clearTimeout(id); ok(bon ? img : null) }
    const id = setTimeout(() => fin(false), delai)
    img.onload = () => fin(img.naturalWidth > 0)
    img.onerror = () => fin(false)
    img.src = src
  })
}

/** { d, drapeaux, images: { logo, apero, portraits, cartes }, famille (police), brut (ArrayBuffer du fichier, ou null), message }. */
export async function chargerHymne(donnees, { delai = 6000, leger = false, moteur = null } = {}) {
  const d = deroule(donnees.pays ?? [], donnees.hymne?.decalage_ms ?? 0, donnees.hymne?.reperes ?? null)   // 1.31 : repères calés
  // 1.39 : `leger` : de quoi redessiner « tous ensemble » seulement (ni cartes postales, ni drapeaux, ni musique)
  const cartesUrls = (donnees.soiree_id > 0 || donnees.soiree_id < 0) && !leger
    ? api.get(`/api/soirees/${donnees.soiree_id}/ouverture/cartes`).catch(() => ({ cartes: {}, message: 'Photos indisponibles.' }))
    : Promise.resolve({ cartes: {}, message: '' })
  const brut = leger || donnees.essai && donnees.soiree_id < 0 && !donnees.sonore ? null : fetch(`/api/sons/${donnees.hymne_nom ?? 'hymne'}`, { credentials: 'same-origin' }).then((r) => (r.ok ? r.arrayBuffer() : null)).catch(() => null)
  const [drapeaux, logo, apero, portraits, c, famille, douze] = await Promise.all([
    leger ? new Map() : chargerDrapeaux([...new Set([...(donnees.pays ?? []), ...(donnees.hote ? [donnees.hote] : [])].map((p) => p.code))], { largeur: 960, hauteur: 720 }).catch(() => new Map()),
    image(donnees.logo, delai), image(donnees.apero, delai),
    chargerPortraits(donnees.invites ?? [], delai), cartesUrls, chargerPolice(donnees), leger || !donnees.douze ? null : image(srcDouze(donnees.douze.id), delai),
  ])
  const cartes = new Map()
  await Promise.all(Object.entries(c.cartes ?? {}).map(async ([id, urls]) => {
    cartes.set(id, (await Promise.all(urls.map((u) => image(u, delai)))).filter(Boolean))
  }))
  const habillage = donnees.habillage?.donnees
  await preparerPhotos(habillage)
  return { d, drapeaux, images: { logo, apero, portraits, cartes, douze }, famille, brut: await brut, message: c.message || '', spectacle: await spectacleDe(habillage, donnees, d, drapeaux, portraits, moteur, cartes, douze) }
}

/** 1.59 : la mise en scène en volume de l'habillage, avec les données de l'ouverture ; null : pas de mise en scène, ou pas de 3D ici.
 * `moteur` : celui de l'écran en direct ; sinon (le film) le sien, en grand, à rendre avec `spectacle.detruire()`. */
async function spectacleDe(habillage, donnees, d, drapeaux, portraits, moteur, cartes = new Map(), douze = null) {
  if (!habillage?.decor.scene) return null
  try {
    const m = moteur ? await moteur(habillage.decor.scene) : await creerSpectacle(habillage.decor.scene, { largeur: 1920, samples: 4, ...(globalThis.__DOUZE_POINTS_SPECTACLE ?? {}) })
    if (!m) return null
    const D = deOuverture(donnees, d.cartons)
    m.charger(D, { ...await imagesDuSpectacle(D, { portraits, drapeaux }), cartes, douze })
    return Object.assign(m, { D })
  } catch (e) { console.warn('Décor en volume absent de l\'ouverture :', e); return null }
}
