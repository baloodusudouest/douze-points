<script>
  // 1.20 : la télécommande, sur le téléphone de l'hôte. Elle pilote l'écran télé (#/tele, ouvert sur le PC et recopié
  // sur la télé) par POST /api/tele, et les pas du dévoilement par POST …/pas (que l'écran télé relit chaque seconde).
  // En haut, l'aperçu miniature : la même page, réduite, muette et en lecture seule (#/tele?apercu=1). Il peut avoir
  // quelques secondes d'écart avec la télé (chaque copie découvre les arrivées de son côté) : choix accepté.
  import { onMount, onDestroy } from 'svelte'
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'

  let { soiree, mode = 'auto', onferme } = $props()

  let pilotee = $state(soiree.id)      // la soirée que pilotent les boutons (choisie dans « Écran »)
  let s = $state(soiree)
  let soirees = $state([])
  let tele = $state(null)              // GET /api/tele
  let dv = $state(null)                // GET …/devoilement, pendant le dévoilement
  let forcer = $state(null)            // ce que « forcer » ferait, avant de confirmer
  let erreur = $state('')
  let occupe = $state(false)
  let largeur = $state(320)
  const adresseTele = `${location.origin}/#/tele`

  async function lireTout() {
    try { tele = await api.get('/api/tele') } catch { /* plus tard */ }
    try {
      s = await api.get(`/api/soirees/${pilotee}`)
      if (s.etat === 'devoilement' || s.etat === 'devoilee') dv = await api.get(`/api/soirees/${pilotee}/devoilement`)
      else dv = null
    } catch { /* plus tard */ }
  }
  async function lireSoirees() {
    try { soirees = (await api.get('/api/soirees')).filter((x) => ['brouillon', 'ouverte', 'devoilement'].includes(x.etat)) } catch { /* plus tard */ }
  }

  async function faire(fonction) {
    erreur = ''
    occupe = true
    try { await fonction() } catch (e) { erreur = e.message }
    occupe = false
    await lireTout()
  }
  const commande = (corps) => faire(async () => { tele = await api.post('/api/tele', { soiree_id: pilotee, ...corps }) })
  const pas = (action) => faire(async () => { await api.post(`/api/soirees/${pilotee}/pas`, { action }) })

  // « Lancer le dévoilement » : si tout le monde a envoyé, tout de suite ; sinon, ce que forcer ferait, à confirmer
  const lancerDevoilement = () => faire(async () => {
    const f = await api.get(`/api/soirees/${pilotee}/forcer`)
    if (f.pris.length || f.ecartes.length) { forcer = f; return }
    tele = await api.post('/api/tele', { action: 'devoiler', soiree_id: pilotee, mode })
  })
  const devoilerQuandMeme = () => faire(async () => {
    tele = await api.post('/api/tele', { action: 'devoiler', soiree_id: pilotee, forcer: true, mode })
    forcer = null
  })

  function choisir(e) { pilotee = Number(e.currentTarget.value); forcer = null; lireTout() }

  let minuterie
  onMount(() => { lireTout(); lireSoirees(); minuterie = setInterval(lireTout, 1500) })
  onDestroy(() => clearInterval(minuterie))

  const NOMS_ECRANS = { veille: 'Veille', eteint: 'Démarrage (le 12 éteint)', projecteurs: 'Projecteurs', accueil: 'Accueil (QR code)', devoilement: 'Dévoilement' }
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

    <!-- l'aperçu : la page de l'écran télé en 1920 × 1080, réduite à la largeur du téléphone -->
    <div class="apercu mt-4" bind:clientWidth={largeur} style="height: {Math.round(largeur * 9 / 16)}px">
      <iframe src="/#/tele?apercu=1" title="Aperçu de l'écran télé" tabindex="-1" loading="eager"
              style="width: 1920px; height: 1080px; transform: scale({echelle})"></iframe>
    </div>

    <p class="voyant mt-3" data-connecte={tele?.connecte ? 'oui' : 'non'} role="status">
      <span class="point" aria-hidden="true"></span>
      {#if tele?.connecte}Écran télé connecté · {surLaTele}{:else}Aucun écran télé{/if}
    </p>
    {#if tele && !tele.connecte}
      <div class="mt-2 rounded-xl border px-4 py-3 text-secondaire text-muted-foreground">
        <p>Sur le PC, ouvre <span class="font-mono text-foreground break-all">{adresseTele}</span> (directement, pas dans l'Anneau) et clique « Allumer l'écran télé ».</p>
        <p class="mt-1">Puis recopie l'écran du PC sur la télé : touches Windows + K, et choisis la télé.</p>
      </div>
    {/if}
    {#if erreur}<p class="mt-3 rounded-xl border border-destructive/60 px-4 py-2 text-secondaire" role="alert">{erreur}</p>{/if}

    {#if s.etat === 'brouillon' || s.etat === 'ouverte'}
      <section class="bloc" aria-labelledby="t-ouverture">
        <h2 id="t-ouverture" class="sous-titre">Ouverture et accueil</h2>
        <div class="grille">
          <Button size="lg" class="col-span-2" disabled={occupe} onclick={() => commande({ action: 'demarrer' })} data-demarrer>
            {s.etat === 'brouillon' ? 'Démarrer la soirée' : 'Rejouer les projecteurs'}</Button>
          <Button variant="outline" disabled={occupe} onclick={() => commande({ action: 'rejouer' })}>Rejouer le démarrage</Button>
          <Button variant="outline" disabled={occupe} onclick={() => commande({ action: 'afficher', ecran: 'accueil' })} data-accueil>Accueil (QR code)</Button>
        </div>
      </section>
      <!-- 1.21 : l'ouverture « tout le monde est là » (générique, carte, zooms, le 12), jouée par l'écran télé -->
      <section class="bloc" aria-labelledby="t-tous-la">
        <h2 id="t-tous-la" class="sous-titre">Ouverture « tout le monde est là »</h2>
        {#if enCoursOuverture}
          <p class="text-secondaire text-muted-foreground" data-etape-ouverture={tele.ouverture.etape}>En cours : {NOMS_ETAPES[tele.ouverture.etape]}</p>
          <div class="grille mt-2">
            <Button size="lg" disabled={occupe} onclick={() => commande({ action: 'ouverture', geste: 'etape' })} data-passer-etape>Passer l'étape</Button>
            <Button variant="outline" size="lg" disabled={occupe} onclick={() => commande({ action: 'ouverture', geste: 'tout' })} data-passer-ouverture>Passer l'ouverture</Button>
          </div>
        {:else}
          <p class="text-secondaire text-muted-foreground">Elle part seule quand le dernier invité arrive{s.ouverture_le ? ' (déjà jouée ce soir)' : ''}.</p>
          <Button variant="outline" class="mt-2 w-full" disabled={occupe || !tele?.connecte} onclick={() => commande({ action: 'ouverture', geste: 'rejouer' })} data-rejouer-ouverture>Jouer l'ouverture maintenant</Button>
        {/if}
      </section>
    {/if}

    {#if s.etat === 'ouverte'}
      <section class="bloc" aria-labelledby="t-devoiler">
        <h2 id="t-devoiler" class="sous-titre">Dévoilement</h2>
        <p class="text-secondaire text-muted-foreground">{s.participants.filter((p) => p.etat === 'envoye').length} classement(s) envoyé(s) sur {s.participants.filter((p) => p.etat !== 'ecarte').length}.</p>
        {#if forcer}
          <div class="mt-2 rounded-xl border px-4 py-3 text-secondaire">
            <p class="font-medium">Tout le monde n'a pas envoyé.</p>
            {#each forcer.pris as f}<p class="mt-1">{f.prenom} : son classement du moment sera pris ({f.notees} chansons).</p>{/each}
            {#if forcer.ecartes.length}<p class="mt-1">{forcer.ecartes.join(', ')} : rien de noté, ne comptera pas.</p>{/if}
            {#if forcer.papier?.length}<p class="mt-1 font-medium">Grille papier pas recopiée : {forcer.papier.join(', ')}.</p>{/if}
            <div class="mt-3 grid grid-cols-2 gap-2">
              <Button disabled={occupe} onclick={devoilerQuandMeme}>Dévoiler quand même</Button>
              <Button variant="outline" onclick={() => (forcer = null)}>Attendre</Button>
            </div>
          </div>
        {:else}
          <Button size="lg" class="mt-2 w-full" disabled={occupe} onclick={lancerDevoilement} data-lancer>Lancer le dévoilement</Button>
        {/if}
      </section>
    {/if}

    {#if s.etat === 'devoilement' || s.etat === 'devoilee'}
      <section class="bloc" aria-labelledby="t-pas">
        <h2 id="t-pas" class="sous-titre">Dévoilement</h2>
        {#if etatPas}<p class="text-secondaire text-muted-foreground" data-pas>{etatPas}</p>{/if}
        {#if s.etat === 'devoilement'}
          <div class="grille">
            <Button variant="outline" size="lg" disabled={occupe || pasDv <= 0} onclick={() => pas('revenir')} data-revenir>Revenir</Button>
            <Button size="lg" disabled={occupe || pasDv >= fin} onclick={() => pas('suivant')} data-suivant>Suivant</Button>
            {#if auto?.actif}
              <Button variant="outline" disabled={occupe} onclick={() => pas(auto.pause ? 'reprendre' : 'pause')}>{auto.pause ? 'Reprendre' : 'Pause'}</Button>
            {/if}
            {#if pasDv >= fin}
              <Button variant="outline" disabled={occupe} onclick={() => commande({ action: 'jumeaux' })}>Jumeaux de vote</Button>
            {/if}
          </div>
        {/if}
      </section>
    {/if}

    <section class="bloc" aria-labelledby="t-ecran">
      <h2 id="t-ecran" class="sous-titre">Écran</h2>
      {#if soirees.length > 1}
        <label class="block text-secondaire text-muted-foreground" for="t-soiree">Soirée pilotée</label>
        <select id="t-soiree" class="saisie mt-1 w-full" value={pilotee} onchange={choisir}>
          {#each soirees as x (x.id)}<option value={x.id}>{x.nom}</option>{/each}
        </select>
      {/if}
      <div class="grille mt-2">
        <Button variant="outline" disabled={occupe} onclick={() => commande({ action: 'afficher', ecran: 'veille' })}>Veille</Button>
        <Button variant="outline" disabled={occupe || !['brouillon', 'ouverte'].includes(s.etat)} onclick={() => commande({ action: 'afficher', ecran: 'accueil' })}>Accueil</Button>
        <Button variant="outline" class="col-span-2" disabled={occupe || s.etat !== 'devoilement'} onclick={() => commande({ action: 'afficher', ecran: 'devoilement' })}>Dévoilement</Button>
      </div>
    </section>
  </div>
</div>

<style>
  .apercu { position: relative; overflow: hidden; border-radius: 0.9rem; border: 1px solid var(--border); background: #0b0a09; }
  .apercu iframe { position: absolute; top: 0; left: 0; transform-origin: 0 0; border: 0; pointer-events: none; }
  .voyant { display: flex; align-items: center; gap: 0.5rem; font-size: 0.9rem; }
  .voyant .point { width: 0.65rem; height: 0.65rem; border-radius: 999px; background: var(--muted-foreground); }
  .voyant[data-connecte='oui'] .point { background: #3fbf7f; box-shadow: 0 0 0 4px rgb(63 191 127 / 0.2); }
  .bloc { margin-top: 1.5rem; }
  .sous-titre { margin-bottom: 0.5rem; font-size: 0.8rem; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase; color: var(--muted-foreground); }
  .grille { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; }
  .grille :global(button) { min-height: 3rem; }
</style>
