// 1.28 (demandes du propriétaire du 19/12/2026) : l'hymne d'ouverture, dessiné au temps voulu sur un canvas : utilisé en direct
// (CarteHymne) et par le tournage du film (image par image). Tout ne dépend que du temps : deux passages au même
// instant donnent la même image (confettis compris).
// 1.28.3 (film du propriétaire du 19/12/2026 : « le son est en avance sur l'image ») : le film était bien calé, mais les
// fondus (0,5 à 0,9 s) faisaient arriver l'image après le coup qu'on entend. Chaque changement est désormais complet sur
// le temps fort : entrées de 120 ms au plus, glissement du défilé fini sur la mesure, invités sur les temps.
//   - ouverture : « Ce soir » sur les cuivres, puis le nom de la soirée, le drapeau du pays hôte, le logo, puis
//     « En compétition ce soir » (1.29.1) jusqu'au drop ;
//   - défilé : un carton par mesure (drapeau, nom, artiste, rang), puis les Big 5 et le pays hôte ensemble sur un
//     seul écran (1.40) ;
//   - invités : le prénom entouré de ses photos « carte postale » (Immich, tag des réglages), puis la photo de
//     l'apéro « tous ensemble » avec tous les visages ;
//   - le 12 doré sur l'accord final, avec les confettis.
import { cartonA, MESURE, debutsInvites } from './hymne.js'
import { dessinerDouze } from './douze12.js'

// 1.28 : la police des textes (Arsenica déposée par l'hôte, sinon Gloock) et la couleur de Douze points pour les titres,
// remplacée par la crème quand le fond ne la laisse pas lire (contraste sous 3:1)
let FAMILLE = 'Gloock'
const ROSE = '#e5559f', CREME = '#f2ece2'
const lum = ([r, v, b]) => { const c = (x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4 }; return 0.2126 * c(r) + 0.7152 * c(v) + 0.0722 * c(b) }
export function couleurTitre(fond) {
  const a = lum([229, 85, 159]), b = lum(fond)
  return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05) >= 3 ? ROSE : CREME
}

const doux = (u) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u))
const lin = (t, a, b) => Math.max(0, Math.min(1, (t - a) / (b - a)))
const rvb = ([r, g, b]) => `rgb(${r}, ${g}, ${b})`

function hasard(graine) {
  let s = graine
  return () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646 }
}

/** Les images d'une image (HTMLImageElement ou canvas) dessinées pour couvrir un rectangle. */
function couvrir(g, img, x, y, w, h) {
  const iw = img.naturalWidth || img.width, ih = img.naturalHeight || img.height
  if (!iw || !ih) return
  const e = Math.max(w / iw, h / ih), sw = w / e, sh = h / e
  g.drawImage(img, (iw - sw) / 2, (ih - sh) / 2, sw, sh, x, y, w, h)
}

function contenir(g, img, cx, cy, w, h) {
  const iw = img.naturalWidth || img.width, ih = img.naturalHeight || img.height
  if (!iw || !ih) return
  const e = Math.min(w / iw, h / ih)
  g.drawImage(img, cx - (iw * e) / 2, cy - (ih * e) / 2, iw * e, ih * e)
}

/** 1.33.3 : une plaque arrondie sous un logo détouré qui se perd dans le fond (couleur calculée à l'import, côté serveur). */
function contenirSurPlaque(g, img, cx, cy, w, h, plaque, marge) {
  const iw = img.naturalWidth || img.width, ih = img.naturalHeight || img.height
  if (!iw || !ih) return
  if (plaque) {
    const e = Math.min(w / iw, h / ih), pw = iw * e + 2 * marge, ph = ih * e + 2 * marge
    g.save(); g.fillStyle = plaque; g.beginPath(); g.roundRect(cx - pw / 2, cy - ph / 2, pw, ph, marge * 1.2); g.fill(); g.restore()
  }
  contenir(g, img, cx, cy, w, h)
}

/** 1.33.3 : le titre du générique, une information par ligne (« Eurovision Song Contest », « Copenhagen 2014 », « Finale »),
 * chaque ligne réduite pour tenir dans `largeur` ; un titre écrit par l'hôte et long est coupé en lignes comme avant. */
function ligneesDuTitre(g, donnees, largeur, taille) {
  const voulues = (donnees.titre_lignes ?? []).filter(Boolean)
  const base = voulues.length ? voulues : [donnees.nom || '']
  const sortie = []
  for (const l of base) {
    if (voulues.length > 1) {
      g.save(); g.font = `400 ${Math.round(taille)}px "${FAMILLE}", Gloock, Georgia, serif`
      const w = g.measureText(l).width
      g.restore()
      sortie.push({ texte: l, taille: w > largeur ? taille * largeur / w : taille })
    } else for (const x of lignes(g, l, largeur, taille)) sortie.push({ texte: x, taille })
  }
  return sortie
}

