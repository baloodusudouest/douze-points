// 1.22 : les photos des invités et le repère « chez nous », dessinés sur une image du film de l'ouverture (dans
// l'animation en direct, ce sont des éléments de la page : PhotoGroupe.svelte ; même allure : cadre or pour le jury,
// argent pour le public, apparition qui rebondit, l'initiale quand la photo manque).
import { initiale } from './ouverture.js'

const OR = ['#e8c26a', 'rgba(232, 194, 106, 0.5)']
const ARGENT = ['#c9ccd2', 'rgba(201, 204, 210, 0.45)']

/** Les photos des invités (portraits de la carte d'arrivée), chargées d'avance : id → image, ou null (initiale). */
export async function chargerPortraits(invites, delai = 6000) {
  const sortie = new Map()
  await Promise.all(invites.map((g) => new Promise((ok) => {
    if (!g.portrait) { sortie.set(g.id, null); ok(); return }
    const img = new Image()
    const fin = (bon) => { clearTimeout(id); sortie.set(g.id, bon ? img : null); ok() }
    const id = setTimeout(() => fin(false), delai)
    img.onload = () => fin(img.naturalWidth > 0)
    img.onerror = () => fin(false)
    img.src = g.portrait
  })))
  return sortie
}

// rebond de l'apparition (comme l'animation « pop » de PhotoGroupe : 520 ms, cubic-bezier(0.2, 1.4, 0.4, 1))
function rebond(age, delai = 0, duree = 520) {
  const t = Math.min(1, Math.max(0, (age - delai) / duree))
  if (t <= 0) return { echelle: 0.2, alpha: 0 }
  const u = 1 - t
  const e = 1 - u * u * u * (1 - 1.9 * t)      // léger dépassement puis retour à 1
  return { echelle: 0.2 + 0.8 * Math.min(1.12, e), alpha: Math.min(1, t * 1.6) }
}

function photo(g, x, y, d, image, prenom, jury, alpha) {
  const [cadre, halo] = jury ? OR : ARGENT
  const r = d / 2
  g.save()
  g.globalAlpha *= alpha
  g.shadowColor = halo
  g.shadowBlur = d * 0.35
  g.fillStyle = '#26221e'
  g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill()
  g.shadowBlur = 0
  g.save()
  g.beginPath(); g.arc(x, y, r * 0.95, 0, Math.PI * 2); g.clip()
  if (image) {
    const c = Math.min(image.naturalWidth, image.naturalHeight)
    g.drawImage(image, (image.naturalWidth - c) / 2, (image.naturalHeight - c) / 2, c, c, x - r, y - r, d, d)
  } else {
    g.fillStyle = '#f2ece2'
    g.font = `600 ${Math.round(d * 0.42)}px Inter, system-ui, sans-serif`
    g.textAlign = 'center'; g.textBaseline = 'middle'
    g.fillText(initiale(prenom), x, y + d * 0.02)
  }
  g.restore()
  g.lineWidth = d * 0.05
  g.strokeStyle = cadre
  g.beginPath(); g.arc(x, y, r * 0.975, 0, Math.PI * 2); g.stroke()
  g.restore()
}

/** Un groupe de photos (même adresse : côte à côte, un peu chevauchées) centré en (x, y). `age` : ms depuis
 * l'apparition ; `noms` : les prénoms dessous. */
export function groupe(g, invites, images, x, y, taille, { age = 1e9, noms = true, alpha = 1 } = {}) {
  if (!invites.length || alpha <= 0) return
  const pas = taille * 0.82
  const largeur = taille + pas * (invites.length - 1)
  invites.forEach((inv, i) => {
    const { echelle, alpha: a } = rebond(age, i * 110)
    const cx = x - largeur / 2 + taille / 2 + i * pas
    photo(g, cx, y, taille * echelle, images.get(inv.id) ?? null, inv.prenom, inv.jury, a * alpha)
  })
  if (noms) {
    const a = rebond(age, 0).alpha * alpha
    g.save()
    g.globalAlpha *= a
    g.font = `600 ${Math.max(10, Math.round(taille * 0.2))}px Inter, system-ui, sans-serif`
    g.textAlign = 'center'; g.textBaseline = 'top'
    g.shadowColor = 'rgba(0, 0, 0, 0.9)'; g.shadowBlur = 6
    g.fillStyle = '#f2ece2'
    g.fillText(invites.map((v) => v.prenom).join(' · '), x, y + taille / 2 + taille * 0.08, taille * 5)
    g.restore()
  }
}

/** Le repère « chez nous » : un halo rose et une maison ; `lueur` (0 → 1) : la pulsation à l'arrivée des photos. */
export function maison(g, x, y, taille, { age = 1e9, lueur = 0, alpha = 1 } = {}) {
  const { echelle, alpha: a } = rebond(age)
  const pulse = lueur > 0 ? 1 + 0.8 * Math.sin(Math.min(1, lueur) * Math.PI) * (lueur < 0.4 ? 1 : 0.6) : 1
  const r = (taille / 2) * echelle * pulse
  g.save()
  g.globalAlpha *= a * alpha
  const halo = g.createRadialGradient(x, y, 0, x, y, r)
  halo.addColorStop(0, 'rgba(229, 85, 159, 0.9)')
  halo.addColorStop(0.6, 'rgba(229, 85, 159, 0.25)')
  halo.addColorStop(0.72, 'rgba(229, 85, 159, 0)')
  g.fillStyle = halo
  g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill()
  const s = r * 0.46 / 9                          // le dessin de la maison sur 24 × 24, centré
  g.translate(x - 12 * s, y - 12 * s)
  g.scale(s, s)
  g.fillStyle = '#fff4f9'
  g.shadowColor = 'rgba(255, 255, 255, 0.7)'; g.shadowBlur = 6
  g.fill(new Path2D('M3 11.5 12 4l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z'))
  g.restore()
}

/** Un trait de lumière d'un lieu vers chez nous (halo rose, cœur clair). */
export function trait(g, a, b, alpha = 1) {
  if (alpha <= 0) return
  g.save()
  g.globalAlpha *= alpha
  g.lineCap = 'round'
  g.strokeStyle = 'rgba(229, 85, 159, 0.45)'; g.lineWidth = 9; g.filter = 'blur(3px)'
  g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke()
  g.filter = 'none'
  g.strokeStyle = 'rgba(255, 214, 234, 0.95)'; g.lineWidth = 2.5
  g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke()
  g.restore()
}

/** La mention obligatoire des fonds de carte, en bas à droite de chaque image. */
export function attribution(g, L, H) {
  g.save()
  g.font = `${Math.max(9, Math.round(12 * L / 1920))}px Inter, system-ui, sans-serif`
  g.textAlign = 'right'; g.textBaseline = 'bottom'
  g.fillStyle = 'rgba(242, 236, 226, 0.55)'
  g.shadowColor = 'rgba(0, 0, 0, 0.8)'; g.shadowBlur = 3
  g.fillText('© OpenFreeMap © OpenMapTiles © OpenStreetMap', L - 10, H - 8)
  g.restore()
}
