// 1.59 (demande du propriétaire du 28/12/2026) : les décors photo. Un habillage peut porter une mise en scène complète, en volume,
// posée sur les photos du lieu (`decor.scene`) : une scène par moment de la soirée, nourrie des vraies données (donnees.js).
// Le même dessin sert en direct (Spectacle.svelte) et image par image dans le film de l'ouverture (sceneHymne.js) : tout ne dépend que
// du temps donné. Chargé seulement quand un écran en a besoin (three.js pèse) ; en panne, l'écran habituel est dessous.
// Une scène de plus : ses photos dans public/spectacles/<nom>/, son module (une classe `Spectacle` qui étend Train), sa ligne dans SCENES.
import { chargerDrapeaux } from '../drapeaux.js'
import PHOTOS from './villes/photos.json'

// 1.78 : les villes en photo partagent un moteur (ville.js) ; chacune a sa fiche, sa police et ses douze photos
const ville = (nom, titre, module, police) => ({ module, titre, photos: PHOTOS[nom], polices: () => Promise.all([police(), import('@fontsource/barlow-condensed/600.css'), import('@fontsource/barlow-condensed/700.css')]) })
// 1.79 : les mondes tout en 3D partagent une régie et un plateau (mondes/) ; chacun a son fichier, et aucune photo
const monde = (titre, module, police) => ({ titre, photos: [], module: async () => { const [r, m] = await Promise.all([import('./mondes/regie.js'), module()]); return { Spectacle: r.spectacle(m.MONDE) } },
  polices: () => Promise.all([police(), import('@fontsource/barlow-condensed/600.css'), import('@fontsource/barlow-condensed/700.css')]) })