function texte(g, mot, x, y, taille, { poids = 800, couleur = '#fff', align = 'center', alpha = 1, espace = 0, base = 'middle', police = '' } = {}) {
  g.save()
  g.globalAlpha *= alpha
  g.font = police ? `${poids} ${Math.round(taille)}px ${police}` : `${poids} ${Math.round(taille)}px "${FAMILLE}", Gloock, Georgia, serif`
  g.fillStyle = couleur
  g.textAlign = align
  g.textBaseline = base
  if (espace && 'letterSpacing' in g) g.letterSpacing = `${espace}px`
  g.fillText(mot, x, y)
  g.restore()
}

/** Un texte coupé en lignes pour tenir dans `largeur`. */
function lignes(g, mot, largeur, taille, poids = 800) {
  g.save()
  g.font = `${poids} ${Math.round(taille)}px "${FAMILLE}", Gloock, Georgia, serif`
  const mots = mot.split(/\s+/), sortie = []
  let ligne = ''
  for (const m of mots) {
    const essai = ligne ? `${ligne} ${m}` : m
    if (g.measureText(essai).width > largeur && ligne) { sortie.push(ligne); ligne = m } else ligne = essai
  }
  if (ligne) sortie.push(ligne)
  g.restore()
  return sortie
}

function rond(g, img, prenom, x, y, r, { jury = false, alpha = 1 } = {}) {
  g.save()
  g.globalAlpha *= alpha
  g.shadowColor = 'rgba(0, 0, 0, 0.5)'; g.shadowBlur = r * 0.4
  g.fillStyle = '#2a2026'
  g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill()
  g.shadowBlur = 0
  g.save(); g.beginPath(); g.arc(x, y, r * 0.94, 0, Math.PI * 2); g.clip()
  if (img) couvrir(g, img, x - r, y - r, 2 * r, 2 * r)
  else {
    const gr = g.createRadialGradient(x - r * 0.3, y - r * 0.4, r * 0.1, x, y, r)
    gr.addColorStop(0, '#f6a6cf'); gr.addColorStop(1, '#5a1840')
    g.fillStyle = gr; g.fillRect(x - r, y - r, 2 * r, 2 * r)
    texte(g, (prenom || '?').slice(0, 1).toUpperCase(), x, y + r * 0.04, r * 0.9)
  }
  g.restore()
  g.lineWidth = Math.max(2, r * 0.07); g.strokeStyle = jury ? '#e8c26a' : '#f2ece2'
  g.beginPath(); g.arc(x, y, r * 0.97, 0, Math.PI * 2); g.stroke()
  g.restore()
}

/** 1.31 (demande du propriétaire du 19/12/2026) : la carte du sachet de l'arrivée, comme Sachet.svelte : photo pleine carte
 * (prise à l'arrivée ou portrait d'Immich ; sinon l'initiale sur la teinte du prénom), cadre argent (public) ou or
 * (jury), prénom et pastille « Jury » / « Public » en bas. `h` : hauteur de la carte (format 50 × 71,1). */
const SANS = 'Inter, system-ui, sans-serif'                          // la police de la carte du sachet
export function carteSachet(g, img, prenom, jury, x, y, h, alpha = 1) {
  if (alpha <= 0) return
  const w = h * 0.703, r = h * 0.034, m = h * 0.0112, x0 = x - w / 2, y0 = y - h / 2
  const arrondi = (a, b, l, ht, ra) => { g.beginPath(); g.roundRect ? g.roundRect(a, b, l, ht, ra) : g.rect(a, b, l, ht) }
  g.save()
  g.globalAlpha *= alpha
  g.shadowColor = jury ? 'rgba(255, 200, 90, 0.45)' : 'rgba(200, 210, 230, 0.4)'; g.shadowBlur = h * 0.08
  const cadre = g.createLinearGradient(x0, y0, x0 + w, y0 + h)
  const teintes = jury ? ['#fff4bf', '#e9bb4c', '#a8721b', '#ffe28f', '#c58f2b', '#fff0b0'] : ['#ffffff', '#c9ced6', '#8c939e', '#eef1f5', '#a9b0ba', '#f7f8fa']
  teintes.forEach((c, i) => cadre.addColorStop(i / (teintes.length - 1), c))
  g.fillStyle = cadre; arrondi(x0, y0, w, h, r); g.fill()
  g.shadowBlur = 0
  g.save(); arrondi(x0 + m, y0 + m, w - 2 * m, h - 2 * m, r * 0.75); g.clip()
  if (img) couvrir(g, img, x0 + m, y0 + m, w - 2 * m, h - 2 * m)
  else {
    let t = 0; for (const c of prenom || '') t = (t * 31 + c.charCodeAt(0)) % 360
    const gr = g.createLinearGradient(x0, y0, x0 + w, y0 + h)
    gr.addColorStop(0, `hsl(${t}, 55%, 42%)`); gr.addColorStop(1, `hsl(${(t + 40) % 360}, 60%, 18%)`)
    g.fillStyle = gr; g.fillRect(x0, y0, w, h)
    texte(g, (prenom || '?').slice(0, 1).toUpperCase(), x, y - h * 0.06, h * 0.37, { poids: 200, couleur: 'rgba(255, 255, 255, 0.92)', police: SANS })
  }
  const ombre = g.createLinearGradient(0, y0 + h * 0.55, 0, y0 + h)
  ombre.addColorStop(0, 'rgba(0, 0, 0, 0)'); ombre.addColorStop(1, 'rgba(0, 0, 0, 0.7)')
  g.fillStyle = ombre; g.fillRect(x0, y0 + h * 0.55, w, h * 0.45)
  g.restore()
  texte(g, prenom || '', x, y0 + h * 0.8, h * 0.097, { poids: 900, couleur: '#ffffff', police: SANS })
  const pl = h * 0.2, ph = h * 0.048, py = y0 + h * 0.875
  const pastille = g.createLinearGradient(x - pl / 2, py, x + pl / 2, py + ph)
  pastille.addColorStop(0, jury ? '#ffe28f' : '#f3f5f8'); pastille.addColorStop(1, jury ? '#c58f2b' : '#a9b0ba')
  g.fillStyle = pastille; arrondi(x - pl / 2, py, pl, ph, ph / 2); g.fill()
  texte(g, jury ? 'Jury' : 'Public', x, py + ph / 2, h * 0.032, { poids: 900, couleur: jury ? '#2c1d04' : '#1b2028', police: SANS })
  g.restore()
}

