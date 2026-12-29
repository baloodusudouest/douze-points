<script>
  // 1.20 : la télécommande, sur le téléphone de l'hôte. Elle pilote l'écran télé (#/tele, ouvert sur le PC et recopié
  // sur la télé) par POST /api/tele, et les pas du dévoilement par POST …/pas (que l'écran télé relit chaque seconde).
  // En haut, l'aperçu miniature : la même page, réduite, muette et en lecture seule (#/tele?apercu=1). Il peut avoir
  // quelques secondes d'écart avec la télé (chaque copie découvre les arrivées de son côté) : choix accepté.
  import { onMount, onDestroy } from 'svelte'
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import Pilote from '$lib/Pilote.svelte'

  let { soiree, onferme, onlocal = null } = $props()     // onlocal(quoi) : jouer l'écran sur cet appareil, sans la télé

  let pilotee = $state(soiree.id)      // la soirée que pilotent les boutons (choisie dans « Écran »)
  let s = $state(soiree)
  let soirees = $state([])
  let tele = $state(null)              // GET /api/tele
  let dv = $state(null)                // GET …/devoilement, pendant le dévoilement
  let erreur = $state('')
  let occupe = $state(false)
  let largeur = $state(320)
  const adresseTele = `${location.origin}/#/tele`

  async function lireTout() {
    try { tele = await api.get('/api/tele?regarde=1') } catch { /* plus tard */ }
    try {
      s = await api.get(`/api/soirees/${pilotee}`)
      if (s.etat === 'devoilement' || s.etat === 'devoilee') dv = await api.get(`/api/soirees/${pilotee}/devoilement`)
      else dv = null
      deroule = await api.get(`/api/soirees/${pilotee}/deroule`)
    } catch { /* plus tard */ }
  }
  async function lireSoirees() {
    try { soirees = (await api.get('/api/soirees')).filter((x) => ['brouillon', 'ouverte', 'devoilement'].includes(x.etat)) } catch { /* plus tard */ }
  }

  const ordrePC = (ordre) => faire(() => api.post('/api/pc/essai', { ordre }))

  async function faire(fonction) {
    erreur = ''
    occupe = true
    try { await fonction() } catch (e) { erreur = e.message }
    occupe = false
    await lireTout()
  }
  const commande = (corps) => faire(async () => { tele = await api.post('/api/tele', { soiree_id: pilotee, ...corps }) })
  const geste = (corps) => faire(() => api.post(`/api/soirees/${pilotee}/deroule`, corps))
  // 1.47 : revenir en arrière, avec un second geste (la version vue au moment du choix : jamais deux pas d'un coup)
  let deroule = $state(null)
  let reculer = $state('')
  const NOMS_PHASES = { programmation: 'Programmation', preparation: 'Lancement', accueil: 'Accueil', ouverture: 'Générique', mode_emploi: "Mode d'emploi", depart: 'Départ du générique', emission: 'Émission', preparation_devoilement: 'Dévoilement, du début', jumeaux: 'Jumeaux de vote' }
  let efface = $derived(['devoilement', 'jumeaux'].includes(deroule?.phase))
  const confirmerRecul = async () => { await geste({ action: 'reculer', debut: reculer === 'debut', vu: deroule.version }); reculer = '' }
  const pas = (action) => faire(async () => { await api.post(`/api/soirees/${pilotee}/pas`, { action }) })

  function choisir(e) { pilotee = Number(e.currentTarget.value); lireTout() }

  let minuterie
  onMount(() => { lireTout(); lireSoirees(); minuterie = setInterval(lireTout, 1500) })
  onDestroy(() => clearInterval(minuterie))

  const NOMS_ECRANS = { veille: 'Veille', eteint: 'Démarrage (le 12 éteint)', projecteurs: 'Projecteurs', accueil: 'Accueil (QR code)', devoilement: 'Dévoilement', preparation: 'Préparation', emission: 'Place à l\'émission' }
  let surLaTele = $derived(tele ? (tele.soiree_id === pilotee || tele.ecran === 'veille' ? NOMS_ECRANS[tele.ecran] : `${NOMS_ECRANS[tele.ecran]}, autre soirée`) : '…')
  let auto = $derived(dv?.auto ?? null)
  let fin = $derived(dv?.marche?.fin ?? 0)
  let pasDv = $derived(dv?.pas ?? 0)
  let etatPas = $derived(dv && s.etat === 'devoilement'
    ? `Pas ${Math.min(pasDv, fin)} sur ${fin}${auto?.actif && auto.pause ? ' · en pause' : ''}`
    : (s.etat === 'devoilee' ? 'Dévoilement terminé' : ''))
  let echelle = $derived(largeur / 1920)
  const NOMS_ETAPES = { generique: 'générique', carte: 'carte et faisceaux', zooms: 'les invités', convergence: 'chez nous', douze: 'le 12' }
  let enCoursOuverture = $derived(!!(tele?.ouverture && tele.soiree_id === pilotee && NOMS_ETAPES[tele.ouverture.etape]))
