// 1.11.0 : les sons de la soirée, joués sur la télé seulement (écran du QR code, dévoilement) et sur l'appareil des
// Réglages (« Écouter »). Jamais importé par src/invite/ : les téléphones des invités restent muets (un test le vérifie).
//
// Choix du propriétaire (20/11/2026) : des sons fabriqués par le navigateur (Web Audio : oscillateurs, enveloppes, bruit
// filtré), aucun fichier ni droit ; chacun peut être remplacé par un fichier de l'hôte (Réglages › Dévoilement,
// rangé par le serveur sous /api/sons/<nom>). Avis du conseil 1.11.0 : neuf sons dans une même tonalité (ré majeur),
// un seul AudioContext créé au premier geste, un gain général (volume × muet), des rafales espacées d'au moins
// 90 ms, 6 voix au plus, resume() au retour sur l'onglet. Un fichier qui manque ou ne se lit pas : le son fabriqué,
// sans message.
//
// Emploi : installer() une fois (App.svelte, la régie) ; regler({ sons, volume_sons }) d'après les Réglages ;
// jouer(nom, { points }) ; boucle(nom) / arreter(nom) pour « attente » et « tambour » ; enchainer([...]) pour jouer
// des sons l'un après l'autre sur l'horloge audio (fanfare puis applaudissements) ; ecouter(fn) pour suivre l'état
// (bloqué, muet) ; ecouterSon(nom) pour « Écouter » dans les Réglages ; decoder(octets) pour vérifier un fichier.

export const NOMS = ['attente', 'point', 'douze', 'tambour', 'depasse', 'fanfare', 'applaudissements',
  'ouverture', 'carte', 'hymne', 'jury', 'devoilement', 'chant']
// 1.41.1 : les sons que l'hôte peut remplacer ; les autres (points, tambour, fanfare…) ne servent plus que de secours
export const LIBELLES = {
  attente: "Musique d'attente (écran du QR code)",
  ouverture: "Ouverture du sachet (un invité arrive, carte sur l'écran du QR code)",
  carte: "Musique de la carte (ouverture « tout le monde est là » : faisceaux, zooms, chez nous)",
  chant: '« On veut les notes ! » (avant le dévoilement, en boucle jusqu\'à ton départ)',
  devoilement: 'Musique du dévoilement (de « Stop voting » au podium)',
  hymne: "Hymne d'ouverture (Réglages › Ouverture › L'hymne : ce soir, défilé des drapeaux, invités, 12)",
}
// 1.21 : « carte » se lance et s'arrête comme une boucle (arrêt en fondu à la fin des zooms), mais le fichier de l'hôte
// n'est pas répété ; sans fichier, rien (aucun son fabriqué : choix du propriétaire, « un son que je dépose »)
// 1.40 : le jury a son son (un seul pour le top 5) ; sans fichier de l'hôte, c'est « Douze points » (le leur ou celui de l'appli)
const REPLI = { jury: 'douze' }
const BOUCLES = new Set(['attente', 'tambour', 'carte', 'consignes', 'chant'])
const fichierDe = (nom) => (nom === 'consignes' ? 'attente' : nom)      // 1.54.0 : la même musique, une autre boucle
export const SANS_FABRIQUE = new Set(['carte', 'hymne', 'devoilement'])
const CLE_MUET = 'douze-points:muet'
const ECART = 0.09              // secondes entre deux sons d'une rafale
const VOIX_MAX = 6
const RE = 293.66               // ré 4 : la tonalité de tous les sons fabriqués
const PENTA = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21]       // ré majeur pentatonique, deux octaves
const freq = (demiTons, base = RE) => base * 2 ** (demiTons / 12)

let ctx = null                  // le seul AudioContext, créé au premier geste
let prete = null                // 1.75 : le contexte d'une autre page (emprunter)
let general = null              // gain général : volume × muet × réglage
let installe = false
let actifs = true               // Réglages › « Sons sur la télé »
let volume = 0.7
let muet = lireMuet()
let prochain = 0                // heure audio du prochain son permis (rafales espacées)
const voix = []                 // { fin, arret, boucle }
const fichiers = new Set()      // les sons remplacés par un fichier de l'hôte, pour l'émission jouée
let emission = ''               // 1.75 : l'émission de la soirée à l'écran ; vide : les fichiers de repli
let liste = []                  // la liste du serveur (GET /api/sons)
const sources = new Map()       // nom → { fichier, cle } : le fichier de l'hôte retenu (celui de l'émission, sinon le repli)
const octets = new Map()        // nom → ArrayBuffer téléchargé (décodé une fois le contexte créé)
const tampons = new Map()       // nom → AudioBuffer, ou null si le fichier ne se lit pas
const boucles = new Map()       // nom → { arreter } en cours
const voulues = new Set()       // boucles demandées avant que le son soit permis : lancées au déblocage
const abonnes = new Set()
let bruitBlanc = null

function lireMuet() {
  try { return typeof localStorage !== 'undefined' && localStorage.getItem(CLE_MUET) === '1' } catch { return false }
}

// 1.20 : l'aperçu de la télécommande (#/tele?apercu=1) est muet : aucun son, aucune trace, aucun contexte audio
let silence = false
export function taire() { silence = true; arreterTout() }

function trace(nom) {
  // tests d'écran : la liste des sons demandés (jamais remplie en soirée)
  if (typeof window !== 'undefined' && Array.isArray(window.__DOUZE_POINTS_SONS)) window.__DOUZE_POINTS_SONS.push(nom)
}

// ---------------------------------------------------------------- état, pour le bouton haut-parleur
export function etat() {
  return { actifs, muet, bloque: !ctx || ctx.state !== 'running', volume }
}
function notifier() { const e = etat(); for (const f of abonnes) f(e) }
export function ecouter(fn) { abonnes.add(fn); fn(etat()); return () => abonnes.delete(fn) }

function appliquerGain() {
  if (!general) return
  const v = actifs && !muet ? volume : 0
  general.gain.setTargetAtTime(v, ctx.currentTime, 0.05)
}

export function regler({ sons, volume_sons } = {}) {
  if (typeof sons === 'boolean') actifs = sons
  if (typeof volume_sons === 'number') volume = Math.max(0, Math.min(100, volume_sons)) / 100
  if (!actifs) for (const nom of [...boucles.keys()]) arreterBoucle(nom)
  else relancer()
  appliquerGain()
  notifier()
  chargerFichiers()               // les écrans de la télé relisent la liste des fichiers de l'hôte en s'ouvrant
}

export function basculerMuet() {
  muet = !muet
  try { localStorage.setItem(CLE_MUET, muet ? '1' : '0') } catch { /* stockage fermé : le muet vaut pour la page */ }
  appliquerGain()
  notifier()
  return muet
}

