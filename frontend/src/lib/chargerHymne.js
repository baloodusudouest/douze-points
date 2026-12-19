// 1.28 : tout ce que l'hymne d'ouverture doit avoir avant de commencer (direct et film) : le déroulé (musique adaptée au
// nombre de pays), les drapeaux en grand, le logo et la photo de l'apéro de la soirée, les portraits des invités et
// leurs photos « carte postale » (Immich, par le serveur), et le fichier de l'hymne.
import { api } from './api.js'
import { deroule } from './hymne.js'
import { chargerDrapeaux } from './drapeaux.js'
import { chargerPortraits } from './dessinPhotos.js'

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

/** { d, drapeaux, images: { logo, apero, portraits, cartes }, brut (ArrayBuffer du fichier, ou null), message }. */
export async function chargerHymne(donnees, { delai = 6000 } = {}) {
  const d = deroule(donnees.pays ?? [], donnees.hymne?.decalage_ms ?? 0)
  const cartesUrls = donnees.soiree_id > 0
    ? api.get(`/api/soirees/${donnees.soiree_id}/ouverture/cartes`).catch(() => ({ cartes: {}, message: 'Photos indisponibles.' }))
    : Promise.resolve({ cartes: {}, message: '' })
  const brut = fetch('/api/sons/hymne', { credentials: 'same-origin' }).then((r) => (r.ok ? r.arrayBuffer() : null)).catch(() => null)
  const [drapeaux, logo, apero, portraits, c] = await Promise.all([
    chargerDrapeaux((donnees.pays ?? []).map((p) => p.code), { largeur: 960, hauteur: 720 }).catch(() => new Map()),
    image(donnees.logo, delai), image(donnees.apero, delai),
    chargerPortraits(donnees.invites ?? [], delai), cartesUrls,
  ])
  const cartes = new Map()
  await Promise.all(Object.entries(c.cartes ?? {}).map(async ([id, urls]) => {
    cartes.set(id, (await Promise.all(urls.map((u) => image(u, delai)))).filter(Boolean))
  }))
  return { d, drapeaux, images: { logo, apero, portraits, cartes }, brut: await brut, message: c.message || '' }
}
