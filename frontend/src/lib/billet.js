// 1.34 : le billet nominatif d'une invitation, dessiné dans le navigateur sur un canvas (aucun outil de plus côté
// serveur) : une carte claire sur le fond de la couleur de l'appli, « INVITATION », le logo (avec sa plaque si l'import
// en a posé une), le titre sur trois lignes, JURY ou PUBLIC avec le prénom, la date (1.35 : et l'heure), et le code QR du lien des invités
// (fabriqué par le serveur, GET /api/soirees/<id>/qr.svg). Le billet ne contient que ce que la soirée montre déjà.
// Un titre ou un prénom qui ne tient pas est d'abord réduit, puis passe sur deux lignes, puis se termine par « … ».
import '@fontsource/gloock/400.css'

export const LARGEUR_BILLET = 1080
export const HAUTEUR_BILLET = 1500
const ROSE = '#e5559f'           // la couleur de l'appli (--app)
const ENCRE = '#151311'
const PAPIER = '#f2ece2'
const CONTRASTE = '#1f0a15'      // le texte posé sur ROSE (--app-contraste)
const GRIS = '#4a4239'           // ≥ 4,5:1 sur PAPIER

const JOURS = ['dimanche', 'lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi']
const MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']

/** « 2027-05-14 » -> « vendredi 14 mai 2027 » (« 1er » le premier du mois) : le même texte que le message (serveur). Illisible : ''. */
export function dateLongue(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || '')
  if (!m) return ''
  const d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]))
  if (d.getMonth() !== Number(m[2]) - 1 || d.getDate() !== Number(m[3])) return ''
  return `${JOURS[d.getDay()]} ${d.getDate()}${d.getDate() === 1 ? 'er' : ''} ${MOIS[d.getMonth()]} ${d.getFullYear()}`
}

/** « 20:30 » -> « 20 h 30 », « 20:00 » -> « 20 h » : la même règle que le message (serveur). Illisible : ''. */
export function heureEnClair(h) {
  const m = /^([01]\d|2[0-3]):([0-5]\d)$/.exec(h || '')
  if (!m) return ''
  return `${Number(m[1])} h${m[2] === '00' ? '' : ` ${m[2]}`}`
}

/** La ligne « quand » du billet : « vendredi 14 mai 2027 à 20 h 30 » ; sans heure, la date seule. */
export function quandBillet(date, heure) {
  const d = dateLongue(date)
  const h = heureEnClair(heure)
  if (!h) return d
  return d ? `${d} à ${h}` : `Rendez-vous à ${h}`
}

/** Charge une image de la même origine (le logo, le QR). Échec : null. L'adresse temporaire est libérée dès que l'image est décodée. */
export async function chargerImage(src) {
  let url = ''
  try {
    const img = new Image()
    url = URL.createObjectURL(await (await fetch(src, { credentials: 'same-origin' })).blob())
    img.src = url
    await img.decode()
    return img
  } catch { return null } finally { if (url) URL.revokeObjectURL(url) }
}

function rond(g, x, y, l, h, r) { g.beginPath(); g.roundRect(x, y, l, h, r) }

/** Les lignes d'un texte dans `largeur` : un seul corps (de `maxi` à `mini`) s'il tient sur une ligne ; sinon deux lignes au
 *  corps `mini`, la seconde terminée par « … » si elle déborde encore. Rend { lignes, corps }. */
function ajuster(g, texte, largeur, maxi, mini, police) {
  for (let c = maxi; c >= mini; c -= 2) {
    g.font = `${c}px ${police}`
    if (g.measureText(texte).width <= largeur) return { lignes: [texte], corps: c }
  }
  g.font = `${mini}px ${police}`
  const mots = texte.split(/\s+/)
  let premiere = ''
  let i = 0
  for (; i < mots.length; i++) {
    const essai = (premiere + ' ' + mots[i]).trim()
    if (g.measureText(essai).width > largeur && premiere) break
    premiere = essai
  }
  let seconde = mots.slice(i).join(' ')
  while (premiere && g.measureText(premiere).width > largeur) premiere = premiere.slice(0, -1)       // un seul mot géant
  if (g.measureText(seconde).width > largeur) {
    while (seconde && g.measureText(seconde + '…').width > largeur) seconde = seconde.slice(0, -1)
    seconde = seconde.trimEnd() + '…'
  }
  return { lignes: seconde ? [premiere, seconde] : [premiere], corps: mini }
}

/** Charge les polices employées avant le premier dessin (sinon la première image est dessinée dans une police de repli). */
async function chargerPolices(sans) {
  try {
    await Promise.all(['400 64px Gloock', `600 34px ${sans}`, `400 38px ${sans}`, `700 36px ${sans}`, `500 32px ${sans}`, `400 32px ${sans}`]
      .map((f) => document.fonts.load(f)))
    await document.fonts.ready
  } catch { /* police absente : police de repli */ }
}

/**
 * Dessine le billet dans `canvas` (le redimensionne à 1080 × 1500).
 * @param {HTMLCanvasElement} canvas
 * @param {{ titreLignes: string[], date: string, prenom: string, jury: boolean, logo: HTMLImageElement|null,
 *           plaque: string, qr: HTMLImageElement|null }} billet
 */