// ---------------------------------------------------------------- le contexte audio
function creer() {
  if (ctx) return ctx
  const Classe = typeof window !== 'undefined' && (window.AudioContext || window.webkitAudioContext)
  if (!Classe && !prete) return null
  try { ctx = prete ?? new Classe() } catch { ctx = null; return null }
  general = ctx.createGain()
  general.gain.value = actifs && !muet ? volume : 0
  general.connect(ctx.destination)
  ctx.onstatechange = () => { if (ctx.state === 'running') relancer(); notifier() }
  for (const nom of octets.keys()) decoderFichier(nom)
  return ctx
}

/** 1.75 : « Montrer l'application » joue les écrans dans un cadre, où l'iPhone refuse le son sans y toucher : la page qui l'entoure prête son
 * contexte, créé dans le geste. Avant tout autre son. */
export function emprunter(contextePrete) { if (contextePrete && !ctx) { prete = contextePrete; creer() } }

/** 1.28 : le contexte audio (créé si besoin) et la sortie générale (volume et muet des Réglages), pour l'hymne
 * d'ouverture, joué hors des sons nommés. null : pas de son (aperçu muet, navigateur sans Web Audio). */
export function contexte() { return silence ? null : creer() }
export function sortieGenerale() { return general }

/** Un geste de l'utilisateur (clic, toucher, touche) : crée le contexte et le relance. */
export function debloquer() {
  if (silence || !creer()) return
  if (ctx.state !== 'running') ctx.resume().then(() => { relancer(); notifier() }).catch(() => {})
  else relancer()
  notifier()
}

function relancer() {
  if (!ctx || ctx.state !== 'running') return
  for (const nom of voulues) if (!boucles.has(nom)) demarrerBoucle(nom)
}

export function installer() {
  if (silence || installe || typeof window === 'undefined') return
  installe = true
  for (const type of ['pointerdown', 'keydown', 'touchend'])
    window.addEventListener(type, debloquer, { capture: true, passive: true })
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && ctx && ctx.state !== 'running') ctx.resume().catch(() => {})
  })
  chargerFichiers()
}

/** Relit la liste des fichiers de l'hôte (après un remplacement dans les Réglages). */
export async function chargerFichiers() {
  try {
    const r = await fetch('/api/sons', { credentials: 'same-origin' })
    if (!r.ok) return
    liste = await r.json()
    choisir()
    await Promise.all([...fichiers].map(telecharger))
  } catch { /* pas de serveur : les sons fabriqués */ }
}

/** 1.75 : la soirée à l'écran change d'émission : ses musiques prennent la place (le fichier de l'émission, sinon le repli). */
export function pourEmission(e) {
  if ((e ?? '') === emission) return Promise.resolve()
  emission = e ?? ''
  choisir()                     // tout de suite, d'après la liste connue : jamais la musique d'une autre émission
  return chargerFichiers()
}

function choisir() {
  const depose = (nom) => liste.find((s) => s.nom === nom && s.fichier)
  for (const nom of NOMS) {
    const s = (emission && depose(`${nom}_${emission}`)) || depose(nom), cle = s ? `${s.nom}@${s.version ?? 0}` : ''
    if (s) fichiers.add(nom); else fichiers.delete(nom)
    if ((sources.get(nom)?.cle ?? '') === cle) continue
    if (s) sources.set(nom, { fichier: s.nom, cle }); else sources.delete(nom)
    octets.delete(nom); tampons.delete(nom)
    if (nom === 'chant') chantAppli = false
    for (const b of [...boucles.keys()]) if (fichierDe(b) === nom) arreterBoucle(b, 0.6)      // elle repart dès que l'autre est lue
  }
  relancer()
}

/** 1.76 : le calage de la musique du sachet pour l'émission à l'écran, relu à chaque arrivée (il a pu changer dans les Réglages). null : les temps
 * de l'appli. Au plus une seconde : l'arrivée n'attend pas le réseau. */
export async function lireReperesSachet() {
  try {
    const r = await fetch('/api/sons', { credentials: 'same-origin', signal: AbortSignal.timeout(1000) })
    if (!r.ok) return null
    const tous = await r.json(), de = (nom) => tous.find((s) => s.nom === nom && s.fichier)
    return ((emission && de(`ouverture_${emission}`)) || de('ouverture'))?.reperes ?? null
  } catch { return null }
}

export function oublier(nom) { octets.delete(nom); tampons.delete(nom) }

async function telecharger(nom) {
  const s = sources.get(nom)
  if (!s || octets.has(nom) || tampons.has(nom)) return
  const encore = () => sources.get(nom)?.cle === s.cle          // l'émission a pu changer pendant la lecture
  try {
    const r = await fetch(`/api/sons/${s.fichier}`, { credentials: 'same-origin' })
    if (!r.ok) throw new Error(String(r.status))
    const lu = await r.arrayBuffer()
    if (!encore()) return
    octets.set(nom, lu)
    if (ctx) decoderFichier(nom)
  } catch { if (encore()) { tampons.set(nom, null); relancer() } }
}

function decoderFichier(nom) {
  const brut = octets.get(nom)
  if (!brut || !ctx) return
  octets.delete(nom)
  const cle = sources.get(nom)?.cle, poser = (b) => { if (sources.get(nom)?.cle === cle) { tampons.set(nom, b); relancer() } }
  ctx.decodeAudioData(brut.slice(0)).then(poser).catch(() => poser(null))
}

/** Réglages : vérifie qu'un fichier se lit avant de l'envoyer (refusé sinon). Rend sa durée en secondes. */
export async function decoder(brut) {
  const Hors = window.OfflineAudioContext || window.webkitOfflineAudioContext
  const c = Hors ? new Hors(1, 1, 44100) : creer()
  if (!c) throw new Error('Ce navigateur ne lit pas les sons.')
  const b = await c.decodeAudioData(brut.slice(0))
  return b.duration
}

// ---------------------------------------------------------------- voix et rafales
function debut() {
  const t = Math.max(ctx.currentTime + 0.01, prochain)
  prochain = t + ECART
  return t
}

function prendreVoix(v) {
  const maintenant = ctx.currentTime
  for (let i = voix.length - 1; i >= 0; i--) if (!voix[i].boucle && voix[i].fin <= maintenant) voix.splice(i, 1)
  while (voix.length >= VOIX_MAX) {
    const i = voix.findIndex((x) => !x.boucle)
    if (i < 0) return false
    const [vieille] = voix.splice(i, 1)
    try { vieille.arret() } catch { /* déjà fini */ }
  }
  voix.push(v)
  return true
}

