<script>
  // L'écran d'accueil de la soirée : le « 12 », le nom de l'évènement, le QR code. Fait pour un iPhone en paysage
  // recopié sur la télé, et pour partir en image dans une conversation (avec le lien).
  import { EMISSIONS } from '$lib/pays.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  import Embleme from '$lib/Embleme.svelte'
  import Trame from '$lib/Trame.svelte'
  import PhotoCoeur from '$lib/PhotoCoeur.svelte'
  import CoeursInvites from '$lib/CoeursInvites.svelte'
  import { adoucir, ATTENTE, DORE, monte, VAGUES } from '$lib/coeurs.js'
  import RotateCcw from '@lucide/svelte/icons/rotate-ccw'
  import { onMount, onDestroy, untrack } from 'svelte'
  import { api, image as adresse } from '$lib/api.js'
  import ModeEmploi from '$lib/ModeEmploi.svelte'
  import ModeEmploiChanson from '$lib/ModeEmploiChanson.svelte'
  import BoutonSon from '$lib/BoutonSon.svelte'
  import { courbe } from '$lib/sachet.js'
  import * as sons from '$lib/sons.js'
  import Sachet from '$lib/Sachet.svelte'
  import Arrivee from '$lib/Arrivee.svelte'
  import AccueilDessin from '$lib/AccueilDessin.svelte'
  import { estPlat } from '$lib/spectacles/index.js'
  import ArriveeSpectacle from '$lib/ArriveeSpectacle.svelte'
  import { dureeDe, GENRES, genreDe, arriveeDe } from '$lib/arrivees/temps.js'
  import { etat as volume, preparer } from '$lib/spectacles/direct.svelte.js'
  import { tick } from 'svelte'
  import { adopter, E, suivreServeur } from '$lib/habillage.js'
  import Logo from '$lib/Logo.svelte'
  import { poserDouze } from '$lib/douze.svelte.js'
  import OuvertureSoiree from '$lib/OuvertureSoiree.svelte'
  import Clapperboard from '@lucide/svelte/icons/clapperboard'
  // 1.20 : `tele` ('ecran' ou 'apercu') : sur l'écran télé et son aperçu, aucun bouton : tout se pilote depuis la
  // télécommande. 1.21 : `ouvertureTele` : l'état de l'ouverture lu par l'écran télé dans /api/tele (sauts et
  // « Rejouer l'ouverture » de la télécommande)
  let { soiree, onferme = () => {}, onrejouer = () => {}, tele = false, ouvertureTele = null, deroule = null, relire = () => {} } = $props()
  $effect.pre(() => { if (!tele) poserDouze(soiree.douze) })
  if (untrack(() => !tele)) sons.pourEmission(untrack(() => soiree.emission))        // 1.75 ; l'écran télé le fait dans Tele.svelte
  if (untrack(() => !tele)) suivreServeur(untrack(() => soiree.habillage))        // 1.51 : ouvert depuis la régie
  // 1.46 : sur l'écran télé, le serveur mène la soirée (app/deroule.py) : `deroule.phase` dit quand partent le générique et le
  // mode d'emploi ; cet écran ne décide plus de rien. Sans `deroule` (« Jouer sur cet appareil ») : comme avant.
  let phase = $derived(tele && deroule ? deroule.phase : null)

  // 1.21 : l'ouverture « tout le monde est là » (générique, carte, zooms, le 12), jouée avant le mode d'emploi. Le
  // serveur décide qu'elle part (une fois par soirée : POST …/ouverture/lancer) ; l'aperçu de la télécommande ne la
  // joue pas, il dit seulement où elle en est.
  let ouverture = $state(null)          // { donnees, version } en cours
  let demandeOuverture = false
  let versionJouee = 0
  async function jouerOuverture(version) {
    const donnees = await api.get(`/api/soirees/${soiree.id}/ouverture`)
    sons.arreter('attente')
    versionJouee = version
    modeEmploi = false
    ouverture = { donnees, version }
  }
  async function lancerOuverture(rejouer = false) {
    if (demandeOuverture || ouverture || tele === 'apercu' || tele === 'visite') return
    demandeOuverture = true
    try {
      const r = await api.post(`/api/soirees/${soiree.id}/ouverture/lancer`, { rejouer })
      if (r.lancer) await jouerOuverture(r.version)
      else if (!rejouer) montrerMode()
    } catch { if (!rejouer) montrerMode() } finally { demandeOuverture = false }
  }
  function finOuverture() {
    ouverture = null
    if (!phase) montrerMode()
  }
  // écran télé : « Rejouer l'ouverture » de la télécommande (nouvelle version, étape « generique », pas encore jouée ici)
  $effect(() => {
    const o = ouvertureTele
    // (1.46 : aussi après un rechargement de l'écran en plein milieu : l'ouverture repart de son début)
    if (!['ecran', 'visite'].includes(tele) || !o || o.etape === 'fini' || o.version <= versionJouee || ouverture || demandeOuverture
        || courant || file.length) return
    demandeOuverture = true
    versionJouee = o.version
    jouerOuverture(o.version).catch(() => {}).finally(() => { demandeOuverture = false })
  })
  // 1.46 : « Passer » sur le téléphone : l'ouverture se ferme, la suite est donnée par la phase
  $effect(() => { if (phase && phase !== 'ouverture' && ouverture && ouvertureTele?.etape === 'fini') ouverture = null })
  $effect(() => { if (!tele && !phase) { sons.consignes(modeEmploi ? 'mode_emploi' : null); return () => sons.consignes(null) } })      // « Jouer sur cet appareil »
  $effect(() => { if (phase && phase !== 'accueil') sons.arreter('attente') })
  const NOMS_ETAPES = { generique: 'générique', carte: 'carte et faisceaux', zooms: 'les invités', convergence: 'chez nous', douze: 'le 12' }

  // 1.9 : quand tous les invités attendus ont choisi leur prénom, le mode d'emploi s'affiche (30 s par défaut,
  // Réglages › Dévoilement), une fois par soirée sur cet écran ; un bouton le remontre quand l'hôte veut (un absent
  // ne le bloque pas).
  let modeEmploi = $state(false)
  // 1.58 : sur la télé, jamais par-dessus une carte d'arrivée
  $effect(() => { if (phase) modeEmploi = phase === 'mode_emploi' && salleLue && !courant && !lancement && !file.length })
  // 1.71 (demande du propriétaire du 30/12/2026) : le mode d'emploi en chanson, à la place du mode d'emploi et de « Tout le monde est là ».
  // Sa dernière image (« Générique ») reste jusqu'à ce que le générique soit là : jamais un retour à l'accueil entre les deux.
  let chanson = $state(null)            // { version, duree_ms, etape, debut } en cours sur cet écran
  $effect(() => {
    const c = deroule?.chanson, dit = deroule?.version, la = modeEmploi, p = phase, reste = deroule?.reste_ms ?? 0
    untrack(() => {
      if (tele !== 'ecran') return
      if (p === 'mode_emploi' && !c) chanson = null
      else if (p === 'mode_emploi' && la && (chanson?.etape !== dit || chanson.nom !== c.nom)) chanson = { ...c, etape: dit, debut: c.duree_ms - reste, reprise: chanson?.etape === dit }          // négatif : « Regardez la télé », le temps de s'installer
     
      else if (p === 'mode_emploi' && !la) chanson = null
      else if (p !== 'mode_emploi' && (p !== 'ouverture' || ouverture)) chanson = null
    })
  })
  $effect(() => { if (ouverture) chanson = null })
  const direChanson = (etat) => api.post(`/api/soirees/${soiree.id}/deroule/chanson`, { etat, version: chanson?.etape, nom: chanson?.nom }).then(relire).catch(() => {})
  let presents = $state(0), attendus = $state(0)
  let chansons = $state([])          // pour les exemples du mode d'emploi
  let reglages = $state({ carte_arrivee: 'photo' })
  let minuterieEtat, minuteMode
  const CLE_VU = `douze-points:mode-emploi:${soiree.id}`
  function montrerMode() {
    modeEmploi = true
    clearTimeout(minuteMode)
    minuteMode = setTimeout(() => (modeEmploi = false), 30000)
    // 1.20 (Ultron, phase 4) : l'aperçu partage le sessionStorage du téléphone : il n'y écrit rien
    if (tele !== 'apercu' && tele !== 'visite') try { sessionStorage.setItem(CLE_VU, '1') } catch { /* rien */ }
  }
  // 1.11.0 : les sons de l'écran du QR code (lib/sons.js) : musique d'attente en boucle tant qu'il manque quelqu'un
  // (1.21.2 : plus d'accord « tout le monde est là » : l'ouverture prend la suite). 1.16 : chaque arrivée ouvre un sachet (lib/Sachet.svelte, son
  // « ouverture ») à la place du carillon ; une fois par invité et par soirée sur cette page, ceux déjà là au
  // chargement ne sont pas salués. Les arrivées d'une même lecture partagent un sachet (12 cartes au plus) ; celles qui
  // arrivent pendant une animation (13 s depuis la 1.16.1) sortent ensemble du sachet suivant. L'ouverture et le mode
  // d'emploi attendent la fin.
  const CARTES_MAX = 12
  let salues = null                 // ids des invités déjà là (null : pas encore lu)
  let file = $state([])             // groupes d'arrivées à montrer : [[{ id, prenom, jury, portrait }]]
  let courant = $state(null)        // { n, cartes, reperes } en cours
  let numero = 0
  const portrait = (g) => adresse(`/api/soirees/${soiree.id}/invites/${g.id}/portrait?arrivee=1`)      // 1.61 : la photo d'Immich choisie dans la régie d'abord
  // 1.48 : un cœur par invité sur l'écran du QR code (lib/CoeursInvites.svelte ; avant : l'album Panini) ; chaque carte du sachet
  // vole jusqu'au sien. `colles` : déjà arrivés ; `pose` : ceux qui viennent de l'être.
  let hauteur = $state(typeof innerHeight === 'number' ? innerHeight : 900), largeurGauche = $state(800)
  // l'or monte du bas de l'écran pendant le décompte (`debutDepart` : recalé sur le serveur à chaque lecture)
  let finDepart = 0
  $effect(() => { if (phase === 'depart') finDepart = Date.now() + (deroule.reste_ms ?? 0) })
  // 1.58 (remarque du propriétaire du 27/12/2026) : quand le dernier invité arrive, l'étape pouvait changer avant que cet écran ait lu la
  // salle : les photos du sachet n'avaient nulle part où voler. On lit donc la salle d'abord, et l'accueil reste jusqu'à la fin du dernier sachet.
  let salleLue = $state(false)
  const suite = $derived(phase === 'mode_emploi' || phase === 'depart')
  $effect(() => {
    if (!suite) { salleLue = false; return }
    untrack(() => surveiller().finally(() => (salleLue = true)))
  })
  let toutLeMonde = $derived(phase === 'depart' && salleLue && !courant && !lancement && !file.length)
  function decor() {
    if (!toutLeMonde) return {}
    const n = 1 - Math.max(0, finDepart - Date.now()) / 30000
    const or = (i, h) => adoucir(monte(i, h, n), -0.02, 0.02)
    return { couleur: (i, h) => { const a = ATTENTE(i, h), b = DORE(i, h), k = or(i, h); return a.map((x, c) => x + (b[c] - x) * k) },
             taille: (i, h) => VAGUES(i, h) * 0.8 + 0.4 * or(i, h) }
  }
  let gensAlbum = $state([])
  let colles = $state(new Set())
  let pose = $state([])
  let cases = $state({})
  let hauteurBarre = $state(0)               // la barre des boutons, hors de la télé : le QR code reste au-dessus
  let qrDansLeCoin = $derived(!!soiree.lien && (presents > 0 || !!courant))
  let cibles = $state({})
  let minutePose, minuteCibles
  // centre de chaque case par rapport au centre de l'écran, sa largeur et son inclinaison (pour le vol de la carte)
  function mesurer(cartes) {
    const sortie = {}
    for (const c of cartes) {
      const el = cases[c.id]
      if (!el) continue
      const r = el.getBoundingClientRect()
      sortie[c.id] = { x: r.left + r.width / 2 - innerWidth / 2, y: r.top + r.height / 2 - innerHeight / 2, l: el.offsetWidth, r: 0 }
    }
    return sortie
  }
  function poser(ids) {
    colles = new Set([...colles, ...ids])
    pose = [...pose, ...ids]
    clearTimeout(minutePose)
    minutePose = setTimeout(() => (pose = []), 1200)
  }
  // 1.44.1 (demande du propriétaire du 24/12/2026) : la musique d'attente se tait en fondu quand un sachet arrive, et reprend en
  // douceur, là où elle en était, quand on revient sur cet écran (plusieurs sachets de suite : elle attend le dernier)
  let reprise = null                // où en était la musique (s) ; null : rien à reprendre
  let parti = false                 // 1.82.1 : l'écran est fermé : une lecture encore en route ne relance pas la musique derrière le suivant
  function musiqueAttente(tous = false) {
    if (parti) return
    // 1.46 : sur la télé, la musique tient tant qu'on est à l'accueil ; 1.58 : ensuite, celle du mode d'emploi (sons.consignes)
    if (phase ? phase !== 'accueil' : tous) { sons.arreter('attente'); reprise = null; return }
    if (courant || lancement || file.length || ouverture) { reprise = sons.arreter('attente', { fondu: 0.5 }) ?? reprise; return }
    sons.boucle('attente', reprise === null ? {} : { depuis: reprise, montee: 1.5 })
    reprise = null
  }
  // 1.61 : si la carte graphique ou une image manque, le sachet prend la suite, pour cette arrivée et les suivantes
  let panneSpectacle = $state(false)
  function enPanne() {
    panneSpectacle = true
    if (!courant) return
    if (tele === 'ecran') api.post(`/api/soirees/${soiree.id}/deroule/sachet`, { ms: courbe(courant.reperes).fin + 400 + 90 * (courant.cartes.length - 1) }).catch(() => {})
    courant = { ...courant, genre: null }
  }
  // les images sont là, l'arrivée commence : le serveur connaît sa vraie fin
  function commence(ms) { if (tele === 'ecran') api.post(`/api/soirees/${soiree.id}/deroule/sachet`, { ms: Math.round(ms + 400) }).catch(() => {}) }
  let lancement = $state(false)
  async function suivant() {
    const cartes = file[0]
    file = file.slice(1)
    if (cartes) {
      lancement = true
      musiqueAttente()
      const reperes = await sons.lireReperesSachet(), temps = courbe(reperes)          // 1.76 : calés sur la musique de l'émission
      await tick()                                     // les cases existent : on sait où faire voler les cartes
      cibles = mesurer(cartes)
      // décidé à l'arrivée : une panne en route ne rejoue rien. 1.61 : le grand spectacle choisi dans les Réglages passe devant l'habillage
      const genre = panneSpectacle || (tele === 'visite' && cartes.length > 2) ? null : genreDe(arrivee, numero), ms = genre ? dureeDe(genre, cartes.length) * 1000 : temps.fin + 90 * (cartes.length - 1)
      courant = { n: ++numero, cartes, volume: volume.pret, genre, reperes }
      // 1.58 : le serveur attend la fin des cartes avant le mode d'emploi (durées de lib/Sachet.svelte)
      if (tele === 'ecran') api.post(`/api/soirees/${soiree.id}/deroule/sachet`, { ms: Math.round(ms + (genre ? 4500 : 400)) }).catch(() => {})
      // 1.58 : juste avant l'envol (10 s), les places sont relevées de nouveau : une image chargée entre-temps a pu les déplacer
      const n = numero
      clearTimeout(minuteCibles)
      minuteCibles = setTimeout(() => { if (courant?.n === n) cibles = { ...cibles, ...mesurer(cartes) } }, genre ? ms - 1700 : temps.envol - 680)
      lancement = false
    } else {
      courant = null
      musiqueAttente(attendus > 0 && presents === attendus)
      essayerOuverture()                               // 1.21.2 : le dernier sachet fini, le générique tout de suite
    }
  }
  // 1.16.1 : tout ce qui arrive pendant une animation rejoint le même sachet suivant (12 cartes au plus par sachet)
  function annoncer(arrives) {
    const groupes = file.map((g) => [...g])
    for (const g of arrives) {
      const carte = { id: g.id, prenom: g.prenom, jury: g.jury, portrait: portrait(g) }
      const dernier = groupes.at(-1)
      if (dernier && dernier.length < CARTES_MAX) dernier.push(carte)
      else groupes.push([carte])
    }
    const attendait = !courant && !lancement && !file.length
    file = groupes
    // 1.46 : un retardataire pendant le générique ne coupe rien (Ultron) ; 1.58 : ni le mode d'emploi ou le décompte déjà à l'écran
    if (attendait && (!phase || phase === 'accueil' || (suite && !salleLue))) suivant()
    else if (phase && phase !== 'accueil' && !(suite && !salleLue)) { colles = new Set([...colles, ...arrives.map((g) => g.id)]); file = attendait ? [] : file }
  }
  function sonsDesArrivees(gens) {
    const la = gens.filter((g) => g.arrive)      // 1.19 : arrivé = photo choisie, une note, la grille papier ou envoyé (serveur)
    const tous = gens.length > 0 && la.length === gens.length
    if (salues === null) {
      salues = new Set(la.map((g) => g.id))
      colles = new Set(salues)                       // déjà là au chargement : déjà collés dans l'album
    } else {
      const arrives = la.filter((g) => !salues.has(g.id))
      for (const g of arrives) salues.add(g.id)
      if (arrives.length) annoncer(arrives)
    }
    musiqueAttente(tous)
  }
  async function surveiller() {
    try {
      const d = await api.get(`/api/soirees/${soiree.id}`)
      if (parti) return
      if (chansons.length !== d.chansons.length) chansons = d.chansons
      const gens = d.participants.filter((g) => g.etat !== 'ecarte')
      attendus = gens.length
      presents = gens.filter((g) => g.arrive).length
      gensAlbum = gens
      sonsDesArrivees(gens)
      soireeOuverte = d.etat === 'ouverte'
      essayerOuverture()
    } catch { /* plus tard */ }
  }
  // 1.21.2 (demande du propriétaire) : tout le monde est là → le générique démarre dès que le sachet du dernier invité est
  // fini, sans attendre la lecture suivante de l'état (jusqu'à 3 s de temps mort avant)
  let soireeOuverte = false
  function essayerOuverture() {
    if (phase) return
    let vu = false
    try { vu = !!sessionStorage.getItem(CLE_VU) } catch { /* rien */ }
    if (soireeOuverte && attendus && presents === attendus && !vu && !modeEmploi && !courant && !lancement && !file.length
        && !ouverture && !demandeOuverture) lancerOuverture()
  }
  // 1.59 : la mise en scène de l'habillage se charge dès cet écran, prête pour la première arrivée
  const enScene = !!E.decor.scene && (tele === 'ecran' || tele === 'visite')
  const arrivee = $derived(arriveeDe(reglages, soiree.habillage?.id ?? '', enScene))          // 1.69.1 : un choix par habillage
  // 1.69 : un décor dessiné à plat joue tout l'accueil (lib/AccueilDessin.svelte), par-dessus l'écran habituel
  const dessine = $derived(enScene && estPlat(E.decor.scene) && !volume.panne && !ouverture)
  const parLui = $derived(dessine && !!courant?.volume && !courant.genre && arrivee === 'decor')
  onMount(async () => {
    if (enScene) preparer(E.decor.scene)
    // 1.41 : les valeurs sont dans `reglages` depuis la 1.33 ; lues au premier niveau, elles étaient ignorées
    try { reglages = { ...reglages, ...(await api.get('/api/reglages')).reglages }; sons.regler(reglages) } catch { /* défauts */ }
    if (parti) return
    const genres = arrivee === 'alterne' ? GENRES : [genreDe(arrivee)].filter(Boolean)       // 1.61 : décors prêts avant la première arrivée
    if (genres.length) import('$lib/arrivees/moteur.js').then((m) => genres.forEach((g) => m.precharger(g).catch(() => {})))
    surveiller()
    minuterieEtat = setInterval(() => { if (!document.hidden) surveiller() }, 3000)
  })
  onDestroy(() => { parti = true; if (!tele) { adopter('', null); poserDouze(null) } clearInterval(minuterieEtat); clearTimeout(minuteMode); clearTimeout(minutePose); clearTimeout(minuteCibles); sons.arreter('attente') })

  const qr = adresse(`/api/soirees/${soiree.id}/qr.svg`)
  const image = (sorte) => (soiree.images[sorte] ? `/api/soirees/${soiree.id}/image/${sorte}?v=${soiree.images[sorte]}` : null)
  const logo = image('logo'), poster = image('poster'), apero = image('apero')     // 1.9 : la photo apéro remplace le logo

  async function charger(src) {
    const img = new Image()
    img.src = URL.createObjectURL(await (await fetch(src, { credentials: 'same-origin' })).blob())
    await img.decode()
    return img
  }
  let message = $state('')
  let champLien = $state()

  // L'affiche en image : dessinée ici, dans le navigateur (aucun outil de plus côté serveur).
  async function affiche() {
    const L = 1600, H = 900, c = Object.assign(document.createElement('canvas'), { width: L, height: H })
    const g = c.getContext('2d')
    g.fillStyle = '#151311'; g.fillRect(0, 0, L, H)
    await document.fonts.ready
    const police = getComputedStyle(document.body).fontFamily
    // Avec un poster : il occupe la gauche, sur toute la hauteur utile, et le texte se décale.
    let x = 120, largeurTexte = 820
    if (poster) {
      const p = await charger(poster), h = 740, l = Math.min(h * p.width / p.height, 520)
      g.drawImage(p, 90, 80 + (h - l * p.height / p.width) / 2, l, l * p.height / p.width)
      x = 90 + l + 60; largeurTexte = L - 620 - 60 - x
    }
    if (logo) {
      const im = await charger(logo), h = 260, l = Math.min(h * im.width / im.height, largeurTexte)
      // 1.33.3 : la plaque sous un logo détouré qui se perd dans le fond
      const plaque = soiree.images.logo_plaque
      if (plaque) {
        g.fillStyle = plaque; g.beginPath(); g.roundRect(x - 16, 100 - 16, l + 32, l * im.height / im.width + 32, 24); g.fill()
      }
      g.drawImage(im, x, 100, l, l * im.height / im.width)
    } else {
    // le logo : le « 12 » sous un projecteur (mêmes tracés que lib/Logo.svelte, à l'échelle 3)
    g.save(); g.translate(x - 10, 70); g.scale(3, 3)
    const faisceau = g.createLinearGradient(0, -14, 0, 98)
    faisceau.addColorStop(0, 'rgba(229,85,159,0.6)'); faisceau.addColorStop(1, 'rgba(229,85,159,0.04)')
    g.fillStyle = faisceau; g.fill(new Path2D('M52 -14h16l46 112H6z'))
    g.strokeStyle = '#f2ece2'; g.lineWidth = 6; g.lineCap = 'round'; g.lineJoin = 'round'
    g.stroke(new Path2D('M28 34l15-11v60')); g.stroke(new Path2D('M62 38c0-9.5 7-16 16-16s16 6.5 16 15.5c0 7.5-4.5 12.5-12.5 20L62 82h33'))
    g.restore()
    }
    g.textBaseline = 'alphabetic'
    g.fillStyle = '#f2ece2'; g.font = `300 ${poster ? 64 : 84}px ${police}`
    lignes(g, soiree.nom, largeurTexte).forEach((l, i) => g.fillText(l, x, 500 + i * (poster ? 76 : 96)))
    g.fillStyle = '#a89e91'; g.font = `400 40px ${police}`
    g.font = `400 ${poster ? 32 : 40}px ${police}`
    g.fillText(`${soiree.concours} ${soiree.annee}, ${EMISSIONS[soiree.emission].toLowerCase()}`, x, 740)
    g.fillText(poster ? 'Wi-Fi de la maison, puis scanne.' : 'Connecte-toi au Wi-Fi de la maison, puis scanne.', x, 800)
    g.drawImage(await charger(qr), L - 620, 190, 520, 520)
    return new Promise((ok) => c.toBlob(ok, 'image/png'))
  }
  function lignes(g, texte, largeur) {
    const sortie = ['']
    for (const mot of texte.split(' ')) {
      const essai = (sortie.at(-1) + ' ' + mot).trim()
      if (g.measureText(essai).width > largeur && sortie.at(-1)) sortie.push(mot)
      else sortie[sortie.length - 1] = essai
    }
    return sortie.slice(0, 2)
  }

  async function partager() {
    message = ''
    try {
      const fichier = new File([await affiche()], 'douze-points.png', { type: 'image/png' })
      // Le partage direct n'existe qu'en HTTPS : sinon, l'image est enregistrée et le lien se copie à côté.
      if (navigator.canShare?.({ files: [fichier] })) {
        await navigator.share({ files: [fichier], text: `${soiree.nom} : ${soiree.lien}` })
      } else {
        const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(fichier), download: fichier.name })
        a.click()
        message = "Image enregistrée. Envoie-la avec le lien ci-dessous."
      }
    } catch (e) {
      if (e.name !== 'AbortError') message = "L'image n'a pas pu être fabriquée."
    }
  }

  async function copier() {
    try {
      await navigator.clipboard.writeText(soiree.lien)
      message = 'Lien copié.'
    } catch {      // en http, le presse-papiers n'est pas ouvert aux pages : on sélectionne, il reste à copier
      champLien.select()
      message = document.execCommand?.('copy') ? 'Lien copié.' : 'Lien sélectionné : copie-le.'
    }
  }
