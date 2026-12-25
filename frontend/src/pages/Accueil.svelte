<script>
  // L'écran d'accueil de la soirée : le « 12 », le nom de l'évènement, le QR code. Fait pour un iPhone en paysage
  // recopié sur la télé, et pour partir en image dans une conversation (avec le lien).
  import { EMISSIONS } from '$lib/pays.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  import Embleme from '$lib/Embleme.svelte'
  import Scene from '$lib/Scene.svelte'
  import RotateCcw from '@lucide/svelte/icons/rotate-ccw'
  import { onMount, onDestroy } from 'svelte'
  import { api } from '$lib/api.js'
  import { normaliser } from '$lib/pays.js'
  import ModeEmploi from '$lib/ModeEmploi.svelte'
  import BoutonSon from '$lib/BoutonSon.svelte'
  import * as sons from '$lib/sons.js'
  import Sachet from '$lib/Sachet.svelte'
  import AlbumPanini from '$lib/AlbumPanini.svelte'
  import { tick } from 'svelte'
  import OuvertureSoiree from '$lib/OuvertureSoiree.svelte'
  import Clapperboard from '@lucide/svelte/icons/clapperboard'
  // 1.20 : `tele` ('ecran' ou 'apercu') : sur l'écran télé et son aperçu, aucun bouton : tout se pilote depuis la
  // télécommande. 1.21 : `ouvertureTele` : l'état de l'ouverture lu par l'écran télé dans /api/tele (sauts et
  // « Rejouer l'ouverture » de la télécommande)
  let { soiree, onferme = () => {}, onrejouer = () => {}, tele = false, ouvertureTele = null, deroule = null } = $props()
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
    if (demandeOuverture || ouverture || tele === 'apercu') return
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
    if (tele !== 'ecran' || !o || o.etape === 'fini' || o.version <= versionJouee || ouverture || demandeOuverture
        || courant || file.length) return
    demandeOuverture = true
    versionJouee = o.version
    jouerOuverture(o.version).catch(() => {}).finally(() => { demandeOuverture = false })
  })
  // 1.46 : « Passer » sur le téléphone : l'ouverture se ferme, la suite est donnée par la phase
  $effect(() => { if (phase && phase !== 'ouverture' && ouverture && ouvertureTele?.etape === 'fini') ouverture = null })
  $effect(() => { if (phase) modeEmploi = phase === 'mode_emploi' && !courant })
  $effect(() => { if (phase && !['accueil', 'depart'].includes(phase)) sons.arreter('attente') })
  const NOMS_ETAPES = { generique: 'générique', carte: 'carte et faisceaux', zooms: 'les invités', convergence: 'chez nous', douze: 'le 12' }

  // 1.9 : quand tous les invités attendus ont choisi leur prénom, le mode d'emploi s'affiche (30 s par défaut,
  // Réglages › Dévoilement), une fois par soirée sur cet écran ; un bouton le remontre quand l'hôte veut (un absent
  // ne le bloque pas).
  let modeEmploi = $state(false)
  let presents = $state(0), attendus = $state(0)
  let chansons = $state([])
  let reglages = { duree_mode_emploi: 60 }
  const cran = 0.25          // 1.41 : toujours au quart de point
  let minuterieEtat, minuteMode
  const CLE_VU = `douze-points:mode-emploi:${soiree.id}`
  function montrerMode() {
    modeEmploi = true
    clearTimeout(minuteMode)
    minuteMode = setTimeout(() => (modeEmploi = false), reglages.duree_mode_emploi * 1000)
    // 1.20 (Ultron, phase 4) : l'aperçu partage le sessionStorage du téléphone : il n'y écrit rien
    if (tele !== 'apercu') try { sessionStorage.setItem(CLE_VU, '1') } catch { /* rien */ }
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
  let courant = $state(null)        // { n, cartes } en cours
  let numero = 0
  const portrait = (g) => `/api/soirees/${soiree.id}/invites/${g.id}/portrait`
  // 1.19 : la page Panini (lib/AlbumPanini.svelte) remplace cet écran à la première arrivée (décision du propriétaire,
  // 05/12/2026 : « mettre l'écran actuel, et quand quelqu'un se rajoute, passer à l'écran du Panini ») ; chaque carte
  // du sachet vole se coller dans sa case. `colles` : cartes déjà collées ; `pose` : celles qui viennent de l'être.
  let album = $state(false)
  let gensAlbum = $state([])
  let colles = $state(new Set())
  let pose = $state([])
  let cases = $state({})
  let cibles = $state({})
  let minutePose
  // centre de chaque case par rapport au centre de l'écran, sa largeur et son inclinaison (pour le vol de la carte)
  function mesurer(cartes) {
    const sortie = {}
    for (const c of cartes) {
      const el = cases[c.id]
      if (!el) continue
      const r = el.getBoundingClientRect()
      sortie[c.id] = { x: r.left + r.width / 2 - innerWidth / 2, y: r.top + r.height / 2 - innerHeight / 2, l: el.offsetWidth, r: Number(el.dataset.r) || 0 }
    }
    return sortie
  }
  function poser(ids) {
    colles = new Set([...colles, ...ids])
    pose = ids
    clearTimeout(minutePose)
    minutePose = setTimeout(() => (pose = []), 1200)
  }
  // 1.44.1 (demande du propriétaire du 24/12/2026) : la musique d'attente se tait en fondu quand un sachet arrive, et reprend en
  // douceur, là où elle en était, quand on revient sur cet écran (plusieurs sachets de suite : elle attend le dernier)
  let reprise = null                // où en était la musique (s) ; null : rien à reprendre
  function musiqueAttente(tous = false) {
    // 1.46 : sur la télé, la musique tient jusqu'au générique (décompte compris)
    if (phase ? !['accueil', 'depart'].includes(phase) : tous) { sons.arreter('attente'); reprise = null; return }
    if (courant || lancement || file.length || ouverture) { reprise = sons.arreter('attente', { fondu: 0.5 }) ?? reprise; return }
    sons.boucle('attente', reprise === null ? {} : { depuis: reprise, montee: 1.5 })
    reprise = null
  }
  let lancement = false
  async function suivant() {
    const cartes = file[0]
    file = file.slice(1)
    if (cartes) {
      album = true
      lancement = true
      musiqueAttente()
      await tick()                                     // les cases existent : on sait où faire voler les cartes
      cibles = mesurer(cartes)
      courant = { n: ++numero, cartes }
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
    // 1.46 : un retardataire pendant le générique ou le mode d'emploi ne coupe rien (Ultron)
    if (attendait && !(phase && !['accueil', 'depart'].includes(phase))) suivant()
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
      chansons = d.chansons.map(normaliser)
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
  onMount(async () => {
    // 1.41 : les valeurs sont dans `reglages` depuis la 1.33 ; lues au premier niveau, elles étaient ignorées
    try { reglages = { ...reglages, ...(await api.get('/api/reglages')).reglages }; sons.regler(reglages) } catch { /* défauts */ }
    surveiller()
    minuterieEtat = setInterval(() => { if (!document.hidden) surveiller() }, 3000)
  })
  onDestroy(() => { clearInterval(minuterieEtat); clearTimeout(minuteMode); clearTimeout(minutePose); sons.arreter('attente') })

  const qr = `/api/soirees/${soiree.id}/qr.svg`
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

<div class="fixed inset-0 z-30 flex flex-col bg-background">
  <!-- la scène : des projecteurs qui balaient doucement le « 12 », en continu -->
  <div class="relative shrink-0" style="height: clamp(5rem, 27vh, 16rem)"><Scene />
    <!-- 1.11.0 : le haut-parleur (et « Activer le son » si le navigateur le bloque), en haut à droite -->
    {#if !tele}<div class="absolute top-[max(0.5rem,env(safe-area-inset-top))] right-[max(0.75rem,env(safe-area-inset-right))] z-10"><BoutonSon /></div>{/if}
  </div>
<div class="grid min-h-0 flex-1 px-[max(1.25rem,env(safe-area-inset-left))] landscape:grid-rows-[minmax(0,1fr)] landscape:items-center landscape:gap-8 portrait:content-center portrait:justify-items-center portrait:gap-5 {poster ? 'landscape:grid-cols-[auto_1fr_auto]' : 'landscape:grid-cols-[1fr_auto]'}">
  {#if poster}<img src={poster} alt="Poster de l'évènement" class="rounded-xl object-contain portrait:hidden" style="max-height: 50vh; max-width: 24vw" />{/if}
  <div class="min-w-0 portrait:text-center">
    {#if apero}<img src={apero} alt="Photo apéro de la soirée" class="rounded-2xl object-cover portrait:mx-auto" style="max-height: 26vh; max-width: 40vw" />
    {:else if logo}<p style="font-size: clamp(2.5rem, 13vh, 8rem); line-height: 1" class="portrait:flex portrait:justify-center"><Embleme src={logo} plaque={soiree.images.logo_plaque} /></p>{/if}
    <h1 class="mt-2 font-light tracking-tight" style="font-size: clamp(1.5rem, 6.5vh, 4rem); line-height: 1.08">{soiree.nom}</h1>
    <p class="mt-3 text-muted-foreground" style="font-size: clamp(0.95rem, 3.2vh, 1.7rem)">
      {soiree.concours} {soiree.annee}, {EMISSIONS[soiree.emission].toLowerCase()}<br />
      Connecte-toi au Wi-Fi de la maison, puis scanne.
    </p>
  </div>
  {#if soiree.lien}
    <!-- 1.10.3 : le QR code ne déborde plus sur les boutons (petit écran en paysage) : il tient dans la place qui reste -->
    <img src={qr} alt="QR code du lien des invités" class="rounded-2xl" style="height: min(50vh, 70vw); max-height: 100%; width: auto; aspect-ratio: 1" />
  {:else}
    <p class="max-w-xs rounded-2xl border p-5 text-secondaire">Aucune adresse pour les invités : l'Anneau ne répond pas, ou sa tuile « Douze points » n'a pas d'adresse locale. Pas de QR code ni de lien.</p>
  {/if}

</div>
  <!-- 1.10.3 : la barre des boutons a sa propre place sous la scène (elle flottait par-dessus le QR code) -->
  {#if !tele}
  <div class="flex shrink-0 flex-wrap items-center justify-center gap-2 px-4 pt-2 pb-[max(0.75rem,env(safe-area-inset-bottom))]">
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
{#if album}
  <AlbumPanini gens={gensAlbum} {colles} {pose} titre={soiree.nom} qr={soiree.lien ? qr : null} soireeId={soiree.id} bind:cases>
    {#snippet droite()}
      {#if !tele}
      <BoutonSon />
      <Button variant="outline" size="sm" onclick={montrerMode}>Mode d'emploi</Button>
      <Button variant="outline" size="sm" onclick={() => (album = false)}>Écran du QR code</Button>
      <Button variant="outline" size="sm" onclick={onferme}>Fermer</Button>
      {/if}
    {/snippet}
  </AlbumPanini>
{/if}
{#if courant}
  {#key courant.n}<Sachet cartes={courant.cartes} titre={soiree.nom} qr={soiree.lien ? qr : null} {logo} plaque={soiree.images.logo_plaque || ''} {cibles} onpose={poser} onfini={suivant} />{/key}
{/if}
{#if ouverture}
  {#key ouverture.version}<OuvertureSoiree donnees={ouverture.donnees} version={ouverture.version} {tele} commande={ouvertureTele} onfini={finOuverture} />{/key}
{/if}
{#if tele === 'apercu' && ouvertureTele && ouvertureTele.etape !== 'fini' && NOMS_ETAPES[ouvertureTele.etape]}
  <div class="fixed inset-0 z-[60] grid place-items-center bg-[#0b0a09]" data-apercu-ouverture={ouvertureTele.etape}>
    <p class="text-[clamp(3rem,8vw,4.5rem)] font-light">Ouverture : {NOMS_ETAPES[ouvertureTele.etape]}</p>
  </div>
{/if}
{#if phase === 'depart' && !courant}
  <!-- 1.46 : tout le monde est là : le temps de s'asseoir -->
  <div class="depart" role="status" data-depart><p>Tout le monde est là. Installez-vous !</p><p class="secondes">{Math.ceil((deroule.reste_ms ?? 0) / 1000)}</p></div>
{/if}
{#if modeEmploi}
  <BoutonNu class="fixed inset-0 z-50 cursor-default" aria-label="Fermer le mode d'emploi" onclick={() => (modeEmploi = false)}></BoutonNu>
  <ModeEmploi {chansons} {cran} {presents} {attendus} />
{/if}
</div>

<style>
  .depart {
    position: fixed; left: 50%; bottom: 5vh; z-index: 45; transform: translateX(-50%); display: flex; align-items: center; gap: 2rem;
    border-radius: 999px; background: rgb(11 10 9 / 0.92); border: 1px solid var(--border); padding: 1.6vh 3vw; white-space: nowrap;
    font-size: clamp(1rem, 3.6vh, 2.4rem);
  }
  .secondes { min-width: 2ch; text-align: right; font-weight: 600; font-variant-numeric: tabular-nums; color: var(--primary); font-size: 1.5em; line-height: 1; }
</style>