// 1.21 : calage des sons fabriqués sur le niveau des fichiers de l'hôte (−16 LUFS, mis au niveau par le serveur avec
// ffmpeg) : gain en dB de chaque son fabriqué, mesuré par scripts/mesurer_sons.py (rendu hors ligne dans Chromium,
// mesure loudnorm de ffmpeg) ; tests/test_calage_sons_121.py remesure et échoue au-delà de 1,5 LU d'écart.
export const CALAGE = {
  attente: 15.1, point: 7.6, douze: 4.6, tambour: -0.9, depasse: 21.5, fanfare: 5.5,
  applaudissements: 4.7, ouverture: 9.8, chant: 0.1,
}
const gainCalage = (nom) => (nom && CALAGE[nom] ? 10 ** (CALAGE[nom] / 20) : 1)

// les sons fabriqués calés passent par un limiteur (crête sous −1 dBFS : le calage relève les sons doux, il ne doit
// pas faire saturer leurs pointes) ; absent des faux contextes des tests d'écran : branchement direct
function limiter(c, vers) {
  if (!c.createDynamicsCompressor) return vers
  const l = c.createDynamicsCompressor()
  l.threshold.setValueAtTime(-6, 0)
  l.knee.setValueAtTime(3, 0)
  l.ratio.setValueAtTime(20, 0)
  l.attack.setValueAtTime(0.002, 0)
  l.release.setValueAtTime(0.12, 0)
  l.connect(vers)
  return l
}

function sortie(t, force = false, fabrique = null) {
  // « Écouter » (force) passe à côté du gain général (muet, sons coupés) mais garde le volume réglé.
  // `fabrique` : le nom d'un son fabriqué (pas d'un fichier), calé sur le niveau des fichiers (CALAGE)
  const g = ctx.createGain()
  g.gain.setValueAtTime((force ? volume : 1) * gainCalage(fabrique), t)
  const vers = force ? ctx.destination : general
  g.connect(fabrique ? limiter(ctx, vers) : vers)
  return g
}

function note(dest, t, f, duree, { type = 'sine', niveau = 0.3, attaque = 0.01, detune = 0 } = {}) {
  const o = ctx.createOscillator(), g = ctx.createGain()
  o.type = type
  o.frequency.setValueAtTime(f, t)
  if (detune) o.detune.setValueAtTime(detune, t)
  g.gain.setValueAtTime(0.0001, t)
  g.gain.exponentialRampToValueAtTime(niveau, t + attaque)
  g.gain.exponentialRampToValueAtTime(0.0001, t + duree)
  o.connect(g).connect(dest)
  o.start(t)
  o.stop(t + duree + 0.05)
  return o
}

function bruit() {
  if (bruitBlanc) return bruitBlanc
  const n = ctx.sampleRate * 2
  bruitBlanc = ctx.createBuffer(1, n, ctx.sampleRate)
  const d = bruitBlanc.getChannelData(0)
  for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1
  return bruitBlanc
}

// Un coup de feutre : le frottement de la pointe (souffle entre 1 et 7 kHz, qui suit la vitesse de la main) et son petit
// couinement (une note aiguë qui glisse : +1 vers l'aigu, -1 vers le grave).
// [début en s, durée, sens, force] ; les débuts suivent les animations de StopVote.svelte (1,4 s, 1,95 s, 2,6 s)
const TRAITS_FEUTRE = [
  [1.42, 0.38, 1, 1],
  [1.98, 0.1, 1, 0.6], [2.1, 0.09, -1, 0.55], [2.21, 0.13, 1, 0.6], [2.42, 0.03, -1, 0.5], [2.48, 0.03, -1, 0.5],
  [2.62, 0.08, -1, 0.7], [2.72, 0.07, 1, 0.65], [2.84, 0.09, 1, 0.75], [2.95, 0.08, -1, 0.7], [3.05, 0.09, -1, 0.75],
  [3.15, 0.08, 1, 0.7], [3.25, 0.11, -1, 0.8],
]
function traitDeFeutre(dest, t, duree, sens, force) {
  const fin = t + duree, g = ctx.createGain()
  g.gain.setValueAtTime(0.0001, t)
  g.gain.linearRampToValueAtTime(force, t + Math.min(0.02, duree / 3))
  g.gain.linearRampToValueAtTime(force * 0.65, t + duree * 0.7)
  g.gain.linearRampToValueAtTime(0.0001, fin)
  g.connect(dest)
  const souffle = ctx.createBufferSource(), haut = ctx.createBiquadFilter(), bande = ctx.createBiquadFilter(), gs = ctx.createGain()
  souffle.buffer = bruit()
  haut.type = 'highpass'; haut.frequency.setValueAtTime(1000, t)
  bande.type = 'bandpass'; bande.Q.setValueAtTime(2.2, t)
  bande.frequency.setValueAtTime(sens > 0 ? 2300 : 3600, t)
  bande.frequency.linearRampToValueAtTime(sens > 0 ? 3900 : 2200, fin)
  gs.gain.setValueAtTime(0.9, t)
  souffle.connect(haut).connect(bande).connect(gs).connect(g)
  souffle.start(t, (t * 7.3) % 1.2, duree + 0.05)
  if (duree < 0.06) return                                   // un point : le toc de la pointe, sans couinement
  const f = 1500 + 260 * ((t * 13.7) % 1), o = ctx.createOscillator(), go = ctx.createGain()
  const grain = ctx.createOscillator(), gg = ctx.createGain()   // la pointe accroche et glisse : la note tremble
  grain.frequency.setValueAtTime(47, t)
  gg.gain.setValueAtTime(90, t)
  grain.connect(gg).connect(o.frequency)
  grain.start(t)
  grain.stop(fin + 0.02)
  o.type = 'triangle'
  o.frequency.setValueAtTime(f, t)
  o.frequency.linearRampToValueAtTime(f * (sens > 0 ? 1.45 : 0.72), fin)
  go.gain.setValueAtTime(0.0001, t)
  go.gain.linearRampToValueAtTime(0.3, t + duree * 0.45)
  go.gain.linearRampToValueAtTime(0.1, fin)
  o.connect(go).connect(g)
  o.start(t)
  o.stop(fin + 0.02)
}

