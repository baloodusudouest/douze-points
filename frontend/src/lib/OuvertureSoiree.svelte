<script>
  // 1.21 : l'ouverture « tout le monde est là », jouée sur la télé (accueil de l'hôte ou écran télé #/tele) quand le
  // dernier invité attendu est arrivé. Choix de Julien du 11/12/2026 (dossier douze-points-1.21.0-ouverture-dossier.md) :
  //   1. le générique (vidéo de Réglages › Vidéos ; aucune : on passe) ;
  //   2. la carte : un faisceau aux couleurs du drapeau part de chaque pays de la soirée vers notre pays ;
  //   3. les zooms sur la maison de chaque invité (même adresse : un seul repère, toutes les photos) ;
  //   4. la convergence des photos vers chez nous ;
  //   5. le « 12 » (les projecteurs, lib/Ouverture.svelte) ; puis l'appelant montre le mode d'emploi.
  // Musique des étapes 2 à 4 : le son « carte » déposé par l'hôte (aucun : silence).
  // Télécommande : « Passer l'étape » / « Passer l'ouverture » (prop `commande`, lue par l'écran télé dans /api/tele) ;
  // sur l'accueil de l'hôte, deux petits boutons. `essai` (Réglages) : rien n'est annoncé au serveur.
  // 1.22 : quand le film de l'ouverture est prêt et à jour (Soirée › Film de l'ouverture, tourné sur le PC avant la
  // soirée), les étapes 2 à 4 et la plongée sont ce film (musique comprise), lu par le même élément vidéo que le
  // générique ; sinon (pas de film, ou film à refaire) : l'animation en direct comme en 1.21.
  // 1.24 (demande de Julien du 18/12/2026) : la vue de la France entre les faisceaux et les zooms. La carte embarquée
  // finit sur le cadre de la France et reste à l'écran (`voile`) jusqu'à ce que la carte en ligne soit posée sur le même
  // cadre, tuiles chargées (`onfrance` de ZoomInvites) ; puis fondu enchaîné de FONDU_FRANCE, et les adresses
  // s'allument sur la France avant le premier zoom.
  import { onMount, onDestroy } from 'svelte'
  import { api } from './api.js'
  import * as sons from './sons.js'
  import * as generique from './generique.js'
  import Ouverture from './Ouverture.svelte'
  import CarteFaisceaux from './CarteFaisceaux.svelte'
  import ZoomsPlats from './ZoomsPlats.svelte'
  import { premiere, suivante, cadre, arrivee, repereSuivant, etapeDuFilm, FONDU_FRANCE, minutage, dureeFaisceaux, cadrePays } from './ouverture.js'
  import { fondsFaisceaux } from './satellite.js'

  let { donnees, version = 0, tele = false, essai = false, commande = null, onfini = () => {} } = $props()

  let etape = $state('')
  let monde = $state(null)
  let ZoomInvites = $state(null)
  let modeZooms = $state('')            // 'carte' (MapLibre) | 'plats' (carte embarquée)
  let sonBloque = $state(false)
  let composant = $state()              // l'étape en cours qui sait se raccourcir (carte, zooms sur la carte embarquée)
  let zooms = $state()                  // les zooms sur la carte en ligne (montés dès le début, cachés)
  let fini = false
  const muet = tele === 'apercu'
  const annoncer = !essai && !muet && donnees.soiree_id > 0
  const maison = $derived(monde ? arrivee(donnees, monde) : [2.35, 48.86])
  const aDesInvites = donnees.groupes.length > 0 || donnees.sans_lieu.length > 0
  // 1.22 : le film (seulement à jour : un film périmé n'est jamais lu)
  const film = donnees.film?.a_jour && donnees.soiree_id > 0 ? donnees.film : null
  const adresseFilm = film ? `/api/soirees/${donnees.soiree_id}/ouverture/film?v=${film.version}` : null
  let cadreFrance = $state(null)
  // 1.26 : les images satellite de la carte des faisceaux (préparées pendant le générique) ; undefined : en cours,
  // null : la carte dessinée (réglage « dessin », ou images injoignables, ou plus de 4 s d'attente à l'étape carte)
  let fonds = $state(undefined)
  let gardeFonds
  // 1.26 : une minute pile des faisceaux au logo 12 posé (les zooms se partagent le temps restant)
  const minute = $derived(monde ? minutage({ nLieux: donnees.groupes.length, faisceauxMs: dureeFaisceaux(donnees, monde), tour: (donnees.pays || []).length > 0 }) : null)
  const minutePlats = $derived(monde ? minutage({ nLieux: donnees.groupes.length, faisceauxMs: dureeFaisceaux(donnees, monde), tour: false }) : null)
  // 1.24 : la carte embarquée reste au-dessus de la carte en ligne après les faisceaux : '' (rien), 'plein', 'fondu'
  let voile = $state('')
  let gardeVoile
  function leverVoile() {
    if (voile !== 'plein') return
    clearTimeout(gardeVoile)
    voile = 'fondu'
    gardeVoile = setTimeout(() => { voile = '' }, FONDU_FRANCE + 50)
  }

  function aller(e) {
    if (fini) return
    if (etape === 'generique' && e !== 'generique') generique.arreter()
    if ((e === 'zooms' || e === 'convergence') && !aDesInvites) e = 'douze'
    etape = e
    if (annoncer) api.post(`/api/soirees/${donnees.soiree_id}/ouverture/etape`, { version, etape: e }).catch(() => {})
    if (e === 'carte' && fonds === undefined) { clearTimeout(gardeFonds); gardeFonds = setTimeout(() => { if (fonds === undefined) fonds = null }, 4000) }
    if (e === 'carte' && film && !repli) lancerFilm()
    else if (e === 'carte' && donnees.son_carte && !muet) sons.boucle('carte')
    // 1.26 (demande de Julien du 18/12/2026) : la musique de la carte continue pendant le 12, jusqu'au mode d'emploi ;
    // après le film (qui porte la musique), elle reprend là où le film s'arrête
    if (e === 'douze' && filmJoue && donnees.son_carte && !muet) sons.boucle('carte', { depuis: videoFilm?.currentTime || film?.duree || 0 })
    if (e === 'fini') sons.arreter('carte', { fondu: 1.5 })
    if (e === 'generique') lancerVideo()
    if (e === 'zooms' && !modeZooms && (!film || repli)) choisirZooms()
    if (e === 'zooms' && modeZooms === 'carte' && !filmJoue) {
      voile = 'plein'
      clearTimeout(gardeVoile)
      gardeVoile = setTimeout(leverVoile, 6000)          // la carte en ligne tarde : le fondu part quand même
    } else if (e !== 'zooms') { clearTimeout(gardeVoile); voile = '' }
    if (e === 'fini') { fini = true; onfini() }
  }

  export function passerEtape() {
    if (fini) return
    if (filmJoue && (etape === 'carte' || etape === 'zooms' || etape === 'convergence')) { sauterFilm(); return }
    const actuel = (etape === 'zooms' || etape === 'convergence') && modeZooms === 'carte' ? zooms : composant
    if ((etape === 'carte' || etape === 'zooms' || etape === 'convergence') && actuel?.passer) actuel.passer()
    else aller(suivante(etape))
  }
  export function passerTout() { aller('fini') }

  // ---------------------------------------------------------------- 1. le générique
  let gardeVideo
  // 1.21.1 : la vidéo est accrochée par l'action `accrocher` quand son cadre existe (en 1.21.0 elle était lue sans
  // être dans la page : le son sans l'image)
  function accrocher(boite) {
    const v = generique.prendre(donnees.generique.version)
    if (v.parentNode !== boite) boite.appendChild(v)
  }
  async function lancerVideo() {
    const v = generique.prendre(donnees.generique.version)
    v.onended = () => etape === 'generique' && aller('carte')
    v.onerror = () => etape === 'generique' && aller('carte')
    v.onloadedmetadata = () => {
      clearTimeout(gardeVideo)
      if (Number.isFinite(v.duration)) gardeVideo = setTimeout(() => etape === 'generique' && aller('carte'), (v.duration + 8) * 1000)
    }
    clearTimeout(gardeVideo)
    gardeVideo = setTimeout(() => etape === 'generique' && v.readyState < 1 && aller('carte'), 8000)   // rien ne vient
    const avecSon = await generique.lire(v, { muet })
    sonBloque = !avecSon && !muet
  }
  async function activerSon() {
    const v = generique.courant()
    if (!v) return
    try { v.muted = false; await v.play(); sonBloque = false } catch { /* toujours refusé */ }
  }

  // ---------------------------------------------------------------- 2-4 en film (1.22)
  let gardeFilm
  let videoFilm = null                  // l'élément qui lit le film (generique.prendre le remet au début : pas pour sauter)
  function accrocherFilm(boite) {
    const v = generique.prendre(0, adresseFilm)
    if (v.parentNode !== boite) boite.appendChild(v)
  }
  function finFilm() {
    clearTimeout(gardeFilm)
    if (etape === 'carte' || etape === 'zooms' || etape === 'convergence') aller('douze')
  }
  async function lancerFilm() {
    const v = generique.prendre(0, adresseFilm)
    videoFilm = v
    v.onended = finFilm
    v.onerror = () => { clearTimeout(gardeFilm); if (etape === 'carte') repliDirect() }
    v.ontimeupdate = () => {
      const e = etapeDuFilm(film.reperes, v.currentTime)
      if (e !== etape && (etape === 'carte' || etape === 'zooms' || etape === 'convergence') && ETAPES_FILM.indexOf(e) > ETAPES_FILM.indexOf(etape)) {
        etape = e
        if (annoncer) api.post(`/api/soirees/${donnees.soiree_id}/ouverture/etape`, { version, etape: e }).catch(() => {})
      }
    }
    v.onloadedmetadata = () => {
      clearTimeout(gardeFilm)
      const d = Number.isFinite(v.duration) ? v.duration : film.duree || 60
      gardeFilm = setTimeout(finFilm, (d + 10) * 1000)
    }
    clearTimeout(gardeFilm)
    gardeFilm = setTimeout(() => { if (v.readyState < 1 && etape === 'carte') repliDirect() }, 8000)   // rien ne vient
    const avecSon = await generique.lire(v, { muet })
    sonBloque = !avecSon && !muet
  }
  const ETAPES_FILM = ['carte', 'zooms', 'convergence']
  function sauterFilm() {
    const v = videoFilm
    if (!v) { finFilm(); return }
    const r = repereSuivant(film.reperes, v.currentTime || 0)
    if (r === null) { generique.arreter(); finFilm(); return }
    try { v.currentTime = r } catch { finFilm() }
  }
  // le film ne se lit pas : l'animation en direct (comme sans film)
  let repli = $state(false)
  function repliDirect() {
    if (repli) return
    repli = true
    generique.arreter()
    if (donnees.son_carte && !muet) sons.boucle('carte')
  }
  const filmJoue = $derived(!!film && !repli)

  // ---------------------------------------------------------------- 3-4. les zooms
  function webgl() {
    try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')) } catch { return false }
  }
  // 1.21.1 : la carte en ligne est montée dès le générique, cachée sous la carte embarquée, et préchauffe les tuiles de
  // chaque lieu et de chez nous (plus d'écran noir pendant les zooms) ; elle se montre à l'étape « zooms »
  async function choisirZooms() {
    if (modeZooms) return
    if (donnees.tuiles && webgl()) {
      try {
        ZoomInvites = (await import('./ZoomInvites.svelte')).default
        modeZooms = 'carte'
        return
      } catch { /* module absent : la carte embarquée */ }
    }
    modeZooms = 'plats'
  }
  function echecCarte() { modeZooms = 'plats'; clearTimeout(gardeVoile); voile = '' }

  // ---------------------------------------------------------------- la télécommande (écran télé)
  let sautVu = commande?.version === version ? commande.saut : 0
  $effect(() => {
    const c = commande
    if (!c || c.version !== version || c.saut <= sautVu) return
    sautVu = c.saut
    if (c.geste === 'tout') passerTout()
    else passerEtape()
  })

  onMount(async () => {
    try { monde = (await import('./monde.json')).default } catch { monde = { pays: {} } }
    const points = donnees.groupes.map((gr) => [gr.lieu.lon, gr.lieu.lat])
    const m = arrivee(donnees, monde)
    cadreFrance = cadre([m, ...points], { largeurMin: 9, marge: 0.2 })
    fondsFaisceaux(donnees, cadrePays(donnees, monde), cadreFrance, window.innerWidth || 1920, window.innerHeight || 1080)
      .then((f) => { if (fonds === undefined) fonds = f }, () => { if (fonds === undefined) fonds = null })
    if (!muet && donnees.groupes.length && !film) choisirZooms()      // monte la carte en ligne tout de suite : préchauffage
    aller(premiere(donnees))
  })
  onDestroy(() => {
    fini = true
    clearTimeout(gardeVideo)
    clearTimeout(gardeFilm)
    clearTimeout(gardeVoile)
    clearTimeout(gardeFonds)
    generique.arreter()
    sons.arreter('carte')
  })

  const NOMS = { generique: 'Générique', carte: 'Carte', zooms: 'Les invités', convergence: 'Chez nous', douze: 'Douze points' }
