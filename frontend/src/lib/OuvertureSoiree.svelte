<script>
  import { Button } from '$lib/components/ui/button/index.js'
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  // 1.21 : l'ouverture « tout le monde est là », jouée sur la télé (accueil de l'hôte ou écran télé #/tele) quand le
  // dernier invité attendu est arrivé. Choix du propriétaire du 11/12/2026 (dossier douze-points-1.21.0-ouverture-dossier.md) :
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
  // 1.24 (demande du propriétaire du 18/12/2026) : la vue de la France entre les faisceaux et les zooms. La carte embarquée
  // finit sur le cadre de la France et reste à l'écran (`voile`) jusqu'à ce que la carte en ligne soit posée sur le même
  // cadre, tuiles chargées (`onfrance` de ZoomInvites) ; puis fondu enchaîné de FONDU_FRANCE, et les adresses
  // s'allument sur la France avant le premier zoom.
  // 1.27 (choix du propriétaire du 18/12/2026, maquette « La Terre la nuit — la minute ») : après le générique, une minute pile
  // jusqu'au 12 posé, sur une seule horloge : la Terre la nuit (CarteGlobe : les pays s'allument du plus lointain au plus
  // proche, la France en dernier, zoom sur la France), puis la carte en ligne en nuit (ZoomInvites : zooms un par un selon
  // Réglages, toutes les maisons, faisceaux, tour avec drapeaux et visages, mélange en 12 doré). Le 12 est dans l'ouverture
  // (et dans le film) : la musique ne se coupe plus ; elle s'éteint au mode d'emploi. Sans carte en ligne, le globe va
  // jusqu'au bout (choix du propriétaire).
  // 1.28 (demandes du propriétaire du 19/12/2026) : au choix dans Réglages, l'hymne d'ouverture à la place (CarteHymne : son
  // « hymne » de l'hôte ; ce soir, défilé des drapeaux, invités, 12) ; il porte sa musique : pas de musique de la carte.
  import { onMount, onDestroy } from 'svelte'
  import { api } from './api.js'
  import * as sons from './sons.js'
  import * as generique from './generique.js'
  import CarteGlobe from './CarteGlobe.svelte'
  import CarteHymne from './CarteHymne.svelte'
  import { premiere, suivante, cadre, arrivee, repereSuivant, etapeDuFilm, FONDU_FRANCE, cameraFrance, deroule, paysDuPlusLoin } from './ouverture.js'

  let { donnees, version = 0, tele = false, essai = false, commande = null, onfini = () => {} } = $props()

  let etape = $state('')
  let monde = $state(null)
  let ZoomInvites = $state(null)
  let modeZooms = $state('')            // 'carte' (MapLibre) | 'plats' (pas de carte en ligne : le globe va au bout)
  let sonBloque = $state(false)
  let composant = $state()              // l'étape en cours qui sait se raccourcir (carte, zooms sur la carte embarquée)
  let zooms = $state()                  // les zooms sur la carte en ligne (montés dès le début, cachés)
  let fini = false
  const muet = tele === 'apercu' || tele === 'visite'
  const annoncer = !essai && !muet && donnees.soiree_id > 0
  const maison = $derived(monde ? arrivee(donnees, monde) : [2.35, 48.86])
  // 1.22 : le film (seulement à jour : un film périmé n'est jamais lu)
  const film = donnees.film?.a_jour && donnees.soiree_id > 0 ? donnees.film : null
  // 1.58 (demande du propriétaire du 28/12/2026) : le générique et l'ouverture en un seul film (fait par le NAS) : plus rien à enchaîner
  const entier = film?.entier && donnees.generique?.present ? film.entier : null
  const decalage = entier?.decalage ?? 0                // où l'ouverture commence dans le film lu (s)
  const adresseFilm = entier ? `/api/soirees/${donnees.soiree_id}/ouverture/film?entier=true&v=${entier.version}` : film ? `/api/soirees/${donnees.soiree_id}/ouverture/film?v=${film.version}` : null
  // 1.27 : le déroulé d'une minute (`d`), la vue de la France où le globe passe la main (`camFrance`), et l'horloge
  // commune du globe et de la carte en ligne (la télécommande l'avance au repère suivant)
  let d = $state(null), camFrance = $state(null)
  let globeComplet = $state(false)
  let t0 = 0, avance = 0
  const horloge = {
    temps: () => (t0 ? performance.now() - t0 + avance : 0),
    avancerA(ms) { avance += ms - horloge.temps() },
  }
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
    if (etape === 'generique' && e !== 'generique' && !(entierJoue && e === 'carte')) generique.arreter()
    if (e === 'douze') e = 'fini'                      // 1.27 : le 12 est dans l'ouverture
    etape = e
    if (annoncer) api.post(`/api/soirees/${donnees.soiree_id}/ouverture/etape`, { version, etape: e }).catch(() => {})
    if (e === 'carte' && !t0) t0 = performance.now()
    if (e === 'carte' && entierJoue) { /* déjà en train de passer */ }
    else if (e === 'carte' && film && !repli) lancerFilm()
    else if (e === 'carte' && donnees.son_carte && !muet && !hymne) sons.boucle('carte')
    // la musique de la carte va jusqu'au mode d'emploi (le film la porte lui-même, 12 compris)
    if (e === 'fini') sons.arreter('carte', { fondu: 1.5 })
    if (e === 'generique' && entier && !repli) lancerFilm()
    else if (e === 'generique') lancerVideo()
    if (e === 'zooms' && !modeZooms && (!film || repli) && !hymne) choisirZooms()
    if (e === 'zooms' && modeZooms === 'carte' && !filmJoue && !globeComplet) {
      voile = 'plein'
      clearTimeout(gardeVoile)
      gardeVoile = setTimeout(leverVoile, 6000)          // la carte en ligne tarde : le fondu part quand même
    } else if (e !== 'zooms' && !(e === 'convergence' && voile)) { clearTimeout(gardeVoile); voile = '' }   // 1.27 : le fondu continue sur les maisons
    if (e === 'fini') { fini = true; onfini() }
  }

  export function passerEtape() {
    if (fini) return
    if (entierJoue && etape === 'generique') { sauterFilm(); return }
    if (filmJoue && (etape === 'carte' || etape === 'zooms' || etape === 'convergence')) { sauterFilm(); return }
    const actuel = (etape === 'zooms' || etape === 'convergence') && modeZooms === 'carte' && !globeComplet ? zooms : composant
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
    if ((entierJoue && etape === 'generique') || etape === 'carte' || etape === 'zooms' || etape === 'convergence') aller('fini')
  }
  async function lancerFilm() {
    const v = generique.prendre(0, adresseFilm)
    videoFilm = v
    v.onended = finFilm
    v.onerror = () => { clearTimeout(gardeFilm); echecFilm() }
    v.ontimeupdate = () => {
      const t = v.currentTime - decalage
      if (entierJoue && etape === 'generique') { if (t >= 0) aller('carte'); return }
      const e = etapeDuFilm(film.reperes, t)
      if (e !== etape && (etape === 'carte' || etape === 'zooms' || etape === 'convergence') && ETAPES_FILM.indexOf(e) > ETAPES_FILM.indexOf(etape)) {
        etape = e
        if (annoncer) api.post(`/api/soirees/${donnees.soiree_id}/ouverture/etape`, { version, etape: e }).catch(() => {})
      }
    }
    v.onloadedmetadata = () => {
      clearTimeout(gardeFilm)
      const d = Number.isFinite(v.duration) ? v.duration : decalage + (film.duree || 60)
      gardeFilm = setTimeout(finFilm, (d + 10) * 1000)
    }
    clearTimeout(gardeFilm)
    gardeFilm = setTimeout(() => { if (v.readyState < 1) echecFilm() }, 8000)   // rien ne vient
    const avecSon = await generique.lire(v, { muet })
    sonBloque = !avecSon && !muet
  }
  const ETAPES_FILM = ['carte', 'zooms', 'convergence']
  function sauterFilm() {
    const v = videoFilm
    if (!v) { finFilm(); return }
    const t = (v.currentTime || 0) - decalage
    const r = entierJoue && t < 0 ? 0 : repereSuivant(film.reperes, t)
    if (r === null) { generique.arreter(); finFilm(); return }
    try { v.currentTime = r + decalage } catch { finFilm() }
  }
  // le film ne se lit pas : l'animation en direct (comme sans film)
  let repli = $state(false)
  function echecFilm() {
    if (etape !== 'generique' && etape !== 'carte') return
    // le film entier ne se lit pas : le générique seul, puis l'animation en direct
    if (etape === 'generique') { repli = true; generique.arreter(); lancerVideo() } else repliDirect()
  }
  function repliDirect() {
    if (repli) return
    repli = true
    generique.arreter()
    if (donnees.son_carte && !muet) sons.boucle('carte')
  }
  const filmJoue = $derived(!!film && !repli)
  const entierJoue = $derived(!!entier && !repli)
  // 1.28 : l'hymne (réglage « hymne » et fichier déposé) ; sinon la Terre la nuit
  const hymne = donnees.ouverture_style === 'hymne' && !!donnees.hymne?.present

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
    echecCarte()
  }
  // la carte en ligne lâche : le globe va jusqu'au bout, à l'heure de l'horloge
  function echecCarte() { modeZooms = 'plats'; globeComplet = true; clearTimeout(gardeVoile); voile = '' }

  // ---------------------------------------------------------------- la télécommande (écran télé)
  let sautVu = commande?.version === version ? commande.saut : 0
  $effect(() => {
    const c = commande
    if (!c || c.version !== version || c.saut <= sautVu) return
    sautVu = c.saut
    if (c.geste === 'tout') passerTout()
    else passerEtape()
  })

  // 1.53 : la visite va droit à une partie de l'hymne
  let versVu = ''
  $effect(() => {
    const vers = commande?.vers
    if (!vers || vers === versVu || !composant?.allerA) return
    versVu = vers
    composant.allerA(vers)
  })

  onMount(async () => {
    try { monde = (await import('./monde.json')).default } catch { monde = { pays: {} } }
    const points = donnees.groupes.map((gr) => [gr.lieu.lon, gr.lieu.lat])
    const m = arrivee(donnees, monde)
    const cadreFrance = cadre([m, ...points], { largeurMin: 9, marge: 0.2 })
    camFrance = cameraFrance(cadreFrance, window.innerWidth || 1920)
    // sans fond en ligne ni WebGL (ou film à lire, mais il peut lâcher) : on le sait tout de suite
    const enLigne = !!donnees.tuiles && webgl()
    globeComplet = !enLigne
    if (!enLigne) modeZooms = 'plats'
    d = deroule({ nPays: paysDuPlusLoin(donnees, monde).length, nLieux: donnees.groupes.length,
                  zooms: !!donnees.zooms_maisons, enLigne, tour: (donnees.pays || []).length > 0 })
    if (!muet && enLigne && !film && !hymne) choisirZooms()      // monte la carte en ligne tout de suite : préchauffage
    aller(premiere(donnees))
  })
  onDestroy(() => {
    fini = true
    clearTimeout(gardeVideo)
    clearTimeout(gardeFilm)
    clearTimeout(gardeVoile)
    generique.arreter()
    sons.arreter('carte')
  })

  const NOMS = { generique: 'Générique', carte: hymne ? 'L\'hymne' : 'La Terre', zooms: 'Les invités', convergence: hymne ? 'Tous ensemble' : 'Chez nous', douze: 'Douze points' }
