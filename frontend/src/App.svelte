<script>
  // Régie de Douze points (charte commune 0.17.0). Navigation : rail à gauche sur PC, barre d'icônes collée en bas sur iPhone
  // (lib/components/Rail.svelte). Ordre : « À traiter » en premier (avec son nombre), l'écran de travail « Soirées », puis
  // « Connexion » et « Réglages » en dernier (format.md § 1). L'appli s'ouvre sur « Soirées » (ECRAN_PRINCIPAL) ; une
  // adresse précise ouvre toujours l'écran demandé. Les écrans des invités sont dans src/invite (voir main.js).
  import CalageHymne from './pages/CalageHymne.svelte'
  import { onMount } from 'svelte'
  import { fly } from 'svelte/transition'
  import Mic from '@lucide/svelte/icons/mic-vocal'
  import SlidersHorizontal from '@lucide/svelte/icons/sliders-horizontal'
  import Network from '@lucide/svelte/icons/network'
  import Clapperboard from '@lucide/svelte/icons/clapperboard'
  import ListTodo from '@lucide/svelte/icons/list-todo'
  import { api } from '$lib/api.js'
  import { NOM_APPLI, ICONE_APPLI, ECRAN_PRINCIPAL } from '$lib/config.js'
  import Rail from '$lib/components/Rail.svelte'
  import Changelog from '$lib/components/Changelog.svelte'
  import Ouverture from '$lib/Ouverture.svelte'
  import Connexion from './pages/Connexion.svelte'
  import Soiree from './pages/Soiree.svelte'
  import Reglages from './pages/Reglages.svelte'
  import Habillage from './pages/Habillage.svelte'
  import EcranConnexion from './pages/EcranConnexion.svelte'
  import ATraiter from './pages/ATraiter.svelte'
  import { installer as installerSons, taire } from '$lib/sons.js'
  import { passerEnLectureSeule } from '$lib/api.js'
  import Tele from './pages/Tele.svelte'
  import Visite from './pages/Visite.svelte'
  import DemoInvite from './pages/DemoInvite.svelte'
  import FilmAuto from '$lib/FilmAuto.svelte'

  // 1.82 : « Habillage des émissions » et les calages ont quitté les Réglages : un ancien lien mène au bon écran
  const ancien = (h) => h.replace(/^#\/reglages\/calage(?![a-z])/, '#/habillage/calage').replace(/^#\/reglages\?(?=.*emission=)/, '#/habillage?')
  function rediriger() { const neuf = ancien(location.hash); if (neuf !== location.hash) history.replaceState(null, '', neuf) }
  rediriger()

  // Menu : À traiter, puis le travail de l'appli, puis Connexion et Réglages
  const onglets = [
    { page: 'a-traiter', nom: 'À traiter', icone: ListTodo },
    { page: 'soirees', nom: 'Soirées', icone: Mic },
    { page: 'habillage', nom: 'Habillage', icone: Clapperboard },          // 1.82 : sons, vidéos et décors
    { page: 'connexion', nom: 'Connexion', icone: Network },
    { page: 'reglages', nom: 'Réglages', icone: SlidersHorizontal },
  ]

  // 1.20 : « #/tele » est l'écran télé (PC recopié sur la télé), sans rail ni pilule ; « #/tele?apercu=1 » est son
  // aperçu dans la télécommande : muet et en lecture seule dès le départ (Ultron, constats 1, 4 et 12).
  const ecranTele = location.hash.startsWith('#/tele')
  const visite = ecranTele && /[?&]visite=1/.test(location.hash)          // 1.53 : « Voir animé » (pages/Visite.svelte)
  const filmInvite = ecranTele ? (location.hash.match(/[?&]film=(\w+)/)?.[1] ?? '') : ''          // 1.77 : lib/filmInvite.js
  const demoInvite = ecranTele ? (location.hash.match(/[?&]invite=(\w+)/)?.[1] ?? '') : ''          // 1.75 : pages/DemoInvite.svelte
  const apercu = visite || !!demoInvite || (ecranTele && /[?&]apercu=1/.test(location.hash))
  const sonore = visite && /[?&]son=1/.test(location.hash)                // 1.75 : « Montrer l'application » : la visite, avec le son
  if (apercu) { if (!sonore) taire(); passerEnLectureSeule() }

  let connecte = $state(null) // null : on ne sait pas encore
  let session = $state({ version: '' })
  let page = $state(lirePage())
  // 1.31 : « #/habillage/calage » : la page de calage de l'hymne (sous Réglages jusqu'à la 1.82) ; 1.41 : « …/calage-devoilement »
  let sous = $state(lireSous())
  function lireSous() { return location.hash.replace('#/', '').split('?')[0].split('/')[1] ?? '' }
  const calage = $derived(sous.match(/^calage(-devoilement|-sachet)?(?:_(demi1|demi2|finale))?$/))          // 1.75 : « …/calage_demi1 »
  let changelog = $state(false)
  let retourFocus = $state(null)
  function ouvrirChangelog() { retourFocus = document.activeElement; changelog = true }

  // « #/soiree/<id> » (le lien envoyé à carnet) ouvre cette soirée : c'est l'écran Soirées. Une adresse inconnue est
  // réécrite vers l'écran principal, pour que l'adresse affichée dise vrai.
  function lirePage() {
    const p = location.hash.replace('#/', '').split('?')[0].split('/')[0]
    if (p === 'soiree') return 'soirees'
    if (p === 'tele') return ECRAN_PRINCIPAL          // 1.47 : l'adresse de l'écran télé reste (F5 ramenait à la régie)
    if (!p) return ECRAN_PRINCIPAL
    if (onglets.some((o) => o.page === p)) return p
    history.replaceState(null, '', '#/' + ECRAN_PRINCIPAL)
    return ECRAN_PRINCIPAL
  }

  async function verifier() {
    try {
      const s = await api.get('/api/session')
      session = s
      connecte = s.connecte
    } catch {
      connecte = false
    }
  }

  async function deconnecter() {
    try { await api.post('/api/deconnexion') } catch { /* déjà déconnecté */ }
    connecte = false
  }

  // Le nombre de choses à traiter, sur l'entrée « À traiter » (le même que celui de l'Anneau)
  let aTraiter = $state(0)
  async function compter() { try { aTraiter = (await api.get('/api/maison/a-traiter')).total ?? 0 } catch { /* plus tard */ } }
  const entrees = $derived(onglets.map((o) => (o.page === 'a-traiter' && aTraiter > 0 ? { ...o, compteur: aTraiter } : o)))
  // 1.11.0 : les sons de la télé (lib/sons.js) : le contexte audio naît au premier geste sur la régie (jamais sur la
  // page des invités, qui n'importe pas sons.js)
  onMount(() => {
    if (!apercu) installerSons()
    verifier().then(() => { if (connecte && !ecranTele) compter() })
    const id = setInterval(() => { if (connecte && !ecranTele) compter() }, 60000)
    return () => clearInterval(id)
  })
</script>

{#if !ecranTele}<Ouverture />{/if}
<!-- 1.39 : la vidéo de l'ouverture se refait seule après la photo apéro (jamais dans l'aperçu de la télécommande) -->
{#if connecte && !apercu}<FilmAuto tele={ecranTele} />{/if}

<svelte:window onhashchange={() => { if (location.hash.startsWith('#/tele') !== ecranTele) location.reload(); else { rediriger(); page = lirePage(); sous = lireSous() } }} />

{#if connecte === false}
  {#if apercu}<p class="grid h-screen place-items-center bg-black text-muted-foreground">Connexion nécessaire.</p>
  {:else}<Connexion onconnecte={verifier} />{/if}
{:else if connecte && demoInvite}
  <DemoInvite etape={demoInvite} film={filmInvite} />
{:else if connecte && visite}
  <Visite {sonore} />
{:else if connecte && ecranTele}
  <Tele {apercu} />
{:else if connecte}
  <!-- Modale ouverte : tout le reste est inerte -->
  <div class="md:pl-52 print:pl-0" inert={changelog}>
    <div class="print:hidden"><Rail nom={NOM_APPLI} icone={ICONE_APPLI} {entrees} {page} version={session.version} onversion={ouvrirChangelog} /></div>

    <main
      class="mx-auto max-w-5xl px-[max(1rem,env(safe-area-inset-left))] pt-[calc(1.25rem+env(safe-area-inset-top))] pb-[calc(6rem+env(safe-area-inset-bottom))] md:px-8 md:pt-8 md:pb-10"
    >
      {#key page + '/' + sous}
        <div in:fly={{ y: 6, duration: 180 }}>
          {#if page === 'a-traiter'}
            <ATraiter onmaj={(n) => (aTraiter = n)} ondeconnecte={() => (connecte = false)} />
          {:else if page === 'habillage' && calage}
            <CalageHymne sorte={calage[1]?.slice(1) ?? 'hymne'} emission={calage[2] ?? ''} />
          {:else if page === 'habillage'}
            <Habillage {session} {sous} />
          {:else if page === 'reglages'}
            <Reglages {session} {deconnecter} onversion={ouvrirChangelog} />
          {:else if page === 'connexion'}
            <EcranConnexion ondeconnecte={() => (connecte = false)} />
          {:else}
            <Soiree ondeconnecte={() => (connecte = false)} />
          {/if}
        </div>
      {/key}
    </main>
  </div>
  <Changelog ouvert={changelog} retour={retourFocus} onferme={() => (changelog = false)} />
{/if}
