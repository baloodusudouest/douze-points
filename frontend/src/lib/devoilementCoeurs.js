// 1.70 (demande du propriétaire du 30/12/2026) : tout le dévoilement de « Cœurs » dessiné sur un canvas, à l'heure voulue, pour en faire une
// vidéo avant de le lancer (filmDevoilement.js). En direct, le même écran est fait de Fond.svelte (le décor), Devoilement.svelte (tableau, pays,
// podium), StopVote.svelte et DernierVote.svelte : mêmes places, mêmes tailles, mêmes temps. Un changement là-bas est à refaire ici.
// Tout ne dépend que de `t` (ms sur la musique) ; seule la hauteur du drapeau de la remontée suit l'image d'avant (`niveau`).
import '@fontsource/permanent-marker/latin-400.css'
import { C, sous } from './habillage.js'
import { creerPeintre } from './decors.js'
import { adoucir, ATTENTE, champRebours, champTrame, DORE, DRAPEAU, GH, hautDrapeau, MARCHE_L, marcheDe, MARCHES, MOTIF_SVG, nouveauChamp, PLEIN, rangeeDe, rangeesDe, rCase, ROSES, uCase, VAGUES, vague } from './coeurs.js'
import { bandes, departsOndes, etatFond, heureDuStop, planFond, sceneCoeurs, tissu } from './fond.js'
import { lireJuste } from './drapeauJuste.js'
import { avance, caler, dureeEntree, plan as planMontee, pourGagner, premier } from './dernier.js'
import { coeurPhoto } from './sceneHymne.js'

const W = 1920, H = 1080, vh = H / 100, vw = W / 100
const SANS = '"Inter Variable", Inter, system-ui, sans-serif', FEUTRE = '"Permanent Marker", "Segoe Print", cursive', TITRE = 'Gloock, Georgia, serif'
const TEXTE = '#fffaf2', DOUX = '#e4d8d1', OR = '#ffc93c', ACCENT = '#ff5aa8', JURY = '#ff9cc9', ENCRE = '#1a1210', ROSE = '#ff8cc2'
const RETARD_TRI = 1300, GLISSE = 900, COMPTE = 6000
const borne = (x) => Math.min(1, Math.max(0, x))
const lin = (t, a, b) => borne((t - a) / (b - a))
const sortie = (u) => 1 - (1 - borne(u)) ** 3                                       // cubicOut
const entreSortie = (u) => (u < 0.5 ? 4 * u ** 3 : 1 - (-2 * u + 2) ** 3 / 2)       // cubicInOut
/** Une courbe de CSS : cubic-bezier(a, b, c, d) à l'instant `x` (0 à 1). */
export function courbe(a, b, c, d) {
  const de = (p, q, s) => 3 * p * s * (1 - s) ** 2 + 3 * q * s * s * (1 - s) + s ** 3
  return (x) => { if (x <= 0) return 0; if (x >= 1) return 1; let g = 0, h = 1; for (let i = 0; i < 24; i++) { const m = (g + h) / 2; if (de(a, c, m) < x) g = m; else h = m } return de(b, d, (g + h) / 2) }
}
const VIF = courbe(0.2, 0.8, 0.2, 1), CHOC = courbe(0.2, 0.9, 0.2, 1), GLISSADE = courbe(0.3, 0.7, 0.3, 1), CSS = courbe(0.25, 0.1, 0.25, 1)
const mele = (a, b, k) => (k <= 0 ? a : k >= 1 ? b : a.map((x, c) => x + (b[c] - x) * k))
/** Un compteur qui tourne (Compteur.svelte) : de `a` à `b`, `duree` ms après `retard`. */
const compte = (t, a, b, retard, duree) => Math.round(a + (b - a) * sortie((t - retard) / duree))

/** Le dernier vote (DernierVote.svelte) : à chaque instant (ms depuis la fin du compte à rebours), l'entrée, les points affichés, la fin. */
export function deroule({ totaux, dernier, gain, ordre, entreeMs, remonteeMs }) {
  const autres = Object.keys(totaux).map(Number).filter((id) => id !== dernier).map((id) => totaux[id]), nb = autres.length + 1
  const arrivee = totaux[dernier], depart = arrivee - gain, total = entreeMs || 3900, vite = total / 3900
  const entree = Math.min(total - 200, dureeEntree(nb - 1, 120 * vite, 2500 * vite) + Math.round(500 * vite))
  const etapes = caler(planMontee(depart, arrivee, autres), remonteeMs).etapes, suite = []
  let a = total, de = depart
  for (const e of etapes) { suite.push({ a, de, vers: e.total, duree: e.duree }); de = e.total; a += e.duree + e.pause }
  const fin = total + remonteeMs
  return { entree, fin, points(t) { if (t >= fin) return arrivee; let p = depart; for (const e of suite) if (t >= e.a) p = e.de + (e.vers - e.de) * sortie((t - e.a) / Math.max(1, e.duree)); return p } }
}

/** `d` : le dévoilement lu, chansons déjà triées et lues (`normaliser`, sans notre pays) ; `code(c)` : le code d'un pays ; `drapeaux` : code →
 * canvas ; `portraits` : id d'invité → image ou null. Rend { duree (ms), dessiner(g, t, L, H) }. */
