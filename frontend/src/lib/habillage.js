// 1.51 (demande du propriétaire du 26/12/2026) : l'habillage des écrans de la télé, choisi pour chaque soirée. Des données (jamais de
// code) : couleurs, décor, motif, forme des photos, mouvement, police, carte, sachet. `E` est celui qui sert, `C` ses couleurs en
// nombres ; ils changent en direct (`adopter`) : ne jamais en garder une copie au chargement d'un module. Le CSS passe par des
// variables (--e-…), absentes pour « Cœurs » (DEPART), dont l'allure est celle de la 1.50 au pixel près.
const COEUR = 'M50 97C32 79 1 60 1 33C1 14 15 5 27 5C38 5 46 12 50 24C54 12 62 5 73 5C85 5 99 14 99 33C99 60 68 79 50 97Z'
export const DEPART = {
  format: 'douze-points-habillage', version: 2, nom: 'Cœurs', description: '', sources: [],
  motif: { nom: 'cœur', trace: COEUR }, decoupe: { nom: 'cœur', trace: COEUR },
  mouvement: { style: 'vagues', vitesse: 1, creux: 0.15, plein: 1 },
  decor: { nom: 'motif', passage_forme: 'onde', vif: null, nuit: '#0b0a09', clairiere: '#12060f', lumiere: 0.2, attente: ['#ff192d', '#ff2896', '#3ce1d7'], passage: ['#ff145a', '#d71ea0'],
    or: ['#ff9614', '#ffd76e'], fetes: ['#ff2896', '#ff1e32', '#3cdcd7', '#5a5fff', '#ffc43c'], rebours: { fond: '#cc0d17', chiffre: '#fffaf2' } },
  textes: { texte: '#fffaf2', texte_doux: '#e4d8d1', or: '#ffc93c', accent: '#ff5aa8', police: { famille: 'Gloock', graisse: 400 } },
  invites: [['#ff5aa8', '#8a1f6b'], ['#46c9d8', '#1b4f8a'], ['#ffb347', '#b23a2e'], ['#8f7bff', '#3a2a8f'], ['#ff6b6b', '#8a1f3b'], ['#5fd08a', '#17614f'], ['#ffd54a', '#a8541b']],
  carte: { modele: 'photo', detachement: 'lumiere', sortie: 'tombe', arrondi: 2.4, semis: 0.16, cadre_public: ['#fffdf8', '#dfe3ea', '#fffaf2'],
    cadre_jury: ['#ffe9a8', '#ffc93c', '#d99413'], encre: '#1a1210', pointilles: '#fffaf2', lumiere: '#ffc93c' },
  sachet: { matiere: ['#aeb4bd', '#f1f2f5', '#9ea6b1', '#f6f7f9', '#98a0ab'], reflets: ['#ff78c8', '#78c8ff', '#b4ffc8'], encre: '#251a39', lueur: '#ff8ce6' },
}
export const rvb = (c) => [1, 3, 5].map((k) => parseInt(c.slice(k, k + 2), 16))
/** Les points d'un tracé M, L, C, Z (0 à 100). */
export function points(trace) {
  const p = []
  let de = [0, 0]
  for (const [, op, args] of trace.matchAll(/([MLC])([^MLCZ]*)/g)) {
    const n = args.match(/-?[\d.]+/g).map(Number)
    if (op !== 'C') for (let i = 0; i < n.length; i += 2) p.push((de = [n[i], n[i + 1]]))
    else for (let i = 0; i < n.length; i += 6) {
      const [x1, y1, x2, y2, x3, y3] = n.slice(i, i + 6)
      for (let k = 1; k <= 10; k++) {
        const t = k / 10, s = 1 - t, f = (a, b, c, d) => s ** 3 * a + 3 * s * s * t * b + 3 * s * t * t * c + t ** 3 * d
        p.push([f(de[0], x1, x2, x3), f(de[1], y1, y2, y3)])
      }
      de = [x3, y3]
    }
  }
  return p
}
export const decoupeCss = (trace) => `polygon(${points(trace).map(([x, y]) => `${x.toFixed(1)}% ${y.toFixed(1)}%`).join(', ')})`
/** La part du carré que remplit un tracé (formule du lacet). */
export function aire(trace) {
  const p = points(trace)
  return Math.abs(p.reduce((s, [x, y], i) => { const [a, b] = p[(i + 1) % p.length]; return s + x * b - a * y }, 0)) / 20000
}
export let E = DEPART
export let ID = ''                              // '' : Cœurs
export let C = calculer(DEPART)
/** Les codes des pays de la soirée (2021 Rotterdam les pose sur sa carte) ; vide si on ne les connaît pas. */
export let PAYS = []
const suiveurs = new Set()
/** Appelé à chaque changement d'habillage (tracés et polices gardés par un module). */
export const suivre = (f) => { suiveurs.add(f); f(); return () => suiveurs.delete(f) }