// ---------------------------------------------------------------- les sons fabriqués (une seule tonalité : ré)
// Chacun reçoit sa sortie (gain branché sur le gain général) et l'heure de départ ; il rend sa durée.
const FABRIQUES = {
  // 1.42.1 (demande du propriétaire du 23/12/2026) : le feutre indélébile de « Stop voting » (lib/StopVote.svelte) : le trait
  // qui barre « EUROPE, », puis « euh… » et « LE SALON, » écrits à la main. `ecoule` (s) : déjà passé, rien n'est rejoué.
  feutre(dest, t, { ecoule = 0 } = {}) {
    for (const [debutTrait, duree, sens, force] of TRAITS_FEUTRE)
      if (debutTrait >= ecoule - 0.03) traitDeFeutre(dest, t + Math.max(0, debutTrait - ecoule), duree, sens, force)
    return Math.max(0.1, 3.4 - ecoule)
  },
  // 1.21.2 : « carillon » et « tous_la » retirés (demande du propriétaire du 11/12/2026)
  point(dest, t, { points = 1 } = {}) {
    // la hauteur monte avec les points, sur la gamme pentatonique de ré
    const s = PENTA[degre(points)]
    note(dest, t, freq(s + 12), 0.45, { type: 'triangle', niveau: 0.26, attaque: 0.005 })
    note(dest, t, freq(s + 24), 0.25, { niveau: 0.07, attaque: 0.005 })
    return 0.5
  },
  douze(dest, t) {
    // un arpège vif ré – fa# – la – ré, puis l'accord qui brille
    ;[12, 16, 19, 24].forEach((s, i) => note(dest, t + i * 0.07, freq(s), 0.5, { type: 'square', niveau: 0.06, attaque: 0.005 }))
    ;[12, 16, 19, 24, 28].forEach((s) => note(dest, t + 0.3, freq(s), 1.3, { type: 'triangle', niveau: 0.1, attaque: 0.01 }))
    return 1.6
  },
  depasse(dest, t) {
    // un petit glissé vers le haut (la 5 → ré 6)
    const o = ctx.createOscillator(), g = ctx.createGain()
    o.type = 'triangle'
    o.frequency.setValueAtTime(freq(19), t)
    o.frequency.exponentialRampToValueAtTime(freq(24), t + 0.12)
    g.gain.setValueAtTime(0.0001, t)
    g.gain.exponentialRampToValueAtTime(0.2, t + 0.01)
    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.22)
    o.connect(g).connect(dest)
    o.start(t); o.stop(t + 0.25)
    return 0.25
  },
  fanfare(dest, t) {
    // le motif du prélude du Te Deum de Charpentier (domaine public), en ré majeur, joué par des oscillateurs
    // (cuivres : dents de scie filtrées, doublées à l'octave ; timbales ré–la)
    const noire = 0.32
    const motif = [            // [demi-tons depuis ré 4, durée en noires]
      [-5, 0.5], [0, 1], [0, 0.75], [2, 0.25], [4, 0.5], [0, 0.5], [7, 1.5], [4, 0.5],
      [5, 0.5], [7, 0.5], [5, 0.5], [4, 0.5], [2, 1], [0, 2],
    ]
    const filtre = ctx.createBiquadFilter()
    filtre.type = 'lowpass'
    filtre.frequency.setValueAtTime(2600, t)
    filtre.connect(dest)
    let k = t
    for (const [s, d] of motif) {
      const duree = d * noire
      note(filtre, k, freq(s + 12), duree * 0.95, { type: 'sawtooth', niveau: 0.09, attaque: 0.03 })
      note(filtre, k, freq(s), duree * 0.95, { type: 'sawtooth', niveau: 0.05, attaque: 0.03, detune: 6 })
      k += duree
    }
    for (const [quand, f] of [[0, freq(-24)], [noire * 0.5, freq(-17)], [noire * 1.5, freq(-24)], [k - t - noire * 2, freq(-24)]]) {
      const o = ctx.createOscillator(), g = ctx.createGain()
      o.frequency.setValueAtTime(f * 1.5, t + quand)
      o.frequency.exponentialRampToValueAtTime(f, t + quand + 0.08)
      g.gain.setValueAtTime(0.0001, t + quand)
      g.gain.exponentialRampToValueAtTime(0.35, t + quand + 0.01)
      g.gain.exponentialRampToValueAtTime(0.0001, t + quand + 0.7)
      o.connect(g).connect(dest)
      o.start(t + quand); o.stop(t + quand + 0.75)
    }
    return k - t + 0.2
  },
  applaudissements(dest, t) {
    // du bruit modulé : des centaines de claquements brefs, qui montent puis s'éteignent
    const duree = 4.5, sr = ctx.sampleRate, n = Math.floor(sr * duree)
    const b = ctx.createBuffer(1, n, sr), d = b.getChannelData(0)
    for (let c = 0; c < 520; c++) {
      const x = Math.random()
      const ou = Math.floor((x < 0.8 ? x / 0.8 * 0.6 : 0.6 + (x - 0.8) / 0.2 * 0.4) * (n - sr * 0.03))
      const fort = 0.25 + Math.random() * 0.75, long = Math.floor(sr * (0.008 + Math.random() * 0.012))
      for (let i = 0; i < long; i++) d[ou + i] += (Math.random() * 2 - 1) * fort * Math.exp(-i / (long / 4))
    }
    const src = ctx.createBufferSource(), passe = ctx.createBiquadFilter(), g = ctx.createGain()
    src.buffer = b
    passe.type = 'bandpass'; passe.frequency.setValueAtTime(1800, t); passe.Q.setValueAtTime(0.6, t)
    g.gain.setValueAtTime(0.0001, t)
    g.gain.exponentialRampToValueAtTime(0.5, t + 0.4)
    g.gain.setValueAtTime(0.5, t + duree - 1.5)
    g.gain.exponentialRampToValueAtTime(0.0001, t + duree)
    src.connect(passe).connect(g).connect(dest)
    src.start(t); src.stop(t + duree)
    return duree
  },
}