export const SCENES = {
  'malmo-2024': { module: () => import('./malmo2024.js'), polices: () => Promise.all([import('@fontsource/barlow-condensed/700.css'), import('@fontsource/barlow-condensed/600.css')]), titre: 'Barlow Condensed',
    photos: ['01-quai', '02-detroit-pont', '03-ville', '04-voie-sol', '05-pont-axe', '06-hall-gare', '07-hall-departs', '08-avant', '08-fond', '09-paysage', '10-triage', '10-voie', '11-beton', '12-ballast', 'm01', 'm02', 'm03', 'm04', 'm05', 'm10'] },
  'copenhague-2014': { module: () => import('./copenhague2014.js'), polices: () => Promise.all([import('@fontsource/josefin-sans/700.css'), import('@fontsource/barlow-condensed/600.css'), import('@fontsource/barlow-condensed/700.css')]), titre: 'Josefin Sans',
    photos: ['01-canal-axe', '02-facades', '03-dedans', '03-fenetre', '04-avant', '04-terrasse', '05-sous-le-pont', '06-pont-levis', '07-toits', '08-quai-profil', '09-grande-place', '10-port-ouvert', '11-aube', '13-bois-bateau', '14-voile'] },
  // 1.64 : tout en 3D, sans photo
  'malmo-2024-notice': { module: () => import('./malmo-notice.js'), polices: () => Promise.all([import('@fontsource/outfit/600.css'), import('@fontsource/outfit/700.css'), import('@fontsource/barlow-condensed/600.css'), import('@fontsource/barlow-condensed/700.css')]), titre: 'Outfit', photos: [] },
  'copenhague-2014-papier': { module: () => import('./copenhague-papier.js'), polices: () => Promise.all([import('@fontsource/gloock/400.css'), import('@fontsource/barlow-condensed/600.css'), import('@fontsource/barlow-condensed/700.css')]), titre: 'Gloock', photos: [] },
  // 1.69 : dessiné à plat (canvas 2D) : aussi l'accueil, le mode d'emploi, le départ, l'émission, notre pays et les jumeaux
  'lot-et-garonne': { plat: true, module: () => import('./lot-et-garonne/dessin.js'), polices: () => Promise.all([import('@fontsource/syne/600.css'), import('@fontsource/syne/800.css'), import('@fontsource-variable/bricolage-grotesque/wdth.css')]),
    fontes: ['600 60px Syne', '800 60px Syne', '800 condensed 60px "Bricolage Grotesque Variable"'], titre: 'Syne', photos: [] },
  'paris-toits': { module: () => import('./paris-toits.js'), polices: () => Promise.all([import('@fontsource/federo/400.css'), import('@fontsource/barlow-condensed/600.css'), import('@fontsource/barlow-condensed/700.css')]), titre: 'Federo',
    photos: ['01-toits-axe', '02-lucarne', '03-faitages-profil', '04-avant', '04-mansarde', '05-facade-face', '07-escalier', '08-mur-pignon', '09-rue-dessous', '10-ville-nuit', '11-ville-allumee', '12-zinc', 'l01', 'l03', 'l05', 'l09', 'l10', 'm07'] },
  'athenes-atelier': { module: () => import('./athenes-atelier.js'), polices: () => Promise.all([import('@fontsource/cinzel/700.css'), import('@fontsource/barlow-condensed/600.css'), import('@fontsource/barlow-condensed/700.css')]), titre: 'Cinzel',
    photos: ['01-cour-axe', '02-niche', '03-etabli-profil', '04-banc-de-marbre', '06-carriere', '07-colonnade-nuit', '08-stele', '09-cour-dessus', '10-temple-nuit', '11-temple-aube', '12-marbre-brut', 'm10'] },
  'athenes-theatre': ville('athenes-theatre', 'Cinzel', () => import('./villes/athenes-theatre.js'), () => import('@fontsource/cinzel/700.css')),
  'bakou-2012': ville('bakou-2012', 'Cinzel', () => import('./villes/bakou-2012.js'), () => import('@fontsource/cinzel/700.css')),
  'bale-2025': ville('bale-2025', 'Permanent Marker', () => import('./villes/bale-2025.js'), () => import('@fontsource/permanent-marker/400.css')),
  'burgas-2027': ville('burgas-2027', 'Fredoka', () => import('./villes/burgas-2027.js'), () => import('@fontsource/fredoka/700.css')),
  'dusseldorf-2011': ville('dusseldorf-2011', 'Space Grotesk', () => import('./villes/dusseldorf-2011.js'), () => import('@fontsource/space-grotesk/700.css')),
  'helsinki-brise-glace': ville('helsinki-brise-glace', 'Figtree', () => import('./villes/helsinki-brise-glace.js'), () => import('@fontsource/figtree/700.css')),
  'helsinki-sauna': ville('helsinki-sauna', 'Plus Jakarta Sans', () => import('./villes/helsinki-sauna.js'), () => import('@fontsource/plus-jakarta-sans/700.css')),
  'kyiv-2017': ville('kyiv-2017', 'Gloock', () => import('./villes/kyiv-2017.js'), () => import('@fontsource/gloock/400.css')),
  'lisbonne-2018': ville('lisbonne-2018', 'Fredoka', () => import('./villes/lisbonne-2018.js'), () => import('@fontsource/fredoka/700.css')),
  'liverpool-2023': ville('liverpool-2023', 'Rubik', () => import('./villes/liverpool-2023.js'), () => import('@fontsource/rubik/700.css')),
  'londres': ville('londres', 'Bodoni Moda', () => import('./villes/londres.js'), () => import('@fontsource/bodoni-moda/700.css')),
  'malmo-2013': ville('malmo-2013', 'Red Hat Display', () => import('./villes/malmo-2013.js'), () => import('@fontsource/red-hat-display/700.css')),
  'oslo-2010': ville('oslo-2010', 'Outfit', () => import('./villes/oslo-2010.js'), () => import('@fontsource/outfit/700.css')),
  'paris-cabaret': ville('paris-cabaret', 'Federo', () => import('./villes/paris-cabaret.js'), () => import('@fontsource/federo/400.css')),
  'paris-vitrines': ville('paris-vitrines', 'Gloock', () => import('./villes/paris-vitrines.js'), () => import('@fontsource/gloock/400.css')),
  'rome': ville('rome', 'Cinzel', () => import('./villes/rome.js'), () => import('@fontsource/cinzel/700.css')),
  'rotterdam-2020': ville('rotterdam-2020', 'Lexend', () => import('./villes/rotterdam-2020.js'), () => import('@fontsource/lexend/700.css')),
  'rotterdam-2021': ville('rotterdam-2021', 'Montserrat', () => import('./villes/rotterdam-2021.js'), () => import('@fontsource/montserrat/700.css')),
  'stockholm-2016': ville('stockholm-2016', 'Space Grotesk', () => import('./villes/stockholm-2016.js'), () => import('@fontsource/space-grotesk/700.css')),
  'tel-aviv-2019': ville('tel-aviv-2019', 'Unbounded', () => import('./villes/tel-aviv-2019.js'), () => import('@fontsource/unbounded/700.css')),
  'turin-2022': ville('turin-2022', 'Federo', () => import('./villes/turin-2022.js'), () => import('@fontsource/federo/400.css')),
  'vienne-2015': ville('vienne-2015', 'Cinzel', () => import('./villes/vienne-2015.js'), () => import('@fontsource/cinzel/700.css')),
  'vienne-2026': ville('vienne-2026', 'Bodoni Moda', () => import('./villes/vienne-2026.js'), () => import('@fontsource/bodoni-moda/700.css')),
  'bakou-2012-3d': monde('Cormorant SC', () => import('./mondes/bakou-2012-3d.js'), () => import('@fontsource/cormorant-sc/700.css')),
  'burgas-2027-3d': monde('Metamorphous', () => import('./mondes/burgas-2027-3d.js'), () => import('@fontsource/metamorphous/400.css')),
  'kyiv-2017-3d': monde('Forum', () => import('./mondes/kyiv-2017-3d.js'), () => import('@fontsource/forum/400.css')),
  'lisbonne-2018-3d': monde('Yeseva One', () => import('./mondes/lisbonne-2018-3d.js'), () => import('@fontsource/yeseva-one/400.css')),
  'liverpool-2023-3d': monde('Almendra SC', () => import('./mondes/liverpool-2023-3d.js'), () => import('@fontsource/almendra-sc/400.css')),
  'malmo-2013-3d': monde('Syncopate', () => import('./mondes/malmo-2013-3d.js'), () => import('@fontsource/syncopate/700.css')),
  'oslo-2010-3d': monde('Uncial Antiqua', () => import('./mondes/oslo-2010-3d.js'), () => import('@fontsource/uncial-antiqua/400.css')),
  'rotterdam-2021-3d': monde('Abril Fatface', () => import('./mondes/rotterdam-2021-3d.js'), () => import('@fontsource/abril-fatface/400.css')),
  'stockholm-2016-3d': monde('Vollkorn SC', () => import('./mondes/stockholm-2016-3d.js'), () => import('@fontsource/vollkorn-sc/700.css')),
  'tel-aviv-2019-3d': monde('Marcellus SC', () => import('./mondes/tel-aviv-2019-3d.js'), () => import('@fontsource/marcellus-sc/400.css')),
  'turin-2022-3d': monde('Bodoni Moda', () => import('./mondes/turin-2022-3d.js'), () => import('@fontsource/bodoni-moda/900.css')),
  'vienne-2015-3d': monde('Federo', () => import('./mondes/vienne-2015-3d.js'), () => import('@fontsource/federo/400.css')),
  'vienne-2026-3d': monde('Oswald', () => import('./mondes/vienne-2026-3d.js'), () => import('@fontsource/oswald/700.css')),
  'rotterdam-2020-3d': monde('Lilita One', () => import('./mondes/rotterdam-2020-3d.js'), () => import('@fontsource/lilita-one/400.css')),
  'paris-3d': monde('Bowlby One', () => import('./mondes/paris-3d.js'), () => import('@fontsource/bowlby-one/400.css')),
  'dusseldorf-2011-3d': monde('Grenze Gotisch', () => import('./mondes/dusseldorf-2011-3d.js'), () => import('@fontsource/grenze-gotisch/700.css')),
  'bale-2025-3d': monde('Righteous', () => import('./mondes/bale-2025-3d.js'), () => import('@fontsource/righteous/400.css')),
}
/** Un décor dessiné à plat joue tous les écrans de la télé, pas seulement ceux du dévoilement. */
export const estPlat = (nom) => !!SCENES[nom]?.plat
export { M } from './donnees.js'

