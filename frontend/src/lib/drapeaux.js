// 1.25 (demande du propriétaire du 18/12/2026) : la couronne de drapeaux du tour à 360° autour de la maison, à la fin de
// l'ouverture. Les images viennent du paquet flag-icons (licence MIT), comme Drapeau.svelte ; chacune n'est chargée
// que si elle sert. Même dessin en direct (marqueurs de la carte) et dans le film (canvas).
const IMAGES = import.meta.glob('/node_modules/flag-icons/flags/4x3/*.svg', { eager: true, query: '?url', import: 'default' })
// 1.81 : les pays disparus, dessinés ici
const DISPARUS = import.meta.glob('/src/drapeaux/*.svg', { eager: true, query: '?url', import: 'default' })

/** L'adresse de l'image du drapeau d'un pays (code ISO à deux lettres), ou null. */
export function urlDrapeau(code) {
  const c = (code || '').toLowerCase()
  return c ? IMAGES[`/node_modules/flag-icons/flags/4x3/${c}.svg`] ?? DISPARUS[`/src/drapeaux/${c}.svg`] ?? null : null
}

// 1.26.1 (capture du propriétaire du 18/12/2026 : des aplats et des drapeaux blancs au lieu des vrais) : les SVG de
// flag-icons n'ont pas de largeur ni de hauteur, seulement un viewBox 640 × 480 ; le navigateur leur donne alors 300 × 150
// et y loge le drapeau au milieu, si bien que les tranches du dessin ondulé tombaient sur les marges ou sur une seule
// bande. Chaque drapeau est donc chargé avec sa taille écrite (640 × 480), puis rendu une fois dans un canvas 4:3.
export const LARGEUR_DRAPEAU = 320
export const HAUTEUR_DRAPEAU = 240

/** Les drapeaux, prêts à dessiner (film) : code → canvas 4:3 ; un drapeau qui ne charge pas est omis.
 * `garde` (1.84.2) : dans la mémoire de l'ordinateur, pas celle de la carte graphique : un redémarrage de la carte ne les noircit pas. */
export async function chargerDrapeaux(codes, { largeur = LARGEUR_DRAPEAU, hauteur = HAUTEUR_DRAPEAU, garde = false } = {}) {
  const sortie = new Map()
  await Promise.all(codes.map(async (code) => {
    const src = urlDrapeau(code)
    if (!src) return
    let lien = null
    try {
      const texte = await (await fetch(src)).text()
      const avecTaille = texte.replace(/<svg\b/, '<svg width="640" height="480" preserveAspectRatio="none"')
      lien = URL.createObjectURL(new Blob([avecTaille], { type: 'image/svg+xml' }))
      const img = new Image()
      img.src = lien
      await img.decode()
      const c = document.createElement('canvas')
      c.width = largeur; c.height = hauteur                  // 1.28 : l'hymne les veut en grand (960 × 720)
      c.getContext('2d', { willReadFrequently: garde }).drawImage(img, 0, 0, largeur, hauteur)
      sortie.set(code, c)
    } catch { /* drapeau omis */ } finally { if (lien) URL.revokeObjectURL(lien) }
  }))
  return sortie
}

/** Un drapeau sur son mât, posé au sol en (x, y) : `echelle` selon la profondeur, `alpha` pour l'apparition. Le drapeau
 * ondule légèrement avec `age` (ms). Dimensions prévues pour 1920 × 1080 (`k` : échelle de l'écran). */
export function dessinerDrapeau(g, img, x, y, { echelle = 1, alpha = 1, k = 1, age = 0 } = {}) {
  if (alpha <= 0 || !img) return
  const e = echelle * k
  const mat = 118 * e, l = 76 * e, h = 57 * e
  g.save()
  g.globalAlpha = alpha
  // ombre au sol
  g.fillStyle = 'rgba(0, 0, 0, 0.35)'
  g.beginPath(); g.ellipse(x, y, 9 * e, 3.5 * e, 0, 0, Math.PI * 2); g.fill()
  // le mât
  g.strokeStyle = 'rgba(235, 230, 225, 0.95)'
  g.lineWidth = Math.max(1.5, 3.2 * e)
  g.lineCap = 'round'
  g.beginPath(); g.moveTo(x, y); g.lineTo(x, y - mat); g.stroke()
  g.fillStyle = '#f3d27a'
  g.beginPath(); g.arc(x, y - mat, 4.2 * e, 0, Math.PI * 2); g.fill()
  // le drapeau, en bandes verticales légèrement ondulées
  const tranches = 12, haut = y - mat + 3 * e
  g.shadowColor = 'rgba(0, 0, 0, 0.45)'
  g.shadowBlur = 8 * e
  for (let i = 0; i < tranches; i++) {
    const u = i / tranches
    const dy = Math.sin(u * Math.PI * 2 + age / 260) * 3.2 * e * u
    const lw = img.width || LARGEUR_DRAPEAU, lh = img.height || HAUTEUR_DRAPEAU
    g.drawImage(img, lw * u, 0, lw / tranches, lh, x + l * u, haut + dy, l / tranches + 0.6, h)
  }
  g.restore()
}