// 1.16 : l'ouverture du sachet. 1.16.1 : calée sur l'animation de lib/Sachet.svelte (13 s, comme la vidéo de
// référence) : souffles du carrousel qui ralentit (0 – 3 s), froissement de l'aluminium et déchirure (3,3 – 3,9 s),
// scintillement qui monte avec les cartes (4 – 4,8 s), nappe pendant qu'elles pivotent (4,5 – 6,5 s), accord de ré
// majeur au retournement (6,6 s), paillettes (7 – 9,8 s). 1.19 : vol vers l'album (9,9 – 11,2 s), « clac » de la carte
// collée (11,25 s), accord du « Bienvenue » (11,3 – 13 s).
// Son original, aucun échantillon.
FABRIQUES.ouverture = function ouverture(dest, t) {
  const souffle = (debut, duree, de, a, niveau) => {
    const src = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain()
    src.buffer = bruit()
    f.type = 'bandpass'; f.Q.setValueAtTime(1.2, t + debut)
    f.frequency.setValueAtTime(de, t + debut)
    f.frequency.exponentialRampToValueAtTime(a, t + debut + duree)
    g.gain.setValueAtTime(0.0001, t + debut)
    g.gain.exponentialRampToValueAtTime(niveau, t + debut + duree * 0.6)
    g.gain.exponentialRampToValueAtTime(0.0001, t + debut + duree)
    src.connect(f).connect(g).connect(dest)
    src.start(t + debut, Math.random() * 0.5); src.stop(t + debut + duree + 0.05)
  }
  ;[[0, 0.45], [0.5, 0.5], [1.05, 0.6], [1.7, 0.75], [2.45, 0.6]].forEach(([d, l], i) =>   // le carrousel qui ralentit
    souffle(d, l, 500, 2400 - i * 250, 0.2 - i * 0.025))
  for (let i = 0; i < 12; i++) {                                      // froissement de l'aluminium
    const k = 3.3 + i * 0.04 + Math.random() * 0.02
    const src = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain()
    src.buffer = bruit()
    f.type = 'highpass'; f.frequency.setValueAtTime(3000 + Math.random() * 3000, t + k)
    g.gain.setValueAtTime(0.0001, t + k)
    g.gain.exponentialRampToValueAtTime(0.18 + Math.random() * 0.1, t + k + 0.004)
    g.gain.exponentialRampToValueAtTime(0.0001, t + k + 0.03)
    src.connect(f).connect(g).connect(dest)
    src.start(t + k, Math.random()); src.stop(t + k + 0.05)
  }
  souffle(3.75, 0.3, 1500, 7000, 0.3)                                 // la déchirure
  ;[0, 2, 4, 7, 9, 12, 14, 16].forEach((s, i) =>                      // le scintillement qui monte avec les cartes
    note(dest, t + 4 + i * 0.1, freq(s + 24), 0.6, { niveau: 0.05, attaque: 0.005 }))
  ;[0, 7, 12].forEach((s) =>                                          // la nappe pendant qu'elles pivotent
    note(dest, t + 4.5, freq(s), 2.1, { type: 'triangle', niveau: 0.035, attaque: 0.6 }))
  ;[0, 4, 7, 12, 16].forEach((s) =>                                   // le retournement : l'accord
    note(dest, t + 6.6, freq(s + 12), 1.8, { type: 'triangle', niveau: 0.09, attaque: 0.02 }))
  note(dest, t + 6.6, freq(-12), 1.5, { niveau: 0.18, attaque: 0.01 })
  for (let i = 0; i < 22; i++)                                        // les paillettes
    note(dest, t + 7 + Math.random() * 2.8, freq(PENTA[Math.floor(Math.random() * PENTA.length)] + 24),
         0.4, { niveau: 0.03, attaque: 0.003 })
  souffle(9.9, 1.3, 600, 4500, 0.22)                                  // 1.19 : le vol vers l'album
  note(dest, t + 11.25, freq(-12), 0.25, { niveau: 0.2, attaque: 0.002 })   // la carte se colle dans sa case
  souffle(11.25, 0.12, 2500, 900, 0.18)
  ;[-12, 0, 4, 7, 11, 14].forEach((s) =>                              // « Bienvenue … »
    note(dest, t + 11.3, freq(s), 1.7, { type: 'triangle', niveau: s < 0 ? 0.12 : 0.06, attaque: 0.04 }))
  return 13
}

function degre(points) {
  return Math.max(0, Math.min(PENTA.length - 1, Math.round(Math.log2(1 + Math.max(0, points)) * 2)))
}

// ---------------------------------------------------------------- jouer
function peutJouer(force) {
  if (!force && (!actifs || muet)) return false
  if (!ctx) creer()
  return !!ctx && ctx.state === 'running'
}

/** Joue un son une fois. options.points : les points d'un pays (« point »). Rend la durée (s), ou 0. */
export function jouer(nom, options = {}) {
  if (silence) return 0
  trace(nom)
  if (!NOMS.includes(nom) || BOUCLES.has(nom) || !peutJouer(options.force)) return 0
  return lancer(nom, options.quand ?? debut(), options)
}

function lancer(nom, t, options = {}) {
  if (REPLI[nom] && !tampons.get(nom)) nom = REPLI[nom]
  const tampon = tampons.get(nom)
  const dest = sortie(t, !!options.force, tampon ? null : nom)
  let duree
  if (tampon) {
    const src = ctx.createBufferSource()
    src.buffer = tampon
    if (nom === 'point') src.playbackRate.setValueAtTime(2 ** (PENTA[degre(options.points ?? 1)] / 12), t)
    src.connect(dest)
    src.start(t)
    duree = tampon.duration / (src.playbackRate.value || 1)
  } else duree = FABRIQUES[nom](dest, t, options)
  prendreVoix({ fin: t + duree, boucle: false, arret: () => dest.disconnect() })
  return duree
}

/** Joue des sons l'un après l'autre, sur l'horloge audio (aucun minuteur) : enchainer(['fanfare', 'applaudissements']). */
export function enchainer(noms) {
  if (silence) return
  noms.forEach(trace)
  if (!peutJouer(false)) return
  let t = debut()
  for (const nom of noms) t += Math.max(0.1, lancer(nom, t)) - 0.15
}

/** Réglages › « Écouter » : joue le son même si les sons de la télé sont coupés (au volume réglé). */
export function ecouterSon(nom) {
  debloquer()
  trace(nom)
  if (!ctx) return 0
  if (nom === 'chant' && !tampons.get('chant')) { chargerChant().then(() => setTimeout(() => { if (tampons.get('chant')) ecouterSon(nom) }, 400)); return 0 }
  const t = debut()
  if (BOUCLES.has(nom)) {
    // un extrait de la boucle : 4 s ; le chant : la batterie et le premier tour des voix
    const b = construireBoucle(nom, t, true), s = nom === 'chant' ? 11 : 4
    if (b) setTimeout(() => b.arreter(), s * 1000)
    return s
  }
  return lancer(nom, t, { force: true, points: 12 })
}

// ---------------------------------------------------------------- les boucles : attente, tambour
// 1.26 : `depuis` (s) : reprendre le fichier à cette position (la musique de la carte après le film qui la portait) ;
// `fondu` (s) à l'arrêt (la musique de la carte s'efface en 1,5 s quand le mode d'emploi arrive)
// `montee` (s) : la boucle arrive en fondu (1.41 : la musique d'attente après le podium)
export function boucle(nom, { depuis = 0, montee = 0 } = {}) {
  if (silence) return
  trace(fichierDe(nom))
  if (!BOUCLES.has(nom)) return
  voulues.add(nom)
  if (!boucles.has(nom) && peutJouer(false)) demarrerBoucle(nom, depuis, montee)
}