const charger = (src) => new Promise((ok, non) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => non(new Error(`Photo illisible : ${src}`)); i.src = src })
const toile = (l, h) => Object.assign(document.createElement('canvas'), { width: l, height: h })
const couvrir = (g, img, x, y, l, h) => { const iw = img.naturalWidth || img.width, ih = img.naturalHeight || img.height, e = Math.max(l / iw, h / ih); g.drawImage(img, x + (l - iw * e) / 2, y + (h - ih * e) * 0.35, iw * e, ih * e) }
const TEINTES = [['#ff5d73', '#2b1040'], ['#3fb6ff', '#0b1c44'], ['#ffb02e', '#3f1208'], ['#7bdc6a', '#06312e'], ['#c77dff', '#1b0b46'], ['#ff8a3d', '#3a0b24'], ['#42e0c8', '#07283c']]
/** Sans photo : l'initiale sur une couleur. */
function initiale(prenom, k) {
  const c = toile(512, 512), g = c.getContext('2d'), [a, b] = TEINTES[k % TEINTES.length], d = g.createLinearGradient(0, 0, 300, 512)
  d.addColorStop(0, a); d.addColorStop(1, b); g.fillStyle = d; g.fillRect(0, 0, 512, 512)
  g.fillStyle = '#fffaf0'; g.font = '700 300px "Barlow Condensed", Inter, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText((prenom || '?').slice(0, 1).toUpperCase(), 256, 280)
  return c
}
/** Un invité dans le décor : sa photo dans un cadre doré posé debout (1024 × 640, fond transparent). La photo détourée prendra sa place. */
export function encadre(img) {
  const c = toile(1024, 640), g = c.getContext('2d'), l = 452, h = 566, x = (1024 - l) / 2, y = 640 - h - 14
  const or = g.createLinearGradient(x, y, x + l, y + h); or.addColorStop(0, '#fff0bd'); or.addColorStop(0.45, '#d9a13a'); or.addColorStop(0.55, '#f7d584'); or.addColorStop(1, '#9a661a')
  g.fillStyle = or; g.beginPath(); g.roundRect(x, y, l, h, 34); g.fill()
  g.save(); g.beginPath(); g.roundRect(x + 20, y + 20, l - 40, h - 40, 20); g.clip(); couvrir(g, img, x + 20, y + 20, l - 40, h - 40); g.restore()
  return c
}
function visage(img) { const c = toile(256, 256); couvrir(c.getContext('2d'), img, 0, 0, 256, 256); return c }
/** Les deux couleurs franches d'un drapeau. */
export function teintesDe(c) {
  const p = toile(60, 45), g = p.getContext('2d', { willReadFrequently: true }); g.drawImage(c, 0, 0, 60, 45)
  const d = g.getImageData(0, 0, 60, 45).data, n = {}
  for (let j = 0; j < d.length; j += 4) {
    const [r, v, b] = [d[j], d[j + 1], d[j + 2]]
    if (Math.max(r, v, b) - Math.min(r, v, b) > 60) (n[`${r >> 5}-${v >> 5}-${b >> 5}`] ??= [0, r, v, b])[0]++
  }
  const s = Object.values(n).sort((a, b) => b[0] - a[0]), a = s[0] ?? [0, 255, 255, 255], b = s.find((q) => Math.abs(q[1] - a[1]) + Math.abs(q[2] - a[2]) + Math.abs(q[3] - a[3]) > 130) ?? [0, 255, 255, 255]
  return [a, b].map((q) => { const k = Math.min(2.6, 215 / Math.max(q[1], q[2], q[3], 1)); return `rgb(${q.slice(1).map((x) => Math.min(255, Math.round(x * k))).join(',')})` })
}
/** 1.59.1 (remarque du propriétaire) : les drapeaux, dessinés en grand : à 200 × 150, croix, aigles et étoiles bavaient sur les voiles et les voitures. */
const DR = [800, 600]
const sansDrapeau = () => { const c = toile(200, 150), g = c.getContext('2d'); g.fillStyle = '#e5559f'; g.fillRect(0, 0, 200, 150); return c }

