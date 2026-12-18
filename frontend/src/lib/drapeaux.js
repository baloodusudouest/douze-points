// 1.25 (demande de Julien du 18/12/2026) : la couronne de drapeaux du tour à 360° autour de la maison, à la fin de
// l'ouverture. Les images viennent du paquet flag-icons (licence MIT), comme Drapeau.svelte ; chacune n'est chargée
// que si elle sert. Même dessin en direct (marqueurs de la carte) et dans le film (canvas).
const IMAGES = import.meta.glob('/node_modules/flag-icons/flags/4x3/*.svg', { eager: true, query: '?url', import: 'default' })

/** L'adresse de l'image du drapeau d'un pays (code ISO à deux lettres), ou null. */
export function urlDrapeau(code) {
  const c = (code || '').toLowerCase()
  return c ? IMAGES[`/node_modules/flag-icons/flags/4x3/${c}.svg`] ?? null : null
}

/** Les images des drapeaux, prêtes à dessiner (film) : code → HTMLImageElement ; un drapeau qui ne charge pas est omis. */
export async function chargerDrapeaux(codes) {
  const sortie = new Map()
  await Promise.all(codes.map(async (code) => {
    const src = urlDrapeau(code)
    if (!src) return
    const img = new Image()
    img.src = src
    try { await img.decode(); sortie.set(code, img) } catch { /* drapeau omis */ }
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
    g.drawImage(img, (img.naturalWidth || 640) * u, 0, (img.naturalWidth || 640) / tranches, img.naturalHeight || 480,
                x + l * u, haut + dy, l / tranches + 0.6, h)
  }
  g.restore()
}
