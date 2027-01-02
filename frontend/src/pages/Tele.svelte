<script>
  import BoutonNu from '$lib/components/ui/button/bouton-nu.svelte'
  // 1.20 : l'écran télé. Ouvert sur le PC (« …/#/tele »), recopié sur la télé (Miracast : Windows + K) ; il affiche ce
  // que le serveur lui dit (GET /api/tele, chaque seconde) et la télécommande du téléphone le pilote. Il monte les
  // écrans de la régie (Lancement, Ouverture, Accueil, Devoilement) sans leurs boutons : un seul code par écran.
  // `apercu` : la miniature de la télécommande (#/tele?apercu=1) : muette et en lecture seule (App.svelte), elle ne
  // s'allume pas et ne compte pas comme écran.
  // Choix du propriétaire et arbitrages d'Ultron (06/12/2026) : un clic « Allumer l'écran télé » à chaque chargement (il
  // débloque le son, passe en plein écran et garde l'écran allumé) ; le dernier écran allumé gagne, l'ancien se tait.
  import { onMount, onDestroy } from 'svelte'
  import { api } from '$lib/api.js'
  import * as sons from '$lib/sons.js'
  import Logo from '$lib/Logo.svelte'
  import { E, ID, suivreServeur } from '$lib/habillage.js'
  import { poserDouze } from '$lib/douze.svelte.js'
  import { filmer } from '$lib/spectacles/direct.svelte.js'
  import { etat as volume, liberer } from '$lib/spectacles/direct.svelte.js'
  import Trame from '$lib/Trame.svelte'
  import Ouverture from '$lib/Ouverture.svelte'
  import Lancement from './Lancement.svelte'
  import Accueil from './Accueil.svelte'
  import Devoilement from './Devoilement.svelte'
  import { chansonDAvance } from '$lib/ModeEmploiChanson.svelte'
  import AvantVideo from '$lib/AvantVideo.svelte'
  import { avant, cleDe, montrer as montrerAvant, partir as partirAvant, precharger as prechargerAvant } from '$lib/avant.svelte.js'
  import MontrerAppli from '$lib/MontrerAppli.svelte'
  import { precharger } from '$lib/VideoDevoilement.svelte'
  import Chant from '$lib/Chant.svelte'
  import EcranDessin from '$lib/EcranDessin.svelte'
  import { estPlat, M } from '$lib/spectacles/index.js'
  import { deEcran } from '$lib/spectacles/donnees.js'
  import EcranJumeaux from './EcranJumeaux.svelte'
  import * as generique from '$lib/generique.js'

  let { apercu = false, visite = false } = $props()          // `visite` (1.53) : « Voir animé », un aperçu qui joue tout, avec une soirée inventée

  const onglet = (globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random()}`).slice(0, 64)
  let allume = $state(false)
  let etat = $state(null)          // { soiree_id, ecran, version, ecoule_ms, connecte, maitre? }
  let soiree = $state(null)        // la soirée affichée (objet de GET /api/soirees/{id})
  let habillage = $state('')       // 1.51 : change : les écrans sont remontés dans la nouvelle allure
  let perdu = $state(false)        // le serveur ne répond plus
  let repris = $state(false)       // un autre écran télé a été allumé après celui-ci
  let versionLue = -1
  let verrou = null

  // Ultron (phase 4, constat 2) : une lecture à la fois, et jamais une réponse plus ancienne que la dernière vue
  // (sinon {#key etat.version} remonterait une animation et rejouerait son son)
  let enLecture = false
  async function lire() {
    if ((document.hidden && !apercu) || enLecture) return
    enLecture = true
    try {
      const e = await api.get('/api/tele' + (allume && !apercu ? `?onglet=${encodeURIComponent(onglet)}${document.querySelector('[data-sachet], [data-arrivee], [data-arrivee-spectacle], [data-ouverture]') ? '&joue=1' : ''}` : ''))
      perdu = false
      if (e.version < versionLue) return
      if (allume && !apercu && e.maitre === false && !repris) { repris = true; sons.arreterTout() }
      // la soirée est relue à chaque commande (nom, images, lien) et quand elle change
      if (e.soiree_id && (e.version !== versionLue || soiree?.id !== e.soiree_id)) soiree = await api.get(`/api/soirees/${e.soiree_id}`)
      if (!e.soiree_id) soiree = null
      if (!apercu) sons.pourEmission(soiree?.emission)          // 1.75 : les musiques de l'émission affichée
      versionLue = e.version
      suivreServeur(e.habillage)                         // 1.51 : l'habillage de la soirée, pris avant d'afficher
      poserDouze(e.douze)
      filmer.vers = !apercu && allume && e.regarde ? `/api/tele/vue?onglet=${encodeURIComponent(onglet)}` : ''
      habillage = ID
      if (volume.nom && volume.nom !== E.decor.scene) liberer()          // 1.59 : l'habillage a changé : la 3D rend sa mémoire
      etat = e
    } catch { perdu = true } finally { enLecture = false }
  }

  async function garderEcran() {
    try { if ('wakeLock' in navigator && !document.hidden) verrou = await navigator.wakeLock.request('screen') } catch { /* refusé (http) : tant pis */ }
  }

  async function allumer() {
    sons.debloquer()                                    // le geste qui permet le son pour toute la soirée
    generique.amorcer()                                 // 1.21 : et le son du générique de l'ouverture
    try { await document.documentElement.requestFullscreen?.() } catch { /* refusé : la touche F11 fait pareil */ }
    garderEcran()
    try {
      await api.post('/api/tele', { action: 'allumer', onglet })
      allume = true
      repris = false
      versionLue = -1
      await lire()
    } catch { perdu = true }
  }

  function visibilite() { if (!document.hidden && allume) { garderEcran(); lire() } }

  $effect(() => { if ((!apercu && allume) || visite) sons.consignes(repris || !['accueil', 'emission'].includes(etat?.ecran) ? null : etat?.deroule?.phase === 'mode_emploi' && etat.deroule.chanson && etat.deroule.reste_ms < etat.deroule.chanson.duree_ms + 1200 ? null : etat?.deroule?.phase) })

  // 1.75 : la visite montre les jumeaux à part : la musique d'attente du dévoilement y continue (muette dans « Voir animé »)
  // 1.84.2 : `auxJumeaux`, pas `etat` : il change à chaque lecture, et la musique repartait de zéro toutes les secondes
  const auxJumeaux = $derived(!!visite && etat?.ecran === 'jumeaux')
  $effect(() => { if (!auxJumeaux) return; sons.boucle('attente', { montee: 1.5 }); return () => sons.arreter('attente') })

  // 1.71 : la chanson du mode d'emploi, lue d'avance pendant les arrivées
  $effect(() => { const c = etat?.deroule?.chanson; if (!apercu && allume && !repris && c) chansonDAvance(c.nom, c.version) })
  // 1.72 : le générique et le film, lus en entier pendant le mode d'emploi (relus s'ils changent : une photo d'arrivée de dernière minute)
  const avantGenerique = $derived(!apercu && allume && !repris && ['mode_emploi', 'depart'].includes(etat?.deroule?.phase) ? etat.soiree_id : null)
  $effect(() => {
    const id = avantGenerique
    if (!id) return
    import('$lib/monde.json').catch(() => {})
    const preparer = () => api.get(`/api/soirees/${id}/ouverture`).then((d) => { if (avantGenerique === id) generique.davance(generique.aLire(d)) }).catch(() => {})
    preparer()
    const minuterie = setInterval(preparer, 4000)
    return () => clearInterval(minuterie)
  })

  // 1.70 : la vidéo du dévoilement est prête : elle est lue d'avance, pour partir sans attendre le réseau
  $effect(() => { const v = etat?.deroule?.video; if (!apercu && allume && !repris && v?.etat === 'prete' && etat.soiree_id) precharger(etat.soiree_id, v.version) })

  // 1.48 : l'essai du salon : un son toutes les trois secondes, jusqu'à la réponse sur le téléphone
  $effect(() => {
    if (apercu || !allume || repris || etat?.ecran !== 'controle' || etat.controle?.etape !== 'son') return
    const sonner = () => sons.jouer('douze', { force: true })
    sonner()
    const id = setInterval(sonner, 3000)
    return () => clearInterval(id)
  })

  let minuterie
  onMount(() => {
    if (apercu) lire()
    // 1.47 : ouvert par le programme du PC (« /?ecran=auto#/tele »), dans un navigateur qui permet le son sans clic
    else if (new URLSearchParams(location.search).get('ecran') === 'auto') allumer()
    minuterie = setInterval(() => { if (apercu || allume) lire() }, 1000)
  })
  onDestroy(() => { filmer.vers = ''; clearInterval(minuterie); try { verrou?.release() } catch { /* rien */ } })

  // ce qui est joué : rien tant que l'écran n'est pas allumé (sauf l'aperçu), rien s'il a été repris ailleurs
  let actif = $derived(apercu || (allume && !repris))
  let ecran = $derived(etat && actif ? etat.ecran : null)
  let mode = $derived(visite ? 'visite' : apercu ? 'apercu' : 'ecran')

  // 1.75 : la vidéo avant le dévoilement, lue d'avance pendant l'émission ; Devoilement.svelte l'efface quand il part
  const enScene = $derived(!apercu && allume && !repris)
  const avantVideo = $derived(etat?.deroule?.avant && avant.panne !== cleDe(etat.deroule.avant) ? etat.deroule.avant : null)
  const videoIci = $derived(ecran === 'preparation' && etat?.deroule?.phase === 'preparation_devoilement' && !!avantVideo)
  $effect(() => { if (enScene && avantVideo) prechargerAvant(avantVideo) })
  $effect(() => {
    if (enScene && videoIci) montrerAvant(avantVideo)
    else if (!enScene || ecran !== 'devoilement') partirAvant()
  })
  // 1.75 : « Essayer cette émission » (Réglages) : ses extraits par-dessus la veille
  const essaiIci = $derived(enScene && etat?.essai ? etat.essai : null)

  // 1.72 : « On veut les notes ! » tant que l'hôte n'a pas lancé ; l'écran du dévoilement prend la suite et l'arrête quand les lampes sont prêtes
  const chant = $derived(ecran === 'preparation' && etat?.deroule?.phase === 'preparation_devoilement' && !videoIci)
  $effect(() => {
    if (visite ? false : apercu || !allume) return
    if (chant) api.get('/api/reglages').then(({ reglages }) => sons.regler(reglages)).catch(() => {}).finally(() => { if (chant) sons.chanter(true) })
    else if (ecran !== 'devoilement') sons.chanter(false)
  })

  // 1.69 : la préparation, l'essai du salon et « Place à l'émission », joués par un décor dessiné à plat ; rien sinon
  let finBascule = 0
  $effect.pre(() => { if (etat?.deroule?.phase === 'bascule') finBascule = Date.now() + (etat.deroule.reste_ms ?? 0) })
  const cleMessage = $derived.by(() => {
    if (!etat || !['ecran', 'visite'].includes(mode) || !habillage || !estPlat(E.decor.scene)) return ''
    if (chant) return ''
    if (ecran === 'preparation') return 'preparation|soiree'
    if (ecran === 'controle') return `controle|${etat.controle?.etape === 'son' ? 'son' : 'image'}`
    return ecran === 'emission' ? `emission|${etat.deroule?.phase === 'bascule' ? etat.deroule.appli : ''}` : ''
  })
  const message = $derived.by(() => {
    if (!cleMessage) return null
    const [quoi, v] = cleMessage.split('|')
    return { cle: cleMessage, moment: quoi === 'emission' ? M.emission : M.preparation, donnees: deEcran(quoi === 'emission'
      ? { appli: v, consigne: v ? '' : 'Remets la télé et choisis le direct.', direct: { reste: () => (v ? Math.max(0, (finBascule - Date.now()) / 1000) : null) } } : { variante: v }) }
  })
</script>

<svelte:document onvisibilitychange={visibilite} />

<div class="tele" data-tele={apercu ? 'apercu' : 'ecran'} data-ecran={ecran ?? ''}>
  {#if !apercu && !allume}
    <!-- à chaque chargement (F5, mise à jour de Windows…) : le clic qui débloque le son -->
    <div class="fixed inset-0 grid place-items-center bg-[var(--e-nuit,#0b0a09)] p-6 text-center">
      <div>
        <p class="flex justify-center" style="font-size: clamp(6rem, 30vh, 14rem); line-height: 1"><Logo /></p>
        <BoutonNu class="nu-tele-allumer mt-8" onclick={allumer} data-allumer>Allumer l'écran télé</BoutonNu>
        <p class="mt-4 text-secondaire text-muted-foreground">Ensuite, tout se pilote depuis la télécommande du téléphone (écran Soirée).</p>
      </div>
    </div>
  {:else if repris}
    <div class="fixed inset-0 grid place-items-center bg-[var(--e-nuit,#0b0a09)] p-6 text-center" data-repris>
      <div>
        <p class="text-grand font-light">Écran repris ailleurs</p>
        <p class="mt-2 text-secondaire text-muted-foreground">Un autre écran télé a été allumé : celui-ci se tait.</p>
        <BoutonNu class="nu-tele-allumer mt-6" onclick={allumer}>Reprendre ici</BoutonNu>
      </div>
    </div>
  {:else}{#key habillage}{#if ecran === 'eteint' && soiree}
    {#key etat.version}<Lancement {soiree} tele />{/key}
  {:else if ecran === 'projecteurs'}
    <div class="fixed inset-0 bg-[var(--e-nuit,#0b0a09)]"></div>
    {#key etat.version}<Ouverture toujours />{/key}
  {:else if ecran === 'accueil' && soiree}
    {#key soiree.id}<Accueil {soiree} tele={mode} ouvertureTele={etat.ouverture} deroule={etat.deroule} relire={lire} />{/key}
  {:else if chant}
    <div class="fixed inset-0" data-preparation-tele>{#if !videoIci}<Chant leger={apercu && !visite} />
      {:else if apercu}<div class="grid h-full place-items-center bg-black" data-avant-apercu><p class="text-[clamp(3rem,8vw,4.5rem)] font-light">Vidéo avant le dévoilement</p></div>{/if}</div>
  {:else if ecran === 'preparation' || ecran === 'emission' || ecran === 'controle'}
    <!-- 1.46 : pendant que le salon se prépare, puis le passage à la télé. 1.48 : et l'essai du salon avant la soirée -->
    <div class="message" data-preparation-tele={ecran === 'preparation' ? '' : null} data-emission={ecran === 'emission' ? '' : null} data-controle={ecran === 'controle' ? etat.controle?.etape ?? '' : null}>
      <Trame leger={apercu && !visite} nom="message" cle={ecran} />
      <div class="texte" data-trou>
        {#if ecran === 'preparation'}
          <p class="grand titre-tele">La soirée se prépare</p>
        {:else if ecran === 'controle'}
          <p class="grand titre-tele">{etat.controle?.etape === 'son' ? 'Tu entends ?' : 'Essai du salon'}</p>
          <p class="petit">{etat.controle?.etape === 'son' ? 'Réponds sur le téléphone.' : "Tout revient comme avant à la fin de l'essai."}</p>
        {:else if etat.deroule?.phase === 'bascule'}
          <p class="grand titre-tele">{etat.deroule.appli === 'Plex' ? "Place à l'émission" : 'Place au direct'}</p>
          <p class="petit">{etat.deroule.appli} s'ouvre dans <strong class="or-tele">{Math.ceil((etat.deroule.reste_ms ?? 0) / 1000)} s</strong></p>
        {:else}
          <p class="grand titre-tele">Place à l'émission</p>
          <p class="petit">Remets la télé et choisis le direct.</p>
        {/if}
      </div>
    </div>
    <!-- 1.69 : un décor dessiné à plat joue aussi ces écrans -->
    {#if message}{#key message.cle}<EcranDessin moment={message.moment} donnees={message.donnees} nom={ecran} />{/key}{/if}
  {:else if ecran === 'jumeaux' && soiree}          <!-- la visite seulement : ailleurs, le dévoilement y passe lui-même -->
    <EcranJumeaux soiree={soiree.id} tele={mode} debout={etat.debout} />
  {:else if ecran === 'devoilement' && soiree}
    {#key soiree.id}<Devoilement soiree={soiree.id} tele={mode} />{/key}
  {:else}
    <!-- veille (ou rien de lu encore) : le « 12 » parmi les cœurs (1.44), rien de la soirée -->
    <div class="fixed inset-0 grid place-items-center bg-[var(--e-nuit,#0b0a09)]" data-veille>
      <Trame leger={apercu && !visite} nom="attente" cle="veille" />
      <p class="relative" data-trou style="font-size: clamp(6rem, 34vh, 16rem); line-height: 1"><Logo sobre /></p>
    </div>
  {/if}{/key}{/if}

  {#if avant.visible && enScene}<AvantVideo />{/if}
  {#if essaiIci}{#key essaiIci.version}<MontrerAppli tv court emission={essaiIci.emission} onferme={() => api.post('/api/tele/essai-fini').then(lire).catch(() => {})} />{/key}{/if}
  {#if perdu && !apercu && allume}
    <p class="perdu" role="status">Connexion perdue…</p>
  {/if}
</div>

<style>
  .tele { cursor: none; }
  :global(.nu-tele-allumer) {
    cursor: pointer; border-radius: 999px; background: var(--primary); color: var(--primary-foreground);
    padding: 1rem 2.25rem; font-size: 1.35rem; font-weight: 600;
  }
  :global(.nu-tele-allumer):focus-visible { outline: 3px solid var(--ring); outline-offset: 4px; }
  .message { position: fixed; inset: 0; display: grid; place-content: center; justify-items: center; gap: 1.5vh; background: var(--e-nuit,#0b0a09); text-align: center; }
  .message .texte { position: relative; max-width: 84vw; }
  .message .grand { font-size: clamp(2.2rem, 11.5vh, 9rem); }
  .message .petit { margin-top: 1.6vh; font-size: clamp(1rem, 3.8vh, 2.6rem); color: var(--e-doux,#e4d8d1); }
  .perdu {
    position: fixed; right: 1rem; bottom: 1rem; z-index: 90; border-radius: 999px; background: rgb(0 0 0 / 0.7);
    padding: 0.35rem 0.9rem; font-size: 0.8rem; color: var(--muted-foreground);
  }
</style>