/** Les images d'une soirée : `D` (donnees.js), `portraits` : Map id → image (null : pas de photo), `qr` : image ou null. */
export async function images(D, { portraits = new Map(), qr = null, drapeaux = null } = {}) {
  const codes = [...new Set([...D.pays.map((p) => p.code), ...(D.notres ?? []).map((p) => p.code), 'dk', 'se'])],          // le Danemark et la Suède : des bateaux et des trains du décor
    lus = drapeaux ?? await chargerDrapeaux(codes.filter(Boolean), { largeur: DR[0], hauteur: DR[1] }).catch(() => new Map()), dr = {}, te = {}
  for (const c of codes) {
    let i = lus.get(c) ?? sansDrapeau()
    if (i.width !== DR[0] || i.height !== DR[1]) { const q = toile(...DR), g = q.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(i, 0, 0, ...DR); i = q }
    dr[c] = i; te[c] = teintesDe(i)
  }
  const bruts = new Map([...(D.salle ?? []), ...D.gens].map((v) => [String(v.id), portraits.get(v.id) || portraits.get(String(v.id)) || null]))
  const gens = D.gens.map((v, k) => portraits.get(v.id) || portraits.get(String(v.id)) || initiale(v.prenom, k))
  return { drapeaux: dr, teintes: te, gens: gens.map(encadre), visages: gens.map(visage), bruts, qr }
}

/** 1.69 : un décor dessiné à plat (canvas 2D, sans carte graphique ni three.js), au même contrat qu'un décor en volume : `g` reste vide,
 * tout est sur `d`. Le module rend une classe `Dessin` : charger(D, A), rendu(x, m, t, h), textes(m, t), rideau(avant, m), passage(u, garde) et `tx`. */
