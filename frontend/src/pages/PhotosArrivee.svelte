<script>
  // 1.61 (choix du propriétaire du 29/12/2026) : la photo montrée à la télé quand chacun entre. L'appli propose des photos d'Immich
  // (seul, visage grand et entier, récentes), l'hôte touche la bonne. Sans choix : la photo prise sur le téléphone, puis le
  // portrait d'Immich, puis l'initiale. La photo du téléphone sert le reste de la soirée.
  // 1.65 : il voit pourquoi il y a peu de photos, et ajoute les bonnes au générique (le tag se pose dans Immich).
  import { onMount } from 'svelte'
  import ChevronLeft from '@lucide/svelte/icons/chevron-left'
  import Check from '@lucide/svelte/icons/check'
  import Plus from '@lucide/svelte/icons/plus'
  import { api } from '$lib/api.js'
  import { Button } from '$lib/components/ui/button/index.js'
  import Attente from '$lib/components/Attente.svelte'
  let { soiree, onferme } = $props()
  let gens = $state([]), relie = $state(true), charge = $state(false), erreur = $state(''), message = $state('')
  let qui = $state(null), liste = $state(null), enCours = $state(''), version = $state(0), cassees = $state({})
  let invite = $derived(gens.find((g) => g.id === qui) ?? null)
  let vues = $derived((liste?.photos ?? []).filter((p) => !cassees[p.id]))
  // `avant` : comme à la lecture ; une photo ajoutée ne saute pas d'un groupe à l'autre sous le doigt
  let groupes = $derived(!liste?.tag ? [{ titre: '', photos: vues }] : [
    { titre: 'Pas encore au générique', photos: vues.filter((p) => !p.avant) }, { titre: 'Déjà au générique', photos: vues.filter((p) => p.avant) }].filter((g) => g.photos.length))
  let nbTag = $derived((liste?.taguees ?? 0) + (liste?.photos ?? []).reduce((n, p) => n + (p.tag ? 1 : 0) - (p.avant ? 1 : 0), 0))
  let phraseTag = $derived(!liste?.tag ? '' : `${nbTag ? `${nbTag} photo${nbTag > 1 ? 's' : ''} au générique` : 'Aucune photo au générique'} (tag « ${liste.tag} » dans Immich) : `
    + (nbTag > liste.places ? `${liste.places} sont tirées au hasard à chaque film.` : nbTag === liste.places ? 'toutes les places sont prises.' : `il y a ${liste.places} places.`))
  let reste = $derived(gens.filter((g) => !g.choisie).length)

  async function lire() {
    try {
      const d = await api.get(`/api/soirees/${soiree.id}/photos-arrivee`)
      gens = d.invites; relie = d.immich
      if (relie && gens.length && qui === null) ouvrir((gens.find((g) => g.relie && !g.choisie) ?? gens[0]).id)
    } catch (e) { erreur = e.message }
    charge = true
  }
  async function ouvrir(id) {
    qui = id; liste = null; erreur = ''; message = ''; cassees = {}
    try { const d = await api.get(`/api/invites/${id}/photos-arrivee`); if (qui === id) liste = { ...d, photos: d.photos.map((p) => ({ ...p, avant: p.tag })) } }
    catch (e) { if (qui === id) { erreur = e.message; liste = { photos: [], choisie: null, message: '' } } }
  }
  async function choisir(photo) {
    if (enCours) return
    enCours = photo ?? 'aucune'; erreur = ''; message = ''
    const id = qui
    try {
      const r = await api.put(`/api/invites/${id}/photo-arrivee`, { photo })
      gens = gens.map((g) => (g.id === id ? { ...g, choisie: r.choisie } : g)); version += 1
      if (photo && qui === id) marquer(photo, r.tag)
      if (r.refus) erreur = `Photo choisie, mais pas ajoutée au générique : ${r.refus}`
      message = photo ? `Photo choisie pour ${invite?.prenom}.` : `${invite?.prenom} arrivera avec la photo de son téléphone.`
    } catch (e) { erreur = e.message }
    enCours = ''
  }
  const marquer = (photo, tag) => { liste = { ...liste, photos: liste.photos.map((p) => (p.id === photo ? { ...p, tag } : p)) } }
  async function generique(p) {
    if (enCours) return
    enCours = `tag-${p.id}`; erreur = ''; message = ''
    const id = qui, nom = invite?.prenom
    try {
      const r = await api.put(`/api/invites/${id}/photos-arrivee/${p.id}/tag`, { tag: !p.tag })
      if (qui === id) marquer(p.id, r.tag)
      message = r.tag ? `Photo ajoutée au générique pour ${nom}.` : `Photo retirée du générique pour ${nom}.`
    } catch (e) { erreur = e.message }
    enCours = ''
  }
  onMount(lire)
</script>

<header class="mb-5">
  <Button variant="outline" class="mb-3" onclick={onferme}><ChevronLeft aria-hidden="true" /> La soirée</Button>
  <h1 class="titre">Photos d'arrivée</h1>
  <p class="mt-1 text-secondaire text-muted-foreground">La photo que la télé montre quand chacun entre. Ensuite, c'est celle envoyée de son téléphone qui sert toute la soirée ; sinon, celle-ci.</p>
</header>