/** La taille d'une photo entière (son propre format, portrait ou paysage) dans une boîte de bw × bh. */
export function tailleEntiere(img, bw, bh) {
  const iw = img?.naturalWidth || img?.width || 4, ih = img?.naturalHeight || img?.height || 3
  const e = Math.min(bw / iw, bh / ih)
  return [iw * e, ih * e]
}

/** Une photo façon carte postale : bord blanc, ombre, légère rotation. La photo est entière (1.28.3 : plus rognée). */
function postale(g, img, x, y, w, h, angle, alpha) {
  if (alpha <= 0) return
  g.save()
  g.globalAlpha *= alpha
  g.translate(x, y); g.rotate(angle)
  const b = Math.max(w, h) * 0.04
  g.shadowColor = 'rgba(0, 0, 0, 0.55)'; g.shadowBlur = w * 0.08; g.shadowOffsetY = w * 0.02
  g.fillStyle = '#f7f3ec'; g.fillRect(-w / 2 - b, -h / 2 - b, w + 2 * b, h + 2 * b + b * 1.6)
  g.shadowBlur = 0; g.shadowOffsetY = 0
  if (img) couvrir(g, img, -w / 2, -h / 2, w, h)
  else { g.fillStyle = '#c9bfb2'; g.fillRect(-w / 2, -h / 2, w, h) }
  g.restore()
}

/** 1.28.4 : un drapeau qui flotte au vent (bandes verticales décalées par une onde qui court, ombres des plis),
 * centré en (cx, cy), large de w. */
function drapeauFlottant(g, img, cx, cy, w, t, alpha, k) {
  if (!img || alpha <= 0) return
  const h = w * 0.75, x0 = cx - w / 2, y0 = cy - h / 2, n = 140
  const iw = img.width, ih = img.height
  g.save()
  g.globalAlpha = alpha
  // le mât
  g.fillStyle = '#d9d2c8'; g.fillRect(x0 - 10 * k, y0 - 30 * k, 8 * k, h * 1.55)
  g.fillStyle = '#f3c35a'; g.beginPath(); g.arc(x0 - 6 * k, y0 - 32 * k, 9 * k, 0, Math.PI * 2); g.fill()
  for (let i = 0; i < n; i++) {
    const u = i / n
    const onde = (v) => Math.sin(v * Math.PI * 3.2 - t / 260) * h * 0.06 * v
    const dy = onde(u), pente = onde(u + 1 / n) - dy
    g.drawImage(img, iw * u, 0, iw / n + 1, ih, x0 + w * u, y0 + dy, w / n + 1, h)
    // ombre ou lumière selon la pente du pli
    g.fillStyle = pente > 0 ? `rgba(0, 0, 0, ${Math.min(0.35, pente / (h * 0.02) * 0.18)})` : `rgba(255, 255, 255, ${Math.min(0.18, -pente / (h * 0.02) * 0.1)})`
    g.fillRect(x0 + w * u, y0 + dy, w / n + 1, h)
  }
  g.restore()
}