export function creerDevoilementCoeurs({ d, code, drapeaux, portraits }) {
  const ici = (f) => sous(null, f)
  const s = ici(() => creer({ d, code, drapeaux, portraits }))
  return { duree: s.duree, dessiner: (...a) => ici(() => s.dessiner(...a)) }
}

function creer({ d, code, drapeaux, portraits }) {
  const plan = planFond(d), rep = plan.rep, chansons = new Map(d.chansons.map((c) => [c.id, c])), jures = new Set(d.marche.jures), avecJury = jures.size > 0
  // ---- les points, pas par pas
  const lot = (jury) => { const s = new Map(d.chansons.map((c) => [c.id, 0])); for (const i of d.invites) if (jures.has(i.id) === jury) for (const p of i.points) if (s.has(p.chanson)) s.set(p.chanson, s.get(p.chanson) + p.points); return s }
  const jury = lot(true), publicc = lot(false)
  const pas = [...(avecJury ? [{ jury: true, debut: rep.jury * 1000 }] : []), ...plan.pays.map((p) => ({ chanson: p.id, debut: p.debut * 1000 }))]
  const passes = d.marche.public                                                        // dans l'ordre où ils sont appelés
  const cumul = (n) => {                                                                // après `n` pas
    const j = n > 0 && avecJury, faits = new Set(passes.slice(0, Math.max(0, n - (avecJury ? 1 : 0))))
    return d.chansons.map((c) => ({ id: c.id, c, jury: j ? jury.get(c.id) : 0, pub: faits.has(c.id) ? publicc.get(c.id) : 0 })).map((l) => ({ ...l, total: l.jury + l.pub }))
  }
  const etats = Array.from({ length: pas.length + 1 }, (_, n) => {
    const l = cumul(n), tri = [...l].sort((a, b) => b.total - a.total || a.c.ordre - b.c.ordre)
    return { lignes: new Map(l.map((x) => [x.id, x])), rang: new Map(tri.map((x, i) => [x.id, i])), plus: Math.max(1, ...l.map((x) => x.total)) }
  })
  const donneurs = (id) => d.invites.filter((i) => i.points.some((p) => p.chanson === id && p.points === 12)).sort((a, b) => b.jury - a.jury)
  const top = [...d.chansons].sort((x, y) => jury.get(y.id) - jury.get(x.id) || x.ordre - y.ordre).slice(0, 5)
  // ---- le dernier vote
  const totaux = Object.fromEntries(d.chansons.map((c) => [c.id, jury.get(c.id) + publicc.get(c.id)])), dernier = passes.at(-1), ordre = d.classement.map((l) => l.chanson)
  const tete = premier(totaux, dernier, ordre), gagnant = d.classement[0]?.chanson ?? dernier, T0 = rep.revelation * 1000 + COMPTE
  const vote = deroule({ totaux, dernier, gain: publicc.get(dernier) ?? 0, ordre, entreeMs: d.revelation.entree_ms, remonteeMs: d.revelation.remontee_ms })
  const rangsAutres = ordre.filter((id) => id !== dernier && totaux[id] !== undefined).sort((a, b) => totaux[b] - totaux[a] || ordre.indexOf(a) - ordre.indexOf(b))
  const ligneOr = tete === null ? null : totaux[tete], maxi = Math.max(10, totaux[dernier], ligneOr ?? 0), rangee = (p) => rangeesDe(p, maxi)

  // ---- le décor (Fond.svelte, hors éditions)
  const tissus = new Map(), couleurs = new Map(), petit = Object.assign(document.createElement('canvas'), { width: 96, height: 54 }), gp = petit.getContext('2d', { willReadFrequently: true })
  const drap = (id) => drapeaux.get(code(chansons.get(id) ?? {}))
  function tissuDe(id) {
    if (!tissus.has(id)) { const c = drap(id); if (c) { gp.clearRect(0, 0, 96, 54); gp.drawImage(c, 0, 0, 96, 54); tissus.set(id, tissu(gp.getImageData(0, 0, 96, 54).data, 96, 54)) } else tissus.set(id, bandes(d.bords.drapeaux[id])) }
    return tissus.get(id)
  }
  function couleurDe(nom) {
    if (nom === 'rose') return ROSES
    if (nom === 'bleu') return ATTENTE
    if (nom === 'rouge') return () => C.rebours
    if (!couleurs.has(nom)) { const x = tissuDe(nom); couleurs.set(nom, DRAPEAU(x.p, x.L, x.H, 3)) }
    return couleurs.get(nom)
  }
  let niveau = 0, vuA = -9
  function decor(s) {
    const h = s - (Math.min(s, rep.jury) - heureDuStop(Math.min(s, rep.jury))), scene = sceneCoeurs(s, plan), e = etatFond(s, plan)
    const ondes = departsOndes(scene, plan, s).map((x) => (scene === 'stop' ? heureDuStop(s) - heureDuStop(x) : s - x)).filter((x) => x > 0)
    if (scene === 'rebours') return { h, rebours: Math.min(5.999, s - rep.revelation) }
    if (scene === 'podium') {
      const k = s - rep.podium, m = (i) => marcheDe(i, k), trois = d.classement.slice(0, 3).map((l) => l.chanson)
      return { h, ondes, vif: true, or: true, fond: 0.5, taille: (i, x) => (m(i) ? 1.02 + 0.1 * vague(i, x) : 0.42 + 0.4 * VAGUES(i, x)),
        couleur: (i, x) => {
          const q = m(i)
          if (!q || !trois[q[0]]) return DORE(i, x).map((c) => c * 0.8)
          const f = tissuDe(trois[q[0]]), [v, jour] = lireJuste(q[2], (MARCHE_L * 16) / 9 / (1 - MARCHES[q[0]].haut), 4 / 3), o = (Math.min(f.H - 1, Math.max(0, Math.floor(v * f.H))) * f.L + Math.min(f.L - 1, Math.max(0, Math.floor(q[1] * f.L)))) * 3
          return jour ? [f.p[o], f.p[o + 1], f.p[o + 2]] : C.clairiere.map((c) => c * 0.8)
        } }
    }
    const de = couleurDe(e.de), vers = couleurDe(e.vers), devant = e.passage * 1.25
    const plein = (i, x) => mele(mele(de(i, x), vers(i, x), e.passage >= 1 ? 1 : adoucir(devant - rCase(i), -0.02, 0.05)), e.teinte, e.dose).map((y) => y * e.force)
    if (scene === 'remontee') {
      const u = s * 1000 - T0, but = u < vote.entree ? 0 : rangee(vote.points(u)), dt = s - vuA
      niveau = dt > 0 && dt < 0.2 ? niveau + (but - niveau) * (1 - 0.8 ** (dt / 0.0333)) : but          // une image à la fois ; un saut : tout de suite
      const n = Math.ceil(niveau - 0.04), pousse = Math.min(1, niveau - n + 1.04), f = tissuDe(e.vers), or = (i) => ligneOr !== null && rangeeDe(i) === rangee(ligneOr)
      return { h, ondes, fond: 0.5, taille: (i, x) => (or(i) ? 1.05 : rangeeDe(i) < n ? (1 + 0.12 * vague(i, x)) * (rangeeDe(i) === n - 1 ? pousse : 1) : 0.16 + 0.1 * vague(i, x)),
        couleur: (i, x) => {
          if (or(i)) return C.ligne
          const v = hautDrapeau(i, n)
          if (v < 0) return C.douce
          const o = (Math.min(f.H - 1, Math.floor(v * f.H)) * f.L + Math.min(f.L - 1, Math.floor(uCase(i) * f.L))) * 3, clair = (0.94 + 0.06 * vague(i, x)) * Math.max(0.94, e.force)
          return mele([Math.max(34, f.p[o]), Math.max(30, f.p[o + 1]), Math.max(38, f.p[o + 2])], e.teinte, e.dose).map((y) => y * clair)
        } }
    }
    const gagne = scene === 'victoire'
    return { h, ondes, or: gagne, fond: 0.55, taille: PLEIN, couleur: gagne ? (i, x) => mele(plein(i, x), DORE(i, x), 0.55 * adoucir(vague(i, x * 1.6, 1.3, 4), 0.62, 0.8)) : plein }
  }

  // ---- les textes : dessinés après le décor, mais leurs places d'abord (les cœurs s'écartent)
  const toile = Object.assign(document.createElement('canvas'), { width: 1280, height: 720 }), peindre = creerPeintre(toile), champ = nouveauChamp()
  const mes = document.createElement('canvas').getContext('2d')
  let liste = [], trous = []
  const fonte = (px, f = TITRE, poids = 400) => `${poids} ${px}px ${f}`
  const large = (mot, px, f, poids) => { mes.font = fonte(px, f, poids); return mes.measureText(mot).width }
  const poser = (f) => liste.push(f)
  /** Une ligne de texte centrée en hauteur sur `y` ; `trou` : la place qu'elle prend dans le décor. */
  function ecrire(mot, x, y, px, { f = TITRE, poids = 400, c = TEXTE, al = 'center', a = 1, e = 1, trou = true, chiffres = false } = {}) {
    if (a <= 0 || !mot) return 0
    const l = large(mot, px, f, poids)
    poser((g) => { g.save(); g.globalAlpha *= a; g.translate(x, y); g.scale(e, e); g.font = fonte(px, f, poids); g.fillStyle = c; g.textAlign = al; g.textBaseline = 'alphabetic'; if (chiffres) g.fontVariantNumeric = 'tabular-nums'; const m = g.measureText('Hx'); g.fillText(mot, 0, (m.fontBoundingBoxAscent - m.fontBoundingBoxDescent) / 2); g.restore() })
    if (trou) trouLigne(al === 'center' ? x - l / 2 : al === 'right' ? x - l : x, y, l, px * (f === TITRE ? 1.26 : 1.02), a)
    return l
  }
  const trouLigne = (x, y, l, h, a = 1) => trous.push({ g: x, d: x + l, h: y - h / 2, b: y + h / 2, o: a })
  /** Des morceaux de couleurs différentes sur une même ligne, centrée. */
  function morceaux(liste_, x, y, px, { f = SANS, poids = 400, a = 1 } = {}) {
    const l = liste_.map(([m, , p]) => large(m, px, f, p ?? poids)), tout = l.reduce((p, q) => p + q, 0); let X = x - tout / 2
    liste_.forEach(([m, c, p], i) => { ecrire(m, X, y, px, { f, poids: p ?? poids, c, al: 'left', a, trou: false }); X += l[i] })
    if (a > 0) trouLigne(x - tout / 2, y, tout, px * 1.05, a)
  }
  const drapeau = (id, x, y, px, a = 1) => { const im = drap(id), l = px * 1.25, h = px * 0.94; if (im && a > 0) poser((g) => { g.save(); g.globalAlpha *= a; g.beginPath(); g.roundRect(x, y - h / 2, l, h, 2); g.clip(); g.drawImage(im, x, y - h / 2, l, h); g.restore() }); return l }
  // les trous comme Trame.svelte : deux lignes qui se suivent ne laissent pas de jour entre elles
  function trousFinis() {
    const ponts = []
    for (const a of trous) for (const b of trous) { const vide = b.h - a.b, g = Math.max(a.g, b.g), dd = Math.min(a.d, b.d); if (a !== b && vide > 0 && vide < 56 && dd > g) ponts.push({ g, d: dd, h: a.b, b: b.h, o: Math.min(a.o, b.o) }) }
    return [...trous, ...ponts].map((r) => ({ x: r.g / W, y: r.h / H, l: (r.d - r.g) / W, h: (r.b - r.h) / H, serre: !r.droit && !r.rond, droit: !!r.droit, rond: !!r.rond, o: r.droit || r.rond ? r.o : Math.min(1, r.o * 2.2) }))
  }

  /** « Europe, euh… LE SALON, Stop voting now! » : `t` ms depuis le début ; `a` : l'écran s'efface. */
  function stop(t, a) {
    const tailles = [9.4 * vh, 13 * vh, 23 * vh, 13 * vh, 3.4 * vh], marges = [0, 1.2 * vh, 1.2 * vh, 0, 3.5 * vh], hauteurs = tailles.map((x) => x * 0.98), total = hauteurs.reduce((p, q, i) => p + q + marges[i], 0), ys = []
    let y = H / 2 - total / 2
    hauteurs.forEach((h, i) => { y += marges[i]; ys.push(y + h / 2); y += h })
    const choc = (debut) => { const u = (t - debut) / 500; return u <= 0 ? null : { a: a * CHOC(u), e: 1.7 - 0.7 * CHOC(u) } }
    const mot = (m, x, yy, px, debut, o = {}) => { const k = choc(debut); if (k) ecrire(m, x, yy, px, { ...o, a: k.a * (o.a ?? 1), e: k.e }) }
    const lE = large('Europe,', tailles[0]); mot('Europe,', W / 2, ys[0], tailles[0], 300, { a: 1 - 0.6 * CSS((t - 1700) / 500) })
    const barre = courbe(0.6, 0, 0.2, 1)((t - 1400) / 400)
    if (barre > 0) poser((g) => { const l = lE * 1.12, h = hauteurs[0], x = W / 2 - l / 2, yy = ys[0] - h / 2; g.save(); g.globalAlpha *= a; g.beginPath(); g.rect(x - 9, yy - h, (l + 18) * barre, h * 3); g.clip(); g.translate(x, yy); g.scale(l / 100, h / 20); const p = new Path2D('M1 13 C 22 5, 40 15, 62 8 S 90 6, 99 11'); g.beginPath(); const q = new Path2D(); q.addPath(p, new DOMMatrix([l / 100, 0, 0, h / 20, 0, 0])); g.scale(100 / l, 20 / h); g.strokeStyle = ROSE; g.lineWidth = 1.2 * vh; g.lineCap = 'round'; g.stroke(q); g.restore() })
    const pxS = tailles[1], pxE = pxS * 0.6, l1 = large('euh…', pxE, FEUTRE), l2 = large('LE SALON,', pxS, FEUTRE), saut = pxS * 0.3, x0 = W / 2 - (l1 + saut + l2) / 2
    for (const [m, x, l, px, debut, dy] of [['euh…', x0, l1, pxE, 1950, pxS * 0.12], ['LE SALON,', x0 + l1 + saut, l2, pxS, 2600, 0]]) {
      const k = choc(debut); if (!k) continue
      const X = x + l / 2, Y = ys[1] + dy, c = Math.cos(-4 * Math.PI / 180), n = Math.sin(-4 * Math.PI / 180), rx = X - W / 2, ry = Y - ys[1], px1 = W / 2 + rx * c - ry * n, py1 = ys[1] + rx * n + ry * c
      poser((g) => { g.save(); g.globalAlpha *= k.a; g.translate(px1, py1); g.rotate(-4 * Math.PI / 180); g.scale(k.e, k.e); g.font = fonte(px, FEUTRE); g.fillStyle = ROSE; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(m, 0, 0); g.restore() })
      trouLigne(px1 - l / 2, py1, l, px * 1.2, k.a)
    }
    mot('Stop', W / 2, ys[2], tailles[2], 3400, { c: ACCENT })
    const lv = large('voting', tailles[3]), ln = large('now!', tailles[3]), g0 = tailles[3] * 0.28, xv = W / 2 - (lv + g0 + ln) / 2
    mot('voting', xv + lv / 2, ys[3], tailles[3], 4100); mot('now!', xv + lv + g0 + ln / 2, ys[3], tailles[3], 4800)
    mot(`Les votes sont clos. ${avecJury ? 'Place aux points du jury.' : 'Place aux points.'}`, W / 2, ys[4], tailles[4], 6000, { f: SANS, c: DOUX })
  }

  // ---- le tableau, à gauche
  const nb = d.chansons.length, hl = Math.min(46, Math.max(6, (H * 0.9) / nb - 2)), jour = Math.min(4, hl * 0.08), G0 = 10 * vw, DISPO = W - 17 * vw - 4 * vw, G1 = G0 + (DISPO * 1.4) / 2.4, D0 = G1 + 4 * vw, D1 = W - 7 * vw
  const haut = H / 2 - (nb * hl + (nb - 1) * jour) / 2, fl = Math.min(32, Math.max(5, hl * 0.56)), saut = 0.8 * vw, motif = new Path2D(MOTIF_SVG)
  const debutPas = (n) => (n > 0 ? pas[n - 1].debut : 0)
  function tableau(t, n) {
    const k = t - debutPas(n), ici_ = etats[n], avant = etats[Math.max(0, n - 1)], u = entreSortie(lin(k, RETARD_TRI, RETARD_TRI + GLISSE)), e = pas[n - 1], recu = e.jury ? null : e.chanson
    trous.push({ g: G0, d: G1, h: haut, b: haut + nb * hl + (nb - 1) * jour, o: 1, droit: true })
    const parCoeur = (x) => Math.max(1, x.plus / 24), larg = CSS(lin(k, 0, 900)), avantRecu = n > 1 && !pas[n - 2].jury ? pas[n - 2].chanson : null
    const lignes = d.chansons.map((c) => c.id).sort((a, b) => (a === recu) - (b === recu))
    poser((g) => {
      for (const id of lignes) {
        const a = avant.lignes.get(id), b = ici_.lignes.get(id), c = b.c, r = avant.rang.get(id) + (ici_.rang.get(id) - avant.rang.get(id)) * u, y = haut + r * (hl + jour), m = y + hl / 2
        const clair = id === recu ? CSS(lin(k, 0, 300)) : id === avantRecu ? 1 - CSS(lin(k, 0, 300)) : 0
        g.save()
        if (clair > 0) { g.globalAlpha = clair; g.fillStyle = TEXTE; g.beginPath(); g.roundRect(G0, y, G1 - G0, hl, Math.min(8, hl * 0.2)); g.fill(); g.globalAlpha = 1 }
        const encre = clair > 0.5 ? ENCRE : TEXTE, poids = clair > 0.5 ? 650 : 400, base = (px) => m + px * 0.36
        let x = G0 + saut; const px1 = fl * 0.75, w1 = px1 * 1.4
        g.fillStyle = encre; g.globalAlpha = 0.6; g.font = fonte(px1, SANS, poids); g.textAlign = 'right'; g.fillText(String((k < RETARD_TRI + GLISSE / 2 ? avant : ici_).rang.get(id) + 1), x + w1, base(px1)); g.globalAlpha = 1
        x += w1 + saut
        const im = drapeaux.get(code(c)), fd = fl * 1.15, ld = fd * 1.25, hd = fd * 0.94
        if (im) g.drawImage(im, x, m - hd / 2, ld, hd)
        x += ld + saut
        g.font = fonte(fl, SANS, poids); g.textAlign = 'left'; let nom = c.pays; if (g.measureText(nom).width > 11 * vw) { while (nom.length > 2 && g.measureText(`${nom}…`).width > 11 * vw) nom = nom.slice(0, -1); nom = `${nom.trimEnd()}…` }
        g.fillText(nom, x, base(fl)); x += 11 * vw + saut
        const pt = fl * 1.25, wt = pt * 2.6, xb = x, lb = (G1 - saut - wt - saut - xb) / 24, hb = hl * 0.4
        const coeurs = (l, z) => { const q = parCoeur(z), tout = Math.min(24, Math.ceil(l.total / q)), j = Math.min(tout, Math.ceil(l.jury / q)); return [j, tout - j] }
        const [ja, pa] = coeurs(a, avant), [jb, pb] = coeurs(b, ici_), nj = ja + (jb - ja) * larg, np = pa + (pb - pa) * larg
        const bande = (x0, n0, couleur) => { const l = n0 * lb; if (l < 1) return; const q = Math.max(1, Math.round(l / hb)), p = l / q; g.fillStyle = couleur; for (let i = 0; i < q; i++) { g.save(); g.translate(x0 + i * p, m - hb / 2); g.scale(p / 100, hb / 100); g.fill(motif); g.restore() } }
        bande(xb, nj, JURY); bande(xb + nj * lb, np, clair > 0.5 ? '#d9a21a' : OR)
        g.fillStyle = encre; g.font = fonte(pt, SANS, 300); g.fontVariantNumeric = 'tabular-nums'; g.letterSpacing = `${-0.04 * pt}px`; g.textAlign = 'right'
        g.fillText(String(compte(k, a.total, b.total, recu === id || e.jury ? 250 : 0, 900)), G1 - saut, base(pt)); g.letterSpacing = '0px'
        g.restore()
      }
    })
  }
  // ---- à droite : le jury, puis chaque pays
  const DX = (D0 + D1) / 2, DL = D1 - D0
  function panneauJury(k) {
    const px = Math.min(9.4 * vh, 5.2 * vw), pl = 41.6, hLi = pl * 1.5 + 0.4 * vh, total = px * 1.04 + 2 * vh + 5 * hLi + 4 * 6.4, a = lin(k, 0, 250), l = Math.min(DL, 26 * vw), x0 = DX - l / 2
    let y = H / 2 - total / 2
    ecrire('Le jury a parlé', DX, y + px * 0.52, Math.min(px, (px * DL) / large('Le jury a parlé', px)), { a }); y += px * 1.04 + 2 * vh
    top.forEach((c, i) => {
      const u = VIF((k - (top.length - 1 - i) * 450) / 550), m = y + hLi / 2, dx = 48 * (1 - u)
      if (u > 0) {
        const al = a * u, x = x0 + 12.8 + dx
        ecrire(String(i + 1), x + 22.4, m, pl, { f: SANS, poids: 300, c: '#b9aea9', al: 'right', a: al, trou: false })
        drapeau(c.id, x + 22.4 + 11.2, m, pl, al)
        const xn = x + 22.4 + 22.4 + pl * 1.25, ln = l - 25.6 - 22.4 - 33.6 - pl * 1.25 - pl * 1.6, lm = large(c.pays, pl, SANS), pn = Math.min(pl, (pl * ln) / lm)
        ecrire(c.pays, xn, m, pn, { f: SANS, al: 'left', a: al, trou: false })
        ecrire(String(jury.get(c.id)), x0 + l - 12.8 + dx, m, pl, { f: SANS, poids: 300, c: JURY, al: 'right', a: al, trou: false })
        trouLigne(x, m, l - 25.6, pl * 1.05, al)
      }
      y += hLi + 6.4
    })
  }
  function gensDouze(gens, x, y, large_, k, retard) {                                // Donneurs.svelte ; `y` : le haut ; rend sa hauteur
    const n = gens.length; if (!n) return 0
    const parLigne = n <= 5 ? n : Math.ceil(n / 2), t = Math.min((n <= 3 ? 14 : n <= 5 ? 11.5 : 9) * vh, (large_ / parLigne / 1.12) * vw), lettres = Math.max(4, ...gens.map((g) => g.prenom.length)), f = Math.min(2.7 * vh, (large_ / parLigne / (lettres * 0.56 + 1)) * vw)
    const lignes = Math.ceil(n / parLigne), hLi = t + f * 1.35, col = Math.max(t * 1.1, ...gens.map((g) => large(g.prenom, f, SANS) + 0.7 * f)), y0 = y + 1.4 * vh
    const poserA = (r) => { const u = (k - r) / 600; return u <= 0 ? null : u < 0.6 ? { a: CHOC(u / 0.6), e: 0.5 + 0.6 * CHOC(u / 0.6) } : { a: 1, e: 1.1 - 0.1 * CHOC((u - 0.6) / 0.4) } }
    gens.forEach((g0, i) => {
      const r = Math.floor(i / parLigne), dans = Math.min(parLigne, n - r * parLigne), cx = x + ((i % parLigne) - (parLigne - 1) / 2) * col, cy = y0 + r * (hLi + 0.6 * vh), z = poserA(retard + Math.min(i * 130, 700))
      if (!z || !dans) return
      const my = cy + hLi / 2
      poser((g) => { g.save(); g.translate(cx, my); g.scale(z.e, z.e); g.translate(-cx, -my); coeurPhoto(g, portraits.get(g0.id), g0.prenom, g0.jury, cx, cy + t / 2, t, t, z.a); g.globalAlpha *= z.a; g.font = fonte(f, SANS); g.fillStyle = TEXTE; g.textAlign = 'center'; g.fillText(g0.prenom, cx, cy + t + f * 1.02); g.restore() })
      trous.push({ g: cx - t / 2, d: cx + t / 2, h: cy, b: cy + t, o: z.a, rond: true }); trouLigne(cx - large(g0.prenom, f, SANS) / 2, cy + t + f * 0.68, large(g0.prenom, f, SANS), f, z.a)
    })
    const bas = y0 + lignes * hLi + (lignes - 1) * 0.6 * vh, z = poserA(retard)
    if (z) ecrire(`${n > 1 ? 'lui ont donné' : 'lui a donné'} 12 points`, x, bas + 32 * 0.75, Math.min(32, 3 * vh), { f: SANS, c: OR, a: z.a, e: z.e })
    return 1.4 * vh + (bas - y0) + 32 * 1.5
  }
  const hauteurDouze = (n, large_, lettres) => { if (!n) return 0; const p = n <= 5 ? n : Math.ceil(n / 2), t = Math.min((n <= 3 ? 14 : n <= 5 ? 11.5 : 9) * vh, (large_ / p / 1.12) * vw), f = Math.min(2.7 * vh, (large_ / p / (lettres * 0.56 + 1)) * vw), l = Math.ceil(n / p); return 1.4 * vh + l * (t + f * 1.35) + (l - 1) * 0.6 * vh + 48 }
  function panneauPays(k, id) {
    const c = chansons.get(id), gens = donneurs(id), a = lin(k, 0, 200), pn = Math.min(12 * vh, (58 * vw) / Math.max(8, c.pays.length)), art = `${c.artiste || ''}${c.titre ? ` – ${c.titre}` : ''}`, pa = 27.2
    const pt = (gens.length > 5 ? 18 : gens.length ? 22 : 29) * vh, ht = pt * (gens.length ? 1 : 1.08), pad = 36.8, avant = jury.get(id), plus = publicc.get(id)
    const total = pn * 1.04 + (art ? pa * 1.5 : 0) + ht + pad * 1.5 + hauteurDouze(gens.length, 34, Math.max(4, ...gens.map((g) => g.prenom.length)))
    let y = H / 2 - total / 2
    const lm = large(c.pays, pn); ecrire(c.pays, DX, y + pn * 0.52, lm > DL * 1.04 ? (pn * DL * 1.04) / lm : pn, { a }); y += pn * 1.04
    if (art) { let m = art; while (m.length > 4 && large(m, pa, SANS) > DL) m = `${m.replace(/…$/, '').slice(0, -1).trimEnd()}…`; ecrire(m, DX, y + pa * 0.75, pa, { f: SANS, c: DOUX, a }); y += pa * 1.5 }
    ecrire(String(compte(k, avant, avant + plus, 450, 1000)), DX, y + ht / 2, pt, { a, chiffres: true }); y += ht
    morceaux([...(avecJury ? [[`${avant} du jury`, JURY], [' + ', TEXTE]] : []), [`${plus} du public`, OR]], DX, y + pad * 0.75, pad, { a }); y += pad * 1.5
    gensDouze(gens, DX, y, 34, k, 1200)
  }

  // ---- le dernier pays (DernierVote.svelte)
  function repere(id, p, bas, droite, avantMot, a = 1) {
    const px = 4.2 * vh, c = chansons.get(id), pad = 1.3 * vw, trou = 0.7 * vw, y = H - (bas / 100) * H, h = px * 1.3 + 1.2 * vh, lm = avantMot ? large(avantMot, px, SANS) + trou : 0, ln = large(c.pays, px, SANS), lp = large(String(p), px, SANS, 700), l = 2 * pad + lm + px * 1.35 * 1.25 + trou + ln + trou + lp, x = droite ? W - 3.4 * vw - l : 3.4 * vw
    poser((g) => { g.save(); g.globalAlpha *= a; g.fillStyle = 'rgba(18,6,15,.9)'; g.beginPath(); g.roundRect(x, y - h / 2, l, h, h / 2); g.fill(); g.restore() })
    let X = x + pad
    if (avantMot) { ecrire(avantMot, X, y, px, { f: SANS, c: '#ff8fc4', al: 'left', a, trou: false }); X += lm }
    X += drapeau(id, X, y, px * 1.2, a) + trou
    ecrire(c.pays, X, y, px, { f: SANS, al: 'left', a, trou: false }); X += ln + trou
    ecrire(String(p), X, y, px, { f: SANS, poids: 700, al: 'left', a, trou: false })
  }
  const placeRepere = (id) => (100 * (Math.min(rangee(totaux[id]), rangee(ligneOr) - 1) + 0.5)) / GH
  const prochainA = (u) => { if (u < vote.entree || u >= vote.fin) return null; const p = Math.round(vote.points(u)); return rangsAutres.slice(1).filter((id) => totaux[id] > p).at(-1) ?? null }
  let glisse = null                                                                    // le repère du prochain pays monte en 0,32 s
  function montee(t) {
    const u = t - T0, ps = 43.2, taille = (m) => Math.min(11 * vh, 6.4 * vw, (96 / Math.max(8, m.length)) * vw)
    if (u < vote.fin) {
      if (tete !== null) repere(tete, ligneOr, (100 * (rangee(ligneOr) + 0.5)) / GH, false)
      const id = prochainA(u)
      if (id !== null) { const vers = placeRepere(id); if (!glisse || t < glisse.a || t - glisse.vu > 200) glisse = { de: vers, vers, a: t }; else if (glisse.vers !== vers) glisse = { de: glisse.ou, vers, a: t }; glisse.ou = glisse.de + (glisse.vers - glisse.de) * GLISSADE((t - glisse.a) / 320); glisse.vu = t; repere(id, totaux[id], glisse.ou, true, 'à dépasser') }
      if (u < vote.entree) { const p = taille('Les pays en lice'), h = p * 1.04 + ps * 1.5; ecrire('Les pays en lice', W / 2, H / 2 - h / 2 + p * 0.52, p); ecrire('Il reste un pays à appeler.', W / 2, H / 2 + h / 2 - ps * 0.75, ps, { f: SANS }); return }
      const c = chansons.get(dernier), p = taille(c.pays), n = 21 * vh, h = p * 1.04 + n + ps * 1.5, points = Math.round(vote.points(u)), manque = pourGagner(points, ligneOr ?? -Infinity); let y = 24.5 * vh - h / 2
      ecrire(c.pays, W / 2, y + p * 0.52, p); y += p * 1.04
      ecrire(String(points), W / 2, y + n / 2, n, { chiffres: true }); y += n
      morceaux(manque > 0 ? [['encore ', TEXTE], [String(manque), OR, 700], [' pour gagner', TEXTE]] : [['en tête !', OR]], W / 2, y + ps * 0.75, ps)
      return
    }
    const k = u - vote.fin, c = chansons.get(gagnant), p = Math.min(20 * vh, 10 * vw, (118 / Math.max(8, c.pays.length)) * vw), ecart = ligneOr === null ? 0 : avance(totaux[dernier], ligneOr), egal = ligneOr !== null && totaux[dernier] === ligneOr, gens = gagnant === dernier ? donneurs(dernier) : []
    const autre = gagnant === dernier && ecart > 0 ? `+ ${ecart} ${ecart > 1 ? 'points' : 'point'} d'avance` : egal ? 'à égalité de points' : ''
    const hd = hauteurDouze(gens.length, 60, Math.max(4, ...gens.map((g) => g.prenom.length))), h = p * 1.04 + ps * 1.5 * (autre ? 2 : 1) + hd, b = k < 4250 ? k % 850 / 850 : 1
    let y = H / 2 - h / 2
    ecrire(c.pays, W / 2, y + p * 0.52, p, { e: 1.07 - 0.07 * (b < 0.6 ? VIF(b / 0.6) : 1) }); y += p * 1.04
    ecrire(`remporte la soirée avec ${totaux[gagnant]} points`, W / 2, y + ps * 0.75, ps, { f: SANS, c: OR }); y += ps * 1.5
    if (autre) { ecrire(autre, W / 2, y + ps * 0.75, ps, { f: SANS }); y += ps * 1.5 }
    gensDouze(gens, W / 2, y, 60, k, 600)
  }
  function podium(k) {
    d.classement.slice(0, 3).forEach((l, r) => {
      const m = MARCHES[r], u = VIF((k - (m.dans + 0.3) * 1000) / 500), c = chansons.get(l.chanson); if (u <= 0 || !c) return
      const p0 = r ? Math.min(7.4 * vh, 4 * vw) : Math.min(9.4 * vh, 5 * vw), lm = large(c.pays, p0), p = lm > 23 * vw ? (p0 * 23 * vw * 0.98) / lm : p0, pp = 41.6, bas = H * m.haut - 3.6 * vh + 8 * vh * (1 - u), x = m.x * W
      ecrire(`${totaux[l.chanson]} points`, x, bas - pp * 0.75, pp, { f: SANS, c: r ? TEXTE : OR, a: u }); ecrire(c.pays, x, bas - pp * 1.5 - (p * 1.15) / 2, p, { a: u })
    })
  }

  const fin = rep.fin * 1000
  function dessiner(g, t, L, HH) {
    const s = Math.min(t, fin - 1) / 1000, ms = s * 1000
    liste = []; trous = []
    if (s < rep.jury + 0.35) stop(ms, 1 - lin(ms, rep.jury * 1000, rep.jury * 1000 + 350))
    if (s >= rep.jury && s < rep.revelation) {
      let n = 0; while (n < pas.length && pas[n].debut <= ms) n++
      if (n) { tableau(ms, n); const e = pas[n - 1]; if (e.jury) panneauJury(ms - e.debut); else panneauPays(ms - e.debut, e.chanson) }
    } else if (s >= rep.revelation && ms < T0) {
      poser((q) => { q.save(); q.font = fonte(28.8, SANS, 500); q.fillStyle = '#fff'; q.textAlign = 'center'; q.shadowColor = '#000'; q.shadowBlur = 14; for (let i = 0; i < 3; i++) q.fillText('La révélation dans…', W / 2, 2.5 * vh + 32); q.restore() })
    } else if (ms >= T0 && s < rep.podium) montee(ms)
    else if (s >= rep.podium) podium(ms - rep.podium * 1000)
    const o = decor(s); vuA = s
    if (o.rebours !== undefined) champRebours(champ, o.rebours, o.h); else champTrame(champ, o.h, { ...o, trous: trousFinis() })
    peindre(champ)
    g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high'
    g.drawImage(toile, 0, 0, L, HH)
    g.setTransform(L / W, 0, 0, HH / H, 0, 0)
    for (const f of liste) f(g)
    // le voile blanc après le 0
    const v = (ms - T0) / 600
    if (v > 0 && v < 1) { g.globalAlpha = v < 0.25 ? 2 * v : 0.5 * (1 - (v - 0.25) / 0.75); g.fillStyle = '#fff'; g.fillRect(0, 0, W, H); g.globalAlpha = 1 }
    g.setTransform(1, 0, 0, 1, 0, 0)
  }
  return { duree: fin, dessiner }
}
/** Les polices de cet écran, avant la première image. */
export const policesCoeurs = () => Promise.all(['400 100px Gloock', '40px "Permanent Marker"', '300 40px "Inter Variable"', '400 40px "Inter Variable"', '650 40px "Inter Variable"', '700 40px "Inter Variable"'].map((f) => document.fonts.load(f, 'LE SALON, euh… Aéèàçïž0–+').catch(() => {})))
