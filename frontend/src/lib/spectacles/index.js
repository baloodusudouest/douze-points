// 1.59 (demande du propriétaire du 28/12/2026) : les décors photo. Un habillage peut porter une mise en scène complète, en volume,
// posée sur les photos du lieu (`decor.scene`) : une scène par moment de la soirée, nourrie des vraies données (donnees.js).
// Le même dessin sert en direct (Spectacle.svelte) et image par image dans le film de l'ouverture (sceneHymne.js) : tout ne dépend que
// du temps donné. Chargé seulement quand un écran en a besoin (three.js pèse) ; en panne, l'écran habituel est dessous.
// Une scène de plus : ses photos dans public/spectacles/<nom>/, son module (une classe `Spectacle` qui étend Train), sa ligne dans SCENES.
import { chargerDrapeaux } from '../drapeaux.js'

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
  const [mod, , photos] = await Promise.all([s.module(), s.polices().then(() => Promise.all([`700 40px "${s.titre}"`, '700 40px "Barlow Condensed"', '600 40px "Barlow Condensed"'].map((f) => document.fonts.load(f, 'Aéėł0'))).catch(() => {})),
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
