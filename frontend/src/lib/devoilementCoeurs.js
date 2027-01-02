// 1.85 (demande du propriétaire du 02/01/2027) : « Cœurs » et les dix-huit décors dessinés ; avant, ces décors se jouaient seulement en direct.
// 1.70 (demande du propriétaire du 30/12/2026) : tout le dévoilement dessiné sur un canvas, à l'heure voulue, pour en faire une
// vidéo avant de le lancer (filmDevoilement.js). En direct, le même écran est fait de Fond.svelte (le décor), Devoilement.svelte (tableau, pays,
// podium), StopVote.svelte et DernierVote.svelte : mêmes places, mêmes tailles, mêmes temps. Un changement là-bas est à refaire ici.
// Tout ne dépend que de `t` (ms sur la musique) ; seule la hauteur du drapeau de la remontée suit l'image d'avant (`niveau`).
import '@fontsource/permanent-marker/latin-400.css'
import { aVif, C, contourDe, E, ID, enMonde, sous, variables } from './habillage.js'
import { creerPeintre, ornement, remontee } from './decors.js'
import { adoucir, ATTENTE, champRebours, champTrame, DORE, DRAPEAU, GH, hautDrapeau, MARCHE_L, marcheDe, MARCHES, MOTIF_SVG, nouveauChamp, PLEIN, rangeeDe, rangeesDe, rCase, ROSES, uCase, VAGUES, vague } from './coeurs.js'
import { bandes, departsOndes, etatFond, heureDuStop, planFond, sceneCoeurs, tissu } from './fond.js'
import { lireJuste } from './drapeauJuste.js'
import { avance, caler, dureeEntree, plan as planMontee, pourGagner, premier } from './dernier.js'
import { coeurPhoto } from './sceneHymne.js'
import { creerFilmRemontee, ornements } from './filmRemontee.js'
import { placeStop } from './placeStop.js'
import { courbe } from './svgToile.js'

const W = 1920, H = 1080, vh = H / 100, vw = W / 100
const SANS = '"Inter Variable", Inter, system-ui, sans-serif', FEUTRE = '"Permanent Marker", "Segoe Print", cursive'
const RETARD_TRI = 1300, GLISSE = 900, COMPTE = 6000
const borne = (x) => Math.min(1, Math.max(0, x))
const lin = (t, a, b) => borne((t - a) / (b - a))
const sortie = (u) => 1 - (1 - borne(u)) ** 3                                       // cubicOut
const entreSortie = (u) => (u < 0.5 ? 4 * u ** 3 : 1 - (-2 * u + 2) ** 3 / 2)       // cubicInOut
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

/** Le tracé qui compte les points du tableau (decors.js, tuilePoints), une image par couleur ; `masque` : canvas ou null (le motif). */
function teinter(masque, couleur) { const c = Object.assign(document.createElement('canvas'), { width: masque.width, height: masque.height }), g = c.getContext('2d'); g.drawImage(masque, 0, 0); g.globalCompositeOperation = 'source-in'; g.fillStyle = couleur; g.fillRect(0, 0, c.width, c.height); return c }
/** Une couleur sur la ligne claire du pays appelé : `brightness(0.82) saturate(1.3)`. */
function foncer(c) { const [r, v, b] = [1, 3, 5].map((k) => parseInt(c.slice(k, k + 2), 16) * 0.82), l = 0.213 * r + 0.715 * v + 0.072 * b; return `rgb(${[r, v, b].map((x) => Math.round(Math.min(255, Math.max(0, l + (x - l) * 1.3)))).join(',')})` }

/** `d` : le dévoilement lu, chansons déjà triées et lues (`normaliser`, sans notre pays) ; `code(c)` : le code d'un pays ; `drapeaux` : code →
 * canvas 4:3 ; `grands` : les mêmes, aux dimensions du décor (Fond.svelte) ; `adresses` : adresse → canvas ; `portraits` : id d'invité → image ou null ;
 * `tuile` : ce qui compte les points, en canvas ; `habillage` : { id, donnees } ou null. Rend { duree (ms), dessiner(g, t, L, H), detruire() }. */