async function creerPlat(s) {
  const [mod] = await Promise.all([s.module(), s.polices().then(() => Promise.all(s.fontes.map((f) => document.fonts.load(f, 'Aéėł0')))).catch(() => {})])
  const g = toile(1, 1), d = toile(1920, 1080), x = d.getContext('2d', { alpha: false }), n = new mod.Dessin(x)
  await n.preparer?.()
  let cle = null, debut = -9
  const garde = toile(1920, 1080), gx = garde.getContext('2d', { alpha: false })
  return {
    g, d, plat: true, perdu: false, largeur: 1920, taille() {}, get peint() { return cle !== null },
    charger: (D, A) => n.charger(D, A),
    heure3: (i, u) => n.heure3(i, u),
    peindre(m, t, h, { passe = true, ecrire = null, propre = true } = {}) {
      if (m !== cle) { if (cle !== null && passe && h >= debut && n.rideau(cle, m)) { gx.drawImage(d, 0, 0); debut = h } else debut = -9; cle = m }
      x.setTransform(1, 0, 0, 1, 0, 0); x.globalAlpha = 1; x.globalCompositeOperation = 'source-over'; x.setLineDash([])
      x.save(); n.rendu(m, t, h); if (propre) n.textes?.(m, t); x.restore()
      if (ecrire) { x.save(); ecrire(x, n.tx); x.restore() }
      const u = h - debut
      if (u >= 0 && u < n.PASSE) { x.save(); n.passage(u, garde); x.restore() }
    },
    async chauffer() {},
    detruire() {},
  }
}

/** Le spectacle d'un habillage, prêt à dessiner. Lève une erreur si la 3D ou une photo manque : l'écran habituel reprend. */
export async function creerSpectacle(nom, { largeur = 1280, samples = 4, sans = false } = {}) {
  if (sans) throw new Error('décor en volume refusé (test)')
  const s = SCENES[nom]
  if (!s) throw new Error(`Mise en scène inconnue : ${nom}`)
  if (s.plat) return creerPlat(s)
  const [mod, , photos] = await Promise.all([s.module(), s.polices().then(() => Promise.all([`700 40px "${s.titre}"`, `400 40px "${s.titre}"`, '700 40px "Barlow Condensed"', '600 40px "Barlow Condensed"'].map((f) => document.fonts.load(f, 'Aéėł0'))).catch(() => {})),
    Promise.all(s.photos.map(async (p) => [p, await charger(`/spectacles/${nom}/${p}.webp`)]))])
  const g = toile(16, 9), d = toile(1920, 1080), n = new mod.Spectacle(g, d, { photos: Object.fromEntries(photos), gens: [], visages: [], drapeaux: {}, teintes: {} }, { largeur, samples })
  n.preparer?.()
  let cle = null, debut = -9, perdu = false
  g.addEventListener('webglcontextlost', (e) => { e.preventDefault(); perdu = true })
  return {
    g, d,
    get largeur() { return n.L },
    get perdu() { return perdu },
    taille: (l) => n.taille(l),
    charger: (D, A) => { n.charger(D, A) },
    heure3: (i, u) => n.heure3(i, u),
    /** La place libre à côté de l'invité `i`, pour ses photos et son rôle (invite.js). */
    cotePhotos: (i, n_) => n.cotePhotos?.(i, n_),
    /** Dessine un moment. `h` : l'heure de la page ou du film (s), pour le décor et le passage d'un moment à l'autre ; `ecrire(x)` : des textes en plus. */
    peindre(m, t, h, { passe = true, ecrire = null, propre = true } = {}) {
      if (m !== cle) { if (cle !== null && passe && h >= debut) { n.garder(); debut = h } else debut = -9; cle = m }
      n.rendu(m, t, h)
      if (propre) n.textes(m, t)
      ecrire?.(n.x, n.tx)
      const u = h - debut
      if (u >= 0 && u < 0.7) n.passage(u)
    },
    /** Prépare une scène à l'avance (matières, programmes), sans rien montrer. */
    async chauffer(m, souffler = async () => {}) {
      const s = n.scene(m), vues = new Set()
      await souffler()
      await n.R.compileAsync?.(s.S, n.cam)
      // 1.59.1 : les images partent aussi sur la carte graphique, une à la fois : sinon elles partaient toutes à la première image de la scène
      s.S.traverse((o) => { for (const q of [].concat(o.material ?? [])) for (const v of [...Object.values(q), ...Object.values(q.uniforms ?? {}).map((e) => e?.value)]) if (v?.isTexture && !v.isRenderTargetTexture && v.image) vues.add(v) })
      for (const v of vues) { if (perdu || n.sc[m] !== s) return; n.R.initTexture(v); await souffler() }
    },
    detruire: () => n.detruire(),
  }
}
