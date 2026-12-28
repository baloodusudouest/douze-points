<script>
  import BoutonMaintenu from '$lib/components/BoutonMaintenu.svelte'
  // 1.22 : le film de l'ouverture, préparé avant la soirée sur le PC (Soirée › Film de l'ouverture). Sans film à jour,
  // l'ouverture joue l'animation en direct (1.21). Le film devient « à refaire » dès que ce qu'il montre change :
  // pays, invités (prénom, photo de jury ou de public), lieux, chez nous, musique de la carte, fond de carte (empreinte
  // calculée par le serveur).
  import { onDestroy, untrack } from 'svelte'
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'

  let { soiree } = $props()

  let etat = $state(null)          // les données de l'ouverture (film, empreinte, tuiles…)
  let erreur = $state('')
  let tournage = $state(false)
  let Tournage = $state(null)
  let voir = $state(false)
  const webcodecs = typeof window !== 'undefined' && 'VideoEncoder' in window
  // WebCodecs n'existe que sur une page sûre (https ou localhost) : en http, même Chrome n'a pas VideoEncoder.
  const pageSure = typeof window === 'undefined' || window.isSecureContext
  const pourquoiPasDeFilm = $derived(
    etat && !etat.tuiles ? 'Aucun fond de carte : pas de film possible.'
    : !pageSure ? "Cette page est ouverte en http : le navigateur refuse d'y fabriquer une vidéo. Ouvre Douze points en https (par l'Anneau ou son adresse Tailscale)."
    : !webcodecs ? 'Ce navigateur ne sait pas fabriquer de vidéo : ouvre cette page dans Chrome ou Edge sur le PC.'
    : '')

  async function lire() {
    try { etat = await api.get(`/api/soirees/${soiree.id}/ouverture`) } catch (e) { erreur = e.message }
  }
  // 1.39 : la photo apéro envoyée, le PC refait la vidéo tout seul : cet écran (le téléphone, souvent) dit où il en est
  let auto = $state(null)          // { demande, en_cours, pourcent, erreur }
  let minuterie
  async function suivre() {
    clearTimeout(minuterie)
    try {
      const avant = auto?.demande
      auto = await api.get(`/api/soirees/${soiree.id}/ouverture/film/tournage`)
      if (avant && !auto.demande) await lire()
    } catch { /* au tour suivant */ }
    if (!parti && auto?.demande) minuterie = setTimeout(suivre, 2000)
  }
  let parti = false
  // au montage, puis à chaque image déposée (la photo apéro en est une)
  $effect(() => { void JSON.stringify(soiree.images); untrack(() => { lire(); suivre() }) })
  onDestroy(() => { parti = true; clearTimeout(minuterie) })

  async function preparer() {
    erreur = ''
    try {
      Tournage = (await import('$lib/Tournage.svelte')).default
      tournage = true
    } catch (e) { erreur = `Le module de tournage ne se charge pas : ${e.message}` }
  }
  async function fin() {
    tournage = false
    await lire()
    suivre()
  }
  async function retirer() {
    erreur = ''
    try { await api.del(`/api/soirees/${soiree.id}/ouverture/film`); await lire() } catch (e) { erreur = e.message }
  }

  const film = $derived(etat?.film)
  const statut = $derived(!film?.present ? 'aucun' : film.a_jour ? 'pret' : 'perime')
  function duree(s) { const m = Math.floor(s / 60), r = Math.round(s % 60); return m ? `${m} min ${r} s` : `${r} s` }
  function quand(iso) {
    try { return new Date(iso).toLocaleString('fr-FR', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) } catch { return '' }
  }
</script>