</script>

<div class="fixed inset-0 z-30 overflow-y-auto bg-background" data-telecommande>
  <div class="mx-auto max-w-md px-[max(1rem,env(safe-area-inset-left))] pt-[calc(1rem+env(safe-area-inset-top))] pb-[calc(2rem+env(safe-area-inset-bottom))]">
    <header class="flex items-start gap-3">
      <div class="min-w-0 flex-1">
        <h1 class="titre">Télécommande</h1>
        <p class="truncate text-secondaire text-muted-foreground">{s.nom}</p>
      </div>
      <Button variant="outline" onclick={onferme}>Fermer</Button>
    </header>

    <!-- 1.46 : l'étape en cours et son seul gros bouton ; tout le reste est dans « Dépannage » -->
    <div class="mt-4">{#key pilotee}<Pilote soiree={pilotee} onchange={lireTout} />{/key}</div>

    <!-- l'aperçu : la page de l'écran télé en 1920 × 1080, réduite à la largeur du téléphone -->
    <div class="apercu mt-4" bind:clientWidth={largeur} style="height: {Math.round(largeur * 9 / 16)}px">
      <!-- 1.60 : un décor en 3D : l'image envoyée par la télé ; les autres écrans : la même page, réduite -->
      {#if tele?.vue}<img src="/api/tele/vue?v={tele.vue}" alt="Ce que montre la télé" data-vue-tele />{:else}
      <iframe src="/#/tele?apercu=1" title="Aperçu de l'écran télé" tabindex="-1" loading="eager"
              style="width: 1920px; height: 1080px; transform: scale({echelle})"></iframe>{/if}
    </div>
    <p class="voyant mt-3" data-connecte={tele?.connecte ? 'oui' : 'non'} role="status">
      <span class="point" aria-hidden="true"></span>
      {#if tele?.connecte}Écran de la télé allumé · {surLaTele}{:else}Aucun écran télé{/if}
    </p>
    {#if erreur}<p class="mt-3 rounded-xl border border-destructive/60 px-4 py-2 text-secondaire" role="alert">{erreur}</p>{/if}

    {#if s.etat === 'devoilement'}
      <section class="bloc" aria-labelledby="t-pas">
        <h2 id="t-pas" class="sous-titre">Défilement</h2>
        {#if etatPas}<p class="mb-2 text-secondaire text-muted-foreground" data-pas>{etatPas}</p>{/if}
        <div class="grille">
          <Button variant="outline" size="lg" disabled={occupe || pasDv <= 0} onclick={() => pas('revenir')} data-revenir>Revenir</Button>
          <Button variant="outline" size="lg" disabled={occupe || pasDv >= fin} onclick={() => pas('suivant')} data-suivant>Suivant</Button>
          {#if auto?.actif}
            <Button variant="outline" disabled={occupe} onclick={() => pas(auto.pause ? 'reprendre' : 'pause')}>{auto.pause ? 'Reprendre' : 'Pause'}</Button>
          {/if}
          {#if pasDv >= fin}
            <Button variant="outline" disabled={occupe} onclick={() => commande({ action: 'jumeaux' })}>Jumeaux de vote</Button>
          {/if}
        </div>
      </section>
    {/if}

    <!-- « Dépannage » : par symptôme (Conseil, 24/12/2026) -->
    <details class="mt-6 rounded-2xl border bg-card">
      <summary class="cursor-pointer px-4 py-3 font-medium">Dépannage</summary>
      <div class="grid gap-5 px-4 pt-1 pb-4" data-depannage>
        <section>
          <h3 class="font-medium">Rien à la télé, ou « Aucun écran télé »</h3>
          <p class="aide">Sur le PC, ouvre <span class="font-mono text-foreground break-all">{adresseTele}</span>, clique « Allumer l'écran télé », puis relance la recopie avec AirParrot.</p>
          <p class="aide">Avec le programme du PC (Réglages), ces deux gestes se font seuls au lancement et au dévoilement ; ici, à la demande :</p>
          <div class="grille mt-2">
            <Button variant="outline" disabled={occupe} onclick={() => ordrePC('recopier')} data-pc-recopier>Écran et AirParrot</Button>
            <Button variant="outline" disabled={occupe} onclick={() => ordrePC('couper')} data-pc-couper>Couper la recopie</Button>
          </div>
        </section>
        {#if deroule?.precedente}
        <section data-reculer>
          <h3 class="font-medium">Revenir en arrière</h3>
          <p class="aide">Les notes, les classements et les arrivées restent.{efface ? ' Le dévoilement est annulé : les points seront recalculés au prochain.' : ''}</p>
          {#if reculer}
            <p class="mt-2">{reculer === 'debut' ? 'Repasser en préparation de la soirée (Programmation) ?' : `Revenir à « ${NOMS_PHASES[deroule.precedente]} » ?`}</p>
            <div class="grille mt-2">
              <Button disabled={occupe} onclick={confirmerRecul} data-reculer-oui>Oui, revenir</Button>
              <Button variant="outline" onclick={() => (reculer = '')}>Non</Button>
            </div>
          {:else}
            <div class="grille mt-2">
              <Button variant="outline" class="h-auto whitespace-normal" disabled={occupe} onclick={() => (reculer = 'pas')} data-reculer-pas>Étape précédente&nbsp;: {NOMS_PHASES[deroule.precedente]}</Button>
              {#if deroule.precedente !== 'programmation'}<Button variant="outline" class="h-auto whitespace-normal" disabled={occupe} onclick={() => (reculer = 'debut')} data-reculer-debut>Préparation de la soirée</Button>{/if}
            </div>
          {/if}
        </section>
        {/if}
        {#if s.habillage}
        <section>
          <h3 class="font-medium">Le décor gêne ou rame</h3>
          <p class="aide">Habillage en cours : « {s.habillage.donnees.nom} ». Les cœurs reviennent en une seconde ; les points et les temps ne bougent pas. Pendant le dévoilement, on ne peut plus le reprendre.</p>
          <div class="grille mt-2">
            <Button variant="outline" disabled={occupe} onclick={() => faire(() => api.post(`/api/soirees/${pilotee}/habillage/coeurs`, {}))} data-coeurs>Revenir aux cœurs</Button>
          </div>
        </section>
        {/if}
        {#if s.etat === 'brouillon' || s.etat === 'ouverte' || s.etat === 'devoilement'}
        <section>
          <h3 class="font-medium">La télé montre le mauvais écran</h3>
          <div class="grille mt-2">
            <Button variant="outline" disabled={occupe || s.etat !== 'ouverte'} onclick={() => geste({ action: 'aller', cible: 'accueil' })} data-accueil>Revenir à l'accueil</Button>
            <Button variant="outline" disabled={occupe || s.etat !== 'ouverte'} onclick={() => geste({ action: 'aller', cible: 'emission' })} data-emission-aller>Passer à l'émission</Button>
            <Button variant="outline" disabled={occupe || s.etat !== 'devoilement'} onclick={() => commande({ action: 'afficher', ecran: 'devoilement' })}>Dévoilement</Button>
            <Button variant="outline" disabled={occupe} onclick={() => commande({ action: 'afficher', ecran: 'veille' })}>Veille</Button>
          </div>
        </section>
        {/if}
        {#if s.etat === 'ouverte'}
        <section>
          <h3 class="font-medium">Le générique s'est mal passé</h3>
          <div class="grille mt-2">
            <Button variant="outline" disabled={occupe || !tele?.connecte} onclick={() => commande({ action: 'ouverture', geste: 'rejouer' })} data-rejouer-ouverture>Rejouer le générique</Button>
            <Button variant="outline" disabled={occupe || !enCoursOuverture} onclick={() => commande({ action: 'ouverture', geste: 'etape' })} data-passer-etape>Passer une séquence</Button>
          </div>
          {#if enCoursOuverture}<p class="aide" data-etape-ouverture={tele.ouverture.etape}>En cours : {NOMS_ETAPES[tele.ouverture.etape]}</p>{/if}
        </section>
        {/if}
        {#if s.lien}
        <section>
          <h3 class="font-medium">Un retardataire n'a plus de QR code</h3>
          <p class="aide">Fais-lui scanner celui-ci, une fois sur le Wi-Fi de la maison.</p>
          <img src="/api/soirees/{pilotee}/qr.svg" alt="QR code pour un retardataire" class="mt-2 w-44 rounded-xl" loading="lazy" />
        </section>
        {/if}
        {#if onlocal && pilotee === soiree.id}
        <section>
          <h3 class="font-medium">Le PC est en panne</h3>
          <p class="aide">Joue la soirée sur cet appareil et recopie son écran sur l'Apple TV (paysage).</p>
          <div class="grille mt-2">
            {#if s.etat === 'brouillon' || s.etat === 'ouverte'}<Button variant="outline" onclick={() => onlocal('accueil')} data-local="accueil">Accueil ici</Button>{/if}
            {#if s.etat === 'ouverte' || s.etat === 'devoilement'}<Button variant="outline" onclick={() => onlocal('devoilement')} data-local="devoilement">Dévoilement ici</Button>{/if}
          </div>
        </section>
        {/if}
        {#if soirees.length > 1}
        <section>
          <label class="font-medium" for="t-soiree">Ce n'est pas la bonne soirée</label>
          <select id="t-soiree" class="saisie mt-2 w-full" value={pilotee} onchange={choisir}>
            {#each soirees as x (x.id)}<option value={x.id}>{x.nom}</option>{/each}
          </select>
        </section>
        {/if}
      </div>
    </details>
  </div>
</div>

<style>
  .apercu { position: relative; overflow: hidden; border-radius: 0.9rem; border: 1px solid var(--border); background: #0b0a09; }
  .apercu img { display: block; width: 100%; height: 100%; object-fit: cover; }
  .apercu iframe { position: absolute; top: 0; left: 0; transform-origin: 0 0; border: 0; pointer-events: none; }
  .voyant { display: flex; align-items: center; gap: 0.5rem; font-size: 0.9rem; }
  .voyant .point { width: 0.65rem; height: 0.65rem; border-radius: 999px; background: var(--muted-foreground); }
  .voyant[data-connecte='oui'] .point { background: #3fbf7f; box-shadow: 0 0 0 4px rgb(63 191 127 / 0.2); }
  .bloc { margin-top: 1.5rem; }
  .sous-titre { margin-bottom: 0.5rem; font-size: 0.8rem; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase; color: var(--muted-foreground); }
  .aide { margin-top: 0.25rem; font-size: 0.9rem; color: var(--muted-foreground); }
  .grille { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; }
  .grille :global(button) { min-height: 3rem; }
</style>
