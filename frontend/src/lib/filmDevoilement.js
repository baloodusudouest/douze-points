// 1.70 (demande du propriétaire du 30/12/2026) : la vidéo du dévoilement, faite par le PC dès que tous les classements sont là, avant de lancer.
// Le même dessin que l'écran, image par image : une mise en scène (lib/spectacles), ou « Cœurs » et les décors dessinés (devoilementCoeurs.js, 1.86). Muette : la musique et les
// lampes suivent le serveur, comme en direct.
import { deDevoilement } from './spectacles/donnees.js'
import { creerSpectacle, images } from './spectacles/index.js'
import { momentDevoilement } from './spectacles/temps.js'
import { chargerPortraits } from './dessinPhotos.js'
import { chargerDrapeaux, urlDrapeau } from './drapeaux.js'
import { planFond } from './fond.js'
import { enMonde, police, sous } from './habillage.js'
import { tuilePoints } from './decors.js'
import { codePays, normaliser } from './pays.js'
import { creerDevoilementCoeurs, policesCoeurs } from './devoilementCoeurs.js'
import { codecVideo, encoder, envoyerFilm, monter, reglageFilm } from './filmHymne.js'

/** Une tuile SVG de 100 × 100 (decors.js), en canvas. */
async function masqueDe(dedans) {
  const im = new Image(), c = Object.assign(document.createElement('canvas'), { width: 128, height: 128 })
  im.src = `data:image/svg+xml,${encodeURIComponent(`<svg xmlns='http://www.w3.org/2000/svg' width='128' height='128' viewBox='0 0 100 100'>${dedans}</svg>`)}`
  await im.decode(); c.getContext('2d').drawImage(im, 0, 0); return c
}

/** La scène du film : { duree (ms), dessiner(g, t, L, H), detruire() }. `lu` : GET …/devoilement/apercu. */
export async function sceneDevoilement(lu) {
  const d = { ...lu, chansons: lu.chansons.filter((c) => !c.hors_points).map(normaliser) }, code = (c) => codePays(c.pays, c.code_pays), nom = lu.habillage?.donnees?.decor?.scene
  const portraits = await chargerPortraits(d.invites.map((v) => ({ id: v.id, portrait: v.portrait })), 8000)
  if (!nom) {
    await Promise.all([policesCoeurs(), lu.habillage ? police(lu.habillage.donnees) : null])
    const codes = [...new Set(d.chansons.map(code).filter(Boolean))], tuilePoint = sous(lu.habillage, tuilePoints)
    // dans une édition : les drapeaux nets, et ceux du décor aux dimensions de Fond.svelte
    const edition = sous(lu.habillage, enMonde), [drapeaux, grands, tuile] = await Promise.all([chargerDrapeaux(codes, edition ? { largeur: 640, hauteur: 480, garde: true } : {}), edition ? chargerDrapeaux(codes, { largeur: 768, hauteur: 432, garde: true }) : new Map(), tuilePoint ? masqueDe(tuilePoint) : null])
    const adresses = new Map(codes.map((c) => [urlDrapeau(c), drapeaux.get(c)]))
    return creerDevoilementCoeurs({ d, code, drapeaux, portraits, grands, adresses, tuile, habillage: lu.habillage })
  }
  const D = deDevoilement(d, code), plan = planFond(d), m = await creerSpectacle(nom, { largeur: 1920, samples: 4, ...(globalThis.__DOUZE_POINTS_SPECTACLE ?? {}) })
  try { m.charger(D, await images(D, { portraits })) } catch (e) { m.detruire(); throw e }
  const fin = d.bords.reperes.fin
  return { duree: fin, detruire: () => m.detruire(), dessiner(g, t, L, H) {
    if (m.perdu) throw new Error('la carte graphique a lâché')
    const s = Math.min(t, fin - 1) / 1000, q = momentDevoilement(s, plan, D)
    sous(lu.habillage, () => m.peindre(q.m, q.t, s, { ecrire: q.ecrire, propre: q.propre ?? true }))
    g.setTransform(1, 0, 0, 1, 0, 0)
    if (!m.plat) g.drawImage(m.g, 0, 0, L, H)
    g.drawImage(m.d, 0, 0, L, H)
  } }
}

/** Tourne la vidéo et l'envoie au NAS ; mêmes outils que `tournerHymne`. Rend { etat, taille }, ou null si arrêté. */
export async function tournerDevoilement(lu, { continuer = async () => true, surImage = () => {}, menager = false } = {}) {
  const reglage = { ...reglageFilm(), debit: 6_000_000 }, codec = await codecVideo(reglage)
  if (!codec) throw new Error('Ce navigateur ne sait pas encoder en VP9 ni en VP8.')
  const scene = await sceneDevoilement(lu)
  try {
    const neuf = await encoder({ scene, config: codec.config, reglage, a: 0, b: Math.ceil((scene.duree / 1000) * reglage.fps), cles: new Set(), continuer, surImage, menager })
    if (!neuf || !(await continuer())) return null
    const film = monter({ reglage, piste: codec.piste, images: neuf.images, meta: neuf.meta, son: null })
    return { etat: await envoyerFilm(lu.soiree_id, film, { empreinte: lu.empreinte, duree: (scene.duree / 1000).toFixed(3) }, () => {}, 'devoilement'), taille: film.size }
  } finally { scene.detruire() }
}