{#if erreur}<p class="mb-4 rounded-xl border border-destructive/60 px-4 py-2 text-secondaire" role="alert">{erreur}</p>{/if}
{#if !charge}
  <Attente forme="liste" nombre={3} libelle="Lecture des invités…" />
{:else if !relie}
  <p class="rounded-2xl border bg-card p-5 text-secondaire">Immich ou carnet n'est pas réglé (écran Connexion) : chacun arrivera avec la photo de son téléphone.</p>
{:else if !gens.length}
  <p class="rounded-2xl border bg-card p-5 text-secondaire">Aucun invité attendu : choisis-les d'abord dans la soirée.</p>
{:else}
  <div data-photos-arrivee-ecran>
    <ul class="flex flex-wrap gap-2" aria-label="Invités">
      {#each gens as g (g.id)}
        <li><Button variant="outline" class="h-auto rounded-full py-1.5 pl-1.5" aria-pressed={qui === g.id} onclick={() => ouvrir(g.id)} data-invite-photo={g.prenom}>
          <span class="pastille">{#if g.choisie}<img src="/api/invites/{g.id}/photo-arrivee?v={version}" alt="" />{:else}{g.prenom.charAt(0).toUpperCase()}{/if}</span>
          {g.prenom}<span class="sr-only">{g.choisie ? ', photo choisie' : ', pas de photo choisie'}</span>
        </Button></li>
      {/each}
    </ul>
    <p class="mt-2 text-petit text-muted-foreground" role="status">{message || (reste ? `${reste} invité${reste > 1 ? 's' : ''} sans photo choisie.` : 'Toutes les photos sont choisies.')}</p>

    {#if invite}
      <section class="mt-4 rounded-2xl border bg-card p-5" aria-label="Photos de {invite.prenom}">
        <div class="flex flex-wrap items-center gap-3">
          <h2 class="mr-auto text-intertitre font-semibold">{invite.prenom}</h2>
          <Button variant="outline" size="sm" disabled={!!enCours || !liste} onclick={() => ouvrir(qui)}>D'autres photos</Button>
          <Button variant="outline" size="sm" disabled={!!enCours || !invite.choisie} onclick={() => choisir(null)} data-sans-photo>Photo du téléphone</Button>
        </div>
        {#if !liste}
          <div class="mt-3"><Attente forme="liste" nombre={2} libelle="Recherche dans Immich…" /></div>
        {:else}
          {#if liste.conseils?.length}<div class="mt-3 rounded-xl border px-4 py-3 text-secondaire text-muted-foreground" data-conseils-photos>{#each liste.conseils as c (c)}<p>{c}</p>{/each}</div>{/if}
          {#if !liste.photos.length}
            <p class="mt-3 text-secondaire text-muted-foreground">{liste.message}</p>
          {:else}
<p class="mt-3 text-secondaire">Touche une photo pour l'arrivée{liste.tag ? ' ; « Générique » l\'ajoute à celles qui entourent son prénom.' : '.'}</p>
            {#if phraseTag}<p class="mt-1 text-petit text-muted-foreground" data-compte-generique>{phraseTag}</p>{/if}
          {/if}
          {#each groupes as g (g.titre)}
            {#if g.titre && groupes.length > 1}<h3 class="mt-4 text-secondaire font-semibold">{g.titre}</h3>{/if}
            <ul class="grille mt-3">
              {#each g.photos as p, i (p.id)}
                <li><Button variant="outline" class="photo" aria-pressed={invite.choisie === p.id} disabled={!!enCours} onclick={() => choisir(p.id)} data-photo-proposee
                            aria-label="Photo {i + 1}{p.annee ? `, ${p.annee}` : ''}{p.seul ? '' : ', à plusieurs'}">
                  <img src="/api/invites/{qui}/photos-arrivee/{p.id}" alt="" loading="lazy" onerror={() => (cassees = { ...cassees, [p.id]: true })} />
                  <span class="text-petit">{invite.choisie === p.id ? 'Choisie' : enCours === p.id ? 'Un instant…' : [p.annee, p.seul ? '' : 'à plusieurs'].filter(Boolean).join(', ') || ' '}</span>
                </Button>
                {#if liste.tag}<Button variant="ghost" size="sm" class="mt-1 w-full" aria-pressed={p.tag} disabled={!!enCours} onclick={() => generique(p)} data-generique={p.tag ? 'oui' : 'non'}
                                       aria-label="{p.tag ? 'Retirer du' : 'Ajouter au'} générique, photo {i + 1}">
                  {#if p.tag}<Check aria-hidden="true" />{:else}<Plus aria-hidden="true" />{/if} {enCours === `tag-${p.id}` ? 'Un instant…' : 'Générique'}</Button>{/if}</li>
              {/each}
            </ul>
          {/each}
        {/if}
      </section>
    {/if}
  </div>
{/if}

<style>
  .pastille { position: relative; flex: none; display: grid; place-items: center; width: 2.25rem; height: 2.25rem; overflow: hidden; border-radius: 50%; background: var(--muted); }
  .pastille img { position: absolute; inset: 0; width: 100%; height: 100%; max-width: none; object-fit: cover; }
  .grille { display: grid; grid-template-columns: repeat(auto-fill, minmax(8.5rem, 1fr)); gap: 0.75rem; }
  .grille :global(.photo) { display: flex; flex-direction: column; width: 100%; height: auto; padding: 0.4rem 0.4rem 0.5rem; gap: 0.4rem; border-radius: 1rem; }
  .grille img { width: 100%; aspect-ratio: 1; object-fit: cover; border-radius: 0.7rem; background: var(--muted); }
</style>
