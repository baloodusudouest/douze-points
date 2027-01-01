// 1.59 : le décor des habillages à photo (`decor.scene`), pour les écrans d'attente et partout où la scène en volume ne joue pas :
// la photo du lieu, qui glisse lentement et change toutes les vingt-quatre secondes ; elle ne s'assombrit que derrière ce qui est écrit.
import { C, E } from '../habillage.js'
import { borne, lisse, monde, rgb, sort } from './commun.js'

const FONDS = {
  'malmo-2024': { attente: ['02-detroit-pont', '06-hall-gare', '01-quai', '05-pont-axe'], fort: '06-hall-gare' },
  'copenhague-2014': { attente: ['01-canal-axe', '08-quai-profil', '10-port-ouvert', '09-grande-place'], fort: '08-quai-profil' },
  // 1.64 : les décors tout en 3D n'ont pas de photo ; quatre vues prises dans leurs propres scènes
  'malmo-2024-notice': { attente: ['01-chaise', '02-chaise', '03-chaise'], fort: '04-bloc' },
  'copenhague-2014-papier': { attente: ['01-mer', '02-chateau', '03-cygnes'], fort: '04-soldats' },
  // 1.69 : dessiné à plat ; quatre vues de ses propres scènes, sans texte
  'lot-et-garonne': { attente: ['01-pont', '02-lune', '03-riviere'], fort: '04-courants' },
  // 1.78 : les villes
  'burgas-2027': { attente: ['01-plage-axe', '06-jetee', '07-sous-la-jetee'], fort: '03-rivage-profil' },
  'vienne-2026': { attente: ['01-salle-axe', '03-galerie-profil', '10-salle-sombre'], fort: '07-escalier' },
  'bale-2025': { attente: ['01-ruelle-axe', '03-rue-profil', '10-fleuve'], fort: '07-escalier-ruelle' },
  'liverpool-2023': { attente: ['01-stade-axe', '03-touche-profil', '10-stade-eteint'], fort: '07-tunnel' },
  'turin-2022': { attente: ['01-arcades', '03-rue-profil', '10-coupole'], fort: '07-studio' },
  'rotterdam-2021': { attente: ['01-terminal-axe', '03-quai-profil', '10-mer-nuit'], fort: '07-ecluse' },
  'rotterdam-2020': { attente: ['01-allee-axe', '03-mur-de-portes', '10-fleuve-nuit'], fort: '07-piles-dessus' },
  'tel-aviv-2019': { attente: ['07-rivage-axe', '01-plage-dessus', '10-plage-crepuscule'], fort: '05-eau-dessus' },
  'lisbonne-2018': { attente: ['01-rue-en-pente', '03-rue-profil', '10-fleuve'], fort: '07-belvedere' },
  'kyiv-2017': { attente: ['01-allee', '03-boulevard-profil', '10-fleuve'], fort: '07-passerelle' },
  'stockholm-2016': { attente: ['01-quais-axe', '03-toits-profil', '10-ville-haut'], fort: '07-tunnel-roche' },
  'vienne-2015': { attente: ['01-etabli', '03-rue-miniature', '10-ville-loin-nuit'], fort: '07-palais-miniature' },
  'malmo-2013': { attente: ['01-mer-axe', '03-mer-profil', '10-detroit-nuit'], fort: '07-digue' },
  'bakou-2012': { attente: ['01-baie', '03-rempart-profil', '10-mer-nuit'], fort: '07-colline' },
  'dusseldorf-2011': { attente: ['01-allee-machines', '03-mur-profil', '10-salle-eteinte'], fort: '07-haut-parleurs' },
  'oslo-2010': { attente: ['01-elan', '03-piste-profil', '10-fjord-nuit'], fort: '07-tremplin-face' },
  'londres': { attente: ['01-rue-des-theatres', '03-trottoir-profil', '09-toits'], fort: '07-galerie' },
  'paris-toits': { attente: ['01-toits-axe', '10-ville-nuit', '05-facade-face'], fort: '07-escalier' },
  'paris-cabaret': { attente: ['09-facade', '10-rideau-ferme', '05-escalier'], fort: '03-scene-profil' },
  'paris-vitrines': { attente: ['01-boulevard', '10-facade-nuit', '07-hall'], fort: '04-scene' },
  'rome': { attente: ['01-place', '06-colonnade', '07-arche'], fort: '09-toits-rome' },
  'athenes-atelier': { attente: ['01-cour-axe', '07-colonnade-nuit', '10-temple-nuit'], fort: '09-cour-dessus' },
  'athenes-theatre': { attente: ['01-theatre-axe', '03-colonnes-profil', '07-oliveraie'], fort: '08-fronton' },
  'helsinki-brise-glace': { attente: ['01-banquise-axe', '03-quai-gele', '10-large-nuit'], fort: '07-chenal' },
  'helsinki-sauna': { attente: ['01-ponton-axe', '10-lac-nuit', '07-bouleaux'], fort: '08-mur-rondins' },
  // 1.79 : les mondes tout en 3D, pris en photo par eux-mêmes
  'burgas-2027-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
  'vienne-2026-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
  'bale-2025-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
  'liverpool-2023-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
  'turin-2022-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
  'rotterdam-2021-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
  'rotterdam-2020-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
  'tel-aviv-2019-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
  'lisbonne-2018-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
  'kyiv-2017-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
  'stockholm-2016-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
  'vienne-2015-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
  'malmo-2013-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
  'bakou-2012-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
  'dusseldorf-2011-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
  'oslo-2010-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
  'paris-3d': { attente: ['fond-1', 'fond-2', 'fond-3'], fort: 'fond-4' },
}
const TOUR = 24, lues = new Map()
function photo(scene, nom) {
  const src = `/spectacles/${scene}/${nom}.webp`
  if (!lues.has(src)) { const i = new Image(); i.src = src; lues.set(src, i) }
  const i = lues.get(src)
  return i.complete && i.naturalWidth ? i : null
}
/** Les photos d'un habillage, prêtes à dessiner (une vignette ne se peint qu'une fois). */
export async function preparerPhotos(donnees) {
  const f = FONDS[donnees?.decor.scene]
  if (f) await Promise.all([f.attente[0], f.fort].map((n) => { photo(donnees.decor.scene, n); return lues.get(`/spectacles/${donnees.decor.scene}/${n}.webp`).decode().catch(() => {}) }))
}
export function photos(toile) {
  return monde(toile, ({ g, W, H, X, ecrire, ombrer }) => {
    const scene = E.decor.scene, f = FONDS[scene] ?? FONDS['malmo-2024']
    function poser(nom, h, a) {
      const i = photo(scene, nom)
      if (!i || a <= 0) return
      // la photo est plus haute que l'écran : on garde le milieu, en s'approchant un peu
      const z = 1.06 + 0.05 * Math.sin(h * 0.13), l = W * z, b = (l * i.naturalHeight) / i.naturalWidth
      g.globalAlpha = a; g.imageSmoothingEnabled = true; g.drawImage(i, (W - l) / 2 + X(26) * Math.sin(h * 0.09), (H - b) * 0.55, l, b); g.globalAlpha = 1
    }
    const matiere = (image, h, x, y, l, b) => {
      if (!image) return
      g.drawImage(image, x, y, l, b)
      const n = 7, d = g.createLinearGradient(x, y, x + l, y + b * 0.25)          // les plis d'une toile
      for (let i = 0; i <= n * 2; i++) d.addColorStop(borne(i / (n * 2)), i % 2 ? `rgba(0,0,20,${(0.2 + 0.1 * Math.sin(h * 1.4 + i)).toFixed(3)})` : `rgba(255,255,255,${(0.07 + 0.05 * Math.sin(h * 1.4 + i)).toFixed(3)})`)
      g.fillStyle = d; g.fillRect(x, y, l, b)
    }
    return {
      droit: true, ombre: C.nuit, matiere,
      fond(ch, k, { force, bas }) {
        const q = ch.h / TOUR, i = Math.floor(q), u = lisse((q - i) * (TOUR / 2)), n = f.attente.length
        if (u < 1) poser(f.attente[(i + n - 1) % n], ch.h, 1)
        poser(f.attente[i % n], ch.h, u < 1 ? u : 1)
        if (force < 1 || bas > 0.8) { g.fillStyle = rgb(C.nuit, bas > 0.8 ? 0.6 : 1 - force); g.fillRect(0, 0, W, H) }
        g.fillStyle = rgb(C.nuit, 0.22); g.fillRect(0, 0, W, H); ombrer(k, 0.7)
      },
      fete(ch) { g.save(); g.globalCompositeOperation = 'lighter'; for (let i = 0; i < 46; i++) { const a = i * 2.39996, r = ((ch.h * 0.16 + i * 0.137) % 1), x = W * (0.5 + 0.62 * r * Math.cos(a)), y = H * (0.5 + 0.7 * r * Math.sin(a)), t = X(5 + (i % 4) * 4); const d = g.createRadialGradient(x, y, 0, x, y, t * 3); d.addColorStop(0, rgb(C.or[i % 2], 0.8 * (1 - r))); d.addColorStop(1, rgb(C.or[i % 2], 0)); g.fillStyle = d; g.fillRect(x - t * 3, y - t * 3, t * 6, t * 6) } g.restore() },
      chiffre(ch, n, p) {
        poser(f.fort, ch.h, 1); g.fillStyle = rgb(C.nuit, 0.35); g.fillRect(0, 0, W, H)
        const l = X(760), h = X(860), x = (W - l) / 2, y = (H - h) / 2
        g.save(); g.shadowColor = 'rgba(0,0,0,.7)'; g.shadowBlur = X(60); g.fillStyle = E.decor.rebours.fond; g.beginPath(); g.roundRect(x, y, l, h, X(48)); g.fill(); g.restore()
        g.strokeStyle = '#ffffff'; g.lineWidth = X(10); g.beginPath(); g.roundRect(x + X(20), y + X(20), l - X(40), h - X(40), X(36)); g.stroke()
        g.fillStyle = E.decor.rebours.chiffre; ecrire(String(n), X(720), W / 2, H / 2, 1 + 0.08 * (1 - sort(p / 0.2)))
      },
      ouvrir(p) { const c = new Path2D(), x = (W + X(500)) * sort(p) - X(250); c.moveTo(-10, -10); c.lineTo(x + X(120), -10); c.lineTo(x - X(120), H + 10); c.lineTo(-10, H + 10); c.closePath(); return c },
      front(p) { if (p >= 1) return; const x = (W + X(500)) * sort(p) - X(250), d = g.createLinearGradient(x - X(160), 0, x + X(160), 0); d.addColorStop(0, 'rgba(255,240,210,0)'); d.addColorStop(0.5, 'rgba(255,240,210,.5)'); d.addColorStop(1, 'rgba(255,240,210,0)'); g.fillStyle = d; g.fillRect(x - X(160), 0, X(320), H) },
    }
  })
}