export async function dessinerBillet(canvas, billet) {
  canvas.width = LARGEUR_BILLET; canvas.height = HAUTEUR_BILLET
  const g = canvas.getContext('2d')
  const serif = 'Gloock, Georgia, serif'
  const sans = getComputedStyle(document.body).fontFamily || 'sans-serif'
  await chargerPolices(sans)
  const C = LARGEUR_BILLET / 2
  const X = 60, Y = 60, L = 960, H = 1380

  // 1. la mise en page, mesurée avant de dessiner (la perforation dépend de la hauteur du titre et du prénom)
  const titres = (billet.titreLignes || []).slice(0, 3).map((t, i) => ajuster(g, t, 800, i === 0 ? 70 : 62, 34, serif))
  const nbLignes = titres.reduce((n, t) => n + t.lignes.length, 0)
  const interligne = nbLignes > 3 ? 54 : 74
  const prenom = ajuster(g, billet.prenom, 800, 120, 48, serif)
  const hLogo = nbLignes > 3 ? Math.max(70, 140 - (nbLignes - 3) * 30) : 140
  let y = 190
  const logo = { y }
  if (billet.logo) {
    const l = Math.min(billet.logo.width * hLogo / billet.logo.height, 640)
    logo.l = l; logo.h = l * billet.logo.height / billet.logo.width
    y += logo.h + 40
  } else y += 150
  const baseTitre = []
  for (const t of titres) for (let k = 0; k < t.lignes.length; k++) { y += k ? interligne * 0.62 : interligne; baseTitre.push(y) }
  let yDate = 0
  if (billet.date) { y += 62; yDate = y }
  y += 78
  const yRole = y
  const yPrenom = y + 125 + (prenom.lignes.length - 1) * 0
  const dernier = yPrenom + (prenom.lignes.length - 1) * (prenom.corps + 6)
  const COUPE = Math.min(1050, Math.max(930, dernier + 80))
  const tailleQr = Math.min(340, 1330 - COUPE - 40)

  // 2. le dessin
  g.fillStyle = ROSE; g.fillRect(0, 0, LARGEUR_BILLET, HAUTEUR_BILLET)
  g.fillStyle = PAPIER; rond(g, X, Y, L, H, 44); g.fill()
  g.fillStyle = ROSE
  for (const x of [X, X + L]) { g.beginPath(); g.arc(x, COUPE, 34, 0, Math.PI * 2); g.fill() }
  g.strokeStyle = GRIS; g.lineWidth = 3; g.setLineDash([14, 12])
  g.beginPath(); g.moveTo(X + 60, COUPE); g.lineTo(X + L - 60, COUPE); g.stroke(); g.setLineDash([])

  g.textAlign = 'center'; g.textBaseline = 'alphabetic'
  g.fillStyle = GRIS; g.font = `600 34px ${sans}`
  g.letterSpacing = '12px'; g.fillText('INVITATION', C + 6, 150); g.letterSpacing = '0px'

  if (billet.logo) {
    if (billet.plaque) { g.fillStyle = billet.plaque; rond(g, C - logo.l / 2 - 16, logo.y - 16, logo.l + 32, logo.h + 32, 24); g.fill() }
    g.drawImage(billet.logo, C - logo.l / 2, logo.y, logo.l, logo.h)
  } else {
    // le « 12 » sous un projecteur (mêmes tracés que lib/Logo.svelte), à l'encre sur le papier
    g.save(); g.translate(C - 60 * 1.45, logo.y - 4); g.scale(1.45, 1.45)
    g.strokeStyle = ENCRE; g.lineWidth = 6; g.lineCap = 'round'; g.lineJoin = 'round'
    g.stroke(new Path2D('M28 34l15-11v60')); g.stroke(new Path2D('M62 38c0-9.5 7-16 16-16s16 6.5 16 15.5c0 7.5-4.5 12.5-12.5 20L62 82h33'))
    g.restore()
  }

  g.fillStyle = ENCRE
  let k = 0
  for (const t of titres) for (const ligne of t.lignes) { g.font = `${t.corps}px ${serif}`; g.fillText(ligne, C, baseTitre[k++]) }
  if (billet.date) { g.fillStyle = GRIS; g.font = `400 38px ${sans}`; g.fillText(billet.date, C, yDate) }

  const role = billet.jury ? 'JURY' : 'PUBLIC'
  g.font = `700 36px ${sans}`; g.letterSpacing = '8px'
  const lr = g.measureText(role).width + 90
  g.fillStyle = billet.jury ? ENCRE : ROSE; rond(g, C - lr / 2, yRole - 48, lr, 74, 37); g.fill()
  g.fillStyle = billet.jury ? PAPIER : CONTRASTE; g.fillText(role, C + 4, yRole)
  g.letterSpacing = '0px'
  g.fillStyle = ENCRE; g.font = `${prenom.corps}px ${serif}`
  prenom.lignes.forEach((l, i) => g.fillText(l, C, yPrenom + i * (prenom.corps + 6)))

  if (billet.qr) {
    g.drawImage(billet.qr, C - tailleQr / 2, COUPE + 40, tailleQr, tailleQr)
  } else {
    g.fillStyle = GRIS; g.font = `400 32px ${sans}`
    g.fillText("Le lien de la soirée n'est pas encore connu.", C, COUPE + 220)
  }
  g.fillStyle = GRIS; g.font = `500 32px ${sans}`
  g.fillText('Scanne pour ouvrir ta grille de notes', C, 1385)
  return canvas
}

/** Le PNG du canvas. `toBlob` peut rendre null (mémoire, canvas trop grand) : une erreur, jamais un fichier vide. */
export function enPng(canvas) {
  return new Promise((ok, ko) => canvas.toBlob((b) => (b ? ok(b) : ko(new Error("L'image n'a pas pu être fabriquée."))), 'image/png'))
}