</script>

<div class="ouverture-soiree fixed inset-0 z-[60] bg-[#0b0a09]" data-ouverture={etape} data-zooms-mode={filmJoue ? 'film' : modeZooms}>
  <!-- la carte en ligne : montée tôt (préchauffage des tuiles), cachée tant que l'étape n'est pas aux zooms -->
  {#if monde && modeZooms === 'carte' && ZoomInvites && etape !== 'douze' && etape !== 'fini'}
    <div class="calque" class:cache={etape !== 'zooms' && etape !== 'convergence'}>
      <ZoomInvites bind:this={zooms} {donnees} {maison} {cadreFrance} {minute} actif={etape === 'zooms' || etape === 'convergence'}
                   onfrance={leverVoile}
                   onetape={(e) => { if (e === 'convergence' && etape === 'zooms') aller('convergence') }}
                   onfin={() => aller('douze')} onechec={echecCarte} />
    </div>
  {/if}
  {#if etape === 'generique'}
    <div class="video calque-haut" use:accrocher></div>
    {#if sonBloque}<button class="son" onclick={activerSon} data-son-generique>Toucher pour le son</button>{/if}
  {:else if filmJoue && (etape === 'carte' || etape === 'zooms' || etape === 'convergence')}
    <!-- 1.22 : le film de l'ouverture (faisceaux, invités, chez nous, plongée), musique comprise -->
    <div class="video calque-haut" use:accrocherFilm data-film-ouverture></div>
    {#if sonBloque}<button class="son" onclick={activerSon} data-son-generique>Toucher pour le son</button>{/if}
  {:else if (etape === 'carte' || voile) && monde && cadreFrance && fonds !== undefined}
    <div class="calque-haut" class:voile-fondu={voile === 'fondu'} data-voile={voile} data-fond={fonds ? 'satellite' : 'dessin'}><CarteFaisceaux bind:this={composant} {donnees} {monde} {cadreFrance} {fonds} onfin={() => aller('zooms')} /></div>
  {:else if (etape === 'zooms' || etape === 'convergence') && monde && modeZooms === 'plats'}
    <ZoomsPlats bind:this={composant} {donnees} {monde} cadreFrance={cadreFrance} {maison} minute={minutePlats}
                onetape={(e) => { if (e === 'convergence' && etape === 'zooms') aller('convergence') }} onfin={() => aller('douze')} />
  {:else if etape === 'douze'}
    <!-- 1.21.1 : après la plongée sur la maison, le 12 arrive en zoom fondu, avec ses projecteurs -->
    <div class="entree-douze"><Ouverture toujours onfin={() => aller('fini')} /></div>
  {/if}

  {#if !tele && etape && etape !== 'fini'}
    <div class="regie">
      <span>{NOMS[etape] ?? ''}</span>
      <button onclick={passerEtape} data-passer-etape>Passer ›</button>
      <button onclick={passerTout} data-passer-tout>Tout passer</button>
    </div>
  {/if}
</div>

<style>
  .ouverture-soiree { cursor: none; overflow: hidden; }
  .video { position: absolute; inset: 0; display: grid; place-items: center; background: #000; }
  .calque { position: absolute; inset: 0; z-index: 0; transition: opacity 400ms ease; }
  .calque.cache { opacity: 0; pointer-events: none; }
  .calque-haut { position: absolute; inset: 0; z-index: 1; }
  .calque-haut.voile-fondu { opacity: 0; transition: opacity 1000ms ease-in-out; pointer-events: none; }
  .entree-douze { position: absolute; inset: 0; z-index: 2; animation: entree-douze 1100ms cubic-bezier(0.2, 0.8, 0.2, 1) both; }
  @keyframes entree-douze { from { transform: scale(0.18); opacity: 0; filter: blur(8px); } to { transform: scale(1); opacity: 1; filter: blur(0); } }
  @media (prefers-reduced-motion: reduce) { .entree-douze { animation: none; } }
  .video :global(video) { width: 100%; height: 100%; object-fit: contain; background: #000; }
  .son {
    position: absolute; left: 50%; bottom: 2rem; transform: translateX(-50%); cursor: pointer; border-radius: 999px;
    background: rgb(0 0 0 / 0.72); color: #f2ece2; padding: 0.7rem 1.4rem; font-size: 1rem; border: 1px solid rgb(255 255 255 / 0.25);
  }
  .regie {
    position: absolute; left: max(0.75rem, env(safe-area-inset-left)); bottom: max(0.75rem, env(safe-area-inset-bottom)); z-index: 5;
    display: flex; align-items: center; gap: 0.5rem; cursor: default; font-size: 0.8rem; color: rgb(242 236 226 / 0.7);
  }
  .regie button {
    cursor: pointer; border-radius: 999px; background: rgb(0 0 0 / 0.55); color: #f2ece2; padding: 0.35rem 0.8rem;
    border: 1px solid rgb(255 255 255 / 0.2);
  }
</style>