</script>

<div class="ouverture-soiree fixed inset-0 z-[60] bg-[#0b0a09]" data-ouverture={etape} data-zooms-mode={filmJoue ? 'film' : modeZooms}>
  <!-- la carte en ligne : montée tôt (préchauffage des tuiles), cachée tant que l'étape n'est pas aux zooms -->
  {#if monde && d && modeZooms === 'carte' && ZoomInvites && !globeComplet && etape !== 'fini'}
    <div class="calque" class:cache={etape !== 'zooms' && etape !== 'convergence'}>
      <ZoomInvites bind:this={zooms} {donnees} {maison} {camFrance} {d} {horloge} zoomsMaisons={!!donnees.zooms_maisons}
                   actif={etape === 'zooms' || etape === 'convergence'}
                   onfrance={leverVoile}
                   onetape={(e) => { if (e === 'convergence' && etape === 'zooms') aller('convergence') }}
                   onfin={() => aller('fini')} onechec={echecCarte} />
    </div>
  {/if}
  {#if entierJoue && ['generique', 'carte', 'zooms', 'convergence'].includes(etape)}
    <!-- 1.58 : le générique et l'ouverture, un seul film : le cadre ne change pas, l'image non plus -->
    <div class="video calque-haut" use:accrocherFilm data-film-ouverture data-film-entier></div>
    {#if sonBloque}<BoutonNu class="nu-ouverturesoiree-son" onclick={activerSon} data-son-generique>Toucher pour le son</BoutonNu>{/if}
  {:else if etape === 'generique'}
    <div class="video calque-haut" use:accrocher></div>
    {#if sonBloque}<BoutonNu class="nu-ouverturesoiree-son" onclick={activerSon} data-son-generique>Toucher pour le son</BoutonNu>{/if}
  {:else if filmJoue && (etape === 'carte' || etape === 'zooms' || etape === 'convergence')}
    <!-- 1.22 : le film de l'ouverture (faisceaux, invités, chez nous, plongée), musique comprise -->
    <div class="video calque-haut" use:accrocherFilm data-film-ouverture></div>
    {#if sonBloque}<BoutonNu class="nu-ouverturesoiree-son" onclick={activerSon} data-son-generique>Toucher pour le son</BoutonNu>{/if}
  {:else if hymne && (etape === 'carte' || etape === 'zooms' || etape === 'convergence')}
    <!-- 1.28 : l'hymne d'ouverture -->
    <div class="calque-haut">
      <CarteHymne bind:this={composant} {donnees}
                  onetape={(e) => { if (ETAPES_FILM.indexOf(e) > ETAPES_FILM.indexOf(etape)) aller(e) }}
                  onfin={() => aller('fini')} />
    </div>
  {:else if (etape === 'carte' || voile || (globeComplet && (etape === 'zooms' || etape === 'convergence'))) && monde && d}
    <!-- 1.27 : la Terre la nuit ; sans carte en ligne, jusqu'au 12 doré -->
    <div class="calque-haut" class:voile-fondu={voile === 'fondu'} data-voile={voile}>
      {#key globeComplet}
        <CarteGlobe bind:this={composant} {donnees} {monde} {d} {camFrance} chez={maison} complet={globeComplet} {horloge}
                    onetape={(e) => { if (ETAPES_FILM.indexOf(e) > ETAPES_FILM.indexOf(etape)) aller(e) }}
                    onfin={() => aller(globeComplet ? 'fini' : 'zooms')} />
      {/key}
    </div>
  {/if}

  {#if !tele && etape && etape !== 'fini'}
    <div class="regie">
      <span>{NOMS[etape] ?? ''}</span>
      <Button variant="outline" onclick={passerEtape} data-passer-etape>Passer ›</Button>
      <Button variant="outline" onclick={passerTout} data-passer-tout>Tout passer</Button>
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
  .video :global(video) { width: 100%; height: 100%; object-fit: contain; background: #000; }
  :global(.nu-ouverturesoiree-son) {
    position: absolute; left: 50%; bottom: 2rem; transform: translateX(-50%); cursor: pointer; border-radius: 999px;
    background: rgb(0 0 0 / 0.72); color: #f2ece2; padding: 0.7rem 1.4rem; font-size: 1rem; border: 1px solid rgb(255 255 255 / 0.25);
  }
  .regie {
    position: absolute; left: max(0.75rem, env(safe-area-inset-left)); bottom: max(0.75rem, env(safe-area-inset-bottom)); z-index: 5;
    display: flex; align-items: center; gap: 0.5rem; cursor: default; font-size: 0.8rem; color: rgb(242 236 226 / 0.7);
  }
  .regie :global(button) {
    cursor: pointer; border-radius: 999px; background: rgb(0 0 0 / 0.55); color: #f2ece2; padding: 0.35rem 0.8rem;
    border: 1px solid rgb(255 255 255 / 0.2);
  }
</style>