export function creerDevoilementCoeurs({ d, code, drapeaux, portraits, grands = new Map(), adresses = new Map(), tuile = null, habillage = null }) {
  const ici = (f) => sous(habillage, f)
  const s = ici(() => creer({ d, code, drapeaux, portraits, grands, adresses, tuile }))
  return { duree: s.duree, dessiner: (...a) => ici(() => s.dessiner(...a)), detruire: () => s.detruire() }
}

function creer({ d, code, drapeaux, portraits, grands, adresses, tuile }) {
  const plan = planFond(d), rep = plan.rep, chansons = new Map(d.chansons.map((c) => [c.id, c])), jures = new Set(d.marche.jures), avecJury = jures.size > 0
  // les couleurs et la police de l'habillage ; dans une édition, les textes ont leur contour et les petites lignes sont grasses et claires (titres.css)
  const monde = enMonde(), { famille, graisse } = E.textes.police, TITRE = `"${famille}", Georgia, serif`, POIDS = graisse, css = ID ? variables(E) : {}, v = E.decor.vif
  const TEXTE = E.textes.texte, DOUX = monde ? TEXTE : E.textes.texte_doux, OR = E.textes.or, ACCENT = monde ? TEXTE : E.textes.accent, JURY = css['--e-jury'] ?? '#ff9cc9', ENCRE = css['--e-encre-recu'] ?? '#1a1210', FEUTRE_C = css['--e-feutre'] ?? '#ff8cc2', CONTOUR = monde ? contourDe(E) : null
  const VIFS = monde && aVif() ? { texte: v.texte, accent: v.texte, feutre: FEUTRE_C, contour: '#ffffff' } : { texte: TEXTE, accent: ACCENT, feutre: FEUTRE_C, contour: CONTOUR }          // « ton-vif »
  const photo = { famille, cadre: E.carte.cadre_jury, contour: CONTOUR }, orne = ornement() ? ornements(ornement(), { couleurs: css, images: adresses }) : null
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
  const genre = monde ? remontee() : '', ligneOr = tete === null ? null : totaux[tete], maxi = Math.max(10, totaux[dernier], ligneOr ?? 0), rangee = (p) => rangeesDe(p, maxi)

  // ---- le décor (Fond.svelte, hors éditions)
  const tissus = new Map(), couleurs = new Map(), petit = Object.assign(document.createElement('canvas'), { width: 96, height: 54 }), gp = petit.getContext('2d', { willReadFrequently: true })
  const drap = (id) => drapeaux.get(code(chansons.get(id) ?? {}))
  function tissuDe(id) {
    if (!tissus.has(id)) { const c = drap(id); if (c) { gp.clearRect(0, 0, 96, 54); gp.drawImage(c, 0, 0, 96, 54); tissus.set(id, tissu(gp.getImageData(0, 0, 96, 54).data, 96, 54)) } else tissus.set(id, bandes(d.bords.drapeaux[id])) }
    return tissus.get(id)
  }
  const sujetDe = (nom, e) => (['rose', 'bleu', 'rouge'].includes(nom) ? { type: 'calme', couleur: couleurDe(nom), propre: nom === 'bleu' ? 0 : 0.7 } : { type: 'drapeau', image: grandDe(nom), force: e.force, teinte: e.teinte, dose: e.dose })
  const bandesDe = new Map()
  function grandDe(id) {                                                                // le vrai drapeau, net ; sans image, les bandes de couleur du serveur
    const c = grands.get(code(chansons.get(id) ?? {})); if (c) return c
    if (!bandesDe.has(id)) { const x = bandes(d.bords.drapeaux[id]), t = Object.assign(document.createElement('canvas'), { width: x.L, height: x.H }), g = t.getContext('2d'), im = g.createImageData(x.L, x.H); for (let i = 0; i < x.L * x.H; i++) { for (let k = 0; k < 3; k++) im.data[i * 4 + k] = x.p[i * 3 + k]; im.data[i * 4 + 3] = 255 } g.putImageData(im, 0, 0); bandesDe.set(id, t) }
    return bandesDe.get(id)
  }
  /** Le décor d'une édition (Fond.svelte, `enMonde`). */
  function decorMonde(s, h, scene, e) {
    if (scene === 'podium') { const k = s - rep.podium; return { h, sujet: { type: 'podium', k, images: d.classement.slice(0, 3).map((l) => grandDe(l.chanson)) }, prec: { sujet: { ...sujetDe(e.vers, e), fete: true }, trous: [] }, part: k / 0.7, vif: true } }
    if (scene === 'remontee' && genre) return { h, sujet: { type: 'calme', bas: 0.82 }, prec: { sujet: { type: 'rebours', t: 5.99, calme: false }, trous: [] }, part: (s - rep.revelation - 6) / 0.6 }
    return { h, vif: scene === 'stop', plus: scene === 'stop' ? placeStop(E.decor.nom).trous : [], sujet: { ...sujetDe(e.vers, e), fete: scene === 'victoire' }, prec: e.passage < 1 ? { sujet: sujetDe(e.de, { ...e, dose: 0 }) } : null, part: e.passage }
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
    if (monde) return decorMonde(s, h, scene, e)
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
  const sansDe = (f, p) => (f === TITRE ? p ?? POIDS : f === SANS && monde ? 600 : p ?? 400)
  const fonte = (px, f = TITRE, poids) => `${poids ?? (f === TITRE ? POIDS : 400)} ${px}px ${f}`
  const large = (mot, px, f = TITRE, poids) => { mes.font = fonte(px, f, poids ?? sansDe(f)); return mes.measureText(mot).width }
  const poser = (f) => liste.push(f)
  /** Une ligne de texte centrée en hauteur sur `y` ; `trou` : la place qu'elle prend dans le décor. */
  function ecrire(mot, x, y, px, { f = TITRE, poids, c = TEXTE, al = 'center', a = 1, e = 1, trou = true, chiffres = false, maigre = false, contour = CONTOUR } = {}) {
    if (a <= 0 || !mot) return 0
    poids = maigre ? 400 : sansDe(f, poids)
    const cel = chiffres ? celluleDe(f, poids) * px : 0, l = cel ? cel * mot.length : large(mot, px, f, poids)
    poser((g) => { g.save(); g.globalAlpha *= a; g.translate(x, y); g.scale(e, e); g.font = fonte(px, f, poids); g.fillStyle = c; g.textAlign = al; g.textBaseline = 'alphabetic'; const m = g.measureText('Hx'), b = (m.fontBoundingBoxAscent - m.fontBoundingBoxDescent) / 2; if (cel) { g.textAlign = 'center'; const de = al === 'left' ? 0 : al === 'right' ? -l : -l / 2; [...mot].forEach((x, i) => cerner(g, x, de + (i + 0.5) * cel, b, px, contour)); [...mot].forEach((x, i) => g.fillText(x, de + (i + 0.5) * cel, b)) } else { cerner(g, mot, 0, b, px, contour); g.fillText(mot, 0, b) } g.restore() })
    if (trou) trouLigne(al === 'center' ? x - l / 2 : al === 'right' ? x - l : x, y, l, px * (f === TITRE ? 1.26 : 1.02), a)
    return l
  }
  // « tabular-nums » n'existe pas sur un canvas : la largeur d'un chiffre (en em) est lue dans la page, et chaque chiffre est posé dans sa case
  const cellules = new Map()
  function celluleDe(f, poids) {
    const cle = f + poids; if (cellules.has(cle)) return cellules.get(cle)
    const e = document.createElement('span'), l = (m) => { e.textContent = m; return e.getBoundingClientRect().width / 2000 }
    e.style.cssText = `position:fixed;left:-9999px;top:0;visibility:hidden;white-space:pre;font:${fonte(200, f, poids)};font-variant-numeric:tabular-nums`; document.body.append(e)
    const un = l('1111111111'), huit = l('8888888888'); e.remove()
    cellules.set(cle, Math.abs(un - huit) < 0.002 && Math.abs(large('1', 1000, f, poids) / 1000 - un) > 0.002 ? un : 0); return cellules.get(cle)
  }
  /** Le contour d'un texte d'une édition : le halo de titres.css (0,074 em, à peine flou). */
  const cerner = (g, mot, x, y, px, c) => { if (!c) return; g.lineJoin = 'round'; g.lineWidth = px * 0.162; g.strokeStyle = c; g.strokeText(mot, x, y) }
  const trouLigne = (x, y, l, h, a = 1) => trous.push({ g: x, d: x + l, h: y - h / 2, b: y + h / 2, o: a })
  /** Des morceaux de couleurs différentes sur une même ligne, centrée. */
  function morceaux(liste_, x, y, px, { f = SANS, poids, a = 1 } = {}) {
    const l = liste_.map(([m, , p]) => large(m, px, f, sansDe(f, p ?? poids))), tout = l.reduce((p, q) => p + q, 0); let X = x - tout / 2
    if (CONTOUR) { let Z = X; liste_.forEach(([m, , p], i) => { const x0 = Z; poser((g) => { g.save(); g.globalAlpha *= a; g.font = fonte(px, f, sansDe(f, p ?? poids)); g.textAlign = 'left'; g.textBaseline = 'alphabetic'; const b = g.measureText('Hx'); cerner(g, m, x0, y + (b.fontBoundingBoxAscent - b.fontBoundingBoxDescent) / 2, px, CONTOUR); g.restore() }); Z += l[i] }) }       // tous les contours d'abord
    liste_.forEach(([m, c, p], i) => { ecrire(m, X, y, px, { f, poids: p ?? poids, c, al: 'left', a, trou: false, contour: null }); X += l[i] })
    if (a > 0) trouLigne(x - tout / 2, y, tout, px * 1.05, a)
  }
  const drapeau = (id, x, y, px, a = 1) => { const im = drap(id), l = px * 1.25, h = px * 0.94; if (im && a > 0) poser((g) => { g.save(); g.globalAlpha *= a; g.beginPath(); g.roundRect(x, y - h / 2, l, h, 2); g.clip(); g.drawImage(im, x, y - h / 2, l, h); g.restore() }); return l }
  // les trous comme Trame.svelte : deux lignes qui se suivent ne laissent pas de jour entre elles
  function trousFinis() {
    const ponts = []
    for (const a of trous) for (const b of trous) { if (monde && (a.droit || b.droit || a.rond || b.rond)) continue; const vide = b.h - a.b, g = Math.max(a.g, b.g), dd = Math.min(a.d, b.d); if (a !== b && vide > 0 && vide < 56 && dd > g) ponts.push({ g, d: dd, h: a.b, b: b.h, o: Math.min(a.o, b.o) }) }
    return [...trous, ...ponts].map((r) => ({ x: r.g / W, y: r.h / H, l: (r.d - r.g) / W, h: (r.b - r.h) / H, serre: !r.droit && !r.rond, droit: monde || !!r.droit, rond: !!r.rond, plein: monde && !!r.rond, o: r.droit || r.rond ? r.o : Math.min(1, r.o * 2.2) }))
  }

  /** « Europe, euh… LE SALON, Stop voting now! » : `t` ms depuis le début ; `a` : l'écran s'efface. */
  function stop(t, a) {
    const { texte, accent, feutre, contour } = VIFS, debutListe = liste.length, debutTrous = trous.length
    const tailles = [9.4 * vh, 13 * vh, 23 * vh, 13 * vh, 3.4 * vh], marges = [0, 1.2 * vh, 1.2 * vh, 0, 3.5 * vh], hauteurs = tailles.map((x) => x * 0.98), total = hauteurs.reduce((p, q, i) => p + q + marges[i], 0), ys = []
    let y = H / 2 - total / 2
    hauteurs.forEach((h, i) => { y += marges[i]; ys.push(y + h / 2); y += h })
    const choc = (debut) => { const u = (t - debut) / 500; return u <= 0 ? null : { a: a * CHOC(u), e: 1.7 - 0.7 * CHOC(u) } }
    const mot = (m, x, yy, px, debut, o = {}) => { const k = choc(debut); if (k) ecrire(m, x, yy, px, { c: texte, contour, ...o, a: k.a * (o.a ?? 1), e: k.e }) }
    const lE = large('Europe,', tailles[0]); mot('Europe,', W / 2, ys[0], tailles[0], 300, { a: 1 - 0.6 * CSS((t - 1700) / 500) })
    const barre = courbe(0.6, 0, 0.2, 1)((t - 1400) / 400)
    if (barre > 0) poser((g) => { const l = lE * 1.12, h = hauteurs[0], x = W / 2 - l / 2, yy = ys[0] - h / 2; g.save(); g.globalAlpha *= a; g.beginPath(); g.rect(x - 9, yy - h, (l + 18) * barre, h * 3); g.clip(); g.translate(x, yy); g.scale(l / 100, h / 20); const p = new Path2D('M1 13 C 22 5, 40 15, 62 8 S 90 6, 99 11'); g.beginPath(); const q = new Path2D(); q.addPath(p, new DOMMatrix([l / 100, 0, 0, h / 20, 0, 0])); g.scale(100 / l, 20 / h); g.strokeStyle = feutre; g.lineWidth = 1.2 * vh; g.lineCap = 'round'; g.stroke(q); g.restore() })
    const pxS = tailles[1], pxE = pxS * 0.6, l1 = large('euh…', pxE, FEUTRE), l2 = large('LE SALON,', pxS, FEUTRE), saut = pxS * 0.3, x0 = W / 2 - (l1 + saut + l2) / 2
    for (const [m, x, l, px, debut, dy] of [['euh…', x0, l1, pxE, 1950, pxS * 0.12], ['LE SALON,', x0 + l1 + saut, l2, pxS, 2600, 0]]) {
      const k = choc(debut); if (!k) continue
      const X = x + l / 2, Y = ys[1] + dy, c = Math.cos(-4 * Math.PI / 180), n = Math.sin(-4 * Math.PI / 180), rx = X - W / 2, ry = Y - ys[1], px1 = W / 2 + rx * c - ry * n, py1 = ys[1] + rx * n + ry * c
      poser((g) => { g.save(); g.globalAlpha *= k.a; g.translate(px1, py1); g.rotate(-4 * Math.PI / 180); g.scale(k.e, k.e); g.font = fonte(px, FEUTRE); g.fillStyle = feutre; g.textAlign = 'center'; g.textBaseline = 'middle'; cerner(g, m, 0, 0, px, contour); g.fillText(m, 0, 0); g.restore() })
      trouLigne(px1 - l / 2, py1, l, px * 1.2, k.a)
    }
    mot('Stop', W / 2, ys[2], tailles[2], 3400, { c: accent })
    const lv = large('voting', tailles[3]), ln = large('now!', tailles[3]), g0 = tailles[3] * 0.28, xv = W / 2 - (lv + g0 + ln) / 2
    mot('voting', xv + lv / 2, ys[3], tailles[3], 4100); mot('now!', xv + lv + g0 + ln / 2, ys[3], tailles[3], 4800)
    mot(`Les votes sont clos. ${avecJury ? 'Place aux points du jury.' : 'Place aux points.'}`, W / 2, ys[4], tailles[4], 6000, { f: SANS, c: monde ? texte : DOUX })
    // un décor pointu en bas (Düsseldorf) : tout le bloc plus petit et plus haut (placeStop.js)
    const { taille: z, haut: dy } = monde ? placeStop(E.decor.nom) : { taille: 1, haut: 0 }
    if (z < 1) {
      const bloc = liste.splice(debutListe); poser((g) => { g.save(); g.translate(W / 2, H / 2 + dy * H); g.scale(z, z); g.translate(-W / 2, -H / 2); for (const f of bloc) f(g); g.restore() })
      for (const r of trous.slice(debutTrous)) { r.g = W / 2 + (r.g - W / 2) * z; r.d = W / 2 + (r.d - W / 2) * z; r.h = H / 2 + (r.h - H / 2) * z + dy * H; r.b = H / 2 + (r.b - H / 2) * z + dy * H }
    }
  }

  // ---- le tableau, à gauche
  const nb = d.chansons.length, hl = Math.min(46, Math.max(6, (H * 0.9) / nb - 2)), jour = Math.min(4, hl * 0.08), G0 = 10 * vw, DISPO = W - 17 * vw - 4 * vw, G1 = G0 + (DISPO * 1.4) / 2.4, D0 = G1 + 4 * vw, D1 = W - 7 * vw
  const haut = H / 2 - (nb * hl + (nb - 1) * jour) / 2, fl = Math.min(32, Math.max(5, hl * 0.56)), saut = 0.8 * vw, motif = new Path2D(MOTIF_SVG)
  const tuiles = new Map(), tuileDe = (c) => { if (!tuiles.has(c)) tuiles.set(c, teinter(tuile, c)); return tuiles.get(c) }, JURY_F = monde ? foncer(JURY) : JURY, OR_F = monde ? foncer(OR) : '#d9a21a'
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
        const bande = (x0, n0, couleur) => { const l = n0 * lb; if (l < 1) return; const q = Math.max(1, Math.round(l / hb)), p = l / q; g.fillStyle = couleur; if (tuile) { const im = tuileDe(couleur); for (let i = 0; i < q; i++) g.drawImage(im, x0 + i * p, m - hb / 2, p, hb); return } for (let i = 0; i < q; i++) { g.save(); g.translate(x0 + i * p, m - hb / 2); g.scale(p / 100, hb / 100); g.fill(motif); g.restore() } }
        bande(xb, nj, clair > 0.5 ? JURY_F : JURY); bande(xb + nj * lb, np, clair > 0.5 ? OR_F : OR)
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
        ecrire(String(i + 1), x + 22.4, m, pl, { f: SANS, poids: 300, c: monde ? TEXTE : '#b9aea9', al: 'right', a: al, trou: false })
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
      poser((g) => { g.save(); g.translate(cx, my); g.scale(z.e, z.e); g.translate(-cx, -my); const c0 = orne ? t * 0.82 : t; coeurPhoto(g, portraits.get(g0.id), g0.prenom, g0.jury, cx, cy + t / 2, c0, c0, z.a, photo); orne?.dessiner(g, g0.prenom, cx - t / 2, cy, t, k, z.a); g.globalAlpha = z.a; g.font = fonte(f, SANS, sansDe(SANS)); g.fillStyle = TEXTE; g.textAlign = 'center'; cerner(g, g0.prenom, cx, cy + t + f * 1.02, f, CONTOUR); g.fillText(g0.prenom, cx, cy + t + f * 1.02); g.restore() })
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
  const parId = Object.fromEntries(d.chansons.map((c) => [c.id, c])), nbp = d.chansons.length, vite = (d.revelation.entree_ms || 3900) / 3900
  const film = genre ? creerFilmRemontee({ genre, rangs: rangsAutres, parId, totaux, dernier, tete, pasEntree: nbp > 1 ? Math.round(dureeEntree(nbp - 1, 120 * vite, 2500 * vite) / (nbp - 1)) : 0, police: TITRE, couleurs: css, images: adresses, drap, large, fonte, cellule: (f) => celluleDe(f), monter: CHOC, nuit: E.decor.nuit, texte: TEXTE, or: OR }) : null
  function montee(t) {
    const u = t - T0, ps = 43.2, taille = (m) => Math.min(11 * vh, 6.4 * vw, (96 / Math.max(8, m.length)) * vw)
    if (u < vote.fin && film) {
      const points = vote.points(u), entree = u < vote.entree
      film.dessiner({ t: u, entree, ouvert: entree ? 0 : sortie((u - vote.entree) / 450), points, manque: pourGagner(Math.round(points), ligneOr ?? -Infinity) }, { poser, ecrire, morceaux, trou: (r) => trous.push(r) })
      return
    }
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
      const { texte, contour } = VIFS, mot = `${totaux[l.chanson]} points`, plaque = monde && aVif() && !r
      if (plaque) { const lp = large(mot, pp, SANS, 400) + 0.6 * pp; poser((g) => { g.save(); g.globalAlpha *= u; g.fillStyle = '#fff'; g.fillRect(x - lp / 2, bas - pp * 1.1, lp, pp * 1.1); g.restore() }) }
      ecrire(mot, x, bas - pp * 0.55, pp, { f: SANS, maigre: plaque, c: r || plaque ? texte : OR, a: u, contour: plaque ? null : contour }); ecrire(c.pays, x, bas - pp * 1.1 - (p * 1.15) / 2, p, { a: u, c: texte, contour })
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
    if (o.rebours !== undefined) champRebours(champ, o.rebours, o.h); else champTrame(champ, o.h, { ...o, trous: [...(o.plus ?? []), ...trousFinis()] })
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
  return { duree: fin, dessiner, detruire() { film?.detruire(); orne?.detruire() } }
}
/** Les polices de cet écran, avant la première image. */
export const policesCoeurs = () => Promise.all(['400 100px Gloock', '40px "Permanent Marker"', '300 40px "Inter Variable"', '400 40px "Inter Variable"', '650 40px "Inter Variable"', '700 40px "Inter Variable"'].map((f) => document.fonts.load(f, 'LE SALON, euh… Aéèàçïž0–+').catch(() => {})))