/** 1.54.0 (demande du propriétaire du 27/12/2026) : la musique d'attente pendant « Comment ça marche » et « Place à l'émission »
 * (la 1.50 y reprenait celle du générique). L'émission s'ouvre : elle s'efface en 6 s (le son du PC ne doit pas couvrir la télé).
 * Une boucle à part : l'écran du QR code, qui se ferme au même moment, arrête la sienne sans toucher à celle-ci. */
export function consignes(phase) {
  if (phase === 'mode_emploi' || phase === 'depart' || phase === 'bascule')      // 1.58 : le décompte suit le mode d'emploi, sur la même musique
    { if (!voulues.has('consignes')) boucle('consignes', { montee: 0.6 }) }
  else if (voulues.has('consignes')) arreter('consignes', { fondu: phase === 'emission' ? 6 : 0.6 })
}

/** Rend où en était le fichier (s), pour le reprendre là plus tard (`depuis`) ; null si la boucle ne jouait pas. */
export function arreter(nom, { fondu = 0.25 } = {}) {
  voulues.delete(nom)
  const ou = boucles.get(nom)?.position() ?? null
  arreterBoucle(nom, fondu)
  return ou
}

export function arreterTout() {
  taireMusique()
  chantVoulu = false
  for (const nom of [...voulues]) arreter(nom)
}

// ---------------------------------------------------------------- 1.41 : la musique du dévoilement
// Un seul fichier, de « Stop voting » au podium. Le serveur dit où elle doit en être (`auto.musique_ms`) ; ici on la lance à
// cet endroit et on la laisse courir sur l'horloge audio : elle n'est recalée (court fondu) que si elle s'écarte (Suivant,
// Revenir, Pause, page rechargée, son débloqué en retard).
const ECART_MUSIQUE = 0.35      // s : au-delà, on recale (en dessous, l'oreille et le réseau s'en accommodent)
let musique = null              // { src, gain, debut, position, duree }

/** Le fichier est là et se lit : la musique mène le dévoilement (les sons un par un se taisent). */
export function musiquePrete() { return actifs && !!(tampons.get('devoilement') || octets.has('devoilement')) }
/** 1.42 : « Essayer le dévoilement » attend que la musique soit prête à partir (5 s au plus ; sans fichier : tout de suite). */
export async function preparerMusique(e = emission) {
  debloquer()
  await pourEmission(e)
  await chargerFichiers()
  for (let i = 0; i < 50 && fichiers.has('devoilement') && !tampons.has('devoilement'); i++)
    await new Promise((r) => setTimeout(r, 100))
}
export function dureeMusique() { return tampons.get('devoilement')?.duration ?? 0 }
function ouEnEst() { return musique ? musique.position + ctx.currentTime - musique.debut : null }

export function taireMusique(fondu = 0.4) {
  if (!musique) return
  const { src, gain } = musique, t = ctx.currentTime
  musique = null
  gain.gain.cancelScheduledValues(t)
  gain.gain.setValueAtTime(gain.gain.value, t)
  gain.gain.linearRampToValueAtTime(0, t + fondu)
  try { src.stop(t + fondu + 0.05) } catch { /* déjà finie */ }
}

/** La musique doit en être à `ms` maintenant (null : en pause, elle se tait). Appelée à chaque lecture du serveur. */
export function suivreMusique(ms) {
  if (silence) return
  if (ms === null || ms === undefined) { taireMusique(); return }
  const tampon = tampons.get('devoilement')
  if (!tampon || !peutJouer(false)) return
  const voulu = ms / 1000
  if (voulu >= tampon.duration - 0.05) { taireMusique(0.2); return }
  if (musique && Math.abs(ouEnEst() - voulu) <= ECART_MUSIQUE) return
  const recale = !!musique || voulu > 0.5
  taireMusique(0.25)
  trace('devoilement')
  const t = ctx.currentTime + 0.02, src = ctx.createBufferSource(), gain = ctx.createGain()
  src.buffer = tampon
  gain.gain.setValueAtTime(recale ? 0.0001 : 1, t)
  if (recale) gain.gain.linearRampToValueAtTime(1, t + 0.25)
  src.connect(gain).connect(general)
  src.start(t, Math.max(0, voulu))
  musique = { src, gain, debut: t, position: Math.max(0, voulu) }
}

// La cloche des totaux, par-dessus la musique : dans sa gamme (mi bémol mineur pentatonique), plus aiguë avec plus de
// points ; quatre petites notes qui montent en plus pour un 12 ; discrète pour un pays sans point.
const CLOCHE = [0, 3, 5, 7, 10, 12, 14]
const MI_BEMOL = 622.25
function tinte(t, demiTons, niveau) {
  const g = ctx.createGain()
  g.gain.setValueAtTime(niveau, t)
  g.connect(general)
  for (const [rapport, force, duree] of [[1, 1, 1.1], [2, 0.5, 0.8], [3.01, 0.28, 0.5], [4.2, 0.16, 0.3], [0.5, 0.25, 1]])
    note(g, t, MI_BEMOL * 2 ** (demiTons / 12) * rapport, duree, { niveau: force, attaque: 0.003 })
}
export function cloche(points, { douze = false, dans = 0 } = {}) {
  if (silence) return
  trace('cloche')
  if (!peutJouer(false)) return
  const t = ctx.currentTime + Math.max(0.01, dans)
  tinteTotal(t, Math.min(CLOCHE.length - 1, Math.floor(degre(points) * 0.75)), points > 0 ? 0.3 : 0.1)
  if (douze) arpegeDouze(t)
}
// repris dans app/bruitages.py (vidéo de l'album) : après un changement, relancer scripts/fabriquer_bruitages.py
function tinteTotal(t, rang, niveau) { tinte(t, CLOCHE[rang], niveau) }
function arpegeDouze(t) { [12, 15, 19, 24].forEach((s, i) => tinte(t + 0.21 + i * 0.11, s, 0.16)) }

/** 1.42.1 : le feutre de « Stop voting », par-dessus la musique ; `ecoule` (ms) depuis le début de l'écran. Rend de quoi
 * l'arrêter (écran fermé, étape sautée). */
export function feutre(ecoule = 0) {
  if (silence) return () => {}
  trace('feutre')
  if (!peutJouer(false)) return () => {}
  const g = ctx.createGain()
  g.gain.setValueAtTime(NIVEAU_FEUTRE, ctx.currentTime)
  g.connect(general)
  FABRIQUES.feutre(g, ctx.currentTime + 0.01, { ecoule: ecoule / 1000 })
  return () => { try { g.disconnect() } catch { /* déjà fait */ } }
}
const NIVEAU_FEUTRE = 0.8