<section class="mt-4 rounded-2xl border bg-card p-5" data-film-ouverture-reglage={statut}>
  <div class="flex flex-wrap items-start gap-3">
    <div class="mr-auto min-w-0">
      <h2 class="flex flex-wrap items-center gap-2 text-intertitre font-semibold">
        Film de l'ouverture
        {#if statut === 'pret'}
          <span class="rounded-full bg-emerald-500/15 px-2 py-0.5 text-petit font-medium text-emerald-300">Prêt</span>
        {:else if auto?.en_cours}
          <span class="rounded-full bg-primary/15 px-2 py-0.5 text-petit font-medium text-primary" data-film-en-cours>En cours sur le PC — {auto.pourcent} %</span>
        {:else if statut === 'perime'}
          <span class="rounded-full bg-amber-500/15 px-2 py-0.5 text-petit font-medium text-amber-300" data-film-a-refaire>Vidéo à refaire</span>
        {/if}
      </h2>
      <p class="text-secondaire text-muted-foreground">
        {#if statut === 'aucun'}
          La carte, les invités et la plongée sur la maison, filmés d'avance sur le PC : à la soirée, tout est fluide. Prépare-la avant l'apéro : la photo apéro s'y ajoutera toute seule, en quelques secondes. Sans film, l'animation est jouée en direct.
        {:else if statut === 'pret'}
          {duree(film.duree)}, fait le {quand(film.fait_le)}{film.incompletes ? ` — ${film.incompletes} image(s) prise(s) avant la fin du chargement des cartes` : ''}.
        {:else if film.raccord === 'invites'}
          Les photos prises à l'arrivée manquent au film : seul le passage des invités est à refaire.
        {:else if film.raccord}
          Seule la photo apéro manque au film : le reste est prêt, l'ajout est rapide.
        {:else}
          Les invités, leurs lieux, les pays ou la musique ont changé depuis le film : refais-le, sinon l'animation sera jouée en direct.
        {/if}
      </p>
      {#if auto?.demande && !auto.en_cours && statut !== 'pret'}
        <p class="mt-1 text-secondaire" role="status" data-film-attend>
          {#if auto.erreur}La vidéo ne s'est pas faite toute seule ({auto.erreur}) : refais-la depuis le PC.
          {:else}La vidéo se refait toute seule dès que Douze points est ouvert sur le PC, en https, dans Chrome ou Edge (régie ou écran télé).{/if}
        </p>
      {/if}
      {#if etat && !etat.tuiles}
        <p class="mt-1 text-secondaire text-muted-foreground">Aucun fond de carte (DOUZE_POINTS_TUILES vide) : pas de film possible.</p>
      {:else if pourquoiPasDeFilm}
        <p class="mt-1 text-secondaire text-muted-foreground">{pourquoiPasDeFilm}</p>
      {/if}
    </div>
    <div class="flex flex-wrap gap-2">
      {#if film?.present}
        <Button variant="outline" onclick={() => (voir = true)}>Voir</Button>
        <BoutonMaintenu forme="bouton" nom="Retirer le film" onconfirme={retirer} />
      {/if}
      <Button variant={statut === 'pret' ? 'outline' : 'default'} onclick={preparer} attente={!etat || !!pourquoiPasDeFilm} pourquoi={pourquoiPasDeFilm} data-preparer-film>
        {statut === 'aucun' ? 'Préparer la vidéo' : 'Refaire la vidéo'}
      </Button>
    </div>
  </div>
  {#if erreur}<p class="mt-2 text-secondaire text-destructive" role="alert">{erreur}</p>{/if}
</section>

{#if tournage && Tournage}
  <Tournage soireeId={soiree.id} onpret={lire} onfini={fin} />
{/if}

{#if voir && film?.present}
  <div class="fixed inset-0 z-[70] grid place-items-center bg-black/90 p-4" role="dialog" aria-modal="true" aria-label="Film de l'ouverture">
    <!-- svelte-ignore a11y_media_has_caption -->
    <video src={`/api/soirees/${soiree.id}/ouverture/film?v=${film.version}`} controls autoplay class="max-h-[80vh] w-full max-w-5xl rounded-xl bg-black"></video>
    <Button variant="outline" class="mt-3" onclick={() => (voir = false)}>Fermer</Button>
  </div>
{/if}
