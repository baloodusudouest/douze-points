// 1.21 : dessin de la carte embarquée (lib/monde.json, Natural Earth 1:50m simplifié) sur un canvas, sans réseau.
// Utilisé par CarteFaisceaux (faisceaux des pays vers notre pays) et ZoomsPlats (zooms sans fond de carte en ligne).
import { projeter, surArc, rvb, bandes } from './ouverture.js'

const boites = new WeakMap()     // pays → [lonMin, latMin, lonMax, latMax] (calculée une fois)

function boite(p) {
  let b = boites.get(p)
  if (!b) {
    b = [180, 90, -180, -90]
    for (const anneau of p.p) for (const [lon, lat] of anneau) {
      if (lon < b[0]) b[0] = lon
      if (lat < b[1]) b[1] = lat
      if (lon > b[2]) b[2] = lon
      if (lat > b[3]) b[3] = lat
    }
    boites.set(p, b)
  }
  return b
}

/** Échelle de pixels du canvas (écran net sur les télés 4K, plafonnée pour rester fluide). */
export function regler(canvas) {
  const r = Math.min(window.devicePixelRatio || 1, 2)
  const L = canvas.clientWidth, H = canvas.clientHeight
  if (canvas.width !== Math.round(L * r) || canvas.height !== Math.round(H * r)) {
    canvas.width = Math.round(L * r)
    canvas.height = Math.round(H * r)
  }
  const g = canvas.getContext('2d')
  g.setTransform(r, 0, 0, r, 0, 0)
  return { g, L, H }
}

/** Fond et terres. `allumes` : pays de la soirée (un peu plus clairs) ; `notre` : notre pays (teinté). */
export function terres(g, monde, c, L, H, { allumes = new Set(), notre = '', fond = '#0b0a09' } = {}) {
  g.save()
  g.fillStyle = fond
  g.fillRect(0, 0, L, H)
  const k = Math.cos(c.lat0 * Math.PI / 180)
  const demi = c.W / 2 / k, haut = c.W * (H / L) / 2
  const vue = [c.u0 / k - demi * 1.1, c.v0 - haut * 1.2, c.u0 / k + demi * 1.1, c.v0 + haut * 1.2]
  g.lineJoin = 'round'
  for (const [code, p] of Object.entries(monde.pays)) {
    if (!p.p.length) continue
    const b = boite(p)
    if (b[2] < vue[0] || b[0] > vue[2] || b[3] < vue[1] || b[1] > vue[3]) continue
    g.beginPath()
    for (const anneau of p.p) {
      for (let i = 0; i < anneau.length; i++) {
        const [x, y] = projeter(c, anneau[i][0], anneau[i][1], L, H)
        if (i) g.lineTo(x, y)
        else g.moveTo(x, y)
      }
      g.closePath()
    }
    g.fillStyle = code === notre ? '#3b1f2e' : allumes.has(code) ? '#2a2521' : '#17140f'
    g.fill()
    g.strokeStyle = code === notre ? 'rgba(229, 85, 159, 0.55)' : 'rgba(242, 236, 226, 0.09)'
    g.lineWidth = code === notre ? 1.6 : 0.8
    g.stroke()
  }
  g.restore()
}

/** Un faisceau de a vers b (écran) : de tete−traine à tete (0 → 1), une bande par couleur du drapeau. */
export function faisceau(g, a, b, couleurs, tete, { traine = 0.42, largeur = 3.2, alpha = 1, halo = 16 } = {}) {
  const debut = Math.max(0, tete - traine), fin = Math.min(1, tete)
  if (fin <= debut) return
  const pas = 28
  const pts = []
  for (let i = 0; i <= pas; i++) pts.push(surArc(a, b, debut + (fin - debut) * (i / pas)))
  const decalages = bandes(couleurs.length, largeur)
  g.save()
  g.globalCompositeOperation = 'lighter'
  g.lineCap = 'round'
  g.lineJoin = 'round'
  for (let k = 0; k < couleurs.length; k++) {
    const d = decalages[k]
    g.beginPath()
    for (let i = 0; i < pts.length; i++) {
      const p = pts[i], q = pts[Math.min(i + 1, pts.length - 1)], o = pts[Math.max(i - 1, 0)]
      const dx = q[0] - o[0], dy = q[1] - o[1], n = Math.hypot(dx, dy) || 1
      const x = p[0] - (dy / n) * d, y = p[1] + (dx / n) * d
      if (i) g.lineTo(x, y)
      else g.moveTo(x, y)
    }
    const couleur = rvb(couleurs[k])
    const degrade = g.createLinearGradient(pts[0][0], pts[0][1], pts.at(-1)[0], pts.at(-1)[1])
    degrade.addColorStop(0, 'rgba(0,0,0,0)')
    degrade.addColorStop(1, couleur)
    g.strokeStyle = degrade
    g.globalAlpha = alpha
    g.shadowColor = couleur
    g.shadowBlur = halo
    g.lineWidth = largeur
    g.stroke()
  }
  if (tete < 1) {                                   // la tête : un point de lumière blanche
    const [x, y] = pts.at(-1)
    const r = largeur * (couleurs.length + 1.5)
    const lueur = g.createRadialGradient(x, y, 0, x, y, r)
    lueur.addColorStop(0, `rgba(255, 250, 240, ${0.95 * alpha})`)
    lueur.addColorStop(1, 'rgba(255, 250, 240, 0)')
    g.fillStyle = lueur
    g.shadowBlur = 0
    g.beginPath()
    g.arc(x, y, r, 0, Math.PI * 2)
    g.fill()
  }
  g.restore()
}