function arreterBoucle(nom, fondu = 0.25) {
  const b = boucles.get(nom)
  if (b) { boucles.delete(nom); b.arreter(fondu) }
}

function demarrerBoucle(nom, depuis = 0, montee = 0) {
  if (!actifs || !ctx || ctx.state !== 'running') return
  // 1.75 : le fichier de l'hôte arrive : la boucle l'attend, au lieu de partir sur le son de l'appli
  if (fichiers.has(fichierDe(nom)) && !tampons.has(fichierDe(nom))) return
  const b = construireBoucle(fichierDe(nom), ctx.currentTime + 0.02, false, depuis, montee)
  if (b) boucles.set(nom, b)
}

function construireBoucle(nom, t, force, depuis = 0, montee = 0) {
  const tampon = tampons.get(nom)
  const dest = sortie(t, force, tampon ? null : nom)
  if (montee > 0) {
    const plein = gainCalage(tampon ? null : nom) * (force ? volume : 1)
    dest.gain.cancelScheduledValues(t)
    dest.gain.setValueAtTime(0.0001, t)
    dest.gain.linearRampToValueAtTime(plein, t + montee)
  }
  let fin
  if (tampon) {
    const src = ctx.createBufferSource()
    src.buffer = tampon; src.loop = nom !== 'carte'
    if (nom === 'chant' && chantAppli) [src.loopStart, src.loopEnd] = CHANT_BOUCLE
    src.connect(dest)
    const pos = Math.max(0, Number(depuis) || 0)
    if (pos && !src.loop && pos >= tampon.duration) { dest.disconnect(); return null }   // le morceau est déjà fini
    src.start(t, src.loop ? pos % tampon.duration : pos)
    fin = () => src.stop()
  } else if (SANS_FABRIQUE.has(nom)) fin = () => {}      // 1.21 : pas de fichier déposé : silence
  else fin = nom === 'tambour' ? tambour(dest, t) : nom === 'chant' ? batterie(dest, t) : attente(dest, t)
  const v = { fin: Infinity, boucle: true, arret: () => {} }
  voix.push(v)
  const pris = tampon ? Math.max(0, Number(depuis) || 0) : 0
  return {
    position: () => (tampon ? (pris + Math.max(0, ctx.currentTime - t)) % tampon.duration : 0),
    // où en sont les mots : { mot } ; null : le fichier de l'hôte, au rythme inconnu
    mot: () => {
      const s = Math.max(0, ctx.currentTime - t)
      if (!tampon) { const p = ((s / MESURE_CHANT) % 1) * 4; return p < 1 ? 0 : p < 2 ? 1 : p < 3.5 ? 2 : -1 }
      if (!chantAppli) return null
      const [a, b] = CHANT_BOUCLE, tour = (b - a) / CHANT_TOURS, p = (((s - a) % tour) + tour) % tour
      return s < a ? -1 : p < 0.35 ? -1 : p < 3.4 ? 0 : p < 4.4 ? 1 : 2          // relevé des paroles : 6,0 s, 9,4 s et 10,0 s
    },
    arreter(fondu = 0.25) {
      const maintenant = ctx.currentTime
      dest.gain.cancelScheduledValues(maintenant)
      dest.gain.setValueAtTime(dest.gain.value, maintenant)
      dest.gain.linearRampToValueAtTime(0, maintenant + fondu)
      setTimeout(() => { try { fin() } catch { /* déjà arrêté */ } dest.disconnect() }, fondu * 1000 + 150)
      const i = voix.indexOf(v)
      if (i >= 0) voix.splice(i, 1)
    },
  }
}

function tambour(dest, t) {
  // le roulement : du bruit filtré, battu ~18 fois par seconde, qui monte (plus fort, plus clair) en 25 s
  const src = ctx.createBufferSource(), filtre = ctx.createBiquadFilter(), bat = ctx.createGain(), monte = ctx.createGain()
  const lfo = ctx.createOscillator(), profondeur = ctx.createGain()
  src.buffer = bruit(); src.loop = true
  filtre.type = 'bandpass'; filtre.Q.setValueAtTime(0.9, t)
  filtre.frequency.setValueAtTime(700, t); filtre.frequency.linearRampToValueAtTime(2200, t + 25)
  lfo.type = 'sine'; lfo.frequency.setValueAtTime(15, t); lfo.frequency.linearRampToValueAtTime(21, t + 25)
  bat.gain.setValueAtTime(0.55, t); profondeur.gain.setValueAtTime(0.45, t)
  lfo.connect(profondeur).connect(bat.gain)
  monte.gain.setValueAtTime(0.0001, t)
  monte.gain.exponentialRampToValueAtTime(0.12, t + 0.6)
  monte.gain.linearRampToValueAtTime(0.42, t + 25)
  src.connect(filtre).connect(bat).connect(monte).connect(dest)
  // une timbale grave sur le ré, toutes les 2 s, pour tenir le tout
  const grave = ctx.createOscillator(), gg = ctx.createGain()
  grave.frequency.setValueAtTime(freq(-24), t)
  gg.gain.setValueAtTime(0.0001, t)
  gg.gain.exponentialRampToValueAtTime(0.1, t + 1)
  gg.gain.linearRampToValueAtTime(0.22, t + 25)
  grave.connect(gg).connect(dest)
  src.start(t); lfo.start(t); grave.start(t)
  return () => { src.stop(); lfo.stop(); grave.stop() }
}

