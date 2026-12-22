// 1.27 (choix du propriétaire du 18/12/2026) : la fin de l'ouverture « Terre la nuit ». Les drapeaux des pays et les visages
// des invités tourbillonnent et se mêlent en particules qui forment le 12 de Douze points (les traits du logo,
// Logo.svelte), qui s'allume en or sous son projecteur. Même dessin en direct (canvas posé sur la carte) et dans le film.

// les deux traits du « 12 » de Logo.svelte (viewBox 0 0 120 100)
const TRAITS = ['M28 34l15-11v60', 'M62 38c0-9.5 7-16 16-16s16 6.5 16 15.5c0 7.5-4.5 12.5-12.5 20L62 82h33']
const CENTRE = [61, 52]                        // le milieu des deux chiffres dans le viewBox

let cibles = null
/** Les points du 12 (unités du viewBox, centrés), pris une fois sur les traits du logo. */
export function ciblesDouze() {
  if (cibles) return cibles
  const c = document.createElement('canvas'); c.width = 240; c.height = 200
  const x = c.getContext('2d')
  x.scale(2, 2); x.strokeStyle = '#fff'; x.lineWidth = 7; x.lineCap = 'round'; x.lineJoin = 'round'
  for (const t of TRAITS) x.stroke(new Path2D(t))
  const d = x.getImageData(0, 0, 240, 200).data
  cibles = []
  for (let y = 0; y < 200; y += 3) for (let xx = 0; xx < 240; xx += 3) {
    if (d[(y * 240 + xx) * 4 + 3] > 120) cibles.push([xx / 2 - CENTRE[0], y / 2 - CENTRE[1]])
  }
  return cibles
}

const doux = (u) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u))
const borne = (x) => Math.max(0, Math.min(1, x))

/** Les particules : chacune part d'un drapeau ou d'un visage (`departs` : [{ x, y, couleur }]), tourbillonne autour
 * du centre et rejoint son point du 12 (taille : hauteur du 12 en pixels). u : 0 → 1. */
export function dessinerMelange(g, departs, u, cx, cy, taille) {
  if (!departs.length) return
  const pts = ciblesDouze(), e = taille / 75
  g.save()
  for (let i = 0; i < pts.length; i++) {
    const d = departs[i % departs.length]
    const k = doux(borne(u * 1.35 - (i % 23) / 60))
    const ang = (1 - k) * 2.6
    const rx = d.x - cx, ry = d.y - cy
    const sx = cx + rx * Math.cos(ang) - ry * Math.sin(ang), sy = cy + rx * Math.sin(ang) + ry * Math.cos(ang)
    const x = sx + (cx + pts[i][0] * e - sx) * k, y = sy + (cy + pts[i][1] * e - sy) * k
    g.globalAlpha = 0.92
    g.fillStyle = k > 0.85 ? '#f3c35a' : d.couleur
    g.beginPath(); g.arc(x, y, Math.max(1.2, 2.2 * e), 0, Math.PI * 2); g.fill()
  }
  g.restore()
}

/** Le 12 doré de Douze points, sous son projecteur (alpha 0 → 1). */
export function dessinerDouze(g, cx, cy, taille, alpha = 1) {
  if (alpha <= 0) return
  const e = taille / 75
  g.save()
  g.globalAlpha = alpha
  // le projecteur
  const f = g.createLinearGradient(0, cy - taille * 1.6, 0, cy + taille * 0.7)
  f.addColorStop(0, 'rgba(255, 236, 190, 0.5)'); f.addColorStop(1, 'rgba(255, 236, 190, 0.03)')
  g.fillStyle = f
  g.beginPath(); g.moveTo(cx - 8 * e, cy - taille * 1.6); g.lineTo(cx + 8 * e, cy - taille * 1.6)
  g.lineTo(cx + 60 * e, cy + taille * 0.62); g.lineTo(cx - 60 * e, cy + taille * 0.62); g.closePath(); g.fill()
  g.fillStyle = 'rgba(243, 195, 90, 0.22)'
  g.beginPath(); g.ellipse(cx, cy + 40 * e, 52 * e, 7 * e, 0, 0, Math.PI * 2); g.fill()
  // les traits du 12, en or
  g.translate(cx - CENTRE[0] * e, cy - CENTRE[1] * e)
  g.scale(e, e)
  const or = g.createLinearGradient(0, 20, 0, 84)
  or.addColorStop(0, '#fff4c8'); or.addColorStop(0.45, '#f3c35a'); or.addColorStop(1, '#a8701a')
  g.strokeStyle = or; g.lineWidth = 7; g.lineCap = 'round'; g.lineJoin = 'round'
  g.shadowColor = 'rgba(243, 195, 90, 0.85)'; g.shadowBlur = 18
  for (const t of TRAITS) g.stroke(new Path2D(t))
  g.restore()
}