export function creerSceneHymne({ donnees, d, drapeaux = new Map(), images = {}, famille = 'Gloock' }) {
  FAMILLE = famille
  const { logo = null, apero = null, portraits = new Map(), cartes = new Map() } = images
  const invites = donnees.invites ?? []
  const n = d.cartons.length
  const rangDe = new Map()
  let r = 0
  for (const c of d.cartons) for (const p of c.pays) rangDe.set(p.code, ++r)
  const total = r
  // 1.28.4 : le pays hôte (statut « hote ») pour le drapeau qui flotte de l'ouverture ; aucun : le nom reste
  const hote = (donnees.pays ?? []).find((p) => p.statut === 'hote' && drapeaux.get(p.code)) ?? null

  // les confettis du 12 : positions tirées une fois, puis calculées d'après le temps
  const h = hasard(12)
  const confettis = Array.from({ length: 260 }, (_, i) => ({ dx: (h() - 0.5) * 0.3, vx: (h() - 0.5) * 0.9, vy: -0.55 - h() * 0.75,
    rot: h() * 6, vr: (h() - 0.5) * 8, s: 0.004 + h() * 0.005, c: ['#f3c35a', '#e5559f', '#ffffff', '#5bb6ff', '#7a3cff'][i % 5] }))

  function fond(g, L, H, haut, bas) {
    const gr = g.createRadialGradient(L / 2, H * 0.45, 0, L / 2, H / 2, L * 0.75)
    gr.addColorStop(0, haut); gr.addColorStop(1, bas)
    g.fillStyle = gr; g.fillRect(0, 0, L, H)
  }

  function flash(g, L, H, t, a, duree = 380, force = 0.85) {
    const age = t - a
    if (age < 0 || age > duree) return
    g.fillStyle = `rgba(255, 255, 255, ${force * (1 - age / duree) ** 2})`
    g.fillRect(0, 0, L, H)
  }

  // ---------------------------------------------------------------- 1. ouverture
  function ouverture(g, t, L, H, k) {
    fond(g, L, H, '#2a1260', '#06040c')
    // 1.28.4 (demande du propriétaire du 19/12/2026) : « Ce soir » sur les premiers cuivres, le nom de la soirée vers 3,6 s,
    // le drapeau du pays hôte qui flotte vers 7 s, le logo vers 10,5 s, les pays au drop (17,7 s)
    if (t < d.titre) {
      // « Ce soir », qui frappe avec les cuivres
      const dernier = d.coups.filter((c) => c <= t).pop() ?? -1e9
      const pulse = 1 + 0.12 * Math.exp(-(t - dernier) / 120)
      texte(g, 'CE SOIR', L / 2, H / 2, 190 * k * pulse, { poids: 400, couleur: couleurTitre([42, 18, 96]), espace: 18 * k * lin(t, 0, d.titre), alpha: lin(t, d.coups[0] - 60, d.coups[0] + 40) })
      // 1.33.3 : plus d'éclair blanc sur les cuivres (le fond passait au gris clair délavé) : le titre bat seul
    } else if (t < d.impact || (t < d.montee && !hote)) {
      // le nom de la soirée
      const u = lin(t, d.titre - 40, d.titre + 80)
      const taille = 92 * k
      const ls = ligneesDuTitre(g, donnees, L * 0.8, taille)
      ls.forEach((l, i) => texte(g, l.texte, L / 2, H / 2 + (i - (ls.length - 1) / 2) * taille * 1.12 + (1 - doux(u)) * 30 * k, l.taille,
        { poids: 400, alpha: u, couleur: i === ls.length - 1 && ls.length > 1 ? CREME : couleurTitre([42, 18, 96]) }))
    } else if (t < d.montee) {
      // le drapeau du pays hôte qui flotte
      const a = lin(t, d.impact - 40, d.impact + 80)
      drapeauFlottant(g, drapeaux.get(hote.code), L / 2, H * 0.45, L * 0.42, t, a, k)
      texte(g, hote.nom || hote.code, L / 2, H * 0.84, 64 * k, { poids: 400, alpha: a, couleur: CREME })
      flash(g, L, H, t, d.impact, 420)
    } else {
      // le logo de la soirée pendant la montée (les rayons qui se resserrent jusqu'au drop), puis « En compétition ce soir »
      // (repère calé par le propriétaire) (1.29.1, demande du propriétaire du 19/12/2026 : texte seul, avant les pays)
      const u = lin(t, d.montee, d.drop)
      g.save(); g.translate(L / 2, H / 2); g.globalAlpha = 0.2 + 0.6 * u
      for (let i = 0; i < 24; i++) {
        g.rotate(Math.PI / 12 + u * 0.03)
        g.fillStyle = i % 2 ? 'rgba(122, 60, 255, 0.8)' : 'rgba(229, 85, 159, 0.8)'
        g.fillRect(L * 0.08 * (1 - u), -2 * k, L * (1.1 - u * 0.6), 4 * k)
      }
      g.restore()
      if (t < d.competition) {
        const e = 0.75 + 0.3 * doux(lin(t, d.montee, d.competition))
        const a = lin(t, d.montee - 40, d.montee + 80) * (1 - lin(t, d.competition - 120, d.competition))
        if (logo) {
          g.save(); g.globalAlpha = a
          g.shadowColor = 'rgba(255, 255, 255, 0.35)'; g.shadowBlur = 40 * k * u
          contenirSurPlaque(g, logo, L / 2, H / 2, L * 0.42 * e, H * 0.6 * e, donnees.logo_plaque || '', 24 * k * e)
          g.restore()
        } else dessinerDouze(g, L / 2, H * 0.47, 230 * k * e, a)
        flash(g, L, H, t, d.montee, 300, 0.5)
      } else {
        // le titre bat sur les temps de la montée (une mesure = quatre temps)
        const temps = MESURE / 4
        const dernier = d.competition + Math.floor((t - d.competition) / temps) * temps
        const pulse = 1 + 0.06 * Math.exp(-(t - dernier) / 110)
        const a = lin(t, d.competition - 40, d.competition + 80)
        const monte = (1 - doux(a)) * 24 * k
        const couleur = couleurTitre([42, 18, 96])
        texte(g, 'EN COMPÉTITION', L / 2, H * 0.44 + monte, 130 * k * pulse, { poids: 400, couleur, espace: 8 * k, alpha: a })
        texte(g, 'CE SOIR', L / 2, H * 0.6 + monte, 96 * k * pulse, { poids: 400, couleur: CREME, espace: 14 * k, alpha: a })
        flash(g, L, H, t, d.competition, 320, 0.55)
      }
    }
  }

  // ---------------------------------------------------------------- 2. défilé
  function carton(g, c, L, H, k, t) {
    const premier = c.pays[0]
    const cols = (premier.couleurs ?? []).map(rvb)
    // le fond prend la couleur la plus franche du drapeau (pas le blanc), assombrie : le texte blanc reste lisible
    const franche = (premier.couleurs ?? []).filter(([r, v, b]) => Math.min(r, v, b) < 200).sort((a, b) => (Math.max(...b) - Math.min(...b)) - (Math.max(...a) - Math.min(...a)))[0]
    const sombre = franche ? franche.map((x) => Math.round(x * 0.55)) : [58, 15, 42]
    fond(g, L, H, `rgba(${sombre.join(', ')}, 0.9)`, '#07050b')
    const titre = couleurTitre(sombre)
    if (!c.groupe) {
      const img = drapeaux.get(premier.code)
      const w = L * 0.36, hh = w * 0.75, x = L / 2 - w / 2, y = H * 0.12
      g.save()
      g.shadowColor = 'rgba(0, 0, 0, 0.6)'; g.shadowBlur = 50 * k; g.shadowOffsetY = 18 * k
      if (img) g.drawImage(img, x, y, w, hh); else { g.fillStyle = cols[0] || '#e5559f'; g.fillRect(x, y, w, hh) }
      g.restore()
      texte(g, premier.nom || premier.code, L / 2, H * 0.74, 110 * k, { poids: 400, couleur: titre })
      // 1.28.3 : l'artiste et le titre de la chanson
      if (premier.artiste) texte(g, premier.artiste, L / 2, H * 0.83, 44 * k, { poids: 400, couleur: '#f2ece2' })
      if (premier.titre) texte(g, `« ${premier.titre} »`, L / 2, H * 0.9, 36 * k, { poids: 400, couleur: '#ddd3e6' })
      g.save(); g.font = `800 ${Math.round(220 * k)}px Inter, system-ui, sans-serif`; g.lineWidth = 2.5 * k
      g.strokeStyle = 'rgba(255, 255, 255, 0.22)'; g.textBaseline = 'alphabetic'; g.strokeText(premier.code, 50 * k, H - 50 * k); g.restore()
      texte(g, `${rangDe.get(premier.code)} / ${total}`, L - 50 * k, 60 * k, 30 * k, { poids: 600, couleur: '#f6a6cf', align: 'right' })
    } else {
      // 1.40 : tous les qualifiés d'office sur un seul écran : une rangée jusqu'à trois, deux au-delà ; les drapeaux se
      // posent l'un après l'autre sur les temps (les demi-temps si l'écran est court), tous là à la moitié de l'écran
      const nb = c.pays.length, rangees = nb <= 3 ? 1 : 2, parRangee = Math.ceil(nb / rangees)
      const temps = MESURE / 4, pas = (nb - 1) * temps <= (c.mesures * MESURE) / 2 ? temps : temps / 2
      const w = L * (rangees === 1 ? (nb === 2 ? 0.3 : 0.24) : Math.min(0.165, 0.7 / parRangee)), hh = w * 0.75
      const cellule = L * (rangees === 1 ? (nb === 2 ? 0.36 : 0.3) : Math.min(0.31, 0.94 / parRangee))
      const e = rangees === 1 ? 1 : 0.72                              // les textes suivent la taille des drapeaux
      const hote = c.pays.some((p) => p.statut === 'hote'), big = c.pays.some((p) => p.statut === 'big5')
      texte(g, big && hote ? 'Big 5 et pays hôte' : hote ? 'Pays hôte' : 'Big 5', L / 2, H * (rangees === 1 ? 0.13 : 0.065), 56 * k * (rangees === 1 ? 1 : 0.9), { poids: 400, couleur: titre })
      const ajuste = (mot, x, y, taille, options) => {
        g.save(); g.font = `400 ${Math.round(taille)}px "${FAMILLE}", Gloock, Georgia, serif`
        const l = g.measureText(mot).width
        g.restore()
        texte(g, mot, x, y, l > cellule * 0.94 ? (taille * cellule * 0.94) / l : taille, { poids: 400, ...options })
      }
      c.pays.forEach((p, j) => {
        const rang = Math.floor(j / parRangee), dansRang = Math.min(parRangee, nb - rang * parRangee)
        const cx = L / 2 + ((j % parRangee) - (dansRang - 1) / 2) * cellule
        const x = cx - w / 2, y = rangees === 1 ? H * 0.24 : H * (0.135 + rang * 0.435), img = drapeaux.get(p.code)
        const a = j === 0 ? 1 : lin(t, j * pas - 40, j * pas + 80)
        if (a <= 0) return
        g.save(); g.globalAlpha = a
        g.shadowColor = 'rgba(0, 0, 0, 0.6)'; g.shadowBlur = 40 * k * e; g.shadowOffsetY = 14 * k * e
        if (img) g.drawImage(img, x, y + (1 - a) * 30 * k, w, hh); else { g.fillStyle = '#e5559f'; g.fillRect(x, y, w, hh) }
        // un filet clair : une bande noire (Allemagne) ne se perd pas dans le fond
        g.shadowColor = 'transparent'; g.strokeStyle = 'rgba(255, 255, 255, 0.22)'; g.lineWidth = 2 * k; g.strokeRect(x, y + (1 - a) * 30 * k, w, hh)
        g.restore()
        const bas = y + hh
        ajuste(p.statut === 'hote' ? `${p.nom || p.code} · hôte` : p.nom || p.code, cx, bas + 66 * k * e, 60 * k * e, { alpha: a, couleur: p.statut === 'hote' ? '#f3c35a' : titre })
        if (p.artiste) ajuste(p.artiste, cx, bas + 126 * k * e, 34 * k * e, { couleur: '#f2ece2', alpha: a })
        if (p.titre) ajuste(`« ${p.titre} »`, cx, bas + 174 * k * e, 28 * k * e, { couleur: '#ddd3e6', alpha: a })
      })
      const rangs = c.pays.map((p) => rangDe.get(p.code))
      texte(g, `${Math.min(...rangs)}–${Math.max(...rangs)} / ${total}`, L - 50 * k, 60 * k, 30 * k, { poids: 600, couleur: '#f6a6cf', align: 'right' })
    }
  }

  function defile(g, t, L, H, k) {
    // le carton suivant glisse pendant les 160 ms qui précèdent sa mesure : il est en place sur le temps fort
    const AVANCE = 160
    const j = cartonA(d, t + AVANCE)
    const i = j < 0 ? d.cartons.length - 1 : j
    const debut = d.cartonsA[i] - AVANCE, u = i === 0 ? 1 : lin(t, debut, debut + AVANCE)
    if (i > 0 && u < 1) carton(g, d.cartons[i - 1], L, H, k, t - d.cartonsA[i - 1])
    g.save()
    g.beginPath(); g.rect(L * (1 - doux(u)), 0, L, H); g.clip()
    carton(g, d.cartons[i], L, H, k, t - d.cartonsA[i])
    g.restore()
    // la pulsation sur chaque temps
    const temps = MESURE / 4, phase = ((t - d.drop) % temps) / temps
    g.fillStyle = `rgba(229, 85, 159, ${0.12 * Math.exp(-phase * 6)})`; g.fillRect(0, 0, L, H)
    flash(g, L, H, t, d.drop, 420)
  }

  // ---------------------------------------------------------------- 3. invités
  // 1.28.3 (capture du propriétaire du 19/12/2026 : photos rognées, une à moitié hors de l'écran) : quatre places, deux de
  // chaque côté du prénom ; chaque photo garde son format et tient entière dans sa boîte, bord compris, dans l'écran
  const PLACES = [[0.18, 0.28, -0.07], [0.82, 0.27, 0.06], [0.19, 0.74, 0.05], [0.81, 0.73, -0.06]]   // centres (fraction de L, H), angle
  function invitesScene(g, t, L, H, k) {
    fond(g, L, H, '#123a3c', '#05080a')
    const v = d.invites
    if (t < v.cartes) {
      const a = lin(t, v.titre - 40, v.titre + 120)
      texte(g, 'Les invités', L / 2, H * 0.46, 150 * k, { poids: 400, alpha: a, couleur: couleurTitre([18, 58, 60]) })
      texte(g, `${invites.length} à la maison ce soir`, L / 2, H * 0.6, 42 * k, { poids: 400, alpha: a, couleur: '#cfe6e4' })
      return
    }
    if (t < v.finCartes) {
      const debuts = debutsInvites(d, invites.length)
      let i = 0
      while (i + 1 < debuts.length && t >= debuts[i + 1]) i++
      const parInvite = (debuts[i + 1] ?? v.finCartes) - debuts[i]
      const age = t - debuts[i]
      const temps = (v.finCartes - v.cartes) / 48
      const inv = invites[i]
      if (!inv) return
      const sortie = 1 - lin(age, parInvite - 80, parInvite)
      const photos = cartes.get(String(inv.id)) ?? []
      photos.slice(0, PLACES.length).forEach((img, j) => {
        const [px, py, ang] = PLACES[j]
        const a = lin(age, (j + 1) * temps * 0.5 - 60, (j + 1) * temps * 0.5 + 60) * sortie   // une photo par demi-temps
        const deriver = age / parInvite
        const [w, h] = tailleEntiere(img, L * 0.27, H * 0.36)          // boîte d'une colonne : 520 × 390 en 1920 × 1080
        const versBord = px < 0.5 ? -1 : 1
        postale(g, img, px * L + versBord * (1 - doux(a)) * L * 0.08, py * H + deriver * 6 * k, w, h,
          ang + (1 - a) * ang * 2, a)
      })
      // 1.31 : au centre, la carte du sachet de son arrivée (photo, prénom, Jury ou Public)
      const a = lin(age, -40, 80) * sortie
      carteSachet(g, portraits.get(inv.id), inv.prenom, inv.jury, L / 2, H * 0.5, H * 0.7 * (0.94 + 0.06 * doux(a)), a)
      return
    }
    if (t < v.ensemble) { texte(g, 'Tous ensemble…', L / 2, H / 2, 110 * k, { poids: 400, couleur: couleurTitre([18, 58, 60]), alpha: lin(t, v.finCartes - 40, v.finCartes + 120) }); return }
  }

  function ensemble(g, t, L, H, k) {
    fond(g, L, H, '#3a2a10', '#07050b')
    const v = d.invites, a = lin(t, v.ensemble - 40, v.ensemble + 120)
    if (apero) {
      const z = 1 + 0.05 * lin(t, v.ensemble, v.fin)
      const w = L * 0.46 * z, hh = w * 0.66
      postale(g, apero, L / 2, H * 0.4, w, hh, -0.02, a)
    } else texte(g, 'Tous ensemble', L / 2, H * 0.36, 130 * k, { poids: 400, alpha: a, couleur: couleurTitre([58, 42, 16]) })
    const nb = invites.length, r = Math.min(62 * k, (L * 0.86) / Math.max(1, nb) / 2.4)
    invites.forEach((inv, i) => {
      const temps = (v.finCartes - v.cartes) / 48
      const ai = lin(t, v.ensemble + (i + 1) * temps * 0.5 - 60, v.ensemble + (i + 1) * temps * 0.5 + 60)   // un visage par demi-temps
      const x = L / 2 + (i - (nb - 1) / 2) * r * 2.4, y = H * 0.82
      rond(g, portraits.get(inv.id), inv.prenom, x, y, r, { jury: inv.jury, alpha: ai })
      texte(g, inv.prenom, x, y + r * 1.45, Math.max(14, r * 0.4), { poids: 600, alpha: ai })
    })
  }

  // 1.31 (demande du propriétaire du 19/12/2026) : pendant le 12, les bords de l'écran scintillent des couleurs des drapeaux
  // de la soirée (la Hue Sync Box les reprend autour de la télé). Chaque case change de couleur à chaque temps.
  const PALETTE = (() => {
    const vues = new Set(), sortie = []
    for (const c of d.cartons) for (const p of c.pays) for (const col of p.couleurs ?? []) {
      const [r, v, b] = col
      if (Math.max(r, v, b) < 40) continue                     // le noir ne se voit pas sur les lumières
      const cle = col.join(',')
      if (!vues.has(cle)) { vues.add(cle); sortie.push(cle) }
    }
    return sortie.length ? sortie : ['229,85,159', '233,185,73', '122,60,255']
  })()
  const CASES = Array.from({ length: 40 }, (_, i) => ({ phase: (i * 0.618) % 1, decal: (i * 7) % PALETTE.length }))
  function bordsScintillants(g, t, L, H, fin) {
    const e = Math.min(L, H) * 0.09, tps = MESURE / 4
    const n = Math.floor((t - d.accord) / tps), dans = ((t - d.accord) % tps) / tps
    const tour = 2 * (L + H), pas = tour / CASES.length
    g.save()
    g.globalAlpha = fin * lin(t, d.accord, d.accord + 200)
    CASES.forEach((c, i) => {
      const couleur = PALETTE[(c.decal + n + i) % PALETTE.length]
      const eclat = 0.45 + 0.55 * Math.abs(Math.sin(Math.PI * (dans + c.phase))) * (0.6 + 0.4 * Math.exp(-dans * 4))
      let pos = i * pas, x, y, w, h, gx, gy
      if (pos < L) { x = pos; y = 0; w = pas; h = e; gx = 0; gy = 1 }
      else if ((pos -= L) < H) { x = L - e; y = pos; w = e; h = pas; gx = -1; gy = 0 }
      else if ((pos -= H) < L) { x = L - pos - pas; y = H - e; w = pas; h = e; gx = 0; gy = -1 }
      else { pos -= L; x = 0; y = H - pos - pas; w = e; h = pas; gx = 1; gy = 0 }
      const ax = gx > 0 ? x : gx < 0 ? x + w : x, ay = gy > 0 ? y : gy < 0 ? y + h : y
      const gr = g.createLinearGradient(ax, ay, ax + gx * e, ay + gy * e)
      gr.addColorStop(0, `rgba(${couleur}, ${eclat})`); gr.addColorStop(1, `rgba(${couleur}, 0)`)
      g.fillStyle = gr; g.fillRect(x, y, w + 1, h + 1)
    })
    g.restore()
  }

  // ---------------------------------------------------------------- 4. le 12
  function final(g, t, L, H, k) {
    g.fillStyle = '#000'; g.fillRect(0, 0, L, H)
    if (t < d.accord) return
    fond(g, L, H, '#2a1d06', '#050403')
    const fin = 1 - lin(t, d.fin - 700, d.fin)
    g.save(); g.globalAlpha = fin
    dessinerDouze(g, L / 2, H * 0.4, 260 * k * (1 + 0.15 * Math.exp(-(t - d.accord) / 220)), lin(t, d.accord - 30, d.accord + 40))
    // 1.29 (choix du propriétaire du 19/12/2026) : « 12 points, la soirée » et le nom de la soirée sous le 12
    const at = lin(t, d.accord + 380, d.accord + 470)          // sur le temps suivant l'accord
    texte(g, 'points, la soirée', L / 2, H * 0.66, 80 * k, { poids: 400, couleur: '#f3c35a', alpha: at })
    const ls = lignes(g, donnees.nom || '', L * 0.8, 48 * k, 400)
    ls.forEach((l, i) => texte(g, l, L / 2, H * 0.76 + i * 56 * k, 48 * k, { poids: 400, couleur: ROSE, alpha: lin(t, d.accord + 800, d.accord + 900) }))
    const s = (t - d.accord) / 1000
    for (const c of confettis) {
      const x = L * (0.5 + c.dx + c.vx * s), y = H * (0.5 + c.vy * s + 0.5 * s * s)
      if (y > H + 20) continue
      g.save(); g.translate(x, y); g.rotate(c.rot + c.vr * s)
      g.fillStyle = c.c; g.fillRect(-L * c.s / 2, -L * c.s / 4, L * c.s, L * c.s / 2); g.restore()
    }
    g.restore()
    flash(g, L, H, t, d.accord, 500, 0.9)
    bordsScintillants(g, t, L, H, fin)
    // 1.28.2 : le crédit que demande la licence d'Arsenica (police déposée)
    if (FAMILLE !== 'Gloock') texte(g, 'Police : Arsenica, par Zetafonts', L - 30 * k, H - 30 * k, 18 * k,
      { poids: 400, couleur: 'rgba(242, 236, 226, 0.6)', align: 'right', alpha: fin * lin(t, d.accord + 600, d.accord + 1200) })
  }

  return {
    duree: d.fin,
    nombre: n,
    /** Une image au temps t (ms, sur la musique adaptée) dans un canvas de L × H. */
    dessiner(g, t, L, H, rapport = 1) {
      g.setTransform(rapport, 0, 0, rapport, 0, 0)
      const k = L / 1920
      if (t < d.drop) ouverture(g, t, L, H, k)
      else if (t < d.finDefile) defile(g, t, L, H, k)
      else if (t < d.invites.ensemble) invitesScene(g, t, L, H, k)
      else if (t < d.noir) ensemble(g, t, L, H, k)
      else final(g, t, L, H, k)
    },
  }
}