</script>

<svelte:window bind:innerHeight={hauteur} />

<div class="fixed inset-0 z-30 flex flex-col bg-[var(--e-nuit,#0b0a09)]">
  {#if !chanson}<Trame leger={tele !== 'ecran' && tele !== 'visite'} nom="accueil" cle={toutLeMonde ? 'depart' : 'accueil'} dessin={decor} />{/if}
  {#if !tele}<div class="absolute top-[max(0.5rem,env(safe-area-inset-top))] right-[max(0.75rem,env(safe-area-inset-right))] z-10"><BoutonSon /></div>{/if}
{#if toutLeMonde}
  <!-- 1.46 : tout le monde est là : le temps de s'asseoir. 1.48 : l'or monte dans les cœurs jusqu'au générique -->
  <div class="relative grid min-h-0 flex-1 place-items-center" role="status" data-depart>
    <div class="depart" data-trou>
      <p class="titre-tele">Tout le monde est là</p>
      <p class="suite">{#if deroule.reste_ms == null}Installez-vous, le générique va commencer{:else}Installez-vous, le générique part dans <strong class="or-tele tabular-nums">{Math.ceil(deroule.reste_ms / 1000)} s</strong>{/if}</p>
      <div class="tous">{#each gensAlbum as g (g.id)}<span><PhotoCoeur src={portrait(g)} prenom={g.prenom} jury={g.jury} /></span>{/each}</div>
    </div>
  </div>
{:else}
<!-- 1.48 : à gauche la soirée et un cœur par invité, qui se remplit quand il arrive ; à droite le QR code -->
<div class="accueil">
  <div class="gauche" data-trou bind:clientWidth={largeurGauche}>
    {#if poster || apero || logo || soiree.douze}
      <div class="images">
        {#if poster}<img src={poster} alt="Poster de l'évènement" />{/if}
        {#if apero}<img src={apero} alt="Photo apéro de la soirée" />
        {:else if logo}<span class="logo"><Embleme src={logo} plaque={soiree.images.logo_plaque} /></span>
        {:else if soiree.douze}<span class="logo"><Logo net /></span>{/if}
      </div>
    {/if}
    <h1 class="titre-tele">{soiree.nom}</h1>
    <p class="aide">Connecte-toi au Wi-Fi de la maison, puis scanne.</p>
    <div class="mt-[3vh]"><CoeursInvites gens={gensAlbum} {colles} {pose} soireeId={soiree.id} l={largeurGauche} h={hauteur * (poster || apero || logo || soiree.douze ? 0.34 : 0.44)} bind:cases /></div>
  </div>
  {#if soiree.lien}
    <!-- 1.10.3 : le QR code tient dans la place qui reste -->
    <!-- 1.67 : en grand jusqu'à la première arrivée ; ensuite sa place reste vide (rien ne bouge) et il est dans le coin -->
    <div class="qr" class:parti={qrDansLeCoin} data-trou={qrDansLeCoin ? null : ''}>{#if !qrDansLeCoin}<img src={qr} alt="QR code du lien des invités" />{/if}</div>
  {:else}
    <p class="max-w-xs rounded-2xl bg-[#0b0a09e6] p-5 text-secondaire" data-trou>Aucune adresse pour les invités : l'Anneau ne répond pas, ou sa tuile « Douze points » n'a pas d'adresse locale. Pas de QR code ni de lien.</p>
  {/if}
</div>
{/if}
  <!-- 1.10.3 : la barre des boutons a sa propre place sous la scène (elle flottait par-dessus le QR code) -->
  {#if !tele}
  <div class="flex shrink-0 flex-wrap items-center justify-center gap-2 px-4 pt-2 pb-[max(0.75rem,env(safe-area-inset-bottom))]" bind:clientHeight={hauteurBarre}>
    {#if soiree.lien}
      <input bind:this={champLien} readonly value={soiree.lien} aria-label="Lien des invités" class="saisie w-56 text-petit" style="min-height: 2.25rem; font-size: 0.75rem" />
      <Button variant="outline" size="sm" onclick={copier}>Copier le lien</Button>
      <!-- l'hôte note lui aussi : la même page que les invités, sur cet appareil -->
      <a class="text-petit text-muted-foreground underline" href="/invite/{soiree.jeton_invite}">Passer à la notation</a>
      <Button variant="outline" size="sm" onclick={partager}>Partager l'image</Button>
    {/if}
    <Button variant="outline" size="sm" onclick={montrerMode}>Mode d'emploi</Button>
    <!-- 1.21 : rejouer l'ouverture « tout le monde est là » (générique, carte, zooms, le 12) -->
    <Button variant="outline" size="sm" onclick={() => lancerOuverture(true)} aria-label="Rejouer l'ouverture" title="Rejouer l'ouverture" data-rejouer-ouverture><Clapperboard class="size-4" aria-hidden="true" /></Button>
    <!-- repartir du noir : l'écran éteint, le bouton, les projecteurs, puis de nouveau cet écran -->
    <Button variant="outline" size="sm" onclick={onrejouer} aria-label="Rejouer le démarrage" title="Rejouer le démarrage"><RotateCcw class="size-4" aria-hidden="true" /></Button>
    <Button variant="outline" size="sm" onclick={onferme}>Fermer</Button>
    {#if message}<p class="basis-full text-center text-petit text-muted-foreground" role="status">{message}</p>{/if}
  </div>
  {/if}
{#if dessine}
  <AccueilDessin soireeId={soiree.id} gens={gensAlbum} {colles} courant={parLui ? courant : null} {chansons} qr={soiree.lien ? qr : null} coin={qrDansLeCoin} mode={modeEmploi} depart={toutLeMonde} {portrait}
    reste={() => (deroule?.reste_ms == null ? null : Math.max(0, (finDepart - Date.now()) / 1000))} onpose={poser} onfini={suivant} />
{/if}
{#if qrDansLeCoin && !ouverture && !modeEmploi && !(dessine && volume.pret)}
  <!-- 1.67 (demande du propriétaire du 29/12/2026) : dès qu'une personne est là, le QR code est en bas à droite et n'en bouge plus : même place et même taille que pendant une carte -->
  <div class="qr-coin" data-qr-coin style:bottom={hauteurBarre ? `calc(3vmin + ${hauteurBarre}px)` : null}><img src={qr} alt="QR code du lien des invités" /><span>Scanne pour noter</span></div>
{/if}
{#if courant && !parLui}
  {#key courant.n}{#if courant.genre}<ArriveeSpectacle genre={courant.genre} cartes={courant.cartes} qr={soiree.lien ? qr : null} {cibles} onpose={poser} onfini={suivant} onpanne={enPanne} ondebut={commence} />{:else if enScene && courant.volume && arrivee === 'decor'}<Arrivee cartes={courant.cartes} reperes={courant.reperes} qr={soiree.lien ? qr : null} onpose={poser} onfini={suivant} />{:else}<Sachet modele={genreDe(arrivee) || arrivee === 'decor' ? 'photo' : arrivee} cartes={courant.cartes} titre={soiree.nom} reperes={courant.reperes} qr={soiree.lien ? qr : null} {logo} plaque={soiree.images.logo_plaque || ''} {cibles} onpose={poser} onfini={suivant} />{/if}{/key}
{/if}
{#if ouverture}
  {#key ouverture.version}<OuvertureSoiree donnees={ouverture.donnees} version={ouverture.version} {tele} commande={ouvertureTele} onfini={finOuverture} />{/key}
{/if}
{#if tele === 'apercu' && ouvertureTele && ouvertureTele.etape !== 'fini' && NOMS_ETAPES[ouvertureTele.etape]}
  <div class="fixed inset-0 z-[60] grid place-items-center bg-[var(--e-nuit,#0b0a09)]" data-apercu-ouverture={ouvertureTele.etape}>
    <p class="text-[clamp(3rem,8vw,4.5rem)] font-light">Ouverture : {NOMS_ETAPES[ouvertureTele.etape]}</p>
  </div>
{/if}
{#if chanson}
  {#key `${chanson.etape}-${chanson.nom}`}<ModeEmploiChanson nom={chanson.nom} version={chanson.version} debut={chanson.debut} decor={chanson.decor} reprise={chanson.reprise} onfin={() => direChanson('finie')} onpanne={() => direChanson('panne')} />{/key}
{:else if tele === 'apercu' && modeEmploi && deroule?.chanson}
  <div class="fixed inset-0 z-50 grid place-items-center bg-[var(--e-nuit,#0b0a09)]"><p class="text-[clamp(3rem,8vw,4.5rem)] font-light">Mode d'emploi en chanson</p></div>
{:else if modeEmploi && !(dessine && volume.pret)}
  <BoutonNu class="fixed inset-0 z-50 cursor-default" aria-label="Fermer le mode d'emploi" onclick={() => (modeEmploi = false)}></BoutonNu>
  <ModeEmploi {chansons} cran={0.25} {presents} {attendus} leger={tele !== 'ecran' && tele !== 'visite'} />
{/if}
</div>

<style>
  .accueil { position: relative; display: grid; min-height: 0; flex: 1; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 7vw; padding: 5vh max(7vw, env(safe-area-inset-right)) 5vh max(7vw, env(safe-area-inset-left)); }
  .gauche { min-width: 0; }
  .images { display: flex; align-items: center; gap: 1.6vw; margin-bottom: 2vh; }
  .images img { max-width: 24vw; max-height: 18vh; border-radius: 1vh; object-fit: contain; }
  .images .logo { font-size: clamp(2.5rem, 15vh, 9rem); line-height: 1; }
  h1 { font-size: clamp(1.4rem, 9vh, 6.5rem); text-wrap: balance; }
  .aide { margin-top: 1.6vh; font-size: clamp(0.85rem, 3.1vh, 2.1rem); color: var(--e-doux,#e4d8d1); }
  .qr { display: grid; }
  .qr img { width: auto; height: min(46vh, 34vw); aspect-ratio: 1; border-radius: 3vh; }
  .qr.parti { width: min(46vh, 34vw); }
  .qr-coin { position: fixed; right: 3vmin; bottom: 3vmin; z-index: 40; width: min(26vh, 20vw); padding: calc(min(26vh, 20vw) * 0.07); border-radius: 1.4vmin; background: #fff;
    display: flex; flex-direction: column; align-items: center; gap: 0.6vh; box-shadow: 0 1vh 3vh rgba(0, 0, 0, 0.45); }
  .qr-coin img { display: block; width: 100%; height: auto; image-rendering: pixelated; }
  .qr-coin span { font-size: clamp(0.7rem, 2vh, 1.1rem); font-weight: 700; color: #120f22; }
  .depart { text-align: center; }
  .depart .titre-tele { font-size: clamp(1.8rem, 10.4vh, 8rem); }
  .suite { margin-top: 1.4vh; font-size: clamp(1rem, 3.8vh, 2.6rem); color: #f1e7e0; }
  .tous { display: flex; max-width: 70vw; flex-wrap: wrap; justify-content: center; gap: 1.2vh; margin: 2.6vh auto 0; }
  .tous span { position: relative; display: block; width: 9vh; height: 9vh; }
  @media (orientation: portrait) { .accueil { grid-template-columns: 1fr; align-content: center; justify-items: center; gap: 4vh; text-align: center; } .images { justify-content: center; } .gauche { width: 100%; } .gauche :global(.gens) { justify-content: center; } .qr img { height: min(34vh, 70vw); } }
</style>