// 1.72 (demande du propriétaire du 31/12/2026) : « On veut les notes ! » : deux coups de pied, un clap de toute une salle, un silence.
// Une batterie à nous, sans aucun enregistrement ; l'hôte peut déposer son fichier, avec les voix.
// Le chant livré avec l'appli (choisi par le propriétaire le 31/12/2026, fait avec Suno) : la batterie seule d'abord, puis les voix. La batterie ne
// joue qu'une fois ; ensuite les trois tours chantés tournent en boucle. Le fichier se prolonge après la fin de la boucle par la copie de son
// début : un décodeur qui décale tout de quelques millisecondes ne s'entend pas.
const CHANT = '/sons/on-veut-les-notes.m4a', CHANT_BOUCLE = [5.595, 21.844], CHANT_TOURS = 3
let chantAppli = false
async function chargerChant() {
  if (fichiers.has('chant')) { if (chantAppli) { chantAppli = false; tampons.delete('chant') } return }
  if (chantAppli || octets.has('chant')) return
  try {
    const r = await fetch(CHANT, { credentials: 'same-origin' })
    if (!r.ok) return
    octets.set('chant', await r.arrayBuffer())
    chantAppli = true
    if (ctx) decoderFichier('chant')
  } catch { /* la batterie de l'appli */ }
}
export const MESURE_CHANT = 2.2          // s : poum, poum, clap, silence
function batterie(dest, t, avance = 1.2) {
  let k = 0, ouvert = true
  const pied = (quand) => {
    const o = ctx.createOscillator(), g = ctx.createGain()
    o.frequency.setValueAtTime(120, quand)
    o.frequency.exponentialRampToValueAtTime(46, quand + 0.11)
    g.gain.setValueAtTime(0.0001, quand)
    g.gain.exponentialRampToValueAtTime(0.9, quand + 0.006)
    g.gain.exponentialRampToValueAtTime(0.0001, quand + 0.42)
    o.connect(g).connect(dest)
    o.start(quand); o.stop(quand + 0.45)
    souffleDe(quand, 0.09, 260, 0.35)                       // la semelle sur le plancher
  }
  const souffleDe = (quand, duree, f, niveau, large = 0.8) => {
    const src = ctx.createBufferSource(), filtre = ctx.createBiquadFilter(), g = ctx.createGain()
    src.buffer = bruit()
    filtre.type = 'bandpass'; filtre.frequency.setValueAtTime(f, quand); filtre.Q.setValueAtTime(large, quand)
    g.gain.setValueAtTime(0.0001, quand)
    g.gain.exponentialRampToValueAtTime(niveau, quand + 0.004)
    g.gain.exponentialRampToValueAtTime(0.0001, quand + duree)
    src.connect(filtre).connect(g).connect(dest)
    src.start(quand, (quand * 3.7) % 1.5); src.stop(quand + duree + 0.02)
  }
  const clap = (quand) => {                                  // plusieurs mains, pas tout à fait ensemble, puis la salle
    for (const [d, f, n] of [[0, 1500, 0.5], [0.011, 2100, 0.45], [0.019, 1250, 0.4], [0.031, 1800, 0.35]]) souffleDe(quand + d, 0.07, f, n)
    souffleDe(quand + 0.03, 0.38, 1400, 0.16, 0.5)
  }
  const planifier = () => {
    while (ouvert && t + k * MESURE_CHANT < ctx.currentTime + avance) {
      const m = t + k * MESURE_CHANT
      pied(m); pied(m + MESURE_CHANT / 4); clap(m + MESURE_CHANT / 2)
      k++
    }
  }
  planifier()
  const minuterie = setInterval(planifier, 300)
  return () => { ouvert = false; clearInterval(minuterie) }
}
/** « On veut les notes ! » joue (vrai) ou s'arrête. La page du PC vient souvent de s'ouvrir : on attend le fichier de l'hôte, s'il y en a un. */
let chantVoulu = false
export async function chanter(oui) {
  if (chantVoulu === oui) return
  chantVoulu = oui
  if (!oui) { arreter('chant'); return }
  if (silence) return
  await chargerFichiers()
  await chargerChant()
  for (let i = 0; i < 50 && ctx && (fichiers.has('chant') || chantAppli) && !tampons.has('chant'); i++) await new Promise((r) => setTimeout(r, 100))
  if (chantVoulu) boucle('chant')
}
/** Le mot chanté maintenant (0, 1, 2 ; -1 : aucun) ; null : le fichier de l'hôte, dont le rythme n'est pas connu ; undefined : rien ne joue. */
export function motDuChant() { return boucles.get('chant')?.mot() }

function attente(dest, t, avance = 1.2) {
  // un arpège lent et doux (ré – la – fa# – la, puis si – fa# – ré – fa#…), plus bas que le reste ; planifié par
  // petites avances sur l'horloge audio
  const suite = [0, 7, 4, 7, -3, 4, 0, 4, -5, 2, -1, 2, -3, 4, 1, 4]
  const pas = 0.62
  let k = 0, prochaineNote = t, ouvert = true
  const doux = ctx.createGain()
  doux.gain.setValueAtTime(0.0001, t)
  doux.gain.exponentialRampToValueAtTime(0.35, t + 1.5)
  doux.connect(dest)
  const planifier = () => {
    if (!ouvert) return
    while (prochaineNote < ctx.currentTime + avance) {
      const s = suite[k % suite.length]
      note(doux, prochaineNote, freq(s - 12), pas * 2.4, { niveau: 0.16, attaque: 0.06 })
      if (k % 4 === 0) note(doux, prochaineNote, freq(s - 24), pas * 4, { type: 'triangle', niveau: 0.08, attaque: 0.2 })
      prochaineNote += pas
      k++
    }
  }
  planifier()
  const minuterie = setInterval(planifier, 300)
  return () => { ouvert = false; clearInterval(minuterie) }
}

// ---------------------------------------------------------------- 1.21 : rendu hors ligne (mesure du calage)
/** Rend un son fabriqué dans un OfflineAudioContext (aucun haut-parleur) : [gauche, droite] en Float32Array.
 * Utilisé par scripts/mesurer_sons.py et tests/test_calage_sons_121.py ; jamais en soirée. */
export async function rendreHorsLigne(nom, secondes = 8, taux = 48000, { calage = true } = {}) {
  const Hors = window.OfflineAudioContext || window.webkitOfflineAudioContext
  const avant = { ctx, general, bruitBlanc, prochain }
  const hors = new Hors(2, Math.round(secondes * taux), taux)
  ctx = hors
  bruitBlanc = null
  prochain = 0
  general = hors.createGain()
  general.gain.value = 1
  general.connect(hors.destination)
  let fin = null
  try {
    const dest = hors.createGain()
    dest.gain.value = calage ? gainCalage(nom) : 1
    dest.connect(calage ? limiter(hors, general) : general)
    if (nom === 'tambour') fin = tambour(dest, 0.05)
    else if (nom === 'attente') fin = attente(dest, 0.05, secondes)
    else if (nom === 'chant') fin = batterie(dest, 0.05, secondes)
    // 1.72.1 : pour la vidéo de l'album (scripts/fabriquer_bruitages.py), au niveau exact de la télé, à 0,01 s du début comme en direct
    else if (nom === 'cloche-douze') arpegeDouze(0.01)
    else if (nom.startsWith('cloche-')) tinteTotal(0.01, nom === 'cloche-vide' ? 0 : Number(nom.slice(7)), nom === 'cloche-vide' ? 0.1 : 0.3)
    else if (nom === 'feutre') { const g = hors.createGain(); g.gain.value = NIVEAU_FEUTRE; g.connect(general); FABRIQUES.feutre(g, 0.01) }
    else FABRIQUES[nom](dest, 0.05, { points: 12 })
    const b = await hors.startRendering()
    return [b.getChannelData(0), b.getChannelData(1)]
  } finally {
    try { fin?.() } catch { /* rien */ }
    ;({ ctx, general, bruitBlanc, prochain } = avant)
  }
}