/** Une onde lumineuse autour d'un point (arrivée des faisceaux, chez Julien). t : 0 → 1. */
export function onde(g, [x, y], t, { couleur = '229, 85, 159', rayon = 90 } = {}) {
  if (t <= 0 || t >= 1) return
  g.save()
  g.globalCompositeOperation = 'lighter'
  for (const decale of [0, 0.25]) {
    const u = Math.min(1, Math.max(0, (t - decale) / (1 - decale)))
    if (u <= 0 || u >= 1) continue
    g.strokeStyle = `rgba(${couleur}, ${(1 - u) * 0.9})`
    g.lineWidth = 3 + 6 * (1 - u)
    g.beginPath()
    g.arc(x, y, 8 + rayon * u, 0, Math.PI * 2)
    g.stroke()
  }
  const lueur = g.createRadialGradient(x, y, 0, x, y, 26)
  lueur.addColorStop(0, `rgba(255, 240, 248, ${0.9 * (1 - t * 0.5)})`)
  lueur.addColorStop(1, `rgba(${couleur}, 0)`)
  g.fillStyle = lueur
  g.beginPath()
  g.arc(x, y, 26, 0, Math.PI * 2)
  g.fill()
  g.restore()
}

/** Un trait de lumière droit (traces de la convergence). */
export function trace(g, a, b, t, { couleur = '229, 85, 159', alpha = 0.8 } = {}) {
  if (t <= 0) return
  const fin = [a[0] + (b[0] - a[0]) * Math.min(1, t), a[1] + (b[1] - a[1]) * Math.min(1, t)]
  g.save()
  g.globalCompositeOperation = 'lighter'
  g.strokeStyle = `rgba(${couleur}, ${alpha})`
  g.shadowColor = `rgb(${couleur})`
  g.shadowBlur = 12
  g.lineWidth = 2.5
  g.lineCap = 'round'
  g.beginPath()
  g.moveTo(a[0], a[1])
  g.lineTo(fin[0], fin[1])
  g.stroke()
  g.restore()
}

/** 1.24 : le point lumineux d'une adresse sur la vue de la France. `eclat` 0 → 1 (eclatPoint d'ouverture.js), `age`
 * (ms depuis l'allumage) pour l'anneau qui s'élargit une fois ; `k` : échelle (1 pour un écran de 1920 px). Même
 * dessin que `.point-adresse` de ZoomInvites (carte en ligne). */
export function pointAdresse(g, [x, y], eclat, age, { couleur = '229, 85, 159', k = 1 } = {}) {
  if (eclat <= 0) return
  g.save()
  g.globalCompositeOperation = 'lighter'
  const halo = g.createRadialGradient(x, y, 0, x, y, 22 * k)
  halo.addColorStop(0, `rgba(${couleur}, ${0.75 * eclat})`)
  halo.addColorStop(1, `rgba(${couleur}, 0)`)
  g.fillStyle = halo
  g.beginPath(); g.arc(x, y, 22 * k, 0, Math.PI * 2); g.fill()
  const u = Math.min(1, Math.max(0, age / 1100))
  if (u < 1) {
    g.strokeStyle = `rgba(${couleur}, ${(1 - u) * 0.85 * eclat})`
    g.lineWidth = 2.5 * k
    g.beginPath(); g.arc(x, y, (6 + 30 * u) * k, 0, Math.PI * 2); g.stroke()
  }
  g.fillStyle = `rgba(255, 240, 248, ${eclat})`
  g.beginPath(); g.arc(x, y, 5 * k, 0, Math.PI * 2); g.fill()
  g.restore()
}