function calculer(e) {
  const d = e.decor, l = Math.max(0.2, d.lumiere), rebours = rvb(d.rebours.fond), fort = Math.max(...rebours), attente = d.attente.map(rvb), clairiere = rvb(d.clairiere).map((x) => x / l)
  const c = { attente, clairiere, rebours, passage: d.passage.map(rvb), or: d.or.map(rvb), fetes: d.fetes.map(rvb), nuit: rvb(d.nuit), chiffre: rvb(d.rebours.chiffre), ligne: rvb(e.textes.or),
    // un motif trop fin (une étoile) grossit un peu : les drapeaux et les chiffres restent lisibles de loin
    gros: Math.min(1.4, Math.max(1, Math.sqrt(0.6 / aire(e.motif.trace)))), eclat: rebours.map((x, i) => (x === fort || i === 0 ? 255 : x)), lueur: rebours.map((x) => x / fort),
    allee: attente[1].map((x) => x * 0.55 + 90), douce: clairiere.map((x, i) => x + (attente[1][i] - x) * 0.25), braise: rebours, douze: rvb(e.textes.or),
    vif: d.vif && { nuit: rvb(d.vif.nuit), clairiere: rvb(d.vif.clairiere) } }
  // « Cœurs » : les valeurs exactes de la 1.50
  if (e === DEPART) Object.assign(c, { gros: 1, clairiere: [92, 26, 66], eclat: [255, 13, 23], lueur: [1, 0.05, 0.08], allee: [226, 178, 198], douce: [120, 48, 80], braise: [200, 20, 50], douze: [255, 205, 70] })
  return c
}
// ---- un style prend le monde d'une édition avec ses couleurs à lui. Le monde est dessiné dans ses couleurs d'origine (`E.natif`), et chaque
// couleur est remplacée au moment de peindre : les couleurs d'origine deviennent exactement celles du style, les autres suivent les plus
// proches. Le blanc et le noir ne bougent pas ; les drapeaux non plus (ce sont des images).
let traduire = null, brut = false, CN = null
const nuances = new WeakMap()
function preparerNuance(e) {
  if (nuances.has(e)) { [traduire, CN] = nuances.get(e); return }
  traduire = null; CN = null
  if (e.natif) calculerNuance(e)
  nuances.set(e, [traduire, CN])
}
function calculerNuance(e) {
  const a = { ...e, ...e.natif }, prises = new Set(), paires = [], poser = (x, y) => { if (x && y && !prises.has(x)) { prises.add(x); paires.push([rvb(x), rvb(y)]) } }
  poser('#ffffff', '#ffffff'); poser('#000000', '#000000')
  const p = (o) => [o.decor.nuit, o.decor.clairiere, ...o.decor.attente, ...o.decor.or, ...o.decor.passage, ...o.decor.fetes, o.decor.rebours.fond, o.textes.accent, o.textes.or, ...(a.decor.vif && e.decor.vif ? [o.decor.vif.nuit, o.decor.vif.texte] : [])]
  const de = p(a), vers = p(e); de.forEach((x, i) => poser(x, vers[i]))
  CN = calculer(a); if (!e.decor.vif) CN = { ...CN, vif: null }
  const vus = new Map()
  traduire = (r, v, b) => {
    const cle = (r << 16) | (v << 8) | b; let c = vus.get(cle); if (c) return c
    let s = 0, d = [0, 0, 0]
    for (const [x, y] of paires) { const w = 1 / ((r - x[0]) ** 2 + (v - x[1]) ** 2 + (b - x[2]) ** 2 + 12) ** 1.6; s += w; for (let k = 0; k < 3; k++) d[k] += w * (y[k] - x[k]) }
    c = [r, v, b].map((x, k) => Math.round(Math.min(255, Math.max(0, x + d[k] / s)))); if (vus.size > 30000) vus.clear(); vus.set(cle, c); return c
  }
}
/** Une couleur du monde (« #rrggbb », « rgba(…) » ou [r, v, b]) dans celles du style. Sans style : la même. */
export function nuance(c) {
  if (!traduire || brut) return c
  if (Array.isArray(c)) return traduire(c[0] | 0, c[1] | 0, c[2] | 0)
  if (c[0] === '#') { const [r, v, b] = traduire(...(c.length === 4 ? [1, 2, 3].map((k) => parseInt(c[k] + c[k], 16)) : rvb(c))); return `rgb(${r},${v},${b})` }
  const m = /^rgba?\(\s*([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?/.exec(c); if (!m) return c
  const [r, v, b] = traduire(m[1] | 0, m[2] | 0, m[3] | 0); return `rgba(${r},${v},${b},${m[4] ?? 1})`
}
/** Dessine `f` avec les couleurs d'origine du monde emprunté. */
export function enNatif(f) { if (!CN) return f(); const c = C; C = CN; try { return f() } finally { C = c } }
/** Dessine `f` sans rien traduire (les couleurs des drapeaux). */
export function enVrai(f) { const b = brut; brut = true; try { return f() } finally { brut = b } }
/** Le pinceau d'une toile : toute couleur posée passe par `nuance`. Une toile reprise par un autre habillage redevient normale. */
export function pinceau(toile) {
  const g = toile.getContext('2d')
  for (const k of ['fillStyle', 'strokeStyle', 'createLinearGradient', 'createRadialGradient']) delete g[k]
  if (!traduire) return g
  const P = Object.getPrototypeOf(g)
  for (const k of ['fillStyle', 'strokeStyle']) { const d = Object.getOwnPropertyDescriptor(P, k); Object.defineProperty(g, k, { configurable: true, get: () => d.get.call(g), set: (v) => d.set.call(g, typeof v === 'string' ? nuance(v) : v) }) }
  for (const k of ['createLinearGradient', 'createRadialGradient']) g[k] = (...a) => { const d = P[k].apply(g, a), poser = d.addColorStop.bind(d); d.addColorStop = (p, c) => poser(p, nuance(c)); return d }
  return g
}

// les polices les plus larges : certains titres rétrécissent d'autant
const lumiere = (c) => { const [r, v, b] = c.map((x) => ((x /= 255) <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4)); return 0.2126 * r + 0.7152 * v + 0.0722 * b }
/** 1.67 (choix du propriétaire du 29/12/2026, essai sur Malmö) : plus de cadre sombre derrière les textes d'une édition, chaque lettre est cernée d'une
 * couleur vive à elle : la teinte de ses passages, foncée juste assez pour que tous ses textes s'y détachent (violet pour Malmö). */
export function contourDe(e) {
  const [r, v, b] = rvb(e.decor.passage[0]), M = Math.max(r, v, b), d = M - Math.min(r, v, b)
  const h = d < 8 ? 265 / 360 : (((M === r ? (v - b) / d : M === v ? (b - r) / d + 2 : (r - v) / d + 4) / 6) + 1) % 1
  const textes = [e.textes.texte, e.textes.or, e.textes.accent].map((c) => lumiere(rvb(c)))
  let c, l = 0.5
  do { const f = (n) => { const k = (n + h * 12) % 12; return 255 * (l - 0.86 * Math.min(l, 1 - l) * Math.max(-1, Math.min(k - 3, 9 - k, 1))) }; c = [f(0), f(8), f(4)].map(Math.round); l -= 0.01 } while (l > 0.1 && textes.some((t, i) => (t + 0.05) / (lumiere(c) + 0.05) < (i ? 3.6 : 6.5)))
  return '#' + c.map((x) => x.toString(16).padStart(2, '0')).join('')
}
const LARGES = { Syne: 0.78, Montserrat: 0.88, Cinzel: 0.84, 'Plus Jakarta Sans': 0.9, 'Space Grotesk': 0.92, Lexend: 0.86, Unbounded: 0.7, Rubik: 0.86, 'Red Hat Display': 0.92, 'Inter Tight': 0.92 }
export function variables(e) {
  const g = (c, a = 135) => `linear-gradient(${a}deg, ${c.join(', ')})`, a50 = (c) => c + '55', v = e.decor.vif
  return { '--e-contour': contourDe(e), '--e-texte': e.textes.texte, '--e-doux': e.textes.texte_doux, '--e-or': e.textes.or, '--e-accent': e.textes.accent, '--e-nuit': e.decor.nuit,
    '--e-clairiere': e.decor.clairiere, '--e-police': `"${e.textes.police.famille}"`, '--e-graisse': e.textes.police.graisse, '--e-serre': LARGES[e.textes.police.famille] ?? 1,
    '--e-cadre-public': g(e.carte.cadre_public), '--e-cadre-jury': g(e.carte.cadre_jury), '--e-encre': e.carte.encre, '--e-pointilles': e.carte.pointilles,
    '--e-lumiere': e.carte.lumiere, '--e-arrondi': `${e.carte.arrondi}vh`, '--e-semis': e.carte.semis,
    '--e-sachet': `linear-gradient(115deg, transparent 18%, #ffffff40 30%, transparent 42%), ${g(e.sachet.reflets.map(a50), 160)}, ${g([...e.sachet.matiere, e.sachet.matiere[0]], 100)}`,
    '--e-sachet-encre': e.sachet.encre, '--e-lueur': e.sachet.lueur, '--e-jury': e.decor.nom === 'trainees' && !e.natif ? '#dcecff' : e.textes.accent, '--e-public': e.textes.or, '--e-feutre': v ? v.texte_doux : e.textes.accent, '--e-encre-recu': e.decor.nuit,
    ...(v ? { '--v-nuit': v.nuit, '--v-clairiere': v.clairiere, '--v-texte': v.texte, '--v-doux': v.texte_doux } : {}) }
}
// les polices livrées avec l'appli (licence OFL), chargées seulement si un habillage s'en sert
const POLICES = { Figtree: () => import('@fontsource/figtree/700.css'), Cinzel: () => import('@fontsource/cinzel/700.css'), Montserrat: () => import('@fontsource/montserrat/700.css'), 'Space Grotesk': () => import('@fontsource/space-grotesk/600.css'), 'Plus Jakarta Sans': () => import('@fontsource/plus-jakarta-sans/700.css'),
  'Cormorant Garamond': () => import('@fontsource/cormorant-garamond/700.css'), Syne: () => import('@fontsource/syne/700.css'), Lexend: () => import('@fontsource/lexend/700.css'), Federo: () => import('@fontsource/federo/400.css'), Outfit: () => import('@fontsource/outfit/600.css'), Rubik: () => import('@fontsource/rubik/800.css'), Fredoka: () => import('@fontsource/fredoka/600.css'),
  'Josefin Sans': () => import('@fontsource/josefin-sans/700.css'), Unbounded: () => import('@fontsource/unbounded/700.css'), 'Red Hat Display': () => import('@fontsource/red-hat-display/800.css'),
  'Bodoni Moda': () => import('@fontsource/bodoni-moda/700.css'), 'Barlow Condensed': () => import('@fontsource/barlow-condensed/700.css'), 'Inter Tight': () => import('@fontsource/inter-tight/800.css') }

/** Charge la police d'un habillage (un dessin dans une image l'attend). */
export function police(donnees) {
  const { famille, graisse } = (donnees ?? DEPART).textes.police
  return Promise.resolve(POLICES[famille]?.()).then(() => document.fonts.load(`${graisse} 40px "${famille}"`)).catch(() => {})
}
const calculs = new WeakMap()
function prendre(id, donnees) {
  E = donnees ?? DEPART; ID = donnees ? id : ''
  if (!calculs.has(E)) calculs.set(E, calculer(E))
  C = calculs.get(E); preparerNuance(E)
  for (const f of suiveurs) f()
}
let posees = []
/** Prend un habillage : `id` et ses données (rien : Cœurs). Rend vrai s'il a changé. */
export function adopter(id, donnees) {
  if ((donnees ? id : '') === ID) return false
  prendre(id, donnees)
  if (typeof document !== 'undefined') {
    const s = document.documentElement.style
    for (const k of posees) s.removeProperty(k)
    posees = []
    if (donnees && enMonde()) document.documentElement.dataset.monde = ''; else delete document.documentElement.dataset.monde
    if (donnees) { for (const [k, v] of Object.entries(variables(E))) { s.setProperty(k, v); posees.push(k) } police(donnees) }
  }
  return true
}
/** Dessine `f` dans l'habillage `h` ({ id, donnees } ou null), sans toucher à celui de l'écran : le film de l'ouverture d'une soirée se
 * tourne pendant qu'une autre s'affiche. */
export function sous(h, f) {
  const id = h?.donnees ? h.id : '', codes = PAYS
  PAYS = h?.pays ?? PAYS
  if (id === ID) try { return f() } finally { PAYS = codes }
  const avant = [ID, E]
  prendre(id, h?.donnees)
  try { return f() } finally { PAYS = codes; prendre(avant[0], avant[0] ? avant[1] : null) }
}
/** Un décor qui a son monde à lui (lib/decors.js) : la grille des cœurs et ses vagues n'y servent pas. */
export const enMonde = () => E.decor.nom !== 'motif'
/** Les écrans courts d'un habillage à fond vif (texte sombre sur couleur) : la classe `ton-vif` (titres.css). */
export const aVif = () => !!E.decor.vif
/** Le décor ne marche pas sur cet écran (erreur, trop lent) : retour à « Cœurs », la soirée continue. */
let refuse = null
export function secours(pourquoi) { refuse = ID; console.warn(`Habillage « ${E.nom} » : ${pourquoi} ; retour aux cœurs`); adopter('', null) }
/** L'habillage envoyé par le serveur ({ id, donnees } ou null), sauf s'il vient d'échouer ici. */
export const suivreServeur = (h) => { PAYS = h?.pays ?? []; return suivreId(h) }
const suivreId = (h) => (h && h.id === refuse ? false : adopter(h?.id ?? '', h?.donnees ?? null))
