// 1.28 (demandes du propriétaire du 19/12/2026) : l'hymne d'ouverture, dessiné au temps voulu sur un canvas : utilisé en direct
// (CarteHymne) et par le tournage du film (image par image). Tout ne dépend que du temps : deux passages au même
// instant donnent la même image (cœurs compris).
// 1.48 (vidéo validée par le propriétaire le 25/12/2026) : un seul décor, la trame de cœurs (coeurs.js). Les moments et leurs
// repères n'ont pas bougé (hymne.js) :
//   - ouverture : « Ce soir » sur les cuivres, le nom de la soirée, le drapeau du pays hôte, le logo, « En compétition » ;
//   - défilé : un pays par mesure, son drapeau en cœurs sur tout l'écran ; puis les Big 5 et le pays hôte ensemble ;
//   - invités : le cœur de chacun (photo, prénom, rôle) et ses photos « carte postale » (Immich), puis la photo de l'apéro ;
//   - le 12 en cœurs d'or sur l'accord final.
// 1.28.3 : tout est en place sur le temps fort : les textes entrent en 120 ms au plus ; l'onde de cœurs part du même temps.
import { dessinerInvite } from './spectacles/invite.js'
import { MESURE, debutsInvites } from './hymne.js'
import { NOMS } from './pays.js'
import { allure, M, voituresDe } from './spectacles/donnees.js'
import { peindreDouze } from './douze.svelte.js'
import { C, contourDe, DEPART, E, enMonde, sous, suivre } from './habillage.js'
import { creerPeintre } from './decors.js'
import { adoucir, ATTENTE, champTrame, COEUR_SVG, contour, deux, DORE, DRAPEAU, enRvb, FETES, masque12, nouveauChamp, passer, PASSAGE_S, PLEIN, rCase, teintes, uCase, VAGUES, vCase } from './coeurs.js'

// la police des textes (Arsenica déposée par l'hôte, sinon Gloock)
let trace = null, FAMILLE = 'Gloock', CREME, ROSE, OR, DOUCE, POIDS
suivre(() => { ({ texte: CREME, accent: ROSE, or: OR, texte_doux: DOUCE } = E.textes); POIDS = E.textes.police.graisse; trace = null })
const SANS = '"Inter Variable", Inter, system-ui, sans-serif'
const doux = (u) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u))
const lin = (t, a, b) => Math.max(0, Math.min(1, (t - a) / (b - a)))
/** Le texte bat sur un coup : le dernier passé, qui retombe en 150 ms. */
const battement = (t, coups, force = 0.06) => { const c = coups.filter((x) => x <= t).pop(); return c === undefined ? 1 : 1 + force * Math.exp(-(t - c) / 150) }

/** Une image dessinée pour couvrir un rectangle. */
function couvrir(g, img, x, y, w, h) {
  const iw = img.naturalWidth || img.width, ih = img.naturalHeight || img.height
  if (!iw || !ih) return
  const e = Math.max(w / iw, h / ih), sw = w / e, sh = h / e
  g.drawImage(img, (iw - sw) / 2, (ih - sh) / 2, sw, sh, x, y, w, h)
}
/** Un logo entier dans une boîte, sur sa plaque (couleur calculée à l'import) quand il se perdrait dans le noir. */
function contenirSurPlaque(g, img, cx, cy, w, h, plaque, marge) {
  const [l, m] = tailleEntiere(img, w, h)
  if (plaque) {
    g.save(); g.fillStyle = plaque; g.beginPath(); g.roundRect(cx - l / 2 - marge, cy - m / 2 - marge, l + 2 * marge, m + 2 * marge, marge * 1.2); g.fill(); g.restore()
  }
  g.drawImage(img, cx - l / 2, cy - m / 2, l, m)
}
/** La taille d'une photo entière (son propre format, portrait ou paysage) dans une boîte de bw × bh. */
export function tailleEntiere(img, bw, bh) {
  const iw = img?.naturalWidth || img?.width || 4, ih = img?.naturalHeight || img?.height || 3
  const e = Math.min(bw / iw, bh / ih)
  return [iw * e, ih * e]
}
/** Une photo façon carte postale : bord blanc, légère rotation. La photo est entière (1.28.3 : plus rognée). */
function postale(g, img, x, y, w, h, angle, alpha) {
  if (alpha <= 0) return
  g.save()
  g.globalAlpha *= alpha
  g.translate(x, y); g.rotate(angle)
  const b = Math.max(w, h) * 0.03
  g.fillStyle = CREME; g.fillRect(-w / 2 - b, -h / 2 - b, w + 2 * b, h + 2 * b)
  couvrir(g, img, -w / 2, -h / 2, w, h)
  g.restore()
}
/** 1.48.2 : une photo de groupe, entière (jamais rognée), dans un cadre doré aux coins arrondis. */
function photoEncadree(g, img, x, y, l, m, alpha) {
  if (alpha <= 0) return
  const b = 9
  g.save()
  g.globalAlpha *= alpha
  g.fillStyle = OR; g.beginPath(); g.roundRect(x - l / 2 - b, y - m / 2 - b, l + 2 * b, m + 2 * b, 30); g.fill()
  g.beginPath(); g.roundRect(x - l / 2, y - m / 2, l, m, 22); g.clip()
  g.drawImage(img, x - l / 2, y - m / 2, l, m)
  g.restore()
}
/** Un cœur centré en (x, y), de `l` × `m` : le bord (crème, ou or pour le jury), puis la photo, ou l'initiale sur sa teinte. */
export function coeurPhoto(g, img, prenom, jury, x, y, l, m = l, alpha = 1, { famille = FAMILLE, cadre = ['#ffe9a8', OR, '#d99413'], contour = null } = {}) {
  if (alpha <= 0) return
  trace ??= new Path2D(COEUR_SVG)
  g.save()
  g.globalAlpha *= alpha
  g.translate(x - l / 2, y - m / 2); g.scale(l / 100, m / 100)
  const or = g.createLinearGradient(0, 0, 100, 100)
  cadre.forEach((c, i) => or.addColorStop([0, 0.45, 1][i], c))
  g.fillStyle = jury ? or : CREME; g.fill(trace)
  g.translate(2.2, 2.2); g.scale(0.956, 0.956); g.clip(trace)
  if (img) { g.scale(100 / l, 100 / m); couvrir(g, img, 0, 0, l, m) }
  else {
    const [a, b] = teintes(prenom), gr = g.createLinearGradient(0, 0, 60, 100)
    gr.addColorStop(0, a); gr.addColorStop(1, b)
    g.fillStyle = gr; g.fillRect(0, 0, 100, 100)
    g.font = `${POIDS} 42px "${famille}", Gloock, Georgia, serif`; g.fillStyle = CREME; g.textAlign = 'center'; g.textBaseline = 'middle'
    if (contour) { g.lineJoin = 'round'; g.lineWidth = 6.8; g.strokeStyle = contour; g.strokeText((prenom || '?').slice(0, 1).toUpperCase(), 50, 45) }
    g.fillText((prenom || '?').slice(0, 1).toUpperCase(), 50, 45)
  }
  g.restore()
}

const police = (taille, p = '') => (p ? `${enMonde() ? 600 : 400} ${Math.round(taille)}px ${p}` : `${POIDS} ${Math.round(taille)}px "${FAMILLE}", Gloock, Georgia, serif`)
function texte(g, mot, x, y, taille, { couleur = CREME, align = 'center', alpha = 1, fonte = '' } = {}) {
  if (alpha <= 0) return
  g.save()
  g.globalAlpha *= alpha
  g.font = police(taille, fonte)
  g.fillStyle = couleur; g.textAlign = align; g.textBaseline = 'middle'
  if (enMonde()) { g.lineJoin = 'round'; g.lineWidth = Math.max(6, taille * 0.15); g.strokeStyle = contourDe(E); g.strokeText(mot, x, y) }
  g.fillText(mot, x, y)
  g.restore()
}

/** 1.51 : la scène d'une soirée se crée et se dessine dans son habillage à elle, quel que soit celui de l'écran à ce moment. */
export function creerSceneHymne(o) {
  // la police déposée par l'hôte ne sert qu'à « Cœurs »
  const h = o.donnees.habillage ?? null, ici = (f) => sous(h, () => { FAMILLE = E === DEPART ? o.famille ?? 'Gloock' : E.textes.police.famille; return f() }), s = ici(() => creer(o))
  return { ...s, dessiner: (...a) => ici(() => s.dessiner(...a)) }
}
function creer({ donnees, d, drapeaux = new Map(), images = {}, spectacle = null }) {
  const { logo = null, apero = null, portraits = new Map(), cartes = new Map(), douze = null } = images
  // 1.62 : le « 12 » de la ville hôte : le logo entier dans l'ouverture, seul à la fin
  const ville = donnees.douze?.ville ?? '', LV = 620, HV = douze ? peindreDouze(null, null, '', 0, 0, LV) : 0
  const logoVille = (g, cx, cy, e) => { g.save(); g.translate(cx, cy); g.scale(e, e); peindreDouze(g, douze, ville, -LV / 2, -HV / 2, LV); g.restore() }
  // 1.67 : les cœurs suivent le contour du « 12 », et celui qui couve juste avant a exactement sa forme
  const grand12 = (g, e = 760) => g.drawImage(douze, 960 - e / 2, 440 - (e * 663) / 2200, e, (e * 663) / 1100)
  const tour12 = douze ? contour((g) => grand12(g)) : null, tourLogo = douze ? contour((g) => { logoVille(g, 960, 540, 1); g.fillRect(960 - LV / 2, 540 - HV / 2 + LV * 0.62, LV, HV - LV * 0.62) }) : null
  const invites = donnees.invites ?? [], temps = MESURE / 4
  const rangDe = new Map()
  for (const c of d.cartons) for (const p of c.pays) rangDe.set(p.code, rangDe.size + 1)
  const total = rangDe.size
  // 1.54.0 : en demi-finale, le pays hôte n'est pas dans la liste : le serveur le donne à part
  const hote = [...(donnees.pays ?? []).filter((p) => p.statut === 'hote'), donnees.hote].find((p) => p && drapeaux.get(p.code)) ?? null
  const mesureur = document.createElement('canvas').getContext('2d')
  // tout est mesuré en 1920 × 1080, puis mis à l'échelle
  const largeur = (mot, taille, fonte = '') => { mesureur.font = police(taille, fonte); return mesureur.measureText(mot).width }
  const tenir = (mot, taille, max, fonte = '') => { const l = largeur(mot, taille, fonte); return l > max ? (taille * max) / l : taille }
  /** La place d'un texte (parts de l'écran), pour que les cœurs s'écartent. */
  const boite = (l, h, x = 960, y = 540) => ({ x: (x - l / 2) / 1920, y: (y - h / 2) / 1080, l: l / 1920, h: h / 1080 })
  /** 1.58 : au plus près de ce qui est écrit. `liste` : [mot, taille, x, y, fonte, gauche] ; deux lignes qui se suivent ne laissent pas de jour. */
  function places(liste) {
    const l = liste.filter(([mot]) => mot).map(([mot, taille, x = 960, y = 540, fonte = '', gauche = false]) => { const w = largeur(mot, taille, fonte) * 1.04, h = taille * 0.92; return { g: gauche ? x : x - w / 2, l: w, h: y - h / 2, b: y + h / 2 } })
    const pont = l.slice(1).map((q, i) => { const p = l[i], g = Math.max(p.g, q.g), d = Math.min(p.g + p.l, q.g + q.l); return { g, l: d - g, h: p.b, b: q.h } }).filter((q) => q.l > 0 && q.b > q.h && q.b - q.h < 60)
    return [...l, ...pont].map((q) => ({ ...boite(q.l, q.b - q.h, q.g + q.l / 2, (q.h + q.b) / 2), droit: true, serre: true }))
  }
  const rond = (c, x, y) => ({ ...boite(c, c, x, y), rond: true, plein: true })
  // 1.67 (demande du propriétaire du 29/12/2026) : `plein` : une photo n'a pas de cadre noir autour d'elle, le décor des éditions va jusqu'à son bord
  const image = (l, h, x = 960, y = 540) => ({ ...boite(l, h, x, y), droit: true, serre: true })
  function lignes(mot, max, taille) {
    const sortie = ['']
    for (const m of (mot || '').split(/\s+/)) {
      const essai = `${sortie.at(-1)} ${m}`.trim()
      if (largeur(essai, taille) > max && sortie.at(-1)) sortie.push(m); else sortie[sortie.length - 1] = essai
    }
    return sortie.filter(Boolean)
  }
  const couleurs = new Map()
  function couleurDe(p) {
    if (couleurs.has(p.code)) return couleurs.get(p.code)
    const img = drapeaux.get(p.code)
    let f = ATTENTE
    if (img) {
      const c = Object.assign(document.createElement('canvas'), { width: 96, height: 54 }), x = c.getContext('2d')
      x.drawImage(img, 0, 0, 96, 54)
      f = Object.assign(DRAPEAU(x.getImageData(0, 0, 96, 54).data, 96, 54), { image: img })
    } else if (p.couleurs?.length) f = (i) => p.couleurs[Math.floor(uCase(i) * p.couleurs.length)]
    couleurs.set(p.code, f)
    return f
  }

  // ---------------------------------------------------------------- les moments, dans l'ordre : { a : début (ms), o(t) : le décor, dessus(g, t) }
  const moments = []
  const moment = (a, o, dessus = () => {}) => moments.push({ a, o: typeof o === 'function' ? o : () => o, dessus })
  const ondes = (t, liste) => liste.map((c) => (t - c) / 1000)
  const parTemps = (a, n) => Array.from({ length: n }, (_, i) => a + i * temps)

  // 1. l'ouverture
  moment(0, (t) => ({ trous: places([['Ce soir', 200]]), ondes: ondes(t, d.coups), taille: (i, h) => 0.1 + 0.55 * VAGUES(i, h) * lin(t, 0, 2000) }),
    (g, t) => texte(g, 'Ce soir', 960, 540, 200 * battement(t, d.coups), { alpha: lin(t, d.coups[0] - 60, d.coups[0] + 40) }))
  // 1.33.3 : une information par ligne (« Eurovision Song Contest », « Copenhagen 2014 », « Finale »), la ville et l'année en grand
  const voulues = (donnees.titre_lignes ?? []).filter(Boolean)
  const titres = (voulues.length > 1 ? voulues : lignes(donnees.nom || '', 1500, 150))
    .map((mot, i) => { const petit = voulues.length > 1 && i !== 1, taille = tenir(mot, petit ? 72 : voulues.length > 1 ? 180 : 150, 1560); return { mot, taille, petit, haut: taille * 1.16 } })
  const hautTitre = titres.reduce((n, l) => n + l.haut, 0)
  const lesTitres = () => { let y = 540 - hautTitre / 2; return places(titres.map((l) => { y += l.haut; return [l.mot, l.taille, 960, y - l.haut / 2] })) }
  moment(d.titre, (t) => ({ trous: lesTitres(), ondes: ondes(t, [d.titre, d.titre + 2 * temps]) }), (g, t) => {
    const a = lin(t, d.titre - 40, d.titre + 80), b = battement(t, [d.titre])
    let y = 540 - hautTitre / 2
    titres.forEach((l, i) => { texte(g, l.mot, 960, y + l.haut / 2, l.taille * (l.petit ? 1 : b), { alpha: a, couleur: l.petit && i === 0 ? ROSE : CREME }); y += l.haut })
  })
  if (hote) {
    const mot = hote.nom || NOMS[hote.code] || hote.code, taille = tenir(mot, 160, 1300)
    moment(d.impact, (t) => ({ couleur: couleurDe(hote), taille: PLEIN, trous: places([[mot, taille, 960, 510], ['le pays hôte', 42, 960, 630, SANS]]), ondes: ondes(t, [d.impact, d.impact + 4 * temps]) }), (g, t) => {
      const a = lin(t, d.impact - 40, d.impact + 80)
      texte(g, mot, 960, 510, taille * battement(t, [d.impact]), { alpha: a })
      texte(g, 'le pays hôte', 960, 630, 42, { alpha: a, fonte: SANS })
    })
  }
  const [ll, lh] = logo ? tailleEntiere(logo, 860, 560) : douze ? [LV, HV] : [500, 420]
  moment(d.montee, (t) => ({ couleur: FETES, taille: PLEIN, tour: logo ? null : tourLogo, trous: !logo && douze ? (enMonde() ? [image(LV, HV - LV * 0.62, 960, 540 + LV * 0.31)] : []) : [image(ll, lh)], ondes: ondes(t, [d.montee, d.montee + 4 * temps]) }), (g, t) => {
    g.save(); g.globalAlpha *= lin(t, d.montee - 40, d.montee + 80)
    const e = (0.94 + 0.06 * doux(lin(t, d.montee, d.competition))) * battement(t, [d.montee], 0.04)
    if (logo) contenirSurPlaque(g, logo, 960, 540, 860 * e, 560 * e, donnees.logo_plaque || '', 22)
    else if (douze) logoVille(g, 960, 540, e)
    else { g.strokeStyle = CREME; g.lineWidth = 6; g.lineCap = g.lineJoin = 'round'; g.translate(960, 540); g.scale(5 * e, 5 * e); g.translate(-61, -52); g.stroke(new Path2D('M28 34l15-11v60')); g.stroke(new Path2D('M62 38c0-9.5 7-16 16-16s16 6.5 16 15.5c0 7.5-4.5 12.5-12.5 20L62 82h33')) }
    g.restore()
  })
  // (le titre bat sur les temps de la montée : une mesure = quatre temps)
  const battus = parTemps(d.competition, Math.max(1, Math.round((d.drop - d.competition) / temps)))
  moment(d.competition, (t) => ({ trous: places([['En compétition', 160, 960, 500], [`${total} pays ce soir`, 56, 960, 632, SANS]]), ondes: ondes(t, battus.filter((_, i) => i % 2 === 0)) }), (g, t) => {
    const a = lin(t, d.competition - 40, d.competition + 80)
    texte(g, 'En compétition', 960, 500, 160 * battement(t, battus, 0.04), { alpha: a })
    texte(g, `${total} pays ce soir`, 960, 632, 56, { alpha: a, couleur: ROSE, fonte: SANS })
  })

  // 2. le défilé
  d.cartons.forEach((c, j) => {
    const a = d.cartonsA[j]
    if (!c.groupe) {
      const p = c.pays[0], nom = p.nom || p.code, taille = tenir(nom, 175, 1400)
      const sous = [p.artiste, p.titre ? `« ${p.titre} »` : ''].filter(Boolean)
      const y0 = 545 - 29 * sous.length, ici = () => places([[`${rangDe.get(p.code)} / ${total}`, 32, 960, y0 - 118, SANS], [nom, taille, 960, y0], ...sous.map((s, i) => [s, tenir(s, 42, 1300, SANS), 960, y0 + 122 + i * 56, SANS])])
      moment(a, (t) => ({ couleur: couleurDe(p), taille: PLEIN, trous: ici(), ondes: ondes(t, [a, a + 2 * temps]) }), (g, t) => {
        const u = lin(t, a - 40, a + 80), y = 545 - 29 * sous.length
        texte(g, `${rangDe.get(p.code)} / ${total}`, 960, y - 118, 32, { alpha: u, couleur: DOUCE, fonte: SANS })
        texte(g, nom, 960, y, taille * battement(t, [a], 0.08), { alpha: u })
        sous.forEach((s, i) => texte(g, s, 960, y + 122 + i * 56, tenir(s, 42, 1300, SANS), { alpha: u, couleur: i ? DOUCE : CREME, fonte: SANS }))
      })
      return
    }
    // 1.40 : tous les qualifiés d'office sur un seul écran : une rangée jusqu'à trois, deux au-delà ; ils se posent l'un après
    // l'autre sur les temps (les demi-temps si l'écran est court), tous là à la moitié de l'écran
    const nb = c.pays.length, rangees = nb <= 3 ? 1 : 2, parRangee = Math.ceil(nb / rangees)
    const pas = nb - 1 <= c.temps / 2 ? temps : temps / 2
    const cases = c.pays.map((p, k) => {
      const r = Math.floor(k / parRangee), dans = Math.min(parRangee, nb - r * parRangee), l = 1920 / dans, h = 1080 / rangees
      const nom = p.nom || p.code, taille = tenir(nom, rangees === 1 ? 96 : 76, l * 0.62), sous = [p.artiste, p.titre ? `« ${p.titre} »` : ''].filter(Boolean)
      return { p, r, dans, x: (k % parRangee + 0.5) * l, y: (r + 0.5) * h, l, a: a + k * pas, nom, taille, sous, e: rangees === 1 ? 1 : 0.86 }
    })
    const caseDe = (i) => { const r = Math.min(rangees - 1, Math.floor(vCase(i) * rangees)), dans = Math.min(parRangee, nb - r * parRangee); return r * parRangee + Math.min(dans - 1, Math.floor(uCase(i) * dans)) }
    const petits = c.pays.map((p) => petitDrapeau(p))
    // 1.48.2 (demande du propriétaire) : une allée de petits cœurs sépare les drapeaux ; sans elle, deux pays voisins de même couleur se confondent
    const allee = (i) => {
      const y = vCase(i) * rangees, r = Math.min(rangees - 1, Math.floor(y)), dans = Math.min(parRangee, nb - r * parRangee), x = uCase(i) * dans
      const bord = (z, n, px) => { const k = Math.round(z); return k > 0 && k < n && Math.abs(z - k) * (px / n) < 24 }
      return bord(x, dans, 1920) || bord(y, rangees, 1080)
    }
    moment(a, (t) => ({
      sujet: enMonde() ? { type: 'mosaique', cases: cases.map((q) => ({ image: drapeaux.get(q.p.code), x: (q.x - q.l / 2) / 1920, y: q.r / rangees, l: q.l / 1920, h: 1 / rangees, age: (t - q.a) / 1000 })) } : null,
      couleur: (i, h) => { if (allee(i)) return C.allee; const k = caseDe(i), q = cases[k]; return t < q.a ? ATTENTE(i, h) : petits[k](uCase(i) * q.dans - (k % parRangee), vCase(i) * rangees - q.r) },
      taille: (i, h) => { if (allee(i)) return 0.24; const q = cases[caseDe(i)]; return PLEIN(i, h) + 0.35 * Math.exp(-(((t - q.a) / 140) ** 2)) },
      trous: cases.filter((q) => t >= q.a - 40).flatMap((q) => { const y = q.y - 22 * q.sous.length * q.e; return places([[q.nom, q.taille, q.x, y], ...q.sous.map((s, i) => [s, tenir(s, 32 * q.e, q.l * 0.68, SANS), q.x, y + (66 + 42 * i) * q.e, SANS])]) }),
    }), (g, t) => {
      for (const q of cases) {
        const u = lin(t, q.a - 40, q.a + 80), y = q.y - 22 * q.sous.length * q.e
        texte(g, q.nom, q.x, y, q.taille * battement(t, [q.a], 0.08), { alpha: u, couleur: q.p.statut === 'hote' ? OR : CREME })
        q.sous.forEach((s, i) => texte(g, s, q.x, y + (66 + 42 * i) * q.e, tenir(s, 32 * q.e, q.l * 0.68, SANS), { alpha: u, couleur: i ? DOUCE : CREME, fonte: SANS }))
      }
    })
  })
  function petitDrapeau(p) {
    const img = drapeaux.get(p.code), c = Object.assign(document.createElement('canvas'), { width: 48, height: 36 }), x = c.getContext('2d')
    if (img) x.drawImage(img, 0, 0, 48, 36)
    else { x.fillStyle = '#e5559f'; x.fillRect(0, 0, 48, 36) }
    const q = x.getImageData(0, 0, 48, 36).data
    return (u, v) => { const o = (Math.min(35, Math.max(0, Math.floor(v * 36))) * 48 + Math.min(47, Math.max(0, Math.floor(u * 48)))) * 4; return [Math.max(34, q[o]), Math.max(30, q[o + 1]), Math.max(38, q[o + 2])] }
  }

  // 3. les invités
  const v = d.invites
  moment(d.finDefile, (t) => ({ trous: places([['Les invités', 180, 960, 505], [`${invites.length} à la maison ce soir`, 48, 960, 645, SANS]]), ondes: ondes(t, [v.titre, v.titre + 4 * temps]) }), (g, t) => {
    const a = lin(t, v.titre - 40, v.titre + 120)
    texte(g, 'Les invités', 960, 505, 180 * battement(t, [v.titre]), { alpha: a })
    texte(g, `${invites.length} à la maison ce soir`, 960, 645, 48, { alpha: a, fonte: SANS })
  })
  // 1.28.3 : quatre places, deux de chaque côté ; chaque photo garde son format et tient entière dans sa boîte et dans l'écran
  const PLACES = [[0.18, 0.28, -0.07], [0.82, 0.27, 0.06], [0.19, 0.74, 0.05], [0.81, 0.73, -0.06]]
  const debuts = invites.length ? debutsInvites(d, invites.length) : []
  const tempsInvite = (v.finCartes - v.cartes) / 48
  invites.forEach((inv, i) => {
    const a = debuts[i], fin = debuts[i + 1] ?? v.finCartes, [c1, c2] = teintes(inv.prenom).map(enRvb)
    const photos = (cartes.get(String(inv.id)) ?? []).slice(0, PLACES.length).map((img, j) => {
      const [px, py, ang] = PLACES[j], [w, h] = tailleEntiere(img, 520, 390)
      return { img, x: px * 1920, y: py * 1080, w, h, ang, a: a + (j + 1) * tempsInvite * 0.5 }
    })
    const seul = !photos.length, nom = tenir(inv.prenom || '', 200, seul ? 720 : 620)
    const coups = Array.from({ length: Math.max(1, Math.round((fin - a) / tempsInvite)) }, (_, k) => a + k * tempsInvite)
    const bloc = seul ? 540 + 60 + Math.max(largeur(inv.prenom || '', nom), 260) : 0, x0 = 960 - bloc / 2
    moment(a, (t) => ({ couleur: deux(c1, c2, i * 2), taille: PLEIN, ondes: ondes(t, coups.filter((_, k) => k % 2 === 0)),
      trous: [...(seul ? [rond(530, x0 + 270, 540), ...places([[inv.prenom || '', nom, x0 + 600, 510, '', true], [inv.jury ? 'Au jury' : 'Dans le public', 44, x0 + 606, 510 + nom * 0.5 + 50, SANS, true]])]
        : [rond(510, 960, 400), ...places([[inv.prenom || '', nom * 0.8, 960, 775], [inv.jury ? 'Au jury' : 'Dans le public', 44, 960, 885, SANS]])]),
      ...photos.filter((p) => t >= p.a - 60).map((p) => ({ ...image(p.w, p.h, p.x, p.y), plein: true }))] }), (g, t) => {
      for (const p of photos) {
        const u = lin(t, p.a - 60, p.a + 60), bord = p.x < 960 ? -1 : 1
        postale(g, p.img, p.x + bord * (1 - doux(u)) * 150, p.y + 6 * lin(t, a, fin), p.w, p.h, p.ang * (3 - 2 * u), u)
      }
      const u = lin(t, a - 40, a + 80), b = battement(t, coups, 0.05), role = inv.jury ? 'Au jury' : 'Dans le public', c = inv.jury ? OR : CREME
      if (seul) {
        coeurPhoto(g, portraits.get(inv.id), inv.prenom, inv.jury, x0 + 270, 540, 540 * b, 540 * b, u)
        texte(g, inv.prenom || '', x0 + 600, 510, nom, { alpha: u, align: 'left' })
        texte(g, role, x0 + 606, 510 + nom * 0.5 + 50, 44, { alpha: u, align: 'left', fonte: SANS, couleur: c })
      } else {
        coeurPhoto(g, portraits.get(inv.id), inv.prenom, inv.jury, 960, 400, 520 * b, 520 * b, u)
        texte(g, inv.prenom || '', 960, 775, nom * 0.8, { alpha: u })
        texte(g, role, 960, 885, 44, { alpha: u, fonte: SANS, couleur: c })
      }
    })
  })
  if (v.ensemble > v.finCartes)
    moment(v.finCartes, { trous: places([['Tous ensemble', 150]]) }, (g, t) => texte(g, 'Tous ensemble', 960, 540, 150, { alpha: lin(t, v.finCartes - 40, v.finCartes + 120) }))
  // « tous ensemble » : la photo de l'apéro, entière (demande du propriétaire : dans un cœur, les gens du bord étaient coupés), puis un visage par demi-temps. Ce passage est redessiné seul quand
  // la photo change (filmHymne.js) : rien ici ne dépend des photos « carte postale ».
  const nbv = invites.length, cote = Math.min(150, 1680 / Math.max(1, nbv) / 1.12)
  const grand = apero ? tailleEntiere(apero, 1500, 690) : [0, 0]
  // 1.67 (demande du propriétaire du 29/12/2026) : Copenhague 2014 et Vienne 2026, la photo est dans le creux du décor, son bord devant ; sans photo, les mots y tiennent
  const pierre = enMonde() && ['prisme', 'trainees'].includes(E.decor.nom), yTous = pierre ? 432 : 420, tTous = pierre ? tenir('Tous ensemble', 170, 1080) : 170
  const zoom = (t) => battement(t, [v.ensemble], 0.04) * (1 + 0.03 * lin(t, v.ensemble, v.fin))
  moment(v.ensemble, (t) => ({ serti: pierre && apero ? { image: apero, alpha: lin(t, v.ensemble - 40, v.ensemble + 200), z: zoom(t) } : null, couleur: DORE, taille: PLEIN, or: true, ondes: ondes(t, [v.ensemble, v.ensemble + 4 * temps]),
    trous: [...(apero && pierre ? [] : apero ? [{ ...image(grand[0] * 1.03, grand[1] * 1.03, 960, 405), plein: true }] : places([['Tous ensemble', tTous, 960, yTous]])), ...invites.flatMap((inv, i) => { const cx = 960 + (i - (nbv - 1) / 2) * cote * 1.12; return [rond(cote, cx, 895), ...places([[inv.prenom || '', Math.max(20, cote * 0.2), cx, 895 + cote * 0.62, SANS]])] })] }), (g, t) => {
    const a = lin(t, v.ensemble - 40, v.ensemble + 120), b = zoom(t)
    if (apero) { if (!pierre) photoEncadree(g, apero, 960, 405, grand[0] * b, grand[1] * b, a) }
    else texte(g, 'Tous ensemble', 960, yTous, tTous * b, { alpha: a })
    invites.forEach((inv, i) => {
      const x = v.ensemble + (i + 1) * tempsInvite * 0.5, u = lin(t, x - 60, x + 60), cx = 960 + (i - (nbv - 1) / 2) * cote * 1.12
      coeurPhoto(g, portraits.get(inv.id), inv.prenom, inv.jury, cx, 895, cote * (0.7 + 0.3 * u), cote * (0.7 + 0.3 * u), u)
      texte(g, inv.prenom || '', cx, 895 + cote * 0.62, tenir(inv.prenom || '', Math.max(20, cote * 0.2), cote * 1.05, SANS), { alpha: u, fonte: SANS })
    })
  })

  // 4. le 12 : il couve dans le noir, puis l'accord l'allume en or
  const m12 = tour12?.dedans ?? masque12()
  // 1.67, 1.68 (demandes du propriétaire) : la signature des Réglages, tout en bas : elle arrive dans le noir, avant l'accord, et ne bouge plus jusqu'à la fin
  const signature = donnees.signature || '', tailleSigne = tenir(signature, 42, 1640, SANS)
  const signer = (g, t) => texte(g, signature, 960, 1026, tailleSigne, { fonte: SANS, alpha: lin(t, d.noir + 150, d.noir + 500) })
  moment(d.noir, (t) => ({ sujet: enMonde() && !douze ? { type: 'douze', feu: lin(t, d.noir, d.accord), s: null } : null, couleur: () => C.braise, taille: (i) => 0.06 + 0.3 * m12[i] * lin(t, d.noir, d.accord), fond: 0.12, trous: places([[signature, tailleSigne, 960, 1026, SANS]]) }), signer)
  const nomSoiree = donnees.nom || '', tailleNom = tenir(nomSoiree, 42, 1500, SANS)
  // le tour du 12 reste vide : distance (px, en 1920 × 1080) à sa boîte
  const autour = (i) => adoucir(Math.hypot(Math.max(0, Math.abs((uCase(i) - 0.5) * 1920) - 250), Math.max(0, Math.abs(vCase(i) * 1080 - 420) - 250)), 10, 80)
  const mots12 = places([['points, la soirée', 92, 960, 850], [nomSoiree, tailleNom, 960, 932, SANS], [signature, tailleSigne, 960, 1026, SANS]])
  const tourFin = douze ? contour((g) => { grand12(g); g.fillStyle = '#fff'; for (const q of mots12) g.fillRect(q.x * 1920, q.y * 1080, q.l * 1920, q.h * 1080) }) : null
  moment(d.accord, (t) => {
    const s = (t - d.accord) / 1000
    // 1.62 : celui de la ville prend la place des cœurs sur l'accord
    if (douze) return { tour: tourFin, taille: (i, h) => PLEIN(i, h) * adoucir(s * 1.9 - rCase(i), 0, 0.25), or: true, ondes: ondes(t, [d.accord, d.sting]), trous: enMonde() ? mots12 : [] }
    return { sujet: enMonde() ? { type: 'douze', feu: 1, s } : null, couleur: (i, h) => (m12[i] ? C.douze : FETES(i, h)), taille: (i, h) => (m12[i] ? 1.12 : PLEIN(i, h) * adoucir(s * 1.9 - rCase(i), 0, 0.25) * autour(i)), or: true,
      ondes: ondes(t, [d.accord, d.sting]), trous: mots12 }
  }, (g, t) => {
    if (douze) { g.save(); g.globalAlpha *= lin(t, d.accord - 30, d.accord + 90); grand12(g, 760 * battement(t, [d.accord, d.sting], 0.05)); g.restore() }
    texte(g, 'points, la soirée', 960, 850, 92 * battement(t, [d.accord + 380], 0.05), { couleur: OR, alpha: lin(t, d.accord + 380, d.accord + 470) })
    texte(g, nomSoiree, 960, 932, tailleNom, { fonte: SANS, alpha: lin(t, d.accord + 800, d.accord + 900) })
    signer(g, t)
    // 1.28.2 : le crédit que demande la licence d'Arsenica (police déposée)
    if (E === DEPART && FAMILLE !== 'Gloock') texte(g, 'Police : Arsenica, par Zetafonts', 1890, 1050, 18, { align: 'right', alpha: 0.7 * lin(t, d.accord + 600, d.accord + 1200) })
  })

  const volume = spectacle ? enVolume() : null
  let trame = null
  /** 1.67 : la place que prennent les textes d'un moment une fois tous là : la pierre de Copenhague s'ouvre à cette taille, une fois. */
  const place = new Map()
  const vises = (k) => { if (!place.has(k)) { const m = moments[k]; place.set(k, m.a === v.ensemble ? 'photo' : m.o((moments[k + 1]?.a ?? d.fin) - 1).trous ?? []) } return place.get(k) }
  return {
    duree: d.fin,
    nombre: d.cartons.length,
    /** Une image au temps t (ms, sur la musique adaptée) dans un canvas de L × H. */
    dessiner(g, t, L, H, rapport = 1) {
      if (volume) {
        g.setTransform(rapport, 0, 0, rapport, 0, 0); g.fillStyle = '#000'; g.fillRect(0, 0, L, H)
        g.globalAlpha = 1 - lin(t, d.fin - 700, d.fin); g.imageSmoothingQuality = 'high'
        volume(t); g.drawImage(spectacle.g, 0, 0, L, H); g.drawImage(spectacle.d, 0, 0, L, H); g.globalAlpha = 1
        return
      }
      if (!trame) {
        const toile = Object.assign(document.createElement('canvas'), { width: 1920, height: 1080 })
        trame = { toile, peindre: creerPeintre(toile), a: nouveauChamp(), b: nouveauChamp() }
      }
      let k = moments.length - 1
      while (k > 0 && t < moments[k].a) k--
      const m = moments[k], age = (t - m.a) / 1000, h = t / 1000
      const ouvre = enMonde() ? { de: k ? vises(k - 1) : [], vers: vises(k), o: (t - m.a) / 500 } : null
      champTrame(trame.a, h, { ...m.o(t), ouvre })
      // au début de « tous ensemble », le décor d'avant sans ses photos : le passage redessiné seul se raccorde au même film
      if (k && age < PASSAGE_S) passer(champTrame(trame.b, h, { ...moments[k - 1].o(t), ouvre, ...(m.a === v.ensemble ? { trous: [] } : {}) }), trame.a, age, true)
      trame.peindre(trame.a)
      g.setTransform(rapport, 0, 0, rapport, 0, 0)
      g.fillStyle = '#000'; g.fillRect(0, 0, L, H)
      const fin = 1 - lin(t, d.fin - 700, d.fin)
      g.globalAlpha = fin
      g.drawImage(trame.toile, 0, 0, L, H)
      g.setTransform((rapport * L) / 1920, 0, 0, (rapport * H) / 1080, 0, 0)
      m.dessus(g, t)
      g.globalAlpha = 1
    },
  }

  /** 1.59 : la même ouverture, aux mêmes repères, jouée par la mise en scène de l'habillage (lib/spectacles) : chaque moment donne sa scène et
   * son heure à elle, et les textes en plus (`ecrire(x, tx)`, sur la toile des textes, 1920 × 1080). */
  function enVolume() {
    const D = spectacle.D, s = (t, a) => (t - a) / 1000, long = (t, a, b, x, y) => x + (y - x) * lin(t, a, b), GOLD = '#ffc94a'
    const suite = [], pose = (a, f) => suite.push({ a, f })
    // « Ce soir », puis les lettres et le nom de la soirée sur leur coup de cuivres
    pose(0, (t) => ({ m: M.soir, t: t < d.titre ? long(t, 0, d.titre, 0.6, 3.5) : 3.5 + s(t, d.titre) }))
    if (D.hote >= 0) pose(d.impact, (t) => ({ m: M.vainqueur, t: long(t, d.impact, d.montee, 0, 5) }))
    pose(d.montee, (t) => ({ m: M.fond, t: s(t, d.montee), ecrire: (x, tx) => {
      const u = lin(t, d.montee + 150, d.montee + 450)
      if (!logo && douze) { x.save(); x.globalAlpha = u; logoVille(x, 960, 540, 1.25 * (0.94 + 0.06 * doux(lin(t, d.montee, d.competition)))); x.restore(); return }
      if (!logo) { tx.T('12 points, la soirée', 960, 540, 170, { p: u }); return }
      x.save(); x.globalAlpha = u; x.shadowColor = 'rgba(0,0,0,.6)'; x.shadowBlur = 60; const e = 0.94 + 0.06 * doux(lin(t, d.montee, d.competition))
      contenirSurPlaque(x, logo, 960, 540, 860 * e, 560 * e, donnees.logo_plaque || 'rgba(8,8,24,.62)', 34); x.restore()
    } }))
    pose(d.competition, (t) => ({ m: M.fond, t: s(t, d.montee), ecrire: (x, tx) => { tx.T('En compétition', 960, 480, 190, { p: s(t, d.competition) / 0.3 }); tx.T(`${total} pays ce soir`, 960, 640, 76, { p: (s(t, d.competition) - 0.15) / 0.3, c: GOLD }) } }))
    // le défilé : un pays par mesure ; les Big 5 et le pays hôte, à trois au plus par voiture
    let k0 = 0
    const voitures = voituresDe(d.cartons)
    d.cartons.forEach((c, j) => {
      const a = d.cartonsA[j], b = d.cartonsA[j + 1] ?? d.finDefile, k = k0, n = voitures[j].length, mesures = (b - a) / n / 1697
      k0 += n
      pose(a, (t) => ({ m: M.defile, t: (() => { const e = Math.min(n - 0.001, lin(t, a, b) * n), i = Math.floor(e); return (k + i + Math.min(0.999, allure(e - i, mesures))) * 1.697 })() }))
    })
    const v = d.invites, debuts = invites.length ? debutsInvites(d, invites.length) : []
    pose(d.finDefile, (t) => ({ m: M.fond, t: s(t, d.finDefile), ecrire: (x, tx) => { const a = s(t, v.titre); tx.T('Les invités', 960, 480, 210, { p: a / 0.3 }); tx.T(`${invites.length} à la maison ce soir`, 960, 650, 70, { p: (a - 0.2) / 0.3, c: GOLD }) } }))
    invites.forEach((inv, i) => {
      const a = debuts[i], b = debuts[i + 1] ?? v.finCartes, photos = (cartes.get(String(inv.id)) ?? []).slice(0, 4), pas = ((v.finCartes - v.cartes) / 48) * 0.5
      pose(a, (t) => ({ m: M.invites, t: spectacle.heure3(i, Math.min(0.999, lin(t, a, b))), propre: !spectacle.cotePhotos?.(i, photos.length)?.nom, ecrire: spectacle.plat ? null : (x, tx) => {
        // ses photos « carte postale », à la place que le décor laisse libre, une fois son portrait posé (1.79.1) ; elles s'en vont avec lui
        const pret = a + Math.max(pas, (b - a) * 0.26) - 60
        dessinerInvite(x, tx, spectacle, i, inv, photos, { a: s(t, a), fin: lin(t, b - 180, b), u: (j) => lin(t, pret + j * pas, pret + j * pas + 160) })
      } }))
    })
    // 1.69 : un décor à plat a sa scène pour « Tous ensemble » (les photos et les noms des invités aussi)
    const plat = spectacle.plat, ensemble = (t) => ({ m: M.fond, t: 4 + s(t, v.finCartes) })
    if (v.ensemble > v.finCartes && plat) pose(v.finCartes, (t) => ({ m: M.ensemble, t: s(t, v.finCartes) }))
    else if (v.ensemble > v.finCartes) pose(v.finCartes, (t) => ({ ...ensemble(t), ecrire: (x, tx) => tx.T('Tous ensemble', 960, 540, 200, { p: s(t, v.finCartes) / 0.3 }) }))
    if (plat && images.apero) pose(v.ensemble, (t) => ({ ...ensemble(t), ecrire: (x, tx) => {
      const [w, h] = tailleEntiere(images.apero, 1500, 800), e = doux(lin(t, v.ensemble - 20, v.ensemble + 420)) * (1 + 0.02 * lin(t, v.ensemble, v.fin))
      x.save(); x.translate(960, 440); x.scale(e, e); x.fillStyle = '#fff6df'; x.fillRect(-w / 2 - 12, -h / 2 - 12, w + 24, h + 24); x.drawImage(images.apero, -w / 2, -h / 2, w, h); x.restore()
      x.fillStyle = '#14235c'; x.beginPath(); x.roundRect(960 - 700, 880, 1400, 168, 84); x.fill()
      tx.T('Tous ensemble', 960, 964, 108, { max: 1260, p: s(t, v.ensemble) / 0.5 })
    } }))
    else if (!plat) pose(v.ensemble, (t) => ({ ...ensemble(t), ecrire: (x) => { x.save(); moments.find((q) => q.a === v.ensemble).dessus(x, t); x.restore() } }))
    // le 12 arrive en même temps que l'accord
    pose(d.noir, (t) => ({ m: M.douze, t: t < d.accord ? long(t, d.noir, d.accord, 0, 3.7) : 3.7 + s(t, d.accord), ecrire: (x, tx) => { if (signature) tx.T(signature, 960, spectacle.plat ? 1040 : 1054, spectacle.plat ? 38 : 34, { f: 2, p: (s(t, d.noir) - 0.15) / 0.35, max: 1700 }); tx.T(nomSoiree, 960, spectacle.plat ? (signature ? 986 : 1010) : signature ? 1004 : 1052, 40, { f: 2, p: (s(t, d.accord) - 0.6) / 0.4, max: 1700 }) } }))
    return (t) => {
      let k = suite.length - 1
      while (k > 0 && t < suite[k].a) k--
      const q = suite[k].f(t)
      spectacle.peindre(q.m, q.t, t / 1000, { ecrire: q.ecrire, propre: q.propre ?? true })
    }
  }
}
